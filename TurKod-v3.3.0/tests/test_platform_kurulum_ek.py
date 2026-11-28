"""Platform katmanı ve kurulum entegrasyonu: ek sınır testleri (üç sistem).

- Windows PATH ve .trpy ilişkisi: GERÇEK kayıt defteri yerine bellekte çalışan
  sahte bir winreg (RegDeleteKey'in gerçek kuralıyla: değerleri olan anahtar
  silinir, alt anahtarı olan silinemez).
- Linux/macOS kabuk açılış dosyaları (.bashrc, .profile, .zprofile, fish):
  geçici ev klasöründe; gerçek dosyalara yazılmaz.
- Veri klasörü / çalışma yolu, Linux çöp kutusu ve .desktop ilişkisi,
  entegrasyon.ayarla, surec_izleyici.

sys.platform taklit edilir; süreç öldürülmez, terminal açılmaz, ağ kullanılmaz.
"""
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
import urllib.parse
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

with contextlib.redirect_stdout(io.StringIO()):
    from turkod_ide import platform_katmani as pk  # noqa: E402
    from turkod_ide.platform_katmani import _posix, linux, macos, windows  # noqa: E402
    from turkod_ide import entegrasyon, paths, surec_izleyici  # noqa: E402


def sistem(ad):
    return mock.patch.object(sys, "platform", ad)


# ==========================================================================
# Bellekte sahte winreg
# ==========================================================================
class SahteKayitDefteri:
    HKEY_CURRENT_USER = "HKCU"
    HKEY_LOCAL_MACHINE = "HKLM"
    HKEY_CLASSES_ROOT = "HKCR"
    KEY_READ = 1
    KEY_SET_VALUE = 2
    REG_SZ = 1
    REG_EXPAND_SZ = 2
    REG_DWORD = 4

    def __init__(self):
        self.anahtarlar = {}   # (kök, parça, ...) küçük harf -> {ad_küçük: (ad, değer, tür)}

    # -- yardımcılar --
    def _yol(self, kok, alt):
        parcalar = tuple(p.lower() for p in alt.split("\\") if p)
        if kok == self.HKEY_CLASSES_ROOT:     # birleşik görünüm: HKCU\Software\Classes
            return ("hkcu", "software", "classes") + parcalar
        return (kok.lower(),) + parcalar

    def _cocuklar(self, yol):
        return sorted({k[len(yol)] for k in self.anahtarlar
                       if len(k) > len(yol) and k[:len(yol)] == yol})

    class _Tutamak:
        def __init__(self, yol):
            self.yol = yol

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    # -- winreg arayüzü --
    def OpenKey(self, kok, alt, reserved=0, access=1):
        yol = self._yol(kok, alt)
        if yol not in self.anahtarlar:
            raise FileNotFoundError(2, "Sistem belirtilen dosyayı bulamıyor")
        return self._Tutamak(yol)

    def CreateKeyEx(self, kok, alt, reserved=0, access=2):
        yol = self._yol(kok, alt)
        for i in range(2, len(yol) + 1):
            self.anahtarlar.setdefault(yol[:i], {})
        return self._Tutamak(yol)

    def QueryValueEx(self, k, ad):
        try:
            _, deger, tur = self.anahtarlar[k.yol][ad.lower()]
        except KeyError:
            raise FileNotFoundError(2, "değer yok") from None
        return deger, tur

    def SetValueEx(self, k, ad, reserved, tur, deger):
        self.anahtarlar[k.yol][ad.lower()] = (ad, deger, tur)

    def DeleteValue(self, k, ad):
        try:
            del self.anahtarlar[k.yol][ad.lower()]
        except KeyError:
            raise FileNotFoundError(2, "değer yok") from None

    def DeleteKey(self, kok, alt):
        yol = self._yol(kok, alt)
        if yol not in self.anahtarlar:
            raise FileNotFoundError(2, "anahtar yok")
        if self._cocuklar(yol):
            raise PermissionError(5, "Erişim engellendi")   # alt anahtarı olan silinemez
        del self.anahtarlar[yol]                             # değerleriyle birlikte silinir

    def EnumKey(self, k, i):
        c = self._cocuklar(k.yol)
        if i >= len(c):
            raise OSError(259, "Başka veri yok")
        return c[i]

    def QueryInfoKey(self, k):
        return (len(self._cocuklar(k.yol)), len(self.anahtarlar[k.yol]), 0)

    # -- test kolaylıkları --
    def koy(self, kok, alt, ad, deger, tur=REG_SZ):
        with self.CreateKeyEx(kok, alt) as k:
            self.SetValueEx(k, ad, 0, tur, deger)

    def oku(self, kok, alt, ad=""):
        try:
            with self.OpenKey(kok, alt) as k:
                return self.QueryValueEx(k, ad)
        except FileNotFoundError:
            return None

    def turkod_izleri(self):
        return sorted("\\".join(k) for k in self.anahtarlar
                      if any("turkod" in p or p == ".trpy" for p in k))


