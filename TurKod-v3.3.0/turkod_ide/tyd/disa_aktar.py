"""TYD kitaplığını başka dillerin paketine dönüştürür (turkod dışa_aktar).

    turkod dışa_aktar <kitaplık.tyd> --dil python|javascript|dart [--çıktı KLASÖR]
                                     [--ad AD] [--sürüm 0.1.0]

Kitaplığın komutları ve en üstteki değerleri paketin genel yüzü olur. Türkçe adların
yanında ASCII takma adları da verilir (ortalama_bul → ortalama_bul, sayıyı_bul →
sayiyi_bul), Türkçe harf yazamayan programcı da kullanabilsin. Dart adları yalnızca ASCII
olabildiği için Dart'ta yalnızca ASCII adlar vardır. Adı _ ile başlayan komut ve değerler
kitaplığın içinde kalır, dışarıya verilmez.

Kitaplıkta, en üstte yalnızca komut, değer (ad = ...) ve hesapla olabilir; yazdır, eğer,
pencere gibi deyimler komutların içine yazılır. Komutun hemen üstündeki -- yorum satırları
paketin belgesi olur.

- Python: pyproject.toml + paket (TYD çalışma kitaplığı pakete gömülür); pip ile kurulur.
- JavaScript: ES modülü + package.json + index.d.ts (TypeScript türleri); npm ile kurulur.
- Dart: pubspec.yaml + lib/<ad>.dart; pubspec'e yol ya da git bağımlılığı olarak eklenir.
"""
import json
import keyword
import os
import re
import shutil
import sys
from typing import Dict, List, Optional

from .js_uretici import JsUretici, js_yazi, satir_haritasi
from .dart_uretici import DartUretici, _kodla, dart_bagimliliklari, dart_yazi
from .uretici import py_ad
from . import alanlar as ALAN

DILLER = {"python": "python", "py": "python", "javascript": "javascript", "js": "javascript",
          "npm": "javascript", "dart": "dart"}

_TYD_DIZINI = os.path.dirname(os.path.abspath(__file__))
_CALISMA_PY = os.path.join(_TYD_DIZINI, "calisma.py")
_CALISMA_JS = os.path.join(_TYD_DIZINI, "kitaplik", "tyd_calisma.js")
_ALAN_KITAPLIKLARI = {"yapay_zekâ": ("yapay_zeka.py", "_tyd_yapay_zeka.py")}
_STANDART = ("standart.py", "_tyd_standart.py")

# Python içe aktarma adı → pip paket adı (aynı olmayanlar)
_PIP_ADLARI = {"sklearn": "scikit-learn", "PIL": "pillow", "cv2": "opencv-python",
               "yaml": "pyyaml", "bs4": "beautifulsoup4", "dateutil": "python-dateutil",
               "serial": "pyserial", "usb": "pyusb", "Crypto": "pycryptodome",
               "docx": "python-docx", "pptx": "python-pptx", "dotenv": "python-dotenv"}

_DEYIM_ADLARI = {
    "Yazdir": "yazdır", "IfadeDeyim": "komut çağrısı", "Eger": "eğer", "Tekrar": "tekrarla",
    "Her": "her ... için", "Iken": "iken", "Dondur": "döndür", "Dur": "dur",
    "Sonraki": "sonraki", "Pencere": "pencere", "Tema": "tema", "Stil": "stil",
    "OgeTanim": "öğe", "Atama": "bir öğeye atama", "TurTanim": "tür", "Dene": "dene / olmazsa",
}

_DART_AYRILMIS = set("""abstract as assert async await base break case catch class const continue
covariant default deferred do dynamic else enum export extends extension external factory false
final finally for function get hide if implements import in interface is late library mixin new
null of on operator part required rethrow return sealed set show static super switch sync this
throw true try type typedef var void when while with yield""".split())
_JS_AYRILMIS = set("""await break case catch class const continue debugger default delete do else
enum export extends false finally for function if implements import in instanceof interface let
new null package private protected public return static super switch this throw true try typeof
var void while with yield arguments eval""".split())


class DisaAktarHatasi(Exception):
    pass


def ascii_katla(ad: str) -> str:
    return ad.translate(str.maketrans("çÇğĞıİöÖşŞüÜâÂîÎûÛ", "cCgGiIoOsSuUaAiIuU"))


def paket_adi(ad: str) -> str:
    """Her üç dilde geçerli paket adı: küçük harf, ASCII, _ ile ayrılmış."""
    p = re.sub(r"[^a-z0-9_]+", "_", ascii_katla(ad).lower()).strip("_")
    if not p or p[0].isdigit():
        p = "tyd_" + p
    if keyword.iskeyword(p) or p in _DART_AYRILMIS:
        p += "_"
    return p


# ------------------------------------------------------------------ kitaplığın yüzü
class Uye:
    def __init__(self, ad, cesit, girdiler=(), aciklama=""):
        self.ad = ad
        self.cesit = cesit              # "komut" | "değer" | "hesapla"
        self.girdiler = list(girdiler)  # [(ad, tür ya da None, seçimli mi)]
        self.aciklama = aciklama


def _belge(d, satirlar) -> str:
    """Düğümün hemen üstündeki -- yorum satırları (arada boş satır olmadan)."""
    ilk = d.ilk()
    if ilk is None:
        return ""
    toplanan = []
    i = ilk.satir - 2
    while i >= 0 and satirlar[i].strip().startswith("--"):
        toplanan.append(satirlar[i].strip()[2:].strip())
        i -= 1
    return "\n".join(reversed(toplanan)).strip()


def _dosya_belgesi(satirlar) -> str:
    """Dosyanın en başındaki yorum (altında boş satır ya da kullan varsa; yoksa ilk komutun
    belgesidir)."""
    toplanan = []
    for s in satirlar:
        if not s.strip().startswith("--"):
            dosyanin = not s.strip() or s.split(None, 1)[0] == "kullan"
            return "\n".join(toplanan) if toplanan and dosyanin else ""
        toplanan.append(s.strip()[2:].strip())
    return "\n".join(toplanan)


