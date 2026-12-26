"""Pencerede zamanlayıcı: `her 1 saniyede:` (hep tekrarlar) ve `3 saniye sonra:` (bir kez).

Çözümleme ve denetim (doğru / yanlış yazımlar, Türkçe teşhisler), ara temsil (oynatıcı,
önizleme, web), Dart üretici (EXE: kod derlenir), Python (sunucu kipi: mantık Python'da,
süreyi oynatıcı sayar). Oynatıcıdaki çalışma (sahte saatle) tyd_oynatici/test/zamanlayici_test.dart
içindedir; örneklerini bu dosya üretir:
    python -X utf8 tests/tyd/test_zamanlayici.py yenile
"""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.diller.tyd_dili import _cozumle_denetle  # noqa: E402
from turkod_ide.tyd import calisma  # noqa: E402
from turkod_ide.tyd.ara_temsil import ara_temsil  # noqa: E402
from turkod_ide.tyd.cozumleyici import cozumle  # noqa: E402
from turkod_ide.tyd.dart_uretici import darta  # noqa: E402
from turkod_ide.tyd.denetci import denetle  # noqa: E402
from turkod_ide.tyd.teshis import ileti  # noqa: E402
from turkod_ide.tyd.uretici import pythona  # noqa: E402
from turkod_ide.tyd_exe import sdk_bul  # noqa: E402
from tests.tyd.test_async_kopru import KOPRU, YAVAS_DART  # noqa: E402

OYNATICI = os.path.join(KOK, "tyd_oynatici")
ORNEKLER_DOSYASI = os.path.join(OYNATICI, "test", "zamanlayici_ornekleri.json")

GERI_SAYIM = '''kalan = 3
çalışıyor = yanlış
pencere "Geri Sayım" ile genişlik 320, yükseklik 260:
    yazı kalan ile boyut 48, kalın
    düğme "Başlat":
        tıklanınca:
            kalan = 3
            çalışıyor = doğru
    eğer çalışıyor:
        her 1 saniyede:
            kalan = kalan - 1
            eğer kalan = 0:
                çalışıyor = yanlış
'''

SAAT = '''kullan tarih
saat = tarih.şimdi().saat_yazısı()
pencere "Saat" ile genişlik 300, yükseklik 200:
    yazı saat ile boyut 48, kalın
    her 1 saniyede:
        saat = tarih.şimdi().saat_yazısı()
'''

SIK = '''n = 0
pencere "Sık":
    yazı "n: " + n
    her 0.1 saniyede:
        n = n + 1
'''

BIR_KEZ = '''n = 0
ileti = "bekle"
pencere "Bir kez":
    yazı ileti
    0.5 saniye sonra:
        n = n + 1
        ileti = "oldu " + n
'''

HATALI = '''n = 0
pencere "Hata":
    yazı "n: " + n
    her 0.5 saniyede:
        n = n + 1
        yazdır 1 / uzunluk("")
'''

DENE_ICINDE = '''durum = "bekle"
pencere "Dene":
    yazı durum
    her 0.5 saniyede:
        dene:
            yazdır 1 / uzunluk("")
        olmazsa:
            durum = "yakalandı"
'''

KISA_DEGISKEN = '''süre = 0.01
pencere "Kısa":
    yazı "x"
    her süre saniyede:
        yazdır 1
'''

ESZAMANSIZ = '''kullan "yavaş.tydk"
n = 0
pencere "Deneme":
    yazı "n: " + n
    her 1 saniyede:
        n = yavaş.iki_katı(n + 1)
'''


def _teshisler(kod):
    agac, t = cozumle(kod)
    _b, t2 = denetle(agac)
    return [(x.kod, x.satir, x.ileti) for x in t + t2 if x.onem == "hata"]


def _cozumle(kod, klasor=None):
    agac, bilgi, t = _cozumle_denetle(kod, klasor)
    hatalar = [x.metin() for x in t if x.onem == "hata"]
    assert not hatalar, hatalar
    return agac, bilgi


def _pencere(ir):
    return next(d for d in ir["govde"] if d["t"] == "pencere")


def _kopru_klasoru():
    klasor = tempfile.mkdtemp(prefix="tyd_zaman_")
    with open(os.path.join(klasor, "yavaş.tydk"), "w", encoding="utf-8") as f:
        f.write(KOPRU)
    return klasor


