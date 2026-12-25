"""Köprüyü kendiliğinden çıkarır (turkod köprü python <modül> | dts <dosya> | c <başlık.h>).

Python: modül `inspect` ile incelenir; imzalar ve tür ipuçları TYD türlerine çevrilir.
TypeScript: `.d.ts` bildirimleri (export function / const / class / interface) okunur.
C: başlık dosyasındaki işlev bildirimleri ve `extern` değişkenler okunur (C, C++, Rust, Go ...
kitaplıklarının C ile dışa açtığı işlevler); köprüye `c "kitaplık"` yazılır.
Java / .NET: sınıflar JPype / pythonnet ile yansıtılarak (reflection) okunur; bir sınıf adı ya
da bir .jar / .dll dosyası verilir.
Rust, Zig, Go, Swift: kaynak dosyalardaki C ile dışa açılan işlevler (`#[no_mangle] extern "C"`,
`export fn`, `//export`, `@_cdecl`) okunur; köprü C kapısına (`c "kitaplık"`) bağlanır.
Türkçe adlar önce TürKod'un kitaplık tablolarından, sonra kopru_sozluk.py'deki sözcüklerden
bulunur; çevrilemeyen ad olduğu gibi kalır ve dosyada "-- Türkçesi yok" diye işaretlenir.
Üretilen dosya elle düzeltilebilir; köprü biçimi: kopru.py.
"""
import importlib
import inspect
import os
import re
import types
from typing import Dict, List, Optional, Tuple

from . import kopru_sozluk as S
from .kopru import TEMEL_TURLER

def _soru_eki(sozcuk: str) -> str:
    for c in reversed(sozcuk):
        if c in "aı":
            return "mı"
        if c in "ei":
            return "mi"
        if c in "ou":
            return "mu"
        if c in "öü":
            return "mü"
    return "mi"


def sozcuklere_bol(ad: str) -> List[str]:
    ad = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", ad)
    ad = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", ad)
    return [p.lower() for p in ad.split("_") if p]


def _ad_cevir(sozcuk: str) -> Optional[str]:
    """Ad sözcüğü; çoğul İngilizce ad (cities, boxes) Türkçe çoğul eki alır."""
    if sozcuk in S.ADLAR:
        return S.ADLAR[sozcuk]
    for tekil in ((sozcuk[:-3] + "y") if sozcuk.endswith("ies") else None,
                  sozcuk[:-2] if sozcuk.endswith("es") else None,
                  sozcuk[:-1] if sozcuk.endswith("s") else None):
        tr = S.ADLAR.get(tekil) if tekil else None
        if tr and "_" not in tr:
            sesli = [c for c in tr if c in "aıoueiöü"]
            return tr + ("lar" if sesli and sesli[-1] in "aıou" else "ler")
    return None


_SESLI = "aıoueiöü"


def _son_sesli(sozcuk: str) -> Optional[str]:
    return next((c for c in reversed(sozcuk) if c in _SESLI), None)


def _yonelme(sozcuk: str) -> Optional[str]:
    """-e hâli (listeye, yazıya, ada). Sonu k/p/t/ç ile biten sözcükler yumuşayabildiği için
    (kimlik → kimliğe) çevrilmez: yanlış ek, İngilizce addan kötüdür."""
    s = _son_sesli(sozcuk)
    if s is None or sozcuk[-1] in "kptç":
        return None
    ek = "a" if s in "aıou" else "e"
    return sozcuk + ("y" + ek if sozcuk[-1] in _SESLI else ek)


def _ayrilma(sozcuk: str) -> Optional[str]:
    """-den hâli (jsondan, metinden, listeden)."""
    s = _son_sesli(sozcuk)
    if s is None:
        return None
    sert = sozcuk[-1] in "çfhkpsşt"
    return sozcuk + ("t" if sert else "d") + ("an" if s in "aıou" else "en")


def _adlar(parcalar: List[str]) -> Optional[List[str]]:
    sonuc = [_ad_cevir(p) for p in parcalar]
    return None if not sonuc or None in sonuc else sonuc


def _edatli(parcalar: List[str], fiil_olabilir: bool) -> Optional[str]:
    """Edatlı kalıplar: toArray → diziye, fromJson → jsondan, sortByName → ada_göre_sırala."""
    if parcalar[0] == "to" and len(parcalar) > 1:
        a = _adlar(parcalar[1:])
        son = _yonelme(a[-1]) if a else None
        return "_".join(a[:-1] + [son]) if son else None
    if parcalar[0] == "from" and len(parcalar) > 1:
        a = _adlar(parcalar[1:])
        son = _ayrilma(a[-1]) if a else None
        return "_".join(a[:-1] + [son]) if son else None
    if fiil_olabilir and parcalar[0] in S.FIILLER and parcalar.count("by") == 1:
        i = parcalar.index("by")
        once, sonra = _adlar(parcalar[1:i]) if i > 1 else [], _adlar(parcalar[i + 1:])
        son = _yonelme(sonra[-1]) if sonra else None
        if once is None or not son:
            return None
        return "_".join(sonra[:-1] + [son, "göre"] + once + [S.FIILLER[parcalar[0]]])
    return None


def sozlukle_cevir(ad: str, fiil_olabilir: bool = True) -> Optional[str]:
    """Sözcük sözcük çeviri; bir sözcük bile bilinmiyorsa None."""
    if ad.lower() in S.KALIPLAR:
        return S.KALIPLAR[ad.lower()]
    parcalar = sozcuklere_bol(ad)
    if any(p.isdigit() for p in parcalar):
        return None
    if parcalar and any(p in S.EDATLAR for p in parcalar):
        return _edatli(parcalar, fiil_olabilir)
    if not parcalar:
        return None
    if parcalar[0] in ("is", "has") and len(parcalar) > 1:
        govde = [_ad_cevir(p) for p in parcalar[1:]]
        if None in govde:
            return None
        if parcalar[0] == "has":
            return "_".join(govde) + "_var_mı"
        return "_".join(govde) + "_" + _soru_eki(govde[-1])
    if len(parcalar) == 1:
        # Komutun adı fiil olabilir (start → başlat, map → eşle); değer ve tür adı addır.
        if fiil_olabilir and parcalar[0] in S.FIILLER:
            return S.FIILLER[parcalar[0]]
        return _ad_cevir(parcalar[0])
    if fiil_olabilir and parcalar[0] in S.FIILLER:
        geri = [_ad_cevir(p) for p in parcalar[1:]]
        if None in geri:
            return None
        return "_".join(geri + [S.FIILLER[parcalar[0]]])
    hepsi = [_ad_cevir(p) for p in parcalar]
    return None if None in hepsi else "_".join(hepsi)


def _buyuk_bas(ad: str) -> str:
    """Tür adı büyük harfle başlar (Türkçe: i → İ, ı → I)."""
    ilk = {"i": "İ", "ı": "I"}.get(ad[:1], ad[:1].upper())
    return ilk + ad[1:]


def _gecerli_ad(ad: Optional[str]) -> bool:
    return bool(ad) and re.fullmatch(r"[^\W\d]\w*", ad) is not None


def _gecerli_yap(ad: str) -> str:
    """Çevrilemeyen yabancı adı TYD'de geçerli ada çevirir ($ZodType → ZodType, 2d → a_2d)."""
    if _gecerli_ad(ad):
        return ad
    temiz = re.sub(r"\W", "", ad)
    return temiz if _gecerli_ad(temiz) else "a_" + (temiz or "ad")


class _Adlandirici:
    """Bir köprüdeki Türkçe adları dağıtır (aynı ad iki kez verilmez)."""

    def __init__(self, tablo: Optional[Dict[str, str]] = None):
        self.tablo = tablo or {}
        self.kullanilan: Dict[str, set] = {}

    def ad(self, yabanci: str, kapsam: str = "", fiil_olabilir=True) -> Tuple[str, bool]:
        """(Türkçe ad, çevrildi mi)."""
        kume = self.kullanilan.setdefault(kapsam, set())
        aday = self.tablo.get(yabanci) if not kapsam.startswith("girdi:") else None
        if not _gecerli_ad(aday):
            aday = sozlukle_cevir(yabanci, fiil_olabilir)
        if not _gecerli_ad(aday) or aday in kume or aday in TEMEL_TURLER:
            ad = _gecerli_yap(yabanci)
            while ad in kume and ad != yabanci:
                ad += "_"
            kume.add(ad)
            return ad, False
        kume.add(aday)
        return aday, True


def _turkod_tablosu(modul: str) -> Tuple[Optional[str], Dict[str, str]]:
    """TürKod'un modül tablosu: (Türkçe modül adı, python adı → Türkçe ad)."""
    try:
        from .. import converter
    except ImportError:          # paketsiz çalıştırma
        return None, {}
    tr_modul = converter._python_modulunun_turkce_adi(modul)
    if not tr_modul:
        return None, {}
    ters: Dict[str, str] = {}
    for tr, py in converter.MODUL_METOTLARI.get(tr_modul, {}).items():
        if not isinstance(py, str) or "." in py or not _gecerli_ad(tr):
            continue
        onceki = ters.get(py)
        # Türkçe harfli yazım ASCII takma adına yeğlenir (faktöriyel > faktoriyel).
        if onceki is None or (onceki.isascii() and not tr.isascii()):
            ters[py] = tr
    return tr_modul, ters


# ------------------------------------------------------------------ Python
_PY_TURLER = {int: "sayı", float: "sayı", complex: "sayı", str: "yazı", bool: "mantık",
              list: "liste", tuple: "liste", set: "liste", frozenset: "liste",
              type(None): "yok", bytes: "yazı"}
_PY_TUR_ADLARI = {"int": "sayı", "float": "sayı", "complex": "sayı", "str": "yazı",
                  "bool": "mantık", "list": "liste", "tuple": "liste", "set": "liste",
                  "None": "yok", "Sequence": "liste", "Iterable": "liste", "List": "liste",
                  "Tuple": "liste", "Real": "sayı", "SupportsFloat": "sayı",
                  "SupportsIndex": "sayı"}


def _py_turu(ipucu, siniflar: Dict[type, str]) -> str:
    if ipucu is inspect.Parameter.empty or ipucu is None:
        return "herhangi" if ipucu is inspect.Parameter.empty else "yok"
    if isinstance(ipucu, type):
        if ipucu in siniflar:
            return siniflar[ipucu]
        return _PY_TURLER.get(ipucu, "herhangi")
    metin = str(getattr(ipucu, "__origin__", None) or ipucu)
    if isinstance(ipucu, str):
        metin = ipucu
    kok = re.split(r"[\[|\s]", metin.replace("typing.", "").replace("collections.abc.", ""))[0]
    kok = kok.split(".")[-1].strip("'<> ")
    if kok in ("class",):
        kok = metin.split("'")[1].split(".")[-1] if "'" in metin else kok
    return _PY_TUR_ADLARI.get(kok, "herhangi")


def _imza_satiri(ad, yabanci, imza: Optional[inspect.Signature], siniflar, adlandirici,
                 donus_zorla: Optional[str] = None, yontem=False) -> str:
    if imza is None:
        girdiler = ["girdiler...: herhangi", "**"]
        donus = donus_zorla or "herhangi"
    else:
        girdiler, yildiz = [], False
        parametreler = list(imza.parameters.values())
        if yontem and parametreler and parametreler[0].name in ("self", "cls"):
            parametreler = parametreler[1:]
        for p in parametreler:
            tr, _ = adlandirici.ad(p.name, kapsam=f"girdi:{ad}", fiil_olabilir=False)
            tur = _py_turu(p.annotation, siniflar)
            esle = f" = {p.name}" if tr != p.name else ""
            if p.kind is p.VAR_POSITIONAL:
                girdiler.append(f"{tr}...: {tur}{esle}")
            elif p.kind is p.VAR_KEYWORD:
                girdiler.append("**")
            elif p.kind is p.KEYWORD_ONLY:
                if not yildiz and not any(g.endswith("...") or "...:" in g for g in girdiler):
                    girdiler.append("*")
                yildiz = True
                girdiler.append(f"{tr}?: {tur}{esle}")
            else:
                isaret = "?" if p.default is not p.empty else ""
                girdiler.append(f"{tr}{isaret}: {tur}{esle}")
        donus = donus_zorla or _py_turu(imza.return_annotation, siniflar)
        # "...": den sonra gelen yalnız adlılar için ayrıca * gerekmez; * ile ... birlikte olmaz.
        if any("...:" in g for g in girdiler) and "*" in girdiler:
            girdiler.remove("*")
    esle = f" = {yabanci}" if yabanci != ad else ""
    return f"komut {ad}({', '.join(girdiler)}) -> {donus}{esle}"


