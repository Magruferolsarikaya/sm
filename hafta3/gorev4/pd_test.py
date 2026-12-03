"""pd_kontrol.py'yi ROS olmadan test eder. Kullanim: python3 pd_test.py
Beklenen degerler foydeki B2 ve B3 sorularindan gelir."""
import math
from pd_kontrol import aci_sar, pd_komut

def yakin(a, b, tol=1e-3):
    return abs(a - b) < tol

testler = [
    ('340 der sarilinca -20',  yakin(math.degrees(aci_sar(math.radians(340))), -20)),
    ('-340 der sarilinca +20', yakin(math.degrees(aci_sar(math.radians(-340))), 20)),
    ('-210 der sarilinca +150', yakin(math.degrees(aci_sar(math.radians(-210))), 150)),
    ('B3a: kirpma +0,8',      yakin(pd_komut(math.radians(25), 0.10, 30), 0.8)),
    ('B3b: 0,208 rad/s',      yakin(pd_komut(math.radians(8), 0.20, 6), 0.208)),
    ('B3c: -0,500 rad/s',     yakin(pd_komut(math.radians(-12), -0.05, 9), -0.500)),
    ('negatif kirpma -0,8',   yakin(pd_komut(math.radians(-90), 0.0, 50), -0.8)),
]
for ad, sonuc in testler:
    print(('GECTI ' if sonuc else 'KALDI ') + ad)
print(f"{sum(s for _, s in testler)}/{len(testler)} test gecti")
