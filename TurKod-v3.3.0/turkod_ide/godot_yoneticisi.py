"""TYD oyunları için Godot oyun motorunu indirip yönetir.

Godot TürKod'la gelmez (~80 MB); ilk oyundan önce `godot kur` (TürKod Kabuğu) ya da
`turkod godot kur` ile TürKod'un veri klasörüne (`<veri>/godot/`) indirilir. Sisteme
kurulum yapılmaz, PATH değişmez; `godot kaldır` klasörü siler.

Sürüm sabittir (TYD oyunları bu sürümle denenir). Paket Godot'un resmî GitHub sürüm
sayfasından indirilir ve aynı sayfadaki SHA512-SUMS.txt ile doğrulanır; özet tutmazsa
hiçbir şey kurulmaz. TYD_GODOT_ADRES ortam değişkeni indirme adresini değiştirir
(ayna ya da deneme sunucusu; içinde {dosya} olmalı).
"""
import hashlib
import io
import os
import shutil
import stat
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

try:
    from . import platform_katmani
except ImportError:  # paketsiz çalıştırma
    import platform_katmani  # type: ignore

SURUM = "4.6.2-stable"
ADRES = "https://github.com/godotengine/godot/releases/download/{surum}/{dosya}"
OZETLER = "SHA512-SUMS.txt"


class GodotHatasi(Exception):
    pass


def klasor():
    return os.path.join(platform_katmani.veri_klasoru(), "godot")


def _kilit_yolu():
    return klasor() + ".kuruluyor"


def kuruluyor():
    """Motor şu anda (bu ya da başka bir TürKod'da) indirilip kuruluyor mu? Yarıda kalmış
    kurulumun kilidi sayılmaz: süreci kapanmıştır ya da kilit bir saatten eskidir."""
    try:
        from .calistirici import _surec_yasiyor
    except ImportError:
        from calistirici import _surec_yasiyor
    try:
        if time.time() - os.path.getmtime(_kilit_yolu()) > 3600:
            return False
        with open(_kilit_yolu(), encoding="ascii") as f:
            return bool(_surec_yasiyor(int(f.read().strip())))
    except (OSError, ValueError):
        return False


def _adres(dosya):
    sablon = os.environ.get("TYD_GODOT_ADRES") or ADRES
    return sablon.format(surum=SURUM, dosya=dosya)


def _indir(adres, hedef, yaz=None, etiket=""):
    istek = urllib.request.Request(adres, headers={"User-Agent": "TurKod"})
    try:
        with urllib.request.urlopen(istek, timeout=60) as yanit, open(hedef, "wb") as f:
            toplam = int(yanit.headers.get("Content-Length") or 0)
            inen, son_yuzde = 0, -10
            while True:
                parca = yanit.read(256 * 1024)
                if not parca:
                    break
                f.write(parca)
                inen += len(parca)
                if yaz and toplam:
                    yuzde = inen * 100 // toplam
                    if yuzde >= son_yuzde + 10:
                        son_yuzde = yuzde - yuzde % 10
                        yaz(f"[Godot] {etiket} indiriliyor: %{son_yuzde} "
                            f"({inen / 1e6:.0f}/{toplam / 1e6:.0f} MB)")
    except urllib.error.HTTPError as e:
        raise GodotHatasi(f"İndirilemedi ({e.code}): {adres}") from None
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise _ag_hatasi(e) from None


def _ag_hatasi(e):
    if getattr(e, "errno", None) == 28:              # ENOSPC
        return GodotHatasi("Diskte yer kalmadı; indirme durduruldu. Biraz yer açıp yeniden dene.")
    return GodotHatasi("İnternete bağlanılamadı ya da indirme yarıda kaldı. "
                       f"Bağlantını denetleyip yeniden dene. ({getattr(e, 'reason', e)})")


def _bos_yer_denetle(klasor_yolu, gereken_mb):
    try:
        bos = shutil.disk_usage(klasor_yolu).free / 1e6
    except OSError:
        return
    if bos < gereken_mb:
        raise GodotHatasi(f"Diskte yeterli yer yok: en az {gereken_mb:.0f} MB gerekli, "
                          f"{bos:.0f} MB boş. Biraz yer açıp yeniden dene.")