class _WindowsTaban(unittest.TestCase):
    DIZIN = r"C:\Program Files\TurKod\backend"

    def setUp(self):
        self.reg = SahteKayitDefteri()
        st = contextlib.ExitStack()
        self.addCleanup(st.close)
        st.enter_context(sistem("win32"))
        st.enter_context(mock.patch.object(windows, "_winreg", return_value=self.reg))
        st.enter_context(mock.patch.object(windows, "paketli_mi", return_value=True))
        st.enter_context(mock.patch.object(windows, "_yollar", return_value={
            "backend_dizini": self.DIZIN,
            "editor_exe": r"C:\Program Files\TurKod\turkod_flutter.exe",
            "backend_exe": self.DIZIN + r"\turkod_backend.exe",
            "ikon": self.DIZIN + r"\_internal\editor-logo.ico"}))
        # Gerçek WM_SETTINGCHANGE / SHChangeNotify yayını yapılmaz.
        self.bildir = st.enter_context(mock.patch.object(windows, "_ortam_degisti_bildir"))
        st.enter_context(mock.patch.object(windows, "_dosya_turu_bildir"))

    def kullanici_path(self):
        return self.reg.oku("HKCU", "Environment", "Path")


class WindowsPathTestleri(_WindowsTaban):
    def test_iki_kez_eklemek_tek_girdi_ve_tur_korunur(self):
        self.reg.koy("HKCU", "Environment", "Path", r"C:\Araclar;%USERPROFILE%\bin",
                     self.reg.REG_EXPAND_SZ)
        pk.path_e_ekle()
        pk.path_e_ekle()
        deger, tur = self.kullanici_path()
        self.assertEqual(deger, r"C:\Araclar;%USERPROFILE%\bin;" + self.DIZIN)
        self.assertEqual(tur, self.reg.REG_EXPAND_SZ)
        self.assertEqual(self.bildir.call_count, 1)   # ikinci çağrı yazmaz
        self.assertTrue(entegrasyon.durum()["path"])

    def test_buyuk_kucuk_harf_ve_sondaki_egik_cizgi_ayni_klasor(self):
        self.reg.koy("HKCU", "Environment", "Path",
                     r"c:\program files\turkod\backend\;C:\Araclar", self.reg.REG_SZ)
        self.assertTrue(entegrasyon.durum()["path"])
        pk.path_e_ekle()
        deger, tur = self.kullanici_path()
        self.assertEqual(deger.lower().count(r"turkod\backend"), 1)
        self.assertEqual(tur, self.reg.REG_SZ)

    def test_cikarinca_kullanicinin_diger_girdileri_sirasiyla_kalir(self):
        self.reg.koy("HKCU", "Environment", "Path",
                     r"C:\A;" + self.DIZIN + r";C:\B;" + self.DIZIN.upper() + r"\;C:\C",
                     self.reg.REG_EXPAND_SZ)
        pk.path_ten_cikar()
        self.assertEqual(self.kullanici_path()[0], r"C:\A;C:\B;C:\C")
        self.assertFalse(entegrasyon.durum()["path"])

    def test_path_degeri_yoksa_olusturulur_bosalinca_silinir(self):
        pk.path_e_ekle()
        self.assertEqual(self.kullanici_path(), (self.DIZIN, self.reg.REG_EXPAND_SZ))
        pk.path_ten_cikar()
        self.assertIsNone(self.kullanici_path())
        pk.path_ten_cikar()   # yokken çıkarmak hata vermez

    def test_beklenmeyen_turde_path_degistirilmez(self):
        self.reg.koy("HKCU", "Environment", "Path", 12345, self.reg.REG_DWORD)
        with self.assertRaises(RuntimeError):
            pk.path_e_ekle()
        self.assertEqual(self.kullanici_path(), (12345, self.reg.REG_DWORD))
        self.assertFalse(entegrasyon.durum()["path"])   # durum çökmez

    def test_sistem_pathi_okunur_dokunulmaz(self):
        alt = windows._SISTEM_ORTAM_ANAHTARI
        self.reg.koy("HKLM", alt, "Path", r"C:\Windows;" + self.DIZIN, self.reg.REG_EXPAND_SZ)
        d = entegrasyon.durum()
        self.assertTrue(d["path"])
        self.assertTrue(d["path_sistemde"])
        pk.path_ten_cikar()
        self.assertEqual(self.reg.oku("HKLM", alt, "Path")[0], r"C:\Windows;" + self.DIZIN)


