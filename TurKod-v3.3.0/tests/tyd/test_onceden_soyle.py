"""Çalışırken çıkan ya da sessizce yanlış sonuç veren yazımlar, program çalışmadan söylenir."""
import os
import shutil
import sys
import tempfile
import time
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.diller.tyd_dili import _cozumle_denetle  # noqa: E402
from turkod_ide.tyd.birlestir import birlestir  # noqa: E402


def denet(kod, dizin=None):
    return _cozumle_denetle(kod, dizin)[2]


def hatalar(kod, dizin=None):
    return [(t.satir, t.kod) for t in denet(kod, dizin) if t.onem == "hata"]


def bilgiler(kod, dizin=None):
    return [(t.satir, t.kod) for t in denet(kod, dizin) if t.onem == "bilgi"]


def duzelt(kod, t):
    (s, a, _s2, b), metin, _aciklama = t.oneriler[0]
    satirlar = kod.split("\n")
    satirlar[s - 1] = satirlar[s - 1][:a - 1] + metin + satirlar[s - 1][b - 1:]
    return "\n".join(satirlar)


class Temel(unittest.TestCase):
    def sessiz(self, kod, dizin=None):
        self.assertEqual([str(t) for t in denet(kod, dizin)], [], kod)

    def tek(self, kod, satir, kod_adi, *icinde, dizin=None):
        t = denet(kod, dizin)
        self.assertEqual([(x.satir, x.kod) for x in t], [(satir, kod_adi)], kod + "\n" + "\n".join(map(str, t)))
        for x in icinde:
            self.assertIn(x, t[0].metin(), kod)
        return t[0]


