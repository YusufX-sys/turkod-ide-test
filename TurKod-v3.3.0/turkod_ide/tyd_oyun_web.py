"""TYD oyununu web sayfası yapar (turkod web oyun.tyd).

Oyunun Godot projesi EXE'deki gibi kurulur, Godot'un web çıktısı alınır. Tek iş parçacıklı şablon
kullanılır (godot_yoneticisi.WEB_SABLONU): sayfanın konacağı sitenin özel başlık göndermesi gerekmez.

* Resim ve sesler oyun paketinin içine girer (veri/<adın özeti>.dat; tyd.gd dosya_yolu oradan okur):
  tarayıcıda "oyunun yanındaki dosya" yoktur.
* Oyunun ekranı tarayıcı penceresine orantılı sığar (telefonda da); oyunun kendi ölçüsü değişmez.
* Sayfa "Oyna"ya basılınca başlar: tarayıcılar sesi ancak kullanıcı sayfaya bastıktan sonra çalar.
* Oyunun kayıtları (kullan dosya) tarayıcının kendi deposunda durur.
"""
import hashlib
import html
import os
import shutil
import tempfile
import time

try:
    from . import platform_katmani
    from .diller import tyd_dili
    from .exe_donusturucu import _boyut_mb, _calistir_akit
    from .tyd_exe import _oyun_dosyalari
except ImportError:  # paketsiz çalıştırma
    import platform_katmani  # type: ignore
    from diller import tyd_dili  # type: ignore
    from exe_donusturucu import _boyut_mb, _calistir_akit  # type: ignore
    from tyd_exe import _oyun_dosyalari  # type: ignore

_ON_AYAR = """[preset.0]

name="Web"
platform="Web"
runnable=true
export_filter="all_resources"
include_filter="simge.dat,veri/*.dat"
exclude_filter=""
export_path=""

[preset.0.options]
custom_template/release="SABLON"
variant/extensions_support=false
variant/thread_support=false
vram_texture_compression/for_desktop=true
vram_texture_compression/for_mobile=false
html/export_icon=true
html/custom_html_shell="res://sayfa.html"
html/canvas_resize_policy=2
html/focus_canvas_on_start=true
html/experimental_virtual_keyboard=false
progressive_web_app/enabled=false
"""