def kitapligi_hazirla(yol: str, dil: str):
    """(ağaç, bilgi, üyeler, kod) — denetler; kitaplık olamayan kodda DisaAktarHatasi."""
    try:
        from ..diller.tyd_dili import _cozumle_denetle
    except ImportError:
        from diller.tyd_dili import _cozumle_denetle  # type: ignore
    try:
        with open(yol, encoding="utf-8-sig") as f:
            kod = f.read()
    except OSError as e:
        raise DisaAktarHatasi(f"Dosya okunamadı: {e}") from None
    agac, bilgi, teshisler = _cozumle_denetle(kod, os.path.dirname(os.path.abspath(yol)))
    hatalar = [t for t in teshisler if t.onem == "hata"]
    if hatalar:
        raise DisaAktarHatasi("Kitaplıkta hata var, önce onu düzeltin: " + hatalar[0].metin())
    if dil != "python" and getattr(bilgi, "girdiler", None):
        # npm / Dart paketinde klavyeden satır okunamaz (paket çalışırken hata vermesin).
        b = bilgi.girdiler[0].ilk()
        paket = "npm" if dil == "javascript" else "Dart"
        raise DisaAktarHatasi(f"{b.satir if b else 0}. satır: girdi() {paket} paketinde çalışmaz; "
                              "bilgiyi komutun girdisi olarak ver, ör. komut selamla(ad):")

    satirlar = kod.splitlines()
    uyeler: Dict[str, Uye] = {}
    for d in agac.deyimler:
        t = d.tur
        satir = d.ilk().satir if d.ilk() else 0
        if t == "Islev":
            uyeler.setdefault(d.ad, Uye(d.ad, "komut", [
                (g.ad, g.tip, g.varsayilan is not None) for g in d.girdiler], _belge(d, satirlar)))
        elif t == "Hesapla":
            uyeler.setdefault(d.ad, Uye(d.ad, "hesapla", aciklama=_belge(d, satirlar)))
        elif t == "Atama" and d.hedef.tur == "Ad":
            uyeler.setdefault(d.hedef.ad, Uye(d.hedef.ad, "değer", aciklama=_belge(d, satirlar)))
        elif t == "TurTanim":
            # Tür dışarıda kurucu olarak açılır: Nokta(3, 4) ya da Nokta(x=3, y=4).
            uyeler.setdefault(d.ad, Uye(d.ad, "tür", [
                (a.ad, a.tip, a.varsayilan is not None) for a in d.alanlar], _belge(d, satirlar)))
        elif t in ("Kullan", "Test"):
            pass                    # kullan: Python'da modül, JavaScript/Dart'ta birleştirilir
        elif t == "KullanAlan":
            if d.alan_adi in ALAN.OYUN_ALANLARI:
                raise DisaAktarHatasi(f"{satir}. satır: oyunlar kitaplık olarak dışa aktarılamaz.")
            if dil == "javascript" and d.python is None and d.alan_adi == "internet":
                pass                    # internet npm paketinde de çalışır (fetch, tyd_calisma.js)
            elif dil != "python" and not (d.python is None and d.alan_adi in ALAN.HER_YERDE_ALANLARI):
                raise DisaAktarHatasi(   # matematik her pakette çalışır
                    f"{satir}. satır: yapay zekâ, hazır kitaplık ve Python kapısı kullanan "
                    f"kitaplıklar yalnızca Python paketine dönüştürülebilir.")
        elif t in ("Pencere", "Tema", "Stil", "OgeTanim", "Zamanlayici"):
            paket = {"python": "Python", "javascript": "npm", "dart": "Dart"}[dil]
            raise DisaAktarHatasi(
                f"{satir}. satır: pencereli programdan {paket} paketi yapılamaz; pakete yalnızca komutlar ve değerler "
                "girer. Programını başkalarına vermek için onu EXE'ye ya da web sayfasına dönüştür.")
        else:
            ne = _DEYIM_ADLARI.get(t, t)
            raise DisaAktarHatasi(
                f"{satir}. satır: kitaplığın en üstünde yalnızca komut, değer (ad = ...) ve "
                f"hesapla olabilir; buradaki \"{ne}\" bir komutun içine yazılmalı.")
    disari = [u for u in uyeler.values() if not u.ad.startswith("_")]
    if not disari:
        raise DisaAktarHatasi("Kitaplıkta dışarıya verilecek bir komut ya da değer yok. "
                              "(Adı _ ile başlayanlar dışarıya verilmez.)")
    if dil != "python" and bilgi.moduller:
        # kullan "x.tyd" ve TYD yedekli köprüler pakete katılır; dilin kendi karşılığı olan
        # köprüler (javascript / dart) o dilin paketine bağlanır.
        from .birlestir import BirlestirmeHatasi, birlestir
        try:
            agac, bilgi = birlestir(agac, bilgi, dil)
        except BirlestirmeHatasi as e:
            raise DisaAktarHatasi(str(e)) from None
    return agac, bilgi, disari, kod


def _takma_adlar(uyeler: List[Uye], ayrilmis=frozenset(), yalniz_ascii=False):
    """{tydAdı: [dışarıdaki adlar]} — Türkçe ad (yalniz_ascii değilse) ve ASCII karşılığı."""
    sonuc, kullanilan = {}, set()

    def uygun(a):
        while a in ayrilmis or a in kullanilan:
            a += "_"
        return a

    for u in uyeler:                     # önce Türkçe adlar: ASCII ad bunlarla çakışmasın
        if not yalniz_ascii:
            a = uygun(u.ad)
            kullanilan.add(a)
            sonuc[u.ad] = [a]
    for u in uyeler:
        a = ascii_katla(u.ad)
        if not yalniz_ascii and a == u.ad:
            continue
        a = uygun(a)
        kullanilan.add(a)
        sonuc.setdefault(u.ad, []).append(a)
    return sonuc


def _yaz(yol, metin):
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    with open(yol, "w", encoding="utf-8", newline="\n") as f:
        f.write(metin)


# ------------------------------------------------------------------ Python
_PY_TURLERI = {"sayı": "float", "yazı": "str", "mantık": "bool", "liste": "List[Any]"}

