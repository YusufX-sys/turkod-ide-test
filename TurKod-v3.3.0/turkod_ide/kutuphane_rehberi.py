"""Kütüphane Rehberi: TürKod'un tanıdığı bütün kütüphanelerin ayrıntılı açıklaması.

Metinler kutuphane_aciklamalari.py içindedir. Bu modül onları TürKod'un
çeviri tablolarıyla (converter.MODUL_CEVIRILERI / MODUL_METOTLARI) birleştirir:
her kütüphanenin Türkçe içe aktarma adları, bütün üye çevirileri ve örnek kodun
TürKod hâli buradan gelir. Arayüz (Öğren → Kütüphane Rehberi) iki komut kullanır:
"kutuphane_listesi" ve "kutuphane_ayrintisi".
"""

import ast
import builtins
import io
import keyword
import re
import tokenize
import warnings

try:
    from .converter import (MODUL_CEVIRILERI, MODUL_METOTLARI, python_kodu_turkceye_cevir,
                            turkce_kodu_donustur)
    from .dictionary import TERS_SOZLUK
    from .kutuphane_aciklamalari import ACIKLAMALAR, NESNE_METOTLARI
except ImportError:  # pragma: no cover - paket dışı çalıştırma
    from converter import (MODUL_CEVIRILERI, MODUL_METOTLARI, python_kodu_turkceye_cevir,
                           turkce_kodu_donustur)
    from dictionary import TERS_SOZLUK
    from kutuphane_aciklamalari import ACIKLAMALAR, NESNE_METOTLARI

KATEGORI_SIRASI = [
    "Temel araçlar", "Matematik ve bilim", "Dosya ve sistem",
    "Metin ve veri biçimleri", "Veri bilimi", "Yapay zekâ", "Grafik ve çizim",
    "Oyun", "Arayüz", "Görüntü işleme", "Ağ ve web", "Ofis belgeleri",
    "Eşzamanlılık", "Test ve hata ayıklama", "Güvenlik",
]

# Aynı Python modülüne giden ikinci kopya (fitz = pymupdf) ve iç modüller
# rehberde ayrı kart almaz. pgzero, Pygame Zero'nun iç paketidir; çocuklar
# pgzrun (kolay_oyun) kartını görür.
_GIZLI = {"fitz", "_tkinter", "pgzero"}


def _ascii_mi(ad):
    return all(ord(h) < 128 for h in ad)


def _turkce_adlar(py):
    """Python modülüne giden TürKod adları: kütüphanenin asıl Türkçe adı
    (turkce_ad) en başta, Python'daki adı en sonda. Türkçe harfli bir eşi
    olan ASCII takma adlar (veri_tablolari) atlanır."""
    adlar = [t for t, p in MODUL_CEVIRILERI.items() if p == py]
    turkce = [a for a in adlar if not _ascii_mi(a)]
    sonuc = []
    for a in adlar:
        if _ascii_mi(a) and a != py and turkce and any(
                _katla(t) == a for t in turkce):
            continue
        sonuc.append(a)
    asil = ACIKLAMALAR.get(py, {}).get("turkce_ad")
    if asil in sonuc:
        sonuc.remove(asil)
        sonuc.insert(0, asil)
    if py in sonuc and len(sonuc) > 1:
        sonuc.remove(py)
        sonuc.append(py)
    return sonuc


def turkce_ad(py):
    """Kütüphanenin asıl Türkçe adı (içe_aktar ve pip yükle için)."""
    return (ACIKLAMALAR.get(py, {}).get("turkce_ad")
            or (_turkce_adlar(py) or [py])[0])


_KATLA = str.maketrans("çğıöşüÇĞİÖŞÜâÂîÎûÛ", "cgiosuCGIOSUaAiIuU")


def _katla(ad):
    return ad.translate(_KATLA)


