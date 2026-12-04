""".tyd dosyaları da .trpy gibi TürKod'la ilişkilendirilir (Windows kayıt yazımı)."""
import os
import sys
import unittest
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.platform_katmani import windows  # noqa: E402


class DosyaIliskisi(unittest.TestCase):
    def test_tyd_kaydedilir(self):
        yazilan = []
        sahte_reg = mock.MagicMock()
        with mock.patch.object(windows, "_winreg", return_value=sahte_reg), \
                mock.patch.object(windows, "_yollar", return_value={
                    "ikon": "ikon.ico", "backend_exe": "b.exe", "editor_exe": "e.exe"}), \
                mock.patch.object(windows, "_yaz", side_effect=lambda a, b, c: yazilan.append((a, b, c))), \
                mock.patch.object(windows, "_dosya_turu_bildir"):
            windows._iliskilendir(True)
        for uz in (".trpy", ".tyd"):
            self.assertIn((uz, "", windows._PROGID), yazilan)
            self.assertIn((r"Applications\turkod_flutter.exe\SupportedTypes", uz, ""), yazilan)
            self.assertIn(("SystemFileAssociations\\" + uz + r"\shell\TurKod.Editor",
                           "", "Editör ile aç"), yazilan)


if __name__ == "__main__":
    unittest.main()