class GirdiKarsilastirma(Temel):
    def test_buyuk_kucuk(self):
        kod = 'yaş = girdi("Yaşın: ")\neğer yaş >= 18:\n    yazdır "Oy verebilirsin"\n'
        t = self.tek(kod, 2, "TYD0301", "yazı ile sayı", "1. satırda", 'yaş = sayıya(girdi("Yaşın: "))')
        self.assertEqual(t.onem, "hata")
        self.sessiz(duzelt(kod, t))

    def test_cikarma_da_careyi_soyler(self):
        self.tek('yaş = girdi("Yaşın: ")\nyazdır yaş - 1\n', 2, "TYD0301", 'yaş = sayıya(girdi("Yaşın: "))')

    def test_esitlik(self):
        for sag in ("5", "gizli"):
            kod = f'gizli = 5\ntahmin = girdi("Tahmin? ")\neğer tahmin = {sag}:\n    yazdır "Bildin"\n'
            t = self.tek(kod, 3, "TYD0910", "hiç eşit", "2. satırda", 'tahmin = sayıya(girdi("Tahmin? "))')
            self.assertEqual(t.onem, "bilgi")
            self.sessiz(duzelt(kod, t))
        self.tek('gizli = rastgele(1, 10)\neğer gizli <> girdi("?"):\n    yazdır "a"\n', 2, "TYD0910",
                 'sayıya(girdi("?"))')

    def test_dogrudan(self):
        kod = 'eğer girdi("Kaç? ") = 5:\n    yazdır "beş"\n'
        self.sessiz(duzelt(kod, self.tek(kod, 1, "TYD0910", 'sayıya(girdi("Kaç? "))')))
        self.tek('eğer girdi("Kaç? ") < 5:\n    yazdır "az"\n', 1, "TYD0301", 'sayıya(girdi("Kaç? "))')

    def test_sayi_olarak_baslayan_dongu(self):
        for op, kod_adi in (("<", "TYD0301"), ("=", "TYD0910")):
            self.tek("gizli = rastgele(1, 10)\ntahmin = 0\nhak = 3\nhak > 0 iken:\n    tahmin = girdi(\"Tahmin? \")\n"
                     f"    eğer tahmin {op} gizli:\n        yazdır \"a\"\n    hak = hak - 1\n", 6, kod_adi,
                     "5. satırda")

    def test_dongunun_kosulu(self):
        self.tek('gizli = 7\ntahmin = 0\ntahmin <> gizli iken:\n    tahmin = girdi("Tahmin? ")\n', 3, "TYD0910",
                 "4. satırda")
        self.tek('n = 0\nn < 5 iken:\n    n = girdi("? ")\n', 2, "TYD0301", "3. satırda")

    def test_komutun_icinde(self):
        self.tek('komut soru_sor():\n    c = girdi("? ")\n    eğer c = 3:\n        ver doğru\n    ver yanlış\nyazdır soru_sor()\n',
                 3, "TYD0910", "2. satırda")
        self.tek('komut soru_sor():\n    ver girdi("? ")\nyaş = soru_sor()\neğer yaş < 5:\n    yazdır "a"\n', 4, "TYD0301",
                 "sayıya(yaş)")

    def test_yazi_olarak_da_kullanilan_ad(self):
        kod = 'c = girdi("? ")\neğer c = "çık":\n    yazdır "güle güle"\ndeğilse eğer c = 5:\n    yazdır "bildin"\n'
        self.assertEqual(duzelt(kod, self.tek(kod, 4, "TYD0910", "sayıya(c)")).split("\n")[3],
                         "değilse eğer sayıya(c) = 5:")

    def test_pencerede_yazilan(self):
        self.tek('yaş = ""\nsonuç = ""\npencere "P":\n    giriş yaş\n    düğme "Bak":\n        tıklanınca:\n'
                 '            eğer yaş >= 18:\n                sonuç = "büyük"\n    yazı sonuç\n', 7, "TYD0301",
                 "sayıya(yaş)")

    def test_iceriyor_mu(self):
        self.tek('l = liste(1, 2, 3)\nn = girdi("? ")\neğer l.içerir(n):\n    yazdır "var"\n', 3, "TYD0910", "2. satırda")

    def test_ayni_neden_bir_kez(self):
        self.tek('s = girdi("? ")\neğer s = 1:\n    yazdır "a"\ndeğilse eğer s = 2:\n    yazdır "b"\n', 2, "TYD0910")
        self.tek('s = girdi("? ")\neğer s < 1:\n    yazdır "a"\ndeğilse eğer s < 2:\n    yazdır "b"\n', 2, "TYD0301")
        self.tek('a = girdi("a")\nb = girdi("b")\neğer a > 5 ve b < 3:\n    yazdır a - b\n', 4, "TYD0301",
                 "1. satırda", "2. satırda")

    def test_akilli_duzelt_kaynagi_cevirir(self):
        from tests.tyd.test_akilli_duzelt import duzelt as akilli
        son = "eğer a > 5 ve b < 3:\n    yazdır a - b"
        self.assertEqual(akilli('a = girdi("a")\nb = girdi("b")\n' + son)["kod"].strip(),
                         'a = sayıya(girdi("a"))\nb = sayıya(girdi("b"))\n' + son)

    def test_susulan_yerler(self):
        for kod in (
                'n = girdi("? ")\nn = sayıya(n)\neğer n < 5 ve n <> 3:\n    yazdır n\n',
                'n = girdi("? ")\ns = sayıya(n)\neğer s = 5:\n    yazdır n\n',
                'n = girdi("? ")\neğer n = "5":\n    yazdır "beş"\n',
                'a = girdi("? ")\nb = girdi("? ")\neğer a = b veya a < b:\n    yazdır "aynı"\n',
                'komut az_mı():\n    ver n < 5\nn = girdi("? ")\nn = sayıya(n)\nyazdır az_mı()\n',
                'n = girdi("? ")\nkomut çevir():\n    n = sayıya(n)\nçevir()\neğer n < 5:\n    yazdır n\n',
                'n = girdi("? ")\neğer n = "":\n    n = 3\ndeğilse:\n    n = sayıya(n)\neğer n = 3:\n    yazdır n\n',
                'n = girdi("? ")\nilk = doğru\n3 kez tekrarla:\n    eğer ilk:\n        n = sayıya(n)\n'
                '        ilk = yanlış\n    eğer n < 5:\n        yazdır n\n',
                'komut çevir():\n    n = sayıya(n)\n    hata_ver("a")\nn = girdi("? ")\ndene:\n    çevir()\nolmazsa:\n'
                "    eğer n < 5:\n        yazdır n\n",
                'n = 5\nn = girdi("? ")\ndene:\n    n = sayıya(n)\nolmazsa:\n    n = 0\neğer n < 3:\n    yazdır n\n',
                'n = 0\nn < 1 iken:\n    y = girdi("? ")\n    eğer y = "a":\n        n = 1\nyazdır n\n',
                'komut f(n):\n    ver n < 5 veya n = 3\nyazdır f(sayıya(girdi("? ")))\n',
                'yazdır "5" = 5\n'):
            self.sessiz(kod)

    def test_deger_baska_yerde_degisir(self):
        """Komutun, hesabın ya da türün varsayılanının değiştirdiği değer; olmazsa'ya her satırdan gelinir."""
        for kod in (
                'n = girdi("? ")\nkomut çevir():\n    n = sayıya(n)\nilk = doğru\n3 kez tekrarla:\n    eğer değil ilk:\n'
                "        eğer n < 10:\n            yazdır n\n    eğer ilk:\n        çevir()\n        ilk = yanlış\n",
                'n = "x"\nkomut f():\n    n = 5\n    ver 1\nhesapla a = f()\nyazdır a\neğer n < 6:\n    yazdır n\n',
                'n = "x"\nkomut f():\n    n = 5\n    ver 1\ntür T:\n    a: sayı = f()\nt = T()\nyazdır t.a\n'
                "eğer n < 6:\n    yazdır n\n",
                'n = "x"\nkomut yap():\n    n = 5\nkomut f():\n    yap()\n    dene:\n        yazdır n\n        hata_ver("a")\n'
                '        n = "y"\n    olmazsa:\n        yazdır n < 6\nf()\n'):
            self.sessiz(kod)

    def test_bos_mu_diye_de_bakilan_ad(self):
        kod = 'c = girdi("? ")\neğer c = "":\n    yazdır "boş"\ndeğilse eğer c = 5:\n    yazdır "beş"\n'
        self.tek(kod, 4, "TYD0910", "burada şöyle yaz: sayıya(c)")

    def test_geri_sayimda_careyi_soyler(self):
        self.tek('n = girdi("? ")\nn > 0 iken:\n    yazdır n\n    n = n - 1\n', 4, "TYD0301", 'n = sayıya(girdi("? "))')


