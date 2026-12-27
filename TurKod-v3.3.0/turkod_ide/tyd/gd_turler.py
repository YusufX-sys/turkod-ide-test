"""Oyunların hızı: hangi değerin türü KESİN? (gdscript_uretici.py bunu kullanır)

GDScript'te en pahalı şey işlev çağrısıdır (bir toplamadan yaklaşık 20 kat). Üretici, türü kesin
olan değerlerde T.topla(a, b) yerine düz a + b yazar. Tür ancak programın BÜTÜN yollarında kesinse
kullanılır; en küçük kuşkuda "?" (bilinmiyor) denir ve eski, her şeyi denetleyen yol yazılır.

Yöntem: bütün program (oyun kapalı bir dünyadır; komutları yalnızca program ve olaylar çağırır)
hiçbir şey değişmeyene kadar yeniden gezilir. Her adın, alanın, listenin ve cevabın tutabileceği
türler yalnızca büyür. Akışa bakılmaz: bir adın bütün atamaları birlikte sayılır. Değeri verilmeden
okunabilen ada "yok" da eklenir (_Eksikler).

Tür: Tip(a, s). a: tutulabilecek türler kümesi
    "i" tam sayı, "f" ondalık, "b" doğru/yanlış, "s" yazı, "0" yok, "n" oyun nesnesi,
    ("L", yer) liste, ("D", yer) sözlük (yer: yaratıldığı ifade), ("R", ad) kendi türün,
    ("A", alan) kitaplık (oyun, matematik), "?" bilinmiyor (öbürlerini yutar).
s: tam sayıların mutlak değerce sınırı. Yalnızca 64 bite kesin sığan işlem düz yazılır; sığmayabilen
T.topla / T.carp ile yapılır, yani taşmanın anlamı tek yerdedir (tyd.gd: islem).
"""
from typing import Dict, List, NamedTuple, Set

from .agac import Dugum
from .alanlar import OYUN_OLAYLARI
from .denetci import YERLESIKLER
from .uretici import _yerel_atamalar, dugumler


class Tip(NamedTuple):
    a: frozenset
    s: int = 0


# Sınır basamakları: değer büyüdükçe basamak atlar, böylece gezinti hep biter.
KUCUK = 1 << 24
TAM = 1 << 53                       # ondalık sayının kesin tuttuğu tam sayılar
# Her adımda en çok KUCUK artan sayaç buraya 2 üzeri 37 adımdan önce varamaz (saatlerce hiç durmayan döngü).
SAYAC = 1 << 61
SONSUZ = 1 << 63
_BASAMAKLAR = (1 << 8, 1 << 12, 1 << 16, 1 << 18, 1 << 20, 1 << 22, KUCUK, 1 << 31, TAM, SAYAC, SONSUZ)

HIC = Tip(frozenset())
BILINMEZ = Tip(frozenset("?"))
YOK_T = Tip(frozenset("0"))
MANTIK = Tip(frozenset("b"))
YAZI = Tip(frozenset("s"))
ONDALIK = Tip(frozenset("f"))
NESNE = Tip(frozenset("n"))
SAYI = Tip(frozenset("if"), TAM)              # sade() edilmiş: tamsa tam sayı, değilse ondalık

_SAYILAR = frozenset("if")


def tam(sinir: int) -> Tip:
    return Tip(frozenset("i"), min(sinir, SONSUZ))


def sayi_mi(t: Tip) -> bool:
    return bool(t.a) and t.a <= _SAYILAR


def yalniz(t: Tip, tur: str) -> bool:
    return t.a == frozenset(tur)


def tek_cesit(t: Tip, cesit: str) -> bool:
    """Bütün türleri ("L", ...) gibi aynı çeşitten mi?"""
    return bool(t.a) and all(isinstance(x, tuple) and x[0] == cesit for x in t.a)


def toplam_siniri(op: str, x: Tip, y: Tip) -> int:
    """İki sayının +, -, * sonucunun tam sayı sınırı (SONSUZ: 64 bite sığmayabilir)."""
    if "i" not in x.a or "i" not in y.a:
        return 0                               # biri hep ondalık: sonuç da ondalık
    if op == "*":
        return min(x.s * y.s, SONSUZ)
    if max(x.s, y.s) == SAYAC and min(x.s, y.s) <= KUCUK:
        return SAYAC
    return min(x.s + y.s, SONSUZ)


