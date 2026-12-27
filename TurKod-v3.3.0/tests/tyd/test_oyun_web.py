"""Oyunun web sayfası: proje, sayfa, iletiler ve (Godot varsa) paketlenen oyunun aynı çalışması.

Web şablonu (turkod godot web) kuruluysa gerçek web çıktısı da alınır; yoksa o deneme atlanır."""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide import godot_yoneticisi as gy  # noqa: E402
from turkod_ide import platform_katmani, tyd_oyun_web, tyd_web  # noqa: E402
from turkod_ide.diller.tyd_dili import _cozumle_denetle  # noqa: E402
from tests.tyd.test_ara_temsil import PROGRAMLAR, python_ciktisi  # noqa: E402
from tests.tyd.test_oyun import _png  # noqa: E402

GODOT = platform_katmani.godot_bul()

OYUN = '''kullan oyun
kullan dosya
oyun.ekran("Işık & <Gölge>", genişlik: 480, yükseklik: 320)
yazdır oyun.genişlik(), oyun.yükseklik()
n = 2
a = oyun.resim("resim/kırmızı.png", 60, 60)
b = oyun.resim("kare{n}.png", 120, 60)
a.animasyon_ekle("yürü", liste("resim/kırmızı.png", "kare2.png"))
yazdır a.çarpıştı_mı(b), a, b
dosya.kaydet("rekor", 7)
yazdır dosya.yükle("rekor"), dosya.oku("rekor")
dosya.yaz("not.txt", "çok güzel")
yazdır dosya.oku("not.txt")
dene:
    c = oyun.resim("yok.png", 1, 1)
olmazsa:
    yazdır hata
oyun.bitir()
'''


class Temel(unittest.TestCase):
    def setUp(self):
        self.dizin = tempfile.mkdtemp(prefix="tyd_oyun_web_")
        self.addCleanup(shutil.rmtree, self.dizin, True)
        self.iletiler = []

    def yaz(self, kod, ad="ışık.tyd"):
        yol = os.path.join(self.dizin, ad)
        with open(yol, "w", encoding="utf-8") as f:
            f.write(kod)
        return yol

    def resimler(self):
        os.makedirs(os.path.join(self.dizin, "resim"))
        _png(os.path.join(self.dizin, "resim", "kırmızı.png"))
        _png(os.path.join(self.dizin, "kare2.png"))
        _png(os.path.join(self.dizin, "kare3.png"))
        _png(os.path.join(self.dizin, "başka.png"))

    def proje(self, kod):
        dosya = self.yaz(kod)
        agac, bilgi, ts = _cozumle_denetle(kod, self.dizin)
        self.assertEqual([t.metin() for t in ts if t.onem == "hata"], [])
        proje = os.path.join(self.dizin, "proje")
        tyd_oyun_web.web_projesi_yaz(agac, bilgi, proje, dosya, os.path.join(self.dizin, "şablon.zip"))
        return proje


class Motorsuz(Temel):
    def oku(self, *yol):
        with open(os.path.join(*yol), encoding="utf-8") as f:
            return f.read()

    def test_proje(self):
        self.resimler()
        p = self.proje(OYUN)
        s = self.oku(p, "project.godot")
        self.assertIn('window/stretch/mode="canvas_items"', s)
        self.assertIn("window/size/mode=0\n", s)
        on = self.oku(p, "export_presets.cfg")
        self.assertIn("variant/thread_support=false", on)
        self.assertRegex(on, r'custom_template/release="[^"\\]*şablon\.zip"')
        # Yazılan adlar ve "kare{n}.png" kalıbına uyanlar pakete girer; ilgisiz resim girmez.
        beklenen = {hashlib.md5(a.encode("utf-8")).hexdigest() + ".dat"
                    for a in ("resim/kırmızı.png", "kare2.png", "kare3.png")}
        self.assertEqual(set(os.listdir(os.path.join(p, "veri"))), beklenen)

    def test_sayfa(self):
        s = self.oku(self.proje(OYUN.split("n = 2")[0]), "sayfa.html")
        self.assertIn("<title>Işık &amp; &lt;Gölge&gt;</title>", s)
        self.assertNotIn("SAYFA_BASLIGI", s)
        self.assertEqual(sorted(set(re.findall(r"\$GODOT_\w+", s))),
                         ["$GODOT_CONFIG", "$GODOT_HEAD_INCLUDE", "$GODOT_URL"])
        self.assertIn('lang="tr"', s)
        self.assertIn('location.protocol === "file:"', s)        # çift tıklayana ne yapacağı söylenir
        self.assertIn("turkod web", s)
        node = shutil.which("node")
        if node:                                                 # sayfanın betiği yazım yanlışı içermiyor
            betik = os.path.join(self.dizin, "sayfa.js")
            with open(betik, "w", encoding="utf-8") as f:
                f.write(re.findall(r"<script>(.*?)</script>", s, re.S)[0].replace("$GODOT_CONFIG", "{}"))
            r = subprocess.run([node, "--check", betik], capture_output=True)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_eksikler_ne_yapilacagini_soyler(self):
        dosya = self.yaz('kullan oyun\nk = oyun.kare(1, 2)\n')
        with mock.patch.object(platform_katmani, "godot_bul", lambda: None):
            self.assertIsNone(tyd_web.web_yap(dosya, {}, self.iletiler.append))
        self.assertIn("turkod godot kur", self.iletiler[-1])
        with mock.patch.object(platform_katmani, "godot_bul", lambda: "godot"), \
                mock.patch.object(gy, "web_sablonu_yolu", lambda: None):
            self.assertIsNone(tyd_web.web_yap(dosya, {}, self.iletiler.append))
        self.assertIn("turkod godot web", self.iletiler[-1])

    def test_sunucu(self):
        """Kayıtlar adrese göre saklanır: aynı klasör hep aynı kapıda. wasm doğru türle gider."""
        for ad in ("index.html", "index.wasm"):
            with open(os.path.join(self.dizin, ad), "w") as f:
                f.write("x")
        s = tyd_web._sunucu_kur(self.dizin)
        kapi = s.server_address[1]
        threading.Thread(target=s.serve_forever, daemon=True).start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{kapi}/index.wasm", timeout=10) as r:
                self.assertEqual((r.headers["Content-Type"], r.headers["Cache-Control"]),
                                 ("application/wasm", "no-cache"))
            ikinci = tyd_web._sunucu_kur(self.dizin)             # kapı doluysa başka kapı bulunur
            self.assertNotEqual(ikinci.server_address[1], kapi)
            ikinci.server_close()
        finally:
            s.shutdown()
            s.server_close()
        s = tyd_web._sunucu_kur(self.dizin)
        self.assertEqual(s.server_address[1], kapi)
        s.server_close()

    def test_hazir_sayfa_yeniden_yapilmadan_acilir(self):
        acilan = []
        with mock.patch.object(tyd_web, "_sun_ve_ac", lambda k, yaz: acilan.append(k)):
            self.assertEqual(tyd_web.web_komutu([self.dizin, "--ac"], self.iletiler.append), 1)
            self.assertIn("index.html", self.iletiler[-1])
            open(os.path.join(self.dizin, "index.html"), "w").close()
            self.assertEqual(tyd_web.web_komutu([self.dizin, "--ac"], self.iletiler.append), 0)
        self.assertEqual(acilan, [os.path.abspath(self.dizin)])


