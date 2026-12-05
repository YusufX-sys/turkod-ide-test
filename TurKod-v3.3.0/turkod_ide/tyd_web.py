"""TYD programını web sayfasına dönüştürür (turkod web <dosya.tyd>).

Program ara temsile çevrilir ve TYD oynatıcının web girişine (lib/web_giris.dart)
gömülür; Flutter web olarak derlenir. Çıktı, bir web sitesine (ör. GitHub Pages)
olduğu gibi yüklenebilen bir klasördür. Yorumlayıcı tarayıcıda çalışır: Python
gerektiren programlar (yapay zekâ, hazır kitaplık, kullan, Python kapısı) ve oyunlar
web'e dönüştürülemez. Flutter SDK gerekir (EXE'de olduğu gibi).
"""
import json
import os
import re
import shutil
import time

try:
    from . import platform_katmani
    from .diller.tyd_dili import _cozumle_denetle
    from .exe_donusturucu import _boyut_mb, _calistir_akit, _gecersiz_karakterleri_at
    from .tyd.ara_temsil import ara_temsil, web_kopruleri
    from .tyd.birlestir import birlestir, python_gerekir
    from .tyd_exe import _pencere_degerleri, _resimler, sablon_dizini, sdk_bul
except ImportError:  # paketsiz çalıştırma
    import platform_katmani  # type: ignore
    from diller.tyd_dili import _cozumle_denetle  # type: ignore
    from exe_donusturucu import _boyut_mb, _calistir_akit, _gecersiz_karakterleri_at  # type: ignore
    from tyd.ara_temsil import ara_temsil, web_kopruleri  # type: ignore
    from tyd.birlestir import birlestir, python_gerekir  # type: ignore
    from tyd_exe import _pencere_degerleri, _resimler, sablon_dizini, sdk_bul  # type: ignore

_SABLON_DOSYALARI = ("pubspec.yaml", "pubspec.lock", "analysis_options.yaml", "simge.png")


def paket_adresi(hedef):
    """Köprünün javascript karşılığının tarayıcıdaki adresi: tam adres olduğu gibi, npm paket
    adı esm.sh'den (paketi tarayıcıda çalışan ES modülüne çeviren ücretsiz hizmet)."""
    if hedef.startswith(("https://", "http://", "./", "../")):
        return hedef
    if hedef.startswith("node:"):
        raise ValueError(f"\"{hedef}\" Node.js'in kendi kitaplığı; tarayıcıda yok. Köprüye "
                         f"tarayıcıda çalışan bir paket ya da TYD yedeği (tyd \"yedek.tyd\") yazın.")
    return "https://esm.sh/" + hedef


def paket_yukleme_betigi(kopruler):
    """index.html: köprülerin paketleri yüklenir (window.__tydPaketler), sonra Flutter başlar.
    Paket yüklenemezse sayfa yine açılır; köprü kullanılınca Türkçe hata verilir."""
    if not kopruler:
        return ""
    hedefler = sorted({k.hedefler["javascript"] for k in kopruler.values()})
    yukle = ", ".join(f"yukle({json.dumps(h)}, {json.dumps(paket_adresi(h))})" for h in hedefler)
    return "\n".join([
        '<script type="module">',
        "    window.__tydPaketler = {};",
        "    const yukle = async (ad, adres) => {",
        "      try { window.__tydPaketler[ad] = await import(adres); }",
        '      catch (e) { console.error("TYD: paket yüklenemedi", ad, e); }',
        "    };",
        f"    await Promise.all([{yukle}]);",
        '    const s = document.createElement("script");',
        '    s.src = "flutter_bootstrap.js";',
        "    document.body.appendChild(s);",
        "  </script>"])


def _dart_yazisi(metin):
    """Dart dize sabiti: JSON kaçışları Dart'ta da geçerli; $ ayrıca kaçırılır."""
    return json.dumps(metin, ensure_ascii=False).replace("$", "\\$")


