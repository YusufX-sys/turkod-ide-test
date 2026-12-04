"""TYD yapay zekâ alanı, adlı girdiler ve Python kapısı."""
import contextlib
import importlib.util
import inspect
import io
import os
import sys
import unittest
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.tyd import alanlar, calisma  # noqa: E402,F401
from turkod_ide.tyd.cozumleyici import cozumle  # noqa: E402
from turkod_ide.tyd.denetci import denetle  # noqa: E402
from turkod_ide.tyd.uretici import pythona  # noqa: E402

KITAPLIK = os.path.join(KOK, "turkod_ide", "tyd", "kitaplik", "yapay_zeka.py")


def _kitaplik():
    spec = importlib.util.spec_from_file_location("_tyd_yapay_zeka", KITAPLIK)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    sys.modules["_tyd_yapay_zeka"] = m
    return m


def kodlar(k):
    a, t = cozumle(k)
    _, t2 = denetle(a)
    return [x.kod for x in t + t2 if x.onem == "hata"]


def calistir(k):
    a, t = cozumle(k)
    b, t2 = denetle(a)
    hatalar = [str(x) for x in t + t2 if x.onem == "hata"]
    assert not hatalar, hatalar
    c = io.StringIO()
    with contextlib.redirect_stdout(c):
        exec(compile(pythona(a, b), "deneme.tyd", "exec"), {"__name__": "__tyd__"})
    return c.getvalue()


class ImzaUyumu(unittest.TestCase):
    """Denetçinin bildiği imzalar kitaplıktaki gerçek işlevlerle aynı olmalı."""

    def test_alan_ve_turler(self):
        m = _kitaplik()
        for ad, (enaz, encok, _d, izinli) in alanlar.ALANLAR["yapay_zekâ"]["uyeler"].items():
            f = getattr(m, ad)
            self._imza(f, ad, enaz, encok, izinli)
        for tur, sinif in (("tablo", m.Tablo), ("model", m.Model)):
            for ad, (enaz, encok, _d, izinli) in alanlar.TURLER[tur].items():
                self._imza(getattr(sinif, ad), f"{tur}.{ad}", enaz, encok, izinli, yontem=True)

    def _imza(self, f, ad, enaz, encok, izinli, yontem=False):
        p = list(inspect.signature(f).parameters.values())[1 if yontem else 0:]
        konumlu = [x for x in p if x.kind in (x.POSITIONAL_ONLY, x.POSITIONAL_OR_KEYWORD)]
        degisken = any(x.kind == x.VAR_POSITIONAL for x in p)
        if izinli is not None:
            for a in izinli:
                self.assertIn(a, [x.name for x in p], f"{ad}: {a} kitaplıkta yok")
        zorunlu = [x for x in konumlu if x.default is x.empty]
        if encok is None:
            self.assertTrue(degisken, ad)      # sınırsız: en az sayıyı işlevin kendisi denetler
            self.assertLessEqual(len(zorunlu), enaz, ad)
        else:
            self.assertEqual(len(zorunlu), enaz, ad)
            self.assertGreaterEqual(len(konumlu), encok, ad)


class Denetim(unittest.TestCase):
    def test_hatalar(self):
        on = "kullan yapay_zekâ olarak yz\n"
        self.assertIn("TYD0210", kodlar("kullan yapay_zeka\n"))
        self.assertIn("TYD0306", kodlar(on + "yz.sinif()\n"))
        self.assertIn("TYD0308", kodlar(on + "m = yz.sınıflandırıcı(agac: 5)\n"))
        self.assertIn("TYD0311", kodlar(on + 'm = yz.sınıflandırıcı(yöntem: "ormn")\n'))
        self.assertIn("TYD0306", kodlar(on + 'v = yz.örnek_veri("çiçekler")\nv.ozet()\n'))
        self.assertIn("TYD0303", kodlar(on + "m = yz.tahminci()\nm.öğren()\n"))
        # Pencere + yapay zekâ artık birlikte olur (sunucu kipi: mantık Python'da).
        self.assertEqual(kodlar(on + 'pencere:\n    yazı "a"\n'), [])
        self.assertIn("TYD0113", kodlar("komut f(a, b):\n    ver a\nyazdır f(b: 1, 2)\n"))
        self.assertIn("TYD0312", kodlar("komut f(a, b = 1):\n    ver a\nyazdır f(b: 2)\n"))
        self.assertIn("TYD0309", kodlar("komut f(a):\n    ver a\nyazdır f(1, a: 2)\n"))
        self.assertEqual(kodlar('kullan python "math" olarak m\nyazdır m.sqrt(4)\n'), [])

    def test_adli_girdiler_ve_python_kapisi(self):
        k = ("komut selamla(ad, selam = \"Merhaba\"):\n    ver selam + \", \" + ad\n"
             "yazdır selamla(selam: \"Günaydın\", ad: \"Ece\"), selamla(\"Ali\")\n"
             "kullan python \"math\" olarak m\nyazdır m.floor(2.7), liste(5, 6).öğe(2)\n")
        self.assertEqual(calistir(k), "Günaydın, Ece Merhaba, Ali\n2 6\n")


