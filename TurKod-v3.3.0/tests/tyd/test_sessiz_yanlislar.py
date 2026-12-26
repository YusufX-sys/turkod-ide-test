"""Yazılışı doğru ama işi yapmayan programlar: hiç çalışmayan satır, bitmeyen döngü, sırası gelmeyen koşul ..."""
import os
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from tests.tyd.test_onceden_soyle import Temel, duzelt  # noqa: E402


class AyniAd(Temel):
    def test_tur_ve_komut(self):
        self.tek("tür A:\n    x: sayı = 1\nkomut A():\n    ver 1\n", 3, "TYD0205", "bir tür zaten var (1. satırda)")
        self.tek("komut A():\n    ver 1\ntür A:\n    x: sayı = 1\n", 3, "TYD0205", "bir komut zaten var (1. satırda)")
        self.tek("komut a():\n    ver 1\nkomut a():\n    ver 2\n", 3, "TYD0205", "bir komut zaten var (1. satırda)")


class YalnizTanim(unittest.TestCase):
    def test_ipucu(self):
        from turkod_ide.diller.tyd_dili import _cozumle_denetle, _yalniz_tanim_ipucu

        def ipucu(kod):
            return _yalniz_tanim_ipucu(*_cozumle_denetle(kod, None)[:2])
        self.assertIn("şöyle yaz: selam()", ipucu("komut topla(a, b):\n    ver a + b\nkomut selam():\n    yazdır 1\n"))
        self.assertIn("şöyle yaz: topla(a, b)", ipucu("komut topla(a, b):\n    ver a + b\n"))
        for kod in ("komut selam():\n    yazdır 1\nselam()\n", "a = 1\n", "", "-- not\n",
                    'komut f():\n    ver 1\ntest "f":\n    beklenen f() = 1\n'):
            self.assertIsNone(ipucu(kod), kod)


class HicCalismayanSatir(Temel):
    def test_verden_sonra(self):
        kod = "komut f(x):\n    ver x + 1\n    {}\nyazdır f(1)\n"
        t = self.tek(kod.format('yazdır "bitti"'), 3, "TYD0921", '"ver"')
        self.assertEqual(t.onem, "bilgi")
        self.sessiz("komut f(x):\n    eğer x > 1:\n        ver 1\n    ver 2\nyazdır f(1)\n")

    def test_durdan_sonra(self):
        self.tek('5 kez tekrarla:\n    dur\n    yazdır "a"\n', 3, "TYD0921", '"dur"')
        self.tek('5 kez tekrarla:\n    sonraki\n    yazdır "a"\n    yazdır "b"\n', 3, "TYD0921", '"sonraki"')


class BitmeyenDongu(Temel):
    def test_deger_degismiyor(self):
        t = self.tek("i = 0\ni < 3 iken:\n    yazdır i\n", 2, "TYD0922", "i = i + 1")
        self.assertEqual(t.onem, "bilgi")
        self.tek("i = 3\ni > 0 iken:\n    yazdır i\n", 2, "TYD0922", "i = i - 1")
        self.tek('cevap = ""\ncevap <> "bitti" iken:\n    yazdır "tekrar"\n', 2, "TYD0922", '"cevap"')
        self.tek('doğru iken:\n    yazdır "a"\n', 1, "TYD0922", "dur")

    def test_ters_yone_gidiyor(self):
        self.tek("i = 3\ni > 0 iken:\n    yazdır i\n    i = i + 1\n", 2, "TYD0922", "i = i - 1")
        self.tek("i = 0\ni <= 10 iken:\n    i = i - 2\n", 2, "TYD0922", "i = i + 2")

    def test_biten_donguler_sessiz(self):
        for kod in ("i = 0\ni < 3 iken:\n    i = i + 1\n",
                    "i = 0\ni < 3 iken:\n    yazdır i\n    dur\n",
                    'c = ""\nc <> "q" iken:\n    c = girdi("? ")\n',
                    "i = 0\nkomut artır():\n    i = i + 1\ni < 3 iken:\n    artır()\n",
                    "l = liste(1, 2)\nuzunluk(l) > 0 iken:\n    l.çıkar(l.ilk())\n",
                    "tür A:\n    n: sayı = 0\na = A()\na.n < 3 iken:\n    a.n = a.n + 1\n",
                    "komut f(n):\n    n > 0 iken:\n        eğer n = 2:\n            ver n\n        yazdır n\n    ver 0\nyazdır f(2)\n",
                    "i = 9\ni > 0 iken:\n    eğer i > 5:\n        i = i + 1\n    değilse:\n        i = i - 1\n",
                    'dene:\n    doğru iken:\n        hata_ver("a")\nolmazsa:\n    yazdır hata\n'):
            self.sessiz(kod)


