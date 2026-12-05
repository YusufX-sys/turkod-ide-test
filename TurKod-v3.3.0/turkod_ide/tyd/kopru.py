"""TYD köprüsü: yabancı bir kitaplığın Türkçe sözleşmesi (`.tydk` dosyası).

Köprü, başka bir dildeki (Python, JavaScript, Godot, Dart) kitaplığın adlarını,
girdilerini ve türlerini Türkçe adlarla tanımlar. Denetçi köprüyle yapılan çağrıları
program çalışmadan önce denetler; üreticiler Türkçe adları hedef dildeki adlara çevirir.

    -- colorsys için köprü
    köprü renk_dönüşümleri
    python colorsys
    komut kym_den_tdp_ye(k: sayı, y: sayı, m: sayı) -> liste = rgb_to_hsv
    değer pi: sayı = pi
    tür Yanıt = Response
        özellik metin: yazı = text
        komut veri() -> herhangi = json

Girdi: `ad[?|...][: tür][= yabancı_ad]` (`?` seçimli, `...` sınırsız). Satır sonundaki
`= ad` yabancı dildeki adı verir; verilmezse Türkçe adın kendisi kullanılır.
Tasarım: docs/superpowers/specs/2026-12-05-tyd-kopru-design.md
"""
import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

TEMEL_TURLER = ("sayı", "yazı", "mantık", "liste", "herhangi", "yok")
HEDEFLER = ("python", "javascript", "godot", "dart", "tyd")

# Anahtar kelimelerin ASCII yazımları da olur (TYD'deki gibi).
_ANAHTAR = {"köprü": "köprü", "kopru": "köprü", "komut": "komut", "değer": "değer",
            "deger": "değer", "tür": "tür", "tur": "tür", "özellik": "özellik",
            "ozellik": "özellik"}
_TR_AD = r"[^\W\d]\w*"
_YABANCI = r"[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*"
_KOMUT = re.compile(rf"^({_TR_AD})\s*\((.*)\)\s*(?:->\s*({_TR_AD}))?\s*(?:=\s*({_YABANCI}))?$")
_DEGER = re.compile(rf"^({_TR_AD})\s*(?::\s*({_TR_AD}))?\s*(?:=\s*({_YABANCI}))?$")
_GIRDI = re.compile(rf"^({_TR_AD})\s*(\?|\.\.\.)?\s*(?::\s*({_TR_AD}))?\s*(?:=\s*({_YABANCI}))?$")
_TUR = re.compile(rf"^({_TR_AD})\s*(?:=\s*({_YABANCI}))?$")

KOPRU_KLASORU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kopruler")


@dataclass
class Girdi:
    ad: str
    tur: str = "herhangi"
    secimli: bool = False
    coklu: bool = False
    yabanci: str = ""
    yalniz_adli: bool = False        # `*`tan sonra: yalnızca adıyla verilir


@dataclass
class Uye:
    ad: str
    cesit: str                       # "komut" | "değer" | "özellik"
    yabanci: str
    tur: str = "herhangi"            # değer/özellik türü ya da komutun dönüşü
    girdiler: List[Girdi] = field(default_factory=list)
    satir: int = 0
    serbest_adli: bool = False       # `**`: her adlı girdi olur

    def imza(self):
        """Denetçinin beklediği imza: (en az, en çok, dönüş, izinli adlı girdiler, girdiler)."""
        konumlu = [g for g in self.girdiler if not g.yalniz_adli]
        enaz = sum(1 for g in konumlu if not g.secimli and not g.coklu)
        coklu = any(g.coklu for g in konumlu)
        adlar = None if self.serbest_adli else {g.ad for g in self.girdiler if not g.coklu}
        return (enaz, None if coklu else len(konumlu), self.tur, adlar, self.girdiler)


@dataclass
class KopruTuru:
    ad: str
    yabanci: str
    uyeler: Dict[str, Uye] = field(default_factory=dict)


