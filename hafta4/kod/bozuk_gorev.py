#!/usr/bin/env python3
"""FISHIDA Hafta 4 - Görev 5b: BOZUK betik. Bu dosyada 3 hata var.

Betik çalışıyor, hata vermiyor, ama tekne hedefe gitmiyor.
Görev: hataları bulun, düzeltin, her birini rapora yazın
(hangi satır, belirtisi ne, nasıl fark ettiniz, düzeltme).
İpucu: önce yalnız ekrana yazılan d ve e değerlerine bakın.
SITL'i tekne GÜNEYE bakarak başlatın: --custom-location=36.85,30.65,0,180

    python3 bozuk_gorev.py
"""
import math
import time

from pymavlink import mavutil

M = mavutil.mavlink
R = 6371000.0
HEDEF = (36.849370, 30.650000)     # başlangıçtan ~70 m güney
KP, KD, HIZ = 0.07, 0.08, 1.5


def haversine(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    d = 2 * R * math.atan2(math.sqrt(h), math.sqrt(1 - h))
    b = math.atan2(math.sin(dl) * math.cos(p2),
                   math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl))
  #hata1
    return d,b


m = mavutil.mavlink_connection('udpin:127.0.0.1:14551')
m.wait_heartbeat()
m.mav.request_data_stream_send(m.target_system, m.target_component, M.MAV_DATA_STREAM_ALL, 4, 1)
m.mav.command_long_send(m.target_system, m.target_component, M.MAV_CMD_DO_SET_MODE, 0,
                        M.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, 15, 0, 0, 0, 0, 0)   # 15 = GUIDED
time.sleep(0.5)
m.mav.command_long_send(m.target_system, m.target_component,
                        M.MAV_CMD_COMPONENT_ARM_DISARM, 0, 1, 0, 0, 0, 0, 0, 0)

t0 = time.time()
son_hb = 0
while time.time() - t0 < 120:
    gp = m.recv_match(type='GLOBAL_POSITION_INT', blocking=True, timeout=1)
    at = m.messages.get('ATTITUDE')
    if gp is None or at is None:
        continue
    if time.time() - son_hb > 1:
        son_hb = time.time()
        m.mav.heartbeat_send(M.MAV_TYPE_GCS, M.MAV_AUTOPILOT_INVALID, 0, 0, 0)
     #hata2
    lat, lon = gp.lat/1e7, gp.lon/1e7
    d, b = haversine(lat, lon, HEDEF[0], HEDEF[1])
    #hata3
    e = (b - at.yaw+math.pi)%(2*math.pi)-math.pi
    df = min(1.0, d / 15.0)
    u = max(-0.8, min(0.8, KP * df * e - KD * at.yawspeed))
    print('d = %10.1f m   e = %8.2f   u = %+.3f rad/s' % (d, e, u))
    if d < 2.0:
        print('Hedefe varıldı')
        break
    m.mav.set_position_target_local_ned_send(0, m.target_system, m.target_component,
                                             M.MAV_FRAME_BODY_NED, 1511,
                                             0, 0, 0, HIZ, 0, 0, 0, 0, 0, 0, u)

m.mav.command_long_send(m.target_system, m.target_component, M.MAV_CMD_DO_SET_MODE, 0,
                        M.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, 4, 0, 0, 0, 0, 0)     # 4 = HOLD
