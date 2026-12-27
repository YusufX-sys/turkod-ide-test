"""TYD programını EXE'ye / uygulamaya dönüştürme.

TYD programı Dart'a çevrilir (tyd/dart_uretici.py) ve derlenir:
- Pencereli program: Flutter projesi kurulup `flutter build <sistem> --release`.
  Proje, veri klasöründe programa özel bir yerde tutulur; ikinci derleme çok daha kısadır.
  Çıktı bir klasördür (Windows/Linux) ya da .app paketidir (macOS).
- Penceresiz program: `dart compile exe` ile tek dosyalık program.
Flutter SDK yoksa pencereli program TYD oynatıcısıyla birlikte paketlenir (oynatıcı
yanındaki program.tydj'yi açar); penceresiz program için SDK gerekir.
"""
import hashlib
import json
import os
import re
import shutil
import tempfile
import time

try:
    from . import platform_katmani
    from .diller.tyd_dili import _cozumle_denetle
    from .exe_donusturucu import (_boyut_mb, _calistir_akit, _gecersiz_karakterleri_at,
                                  _sablon_dosyasi, _yazilabilir_mi, _AYRILMIS_ADLAR)
    from .tyd.ara_temsil import ara_temsil
    from .tyd.dart_uretici import c_kopruleri, darta, exe_bagimliliklari
    from .tyd.birlestir import python_gerekir
except ImportError:  # paketsiz çalıştırma
    import platform_katmani  # type: ignore
    from diller.tyd_dili import _cozumle_denetle  # type: ignore
    from exe_donusturucu import (_boyut_mb, _calistir_akit, _gecersiz_karakterleri_at,  # type: ignore
                                 _sablon_dosyasi, _yazilabilir_mi, _AYRILMIS_ADLAR)
    from tyd.ara_temsil import ara_temsil  # type: ignore
    from tyd.dart_uretici import c_kopruleri, darta, exe_bagimliliklari  # type: ignore
    from tyd.birlestir import python_gerekir  # type: ignore


def _backend_dizini():
    try:
        from .platform_katmani._ortak import backend_dizini
    except ImportError:
        from platform_katmani._ortak import backend_dizini  # type: ignore
    return backend_dizini()


def sablon_dizini():
    """TYD oynatıcının kaynağı (lib/ ve sistem klasörleri): derleme şablonu."""
    adaylar = [
        os.path.join(_backend_dizini(), "tyd_oynatici_kaynak"),
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tyd_oynatici"),
    ]
    for a in adaylar:
        if os.path.isfile(os.path.join(a, "lib", "cizici.dart")):
            return a
    return None


def sdk_bul(ad):
    """flutter / dart komutunun yolu ya da None (ortam değişkeni FLUTTER_ROOT da bakılır)."""
    yol = shutil.which(ad)
    if yol:
        return yol
    kok = os.environ.get("FLUTTER_ROOT")
    if kok:
        for aday in (os.path.join(kok, "bin", ad + ".bat"), os.path.join(kok, "bin", ad)):
            if os.path.isfile(aday):
                return aday
    return None


def _resimler(agac, kaynak_dizin):
    """Ekrandaki `resim "dosya.png"` düz yollarının listesi (EXE'nin yanına kopyalanır)."""
    sonuc = []

    def gez(d):
        for c in getattr(d, "cocuklar", []):
            if hasattr(c, "tur") and c.tur == "Oge" and c.ad == "resim" and c.deger is not None \
                    and c.deger.tur == "Yazi":
                yol = c.deger.deger
                if not yol.startswith(("http://", "https://")) and not os.path.isabs(yol):
                    tam = os.path.join(kaynak_dizin, yol)
                    if os.path.isfile(tam):
                        sonuc.append((yol, tam))
            if hasattr(c, "cocuklar"):
                gez(c)

    gez(agac)
    return sonuc


def _pencere_degerleri(agac):
    """Düz yazılmış pencere başlığı ve boyutu (yerel pencere koduna gömülür)."""
    pencere = next((d for d in agac.deyimler if d.tur == "Pencere"), None)
    baslik, genislik, yukseklik = None, None, None
    if pencere is not None:
        if pencere.baslik is not None and pencere.baslik.tur == "Yazi":
            baslik = pencere.baslik.deger
        for a in pencere.ayarlar:
            if a.deger is not None and a.deger.tur == "Sayi":
                if a.ad == "genişlik":
                    genislik = int(a.deger.deger)
                elif a.ad == "yükseklik":
                    yukseklik = int(a.deger.deger)
    return baslik, genislik, yukseklik


def _c_yazisi(metin, genis=False):
    """C/C++ yazı sabiti (Windows için L"..." ve \\u kaçışlarıyla)."""
    if genis:
        return 'L"' + "".join(c if (c.isascii() and c not in '"\\') else f"\\u{ord(c):04x}"
                              for c in metin) + '"'
    return '"' + metin.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _degistir(yol, eski, yeni):
    with open(yol, encoding="utf-8") as f:
        s = f.read()
    if eski in s:
        with open(yol, "w", encoding="utf-8", newline="") as f:
            f.write(s.replace(eski, yeni))


def pubspec_paket_ekle(yol, paketler):
    """Köprülerin bağlandığı Dart paketlerini pubspec.yaml'ın dependencies'ine ekler (sürüm:
    any; pub en uygununu seçer). Dosyada dependencies yoksa eklenir."""
    if not paketler:
        return
    with open(yol, encoding="utf-8") as f:
        satirlar = f.read().splitlines()
    var = {s.strip().split(":")[0] for s in satirlar if s.startswith("  ") and not s.startswith("   ")}
    yeni = [f"  {p}: any" for p in paketler if p not in var]
    if not yeni:
        return
    if "dependencies:" in satirlar:
        i = satirlar.index("dependencies:") + 1
        satirlar[i:i] = yeni
    else:
        satirlar += ["", "dependencies:"] + yeni
    with open(yol, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(satirlar) + "\n")


