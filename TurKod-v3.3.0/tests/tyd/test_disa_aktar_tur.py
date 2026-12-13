"""turkod dışa_aktar: kitaplıktaki türler pakette dışarıya açılır (Python, npm, Dart).

Tür dışarıda kurucu olur: Nokta(3, 4) ya da adlı alanlarla; dönen nesnenin alanları okunur,
komutları çağrılır. Node ve Dart kurulu değilse o dillerin çalıştırma denemesi atlanır.
"""
import os
import shutil
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.tyd import disa_aktar as DA  # noqa: E402
from turkod_ide.tyd_exe import sdk_bul, sablon_dizini  # noqa: E402
from tests.tyd.test_disa_aktar import _calistir  # noqa: E402

KITAPLIK = """-- Düzlemde noktalar
tür Nokta:
    x: sayı
    y: sayı = 0

    komut toplam():
        ver bu.x + bu.y

komut kayık(n: Nokta, kaç: sayı):
    ver Nokta(n.x + kaç, n.y + kaç)
"""

BEKLENEN = ["3 4 7", "5 0", "6 7"]

PY_DENEME = """import sys
sys.path.insert(0, sys.argv[1])
import noktalar as n
a = n.Nokta(3, 4)
print(a.x, a.y, a.toplam())
b = n.Nokta(x=5)
print(b.x, b.y)
c = n.kayik(a, 3)
print(c.x, c.y)
"""

JS_DENEME = """import * as n from "./noktalar_npm/index.js";
const a = n.Nokta(3, 4);
console.log(a.x, a.y, a.toplam());
const b = n.Nokta({ x: 5 });
console.log(b.x, b.y);
const c = n.kayik(a, 3);
console.log(c.x, c.y);
"""

DART_DENEME = """import 'package:noktalar/noktalar.dart' as n;

void main() {
  final a = n.Nokta(x: 3, y: 4);
  final toplam = n.tydCagirAdli(a.uye('toplam'), const [], const {});
  print([a.uye('x'), a.uye('y'), toplam].map(n.yaziya).join(' '));
  final b = n.Nokta(x: 5);
  print([b.uye('x'), b.uye('y')].map(n.yaziya).join(' '));
  final c = n.kayik(a, 3) as n.TydNesne;
  print([c.uye('x'), c.uye('y')].map(n.yaziya).join(' '));
}
"""


class Ortak(unittest.TestCase):
    def setUp(self):
        self.dizin = tempfile.mkdtemp()
        self.yol = os.path.join(self.dizin, "noktalar.tyd")
        with open(self.yol, "w", encoding="utf-8") as f:
            f.write(KITAPLIK)

    def tearDown(self):
        shutil.rmtree(self.dizin, ignore_errors=True)

    def satirlar(self, cikti):
        return [s.rstrip() for s in cikti.strip().splitlines()]


class Yuz(Ortak):
    def test_tur_uye_olur(self):
        _a, _b, uyeler, _k = DA.kitapligi_hazirla(self.yol, "python")
        tur = next(u for u in uyeler if u.ad == "Nokta")
        self.assertEqual(tur.cesit, "tür")
        self.assertEqual(tur.girdiler, [("x", "sayı", False), ("y", "sayı", True)])
        with open(os.path.join(DA.disa_aktar(self.yol, "python"), "README.md"),
                  encoding="utf-8") as f:
            self.assertIn("**tür** `Nokta`", f.read())


class Python(Ortak):
    def test_paket(self):
        klasor = DA.disa_aktar(self.yol, "python")
        with open(os.path.join(klasor, "noktalar", "__init__.pyi"), encoding="utf-8") as f:
            self.assertIn("class Nokta:", f.read())
        betik = os.path.join(self.dizin, "dene.py")
        with open(betik, "w", encoding="utf-8") as f:
            f.write(PY_DENEME)
        kod, out, err = _calistir([sys.executable, "-I", "-X", "utf8", betik, klasor], self.dizin)
        self.assertEqual(kod, 0, err)
        self.assertEqual(self.satirlar(out), BEKLENEN)


@unittest.skipUnless(sdk_bul("node"), "Node.js kurulu değil")
class JavaScript(Ortak):
    def test_paket(self):
        DA.disa_aktar(self.yol, "javascript")
        betik = os.path.join(self.dizin, "dene.mjs")
        with open(betik, "w", encoding="utf-8") as f:
            f.write(JS_DENEME)
        kod, out, err = _calistir([sdk_bul("node"), betik], self.dizin)
        self.assertEqual(kod, 0, err)
        self.assertEqual(self.satirlar(out), BEKLENEN)


@unittest.skipUnless(sdk_bul("dart") and sablon_dizini(), "Dart kurulu değil")
class Dart(Ortak):
    def test_paket(self):
        DA.disa_aktar(self.yol, "dart")
        proje = os.path.join(self.dizin, "dene")
        os.makedirs(os.path.join(proje, "bin"))
        with open(os.path.join(proje, "pubspec.yaml"), "w", encoding="utf-8") as f:
            f.write("name: dene\nenvironment:\n  sdk: ^3.0.0\n"
                    "dependencies:\n  noktalar:\n    path: ../noktalar_dart\n")
        with open(os.path.join(proje, "bin", "dene.dart"), "w", encoding="utf-8") as f:
            f.write(DART_DENEME)
        dart = sdk_bul("dart")
        kod, out, err = _calistir([dart, "pub", "get", "--offline"], proje)
        self.assertEqual(kod, 0, out + err)
        kod, out, err = _calistir([dart, "run", "bin/dene.dart"], proje)
        self.assertEqual(kod, 0, out + err)
        self.assertEqual(self.satirlar(out), BEKLENEN)


if __name__ == "__main__":
    unittest.main()
