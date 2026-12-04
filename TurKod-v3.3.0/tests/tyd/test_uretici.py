import contextlib
import importlib
import io
import os
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.tyd import calisma  # noqa: E402,F401  (yardımcıları kaydeder)
from turkod_ide.tyd.cozumleyici import cozumle  # noqa: E402
from turkod_ide.tyd.denetci import denetle  # noqa: E402
from turkod_ide.tyd.uretici import pythona  # noqa: E402

BITTI_ORNEGI = '''-- puan örneği
puan = 0
hesapla iki_kat = puan * 2

komut selamla(ad: yazı):
    ver "Merhaba " + ad

3 kez tekrarla:
    puan = puan + 1

eğer iki_kat = 6:
    yazdır selamla("Ayşe"), "İki katı: " + iki_kat
değilse:
    yazdır "Beklenmedik"

aralık(1, 3) içindeki her sayı için:
    yazdır sayı * 10
'''


def uret(kaynak):
    agac, t = cozumle(kaynak)
    bilgi, t2 = denetle(agac)
    hatalar = [x for x in t + t2 if x.onem == "hata"]
    assert not hatalar, [str(h) for h in hatalar]
    return pythona(agac, bilgi)


def calistir(kaynak):
    py = uret(kaynak)
    cikti = io.StringIO()
    with contextlib.redirect_stdout(cikti):
        exec(compile(py, "deneme.tyd", "exec"), {"__name__": "__tyd__"})
    return cikti.getvalue()


class Uretici(unittest.TestCase):
    def test_bitti_ornegi(self):
        self.assertEqual(calistir(BITTI_ORNEGI),
                         "Merhaba Ayşe İki katı: 6\n10\n20\n30\n")

    def test_satir_korunur(self):
        py = uret(BITTI_ORNEGI)
        self.assertEqual(py.count("\n"), BITTI_ORNEGI.count("\n"))
        satirlar = py.split("\n")
        self.assertTrue(satirlar[8].strip().startswith("puan = "))   # 9. satır
        self.assertTrue(satirlar[11].strip().startswith("_tyd_yazdir("))

    def test_sayi_bicimi(self):
        self.assertEqual(calistir("yazdır 7 / 2, 4 / 2, 0.1 + 0.2, 10 % 3\n"), "3.5 2 0.3 1\n")

    def test_mantik_ve_liste(self):
        k = 'l = liste(3, 1, 2)\nl.sırala()\nl.ekle(9)\nyazdır l, l.öğe(1), doğru, yok\n'
        self.assertEqual(calistir(k), "liste(1, 2, 3, 9) 1 doğru yok\n")

    def test_iken_dur_sonraki(self):
        k = "i = 0\ni < 10 iken:\n    i = i + 1\n    eğer i = 2:\n        sonraki\n" \
            "    eğer i > 4:\n        dur\n    yazdır i\n"
        self.assertEqual(calistir(k), "1\n3\n4\n")

    def test_islev_program_degeri(self):
        k = "puan = 0\nkomut artır(n = 1):\n    puan = puan + n\n    gecici = 1\n" \
            "artır()\nartır(5)\nyazdır puan\n"
        self.assertEqual(calistir(k), "6\n")

    def test_turkce_harfler(self):
        self.assertEqual(calistir('yazdır "ılık".büyük(), "İZMİR".küçük()\n'), "ILIK izmir\n")

    def test_anahtar_kelime_adi(self):
        self.assertEqual(calistir("class = 3\nyazdır class\n"), "3\n")

    def test_calisma_hatalari_turkce(self):
        with self.assertRaisesRegex(ZeroDivisionError, "Sıfıra bölünemez"):
            calistir("x = 0\nyazdır 1 / x\n")
        with self.assertRaisesRegex(IndexError, "Listede 5. öğe yok, listede 2 öğe var"):
            calistir("yazdır liste(1, 2).öğe(5)\n")


if __name__ == "__main__":
    unittest.main()
