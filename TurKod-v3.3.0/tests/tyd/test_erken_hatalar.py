"""Yanlışlar yazarken söylenir: eskiden ancak çalışırken ya da EXE / web / oyun / paket
üretilirken çıkan yanlışlar artık denetçide (program çalışmadan) çıkar; yalnızca belirli bir
hedefte geçersiz olanlar üretimde kalır ama satır numarasıyla söylenir."""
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
from turkod_ide.tyd import disa_aktar as DA  # noqa: E402
from turkod_ide.tyd.birlestir import BirlestirmeHatasi, birlestir  # noqa: E402
from turkod_ide.tyd.gdscript_uretici import gdscripte  # noqa: E402
from turkod_ide.tyd.teshis import ILETILER  # noqa: E402

YENI_KODLAR = {"TYD0206", "TYD0211", "TYD0212", "TYD0213", "TYD0214",
               "TYD0540", "TYD0541", "TYD0542"}


class Klasorlu(unittest.TestCase):
    def setUp(self):
        self.dizin = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dizin, ignore_errors=True)

    def yaz(self, ad, icerik):
        with open(os.path.join(self.dizin, ad), "w", encoding="utf-8") as f:
            f.write(icerik)

    def denetle(self, kod, dizin=True):
        return _cozumle_denetle(kod, self.dizin if dizin else None)

    def teshis(self, kod, kodu, dizin=True):
        """Verilen koddaki teşhisler (yalnızca istenen koddan)."""
        return [t for t in self.denetle(kod, dizin)[2] if t.kod == kodu]

    def konum(self, t):
        return (t.satir, t.sutun, t.bitis_satir, t.bitis_sutun)


# ---------------------------------------------------------------------- girdi()
class GirdiPenceredeVeOyunda(Klasorlu):
    def test_pencerede_girdi(self):
        kod = 'ad = girdi("Adın? ")\npencere "Selam":\n    yazı "Merhaba"\n'
        t = self.teshis(kod, "TYD0540")
        self.assertEqual(len(t), 1)
        self.assertEqual(self.konum(t[0]), (1, 6, 1, 11))
        self.assertEqual(t[0].onem, "hata")
        self.assertEqual(
            t[0].ileti, "Pencereli programda girdi() çalışmaz; pencerede soru sormak için yazı "
                        "kutusu kullan. Programın başına ad = \"\" yaz, pencereye giriş ad koy; "
                        "yazılanı bir düğmenin tıklanınca: bloğunda ad ile kullan.")

    def test_pencere_sonra_yazilsa_da(self):
        kod = ('ad = ""\npencere "Selam":\n    düğme "Sor":\n        tıklanınca:\n'
               '            yazdır sayıya(girdi("Kaç? "))\n')
        t = self.teshis(kod, "TYD0540")
        self.assertEqual([self.konum(x) for x in t], [(5, 27, 5, 32)])
        self.assertIn("giriş cevap", t[0].ileti)          # ad bilinmiyorsa örnek ad

    def test_oyunda_girdi(self):
        kod = "kullan oyun\nkomut her_kare(süre):\n    x = girdi()\n"
        t = self.teshis(kod, "TYD0541")
        self.assertEqual([self.konum(x) for x in t], [(3, 9, 3, 14)])
        self.assertEqual(t[0].ileti, "Oyunda girdi() çalışmaz; oyun klavyeyi tuş tuş okur. Bir "
                                     "tuşa basılıyor mu diye her_kare komutunda bak, ör. eğer "
                                     "oyun.tuş(\"boşluk\"):")
        self.assertEqual(self.teshis(kod, "TYD0540"), [])

    def test_penceresiz_programda_girdi_dogru(self):
        _a, bilgi, t = self.denetle('ad = girdi("Adın? ")\nyazdır "Merhaba " + ad\n')
        self.assertEqual([x for x in t if x.onem == "hata"], [])
        self.assertEqual(len(bilgi.girdiler), 1)              # web / paket üretimi için

    def test_web_sayfasi_girdi_uretimde_satirli(self):
        from turkod_ide.tyd_web import web_yap
        yol = os.path.join(self.dizin, "soru.tyd")
        self.yaz("soru.tyd", 'yazdır "Merhaba"\nad = girdi("Adın? ")\n')
        iletiler = []
        self.assertIsNone(web_yap(yol, {}, yaz=iletiler.append))
        self.assertIn("[HATA] 2. satırda: Web sayfasında girdi() çalışmaz", iletiler[-1])
        self.assertIn("pencere", iletiler[-1])

    def test_paket_girdi_uretimde_satirli(self):
        yol = os.path.join(self.dizin, "selam.tyd")
        self.yaz("selam.tyd", 'komut selamla():\n    ad = girdi("Adın? ")\n    ver "Merhaba " + ad\n')
        with self.assertRaises(DA.DisaAktarHatasi) as h:
            DA.kitapligi_hazirla(yol, "javascript")
        self.assertIn("2. satır: girdi() npm paketinde çalışmaz", str(h.exception))
        with self.assertRaises(DA.DisaAktarHatasi) as h:
            DA.kitapligi_hazirla(yol, "dart")
        self.assertIn("Dart paketinde", str(h.exception))
        DA.kitapligi_hazirla(yol, "python")                  # Python paketinde girdi çalışır


