"""Tam kitaptan (belgeler/TurKod_ile_Kodlama_Macerasi.pdf) üç ayrı kitap üretir:

  1. TürKod'a Giriş ve IDE   (Bölüm 1-4, 20, 21)  belgeler/TurKod_Giris_ve_IDE.pdf
  2. TürKod Dili             (Bölüm 5-19)         belgeler/TurKod_Dili.pdf
  3. TYD: Türkçe Yazılım Dili (Bölüm 22)          belgeler/TYD_Turkce_Yazilim_Dili.pdf

Tam kitap asıl kaynaktır ve olduğu gibi kalır (isteyen hepsini tek kitapta okur). Her
kitabın kapağında "N. Kitap" yazar; "Merhaba, ben Kodi!" sayfası, kendi İçindekiler'i
(ve varsa bölümün ayrıntılı içindekiler sayfası), 1'den başlayan sayfa numaraları ve
sertifika sayfası vardır. Bölüm numaraları tam kitaptakiyle aynı kalır.

Tam kitap her değiştiğinde (kilavuz_ekle.py'den sonra) bunu da çalıştırın:
    python tools/kitap/kitaplari_bol.py            # üç kitabı belgeler/ içine yazar
    python tools/kitap/kitaplari_bol.py --png DIR  # kapak ve içindekileri PNG'ye çizer
"""
import argparse
import json
import re
import sys
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kitap_araclari as k  # noqa: E402
import kilavuz_ekle as ke  # noqa: E402

KITAPLAR = [
    ("TurKod_Giris_ve_IDE.pdf", 1, "TürKod'a Giriş ve IDE", [1, 2, 3, 4, 20, 21]),
    ("TurKod_Dili.pdf", 2, "TürKod Dili", list(range(5, 20))),
    ("TYD_Turkce_Yazilim_Dili.pdf", 3, "TYD: Türkçe Yazılım Dili", [22]),
]
SON_BOLUM = 22
ESLEME_DOSYASI = "kitap_sayfalari.json"
SERI_NOTU = ("Bu seride üç kitap var: TürKod'a Giriş ve IDE, TürKod Dili ve TYD. Üçünü bir arada "
             "okumak istersen TürKod'da Öğren menüsünden kitabı açarken \"tam kitap\"ı seç.")


def bolum_araliklari(doc):
    """{bölüm no: (ilk, son+1)} 0 tabanlı; bölüm, sonraki bölüme ya da sertifikaya kadar sürer."""
    baslar = {n: ke.bolum_sayfasi(doc, n) for n in range(1, SON_BOLUM + 1)}
    if min(baslar.values()) < 0:
        raise SystemExit(f"Bölümü bulunamadı: {[n for n, i in baslar.items() if i < 0]}")
    sertifika = k.sayfa_bul(doc, ke.SERTIFIKA_METNI)
    sirali = sorted(baslar.values()) + [sertifika]
    return {n: (i, sirali[sirali.index(i) + 1]) for n, i in baslar.items()}, sertifika


def bolum_adlari(doc, toc_no):
    adlar = {}
    for g in ke.toc_girdilerini_oku(doc[toc_no]):
        m = re.match(r"(\d+)\. (.+)", g)
        if m:
            adlar[int(m.group(1))] = g
    return adlar


def kapak(page, no, ad):
    """Kapağa, alt başlığın altına "N. KİTAP" hapı ve kitabın adı."""
    k.fontlari_ekle(page)
    hap = f"{no}. KİTAP"
    w = k.FONTLAR["DejaVuSans-Bold"].text_length(hap, fontsize=10) + 26
    orta = page.rect.width / 2
    page.draw_rect(pymupdf.Rect(orta - w / 2, 306, orta + w / 2, 326), color=None,
                   fill=k.renk(k.PEMBE), radius=0.5)
    k.yaz(page, orta - w / 2 + 13, 319.6, hap, "DejaVuSans-Bold", 10, 0xFFFFFF)
    boyut = 21
    aw = k.FONTLAR["DejaVuSans-Bold"].text_length(ad, fontsize=boyut)
    k.yaz(page, orta - aw / 2, 356, ad, "DejaVuSans-Bold", boyut, 0xFFFFFF)


