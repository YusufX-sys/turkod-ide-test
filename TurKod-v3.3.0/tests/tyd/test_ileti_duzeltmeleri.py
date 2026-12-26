"""Anlaşılmayan satırın iletisi: konuşur gibi yazılmış satırın doğrusu, unutulan parçanın adı, çalışan öneri."""
import os
import re
import subprocess
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide import calistirici, platform_katmani, tyd_duzeltici  # noqa: E402
from turkod_ide.diller import dil_bul  # noqa: E402
from turkod_ide.diller.tyd_dili import dogrula  # noqa: E402
from turkod_ide.ide_core import IDECore  # noqa: E402
from turkod_ide.tyd import disa_aktar, kopru_cikar, onarim  # noqa: E402
from turkod_ide.tyd.denetci import YONTEMLER  # noqa: E402

MEYVELER = 'meyveler = liste("elma", "armut")\n{}\n    yazdır meyve\n'
SAYI = "sayı = 1\n{}\n    sayı = sayı + 1\n"
YAŞ = 'yaş = 9\n{}\n    yazdır "a"\n'
SAYARAK = "{}\n    yazdır i\n"


def hatalar(kod):
    return [t for t in dogrula(kod).teshisler if t["onem"] == "hata"]


def uygula(kod, teshis):
    satirlar = kod.split("\n")
    s, bas, s2, bit = teshis["oneriler"][0]["aralik"]
    assert s == s2
    satirlar[s - 1] = satirlar[s - 1][:bas - 1] + teshis["oneriler"][0]["metin"] + satirlar[s - 1][bit - 1:]
    return "\n".join(satirlar)


