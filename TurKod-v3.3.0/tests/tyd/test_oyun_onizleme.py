"""Oyunların canlı önizlemesi: motor görünmeden açılır, kod değişince oyun çalışan motorda değişir.

Panelin yerine buradaki Panel geçer (aynı bağlantı dili: tyd_oyun_onizleme.dart). Godot yoksa
motorlu testler atlanır; motorsuz olanlar her yerde çalışır."""
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import zlib
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide import platform_katmani, tyd_oyun_onizleme  # noqa: E402
from turkod_ide.diller import tyd_dili  # noqa: E402
from tests.tyd.test_oyun import BOLUMLU, OYUN, UC_BOYUT  # noqa: E402

GODOT = platform_katmani.godot_bul()


def _png(en, renk):
    """Tek renkli küçük bir PNG resmi."""
    def parca(tur, veri):
        return (struct.pack(">I", len(veri)) + tur + veri
                + struct.pack(">I", zlib.crc32(tur + veri)))
    satirlar = (b"\0" + bytes(renk) * en) * en
    return (b"\x89PNG\r\n\x1a\n" + parca(b"IHDR", struct.pack(">IIBBBBB", en, en, 8, 2, 0, 0, 0))
            + parca(b"IDAT", zlib.compress(satirlar)) + parca(b"IEND", b""))


PNG = _png(16, (255, 0, 0))

TOP = '''kullan oyun
oyun.ekran("Top", genişlik: 800, yükseklik: 500, arka: "lacivert")
top = oyun.daire(400, 0, yarıçap: 15, renk: "sarı")
komut her_kare(süre):
    top.y = top.y + 250 * süre
    eğer top.y > 520:
        top.git(400, 0)
komut tuşa_basılınca(tuş):
    yazdır "bastın:", tuş, oyun.tuş(tuş), oyun.genişlik(), oyun.yükseklik()
'''


class Panel:
    """TürKod'daki önizleme panelinin yaptığını yapar."""

    def __init__(self, dosya="C:/oyunlar/deneme.tyd"):
        r = tyd_oyun_onizleme.motoru_hazirla(dosya)
        assert "komut" in r, r
        self.klasor = os.path.dirname(r["komut"][-1])
        self.kapi = socket.socket()
        self.kapi.bind(("127.0.0.1", 0))
        self.kapi.listen(1)
        self.kapi.settimeout(60)
        ortam = dict(os.environ, **r["ortam"], TYD_ONIZLEME=f"{self.kapi.getsockname()[1]}:gizli")
        self.surec = subprocess.Popen(r["komut"], cwd=r["cwd"], env=ortam, stdin=subprocess.PIPE,
                                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                      **platform_katmani.gizli_surec_ayarlari())
        self.cikti = []
        threading.Thread(target=lambda: self.cikti.extend(self.surec.stdout), daemon=True).start()
        try:
            self.hat, _ = self.kapi.accept()
        except OSError:
            self.surec.kill()
            raise AssertionError(b"".join(self.cikti).decode("utf-8", "replace"))
        self.hat.settimeout(30)
        self.no, self.kareler, self.iletiler, self.tampon = 0, [], [], b""

    def yolla(self, **m):
        self.hat.sendall((json.dumps(m, ensure_ascii=False) + "\n").encode("utf-8"))

    def _al(self, n):
        while len(self.tampon) < n:             # süre dolarsa gelen parça tamponda kalır
            x = self.hat.recv(65536)
            if not x:
                raise EOFError
            self.tampon += x
        return self.tampon[:n]

    def oyna(self, kod, dosya=None):
        r = tyd_dili.onizleme(kod, dosya)
        assert "oyun" in r, r
        self.no += 1
        self.kareler, self.iletiler = [], []
        self.yolla(oyun=r["oyun"]["kod"], no=self.no, al=1,
                   **{k: r["oyun"][k] for k in ("genişlik", "yükseklik")})

    def bekle(self, kosul, sure=20):
        bitis = time.time() + sure
        while not kosul():
            if time.time() > bitis:
                raise AssertionError(f"beklenen olmadı: {self.iletiler} {len(self.kareler)} kare "
                                     + b"".join(self.cikti).decode("utf-8", "replace")[-800:])
            tur, n = struct.unpack("<cI", self._al(5))
            veri = self._al(5 + n)[5:]
            self.tampon = self.tampon[5 + n:]
            if tur == b"K":
                self.kareler.append(veri)
                self.yolla(al=1)
            else:
                m = json.loads(veri)
                if m["no"] == self.no:
                    self.iletiler.append(m)
        return self

    def dinle(self, sure):
        """Bu süre boyunca gelenleri alır (hiçbir şey gelmeyebilir)."""
        bitis = time.time() + sure
        while time.time() < bitis:
            self.hat.settimeout(max(0.01, bitis - time.time()))
            try:
                self.bekle(lambda: time.time() >= bitis, sure + 5)
            except socket.timeout:
                pass
            finally:
                self.hat.settimeout(30)

    def yazilan(self):
        return [s for m in self.iletiler for s in m.get("yazdır", [])]

    def durum(self, ad):
        return next((m for m in self.iletiler if m.get("durum") == ad), None)

    def kapat(self):
        self.hat.close()
        self.kapi.close()
        try:
            return self.surec.wait(25)
        finally:
            self.surec.kill()
            self.surec.stdin.close()


