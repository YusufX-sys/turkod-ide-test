"""IDE çekirdeği ve sunucu, dili dosya uzantısına göre seçer."""
import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

_SANAL_EV = tempfile.mkdtemp(prefix="turkod_test_ev_")
import atexit  # noqa: E402
atexit.register(shutil.rmtree, _SANAL_EV, True)
for _degisken in ("USERPROFILE", "HOME", "LOCALAPPDATA"):
    os.environ[_degisken] = _SANAL_EV

with contextlib.redirect_stdout(io.StringIO()):
    from turkod_ide.ide_core import IDECore
    from turkod_ide import server

_CORE = None


def core():
    global _CORE
    if _CORE is None:
        with contextlib.redirect_stdout(io.StringIO()):
            _CORE = IDECore()
    return _CORE


HATASIZ = 'yazdır("a")\n'
HATALI = 'eğer x\n    yazdır(1)\n'


class CekirdekYonlendirme(unittest.TestCase):
    def test_trpy_denetim_degismedi(self):
        for k in (HATASIZ, HATALI):
            self.assertEqual(core().syntax_kontrol(k),
                             core().syntax_kontrol(k, dosya="a.trpy"))

    def test_py_denetim_turkod_uyarisi_yok(self):
        s = core().syntax_kontrol("yazdır = 1\n", dosya="a.py")
        self.assertTrue(s["basarili"])
        self.assertEqual(s["hatalar"], [])

    def test_duz_dosya_denetim_bos(self):
        s = core().syntax_kontrol("# Başlık\n- madde", dosya="BENIOKU.md")
        self.assertTrue(s["basarili"])
        self.assertEqual(s["hatalar"], [])

    def test_python_kodu_hazirla_py_cevirisiz(self):
        d = tempfile.mkdtemp()
        try:
            py, hata = core()._python_kodu_hazirla("print('a')\n", "a.py", d)
            self.assertIsNone(hata)
            self.assertEqual(py, "print('a')\n")
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_duz_dosya_calismaz(self):
        with mock.patch("subprocess.Popen") as popen:
            r = core().kodu_calistir("merhaba", dosya="x.md")
            self.assertFalse(popen.called)
        self.assertIn("Bu dosya türü çalıştırılamaz.", r.get("hata", ""))
        r = core().debug_baslat(kod="merhaba", dosya="x.md")
        self.assertIn("Bu dosya türü çalıştırılamaz.", r.get("hata", ""))

    def test_py_bicimlendirilmez(self):
        r = core().kodu_bicimlendir("x=1", dosya="a.py")
        self.assertEqual(r["kod"], "x=1")
        self.assertFalse(r["degisti"])

    def test_akilli_duzelt_yalniz_turkod(self):
        r = core().duzelt_kod("print('a'\n", calistirma_izni=False, dosya="a.py")
        self.assertFalse(r["ok"])
        self.assertIn("yalnızca TürKod", r["hata"])
        self.assertEqual(core().calistirma_riskleri("import os\nos.remove('x')\n", dosya="a.py"), [])

    def test_debug_dili_sifirlanir(self):
        core()._debug_dili = None
        core().debug_baslat(kod="def f(:\n", dosya="a.py")
        core().debug_baslat(kod="eğer x\n", dosya="b.trpy")
        self.assertEqual(core()._ifadeyi_cevir("uzunluk(x)"), "len(x)")

    def test_cli_kontrol_dosya_turu(self):
        from turkod_ide import calistirici
        d = tempfile.mkdtemp()
        try:
            yol = os.path.join(d, "a.md")
            with open(yol, "w", encoding="utf-8") as f:
                f.write("eğer x\n")
            satirlar = []
            with mock.patch.object(calistirici, "_cekirdek", return_value=core()):
                self.assertEqual(calistirici.dosya_kontrol(yol, satirlar.append), 0)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_trpy_bicimlendirme_degismedi(self):
        k = "eğer Doğru:\n  yazdır(1)\n"
        self.assertEqual(core().kodu_bicimlendir(k),
                         core().kodu_bicimlendir(k, dosya="a.trpy"))


class SunucuProtokolu(unittest.TestCase):
    def setUp(self):
        self._eski = server.core
        server.core = core()

    def tearDown(self):
        server.core = self._eski

    def test_dosyasiz_cagri_turkod(self):
        self.assertEqual(server._cmd_syntax_kontrol({"kod": HATALI}),
                         core().syntax_kontrol(HATALI))

    def test_dosya_alani_iletilir(self):
        self.assertTrue(server._cmd_syntax_kontrol({"kod": HATALI})["hatalar"])
        r = server._cmd_syntax_kontrol({"kod": HATALI, "dosya": "a.md"})
        self.assertEqual(r["hatalar"], [])
        r = server._cmd_kodu_bicimlendir({"kod": "x=1", "dosya": "a.py"})
        self.assertEqual(r["kod"], "x=1")

    def test_dil_listesi(self):
        liste = server.SYNC_COMMANDS["dil_listesi"]({})
        turkod = [d for d in liste if d["kimlik"] == "turkod"][0]
        self.assertEqual(turkod["uzantilar"], [".trpy"])


if __name__ == "__main__":
    unittest.main()
