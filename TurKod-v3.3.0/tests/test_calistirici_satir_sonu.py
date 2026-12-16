"""Windows satır sonlu (CRLF) dosyalar: hata iletisindeki satır numarası kaymamalı.

Eskiden \\r\\n korunarak okunup metin kipinde yazılınca \\r\\r\\n oluyor, satırlar ikiye
katlanıyor, 2. satırdaki hata "3. satır" diye görünüyordu.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide import calistirici  # noqa: E402


class SatirSonu(unittest.TestCase):
    def setUp(self):
        self.klasor = tempfile.mkdtemp(prefix="turkod_crlf_")
        self.addCleanup(shutil.rmtree, self.klasor, True)

    def _yaz(self, ad, metin):
        yol = os.path.join(self.klasor, ad)
        with open(yol, "wb") as f:
            f.write(metin.encode("utf-8"))
        return yol

    def test_okunan_metinde_cr_kalmaz(self):
        yol = self._yaz("a.py", "x = 1\r\nprint(x)\r\neski\rmac\n")
        self.assertEqual(calistirici._dosya_oku(yol), "x = 1\nprint(x)\neski\nmac\n")

    def test_hata_satiri_dogru(self):
        yol = self._yaz("hata.py", "print('bir')\r\nprint(tanimsiz)\r\nprint('üç')\r\n")
        h = calistirici.Hazirlik(yol)
        self.assertTrue(h.hazirla(), h.hatalar)
        try:
            r = subprocess.run(h.komut, cwd=h.cwd if hasattr(h, "cwd") else self.klasor,
                               capture_output=True, encoding="utf-8", errors="replace",
                               timeout=60, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        finally:
            if hasattr(h, "temizle"):
                h.temizle()
        metin = r.stdout + r.stderr
        self.assertIn("bir", metin)
        self.assertRegex(metin, r"Satır Numarası: 2\b", metin)
        self.assertNotRegex(metin, r"Satır Numarası: 3\b", metin)


    def test_python_dosyasinda_python_adi_onerilir(self):
        """Python dosyasında TürKod sözcüğü değil, Python'un kendi adı önerilir."""
        yol = self._yaz("oneri.py", "kare_hizi = 3\nprnt(kare_hiz)\n")
        h = calistirici.Hazirlik(yol)
        self.assertTrue(h.hazirla(), h.hatalar)
        try:
            r = subprocess.run(h.komut, cwd=h.cwd, capture_output=True, encoding="utf-8",
                               errors="replace", timeout=60,
                               env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        finally:
            h.temizle()
        metin = r.stdout + r.stderr
        self.assertIn("Bunu mu demek istediniz: 'print'?", metin)


if __name__ == "__main__":
    unittest.main()
