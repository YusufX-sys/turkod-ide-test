"""kullan veritabanı Python'suz: EXE (Dart) ve TYD oynatıcı SQLite'a dart:ffi ile bağlanır.

Aynı program Python'da ve Dart'ta aynı çıktıyı vermeli (hata iletileri dahil).
"""
import json
import os
import shutil
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.diller.tyd_dili import _cozumle_denetle  # noqa: E402
from turkod_ide.tyd.ara_temsil import ara_temsil  # noqa: E402
from turkod_ide.tyd.birlestir import python_gerekir  # noqa: E402
from turkod_ide.tyd.dart_uretici import darta  # noqa: E402
from turkod_ide.tyd_exe import sdk_bul  # noqa: E402
from tests.tyd.test_dil_veri_hata import (  # noqa: E402
    IR_CALISTIR, Klasorlu, _calistir, _yaz, python_calistir)

ORNEK = '''kullan veritabanı

vt = veritabanı.aç("okul.db")
vt.çalıştır("CREATE TABLE IF NOT EXISTS öğrenci (ad TEXT, puan INTEGER, ort REAL)")
vt.çalıştır("INSERT INTO öğrenci VALUES (?, ?, ?)", "Ece", 90, 4.5)
vt.çalıştır("INSERT INTO öğrenci VALUES (?, ?, ?)", "Ali", 70, yok)
vt.sorgula("SELECT * FROM öğrenci ORDER BY puan DESC") içindeki her s için:
    yazdır s.ad, s.puan, s.ort
yazdır vt.ilk("SELECT ad FROM öğrenci WHERE puan < ?", 80).ad
yazdır vt.ilk("SELECT ad FROM öğrenci WHERE puan > 100")
yazdır vt.tablolar()
vt.kaydet("puanlar", liste(90, 70, "tam"))
yazdır vt.al("puanlar"), vt.al("yok_olan", "varsayılan")
dene:
    vt.sorgula("SELECT * FROM kuş")
olmazsa:
    yazdır hata
vt.kapat()
'''
BEKLENEN = [
    "Ece 90 4.5", "Ali 70 yok", "Ali", "yok", 'liste("öğrenci")', 'liste(90, 70, "tam") varsayılan',
    '"kuş" diye bir tablo yok; önce CREATE TABLE ile kur.',
]


class Hedef(unittest.TestCase):
    def test_python_gerekmez(self):
        agac, bilgi, t = _cozumle_denetle(ORNEK, KOK)
        self.assertEqual([x.metin() for x in t], [])
        self.assertFalse(python_gerekir(agac, bilgi, "exe"))
        self.assertFalse(python_gerekir(agac, bilgi, "oynatıcı"))
        self.assertTrue(python_gerekir(agac, bilgi, "ara"))      # canlı önizleme Python'la


class Calistir(Klasorlu):
    def test_python(self):
        out, err = python_calistir(ORNEK, self.klasor)
        self.assertEqual(out, BEKLENEN, err)

    @unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
    def test_dart(self):
        for ad in ("yorumlayici.dart", "c_kopru.dart", "hazir_kitapliklar.dart"):
            shutil.copy2(os.path.join(KOK, "tyd_oynatici", "lib", ad), self.klasor)
        agac, bilgi, _t = _cozumle_denetle(ORNEK, self.klasor)
        _yaz(self.klasor, "main.dart", darta(agac, bilgi, sonda_bekle=False))
        kod, out, err = _calistir([sdk_bul("dart"), "run", "main.dart"], self.klasor)
        self.assertEqual(out, BEKLENEN, err)
        os.remove(os.path.join(self.klasor, "okul.db"))
        _yaz(self.klasor, "program.tydj", json.dumps(ara_temsil(agac, bilgi, "", hedef="oynatıcı"),
                                                    ensure_ascii=False))
        _yaz(self.klasor, "ir.dart", IR_CALISTIR.replace(
            "import 'yorumlayici.dart';",
            "import 'yorumlayici.dart';\nimport 'hazir_kitapliklar.dart';").replace(
            "  final ir =", "  tydHazirKitapliklariKur();\n  final ir ="))
        kod, out, err = _calistir([sdk_bul("dart"), "run", "ir.dart", "program.tydj"], self.klasor)
        self.assertEqual(out, BEKLENEN, err)


if __name__ == "__main__":
    unittest.main()
