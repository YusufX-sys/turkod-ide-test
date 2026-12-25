"""Anlaşılmayan satır: ileti asıl nedeni söyler, öneri satırı gerçekten düzeltir (tyd/onarim.py)."""
import os
import random
import sys
import time
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide import ogrenme  # noqa: E402
from turkod_ide.diller.tyd_dili import dogrula  # noqa: E402
from turkod_ide.tyd.onarim import onar  # noqa: E402

SICAKLIK = 'sıcaklık = 35\n{}\n    yazdır "Çok sıcak!"\n{}\n    yazdır "Güzel hava"\n'
# (yanlış kod, beklenen hata kodu, hatanın satırı, öneriyle düzelen satır)
ORNEKLER = [
    ('Yazdır "Merhaba"\n', "TYD0140", 1, 'yazdır "Merhaba"'),
    ('yadzır "Merhaba"\n', "TYD0141", 1, 'yazdır "Merhaba"'),
    ('yaz "Merhaba"\n', "TYD0152", 1, 'yazdır "Merhaba"'),
    ('print("Merhaba", 3)\n', "TYD0152", 1, 'yazdır "Merhaba", 3'),
    ('yazdır Merhaba Dünya!\n', "TYD0153", 1, 'yazdır "Merhaba Dünya!"'),
    ('yazdır “Merhaba”\n', "TYD0144", 1, 'yazdır "Merhaba"'),
    ('yazdır Merhaba"\n', "TYD0143", 1, 'yazdır "Merhaba"'),
    ('yazdır "10 x 7 =, 10 * 7\n', "TYD0005", 1, 'yazdır "10 x 7 =", 10 * 7'),
    ('yazdır "10 x 7 =" 10 * 7\n', "TYD0148", 1, 'yazdır "10 x 7 =", 10 * 7'),
    ('yazdır("10 x 7 =", 10 * 7)\n', "TYD0149", 1, 'yazdır "10 x 7 =", 10 * 7'),
    ('yazdır 10 x 7\n', "TYD0147", 1, 'yazdır 10 * 7'),
    ('alan = 3\nyazdıralan\n', "TYD0142", 2, 'yazdır alan'),
    ('hesaplaalan = 3 * 3\nyazdır alan\n', "TYD0142", 1, 'hesapla alan = 3 * 3'),
    ('kullanmatematik\n', "TYD0142", 1, 'kullan matematik'),
    (SICAKLIK.format("eğer sıcaklık > 30", "değilse:"), "TYD0107", 2, "eğer sıcaklık > 30:"),
    (SICAKLIK.format("eğer sıcaklık > 30;", "değilse:"), "TYD0145", 2, "eğer sıcaklık > 30:"),
    (SICAKLIK.format("eğer sıcaklık > 30 ise:", "değilse:"), "TYD0151", 2, "eğer sıcaklık > 30:"),
    (SICAKLIK.format("eğer sıcaklık => 30:", "değilse:"), "TYD0146", 2, "eğer sıcaklık >= 30:"),
    (SICAKLIK.format("if sıcaklık == 30:", "değilse:"), "TYD0152", 2, "eğer sıcaklık = 30:"),
    (SICAKLIK.format("eğer sıcaklık > 30:", "deiğlse"), "TYD0141", 4, "değilse:"),
    (SICAKLIK.format("eğer sıcaklık > 30:", "else:"), "TYD0152", 4, "değilse:"),
    ('sayı = 1\niken sayı < 9:\n    sayı = sayı * 3\n', "TYD0150", 2, "sayı < 9 iken:"),
    ('tekrarla 5 kez:\n    yazdır 1\n', "TYD0150", 1, "5 kez tekrarla:"),
    ('for i in range(1, 6):\n    yazdır i\n', "TYD0152", 1, "aralık(1, 5) içindeki her i için:"),
    ('puan = 1\npuan += 5\n', "TYD0150", 2, "puan = puan + 5"),
    ('5 kez tekrarla:\nyazdır 1\n', "TYD0155", 2, "    yazdır 1"),
    ('x = 1\n  yazdır x\n', "TYD0159", 2, "yazdır x"),
    ('5 kez tekrarla:\n    yazdır 1\n   yazdır 2\n', "TYD0004", 3, "    yazdır 2"),
    ('notlar = liste(1, 2)\nyazdır toplam(notlar / uzunluk(notlar)\n', "TYD0104", 2,
     "yazdır toplam(notlar) / uzunluk(notlar)"),
    ('p = sözlük("a": 1)\np["b"] = 2\n', "TYD0156", 2, 'p.koy("b", 2)'),
    ('n = [1, 2]\n', "TYD0103", 1, "n = liste(1, 2)"),
    ('dene\n    yazdır 1 / 0\nolmazsa:\n    yazdır hata\n', "TYD0107", 1, "dene:"),
    ('dene:\n    yazdır 1 / 0\nolmasza:\n    yazdır hata\n', "TYD0141", 3, "olmazsa:"),
    ('tür Kedi\n    ad: yazı\n', "TYD0107", 1, "tür Kedi:"),
    ('x = 1,5\nyazdır x\n', "TYD0166", 1, "x = 1.5"),
    ('pencere Geri Sayım:\n    yazı "a"\n', "TYD0153", 1, 'pencere "Geri Sayım":'),
    ('p = 0\npencere "S":\n    yazı Puan:  + p\n', "TYD0153", 3, '    yazı "Puan: " + p'),
    ('ad = "\nyazdır ad\n', "TYD0005", 1, 'ad = ""'),
    ('komut f(a):\n    ve a\nyazdır f(1)\n', "TYD0141", 2, "    ver a"),
    ('komut f(a):\n    ver a\ntest "f":\n    doğrula f(3 = 3\n', "TYD0104", 4, "    doğrula f(3) = 3"),
    ('n = liste(1, 2)\nyazdır "En az:", en_küçük(n, "En çok:", en_büyük(n)\n', "TYD0104", 2,
     'yazdır "En az:", en_küçük(n), "En çok:", en_büyük(n)'),
    ('tür Kedi:\n    ad: yazı\n    komut ses():\n        ver "miyav"\nyazdır Kedi("Tekir".ses()\n', "TYD0104", 5,
     'yazdır Kedi("Tekir").ses()'),
    ('kullan oyun\nk = oyun.kare(1, 2)\nkomut her_kare(süre:\n    k.x = 3\n', "TYD0104", 3, "komut her_kare(süre):"),
    # türler ve başka dillerden alışkanlıklar
    ('tür Kedi:\n    can = 3\nk = Kedi()\nyazdır k.can\n', "TYD0180", 2, "    can: sayı = 3"),
    ('tür Kedi:\n    ad = "Mırmır"\nyazdır Kedi().ad\n', "TYD0180", 2, '    ad: yazı = "Mırmır"'),
    ('tür Kedi:\n    can sayı = 3\nyazdır Kedi().can\n', "TYD0180", 2, "    can: sayı = 3"),
    ('tür Kedi:\n    yazı ad\nyazdır Kedi("a").ad\n', "TYD0180", 2, "    ad: yazı"),
    ('tür Kedi:\n    can: sayı\n    ad\nk = Kedi(3, "a")\nyazdır k.ad\n', "TYD0180", 3, "    ad: yazı"),
    ('sınıf Kedi:\n    can: sayı = 3\nyazdır Kedi().can\n', "TYD0152", 1, "tür Kedi:"),
    ('tür Kedi:\n    can: sayı = 3\nk = yeni Kedi()\nyazdır k.can\n', "TYD0181", 3, "k = Kedi()"),
    ('l = liste(1)\nl.ekle 5\nyazdır l\n', "TYD0161", 2, "l.ekle(5)"),
    ('l = liste(1, 2)\nl.öğe(1) = 5\nyazdır l\n', "TYD0152", 2, "l.koy(1, 5)"),
    ('a = 4\neğer a eşit değil 3:\n    yazdır a\n', "TYD0152", 2, "eğer a <> 3:"),
    ('en-iyi = 3\n', "TYD0182", 1, "en_iyi = 3"),
    ('bitti? = doğru\n', "TYD0182", 1, "bitti = doğru"),
    # aynı satırda iki yanlış: tek öneri ikisini de düzeltir
    (SICAKLIK.format("eğer sıcakık > 30", "değilse:"), "TYD0107", 2, "eğer sıcaklık > 30:"),
    ('p = 0\npencere "S":\n    düğme "A"\n        tıklanınca:\n            p = 1\n', "TYD0107", 3,
     '    düğme "A":'),
]


