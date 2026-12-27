"""TYD → GDScript, hızlı yol: türü kesin olan değerlerde işlev çağrısı yerine düz GDScript.

GDScript'te bir işlev çağrısı bir toplamadan yaklaşık 20 kat pahalıdır. gdscript_uretici.py her
işlemi T.topla(a, b) gibi bir çağrıyla yazar; buradaki HizliUretici, gd_turler.py'nin KESİN bildiği
türlerde a + b yazar. Emin olunmayan her yerde üst sınıfın (GdUretici) yazdığı aynen kalır.

Anlam değişmemelidir. Kurallar:
- Hata: satır _st'de, "durdu ya da bekleyen hata var" bilgisi _dur'dadır (main.gd'nin değişkenleri;
  T.hata / T.bitir / T.hata_al günceller). Hata verebilen her deyimden sonra `if _dur: return` yazılır;
  bu yüzden hatadan sonraki uydurma değer (null) hiçbir düz işleme ulaşmaz.
- Sayı işlemleri ve karşılaştırmaları YALNIZCA burada yazılır: _hesap (+ - * / %), _ondalik (ondalıklı
  işlem), _karsilastir (< > <= >= = <>). Sayıların anlamı yalnızca tyd.gd'dedir; burada düz yazılan işlem,
  sonucu T.topla / T.az ... ile her zaman aynı çıkan işlemdir. Gerisi T'ye kalır: 64 bite sığmayabilen tam
  sayı işlemi (gd_turler: s), 0'a çok yakın ya da çok büyük (ARADA, BUYUK) çıkan ondalıklı işlem, birbirine
  yakın ondalıkların karşılaştırması (YAKIN), ondalıkla kalan (%).
- "f" (ondalık) türündeki değer çok büyükse ya da 0 ise tam sayı olarak durabilir (T.topla böyle verebilir).
- Üç nitelik: saglam (hata olsa bile değer kendi türündedir), hatasiz (hata veremez), saf (iki kez
  hesaplanabilir). Düz işlem yalnızca saglam değerlerle yapılır.
- "yalın" istenen sayı (karşılaştırma, ondalıkla işlem, konum): 3.0 ile 3 ayrımı önemsizdir, sade()
  gerekmez.
"""
import re
from typing import List, NamedTuple, Optional

from . import gd_turler as GT
from .agac import Dugum
from .denetci import YERLESIKLER, YONTEMLER
from .gd_turler import Tip, sayi_mi, tek_cesit, yalniz
from .gdscript_uretici import _ISLEMLER, _KARSILASTIRMALAR, _KODSUZ, YOK, GdUretici, _sayi, gd_kodla, gd_yazi
from .satir_yeri import dosyada
from .uretici import dugumler, girdiye_bakar

# Bu kadar (göreli) yakın iki ondalık sayıyı T.az / T.ayni ... karşılaştırır. Onların payından
# (yuvarlama artığı, 1e-9 gibi) hep büyük olmalıdır.
YAKIN = 1e-6
UZAK = "0.001"                        # farkı bundan büyük iki sayı hiçbir zaman "yakın" değildir (tyd.gd: yakin)
# Toplama ve çıkarmanın düz ondalık sonucu yalnızca mutlak değeri 0.002 ile 2 üzeri 40 arasındaysa kullanılır:
# altı yuvarlama artığı olabilir (0.3 - 0.1 - 0.2), üstü tam sayı olarak hesaplanmalı olabilir; kararı T.topla
# verir. Tek karşılaştırma iki karşılaştırmadan hızlıdır: | |x| - 2 üzeri 39 | < 2 üzeri 39 - 0.002.
ARADA = "absf(absf({0}) - 549755813888.0) < 549755813887.998"
BUYUK = f"{1 << 52}.0"               # çarpma ve bölme: bundan küçükse düz sonuç doğrudur
# k(d, KONUM): değer yalnızca konuma / açıya yazılacak (32 bit, 0.01'e yuvarlanarak okunur): artık önemsiz.
KONUM = "konum"
_TERS = {"<": ">", ">": "<", "<=": ">=", ">=": "<=", "=": "=", "<>": "<>"}
# Bu adlar hiçbir nesneyi silmez ve fizik kurmaz. Burada olmayan (yeni eklenen) bir komut kullanan
# oyunda nesnelerin silinmiş olabileceği hep denetlenir.
_ZARARSIZ = ((set(GT._OYUN) | {"karolar"}) - {"sahne", "harita"}) | (set(GT._NESNE_KOMUT) - {"sil"}) \
    | set(GT._NESNE_OZELLIK) | {"renk"} | set(GT._MATEMATIK) | {"pi", "rastgele_ondalık"} \
    | {ad for y in YONTEMLER.values() for ad in y}


# Listeyi / sözlüğü değiştiren ya da girdi olarak verilen komutu çalıştıran yöntemler.
_DEGISTIREN = ("süz", "dönüştür", "bul", "sırala", "ekle", "ekle_başa", "çıkar", "koy", "ters")


class Parca(NamedTuple):
    """Ondalık değerin parçaları: ham (hatasız, hep gerçek ondalık), hamın geçerli olduğu koşullar (yumusak:
    konumda önemsiz olanlar) ve koşullar tutmazsa hesaplanacak kod. duz: hamdan elde edilen asıl değer."""
    ham: str
    yumusak: tuple
    sert: tuple
    yavas: str
    duz: str = ""


class K(NamedTuple):
    """Üretilen ifade: kodu, türü ve nitelikleri (bkz. dosyanın başı). ucuz: tek değişken ya da sabit."""
    kod: str
    tip: Tip
    saglam: bool = False
    hatasiz: bool = False
    saf: bool = False
    ucuz: bool = False
    parca: Optional[Parca] = None


def _yedekli(kod: str, t: Tip) -> Optional[str]:
    """Hatada null dönebilen çağrı: tür sayı / mantık / yazı ise o türden bir değere çevrilir."""
    if sayi_mi(t):
        return f"T.sayi_olsun({kod})"
    if yalniz(t, "b"):
        return f"T.mantik_olsun({kod})"
    if yalniz(t, "s"):
        return f"T.yazi_olsun({kod})"
    return None


def _gd_turu(t: Tip) -> Optional[str]:
    """Hep aynı türden değer tutan değişkenin tanımı (": int = 0"): türlü değişkende işlem iki kat hızlı.
    Değişkene yalnızca saglam değer yazılır (_d_atama). Ondalık türsüz kalır: değer tam sayı da olabilir."""
    for tur, tanim in (("i", "int = 0"), ("b", "bool = false"), ("s", 'String = ""')):
        if yalniz(t, tur):
            return tanim
    return "Array = []" if tek_cesit(t, "L") else "Dictionary = {}" if tek_cesit(t, "D") else None


def _bos_deger(t: Tip) -> str:
    """Komut hatayla bitince dönen değer: cevabının türünden bir şey."""
    return "0" if sayi_mi(t) else "false" if yalniz(t, "b") else '""' if yalniz(t, "s") else "null"


