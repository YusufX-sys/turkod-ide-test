"""Dil kaydı: dosya uzantısına göre dil seçimi ve dil bağdaştırıcıları."""
import os
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide import ast_katmani  # noqa: E402
from turkod_ide.diller import dil_bul, kayitli_diller  # noqa: E402


class DilSecimi(unittest.TestCase):
    def test_trpy_turkod(self):
        self.assertEqual(dil_bul("a/b.trpy").kimlik, "turkod")

    def test_py_python(self):
        self.assertEqual(dil_bul("x.py").kimlik, "python")

    def test_adsiz_turkod(self):
        for yol in (None, "", "untitled:3"):
            self.assertEqual(dil_bul(yol).kimlik, "turkod", yol)

    def test_buyuk_harf_uzanti(self):
        self.assertEqual(dil_bul("OYUN.TRPY").kimlik, "turkod")
        self.assertEqual(dil_bul("Araç.PY").kimlik, "python")

    def test_bilinmeyen_uzanti_duz(self):
        for yol in ("x.md", "a.json", "BENIOKU"):
            self.assertEqual(dil_bul(yol).kimlik, "duz", yol)
        self.assertIs(dil_bul("x.md").calistirilabilir, False)

    def test_acik_dil_kazanir(self):
        self.assertEqual(dil_bul("x.trpy", dil="python").kimlik, "python")

    def test_bilinmeyen_dil_geri_duser(self):
        self.assertEqual(dil_bul("x.trpy", dil="yok").kimlik, "turkod")

    def test_kayitli_diller(self):
        d = {x.kimlik: x for x in kayitli_diller()}
        self.assertEqual(set(d), {"turkod", "python", "tyd", "duz"})
        self.assertEqual(d["turkod"].uzantilar, (".trpy",))
        self.assertEqual(d["python"].uzantilar, (".py", ".pyw"))
        self.assertEqual(d["turkod"].yorum_isareti, "#")
        self.assertEqual(d["python"].yorum_isareti, "#")
        self.assertIsNone(d["duz"].yorum_isareti)


class Bagdastiricilar(unittest.TestCase):
    def test_turkod_dogrula_ayni(self):
        k = 'yazdır("a")\n'
        self.assertEqual(dil_bul("a.trpy").dogrula(k).python_kodu,
                         ast_katmani.dogrula(k).python_kodu)

    def test_turkod_cevir(self):
        self.assertEqual(
            dil_bul("a.trpy").pythona_cevir('yazdır("a")', None).strip(), 'print("a")')

    def test_python_dogrula_hata_turkce(self):
        s = dil_bul("a.py").dogrula("def f(:\n")
        self.assertFalse(s.basarili)
        self.assertEqual(s.hatalar[0].satir, 1)
        self.assertNotIn("invalid syntax", s.hatalar[0].mesaj)

    def test_python_cevirisiz(self):
        k = "yazdır = 3\nprint(yazdır)\n"
        self.assertEqual(dil_bul("a.py").pythona_cevir(k, None), k)
        self.assertTrue(dil_bul("a.py").dogrula(k).basarili)

    def test_turkod_ifade_cevir(self):
        self.assertEqual(
            dil_bul("a.trpy").ifade_cevir("uzunluk(liste)", "liste = [1]\n"), "len(liste)")


if __name__ == "__main__":
    unittest.main()