def _html(metin):
    return (metin.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def web_yap(dosya, ayar=None, yaz=print):
    """Döndürür: oluşan klasörün yolu ya da None."""
    ayar = ayar or {}

    def baslik(m):
        yaz(f"[WEB] {m}")

    dosya = os.path.abspath(os.path.expanduser(dosya))
    if not dosya.lower().endswith(".tyd") or not os.path.isfile(dosya):
        yaz(f"[HATA] TYD dosyası bulunamadı: {dosya}")
        return None
    with open(dosya, encoding="utf-8-sig") as f:
        kod = f.read()
    kaynak_dizin = os.path.dirname(dosya)
    agac, bilgi, teshisler = _cozumle_denetle(kod, kaynak_dizin)
    hatalar = [t for t in teshisler if t.onem == "hata"]
    if hatalar:
        yaz("[HATA] Kodda hata var; önce düzeltilmeli:")
        for h in hatalar:
            yaz(f"  {h.metin()}")
        return None
    if bilgi.oyun:
        yaz("[HATA] Oyunlar şimdilik web sayfasına dönüştürülemiyor; EXE'ye dönüştürebilirsin.")
        return None
    if python_gerekir(agac, bilgi, "web"):
        yaz("[HATA] Python gerektiren programlar (yapay zekâ, hazır kitaplık, Python kapısı, "
            "yalnızca Python'la çalışan köprü) tarayıcıda çalışmaz; EXE'ye dönüştürebilirsin.")
        return None
    flutter = sdk_bul("flutter")
    sablon = sablon_dizini()
    if not flutter or not sablon or not os.path.isdir(os.path.join(sablon, "web")):
        yaz("[HATA] Web sayfası yapmak için Flutter SDK gerekli (flutter.dev). Kurduktan sonra "
            "yeniden deneyin.")
        return None

    ad = _gecersiz_karakterleri_at(ayar.get("ad") or os.path.splitext(os.path.basename(dosya))[0]) \
        or "program"
    kayit_yeri = os.path.abspath(os.path.join(kaynak_dizin, os.path.expanduser(ayar.get("kayit_yeri") or "")))
    klasor = os.path.join(kayit_yeri, f"{ad}_web")
    pencere_basligi = _pencere_degerleri(agac)[0] or ad
    bas = time.monotonic()
    baslik(f"{os.path.basename(dosya)} -> {os.path.basename(klasor)} (web sayfası)")

    # Derleme klasörü kalıcı: ikinci derleme çok daha hızlı olur.
    proje = os.path.join(platform_katmani.veri_klasoru(), "tyd_derleme", "web")
    os.makedirs(os.path.join(proje, "lib"), exist_ok=True)
    for d in _SABLON_DOSYALARI:
        if os.path.isfile(os.path.join(sablon, d)):
            shutil.copy2(os.path.join(sablon, d), os.path.join(proje, d))
    for d in os.listdir(os.path.join(sablon, "lib")):
        if d.endswith(".dart"):
            shutil.copy2(os.path.join(sablon, "lib", d), os.path.join(proje, "lib", d))
    if os.path.isdir(os.path.join(proje, "web")):
        shutil.rmtree(os.path.join(proje, "web"))
    shutil.copytree(os.path.join(sablon, "web"), os.path.join(proje, "web"))

    try:
        ir = ara_temsil(agac, bilgi, "", hedef="web")
        paket_betigi = paket_yukleme_betigi(web_kopruleri(*birlestir(agac, bilgi, "web")))
    except ValueError as e:
        yaz(f"[HATA] {e}")
        return None
    with open(os.path.join(proje, "lib", "web_programi.dart"), "w", encoding="utf-8", newline="\n") as f:
        f.write("// TürKod tarafından TYD programından üretildi; elle değiştirmeyin.\n"
                f"const String webBasligi = {_dart_yazisi(pencere_basligi)};\n"
                f"const String webProgrami = {_dart_yazisi(json.dumps(ir, ensure_ascii=False))};\n")
    index = os.path.join(proje, "web", "index.html")
    with open(index, encoding="utf-8") as f:
        s = f.read()
    s = s.replace("<title>TYD programı</title>", f"<title>{_html(pencere_basligi)}</title>")
    if paket_betigi:
        s = s.replace('<script src="flutter_bootstrap.js" async></script>', paket_betigi)
    with open(index, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)

    baslik("Derleniyor; ilk seferde birkaç dakika sürebilir...")
    kod_, son = _calistir_akit([flutter, "build", "web", "-t", "lib/web_giris.dart", "--release",
                                "--no-web-resources-cdn"], yaz=lambda _: None, cwd=proje)
    cikti = os.path.join(proje, "build", "web")
    if kod_ != 0 or not os.path.isfile(os.path.join(cikti, "index.html")):
        yaz("[HATA] Web sayfası derlenemedi. Son satırlar:")
        for satir in son[-15:]:
            yaz(f"  {satir}")
        return None
    # Göreli adres: sayfa bir sitenin alt klasöründe (ör. kullanici.github.io/oyunum/) de açılır.
    with open(os.path.join(cikti, "index.html"), encoding="utf-8") as f:
        s = f.read()
    s = re.sub(r'<base href="[^"]*">', '<base href="./">', s, count=1)
    with open(os.path.join(cikti, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(s)
    if os.path.isdir(klasor):
        shutil.rmtree(klasor)
    os.makedirs(kayit_yeri, exist_ok=True)
    shutil.copytree(cikti, klasor)
    for goreli, tam in _resimler(agac, kaynak_dizin):
        hedef = os.path.join(klasor, goreli)
        os.makedirs(os.path.dirname(hedef), exist_ok=True)
        shutil.copy2(tam, hedef)
    baslik(f"Hazır! ({time.monotonic() - bas:.0f} sn, {_boyut_mb(klasor):.1f} MB)")
    yaz(f"  {klasor}")
    yaz("  Klasörün tamamını bir web sitesine yükle (ör. GitHub Pages); sayfa index.html'dir.")
    yaz(f'  Bilgisayarında denemek için: turkod web "{dosya}" --ac')
    return klasor


def _sun_ve_ac(klasor, yaz):
    """Klasörü yerel bir web sunucusuyla açar (tarayıcı dosyayı doğrudan açamaz)."""
    import functools
    import http.server
    import socket
    import webbrowser
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    isleyici = functools.partial(http.server.SimpleHTTPRequestHandler, directory=klasor)
    isleyici.log_message = lambda *a: None
    sunucu = http.server.ThreadingHTTPServer(("127.0.0.1", port), isleyici)
    adres = f"http://127.0.0.1:{port}/"
    yaz(f"[WEB] Sayfa açılıyor: {adres}  (kapatmak için Ctrl+C)")
    webbrowser.open(adres)
    try:
        sunucu.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        sunucu.server_close()


def web_komutu(argv, yaz=print):
    """turkod web <dosya.tyd> [--ad AD] [--kayit-yeri KLASÖR] [--ac]"""
    argv = list(argv)
    if not argv or argv[0] in ("-h", "--help", "--yardim", "--yardım"):
        yaz("Kullanım: turkod web <dosya.tyd> [--ad AD] [--kayit-yeri KLASÖR] [--ac]")
        yaz("  TYD programını web sayfasına dönüştürür. --ac: yapınca tarayıcıda açar.")
        return 0
    ayar, ac, dosya, i = {}, False, None, 0
    while i < len(argv):
        a = argv[i]
        if a in ("--ad", "--kayit-yeri") and i + 1 < len(argv):
            ayar["ad" if a == "--ad" else "kayit_yeri"] = argv[i + 1]
            i += 2
            continue
        if a in ("--ac", "--aç"):
            ac = True
        elif dosya is None:
            dosya = a
        i += 1
    if dosya is None:
        yaz("[HATA] Dönüştürülecek .tyd dosyası verilmedi.")
        return 1
    klasor = web_yap(dosya, ayar, yaz)
    if klasor is None:
        return 1
    if ac:
        _sun_ve_ac(klasor, yaz)
    return 0
