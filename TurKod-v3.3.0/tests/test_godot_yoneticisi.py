"""Godot yöneticisi: yerel bir deneme sunucusuyla indirme, doğrulama, kurma, kaldırma.

Gerçek internete çıkılmaz; veri klasörü geçici bir klasöre yönlendirilir.
"""
import hashlib
import http.server
import io
import os
import shutil
import sys
import tempfile
import time
import threading
import unittest
import zipfile
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide import godot_yoneticisi as gy  # noqa: E402
from turkod_ide import platform_katmani  # noqa: E402


class _Sessiz(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class _Aralikli(_Sessiz):
    """İstenen parçayı verebilen sunucu (GitHub gibi)."""
    verilen = 0

    def do_GET(self):
        aralik = self.headers.get("Range")
        if not aralik:
            return super().do_GET()
        with open(self.translate_path(self.path), "rb") as f:
            veri = f.read()
        bas, son = (int(x) for x in aralik.split("=")[1].split("-"))
        parca = veri[bas:son + 1]
        type(self).verilen += len(parca)
        self.send_response(206)
        self.send_header("Content-Range", f"bytes {bas}-{bas + len(parca) - 1}/{len(veri)}")
        self.send_header("Content-Length", str(len(parca)))
        self.end_headers()
        self.wfile.write(parca)


class GodotYoneticisi(unittest.TestCase):
    def setUp(self):
        self.veri = tempfile.mkdtemp(prefix="tyd_veri_")
        self.sunulan = tempfile.mkdtemp(prefix="tyd_sunucu_")
        self.paket = platform_katmani.godot_paketi(gy.SURUM)
        isleyici = lambda *a, **k: _Sessiz(*a, directory=self.sunulan, **k)  # noqa: E731
        self.sunucu = http.server.ThreadingHTTPServer(("127.0.0.1", 0), isleyici)
        self.sunucu.handle_error = lambda *a: None       # indirici bağlantıyı yarıda kapatabilir
        threading.Thread(target=self.sunucu.serve_forever, daemon=True).start()
        adres = f"http://127.0.0.1:{self.sunucu.server_address[1]}/{{dosya}}"
        self.yamalar = [mock.patch.dict(os.environ, {"TYD_GODOT_ADRES": adres}),
                        mock.patch.object(platform_katmani, "veri_klasoru", lambda *a: self.veri)]
        for y in self.yamalar:
            y.start()
        self.iletiler = []

    def tearDown(self):
        for y in self.yamalar:
            y.stop()
        self.sunucu.shutdown()
        self.sunucu.server_close()
        shutil.rmtree(self.veri, ignore_errors=True)
        shutil.rmtree(self.sunulan, ignore_errors=True)

    def paket_hazirla(self, dosyalar, ozet=None):
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as z:
            for ad, icerik in dosyalar.items():
                z.writestr(ad, icerik)
        veri = b.getvalue()
        with open(os.path.join(self.sunulan, self.paket), "wb") as f:
            f.write(veri)
        ozet = ozet or hashlib.sha512(veri).hexdigest()
        with open(os.path.join(self.sunulan, gy.OZETLER), "w") as f:
            f.write(f"{'0' * 128}  baska_dosya.zip\n{ozet}  {self.paket}\n")

    def godot_dosyalari(self):
        if os.name == "nt":
            return {f"Godot_v{gy.SURUM}_win64.exe": b"x", f"Godot_v{gy.SURUM}_win64_console.exe": b"y"}
        if sys.platform == "darwin":
            return {"Godot.app/Contents/MacOS/Godot": b"x"}
        return {self.paket[:-4]: b"x"}

    def test_kur_durum_kaldir(self):
        self.paket_hazirla(self.godot_dosyalari())
        self.assertEqual(gy.komut(["kur"], self.iletiler.append), 0, self.iletiler)
        yol = gy.kurulu()
        self.assertTrue(yol and os.path.isfile(yol))
        self.assertTrue(yol.startswith(self.veri))
        if os.name == "nt":
            self.assertTrue(yol.endswith("_console.exe"))      # çıktı için konsol sürümü
        self.assertTrue(any("Kuruldu" in m for m in self.iletiler))
        with mock.patch.dict(os.environ, {"TYD_GODOT": ""}):
            self.iletiler.clear()
            gy.komut(["durum"], self.iletiler.append)
        self.assertEqual(gy.komut(["kaldır"], self.iletiler.append), 0)
        self.assertIsNone(gy.kurulu())

    def test_ozet_tutmazsa_kurulmaz(self):
        self.paket_hazirla(self.godot_dosyalari(), ozet="ab" * 64)
        self.assertEqual(gy.komut(["kur"], self.iletiler.append), 1)
        self.assertIn("doğrulanamadı", self.iletiler[-1])
        self.assertIsNone(gy.kurulu())
        self.assertFalse(os.path.isdir(gy.klasor()))

    def test_zip_disina_yazamaz(self):
        self.paket_hazirla({"../kacak.txt": b"x", **self.godot_dosyalari()})
        self.assertEqual(gy.komut(["kur"], self.iletiler.append), 1)
        self.assertIn("güvensiz", self.iletiler[-1])
        self.assertFalse(os.path.exists(os.path.join(self.veri, "kacak.txt")))

    def test_ayni_anda_iki_kurulum_olmaz(self):
        self.paket_hazirla(self.godot_dosyalari())
        self.assertFalse(gy.kuruluyor())
        gorulen = []
        self.assertEqual(gy.komut(["kur"], lambda m: gorulen.append(gy.kuruluyor())), 0)
        self.assertTrue(gorulen[0])                        # önizleme paneli buna bakar
        self.assertFalse(gy.kuruluyor())
        gy.komut(["kaldır"], self.iletiler.append)
        with open(gy._kilit_yolu(), "w") as f:
            f.write(str(os.getpid()))
        self.assertEqual(gy.komut(["kur"], self.iletiler.append), 1)
        self.assertIn("zaten kuruluyor", self.iletiler[-1])
        eski = time.time() - 2 * 3600                      # yarıda kalmış kurulumun kilidi
        os.utime(gy._kilit_yolu(), (eski, eski))
        self.assertEqual(gy.komut(["kur"], self.iletiler.append), 0, self.iletiler)

    def test_motor_calisirken_kaldirma(self):
        self.paket_hazirla(self.godot_dosyalari())
        gy.komut(["kur"], self.iletiler.append)
        with mock.patch.object(gy.shutil, "rmtree", side_effect=PermissionError("kullanımda")):
            self.assertEqual(gy.komut(["kaldır"], self.iletiler.append), 1)
        self.assertIn("şu anda çalışıyor", self.iletiler[-1])

    def test_internet_yoksa_turkce(self):
        with mock.patch.dict(os.environ, {"TYD_GODOT_ADRES": "http://127.0.0.1:9/{dosya}"}):
            self.assertEqual(gy.komut(["kur"], self.iletiler.append), 1)
        self.assertIn("İnternete bağlanılamadı", self.iletiler[-1])

    def test_sablon_kur_yalnizca_bu_sistemi_saklar(self):
        ic, _hedef = platform_katmani.godot_disa_aktarma()
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:   # gerçek paket gibi sıkıştırılmış
            z.writestr(ic, b"calistirici")
            z.writestr("templates/baska_sistem.bin", b"x" * 1000)
            z.writestr("templates/version.txt", "4.6.2.stable")
        veri = b.getvalue()
        paket = gy.SABLON_PAKETI.format(surum=gy.SURUM)
        with open(os.path.join(self.sunulan, paket), "wb") as f:
            f.write(veri)
        with open(os.path.join(self.sunulan, gy.OZETLER), "w") as f:
            f.write(f"{hashlib.sha512(veri).hexdigest()}  {paket}\n")
        self.assertIsNone(gy.sablon_yolu())
        self.assertEqual(gy.komut(["şablon"], self.iletiler.append), 0, self.iletiler)
        yol = gy.sablon_yolu()
        self.assertTrue(yol and open(yol, "rb").read() == b"calistirici")
        self.assertEqual(os.listdir(os.path.dirname(yol)), [os.path.basename(yol)])
        # Godot yeniden kurulsa da şablon korunur
        self.paket_hazirla(self.godot_dosyalari())
        self.assertEqual(gy.komut(["kur"], self.iletiler.append), 0, self.iletiler)
        self.assertIsNotNone(gy.sablon_yolu())

    def sablon_paketi(self, web=b"web" * 5000):
        ic, _hedef = platform_katmani.godot_disa_aktarma()
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("templates/baska_sistem.bin", os.urandom(3_000_000))
            z.writestr(ic, b"calistirici")
            z.writestr(gy.WEB_SABLONU, web)
            z.writestr("templates/version.txt", "4.6.2.stable")
        veri = b.getvalue()
        paket = gy.SABLON_PAKETI.format(surum=gy.SURUM)
        with open(os.path.join(self.sunulan, paket), "wb") as f:
            f.write(veri)
        with open(os.path.join(self.sunulan, gy.OZETLER), "w") as f:
            f.write(f"{hashlib.sha512(veri).hexdigest()}  {paket}\n")

    def oku(self, yol):
        with open(yol, "rb") as f:
            return f.read()

    def test_sablon_kur_web_parcasini_da_saklar(self):
        self.sablon_paketi()
        self.assertIsNone(gy.web_sablonu_yolu())
        self.assertEqual(gy.komut(["şablon"], self.iletiler.append), 0, self.iletiler)
        self.assertEqual(self.oku(gy.web_sablonu_yolu()), b"web" * 5000)
        self.assertEqual(self.oku(gy.sablon_yolu()), b"calistirici")
        self.assertEqual(len(os.listdir(os.path.dirname(gy.sablon_yolu()))), 2)

    def test_web_sablonu_tek_basina(self):
        """Sunucu parça parça verebiliyorsa paketin yalnızca web parçası indirilir."""
        self.sablon_paketi()
        self.sunucu.RequestHandlerClass = lambda *a, **k: _Aralikli(*a, directory=self.sunulan, **k)
        _Aralikli.verilen = 0
        with mock.patch.dict(gy.WEB_SABLONU_OZETI,
                             {gy.SURUM: hashlib.sha512(b"web" * 5000).hexdigest()}, clear=True):
            self.assertEqual(gy.komut(["web"], self.iletiler.append), 0, self.iletiler)
        self.assertEqual(self.oku(gy.web_sablonu_yolu()), b"web" * 5000)
        self.assertLess(_Aralikli.verilen, 2_500_000)
        self.assertIsNone(gy.sablon_yolu())
        self.iletiler.clear()
        self.assertEqual(gy.komut(["web"], self.iletiler.append), 0)
        self.assertIn("zaten kurulu", self.iletiler[0])

    def test_web_sablonu_ozeti_tutmazsa_paketin_tamami_dogrulanir(self):
        """Parça veremeyen sunucu ya da tutmayan özet: paketin tamamı okunur, onun özeti denetlenir."""
        self.sablon_paketi()
        for isleyici in (_Sessiz, _Aralikli):
            self.sunucu.RequestHandlerClass = lambda *a, i=isleyici, **k: i(*a, directory=self.sunulan, **k)
            with mock.patch.dict(gy.WEB_SABLONU_OZETI, {gy.SURUM: "ab" * 64}, clear=True):
                self.assertEqual(gy.komut(["web"], self.iletiler.append), 0, self.iletiler)
            self.assertEqual(self.oku(gy.web_sablonu_yolu()), b"web" * 5000)
            os.remove(gy.web_sablonu_yolu())
        with open(os.path.join(self.sunulan, gy.OZETLER), "w") as f:
            f.write(f"{'ab' * 64}  {gy.SABLON_PAKETI.format(surum=gy.SURUM)}\n")
        self.assertEqual(gy.komut(["web"], self.iletiler.append), 1)
        self.assertIn("doğrulanamadı", self.iletiler[-1])
        self.assertIsNone(gy.web_sablonu_yolu())
        self.assertEqual(os.listdir(os.path.join(gy.klasor(), "sablon", gy.SURUM)), [])

    def test_web_sablonunun_ozeti_bu_surumde_yazili(self):
        self.assertRegex(gy.WEB_SABLONU_OZETI.get(gy.SURUM, ""), "^[0-9a-f]{128}$")

    def test_yardim(self):
        self.assertEqual(gy.komut(["yardım"], self.iletiler.append), 0)
        self.assertIn("godot kur", self.iletiler[0])


if __name__ == "__main__":
    unittest.main()
