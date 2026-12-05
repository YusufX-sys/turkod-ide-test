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


def sozlukle_cevir(ad: str, fiil_olabilir: bool = True) -> Optional[str]:
    """Sözcük sözcük çeviri; bir sözcük bile bilinmiyorsa None."""
    if ad.lower() in S.KALIPLAR:
        return S.KALIPLAR[ad.lower()]
    parcalar = sozcuklere_bol(ad)
    if not parcalar or any(p in S.EDATLAR for p in parcalar) or any(p.isdigit() for p in parcalar):
        return None
    if parcalar[0] in ("is", "has") and len(parcalar) > 1:
        govde = [_ad_cevir(p) for p in parcalar[1:]]
        if None in govde:
            return None
        if parcalar[0] == "has":
            return "_".join(govde) + "_var_mı"
        return "_".join(govde) + "_" + _soru_eki(govde[-1])
    if len(parcalar) == 1:
        return _ad_cevir(parcalar[0]) or (S.FIILLER.get(parcalar[0]) if fiil_olabilir else None)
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
            kume.add(yabanci)
            return yabanci, False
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
            tr, _ = adlandirici.ad(a)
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
            satir = f"değer {tr}: {_PY_TURLER[type(n)]}{esle}"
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


def _ts_turu(metin: str, turler: Dict[str, str]) -> str:
    t = (metin or "").strip()
    if not t:
        return "herhangi"
    if t.endswith("[]") or t.startswith(("Array<", "ReadonlyArray<")) or t.startswith("["):
        return "liste"
    secenekler = [p.strip() for p in t.split("|")]
    secenekler = [p for p in secenekler if p not in ("undefined", "null")] or secenekler
    if len(secenekler) > 1:
        sonuc = {_ts_turu(p, turler) for p in secenekler}
        return sonuc.pop() if len(sonuc) == 1 else "herhangi"
    t = secenekler[0]
    if t.startswith('"') or t.startswith("'"):
        return "yazı"
    if re.fullmatch(r"-?\d+(\.\d+)?", t):
        return "sayı"
    kok = t.split("<")[0].strip()
    return _TS_TURLER.get(kok) or turler.get(kok) or "herhangi"


def _ts_temizle(metin: str) -> str:
    metin = re.sub(r"/\*.*?\*/", "", metin, flags=re.S)
    return re.sub(r"//[^\n]*", "", metin)


def _parantez_sonu(metin: str, bas: int, ac="(", kapa=")") -> int:
    derinlik = 0
    for i in range(bas, len(metin)):
        if metin[i] == ac:
            derinlik += 1
        elif metin[i] == kapa:
            derinlik -= 1
            if derinlik == 0:
                return i
    return len(metin) - 1


def _ts_bol(metin: str) -> List[str]:
    """Virgülle ayırır (iç içe <>, (), {}, [] içindekiler bölünmez)."""
    parcalar, derinlik, bas = [], 0, 0
    for i, c in enumerate(metin):
        if c in "<({[":
            derinlik += 1
        elif c in ">)}]":
            derinlik -= 1
        elif c == "," and derinlik == 0:
            parcalar.append(metin[bas:i])
            bas = i + 1
    if metin[bas:].strip():
        parcalar.append(metin[bas:])
    return [p.strip() for p in parcalar if p.strip()]


def _ts_girdiler(metin, turler, adlandirici, kapsam):
    girdiler = []
    for p in _ts_bol(metin):
        m = re.match(r"^(\.\.\.)?\s*([A-Za-z_$][\w$]*)\s*(\?)?\s*(?::\s*(.+))?$", p, re.S)
        if not m:
            girdiler.append("girdi?: herhangi")
            continue
        coklu, ad, secimli, tur = m.groups()
        tr, _ = adlandirici.ad(ad, kapsam=kapsam, fiil_olabilir=False)
        esle = f" = {ad}" if tr != ad else ""
        tyd_tur = "herhangi" if coklu else _ts_turu(tur or "", turler)
        girdiler.append(f"{tr}{'...' if coklu else '?' if secimli or '=' in p else ''}: {tyd_tur}{esle}")
    # Seçimliden sonra zorunlu gelemez: TypeScript'te olmaz ama yine de sıralanır.
    return girdiler


_TS_IMZA = re.compile(r"^([A-Za-z_$][\w$]*)\s*(<[^(]*>)?\s*\(")