def _proje_hazirla(proje, sablon, hedef, main_dart, ad, agac, simge, paketler=()):
    """Şablondan Flutter projesini kurar ya da günceller (derleme önbelleği korunur)."""
    os.makedirs(os.path.join(proje, "lib"), exist_ok=True)
    # simge.png: pubspec.yaml'da varlık olarak geçer (Linux pencere simgesi); yoksa derleme düşer.
    for dosya in ("pubspec.yaml", "pubspec.lock", "analysis_options.yaml", "simge.png"):
        if os.path.isfile(os.path.join(sablon, dosya)):
            shutil.copy2(os.path.join(sablon, dosya), os.path.join(proje, dosya))
    for dosya in ("cizici.dart", "cizici_ogeler.dart", "yorumlayici.dart", "hazir_kitapliklar.dart",
                  "c_kopru.dart", "ayri_program.dart", "bekci.dart", "program_tarafi.dart", "sunucu.dart"):
        shutil.copy2(os.path.join(sablon, "lib", dosya), os.path.join(proje, "lib", dosya))
    pubspec_paket_ekle(os.path.join(proje, "pubspec.yaml"), paketler)
    hedef_dizin = os.path.join(proje, hedef)
    if os.path.isdir(hedef_dizin):
        shutil.rmtree(hedef_dizin)
    shutil.copytree(os.path.join(sablon, hedef), hedef_dizin,
                    ignore=shutil.ignore_patterns("ephemeral"))
    with open(os.path.join(proje, "lib", "main.dart"), "w", encoding="utf-8", newline="\n") as f:
        f.write(main_dart)
    baslik, genislik, yukseklik = _pencere_degerleri(agac)
    baslik = baslik or ad
    if hedef == "windows":
        main_cpp = os.path.join(hedef_dizin, "runner", "main.cpp")
        _degistir(main_cpp, r'std::wstring title = L"TYD program\u0131";',
                  f"std::wstring title = {_c_yazisi(baslik, genis=True)};")
        _degistir(main_cpp, "unsigned int width = 480, height = 640;",
                  f"unsigned int width = {genislik or 480}, height = {yukseklik or 640};")
        rc = os.path.join(hedef_dizin, "runner", "Runner.rc")
        guvenli = ad.replace('"', "")
        _degistir(rc, 'VALUE "FileDescription", "tyd_oynatici"', f'VALUE "FileDescription", "{guvenli}"')
        _degistir(rc, 'VALUE "ProductName", "tyd_oynatici"', f'VALUE "ProductName", "{guvenli}"')
        _degistir(rc, '"tyd_oynatici.exe"', f'"{guvenli}.exe"')
        if simge:
            shutil.copy2(simge, os.path.join(hedef_dizin, "runner", "resources", "app_icon.ico"))
    elif hedef == "linux":
        cc = os.path.join(hedef_dizin, "runner", "my_application.cc")
        _degistir(cc, r'const gchar* title = "TYD program\xc4\xb1";', f"const gchar* title = {_c_yazisi(baslik)};")
        _degistir(cc, "gint width = 480, height = 640;",
                  f"gint width = {genislik or 480}, height = {yukseklik or 640};")
    elif hedef == "macos":
        swift = os.path.join(hedef_dizin, "Runner", "MainFlutterWindow.swift")
        _degistir(swift, 'var title = "TYD programı"', f"var title = {_c_yazisi(baslik)}")


def _program_klasoru_koy(kaynak, hedef):
    if os.path.isdir(hedef):
        shutil.rmtree(hedef)
    elif os.path.exists(hedef):
        os.remove(hedef)
    shutil.copytree(kaynak, hedef, symlinks=True)