def sabit_sayi(d: Dugum):
    """5, -5, (5) → sayının kendisi; değilse None."""
    if d.tur == "Paren":
        return sabit_sayi(d.ic)
    if d.tur == "Sayi":
        return d.deger
    if d.tur == "Tekli" and d.op == "-":
        x = sabit_sayi(d.ic)
        return None if x is None else -x
    return None


# Oyun komutlarının cevabı; burada olmayan ad bilinmez sayılır (yeni eklenen komut güvenle "?").
_OYUN = {"kare": NESNE, "daire": NESNE, "resim": NESNE, "yazı": NESNE, "tuş": MANTIK, "genişlik": ONDALIK,
         "yükseklik": ONDALIK, "sahne_adı": YAZI,
         **{ad: YOK_T for ad in ("ekran", "bitir", "yerçekimi", "duvarlar", "ses", "müzik", "müzik_durdur",
                                 "kamera", "dünya", "sahne", "karo", "harita")}}
_NESNE_OZELLIK = {"x": SAYI, "y": SAYI, "açı": SAYI, "hız_x": SAYI, "hız_y": SAYI, "görünür": MANTIK,
                  "ters": MANTIK, "metin": YAZI}
_NESNE_KOMUT = {"çarpıştı_mı": MANTIK, "yerde_mi": MANTIK, "ekranda_mı": MANTIK,
                **{ad: YOK_T for ad in ("git", "hareket_et", "it", "sil", "animasyon_ekle", "oynat", "durdur")}}
_MATEMATIK = ("karekök", "üs", "sin", "cos", "tan", "aşağı_yuvarla", "yukarı_yuvarla", "uzaklık", "açı")
_YAZI_KOMUT = {**{ad: YAZI for ad in ("büyük", "küçük", "değiştir", "kırp", "parça", "tekrar")},
               **{ad: MANTIK for ad in ("içerir", "başlıyor_mu", "bitiyor_mu", "boş_mu")}}
_LISTE_KOMUT = {"içerir": MANTIK, "boş_mu": MANTIK, "sıra": tam(1 << 31), "birleştir": YAZI, "çıkar": YOK_T,
                "sırala": YOK_T, "ters": YOK_T}
_OLAYLAR = {"her_kare": (ONDALIK,), "tuşa_basılınca": (YAZI,),
            "çarpışınca": (NESNE, Tip(frozenset("n0")))}


