import os
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.tyd import turkce  # noqa: E402
from turkod_ide.tyd.teshis import ILETILER, Teshis, ileti, oner  # noqa: E402


class Turkce(unittest.TestCase):
    def test_kucuk_buyuk(self):
        self.assertEqual(turkce.kucuk("IŞIK İzmir"), "ışık izmir")
        self.assertEqual(turkce.buyuk("ışık izmir"), "IŞIK İZMİR")

    def test_ascii_katla(self):
        self.assertEqual(turkce.ascii_katla("sonuç Değişken"), "sonuc Degisken")

    def test_mesafe(self):
        self.assertEqual(turkce.mesafe("abc", "abc"), 0)
        self.assertEqual(turkce.mesafe("abc", "acb"), 1)  # yer değiştirme
        self.assertEqual(turkce.mesafe("kitap", "kitab"), 1)


class Teshisler(unittest.TestCase):
    def test_oner_ascii(self):
        self.assertEqual(oner("sonuc", ["sonuç", "puan"]), "sonuç")

    def test_oner_uzak_yok(self):
        self.assertIsNone(oner("zzzz", ["sonuç", "puan"]))

    def test_ileti_ton(self):
        for kod in ILETILER:
            metin = ILETILER[kod].lower()
            for yasak in ("geçersiz", "invalid", "error", "illegal"):
                self.assertNotIn(yasak, metin, kod)

    def test_ileti_doldurma(self):
        t = Teshis("TYD0201", 3, 1, 3, 6, ileti("TYD0201", ad="sonuc"))
        self.assertIn("sonuc", t.ileti)
        self.assertEqual(t.onem, "hata")


if __name__ == "__main__":
    unittest.main()