# ---------------------------------------------------------------------- oyunda arayüz
class OyundaArayuz(Klasorlu):
    def test_tema_stil_oge_denetimde(self):
        for kod, ne, satir in (("kullan oyun\ntema canlı\n", "tema", 2),
                               ("kullan oyun\nstil başlık:\n    boyut 20\n", "stil", 2),
                               ("kullan oyun\nöğe Kart(a):\n    yazı a\n", "öğe tanımı", 2)):
            agac, bilgi, t = self.denetle(kod)
            hata = [x for x in t if x.kod == "TYD0542"]
            self.assertEqual(len(hata), 1, kod)
            self.assertEqual(hata[0].satir, satir)
            self.assertTrue(hata[0].ileti.startswith(f"Oyunda {ne} kullanılamaz;"), hata[0].ileti)
            # Eskiden yalnızca oyun üretilirken çıkıyordu (üretici yine korur).
            with self.assertRaises(ValueError):
                gdscripte(agac, bilgi)

    def test_kitapliktaki_stil_oyunda(self):
        self.yaz("gorunum.tyd", "stil başlık:\n    boyut 20\nx = 1\n")
        t = self.teshis('kullan oyun\nkullan "gorunum.tyd"\n', "TYD0542")
        self.assertEqual([self.konum(x) for x in t], [(2, 8, 2, 21)])
        self.assertIn("\"gorunum.tyd\" kitaplığındaki stil", t[0].ileti)

    def test_oyunda_python_kitapligi(self):
        self.yaz("akilli.tyd", "kullan yapay_zekâ\nx = 1\n")
        kod = 'kullan oyun\nkullan "akilli.tyd"\n'
        agac, bilgi, t = self.denetle(kod)
        self.assertEqual([x.satir for x in t if x.kod == "TYD0518"], [2])
        with self.assertRaises(BirlestirmeHatasi) as h:       # eskiden yalnızca burada
            birlestir(agac, bilgi, "oyun")
        self.assertIn("2. satırda:", str(h.exception))
        self.assertIn("oyunda çalışmaz", str(h.exception))

    def test_oyunda_dogru_kitaplik(self):
        self.yaz("hesap.tyd", "komut iki_katı(x):\n    ver x * 2\n")
        _a, _b, t = self.denetle('kullan oyun\nkullan "hesap.tyd"\nyazdır hesap.iki_katı(2)\n')
        self.assertEqual([x for x in t if x.onem == "hata"], [])