@unittest.skipUnless(GODOT, "Godot kurulu değil")
class Paketlenen(Temel):
    """Paketlenen oyunda betikler ikili biçime çevrilir: çıktı yine Python'dakiyle aynı olmalı."""

    def calistir(self, kod):
        proje = self.proje(kod)
        pck = os.path.join(self.dizin, "oyun.pck")
        ek = platform_katmani.gizli_surec_ayarlari()
        r = subprocess.run([GODOT, "--headless", "--path", proje, "--export-pack", "Web", pck],
                           capture_output=True, timeout=120, **ek)
        self.assertTrue(os.path.isfile(pck), (r.stdout + r.stderr)[-2000:])
        shutil.rmtree(proje)
        r = subprocess.run([GODOT, "--headless", "--main-pack", pck], capture_output=True, encoding="utf-8",
                           errors="replace", timeout=120, cwd=self.dizin,
                           env=dict(os.environ, APPDATA=self.dizin, XDG_DATA_HOME=self.dizin), **ek)
        return "\n".join(s for s in r.stdout.splitlines()
                         if s and not s.startswith(("Godot Engine v", "OpenGL API", "Vulkan"))) + "\n", r.stderr

    def test_dosyalar_ve_olcu(self):
        self.resimler()
        cikti, hata = self.calistir(OYUN)
        self.assertEqual(cikti.splitlines(), [
            "480 320", "yanlış resim(60, 60) resim(120, 60)", "7 7", "çok güzel",
            '"yok.png" resmini açamadım.'], hata[-2000:])

    def test_kendi_godot_betigi(self):
        with open(os.path.join(self.dizin, "h.gd"), "w", encoding="utf-8") as f:
            f.write("extends Node\nfunc iki_kat(n: float) -> float:\n\treturn n * 2\nfunc ilk():\n\treturn self\n")
        with open(os.path.join(self.dizin, "b.tydk"), "w", encoding="utf-8") as f:
            f.write('köprü b\ngodot "h.gd"\nkomut ilk() -> Kutu = ilk\ntür Kutu = Node\n'
                    "    komut iki_kat(n: sayı) -> sayı = iki_kat\n")
        cikti, hata = self.calistir('kullan oyun\nkullan "b.tydk" olarak b\nyazdır b.ilk().iki_kat(4)\noyun.bitir()\n')
        self.assertEqual(cikti, "8\n", hata[-2000:])

    def test_python_ile_ayni(self):
        kod = "".join(PROGRAMLAR[a] for a in ("sayilar", "liste", "yazi", "dongu", "komut"))
        cikti, hata = self.calistir("kullan oyun\n" + kod + "oyun.bitir()\n")
        self.assertEqual(cikti, python_ciktisi(kod), hata[-2000:])

    @unittest.skipUnless(os.environ.get("TYD_WEB_SABLONU") or gy.web_sablonu_yolu(), "Web şablonu kurulu değil")
    def test_web_ciktisi(self):
        self.resimler()
        sablon = os.environ.get("TYD_WEB_SABLONU") or gy.web_sablonu_yolu()
        with mock.patch.object(gy, "web_sablonu_yolu", lambda: sablon):
            klasor = tyd_web.web_yap(self.yaz(OYUN), {}, self.iletiler.append)
        self.assertEqual(klasor, os.path.join(self.dizin, "ışık_web"), self.iletiler)
        adlar = set(os.listdir(klasor))
        self.assertLessEqual({"index.html", "index.js", "index.wasm", "index.pck"}, adlar)
        with open(os.path.join(klasor, "index.html"), encoding="utf-8") as f:
            s = f.read()
        self.assertIn("&lt;Gölge&gt;", s)
        self.assertNotIn("$GODOT", s)
        self.assertTrue(any("çift tıklamak yetmez" in m for m in self.iletiler))


if __name__ == "__main__":
    unittest.main()
