"""TYD'nin Faz 2-3 özellikleri: sabit, komutu girdi olarak veren liste yöntemleri (süz,
dönüştür, bul, sırala(göre:)), yeni liste / yazı yöntemleri, aralık(…, adım:), test blokları
(turkod test), öğe türlü listeler / sözlükler ve kitaplıkta _ ile başlayan gizli adlar.

Aynı program her hedefte aynı çıktıyı vermeli: Python, Dart (EXE ve oynatıcı), JavaScript."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.diller.tyd_dili import _cozumle_denetle  # noqa: E402
from turkod_ide.tyd.ara_temsil import ara_temsil  # noqa: E402
from turkod_ide.tyd.dart_uretici import darta  # noqa: E402
from turkod_ide.tyd.js_uretici import JsUretici  # noqa: E402
from turkod_ide.tyd_exe import sdk_bul  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_dil_veri_hata import IR_CALISTIR, NODE, _calistir, _yaz, python_calistir, teshisler  # noqa: E402

ORNEK = '''sabit GEÇME_NOTU = 50

komut geçti_mi(not_):
    ver not_ >= GEÇME_NOTU

komut iki_katı(x):
    ver x * 2

komut uzunluğu(s):
    ver uzunluk(s)

komut çok_büyük_mü(x):
    ver x > 100

notlar = liste(70, 30, 90, 45)
yazdır notlar.süz(geçti_mi)
yazdır notlar.dönüştür(iki_katı)
yazdır notlar.bul(geçti_mi), notlar.bul(çok_büyük_mü)
adlar = liste("Zeynep", "Ali", "Can")
adlar.sırala(göre: uzunluğu)
yazdır adlar
yazdır notlar.parça(2, 3), notlar.ilk(), notlar.son(), notlar.sıra(90), notlar.sıra(5)
yazdır adlar.birleştir(", "), liste(1, 2).birleştir()
notlar.ekle_başa(10)
yazdır notlar, notlar.boş_mu(), liste().boş_mu()
yazdır "merhaba".başlıyor_mu("mer"), "merhaba".bitiyor_mu("ba"), "merhaba".parça(4, 7)
yazdır "ha".tekrar(3), "kedi".harfler(), "".boş_mu()
yazdır aralık(10, 1, adım: -3), aralık(1, 10, adım: 4), aralık(5, adım: 2)

test "geçme notu":
    doğrula geçti_mi(50)
    doğrula geçti_mi(49) = yanlış
'''
BEKLENEN = [
    "liste(70, 90)",
    "liste(140, 60, 180, 90)",
    "70 yok",
    'liste("Ali", "Can", "Zeynep")',
    "liste(30, 90) 70 45 3 0",
    "Ali, Can, Zeynep 12",
    "liste(10, 70, 30, 90, 45) yanlış doğru",
    "doğru doğru haba",
    'hahaha liste("k", "e", "d", "i") doğru',
    "liste(10, 7, 4, 1) liste(1, 5, 9) liste(1, 3, 5)",
]

TESTLI = '''tür Öğrenci:
    ad: yazı
    puan: sayı = 0
    notlar: liste(sayı) = liste()

    komut geçti_mi():
        ver bu.puan >= 50

komut ortalama(l: liste(sayı)):
    toplam_ = 0
    l içindeki her x için:
        toplam_ = toplam_ + x
    ver toplam_ / uzunluk(l)

yazdır "program çalıştı", girdi("ad? ")

test "geçme notu":
    doğrula Öğrenci("Ece", 90).geçti_mi()
    doğrula Öğrenci("Ali", 10).geçti_mi() = yanlış

test "ortalama":
    yazdır "deniyorum"
    doğrula ortalama(liste(2, 4)) = 3
    doğrula ortalama(liste(1, 2)) = 2

test "hata veren":
    doğrula ortalama(liste()) = 0
'''
TESTLI_BEKLENEN = [
    "✓ geçme notu",
    "  │ deniyorum",
    "✗ ortalama — 24. satır: Beklenen: 2, bulunan: 1.5",
    "✗ hata veren (26. satırdaki test) — Sıfıra bölünemez.",
    "",
    "3 test: 1 geçti, 2 kaldı.",
]


class Klasorlu(unittest.TestCase):
    def setUp(self):
        self.klasor = tempfile.mkdtemp(prefix="tyd_faz2_")

    def tearDown(self):
        shutil.rmtree(self.klasor, ignore_errors=True)


class Denetim(unittest.TestCase):
    def test_ornek_hatasiz(self):
        self.assertEqual(teshisler(ORNEK), [])
        self.assertEqual(teshisler(TESTLI), [])

    def test_yanlislar(self):
        kod = '''sabit EN_ÇOK = 10
EN_ÇOK = 11
komut f(a, b):
    ver a + b
komut g(l: liste(sayı), s: sözlük(yazı, sayı)):
    l.ekle("x")
    s.koy(1, "y")
    EN_ÇOK = 3
    sabit İÇ = 1
    test "içeride":
        doğrula 1 = 1
l = liste(1, 2)
yazdır l.süz(3), l.süz(f)
l içindeki her EN_ÇOK için:
    yazdır 1
'''
        t = " | ".join(teshisler(kod))
        for parca in ('"EN_ÇOK" bir sabit', "yalnızca sayı tutar", "anahtarı yazı olmalı",
                      "değerleri sayı olmalı", "sabit programın en üstünde",
                      "test bloğu programın en üstünde", "süz bir komut ister",
                      '"f" komutu tek girdi almalı'):
            self.assertIn(parca, t)
        self.assertEqual(t.count('"EN_ÇOK" bir sabit'), 3, t)

    def test_tanimdan_once_kullanim(self):
        t = teshisler("yazdır f()\nkomut f():\n    ver 1\n")
        self.assertEqual(len(t), 1)
        self.assertIn("2. satırda tanımlanıyor", t[0])
        # komutun içinden sonraki komutu çağırmak serbest
        self.assertEqual(teshisler("komut a():\n    ver b()\nkomut b():\n    ver 1\nyazdır a()\n"), [])

    def test_baglama_bagli_sozcukler(self):
        # sabit, test, doğrula başka yerde sıradan addır: eski programlar bozulmaz
        self.assertEqual(teshisler('sabit = 1\ntest = 2\ndoğrula = 3\nyazdır sabit + test + doğrula\n'), [])

    def test_oge_turlu_dongu(self):
        t = teshisler("komut f(l: liste(sayı)):\n    l içindeki her x için:\n        eğer x:\n            yazdır 1\n")
        self.assertEqual(len(t), 1, t)


class KitaplikGizliAd(Klasorlu):
    def test_gizli_ad(self):
        _yaz(self.klasor, "okul.tyd", "komut _yardımcı():\n    ver 1\n\nkomut açık():\n    ver _yardımcı() + 1\n")
        _a, _b, t = _cozumle_denetle('kullan "okul.tyd"\nyazdır okul.açık(), okul._yardımcı()\n',
                                     self.klasor)
        self.assertEqual(len(t), 1)
        self.assertIn('"_yardımcı" kitaplığın kendine ait', t[0].ileti)
        out, err = python_calistir('kullan "okul.tyd"\nyazdır okul.açık()\n', self.klasor)
        self.assertEqual(out, ["2"], err)


class Python(Klasorlu):
    def test_ornek(self):
        out, err = python_calistir(ORNEK, self.klasor)
        self.assertEqual(out, BEKLENEN, err)

    def test_testler_programda_calismaz(self):
        out, err = python_calistir(TESTLI.replace('girdi("ad? ")', '"!"'), self.klasor)
        self.assertEqual(out, ["program çalıştı !"], err)

    def test_turkod_test(self):
        _yaz(self.klasor, "program.tyd", TESTLI)
        r = subprocess.run([sys.executable, "-X", "utf8", "-c",
                            "import sys; sys.path.insert(0, sys.argv[1]);"
                            "from turkod_ide import calistirici;"
                            "sys.exit(calistirici.cli_main(['test', 'program.tyd']))", KOK],
                           cwd=self.klasor, capture_output=True, encoding="utf-8", timeout=120)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertEqual([s for s in r.stdout.splitlines() if "kelime" not in s], TESTLI_BEKLENEN,
                         r.stderr)

    def test_turkod_test_hepsi_gecer(self):
        _yaz(self.klasor, "program.tyd", ORNEK)
        r = subprocess.run([sys.executable, "-X", "utf8", "-c",
                            "import sys; sys.path.insert(0, sys.argv[1]);"
                            "from turkod_ide import calistirici;"
                            "sys.exit(calistirici.cli_main(['test', 'program.tyd']))", KOK],
                           cwd=self.klasor, capture_output=True, encoding="utf-8", timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("✓ geçme notu", r.stdout)
        self.assertIn("1 test: 1 geçti. Hepsi tamam!", r.stdout)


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

    def test_oynatici(self):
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


if __name__ == "__main__":
    unittest.main()
