#!/usr/bin/env python3
"""FISHIDA Hafta 4 - Görev 4 ve 5: kendi Haversine + PD döngümüzle
GUIDED modda 4 waypoint (Görev 1'in yazılım taklidi).

Kontrol yasası (takımın KTR'deki yasası, e radyan):
    e  = wrap(bearing - yaw)               (-pi ... pi)
    df = min(1, d / 15)
    u  = Kp * df * e - Kd * w_z ,  |u| <= 0.8 rad/s
    varış: d < 2 m
Komut: SET_POSITION_TARGET_LOCAL_NED, frame BODY_NED (8), type_mask 1511
       (yalnız vx ve yaw_rate kullanılır), 10 Hz.
Güvenlik: araçtan 5 s heartbeat gelmezse HOLD iste ve dur.

    python3 gorev1_pd.py --csv pd_a.csv
    python3 gorev1_pd.py --kp 0.3 --kd 0.08 --csv pd_b.csv
    python3 gorev1_pd.py --sustur 20     # Görev 5a: 20. s'de tüm gönderimi kes
"""
import argparse
import csv
import math
import time

from pymavlink import mavutil

from telemetri_oku import ALANLAR, Telemetri, baglan

M = mavutil.mavlink
R = 6371000.0
WP_VARSAYILAN = [(36.850450, 30.650000), (36.850450, 30.650562),
                 (36.850000, 30.650562), (36.850000, 30.650000)]


def haversine(lat1, lon1, lat2, lon2):

    # TODO-1: Hafta 3'teki Haversine'i buraya taşıyın. Girdi derece, çıktı (metre, RADYAN).
       p1,p2=math.radians(lat1),math.radians(lat2)
       dp=math.radians(lat2-lat1)
       dl=math.radians(lon2-lon1);
       a=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2

       d= 2*R*math.atan2(math.sqrt(a),math.sqrt(1-a))
       y=math.sin(dl)*math.cos(p2)
       x=math.cos(p1)*math.sin(p2)-math.sin(p1)*math.cos(p2)*math.cos(dl)
       b=math.atan2(y,x)
       return d,b



def wrap(a):
    """Açıyı -pi ... pi aralığına sar."""
    # TODO-2
    return (a+math.pi)%(2*math.pi)-math.pi
    


def pd(e, wz, d, kp, kd, umax=0.8):
    # TODO-3: df = min(1, d/15), u = kp*df*e - kd*wz, |u| <= umax
    df =min(1.0,d/15.0)
    u=kp*df*e-kd*wz
    return max(-umax,min(umax,u))


def mod_ayarla(m, ad):
    m.mav.command_long_send(m.target_system, m.target_component, M.MAV_CMD_DO_SET_MODE, 0,
                            M.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, m.mode_mapping()[ad], 0, 0, 0, 0, 0)


def arm(m, deger=1):
    m.mav.command_long_send(m.target_system, m.target_component,
                            M.MAV_CMD_COMPONENT_ARM_DISARM, 0, deger, 0, 0, 0, 0, 0, 0)


def hiz_yaw_hizi(m, v, u):
    """Gövde ekseninde ileri hız v (m/s) ve yaw hızı u (rad/s, + = sağa) gönder."""
    m.mav.set_position_target_local_ned_send(0, m.target_system, m.target_component,
                                             M.MAV_FRAME_BODY_NED, 1511,
                                             0, 0, 0, v, 0, 0, 0, 0, 0, 0, u)


