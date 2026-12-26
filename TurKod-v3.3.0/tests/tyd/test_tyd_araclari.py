"""TYD kod araçları: otomatik tamamlama, Tanıma Git, Adı Değiştir, üzerine gelince açıklama.

Araçlar çekirdek (IdeCore) üzerinden çağrılır: .tyd dosyasında / dil="tyd" iken TYD'ye
göre çalışır, TürKod (.trpy) davranışı değişmez.
"""
import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide import tyd_araclari as T  # noqa: E402
with contextlib.redirect_stdout(io.StringIO()):
    from turkod_ide.ide_core import IDECore  # noqa: E402

KOD = '''-- iki sayıyı toplar
komut topla(a: sayı, b = 2):
    sonuç = a + b
    ver sonuç

tür Kedi:
    ad: yazı
    yaş: sayı = 1
    komut miyav():
        yazdır bu.ad

notlar = liste(1, 2)
k = Kedi("Tekir")
yazdır k.ad, topla(1, b: 3)
s = "abc"
sabit EN_ÇOK = 10
hesapla ikiKat = EN_ÇOK * 2
'''


def kelimeler(sonuc):
    return [o["kelime"] for o in sonuc["oneriler"]]


def satir_sutun(kod, parca, kacinci=0):
    """parçanın kodda kaçıncı geçtiği yerin (satır, sütun)'u; 1 tabanlı."""
    i = -1
    for _ in range(kacinci + 1):
        i = kod.index(parca, i + 1)
    satir = kod.count("\n", 0, i) + 1
    return satir, i - (kod.rfind("\n", 0, i) + 1) + 1


class Cekirdek:
    _core = None

    @classmethod
    def core(cls):
        if cls._core is None:
            with contextlib.redirect_stdout(io.StringIO()):
                cls._core = IDECore()
        return cls._core