def _ts_uye(govde: str, turler, adlandirici, tur_adi) -> List[str]:
    satirlar = []
    i = 0
    govde = govde.strip()
    while i < len(govde):
        kalan = govde[i:].lstrip(" \t\r\n;,")
        i = len(govde) - len(kalan)
        if not kalan:
            break
        kalan_temiz = re.sub(r"^(?:public|static|readonly|abstract|declare|async|get|set)\s+", "", kalan)
        atlanan = len(kalan) - len(kalan_temiz)
        m = _TS_IMZA.match(kalan_temiz)
        if m:
            ad = m.group(1)
            ac = i + atlanan + m.end() - 1
            kapa = _parantez_sonu(govde, ac)
            sonra = govde[kapa + 1:]
            dm = re.match(r"\s*:\s*([^;\n]+)", sonra)
            donus = _ts_turu(dm.group(1), turler) if dm else "herhangi"
            son = kapa + 1 + (dm.end() if dm else 0)
            if ad != "constructor":
                tr, cevrildi = adlandirici.ad(ad, kapsam=f"tür:{tur_adi}")
                g = _ts_girdiler(govde[ac + 1:kapa], turler, adlandirici, f"girdi:{tur_adi}.{tr}")
                esle = f" = {ad}" if tr != ad else ""
                satirlar.append(f"    komut {tr}({', '.join(g)}) -> {donus}{esle}"
                                + ("" if cevrildi else "    -- Türkçesi yok"))
            i = son
            continue
        pm = re.match(r"^([A-Za-z_$][\w$]*)\s*\??\s*:\s*([^;\n]+)", kalan_temiz)
        if pm:
            ad = pm.group(1)
            tr, cevrildi = adlandirici.ad(ad, kapsam=f"tür:{tur_adi}", fiil_olabilir=False)
            esle = f" = {ad}" if tr != ad else ""
            satirlar.append(f"    özellik {tr}: {_ts_turu(pm.group(2), turler)}{esle}"
                            + ("" if cevrildi else "    -- Türkçesi yok"))
            i += atlanan + pm.end()
            continue
        satir_sonu = kalan.find("\n")
        i += len(kalan) if satir_sonu < 0 else satir_sonu + 1
    return satirlar


def dts_koprusu(metin: str, paket: str) -> str:
    metin = _ts_temizle(metin)
    adlandirici = _Adlandirici()
    turler: Dict[str, str] = {}
    for m in re.finditer(r"\b(?:class|interface)\s+([A-Za-z_$][\w$]*)", metin):
        tr, _ = adlandirici.ad(m.group(1))
        turler[m.group(1)] = _buyuk_bas(tr)
    kopru_adi = sozlukle_cevir(re.sub(r"[^\w]", "_", paket.split("/")[-1]), False) \
        or re.sub(r"\W", "_", paket.split("/")[-1])
    if not _gecerli_ad(kopru_adi):
        kopru_adi = "kitaplık"
    satirlar = [f"-- {paket} için TYD köprüsü (.d.ts'ten). turkod köprü ile üretildi; "
                "adları değiştirebilirsin.", f"köprü {kopru_adi}", f"javascript {paket}", ""]
    tur_satirlari: List[str] = []
    cevrilmeyen = 0
    for m in re.finditer(r"\bexport\s+(?:declare\s+)?(?:default\s+)?(function|const|let|var|class|interface)\s+"
                         r"([A-Za-z_$][\w$]*)", metin):
        tur, ad = m.group(1), m.group(2)
        sonra = metin[m.end():]
        if tur == "function":
            ac = m.end() + sonra.index("(")
            kapa = _parantez_sonu(metin, ac)
            dm = re.match(r"\s*:\s*([^;\n{]+)", metin[kapa + 1:])
            tr, cevrildi = adlandirici.ad(ad)
            g = _ts_girdiler(metin[ac + 1:kapa], turler, adlandirici, f"girdi:{tr}")
            esle = f" = {ad}" if tr != ad else ""
            satir = (f"komut {tr}({', '.join(g)}) -> "
                     f"{_ts_turu(dm.group(1), turler) if dm else 'herhangi'}{esle}")
        elif tur in ("const", "let", "var"):
            dm = re.match(r"\s*:\s*([^;=\n]+)", sonra)
            tr, cevrildi = adlandirici.ad(ad, fiil_olabilir=False)
            esle = f" = {ad}" if tr != ad else ""
            satir = f"değer {tr}: {_ts_turu(dm.group(1), turler) if dm else 'herhangi'}{esle}"
        else:
            ac = m.end() + sonra.index("{")
            kapa = _parantez_sonu(metin, ac, "{", "}")
            tr = turler[ad]
            esle = f" = {ad}" if tr != ad else ""
            if tur == "class":
                cm = re.search(r"constructor\s*\(", metin[ac:kapa])
                g = []
                if cm:
                    cac = ac + cm.end() - 1
                    g = _ts_girdiler(metin[cac + 1:_parantez_sonu(metin, cac)], turler, adlandirici,
                                     f"girdi:{tr}")
                tur_satirlari += ["", f"komut {tr}({', '.join(g)}) -> {tr}{esle}"]
            else:
                tur_satirlari.append("")
            tur_satirlari.append(f"tür {tr}{esle}")
            tur_satirlari += _ts_uye(metin[ac + 1:kapa], turler, adlandirici, tr)
            continue
        if not cevrildi:
            cevrilmeyen += 1
            satir += "    -- Türkçesi yok"
        satirlar.append(satir)
    cevrilmeyen += sum(1 for s in tur_satirlari if s.endswith("-- Türkçesi yok"))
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