class _Akis:
    """İndirilen akışı okur; okunan her baytı SHA-512'ye katar (geri koyma tamponlu)."""

    def __init__(self, yanit, yaz, etiket):
        self.yanit, self.yaz, self.etiket = yanit, yaz, etiket
        self.h = hashlib.sha512()
        self.tampon = b""
        self.inen = 0
        self.toplam = int(yanit.headers.get("Content-Length") or 0)
        self.son_yuzde = -10

    def _cek(self, n):
        parca = self.yanit.read(n)
        if parca:
            self.h.update(parca)
            self.inen += len(parca)
            if self.yaz and self.toplam:
                yuzde = self.inen * 100 // self.toplam
                if yuzde >= self.son_yuzde + 10:
                    self.son_yuzde = yuzde - yuzde % 10
                    self.yaz(f"[Godot] {self.etiket} indiriliyor: %{self.son_yuzde} "
                             f"({self.inen / 1e6:.0f}/{self.toplam / 1e6:.0f} MB)")
        return parca

    def oku(self, n):
        """En çok n bayt (akış bitince eksik)."""
        while len(self.tampon) < n:
            parca = self._cek(max(256 * 1024, n - len(self.tampon)))
            if not parca:
                break
            self.tampon += parca
        sonuc, self.tampon = self.tampon[:n], self.tampon[n:]
        return sonuc

    def tam_oku(self, n):
        b = self.oku(n)
        if len(b) != n:
            raise GodotHatasi("İndirme yarıda kaldı (paket eksik geldi). Yeniden dene.")
        return b

    def bitir(self):
        while self._cek(1024 * 1024):
            pass


def _akistan_cikar(adres, istenenler, yaz, etiket):
    """ZIP paketini diske yazmadan akış olarak okur: bütün baytların SHA-512'sini hesaplar,
    yalnızca `istenenler`deki girdileri ({paketteki adı: hedef dosya}) açar. Döndürür: SHA-512
    (onaltılık) ve bulunan girdiler."""
    import struct
    import zlib
    istek = urllib.request.Request(adres, headers={"User-Agent": "TurKod"})
    bulunan = set()
    try:
        with urllib.request.urlopen(istek, timeout=60) as yanit:
            a = _Akis(yanit, yaz, etiket)
            while True:
                imza = a.oku(4)
                if imza != b"PK\x03\x04":                # merkezi dizin (ya da son): gerisi yalnızca özet
                    a.bitir()
                    break
                (_s, bayrak, yontem, _t, _g, _crc, boy, _acik, ad_uz, ek_uz) = struct.unpack(
                    "<HHHHHIIIHH", a.tam_oku(26))
                ad = a.tam_oku(ad_uz).decode("utf-8" if bayrak & 0x800 else "cp437")
                ek = a.tam_oku(ek_uz)
                if bayrak & 0x08:
                    raise GodotHatasi("Şablon paketi beklenmedik biçimde (veri tanımlayıcısı); kurulmadı.")
                if boy == 0xFFFFFFFF:                    # zip64: gerçek boy ek alanda
                    i = 0
                    while i + 4 <= len(ek):
                        kimlik, uz = struct.unpack("<HH", ek[i:i + 4])
                        if kimlik == 0x0001:
                            boy = struct.unpack("<Q", ek[i + 12:i + 20])[0]
                            break
                        i += 4 + uz
                if ad not in istenenler:
                    kalan = boy
                    while kalan:
                        kalan -= len(a.tam_oku(min(kalan, 1024 * 1024)))
                    continue
                if yontem not in (0, 8):
                    raise GodotHatasi("Şablon paketinde desteklenmeyen sıkıştırma; kurulmadı.")
                acici = zlib.decompressobj(-15) if yontem == 8 else None
                with open(istenenler[ad], "wb") as f:
                    kalan = boy
                    while kalan:
                        parca = a.tam_oku(min(kalan, 1024 * 1024))
                        kalan -= len(parca)
                        f.write(acici.decompress(parca) if acici else parca)
                    if acici:
                        f.write(acici.flush())
                bulunan.add(ad)
            ozet = a.h.hexdigest()
    except urllib.error.HTTPError as e:
        raise GodotHatasi(f"İndirilemedi ({e.code}): {adres}") from None
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise _ag_hatasi(e) from None
    return ozet, bulunan


