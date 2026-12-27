"""TYD → öğretici Python: çocuğun TYD programının, insan yazmış gibi okunaklı Python karşılığı.

uretici.py makine içindir (`_tyd_uye(...)` gibi yardımcılarla, satır numarası korunur); bu
modül ise Python'a geçmek isteyen çocuk için yazılır: adlar olduğu gibi kalır, `yazdır`
`print` olur, `aralık(1, 10)` `range(1, 11)` olur, `liste.süz(f)` liste anlamasına döner.
Python'a çevrilemeyen bölümler (pencere, öğe, stil, oyun ...) atlanır; yerlerine tek satırlık
bir yorum ve `notlar`'a çocuk dostu bir açıklama konur.

    python_karsiligi(kod, klasor="") -> {"basarili", "python", "parcalar", "notlar", "hata"}

`parcalar`: her TYD deyiminin (iç içe olanlar dahil, bileşik deyimlerde yalnızca başlık
satırı) satır aralığı ile ürettiği Python satır aralığı; 1 tabanlı, kaynak sırasıyla.
"""
import keyword
import os
import re
from fractions import Fraction
from typing import Dict, List, Optional, Tuple

from .agac import Dugum
from .cozumleyici import cozumle
from .denetci import YERLESIKLER, Denetci
from .sozcuk import ANAHTAR, CIKINTI, GIRINTI, SATIR
from .teshis import Teshis, ileti
from .uretici import _yerel_atamalar, girdiye_bakar

H = "herhangi"

# Python işleç öncelikleri (küçük = gevşek bağlar)
_KOSUL, _VEYA, _VE, _DEGIL, _KARS, _TOPLA, _CARP, _EKSI, _ATOM = 1, 2, 3, 4, 5, 7, 8, 9, 12

_ISLEC = {"veya": ("or", _VEYA), "ve": ("and", _VE), "=": ("==", _KARS), "<>": ("!=", _KARS),
          "<": ("<", _KARS), ">": (">", _KARS), "<=": ("<=", _KARS), ">=": (">=", _KARS),
          "+": ("+", _TOPLA), "-": ("-", _TOPLA), "*": ("*", _CARP), "/": ("/", _CARP),
          "%": ("%", _CARP)}

# Kullanıcının adı bunlardan biriyse çeviride kullanılan Python adlarıyla karışmasın diye _ eklenir.
_PY_ADLARI = {"print", "len", "range", "input", "str", "int", "float", "round", "abs", "max",
              "min", "sum", "list", "next", "self", "ValueError", "Exception"}

# Yerleşik komutun değer olarak kullanılan (çağrılmayan) Python karşılığı: sırala(göre: uzunluk)
_YERLESIK_DEGER = {"uzunluk": "len", "yazıya": "str", "sayıya": "int", "mutlak": "abs",
                   "yuvarla": "round", "toplam": "sum", "en_büyük": "max", "en_küçük": "min",
                   "liste": "list", "girdi": "input"}

# Türü bilinmeyen nesnede yöntem adı yalnızca bir türe aitse o tür sayılır.
_LISTEYE_OZGU = {"ekle", "sırala", "ters", "öğe", "süz", "dönüştür", "bul", "ilk", "son", "sıra",
                 "birleştir", "ekle_başa"}
_YAZIYA_OZGU = {"büyük", "küçük", "böl", "değiştir", "kırp", "başlıyor_mu", "bitiyor_mu",
                "tekrar", "harfler"}
_SOZLUGE_OZGU = {"al", "koy", "anahtarlar", "değerler"}

_GOSTERIMI_FARKLI = {"mantık", "yok", "liste", "sözlük", "zaman", "veritabanı"}

# Çocuk dostu notlar (her biri en çok bir kez, ilk görüldüğü sırayla)
NOTLAR = {
    "gosterim": "Python bazı değerleri TYD'den farklı yazdırır: doğru/yanlış yerine True/False, "
                "yok yerine None, liste(1, 2) yerine [1, 2], sözlük(\"a\": 1) yerine {'a': 1}; "
                "bölmenin sonucu da 3.0 gibi ondalıklı görünür. Programın yaptığı iş aynıdır, "
                "yalnızca ekrandaki yazılış biraz değişir.",
    "str": "Python'da yazıyla sayıyı + ile birleştirmek için sayıyı önce str(...) ile yazıya "
           "çeviririz; TYD bunu kendiliğinden yapıyordu.",
    "aralik": "TYD'de aralık(1, 10) 10'u da içerir. Python'daki range(...) ise son sayıyı "
              "içermez; bu yüzden son sayının bir fazlası yazıldı: range(1, 11).",
    "sira": "Python'da listelerin ve yazıların sırası 0'dan başlar: TYD'deki 1. öğe Python'da "
            "[0] ile alınır.",
    "hesapla": "hesapla ile yapılan değerler Python'da küçük bir komut (def) oldu; kullanırken "
               "sonuna () eklenir, böylece her seferinde yeniden hesaplanır.",
    "global": "Bir komutun içinden programın bir değerini değiştirmek için Python'da komutun "
              "başına global satırı yazılır.",
    "sayiya": "sayıya(...) Python'da int(...) oldu; ondalıklı sayılar için float(...) kullanılır.",
    "buyuk": "Python'un upper() ve lower() komutları Türkçe i/ı harflerinde TYD'den farklı "
             "sonuç verebilir (\"i\".upper() Python'da \"I\" olur, \"İ\" değil).",
    "tur": "TYD'deki tür Python'da sınıf (class) oldu; bu yerine self yazılır. Python bir "
           "nesneyi yazdırırken içindekileri kendiliğinden göstermez; göstermek için sınıfa "
           "__repr__ adında bir komut yazılır.",
    "test": "test blokları Python'da adı test_ ile başlayan komutlar oldu; doğrula yerine assert "
            "yazılır. Python'da testler pytest ile çalıştırılır: pytest dosya_adı.py",
    "taze": "Python komutun varsayılan listesini bir kez yapar ve her çağrıda aynı listeyi verir. "
            "Her çağrının kendi listesi olsun diye varsayılan None yazıldı, liste komutun içinde "
            "yapılıyor. TYD bunu kendiliğinden yapar.",
    "gezerken": "Python'da bir listede gezerken o listeye ekleme ya da çıkarma yapmak öğe atlatır, "
                "hatta döngü hiç bitmeyebilir. Bu yüzden list(...) ile listenin kopyasında gezilir; "
                "TYD bunu kendiliğinden yapar.",
    "yuvarla": "TYD okuldaki gibi yuvarlar: 2.5 → 3. Python'un round komutu tam ortadaki sayıları "
               "çift sayıya yuvarlar: round(2.5) 2 olur.",
    "sirala": "Python yazıları Türk alfabesine göre değil, harflerin bilgisayardaki sırasına göre "
              "dizer: büyük harfler öne, ç, ı, ö, ş, ü sona gider. TYD Türk alfabesini kullanır. "
              "Sayılarda fark yoktur.",
    "hata": "Python'un hata iletileri TYD'ninkinden farklıdır (çoğu İngilizcedir); olmazsa "
            "bloğunda yazdırılan ileti bu yüzden değişebilir.",
    "pencere": "Pencereler, düğmeler, öğeler ve stiller TYD'ye özgü; Python'a doğrudan "
               "çevrilemez. Python'da pencereli programlar için tkinter gibi kitaplıklar "
               "kullanılır.",
    "oyun": "Oyunlar TYD'de Godot ile çalışır; Python'a doğrudan çevrilemez. Python'da oyun "
            "yapmak için pygame gibi kitaplıklar kullanılır.",
    "yapay_zekâ": "TYD'nin yapay zekâ komutları Python'a doğrudan çevrilemez. Python'da bu iş "
                  "için scikit-learn ve pandas gibi kitaplıklar kullanılır.",
    "kullan_tyd": "kullan ile alınan .tyd dosyası Python'da import ile alınır; o dosyanın da "
                  "Python'a çevrilip .py olarak kaydedilmesi gerekir.",
    "kopru": "Bu köprünün Python karşılığı yok; köprü komutları olduğu gibi bırakıldı.",
    "tarih": "Python tarihleri TYD'den farklı yazdırır (16.12.2026 yerine 2026-12-16 gibi).",
    "veritabani": "Python'un sqlite3 kitaplığında satırlar demet (tuple) olarak gelir: "
                  "satır.ad yerine satır[0] gibi sırayla okunur.",
    "kesir": "Python 0.1 ile 0.2'yi toplayınca 0.3 yerine 0.30000000000000004 yazar: bilgisayar 0.1 gibi "
             "ondalıklı sayıları tam tutamaz. TYD bu küçük farkı göstermez. Python'da güzel görünsün "
             "istersen round(sayı, 2) yaz.",
    "kesir_kars": "Python'da 0.1 + 0.2 == 0.3 yanlış (False) çıkar: o küçük fark karşılaştırmayı da bozar, 0.1'er "
                  "sayan döngü bir kez fazla dönebilir. TYD bu farkı saymaz. Python'da karşılaştırmadan önce "
                  "yuvarla: round(toplam, 2) == 0.3",
    "aci": "TYD'de açılar derecedir, Python'da radyan: math.radians dereceyi radyana çevirir. "
           "Sonuç 0.5 yerine 0.49999999999999994 gibi görünebilir.",
    "dosya_ekle": "TYD'nin dosya.ekle komutu yazıyı hep yeni bir satıra koyar. Python koymaz: "
                  "dosyanın son satırı \"\\n\" ile bitmiyorsa yeni yazı onun ucuna yapışır.",
    "karsiligi_yok": "Bazı TYD komutlarının Python'da hazır bir karşılığı yok; o satırlara "
                     "\"Python'da hazır karşılığı yok\" notu düşüldü.",
}

class _KayitliDenetci(Denetci):
    """Denetçinin kendisi; yalnızca her ifadenin bulunan türünü de saklar (id(düğüm) → tür)."""

    def __init__(self, agac, dizin=None):
        super().__init__(agac, dizin)
        self.tipler: Dict[int, str] = {}

    def ifade(self, d, kapsam):
        tip = super().ifade(d, kapsam)
        self.tipler[id(d)] = tip
        return tip


class _I:
    """Üretilen Python ifadesi: metin ve önceliği (gerekirse içerir'in parçaları)."""
    __slots__ = ("m", "p", "icerir")

    def __init__(self, m, p=_ATOM, icerir=None):
        self.m, self.p, self.icerir = m, p, icerir