class SunucuKipi(unittest.TestCase):
    """Pencere + Python: ekran Python'da kurulur, olaylar Python işlevleridir."""

    PROGRAM = ('kullan python "math" olarak m\npuan = 0\nad = ""\nişler = liste("a", "b")\n'
               'pencere "Deneme":\n    yazı "Puan: " + puan\n    giriş ad\n'
               '    düğme "Artır":\n        tıklanınca:\n            puan = puan + m.floor(2.7)\n'
               '    işler içindeki her iş için:\n        düğme iş:\n            tıklanınca:\n'
               '                işler.çıkar(iş)\n')

    def test_ekran_ve_olaylar(self):
        a, t = cozumle(self.PROGRAM)
        b, t2 = denetle(a)
        self.assertEqual([x.kod for x in t + t2 if x.onem == "hata"], [])
        py = pythona(a, b)
        self.assertEqual(py.count("\n"), self.PROGRAM.count("\n"))      # satırlar korunur
        g = {"__name__": "__tyd__"}
        exec(compile(py, "deneme.tyd", "exec"), g)
        k = calisma._Kurucu()
        g["_tyd_ekran"](k)
        self.assertEqual([o.ad for o in k.kok], ["yazı", "giriş", "düğme", "düğme", "düğme"])
        self.assertEqual(k.kok[1].bag, "ad")
        k.kok[2].olaylar["tıklanınca"]()                 # Artır: global puan + Python kapısı
        self.assertEqual(g["puan"], 2)
        k.kok[4].olaylar["tıklanınca"]()                 # döngüdeki "b" düğmesi kendi öğesini siler
        self.assertEqual(g["işler"], ["a"])

    def test_hazirla_sunucu_kipi(self):
        import tempfile
        from turkod_ide.diller import dil_bul
        hedef = tempfile.mkdtemp(prefix="tyd_sunucu_")
        try:
            with mock.patch("turkod_ide.platform_katmani.tyd_oynatici_yolu", lambda: "oynatici.exe"):
                py, hata = dil_bul("a.tyd").hazirla(self.PROGRAM, hedef, hedef)
            self.assertIsNone(hata)
            self.assertIn("_tyd_arayuz_baslat(_tyd_ekran, 'oynatici.exe'", py)
            compile(py, "p", "exec")
        finally:
            import shutil
            shutil.rmtree(hedef, ignore_errors=True)


@unittest.skipUnless(importlib.util.find_spec("sklearn"), "makine öğrenme araçları kurulu değil")
class Ogrenme(unittest.TestCase):
    def test_kendi_tablosundan_ogrenir(self):
        _kitaplik()
        k = ("kullan yapay_zekâ olarak yz\n"
             "t = yz.tablo(saat: liste(1, 2, 3, 4), puan: liste(50, 60, 70, 80))\n"
             "m = yz.tahminci()\nm.öğren(t, hedef: \"puan\")\n"
             "yazdır yuvarla(m.tahmin_et(saat: 6)), m.özellikler()\n")
        self.assertEqual(calistir(k), "100 liste(\"saat\")\n")

    def test_turkce_hata(self):
        _kitaplik()
        k = ("kullan yapay_zekâ olarak yz\nv = yz.örnek_veri(\"çiçekler\")\n"
             "m = yz.sınıflandırıcı(yöntem: \"ağaç\")\nm.öğren(v, hedef: \"tur\")\n")
        with self.assertRaisesRegex(ValueError, "\"tür\" mu demek istediniz"):
            calistir(k)


if __name__ == "__main__":
    unittest.main()
