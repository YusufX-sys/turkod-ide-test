"""Köprüyü kendiliğinden çıkarır (turkod köprü python <modül> | turkod köprü dts <dosya>).

Python: modül `inspect` ile incelenir; imzalar ve tür ipuçları TYD türlerine çevrilir.
TypeScript: `.d.ts` bildirimleri (export function / const / class / interface) okunur.
Türkçe adlar önce TürKod'un kitaplık tablolarından, sonra kopru_sozluk.py'deki sözcüklerden
bulunur; çevrilemeyen ad olduğu gibi kalır ve dosyada "-- Türkçesi yok" diye işaretlenir.
Üretilen dosya elle düzeltilebilir; köprü biçimi: kopru.py.
"""
import importlib
import inspect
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
                    imzalar.append((_ts_girdi_listesi(girdi, turler, g), _ts_turu(donus, turler, g)))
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
                    u["imzalar"].append((_ts_girdi_listesi(girdi, turler, g), _ts_turu(donus, turler, g)))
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
                    u["imzalar"].append((gl, _ts_turu(fi[2], turler, fi[0])))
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
            islevler.setdefault(ad, []).append((_ts_girdi_listesi(girdi, turler, g), _ts_turu(donus, turler, g)))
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
                                                    _ts_turu(fi[2], turler, fi[0])))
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
    cevrilmeyen = sum(1 for s in satirlar + tur_satirlari if s.endswith("-- Türkçesi yok"))
    if cevrilmeyen:
        satirlar.insert(1, f"-- {cevrilmeyen} adın Türkçesi bulunamadı; o adlar İngilizce kaldı.")
    return "\n".join(satirlar + tur_satirlari) + "\n"


# ------------------------------------------------------------------ komut
def kopru_komutu(argv, yaz=print) -> int:
    """turkod köprü python <modül> | turkod köprü dts <dosya.d.ts> [--paket AD]  [--çıktı DOSYA]"""
    import os
    argv = list(argv)
    if len(argv) < 2 or argv[0] not in ("python", "dts"):
        yaz("Kullanım: turkod köprü python <modül> [--çıktı DOSYA]")
        yaz("          turkod köprü dts <dosya.d.ts> [--paket AD] [--çıktı DOSYA]")
        yaz("  Başka bir dildeki kitaplık için Türkçe köprü (.tydk) yapar; TYD'de")
        yaz('  kullan "dosya.tydk" ile kullanılır.')
        return 0 if argv[:1] in ([], ["--yardim"], ["--yardım"], ["-h"]) else 1
    tur, kaynak, ayar, i = argv[0], argv[1], {}, 2
    while i < len(argv):
        secenek = {"--çıktı": "cikti", "--cikti": "cikti", "--paket": "paket"}.get(argv[i])
        if secenek and i + 1 < len(argv):
            ayar[secenek] = argv[i + 1]
            i += 2
        else:
            yaz(f"[HATA] Anlaşılmayan seçenek: {argv[i]}")
            return 1
    try:
        if tur == "python":
            metin = python_koprusu(kaynak)
        else:
            with open(kaynak, encoding="utf-8-sig") as f:
                ts = f.read()
            paket = ayar.get("paket") or os.path.basename(kaynak).split(".")[0]
            metin = dts_koprusu(ts, paket)
    except ModuleNotFoundError:
        yaz(f'[HATA] "{kaynak}" adında bir Python kütüphanesi kurulu değil. Kurmak için: pip yükle {kaynak}')
        return 1
    except OSError as e:
        yaz(f"[HATA] Dosya okunamadı: {e}")
        return 1
    from .kopru import coz
    k, hatalar = coz(metin)
    cikti = ayar.get("cikti") or f"{k.ad or 'kopru'}.tydk"
    with open(cikti, "w", encoding="utf-8", newline="\n") as f:
        f.write(metin)
    cevrilmeyen = metin.count("-- Türkçesi yok")
    yaz(f"[KÖPRÜ] {os.path.abspath(cikti)}")
    yaz(f"  {len(k.uyeler)} komut/değer, {len(k.turler)} tür; "
        + (f"{cevrilmeyen} adın Türkçesi bulunamadı (dosyada işaretli)." if cevrilmeyen
           else "bütün adlar Türkçe."))
    yaz(f'  Kullanmak için: kullan "{os.path.basename(cikti)}" olarak {k.ad}')
    for satir, mesaj in hatalar[:5]:
        yaz(f"  [UYARI] {satir}. satır: {mesaj}")
    return 0
