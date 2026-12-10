#!/usr/bin/env python3
"""FISHIDA Hafta 4 - Görev 2: telemetri okuma ve 1 Hz CSV kaydı.

TODO-1 ... TODO-5 işaretli satırları doldurun. Birimler için föydeki A4-A6 ve B1.

Çalıştırma (SITL açıkken, sim_vehicle.py ... --out=udp:127.0.0.1:14551):
    python3 telemetri_oku.py --sure 60 --csv telemetri.csv
"""
import argparse
import csv
import time
import math

from pymavlink import mavutil

ALANLAR = ['zaman_s', 'mod', 'arm', 'enlem', 'boylam', 'hiz_mps', 'heading_deg',
           'yaw_deg', 'yaw_hizi_dps', 'hedef_yon_deg', 'wp_yon_deg', 'wp_mesafe_m', 'batarya_V']


def baglan(adres):
    """Bağlan, araçtan heartbeat bekle, veri akışı iste."""
    m = mavutil.mavlink_connection(adres)
    print('Heartbeat bekleniyor:', adres)
    hb = m.wait_heartbeat(timeout=30)
    if hb is None:
        raise SystemExit('Heartbeat gelmedi. SITL açık mı, --out portu doğru mu?')
    print('Bağlandı: sistem', hb.get_srcSystem(), 'bileşen', hb.get_srcComponent(),
          '| mesaj id', hb.get_msgId(), '| araç tipi', hb.type, '| mod', mavutil.mode_string_v10(hb))
    # Not: pymavlink target_component'i 0 bırakır (0 = tüm bileşenler); komutlar yine kabul edilir.
    # Tüm akışları 4 Hz iste (MAVProxy zaten istiyor olabilir; zararı yok)
    m.mav.request_data_stream_send(m.target_system, m.target_component,
                                   mavutil.mavlink.MAV_DATA_STREAM_ALL, 4, 1)
    # BATTERY_STATUS (id 147) için 1 Hz aralık iste (1 000 000 µs)
    m.mav.command_long_send(m.target_system, m.target_component,
                            mavutil.mavlink.MAV_CMD_SET_MESSAGE_INTERVAL, 0,
                            147, 1_000_000, 0, 0, 0, 0, 0)
    return m


class Telemetri:
    """Gelen son değerleri tutar; satir() ile CSV satırı üretir."""

    def __init__(self):
        self.d = {k: '' for k in ALANLAR}
        self.son_hb = time.time()

    def isle(self, msg, m):
        t = msg.get_type()
        if t == 'HEARTBEAT':
            if msg.get_srcSystem() != m.target_system or msg.type == mavutil.mavlink.MAV_TYPE_GCS:
                return
            self.son_hb = time.time()
            self.d['mod'] = mavutil.mode_string_v10(msg)
            # TODO-1: base_mode içindeki MAV_MODE_FLAG_SAFETY_ARMED bitine bakarak 1 ya da 0 yazın
            self.d['arm'] = 1 if msg.base_mode&mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED else 0
        elif t == 'GLOBAL_POSITION_INT':
            # TODO-2: lat/lon degE7 -> derece; vx, vy cm/s -> yer hızı m/s; hdg cdeg -> derece
            #         (hdg bilinmiyorsa 65535 gelir, o zaman yazmayın)
            self.d['enlem'] = msg.lat/1e7
            self.d['boylam'] = msg.lon/1e7
            self.d['hiz_mps'] =round(math.hypot(msg.vx,msg.vy)/100,2)
            if msg.hdg !=65535:
              self.d['heading_deg'] = msg.hdg/100
        elif t == 'ATTITUDE':
            # TODO-3: yaw (rad) ve yawspeed (rad/s) -> derece ve derece/s
            self.d['yaw_deg'] = round(math.degrees(msg.yaw),1)
            self.d['yaw_hizi_dps'] = round(math.degrees(msg.yawspeed),1)
        elif t == 'NAV_CONTROLLER_OUTPUT':
            self.d['hedef_yon_deg'] = msg.nav_bearing                            # derece
            self.d['wp_yon_deg'] = msg.target_bearing                            # derece
            self.d['wp_mesafe_m'] = msg.wp_dist                                  # metre
        elif t == 'BATTERY_STATUS':
            # TODO-4: voltages[0] mV -> V (65535 = "bilinmiyor")
            if msg.voltages[0]!=65535:
             self.d['batarya_V'] = msg.voltages[0]/1000

    def satir(self, t):
        self.d['zaman_s'] = '%.1f' % t
        return [self.d[k] for k in ALANLAR]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--baglanti', default='udpin:127.0.0.1:14551')
    ap.add_argument('--csv', default='telemetri.csv')
    ap.add_argument('--sure', type=float, default=0, help='saniye (0 = Ctrl+C ile dur)')
    a = ap.parse_args()

    m = baglan(a.baglanti)
    tel = Telemetri()
    t0 = time.time()
    son_kayit = 0.0  # noqa  (TODO-5'te kullanın)
    with open(a.csv, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(ALANLAR)
        try:
            while a.sure == 0 or time.time() - t0 < a.sure:
                msg = m.recv_match(blocking=True, timeout=0.2)
                if msg is not None:
                    tel.isle(msg, m)
                simdi = time.time()
                # TODO-5: saniyede BİR kez (1 Hz) tel.satir(...) ile satırı alın,
                #         CSV'ye yazın (w.writerow), f.flush() yapın ve ekrana
                #         '$TEL,' ile başlayan satır olarak basın.
                if simdi - son_kayit >= 1.0:
                    son_kayit = simdi
                    r = tel.satir(simdi - t0)
                    w.writerow(r)
                    f.flush()
                    print('$TEL,' + ','.join(str(x) for x in r))
                if simdi - tel.son_hb > 5.0:
                    print('UYARI: 5 s araçtan heartbeat yok!')
        except KeyboardInterrupt:
            pass
    print('Kaydedildi:', a.csv)


if __name__ == '__main__':
    main()