_PY_YARDIMCI = '''
_TURLER = {
    "sayı": lambda x: isinstance(x, (int, float)) and not isinstance(x, bool),
    "yazı": lambda x: isinstance(x, str),
    "mantık": lambda x: isinstance(x, bool),
    "liste": lambda x: isinstance(x, list),
}


def _tur_adi(x):
    if isinstance(x, bool):
        return "doğru/yanlış"
    if isinstance(x, (int, float)):
        return "sayı"
    return {str: "yazı", list: "liste", type(None): "yok"}.get(type(x), type(x).__name__)


def _sar(f, ad, turler):
    """Dışarıdan gelen girdilerin türünü denetler (TYD içinde bu denetimi denetçi yapar)."""
    imza = _inspect.signature(f)

    @_functools.wraps(f)
    def komut(*args, **kwargs):
        try:
            verilen = imza.bind(*args, **kwargs).arguments
        except TypeError:
            raise TypeError(f"\\"{ad}\\" komutuna verilen girdiler uymuyor; beklenen: {ad}{imza}") from None
        for girdi, tur in turler.items():
            if girdi in verilen and not _TURLER[tur](verilen[girdi]):
                tur_adi = "doğru/yanlış" if tur == "mantık" else tur
                raise TypeError(f"\\"{ad}\\" komutunun \\"{girdi}\\" girdisi {tur_adi} olmalı; "
                                f"burada {_tur_adi(verilen[girdi])} var.")
        return f(*args, **kwargs)
    return komut
'''


def _calisma_py_metni() -> str:
    with open(_CALISMA_PY, encoding="utf-8") as f:
        metin = f.read()
    # Paketin içinde: kullan ile kullanılan dosyalar ve alan kitaplıkları paketin alt modülüdür.
    yeni = metin.replace("importlib.import_module(ad)", 'importlib.import_module(__package__ + "." + ad)')
    yeni = yeni.replace('importlib.import_module("_tyd_', 'importlib.import_module(__package__ + "._tyd_')
    if yeni.count("__package__") < 3:
        raise DisaAktarHatasi("TYD çalışma kitaplığı pakete uyarlanamadı (beklenmeyen sürüm).")
    return yeni


def _python_bagimliliklari(bilgi) -> List[str]:
    moduller = [k.hedefler["python"] for k in bilgi.kopruler if "python" in k.hedefler]
    moduller += [d.python for _a, d in bilgi.alanlar if d.python is not None]
    if any(d.python is None and d.alan_adi == "internet" for _a, d in bilgi.alanlar):
        pass                                    # internet: urllib (standart)
    standart = getattr(sys, "stdlib_module_names", None)
    if standart is None:
        return []
    sonuc = []
    for m in moduller:
        kok = m.split(".")[0]
        if kok in standart:
            continue
        p = _PIP_ADLARI.get(kok, kok)
        if p not in sonuc:
            sonuc.append(p)
    return sonuc