def jpeg_boyutu(v):
    i = 2
    while v[i + 1] not in (0xC0, 0xC1, 0xC2):
        i += 2 + struct.unpack(">H", v[i + 2:i + 4])[0]
    y, g = struct.unpack(">HH", v[i + 5:i + 9])
    return g, y


class Motorsuz(unittest.TestCase):
    def test_oyunun_metni(self):
        with mock.patch.object(platform_katmani, "godot_bul", lambda: "godot"):
            r = tyd_dili.onizleme(TOP)
        self.assertEqual((r["hatalar"], r["ir"]), ([], None))
        self.assertIn("extends Node2D", r["oyun"]["kod"])
        self.assertEqual((r["oyun"]["genişlik"], r["oyun"]["yükseklik"]), (800, 500))

    def test_motor_yoksa_ne_yapilacagi_soylenir(self):
        with mock.patch.object(platform_katmani, "godot_bul", lambda: None):
            r = tyd_dili.onizleme(TOP)
            self.assertIn("turkod godot kur", r["bilgi"])
            self.assertTrue(r["motor_yok"])
            self.assertIn("turkod godot kur", tyd_oyun_onizleme.motoru_hazirla("a.tyd")["hata"])

    def test_yanlis_kod_motora_gitmez(self):
        r = tyd_dili.onizleme(TOP.replace("top.y > 520", "tpo.y > 520"))
        self.assertTrue(r["hatalar"])
        self.assertNotIn("oyun", r)

    def test_motorun_kendi_komutlarini_cagiran_oyun_izin_ister(self):
        """Köprülü oyun (ör. tarayıcıda adres açan) yazarken kendiliğinden çalıştırılmaz."""
        klasor = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, klasor, True)
        with open(os.path.join(klasor, "sistem.tydk"), "w", encoding="utf-8") as f:
            f.write("köprü sistem\ngodot OS\nkomut aç(adres: yazı) -> herhangi = shell_open\n")
        kod = 'kullan "sistem.tydk"\n' + TOP
        with mock.patch.object(platform_katmani, "godot_bul", lambda: "godot"):
            r = tyd_dili.onizleme(kod, os.path.join(klasor, "a.tyd"))
            self.assertTrue(r["oyun"]["izin"], r)
            self.assertFalse(tyd_dili.onizleme(TOP)["oyun"]["izin"])

    def test_motor_acilamazsa_klasor_kalmaz(self):
        with mock.patch.object(platform_katmani, "godot_bul", lambda: "olmayan_motor_programi"):
            r = tyd_oyun_onizleme.motoru_hazirla("a.tyd")
        klasor = os.path.dirname(r["komut"][-1])
        self.assertTrue(os.path.isfile(os.path.join(klasor, ".turkod_sahip")))
        s = subprocess.run(r["komut"], stdin=subprocess.DEVNULL, capture_output=True, timeout=30,
                           cwd=r["cwd"], **platform_katmani.gizli_surec_ayarlari())
        self.assertEqual(s.returncode, 1)
        self.assertIn(b"ERROR", s.stdout)
        self.assertFalse(os.path.exists(klasor))

    def test_baslatici_tek_basina_calisir(self):
        compile(tyd_oyun_onizleme.BASLATICI.replace("MOTOR", "'godot'"), "baslat.py", "exec")
        self.assertNotIn("turkod_ide", tyd_oyun_onizleme.BASLATICI)

    def test_kayitlar_asil_oyundan_ayri(self):
        with mock.patch.object(platform_katmani, "godot_bul", lambda: "godot"):
            r = tyd_oyun_onizleme.motoru_hazirla(os.path.join("oyunlar", "rekor oyunu.tyd"))
        klasor = os.path.dirname(r["komut"][-1])
        try:
            with open(os.path.join(klasor, "project.godot"), encoding="utf-8") as f:
                proje = f.read()
            self.assertIn('custom_user_dir_name="TurKod/oyun_onizleme/rekor oyunu - ', proje)
            self.assertNotIn("oyun_kayitlari", proje)
            self.assertNotIn("simge", proje)                    # klasörde olmayan dosya istenmez
            self.assertIn("file_logging/enable_file_logging.pc=false", proje)
        finally:
            shutil.rmtree(klasor)