class HizliUretici(GdUretici):
    SATIR = "_st"

    def __init__(self, agac: Dugum, bilgi, dizin: str = ""):
        super().__init__(agac, bilgi, dizin)
        if self.kopruler:                   # Godot nesneleri: neyin değiştiği bilinemez
            self.tr = None
        else:
            self.tr = GT.Turler(agac, bilgi, GT.yerel_adlar(agac, bilgi))
        self.yer = None                     # içinde bulunulan komut (gd_turler: yer)
        self.hata_degeri = ""               # hatada komuttan dönülen değer ("": _ready)
        self.on: Optional[List[str]] = None  # deyimden önce hesaplanan değerlerin satırları
        self.on_adlar = {}                  # kod → o değerin adı (bu deyimde)
        self.on_g = 0
        self.bellek = {}                    # (ifade, yalın) → K: bu deyimde bir kez üretilir
        self.tipler, self.etkililer = {}, {}
        self.acik = False                   # son deyimden sonra _dur'a bakılmalı mı?
        self.kirildi = False                # döngüden hata yüzünden çıkılabilir mi (break)?
        adlar = {d.ad for x in agac.deyimler for d in dugumler(x) if d.tur == "Uye"}
        for x in agac.deyimler:
            if x.tur == "TurTanim":
                adlar -= {a.ad for a in x.alanlar if a.ad != "sil"} | {k.ad for k in x.komutlar if k.ad != "sil"}
        bilinen = self.tr is not None and adlar <= _ZARARSIZ | {"sil", "sahne", "harita"}
        self.silinmez = bilinen and not adlar & {"sil", "sahne"}
        self.fiziksiz = bilinen and "harita" not in adlar and not any(
            ab.metin == "fizik" for x in agac.deyimler for d in dugumler(x) if d.tur == "Cagri"
            for ab, _a in (d.adli or []))

    def _turu(self, ad: str, yer) -> Optional[str]:
        """Adın GDScript türü ("int = 0") ya da None (her türden değer tutabilir)."""
        if self.tr is None or ad == "hata" or ad in self.tr.alan_adlari:
            return None
        return _gd_turu(self.tr.al(("y", id(yer), ad) if yer is not None else ("g", ad)))

    def _turlu_mu(self, ad: str) -> bool:
        if self.yerel_mi(ad):
            return not any(g.ad == ad for g in self.yer.girdiler) and self._turu(ad, self.yer) is not None
        return self._turu(ad, None) is not None

    def degisken(self, ad: str) -> str:
        tur = self._turu(ad, None)
        return super().degisken(ad) if tur is None else f"var v_{gd_kodla(ad)}: {tur}"

    def ek_degiskenler(self) -> List[str]:
        return ["var _st := 0          # çalışan satır", "var _dur := false     # oyun durdu ya da bekleyen hata var",
                "var _der := 0         # iç içe çağrı derinliği"]

    def tip(self, d: Dugum) -> Tip:
        if self.tr is None:
            return GT.BILINMEZ
        if id(d) not in self.tipler:
            self.tipler[id(d)] = self.tr.tip(d, self.yer)
        return self.tipler[id(d)]

    # ------------------------------------------------------------- deyimden önce hesaplama
    def _yan_etkili(self, d: Dugum) -> bool:
        """İfade programın bir komutunu çalıştırabilir mi (değerleri değiştirebilir mi)?"""
        if id(d) not in self.etkililer:
            self.etkililer[id(d)] = self._etkili_mi(d)
        return self.etkililer[id(d)]

    def _etkili_mi(self, d: Dugum) -> bool:
        for x in dugumler(d):
            if x.tur == "Ad" and x.ad in self.b.hesaplananlar and not self.yerel_mi(x.ad):
                return True
            if x.tur != "Cagri":
                continue
            h = x.hedef
            if h.tur == "Ad" and h.ad in YERLESIKLER and not self.yerel_mi(h.ad) \
                    and h.ad not in self.b.program_degerleri and h.ad not in self.b.islevler:
                continue
            if h.tur == "Uye":
                cesitler = {y[0] if isinstance(y, tuple) else y for y in self.tip(h.nesne).a}
                if cesitler == {"n"} and h.ad in ("çarpıştı_mı", "yerde_mi", "ekranda_mı") \
                        or cesitler and cesitler <= {"L", "D", "s", "A"} and h.ad not in _DEGISTIREN:
                    continue
            return True
        return False

    def _on_baslat(self, g: int, *ifadeler) -> None:
        """Bu deyimde kesin hatasız değerler deyimden önce bir kez hesaplanabilir."""
        uygun = self.tr is not None and not any(self._yan_etkili(x) for x in ifadeler if x is not None)
        self.on, self.on_adlar, self.on_g, self.bellek = ([] if uygun else None), {}, g, {}

    def _on_bitir(self) -> List[str]:
        satirlar, self.on, self.on_adlar = self.on or [], None, {}
        return satirlar

    def tekle(self, k: K) -> Optional[str]:
        """Birden çok kez yazılacak değerin kodu; yazılamıyorsa None."""
        if k.ucuz:
            return k.kod
        if self.on is not None and k.hatasiz and k.saf:
            if k.kod not in self.on_adlar:
                self.on_adlar[k.kod] = ad = self._yeni("_o")
                self.on.append("\t" * self.on_g + f"var {ad} = {k.kod}")
            return self.on_adlar[k.kod]
        return k.kod if k.saf else None

    # ------------------------------------------------------------- ifadeler
    def ifade(self, d: Dugum) -> str:
        return self.k(d).kod

    def k(self, d: Dugum, yalin: bool = False) -> K:
        if self.tr is None:
            return K(super().ifade(d), GT.BILINMEZ)
        sonuc = self.bellek.get((id(d), yalin))
        if sonuc is None:
            sonuc = getattr(self, "_k_" + d.tur.lower(), self._k_yavas)(d, yalin)
            if not sonuc.tip.a or "?" in sonuc.tip.a:   # türü bilinmeyen ifade düz işleme giremez
                sonuc = sonuc._replace(saglam=False)
            self.bellek[id(d), yalin] = sonuc
        return sonuc

    def _k_yavas(self, d: Dugum, yalin: bool = False) -> K:
        return K(super().ifade(d), self.tip(d))

    def _k_sozluk(self, d, yalin):
        if d.ciftler:
            return self._k_yavas(d)
        return K("{}", self.tip(d), True, True)

    def _k_paren(self, d, yalin):
        return self.k(d.ic, yalin)

    def _k_sayi(self, d, yalin):
        return K(_sayi(d.deger), self.tip(d), True, True, True, True)

    def _k_yazi(self, d, yalin):
        return K(gd_yazi(d.deger), GT.YAZI, True, True, True, True)

    def _k_sabit(self, d, yalin):
        return K(super().ifade(d), self.tip(d), True, True, True, True)

    def _k_bicimli(self, d, yalin):
        parcalar = [K(gd_yazi(x), GT.YAZI, True, True) if isinstance(x, str) else self.k(x) for x in d.parcalar]
        if any(self._yan_etkili(x) for x in d.parcalar if not isinstance(x, str)):
            return K(super().ifade(d), GT.YAZI, True)
        return K("(" + " + ".join(map(self.yaziya, parcalar)) + ")" if parcalar else '""', GT.YAZI, True,
                 all(p.hatasiz for p in parcalar))

    @staticmethod
    def yaziya(k: K) -> str:
        """T.yazi(x); yazıda kendisi, tam sayıda str (sonuç aynı)."""
        if k.saglam and yalniz(k.tip, "s"):
            return k.kod
        return f"str({k.kod})" if k.saglam and yalniz(k.tip, "i") else f"T.yazi({k.kod})"

    def _k_ad(self, d, yalin):
        ad = d.ad
        if ad == "hata" and self.hata_yigini:
            return K(self.ad(ad), GT.YAZI, True, True, True, True)
        if not self.yerel_mi(ad) and ad in self.b.hesaplananlar:
            ic = self._disarida(lambda: self.k(self.b.hesaplananlar[ad]))
            return K(self.ad(ad), self.tip(d), ic.saglam, ic.hatasiz)
        degisken = self.yerel_mi(ad) or ad in self.b.program_degerleri or ad in self.tr.alan_adlari
        return K(self.ad(ad), self.tip(d), degisken, degisken, degisken, degisken)

    def _disarida(self, islev):
        """Programın en dış kodundaymış gibi (hesapla değerleri, varsayılanlar)."""
        eski = self.yer, self.yereller, self.on, self.on_adlar, self.hata_yigini, self.bellek
        self.yer, self.yereller, self.on, self.on_adlar, self.hata_yigini, self.bellek = None, [], None, {}, [], {}
        try:
            return islev()
        finally:
            self.yer, self.yereller, self.on, self.on_adlar, self.hata_yigini, self.bellek = eski

    def _k_tekli(self, d, yalin):
        ic = self.k(d.ic, yalin)
        if d.op == "-":
            if ic.parca is not None:
                p = ic.parca
                return self._parcali(ic.tip, p._replace(ham=f"(-{p.ham})", yavas=f"T.eksi({p.yavas})"), yalin)
            if ic.saglam and sayi_mi(ic.tip) and ic.tip.s < GT.SONSUZ:
                return ic._replace(kod=f"(-{ic.kod})")
            return K(f"T.eksi({self.k(d.ic).kod})", self.tip(d), True)
        if ic.saglam and yalniz(ic.tip, "b"):
            return ic._replace(kod=f"(not {ic.kod})", ucuz=False)
        return K(f"T.degil({ic.kod})", GT.MANTIK, True)

    def _k_ikili(self, d, yalin):
        if d.op in ("ve", "veya"):
            a, b = self.kosul_k(d.sol), self.kosul_k(d.sag)
            return K(f"({a.kod} {'and' if d.op == 've' else 'or'} {b.kod})", GT.MANTIK, True,
                     a.hatasiz and b.hatasiz, a.saf and b.saf)
        if d.op in _KARSILASTIRMALAR:
            return self._karsilastir(d)
        return self._hesap(d, yalin)

    def _yanyana(self, d, a: K) -> K:
        """a, sağındaki çağrı onu değiştirmeden önce okunmalı (gdscript_uretici.degerler ile aynı)."""
        ic = d.sol
        while ic.tur == "Paren":
            ic = ic.ic
        if ic.tur == "Ad" and not self.yerel_mi(ic.ad) and ic.ad in self.b.program_degerleri \
                and self._yan_etkili(d.sag):
            return a._replace(kod=f"T.deger({a.kod})", saf=False, ucuz=False)
        return a

    # ------------------------------------------------------------- sayı işlemleri (tek yer)
    def _hesap(self, d, yalin) -> K:
        """+ - * / %: iki sayı kesinse ve sonuç 64 bite sığıyorsa düz işlem, değilse T.topla ..."""
        op, t = d.op, self.tip(d)
        a, b = self.k(d.sol), self.k(d.sag)
        if op == "+" and any(x.saglam and yalniz(x.tip, "s") for x in (a, b)):
            a = self._yanyana(d, a)
            return K(f"({self.yaziya(a)} + {self.yaziya(b)})", GT.YAZI, True, a.hatasiz and b.hatasiz)
        yavas = K(f"T.{_ISLEMLER[op]}({', '.join(self.degerler([d.sol, d.sag]))})", t, sayi_mi(t))
        if not (a.saglam and b.saglam and sayi_mi(a.tip) and sayi_mi(b.tip)):
            return yavas
        tamlar = yalniz(a.tip, "i") and yalniz(b.tip, "i")
        sabit = GT.sabit_sayi(d.sag)
        if sabit == 0 and op in ("/", "%"):
            return yavas                    # yazılı 0'a bölme: Godot sabiti derlerken kendi hatasını yazar
        if op == "/" or not tamlar and op != "%":
            if op != "/" and GT.toplam_siniri(op, a.tip, b.tip) >= GT.SONSUZ:
                return yavas                # iki yan da çok büyük tam sayı olabilir: ondalıkla hesaplanamaz
            return self._ondalik(d, yalin, yavas)
        a = self._yanyana(d, a)
        hatasiz, saf = a.hatasiz and b.hatasiz, a.saf and b.saf
        if op == "%":
            if not tamlar:                  # 0.3 % 0.1: artığa T.kalan bakar
                return yavas._replace(hatasiz=hatasiz and bool(sabit))
            if sabit:
                return K(f"posmod({a.kod}, {b.kod})", t, True, hatasiz, saf)
            bolen = self.tekle(b)
            if bolen is None or self._yan_etkili(d.sol):
                return yavas
            return K(f"(posmod({a.kod}, {bolen}) if {bolen} != 0 else T.kalan({a.kod}, {bolen}))", t, True, False, saf)
        if GT.toplam_siniri(op, a.tip, b.tip) >= GT.SONSUZ:
            return self._tasabilir(d, op, a, b, yavas)
        return K(f"({a.kod} {op} {b.kod})", t, True, hatasiz, saf)

    def _parcala(self, d) -> Optional[Parca]:
        """Ondalıklı işleme girecek sayı; deyimden önce hesaplanamıyorsa None."""
        k = self.k(d, True)
        if k.parca is not None:
            return k.parca
        if self.on is None or not (k.hatasiz and k.saf):
            return None
        sabit = GT.sabit_sayi(d)
        if sabit is not None:
            # Daha uzun sayı ondalık olarak yazılmaz: Godot okurken yuvarlayabilir.
            return Parca(_sayi(float(sabit)), (), (), _sayi(sabit)) if abs(sabit) < 10 ** 15 else None
        return Parca(self._ham(k.kod, True), (), (), k.kod)

    def _ham(self, kod: str, hep: bool = False) -> str:
        """Hatasız sayı deyimden önce bir kez, türü float olan bir değişkende hesaplanır (hep: tek adsa da)."""
        if not hep and re.fullmatch(r"-?[\w.]+", kod):
            return kod
        if kod not in self.on_adlar:
            self.on_adlar[kod] = ad = self._yeni("_o")
            self.on.append("\t" * self.on_g + f"var {ad}: float = {kod}")
        return self.on_adlar[kod]

    def _parcali(self, t: Tip, p: Parca, yalin, sade: bool = False) -> K:
        """Parçalardan ifade: koşullar tutuyorsa ham (sade: tam değerliyse tam sayı), değilse yavaş kod."""
        p = p._replace(ham=self._ham(p.ham), yumusak=() if yalin == KONUM else p.yumusak)
        kosullar = list(dict.fromkeys(p.sert + p.yumusak))
        duz = p.ham if yalin or not sade else \
            f"(int({p.ham}) if {p.ham} == floorf({p.ham}) and absf({p.ham}) < {GT.TAM}.0 else {p.ham})"
        kod = f"({duz} if {' and '.join(kosullar)} else {p.yavas})" if kosullar else duz
        return K(kod, t, True, not kosullar, True, False, p._replace(duz=duz))

    def _ondalik(self, d, yalin, yavas: K) -> K:
        """Ondalıklı + - * ve bütün bölmeler. Düz sonuç koşullar tutarsa kullanılır (Parca)."""
        op, sabit = d.op, GT.sabit_sayi(d.sag)
        x, y = self._parcala(d.sol), self._parcala(d.sag)
        if x is None or y is None or len(x.yavas) + len(y.yavas) > 1500:
            return yavas
        islev = f"T.{_ISLEMLER[op]}({x.yavas}, {y.yavas})"
        sert, yumusak = x.sert + y.sert, x.yumusak + y.yumusak
        if op in ("+", "-"):
            ham = self._ham(f"({x.ham} {op} {y.ham})")
            return self._parcali(yavas.tip, Parca(ham, yumusak + (ARADA.format(ham),), sert, islev), yalin)
        # Çarpma ve bölmede içerideki artık büyüyebilir (ya da 0'a bölmeyi gizler): koşulları hep aranır.
        sert, sabitler = sert + yumusak, [GT.sabit_sayi(d.sol), sabit]
        if op == "*":
            ham = self._ham(f"({x.ham} * {y.ham})")
            if any(s is not None and s != int(s) for s in sabitler):
                return self._parcali(yavas.tip, Parca(ham, (), sert, islev), yalin)    # 0.5 ile çarpım: hep ondalık
            buyuk = (f"absf({ham}) < {BUYUK}",)
            if any(s is not None and abs(s) <= 512 for s in sabitler):                 # taşma hatası veremez
                return self._parcali(yavas.tip, Parca(ham, buyuk, sert, islev), yalin)
            return self._parcali(yavas.tip, Parca(ham, (), sert + buyuk, islev), yalin)
        for ic, p in ((d.sol, x), (d.sag, y)):
            if GT.sabit_sayi(ic) is None and not self._kucuk_mu(ic):
                sert += (f"absf({p.ham}) < {BUYUK}",)
        if not sabit:
            sert += (f"{y.ham} != 0.0",)
        return self._parcali(yavas.tip, Parca(self._ham(f"({x.ham} / {y.ham})"), (), sert, islev), yalin, sade=True)

    def _kucuk_mu(self, d) -> bool:
        """Sayı 2 üzeri 53'ten kesin küçük mü (tam sayı olarak bölünmesi gerekmez)?"""
        t = self.tip(d)
        while d.tur == "Paren":
            d = d.ic
        return yalniz(t, "i") and t.s <= GT.TAM or d.tur == "Uye" and "n" in self.tip(d.nesne).a

    def _tasabilir(self, d, op, a: K, b: K, yavas: K) -> K:
        """64 bite sığmayabilen işlem: iki sayı da küçükse düz, değilse T.topla / T.cikar / T.carp."""
        if self._yan_etkili(d.sol) or self._yan_etkili(d.sag) or not (yalniz(a.tip, "i") and yalniz(b.tip, "i")):
            return yavas
        sinir = 1 << (30 if op == "*" else 61)            # tyd.gd: _KISA_CARPIM, _KISA_TOPLAM
        x, y = self.tekle(a), self.tekle(b)
        if x is None or y is None:
            return yavas
        kosullar = [f"{kod} < {sinir} and {kod} > {-sinir}" for kod, k in ((x, a), (y, b)) if k.tip.s >= sinir]
        if not kosullar:
            return yavas
        return yavas._replace(kod=f"({x} {op} {y} if {' and '.join(dict.fromkeys(kosullar))} "
                                  f"else T.{_ISLEMLER[op]}({x}, {y}))", saf=a.saf and b.saf)

    def sadele(self, k: K) -> K:
        """Tam değerli ondalık sonuç (3.0) tam sayı olur: T.sade ile aynı."""
        if self.on is not None and k.hatasiz and k.saf:
            ad = self.tekle(k)
            return k._replace(kod=f"(int({ad}) if {ad} == floorf({ad}) and absf({ad}) < {GT.TAM}.0 else {ad})")
        return k._replace(kod=f"T.sade({k.kod})")

    def _karsilastir(self, d) -> K:
        """< > <= >= = <>: tam sayılar, yazılar ve birbirinden uzak ondalıklar doğrudan."""
        op = d.op
        gd = {"=": "==", "<>": "!="}.get(op, op)
        if op in ("=", "<>"):
            for x, y in ((d.sol, d.sag), (d.sag, d.sol)):
                if y.tur == "Sabit" and y.deger is None:              # oyuncu = yok
                    a = self.k(x)
                    return K(f"(typeof({a.kod}) {gd} TYPE_NIL)", GT.MANTIK, True, a.hatasiz, a.saf)
        ta, tb = self.tip(d.sol), self.tip(d.sag)
        sayilar = sayi_mi(ta) and sayi_mi(tb)
        a, b = self.k(d.sol, sayilar and ta.s <= GT.TAM), self.k(d.sag, sayilar and tb.s <= GT.TAM)
        if not (a.saglam and b.saglam):
            sayilar = False
            a, b = self.k(d.sol), self.k(d.sag)
        hatasiz, saf = a.hatasiz and b.hatasiz, a.saf and b.saf
        islev = _KARSILASTIRMALAR[op]
        if a.saglam and b.saglam and (
                (yalniz(ta, "i") and yalniz(tb, "i"))
                or (gd in ("==", "!=") and ta.a == tb.a and (yalniz(ta, "s") or yalniz(ta, "b")))):
            a = self._yanyana(d, a)
            return K(f"({a.kod} {gd} {b.kod})", GT.MANTIK, True, hatasiz, saf)
        yavas = K(f"T.{islev}({', '.join(self.degerler([d.sol, d.sag]))})", GT.MANTIK, True,
                  hatasiz and (sayilar or op in ("=", "<>")))
        if not sayilar:
            return yavas
        sabit = [s for s in (GT.sabit_sayi(d.sol), GT.sabit_sayi(d.sag)) if s is not None]
        parcali = a.parca is not None or b.parca is not None
        x, y = (self._parcala(d.sol), self._parcala(d.sag)) if parcali or not sabit and max(ta.s, tb.s) <= GT.TAM \
            else (None, None)
        if x is not None and y is not None and len(x.yavas) + len(y.yavas) <= 1500:
            pay = repr(max(abs(float(sabit[0])), 1.0) * YAKIN) if sabit else UZAK
            kosullar = dict.fromkeys(x.sert + y.sert + x.yumusak + y.yumusak + (f"absf({x.ham} - {y.ham}) > {pay}",))
            duz = {"=": "false", "<>": "true"}.get(op, f"{x.ham} {gd} {y.ham}")
            return K(f"({duz} if {' and '.join(kosullar)} else T.{islev}({x.yavas}, {y.yavas}))",
                     GT.MANTIK, True, not (x.sert or y.sert or x.yumusak or y.yumusak), True)
        if parcali:
            return yavas
        for x, y, yon in ((a, GT.sabit_sayi(d.sag), op), (b, GT.sabit_sayi(d.sol), _TERS[op])):
            if y is None:
                continue
            kod = self.tekle(x)
            if kod is None:
                return yavas
            pay = max(abs(float(y)), 1.0) * YAKIN
            alt, ust = _sayi(float(y) - pay), _sayi(float(y) + pay)
            tam = f"T.{_KARSILASTIRMALAR[yon]}({kod}, {_sayi(y)})"
            if yon in (">", ">="):
                kod = f"({kod} > {ust} or ({kod} > {alt} and {tam}))"
            elif yon in ("<", "<="):
                kod = f"({kod} < {alt} or ({kod} < {ust} and {tam}))"
            elif yon == "=":
                kod = f"({kod} > {alt} and {kod} < {ust} and {tam})"
            else:
                kod = f"({kod} < {alt} or {kod} > {ust} or {tam})"
            return K(kod, GT.MANTIK, True, hatasiz, saf)
        if self._yan_etkili(d.sol) or self._yan_etkili(d.sag):
            return yavas
        x, y = self.tekle(a), self.tekle(b)
        if x is None or y is None:
            return yavas
        uzak = {"=": "false", "<>": "true"}.get(op, f"{x} {gd} {y}")
        kod = f"{uzak} if absf({x} - {y}) > {UZAK} else T.{islev}({x}, {y})"
        if max(a.tip.s, b.tip.s) >= GT.SONSUZ:        # yalnızca taşınca ondalık olabilen tam sayılar
            tamlar = " and ".join(f"typeof({z}) == TYPE_INT" for z, k in ((x, a), (y, b)) if "f" in k.tip.a)
            kod = f"{x} {gd} {y} if {tamlar} else {kod}"
        return K(f"({kod})", GT.MANTIK, True, hatasiz, saf)

    def kosul_k(self, d: Dugum) -> K:
        k = self.k(d)
        if k.saglam and yalniz(k.tip, "b"):
            return k
        return K(f"T.kosul({k.kod})", GT.MANTIK, True)

    def kosul(self, d: Dugum) -> str:
        return self._denetli(self.kosul_k(d))

    @staticmethod
    def _denetli(k: K) -> str:
        """eğer / iken koşulu: hesaplanırken hata çıktıysa yanlış sayılır."""
        return k.kod if k.hatasiz else f"{k.kod} and not _dur"

    # ------------------------------------------------------------- üyeler
    def _alan_mi(self, t: Tip, ad: str) -> bool:
        """t kesin kendi türlerimizden biri ve ad hepsinde alan mı?"""
        return tek_cesit(t, "R") and all(any(a.ad == ad for a in self.tr.turler[x[1]].alanlar)
                                         and ad not in self.tr.tur_komutlari[x[1]] for x in t.a)

    def _nesne_kod(self, k: K):
        """k kesin oyun nesnesi (ya da yok) ise (kodu, her zaman var mı); değilse None."""
        if not (k.saglam and k.tip.a <= frozenset("n0") and "n" in k.tip.a):
            return None
        kod = self.tekle(k)
        return None if kod is None else (kod, self.silinmez and yalniz(k.tip, "n") and k.hatasiz)

    def _k_uye(self, d, yalin):
        t = self.tip(d)
        nesne = self.k(d.nesne)
        if nesne.saglam and self._alan_mi(nesne.tip, d.ad):
            return K(f"{nesne.kod}.d[{gd_yazi(d.ad)}]", t, True, nesne.hatasiz, nesne.saf)
        olabilir = Tip(nesne.tip.a - {"0"})
        if nesne.saglam and "0" in nesne.tip.a and self._alan_mi(olabilir, d.ad):
            kod = self.tekle(nesne)
            yedek = _yedekli(f"T.uye({kod}, {gd_yazi(d.ad)})", t)
            if kod is not None:
                return K(f"({kod}.d[{gd_yazi(d.ad)}] if {kod} != null else {yedek or f'T.uye({kod}, {gd_yazi(d.ad)})'})",
                         t, yedek is not None, False, nesne.saf)
        if nesne.tip.a == {("A", "matematik")} and d.ad == "pi":
            return K("PI", GT.ONDALIK, True, True, True, True)
        n = self._nesne_kod(nesne) if d.ad in ("x", "y", "açı", "görünür") else None
        if n is not None:
            kod, var = n
            oku = {"görünür": f"{kod}.visible"}.get(d.ad) or "snappedf(%s, 0.01)" % self._konum(kod, d.ad)
            duz = oku
            if not var:
                yedek, gecerli = _yedekli(f"T.uye({kod}, {gd_yazi(d.ad)})", t), f"is_instance_valid({kod})"
                if self.on is not None and nesne.hatasiz:       # denetim ve okuma deyimde bir kez
                    bos = "false" if d.ad == "görünür" else "0.0"
                    gecerli = self.tekle(K(gecerli, GT.MANTIK, True, True, True))
                    oku = f"({oku} if {gecerli} else {bos})"
                    oku = duz = self.tekle(K(oku, t, True, True, True)) if d.ad == "görünür" else self._ham(oku)
                oku = f"({oku} if {gecerli} else {yedek})"
            ham = K(oku, t, True, var, True)
            if d.ad == "görünür":
                return ham
            if self.on is not None and nesne.hatasiz:
                p = Parca(duz, (), (), f"T.sade({duz})") if var else Parca(duz, (), (gecerli,), yedek)
                return self._parcali(t, p, yalin, sade=True)
            return ham if yalin else self.sadele(ham)
        return K(super().ifade(d), t)

    def _konum(self, kod: str, ad: str) -> str:
        tasiyan = kod if self.fiziksiz else f"{kod}.tasiyan"
        return f"{tasiyan}.rotation_degrees" if ad == "açı" else f"{tasiyan}.position.{ad}"

    # ------------------------------------------------------------- çağrılar
    def _k_cagri(self, d, yalin):
        t, h = self.tip(d), d.hedef
        genel = h.tur == "Ad" and not self.yerel_mi(h.ad) and h.ad not in self.b.program_degerleri
        sonuc = None
        if genel and h.ad in self.b.islevler and not self.tur_mu(h.ad):
            return K(super().cagri(d), t, _bos_deger(t) != "null")
        if genel and self.tur_mu(h.ad):
            verilen = d.argumanlar + [a for _ab, a in (d.adli or [])]
            alanlar = {a.ad for a in self.tr.turler[h.ad].alanlar} if h.ad in self.tr.turler else None
            tam = alanlar is not None and len(verilen) == len(alanlar) \
                and {ab.metin for ab, _a in (d.adli or [])} <= alanlar and all(self.k(x).hatasiz for x in verilen)
            return K(super().cagri(d), t, tam, tam)
        if genel and h.ad in YERLESIKLER and not d.adli:
            sonuc = self._yerlesik(d, h.ad, t)
        elif h.tur == "Uye":
            sonuc = self._yontem(d, t, yalin)
        return sonuc if sonuc is not None else K(super().cagri(d), t)

    def _yerlesik(self, d, ad, t) -> Optional[K]:
        g = [self.k(x) for x in d.argumanlar]
        if ad == "liste":
            hatasiz = all(x.hatasiz for x in g)
            return K(f"[{', '.join(self.degerler(d.argumanlar))}]", t, hatasiz, hatasiz)
        if ad == "uzunluk" and g[0].saglam:
            for cesit, kod in (("L", "size"), ("D", "size"), ("s", "length")):
                if yalniz(g[0].tip, "s") if cesit == "s" else tek_cesit(g[0].tip, cesit):
                    return K(f"{g[0].kod}.{kod}()", t, True, g[0].hatasiz, g[0].saf)
        if ad == "yazıya":
            return K(self.yaziya(g[0]), GT.YAZI, True, g[0].hatasiz)
        sayilar = all(x.saglam and sayi_mi(x.tip) for x in g)
        if ad == "rastgele" and sayilar and all(yalniz(x.tip, "i") and x.tip.s <= GT.KUCUK for x in g):
            return K(super().cagri(d), t, True, all(x.hatasiz for x in g))
        if ad == "yuvarla" and sayilar and (len(g) == 1 or yalniz(g[1].tip, "i")):
            return K(f"T._yuvarla({g[0].kod}, {g[1].kod if len(g) > 1 else 0})", t, True, all(x.hatasiz for x in g))
        if ad == "mutlak" and sayilar and g[0].tip.s <= GT.TAM and len(g[0].tip.a) == 1:
            return K(f"{'absi' if yalniz(g[0].tip, 'i') else 'abs'}({g[0].kod})", t, True, g[0].hatasiz, g[0].saf)
        return None

    def degerler(self, dugumler_) -> List[str]:
        """gdscript_uretici.degerler gibi; T.deger yalnızca sağdaki ifade değeri değiştirebiliyorsa."""
        if self.tr is None:
            return super().degerler(dugumler_)
        sonuc, etkili = [], False
        for x in reversed(dugumler_):
            if isinstance(x, str):
                sonuc.append(gd_yazi(x))
                continue
            k = self.k(x)
            ic = x
            while ic.tur == "Paren":
                ic = ic.ic
            genel = ic.tur == "Ad" and not self.yerel_mi(ic.ad) and ic.ad in self.b.program_degerleri
            sonuc.append(f"T.deger({k.kod})" if etkili and genel else k.kod)
            etkili = etkili or self._yan_etkili(x)
        return sonuc[::-1]

    def _verilenler(self, k: Dugum, d: Dugum) -> str:
        """k komutunun girdileri (gdscript_uretici.cagri ile aynı sıra: konumlu, adlı, verilmeyen)."""
        adli = {ab.metin: a for ab, a in (d.adli or [])}
        parcalar = self.degerler(d.argumanlar)
        for g in k.girdiler[len(parcalar):]:
            parcalar.append(self.ifade(adli[g.ad]) if g.ad in adli else YOK)
        while parcalar and parcalar[-1] == YOK:
            parcalar.pop()
        return ", ".join(parcalar)

    def _yontem(self, d, t, yalin) -> Optional[K]:
        h = d.hedef
        nesne = self.k(h.nesne)
        if not nesne.saglam:
            return None
        tn = nesne.tip
        if tek_cesit(tn, "R") and len(tn.a) == 1 and nesne.ucuz:
            tur = next(iter(tn.a))[1]
            k = self.tr.tur_komutlari[tur].get(h.ad)
            if k is None:
                return None
            girdiler = self._verilenler(k, d)
            return K(f"m_{gd_kodla(tur)}_{gd_kodla(k.ad)}({nesne.kod}{', ' + girdiler if girdiler else ''})", t,
                     _bos_deger(t) != "null")
        if d.adli:
            return None
        if tek_cesit(tn, "L"):
            return self._liste(d, h.ad, nesne, t)
        if tek_cesit(tn, "D"):
            return self._sozluk(d, h.ad, nesne, t)
        if h.ad == "çarpıştı_mı" and self._nesne_kod(nesne) is not None:
            return K(f"O.carpisti({nesne.kod}, {self.degerler([h.nesne, d.argumanlar[0]])[1]})", t, True)
        if tn.a == {("A", "matematik")} and h.ad in ("karekök", "sin", "cos", "uzaklık"):
            g = [self.k(x, self.tip(x).s <= GT.TAM) for x in d.argumanlar]
            if all(x.saglam and sayi_mi(x.tip) for x in g) and not any(self._yan_etkili(x) for x in d.argumanlar):
                ham = K(f"O.m_{gd_kodla(h.ad)}({', '.join(x.kod for x in g)})", t, True)
                return ham if yalin else self.sadele(ham)
        return None

    def _liste(self, d, ad, nesne: K, t) -> Optional[K]:
        g = [self.k(x) for x in d.argumanlar]
        if ad == "boş_mu":
            return K(f"{nesne.kod}.is_empty()", t, True, nesne.hatasiz, nesne.saf)
        if ad == "öğe":
            sira = self._sira(nesne, g[0])
            if sira is None or self._yan_etkili(d.argumanlar[0]):
                return None
            l, i, var, yer = sira
            yavas = f'T.uye_cagir({l}, "öğe", [{i}], {{}})'
            yedek = _yedekli(yavas, t)
            return K(f"({l}[{yer}] if {var} else {yedek or yavas})", t, yedek is not None, False, nesne.saf and g[0].saf)
        return None

    def _sira(self, nesne: K, i: K):
        """l.öğe(i) / l.koy(i, x): (liste, sıra, "sıra listede var mı" koşulu, dizideki yeri) ya da None."""
        if not (i.saglam and sayi_mi(i.tip) and "i" in i.tip.a and i.tip.s <= GT.TAM):
            return None
        l, s = self.tekle(nesne), self.tekle(i)
        if l is None or s is None:
            return None
        if re.fullmatch(r"\d+", s):
            return (l, s, f"{l}.size() >= {s}", str(int(s) - 1)) if int(s) >= 1 else None
        tam = "" if yalniz(i.tip, "i") else f"typeof({s}) == TYPE_INT and "
        return l, s, f"{tam}{s} >= 1 and {s} <= {l}.size()", f"{s} - 1"

    @staticmethod
    def _anahtar_mi(k: K) -> bool:
        """Sözlükte olduğu gibi kullanılabilen anahtar: yazı ya da tam sayı (2.0 → 2 çevirisi gerekmez)."""
        return k.saglam and bool(k.tip.a) and k.tip.a <= frozenset("is")

    def _sozluk(self, d, ad, nesne: K, t) -> Optional[K]:
        g = [self.k(x) for x in d.argumanlar]
        if ad not in ("al", "içerir") or not self._anahtar_mi(g[0]) \
                or any(self._yan_etkili(x) for x in d.argumanlar):
            return None
        hatasiz = nesne.hatasiz and all(x.hatasiz for x in g)
        if ad == "içerir":
            return K(f"{nesne.kod}.has({g[0].kod})", t, True, hatasiz)
        if len(g) == 2:
            return K(f"{nesne.kod}.get({g[0].kod}, {g[1].kod})", t, g[1].saglam, hatasiz)
        s, a = self.tekle(nesne), self.tekle(g[0])
        if s is None or a is None:
            return None
        yavas = f'T.uye_cagir({s}, "al", [{a}], {{}})'
        yedek = _yedekli(yavas, t)
        return K(f"({s}[{a}] if {s}.has({a}) else {yedek or yavas})", t, yedek is not None)

    # ------------------------------------------------------------- deyimler
    def _cikis(self):
        """Hata varsa yapılacak şey: "return ...", "break" ya da "ic" (kalan deyimler if'in içinde)."""
        dongude = False
        for tur, _ad in reversed(self.baglam):
            if tur == "dongu":
                dongude = True
            elif tur == "dene":
                return "break" if dongude else "ic"
            else:
                break
        return f"return {self.hata_degeri}".rstrip()

    def govde(self, deyimler, g: int) -> List[str]:
        cikis = self._cikis()
        dongu_sonu = bool(self.baglam) and self.baglam[-1][0] == "dongu" and self._dongu_govdesi is deyimler
        satirlar, g0, acik = [], g, False
        parcalar = [d for d in deyimler if d.tur not in _KODSUZ]
        for n, d in enumerate(parcalar):
            self.acik = True
            parca = self.deyim(d, g)
            satirlar += parca
            acik = self.acik
            son = parca[-1].strip()
            if son.startswith(("return", "break", "continue")) and \
                    len(parca[-1]) - len(parca[-1].lstrip("\t")) == g:
                acik = False
                break                       # sonrası zaten çalışmaz
            if not acik or (n == len(parcalar) - 1 and not dongu_sonu):
                continue
            if cikis == "ic":
                satirlar.append("\t" * g + "if not _dur:")
                g += 1
            else:
                satirlar.append("\t" * g + f"if _dur: {cikis}")
                self.kirildi = self.kirildi or cikis == "break"
        # "ic": önceki deyimlerden biri hata verdiyse de dışarıda bakılmalı
        self.acik = acik or g > g0
        return satirlar or ["\t" * g0 + "pass"]

    _dongu_govdesi = None

    def dongu_govdesi(self, d: Dugum, g: int) -> List[str]:
        eski, eski_kirildi, on = self._dongu_govdesi, self.kirildi, self.on
        self._dongu_govdesi, self.kirildi, self.on = d.govde.deyimler, False, None
        try:
            return super().dongu_govdesi(d, g)
        finally:
            self._dongu_govdesi, self.on = eski, on
            self.acik = self.kirildi        # hata: return ile çoktan dönüldü ya da break ile çıkıldı
            self.kirildi = eski_kirildi

    @dosyada
    def deyim(self, d: Dugum, g: int) -> List[str]:
        self.bellek = {}
        islev = getattr(self, "_d_" + d.tur.lower(), None) if self.tr is not None else None
        if islev is None:
            if d.tur in ("Tekrar", "Her", "Iken"):
                sonuc = super().deyim(d, g)
                self.acik = True
                return sonuc
            if d.tur == "Dondur":
                return self._d_dondur(d, g)
            sonuc = super().deyim(d, g)
            self.acik = d.tur not in ("Dur", "Sonraki")
            return sonuc
        self.on = None
        i = "\t" * g
        try:
            return [f"{i}{self.SATIR} = {self.sat(d.ilk().satir) if d.ilk() else 0}"] + islev(d, g, i)
        finally:
            self.on = None

    def _d_atama(self, d, g, i):
        h = d.hedef
        self._on_baslat(g, d.deger, h.nesne if h.tur == "Uye" else None)
        t = self.tip(d.deger)
        nesne = self.k(h.nesne) if h.tur == "Uye" else None
        ozellik = nesne is not None and h.ad in ("x", "y", "açı", "görünür", "metin")
        n = self._nesne_kod(nesne) if ozellik else None
        deger = self.k(d.deger, KONUM if n is not None and sayi_mi(t) and h.ad in ("x", "y", "açı") else False)
        if n is not None:
            yaz = self._nesne_yaz(n, h.ad, deger)
            if yaz is None:
                n, deger = None, self.k(d.deger)
        if n is None:
            hatasiz = True
            if h.tur == "Ad":
                def yaz(v):
                    return [f"{self.ad(h.ad)} = {v}"]
            elif nesne.saglam and self._alan_mi(nesne.tip, h.ad):
                hatasiz = nesne.hatasiz

                def yaz(v):
                    return [f"{nesne.kod}.d[{gd_yazi(h.ad)}] = {v}"]
            else:
                hatasiz = False

                def yaz(v):
                    return [f"T.ata({nesne.kod}, {gd_yazi(h.ad)}, {v})"]
        else:
            hatasiz = n[1] and h.ad != "metin"
        cikis = self._cikis()
        if deger.parca is not None and not deger.hatasiz and cikis.startswith("return"):
            # Koşullar tutuyorsa hata çıkamaz: _dur'a yalnızca öbür kolda bakılır.
            p, a = deger.parca, self._yeni("_a")
            sonuc = self._on_bitir() + [f"{i}if {' and '.join(dict.fromkeys(p.sert + p.yumusak))}:"] \
                + [f"{i}\t{s}" for s in yaz(p.duz)] + [f"{i}else:", f"{i}\tvar {a} = {p.yavas}", f"{i}\tif _dur: {cikis}"] \
                + [f"{i}\t{s}" for s in yaz(a)]
            self.acik = not hatasiz
            return sonuc
        if deger.hatasiz or (h.tur == "Ad" and not self.dene_kipi and (deger.saglam or not self._turlu_mu(h.ad))):
            satirlar = yaz(deger.kod)
            sonuc = self._on_bitir() + [i + s for s in satirlar]
        else:                               # değer hatasızsa verilir (x = 1 / 0 x'i değiştirmez)
            a = self._yeni("_a")
            satirlar = yaz(a)
            sonuc = self._on_bitir() + [f"{i}var {a} = {deger.kod}", f"{i}if not _dur:"] \
                + [f"{i}\t{s}" for s in satirlar]
        self.acik = not (deger.hatasiz and hatasiz)
        return sonuc

    def _nesne_yaz(self, n, ad: str, v: K):
        """nesne.ad = v satırlarını üreten işlev; tür uymuyorsa None (T.ata söyler)."""
        kod, var = n
        fizikli = " and %s.govde == null" % kod
        if ad in ("x", "y", "açı"):
            if not (v.saglam and sayi_mi(v.tip)):
                return None
            hedef = f"{kod}.rotation_degrees" if ad == "açı" else f"{kod}.position.{ad}"
            ek = "" if self.fiziksiz else fizikli
        elif ad == "görünür":
            if not (v.saglam and yalniz(v.tip, "b")):
                return None
            hedef, ek = f"{kod}.visible", ""
        else:
            hedef, ek, var = f"{kod}.label.text", f" and {kod}.label != null", False

        def yaz(kod_v):
            duz = f"{hedef} = {self.yaziya(v._replace(kod=kod_v)) if ad == 'metin' else kod_v}"
            if var and not ek:
                return [duz]
            return [f"if is_instance_valid({kod}){ek}:", f"\t{duz}", "else:",
                    f"\tT.ata({kod}, {gd_yazi(ad)}, {kod_v})"]
        return yaz

    def _d_yazdir(self, d, g, i):
        degerler = [self.k(x) for x in d.degerler]
        self.acik = not all(x.hatasiz for x in degerler)
        return [f"{i}T.yazdir([{', '.join(self.degerler(d.degerler))}])"]

    def _d_dondur(self, d, g, i=None):
        bas = []
        if i is None:
            i = "\t" * g
            bas = [f"{i}{self.SATIR} = {self.sat(d.ilk().satir)}"]
        self._on_baslat(g, d.deger)
        k = self.k(d.deger) if d.deger is not None else K("null", GT.YOK_T, True, True, True, True)
        bas += self._on_bitir()
        dd = self._derinlik_geri("komut")
        self.acik = False
        if k.hatasiz and k.saf:
            geri = [f"{i}T.dene_derinligi = {dd}"] if dd is not None else []
            return bas + geri + [f"{i}_st = _satir", f"{i}return {k.kod}"]
        r = self._yeni("_r")
        bas.append(f"{i}var {r} = {k.kod}")
        if not k.hatasiz and (dd is not None or self.hata_degeri != "null"):
            cikis = self._cikis()
            if dd is None:                  # hatada cevap yine kendi türündendir
                return bas + [f"{i}if _dur: {cikis}", f"{i}_st = _satir", f"{i}return {r}"]
            self.acik = True
            return bas + [f"{i}if not _dur:", f"{i}\tT.dene_derinligi = {dd}", f"{i}\t_st = _satir", f"{i}\treturn {r}"]
        geri = [f"{i}T.dene_derinligi = {dd}"] if dd is not None else []
        return bas + geri + [f"{i}_st = _satir", f"{i}return {r}"]

    def _d_ifadedeyim(self, d, g, i):
        c = d.ifade
        # c'nin kendisi en son çalışır; ama nesnesi (al().ekle(n / 2)) ve girdileri ondan önce hesaplanır.
        self._on_baslat(g, *([c] if c.tur != "Cagri" else c.argumanlar + [a for _ab, a in (c.adli or [])]
                             + ([c.hedef.nesne] if c.hedef.tur == "Uye" else [])))
        if c.tur == "Cagri" and c.hedef.tur == "Uye" and not c.adli:
            satirlar = self._yontem_deyimi(c)
            if satirlar is not None:
                return self._on_bitir() + [i + s for s in satirlar]
        k = self.k(c)
        self.acik = not k.hatasiz
        return self._on_bitir() + [f"{i}{k.kod}"]

    def _yontem_deyimi(self, c) -> Optional[List[str]]:
        """Cevabı kullanılmayan komut: l.ekle(x), l.koy(i, x), s.koy(k, v), nesne.hareket_et(dx, dy)."""
        ad, nesne = c.hedef.ad, self.k(c.hedef.nesne)
        if not (nesne.saglam and nesne.hatasiz) or self._yan_etkili(c.hedef.nesne):
            return None
        g = [self.k(x) for x in c.argumanlar]
        if ad in ("hareket_et", "git") and all(x.saglam and sayi_mi(x.tip) for x in g):
            return self._hareket(ad, nesne, c)
        if not all(x.hatasiz for x in g):   # hatalı değer listeye girmemeli
            if ad not in ("ekle", "koy") or not all(x.hatasiz for x in g[:-1]) \
                    or any(self._yan_etkili(x) for x in c.argumanlar):
                return None
            a = self._yeni("_a")
            ic = self._yontem_yaz(ad, nesne, g[:-1] + [K(a, g[-1].tip, g[-1].saglam, True, True, True)], c)
            if ic is None:
                return None
            self.acik = True
            return [f"var {a} = {g[-1].kod}", "if not _dur:"] + ["\t" + s for s in ic]
        return self._yontem_yaz(ad, nesne, g, c)

    def _yontem_yaz(self, ad, nesne: K, g: List[K], c) -> Optional[List[str]]:
        if tek_cesit(nesne.tip, "L"):
            if ad == "ekle":
                self.acik = False
                return [f"{nesne.kod}.append({g[0].kod})"]
            if ad == "koy":
                sira = self._sira(nesne, g[0])
                if sira is None:
                    return None
                l, s, var, yer = sira
                self.acik = True
                return [f"if {var}:", f"\t{l}[{yer}] = {g[1].kod}", "else:",
                        f'\tT.uye_cagir({l}, "koy", [{s}, {g[1].kod}], {{}})']
        if tek_cesit(nesne.tip, "D") and ad == "koy" and self._anahtar_mi(g[0]):
            self.acik = False
            return [f"{nesne.kod}[{g[0].kod}] = {g[1].kod}"]
        return None

    def _hareket(self, ad, nesne: K, c) -> Optional[List[str]]:
        n = self._nesne_kod(nesne)
        if n is None:
            return None
        kod, var = n
        g = [self.k(x, KONUM) for x in c.argumanlar]
        on, i, x, y = [], "", g[0].kod, g[1].kod
        self.acik = not (var and self.fiziksiz and all(k.hatasiz for k in g))
        if not all(k.hatasiz for k in g):   # girdide hata çıkarsa nesne yerinde kalır
            a, b = [k.kod if k.ucuz else self._yeni("_a") for k in g]
            on = [f"var {v} = {k.kod}" for v, k in ((a, g[0]), (b, g[1])) if not k.ucuz] + ["if not _dur:"]
            i, x, y = "\t", a, b
        duz = f"{kod}.position {'+=' if ad == 'hareket_et' else '='} Vector2({x}, {y})"
        if var and self.fiziksiz:
            return on + [i + duz]
        kosul = f"is_instance_valid({kod})" + ("" if self.fiziksiz else f" and {kod}.govde == null")
        return on + [i + s for s in (f"if {kosul}:", f"\t{duz}", "else:",
                                     f"\tT.uye_cagir({kod}, {gd_yazi(ad)}, [{x}, {y}], {{}})")]

    def _d_eger(self, d, g, i):
        self._on_baslat(g, *[k for k, _g in d.kollar if k is not None])
        kosullar = [None if k is None else self.kosul_k(k) for k, _g in d.kollar]
        satirlar = self._on_bitir()
        degilse = [c.satir for c in d.cocuklar if getattr(c, "tur", None) == "ANAHTAR" and c.deger == "değilse"]
        hatali, bas = False, True           # hatali: bu if zincirinde hata verebilen koşul var
        acik = any(k is not None and not k.hatasiz for k in kosullar)
        for n, (k, (_kosul, govde)) in enumerate(zip(kosullar, d.kollar)):
            degilse_mi = f"{i}elif not _dur:" if hatali else f"{i}else:"
            if k is None:
                satirlar.append(degilse_mi)
            else:
                if n and not k.hatasiz:     # koşul hata verirse iletide kendi satırı yazsın
                    satirlar.append(degilse_mi)
                    i, g, bas, hatali = i + "\t", g + 1, True, False
                    satirlar.append(f"{i}_st = {self.sat(degilse[n - 1])}")
                # Önceki koşul hata verdiyse bu kol da çalışmaz.
                kosul = f"not _dur and {k.kod}" if hatali and k.hatasiz else self._denetli(k)
                satirlar.append(f"{i}{'if' if bas else 'elif'} {kosul}:")
                bas, hatali = False, hatali or not k.hatasiz
            satirlar += self.govde(govde.deyimler, g + 1)
            acik = acik or self.acik
        self.acik = acik
        return satirlar

    def _d_tekrar(self, d, g, i):
        k = self.k(d.sayi)
        duz = k.saglam and k.hatasiz and yalniz(k.tip, "i")
        s = self._yeni("_i")
        satirlar = [f"{i}for {s} in range({k.kod if duz else f'T.kez({k.kod})'}):"] + self.dongu_govdesi(d, g + 1)
        self.acik = self.acik or not duz
        return satirlar

    def _d_her(self, d, g, i):
        e = self._yeni("_e")
        l = d.liste
        while l.tur == "Paren":
            l = l.ic
        duz, kod = True, self._aralik(l)
        if kod is None:
            k = self.k(l)
            duz = k.saglam and k.hatasiz and tek_cesit(k.tip, "L")
            kod = f"{k.kod}.duplicate()" if duz else f"T.gez({k.kod})"
        satirlar = [f"{i}for {e} in {kod}:", f"{i}\t{self.ad(d.degisken)} = {e}"] + self.dongu_govdesi(d, g + 1)
        self.acik = self.acik or not duz
        return satirlar

    def _aralik(self, l) -> Optional[str]:
        """aralık(a, b, adım: s) içindeki her ...: tam sayılarda liste kurmadan sayılır."""
        if not (l.tur == "Cagri" and l.hedef.tur == "Ad" and l.hedef.ad == "aralık" and not self.yerel_mi("aralık")
                and "aralık" not in self.b.program_degerleri and "aralık" not in self.b.islevler
                and not self.tur_mu("aralık")):
            return None
        g = [self.k(x) for x in l.argumanlar]
        adimlar = [a for ab, a in (l.adli or [])]
        adim = GT.sabit_sayi(adimlar[0]) if adimlar else 1
        if not isinstance(adim, int) or adim == 0 or len(adimlar) > 1 or any(self._yan_etkili(x) for x in l.argumanlar) \
                or not all(x.saglam and x.hatasiz and yalniz(x.tip, "i") and x.tip.s <= GT.TAM for x in g):
            return None
        bas = g[0].kod if len(g) == 2 else "1"
        son = f"{g[-1].kod} {'+' if adim > 0 else '-'} 1"
        return f"range({bas}, {son}{f', {adim}' if adim != 1 else ''})"

    def _d_iken(self, d, g, i):
        self._on_baslat(g + 1, d.kosul)
        k = self.kosul_k(d.kosul)
        on = self._on_bitir()
        if k.hatasiz and not on:
            satirlar = [f"{i}while {k.kod}:"]
        else:                               # koşul her turda, kendi satırıyla hesaplanır
            satirlar = [f"{i}while true:", f"{i}\t_st = {self.sat(d.ilk().satir)}"] + on \
                + [f"{i}\tif not ({self._denetli(k)}): break"]
        satirlar += self.dongu_govdesi(d, g + 1)
        self.acik = self.acik or not k.hatasiz
        return satirlar

    # ------------------------------------------------------------- komutlar
    def tur_tanimi(self, d: Dugum):
        eski, self.yer = self.yer, None
        try:
            return super().tur_tanimi(d)
        finally:
            self.yer = eski

    @dosyada
    def komut(self, d: Dugum, ad=None, bu=False) -> List[str]:
        globaller = set(self.b.islev_globalleri.get(id(d), []))
        ad = ad or "k_" + gd_kodla(d.ad)
        donen = self.tr.al(("c", id(d))) if self.tr is not None else GT.BILINMEZ
        hata = _bos_deger(donen)
        parametreler = ["v_bu"] if bu else []
        for g in d.girdiler:
            p = f"v_{gd_kodla(g.ad)}"
            parametreler.append(p if g.varsayilan is None else f"{p} = {YOK}")
        girdi_adlari = {g.ad for g in d.girdiler} | ({"bu"} if bu else set())
        yereller = GT._yerel_atamalar(d.govde, globaller) - girdi_adlari
        satirlar = [f"func {ad}({', '.join(parametreler)}):", f"\tif _dur: return {hata}"]
        self.bellek = {}
        for g in d.girdiler:
            if g.varsayilan is None:
                continue
            p, k = f"v_{gd_kodla(g.ad)}", self._disarida(lambda g=g: self.k(g.varsayilan))
            deger = k.kod
            if girdiye_bakar(d, g.varsayilan):
                islev = f"d_{ad}_{gd_kodla(g.ad)}"
                satirlar[:0] = [f"func {islev}():", f"\treturn {deger}", ""]
                deger = f"{islev}()"
            satirlar.append(f"\tif typeof({p}) == TYPE_STRING and {p} == {YOK}: {p} = {deger}")
            if not k.hatasiz:
                satirlar.append(f"\tif _dur: return {hata}")
        for y in sorted(yereller):
            tur = self._turu(y, d)
            satirlar.append(f"\tvar v_{gd_kodla(y)}" + (" = null" if tur is None else f": {tur}"))
        eski = self.baglam, self.yer, self.hata_degeri
        self.baglam, self.yer, self.hata_degeri = [("komut", None)], d, hata
        self.yereller.append(girdi_adlari | yereller)
        satirlar.append("\tvar _satir = _st")
        govde = self.govde(d.govde.deyimler, 1)
        if not GT._hep_cikar(d.govde.deyimler):
            govde += ["\t_st = _satir", "\treturn null"]
        satirlar += self.derinlik_say(govde, hata) if self.ozyineli(d) else govde
        self.yereller.pop()
        self.baglam, self.yer, self.hata_degeri = eski
        return satirlar + [""]

    @staticmethod
    def derinlik_say(satirlar: List[str], hata: str = "null") -> List[str]:
        """Kendini çağıran komut: derinlik main.gd'nin _der değişkeninde sayılır."""
        sonuc = ["\tif _der >= 1900:", "\t\tT.derin_hata()", f"\t\treturn {hata}", "\t_der += 1"]
        for n, s in enumerate(satirlar):
            i, govde = s[:len(s) - len(s.lstrip("\t"))], s.strip()
            if govde.startswith("if _dur: return"):
                sonuc += [f"{i}if _dur:", f"{i}\t_der -= 1", f"{i}\t{govde[9:]}"]
            elif re.fullmatch(r"return( null| \w+)?", govde):
                sonuc += [f"{i}_der -= 1", s]
            elif govde.startswith("return "):
                sonuc += [f"{i}var _rd{n} = {govde[7:]}", f"{i}_der -= 1", f"{i}return _rd{n}"]
            else:
                sonuc.append(s)
        return sonuc

    def uret(self) -> str:
        return _kullanilmayanlari_at(super().uret())


