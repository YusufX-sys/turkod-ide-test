"""Yeniden ölçümde bulunan yanlış öneriler ve sessiz kalan acemi yanlışları."""
import os
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from tests.tyd.test_akilli_duzelt import duzelt  # noqa: E402
from tests.tyd.test_onceden_soyle import Temel, denet  # noqa: E402


class Ortak(Temel):
    def dokunmaz(self, kod, *icinde):
        """Akıllı Düzelt kodu değiştirmez, uyarılarında olasılıkları anlatır."""
        r = duzelt(kod)
        self.assertEqual(r["kod"].strip(), kod.strip())
        metin = " ".join(f"{u['baslik']} {u['oneri']}" for u in r["rapor"]["uyarilar"])
        for x in icinde:
            self.assertIn(x, metin, kod)

    def duzelir(self, kod, dogru):
        self.assertEqual(duzelt(kod)["kod"].strip(), dogru.strip())


class AdTirnagaAlinmaz(Ortak):
    SIFRE = 'doğru_şifre = "1234"\ng = "1234"\neğer g {}\n    yazdır "Hoş geldin"\n'

    def test_benzer_ad_onerilir(self):
        for satir in ("== dogru_sifre:", "== dogru_sifre", "= dogru_sifre", "= dogru_sifre:"):
            t = denet(self.SIFRE.format(satir))
            self.assertEqual([x.satir for x in t], [3], satir)
            self.assertIn("doğru_şifre", t[0].metin())
            self.assertNotIn('"dogru_sifre":', t[0].metin())
            self.duzelir(self.SIFRE.format(satir), self.SIFRE.format("= doğru_şifre:"))

    def test_iceren_ad_sorulur(self):
        kod = 'kazanan_isim = "Ali"\ni = girdi("Kim? ")\neğer i {}\n    yazdır "bildin"\n'
        for satir in ("= kazanan:", "== kazanan:", "== kazanan", "= kazanan"):
            t = denet(kod.format(satir))
            self.assertTrue(t)
            for x in t:
                self.assertFalse(any('"kazanan"' in o[1] for o in x.oneriler), satir)
            r = duzelt(kod.format(satir))
            self.assertNotIn('"kazanan"', r["kod"])
            self.assertIn("kazanan_isim", str(r["rapor"]["uyarilar"]), satir)
        self.dokunmaz(kod.format("= kazanan:"), "kazanan_isim", 'tırnak')

    def test_tur_adiyla_ayni_sozcuk_yazidir(self):
        kod = "tür Kedi:\n    ad: yazı\nece = Kedi(Ece)\nyazdır ece.ad\n"
        self.assertEqual(denet(kod)[0].oneriler[0][1], '"Ece"')

    def test_benzeri_yoksa_yazidir(self):
        kod = 'renk = "mavi"\neğer renk == mavi:\n    yazdır "deniz"\n'
        self.duzelir(kod, 'renk = "mavi"\neğer renk = "mavi":\n    yazdır "deniz"\n')


class UydurulanSayac(Ortak):
    def test_hic_okunmayan_sayac(self):
        for kod, yeni, eski in (("puan = 0\n3 kez tekrarla:\n    skor = skor + 5\nyazdır puan\n", "skor", "puan"),
                                ('can = 3\n2 kez tekrarla:\n    hak = hak - 1\nyazdır "Kalan:", can\n', "hak", "can")):
            t = self.tek(kod, 3, "TYD0201", eski, f"{yeni} = 0")
            self.assertEqual(t.oneriler, [])
            self.dokunmaz(kod, eski, f"{yeni} = 0")

    def test_eksik_baslangic_yine_duzelir(self):
        self.duzelir("3 kez tekrarla:\n    skor = skor + 5\nyazdır skor\n", "skor = 0\n3 kez tekrarla:\n    skor = skor + 5\nyazdır skor\n")
        self.duzelir("puan = 0\n3 kez tekrarla:\n    skor = skor + 5\nyazdır puan, skor\n",
                     "puan = 0\nskor = 0\n3 kez tekrarla:\n    skor = skor + 5\nyazdır puan, skor\n")
        self.duzelir("puan = 0\n3 kez tekrarla:\n    puan = puan + 1\n    skor = skor + 5\nyazdır puan\n",
                     "puan = 0\nskor = 0\n3 kez tekrarla:\n    puan = puan + 1\n    skor = skor + 5\nyazdır puan\n")