PENCERE = 'puan = 0\npencere "S":\n    düğme "A":\n        {}\n        {}\n'
# Önerinin programın anlamını değiştirmemesi gereken yerler: (kod, satır, düzelen satır ya da
# None: öneri verilmez)
ANLAM = [
    ("x = 10\nx -= 3 - 1\nyazdır x\n", 2, "x = x - (3 - 1)"),
    ("i = 7\nfor i in range(3):\n    yazdır i\n", 2, "aralık(0, 2) içindeki her i için:"),
    ('for i in range(3):\n    yazdır "sayı {i}"\n', 1, "aralık(0, 2) içindeki her i için:"),
    ("for i in range(3):\n    yazdır 1\n", 1, "3 kez tekrarla:"),
    ("n = liste(1, 2)\nfor i in range(uzunluk(n)):\n    yazdır i\n", 2,
     "aralık(0, uzunluk(n) - 1) içindeki her i için:"),
    ("for i in range(0, 10, 2):\n    yazdır i\n", 1, None),
    ('a = "tuz and biber"\nif a == "tuz and biber":\n    yazdır 1\n', 2, 'eğer a = "tuz and biber":'),
    ("x = 5; y = 6\nyazdır x\n", 1, None),
    ("yazdır 1 # yorum\n", 1, None),
    ('komut oyun_bitti():\n    yazdır "Bitti"\noyun_bitti)\n', 3, "oyun_bitti()"),
    ("komut alan(en, boy):\n    ver en * boy\nyazdır alan3, 4)\n", 3, "yazdır alan(3, 4)"),
    ("l = liste(1, 2)\ni = 1\nl[i] = l[i] + 1\nyazdır l\n", 3, "l.koy(i, l.öğe(i) + 1)"),
    ("l = liste(1, 2)\nl[1] += 5\n", 2, None),
    ("n = liste(5, 6)\nyazdır n[0]\n", 2, "yazdır n.öğe(1)"),
    ("n = liste(5, 6)\nyazdır n[-1]\n", 2, None),
    ('ad = "Ece"\nyazdır {ad} geldi\n', 2, 'yazdır "{ad} geldi"'),
    ('ad = "Ece"\nyazdır "Merhaba", {ad}\n', 2, 'yazdır "Merhaba", "{ad}"'),
    ('p = sözlük("Ece": 90)\np.koy("Can": 60)\n', 2, 'p.koy("Can", 60)'),
    ("n = liste(1, 2)\nyazdır en küçük(n)\n", 2, "yazdır en_küçük(n)"),
    ("sabit GEÇME NOTU = 50\nyazdır GEÇME_NOTU\n", 1, "sabit GEÇME_NOTU = 50"),
    ('kullan oyun\noyun.ekran("Oyun", arka plan: "lacivert")\n', 2, 'oyun.ekran("Oyun", arka: "lacivert")'),
    ('puan = 5\npencere "S":\n    eğer puan >= 5:\n        yazdır "Harika!"\n', 4, '        yazı "Harika!"'),
    ('ad = "a"\nyazdırad + "!"\n', 2, 'yazdır ad + "!"'),
    ("yaş = 9\nyazdır yaz\n", 2, "yazdır yaş"),
    ('pencere "A":\n    yaz "merhaba"\n', 2, '    yazı "merhaba"'),
    ('ad = ""\npencere "A":\n    input ad\n', 3, "    giriş ad"),
    ('print("a", end="")\n', 1, 'yazdır "a"'),
    ("x = 10\nx *= 2 + 3\nyazdır x\n", 2, "x = x * (2 + 3)"),
    ("yazdır 1 // yorum\n", 1, None),
    ("x = 5\nyazdır x^2\n", 2, None),
    ("l = liste(liste(1))\nl[1][1] = 5\n", 2, None),
    ('tür Kedi:\n    ad: yazı\n    komut ses():\n        ver "a"\nyazdır Kedi("T").ses)\n', 5,
     'yazdır Kedi("T").ses()'),
    ('pencere "A":\n    göster "merhaba"\n', 2, '    yazı "merhaba"'),
    ('p = sözlük("Ece": 1)\np içindeki her ad için:\n    yazdır "{p.al[ad]}"\n', 3, None),   # pencere yok: "yazı" denmez
    # --- denetçinin önerileri
    ('kullan oyun\nk = oyun.resim(kedi.png, 1, 2)\n', 2, 'k = oyun.resim("kedi.png", 1, 2)'),
    ('kullan oyun\nt = oyun.yazı(Puan: 0, 16, 12, boyut: 26)\n', 2, 't = oyun.yazı("Puan: 0", 16, 12, boyut: 26)'),
    ('kullan oyun3b olarak oyun\nk = oyun.küp(-1,5, 0.5, 0)\n', 2, "k = oyun.küp(-1.5, 0.5, 0)"),
    ('komut f(a):\n    ver a\nyazdır f(1,5)\n', 3, "yazdır f(1.5)"),
    ('tür Kedi:\n    ad: yazı\nece = Kedi(Ece)\nyazdır ece.ad\n', 3, 'ece = Kedi("Ece")'),
    ("komut f(a, b: syı):\n    ver a + b\nyazdır f(1, 2)\n", 1, "komut f(a, b: sayı):"),
    ('stil büyük_yazı:\n    kalın\npencere "A":\n    yazı "a" ile stil büyük_yazi\n', 4,
     '    yazı "a" ile stil büyük_yazı'),
    ('yeni = ""\npencere "A":\n    giriş yni\n    yazı yeni\n', 3, "    giriş yeni"),
    ('komut f(a):\n    yazdır a\nver a\n', 3, "    ver a"),
    ('kullan oyun\nk = oyun.kare(1, 2)\nkomut her_kare(süre):\n    k.y = 1\nk.x = k.x + süre\n', 5,
     "    k.x = k.x + süre"),
    ('tür Kedi:\n    ad: yazı\nkomut ses():\n        yazdır bu.ad\n', 3, "    komut ses():"),
    # yanlış olan kullanımlar değil tanım
    ('aad = "Ece"\nyazdır ad\nyazdır "Merhaba {ad}"\n', 1, 'ad = "Ece"'),
    ('komut f(slam):\n    yazdır selam\n    yazdır selam\nf("a")\n', 1, "komut f(selam):"),
    ('tür Kedi:\n    yş: sayı\n    komut büyü():\n        bu.yaş = bu.yaş + 1\nk = Kedi(3)\nk.büyü()\nyazdır k.yaş\n', 2,
     "    yaş: sayı"),
    ("gün = 1\nyazdır vergün\n", 2, 'yazdır "vergün"'),
]