class KonusurGibi(unittest.TestCase):
    """Öneri satırın tamamını, kullanıcının kendi adlarıyla gösterir ve program hatasız olur."""

    def duzelir(self, kod, yazilan, dogru):
        with self.subTest(yazilan):
            h = hatalar(kod)
            self.assertEqual(len(h), 1, h)
            self.assertIn(dogru.strip(), h[0]["mesaj"])
            yeni = uygula(kod, h[0])
            self.assertEqual(yeni, kod.replace(yazilan, dogru))
            self.assertEqual(hatalar(yeni), [])

    def test_her(self):
        for yazilan in ("her meyve için:", "her meyve için meyveler içindeki:", "meyveler içindeki meyve için:",
                        "meyveler içinde her meyve için:", "meyveler içindeki her meyve:", "her meyve meyveler içindeki için:",
                        "için her meyve meyveler içinde:", "meyveler içindeki her bir meyve için:", "her meyve içinde meyveler:",
                        "için meyve içinde meyveler:", "meyveler için:", "meyveler her meyve için:", "bütün meyveler için:",
                        "meyvelerdeki her meyve için:", "meyveler deki her meyve:", "meyveler'in içindeki her meyve için:",
                        "meyveler içindeki meyve:", "meyvelerin hepsi için:"):
            self.duzelir(MEYVELER.format(yazilan), yazilan, "meyveler içindeki her meyve için:")

    def test_ek_almis_liste_adi(self):
        kod = MEYVELER.format("meyvelerin içindeki her meyve için:")
        self.assertEqual(uygula(kod, hatalar(kod)[0]), MEYVELER.format("meyveler içindeki her meyve için:"))

    def test_tekrarla(self):
        for yazilan in ("5 kere tekrarla:", "tekrarla 5 kez:", "kez 5 tekrarla:", "5 kez tekrar et:", "5 defa yap:",
                        "5 tekrar:", "beş kez tekrarla:"):
            self.duzelir(YAŞ.format(yazilan), yazilan, "5 kez tekrarla:")
        for yazilan in ("n defa tekrarla:", "n kadar tekrarla:"):
            self.duzelir("n = 3\n" + YAŞ.format(yazilan), yazilan, "n kez tekrarla:")
        self.assertEqual(hatalar(YAŞ.format("tekrar tekrar:"))[0]["oneriler"], [])

    def test_iken(self):
        for yazilan in ("iken sayı < 5:", "sayı < 5 olduğu sürece:", "sayı < 5 ise tekrarla:", "sayı < 5 iken tekrarla:",
                        "sürece sayı < 5:", "sayı 5 ten küçük iken:", "sayı 5'ten küçükken:", "döngü sayı < 5:",
                        "sayı < 5 kez tekrarla:", "sayı < 5 döngü:"):
            self.duzelir(SAYI.format(yazilan), yazilan, "sayı < 5 iken:")
        for yazilan, dogru in (("sayı 10 olana kadar:", "sayı <> 10 iken:"),
                               ("sayı 10'dan büyük olana kadar:", "sayı <= 10 iken:"),
                               ("tekrarla sayı 10 olana kadar:", "sayı <> 10 iken:"),
                               ("sayı 1 olduğu sürece:", "(sayı = 1) iken:"),     # sayı = 1 iken: atama gibi okunur
                               ("sayı = 1 iken:", "(sayı = 1) iken:")):
            self.duzelir(SAYI.format(yazilan), yazilan, dogru)

    def test_sayarak(self):
        for yazilan in ("1 den 10 a kadar i için:", "1'den 10'a kadar i için:", "i = 1 den 10 a kadar:",
                        "1den 10a kadar her i için:", "her i için aralık(1, 10):", "i için aralık(1, 10):",
                        "1 ile 10 arasındaki her i için:", "1'den 10'a kadar tekrarla:", "1..10 içindeki her i için:"):
            self.duzelir(SAYARAK.format(yazilan), yazilan, "aralık(1, 10) içindeki her i için:")
        kod = "1 ile 5 arası sayılar için:\n    yazdır sayı\n"
        self.duzelir(kod, "1 ile 5 arası sayılar için:", "aralık(1, 5) içindeki her sayı için:")
        self.duzelir(SAYARAK.format("10'dan 1'e kadar i için:"), "10'dan 1'e kadar i için:",
                     "aralık(10, 1, adım: -1) içindeki her i için:")

    def test_eger(self):
        for yazilan, dogru in (
                ("eğer yaş 7 den büyükse:", "eğer yaş > 7:"), ("eğer yaş 7'den büyük veya eşitse:", "eğer yaş >= 7:"),
                ("eğer yaş eşit 9:", "eğer yaş = 9:"), ("eğer yaş 9'a eşitse:", "eğer yaş = 9:"),
                ("eğer yaş 9 ise:", "eğer yaş = 9:"), ("eğer yaş değil 7:", "eğer yaş <> 7:"),
                ("eğer yaş 7 değilse:", "eğer yaş <> 7:"), ("yaş > 7 ise:", "eğer yaş > 7:"),
                ("eğer yaş > 7 ve < 12:", "eğer yaş > 7 ve yaş < 12:"), ("eğer yaş = 7 veya 9:", "eğer yaş = 7 veya yaş = 9:"),
                ("eğer yaş > 7 & yaş < 12:", "eğer yaş > 7 ve yaş < 12:"), ("eğer yaş büyükse 7:", "eğer yaş > 7:"),
                ("eğer yaş çift ise:", "eğer yaş % 2 = 0:"), ("eğer yaş eşit değil 7:", "eğer yaş <> 7:"),
                ("eğer yaş, 9'a eşit ise:", "eğer yaş = 9:"), ("eğer yaş 3'e bölünüyorsa:", "eğer yaş % 3 = 0:"),
                ("eğer yaş pozitifse:", "eğer yaş > 0:"), ("eğer yaş sıfırsa:", "eğer yaş = 0:"),
                ("eğer yaş 7 den büyük 12 den küçükse:", "eğer yaş > 7 ve yaş < 12:"), ("şayet yaş > 7:", "eğer yaş > 7:"),
                ("eğer yaş > 7 ama yaş < 12:", "eğer yaş > 7 ve yaş < 12:"), ("eğer yaş eksiyse:", "eğer yaş < 0:"),
                ("eğer yaş 7 veya daha büyükse:", "eğer yaş >= 7:"), ("eğer yaş 7 ya da daha az ise:", "eğer yaş <= 7:")):
            kod = YAŞ.format(yazilan)
            with self.subTest(yazilan):
                yeni = uygula(kod, hatalar(kod)[0])
                self.assertEqual(yeni, YAŞ.format(dogru))
                self.assertEqual(hatalar(yeni), [])
        kod = 'yaş = 9\neğer yaş > 7:\n    yazdır "a"\ndeğilse yaş > 5:\n    yazdır "b"\n'
        self.duzelir(kod, "değilse yaş > 5:", "değilse eğer yaş > 5:")
        self.duzelir(kod.replace("değilse yaş > 5", "aksi halde"), "aksi halde:", "değilse:")
        kod = 'cevap = girdi("?")\neğer cevap evet ise:\n    yazdır 1\n'
        self.duzelir(kod, "cevap evet ise:", 'cevap = "evet":')

    def test_eger_yazi_ve_liste(self):
        on = 'şehir = girdi("?")\nbitti = yanlış\nl = liste("elma")\n{}\n    yazdır 1\n'
        for yazilan, dogru in (("eğer şehir boşsa:", "eğer şehir.boş_mu():"), ("eğer l boş ise:", "eğer l.boş_mu():"),
                               ("eğer l boş değilse:", "eğer değil l.boş_mu():"), ("eğer bittiyse:", "eğer bitti:"),
                               ('eğer şehir "A" ile başlıyorsa:', 'eğer şehir.başlıyor_mu("A"):'),
                               ('eğer "elma" l içinde:', 'eğer l.içerir("elma"):'),
                               ("eğer şehir Ankara veya İzmir ise:", 'eğer şehir = "Ankara" veya şehir = "İzmir":'),
                               ('eğer l "elma" içeriyorsa:', 'eğer l.içerir("elma"):'),
                               ("bitti olduğu sürece:", "bitti iken:"), ("bitti iken tekrarla:", "bitti iken:")):
            self.duzelir(on.format(yazilan), yazilan, dogru)

    def test_eger_ekler_ve_yonler(self):
        """Ek almış ad sorunun öznesidir; önceki sorunun adı onun yerine konmaz."""
        on = 'yaş = 9\nboy = 120\nisimler = liste("Ece")\n{}\n    yazdır 1\n'
        for yazilan, dogru in (
                ("eğer boy > 100 ve yaşı 7 den büyükse:", "eğer boy > 100 ve yaş > 7:"), ("eğer yaşı 7 ise:", "eğer yaş = 7:"),
                ("eğer yaş 7'nin üstündeyse:", "eğer yaş > 7:"), ("eğer yaş 50 nin altındaysa:", "eğer yaş < 50:"),
                ("eğer yaş 7 ve üzeri ise:", "eğer yaş >= 7:"), ("eğer yaş 7 veya altıysa:", "eğer yaş <= 7:"),
                ("eğer yaş 7 ye eşit veya küçükse:", "eğer yaş <= 7:"), ("eğer yaş 2'nin katıysa:", "eğer yaş % 2 = 0:"),
                ("eğer yaş tek sayıysa:", "eğer yaş % 2 = 1:"), ("eğer isimlerde Ece varsa:", 'eğer isimler.içerir("Ece"):'),
                ('eğer "Ece" isimler de yoksa:', 'eğer değil isimler.içerir("Ece"):')):
            self.duzelir(on.format(yazilan), yazilan, dogru)
        kod = on.format("eğer yaş 7 yi geçerse:")
        self.assertEqual([t["oneriler"] for t in hatalar(kod)], [[]])

    def test_degil_neyi_cevirir(self):
        """Sondaki "değilse" iki soruyu birden kapsayabilir: yalnızca sonuncusunu çeviren öneri verilmez."""
        for yazilan, dogru in (("eğer yaş > 1 ve yaş < 10 değilse:", "eğer değil (yaş > 1 ve yaş < 10):"),
                               ("eğer yaş 1 den büyük ve 10 dan küçük değilse:", "eğer değil (yaş > 1 ve yaş < 10):"),
                               ("eğer yaş 7 den küçük veya 12 den büyük değilse:", "eğer değil (yaş < 7 veya yaş > 12):")):
            h = hatalar(YAŞ.format(yazilan))
            self.assertEqual([t["oneriler"] for t in h], [[]], h)
            self.assertIn(dogru, h[0]["mesaj"])
        kod = "bitti = yanlış\n" + YAŞ.format("eğer yaş 7 ise ve bitti değilse:")
        self.duzelir(kod, "eğer yaş 7 ise ve bitti değilse:", "eğer yaş = 7 ve değil bitti:")

    def test_hem_yedi_hem_dokuz_olamaz(self):
        for yazilan in ("eğer yaş = 7 ve 9:", "eğer yaş 7 ve 9 ise:"):
            h = hatalar(YAŞ.format(yazilan))
            self.assertEqual(len(h), 1, h)
            self.assertIn("yaş = 7 veya yaş = 9", h[0]["mesaj"])
            for o in h[0]["oneriler"]:
                self.assertNotIn(" ve ", o["metin"])

    def test_sorusu_yazilmayan_ada_soru_uydurulmaz(self):
        h = hatalar("boy = 3\n" + YAŞ.format("eğer boy ve yaş 3 ten büyükse:"))
        self.assertEqual([t["oneriler"] for t in h], [[]], h)
        kod = "bitti = yanlış\n" + YAŞ.format("eğer bitti ve yaş 3 ten büyükse:")
        self.duzelir(kod, "eğer bitti ve yaş 3 ten büyükse:", "eğer bitti ve yaş > 3:")

    def test_onar_onar(self):
        for yazilan in ("0'dan 100'e 10'ar 10'ar:", "0 dan 100 e onar onar:", "0 dan 100 e kadar 10 ar 10 ar i için:"):
            self.duzelir(SAYARAK.format(yazilan), yazilan, "aralık(0, 100, adım: 10) içindeki her i için:")

    def test_geri_sayma(self):
        for yazilan in ("10'dan 1'e doğru i için:", "10 dan 1 e geri say:", "10'dan 1'e geriye doğru say:"):
            self.duzelir(SAYARAK.format(yazilan), yazilan, "aralık(10, 1, adım: -1) içindeki her i için:")
        self.assertFalse([o for t in hatalar(SAYARAK.format("1 den 10 a geri say:")) for o in t["oneriler"]])

    def test_bos_olana_kadar(self):
        for yazilan, dogru in (("ad boş olana kadar:", "değil ad.boş_mu() iken:"), ("ad boş olduğu sürece:", "ad.boş_mu() iken:")):
            self.duzelir(f'ad = girdi("?")\n{yazilan}\n    ad = girdi("?")\n', yazilan, dogru)

    def test_anlami_olan_sozcuk_silinmez(self):
        """eğer yaş asalsa → "asalsa gerekmez, sil" denmez: soru başka bir soruya döner."""
        kod = 'şifre = "abc"\neğer şifre doğruysa:\n    yazdır 1\n'
        self.assertEqual([o for t in hatalar(kod) for o in t["oneriler"]], [])
        for yazilan in ("eğer yaş asalsa:", "eğer yaş sayı ise:", "eğer yaş varsa:", "eğer yaş > 3 olmazsa:",
                        "eğer yaş > 3 ise tekrarla:"):
            for t in hatalar(YAŞ.format(yazilan)):
                self.assertEqual(t["oneriler"], [], (yazilan, t))
                self.assertNotIn("gerekmez", t["mesaj"])
        for yazilan in ("ise", "o zaman", "olursa", "yap"):
            kod = YAŞ.format(f"eğer yaş > 3 {yazilan}:")
            self.assertEqual(uygula(kod, hatalar(kod)[0]), YAŞ.format("eğer yaş > 3:"))

    def test_sozcukle_ayni_anlam(self):
        """Önerilen satır, cümlenin söylediği sayıda döner."""
        for bas, adet in (("sayı 4 olana kadar:", 3), ("sayı 3'ten büyük olana kadar:", 3), ("sayı 4'ten küçükken:", 3),
                          ("sayı 4 olmadığı sürece:", 3)):
            kod = f"sayı = 1\ntur = 0\n{bas}\n    sayı = sayı + 1\n    tur = tur + 1\n"
            cevre = {}
            exec(uretilen(uygula(kod, hatalar(kod)[0])), cevre)
            self.assertEqual(cevre["tur"], adet, bas)

    def test_hangisi_belli_degilse_oneri_yok(self):
        for kod, parcalar in (
                (SAYI.format("sayı < 5 olana kadar:"), ("sayı < 5 iken:", "sayı >= 5 iken:")),
                (YAŞ.format("eğer yaş 7 ile 12 arasındaysa:"), ("eğer yaş >= 7 ve yaş <= 12:",)),
                (YAŞ.format("eğer yaş > 7, yaş < 12:"), ("ve", "veya", "eğer yaş > 7 ve yaş < 12:")),
                (YAŞ.format("yaş > 7:"), ("eğer yaş > 7:", "yaş > 7 iken:")),
                (YAŞ.format("eğer yaş büyükse:"), ("eğer yaş > 10:",)),
                (YAŞ.format("tekrarla:"), ("5 kez tekrarla:",)),
                ("her isim için:\n    yazdır isim\n", ("isimler içindeki her isim için:",))):
            with self.subTest(kod):
                h = hatalar(kod)
                self.assertEqual((len(h), h[0]["oneriler"]), (1, []))
                for p in parcalar:
                    self.assertIn(p, h[0]["mesaj"])

    def test_eksik_ad_uydurulmaz(self):
        """Bir sözcük tırnağa alınıp yanlış bir soruya çevrilmez."""
        h = hatalar(YAŞ.format("eğer yaş küçükmüş:"))
        self.assertFalse([o for t in h for o in t["oneriler"] if '"küçükmüş"' in o["metin"]], h)
        h = hatalar('şehir = girdi("?")\neğer şehir Bursa:\n    yazdır 1\n')
        self.assertFalse([o for t in h for o in t["oneriler"] if '"Bur"' in o["metin"]], h)


