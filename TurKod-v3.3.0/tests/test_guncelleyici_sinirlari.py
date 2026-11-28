"""Güncelleyicinin sınır durumları: sürüm karşılaştırma, latest.json alanları,
indirme (SHA, yarım dosya, yarış), indirme durumu. Ağ ve imza taklit edilir;
indirme klasörü geçici bir klasöre yönlendirilir.
"""
import contextlib
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

with contextlib.redirect_stdout(io.StringIO()):
    from turkod_ide import updater  # noqa: E402

_GERCEK_MEVCUT_SURUM = updater.mevcut_surum


class _Yanit(io.BytesIO):
    def __init__(self, veri, uzunluk="otomatik", hata_sonra=None):
        super().__init__(veri)
        self.headers = {} if uzunluk is None else {
            "Content-Length": str(len(veri)) if uzunluk == "otomatik" else uzunluk}
        self._hata_sonra = hata_sonra
        self._okunan = 0

    def read(self, n=-1):
        parca = super().read(n)
        self._okunan += len(parca)
        if self._hata_sonra is not None and self._okunan >= self._hata_sonra and parca:
            raise ConnectionResetError("bağlantı koptu")
        return parca

    def geturl(self):
        return "https://x"


def bildirim(**ek):
    m = {"version": "9.0.0", "url": "https://x/TurKod-Setup-9.0.0.exe", "sha256": "a" * 64,
         "size": 10, "notes": "yeni"}
    m.update(ek)
    return m


class _Taban(unittest.TestCase):
    def setUp(self):
        self.st = contextlib.ExitStack()
        self.addCleanup(self.st.close)
        self.st.enter_context(mock.patch.object(updater, "_imza_dogru_mu", return_value=True))
        self.mevcut = self.st.enter_context(
            mock.patch.object(updater, "mevcut_surum", return_value="4.0.0"))
        self.st.enter_context(mock.patch.object(sys, "platform", "win32"))
        self.kok = Path(tempfile.mkdtemp(prefix="turkod_gs_"))
        self.addCleanup(shutil.rmtree, self.kok, True)
        self.st.enter_context(mock.patch.object(updater, "indirme_klasoru",
                                                return_value=self.kok / "indir"))
        eski_indirme = dict(updater._indirme)
        eski_bildirim = updater._son_bildirim

        def geri():
            updater._indirme.clear()
            updater._indirme.update(eski_indirme)
            updater._son_bildirim = eski_bildirim
        self.addCleanup(geri)
        updater._indirme.clear()
        updater._indirme.update(durum="yok", indirilen=0, toplam=0, yol="", hata="", surum="")
        updater._son_bildirim = {}

    def kontrol(self, m, ham=None):
        veri = ham if ham is not None else json.dumps(m).encode("utf-8")
        with mock.patch.object(updater, "_https_ac",
                               side_effect=lambda url: _Yanit(b"imza" if url.endswith(".sig")
                                                              else veri)):
            return updater.kontrol_et()


