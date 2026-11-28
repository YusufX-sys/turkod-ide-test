"""Kod çalıştırma uçtan uca (gerçek alt süreç): girdi_al / stdin, Türkçe çıktı
kodlaması, uzun çıktı, çıkış kodları, argümanlar, programın kendi klasöründe
çalışması, sonsuz döngüyü durdurma (süreç ağacı) ve yeniden çalıştırma.

Çalıştırma (proje kökünde):
    python -m unittest tests.test_calistirici_uctan_uca
"""
import contextlib
import io
import os
import queue
import shutil
import sys
import tempfile
import time
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

_SANAL_EV = tempfile.mkdtemp(prefix="turkod_calis_ev_")
import atexit  # noqa: E402
atexit.register(shutil.rmtree, _SANAL_EV, True)
for _degisken in ("USERPROFILE", "HOME", "LOCALAPPDATA"):
    os.environ[_degisken] = _SANAL_EV

with contextlib.redirect_stdout(io.StringIO()):
    from turkod_ide.ide_core import IDECore  # noqa: E402
from turkod_ide.calistirici import _surec_yasiyor  # noqa: E402

_CORE = None
_SURE = 90


def core():
    global _CORE
    if _CORE is None:
        with contextlib.redirect_stdout(io.StringIO()):
            _CORE = IDECore()
    return _CORE


def _bekle_kosul(kosul, sure=_SURE):
    son = time.monotonic() + sure
    while time.monotonic() < son:
        if kosul():
            return True
        time.sleep(0.1)
    return kosul()


class _Calisma:
    def __init__(self, test, kod, **kw):
        self.cikti = []
        self.bitti = queue.Queue()
        self.sonuc = core().kodu_calistir(kod, self.cikti.append, self.bitti.put, **kw)
        test.assertTrue(self.sonuc.get("ok"), self.sonuc)
        test.addCleanup(self._temizle)
        self.test = test

    def _temizle(self):
        c = core()
        proc = c._calistirma_process
        if proc is not None and proc.poll() is None and proc.pid == self.sonuc["pid"]:
            c.kodu_durdur()

    def cikis(self):
        try:
            return self.bitti.get(timeout=_SURE)
        except queue.Empty:
            self.test.fail(f"program {_SURE} sn içinde bitmedi; çıktı: {self.metin()[-300:]!r}")

    def metin(self):
        return "".join(self.cikti).replace("\r\n", "\n")


class GirdiCiktiTestleri(unittest.TestCase):
    def test_girdi_al_turkce_ve_emoji(self):
        c = _Calisma(self, "ad = girdi_al('Adın? ')\nyaş = girdi_al()\n"
                           "yazdır('Merhaba', ad, '|' + yaş + '|')\n")
        self.assertEqual(core().terminal_komut("  Çağrı Şükrü 😀 ")["kip"], "stdin")
        # Boş Enter da programa iletilir (eskiden reddediliyordu).
        self.assertEqual(core().terminal_komut("")["kip"], "stdin")
        self.assertEqual(c.cikis(), 0)
        self.assertEqual(c.metin(), "Adın? Merhaba   Çağrı Şükrü 😀  ||\n")

    def test_turkce_cikti_kodlamasi(self):
        c = _Calisma(self, "yazdır('ğüşıöç ĞÜŞİÖÇ € ✓ 😀')\n")
        self.assertEqual(c.cikis(), 0)
        self.assertEqual(c.metin(), "ğüşıöç ĞÜŞİÖÇ € ✓ 😀\n")

    def test_uzun_cikti_eksiksiz_ve_sirali(self):
        c = _Calisma(self, "için i içinde aralık(30000):\n    yazdır(i)\n")
        self.assertEqual(c.cikis(), 0)
        satirlar = c.metin().split("\n")
        self.assertEqual(satirlar[-1], "")
        self.assertEqual(satirlar[:-1], [str(i) for i in range(30000)])

    def test_bolunmus_cok_baytli_karakter_bozulmaz(self):
        # 4096 baytlık okuma sınırına denk gelen çok baytlı karakterler.
        c = _Calisma(self, "için i içinde aralık(3000):\n    yazdır('ş' * 7 + 'ğ😀', end='')\n")
        self.assertEqual(c.cikis(), 0)
        self.assertEqual(c.metin(), ("ş" * 7 + "ğ😀") * 3000)
        self.assertNotIn("\ufffd", c.metin())

    def test_argumanlar(self):
        c = _Calisma(self, "içe_aktar sys\nyazdır(sys.argv[1:])\n",
                     argumanlar=["bir", "iki üç", "ğ"])
        self.assertEqual(c.cikis(), 0)
        self.assertEqual(c.metin().strip(), "['bir', 'iki üç', 'ğ']")


