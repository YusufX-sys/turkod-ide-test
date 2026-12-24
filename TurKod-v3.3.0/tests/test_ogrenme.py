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

    # Her görev iki kez çalıştırılır; uzun sürdüğü için üçe bölünür (ayrı ayrı çalıştırılabilsin).
    def test_cozumler_gecer_baslangiclar_gecmez_1(self):
        self._cozumler_gecer(0)

    def test_cozumler_gecer_baslangiclar_gecmez_2(self):
        self._cozumler_gecer(1)

    def test_cozumler_gecer_baslangiclar_gecmez_3(self):
        self._cozumler_gecer(2)

    def _cozumler_gecer(self, parca):
        for g in ogrenme.GOREVLER[parca::3]:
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
        # Oyun görevleri Godot olmadan denenir: motor yerine küçük bir taklit çalışır (_dene).
        with mock.patch.object(ogrenme, "_calistir", side_effect=AssertionError("çalıştırıldı")):
            for g in oyunlar + [ogrenme._gorev("geri_sayim")]:
                with self.subTest(g["kimlik"]):
                    self.assertIs(g["kurallar"].get("calistirma"), False)
                    self.assertTrue(ogrenme.denetle(g["kimlik"], g["cozum"], kaydet=False)["basarili"])

    def test_pencere_ve_oyunda_davranis_denenir(self):
        """Yapısı doğru, davranışı yanlış program "görev tamam" almaz; ne olduğu söylenir."""
        for kimlik, eski, yeni, beklenen in (
                ("pencere", "puan + 1", "puan - 1", "0 iken -1 oldu; 1 olmalıydı"),
                ("pencere", "            puan = puan + 1", "            puan = puan", "değişmedi"),
                ("pencere", 'yazı "Puan: " + puan', 'yazı "Selam"', "puan görünmüyor"),
                ("harika", "puan >= 5", "puan > 5", "Puan 5 oldu ama `Harika!` görünmüyor"),
                ("harika", "puan >= 5", "puan >= 3", "Puan 3 iken `Harika!` görünüyor"),
                ("harika", "            puan = 0", "            puan = 1", "Sıfırla"),
                ("geri_sayim", "kalan = kalan - 1", "kalan = kalan - 2", "9 görünmeliydi; 8 göründü"),
                ("geri_sayim", "eğer kalan = 0", "eğer kalan = -3", "eksiye düştü"),
                ("geri_sayim", "çalışıyor = yanlış\npencere", "çalışıyor = doğru\npencere", "Başlat"),
                ("oyun_ekran", "20, 20", "500, 480", "sol üst köşede değil"),
                ("oyun", "top.y + 150", "top.y - 150", "yukarı gidiyor"),
                ("oyun", "top.y = top.y + 150 * süre", "top.x = top.x + 1", "düşmüyor"),
                ("oyun_tus", "400 * süre", "0 * süre", "kıpırdamadı"),
                ("oyun_tus", "sepet.x - 400", "sepet.x + 400", "ters yöne"),
                ("oyun_puan", "puan = puan + 1", "puan = puan + 2", "1. kez değdi"),
                ("oyun_puan", "top.git(rastgele(20, 580), 0)", "top.git(100, 0)", "aynı yere"),
                ("oyun_puan", "eğer top.çarpıştı_mı(sepet)", "eğer değil top.çarpıştı_mı(sepet)", "değmeden"),
                ("oyun_uzaklik", "< 40", "< 400", "80 uzaktayken"),
                ("oyun_uzaklik", "< 40", "> 40", "olmadı"),
                ("oyun_uzaklik", "fare.git(500, 100)", "kedi.git(500, 100)", "kaçmalı"),
                ("oyun_rekor", "puan > rekor", "puan < rekor", "rekor"),
                ("oyun_rekor", "rekor = dosya.yükle", "puan = dosya.yükle", "7 olmadı"),
                ("test", "iki_katı(3) = 6", "iki_katı(3) = 7", "Beklenen: 7")):
            with self.subTest(f"{kimlik}: {yeni}"):
                kod = ogrenme._gorev(kimlik)["cozum"]
                self.assertIn(eski, kod)
                r = ogrenme.denetle(kimlik, kod.replace(eski, yeni), kaydet=False)
                self.assertFalse(r["basarili"], r)
                self.assertIn(beklenen, " ".join(r["ayrinti"]))

    def test_baska_yazilmis_dogru_cozumler_gecer(self):
        for kimlik, kod in (
                ("pencere", 'p = 3\npencere "Sayaç":\n    düğme "Artır":\n        tıklanınca:\n'
                            '            p = p + 1\n    yazı "Sen {p} kez bastın"\n'),
                ("geri_sayim", 'kalan = 3\nsayıyor = yanlış\npencere "Geri Sayım":\n'
                               '    eğer kalan > 0:\n        yazı "Kalan: {kalan}"\n    değilse:\n'
                               '        yazı "Bitti!"\n    düğme "Başlat":\n        tıklanınca:\n'
                               '            kalan = 3\n            sayıyor = doğru\n'
                               '    eğer sayıyor ve kalan > 0:\n        her 1 saniyede:\n'
                               '            kalan = kalan - 1\n'),
                ("oyun_tus", 'kullan oyun\noyun.ekran("S", genişlik: 600, yükseklik: 400)\n'
                             'sepet = oyun.kare(300, 370)\nkomut yürüt(süre):\n'
                             '    eğer oyun.tuş("sol") ve sepet.x > 0:\n        sepet.hareket_et(-400 * süre, 0)\n'
                             '    değilse eğer oyun.tuş("sağ"):\n        sepet.hareket_et(400 * süre, 0)\n'
                             'komut her_kare(süre):\n    yürüt(süre)\n'),
                ("oyun", 'kullan oyun\noyun.ekran("D", genişlik: 400, yükseklik: 400)\nhız = 0\n'
                         'top = oyun.daire(200, 0)\nkomut her_kare(süre):\n    hız = hız + 500 * süre\n'
                         '    top.y = top.y + hız * süre\n    eğer top.y > 400:\n        top.git(200, 0)\n')):
            with self.subTest(kimlik):
                r = ogrenme.denetle(kimlik, kod, kaydet=False)
                self.assertTrue(r["basarili"], r)
                self.assertEqual(r["ayrinti"], [])

    def test_soru_soran_gorev_baska_cevaplarla_denenir(self):
        for kod, beklenen in (
                ('ad = girdi("Adın ne? ")\nyaş = girdi("Yaş? ")\nyazdır "{ad} seneye {yaş + 1} yaşında olacak"\n',
                 "91 yaşında"),
                ('ad = girdi("Adın ne? ")\ny = girdi("Yaş? ")\nyazdır "Ece seneye 10 yaşında olacak"\n', '"Can"'),
                ('ad = girdi("Adın ne? ")\nyazdır "Merhaba {ad}"\n', "Merhaba Ece")):
            r = ogrenme.denetle("soru", kod, kaydet=False)
            self.assertFalse(r["basarili"], kod)
            self.assertIn(beklenen, " ".join(r["ayrinti"]))
        r = ogrenme.denetle("soru", 'a = girdi("Ad: ")\nyazdır "Merhaba " + a\nb = sayıya(girdi("Yaş: ")) + 1\n'
                                    'yazdır a, "seneye", b, "yaşında olacak"\n', kaydet=False)
        self.assertTrue(r["basarili"], r)

    @unittest.skipUnless(os.path.isfile(os.path.join(KOK, "turkod_backend.spec")), "paketleme dosyası yok")
    def test_kitaplik_dosyalari_pakete_girer(self):
        """Alt süreçte çalışan düz dosyalar EXE'ye tek tek eklenir; unutulursa kurulu programda bulunamaz."""
        with open(os.path.join(KOK, "turkod_backend.spec"), encoding="utf-8") as f:
            spec = f.read()
        kitaplik = os.path.join(KOK, "turkod_ide", "tyd", "kitaplik")
        for ad in os.listdir(kitaplik):
            if os.path.isfile(os.path.join(kitaplik, ad)):
                self.assertIn(f'"{ad}"', spec)

    def test_denenemeyen_oyun_yanlis_sayilmaz(self):
        g = ogrenme._gorev("oyun")
        r = ogrenme.denetle("oyun", g["cozum"].replace('renk: "sarı"', 'renk: "sarı", fizik: "dinamik"'),
                            kaydet=False)
        self.assertTrue(r["basarili"], r)
        self.assertIn("Önizlemede dene", r["ayrinti"][0])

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