def _uye_tablosu(py):
    """[(türkçe, python)] — modülün bütün üye çevirileri, ASCII takma adlar ve
    aynı Python adına giden eski adlar ayıklanmış olarak."""
    tablo = {}
    for t in _turkce_adlar(py):
        tablo = MODUL_METOTLARI.get(t) or tablo
        if tablo:
            break
    goruldu = set()
    cift = []
    for tr, p in tablo.items():
        # Türkçesi Python adıyla aynı olanlar (satrançtaki A1 kareleri) çeviri
        # değildir; aynı Python adına giden ikinci ad ise takma addır (ters
        # çeviride ilk yazılan kazanır).
        if tr == p or p in goruldu:
            continue
        goruldu.add(p)
        cift.append((tr, p))
    cift.sort(key=lambda c: c[1].lower())
    return cift


def _metot_tablosu(py):
    cift = []
    for p in NESNE_METOTLARI.get(py, ()):
        tr = TERS_SOZLUK.get(p)
        if isinstance(tr, str) and tr.isidentifier() and tr != p:
            cift.append((tr, p))
    return cift


def _moduller():
    sira = []
    for py in dict.fromkeys(MODUL_CEVIRILERI.values()):
        if py not in _GIZLI:
            sira.append(py)
    for py in ACIKLAMALAR:
        if py not in sira:
            sira.append(py)
    return sira


_ICE_AKTARMA_ONBELLEK = {}


def _ice_aktarma_adi(py):
    """Ters çevirinin "import <py>" satırında modüle verdiği ad (code -> kod)."""
    if py not in _ICE_AKTARMA_ONBELLEK:
        ad = None
        try:
            tr = python_kodu_turkceye_cevir(f"import {py}\n").strip()
            m = re.fullmatch(r"içe_aktar\s+([^\s.]+)", tr)
            if m and m.group(1) != py and turkce_kodu_donustur(tr).strip() == f"import {py}":
                ad = m.group(1)
        except Exception:
            ad = None
        _ICE_AKTARMA_ONBELLEK[py] = ad
    return _ICE_AKTARMA_ONBELLEK[py]


def _ice_aktarilan_moduller(python_kodu):
    """Örneğin içe aktardığı, rehberde kartı olan modüller (cv2 örneğindeki
    numpy gibi): hepsinin adı kendi Türkçe adına çevrilir."""
    try:
        agac = ast.parse(python_kodu)
    except SyntaxError:
        return []
    bilinen = set(_moduller())
    sonuc = []
    for d in ast.walk(agac):
        adlar = []
        if isinstance(d, ast.Import):
            adlar = [a.name for a in d.names]
        elif isinstance(d, ast.ImportFrom) and d.module and not d.level:
            adlar = [d.module]
        for ad in adlar:
            parcalar = ad.split(".")
            for i in range(len(parcalar), 0, -1):
                aday = ".".join(parcalar[:i])
                if aday in bilinen:
                    if aday not in sonuc:
                        sonuc.append(aday)
                    break
    return sonuc


