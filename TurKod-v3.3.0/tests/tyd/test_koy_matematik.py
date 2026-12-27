"""liste.koy(sıra, değer) ve `kullan matematik` hazır kitaplığı.

Aynı program her hedefte aynı çıktıyı vermeli: Python, Dart (EXE ve oynatıcı / önizleme),
JavaScript (npm paketi) ve oyun (Godot, kuruluysa başsız çalıştırılır). Açılar derece
cinsindendir; tam değerler .0 olmadan yazılır; hata iletileri Türkçe ve her yerde aynıdır."""
import inspect
import json
import os
import shutil
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide import platform_katmani  # noqa: E402
from turkod_ide.diller.tyd_dili import _cozumle_denetle  # noqa: E402
from turkod_ide.tyd import alanlar  # noqa: E402
from turkod_ide.tyd.ara_temsil import ara_temsil  # noqa: E402
from turkod_ide.tyd.birlestir import python_gerekir  # noqa: E402
from turkod_ide.tyd.dart_uretici import darta  # noqa: E402
from turkod_ide.tyd.js_uretici import JsUretici  # noqa: E402
from turkod_ide.tyd_exe import sdk_bul  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_dil_veri_hata import IR_CALISTIR, NODE, _calistir, _yaz, python_calistir, teshisler  # noqa: E402
from test_oyun_dene import _godot_calistir  # noqa: E402

ORNEK = '''kullan matematik

notlar = liste(70, 30, 90)
notlar.koy(2, 55)
yazdır notlar
adlar = liste("Ece", "Can")
adlar.koy(1, "Ela")
yazdır adlar, uzunluk(adlar)

yazdır matematik.karekök(16), matematik.karekök(2), matematik.üs(2, 10), matematik.üs(9, 0.5)
yazdır matematik.pi
yazdır matematik.sin(30), matematik.sin(90), matematik.cos(60), matematik.cos(90), matematik.tan(45)
yazdır matematik.sin(-30), matematik.cos(180), matematik.sin(1)
yazdır matematik.aşağı_yuvarla(3.7), matematik.yukarı_yuvarla(3.2), matematik.aşağı_yuvarla(-3.5)
yazdır matematik.uzaklık(0, 0, 3, 4), matematik.uzaklık(1, 1, 2, 2)
yazdır matematik.açı(0, 0, 10, 0), matematik.açı(0, 0, 10, 10), matematik.açı(0, 0, -5, 0), matematik.açı(0, 0, 0, -3)
r = matematik.rastgele_ondalık()
yazdır r >= 0 ve r <= 1
yazdır matematik

komut çember_alanı(yarıçap):
    ver matematik.pi * matematik.üs(yarıçap, 2)
yazdır yuvarla(çember_alanı(10), 2)

yazı_ = "elma"
dene:
    notlar.koy(5, 1)
olmazsa:
    yazdır hata
dene:
    notlar.koy(0, 1)
olmazsa:
    yazdır hata
dene:
    yazdır matematik.karekök(-4)
olmazsa:
    yazdır hata
dene:
    yazdır matematik.karekök(yazı_)
olmazsa:
    yazdır hata
dene:
    yazdır matematik.tan(90)
olmazsa:
    yazdır hata
dene:
    yazdır matematik.üs(0, -1)
olmazsa:
    yazdır hata
dene:
    yazdır matematik.üs(-8, 0.5)
olmazsa:
    yazdır hata
dene:
    yazdır matematik.açı(2, 3, 2, 3)
olmazsa:
    yazdır hata
'''
BEKLENEN = [
    "liste(70, 55, 90)",
    'liste("Ela", "Can") 2',
    "4 1.41421356237 1024 3",
    "3.14159265359",
    "0.5 1 0.5 0 1",
    "-0.5 -1 0.017452406437",
    "3 4 -4",
    "5 1.41421356237",
    "0 45 180 -90",
    "doğru",
    "matematik kitaplığı",
    "314.16",
    "Listede 5. öğe yok, listede 3 öğe var.",
    "Listede 0. öğe yok, listede 3 öğe var.",
    "Eksi bir sayının karekökü alınamaz.",
    '"karekök" bir sayı bekliyor; burada yazı var.',
    "90 derecenin tanjantı yok (tanımsız).",
    "Sıfıra bölünemez.",
    "Eksi bir sayının kesirli üssü alınamaz.",
    "İki nokta aynı yerde; aradaki açı bulunamaz.",
]


class Klasorlu(unittest.TestCase):
    def setUp(self):
        self.klasor = tempfile.mkdtemp(prefix="tyd_koy_mat_")

    def tearDown(self):
        shutil.rmtree(self.klasor, ignore_errors=True)


