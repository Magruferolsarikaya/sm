#!/usr/bin/env python3
"""FISHIDA Hafta 4 - sahte araç (yalnız yedek / test amaçlı).

ArduPilot SITL DEĞİLDİR. SITL kurulamayan bilgisayarda Görev 2, 4 ve 5'in
Python tarafını denemek için küçük bir MAVLink "araç" taklidi.

Ne yapar:
  * HEARTBEAT (tekne, ArduPilot Rover mod numaralarıyla), GLOBAL_POSITION_INT,
    ATTITUDE, BATTERY_STATUS, SYS_STATUS, VFR_HUD yayınlar.
  * COMMAND_LONG ile ARM/DISARM ve DO_SET_MODE (MANUAL/HOLD/GUIDED) kabul eder.
  * GUIDED'da SET_POSITION_TARGET_LOCAL_NED (type_mask 1511, hız + yaw hızı)
    komutlarıyla tek tekerlekli (unicycle) kinematikle hareket eder.
  * 3 s komut gelmezse durur (Rover GUIDED davranışını taklit eder).
  * 5 s GCS heartbeat gelmezse HOLD'a geçer (FS_GCS_ENABLE=1, FS_ACTION=2 taklidi).
  * --kopma T --kopma-suresi S: T. saniyede S saniye boyunca hiçbir şey göndermez
    ve hiçbir şey almaz (LoRa kopması taklidi).

AUTO görev (mission) DESTEKLEMEZ; Görev 1 ve 3 için gerçek SITL gerekir.

Kullanım:  python3 sahte_arac.py            (udpout:127.0.0.1:14551'e yollar)
"""
import argparse
import math
import random
import time

from pymavlink import mavutil

M = mavutil.mavlink
MOD = {'MANUAL': 0, 'HOLD': 4, 'AUTO': 10, 'RTL': 11, 'GUIDED': 15}
R_DUNYA = 6371000.0

ap = argparse.ArgumentParser()
ap.add_argument('--hedef', default='udpout:127.0.0.1:14551')
ap.add_argument('--enlem', type=float, default=36.850000)
ap.add_argument('--boylam', type=float, default=30.650000)
ap.add_argument('--yon', type=float, default=0.0, help='başlangıç yönü, derece')
ap.add_argument('--kopma', type=float, default=-1, help='kopma başlangıcı, s (-1: yok)')
ap.add_argument('--kopma-suresi', type=float, default=8.0)
ap.add_argument('--gurultu', type=float, default=0.0, help='GPS gürültüsü std, m')
a = ap.parse_args()

link = mavutil.mavlink_connection(a.hedef, source_system=1, source_component=1)

# durum
lat, lon = a.enlem, a.boylam
yaw = math.radians(a.yon)
v = 0.0          # m/s ileri
w = 0.0          # rad/s, pozitif = saat yönü (sağa)
v_cmd = 0.0
w_cmd = 0.0
mode = MOD['HOLD']
armed = False
t0 = time.time()
son_cmd = 0.0
son_gcs_hb = time.time()
volt = 21.0
dt = 0.02
son_tel = son_hb = 0.0


def gonder_mi(t):
    return not (a.kopma >= 0 and a.kopma <= t < a.kopma + a.kopma_suresi)


def statustext(txt):
    link.mav.statustext_send(M.MAV_SEVERITY_WARNING, txt.encode()[:50])
    print('[araç]', txt)