class Turler:
    """Programın kesin türleri. tip(d, yer) çözülmüş programda ifadenin türünü verir; yer: içinde
    bulunulan komut (Islev düğümü) ya da None (programın en dış kodu)."""

    def __init__(self, agac: Dugum, bilgi, yereller):
        self.agac, self.b = agac, bilgi
        self.yereller: Dict[int, Set[str]] = yereller       # id(komut) → yerel adlar
        self.d: Dict[tuple, Tip] = {}
        self.degisti = False
        self.turler = {x.ad: x for x in agac.deyimler if x.tur == "TurTanim"}
        self.tur_komutlari = {ad: {k.ad: k for k in t.komutlar} for ad, t in self.turler.items()}
        self.alan_adlari = {ad: ("python" if x.python is not None else x.alan_adi) for ad, x in bilgi.alanlar}
        self.komutlar: List[tuple] = [(x, None) for x in agac.deyimler if x.tur == "Islev"]
        for t in self.turler.values():
            self.komutlar += [(k, t.ad) for k in t.komutlar]
        self.cagrilanlar = {x.hedef.ad for d in agac.deyimler for x in dugumler(d)
                            if x.tur == "Cagri" and x.hedef.tur in ("Ad", "Uye")}
        eksik = _Eksikler(self)
        self.sonu_gorunur = {id(k): not _hep_cikar(k.govde.deyimler) for k, _t in self.komutlar}
        for anahtar in eksik.bul():
            self.ekle(anahtar, YOK_T)
        for _tur in range(400):                 # basamaklar sonlu: gerçekte 5-15 gezinti yeter
            self.degisti = False
            self._gez_program()
            if not self.degisti:
                break
        else:
            self.d = {}                         # olmaz; olursa hiçbir tür bilinmiyor sayılır
            self.tip = lambda _d, _y: BILINMEZ

    # ------------------------------------------------------------- kayıtlar
    def al(self, anahtar) -> Tip:
        return self.d.get(anahtar, HIC)

    def birlestir(self, *tipler) -> Tip:
        a, s = frozenset(), 0
        for t in tipler:
            a, s = a | t.a, max(s, t.s)
        if "?" in a:
            for x in a:
                self.kacti(x)
            return BILINMEZ
        return Tip(a, s)

    def ekle(self, anahtar, t: Tip) -> None:
        if not t.a:
            return
        eski = self.al(anahtar)
        yeni = self.birlestir(eski, t)
        s = next(b for b in _BASAMAKLAR if yeni.s <= b) if yeni.s else 0
        yeni = Tip(yeni.a, max(s, eski.s) if "?" not in yeni.a else 0)
        if yeni != eski:
            self.d[anahtar] = yeni
            self.degisti = True

    def kacti(self, x) -> None:
        """Liste ya da sözlük türü bilinmeyen bir yere verildi: içine her şey konabilir."""
        if isinstance(x, tuple) and x[0] in ("L", "D"):
            for anahtar in ((("e", x[1]),) if x[0] == "L" else (("k", x[1]), ("v", x[1]))):
                eski = self.al(anahtar)
                if eski != BILINMEZ:
                    self.d[anahtar] = BILINMEZ        # önce yazılır: liste kendini içerebilir
                    self.degisti = True
                    self.kacir(eski)

    def kacir(self, t: Tip) -> None:
        for x in t.a:
            self.kacti(x)

    # ------------------------------------------------------------- program
    def _gez_program(self) -> None:
        for d in self.agac.deyimler:
            if d.tur == "Hesapla":
                self.ekle(("h", d.ad), self.tip(d.deger, None))
            elif d.tur == "TurTanim":
                for a in d.alanlar:
                    if a.varsayilan is not None:
                        self.ekle(("a", d.ad, a.ad), self.tip(a.varsayilan, None))
        for k, tur in self.komutlar:
            self._gez_komut(k, tur)
        self._deyimler(self.agac.deyimler, None)

    def _gez_komut(self, k: Dugum, tur) -> None:
        if tur is not None:
            self.ekle(("y", id(k), "bu"), Tip(frozenset([("R", tur)])))
        else:
            olay = _OLAYLAR.get(k.ad)
            if olay is None and (k.ad not in self.cagrilanlar or k.ad in OYUN_OLAYLARI):
                olay = [BILINMEZ] * len(k.girdiler)      # buradan görünmeyen biri (yeni bir olay) çağırıyor
            for g, t in zip(k.girdiler, olay or ()):
                self.ekle(("y", id(k), g.ad), t)
            if all(g.varsayilan is not None for g in k.girdiler):       # oyun.sahne("ad") çağırabilir
                self._girdiler(k, [], {})
        self._deyimler(k.govde.deyimler, k)
        if self.sonu_gorunur[id(k)]:
            self.ekle(("c", id(k)), YOK_T)

    def _girdiler(self, k: Dugum, konumlu: List[Tip], adli: Dict[str, Tip]) -> Tip:
        """k komutu bu türlerle çağrılıyor; cevabının türü döner."""
        for n, g in enumerate(k.girdiler):
            if n < len(konumlu):
                self.ekle(("y", id(k), g.ad), konumlu[n])
            elif g.ad in adli:
                self.ekle(("y", id(k), g.ad), adli[g.ad])
            elif g.varsayilan is not None:
                self.ekle(("y", id(k), g.ad), self.tip(g.varsayilan, None))
            else:
                self.ekle(("y", id(k), g.ad), BILINMEZ)
        return self.al(("c", id(k)))

    def _deger_olarak(self, k: Dugum) -> Tip:
        """Komut değer olarak verildi (l.süz(geçti_mi)): her türle çağrılabilir."""
        for g in k.girdiler:
            self.ekle(("y", id(k), g.ad), BILINMEZ)
        self.kacir(self.al(("c", id(k))))
        return BILINMEZ

    def yerel_mi(self, ad: str, yer) -> bool:
        return yer is not None and ad in self.yereller[id(yer)]

    def anahtar(self, ad: str, yer) -> tuple:
        return ("y", id(yer), ad) if self.yerel_mi(ad, yer) else ("g", ad)

    # ------------------------------------------------------------- deyimler
    def _deyimler(self, deyimler, yer) -> None:
        for d in deyimler:
            t = d.tur
            if t == "Atama":
                deger = self.tip(d.deger, yer)
                if d.hedef.tur == "Ad":
                    self.ekle(self.anahtar(d.hedef.ad, yer), deger)
                else:
                    self._uye_ata(self.tip(d.hedef.nesne, yer), d.hedef.ad, deger)
            elif t == "Yazdir":
                for x in d.degerler:
                    self.tip(x, yer)
            elif t == "Dondur":
                self.ekle(("c", id(yer)), YOK_T if d.deger is None else self.tip(d.deger, yer))
            elif t == "IfadeDeyim":
                self.tip(d.ifade, yer)
            elif t == "Eger":
                for kosul, govde in d.kollar:
                    if kosul is not None:
                        self.tip(kosul, yer)
                    self._deyimler(govde.deyimler, yer)
            elif t == "Tekrar":
                self.tip(d.sayi, yer)
                self._deyimler(d.govde.deyimler, yer)
            elif t == "Iken":
                self.tip(d.kosul, yer)
                self._deyimler(d.govde.deyimler, yer)
            elif t == "Her":
                self.ekle(self.anahtar(d.degisken, yer), self.gezilen(self.tip(d.liste, yer)))
                self._deyimler(d.govde.deyimler, yer)
            elif t == "Dene":
                self.ekle(self.anahtar("hata", yer), YAZI)      # olmazsa: hata = ileti
                self._deyimler(d.govde.deyimler, yer)
                self._deyimler(d.hata_govde.deyimler, yer)

    def gezilen(self, t: Tip) -> Tip:
        sonuc = []
        for x in t.a:
            if x == "?":
                return BILINMEZ
            if x == "s":
                sonuc.append(YAZI)
            elif isinstance(x, tuple) and x[0] in ("L", "D"):
                sonuc.append(self.al(("e" if x[0] == "L" else "k", x[1])))
        return self.birlestir(*sonuc)

    def _uye_ata(self, nesne: Tip, ad: str, deger: Tip) -> None:
        for x in nesne.a:
            if isinstance(x, tuple) and x[0] == "R":
                self.ekle(("a", x[1], ad), deger)
            elif x == "?":
                self.kacir(deger)
                for tur in self.turler:
                    self.ekle(("a", tur, ad), deger)

    # ------------------------------------------------------------- ifadeler
    def tip(self, d: Dugum, yer) -> Tip:
        t = d.tur
        if t == "Sayi":
            if isinstance(d.deger, int):
                return tam(abs(d.deger)) if abs(d.deger) < SONSUZ else ONDALIK
            return ONDALIK
        if t == "Yazi":
            return YAZI
        if t == "Bicimli":
            for x in d.parcalar:
                if isinstance(x, Dugum):
                    self.tip(x, yer)
            return YAZI
        if t == "Sozluk":
            for k, v in d.ciftler:
                self.ekle(("k", id(d)), self._anahtar(self.tip(k, yer)))
                self.ekle(("v", id(d)), self.tip(v, yer))
            return Tip(frozenset([("D", id(d))]))
        if t == "Sabit":
            return YOK_T if d.deger is None else MANTIK
        if t == "Ad":
            return self._ad(d.ad, yer)
        if t == "Paren":
            return self.tip(d.ic, yer)
        if t == "Tekli":
            ic = self.tip(d.ic, yer)
            if d.op != "-":
                return MANTIK
            return self._sayilar(ic)
        if t == "Ikili":
            return self._ikili(d, self.tip(d.sol, yer), self.tip(d.sag, yer))
        if t == "Uye":
            return self._uye(self.tip(d.nesne, yer), d.ad)
        if t == "Cagri":
            return self._cagri(d, yer)
        return BILINMEZ

    @staticmethod
    def _anahtar(t: Tip) -> Tip:
        """Sözlük anahtarı: tam değerli ondalık sayı (2.0) tam sayı olarak saklanır."""
        return Tip(t.a | {"i"}, max(t.s, TAM)) if "f" in t.a else t

    @staticmethod
    def _sayilar(t: Tip) -> Tip:
        """İşlem yalnızca sayıyla olur; başka türde hata verilir (ve 0 döner)."""
        if "?" in t.a:
            return Tip(_SAYILAR, SONSUZ)
        a = t.a & _SAYILAR
        return Tip(a, t.s if "i" in a else 0) if a else (Tip(frozenset("i"), 1) if t.a else HIC)

    def _ikili(self, d: Dugum, x: Tip, y: Tip) -> Tip:
        op = d.op
        if op not in ("+", "-", "*", "/", "%"):
            return MANTIK
        if not x.a or not y.a:
            return HIC
        sonuc = []
        if op == "+":
            if "?" in x.a | y.a:
                if not (yalniz(x, "s") or yalniz(y, "s")):
                    self.kacir(x), self.kacir(y)
                    return BILINMEZ
                return YAZI
            if "s" in x.a | y.a:
                sonuc.append(YAZI)
            if any(isinstance(k, tuple) and k[0] == "L" for k in x.a) \
                    and any(isinstance(k, tuple) and k[0] == "L" for k in y.a):
                for k in x.a | y.a:
                    if isinstance(k, tuple) and k[0] == "L":
                        self.ekle(("e", id(d)), self.al(("e", k[1])))
                sonuc.append(Tip(frozenset([("L", id(d))])))
            if not (x.a & _SAYILAR and y.a & _SAYILAR) and sonuc:
                return self.birlestir(*sonuc)
        sonuc.append(self.hesap(op, self._sayilar(x), self._sayilar(y), sabit_sayi(d.sag)))
        return self.birlestir(*sonuc)

    @staticmethod
    def hesap(op: str, x: Tip, y: Tip, sabit=None) -> Tip:
        if op == "/":
            # tam çıkan bölme tam sayıdır; |bölen| >= 1 ise sonuç bölünenden büyük olamaz
            kucuk = sabit is not None and abs(sabit) >= 1 and "f" not in x.a and x.s <= TAM
            return Tip(_SAYILAR, x.s if kucuk else TAM)
        if op == "%":
            if x.a == y.a == frozenset("i"):
                return tam(max(y.s, 1))
            return Tip(_SAYILAR if "i" in x.a and "i" in y.a else frozenset("f"),
                       max(y.s, 1) if "i" in x.a and "i" in y.a else 0)
        s = toplam_siniri(op, x, y)
        a = set()
        if "f" in x.a or "f" in y.a or s >= SONSUZ:
            a.add("f")                         # sığmayan tam sayı bugün ondalık olur (tyd.gd: _tasmasiz)
        if "i" in x.a and "i" in y.a:
            a.add("i")
        return Tip(frozenset(a), s)

    def _ad(self, ad: str, yer) -> Tip:
        if self.yerel_mi(ad, yer):
            return self.al(("y", id(yer), ad))
        if ad in self.alan_adlari:
            if ad in self.b.program_degerleri:
                return BILINMEZ
            return Tip(frozenset([("A", self.alan_adlari[ad])]))
        if ad in self.b.hesaplananlar:
            return self.al(("h", ad))
        if ad in self.b.program_degerleri:
            return self.al(("g", ad))
        if ad == "hata":
            return YAZI
        if ad in self.b.islevler:
            return self._deger_olarak(self.b.islevler[ad])
        if ad in self.turler:                   # tür değer olarak: her türle kurulabilir
            for a in self.turler[ad].alanlar:
                self.ekle(("a", ad, a.ad), BILINMEZ)
        return BILINMEZ

    def _uye(self, nesne: Tip, ad: str) -> Tip:
        sonuc = []
        for x in nesne.a:
            if x == "n" and ad in _NESNE_OZELLIK:
                sonuc.append(_NESNE_OZELLIK[ad])
            elif isinstance(x, tuple) and x[0] == "R":
                if ad in self.tur_komutlari.get(x[1], {}):
                    sonuc.append(self._deger_olarak(self.tur_komutlari[x[1]][ad]))
                else:
                    sonuc.append(self.al(("a", x[1], ad)))
            elif x == ("A", "matematik") and ad == "pi":
                sonuc.append(ONDALIK)
            elif x == "?":
                for komutlar in self.tur_komutlari.values():
                    if ad in komutlar:
                        self._deger_olarak(komutlar[ad])
                return BILINMEZ
            elif x != "0":
                return BILINMEZ
        return self.birlestir(*sonuc)

    def _cagri(self, d: Dugum, yer) -> Tip:
        h = d.hedef
        konumlu = [self.tip(x, yer) for x in d.argumanlar]
        adli = {ab.metin: self.tip(x, yer) for ab, x in (d.adli or [])}
        hepsi = konumlu + list(adli.values())
        if h.tur == "Ad" and not self.yerel_mi(h.ad, yer) and h.ad not in self.b.program_degerleri:
            if h.ad in self.turler:
                for n, a in enumerate(self.turler[h.ad].alanlar):
                    if n < len(konumlu):
                        self.ekle(("a", h.ad, a.ad), konumlu[n])
                    elif a.ad in adli:
                        self.ekle(("a", h.ad, a.ad), adli[a.ad])
                return Tip(frozenset([("R", h.ad)]))
            if h.ad in self.b.islevler:
                return self._girdiler(self.b.islevler[h.ad], konumlu, adli)
            if h.ad in YERLESIKLER:
                return self._yerlesik(d, h.ad, konumlu, adli)
        if h.tur == "Uye":
            nesne = self.tip(h.nesne, yer)
            sonuc = [self._yontem(d, x, h.ad, konumlu, adli, yer) for x in nesne.a]
            return self.birlestir(*sonuc)
        self.tip(h, yer)
        for t in hepsi:
            self.kacir(t)
        return BILINMEZ

    def _yerlesik(self, d, ad, t: List[Tip], adli) -> Tip:
        if ad == "uzunluk":
            return tam(1 << 31)
        if ad == "liste":
            for x in t:
                self.ekle(("e", id(d)), x)
            return Tip(frozenset([("L", id(d))]))
        if ad in ("yazıya", "girdi"):
            return YAZI
        if ad == "hata_ver":
            return YOK_T
        if not all(x.a for x in t) or not all(x.a for x in adli.values()):
            return HIC if ad != "aralık" else Tip(frozenset([("L", id(d))]))   # girdinin türü daha bulunmadı
        if ad == "aralık":
            hepsi = t + list(adli.values())
            tamlar = all(yalniz(x, "i") and x.s <= TAM for x in hepsi)
            self.ekle(("e", id(d)), tam(max([x.s for x in t] + [1])) if tamlar else Tip(_SAYILAR, SONSUZ))
            return Tip(frozenset([("L", id(d))]))
        if ad == "rastgele":
            if all(yalniz(x, "i") and x.s <= TAM for x in t):
                return tam(max(x.s for x in t))
            return tam(SONSUZ)
        if ad in ("sayıya", "mutlak"):
            return t[0] if sayi_mi(t[0]) else Tip(_SAYILAR, SONSUZ)
        if ad == "yuvarla":
            if yalniz(t[0], "i") and len(t) == 1:
                return t[0]
            return Tip(_SAYILAR, max(t[0].s, TAM) if sayi_mi(t[0]) else SONSUZ)
        if ad == "toplam":
            return Tip(_SAYILAR, SONSUZ)
        if ad in ("en_büyük", "en_küçük"):
            sonuc = []
            for x in t:
                if len(t) == 1 and tek_cesit(x, "L"):
                    sonuc.append(self.gezilen(x))
                elif sayi_mi(x):
                    sonuc.append(x)
                else:
                    sonuc.append(BILINMEZ)
            for x in t:
                if "?" in x.a:
                    return BILINMEZ
            return self.birlestir(*sonuc)
        for x in t:
            self.kacir(x)
        return BILINMEZ

    def _yontem(self, d, x, ad: str, t: List[Tip], adli, yer) -> Tip:
        """x türündeki değerin ad(...) komutu."""
        if x == "0":
            return HIC
        cesit = x[0] if isinstance(x, tuple) else x
        if cesit == "R":
            k = self.tur_komutlari.get(x[1], {}).get(ad)
            if k is not None:
                return self._girdiler(k, t, adli)
        elif cesit == "n" and ad in _NESNE_KOMUT:
            return _NESNE_KOMUT[ad]
        elif x == ("A", "matematik"):
            if ad in _MATEMATIK:
                return SAYI
            if ad == "rastgele_ondalık":
                return ONDALIK
        elif x == ("A", "oyun"):
            if ad in _OYUN:
                return _OYUN[ad]
            if ad == "karolar":
                self.ekle(("e", id(d)), NESNE)
                return Tip(frozenset([("L", id(d))]))
        elif cesit == "s":
            if ad in _YAZI_KOMUT:
                return _YAZI_KOMUT[ad]
            if ad in ("böl", "harfler"):
                self.ekle(("e", id(d)), YAZI)
                return Tip(frozenset([("L", id(d))]))
        elif cesit == "L":
            return self._liste_yontemi(d, x, ad, t, yer)
        elif cesit == "D":
            return self._sozluk_yontemi(d, x, ad, t)
        elif cesit == "?":
            for komutlar in self.tur_komutlari.values():
                if ad in komutlar:
                    self._girdiler(komutlar[ad], t, adli)
                    self.kacir(self.al(("c", id(komutlar[ad]))))
        for y in t + list(adli.values()):
            self.kacir(y)
        return BILINMEZ

    def _liste_yontemi(self, d, x, ad, t, yer) -> Tip:
        oge = ("e", x[1])
        if ad in ("ekle", "ekle_başa"):
            self.ekle(oge, t[0])
            return YOK_T
        if ad == "koy":
            self.ekle(oge, t[1])
            return YOK_T
        if ad in ("öğe", "ilk", "son"):
            return self.al(oge)
        if ad == "bul":
            return self.birlestir(self.al(oge), YOK_T)
        if ad in ("süz", "parça"):
            self.ekle(("e", id(d)), self.al(oge))
            return Tip(frozenset([("L", id(d))]))
        if ad == "dönüştür":
            self.ekle(("e", id(d)), BILINMEZ)
            return Tip(frozenset([("L", id(d))]))
        return _LISTE_KOMUT.get(ad, BILINMEZ)

    def _sozluk_yontemi(self, d, x, ad, t) -> Tip:
        if ad == "koy":
            self.ekle(("k", x[1]), self._anahtar(t[0]))
            self.ekle(("v", x[1]), t[1])
            return YOK_T
        if ad == "al":
            return self.birlestir(self.al(("v", x[1])), *t[1:])
        if ad == "içerir":
            return MANTIK
        if ad == "çıkar":
            return YOK_T
        if ad in ("anahtarlar", "değerler"):
            self.ekle(("e", id(d)), self.al(("k" if ad == "anahtarlar" else "v", x[1])))
            return Tip(frozenset([("L", id(d))]))
        return BILINMEZ


