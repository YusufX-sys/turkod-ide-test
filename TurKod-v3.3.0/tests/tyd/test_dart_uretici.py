"""TYD → Dart üretici (EXE'ye Dönüştür)."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.tyd.dart_uretici import _kodla, dart_yazi, darta  # noqa: E402
from tests.tyd.test_ara_temsil import EKRANLI, PROGRAMLAR, _cozumle, python_ciktisi  # noqa: E402


class DartUretici(unittest.TestCase):
    def test_adlar_ve_yazilar(self):
        self.assertEqual(_kodla("puan"), "puan")
        self.assertEqual(_kodla("iş"), "i$15f$")
        self.assertEqual(dart_yazi("a'$b\n"), "'a\\'\\$b\\n'")

    def test_konsol_kodu(self):
        a, b = _cozumle(PROGRAMLAR["komut"])
        d = darta(a, b)
        self.assertIn("Object? k_art$131$r([Object? v_n = tydYok]) {", d)
        self.assertIn("v_puan = tydIslem('+', v_puan, v_n);", d)
        self.assertIn("return tydDon(_satir, tydIslem('*', v_n, k_fakt(tydIslem('-', v_n, 1))));", d)
        self.assertNotIn("flutter", d)

    def test_pencere_kodu(self):
        a, b = _cozumle(EKRANLI)
        d = darta(a, b)
        self.assertIn("import 'package:flutter/material.dart';", d)
        self.assertIn("Map<String, Object?> s_ba$15f$l$131$k() => "
                      "<String, Object?>{'boyut': 28, 'kalın': true};", d)
        self.assertIn("<String, Object?>{...s_ba$15f$l$131$k(), 'renk': 'sarı'}", d)
        self.assertIn("bag: (v) { v_ad = tydBag(v_ad, v); }", d)
        self.assertIn("'tıklanınca': () {", d)

    @unittest.skipUnless(shutil.which("dart"), "Dart SDK yok")
    def test_dart_ile_ayni_cikti(self):
        """Derlenen kodun çıktısı Python hedefiyle aynı (tek örnek: hızlı kalsın)."""
        dizin = tempfile.mkdtemp(prefix="tyd_dart_")
        try:
            shutil.copy2(os.path.join(KOK, "tyd_oynatici", "lib", "yorumlayici.dart"), dizin)
            kaynak = PROGRAMLAR["temel"] + PROGRAMLAR["sayilar"]
            a, b = _cozumle(kaynak)
            with open(os.path.join(dizin, "main.dart"), "w", encoding="utf-8") as f:
                f.write(darta(a, b))
            r = subprocess.run([shutil.which("dart"), "run", "main.dart"], cwd=dizin,
                               capture_output=True, encoding="utf-8", timeout=180)
            self.assertEqual(r.stdout.replace("\r\n", "\n"), python_ciktisi(kaynak), r.stderr)
        finally:
            shutil.rmtree(dizin, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