class WindowsIliskiTestleri(_WindowsTaban):
    S = "Software\\Classes\\"

    def test_kur_iki_kez_ve_kaldir_iz_birakmaz(self):
        entegrasyon.ayarla(iliskilendir=True)
        d = entegrasyon.ayarla(iliskilendir=True)
        self.assertTrue(d["iliskilendir"])
        self.assertTrue(d["iliski_kullanicida"])
        self.assertFalse(d["iliski_sistemde"])
        komut = self.reg.oku("HKCU", self.S + r"TurKod.Program\shell\open\command")[0]
        self.assertEqual(komut, '"' + self.DIZIN + r'\turkod_backend.exe" --terminal "%1"')
        d = entegrasyon.ayarla(iliskilendir=False)
        self.assertFalse(d["iliskilendir"])
        self.assertEqual(self.reg.turkod_izleri(), [])

    def test_kurulu_degilken_kaldirmak_hata_vermez(self):
        entegrasyon.ayarla(iliskilendir=False)
        self.assertEqual(self.reg.turkod_izleri(), [])

    def test_kaldirinca_baska_programin_trpy_kaydi_korunur(self):
        entegrasyon.ayarla(iliskilendir=True)
        # Kullanıcı sonradan başka bir programı varsayılan yaptı.
        self.reg.koy("HKCU", self.S + ".trpy", "", "Notepad++_file")
        entegrasyon.ayarla(iliskilendir=False)
        self.assertEqual(self.reg.oku("HKCU", self.S + ".trpy")[0], "Notepad++_file")
        self.assertIsNone(self.reg.oku("HKCU", self.S + r"TurKod.Program"))

    def test_kaldirinca_diger_programlarin_birlikte_ac_kaydi_silinmez(self):
        """.trpy\\OpenWithProgids'te başka programların da değeri varsa TürKod yalnızca
        kendi değerini silmeli. (RegDeleteKey, değerleri olan anahtarı da siler;
        yalnızca alt anahtarı olanı silemez.)"""
        self.reg.koy("HKCU", self.S + r".trpy\OpenWithProgids", "VSCode.trpy", "")
        entegrasyon.ayarla(iliskilendir=True)
        entegrasyon.ayarla(iliskilendir=False)
        self.assertIsNotNone(
            self.reg.oku("HKCU", self.S + r".trpy\OpenWithProgids", "VSCode.trpy"),
            "Başka programın 'Birlikte aç' kaydı da silindi")

    def test_sistem_genelindeki_iliski_bildirilir(self):
        self.reg.koy("HKLM", self.S + ".trpy", "", "TurKod.Program")
        self.reg.koy("HKLM", self.S + r"TurKod.Program\shell\open\command", "",
                     r'"C:\X\turkod_backend.exe" --terminal "%1"')
        d = entegrasyon.durum()
        self.assertTrue(d["iliski_sistemde"])
        self.assertFalse(d["iliski_kullanicida"])

    def test_paketli_degilse_desteklenmez(self):
        with mock.patch.object(windows, "paketli_mi", return_value=False):
            with self.assertRaises(RuntimeError):
                entegrasyon.ayarla(path=True)
        self.assertIsNone(self.kullanici_path())