def tyd_exe_yap(dosya, ayar, yaz=print, kod=None):
    """EXE'ye Dönüştür (TYD). Döndürür: oluşan programın yolu ya da None."""
    def baslik(metin):
        yaz(f"[EXE] {metin}")

    dosya = os.path.abspath(os.path.expanduser(dosya))
    if kod is None:
        try:
            with open(dosya, encoding="utf-8-sig") as f:
                kod = f.read()
        except OSError:
            yaz(f"[HATA] Dosya bulunamadı: {dosya}")
            return None
    if not kod.strip():
        yaz("[HATA] Kod boş: dönüştürülecek bir şey yok.")
        return None
    kaynak_dizin = os.path.dirname(dosya)
    agac, bilgi, teshisler = _cozumle_denetle(kod, kaynak_dizin)
    hatalar = [t for t in teshisler if t.onem == "hata"]
    if hatalar:
        yaz("[HATA] Kodda hata var; önce düzeltilmeli:")
        for h in hatalar:
            yaz(f"  {h.metin()}")
        return None
    if not bilgi.oyun and python_gerekir(agac, bilgi, "exe"):
        # Python gerektiren program (yapay zekâ, hazır kitaplık, Python kapısı, yalnızca
        # Python karşılığı olan köprü; kullan "x.tyd" kitaplıkları birleştirilir):
        # TürKod'un EXE dönüştürücüsüyle (PyInstaller) paketlenir; pencereliyse yanına
        # TYD oynatıcı konur.
        return _python_programi(dosya, kod, agac, bilgi, ayar, yaz)

    hedef, cikti_goreli, uzanti = platform_katmani.tyd_derleme_bilgisi()
    ad = _gecersiz_karakterleri_at(ayar.get("ad") or
                                   os.path.splitext(os.path.basename(dosya))[0]) or "program"
    if ad.lower().endswith((".exe", ".app")):
        ad = ad[:-4] or "program"
    if hedef == "windows" and ad.split(".")[0].upper() in _AYRILMIS_ADLAR:
        ad += "_program"
    kayit_yeri = os.path.abspath(os.path.join(
        kaynak_dizin, os.path.expanduser(ayar.get("kayit_yeri") or "")))
    os.makedirs(kayit_yeri, exist_ok=True)
    pencereli = bool(bilgi.pencereler)
    bas = time.monotonic()

    if bilgi.oyun:
        return _oyun_exe(agac, bilgi, ad, uzanti, kayit_yeri, dosya, yaz, baslik, bas, ayar)

    if not pencereli:
        return _konsol_programi(agac, bilgi, ad, uzanti, kayit_yeri, ayar, yaz, baslik, bas)

    simge = ayar.get("simge") or ""
    if simge:
        simge = os.path.abspath(os.path.join(kaynak_dizin, simge))
        if not os.path.isfile(simge) or (hedef == "windows" and not simge.lower().endswith(".ico")):
            yaz(f"[HATA] Simge bir .ico dosyası olmalı: {ayar['simge']}")
            return None
    elif hedef == "windows":
        simge = _sablon_dosyasi("editor-logo.ico") or ""

    klasor = os.path.join(kayit_yeri, ad + (".app" if hedef == "macos" else ""))
    program = (os.path.join(klasor, "Contents", "MacOS", "tyd_oynatici") if hedef == "macos"
               else os.path.join(klasor, ad + uzanti))
    if not _yazilabilir_mi(program):
        yaz(f"[HATA] {os.path.basename(program)} şu an açık; kapatıp yeniden dene.")
        return None

    flutter = sdk_bul("flutter")
    sablon = sablon_dizini()
    if flutter and sablon:
        baslik(f"{os.path.basename(dosya)} -> {os.path.basename(klasor)} (Dart'a çevrilip derleniyor)")
        try:
            main_dart = darta(agac, bilgi)
            paketler = exe_bagimliliklari(agac, bilgi)
        except ValueError as e:
            yaz(f"[HATA] {e}")
            return None
        kimlik = hashlib.sha1(dosya.lower().encode("utf-8")).hexdigest()[:10]
        proje = os.path.join(platform_katmani.veri_klasoru(), "tyd_derleme", kimlik)
        _proje_hazirla(proje, sablon, hedef, main_dart, ad, agac, simge, paketler)
        if paketler:
            yaz(f"  Dart paketleri: {', '.join(paketler)} (internetten indirilir)")
        baslik("Flutter ile derleniyor; ilk derleme birkaç dakika sürebilir...")
        kod_, son = _calistir_akit([flutter, "build", hedef, "--release"], yaz=lambda _: None,
                                   cwd=proje)
        cikti = os.path.join(proje, *cikti_goreli.split("/"))
        if kod_ != 0 or not os.path.exists(cikti):
            yaz("[HATA] Derleme başarısız oldu. Son satırlar:")
            for s in son[-15:]:
                yaz(f"  {s}")
            return None
        _program_klasoru_koy(cikti, klasor)
        # Başka bilgisayarda açılsın: kurulumdaki çalışma dosyaları (VC++ DLL'leri) yanına.
        oynatici = platform_katmani.tyd_oynatici_yolu()
        for ek in platform_katmani.tyd_ek_dosyalar():
            kaynak = os.path.join(os.path.dirname(oynatici), ek) if oynatici else ""
            if kaynak and os.path.isfile(kaynak) and not os.path.exists(os.path.join(klasor, ek)):
                shutil.copy2(kaynak, os.path.join(klasor, ek))
        if hedef != "macos":
            eski = os.path.join(klasor, "tyd_oynatici" + uzanti)
            if os.path.exists(eski):
                os.replace(eski, program)
    else:
        oynatici = platform_katmani.tyd_oynatici_yolu()
        if not oynatici:
            yaz("[HATA] Flutter SDK bulunamadı ve TYD oynatıcı da yok. "
                "Flutter'ı kurup (flutter.dev) yeniden deneyin.")
            return None
        baslik(f"{os.path.basename(dosya)} -> {os.path.basename(klasor)} (TYD oynatıcıyla paketleniyor)")
        yaz("  Flutter SDK bulunamadı; program derlenmeden TYD oynatıcıyla birlikte paketleniyor. "
            "Yerel olarak derlemek için Flutter'ı kurun (flutter.dev).")
        if hedef == "macos":
            app = oynatici
            while app and not app.endswith(".app"):
                app = os.path.dirname(app)
            _program_klasoru_koy(app, klasor)
            program_dizini = os.path.join(klasor, "Contents", "MacOS")
        else:
            _program_klasoru_koy(os.path.dirname(oynatici), klasor)
            os.replace(os.path.join(klasor, os.path.basename(oynatici)), program)
            program_dizini = klasor
        try:
            ir = ara_temsil(agac, bilgi, "")
        except ValueError as e:
            yaz(f"[HATA] {e} (Flutter kurulursa program derlenir ve Dart paketleri bağlanır.)")
            return None
        with open(os.path.join(program_dizini, "program.tydj"), "w", encoding="utf-8") as f:
            json.dump(ir, f, ensure_ascii=False)

    resim_dizini = os.path.dirname(program)
    if flutter and sablon:
        _c_kitapliklarini_koy(agac, bilgi, resim_dizini, yaz)
    for goreli, tam in _resimler(agac, kaynak_dizin):
        hedef_yol = os.path.join(resim_dizini, goreli)
        os.makedirs(os.path.dirname(hedef_yol), exist_ok=True)
        shutil.copy2(tam, hedef_yol)
    baslik(f"Hazır! ({time.monotonic() - bas:.0f} sn, {_boyut_mb(klasor):.1f} MB)")
    yaz(f"  {program}")
    yaz(f"  Başka bilgisayara '{os.path.basename(klasor)}' "
        f"{'paketini' if hedef == 'macos' else 'klasörünün tamamını'} kopyala.")
    return program


