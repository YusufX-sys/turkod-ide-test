"""Bağımsız incelemede bulunanlar: doğru programda yanlış alarm, programı bozan öneri, ad değiştirme, biçimleme."""
import os
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from tests.tyd.test_onceden_soyle import Temel, duzelt  # noqa: E402
from tests.tyd.test_tyd_araclari import Cekirdek  # noqa: E402
from turkod_ide.tyd.bicimleyici import bicimlendir  # noqa: E402
from tests.tyd.test_akilli_duzelt import duzelt as duzelt_kod  # noqa: E402


class YanlisAlarm(Temel):
    def test_sozlukte_sifir(self):
        self.sessiz('k = sözlük()\nk.koy(0, "sıfır")\nyazdır k.al(0)\n')
        self.sessiz('k = sözlük()\naralık(0, 5) içindeki her i için:\n    k.koy(i, i * i)\nyazdır k\n')
        self.tek('l = liste(1)\nl.koy(0, 5)\n', 2, "TYD0319", "l.koy(1, 5)")

    def test_sonra_liste_olan(self):
        for ilk in ("0", "yanlış"):
            self.sessiz(f'kayıtlar = {ilk}\nkomut göster():\n    kayıtlar içindeki her k için:\n        yazdır k\n'
                        'kayıtlar = liste("a", "b")\ngöster()\n')
        self.sessiz('komut bul(l):\n    sonuç = yanlış\n    l içindeki her x için:\n        sonuç = liste(x)\n'
                    '    eğer sonuç <> yanlış:\n        sonuç içindeki her y için:\n            yazdır y\nbul(liste(1))\n')
        for kod in ("5 içindeki her i için:\n    yazdır i\n", "n = 5\nn içindeki her i için:\n    yazdır i\n",
                    "n = 5\nn = n + 1\nn içindeki her i için:\n    yazdır i\n",
                    "l = liste(1)\nuzunluk(l) içindeki her i için:\n    yazdır i\n"):
            self.assertIn("TYD0318", self.kodlar(kod), kod)

    def kodlar(self, kod):
        from tests.tyd.test_onceden_soyle import denet
        return [t.kod for t in denet(kod)]

    def test_turu_sonradan_degisen(self):
        kod = "x = {}\nkomut f():\n    {}\nx = {}\nf()\n"
        for ilk, satir, son in (('"a"', "yazdır x - 1", "5"), ("yanlış", "yazdır x + 1", "5"),
                                ("yanlış", 'x kez tekrarla:\n        yazdır "a"', "2"), ("0", "yazdır x.ilk()", "liste(3)")):
            self.sessiz(kod.format(ilk, satir, son))
        self.sessiz("x = 0\nkomut f():\n    x(3)\nkomut g(s):\n    yazdır s\nx = g\nf()\n")
        self.tek(kod.format('"a"', "yazdır x - 1", '"b"'), 3, "TYD0301")
        self.tek('can = "3"\ncan = can - 1\n', 2, "TYD0301")

    def test_turle_ayni_adli_deger(self):
        self.sessiz("tür oyuncu:\n    can: sayı = 1\nkomut göster():\n    yazdır oyuncu.can\noyuncu = oyuncu(5)\ngöster()\n")

    def test_degerdeki_tur(self):
        self.sessiz("tür Kurt:\n    can: sayı = 1\ntür Ayı:\n    can: sayı = 9\ntürler = liste(Kurt, Ayı)\n"
                    "seçilen = türler.öğe(2)\nd = seçilen()\nyazdır d.can\n")
        self.tek("tür Kurt:\n    can: sayı = 1\nk = Kurt\n", 3, "TYD0920", "Kurt()")

    def test_dene_ile_biten_dongu(self):
        self.sessiz('t = 0\ndene:\n    doğru iken:\n        t = t + sayıya(girdi("Sayı: "))\nolmazsa:\n    yazdır t\n')
        self.sessiz('komut topla():\n    doğru iken:\n        yazdır sayıya(girdi("Sayı: "))\ndene:\n    topla()\n'
                    'olmazsa:\n    yazdır "bitti"\n')

    def test_hesaplanan_zar(self):
        self.sessiz('hesapla zar = rastgele(1, 6)\neğer zar > 3:\n    yazdır "büyük"\ndeğilse eğer zar > 5:\n    yazdır "altı"\n')

    def test_oyun_kitapligi(self):
        kod = "kullan oyun\n{}l = liste()\nkomut {}(süre):\n    l içindeki her d için:\n        d.x = d.x - süre\n"
        self.sessiz(kod.format("", "güncelle"))
        self.tek(kod.format('oyun.ekran("A")\n', "güncelle"), 4, "TYD0918", "her_kare")
        self.tek(kod.format("", "her_karee"), 3, "TYD0918", "her_kare")

    def test_olayin_girdisi(self):
        kod = 'kullan oyun\nt = oyun.kare(1, 2)\nkomut her_kare({}):\n    t.x = 5\n'
        self.sessiz(kod.format("süre"))
        self.sessiz(kod.format("süre, hız = 3"))
        self.assertEqual(self.tek(kod.format("a, b"), 3, "TYD0320", "komut her_kare(a):").onem, "hata")