def uygula(kod, teshis):
    satirlar = kod.split("\n")
    s, bas, _s2, bit = teshis["oneriler"][0]["aralik"]
    satirlar[s - 1] = satirlar[s - 1][:bas - 1] + teshis["oneriler"][0]["metin"] + satirlar[s - 1][bit - 1:]
    return "\n".join(satirlar)


class Onarim(unittest.TestCase):
    def test_ornekler(self):
        for kod, beklenen, satir, dogru in ORNEKLER:
            with self.subTest(kod=kod):
                hatalar = [t for t in dogrula(kod).teshisler if t["onem"] == "hata"]
                self.assertEqual([(t["kod"], t["satir"]) for t in hatalar], [(beklenen, satir)],
                                 [t["mesaj"] for t in hatalar])
                yeni = uygula(kod, hatalar[0])
                self.assertEqual(yeni.split("\n")[satir - 1], dogru)
                self.assertEqual([t["mesaj"] for t in dogrula(yeni).teshisler if t["onem"] == "hata"], [])

    def test_oneri_anlami_degistirmez(self):
        for kod, satir, dogru in ANLAM:
            with self.subTest(kod=kod):
                hatalar = [t for t in dogrula(kod).teshisler if t["onem"] == "hata"]
                self.assertEqual(hatalar[0]["satir"], satir, hatalar[0]["mesaj"])
                if dogru is None:
                    self.assertEqual(hatalar[0]["oneriler"], [])
                    continue
                yeni = uygula(kod, hatalar[0])
                self.assertEqual(yeni.split("\n")[satir - 1], dogru)
                self.assertEqual([t["mesaj"] for t in dogrula(yeni).teshisler if t["onem"] == "hata"], [])

    def test_tanim_yanlissa_tek_ileti(self):
        kod = "pun = 0\n5 kez tekrarla:\n    puan = puan + 1\nyazdır puan\n"
        t = dogrula(kod).teshisler
        self.assertEqual([(x["kod"], x["satir"]) for x in t], [("TYD0165", 1)])
        for kod in ("a = 1\nyazdır b, b\n", "puan1 = 5\nyazdır puan2, puan2\n",       # tanımı unutulmuş
                    "puan = 1\nyazdır pun, pun, puan\n", "puan = 1\nyazdır pun\n"):
            with self.subTest(kod=kod):
                self.assertNotIn("TYD0165", [x["kod"] for x in dogrula(kod).teshisler])

    def test_cok_satirli_blok_disarida(self):
        t = dogrula("komut f(a):\n    yazdır a\neğer a > 1:\n    yazdır a\n").teshisler
        self.assertEqual([(x["kod"], x["satir"], x["oneriler"]) for x in t], [("TYD0155", 3, [])])
        self.assertIn("Altındaki satırları", t[0]["mesaj"])

    def test_dugmenin_icinde_iki_atama(self):
        kod = PENCERE.format("puan = puan + 1", "puan = puan * 2")
        for beklenen in ("TYD0525", "TYD0004"):
            hata = next(t for t in dogrula(kod).teshisler if t["oneriler"])
            self.assertEqual(hata["kod"], beklenen)
            kod = uygula(kod, hata)
        self.assertEqual(kod, PENCERE.format("tıklanınca:", "    puan = puan + 1\n            puan = puan * 2"))
        self.assertEqual(dogrula(kod).teshisler, [])

    def test_ayni_olay_iki_kez(self):
        kod = PENCERE.format("tıklanınca:\n            puan = 1", "tıklanınca:\n            puan = 2")
        self.assertEqual([t["kod"] for t in dogrula(kod).teshisler], ["TYD0526"])

    def test_hazir_komutun_adi(self):
        t = dogrula("n = liste(1, 2)\ntoplam = toplam(n)\nyazdır toplam\n").teshisler
        self.assertEqual((t[0]["kod"], t[0]["satir"]), ("TYD0219", 2))
        self.assertTrue(dogrula("toplam = 0\ntoplam = toplam + 1\nyazdır toplam\n").basarili)

    def test_cok_hatali_uzun_program_bekletmez(self):
        for kod in ("def f(a):\n" + "    if a == 1:\n        print(a)\n" * 150,
                    "komut f(a):\n" + "\teğer a = 1:\n\t\tyazdır a\n" * 500):
            bas = time.perf_counter()
            dogrula(kod)
            self.assertLess(time.perf_counter() - bas, 6)      # eskiden 10-20 sn; CI yavaş olabilir

    def test_iki_yanlis_iki_ileti(self):
        t = dogrula('Yazdır "a"\nyazdır "b"\nyazdır Merhaba Dünya\n').teshisler
        self.assertEqual([(x["kod"], x["satir"]) for x in t], [("TYD0140", 1), ("TYD0153", 3)])

    def test_onarilamayan_satir_kendi_iletisini_korur(self):
        t = dogrula("eğer = = :\n").teshisler
        self.assertTrue(t)
        self.assertFalse(dogrula("5 kez tekrarla:\n").basarili)

    def test_oneri_programi_bozmaz(self):
        """2026-12-22 incelemesi: önerinin sessizce yanlış program yaptığı ya da sağlam satırı suçladığı örnekler.
        (kod, satır, ileti kodu, önerinin metni; None = öneri yok)"""
        for kod, satir, ileti_kodu, metin in (
                # komutu çağıran satır komutun içine sokulmaz
                ('komut selamla(ad):\n    yazdır "Merhaba", ad\nselamla(ad)\n', 3, "TYD0201", '"ad"'),
                ("komut kare(sayı):\n    ver sayı * sayı\nyazdır kare(sayı)\n", 3, "TYD0201", '"sayı"'),
                ('komut selamla(ad):\n    yazdır ad\nselamla(ad)\nad = "Ece"\n', 3, "TYD0129", None),
                ("komut f(adet):\n    yazdır adet\ntür Kedi:\n    x: sayı = adet\n", 4, "TYD0201", None),
                # girdinin adı büyük harfle yazılmış: yazı değildir
                ("komut iki_kat(yaş):\n    ver yaş * 2\nyazdır iki_kat(Yaş: 9)\n", 3, "TYD0308", "yaş"),
                ("tür Kedi:\n    yaş: sayı\nk = Kedi(Yaş: 3)\n", 3, "TYD0308", "yaş"),
                ("kullan oyun\npuan = 5\nt = oyun.yazı(Puan: puan)\n", 3, "TYD0153", '"Puan: {puan}"'),
                ("kullan oyun\npuan = 5\nt = oyun.yazı(Puan: puan + 1, 16, 12, boyut: 26)\n", 3, "TYD0153",
                 't = oyun.yazı("Puan: {puan + 1}", 16, 12, boyut: 26)'),
                ("kullan oyun\ntop = oyun.daire(X: 100, Y: 200, yarıçap: 15)\n", 2, "TYD0303", None),
                ("tür Kedi:\n    ad: yazı\n    yaş: sayı = 1\nk = Kedi(Boy: 30)\n", 4, "TYD0312", None),
                ("kullan oyun\nk = oyun.resim(resimler/koşucu.png, 10, 20)\n", 2, "TYD0153", '"resimler/koşucu.png"'),
                ("kullan oyun\nk = oyun.resim(arka-plan.png, 10, 20)\n", 2, "TYD0153", '"arka-plan.png"'),
                ("kullan oyun\npuan = 0\nt = oyun.yazı(Puan: pun, 16, 12)\n", 3, "TYD0153",
                 't = oyun.yazı("Puan: {puan}", 16, 12)'),
                ("kullan oyun\nk = oyun.kare(100,200, 50)\n", 2, "TYD0303", None),
                ("kullan oyun\ntop = oyun.daire(1, 2)\ntop.vy = 5\n", 3, "TYD0306", None),
                ('sayı1 = ""\npencere "T":\n    giriş sayı1\n    giriş sayı2\n', 4, "TYD0507", None),
                ('ad = ""\npencere "T":\n    giriş ad\n    giriş adı\n', 4, "TYD0507", None),
                ("komut f(boy1, boy2):\n    yazdır boy1, boy2\nf(boy1: 4, boy3: 5)\n", 3, "TYD0308", None),
                ('kullan python "json"\nveri = yanıt.json()\n', 2, "TYD0201", None),
                ('komut merhaba(ad):\n    yazdır "M", ad\nkomut hoşça(ad):\n    yazdır "H", ad\nmerhaba(ad)\n', 5,
                 "TYD0201", '"ad"'),
                # ver'den sonrası çalışmaz: satır oraya taşınmaz
                ("komut kare(sayı):\n    ver sayı * sayı\nver kare(5)\n", 3, "TYD0203", None),
                ('sayi = 5\nkomut kare(sayı):\n    ver sayı * sayı\nyazdır "Sayı:", sayı\n', 4, "TYD0201", "sayi"),
                ('yaş = 9\neğer yas >= 7 ve yas <= 12:\n    yazdır "H"\n', 2, "TYD0201", "yaş"),
                ("puan = 0\nyazdır pun, pun\nyazdır pun\nyazdır puann, puann\nyazdır puann\n", 2, "TYD0201", "puan"),
                ('kullan python "json"\nyanıt = json.loads("1")\nyazdır yanit.json()\n', 3, "TYD0201", "yanıt"),
                # başka yerde tanımlı ad, tanım yanlışı sayılmaz
                ("puanı = 10\nkomut f():\n    puan = 0\n    puan = puan + 1\n    ver puan\nyazdır f()\nyazdır puan\n",
                 7, "TYD0201", "puanı"),
                ('kullan oyun\nkomut menü():\n    yazdır "m"\noyun.sahne("menü")\nmenu()\nmenu()\n', 5, "TYD0201",
                 "menü"),
                # anlaşılmayan satırda tanımlanmış olabilecek ad değiştirilmez
                ('puan = 100 200\npuan2 = 0\neğer puan > puan2\n    yazdır "K"\n', 3, "TYD0107", "eğer puan > puan2:"),
                ("komut toplama a:\n    ver a\nx = toplama(3\nyazdır x\n", 3, "TYD0104", "x = toplama(3)"),
                ('kullan oyun\n top = oyun.daire(300, 0, yarıçap: 15, renk: sarı")\n', 2, "TYD0143",
                 'top = oyun.daire(300, 0, yarıçap: 15, renk: "sarı")'),
                ('pencere "Oyun" olsun:\n    yazı "x"\n', 1, "TYD0151", 'pencere "Oyun":'),
                ('test "topla" yap:\n    doğrula 1 = 1\n', 1, "TYD0151", 'test "topla":'),
                ('pencere "S":\n    kutu ile genişlik 340 ise:\n        yazı "a"\n', 2, "TYD0151",
                 "    kutu ile genişlik 340:"),
                ('ad = "x"\npencere "S":\n    düğme ad ise:\n        tıklanınca:\n            yazdır 1\n', 3,
                 "TYD0151", "    düğme ad:"),
                ('komut böl(a, b):\n    ver a / b\ndene\n    Yazdır böl(10, 4)\nolmazsa:\n    yazdır "x"\n', 3,
                 "TYD0107", "dene:"),
                ('puan = 0\npencere "S":\n    düğme "A":\n        tıklanınca\n            puan = puan + 1\n'
                 '    düğme "B":\n        tıklanınca\n            puan = 0\n', 4, "TYD0107", "        tıklanınca:"),
                ('puan = 0\npencere "S":\n    düğme "A":\n            tıklanınca:\n            puan = 1\n', 4,
                 "TYD0155", "        tıklanınca:"),
                ('kitap = liste(\n    3, elma",\n    5, "armut")\n', 2, "TYD0143", '    3, "elma",'),
                ('l = liste(\n    "a",\n    -5, b",\n    "c")\n', 3, "TYD0143", '    -5, "b",'),
                ("yazdır 10:30\n", 1, "TYD0153", 'yazdır "10:30"'),
                ("yazdır 1. soru: 5 kere 6 kaç eder?\n", 1, "TYD0153", 'yazdır "1. soru: 5 kere 6 kaç eder?"'),
                ("can = 3\nyazdır Kalan: can hakkın var\n", 2, "TYD0153", 'yazdır "Kalan: can hakkın var"'),
                ("tür Kedi:\n    ad: yazı\nyazdır Kahraman: Kedi\n", 3, "TYD0153", 'yazdır "Kahraman: Kedi"'),
                ("puan = 0:\nyazdır puan\n", 1, "TYD0151", "puan = 0"),
                ('komut f(a):\n     eğer a > 1:\n        yazdır "a"\n    eğer a > 2:\n        yazdır "b"\nf(3)\n', 2,
                 "TYD0155", "    eğer a > 1:"),
                ('yazdır en_büyük("elma", "armut"\n', 1, "TYD0104", 'yazdır en_büyük("elma", "armut")'),
        ):
            with self.subTest(kod):
                t = [t for t in dogrula(kod).teshisler if t["onem"] == "hata"]
                bu = next((t for t in t if t["satir"] == satir), None)
                self.assertIsNotNone(bu, t)
                self.assertEqual((bu["kod"], (bu["oneriler"] or [{"metin": None}])[0]["metin"]), (ileti_kodu, metin))

    def test_saglam_satir_suclanmaz(self):
        for kod, satirlar in (
                ("komut kare a:\n    ver a * a\nkara = 3\nyazdır kare(4\n", {1, 4}),
                ('kullan oyun\nk = oyun.kare(1, 2)\nkomut her_kare(süre):\n    eğer oyun.tuş("sol"):\n        k.x = 1\n'
                 '    eğer oyun.tuş("sağ"):\n  = k.x = 3\n    k.y = 2\n', {7})):
            with self.subTest(kod):
                self.assertEqual({t["satir"] for t in dogrula(kod).teshisler if t["onem"] == "hata"}, satirlar)

    def test_nokta_virgul_karisinca_ayar_yaziya_katilmaz(self):
        t = dogrula('kullan oyun\nt = oyun.daire(300, 0. yarıçap: 15, renk: "sarı")\n').teshisler
        self.assertFalse([o for x in t for o in x["oneriler"] if '"0.' in o["metin"]], t)

    def test_kitaplik_uyesi_dosya_sanilmaz(self):
        t = dogrula("kullan tarih.bugün\nyazdır 1\n").teshisler
        self.assertFalse([o for x in t for o in x["oneriler"] if '"' in o["metin"]], t)

    def test_saglam_kod_onarilmaz(self):
        for g in ogrenme.GOREVLER:
            if g.get("dil") != "python":
                self.assertEqual(onar(g["cozum"]), (g["cozum"], []), g["kimlik"])

    def test_satir_sonlari_ve_satir_sayisi(self):
        t = dogrula('x = 1\r\nYazdır x\r\n').teshisler
        self.assertEqual((t[0]["kod"], t[0]["satir"], t[0]["oneriler"][0]["aralik"]), ("TYD0140", 2, [2, 1, 2, 7]))

    def test_bozuk_metinde_cokmez(self):
        rnd = random.Random(1923)
        parcalar = ["eğer", "x", "=", ":", "\n", "    ", "(", ")", '"', "kez", "tekrarla", "iken", "her",
                    "için", "içindeki", "[", "]", "{", "'", ",", "1", ";", "“", "yazdır", " ", "for", "+", "\t"]
        for _ in range(250):
            kod = "".join(rnd.choice(parcalar) for _ in range(rnd.randint(1, 40)))
            onarilan, _t = onar(kod)
            self.assertEqual(onarilan.count("\n"), kod.count("\n"))
            dogrula(kod)