# ==========================================================================
# Linux/macOS kabuk açılış dosyaları
# ==========================================================================
class _PosixTaban(unittest.TestCase):
    SISTEM = "linux"

    def setUp(self):
        self.kok = tempfile.mkdtemp(prefix="turkod_pke_")
        self.addCleanup(shutil.rmtree, self.kok, True)
        self.backend = os.path.join(self.kok, "kurulum yeri", "backend")
        os.makedirs(self.backend)
        open(os.path.join(self.backend, "turkod"), "w").close()
        self.ev = os.path.join(self.kok, "ev ğüş")
        os.makedirs(self.ev)
        self.st = contextlib.ExitStack()
        self.addCleanup(self.st.close)
        self.st.enter_context(sistem(self.SISTEM))
        self.st.enter_context(mock.patch.object(sys, "frozen", True, create=True))
        self.st.enter_context(mock.patch.object(sys, "executable",
                                                os.path.join(self.backend, "turkod_backend")))
        self.st.enter_context(mock.patch.dict(os.environ, {
            "HOME": self.ev, "USERPROFILE": self.ev,
            "XDG_DATA_HOME": os.path.join(self.ev, "veri alani")}))
        os.environ.pop("APPIMAGE", None)
        self.st.enter_context(mock.patch.object(os, "symlink"))
        self.kabuk_path = "/usr/bin:/bin"
        self.run = self.st.enter_context(mock.patch.object(
            subprocess, "run", side_effect=lambda *a, **k: mock.Mock(
                returncode=0, stdout=self.kabuk_path)))

    def kabuk(self, ad):
        self.st.enter_context(mock.patch.dict(os.environ, {"SHELL": f"/bin/{ad}"}))

    def ev_yolu(self, *p):
        return os.path.join(self.ev, *p)

    def bayt(self, *p):
        with open(self.ev_yolu(*p), "rb") as f:
            return f.read()

    def yaz(self, icerik, *p):
        os.makedirs(os.path.dirname(self.ev_yolu(*p)), exist_ok=True)
        with open(self.ev_yolu(*p), "wb") as f:
            f.write(icerik)