class IseYaramayanSatir(Temel):
    def test_hesap(self):
        kod = "puan = 3\npuan + 1\nyazdır puan\n"
        self.sessiz(duzelt(kod, self.tek(kod, 2, "TYD0911", "puan = puan + 1")))
        self.tek('p = 0\npencere "P":\n    yazı p\n    düğme "Artır":\n        tıklanınca:\n            p + 1\n', 6,
                 "TYD0911", "p = p + 1")

    def test_cikar_bol_carp(self):
        for op in "-*/%":
            self.tek(f"puan = 3\npuan {op} 2\nyazdır puan\n", 2, "TYD0911", f"puan = puan {op} 2")

    def test_tek_basina_ad_ve_yazi(self):
        kod = "puan = 3\npuan\n"
        self.sessiz(duzelt(kod, self.tek(kod, 2, "TYD0911", "yazdır puan")))
        self.tek('"Merhaba"\n', 1, "TYD0911", 'yazdır "Merhaba"')
        self.tek("a = 1\nb = 2\na + b\n", 3, "TYD0911", "yazdır a + b")
        self.tek("a = 1\na > 5\n", 2, "TYD0911", "yazdır a > 5")

    def test_sabit_ve_hesaplanan_degistirilmez(self):
        for bas in ("sabit A = 3", "hesapla A = 3"):
            self.assertNotIn("A = A", self.tek(f"{bas}\nA + 1\nyazdır A\n", 2, "TYD0911", "yazdır A + 1").metin())

    def test_yerinde_degistirmeyen_komut(self):
        kod = 'ad = "ali"\nad.büyük()\nyazdır ad\n'
        self.sessiz(duzelt(kod, self.tek(kod, 2, "TYD0911", "ad = ad.büyük()")))
        self.tek('n = girdi("? ")\nsayıya(n)\nyazdır n\n', 2, "TYD0911", "n = sayıya(n)")

    def test_is_yapan_satirlar(self):
        for kod in ('komut f():\n    yazdır 1\nf()\n', "l = liste(3, 1)\nl.sırala()\nyazdır l\n",
                    'n = girdi("? ")\ndene:\n    sayıya(n)\n    yazdır "sayı"\nolmazsa:\n    yazdır "sayı değil"\n',
                    'girdi("Bitirmek için bas")\n',
                    "tür T:\n    a: sayı\n    komut büyük():\n        bu.a = 5\nt = T(1)\nt.büyük()\nyazdır t\n"):
            self.sessiz(kod)


class ParantezsizKomut(Temel):
    def test_satir(self):
        kod = 'komut selam():\n    yazdır "Merhaba"\nselam\n'
        self.sessiz(duzelt(kod, self.tek(kod, 3, "TYD0912", "selam()")))
        self.tek('komut selam(ad):\n    yazdır ad\nselam\n', 3, "TYD0912", "selam(ad)")

    def test_yazdirilan(self):
        kod = "tür Top:\n    r: sayı\n    komut alan():\n        ver 3 * bu.r\nt = Top(2)\nyazdır t.alan\n"
        self.sessiz(duzelt(kod, self.tek(kod, 6, "TYD0912", "t.alan()")))
        self.tek("l = liste(1, 2)\nyazdır l.ilk\n", 2, "TYD0912", "l.ilk()")
        self.tek('l = liste(1, 2)\nyazdır "ilk: {l.ilk}"\n', 2, "TYD0912", "l.ilk()")
        self.tek("l = liste(1, 2)\nyazdır toplam\n", 2, "TYD0912", "toplam(...)")
        self.tek('ad = "ali"\nyazdır "Ad: " + ad.büyük\n', 2, "TYD0912", "ad.büyük()")
        self.tek('l = liste(1)\npencere "P":\n    yazı l.ilk\n', 3, "TYD0912", "l.ilk()")
        self.tek("l = liste(3, 1)\nl.sırala\nyazdır l\n", 2, "TYD0912", "l.sırala()")

    def test_bilerek_verilen(self):
        for kod in ("komut iki(x):\n    ver x * 2\nyazdır liste(1, 2).dönüştür(iki)\nyazdır liste(1).süz(iki)\n",
                    "komut puanı(x):\n    ver 0 - x\nl = liste(1, 2)\nl.sırala(göre: puanı)\nyazdır l\n",
                    "komut iki(x):\n    ver x * 2\nk = iki\nyazdır k(3)\n",
                    "komut iki(x):\n    ver x * 2\nkomut uygula(f, x):\n    ver f(x)\nyazdır uygula(iki, 3)\n",
                    "l = liste(1)\nk = l.ilk\nyazdır k()\n",
                    "komut g():\n    liste(1, 2) içindeki her i için:\n        eğer i > 1:\n            yazdır toplam\n"
                    "        toplam = i * 10\ng()\n"):
            self.sessiz(kod)