def _beklenen_ozet(ozetler_dosyasi, paket):
    with open(ozetler_dosyasi, encoding="utf-8", errors="replace") as f:
        for satir in f:
            parcalar = satir.split()
            if len(parcalar) == 2 and parcalar[1].lstrip("*") == paket:
                return parcalar[0].lower()
    raise GodotHatasi(f"Doğrulama listesinde {paket} yok; indirme güvenli değil, kurulmadı.")


def _sha512(dosya):
    h = hashlib.sha512()
    with open(dosya, "rb") as f:
        for parca in iter(lambda: f.read(1024 * 1024), b""):
            h.update(parca)
    return h.hexdigest()


def kurulu():
    """İndirilmiş Godot'un yolu ya da None (yalnızca TürKod'un kendi klasörü)."""
    import glob
    for kalip in platform_katmani.secili().GODOT_ADLARI:
        bulunan = sorted(glob.glob(os.path.join(klasor(), kalip)), reverse=True)
        if bulunan:
            return bulunan[0]
    return None


def kur(yaz=print):
    """Godot'u indirir, doğrular ve veri klasörüne açar. Kurulan yolu döndürür."""
    paket = platform_katmani.godot_paketi(SURUM)
    hedef = klasor()
    if kurulu():
        yaz(f"[Godot] Zaten kurulu: {kurulu()}")
        return kurulu()
    if kuruluyor():
        raise GodotHatasi("Oyun motoru zaten kuruluyor; bitmesini bekle.")
    gecici = tempfile.mkdtemp(prefix="turkod_godot_")
    try:
        os.makedirs(os.path.dirname(hedef), exist_ok=True)
        with open(_kilit_yolu(), "w", encoding="ascii") as f:
            f.write(str(os.getpid()))
        yaz(f"[Godot] Godot {SURUM} indiriliyor (yaklaşık 80 MB). Kaynak: godotengine (GitHub).")
        ozetler = os.path.join(gecici, OZETLER)
        _indir(_adres(OZETLER), ozetler)
        beklenen = _beklenen_ozet(ozetler, paket)
        zip_yolu = os.path.join(gecici, paket)
        _indir(_adres(paket), zip_yolu, yaz, "Godot")
        yaz("[Godot] Dosyanın doğruluğu denetleniyor (SHA-512)...")
        if _sha512(zip_yolu) != beklenen:
            raise GodotHatasi("İndirilen dosya doğrulanamadı (özet tutmuyor); güvenlik için "
                              "kurulmadı. Yeniden dene.")
        acilan = os.path.join(gecici, "acilan")
        with zipfile.ZipFile(zip_yolu) as z:
            for ad in z.namelist():                # zip dışına yazma girişimini engelle
                tam = os.path.realpath(os.path.join(acilan, ad))
                if not tam.startswith(os.path.realpath(acilan) + os.sep) and tam != os.path.realpath(acilan):
                    raise GodotHatasi("Paketin içinde güvensiz bir dosya yolu var; kurulmadı.")
            z.extractall(acilan)
        if os.name != "nt":                        # yerine konmadan önce çalıştırılabilir olsun
            for kok, _d, dosyalar in os.walk(acilan):
                for d in dosyalar:
                    p = os.path.join(kok, d)
                    if os.path.basename(p).startswith("Godot") or kok.endswith("MacOS"):
                        os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        os.makedirs(hedef, exist_ok=True)
        for ad in os.listdir(hedef):               # eski motor silinir, şablon korunur
            if ad != "sablon":
                eski = os.path.join(hedef, ad)
                shutil.rmtree(eski) if os.path.isdir(eski) else os.remove(eski)
        for ad in os.listdir(acilan):
            shutil.move(os.path.join(acilan, ad), os.path.join(hedef, ad))
        yol = kurulu()
        if not yol:
            raise GodotHatasi("Paket açıldı ama Godot programı içinde bulunamadı.")
        yaz(f"[Godot] Kuruldu: {yol}")
        yaz("[Godot] Artık TYD oyunlarını Canlı Önizleme'de ve Çalıştır (F5) ile oynayabilirsin.")
        return yol
    finally:
        shutil.rmtree(gecici, ignore_errors=True)
        try:
            os.remove(_kilit_yolu())
        except OSError:
            pass