def python_paketi(yol, cikti, ad, surum, agac, bilgi, uyeler, kod) -> str:
    try:
        from ..diller.tyd_dili import _derle, _HazirlikHatasi
    except ImportError:
        from diller.tyd_dili import _derle, _HazirlikHatasi  # type: ignore
    pkg = paket_adi(ad)
    pdizin = os.path.join(cikti, pkg)
    os.makedirs(pdizin, exist_ok=True)
    _yaz(os.path.join(pdizin, "_tyd_calisma.py"), _calisma_py_metni())
    alanlar = {d.alan_adi for _a, d in bilgi.alanlar if d.python is None}
    for alan in alanlar:
        kaynak, hedef = _ALAN_KITAPLIKLARI.get(alan, _STANDART)
        shutil.copyfile(os.path.join(_TYD_DIZINI, "kitaplik", kaynak), os.path.join(pdizin, hedef))
    try:
        python = _derle(kod, os.path.dirname(os.path.abspath(yol)), pdizin, set(), [])
    except _HazirlikHatasi as e:
        raise DisaAktarHatasi(str(e)) from None
    for f in os.listdir(pdizin):
        if f.endswith(".tydmod"):
            os.remove(os.path.join(pdizin, f))
    baslik = ("# TürKod tarafından TYD kitaplığından üretildi; elle değiştirmeyin.\n"
              "from . import _tyd_calisma  # noqa: F401  (TYD yardımcıları)\n")
    _yaz(os.path.join(pdizin, "_kitaplik.py"), baslik + python)
    for f in os.listdir(pdizin):                # kullan ile gelen dosyalar da aynı başlığı alır
        if f.endswith(".py") and not f.startswith(("_tyd_", "_kitaplik", "__init__")):
            yolu = os.path.join(pdizin, f)
            with open(yolu, encoding="utf-8") as g:
                icerik = g.read()
            if not icerik.startswith("# TürKod"):
                _yaz(yolu, baslik + icerik)

    takma = _takma_adlar(uyeler, frozenset(keyword.kwlist) | {"_k", "_sar"})
    belge = _dosya_belgesi(kod.splitlines())
    init = [f'"""{pkg}: TYD (Türkçe Yazılım Dili) ile yazılmış kitaplık.',
            "", (belge.replace('"""', "'''") + "\n") if belge else "",
            'TürKod ile dışa aktarıldı ("turkod dışa_aktar"); elle değiştirmeyin.',
            '"""',
            "import functools as _functools",
            "import inspect as _inspect",
            "",
            "from . import _tyd_calisma  # noqa: F401",
            "from . import _kitaplik as _k",
            _PY_YARDIMCI]
    degerler, hesapla, hepsi = {}, {}, []
    for u in uyeler:
        adlar = takma[u.ad]
        hepsi += adlar
        if u.cesit == "komut":
            turler = {py_ad(g): t for g, t, _s in u.girdiler if t in _PY_TURLERI}
            init.append(f"{adlar[0]} = _sar(_k.{py_ad(u.ad)}, {u.ad!r}, {turler!r})")
            if u.aciklama:
                init.append(f"{adlar[0]}.__doc__ = {u.aciklama!r}")
            for a in adlar[1:]:
                init.append(f"{a} = {adlar[0]}")
        elif u.cesit == "tür":
            # TYD türü gerçek bir Python sınıfıdır; alanlar sırayla ya da adıyla verilir.
            init.append(f"{adlar[0]} = _k.{py_ad(u.ad)}")
            if u.aciklama:
                init.append(f"{adlar[0]}.__doc__ = {u.aciklama!r}")
            for a in adlar[1:]:
                init.append(f"{a} = {adlar[0]}")
        else:
            hedef = degerler if u.cesit == "değer" else hesapla
            for a in adlar:
                hedef[a] = u.ad
    init += ["",
             f"_DEGERLER = {degerler!r}",
             f"_HESAPLA = {hesapla!r}",
             "",
             "",
             "def __getattr__(ad):",
             "    # Değerler her okunuşta kitaplıktaki güncel hâliyle gelir; hesapla değerleri",
             "    # her okunuşta yeniden hesaplanır.",
             "    if ad in _DEGERLER:",
             "        return getattr(_k, _DEGERLER[ad] + ('_' if _DEGERLER[ad] in __import__('keyword').kwlist else ''))",
             "    if ad in _HESAPLA:",
             "        return getattr(_k, '_h_' + _HESAPLA[ad])()",
             "    raise AttributeError(f\"{__name__!r} kitaplığında {ad!r} yok.\")",
             "",
             "",
             f"__all__ = {hepsi!r}"]
    _yaz(os.path.join(pdizin, "__init__.py"), "\n".join(init) + "\n")

    pyi = ["# TürKod tarafından üretildi (TYD kitaplığının türleri).",
           "from typing import Any, List", ""]
    for u in uyeler:
        for a in takma[u.ad]:
            if u.cesit == "komut":
                parcalar = [f"{py_ad(g)}: {_PY_TURLERI.get(t, 'Any')}" + (" = ..." if s else "")
                            for g, t, s in u.girdiler]
                pyi.append(f"def {a}({', '.join(parcalar)}) -> Any: ...")
            elif u.cesit == "tür":
                parcalar = [f"{py_ad(g)}: {_PY_TURLERI.get(t, 'Any')} = ..." for g, t, s in u.girdiler]
                pyi += [f"class {a}:",
                        f"    def __init__(self{''.join(', ' + x for x in parcalar)}) -> None: ...",
                        "    def __getattr__(self, ad: str) -> Any: ..."]
            else:
                pyi.append(f"{a}: Any")
    _yaz(os.path.join(pdizin, "__init__.pyi"), "\n".join(pyi) + "\n")
    _yaz(os.path.join(pdizin, "py.typed"), "")

    bag = _python_bagimliliklari(bilgi)
    toml = ["[build-system]",
            'requires = ["setuptools>=61"]',
            'build-backend = "setuptools.build_meta"',
            "",
            "[project]",
            f"name = {json.dumps(pkg)}",
            f"version = {json.dumps(surum)}",
            f"description = {json.dumps((belge.splitlines() or [ad + ' (TYD kitaplığı)'])[0], ensure_ascii=False)}",
            'readme = "README.md"',
            'requires-python = ">=3.8"',
            "dependencies = [" + ", ".join(json.dumps(b) for b in bag) + "]",
            "",
            "[tool.setuptools]",
            f"packages = [{json.dumps(pkg)}]",
            "",
            "[tool.setuptools.package-data]",
            f'{pkg} = ["*.pyi", "py.typed"]']
    _yaz(os.path.join(cikti, "pyproject.toml"), "\n".join(toml) + "\n")
    _yaz(os.path.join(cikti, "README.md"), _readme(
        pkg, belge, uyeler, takma, "python",
        kur=f"pip install ./{os.path.basename(os.path.abspath(cikti))}",
        ornek=_ornek_python(pkg, uyeler, takma)))
    return pdizin


def _ornek_python(pkg, uyeler, takma):
    satirlar = [f"import {pkg}"]
    for u in uyeler[:3]:
        a = takma[u.ad][-1]
        if u.cesit in ("komut", "tür"):
            arg = ", ".join(_ornek_deger(t) for _g, t, s in u.girdiler if not s)
            satirlar.append(f"print({pkg}.{a}({arg}))")
        else:
            satirlar.append(f"print({pkg}.{a})")
    return "\n".join(satirlar)


def _ornek_deger(tur, dil="python"):
    return {"sayı": "3", "yazı": '"merhaba"', "mantık": {"python": "True"}.get(dil, "true"),
            "liste": "[1, 2, 3]"}.get(tur, "1")


# ------------------------------------------------------------------ JavaScript
_TS_TURLERI = {"sayı": "number", "yazı": "string", "mantık": "boolean", "liste": "any[]"}


def npm_adi(ad: str) -> str:
    return paket_adi(ad).strip("_").replace("_", "-")