class CevapVermeyenKomut(Temel):
    def test_liste(self):
        for y, girdi in (("sırala", ""), ("ters", ""), ("ekle", "5"), ("çıkar", "1"), ("ekle_başa", "5"), ("koy", "1, 5")):
            kod = f"l = liste(3, 1, 2)\nk = l.{y}({girdi})\nyazdır k\n"
            t = self.tek(kod, 2, "TYD0913", "yok", f"l.{y}({girdi})")
            self.assertEqual(t.onem, "bilgi")

    def test_ayni_ada(self):
        kod = "l = liste(3, 1, 2)\nl = l.ekle(5)\nyazdır l\n"
        yeni = duzelt(kod, self.tek(kod, 2, "TYD0913"))
        self.assertEqual(yeni, "l = liste(3, 1, 2)\nl.ekle(5)\nyazdır l\n")

    def test_dogrudan(self):
        self.tek("l = liste(3, 1)\nyazdır l.sırala()\n", 2, "TYD0913")
        self.tek("l = liste(3, 1)\nyazdır l.sırala().ilk()\n", 2, "TYD0913")
        self.tek("l = liste(3, 1)\nl.sırala() içindeki her x için:\n    yazdır x\n", 2, "TYD0913")
        self.tek('s = sözlük("a": 1)\ns = s.koy("b", 2)\nyazdır s\n', 2, "TYD0913")
        self.tek("komut sıralı(l):\n    ver l.sırala()\nyazdır sıralı(liste(2, 1))\n", 2, "TYD0913")

    def test_sozluk(self):
        t = self.tek('s = sözlük()\ns = s.koy("a", 1)\n', 2, "TYD0913", "sözlüğün kendisini")
        self.assertNotIn("liste", t.metin())

    def test_cevap_verenler(self):
        for kod in ('yazdır "ali".büyük()\n', "l = liste(1)\nk = l.parça(1, 1)\nyazdır k\n",
                    "tür Kutu:\n    a: sayı\n    komut ekle(n):\n        bu.a = bu.a + n\n        ver bu.a\n"
                    "k = Kutu(1)\nyazdır k.ekle(3)\nkomut f(x):\n    ver x.ekle(3)\nyazdır f(k)\n"):
            self.sessiz(kod)


class GirdiTuru(Temel):
    def test_komut(self):
        t = self.tek('komut iki_katı(n: sayı):\n    ver n + n\nyazdır iki_katı("7")\n', 3, "TYD0602",
                     '"n" girdisi sayı ister; burada yazı var')
        self.assertEqual(t.onem, "hata")
        self.tek('komut f(n: sayı):\n    ver n\nyazdır f(n: "7")\n', 3, "TYD0602")
        self.tek('komut f(n: yazı):\n    ver n\nx = 5\nyazdır f(x)\n', 4, "TYD0602")
        self.tek('komut f(n: sayı):\n    ver n\nx = girdi("? ")\nyazdır f(x)\n', 4, "TYD0602", "sayıya(girdi")

    def test_turun_komutu(self):
        self.tek('tür K:\n    p: sayı\n    komut ekle(n: sayı):\n        bu.p = bu.p + n\nk = K(2)\nk.ekle("3")\n', 6,
                 "TYD0602")

    def test_yeri_karisan(self):
        kod = 'komut tanıt(ad: yazı, yaş: sayı):\n    yazdır ad, yaş\ntanıt(10, "Ali")\n'
        self.sessiz(duzelt(kod, self.tek(kod, 3, "TYD0602", "yer değiştirmiş", 'tanıt("Ali", 10)')))

    def test_kendi_turun(self):
        bas = "tür Kedi:\n    ad: yazı\ntür Ev:\n    no: sayı\nkomut sev(k: Kedi):\n    yazdır k.ad\n"
        self.tek(bas + "sev(Ev(3))\n", 7, "TYD0602", "Kedi", "Ev")
        self.tek(bas + 'sev("Tekir")\n', 7, "TYD0602")
        self.sessiz(bas + 'sev(Kedi("Tekir"))\n')

    def test_susulan(self):
        bas = "komut f(n: sayı):\n    ver n\n"
        for son in ('dene:\n    yazdır f("a") - 1\nolmazsa:\n    yazdır hata\n',
                    "komut g(x):\n    ver f(x)\nyazdır g(3)\n", "yazdır f(yok)\n",
                    'l = liste("a", 3)\nyazdır f(l.öğe(2))\n', 's = sözlük("a": 3)\nyazdır f(s.al("a"))\n',
                    'x = "a"\nx = 3\nyazdır f(x)\n', "yazdır f(f(3) / 2)\n"):
            self.sessiz(bas + son)


KEDI = 'tür Kedi:\n    ad: yazı\n    komut miyav():\n        yazdır bu.ad\n'