class KabukDosyasiTestleri(_PosixTaban):
    def test_utf8_olmayan_bashrc_kaldirinca_bozulmaz(self):
        """Eski (ISO-8859-9) Türkçe yorumlu .bashrc: TürKod satırı çıkarılınca
        kullanıcının kendi baytları değişmemeli (U+FFFD'ye dönmemeli)."""
        self.kabuk("bash")
        ozgun = b"# Kullan\xfdc\xfd ayarlar\xfd: \xfe\xf0\xfc\nalias ll='ls -l'\n"
        self.yaz(ozgun, ".bashrc")
        pk.path_e_ekle()
        self.assertIn(_posix.KABUK_IZI.encode("utf-8"), self.bayt(".bashrc"))
        pk.path_ten_cikar()
        self.assertEqual(self.bayt(".bashrc"), ozgun,
                         "path_ten_cikar kullanıcının .bashrc'sindeki baytları değiştirdi")

    def test_crlf_dosyada_satir_sonlari_korunur(self):
        self.kabuk("zsh")
        ozgun = b"export A=1\r\nexport B=2\r\n"
        self.yaz(ozgun, ".zprofile")
        pk.path_e_ekle()
        pk.path_e_ekle()
        self.assertEqual(self.bayt(".zprofile").count(_posix.KABUK_IZI.encode("utf-8")), 1)
        pk.path_ten_cikar()
        self.assertEqual(self.bayt(".zprofile"), ozgun)

    def test_kullanicinin_kendi_ayni_satiri_korunur(self):
        self.kabuk("bash")
        ozgun = ('# benim\n' + _posix.KABUK_SATIRI + '\nalias x=y\n').encode("utf-8")
        self.yaz(ozgun, ".profile")
        self.kabuk_path = "/usr/bin"   # yine de PATH'te değil say
        pk.path_e_ekle()
        pk.path_ten_cikar()
        self.assertEqual(self.bayt(".profile"), ozgun)

    def test_bash_profile_varsa_ona_da_yazilir_hepsinden_kaldirilir(self):
        self.kabuk("bash")
        self.yaz(b"# giris\n", ".bash_profile")
        pk.path_e_ekle()
        iz = _posix.KABUK_IZI.encode("utf-8")
        for ad in (".bashrc", ".profile", ".bash_profile"):
            self.assertEqual(self.bayt(ad).count(iz), 1, ad)
        pk.path_ten_cikar()
        for ad in (".bashrc", ".profile", ".bash_profile"):
            self.assertNotIn(iz, self.bayt(ad), ad)
        self.assertEqual(self.bayt(".bash_profile"), b"# giris\n")

    def test_kabuk_degisince_eski_kabugun_satiri_da_kaldirilir(self):
        self.kabuk("bash")
        pk.path_e_ekle()
        self.kabuk("zsh")
        pk.path_e_ekle()
        self.kabuk("fish")
        pk.path_e_ekle()
        fish = self.ev_yolu(".config", "fish", "conf.d", "turkod.fish")
        self.assertIn(_posix.FISH_SATIRI.encode("utf-8"), self.bayt(fish))
        pk.path_ten_cikar()
        iz = _posix.KABUK_IZI.encode("utf-8")
        for ad in (".bashrc", ".profile", ".zprofile"):
            self.assertNotIn(iz, self.bayt(ad), ad)
        self.assertFalse(os.path.exists(fish))   # yalnızca bizim satırımız vardı

    def test_fish_dosyasina_kullanici_eklediyse_dosya_kalir(self):
        self.kabuk("fish")
        pk.path_e_ekle()
        fish = (".config", "fish", "conf.d", "turkod.fish")
        with open(self.ev_yolu(*fish), "a", encoding="utf-8", newline="\n") as f:
            f.write("set -x EDITOR nano\n")
        pk.path_ten_cikar()
        self.assertEqual(self.bayt(*fish), b"set -x EDITOR nano\n")

    def test_kabuk_bilinmiyorsa_varsayilan(self):
        os.environ.pop("SHELL", None)
        with mock.patch.dict(sys.modules, {"pwd": None}):
            self.assertEqual(_posix.giris_kabugu(), "/bin/bash")
            with sistem("darwin"):
                self.assertEqual(_posix.giris_kabugu(), "/bin/zsh")
        self.assertEqual(_posix.kabuk_dosyalari("/usr/bin/ksh"), [self.ev_yolu(".profile")])

    def test_kabuk_sorulamazsa_none(self):
        self.run.side_effect = subprocess.TimeoutExpired("zsh", 10)
        self.assertIsNone(_posix.kabuk_pathinde_mi("/x"))
        self.run.side_effect = lambda *a, **k: mock.Mock(returncode=1, stdout="/x")
        self.assertIsNone(_posix.kabuk_pathinde_mi("/x"))
        # Giriş betiklerinin çıktısı önce gelir; son satır PATH'tir.
        self.run.side_effect = lambda *a, **k: mock.Mock(returncode=0,
                                                         stdout="Hoş geldin!\n/a:~/x:/b")
        with mock.patch.object(os.path, "expanduser", side_effect=lambda p: p.replace("~", "/ev")):
            self.assertTrue(_posix.kabuk_pathinde_mi("/ev/x"))


class LinuxCopKutusuTestleri(_PosixTaban):
    def test_turkce_adli_dosya_ve_ayni_ad(self):
        a_dizin = os.path.join(self.kok, "Belgeler ş")
        b_dizin = os.path.join(self.kok, "Masaüstü")
        os.makedirs(a_dizin)
        os.makedirs(b_dizin)
        a = os.path.join(a_dizin, "ödev 1.trpy")
        b = os.path.join(b_dizin, "ödev 1.trpy")
        for y in (a, b):
            with open(y, "w", encoding="utf-8") as f:
                f.write(y)
        pk.cop_kutusuna_tasi(a)
        pk.cop_kutusuna_tasi(b)
        cop = os.path.join(self.ev, "veri alani", "Trash")
        self.assertEqual(sorted(os.listdir(os.path.join(cop, "files"))),
                         ["ödev 1 2.trpy", "ödev 1.trpy"])
        for ad, kaynak in (("ödev 1.trpy", a), ("ödev 1 2.trpy", b)):
            with open(os.path.join(cop, "info", ad + ".trashinfo"), encoding="utf-8") as f:
                satirlar = f.read().splitlines()
            self.assertEqual(satirlar[0], "[Trash Info]")
            yol = satirlar[1][len("Path="):]
            self.assertNotIn(" ", yol)                      # yüzde kodlu
            self.assertEqual(urllib.parse.unquote(yol), os.path.abspath(kaynak))
            self.assertTrue(satirlar[2].startswith("DeletionDate="))
        self.assertFalse(os.path.exists(a))

    def test_tasima_basarisizsa_bilgi_dosyasi_kalmaz(self):
        y = os.path.join(self.kok, "x.txt")
        open(y, "w").close()
        with mock.patch.object(os, "rename", side_effect=OSError(18, "farklı disk")):
            with self.assertRaises(OSError):
                pk.cop_kutusuna_tasi(y)
        self.assertEqual(os.listdir(os.path.join(self.ev, "veri alani", "Trash", "info")), [])
        self.assertTrue(os.path.exists(y))