def uretilen(kod):
    """Yalnızca Python'un kendi işlemlerini kullanan programın Python hâli."""
    s = dogrula(kod)
    assert s.basarili, s.teshisler
    return "import builtins\nfrom turkod_ide.tyd.calisma import *\n" \
           "from turkod_ide.tyd import calisma as _c\nglobals().update({k: v for k, v in vars(_c).items() " \
           "if k.startswith('_tyd')})\n" + s.python_kodu


class TekSatir(unittest.TestCase):
    ON = 'puan = 5\nl = liste(3, 1)\ns = sözlük("a": 1)\nkomut selam(kim):\n    yazdır kim\n'

    def test_oneriler(self):
        for yazilan, dogru in (
                ('"Merhaba" yazdır', 'yazdır "Merhaba"'), ('ekrana yaz "Merhaba"', 'yazdır "Merhaba"'),
                ('yazdır: "Merhaba"', 'yazdır "Merhaba"'), ("puanı 2 artır", "puan = puan + 2"),
                ("puandan 1 çıkar", "puan = puan - 1"), ("l ekle 4", "l.ekle(4)"), ("puan 10", "puan = 10"),
                ("puan = 10 olsun", "puan = 10"), ('selam "Ali"', 'selam("Ali")'), ('x = girdi "Adın?"', 'x = girdi("Adın?")'),
                ("x = 1, 2, 3", "x = liste(1, 2, 3)"), ("yazdır 6 : 2", "yazdır 6 / 2"), ("yazdır 10 bölü 2", "yazdır 10 / 2"),
                ("yazdır 12:30", 'yazdır "12:30"'), ("yazdır l.1", "yazdır l.öğe(1)"), ("yazdır l(1)", "yazdır l.öğe(1)"),
                ("yazdır l.rastgele()", "yazdır l.öğe(rastgele(1, uzunluk(l)))"),
                ("yazdır rastgele(l)", "yazdır l.öğe(rastgele(1, uzunluk(l)))"), ("sırala(l)", "l.sırala()"),
                ("l = l + 4", "l.ekle(4)"), ("yazdır puan * %20", "yazdır puan * 20 / 100"), ('yazdır s.a', 'yazdır s.al("a")'),
                ("l.ekle 4", "l.ekle(4)"), ("l.öğe(1) = 4", "l.koy(1, 4)"), ("en-iyi = 5", "en_iyi = 5"),
                ("puan? = 5", "puan = 5"),
                ("l listesine 4 ekle", "l.ekle(4)"), ("puan := 10", "puan = 10"), ("sayı puan = 10", "puan = 10"),
                ("değişken x = 10", "x = 10"), ('x = sor("Adın?")', 'x = girdi("Adın?")'), ('sor "Adın?"', 'cevap = girdi("Adın?")'),
                ("yazdır puan ve 5", "yazdır puan, 5"), ("yazdır l.boyut()", "yazdır uzunluk(l)"),
                ('yazdır "a".büyük_harf()', 'yazdır "a".büyük()'),
                ("puan bir azalt", "puan = puan - 1"), ("x = rastgele 1 ile 6", "x = rastgele(1, 6)"),
                ("puan l ekle", "l.ekle(puan)"), ("puan beş", "puan = 5"), ("l(1) = 4", "l.koy(1, 4)"),
                ('3 defa "a" yazdır', '3 kez tekrarla:\n    yazdır "a"'),
                ("# not", "-- not"), ('eğer puan > 3: yazdır "a"', 'eğer puan > 3:\n    yazdır "a"'),
                ('2 kez yazdır "a"', '2 kez tekrarla:\n    yazdır "a"'),
                ('eğer puan > 3 ise yazdır "a" değilse yazdır "b"', 'eğer puan > 3:\n    yazdır "a"\ndeğilse:\n    yazdır "b"'),
                ('eğer puan 3 ten büyükse yazdır "a"', 'eğer puan > 3:\n    yazdır "a"')):
            with self.subTest(yazilan):
                kod = self.ON + yazilan
                h = hatalar(kod)
                self.assertEqual(len(h), 1, h)
                yeni = uygula(kod, h[0])
                self.assertEqual(yeni, self.ON + dogru)
                self.assertEqual(hatalar(yeni), [])

    def test_komut_tanimi(self):
        for yazilan, dogru in (("komut topla:", "komut topla():"), ("komut topla a, b:", "komut topla(a, b):"),
                               ("komut topla(a, b)", "komut topla(a, b):")):      # topla → toplam yapılmaz
            kod = f"{yazilan}\n    yazdır 1\n"
            self.assertEqual(uygula(kod, hatalar(kod)[0]), f"{dogru}\n    yazdır 1\n")

    def test_ver_sona_yazilmis(self):
        kod = "komut topla(a, b):\n    a + b ver\nyazdır topla(1, 2)\n"
        self.assertEqual(uygula(kod, hatalar(kod)[0]), kod.replace("a + b ver", "ver a + b"))

    def test_calismayan_oneri_verilmez(self):
        for satir in ("puan s", "x = ad.1", "https://a.com"):
            for t in hatalar(f'ad = girdi("?")\n{self.ON}{satir}\n'):
                self.assertEqual(t["oneriler"], [], t)
                self.assertNotIn("Kendine not", t["mesaj"])

    def test_ic_ice_komut(self):
        kod = "komut dış(n):\n    k = n * 2\n    komut iç(m):\n        ver m + k\n    ver iç(1)\nyazdır dış(4)\n"
        h = hatalar(kod)
        self.assertEqual([t["satir"] for t in h], [4, 5])
        for t in h:
            self.assertIn("iç komutu başka satırların içinde kalmış", t["mesaj"])
        kod = "tür T:\n    a: sayı\n    komut f():\n        ver 1\n    komut g():\n        ver f()\n"
        for t in hatalar(kod):
            self.assertNotIn("dışarı al", t["mesaj"])

    def test_listeye_liste_eklenmez(self):
        kod = "l = liste(1)\nm = liste(2)\nl = l - m\n"
        self.assertFalse([o for t in hatalar(kod) for o in t["oneriler"] if "ekle" in o["metin"]])

    def test_ne_yapilacagi_soylenir(self):
        for kod, parca in (
                ("1sayı = 5\n", "sayı1 = 5"), ("puan =\n", "sağına bir değer yaz"), ('yazdır 1 # not\n', "yazdır 1 -- not"),
                ("x = 5\nyazdır x^2\n", "matematik.üs(x, 2)"), ("bekle 3\n", "tarih.bekle(3)"),
                ('yazı "a"\n', "pencerenin içinde"), ('x = 3\nyazdır x\ndeğilse:\n    yazdır 1\n', "aynı hizada"),
                ("x = üç\n", "rakamla yaz: 3"),
                ("selamla()\n", "komut selamla():"), ("puan = 70 yazdır puan\n", "alt satıra"),
                ("puan = 1\npuan < 5 olduğunda:\n    puan = 5\n", "eğer puan < 5:"), ("yok = 5\n", "başka bir ad"), ("yazdır 7 // 2\n", "yazdır 7 / 2"),
                ("yazdır 1; yazdır 2\n", "alt satıra"), ("a, c = 1, 2\n", "a = 1"), ("puan = 100 - 20%\n", "* 20 / 100"),
                ("a = 1\nc = 2\na, c = c, a\n", "yedek = a  a = c  c = yedek"), ("bekle(2)\n", "tarih.bekle(2)"),
                ("x = değil\n", "değil sözcüğünün sağına"), ("yazdır (", "sağına bir değer yaz"), ("a = b = 3\n", "b = 3"), ("l = liste(2, 1)\nl.sil(2)\n", "l.çıkar"),
                ("komut kare(x):\n    sonuç = x * x\nkare(4)\nyazdır sonuç\n", "ver sonuç"),
                ('a = girdi("?")\nyazdır a * 2\n', 'sayıya(girdi("?"))'),
                ("z = rastgele(6)\n", "rastgele(1, 6)"), ("l = liste(2, 1)\nx = sırala(l)\n", "l.sırala()")):
            with self.subTest(kod):
                h = hatalar(kod)
                self.assertEqual(len(h), 1, h)
                self.assertTrue(not h[0]["oneriler"] or "girdi" in kod or "rastgele" in kod, h)      # bunlar tek tıkla düzelir
                self.assertIn(parca, h[0]["mesaj"])

    def test_turkod_dilinden_sayma(self):
        h = hatalar("için i aralık(3):\n    yazdır i\n")          # TürKod dilinde 0, 1, 2 demektir: seçim yazanın
        self.assertEqual((len(h), h[0]["oneriler"]), (1, []), h)
        for parca in ("aralık(1, 3) içindeki her i için:", "aralık(0, 2) içindeki her i için:"):
            self.assertIn(parca, h[0]["mesaj"])

    def test_basta_tur_sozcugu(self):
        h = hatalar("sayı yaş = 11\nyazdır yaş\n")
        self.assertIn("yaş = 11", h[0]["mesaj"])
        self.assertEqual((len(h), h[0]["oneriler"][0]["metin"]), (1, "yaş = 11"), h)
        h = hatalar('yazı rengi = "mavi"\nyazdır yazı rengi\n')
        self.assertEqual([x["oneriler"][0]["metin"] for x in h], ["yazı_rengi"] * 2 if len(h[0]["oneriler"][0]["metin"]) < 12
                         else ['yazı_rengi = "mavi"', "yazdır yazı_rengi"], h)

    def test_adinda_cizgi_olan_deger_kullanilirken(self):
        h = hatalar("en-iyi = 3\nyazdır en-iyi\n")
        self.assertEqual([x["satir"] for x in h], [1, 2], h)
        self.assertIn("yazdır en_iyi", h[1]["mesaj"])

    def test_belirsiz_ileti_kalmadi(self):
        for kod in ("x = 1\nxyz abc\n", "abc def ghi:\n    yazdır 1\n", "x = 5 y z\n", "l.k m\n", "yazdır 1 2 3 = =\n", "...###...,\n",
                    "eğer = = :\n", "x = 1\neğer x olsa bile:\n    yazdır x\n", 'pencere "A" qw er\n    yazı "a"\n'):
            for t in hatalar(kod):
                self.assertNotRegex(t["mesaj"], "bekliyordum|beklemiyordum", kod)
                self.assertNotRegex(t["mesaj"], r"geçersiz|hatalı|yasak|ifade|mantık|değişken|argüman|parametre", kod)

    def test_tyd_sozcugu_ad_olamaz(self):
        for t in hatalar("değil = 5\nyazdır değil + 1\n"):
            self.assertIn("başka bir ad se", t["mesaj"])

    def test_yazi_tirnagi_satiri_bozmaz(self):
        for kod in ("a = 3\nx = a > 3 ise 1 değilse 2\n", "en-iyi = 5\n", "puan? = 3\n"):
            for t in hatalar(kod):
                self.assertFalse([o for o in t["oneriler"] if '"' in o["metin"]], (kod, t))

    def test_iki_sozcuklu_ad_her_yerde_birlesir(self):
        h = hatalar("en yüksek = 5\nyazdır en yüksek\n")
        self.assertEqual([t["oneriler"][0]["metin"] for t in h], ["en_yüksek = 5", "yazdır en_yüksek"])

        self.assertEqual(hatalar('yazı rengi = "mavi"\n')[0]["oneriler"][0]["metin"], 'yazı_rengi = "mavi"')
        for kod, dogru in (("kalan = 0\nEğer kalan = 0:\n    yazdır 1\n", "eğer"), ("hesala iki_kat = 2\nyazdır iki_kat\n", "hesapla"),
                           ("Sabit NOT = 5\nyazdır NOT\n", "sabit")):
            self.assertEqual(hatalar(kod)[0]["oneriler"][0]["metin"], dogru)         # Eğer_kalan değil

    def test_tek_harfli_ad_benzetilmez(self):
        self.assertIn('"ad" mu demek', hatalar('ad = "Ece"\nyazdır a\n')[0]["mesaj"])
        h = hatalar("l = liste(1, 2)\nl içindeki her x için:\n    yazdır y\n")
        self.assertNotIn("mu demek", h[0]["mesaj"])

    def test_kendi_iletileri_sade(self):
        for metin in list(onarim._YOL.values()):
            self.assertNotRegex(metin.lower(), r"geçersiz|hatalı|yasak|ifade|mantık|değişken|argüman|parametre|yınız|ınız\b")


