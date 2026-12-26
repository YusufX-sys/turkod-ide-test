"""İmza zinciri uçtan uca: geçici bir RSA anahtar çiftiyle imzala, doğrula, kurcala.

turkod_ide/signing.py (çalışma anında manifest doğrulama), manifest_imzala.py
(paket manifesti), kaynak_imzala.py (kaynak manifesti) ve güncelleyicinin
latest.json imzası. Gerçek özel anahtar kullanılmaz; signing.py'deki public key
yalnızca test süresince geçici anahtarla değiştirilir. Ağ kullanılmaz.
"""
import base64
import contextlib
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from cryptography.hazmat.primitives import hashes, serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import padding, rsa  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    from turkod_ide import signing, updater  # noqa: E402
    from turkod_ide.signing import DijitalImza  # noqa: E402
    import manifest_imzala  # noqa: E402
    import kaynak_imzala  # noqa: E402

_PSS = padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH)


def _anahtar_uret():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _public_pem(anahtar):
    return anahtar.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo).decode("ascii").strip()


def _private_pem(anahtar):
    return anahtar.private_bytes(serialization.Encoding.PEM,
                                 serialization.PrivateFormat.PKCS8,
                                 serialization.NoEncryption())


def _parmak_izi(anahtar):
    der = anahtar.public_key().public_bytes(serialization.Encoding.DER,
                                            serialization.PublicFormat.SubjectPublicKeyInfo)
    return hashlib.sha256(der).hexdigest()


def _imzala_bayt(anahtar, veri):
    return base64.b64encode(anahtar.sign(veri, _PSS, hashes.SHA256())).decode("ascii")


class _AnahtarliTaban(unittest.TestCase):
    """Geçici anahtar çifti; signing.py'deki public key test süresince onunla değişir."""

    @classmethod
    def setUpClass(cls):
        cls.anahtar = _anahtar_uret()
        cls.yabanci = _anahtar_uret()

    def setUp(self):
        self.kok = Path(tempfile.mkdtemp(prefix="turkod_imza_"))
        self.addCleanup(shutil.rmtree, self.kok, True)
        self.paket = self.kok / "paket"
        self.paket.mkdir()
        st = contextlib.ExitStack()
        self.addCleanup(st.close)
        st.enter_context(mock.patch.object(DijitalImza, "TURKOD_PUBLIC_KEY",
                                           _public_pem(self.anahtar)))
        # Sınıf düzeyindeki önbellekler test başına temiz başlar ve geri yüklenir.
        st.enter_context(mock.patch.object(DijitalImza, "_public_key", None))
        st.enter_context(mock.patch.object(DijitalImza, "_sonuc_onbellek", None))
        st.enter_context(mock.patch.object(DijitalImza, "_hash_onbellek", {}))
        st.enter_context(mock.patch.object(
            DijitalImza, "_candidate_dirs", staticmethod(lambda: [self.paket])))
        self.ozel_yol = self.kok / "ozel.pem"
        self.ozel_yol.write_bytes(_private_pem(self.anahtar))
        self.yabanci_yol = self.kok / "yabanci.pem"
        self.yabanci_yol.write_bytes(_private_pem(self.yabanci))

    # -- yardımcılar -------------------------------------------------------
    def dosya(self, rel, icerik=b"merhaba\n"):
        yol = self.paket / rel
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_bytes(icerik)
        return yol

    def manifest_imzala(self, anahtar_yolu=None, haric=()):
        with contextlib.redirect_stdout(io.StringIO()):
            manifest_imzala.imzala(str(self.paket), "9.9.9", str(anahtar_yolu or self.ozel_yol),
                                   list(haric), onbellek_yolu=self.kok / "onbellek.json")

    def elle_manifest(self, girisler, anahtar=None, surum="1.0.0"):
        """manifest_imzala'yı atlayarak (imzalayanın hatasını taklit eden) elle manifest."""
        veri = json.dumps({"version": surum, "files": girisler}, indent=2).encode("utf-8")
        (self.paket / DijitalImza.MANIFEST_ADI).write_bytes(veri)
        (self.paket / DijitalImza.SIG_ADI).write_text(
            _imzala_bayt(anahtar or self.anahtar, veri), encoding="utf-8")

    def giris(self, rel):
        veri = (self.paket / rel).read_bytes()
        return {"path": rel, "sha256": hashlib.sha256(veri).hexdigest(), "size": len(veri)}

    def dogrula(self, zorla=False):
        return DijitalImza.dogrula(zorla=zorla)


