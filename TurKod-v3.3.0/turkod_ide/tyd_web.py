"""TYD programını web sayfasına dönüştürür (turkod web <dosya.tyd>).

Program ara temsile çevrilir ve TYD oynatıcının web girişine (lib/web_giris.dart)
gömülür; Flutter web olarak derlenir. Çıktı, bir web sitesine (ör. GitHub Pages)
olduğu gibi yüklenebilen bir klasördür. Yorumlayıcı tarayıcıda çalışır: Python
gerektiren programlar (yapay zekâ, hazır kitaplık, kullan, Python kapısı) web'e
dönüştürülemez. Flutter SDK gerekir (EXE'de olduğu gibi). Oyunlar Godot'un web çıktısıyla
sayfa olur (tyd_oyun_web.py); onlara Flutter gerekmez.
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
    from .tyd.kopru import c_wasm_bul
    from .tyd.birlestir import birlestir, python_gerekir
    from .tyd_exe import _pencere_degerleri, _resimler, sablon_dizini, sdk_bul
except ImportError:  # paketsiz çalıştırma
    import platform_katmani  # type: ignore
    from diller.tyd_dili import _cozumle_denetle  # type: ignore
    from exe_donusturucu import _boyut_mb, _calistir_akit, _gecersiz_karakterleri_at  # type: ignore
    from tyd.ara_temsil import ara_temsil, web_kopruleri  # type: ignore
    from tyd.kopru import c_wasm_bul  # type: ignore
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


_WASM_JS = '\n// C köprüsünün WebAssembly hâli: .wasm yüklenir, işlevler TYD\'nin anlayacağı biçimde sarılır\n// (yazılar wasm belleğine malloc ile yazılır; i64 girdiler BigInt\'e çevrilir).\nconst TAM = ["int32", "uint32", "long", "ulong", "int64", "uint64"];\nwindow.__tydWasm = async (adres, imza, degerler) => {\n  const bayt = await (await fetch(adres)).arrayBuffer();\n  const mod = await WebAssembly.compile(bayt);\n  const al = {};\n  for (const i of WebAssembly.Module.imports(mod)) {\n    al[i.module] = al[i.module] || {};\n    if (i.kind === "function") al[i.module][i.name] = i.name === "proc_exit"\n      ? (c) => { throw new Error("WebAssembly kitaplığı kapandı (" + c + ")"); } : () => 0;\n    else if (i.kind === "memory") al[i.module][i.name] = new WebAssembly.Memory({ initial: 256, maximum: 65536 });\n    else if (i.kind === "table") al[i.module][i.name] = new WebAssembly.Table({ initial: 0, element: "anyfunc" });\n    else if (i.kind === "global") al[i.module][i.name] = new WebAssembly.Global({ value: "i32", mutable: true }, 0);\n  }\n  const ex = (await WebAssembly.instantiate(mod, al)).exports;\n  if (typeof ex._initialize === "function") ex._initialize();\n  const bellek = () => (ex.memory || Object.values(al).flatMap(Object.values).find((v) => v instanceof WebAssembly.Memory)).buffer;\n  const ayir = ex.malloc || ex._malloc || ex.alloc;\n  const birak = ex.free || ex._free || ex.dealloc;\n  const kod = new TextEncoder(), coz = new TextDecoder();\n  const bul = (ad) => ex[ad] || ex["_" + ad];\n  const yer = (n, ayrilan) => {\n    if (!ayir) throw new Error("Bu WebAssembly kitaplığı yazı ya da dizi alamıyor: malloc (ya da alloc) dışa açılmamış.");\n    const p = Number(ayir(n)); ayrilan.push([p, n]); return p;\n  };\n  const DIZI = { "int32[]": Int32Array, "int64[]": BigInt64Array, "double[]": Float64Array, "float[]": Float32Array, "uint8[]": Uint8Array };\n  const cevir = (v, t, ayrilan, komut) => {\n    if (TAM.includes(t)) {\n      if (typeof v === "bigint") {\n        if (!t.includes("64") || v >= 2n ** 64n || v < -(2n ** 63n)) throw new Error(\'"\' + komut + \'" komutuna verilen sayı C için çok büyük: \' + v + ".");\n        return v;\n      }\n      if (!Number.isInteger(v)) throw new Error(\'"\' + komut + \'" komutuna tam sayı verilmeli; burada \' + v + " var.");\n      return v;\n    }\n    if (t === "double" || t === "float") return Number(v);\n    if (t === "bool") return v ? 1 : 0;\n    if (t === "pointer") return v || 0;\n    if (t === "char*") {\n      if (v === null || v === undefined) return 0;\n      const b = kod.encode(String(v)); const p = yer(b.length + 1, ayrilan);\n      const m = new Uint8Array(bellek()); m.set(b, p); m[p + b.length] = 0; return p;\n    }\n    if (DIZI[t]) {\n      const T = DIZI[t]; const p = yer(Math.max(v.length, 1) * T.BYTES_PER_ELEMENT, ayrilan);\n      new T(bellek(), p, v.length).set(t === "int64[]" ? v.map((x) => BigInt(x)) : v); return p;\n    }\n    return v;\n  };\n  const tam = (b) => Number.isSafeInteger(Number(b)) ? Number(b) : b;      // büyük sayı yuvarlanmaz\n  const geri = (r, t) => {\n    if (typeof r === "bigint") r = tam(t === "uint64" ? BigInt.asUintN(64, r) : r);\n    if (t === "void") return null;\n    if (t === "bool") return r !== 0;\n    if (t === "pointer") return r || null;\n    if (t === "float") return parseFloat(r.toFixed(7));\n    if (t === "char*") {\n      if (!r) return null;\n      const m = new Uint8Array(bellek()); let n = r; while (m[n]) n++; return coz.decode(m.subarray(r, n));\n    }\n    return r;\n  };\n  const nesne = {};\n  for (const [ad, ts] of Object.entries(imza)) {\n    nesne[ad] = (...a) => {\n      if (ts === null) throw new Error(\'"\' + ad + \'" web sayfasında çalışmıyor (yapı ya da geri çağrı); programı Çalıştır ya da EXE ile deneyin.\');\n      const f = bul(ad);\n      if (typeof f !== "function") throw new Error(\'"\' + ad + \'" WebAssembly kitaplığında yok.\');\n      const [girdiler, donus] = ts; const ayrilan = [];\n      try {\n        const c = a.map((v, i) => cevir(v, girdiler[i], ayrilan, ad));\n        let r;\n        try { r = f(...c); }\n        catch (e) {\n          if (!(e instanceof TypeError) || !/BigInt/.test(e.message)) throw e;\n          r = f(...c.map((v, i) => TAM.includes(girdiler[i]) ? BigInt(v) : v));\n        }\n        return geri(r, donus);\n      } finally {\n        if (birak) for (const [p, n] of ayrilan) { birak.length >= 2 ? birak(p, n) : birak(p); }\n      }\n    };\n  }\n  for (const [ad, t] of Object.entries(degerler)) {\n    Object.defineProperty(nesne, ad, { get() {\n      const g = bul(ad); if (!(g instanceof WebAssembly.Global)) return null;\n      const d = new DataView(bellek()), a = Number(g.value);\n      return { int32: () => d.getInt32(a, true), uint32: () => d.getUint32(a, true), long: () => d.getInt32(a, true),\n               ulong: () => d.getUint32(a, true), int64: () => tam(d.getBigInt64(a, true)),\n               uint64: () => tam(d.getBigUint64(a, true)), double: () => d.getFloat64(a, true),\n               float: () => parseFloat(d.getFloat32(a, true).toFixed(7)), bool: () => d.getUint8(a) !== 0,\n               pointer: () => d.getUint32(a, true) || null }[t]();\n    } });\n  }\n  return nesne;\n};'


def wasm_dosyalari(kopruler):
    """C köprülerinin web'de yüklenen .wasm dosyaları: [(sayfadaki adı, tam yolu)]."""
    sonuc = []
    for k in kopruler.values():
        if "javascript" not in k.hedefler and c_wasm_bul(k):
            yol = c_wasm_bul(k)
            sonuc.append((os.path.basename(yol), yol))
    return sonuc