# ---------------------------------------------------------------------- kitaplık
class Kitaplik(Klasorlu):
    KIT = "sayı_değeri = 1\nkomut topla(a, b):\n    ver a + b\n"

    def test_olmayan_ad(self):
        self.yaz("kit.tyd", self.KIT)
        kod = 'kullan "kit.tyd"\nyazdır kit.topla(1, 2)\nyazdır kit.toplaa(1, 2)\n'
        agac, bilgi, t = self.denetle(kod)
        hata = [x for x in t if x.kod == "TYD0213"]
        self.assertEqual([self.konum(x) for x in hata], [(3, 12, 3, 18)])
        self.assertEqual(hata[0].metin(), '3. satırda: "kit" kitaplığında "toplaa" diye bir şey '
                                          'yok. "topla" mu demek istediniz?')
        self.assertEqual(hata[0].oneriler[0][1], "topla")
        with self.assertRaises(BirlestirmeHatasi) as h:       # eskiden yalnızca burada
            birlestir(agac, bilgi, "exe")
        self.assertTrue(str(h.exception).startswith("3. satırda:"), str(h.exception))

    def test_olmayan_ada_deger_vermek(self):
        self.yaz("kit.tyd", self.KIT)
        t = self.teshis('kullan "kit.tyd"\nkit.sayı_değeri = 3\nkit.yok = 3\n', "TYD0213")
        self.assertEqual([x.satir for x in t], [3])

    def test_tek_basina(self):
        self.yaz("kit.tyd", self.KIT)
        agac, bilgi, t = self.denetle('kullan "kit.tyd"\nyazdır kit\n')
        hata = [x for x in t if x.kod == "TYD0214"]
        self.assertEqual([self.konum(x) for x in hata], [(2, 8, 2, 11)])
        self.assertEqual(hata[0].ileti, '"kit" bir kitaplık; tek başına kullanılamaz. '
                                        'İçindekileri adıyla kullan: kit.komutun_adı(...)')
        with self.assertRaises(BirlestirmeHatasi):
            birlestir(agac, bilgi, "ara")

    def test_tek_basina_klasorsuz_da(self):
        self.assertEqual(len(self.teshis('kullan "kit.tyd"\nyazdır kit\n', "TYD0214",
                                         dizin=False)), 1)

    def test_kitapligin_hatasi(self):
        self.yaz("kit.tyd", "komut topla(a, b):\n    ver a + c\n")
        agac, bilgi, t = self.denetle('kullan "kit.tyd"\nyazdır kit.topla(1, 2)\n')
        hata = [x for x in t if x.kod == "TYD0211"]
        self.assertEqual([self.konum(x) for x in hata], [(1, 8, 1, 17)])
        self.assertEqual(hata[0].ileti, '"kit.tyd" kitaplığında bir yanlış var; önce onu düzelt. '
                                        '2. satırında: "c" adında bir şey bulamadım. '
                                        '"a" mu demek istediniz?')
        with self.assertRaises(BirlestirmeHatasi):
            birlestir(agac, bilgi, "exe")

    def test_kitaplikta_pencere(self):
        self.yaz("kit.tyd", 'x = 1\npencere "a":\n    yazı "b"\n')
        agac, bilgi, t = self.denetle('kullan "kit.tyd"\nyazdır kit.x\n')
        hata = [x for x in t if x.kod == "TYD0212"]
        self.assertEqual([self.konum(x) for x in hata], [(1, 8, 1, 17)])
        self.assertIn("(2. satırında)", hata[0].ileti)
        self.assertIn("Pencereyi programın kendisine yaz", hata[0].ileti)
        with self.assertRaises(BirlestirmeHatasi) as h:
            birlestir(agac, bilgi, "exe")
        self.assertIn("1. satırda:", str(h.exception))

    def test_cember(self):
        self.yaz("a.tyd", 'kullan "b.tyd"\nx = 1\n')
        self.yaz("b.tyd", 'kullan "a.tyd"\ny = 2\n')
        agac, bilgi, t = self.denetle('kullan "a.tyd"\nyazdır a.x\n')
        hata = [x for x in t if x.kod == "TYD0206"]
        self.assertEqual([self.konum(x) for x in hata], [(1, 8, 1, 15)])
        self.assertEqual(hata[0].ileti, "Bu dosyalar birbirini çember gibi kullanıyor: "
                                        "a.tyd → b.tyd → a.tyd.")
        with self.assertRaises(BirlestirmeHatasi) as h:
            birlestir(agac, bilgi, "ara")
        self.assertIn("çember", str(h.exception))

    def test_kendini_kullanan_kitaplik(self):
        self.yaz("a.tyd", 'kullan "a.tyd"\nx = 1\n')
        _a, _b, t = _cozumle_denetle('kullan "a.tyd"\nx = 1\n', self.dizin)
        self.assertEqual([x.ileti for x in t if x.kod == "TYD0206"],
                         ["Bu dosyalar birbirini çember gibi kullanıyor: a.tyd → a.tyd."])

    def test_ic_ice_dogru_kitaplik(self):
        self.yaz("arac.tyd", "komut iki_katı(x):\n    ver x * 2\n")
        self.yaz("hesap.tyd", 'kullan "arac.tyd"\nkomut dört_katı(x):\n    ver arac.iki_katı(x) * 2\n'
                              "_gizli = 1\nhesapla büyük = 10\n")
        _a, _b, t = self.denetle('kullan "hesap.tyd"\nyazdır hesap.dört_katı(1), hesap.büyük\n'
                                 "yazdır hesap.arac.iki_katı(2)\n")
        self.assertEqual([(x.kod, x.metin()) for x in t if x.onem == "hata"], [])
        # adı _ ile başlayan: eski teşhisi (TYD0131) kalır, TYD0213 değil
        t = self.teshis('kullan "hesap.tyd"\nyazdır hesap._gizli\n', "TYD0131")
        self.assertEqual(len(t), 1)

    def test_kitaplik_degisince_yeniden_okunur(self):
        self.yaz("kit.tyd", "komut a():\n    ver 1\n")
        kod = 'kullan "kit.tyd"\nyazdır kit.b()\n'
        self.assertEqual(len(self.teshis(kod, "TYD0213")), 1)
        self.yaz("kit.tyd", "komut a():\n    ver 1\nkomut b():\n    ver 2\n")
        yol = os.path.join(self.dizin, "kit.tyd")
        ileri = time.time() + 5
        os.utime(yol, (ileri, ileri))
        self.assertEqual(self.teshis(kod, "TYD0213"), [])