# Godot'un kendi sayfasının Türkçe, "Oyna" düğmeli karşılığı. $GODOT_... yerlerini Godot doldurur.
SAYFA = """<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, user-scalable=no, initial-scale=1.0">
<title>SAYFA_BASLIGI</title>
<style>
html, body, #canvas { margin: 0; padding: 0; border: 0; }
body { color: #fff; background: #000; overflow: hidden; touch-action: none; font-family: system-ui, sans-serif; }
#canvas { display: block; }
#canvas:focus { outline: none; }
#perde { position: fixed; inset: 0; display: flex; flex-direction: column; gap: 22px; align-items: center;
  justify-content: center; background: #0b1530; text-align: center; padding: 24px; box-sizing: border-box; }
#perde[hidden], #perde [hidden] { display: none; }
#perde h1 { margin: 0; font-size: clamp(24px, 6vw, 44px); }
#yazi { margin: 0; max-width: 34em; line-height: 1.5; font-size: 17px; white-space: pre-line; }
#cubuk { width: min(320px, 70vw); height: 12px; }
#oyna { font: inherit; font-size: 24px; font-weight: 600; padding: 14px 44px; border: 0; border-radius: 999px;
  background: #ffb300; color: #1a1a1a; cursor: pointer; }
#oyna:focus-visible { outline: 3px solid #fff; outline-offset: 3px; }
</style>
$GODOT_HEAD_INCLUDE
</head>
<body>
<canvas id="canvas"></canvas>
<div id="perde">
  <h1>SAYFA_BASLIGI</h1>
  <p id="yazi" role="status">Oyun yükleniyor…</p>
  <progress id="cubuk"></progress>
  <button id="oyna" hidden>Oyna</button>
</div>
<noscript>Bu oyun için tarayıcında JavaScript açık olmalı.</noscript>
<script src="$GODOT_URL"></script>
<script>
(function () {
  const AYAR = $GODOT_CONFIG;
  const al = (ad) => document.getElementById(ad);
  const perde = al("perde"), yazi = al("yazi"), cubuk = al("cubuk"), oyna = al("oyna");
  let hata = "", kapandi = false;
  function soyle(metin, dugme) {
    perde.hidden = false;
    yazi.textContent = metin;
    yazi.hidden = !metin;
    cubuk.hidden = true;
    oyna.hidden = !dugme;
    oyna.textContent = dugme || "";
    if (dugme) oyna.focus();
  }
  if (location.protocol === "file:") {
    soyle("Oyun böyle açılamaz: tarayıcılar, dosyaya çift tıklanarak açılan sayfada oyun çalıştırmaz.\\n\\n" +
      "Bilgisayarında denemek için TürKod'un terminaline şunu yaz:\\nturkod web \\"" +
      decodeURIComponent(location.pathname).replace(/\\/[^\\/]*$/, "").replace(/^\\/([A-Za-z]:)/, "$1") +
      "\\" --ac\\n\\nArkadaşların oynasın istiyorsan bu klasörün tamamını bir web sitesine yükle (ör. GitHub Pages).");
    return;
  }
  if (typeof Engine === "undefined") {
    soyle("Oyunun dosyaları eksik. Klasörün tamamını yüklediğine bak.");
    return;
  }
  const eksik = Engine.getMissingFeatures({ threads: false }).join(" ");
  if (eksik) {
    soyle(/WebGL2/.test(eksik)
      ? "Bu tarayıcı oyunu çizemiyor (WebGL 2 kapalı ya da yok). Tarayıcını güncelle ya da başka bir tarayıcıyla dene."
      : /Secure/.test(eksik)
        ? "Oyun yalnızca güvenli bir adreste açılır: sayfanın adresi https:// ile başlamalı."
        : "Bu tarayıcı oyunu açmak için çok eski. Güncelleyip yeniden dene.");
    return;
  }
  const paket = AYAR.mainPack || AYAR.executable + ".pck";
  const motor = new Engine(Object.assign(AYAR, {
    onProgress: (inen, toplam) => { if (toplam > 0) { cubuk.max = toplam; cubuk.value = inen; } },
    onPrintError: (...a) => {
      const s = a.join(" ");
      console.error(s);
      if (/^Hata \\(/.test(s) && !hata) {
        hata = s;                                  // hatadan sonra oyun kapanır; motor bunu bildiremezse
        setTimeout(() => bitti(1), 1500);          // (oyun daha açılırken durduysa) yine de söylenir
      }
    },
    onExit: (kod) => bitti(kod),
  }));
  window.tydBitti = bitti;                         // tyd.gd _kapat
  function bitti(kod) {
    if (kapandi) return;
    kapandi = true;
    oyna.onclick = () => location.reload();
    soyle(hata || (kod ? "Oyun beklenmedik biçimde durdu." : "Oyun bitti."), "Yeniden oyna");
  }
  const acilamadi = (e) => { console.error(e); soyle("Oyun yüklenemedi. İnternet bağlantına bakıp sayfayı yenile."); };
  Promise.all([motor.init(AYAR.executable), motor.preloadFile(paket, paket)]).then(() => {
    // Tarayıcı, sesi ancak sayfaya bir kez basılınca çalar: oyun bu basışla başlar.
    oyna.onclick = () => {
      perde.hidden = true;
      motor.start({ args: ["--main-pack", paket] }).then(() => al("canvas").focus(), acilamadi);
    };
    soyle("", "Oyna");
  }, acilamadi);
}());
</script>
</body>
</html>
"""


