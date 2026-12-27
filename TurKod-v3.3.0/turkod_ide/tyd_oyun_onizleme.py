"""TYD oyunlarının canlı önizlemesi.

Oyun önizlemede de gerçek motorda (Godot) çalışır; böylece fizik, ses ve 3D dahil her şey
Çalıştır'daki (F5) oyunla aynıdır. Motor bir kez, görünmeden açılır; önizleme paneli
(turkod_flutter/lib/tyd_oyun_onizleme.dart) kod değiştikçe oyunun metnini çalışan motora
gönderir (tyd/kitaplik/oyun/tyd_onizleme.gd), motor da görüntüyü panele yollar.

* oyun_metni: programın GDScript'i ve ekran ölçüsü (her değişiklikte).
* motoru_hazirla: motorun klasörü ve başlatma komutu (panel açılınca bir kez).

Önizlemedeki oyunun kayıtları (kullan dosya) ayrı bir klasördedir: yazarken kendiliğinden
çalışan oyun, asıl oyunun rekorunu bozmaz.
"""
import hashlib
import os
import shutil
import tempfile

GODOT_YOK = ("Oyunlar Godot oyun motoruyla çalışır. Motor bir kez indirilir (yaklaşık 80 MB). "
             "Aşağıdaki düğmeye bas ya da terminale şunu yaz: turkod godot kur")


def oyun_metni(agac, bilgi, dizin):
    """{"oyun": {"kod", "genişlik", "yükseklik"}} ya da gösterilecek {"bilgi": ...}.
    "izin": oyun bir köprüyle motorun kendi komutlarını çağırıyor (dosya, program, adres
    açabilir): Python gerektiren programlar gibi yazarken kendiliğinden çalıştırılmaz."""
    try:
        from . import platform_katmani
        from .diller.tyd_dili import _oyun_ekrani
        from .tyd.gdscript_uretici import gdscripte
        from .godot_yoneticisi import kuruluyor
    except ImportError:
        import platform_katmani  # type: ignore
        from diller.tyd_dili import _oyun_ekrani  # type: ignore
        from tyd.gdscript_uretici import gdscripte  # type: ignore
        from godot_yoneticisi import kuruluyor  # type: ignore
    if not platform_katmani.godot_bul():
        return {"bilgi": GODOT_YOK, "motor_yok": True, "kuruluyor": kuruluyor()}
    try:
        kod = gdscripte(agac, bilgi, (dizin or os.path.expanduser("~")).replace("\\", "/"))
    except ValueError as e:
        return {"bilgi": str(e)}
    _baslik, genislik, yukseklik = _oyun_ekrani(agac)
    return {"oyun": {"kod": kod, "genişlik": genislik, "yükseklik": yukseklik,
                     "izin": "T.godot_nesnesi(" in kod or "T.godot_betigi(" in kod}}   # kitaplığın köprüsü de


def motoru_hazirla(dosya=None):
    """{"komut": [...], "cwd": ..., "ortam": {...}} ya da {"hata": ...}. Panel ortama
    TYD_ONIZLEME=<kapı>:<anahtar> ekleyip komutu başlatır."""
    try:
        from . import calistirici, platform_katmani
        from .diller import tyd_dili
        from .godot_yoneticisi import oyun_calistiricisi
    except ImportError:
        import calistirici  # type: ignore
        import platform_katmani  # type: ignore
        from diller import tyd_dili  # type: ignore
        from godot_yoneticisi import oyun_calistiricisi  # type: ignore
    if not platform_katmani.godot_bul():
        return {"hata": GODOT_YOK}
    python_exe = calistirici.python_exe_bul()
    if not python_exe:
        return {"hata": "Python bulunamadı. TürKod'u yeniden kurmayı deneyin."}
    ad = os.path.splitext(os.path.basename(str(dosya or "adsiz").split(":")[-1]))[0]
    ad = "".join(c if c.isalnum() or c in " -_." else "_" for c in ad)[:40].strip(" .") or "adsiz"
    anahtar = hashlib.sha1(str(dosya or "adsiz").encode("utf-8")).hexdigest()[:10]
    try:
        klasor = tempfile.mkdtemp(prefix="turkod_oyun_onizleme_")
        calistirici.gecici_sahiplen(klasor)       # panel vazgeçerse TürKod kapanırken silinir
        proje = (tyd_dili._PROJE.replace("KAYIT_KLASORU", f"TurKod/oyun_onizleme/{ad} - {anahtar}")
                 .replace("BASLIK", "TurKod oyun onizlemesi")
                 .replace("GENISLIK", "64").replace("YUKSEKLIK", "64")
                 .replace("res://main.tscn", "res://onizleme.tscn")
                 .replace('config/icon="res://simge.png"\n', "")
                 .replace('config/windows_native_icon="res://simge.ico"\n', "")
                 .replace("[debug]\n", "[debug]\nfile_logging/enable_file_logging.pc=false\n")
                 .replace("[rendering]", "window/size/no_focus=true\nwindow/vsync/vsync_mode=0\n\n[rendering]"))
        with open(os.path.join(klasor, "project.godot"), "w", encoding="utf-8", newline="\n") as f:
            f.write(proje)
        with open(os.path.join(klasor, "onizleme.tscn"), "w", encoding="utf-8", newline="\n") as f:
            f.write(tyd_dili._SAHNE.replace("res://main.gd", "res://tyd_onizleme.gd")
                    .replace('type="Node2D"', 'type="Node"'))
        for gd in ("tyd.gd", "tyd_oyun.gd", "tyd_oyun3b.gd", "tyd_hazir.gd", "tyd_onizleme.gd"):
            shutil.copyfile(os.path.join(tyd_dili._OYUN_KITAPLIGI, gd), os.path.join(klasor, gd))
        baslatici = os.path.join(klasor, "baslat.py")
        with open(baslatici, "w", encoding="utf-8") as f:
            f.write(BASLATICI.replace("MOTOR", repr(oyun_calistiricisi())))
    except OSError as e:
        return {"hata": f"Oyun önizlemesi hazırlanamadı: {e}"}
    ortam = calistirici._ortam()
    fark = {k: v for k, v in ortam.items() if os.environ.get(k) != v}
    fark["PYTHONUTF8"] = "1"
    return {"komut": [python_exe, "-u", baslatici], "cwd": tempfile.gettempdir(), "ortam": fark}