# ---------------------------------------------------------------------- yalnızca bir hedefte
class HedefeOzgu(Klasorlu):
    """Programın kendisi doğru, yalnızca bir hedefte çalışmaz: üretimde kalır, satır numaralı."""

    def test_python_dosyasi_exe_de(self):
        self.yaz("arac.trpy", "fonksiyon selam():\n    döndür 1\n")
        agac, bilgi, t = self.denetle('yazdır "a"\nkullan "arac.trpy"\n')
        self.assertEqual([x for x in t if x.onem == "hata"], [])
        with self.assertRaises(BirlestirmeHatasi) as h:
            birlestir(agac, bilgi, "exe")
        self.assertEqual(str(h.exception), '2. satırda: "arac.trpy" yalnızca Python\'la '
                                           "kullanılabilir; EXE'de çalışmaz.")

    def test_yalniz_python_koprusu(self):
        self.yaz("yalniz.tydk", "köprü yalnız\npython math\nkomut kök(x: sayı) -> sayı = sqrt\n")
        agac, bilgi, t = self.denetle('kullan "yalniz.tydk"\nyazdır yalnız.kök(4)\n')
        self.assertEqual([x for x in t if x.onem == "hata"], [])
        with self.assertRaises(BirlestirmeHatasi) as h:
            birlestir(agac, bilgi, "web")
        self.assertTrue(str(h.exception).startswith("1. satırda: \"yalnız\" köprüsü yalnızca python"))
        self.assertIn("web sayfasında çalışması için", str(h.exception))
        self.assertIn('tyd "yedek.tyd"', str(h.exception))

    def test_ic_ice_kitapliktaki_python(self):
        self.yaz("akilli.tyd", "kullan yapay_zekâ\nx = 1\n")
        agac, bilgi, t = self.denetle('yazdır 1\nkullan "akilli.tyd"\nyazdır akilli.x\n')
        self.assertEqual([x for x in t if x.onem == "hata"], [])
        with self.assertRaises(BirlestirmeHatasi) as h:
            birlestir(agac, bilgi, "web")
        self.assertTrue(str(h.exception).startswith("2. satırda: akilli.tyd:"), str(h.exception))
        self.assertIn("web sayfasında çalışmaz", str(h.exception))