class Baslangic(unittest.TestCase):
    def test_sayac(self):
        for kod, yer, deger in (
                ("3 kez tekrarla:\n    puan = puan + 1\nyazdır puan\n", "Döngüden önce", "puan = 0"),
                ("puan = puan + 1\n", "Bu satırdan önce", "puan = 0"),
                ("komut f():\n    puan = puan + 1\nf()\n", "Programın başına", "puan = 0"),
                ('3 kez tekrarla:\n    ad = ad + "x"\n', "Döngüden önce", 'ad = ""'),
                ("3 kez tekrarla:\n    ç = ç * 2\n", "Döngüden önce", "ç = 1")):
            with self.subTest(kod):
                h = hatalar(kod)[0]
                self.assertIn(yer, h["mesaj"])
                self.assertIn(deger, h["mesaj"])
                self.assertNotIn("tırnak", h["mesaj"])
                self.assertEqual(h["oneriler"], [])

    def test_benzer_ad_varsa_o_soylenir(self):
        h = hatalar("puan = 0\n3 kez tekrarla:\n    paun = paun + 1\nyazdır puan\n")
        self.assertIn('"puan" mu demek istediniz?', h[0]["mesaj"])


class Pencere(unittest.TestCase):
    def test_ile(self):
        for yazilan, dogru in (
                ('pencere "A" genişlik 300, yükseklik 200:\n    yazı "a"\n',
                 'pencere "A" ile genişlik 300, yükseklik 200:\n    yazı "a"\n'),
                ('pencere "A":\n    yazı "a" boyut 28\n', 'pencere "A":\n    yazı "a" ile boyut 28\n'),
                ('pencere "A":\n    yazı "a", boyut 28\n', 'pencere "A":\n    yazı "a" ile boyut 28\n')):
            h = hatalar(yazilan)
            self.assertEqual([t["kod"] for t in h], ["TYD0168"], h)
            self.assertIn("Ayarlardan önce ile yazılır", h[0]["mesaj"])
            self.assertEqual(uygula(yazilan, h[0]), dogru)
            self.assertEqual(hatalar(dogru), [])

    def test_ayar_yazimi(self):
        for yazilan, dogru in (("boyut: 28", "boyut 28"), ("boyut = 28", "boyut 28"), ("28 boyut", "boyut 28"),
                               ("boyut 28 ve kalın", "boyut 28, kalın"), ("mavi", "renk mavi"), ("mavi renk", "renk mavi"),
                               ("yazı_rengi mavi", "renk mavi"), ("boyut 28 renk mavi", "boyut 28, renk mavi")):
            kod = 'pencere "A":\n    yazı "a" ile {}\n'
            h = hatalar(kod.format(yazilan))
            self.assertEqual(len(h), 1, h)
            self.assertEqual(uygula(kod.format(yazilan), h[0]), kod.format(dogru))

    def test_anlasilmayan_ayar(self):
        for kod, parca in (('pencere "A" 300 200:\n    yazı "a"\n', 'pencere "Başlık" ile genişlik 300'),
                           ('pencere "A":\n    düğme "x" mavi büyük 3:\n        tıklanınca:\n            yazdır 1\n', "ile renk mavi")):
            h = hatalar(kod)
            self.assertEqual(len(h), 1, h)
            self.assertIn(parca, h[0]["mesaj"])
            self.assertNotIn("iken", h[0]["mesaj"])

    def test_deger_adi_ayar_sanilmaz(self):
        kod = 'boyut = 3\npencere "A":\n    yazı "a" boyut\n'
        self.assertFalse([t for t in hatalar(kod) if t["kod"] == "TYD0168"])

    def test_girdi(self):
        h = hatalar('pencere "A":\n    ad = girdi("Ad? ")\n    yazı ad\n')
        self.assertEqual([(t["kod"], t["satir"], t["oneriler"]) for t in h], [("TYD0540", 2, [])])
        for p in ('ad = ""', "giriş ad", "yazı kutusu"):
            self.assertIn(p, h[0]["mesaj"])

    def test_zamanlayici(self):
        for yazilan, dogru in (("her 1 saniye:", "her 1 saniyede:"), ("2 saniyede bir:", "her 2 saniyede:"),
                               ("her saniye:", "her 1 saniyede:")):
            kod = 'pencere "A":\n    {}\n        yazdır "a"\n'
            h = hatalar(kod.format(yazilan))
            self.assertEqual(uygula(kod.format(yazilan), h[0]), kod.format(dogru))