def js_paketi(yol, cikti, ad, surum, agac, bilgi, uyeler, kod) -> str:
    takma = _takma_adlar(uyeler, frozenset(_JS_AYRILMIS) | {"TydHata"})
    try:
        uretici = JsUretici(agac, bilgi)
        js = uretici.uret([(u.ad, takma[u.ad]) for u in uyeler])
    except ValueError as e:
        raise DisaAktarHatasi(str(e)) from None
    bagimliliklar = {}
    for k in uretici.kopruler.values():
        hedef = k.hedefler["javascript"]
        parca = hedef.split("/")
        paket = "/".join(parca[:2]) if hedef.startswith("@") else parca[0]
        if not hedef.startswith(("node:", ".", "/")) and paket not in _NODE_YERLESIK:
            bagimliliklar[paket] = "*"
    os.makedirs(cikti, exist_ok=True)
    _yaz(os.path.join(cikti, "index.js"), js)
    _yaz(os.path.join(cikti, "index.js.map"),
         json.dumps(satir_haritasi(uretici.satirlar, yol), ensure_ascii=False) + "\n")
    shutil.copyfile(_CALISMA_JS, os.path.join(cikti, "tyd_calisma.js"))
    belge = _dosya_belgesi(kod.splitlines())
    dts = ["// TürKod tarafından üretildi (TYD kitaplığının TypeScript türleri).", ""]
    nesne = []                                     # varsayılan nesnenin (export default) üyeleri
    for u in uyeler:
        for a in takma[u.ad]:
            if u.aciklama:
                dts.append("/** " + u.aciklama.replace("*/", "* /").replace("\n", "\n * ") + " */")
            if u.cesit in ("komut", "tür"):
                parcalar = [f"{_js_ad(g)}{'?' if s or u.cesit == 'tür' else ''}: {_TS_TURLERI.get(t, 'any')}"
                            for g, t, s in u.girdiler]
                dts.append(f"export function {a}({', '.join(parcalar)}): any;")
                if u.girdiler:
                    # Adlı girdiler: son girdi { ad: değer } nesnesi (Türkçe ya da ASCII adla).
                    alanlar = "; ".join(f"{json.dumps(x, ensure_ascii=False)}?: {_TS_TURLERI.get(t, 'any')}"
                                        for g, t, _s in u.girdiler
                                        for x in dict.fromkeys([g, ascii_katla(g)]))
                    dts.append(f"export function {a}(...girdiler: [...any[], {{ {alanlar} }}]): any;")
                nesne.append(f"  {json.dumps(a, ensure_ascii=False)}: typeof {a};")
            elif u.cesit == "hesapla":
                dts.append(f"/** Her çağrıda yeniden hesaplanır. */\nexport function {a}(): any;")
                nesne.append(f"  readonly {json.dumps(a, ensure_ascii=False)}: any;")
            else:
                dts.append(f"export let {a}: any;")
                nesne.append(f"  {json.dumps(a, ensure_ascii=False)}: any;")
    dts.append("export class TydHata extends Error {}")
    dts += ["", "/** Bütün kitaplık tek nesnede: hesaplanan değerler okunuşta hesaplanır, değerler",
            " * değiştirilebilir. */", "declare const kitaplik: {"] + nesne + ["};", "export default kitaplik;"]
    _yaz(os.path.join(cikti, "index.d.ts"), "\n".join(dts) + "\n")
    paket = {
        "name": npm_adi(ad), "version": surum,
        "description": (belge.splitlines() or [ad + " (TYD kitaplığı)"])[0],
        "type": "module", "main": "index.js", "types": "index.d.ts",
        "exports": {".": {"types": "./index.d.ts", "default": "./index.js"}},
        "files": ["index.js", "index.js.map", "index.d.ts", "tyd_calisma.js", "README.md"],
        "keywords": ["tyd", "turkod"],
    }
    if bagimliliklar:
        paket["dependencies"] = bagimliliklar
    _yaz(os.path.join(cikti, "package.json"), json.dumps(paket, ensure_ascii=False, indent=2) + "\n")
    _yaz(os.path.join(cikti, "README.md"), _readme(
        npm_adi(ad), belge, uyeler, takma, "javascript",
        kur=f"npm install ./{os.path.basename(os.path.abspath(cikti))}",
        ornek=_ornek_js(npm_adi(ad), uyeler, takma)))
    return cikti


_NODE_YERLESIK = set("""assert buffer child_process crypto dns events fs http https net os path
process querystring readline stream string_decoder timers tls url util worker_threads zlib""".split())


def _js_ad(ad):
    return ad + "_" if ad in _JS_AYRILMIS else ad


def _ornek_js(npm, uyeler, takma):
    adlar = [takma[u.ad][-1] for u in uyeler[:3]]
    satirlar = [f'import {{ {", ".join(adlar)} }} from "{npm}";',
                f'import kitaplik from "{npm}";   // hepsi tek nesnede']
    for u, a in zip(uyeler[:3], adlar):
        if u.cesit in ("komut", "tür"):
            arg = ", ".join(_ornek_deger(t, "js") for _g, t, s in u.girdiler if not s)
            satirlar.append(f"console.log({a}({arg}));")
        elif u.cesit == "hesapla":
            satirlar.append(f"console.log({a}());")
        else:
            satirlar.append(f"console.log({a});")
    return "\n".join(satirlar)


# ------------------------------------------------------------------ Dart
_DART_TURLERI = {"sayı": "num", "yazı": "String", "mantık": "bool", "liste": "List<Object?>"}


def _dart_calisma() -> str:
    try:
        from ..tyd_exe import sablon_dizini
    except ImportError:
        from tyd_exe import sablon_dizini  # type: ignore
    sablon = sablon_dizini()
    if not sablon:
        raise DisaAktarHatasi("TYD oynatıcının Dart kaynağı bulunamadı; TürKod'u yeniden kurmayı deneyin.")
    return os.path.join(sablon, "lib", "yorumlayici.dart")


