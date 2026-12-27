"""Uzun hesap pencereyi dondurmaz (hedef 28): program pencereden ayrı çalışır, bir saniyeden uzun
süren işte "Program hesap yapıyor…" ve Durdur görünür.

Burada: Python yolu (calisma.py: olay sırası, Durdur), Dart üretici (EXE) ve yeni dosyaların her
yere kopyalandığı. Ayrı isolate ve bildirim tyd_oynatici/test/donma_test.dart içindedir;
örneklerini bu dosya üretir:
    python -X utf8 tests/tyd/test_donma.py yenile
"""
import contextlib
import io
import json
import os
import queue
import re
import shutil
import sys
import tempfile
import threading
import time
import unittest
from types import SimpleNamespace
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.tyd import calisma  # noqa: E402
from turkod_ide.tyd.ara_temsil import ara_temsil  # noqa: E402
from turkod_ide.tyd.cozumleyici import cozumle  # noqa: E402
from turkod_ide.tyd.dart_uretici import darta  # noqa: E402
from turkod_ide.tyd.denetci import denetle  # noqa: E402
from turkod_ide.tyd.uretici import pythona  # noqa: E402
from tests.tyd.test_async_kopru import KOPRU  # noqa: E402

OYNATICI = os.path.join(KOK, "tyd_oynatici")
ORNEKLER_DOSYASI = os.path.join(OYNATICI, "test", "donma_ornekleri.json")

SONSUZ = '''sayı = 0
iz = ""
ad = ""
kişiler = liste("Ece", "Can")
seçilen = "Ece"
pencere "Sonsuz" ile genişlik 400, yükseklik 600:
    yazı "iz: {iz}"
    yazı "ad: {ad}, seçilen: {seçilen}"
    giriş ad ile ipucu "Adın"
    seçim seçilen ile seçenekler kişiler
    düğme "Sonsuz":
        tıklanınca:
            iz = iz + "s"
            dene:
                doğru iken:
                    sayı = sayı + 1
            olmazsa:
                iz = iz + "!"
            iz = iz + "S"
    düğme "Ekle":
        tıklanınca:
            iz = iz + "e"
    düğme "Uzun":
        tıklanınca:
            iz = iz + "u"
            300000 kez tekrarla:
                sayı = sayı + 1
            iz = iz + "U"
    düğme "Hata":
        tıklanınca:
            iz = iz + "h"
            iz = kişiler.öğe(9)
    eğer iz = "ee":
        düğme "Gizli":
            tıklanınca:
                iz = iz + "g"
'''

PROGRAMLAR = {
    "sonsuz": SONSUZ,
    "hesapla": '''n = 1
komut uzun(k):
    t = 0
    k kez tekrarla:
        t = t + 1
    ver t

hesapla sonuç = uzun(n)
pencere "Hesapla":
    yazı "sonuç: {sonuç}"
    düğme "Büyüt":
        tıklanınca:
            n = 100000000000
    düğme "Küçült":
        tıklanınca:
            n = 5
''',
    "zamanlayici": '''n = 0
pencere "Z":
    yazı "n: {n}"
    her 0.2 saniyede:
        n = n + 1
        eğer n = 3:
            doğru iken:
                n = n + 0
    düğme "Bas":
        tıklanınca:
            n = n + 100
''',
    "bekleme": '''kullan tarih
n = 0
pencere "Bekle":
    yazı "n: {n}"
    düğme "Uyu":
        tıklanınca:
            tarih.bekle(60)
            n = 1
''',
    "baslangic": '''n = 0
doğru iken:
    n = n + 1
pencere "B":
    yazı n
''',
    "baslangic_dene": '''n = 0
doğru iken:
    dene:
        doğru iken:
            n = n + 1
    olmazsa:
        n = 0
pencere "B":
    yazı n
''',
    "ikisi_de_bitmez": '''n = 1
komut uzun(k):
    t = 0
    k kez tekrarla:
        t = t + 1
    ver t

hesapla sonuç = uzun(n)
pencere "İ":
    yazı "sonuç: {sonuç}"
    düğme "Başla":
        tıklanınca:
            n = 100000000000
            doğru iken:
                n = n + 1
''',
    "yazdiran": '''n = 0
pencere "Y":
    düğme "Yaz":
        tıklanınca:
            doğru iken:
                n = n + 1
                yazdır "satır {n}"
''',
    "ozyineleme": '''komut say(n):
    eğer n = 0:
        ver 0
    ver 1 + say(n - 1)

sonuç = 0
pencere "Ö":
    yazı "sonuç: {sonuç}"
    düğme "Say":
        tıklanınca:
            sonuç = say(600)
    düğme "Derin":
        tıklanınca:
            sonuç = say(100000000)
''',
    "bos_dongu": '''n = 0
pencere "H":
    yazı "n: {n}"
    düğme "Bas":
        tıklanınca:
            n = n + 1
    düğme "Topla":
        tıklanınca:
            300000 kez tekrarla:
                n = n + 1
''',
}


