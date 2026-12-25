"""Öğrenme kipi, pencere ve oyun görevleri: başka türlü yazılmış doğru çözüm geri çevrilmez, işi
yapmayan program övülmez, Denetle öğrencinin dosyalarına dokunmaz (tyd/kitaplik/gorev_deneme.py)."""
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide import ogrenme  # noqa: E402

OYUN = 'kullan oyun\noyun.ekran("Oyun", genişlik: 600, yükseklik: 400)\n'
SAYAC = 'pencere "Sayaç":\n'
ARTIR = '    düğme "Artır":\n        tıklanınca:\n            '
SOL, SAG = '    eğer oyun.tuş("sol"):\n        ', '    eğer oyun.tuş("sağ"):\n        '


def coz(kimlik, *degisen):
    """Görevin çözümü; (eski, yeni) çiftleri değiştirilmiş."""
    kod = ogrenme._gorev(kimlik)["cozum"]
    for eski, yeni in degisen:
        assert eski in kod, (kimlik, eski)
        kod = kod.replace(eski, yeni)
    return kod


class GorevDeneme(unittest.TestCase):
    def setUp(self):
        # Denetle'den sonra geçici klasör kalmadığı da görülsün diye TEMP boş bir klasördür.
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, ignore_errors=True)
        y = mock.patch.object(tempfile, "tempdir", self.d)
        y.start()
        self.addCleanup(y.stop)

    def dogru(self, *programlar):
        for ad, kimlik, kod in programlar:
            with self.subTest(f"{kimlik}: {ad}"):
                r = ogrenme.denetle(kimlik, kod, kaydet=False)
                self.assertTrue(r["basarili"], r["ayrinti"])
                self.assertEqual(r["ayrinti"], [])
                self.assertEqual(os.listdir(self.d), [])

    def yanlis(self, *programlar):
        for kimlik, kod, beklenen in programlar:
            with self.subTest(f"{kimlik}: {beklenen}"):
                r = ogrenme.denetle(kimlik, kod, kaydet=False)
                self.assertFalse(r["basarili"], kod)
                self.assertIn(beklenen, " ".join(r["ayrinti"]))
                self.assertEqual(os.listdir(self.d), [])

    def test_dogru_pencereler(self):
        self.dogru(
            ("başka sayı da var", "pencere", coz("pencere") + '    eğer puan > 0:\n        yazı "5 olunca sürpriz var"\n'),
            ("tireli", "pencere", coz("pencere", ('"Puan: " + puan', '"Puan-{puan}"'))),
            ("süslü", "pencere", "p = 0\nkomut artır():\n    p = p + 1\n" + SAYAC + '    yazı "-{p}-"\n' + ARTIR + "artır()\n"),
            ("başta yok", "pencere", "p = 0\n" + SAYAC + '    eğer p = 0:\n        yazı "Henüz basmadın"\n    değilse:\n'
                                     '        yazı "Puan: {p}"\n' + ARTIR + "p = p + 1\n"),
            ("yıldızla", "pencere", "p = 0\n" + SAYAC + '    yazı "Puan"\n    p kez tekrarla:\n        yazı "*"\n'
                                    + ARTIR + "p = p + 1\n"),
            ("türün içinde", "pencere", "tür Oyuncu:\n    puan: sayı = 0\no = Oyuncu()\n" + SAYAC
                                        + '    yazı "{o.puan} / 10"\n' + ARTIR + "o.puan = o.puan + 1\n"),
            ("kaç kaldı", "harika", coz("harika") + '    değilse eğer puan > 0:\n        yazı "Biraz daha: {5 - puan} kaldı"\n'),
            ("en çok 5", "harika", coz("harika", ("            puan = puan + 1",
                                                  "            eğer puan < 5:\n                puan = puan + 1"))),
            ("anlatan yazı", "harika", coz("harika", ('    düğme "Artır"', '    yazı "Harika! 5 olunca çıkar"\n    düğme "Artır"'))),
            ("görünür", "harika", coz("harika", ('    eğer puan >= 5:\n        yazı "Harika!"',
                                                 '    yazı "Harika!" ile görünür puan >= 5'))))

    def test_dogru_geri_sayimlar(self):
        yazi, dur = "yazı kalan ile boyut 48, kalın", "                çalışıyor = yanlış"
        self.dogru(
            ("başlık", "geri_sayim", coz("geri_sayim", ("    " + yazi, '    yazı "10 saniyelik sayaç"\n    yazı kalan'))),
            ("saat gibi", "geri_sayim", coz("geri_sayim", (yazi, 'yazı "0:{kalan}"'))),
            ("eğer içeride", "geri_sayim", 'kalan = 5\nçalışıyor = yanlış\npencere "Geri Sayım":\n    yazı "T-{kalan}"\n'
                                           '    düğme "Başlat":\n        tıklanınca:\n            çalışıyor = doğru\n'
                                           '    her 1 saniyede:\n        eğer çalışıyor ve kalan > 0:\n'
                                           '            kalan = kalan - 1\n'),
            ("yeniden hazır", "geri_sayim", coz("geri_sayim", (dur, dur + "\n                kalan = 10"))),
            ("yarım yarım", "geri_sayim", coz("geri_sayim", ("her 1 saniyede", "her 0.5 saniyede"), ("kalan - 1", "kalan - 0.5"))),
            ("dakikalı", "geri_sayim", coz("geri_sayim", ("kalan = 10", "kalan = 75"), (
                yazi, 'eğer kalan % 60 < 10:\n        yazı "{(kalan - kalan % 60) / 60}:0{kalan % 60}"\n    değilse:\n'
                      '        yazı "{(kalan - kalan % 60) / 60}:{kalan % 60}"'))))

    def test_dogru_oyunlar(self):
        self.dogru(
            ("sonradan metin", "oyun_ekran", 'kullan oyun olarak o\no.ekran("Benim Oyunum", arka: "lacivert")\n'
                                             'm = o.yazı("", 10, 10)\nm.metin = "Merhaba!"\n'),
            ("güneş", "oyun", coz("oyun", ("top = ", "güneş = oyun.daire(350, 50, yarıçap: 30)\ntop = "))),
            ("havaya atılan", "oyun", OYUN + "hız = -300\ntop = oyun.daire(200, 300)\nkomut her_kare(süre):\n"
                                             "    hız = hız + 600 * süre\n    top.y = top.y + hız * süre\n"),
            ("boşlukla başlar", "oyun", OYUN + "top = oyun.daire(200, 0)\nbaşladı = yanlış\nkomut her_kare(süre):\n"
                                               '    eğer oyun.tuş("boşluk"):\n        başladı = doğru\n'
                                               "    eğer başladı:\n        top.y = top.y + 150 * süre\n"),
            ("gök", "oyun_tus", coz("oyun_tus", ("sepet = ", "gök = oyun.kare(300, 200, genişlik: 600, yükseklik: 400)\nsepet = "))),
            ("yeri ayrı", "oyun_tus", OYUN + "yer = 300\nkova = oyun.kare(300, 370)\nkomut her_kare(süre):\n" + SOL
                                      + "yer = yer - 400 * süre\n" + SAG + "yer = yer + 400 * süre\n    kova.x = yer\n"),
            ("kayarak", "oyun_tus", OYUN + "sepet = oyun.kare(300, 370)\nhız = 0\nkomut her_kare(süre):\n" + SOL + "hız = hız - 60\n"
                                    + SAG + "hız = hız + 60\n    hız = hız * 0.9\n    sepet.x = sepet.x + hız * süre\n"),
            ("can da var", "oyun_puan", coz("oyun_puan", ("puan = 0\n", "puan = 0\ncan = 3\n")) +
             '    eğer top.y > 400:\n        can = can - 1\n        top.git(rastgele(20, 580), 0)\n'
             '        tablo.metin = "Puan: {puan} Can: {can}"\n'),
            ("yeni top", "oyun_puan", coz("oyun_puan", ("top.git(rastgele(20, 580), 0)",
                                                        "top.sil()\n        top = oyun.daire(rastgele(20, 580), 0)"))),
            ("yazı başta", "oyun_puan", OYUN + "sepet = oyun.kare(300, 370, genişlik: 100, yükseklik: 20)\n"
                                               'top = oyun.daire(300, 0)\npuan = 0\ntablo = oyun.yazı("Hazır mısın?", 16, 12)\n'
                                               'komut her_kare(süre):\n    tablo.metin = "Puan: {puan}"\n'
                                               "    top.y = top.y + 200 * süre\n    eğer sepet.çarpıştı_mı(top):\n"
                                               "        puan = puan + 1\n        top.git(rastgele(20, 580), -20)\n"),
            ("ay", "oyun_uzaklik", coz("oyun_uzaklik", ("kedi = ", "ay = oyun.daire(550, 50, yarıçap: 30)\nkedi = "))),
            ("sözlükte", "oyun_rekor", coz("oyun_rekor", ('kaydet("rekor", rekor)', 'kaydet("rekor", sözlük("puan": rekor))'),
                                           ('rekor = dosya.yükle("rekor")', 'k = dosya.yükle("rekor")\n    rekor = k.al("puan")'))),
            ("başka dosya", "oyun_rekor", coz("oyun_rekor", ('"rekor"', '"en iyi"'))),
            ("ara değer", "test", coz("test", ("    doğrula iki_katı(3) = 6", "    s = iki_katı(3)\n    doğrula s = 6"))))

    def test_gorevi_yapmayan_pencereler(self):
        self.yanlis(
            ("pencere", coz("pencere", ("puan = puan + 1", "puan = 1")), "2. kez bastım"),
            ("pencere", coz("pencere", ("puan + 1", "puan + 2"), ("    düğme", '    yazı "1 2 3 4 5"\n    düğme')), "0 iken 2 oldu"),
            ("pencere", coz("pencere", ('"Puan: " + puan', '"Puan: 0"')), "değişmedi"),
            ("harika", coz("harika", ("puan >= 5", "puan = 5")), "Puan 6 oldu ama"),
            ("harika", coz("harika", ("            puan = 0", "            puan = puan - 1")), "puan 0 olmadı"),
            ("geri_sayim", coz("geri_sayim", ("her 1 saniyede", "her 5 saniyede")), "bir saniye geçti ama sayı değişmedi"),
            ("geri_sayim", coz("geri_sayim", ("her 1 saniyede", "her 0.5 saniyede")), "9 görünmeliydi; 8 göründü"),
            ("geri_sayim", coz("geri_sayim", ("eğer kalan = 0", "eğer kalan = 1")), "sayı 1 iken durdu"),
            ("geri_sayim", coz("geri_sayim", ("                çalışıyor = yanlış", "                kalan = 10")), "yeniden saymaya"),
            ("test", coz("test", ("iki_katı(3) = 6", "1 = 1")), "`iki_katı` komutunu denemiyor"),
            ("test", coz("test", ("    doğrula iki_katı(3)", "    yazdır iki_katı(3)\n    doğrula 6")), "denemiyor"))

    def test_gorevi_yapmayan_oyunlar(self):
        self.yanlis(
            ("oyun", OYUN + "top = oyun.daire(200, 0)\nkomut her_kare(süre):\n    top.y = top.y - 150 * süre\n"
                            "    eğer top.y < 0:\n        top.y = 400\n", "yukarı gidiyor"),
            ("oyun", OYUN + 'top = oyun.daire(200, 0)\nkomut her_kare(süre):\n    eğer oyun.tuş("aşağı"):\n'
                            "        top.y = top.y + 150 * süre\n", "düşmüyor"),
            ("oyun_tus", coz("oyun_tus", ("400 * süre", "400")), "çok hızlı"),
            ("oyun_tus", coz("oyun_tus", ("sepet.x + 400", "sepet.x + 0")), "`sağ` tuşunu basılı tuttum"),
            ("oyun_puan", coz("oyun_puan", ("çarpıştı_mı(sepet)", "çarpıştı_mı(sepet) veya top.y > 300")), "değmeden"),
            ("oyun_puan", coz("oyun_puan", ("puan = puan + 1", "puan = 1")), "2. kez değdi"),
            ("oyun_puan", coz("oyun_puan", ("top.git(rastgele(20, 580), 0)", "top.git(rastgele(20, 580), 360)")), "yukarı dönmedi"),
            ("oyun_uzaklik", coz("oyun_uzaklik", ("< 40", "< 50")), "50 uzaktayken"),
            ("oyun_rekor", coz("oyun_rekor", ('kaydet("rekor"', 'kaydet("rekr"')), "adı aynı olmalı"),
            ("oyun_rekor", coz("oyun_rekor", ("        rekor = puan\n", ""), (', rekor)', ', puan)')), "önce `rekor = puan` yaz"))

    def test_uzun_sayimda_ileti_celismez(self):
        r = ogrenme.denetle("geri_sayim", coz("geri_sayim", ("kalan = 10", "kalan = 100000")), kaydet=False)
        self.assertTrue(r["basarili"], r)

    def test_gerekmeyen_kullan_varken_program_calistirilmaz(self):
        """Denetle, öğrencinin gerçek dosyalarına ya da internete dokunmaz."""
        iz = os.path.join(self.d, "iz.txt").replace("\\", "/")
        yaz = f'kullan python "pathlib" olarak pl\npl.Path("{iz}").write_text("yazıldı")\n'
        r = ogrenme.denetle("pencere", yaz + coz("pencere"), kaydet=False)
        self.assertFalse(os.path.exists(iz))
        self.assertTrue(r["basarili"], r)
        self.assertIn("burada çalıştırmadım", r["ayrinti"][0])
        gercek_run = ogrenme.subprocess.run
        with mock.patch.object(ogrenme.subprocess, "run", side_effect=AssertionError("çalıştırıldı")) as run:
            for satir in ('kullan internet\n', 'kullan veritabanı\n', 'kullan yapay_zekâ\n', 'kullan "benim.tyd"\n'):
                r = ogrenme.denetle("pencere", satir + coz("pencere"), kaydet=False)
                self.assertTrue(r["basarili"], r)
                self.assertIn(satir.strip(), r["ayrinti"][0])
            run.assert_not_called()
            # Hesap ve taklit kitaplıklar denenir.
            run.side_effect = gercek_run
            for satir in ("kullan matematik\n", "kullan tarih\n", "kullan dosya\n"):
                self.dogru((satir, "pencere", satir + coz("pencere")))
            self.assertEqual(run.call_count, 3)

    def test_dosya_kitapligi_gercek_dosyaya_yazmaz(self):
        yol = os.path.join(self.d, "puan").replace("\\", "/")
        for is_ in (f'dosya.kaydet("{yol}", puan)', f'dosya.yaz("{yol}", "x")'):
            r = ogrenme.denetle("pencere", "kullan dosya\n" + coz("pencere") + f"            {is_}\n", kaydet=False)
            self.assertTrue(r["basarili"], r)
            self.assertEqual(os.listdir(self.d), [])


if __name__ == "__main__":
    unittest.main()