class ListedenGelen(Temel):
    def test_alan(self):
        bas = KEDI + 'kediler = liste(Kedi("A"), Kedi("B"))\n'
        for son, satir in (("kediler içindeki her k için:\n    yazdır k.renk\n", 7), ("yazdır kediler.ilk().renk\n", 6),
                           ("yazdır kediler.öğe(1).renk\n", 6), ("k = kediler.son()\nyazdır k.renk\n", 7),
                           ("kediler içindeki her k için:\n    k.havla()\n", 7),
                           ("kediler.parça(1, 1) içindeki her k için:\n    yazdır k.renk\n", 7)):
            t = self.tek(bas + son, satir, "TYD0306", "Kedi türünde")
            self.assertEqual(t.onem, "hata")
        self.tek(bas + "kediler içindeki her k için:\n    yazdır k.at\n", 7, "TYD0306", '"ad" mu demek')

    def test_sonradan_eklenen(self):
        bas = KEDI + 'kediler = liste()\nkediler.ekle(Kedi("A"))\n'
        self.tek(bas + "kediler içindeki her k için:\n    yazdır k.renk\n", 8, "TYD0306")

    def test_komutun_cevabi(self):
        self.tek(KEDI + 'komut bul():\n    ver Kedi("A")\nyazdır bul().renk\n', 7, "TYD0306")
        self.tek(KEDI + 'komut hepsi():\n    l = liste()\n    l.ekle(Kedi("A"))\n    ver l\n'
                 "hepsi() içindeki her k için:\n    yazdır k.renk\n", 10, "TYD0306")

    def test_baska_sey_de_olabilir(self):
        bas = KEDI + "tür Ev:\n    renk: yazı\n"
        for son in ('l = liste(Kedi("A"), Ev("mor"))\nyazdır l.son().renk\n',
                    'l = liste(Kedi("A"))\nl.ekle(Ev("mor"))\nyazdır l.son().renk\n',
                    'l = liste(Kedi("A"))\nm = l\nm.ekle(Ev("mor"))\nyazdır l.son().renk\n',
                    'komut doldur(x):\n    x.ekle(Ev("mor"))\nl = liste(Kedi("A"))\ndoldur(l)\nyazdır l.son().renk\n',
                    'l = liste(Kedi("A"))\nl.koy(1, Ev("mor"))\nyazdır l.ilk().renk\n',
                    'l = liste()\nkomut kur():\n    l.ekle(Ev("mor"))\nl.ekle(Kedi("A"))\nkur()\nyazdır l.son().renk\n',
                    'l = liste(liste(Kedi("A")))\nl.ilk().ekle(Ev("mor"))\nyazdır l.ilk().son().renk\n',
                    'l = liste(liste(Kedi("A")))\nl içindeki her m için:\n    m.ekle(Ev("mor"))\n'
                    'yazdır l.ilk().son().renk\n',
                    'l = liste(Kedi("A"))\ndene:\n    yazdır l.ilk().renk\nolmazsa:\n    yazdır "rengi yok"\n',
                    'komut bul(n):\n    eğer n = 1:\n        ver Ev("mor")\n    ver Kedi("A")\nyazdır bul(1).renk\n'):
            self.sessiz(bas + son)

    def test_oyun_nesnesi(self):
        self.tek("kullan oyun\nl = liste()\nl.ekle(oyun.kare(1, 2))\nkomut her_kare(s):\n    l içindeki her d için:\n"
                 "        d.uçur()\n", 6, "TYD0306", "nesne türünde")