class Oneriler(Temel):
    def test_sifirdan_dongu(self):
        kod = 'l = liste("a", "b", "c")\naralık(0, {}) içindeki her i için:\n    {}\n'
        self.assertIn("aralık(1, uzunluk(l)) içindeki", duzelt(
            kod.format("uzunluk(l) - 1", "yazdır l.öğe(i)"), self.tek(kod.format("uzunluk(l) - 1", "yazdır l.öğe(i)"), 2, "TYD0926")))
        self.sessiz(kod.format("3", "eğer i > 0:\n        yazdır l.öğe(i)"))
        self.sessiz(kod.format("3", "dene:\n        yazdır l.öğe(i)\n    olmazsa:\n        yazdır hata"))
        self.sessiz(kod.format("3", "eğer i = 0:\n        sonraki\n    yazdır l.öğe(i)"))

    def test_yarim_kosul(self):
        kod = 'renk = "sarı"\neğer {}:\n    yazdır "a"\n'
        for yanlis, dogru in (('renk = "sarı" veya "mavi"', 'renk = "sarı" veya renk = "mavi"'),
                              ('renk <> "sarı" veya "mavi"', 'renk <> "sarı" ve renk <> "mavi"'),
                              ('renk = "sarı" ve "mavi"', 'renk = "sarı" veya renk = "mavi"')):
            self.assertEqual(duzelt(kod.format(yanlis), self.tek(kod.format(yanlis), 2, "TYD0302")), kod.format(dogru))
            self.assertIn(f"eğer {dogru}:", duzelt_kod(kod.format(yanlis))["kod"])
        kod = "x = 5\neğer x < 0 veya 10:\n    yazdır x\n"
        self.assertEqual(self.tek(kod, 2, "TYD0302", "x < 0 veya x > 10").oneriler, [])
        self.assertIn("x < 0 veya 10:", duzelt_kod(kod)["kod"])

    def test_yazinin_icinde_bosluklu_deger(self):
        self.sessiz('x = 1\nyazdır "a { x } b {x }"\n')
        t = self.tek('x = 1\nyazdır "a { y } b"\n', 2, "TYD0201")
        self.assertEqual(t.sutun, 13)


class KutununTuru(Temel):
    def test_onay_ve_giris(self):
        kod = 'a = {}\npencere "P":\n    {} a\n'
        for ilk, oge, dogru in (('""', "onay", "a = yanlış"), ("0", "onay", "a = yanlış"), ("doğru", "giriş", 'a = ""'),
                                ("liste()", "giriş", 'a = ""')):
            self.assertEqual(self.tek(kod.format(ilk, oge), 3, "TYD0928", dogru).onem, "bilgi")
        for ilk, oge in (("yanlış", "onay"), ("değil doğru", "onay"), ('""', "giriş"), ("5", "giriş"),
                         ("2 + 3", "giriş"), ("uzunluk(liste())", "giriş")):
            self.sessiz(kod.format(ilk, oge))


class AdDegistir(unittest.TestCase):
    def dene(self, kod, eski, yeni, satir, sutun):
        return Cekirdek.core().ad_degistir(kod, eski, yeni, satir, sutun, dil="tyd")

    def test_komutun_icindeki_adla_karismaz(self):
        kod = "puan = 5\nkomut f({}):\n    skor = 1\n    yazdır puan + skor{}\nf({})\n"
        self.assertIn("3. satırda", self.dene(kod.format("", "", ""), "puan", "skor", 1, 1)["hata"])
        self.assertIn("1. satırda", self.dene(kod.format("", "", ""), "skor", "puan", 3, 5)["hata"])
        self.assertFalse(self.dene(kod.format("n", " + n", "2"), "n", "puan", 2, 9)["ok"])
        self.assertTrue(self.dene(kod.format("", "", ""), "puan", "toplam_puan", 1, 1)["ok"])

    def test_listeden_gelenin_adli_girdisi(self):
        kod = ("tür Kedi:\n    can: sayı = 3\n    komut arttır(kaç):\n        bu.can = bu.can + kaç\nl = liste(Kedi())\n"
               "l içindeki her k için:\n    k.arttır(kaç: 2)\n")
        r = self.dene(kod, "kaç", "miktar", 3, 18)
        self.assertIn("k.arttır(miktar: 2)", r["kod"])
        kod = "tür Kedi:\n    can: sayı = 3\nt = liste(Kedi).ilk()\nk = t(can: 9)\nyazdır k.can\n"
        self.assertFalse(self.dene(kod, "can", "sağlık", 2, 5)["ok"])

    def test_oyun_yoksa_x_turundur(self):
        kod = "tür Nokta:\n    x: sayı = 0\nl = liste(Nokta(x: 1))\nl içindeki her n için:\n    yazdır n.x\n"
        r = self.dene(kod, "x", "en", 2, 5)
        self.assertTrue(r["ok"], r)
        self.assertNotIn("x:", r["kod"])
        self.assertIn("n.en", r["kod"])


class Bicimle(unittest.TestCase):
    def test_devam_satiri_deyimle_kayar(self):
        self.assertEqual(bicimlendir("komut f():\n  x = liste(\n    1, -- bir\n\n    2)\n  ver x\nyazdır f()\n"),
                         "komut f():\n    x = liste(\n      1, -- bir\n\n      2)\n    ver x\nyazdır f()\n")
        ayni = "x = liste(\n    1,\n  2)\n"
        self.assertEqual(bicimlendir(ayni), ayni)

    def test_iki_eksi_not_olmaz(self):
        for kod in ("i = 5\nx = - - i\n", "i = 5\nx = 3 - -i\n", "i = 5\nx = 3 - - -i\n"):
            b = bicimlendir(kod)
            self.assertNotIn("--", b)
            self.assertEqual(bicimlendir(b), b)


if __name__ == "__main__":
    unittest.main()