class LinuxIliskiEkTestleri(_PosixTaban):
    def test_boslukli_turkce_yollarla_kur_iki_kez_kaldir_iki_kez(self):
        entegrasyon.ayarla(iliskilendir=True)
        d = entegrasyon.ayarla(iliskilendir=True)
        self.assertTrue(d["iliskilendir"])
        masaustu = os.path.join(self.ev, "veri alani", "applications", linux.MASAUSTU_DOSYASI)
        with open(masaustu, encoding="utf-8") as f:
            exec_satiri = [s for s in f.read().splitlines() if s.startswith("Exec=")]
        self.assertEqual(len(exec_satiri), 1)
        self.assertIn('"', exec_satiri[0])               # boşluklu yol tırnaklı
        self.assertTrue(exec_satiri[0].endswith(" --terminal %f"))
        self.assertFalse(entegrasyon.ayarla(iliskilendir=False)["iliskilendir"])
        entegrasyon.ayarla(iliskilendir=False)           # ikinci kez: hata yok
        self.assertFalse(os.path.exists(masaustu))

    def test_kurulum_tasininca_iliski_kapali_gorunur(self):
        entegrasyon.ayarla(iliskilendir=True)
        yeni = os.path.join(self.kok, "yeni yer", "backend", "turkod_backend")
        with mock.patch.object(sys, "executable", yeni):
            self.assertFalse(entegrasyon.durum()["iliskilendir"])

    def test_arac_eksikse_turkce_paket_adi(self):
        self.run.side_effect = lambda *a, **k: mock.Mock(returncode=1, stdout="")
        with self.assertRaises(pk.PlatformHatasi) as y:
            entegrasyon.ayarla(iliskilendir=True)
        mesaj = str(y.exception)
        for paket in ("shared-mime-info", "desktop-file-utils", "xdg-utils"):
            self.assertIn(paket, mesaj)


class MacosEntegrasyonEkTestleri(_PosixTaban):
    SISTEM = "darwin"

    def test_iliski_kaldirilamaz_turkce_aciklama(self):
        self.assertTrue(entegrasyon.durum()["iliskilendir"])
        with self.assertRaises(pk.PlatformHatasi) as y:
            entegrasyon.ayarla(iliskilendir=False)
        self.assertIn("Birlikte Aç", str(y.exception))
        entegrasyon.ayarla(iliskilendir=True)   # yapılacak iş yok, hata yok

    def test_disk_goruntusunden_calisirken_path_eklenmez(self):
        # backend_dizini() Windows'ta "/Volumes/..." yolunu "C:\\Volumes" yapar: doğrudan verilir.
        with mock.patch.object(macos, "backend_dizini",
                               return_value="/Volumes/TurKod/TurKod.app/Contents/Resources/backend"):
            with self.assertRaises(pk.PlatformHatasi):
                entegrasyon.ayarla(path=True)
            with self.assertRaises(pk.PlatformHatasi):
                entegrasyon.ayarla(iliskilendir=True)
        os.symlink.assert_not_called()
        self.assertFalse(os.path.exists(self.ev_yolu(".zprofile")))