class GirdiyeSayiEklemek(Ortak):
    def test_not_cikar(self):
        t = self.tek('kilo = girdi("Kilon? ")\nyazdır "Yeni kilon:", kilo + 1\n', 2, "TYD0931",
                     'kilo = sayıya(girdi("Kilon? "))')
        self.assertEqual(t.onem, "bilgi")
        self.tek('a = girdi("Kaç elma? ")\nb = 3\nyazdır b * 2 + a\n', 3, "TYD0931", 'a = sayıya(girdi("Kaç elma? "))')

    def test_yazi_kutusu(self):
        self.tek('kilo = ""\nsonuç = 0\npencere "K":\n    giriş kilo\n    yazı "Sonuç: {sonuç}"\n    düğme "Hesapla":\n'
                 '        tıklanınca:\n            sonuç = kilo + 1\n', 8, "TYD0931", "sayıya(kilo)")

    def test_toplam(self):
        for soru in ("Sayı: ", "Not: "):
            t = denet(f'toplam_ = 0\n3 kez tekrarla:\n    n = girdi("{soru}")\n    toplam_ = toplam_ + n\nyazdır toplam_\n')
            self.assertEqual([(x.satir, x.kod) for x in t], [(4, "TYD0931")])
            self.assertIn(f'sayıya(girdi("{soru}"))', t[0].metin())

    def test_yazi_birlestirmek_sessiz(self):
        for kod in ('puan = 5\nyazdır "puan: " + puan\n', 'ad = "Ali"\nyazdır ad + 1\n',
                    'ad = girdi("Adın? ")\nyazdır ad + 1\n', 'yaş = sayıya(girdi("Yaşın? "))\nyazdır yaş + 1\n',
                    'takma = girdi("Takma adın ne olsun? ")\nyazdır takma + rastgele(1, 99)\n',
                    'x = girdi("Kaç? ")\nyazdır "Yanıt: " + x\n', 'x = girdi("Kaç? ")\nyazdır x + "1"\n',
                    'kilo = 0\npencere "K":\n    giriş kilo\n    yazı "Sonuç: {kilo + 1}"\n'):
            self.sessiz(kod)