class Komsular(unittest.TestCase):
    def test_sonraki_satirin_yeri_dogru(self):
        for ilk in ('YAZDIR "Ödenecek: " TOPLAM', "qwx abc def ("):
            h = hatalar(f'TOPLAM = 5\n{ilk}\nEĞER TOPLAM > 5500:\n    yazdır "a"\n')
            self.assertEqual([(t["satir"], t["kod"]) for t in h if t["satir"] == 3], [(3, "TYD0140")], h)

    def test_buyuk_harf_kilidi_acik(self):
        """Blok başı da altındaki satır da büyük harfle: hiçbir satırın yeri suçlanmaz, hepsi düzelir."""
        for buyuk, dogru in (
                ('YAZDIR "Ödenecek: " TOPLAM\nEĞER TOPLAM > 5500:\n    YAZDIR "x"\nDEĞİLSE:\n    YAZDIR "y"\n',
                 'yazdır "Ödenecek: ", TOPLAM\neğer TOPLAM > 5500:\n    yazdır "x"\ndeğilse:\n    yazdır "y"\n'),
                ("TOPLAM = 1\n5 KEZ TEKRARLA:\n    TOPLAM = TOPLAM + 1\n    YAZDIR TOPLAM\n",
                 "TOPLAM = 1\n5 kez tekrarla:\n    TOPLAM = TOPLAM + 1\n    yazdır TOPLAM\n")):
            if "TOPLAM = 1" not in buyuk:
                buyuk, dogru = "TOPLAM = 1\n" + buyuk, "TOPLAM = 1\n" + dogru
            h = hatalar(buyuk)
            self.assertFalse([t for t in h if t["kod"] in ("TYD0004", "TYD0100")], h)
            self.assertEqual(onarim.onar(buyuk)[0], dogru)
        h = hatalar('YAZDIR "Ödenecek: " TOPLAM\nEĞER TOPLAM > 5500:\n    YAZDIR "x"\n')
        self.assertEqual([(t["satir"], t["kod"]) for t in h], [(1, "TYD0140"), (2, "TYD0140"), (3, "TYD0140")])
        self.assertEqual(onarim.onar("DUR = 5\nyazdır DUR 3 (\n")[0].split("\n")[0], "DUR = 5")      # kendi adı

    def test_buyuk_harfli_adlar_sozcuk_sanilmaz(self):
        """Başka bir satır bozukken Ver, Her gibi adlar yanlış yazılmış sözcük diye gösterilmez."""
        for saglam in ('tür K:\n    Her: sayı\n    Ver: yazı = "a"\nk = K(Her: 3)\nyazdır k.Her\n',
                       "kullan matematik olarak Ver\nyazdır Ver.pi\n",
                       "komut f(Ver = 3, Dur = 2):\n    ver Ver + Dur\nyazdır f(Ver: 5)\n"):
            self.assertEqual(hatalar(saglam), [])
            self.assertEqual([t["satir"] for t in hatalar(saglam + "yazdır (")], [saglam.count("\n") + 1])

    def test_anlasilmayan_blokun_altindaki_satir(self):
        h = hatalar('sınıf Kahraman:\n    ad: yazı\nk = yeni Kahraman("A")\n')
        self.assertNotIn("TYD0004", [t["kod"] for t in h], h)
        for bas in ("x < 5 iken:", "3 kez tekrarla:"):            # yalnızca anlaşılmayan satır gösterilir
            h = hatalar(f'x = 0\n{bas}\n    x = x + 1\n    bazen x küçük:\n        yazdır "a"\n    değilse:\n        yazdır "b"\n')
            self.assertEqual([t["satir"] for t in h], [4], h)

    def test_satirda_iki_yanlis(self):
        kod = 'TOPLAM = 5\nYAZDIR "Ödenecek: " TOPLAM\n'
        self.assertEqual(uygula(kod, hatalar(kod)[0]), 'TOPLAM = 5\nyazdır "Ödenecek: ", TOPLAM\n')

    def test_anlasilmayan_satirin_adi_sonra_suclanmaz(self):
        self.assertEqual([t["satir"] for t in hatalar("x = 5 y z\nyazdır x\n")], [1])


