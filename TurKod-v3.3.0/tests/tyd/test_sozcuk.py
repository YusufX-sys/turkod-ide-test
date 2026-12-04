import os
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.tyd.sozcuk import (  # noqa: E402
    AD, ANAHTAR, CIKINTI, GIRINTI, SATIR, SAYI, SON, YAZI, belirtecle, yeniden_birlestir)

ORNEK = '''-- not
puan = 0

eğer puan = 0:  -- satır sonu notu
    yazdır "a", liste(1,
        2)
değilse:
    yazdır 3.5
'''


def turler(kaynak):
    return [b.tur for b in belirtecle(kaynak)[0]]


def kodlar(kaynak):
    return [t.kod for t in belirtecle(kaynak)[1]]


class Sozcuk(unittest.TestCase):
    def test_kayipsiz(self):
        for k in (ORNEK, "", "\n\n", "x = 1", "x = 1\r\ny = 2\r\n", "\ufeffx=1\n",
                  "eğer x:\n\tyazdır 1\n", "yazdır \"kapanmamış\n", "a $ b\n"):
            self.assertEqual(yeniden_birlestir(belirtecle(k)[0]), k, repr(k))

    def test_girinti(self):
        t = turler("eğer x:\n    yazdır 1\nyazdır 2\n")
        self.assertEqual(t.count(GIRINTI), 1)
        self.assertEqual(t.count(CIKINTI), 1)
        self.assertEqual(t[-1], SON)

    def test_paren_icinde_satir_yok(self):
        t = turler("x = liste(1,\n  2)\n")
        self.assertEqual(t.count(SATIR), 1)
        self.assertNotIn(GIRINTI, t)

    def test_bos_ve_not_satirlari_belirtec_degil(self):
        self.assertEqual(turler("\n-- a\n   \n"), [SON])

    def test_ascii_anahtar(self):
        b = belirtecle("eger x dogru\n")[0]
        self.assertEqual((b[0].tur, b[0].deger), (ANAHTAR, "eğer"))
        self.assertEqual((b[2].tur, b[2].deger), (ANAHTAR, "doğru"))

    def test_turkce_ad(self):
        b = belirtecle("İçerik_2 = ılık\n")[0]
        self.assertEqual((b[0].tur, b[0].metin), (AD, "İçerik_2"))

    def test_sayi_ve_yazi(self):
        b = belirtecle('x = 1_000.25 + "a\\"b"\n')[0]
        self.assertEqual(b[2].tur, SAYI)
        self.assertEqual(b[4].tur, YAZI)

    def test_kodlar(self):
        self.assertIn("TYD0003", kodlar("eğer x:\n\tyazdır 1\n"))
        self.assertIn("TYD0004", kodlar("eğer x:\n    a = 1\n  b = 2\n"))
        self.assertIn("TYD0005", kodlar('yazdır "a\n'))
        self.assertIn("TYD0006", kodlar("yazdır 'a'\n"))
        self.assertIn("TYD0101", kodlar("eğer a == 1:\n"))
        self.assertIn("TYD0102", kodlar("eğer a != 1:\n"))
        self.assertIn("TYD0103", kodlar("x = [1]\n"))
        self.assertIn("TYD0001", kodlar("x = 1 $ 2\n"))

    def test_eksi_eksi_not_degil(self):
        b = belirtecle("x = 3 --1\n")[0]
        self.assertEqual([t.metin for t in b if t.tur != SATIR and t.tur != SON],
                         ["x", "=", "3", "-", "-", "1"])

    def test_konum(self):
        b = belirtecle("a = 1\n  -- x\nçok = 2\n")[0]
        cok = [t for t in b if t.metin == "çok"][0]
        self.assertEqual((cok.satir, cok.sutun), (3, 1))


if __name__ == "__main__":
    unittest.main()