class HazirKomutunGirdisi(Ortak):
    def test_yanlis_tur(self):
        for ifade, *icinde in (("uzunluk(12)", "uzunluk(yazıya(12))"), ('mutlak("-4")', "-4"), ('yuvarla("3.6")', "3.6"),
                               ('aralık("1", 5)', "tırnaksız"), ('rastgele("1", 5)', "tırnaksız"),
                               ('toplam(liste("1", "2"))', "yazı"), ('toplam("12")', "liste"), ("uzunluk(doğru)", "mantık")):
            t = self.tek(f"yazdır {ifade}\n", 1, "TYD0321", *icinde)
            self.assertEqual(t.onem, "hata")
        self.tek('kullan matematik\nyazdır matematik.karekök("9")\n', 2, "TYD0321", "tırnaksız")
        self.tek('x = girdi("Kaç? ")\nyazdır mutlak(x)\n', 2, "TYD0321", 'x = sayıya(girdi("Kaç? "))')

    def test_akilli_duzelt_yine_duzeltir(self):
        self.tek('sayılar = liste("4", "5")\nyazdır toplam(sayılar)\n', 2, "TYD0321", "1. satırda", "sayılar = liste(4, 5)")
        self.tek('isimler = liste("Ece", "Can")\nyazdır toplam(isimler)\n', 2, "TYD0321", "uzunluk(isimler)")
        for kod, dogru in (('sayılar = liste("4", "5")\nyazdır toplam(sayılar)\n', "sayılar = liste(4, 5)\nyazdır toplam(sayılar)\n"),
                           ('x = "9"\nyazdır mutlak(x)\n', "x = 9\nyazdır mutlak(x)\n"),
                           ('l = liste()\n3 kez tekrarla:\n    n = girdi("Not: ")\n    l.ekle(n)\nyazdır toplam(l)\n',
                            'l = liste()\n3 kez tekrarla:\n    n = sayıya(girdi("Not: "))\n    l.ekle(n)\nyazdır toplam(l)\n')):
            self.duzelir(kod, dogru)

    def test_dogrular_sessiz(self):
        for kod in ('yazdır uzunluk("abc"), uzunluk(liste(1)), uzunluk(sözlük("a": 1))\n', "yazdır toplam(liste(1, 2))\n",
                    "yazdır toplam(liste())\n", 'komut f(x):\n    ver uzunluk(x)\nyazdır f("a")\n',
                    'dene:\n    yazdır mutlak("a")\nolmazsa:\n    yazdır "olmadı"\n',
                    'dene:\n    yazdır 5 / 0\nolmazsa:\n    yazdır "sıfıra bölünmez"\n',
                    'komut böl(a):\n    ver a / 0\ndene:\n    yazdır böl(4)\nolmazsa:\n    yazdır "olmadı"\n'):
            self.sessiz(kod)

    def test_sifira_bolme(self):
        self.tek("yazdır 5 / 0\n", 1, "TYD0322", "sıfıra")
        t = self.tek("a = 4\nyazdır a % 0\n", 2, "TYD0322", "% işaretinin")
        self.assertNotIn("/ işaretinin", t.metin())

    def test_sayinin_komutu_yok(self):
        self.tek("x = 5\nyazdır x.büyük()\n", 2, "TYD0306", "sayı", "yazıya(x).büyük()")

    def test_kendi_turu(self):
        kod = 'tür Araba:\n    marka: yazı\na = Araba("x")\nyazdır {}\n'
        t = self.tek(kod.format("a.boy"), 4, "TYD0306", 'Araba türünde "boy" diye bir şey yok', "marka")
        self.assertEqual(t.oneriler, [])
        self.tek(kod.format("uzunluk(a)"), 4, "TYD0321", "Araba")
        self.dokunmaz(kod.format("a.boy"), "marka")

    def test_iletide_yerlesik_denmez(self):
        t = self.tek("yazdır uzunluk + 1\n", 1, "TYD0301", "komut ile sayı", "uzunluk(...)")
        self.assertNotIn("yerleşik", t.metin())


class HazirKomutAdliDeger(Ortak):
    def test_buyuk_harfli_baslangic(self):
        kod = "Toplam = 0\nliste(4, 5) içindeki her s için:\n    toplam = toplam + s\nyazdır toplam\n"
        self.tek(kod, 1, "TYD0165", '"Toplam"', "toplam")
        self.duzelir(kod, kod.replace("Toplam", "toplam"))
        kod = "En_büyük = 0\nliste(4, 5) içindeki her s için:\n    eğer s > en_büyük:\n        en_büyük = s\nyazdır en_büyük\n"
        t = denet(kod)
        self.assertEqual(len([x for x in t if x.onem == "hata"]), 1)
        self.assertIn("En_büyük", t[0].metin())
        self.duzelir(kod, kod.replace("En_büyük", "en_büyük"))

    def test_hic_baslangic_yok(self):
        self.tek("liste(4, 5) içindeki her s için:\n    toplam = toplam + s\nyazdır toplam\n", 2, "TYD0201", "toplam = 0")
        self.tek("komut f(l):\n    l içindeki her s için:\n        toplam = toplam + s\n    ver toplam\nyazdır f(liste(1))\n",
                 3, "TYD0201", "toplam = 0")

    def test_dogrular_sessiz(self):
        for kod in ("toplam = 0\nliste(4, 5) içindeki her s için:\n    toplam = toplam + s\nyazdır toplam\n",
                    "l = liste(4, 5)\nyazdır toplam(l)\n", "komut f():\n    yazdır toplam\ntoplam = 5\nf()\n",
                    "komut f(l):\n    t = toplam(l)\n    ver t\nyazdır f(liste(1))\n",
                    "aralık(1, 3) içindeki her i için:\n    eğer i > 1:\n        toplam = toplam + i\n    değilse:\n"
                    "        toplam = i\nyazdır toplam\n",
                    "komut f(toplam):\n    toplam = toplam + 1\n    ver toplam\nyazdır f(1)\n"):
            self.sessiz(kod)


