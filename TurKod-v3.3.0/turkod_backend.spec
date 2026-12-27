# -*- mode: python ; coding: utf-8 -*-
# Kullanım (backend_main.py ile aynı klasörden):
#     pyinstaller --noconfirm --clean turkod_backend.spec
#
# Gereksinim: PyInstaller >= 6.0. Onedir çıktısı  backend\turkod_backend.exe +
# backend\_internal\  düzeninde olur. Kullanıcı programlarını çalıştıran Python
# sonradan backend\_internal\python_embed\ altına konur (platform_katmani.
# kullanici_python_bul): Windows'ta python.exe (build_release.ps1), Linux ve
# macOS'ta bin/python3 (platformlar/python_embed_hazirla.sh). Bu tanım üç
# sistemde de kullanılır; her paket kendi sisteminde derlenir.
import os
import sys
from PyInstaller.utils.hooks import collect_all

# .ico simgeleri yalnızca Windows çalıştırılabilir dosyalarına gömülür; Linux'ta
# yok sayılır, macOS'ta .icns ister (uygulama simgesi .app paketinden gelir).
WINDOWS = sys.platform == "win32"

KOK = os.path.abspath(SPECPATH)
PAKET = os.path.join(KOK, "turkod_ide")

datas, binaries, hiddenimports = [], [], []

# IDE'nin hiç kullanmadığı, ek bağımlılık isteyen alt modüller: içe aktarılmaya
# çalışılınca derlemede uyarı veriyorlardı (openai.helpers -> numpy,
# anthropic._vendor.httpx_aiohttp -> aiohttp, google.genai.tests -> pytest).
# Paketlenmemeleri çalışmayı etkilemez, yalnızca boyutu küçültür.
ATLANAN_ALT_MODULLER = ("openai.helpers", "openai._vendor.httpx_aiohttp",
                        "anthropic._vendor.httpx_aiohttp", "google.genai.tests")


def _alt_modul_al(ad):
    return not any(ad == a or ad.startswith(a + ".")
                   for a in ATLANAN_ALT_MODULLER)


# Dinamik import eden ya da veri dosyası isteyen paketler.
# (uvicorn: loop/protocol/lifespan seçimleri string ile import edilir.)
for paket in ("uvicorn", "websockets", "openai", "anthropic", "groq",
              "google.genai", "certifi", "tzdata"):
    try:
        d, b, h = collect_all(paket, filter_submodules=_alt_modul_al)
        datas += d
        binaries += b
        hiddenimports += h
    except Exception as e:  # paket build ortamında kurulu değilse atla
        print(f"[spec] {paket} atlandı: {e}")

# dictionary.py ilk olarak <_MEIPASS>\TurKod_Sozluk.txt yoluna bakar.
datas.append((os.path.join(PAKET, "TurKod_Sozluk.txt"), "."))
# Yerel AI sunucusu ayrı bir Python (motorun kurulu olduğu python_embed) ile
# çalıştırılır; bu yüzden .pyc değil, düz dosya olarak <_MEIPASS>\ altına konur.
datas.append((os.path.join(PAKET, "yerel_sunucu.py"), "."))
# Kodi: Türkçe sesi (Windows konuşma motoru).
datas.append((os.path.join(PAKET, "kodi_ses.ps1"), "."))
# EXE'ye dönüştürme: bu iki dosya kullanıcının EXE'sinin İÇİNE kopyalanır
# (exe_donusturucu._sablon_dosyasi); PyInstaller python_embed ile çalıştığından
# .pyc değil, düz dosya olarak <_MEIPASS>\ altına konur.
datas.append((os.path.join(PAKET, "exe_terminali.py"), "."))
datas.append((os.path.join(PAKET, "cikti_cevirici.py"), "."))
hiddenimports.append("turkod_ide.exe_donusturucu")
# TYD: çalışma kitaplığı her çalıştırmada programın klasörüne kopyalanır
# (diller/tyd_dili._CALISMA = <_MEIPASS>/turkod_ide/tyd/calisma.py): düz dosya olmalı.
datas.append((os.path.join(PAKET, "tyd", "calisma.py"), os.path.join("turkod_ide", "tyd")))
# Oyun alanı (kullan oyun): Godot projesine kopyalanan GDScript kitaplıkları.
datas.append((os.path.join(PAKET, "tyd", "kitaplik", "oyun", "tyd.gd"),
              os.path.join("turkod_ide", "tyd", "kitaplik", "oyun")))
datas.append((os.path.join(PAKET, "tyd", "kitaplik", "oyun", "tyd_oyun.gd"),
              os.path.join("turkod_ide", "tyd", "kitaplik", "oyun")))
datas.append((os.path.join(PAKET, "tyd", "kitaplik", "oyun", "tyd_oyun3b.gd"),
              os.path.join("turkod_ide", "tyd", "kitaplik", "oyun")))
# Oyunda kullan dosya / tarih (yalnızca bunları kullanan oyunun main.gd'si yükler).
datas.append((os.path.join(PAKET, "tyd", "kitaplik", "oyun", "tyd_hazir.gd"),
              os.path.join("turkod_ide", "tyd", "kitaplik", "oyun")))