class Tamamlama(unittest.TestCase):
    def nokta(self, ifade, kod=KOD, kelime=""):
        """Kodun sonuna 'ifade.kelime' yazılmış gibi nokta sonrası öneriler."""
        satirlar = kod.rstrip("\n").split("\n")
        tam = kod + ifade + "." + kelime + "\n"
        return kelimeler(Cekirdek.core().tamamlama_onerileri(
            kelime, tam, ifade + ".", dil="tyd", satir=len(satirlar) + 1))

    def test_ile_den_sonra_ogenin_ayarlari(self):
        def oner(once, kelime=""):
            kod = f'ad = ""\npencere "P":\n    yazı "a"\n{once}{kelime}\n'
            return kelimeler(Cekirdek.core().tamamlama_onerileri(kelime, kod, once, dil="tyd", satir=4))
        for ad in ("kalın", "renk", "boyut", "arka"):
            self.assertIn(ad, oner('    yazı "x" ile '))
        self.assertEqual(oner('    yazı "biri, ile kalın" ile ', "ka"), ["kalın"])
        self.assertEqual(oner('    yazı "x" ile boyut 20, kalın, ', "bo"), [])       # boyut yazılmış
        self.assertEqual(oner("    giriş ad ile ", "ip"), ["ipucu"])
        self.assertEqual(oner('    düğme "Ekle" ile renk mavi, ', "kö"), ["köşe"])
        self.assertNotIn("kalın", oner("    kutu ile "))
        self.assertEqual(oner('pencere "P" ile ', "ge"), ["genişlik"])
        self.assertEqual(oner("tema canlı ile ", "vu"), ["vurgu"])
        for once in ('    yazı "x ile ', '    yazı "x" ile boyut ', '    yazdır "x" ile ', "    -- yazı ile "):
            self.assertNotIn("kalın", oner(once, "ka"), once)

    def test_liste_uyeleri(self):
        oneriler = self.nokta("notlar")
        for ad in ("ekle", "süz", "dönüştür", "sırala", "içerir"):
            self.assertIn(ad, oneriler)
        self.assertNotIn("büyük", oneriler)

    def test_yazi_uyeleri(self):
        oneriler = self.nokta("s")
        self.assertIn("büyük", oneriler)
        self.assertIn("böl", oneriler)
        self.assertNotIn("ekle", oneriler)

    def test_cagri_sonucunun_uyeleri(self):
        self.assertIn("büyük", self.nokta('"a b".böl(" ").birleştir("-")'))
        self.assertIn("süz", self.nokta("notlar.süz(topla)"))

    def test_kendi_turunun_alanlari_ve_komutlari(self):
        oneriler = self.nokta("k")
        self.assertEqual(oneriler, ["ad", "yaş", "miyav"])
        self.assertEqual(self.nokta("k", kelime="m"), ["miyav"])

    def test_listeden_gelen_nesnede_kendi_turunun_uyeleri(self):
        kod = ("tür Kedi:\n    ad: yazı\n    can: sayı\nkediler = liste(Kedi(\"Tekir\", 9))\n"
               "kediler içindeki her kedi için:\n    yazdır kedi.\n")
        r = Cekirdek.core().tamamlama_onerileri("", kod, once="    yazdır kedi.", satir=6, dil="tyd")
        self.assertEqual(kelimeler(r)[:2], ["ad", "can"])

    def test_bu_turun_komutunda(self):
        kod = KOD.replace("        yazdır bu.ad", "        yazdır bu.")
        satir = kod.split("\n").index("        yazdır bu.") + 1
        r = Cekirdek.core().tamamlama_onerileri("", kod, "        yazdır bu.", dil="tyd",
                                                satir=satir)
        self.assertEqual(kelimeler(r), ["ad", "yaş", "miyav"])

    def test_komutun_girdisinin_turu(self):
        kod = "komut f(ad: yazı, l: liste):\n    ad.\n"
        r = Cekirdek.core().tamamlama_onerileri("", kod, "    ad.", dil="tyd", satir=2)
        self.assertIn("büyük", kelimeler(r))

    def test_kullan_kitapligi_uyeleri(self):
        kod = "kullan dosya\nkullan tarih olarak t\n"
        self.assertIn("oku", self.nokta("dosya", kod))
        self.assertIn("yaz", self.nokta("dosya", kod))
        self.assertIn("şimdi", self.nokta("t", kod))
        # tarih.şimdi() bir zaman verir: zamanın özellikleri
        self.assertIn("yıl", self.nokta("t.şimdi()", kod))

    def test_kullan_tyd_dosyasi_uyeleri(self):
        dizin = tempfile.mkdtemp(prefix="tyd_arac_")
        try:
            with open(os.path.join(dizin, "araclar.tyd"), "w", encoding="utf-8") as f:
                f.write("komut kare(x):\n    ver x * x\n\n_gizli = 1\nPI = 3.14\n")
            kod = 'kullan "araclar.tyd"\nyazdır araclar.\n'
            r = Cekirdek.core().tamamlama_onerileri(
                "", kod, "yazdır araclar.", dosya=os.path.join(dizin, "ana.tyd"), satir=2)
            self.assertEqual(sorted(kelimeler(r)), ["PI", "kare"])
            # Tanıma Git: başka dosyadaki tanım
            kod2 = 'kullan "araclar.tyd"\nyazdır araclar.kare(3)\n'
            s, c = satir_sutun(kod2, "kare")
            t = Cekirdek.core().tanim_bul(kod2, "kare", os.path.join(dizin, "ana.tyd"),
                                          satir=s, sutun=c)
            self.assertTrue(t["ok"])
            self.assertEqual((t["satir"], os.path.basename(t["yol"])), (1, "araclar.tyd"))
            # kullan satırındaki dosya adı: dosyayı açar
            s, c = satir_sutun(kod2, '"araclar')
            t = Cekirdek.core().tanim_bul(kod2, "araclar", os.path.join(dizin, "ana.tyd"),
                                          satir=s, sutun=c + 2)
            self.assertEqual((t["satir"], os.path.basename(t["yol"])), (1, "araclar.tyd"))
            # açıklama da o dosyadan
            s, c = satir_sutun(kod2, "kare")
            a = Cekirdek.core().kelime_aciklamasi("kare", kod2, dil="tyd",
                                                  dosya=os.path.join(dizin, "ana.tyd"),
                                                  satir=s, sutun=c)
            self.assertEqual(a["baslik"], "komut kare(x) → sayı")
            self.assertIn("araclar.tyd", a["aciklama"])
        finally:
            shutil.rmtree(dizin, ignore_errors=True)

    def test_kopru_uyeleri(self):
        kod = 'kullan python "math" olarak m\n'
        oneriler = self.nokta("m", kod)
        self.assertTrue(oneriler, "Python kapısının köprüsü üye önermeli")

    def test_adlar_ve_anahtar_sozcukler(self):
        core = Cekirdek.core()
        r = kelimeler(core.tamamlama_onerileri("to", KOD + "to\n", "", dil="tyd", satir=18))
        self.assertEqual(r[0], "topla")
        self.assertIn("toplam", r)
        r = kelimeler(core.tamamlama_onerileri("Ke", KOD + "Ke\n", "", dil="tyd", satir=18))
        self.assertIn("Kedi", r)
        r = kelimeler(core.tamamlama_onerileri("EN", KOD + "EN\n", "", dil="tyd", satir=18))
        self.assertIn("EN_ÇOK", r)
        r = kelimeler(core.tamamlama_onerileri("ik", KOD + "ik\n", "", dil="tyd", satir=18))
        self.assertIn("ikiKat", r)
        r = kelimeler(core.tamamlama_onerileri("ya", KOD + "ya\n", "", dil="tyd", satir=18))
        self.assertIn("yazdır", r)

    def test_ascii_yazim_onerilmez(self):
        r = Cekirdek.core().tamamlama_onerileri("eg", "eg\n", "", dil="tyd", satir=1)
        self.assertIn("eğer", kelimeler(r))
        self.assertNotIn("eger", kelimeler(r))
        r = Cekirdek.core().tamamlama_onerileri("deg", "deg\n", "", dil="tyd", satir=1)
        self.assertIn("değilse", kelimeler(r))
        self.assertFalse([k for k in kelimeler(r) if k.isascii()])

    def test_komutun_icindeki_yerel_adlar(self):
        kod = KOD.replace("    ver sonuç", "    ver so")
        r = Cekirdek.core().tamamlama_onerileri("so", kod, "    ver ", dil="tyd", satir=4)
        self.assertEqual(kelimeler(r)[0], "sonuç")
        # komutun dışında yerel ad önerilmez
        r = Cekirdek.core().tamamlama_onerileri("so", KOD + "so\n", "", dil="tyd", satir=18)
        self.assertNotIn("sonuç", kelimeler(r))
        # girdiler komutun içinde önerilir
        kod = "komut f(sayaç, adım):\n    yazdır sa\n"
        r = Cekirdek.core().tamamlama_onerileri("sa", kod, "    yazdır ", dil="tyd", satir=2)
        self.assertIn("sayaç", kelimeler(r))

    def test_sablonlar_satir_basinda(self):
        r = Cekirdek.core().tamamlama_onerileri("eğ", "eğ\n", "", dil="tyd", satir=1)
        self.assertTrue(any(o.get("sablon") for o in r["oneriler"]))
        r = Cekirdek.core().tamamlama_onerileri("eğ", "x = eğ\n", "x = ", dil="tyd", satir=1)
        self.assertFalse(any(o.get("sablon") for o in r["oneriler"]))

    def test_kullan_sonrasi_kitapliklar(self):
        r = Cekirdek.core().tamamlama_onerileri("do", "kullan do\n", "kullan ", dil="tyd", satir=1)
        self.assertEqual(kelimeler(r), ["dosya"])

    def test_hatali_kodda_onerir(self):
        kod = "x = 5\nkomut f(a:\n    ver a\nsayaç = 1\nsa\n"
        r = Cekirdek.core().tamamlama_onerileri("sa", kod, "", dil="tyd", satir=5)
        self.assertIn("sayaç", kelimeler(r))

    def test_yarim_kodda_cokmez(self):
        core = Cekirdek.core()
        for yarim in ["komut f(", "x = ", "eğer x >", "tür A:\n  ", 'yazdır "{', "k.",
                      ")))(", "her", "dene:\n", "pencere \"a\":\n    düğme", "\t\t.", "\n.\n"]:
            kod = KOD + yarim
            satir = kod.count("\n") + 1
            core.tamamlama_onerileri("ab", kod, "", dil="tyd", satir=satir)
            core.tamamlama_onerileri("", kod, yarim.split("\n")[-1] + ".", dil="tyd", satir=satir)
            core.kelime_aciklamasi("k", kod, dil="tyd", satir=satir, sutun=1)
            core.tanim_bul(kod, "k", "x.tyd", satir=satir, sutun=1)
            core.ad_degistir(kod, "k", "kk", satir=13, sutun=1, dil="tyd")

    def test_turkod_degismedi(self):
        core = Cekirdek.core()
        r = core.tamamlama_onerileri("ya", "ya")
        self.assertIn("yazdır", kelimeler(r))
        r = core.tamamlama_onerileri("", "liste_ = [1]\n", "liste_.")
        self.assertIn("sona_ekle", kelimeler(r))


