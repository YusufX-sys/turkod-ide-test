"""Türün komutuna adlı girdi: k.ekle(2, sefer: 3), k.ekle(sefer: 2, miktar: 10).

Denetçi zorunlu girdinin adıyla verilmesini kabul eder; Python, Dart (EXE ve oynatıcı) ve
JavaScript aynı sonucu verir.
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
from turkod_ide.tyd.dart_uretici import darta  # noqa: E402
from turkod_ide.tyd.js_uretici import JsUretici  # noqa: E402
from turkod_ide.tyd_exe import sdk_bul  # noqa: E402
from tests.tyd.test_dil_veri_hata import (  # noqa: E402
    IR_CALISTIR, NODE, Klasorlu, _calistir, _yaz, python_calistir, teshisler)

ORNEK = '''tür Kumbara:
    para: sayı = 0

    komut ekle(miktar: sayı, sefer: sayı = 1):
        bu.para = bu.para + miktar * sefer
        ver bu.para

k = Kumbara()
yazdır k.ekle(5)
yazdır k.ekle(2, sefer: 3)
yazdır k.ekle(sefer: 2, miktar: 10)
'''
BEKLENEN = ["5", "11", "31"]


class Denetim(unittest.TestCase):
    def test_adli_zorunlu_girdi(self):
        self.assertEqual(teshisler(ORNEK), [])

    def test_eksik_ve_iki_kez(self):
        bas = ORNEK.split("k = Kumbara()")[0] + "k = Kumbara()\n"
        self.assertEqual(teshisler(bas + "k.ekle(sefer: 2)\n"),
                         ['"ekle" için "miktar" girdisi verilmedi.'])
        self.assertEqual(teshisler(bas + "k.ekle(3, miktar: 2)\n"),
                         ['"miktar" girdisi iki kez verildi.'])


class Hedefler(Klasorlu):
    def test_python(self):
        out, err = python_calistir(ORNEK, self.klasor)
        self.assertEqual(out, BEKLENEN, err)

    @unittest.skipUnless(NODE, "Node.js yok")
    def test_javascript(self):
        agac, bilgi, _t = _cozumle_denetle(ORNEK, self.klasor)
        _yaz(self.klasor, "program.mjs", JsUretici(agac, bilgi).uret([]))
        shutil.copy2(os.path.join(KOK, "turkod_ide", "tyd", "kitaplik", "tyd_calisma.js"), self.klasor)
        kod, out, err = _calistir([NODE, "program.mjs"], self.klasor)
        self.assertEqual(out, BEKLENEN, err)

    @unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
    def test_dart(self):
        for ad in ("yorumlayici.dart", "c_kopru.dart", "hazir_kitapliklar.dart"):
            shutil.copy2(os.path.join(KOK, "tyd_oynatici", "lib", ad), self.klasor)
        agac, bilgi, _t = _cozumle_denetle(ORNEK, self.klasor)
        _yaz(self.klasor, "main.dart", darta(agac, bilgi))
        kod, out, err = _calistir([sdk_bul("dart"), "run", "main.dart"], self.klasor)
        self.assertEqual(out, BEKLENEN, err)
        _yaz(self.klasor, "program.tydj", json.dumps(ara_temsil(agac, bilgi, ""), ensure_ascii=False))
        _yaz(self.klasor, "ir.dart", IR_CALISTIR)
        kod, out, err = _calistir([sdk_bul("dart"), "run", "ir.dart", "program.tydj"], self.klasor)
        self.assertEqual(out, BEKLENEN, err)


if __name__ == "__main__":
    unittest.main()