class AkilliDuzelt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = IDECore()
        cls.core.ai_hazir_mi = lambda *a, **k: (False, "")

    def duzelt(self, kod):
        return tyd_duzeltici.duzelt(self.core, kod, calistir=False)["kod"].rstrip("\n")

    def test_ayni_satir(self):
        for kod, dogru in ((SAYI.format("sayı 5'ten küçük olduğu sürece:"), SAYI.format("sayı < 5 iken:")),
                           (YAŞ.format("eğer yaş eşit 9:"), YAŞ.format("eğer yaş = 9:")),
                           ("l = liste(3, 1)\nyazdır l.rastgele()\n",
                            "l = liste(3, 1)\nyazdır l.öğe(rastgele(1, uzunluk(l)))\n")):
            self.assertEqual(self.duzelt(kod), dogru.rstrip("\n"))

    def test_belirsize_dokunulmaz(self):
        kod = SAYI.format("sayı < 5 olana kadar:").rstrip("\n")
        self.assertEqual(self.duzelt(kod), kod)


def _calistir(ad, kod, girdi=""):
    with tempfile.TemporaryDirectory(prefix="tyd_ileti_") as d:
        yol = os.path.join(d, ad)
        with open(yol, "w", encoding="utf-8") as f:
            f.write(kod)
        h = calistirici.Hazirlik(yol)
        try:
            assert h.hazirla(), h.hatalar
            return subprocess.run(h.komut, input=girdi, capture_output=True, text=True, encoding="utf-8", timeout=60,
                                  env=calistirici._ortam(), cwd=d, **platform_katmani.gizli_surec_ayarlari()).stdout
        finally:
            h.temizle()