_DISA_AKTARMA = """[preset.0]

name="HEDEF"
platform="HEDEF"
runnable=true
export_filter="all_resources"
include_filter="simge.dat,simge.ico,exe_simgesi.*"
exclude_filter=""
export_path=""

[preset.0.options]
SECENEKLER"""


def _oyun_simgesi(agac, kaynak_dizin, ayar, yaz):
    """Oyun EXE'sinin simgesi: EXE penceresinde seçilen, yoksa oyun.ekran(simge: ...),
    yoksa TürKod program simgesi. (.ico ya da .png; PNG'yi Godot .ico'ya çevirir.)"""
    secilen = ayar.get("simge") or ""
    if not secilen:
        def gez(d):
            if getattr(d, "tur", None) == "Cagri" and d.hedef.tur == "Uye" \
                    and d.hedef.ad == "ekran":
                for ab, a in (d.adli or []):
                    if ab.metin == "simge" and a.tur == "Yazi":
                        return a.deger
            for c in getattr(d, "cocuklar", []):
                if hasattr(c, "cocuklar"):
                    bulunan = gez(c)
                    if bulunan:
                        return bulunan
            return None
        secilen = gez(agac) or ""
    if secilen:
        yol = os.path.abspath(os.path.join(kaynak_dizin, secilen))
        if os.path.isfile(yol) and yol.lower().endswith((".ico", ".png")):
            return yol
        yaz(f"[UYARI] Simge bulunamadı ya da .ico / .png değil: {secilen}; TürKod simgesi kullanıldı.")
    try:
        from .diller.tyd_dili import program_simgesi
    except ImportError:
        from diller.tyd_dili import program_simgesi  # type: ignore
    return program_simgesi("program-logo.ico")


def _python_programi(dosya, kod, agac, bilgi, ayar, yaz):
    try:
        from .diller.tyd_dili import python_paketi_hazirla
        from .exe_donusturucu import exe_yap
    except ImportError:
        from diller.tyd_dili import python_paketi_hazirla  # type: ignore
        from exe_donusturucu import exe_yap  # type: ignore
    kaynak_dizin = os.path.dirname(os.path.abspath(dosya))
    gecici = tempfile.mkdtemp(prefix="tyd_pyexe_")
    try:
        python, hata = python_paketi_hazirla(kod, kaynak_dizin, gecici)
        if python is None:
            yaz(f"[HATA] {hata}")
            return None
        # Yalnızca kullanılan kitaplıklar pakete girer: PyInstaller kitaplığın içindeki
        # içe aktarmaları da izler (yapay zekâ kitaplığı scikit-learn/scipy'yi getirir,
        # kullanılmasa da EXE yüzlerce MB olur).
        kullanilan = {d.alan_adi for _a, d in bilgi.alanlar if d.python is None}
        if "yapay_zekâ" not in kullanilan:
            os.remove(os.path.join(gecici, "_tyd_yapay_zeka.py"))
        if not kullanilan & {"dosya", "tarih", "internet", "veritabanı", "matematik"}:
            os.remove(os.path.join(gecici, "_tyd_standart.py"))
        gizli, topla = [], []
        for _ad, d in bilgi.alanlar:
            if d.python is not None:
                gizli.append(d.python)                 # Python kapısı: kullanılan kütüphane
            elif d.alan_adi == "yapay_zekâ":
                topla.append("sklearn")                # yapay zekâ çalışırken yüklenir
                gizli += ["numpy", "_tyd_yapay_zeka"]
            else:
                gizli.append("_tyd_standart")
        # Köprü (.tydk): bağlandığı Python kütüphanesi çalışırken içe aktarılır.
        gizli += [k.hedefler["python"] for k in bilgi.kopruler if "python" in k.hedefler]
        # Java / .NET köprüsü: JPype / pythonnet pakete girer (PyInstaller kancaları .jar ve
        # .dll'lerini de alır); köprünün klasöründeki .jar / .dll dosyaları EXE'nin yanına konur.
        yabanci_dosyalar = []
        for k in bilgi.kopruler:
            if "python" in k.hedefler or not ({"java", "dotnet"} & set(k.hedefler)):
                continue
            if "java" in k.hedefler:
                gizli += ["jpype", "jpype.imports", "jpype.types"]
                topla.append("jpype")
            if "dotnet" in k.hedefler:
                gizli += ["clr", "pythonnet", "clr_loader"]
                topla += ["pythonnet", "clr_loader"]
            yabanci_dosyalar += _kopru_kitaplik_dosyalari(k)
        # npm köprüsü: program Node.js'le çalışır; paket ve bağımlılıkları EXE'nin yanına
        # (node_modules). C köprüsü: kitaplık dosyası EXE'nin yanına.
        npm_klasorleri = []
        for k in bilgi.kopruler:
            if "python" in k.hedefler:
                continue
            if "javascript" in k.hedefler and not ({"java", "dotnet", "c"} & set(k.hedefler)):
                npm_klasorleri += _npm_klasorleri(k)
            elif "c" in k.hedefler and not ({"java", "dotnet"} & set(k.hedefler)):
                yol = _c_kitaplik_yolu(k)
                if yol:
                    yabanci_dosyalar.append(yol)
        npm_klasorleri = list(dict.fromkeys(npm_klasorleri))
        gizli = list(dict.fromkeys(gizli))
        topla = list(dict.fromkeys(topla))
        ayar2 = dict(ayar)
        sonra = None
        if bilgi.pencereler:
            paket = platform_katmani.tyd_oynatici_paketi()
            if not paket:
                yaz("[HATA] Pencereyi çizen TYD oynatıcı bulunamadı. TürKod'u yeniden kurmayı deneyin.")
                return None
            ayar2["klasorlu"] = True     # program + oynatıcı tek klasör
            ayar2["pencere"] = "yok"     # yalnızca programın kendi penceresi görünür
            resimler = _resimler(agac, kaynak_dizin)

            def sonra(klasor):
                kaynak, goreli = paket
                hedef = os.path.join(klasor, goreli)
                if os.path.isdir(hedef):
                    shutil.rmtree(hedef)
                if os.path.isdir(kaynak):
                    shutil.copytree(kaynak, hedef, symlinks=True)
                for g, tam in resimler:
                    h = os.path.join(klasor, g)
                    os.makedirs(os.path.dirname(h), exist_ok=True)
                    shutil.copy2(tam, h)
        # Çalıştırıcı şablonu ursina'ya değinir: PyInstaller onu ve panda3d, numpy, scipy,
        # PIL'i de pakete alır (EXE ~140 MB büyür). Program kullanmıyorsa dışarıda kalır;
        # Python kapısı varsa hangi kütüphanenin gerektiği bilinmediğinden hiçbiri çıkarılmaz.
        if yabanci_dosyalar:
            onceki = sonra

            def sonra(klasor, onceki=onceki):
                for tam in yabanci_dosyalar:
                    shutil.copy2(tam, os.path.join(klasor, os.path.basename(tam)))
                yaz(f"  Kitaplıklar programın yanına kondu: "
                    f"{', '.join(os.path.basename(t) for t in yabanci_dosyalar)}")
                if onceki:
                    onceki(klasor)
        if any("java" in k.hedefler and "python" not in k.hedefler for k in bilgi.kopruler):
            jarlar = [t for t in yabanci_dosyalar if t.lower().endswith(".jar")]
            onceki_java = sonra

            def sonra(klasor, onceki=onceki_java):
                _java_ortami_koy(klasor, jarlar, yaz)
                if onceki:
                    onceki(klasor)
        if npm_klasorleri:
            onceki_npm = sonra

            def sonra(klasor, onceki=onceki_npm):
                for kaynak, goreli in npm_klasorleri:
                    h = os.path.join(klasor, goreli)
                    if os.path.isdir(h):
                        shutil.rmtree(h)
                    shutil.copytree(kaynak, h, symlinks=False,
                                    ignore=shutil.ignore_patterns(".cache", "*.md", "test", "tests"))
                yaz(f"  npm paketleri programın yanına kondu (node_modules, {len(npm_klasorleri)} paket). "
                    "Program çalışırken bilgisayarda Node.js kurulu olmalı.")
                if onceki:
                    onceki(klasor)
        haric = []
        if not any(d.python is not None for _a, d in bilgi.alanlar) and not bilgi.kopruler:
            haric = ["ursina", "panda3d", "panda3d_gltf", "simplepbr", "PIL", "matplotlib"]
            if "yapay_zekâ" not in kullanilan:
                haric += ["numpy", "scipy", "pandas", "sklearn"]
        return exe_yap(dosya, ayar2, yaz, kod=kod,
                       tyd={"python_kodu": python, "kaynak": gecici, "gizli": gizli,
                            "topla": topla, "haric": haric, "sonra": sonra})
    finally:
        shutil.rmtree(gecici, ignore_errors=True)


