#!/usr/bin/env python3
"""FISHIDA Hafta 2 - $TEL telemetri satirlarini okur ve ozet cikarir.

Kullanim:  python3 tel_oku.py ornek_telemetri.csv

DIKKAT: ornek_telemetri.csv bir ORNEK dosyadir. Alan sirasi takimin gercek
21 alanli $TEL satiri degildir. Ornek alan sirasi:
  $TEL,zaman_s,enlem,boylam,hiz_mps,heading_deg,hedef_yon_deg,batarya_V,mod,gorev
"""
import math
import sys

R_DUNYA = 6371000.0  # metre, Dunya yaricapi (sunumdaki Haversine ile ayni)

# Ornek dosyadaki alanlarin sira numaralari ($TEL = 0)
ALAN_ZAMAN = 1
ALAN_ENLEM = 2
ALAN_BOYLAM = 3
ALAN_HIZ = 4
ALAN_BATARYA = 7


def haversine(enlem1, boylam1, enlem2, boylam2):
    """Iki GPS noktasi arasindaki mesafe (metre)."""
    p1 = math.radians(enlem1)
    p2 = math.radians(enlem2)
    dp = math.radians(enlem2 - enlem1)
    dl = math.radians(boylam2 - boylam1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R_DUNYA * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def main():
    dosya = sys.argv[1] if len(sys.argv) > 1 else "ornek_telemetri.csv"

    gerilimler = []
    konumlar = []      # (zaman, enlem, boylam)
    satir_sayisi = 0
    fix_yok = 0

    with open(dosya, encoding="utf-8") as f:
        for satir in f:
            satir = satir.strip()
            if not satir.startswith("$TEL"):
                continue          # yorum ya da baska tur satir: atla
            alanlar = satir.split(",")
            satir_sayisi += 1

            gerilimler.append(float(alanlar[ALAN_BATARYA]))

            enlem = float(alanlar[ALAN_ENLEM])
            boylam = float(alanlar[ALAN_BOYLAM])
            if enlem == 0.0 and boylam == 0.0:
                fix_yok += 1      # GPS fix yok: konumu kullanma
                continue
            konumlar.append((float(alanlar[ALAN_ZAMAN]), enlem, boylam))

    print(f"Okunan $TEL satiri : {satir_sayisi}")
    print(f"GPS fix olmayan    : {fix_yok}")
    print(f"Batarya en dusuk   : {min(gerilimler):.2f} V")
    print(f"Batarya en yuksek  : {max(gerilimler):.2f} V")
    print(f"Batarya ortalama   : {sum(gerilimler) / len(gerilimler):.2f} V")

    t1, e1, b1 = konumlar[0]
    t2, e2, b2 = konumlar[-1]
    d = haversine(e1, b1, e2, b2)
    print(f"Ilk ve son fix arasi: {d:.1f} m ({t1:.0f} s -> {t2:.0f} s)")

    # GOREV: buraya bir istatistik daha ekleyin (ornegin en yuksek hiz).


if __name__ == "__main__":
    main()
