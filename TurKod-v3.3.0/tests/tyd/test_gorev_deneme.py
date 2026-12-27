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
            ("saniyede bir adım", "oyun", OYUN + "top = oyun.daire(200, 0)\ngeçen = 0\nkomut her_kare(süre):\n"
                                                 "    geçen = geçen + süre\n    eğer geçen >= 1:\n        geçen = 0\n"
                                                 "        top.y = top.y + 20\n"),
            ("alttan yukarı", "oyun", coz("oyun", ("150 * süre", "600 * süre\n    eğer top.y > 400:\n        top.y = 0"))),
            ("zıplayan", "oyun", OYUN + "top = oyun.daire(200, 0)\nhız = 0\nkomut her_kare(süre):\n    hız = hız + 900 * süre\n"
                                        "    top.y = top.y + hız * süre\n    eğer top.y > 380:\n        hız = -hız * 0.8\n        top.y = 380\n"),
            ("kar tanesi", "oyun", coz("oyun", ("150 * süre", "rastgele(-2, 5)"))),
            ("hızlı, başa dönen", "oyun", coz("oyun", ("150 * süre", "2400 * süre\n    eğer top.y > 400:\n        top.y = 0"))),
            ("çok hızlı, başa dönen", "oyun", coz("oyun", ("150 * süre", "6000 * süre\n    eğer top.y > 400:\n        top.y = -20"))),
            ("adım adım, başa dönen", "oyun", OYUN + "top = oyun.daire(200, 0)\ngeçen = 0\nkomut her_kare(süre):\n"
                                              "    geçen = geçen + süre\n    eğer geçen > 0.3:\n        geçen = 0\n"
                                              "        top.y = top.y + 20\n        eğer top.y > 60:\n            top.y = 0\n"),
            ("hızlı inip dipte duran", "oyun", coz("oyun", ("    top.y = top.y + 150 * süre",
                                                            "    eğer top.y < 380:\n        top.y = top.y + 3000 * süre"))),
            ("öbür kenardan giren hızlı sepet", "oyun_tus", coz("oyun_tus", (
                "sepet.x - 400 * süre", "sepet.x - 1500 * süre\n        eğer sepet.x < 0:\n            sepet.x = 600"))),
            ("ağır ağır", "oyun", coz("oyun", ("150 * süre", "25 * süre"))),
            ("geçen zamanla", "oyun", OYUN + "top = oyun.daire(200, 0)\nt = 0\nkomut her_kare(süre):\n    t = t + süre\n    top.y = 150 * t\n"),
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

    def test_isini_bir_sure_yapan_program_ovulmez(self):
        """Şansa bağlı artan, bir süre sonra duran ya da ekranda yazandan başka yerden sayan programlar."""
        artir = "            puan = puan + 1"
        self.yanlis(
            ("pencere", coz("pencere", ("puan + 1", "puan + rastgele(1, 2)")), "olmalıydı"),
            ("pencere", coz("pencere", (artir, "            eğer puan < 3:\n                puan = puan + 1")), "4. kez bastım"),
            ("pencere", coz("pencere", (artir, "            eğer puan < 8:\n                puan = puan + 1")), "9. kez bastım"),
            ("harika", coz("harika", ("puan >= 5", "puan >= 5 ve puan < 8")), "Puan 8 oldu ama"),
            ("harika", coz("harika", ("puan >= 5", "puan >= 5 ve rastgele(1, 20) = 1")), "`Harika!` görünmüyor"),
            ("geri_sayim", coz("geri_sayim", ("            kalan = 10", "            kalan = 5")), "10 yazıyordu"),
            ("oyun", coz("oyun", ("150 * süre", "3")), "`süre` ile çarp"),
            ("oyun", coz("oyun", ("150 * süre", "5 * süre")), "o kadar yavaş"),
            ("bicimli", coz("bicimli", ("{yaş + 1}", "11")), "yaş 20 olunca"),
            ("ortalama", coz("ortalama", ("uzunluk(notlar)", "4")), "olmalıydı"))
        self.dogru(
            ("onda tebrik", "pencere", coz("pencere", ('    yazı "Puan: " + puan', '    eğer puan < 6:\n        yazı "Puan: " + puan\n'
                                                       '    değilse:\n        yazı "Tebrikler!"'))),
            ("ona kadar", "pencere", coz("pencere", (artir, "            eğer puan < 10:\n                puan = puan + 1"))),
            ("onda süper", "harika", coz("harika", ('    eğer puan >= 5:', '    eğer puan >= 10:\n        yazı "Süper!"\n    değilse eğer puan >= 5:'))),
            ("sıfırdan başlar", "geri_sayim", coz("geri_sayim", ("kalan = 10\nçalışıyor", "kalan = 0\nçalışıyor"))),
            ("Başlat yalnızca başlatır", "geri_sayim", coz("geri_sayim", ("            kalan = 10\n", ""))),
            ("seneye ayrı", "bicimli", 'yaş = 10\nhesapla sonra = yaş + 1\nyazdır "Ece {yaş} yaşında, seneye {sonra} olacak."\n'),
            ("teker teker eklenen", "ortalama", "notlar = liste(70, 95)\nnotlar.ekle(82)\nnotlar.ekle(60)\n"
                                                "yazdır toplam(notlar) / uzunluk(notlar)\n"),
            ("döngüyle", "ortalama", "notlar = liste(70, 95, 82, 60)\nt = 0\nn = 0\nnotlar içindeki her x için:\n"
                                     "    t = t + x\n    n = n + 1\nyazdır t / n\n"))

    def test_gorevi_yapmayan_oyunlar(self):
        self.yanlis(
            ("oyun", OYUN + "top = oyun.daire(200, 0)\nkomut her_kare(süre):\n    top.y = top.y - 150 * süre\n"
                            "    eğer top.y < 0:\n        top.y = 400\n", "yukarı gidiyor"),
            ("oyun", OYUN + 'top = oyun.daire(200, 0)\nkomut her_kare(süre):\n    eğer oyun.tuş("aşağı"):\n'
                            "        top.y = top.y + 150 * süre\n", "düşmüyor"),
            ("oyun", coz("oyun", ("top.y = top.y + 150 * süre", "top.y = 150 * süre")), "devam etmiyor"),
            ("oyun", OYUN + "top = oyun.daire(200, 0)\nn = 0\nkomut her_kare(süre):\n    n = n + 1\n    eğer n <= 2:\n"
                            "        top.y = top.y + 5\n", "devam etmiyor"),
            ("oyun", OYUN + "top = oyun.daire(200, 0)\nkomut her_kare(süre):\n    top.y = (top.y + 1) % 4\n", "devam etmiyor"),
            ("oyun", coz("oyun", ("top.y = top.y + 150 * süre", "top.y = rastgele(0, 400)")), "devam etmiyor"),
            ("oyun", coz("oyun", ("top.y = top.y + 150 * süre", "top.y = 200 + rastgele(-3, 3)")), "devam etmiyor"),
            ("oyun_tus", coz("oyun_tus", ("sepet.x = sepet.x -", "sepet.x = 300 -"), ("sepet.x = sepet.x +", "sepet.x = 300 +")),
             "bir kez kıpırdayıp durdu"),
            ("oyun_tus", coz("oyun_tus", ("400 * süre", "400")), "çok hızlı"),
            ("oyun_tus", coz("oyun_tus", ("sepet.x + 400", "sepet.x + 0")), "`sağ` tuşunu basılı tuttum"),
            ("oyun_puan", coz("oyun_puan", ("çarpıştı_mı(sepet)", "çarpıştı_mı(sepet) veya top.y > 300")), "değmeden"),
            ("oyun_puan", coz("oyun_puan", ("puan = puan + 1", "puan = 1")), "2. kez değdi"),
            ("oyun_puan", coz("oyun_puan", ("top.git(rastgele(20, 580), 0)", "top.git(rastgele(20, 580), 360)")), "yukarı dönmedi"),
            ("oyun_uzaklik", coz("oyun_uzaklik", ("< 40", "< 50")), "50 uzaktayken"),
            ("oyun_uzaklik", coz("oyun_uzaklik", ("< 40", "< 43")), "uzaktayken"),
            ("oyun_uzaklik", coz("oyun_uzaklik", ("< 40", "< 33")), "39 kadar"),
            ("oyun_rekor", coz("oyun_rekor", ('kaydet("rekor"', 'kaydet("rekr"')), "adı aynı olmalı"),
            ("oyun_rekor", coz("oyun_rekor", ("        rekor = puan\n", ""), (', rekor)', ', puan)')), "önce `rekor = puan` yaz"))

    def test_harika_yazisi_degerde_tutulabilir(self):
        mesajli = ('puan = 0\nmesaj = ""\nkomut güncelle():\n    eğer puan >= 5:\n        mesaj = "Harika!"\n'
                   '    değilse:\n        mesaj = ""\npencere "Sayaç":\n    yazı "Puan: " + puan\n    yazı mesaj\n'
                   '    düğme "Artır":\n        tıklanınca:\n            puan = puan + 1\n            güncelle()\n'
                   '    düğme "Sıfırla":\n        tıklanınca:\n            puan = 0\n            güncelle()\n')
        self.dogru(("değerde", "harika", mesajli))
        self.yanlis(("harika", mesajli.replace("    yazı mesaj\n", ""), "`Harika!` görünmüyor"),
                    ("harika", mesajli.replace("puan >= 5", "puan >= 4"), "Puan 4 iken"),
                    ("harika", mesajli.replace('"Harika!"', '"Süper!"'), "`Harika!` görünmüyor"))

    def test_sinirin_hemen_yani_da_denenir(self):
        self.yanlis(
            ("karne", coz("karne", (">= 90", ">= 86")), "puan 89 olunca"),
            ("karne", coz("karne", (">= 70", ">= 65")), "puan 69 olunca"),
            ("kulup", coz("kulup", (">= 7", ">= 6")), "yaş 6 olunca"),
            ("sabit", coz("sabit", ("GEÇME_NOTU = 50", "GEÇME_NOTU = 45")), "puan 49 olunca"),
            ("sicaklik", coz("sicaklik", ("> 30", "> 33")), "sıcaklık 31 olunca"),
            ("katlar", coz("katlar", ("<= 1000", "<= 2000")), "sayı 1001 olunca"),
            ("katlar", coz("katlar", ("<= 1000", "< 1000")), "sayı 1000 olunca"),
            ("suz", coz("suz", (">= 50", ">= 48")), "49"),
            ("suz", coz("suz", (">= 50", "> 50")), "50"),
            ("py_if", coz("py_if", (">= 50", ">= 45")), "puan 49 olunca"),
            ("py_tamamla", coz("py_tamamla", (">= 70", ">= 60")), "[69, 69]"))
        self.dogru(
            ("sınır öbür yandan", "sicaklik", coz("sicaklik", ("> 30", ">= 31"))),
            ("tersinden", "kulup", 'yaş = 9\neğer yaş > 6 ve yaş < 13:\n    yazdır "Kulübe hoş geldin!"\ndeğilse:\n    yazdır "Üzgünüm"\n'),
            ("başka adla", "suz", coz("suz", ("notlar", "puanlar"))),
            ("tek satırda", "suz", "komut geçti_mi(n):\n    ver n > 49\nyazdır liste(70, 30, 90, 45).süz(geçti_mi)\n"),
            ("liste bölünmüş", "suz", coz("suz", ("liste(70, 30, 90, 45)", "liste(70, 30,\n    90, 45)"))),
            ("başka adla", "katlar", coz("katlar", ("sayı", "s"))),
            ("adım adım", "katlar", "sayı = 1\nsayı < 1001 iken:\n    sayı = 3 * sayı\nyazdır sayı\n"))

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