class BaskaDosya(Temel):
    KT = ('tür Ürün:\n    ad: yazı\n    fiyat: sayı\n    komut zam(oran: sayı):\n        bu.fiyat = bu.fiyat + oran\n'
          'komut para(x: sayı, birim = "TL"):\n    ver "{x} {birim}"\n'
          'komut yap(ad):\n    ver Ürün(ad, 5)\nkomut kaç():\n    ver 3\nkdv = 20\n')

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, True)
        self.yaz("kt.tyd", self.KT)

    def yaz(self, ad, kod):
        with open(os.path.join(self.d, ad), "w", encoding="utf-8") as f:
            f.write(kod)

    YANLISLAR = (                       # (satır, tek dosyadaki kodu)
        ('x = kt.Ürün("a", "b")', "TYD0314"),
        ('x = kt.Ürün("a")', "TYD0303"),
        ('x = kt.Ürün("a", 1, 2)', "TYD0303"),
        ('x = kt.Ürün(ad: "a", fiyatı: 2)', "TYD0308"),
        ('yazdır kt.Ürün("a", 1).renk', "TYD0306"),
        ('kt.Ürün("a", 1).sat()', "TYD0306"),
        ('kt.Ürün("a", 1).zam("b")', "TYD0602"),
        ('kt.Ürün("a", 1).zam()', "TYD0303"),
        ("yazdır kt.para()", "TYD0303"),
        ('yazdır kt.para("beş")', "TYD0602"),
        ('yazdır kt.para(5, birimi: "TL")', "TYD0308"),
        ('yazdır kt.para(5, x: 4)', "TYD0309"),
        ('yazdır kt.yap("a").renk', "TYD0306"),
        ('yazdır kt.para(5) - 1', "TYD0301"),
        ("eğer kt.kaç():\n    yazdır 1", "TYD0302"),
        ('yazdır kt.yok_böyle()', "TYD0213"),
    )

    def test_tek_dosyadaki_gibi(self):
        for satir, kod_adi in self.YANLISLAR:
            t = self.tek(f'kullan "kt.tyd" olarak kt\n{satir}\n', 2, kod_adi, dizin=self.d)
            self.assertNotIn("kt.Ürün türü", t.metin())
            if kod_adi != "TYD0213":
                bir = [x for x in hatalar(self.KT + satir.replace("kt.", "") + "\n")]
                self.assertEqual(bir, [(self.KT.count("\n") + 1, kod_adi)], satir)

    def test_nesnenin_alanina_deger(self):
        bas = 'kullan "kt.tyd" olarak kt\nx = kt.Ürün("a", 1)\n'
        self.tek(bas + 'x.fiyat = "b"\n', 3, "TYD0314", dizin=self.d)
        self.tek(bas + "x.fiyt = 3\n", 3, "TYD0306", "fiyat", dizin=self.d)
        self.tek(bas + "x.zam = 3\n", 3, "TYD0313", dizin=self.d)

    def test_kitapliktaki_kitaplik(self):
        self.yaz("dükkan.tyd", 'kullan "kt.tyd" olarak kt\nkomut ilk_ürün():\n    ver kt.yap("a")\n')
        self.tek('kullan "dükkan.tyd" olarak d\nyazdır d.ilk_ürün().renk\n', 2, "TYD0306", "Ürün türünde", dizin=self.d)

    def test_dogru_kullanim(self):
        self.sessiz('kullan "kt.tyd" olarak kt\nkullan "kt.tyd" olarak k2\nx = kt.Ürün("a", 5)\nx.zam(3)\nx.fiyat = 8\n'
                    'yazdır x.ad, x.fiyat - 1, kt.para(x.fiyat), kt.para(3, birim: "$"), kt.kdv + 1\n'
                    'kt.kdv = "yirmi"\nyazdır kt.kdv.büyük()\nüler = liste(kt.yap("b"), k2.Ürün(fiyat: 2, ad: "c"))\n'
                    "üler içindeki her ü için:\n    yazdır ü.ad\n    ü.zam(kt.kaç())\n"
                    "komut göster(ü):\n    yazdır ü.renk\n", dizin=self.d)

    def test_ayni_kitaplik_iki_yoldan(self):
        self.yaz("dükkan.tyd", 'kullan "kt.tyd" olarak kt\nkomut ilk():\n    ver kt.yap("a")\n'
                 'komut değiştir():\n    kt.kdv = "yirmi"\n')
        self.yaz("kt.tyd", self.KT + "komut göster(ü: Ürün):\n    yazdır ü.ad\n")
        bas = 'kullan "kt.tyd" olarak kt\nkullan "dükkan.tyd" olarak d\n'
        self.sessiz(bas + "kt.göster(d.ilk())\n", dizin=self.d)
        self.tek(bas + "kt.göster(5)\n", 3, "TYD0602", dizin=self.d)
        self.sessiz(bas + 'd.değiştir()\neğer kt.kdv = "yirmi":\n    yazdır "değişti"\n', dizin=self.d)

    def test_oge_ve_parantezsiz(self):
        self.yaz("ek.tyd", "öğe Kart(başlık):\n    yazı başlık\nkomut selam():\n    yazdır 1\n")
        self.tek('kullan "ek.tyd" olarak e\npencere "P":\n    e.Kart()\n', 3, "TYD0303", dizin=self.d)
        self.tek('kullan "ek.tyd" olarak e\npencere "P":\n    e.Krt("a")\n', 3, "TYD0213", "Kart", dizin=self.d)
        self.tek('kullan "ek.tyd" olarak e\npencere "P":\n    yazı "a" ile stil e.başlk\n', 3, "TYD0213", dizin=self.d)
        self.tek('kullan "ek.tyd" olarak e\ne.selam\n', 2, "TYD0912", "e.selam()", dizin=self.d)

    def test_testteki_ad_birlestirmeyi_bozmaz(self):
        self.yaz("a.tyd", 'komut f():\n    ver 1\ntest "f":\n    s = 2\n    doğrula f() = 1\n')
        kod = 'kullan "a.tyd" olarak s\nyazdır s.f()\ntest "ana":\n    s = 3\n    doğrula s = 3\n'
        agac, bilgi, t = _cozumle_denetle(kod, self.d)
        self.assertEqual(t, [])
        for hedef in ("exe", "oyun", "ara", "web", "javascript"):
            yeni, _b = birlestir(agac, bilgi, hedef)
            self.assertNotIn("Test", [d.tur for d in yeni.deyimler])
        self.assertIn("Test", [d.tur for d in agac.deyimler])     # Python'un test çalıştırıcısı bunu kullanır

    def test_olaydaki_yerel_ad_takma_adla_ayni(self):
        self.yaz("a.tyd", "komut f():\n    ver 1\n")
        kod = ('kullan "a.tyd" olarak s\nn = s.f()\npencere "P":\n    yazı n\n    düğme "B":\n        tıklanınca:\n'
               "            s = 2\n            n = s + 1\n")
        agac, bilgi, t = _cozumle_denetle(kod, self.d)
        self.assertEqual(t, [])
        birlestir(agac, bilgi, "exe")