def wp_oku(yol):
    if not yol:
        return WP_VARSAYILAN
    out = []
    for s in open(yol):
        s = s.strip()
        if s and not s.startswith('#'):
            la, lo = s.replace(',', ' ').split()[:2]
            out.append((float(la), float(lo)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--baglanti', default='udpin:127.0.0.1:14551')
    ap.add_argument('--kp', type=float, default=0.07)
    ap.add_argument('--kd', type=float, default=0.08)
    ap.add_argument('--hiz', type=float, default=1.5)
    ap.add_argument('--wp', default='', help='her satırda "enlem boylam"')
    ap.add_argument('--csv', default='pd_iz.csv')
    ap.add_argument('--sustur', type=float, default=-1,
                    help='Görev 5a: bu saniyeden sonra hiçbir şey gönderme (-1: kapalı)')
    ap.add_argument('--zaman-asimi', type=float, default=180)
    ap.add_argument('--test', action='store_true', help='yalnız fonksiyonları dene, araca bağlanma')
    a = ap.parse_args()

    if a.test:
        d, b = haversine(36.850000, 30.650000, 36.850450, 30.650562)
        print('haversine: d = %.2f m, bearing = %.2f derece   (beklenen ~70,7 m, ~45 derece)' % (d, math.degrees(b)))
        print('wrap(340 derece) = %.1f derece   (beklenen -20)' % math.degrees(wrap(math.radians(340))))
        e = wrap(math.radians(-170) - math.radians(170))
        print('pd: u = %.4f rad/s   (B5-b: d=6 m, e=+20 derece, w=-0,10 rad/s)' % pd(e, -0.10, 6.0, 0.07, 0.08))
        print('pd: u = %.4f rad/s   (B6: Kp=4,0, e=20 derece, d=40 m -> sınır)' % pd(math.radians(20), 0.0, 40.0, 4.0, 0.08))
        return

    wps = wp_oku(a.wp)
    m = baglan(a.baglanti)
    tel = Telemetri()

    # ilk konum ve yönelim gelene kadar bekle
    while 'GLOBAL_POSITION_INT' not in m.messages or 'ATTITUDE' not in m.messages:
        msg = m.recv_match(blocking=True, timeout=1)
        if msg:
            tel.isle(msg, m)

    mod_ayarla(m, 'GUIDED')
    time.sleep(0.5)
    arm(m)
    t_arm = time.time()
    while not m.motors_armed():
        msg = m.recv_match(type='HEARTBEAT', blocking=True, timeout=1)
        if time.time() - t_arm > 10:
            raise SystemExit('ARM olmadı. MAVProxy konsolundaki mesaja bakın (ör. "PreArm: ...").')
    print('GUIDED + ARM tamam. Kp=%.3f Kd=%.3f hız=%.1f m/s' % (a.kp, a.kd, a.hiz))

    f = open(a.csv, 'w', newline='')
    w = csv.writer(f)
    w.writerow(ALANLAR + ['wp_no', 'd_m', 'e_deg', 'u_radps'])
    t0 = time.time()
    son_kayit = son_hb = son_cmd = 0.0
    i = 0
    d = e = u = 0.0
    durum = 'zaman aşımı'
    while time.time() - t0 < a.zaman_asimi:
        msg = m.recv_match(blocking=True, timeout=0.05)
        if msg is not None:
            tel.isle(msg, m)
            if msg.get_type() == 'STATUSTEXT':
                print('[araç]', msg.text)
        simdi = time.time()
        konusabilir = not (0 <= a.sustur <= simdi - t0)

        # --- güvenlik: araçtan 5 s heartbeat yoksa dur
        # TODO-4 (Görev 5b): tel.son_hb araçtan son heartbeat'in zamanıdır.
        #   5 s'den eskiyse: ekrana "BAĞLANTI KOPTU" yazın, HOLD isteyin,
        #   durum = 'heartbeat zaman aşımı' yapın ve döngüden çıkın (break).
        if simdi -tel.son_hb>5.0:
            print('BAĞLANTI KOPTU')
            mod_ayarla(m,'HOLD')
            durum='heartbeat zaman aşımı'
            break

        # --- yer istasyonu heartbeat'i (1 Hz)
        if konusabilir and simdi - son_hb >= 1.0:
            son_hb = simdi
            m.mav.heartbeat_send(M.MAV_TYPE_GCS, M.MAV_AUTOPILOT_INVALID, 0, 0, 0)

        # --- kontrol (10 Hz)
        if simdi - son_cmd >= 0.1:
            son_cmd = simdi
            gp = m.messages['GLOBAL_POSITION_INT']
            at = m.messages['ATTITUDE']
            lat, lon = gp.lat / 1e7, gp.lon / 1e7
            d, b = haversine(lat, lon, *wps[i])
            if d < 2.0:
                print('WP%d varıldı (t=%.1f s)' % (i + 1, simdi - t0))
                i += 1
                if i == len(wps):
                    durum = 'Görev 1 Tamamlandı'
                    break
                d, b = haversine(lat, lon, *wps[i])
            e = wrap(b - at.yaw)
            u = pd(e, at.yawspeed, d, a.kp, a.kd)
            if konusabilir:
                hiz_yaw_hizi(m, a.hiz, u)

        # --- 1 Hz kayıt
        if simdi - son_kayit >= 1.0:
            son_kayit = simdi
            r = tel.satir(simdi - t0) + [i + 1, '%.1f' % d, '%.1f' % math.degrees(e), '%.3f' % u]
            w.writerow(r)
            f.flush()
            print('$TEL,' + ','.join(str(x) for x in r))

    hiz_yaw_hizi(m, 0, 0)
    mod_ayarla(m, 'HOLD')
    f.close()
    print(durum, '| süre %.1f s | kayıt: %s' % (time.time() - t0, a.csv))


if __name__ == '__main__':
    main()