class BaskaDilden(Ortak):
    def test_let(self):
        for satir in ("let sayac = 0;", "var sayac = 0;", "let sayac = 0", "const sayac = 0;", "int sayac = 0;"):
            t = self.tek(f"{satir}\nyazdır sayac\n", 1, "TYD0150", "sayac = 0")
            self.assertEqual(t.oneriler[0][1], "sayac = 0")

    def test_mainloop(self):
        t = self.tek("yazdır 1\nmainloop()\n", 2, "TYD0216", "gerekmez")
        self.assertNotIn("komut mainloop", t.metin())
        self.duzelir("yazdır 1\nmainloop()\n", "yazdır 1")
        self.tek("pack()\n", 1, "TYD0216", "kendiliğinden")
        self.tek('pencere "A":\n    düğme "x"\nkök.mainloop()\n', 3, "TYD0216")
        self.tek('kök = Tk()\npencere "A":\n    düğme "x"\n', 1, "TYD0216", 'pencere "')
        self.sessiz("komut pack():\n    yazdır 1\npack()\n")

    def test_pencere_adli_deger(self):
        """Pencereye pencere adı verilmiş: pencere = Tk(), pencere.mainloop()"""
        for satir, ne in (("pencere = Tk()", 'pencere "Başlık":'), ("pencere = tk.Tk()", 'pencere "Başlık":'),
                          ("pencere.mainloop()", "kendiliğinden"), ('pencere.title("Oyun")', 'pencere "Oyun":'),
                          ('pencere.geometry("300x200")', "genişlik 300")):
            t = denet(f'pencere "A":\n    yazı "x"\n{satir}\n')
            self.assertEqual([x.satir for x in t], [3], satir)
            self.assertIn("gerekmez", t[0].metin(), satir)
            self.assertIn(ne, t[0].metin())
        self.assertNotIn("gerekmez", denet("pencere = 5\n")[0].metin())

    def test_pencerenin_icinde(self):
        t = self.tek('pencere "A":\n    yazı "x"\n    pack()\n', 3, "TYD0216", "kendiliğinden")
        self.assertNotIn("diye bir ekran öğesi", t.metin())
        self.tek('etiket = Label("a")\n', 1, "TYD0216", 'yazı "Merhaba"')
        self.tek('d = Button("a")\n', 1, "TYD0216", 'düğme "Tamam":')


class ListeyeSayiEklemek(Ortak):
    def test_secmez_anlatir(self):
        kod = "sayılar = liste(4, 9)\nyazdır sayılar + 1\n"
        self.tek(kod, 2, "TYD0301", "sayılar.ekle(1)", "sayılar içindeki her")
        self.dokunmaz(kod, "sayılar.ekle(1)", "sayılar içindeki her")


class IkiNoktasiEksikDongu(Ortak):
    def test_alttaki_de_yanlis(self):
        t = denet('n = 7\naralık(1, 10) içindeki her i için\n    yazdır n "x" i\n')
        self.assertEqual([x.satir for x in t], [2, 3])
        self.assertEqual(t[0].kod, "TYD0107")
        self.assertIn(": eksik", t[0].metin())
        self.assertIn('n, "x", i', str(t[1].oneriler) + t[1].metin())
        t = denet('n = 7\neğer n > 3\n    yazdır n "x" n\n')
        self.assertEqual([x.kod for x in t][:1], ["TYD0107"])
        self.assertIn(": eksik", t[0].metin())