class SurumKarsilastirmaTestleri(_Taban):
    def test_sayisal_karsilastirma(self):
        for mevcut, yeni, var in (("4.0.9", "4.0.10", True),
                                  ("4.0.10", "4.0.9", False),
                                  ("9.9.9", "10.0.0", True),
                                  ("4.0.0", "4.0.0", False),
                                  ("4.1.0", "4.0.99", False),
                                  ("4.0.0", "04.0.1", True),
                                  ("3.3.0", "4.0.0", True)):
            with self.subTest(mevcut=mevcut, yeni=yeni):
                self.mevcut.return_value = mevcut
                r = self.kontrol(bildirim(version=yeni))
                self.assertTrue(r["ok"], r)
                self.assertEqual(r["guncelleme_var"], var)
                self.assertEqual(r["kurulabilir"], var)

    def test_gecersiz_yeni_surum_reddedilir(self):
        for yeni in ("4.1", "4.1.0-beta", "4.1.0.1", "v4.1.0", "", "4.1.x", " 4.1.0",
                     "4.1.0;rm", 410):
            with self.subTest(yeni=yeni):
                r = self.kontrol(bildirim(version=yeni))
                self.assertFalse(r["ok"])
                self.assertEqual(r["hata"], "Güncelleme bilgisi geçersiz.")

    def test_bozuk_mevcut_surum_guncelleme_yok_der_cokmez(self):
        for mevcut in ("", "dev", "4.0.0-beta", "4.0"):
            with self.subTest(mevcut=mevcut):
                self.mevcut.return_value = mevcut
                r = self.kontrol(bildirim())
                self.assertTrue(r["ok"])
                self.assertFalse(r["guncelleme_var"])
                self.assertFalse(r["kurulabilir"])
                self.assertEqual(updater._son_bildirim, {})

    def test_mevcut_surum_dosyasi(self):
        # Gerçek işlev (taklit edilmemiş): surum.txt okunamıyorsa ya da boşsa 0.0.0.
        with mock.patch.object(Path, "read_text", side_effect=OSError("yok")):
            self.assertEqual(_GERCEK_MEVCUT_SURUM(), "0.0.0")
        with mock.patch.object(Path, "read_text", return_value="  \n"):
            self.assertEqual(_GERCEK_MEVCUT_SURUM(), "0.0.0")
        with mock.patch.object(Path, "read_text", return_value="4.2.1\n"):
            self.assertEqual(_GERCEK_MEVCUT_SURUM(), "4.2.1")


class LatestJsonAlanlariTestleri(_Taban):
    def test_eksik_ya_da_yanlis_turlu_alanlar(self):
        for ad, ham in (
                ("json değil", b"<html>hata</html>"),
                ("utf-8 değil", b"\xff\xfe{}"),
                ("liste", b"[1, 2]"),
                ("version yok", json.dumps({"url": "https://x", "sha256": "a" * 64}).encode()),
                ("sha yok", json.dumps({"version": "9.0.0", "url": "https://x"}).encode()),
                ("url yok, platformda", json.dumps({
                    "version": "9.0.0", "platforms": {"windows": {"sha256": "a" * 64}}}).encode()),
                ("platform girdisi metin", json.dumps({
                    "version": "9.0.0", "platforms": {"windows": "https://x"},
                    "url": "https://x/a.exe", "sha256": "a" * 64}).encode())):
            with self.subTest(ad):
                r = self.kontrol(None, ham=ham)
                if ad == "platform girdisi metin":
                    # platforms["windows"] sözlük değilse eski üst düzey alanlara düşülür.
                    self.assertTrue(r["ok"], r)
                    continue
                self.assertFalse(r["ok"], r)
                self.assertIn(r["hata"], ("Güncelleme bilgisi okunamadı.",
                                          "Güncelleme bilgisi geçersiz."))

    def test_sha_ve_url_denetimi(self):
        for ad, ek in (("kısa sha", {"sha256": "a" * 63}),
                       ("hex olmayan sha", {"sha256": "g" * 64}),
                       ("http", {"url": "http://x/a.exe"}),
                       ("file", {"url": "file:///C:/a.exe"}),
                       ("boş url", {"url": ""})):
            with self.subTest(ad):
                r = self.kontrol(bildirim(**ek))
                self.assertFalse(r["ok"])
                self.assertEqual(r["hata"], "Güncelleme bilgisi geçersiz.")

    def test_buyuk_harfli_sha_kucultulur_https_buyuk_harf_kabul(self):
        r = self.kontrol(bildirim(sha256="ABCDEF" + "0" * 58, url="HTTPS://x/a.exe"))
        self.assertTrue(r["kurulabilir"], r)
        self.assertEqual(updater._son_bildirim["sha256"], "abcdef" + "0" * 58)

    def test_bozuk_boyut_sifir_sayilir(self):
        for boyut in ("abc", None, [], {}):
            with self.subTest(boyut=boyut):
                self.kontrol(bildirim(size=boyut))
                self.assertEqual(updater._son_bildirim["size"], 0)

    def test_notlar_kirpilir_ve_metne_cevrilir(self):
        r = self.kontrol(bildirim(notes="ş" * 5000))
        self.assertEqual(len(r["notlar"]), 2000)
        r = self.kontrol(bildirim(notes=None))
        self.assertEqual(r["notlar"], "None")
        r = self.kontrol({k: v for k, v in bildirim().items() if k != "notes"})
        self.assertEqual(r["notlar"], "")

    def test_imza_bozuksa_onceki_bildirim_kullanilmaz(self):
        self.kontrol(bildirim())
        self.assertTrue(updater._son_bildirim)
        with mock.patch.object(updater, "_imza_dogru_mu", return_value=False):
            with mock.patch.object(updater, "_https_ac",
                                   side_effect=lambda url: _Yanit(b"{}")):
                r = updater._yeni_bildirim_hazirla()
        self.assertFalse(r["ok"])
        self.assertEqual(r["hata"], "Güncelleme bilgisinin imzası geçersiz.")

    def test_ag_hatasi(self):
        with mock.patch.object(updater, "_https_ac", side_effect=OSError("çevrimdışı")):
            r = updater.kontrol_et()
        self.assertFalse(r["ok"])
        self.assertIn("ulaşılamadı", r["hata"])

    def test_https_ac_http_ve_yonlendirme_reddeder(self):
        with self.assertRaises(ValueError):
            updater._https_ac("http://x/latest.json")
        yanit = mock.Mock()
        yanit.geturl.return_value = "http://kotu/latest.json"
        with mock.patch.object(updater.urllib.request, "urlopen", return_value=yanit):
            with self.assertRaises(ValueError):
                updater._https_ac("https://x/latest.json")
        yanit.close.assert_called_once()