class Supheliler(unittest.TestCase):
    """Doğru yazılmış ama büyük olasılıkla istenmeyen: hata değil, bilgi."""

    def kodlar(self, kod):
        s = dogrula(kod)
        self.assertTrue(s.basarili, [t["mesaj"] for t in s.teshisler])
        return [t["kod"] for t in s.teshisler]

    def test_harf_farki(self):
        self.assertEqual(self.kodlar("sayı = 1\nSayı = sayı * 3\nyazdır sayı\n"), ["TYD0906"])
        self.assertEqual(self.kodlar('tür Kedi:\n    ad: yazı\nkedi = Kedi("T")\nyazdır kedi.ad\n'), [])

    def test_eger_icinde_tanim(self):
        self.assertEqual(self.kodlar("p = 3\neğer p > 5:\n    r = 1\nyazdır r\n"), ["TYD0907"])
        self.assertEqual(self.kodlar("p = 3\neğer p > 5:\n    r = 1\ndeğilse:\n    r = 2\nyazdır r\n"), [])
        self.assertEqual(self.kodlar("p = 3\nr = 0\neğer p > 5:\n    r = 1\nyazdır r\n"), [])

    def test_dogru_programda_susar(self):
        for kod in (
            'x = 1\neğer x > 3:\n    ad = "a"\neğer x <= 3:\n    ad = "b"\nyazdır ad\n',
            'v = yanlış\neğer v:\n    ad = "a"\neğer v ve ad = "a":\n    yazdır 1\n',
            'x = 1\neğer x > 3:\n    ad = "a"\nkomut kur():\n    ad = "b"\nkur()\nyazdır ad\n',
            "komut f():\n    sonuç = 1\n    ver sonuç\nkomut g():\n    Sonuç = 2\n    ver 3\nyazdır f() + g()\n",
            'tür Kedi:\n    ad: yazı\n    komut ses():\n        yazdır "miyav"\ntür Köpek:\n    ad: yazı\n'
            '    komut ses():\n        ver "hav"\nKedi("a").ses()\nyazdır Köpek("b").ses()\n',
            "komut f():\n    yazdır 1\nkomut g(f):\n    yazdır f(\"a\")\ng(yazıya)\n",
        ):
            with self.subTest(kod=kod):
                self.assertEqual(self.kodlar(kod), [])

    def test_yazinin_icindeki_ad(self):
        self.assertEqual(self.kodlar('x = 1\neğer x > 3:\n    ad = "a"\nyazdır "Merhaba {ad}"\n'), ["TYD0907"])

    def test_cevapsiz_komut(self):
        self.assertEqual(self.kodlar('komut s(a):\n    yazdır a\nyazdır s("Ali")\n'), ["TYD0908"])
        self.assertEqual(self.kodlar('komut s(a):\n    yazdır a\ns("Ali")\n'), [])


    def test_virgullu_sayi(self):
        self.assertEqual(self.kodlar('yazdır "Boy:", 1,5\n'), ["TYD0909"])
        for kod in ("yazdır 1, 5\n", "yazdır 1,2,3\n", "yazdır liste(1,5)\n"):
            self.assertEqual(self.kodlar(kod), [])


