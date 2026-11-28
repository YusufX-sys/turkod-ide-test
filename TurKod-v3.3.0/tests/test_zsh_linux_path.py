"""zsh kullananlarda `turkod` komutunun PATH satırı .zshrc'ye de yazılır.

Linux terminallerinin çoğu zsh'yi giriş kabuğu olarak açmaz ve yalnızca
.zshrc'yi okur; satır eskiden yalnızca .zprofile'a yazılıyordu.
"""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

with contextlib.redirect_stdout(io.StringIO()):
    from turkod_ide.platform_katmani import _posix  # noqa: E402


class ZshPathTesti(unittest.TestCase):
    def setUp(self):
        self._gecici = tempfile.TemporaryDirectory()
        self.ev = self._gecici.name
        self.addCleanup(self._gecici.cleanup)
        yama = mock.patch.object(_posix, "_ev", lambda *p: os.path.join(self.ev, *p))
        yama.start()
        self.addCleanup(yama.stop)

    def _oku(self, ad):
        with open(os.path.join(self.ev, ad), encoding="utf-8") as f:
            return f.read()

    def test_zsh_icin_zprofile_ve_zshrc(self):
        dosyalar = [os.path.basename(d) for d in _posix.kabuk_dosyalari("/bin/zsh")]
        self.assertEqual(dosyalar, [".zprofile", ".zshrc"])

    def test_ekle_ve_kaldir_zshrc_de(self):
        for d in _posix.kabuk_dosyalari("/usr/bin/zsh"):
            _posix._satir_ekle(d)
            _posix._satir_ekle(d)  # ikinci kez eklenmez
        self.assertEqual(self._oku(".zshrc").count(_posix.KABUK_IZI), 1)
        self.assertEqual(self._oku(".zprofile").count(_posix.KABUK_IZI), 1)
        for d in _posix._tum_kabuk_dosyalari():
            _posix._satiri_kaldir(d)
        self.assertNotIn(_posix.KABUK_IZI, self._oku(".zshrc"))
        self.assertNotIn(".local/bin", self._oku(".zshrc"))


if __name__ == "__main__":
    unittest.main()