class TanimaGit(unittest.TestCase):
    def git(self, parca, kacinci=0, ad=None, kod=KOD):
        s, c = satir_sutun(kod, parca, kacinci)
        r = Cekirdek.core().tanim_bul(kod, ad or parca, "a.tyd", satir=s, sutun=c)
        return (r["satir"], r["sutun"]) if r.get("ok") else None

    def test_komut_tur_deger(self):
        self.assertEqual(self.git("topla(1", ad="topla"), satir_sutun(KOD, "topla("))
        self.assertEqual(self.git("Kedi", 1), satir_sutun(KOD, "Kedi"))
        self.assertEqual(self.git("notlar", 0), satir_sutun(KOD, "notlar"))
        self.assertEqual(self.git("EN_ÇOK", 1), satir_sutun(KOD, "EN_ÇOK"))

    def test_alan_ve_turun_komutu(self):
        self.assertEqual(self.git("ad", 2), satir_sutun(KOD, "ad: yazı"))   # k.ad
        self.assertEqual(self.git("ad", 1), satir_sutun(KOD, "ad: yazı"))   # bu.ad
        kod = KOD + "k.miyav()\n"
        self.assertEqual(self.git("miyav", 1, kod=kod), satir_sutun(kod, "miyav"))

    def test_listeden_gelen_nesnenin_alani(self):
        kod = AdiDegistir.LISTEDE
        s, c = satir_sutun(kod, "can\n    kedi")
        r = Cekirdek.core().tanim_bul(kod, "can", dil="tyd", satir=s, sutun=c)
        self.assertEqual((r["ok"], r.get("satir")), (True, 3), r)

    def test_girdi_ve_adli_girdi(self):
        self.assertEqual(self.git("b", 1, ad="b"), satir_sutun(KOD, "b = 2"))   # a + b
        self.assertEqual(self.git("b: 3", ad="b"), satir_sutun(KOD, "b = 2"))
        self.assertEqual(self.git("sonuç", 1), satir_sutun(KOD, "sonuç"))

    def test_ada_gore(self):
        r = Cekirdek.core().tanim_bul(KOD, "topla", "a.tyd")
        self.assertEqual((r["satir"], r["sutun"]), satir_sutun(KOD, "topla("))

    def test_yerlesik_ve_bilinmeyen(self):
        r = Cekirdek.core().tanim_bul(KOD, "liste", "a.tyd")
        self.assertFalse(r["ok"])
        self.assertIn("hazır", r["hata"])
        r = Cekirdek.core().tanim_bul(KOD, "yokböyle", "a.tyd")
        self.assertFalse(r["ok"])