# ==========================================================================
# signing.py: çalışma anında doğrulama
# ==========================================================================
class CalismaAniDogrulamaTestleri(_AnahtarliTaban):
    def setUp(self):
        super().setUp()
        self.dosya("a.py", b"print('a')\n")
        self.dosya("alt/b.py", b"print('b')\n")
        self.dosya("alt/derin/c.bin", bytes(range(256)) * 10)
        self.dosya("d.txt", "çğıöşü İĞ\n".encode("utf-8"))

    def test_uctan_uca_dogrulanir(self):
        self.manifest_imzala()
        ok, mesaj, detay = self.dogrula()
        self.assertTrue(ok, (mesaj, detay))
        self.assertIn("version=9.9.9", detay)
        self.assertIn("file_count=4", detay)

    def test_ayni_boyutta_kurcalanmis_dosya_reddedilir(self):
        self.manifest_imzala()
        self.dosya("a.py", b"print('X')\n")   # aynı boyut, farklı içerik
        ok, mesaj, detay = self.dogrula()
        self.assertFalse(ok)
        self.assertEqual(mesaj, "Dosya hash değeri değişmiş")
        self.assertEqual(detay, "a.py")

    def test_boyutu_degisen_dosya_reddedilir(self):
        self.manifest_imzala()
        self.dosya("alt/b.py", b"print('b')\nimport os\n")
        ok, mesaj, _ = self.dogrula()
        self.assertFalse(ok)
        self.assertEqual(mesaj, "Dosya boyutu değişmiş")

    def test_eksik_dosya_reddedilir(self):
        self.manifest_imzala()
        (self.paket / "alt" / "derin" / "c.bin").unlink()
        ok, mesaj, detay = self.dogrula()
        self.assertFalse(ok)
        self.assertEqual(mesaj, "Eksik dosya")
        self.assertEqual(detay, "alt/derin/c.bin")

    def test_dosyanin_yerine_klasor_reddedilir(self):
        self.manifest_imzala()
        (self.paket / "a.py").unlink()
        (self.paket / "a.py").mkdir()
        ok, mesaj, _ = self.dogrula()
        self.assertFalse(ok)
        self.assertEqual(mesaj, "Eksik dosya")

    def test_yanlis_anahtarla_imzalanmis_manifest_reddedilir(self):
        self.elle_manifest([self.giris("a.py")], anahtar=self.yabanci)
        ok, mesaj, _ = self.dogrula()
        self.assertFalse(ok)
        self.assertEqual(mesaj, "Manifest imzası geçersiz")

    def test_manifestte_tek_bayt_degisince_imza_tutmaz(self):
        self.manifest_imzala()
        m = self.paket / DijitalImza.MANIFEST_ADI
        veri = bytearray(m.read_bytes())
        i = veri.index(b"9.9.9")
        veri[i] = ord("8")                       # sürüm 8.9.9 yapılır
        m.write_bytes(bytes(veri))
        ok, mesaj, _ = self.dogrula()
        self.assertFalse(ok)
        self.assertEqual(mesaj, "Manifest imzası geçersiz")

    def test_crlfye_cevrilmis_manifest_reddedilir(self):
        """Git autocrlf manifesti CRLF'ye çevirirse imza tutmamalı (sessizce geçmemeli)."""
        self.manifest_imzala()
        m = self.paket / DijitalImza.MANIFEST_ADI
        m.write_bytes(m.read_bytes().replace(b"\n", b"\r\n"))
        ok, mesaj, _ = self.dogrula()
        self.assertFalse(ok)
        self.assertEqual(mesaj, "Manifest imzası geçersiz")

    def test_bos_imza_dosyasi(self):
        self.manifest_imzala()
        (self.paket / DijitalImza.SIG_ADI).write_text("  \n", encoding="utf-8")
        ok, mesaj, _ = self.dogrula()
        self.assertFalse(ok)
        self.assertEqual(mesaj, "İmza dosyası boş")

    def test_bozuk_ve_kesik_imza_reddedilir(self):
        self.manifest_imzala()
        sig = self.paket / DijitalImza.SIG_ADI
        dogru = sig.read_text(encoding="utf-8")
        for bozuk in ("!!!bu-base64-degil!!!", dogru[:-8], dogru[:40], "QUJD"):
            with self.subTest(bozuk=bozuk[:12]):
                sig.write_text(bozuk, encoding="utf-8")
                ok, _, _ = self.dogrula(zorla=True)
                self.assertFalse(ok)

    def test_imza_cevresindeki_bosluk_ve_satir_sonu_kabul(self):
        self.manifest_imzala()
        sig = self.paket / DijitalImza.SIG_ADI
        sig.write_text("\r\n  " + sig.read_text(encoding="utf-8") + "\r\n", encoding="utf-8")
        ok, mesaj, detay = self.dogrula()
        self.assertTrue(ok, (mesaj, detay))

    def test_imza_dosyasi_yoksa(self):
        self.manifest_imzala()
        (self.paket / DijitalImza.SIG_ADI).unlink()
        ok, mesaj, _ = self.dogrula()
        self.assertFalse(ok)
        self.assertEqual(mesaj, "Manifest veya imza dosyası bulunamadı")

    def test_bos_dosya_listesi_reddedilir(self):
        self.elle_manifest([])
        ok, mesaj, _ = self.dogrula()
        self.assertFalse(ok)
        self.assertEqual(mesaj, "Manifest geçersiz")

    def test_imzali_ama_json_olmayan_manifest(self):
        veri = b"\xff\xfe bozuk"
        (self.paket / DijitalImza.MANIFEST_ADI).write_bytes(veri)
        (self.paket / DijitalImza.SIG_ADI).write_text(_imzala_bayt(self.anahtar, veri),
                                                     encoding="utf-8")
        ok, mesaj, _ = self.dogrula()
        self.assertFalse(ok)
        self.assertEqual(mesaj, "Manifest JSON olarak çözülemedi")

    def test_paket_disina_isaret_eden_yol_reddedilir(self):
        dis = self.kok / "dis.txt"
        dis.write_bytes(b"gizli")
        g = {"path": "../dis.txt", "sha256": hashlib.sha256(b"gizli").hexdigest(), "size": 5}
        self.elle_manifest([self.giris("a.py"), g])
        ok, mesaj, detay = self.dogrula()
        self.assertFalse(ok)
        self.assertEqual(mesaj, "Manifest geçersiz")
        self.assertIn("paket dışına", detay)

    def test_mutlak_yol_reddedilir(self):
        dis = self.kok / "dis.txt"
        dis.write_bytes(b"gizli")
        g = {"path": dis.as_posix(), "sha256": hashlib.sha256(b"gizli").hexdigest(), "size": 5}
        self.elle_manifest([g])
        ok, mesaj, _ = self.dogrula()
        self.assertFalse(ok)
        self.assertEqual(mesaj, "Manifest geçersiz")

    def test_ters_egik_cizgili_ve_buyuk_harfli_hash_kabul(self):
        g = self.giris("alt/b.py")
        g["path"] = "alt\\b.py"
        g["sha256"] = g["sha256"].upper()
        self.elle_manifest([g])
        ok, mesaj, detay = self.dogrula()
        self.assertTrue(ok, (mesaj, detay))

    def test_eksik_alanli_giris_reddedilir(self):
        for g in ({"path": "a.py"}, {"sha256": "a" * 64}, "a.py"):
            with self.subTest(g=g):
                self.elle_manifest([g])
                ok, mesaj, _ = self.dogrula()
                self.assertFalse(ok)
                self.assertEqual(mesaj, "Manifest geçersiz")

    def test_basarili_sonuc_onbellekten_doner_ama_degisiklik_yakalanir(self):
        self.manifest_imzala()
        self.assertTrue(self.dogrula()[0])
        with mock.patch.object(DijitalImza, "_sha256_file",
                               side_effect=AssertionError("yeniden hash'lenmemeli")):
            self.assertTrue(self.dogrula()[0])
        # Boyut değişince önbellek kullanılmaz.
        self.dosya("d.txt", b"degisti, uzun bir icerik\n")
        self.assertFalse(self.dogrula()[0])

    def test_zorla_dogrulama_hash_onbellegini_de_atlar(self):
        """dogrula(zorla=True) belgesine göre önbelleği atlamalı. Aynı boyutta
        değiştirilip değiştirilme zamanı geri alınan dosya yakalanmalı."""
        self.manifest_imzala()
        self.assertTrue(self.dogrula()[0])
        yol = self.paket / "a.py"
        st = yol.stat()
        yol.write_bytes(b"print('Z')\n")             # aynı boyut
        os.utime(yol, ns=(st.st_atime_ns, st.st_mtime_ns))
        ok, mesaj, _ = self.dogrula(zorla=True)
        self.assertFalse(ok, "zorla=True kurcalanmış dosyayı önbellekteki hash'le kabul etti")
        self.assertEqual(mesaj, "Dosya hash değeri değişmiş")

    def test_paralel_hash_cok_dosyada_dogru(self):
        for i in range(30):
            self.dosya(f"cok/d{i}.py", f"x = {i}\n".encode())
        self.manifest_imzala()
        self.dosya("cok/d17.py", b"x = 99\n")    # aynı boyut
        ok, mesaj, detay = self.dogrula()
        self.assertFalse(ok)
        self.assertEqual((mesaj, detay), ("Dosya hash değeri değişmiş", "cok/d17.py"))

    def test_hash_hesapla(self):
        self.manifest_imzala()
        beklenen = hashlib.sha256((self.paket / DijitalImza.MANIFEST_ADI).read_bytes()).hexdigest()
        self.assertEqual(DijitalImza.hash_hesapla(), beklenen)
        self.assertEqual(DijitalImza.hash_hesapla(str(self.paket / "a.py")),
                         hashlib.sha256(b"print('a')\n").hexdigest())
        self.assertEqual(DijitalImza.hash_hesapla(str(self.kok / "yok")), "Hesaplanamadı")

    def _kurulu(self):
        """Kurulu program taklidi: backend klasörü + yanında arayüz, gömülü Python."""
        self.dosya("_internal/python_embed/python.exe", b"py")
        self.dosya("_internal/python_embed/Lib/os.py", b"import sys\n")
        self.dosya("_internal/python_embed/Lib/site-packages/x.py", b"x\n")
        (self.kok / "turkod_flutter.exe").write_bytes(b"arayuz")
        with contextlib.redirect_stdout(io.StringIO()):
            manifest_imzala.imzala(str(self.paket), "9.9.9", str(self.ozel_yol),
                                   ["_internal/python_embed/*/site-packages/*"],
                                   onbellek_yolu=self.kok / "onbellek.json", ust=True)
        return mock.patch.object(sys, "frozen", True, create=True)

    def test_arayuz_ve_gomulu_python_da_kapsanir(self):
        with self._kurulu():
            self.assertIsNone(DijitalImza.acilis_uyarisi())
            with contextlib.redirect_stdout(io.StringIO()):
                manifest_imzala.dogrula(str(self.paket))
            (self.kok / "turkod_flutter.exe").write_bytes(b"ARAYUZ")
            self.assertEqual(DijitalImza.acilis_uyarisi(),
                             ("Dosya hash değeri değişmiş", "turkod_flutter.exe"))
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
                manifest_imzala.dogrula(str(self.paket))
            (self.kok / "turkod_flutter.exe").write_bytes(b"arayuz")
            self.dosya("_internal/python_embed/python.exe", b"PY")
            self.assertIn("python.exe", DijitalImza.acilis_uyarisi()[1])

    def test_acilis_denetimi_duz_dosyada_boyuta_bakar_tam_denetim_yakalar(self):
        with self._kurulu():
            self.dosya("_internal/python_embed/Lib/os.py", b"import SYS\n")
            self.assertIsNone(DijitalImza.acilis_uyarisi())
            self.assertFalse(self.dogrula()[0])             # hızlı sonuç tam sonucun yerine geçmez
            self.dosya("_internal/python_embed/Lib/os.py", b"x")
            self.assertEqual(DijitalImza.acilis_uyarisi()[0], "Dosya boyutu değişmiş")

    def test_acilis_uyarisi_yalniz_kurulu_ve_imzali_pakette(self):
        self.manifest_imzala()
        self.dosya("a.py", b"print('A')\n")
        self.assertIsNone(DijitalImza.acilis_uyarisi())     # kaynaktan çalışıyor
        with mock.patch.object(sys, "frozen", True, create=True):
            self.assertIsNotNone(DijitalImza.acilis_uyarisi())
            (self.paket / DijitalImza.SIG_ADI).unlink()     # imzası silinmiş paket
            self.assertIsNotNone(DijitalImza.acilis_uyarisi())
            (self.paket / DijitalImza.MANIFEST_ADI).unlink()
            self.assertIsNone(DijitalImza.acilis_uyarisi())  # hiç imzalanmamış deneme paketi

    # İki düzen ayrı denenir: macOS'ta Lib ile lib aynı klasördür.
    def test_paket_haric_windows_duzeni(self):
        self._paket_haric(("Include/pygame/a.h", "share/man/man1/isympy.1", "Scripts/pip.exe",
                           "Lib/site-packages/x.py"), ("python.exe", "Lib/os.py", "DLLs/_ssl.pyd"))

    def test_paket_haric_linux_macos_duzeni(self):
        self._paket_haric(("include/pygame/a.h", "share/man/man1/isympy.1", "lib/python3.12/site-packages/y.py",
                           "bin/pyinstaller", "bin/pyi-makespec", "bin/pip3", "bin/f2py", "bin/pview"),
                          ("bin/python3.12", "lib/python3.12/os.py"))

    def _paket_haric(self, haric, kapsanan):
        """pip sil pygame, pip sil pyinstaller, kitaba not almak: kurulum bozulmuş sayılmaz."""
        g = "_internal/python_embed/"
        degisen = [self.dosya(g + a) for a in haric] + [self.kok / "belgeler" / "kitap.pdf"]
        degisen[-1].parent.mkdir()
        degisen[-1].write_bytes(b"pdf")
        kalan = [self.dosya(g + a) for a in kapsanan]
        with contextlib.redirect_stdout(io.StringIO()):
            manifest_imzala.imzala(str(self.paket), "9.9.9", str(self.ozel_yol), manifest_imzala.PAKET_HARIC,
                                   onbellek_yolu=self.kok / "onbellek.json", ust=True)
        with mock.patch.object(sys, "frozen", True, create=True):
            for f in degisen:
                f.unlink()
            self.assertIsNone(DijitalImza.acilis_uyarisi())
            for f in kalan:
                eski = f.read_bytes()
                f.write_bytes(b"x")
                self.assertIn(f.name, DijitalImza.acilis_uyarisi()[1])
                f.write_bytes(eski)

    def test_ust_klasorun_disina_cikilamaz(self):
        veri = json.dumps({"version": "1", "files": [self.giris("a.py")], "ust_files": [
            {"path": "../disari.txt", "sha256": "0" * 64, "size": 1}]}).encode("utf-8")
        (self.paket / DijitalImza.MANIFEST_ADI).write_bytes(veri)
        (self.paket / DijitalImza.SIG_ADI).write_text(_imzala_bayt(self.anahtar, veri), encoding="utf-8")
        self.assertIn("paket dışına", self.dogrula()[2])

    def test_anahtara_parola_koymak(self):
        def koy(*parolalar):
            with mock.patch.object(manifest_imzala.getpass, "getpass", side_effect=parolalar), \
                    contextlib.redirect_stdout(io.StringIO()):
                manifest_imzala.anahtar_parola(str(self.ozel_yol))
        eski = self.ozel_yol.read_bytes()
        for p in (("kısa",), ("uzun parola", "başka parola")):
            with self.assertRaises(SystemExit):
                koy(*p)
            self.assertEqual(self.ozel_yol.read_bytes(), eski)
        koy("uzun parola", "uzun parola")
        self.assertIn(b"ENCRYPTED", self.ozel_yol.read_bytes())
        with mock.patch.dict(os.environ, {"TURKOD_KEY_PASS": "uzun parola"}):
            self.manifest_imzala()
        self.assertTrue(self.dogrula()[0])
        with self.assertRaises(SystemExit):
            koy("uzun parola", "uzun parola")               # zaten parolalı

    def test_imza_dogrula_islevi(self):
        self.manifest_imzala()
        self.assertTrue(signing.imza_dogrula()[0])