class CalisirkenCikanBaslik(unittest.TestCase):
    def test_tyd(self):
        for kod, girdi, parca in (('a = sayıya(girdi("Yaşın? "))\nyazdır a\n', "on\n", "Rakamla yazılmalı"),
                                  ('komut f(x):\n    ver x < 5\nyazdır f(girdi("?"))\n', "3\n", "sayıya(girdi(...))"),
                                  ("a = 0\nyazdır 5 / a\n", "", "Sıfıra bölünemez.")):
            cikti = _calistir("a.tyd", kod, girdi)
            self.assertIn("[HATA]: Program burada durdu\n", cikti)
            self.assertIn(parca, cikti)
            self.assertNotRegex(cikti, "Geçersiz|Hatası")

    def test_trpy_kendi_basligini_korur(self):
        self.assertIn("[HATA]: Geçersiz Değer Hatası", _calistir("a.trpy", 'a = int("on")\n'))


class Araclar(unittest.TestCase):
    def test_pencereli_program_paket_olmaz(self):
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, "a.tyd")
            with open(yol, "w", encoding="utf-8") as f:
                f.write('pencere "A":\n    yazı "x"\n')
            with self.assertRaises(disa_aktar.DisaAktarHatasi) as h:
                disa_aktar.disa_aktar(yol, "javascript")
        self.assertIn("npm paketi yapılamaz", str(h.exception))
        self.assertIn("EXE'ye ya da web sayfasına", str(h.exception))
        self.assertNotIn("komutun içine", str(h.exception))

    def test_kopru_dosyasi_ezilmez(self):
        with tempfile.TemporaryDirectory() as d:
            kaynak, cikti = os.path.join(d, "hesap.h"), os.path.join(d, "hesap.tydk")
            with open(kaynak, "w", encoding="utf-8") as f:
                f.write("int topla(int a, int b);\n")
            satirlar = []
            arg = ["c", kaynak, "--çıktı", cikti]
            self.assertEqual(kopru_cikar.kopru_komutu(arg, satirlar.append), 0)
            self.assertEqual(kopru_cikar.kopru_komutu(arg, satirlar.append), 0)
            self.assertEqual(sorted(os.listdir(d)), ["hesap.h", "hesap.tydk"])          # değişmemişse kopya yok
            for n in ("", "2"):
                with open(cikti, "a", encoding="utf-8") as f:
                    f.write(f"-- elle eklendi {n}\n")
                satirlar.clear()
                self.assertEqual(kopru_cikar.kopru_komutu(arg, satirlar.append), 0)
                yedek = f"hesap.yedek{n}.tydk"
                self.assertTrue(any(yedek in s for s in satirlar), satirlar)
                with open(os.path.join(d, yedek), encoding="utf-8") as f:
                    self.assertIn(f"-- elle eklendi {n}", f.read())

    def test_tyd_python_karsiligi(self):
        def pythona(kod):
            with tempfile.TemporaryDirectory() as d:
                yol = os.path.join(d, "a.tyd")
                with open(yol, "w", encoding="utf-8") as f:
                    f.write(kod)
                r = []
                return calistirici.dosya_pythona(yol, r.append), "\n".join(r)
        kod, metin = pythona("l = liste(1, 2)\nl içindeki her k için:\n    yazdır k\n")
        self.assertEqual(kod, 0)
        self.assertIn("for k in l:\n    print(k)", metin)
        kod, metin = pythona("her k için:\n    yazdır k\n")
        self.assertEqual(kod, 1)
        self.assertIn("1. satırda", metin)

    def test_oyunda_uye_iletisi(self):
        yol = os.path.join(KOK, "turkod_ide", "tyd", "kitaplik", "oyun", "tyd.gd")
        with open(yol, encoding="utf-8") as f:
            blok = re.search(r"const YONTEM_ADLARI := \{(.*?)\}", f.read(), re.S)[1]
        for tur in ("liste", "yazı"):
            adlar = re.findall(r'"([^"]+)"', re.search(rf'"{tur}": \[(.*?)\]', blok, re.S)[1])
            self.assertEqual(sorted(adlar), sorted(YONTEMLER[tur]))

    @unittest.skipUnless(platform_katmani.godot_bul(), "Godot 4 bulunamadı")
    def test_godotta_uye_iletisi(self):
        for deger, uye, ileti in (('"a"', "x", 'yazı türünde "x" diye bir şey yok.'),
                                  ("liste(1)", "x", 'liste türünde "x" diye bir şey yok.'),
                                  ('"a"', "büyük", '"büyük" bir komut; parantezle çağrılır: büyük(...).')):
            with tempfile.TemporaryDirectory(prefix="tyd_ileti_", ignore_cleanup_errors=True) as d:
                kod = f"kullan oyun\nkomut k(x):\n    ver x\nyazdır k({deger}).{uye}\noyun.bitir()\n"
                _py, hata = dil_bul("a.tyd").hazirla(kod, d, d)
                self.assertIsNone(hata)
                r = subprocess.run([platform_katmani.godot_bul(), "--headless", "--path", os.path.join(d, "oyun")],
                                   capture_output=True, encoding="utf-8", errors="replace", timeout=120,
                                   **platform_katmani.gizli_surec_ayarlari())
            self.assertIn(ileti, r.stderr)

    def test_baska_dosyadaki_sabit(self):
        from turkod_ide.diller.tyd_dili import _cozumle_denetle
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "v.tyd"), "w", encoding="utf-8") as f:
                f.write("sabit ÜST = 200\nx = 1\nhesapla iki = x * 2\n")
            with open(os.path.join(d, "c.tydk"), "w", encoding="utf-8") as f:
                f.write("köprü c\ngodot Line2D\ndeğer sıra: tamsayı = z_index\n")
            t = _cozumle_denetle('kullan "v.tyd" olarak v\nv.ÜST = 5\nv.iki = 3\nv.x = 4\nyazdır v.ÜST, v.iki, v.x\n', d)[2]
            self.assertEqual([(x.kod, x.satir) for x in t], [("TYD0125", 2), ("TYD0401", 3)])
            t = _cozumle_denetle('kullan oyun\nkullan "c.tydk" olarak c\nyazdır c.sıra\n', d)[2]
            self.assertNotIn("TYD0518", [x.kod for x in t])
            self.assertIn("tamsayı", t[0].metin())

    def test_python_sozlugunden_tureyen_nesne(self):
        from collections import Counter
        from turkod_ide.tyd import calisma
        self.assertEqual(calisma._tyd_uye(Counter("elma"), "most_common")(1)[0][1], 1)
        with self.assertRaises(AttributeError):
            calisma._tyd_uye({}, "most_common")

    def test_turde_dilin_sozcugu_deger_adi_olamaz(self):
        from turkod_ide.diller.tyd_dili import _cozumle_denetle
        kod = "tür Düğüm:\n    değer: sayı\n    sonraki: Düğüm = yok\nd = Düğüm(1)\nd.sonraki = yok\n"
        t = _cozumle_denetle(kod, None)[2]
        self.assertEqual([(x.kod, x.satir) for x in t], [("TYD0189", 3)])
        self.assertIn('"sonraki" TYD\'nin kendi sözcüklerinden', t[0].metin())


if __name__ == "__main__":
    unittest.main()