class PaketSecimiSinirTestleri(_Taban):
    def test_her_platform_anahtari_kendi_paketini_alir(self):
        platformlar = {
            "windows": {"url": "https://x/w.exe", "sha256": "1" * 64, "size": 1},
            "linux-x86_64": {"url": "https://x/l.AppImage", "sha256": "2" * 64, "size": 2},
            "linux-aarch64": {"url": "https://x/la.AppImage", "sha256": "3" * 64, "size": 3},
            "macos-arm64": {"url": "https://x/m.dmg", "sha256": "4" * 64, "size": 4},
            "macos-x86_64": {"url": "https://x/mx.dmg", "sha256": "5" * 64, "size": 5},
        }
        m = {"version": "9.0.0", "platforms": platformlar}
        for sistem, makine, anahtar in (("win32", "ARM64", "windows"),
                                        ("linux", "x86_64", "linux-x86_64"),
                                        ("linux", "AMD64", "linux-x86_64"),
                                        ("linux", "aarch64", "linux-aarch64"),
                                        ("darwin", "arm64", "macos-arm64"),
                                        ("darwin", "x86_64", "macos-x86_64")):
            with self.subTest(sistem=sistem, makine=makine), \
                    mock.patch.object(sys, "platform", sistem), \
                    mock.patch.object(updater.platform, "machine", return_value=makine):
                self.assertEqual(updater._paket_sec(m), platformlar[anahtar])

    def test_platforms_sozluk_degilse_eski_bicim(self):
        m = {"version": "9.0.0", "url": "https://x/a.exe", "sha256": "a" * 64,
             "platforms": ["windows"]}
        self.assertIs(updater._paket_sec(m), m)
        with mock.patch.object(sys, "platform", "linux"):
            self.assertIsNone(updater._paket_sec(m))