def _cozumle(kaynak):
    agac, t = cozumle(kaynak)
    bilgi, t2 = denetle(agac)
    hatalar = [x for x in t + t2 if x.onem == "hata"]
    assert not hatalar, [x.metin() for x in hatalar]
    return agac, bilgi


def ornekler():
    return {ad: ara_temsil(*_cozumle(kaynak), hedef="oynatıcı") for ad, kaynak in PROGRAMLAR.items()}


class Ornekler(unittest.TestCase):
    def test_guncel(self):
        with open(ORNEKLER_DOSYASI, encoding="utf-8") as f:
            self.assertEqual(json.load(f), json.loads(json.dumps(ornekler())),
                             "donma_ornekleri.json eski: python tests/tyd/test_donma.py yenile")


class _Pencere:
    """Oynatıcının yerine geçer: iletileri gönderir, gelen ekranları okur."""

    def __init__(self, kaynak):
        self.g = {"__name__": "__tyd__"}
        exec(compile(pythona(*_cozumle(kaynak)), "deneme.tyd", "exec"), self.g)
        self.giden, self.gelen, self.no = queue.Queue(), queue.Queue(), 0
        self.hatalar = io.StringIO()
        self.ekran = None

    def __enter__(self):
        dis = self

        class Cikti:
            def write(self, s):
                if s.startswith(calisma._PANEL_ISARETI):
                    dis.gelen.put(json.loads(s[len(calisma._PANEL_ISARETI):]))

            def flush(self):
                pass

        class Girdi:
            @staticmethod
            def readline():
                return dis.giden.get()

        self.yamalar = [mock.patch.object(sys, "__stdout__", Cikti()), mock.patch.object(sys, "stdin", Girdi),
                        contextlib.redirect_stderr(self.hatalar)]
        for y in self.yamalar:
            y.__enter__()
        self.is_ = threading.Thread(target=calisma._tyd_arayuz_baslat,
                                    args=(self.g["_tyd_ekran"], "-", "."), daemon=True)
        self.is_.start()
        self.ekran = self.gelen.get(timeout=10)
        return self

    def __exit__(self, *_):
        self.giden.put("")
        self.is_.join(10)
        self.bitti = not self.is_.is_alive()
        for y in reversed(self.yamalar):
            y.__exit__(None, None, None)

    def _yolla(self, m):
        self.no += 1
        self.giden.put(json.dumps({**m, "no": self.no}) + "\n")
        return self.no

    def bas(self, metin):
        k = next(o["k"] for o in self.ekran["ogeler"] if o["ad"] == "düğme" and o["deger"] == metin)
        return self._yolla({"olay": k, "ad": "tıklanınca"})

    def yaz(self, metin):
        return self._yolla({"bag": next(o["k"] for o in self.ekran["ogeler"] if o["ad"] == "giriş"), "deger": metin})

    def durdur(self):
        self.giden.put(json.dumps({"durdur": self.no}) + "\n")

    def yanit(self, no, sure=20):
        while True:
            m = self.gelen.get(timeout=sure)
            if "ogeler" in m:
                self.ekran = m
            if m.get("no") == no:
                return m