# Motoru görünmeden başlatır, kapanınca klasörünü siler. Paketin dışında tek başına çalışır.
# Windows'ta motorun penceresi doğduğu anda, daha gösterilmeden "yalnızca ileti" alanına
# (HWND_MESSAGE) taşınır: ne ekranda ne görev çubuğunda bir an bile görünür, odağı da almaz.
# Göründükten sonra gizlemek yetmez: motor açılırken isteğe yanıt vermez, simge 2 saniye kalır.
# (Motorun kendi --wid seçeneği odağı alıyor.) Panel kapanınca motor kendisi kapanır
# (bağlantı kopar); TürKod çökerse stdin kapanır, motor buradan durdurulur.
BASLATICI = '''import os, shutil, subprocess, sys, threading, time
KLASOR = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(KLASOR, ".turkod_sahip"), "w") as f:
    f.write(str(os.getpid()))


def bitir(kod):
    os.chdir(os.path.dirname(KLASOR))
    shutil.rmtree(KLASOR, ignore_errors=True)
    sys.stdout.flush()
    os._exit(kod if 0 <= kod < 256 else 1)


try:
    p = subprocess.Popen([MOTOR, "--path", KLASOR], cwd=KLASOR, stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         creationflags=0x08000000 if os.name == "nt" else 0)
except OSError as e:
    print("ERROR:", e)
    bitir(1)


def aktar():
    for satir in iter(p.stdout.readline, b""):
        sys.stdout.write(satir.decode("utf-8", "replace").rstrip() + "\\n")
        sys.stdout.flush()


def panel_bekle():
    try:
        while sys.stdin.buffer.read(1024):
            pass
    except (OSError, ValueError):
        pass
    try:
        p.wait(8)
    except subprocess.TimeoutExpired:
        p.kill()


def gizle():
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    u.IsWindowVisible.argtypes = [wintypes.HWND]
    u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    u.SetParent.argtypes = [wintypes.HWND, wintypes.HWND]
    u.SetParent.restype = wintypes.HWND
    u.GetClassNameW.argtypes = u.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    kancasi = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

    def bak(pencere, _):
        sahip = wintypes.DWORD()
        yazi = ctypes.create_unicode_buffer(40)
        u.GetWindowThreadProcessId(pencere, ctypes.byref(sahip))
        if sahip.value != p.pid:             # motor bir aracı programla açılmış olabilir
            u.GetWindowTextW(pencere, yazi, 40)
            if not yazi.value.startswith("TurKod oyun onizlemesi"):
                return True
        u.GetClassNameW(pencere, yazi, 40)
        if yazi.value == "Engine":           # Godot'nun oyun penceresi
            u.SetParent(pencere, -3)
            tasindi.append(pencere)
        elif u.IsWindowVisible(pencere):
            u.ShowWindow(pencere, 0)
        return True
    bak = kancasi(bak)
    bas, tasindi = time.time(), []
    while p.poll() is None:
        u.EnumWindows(bak, 0)
        time.sleep(0.003 if not tasindi and time.time() - bas < 60 else 0.5)


for islev in [aktar, panel_bekle] + ([gizle] if os.name == "nt" else []):
    threading.Thread(target=islev, daemon=True).start()
kod = p.wait()
time.sleep(0.3)
bitir(kod)
'''