class Denetim(unittest.TestCase):
    def test_ornek_hatasiz(self):
        self.assertEqual(teshisler(ORNEK), [])

    def test_koy_denetimi(self):
        t = teshisler('l = liste(1, 2)\nl.koy(1)\n'
                      'komut f(x: liste(sayı)):\n    x.koy(1, "a")\n    x.koy(1, 5)\n'
                      'komut g(s: sözlük(yazı, sayı)):\n    s.koy("a", 1)\n')
        self.assertEqual(len(t), 2, t)
        self.assertIn('"koy" 2 girdi alıyor, burada 1 verildi.', t[0])
        self.assertIn("Bu liste yalnızca sayı tutar; buraya yazı eklenemez.", t[1])

    def test_matematik_denetimi(self):
        t = teshisler("kullan matematik\nmatematik.pi = 3\nyazdır matematik.karekok(2)\n"
                      "yazdır matematik.sin(1, 2)\nyazdır matematik.pi + 1\n")
        self.assertEqual(len(t), 3, t)
        self.assertIn('"matematik.pi" değiştirilemez', t[0])
        self.assertIn('matematik türünde "karekok" diye bir şey yok.', t[1])
        self.assertIn('"sin" 1 girdi alıyor, burada 2 verildi.', t[2])
        # pi bir sayıdır: yazıyla toplanınca yanlış tür bildirilir
        self.assertTrue(teshisler('kullan matematik\nx = matematik.pi - "a"\n'))

    def test_oyunda_izinli(self):
        self.assertEqual(teshisler("kullan oyun\nkullan matematik\n"
                                   "yazdır matematik.uzaklık(0, 0, 3, 4)\n"), [])

    def test_python_gerekmez(self):
        agac, bilgi, t = _cozumle_denetle(ORNEK, None)
        self.assertEqual([x.ileti for x in t], [])
        for hedef in ("ara", "web", "exe", "oynatıcı"):
            self.assertFalse(python_gerekir(agac, bilgi, hedef), hedef)
        ir = ara_temsil(agac, bilgi, "", hedef="web")
        self.assertIn({"t": "alan", "s": 1, "ad": "matematik", "alan": "matematik"}, ir["govde"])


class ImzaUyumu(unittest.TestCase):
    def test_python_imzalari(self):
        sys.path.insert(0, os.path.join(KOK, "turkod_ide", "tyd", "kitaplik"))
        try:
            import standart
        finally:
            sys.path.pop(0)
        for ad, imza in alanlar.ALANLAR["matematik"]["uyeler"].items():
            uye = getattr(standart.matematik, ad)
            if isinstance(imza, str):
                self.assertIsInstance(uye, float, ad)
                continue
            p = list(inspect.signature(uye).parameters.values())
            self.assertEqual(len(p), imza[0], ad)
            self.assertEqual(len(p), imza[1], ad)


class Python(Klasorlu):
    def test_ornek(self):
        out, err = python_calistir(ORNEK, self.klasor)
        self.assertEqual(out, BEKLENEN, err)


@unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
class DartHedefleri(Klasorlu):
    def setUp(self):
        super().setUp()
        for ad in ("yorumlayici.dart", "c_kopru.dart", "hazir_kitapliklar.dart"):
            shutil.copy2(os.path.join(KOK, "tyd_oynatici", "lib", ad), self.klasor)
        self.agac, self.bilgi, t = _cozumle_denetle(ORNEK, self.klasor)
        self.assertEqual([x.ileti for x in t], [])

    def test_exe(self):
        _yaz(self.klasor, "main.dart", darta(self.agac, self.bilgi))
        _kod, out, err = _calistir([sdk_bul("dart"), "run", "main.dart"], self.klasor)
        self.assertEqual(out, BEKLENEN, err)

    def test_onizleme(self):
        """Canlı önizleme ("ara" hedefi): hazır kitaplıkların kurulmadığı yalın yorumlayıcı."""
        _yaz(self.klasor, "program.tydj", json.dumps(ara_temsil(self.agac, self.bilgi, ""),
                                                    ensure_ascii=False))
        _yaz(self.klasor, "ir.dart", IR_CALISTIR)
        _kod, out, err = _calistir([sdk_bul("dart"), "run", "ir.dart", "program.tydj"], self.klasor)
        self.assertEqual(out, BEKLENEN, err)


@unittest.skipUnless(NODE, "Node.js yok")
class JavaScript(Klasorlu):
    def test_ornek(self):
        agac, bilgi, t = _cozumle_denetle(ORNEK, self.klasor)
        self.assertEqual([x.ileti for x in t], [])
        _yaz(self.klasor, "program.mjs", JsUretici(agac, bilgi).uret([]))
        shutil.copy2(os.path.join(KOK, "turkod_ide", "tyd", "kitaplik", "tyd_calisma.js"), self.klasor)
        _kod, out, err = _calistir([NODE, "program.mjs"], self.klasor)
        self.assertEqual(out, BEKLENEN, err)


@unittest.skipUnless(platform_katmani.godot_bul(), "Godot 4 bulunamadı")
class Godot(Klasorlu):
    def test_oyunda_ayni(self):
        r, satirlar = _godot_calistir(self, "kullan oyun\n" + ORNEK + "oyun.bitir()\n")
        self.assertEqual(satirlar, BEKLENEN, r.stderr[-2000:])

    def test_buyuk_ve_kucuk_sayilar(self):
        """Çok büyük / küçük sayılar Python'daki gibi yazılır (eskiden 1.267651e+30)."""
        sayilar = ["2.0 * 3 / 7", "10.5 * 1000000000000", "matematik.üs(2.5, 100)", "matematik.üs(10, 19.5)",
                   "0 - matematik.üs(7, 40.5)", "1 / 3000000", "0 - 1 / 70000", "1 / 100000",
                   "matematik.üs(10, 15)", "123456789012.7", "999999999999.96", "1 / 8192"]
        kod = "kullan matematik\n" + "".join(f"yazdır {s}\n" for s in sayilar)
        beklenen, hata = python_calistir(kod, self.klasor)
        self.assertEqual(len(beklenen), len(sayilar), hata)
        r, satirlar = _godot_calistir(self, "kullan oyun\n" + kod + "oyun.bitir()\n")
        self.assertEqual(satirlar, beklenen, r.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
