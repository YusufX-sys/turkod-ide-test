"""Öğrenme kipi: görevlerin çözümleri kendi denetiminden geçer, yanlışlar Türkçe anlatılır."""
import os
import sys
import tempfile
import unittest
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide import ogrenme  # noqa: E402


class Gorevler(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.yama = mock.patch.object(ogrenme.platform_katmani, "veri_klasoru", return_value=self.d)
        self.yama.start()

    def tearDown(self):
        self.yama.stop()

    def test_kimlikler_tek_ve_alanlar_tam(self):
        kimlikler = [g["kimlik"] for g in ogrenme.GOREVLER]
        self.assertEqual(len(kimlikler), len(set(kimlikler)))
        for g in ogrenme.GOREVLER:
            for alan in ("unite", "baslik", "anlatim", "baslangic", "kurallar", "ipuclari", "cozum"):
                self.assertIn(alan, g, g["kimlik"])
            self.assertGreaterEqual(len(g["ipuclari"]), 2, g["kimlik"])
            self.assertIsNotNone(ogrenme._kitap_sayfasi(g["kitap"]), g["kitap"])

    def test_cozumler_gecer_baslangiclar_gecmez(self):
        for g in ogrenme.GOREVLER:
            with self.subTest(g["kimlik"]):
                r = ogrenme.denetle(g["kimlik"], g["cozum"], kaydet=False)
                self.assertTrue(r["basarili"], r)
                r = ogrenme.denetle(g["kimlik"], g["baslangic"], kaydet=False)
                self.assertFalse(r["basarili"], g["kimlik"])

    def test_yanlislar_anlatilir(self):
        r = ogrenme.denetle("merhaba", 'yazdır "merhaba dünya!"\n')
        self.assertIn("Neredeyse", r["ayrinti"][0])
        r = ogrenme.denetle("merhaba", 'yazdır "Merhaba Dünya!\n')
        self.assertIn("1. satır", r["ayrinti"][0])
        r = ogrenme.denetle("carpim", 'yazdır "10 x 7 = 70"\n')
        self.assertIn("`*`", r["ayrinti"][0])
        r = ogrenme.denetle("hurra", 'yazdır "Hip hip hurra!"\n' * 5)
        self.assertTrue(any("En çok 1" in a for a in r["ayrinti"]), r)
        r = ogrenme.denetle("sicaklik", 'sıcaklık = 35\nyazdır "Çok sıcak!"\n')
        self.assertIn("sıcaklık 20 olunca", " ".join(r["ayrinti"]))
        r = ogrenme.denetle("katlar", "sayı = 1\nsayı > 0 iken:\n    sayı = sayı + 1\n")
        self.assertIn("bitmeyen", r["ayrinti"][0])
        r = ogrenme.denetle("ortalama", "notlar = liste(1)\nyazdır notlar.öğe(5)\n")
        self.assertFalse(r["basarili"])
        self.assertIn("öğe yok", r["ayrinti"][0])
        r = ogrenme.denetle("merhaba", 'pencere "A":\n    yazı "Merhaba Dünya!"\n')
        self.assertIn("pencere", r["ileti"])
        r = ogrenme.denetle("pencere", 'puan = 0\npencere "Sayaç":\n    yazı puan\n')
        self.assertIn('`düğme "Artır"`', " ".join(r["ayrinti"]))

    def test_ilerleme_ve_ipucu(self):
        self.assertEqual(ogrenme.liste()["sonraki"], "merhaba")
        g = ogrenme.gorev("merhaba")
        self.assertTrue(os.path.isfile(g["dosya"]))
        self.assertEqual((g["ipuclari"], g["ipucu_kaldi"], g["cozum"]), ([], 2, None))
        ogrenme.ipucu("merhaba")
        g = ogrenme.ipucu("merhaba")
        self.assertEqual((len(g["ipuclari"]), g["cozum"]), (2, None))
        g = ogrenme.ipucu("merhaba")
        self.assertIn("Merhaba Dünya", g["cozum"])
        self.assertTrue(ogrenme.denetle("merhaba", g["cozum"])["basarili"])
        l = ogrenme.liste()
        self.assertEqual((l["tamam"], l["sonraki"]), (1, "carpim"))
        self.assertTrue(ogrenme.gorev("merhaba")["tamam"])
        self.assertEqual(ogrenme.sifirla()["tamam"], 0)


if __name__ == "__main__":
    unittest.main()