def py_yazi(s: str) -> str:
    """Yazıyı çocuğun yazacağı gibi çift tırnaklı Python yazısına çevirir."""
    q = "'" if '"' in s and "'" not in s else '"'
    return q + _kacis(s, q) + q


def _kacis(s, q, suslu=False):
    out = []
    for ch in s:
        if ch == "\\":
            out.append("\\\\")
        elif ch == q:
            out.append("\\" + q)
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        elif ch == "\r":
            out.append("\\r")
        elif ord(ch) < 32:
            out.append(f"\\x{ord(ch):02x}")
        elif suslu and ch in "{}":
            out.append(ch * 2)
        else:
            out.append(ch)
    return "".join(out)


def _dugumler(d):
    if isinstance(d, Dugum):
        yield d
        for c in d.cocuklar:
            yield from _dugumler(c)
        if d.tur == "Bicimli":
            for p in d.parcalar:
                if isinstance(p, Dugum):
                    yield from _dugumler(p)


def _sayi_metni(d: Dugum) -> str:
    metin = d.ilk().metin if d.ilk() is not None else repr(d.deger)
    if re.fullmatch(r"\d+(_\d+)*(\.\d+(_\d+)*)?", metin) and not re.match(r"0\d", metin):
        return metin
    return repr(d.deger)


def _sabit_sayi(d) -> Optional[int]:
    """Düğüm bir tamsayı sabitiyse (eksi işaretli de olur) değeri."""
    if d is None:
        return None
    if d.tur == "Paren":
        return _sabit_sayi(d.ic)
    if d.tur == "Sayi" and isinstance(d.deger, int):
        return d.deger
    if d.tur == "Tekli" and d.op == "-":
        ic = _sabit_sayi(d.ic)
        return -ic if ic is not None else None
    return None


def _iki_nokta_satiri(d: Dugum) -> int:
    """Bileşik deyimin başlığının bittiği satır (gövdeden hemen önceki ':')."""
    govde = d.alan.get("govde")
    if govde is not None and govde in d.cocuklar:
        i = d.cocuklar.index(govde)
        if i > 0:
            onceki = d.cocuklar[i - 1]
            if hasattr(onceki, "satir") and not isinstance(onceki, Dugum):
                return onceki.satir
            if isinstance(onceki, Dugum) and onceki.son() is not None:
                return onceki.son().satir
    return d.ilk().satir


