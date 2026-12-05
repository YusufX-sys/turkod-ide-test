"""Pencereli TYD EXE'si derlenirken oynatıcı şablonunda değiştirilen metinler şablonda
gerçekten bulunmalı: _degistir bulamazsa sessizce geçer (başlık "TYD programı" kalırdı)."""
import ast
import os
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

DOSYALAR = {
    "main_cpp": ("windows", "runner", "main.cpp"),
    "rc": ("windows", "runner", "Runner.rc"),
    "cc": ("linux", "runner", "my_application.cc"),
    "swift": ("macos", "Runner", "MainFlutterWindow.swift"),
}


class SablonMetinleri(unittest.TestCase):
    def test_degistirilen_metinler_sablonda_var(self):
        kaynak = open(os.path.join(KOK, "turkod_ide", "tyd_exe.py"), encoding="utf-8").read()
        cagrilar = [n for n in ast.walk(ast.parse(kaynak))
                    if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "_degistir"]
        self.assertGreaterEqual(len(cagrilar), 8)
        for c in cagrilar:
            ad = c.args[0].id
            eski = c.args[1].value
            yol = os.path.join(KOK, "tyd_oynatici", *DOSYALAR[ad])
            with open(yol, encoding="utf-8") as f:
                self.assertIn(eski, f.read(), f"{DOSYALAR[ad][-1]}: {eski!r}")


if __name__ == "__main__":
    unittest.main()