class CikisKoduTestleri(unittest.TestCase):
    def test_normal_bitis_sifir(self):
        self.assertEqual(_Calisma(self, "x = 1\n").cikis(), 0)

    def test_sys_exit_kodu_iletilir(self):
        c = _Calisma(self, "içe_aktar sys\nyazdır('önce')\nsys.exit(3)\nyazdır('sonra')\n")
        self.assertEqual(c.cikis(), 3)
        self.assertEqual(c.metin().strip(), "önce")

    def test_yakalanmamis_hata_bir_ve_turkce_ileti(self):
        c = _Calisma(self, "liste = [1]\nyazdır(liste[5])\n")
        self.assertEqual(c.cikis(), 1)
        metin = c.metin()
        self.assertIn("Satır Numarası: 2", metin)
        self.assertNotIn("Traceback", metin)
        self.assertNotIn("IndexError", metin)

    def test_bos_ve_hatali_kod_baslatilmaz(self):
        self.assertEqual(core().kodu_calistir("  \n"),
                         {"ok": False, "hata": "Çalıştırılacak kod yok."})
        r = core().kodu_calistir("eğer x\n    yazdır(1)\n")
        self.assertFalse(r["ok"])
        self.assertEqual(r["hatalar"][0]["satir"], 1)


class KlasorTestleri(unittest.TestCase):
    def test_kayitli_dosya_kendi_klasorunde_calisir(self):
        klasor = tempfile.mkdtemp(prefix="turkod_calis_klasor ğ_")
        self.addCleanup(shutil.rmtree, klasor, True)
        with open(os.path.join(klasor, "veri.txt"), "w", encoding="utf-8") as f:
            f.write("içerik ğ")
        with open(os.path.join(klasor, "yardımcı.trpy"), "w", encoding="utf-8") as f:
            f.write("fonksiyon iki_kat(x):\n    döndür x * 2\n")
        ana = os.path.join(klasor, "ana.trpy")
        kod = ("içe_aktar yardımcı\n"
               "ile aç('veri.txt', kodlama='utf-8') olarak f:\n"
               "    yazdır(f.oku())\n"
               "yazdır(yardımcı.iki_kat(21))\n")
        c = _Calisma(self, kod, dosya=ana)
        self.assertEqual(c.cikis(), 0, c.metin())
        self.assertEqual(c.metin().split("\n")[:2], ["içerik ğ", "42"])


class DurdurmaTestleri(unittest.TestCase):
    def test_sonsuz_dongu_ve_alt_surec_birlikte_olur(self):
        klasor = tempfile.mkdtemp(prefix="turkod_calis_dur_")
        self.addCleanup(shutil.rmtree, klasor, True)
        pid_dosyasi = os.path.join(klasor, "torun.pid").replace("\\", "/")
        kod = ("içe_aktar subprocess, sys\n"
               "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])\n"
               f"ile aç('{pid_dosyasi}', 'w') olarak f:\n"
               "    f.write(metin(p.pid))\n"
               "x = 0\n"
               "döngü Doğru:\n"
               "    x = x + 1\n")
        c = _Calisma(self, kod)
        self.assertTrue(_bekle_kosul(lambda: os.path.exists(pid_dosyasi)
                                     and os.path.getsize(pid_dosyasi) > 0))
        with open(pid_dosyasi) as f:
            torun = int(f.read())
        self.assertTrue(_surec_yasiyor(torun))
        self.assertEqual(core().kodu_durdur(), {"ok": True})
        c.cikis()  # bitiş olayı gelir
        self.assertTrue(_bekle_kosul(lambda: not _surec_yasiyor(torun), 15),
                        "programın başlattığı alt süreç durdurulduktan sonra yaşıyor")
        self.assertTrue(_bekle_kosul(lambda: not _surec_yasiyor(c.sonuc["pid"]), 15))

    def test_yeniden_calistirma_eskisini_oldurur_bitis_olayi_karismaz(self):
        eski = _Calisma(self, "x = 0\ndöngü Doğru:\n    x = x + 1\n")
        yeni = _Calisma(self, "yazdır('yeni')\n")
        self.assertEqual(yeni.cikis(), 0)
        self.assertEqual(yeni.metin(), "yeni\n")
        self.assertTrue(_bekle_kosul(lambda: not _surec_yasiyor(eski.sonuc["pid"]), 15))
        # Öldürülen eski programın "bitti" olayı gönderilmez.
        time.sleep(0.5)
        self.assertTrue(eski.bitti.empty())

    def test_girdi_bekleyen_program_durdurulur(self):
        c = _Calisma(self, "x = girdi_al()\n")
        self.assertEqual(core().kodu_durdur(), {"ok": True})
        c.cikis()
        self.assertTrue(_bekle_kosul(lambda: not _surec_yasiyor(c.sonuc["pid"]), 15))


if __name__ == "__main__":
    unittest.main()
