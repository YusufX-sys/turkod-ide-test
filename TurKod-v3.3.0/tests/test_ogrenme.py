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

    def test_yeni_gorevler_ve_oyunlar_birimi(self):
        kimlikler = [g["kimlik"] for g in ogrenme.GOREVLER]
        for k in ("sabit", "koy", "matematik", "kaydet", "geri_sayim", "oyun_rekor"):
            self.assertIn(k, kimlikler)
        oyunlar = [g for g in ogrenme.GOREVLER if g["unite"] == "Oyunlar"]
        self.assertTrue(4 <= len(oyunlar) <= 6, len(oyunlar))
        # Birimler bölünmeden art arda gelir; Python'a geçiş en sondadır.
        uniteler = [g["unite"] for g in ogrenme.GOREVLER]
        sira = [u for i, u in enumerate(uniteler) if i == 0 or uniteler[i - 1] != u]
        self.assertEqual(len(sira), len(set(sira)), sira)
        self.assertEqual(sira[-2:], ["Oyunlar", "Python'a geçiş"])
        # Oyun görevleri çalıştırılmadan (Godot olmadan) yalnızca yapılarıyla denetlenir.
        with mock.patch.object(ogrenme, "_calistir", side_effect=AssertionError("çalıştırıldı")):
            for g in oyunlar + [ogrenme._gorev("geri_sayim")]:
                with self.subTest(g["kimlik"]):
                    self.assertIs(g["kurallar"].get("calistirma"), False)
                    self.assertTrue(ogrenme.denetle(g["kimlik"], g["cozum"], kaydet=False)["basarili"])

    def test_yeni_kurallar_anlatilir(self):
        r = ogrenme.denetle("sabit", "GEÇME_NOTU = 50\npuan = 65\neğer puan >= GEÇME_NOTU:\n"
                                     "    yazdır \"Geçti\"\ndeğilse:\n    yazdır \"Kaldı\"\n")
        self.assertIn("`sabit`", " ".join(r["ayrinti"]))
        g = ogrenme._gorev("geri_sayim")
        r = ogrenme.denetle("geri_sayim", g["baslangic"] + "    her 1 saniyede:\n"
                                                           "        kalan = kalan - 1\n")
        self.assertIn("`eğer`", " ".join(r["ayrinti"]))
        r = ogrenme.denetle("oyun_ekran", 'kullan oyun\noyun.ekran("Oyunum")\noyun.yazı("Merhaba!", 1, 1)\n')
        self.assertIn('"Benim Oyunum"', " ".join(r["ayrinti"]))
        # matematik görevinde yalnızca kullan matematik olur
        r = ogrenme.denetle("matematik", "kullan dosya\nyazdır 5\nyazdır 10\n")
        self.assertIn("kullan matematik", " ".join(r["ayrinti"]))
        # dosya görevinde klasör dışına çıkılmaz, dosya silinmez
        r = ogrenme.denetle("kaydet", 'kullan dosya\ndosya.kaydet("../x", 1)\nyazdır 75\n')
        self.assertFalse(r["basarili"])
        self.assertIn("klasörsüz", r["ayrinti"][0])
        r = ogrenme.denetle("kaydet", 'kullan dosya\ndosya.sil("puanlar")\n')
        self.assertIn("dosya.sil", r["ayrinti"][0])
        r = ogrenme.denetle("oyun_puan", ogrenme._gorev("oyun_puan")["baslangic"])
        self.assertIn("`.metin`", " ".join(r["ayrinti"]))

    def test_python_gorevleri(self):
        py = [g for g in ogrenme.GOREVLER if g.get("dil") == "python"]
        self.assertGreaterEqual(len(py), 6)
        for g in py:
            self.assertEqual(g["unite"], "Python'a geçiş")
            # Başlangıç kodunun üstünde TYD karşılığı not olarak durur.
            self.assertTrue(g["baslangic"].startswith("# TYD'de:"), g["kimlik"])
        d = ogrenme.gorev("py_if")
        self.assertTrue(d["dosya"].endswith(".py"), d["dosya"])
        self.assertEqual(d["dil"], "python")
        with open(d["dosya"], encoding="utf-8") as f:
            self.assertIn("# TYD'de:", f.read())
        self.assertTrue(ogrenme.gorev("merhaba")["dosya"].endswith(".tyd"))

    def test_python_yanlislari_anlatilir(self):
        r = ogrenme.denetle("py_if", "puan = 70\nif puan >= 50\n    print(\"Geçtin!\")\n")
        self.assertIn("2. satır", r["ayrinti"][0])
        r = ogrenme.denetle("py_if", 'puan = 70\nprint("Geçtin!")\n')
        self.assertIn("`if`", " ".join(r["ayrinti"]))
        self.assertIn("puan 30 olunca", " ".join(r["ayrinti"]))
        r = ogrenme.denetle("py_merhaba", 'print("Merhaba Python!")\n' * 5)
        self.assertTrue(any("En çok 1 `print`" in a for a in r["ayrinti"]), r)
        r = ogrenme.denetle("py_print", 'import os\nprint("Ece 9 yaşında")\n')
        self.assertIn("import", r["ileti"])
        r = ogrenme.denetle("py_def", "print(kare(4))\n")
        self.assertIn("kare", r["ayrinti"][0])
        r = ogrenme.denetle("py_print", 'ad = "Ece"\nyas = 9\nprint("Ece 9 yaşında")\n')
        self.assertIn("`ad`", " ".join(r["ayrinti"]))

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