@dataclass
class Kopru:
    ad: str = ""
    hedefler: Dict[str, str] = field(default_factory=dict)
    uyeler: Dict[str, Uye] = field(default_factory=dict)
    turler: Dict[str, KopruTuru] = field(default_factory=dict)
    dosya: str = ""
    kapi: bool = False               # Python kapısının yerleşik köprüsü: köprüde olmayan ad uyarıdır

    def yabanci_adlar(self, tur: Optional[str] = None) -> Dict[str, str]:
        """yabancı ad → Türkçe ad (yabancı adı yazana Türkçesini önermek için)."""
        uyeler = self.turler[tur].uyeler if tur else self.uyeler
        return {u.yabanci: u.ad for u in uyeler.values() if u.yabanci != u.ad}

    def ozet(self) -> dict:
        """Çalışma kitaplığına (calisma.py `_tyd_kopru`) verilen sade sözlük."""
        def uyeler(t):
            return {u.ad: [u.yabanci, u.cesit, [g.yabanci for g in u.girdiler if not g.coklu],
                           [g.ad for g in u.girdiler if not g.coklu], u.tur]
                    for u in t.values()}
        return {"ad": self.ad, "hedefler": dict(self.hedefler), "uyeler": uyeler(self.uyeler),
                "turler": {t.ad: uyeler(t.uyeler) for t in self.turler.values()}}


def _yorumu_at(satir: str) -> str:
    """Yorum TYD'deki gibi "-- " ile başlar ("#" de olur)."""
    tirnak = False
    for i, c in enumerate(satir):
        if c == '"':
            tirnak = not tirnak
        elif not tirnak and (c == "#" or (satir.startswith("--", i)
                                          and (i + 2 >= len(satir) or satir[i + 2] in " 	"))):
            return satir[:i]
    return satir


def _girdileri_coz(metin: str, hatalar, satir_no) -> Optional[List[Girdi]]:
    girdiler: List[Girdi] = []
    if not metin.strip():
        return girdiler
    yalniz_adli = False
    for parca in metin.split(","):
        if parca.strip() in ("*", "**"):
            if parca.strip() == "**":
                girdiler.append(Girdi("**", coklu=True, yalniz_adli=True))
            yalniz_adli = True
            continue
        m = _GIRDI.match(parca.strip())
        if not m:
            hatalar.append((satir_no, f"\"{parca.strip()}\" girdisini anlayamadım; "
                                      "ad: tür biçiminde yazın."))
            return None
        ad, isaret, tur, yabanci = m.groups()
        if yalniz_adli and isaret != "?":
            hatalar.append((satir_no, f"* işaretinden sonraki \"{ad}\" girdisi seçimli olmalı: {ad}?"))
            return None
        girdiler.append(Girdi(ad, tur or "herhangi", isaret == "?", isaret == "...", yabanci or ad,
                              yalniz_adli))
        if isaret == "...":
            yalniz_adli = True             # sınırsız girdiden sonrakiler yalnızca adıyla verilir
    sira = [0 if not (g.secimli or g.coklu) else 1 if g.secimli else 2
            for g in girdiler if not g.yalniz_adli]
    if sira != sorted(sira) or sira.count(2) > 1:
        hatalar.append((satir_no, "Önce zorunlu girdiler, sonra seçimli (?) girdiler, en sonda "
                                  "bir sınırsız (...) girdi gelir."))
        return None
    return girdiler


