"""FISHIDA Hafta 3 - Gorev 1: $TEL kaydinin ozeti (BASLANGIC DOSYASI).
Kullanim: python3 tel_ozet.py tel_ornek.csv
'# TODO' yazan yerleri siz dolduracaksiniz. Baska yerleri de degistirebilirsiniz."""
import sys
import math

# ORNEK alan sirasi. Gercek 21 alanin sirasi yazilim ekibinden alinacak.
ALANLAR = ['t_s', 'enlem', 'boylam', 'fix', 'uydu', 'hiz_mps', 'heading_deg', 'hedef_yon_deg',
           'hedef_mesafe_m', 'wp', 'bat_V', 'cmd_v', 'cmd_w', 'mod', 'gorev', 'durum',
           'pwm_sol', 'pwm_sag', 'lidar_min_m', 'jetson_C', 'hata']
METIN_ALANLAR = {'mod', 'durum'}      # bunlar sayiya cevrilmez
R_DUNYA = 6371000.0                   # m


def satir_ayristir(satir):
    """'$TEL,...' satirini {alan_adi: deger} sozlugune cevirir. Bozuk satirda None dondurur."""
    satir = satir.strip()
    if not satir.startswith('$TEL,'):
        return None
    parcalar = satir.split(',')[1:]
    # TODO 1: parca sayisi ALANLAR'in uzunluguna esit degilse None dondurun.
    if len(parcalar)!=len(ALANLAR):
        return None;
    kayit = {}
    # TODO 2: float() bozuk bir degerde ValueError firlatir. try/except ile yakalayip None dondurun.
    try:
     for ad, deger in zip(ALANLAR, parcalar):
      kayit[ad] = deger if ad in METIN_ALANLAR else float(deger)
    except ValueError:
     return None
    return kayit

def haversine_m(lat1, lon1, lat2, lon2):
    """Iki GPS noktasi arasindaki mesafe (m). Acilar derece gelir; math.radians ile cevirin."""
    # TODO 3: Haversine formulunu yazin (foydeki B1 sorusundaki formul).
    p1,p2=math.radians(lat1),math.radians(lat2)
    dp=math.radians(lat2-lat1)
    dl=math.radians(lon2-lon1);
    a=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2

    return 2*R_DUNYA*math.atan2(math.sqrt(a),math.sqrt(1-a))


def istatistik(degerler):
    """(en kucuk, en buyuk, ortalama) dondurur."""
    # TODO 4
    if not degerler:
     return 0.0, 0.0, 0.0
    return min(degerler),max(degerler),sum(degerler)/len(degerler)


def main(dosya):
    kayitlar, bozuk = [], []
    with open(dosya) as f:
        for no, satir in enumerate(f, 1):
            k = satir_ayristir(satir)
            if k is None:
                bozuk.append(no)
            else:
                kayitlar.append(k)
    print(f'Gecerli satir: {len(kayitlar)}   bozuk satir: {len(bozuk)} -> satir no {bozuk}')
    print(f"{'alan':<16}{'min':>10}{'maks':>10}{'ort':>10}")
    for ad in ['hiz_mps', 'heading_deg', 'hedef_mesafe_m', 'bat_V', 'cmd_w', 'pwm_sol', 'pwm_sag', 'lidar_min_m', 'jetson_C']:
        mn, mx, ort = istatistik([k[ad] for k in kayitlar])
        print(f'{ad:<16}{mn:>10.2f}{mx:>10.2f}{ort:>10.2f}')
    yol = 0.0
    # TODO 5: ardisik iki kaydin konumlari arasindaki Haversine mesafelerini toplayin.
    #         Ipucu: for a, b in zip(kayitlar, kayitlar[1:]):
    for a,b in zip(kayitlar,kayitlar[1:]):
       yol +=haversine_m(a['enlem'],a['boylam'],b['enlem'],b['boylam'])
    sure = kayitlar[-1]['t_s'] - kayitlar[0]['t_s']
    print(f'Toplam yol: {yol:.1f} m   sure: {sure:.0f} s')
    # TODO 6: hiz_mps ortalamasi x sure degerini hesaplayip 'Toplam yol' ile karsilastiran bir satir yazdirin.
    _, _, ort_hiz=istatistik([k['hiz_mps'] for k in kayitlar])
    tahmini=ort_hiz*sure
    fark=tahmini-yol
    print(f'hizxsure:{tahmini:.1f} m GPS yolu:{yol:.1f} m fark:{fark:.1f} m')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'tel_ornek.csv')