class PythonYolu(unittest.TestCase):
    def test_olaylar_gonderilme_sirasiyla(self):
        with _Pencere(SONSUZ) as p:
            p.bas("Uzun"), p.bas("Ekle"), p.yaz("Ali"), p.bas("Uzun")
            m = p.yanit(p.bas("Ekle"))
            self.assertEqual(p.g["iz"], "uUeuUe")
            self.assertEqual((p.g["ad"], p.g["sayı"]), ("Ali", 600000))
            self.assertNotIn("durduruldu", m)

    def test_sonsuz_dongu_durur_program_calismaya_devam_eder(self):
        with _Pencere(SONSUZ) as p:
            ilk = p.bas("Sonsuz")
            ekle = p.bas("Ekle")
            yaz = p.yaz("Can")
            time.sleep(0.3)
            bas = time.monotonic()
            p.durdur()
            m = p.yanit(ilk)
            self.assertLess(time.monotonic() - bas, 2.5)
            self.assertTrue(m["durduruldu"])
            self.assertEqual(p.g["iz"], "s")                 # olmazsa bloğu yakalamadı
            self.assertTrue(p.yanit(ekle)["atlandı"])        # Durdur'dan önce sıradaydı
            p.yanit(yaz)
            self.assertEqual((p.g["iz"], p.g["ad"]), ("s", "Can"))      # yazılan kaybolmadı
            p.yanit(p.bas("Ekle"))
            self.assertEqual(p.g["iz"], "se")
        self.assertEqual(p.hatalar.getvalue(), "")

    def test_durdur_cok_kez(self):
        """Durdurma, olayın bitişine denk gelse de sıradaki işi bozmaz."""
        with _Pencere(PROGRAMLAR["bos_dongu"]) as p:
            for i in range(60):
                no = p.bas("Topla")
                time.sleep(0.0007 * i)
                p.durdur()
                p.yanit(no)
            n = p.g["n"]
            p.yanit(p.bas("Bas"))
            self.assertEqual(p.g["n"], n + 1)
        self.assertTrue(p.bitti)
        self.assertEqual(p.hatalar.getvalue(), "")

    def test_ekran_hesabi_durur(self):
        with _Pencere(PROGRAMLAR["hesapla"]) as p:
            no = p.bas("Büyüt")
            time.sleep(0.3)
            p.durdur()
            self.assertTrue(p.yanit(no)["durduruldu"])
            p.yanit(p.bas("Küçült"))
            self.assertEqual(p.ekran["ogeler"][0]["deger"], "sonuç: 5")

    def test_atlanan_tiklama_uzun_ekrani_yeniden_hesaplatmaz(self):
        with _Pencere(PROGRAMLAR["hesapla"]) as p:
            p.bas("Büyüt")
            for _ in range(3):
                no = p.bas("Büyüt")
            time.sleep(0.3)
            p.durdur()
            self.assertTrue(p.yanit(no, 5)["atlandı"])
            p.yanit(p.bas("Küçült"))
            self.assertEqual(p.ekran["ogeler"][0]["deger"], "sonuç: 5")

    def test_durdur_is_bitince_gelirse_ekrani_kesmez(self):
        """Olay biter bitmez başlayan ekran hesabı, olaya basılan Durdur ile yarım kalmaz."""
        with mock.patch.object(threading.Thread, "start"):
            sira = calisma._OlaySirasi(lambda: [], __file__)
        olay, ekran = threading.Event(), threading.Event()

        def dongu(bitince):
            while not bitince.is_set():
                pass

        def is_parcacigi():
            sira.ana = threading.get_ident()
            sonuc.append(sira.calistir(1, lambda: olay.wait(10)))   # kitaplıkta bekliyor: hemen kesilmez
            sonuc.append(sira.calistir(1, lambda: dongu(ekran)))
        sonuc = []
        t = threading.Thread(target=is_parcacigi)
        t.start()
        d = threading.Thread(target=sira._durdur, args=(1,))
        while sira.calisan is None:
            time.sleep(0.001)
        d.start()
        time.sleep(0.1)
        olay.set()
        d.join(5)
        self.assertFalse(d.is_alive())
        time.sleep(0.1)
        ekran.set()
        t.join(5)
        self.assertEqual(sonuc, [False, False])

    def test_exe_icinde_python_dosyalari_program_sayilmaz(self):
        with mock.patch.object(threading.Thread, "start"):
            sira = calisma._OlaySirasi(lambda: [], "turkce_kod_calisma.py")

        def cerceve(dosya):
            return SimpleNamespace(f_code=SimpleNamespace(co_filename=dosya, co_name="f"))
        self.assertTrue(sira._program_kodu(cerceve("turkce_kod_calisma.py")))
        self.assertFalse(sira._program_kodu(cerceve("_tyd_calisma.py")))
        if hasattr(sys, "stdlib_module_names"):
            self.assertFalse(sira._program_kodu(cerceve("threading.py")))

    def test_kapaninca_ekrani_da_bitmeyen_program_biter(self):
        with _Pencere(PROGRAMLAR["ikisi_de_bitmez"]) as p:
            p.bas("Başla")
            time.sleep(0.2)
        self.assertTrue(p.bitti)

    def test_tarih_bekle_durur(self):
        with tempfile.TemporaryDirectory() as k, mock.patch.object(sys, "path", [k] + sys.path):
            shutil.copy(os.path.join(KOK, "turkod_ide", "tyd", "kitaplik", "standart.py"),
                        os.path.join(k, "_tyd_standart.py"))
            with _Pencere(PROGRAMLAR["bekleme"]) as p:
                no = p.bas("Uyu")
                time.sleep(0.2)
                p.durdur()
                self.assertTrue(p.yanit(no, 3)["durduruldu"])
                self.assertEqual(p.g["n"], 0)

    def test_zamanlayici_durur(self):
        with _Pencere(PROGRAMLAR["zamanlayici"]) as p:
            k = next(o["k"] for o in p.ekran["ogeler"] if o["ad"] == "zamanlayıcı")
            for _ in range(2):
                p.yanit(p._yolla({"olay": k, "ad": "çalışınca"}))
            no = p._yolla({"olay": k, "ad": "çalışınca"})
            time.sleep(0.2)
            p.durdur()
            m = p.yanit(no)
            self.assertTrue(m["zamanlayıcı"])
            self.assertNotIn("zamanlayıcı", [o["ad"] for o in m["ogeler"]])

    def test_pencere_kapaninca_sonsuz_dongu_biter(self):
        with _Pencere(SONSUZ) as p:
            p.bas("Sonsuz")
            time.sleep(0.2)
        self.assertTrue(p.bitti)

    def test_olmayan_oge_yanitsiz_kalmaz(self):
        with _Pencere(SONSUZ) as p:
            self.assertEqual(p.yanit(p._yolla({"olay": "yok", "ad": "tıklanınca"})), {"no": 1})


