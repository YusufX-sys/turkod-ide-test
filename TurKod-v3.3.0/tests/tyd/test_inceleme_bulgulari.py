"""Bağımsız incelemede bulunan sorunlar."""
import os
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.diller import dil_bul  # noqa: E402
from turkod_ide.tyd.bicimleyici import bicimlendir  # noqa: E402
from tests.tyd.test_uretici import calistir  # noqa: E402


class IncelemeBulgulari(unittest.TestCase):
    def test_derin_ic_ice_cokmez(self):
        for kod in ("(" * 500, "x = " + "(" * 400 + "1" + ")" * 400 + "\n",
                    "eğer doğru:\n" + "".join("    " * i + "eğer doğru:\n" for i in range(1, 200))):
            s = dil_bul("a.tyd").dogrula(kod)
            self.assertFalse(s.basarili)
            self.assertTrue(any("derin" in t["mesaj"] for t in s.teshisler), kod[:30])

    def test_kalan_sifir_turkce(self):
        with self.assertRaisesRegex(ZeroDivisionError, "Sıfıra bölünemez"):
            calistir("x = 0\nyazdır 5 % x\n")
        self.assertEqual(calistir("yazdır 7 % 3\n"), "1\n")

    def test_bicim_crlf_korunur(self):
        k = "x=1\r\neğer x = 1:\r\n  yazdır x\r\n"
        self.assertEqual(bicimlendir(k), "x = 1\r\neğer x = 1:\r\n    yazdır x\r\n")


if __name__ == "__main__":
    unittest.main()