class EntegrasyonAyarlaTestleri(unittest.TestCase):
    def test_desteklenmiyorsa_hicbir_islem_yapilmaz(self):
        for ad in ("win32", "linux", "darwin"):
            with self.subTest(ad=ad), sistem(ad), \
                    mock.patch.object(sys, "frozen", False, create=True), \
                    mock.patch.object(pk, "path_e_ekle") as ekle, \
                    mock.patch.object(pk, "dosya_iliskisi_kur") as kur:
                with self.assertRaises(RuntimeError) as y:
                    entegrasyon.ayarla(path=True, iliskilendir=True)
                self.assertIn("kurulmuş", str(y.exception))
                ekle.assert_not_called()
                kur.assert_not_called()

    def test_none_dokunmaz_false_kaldirir(self):
        durum = {"destekleniyor": True}
        with mock.patch.object(pk, "entegrasyon_durumu", return_value=durum), \
                mock.patch.object(pk, "path_e_ekle") as ekle, \
                mock.patch.object(pk, "path_ten_cikar") as cikar, \
                mock.patch.object(pk, "dosya_iliskisi_kur") as kur, \
                mock.patch.object(pk, "dosya_iliskisi_kaldir") as kaldir:
            entegrasyon.ayarla()
            for m in (ekle, cikar, kur, kaldir):
                m.assert_not_called()
            entegrasyon.ayarla(path=False, iliskilendir=False)
            cikar.assert_called_once()
            kaldir.assert_called_once()
            ekle.assert_not_called()
            kur.assert_not_called()


# ==========================================================================
# Veri klasörü ve çalışma yolları
# ==========================================================================
class VeriKlasoruOrtamTestleri(unittest.TestCase):
    def setUp(self):
        self.kok = tempfile.mkdtemp(prefix="turkod_vk_")
        self.addCleanup(shutil.rmtree, self.kok, True)
        self.ev = os.path.join(self.kok, "Ad Soyad Ğ")
        st = contextlib.ExitStack()
        self.addCleanup(st.close)
        st.enter_context(mock.patch.dict(os.environ, {"HOME": self.ev, "USERPROFILE": self.ev}))

    def test_windows(self):
        with sistem("win32"):
            for deger, beklenen in ((None, self.ev), ("", self.ev),
                                    (r"D:\Kullanıcı Verisi\Local", r"D:\Kullanıcı Verisi\Local")):
                with self.subTest(deger=deger), mock.patch.dict(os.environ):
                    os.environ.pop("LOCALAPPDATA", None)
                    if deger is not None:
                        os.environ["LOCALAPPDATA"] = deger
                    self.assertEqual(pk.veri_klasoru(), os.path.join(beklenen, "TurKod"))
                    self.assertEqual(pk.veri_klasoru(yedek="Y"),
                                     os.path.join(beklenen if deger else "Y", "TurKod"))

    def test_linux(self):
        varsayilan = os.path.join(self.ev, ".local", "share", "TurKod")
        mutlak = os.path.abspath(os.path.join(self.kok, "xdg veri"))
        with sistem("linux"):
            for deger, beklenen in ((None, varsayilan), ("", varsayilan),
                                    ("goreli/yol", varsayilan),
                                    (mutlak, os.path.join(mutlak, "TurKod"))):
                with self.subTest(deger=deger), mock.patch.dict(os.environ):
                    os.environ.pop("XDG_DATA_HOME", None)
                    if deger is not None:
                        os.environ["XDG_DATA_HOME"] = deger
                    self.assertEqual(pk.veri_klasoru(), beklenen)

    def test_macos_ortamdan_etkilenmez(self):
        with sistem("darwin"), mock.patch.dict(os.environ, {"XDG_DATA_HOME": "/x",
                                                            "LOCALAPPDATA": "C:\\y"}):
            self.assertEqual(pk.veri_klasoru(), os.path.join(
                self.ev, "Library", "Application Support", "TurKod"))

    def test_port_dosyasi(self):
        with sistem("win32"), mock.patch.object(paths.tempfile, "gettempdir",
                                                return_value=self.kok):
            self.assertEqual(paths.port_dosyasi_yolu(),
                             os.path.join(self.kok, "turkod_backend_port"))
        xdg = os.path.join(self.kok, "xdg")
        with sistem("linux"), mock.patch.dict(os.environ, {"XDG_DATA_HOME": xdg}):
            yol = paths.port_dosyasi_yolu()
            self.assertEqual(yol, os.path.join(xdg, "TurKod", "backend_port"))
            self.assertTrue(os.path.isdir(os.path.dirname(yol)))

    def test_calisma_yolu_klasor_yerine_dosya_varsa_geciciye_duser(self):
        os.makedirs(self.ev)
        with open(os.path.join(self.ev, ".turkod"), "w") as f:
            f.write("dosya")
        gecici = os.path.join(self.kok, "tmp")
        os.makedirs(gecici)
        with mock.patch.object(sys, "frozen", False, create=True), \
                mock.patch.object(paths.tempfile, "gettempdir", return_value=gecici):
            yol = paths.calisma_yolu("sozluk.json")
        self.assertEqual(os.path.dirname(yol), os.path.join(gecici, paths.gecici_klasor_adi()))
        self.assertTrue(os.path.isdir(os.path.dirname(yol)))

    def test_calisma_yolu_paketliyken_veri_klasoru(self):
        xdg = os.path.join(self.kok, "xdg")
        with sistem("linux"), mock.patch.object(sys, "frozen", True, create=True), \
                mock.patch.dict(os.environ, {"XDG_DATA_HOME": xdg}):
            self.assertEqual(paths.calisma_yolu("a.json"), os.path.join(xdg, "TurKod", "a.json"))

    def test_kullanici_eki(self):
        with sistem("win32"):
            self.assertEqual(paths.kullanici_eki(), "")
        with sistem("linux"), mock.patch.object(os, "getuid", return_value=1000, create=True):
            self.assertEqual(paths.kullanici_eki(), "-1000")
            self.assertEqual(paths.gecici_klasor_adi(), "TurKod-1000")
            self.assertEqual(paths.port_dosyasi_adi(), "turkod_backend_port-1000")


