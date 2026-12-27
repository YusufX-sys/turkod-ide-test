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

Sonucu hemen gelmeyen (JavaScript'te Promise, Dart'ta Future döndüren) komutun başına
`eşzamansız` yazılır: `eşzamansız komut veri_al(adres: yazı) -> yazı = getData`. Web
sayfasında ve EXE'de bu komutu çağıran komutlar sonucu bekler (Python'da zaten beklenir).

C kapısı (`c "kitaplık"`): C, C++, Rust, Go, Zig ... kitaplıklarının dışarıya açtığı C işlevleri.
C'de sayının tam türü gerekir: tamsayı, uzun_tamsayı, işaretsiz, uzun_işaretsiz, ondalık,
tek_ondalık, mantık, yazı (UTF-8 char*), adres (gösterici), yok (void); C adları da olur
(int, int64_t, double, float, bool, char_p, void_p, void). Kitaplık adı uzantısız yazılır
(Windows'ta .dll, Linux'ta lib*.so, macOS'ta lib*.dylib aranır).
C köprüsünde ayrıca:
- dizi girdisi: tamsayı_dizisi, uzun_tamsayı_dizisi, ondalık_dizisi, tek_ondalık_dizisi,
  bayt_dizisi (TYD listesi C dizisi olarak verilir; C'nin yaptığı değişiklik listeye geri yazılır);
- geri çağrı: `geri_çağrı Karşılaştır(a: tamsayı, b: tamsayı) -> tamsayı` satırı, girdi türü
  olarak `Karşılaştır` (TYD komutu C'ye verilir);
- yapı (struct): `tür Nokta` bloğu, içinde sırayla `özellik x: ondalık` alanları; `Nokta` değer
  olarak, `Nokta_adresi` gösterici olarak geçer; `komut Nokta(x: ondalık, y: ondalık) -> Nokta = Nokta`
  yeni yapı kurar.

Java kapısı (`java "java.lang.Math"`) ve .NET kapısı (`dotnet "System.Math"`, C#, F#, VB):
karşılık bir sınıf ya da paket / ad alanıdır; üyeler Python köprüsündeki gibi yazılır. Java
için JPype ve Java 9+, .NET için pythonnet ve .NET gerekir (yalnızca Python'da; EXE'de Python
ile paketlenir). Köprünün klasöründeki .jar / .dll dosyaları kendiliğinden yüklenir.

Godot kapısı (oyunda): `godot Time` Godot'un bir sınıfına ya da tekil nesnesine, `godot "benim.gd"`
köprünün yanındaki kendi Godot betiğine bağlanır. Motorun döndürdüğü nesneler için tür blokları
yazılır: `komut ilk() -> Düğüm = get_child`, `tür Düğüm = Node`.
Tasarım: docs/superpowers/specs/2026-12-05-tyd-kopru-design.md
"""
import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

TEMEL_TURLER = ("sayı", "yazı", "mantık", "liste", "herhangi", "yok")
HEDEFLER = ("python", "javascript", "godot", "dart", "c", "java", "dotnet", "tyd")

# C köprüsünde yazılan tür → (TYD türü, C türü). C türleri: int32 int64 uint32 uint64 long
# ulong double float bool char* pointer void (çalışma kitaplıkları bu adları kullanır; long
# Windows'ta 32, Linux/macOS'ta 64 bittir).
C_TURLERI = {
    "tamsayı": ("sayı", "int32"), "int": ("sayı", "int32"), "int32_t": ("sayı", "int32"),
    "uzun_tamsayı": ("sayı", "int64"), "int64_t": ("sayı", "int64"), "long_long": ("sayı", "int64"),
    "işaretsiz": ("sayı", "uint32"), "unsigned": ("sayı", "uint32"), "uint32_t": ("sayı", "uint32"),
    "uzun_işaretsiz": ("sayı", "uint64"), "uint64_t": ("sayı", "uint64"), "size_t": ("sayı", "uint64"),
    "long": ("sayı", "long"), "unsigned_long": ("sayı", "ulong"),
    "ondalık": ("sayı", "double"), "double": ("sayı", "double"),
    "tek_ondalık": ("sayı", "float"), "float": ("sayı", "float"),
    "mantık": ("mantık", "bool"), "bool": ("mantık", "bool"),
    "yazı": ("yazı", "char*"), "char_p": ("yazı", "char*"),
    "adres": ("herhangi", "pointer"), "void_p": ("herhangi", "pointer"),
    "yok": ("yok", "void"), "void": ("yok", "void"),
}
# C köprüsünde dizi girdileri (TYD listesi ↔ C dizisi)
C_DIZILERI = {"tamsayı_dizisi": "int32[]", "uzun_tamsayı_dizisi": "int64[]",
              "ondalık_dizisi": "double[]", "tek_ondalık_dizisi": "float[]", "bayt_dizisi": "uint8[]"}


def c_kitaplik_adlari(ad: str, sistem: Optional[str] = None) -> List[str]:
    """`c "hesap"` için bu sistemde aranacak dosya adları (sistem: sys.platform taklidi için)."""
    import sys
    sistem = sistem or sys.platform
    if os.path.splitext(ad)[1].lower() in (".dll", ".so", ".dylib") or ".so." in ad:
        return [ad]
    taban, kok = os.path.split(ad)
    if sistem.startswith("win"):
        adlar = [kok + ".dll", "lib" + kok + ".dll"]
    elif sistem == "darwin":
        adlar = ["lib" + kok + ".dylib", kok + ".dylib"]
    else:
        adlar = ["lib" + kok + ".so", kok + ".so"]
    return [os.path.join(taban, a) for a in adlar]


def c_wasm_bul(k) -> Optional[str]:
    """C köprüsünün WebAssembly hâli (köprünün klasöründe hesap.wasm ya da libhesap.wasm):
    varsa köprü web sayfasında da çalışır."""
    if "c" not in k.hedefler or not k.dosya:
        return None
    dizin = os.path.dirname(os.path.abspath(k.dosya))
    kok = os.path.splitext(os.path.basename(k.hedefler["c"]))[0]
    if kok.startswith("lib") and len(kok) > 3:
        kok = kok[3:]
    for ad in (kok + ".wasm", "lib" + kok + ".wasm"):
        yol = os.path.join(dizin, ad)
        if os.path.isfile(yol):
            return yol
    return None


def c_kitaplik_bul(ad: str, dizinler) -> Optional[str]:
    """Kitaplık dosyasının tam yolu (verilen klasörlerde) ya da None (sistemde aranacak)."""
    for dizin in dizinler:
        if not dizin:
            continue
        for a in c_kitaplik_adlari(ad):
            yol = a if os.path.isabs(a) else os.path.join(dizin, a)
            if os.path.isfile(yol):
                return os.path.abspath(yol)
    return None

# Anahtar kelimelerin ASCII yazımları da olur (TYD'deki gibi).
_ANAHTAR = {"köprü": "köprü", "kopru": "köprü", "komut": "komut", "değer": "değer",
            "deger": "değer", "tür": "tür", "tur": "tür", "özellik": "özellik",
            "ozellik": "özellik", "geri_çağrı": "geri_çağrı", "geri_cagri": "geri_çağrı"}
_TR_AD = r"[^\W\d]\w*"
# Yabancı ad: a.b.c; .NET generic türü List[String] olabilir. Komutta sonda += / -= .NET
# olayına bağlar (komut tıklanınca(k: herhangi) -> yok = Click+=).
_YABANCI_PARCA = r"[A-Za-z_$][\w$]*(?:\[[\w$.,\s\[\]]*\])?"
_YABANCI = rf"{_YABANCI_PARCA}(?:\.{_YABANCI_PARCA})*"
_KOMUT = re.compile(rf"^({_TR_AD})\s*\((.*)\)\s*(?:->\s*({_TR_AD}))?\s*(?:=\s*({_YABANCI}(?:\+=|-=)?))?$")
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
    c_tur: str = ""                  # C köprüsünde: int32, double, char* ...


@dataclass
class Uye:
    ad: str
    cesit: str                       # "komut" | "değer" | "özellik"
    yabanci: str
    tur: str = "herhangi"            # değer/özellik türü ya da komutun dönüşü
    girdiler: List[Girdi] = field(default_factory=list)
    satir: int = 0
    serbest_adli: bool = False       # `**`: her adlı girdi olur
    c_tur: str = ""                  # C köprüsünde dönüş / değer türü
    eszamansiz: bool = False         # `eşzamansız komut`: sonucu beklenir (Promise / Future)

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
    geri_cagrilar: Dict[str, Uye] = field(default_factory=dict)   # C köprüsü: geri çağrı imzaları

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
        o = {"ad": self.ad, "hedefler": dict(self.hedefler), "uyeler": uyeler(self.uyeler),
             "turler": {t.ad: uyeler(t.uyeler) for t in self.turler.values()}}
        bekleyen = [u.ad for u in self.uyeler.values() if u.eszamansiz] + [
            f"{t.ad}.{u.ad}" for t in self.turler.values() for u in t.uyeler.values() if u.eszamansiz]
        if bekleyen:
            # sonucu beklenen komutlar ("ad" ya da "Tür.ad"): web sayfası ve npm paketi bekler
            o["bekleyen"] = bekleyen
        if "c" in self.hedefler:
            # C işlevlerinin tam türleri, yapıların alanları ve geri çağrı imzaları
            o["c"] = {u.ad: [[g.c_tur for g in u.girdiler], u.c_tur] for u in self.uyeler.values()}
            o["yapilar"] = {t.ad: [[u.ad, u.c_tur] for u in t.uyeler.values()] for t in self.turler.values()}
            o["geri"] = {g.ad: [[x.c_tur for x in g.girdiler], g.c_tur] for g in self.geri_cagrilar.values()}
        if {"c", "java", "dotnet"} & set(self.hedefler):
            # kitaplığın (.dll/.so, .jar, .NET .dll) aranacağı köprü klasörü
            o["dizin"] = os.path.dirname(os.path.abspath(self.dosya)) if self.dosya else ""
        return o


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
        eszamansiz = kelime in ("eşzamansız", "eszamansiz")
        if eszamansiz:
            kelime, _, kalan = kalan.partition(" ")
            kalan = kalan.strip()
            if _ANAHTAR.get(kelime) != "komut":
                hatalar.append((no, "eşzamansız yalnızca komut satırının başına yazılır: "
                                    "eşzamansız komut ad(x: sayı) -> sayı = name"))
                continue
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
            if kelime == "godot" and dosya and kalan.strip('"').lower().endswith(".gd") and not os.path.isfile(
                    os.path.join(os.path.dirname(os.path.abspath(dosya)), kalan.strip('"'))):
                hatalar.append((no, f"\"{kalan.strip(chr(34))}\" betiğini bulamadım; köprü dosyasının yanında olmalı."))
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
            u = Uye(ad, "komut", yabanci or ad, donus or "herhangi", girdiler, no, serbest)
            u.eszamansiz = eszamansiz
            _ekle(tur.uyeler if tur else k.uyeler, u, hatalar)
        elif anahtar == "geri_çağrı" and not girintili:
            m = _KOMUT.match(kalan)
            if not m or m.group(4):
                hatalar.append((no, "Geri çağrıyı anlayamadım; örnek: geri_çağrı Karşılaştır(a: tamsayı, "
                                    "b: tamsayı) -> tamsayı"))
                continue
            girdiler = _girdileri_coz(m.group(2), hatalar, no)
            if girdiler is None:
                continue
            if m.group(1) in k.geri_cagrilar:
                hatalar.append((no, f"\"{m.group(1)}\" iki kez tanımlanmış."))
            k.geri_cagrilar[m.group(1)] = Uye(m.group(1), "geri_çağrı", m.group(1), m.group(3) or "yok",
                                              girdiler, no)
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
    if k.geri_cagrilar and "c" not in k.hedefler:
        hatalar.append((next(iter(k.geri_cagrilar.values())).satir,
                        "geri_çağrı yalnızca C köprüsünde olur; başka dillerde TYD komutu doğrudan verilir."))
    if "c" in k.hedefler:
        _c_turlerini_coz(k, hatalar)
        for u in list(k.uyeler.values()) + [u for t in k.turler.values() for u in t.uyeler.values()]:
            if u.eszamansiz:
                hatalar.append((u.satir, "C işlevlerinin sonucu hemen gelir; eşzamansız yazmayın."))
    gecerli = set(TEMEL_TURLER) | set(k.turler)
    for uyeler in [k.uyeler] + [t.uyeler for t in k.turler.values()]:
        for u in uyeler.values():
            for t in [u.tur] + [g.tur for g in u.girdiler]:
                if t not in gecerli:
                    hatalar.append((u.satir, f"\"{t}\" diye bir tür yok; "
                                             f"{', '.join(sorted(gecerli))} olabilir."))
    return k, hatalar


def _c_turlerini_coz(k: Kopru, hatalar):
    """C köprüsü: yazılan C türleri TYD türüne çevrilir, C türü ayrıca saklanır. Tür blokları
    C yapılarıdır (struct), geri_çağrı satırları C işlev göstericisi türleridir."""
    yapilar = set(k.turler)

    def cevir(t, satir, ne, donus=False, yalniz_temel=False):
        if t in C_TURLERI:
            return C_TURLERI[t]
        if not yalniz_temel:
            if t in C_DIZILERI:
                if donus:
                    hatalar.append((satir, "C işlevi dizi döndüremez; diziyi girdi olarak verin "
                                           "(C onu doldurur), ya da adres kullanın."))
                return ("liste", C_DIZILERI[t])
            if t in yapilar:
                return (t, f"struct:{t}")
            if t.endswith("_adresi") and t[:-7] in yapilar:
                return (t[:-7], f"struct*:{t[:-7]}")
            if t in k.geri_cagrilar:
                if donus:
                    hatalar.append((satir, "C işlevinin geri çağrı döndürmesi desteklenmiyor; adres kullanın."))
                return ("herhangi", f"cb:{t}")
        if t in ("sayı", "herhangi"):
            hatalar.append((satir, f"C köprüsünde {ne} türünü tam yaz: tamsayı, uzun_tamsayı, "
                                   "ondalık, tek_ondalık, işaretsiz ya da adres."))
        elif t == "liste":
            hatalar.append((satir, "C köprüsünde liste için dizi türünü yazın: tamsayı_dizisi, "
                                   "ondalık_dizisi ... ya da adres."))
        else:
            hatalar.append((satir, f"\"{t}\" bir C türü değil; {', '.join(sorted(set(C_TURLERI)))}, "
                                   "dizi türleri, yapılar ya da geri çağrılar olabilir."))
        return ("yok" if donus else "herhangi", "void" if donus else "pointer")

    for t in k.turler.values():                         # yapılar: yalnızca alanlar (özellik)
        for u in t.uyeler.values():
            if u.cesit != "özellik":
                hatalar.append((u.satir, f"C yapısında (\"{t.ad}\") yalnızca özellik (alan) olur."))
                continue
            if u.tur in C_DIZILERI or u.tur in k.geri_cagrilar or u.tur.endswith("_adresi"):
                hatalar.append((u.satir, f"\"{u.ad}\" alanı için bu tür desteklenmiyor; adres kullanın."))
                u.tur, u.c_tur = "herhangi", "pointer"
                continue
            if u.tur in yapilar:
                hatalar.append((u.satir, f"Yapı içinde yapı (\"{u.ad}: {u.tur}\") desteklenmiyor; adres "
                                         "kullanın."))
                u.tur, u.c_tur = "herhangi", "pointer"
                continue
            u.tur, u.c_tur = cevir(u.tur, u.satir, f"\"{u.ad}\" alanının")
            if u.c_tur == "void":
                hatalar.append((u.satir, f"\"{u.ad}\" alanı yok (void) olamaz."))
    for g in k.geri_cagrilar.values():                   # geri çağrı imzaları: yalnızca temel türler
        g.tur, g.c_tur = cevir(g.tur, g.satir, "geri çağrının dönüş", donus=True, yalniz_temel=True)
        for x in g.girdiler:
            x.tur, x.c_tur = cevir(x.tur, g.satir, f"\"{x.ad}\" girdisinin", yalniz_temel=True)
    for u in k.uyeler.values():
        if u.cesit == "değer" and u.tur in ("yazı", "char_p"):
            hatalar.append((u.satir, "C köprüsünde değer yazı olamaz; bir komutla okuyun."))
        if u.cesit == "komut" and u.yabanci in yapilar:
            # yeni yapı kurucusu: girdileri yapının alanlarıdır
            alanlar = k.turler[u.yabanci].uyeler
            u.tur, u.c_tur = u.yabanci, f"yeni:{u.yabanci}"
            for g in u.girdiler:
                if g.ad not in alanlar:
                    hatalar.append((u.satir, f"\"{g.ad}\" \"{u.yabanci}\" yapısının bir alanı değil."))
                    continue
                g.tur, g.c_tur = alanlar[g.ad].tur, alanlar[g.ad].c_tur
            continue
        u.tur, u.c_tur = cevir(u.tur, u.satir, f"\"{u.ad}\" dönüşünün", donus=True)
        for g in u.girdiler:
            if g.secimli or g.coklu or g.yalniz_adli:
                hatalar.append((u.satir, f"C işlevlerinin seçimli ya da sınırsız girdisi olmaz "
                                         f"(\"{g.ad}\")."))
            g.tur, g.c_tur = cevir(g.tur, u.satir, f"\"{g.ad}\" girdisinin")
            if g.c_tur == "void":
                hatalar.append((u.satir, f"\"{g.ad}\" girdisi yok (void) olamaz."))
        if u.serbest_adli:
            hatalar.append((u.satir, "C işlevlerinin adlı girdisi (**) olmaz."))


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