def icindekiler(page, girdiler):
    s = k.Sayfa(page, "İçindekiler")
    s.ust("EK", "İçindekiler", "Sertifikan son sayfada seni bekliyor!")
    aralik = min(27.0, (640.0 - 155.0) / max(1, len(girdiler) - 1))
    for j, (baslik, sayi) in enumerate(girdiler):
        y = 154.0 + j * aralik
        k.yaz(page, k.SOL, y, baslik, "DejaVuSans-Bold", 11.6, k.METIN)
        w = k.FONTLAR["DejaVuSans-Bold"].text_length(sayi, fontsize=11.6)
        k.yaz(page, k.SAG - w, y, sayi, "DejaVuSans-Bold", 11.6, k.METIN)
    s.y = 154.0 + (len(girdiler) - 1) * aralik + 22
    s.kutu("bilgi", SERI_NOTU, "Üç kitap, bir macera")


def kitap_uret(kaynak_yol, cikti_yol, no, ad, bolumler):
    doc = pymupdf.open(kaynak_yol)
    araliklar, sertifika = bolum_araliklari(doc)
    toc_no = k.sayfa_bul(doc, ke.TOC_METNI)
    merhaba = k.sayfa_bul(doc, ke.MERHABA_METNI)
    adlar = bolum_adlari(doc, toc_no)
    ayrintili = [b for b in ke.BOLUMLER if b.no in bolumler]
    sablon = k.sayfa_bul(doc, ke.SABLON_METNI)

    # Yeni sayfalar belgenin sonuna eklenir (eski numaralar kaymasın), sonra select() dizer.
    yeni_toc = len(doc)
    k.bos_sayfa_ekle(doc, sablon, -1)          # -1: belgenin sonuna
    yeni_ayrintili = []
    for _b in ayrintili:
        yeni_ayrintili.append(len(doc))
        k.bos_sayfa_ekle(doc, sablon, -1)
    sira = [0, merhaba, yeni_toc] + yeni_ayrintili
    for n in bolumler:
        sira += list(range(*araliklar[n]))
    sira.append(sertifika)
    yeni = {eski: i for i, eski in enumerate(sira)}

    girdiler = [("Merhaba, ben Kodi!", "2"),
                ("İçindekiler", f"3-{3 + len(ayrintili)}" if ayrintili else "3")]
    girdiler += [(adlar[n], str(yeni[araliklar[n][0]] + 1)) for n in bolumler]
    girdiler.append(("Sertifika", str(len(sira))))
    icindekiler(doc[yeni_toc], girdiler)
    for b, sayfa in zip(ayrintili, yeni_ayrintili):
        ke.ayrintili_icindekiler(doc[sayfa], yeni[araliklar[b.no][0]], b)
    kapak(doc[0], no, ad)

    doc.select(sira)
    for i, page in enumerate(doc):
        if i:
            k.sayfa_numarasi_yaz(page, i + 1)
    doc.subset_fonts()
    gecici = str(cikti_yol) + ".yeni.pdf"
    doc.save(gecici, garbage=3, deflate=True)
    doc.close()
    Path(gecici).replace(cikti_yol)
    # Tam kitabın sayfası -> bu kitabın sayfası (1 tabanlı): [tam ilk, tam son, bu kitaptaki ilk]
    esleme = [[araliklar[n][0] + 1, araliklar[n][1], yeni[araliklar[n][0]] + 1] for n in bolumler]
    return len(sira), [g for g in girdiler], esleme


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--girdi", default=str(k.KITAP))
    ap.add_argument("--klasor", default=str(k.KITAP.parent))
    ap.add_argument("--png", default=None)
    a = ap.parse_args()
    eslemeler = {}
    for dosya, no, ad, bolumler in KITAPLAR:
        yol = Path(a.klasor) / dosya
        sayfa, girdiler, eslemeler[dosya] = kitap_uret(a.girdi, yol, no, ad, bolumler)
        print(f"{no}. kitap {dosya}: {sayfa} sayfa; "
              + ", ".join(f"{b.split('. ')[0]}→s.{s}" for b, s in girdiler if b[0].isdigit()))
        if a.png:
            Path(a.png).mkdir(parents=True, exist_ok=True)
            d = pymupdf.open(yol)
            for i in (0, 2):
                d[i].get_pixmap(dpi=70).save(str(Path(a.png) / f"k{no}_s{i + 1}.png"))
            d.close()
    # Program (Kodi, öğrenme kipi) tam kitabın sayfasını verir; bu dosyayla o sayfayı
    # içeren kitabı ve oradaki sayfayı bulur (yardim.dart kitapSayfasiBul).
    (Path(a.klasor) / ESLEME_DOSYASI).write_text(
        json.dumps(eslemeler, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{ESLEME_DOSYASI} yazıldı.")


if __name__ == "__main__":
    main()