class AralikCikarma(Ortak):
    def test_not(self):
        t = self.tek("aralık(1-10) içindeki her i için:\n    yazdır i\n", 1, "TYD0933", "aralık(1, 10)")
        self.assertEqual(t.onem, "bilgi")
        self.sessiz("aralık(10 - 1) içindeki her i için:\n    yazdır i\n")
        self.sessiz("n = 4\naralık(n - 10) içindeki her i için:\n    yazdır i\n")


class UzunDongu(Ortak):
    P = 'n = 0\n{}pencere "P":\n    yazı "{{n}}"\n    düğme "x":\n        tıklanınca:\n{}'

    def test_not(self):
        for ust, ic in (("", "            50000000 kez tekrarla:\n                n = n + 1\n"),
                        ("", "            aralık(1, 2000000) içindeki her i için:\n                n = n + i\n"),
                        ("", "            2000 kez tekrarla:\n                1000 kez tekrarla:\n                    n = n + 1\n"),
                        ("komut say():\n    3000000 kez tekrarla:\n        n = n + 1\n", "            say()\n")):
            kod = self.P.format(ust, ic)
            t = denet(kod)
            self.assertEqual([(x.kod, x.onem) for x in t], [("TYD0932", "bilgi")], kod)
            self.assertIn("sırada bekler", t[0].metin())

    def test_sessiz(self):
        self.sessiz(self.P.format("", "            1000 kez tekrarla:\n                n = n + 1\n"))
        self.sessiz(self.P.format("", "            1000000 kez tekrarla:\n                n = n + 1\n"
                                      "                eğer n > 5:\n                    dur\n"))
        self.sessiz("n = 0\n5000000 kez tekrarla:\n    n = n + 1\nyazdır n\n")