_OYUN_UZANTILARI = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".svg", ".wav", ".ogg", ".mp3")


def _oyun_dosyalari(agac, kaynak_dizin, bilgi=None):
    """Oyunda yazılan ve programın klasöründe gerçekten bulunan dosya adları (resim, ses,
    müzik, animasyon kareleri, karo resimleri ...): EXE'nin yanına kopyalanır, web sayfasında
    pakete girer. Parça parça yazılan adlar ("yürü{i}.png", "yürü" + i + ".png") kalıp sayılır:
    onlara uyan resim ve sesler de alınır. bilgi verilirse kullan "x.tyd" kitaplıklarındakiler de."""
    if bilgi is not None:
        try:
            from .tyd.birlestir import birlestir
        except ImportError:
            from tyd.birlestir import birlestir  # type: ignore
        agac = birlestir(agac, bilgi, "oyun")[0]
    sonuc = {}
    kaliplar = []

    def kalip(d):
        """Yazının düzenli ifadesi ve içinde sabit yazı olarak geçenler."""
        if d.tur == "Yazi" and isinstance(d.deger, str):
            return re.escape(d.deger), d.deger
        if d.tur == "Bicimli":
            return ("".join(re.escape(p) if isinstance(p, str) else r"[^/\\]*" for p in d.parcalar),
                    "".join(p for p in d.parcalar if isinstance(p, str)))
        if d.tur == "Ikili" and d.op == "+":
            (a, x), (b, y) = kalip(d.sol), kalip(d.sag)
            return a + b, x + y
        return r"[^/\\]*", ""

    def gez(d):
        if getattr(d, "tur", None) == "Yazi" and isinstance(d.deger, str):
            yol = d.deger
            tam = os.path.join(kaynak_dizin, yol)
            if "." in yol and yol not in sonuc and not os.path.isabs(yol) \
                    and os.path.isfile(tam):
                sonuc[yol] = tam
        elif getattr(d, "tur", None) in ("Bicimli", "Ikili"):
            desen, sabit = kalip(d)
            if sabit.lower().endswith(_OYUN_UZANTILARI):
                kaliplar.append(desen)
        for c in getattr(d, "cocuklar", []):
            if hasattr(c, "cocuklar"):
                gez(c)

    for d in agac.deyimler:
        gez(d)
    for desen in kaliplar:
        klasor = re.match(r"(?:(?:\\.|[^\\\[\]*])*/)?", desen)[0].replace("\\", "")
        try:
            adlar = sorted(os.listdir(os.path.join(kaynak_dizin, klasor)))
        except OSError:
            continue
        for ad in adlar:
            tam = os.path.join(kaynak_dizin, klasor, ad)
            if ad.lower().endswith(_OYUN_UZANTILARI) and re.fullmatch(desen, klasor + ad) and os.path.isfile(tam):
                sonuc.setdefault(klasor + ad, tam)
    return list(sonuc.items())