class IndirmeTestleri(_Taban):
    VERI = b"kurulum-icerigi" * 1000

    def m(self, **ek):
        d = {"version": "9.0.0", "url": "https://x/s.exe",
             "sha256": hashlib.sha256(self.VERI).hexdigest(), "size": len(self.VERI),
             "tur": "setup"}
        d.update(ek)
        return d

    def indir(self, m, yanit, ilerleme=None):
        with mock.patch.object(updater, "_https_ac", return_value=yanit):
            return updater._indir(m, ilerleme)

    def klasor(self):
        return sorted(p.name for p in (self.kok / "indir").iterdir())

    def test_basarili_indirme_hedefe_tasinir(self):
        adimlar = []
        r = self.indir(self.m(), _Yanit(self.VERI), lambda a, b: adimlar.append((a, b)))
        self.assertTrue(r["ok"], r)
        self.assertEqual(Path(r["yol"]).name, "TurKod-Setup-9.0.0.exe")
        self.assertEqual(Path(r["yol"]).read_bytes(), self.VERI)
        self.assertEqual(self.klasor(), ["TurKod-Setup-9.0.0.exe"])
        self.assertEqual(adimlar[0], (0, len(self.VERI)))
        self.assertEqual(adimlar[-1], (len(self.VERI), len(self.VERI)))

    def test_sha_uyusmazsa_dosya_birakilmaz(self):
        r = self.indir(self.m(sha256="0" * 64), _Yanit(self.VERI))
        self.assertFalse(r["ok"])
        self.assertIn("SHA-256", r["hata"])
        self.assertEqual(self.klasor(), [])

    def test_baglanti_koparsa_yarim_dosya_silinir(self):
        r = self.indir(self.m(), _Yanit(self.VERI, hata_sonra=100))
        self.assertFalse(r["ok"])
        self.assertIn("İndirme başarısız", r["hata"])
        self.assertEqual(self.klasor(), [])

    def test_content_length_bozuksa_bildirimdeki_boyut(self):
        for uzunluk in ("abc", None, "0"):
            with self.subTest(uzunluk=uzunluk):
                adimlar = []
                r = self.indir(self.m(), _Yanit(self.VERI, uzunluk=uzunluk),
                               lambda a, b: adimlar.append(b))
                self.assertTrue(r["ok"], r)
                self.assertEqual(adimlar[0], len(self.VERI))

    def test_eski_kurulum_kilitliyse_dogrulanmis_gecici_dosya_kullanilir(self):
        with mock.patch.object(Path, "replace", side_effect=PermissionError("kilitli")):
            r = self.indir(self.m(), _Yanit(self.VERI))
        self.assertTrue(r["ok"], r)
        self.assertTrue(r["yol"].endswith(".part"))
        self.assertEqual(Path(r["yol"]).read_bytes(), self.VERI)

    def test_tur_uzantilari(self):
        for tur, ad in (("setup", "TurKod-Setup-9.0.0.exe"), ("appimage", "TurKod-9.0.0.AppImage"),
                        ("dmg", "TurKod-9.0.0.dmg"), (None, "TurKod-Setup-9.0.0.exe")):
            with self.subTest(tur=tur):
                r = self.indir(self.m(tur=tur), _Yanit(self.VERI))
                self.assertEqual(Path(r["yol"]).name, ad)

    def test_indirilen_dosya_temizlikte_eslesir(self):
        """İndirmenin ürettiği her ad (yarım dosya dahil) temizliğin desenine uyar."""
        for ad in ("TurKod-Setup-9.0.0.exe", "TurKod-9.0.0.AppImage", "TurKod-9.0.0.dmg",
                   f"TurKod-Setup-9.0.0.{threading.get_ident()}.part",
                   f"TurKod-9.0.0.{threading.get_ident()}.part"):
            with self.subTest(ad=ad):
                self.assertIsNotNone(updater._KURULUM_ADI.match(ad))