class _Cevirmen:
    def __init__(self, agac: Dugum, bilgi, denetci: _KayitliDenetci, kaynak: str,
                 alan_kullanimi: Optional[Dict[str, List[str]]] = None):
        self.agac = agac
        self.b = bilgi
        self.den = denetci
        self.tipler = denetci.tipler
        self.kaynak_satirlari = kaynak.splitlines()
        self.satirlar: List[str] = []
        self.parcalar: List[dict] = []
        self.not_anahtarlari: List[str] = []
        self.ek_notlar: List[str] = []
        self.ust_importlar: List[str] = []
        # alan adı → gereken import satırları (ilk geçişte toplanır, ikincide kullan'ın yerine yazılır)
        self.alan_kullanimi: Dict[str, List[str]] = {}
        self.hazir_alan_kullanimi = alan_kullanimi or {}
        self.son_tyd = 0
        self.son_baslik = -1
        self.kod_sayisi = 0
        self.yereller: set = set()
        self.tur_ici = False
        self.hata_adlari: List[str] = []         # iç içe olmazsa bloklarında hatanın adı
        self.dis_adlar: set = set()              # girdiyle aynı adı taşıyan program değerleri (varsayılanda)
        self.kendi_hatasi = self._kendi_hatasi_var_mi(agac)
        self.kendi_yazisi: set = set()
        self.bekleyen_yorum: List[str] = []
        self.son_ust_tanim = False
        self.satir_notlari = self._satir_notlarini_bul()
        self.tur_komutlari = {k.ad for t in self.b.turler.values() for k in t.komutlar}
        self.alan_adlari = {ad: d.alan_adi or ("python:" + (d.python or "")) for ad, d in self.b.alanlar}
        self.modul_adlari = {m[0] for m in self.b.moduller}
        self.param_tip: Dict[str, str] = {}
        self.param_tipleri = self._param_tiplerini_bul()
        self.yazi_listeleri, self.bolum_adlari = self._on_tara()
        self.test_adlari: set = set()

    # ------------------------------------------------------------------ hazırlık
    def _satir_notlarini_bul(self) -> Dict[int, str]:
        """Satır sonundaki notlar (x = 5 -- açıklama): satır → not metni."""
        notlar = {}
        onceki = None
        for b in self.agac.belirtecler():
            if "--" in b.on and onceki is not None and onceki.tur not in (SATIR, GIRINTI, CIKINTI):
                ilk = b.on.split("\n")[0]
                k = ilk.find("--")
                if k >= 0:
                    notlar[onceki.bitis[0]] = ilk[k + 2:].strip()
            if b.metin:
                onceki = b
        return notlar

    def _on_tara(self):
        """Yazı listesi olduğu kesin adlar (birleştir için) ve bölme sonucu taşıyan adlar."""
        yazi_mi: Dict[str, bool] = {}
        bolum = set()
        verilenler = []                          # (ad, ona verilen ifade): ondalıklı değer addan ada geçer
        self.sayi_anahtarli = self.sozluk_var = self.ic_liste = False
        self.icindekiler: Dict[str, set] = {}    # listenin adı → öğelerinin türleri
        for d in _dugumler(self.agac):
            if d.tur == "Sozluk":
                self.sozluk_var = True
                self.sayi_anahtarli |= any(self.tip(k) == "sayı" for k, _v in d.ciftler)
            elif d.tur == "Her" and d.liste.tur == "Cagri" and d.liste.hedef.tur == "Ad" \
                    and d.liste.hedef.ad == "aralık":
                verilenler += [(d.degisken, a) for _ab, a in (d.liste.adli or [])]
            elif d.tur == "Cagri":
                f = self.b.islevler.get(d.hedef.ad) if d.hedef.tur == "Ad" else None
                if f is not None:
                    adla = {ab.metin: a for ab, a in (d.adli or [])}
                    verilenler += [(g.ad, a) for g, a in zip(f.girdiler, d.argumanlar)] + list(adla.items())
                elif d.hedef.tur == "Uye" and d.hedef.ad == "koy" and d.argumanlar \
                        and self.tip(d.hedef.nesne) == "sözlük":
                    self.sayi_anahtarli |= self.tip(d.argumanlar[0]) == "sayı"
                if d.hedef.tur == "Ad" and d.hedef.ad == "liste" or d.hedef.tur == "Uye" and d.hedef.ad == "ekle":
                    self.ic_liste |= any(self.tip(a) == "liste" for a in d.argumanlar)
                if d.hedef.tur == "Uye" and d.hedef.ad == "ekle" and d.hedef.nesne.tur == "Ad":
                    self.icindekiler.setdefault(d.hedef.nesne.ad, set()).update(map(self.tip, d.argumanlar))
            if d.tur == "Atama" and d.hedef.tur == "Ad":
                v = d.deger
                yazi = (v.tur == "Cagri" and v.hedef.tur == "Ad" and v.hedef.ad == "liste"
                        and v.argumanlar and all(a.tur == "Yazi" for a in v.argumanlar)) or (
                    v.tur == "Cagri" and v.hedef.tur == "Uye" and v.hedef.ad in ("böl", "harfler")
                    and self.tip(v.hedef.nesne) == "yazı")
                yazi_mi[d.hedef.ad] = yazi_mi.get(d.hedef.ad, True) and bool(yazi)
                verilenler.append((d.hedef.ad, v))
                if v.tur == "Cagri" and v.hedef.tur == "Ad" and v.hedef.ad == "liste":
                    self.icindekiler.setdefault(d.hedef.ad, set()).update(map(self.tip, v.argumanlar))
                if any(x.tur == "Ikili" and x.op == "/" for x in _dugumler(v)):
                    bolum.add(d.hedef.ad)
            elif d.tur == "Islev":
                for x in _dugumler(d.govde):
                    if x.tur == "Dondur" and x.deger is not None and any(
                            y.tur == "Ikili" and y.op == "/" for y in _dugumler(x.deger)):
                        bolum.add(d.ad)
        degisti = True
        while degisti:
            degisti = False
            for ad, v in verilenler:
                if ad not in bolum and self._ondalikli(v, bolum):
                    bolum.add(ad)
                    degisti = True
        return {a for a, v in yazi_mi.items() if v}, bolum

    @staticmethod
    def _ondalikli(d, bolum) -> bool:
        """İfadenin sonucu Python'da 3.0 gibi ondalıklı olabilir mi?"""
        while d.tur == "Paren":
            d = d.ic
        if d.tur in ("Yazi", "Bicimli", "Sozluk", "Sabit"):
            return False
        if d.tur == "Cagri" and (d.hedef.tur == "Uye" or d.hedef.ad not in bolum) and not (
                d.hedef.tur == "Ad" and d.hedef.ad in ("mutlak", "en_büyük", "en_küçük", "toplam")):
            return False
        if d.tur == "Uye" or d.tur == "Ikili" and d.op not in ("+", "-", "*", "/", "%"):
            return False
        return (d.tur == "Ikili" and d.op == "/") or (d.tur == "Sayi" and isinstance(d.deger, float)) or (
            d.tur == "Ad" and d.ad in bolum) or d.tur == "Cagri" and d.hedef.tur == "Ad" and d.hedef.ad in bolum \
            or any(_Cevirmen._ondalikli(x, bolum) for x in d.cocuklar if isinstance(x, Dugum))

    def _kesirli_hesap(self) -> bool:
        """Program 0.1 gibi bilgisayarın tam tutamadığı sayılarla hesap yapıyor mu? (0.5 tam tutulur.)"""
        adlar, verilenler, yer = set(), [], {}
        for i in [*self.b.islevler.values(), *(k for t in self.b.turler.values() for k in t.komutlar)]:
            # Komutun girdisi ve kendi değeri, başka yerdeki aynı adla karışmasın.
            icindekiler = list(_dugumler(i.govde))
            kendi = {x.hedef.ad for x in icindekiler if x.tur == "Atama" and x.hedef.tur == "Ad"}
            kendi = kendi.union(x.degisken for x in icindekiler if x.tur == "Her")
            kendi = kendi.difference(self.b.islev_globalleri.get(id(i), ())).union(g.ad for g in i.girdiler)
            yer.update((id(x), (id(i), kendi)) for x in icindekiler)

        def anahtar(d, ad):
            islev, kendi = yer.get(id(d), (None, ()))
            return (islev, ad) if ad in kendi else ad

        def kesirli(d):
            if d.tur == "Sayi":
                return isinstance(d.deger, float) and Fraction(repr(d.deger)) != Fraction(d.deger)
            if d.tur == "Ad":
                return anahtar(d, d.ad) in adlar
            if d.tur == "Uye":
                return (".", d.ad) in adlar
            if d.tur == "Cagri" and d.hedef.tur == "Uye":
                return ("()", d.hedef.ad) in adlar or d.hedef.ad in ("öğe", "ilk", "son") and kesirli(d.hedef.nesne)
            if d.tur == "Cagri" and d.hedef.tur == "Ad":
                return ("()", d.hedef.ad) in adlar or d.hedef.ad in (
                    "liste", "toplam", "en_büyük", "en_küçük", "mutlak") and any(map(kesirli, d.argumanlar))
            return d.tur in ("Paren", "Tekli") and kesirli(d.ic) or d.tur == "Ikili" and hesap(d)

        def hesap(d):
            return d.op in ("+", "-", "*", "/", "%") and "yazı" not in (self.tip(d.sol), self.tip(d.sag)) \
                and (kesirli(d.sol) or kesirli(d.sag))

        dugumler = list(_dugumler(self.agac))
        for d in dugumler:
            if d.tur == "Atama":
                verilenler.append(((".", d.hedef.ad) if d.hedef.tur == "Uye" else anahtar(d, d.hedef.ad), d.deger))
            elif d.tur == "Hesapla":
                verilenler.append((d.ad, d.deger))
            elif d.tur == "Her":
                verilenler.append((anahtar(d, d.degisken), d.liste))
            elif d.tur == "Alan" and d.alan.get("varsayilan") is not None:
                verilenler.append(((".", d.ad), d.varsayilan))
            elif d.tur == "Islev":
                verilenler += [(("()", d.ad), x.deger) for x in _dugumler(d.govde)
                               if x.tur == "Dondur" and x.deger is not None]
            elif d.tur == "Cagri" and d.hedef.tur == "Ad" and d.hedef.ad in self.b.islevler:
                f = self.b.islevler[d.hedef.ad]
                verilenler += zip([(id(f), g.ad) for g in f.girdiler], d.argumanlar)
            elif d.tur == "Cagri" and d.hedef.tur == "Ad" and d.hedef.ad in self.b.turler:
                verilenler += zip([(".", x.ad) for x in self.b.turler[d.hedef.ad].alanlar], d.argumanlar)
            elif d.tur == "Cagri" and d.hedef.tur == "Uye" and d.hedef.ad == "ekle" and d.hedef.nesne.tur == "Ad":
                verilenler += [(anahtar(d, d.hedef.nesne.ad), a) for a in d.argumanlar]
        while yeni := {ad for ad, v in verilenler if ad not in adlar and kesirli(v)}:
            adlar |= yeni
        self.kesirli_kars = any(d.tur == "Ikili" and d.op in ("=", "<>", "<", ">", "<=", ">=")
                                and (kesirli(d.sol) or kesirli(d.sag)) for d in dugumler)
        return any(d.tur == "Ikili" and hesap(d) or d.tur == "Cagri" and d.hedef.tur == "Ad"
                   and d.hedef.ad == "toplam" and any(map(kesirli, d.argumanlar)) for d in dugumler)

    @staticmethod
    def _kendi_hatasi_var_mi(agac) -> bool:
        """Program "hata" adını kendi değeri için de kullanıyor mu (olmazsa bloğunun dışında)?"""
        yigin = [agac]
        while yigin:
            d = yigin.pop()
            if d.tur == "Atama" and d.hedef.tur == "Ad" and d.hedef.ad == "hata" \
                    or d.tur == "Her" and d.degisken == "hata" \
                    or d.tur == "Islev" and any(g.ad == "hata" for g in d.girdiler):
                return True
            yigin += [c for c in d.cocuklar if isinstance(c, Dugum)
                      and not (d.tur == "Dene" and c is d.alan.get("hata_govde"))]
        return False

    # ------------------------------------------------------------------ yardımcılar
    def tip(self, d) -> str:
        t = self.tipler.get(id(d), H)
        if t == H and d.tur == "Ad" and d.ad in self.param_tip:
            return self.param_tip[d.ad]
        return t

    def _param_tiplerini_bul(self) -> Dict[int, Dict[str, str]]:
        """Türü yazılmamış girdilerin türü: varsayılan değerinden ya da bütün çağrılarda
        verilen değerlerin ortak türünden (komut selamla(ad): ... selamla("Ece") → ad: yazı)."""
        komutlar = list(self.b.islevler.values()) + [
            k for t in self.b.turler.values() for k in t.komutlar]
        gorulen: Dict[Tuple[int, str], set] = {}
        for f in komutlar:
            for gi in f.girdiler:
                v = gi.varsayilan
                if v is not None:
                    tur = {"Yazi": "yazı", "Bicimli": "yazı", "Sayi": "sayı"}.get(v.tur)
                    gorulen.setdefault((id(f), gi.ad), set()).add(tur or self.tipler.get(id(v), H))
        for c in _dugumler(self.agac):
            if c.tur != "Cagri":
                continue
            f = None
            if c.hedef.tur == "Ad":
                f = self.b.islevler.get(c.hedef.ad)
            elif c.hedef.tur == "Uye" and self.tipler.get(id(c.hedef.nesne)) in self.b.turler:
                tur = self.b.turler[self.tipler[id(c.hedef.nesne)]]
                f = next((k for k in tur.komutlar if k.ad == c.hedef.ad), None)
            if f is None:
                continue
            ciftler = list(zip(f.girdiler, c.argumanlar))
            adla = {gi.ad: gi for gi in f.girdiler}
            ciftler += [(adla[ab.metin], a) for ab, a in (c.adli or []) if ab.metin in adla]
            for gi, a in ciftler:
                gorulen.setdefault((id(f), gi.ad), set()).add(self.tipler.get(id(a), H))
        sonuc: Dict[int, Dict[str, str]] = {}
        for f in komutlar:
            for gi in f.girdiler:
                if gi.tip:
                    continue
                turler = gorulen.get((id(f), gi.ad), set())
                if len(turler) == 1 and H not in turler:
                    sonuc.setdefault(id(f), {})[gi.ad] = next(iter(turler))
        return sonuc

    def notla(self, anahtar):
        if anahtar not in self.not_anahtarlari:
            self.not_anahtarlari.append(anahtar)

    def ek_not(self, metin):
        if metin not in self.ek_notlar:
            self.ek_notlar.append(metin)

    def karsiligi_yok(self, ne: str):
        self.notla("karsiligi_yok")
        yorum = f"Python'da hazır karşılığı yok: {ne}"
        if yorum not in self.bekleyen_yorum:
            self.bekleyen_yorum.append(yorum)

    def yaz(self, metin: str, g: int) -> int:
        self.satirlar.append("    " * g + metin)
        self.kod_sayisi += 1
        return len(self.satirlar)

    def yorum_yaz(self, metin: str, g: int) -> int:
        self.satirlar.append("    " * g + metin)
        return len(self.satirlar)

    def baslik(self, metin: str, g: int) -> int:
        n = self.yaz(metin, g)
        self.son_baslik = n
        return n

    def parca(self, t1, t2, p1, p2):
        self.parcalar.append({"tyd": [t1, max(t1, t2)], "python": [p1, max(p1, p2)]})

    def _sonuna_yorum(self, satir_no: int, tyd_satir: int):
        """Satır sonu notunu (ve karşılığı olmayan komut uyarısını) Python satırına ekler."""
        yorumlar = list(self.bekleyen_yorum)
        self.bekleyen_yorum = []
        n = self.satir_notlari.pop(tyd_satir, None)
        if n:
            yorumlar.insert(0, n)
        if yorumlar:
            self.satirlar[satir_no - 1] += "  # " + "; ".join(yorumlar)

    def _bos(self, n: int):
        """Önceki koddan sonra en az n boş satır (blok başında ve dosya başında boşluk olmaz)."""
        if not self.satirlar or len(self.satirlar) == self.son_baslik:
            return
        var = 0
        for s in reversed(self.satirlar):
            if s.strip():
                break
            var += 1
        for _ in range(n - var):
            self.satirlar.append("")

    def _arasi(self, ilk: int, g: int, en_az_bos: int = 0):
        """Önceki deyimle bu deyim arasındaki boş satırlar ve not satırları (-- → #)."""
        ogeler = []
        for s in range(self.son_tyd + 1, ilk):
            if s - 1 >= len(self.kaynak_satirlari):
                break
            metin = self.kaynak_satirlari[s - 1].strip()
            if not metin:
                ogeler.append(None)
            elif metin.startswith("--"):
                ogeler.append(metin[2:].strip())
        self.son_tyd = max(self.son_tyd, ilk - 1)
        bas_bos = 0
        while ogeler and ogeler[0] is None:
            ogeler.pop(0)
            bas_bos += 1
        self._bos(max(en_az_bos, min(bas_bos, 1)))
        onceki_bos = False
        for o in ogeler:
            if o is None:
                if not onceki_bos and len(self.satirlar) != self.son_baslik:
                    self.satirlar.append("")
                onceki_bos = True
            else:
                self.yorum_yaz("# " + o if o else "#", g)
                onceki_bos = False

    def ad(self, ad: str, kullanici=True) -> str:
        if not kullanici:
            return ad
        if keyword.iskeyword(ad):
            self.ek_not(f"\"{ad}\" Python'da özel bir sözcük; karışmasın diye \"{ad}_\" yazıldı.")
            return ad + "_"
        if ad in _PY_ADLARI:
            self.ek_not(f"\"{ad}\" Python'un hazır bir adı; karışmasın diye \"{ad}_\" yazıldı.")
            return ad + "_"
        return ad

    def kullanici_adi_mi(self, ad: str) -> bool:
        return (ad in self.yereller or ad in self.b.program_degerleri or ad in self.b.islevler
                or ad in self.b.turler or ad in self.modul_adlari or ad in self.alan_adlari
                or ad in self.b.hesaplananlar)

    def yerlesik_mi(self, ad: str) -> bool:
        return ad in YERLESIKLER and not self.kullanici_adi_mi(ad)

    @staticmethod
    def sar(x: _I, kosul: bool) -> str:
        return f"({x.m})" if kosul else x.m

    def atom(self, x: _I) -> str:
        return self.sar(x, x.p < _ATOM)

    # ------------------------------------------------------------------ program
    def cevir(self) -> dict:
        self.govde(self.agac.deyimler, 0)
        self._arasi(len(self.kaynak_satirlari) + 1, 0)
        while self.satirlar and not self.satirlar[-1].strip():
            self.satirlar.pop()
        bas = ["# Bu, TYD programının Python karşılığıdır.",
               "# TYD'de yazdığın her satırın Python'da nasıl yazıldığını yan yana görebilirsin."]
        if self.ust_importlar:
            bas += [""] + _importlari_birlestir(self.ust_importlar)
        if self.satirlar:
            bas.append("")
            if self.satirlar[0].startswith(("def ", "class ")):
                bas.append("")
        kayma = len(bas)
        for p in self.parcalar:
            p["python"] = [p["python"][0] + kayma, p["python"][1] + kayma]
        if self._kesirli_hesap():
            self.notla("kesir")
            if self.kesirli_kars:
                self.notla("kesir_kars")
        notlar = [NOTLAR[a] for a in self.not_anahtarlari] + self.ek_notlar
        return {"basarili": True, "python": "\n".join(bas + self.satirlar) + "\n",
                "parcalar": self.parcalar, "notlar": notlar, "hata": None}

    def govde(self, deyimler, g: int):
        once = self.kod_sayisi
        for d in deyimler:
            self.deyim(d, g)
        if self.kod_sayisi == once and g > 0:
            self.yaz("pass", g)               # Python'da blok boş kalamaz

    def deyim(self, d: Dugum, g: int):
        t = d.tur
        tanim = t in ("Islev", "TurTanim", "Test")
        en_az = 0
        if g == 0 and (tanim or self.son_ust_tanim):
            en_az = 2
        if g == 0:
            self.son_ust_tanim = tanim
        self._arasi(d.ilk().satir, g, en_az)
        islev = getattr(self, "d_" + t, None)
        if islev is None:
            self.atla(d, g, f"# ({t}: Python'a çevrilmedi)")
        else:
            islev(d, g)
        son = d.son()
        if son is not None:
            self.son_tyd = max(self.son_tyd, son.satir)

    def basit(self, d: Dugum, g: int, metinler: List[str]):
        ilk = len(self.satirlar) + 1
        for m in metinler:
            self.yaz(m, g)
        self._sonuna_yorum(ilk, d.son().satir if d.son() else d.ilk().satir)
        self.parca(d.ilk().satir, d.son().satir, ilk, len(self.satirlar))

    def atla(self, d: Dugum, g: int, yorum: str):
        n = self.yorum_yaz(yorum, g)
        self.satir_notlari.pop(d.ilk().satir, None)
        self.parca(d.ilk().satir, d.son().satir, n, n)
        self.son_tyd = max(self.son_tyd, d.son().satir)

    # ------------------------------------------------------------------ deyimler
    def d_Atama(self, d, g):
        h = d.hedef
        if h.tur == "Uye":
            hedef = f"{self.atom(self.ifade(h.nesne))}.{self.uye_adi(h)}"
        else:
            hedef = self.hata_adlari[-1] if h.ad == "hata" and self.hata_adlari else self.ad(h.ad)
        metin = f"{hedef} = {self.ifade(d.deger).m}"
        if d.alan.get("sabit"):
            self.bekleyen_yorum.insert(0, "sabit: değeri değişmez")
        self.basit(d, g, [metin])

    def d_Hesapla(self, d, g):
        self.notla("hesapla")
        deger = self.ifade(d.deger).m
        ilk = self.yaz(f"def {self.ad(d.ad)}():", g)
        self.bekleyen_yorum.insert(0, "hesapla: her kullanıldığında yeniden hesaplanır")
        self._sonuna_yorum(ilk, d.son().satir)
        self.yaz(f"return {deger}", g + 1)
        self.parca(d.ilk().satir, d.son().satir, ilk, ilk + 1)

    def d_Yazdir(self, d, g):
        parcalar = []
        for x in d.degerler:
            if self._gosterim_riskli(x):
                self.notla("gosterim")
            parcalar.append(self.hata_adi(x) or self.ifade(x).m)
        self.basit(d, g, [f"print({', '.join(parcalar)})"])

    def d_Dondur(self, d, g):
        self.basit(d, g, ["return" + (f" {self.ifade(d.deger).m}" if d.deger is not None else "")])

    def d_Dur(self, d, g):
        self.basit(d, g, ["break"])

    def d_Sonraki(self, d, g):
        self.basit(d, g, ["continue"])

    def d_IfadeDeyim(self, d, g):
        x = d.ifade
        if x.tur == "Cagri":
            sonuc = self.cagri(x, deyim=True)
            if isinstance(sonuc, list):
                self.basit(d, g, sonuc)
                return
            self.basit(d, g, [sonuc.m])
            return
        self.basit(d, g, [self.ifade(x).m])

    def d_Kullan(self, d, g):
        dosya = d.dosya
        uzanti = os.path.splitext(dosya)[1].lower()
        if id(d) in self.b.kopru_dugumleri:
            k = self.b.kopruler[self.b.kopru_dugumleri[id(d)]]
            ad = d.takma or k.ad
            if "python" in k.hedefler:
                modul = k.hedefler["python"]
                self.basit(d, g, [f"import {modul}" + (f" as {ad}" if ad != modul else "")])
            else:
                self.notla("kopru")
                self.atla(d, g, f"# kullan \"{dosya}\": bu köprünün Python karşılığı yok")
            return
        ad = d.takma or os.path.splitext(os.path.basename(dosya))[0]
        kok = os.path.splitext(os.path.basename(dosya))[0]
        if uzanti == ".tyd" and kok.isidentifier() and not keyword.iskeyword(kok):
            self.notla("kullan_tyd")
            self.basit(d, g, [f"import {kok}" + (f" as {self.ad(ad)}" if ad != kok else "")])
            return
        self.notla("kullan_tyd")
        self.atla(d, g, f"# kullan \"{dosya}\": Python'da import ile alınır")

    def d_KullanAlan(self, d, g):
        if d.python is not None:
            modul = d.python
            if d.takma:
                metin = f"import {modul} as {d.takma}" if d.takma != modul else f"import {modul}"
            elif "." in modul:
                on, son = modul.rsplit(".", 1)
                metin = f"from {on} import {son}"
            else:
                metin = f"import {modul}"
            self.basit(d, g, [metin])
            return
        alan = d.alan_adi
        if alan in ("oyun", "oyun3b"):
            self.notla("oyun")
            self.atla(d, g, "# kullan " + alan + ": TYD oyunları Godot ile çalışır (Python'a çevrilmedi)")
            return
        if alan == "yapay_zekâ":
            self.notla("yapay_zekâ")
            self.atla(d, g, "# kullan yapay_zekâ: Python'a doğrudan çevrilemez")
            return
        importlar = _importlari_birlestir(self.hazir_alan_kullanimi.get(alan) or [])
        if not importlar:
            ack = {"dosya": "pathlib", "tarih": "datetime", "internet": "urllib",
                   "veritabanı": "sqlite3", "matematik": "math"}.get(alan, alan)
            self.atla(d, g, f"# kullan {alan}: Python'da bu iş için {ack} kitaplığı kullanılır")
            return
        self.basit(d, g, importlar)

    def d_Tema(self, d, g):
        self.notla("pencere")
        self.atla(d, g, f"# (tema {d.ad}: TYD'ye özgü, Python'a çevrilmedi)")

    def d_Stil(self, d, g):
        self.notla("pencere")
        self.atla(d, g, f"# (stil {d.ad}: TYD'ye özgü, Python'a çevrilmedi)")

    def d_Pencere(self, d, g):
        self.notla("pencere")
        self.atla(d, g, "# (pencere burada: TYD'ye özgü, Python'a çevrilmedi)")

    def d_OgeTanim(self, d, g):
        self.notla("pencere")
        self.atla(d, g, f"# (öğe {d.ad}: TYD'ye özgü, Python'a çevrilmedi)")

    def d_Eger(self, d, g):
        degilse = [c for c in d.cocuklar if not isinstance(c, Dugum)
                   and c.tur == ANAHTAR and c.deger == "değilse"]
        for i, (kosul, govde) in enumerate(d.kollar):
            if i == 0:
                bas = d.ilk().satir
                metin = f"if {self.ifade(kosul).m}:"
            else:
                bas = degilse[i - 1].satir
                self._arasi(bas, g)
                metin = f"elif {self.ifade(kosul).m}:" if kosul is not None else "else:"
            son = kosul.son().satir if kosul is not None else bas
            n = self.baslik(metin, g)
            self._sonuna_yorum(n, son)
            self.parca(bas, son, n, n)
            self.son_tyd = max(self.son_tyd, son)
            self.govde(govde.deyimler, g + 1)

    def _dongu_basi(self, d, g, metin):
        son = _iki_nokta_satiri(d)
        n = self.baslik(metin, g)
        self._sonuna_yorum(n, son)
        self.parca(d.ilk().satir, son, n, n)
        self.son_tyd = max(self.son_tyd, son)

    def _bolmeli(self, d) -> bool:
        """Sonucu Python'da 3.0 gibi ondalıklı olabilen ifade (range ve [sıra] bunu almaz)."""
        return any((x.tur == "Ikili" and x.op == "/") or (x.tur == "Sayi" and isinstance(x.deger, float))
                   or (x.tur == "Ad" and x.ad in self.bolum_adlari) for x in _dugumler(d))

    def d_Tekrar(self, d, g):
        sayi = self.ifade(d.sayi).m
        self._dongu_basi(d, g, f"for _ in range({f'int({sayi})' if self._bolmeli(d.sayi) else sayi}):")
        self.govde(d.govde.deyimler, g + 1)

    def d_Her(self, d, g):
        liste = d.liste
        if liste.tur == "Cagri" and liste.hedef.tur == "Ad" and liste.hedef.ad == "aralık" \
                and self.yerlesik_mi("aralık"):
            kaynak = self.aralik(liste, dongu=True).m
        else:
            kaynak = self.ifade(liste).m
            yol = self._yol(liste)
            if yol and any(
                    x.tur == "Cagri" and x.hedef.tur == "Uye" and self._yol(x.hedef.nesne) == yol
                    and x.hedef.ad in ("ekle", "çıkar", "ekle_başa", "ters", "sırala", "koy")
                    and (x.hedef.ad != "koy" or self.tip(liste) == "sözlük")
                    for x in _dugumler(d.govde)):
                self.notla("gezerken")
                kaynak = f"list({kaynak})"
        if liste.tur == "Cagri" and liste.hedef.tur == "Ad" and liste.hedef.ad == "aralık":
            self.param_tip = {**self.param_tip, d.degisken: "sayı"}
        self.yereller = self.yereller | {d.degisken}
        self._dongu_basi(d, g, f"for {self.ad(d.degisken)} in {kaynak}:")
        self.govde(d.govde.deyimler, g + 1)

    def _yol(self, d) -> str:
        """Ad ya da ad.alan.alan: aynı listeyi gösteren iki yazılış aynı yolu verir."""
        if d.tur == "Ad":
            return d.ad
        ust = self._yol(d.nesne) if d.tur == "Uye" else ""
        return f"{ust}.{d.ad}" if ust else ""

    def d_Iken(self, d, g):
        self._dongu_basi(d, g, f"while {self.ifade(d.kosul).m}:")
        self.govde(d.govde.deyimler, g + 1)

    def d_Islev(self, d, g, yontem=False):
        girdiler = ["self"] if yontem else []
        tazeler = []
        for gi in d.girdiler:
            metin = self.ad(gi.ad)
            v = gi.varsayilan
            if v is not None and (v.tur in ("Sayi", "Yazi", "Sabit") or _sabit_sayi(v) is not None):
                metin += f"={self.ifade(v).m}"
            elif v is not None:
                # liste() gibi değişebilen varsayılan her çağrıda yeniden yapılır.
                if not girdiye_bakar(d, v):
                    self.notla("taze")
                    deger = self.ifade(v).m
                else:                     # komut f(puan, ek = puan): varsayılandaki puan programın değeri
                    self.dis_adlar = {x.ad for x in d.girdiler}
                    deger = self.ifade(v).m
                    self.dis_adlar = set()
                tazeler += [f"if {metin} is None:", f"    {metin} = {deger}"]
                metin += "=None"
            girdiler.append(metin)
        son = _iki_nokta_satiri(d)
        n = self.baslik(f"def {self.ad(d.ad)}({', '.join(girdiler)}):", g)
        self._sonuna_yorum(n, son)
        bitis = n
        girdi_adlari = {gi.ad for gi in d.girdiler}
        globaller = [a for a in self.b.islev_globalleri.get(id(d), []) if a not in girdi_adlari]
        if globaller:
            self.notla("global")
            bitis = self.yaz("global " + ", ".join(self.ad(a) for a in globaller), g + 1)
            self.son_baslik = bitis
        for metin in tazeler:
            bitis = self.yaz(metin, g + 1)
        self.parca(d.ilk().satir, son, n, bitis)
        self.son_tyd = max(self.son_tyd, son)
        eski = (self.yereller, self.tur_ici, self.param_tip)
        self.yereller = girdi_adlari | _yerel_atamalar(d.govde, set(globaller)) | ({"bu"} if yontem else set())
        self.tur_ici = yontem
        self.param_tip = self.param_tipleri.get(id(d), {})
        self.govde(d.govde.deyimler, g + 1)
        self.yereller, self.tur_ici, self.param_tip = eski

    def d_TurTanim(self, d, g):
        self.notla("tur")
        n = self.baslik(f"class {self.ad(d.ad)}:", g)
        self._sonuna_yorum(n, d.ad_b.satir)
        self.son_tyd = max(self.son_tyd, d.ad_b.satir)
        if not d.alanlar:
            self.parca(d.ilk().satir, d.ad_b.satir, n, n)
        else:
            girdiler, varsayilan_var = ["self"], False
            atamalar = []
            for a in d.alanlar:
                ad = self.ad(a.ad)
                v = a.varsayilan
                if v is None:
                    girdiler.append(f"{ad}=None" if varsayilan_var else ad)
                    atamalar.append(f"self.{ad} = {ad}")
                elif v.tur in ("Sayi", "Yazi", "Sabit", "Bicimli") or _sabit_sayi(v) is not None:
                    varsayilan_var = True
                    girdiler.append(f"{ad}={self.ifade(v).m}")
                    atamalar.append(f"self.{ad} = {ad}")
                else:
                    # liste() gibi değişebilen varsayılanlar her nesne için yeniden yapılır.
                    varsayilan_var = True
                    girdiler.append(f"{ad}=None")
                    atamalar.append(f"self.{ad} = {ad} if {ad} is not None else {self.ifade(v).m}")
            init = self.baslik(f"def __init__({', '.join(girdiler)}):", g + 1)
            self.parca(d.ilk().satir, d.ad_b.satir, n, init)
            for a, metin in zip(d.alanlar, atamalar):
                self._arasi(a.ilk().satir, g + 2)
                s = self.yaz(metin, g + 2)
                self._sonuna_yorum(s, a.son().satir)
                self.parca(a.ilk().satir, a.son().satir, s, s)
                self.son_tyd = max(self.son_tyd, a.son().satir)
        for k in d.komutlar:
            self._arasi(k.ilk().satir, g + 1, en_az_bos=1)
            self.d_Islev(k, g + 1, yontem=True)
            self.son_tyd = max(self.son_tyd, k.son().satir)
        if not d.alanlar and not d.komutlar:
            self.yaz("pass", g + 1)

    def d_Test(self, d, g):
        self.notla("test")
        kok = re.sub(r"\W+", "_", d.ad.lower()).strip("_") or "test"
        ad = "test_" + kok if not kok.startswith("test") else kok
        if not ad.isidentifier():
            ad = "test_" + str(d.ilk().satir)
        temel, i = ad, 2
        while ad in self.test_adlari:
            ad = f"{temel}_{i}"
            i += 1
        self.test_adlari.add(ad)
        son = _iki_nokta_satiri(d)
        n = self.baslik(f"def {ad}():", g)
        self._sonuna_yorum(n, son)
        bitis = n
        globaller = self.b.islev_globalleri.get(id(d), [])
        if globaller:
            self.notla("global")
            bitis = self.yaz("global " + ", ".join(self.ad(a) for a in globaller), g + 1)
            self.son_baslik = bitis
        self.parca(d.ilk().satir, son, n, bitis)
        self.son_tyd = max(self.son_tyd, son)
        eski = self.yereller
        self.yereller = set()
        self.govde(d.govde.deyimler, g + 1)
        self.yereller = eski

    def d_Dogrula(self, d, g):
        self.basit(d, g, [f"assert {self.ifade(d.kosul).m}"])

    def d_Dene(self, d, g):
        n = self.baslik("try:", g)
        self._sonuna_yorum(n, d.ilk().satir)
        self.parca(d.ilk().satir, d.ilk().satir, n, n)
        self.son_tyd = max(self.son_tyd, d.ilk().satir)
        self.govde(d.govde.deyimler, g + 1)
        olmazsa = next((c for c in d.cocuklar if not isinstance(c, Dugum)
                        and c.tur == ANAHTAR and c.deger == "olmazsa"), None)
        if olmazsa is None:
            self.yaz("except Exception:", g)
            self.yaz("pass", g + 1)
            return
        self._arasi(olmazsa.satir, g)
        hata_var = any(x.tur == "Ad" and x.ad == "hata" for x in _dugumler(d.hata_govde))
        # Python except'in adını blok bitince siler: içteki olmazsa ve programın kendi hata'sı bozulmasın.
        n = len(self.hata_adlari) + 1 + self.kendi_hatasi
        ad = "hata" if n == 1 else f"hata{n}"
        if hata_var:
            self.notla("hata")
        n = self.baslik(f"except Exception as {ad}:" if hata_var else "except Exception:", g)
        self._sonuna_yorum(n, olmazsa.satir)
        self.parca(olmazsa.satir, olmazsa.satir, n, n)
        self.son_tyd = max(self.son_tyd, olmazsa.satir)
        self.hata_adlari.append(ad)
        self.govde(d.hata_govde.deyimler, g + 1)
        self.hata_adlari.pop()

    # ------------------------------------------------------------------ ifadeler
    def hata_adi(self, x) -> Optional[str]:
        """olmazsa bloğunda yazdırılan / yazıya konan `hata`: Python'da hata nesnesinin kendisi."""
        if self.hata_adlari and x.tur == "Ad" and x.ad == "hata":
            return self.hata_adlari[-1]
        return None

    def _gosterim_riskli(self, d) -> bool:
        """Bu değerin TYD'deki ve Python'daki yazılışı farklı olabilir mi?"""
        t = d.tur
        if t == "Paren":
            return self._gosterim_riskli(d.ic)
        if t == "Sabit":
            return True
        if t == "Sayi":
            return isinstance(d.deger, float) and d.deger == int(d.deger)
        tip = self.tip(d)
        if tip in _GOSTERIMI_FARKLI or tip in self.b.turler:
            return True
        if t == "Ad" and d.ad in self.bolum_adlari:
            return True
        if t == "Ikili":
            if d.op == "/":
                a, b = _sabit_sayi(d.sol), _sabit_sayi(d.sag)
                # 7 / 2 = 3.5 iki dilde de aynı yazılır; 6 / 2 ise Python'da 3.0 olur
                return a is None or b is None or b == 0 or a % b == 0
            if d.op in ("+", "-", "*", "%"):
                return self._gosterim_riskli(d.sol) or self._gosterim_riskli(d.sag)
        if t == "Bicimli":
            return any(isinstance(p, Dugum) and self._gosterim_riskli(p) for p in d.parcalar)
        if t in ("Cagri", "Uye"):
            nesne = d.hedef.nesne if t == "Cagri" and d.hedef.tur == "Uye" else (
                d.nesne if t == "Uye" else None)
            if nesne is not None and self.tip(nesne).startswith("köprü#") and tip in ("sayı", H):
                return True              # Python kitaplığı ondalıklı sayı verebilir (9.0)
        if t == "Cagri" and d.hedef.tur == "Ad":
            if d.hedef.ad in self.bolum_adlari:
                return True
            if d.hedef.ad == "yazıya" and d.argumanlar:
                return self._gosterim_riskli(d.argumanlar[0])
        return False

    def ifade(self, d: Dugum) -> _I:
        t = d.tur
        if t == "Sayi":
            return _I(_sayi_metni(d))
        if t == "Yazi":
            return _I(py_yazi(d.deger))
        if t == "Bicimli":
            return self.bicimli(d)
        if t == "Sabit":
            return _I({True: "True", False: "False", None: "None"}[d.deger])
        if t == "Sozluk":
            return _I("{" + ", ".join(f"{self.ifade(k).m}: {self.ifade(v).m}"
                                      for k, v in d.ciftler) + "}")
        if t == "Ad":
            return self.ad_ifadesi(d)
        if t == "Paren":
            return _I(f"({self.ifade(d.ic).m})")
        if t == "Tekli":
            ic = self.ifade(d.ic)
            if d.op == "-":
                return _I("-" + self.sar(ic, ic.p < _EKSI), _EKSI)
            if ic.icerir is not None:
                x, n = ic.icerir
                return _I(f"{x} not in {n}", _KARS)
            return _I("not " + self.sar(ic, ic.p < _DEGIL), _DEGIL)
        if t == "Ikili":
            return self.ikili(d)
        if t == "Cagri":
            return self.cagri(d)
        if t == "Uye":
            return self.uye(d)
        return _I(f"None  # ({t})")

    def ad_ifadesi(self, d) -> _I:
        ad = d.ad
        if ad == "bu" and self.tur_ici:
            return _I("self")
        if ad == "hata" and self.hata_adlari:
            return _I(f"str({self.hata_adlari[-1]})")
        if ad in self.dis_adlar:
            return _I(f'globals()["{self.ad(ad)}"]')
        if ad in self.b.hesaplananlar and ad not in self.yereller:
            return _I(f"{self.ad(ad)}()")
        if self.yerlesik_mi(ad):
            if ad == "rastgele":
                self.ust_import("import random")
                return _I("random.randint")
            return _I(_YERLESIK_DEGER.get(ad, ad))
        if ad in self.modul_adlari or ad in self.alan_adlari:
            return _I(ad)
        return _I(self.ad(ad))

    def ust_import(self, satir: str):
        if satir == "import random" and self.alan_adlari.get("random") == "python:random":
            return                          # kullan python "random" zaten içe aktarıyor
        if satir not in self.ust_importlar:
            self.ust_importlar.append(satir)

    def ikili(self, d) -> _I:
        op = d.op
        py, p = _ISLEC[op]
        sol, sag = self.ifade(d.sol), self.ifade(d.sag)
        if op in ("=", "<>") and (d.sag.tur == "Sabit" and d.sag.deger is None
                                  or d.sol.tur == "Sabit" and d.sol.deger is None):
            py = "is" if op == "=" else "is not"
        if op == "+":
            sy, gy = self.yazisal(d.sol), self.yazisal(d.sag)
            if sy or gy:
                if not sy:
                    if self._gosterim_riskli(d.sol):
                        self.notla("gosterim")
                    sol = _I(f"str({sol.m})")
                    self.notla("str")
                if not gy:
                    if self._gosterim_riskli(d.sag):
                        self.notla("gosterim")
                    sag = _I(f"str({sag.m})")
                    self.notla("str")
        if p == _KARS:
            return _I(f"{self.sar(sol, sol.p <= p)} {py} {self.sar(sag, sag.p <= p)}", p)
        return _I(f"{self.sar(sol, sol.p < p)} {py} {self.sar(sag, sag.p <= p)}", p)

    def yazisal(self, d) -> bool:
        """Değer kesinlikle bir yazı mı (yazı türü, yazı sabiti ya da yazıyla + zinciri)?"""
        if d.tur in ("Yazi", "Bicimli"):
            return True
        if d.tur == "Paren":
            return self.yazisal(d.ic)
        if d.tur == "Ikili" and d.op == "+":
            return self.yazisal(d.sol) or self.yazisal(d.sag)
        if d.tur == "Ad" and d.ad == "hata" and self.hata_adlari:
            return True
        if d.tur == "Cagri" and d.hedef.tur == "Ad" and self.tip(d) == H and d.hedef.ad in self.b.islevler:
            # Kendi komutun en az bir yerde kesin yazı veriyorsa sonucu yazıdır.
            if d.hedef.ad in self.kendi_yazisi:
                return False                      # komut kendini çağırıyor: öteki ver'lere bakılır
            self.kendi_yazisi.add(d.hedef.ad)
            try:
                return any(x.tur == "Dondur" and x.deger is not None and self.yazisal(x.deger)
                           for x in _dugumler(self.b.islevler[d.hedef.ad].govde))
            finally:
                self.kendi_yazisi.discard(d.hedef.ad)
        return self.tip(d) == "yazı"

    def bicimli(self, d) -> _I:
        parcalar = []
        for p in d.parcalar:
            if isinstance(p, str):
                parcalar.append((False, p))
            else:
                parcalar.append((True, self.hata_adi(p) or self.ifade(p).m))
        ifadeler = [m for i, m in parcalar if i]
        q = "'" if any('"' in m for m in ifadeler) else '"'
        if any(q in m or "\\" in m for m in ifadeler):
            # f-yazısına sığmıyor: parçalar + ile birleştirilir
            self.notla("str")
            ogeler = [py_yazi(m) if not i else f"str({m})" for i, m in parcalar]
            return _I(" + ".join(ogeler), _TOPLA)
        govde = []
        for i, m in parcalar:
            if i:
                govde.append("{" + (" " + m if m.startswith("{") else m) + "}")
            else:
                govde.append(_kacis(m, q, suslu=True))
        return _I("f" + q + "".join(govde) + q)

    def arg_listesi(self, d, adlar: Optional[Dict[str, str]] = None) -> str:
        parcalar = [self.ifade(a).m for a in d.argumanlar]
        for ab, a in (d.adli or []):
            ad = (adlar or {}).get(ab.metin) or self.ad(ab.metin)
            parcalar.append(f"{ad}={self.ifade(a).m}")
        return ", ".join(parcalar)

    def adli(self, d) -> Dict[str, Dugum]:
        return {ab.metin: a for ab, a in (d.adli or [])}

    # ------------------------------------------------------------------ çağrılar
    def cagri(self, d, deyim=False):
        h = d.hedef
        if h.tur == "Ad" and self.yerlesik_mi(h.ad):
            return self.yerlesik_cagri(d, deyim)
        if h.tur == "Uye":
            return self.yontem_cagri(d, deyim)
        hedef = self.ifade(h)
        return _I(f"{self.atom(hedef)}({self.arg_listesi(d)})")

    def aralik(self, d, dongu=False) -> _I:
        self.notla("aralik")
        a = d.argumanlar
        adim = self.adli(d).get("adım")
        isaret = 1
        if adim is not None:
            s = _sabit_sayi(adim)
            isaret = -1 if (s is not None and s < 0) else 1
        if any(self._bolmeli(x) for x in list(a) + ([adim] if adim is not None else [])) and (
                adim is not None and self._bolmeli(adim)):
            # range ondalıklı adım almaz: sayılar tek tek hesaplanır
            b = self.ifade(a[0]) if len(a) > 1 else _I("1")
            s, x = self.ifade(a[-1]), self.ifade(adim)
            i = self._degisken(b.m, s.m, x.m)
            adet = (f"int(({s.m} - {self.sar(b, b.p <= _TOPLA)}) / {self.sar(x, x.p <= _CARP)} + 1e-9) + 1")
            return _I(f"[round({self.sar(b, b.p < _TOPLA)} + {i} * {self.sar(x, x.p <= _CARP)}, 10) "
                      f"for {i} in range({adet})]")
        bas, son = ("1", a[0]) if len(a) == 1 else (self.ifade(a[0]).m, a[1])
        s = _sabit_sayi(son)
        if s is not None:
            son_m = str(s + isaret)
        elif son.tur == "Ikili" and son.op == ("-" if isaret > 0 else "+") \
                and _sabit_sayi(son.sag) == 1:
            son_m = self.ifade(son.sol).m
        else:
            x = self.ifade(son)
            son_m = f"{self.sar(x, x.p < _TOPLA)} {'+' if isaret > 0 else '-'} 1"
        if self._bolmeli(son):
            son_m = f"int({self.ifade(son).m}) {'+' if isaret > 0 else '-'} 1"
        if len(a) > 1 and self._bolmeli(a[0]):
            bas = f"int({bas})"
        parcalar = [bas, son_m]
        if adim is not None:
            parcalar.append(self.ifade(adim).m)
        metin = f"range({', '.join(parcalar)})"
        return _I(metin if dongu else f"list({metin})")

    def yerlesik_cagri(self, d, deyim=False):
        ad = d.hedef.ad
        a = [self.ifade(x) for x in d.argumanlar]
        if ad == "aralık":
            return self.aralik(d)
        if ad == "liste":
            return _I("[" + ", ".join(x.m for x in a) + "]")
        if ad == "hata_ver":
            if deyim:
                return [f"raise ValueError({a[0].m if a else ''})"]
            self.karsiligi_yok("hata_ver bir ifadenin içinde")
            return _I(f"hata_ver({a[0].m if a else ''})")
        if ad == "sayıya" and a:
            arg = d.argumanlar[0]
            if self.tip(arg) == "sayı":
                return a[0]
            if arg.tur == "Yazi" and ("." in arg.deger or "," in arg.deger):
                return _I(f"float({py_yazi(arg.deger.replace(',', '.'))})")
            self.notla("sayiya")
            return _I(f"int({a[0].m})")
        if ad == "yazıya":
            if a and self._gosterim_riskli(d.argumanlar[0]):
                self.notla("gosterim")
            return _I(f"str({', '.join(x.m for x in a)})")
        if ad == "rastgele":
            self.ust_import("import random")
            return _I(f"random.randint({', '.join(x.m for x in a)})")
        py = {"uzunluk": "len", "girdi": "input", "yuvarla": "round", "mutlak": "abs",
              "en_büyük": "max", "en_küçük": "min", "toplam": "sum"}.get(ad, ad)
        if ad == "yuvarla":
            self.notla("yuvarla")
        return _I(f"{py}({self.arg_listesi(d)})")

    def yontem_cagri(self, d, deyim=False):
        h = d.hedef
        nesne, ad = h.nesne, h.ad
        tip = self.tip(nesne)
        if tip.startswith("köprü#"):
            return self.kopru_cagri(d, tip)
        if tip.startswith("alan:"):
            return self.alan_cagri(d, tip[5:], deyim)
        if tip == "zaman":
            return self.zaman_cagri(d)
        if tip == "veritabanı":
            return self.vt_cagri(d, deyim)
        if tip in ("liste", "yazı", "sözlük"):
            return self.hazir_yontem(d, tip, deyim)
        if tip == H and ad not in self.tur_komutlari:
            if ad in _LISTEYE_OZGU or ad in ("içerir", "parça", "boş_mu", "çıkar"):
                return self.hazir_yontem(d, "liste", deyim)
            sira = self.tip(d.argumanlar[0]) if d.argumanlar else ""
            kok = nesne.hedef.nesne if nesne.tur == "Cagri" and nesne.hedef.tur == "Uye" else None
            ic = self.icindekiler.get(kok.ad) if kok is not None and kok.tur == "Ad" else None
            if ad == "koy" and ic in ({"liste"}, {"sözlük"}):
                return self.hazir_yontem(d, next(iter(ic)), deyim)
            if ad == "koy" and (sira == "sayı" and (self.ic_liste or not self.sayi_anahtarli)
                                or sira == H and not self.sozluk_var):
                return self.hazir_yontem(d, "liste", deyim)      # tahta.öğe(1).koy(2, "x")
            if ad in _YAZIYA_OZGU:
                return self.hazir_yontem(d, "yazı", deyim)
            if ad in _SOZLUGE_OZGU:
                return self.hazir_yontem(d, "sözlük", deyim)
        return _I(f"{self.atom(self.ifade(nesne))}.{self.uye_adi(h)}({self.arg_listesi(d)})")

    def uye_adi(self, h) -> str:
        if self.tip(h.nesne) in self.b.turler:
            return self.ad(h.ad)
        if h.nesne.tur == "Ad" and h.nesne.ad == "bu":
            return self.ad(h.ad)
        return h.ad

    def _degisken(self, *metinler) -> str:
        for ad in ("x", "öğe", "eleman", "değer", "e"):
            if not any(re.search(r"(?<!\w)" + ad + r"(?!\w)", m) for m in metinler):
                return ad
        return "_x"

    def _sira(self, x: Dugum) -> str:
        """1'den sayılan TYD sırasını 0'dan sayılan Python sırasına çevirir."""
        s = _sabit_sayi(x)
        if s is not None:
            return str(s - 1)
        if self._bolmeli(x):
            return f"int({self.ifade(x).m}) - 1"          # Python'da sıra 3.0 olamaz
        if x.tur == "Ikili" and x.op == "+" and _sabit_sayi(x.sag) == 1:
            return self.ifade(x.sol).m
        i = self.ifade(x)
        return f"{self.sar(i, i.p < _TOPLA)} - 1"

    def _tam(self, x: Dugum) -> str:
        """Python'un tam sayı istediği yerdeki ifade (6 / 2 orada 3.0 olamaz)."""
        return f"int({self.ifade(x).m})" if self._bolmeli(x) else self.ifade(x).m

    def hazir_yontem(self, d, tur, deyim=False):
        h = d.hedef
        ad = h.ad
        n = self.atom(self.ifade(h.nesne))
        args = d.argumanlar
        a = [self.ifade(x) for x in args]

        def arg(i, sart=_ATOM):
            return self.sar(a[i], a[i].p < sart) if i < len(a) else ""

        if ad == "içerir" and a:
            x = a[0].m
            if tur == "yazı" and self.tip(args[0]) not in ("yazı", H):
                x = f"str({x})"
            else:
                x = self.sar(a[0], a[0].p <= _KARS)
            return _I(f"{x} in {n}", _KARS, icerir=(x, n))
        if ad == "boş_mu":
            return _I(f"len({self.ifade(h.nesne).m}) == 0", _KARS)
        if ad == "parça" and len(args) == 2:
            self.notla("sira")
            return _I(f"{n}[{self._sira(args[0])}:{self._tam(args[1])}]")
        if tur == "liste":
            if ad == "ekle":
                return _I(f"{n}.append({a[0].m})")
            if ad == "çıkar":
                return _I(f"{n}.remove({a[0].m})")
            if ad == "sırala":
                self.notla("sirala")
                gore = self.adli(d).get("göre")
                return _I(f"{n}.sort(key={self.ifade(gore).m})" if gore is not None else f"{n}.sort()")
            if ad == "ters":
                return _I(f"{n}.reverse()")
            if ad == "öğe" and args:
                self.notla("sira")
                return _I(f"{n}[{self._sira(args[0])}]")
            if ad in ("süz", "dönüştür", "bul") and a:
                f = self.atom(a[0])
                v = self._degisken(n, f)
                if ad == "süz":
                    return _I(f"[{v} for {v} in {n} if {f}({v})]")
                if ad == "dönüştür":
                    return _I(f"[{f}({v}) for {v} in {n}]")
                return _I(f"next(({v} for {v} in {n} if {f}({v})), None)")
            if ad == "ilk":
                self.notla("sira")
                return _I(f"{n}[0]")
            if ad == "son":
                return _I(f"{n}[-1]")
            if ad == "sıra" and a:
                self.notla("sira")
                x = self.sar(a[0], a[0].p <= _KARS)
                return _I(f"{n}.index({a[0].m}) + 1 if {x} in {n} else 0", _KOSUL)
            if ad == "birleştir":
                ayrac = a[0] if a else _I('""')
                ayrac_m = self.atom(ayrac)
                if a and not self.yazisal(args[0]):
                    ayrac_m = f"str({ayrac.m})"
                nesne = h.nesne
                if nesne.tur == "Ad" and nesne.ad in self.yazi_listeleri or (
                        nesne.tur == "Cagri" and nesne.hedef.tur == "Ad" and nesne.hedef.ad == "liste"
                        and all(x.tur == "Yazi" for x in nesne.argumanlar)):
                    return _I(f"{ayrac_m}.join({self.ifade(nesne).m})")
                v = self._degisken(n)
                return _I(f"{ayrac_m}.join(str({v}) for {v} in {n})")
            if ad == "ekle_başa":
                return _I(f"{n}.insert(0, {a[0].m})")
            if ad == "koy" and len(args) == 2:          # liste.koy(2, x) → l[1] = x
                self.notla("sira")
                if deyim:
                    return [f"{n}[{self._sira(args[0])}] = {a[1].m}"]
                return _I(f"{n}.__setitem__({self._sira(args[0])}, {a[1].m})")
        if tur == "yazı":
            if ad in ("büyük", "küçük"):
                self.notla("buyuk")
                return _I(f"{n}.{'upper' if ad == 'büyük' else 'lower'}()")
            if ad == "böl" and args and args[0].tur == "Yazi" and args[0].deger == "":
                return _I(f"list({self.ifade(h.nesne).m})")
            if ad == "böl":
                return _I(f"{n}.split({a[0].m if a else ''})")
            if ad == "değiştir" and len(a) == 2:
                return _I(f"{n}.replace({a[0].m}, {a[1].m})")
            if ad == "kırp":
                return _I(f"{n}.strip()")
            if ad == "başlıyor_mu" and a:
                return _I(f"{n}.startswith({a[0].m})")
            if ad == "bitiyor_mu" and a:
                return _I(f"{n}.endswith({a[0].m})")
            if ad == "tekrar" and a:
                return _I(f"{n} * {self._tam(args[0]) if self._bolmeli(args[0]) else arg(0)}", _CARP)
            if ad == "harfler":
                return _I(f"list({self.ifade(h.nesne).m})")
        if tur == "sözlük":
            if ad == "al" and a:
                if len(a) == 2:
                    return _I(f"{n}.get({a[0].m}, {a[1].m})")
                return _I(f"{n}[{a[0].m}]")
            if ad == "koy" and len(a) == 2:
                if deyim:
                    return [f"{n}[{a[0].m}] = {a[1].m}"]
                return _I(f"{n}.update({{{a[0].m}: {a[1].m}}})")
            if ad == "çıkar" and a:
                if deyim:
                    return [f"del {n}[{a[0].m}]"]
                return _I(f"{n}.pop({a[0].m})")
            if ad == "anahtarlar":
                return _I(f"list({n}.keys())")
            if ad == "değerler":
                return _I(f"list({n}.values())")
        return _I(f"{n}.{ad}({self.arg_listesi(d)})")

    # ------------------------------------------------------------------ hazır kitaplıklar
    def alan_import(self, alan: str, satir: str):
        liste = self.alan_kullanimi.setdefault(alan, [])
        if satir not in liste:
            liste.append(satir)

    def alan_cagri(self, d, alan, deyim=False):
        ad = d.hedef.ad
        a = [self.ifade(x).m for x in d.argumanlar]
        adli = self.adli(d)
        tam = f"{d.hedef.nesne.ad if d.hedef.nesne.tur == 'Ad' else alan}.{ad}"

        def yazi(i):
            x = d.argumanlar[i]
            return a[i] if self.tip(x) == "yazı" else f"str({a[i]})"

        if alan == "dosya" and len(a) >= ({"içindekiler": 0}.get(ad, 1)):
            if ad in ("oku", "satırlar", "yaz", "var_mı", "sil", "klasör_yap", "kaydet", "yükle"):
                self.alan_import("dosya", "from pathlib import Path")
            if ad in ("kaydet", "yükle"):
                self.alan_import("dosya", "import json")
            if ad == "oku":
                return _I(f'Path({a[0]}).read_text(encoding="utf-8")')
            if ad == "satırlar":
                return _I(f'Path({a[0]}).read_text(encoding="utf-8").splitlines()')
            if ad == "yaz" and len(a) == 2:
                return _I(f'Path({a[0]}).write_text({yazi(1)}, encoding="utf-8")')
            if ad == "ekle" and len(a) == 2:
                self.notla("dosya_ekle")
                x = d.argumanlar[1]
                satir = py_yazi(x.deger + "\n") if x.tur == "Yazi" else f'{yazi(1)} + "\\n"'
                if deyim:
                    return [f'with open({a[0]}, "a", encoding="utf-8") as f:',
                            f'    f.write({satir})']
                return _I(f'open({a[0]}, "a", encoding="utf-8").write({satir})')
            if ad == "var_mı":
                return _I(f"Path({a[0]}).exists()")
            if ad == "sil":
                return _I(f"Path({a[0]}).unlink()")
            if ad == "klasör_yap":
                return _I(f"Path({a[0]}).mkdir(parents=True, exist_ok=True)")
            if ad == "içindekiler":
                self.alan_import("dosya", "import os")
                return _I(f"sorted(os.listdir({a[0] if a else py_yazi('.')}), key=str.lower)")
            if ad == "kaydet" and len(a) == 2:
                return _I(f'Path({a[0]}).write_text(json.dumps({a[1]}, ensure_ascii=False, indent=2), '
                          f'encoding="utf-8")')
            if ad == "yükle":
                return _I(f'json.loads(Path({a[0]}).read_text(encoding="utf-8"))')
        if alan == "matematik":
            sonuc = self._matematik(ad, [self.ifade(x) for x in d.argumanlar])
            if sonuc is not None:
                return sonuc
        if alan == "tarih":
            self.notla("tarih")
            if ad == "şimdi":
                self.alan_import("tarih", "from datetime import datetime")
                return _I("datetime.now()")
            if ad == "bugün":
                self.alan_import("tarih", "from datetime import date")
                return _I("date.today()")
            if ad == "oluştur" and len(a) >= 3:
                self.alan_import("tarih", "from datetime import datetime")
                ek = [f"{ing}={self.ifade(adli[tr]).m}" for tr, ing in
                      (("saat", "hour"), ("dakika", "minute"), ("saniye", "second")) if tr in adli]
                return _I(f"datetime({', '.join(a[:3] + ek)})")
            if ad == "bekle" and a:
                self.alan_import("tarih", "import time")
                return _I(f"time.sleep({a[0]})")
        if alan == "internet" and a:
            if ad in ("al", "veri_al"):
                self.alan_import("internet", "from urllib.request import urlopen")
                metin = f'urlopen({a[0]}).read().decode("utf-8")'
                if ad == "veri_al":
                    self.alan_import("internet", "import json")
                    return _I(f"json.loads({metin})")
                return _I(metin)
            if ad == "indir" and len(a) == 2:
                self.alan_import("internet", "from urllib.request import urlretrieve")
                return _I(f"urlretrieve({a[0]}, {a[1]})")
        if alan == "veritabanı" and ad == "aç" and a:
            self.alan_import("veritabanı", "import sqlite3")
            return _I(f"sqlite3.connect({a[0]})")
        if alan not in ("yapay_zekâ", "oyun", "oyun3b"):
            self.karsiligi_yok(tam)
        return _I(f"{self.atom(self.ifade(d.hedef.nesne))}.{ad}({self.arg_listesi(d)})")

    def _matematik(self, ad, a) -> Optional[_I]:
        """kullan matematik → math (TYD'de açılar derece, Python'da radyan)."""
        if len(a) != {"rastgele_ondalık": 0, "üs": 2, "uzaklık": 4, "açı": 4}.get(ad, 1):
            return None
        if ad == "rastgele_ondalık":
            self.alan_import("matematik", "import random")
            return _I("random.random()")
        m = [x.m for x in a]
        if ad in ("sin", "cos", "tan", "açı"):
            self.notla("aci")
        if ad in ("karekök", "üs", "uzaklık"):
            self.notla("gosterim")              # 4 yerine 4.0
        if ad == "üs":
            self.alan_import("matematik", "import math")
            # math.pow değil: o 1.2676506002282294e+30 verir, pow(2, 100) TYD'deki gibi tam kalır
            return _I(f"pow({m[0]}, {m[1]})")
        if ad == "karekök":
            metin = f"math.sqrt({m[0]})"
        elif ad in ("sin", "cos", "tan"):
            metin = f"math.{ad}(math.radians({m[0]}))"
        elif ad in ("aşağı_yuvarla", "yukarı_yuvarla"):
            metin = f"math.{'floor' if ad == 'aşağı_yuvarla' else 'ceil'}({m[0]})"
        elif ad == "uzaklık":
            metin = f"math.dist(({m[0]}, {m[1]}), ({m[2]}, {m[3]}))"
        elif ad == "açı":
            x1, y1 = (self.sar(x, x.p <= _TOPLA) for x in a[:2])
            metin = f"math.degrees(math.atan2({m[3]} - {y1}, {m[2]} - {x1}))"
        else:
            return None
        self.alan_import("matematik", "import math")
        return _I(metin)

    def zaman_cagri(self, d):
        h = d.hedef
        n = self.atom(self.ifade(h.nesne))
        a = [self.ifade(x) for x in d.argumanlar]
        adli = self.adli(d)
        ad = h.ad
        if ad == "ekle":
            self.alan_import("tarih", "from datetime import timedelta")
            ek = [f"{ing}={self.ifade(adli[tr]).m}" for tr, ing in
                  (("gün", "days"), ("hafta", "weeks"), ("saat", "hours"), ("dakika", "minutes"),
                   ("saniye", "seconds")) if tr in adli]
            return _I(f"{n} + timedelta({', '.join(ek)})", _TOPLA)
        if ad == "gün_farkı" and a:
            return _I(f"({self.sar(a[0], a[0].p < _TOPLA)} - {n}).days")
        if ad == "saniye_farkı" and a:
            return _I(f"({self.sar(a[0], a[0].p < _TOPLA)} - {n}).total_seconds()")
        if ad == "önce_mi" and a:
            return _I(f"{n} < {self.sar(a[0], a[0].p <= _KARS)}", _KARS)
        if ad == "saat_yazısı":
            return _I(f'{n}.strftime("%H:%M")')
        self.karsiligi_yok(f"tarih.{ad}")
        return _I(f"{n}.{ad}({self.arg_listesi(d)})")

    def vt_cagri(self, d, deyim=False):
        h = d.hedef
        n = self.atom(self.ifade(h.nesne))
        a = [self.ifade(x).m for x in d.argumanlar]
        ad = h.ad
        if ad in ("çalıştır", "sorgula", "ilk") and a:
            degerler = a[1:]
            if not degerler:
                cagri = f"{n}.execute({a[0]})"
            elif len(degerler) == 1:
                cagri = f"{n}.execute({a[0]}, ({degerler[0]},))"
            else:
                cagri = f"{n}.execute({a[0]}, ({', '.join(degerler)}))"
            if ad == "çalıştır":
                return [cagri, f"{n}.commit()"] if deyim else _I(cagri)
            self.notla("veritabani")
            return _I(cagri + (".fetchall()" if ad == "sorgula" else ".fetchone()"))
        if ad == "kapat":
            return _I(f"{n}.close()")
        self.karsiligi_yok(f"veritabanı.{ad}")
        return _I(f"{n}.{ad}({self.arg_listesi(d)})")

    # ------------------------------------------------------------------ köprü
    def _kopru(self, tip):
        try:
            _i, k, uyeler, _tur = self.den.kopru_cozumle(tip)
        except (ValueError, IndexError, KeyError):
            return None, {}
        return k, uyeler

    def kopru_cagri(self, d, tip):
        h = d.hedef
        k, uyeler = self._kopru(tip)
        n = self.atom(self.ifade(h.nesne))
        u = uyeler.get(h.ad)
        if k is None or "python" not in k.hedefler or u is None:
            if k is not None and "python" not in k.hedefler:
                self.notla("kopru")
            return _I(f"{n}.{h.ad}({self.arg_listesi(d)})")
        adlar = {g.ad: (g.yabanci or g.ad) for g in u.girdiler}
        return _I(f"{n}.{u.yabanci or u.ad}({self.arg_listesi(d, adlar)})")

    def uye(self, d) -> _I:
        n = self.atom(self.ifade(d.nesne))
        tip = self.tip(d.nesne)
        if tip.startswith("köprü#"):
            k, uyeler = self._kopru(tip)
            u = uyeler.get(d.ad)
            if k is not None and "python" in k.hedefler and u is not None:
                return _I(f"{n}.{u.yabanci or u.ad}")
            return _I(f"{n}.{d.ad}")
        if tip == "alan:matematik" and d.ad == "pi":
            self.alan_import("matematik", "import math")
            return _I("math.pi")
        if tip == "zaman":
            ing = {"yıl": "year", "ay": "month", "gün": "day", "saat": "hour", "dakika": "minute",
                   "saniye": "second"}.get(d.ad)
            if ing:
                return _I(f"{n}.{ing}")
            if d.ad == "haftanın_günü":
                return _I(f"{n}.isoweekday()")
            self.karsiligi_yok(f"tarih.{d.ad}")
        return _I(f"{n}.{self.uye_adi(d)}")


