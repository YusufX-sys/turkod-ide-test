"""TYD hazır kitaplıkları: kullan dosya | tarih | internet | veritabanı."""
import contextlib
import http.server
import importlib.util
import inspect
import io
import os
import sys
import tempfile
import threading
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.tyd import alanlar, calisma  # noqa: E402,F401
from turkod_ide.tyd.cozumleyici import cozumle  # noqa: E402
from turkod_ide.tyd.denetci import denetle  # noqa: E402
from turkod_ide.tyd.uretici import pythona  # noqa: E402

KITAPLIK = os.path.join(KOK, "turkod_ide", "tyd", "kitaplik", "standart.py")
STANDART = ("dosya", "tarih", "internet", "veritabanı")


def _kitaplik():
    spec = importlib.util.spec_from_file_location("_tyd_standart", KITAPLIK)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    sys.modules["_tyd_standart"] = m
    return m


def kodlar(k):
    a, t = cozumle(k)
    _, t2 = denetle(a)
    return [x.kod for x in t + t2 if x.onem == "hata"]


def calistir(k, dizin):
    a, t = cozumle(k)
    b, t2 = denetle(a)
    hatalar = [str(x) for x in t + t2 if x.onem == "hata"]
    assert not hatalar, hatalar
    _kitaplik()
    c = io.StringIO()
    eski = os.getcwd()
    os.chdir(dizin)
    try:
        with contextlib.redirect_stdout(c):
            exec(compile(pythona(a, b), "deneme.tyd", "exec"), {"__name__": "__tyd__"})
    finally:
        os.chdir(eski)
    return c.getvalue().splitlines()


class ImzaUyumu(unittest.TestCase):
    def test_imzalar(self):
        m = _kitaplik()
        for alan in STANDART:
            self.assertEqual(alanlar.ALANLAR[alan]["modul"], "_tyd_standart")
            nesne = getattr(m, alan)
            for ad, (enaz, encok, _d, izinli) in alanlar.ALANLAR[alan]["uyeler"].items():
                self._imza(getattr(nesne, ad), f"{alan}.{ad}", enaz, encok, izinli)
        for tur, sinif in (("zaman", m.Zaman), ("veritabanı", m.Veritabani)):
            for ad, imza in alanlar.TURLER[tur].items():
                if isinstance(imza, str):
                    self.assertIsInstance(getattr(sinif, ad), property, f"{tur}.{ad}")
                else:
                    self._imza(getattr(sinif, ad), f"{tur}.{ad}", *imza[:2], imza[3], yontem=True)

    def _imza(self, f, ad, enaz, encok, izinli, yontem=False):
        p = list(inspect.signature(f).parameters.values())[1 if yontem else 0:]
        konumlu = [x for x in p if x.kind in (x.POSITIONAL_ONLY, x.POSITIONAL_OR_KEYWORD)]
        for a in izinli or ():
            self.assertIn(a, [x.name for x in p], f"{ad}: {a} kitaplıkta yok")
        zorunlu = [x for x in konumlu if x.default is x.empty]
        self.assertEqual(len(zorunlu), enaz, ad)
        if encok is None:
            self.assertTrue(any(x.kind == x.VAR_POSITIONAL for x in p), ad)
        else:
            self.assertGreaterEqual(len(konumlu), encok, ad)


class Denetim(unittest.TestCase):
    def test_hatalar(self):
        self.assertIn("TYD0210", kodlar("kullan tarihh\n"))
        self.assertIn("TYD0306", kodlar("kullan dosya\nyazdır dosya.okuu(\"a\")\n"))
        self.assertIn("TYD0303", kodlar("kullan tarih\nyazdır tarih.oluştur(2026)\n"))
        self.assertIn("TYD0315", kodlar("kullan tarih\ng = tarih.bugün()\ng.yıl = 5\n"))
        self.assertIn("TYD0306", kodlar("kullan tarih\nyazdır tarih.bugün().yill\n"))
        self.assertIn("TYD0308", kodlar("kullan tarih\nyazdır tarih.bugün().ekle(ay: 1)\n"))
        self.assertEqual(kodlar("kullan veritabanı olarak vt\nv = vt.aç(\"a.db\")\n"
                                "yazdır v.sorgula(\"SELECT 1\")\n"), [])