# ------------------------------------------------------------------ dışa aktarma şablonu
SABLON_PAKETI = "Godot_v{surum}_export_templates.tpz"


# Oyunu web sayfası yapan şablon. "nothreads": sayfanın konacağı sitenin özel bir başlık (COOP/COEP)
# göndermesi gerekmez; GitHub Pages gibi sıradan yerlerde de çalışır.
WEB_SABLONU = "templates/web_nothreads_release.zip"
# Şablon paketi 1.25 GB'tır, web parçası yalnızca birkaç MB. Paketin SHA512-SUMS.txt'deki özeti ancak
# paketin tamamı okununca denetlenebilir; bu sürümün web parçasının özeti, tamamı bir kez doğrulanmış
# paketten alınıp buraya yazıldı. Böylece yalnızca parçanın kendisi indirilip yine doğrulanır.
# SURUM değişince burası da değişmeli; özet yoksa ya da tutmazsa paketin tamamı okunur.
WEB_SABLONU_OZETI = {
    "4.6.2-stable": "13bbb6eaf92d126a5fcd5126bc076b13d11066f98526749e1619620298eea0d4"
                    "abf03f5b8526c5f39c09fca2d28e0271199b56a043cb314ca24607003848f563",
}


def _sablon_dosyasi(ic):
    return os.path.join(klasor(), "sablon", SURUM, os.path.basename(ic))


def sablon_yolu():
    """Kurulu dışa aktarma şablonunun (bu sistemin oyun çalıştırıcısı) yolu ya da None."""
    yol = _sablon_dosyasi(platform_katmani.godot_disa_aktarma()[0])
    return yol if os.path.isfile(yol) else None


def web_sablonu_yolu():
    """Kurulu web şablonunun (oyunu web sayfası yapan parça) yolu ya da None."""
    yol = _sablon_dosyasi(WEB_SABLONU)
    return yol if os.path.isfile(yol) else None


def sablon_kur(yaz=print):
    """Dışa aktarma şablonunu indirir (~1.25 GB, bütün sistemler); yalnızca bu sistemin
    çalıştırıcısını ve web parçasını saklar. Paket diske yazılmaz: akış olarak okunurken
    SHA-512'si hesaplanır ve yalnızca gereken dosyalar açılır (diskte ~150 MB yer yeter)."""
    ic = platform_katmani.godot_disa_aktarma()[0]
    if sablon_yolu():
        yaz(f"[Godot] Şablon zaten kurulu: {sablon_yolu()}")
        web_sablonu_kur(yaz)
        return sablon_yolu()
    yaz("[Godot] Oyun şablonu indiriliyor (yaklaşık 1.25 GB, bir kez; diske yalnızca "
        "gereken parçalar yazılır). Bu biraz sürebilir.")
    _sablonlari_akistan_kur([ic] + ([] if web_sablonu_yolu() else [WEB_SABLONU]), yaz)
    yaz("[Godot] Artık oyunların EXE'si temiz ve küçük olacak" +
        ("; oyunlarını web sayfası da yapabilirsin." if web_sablonu_yolu() else "."))
    return sablon_yolu()