def ornekler():
    """Oynatıcının (Dart) widget testleri için ara temsiller."""
    sonuc = {}
    for ad, kod in (("geri_sayim", GERI_SAYIM), ("sik", SIK), ("bir_kez", BIR_KEZ),
                    ("hatali", HATALI), ("dene_icinde", DENE_ICINDE),
                    ("kisa_degisken", KISA_DEGISKEN)):
        agac, bilgi = _cozumle(kod)
        sonuc[ad] = ara_temsil(agac, bilgi, "", hedef="oynatıcı")
    klasor = _kopru_klasoru()
    try:
        agac, bilgi = _cozumle(ESZAMANSIZ, klasor)
        sonuc["eszamansiz"] = ara_temsil(agac, bilgi, "", hedef="web")
    finally:
        shutil.rmtree(klasor, ignore_errors=True)
    return sonuc


class Cozumleme(unittest.TestCase):
    def _zamanlayici(self, kod):
        agac, t = cozumle(kod)
        self.assertEqual([x.metin() for x in t], [])
        pencere = agac.deyimler[-1]
        return [d for d in pencere.govde.deyimler if d.tur == "Zamanlayici"]

    def test_her_saniyede(self):
        z, = self._zamanlayici('pencere "a":\n    her 1 saniyede:\n        yazdır 1\n')
        self.assertTrue(z.tekrar)
        self.assertEqual(z.sure.deger, 1)
        self.assertEqual(len(z.govde.deyimler), 1)

    def test_kisa_ve_bir_yazimlari(self):
        z, = self._zamanlayici('pencere "a":\n    her saniyede:\n        yazdır 1\n')
        self.assertIsNone(z.sure)                    # her saniyede: 1 saniye
        z, = self._zamanlayici('pencere "a":\n    her 2 saniyede bir:\n        yazdır 1\n')
        self.assertEqual(z.sure.deger, 2)
        z, = self._zamanlayici('pencere "a":\n    her 0.25 saniyede:\n        yazdır 1\n')
        self.assertEqual(z.sure.deger, 0.25)

    def test_saniye_sonra(self):
        z, = self._zamanlayici('pencere "a":\n    3 saniye sonra:\n        yazdır 1\n')
        self.assertFalse(z.tekrar)
        self.assertEqual(z.sure.deger, 3)
        z, = self._zamanlayici('bekleme = 2\npencere "a":\n    bekleme * 2 saniye sonra:\n'
                               '        yazdır 1\n')
        self.assertEqual(z.sure.tur, "Ikili")

    def test_ornekler_hatasiz(self):
        for kod in (GERI_SAYIM, SAAT, SIK, BIR_KEZ, HATALI, DENE_ICINDE, KISA_DEGISKEN):
            self.assertEqual(_teshisler(kod), [], kod)

    def test_eski_programlar_bozulmaz(self):
        # "sonra" ve "saniye" sıradan adlar olarak kalır; içindeki her ... için değişmedi
        for kod in ('tür sonra:\n    a: sayı\n',
                    'sonra = 1\nsaniye = 2\nyazdır sonra + saniye\n',
                    'l = liste(1, 2)\nl içindeki her x için:\n    yazdır x\n',
                    'l = liste(1)\npencere "a":\n    l içindeki her x için:\n        yazı x\n'):
            self.assertEqual(_teshisler(kod), [], kod)