def dart_paketi(yol, cikti, ad, surum, agac, bilgi, uyeler, kod) -> str:
    pkg = paket_adi(ad)
    takma = _takma_adlar(uyeler, frozenset(_DART_AYRILMIS) | {
        "k", "tydYok", "TydHata", "yaziya", "_baslat", "_hazir"}, yalniz_ascii=True)
    try:
        uretici = DartUretici(agac, bilgi)
        ic = uretici.kitaplik_uret()
    except ValueError as e:
        raise DisaAktarHatasi(str(e)) from None
    _yaz(os.path.join(cikti, "lib", "src", "kitaplik.dart"), ic)
    shutil.copyfile(_dart_calisma(), os.path.join(cikti, "lib", "src", "tyd_calisma.dart"))
    bagimliliklar = dart_bagimliliklari(uretici.kopruler.values())
    belge = _dosya_belgesi(kod.splitlines())
    out = [f"/// {pkg}: TYD (Türkçe Yazılım Dili) ile yazılmış kitaplık."]
    out += [f"/// {s}" for s in belge.splitlines()]
    out += ["///", "/// TürKod ile dışa aktarıldı (turkod dışa_aktar); elle değiştirmeyin.",
            "library;", "",
            "// ignore_for_file: non_constant_identifier_names",
            "import 'src/kitaplik.dart' as k;",
            "import 'src/tyd_calisma.dart' show tydYok, tydCagirAdli, TydNesne;",
            "export 'src/tyd_calisma.dart' show TydHata, TydNesne, tydCagirAdli, yaziya;", "",
            "bool _hazir = false;",
            "void _baslat() {",
            "  if (!_hazir) {",
            "    _hazir = true;",
            "    k.hazirla();",
            "  }",
            "}", ""]
    for u in uyeler:
        a = takma[u.ad][0]
        out += [f"/// {s}" for s in u.aciklama.splitlines()]
        ic_ad = _kodla(u.ad)
        if u.cesit == "komut":
            zorunlu, secimli, gecir = [], [], []
            for g, t, s in u.girdiler:
                p = paket_adi(g) if paket_adi(g) != "k" else "k_"
                if s:
                    if t in _DART_TURLERI:
                        secimli.append(f"{_DART_TURLERI[t]}? {p}")
                        gecir.append(f"{p} ?? tydYok")
                    else:
                        secimli.append(f"Object? {p} = tydYok")
                        gecir.append(p)
                else:
                    zorunlu.append(f"{_DART_TURLERI.get(t, 'Object?')} {p}")
                    gecir.append(p)
            params = ", ".join(zorunlu)
            if secimli:
                # Seçimli (varsayılanlı) girdiler Dart'ta adlı girdi olur: harf_notu(40, sinir: 30).
                params += (", " if params else "") + "{" + ", ".join(secimli) + "}"
            out += [f"Object? {a}({params}) {{",
                    "  _baslat();",
                    f"  return k.k_{ic_ad}({', '.join(gecir)});",
                    "}", ""]
        elif u.cesit == "tür":
            # Tür kurucusu: alanlar adlı girdidir (Nokta(x: 3, y: 4)); dönen TydNesne'nin
            # alanı uye('x') ile okunur. Verilmeyen alan, türdeki varsayılanını alır.
            params, adli = [], []
            for g, t, _s in u.girdiler:
                p = paket_adi(g) if paket_adi(g) != "k" else "k_"
                params.append(f"{_DART_TURLERI.get(t, 'Object')}? {p}")
                adli.append(f"if ({p} != null) {json.dumps(g, ensure_ascii=False)}: {p}")
            out += [f"TydNesne {a}({{{', '.join(params)}}}) {{" if params else f"TydNesne {a}() {{",
                    "  _baslat();",
                    f"  return tydCagirAdli(k.t_{ic_ad}, const [], <String, Object?>{{{', '.join(adli)}}})"
                    " as TydNesne;",
                    "}", ""]
        else:
            if u.cesit == "hesapla":
                out.append("/// Her okunuşta yeniden hesaplanır.")
            on = "h_" if u.cesit == "hesapla" else "v_"
            out += [f"Object? get {a} {{", "  _baslat();", f"  return k.{on}{ic_ad};", "}", ""]
            if u.cesit != "hesapla":
                out += [f"set {a}(Object? deger) {{", "  _baslat();", f"  k.v_{ic_ad} = deger;", "}", ""]
    _yaz(os.path.join(cikti, "lib", f"{pkg}.dart"), "\n".join(out))
    aciklama = (belge.splitlines() or [f"{ad}: TYD ile yazılmış kitaplık"])[0]
    _yaz(os.path.join(cikti, "pubspec.yaml"), "\n".join([
        f"name: {pkg}",
        f"description: {json.dumps(aciklama, ensure_ascii=False)}",
        f"version: {surum}",
        "publish_to: none",
        "",
        "environment:",
        "  sdk: ^3.0.0",
        ""] + (["dependencies:"] + [f"  {b}: any" for b in bagimliliklar] + [""]
               if bagimliliklar else [])))
    ornek = [f"import 'package:{pkg}/{pkg}.dart' as {pkg};", "", "void main() {"]
    for u in uyeler[:3]:
        a = takma[u.ad][0]
        if u.cesit == "komut":
            arg = ", ".join(_ornek_deger(t, "dart") for _g, t, s in u.girdiler if not s)
            ornek.append(f"  print({pkg}.yaziya({pkg}.{a}({arg})));")
        elif u.cesit == "tür":
            arg = ", ".join(f"{paket_adi(g)}: {_ornek_deger(t, 'dart')}"
                            for g, t, s in u.girdiler if not s)
            ornek.append(f"  print({pkg}.yaziya({pkg}.{a}({arg})));")
        else:
            ornek.append(f"  print({pkg}.yaziya({pkg}.{a}));")
    ornek.append("}")
    _yaz(os.path.join(cikti, "README.md"), _readme(
        pkg, belge, uyeler, takma, "dart",
        kur=f"pubspec.yaml → dependencies:\n  {pkg}:\n    path: ../{os.path.basename(os.path.abspath(cikti))}",
        ornek="\n".join(ornek)))
    return cikti


