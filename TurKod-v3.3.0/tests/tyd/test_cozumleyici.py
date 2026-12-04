import os
import random
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.tyd.agac import metne_dok  # noqa: E402
from turkod_ide.tyd.cozumleyici import cozumle  # noqa: E402

ORNEK = '''-- puan örneği
puan = 0
hesapla iki_kat = puan * 2

komut selamla(ad: yazı):
    ver "Merhaba " + ad

3 kez tekrarla:
    puan = puan + 1

eğer iki_kat = 6:
    yazdır selamla("Ayşe"), "İki katı: " + iki_kat
değilse eğer puan > 10 ve puan < 20:
    yazdır "orta"
değilse:
    yazdır "Beklenmedik"

aralık(1, 3) içindeki her sayı için:
    yazdır sayı * 10

i = 0
i < 3 iken:
    i = i + 1
    eğer i = 2:
        sonraki
    dur
kullan "hesap.tyd" olarak h
liste(1, 2).ekle(3)
'''


def turler(agac):
    return [d.tur for d in agac.deyimler]


def kodlar(kaynak):
    return [t.kod for t in cozumle(kaynak)[1]]


class Cozumleyici(unittest.TestCase):
    def test_ornek_hatasiz(self):
        agac, t = cozumle(ORNEK)
        self.assertEqual(t, [])
        self.assertEqual(turler(agac), [
            "Atama", "Hesapla", "Islev", "Tekrar", "Eger", "Her", "Atama", "Iken",
            "Kullan", "IfadeDeyim"])
        eger = agac.deyimler[4]
        self.assertEqual(len(eger.kollar), 3)
        self.assertIsNone(eger.kollar[2][0])

    def test_kayipsiz(self):
        for k in (ORNEK, "", "eğer x\n", "x = (1 + \n", "yazdır 'a'\n\tb\n"):
            self.assertEqual(metne_dok(cozumle(k)[0]), k)

    def test_atama_ve_karsilastirma(self):
        agac, _ = cozumle("x = a ve b\neğer x = 1:\n    yazdır 1\n")
        atama = agac.deyimler[0]
        self.assertEqual(atama.tur, "Atama")
        self.assertEqual(atama.deger.op, "ve")
        self.assertEqual(agac.deyimler[1].kollar[0][0].op, "=")

    def test_oncelik(self):
        agac, _ = cozumle("x = 1 + 2 * 3\n")
        d = agac.deyimler[0].deger
        self.assertEqual(d.op, "+")
        self.assertEqual(d.sag.op, "*")

    def test_hata_kodlari(self):
        self.assertIn("TYD0105", kodlar("eğer 1 < x < 5:\n    yazdır 1\n"))
        self.assertIn("TYD0106", kodlar("eğer a ve b veya c:\n    yazdır 1\n"))
        self.assertNotIn("TYD0106", kodlar("eğer (a ve b) veya c:\n    yazdır 1\n"))
        self.assertIn("TYD0107", kodlar("eğer x\n    yazdır 1\n"))
        self.assertIn("TYD0108", kodlar("eğer x:\nyazdır 1\n"))
        self.assertIn("TYD0109", kodlar("x = 1\n    y = 2\n"))
        self.assertIn("TYD0104", kodlar("x = (1 + 2\n"))
        self.assertIn("TYD0007", kodlar("x = 3,5\n"))
        self.assertIn("TYD0202", kodlar("x = eğer\n"))

    def test_bircok_hata_tek_seferde(self):
        k = "eğer x\n    yazdır 1\ny = (\nz = 1\nyazdır z\n"
        agac, t = cozumle(k)
        self.assertGreaterEqual(len(t), 2)
        self.assertEqual(agac.deyimler[-1].tur, "Yazdir")

    def test_bozma(self):
        rnd = random.Random(1907)
        parcalar = ["eğer", "x", "=", ":", "\n", "    ", "(", ")", "\"", "kez", "tekrarla",
                    "içindeki", "her", "için", "işlev", "f", ",", "1", "değilse", "ve",
                    "veya", "--", "\t", "iken", "ver", "yazdır", "hesapla", ".", "[", "'"]
        for _ in range(2000):
            metin = list(ORNEK)
            for _ in range(rnd.randint(1, 6)):
                kip = rnd.random()
                yer = rnd.randrange(len(metin) + 1)
                if kip < 0.4 and metin:
                    del metin[min(yer, len(metin) - 1)]
                else:
                    metin.insert(yer, rnd.choice(parcalar))
            k = "".join(metin)
            agac, _ = cozumle(k)
            self.assertEqual(metne_dok(agac), k)


if __name__ == "__main__":
    unittest.main()