def _imza(nesne) -> Optional[inspect.Signature]:
    try:
        return inspect.signature(nesne)
    except (ValueError, TypeError):
        return None


def python_koprusu(modul_adi: str) -> str:
    modul = importlib.import_module(modul_adi)
    tr_modul, tablo = _turkod_tablosu(modul_adi)
    adlandirici = _Adlandirici(tablo)
    kopru_adi = tr_modul if _gecerli_ad(tr_modul) else \
        (sozlukle_cevir(modul_adi.split(".")[-1], False) or modul_adi.split(".")[-1])
    adlar = getattr(modul, "__all__", None) or [a for a in dir(modul) if not a.startswith("_")]

    def bu_modulun(n):
        m = getattr(n, "__module__", None)
        return m is None or m == modul.__name__ or m.lstrip("_") == modul.__name__.lstrip("_") \
            or m == "builtins"

    siniflar: Dict[type, str] = {}
    sinif_adlari = []
    for a in adlar:
        n = getattr(modul, a, None)
        if isinstance(n, type) and bu_modulun(n) and not issubclass(n, BaseException):
            tr, _ = adlandirici.ad(a, fiil_olabilir=False)
            tr = _buyuk_bas(tr) if tr != a else tr
            siniflar[n] = tr
            sinif_adlari.append((a, n, tr))

    satirlar = [f"-- {modul_adi} için TYD köprüsü. turkod köprü ile üretildi; adları değiştirebilirsin.",
                f"köprü {kopru_adi}", f"python {modul_adi}", ""]
    cevrilmeyen = 0
    for a in adlar:
        n = getattr(modul, a, None)
        if n is None or isinstance(n, types.ModuleType) or a in dict((x, 1) for x, _n, _t in sinif_adlari):
            continue
        if isinstance(n, type):
            continue                       # hata sınıfları ve başka modülün sınıfları
        if callable(n):
            if not bu_modulun(n):
                continue
            tr, cevrildi = adlandirici.ad(a)
            satir = _imza_satiri(tr, a, _imza(n), siniflar, adlandirici)
        elif isinstance(n, (bool, int, float, str)):
            tr, cevrildi = adlandirici.ad(a, fiil_olabilir=False)
            esle = f" = {a}" if tr != a else ""
            tur = "mantık" if isinstance(n, bool) else "yazı" if isinstance(n, str) else "sayı"
            satir = f"değer {tr}: {tur}{esle}"
        else:
            continue
        if not cevrildi:
            cevrilmeyen += 1
            satir += "    -- Türkçesi yok"
        satirlar.append(satir)

    for a, sinif, tr in sinif_adlari:
        satirlar += ["", _imza_satiri(tr, a, _imza(sinif), siniflar, adlandirici, donus_zorla=tr),
                     f"tür {tr}" + (f" = {a}" if tr != a else "")]
        for ua in sorted(dir(sinif)):
            if ua.startswith("_"):
                continue
            ham = inspect.getattr_static(sinif, ua, None)
            if any(ua in vars(t) for t in (object,)):
                continue
            utr, cevrildi = adlandirici.ad(ua, kapsam=f"tür:{tr}")
            esle = f" = {ua}" if utr != ua else ""
            if isinstance(ham, property):
                ipucu = inspect.signature(ham.fget).return_annotation if ham.fget else inspect.Parameter.empty
                satir = f"    özellik {utr}: {_py_turu(ipucu, siniflar)}{esle}"
            elif callable(getattr(sinif, ua, None)):
                satir = "    " + _imza_satiri(utr, ua, _imza(getattr(sinif, ua)), siniflar,
                                              adlandirici, yontem=not isinstance(ham, staticmethod))
            else:
                satir = f"    özellik {utr}: herhangi{esle}"
            if not cevrildi:
                cevrilmeyen += 1
                satir += "    -- Türkçesi yok"
            satirlar.append(satir)
    if cevrilmeyen:
        satirlar.insert(1, f"-- {cevrilmeyen} adın Türkçesi bulunamadı; o adlar İngilizce kaldı.")
    return "\n".join(satirlar) + "\n"


# ------------------------------------------------------------------ TypeScript (.d.ts)
_TS_TURLER = {"number": "sayı", "bigint": "sayı", "string": "yazı", "boolean": "mantık",
              "void": "yok", "undefined": "yok", "null": "yok", "never": "yok"}
_TS_AD = r"[A-Za-z_$][\w$]*"


def _ts_temizle(metin: str) -> str:
    metin = re.sub(r"/\*.*?\*/", "", metin, flags=re.S)
    return re.sub(r"//[^\n]*", "", metin)


def _parantez_sonu(metin: str, bas: int, ac="(", kapa=")") -> int:
    """metin[bas] açılış işaretinin kapanışı (=> içindeki > sayılmaz)."""
    derinlik = 0
    for i in range(bas, len(metin)):
        if metin[i] == ac:
            derinlik += 1
        elif metin[i] == kapa and not (kapa == ">" and i > 0 and metin[i - 1] == "="):
            derinlik -= 1
            if derinlik == 0:
                return i
    return len(metin) - 1


def _ts_ust_bol(metin: str, ayrac: str) -> List[str]:
    """Yalnızca en üst düzeyde böler: <>, (), {}, [] ve tırnak içindekiler bölünmez."""
    parcalar, derinlik, bas, tirnak, i = [], 0, 0, None, 0
    while i < len(metin):
        c = metin[i]
        if tirnak:
            if c == "\\":
                i += 1
            elif c == tirnak:
                tirnak = None
        elif c in "\"'`":
            tirnak = c
        elif c in "<({[":
            derinlik += 1
        elif c in ">)}]" and not (c == ">" and i > 0 and metin[i - 1] == "="):
            derinlik -= 1
        elif c == ayrac and derinlik == 0:
            parcalar.append(metin[bas:i])
            bas = i + 1
        i += 1
    parcalar.append(metin[bas:])
    return [p.strip() for p in parcalar if p.strip()]


def _ts_bol(metin: str) -> List[str]:
    return _ts_ust_bol(metin, ",")


def _ts_turu(metin: str, turler: Dict[str, str], generik: Optional[Dict[str, str]] = None) -> str:
    t = (metin or "").strip()
    if not t:
        return "herhangi"
    while t.startswith("(") and _parantez_sonu(t, 0) == len(t) - 1:
        t = t[1:-1].strip()                                 # (A | B)
    secenekler = [p.lstrip("|").strip() for p in _ts_ust_bol(t.lstrip("|"), "|")]
    secenekler = [p for p in secenekler if p not in ("undefined", "null")] or secenekler
    if len(secenekler) > 1:
        sonuc = {_ts_turu(p, turler, generik) for p in secenekler}
        return sonuc.pop() if len(sonuc) == 1 else "herhangi"
    t = secenekler[0] if secenekler else ""
    if t.startswith("readonly "):
        return _ts_turu(t[9:], turler, generik)
    if t.startswith(("(", "new ")) or "=>" in t:
        return "herhangi"                                   # işlev türü
    if t.endswith("[]") or t.startswith(("Array<", "ReadonlyArray<", "[")):
        return "liste"
    if t[:1] in "\"'`":
        return "yazı"
    if re.fullmatch(r"-?\d+(\.\d+)?", t):
        return "sayı"
    if t in ("true", "false"):
        return "mantık"
    kok = t.split("<")[0].strip()
    if generik and kok in generik:
        return generik[kok]
    return _TS_TURLER.get(kok) or turler.get(kok) or "herhangi"


def _ts_donus(metin: str, turler: Dict[str, str], generik: Optional[Dict[str, str]] = None) -> str:
    """Komutun dönüş türü. Promise<X> (PromiseLike<X>) dönen komutun sonucu hemen gelmez:
    "eşzamansız:<X'in türü>" döner; köprüye yazılırken komutun başına eşzamansız gelir."""
    m = re.fullmatch(r"(?:Promise|PromiseLike)\s*<(.*)>", (metin or "").strip(), re.S)
    if m:
        return "eşzamansız:" + _ts_turu(m.group(1), turler, generik)
    return _ts_turu(metin, turler, generik)


def _eszamansiz_satir(satir: str) -> str:
    """"komut ad(...) -> eşzamansız:yazı" → "eşzamansız komut ad(...) -> yazı"."""
    m = re.match(r"^(\s*)komut (.*?)-> eşzamansız:(.*)$", satir)
    return f"{m.group(1)}eşzamansız komut {m.group(2)}-> {m.group(3)}" if m else satir