def _turkce_modul_adiyla(kod, py):
    """Ters çevirinin seçtiği modül adını (içe_aktar chess) kütüphanenin
    Türkçe adıyla (içe_aktar satranç) değiştirir. Yalnızca ad belirteçleri
    değişir; metinler, yorumlar ve öznitelikler (x.chess) olduğu gibi kalır."""
    yeni = turkce_ad(py)
    if not kod or not yeni:
        return kod
    eskiler = [a for a in _turkce_adlar(py) if a != yeni]
    noktali = [a for a in eskiler if "." in a]
    for a in noktali:
        kod = re.sub(rf"(?<![\w.]){re.escape(a)}(?![\w])", yeni, kod)
    tekil = {a for a in eskiler if "." not in a}
    # Düz sözlük modül adını bazen başka bir kelimeye çevirir ("import code"
    # -> "içe_aktar kod"); kullanım ise modül tablosundan gelir
    # (etkileşimli_kod.komut_derle). Bu ad yalnızca içe aktarma satırında
    # değişir, çünkü aynı kelime kullanıcının değişkeni de olabilir.
    yalniz_ice = _ice_aktarma_adi(py)
    if yalniz_ice == yeni:
        yalniz_ice = None
    if not tekil and not yalniz_ice:
        return kod
    try:
        belirtecler = list(tokenize.generate_tokens(io.StringIO(kod).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return kod
    satirlar = kod.splitlines(keepends=True)
    anlamli = [b for b in belirtecler if b.type not in (tokenize.NL, tokenize.COMMENT)]
    degisim = []
    for i, b in enumerate(anlamli):
        if b.type != tokenize.NAME:
            continue
        onceki = anlamli[i - 1].string if i else ""
        sonraki = anlamli[i + 1].string if i + 1 < len(anlamli) else ""
        if b.string == yalniz_ice and sonraki != "." and (
                onceki in ("içe_aktar", "import")
                or (onceki in ("den", "from") and sonraki in ("içe_aktar", "import"))):
            degisim.append(b)
            continue
        if b.string not in tekil:
            continue
        if onceki == ".":
            continue  # x.chess: öznitelik
        if sonraki == "." and onceki in ("içe_aktar", "den", "import", "from"):
            # içe_aktar matplotlib.pyplot: kendi adı olan alt modülün yolu
            # olduğu gibi kalır; "den sqlalchemy.orm içe_aktar ..." ise
            # "den veritabanı_araçları.orm içe_aktar ..." olur.
            yol = [b.string]
            j = i + 1
            while (j + 1 < len(anlamli) and anlamli[j].string == "."
                   and anlamli[j + 1].type == tokenize.NAME):
                yol.append(anlamli[j + 1].string)
                j += 2
            if any(".".join(yol[:k]) in MODUL_CEVIRILERI for k in range(2, len(yol) + 1)):
                continue
        degisim.append(b)
    for b in reversed(degisim):
        (sat, sut), (_, son) = b.start, b.end
        s = satirlar[sat - 1]
        satirlar[sat - 1] = s[:sut] + yeni + s[son:]
    return "".join(satirlar)


_KOD_PARCASI = re.compile(r"`([^`\n]+)`")
_ACIKLAMA_ONBELLEK = {}


def _ice_aktarma_baglami(py):
    """Kütüphanenin örneğindeki içe aktarma satırları ("from torch import
    nn", "import pandas as pd"): açıklamadaki `nn.Linear`, `pd.read_csv`
    gibi takma adlı parçalar bu bağlamla çevrilir."""
    satirlar = []
    for satir in (ACIKLAMALAR.get(py, {}).get("ornek") or "").splitlines():
        if re.match(r"(?:import|from)\s", satir):
            satirlar.append(satir)
    return satirlar


def _serbest_adlar(parca, baglam):
    """Parçada tanımı olmayan adlar (`print(tahta)` -> tahta): açıklamada
    bunlar okuyucunun kendi değişkenleridir; çeviride kullanıcı tanımı gibi
    korunmaları için bağlama "ad = None" olarak eklenir."""
    agac = ast.parse(parca)
    baglam_agaci = ast.parse("\n".join(baglam)) if baglam else None
    bilinen = set(dir(builtins))
    if baglam_agaci is not None:
        for d in ast.walk(baglam_agaci):
            if isinstance(d, (ast.Import, ast.ImportFrom)):
                bilinen.update((a.asname or a.name).split(".")[0] for a in d.names)
    bilinen.update(MODUL_CEVIRILERI.values())
    return sorted({d.id for d in ast.walk(agac)
                   if isinstance(d, ast.Name) and d.id not in bilinen})


_UYE_ONBELLEK = {}


def _modul_uyeleri(py):
    """Kütüphanenin üyeleri: Python adı -> (içe aktarılacağı modül, alt
    modül mü). Açıklamadaki tek başına `sleep(1)`, `KMeans(...)`,
    `keras.Sequential` gibi parçalar "from time import sleep", "from
    sklearn.cluster import KMeans", "from tensorflow import keras" yazılmış
    gibi çevrilir. Aynı ad birden çok alt modülde varsa en kısa yol seçilir."""
    if py not in _UYE_ONBELLEK:
        tablo = {}
        tam_adlar = {p for _, p in _uye_tablosu(py)}
        for p in sorted(tam_adlar, key=lambda x: (x.count("."), x)):
            on, _, ad = p.rpartition(".")
            if not ad.isidentifier() or ad in tablo:
                continue
            alt_mi = any(t.startswith(p + ".") for t in tam_adlar)
            tablo[ad] = (f"{py}.{on}" if on else py, alt_mi)
        _UYE_ONBELLEK[py] = tablo
    return _UYE_ONBELLEK[py]


def _ciplak_kullanim(parca, ad):
    """Ad parçada yalnızca kendi başına ya da çağrı olarak mı geçiyor
    (`sleep(1)`, `perf_counter`)? `t.shape` gibi bir nesnenin özniteliğine
    erişiliyorsa ad okuyucunun değişkenidir (torch.t işlevi değil)."""
    if len(ad) < 3:
        return False
    agac = ast.parse(parca)
    nesneler = {id(d.value) for d in ast.walk(agac) if isinstance(d, ast.Attribute)}
    return not any(isinstance(d, ast.Name) and d.id == ad and id(d) in nesneler
                   for d in ast.walk(agac))


_GELENEKSEL_TAKMA_ADLAR = {
    "np": "numpy", "pd": "pandas", "plt": "matplotlib.pyplot",
    "go": "plotly.graph_objects", "px": "plotly.express", "tf": "tensorflow",
    "nn": "torch.nn", "pl": "polars", "pa": "pyarrow", "pq": "pyarrow.parquet",
    "pc": "pyarrow.compute", "sns": "seaborn", "st": "streamlit",
    "ctk": "customtkinter", "tk": "tkinter", "ttk": "tkinter.ttk",
    "EC": "selenium.webdriver.support.expected_conditions",
    "dpg": "dearpygui.dearpygui", "ft": "flet", "sp": "sympy",
}


def _serbest_ad_baglami(py, parca, ad):
    """Parçada tanımsız bir adın bağlam satırı: kütüphanenin üyesiyse içe
    aktarma ("from sklearn.cluster import KMeans"), değilse "ad = None"
    (okuyucunun kendi değişkeni)."""
    takma = _GELENEKSEL_TAKMA_ADLAR.get(ad)
    if takma and takma.split(".")[0] in MODUL_CEVIRILERI.values():
        # `go.Figure()`, `np.array(...)`: herkesin kullandığı takma adlar.
        return f"import {takma} as {ad}"
    if "." not in py and len(ad) >= 3:
        bilgi = _modul_uyeleri(py).get(ad)
        # Alt modül (`keras.Sequential`) öznitelikle kullanılabilir; işlev ya
        # da sınıf ise yalnızca kendi başına / çağrı olarak (t.shape'teki t
        # torch.t değildir).
        if bilgi and (bilgi[1] or _ciplak_kullanim(parca, ad)):
            return f"from {bilgi[0]} import {ad}"
    return f"{ad} = None"


def _tek_parca_cevir(baglam, parca, py):
    """(baglam + parça)yı çevirir; parçanın TürKod hâlini ya da None döner."""
    ekler = [_serbest_ad_baglami(py, parca, ad) for ad in _serbest_adlar(parca, baglam)]
    baglam = baglam + ekler
    kaynak = "\n".join(baglam + [parca])
    asil = ast.dump(ast.parse(kaynak))
    tr = python_kodu_turkceye_cevir(kaynak).strip("\n")
    if "\x00" in tr:
        return None
    tr = _turkce_modul_adiyla(tr, py)
    satirlar = tr.split("\n")
    if len(satirlar) != len(baglam) + 1:
        return None
    # Geri çevrilince aynı Python kodu çıkmıyorsa (bağlamsız parçada ad
    # karışabilir) yanlış bir şey öğretmemek için Python hâli kalır.
    if ast.dump(ast.parse(turkce_kodu_donustur(tr))) != asil:
        return None
    return satirlar[-1].strip()


def _kod_parcasini_cevir(parca, py):
    """Açıklamadaki `chess.Board()` gibi bir kod parçasının TürKod hâli
    (`satranç.Tahta()`). Python olarak ayrıştırılamayan parçalar (`pip
    install x`, `"e4"` gibi yazılar, dosya adları) olduğu gibi kalır."""
    # Açıklamadaki `\d+` gibi düzenli ifade parçaları ayrıştırılırken
    # SyntaxWarning basılıp arka uç günlüğünü kirletmesin.
    if keyword.iskeyword(parca) or parca in ("match", "case"):
        # `for`, `async` gibi tek anahtar kelimeler: ayrıştırılamazlar.
        return _ANAHTAR_KELIMELER.get(parca, parca)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        baglam = _ice_aktarma_baglami(py)
        try:
            ast.parse(parca)
            ayristi = True
        except (SyntaxError, ValueError):
            ayristi = False
        # `self.assertEqual(a, b)`: kalıtılan yöntem; bir nesnenin yöntemi
        # gibi çevrilir, "self" de "kendisi" olur.
        if parca.startswith("self.") and len(parca) > 5:
            ic = _kod_parcasini_cevir("_n_." + parca[5:], py)
            if ic.startswith("_n_.") and ic != "_n_." + parca[5:]:
                return _ANAHTAR_KELIMELER.get("self", "kendisi") + "." + ic[4:]
        adaylar = []
        if ayristi:
            for denenen in ((baglam, []) if baglam else ([],)):
                try:
                    tr = _tek_parca_cevir(denenen, parca, py)
                except Exception:
                    tr = None
                if tr and tr != parca:
                    adaylar.append(tr)
                    break
        # Tek başına yöntem ya da parametre adı: `put(öğe)`, `get()`,
        # `timeout=`. Bir nesnenin yöntemi / bir çağrının parametresi gibi
        # çevrilir (x.put(öğe) -> x.koy(öğe)), sonra sargı atılır.
        for sargi, desen in _SARGILAR:
            if not desen.fullmatch(parca):
                continue
            kaynak = sargi.format(parca)
            try:
                ast.parse(kaynak)
            except (SyntaxError, ValueError):
                continue
            for denenen in ((baglam, []) if baglam else ([],)):
                try:
                    tr = _tek_parca_cevir(denenen, kaynak, py)
                except Exception:
                    tr = None
                if not tr:
                    continue
                ic = _sargi_ac(sargi, tr)
                if ic and ic != parca:
                    adaylar.append(ic)
                    break
    if not adaylar:
        return parca
    # `animate(k, pos=...)` doğrudan çevrilince yalnızca parametre
    # Türkçeleşir; yöntem gibi çevrilince adı da: en çok adı çeviren seçilir.
    asil_adlar = _ad_belirtecleri(parca)
    return max(adaylar, key=lambda a: len(_ad_belirtecleri(a) - asil_adlar))


def _ad_belirtecleri(kod):
    try:
        return {b.string for b in tokenize.generate_tokens(io.StringIO(kod).readline)
                if b.type == tokenize.NAME}
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return set()


_KIMLIK = r"[^\W\d]\w*"
_SARGILAR = (
    # x.yöntem(...) / x.öznitelik
    ("_n_.{}", re.compile(rf"{_KIMLIK}\(.*\)(?:\.{_KIMLIK}(?:\(.*\))?)*")),
    # parametre: `timeout=` ya da `timeout=5`
    ("_f_({}0)", re.compile(rf"{_KIMLIK}=")),
    ("_f_({})", re.compile(rf"{_KIMLIK}=[^=].*")),
)


def _sargi_ac(sargi, tr):
    if sargi.startswith("_n_."):
        return tr[4:] if tr.startswith("_n_.") else None
    if not (tr.startswith("_f_(") and tr.endswith(")")):
        return None
    ic = tr[4:-1]
    if sargi.endswith("0)"):
        return ic[:-1] if ic.endswith("=0") else None
    return ic


def _anahtar_kelimeler():
    tablo = {}
    for k in list(keyword.kwlist) + ["match", "case"]:
        tr = TERS_SOZLUK.get(k)
        if isinstance(tr, str) and tr.isidentifier() and tr != k:
            tablo[k] = tr
    return tablo


_ANAHTAR_KELIMELER = _anahtar_kelimeler()


def _yorumlardaki_kodu_cevir(tr, py):
    """Örnekteki "# code.interact(local=locals())" gibi kod içeren yorumları
    da çevirir. Yalnızca Python olarak ayrıştırılabilen ve çağrı, öznitelik
    ya da atama içeren yorumlar değişir; düz Türkçe yorumlar olduğu gibi kalır."""
    try:
        belirtecler = list(tokenize.generate_tokens(io.StringIO(tr).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return tr
    satirlar = tr.splitlines(keepends=True)
    for b in reversed(belirtecler):
        if b.type != tokenize.COMMENT:
            continue
        m = re.match(r"#(\s*)(.*?)(\s*)$", b.string)
        bosluk, icerik, son_bosluk = m.groups()
        if not icerik or not any(c in icerik for c in "(.="):
            continue
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            try:
                ast.parse(icerik)
            except (SyntaxError, ValueError):
                continue
        yeni = _kod_parcasini_cevir(icerik, py)
        if yeni == icerik:
            continue
        (sat, sut), (_, son) = b.start, b.end
        s = satirlar[sat - 1]
        satirlar[sat - 1] = s[:sut] + "#" + bosluk + yeni + son_bosluk + s[son:]
    return "".join(satirlar)


def _aciklamayi_turkcelestir(metin, py):
    """Açıklamadaki ters tırnaklı kod parçalarını TürKod'a çevirir."""
    if not metin:
        return metin
    anahtar = (py, metin)
    if anahtar not in _ACIKLAMA_ONBELLEK:
        _ACIKLAMA_ONBELLEK[anahtar] = _KOD_PARCASI.sub(
            lambda m: "`" + _kod_parcasini_cevir(m.group(1), py) + "`", metin)
    return _ACIKLAMA_ONBELLEK[anahtar]


def kutuphane_listesi():
    ogeler = []
    for py in _moduller():
        bilgi = ACIKLAMALAR.get(py, {})
        ogeler.append({
            "py": py,
            "ad": bilgi.get("ad") or py,
            "turkce_ad": turkce_ad(py),
            "kategori": bilgi.get("kategori") or "Temel araçlar",
            "standart": bool(bilgi.get("standart", False)),
            "pip_adi": bilgi.get("pip_adi"),
            "ozet": bilgi.get("ozet", ""),
            "turkce_adlar": _turkce_adlar(py),
            "ceviri_sayisi": len(_uye_tablosu(py)) + len(_metot_tablosu(py)),
        })
    sira = {k: i for i, k in enumerate(KATEGORI_SIRASI)}
    ogeler.sort(key=lambda o: (sira.get(o["kategori"], 99), o["ad"].lower()))
    return {"ok": True, "kutuphaneler": ogeler, "kategoriler": KATEGORI_SIRASI}


def kutuphane_ayrintisi(py):
    py = str(py or "")
    if py not in _moduller():
        return {"ok": False, "hata": f"'{py}' adlı bir kütüphane rehberde yok."}
    bilgi = ACIKLAMALAR.get(py, {})
    ornek = bilgi.get("ornek", "")
    try:
        ornek_turkod = python_kodu_turkceye_cevir(ornek) if ornek else ""
        for diger in _ice_aktarilan_moduller(ornek):
            if diger != py:
                ornek_turkod = _turkce_modul_adiyla(ornek_turkod, diger)
        ornek_turkod = _turkce_modul_adiyla(ornek_turkod, py)
        ornek_turkod = _yorumlardaki_kodu_cevir(ornek_turkod, py)
    except Exception:
        ornek_turkod = ""
    turkce = _turkce_adlar(py)
    pip_adi = bilgi.get("pip_adi")
    return {
        "ok": True,
        "py": py,
        "ad": bilgi.get("ad") or py,
        "turkce_ad": turkce_ad(py),
        "kategori": bilgi.get("kategori") or "Temel araçlar",
        "standart": bool(bilgi.get("standart", False)),
        "pip_adi": pip_adi,
        # "pip yükle" Türkçe adı tanır (pip_tr.paket_adini_cevir).
        "kurulum": (None if bilgi.get("standart") or not pip_adi
                    else f"pip yükle {turkce_ad(py)}"),
        "ozet": bilgi.get("ozet", ""),
        "aciklama": bilgi.get("aciklama", ""),
        "aciklama_turkod": _aciklamayi_turkcelestir(bilgi.get("aciklama", ""), py),
        "ornek_python": ornek,
        "ornek_turkod": ornek_turkod,
        "turkce_adlar": turkce,
        "uyeler": [list(c) for c in _uye_tablosu(py)],
        "metotlar": [list(c) for c in _metot_tablosu(py)],
    }
