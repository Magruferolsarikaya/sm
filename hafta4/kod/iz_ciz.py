#!/usr/bin/env python3
"""FISHIDA Hafta 4 - Görev 3 ve 4: CSV'deki izi metre cinsinden çiz.

    python3 iz_ciz.py auto.csv                       -> iz.png
    python3 iz_ciz.py auto.csv pd_a.csv pd_b.csv -o karsilastirma.png
"""
import argparse
import csv
import math

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

R = 6371000.0
WP = [(36.850450, 30.650000), (36.850450, 30.650562),
      (36.850000, 30.650562), (36.850000, 30.650000)]
LAT0, LON0 = 36.850000, 30.650000   # yerel eksen başlangıcı (WP4 = başlangıç)


def yerel(lat, lon):
    """Enlem/boylamı başlangıca göre doğu (x) ve kuzey (y) metreye çevir (düz dünya yaklaşımı)."""
    # TODO: x = doğuya metre, y = kuzeye metre.
    #   y = R * (enlem farkı, radyan)
    #   x = R * cos(LAT0) * (boylam farkı, radyan)
    y=R*math.radians(lat-LAT0)
    x=R*math.cos(math.radians(LAT0))*math.radians(lon-LON0)

    return x,y


def oku(yol):
    xs, ys = [], []
    with open(yol) as f:
        for r in csv.DictReader(f):
            if r['enlem'] and r['boylam']:
                x, y = yerel(float(r['enlem']), float(r['boylam']))
                xs.append(x)
                ys.append(y)
    return xs, ys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('csv', nargs='+')
    ap.add_argument('-o', '--cikti', default='iz.png')
    a = ap.parse_args()

    fig, ax = plt.subplots(figsize=(6, 6))
    for k, (la, lo) in enumerate(WP, 1):
        x, y = yerel(la, lo)
        ax.add_patch(plt.Circle((x, y), 2.0, fill=False, ls='--', color='gray'))
        ax.annotate('WP%d' % k, (x, y), textcoords='offset points', xytext=(6, 6))
    for yol in a.csv:
        xs, ys = oku(yol)
        ax.plot(xs, ys, marker='.', ms=3, lw=1, label='%s (%d satır)' % (yol, len(xs)))
    ax.set_aspect('equal')
    ax.set_xlabel('Doğu (m)')
    ax.set_ylabel('Kuzey (m)')
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)
    ax.set_title('Tekne izi (1 Hz CSV), kesikli daire = 2 m varış eşiği', fontsize=9)
    fig.tight_layout()
    fig.savefig(a.cikti, dpi=120)
    print('Kaydedildi:', a.cikti)


if __name__ == '__main__':
    main()