def _ts_generik(metin: str, turler, ust: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """<T extends string, U = number> → {"T": "yazı", "U": "herhangi"}: tür değişkeni sınırının
    türünü alır (sınırsızsa herhangi)."""
    g = dict(ust or {})
    for p in _ts_bol(metin):
        m = re.match(rf"^(?:const\s+|in\s+|out\s+)*({_TS_AD})(?:\s+extends\s+(.+?))?(?:\s*=(?!>)\s*(.+))?$",
                     p, re.S)
        if m:
            g[m.group(1)] = _ts_turu(m.group(2), turler, g) if m.group(2) else "herhangi"
    return g


def _bosluk_gec(metin: str, i: int) -> int:
    while i < len(metin) and metin[i].isspace():
        i += 1
    return i


def _ts_tur_sonu(metin: str, bas: int) -> int:
    """metin[bas:] bir tür yazısı: en üst düzeyde ; ya da satır sonu (sonraki satır | ile
    sürmüyorsa) ya da kapanan bir parantezde biter."""
    derinlik, tirnak, i = 0, None, bas
    while i < len(metin):
        c = metin[i]
        if tirnak:
            if c == "\\":
                i += 1
            elif c == tirnak:
                tirnak = None
        elif c in "\"'`":
            tirnak = c
        elif c in "<({[":
            derinlik += 1
        elif c in ">)}]" and not (c == ">" and metin[i - 1] == "="):
            derinlik -= 1
            if derinlik < 0:
                return i
        elif derinlik == 0 and c in ";,":
            return i
        elif derinlik == 0 and c == "\n":
            j = _bosluk_gec(metin, i)
            if not metin[j:j + 1] in ("|", "&"):
                return i
        i += 1
    return i


def _ts_imza(metin: str, bas: int, turler, generik):
    """metin[bas:] adın hemen arkası: [<T ...>] (girdiler) [: dönüş].
    Döndürür: (generik, girdi metni, dönüş metni, bitiş) ya da None."""
    i = _bosluk_gec(metin, bas)
    if metin[i:i + 1] == "<":
        kapa = _parantez_sonu(metin, i, "<", ">")
        generik = _ts_generik(metin[i + 1:kapa], turler, generik)
        i = _bosluk_gec(metin, kapa + 1)
    if metin[i:i + 1] != "(":
        return None
    kapa = _parantez_sonu(metin, i)
    girdi = metin[i + 1:kapa]
    j = kapa + 1
    dm = re.match(r"\s*(:|=>)\s*", metin[j:])
    if not dm:
        return generik, girdi, "", j
    k = j + dm.end()
    son = _ts_tur_sonu(metin, k)
    return generik, girdi, metin[k:son].strip(), son


def _ts_girdi_listesi(metin, turler, generik) -> List[dict]:
    girdiler = []
    for p in _ts_bol(metin):
        m = re.match(rf"^(\.\.\.)?\s*({_TS_AD})\s*(\?)?\s*(?::\s*(.+))?$", p, re.S)
        if not m:                                          # { a, b }: nesne kalıbı
            girdiler.append({"ad": "girdi", "coklu": False, "secimli": True, "tur": "herhangi"})
            continue
        coklu, ad, secimli, tur = m.groups()
        varsayilanli = False
        if tur:
            parca = _ts_ust_bol(tur.replace("=>", "→"), "=")    # x: number = 0
            varsayilanli = len(parca) > 1
            tur = parca[0].replace("→", "=>") if parca else ""
        girdiler.append({"ad": ad, "coklu": bool(coklu), "secimli": bool(secimli) or varsayilanli,
                         "tur": "herhangi" if coklu else _ts_turu(tur or "", turler, generik)})
    return girdiler


def _ts_cagri_imzalari(tur_metni: str, turler) -> List[Tuple[List[dict], str]]:
    """{ (x: string): string; (x: string, y: number): string } çağrı imzalı nesne türünün imzaları."""
    t = tur_metni.strip()
    if not t.startswith("{") or _parantez_sonu(t, 0, "{", "}") != len(t) - 1:
        return []
    imzalar = []
    for parca in _ts_ust_bol(t[1:-1], ";"):
        for p in _ts_ust_bol(parca, ","):
            if p.startswith(("(", "<")):
                imza = _ts_imza(p, 0, turler, {})
                if imza is not None:
                    g, girdi, donus, _son = imza
                    imzalar.append((_ts_girdi_listesi(girdi, turler, g), _ts_donus(donus, turler, g)))
    return imzalar


def _ts_birlestir(imzalar: List[Tuple[List[dict], str]]) -> Tuple[List[dict], str]:
    """Aşırı yüklenmiş (aynı adlı birden çok) imzayı tek komutta toplar: en uzun imza esas
    alınır; her imzada olmayan girdiler seçimli olur, türleri tutmayanlar herhangi."""
    if len(imzalar) == 1:
        return imzalar[0]
    esas = max(imzalar, key=lambda x: len(x[0]))[0]
    en_az = min(sum(1 for g in gl if not g["secimli"] and not g["coklu"]) for gl, _d in imzalar)
    girdiler = []
    for i, g in enumerate(esas):
        turler = {gl[i]["tur"] for gl, _d in imzalar if i < len(gl)}
        girdiler.append(dict(g, secimli=g["secimli"] or i >= en_az,
                             tur=turler.pop() if len(turler) == 1 else "herhangi"))
    donusler = {d for _g, d in imzalar}
    return girdiler, donusler.pop() if len(donusler) == 1 else "herhangi"


def _ts_girdi_yaz(girdiler: List[dict], adlandirici, kapsam) -> str:
    parcalar = []
    for g in girdiler:
        tr, _ = adlandirici.ad(g["ad"], kapsam=kapsam, fiil_olabilir=False)
        esle = f" = {g['ad']}" if tr != g["ad"] else ""
        isaret = "..." if g["coklu"] else "?" if g["secimli"] else ""
        parcalar.append(f"{tr}{isaret}: {g['tur']}{esle}")
    return ", ".join(parcalar)


_TS_ONEK = re.compile(r"^(?:(?:public|protected|private|static|readonly|abstract|declare|async|"
                      r"override|get|set)\s+)+")


def _ts_uyeler(govde: str, turler, generik) -> List[dict]:
    """Sınıf / arayüz gövdesindeki üyeler: [{ad, cesit (komut|özellik), statik, imzalar | tur}].
    Aynı adlı imzalar (aşırı yükleme) tek üyede toplanır; get/set bir özelliktir."""
    uyeler: Dict[Tuple[str, bool], dict] = {}
    i = 0
    while i < len(govde):
        i = _bosluk_gec(govde, i)
        while govde[i:i + 1] in (";", ","):
            i = _bosluk_gec(govde, i + 1)
        if i >= len(govde):
            break
        onek = _TS_ONEK.match(govde[i:])
        kelimeler = onek.group(0).split() if onek else []
        j = i + (onek.end() if onek else 0)
        m = re.match(rf"({_TS_AD})\s*(\?)?\s*", govde[j:])
        if m and m.group(1) in ("get", "set", "static", "readonly") and govde[j + m.end():j + m.end() + 1] in "(:<?;":
            kelimeler = [k for k in kelimeler if k != m.group(1)]   # "get" adlı üye
        if not m:
            son = govde.find("\n", i)
            i = len(govde) if son < 0 else son + 1                 # [anahtar: string]: ..., (çağrı) ...
            continue
        ad = m.group(1)
        k = j + m.end()
        statik = "static" in kelimeler
        imza = _ts_imza(govde, k, turler, generik) if govde[k:k + 1] in ("(", "<") else None
        if imza is not None:
            g, girdi, donus, son = imza
            if "get" in kelimeler:
                uyeler.setdefault((ad, statik), {"ad": ad, "cesit": "özellik", "statik": statik,
                                                 "tur": _ts_turu(donus, turler, g)})
            elif "set" in kelimeler:
                gl = _ts_girdi_listesi(girdi, turler, g)
                uyeler.setdefault((ad, statik), {"ad": ad, "cesit": "özellik", "statik": statik,
                                                 "tur": gl[0]["tur"] if gl else "herhangi"})
            elif ad != "constructor":
                u = uyeler.setdefault((ad, statik), {"ad": ad, "cesit": "komut", "statik": statik,
                                                     "imzalar": []})
                if u["cesit"] == "komut":
                    u["imzalar"].append((_ts_girdi_listesi(girdi, turler, g), _ts_donus(donus, turler, g)))
            i = son
            continue
        if govde[k:k + 1] == ":":
            son = _ts_tur_sonu(govde, k + 1)
            tur_metni = govde[k + 1:son].strip()
            fi = _ts_imza(tur_metni, 0, turler, generik) if tur_metni.startswith(("(", "<")) \
                and "=>" in tur_metni else None
            if fi is not None:                                    # ad: (x: sayı) => yazı
                gl = _ts_girdi_listesi(fi[1], turler, fi[0])
                u = uyeler.setdefault((ad, statik), {"ad": ad, "cesit": "komut", "statik": statik,
                                                     "imzalar": []})
                if u["cesit"] == "komut":
                    u["imzalar"].append((gl, _ts_donus(fi[2], turler, fi[0])))
            else:
                uyeler.setdefault((ad, statik), {"ad": ad, "cesit": "özellik", "statik": statik,
                                                 "tur": _ts_turu(tur_metni, turler, generik)})
            i = son
            continue
        son = govde.find("\n", k)
        i = len(govde) if son < 0 else son + 1
    return list(uyeler.values())


def dts_koprusu(metin: str, paket: str) -> str:
    metin = _ts_temizle(metin)
    adlandirici = _Adlandirici()
    turler: Dict[str, str] = {}
    kucuk: Dict[str, str] = {}                     # sınıf adının küçük harfli Türkçesi (statik üyeler)
    for m in re.finditer(rf"\b(?:class|interface)\s+({_TS_AD})", metin):
        if m.group(1) in turler:
            continue
        tr, _ = adlandirici.ad(m.group(1), fiil_olabilir=False)
        turler[m.group(1)] = _buyuk_bas(tr)
        kucuk[m.group(1)] = tr
    # type Ad = string: takma ad temel türe çevrilir.
    for m in re.finditer(rf"\b(?:export\s+)?(?:declare\s+)?type\s+({_TS_AD})\s*(?:<[^=]*>)?\s*=", metin):
        son = _ts_tur_sonu(metin, m.end())
        t = _ts_turu(metin[m.end():son], turler)
        if m.group(1) not in turler and t != "herhangi":
            turler[m.group(1)] = t
    kopru_adi = sozlukle_cevir(re.sub(r"[^\w]", "_", paket.split("/")[-1]), False) \
        or re.sub(r"\W", "_", paket.split("/")[-1])
    if not _gecerli_ad(kopru_adi):
        kopru_adi = "kitaplık"
    satirlar = [f"-- {paket} için TYD köprüsü (.d.ts'ten). turkod köprü ile üretildi; "
                "adları değiştirebilirsin.", f"köprü {kopru_adi}", f"javascript {paket}", ""]
    tur_satirlari: List[str] = []
    islevler: Dict[str, List] = {}                 # aşırı yüklemeler bir arada
    sira: List[Tuple[str, str]] = []               # (çeşit, ad): dosyadaki sıra

    def onekli(on_tr, on, ad, fiil):
        """Sınıf / enum adıyla öneklenmiş ad (kullanıcı_oluştur, renk_kırmızı); önek çakışmayı
        önlediğinden tür adına benzeyen sözcük de olur (kullanıcı_sayı)."""
        a = sozlukle_cevir(ad, fiil)
        if on_tr != on and _gecerli_ad(a):
            return f"{on_tr}_{a}", True
        return f"{on}_{ad}", False

    def ust_satir(tr, cevrildi, satir):
        satirlar.append(satir + ("" if cevrildi else "    -- Türkçesi yok"))

    desen = re.compile(rf"\bexport\s+(?:declare\s+)?(?:default\s+)?(?:abstract\s+)?"
                       rf"(function|const\s+enum|enum|const|let|var)\s+({_TS_AD})")
    for m in desen.finditer(metin):
        tur, ad = m.group(1), m.group(2)
        if tur == "function":
            imza = _ts_imza(metin, m.end(), turler, {})
            if imza is None:
                continue
            g, girdi, donus, _son = imza
            if ad not in islevler:
                sira.append(("komut", ad))
            islevler.setdefault(ad, []).append((_ts_girdi_listesi(girdi, turler, g), _ts_donus(donus, turler, g)))
        elif tur in ("const", "let", "var"):
            dm = re.match(r"\s*:\s*", metin[m.end():])
            tur_metni = ""
            if dm:
                bas = m.end() + dm.end()
                tur_metni = metin[bas:_ts_tur_sonu(metin, bas)].strip()
            fi = _ts_imza(tur_metni, 0, turler, {}) if tur_metni.startswith(("(", "<")) \
                and "=>" in tur_metni else None
            cagrilar = _ts_cagri_imzalari(tur_metni, turler)
            if fi is not None:                     # const f: (x: number) => string
                if ad not in islevler:
                    sira.append(("komut", ad))
                islevler.setdefault(ad, []).append((_ts_girdi_listesi(fi[1], turler, fi[0]),
                                                    _ts_donus(fi[2], turler, fi[0])))
            elif cagrilar:                         # const f: { (x: string): string; ... }
                if ad not in islevler:
                    sira.append(("komut", ad))
                islevler.setdefault(ad, []).extend(cagrilar)
            elif re.fullmatch(rf"typeof\s+{_TS_AD}(?:\.{_TS_AD})?", tur_metni):
                sira.append(("typeof:" + tur_metni.split(None, 1)[1], ad))   # const parse: typeof marked
            else:
                sira.append((f"değer:{_ts_turu(tur_metni, turler)}", ad))
        elif tur == "enum":
            # enum Renk { Kırmızı, Yeşil = "g" }: değerleri Renk.Kırmızı yoluyla okunur.
            ac = m.end() + metin[m.end():].index("{")
            kapa = _parantez_sonu(metin, ac, "{", "}")
            sayi_mi = True
            for p in _ts_bol(metin[ac + 1:kapa]):
                em = re.match(rf"^({_TS_AD})\s*(?:=\s*(.+))?$", p, re.S)
                if em:
                    if em.group(2) is not None:
                        sayi_mi = _ts_turu(em.group(2), {}) == "sayı"
                    sira.append((f"değer:{'sayı' if sayi_mi else 'yazı'}:{ad}", em.group(1)))
        elif tur == "const enum":
            continue                               # derlemede silinir: çalışırken yok
    # Sınıf ve arayüzler (dışa açık olsun olmasın: komutların döndürdüğü türler de gerekir).
    # Aynı ad iki kez bildirilmişse (arayüz birleştirme) üyeleri tek türde toplanır.
    bloklar: Dict[str, dict] = {}
    for m in re.finditer(rf"\b(class|interface)\s+({_TS_AD})", metin):
        tur, ad = m.group(1), m.group(2)
        ac_yer = metin.find("{", m.end())
        if ac_yer < 0:
            continue
        kapa = _parantez_sonu(metin, ac_yer, "{", "}")
        satir_basi = metin.rfind("\n", 0, m.start()) + 1
        disa = re.search(r"\bexport\b", metin[satir_basi:m.start()]) is not None
        gm = re.match(r"\s*<", metin[m.end():ac_yer])
        generik = _ts_generik(metin[m.end() + gm.end():_parantez_sonu(metin, m.end() + gm.end() - 1, "<", ">")],
                              turler) if gm else {}
        b = bloklar.setdefault(ad, {"sinif": False, "disa": False, "uyeler": {}, "kurucular": []})
        b["sinif"] |= tur == "class"
        b["disa"] |= disa
        for u in _ts_uyeler(metin[ac_yer + 1:kapa], turler, generik):
            onceki = b["uyeler"].get((u["ad"], u["statik"]))
            if onceki and onceki["cesit"] == "komut" and u["cesit"] == "komut":
                onceki["imzalar"] += u["imzalar"]
            elif not onceki:
                b["uyeler"][(u["ad"], u["statik"])] = u
        if tur == "class":
            for cm in re.finditer(r"\bconstructor\s*\(", metin[ac_yer:kapa]):
                cac = ac_yer + cm.end() - 1
                b["kurucular"].append((_ts_girdi_listesi(metin[cac + 1:_parantez_sonu(metin, cac)], turler,
                                                         generik), turler[ad]))
    for ad, b in bloklar.items():
        tr = turler[ad]
        esle = f" = {ad}" if tr != ad else ""
        uyeler = list(b["uyeler"].values())
        tur_satirlari.append("")
        if b["sinif"] and b["disa"]:
            gl, _d = _ts_birlestir(b["kurucular"]) if b["kurucular"] else ([], tr)
            tur_satirlari.append(f"komut {tr}({_ts_girdi_yaz(gl, adlandirici, f'girdi:{tr}')}) -> {tr}{esle}")
            # Statik üyeler sınıfın kendisinden çağrılır: üst düzeyde, Sınıf.üye yoluyla.
            for u in [u for u in uyeler if u["statik"]]:
                sira.append(("statik", (ad, u)))
        tur_satirlari.append(f"tür {tr}{esle}")
        for u in [u for u in uyeler if not u["statik"]]:
            utr, cevrildi = adlandirici.ad(u["ad"], kapsam=f"tür:{tr}",
                                           fiil_olabilir=u["cesit"] == "komut")
            ue = f" = {u['ad']}" if utr != u["ad"] else ""
            if u["cesit"] == "komut":
                gl, donus = _ts_birlestir(u["imzalar"])
                satir = (f"    komut {utr}({_ts_girdi_yaz(gl, adlandirici, f'girdi:{tr}.{utr}')}) "
                         f"-> {donus}{ue}")
            else:
                satir = f"    özellik {utr}: {u['tur']}{ue}"
            tur_satirlari.append(satir + ("" if cevrildi else "    -- Türkçesi yok"))
    for cesit, ad in sira:
        if cesit == "komut":
            tr, cevrildi = adlandirici.ad(ad)
            gl, donus = _ts_birlestir(islevler[ad])
            esle = f" = {ad}" if tr != ad else ""
            ust_satir(tr, cevrildi, f"komut {tr}({_ts_girdi_yaz(gl, adlandirici, f'girdi:{tr}')}) -> "
                                    f"{donus}{esle}")
        elif cesit == "statik":
            sinif, u = ad
            tr, cevrildi = onekli(kucuk[sinif], sinif, u["ad"], u["cesit"] == "komut")
            yol = f"{sinif}.{u['ad']}"
            if u["cesit"] == "komut":
                gl, donus = _ts_birlestir(u["imzalar"])
                ust_satir(tr, cevrildi, f"komut {tr}({_ts_girdi_yaz(gl, adlandirici, f'girdi:{tr}')}) -> "
                                        f"{donus} = {yol}")
            else:
                ust_satir(tr, cevrildi, f"değer {tr}: {u['tur']} = {yol}")
        elif cesit.startswith("typeof:"):
            # Başka bir komutun (ya da sınıfın statik komutunun) aynısı; bulunamazsa değer.
            hedef = cesit[7:]
            sinif, _, uye = hedef.partition(".")
            if uye:
                u = bloklar.get(sinif, {}).get("uyeler", {}).get((uye, True))
                imzalar = u["imzalar"] if u and u["cesit"] == "komut" else None
            else:
                imzalar = islevler.get(hedef)
            tr, cevrildi = adlandirici.ad(ad, fiil_olabilir=imzalar is not None)
            esle = f" = {ad}" if tr != ad else ""
            if imzalar:
                gl, donus = _ts_birlestir(imzalar)
                ust_satir(tr, cevrildi, f"komut {tr}({_ts_girdi_yaz(gl, adlandirici, f'girdi:{tr}')}) -> "
                                        f"{donus}{esle}")
            else:
                ust_satir(tr, cevrildi, f"değer {tr}: herhangi{esle}")
        else:
            parca = cesit.split(":")
            if len(parca) == 3:                    # enum üyesi
                enum = parca[2]
                etr = sozlukle_cevir(enum, False)
                tr, cevrildi = onekli(etr if _gecerli_ad(etr) else enum, enum, ad, False)
                ust_satir(tr, cevrildi, f"değer {tr}: {parca[1]} = {enum}.{ad}")
            else:
                tr, cevrildi = adlandirici.ad(ad, fiil_olabilir=False)
                esle = f" = {ad}" if tr != ad else ""
                ust_satir(tr, cevrildi, f"değer {tr}: {parca[1]}{esle}")
    satirlar = [_eszamansiz_satir(s) for s in satirlar]           # Promise dönen komutlar
    tur_satirlari = [_eszamansiz_satir(s) for s in tur_satirlari]
    cevrilmeyen = sum(1 for s in satirlar + tur_satirlari if s.endswith("-- Türkçesi yok"))
    if cevrilmeyen:
        satirlar.insert(1, f"-- {cevrilmeyen} adın Türkçesi bulunamadı; o adlar İngilizce kaldı.")
    return "\n".join(satirlar + tur_satirlari) + "\n"


# ------------------------------------------------------------------ C başlık dosyası
# Taban C türü (sözcükler sıralı, boşlukla) → köprüde yazılan tür (kopru.C_TURLERI).
_C_TABAN = {
    "int": "tamsayı", "signed": "tamsayı", "signed int": "tamsayı", "int32_t": "tamsayı",
    "unsigned": "işaretsiz", "unsigned int": "işaretsiz", "uint32_t": "işaretsiz",
    "long long": "uzun_tamsayı", "long long int": "uzun_tamsayı", "signed long long": "uzun_tamsayı",
    "int64_t": "uzun_tamsayı", "ssize_t": "uzun_tamsayı", "ptrdiff_t": "uzun_tamsayı",
    "intptr_t": "uzun_tamsayı",
    "unsigned long long": "uzun_işaretsiz", "unsigned long long int": "uzun_işaretsiz",
    "uint64_t": "uzun_işaretsiz", "size_t": "uzun_işaretsiz", "uintptr_t": "uzun_işaretsiz",
    "long": "long", "long int": "long", "signed long": "long",
    "unsigned long": "unsigned_long", "unsigned long int": "unsigned_long",
    "double": "ondalık", "float": "tek_ondalık", "bool": "mantık", "_Bool": "mantık",
    "void": "yok",
    # Windows'un sık türleri
    "BOOL": "tamsayı", "INT": "tamsayı", "LONG": "tamsayı", "UINT": "işaretsiz",
    "DWORD": "işaretsiz", "ULONG": "işaretsiz", "HANDLE": "adres", "HWND": "adres",
    "LPCSTR": "yazı", "LPSTR": "yazı", "LPVOID": "adres", "LPCVOID": "adres",
}
# Yazmaya gerek olmayan ya da çağrıyı etkilemeyen sözcükler
_C_SIL = {"const", "volatile", "restrict", "__restrict", "__restrict__", "extern", "inline",
          "__inline", "__inline__", "__cdecl", "__stdcall", "__fastcall", "WINAPI", "APIENTRY",
          "CALLBACK", "__extension__", "register", "auto"}
_C_KUCUK = {"char", "short", "short int", "unsigned short", "unsigned char", "signed char",
            "int8_t", "int16_t", "uint8_t", "uint16_t", "wchar_t", "long double"}


def _c_temizle(metin: str) -> str:
    """Yorumlar, önişlemci satırları, `extern "C"` ve __attribute__/__declspec silinir;
    süslü ayraç gövdeleri (yapı, enum, satır içi işlev) `{}` olarak kalır."""
    metin = re.sub(r"/\*.*?\*/", " ", metin, flags=re.S)
    metin = re.sub(r"//[^\n]*", "", metin)
    metin = re.sub(r"\\\n", " ", metin)                  # satır sonu kaçışı (makrolar)
    # Dışa açma makroları (#define HESAP_API __declspec(dllexport)) bildirimlerden silinir.
    makrolar = {m.group(1) for m in re.finditer(r"(?m)^\s*#\s*define\s+(\w+)(?!\()[ \t]*(.*)$", metin)
                if not m.group(2).strip() or re.search(
                    r"__declspec|__attribute__|visibility|dllexport|dllimport|\bextern\b|__cdecl|__stdcall",
                    m.group(2))}
    metin = re.sub(r"(?m)^\s*#[^\n]*", "", metin)
    metin = re.sub(r"\b[A-Z][A-Z0-9_]*_(?:API|EXPORT|EXPORTS|EXTERN|CALL|DECL|PUBLIC|CDECL)\b", " ", metin)
    if makrolar:
        metin = re.sub(r"\b(?:" + "|".join(map(re.escape, makrolar)) + r")\b", " ", metin)
    metin = re.sub(r'\bextern\s+"C"\s*\{', " ", metin)
    metin = re.sub(r'\bextern\s+"C"', " ", metin)
    for anahtar in ("__attribute__", "__declspec", "__asm__", "__asm", "_Alignas", "alignas"):
        while True:
            m = re.search(rf"\b{anahtar}\s*\(", metin)
            if not m:
                break
            son = _parantez_sonu(metin, m.end() - 1)
            metin = metin[:m.start()] + " " + metin[son + 1:]
    # Gövdeler: `{...}` boşaltılır (yapının içi köprüye girmez)
    sonuc, i = [], 0
    while i < len(metin):
        c = metin[i]
        if c == "{":
            i = _parantez_sonu(metin, i, "{", "}") + 1
            sonuc.append("{}")
            continue
        if c == "}":                                       # extern "C" { ... } kapanışı
            i += 1
            continue
        sonuc.append(c)
        i += 1
    return re.sub(r"\)\s*\{\}", ") {};", "".join(sonuc))


def _c_parcala(tur: str) -> Tuple[List[str], int]:
    """`const char * const` → (["char"], 1): taban sözcükleri ve yıldız sayısı."""
    yildiz = tur.count("*")
    sozcukler = [w for w in re.findall(r"[A-Za-z_]\w*", tur) if w not in _C_SIL]
    return sozcukler, yildiz


def h_koprusu(metin: str, kitaplik: str) -> str:
    """C başlık dosyasından köprü (.tydk) metni. Desteklenmeyen işlevler (sınırsız girdi,
    yapı değeri, küçük tamsayı ...) atlanır ve dosyada nedeniyle yazılır."""
    metin = _c_temizle(metin)
    adlandirici = _Adlandirici()
    typedef: Dict[str, str] = {}                    # ad → köprü türü ya da "yapı" / "atla:neden"
    bildirimler: List[str] = []
    for parca in metin.split(";"):
        parca = " ".join(parca.split())
        if not parca or parca == "{}":
            continue
        parca = re.sub(r"^(?:\{\}\s*)+", "", parca)
        if re.match(r"typedef\b", parca):
            govde = parca[7:].strip()
            fm = re.search(r"\(\s*\*\s*(\w+)\s*\)\s*\(", govde)
            if fm:                                     # işlev göstericisi: adres olarak taşınır
                typedef[fm.group(1)] = "adres"
                continue
            m = re.match(r"(.*?)(\w+)\s*(\[[^\]]*\])?$", govde)
            if not m:
                continue
            ad, kaynak = m.group(2), m.group(1).strip()
            if m.group(3):
                typedef[ad] = "adres"
            elif re.search(r"\benum\b", kaynak):
                typedef[ad] = "tamsayı"
            elif re.search(r"\b(struct|union)\b", kaynak) and "*" not in kaynak:
                typedef[ad] = "yapı"
            else:
                typedef[ad] = _c_tur_coz(kaynak, typedef) or "atla:" + kaynak
            continue
        if re.match(r"(?:static|struct|union|enum|class|namespace|template|using)\b", parca) \
                and "(" not in parca:
            continue
        bildirimler.append(parca)

    on_ek = _c_on_ek([m.group(1) for b in bildirimler
                      for m in [re.search(r"(\w+)\s*\(", b)] if m])
    kok = re.sub(r"\W", "_", os.path.splitext(os.path.basename(kitaplik))[0])
    kok = re.sub(r"^lib(?=[a-z])", "", kok)
    kopru_adi = sozlukle_cevir(kok, False) or kok
    if not _gecerli_ad(kopru_adi):
        kopru_adi = "kitaplık"
    satirlar = [f"-- {kitaplik} için TYD köprüsü (C başlık dosyasından). turkod köprü ile üretildi; "
                "adları ve türleri denetleyebilirsin.", f"köprü {kopru_adi}", f'c "{kitaplik}"', ""]
    atlanan: List[str] = []
    for b in bildirimler:
        if re.match(r"static\b", b):                  # satır içi yardımcı: kitaplıkta yok
            continue
        if "(" in b:
            if b.endswith("{}"):                       # gövdeli işlev: başlıkta tanımlı, kitaplıkta yok
                continue
            m = re.match(r"^(.*?)\b(\w+)\s*\((.*)\)$", b)
            if not m:
                continue
            donus_metni, ad, girdi_metni = m.group(1), m.group(2), m.group(3)
            if re.search(r"\(\s*\*", donus_metni + ad) or not donus_metni.strip():
                continue
            neden = None
            donus = _c_tur_coz(donus_metni, typedef)
            if donus is None or donus.startswith("atla:"):
                neden = f"dönüş türü ({donus_metni.strip()}) taşınamıyor"
            girdiler = []
            parcalar = [g.strip() for g in _ts_ust_bol(girdi_metni, ",")] if girdi_metni.strip() else []
            if parcalar in (["void"], [""]):
                parcalar = []
            for i, g in enumerate(parcalar, 1):
                if g == "...":
                    neden = neden or "sınırsız girdi (...) alıyor"
                    break
                gad, gtur = _c_girdi_ayir(g, typedef)
                t = _c_tur_coz(gtur, typedef)
                if t is None or t.startswith("atla:") or t == "yok":
                    neden = neden or f"\"{g}\" girdisi taşınamıyor"
                    break
                girdiler.append((gad or f"x{i}", t))
            if neden:
                atlanan.append(f"--   {ad}: {neden}")
                continue
            tr, cevrildi = adlandirici.ad(_on_eksiz(ad, on_ek))
            kapsam = f"girdi:{tr}"
            yazilan = []
            for gad, t in girdiler:
                gtr, _ = adlandirici.ad(_on_eksiz(gad, on_ek), kapsam=kapsam, fiil_olabilir=False)
                yazilan.append(f"{gtr}: {t}")
            esle = f" = {ad}" if tr != ad else ""
            satirlar.append(f"komut {tr}({', '.join(yazilan)}) -> {donus}{esle}"
                            + ("" if cevrildi else "    -- Türkçesi yok"))
        elif re.match(r"extern\b", b):
            m = re.match(r"^(.*?)\b(\w+)\s*(\[[^\]]*\])?$", b)
            if not m or m.group(3):
                continue
            ad, t = m.group(2), _c_tur_coz(m.group(1), typedef)
            if t is None or t.startswith("atla:") or t in ("yazı", "yok"):
                atlanan.append(f"--   {ad}: değerin türü ({m.group(1).replace('extern', '').strip()}) "
                               "taşınamıyor")
                continue
            tr, cevrildi = adlandirici.ad(_on_eksiz(ad, on_ek), fiil_olabilir=False)
            esle = f" = {ad}" if tr != ad else ""
            satirlar.append(f"değer {tr}: {t}{esle}" + ("" if cevrildi else "    -- Türkçesi yok"))
    if atlanan:
        satirlar += ["", "-- Şu işlevler köprüye alınmadı (TYD'den çağrılamaz):"] + atlanan
    cevrilmeyen = sum(1 for x in satirlar if x.endswith("-- Türkçesi yok"))
    if cevrilmeyen:
        satirlar.insert(1, f"-- {cevrilmeyen} adın Türkçesi bulunamadı; o adlar İngilizce kaldı.")
    return "\n".join(satirlar) + "\n"


def _c_tur_coz(tur: str, typedef: Dict[str, str]) -> Optional[str]:
    """C türü → köprüde yazılan tür (tamsayı, yazı, adres ...); taşınamazsa "atla:neden"."""
    sozcukler, yildiz = _c_parcala(tur)
    sozcukler = [w for w in sozcukler if w not in ("struct", "union", "enum")
                 or len(sozcukler) == 1]
    if re.search(r"\benum\b", tur) and not yildiz:
        return "tamsayı"
    taban = " ".join(sozcukler)
    if yildiz:
        if yildiz == 1 and taban in ("char", "signed char", "unsigned char"):
            return "yazı"
        return "adres"
    if taban in _C_TABAN:
        return _C_TABAN[taban]
    if taban in _C_KUCUK:
        return f"atla:{taban} (küçük tamsayı)"
    if len(sozcukler) == 1 and sozcukler[0] in typedef:
        t = typedef[sozcukler[0]]
        return "atla:yapı değeri" if t == "yapı" else t
    if re.search(r"\b(struct|union)\b", tur):
        return "atla:yapı değeri"
    return None


def _c_girdi_ayir(g: str, typedef: Dict[str, str]) -> Tuple[str, str]:
    """`const char *ad` → ("ad", "const char *"); `int` → ("", "int"); `int a[]` → adres."""
    g = re.sub(r"\[[^\]]*\]", "", g).strip() + ("*" if "[" in g else "")
    if re.search(r"\(\s*\*", g):                       # işlev göstericisi girdisi
        m = re.search(r"\(\s*\*\s*(\w*)\s*\)", g)
        return (m.group(1) if m else ""), "void *"
    m = re.match(r"^(.*?)(\w+)\s*(\**)$", g)
    if not m:
        return "", g
    on, son = m.group(1), m.group(2)
    sozcukler, _ = _c_parcala(on)
    taban_kelimeler = {w for t in _C_TABAN for w in t.split()} | {w for t in _C_KUCUK for w in t.split()}
    if (sozcukler or "*" in on) and son not in taban_kelimeler and son not in typedef \
            and son not in ("struct", "union", "enum"):
        return son, on + m.group(3)
    return "", g


def _c_on_ek(adlar: List[str]) -> str:
    """İşlevlerin çoğunun paylaştığı önek (sqlite3_, curl_, hesap_): Türkçe ad için atılır."""
    sayac: Dict[str, int] = {}
    for a in adlar:
        if "_" in a.strip("_"):
            on = a[:a.index("_", 1) + 1]
        else:                                   # HesapAdd, hesapAdd (Go, Swift): ilk sözcük
            m = re.match(r"[A-Za-z][a-z0-9]+(?=[A-Z])", a)
            if not m:
                continue
            on = m.group(0)
        sayac[on] = sayac.get(on, 0) + 1
    if not sayac or len(adlar) < 2:
        return ""
    on, n = max(sayac.items(), key=lambda x: x[1])
    return on if n >= max(2, len(adlar) * 0.6) else ""


def _on_eksiz(ad: str, on_ek: str) -> str:
    """Öneki atar; büyük harfli adlarda da (HESAP_SAYAC) çalışır."""
    if on_ek and len(ad) > len(on_ek) and ad.lower().startswith(on_ek.lower()):
        return ad[len(on_ek):]
    return ad


# ------------------------------------------------------------------ Rust, Zig, Go, Swift
# Kaynak okuyucular ortak öğeler verir: ("komut", ad, [(girdi adı, tür)], dönüş),
# ("değer", ad, tür) ya da ("atla", ad, neden); türler köprüde yazılan C türleridir (C_TURLERI).
_DIL_ADLARI = {"rust": "Rust", "zig": "Zig", "go": "Go", "swift": "Swift"}


def _c_kopru_yaz(kitaplik: str, dil: str, ogeler: List[tuple]) -> str:
    adlandirici = _Adlandirici()
    on_ek = _c_on_ek([o[1] for o in ogeler if o[0] == "komut"])
    kok = re.sub(r"\W", "_", os.path.splitext(os.path.basename(kitaplik))[0])
    kok = re.sub(r"^lib(?=[a-z])", "", kok)
    kopru_adi = sozlukle_cevir(kok, False) or kok
    if not _gecerli_ad(kopru_adi):
        kopru_adi = "kitaplık"
    satirlar = [f"-- {kitaplik} için TYD köprüsü ({_DIL_ADLARI.get(dil, dil)} kaynağından). turkod köprü "
                "ile üretildi; adları ve türleri denetleyebilirsin.", f"köprü {kopru_adi}", f'c "{kitaplik}"', ""]
    atlanan = []
    for o in ogeler:
        if o[0] == "atla":
            atlanan.append(f"--   {o[1]}: {o[2]}")
        elif o[0] == "komut":
            _c, ad, girdiler, donus = o
            tr, cevrildi = adlandirici.ad(_on_eksiz(ad, on_ek))
            yazilan = []
            for gad, t in girdiler:
                gtr, _ = adlandirici.ad(gad, kapsam=f"girdi:{tr}", fiil_olabilir=False)
                yazilan.append(f"{gtr}: {t}")
            esle = f" = {ad}" if tr != ad else ""
            satirlar.append(f"komut {tr}({', '.join(yazilan)}) -> {donus}{esle}"
                            + ("" if cevrildi else "    -- Türkçesi yok"))
        else:
            _d, ad, t = o
            tr, cevrildi = adlandirici.ad(_on_eksiz(ad, on_ek), fiil_olabilir=False)
            esle = f" = {ad}" if tr != ad else ""
            satirlar.append(f"değer {tr}: {t}{esle}" + ("" if cevrildi else "    -- Türkçesi yok"))
    if atlanan:
        satirlar += ["", "-- Şu işlevler köprüye alınmadı (TYD'den çağrılamaz):"] + atlanan
    cevrilmeyen = sum(1 for x in satirlar if x.endswith("-- Türkçesi yok"))
    if cevrilmeyen:
        satirlar.insert(1, f"-- {cevrilmeyen} adın Türkçesi bulunamadı; o adlar İngilizce kaldı.")
    return "\n".join(satirlar) + "\n"


def _girdi_ogeleri(ad: str, parcalar: List[Tuple[str, str]], donus_metni: str, cevir) -> tuple:
    """(girdi adı, tür metni) çiftleri ve dönüş türü → komut ya da atla öğesi."""
    donus = cevir(donus_metni.strip(), True) if donus_metni.strip() else "yok"
    if donus is None or donus.startswith("atla:"):
        return ("atla", ad, f"dönüş türü ({donus_metni.strip()}) taşınamıyor"
                + (f"; {donus[5:]}" if donus and donus.startswith("atla:") and donus[5:] else ""))
    girdiler = []
    for i, (gad, gtur) in enumerate(parcalar, 1):
        t = cevir(gtur.strip(), False)
        if t is None or t.startswith("atla:") or t == "yok":
            return ("atla", ad, f"\"{gad or gtur}\" girdisi ({gtur.strip()}) taşınamıyor"
                    + (f"; {t[5:]}" if t and t.startswith("atla:") and t[5:] else ""))
        gad = gad if gad and gad != "_" and _gecerli_ad(gad) else f"x{i}"
        girdiler.append((gad, t))
    return ("komut", ad, girdiler, donus)


_TAM_SAYILAR = {
    "tamsayı": ("i32", "c_int", "int32", "Int32", "CInt", "C.int", "C.int32_t", "c_int32"),
    "uzun_tamsayı": ("i64", "isize", "c_longlong", "int64", "int", "Int64", "Int", "CLongLong",
                     "C.longlong", "C.int64_t", "C.ssize_t", "C.ptrdiff_t", "c_ssize_t"),
    "işaretsiz": ("u32", "c_uint", "uint32", "UInt32", "CUnsignedInt", "C.uint", "C.uint32_t"),
    "uzun_işaretsiz": ("u64", "usize", "c_ulonglong", "uint64", "uint", "uintptr", "UInt64", "UInt",
                       "CUnsignedLongLong", "C.ulonglong", "C.uint64_t", "C.size_t", "size_t", "c_size_t"),
    "long": ("c_long", "CLong", "C.long"),
    "unsigned_long": ("c_ulong", "CUnsignedLong", "C.ulong"),
    "ondalık": ("f64", "c_double", "float64", "Double", "CDouble", "C.double"),
    "tek_ondalık": ("f32", "c_float", "float32", "Float", "CFloat", "C.float"),
    "mantık": ("bool", "Bool", "CBool", "C.bool", "C._Bool"),
}
_TUR_ESLE = {k: tur for tur, kume in _TAM_SAYILAR.items() for k in kume}
_KUCUK_TAMSAYI = ("i8", "i16", "u8", "u16", "c_char", "c_schar", "c_uchar", "c_short", "c_ushort",
                  "int8", "int16", "uint8", "uint16", "byte", "rune", "Int8", "Int16", "UInt8", "UInt16",
                  "CChar", "CShort", "C.char", "C.schar", "C.uchar", "C.short", "C.ushort")


def _temel_tur(t: str, donus: bool) -> Optional[str]:
    if t in _TUR_ESLE:
        return _TUR_ESLE[t]
    if t in _KUCUK_TAMSAYI:
        return "atla:küçük tamsayılar desteklenmiyor, 32 bitlik tamsayı kullanın"
    if t in ("()", "void", "Void", "") and donus:
        return "yok"
    return None


def _rust_turu(t: str, donus: bool) -> Optional[str]:
    t = re.sub(r"\b(?:std|core|libc)::(?:(?:os::raw|ffi)::)?", "", " ".join(t.split()))
    m = re.fullmatch(r"\*\s*(?:const|mut)\s+(.+)", t)
    if m:
        ic = m.group(1).strip()
        return "yazı" if ic in ("c_char", "i8", "u8", "c_uchar") else "adres"
    if t.startswith(("&", "Box<", "Option<", "NonNull<", "extern ", "unsafe extern ")):
        return "adres"
    if t in ("String", "&str", "str") or t.startswith(("Vec<", "&[", "[")):
        return "atla:Rust yazısı/dizisi C'den geçemez, *const c_char kullanın"
    return _temel_tur(t, donus)


def _rust_girdileri(metin: str) -> List[Tuple[str, str]]:
    sonuc = []
    for p in _ts_ust_bol(metin, ","):
        p = p.strip()
        if not p:
            continue
        ad, _, tur = p.partition(":")
        sonuc.append((re.sub(r"^mut\s+", "", ad.strip()), tur.strip()))
    return sonuc


def rust_koprusu(metin: str, kitaplik: str) -> str:
    """`#[no_mangle] pub extern "C" fn ad(x: i32) -> f64` ve `#[no_mangle] pub static AD: i32`."""
    metin = _yorumsuz_rust(metin)
    ogeler = []
    nitelik = r"(?:#\s*\[[^\]]*\]\s*)*"
    desen = re.compile(
        rf"((?:#\s*\[\s*(?:unsafe\s*\(\s*)?(?:no_mangle|export_name\s*=\s*(\"[^\"]*\"))\s*\)?\s*\]\s*){nitelik})"
        r"pub\s+(?:(unsafe)\s+)?extern\s+(?:\"C\"\s+)?(?:fn\s+(\w+)|(static)\s+(?:mut\s+)?(\w+)\s*:)")
    for m in desen.finditer(metin):
        disad = m.group(2).strip('"') if m.group(2) else None
        if m.group(5):                                    # static
            ad = disad or m.group(6)
            son = metin.find(";", m.end())
            tur_metni = metin[m.end():son].split("=")[0]
            t = _rust_turu(tur_metni.strip(), False)
            ogeler.append(("değer", ad, t) if t and not t.startswith("atla:") and t not in ("yazı", "adres")
                          else ("atla", ad, f"değerin türü ({tur_metni.strip()}) taşınamıyor"))
            continue
        ad = disad or m.group(4)
        ac = metin.index("(", m.end())
        kapa = _parantez_sonu(metin, ac)
        sonra = metin[kapa + 1:]
        dm = re.match(r"\s*->\s*([^{;]+?)\s*(?:where\b[^{]*)?[{;]", sonra)
        ogeler.append(_girdi_ogeleri(ad, _rust_girdileri(metin[ac + 1:kapa]), dm.group(1) if dm else "",
                                     _rust_turu))
    # pub static ... #[no_mangle] (extern olmadan)
    for m in re.finditer(rf"#\s*\[\s*(?:unsafe\s*\(\s*)?no_mangle\s*\)?\s*\]\s*{nitelik}"
                         r"pub\s+static\s+(?:mut\s+)?(\w+)\s*:\s*([^=;]+)", metin):
        t = _rust_turu(m.group(2).strip(), False)
        ogeler.append(("değer", m.group(1), t) if t and not t.startswith("atla:") and t not in ("yazı", "adres")
                      else ("atla", m.group(1), f"değerin türü ({m.group(2).strip()}) taşınamıyor"))
    return _c_kopru_yaz(kitaplik, "rust", ogeler)


def _yorumsuz_rust(metin: str) -> str:
    # Rust'ın "C" yazısı korunmalı: yalnızca yorumlar silinir
    return re.sub(r"//[^\n]*|/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group(0)), metin, flags=re.S)


def _zig_turu(t: str, donus: bool) -> Optional[str]:
    t = " ".join(t.split())
    if re.fullmatch(r"\[\*(?::0|c)?\]\s*(?:const\s+)?u8", t) or re.fullmatch(r"\[\*c\]\s*(?:const\s+)?c_char", t):
        return "yazı"
    if t.startswith(("?*", "*", "[*", "?[*")) or "callconv" in t or t.startswith(("?fn", "fn", "*const fn")):
        return "adres"
    if t in ("[]u8", "[]const u8") or t.startswith("[]"):
        return "atla:Zig dilimi C'den geçemez, [*:0]const u8 kullanın"
    return _temel_tur(t, donus)


def zig_koprusu(metin: str, kitaplik: str) -> str:
    """`export fn ad(x: i32) i32 { ... }` ve `export var ad: i32 = 0;`."""
    metin = _yorumsuz_rust(metin)
    ogeler = []
    for m in re.finditer(r"\b(?:pub\s+)?export\s+(?:(fn)\s+(\w+)|var\s+(\w+)\s*:\s*([^=;]+))", metin):
        if not m.group(1):
            t = _zig_turu(m.group(4).strip(), False)
            ogeler.append(("değer", m.group(3), t) if t and not t.startswith("atla:") and t not in ("yazı", "adres")
                          else ("atla", m.group(3), f"değerin türü ({m.group(4).strip()}) taşınamıyor"))
            continue
        ad = m.group(2)
        ac = metin.index("(", m.end())
        kapa = _parantez_sonu(metin, ac)
        govde = metin.find("{", kapa)
        donus = re.sub(r"callconv\s*\([^)]*\)", "", metin[kapa + 1:govde]).strip()
        girdiler = []
        for p in _ts_ust_bol(metin[ac + 1:kapa], ","):
            p = p.strip()
            if p:
                gad, _, gtur = p.partition(":")
                girdiler.append((re.sub(r"^(?:noalias|comptime)\s+", "", gad.strip()), gtur.strip()))
        ogeler.append(_girdi_ogeleri(ad, girdiler, donus or "void", _zig_turu))
    return _c_kopru_yaz(kitaplik, "zig", ogeler)


def _go_turu(t: str, donus: bool) -> Optional[str]:
    t = " ".join(t.split())
    if t in ("*C.char", "*C.uchar", "*C.schar"):
        return "yazı"
    if t in ("unsafe.Pointer", "uintptr_t") or t.startswith("*"):
        return "adres"
    if t == "string":
        return "atla:Go yazısı C'den geçemez, *C.char kullanın"
    if t == "bool":
        return "atla:Go'nun bool türü yerine C.bool kullanın"
    if t.startswith(("[]", "map[", "chan ", "func", "interface")) or t == "error":
        return "atla:bu Go türü C'den geçemez"
    return _temel_tur(t, donus)


def go_koprusu(metin: str, kitaplik: str) -> str:
    """cgo ile dışa açılan işlevler: `//export Ad` satırından sonraki `func Ad(x C.int) C.int`."""
    ogeler = []
    for m in re.finditer(r"^//export\s+(\w+)\s*\n(?:\s*//[^\n]*\n)*\s*func\s+(\w+)\s*\(", metin, re.M):
        ad = m.group(1)
        ac = m.end() - 1
        kapa = _parantez_sonu(metin, ac)
        govde = metin.find("{", kapa)
        donus = metin[kapa + 1:govde].strip()
        if donus.startswith("("):
            ic = donus[1:-1]
            if "," in ic:
                ogeler.append(("atla", ad, "birden çok değer döndürüyor"))
                continue
            donus = ic.split()[-1] if ic.split() else ""
        girdiler, bekleyen = [], []
        for p in _ts_ust_bol(metin[ac + 1:kapa], ","):
            p = p.strip()
            if not p:
                continue
            parcalar = p.split(None, 1)
            if len(parcalar) == 1:                      # func f(a, b C.int): tür sonra gelir
                bekleyen.append(parcalar[0])
                continue
            for b in bekleyen:
                girdiler.append((b, parcalar[1]))
            bekleyen = []
            girdiler.append((parcalar[0], parcalar[1]))
        if bekleyen:                                    # adsız girdiler: func f(C.int, C.int)
            girdiler += [("", b) for b in bekleyen]
        ogeler.append(_girdi_ogeleri(ad, girdiler, donus, _go_turu))
    return _c_kopru_yaz(kitaplik, "go", ogeler)


def _swift_turu(t: str, donus: bool) -> Optional[str]:
    t = " ".join(t.split()).rstrip("!")
    opsiyonel = t.endswith("?")
    t = t.rstrip("?")
    if re.fullmatch(r"Unsafe(?:Mutable)?Pointer<\s*(?:CChar|Int8|UInt8|CUnsignedChar)\s*>", t):
        return "yazı"
    if t.startswith(("Unsafe", "OpaquePointer", "@convention(c)")) or t.startswith("("):
        return "adres" if t != "()" else ("yok" if donus else None)
    if opsiyonel:
        return "atla:isteğe bağlı (?) değer C'den geçemez"
    if t in ("String", "Character") or t.startswith(("[", "Array")):
        return "atla:Swift yazısı/dizisi C'den geçemez, UnsafePointer<CChar> kullanın"
    return _temel_tur(t, donus)


def swift_koprusu(metin: str, kitaplik: str) -> str:
    """`@_cdecl("ad") public func ad(_ x: Int32) -> Int32` (Swift 6: `@c`, `@c(ad)`)."""
    metin = _yorumsuz_rust(metin)
    ogeler = []
    desen = re.compile(r'@(?:_cdecl\s*\(\s*"([^"]+)"\s*\)|c(?:\s*\(\s*(\w+)\s*\))?(?=\s))\s*'
                       r"(?:@\w+(?:\([^)]*\))?\s*)*(?:(?:public|internal|open|final|static|nonisolated)\s+)*"
                       r"func\s+(\w+)\s*\(")
    for m in desen.finditer(metin):
        ad = m.group(1) or m.group(2) or m.group(3)
        ac = m.end() - 1
        kapa = _parantez_sonu(metin, ac)
        govde = metin.find("{", kapa)
        sonra = metin[kapa + 1:govde]
        dm = re.search(r"->\s*(.+)$", sonra.strip(), re.S)
        girdiler = []
        for p in _ts_ust_bol(metin[ac + 1:kapa], ","):
            p = p.strip()
            if not p:
                continue
            adlar, _, tur = p.partition(":")
            tur = re.sub(r"=.*$", "", tur).strip()
            girdiler.append((adlar.split()[-1] if adlar.split() else "", tur))
        ogeler.append(_girdi_ogeleri(ad, girdiler, dm.group(1).strip() if dm else "", _swift_turu))
    return _c_kopru_yaz(kitaplik, "swift", ogeler)


def _kaynak_dosyalari(kaynak: str, uzanti: str) -> List[str]:
    if os.path.isdir(kaynak):
        dosyalar = []
        for kok, klasorler, adlar in os.walk(kaynak):
            klasorler[:] = [k for k in klasorler if k not in ("target", "zig-out", ".zig-cache",
                                                                "zig-cache", ".build", "vendor", ".git")]
            dosyalar += [os.path.join(kok, a) for a in sorted(adlar) if a.endswith(uzanti)]
        return dosyalar
    return [kaynak]


def _rust_kitaplik_adi(kaynak: str) -> Optional[str]:
    """Cargo.toml'daki [lib] name ya da [package] name (- → _)."""
    dizin = kaynak if os.path.isdir(kaynak) else os.path.dirname(os.path.abspath(kaynak))
    for _ in range(3):
        yol = os.path.join(dizin, "Cargo.toml")
        if os.path.isfile(yol):
            with open(yol, encoding="utf-8", errors="replace") as f:
                metin = f.read()
            bolum, adlar = "", {}
            for satir in metin.splitlines():
                satir = satir.strip()
                bm = re.match(r"\[(\w+)\]", satir)
                if bm:
                    bolum = bm.group(1)
                am = re.match(r'name\s*=\s*"([^"]+)"', satir)
                if am and bolum in ("lib", "package"):
                    adlar.setdefault(bolum, am.group(1))
            ad = adlar.get("lib") or adlar.get("package")
            return ad.replace("-", "_") if ad else None
        dizin = os.path.dirname(dizin)
    return None


_KAYNAK_DILLERI = {".rs": ("rust", rust_koprusu), ".zig": ("zig", zig_koprusu),
                   ".go": ("go", go_koprusu), ".swift": ("swift", swift_koprusu)}


def kaynak_koprusu(dil: str, kaynak: str, kitaplik: Optional[str] = None) -> str:
    """turkod köprü rust|zig|go|swift <dosya ya da klasör>: dosyalar okunup tek köprü yapılır."""
    uzanti = next(u for u, (d, _f) in _KAYNAK_DILLERI.items() if d == dil)
    islev = _KAYNAK_DILLERI[uzanti][1]
    dosyalar = _kaynak_dosyalari(kaynak, uzanti)
    if not dosyalar:
        raise LookupError(f"\"{kaynak}\" içinde {uzanti} dosyası yok.")
    metin = ""
    for d in dosyalar:
        with open(d, encoding="utf-8-sig", errors="replace") as f:
            metin += f.read() + "\n"
    if not kitaplik:
        kitaplik = (_rust_kitaplik_adi(kaynak) if dil == "rust" else None) or (
            os.path.basename(os.path.abspath(kaynak)) if os.path.isdir(kaynak)
            else os.path.splitext(os.path.basename(kaynak))[0])
    sonuc = islev(metin, kitaplik)
    if "\nkomut " not in sonuc and "\ndeğer " not in sonuc:
        isaretler = {"rust": '#[no_mangle] pub extern "C" fn', "zig": "export fn",
                     "go": "//export Ad", "swift": '@_cdecl("ad")'}
        raise LookupError(f"{_DIL_ADLARI[dil]} kaynağında C ile dışa açılan işlev bulunamadı "
                          f"({isaretler[dil]} ile işaretlenmiş olmalı).")
    return sonuc


# ------------------------------------------------------------------ Java ve .NET
# Sınıflar ortak bir biçime çevrilir, köprü bu biçimden yazılır:
# {"ad": kısa ad, "yol": hedefe göre yol, "kurucular": [imza], "statik": {ad: [imza]},
#  "ornek": {ad: [imza]}, "statik_alan": {ad: tür}, "alan": {ad: tür}}; imza = (girdiler, dönüş).
def _girdi(ad: str, tur: str) -> dict:
    return {"ad": ad, "tur": tur, "secimli": False, "coklu": False}


def _yansima_koprusu(siniflar: List[dict], hedef_dil: str, hedef: str, kaynak: str) -> str:
    adlandirici = _Adlandirici()
    turler: Dict[str, str] = {}
    kucuk: Dict[str, str] = {}
    for c in siniflar:
        tr, _ = adlandirici.ad(c["ad"], fiil_olabilir=False)
        turler[c["ad"]] = _buyuk_bas(tr)
        kucuk[c["ad"]] = tr

    def tur_coz(t: str) -> str:
        return turler.get(t[5:], "herhangi") if t.startswith("sınıf:") else t

    kok = hedef.split(".")[-1] if len(siniflar) != 1 else siniflar[0]["ad"]
    kopru_adi = sozlukle_cevir(kok, False) or kok.lower()
    if not _gecerli_ad(kopru_adi):
        kopru_adi = "kitaplık"
    satirlar = [f"-- {kaynak} için TYD köprüsü ({'Java' if hedef_dil == 'java' else '.NET'}). turkod "
                "köprü ile üretildi; adları değiştirebilirsin.", f"köprü {kopru_adi}", f'{hedef_dil} "{hedef}"', ""]
    tur_satirlari: List[str] = []
    tek = len(siniflar) == 1

    def imza_yaz(imzalar, kapsam):
        imzalar = [([dict(g, tur=tur_coz(g["tur"])) for g in gl], tur_coz(d)) for gl, d in imzalar]
        gl, donus = _ts_birlestir(imzalar)
        for i, g in enumerate(gl):                    # Java'da girdi adı yoksa (arg0): x, y, z ...
            if re.fullmatch(r"arg\d+", g["ad"]) or not _gecerli_ad(g["ad"]):
                g["ad"] = ("x", "y", "z")[i] if i < 3 else f"x{i + 1}"
        return _ts_girdi_yaz(gl, adlandirici, kapsam), donus

    def isaret(satir, cevrildi):
        return satir + ("" if cevrildi else "    -- Türkçesi yok")

    for c in siniflar:
        tr, yol = turler[c["ad"]], c["yol"]

        def ust_ad(ad, fiil):
            if tek:
                return adlandirici.ad(ad, fiil_olabilir=fiil)
            a = sozlukle_cevir(ad, fiil)
            if _gecerli_ad(a) and kucuk[c["ad"]] != c["ad"]:
                return f"{kucuk[c['ad']]}_{a}", True
            return f"{c['ad']}_{ad}", False

        if c["kurucular"]:
            g, _d = imza_yaz([(gl, f"sınıf:{c['ad']}") for gl, _x in c["kurucular"]], f"girdi:{tr}")
            satirlar.append(f"komut {tr}({g}) -> {tr} = {yol}")
        for ad, t in sorted(c["statik_alan"].items()):
            utr, cevrildi = ust_ad(ad, False)
            satirlar.append(isaret(f"değer {utr}: {tur_coz(t)} = {yol}.{ad}", cevrildi))
        for ad, imzalar in sorted(c["statik"].items()):
            utr, cevrildi = ust_ad(ad, True)
            g, donus = imza_yaz(imzalar, f"girdi:{utr}")
            satirlar.append(isaret(f"komut {utr}({g}) -> {donus} = {yol}.{ad}", cevrildi))
        if c["ornek"] or c["alan"] or c["kurucular"]:
            tur_satirlari += ["", f"tür {tr}" + (f" = {c['ad']}" if tr != c["ad"] else "")]
            for ad, t in sorted(c["alan"].items()):
                utr, cevrildi = adlandirici.ad(ad, kapsam=f"tür:{tr}", fiil_olabilir=False)
                tur_satirlari.append(isaret(f"    özellik {utr}: {tur_coz(t)}" + (f" = {ad}" if utr != ad else ""),
                                            cevrildi))
            for ad, imzalar in sorted(c["ornek"].items()):
                utr, cevrildi = adlandirici.ad(ad, kapsam=f"tür:{tr}")
                g, donus = imza_yaz(imzalar, f"girdi:{tr}.{utr}")
                tur_satirlari.append(isaret(f"    komut {utr}({g}) -> {donus}" + (f" = {ad}" if utr != ad else ""),
                                            cevrildi))
    cevrilmeyen = sum(1 for x in satirlar + tur_satirlari if x.endswith("-- Türkçesi yok"))
    if cevrilmeyen:
        satirlar.insert(1, f"-- {cevrilmeyen} adın Türkçesi bulunamadı; o adlar İngilizce kaldı.")
    return "\n".join(satirlar + tur_satirlari) + "\n"


def _ortak_on(adlar: List[str]) -> str:
    """Tam adların ortak paketi / ad alanı (ornek.alt.A, ornek.B → ornek)."""
    parcalar = [a.split(".")[:-1] for a in adlar]
    ortak = []
    for kume in zip(*parcalar):
        if len(set(kume)) != 1:
            break
        ortak.append(kume[0])
    return ".".join(ortak)


_JAVA_TURLER = {"int": "sayı", "long": "sayı", "short": "sayı", "byte": "sayı", "double": "sayı",
                "float": "sayı", "boolean": "mantık", "char": "yazı", "void": "yok",
                "java.lang.Integer": "sayı", "java.lang.Long": "sayı", "java.lang.Short": "sayı",
                "java.lang.Byte": "sayı", "java.lang.Double": "sayı", "java.lang.Float": "sayı",
                "java.lang.Number": "sayı", "java.math.BigInteger": "sayı", "java.math.BigDecimal": "sayı",
                "java.lang.Boolean": "mantık", "java.lang.String": "yazı", "java.lang.Character": "yazı",
                "java.lang.CharSequence": "yazı"}


def java_koprusu(kaynak: str) -> str:
    """`turkod köprü java java.lang.Math` ya da `turkod köprü java hesap.jar`."""
    from . import calisma
    import zipfile
    if kaynak.lower().endswith(".jar"):
        if not os.path.isfile(kaynak):
            raise OSError(f"\"{kaynak}\" bulunamadı")
        with zipfile.ZipFile(kaynak) as z:
            adlar = [n[:-6].replace("/", ".") for n in z.namelist()
                     if n.endswith(".class") and "$" not in n and not n.startswith("META-INF")
                     and not n.endswith(("module-info.class", "package-info.class"))]
        dizin = os.path.dirname(os.path.abspath(kaynak))
    else:
        adlar, dizin = [kaynak], os.getcwd()
    ozet = {"hedefler": {"java": adlar[0] if adlar else "java.lang.Object"}, "dizin": dizin}
    try:
        calisma._java_kok(ozet)
    except ImportError as e:
        if "Java'da bulunamadı" not in str(e):
            raise
    import jpype
    yukleyici = ozet.get("_yukleyici")
    yinelenebilir = jpype.JClass("java.lang.Iterable").class_
    dizi_mi = jpype.JClass("java.lang.reflect.Modifier")
    tam_adlar = set(adlar)

    def tur(t) -> str:
        ad = str(t.getName())
        if ad in _JAVA_TURLER:
            return _JAVA_TURLER[ad]
        if t.isArray() and str(t.getComponentType().getName()) != "char":
            return "liste"
        if yinelenebilir.isAssignableFrom(t):
            return "liste"
        if ad in tam_adlar:
            return "sınıf:" + str(t.getSimpleName())
        return "herhangi"

    def girdiler(yontem):
        return [_girdi(str(p.getName()), tur(p.getType())) for p in yontem.getParameters()]

    siniflar = []
    for ad in adlar:
        try:
            jc = (jpype.JClass(ad, loader=yukleyici) if yukleyici else jpype.JClass(ad)).class_
        except Exception:
            continue
        if not dizi_mi.isPublic(jc.getModifiers()) or jc.isAnonymousClass():
            continue
        c = {"ad": str(jc.getSimpleName()), "tam": ad, "kurucular": [], "statik": {}, "ornek": {},
             "statik_alan": {}, "alan": {}}
        soyut = dizi_mi.isAbstract(jc.getModifiers()) or jc.isInterface()
        if not soyut:
            c["kurucular"] = [(girdiler(k), "") for k in jc.getConstructors()]
        for m in jc.getMethods():
            if str(m.getDeclaringClass().getName()) == "java.lang.Object" or m.isSynthetic() or m.isBridge():
                continue
            hedef = c["statik"] if dizi_mi.isStatic(m.getModifiers()) else c["ornek"]
            hedef.setdefault(str(m.getName()), []).append((girdiler(m), tur(m.getReturnType())))
        for f in jc.getFields():
            (c["statik_alan"] if dizi_mi.isStatic(f.getModifiers()) else c["alan"])[str(f.getName())] = tur(f.getType())
        siniflar.append(c)
    if not siniflar:
        raise LookupError(f"\"{kaynak}\" içinde herkese açık bir Java sınıfı bulunamadı.")
    hedef = _ortak_on([c["tam"] for c in siniflar])
    if not hedef or not hedef.split(".")[-1][:1].islower():
        raise LookupError("Paketsiz Java sınıfları köprüye bağlanamaz; sınıfları bir pakete koyun "
                          "(package ornek;).")
    for c in siniflar:
        c["yol"] = c["tam"][len(hedef) + 1:]
    return _yansima_koprusu(siniflar, "java", hedef, os.path.basename(kaynak))


_DOTNET_TURLER = {"System.Int32": "sayı", "System.Int64": "sayı", "System.Int16": "sayı",
                  "System.Byte": "sayı", "System.SByte": "sayı", "System.UInt16": "sayı",
                  "System.UInt32": "sayı", "System.UInt64": "sayı", "System.Double": "sayı",
                  "System.Single": "sayı", "System.Decimal": "sayı", "System.Boolean": "mantık",
                  "System.String": "yazı", "System.Char": "yazı", "System.Void": "yok",
                  "System.IntPtr": "sayı", "System.UIntPtr": "sayı", "System.Half": "sayı",
                  "System.Numerics.BigInteger": "sayı", "System.Int128": "sayı", "System.UInt128": "sayı"}


def dotnet_koprusu(kaynak: str) -> str:
    """`turkod köprü dotnet System.Math` ya da `turkod köprü dotnet Hesap.dll`."""
    from . import calisma
    if kaynak.lower().endswith(".dll"):
        if not os.path.isfile(kaynak):
            raise OSError(f"\"{kaynak}\" bulunamadı")
        calisma._dotnet_kok({"hedefler": {"dotnet": "System"}, "dizin": ""})
        import clr
        from System.Reflection import Assembly                      # type: ignore
        clr.AddReference(os.path.abspath(kaynak))
        turler = [t for t in Assembly.LoadFrom(os.path.abspath(kaynak)).GetExportedTypes()
                  if not t.IsNested]
    else:
        nesne = calisma._dotnet_kok({"hedefler": {"dotnet": kaynak}, "dizin": os.getcwd()})
        import clr
        turler = [clr.GetClrType(nesne)]
    from System.Reflection import BindingFlags                      # type: ignore
    from System import Type                                         # type: ignore
    yinelenebilir = Type.GetType("System.Collections.IEnumerable")
    tam_adlar = {str(t.FullName) for t in turler}

    def tur(t) -> str:
        ad = str(t.FullName or t.Name)
        if ad in _DOTNET_TURLER:
            return _DOTNET_TURLER[ad]
        if t.IsArray or yinelenebilir.IsAssignableFrom(t):
            return "liste"
        if ad in tam_adlar:
            return "sınıf:" + str(t.Name)
        if t.IsEnum:
            return "sayı"
        return "herhangi"

    def girdiler(yontem):
        return [_girdi(str(p.Name), tur(p.ParameterType)) for p in yontem.GetParameters()]

    bayrak = BindingFlags.Public | BindingFlags.DeclaredOnly
    siniflar = []
    for t in turler:
        if t.IsGenericTypeDefinition:
            continue
        c = {"ad": str(t.Name), "tam": str(t.FullName), "kurucular": [], "statik": {}, "ornek": {},
             "statik_alan": {}, "alan": {}}
        if not (t.IsAbstract or t.IsInterface):
            c["kurucular"] = [(girdiler(k), "") for k in t.GetConstructors()]
        for kapsam, statik in ((BindingFlags.Static, True), (BindingFlags.Instance, False)):
            for m in t.GetMethods(bayrak | kapsam):
                if m.IsSpecialName or m.IsGenericMethodDefinition:
                    continue
                (c["statik"] if statik else c["ornek"]).setdefault(str(m.Name), []).append(
                    (girdiler(m), tur(m.ReturnType)))
            for o in list(t.GetProperties(bayrak | kapsam)) + list(t.GetFields(bayrak | kapsam)):
                if getattr(o, "IsSpecialName", False):
                    continue
                ot = o.PropertyType if hasattr(o, "PropertyType") else o.FieldType
                (c["statik_alan"] if statik else c["alan"])[str(o.Name)] = tur(ot)
        siniflar.append(c)
    if not siniflar:
        raise LookupError(f"\"{kaynak}\" içinde herkese açık bir .NET türü bulunamadı.")
    hedef = _ortak_on([c["tam"] for c in siniflar])
    if not hedef:
        raise LookupError("Ad alanı olmayan .NET türleri köprüye bağlanamaz; türleri bir ad alanına koyun.")
    for c in siniflar:
        c["yol"] = c["tam"][len(hedef) + 1:]
    return _yansima_koprusu(siniflar, "dotnet", hedef, os.path.basename(kaynak))


# ------------------------------------------------------------------ komut
def _yedekle(yol, yeni) -> Optional[str]:
    """Var olan köprü dosyası (elle düzeltilmiş olabilir) değişecekse önce kopyası saklanır; kopyanın yolu."""
    if not os.path.exists(yol):
        return None
    with open(yol, "rb") as f:
        eski = f.read()
    if eski.replace(b"\r\n", b"\n") == yeni.encode("utf-8"):
        return None
    kok, uzanti = os.path.splitext(yol)
    n = 1
    while os.path.exists(yedek := f"{kok}.yedek{n if n > 1 else ''}{uzanti}"):
        n += 1
    with open(yedek, "xb") as f:
        f.write(eski)
    return yedek


def kopru_komutu(argv, yaz=print) -> int:
    """turkod köprü python <modül> | dts <dosya.d.ts> [--paket AD] | c <başlık.h> [--kitaplık AD]
    [--çıktı DOSYA]"""
    argv = list(argv)
    if len(argv) < 2 or argv[0] not in ("python", "dts", "c", "java", "dotnet") + tuple(_DIL_ADLARI):
        yaz("Kullanım: turkod köprü python <modül> [--çıktı DOSYA]")
        yaz("          turkod köprü dts <dosya.d.ts> [--paket AD] [--çıktı DOSYA]")
        yaz("          turkod köprü c <başlık.h> [--kitaplık AD] [--çıktı DOSYA]")
        yaz("          turkod köprü java <sınıf | dosya.jar> [--çıktı DOSYA]")
        yaz("          turkod köprü dotnet <tür | dosya.dll> [--çıktı DOSYA]")
        yaz("          turkod köprü rust|zig|go|swift <dosya | klasör> [--kitaplık AD] [--çıktı DOSYA]")
        yaz("  Başka bir dildeki kitaplık için Türkçe köprü (.tydk) yapar; TYD'de")
        yaz('  kullan "dosya.tydk" ile kullanılır.')
        return 0 if argv[:1] in ([], ["--yardim"], ["--yardım"], ["-h"]) else 1
    tur, kaynak, ayar, i = argv[0], argv[1], {}, 2
    while i < len(argv):
        secenek = {"--çıktı": "cikti", "--cikti": "cikti", "--paket": "paket", "--kitaplık": "paket",
                   "--kitaplik": "paket"}.get(argv[i])
        if secenek and i + 1 < len(argv):
            ayar[secenek] = argv[i + 1]
            i += 2
        else:
            yaz(f"[HATA] Anlaşılmayan seçenek: {argv[i]}")
            return 1
    try:
        if tur == "python":
            metin = python_koprusu(kaynak)
        elif tur == "java":
            metin = java_koprusu(kaynak)
        elif tur == "dotnet":
            metin = dotnet_koprusu(kaynak)
        elif tur in _DIL_ADLARI:
            metin = kaynak_koprusu(tur, kaynak, ayar.get("paket"))
        elif tur == "c" and os.path.splitext(kaynak)[1].lower() in _KAYNAK_DILLERI:
            metin = kaynak_koprusu(_KAYNAK_DILLERI[os.path.splitext(kaynak)[1].lower()][0], kaynak,
                                   ayar.get("paket"))
        elif tur == "c":
            with open(kaynak, encoding="utf-8-sig", errors="replace") as f:
                h = f.read()
            metin = h_koprusu(h, ayar.get("paket") or os.path.splitext(os.path.basename(kaynak))[0])
        else:
            with open(kaynak, encoding="utf-8-sig") as f:
                ts = f.read()
            paket = ayar.get("paket") or os.path.basename(kaynak).split(".")[0]
            metin = dts_koprusu(ts, paket)
    except (ImportError, LookupError) as e:
        if tur == "python" and isinstance(e, ModuleNotFoundError):
            yaz(f'[HATA] "{kaynak}" adında bir Python kütüphanesi kurulu değil. Kurmak için: pip yükle {kaynak}')
        else:
            yaz(f"[HATA] {e}")
        return 1
    except OSError as e:
        yaz(f"[HATA] Dosya okunamadı: {e}")
        return 1
    from .kopru import coz
    k, hatalar = coz(metin)
    cikti = ayar.get("cikti") or f"{k.ad or 'kopru'}.tydk"
    try:
        yedek = _yedekle(cikti, metin)
        with open(cikti, "w", encoding="utf-8", newline="\n") as f:
            f.write(metin)
    except OSError as e:
        yaz(f"[HATA] Köprü dosyası yazılamadı: {e}")
        return 1
    cevrilmeyen = metin.count("-- Türkçesi yok")
    yaz(f"[KÖPRÜ] {os.path.abspath(cikti)}")
    if yedek:
        yaz(f"  Bu adda bir dosya zaten vardı; eskisini sakladım: {os.path.basename(yedek)}")
        yaz("  İçinde elle düzelttiğin satırlar varsa oradan yeni dosyaya geçir.")
    yaz(f"  {len(k.uyeler)} komut/değer, {len(k.turler)} tür; "
        + (f"{cevrilmeyen} adın Türkçesi bulunamadı (dosyada işaretli)." if cevrilmeyen
           else "bütün adlar Türkçe."))
    yaz(f'  Kullanmak için: kullan "{os.path.basename(cikti)}" olarak {k.ad}')
    for satir, mesaj in hatalar[:5]:
        yaz(f"  [UYARI] {satir}. satır: {mesaj}")
    return 0