def _kullanilmayanlari_at(kod: str) -> str:
    """Deyimden önce hesaplanan _o değerlerinden kullanılmayanı siler, tek yerde kullanılan işlemi yerine yazar
    (sondan başa bakılır). Hepsi hatasız ve yan etkisizdir; yeri değişince sonuç değişmez."""
    adet, yer = {}, {}
    for ad in re.findall(r"\b_o\d+\b", kod):
        adet[ad] = adet.get(ad, 0) + 1
    satirlar = []
    for s in reversed(kod.split("\n")):
        m = re.match(r"\t+var (_o\d+)(?:: float)? = (.*)", s)
        if m and adet[m[1]] == 1:
            for ad in re.findall(r"\b_o\d+\b", m[2]):
                adet[ad] -= 1
            continue
        if m and adet[m[1]] == 2 and re.fullmatch(r"\([^\"]*\)", m[2]) and " if " not in m[2]:
            n = yer[m[1]]
            satirlar[n] = re.sub(rf"\b{m[1]}\b", lambda _m: m[2], satirlar[n])
            yer.update((ad, n) for ad in re.findall(r"\b_o\d+\b", m[2]))
            continue
        yer.update((ad, len(satirlar)) for ad in re.findall(r"\b_o\d+\b", s))
        satirlar.append(s)
    return "\n".join(reversed(satirlar))