# ==========================================================================
# manifest_imzala.py: build aracı
# ==========================================================================
class ManifestImzalamaAraciTestleri(_AnahtarliTaban):
    def test_yanlis_anahtarla_hicbir_sey_yazilmaz(self):
        self.dosya("a.py")
        with self.assertRaises(SystemExit):
            self.manifest_imzala(anahtar_yolu=self.yabanci_yol)
        self.assertFalse((self.paket / DijitalImza.MANIFEST_ADI).exists())
        self.assertFalse((self.paket / DijitalImza.SIG_ADI).exists())

    def test_haric_klasore_girilmez_dosya_deseni_klasoru_budamaz(self):
        self.dosya("a.py")
        self.dosya("_internal/python_embed/lib/x.py")
        self.dosya("_internal/digeri.py")
        self.dosya("alt/__pycache__/a.cpython-311.pyc")
        self.dosya("alt/k.pyc")
        self.dosya("alt/k.py")
        self.manifest_imzala(haric=["_internal/python_embed/*"])
        m = json.loads((self.paket / DijitalImza.MANIFEST_ADI).read_text(encoding="utf-8"))
        yollar = sorted(g["path"] for g in m["files"])
        self.assertEqual(yollar, ["_internal/digeri.py", "a.py", "alt/k.py"])
        self.assertTrue(self.dogrula()[0])

    def test_manifest_ve_imza_kendini_icermez(self):
        self.dosya("a.py")
        self.manifest_imzala()
        self.manifest_imzala()   # ikinci imzalama eski manifesti listeye almamalı
        m = json.loads((self.paket / DijitalImza.MANIFEST_ADI).read_text(encoding="utf-8"))
        self.assertEqual([g["path"] for g in m["files"]], ["a.py"])
        self.assertFalse(list(self.paket.glob("*.tmp")))
        self.assertTrue(self.dogrula()[0])

    def test_onbellek_degisen_dosyayi_yeniden_hashler(self):
        self.dosya("a.py", b"bir\n")
        self.manifest_imzala()
        self.dosya("a.py", b"iki iki\n")
        self.manifest_imzala()
        self.assertTrue(self.dogrula()[0])

    def test_bos_dizin_imzalanmaz(self):
        with self.assertRaises(SystemExit):
            self.manifest_imzala()

    def test_anahtarsiz_dogrulama(self):
        self.dosya("a.py")
        self.dosya("alt/b.py")
        self.manifest_imzala()
        with contextlib.redirect_stdout(io.StringIO()):
            manifest_imzala.dogrula(str(self.paket))       # SystemExit yok
        self.dosya("alt/b.py", b"degisti!\n")
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
            manifest_imzala.dogrula(str(self.paket))
        (self.paket / DijitalImza.SIG_ADI).write_text("QUJD", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
            manifest_imzala.dogrula(str(self.paket))

    def test_anahtar_kontrol(self):
        with contextlib.redirect_stdout(io.StringIO()):
            manifest_imzala.anahtar_kontrol(str(self.ozel_yol))
            with self.assertRaises(SystemExit):
                manifest_imzala.anahtar_kontrol(str(self.yabanci_yol))


# ==========================================================================
# kaynak_imzala.py: kaynak manifesti, sabitlenmiş parmak iziyle
# ==========================================================================
class KaynakImzalamaTestleri(_AnahtarliTaban):
    def setUp(self):
        super().setUp()
        self.signing_py = self.dosya(
            "signing.py",
            ('TURKOD_PUBLIC_KEY = """' + _public_pem(self.anahtar) + '"""\n').encode("utf-8"))
        self.dosya("a.py", b"print('a')\n")
        self.dosya("alt/b.py", b"x = 1\n")
        self.iz = _parmak_izi(self.anahtar)

    def imzala(self, anahtar_yolu=None, haric=()):
        with contextlib.redirect_stdout(io.StringIO()):
            kaynak_imzala.imzala(self.paket, "1.2.3", str(anahtar_yolu or self.ozel_yol),
                                 list(haric), parmak_izi=self.iz)

    def dogrula_k(self, haric=()):
        with contextlib.redirect_stdout(io.StringIO()) as cikti:
            sonuc = kaynak_imzala.dogrula(self.paket, list(haric), parmak_izi=self.iz)
        return sonuc, cikti.getvalue()

    def test_uctan_uca(self):
        self.imzala()
        self.assertEqual(self.dogrula_k()[0], True)

    def test_kurcalanmis_eksik_ve_fazla_dosya(self):
        self.imzala()
        self.dosya("a.py", b"print('X')\n")
        sonuc, cikti = self.dogrula_k()
        self.assertFalse(sonuc)
        self.assertIn("DEĞİŞMİŞ: a.py", cikti)

        self.imzala()
        (self.paket / "alt" / "b.py").unlink()
        sonuc, cikti = self.dogrula_k()
        self.assertFalse(sonuc)
        self.assertIn("EKSİK: alt/b.py", cikti)

        self.dosya("alt/b.py", b"x = 1\n")
        self.imzala()
        self.dosya("arka_kapi.py", b"import os\n")
        sonuc, cikti = self.dogrula_k()
        self.assertFalse(sonuc)
        self.assertIn("YENİ (manifestte yok): arka_kapi.py", cikti)

    def test_yedek_ve_onbellek_dosyalari_sayilmaz(self):
        self.imzala()
        self.dosya("a.py.bak", b"eski")
        self.dosya("server.py.bak-20260920-181029", b"eski")
        self.dosya("alt/__pycache__/b.cpython-311.pyc", b"\0")
        self.dosya("notlar~", b"x")
        self.assertTrue(self.dogrula_k()[0])

    def test_crlf_dosya_imzalanmaz(self):
        self.dosya("win.py", b"a = 1\r\nb = 2\r\n")
        with self.assertRaises(SystemExit) as yakalanan:
            self.imzala()
        self.assertIn("win.py", str(yakalanan.exception.code))
        self.assertFalse((self.paket / kaynak_imzala.MANIFEST_ADI).exists())

    def test_crlf_ikili_dosya_engel_degil(self):
        self.dosya("resim.png", b"\x89PNG\r\n\x1a\n\0\0\0" + b"\r\n" * 4)
        self.imzala()
        self.assertTrue(self.dogrula_k()[0])

    def test_yanlis_ozel_anahtar_reddedilir(self):
        with self.assertRaises(SystemExit):
            self.imzala(anahtar_yolu=self.yabanci_yol)
        self.assertFalse((self.paket / kaynak_imzala.MANIFEST_ADI).exists())

    def test_signing_py_anahtari_degistirilip_yeniden_imzalanirsa_reddedilir(self):
        """Saldırgan kodu değiştirip signing.py'ye kendi anahtarını koyar ve kendi
        anahtarıyla yeniden imzalar: sabitlenmiş parmak izi bunu yakalamalı."""
        self.imzala()
        self.signing_py.write_text('TURKOD_PUBLIC_KEY = """' + _public_pem(self.yabanci)
                                   + '"""\n', encoding="utf-8")
        veri = (self.paket / kaynak_imzala.MANIFEST_ADI).read_bytes()
        (self.paket / kaynak_imzala.SIG_ADI).write_text(_imzala_bayt(self.yabanci, veri),
                                                       encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
            kaynak_imzala.dogrula(self.paket, [], parmak_izi=self.iz)

    def test_bozuk_imza(self):
        self.imzala()
        (self.paket / kaynak_imzala.SIG_ADI).write_text("bozuk", encoding="utf-8")
        self.assertFalse(self.dogrula_k()[0])
        (self.paket / kaynak_imzala.SIG_ADI).unlink()
        self.assertFalse(self.dogrula_k()[0])

    def test_kaynak_manifesti_calisma_ani_dogrulamasindan_gecer(self):
        """kaynak_imzala'nın ürettiği manifest signing.py'nin biçimine uyar."""
        self.imzala()
        ok, mesaj, detay = self.dogrula()
        self.assertTrue(ok, (mesaj, detay))
        self.assertIn("version=1.2.3", detay)


# ==========================================================================
# Güncelleyici: latest.json imzası (gerçek RSA-PSS ile, taklitsiz)
# ==========================================================================
class GuncellemeImzasiTestleri(_AnahtarliTaban):
    def bildirim(self, **ek):
        m = {"version": "99.0.0", "url": "https://x/TurKod-Setup-99.0.0.exe",
             "sha256": "a" * 64, "size": 10, "notes": "n"}
        m.update(ek)
        return json.dumps(m, ensure_ascii=False, indent=2).encode("utf-8")

    def kontrol(self, veri, imza):
        class _Y(io.BytesIO):
            def geturl(self):
                return "https://x"

        def ac(url):
            return _Y(imza if url.endswith(".sig") else veri)

        with mock.patch.object(updater, "_https_ac", side_effect=ac), \
                mock.patch.object(updater, "mevcut_surum", return_value="4.0.0"), \
                mock.patch.object(sys, "platform", "win32"):
            return updater.kontrol_et()

    def test_dogru_imza(self):
        veri = self.bildirim()
        imza = _imzala_bayt(self.anahtar, veri).encode("ascii")
        self.assertTrue(updater._imza_dogru_mu(veri, imza))
        self.assertTrue(updater._imza_dogru_mu(veri, imza + b"\r\n"))
        r = self.kontrol(veri, imza)
        self.assertTrue(r["ok"], r)
        self.assertTrue(r["guncelleme_var"])

    def test_bozuk_imzalar_reddedilir(self):
        veri = self.bildirim()
        imza = _imzala_bayt(self.anahtar, veri).encode("ascii")
        for ad, v, i in (
                ("yabancı anahtar", veri, _imzala_bayt(self.yabanci, veri).encode()),
                ("değişmiş içerik", veri.replace(b"99.0.0", b"99.0.1"), imza),
                ("CRLF", veri.replace(b"\n", b"\r\n"), imza),
                ("boş imza", veri, b""),
                ("çöp imza", veri, b"\x00\xff<html>404</html>"),
                ("kesik imza", veri, imza[:100])):
            with self.subTest(ad):
                self.assertFalse(updater._imza_dogru_mu(v, i))
                r = self.kontrol(v, i)
                self.assertFalse(r["ok"])
                self.assertEqual(r["hata"], "Güncelleme bilgisinin imzası geçersiz.")


if __name__ == "__main__":
    unittest.main()