class IndirmeYarisiTestleri(_Taban):
    def test_iki_hizli_tiklama_tek_indirme(self):
        olay = threading.Event()
        cagri = []

        def hazirla():
            cagri.append(1)
            olay.wait(5)
            return {"ok": False, "hata": "yok"}

        with mock.patch.object(updater, "_yeni_bildirim_hazirla", side_effect=hazirla):
            t = threading.Thread(target=updater.indir_baslat)
            t.start()
            for _ in range(200):
                if cagri:
                    break
                threading.Event().wait(0.01)
            ikinci = updater.indir_baslat()
            olay.set()
            t.join(5)
        self.assertEqual(ikinci, {"ok": True, "durum": "indiriyor"})
        self.assertEqual(len(cagri), 1)

    def test_kontrol_basarisizsa_onceki_bitmis_indirme_korunur(self):
        updater._indirme.update(durum="bitti", yol="C:/x/TurKod-Setup-5.0.0.exe",
                                sha256="b" * 64, surum="5.0.0")
        with mock.patch.object(updater, "_yeni_bildirim_hazirla",
                               return_value={"ok": False, "hata": "çevrimdışı"}):
            r = updater.indir_baslat()
        self.assertFalse(r["ok"])
        d = updater.indir_durum()
        self.assertEqual((d["durum"], d["surum"], d["sha256"]), ("bitti", "5.0.0", "b" * 64))

    def test_kontrol_istisnasi_durumu_asili_birakmaz(self):
        with mock.patch.object(updater, "_yeni_bildirim_hazirla",
                               side_effect=RuntimeError("beklenmedik")):
            r = updater.indir_baslat()
        self.assertFalse(r["ok"])
        self.assertNotEqual(updater.indir_durum()["durum"], "indiriyor")

    def test_indirme_istisnasi_hata_durumuna_gecer(self):
        m = {"version": "9.0.0", "url": "https://x", "sha256": "a" * 64, "size": 3,
             "tur": "setup"}
        bitti = threading.Event()
        with mock.patch.object(updater, "_yeni_bildirim_hazirla",
                               return_value={"ok": True, "bildirim": m}), \
                mock.patch.object(updater, "_indir", side_effect=RuntimeError("disk dolu")), \
                mock.patch.object(updater.threading, "Thread") as Thread:
            Thread.return_value.start.side_effect = lambda: (
                Thread.call_args.kwargs["target"](), bitti.set())
            r = updater.indir_baslat()
        self.assertTrue(r["ok"])
        self.assertTrue(bitti.is_set())
        d = updater.indir_durum()
        self.assertEqual(d["durum"], "hata")
        self.assertIn("disk dolu", d["hata"])

    def test_basarili_indirme_sonrasi_dogrulama_ve_degisiklik(self):
        veri = b"kurulum"
        m = {"version": "9.0.0", "url": "https://x", "sha256": hashlib.sha256(veri).hexdigest(),
             "size": len(veri), "tur": "setup"}
        with mock.patch.object(updater, "_yeni_bildirim_hazirla",
                               return_value={"ok": True, "bildirim": m}), \
                mock.patch.object(updater, "_https_ac", return_value=_Yanit(veri)), \
                mock.patch.object(updater.threading, "Thread") as Thread:
            Thread.return_value.start.side_effect = lambda: Thread.call_args.kwargs["target"]()
            updater.indir_baslat()
        d = updater.indir_durum()
        self.assertEqual(d["durum"], "bitti", d)
        self.assertEqual(updater.kurulum_dogrula(d["yol"]), {"ok": True})
        # Büyük/küçük harf ve göreli yol farkı aynı dosya sayılır (Windows).
        # (Göreli yol yerine "klasör/./dosya" yazımı: CI'da geçici klasör başka
        # sürücüde olunca relpath hata veriyordu.)
        dolayli = os.path.join(os.path.dirname(d["yol"]), ".", os.path.basename(d["yol"]))
        self.assertEqual(updater.kurulum_dogrula(dolayli), {"ok": True})
        self.assertFalse(updater.kurulum_dogrula(d["yol"] + ".baska")["ok"])
        self.assertFalse(updater.kurulum_dogrula("")["ok"])
        Path(d["yol"]).write_bytes(b"KURULUM")
        self.assertEqual(updater.kurulum_dogrula(d["yol"]), updater._DEGISMIS)
        os.remove(d["yol"])
        self.assertFalse(updater.kurulum_dogrula(d["yol"])["ok"])


if __name__ == "__main__":
    unittest.main()
