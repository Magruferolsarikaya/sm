"""FISHIDA Hafta 3 - Gorev 2 (BASLANGIC DOSYASI): goruntude kirmizi hedefi bulma (Gorev 3 mantigi).
Kullanim:  python3 kirmizi_hedef.py goruntuler/*.jpg
Her goruntu icin: maske -> acma/kapama -> en buyuk kontur -> alan orani -> merkez -> e_x.
Isaretli goruntuler cikti/ klasorune yazilir."""
import sys
import os
import cv2
import numpy as np

# HSV esikleri (OpenCV olcegi: H 0-179, S 0-255, V 0-255)
# Kirmizi ton cemberin iki ucunda: 0'a yakin ve 179'a yakin. Iki aralik gerekir.
ALT_KIRMIZI = ((0, 120, 70), (8, 255, 255))
UST_KIRMIZI = ((170, 120, 70), (179, 255, 255))  # TODO 1: kirmizinin ust araligini yazin (ipucu: 179'a yakin tonlar)
ALAN_ESIGI = 0.003          # KTR Denklem 3: kontur alani / goruntu alani >= 0,003
CEKIRDEK = np.ones((5, 5), np.uint8)


def kirmizi_maske(bgr):
    """BGR goruntuden temizlenmis kirmizi maske (0/255) dondurur."""
    # TODO 2: BGR -> HSV cevirin (cv2.cvtColor).
    hsv=cv2.cvtColor(bgr,cv2.COLOR_BGR2HSV)
    m1=cv2.inRange(hsv,ALT_KIRMIZI[0],ALT_KIRMIZI[1])
    m2=cv2.inRange(hsv,UST_KIRMIZI[0],UST_KIRMIZI[1])
    maske=cv2.bitwise_or(m1,m2)
    maske=cv2.morphologyEx(maske,cv2.MORPH_OPEN,CEKIRDEK)
    maske=cv2.morphologyEx(maske,cv2.MORPH_CLOSE,CEKIRDEK,iterations=3)
    return maske


    # TODO 3: iki araligi cv2.inRange ile ayri ayri maskeleyin, cv2.bitwise_or ile birlestirin.
    # TODO 4: once acma (cv2.MORPH_OPEN), sonra kapama (cv2.MORPH_CLOSE) uygulayin (CEKIRDEK ile).
    #         Kapamada iterations=3 verin; hedef_2'deki parlak cizgiyi tek gecis kapatmaya yetmez.
   


def hedef_bul(bgr):
    """Hedef bulunursa sozluk, bulunamazsa None dondurur."""
    h, w = bgr.shape[:2]
    maske = kirmizi_maske(bgr)
    konturlar, _ = cv2.findContours(maske, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not konturlar:
        return None, maske
    max_kontur=max(konturlar,key=cv2.contourArea)
    alan=cv2.contourArea(max_kontur)
    oran=alan/(w*h)
    if oran< ALAN_ESIGI:
        return None,maske
    M=cv2.moments(max_kontur)
    xc=M['m10']/M['m00']
    yc=M['m01']/M['m00']
    e_x=xc-w/2
    if e_x>0:
        yon='SAGA'
    else:
        yon ='SOLA'
    # TODO 5: en buyuk konturu bulun (max(..., key=cv2.contourArea)) ve alanini hesaplayin.
    # TODO 6: alan / (w * h) < ALAN_ESIGI ise (None, maske) dondurun.
    # TODO 7: cv2.moments ile merkez: xc = M10 / M00, yc = M01 / M00
    # TODO 8: e_x = xc - w / 2 ; e_x > 0 ise yon = 'SAGA', degilse 'SOLA'  
    return dict(kontur=max_kontur, alan=alan, oran=oran, xc=xc, yc=yc, e_x=e_x, yon=yon), maske


def isaretle(bgr, sonuc):
    out = bgr.copy()
    h, w = out.shape[:2]
    cv2.line(out, (w // 2, 0), (w // 2, h), (255, 255, 255), 2)
    if sonuc is None:
        cv2.putText(out, 'HEDEF YOK', (40, 80), cv2.FONT_HERSHEY_SIMPLEX, 2.0, (0, 0, 255), 4)
        return out
    cv2.drawContours(out, [sonuc['kontur']], -1, (0, 255, 0), 4)
    c = (int(round(sonuc['xc'])), int(round(sonuc['yc'])))
    cv2.circle(out, c, 10, (0, 255, 255), -1)
    cv2.line(out, (w // 2, c[1]), c, (0, 255, 255), 3)
    yazi = f"e_x = {sonuc['e_x']:+.0f} px  {sonuc['yon']}  oran = {sonuc['oran']:.4f}"
    cv2.putText(out, yazi, (40, 80), cv2.FONT_HERSHEY_SIMPLEX, 1.6, (0, 255, 255), 4)
    return out


def main(dosyalar):
    os.makedirs('cikti', exist_ok=True)
    for yol in dosyalar:
        bgr = cv2.imread(yol)
        if bgr is None:
            print(f'{yol}: okunamadi'); continue
        h, w = bgr.shape[:2]
        sonuc, maske = hedef_bul(bgr)
        ad = os.path.splitext(os.path.basename(yol))[0]
        cv2.imwrite(os.path.join('cikti', ad + '_maske.png'), maske)
        cv2.imwrite(os.path.join('cikti', ad + '_isaretli.jpg'), isaretle(bgr, sonuc))
        if sonuc is None:
            print(f'{ad}: {w}x{h}  HEDEF YOK')
        else:
            print(f"{ad}: {w}x{h}  alan={sonuc['alan']:.0f} px  oran={sonuc['oran']:.4f}  "
                  f"Xc={sonuc['xc']:.1f}  Yc={sonuc['yc']:.1f}  e_x={sonuc['e_x']:+.1f} px  -> {sonuc['yon']} don")


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('Kullanim: python3 kirmizi_hedef.py goruntuler/*.jpg'); sys.exit(1)
    main(sys.argv[1:])