# ------------------------------------------------------------------ README
def _readme(ad, belge, uyeler, takma, dil, kur, ornek) -> str:
    kod_dili = {"python": "python", "javascript": "js", "dart": "dart"}[dil]
    satirlar = [f"# {ad}", ""]
    if belge:
        satirlar += [belge, ""]
    satirlar += ["TYD (Türkçe Yazılım Dili) ile yazılmış, TürKod ile dışa aktarılmış kitaplık.",
                 "*A library written in TYD (Turkish programming language), exported with TürKod.*",
                 "", "## Kurulum / Install", "", "```", kur, "```", "",
                 "## Örnek / Example", "", f"```{kod_dili}", ornek, "```", "",
                 "## Komutlar ve değerler / API", ""]
    for u in uyeler:
        adlar = " / ".join(f"`{a}`" for a in takma[u.ad])
        if u.cesit == "komut":
            girdiler = ", ".join(f"{g}{'?' if s else ''}: {t or 'herhangi'}" for g, t, s in u.girdiler)
            satirlar.append(f"- **komut** {adlar} ({girdiler})")
        elif u.cesit == "tür":
            alanlar = ", ".join(f"{g}: {t or 'herhangi'}" for g, t, _s in u.girdiler)
            satirlar.append(f"- **tür** {adlar} ({alanlar}) — kurucu: alanlar sırayla ya da adıyla"
                            if dil != "dart" else f"- **tür** {adlar} ({alanlar}) — kurucu: alanlar adıyla")
        else:
            ek = (" — her okunuşta yeniden hesaplanır" if dil != "javascript"
                  else " — her okunuşta yeniden hesaplanır: `kitaplık." + takma[u.ad][-1]
                  + "` (ya da komut gibi: `" + takma[u.ad][-1] + "()`)") \
                if u.cesit == "hesapla" else ""
            satirlar.append(f"- **{u.cesit}** {adlar}{ek}")
        if u.aciklama:
            satirlar.append("  " + u.aciklama.replace("\n", "\n  "))
    satirlar += ["", "Türkçe harfli adların ASCII karşılıkları da vardır (ç→c, ğ→g, ı→i, ö→o, ş→s, ü→u)."
                 if dil != "dart" else
                 "Dart adları ASCII'dir (ç→c, ğ→g, ı→i, ö→o, ş→s, ü→u): Dart dilinde adlar yalnızca "
                 "İngiliz harfleriyle yazılabilir."]
    satirlar += ["", {"python": "Seçimli girdiler adıyla da verilir: `komut(40, sınır=30)`.",
                      "javascript": "Girdiler adıyla da verilir; son girdi bir nesne olur: "
                                    "`komut(40, { sınır: 30 })`.\n\nHata olunca TYD dosyasındaki satırı "
                                    "görmek için: `node --enable-source-maps program.js`",
                      "dart": "Seçimli girdiler adıyla verilir: `komut(40, sinir: 30)`."}[dil]]
    if dil != "python":                            # büyük tam sayı yuvarlanmaz, BigInt olur
        satirlar += ["", "Sonucu 9007199254740991'den büyük tam sayı olan komut `BigInt` verir (sayı yuvarlanmaz)."]
    return "\n".join(satirlar) + "\n"


# ------------------------------------------------------------------ giriş
_MIT = """MIT License

Copyright (c) {yil} {yazar}

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""


def _yayin_bilgileri(cikti, dil, surum, lisans, yazar, adres, paketle):
    """Yayın için gerekenler: CHANGELOG.md, istenirse LICENSE (MIT) ve ana sayfa adresi; paketle ile
    pubspec'teki publish_to: none kalkar (paket kendisi yayımlanmaz, yayımlamayı kullanıcı yapar)."""
    import datetime
    degisiklik = os.path.join(cikti, "CHANGELOG.md")
    if not os.path.exists(degisiklik):
        _yaz(degisiklik, f"## {surum}\n\n- İlk sürüm (TürKod ile TYD'den dışa aktarıldı).\n")
    if lisans:
        _yaz(os.path.join(cikti, "LICENSE"), _MIT.format(yil=datetime.date.today().year,
                                                         yazar=yazar or "TYD kitaplığının yazarı"))
    if dil == "python":
        yol = os.path.join(cikti, "pyproject.toml")
        with open(yol, encoding="utf-8") as f:
            toml = f.read()
        ek = ""
        if lisans:
            ek += 'license = {text = "MIT"}\n'
        if yazar:
            ek += f"authors = [{{name = {json.dumps(yazar, ensure_ascii=False)}}}]\n"
        toml = toml.replace('readme = "README.md"\n', 'readme = "README.md"\n' + ek, 1)
        if adres:
            toml = toml.replace("\n[tool.setuptools]\n",
                                f"\n[project.urls]\nHomepage = {json.dumps(adres)}\n\n[tool.setuptools]\n", 1)
        _yaz(yol, toml)
    elif dil == "javascript":
        yol = os.path.join(cikti, "package.json")
        with open(yol, encoding="utf-8") as f:
            paket = json.load(f)
        if lisans:
            paket["license"] = "MIT"
        if yazar:
            paket["author"] = yazar
        if adres:
            paket["homepage"] = adres
        paket["files"] = sorted(set(paket.get("files", [])) | {"CHANGELOG.md"} | ({"LICENSE"} if lisans else set()))
        _yaz(yol, json.dumps(paket, ensure_ascii=False, indent=2) + "\n")
    else:
        yol = os.path.join(cikti, "pubspec.yaml")
        with open(yol, encoding="utf-8") as f:
            pubspec = f.read()
        if adres:
            pubspec = pubspec.replace("\nenvironment:", f"\nhomepage: {adres}\n\nenvironment:", 1)
        if paketle:
            pubspec = pubspec.replace("publish_to: none\n", "", 1)
        _yaz(yol, pubspec)


def paketle(cikti: str, dil: str, yaz=print) -> bool:
    """Yayına hazır dosyalar: Python wheel (dist/), npm .tgz; Dart'ta pub'un yayın denetimi.
    Hiçbir şey yayımlanmaz."""
    import subprocess
    try:
        from .. import platform_katmani
        from ..tyd_exe import sdk_bul
    except ImportError:
        import platform_katmani  # type: ignore
        from tyd_exe import sdk_bul  # type: ignore

    def calistir(komut):
        try:
            r = subprocess.run(komut, cwd=cikti, capture_output=True, encoding="utf-8", errors="replace",
                               timeout=600, **platform_katmani.gizli_surec_ayarlari())
        except (OSError, subprocess.TimeoutExpired) as e:
            return 1, str(e)
        return r.returncode, r.stdout + r.stderr

    if dil == "python":
        python = platform_katmani.kullanici_python_bul()
        if not python:
            yaz("[HATA] Python bulunamadı; wheel yapılamadı.")
            return False
        dist = os.path.join(cikti, "dist")
        kod, cikis = calistir([python, "-m", "pip", "wheel", "--no-deps", "--no-build-isolation", "-w", dist, "."])
        if kod != 0:                                   # setuptools yoksa yalıtılmış ortamda dene
            kod, cikis = calistir([python, "-m", "pip", "wheel", "--no-deps", "-w", dist, "."])
        if kod != 0:
            yaz("[HATA] Wheel yapılamadı:\n" + cikis[-1500:])
            return False
        for d in sorted(os.listdir(dist)):
            yaz(f"  [PAKET] {os.path.join(dist, d)}")
        yaz("  Yayımlamak için (PyPI hesabınla): python -m twine upload dist/*")
        return True
    if dil == "javascript":
        npm = sdk_bul("npm")
        if not npm:
            yaz("[HATA] npm bulunamadı (Node.js kurulu mu?); .tgz yapılamadı.")
            return False
        kod, cikis = calistir([npm, "pack"])
        if kod != 0:
            yaz("[HATA] npm pack başarısız:\n" + cikis[-1500:])
            return False
        tgz = [d for d in os.listdir(cikti) if d.endswith(".tgz")]
        for d in tgz:
            yaz(f"  [PAKET] {os.path.join(cikti, d)}")
        yaz("  Yayımlamak için (npm hesabınla): npm publish " + (tgz[0] if tgz else ""))
        return True
    dart = sdk_bul("dart")
    if not dart:
        yaz("[HATA] Dart SDK bulunamadı; pub denetimi yapılamadı.")
        return False
    kod, cikis = calistir([dart, "pub", "publish", "--dry-run"])
    sorunlar = [s.strip() for s in cikis.splitlines() if s.strip().startswith("*")]
    if kod != 0:
        yaz("[HATA] pub.dev denetimi geçmedi:")
        for s in sorunlar or [cikis[-1500:]]:
            yaz("  " + s)
        if any("LICENSE" in s for s in sorunlar):
            yaz("  LICENSE için: --lisans MIT --yazar \"Adın\"")
        return False
    yaz("  [PAKET] pub.dev denetimi geçti" + (f" ({len(sorunlar)} öneri)" if sorunlar else "") + ".")
    for s in sorunlar:
        yaz("  " + s)
    yaz("  Yayımlamak için (pub.dev hesabınla): dart pub publish")
    return True