@unittest.skipUnless(GODOT, "Godot kurulu değil")
class Motorlu(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panel = Panel()

    @classmethod
    def tearDownClass(cls):
        klasor = cls.panel.klasor
        kod = cls.panel.kapat()             # panel kapanınca motor kendisi kapanır, klasörü silinir
        assert kod == 0, (kod, b"".join(cls.panel.cikti)[-800:])
        assert not os.path.exists(klasor), klasor
        # Ses kartı olmayan bilgisayarda (Linux deneme makinesi) motorun ses hatası beklenir.
        hatalar = [h for h in re.findall(rb"ERROR: .*\n.*", b"".join(cls.panel.cikti)) if b"audio" not in h]
        assert not hatalar, hatalar

    def test_goruntu_ve_olcu(self):
        p = self.panel
        p.yolla(ölçü=[2000, 2000])
        p.oyna(TOP)
        p.bekle(lambda: len(p.kareler) >= 5)
        self.assertEqual(jpeg_boyutu(p.kareler[-1]), (800, 500))
        self.assertEqual(len(set(p.kareler)), len(p.kareler))      # top hareket ediyor; aynı kare yollanmaz
        p.yolla(ölçü=[400, 400])
        p.bekle(lambda: jpeg_boyutu(p.kareler[-1]) == (400, 250))

    def test_oyun_calisan_motorda_degisir(self):
        p = self.panel
        for renk in ("sarı", "kırmızı", "yeşil"):
            bas = time.time()
            p.oyna(TOP.replace("sarı", renk) + f'yazdır "{renk}"\n')
            p.bekle(lambda: renk in p.yazilan() and p.kareler)
            self.assertLess(time.time() - bas, 8)
        self.assertEqual(p.yazilan(), ["yeşil"])                    # öncekinden bir şey kalmaz

    def test_tuslar(self):
        p = self.panel
        p.oyna(TOP)
        p.bekle(lambda: p.kareler)
        for tus in ("sol", "boşluk", "a", "ş"):
            p.yolla(tuş=tus, bas=True)
            p.yolla(tuş=tus, bas=False)
        p.bekle(lambda: len(p.yazilan()) >= 4)
        self.assertEqual(p.yazilan(), [f"bastın: {t} doğru 800 500" for t in ("sol", "boşluk", "a", "ş")])

    def test_basili_tutulan_tus(self):
        p = self.panel
        p.oyna('kullan oyun\nönce = yanlış\nkomut her_kare(süre):\n    eğer oyun.tuş("sağ") <> önce:\n'
               '        önce = oyun.tuş("sağ")\n        yazdır önce\n')
        p.yolla(tuş="sağ", bas=True)
        p.bekle(lambda: p.yazilan() == ["doğru"])
        p.yolla(bırak=1)                                            # panel odağı kaybedince
        p.bekle(lambda: p.yazilan() == ["doğru", "yanlış"])

    def test_fare_ve_parmak(self):
        """Yer panelden oran olarak gelir; resim küçültülmüş olsa da oyunun kendi ölçüsüne çevrilir."""
        p = self.panel
        p.yolla(ölçü=[200, 200])
        p.oyna('kullan oyun\noyun.ekran("a", genişlik: 800, yükseklik: 400)\n'
               'top = oyun.daire(600, 100, yarıçap: 20)\noyun.ekran_tuşu("sol", 50, 350)\n'
               'komut ekrana_basılınca(x, y):\n    yazdır "bastı", x, y\n'
               'komut nesneye_basılınca(n):\n    yazdır n = top, oyun.basılı(), oyun.fare_x\n'
               'komut tuşa_basılınca(tuş):\n    yazdır tuş, oyun.basılı(), oyun.tuş("sol"), oyun.fare_x\n')
        p.bekle(lambda: p.kareler)
        p.yolla(fare=[0.25, 0.5])
        p.yolla(tuş="a", bas=True)
        p.yolla(tuş="a", bas=False)
        p.yolla(fare=[0.75, 0.25], bas=True)
        p.yolla(tuş="b", bas=True)
        p.yolla(fare=[0.75, 0.25], bas=False)
        p.yolla(fare=[0.0625, 0.875], bas=True, parmak=0)
        p.yolla(fare=[0.5, 0.5], bas=True, parmak=1)
        p.yolla(bırak=1)
        p.yolla(tuş="c", bas=True)
        p.bekle(lambda: len(p.yazilan()) >= 7)
        self.assertEqual(p.yazilan(), [
            "a yanlış yanlış 200", "bastı 600 100", "doğru doğru 600", "b doğru yanlış 600", "sol yanlış doğru 600",
            "bastı 400 200", "c yanlış yanlış 400"])

    def test_duraklatilinca_parmak_basili_kalmaz(self):
        p = self.panel
        p.oyna('kullan oyun\nönce = yanlış\nkomut her_kare(süre):\n    eğer oyun.basılı() <> önce:\n'
               '        önce = oyun.basılı()\n        yazdır önce\n')
        p.bekle(lambda: p.kareler)
        p.yolla(fare=[0.5, 0.5], bas=True)
        p.bekle(lambda: p.yazilan() == ["doğru"])
        p.yolla(duraklat=True)
        p.yolla(fare=[0.5, 0.5], bas=False)
        p.yolla(duraklat=False)
        p.bekle(lambda: p.yazilan() == ["doğru", "yanlış"])

    def test_hata_satiriyla_soylenir_motor_acik_kalir(self):
        p = self.panel
        p.oyna('kullan oyun\nx = 0\nkomut her_kare(süre):\n    yazdır 5 / x\n')
        p.bekle(lambda: p.durum("hata"))
        self.assertEqual((p.durum("hata")["satır"], p.durum("hata")["mesaj"]), (4, "Sıfıra bölünemez."))
        p.oyna(TOP + 'yazdır "sonraki oyun"\n')
        p.bekle(lambda: "sonraki oyun" in p.yazilan() and p.kareler)

    def test_oyun_bitince_motor_acik_kalir(self):
        p = self.panel
        p.oyna('kullan oyun\nyazdır "son"\noyun.bitir()\nyazdır "olmamalı"\n')
        p.bekle(lambda: p.durum("bitti"))
        self.assertEqual(p.yazilan(), ["son"])
        p.oyna(TOP)
        p.bekle(lambda: len(p.kareler) >= 2)

    def test_kendi_godot_betigi(self):
        """Köprünün yanındaki .gd önizlemede de çalışır; betik değişince yeni hâli yüklenir."""
        klasor = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, klasor, True)
        with open(os.path.join(klasor, "b.tydk"), "w", encoding="utf-8") as f:
            f.write('köprü b\ngodot "h.gd"\nkomut ver() -> sayı = ver\n')
        for n in (1, 2):
            with open(os.path.join(klasor, "h.gd"), "w", encoding="utf-8") as f:
                f.write(f"extends RefCounted\nfunc ver():\n\treturn {n}\n")
            self.panel.oyna('kullan oyun\nkullan "b.tydk" olarak b\nyazdır "betik", b.ver()\n',
                            os.path.join(klasor, "a.tyd"))
            self.panel.bekle(lambda: f"betik {n}" in self.panel.yazilan())

    def test_duraklat(self):
        p = self.panel
        p.oyna('kullan oyun\nn = 0\nkomut her_kare(süre):\n    n = n + 1\n    yazdır n\n')
        p.bekle(lambda: len(p.yazilan()) > 3)
        p.yolla(duraklat=True)
        p.dinle(0.5)
        duran = len(p.yazilan())
        p.dinle(0.7)
        self.assertEqual(len(p.yazilan()), duran)
        p.yolla(duraklat=False)
        p.bekle(lambda: len(p.yazilan()) > duran + 3)

    def test_uc_boyut_ve_fizik(self):
        p = self.panel
        p.oyna('kullan oyun3b\noyun3b.ekran("Üç", genişlik: 640, yükseklik: 360)\nz = oyun3b.zemin()\n'
               'k = oyun3b.küp(0, 1, 0, renk: "kırmızı")\nkomut her_kare(süre):\n    k.x = k.x + süre\n')
        p.bekle(lambda: len(p.kareler) >= 3)
        p.oyna('kullan oyun\ntop = oyun.daire(100, 0, fizik: "dinamik")\noyun.duvarlar()\n'
               'komut çarpışınca(a, b):\n    yazdır "çarptı", oyun.yükseklik()\n')
        p.bekle(lambda: "çarptı 540" in p.yazilan())

    def test_ornek_oyunlar(self):
        """Derslerdeki ve öteki testlerdeki oyunların hepsi önizlemede hatasız açılır."""
        klasor = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, klasor, True)
        for ad in ("a.png", "b.png", "k.png"):
            with open(os.path.join(klasor, ad), "wb") as f:
                f.write(PNG)
        from turkod_ide import ogrenme
        oyunlar = [("OYUN", OYUN), ("BOLUMLU", BOLUMLU), ("UC_BOYUT", UC_BOYUT)]
        for d in ogrenme.GOREVLER:
            if "kullan oyun" in d.get("cozum", ""):
                oyunlar.append((d["baslik"], d["cozum"]))
        self.assertGreater(len(oyunlar), 5)
        p = self.panel
        for ad, kod in oyunlar:
            with self.subTest(ad):
                p.oyna(kod, os.path.join(klasor, "oyun.tyd"))
                p.bekle(lambda: p.kareler)
                p.dinle(0.5)
                self.assertIsNone(p.durum("hata"), p.durum("hata"))
        self.assertNotIn(b"SCRIPT ERROR", b"".join(p.cikti))