while True:
    simdi = time.time()
    t = simdi - t0
    bagli = gonder_mi(t)

    # ---- gelen mesajlar
    while True:
        msg = link.recv_match(blocking=False)
        if msg is None:
            break
        if not bagli:
            continue  # kopma sırasında gelen paketler kaybolur
        typ = msg.get_type()
        if typ == 'HEARTBEAT' and msg.type == M.MAV_TYPE_GCS:
            son_gcs_hb = simdi
        elif typ == 'COMMAND_LONG':
            sonuc = M.MAV_RESULT_ACCEPTED
            if msg.command == M.MAV_CMD_COMPONENT_ARM_DISARM:
                armed = msg.param1 > 0.5
                if not armed:
                    v_cmd = w_cmd = 0.0
                statustext('ARMED' if armed else 'DISARMED')
            elif msg.command == M.MAV_CMD_DO_SET_MODE:
                yeni = int(msg.param2)
                if yeni in (MOD['MANUAL'], MOD['HOLD'], MOD['GUIDED']):
                    mode = yeni
                    v_cmd = w_cmd = 0.0
                else:
                    sonuc = M.MAV_RESULT_UNSUPPORTED
            elif msg.command in (M.MAV_CMD_SET_MESSAGE_INTERVAL, M.MAV_CMD_REQUEST_MESSAGE):
                pass
            else:
                sonuc = M.MAV_RESULT_UNSUPPORTED
            link.mav.command_ack_send(msg.command, sonuc)
        elif typ == 'SET_POSITION_TARGET_LOCAL_NED':
            if mode == MOD['GUIDED'] and msg.type_mask == 1511 and msg.coordinate_frame in (8, 9):
                v_cmd = max(-2.0, min(3.0, msg.vx))
                w_cmd = max(-1.0, min(1.0, msg.yaw_rate))
                son_cmd = simdi

    # ---- güvenlik taklitleri
    if mode == MOD['GUIDED'] and simdi - son_cmd > 3.0:
        v_cmd = w_cmd = 0.0
    if armed and mode == MOD['GUIDED'] and simdi - son_gcs_hb > 5.0:
        mode = MOD['HOLD']
        v_cmd = w_cmd = 0.0
        statustext('GCS failsafe (sahte arac): HOLD')
    if not armed or mode == MOD['HOLD']:
        v_cmd = w_cmd = 0.0

    # ---- kinematik (birinci derece gecikmeli unicycle)
    v += (v_cmd - v) * dt / 0.8
    w += (w_cmd - w) * dt / 0.3
    yaw = math.atan2(math.sin(yaw + w * dt), math.cos(yaw + w * dt))
    dn = v * math.cos(yaw) * dt
    de = v * math.sin(yaw) * dt
    lat += math.degrees(dn / R_DUNYA)
    lon += math.degrees(de / (R_DUNYA * math.cos(math.radians(lat))))
    volt -= (0.0002 + 0.002 * abs(v)) * dt

    # ---- yayın
    if bagli and simdi - son_hb >= 1.0:
        son_hb = simdi
        base = M.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED | (M.MAV_MODE_FLAG_SAFETY_ARMED if armed else 0)
        link.mav.heartbeat_send(M.MAV_TYPE_SURFACE_BOAT, M.MAV_AUTOPILOT_ARDUPILOTMEGA,
                                base, mode, M.MAV_STATE_ACTIVE if armed else M.MAV_STATE_STANDBY)
        link.mav.sys_status_send(0, 0, 0, 500, int(volt * 1000), 150, 80, 0, 0, 0, 0, 0, 0)
        cells = [int(volt * 1000)] + [65535] * 9
        link.mav.battery_status_send(0, M.MAV_BATTERY_FUNCTION_ALL, M.MAV_BATTERY_TYPE_LIFE,
                                     2500, cells, 150, -1, -1, 80)
    if bagli and simdi - son_tel >= 0.1:
        son_tel = simdi
        g = a.gurultu
        la = lat + math.degrees(random.gauss(0, g) / R_DUNYA) if g else lat
        lo = lon + math.degrees(random.gauss(0, g) / (R_DUNYA * math.cos(math.radians(lat)))) if g else lon
        hdg = int((math.degrees(yaw) % 360) * 100)
        link.mav.global_position_int_send(int(t * 1000), int(la * 1e7), int(lo * 1e7), 0, 0,
                                          int(v * math.cos(yaw) * 100), int(v * math.sin(yaw) * 100), 0, hdg)
        link.mav.attitude_send(int(t * 1000), 0.0, 0.0, yaw, 0.0, 0.0, w)
        link.mav.vfr_hud_send(abs(v), abs(v), int(math.degrees(yaw) % 360), int(abs(v_cmd) * 30), 0.0, 0.0)

    time.sleep(dt)