def web_projesi_yaz(agac, bilgi, proje, dosya, sablon):
    """Web çıktısı alınacak Godot projesi. Döndürür: pakete giren resim ve seslerin sayısı."""
    tyd_dili.oyun_projesi_yaz(agac, bilgi, proje, "", dosya)
    yol = os.path.join(proje, "project.godot")
    with open(yol, encoding="utf-8") as f:
        s = f.read()
    # Oyunun ölçüsü aynı kalır, görüntü tarayıcının penceresine sığdırılır.
    s = s.replace("window/size/mode=1\n", 'window/size/mode=0\nwindow/stretch/mode="canvas_items"\n'
                                          'window/stretch/aspect="keep"\n')
    with open(yol, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)
    dosyalar = _oyun_dosyalari(agac, os.path.dirname(dosya), bilgi)
    for ad, tam in dosyalar:
        os.makedirs(os.path.join(proje, "veri"), exist_ok=True)
        shutil.copyfile(tam, os.path.join(proje, "veri", hashlib.md5(ad.encode("utf-8")).hexdigest() + ".dat"))
    baslik = html.escape(tyd_dili._oyun_ekrani(agac)[0])        # Godot başlığı olduğu gibi yazardı
    for ad, icerik in (("sayfa.html", SAYFA.replace("SAYFA_BASLIGI", baslik)),
                       ("export_presets.cfg", _ON_AYAR.replace("SABLON", sablon.replace(os.sep, "/")))):
        with open(os.path.join(proje, ad), "w", encoding="utf-8", newline="\n") as f:
            f.write(icerik)
    return len(dosyalar)


def oyunu_web_yap(agac, bilgi, dosya, klasor, yaz):
    """Döndürür: oluşan klasör ya da None."""
    try:
        from . import godot_yoneticisi as gy
    except ImportError:
        import godot_yoneticisi as gy  # type: ignore
    godot = platform_katmani.godot_bul()
    if not godot:
        yaz("[HATA] Oyunu web sayfası yapmak için Godot gerekli. Önce terminale şunu yaz: turkod godot kur")
        return None
    sablon = gy.web_sablonu_yolu()
    if not sablon:
        yaz("[HATA] Oyunu web sayfası yapan küçük bir parça eksik (yaklaşık 10 MB, bir kez indirilir). "
            "Önce terminale şunu yaz: turkod godot web")
        return None
    bas = time.monotonic()
    yaz(f"[WEB] {os.path.basename(dosya)} -> {os.path.basename(klasor)} (oyun, web sayfası)")
    gecici = tempfile.mkdtemp(prefix="tyd_oyun_web_")
    try:
        proje, cikti = os.path.join(gecici, "oyun"), os.path.join(gecici, "web")
        os.makedirs(cikti)
        try:
            web_projesi_yaz(agac, bilgi, proje, dosya, sablon)
        except ValueError as e:
            yaz(f"[HATA] {e}")
            return None
        kod, son = _calistir_akit([godot, "--headless", "--path", proje, "--export-release", "Web",
                                   os.path.join(cikti, "index.html")], yaz=lambda _: None, cwd=proje)
        if kod != 0 or not all(os.path.isfile(os.path.join(cikti, "index." + u))
                               for u in ("html", "js", "wasm", "pck")):
            yaz("[HATA] Oyun web sayfası yapılamadı. Son satırlar:")
            for s in son[-12:]:
                yaz(f"  {s}")
            return None
        if os.path.isdir(klasor):
            shutil.rmtree(klasor)
        os.makedirs(os.path.dirname(klasor), exist_ok=True)
        shutil.copytree(cikti, klasor)
    finally:
        shutil.rmtree(gecici, ignore_errors=True)
    yaz(f"[WEB] Hazır! ({time.monotonic() - bas:.0f} sn, {_boyut_mb(klasor):.1f} MB)")
    yaz(f"  {klasor}")
    yaz("  Klasörün tamamını bir web sitesine yükle (ör. GitHub Pages); sayfa index.html'dir. "
        "Oyun telefonda da açılır.")
    yaz("  index.html'e çift tıklamak yetmez: tarayıcılar böyle açılan sayfada oyun çalıştırmaz.")
    yaz(f'  Bilgisayarında denemek için: turkod web "{klasor}" --ac')
    return klasor
