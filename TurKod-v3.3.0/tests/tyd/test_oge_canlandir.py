"""Kendi öğen (öğe Ad(...):, içerik yuvası) ve hareket (canlandır, saydamlık, ölçek)."""
import os
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.tyd import calisma  # noqa: E402
from turkod_ide.tyd.ara_temsil import ara_temsil  # noqa: E402
from turkod_ide.tyd.cozumleyici import cozumle  # noqa: E402
from turkod_ide.tyd.dart_uretici import darta  # noqa: E402
from turkod_ide.tyd.denetci import denetle  # noqa: E402
from turkod_ide.tyd.uretici import pythona  # noqa: E402

PROGRAM = '''öğe Kart(başlık, renk = "turuncu"):
    kutu ile köşe 18, canlandır:
        yazı başlık ile renk renk
        içerik

sayı = 0
pencere "Kartlar":
    Kart("Sayaç"):
        yazı "Değer: " + sayı ile canlandır 400, saydamlık 0.8, ölçek 1.2
        düğme "Artır":
            tıklanınca:
                sayı = sayı + 1
    Kart("İkinci", renk: "sarı")
'''


def coz(k):
    a, t = cozumle(k)
    b, t2 = denetle(a)
    return a, b, [x.kod for x in t + t2 if x.onem == "hata"]


class Denetim(unittest.TestCase):
    def test_temiz(self):
        self.assertEqual(coz(PROGRAM)[2], [])

    def test_hatalar(self):
        oge = 'öğe K(a):\n    yazı a\n'
        self.assertIn("TYD0502", coz(oge + 'pencere:\n    Q("x")\n')[2])
        self.assertIn("TYD0303", coz(oge + 'pencere:\n    K()\n')[2])
        self.assertIn("TYD0519", coz('pencere:\n    içerik\n')[2])
        self.assertIn("TYD0520", coz('komut f():\n    ver 1\npencere:\n    f()\n')[2])
        self.assertIn("TYD0514", coz('pencere:\n    yazı "a" ile canlandır "hızlı"\n')[2])
        self.assertIn("TYD0509", coz('eğer doğru:\n    öğe K():\n        yazı "a"\n')[2])


class Hedefler(unittest.TestCase):
    def test_ara_temsil(self):
        a, b, _ = coz(PROGRAM)
        ir = ara_temsil(a, b)
        tanim = ir["govde"][0]
        self.assertEqual(tanim["t"], "öğe_tanım")
        self.assertEqual(tanim["govde"][0]["cocuklar"][-1]["t"], "içerik")
        cagri = ir["govde"][-1]["govde"][0]
        self.assertEqual((cagri["t"], cagri["ad"]), ("öğe_çağrı", "Kart"))
        self.assertEqual(ir["govde"][-1]["govde"][1]["adli"]["renk"]["v"], "sarı")

    def test_python_sunucu(self):
        a, b, _ = coz(PROGRAM)
        g = {"__name__": "__tyd__"}
        exec(compile(pythona(a, b), "deneme.tyd", "exec"), g)
        k = calisma._Kurucu()
        g["_tyd_ekran"](k)
        self.assertEqual([o.ad for o in k.kok], ["kutu", "kutu"])
        ilk = k.kok[0]
        self.assertEqual([c.ad for c in ilk.cocuklar], ["yazı", "yazı", "düğme"])   # başlık + içerik
        self.assertEqual(ilk.cocuklar[1].ayarlar["canlandır"], 400)
        self.assertEqual(k.kok[1].cocuklar[0].ayarlar["renk"], "sarı")
        ilk.cocuklar[2].olaylar["tıklanınca"]()
        self.assertEqual(g["sayı"], 1)

    def test_dart(self):
        a, b, _ = coz(PROGRAM)
        d = darta(a, b)
        self.assertIn("List<SanalOge> o_Kart(List<SanalOge> icerik, Object? v_ba$15f$l$131$k, "
                      "[Object? v_renk = tydYok]) {", d)
        self.assertIn("_c1.addAll(icerik);", d)
        self.assertIn("addAll(o_Kart(const <SanalOge>[], 'İkinci', 'sarı'));", d)


if __name__ == "__main__":
    unittest.main()