class SirasiGelmeyen(Temel):
    def test_buyukten_kucuge(self):
        kod = 'puan = 90\neğer puan > 50:\n    yazdır "orta"\ndeğilse eğer puan {} 80:\n    yazdır "yüksek"\n'
        t = self.tek(kod.format(">"), 4, "TYD0923", "puan > 50", "2. satır")
        self.assertEqual(t.onem, "bilgi")
        self.tek(kod.format(">="), 4, "TYD0923")
        self.sessiz(kod.format("<"))
        self.sessiz(kod.format(">").replace("50", "85"))
        self.tek('n = 1\neğer n < 10:\n    yazdır "a"\ndeğilse eğer n <= 5:\n    yazdır "b"\n', 4, "TYD0923")
        self.tek('n = 1\neğer n = 1:\n    yazdır "a"\ndeğilse eğer n = 1:\n    yazdır "b"\n', 4, "TYD0923")
        self.sessiz('n = 1\neğer n > 5:\n    yazdır "a"\ndeğilse eğer n >= 5:\n    yazdır "b"\n')


class DurmayanKomut(Temel):
    def test_kendini_cagiran(self):
        t = self.tek("komut f(n):\n    ver n * f(n - 1)\nyazdır f(3)\n", 2, "TYD0924", "eğer n = 0:")
        self.assertEqual(t.onem, "bilgi")
        self.tek('komut f():\n    yazdır "a"\n    f()\nf()\n', 3, "TYD0924")
        self.sessiz("komut f(n):\n    eğer n = 0:\n        ver 1\n    ver n * f(n - 1)\nyazdır f(3)\n")
        self.sessiz("komut f(n):\n    eğer n > 0:\n        f(n - 1)\nf(3)\n")


class Araliklar(Temel):
    def test_ters_aralik(self):
        kod = "aralık(5, 1) içindeki her i için:\n    yazdır i\n"
        t = self.tek(kod, 1, "TYD0925", "aralık(5, 1, adım: -1)")
        self.sessiz(duzelt(kod, t))
        self.sessiz("aralık(5, 1, adım: -2) içindeki her i için:\n    yazdır i\n")

    def test_sifirdan_baslayan_sira(self):
        kod = 'l = liste("a", "b")\naralık(0, uzunluk(l)) içindeki her i için:\n    yazdır l.öğe(i)\n'
        t = self.tek(kod, 2, "TYD0926", "1'den")
        self.sessiz(duzelt(kod, t))
        self.sessiz('l = liste("a", "b")\naralık(0, 1) içindeki her i için:\n    yazdır l.öğe(i + 1)\n')

    def test_sifirinci_oge(self):
        kod = "l = liste(1, 2)\nyazdır l.öğe(0)\n"
        t = self.tek(kod, 2, "TYD0319", "l.öğe(1)")
        self.assertEqual(t.onem, "hata")
        self.sessiz(duzelt(kod, t))

        self.tek("l = liste(1, 2)\nyazdır l.öğe(-1)\n", 2, "TYD0319", "l.son()")
        self.sessiz("l = liste(1, 2)\ndene:\n    yazdır l.öğe(0)\nolmazsa:\n    yazdır hata\n")

    def test_sayinin_icinde_gezme(self):
        kod = "5 içindeki her i için:\n    yazdır i\n"
        t = self.tek(kod, 1, "TYD0318", "aralık(1, 5)")
        self.assertEqual(t.onem, "hata")
        self.sessiz(duzelt(kod, t))
        kod = "n = 3\nn içindeki her i için:\n    yazdır i\n"
        self.sessiz(duzelt(kod, self.tek(kod, 2, "TYD0318", "aralık(1, n)")))