# Oyunların canlı önizlemesi: motorun içinde çalışan sahne.
datas.append((os.path.join(PAKET, "tyd", "kitaplik", "oyun", "tyd_onizleme.gd"),
              os.path.join("turkod_ide", "tyd", "kitaplik", "oyun")))
hiddenimports.append("turkod_ide.tyd_oyun_onizleme")
hiddenimports.append("turkod_ide.tyd_oyun_web")
hiddenimports.append("turkod_ide.tyd.gdscript_uretici")
hiddenimports += ["turkod_ide.tyd.gd_hizli", "turkod_ide.tyd.gd_turler"]
hiddenimports.append("turkod_ide.godot_yoneticisi")
# Alan kitaplıkları (kullan yapay_zekâ) da aynı yolla programın klasörüne kopyalanır.
datas.append((os.path.join(PAKET, "tyd", "kitaplik", "yapay_zeka.py"),
              os.path.join("turkod_ide", "tyd", "kitaplik")))
datas.append((os.path.join(PAKET, "tyd", "kitaplik", "standart.py"),
              os.path.join("turkod_ide", "tyd", "kitaplik")))
# Öğrenme kipi: pencere ve oyun görevlerini deneyen betik (ogrenme._dene)
datas.append((os.path.join(PAKET, "tyd", "kitaplik", "gorev_deneme.py"),
              os.path.join("turkod_ide", "tyd", "kitaplik")))
# turkod dışa_aktar --dil javascript: npm paketine kopyalanan çalışma kitaplığı
datas.append((os.path.join(PAKET, "tyd", "kitaplik", "tyd_calisma.js"),
              os.path.join("turkod_ide", "tyd", "kitaplik")))
# TürKod'la gelen köprüler (kullan python "math" ... Türkçe adlar).
for _k in os.listdir(os.path.join(PAKET, "tyd", "kopruler")):
    if _k.endswith(".tydk"):
        datas.append((os.path.join(PAKET, "tyd", "kopruler", _k),
                      os.path.join("turkod_ide", "tyd", "kopruler")))
# İşlev içinden yüklenenler: EXE'ye Dönüştür (Dart'a derleme) ve canlı önizleme.
hiddenimports += ["turkod_ide.tyd_exe", "turkod_ide.tyd_web", "turkod_ide.tyd.kopru",
                  "turkod_ide.tyd.kopru_cikar", "turkod_ide.tyd.kopru_sozluk", "turkod_ide.tyd.disa_aktar", "turkod_ide.tyd.js_uretici", "turkod_ide.tyd.dart_uretici",
                  "turkod_ide.tyd.ara_temsil", "turkod_ide.tyd.bicimleyici"]
# Kütüphane Rehberi (Öğren menüsü) yalnızca ilk açılışta, işlev içinden yüklenir.
hiddenimports += ["turkod_ide.kutuphane_rehberi", "turkod_ide.kutuphane_aciklamalari"]
# updater.mevcut_surum() <_MEIPASS>\surum.txt dosyasını okur (tek sürüm kaynağı).
datas.append((os.path.join(KOK, "surum.txt"), "."))
# Terminal penceresi + .trpy dosya simgesi (calistirici.ikon_yolu, turkod.iss DefaultIcon).
# build_release.ps1 küçük boyutları da içeren bir kopyayı build\ikon\ altına üretir;
# yoksa (elle derleme) yalnızca 256 px'lik kaynak kullanılır.
EDITOR_IKON = os.path.join(KOK, "build", "ikon", "editor-logo.ico")
if not os.path.exists(EDITOR_IKON):
    EDITOR_IKON = os.path.join(PAKET, "editor-logo.ico")
datas.append((EDITOR_IKON, "."))
# TürKod Terminali simgesi: turkod.exe, Başlat menüsü kısayolu ve kabuk penceresi.
TERMINAL_IKON = os.path.join(PAKET, "terminal-logo.ico")
datas.append((TERMINAL_IKON, "."))
# Çalışan programın pencerelerinin simgesi (runner.program_ikonu_yolu); görev
# çubuğunda python.exe simgesinin yerini alır.
datas.append((os.path.join(PAKET, "program-logo.ico"), "."))
datas.append((os.path.join(PAKET, "program-logo.png"), "."))  # pygame .ico okuyamaz

a = Analysis(
    [os.path.join(KOK, "backend_main.py")],
    pathex=[KOK],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    # ide_core yalnızca yedek font listesi için matplotlib dener; yüzlerce MB
    # ekler. Tk varken zaten kullanılmıyor.
    excludes=["matplotlib", "IPython", "pytest"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="turkod_backend",
    console=False,          # siyah pencere açılmasın
    upx=False,              # UPX: antivirüs yanlış pozitifi + imza sorunları
    icon=os.path.join(PAKET, "turkod.ico") if WINDOWS else None,
)

# PATH'e eklenen `turkod` komutu: aynı giriş noktası, konsollu. backend_main.py
# exe adından (turkod.exe) konsol kipini anlar; _internal\ klasörünü paylaşır.
exe_konsol = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="turkod",
    console=True,
    upx=False,
    # Eskiden .trpy belge simgesi kullanılıyordu; kabuk penceresi ve görev
    # çubuğu için kendi terminal simgesi.
    icon=TERMINAL_IKON if WINDOWS else None,
)

coll = COLLECT(
    exe,
    exe_konsol,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="backend",
)