class IncelemedeBulunan(Ortak):
    """Karşı örneklerle yapılan incelemede bulunanlar"""
    TUR = "tür Tahta:\n    ad: yazı\nt = Tahta(\"a\")\n"

    def test_iki_harfli_ad_da_sorulur(self):
        kod = 'ad_soyad = "Ali Can"\ng = girdi("? ")\neğer g = ad:\n    yazdır "ok"\n'
        self.assertIn("ad_soyad", denet(kod)[0].metin())
        self.dokunmaz(kod, "ad_soyad")

    def test_kendi_turunun_komutu_silinmez(self):
        kod = self.TUR + "t.place(3)\n"
        self.tek(kod, 4, "TYD0306", "Tahta", "place")
        self.dokunmaz(kod)

    def test_bos_listenin_toplami(self):
        self.sessiz('l = liste("a")\nyazdır uzunluk(l)\nl = liste()\nyazdır toplam(l)\n')
        self.sessiz('l = liste()\nyazdır toplam(l)\nl.ekle("a")\nyazdır uzunluk(l)\n')
        self.tek('l = liste()\nl.ekle("a")\nyazdır toplam(l)\n', 3, "TYD0321")

    def test_hata_ver_ile_kesilen_dongu(self):
        ic = "            dene:\n                5000000 kez tekrarla:\n                    n = n + 1\n" \
             "                    eğer n > 4:\n                        hata_ver(\"dur\")\n            olmazsa:\n                n = 0\n"
        self.sessiz(UzunDongu.P.format("", ic))

    def test_ayni_adli_deger_bir_kez_soylenir(self):
        for kod, satir in (("l = liste(1, 2)\ntoplam = toplam(l)\nyazdır toplam\n", 2),
                           ("komut f(l):\n    toplam = toplam(l)\n    ver toplam / 2\nyazdır f(liste(1, 3))\n", 2)):
            self.tek(kod, satir, "TYD0219")

    def test_en_buyuk_baslangici(self):
        t = self.tek("l = liste(4, 5)\nl içindeki her s için:\n    eğer s > en_büyük:\n        en_büyük = s\nyazdır en_büyük\n",
                     3, "TYD0201", "başlangıç değeri", "döngüden önce", "ilk öğe")
        self.assertNotIn("Tanımı", t.metin())

    def test_iki_is_bir_satirda(self):
        for satir in ("let a = 5; let b = 6;", "a = 5; b = 6;"):
            t = denet(f"{satir}\nyazdır 1\n")
            self.assertEqual([x.satir for x in t], [1], satir)
            self.assertIn("Her iş kendi satırına", t[0].metin())
            self.assertEqual(t[0].oneriler, [])

    def test_girdi_notu_dogru_olsun(self):
        for soru in ("Devam mı? ", "En sevdiğin meyve? ", "Telefon numaran? "):
            self.sessiz(f'c = girdi("{soru}")\ns = 1\nyazdır c + s\n')
        self.tek('c = girdi("Kaç harf olsun? ")\nyazdır c + 1\n', 2, "TYD0931", "Toplamak istiyorsan")

    def test_bos_liste_ya_da_yazi_uydurulmaz(self):
        """Adı farklı yazılan değer için yeni bir boş değer açmak programı susturur ama düzeltmez."""
        for kod, ad in (('oyuncular = liste("Ela")\noyuncu.ekle("Naz")\nyazdır oyuncular\n', "oyuncular"),
                        ('alışveriş = liste("süt")\nsepet.ekle("ekmek")\nyazdır alışveriş\n', "alışveriş"),
                        ('notlar = sözlük("Ali": 5)\nnot_.koy("Ece", 4)\nyazdır notlar\n', "notlar"),
                        ('metin = ""\n3 kez tekrarla:\n    yazı_ = yazı_ + "*"\nyazdır metin\n', "metin"),
                        ('isim = "Ece"\npencere "P":\n    giriş ad\n    yazı "Merhaba {isim}"\n', "isim"),
                        ('kelime_gizli = "elma"\nt = "elma"\neğer t = gizli_kelime:\n    yazdır 1\n', "kelime_gizli")):
            r = duzelt(kod)
            self.assertEqual(r["kod"], kod)
            self.assertIn(ad, "".join(r["degisiklikler"]))

    def test_unutulan_baslangic_yine_konur(self):
        for kod, bas in (('l1.ekle("B")\nyazdır l1\n', "l1 = liste()"),
                         ('kızlar = liste("Ela")\nerkekler.ekle("Can")\nyazdır kızlar, erkekler\n', "erkekler = liste()"),
                         ('3 kez tekrarla:\n    y = y + "*"\nyazdır y\n', 'y = ""')):
            self.assertIn(bas, duzelt(kod)["kod"].split("\n"))

    def test_sifirdan_sayan_dongu_son_ogeyi_atlamaz(self):
        t = self.tek('l = liste("a", "b", "c")\naralık(0, 2) içindeki her i için:\n    yazdır l.öğe(i)\n', 2, "TYD0926")
        self.assertIn("aralık(1, uzunluk(l))", t.metin())

    def test_iki_sayi_sorusunun_toplami(self):
        kod = 'a = girdi("{}")\nb = girdi("{}")\nyazdır a + b\n'
        t = self.tek(kod.format("Birinci sayı: ", "İkinci sayı: "), 3, "TYD0931", "1. satırda", "2. satırda")
        self.assertIn("b = sayıya(", t.metin())
        for x, z in (("Adın: ", "Soyadın: "), ("Birinci sayı: ", "Adın: "), ("Kelime: ", "Harf: ")):
            self.sessiz(kod.format(x, z))

    def test_kucuk_iletiler(self):
        self.tek("x = 5\nyazdır x.uzunluk\n", 2, "TYD0306", "uzunluk(yazıya(x))")
        self.assertEqual(self.tek("yazdır rastgele(liste(1, 2))\n", 1, "TYD0303").oneriler, [])
        self.dokunmaz("kullan matematik\nyazdır matematik + 1\n", "Kitaplığın kendisiyle")


if __name__ == "__main__":
    unittest.main()
