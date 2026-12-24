import os
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.tyd.bicimleyici import BicimHatasi, bicimlendir  # noqa: E402
from turkod_ide.tyd.sozcuk import SATIR, belirtecle  # noqa: E402
from tests.tyd.test_cozumleyici import ORNEK  # noqa: E402

DAGINIK = '''-- not
puan=0
hesapla   iki_kat=puan*2



eger puan=0 :   -- sağ not
  yazdir  selamla( "a" ,1 ),-3
  x = (1 +
          2)
degilse:
        yazdır uzunluk (liste(1,2))
-- son not'''

BEKLENEN = '''-- not
puan = 0
hesapla iki_kat = puan * 2


eğer puan = 0:  -- sağ not
    yazdır selamla("a", 1), -3
    x = (1 +
          2)
değilse:
    yazdır uzunluk(liste(1, 2))
-- son not
'''


def akis(k):
    return [(b.tur, b.deger or b.metin) for b in belirtecle(k)[0] if b.tur != SATIR]


class Bicimleyici(unittest.TestCase):
    def test_kanonik(self):
        self.assertEqual(bicimlendir(DAGINIK), BEKLENEN)

    def test_es_kuvvetli(self):
        for k in (ORNEK, DAGINIK, "", "x = 1", "\n\n"):
            bir = bicimlendir(k)
            self.assertEqual(bicimlendir(bir), bir)

    def test_anlam_korunur(self):
        for k in (ORNEK, DAGINIK):
            self.assertEqual(akis(bicimlendir(k)), akis(k.replace("eger", "eğer")
                                                          .replace("yazdir", "yazdır")
                                                          .replace("degilse", "değilse")))

    def test_blok_sonundaki_not_blokta_kalir(self):
        kod = ('komut f():\n  eğer 1<2:\n    ver 1\n    -- içteki\n  -- ortadaki\n-- dıştaki\n\nyazdır f()\n')
        beklenen = ('komut f():\n    eğer 1 < 2:\n        ver 1\n        -- içteki\n    -- ortadaki\n'
                    '-- dıştaki\n\nyazdır f()\n')
        self.assertEqual(bicimlendir(kod), beklenen)
        self.assertEqual(bicimlendir(beklenen), beklenen)
        for kod in ('eğer 1 < 2:\n    yazdır 1\n    -- not\ndeğilse:\n    yazdır 2\n',
                    'komut f():\n    ver 1\n    -- dosyanın son satırı\n'):
            self.assertEqual(bicimlendir(kod), kod)

    def test_hatali_kod(self):
        with self.assertRaises(BicimHatasi):
            bicimlendir("eğer x\n")


if __name__ == "__main__":
    unittest.main()