# ---------------------------------------------------------------------- doğru programlar
def _kitap_ve_gorevler():
    """(sayfa, ad, kod, aynı sayfadaki dosyalar): kitaptaki .tyd blokları ve görev çözümleri."""
    sys.path.insert(0, os.path.join(KOK, "tools", "kitap"))
    import tyd_icerik
    from turkod_ide import ogrenme
    ornekler = []
    for baslik, _, bloklar in tyd_icerik.SAYFALAR:
        dosyalar = {b[1]: "\n".join(b[2]) + "\n" for b in bloklar
                    if b[0] == "kod" and b[1].endswith((".tyd", ".tydk"))}
        for b in bloklar:
            if b[0] == "kod" and b[1].endswith(".tyd") and not b[1].startswith("hatali"):
                ornekler.append((baslik, f"kitap/{b[1]}", "\n".join(b[2]) + "\n", dosyalar))
    for g in ogrenme.GOREVLER:
        if g.get("dil", "tyd") == "tyd":
            ornekler.append(("görev", f"görev/{g['kimlik']}", g["cozum"], {}))
    return ornekler


class DogruProgramlar(Klasorlu):
    def test_kitap_ve_gorevlerde_yeni_hata_yok(self):
        ornekler = _kitap_ve_gorevler()
        self.assertGreater(len(ornekler), 30)
        for sayfa, ad, kod, dosyalar in ornekler:
            with self.subTest(ad=ad):
                _a, _b, t = _cozumle_denetle(kod, None)
                self.assertEqual([x.metin() for x in t if x.onem == "hata"], [])
                # Aynı sayfadaki dosyalar bir klasörde: kitaplıklar da okunur.
                dizin = tempfile.mkdtemp()
                try:
                    for dosya, icerik in dosyalar.items():
                        with open(os.path.join(dizin, dosya), "w", encoding="utf-8") as f:
                            f.write(icerik)
                    _a, _b, t = _cozumle_denetle(kod, dizin)
                    self.assertEqual([x.metin() for x in t if x.kod in YENI_KODLAR], [])
                finally:
                    shutil.rmtree(dizin, ignore_errors=True)


# ---------------------------------------------------------------------- teşhis tablosu
class TeshisTablosu(unittest.TestCase):
    def test_kullanilmayan_kodlar_kaldirildi(self):
        for kod in ("TYD0110", "TYD0516", "TYD0517"):
            self.assertNotIn(kod, ILETILER)

    def test_yeni_kodlar_var(self):
        for kod in YENI_KODLAR:
            self.assertIn(kod, ILETILER)

    def test_her_kod_bir_yerde_kullaniliyor(self):
        metin = ""
        for kok, _d, dosyalar in os.walk(os.path.join(KOK, "turkod_ide")):
            for f in dosyalar:
                if f.endswith(".py") and f != "teshis.py":
                    with open(os.path.join(kok, f), encoding="utf-8") as d:
                        metin += d.read()
        self.assertEqual([k for k in ILETILER if f'"{k}"' not in metin], [])


if __name__ == "__main__":
    unittest.main()