def _wasm_imzasi(k):
    """C köprüsü → (işlevler {yabancı: [girdi C türleri, dönüş] | None}, değerler {yabancı: tür})."""
    o = k.ozet()
    islevler, degerler = {}, {}
    for u in k.uyeler.values():
        girdiler, donus = o["c"][u.ad]
        if u.cesit == "değer":
            if not donus.startswith("struct"):
                degerler[u.yabanci] = donus
            continue
        destekli = not any(t.startswith(("struct", "cb:", "yeni:")) for t in girdiler + [donus])
        islevler[u.yabanci if not donus.startswith("yeni:") else u.ad] = [girdiler, donus] if destekli else None
    return islevler, degerler


def paket_yukleme_betigi(kopruler):
    """index.html: köprülerin paketleri yüklenir (window.__tydPaketler), sonra Flutter başlar.
    C köprülerinin .wasm hâli de "c:<kitaplık>" adıyla yüklenir. Paket yüklenemezse sayfa yine
    açılır; köprü kullanılınca Türkçe hata verilir."""
    if not kopruler:
        return ""
    js = {k.hedefler["javascript"] for k in kopruler.values() if "javascript" in k.hedefler}
    yukle = ", ".join(f"yukle({json.dumps(h)}, {json.dumps(paket_adresi(h))})" for h in sorted(js))
    wasm = []
    for k in kopruler.values():
        if "javascript" in k.hedefler:
            continue
        islevler, degerler = _wasm_imzasi(k)
        wasm.append(f"wasmYukle({json.dumps('c:' + k.hedefler['c'])}, "
                    f"{json.dumps(os.path.basename(c_wasm_bul(k)))}, {json.dumps(islevler, ensure_ascii=False)}, "
                    f"{json.dumps(degerler)})")
    return "\n".join([
        '<script type="module">',
        "    window.__tydPaketler = {};",
        *(["    " + s for s in _WASM_JS.strip().splitlines()] if wasm else []),
        "    const yukle = async (ad, adres) => {",
        "      try { window.__tydPaketler[ad] = await import(adres); }",
        '      catch (e) { console.error("TYD: paket yüklenemedi", ad, e); }',
        "    };",
        "    const wasmYukle = async (ad, adres, imza, degerler) => {",
        "      try { window.__tydPaketler[ad] = await window.__tydWasm(adres, imza, degerler); }",
        '      catch (e) { console.error("TYD: WebAssembly kitaplığı yüklenemedi", adres, e); }',
        "    };",
        f"    await Promise.all([{', '.join(([yukle] if yukle else []) + wasm)}]);",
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


def tarayici_kisayollari(agac):
    """Programda yazılı olup tarayıcının kendine ayırdığı kısayollar: ["Ctrl+N"]"""
    from .tyd.arayuz_sozluk import TARAYICI_KISAYOLLARI, kisayol_coz
    from .tyd.uretici import dugumler
    yazilar = [a.deger.deger for d in dugumler(agac) if d.tur == "Oge" for a in d.ayarlar
               if a.ad == "kısayol" and a.deger is not None and a.deger.tur == "Yazi"]
    return [k for k in dict.fromkeys(yazilar) if kisayol_coz(k) in TARAYICI_KISAYOLLARI]


def _ad_ve_yer(dosya, ayar):
    ad = _gecersiz_karakterleri_at(ayar.get("ad") or os.path.splitext(os.path.basename(dosya))[0]) or "program"
    return ad, os.path.abspath(os.path.join(os.path.dirname(dosya), os.path.expanduser(ayar.get("kayit_yeri") or "")))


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
        try:
            from .tyd_oyun_web import oyunu_web_yap
        except ImportError:
            from tyd_oyun_web import oyunu_web_yap  # type: ignore
        ad, kayit_yeri = _ad_ve_yer(dosya, ayar)
        return oyunu_web_yap(agac, bilgi, dosya, os.path.join(kayit_yeri, f"{ad}_web"), yaz)
    if python_gerekir(agac, bilgi, "web"):
        yaz("[HATA] Python gerektiren programlar (yapay zekâ, hazır kitaplık, Python kapısı, "
            "yalnızca Python'la çalışan köprü) tarayıcıda çalışmaz; EXE'ye dönüştürebilirsin.")
        return None
    girdiler = getattr(bilgi, "girdiler", None)
    if girdiler and not bilgi.pencereler:
        # Pencereli programda girdi() denetçide söylenir (TYD0540); penceresiz programın web
        # sayfasında klavyeden satır okunamaz: sayfa çalışırken hata vermesin, burada söylenir.
        b = girdiler[0].ilk()
        yaz(f"[HATA] {b.satir if b else 0}. satırda: Web sayfasında girdi() çalışmaz; sayfa "
            "klavyeden satır okuyamaz. Soru sormak için programa bir pencere ekle (giriş öğesi ve "
            "bir düğmeyle) ya da programı EXE'ye dönüştür.")
        return None
    alinan = tarayici_kisayollari(agac)
    if alinan:
        yaz(f"[BİLGİ] Tarayıcı {', '.join(alinan)} kısayolunu kendisi kullanır; web sayfasında çalışmaz, "
            "menüden ve düğmeden yapılabilir. Web için başka bir kısayol seç, ör. \"Ctrl+K\".")
    flutter = sdk_bul("flutter")
    sablon = sablon_dizini()
    if not flutter or not sablon or not os.path.isdir(os.path.join(sablon, "web")):
        yaz("[HATA] Web sayfası yapmak için Flutter SDK gerekli (flutter.dev). Kurduktan sonra "
            "yeniden deneyin.")
        return None

    ad, kayit_yeri = _ad_ve_yer(dosya, ayar)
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
    for ad, tam in wasm_dosyalari(web_kopruleri(*birlestir(agac, bilgi, "web"))):
        shutil.copy2(tam, os.path.join(klasor, ad))         # C köprüsünün WebAssembly hâli
        yaz(f"  WebAssembly kitaplığı sayfaya kondu: {ad}")
    baslik(f"Hazır! ({time.monotonic() - bas:.0f} sn, {_boyut_mb(klasor):.1f} MB)")
    yaz(f"  {klasor}")
    yaz("  Klasörün tamamını bir web sitesine yükle (ör. GitHub Pages); sayfa index.html'dir.")
    yaz(f'  Bilgisayarında denemek için: turkod web "{dosya}" --ac')
    return klasor


def _sunucu_kur(klasor):
    """Klasörü bu bilgisayara sunan web sunucusu (tarayıcı dosyayı doğrudan açamaz). Kapı klasörün
    yoluna göre hep aynıdır: tarayıcı oyunun kayıtlarını (rekor ...) adrese göre saklar."""
    import functools
    import http.server
    import zlib

    class Isleyici(http.server.SimpleHTTPRequestHandler):
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                          ".wasm": "application/wasm", ".js": "text/javascript"}

        def log_message(self, *a):
            pass

        def end_headers(self):
            self.send_header("Cache-Control", "no-cache")      # yeniden yapılan sayfa eski kalmasın
            super().end_headers()

    class Sunucu(http.server.ThreadingHTTPServer):
        allow_reuse_address = os.name != "nt"                  # Windows'ta dolu kapıyı paylaşırdı

    isleyici = functools.partial(Isleyici, directory=klasor)
    kapi = 20000 + zlib.crc32(os.path.normcase(os.path.abspath(klasor)).encode("utf-8")) % 20000
    try:
        return Sunucu(("127.0.0.1", kapi), isleyici)
    except OSError:
        return Sunucu(("127.0.0.1", 0), isleyici)


def _sun_ve_ac(klasor, yaz):
    """Klasörü yerel bir web sunucusuyla açar."""
    import webbrowser
    sunucu = _sunucu_kur(klasor)
    adres = f"http://127.0.0.1:{sunucu.server_address[1]}/"
    yaz(f"[WEB] Sayfa açılıyor: {adres}  (kapatmak için Ctrl+C)")
    webbrowser.open(adres)
    try:
        sunucu.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        sunucu.server_close()


def web_komutu(argv, yaz=print):
    """turkod web <dosya.tyd | yapılmış sayfanın klasörü> [--ad AD] [--kayit-yeri KLASÖR] [--ac]"""
    argv = list(argv)
    if not argv or argv[0] in ("-h", "--help", "--yardim", "--yardım"):
        yaz("Kullanım: turkod web <dosya.tyd> [--ad AD] [--kayit-yeri KLASÖR] [--ac]")
        yaz("  TYD programını ya da oyununu web sayfasına dönüştürür. --ac: yapınca tarayıcıda açar.")
        yaz("  Daha önce yapılmış sayfayı açmak için: turkod web <sayfanın klasörü> --ac")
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
    hazir = os.path.abspath(os.path.expanduser(dosya))
    if os.path.isdir(hazir):                       # daha önce yapılmış sayfa: yeniden yapılmaz
        if not os.path.isfile(os.path.join(hazir, "index.html")):
            yaz(f"[HATA] Bu klasörde bir web sayfası (index.html) yok: {hazir}")
            return 1
        _sun_ve_ac(hazir, yaz)
        return 0
    klasor = web_yap(dosya, ayar, yaz)
    if klasor is None:
        return 1
    if ac:
        _sun_ve_ac(klasor, yaz)
    return 0