class TurunAlani(Temel):
    """Türün komutunda alan bu. ile yazılır; unutulunca ileti çareyi söylemiyordu."""
    KOD = ("tür Kahraman:\n    can: sayı = 3\n    ad: yazı = \"Ali\"\n    komut dinlen(n):\n        bu.can = bu.can + n\n"
           "    komut vur(x):\n        {}\n        ver x\nk = Kahraman()\nk.vur(1)\nk.dinlen(1)\n")

    def test_okunan_alan(self):
        for yanlis, dogru in (("yazdır can", "yazdır bu.can"), ("yazdır can - x", "yazdır bu.can - x"),
                              ("dinlen(x)", "bu.dinlen(x)"), ("yazdır cann", "yazdır bu.can")):
            kod = self.KOD.format(yanlis)
            t = self.tek(kod, 7, "TYD0201", "bu." + dogru.split("bu.")[1].split()[0].split("(")[0])
            self.assertIn(dogru, duzelt(kod, t))
            self.sessiz(duzelt(kod, t))

    def test_nesnenin_kendisi_bu(self):
        for yanlis in ("self.can = 1", "this.can = 1", "kendi.can = 1", "yazdır self.can"):
            kod = self.KOD.format(yanlis)
            t = self.tek(kod, 7, "TYD0201", "bu.can")
            self.sessiz(duzelt(kod, t))

    def test_turun_kendisi(self):
        """k = Kahraman (parantezsiz) nesne yapmaz: k.can anlaşılmaz bir şey yazıyordu."""
        tur = "tür Kahraman:\n    can: sayı = 3\n    komut vur():\n        bu.can = bu.can - 1\n"
        kod = tur + "k = Kahraman\nyazdır k.can\n"
        t = self.tek(kod, 5, "TYD0920", "Kahraman()")
        self.sessiz(duzelt(kod, t))
        self.tek(tur + "l = liste(Kahraman, Kahraman())\n", 5, "TYD0920", "Kahraman()")
        self.tek(tur.replace(" = 3", "") + "k = Kahraman\n", 5, "TYD0920", "Kahraman(can)")
        for satir in ("Kahraman.can = 1", "yazdır Kahraman.can", "Kahraman.vur()"):
            t = self.tek(tur + satir + "\n", 5, "TYD0317", "Kahraman()")
            self.assertEqual(t.onem, "hata")
        self.sessiz(tur + "yazdır liste(1, 2).dönüştür(Kahraman).ilk().can\n")      # komut gibi verilir
        self.sessiz(tur + "komut yap(t):\n    ver t()\nk = yap(Kahraman)\nyazdır k.can\n")

    def test_atanan_alan(self):
        """can = 0 komut bitince unutulan bir değer yapar; kahramanın canı değişmez."""
        kod = self.KOD.format("can = 0")
        t = self.tek(kod, 7, "TYD0919", "bu.can = 0")
        self.assertEqual(t.onem, "bilgi")
        self.sessiz(duzelt(kod, t))
        self.sessiz(self.KOD.format("can = bu.can - x\n        yazdır can"))       # ara değer, kullanılıyor
        self.sessiz("can = 1\n" + self.KOD.format("can = 0") + "yazdır can\n")     # programın kendi değeri
        self.sessiz(self.KOD.replace("vur(x)", "vur(x, can = 1)").format("can = 0"))  # komutun girdisi