class Denetle(unittest.TestCase):
    def ayrinti(self, kimlik, kod):
        s = ogrenme.denetle(kimlik, kod, kaydet=False)
        self.assertFalse(s["basarili"])
        return " ".join(s["ayrinti"])

    def test_editorle_ayni_ileti(self):
        for kod, *_ in ORNEKLER:
            h = next(t for t in dogrula(kod).teshisler if t["onem"] == "hata")
            self.assertEqual(self.ayrinti("merhaba", kod), f"{h['satir']}. satır: {h['mesaj']}")

    def test_suslu_parantezle_cozum(self):
        for kimlik, kod in (("degerler", 'ad = "Ece"\nyaş = 9\nyazdır "{ad} {yaş} yaşında"\n'),
                            ("carpim", 'yazdır "10 x 7 = {10 * 7}"\n')):
            s = ogrenme.denetle(kimlik, kod, kaydet=False)
            self.assertTrue(s["basarili"], s)

    def test_tek_harf_farki(self):
        kod = next(g for g in ogrenme.GOREVLER if g["kimlik"] == "karne")["cozum"]
        self.assertIn("I yerine İ yaz", self.ayrinti("karne", kod.replace("İyi", "Iyi")))

    def test_oyun_puan_git_istemez(self):
        kod = next(g for g in ogrenme.GOREVLER if g["kimlik"] == "oyun_puan")["cozum"]
        yeni = kod.replace("top.git(rastgele(20, 580), 0)", "top.x = rastgele(20, 580)\n        top.y = 0")
        self.assertNotEqual(yeni, kod)
        s = ogrenme.denetle("oyun_puan", yeni, kaydet=False)
        self.assertTrue(s["basarili"], s)

    def test_ver_unutulmus(self):
        kod = next(g for g in ogrenme.GOREVLER if g["kimlik"] == "selamla")["cozum"]
        self.assertIn("ver kullan", self.ayrinti("selamla", kod.replace("ver selam", "yazdır selam")))

    def test_yazim_farki(self):
        f = ogrenme._yazim_farki
        self.assertEqual(f("Üzgünüm", "Üzgünüm"), "")
        self.assertIn("Üzgünüm", f("Üzgünüm", "Uzgunum"))
        self.assertIn("Tekir: miyav!".split()[1], f("Tekir: miyav!", "Tekir: myiav!"))
        self.assertEqual(f("25", "64"), "")
        self.assertEqual(f("Geçti", "Kaldı"), "")
        self.assertEqual(f("Ali 1975", "Ali 1976"), "")


if __name__ == "__main__":
    unittest.main()