def _hep_cikar(deyimler) -> bool:
    """Bu deyimlerin sonuna hiç varılmaz mı (her yol ver ile biter)?"""
    for d in deyimler:
        if d.tur == "Dondur":
            return True
        if d.tur == "Eger" and any(k is None for k, _g in d.kollar) \
                and all(_hep_cikar(g.deyimler) for _k, g in d.kollar):
            return True
    return False


class _Eksikler:
    """Değeri daha verilmeden okunabilen adlar (Godot'ta null dururlar).

    Komutun yerel adı: komutun içinde sırayla bakılır. Program değeri: en dış kodda o ana kadar
    kesin verilmiş değerlere bakılır; bir komut çağrılınca komutun (ve onun çağırdıklarının) okuduğu
    bütün program değerleri o anda okunmuş sayılır. Olay komutları en dış kod bitince çalışır."""

    def __init__(self, tr: Turler):
        self.tr, self.b = tr, tr.b
        self.sonuc: Set[tuple] = set()
        self._degisti = False
        self._genel_okumalar()

    def bul(self) -> Set[tuple]:
        verilen = self._deyimler(self.tr.agac.deyimler, set(), None)
        for ad in set().union(*self._okunan.values()):      # olay komutları en dış kod bitince okur
            if verilen is not None and ad not in verilen:
                self.sonuc.add(("g", ad))
        return self.sonuc

    def _genel_okumalar(self) -> Dict[str, Set[str]]:
        """Ad → o ad kullanılınca (çağrılanlar dahil) değeri orada verilmeden okunabilecek program
        değerleri. Aynı adlı komutlar (türlerin komutları) bir sayılır."""
        self._okunan = {}
        for k, _tur in self.tr.komutlar:
            for g in k.girdiler:
                if g.varsayilan is not None:         # varsayılan komutun dışında hesaplanır
                    self._ekle(k.ad, self._okunanlar(g.varsayilan, set()))
        while True:
            self._degisti = False
            for k, tur in self.tr.komutlar:
                self._deyimler(k.govde.deyimler, {g.ad for g in k.girdiler} | ({"bu"} if tur else set()), k)
            for d in self.tr.agac.deyimler:
                if d.tur == "Hesapla":
                    self._ekle(d.ad, self._okunanlar(d.deger, set()))
                elif d.tur == "TurTanim":
                    for a in d.alanlar:
                        if a.varsayilan is not None:
                            self._ekle(d.ad, self._okunanlar(a.varsayilan, set()))
            if not self._degisti:
                return self._okunan

    def _ekle(self, ad: str, okunan: Set[str]) -> None:
        eski = self._okunan.setdefault(ad, set())
        if not okunan <= eski:
            eski |= okunan
            self._degisti = True

    def _okunanlar(self, d: Dugum, yerel: Set[str]) -> Set[str]:
        """İfadenin okuyabileceği program değerleri (çağırdığı komutlarınki dahil)."""
        sonuc = set()
        for x in dugumler(d):
            if x.tur in ("Ad", "Uye") and not (x.tur == "Ad" and x.ad in yerel):
                sonuc |= {x.ad} if x.tur == "Ad" and x.ad in self.b.program_degerleri else self._okunan.get(x.ad, set())
        return sonuc

    def _oku(self, d: Dugum, verilen: Set[str], yer) -> None:
        yerel = self.tr.yereller[id(yer)] if yer is not None else set()
        for x in dugumler(d):
            if x.tur == "Ad" and x.ad in yerel and x.ad not in verilen:
                self.sonuc.add(("y", id(yer), x.ad))
        okunan = self._okunanlar(d, yerel) - (verilen - yerel)     # aynı adlı yerel, program değeri değildir
        if yer is None:
            self.sonuc |= {("g", ad) for ad in okunan}
        else:                                        # komutun okudukları çağrıldığı yerde sayılır
            self._ekle(yer.ad, okunan)

    def _deyimler(self, deyimler, verilen: Set[str], yer):
        """Deyimlerden sonra kesin verilmiş adlar; sona hiç varılmıyorsa None."""
        verilen = set(verilen)
        for d in deyimler:
            t = d.tur
            if t in ("Hesapla", "Islev", "TurTanim", "Test", "Dogrula", "Kullan", "KullanAlan"):
                continue
            if t == "Atama":
                self._oku(d.deger, verilen, yer)
                if d.hedef.tur == "Ad":
                    verilen.add(d.hedef.ad)
                else:
                    self._oku(d.hedef.nesne, verilen, yer)
            elif t == "Yazdir":
                for x in d.degerler:
                    self._oku(x, verilen, yer)
            elif t == "Dondur":
                if d.deger is not None:
                    self._oku(d.deger, verilen, yer)
                return None
            elif t in ("Dur", "Sonraki"):
                return None
            elif t == "IfadeDeyim":
                self._oku(d.ifade, verilen, yer)
            elif t == "Eger":
                sonlar = []
                for kosul, govde in d.kollar:
                    if kosul is not None:
                        self._oku(kosul, verilen, yer)
                    sonlar.append(self._deyimler(govde.deyimler, verilen, yer))
                if d.kollar[-1][0] is not None:
                    sonlar.append(set(verilen))
                sonlar = [s for s in sonlar if s is not None]
                if not sonlar:
                    return None
                verilen = set.intersection(*sonlar)
            elif t == "Tekrar":
                self._oku(d.sayi, verilen, yer)
                self._deyimler(d.govde.deyimler, verilen, yer)
            elif t == "Iken":
                self._oku(d.kosul, verilen, yer)
                self._deyimler(d.govde.deyimler, verilen, yer)
            elif t == "Her":
                self._oku(d.liste, verilen, yer)
                self._deyimler(d.govde.deyimler, verilen | {d.degisken}, yer)
            elif t == "Dene":
                # Gövde yarıda kalabilir: içinde verilenler sonra verilmiş sayılmaz.
                self._deyimler(d.govde.deyimler, verilen, yer)
                self._deyimler(d.hata_govde.deyimler, verilen | {"hata"}, yer)
        return verilen


def yerel_adlar(agac: Dugum, bilgi) -> Dict[int, Set[str]]:
    """id(komut) → komutun yerel adları (girdiler, bu ve içinde değer verilenler)."""
    sonuc = {}
    for x in agac.deyimler:
        for k in [x] if x.tur == "Islev" else x.komutlar if x.tur == "TurTanim" else []:
            globaller = set(bilgi.islev_globalleri.get(id(k), []))
            sonuc[id(k)] = {g.ad for g in k.girdiler} | _yerel_atamalar(k.govde, globaller) \
                | ({"bu"} if x.tur == "TurTanim" else set())
    return sonuc
