"""Gorev 4 (BASLANGIC): teknenin Gorev 1 PD yasasi, ROS'tan bagimsiz.
Once bunu doldurun ve 'python3 pd_test.py' ile test edin; sonra pakete kopyalayin.

KTR Denklem 1-2:  df = min(1, d / 15)
                  u  = Kp * df * e  -  Kd * w_z ,   |u| <= 0,8 rad/s
VARSAYIM: e derece, w_z rad/s (KTR birim yazmiyor)."""
import math


def aci_sar(a):
    """Radyan aciyi [-pi, pi) araligina getirir. Ornek: aci_sar(math.radians(340)) -> -20 derece."""
    
    # TODO 1 (ipucu: % operatoru)
    return (a+math.pi)%(2*math.pi)-math.pi


def mesafe_faktoru(d_m, d_ref_m=15.0):
    # TODO 2

    return min(1.0,d_m/d_ref_m)


def pd_komut(e_rad, w_z, d_m, kp=0.07, kd=0.08, u_max=0.8, d_ref_m=15.0):
    """Aci hatasindan (radyan) acisal hiz komutu (rad/s). Formul derece ister: math.degrees."""
    # TODO 3: u'yu hesaplayin ve [-u_max, u_max] araligina kirpin.
    df=mesafe_faktoru(d_m,d_ref_m)
    u=kp*df*math.degrees(e_rad)-kd*w_z
    return max(-u_max,min(u_max,u))


def kontrol_adimi(x, y, theta, w_z, hedef, p):
    """Bir kontrol adimi. Dondurur: (v, w, vardi_mi, d_m, e_rad)"""
    dx = hedef[0] - x
    dy = hedef[1] - y
    d_m = math.hypot(dx, dy) * p['olcek']
    if d_m < p['varis_m']:
        return 0.0, 0.0, True, d_m, 0.0
    bearing = math.atan2(dy, dx)          # turtlesim: x ekseninden, saat yonu tersi pozitif
    e = bearing - theta
    if p['aci_sarma']:
        e = aci_sar(e)
    w = pd_komut(e, w_z, d_m, p['kp'], p['kd'], p['u_max'], p['df_m'])
    return p['v_max'], w, False, d_m, e