class Teshisler(unittest.TestCase):
    def _kodlar(self, kod):
        return [k for k, _s, _i in _teshisler(kod)]

    def test_cok_kisa_sure(self):
        for sure in ("0.01", "0", "0.049", "-1", "(0.01)"):
            t = _teshisler(f'pencere "a":\n    her {sure} saniyede:\n        yazdır 1\n')
            self.assertEqual(t, [("TYD0530", 2, ileti("TYD0530"))], sure)
        self.assertIn("en az 0.05 saniyede", ileti("TYD0530"))
        self.assertEqual(self._kodlar('pencere "a":\n    0.01 saniye sonra:\n        yazdır 1\n'),
                         ["TYD0530"])
        self.assertEqual(self._kodlar('pencere "a":\n    her 0.05 saniyede:\n        yazdır 1\n'), [])

    def test_pencerenin_disinda(self):
        for kod in ('her 1 saniyede:\n    yazdır 1\n',
                    '3 saniye sonra:\n    yazdır 1\n',
                    'komut k():\n    her 1 saniyede:\n        yazdır 1\n'):
            self.assertEqual(self._kodlar(kod), ["TYD0531"], kod)
        self.assertIn("pencere bloğunun içine yaz", ileti("TYD0531"))

    def test_yanlis_yer(self):
        durumlar = {
            'pencere "a":\n    düğme "x":\n        her 1 saniyede:\n            yazdır 1\n':
                "bir öğenin",
            'l = liste(1)\npencere "a":\n    l içindeki her x için:\n        her 1 saniyede:\n'
            '            yazdır 1\n': "bir döngünün",
            'pencere "a":\n    2 kez tekrarla:\n        3 saniye sonra:\n            yazdır 1\n':
                "bir döngünün",
            'öğe Kart():\n    her 1 saniyede:\n        yazdır 1\npencere "a":\n    Kart()\n':
                "bir öğe tanımının",
            'pencere "a":\n    düğme "x":\n        tıklanınca:\n            her 1 saniyede:\n'
            '                yazdır 1\n': "bir olay bloğunun",
            'pencere "a":\n    her 1 saniyede:\n        her 2 saniyede:\n            yazdır 1\n':
                "başka bir zamanlayıcının",
        }
        for kod, yer in durumlar.items():
            t = _teshisler(kod)
            self.assertEqual([k for k, _s, _i in t], ["TYD0532"], kod)
            self.assertIn(f"{yer} içine yazılamaz", t[0][2])

    def test_eger_icinde_ve_kutu_icinde(self):
        self.assertEqual(self._kodlar('a = doğru\npencere "a":\n    eğer a:\n        her 1 saniyede:\n'
                                      '            a = yanlış\n    değilse:\n        3 saniye sonra:\n'
                                      '            a = doğru\n'), [])
        self.assertEqual(self._kodlar('pencere "a":\n    kutu:\n        her 1 saniyede:\n'
                                      '            yazdır 1\n'), ["TYD0532"])

    def test_yanlis_yazim(self):
        for kod in ('pencere "a":\n    her 1 saniye:\n        yazdır 1\n',
                    'pencere "a":\n    her 1 dakikada:\n        yazdır 1\n',
                    'pencere "a":\n    3 saniyede sonra:\n        yazdır 1\n',
                    'pencere "a":\n    3 dakika sonra:\n        yazdır 1\n'):
            t = _teshisler(kod)
            self.assertEqual([k for k, _s, _i in t], ["TYD0534"], kod)
            self.assertIn("her 1 saniyede:", t[0][2])
            self.assertIn("3 saniye sonra:", t[0][2])

    def test_sure_sayi_olmali(self):
        t = _teshisler('pencere "a":\n    her "iki" saniyede:\n        yazdır 1\n')
        self.assertEqual(t, [("TYD0533", 2, ileti("TYD0533", tur="yazı"))])

    def test_blok_olay_gibi_denetlenir(self):
        self.assertEqual(self._kodlar('pencere "a":\n    her 1 saniyede:\n        dur\n'), ["TYD0208"])
        self.assertEqual(self._kodlar('pencere "a":\n    her 1 saniyede:\n        yazdır yok_ad\n'),
                         ["TYD0201"])
        # blokta verilen ad yereldir; program değeri ise programınki değişir
        agac, bilgi = _cozumle('n = 0\npencere "a":\n    her 1 saniyede:\n        n = n + 1\n'
                               '        geçici = 2\n')
        z = agac.deyimler[-1].govde.deyimler[0]
        self.assertEqual(bilgi.islev_globalleri[id(z)], ["n"])