class Exe(unittest.TestCase):
    def test_uretilen_kod_ayri_calisir_ve_durdurulabilir(self):
        d = darta(*_cozumle(SONSUZ))
        self.assertIn("import 'ayri_program.dart';", d)
        self.assertIn("tydAyriCalistir(", d)
        self.assertRegex(d, r"while \(.*\) \{\n\s+tydAdimSay\(\);")
        self.assertRegex(d, r"for \(var _i.*\{\n\s+tydAdimSay\(\);")
        self.assertIn("if (e is TydDurduruldu) rethrow;", d)
        self.assertRegex(darta(*_cozumle(PROGRAMLAR["ozyineleme"])), r"final _satir = tydSatir;\n\s+tydAdimSay\(\);")

    def test_en_ustte_internet_beklenir(self):
        d = darta(*_cozumle('kullan internet\nx = internet.al("https://ornek.test")\npencere "P":\n    yazı x\n'))
        self.assertIn("Future<void> _program() async {", d)
        self.assertIn("return _program().then((_) => _Ekran());", d)

    def test_koprulu_program_pencereyle_ayni_yerde_kalir(self):
        """C ve Dart paketleri hep aynı iş parçacığını bekleyebilir; isolate'te bu güvence yoktur."""
        with tempfile.TemporaryDirectory() as k:
            with open(os.path.join(k, "yavaş.tydk"), "w", encoding="utf-8") as f:
                f.write(KOPRU)
            agac, _t = cozumle('kullan "yavaş.tydk"\nn = 0\npencere "P":\n    düğme "x":\n'
                               '        tıklanınca:\n            n = yavaş.iki_katı(2)\n')
            bilgi, t = denetle(agac, k)
            self.assertEqual([x.metin() for x in t if x.onem == "hata"], [])
            d = darta(agac, bilgi)
        self.assertNotIn("ayri_program.dart", d)
        self.assertIn("kaynak: _Ekran(),", d)

    def test_oynaticinin_dosyalari_her_yere_kopyalanir(self):
        """Şablonun bağlı olduğu her dosya EXE projesine ve kuruluma da gider."""
        lib = os.path.join(OYNATICI, "lib")
        gerekli, bakilacak = set(), ["cizici.dart", "yorumlayici.dart", "hazir_kitapliklar.dart", "c_kopru.dart",
                                     "ayri_program.dart"]
        while bakilacak:
            ad = bakilacak.pop()
            if ad not in gerekli:
                gerekli.add(ad)
                with open(os.path.join(lib, ad), encoding="utf-8") as f:
                    bakilacak += re.findall(r"^(?:import|part) '([a-z_]+\.dart)'", f.read(), re.M)
        for yol in (("turkod_ide", "tyd_exe.py"), ("tools", "tyd_sablon_kopyala.py")):
            with open(os.path.join(KOK, *yol), encoding="utf-8") as f:
                kaynak = f.read()
            for ad in gerekli:
                self.assertIn(f'{ad}"', kaynak, yol)


if __name__ == "__main__":
    if sys.argv[1:] == ["yenile"]:
        with open(ORNEKLER_DOSYASI, "w", encoding="utf-8", newline="\n") as f:
            json.dump(ornekler(), f, ensure_ascii=False, indent=1)
    else:
        unittest.main()