def coz(metin: str, dosya: str = "") -> Tuple[Kopru, List[Tuple[int, str]]]:
    """Köprü dosyasını okur. Döndürür: (köprü, [(satır, ileti), ...])."""
    k = Kopru(dosya=dosya)
    hatalar: List[Tuple[int, str]] = []
    tur: Optional[KopruTuru] = None
    for no, ham in enumerate(metin.splitlines(), 1):
        satir = _yorumu_at(ham).rstrip()
        if not satir.strip():
            continue
        girintili = satir[:1] in (" ", "\t")
        if not girintili:
            tur = None
        kelime, _, kalan = satir.strip().partition(" ")
        kalan = kalan.strip()
        anahtar = _ANAHTAR.get(kelime)
        if girintili and tur is None:
            hatalar.append((no, "Girintili satırlar yalnızca bir tür bloğunun içinde olur."))
            continue
        if anahtar == "köprü" and not girintili:
            if not re.fullmatch(_TR_AD, kalan):
                hatalar.append((no, "Köprünün adı tek bir ad olmalı: köprü renk_dönüşümleri"))
            k.ad = kalan
        elif kelime in HEDEFLER and not girintili:
            if not kalan:
                hatalar.append((no, f"{kelime} karşılığının adı eksik."))
            k.hedefler[kelime] = kalan.strip('"')
        elif anahtar == "komut":
            m = _KOMUT.match(kalan)
            if not m:
                hatalar.append((no, "Komutu anlayamadım; örnek: komut ad(x: sayı) -> sayı = name"))
                continue
            ad, girdi_metni, donus, yabanci = m.groups()
            girdiler = _girdileri_coz(girdi_metni, hatalar, no)
            if girdiler is None:
                continue
            serbest = any(g.ad == "**" for g in girdiler)
            girdiler = [g for g in girdiler if g.ad != "**"]
            _ekle(tur.uyeler if tur else k.uyeler,
                  Uye(ad, "komut", yabanci or ad, donus or "herhangi", girdiler, no, serbest), hatalar)
        elif anahtar in ("değer", "özellik"):
            if (anahtar == "özellik") != girintili:
                hatalar.append((no, "özellik yalnızca bir tür bloğunda, değer yalnızca dışında olur."))
                continue
            m = _DEGER.match(kalan)
            if not m:
                hatalar.append((no, f"Anlayamadım; örnek: {anahtar} ad: sayı = name"))
                continue
            ad, t, yabanci = m.groups()
            _ekle(tur.uyeler if tur else k.uyeler,
                  Uye(ad, anahtar, yabanci or ad, t or "herhangi", [], no), hatalar)
        elif anahtar == "tür" and not girintili:
            m = _TUR.match(kalan)
            if not m:
                hatalar.append((no, "Türü anlayamadım; örnek: tür Yanıt = Response"))
                continue
            if m.group(1) in k.turler or m.group(1) in TEMEL_TURLER:
                hatalar.append((no, f"\"{m.group(1)}\" türü zaten var."))
            tur = KopruTuru(m.group(1), m.group(2) or m.group(1))
            k.turler[tur.ad] = tur
        else:
            hatalar.append((no, f"\"{kelime}\" ile başlayan satırı anlayamadım; köprü, "
                                f"{', '.join(HEDEFLER)}, komut, değer ya da tür olabilir."))
    if not k.ad:
        hatalar.append((1, "Köprünün adı yok; ilk satıra köprü <ad> yazın."))
    if not k.hedefler:
        hatalar.append((1, "Köprünün hangi kitaplığa bağlandığı yazılmamış; örnek: python colorsys"))
    gecerli = set(TEMEL_TURLER) | set(k.turler)
    for uyeler in [k.uyeler] + [t.uyeler for t in k.turler.values()]:
        for u in uyeler.values():
            for t in [u.tur] + [g.tur for g in u.girdiler]:
                if t not in gecerli:
                    hatalar.append((u.satir, f"\"{t}\" diye bir tür yok; "
                                             f"{', '.join(sorted(gecerli))} olabilir."))
    return k, hatalar


def _ekle(uyeler, u: Uye, hatalar):
    if u.ad in uyeler:
        hatalar.append((u.satir, f"\"{u.ad}\" iki kez tanımlanmış."))
    uyeler[u.ad] = u


def dosyadan(yol: str) -> Tuple[Optional[Kopru], List[Tuple[int, str]]]:
    try:
        with open(yol, encoding="utf-8-sig") as f:
            metin = f.read()
    except OSError:
        return None, [(1, "Dosya okunamadı.")]
    return coz(metin, yol)


_YERLESIK: Optional[Dict[str, str]] = None


def yerlesik_python(modul: str) -> Optional[Kopru]:
    """TürKod'la gelen, `python <modul>` hedefli köprü (kopruler/ klasörü) ya da None."""
    global _YERLESIK
    if _YERLESIK is None:
        _YERLESIK = {}
        if os.path.isdir(KOPRU_KLASORU):
            for ad in sorted(os.listdir(KOPRU_KLASORU)):
                if ad.endswith(".tydk"):
                    k, h = dosyadan(os.path.join(KOPRU_KLASORU, ad))
                    if k is not None and not h and "python" in k.hedefler:
                        _YERLESIK.setdefault(k.hedefler["python"], os.path.join(KOPRU_KLASORU, ad))
    yol = _YERLESIK.get(modul)
    return dosyadan(yol)[0] if yol else None