class AraTemsil(unittest.TestCase):
    def test_zamanlayici_dugumu(self):
        agac, bilgi = _cozumle(GERI_SAYIM)
        ir = ara_temsil(agac, bilgi)
        eger = _pencere(ir)["govde"][2]
        self.assertEqual(eger["t"], "eğer")
        z = eger["kollar"][0][1][0]
        self.assertEqual(z["t"], "zamanlayıcı")
        self.assertEqual(z["s"], 10)
        self.assertTrue(z["her"])
        self.assertEqual(z["sure"], {"t": "sayı", "v": 1})
        self.assertEqual([d["t"] for d in z["govde"]], ["atama", "eğer"])

    def test_bir_kez_ve_varsayilan_sure(self):
        agac, bilgi = _cozumle(BIR_KEZ)
        z = _pencere(ara_temsil(agac, bilgi))["govde"][1]
        self.assertEqual((z["t"], z["her"], z["sure"]["v"]), ("zamanlayıcı", False, 0.5))
        agac, bilgi = _cozumle('pencere "a":\n    her saniyede:\n        yazdır 1\n')
        z = _pencere(ara_temsil(agac, bilgi))["govde"][0]
        self.assertEqual(z["sure"], {"t": "sayı", "v": 1})

    def test_eszamansiz_komut_blogun_icinde_beklenir(self):
        klasor = _kopru_klasoru()
        try:
            agac, bilgi = _cozumle(ESZAMANSIZ, klasor)
            ir = ara_temsil(agac, bilgi, "", hedef="web")
            agac, bilgi = _cozumle(ESZAMANSIZ, klasor)
            dart = darta(agac, bilgi)
        finally:
            shutil.rmtree(klasor, ignore_errors=True)
        self.assertNotIn("b", ir)                        # en üst beklemiyor
        pencere = _pencere(ir)
        self.assertNotIn("b", pencere)
        z = pencere["govde"][1]
        self.assertNotIn("b", z)                         # zamanlayıcı kendi başına çalışır
        self.assertTrue(z["govde"][0]["b"])              # bloktaki atama beklenir
        self.assertIn("'çalışınca': () async {", dart)
        self.assertIn("void _program() {", dart)

    def test_ornekler_guncel(self):
        with open(ORNEKLER_DOSYASI, encoding="utf-8") as f:
            kayitli = json.load(f)
        self.assertEqual(kayitli, json.loads(json.dumps(ornekler(), ensure_ascii=False)),
                         "zamanlayici_ornekleri.json eski: python tests/tyd/test_zamanlayici.py yenile")


class DartUretici(unittest.TestCase):
    def test_gorunmez_oge(self):
        agac, bilgi = _cozumle(GERI_SAYIM)
        d = darta(agac, bilgi)
        self.assertIn("_c0.add(SanalOge('zamanlayıcı', null, <String, Object?>{'her': true, "
                      "'süre': 1}, olaylar: {", d)
        self.assertIn("'çalışınca': () {", d)
        self.assertIn("satir: 10, sira: _c0.length));", d)
        agac, bilgi = _cozumle(BIR_KEZ)
        d = darta(agac, bilgi)
        self.assertIn("{'her': false, 'süre': 0.5}", d)

    def test_zamanlayicisiz_kod_degismez(self):
        from tests.tyd.test_ara_temsil import EKRANLI
        agac, bilgi = _cozumle(EKRANLI)
        self.assertNotIn("zamanlayıcı", darta(agac, bilgi))
        agac, bilgi = _cozumle(EKRANLI)
        self.assertNotIn("zamanlayıcı", json.dumps(ara_temsil(agac, bilgi), ensure_ascii=False))
        agac, bilgi = _cozumle(EKRANLI)
        self.assertNotIn("zamanlayici", pythona(agac, bilgi))

    @unittest.skipUnless(sdk_bul("dart") and os.path.isfile(
        os.path.join(OYNATICI, ".dart_tool", "package_config.json")), "Dart SDK ya da paketler yok")
    def test_exe_kodu_derlenir(self):
        """Üretilen pencereli Dart kodu oynatıcının çizicisiyle birlikte hatasız çözümlenir."""
        klasor = tempfile.mkdtemp(prefix="tyd_zaman_dart_")
        try:
            os.makedirs(os.path.join(klasor, "lib"))
            os.makedirs(os.path.join(klasor, ".dart_tool"))
            shutil.copy2(os.path.join(OYNATICI, "pubspec.yaml"), klasor)
            shutil.copy2(os.path.join(OYNATICI, ".dart_tool", "package_config.json"),
                         os.path.join(klasor, ".dart_tool"))
            lib = os.path.join(OYNATICI, "lib")
            for ad in os.listdir(lib):
                if ad.endswith(".dart"):
                    shutil.copy2(os.path.join(lib, ad), os.path.join(klasor, "lib"))
            with open(os.path.join(klasor, "lib", "yavas.dart"), "w", encoding="utf-8") as f:
                f.write(YAVAS_DART)
            kopru = _kopru_klasoru()
            try:
                programlar = {"geri.dart": _cozumle(GERI_SAYIM), "saat.dart": _cozumle(SAAT),
                              "dene.dart": _cozumle(DENE_ICINDE),
                              "es.dart": _cozumle(ESZAMANSIZ, kopru)}
            finally:
                shutil.rmtree(kopru, ignore_errors=True)
            for ad, (agac, bilgi) in programlar.items():
                with open(os.path.join(klasor, "lib", ad), "w", encoding="utf-8") as f:
                    f.write(darta(agac, bilgi))
            r = subprocess.run([sdk_bul("dart"), "analyze", "--no-fatal-warnings"]
                               + [os.path.join("lib", ad) for ad in programlar],
                               cwd=klasor, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=600)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertNotIn("error -", r.stdout)
        finally:
            shutil.rmtree(klasor, ignore_errors=True)