def _sablonlari_akistan_kur(icler, yaz):
    """icler'in ilki pakette mutlaka olmalıdır; ötekiler varsa alınır."""
    paket = SABLON_PAKETI.format(surum=SURUM)
    hedefler = {ic: _sablon_dosyasi(ic) for ic in icler}
    hedef_klasor = os.path.join(klasor(), "sablon", SURUM)
    os.makedirs(hedef_klasor, exist_ok=True)
    _bos_yer_denetle(hedef_klasor, 250)
    gecici = tempfile.mkdtemp(prefix="turkod_sablon_")
    try:
        ozetler = os.path.join(gecici, OZETLER)
        _indir(_adres(OZETLER), ozetler)
        beklenen = _beklenen_ozet(ozetler, paket)
        ozet, bulunan = _akistan_cikar(_adres(paket), {ic: h + ".yeni" for ic, h in hedefler.items()}, yaz, "Şablon")
        yaz("[Godot] Dosyanın doğruluğu denetleniyor (SHA-512)...")
        if ozet != beklenen:
            raise GodotHatasi("İndirilen şablon doğrulanamadı (özet tutmuyor); kurulmadı.")
        if icler[0] not in bulunan:
            raise GodotHatasi(f"Şablon paketinde {icler[0]} yok.")
        for hedef in (hedefler[ic] for ic in icler if ic in bulunan):
            os.replace(hedef + ".yeni", hedef)
            if os.name != "nt":
                os.chmod(hedef, os.stat(hedef).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            yaz(f"[Godot] Şablon kuruldu: {hedef}")
    finally:
        shutil.rmtree(gecici, ignore_errors=True)
        for hedef in hedefler.values():
            if os.path.exists(hedef + ".yeni"):      # yarıda kaldıysa yarım dosya kalmasın
                os.remove(hedef + ".yeni")


class _AralikYok(Exception):
    """Sunucu dosyanın yalnızca bir parçasını veremiyor."""


class _UzakDosya(io.RawIOBase):
    """İnternetteki dosyanın yalnızca okunan yerlerini indirir (HTTP Range); zipfile bununla
    paketin yalnızca istenen girdisini okur."""

    def __init__(self, adres):
        self.adres, self.yer = adres, 0
        with self._iste(0, 0) as yanit:
            self.boy = int(yanit.headers["Content-Range"].rpartition("/")[2])

    def _iste(self, bas, son):
        istek = urllib.request.Request(self.adres, headers={"User-Agent": "TurKod",
                                                            "Range": f"bytes={bas}-{son}"})
        yanit = urllib.request.urlopen(istek, timeout=60)
        if yanit.status != 206 or not yanit.headers.get("Content-Range"):
            yanit.close()
            raise _AralikYok
        return yanit

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.yer

    def seek(self, yer, nereden=0):
        self.yer = yer + (0 if nereden == 0 else self.yer if nereden == 1 else self.boy)
        return self.yer

    def readinto(self, b):
        if self.yer >= self.boy or not len(b):
            return 0
        with self._iste(self.yer, min(self.yer + len(b), self.boy) - 1) as yanit:
            veri = yanit.read()
        b[:len(veri)] = veri
        self.yer += len(veri)
        return len(veri)


def _web_parcasini_indir(hedef, yaz):
    """Paketten yalnızca web şablonunu indirir. Döndürür: SHA-512'si tuttu mu (dosya yerinde mi)?"""
    yaz("[Godot] Oyunu web sayfası yapan parça indiriliyor (yaklaşık 10 MB, bir kez).")
    h = hashlib.sha512()
    try:
        uzak = io.BufferedReader(_UzakDosya(_adres(SABLON_PAKETI.format(surum=SURUM))), 1024 * 1024)
        with zipfile.ZipFile(uzak) as z, z.open(WEB_SABLONU) as f, open(hedef, "wb") as cikti:
            for parca in iter(lambda: f.read(1024 * 1024), b""):
                h.update(parca)
                cikti.write(parca)
    except (_AralikYok, KeyError, ValueError, zipfile.BadZipFile):
        return False
    except urllib.error.HTTPError as e:
        raise GodotHatasi(f"İndirilemedi ({e.code}): {e.url}") from None
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise _ag_hatasi(e) from None
    return h.hexdigest() == WEB_SABLONU_OZETI[SURUM]


def web_sablonu_kur(yaz=print):
    """Oyunu web sayfası yapan şablonu kurar: önce yalnızca o parça indirilir; olmazsa paketin
    tamamı akış olarak okunur (diske yine yalnızca bu parça yazılır)."""
    if web_sablonu_yolu():
        yaz(f"[Godot] Web şablonu zaten kurulu: {web_sablonu_yolu()}")
        return web_sablonu_yolu()
    hedef = _sablon_dosyasi(WEB_SABLONU)
    if SURUM in WEB_SABLONU_OZETI:
        os.makedirs(os.path.dirname(hedef), exist_ok=True)
        try:
            if _web_parcasini_indir(hedef + ".yeni", yaz):
                os.replace(hedef + ".yeni", hedef)
                yaz(f"[Godot] Web şablonu kuruldu: {hedef}")
                return hedef
        finally:
            if os.path.exists(hedef + ".yeni"):
                os.remove(hedef + ".yeni")
    yaz("[Godot] Web şablonu tek başına alınamadı; paketin tamamı okunuyor (yaklaşık 1.25 GB, bir kez; "
        "diske yalnızca gereken parça yazılır). Bu biraz sürebilir.")
    _sablonlari_akistan_kur([WEB_SABLONU], yaz)
    return web_sablonu_yolu()


def oyun_calistiricisi():
    """Şablon yoksa EXE'ye konacak Godot: konsolsuz (pencereli) sürüm."""
    yol = platform_katmani.godot_bul()
    if yol and yol.lower().endswith("_console.exe"):
        pencereli = yol[:-len("_console.exe")] + ".exe"
        if os.path.isfile(pencereli):
            return pencereli
    return yol


def kaldir(yaz=print):
    if not os.path.isdir(klasor()):
        yaz("[Godot] TürKod'un indirdiği bir Godot yok.")
        return
    try:
        shutil.rmtree(klasor())
    except OSError:
        raise GodotHatasi("Oyun motoru şu anda çalışıyor; açık oyunları ve oyun dosyalarının "
                          "sekmelerini kapatıp yeniden dene.") from None
    yaz(f"[Godot] Kaldırıldı: {klasor()}")


def durum(yaz=print):
    yol = platform_katmani.godot_bul()
    if not yol:
        yaz("[Godot] Kurulu değil. Kurmak için: godot kur")
    elif os.path.realpath(yol).startswith(os.path.realpath(klasor())):
        yaz(f"[Godot] Kurulu (TürKod indirdi, {SURUM}): {yol}")
    else:
        yaz(f"[Godot] Bilgisayardaki Godot kullanılıyor: {yol}")
    if sablon_yolu():
        yaz(f"[Godot] Oyun şablonu kurulu: {sablon_yolu()}")
    else:
        yaz("[Godot] Oyun şablonu yok (temiz oyun EXE'si için: godot şablon)")
    if web_sablonu_yolu():
        yaz(f"[Godot] Web şablonu kurulu: {web_sablonu_yolu()}")
    else:
        yaz("[Godot] Web şablonu yok (oyunu web sayfası yapmak için: godot web)")


YARDIM = """Godot, TYD oyunlarını çalıştıran oyun motorudur.
  godot kur      Godot'u indirir ve TürKod'un klasörüne kurar (yaklaşık 80 MB)
  godot durum    Hangi Godot'un kullanıldığını söyler
  godot şablon   Oyunları temiz EXE yapmak için dışa aktarma şablonunu kurar (~1.25 GB, bir kez)
  godot web      Oyunları web sayfası yapmak için gereken küçük parçayı kurar (~10 MB, bir kez)
  godot kaldır   TürKod'un indirdiği Godot'u ve şablonu siler"""


def komut(parcalar, yaz=print):
    """godot kur | durum | şablon | web | kaldır. Çıkış kodu döndürür."""
    alt = (parcalar[0].lower() if parcalar else "durum")
    alt = {"kaldir": "kaldır", "sil": "kaldır", "yukle": "kur", "yükle": "kur",
           "install": "kur", "status": "durum", "sablon": "şablon"}.get(alt, alt)
    try:
        if alt == "kur":
            kur(yaz)
        elif alt == "şablon":
            sablon_kur(yaz)
        elif alt == "web":
            web_sablonu_kur(yaz)
        elif alt == "kaldır":
            kaldir(yaz)
        elif alt == "durum":
            durum(yaz)
        else:
            yaz(YARDIM)
            return 0 if alt in ("yardım", "yardim", "--yardim", "-h") else 2
    except GodotHatasi as e:
        yaz(f"[HATA] {e}")
        return 1
    return 0