def _importlari_birlestir(satirlar: List[str]) -> List[str]:
    """from datetime import datetime + from datetime import timedelta → tek satır."""
    sonuc: List[str] = []
    kimden: Dict[str, int] = {}
    for s in satirlar:
        m = re.fullmatch(r"from (\S+) import (.+)", s)
        if m and m.group(1) in kimden:
            i = kimden[m.group(1)]
            sonuc[i] += ", " + m.group(2)
        else:
            if m:
                kimden[m.group(1)] = len(sonuc)
            sonuc.append(s)
    return sonuc


def _hata_sonucu(metin: str) -> dict:
    return {"basarili": False, "python": "", "parcalar": [], "notlar": [], "hata": metin}


def python_karsiligi(kod: str, klasor: str = "") -> dict:
    """TYD kodunun öğretici Python karşılığı (sözleşme modül belgesinde)."""
    if not isinstance(kod, str):
        kod = ""
    dizin = klasor if isinstance(klasor, str) and klasor and os.path.isdir(klasor) else None
    try:
        try:
            agac, teshisler = cozumle(kod)
        except RecursionError:
            return _hata_sonucu(Teshis("TYD0112", 1, 1, 1, 2, ileti("TYD0112")).metin())
        den = _KayitliDenetci(agac, dizin)
        bilgi, ek = den.calistir()
        hatalar = sorted([t for t in teshisler + ek if t.onem == "hata"],
                         key=lambda t: (t.satir, t.sutun))
        if hatalar:
            try:                                                # editörün gösterdiği (açıklanmış) ileti
                from ..diller.tyd_dili import _cozumle_denetle
            except ImportError:
                from diller.tyd_dili import _cozumle_denetle  # type: ignore
            aciklanan = [t for t in _cozumle_denetle(kod, dizin)[2] if t.onem == "hata"]
            return _hata_sonucu((aciklanan or hatalar)[0].metin())
        # İki geçiş: ilkinde hazır kitaplıkların (dosya, tarih ...) hangi import'ları gerektirdiği
        # toplanır; ikincisinde bunlar `kullan` satırının yerine yazılır.
        on = _Cevirmen(agac, bilgi, den, kod)
        on.cevir()
        return _Cevirmen(agac, bilgi, den, kod, alan_kullanimi=on.alan_kullanimi).cevir()
    except RecursionError:
        return _hata_sonucu("Program çok iç içe; Python karşılığı hazırlanamadı.")
    except Exception:  # noqa: BLE001 - panel hiçbir girdide çökmemeli
        return _hata_sonucu("Bu programın Python karşılığı hazırlanırken bir sorun çıktı.")