class PythonSunucuKipi(unittest.TestCase):
    """Pencere Python'la çalışınca (yapay zekâ, Python kapısı ...): zamanlayıcı görünmez bir
    öğe olarak oynatıcıya gider; süre dolunca oynatıcı "çalışınca" olayını gönderir."""

    def _modul(self, kod):
        agac, bilgi = _cozumle(kod)
        ns = {"__name__": "__tyd__"}
        exec(compile(pythona(agac, bilgi), "deneme.tyd", "exec"), ns)
        return ns

    def test_zamanlayici_ogesi(self):
        ns = self._modul(GERI_SAYIM)
        k = calisma._Kurucu()
        ns["_tyd_ekran"](k)
        self.assertNotIn("zamanlayıcı", [o.ad for o in k.kok])      # çalışmıyor: eğer kapalı
        ns["çalışıyor"] = True
        k = calisma._Kurucu()
        ns["_tyd_ekran"](k)
        z = k.kok[2]
        self.assertEqual((z.ad, z.ayarlar, z.satir), ("zamanlayıcı", {"her": True, "süre": 1}, 10))
        for _ in range(3):
            z.olaylar["çalışınca"]()
        self.assertEqual((ns["kalan"], ns["çalışıyor"]), (0, False))

    def test_hata_gosterilir_zamanlayici_durur(self):
        ns = self._modul(HATALI)
        olay = json.dumps({"olay": "z4", "ad": "çalışınca"}) + "\n"
        girdi = io.StringIO(olay * 3)
        cikti, hata = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "stdin", girdi), mock.patch.object(sys, "__stdout__", cikti), \
                contextlib.redirect_stderr(hata), contextlib.redirect_stdout(io.StringIO()):
            calisma._tyd_arayuz_baslat(ns["_tyd_ekran"], "-", ".")
        ekranlar = [json.loads(s[len(calisma._PANEL_ISARETI):])
                    for s in cikti.getvalue().splitlines() if s.startswith(calisma._PANEL_ISARETI)]
        self.assertEqual(len(ekranlar), 2)                 # ilk ekran + hatalı tık; üçüncü tık boşa
        self.assertEqual([o["ad"] for o in ekranlar[0]["ogeler"]], ["yazı", "zamanlayıcı"])
        self.assertEqual(ekranlar[0]["ogeler"][1]["olaylar"], ["çalışınca"])
        self.assertEqual(ekranlar[0]["ogeler"][1]["ayarlar"], {"her": True, "süre": 0.5})
        self.assertEqual([o["ad"] for o in ekranlar[1]["ogeler"]], ["yazı"])   # durdu
        self.assertEqual(ekranlar[1]["ogeler"][0]["deger"], "n: 1")
        self.assertIn("Hata (6. satır)", hata.getvalue())
        self.assertEqual(hata.getvalue().count("Hata ("), 1)


@unittest.skipUnless(sdk_bul("flutter") and os.path.isfile(
    os.path.join(OYNATICI, ".dart_tool", "package_config.json")), "Flutter ya da paketler yok")
class OynaticidaCalisma(unittest.TestCase):
    def test_flutter_testi(self):
        """tyd_oynatici/test/zamanlayici_test.dart: sahte saatle sayım, ekran yenilemesi, hata,
        dene, eşzamansız köprü komutu ve pencere kapanınca durma."""
        r = subprocess.run([sdk_bul("flutter"), "test", "--reporter=expanded", os.path.join("test", "zamanlayici_test.dart")],
                           cwd=OYNATICI, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=900)
        self.assertEqual(r.returncode, 0, r.stdout[-4000:] + r.stderr[-2000:])
        self.assertIn("All tests passed", r.stdout)


if __name__ == "__main__":
    if sys.argv[1:] == ["yenile"]:
        with open(ORNEKLER_DOSYASI, "w", encoding="utf-8", newline="\n") as f:
            json.dump(ornekler(), f, ensure_ascii=False, indent=1)
            f.write("\n")
        print("yazıldı:", ORNEKLER_DOSYASI)
    else:
        unittest.main()