class KullanilmayanCevap(Temel):
    def test_kendi_komutun(self):
        kod = "komut topla(a, b):\n    ver a + b\ntopla(2, 3)\n"
        t = self.tek(kod, 3, "TYD0911", "yazdır topla(2, 3)")
        self.sessiz(duzelt(kod, t))
        for govde in ('yazdır a', "sayaç = sayaç + 1", "l.ekle(a)", "yardım(a)"):       # bir iş de yapıyor
            self.sessiz("sayaç = 0\nl = liste()\nkomut yardım(x):\n    yazdır x\n"
                        f"komut topla(a, b):\n    {govde}\n    ver a + b\ntopla(2, 3)\n")


class Girdiler(Temel):
    def test_ayni_adli_girdi(self):
        t = self.tek("komut f(a, a):\n    yazdır a\nf(1, 2)\n", 1, "TYD0215", '"a"')
        self.assertEqual(t.onem, "hata")

    def test_eksik_ve_fazla_girdi_onerisi(self):
        for kod, dogru in (("yazdır rastgele(6)\n", "rastgele(1, 6)"),
                           ("yazdır toplam(1, 2, 3)\n", "toplam(liste(1, 2, 3))"),
                           ("yazdır aralık(1, 10, 2)\n", "aralık(1, 10, adım: 2)")):
            t = self.tek(kod, 1, "TYD0303", dogru)
            self.sessiz(duzelt(kod, t))

    def test_deger_cagrilmaz(self):
        kod = "kullan matematik\nyazdır matematik.pi()\n"
        self.sessiz(duzelt(kod, self.tek(kod, 2, "TYD0305", "matematik.pi")))


class Oneriler(Temel):
    def test_kullan_unutulmus(self):
        for ad, satir in (("matematik", "yazdır matematik.karekök(9)"), ("tarih", "yazdır tarih.bugün()"),
                          ("dosya", 'dosya.yaz("a.txt", "b")')):
            self.tek(satir + "\n", 1, "TYD0201", f"kullan {ad}")

    def test_veya_ikinci_yazi(self):
        kod = 'renk = "mavi"\neğer renk = "sarı" veya "kırmızı":\n    yazdır "sıcak"\n'
        t = self.tek(kod, 2, "TYD0302", 'renk = "sarı" veya renk = "kırmızı"')
        self.sessiz(duzelt(kod, t))
        kod = "n = 1\neğer n > 5 ve 10:\n    yazdır n\n"
        self.assertEqual(self.tek(kod, 2, "TYD0302", "n > 5 ve n < 10").oneriler, [])


class HesaplananDegisiyor(unittest.TestCase):
    def bak(self, kod):
        from turkod_ide.diller.tyd_dili import _cozumle_denetle
        return [(t.kod, t.satir) for t in _cozumle_denetle(kod, None)[2]]

    def test_kaybolan_degisiklik(self):
        self.assertEqual(self.bak("a = 1\nhesapla l = liste(a, 2)\nl.ekle(5)\nyazdır l\n"), [("TYD0934", 3)])
        self.assertEqual(self.bak("tür N:\n    v: sayı\na = 3\nhesapla n = N(a)\nn.v = 9\nyazdır n.v\n"),
                         [("TYD0934", 5)])

    def test_komut_listeyi_buyutur(self):
        kod = "l = liste(1)\nkomut k():\n%s    l.ekle(1)\n    ver uzunluk(l)\nhesapla x = k()\nyazdır x, x\n"
        self.assertEqual(self.bak(kod % ""), [("TYD0916", 5)])
        self.assertEqual(self.bak(kod % "    l = liste()\n"), [])

    def test_dongu_degiskeni(self):
        dongu = "%sliste(4, 5) içindeki her i için:\n%s    yazdır i\n"
        self.assertEqual(self.bak("hesapla i = 1\n" + dongu % ("", "")), [("TYD0401", 2)])
        self.assertEqual(self.bak("hesapla i = 1\nkomut f():\n" + dongu % ("    ", "    ") + "f()\n"), [])

    def test_kalici_degisiklik_sessiz(self):
        for kod in ("tür K:\n    l: liste\nk = K(liste(1))\nhesapla l = k.l\nl.ekle(2)\nyazdır k.l\n",
                    "hesapla l = liste(1, 2)\nkomut g(l):\n    l.ekle(3)\n    ver l\nyazdır g(liste(5)), l\n"):
            self.assertEqual(self.bak(kod), [], kod)


if __name__ == "__main__":
    unittest.main()