def disa_aktar(yol: str, dil: str, cikti: Optional[str] = None, ad: Optional[str] = None,
               surum: str = "0.1.0", lisans: Optional[str] = None, yazar: Optional[str] = None,
               adres: Optional[str] = None, yayina_hazir: bool = False) -> str:
    dil = DILLER.get((dil or "").lower())
    if dil is None:
        raise DisaAktarHatasi("Dil python, javascript ya da dart olmalı.")
    if not re.fullmatch(r"\d+\.\d+\.\d+([-+][0-9A-Za-z.-]+)?", surum):
        raise DisaAktarHatasi(f"Sürüm 1.2.3 biçiminde olmalı; \"{surum}\" uymuyor.")
    agac, bilgi, uyeler, kod = kitapligi_hazirla(yol, dil)
    ad = ad or os.path.splitext(os.path.basename(yol))[0]
    ek = {"python": "_python", "javascript": "_npm", "dart": "_dart"}[dil]
    cikti = cikti or os.path.join(os.path.dirname(os.path.abspath(yol)), paket_adi(ad) + ek)
    if lisans and lisans.upper() != "MIT":
        raise DisaAktarHatasi("Şimdilik yalnızca MIT lisansı kendiliğinden yazılır; başka bir lisans "
                              "için LICENSE dosyasını pakete kendin ekle.")
    if adres and not re.match(r"https?://", adres):
        raise DisaAktarHatasi(f"Adres https:// ile başlamalı; \"{adres}\" uymuyor.")
    yap = {"python": python_paketi, "javascript": js_paketi, "dart": dart_paketi}[dil]
    yap(yol, cikti, ad, surum, agac, bilgi, uyeler, kod)
    _yayin_bilgileri(cikti, dil, surum, lisans, yazar, adres, yayina_hazir)
    return os.path.abspath(cikti)


def disa_aktar_komutu(argv, yaz=print) -> int:
    argv = list(argv)
    if not argv or argv[0] in ("--yardim", "--yardım", "-h"):
        yaz("Kullanım: turkod dışa_aktar <kitaplık.tyd> --dil python|javascript|dart")
        yaz("                            [--çıktı KLASÖR] [--ad AD] [--sürüm 0.1.0]")
        yaz("                            [--lisans MIT] [--yazar AD] [--adres https://...] [--paketle]")
        yaz("  TYD kitaplığını Python, npm (JavaScript) ya da Dart paketine dönüştürür.")
        yaz("  --paketle: yayına hazır dosyaları da yapar (wheel, .tgz, pub denetimi); yayımlamaz.")
        return 0 if argv else 1
    dosya, ayar, i = argv[0], {}, 1
    secenekler = {"--dil": "dil", "--çıktı": "cikti", "--cikti": "cikti", "--ad": "ad",
                  "--sürüm": "surum", "--surum": "surum", "--lisans": "lisans", "--yazar": "yazar",
                  "--adres": "adres"}
    while i < len(argv):
        if argv[i] == "--paketle":
            ayar["paketle"] = True
            i += 1
            continue
        s = secenekler.get(argv[i])
        if s and i + 1 < len(argv):
            ayar[s] = argv[i + 1]
            i += 2
        else:
            yaz(f"[HATA] Anlaşılmayan seçenek: {argv[i]}")
            return 1
    if "dil" not in ayar:
        yaz("[HATA] Hangi dile? --dil python, --dil javascript ya da --dil dart yazın.")
        return 1
    try:
        klasor = disa_aktar(dosya, ayar["dil"], ayar.get("cikti"), ayar.get("ad"),
                            ayar.get("surum", "0.1.0"), ayar.get("lisans"), ayar.get("yazar"),
                            ayar.get("adres"), bool(ayar.get("paketle")))
    except DisaAktarHatasi as e:
        yaz(f"[HATA] {e}")
        return 1
    except OSError as e:
        yaz(f"[HATA] Paket yazılamadı: {e}")
        return 1
    dil = DILLER[ayar["dil"].lower()]
    yaz(f"[DIŞA AKTAR] {klasor}")
    adi = os.path.basename(klasor)
    yaz("  Kurmak için: " + {"python": f"pip install ./{adi}",
                             "javascript": f"npm install ./{adi}",
                             "dart": f"pubspec.yaml'a yol bağımlılığı olarak ekleyin ({adi})"}[dil])
    if ayar.get("paketle"):
        return 0 if paketle(klasor, dil, yaz) else 1
    return 0
