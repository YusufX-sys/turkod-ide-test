import os
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.tyd.cozumleyici import cozumle  # noqa: E402
from turkod_ide.tyd.denetci import denetle  # noqa: E402
from tests.tyd.test_cozumleyici import ORNEK  # noqa: E402


def denet(kaynak):
    agac, t = cozumle(kaynak)
    bilgi, t2 = denetle(agac)
    return bilgi, t + t2


def kodlar(kaynak):
    return [t.kod for t in denet(kaynak)[1] if t.onem != "bilgi"]


class Denetci(unittest.TestCase):
    def test_ornek_temiz(self):
        k = ORNEK.replace('kullan "hesap.tyd" olarak h\n', "")
        self.assertEqual(kodlar(k), [])

    def test_bilinmeyen_ad_onerisi(self):
        _, t = denet("sonuç = 1\nyazdır sonuc\n")
        self.assertEqual(t[0].kod, "TYD0201")
        self.assertIn("\"sonuç\" mu demek istediniz? (1. satırda tanımladınız)", t[0].metin())
        self.assertEqual(t[0].oneriler[0][1], "sonuç")
        self.assertEqual((t[0].satir, t[0].sutun), (2, 8))

    def test_tanimdan_once_kullanim(self):
        self.assertIn("TYD0201", kodlar("yazdır x\nx = 1\n"))

    def test_islev_program_degerini_degistirir(self):
        b, t = denet("puan = 0\nkomut artır():\n    puan = puan + 1\n    yerel = 2\n")
        self.assertEqual([x.kod for x in t], [])
        f = b.islevler["artır"]
        self.assertEqual(b.islev_globalleri[id(f)], ["puan"])

    def test_gelecek_sozcuk(self):
        self.assertIn("TYD0204", kodlar("canlandır = 1\n"))
        self.assertEqual(kodlar("pencere = 1\n"), ["TYD0202"])

    def test_tur_hatalari(self):
        self.assertIn("TYD0301", kodlar('x = "a" - 1\n'))
        self.assertIn("TYD0302", kodlar("eğer 5:\n    yazdır 1\n"))
        self.assertIn("TYD0303", kodlar("komut f(a, b):\n    ver a\nyazdır f(1)\n"))
        self.assertIn("TYD0303", kodlar("yazdır uzunluk()\n"))
        self.assertIn("TYD0306", kodlar("l = liste()\nl.uçur()\n"))
        self.assertIn("TYD0307", kodlar('"a" kez tekrarla:\n    yazdır 1\n'))
        self.assertEqual(kodlar('x = "Puan: " + 3\n'), [])

    def test_hesapla(self):
        self.assertIn("TYD0401", kodlar("a = 1\nhesapla b = a * 2\nb = 3\n"))
        self.assertIn("TYD0402", kodlar('hesapla b = girdi("?")\n'))
        self.assertIn("TYD0403", kodlar("hesapla a = b + 1\nhesapla b = a + 1\n"))
        self.assertIn("TYD0404", kodlar("eğer doğru:\n    hesapla a = 1\n"))

    def test_dur_dongu_disi(self):
        self.assertIn("TYD0208", kodlar("dur\n"))
        self.assertIn("TYD0203", kodlar("ver 1\n"))

    def test_ascii_bilgi(self):
        _, t = denet("eger dogru:\n    yazdir 1\n")
        self.assertEqual([x.kod for x in t], ["TYD0901"])
        self.assertEqual(t[0].onem, "bilgi")


if __name__ == "__main__":
    unittest.main()