# ==========================================================================
# Süreçler
# ==========================================================================
class SurecIzleyiciTestleri(unittest.TestCase):
    def test_kendini_kapat_sirasi_ve_hatalar_yutulur(self):
        sira = []
        with mock.patch.object(pk, "kendi_agacimi_oldur",
                               side_effect=lambda: (sira.append("agac"), 1 / 0)), \
                mock.patch.object(os, "_exit", side_effect=lambda k: sira.append(("cik", k))):
            surec_izleyici.kendini_kapat(lambda: (sira.append("temizle"), 1 / 0))
        self.assertEqual(sira, ["temizle", "agac", ("cik", 0)])

    def test_gecersiz_pid_izlenmez(self):
        with mock.patch.object(pk, "ebeveyni_izle") as izle:
            surec_izleyici.ebeveyni_izle(0)
            surec_izleyici.ebeveyni_izle(-5)
            izle.assert_not_called()
            temizle = mock.Mock()
            surec_izleyici.ebeveyni_izle(1234, temizle)
            pid, bitince = izle.call_args[0]
            self.assertEqual(pid, 1234)
            with mock.patch.object(pk, "kendi_agacimi_oldur"), \
                    mock.patch.object(os, "_exit") as cik:
                bitince()
            temizle.assert_called_once()
            cik.assert_called_once_with(0)

    def test_posix_hata_sessiz_degilse_iletilir(self):
        with sistem("linux"), mock.patch.object(_posix, "_torunlar",
                                                side_effect=OSError("pgrep yok")):
            pk.sureci_agacla_oldur(4321)   # sessiz: hata yutulur
            with self.assertRaises(OSError):
                pk.sureci_agacla_oldur(4321, sessiz=False)

    def test_gizli_surec_ayarlari_posixte_creationflags_yok(self):
        for ad in ("linux", "darwin"):
            with self.subTest(ad=ad), sistem(ad):
                ayar = pk.gizli_surec_ayarlari()
                self.assertNotIn("creationflags", ayar)
                self.assertEqual(ayar, {"start_new_session": True})
        with sistem("win32"):
            self.assertEqual(pk.gizli_surec_ayarlari(),
                             {"creationflags": windows.CREATE_NO_WINDOW})

    def test_posix_benzersiz_ad(self):
        d = tempfile.mkdtemp(prefix="turkod_ba_")
        self.addCleanup(shutil.rmtree, d, True)
        self.assertEqual(_posix.benzersiz_ad(d, "a.txt"), "a.txt")
        open(os.path.join(d, "a.txt"), "w").close()
        open(os.path.join(d, "a 2.txt"), "w").close()
        self.assertEqual(_posix.benzersiz_ad(d, "a.txt"), "a 3.txt")
        os.makedirs(os.path.join(d, "klasör"))
        self.assertEqual(_posix.benzersiz_ad(d, "klasör"), "klasör 2")


if __name__ == "__main__":
    unittest.main()