class Calisma(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def test_dosya(self):
        cikti = calistir('''kullan dosya
dosya.yaz("not.txt", "merhaba")
dosya.ekle("not.txt", "ikinci")
dosya.ekle("not.txt", 3)
yazdır dosya.satırlar("not.txt")
yazdır dosya.var_mı("not.txt"), dosya.var_mı("yok.txt")
dosya.kaydet("puan.json", liste(1, 2.5, "üç", doğru))
yazdır dosya.yükle("puan.json")
dosya.klasör_yap("resimler")
yazdır dosya.içindekiler()
dosya.sil("not.txt")
yazdır dosya.var_mı("not.txt")
''', self.d)
        self.assertEqual(cikti, ['liste("merhaba", "ikinci", "3")', "doğru yanlış",
                                 'liste(1, 2.5, "üç", doğru)', 'liste("not.txt", "puan.json", "resimler")',
                                 "yanlış"])

    def test_tarih(self):
        cikti = calistir('''kullan tarih
g = tarih.oluştur(2026, 12, 3)
yazdır g, g.gün_adı, g.ay_adı, g.haftanın_günü
yazdır g.uzun()
yazdır g.ekle(gün: 30), g.ekle(saat: 14, dakika: 5)
yazdır g.gün_farkı(tarih.oluştur(2027, 1, 1)), g.önce_mi(tarih.oku("2027-01-01"))
yazdır tarih.oku("03.12.2026 14:30").saat_yazısı()
yazdır tarih.bugün().gün_farkı(tarih.şimdi())
''', self.d)
        self.assertEqual(cikti, ["03.12.2026 Perşembe Aralık 4", "3 Aralık 2026 Perşembe",
                                 "02.01.2027 03.12.2026 14:05", "29 doğru", "14:30", "0"])

    def test_tarih_hatalari(self):
        m = _kitaplik()
        with self.assertRaisesRegex(m.TydHatasi, "31.2.2026 diye bir tarih yok"):
            m.tarih.oluştur(2026, 2, 31)
        with self.assertRaisesRegex(m.TydHatasi, "okunamadı"):
            m.tarih.oku("dün")
        with self.assertRaisesRegex(m.TydHatasi, "değiştirilemez"):
            m.tarih.bugün().yıl = 3

    def test_veritabani(self):
        cikti = calistir('''kullan veritabanı
vt = veritabanı.aç("okul.db")
vt.çalıştır("CREATE TABLE IF NOT EXISTS öğrenci (ad TEXT, yaş INTEGER)")
vt.çalıştır("INSERT INTO öğrenci VALUES (?, ?)", "Ece", 9)
vt.çalıştır("INSERT INTO öğrenci VALUES (?, ?)", "Can", 11)
vt.sorgula("SELECT * FROM öğrenci WHERE yaş > ? ORDER BY ad", 8) içindeki her s için:
    yazdır s.ad, s.yaş
yazdır vt.ilk("SELECT ad FROM öğrenci WHERE yaş = 11")
yazdır vt.ilk("SELECT ad FROM öğrenci WHERE yaş = 50")
vt.kaydet("rekor", liste(120, "Ece"))
yazdır vt.al("rekor"), vt.al("yok", 0), vt.tablolar()
vt.kapat()
''', self.d)
        self.assertEqual(cikti, ["Can 11", "Ece 9", 'kayıt(ad: "Can")', "yok",
                                 'liste(120, "Ece") 0 liste("öğrenci")'])

    def test_veritabani_hatalari(self):
        m = _kitaplik()
        vt = m.veritabanı.aç(os.path.join(self.d, "a.db"))
        with self.assertRaisesRegex(m.TydHatasi, "\"kuş\" diye bir tablo yok"):
            vt.sorgula("SELECT * FROM kuş")
        with self.assertRaisesRegex(m.TydHatasi, "yazım yanlışı"):
            vt.çalıştır("SELEC 1")
        vt.kapat()


class _Sunucu(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/veri":
            govde = '{"ad": "Ece", "notlar": [90, 85], "sınıf": {"no": 4}}'.encode()
        elif self.path == "/yazi":
            govde = "Merhaba dünya".encode()
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(govde)

    def do_POST(self):
        uzunluk = int(self.headers["Content-Length"])
        govde = self.rfile.read(uzunluk)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"geldi: " + govde)

    def log_message(self, *a):
        pass


class Internet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = http.server.HTTPServer(("127.0.0.1", 0), _Sunucu)
        cls.adres = f"http://127.0.0.1:{cls.s.server_port}"
        threading.Thread(target=cls.s.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.s.shutdown()
        cls.s.server_close()

    def test_al_ve_gonder(self):
        d = tempfile.mkdtemp()
        cikti = calistir(f'''kullan internet
yazdır internet.al("{self.adres}/yazi")
v = internet.veri_al("{self.adres}/veri")
yazdır v.ad, v.notlar.öğe(2), v.sınıf.no
yazdır v
internet.indir("{self.adres}/yazi", "sayfa.txt")
yazdır internet.gönder("{self.adres}/", liste(1, 2))
''', d)
        self.assertEqual(cikti, ["Merhaba dünya", "Ece 85 4",
                                 'kayıt(ad: "Ece", notlar: liste(90, 85), sınıf: kayıt(no: 4))',
                                 "geldi: [1, 2]"])
        with open(os.path.join(d, "sayfa.txt"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "Merhaba dünya")

    def test_hatalar(self):
        m = _kitaplik()
        with self.assertRaisesRegex(m.TydHatasi, "sayfa bulunamadı \\(404\\)"):
            m.internet.al(self.adres + "/yok")
        with self.assertRaisesRegex(m.TydHatasi, "https:// ile başlamalı"):
            m.internet.al("ornek.com")
        with self.assertRaisesRegex(m.TydHatasi, "JSON"):
            m.internet.veri_al(self.adres + "/yazi")


if __name__ == "__main__":
    unittest.main()