def _oyun_exe(agac, bilgi, ad, uzanti, kayit_yeri, dosya, yaz, baslik, bas, ayar=None):
    """TYD oyunu → Godot oyun paketi (.pck) + oyun çalıştırıcısı. Çalıştırıcı Godot'un
    dışa aktarma şablonudur; şablon kurulu değilse Godot'un kendisi kullanılır (büyük,
    başlıkta "(DEBUG)")."""
    try:
        from . import godot_yoneticisi as gy
        from .diller.tyd_dili import oyun_projesi_yaz
    except ImportError:
        import godot_yoneticisi as gy  # type: ignore
        from diller.tyd_dili import oyun_projesi_yaz  # type: ignore
    kaynak_dizin = os.path.dirname(dosya)
    godot = platform_katmani.godot_bul()
    if not godot:
        yaz("[HATA] Oyunu EXE yapmak için Godot gerekli. Önce terminale şunu yazın: turkod godot kur")
        return None
    sablon_ic, hedef_adi = platform_katmani.godot_disa_aktarma()
    mac = sablon_ic.endswith(".zip")
    klasor = os.path.join(kayit_yeri, ad)
    program = (os.path.join(klasor, ad + ".app", "Contents", "MacOS", "Godot") if mac
               else os.path.join(klasor, ad + uzanti))
    if not _yazilabilir_mi(program):
        yaz(f"[HATA] {os.path.basename(program)} şu an açık; kapatıp yeniden dene.")
        return None
    baslik(f"{ad} oyunu hazırlanıyor (Godot)")
    gecici = tempfile.mkdtemp(prefix="tyd_oyun_exe_")
    try:
        proje = os.path.join(gecici, "oyun")
        try:
            oyun_projesi_yaz(agac, bilgi, proje, "", dosya)
        except ValueError as e:
            yaz(f"[HATA] {e}")
            return None
        sablon = gy.sablon_yolu()
        # Windows + şablon: Godot EXE'yi kendisi kurar; simgeyi ve açıklamayı EXE'ye yazar.
        tam_disa = bool(sablon) and hedef_adi == "Windows Desktop"
        secenekler = ""
        if tam_disa:
            simge = _oyun_simgesi(agac, kaynak_dizin, ayar or {}, yaz)
            secenekler = (f'custom_template/release="{sablon.replace(os.sep, "/")}"\n'
                          'binary_format/embed_pck=false\n'
                          'application/modify_resources=true\n'
                          f'application/product_name="{ad}"\n'
                          f'application/file_description="{ad}"\n')
            if simge:
                uz = os.path.splitext(simge)[1].lower()
                shutil.copy2(simge, os.path.join(proje, "exe_simgesi" + uz))
                secenekler += f'application/icon="res://exe_simgesi{uz}"\n'
        elif (ayar or {}).get("simge"):
            yaz("[UYARI] EXE'nin simgesi yalnızca oyun şablonuyla değişir (Windows): "
                "turkod godot şablon")
        with open(os.path.join(proje, "export_presets.cfg"), "w", encoding="utf-8", newline="\n") as f:
            f.write(_DISA_AKTARMA.replace("HEDEF", hedef_adi).replace("SECENEKLER", secenekler))
        if tam_disa:
            if os.path.isdir(klasor):
                shutil.rmtree(klasor)
            os.makedirs(klasor)
            kod_, son = _calistir_akit([godot, "--headless", "--path", proje, "--export-release",
                                        hedef_adi, program], yaz=lambda _: None, cwd=proje)
            if kod_ != 0 or not os.path.isfile(program) \
                    or not os.path.isfile(os.path.join(klasor, ad + ".pck")):
                yaz("[HATA] Oyun hazırlanamadı. Son satırlar:")
                for s in son[-12:]:
                    yaz(f"  {s}")
                return None
            for goreli, tam in _oyun_dosyalari(agac, kaynak_dizin, bilgi):
                hedef_yol = os.path.join(klasor, goreli)
                os.makedirs(os.path.dirname(hedef_yol), exist_ok=True)
                shutil.copy2(tam, hedef_yol)
            baslik(f"Hazır! ({time.monotonic() - bas:.0f} sn, {_boyut_mb(klasor):.1f} MB)")
            yaz(f"  {program}")
            yaz(f"  Başka bilgisayara '{ad}' klasörünün tamamını kopyala.")
            return program
        pck = os.path.join(gecici, "oyun.pck")
        kod_, son = _calistir_akit([godot, "--headless", "--path", proje, "--export-pack",
                                    hedef_adi, pck], yaz=lambda _: None, cwd=proje)
        if kod_ != 0 or not os.path.isfile(pck):
            yaz("[HATA] Oyun paketi hazırlanamadı. Son satırlar:")
            for s in son[-12:]:
                yaz(f"  {s}")
            return None
        # Çalıştırıcı: şablon (temiz, küçük) ya da Godot'un kendisi.
        if os.path.isdir(klasor):
            shutil.rmtree(klasor)
        os.makedirs(klasor)
        if mac:
            import zipfile
            app = os.path.join(klasor, ad + ".app")
            if sablon:
                with zipfile.ZipFile(sablon) as z:
                    z.extractall(gecici)
                kaynak_app = next(os.path.join(gecici, a) for a in os.listdir(gecici)
                                  if a.endswith(".app"))
            else:
                kaynak_app = gy.oyun_calistiricisi()
                while kaynak_app and not kaynak_app.endswith(".app"):
                    kaynak_app = os.path.dirname(kaynak_app)
            shutil.copytree(kaynak_app, app, symlinks=True)
            os.makedirs(os.path.join(app, "Contents", "Resources"), exist_ok=True)
            shutil.copy2(pck, os.path.join(app, "Contents", "Resources", "Godot.pck"))
            os.chmod(program, os.stat(program).st_mode | 0o111)
        else:
            shutil.copy2(sablon or gy.oyun_calistiricisi(), program)
            shutil.copy2(pck, os.path.join(klasor, ad + ".pck"))
            if os.name != "nt":
                os.chmod(program, os.stat(program).st_mode | 0o111)
        for goreli, tam in _oyun_dosyalari(agac, kaynak_dizin, bilgi):
            hedef_yol = os.path.join(klasor, goreli)
            os.makedirs(os.path.dirname(hedef_yol), exist_ok=True)
            shutil.copy2(tam, hedef_yol)
    finally:
        shutil.rmtree(gecici, ignore_errors=True)
    baslik(f"Hazır! ({time.monotonic() - bas:.0f} sn, {_boyut_mb(klasor):.1f} MB)")
    yaz(f"  {program}")
    yaz(f"  Başka bilgisayara '{ad}' klasörünün tamamını kopyala.")
    if not sablon:
        yaz("[UYARI] Oyun şablonu kurulu olmadığı için Godot'un kendisi kullanıldı: oyun büyük "
            "oldu ve başlığında \"(DEBUG)\" yazar. Temiz ve küçük bir oyun için bir kez şunu "
            "yazın: turkod godot şablon (yaklaşık 1.25 GB indirilir).")
    return program