class Oyun(Temel):
    def test_3d_carpisinca(self):
        kod = "kullan oyun3b olarak oyun\na = oyun.küp(0, 0, 0)\nkomut çarpışınca(x, y):\n    yazdır \"çarptı\"\n"
        self.tek(kod, 3, "TYD0914", "çarpıştı_mı")
        self.sessiz(kod + "komut her_kare(s):\n    çarpışınca(a, a)\n")
        self.sessiz("kullan oyun\nkomut çarpışınca(x, y):\n    yazdır \"çarptı\"\n")

    def test_olay_adi_yanlis(self):
        """komut her_karee(süre): oyun adını tanımadığı için hiç çağırmıyor, kimse de söylemiyordu."""
        bas = "kullan oyun\ntop = oyun.daire(10, 10)\n"
        for yanlis, dogru in (("her_karee(süre)", "her_kare"), ("herkare(süre)", "her_kare"),
                              ("her_karede(süre)", "her_kare"), ("güncelle(süre)", "her_kare"),
                              ("tuşa_basınca(tuş)", "tuşa_basılınca"), ("tuş_basılınca(tuş)", "tuşa_basılınca"),
                              ("çarpınca(a, b)", "çarpışınca"), ("carpisinca(a, b)", "çarpışınca")):
            kod = f"{bas}komut {yanlis}:\n    top.y = top.y + 1\n"
            t = self.tek(kod, 3, "TYD0918", f'"{dogru}"')
            self.assertEqual(t.onem, "bilgi")
            self.sessiz(duzelt(kod, t))
        self.sessiz(bas + "komut her_karee(süre):\n    top.y = top.y + 1\nkomut her_kare(süre):\n    her_karee(süre)\n")
        self.sessiz(bas + "komut güncelle(süre):\n    top.y = 1\ngüncelle(1)\n")          # kendisi çağırıyor
        self.sessiz(bas + "komut güncelle():\n    top.y = 1\n")                            # olayın girdisi yok
        self.sessiz(bas + "komut zıpla(süre):\n    top.y = 1\n")
        self.sessiz("komut her_karee(süre):\n    yazdır süre\n")                           # oyun değil

    def test_kopru_turu(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        with open(os.path.join(d, "motor.tydk"), "w", encoding="utf-8") as f:
            f.write("köprü motor\ngodot Engine\nkomut döngü() -> Ağaç = get_main_loop\nkomut fps() -> sayı = "
                    "get_frames_per_second\ntür Ağaç = SceneTree\n    komut kare() -> sayı = get_frame\n")
        kod = 'kullan oyun\nkullan "motor.tydk" olarak m\na = m.döngü()\n'
        self.sessiz(kod + "yazdır a.kare()\n", dizin=d)          # motorun verdiği nesnenin komutu da çalışır
        self.tek(kod + "yazdır a.kara()\n", 4, "TYD0306", "Ağaç", dizin=d)
        self.sessiz(kod + "yazdır m.fps()\n", dizin=d)


class Pencere(Temel):
    def test_bekle(self):
        kod = ('kullan tarih\ndurum = "hazır"\nkomut iş():\n    tarih.bekle(2)\npencere "P":\n    yazı durum\n'
               '    düğme "Bekle":\n        tıklanınca:\n            {}\n            durum = "bitti"\n')
        self.tek(kod.format("tarih.bekle(3)"), 9, "TYD0915", "saniye sonra:")      # iş() hiç çağrılmıyor
        self.tek(kod.format("iş()"), 4, "TYD0915", "2 saniye sonra:")
        self.sessiz('kullan tarih\ntarih.bekle(1)\npencere "P":\n    yazı "a"\n')
        self.sessiz('kullan tarih\ntarih.bekle(1)\nyazdır "a"\n')

    def test_cizerken_degisen(self):
        kod = 'n = 0\ndiğer = 0\nkomut f():\n    n = n + 1\n    ver n\n{}pencere "P":\n    yazı "çizim {{{}}}"\n' \
              '    düğme "Bas":\n        tıklanınca:\n            diğer = diğer + f()\n'
        self.tek(kod.format("", "f()"), 7, "TYD0916", '"n"')
        self.tek(kod.format("komut g():\n    ver f()\n", "g()"), 9, "TYD0916", '"n"')
        self.sessiz(kod.format("", "n"))
        self.sessiz('t = 0\nl = liste(1, 2)\nkomut say():\n    t = 0\n    l içindeki her x için:\n        t = t + x\n'
                    '    ver t\npencere "P":\n    yazı say()\n')
        self.sessiz('n = 0\nkomut f():\n    eğer n = 0:\n        n = n + 1\n    ver n\npencere "P":\n    yazı f()\n')
        self.sessiz('ad = " a "\nkomut f():\n    ad = ad.kırp()\n    ver ad\npencere "P":\n    yazı f()\n')

    def test_hesaplanan_degistirir(self):
        self.tek("n = 0\nkomut f():\n    n = n + 1\n    ver n\nhesapla a = f()\nyazdır a\n", 5, "TYD0916")

    def test_etkisiz_ayar(self):
        for govde, satir, ad in (
                ('tema canlı ile koyu\npencere "P":\n    yazı "a"\n', 1, "koyu"),
                ('pencere "P":\n    sütun ile yükseklik 200, dikey alt:\n        yazı "a"\n', 2, "dikey"),
                ('pencere "P":\n    kutu ile dikey orta:\n        yazı "a"\n', 2, "dikey"),
                ('pencere "P":\n    düğme "a" ile genişle\n', 2, "genişle"),
                ('pencere "P":\n    satır:\n        sütun:\n            yazı "a" ile genişle\n', 4, "genişle")):
            self.tek(govde, satir, "TYD0917", ad)
        for govde in ('tema rahat ile koyu\npencere "P":\n    yazı "a"\n',
                      'pencere "P":\n    satır ile dikey alt:\n        yazı "a" ile genişle\n'
                      '        eğer 1 < 2:\n            yazı "b" ile genişle\n',
                      'öğe K():\n    yazı "a" ile genişle\npencere "P":\n    satır:\n        K()\n'):
            self.sessiz(govde)


class Baska(Temel):
    def test_komuttan_gecen_cember(self):
        self.assertIn((3, "TYD0403"), hatalar("komut f():\n    ver b + 1\nhesapla a = f()\nhesapla b = a * 2\nyazdır a\n"))
        self.sessiz("n = 0\nkomut f():\n    eğer n > 5:\n        ver b\n    ver 1\nhesapla a = f()\nhesapla b = a * 2\nyazdır a\n")
        self.sessiz("komut f(b):\n    ver b + 1\nhesapla a = f(3)\nhesapla b = a * 2\nyazdır b\n")

    def test_dosyanin_adi(self):
        self.tek('kullan dosya\ndosya.yaz(5, "a")\n', 2, "TYD0602", "yazı ister", '"5"')
        self.sessiz('kullan dosya\ndosya.yaz("5.txt", 5)\n')

    def test_hiz(self):
        parca = ('komut k{0}(a: sayı, b: yazı):\n    t = 0\n    5 kez tekrarla:\n        t = t + a\n'
                 '        eğer t > 3 ve b <> "":\n            t = t - 1\n    ver t\n'
                 'd{0} = k{0}({0}, "x")\nl{0} = liste(1, 2, d{0})\nl{0} içindeki her e{0} için:\n    yazdır e{0} + 1\n')
        kod = "".join(parca.format(i) for i in range(46))          # 506 satır
        denet(kod)
        en_iyi = 9
        for _ in range(4):
            bas = time.perf_counter()
            self.assertEqual(denet(kod), [])
            en_iyi = min(en_iyi, time.perf_counter() - bas)
        self.assertLess(en_iyi, 0.6)

    def test_ic_ice_donguler_yavaslatmaz(self):
        kod = "x = 0\n" + "".join("    " * i + f"3 kez tekrarla:\n{'    ' * (i + 1)}x{i} = girdi(\"\")\n"
                                    f"{'    ' * (i + 1)}x{i} = 3\n" for i in range(14)) + "    " * 14 + "x = x + 1\n"
        bas = time.perf_counter()
        self.sessiz(kod)
        self.assertLess(time.perf_counter() - bas, 3)


if __name__ == "__main__":
    unittest.main()
