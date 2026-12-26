"""Çalışırken çıkan hata her hedefte doğru satırı (ve kitaplıktaysa doğru dosyayı) gösterir."""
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

from tests.tyd.test_dil_veri_hata import IR_CALISTIR, _yaz  # noqa: E402
from turkod_ide import platform_katmani  # noqa: E402
from turkod_ide.diller import dil_bul  # noqa: E402
from turkod_ide.diller.tyd_dili import _cozumle_denetle  # noqa: E402
from turkod_ide.tyd.ara_temsil import ara_temsil  # noqa: E402
from turkod_ide.tyd.dart_uretici import darta  # noqa: E402
from turkod_ide.tyd_exe import sdk_bul  # noqa: E402

KITAP = ("-- kitaplık\nkomut böl(a, b):\n    c = a\n    ver c / b\n\ntür Kasa:\n    para: sayı = 0\n"
         "    komut pay(n):\n        ver bu.para / n\n")
# (ad, program, beklenen yer). Bölen açıkça 0 yazılmaz: denetçi onu çalışmadan söyler (TYD0322).
VAKALAR = [
    ("kitaplıkta", 'kullan "kitap.tyd" olarak k\nyazdır "a"\n\n\n\nyazdır k.böl(4, 0)\n', ("kitap.tyd", 4)),
    ("kitaplıktaki türde", 'kullan "kitap.tyd" olarak k\nx = k.Kasa(5)\nyazdır x.pay(0)\n', ("kitap.tyd", 9)),
    ("kitaplıktan dönünce", 'kullan "kitap.tyd" olarak k\nyazdır "a"\nyazdır k.böl(4, 2) / k.böl(0, 2)\n', (None, 3)),
    ("komuttan dönünce", "komut iki(x):\n    y = x\n    ver y\n\nyazdır iki(1) / iki(0)\n", (None, 5)),
    ("versiz komuttan dönünce", 'n = 0\nkomut yap():\n    n = n + 1\n\nyazdır liste(yap(), 1 / uzunluk(""))\n', (None, 5)),
    ("programda", "a = 0\nyazdır 1\nyazdır 5 / a\n", (None, 3)),
]


def yer_metni(dosya, satir):
    return f"{dosya}, {satir}. satır" if dosya else f"{satir}. satır"


class HataSatiri(unittest.TestCase):
    def setUp(self):
        self.klasor = tempfile.mkdtemp(prefix="tyd_satir_")
        self.addCleanup(shutil.rmtree, self.klasor, True)
        _yaz(self.klasor, "kitap.tyd", KITAP)

    def coz(self, kod):
        agac, bilgi, t = _cozumle_denetle(kod, self.klasor)
        self.assertEqual([str(x) for x in t if x.onem == "hata"], [])
        return agac, bilgi

    @unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
    def test_exe_ve_onizleme(self):
        for ad in ("yorumlayici.dart", "c_kopru.dart", "hazir_kitapliklar.dart"):
            shutil.copy2(os.path.join(KOK, "tyd_oynatici", "lib", ad), self.klasor)
        _yaz(self.klasor, "ir.dart", IR_CALISTIR.replace(
            "  Yorumlayici(", "  try {\n  Yorumlayici(").replace("as List);\n}", "as List);\n  } on TydHata catch (h) {\n"
            "    stderr.writeln('Hata (${h.yer}): ${h.mesaj}');\n    stderr.writeln(h);\n  }\n}"))
        for n, (ad, kod, yer) in enumerate(VAKALAR):
            agac, bilgi = self.coz(kod)
            _yaz(self.klasor, f"exe{n}.dart", darta(agac, bilgi))
            _yaz(self.klasor, f"p{n}.tydj", json.dumps(ara_temsil(agac, bilgi, ""), ensure_ascii=False))
        dart = sdk_bul("dart")
        surecler = [(ad, yer, hedef, subprocess.Popen(
            [dart, "run", *arg], cwd=self.klasor, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8",
            **platform_katmani.gizli_surec_ayarlari()))
            for n, (ad, _kod, yer) in enumerate(VAKALAR)
            for hedef, arg in (("exe", [f"exe{n}.dart"]), ("önizleme", ["ir.dart", f"p{n}.tydj"]))]
        for ad, yer, hedef, s in surecler:
            _out, err = s.communicate(timeout=300)
            with self.subTest(ad, hedef=hedef):
                self.assertIn(f"Hata ({yer_metni(*yer)}): Sıfıra bölünemez.", err)
                if hedef == "önizleme":
                    bas = f"{yer[0]} {yer[1]}. satırında: " if yer[0] else f"{yer[1]}. satırda: "
                    self.assertIn("\n" + bas + "Sıfıra bölünemez.", err)

    @unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
    def test_exe_cok_derin_cagriyi_turkce_soyler(self):
        for ad in ("yorumlayici.dart", "c_kopru.dart", "hazir_kitapliklar.dart"):
            shutil.copy2(os.path.join(KOK, "tyd_oynatici", "lib", ad), self.klasor)
        agac, bilgi = self.coz("komut s(n):\n    eğer n = 0:\n        ver 0\n    ver 1 + s(n - 1)\nyazdır s(1000000)\n")
        _yaz(self.klasor, "derin.dart", darta(agac, bilgi))
        r = subprocess.run([sdk_bul("dart"), "run", "derin.dart"], cwd=self.klasor, capture_output=True,
                           encoding="utf-8", errors="replace", timeout=180, **platform_katmani.gizli_surec_ayarlari())
        self.assertIn("Komutlar birbirini iç içe çok fazla çağırdı", r.stderr)
        self.assertNotIn("Stack Overflow", r.stderr)

    @unittest.skipUnless(platform_katmani.godot_bul(), "Godot 4 bulunamadı")
    def test_oyun(self):
        for ad, kod, yer in VAKALAR:
            hedef = tempfile.mkdtemp(prefix="tyd_satir_oyun_")
            self.addCleanup(shutil.rmtree, hedef, True)
            _py, hata = dil_bul("a.tyd").hazirla("kullan oyun\n" + kod, self.klasor, hedef)
            self.assertIsNone(hata)
            r = subprocess.run([platform_katmani.godot_bul(), "--headless", "--path", os.path.join(hedef, "oyun")],
                               capture_output=True, encoding="utf-8", errors="replace", timeout=120,
                               **platform_katmani.gizli_surec_ayarlari())
            yer = yer if yer[0] else (None, yer[1] + 1)
            with self.subTest(ad):
                self.assertIn(f"Hata ({yer_metni(*yer)}): Sıfıra bölünemez.", r.stderr)


if __name__ == "__main__":
    unittest.main()