def _konsol_programi(agac, bilgi, ad, uzanti, kayit_yeri, ayar, yaz, baslik, bas):
    dart = sdk_bul("dart")
    sablon = sablon_dizini()
    if not dart or not sablon:
        yaz("[HATA] Penceresiz TYD programını derlemek için Flutter SDK gerekli "
            "(flutter.dev). Kurduktan sonra yeniden deneyin.")
        return None
    program = os.path.join(kayit_yeri, ad + uzanti)
    if not _yazilabilir_mi(program):
        yaz(f"[HATA] {os.path.basename(program)} şu an açık; kapatıp yeniden dene.")
        return None
    baslik(f"{ad}{uzanti} (Dart'a çevrilip derleniyor)")
    try:
        main_dart = darta(agac, bilgi, sonda_bekle=bool(ayar.get("sonda_bekle", True)))
        paketler = exe_bagimliliklari(agac, bilgi)
    except ValueError as e:
        yaz(f"[HATA] {e}")
        return None
    gecici = tempfile.mkdtemp(prefix="tyd_derleme_")
    try:
        with open(os.path.join(gecici, "main.dart"), "w", encoding="utf-8", newline="\n") as f:
            f.write(main_dart)
        for dosya in ("yorumlayici.dart", "hazir_kitapliklar.dart", "c_kopru.dart"):
            shutil.copy2(os.path.join(sablon, "lib", dosya), os.path.join(gecici, dosya))
        if paketler:
            # Köprü Dart paketine bağlıysa: küçük bir Dart projesi, paketler pub ile indirilir.
            pubspec = os.path.join(gecici, "pubspec.yaml")
            with open(pubspec, "w", encoding="utf-8", newline="\n") as f:
                f.write("name: tyd_program\nenvironment:\n  sdk: ^3.0.0\n")
            pubspec_paket_ekle(pubspec, paketler)
            yaz(f"  Dart paketleri indiriliyor: {', '.join(paketler)}")
            kod_, son = _calistir_akit([dart, "pub", "get"], yaz=lambda _: None, cwd=gecici)
            if kod_ != 0:
                yaz("[HATA] Dart paketleri indirilemedi (internet bağlantısı ya da paket adı?). "
                    "Son satırlar:")
                for s in son[-10:]:
                    yaz(f"  {s}")
                return None
        kod_, son = _calistir_akit([dart, "compile", "exe", "main.dart", "-o", program],
                                   yaz=lambda _: None, cwd=gecici)
        if kod_ != 0 or not os.path.isfile(program):
            yaz("[HATA] Derleme başarısız oldu. Son satırlar:")
            for s in son[-15:]:
                yaz(f"  {s}")
            return None
    finally:
        shutil.rmtree(gecici, ignore_errors=True)
    _c_kitapliklarini_koy(agac, bilgi, os.path.dirname(program), yaz)
    baslik(f"Hazır! ({time.monotonic() - bas:.0f} sn, {_boyut_mb(program):.1f} MB)")
    yaz(f"  {program}")
    return program


def _kopru_kitaplik_dosyalari(k):
    """Java / .NET köprüsünün klasöründeki .jar / .dll dosyaları (EXE'nin yanına kopyalanır)."""
    if not k.dosya:
        return []
    dizin = os.path.dirname(os.path.abspath(k.dosya))
    uzantilar = ((".jar",) if "java" in k.hedefler else ()) + ((".dll",) if "dotnet" in k.hedefler else ())
    try:
        return [os.path.join(dizin, f) for f in sorted(os.listdir(dizin)) if f.lower().endswith(uzantilar)]
    except OSError:
        return []