class AdiDegistir(unittest.TestCase):
    def degistir(self, parca, yeni, kacinci=0, kod=KOD, eski=None):
        s, c = satir_sutun(kod, parca, kacinci)
        return Cekirdek.core().ad_degistir(kod, eski or parca, yeni, s, c, dil="tyd")

    def test_komut_ve_cagrilari(self):
        r = self.degistir("topla(a", "ekle_topla", eski="topla")
        self.assertTrue(r["ok"])
        self.assertEqual(r["sayi"], 2)
        self.assertIn("komut ekle_topla(", r["kod"])
        self.assertIn("ekle_topla(1, b: 3)", r["kod"])

    def test_girdi_adli_girdiyle(self):
        r = self.degistir("b = 2", "ikinci", eski="b")
        self.assertEqual(r["sayi"], 3)
        self.assertIn("ikinci = 2", r["kod"])
        self.assertIn("a + ikinci", r["kod"])
        self.assertIn("topla(1, ikinci: 3)", r["kod"])

    def test_alan_her_yerde(self):
        r = self.degistir("ad: yazı", "isim", eski="ad")
        self.assertEqual(r["sayi"], 3)
        self.assertIn("    isim: yazı", r["kod"])
        self.assertIn("bu.isim", r["kod"])
        self.assertIn("k.isim", r["kod"])

    LISTEDE = ("tür Kedi:\n    ad: yazı\n    can: sayı\n\nkediler = liste(Kedi(\"Tekir\", 9))\n"
               "kediler içindeki her kedi için:\n    yazdır kedi.can\n    kedi.can = kedi.can - 1\n"
               "yazdır kediler.ilk().can\n")

    def test_listeden_gelen_nesnenin_alani(self):
        """Nesnenin türü bilinmese de alan yalnızca bir türde varsa her yerde değişir."""
        for parca, eski in (("can: sayı", "can"), ("can\n    kedi", "can")):
            r = self.degistir(parca, "sağlık", kod=self.LISTEDE, eski=eski)
            self.assertTrue(r["ok"], r)
            self.assertEqual(r["kod"], self.LISTEDE.replace("can", "sağlık"))
            self.assertEqual(r["sayi"], 5)

    def test_baska_dosya_kullanan_programda_da_alan_bulunur(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        yol = os.path.join(d, "ana.tyd")
        komutlu = self.LISTEDE + "komut besle(k):\n    k.can = k.can + 1\nbesle(kediler.ilk())\n"

        def yaz(metin):
            with open(os.path.join(d, "arac.tyd"), "w", encoding="utf-8") as f:
                f.write(metin)
        yaz("tür Araba:\n    hız: sayı\n\nkomut kat(x):\n    ver x * 2\n")
        core = Cekirdek.core()
        for govde in (self.LISTEDE, komutlu):
            kod = 'kullan "arac.tyd" olarak arac\n' + govde
            s, c = satir_sutun(kod, "can\n    kedi")
            r = core.tanim_bul(kod, "can", yol, satir=s, sutun=c)
            self.assertEqual((r.get("satir"), r.get("sutun")), satir_sutun(kod, "can: sayı"), r)
            r = core.ad_degistir(kod, "can", "sağlık", s, c, dosya=yol)
            self.assertEqual(r.get("kod"), kod.replace("can", "sağlık"), r)
        # Akışta türü kesin bilinen nesne: dosya kaydedilmemiş, arac.tyd okunamıyor olsa da.
        kod = 'kullan "arac.tyd" olarak arac\n' + self.LISTEDE
        s, c = satir_sutun(kod, "can\n    kedi")
        self.assertEqual(core.ad_degistir(kod, "can", "sağlık", s, c, dil="tyd").get("kod"), kod.replace("can", "sağlık"))
        # O dosyada da .can geçiyor: k onun nesnesi olabilir, emin olunmadan dokunulmaz.
        for metin in ("tür Araba:\n    can: sayı\n", "komut iyileştir(k):\n    k.can = 9\n"):
            yaz(metin + "-- ikinci\n" * len(metin))
            os.utime(os.path.join(d, "arac.tyd"), (len(metin), len(metin)))
            r = core.ad_degistir('kullan "arac.tyd" olarak arac\n' + komutlu, "can", "sağlık", s, c, dosya=yol)
            self.assertFalse(r["ok"], r)

    def test_alan_hangi_turun_belli_degilse_dokunulmaz(self):
        """Yarım ad değiştirme programı bozar: emin olunmayan yer varsa hiçbir şey değişmez."""
        iki_tur = ("tür Kuş:\n    can: sayı\n" + self.LISTEDE)
        r = self.degistir("can: sayı", "sağlık", kod=iki_tur, eski="can")
        self.assertFalse(r["ok"])
        self.assertIn("9. satır", r["hata"])
        self.assertIn("Kuş", r["hata"])
        self.assertIn("Kedi", r["hata"])
        # Veritabanından gelen satırın alanı da aynı adı taşıyabilir.
        veri = ("kullan veritabanı\nd = veritabanı.aç(\"a.db\")\ntür Kedi:\n    ad: yazı\n"
                "d.sorgula(\"select ad from k\") içindeki her s için:\n    yazdır s.ad\n")
        r = self.degistir("ad: yazı", "isim", kod=veri, eski="ad")
        self.assertFalse(r["ok"])
        self.assertIn("6. satır", r["hata"])
        # Hazır komutla aynı adlı alan: l.ilk listenin komutu da olabilir.
        hazir = "tür Çift:\n    ilk: sayı\nkomut f(l):\n    ver l.ilk\nyazdır f(Çift(3))\n"
        r = self.degistir("ilk: sayı", "birinci", kod=hazir, eski="ilk")
        self.assertFalse(r["ok"])

    def test_yazinin_icindeki_deger(self):
        kod = 'ad = "Ece"\nyazdır "Merhaba {ad}!"\n-- ad burada değişmez\nyazdır "ad"\n'
        r = self.degistir("ad", "isim", kod=kod)
        self.assertEqual(r["kod"], 'isim = "Ece"\nyazdır "Merhaba {isim}!"\n'
                                   '-- ad burada değişmez\nyazdır "ad"\n')

    def test_yerel_ad_yalnizca_kendi_komutunda(self):
        kod = "komut f():\n    x = 1\n    ver x\n\nkomut g():\n    x = 2\n    ver x\n"
        r = self.degistir("x", "y", kacinci=0, kod=kod)
        self.assertEqual(r["kod"], "komut f():\n    y = 1\n    ver y\n\n"
                                   "komut g():\n    x = 2\n    ver x\n")

    def test_program_degeri_komutta_da(self):
        kod = "puan = 0\nkomut artır():\n    puan = puan + 1\n"
        r = self.degistir("puan", "skor", kod=kod)
        self.assertEqual(r["sayi"], 3)

    def test_gecersiz_ve_yasak_adlar(self):
        for yeni, parca in (("eğer", "anahtar"), ("eger", "anahtar"), ("uzunluk", "hazır"),
                            ("1x", "geçerli"), ("a b", "geçerli")):
            r = self.degistir("topla(a", yeni, eski="topla")
            self.assertFalse(r["ok"], yeni)
            self.assertIn(parca, r["hata"])
        r = self.degistir("topla(a", "notlar", eski="topla")
        self.assertFalse(r["ok"])
        self.assertIn("zaten", r["hata"])
        r = self.degistir("liste", "dizi")
        self.assertFalse(r["ok"])

    def test_turkod_degismedi(self):
        r = Cekirdek.core().ad_degistir("x = 1\nyazdır(x)\n", "x", "y")
        self.assertEqual(r["kod"], "y = 1\nyazdır(y)\n")


class Aciklama(unittest.TestCase):
    def ac(self, parca, kacinci=0, kod=KOD, kelime=None):
        s, c = satir_sutun(kod, parca, kacinci)
        return Cekirdek.core().kelime_aciklamasi(kelime or parca, kod, dil="tyd",
                                                 satir=s, sutun=c)

    def test_komut_imzasi_ve_notu(self):
        a = self.ac("topla(a", kelime="topla")
        self.assertEqual(a["baslik"], "komut topla(a: sayı, b = 2)")
        self.assertIn("iki sayıyı toplar", a["aciklama"])

    def test_degiskenin_turu(self):
        self.assertEqual(self.ac("notlar")["baslik"], "notlar: liste")
        self.assertEqual(self.ac("k.ad", kelime="k")["baslik"], "k: Kedi")
        self.assertEqual(self.ac("s =", kelime="s")["baslik"], "s: yazı")
        self.assertEqual(self.ac("EN_ÇOK")["baslik"], "sabit EN_ÇOK: sayı")
        self.assertTrue(self.ac("ikiKat")["baslik"].startswith("hesapla ikiKat"))

    def test_tur_alan_girdi(self):
        a = self.ac("Kedi", 1)
        self.assertEqual(a["baslik"], "tür Kedi")
        self.assertIn("ad: yazı", a["aciklama"])
        self.assertIn("miyav()", a["aciklama"])
        self.assertEqual(self.ac("ad", 2, kelime="ad")["baslik"], "Kedi.ad: yazı")
        a = self.ac("a + b", kelime="a")
        self.assertEqual(a["baslik"], "a: sayı")
        self.assertIn("topla", a["aciklama"])

    def test_yerlesik_ve_yontem(self):
        a = self.ac("liste", kelime="liste")
        self.assertIn("liste(", a["baslik"])
        kod = KOD + "notlar.ekle(3)\n"
        a = self.ac("ekle", kod=kod)
        self.assertEqual(a["baslik"], "liste.ekle(öğe)")
        self.assertIn("sonuna", a["aciklama"])

    def test_anahtar_sozcuk_ascii_de(self):
        a = self.ac("eger", kod="eger 1 > 0:\n    yazdır 1\n")
        self.assertEqual(a["baslik"], "eğer")
        a = self.ac("komut")
        self.assertIn("komut tanımlar", a["aciklama"])

    def test_not_ve_yazi_icinde_aciklama_yok(self):
        kod = '-- topla burada\nyazdır "topla"\n'
        self.assertIsNone(self.ac("topla", kod=kod)["baslik"])
        self.assertIsNone(self.ac("topla", 1, kod=kod)["baslik"])

    def test_konumsuz(self):
        a = Cekirdek.core().kelime_aciklamasi("topla", KOD, dil="tyd")
        self.assertEqual(a["baslik"], "komut topla(a: sayı, b = 2)")
        a = Cekirdek.core().kelime_aciklamasi("uzunluk", "", dil="tyd")
        self.assertIn("uzunluk", a["baslik"])

    def test_turkod_degismedi(self):
        a = Cekirdek.core().kelime_aciklamasi("yazdır", "")
        self.assertIn("Python", a["baslik"])

    def test_matematik_uyeleri(self):
        kod = "kullan matematik\nx = matematik.karekök(16)\ny = matematik.pi\nz = matematik.açı(0, 0, 1, 1)\n"
        a = self.ac("karekök", kod=kod)
        self.assertEqual(a["baslik"], "matematik.karekök(…) → sayı")
        self.assertIn("16) → 4", a["aciklama"])
        a = self.ac("pi", kod=kod)                      # değer: çağrılmaz
        self.assertEqual(a["baslik"], "matematik.pi: sayı")
        self.assertIn("3.14", a["aciklama"])
        self.assertIn("aşağı 90", self.ac("açı", kod=kod)["aciklama"])
        # her üyenin kendi açıklaması var
        self.assertEqual(set(T.KITAPLIK_ACIKLAMALARI["matematik"]),
                         set(T.ALAN.ALANLAR["matematik"]["uyeler"]))

    def test_zamanlayici(self):
        kod = 'n = 0\npencere "A":\n    yazı n\n    her 1 saniyede:\n        n = n + 1\n' \
              '    3 saniye sonra:\n        n = 0\n'
        a = self.ac("saniyede", kod=kod)
        self.assertEqual(a["baslik"], "her … saniyede:")
        self.assertIn("tekrar", a["aciklama"])
        a = self.ac("sonra", kod=kod)
        self.assertEqual(a["baslik"], "… saniye sonra:")
        self.assertIn("bir kez", a["aciklama"])
        self.assertIn("saniyede", self.ac("her", kod=kod)["aciklama"])


class ZamanlayiciSablonu(unittest.TestCase):
    def sablonlar(self, kod, satir, once="    "):
        r = Cekirdek.core().tamamlama_onerileri("he", kod, once, dil="tyd", satir=satir)
        return {o["kelime"]: o["sablon"] for o in r["oneriler"] if o.get("sablon")}

    def test_yalnizca_pencerede(self):
        kod = 'n = 0\npencere "A":\n    yazı n\n    he\n'
        s = self.sablonlar(kod, 4)
        self.assertEqual(s.get("her … saniyede:"), "her $0 saniyede:\n\t")
        self.assertIn("… içindeki her … için:", s)
        # pencerenin dışında zamanlayıcı önerilmez
        self.assertNotIn("her … saniyede:", self.sablonlar("n = 0\nhe\n", 2, ""))

    def test_saniye_sonra(self):
        kod = 'n = 0\npencere "A":\n    yazı n\n    son\n'
        r = Cekirdek.core().tamamlama_onerileri("son", kod, "    ", dil="tyd", satir=4)
        s = {o["kelime"]: o["sablon"] for o in r["oneriler"] if o.get("sablon")}
        self.assertEqual(s.get("… saniye sonra:"), "$0 saniye sonra:\n\t")


class YardimcilarTest(unittest.TestCase):
    def test_alici_ifadesi(self):
        self.assertEqual(T._alici_ifadesi("yazdır notlar.süz(f)"), "notlar.süz(f)")
        self.assertEqual(T._alici_ifadesi('x = "a b".böl(" ")'), '"a b".böl(" ")')
        self.assertEqual(T._alici_ifadesi("    bu"), "bu")
        self.assertEqual(T._alici_ifadesi("f(a, k"), "k")


if __name__ == "__main__":
    unittest.main()