@unittest.skipUnless(GODOT and os.name == "nt", "Windows'a özgü, Godot gerekir")
class Gorunmezlik(unittest.TestCase):
    def test_pencere_acilirken_de_gorunmez(self):
        """Motor açılırken görev çubuğunda simge belirip kayboluyordu: pencere bir an bile görünmemeli."""
        import ctypes
        from ctypes import wintypes
        u, gorunen, bitti = ctypes.windll.user32, set(), threading.Event()

        def bak(h, _):
            ad = ctypes.create_unicode_buffer(120)
            u.GetWindowTextW(wintypes.HWND(h), ad, 120)
            if "TurKod oyun onizlemesi" in ad.value and u.IsWindowVisible(wintypes.HWND(h)):
                gorunen.add(ad.value)
            return True
        kanca = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)(bak)

        def izle():
            while not bitti.is_set():
                u.EnumWindows(kanca, 0)
                time.sleep(0.003)
        izleyen = threading.Thread(target=izle)
        izleyen.start()
        try:
            p = Panel("gorunmez.tyd")
            try:
                p.oyna(TOP)
                p.bekle(lambda: len(p.kareler) > 5)
            finally:
                p.kapat()
        finally:
            bitti.set()
            izleyen.join()
        self.assertEqual(gorunen, set())


@unittest.skipUnless(GODOT, "Godot kurulu değil")
class Takilan(unittest.TestCase):
    def test_bitmeyen_dongu(self):
        p = Panel("dongu.tyd")
        try:
            p.oyna('kullan oyun\ni = 1\ni > 0 iken:\n    i = i + 1\n')
            p.bekle(lambda: p.durum("takıldı"), sure=30)
            self.assertIn(p.durum("takıldı")["satır"], (3, 4))
            p.surec.wait(15)                                       # motor kapandı, bilgisayar yorulmuyor
        finally:
            p.kapat()


if __name__ == "__main__":
    unittest.main()