def _java_ortami_koy(klasor, jarlar, yaz):
    """Java köprüsü olan programın yanına küçük bir Java ortamı (java klasörü) koyar: JDK'nın
    jlink aracıyla yalnızca gereken Java modülleri alınır (~35 MB). Böylece programın açılacağı
    bilgisayarda Java kurulu olması gerekmez. JDK yoksa uyarır, program yine yapılır."""
    import subprocess
    jdk = platform_katmani.jdk_bul()
    if not jdk:
        yaz("  [UYARI] Bilgisayarda jlink'i olan bir JDK bulunamadı; Java ortamı programın yanına "
            "konamadı. Programın açılacağı bilgisayarda Java 9 ya da yenisi kurulu olmalı.")
        return
    araclar = os.path.join(jdk, "bin")
    uzanti = ".exe" if platform_katmani.windows_mu() else ""
    # java.sql ve jdk.zipfs: JPype'ın kendi Java parçası bunları ister
    moduller = {"java.base", "java.sql", "jdk.zipfs"}
    if jarlar:
        try:
            r = subprocess.run([os.path.join(araclar, "jdeps" + uzanti), "--print-module-deps",
                                "--ignore-missing-deps", "--multi-release", "base", *jarlar],
                               capture_output=True, text=True, timeout=300,
                               **platform_katmani.gizli_surec_ayarlari())
            if r.returncode == 0 and r.stdout.strip():
                moduller |= {m.strip() for m in r.stdout.strip().splitlines()[-1].split(",") if m.strip()}
        except (OSError, subprocess.SubprocessError):
            pass
    hedef = os.path.join(klasor, "java")
    if os.path.isdir(hedef):
        shutil.rmtree(hedef)
    r, hata = None, ""
    for sikistirma in ("zip-6", "2"):          # yeni JDK'lar zip-6, eskiler 2 ister
        shutil.rmtree(hedef, ignore_errors=True)
        try:
            r = subprocess.run([os.path.join(araclar, "jlink" + uzanti), "--add-modules",
                                ",".join(sorted(moduller)), "--strip-debug", "--no-man-pages",
                                "--no-header-files", "--compress=" + sikistirma, "--output", hedef],
                               capture_output=True, text=True, timeout=600,
                               **platform_katmani.gizli_surec_ayarlari())
        except (OSError, subprocess.SubprocessError) as e:
            r, hata = None, str(e)
            break
        hata = (r.stderr or r.stdout).strip()
        if r.returncode == 0:
            break
    if r is None or r.returncode != 0:
        shutil.rmtree(hedef, ignore_errors=True)
        yaz(f"  [UYARI] Java ortamı hazırlanamadı ({hata[:200]}). Programın açılacağı bilgisayarda "
            "Java 9 ya da yenisi kurulu olmalı.")
        return
    yaz(f"  Küçük bir Java ortamı programın yanına kondu (java klasörü: {', '.join(sorted(moduller))}).")


def _c_kitaplik_yolu(k):
    """C köprüsünün kitaplık dosyası (köprünün klasöründe ya da sistemde); yoksa None."""
    try:
        from .tyd.kopru import c_kitaplik_bul
    except ImportError:
        from tyd.kopru import c_kitaplik_bul  # type: ignore
    dizin = os.path.dirname(os.path.abspath(k.dosya)) if k.dosya else ""
    yol = c_kitaplik_bul(k.hedefler["c"], [dizin])
    # Sistem kitaplığı (C çalışma kitaplığı gibi) kopyalanmaz: her bilgisayarda vardır.
    if yol and dizin and os.path.dirname(os.path.abspath(yol)) == dizin:
        return yol
    return None


def _npm_klasorleri(k):
    """npm köprüsünün paketi ve bütün bağımlılıkları: [(kaynak klasör, "node_modules/ad")].
    Paketler köprünün klasöründen yukarı doğru node_modules klasörlerinde aranır."""
    import json
    if not k.dosya:
        return []
    baslangic = os.path.dirname(os.path.abspath(k.dosya))
    sonuc, gorulen = [], set()

    def bul(ad, nereden):
        d = nereden
        while True:
            aday = os.path.join(d, "node_modules", *ad.split("/"))
            if os.path.isfile(os.path.join(aday, "package.json")):
                return aday
            ust = os.path.dirname(d)
            if ust == d:
                return None
            d = ust

    yigin = [(k.hedefler["javascript"], baslangic)]
    while yigin:
        ad, nereden = yigin.pop()
        if ad in gorulen:
            continue
        yer = bul(ad, nereden)
        if yer is None:
            continue
        gorulen.add(ad)
        sonuc.append((yer, os.path.join("node_modules", *ad.split("/"))))
        try:
            with open(os.path.join(yer, "package.json"), encoding="utf-8") as f:
                bilgi = json.load(f)
        except (OSError, ValueError):
            continue
        for b in list(bilgi.get("dependencies") or {}) + list(bilgi.get("optionalDependencies") or {}):
            yigin.append((b, yer))
    return sonuc


def _c_kitapliklarini_koy(agac, bilgi, hedef_dizin, yaz):
    """C köprülerinin kitaplık dosyaları (.dll / .so / .dylib) EXE'nin yanına kopyalanır;
    köprünün klasöründe bulunmayan kitaplık (ör. sistemin C kitaplığı) sistemde aranır."""
    try:
        from .tyd.kopru import c_kitaplik_bul
    except ImportError:
        from tyd.kopru import c_kitaplik_bul  # type: ignore
    try:
        kopruler = c_kopruleri(agac, bilgi)
    except ValueError:
        return
    for k in kopruler:
        dizin = os.path.dirname(os.path.abspath(k.dosya)) if k.dosya else ""
        yol = c_kitaplik_bul(k.hedefler["c"], [dizin])
        if yol is None:
            yaz(f"  C kitaplığı \"{k.hedefler['c']}\" köprünün klasöründe yok; programın çalıştığı "
                "bilgisayarda sistemde aranacak.")
            continue
        hedef = os.path.join(hedef_dizin, os.path.basename(yol))
        if os.path.abspath(yol) != os.path.abspath(hedef):
            shutil.copy2(yol, hedef)
        yaz(f"  C kitaplığı programın yanına kondu: {os.path.basename(yol)}")
