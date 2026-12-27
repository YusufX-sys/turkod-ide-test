"""TYD denetçisi: adlar, kapsamlar, türler ve hesaplanan değerler.

Program çalışmadan önce yakalanabilen yanlışları bulur. Tür çıkarımı yereldir;
emin olunamayan yerde tür "herhangi" sayılır ve hata verilmez (yanlış alarm
vermemek, eksik yakalamaktan daha önemlidir). Her yanlış bir kez bildirilir.
"""
import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, NamedTuple, Optional, Set, Tuple

from . import alanlar as ALAN
from . import arayuz_sozluk as AS
from . import kopru as KOPRU
from . import sessiz
from .agac import Dugum, metne_dok
from .sozcuk import AD, ANAHTAR, ANAHTARLAR, GELECEK, SAYI, YAZI, Belirtec
from .teshis import ESANLAM, GEREKMEZ, Teshis, iceren_ad, ileti, oner
from .turkce import ascii_katla, kucuk

H = "herhangi"
TURLER = {"sayı", "yazı", "mantık", "liste", "sözlük", "herhangi", "yok"}

# ad: (en az, en çok (None = sınırsız), dönüş türü)
YERLESIKLER = {
    "uzunluk": (1, 1, "sayı"), "liste": (0, None, "liste"), "sayıya": (1, 1, "sayı"),
    "yazıya": (1, 1, "yazı"), "girdi": (0, 1, "yazı"), "rastgele": (2, 2, "sayı"),
    "aralık": (1, 2, "liste", {"adım"}), "yuvarla": (1, 2, "sayı"), "mutlak": (1, 1, "sayı"),
    "en_büyük": (1, None, H), "en_küçük": (1, None, H), "toplam": (1, 1, "sayı"),
    "hata_ver": (1, 1, "yok"),
}
# İletide görünen tür adları: denetçinin iç adlarını kullanan bilmez.
_TUR_ADLARI = {"yerleşik": "komut", "işlev": "komut", "yöntem": "komut", "modül": "kitaplık", "python": "kitaplık",
               **{f"alan:{ad}": f"{ad} kitaplığı" for ad in ALAN.ALANLAR}}
YAN_ETKILI = {"girdi", "hata_ver"}
YONTEMLER = {
    "liste": {"ekle": (1, 1, "yok"), "çıkar": (1, 1, "yok"), "içerir": (1, 1, "mantık"),
              "sırala": (0, 0, "yok", {"göre"}), "ters": (0, 0, "yok"), "öğe": (1, 1, H),
              "süz": (1, 1, "liste"), "dönüştür": (1, 1, "liste"), "bul": (1, 1, H),
              "parça": (2, 2, "liste"), "ilk": (0, 0, H), "son": (0, 0, H), "sıra": (1, 1, "sayı"),
              "birleştir": (0, 1, "yazı"), "ekle_başa": (1, 1, "yok"), "boş_mu": (0, 0, "mantık"),
              "koy": (2, 2, "yok")},
    "yazı": {"büyük": (0, 0, "yazı"), "küçük": (0, 0, "yazı"), "böl": (0, 1, "liste"),
             "içerir": (1, 1, "mantık"), "değiştir": (2, 2, "yazı"), "kırp": (0, 0, "yazı"),
             "başlıyor_mu": (1, 1, "mantık"), "bitiyor_mu": (1, 1, "mantık"),
             "parça": (2, 2, "yazı"), "tekrar": (1, 1, "yazı"), "harfler": (0, 0, "liste"),
             "boş_mu": (0, 0, "mantık")},
    "sözlük": {"al": (1, 2, H), "koy": (2, 2, "yok"), "içerir": (1, 1, "mantık"),
               "çıkar": (1, 1, "yok"), "anahtarlar": (0, 0, "liste"), "değerler": (0, 0, "liste")},
}
# Eşit demetler Python'da tek nesne olur; imzası "is" ile sorulan koy listede ve sözlükte ayrı olmalı.
YONTEMLER["sözlük"]["koy"] = tuple([2, 2, "yok"])


# Listenin, girdi olarak komut alan yöntemleri: notlar.süz(geçti_mi), sırala(göre: puanı)
# koşucu.png: tırnağı unutulmuş dosya adı
DOSYA_UZANTILARI = {"png", "jpg", "jpeg", "webp", "svg", "gif", "wav", "ogg", "mp3", "txt", "csv", "json", "tyd",
                    "tydk", "glb", "gltf"}
KOMUT_ALAN_YONTEMLER = {"süz", "dönüştür", "bul", "sırala"}
# Hazır komutların zorunlu girdileri: eksik verilince hangisinin unutulduğu söylenir.
GIRDI_ADLARI = {"rastgele": ("en_az", "en_çok"), "koy": ("yeri", "yeni_değer"), "değiştir": ("eski", "yeni"),
                "parça": ("baş", "son"), "öğe": ("sıra",), "ekle": ("yeni_öğe",), "ekle_başa": ("yeni_öğe",),
                "çıkar": ("öğe",), "içerir": ("aranan",), "tekrar": ("kaç_kez",), "al": ("anahtar",), "üs": ("sayı", "kuvvet"),
                "uzunluk": ("liste",), "sayıya": ("yazı",), "yazıya": ("değer",), "yuvarla": ("sayı",), "mutlak": ("sayı",),
                "toplam": ("liste",), "en_büyük": ("liste",), "en_küçük": ("liste",), "aralık": ("ilk", "son"),
                "karekök": ("sayı",), "uzaklık": ("x1", "y1", "x2", "y2"), "bekle": ("saniye",)}


class _AlanImzasi:
    """Tür kurucusunun girdileri (komut_cagrisi için komut gibi görünür)."""
    def __init__(self, tur):
        self.ad = tur.ad
        self.girdiler = tur.alanlar


@dataclass
class Bilgi:
    program_degerleri: Set[str] = field(default_factory=set)
    hesaplananlar: Dict[str, Dugum] = field(default_factory=dict)
    islevler: Dict[str, Dugum] = field(default_factory=dict)
    islev_globalleri: Dict[int, List[str]] = field(default_factory=dict)  # id(Islev) -> adlar
    moduller: List[Tuple[str, str, Dugum]] = field(default_factory=list)  # (ad, dosya, düğüm)
    alanlar: List[Tuple[str, Dugum]] = field(default_factory=list)  # (ad, KullanAlan düğümü)
    oyun: bool = False                     # kullan oyun: program Godot'ta çalışır
    tanim_satiri: Dict[str, int] = field(default_factory=dict)
    stiller: Dict[str, Dugum] = field(default_factory=dict)
    ogeler: Dict[str, Dugum] = field(default_factory=dict)      # kendi öğelerin (öğe Ad(...):)
    pencereler: List[Dugum] = field(default_factory=list)
    baglar: Set[str] = field(default_factory=set)
    kopruler: list = field(default_factory=list)                 # kullanılan köprüler (Kopru)
    kopru_dugumleri: Dict[int, int] = field(default_factory=dict)  # id(kullan düğümü) -> köprü sırası
    dizin: Optional[str] = None            # programın klasörü (kullan ile gelen dosyalar için)
    turler: Dict[str, Dugum] = field(default_factory=dict)       # kendi türlerin (tür Ad:)
    sabitler: Dict[str, Dugum] = field(default_factory=dict)     # sabit AD = ... (ad → atama)
    girdiler: List[Dugum] = field(default_factory=list)          # girdi(...) çağrılarının adları


# Yeni bir ad tanımlayan, adı `ad_b` olan düğümler
TANIMLAR = {"Islev", "Girdi", "TurTanim", "Alan", "Hesapla", "Stil", "OgeTanim"}


def _konum(d):
    if isinstance(d, tuple):
        return d
    return d.aralik() if isinstance(d, Dugum) else (d.satir, d.sutun, d.bitis[0], d.bitis[1])


class _Kapsam:
    def __init__(self, ust: Optional["_Kapsam"], islev: Optional[Dugum] = None, gecici=False):
        self.ust = ust
        self.islev = islev
        self.turler: Dict[str, str] = {}
        self.gecici = gecici          # olmazsa bloğu: yalnızca "hata" burada; değerler üste yazılır
        self.ogeler: Dict[str, list] = {}   # liste(sayı) / sözlük(yazı, sayı) girdilerin öğe türleri

    def oge_bul(self, ad):
        k = self
        while k:
            if ad in k.turler:
                return k.ogeler.get(ad)
            k = k.ust
        return None

    def bul(self, ad):
        k = self
        while k:
            if ad in k.turler:
                return k.turler[ad]
            k = k.ust
        return None


class Denetci:
    def __init__(self, agac: Dugum, dizin: Optional[str] = None, zincir: Tuple[str, ...] = ()):
        self.agac = agac
        self.dizin = dizin
        self.zincir = tuple(zincir)          # bu dosyayı kullan ile getiren kitaplıklar (çember için)
        self.kitapliklar: Dict[str, "KitaplikBilgisi"] = {}   # kullan "x.tyd": takma ad → inceleme
        self.dis_turler: Dict[str, Dugum] = {}   # kitaplıklardan gelen türler: "kt.Ürün" → tanımı
        self.listeden: Set[int] = set()         # listenin sırasına bakan çağrılar (l.öğe(i), l.koy(i, x))
        self.atamalar = self.degisenler = None  # bir kez hesaplanır: atamalari(), degisen_turlu()
        self.akis: Optional["_Akis"] = None      # kesin tür akışı (kitaplığı kullanan da bakar)
        self.uye_nesnesi = None              # şu an ad.üye olarak okunan ad (kitaplık tek başına mı?)
        self.girdi_adlari: Dict[int, str] = {}   # ad = girdi(...): girdi düğümü → ad (öneri için)
        self.t: List[Teshis] = []
        self.b = Bilgi(dizin=dizin)
        self.program = _Kapsam(None)
        self.dongu = 0
        self.dene_ici = 0                        # dene: içinde hata bilerek bekleniyor olabilir
        self.hesapla_ici: Optional[str] = None
        self.ust_satir: Optional[int] = None     # en üstte hemen çalışan deyimin satırı
        self.hesapla_bagimlilik: Dict[str, Set[str]] = {}
        self.oge_ici = 0
        self.deyim_basi = None                   # şu an denetlenen deyimin ilk adı (komut yeri)
        self.yazi_yerleri: Set[int] = set()      # tırnağı unutulmuş yazı olabilecek adlar
        self.benzerler: List[Tuple[Teshis, str, str]] = []   # (teşhis, bilinmeyen ad, benzeri)
        self.cagri_kapsami = self.cagrilan = None
        self.cagri_adi = self.tek_cagri = None   # f(...): çağrılan ad; bütün satır bir çağrıysa o çağrı
        self.tam = True
        self.ust_onceki = self.ust_deyim = None  # en üstte: önceki deyim, şu anki deyim
        self.disarida: Set[int] = set()          # komutun dışında kalmış deyimler (bir kez söylenir)

    # --------------------------------------------------------------- teşhis
    def tesh(self, kod, yer, notlar=(), oneriler=(), **d):
        d = {a: v if not isinstance(v, str) else _TUR_ADLARI.get(v, v) if a in ("sol", "sag", "tur", "verilen", "beklenen")
             else self.gorunen_tur(v) for a, v in ((a, self.gorunen_tur(v) if isinstance(v, str) else v) for a, v in d.items())}
        s, c, bs, bc = _konum(yer)
        self.t.append(Teshis(kod, s, c, bs, bc, ileti(kod, **d), notlar=list(notlar),
                             oneriler=list(oneriler)))

    # --------------------------------------------------------------- köprü
    # Köprü türleri: modül "köprü#<sıra>", köprü türü "köprü#<sıra>.<TürAdı>".
    def kopru_kaydet(self, k, d) -> int:
        self.b.kopruler.append(k)
        i = len(self.b.kopruler) - 1
        self.b.kopru_dugumleri[id(d)] = i
        return i

    def kopru_cozumle(self, tip):
        sira, _, tur = tip[len("köprü#"):].partition(".")
        k = self.b.kopruler[int(sira)]
        return int(sira), k, (k.turler[tur].uyeler if tur else k.uyeler), (tur or None)

    @staticmethod
    def kopru_turu(i, t):
        return t if t in KOPRU.TEMEL_TURLER else f"köprü#{i}.{t}"

    def gorunen_tur(self, v):
        if v in self.dis_turler:
            return v.rpartition(".")[2]
        if not v.startswith("köprü#"):
            return v
        try:
            _i, k, _u, tur = self.kopru_cozumle(v)
        except (ValueError, IndexError, KeyError):
            return v
        return tur or k.ad

    def kopru_uyesi(self, tip, ad, ad_b):
        """Köprüdeki üye ya da (bilinmiyorsa teşhisle) None."""
        i, k, uyeler, tur = self.kopru_cozumle(tip)
        u = uyeler.get(ad)
        if u is not None:
            return i, u
        tr = k.yabanci_adlar(tur).get(ad)
        if tr:
            self.tesh("TYD0904", ad_b, oneriler=[(_konum(ad_b), tr, f"\"{tr}\" yaz")], ad=ad, tr=tr)
            return i, None
        o = oner(ad, sorted(uyeler))
        if k.kapi and o is None:
            self.tesh("TYD0905", ad_b, ad=ad, kitaplik=k.hedefler.get("python", k.ad))
            return i, None
        notlar = [f"\"{o}\" mu demek istedin?"] if o else ()
        oneriler = [(_konum(ad_b), o, f"\"{o}\" yaz")] if o else ()
        if tur:
            self.tesh("TYD0306", ad_b, notlar=notlar, oneriler=oneriler, tur=tur, uye=ad)
        else:
            self.tesh("TYD0604", ad_b, notlar=notlar, oneriler=oneriler, kopru=k.ad, uye=ad)
        return i, None

    def kopru_girdileri(self, d, argtur, adli, adtur, imza):
        girdiler, i = imza[4], imza[5]
        konumlu = [g for g in girdiler if not g.coklu and not g.yalniz_adli]
        coklu = next((g for g in girdiler if g.coklu and not g.yalniz_adli), None)
        adla = {g.ad: g for g in girdiler if not g.coklu}
        ciftler = []
        for j, (a, at) in enumerate(zip(d.argumanlar, argtur)):
            g = konumlu[j] if j < len(konumlu) else coklu
            if g is not None:
                ciftler.append((g, a, at))
        for (ab, a), at in zip(adli, adtur):
            if ab.metin in adla:
                ciftler.append((adla[ab.metin], a, at))
        for g, a, at in ciftler:
            beklenen = self.kopru_turu(i, g.tur)
            if beklenen != H and at not in (H, beklenen, "yerleşik", "işlev", "yöntem"):
                self.tesh("TYD0602", a, ad=g.ad, beklenen=beklenen, verilen=at)

    # --------------------------------------------------------------- ön tarama
    def ayni_ad(self, ad, yer):
        """Bu ad daha önce bir komuta, türe ya da öğeye verildiyse söyler."""
        for ne, tanimlar in (("komut", self.b.islevler), ("tür", self.b.turler), ("öğe", self.b.ogeler)):
            if ad in tanimlar:
                self.tesh("TYD0205", yer, ad=ad, ne=ne, satir=tanimlar[ad].ad_b.satir)
                return

    def on_tara(self):
        for d in self.agac.deyimler:
            if d.tur in ("Islev", "TurTanim", "OgeTanim"):
                self.ayni_ad(d.ad, d.ad_b)
            if d.tur == "Islev":
                self.b.islevler[d.ad] = d
                self.b.tanim_satiri.setdefault(d.ad, d.ad_b.satir)
            elif d.tur == "Stil":
                self.b.stiller[d.ad] = d
            elif d.tur == "TurTanim":
                self.b.turler[d.ad] = d
                self.b.tanim_satiri.setdefault(d.ad, d.ad_b.satir)
            elif d.tur == "OgeTanim":
                self.b.ogeler[d.ad] = d
                self.b.tanim_satiri.setdefault(d.ad, d.ad_b.satir)
            elif d.tur == "Hesapla":
                self.b.hesaplananlar[d.ad] = d.deger
                self.b.tanim_satiri.setdefault(d.ad, d.ad_b.satir)
            elif d.tur == "Atama" and d.alan.get("sabit") and d.hedef.tur == "Ad":
                self.b.sabitler.setdefault(d.hedef.ad, d)

        def program_atamalari(deyimler):
            for d in deyimler:
                if d.tur == "Atama" and d.hedef.tur == "Ad":
                    self.b.program_degerleri.add(d.hedef.ad)
                    self.b.tanim_satiri.setdefault(d.hedef.ad, d.hedef.b.satir)
                elif d.tur == "Her":
                    self.b.program_degerleri.add(d.degisken)
                    self.b.tanim_satiri.setdefault(d.degisken, d.degisken_b.satir)
                if d.tur in ("Eger",):
                    for _, g in d.kollar:
                        program_atamalari(g.deyimler)
                elif d.tur in ("Tekrar", "Her", "Iken"):
                    program_atamalari(d.govde.deyimler)
                elif d.tur == "Dene":
                    program_atamalari(d.govde.deyimler)
                    self.b.program_degerleri.add("hata")
                    program_atamalari(d.hata_govde.deyimler)

        program_atamalari(self.agac.deyimler)

    # --------------------------------------------------------------- adlar
    def ad_kontrol(self, ad, yer):
        if ad in GELECEK:
            self.tesh("TYD0204", yer, ad=ad)
            return False
        return True

    def gorunen_adlar(self, kapsam: _Kapsam):
        adlar = set(YERLESIKLER) | set(ANAHTARLAR) | self.b.program_degerleri
        adlar |= set(self.b.islevler) | set(self.b.hesaplananlar) | set(self.b.turler)
        k = kapsam
        while k:
            adlar |= set(k.turler)
            k = k.ust
        return adlar

    @staticmethod
    def dugme(yer, ad, o):
        """Benzer adın "Satırı düzelt" önerisi. Çok kısa adda (vy → y) ve yalnızca numarası farklı adda
        (sayı2 → sayı1) benzerlik kanıt değildir: ad belki de tanımlanmamıştır."""
        if not o or max(len(ad), len(o)) < 3 or ad.rstrip("0123456789") == o.rstrip("0123456789"):
            return ()
        return [(_konum(yer), o, f"\"{o}\" yaz")]

    def benzer(self, ad, oneri):
        """Son teşhis: `ad` bilinmiyor, `oneri` ona benziyor (bkz. tanim_yanlislari)."""
        if oneri:
            self.benzerler.append((self.t[-1], ad, oneri))

    def disarida_kalmis(self, ad, kapsam) -> bool:
        """Komutun girdisi (ya da ver / bu) komutun hemen altında ama dışında: satır içeri alınmalı."""
        k, d = self.ust_onceki, self.ust_deyim
        if k is None or d is None:
            return False
        if ad == "bu":
            if k.tur != "TurTanim" or d.tur != "Islev" or kapsam.islev is not d:
                return False
        elif kapsam.islev is not None or k.tur != "Islev" or d.tur in ("Islev", "TurTanim", "OgeTanim") \
                or ad != "ver" and all(g.ad != ad for g in k.girdiler):
            return False
        elif self.adi_gecer(d, *self.b.islevler) or k.govde.deyimler and k.govde.deyimler[-1].tur == "Dondur":
            return False                          # selamla(ad): komut çağıran satır komutun içine girmez; ver'den
                                                  # sonrası da hiç çalışmaz
        elif ad != "ver" and (ad in self.b.tanim_satiri or len(ad) > 1 and oner(ad, sorted(self.b.tanim_satiri))):
            return False
        if id(d) not in self.disarida:
            self.disarida.add(id(d))
            satir, sutun, _s, _c = d.aralik()
            alt = next((b for b in d.belirtecler() if b.metin and b.satir > satir), None)
            tek = sutun == 1 and (alt is None or alt.sutun > 5)      # altındakiler zaten içeride
            self.tesh("TYD0155", d.ilk(), [] if tek else ["Altındaki satırları da 4 boşluk içeri al."],
                      [((satir, 1, satir, 1), "    ", "Satırın başına 4 boşluk koy")] if tek else (),
                      ust=k.ilk().satir, satir=("tür " if ad == "bu" else "komut ") + k.ad, n=4)
        return True

    @staticmethod
    def adi_gecer(d, *adlar) -> bool:
        return any(b.tur == AD and b.metin in adlar for b in d.belirtecler())

    def tanim_yanlislari(self):
        """pun = 0 yazılmış, programın geri kalanında hep puan deniyor: yanlış olan kullanımlar değil
        tanımdır. Bütün kullanımlar yerine yalnızca tanım gösterilir."""
        if not self.benzerler:
            return
        duz, uye, tanim, satirlar, baska, yazilar = {}, {}, {}, {}, set(), set()

        def gez(d):
            if isinstance(d, Belirtec):
                if d.tur == AD:
                    duz[d.metin] = duz.get(d.metin, 0) + 1
                    satirlar.setdefault(d.metin, set()).add(d.satir)
                elif d.tur == YAZI:
                    yazilar.add(d.metin.strip('"'))       # oyun.sahne("menü"): ad yazıyla da kullanılır
                return
            if d.tur == "Uye":
                uye[d.ad] = uye.get(d.ad, 0) + 1
                satirlar.setdefault(d.ad, set()).add(d.ad_b.satir)
                gez(d.nesne)
                return
            b = {"Atama": lambda: d.hedef.b if d.hedef.tur == "Ad" else None,
                 "Her": lambda: d.degisken_b, "EkranHer": lambda: d.degisken_b,
                 "KullanAlan": lambda: d.ad_b if d.takma else None}.get(
                d.tur, lambda: d.alan.get("ad_b") if d.tur in TANIMLAR else None)()
            if b is not None:
                tanim.setdefault(b.metin, b)
                if d.tur != "Atama" or not self.adi_gecer(d.deger, b.metin):
                    baska.add(b.metin)                    # puan = 0 (puan = puan + 1 yeni ad tanımlamaz)
            for c in d.parcalar if d.tur == "Bicimli" else d.cocuklar:
                if isinstance(c, (Dugum, Belirtec)):
                    gez(c)
        gez(self.agac)
        ciftler = list(dict.fromkeys((a, o) for _t, a, o in self.benzerler))
        for ad, oneri in ciftler:
            if len(satirlar.get(ad, ())) < 2 or sum(o == oneri for _a, o in ciftler) > 1:
                continue                          # tek satırda ya da başka başka yazılmış: yanlış olan kullanım
            if ad in baska or oneri in yazilar or oneri not in tanim \
                    or duz.get(oneri, 0) + uye.get(oneri, 0) != 1:
                continue
            if max(len(ad), len(oneri)) < 3 or ad.rstrip("0123456789") == oneri.rstrip("0123456789"):
                continue                          # a / b, puan1 / puan2: yanlış yazılmış değil, tanımı unutulmuş
            bunlar = {id(t) for t, a, _o in self.benzerler if a == ad}
            self.t = [t for t in self.t if id(t) not in bunlar]
            b = tanim[oneri]
            self.tesh("TYD0165", b, oneriler=[(_konum(b), ad, f"\"{ad}\" yaz")], yazilan=oneri, dogru=ad)

    def gerekmez(self, ad, hedef) -> bool:
        """mainloop(), kutu.pack(), Tk(): başka dilde pencere yapanların satırları"""
        if ad not in GEREKMEZ or hedef.tur == "Uye" and self.kendi_nesnesi(hedef.nesne) or any(k.ad == ad for t in self.b.turler.values() for k in t.komutlar) or self.b.kopruler \
                or any(d.python is not None for _a, d in self.b.alanlar) or self.b.moduller:
            return False
        c = self.tek_cagri if self.tek_cagri is not None and self.tek_cagri.hedef is hedef and "sil" in GEREKMEZ[ad] else None
        self.tesh("TYD0216", hedef, (), [(_konum(c), "", "Bu satırı sil")] if c is not None else (),
                  yazilan=metne_dok(c if c is not None else hedef).strip() + ("" if c is not None else "()"), neden=GEREKMEZ[ad])
        return True

    def kendi_nesnesi(self, x) -> bool:
        """tahta = Tahta(), tahta.place(1): kendi türünün komutu yanlış yazılmış; satır silinecek bir alışkanlık değildir."""
        return x.tur == "Ad" and any(a is not None and a.tur == "Cagri" and a.hedef.tur == "Ad" and (
            a.hedef.ad in self.b.turler or a.hedef.ad in YERLESIKLER) for a in self.atamalari().get(x.ad, ()))

    def ilk_degersiz(self, d, kapsam) -> bool:
        """toplam = toplam + s, önce toplam = 0 denmeden: ad burada hazır komut değil, daha değer almamış bir değerdir."""
        if d is self.cagri_adi or self.hesapla_ici is not None:
            return False
        if (kapsam.islev is None) != (d.ad in self.b.program_degerleri):
            return False
        verilen = [x for x in _alt_dugumler(kapsam.islev or self.agac) if x.tur == "Atama" and x.hedef.tur == "Ad" and x.hedef.ad == d.ad]
        taze = any(not any(y.tur == "Ad" and y.ad == d.ad for y in _alt_dugumler(x.deger)) for x in verilen)
        return bool(verilen) and not (taze and self.sonraki_turda(kapsam.islev or self.agac, d, False))

    def sonraki_turda(self, d, aranan, dongude) -> bool:
        """eğer i > 1: yazdır toplam ... toplam = i * 10: döngünün ilk turunda okunmayabilir; değer önceki turdan gelir."""
        def var(x):
            return x is not None and any(y is aranan for y in _alt_dugumler(x))
        while d is not None and d is not aranan:
            if d.tur in ("Tekrar", "Her", "Iken"):
                dongude = True
            elif dongude and (d.tur == "Eger" and not var(d.kollar[0][0]) or d.tur == "Ikili" and d.op in ("ve", "veya") and var(d.sag)):
                return True
            d = next((c for c in (d.parcalar if d.tur == "Bicimli" else d.cocuklar) if isinstance(c, Dugum) and var(c)), None)
        return False

    def bilinmeyen_ad(self, ad, yer, kapsam):
        notlar, oneriler = [], []
        if yer is self.cagri_adi and self.gerekmez(ad, yer):
            return
        if self.disarida_kalmis(ad, kapsam):
            return
        satir = self.b.tanim_satiri.get(ad)
        if satir is not None and kapsam.islev is None and satir > _konum(yer)[0] \
                and not oner(ad, [a for a, n in self.b.tanim_satiri.items() if n < _konum(yer)[0]]):
            if ad in YERLESIKLER:                             # eğer s > en_büyük: en_büyük = s
                self.tesh("TYD0201", yer, ["Daha bir değer almamış; bu satırdan önce ona bir başlangıç değeri ver."
                                           + (" Döngü varsa döngüden önce yaz. Listenin ilk öğesiyle başlayabilirsin."
                                              if ad in ("en_büyük", "en_küçük") else "")], ad=ad)
                return
            self.tesh("TYD0129", yer, ad=ad, satir=satir)     # değer aşağıda tanımlı: sıra yanlış
            return
        for takma, d in self.b.alanlar:                       # karekök → matematik.karekök
            if d.python is None and ad in ALAN.ALANLAR.get(d.alan_adi, {}).get("uyeler", {}):
                self.tesh("TYD0201", yer, [f"{d.alan_adi} kitaplığında var: \"{takma}.{ad}\" yaz."],
                          [(_konum(yer), f"{takma}.{ad}", f"\"{takma}.{ad}\" yaz")], ad=ad)
                return
        if ad in ALAN.ALANLAR and yer is self.uye_nesnesi:     # matematik.karekök(9), kullan yazılmamış
            self.tesh("TYD0201", yer, [f"Bu bir kitaplığın adıysa programın başına şöyle yaz: kullan {ad}"],
                      [((1, 1, 1, 1), f"kullan {ad}\n", f"Başa \"kullan {ad}\" yaz")], ad=ad)
            return
        if self.bitisik_yazilmis(ad, yer, kapsam):
            return
        tur = self.tur_bul(kapsam.bul("bu") or "")            # türün komutunda: can → bu.can
        if tur is not None and ad in ("self", "this", "kendi", "kendisi", "ben"):
            self.tesh("TYD0201", yer, ["Türün komutunda nesnenin kendisine \"bu\" denir, ör. "
                                       f"bu.{next((a.ad for a in tur.alanlar), 'ad')}"],
                      [(_konum(yer), "bu", "\"bu\" yaz")], ad=ad)
            return
        if tur is not None:
            kendi = [a.ad for a in (*tur.alanlar, *tur.komutlar)]
            dogru = ad if ad in kendi else None if ad in ESANLAM or oner(ad, sorted(self.gorunen_adlar(kapsam))) \
                else oner(ad, kendi)
            if dogru:
                ne = "komutu" if any(k.ad == dogru for k in tur.komutlar) else "değeri"
                self.tesh("TYD0201", yer, [f"{tur.ad} türünün kendi \"{dogru}\" {ne} için şöyle yaz: bu.{dogru}"],
                          [(_konum(yer), f"bu.{dogru}", f"Şöyle yaz: bu.{dogru}")], ad=ad)
                return
        es, adaylar = ESANLAM.get(ad), self.gorunen_adlar(kapsam)
        if yer is not self.deyim_basi:            # değer yeri: yazdır, ver ... burada yazılamaz
            degerler = {"doğru", "yanlış", "yok"}
            es = es if es in YERLESIKLER or es in degerler else None
            adaylar -= set(ANAHTARLAR) - degerler
        else:
            adaylar -= {"ve", "veya"}             # deyim bunlarla başlamaz: ves sonuç → ver sonuç
        if es:
            self.tesh("TYD0152", yer, oneriler=[(_konum(yer), es, f"\"{es}\" yaz")], yazilan=ad, dogru=es)
            return
        oneri = oner(ad, sorted(adaylar))
        if oneri and id(yer) in self.yazi_yerleri and kapsam.islev is None and ad[0].isupper() \
                and self.b.tanim_satiri.get(oneri, 0) >= _konum(yer)[0]:
            oneri = None                          # ece = Öğrenci(Ece, 40): ece daha yok, "Ece" yazıdır
        iceren = None if oneri else iceren_ad(ad, sorted(adaylar - set(YERLESIKLER) - set(ANAHTARLAR)))
        if iceren:                                # kazanan / kazanan_isim: hangisi istendi, belli değil
            satir = self.b.tanim_satiri.get(iceren)
            notlar.append(f"Yukarıda \"{iceren}\" var{f' ({satir}. satır)' if satir else ''}; onu istediysen burada da {iceren} yaz."
                          + (f" Bir yazıysa çift tırnak içine al: \"{ad}\"" if id(yer) in self.yazi_yerleri else ""))
        elif oneri is None and id(yer) in self.yazi_yerleri:
            notlar.append(f"Bir yazıysa çift tırnak içine al: \"{ad}\".")
            oneriler.append((_konum(yer), f"\"{ad}\"", f"Şöyle yaz: \"{ad}\""))
        if oneri:
            satir = self.b.tanim_satiri.get(oneri)
            ek = f" ({satir}. satırda tanımladın)" if satir else ""
            notlar.append(f"\"{oneri}\" mu demek istedin?{ek}")
            oneriler.append((_konum(yer), oneri, f"\"{oneri}\" yaz"))
        self.tesh("TYD0201", yer, notlar, oneriler, ad=ad)
        self.benzer(ad, oneri)

    def yazdir_yerine(self, c, kapsam):
        """print("a", b) → yazdır "a", b"""
        if c.tur != "Cagri" or c.adli or c.hedef.tur != "Ad" or ESANLAM.get(c.hedef.ad) != "yazdır" \
                or c.hedef.ad in self.b.islevler or kapsam.bul(c.hedef.ad) is not None:
            return False
        ic = ", ".join("".join(b.on + b.metin for b in a.belirtecler()).strip() for a in c.argumanlar
                       if not (a.tur == "Ikili" and a.op == "=" and a.sol.tur == "Ad"
                               and a.sol.ad in ("end", "sep", "file", "flush"))) or '""'
        self.tesh("TYD0152", c.hedef, oneriler=[(_konum(c), f"yazdır {ic}", f"Şöyle yaz: yazdır {ic}")],
                  yazilan=c.hedef.ad, dogru="yazdır")
        return True

    def bitisik_yazilmis(self, ad, yer, kapsam):
        """yazdıralan → yazdır alan;  hesaplaalan = ... yazılmış, "alan" aranıyor."""
        adlar = self.gorunen_adlar(kapsam)
        if ad.startswith("kullan"):
            adlar = ALAN.ALANLAR
        if yer is self.deyim_basi:
            sozcukler = list(ANAHTARLAR)
        elif isinstance(yer, Dugum):
            sozcukler = ["değil"]                               # değer yeri
        else:
            sozcukler = ["eğer"] + list(AS.OGELER)              # penceredeki öğe adı
        for k in sozcukler:
            kalan = ad[len(k):]
            if ad.startswith(k) and len(k) > 2 and kalan in adlar:
                self.tesh("TYD0142", yer, oneriler=[(_konum(yer), f"{k} {kalan}", f"\"{k} {kalan}\" yaz")],
                          sol=k, sag=kalan)
                return True
        for k in ("hesapla", "sabit"):
            d = next((d for d in self.agac.deyimler if d.tur == "Atama" and d.hedef.tur == "Ad"
                      and d.hedef.ad == k + ad), None)
            if d is not None:
                self.tesh("TYD0142", d.hedef, oneriler=[(_konum(d.hedef), f"{k} {ad}", f"\"{k} {ad}\" yaz")],
                          sol=k, sag=ad)
                return True
        return False

    # --------------------------------------------------------------- ana
    def calistir(self):
        self.on_tara()
        self.yazi_yerlerini_bul()
        self.ascii_ipucu()
        self.govde(self.agac.deyimler, self.program, ust_duzey=True)
        self.hesapla_cember()
        self.girdi_ve_kitaplik_yerleri()
        self.zamanlayici_yerleri()
        self.oge_yerleri()
        if self.b.kopruler:                # eşzamansız köprü komutları: beklenemeyen yerler
            from .eszamansiz import coz as _eszamansiz
            self.t += _eszamansiz(self.agac, self.b).teshisler()
        # Pencere + kullan / yapay zekâ / Python kapısı: program sunucu kipinde çalışır
        # (mantık Python'da, oynatıcı yalnızca çizer); burada bir kısıt yoktur.
        oyun = [d for _a, d in self.b.alanlar if d.alan_adi in ALAN.OYUN_ALANLARI]
        if oyun:
            self.b.oyun = True
            for t in self.t:
                f = self.b.islevler.get("tıklanınca")
                if t.kod == "TYD0204" and f is not None and t.satir == f.ad_b.satir:      # komut tıklanınca(x, y):
                    olay = "nesneye_basılınca" if len(f.girdiler) == 1 else "ekrana_basılınca"
                    t.notlar = [f"Oyunda {olay.replace('_', ' ')} çalışan komutun adı {olay}."]
                    t.oneriler = [(_konum(f.ad_b), olay, f"Şöyle yaz: {olay}")]
            for _a, d in self.b.alanlar:
                if d.python is None and d.alan_adi in ALAN.OYUN_HAZIR_ALANLARI:
                    continue                    # dosya / tarih oyunda da çalışır (tyd_hazir.gd)
                if d.python is None and d.alan_adi in ("veritabanı", "internet"):
                    self.tesh("TYD0522", d.cocuklar[0], ad=d.alan_adi)   # dosya ile sakla
                    continue
                if d is not oyun[0] and (d.alan_adi not in ALAN.OYUN_ALANLARI) \
                        and not (d.python is None and d.alan_adi in ALAN.HER_YERDE_ALANLARI):
                    self.tesh("TYD0518", d.cocuklar[0])   # matematik oyunda da çalışır
            self.oyunda_olmayanlar()
            for t in self.agac.belirtecler():
                # Godot'ta tam sayı 64 bittir; öteki hedeflerde sınır yok
                if t.tur == SAYI and len(t.metin) > 18 and "." not in t.metin \
                        and int(t.metin.replace("_", "")) >= 2 ** 63:
                    self.tesh("TYD0528", t)
            for _ad, dosya, d in self.b.moduller:
                # TYD kitaplıkları ve oyunda karşılığı olan köprüler oyunla birleştirilir
                # (birlestir.py); yalnızca Python'la çalışanlar oyunda kullanılamaz.
                if dosya.lower().endswith(".tyd"):
                    continue
                if dosya.lower().endswith(".tydk") and id(d) not in self.b.kopru_dugumleri:
                    continue                    # köprü dosyası yanlış yazılmış: kendi hatası söylendi
                if id(d) in self.b.kopru_dugumleri:
                    k = self.b.kopruler[self.b.kopru_dugumleri[id(d)]]
                    if "godot" in k.hedefler or "tyd" in k.hedefler:
                        continue
                self.tesh("TYD0518", d.cocuklar[0])
            for d in self.b.pencereler:
                self.tesh("TYD0518", d.cocuklar[0])
            # dene / olmazsa oyunda da çalışır (gdscript_uretici: bekleyen hata durumu).
        if self.tam:
            self.tanim_yanlislari()
            self.akis = _Akis(self)
            self.akis.calistir()
            self.akistan_gelenler()
        if not any(t.onem == "hata" for t in self.t):
            self.supheliler()
        return self.b, self.t

    def yazi_yerlerini_bul(self):
        def gez(d):
            if not isinstance(d, Dugum):
                return
            yerler = {"Yazdir": lambda: d.degerler, "Atama": lambda: [d.deger], "Dondur": lambda: [d.deger],
                      "Pencere": lambda: [d.baslik],
                      "Oge": lambda: [d.deger] if AS.OGELER.get(d.ad, ("yazı",))[0] == "yazı" else [],
                      "Girdi": lambda: [d.varsayilan],
                      "Cagri": lambda: list(d.argumanlar) + [a for _ad, a in d.adli or ()],
                      "Sozluk": lambda: [x for cift in d.ciftler for x in cift],
                      "Ikili": lambda: [d.sol, d.sag] if d.op in ("+", "=", "<>") else []}.get(d.tur)
            for x in yerler() if yerler else ():
                if x is not None and x.tur == "Ad":
                    self.yazi_yerleri.add(id(x))
            for c in d.cocuklar:
                gez(c)
        gez(self.agac)

    def akistan_gelenler(self):
        """Akışta bulunan yanlışlar. Denetçinin zaten söylediği yer ve çaresi aynı girdi(...) olan öteki
        satırlar ikinci kez söylenmez."""
        yerler = {(t.kod, t.satir, t.sutun): t for t in self.t}
        soylenen, yeni = set(), []
        for t in self.akis.t:
            if t.onem != "hata":
                continue
            ayni = yerler.get((t.kod, t.satir, t.sutun))
            if ayni is None:
                yeni.append(t)
                continue
            if not ayni.notlar and not ayni.oneriler:            # yaş - 1: çaresini akış bilir
                ayni.notlar, ayni.oneriler = t.notlar, t.oneriler
            soylenen |= self.akis.nedenler.get((t.satir, t.sutun), set())
        for t in yeni:
            neden = self.akis.nedenler.get((t.satir, t.sutun)) if t.kod == "TYD0301" else None
            if neden and neden <= soylenen or any(
                    x.onem == "hata" and x.satir == t.satir and x.sutun < t.bitis_sutun and t.sutun < x.bitis_sutun
                    for x in self.t):
                continue
            soylenen |= neden or set()
            self.t.append(t)

    def supheliler(self):
        """Program doğru yazılmış ama büyük olasılıkla istenen bu değil (bilgi olarak söylenir)."""
        soylenen = set()
        for t in self.akis.t if self.akis is not None else ():
            # Aynı satırda aynı neden, aynı girdi(...) için her satırda aynı çare: bir kez söylenir.
            anahtarlar = {(t.kod, t.satir)} | {(t.kod, o[0], o[1]) for o in t.oneriler}
            if t.onem == "bilgi" and not anahtarlar & soylenen:
                self.t.append(t)
            soylenen |= anahtarlar
        self.harf_farki()
        self.eger_icinde_tanim()
        self.cevapsiz_komut()
        self.virgullu_sayi()
        self.carpisinca_3b()
        self.yanlis_olay_adi()
        self.bu_unutulmus()
        self.parantezsiz_tur()
        sessiz.bak(self)
        self.etkisiz_ayarlar()
        self.cizerken_calisanlar()
        self.hesaplanani_degistirenler()
        self.pencerede_bekleme()

    def carpisinca_3b(self):
        """3D oyun nesneleri fiziksizdir: çarpışınca komutunu 2D oyun çağırır."""
        f = self.b.islevler.get("çarpışınca")
        if f is not None and {d.alan_adi for _a, d in self.b.alanlar} & {"oyun", "oyun3b"} == {"oyun3b"} \
                and not any(x.tur == "Ad" and x.ad == f.ad for x in _alt_dugumler(self.agac)):
            self.tesh("TYD0914", f.ad_b)

    def bu_unutulmus(self):
        """Türün komutunda can = 0: komutun içinde kalan yeni bir değer yapar, nesnenin canı değişmez."""
        for tur in self.b.turler.values():
            alanlar = {a.ad for a in tur.alanlar}
            for k in tur.komutlar:
                dugumler = list(_alt_dugumler(k.govde))
                hedefler = {id(d.hedef) for d in dugumler if d.tur == "Atama"}
                okunan = {d.ad for d in dugumler if d.tur == "Ad" and id(d) not in hedefler}
                for d in dugumler:
                    if d.tur != "Atama" or d.hedef.tur != "Ad":
                        continue
                    ad = d.hedef.ad
                    if ad in alanlar - okunan - {g.ad for g in k.girdiler} and ad not in self.b.program_degerleri:
                        self.tesh("TYD0919", d.hedef, (), [(_konum(d.hedef), f"bu.{ad}", f"Şöyle yaz: bu.{ad}")],
                                  ad=ad, tur=tur.ad, deger=metne_dok(d.deger).strip())

    def yanlis_olay_adi(self):
        """Oyun, olay komutlarını adıyla tanır; komut her_karee(süre) hiç çağrılmaz. Olayla aynı sayıda girdisi
        olan ve programda hiç kullanılmayan komutların adına bakılır."""
        if not {d.alan_adi for _a, d in self.b.alanlar} & set(ALAN.OYUN_ALANLARI):
            return
        dugumler = list(_alt_dugumler(self.agac))
        gecen = {x.ad for x in dugumler if x.tur == "Ad"}
        # En üstte oyuna bir şey koymayan dosya başka oyunun kitaplığı olabilir: güncelle(süre)'yi o çağırır.
        oyunlar = {ad for ad, d in self.b.alanlar if d.alan_adi in ALAN.OYUN_ALANLARI}
        ana = any(x.tur == "Uye" and x.nesne.tur == "Ad" and x.nesne.ad in oyunlar
                  for d in self.agac.deyimler if d.tur not in ("Islev", "TurTanim") for x in _alt_dugumler(d))
        for f in list(self.b.islevler.values()):
            if f.ad in ALAN.OYUN_OLAYLARI:
                n, verilen = ALAN.OYUN_OLAYLARI[f.ad], len(f.girdiler)
                if sum(g.varsayilan is None for g in f.girdiler) > n:
                    self.tesh("TYD0320", f.ad_b, ad=f.ad, n=n, verilen=verilen,
                              dogru=f"komut {f.ad}({', '.join(g.ad for g in f.girdiler[:n])}):")
                continue
            if f.ad in gecen:
                continue
            uygun = [o for o, n in ALAN.OYUN_OLAYLARI.items() if n == len(f.girdiler) and o not in self.b.islevler]
            sade = ascii_katla(f.ad).replace("_", "")
            if ana and sade in ALAN.BASMA_ESANLAM and len(f.girdiler) <= 2:      # tıklanınca(x, y)
                dogru = "nesneye_basılınca" if len(f.girdiler) == 1 else "ekrana_basılınca"
                if dogru not in self.b.islevler:
                    self.tesh("TYD0918", f.ad_b, (), [(_konum(f.ad_b), dogru, f"Şöyle yaz: {dogru}")], ad=f.ad, dogru=dogru)
                continue
            dogru = (ALAN.OLAY_ESANLAM.get(sade) if ana else None) or oner(f.ad, uygun) \
                or next((o for o in uygun if ascii_katla(o).replace("_", "") == sade), None)
            if dogru in uygun:
                self.tesh("TYD0918", f.ad_b, (), [(_konum(f.ad_b), dogru, f"Şöyle yaz: {dogru}")], ad=f.ad, dogru=dogru)

    def etkisiz_ayarlar(self):
        """cizici.dart: dikey yalnızca satırda, genişle yalnızca satırın doğrudan içinde, koyu yalnızca rahat
        temada işe yarar."""
        def gez(ogeler, satirda):
            for d in ogeler:
                if d.tur == "Oge":
                    for a in d.ayarlar:
                        if a.deger is not None and a.deger.tur == "Sabit" and not a.deger.deger:
                            continue                       # genişle yanlış
                        if a.ad == "dikey" and d.ad in ("sütun", "kutu"):
                            self.tesh("TYD0917", a.ad_b, ad="dikey", neden=f"{d.ad} öğeleri zaten üst üste dizer. dikey, "
                                      "yan yana dizen satır içindir.")
                        elif a.ad == "genişle" and satirda is False:
                            self.tesh("TYD0917", a.ad_b, ad="genişle", neden="yalnızca bir satırın hemen içindeki öğeyi "
                                      "genişletir. Boyunu kendin vermek için: genişlik 300")
                    if d.govde is not None:
                        gez(d.govde.deyimler, d.ad == "satır")
                elif d.tur == "EkranEger":
                    for _k, g in d.kollar:
                        gez(g.deyimler, satirda)
                elif d.tur in ("EkranHer", "EkranTekrar"):
                    gez(d.govde.deyimler, satirda)
                elif d.tur == "OgeCagri" and d.govde is not None:
                    gez(d.govde.deyimler, None)            # içerik'in satırda olup olmadığı burada bilinmez

        for d in self.agac.deyimler:
            if d.tur == "Pencere":
                gez(d.govde.deyimler, False)
            elif d.tur == "OgeTanim":
                gez(d.govde.deyimler, None)
            elif d.tur == "Tema" and d.ad == "canlı":
                for a in d.ayarlar:
                    if a.ad == "koyu" and (a.deger is None or a.deger.tur != "Sabit" or a.deger.deger):
                        self.tesh("TYD0917", a.ad_b, ad="koyu", neden="canlı temanın rengi değişmez. Koyu ekran için "
                                  "şöyle yaz: tema rahat ile koyu")

    def cagrilan_komutlar(self, d):
        """[(çağrı düğümü, komutun tanımı)]: d'nin içinde adıyla çağrılan kendi komutların."""
        return [(c, self.b.islevler[c.hedef.ad]) for c in _alt_dugumler(d) if c.tur == "Cagri"
                and c.hedef.tur == "Ad" and c.hedef.ad in self.b.islevler]

    def biriken_deger(self, f, gorulen) -> Optional[str]:
        """Her çağrıldığında değişen program değeri (n = n + 1). Komut önce sıfırlıyorsa (t = 0) sonuç hep
        aynıdır, ad = ad.kırp() da öyle; eğer'in içindeki değişiklik yalnızca bir kez olabilir: sayılmazlar."""
        gorulen.add(id(f))
        sifirlanan = set()

        def okuyor(d, ad):
            return any(x.tur == "Ikili" and x.op in ("+", "-", "*", "/") and any(
                y.tur == "Ad" and y.ad == ad for y in (x.sol, x.sag)) for x in _alt_dugumler(d))
        for d in f.govde.deyimler:
            if d.tur == "Eger":
                continue
            for x in _alt_dugumler(d):
                if x.tur == "Atama" and x.hedef.tur == "Ad" and x.hedef.ad not in sifirlanan \
                        and x.hedef.ad in self.b.islev_globalleri.get(id(f), ()) and okuyor(x.deger, x.hedef.ad):
                    return x.hedef.ad
                if x.tur == "Cagri" and x.hedef.tur == "Uye" and x.hedef.ad in ("ekle", "ekle_başa", "çıkar") \
                        and x.hedef.nesne.tur == "Ad":                          # l.ekle(1): her seferinde büyür
                    ad = x.hedef.nesne.ad
                    if ad in self.b.program_degerleri and ad not in sifirlanan \
                            and not any(g.ad == ad for g in f.girdiler) \
                            and not any(h.tur == "Her" and h.degisken == ad for h in _alt_dugumler(f.govde)):
                        return ad
            if d.tur == "Atama" and d.hedef.tur == "Ad":
                sifirlanan.add(d.hedef.ad)
            for _c, g in self.cagrilan_komutlar(d):
                ad = self.biriken_deger(g, gorulen) if id(g) not in gorulen else None
                if ad is not None and ad not in sifirlanan:
                    return ad
        return None

    def hesaplanani_degistirenler(self):
        """hesapla l = liste(a, 2); l.ekle(5): l her bakışta yeniden kurulur, eklenen kaybolur. Var olan
        listeyi gösteren (hesapla l = kasa.liste) değerlerde değişiklik kalır; onlara bir şey denmez."""
        def yeni_kurulan(v):
            while v.tur == "Paren":
                v = v.ic
            if v.tur == "Cagri":
                h = v.hedef
                return h.tur == "Ad" and (h.ad in ("liste", "sözlük", "aralık") or h.ad in self.b.turler) \
                    or h.tur == "Uye" and (h.ad in ("süz", "dönüştür") or turu(v) is not None)
            return v.tur == "Sozluk" or v.tur == "Ikili" and v.op == "+"

        def turu(v):
            """hesapla n = Sayaç(1), hesapla n = kt.Sayaç(1): türün tanımı"""
            while v.tur == "Paren":
                v = v.ic
            return self.tur_bul(metne_dok(v.hedef).strip()) if v.tur == "Cagri" else None

        def nesneyi_degistirir(tur, komut, gorulen=()):
            """Komut yalnızca nesnenin kendi değerini mi değiştiriyor (bu.n = bu.n + 1)? Ekrana yazan ya da cevap
            veren komut bir işe yarıyor olabilir."""
            k = next((k for k in tur.komutlar if k.ad == komut), None)
            if k is None or komut in gorulen:
                return False
            dugumler = list(_alt_dugumler(k.govde))
            if any(x.tur in ("Yazdir", "Hata") or x.tur == "Dondur" and x.deger is not None or x.tur == "Cagri" and not (
                    x.hedef.tur == "Ad" and x.hedef.ad in _SAF_KOMUTLAR - set(self.b.islevler)
                    or x.hedef.tur == "Uye" and metne_dok(x.hedef.nesne).strip() == "bu"
                    and nesneyi_degistirir(tur, x.hedef.ad, gorulen + (komut,))) for x in dugumler):
                return False
            hedefler = [x.hedef for x in dugumler if x.tur == "Atama"]
            return all(h.tur == "Uye" and metne_dok(h.nesne).strip() == "bu" or h.tur == "Ad"
                       and h.ad not in self.b.program_degerleri for h in hedefler) and (
                any(h.tur == "Uye" for h in hedefler) or any(x.tur == "Cagri" and x.hedef.tur == "Uye" for x in dugumler))

        adlar = {ad for ad, v in self.b.hesaplananlar.items() if yeni_kurulan(v)}
        turler = {ad: turu(self.b.hesaplananlar[ad]) for ad in adlar}

        def gez(d, yerel):
            if d.tur == "Islev":
                yerel = yerel | {g.ad for g in d.girdiler}
            elif d.tur in ("Her", "EkranHer"):
                yerel = yerel | {d.degisken}
            u = d.hedef if d.tur in ("Atama", "Cagri") else None
            tur = turler.get(u.nesne.ad) if u is not None and u.tur == "Uye" and u.nesne.tur == "Ad" else None
            if u is not None and u.tur == "Uye" and u.nesne.tur == "Ad" and u.nesne.ad in adlar - yerel \
                    and (d.tur == "Atama" or tur is None and u.ad in ("ekle", "ekle_başa", "çıkar", "koy", "sırala", "ters")
                         or tur is not None and nesneyi_degistirir(tur, u.ad)):
                self.tesh("TYD0934", u, ad=u.nesne.ad)
            for c in d.cocuklar:
                if isinstance(c, Dugum):
                    gez(c, yerel)
        for d in self.agac.deyimler if adlar else ():
            gez(d, frozenset())

    def cizerken_calisanlar(self):
        """yazı "{say()}": ekran her yenilendiğinde çağrılan komut program değerini değiştirmemeli."""
        def cizim(d):
            if d.tur in ("Olay", "Zamanlayici"):
                return
            if d.tur == "Cagri":
                yield d
            for c in d.parcalar if d.tur == "Bicimli" else d.cocuklar:
                if isinstance(c, Dugum):
                    yield from cizim(c)

        for d in self.agac.deyimler if self.b.islevler else ():
            if d.tur == "Hesapla":
                neden = f"\"{d.ad}\" değerine her bakıldığında"
                cozum = "Bir kez hesaplansın istiyorsan baştaki hesapla sözcüğünü sil."
            elif self.b.pencereler and d.tur in ("Pencere", "OgeTanim"):
                neden, cozum = "ekran her yenilendiğinde", "Değişikliği düğmenin tıklanınca: bloğunda yap."
            else:
                continue
            satirlar = set()
            for c in cizim(d):
                f = self.b.islevler.get(c.hedef.ad) if c.hedef.tur == "Ad" else None
                ad = self.biriken_deger(f, set()) if f is not None else None
                if ad is not None and c.ilk().satir not in satirlar:
                    satirlar.add(c.ilk().satir)
                    self.tesh("TYD0916", c, ad=f.ad, ne_zaman=neden, deger=ad, cozum=cozum)

    def pencerede_bekleme(self):
        """tarih.bekle bir olayda (ya da olayın çağırdığı komutta) çalışırsa düğmeler ve ekran bekler."""
        tarih = {ad for ad, d in self.b.alanlar if d.python is None and d.alan_adi == "tarih"}
        if not tarih or not self.b.pencereler:
            return
        gorulen, sira = set(), [d for d in self.agac.deyimler if d.tur in ("Pencere", "OgeTanim")]
        while sira:
            d = sira.pop()
            if id(d) in gorulen:
                continue
            gorulen.add(id(d))
            sira += [f for _c, f in self.cagrilan_komutlar(d)]
            for c in _alt_dugumler(d):
                if c.tur == "Cagri" and c.hedef.tur == "Uye" and c.hedef.ad == "bekle" \
                        and c.hedef.nesne.tur == "Ad" and c.hedef.nesne.ad in tarih:
                    sure = metne_dok(c.argumanlar[0]).strip() if c.argumanlar else "2"
                    self.tesh("TYD0915", c, ad=metne_dok(c.hedef).strip(), sure=sure)

    def virgullu_sayi(self):
        """yazdır 3,5: iki sayı yazılır (3 5)."""
        def gez(d):
            if not isinstance(d, Dugum):
                return
            if d.tur == "Yazdir":
                bulunan = self.bitisik_sayilar(d.degerler)
                if len(bulunan) == 1:
                    self.tesh("TYD0909", bulunan[0][0], dogru=bulunan[0][1])
            for c in d.cocuklar:
                gez(c)
        gez(self.agac)

    @staticmethod
    def bitisik_sayilar(degerler):
        """1,5 gibi arasında boşluk olmadan virgülle yazılmış iki tam sayı: [(yer, "1.5")]"""
        r = []
        for a, b in zip(degerler, degerler[1:]):
            x, y = a.son(), b.ilk()
            if a.tur in ("Sayi", "Tekli") and b.tur == "Sayi" and x.metin.isdigit() and y.metin.isdigit() \
                    and (x.satir, x.sutun + len(x.metin) + 1) == (y.satir, y.sutun):
                r.append(((x.satir, x.sutun, y.satir, y.sutun + len(y.metin)), f"{x.metin}.{y.metin}"))
        return r

    def eksik_girdiler(self, d, eksik) -> List[str]:
        """topla(3): "b" girdisi eksik; l.koy(1): hazır komutta girdinin ne olduğu söylenir."""
        n, metin = len(d.argumanlar), metne_dok(d.hedef).strip()
        if eksik is None and not d.adli:
            tablo = GIRDI_ADLARI.get(d.hedef.ad, ())
            eksik = list(tablo[n:]) if not (d.hedef.tur == "Ad" and d.hedef.ad in self.b.islevler) else None
        if not eksik:
            return []
        verilen = [metne_dok(a).strip() for a in d.argumanlar]
        return [f"Eksik olan: {', '.join(eksik)}. Şöyle yazılır: {metin}({', '.join(verilen + list(eksik))})"]

    def girdi_sayisi(self, d, fazla, eksik=None, **degerler):
        """TYD0303; bir girdi fazlaysa ve 1,5 yazılmışsa asıl neden ondalık virgüldür."""
        # liste.ekle(4,5) iki sayı olabilir; oyun.küp(-1,5, 0.5, 0) başka ondalık sayı da var
        ondalik = d.hedef.tur == "Ad" or any(b.tur == SAYI and "." in b.metin for b in d.belirtecler())
        bulunan = self.bitisik_sayilar(d.argumanlar) if fazla == 1 and ondalik else []
        if len(bulunan) == 1 and re.fullmatch(r"\d+\.(\d?[1-9])", bulunan[0][1]):   # kare(100,200, 50) değil
            yer, dogru = bulunan[0]
            self.tesh("TYD0166", yer, notlar=[ileti("TYD0303", **degerler)], oneriler=[(yer, dogru, f"{dogru} yaz")], dogru=dogru)
            return
        yeni, ad, n = None, d.hedef.ad if d.hedef.tur == "Ad" else None, len(d.argumanlar)
        if ad in YERLESIKLER and ad not in self.b.islevler and not d.adli:
            v = [metne_dok(a).strip() for a in d.argumanlar]
            yeni = f"rastgele(1, {v[0]})" if ad == "rastgele" and n == 1 and not v[0].startswith("liste(") else \
                f"{ad}(liste({', '.join(v)}))" if ad in ("toplam", "uzunluk") and n > 1 else \
                f"aralık({v[0]}, {v[1]}, adım: {v[2]})" if ad == "aralık" and n == 3 else None
        self.tesh("TYD0303", d, [f"Şöyle yaz: {yeni}"] if yeni else self.eksik_girdiler(d, eksik) if fazla <= 0 else (),
                  [(_konum(d), yeni, f"Şöyle yaz: {yeni}")] if yeni else (), **degerler)

    def yazi_girdisi(self, d, adli, izinli) -> bool:
        """oyun.yazı(Puan: 0, 16, 12): adlı girdi sanılan ilk parça tırnağı unutulmuş yazıdır."""
        if not adli or adli[0][0].metin in (izinli or ()) or not adli[0][0].metin[0].isupper() \
                or d.argumanlar and _konum(d.argumanlar[0])[:2] < _konum(adli[0][0])[:2]:
            return False
        ab, a = adli[0]
        if kucuk(ab.metin) in map(kucuk, izinli or ()) or oner(ab.metin, sorted(izinli or ())):
            return False                          # oyun.yazı(Boyut: 9): girdinin adı yanlış yazılmış
        yer = _konum(ab)[:2] + _konum(a)[2:]
        deger = metne_dok(a).strip()
        k = self.cagri_kapsami
        adlar = set() if k is None else self.gorunen_adlar(k) - set(ANAHTARLAR) - set(self.b.islevler) - set(self.b.turler)
        benzeri = oner(a.ad, sorted(adlar - set(YERLESIKLER))) if a.tur == "Ad" and a.ad[0].islower() \
            and a.ad not in adlar else None
        if benzeri and self.dugme(a, a.ad, benzeri):
            deger = "{" + benzeri + "}"           # oyun.yazı(Puan: pun)
        elif self.adi_gecer(a, *adlar):
            deger = "{" + deger + "}"             # oyun.yazı(Puan: puan) → "Puan: {puan}"
        ic = f"{ab.metin}: {deger}"
        if '"' in ic or yer[0] != yer[2]:
            return False
        self.tesh("TYD0153", yer, oneriler=[(yer, f'"{ic}"', f'Şöyle yaz: "{ic}"')], icerik=ic)
        return True

    def harf_farki(self):
        """Sayı = sayı * 3: yalnızca büyük/küçük harfi farklı, hiç okunmayan ikinci bir ad."""
        ilk, okunan = {}, set()
        atamalar = []

        def gez(d, islev=None):
            if not isinstance(d, Dugum):
                return
            if d.tur == "Islev":
                islev = id(d)
            if d.tur == "Atama" and d.hedef.tur == "Ad":
                yer = None if d.hedef.ad in self.b.program_degerleri else islev
                atamalar.append((d.hedef, d.alan.get("sabit"), yer))
                gez(d.deger, islev)
                return
            if d.tur == "Ad":
                okunan.add(d.ad)
            if d.tur == "Bicimli":
                for p in d.parcalar:
                    gez(p, islev)
            for c in d.cocuklar:
                gez(c, islev)
        gez(self.agac)
        for h, sabit, yer in atamalar:            # iki ayrı komutun kendi değerleri karşılaştırılmaz
            es = ilk.get((None, kucuk(h.ad))) or ilk.setdefault((yer, kucuk(h.ad)), h)
            if es.ad != h.ad and h.ad not in okunan and not sabit:
                self.tesh("TYD0906", h, [f"\"{es.ad}\" mı demek istedin?"],
                          [(_konum(h), es.ad, f"\"{es.ad}\" yaz")], ad=h.ad, diger=es.ad, satir=es.b.satir)
                return

    def eger_icinde_tanim(self):
        """En üstte bir değer yalnızca değilse'siz bir eğer'in içinde oluşuyor, sonra eğer'in dışında
        kullanılıyor: koşul yanlışsa program orada durur."""
        kesin: Set[str] = set(self.b.sabitler)
        belki: Dict[str, int] = {}

        def atananlar(deyimler):
            r = set()
            for d in deyimler:
                if d.tur == "Atama" and d.hedef.tur == "Ad":
                    r.add(d.hedef.ad)
                elif d.tur == "Eger":
                    kollar = [atananlar(g.deyimler) for _k, g in d.kollar]
                    r |= set.intersection(*kollar) if d.kollar[-1][0] is None else set()
                elif d.tur in ("Tekrar", "Her", "Iken"):
                    r |= atananlar(d.govde.deyimler) | ({d.degisken} if d.tur == "Her" else set())
                elif d.tur == "Dene":
                    r |= atananlar(d.govde.deyimler) | atananlar(d.hata_govde.deyimler)
            return r

        def okunan(d):
            if not isinstance(d, Dugum):
                return
            if d.tur == "Ad":
                yield d
            if d.tur == "Ikili" and d.op in ("ve", "veya"):
                yield from okunan(d.sol)          # sağdakine her zaman bakılmaz
                return
            for c in d.parcalar if d.tur == "Bicimli" else d.cocuklar:
                yield from okunan(c)

        def yazan(d, ad):
            if not isinstance(d, Dugum):
                return 0
            return ((d.tur == "Atama" and d.hedef.tur == "Ad" and d.hedef.ad == ad)
                    + (d.tur == "Her" and d.degisken == ad) + sum(yazan(c, ad) for c in d.cocuklar))

        for d in self.agac.deyimler:
            kosulsuz = {"Atama": lambda: [d.deger], "Yazdir": lambda: d.degerler,
                        "IfadeDeyim": lambda: [d.ifade], "Eger": lambda: [d.kollar[0][0]],
                        "Iken": lambda: [d.kosul], "Her": lambda: [d.liste],
                        "Tekrar": lambda: [d.sayi]}.get(d.tur)
            for x in kosulsuz() if kosulsuz else ():
                for a in okunan(x):
                    if a.ad in belki and a.ad not in kesin:
                        self.tesh("TYD0907", a, ad=a.ad, satir=belki.pop(a.ad))
            kesin |= atananlar([d])
            if d.tur == "Eger" and d.kollar[-1][0] is not None:
                for _k, g in d.kollar:
                    for ad in atananlar(g.deyimler) - kesin:
                        if yazan(self.agac, ad) == yazan(d, ad):     # başka yerde de atanıyorsa susulur
                            belki.setdefault(ad, d.ilk().satir)

    def cevapsiz_komut(self):
        """yazdır selamla("Ali"): komutun içinde hiç ver yoksa "yok" yazılır."""
        def ver_var(d):
            return isinstance(d, Dugum) and (d.tur == "Dondur" or any(ver_var(c) for c in d.cocuklar))
        komutlar = dict(self.b.islevler)
        for t in self.b.turler.values():
            for k in t.komutlar:
                if not any(k.ad in y for y in list(YONTEMLER.values()) + list(ALAN.TURLER.values())) \
                        and ("." + k.ad not in komutlar or ver_var(k.govde)):
                    komutlar["." + k.ad] = k      # aynı adlı komutlardan biri cevap veriyorsa susulur
        kitapliklar = {ad for ad, *_ in list(self.b.alanlar) + list(self.b.moduller)}

        def gez(d, golge=frozenset()):
            if not isinstance(d, Dugum):
                return
            if d.tur == "Islev":
                golge = {g.ad for g in d.girdiler}
            for x in {"Yazdir": lambda: d.degerler, "Atama": lambda: [d.deger]}.get(d.tur, lambda: ())():
                if x.tur == "Cagri" and x.hedef.tur in ("Ad", "Uye"):
                    ad = x.hedef.ad if x.hedef.tur == "Ad" else "." + x.hedef.ad
                    if ad in golge or x.hedef.tur == "Uye" and x.hedef.nesne.tur == "Ad" \
                            and x.hedef.nesne.ad in kitapliklar:
                        continue
                    k = komutlar.get(ad)
                    if k is not None and not ver_var(k.govde):
                        self.tesh("TYD0908", x, ad=k.ad)
            for c in d.cocuklar:
                gez(c, golge)
        gez(self.agac)

    def oyunda_olmayanlar(self):
        """Oyunda tarih.bekle (oyunu dondurur) ve dosya.klasör_yap (dosyalar oyunun kayıt
        klasöründe durur) yoktur."""
        yasak = {}
        for ad, d in self.b.alanlar:
            if d.python is None and d.alan_adi == "tarih":
                yasak[(ad, "bekle")] = "TYD0523"
            elif d.python is None and d.alan_adi == "dosya":
                yasak[(ad, "klasör_yap")] = "TYD0524"
        if not yasak:
            return

        def gez(d):
            if not isinstance(d, Dugum):
                return
            if d.tur == "Uye" and d.nesne.tur == "Ad" and (d.nesne.ad, d.ad) in yasak:
                self.tesh(yasak[(d.nesne.ad, d.ad)], d.ad_b, ad=f"{d.nesne.ad}.{d.ad}")
            for c in d.cocuklar:
                gez(c)
        gez(self.agac)

    def ascii_ipucu(self):
        for b in self.agac.belirtecler():
            if b.tur == ANAHTAR and b.metin != b.deger:
                self.tesh("TYD0901", b, yazilan=b.metin, dogru=b.deger)
                return

    def govde(self, deyimler, kapsam, ust_duzey=False):
        for d in deyimler:
            if ust_duzey:
                # Programın en üstünde hemen çalışan deyimler (komut, pencere ... değil):
                # bunlar daha aşağıda tanımlanan bir komutu ya da türü kullanamaz.
                self.ust_satir = d.ilk().satir if d.tur in (
                    "Atama", "Yazdir", "IfadeDeyim", "Eger", "Tekrar", "Her", "Iken", "Dene") else None
                self.ust_deyim = d
            self.deyim(d, kapsam, ust_duzey)
            if ust_duzey and id(d) not in self.disarida:
                self.ust_onceki = d
        if ust_duzey:
            self.ust_satir = None

    def deyim(self, d: Dugum, kapsam: _Kapsam, ust_duzey: bool):
        tur = d.tur
        if tur == "Hata":
            return
        if tur == "Atama":
            if d.alan.get("sabit") and (not ust_duzey or kapsam.islev is not None):
                self.tesh("TYD0126", d.cocuklar[0])
            self.atama(d, kapsam)
        elif tur == "Hesapla":
            if not ust_duzey or kapsam.islev is not None:
                self.tesh("TYD0404", d.cocuklar[0])
            if self.ad_kontrol(d.ad, d.ad_b):
                self.hesapla_ici = d.ad
                self.hesapla_bagimlilik[d.ad] = set()
                tip = self.ifade(d.deger, kapsam)
                self.hesapla_ici = None
                self.program.turler[d.ad] = tip
        elif tur == "Yazdir":
            for x in d.degerler:
                self.ifade(x, kapsam)
        elif tur == "Dondur":
            if kapsam.islev is None and not self.disarida_kalmis("ver", kapsam):
                self.tesh("TYD0203", d.cocuklar[0], ad="ver")
            tip = self.ifade(d.deger, kapsam) if d.deger is not None else "yok"
            beklenen = kapsam.islev.alan.get("donus") if kapsam.islev is not None else None
            if beklenen and beklenen in TURLER and beklenen != H and tip != H and tip != beklenen:
                self.tesh("TYD0304", d.deger or d.cocuklar[0], beklenen=beklenen, verilen=tip)
        elif tur in ("Dur", "Sonraki"):
            if self.dongu == 0:
                self.tesh("TYD0208", d.cocuklar[0], ad=d.cocuklar[0].deger)
        elif tur == "Kullan":
            self.kullan(d, kapsam)
        elif tur == "KullanAlan":
            self.kullan_alan(d)
        elif tur == "IfadeDeyim":
            ilk = d.ifade
            while ilk is not None and ilk.tur in ("Cagri", "Uye", "Ikili"):    # yazdırad + "!" → yazdırad
                ilk = {"Cagri": lambda: ilk.hedef, "Uye": lambda: ilk.nesne, "Ikili": lambda: ilk.sol}[ilk.tur]()
            self.deyim_basi = ilk
            self.tek_cagri = d.ifade if d.ifade.tur == "Cagri" else None
            if not self.yazdir_yerine(d.ifade, kapsam):
                self.ifade(d.ifade, kapsam)
        elif tur == "Eger":
            for kosul, govde in d.kollar:
                if kosul is not None:
                    self.kosul(kosul, kapsam)
                self.govde(govde.deyimler, kapsam)
        elif tur == "Tekrar":
            tip = self.ifade(d.sayi, kapsam)
            if tip not in ("sayı", H):
                self.tesh("TYD0307", d.sayi, tur=tip)
            self.dongu_govde(d.govde, kapsam)
        elif tur == "Her":
            self.gezilir_mi(d.liste, self.ifade(d.liste, kapsam))
            if self.sabit_mi(d.degisken, kapsam):
                self.tesh("TYD0125", d.degisken_b, ad=d.degisken)
            elif d.degisken in self.b.hesaplananlar and kapsam.islev is None:
                self.tesh("TYD0401", d.degisken_b, ad=d.degisken)
            elif self.ad_kontrol(d.degisken, d.degisken_b):
                ogeler = self.oge_turleri(d.liste, kapsam)
                self.tanimla(d.degisken, ogeler[0] if ogeler else H, kapsam)
            self.dongu_govde(d.govde, kapsam)
        elif tur == "Iken":
            self.kosul(d.kosul, kapsam)
            self.dongu_govde(d.govde, kapsam)
        elif tur == "Islev":
            self.islev(d)
        elif tur == "TurTanim":
            if not ust_duzey or kapsam.islev is not None:
                self.tesh("TYD0120", d.cocuklar[0])
                return
            self.tur_tanimi(d)
        elif tur == "Test":
            if not ust_duzey or kapsam.islev is not None:
                self.tesh("TYD0130", d.cocuklar[0])
                return
            k = _Kapsam(self.program, d)
            self.govde(d.govde.deyimler, k)
        elif tur == "Dogrula":
            self.kosul(d.kosul, kapsam)
        elif tur == "Zamanlayici":              # pencerenin dışında: yeri zamanlayici_yerleri söyler
            self.zamanlayici(d, kapsam)
        elif tur == "Dene":
            self.dene_ici += 1
            self.govde(d.govde.deyimler, kapsam)
            self.dene_ici -= 1
            k = _Kapsam(kapsam, kapsam.islev, gecici=True)
            k.turler["hata"] = "yazı"
            self.govde(d.hata_govde.deyimler, k)
        elif tur == "OgeTanim":
            if not ust_duzey or kapsam.islev is not None:
                self.tesh("TYD0509", d.cocuklar[0], ad="öğe")
                return
            k = _Kapsam(self.program, d)
            for g in d.girdiler:
                if g.varsayilan is not None:
                    self.ifade(g.varsayilan, self.program)
                if self.ad_kontrol(g.ad, g.ad_b):
                    k.turler[g.ad] = H
            self.oge_ici += 1
            self.ekran(d.govde.deyimler, k, None)
            self.oge_ici -= 1
        elif tur in ("Tema", "Stil", "Pencere"):
            if not ust_duzey or kapsam.islev is not None:
                self.tesh("TYD0509", d.cocuklar[0], ad=d.cocuklar[0].deger)
                return
            if tur == "Tema":
                if d.ad not in AS.TEMALAR:
                    o = oner(d.ad, list(AS.TEMALAR))
                    self.tesh("TYD0512", d.ad_b, oneriler=[(_konum(d.ad_b), o, f"\"{o}\" yaz")]
                              if o else (), ad=d.ad)
                self.ayarlar(d.ayarlar, AS.TEMA_AYARLARI, "tema", kapsam)
            elif tur == "Stil":
                self.ayarlar(d.ayarlar, {a: t for v in AS.OGELER.values() for a, t in v[2].items()
                                         if t not in AS.STILSIZ_TURLER}, "stil", kapsam)
            else:
                self.b.pencereler.append(d)
                if len(self.b.pencereler) > 1:
                    self.tesh("TYD0508", d.cocuklar[0])
                k = _Kapsam(self.program, d)
                if d.baslik is not None:
                    self.ifade(d.baslik, k)
                self.ayarlar(d.ayarlar, AS.PENCERE_AYARLARI, "pencere", k)
                self.ekran(d.govde.deyimler, k, None)

    # --------------------------------------------------------------- ekran
    def ekran(self, ogeler, kapsam, ust):
        olaylar = {}
        for d in ogeler:
            t = d.tur
            if t == "Olay" and olaylar.setdefault(d.ad, d) is not d:
                self.tesh("TYD0526", d.ad_b, ad=d.ad, satir=olaylar[d.ad].ad_b.satir)
                continue
            if t == "Oge":
                self.oge(d, kapsam)
            elif t == "Olay":
                if ust is None or ust.ad not in AS.OGELER:
                    if ust is None:
                        self.tesh("TYD0510", d.ad_b, olay=d.ad)
                    continue
                izinli = AS.OGELER[ust.ad][3]
                if d.ad not in izinli:
                    self.tesh("TYD0506", d.ad_b, oge=ust.ad, olay=d.ad,
                              liste=", ".join(izinli) or "hiçbir olay")
                k = _Kapsam(kapsam, d)
                eski, self.dongu = self.dongu, 0
                self.govde(d.govde.deyimler, k)
                self.dongu = eski
            elif t == "OgeCagri":
                tanim = self.b.ogeler.get(d.ad)
                if tanim is None and self.kitapliktan_mi(d.ad):
                    # kit.Kart(...): öğe kullan ile gelen TYD kitaplığında (orada denetlenir)
                    for a in d.cagri.argumanlar:
                        self.ifade(a, kapsam)
                    for _ab, a in (d.cagri.adli or []):
                        self.ifade(a, kapsam)
                elif tanim is None:
                    o = oner(d.ad, list(self.b.ogeler)) or AS.oge_esanlami(d.ad) or oner(d.ad, list(AS.OGELER))
                    if d.ad in self.b.islevler:
                        self.tesh("TYD0520", d.ad_b, ad=d.ad)
                    elif d.ad in GEREKMEZ:                  # pencerenin içinde pack()
                        self.tesh("TYD0216", d.ad_b, yazilan=f"{d.ad}()", neden=GEREKMEZ[d.ad])
                    else:
                        self.tesh("TYD0502", d.ad_b, notlar=self.oge_notu(o, AS.oge_esanlami(d.ad)),
                                  oneriler=self.dugme(d.ad_b, d.ad, o), ad=d.ad)
                        self.benzer(d.ad, o)
                else:
                    for a in d.cagri.argumanlar:
                        self.ifade(a, kapsam)
                    for _ab, a in (d.cagri.adli or []):
                        self.ifade(a, kapsam)
                    self.komut_cagrisi(d.cagri, tanim, d.cagri.adli or [], "yok")
                if d.govde is not None:
                    self.ekran(d.govde.deyimler, kapsam, ust)
            elif t == "Icerik":
                if not self.oge_ici:
                    self.tesh("TYD0519", d.cocuklar[0])
            elif t == "EkranEger":
                for kosul, govde in d.kollar:
                    if kosul is not None:
                        self.kosul(kosul, kapsam)
                    self.ekran(govde.deyimler, kapsam, ust)
            elif t == "EkranHer":
                self.gezilir_mi(d.liste, self.ifade(d.liste, kapsam))
                k = _Kapsam(kapsam, kapsam.islev)
                if self.ad_kontrol(d.degisken, d.degisken_b):
                    k.turler[d.degisken] = H
                self.ekran(d.govde.deyimler, k, ust)
            elif t == "EkranTekrar":
                tip = self.ifade(d.sayi, kapsam)
                if tip not in ("sayı", H):
                    self.tesh("TYD0307", d.sayi, tur=tip)
                self.ekran(d.govde.deyimler, kapsam, ust)
            elif t == "Zamanlayici":
                self.zamanlayici(d, kapsam)

    def zamanlayici(self, d, kapsam):
        """her 1 saniyede: / 3 saniye sonra: süre bir sayı (en az 0.05 sn); blok bir olay gibi
        denetlenir. Yeri (yalnızca pencerede) zamanlayici_yerleri denetler."""
        if d.sure is not None:
            tip = self.ifade(d.sure, kapsam)
            if tip not in ("sayı", H):
                self.tesh("TYD0533", d.sure, tur=tip)
            s, isaret = d.sure, 1
            while s.tur in ("Paren", "Tekli"):
                if s.tur == "Tekli":
                    if s.op != "-":
                        break
                    isaret = -isaret
                s = s.ic
            if s.tur == "Sayi" and isinstance(s.deger, (int, float)) and isaret * s.deger < 0.05:
                self.tesh("TYD0530", d.sure)
        k = _Kapsam(kapsam, d)
        eski, self.dongu = self.dongu, 0
        self.govde(d.govde.deyimler, k)
        self.dongu = eski

    def zamanlayici_yerleri(self):
        """Zamanlayıcı yalnızca pencerenin bloğunda (ya da oradaki eğer bloklarında) olur."""
        yerler = {"Oge": "bir öğenin", "OgeCagri": "bir öğenin", "EkranHer": "bir döngünün",
                  "EkranTekrar": "bir döngünün", "OgeTanim": "bir öğe tanımının",
                  "Olay": "bir olay bloğunun", "Zamanlayici": "başka bir zamanlayıcının"}

        def gez(d, yer):
            if not isinstance(d, Dugum):
                return
            if d.tur == "Zamanlayici":
                if yer is None:
                    self.tesh("TYD0531", d.cocuklar[0])
                elif yer != "":
                    self.tesh("TYD0532", d.cocuklar[0], nerede=yer)
            if d.tur == "Pencere":
                alt = ""
            elif d.tur == "EkranEger" or d.tur == "Govde":
                alt = yer
            elif yer is None and d.tur != "OgeTanim":
                alt = None
            else:
                alt = yerler.get(d.tur, yer if yer != "" else "bu blok")
            for c in d.cocuklar:
                gez(c, alt)

        gez(self.agac, None)

    def oge_yerleri(self):
        """Yeri belli olan öğeler: sekme → sekmeler, seçenek → menü, menü → pencere (ya da oradaki
        eğer ve döngüler). sekmeler ile menü de yalnızca kendi öğelerini alır."""
        cozumler = {"sekme": "Şöyle yaz: önce sekmeler: satırı, altına 4 boşluk içeriden sekme \"Ad\":",
                    "seçenek": "Şöyle yaz: önce menü \"Dosya\": satırı, altına 4 boşluk içeriden seçenek \"Yeni\":",
                    "menü": "Onu pencere satırının hemen altına, 4 boşluk içeriden yaz; menü pencerenin en üstünde görünür."}
        kaplar = {"sekmeler": "sekmeler", "menü": "bir menü", "pencere": "pencerenin kendi"}
        kisayollar = {}                          # (ctrl, shift, tuş) → ilk yazıldığı düğüm

        def gez(deyimler, kap, hep=True):
            """hep: ekranda her zaman birlikte duranlar (eğer kollarında aynı kısayol yinelenebilir)"""
            for d in deyimler:
                if d.tur == "EkranEger":
                    for _k, g in d.kollar:
                        gez(g.deyimler, kap, False)
                elif d.tur in ("EkranHer", "EkranTekrar"):
                    gez(d.govde.deyimler, kap, False)
                elif d.tur in ("Oge", "OgeCagri", "Icerik"):
                    oge = d.ad if d.tur == "Oge" else None
                    if oge in AS.YERLERI and AS.YERLERI[oge] != kap:
                        cozum = cozumler[oge]
                        if oge == "seçenek" and kap == "seçim":
                            cozum = f"Açılır listenin seçenekleri aynı satıra yazılır: {AS.ORNEKLER['seçim']}"
                        self.tesh("TYD0561", d.ad_b, oge=oge, kap=kaplar[AS.YERLERI[oge]], cozum=cozum)
                    elif kap in AS.ICLERI and oge != AS.ICLERI[kap] and (oge is None or oge in AS.OGELER):
                        self.tesh("TYD0562", d.ilk(), kap=kap, ic=AS.ICLERI[kap])
                    if oge is not None and hep:
                        k = next((a.deger for a in d.ayarlar if a.ad == "kısayol"), None)
                        c = AS.kisayol_coz(k.deger) if k is not None and k.tur == "Yazi" else None
                        if c is not None and kisayollar.setdefault(c, k) is not k:
                            self.tesh("TYD0960", k, kisayol=k.deger, satir=kisayollar[c].ilk().satir)
                    if d.tur != "Icerik" and d.govde is not None:
                        gez(d.govde.deyimler, oge or "", hep and oge not in ("ileti", "sekme"))

        for d in self.agac.deyimler:
            if d.tur in ("Pencere", "OgeTanim"):
                gez(d.govde.deyimler, "pencere" if d.tur == "Pencere" else "", d.tur == "Pencere")

    def oge(self, d, kapsam):
        tanim = AS.OGELER.get(d.ad)
        if tanim is None:
            if self.bitisik_yazilmis(d.ad, d.ad_b, kapsam):
                return
            adaylar = list(AS.OGELER) + list(AS.OLAYLAR) + ["eğer", "değilse", "her"]
            adaylar += ["içerik"] if self.oge_ici else []
            es = ESANLAM.get(d.ad)
            es = {"yazdır": "yazı", "girdi": "giriş"}.get(es, es)
            es = es if es in adaylar else AS.oge_esanlami(d.ad)
            o = es if es in adaylar else oner(d.ad, adaylar)
            self.tesh("TYD0502", d.ad_b, oneriler=[(_konum(d.ad_b), o, f"\"{o}\" yaz")]
                      if o else (), notlar=self.oge_notu(o, es),
                      ad=d.ad)
            return
        deger_turu, bagli, tablo, _olaylar, kap = tanim
        if d.deger is not None:
            if bagli:
                if d.deger.tur != "Ad":
                    self.tesh("TYD0515", d.deger, oge=d.ad, ornek=AS.ORNEKLER.get(d.ad, f"{d.ad} ad"))
                elif d.deger.ad in self.b.hesaplananlar:
                    self.tesh("TYD0570", d.deger, oge=d.ad, ad=d.deger.ad, ornek=AS.ILK_DEGER[d.ad], yaz=d.ad)
                elif d.deger.ad not in self.b.program_degerleri:
                    o = oner(d.deger.ad, sorted(self.b.program_degerleri))
                    self.tesh("TYD0507", d.deger, notlar=[f"\"{o}\" mu demek istedin?"] if o else (),
                              oneriler=() if self.bagli(d.ad, o) else self.dugme(d.deger, d.deger.ad, o),
                              oge=d.ad, ad=d.deger.ad, ornek=AS.ILK_DEGER[d.ad])
                    self.benzer(d.deger.ad, o)
                else:
                    self.b.baglar.add(d.deger.ad)
                    self.bagin_turu(d, deger_turu)
            else:
                tip = self.ifade(d.deger, kapsam)
                if deger_turu in ("sayı", "liste") and tip not in (H, deger_turu):
                    self.tesh("TYD0568", d.deger, oge=d.ad, beklenen=f"bir {deger_turu}", verilen=tip,
                              ornek=AS.ORNEKLER[d.ad])
                elif deger_turu is None:                 # sekmeler "Ayarlar":
                    self.deger_almaz(d)
        elif bagli:
            self.tesh("TYD0515", d.ad_b, oge=d.ad, ornek=AS.ORNEKLER.get(d.ad, f"{d.ad} ad"))
        elif deger_turu is not None and d.ad in AS.YAYGIN_OGELER:
            self.tesh("TYD0569", d.ad_b, oge=d.ad, ornek=AS.ORNEKLER[d.ad])
        self.ayarlar(d.ayarlar, tablo, d.ad, kapsam)
        self.oge_ayar_degerleri(d)
        if d.govde is not None:
            if not kap:
                for c in d.govde.deyimler:
                    if c.tur == "Oge" and c.ad not in AS.OGELER:
                        continue                 # Tıklanınca: adı tanınmadı; aşağıda söylenir
                    if c.tur == "Oge" and c.ad in AS.YERLERI:
                        continue                 # seçim'in içinde seçenek: oge_yerleri söyler
                    if c.tur not in ("Olay", "Hata", "Zamanlayici"):
                        self.tesh("TYD0513", c, oge=d.ad)
                        break
            self.ekran(d.govde.deyimler, kapsam, d)

    @staticmethod
    def oge_notu(o, es):
        """Başka dilden gelen adda (combobox) öğenin nasıl yazıldığı da gösterilir."""
        if o is None:
            return ()
        return [f"\"{o}\" mu demek istedin?"] + ([f"Şöyle yazılır: {AS.ORNEKLER[o]}"] if o == es and o in AS.ORNEKLER else [])

    def deger_almaz(self, d):
        """sekmeler "Ayarlar": yazı sekmenin yanına yazılır."""
        if d.ad == "sekmeler":
            self.tesh("TYD0569", d.deger, oge="sekme", ornek="sekmeler: ve altına sekme "
                      + (metne_dok(d.deger).strip() if d.deger.tur == "Yazi" else '"Ad"') + ":")

    def oge_ayar_degerleri(self, d):
        """Yalnızca bir öğeye özgü ayarlar: gerekli olanlar, kaydırıcının sınırları, kısayollar."""
        var = {a.ad: a.deger for a in d.ayarlar}
        gerekli = AS.ZORUNLU_AYARLAR.get(d.ad)
        if gerekli and gerekli not in var and var.keys() <= AS.OGELER[d.ad][2].keys():    # yanlış yazılan ayar söylendi
            self.tesh("TYD0560", d.ad_b, oge=d.ad, ad=gerekli, ornek=AS.ORNEKLER[d.ad].replace(
                "şehir", d.deger.ad if d.deger is not None and d.deger.tur == "Ad" else "şehir"))
        if d.ad == "kaydırıcı":
            def sayi(ad, yoksa):
                x = var.get(ad)
                if x is None:
                    return yoksa
                eksi = x.tur == "Tekli" and x.op == "-"
                x = x.ic if eksi else x
                return None if x.tur != "Sayi" else -x.deger if eksi else x.deger
            az, cok, adim = sayi("en_az", 0), sayi("en_çok", 100), sayi("adım", 1)
            if az is not None and cok is not None and az >= cok:
                self.tesh("TYD0564", var.get("en_az") or var["en_çok"], az=az, cok=cok)
            if adim is not None and adim <= 0:
                self.tesh("TYD0566", var["adım"])
        k = var.get("kısayol")
        if k is not None and k.tur == "Yazi":
            if AS.kisayol_coz(k.deger) is None:
                self.tesh("TYD0563", k, kisayol=k.deger)

    def bag_ayari(self, d, a, oge_adi):
        """seçilen sıra: öğenin değiştireceği program değeri."""
        ilk = AS.ILK_DEGER[oge_adi]
        if a.deger.tur != "Ad":
            self.tesh("TYD0565", a.deger, ad=a.ad, oge=oge_adi, ilk=ilk)
        elif a.deger.ad in self.b.hesaplananlar:
            self.tesh("TYD0570", a.deger, oge=oge_adi, ad=a.deger.ad, ornek=ilk, yaz=a.ad)
        elif a.deger.ad not in self.b.program_degerleri:
            o = oner(a.deger.ad, sorted(self.b.program_degerleri))
            self.tesh("TYD0507", a.deger, notlar=[f"\"{o}\" mu demek istedin?"] if o else (),
                      oneriler=self.dugme(a.deger, a.deger.ad, o), oge=f"{oge_adi} ({a.ad})", ad=a.deger.ad, ornek=ilk)
            self.benzer(a.deger.ad, o)
        else:
            self.b.baglar.add(a.deger.ad)
            self.sayi_tutmali(a.deger, oge_adi, ilk)

    def sayi_tutmali(self, x, oge_adi, ilk):
        """ses = "" ... kaydırıcı ses: sayı olması gereken değer hep başka türden."""
        turler = {self.kaba_tur(v) for v in self.atamalari().get(x.ad, ())}
        if turler and None not in turler and "sayı" not in turler:
            self.tesh("TYD0567", x, oge=oge_adi, ad=x.ad, tur=" ya da ".join(sorted(turler)), ilk=ilk)

    _ORNEK = {"sayı": "20", "liste": "liste(\"Ad\", \"Puan\")", "kısayol": "\"Ctrl+N\"", "bağ": "sıra",
              "yazı": "\"...\"", "mantık": "doğru", "renk": "mavi",
              "hiza": "orta", "dikey": "orta", "stil": "başlık"}

    def ayarlar(self, ayarlar, tablo, oge_adi, kapsam):
        for a in ayarlar:
            if a.ad not in tablo:
                o = AS.ayar_esanlami(a.ad, tablo) or oner(a.ad, sorted(tablo))
                sirali = sorted(tablo, key=lambda x: (oge_adi in AS.YAYGIN_OGELER and x in AS.ORTAK_AYARLAR, x))
                self.tesh("TYD0503", a.ad_b, notlar=[f"\"{o}\" mu demek istedin?" if o else
                                                     f"Şunlar var: {', '.join(sirali[:12])}."],
                          oneriler=[(_konum(a.ad_b), o, f"\"{o}\" yaz")] if o else (),
                          oge=oge_adi, ad=a.ad)
                continue
            tur = tablo[a.ad]
            if a.deger is None:
                if tur not in ("bayrak", "süre"):
                    self.tesh("TYD0511", a.ad_b, ad=a.ad, ornek=self._ORNEK.get(tur, "..."))
                continue
            if tur == "bağ":
                self.bag_ayari(None, a, oge_adi)
                continue
            secenekler = {"renk": AS.RENKLER, "hiza": AS.HIZALAR, "dikey": AS.DIKEYLER}.get(tur)
            if tur == "stil":
                if a.sabit is not None and self.kitapliktan_mi(a.sabit):
                    continue                  # stil: kit.başlık (kitaplıkta denetlenir)
                if a.sabit is None or a.sabit not in self.b.stiller:
                    ad = a.sabit or "?"
                    o = oner(ad, sorted(self.b.stiller))
                    self.tesh("TYD0505", a.deger, notlar=[f"\"{o}\" mu demek istedin?"] if o else (),
                              oneriler=self.dugme(a.deger, ad, o), ad=ad)
                    self.benzer(ad, o)
                continue
            if secenekler is not None and a.sabit is not None \
                    and kapsam.bul(a.sabit) is None and a.sabit not in self.b.program_degerleri:
                if a.sabit not in secenekler:
                    o = oner(a.sabit, list(secenekler))
                    self.tesh("TYD0504", a.deger,
                              oneriler=[(_konum(a.deger), o, f"\"{o}\" yaz")] if o else (),
                              deger=a.sabit, tur={"renk": "renk", "hiza": "hizalama",
                                                  "dikey": "hizalama"}[tur],
                              liste=", ".join(secenekler))
                continue
            tip = self.ifade(a.deger, kapsam)
            beklenen = {"kısayol": "yazı", "bayrak": "mantık", "süre": "sayı", "renk": "yazı", "hiza": "yazı",
                        "dikey": "yazı"}.get(tur, tur)
            if tip not in (H, beklenen):
                self.tesh("TYD0514", a.deger, ad=a.ad, beklenen=beklenen, verilen=tip)

    def dongu_govde(self, govde, kapsam):
        self.dongu += 1
        self.govde(govde.deyimler, kapsam)
        self.dongu -= 1

    def tanimla(self, ad, tip, kapsam):
        while kapsam.gecici:
            kapsam = kapsam.ust
        hedef = kapsam
        if kapsam.islev is not None and ad in self.b.program_degerleri:
            self.b.islev_globalleri.setdefault(id(kapsam.islev), [])
            if ad not in self.b.islev_globalleri[id(kapsam.islev)]:
                self.b.islev_globalleri[id(kapsam.islev)].append(ad)
            hedef = self.program
        eski = hedef.turler.get(ad)
        if hedef is self.program and ad in self.degisen_turlu():
            tip = H
        hedef.turler[ad] = tip if eski in (None, tip) else H

    def bagin_turu(self, d, deger_turu):
        """seçili = "" ... onay seçili: kutunun tuttuğu değer başka türden başlatılmış."""
        if deger_turu == "sayı":
            self.sayi_tutmali(d.deger, d.ad, AS.ILK_DEGER[d.ad])
            return
        ad = d.deger.ad
        turler = {self.kaba_tur(v) for v in self.atamalari().get(ad, ())}
        uygun = {"mantık": {"mantık"}, "tarih": {"yazı", "yok"}}.get(deger_turu, {"yazı", "sayı"})
        if deger_turu == "seçenek":              # seçenekler her türden olabilir; yok: daha seçilmedi
            uygun |= {"mantık", "yok"} | set(self.b.turler)
        if None not in turler and turler and not turler & uygun:
            self.tesh("TYD0928", d.deger, oge=d.ad, ne="tarih" if deger_turu == "tarih" else "yazı ya da sayı" if "yazı" in uygun else "doğru ya da yanlış",
                      dogru=f"{ad} = " + ('""' if "yazı" in uygun else "yanlış"))

    def degisen_turlu(self) -> Set[str]:
        """x = yanlış ... x = 5: başka türden değerler de alan program değerleri. Komutlar, altlarındaki
        atamadan önce denetlenir; türleri baştan bilinmez sayılır."""
        if self.degisenler is None:
            self.degisenler = set()
            for ad, verilen in self.atamalari().items():
                # can = can - 1 değerin kendi türüne bağlıdır; ayrı bir tür sayılmaz.
                turler = {self.kaba_tur(v) for v in verilen if v is not None
                          and not any(x.tur == "Ad" and x.ad == ad for x in _alt_dugumler(v))} - {None}
                if ad in self.b.program_degerleri and len(turler) > 1:
                    self.degisenler.add(ad)
        return self.degisenler

    def kaba_tur(self, d) -> Optional[str]:
        """Yazılışından belli olan tür; belli değilse None."""
        while d is not None and d.tur == "Paren":
            d = d.ic
        if d is None:
            return None
        if d.tur == "Cagri" and d.hedef.tur == "Ad":
            ad = d.hedef.ad
            if ad in self.b.turler:
                return ad
            hazir = ad in YERLESIKLER and ad not in self.b.islevler and ad not in self.b.program_degerleri
            return YERLESIKLER[ad][2] if hazir and YERLESIKLER[ad][2] != H else None
        if d.tur == "Ikili":
            return "sayı" if d.op in ("-", "/", "%") else None if d.op in ("+", "*") else "mantık"
        if d.tur == "Ad":
            return "işlev" if d.ad in self.b.islevler else None
        if d.tur == "Sabit":
            return "yok" if d.deger is None else "mantık"
        return {"Sayi": "sayı", "Yazi": "yazı", "Bicimli": "yazı", "Sozluk": "sözlük"}.get(d.tur)

    def atamalari(self) -> Dict[str, list]:
        """ad → programda verilen bütün değerler (None: değer döngüden ya da girdiden gelir)."""
        if self.atamalar is None:
            self.atamalar = {}
            for x in _alt_dugumler(self.agac):
                if x.tur == "Atama" and x.hedef.tur == "Ad":
                    self.atamalar.setdefault(x.hedef.ad, []).append(x.deger)
                elif x.tur in ("Her", "EkranHer"):
                    self.atamalar.setdefault(x.degisken, []).append(None)
                elif x.tur == "Girdi":
                    self.atamalar.setdefault(x.ad, []).append(None)
        return self.atamalar

    def sabit_mi(self, ad, kapsam) -> bool:
        """Program sabitine mi yazılıyor (komutun aynı adlı girdisi sabit değildir)?"""
        if ad not in self.b.sabitler:
            return False
        f = kapsam.islev
        return not (f is not None and any(g.ad == ad for g in f.girdiler))

    def cagiriyor_mu(self, d, ad):
        return isinstance(d, Dugum) and (d.tur == "Cagri" and d.hedef.tur == "Ad" and d.hedef.ad == ad
                                         or any(self.cagiriyor_mu(c, ad) for c in d.cocuklar))

    def atama(self, d, kapsam):
        if d.hedef.tur == "Ad" and d.deger.tur == "Cagri" and d.deger.hedef.tur == "Ad" \
                and d.deger.hedef.ad == "girdi":
            self.girdi_adlari[id(d.deger.hedef)] = d.hedef.ad     # cevap = girdi(...): öneride
        tip = self.ifade(d.deger, kapsam)
        h = d.hedef
        if h.tur == "Ad" and self.sabit_mi(h.ad, kapsam) and self.b.sabitler[h.ad] is not d:
            self.tesh("TYD0125", h, ad=h.ad)
            return
        if h.tur == "Ad" and h.ad in YERLESIKLER and h.ad not in self.b.islevler \
                and self.cagiriyor_mu(d.deger, h.ad):
            self.tesh("TYD0219", h, ad=h.ad)                    # toplam = toplam(notlar)
            return
        if h.tur == "Ad":
            if h.ad in self.b.hesaplananlar:
                self.tesh("TYD0401", h, ad=h.ad)
                return
            if h.ad in self.b.islevler or not self.ad_kontrol(h.ad, h.b):
                if h.ad in self.b.islevler:
                    self.ayni_ad(h.ad, h)
                return
            self.tanimla(h.ad, tip, kapsam)
        elif h.tur == "Uye":
            if self.tur_kendisi(h, kapsam):
                return
            self.uye_nesnesi = h.nesne
            nesne_turu = self.ifade(h.nesne, kapsam)
            if nesne_turu == "modül":
                k = self.kitapliklar.get(h.nesne.ad) if h.nesne.tur == "Ad" else None
                for kod, adlar in (("TYD0125", "sabitler"), ("TYD0401", "hesaplananlar")):
                    if k is not None and k.den and h.ad in getattr(k.den.b, adlar):     # v.ÜST = 5
                        self.tesh(kod, h.ad_b, ad=h.ad)
                        return
                self.kitaplik_uyesi_yok(h)           # kit.puan = 0: kitaplıkta böyle bir ad var mı?
                return
            if isinstance(nesne_turu, str) and nesne_turu.startswith("köprü#"):
                i, u = self.kopru_uyesi(nesne_turu, h.ad, h.ad_b)
                if u is not None and u.cesit == "komut":
                    self.tesh("TYD0603", h.ad_b, ad=h.ad)
                elif u is not None:
                    beklenen = self.kopru_turu(i, u.tur)
                    if beklenen not in (H, tip) and tip != H:
                        self.tesh("TYD0314", d.deger, ad=h.ad, beklenen=beklenen, verilen=tip)
                return
            if nesne_turu in self.b.turler:
                alan = self.alan_turu(nesne_turu, h.ad)
                if alan is None:
                    if any(k.ad == h.ad for k in self.b.turler[nesne_turu].komutlar):
                        self.tesh("TYD0313", h.ad_b, ad=h.ad)
                    else:
                        self.uye(h, kapsam)            # "... diye bir şey yok" + öneri
                elif alan in TURLER and alan != H and tip not in (H, alan):
                    self.tesh("TYD0314", d.deger, ad=h.ad, beklenen=alan, verilen=tip)
                return
            if isinstance(nesne_turu, str) and nesne_turu[5:] in ALAN.HER_YERDE_ALANLARI + ALAN.OYUN_ALANLARI \
                    and nesne_turu.startswith("alan:"):
                # matematik.pi = 3: yanlış adda "... diye bir şey yok", doğru adda salt okunur
                if self.uye(h, kapsam)[0] != H:
                    self.tesh("TYD0316", h.ad_b, ad=h.ad,
                              alan=h.nesne.ad if h.nesne.tur == "Ad" else nesne_turu[5:])
                return
            uyeler = ALAN.TURLER.get(nesne_turu)
            if uyeler is not None:
                if h.ad not in uyeler:
                    o = oner(h.ad, sorted(k for k, v in uyeler.items() if isinstance(v, str)))
                    self.tesh("TYD0306", h.ad_b, notlar=[f"\"{o}\" mu demek istedin?"] if o else (),
                              oneriler=self.dugme(h.ad_b, h.ad, o),
                              tur=nesne_turu, uye=h.ad)
                elif not isinstance(uyeler[h.ad], str):
                    self.tesh("TYD0313", h.ad_b, ad=h.ad)
                elif nesne_turu in ALAN.SALT_OKUNUR:
                    self.tesh("TYD0315", h.ad_b, ad=h.ad)
                elif uyeler[h.ad] not in (H, tip) and tip != H:
                    self.tesh("TYD0314", d.deger, ad=h.ad, beklenen=uyeler[h.ad], verilen=tip)

    def kosul(self, kosul, kapsam):
        tip = self.ifade(kosul, kapsam)
        if tip not in ("mantık", H):
            self.tesh("TYD0302", kosul, *self.parantezsiz(kosul), tur=tip)

    def parantezsiz(self, d):
        """eğer oyun.basılı: hazır kitaplığın girdisiz komutu parantezsiz yazılmış. Döndürür: notlar, öneriler."""
        if d.tur != "Uye" or d.nesne.tur != "Ad":
            return (), ()
        alan = dict(self.b.alanlar).get(d.nesne.ad)
        u = ALAN.ALANLAR.get(getattr(alan, "alan_adi", None), {}).get("uyeler", {}).get(d.ad)
        if not isinstance(u, tuple) or u[0] != 0 or u[2] != "mantık":
            return (), ()
        return [f"Sonuna parantez yaz: {d.nesne.ad}.{d.ad}()"], [(_konum(d.ad_b), f"{d.ad}()", f"\"{d.ad}()\" yaz")]

    def sifirinci_oge(self, d, h, sira):
        """l.öğe(0), l.öğe(-1): başka dillerdeki gibi 0'dan ya da sondan sayılmış."""
        if self.dene_ici:
            return
        nesne = metne_dok(h.nesne).strip()
        if sira.tur == "Sayi" and sira.deger == 0:
            yeni = f"{nesne}.{h.ad}(1" + "".join(f", {metne_dok(a).strip()}" for a in d.argumanlar[1:]) + ")"
        elif h.ad == "öğe" and metne_dok(sira).replace(" ", "") == "-1":
            yeni = f"{nesne}.son()"
        else:
            return
        self.tesh("TYD0319", sira, [f"{'İlki' if sira.tur == 'Sayi' else 'Sonuncusu'} için şöyle yaz: {yeni}"],
                  [(_konum(d), yeni, f"Şöyle yaz: {yeni}")], sira=metne_dok(sira).strip())

    def hep_sayi(self, d, bakilan=()) -> bool:
        """Değer programın hiçbir yerinde sayı ya da doğru / yanlıştan başka bir şey olamaz mı?
        (kayıtlar = 0 ile başlayıp sonra liste olan değerin içinde gezilebilir)"""
        if d.tur in ("Sayi", "Tekli"):
            return True
        if d.tur == "Sabit":
            return d.deger is not None
        if d.tur == "Paren":
            return self.hep_sayi(d.ic, bakilan)
        if d.tur == "Ikili":
            return d.op not in ("+", "*") or self.hep_sayi(d.sol, bakilan) and self.hep_sayi(d.sag, bakilan)
        if d.tur == "Cagri":
            ad = d.hedef.ad if d.hedef.tur == "Ad" else None
            return ad in YERLESIKLER and YERLESIKLER[ad][2] == "sayı" and ad not in self.b.islevler \
                and ad not in self.b.program_degerleri
        if d.tur != "Ad" or d.ad in self.b.turler or d.ad in self.b.islevler:
            return False
        if d.ad in bakilan:
            return True
        if d.ad in self.b.hesaplananlar:
            return self.hep_sayi(self.b.hesaplananlar[d.ad], bakilan + (d.ad,))
        verilen = self.atamalari().get(d.ad)
        return bool(verilen) and all(v is not None and self.hep_sayi(v, bakilan + (d.ad,)) for v in verilen)

    def gezilir_mi(self, d, tip):
        """5 içindeki her i için: → aralık(1, 5) içindeki her i için:"""
        if tip in ("sayı", "mantık") and not self.dene_ici and self.hep_sayi(d):
            yeni = f"aralık(1, {metne_dok(d).strip()})"
            self.tesh("TYD0318", d, [f"Saymak için şöyle yaz: {yeni}"] if tip == "sayı" else (),
                      [(_konum(d), yeni, f"Şöyle yaz: {yeni}")] if tip == "sayı" else (), tur=tip)

    def kullan(self, d, kapsam):
        dosya = d.dosya
        ad = d.takma or os.path.splitext(os.path.basename(dosya))[0]
        uzanti = os.path.splitext(dosya)[1].lower()
        if self.dizin is not None and uzanti:
            if not os.path.isfile(os.path.join(self.dizin, dosya)):
                self.tesh("TYD0207", d.cocuklar[1], dosya=dosya)
        tip = "modül"
        if uzanti == ".tydk":
            yol = os.path.join(self.dizin, dosya) if self.dizin is not None else dosya
            if os.path.isfile(yol):
                k, hatalar = KOPRU.dosyadan(yol)
                for satir, mesaj in hatalar[:3]:
                    self.tesh("TYD0601", d.cocuklar[1], dosya=dosya, satir=satir, mesaj=mesaj)
                if not hatalar:
                    ad = d.takma or k.ad
                    tip = f"köprü#{self.kopru_kaydet(k, d)}"
            if not self.ad_kontrol(ad, d.cocuklar[1]):
                return
        elif uzanti != ".tyd":
            self.tesh("TYD0902", d.cocuklar[1], ad=dosya)
        elif self.dizin is not None:
            self.kitaplik_denetle(d, ad, dosya)      # kullan "x.tyd": kitaplık yazarken denetlenir
        self.b.moduller.append((ad, dosya, d))
        self.program.turler[ad] = tip
        self.b.tanim_satiri.setdefault(ad, d.cocuklar[0].satir)

    def kitapliktan_mi(self, ad: str) -> bool:
        """kit.ad: kit, kullan ile gelen bir TYD kitaplığı mı?"""
        if "." not in ad:
            return False
        on = ad.split(".")[0]
        return any(m[0] == on and m[1].lower().endswith(".tyd") for m in self.b.moduller)

    # --------------------------------------------------------------- kitaplık (kullan "x.tyd")
    # Bu yanlışlar eskiden ancak EXE / web / oyun üretilirken (birlestir.py) ya da çalıştırırken
    # çıkıyordu; hedeften bağımsız olarak hep yanlış oldukları için burada söylenir.
    def kitaplik_denetle(self, d, ad, dosya):
        yol = os.path.abspath(os.path.join(self.dizin, dosya))
        if not os.path.isfile(yol):
            return                                   # TYD0207 zaten söyledi
        yer = d.cocuklar[1]
        anahtarlar = [os.path.normcase(z) for z in self.zincir]
        if os.path.normcase(yol) in anahtarlar:
            cember = self.zincir[anahtarlar.index(os.path.normcase(yol)):] + (yol,)
            self.tesh("TYD0206", yer, cember=" → ".join(os.path.basename(z) for z in cember))
            return
        k = kitaplik_incele(yol, self.zincir)
        if k is None:
            return
        self.kitapliklar[ad] = k
        if k.hata is None:
            for tur, tanim in {**k.den.dis_turler, **k.den.b.turler}.items():
                self.dis_turler[f"{ad}.{tur}"] = tanim
        if k.hata is not None and k.hata.kod == "TYD0206":
            s, c, bs, bc = _konum(yer)               # çember kitaplığın içinde: aynı ileti burada
            self.t.append(Teshis("TYD0206", s, c, bs, bc, k.hata.ileti))
        elif k.hata is not None:
            self.tesh("TYD0211", yer, dosya=dosya, satir=k.hata.satir,
                      ileti=" ".join([k.hata.ileti] + k.hata.notlar))
        elif k.pencere is not None:
            self.tesh("TYD0212", yer, dosya=dosya, satir=k.pencere)

    def tyd_kitapligi_mi(self, ad: str) -> bool:
        return any(m[0] == ad and m[1].lower().endswith(".tyd") for m in self.b.moduller)

    def kitaplik_uyesi_yok(self, d) -> bool:
        """kit.ad: kit bir TYD kitaplığıysa ve içinde ad yoksa söyler (True döner)."""
        if d.nesne.tur != "Ad":
            return False
        k = self.kitapliklar.get(d.nesne.ad)
        if k is None or k.hata is not None or d.ad.startswith("_") or d.ad in k.adlar:
            return False
        o = oner(d.ad, sorted(a for a in k.adlar if not a.startswith("_")))
        self.tesh("TYD0213", d.ad_b, notlar=[f"\"{o}\" mu demek istedin?"] if o else (),
                  oneriler=[(_konum(d.ad_b), o, f"\"{o}\" yaz")] if o else (),
                  kitaplik=d.nesne.ad, ad=d.ad)
        return True

    _ARAYUZ_DEYIMLERI = {"Tema": "tema", "Stil": "stil", "OgeTanim": "öğe tanımı"}

    def girdi_ve_kitaplik_yerleri(self):
        """Eskiden ancak çalışırken ya da oyun üretilirken çıkan yanlışlar, program çalışmadan:
        girdi() pencereli programda ve oyunda çalışmaz (oynatıcı / Godot klavyeden satır okumaz);
        oyunda tema, stil, öğe tanımı ve Python'la çalışan bir kitaplık olmaz."""
        oyun = any(d.alan_adi in ALAN.OYUN_ALANLARI for _a, d in self.b.alanlar)
        kod = "TYD0541" if oyun else "TYD0540" if self.b.pencereler else None
        if kod is not None:
            for h in self.b.girdiler:
                self.tesh(kod, h, ornek=self.girdi_adlari.get(id(h), "cevap"))
        if not oyun:
            return
        for d in self.agac.deyimler:
            if d.tur in self._ARAYUZ_DEYIMLERI:
                self.tesh("TYD0542", d.cocuklar[0], ne=self._ARAYUZ_DEYIMLERI[d.tur])
        for ad, dosya, d in self.b.moduller:
            k = self.kitapliklar.get(ad)
            if k is not None and k.python_alanlari:
                self.tesh("TYD0518", d.cocuklar[0])
            elif k is not None and k.arayuz is not None:
                self.tesh("TYD0542", d.cocuklar[1], ne=f"\"{dosya}\" kitaplığındaki {k.arayuz}")

    def kullan_alan(self, d):
        """kullan yapay_zekâ [olarak yz] | kullan python "modül" [olarak ad]"""
        if d.python is not None:
            ad = d.takma or d.python.split(".")[-1]
            k = KOPRU.yerlesik_python(d.python)
            if k is None:
                self.tesh("TYD0903", d.cocuklar[1], ad=d.python)
                tip = "python"
            else:
                k.kapi = True
                tip = f"köprü#{self.kopru_kaydet(k, d)}"
        else:
            if d.alan_adi not in ALAN.ALANLAR:
                o = oner(d.alan_adi, list(ALAN.ALANLAR))
                self.tesh("TYD0210", d.cocuklar[1], notlar=[f"\"{o}\" mu demek istedin?"] if o else (),
                          oneriler=[(_konum(d.cocuklar[1]), o, f"\"{o}\" yaz")] if o else (),
                          ad=d.alan_adi, liste=", ".join(ALAN.ALANLAR))
                return
            ad = d.takma or d.alan_adi
            tip = "alan:" + d.alan_adi
        if not self.ad_kontrol(ad, d.ad_b):
            return
        self.b.alanlar.append((ad, d))
        self.program.turler[ad] = tip
        self.b.tanim_satiri.setdefault(ad, d.cocuklar[0].satir)

    def tur_gecerli(self, tip) -> bool:
        return tip in TURLER or tip in self.b.turler

    def tur_yok(self, yer, ad):
        o = oner(ad, sorted(TURLER | set(self.b.turler)))
        self.tesh("TYD0209", yer, notlar=[f"\"{o}\" mu demek istedin?"] if o else (),
                  oneriler=[(_konum(yer), o, f"\"{o}\" yaz")] if o else (),
                  ad=ad)

    def tur_tanimi(self, d):
        if not self.ad_kontrol(d.ad, d.ad_b):
            return
        adlar = set()
        for a in d.alanlar:
            if a.ad in adlar:
                self.tesh("TYD0122", a.ad_b, ad=a.ad)
            adlar.add(a.ad)
            if a.alan.get("ogeler"):
                self.ogeler_gecerli(a.ogeler)
            if not self.tur_gecerli(a.tip):
                self.tur_yok(a.tip_b, a.tip)
            if a.varsayilan is not None:
                tip = self.ifade(a.varsayilan, self.program)
                if a.tip in TURLER and a.tip != H and tip not in (H, a.tip):
                    self.tesh("TYD0314", a.varsayilan, ad=a.ad, beklenen=a.tip, verilen=tip)
        for k in d.komutlar:
            if k.ad in adlar:
                self.tesh("TYD0121", k.ad_b, tur=d.ad, ad=k.ad)
            self.islev(k, tur=d.ad)

    def ogeler_gecerli(self, belirtecler):
        """liste(sayı) / sözlük(yazı, sayı): öğe türlerinin adları (bilinmeyen → herhangi)."""
        sonuc = []
        for t in belirtecler:
            if self.tur_gecerli(t.metin):
                sonuc.append(t.metin)
            else:
                self.tur_yok(t, t.metin)
                sonuc.append(H)
        return sonuc

    def oge_turleri(self, nesne, kapsam):
        """nesne (ad ya da bu.alan) öğe türlü bir liste / sözlük mü? Öğe türleri ya da None."""
        if nesne.tur == "Ad":
            return kapsam.oge_bul(nesne.ad)
        if nesne.tur == "Uye" and nesne.nesne.tur == "Ad":
            tur = kapsam.bul(nesne.nesne.ad)
            if tur in self.b.turler:
                a = next((x for x in self.b.turler[tur].alanlar if x.ad == nesne.ad), None)
                if a is not None and a.alan.get("ogeler"):
                    return [x.metin if self.tur_gecerli(x.metin) else H for x in a.ogeler]
        return None

    def oge_denetle(self, d, ad, argtur, kapsam):
        """liste(sayı).ekle("a") / sözlük(yazı, sayı).koy(1, 2): yanlış türde öğe."""
        ogeler = self.oge_turleri(d.hedef.nesne, kapsam)
        if not ogeler:
            return None
        if len(ogeler) == 1:
            if ad in ("ekle", "ekle_başa") and argtur:
                if ogeler[0] != H and argtur[0] not in (H, ogeler[0]):
                    self.tesh("TYD0132", d.argumanlar[0], beklenen=ogeler[0], verilen=argtur[0])
            if ad == "koy" and len(argtur) == 2:          # liste(sayı).koy(1, "a")
                if ogeler[0] != H and argtur[1] not in (H, ogeler[0]):
                    self.tesh("TYD0132", d.argumanlar[1], beklenen=ogeler[0], verilen=argtur[1])
            if ad in ("öğe", "ilk", "son", "bul"):
                return ogeler[0]
        else:
            if ad == "koy" and len(argtur) == 2:
                for i, ne in ((0, "anahtarı"), (1, "değerleri")):
                    if ogeler[i] != H and argtur[i] not in (H, ogeler[i]):
                        self.tesh("TYD0133", d.argumanlar[i], ne=ne, beklenen=ogeler[i], verilen=argtur[i])
            if ad == "al":
                return ogeler[1]
        return None

    def tur_bul(self, ad) -> Optional[Dugum]:
        """Kendi türün ya da kitaplıktan gelen tür (kt.Ürün)."""
        return self.b.turler.get(ad) or self.dis_turler.get(ad)

    def alan_turu(self, tur, ad):
        on = tur[:tur.rfind(".") + 1]                 # kt.Ürün'ün alanındaki Kişi: kt.Kişi
        for a in self.tur_bul(tur).alanlar:
            if a.ad == ad:
                return a.tip if a.tip in TURLER else on + a.tip if self.tur_bul(on + a.tip) else H
        return None

    def islev(self, d, tur=None):
        if not self.ad_kontrol(d.ad, d.ad_b):
            return
        if d.donus is not None and d.donus not in TURLER:
            self.tur_yok(d.cocuklar[d.cocuklar.index(d.govde) - 2], d.donus)
        k = _Kapsam(self.program, d)
        if tur is not None:
            k.turler["bu"] = tur                  # türün komutunda nesnenin kendisi
        for g in d.girdiler:
            if g.tip is not None and not self.tur_gecerli(g.tip):
                self.tur_yok(g.cocuklar[2], g.tip)
            if g.varsayilan is not None:
                self.ifade(g.varsayilan, self.program)
            if any(o is not g and o.ad == g.ad for o in d.girdiler[:d.girdiler.index(g)]):
                self.tesh("TYD0215", g.ad_b, ad=g.ad)
            elif self.ad_kontrol(g.ad, g.ad_b):
                k.turler[g.ad] = g.tip if self.tur_gecerli(g.tip) else H
                if g.alan.get("ogeler"):
                    k.ogeler[g.ad] = self.ogeler_gecerli(g.ogeler)
        eski = self.dongu
        self.dongu = 0
        self.govde(d.govde.deyimler, k)
        self.dongu = eski

    # --------------------------------------------------------------- ifadeler
    def ifade(self, d: Dugum, kapsam: _Kapsam) -> str:
        tur = d.tur
        if tur == "Sayi":
            return "sayı"
        if tur == "Yazi":
            return "yazı"
        if tur == "Bicimli":
            for p in d.parcalar:
                if isinstance(p, Dugum):
                    self.ifade(p, kapsam)
            return "yazı"
        if tur == "Sozluk":
            for k, v in d.ciftler:
                kt = self.ifade(k, kapsam)
                if kt not in ("yazı", "sayı", H):
                    self.tesh("TYD0124", k, tur=kt)
                self.ifade(v, kapsam)
            return "sözlük"
        if tur == "Sabit":
            return "yok" if d.deger is None else "mantık"
        if tur == "Paren":
            return self.ifade(d.ic, kapsam)
        if tur == "Ad":
            return self.ad_turu(d, kapsam)
        if tur == "Tekli":
            tip = self.ifade(d.ic, kapsam)
            if d.op == "-":
                if tip not in ("sayı", H):
                    self.tesh("TYD0301", d, sol="eksi", sag=tip, islem="işlem")
                return "sayı"
            return "mantık"
        if tur == "Ikili":
            return self.ikili(d, kapsam)
        if tur == "Cagri":
            return self.cagri(d, kapsam)
        if tur == "Uye":
            return self.uye(d, kapsam)[0]
        return H

    def ad_turu(self, d, kapsam):
        ad = d.ad
        if self.hesapla_ici is not None and ad in self.b.hesaplananlar:
            self.hesapla_bagimlilik[self.hesapla_ici].add(ad)
        tip = kapsam.bul(ad)
        if tip is not None:
            if tip == "modül" and d is not self.uye_nesnesi and self.tyd_kitapligi_mi(ad):
                self.tesh("TYD0214", d, ad=ad)      # kitaplık yalnızca kit.ad biçiminde kullanılır
            return tip
        tanim = self.b.islevler.get(ad) or self.b.turler.get(ad)
        if tanim is not None and self.ust_satir is not None and kapsam.islev is None \
                and self.hesapla_ici is None and tanim.ad_b.satir > d.b.satir:
            self.tesh("TYD0129", d, ad=ad, satir=tanim.ad_b.satir)
        if ad in self.b.islevler:
            return "işlev"
        if ad in self.b.turler:
            return "işlev"
        if ad in YERLESIKLER:
            if self.ilk_degersiz(d, kapsam):
                if not any(x is not None and x.tur == "Cagri" and x.hedef.tur == "Ad" and x.hedef.ad == ad
                           for x in self.atamalari().get(ad, ())):      # toplam = toplam(l): orada söylendi (TYD0219)
                    self.bilinmeyen_ad(ad, d, kapsam)
                return H
            return "yerleşik"
        if ad in self.b.hesaplananlar:
            if self.hesapla_ici is not None:
                return H                             # sırası sonra gelen hesaplanan
            return self.program.turler.get(ad, H)
        if ad in self.b.program_degerleri and (kapsam.islev is not None
                                               or self.hesapla_ici is not None):
            return self.program.turler.get(ad, H)
        if ad in GELECEK:
            self.tesh("TYD0204", d, ad=ad)
            return H
        self.bilinmeyen_ad(ad, d, kapsam)
        return H

    def bagli(self, oge, ad) -> bool:
        """Başka bir giriş / kaydırıcı ... zaten bu değere mi bağlı?"""
        b = [t.metin for t in self.agac.belirtecler()]
        return any(x == oge and y == ad for x, y in zip(b, b[1:]))

    def dosya_yolu(self, d, kapsam) -> bool:
        """oyun.resim(resimler/koşucu.png), oyun.resim(arka-plan.png): tırnağı unutulmuş dosya yolu"""
        b = [t for t in d.belirtecler() if t.metin]
        if len(b) < 5 or b[-2].metin != "." or b[-1].metin.lower() not in DOSYA_UZANTILARI \
                or any(t.metin not in "./-" and t.tur not in (AD, ANAHTAR, SAYI) for t in b) \
                or any((x.satir, x.sutun + len(x.metin)) != (y.satir, y.sutun) for x, y in zip(b, b[1:])) \
                or any(t.tur == AD and t.metin in self.gorunen_adlar(kapsam) for t in b):
            return False
        yer, ic = _konum(d), "".join(t.metin for t in b)
        self.tesh("TYD0153", yer, oneriler=[(yer, f'"{ic}"', f'Şöyle yaz: "{ic}"')], icerik=ic)
        return True

    @staticmethod
    def yarim_kosul(d, yan):
        """renk = "sarı" veya "kırmızı": ikinci yanda da neyle karşılaştırıldığı yazılır."""
        ilk = d.sol
        while ilk.tur == "Ikili" and ilk.op in ("ve", "veya"):
            ilk = ilk.sag
        if yan is not d.sag or ilk.tur != "Ikili" or ilk.op not in _KARSILASTIRMA:
            return (), ()
        ne, deger = metne_dok(ilk.sol).strip(), metne_dok(yan).strip()
        if {yan.tur, ilk.sag.tur} == {"Yazi", "Sayi"}:
            return (), ()
        if ilk.op not in ("=", "<>"):            # x < 0 veya 10: öteki yanda ne istendiği anlaşılmıyor
            ters = {"<": ">", ">": "<", "<=": ">=", ">=": "<="}[ilk.op]
            return [f"İki yanda da neye baktığını yaz, ör. {metne_dok(ilk).strip()} {d.op} {ne} {ters} {deger}"], ()
        # Bir değer iki ayrı şeye birden eşit olamaz; ikisinden de başka olması ise ve ile sorulur.
        bag = "veya" if ilk.op == "=" else "ve"
        yeni = f"{ne} {ilk.op} {deger}"
        ornek = f"İki yanda da neye baktığını yaz: {metne_dok(ilk).strip()} {bag} {yeni}"
        if bag == d.op:
            return [ornek], [(_konum(yan), yeni, f"Şöyle yaz: {yeni}")]
        if d.sol is not ilk and any(x.tur == "Ikili" and x.op in ("ve", "veya") and x.op != bag
                                    for x in _alt_dugumler(d.sol)):
            return [ornek], ()
        yeni = f"{metne_dok(d.sol).strip()} {bag} {yeni}"
        return [ornek], [(_konum(d), yeni, f"Şöyle yaz: {yeni}")]

    def ikili(self, d, kapsam):
        if d.op in ("/", "-") and self.dosya_yolu(d, kapsam):
            return H
        sol = self.ifade(d.sol, kapsam)
        sag = self.ifade(d.sag, kapsam)
        op = d.op
        if op in ("ve", "veya"):
            for yan, tip in ((d.sol, sol), (d.sag, sag)):
                if tip not in ("mantık", H):
                    yarim = self.yarim_kosul(d, yan)
                    self.tesh("TYD0302", yan, *(yarim if yarim[0] else self.parantezsiz(yan)), tur=tip)
            return "mantık"
        if op in ("=", "<>", "<", ">", "<=", ">="):
            return "mantık"
        if H in (sol, sag):
            return H if op == "+" else "sayı"
        if op == "+":
            if sol == sag == "sayı":
                return "sayı"
            if "yazı" in (sol, sag) and "mantık" not in (sol, sag) and "liste" not in (sol, sag):
                return "yazı"
            if sol == sag == "liste":
                return "liste"
        elif sol == sag == "sayı":
            return "sayı"
        islemler = {"+": "toplama", "-": "çıkarma", "*": "çarpma", "/": "bölme", "%": "kalan"}
        cagrilmayan = [metne_dok(x).strip() for x, tip in ((d.sol, sol), (d.sag, sag)) if tip in _KOMUT_TURLERI]
        self.tesh("TYD0301", d, [f"{x} bir komut; cevabını kullanmak için parantezle çağır: {x}(...)" for x in cagrilmayan[:1]],
                  sol=sol, sag=sag, islem=islemler.get(op, op))
        return H

    def cagri(self, d, kapsam):
        argtur = [self.ifade(a, kapsam) for a in d.argumanlar]
        adli = getattr(d, "adli", None) or []
        adtur = [self.ifade(a, kapsam) for _ab, a in adli]
        self.cagri_kapsami = kapsam
        h = d.hedef
        imza = None
        ad = None
        komut = None
        if h.tur == "Ad":
            ad = h.ad
            self.cagri_adi = h
            tip = self.ifade(h, kapsam)
            if ad in self.b.turler and kapsam.bul(ad) is None:
                # Tür kurucusu: alanlar sırayla ya da adıyla verilir.
                tur = self.b.turler[ad]
                self.komut_cagrisi(d, _AlanImzasi(tur), adli, ad)
                for a, at in list(zip(tur.alanlar, argtur)) + [
                        (next((x for x in tur.alanlar if x.ad == ab.metin), None), at)
                        for (ab, _a), at in zip(adli, adtur)]:
                    if a is not None and a.tip in TURLER and a.tip != H and at not in (H, a.tip):
                        hedef = d.argumanlar[tur.alanlar.index(a)] if tur.alanlar.index(a) < len(
                            d.argumanlar) else next(x for ab, x in adli if ab.metin == a.ad)
                        self.tesh("TYD0314", hedef, ad=a.ad, beklenen=a.tip, verilen=at)
                return ad
            if ad in self.b.islevler and kapsam.bul(ad) is None:
                komut = f = self.b.islevler[ad]
                enaz = sum(1 for g in f.girdiler if g.varsayilan is None)
                imza = (enaz, len(f.girdiler), f.donus if f.donus in TURLER else H)
            elif ad in YERLESIKLER and kapsam.bul(ad) is None:
                imza = YERLESIKLER[ad]
                if ad == "girdi":
                    self.b.girdiler.append(h)       # pencerede / oyunda: girdi_ve_kitaplik_yerleri
                if self.hesapla_ici is not None and ad in YAN_ETKILI:
                    self.tesh("TYD0402", h, ad=ad)
            elif tip not in (H, "işlev", "yerleşik", "modül", "python", "yöntem"):
                self.tesh("TYD0305", h, ad=ad)
                return H
        elif h.tur == "Uye":
            self.cagrilan = h
            tip, imza = self.uye(h, kapsam)
            ad = h.ad
            if imza is None and tip in TURLER and tip != H:          # matematik.pi(), k.can(): komut değil, değer
                yeni = metne_dok(h).strip()
                self.tesh("TYD0305", h.ad_b, [f"O bir değer; parantezsiz yaz: {yeni}"] if not d.argumanlar else (),
                          [(_konum(d), yeni, f"Şöyle yaz: {yeni}")] if not d.argumanlar and not adli else (), ad=ad)
                return H
            if ad in ("öğe", "koy") and d.argumanlar and imza is YONTEMLER["liste"][ad]:
                self.listeden.add(id(d))
                self.sifirinci_oge(d, h, d.argumanlar[0])
        else:
            self.ifade(h, kapsam)
        if imza is None:
            return H
        oge_donus = self.oge_denetle(d, ad, argtur, kapsam) if h.tur == "Uye" else None
        if oge_donus is not None:
            imza = (imza[0], imza[1], oge_donus) + tuple(imza[3:])
        if h.tur == "Uye" and ad in KOMUT_ALAN_YONTEMLER and imza is YONTEMLER["liste"].get(ad):
            if d.argumanlar:
                self.komut_girdisi(ad, d.argumanlar[0], argtur[0])
            for (ab, a), at in zip(adli, adtur):
                if ab.metin == "göre":
                    self.komut_girdisi(ad, a, at)
        if komut is not None:
            return self.komut_cagrisi(d, komut, adli, imza[2])
        return self.imza_denetle(d, ad, imza, argtur, adtur)

    def imza_denetle(self, d, ad, imza, argtur, adtur):
        """Hazır komutun ya da nesne komutunun girdileri: sayısı, adları, seçenekleri."""
        h, adli, n = d.hedef, d.adli or [], len(d.argumanlar)
        enaz, encok, donus = imza[:3]
        izinli = imza[3] if len(imza) > 3 else set()
        if h.tur == "Uye" and ad == "yazı" and self.yazi_girdisi(d, adli, izinli):
            return donus
        gorulen = set()
        for ab, a in adli:
            if ab.metin in gorulen:
                self.tesh("TYD0309", ab, ad=ab.metin)
            gorulen.add(ab.metin)
            if izinli is not None and ab.metin not in izinli:
                o = oner(ab.metin, sorted(izinli))
                self.tesh("TYD0308", ab, notlar=[f"\"{o}\" mu demek istedin?"] if o else (),
                          oneriler=[(_konum(ab), o, f"\"{o}\" yaz")] if o else (),
                          ad=ab.metin, islev=ad,
                          liste=", ".join(sorted(izinli)) or "hiçbiri")
            self.secenek_denetle(ad, ab.metin, a)
        if d.argumanlar:
            self.secenek_denetle(ad, 0, d.argumanlar[0])
        if imza is ALAN.ALANLAR["oyun"]["uyeler"]["sahne"] and d.argumanlar \
                and d.argumanlar[0].tur == "Yazi":
            self.sahne_denetle(d.argumanlar[0])
        verilen_sayi = n
        if len(imza) > 5:
            # Köprüde zorunlu girdiler adıyla da verilebilir: tamsayı(en_az: 1, en_çok: 6).
            zorunlu = [g.ad for g in imza[4] if not (g.coklu or g.yalniz_adli or g.secimli)]
            adlilar = {ab.metin for ab, _a in adli}
            eksik = [a for a in zorunlu[n:] if a not in adlilar]
            if eksik and adli and n < enaz:
                self.tesh("TYD0312", d, islev=ad, ad=eksik[0])
                return donus
            verilen_sayi = n + len(zorunlu[n:]) - len(eksik)
        elif len(imza) == 5:
            # Türün komutu: k.ekle(sefer: 2, miktar: 10).
            zorunlu = [g.ad for g in imza[4] if g.varsayilan is None]
            adlilar = {ab.metin for ab, _a in adli}
            for ab, _a in adli:
                sira = next((i for i, g in enumerate(imza[4]) if g.ad == ab.metin), None)
                if sira is not None and sira < n:
                    self.tesh("TYD0309", ab, ad=ab.metin)
            eksik = [a for a in zorunlu[n:] if a not in adlilar]
            if eksik and adli:
                self.tesh("TYD0312", d, islev=ad, ad=eksik[0])
                return donus
            verilen_sayi = n + len(zorunlu[n:]) - len(eksik)
        if verilen_sayi < enaz or (encok is not None and n > encok):
            if enaz == encok:
                beklenen = str(enaz)
            elif encok is None:
                beklenen = f"en az {enaz}"
            else:
                beklenen = f"{enaz} ile {encok} arası"
            self.girdi_sayisi(d, n - encok if encok is not None else 0, ad=ad, beklenen=beklenen, verilen=n,
                              eksik=eksik if len(imza) >= 5 and not adli else None)
        elif len(imza) > 5:
            self.kopru_girdileri(d, argtur, adli, adtur, imza)
        return donus

    def komut_girdisi(self, yontem, arg, tip):
        """süz / dönüştür / bul / sırala(göre:): girdi tek girdili bir komut olmalı."""
        if tip not in (H, "işlev", "yöntem", "yerleşik", "python"):
            self.tesh("TYD0127", arg, yontem=yontem, tur=tip)
            return
        if arg.tur == "Ad" and arg.ad in self.b.islevler:
            f = self.b.islevler[arg.ad]
            enaz = sum(1 for g in f.girdiler if g.varsayilan is None)
            if not enaz <= 1 <= len(f.girdiler):
                self.tesh("TYD0128", arg, ad=arg.ad, yontem=yontem)

    def sahne_denetle(self, deger):
        """oyun.sahne("menü"): girdisiz bir "menü" komutu olmalı."""
        f = self.b.islevler.get(deger.deger)
        if f is None or any(g.varsayilan is None for g in f.girdiler):
            o = oner(deger.deger, [a for a, k in self.b.islevler.items()
                                   if all(g.varsayilan is not None for g in k.girdiler)])
            self.tesh("TYD0521", deger, notlar=[f"\"{o}\" mu demek istedin?"] if o else (),
                      ad=deger.deger)

    def secenek_denetle(self, islev, anahtar, deger):
        """yöntem: "orman" gibi sabit seçeneklerin yazımı."""
        secenekler = ALAN.SECENEKLER.get((islev, anahtar))
        if islev == "ekran_tuşu" and anahtar == 0 and deger.tur == "Sayi" and metne_dok(deger).strip() not in secenekler:
            self.tesh("TYD0311", deger, ["Önce tuşun adı, sonra yeri yazılır: ekran_tuşu(\"sol\", 60, 340)."],
                      deger=metne_dok(deger).strip(), liste=", ".join(secenekler))
            return
        if (islev, anahtar) in ALAN.DOSYA_DA_OLUR and deger.tur == "Yazi" and "." in deger.deger:
            return                                  # dosya adı: çalışınca bakılır
        if secenekler and deger.tur == "Yazi" and deger.deger not in secenekler \
                and not deger.deger.startswith("#"):
            o = oner(deger.deger, list(secenekler))
            self.tesh("TYD0311", deger, oneriler=[(_konum(deger), f'"{o}"', f"\"{o}\" yaz")] if o else (),
                      deger=deger.deger, liste=", ".join(secenekler))

    def komut_cagrisi(self, d, f, adli, donus):
        """Kendi komutuna adsız + adlı girdilerle çağrı."""
        girdiler = [g.ad for g in f.girdiler]
        verilen = set(girdiler[:len(d.argumanlar)])
        for ab, _a in adli:
            if ab.metin not in girdiler:
                o = oner(ab.metin, [g for g in girdiler if g not in verilen | {b.metin for b, _a in adli}])
                self.tesh("TYD0308", ab, notlar=[f"\"{o}\" mu demek istedin?"] if o else (),
                          oneriler=self.dugme(ab, ab.metin, o),
                          ad=ab.metin, islev=f.ad, liste=", ".join(girdiler) or "hiçbiri")
                verilen.add(o)                    # adı düzelince eksik kalmaz: ikinci ileti gerekmez
            elif ab.metin in verilen:
                self.tesh("TYD0309", ab, ad=ab.metin)
            verilen.add(ab.metin)
        eksik = [g.ad for g in f.girdiler if g.varsayilan is None and g.ad not in verilen]
        if eksik and len(d.argumanlar) <= len(girdiler) and adli:
            self.tesh("TYD0312", d, islev=f.ad, ad=eksik[0])
        elif len(d.argumanlar) > len(girdiler) or eksik:
            enaz = sum(1 for g in f.girdiler if g.varsayilan is None)
            beklenen = (str(enaz) if enaz == len(girdiler)
                        else f"{enaz} ile {len(girdiler)} arası")
            self.girdi_sayisi(d, len(d.argumanlar) - len(girdiler), eksik=eksik, ad=f.ad, beklenen=beklenen,
                              verilen=len(d.argumanlar) + len(adli))
        return donus

    def uye(self, d, kapsam):
        if d.nesne.tur == "Ad" and d is not self.cagrilan and d.ad.lower() in DOSYA_UZANTILARI and kapsam.bul(d.nesne.ad) is None \
                and d.nesne.ad not in self.gorunen_adlar(kapsam) \
                and not (d.ad.lower() in ("json", "txt", "csv")      # yanit.json(): yanıt.json()
                         and oner(d.nesne.ad, sorted(self.gorunen_adlar(kapsam)))):
            ic = f"{d.nesne.ad}.{d.ad}"                          # oyun.resim(koşucu.png)
            self.tesh("TYD0153", d, oneriler=[(_konum(d), f'"{ic}"', f'Şöyle yaz: "{ic}"')], icerik=ic)
            return H, None
        self.uye_nesnesi = d.nesne
        if self.tur_kendisi(d, kapsam) or d is self.cagrilan and self.gerekmez(d.ad, d):
            return H, None
        tip = self.ifade(d.nesne, kapsam)
        if tip == "modül" and d.ad.startswith("_") and d.nesne.tur == "Ad" and any(
                m[0] == d.nesne.ad and m[1].lower().endswith(".tyd") for m in self.b.moduller):
            self.tesh("TYD0131", d.ad_b, ad=d.ad)
            return H, None
        if tip == "modül" and self.kitaplik_uyesi_yok(d):
            return H, None
        if isinstance(tip, str) and tip.startswith("köprü#"):
            i, u = self.kopru_uyesi(tip, d.ad, d.ad_b)
            if u is None:
                return H, None
            if u.cesit == "komut":
                if getattr(u, "eszamansiz", False):
                    d.alan["bekle"] = True        # eşzamansız köprü komutu (eszamansiz.py)
                enaz, encok, donus, adlar, girdiler = u.imza()
                return "yöntem", (enaz, encok, self.kopru_turu(i, donus), adlar, girdiler, i)
            return self.kopru_turu(i, u.tur), None
        return self.tur_uyesi(d, tip)

    def tur_kendisi(self, d, kapsam) -> bool:
        """Kahraman.can = 1: tür bir kalıptır, hiçbir kahraman değişmez."""
        ad = d.nesne.ad if d.nesne.tur == "Ad" else None
        if ad not in self.b.turler or kapsam.bul(ad) is not None or ad in self.b.program_degerleri:
            return False
        self.tesh("TYD0317", d.nesne, ad=ad, uye=d.ad, dogru=self.kurucu(ad), ornek=kucuk(ad[0]))
        return True

    def kurucu(self, ad) -> str:
        """Kahraman → Kahraman(can): türden nesne yapan yazılış (varsayılanı olmayan alanlarla)."""
        return f"{ad}({', '.join(a.ad for a in self.b.turler[ad].alanlar if a.varsayilan is None)})"

    def parantezsiz_tur(self):
        """k = Kahraman: nesne değil türün kendisi; k.can anlaşılmaz bir şey olur."""
        bilinen = {*self.b.islevler, *self.b.turler, *self.b.ogeler, *YERLESIKLER}
        if any(d.tur == "Cagri" and (d.hedef.tur == "Cagri" or d.hedef.tur == "Ad" and d.hedef.ad not in bilinen)
               for d in _alt_dugumler(self.agac)):
            return                                   # seçilen = Kurt ... seçilen(): tür bilerek değer olmuş
        for d in _alt_dugumler(self.agac):
            if d.tur == "Atama":
                adaylar = [d.deger]
            elif d.tur == "Cagri" and d.hedef.tur == "Ad" and d.hedef.ad == "liste":
                adaylar = d.argumanlar
            else:
                continue
            for x in adaylar:
                if x.tur == "Ad" and x.ad in self.b.turler and x.ad not in self.b.program_degerleri:
                    dogru = self.kurucu(x.ad)
                    self.tesh("TYD0920", x, (), [(_konum(x), dogru, f"Şöyle yaz: {dogru}")] if dogru.endswith("()") else (),
                              ad=x.ad, dogru=dogru)

    def tur_uyesi(self, d, tip):
        """Türü bilinen nesnenin üyesi: (üyenin türü, komutsa imzası); yoksa teşhis."""
        tanim = self.tur_bul(tip)
        if tanim is not None:
            alan = self.alan_turu(tip, d.ad)
            if alan is not None:
                return alan, None
            komut = next((k for k in tanim.komutlar if k.ad == d.ad), None)
            if komut is None:
                adlar = [a.ad for a in tanim.alanlar] + [k.ad for k in tanim.komutlar]
                o = oner(d.ad, adlar)
                self.tesh("TYD0306", d.ad_b, notlar=[f"\"{o}\" mu demek istedin?"] if o
                          else [f"Bu türde şunlar var: {', '.join(adlar)}."] if adlar else (),
                          oneriler=[(_konum(d.ad_b), o, f"\"{o}\" yaz")] if o else (),
                          tur=tip, uye=d.ad)
                self.benzer(d.ad, o)
                return H, None
            enaz = sum(1 for g in komut.girdiler if g.varsayilan is None)
            # 5. öğe: türün komutunun girdileri (zorunlular adıyla da verilebilir).
            return "yöntem", (enaz, len(komut.girdiler), H, {g.ad for g in komut.girdiler},
                              komut.girdiler)
        if isinstance(tip, str) and tip.startswith("alan:"):
            uyeler = ALAN.ALANLAR[tip[5:]]["uyeler"]
            if d.ad not in uyeler:
                sade = ascii_katla(kucuk(d.ad)).replace("_", "") if tip[5:] in ALAN.OYUN_ALANLARI else ""
                if sade in ALAN.FARE_ADLARI:                  # oyun.fare.x: kare değil
                    self.tesh("TYD0306", d.ad_b, [f"Farenin (ya da parmağın) yeri {tip[5:]}.fare_x ve {tip[5:]}.fare_y; "
                                                  f"basılı mı diye bakmak için {tip[5:]}.basılı()"], tur=tip[5:], uye=d.ad)
                    return H, None
                o = ALAN.UYE_ESANLAM.get(sade) or oner(d.ad, sorted(uyeler))
                self.tesh("TYD0306", d.ad_b, notlar=[f"\"{o}\" mu demek istedin?"] if o else (),
                          oneriler=[(_konum(d.ad_b), o, f"\"{o}\" yaz")] if o else (),
                          tur=tip[5:], uye=d.ad)
                return H, None
            if isinstance(uyeler[d.ad], str):
                return uyeler[d.ad], None             # değer: matematik.pi
            if d.ad in ALAN.ESZAMANSIZ_UYELER.get(tip[5:], ()):
                d.alan["bekle"] = True        # internet.al ...: EXE / web / npm'de beklenir
            return "yöntem", uyeler[d.ad]
        if tip in ALAN.TURLER:
            yontemler = ALAN.TURLER[tip]
            if d.ad in yontemler and isinstance(yontemler[d.ad], str):
                return yontemler[d.ad], None          # özellik: değeri okunur
            if d.ad not in yontemler:
                sade = ascii_katla(kucuk(d.ad)).replace("_", "")
                if tip in ("nesne", "nesne3b") and (sade in ALAN.BASMA_ESANLAM or sade in ("basili", "basilimi")
                                                    or ALAN.UYE_ESANLAM.get(sade) == "basılı"):
                    self.tesh("TYD0306", d.ad_b, ["Bir nesneye fareyle ya da parmakla basılınca oyun şu komutu çalıştırır: "
                                                  "komut nesneye_basılınca(nesne):"], tur=tip, uye=d.ad)
                    return H, None
                o = oner(d.ad, sorted(yontemler))
                self.tesh("TYD0306", d.ad_b, notlar=[f"\"{o}\" mu demek istedin?"] if o else (),
                          oneriler=[(_konum(d.ad_b), o, f"\"{o}\" yaz")] if o else (),
                          tur=tip, uye=d.ad)
                return H, None
            return "yöntem", yontemler[d.ad]
        yontemler = YONTEMLER.get(tip)
        if yontemler is None:
            return H, None
        if d.ad not in yontemler:
            notlar, oneriler = [], []
            nesne = d.nesne.ad if d.nesne.tur == "Ad" else "..."
            if d.ad in YERLESIKLER:                    # notlar.en_küçük → en_küçük(notlar)
                notlar = [f"Şöyle yaz: {d.ad}({nesne})."]
            else:
                o = oner(d.ad, sorted(yontemler))
                if o:
                    notlar = [f"\"{o}\" mu demek istedin?"]
                    oneriler = [(_konum(d.ad_b), o, f"\"{o}\" yaz")]
            self.tesh("TYD0306", d.ad_b, notlar, oneriler, tur=tip, uye=d.ad)
            return H, None
        return "yöntem", yontemler[d.ad]

    # --------------------------------------------------------------- hesapla
    def komuttan_gecenler(self):
        """hesapla a = f(), f'nin içinde her zaman a'ya bakılıyor: çember komuttan da geçer ("f()" durağı)."""
        def bakilan(d, yerel):
            r = set()
            for x in _alt_dugumler(d):
                if x.tur == "Ad" and x.ad in self.b.hesaplananlar and x.ad not in yerel:
                    r.add(x.ad)
                elif x.tur == "Cagri" and x.hedef.tur == "Ad" and x.hedef.ad in self.b.islevler:
                    r.add(x.hedef.ad + "()")
            return r

        def kosullu(d):
            return any(x.tur == "Ikili" and x.op in ("ve", "veya") for x in _alt_dugumler(d))
        for ad, deger in self.b.hesaplananlar.items():
            if ad in self.hesapla_bagimlilik and not kosullu(deger):
                self.hesapla_bagimlilik[ad] |= bakilan(deger, ())
        for ad, f in self.b.islevler.items():
            bagli = self.hesapla_bagimlilik.setdefault(ad + "()", set())
            for d in f.govde.deyimler:
                if d.tur not in ("Atama", "Yazdir", "IfadeDeyim", "Dondur") or kosullu(d):
                    break                         # eğer'den sonrası her zaman çalışmayabilir
                bagli |= bakilan(d, {g.ad for g in f.girdiler})
                if d.tur == "Dondur":
                    break

    def hesapla_cember(self):
        if self.b.hesaplananlar and self.b.islevler:
            self.komuttan_gecenler()
        durum: Dict[str, int] = {}
        yol: List[str] = []

        def gez(ad):
            durum[ad] = 1
            yol.append(ad)
            for b in sorted(self.hesapla_bagimlilik.get(ad, ())):
                if durum.get(b) == 1:
                    cember = yol[yol.index(b):]
                    ilk = next((i for i, x in enumerate(cember) if x in self.b.hesaplananlar), None)
                    if ilk is None:
                        continue                  # kendini çağıran komut: hesapla ile ilgisi yok
                    cember = cember[ilk:] + cember[:ilk + 1]
                    yer = self.b.hesaplananlar[cember[0]]
                    self.tesh("TYD0403", yer, cember=" → ".join(cember))
                    return True
                if b not in durum and gez(b):
                    return True
            yol.pop()
            durum[ad] = 2
            return False

        for ad in self.hesapla_bagimlilik:
            if ad not in durum and gez(ad):
                return


class _Deger(NamedTuple):
    """Akışta türü kesin bilinen değer. (Bilinmiyorsa None, henüz hesaplanmadıysa _BOS.)"""
    tur: str
    oge: object = None        # listenin bütün öğeleri (_Deger / None: bilinmiyor / _BOS: hiç öğe yok)
    kaynak: object = None     # kullanıcının yazdığı yazı: girdi(...) düğümü ya da "yer" (burada çevrilmeli)


_BOS = _Deger("")
_YALIN = {t: _Deger(t) for t in TURLER | {"işlev", "yöntem", "yerleşik", "modül", "zaman"}}
_SAYI, _YAZI, _MANTIK = _YALIN["sayı"], _YALIN["yazı"], _YALIN["mantık"]
_VERI = {"sayı", "yazı", "mantık", "liste", "sözlük"}
_KOMUT_TURLERI = {"işlev", "yöntem", "yerleşik"}
_KARSILASTIRMA = ("=", "<>", "<", ">", "<=", ">=")
_ISLEMLER = {"-": "çıkarma", "*": "çarpma", "/": "bölme", "%": "kalan"}
# Sorusuna ya da adına bakınca cevabı sayı değil yazı olan girdi: Adın ne?, takma, kod
_YAZI_CEVABI = re.compile(r"(?<![^\W_])(ad|adı[nm]?\w*|isi?m\w*|soyad\w*|takma|kelime\w*|sözcük\w*|harf\w*|yazı\w*|cümle\w*|metin|metn\w*"
                          r"|mesaj\w*|telefon\w*|plaka\w*|takım\w*|meyve\w*|m[ıiuü](?=\s*\?)|şifre\w*|parola\w*|kod\w*|dosya\w*|şehi?r\w*|ülke\w*|renk|reng\w*|hayvan\w*|kullanıcı\w*)(?!\w)")
_SAYI_SORUSU = re.compile(r"(?<![^\W_])(sayı(?!n\b)|kaç(?!ıncı)|rakam|yaş(?!a|gün)|kilo|fiyat|tutar)")
_SAYI_ISTEYEN = {"rastgele", "aralık", "yuvarla", "mutlak"}
_SAF_KOMUTLAR = {"uzunluk", "sayıya", "yazıya", "yuvarla", "mutlak", "en_büyük", "en_küçük", "toplam", "aralık"}
# Listeyi yalnızca okuyan ya da öğesini ekleyen kullanımlar; başka yere verilen listeye ne konduğu bilinemez.
_LISTEYI_OKUYANLAR = {"uzunluk", "toplam", "en_büyük", "en_küçük", "yazıya"}
_OGE_VERENLER = {"öğe", "ilk", "son", "bul"}
_AZAMI_ADIM = 60000


def _oge(v):
    """Listeye konan değer. İçteki listeye sonradan ne eklendiği izlenmez: onun öğeleri bilinmez."""
    if v is None or v is _BOS:
        return v
    return _Deger(v.tur, None, "yer" if v.kaynak is not None else None)


class _CokUzun(Exception):
    pass


def _birles(a, b):
    """İki yoldan gelen değerin ortak türü; ayrıysa None (bilinmiyor)."""
    if a is b or b is _BOS:
        return a
    if a is _BOS:
        return b
    if a is None or b is None or a.tur != b.tur:
        return None
    return _Deger(a.tur, _birles(a.oge, b.oge), a.kaynak or b.kaynak)


def _sayi_yazisi(s) -> bool:
    return re.fullmatch(r"\s*[+-]?\d+([.,]\d+)?\s*", s) is not None


def _alt_dugumler(d):
    yield d
    for c in d.parcalar if d.tur == "Bicimli" else d.cocuklar:
        if isinstance(c, Dugum):
            yield from _alt_dugumler(c)


def _cagri_var(d) -> bool:
    return any(x.tur == "Cagri" for x in _alt_dugumler(d))


class _Akis:
    """Değerlerin türünü programın akışını izleyerek bulur (tahmin = 0, döngüde tahmin = girdi(...)).

    Denetçinin tür çıkarımı bir adın bütün atamalarına birden bakar; burada her satırda adın o an
    tuttuğu değer bilinir. Yalnızca KESİN türler tutulur: ayrı yollardan ayrı türler geliyorsa,
    komutlar değeri değiştirebiliyorsa ya da liste başka yere verildiyse tür bilinmez, susulur."""

    def __init__(self, den: "Denetci"):
        self.den, self.b, self.t = den, den.b, []
        self.genel: Dict[str, object] = {}       # program değeri → bütün atamalarının ortak türü
        self.donus: Dict[object, object] = {}    # komut adı ya da (tür, komut) → cevabının türü
        self.ogeler: Dict[tuple, object] = {}    # (komutun kimliği ya da None, liste adı) → öğe türü
        self.ortak: Set[str] = set(self.b.baglar).union(*self.b.islev_globalleri.values())
        self.sahipler: Dict[int, object] = {}    # nesnenin üyesi (kedi.can) → nesnenin türü (IDE araçları bakar)
        self.moduller = {ad: den.program.turler.get(ad, H) for ad, *_ in self.b.alanlar + self.b.moduller
                         if ad not in self.b.program_degerleri}
        self.kacan: Set[tuple] = set()           # başka yere verilen listeler
        self.karisik: Set[int] = set()           # liste(1, "a"): hem sayı hem yazı tutan listeler
        self.kosullular: Optional[Set[int]] = None       # belki hiç çalışmayacak düğümler (kosullu)
        self.disaridan: Set[Tuple[str, str]] = set()     # kt.kdv = ...: kitaplığın değiştirilen değerleri
        self.yazi_gibi: Set[str] = set()         # c = "çık": yazı olarak da karşılaştırılan adlar
        self.islev = None                        # içinde olunan komut, olay ya da test
        self.golge: Set[str] = set()             # program değeriyle aynı adlı girdiler
        self.donusler: list = []
        self.donguler: List[tuple] = []          # açık döngülerin (dur, sonraki) durumları
        self.izler: List[dict] = []              # dene bloklarında verilen değerler
        self.adim = 0
        self.degisti = False
        self.nedenler: Dict[tuple, set] = {}     # TYD0301'in yeri → sayıya çevrilmesi unutulan girdi(...)'ler
        self.okunan: Set[tuple] = set()          # bu gezmede bakılan ortak türler
        self.dene_ici = 0
        self.dene_var = None                     # programda dene var mı (bir kez bakılır)
        self.son_imza = None                     # son bakılan nesne komutunun imzası
        self.ekranda = False                     # pencere ya da hesapla: değerlerin o anki hâli bilinmez
        self.cevap_yok = self.yazi_komutu = None         # son bakılan çağrı: cevap vermiyor / yazıdan yazı yapıyor
        self.cevapsiz_tur = ""                   # cevap_yok hangi türün komutu
        self.on_tara(den.agac, None)

    # ------------------------------------------------------------ hazırlık
    def on_tara(self, d, islev):
        """Hangi listeler başka yere veriliyor, hangi adlar yazıyla karşılaştırılıyor?"""
        tur = d.tur
        if tur == "Ad":
            self.kacan.add(self.anahtar(d.ad, islev))
            return
        atla = ()
        if tur in ("Islev", "Olay", "Zamanlayici", "Test", "OgeTanim"):
            islev = d
        elif tur == "Cagri":
            h = d.hedef
            if h.tur == "Uye" and h.nesne.tur == "Ad" and h.ad in YONTEMLER["liste"]:
                atla = (h,)
            elif h.tur == "Ad":
                atla = (h,) + (tuple(d.argumanlar) if h.ad in _LISTEYI_OKUYANLAR and h.ad not in self.b.islevler else ())
        elif tur == "Uye":
            atla = (d.nesne,)
            if d.nesne.tur == "Ad" and d.ad in YONTEMLER["yazı"]:
                self.yazi_gibi.add(d.nesne.ad)
        elif tur == "Atama":
            atla = (d.hedef,)
            if d.hedef.tur == "Uye" and d.hedef.nesne.tur == "Ad":
                self.disaridan.add((d.hedef.nesne.ad, d.hedef.ad))
        elif tur in ("Her", "EkranHer"):
            atla = (d.liste,)
        elif tur == "Yazdir":
            atla = tuple(d.degerler)
        elif tur == "Dondur" and d.deger is not None and d.deger.tur == "Ad" \
                and d.deger.ad not in self.b.program_degerleri:
            atla = (d.deger,)                    # komutun kendi listesi: komut bitince başka tutan kalmaz
        elif tur == "Ikili":
            atla = (d.sol, d.sag)
            if d.op in ("=", "<>"):
                for x, y in ((d.sol, d.sag), (d.sag, d.sol)):
                    if x.tur == "Ad" and y.tur == "Yazi" and not _sayi_yazisi(y.deger):
                        self.yazi_gibi.add(x.ad)
        for c in d.parcalar if tur == "Bicimli" else d.cocuklar:
            if isinstance(c, Dugum) and not (c.tur == "Ad" and (tur == "Bicimli" or any(c is a for a in atla))):
                self.on_tara(c, islev)

    def anahtar(self, ad, islev):
        yerel = islev is not None and (ad not in self.b.program_degerleri or any(
            g.ad == ad for g in islev.alan.get("girdiler", ())))
        return (id(islev) if yerel else None, ad)

    def calistir(self) -> bool:
        """Program, komutların ve ortak değerlerin türleri değişmez olana kadar gezilir; son gezmenin
        teşhisleri geçerlidir. Çok karışıksa hiçbir şey söylenmez."""
        eski, self.den.t = self.den.t, self.t
        eski_benzer, self.den.benzerler = self.den.benzerler, []
        try:
            for _ in range(8):
                self.degisti = False
                self.okunan.clear()
                self.karisik.clear()
                del self.t[:]
                self.program()
                if not self.degisti:
                    return True
        except _CokUzun:
            pass
        finally:
            self.den.t, self.den.benzerler = eski, eski_benzer
        del self.t[:]
        self.genel, self.donus = {}, {}
        return False

    def kat(self, tablo, anahtar, v):
        eski = tablo.get(anahtar, _BOS)
        yeni = _birles(eski, v)
        if yeni != eski:
            tablo[anahtar] = yeni
            if (id(tablo), anahtar) in self.okunan:      # daha önce eski türüne bakılmıştı: yeniden gezilir
                self.degisti = True

    def bak(self, tablo, anahtar):
        self.okunan.add((id(tablo), anahtar))
        return tablo.get(anahtar, _BOS)

    # ------------------------------------------------------------ program
    def program(self):
        env = {}
        for d in self.den.agac.deyimler:
            tur = d.tur
            if tur == "Islev":
                self.komut(d, d.ad)
            elif tur == "TurTanim":
                for k in d.komutlar:
                    self.komut(k, (d.ad, k.ad), bu=d.ad)
            elif tur == "Test":
                self.blok(d, {}, {})
            elif tur in ("Hesapla", "OgeTanim", "Pencere"):
                self.ekranda = True
                if tur == "Hesapla":
                    v = self.kullanilan(d.deger, {})
                    self.kat(self.genel, d.ad, v)
                    self.kat(self.ogeler, (None, d.ad), v.oge if v and v.tur == "liste" else None)
                elif tur == "OgeTanim":
                    self.golge = {g.ad for g in d.girdiler}
                    self.ekran(d.govde.deyimler, dict.fromkeys(self.golge))
                    self.golge = set()
                else:
                    if d.baslik is not None:
                        self.gosterilen(d.baslik, self.deger(d.baslik, {}))
                    self.ayarlar(d.ayarlar, {})
                    self.ekran(d.govde.deyimler, {})
                self.ekranda = False
            elif env is not None:
                env = self.deyim(d, env)

    def komut(self, d, anahtar, bu=None):
        env = {g.ad: self.tip_degeri(g.tip, g.alan.get("ogeler")) for g in d.girdiler}
        for ad, v in env.items():
            if v is None or v.tur == "liste":
                self.kat(self.ogeler, (id(d), ad), v and v.oge)
        if bu is not None:
            env["bu"] = _Deger(bu)
        donusler = self.blok(d, env, env)
        v = _BOS
        for x in donusler:
            v = _birles(v, x)
        if not donusler:
            v = None
        elif v is None and d.donus is not None:
            v = self.tip_degeri(d.donus)
        elif v is not None and v.kaynak is not None:
            v = v._replace(kaynak="yer")          # komut başka yerde de çağrılır: cevabı orada çevrilir
        self.kat(self.donus, anahtar, v)

    def blok(self, d, env, golge):
        """Komut, olay, zamanlayıcı ya da test: kendi adları olan ayrı bir blok."""
        eski = self.islev, self.golge, self.donusler, self.donguler, self.izler, self.dene_ici
        self.islev, self.golge = d, self.golge | set(golge)
        self.donusler, self.donguler, self.izler, self.dene_ici = [], [], [], 0
        self.govde(d.govde.deyimler, dict(env))
        sonuc = self.donusler
        self.islev, self.golge, self.donusler, self.donguler, self.izler, self.dene_ici = eski
        return sonuc

    def tip_degeri(self, tip, ogeler=None, on=""):
        if tip is None or tip == H:
            return None
        if tip in _VERI:
            oge = self.tip_degeri(ogeler[0].metin, None, on) if ogeler and tip == "liste" else None
            return _Deger(tip, oge)
        return _Deger(on + tip) if self.den.tur_bul(on + tip) is not None else None

    # ------------------------------------------------------------ deyimler
    def govde(self, deyimler, env):
        for d in deyimler:
            if env is None:
                return None                       # ver / dur'dan sonrası çalışmaz
            env = self.deyim(d, env)
        return env

    def deyim(self, d, env):
        self.adim += 1
        if self.adim > _AZAMI_ADIM:
            raise _CokUzun()
        f = getattr(self, "d_" + d.tur, None)
        return f(d, env) if f is not None else env

    def d_Atama(self, d, env):
        v = self.kullanilan(d.deger, env, d)
        h = d.hedef
        if h.tur == "Ad":
            self.biriken_yazi(d, env)
            self.ata(h.ad, v, env)
        elif h.tur == "Uye":
            self.alana_ata(d, h, v, env)
        return env

    def ata(self, ad, v, env):
        if v is not None and v.tur == "liste":
            self.kat(self.ogeler, self.yeri(ad), v.oge)
        elif v is None:
            self.kat(self.ogeler, self.yeri(ad), None)
        env[ad] = v
        if ad in self.b.program_degerleri and ad not in self.golge:
            self.kat(self.genel, ad, v)
        for iz in self.izler:
            iz[ad] = _birles(iz.get(ad, _BOS), v)

    def yeri(self, ad):
        yerel = self.islev is not None and (ad not in self.b.program_degerleri or ad in self.golge)
        return (id(self.islev) if yerel else None, ad)

    def alana_ata(self, d, h, v, env):
        n = self.deger(h.nesne, env)
        self.sahipler[id(h)] = _birles(self.sahipler.get(id(h), _BOS), n)
        tanim = self.den.tur_bul(n.tur) if n else None
        if tanim is None:
            if n and n.tur in ALAN.TURLER and h.ad not in ALAN.TURLER[n.tur]:
                self.den.tur_uyesi(h, n.tur)
            return
        a = next((a for a in tanim.alanlar if a.ad == h.ad), None)
        if a is None:
            if any(k.ad == h.ad for k in tanim.komutlar):
                self.den.tesh("TYD0313", h.ad_b, ad=h.ad)
            else:
                self.den.tur_uyesi(h, n.tur)
        elif a.tip in _VERI and v and v.tur != a.tip and v.tur in _VERI and not self.dene_ici:
            self.den.tesh("TYD0314", d.deger, *self.care(d.deger, v, a.tip), ad=h.ad, beklenen=a.tip, verilen=v.tur)

    def d_Yazdir(self, d, env):
        for x in d.degerler:
            self.gosterilen(x, self.kullanilan(x, env, d))
        return env

    def d_IfadeDeyim(self, d, env):
        x = d.ifade
        v = self.deger(x, env)
        if x.tur == "Cagri":
            if x.hedef.tur == "Ad" and x.hedef.ad == "hata_ver" and x.hedef.ad not in self.b.islevler:
                return None
            self.sonucu_atilan(x)
        elif v and v.tur in _KOMUT_TURLERI:
            self.gosterilen(x, v)
        elif not _cagri_var(x):
            self.ise_yaramaz(x)
        return env

    def d_Dondur(self, d, env):
        v = _YALIN["yok"]
        if d.deger is not None:
            v = self.deger(d.deger, env)
            x = d.deger
            if x is self.cevap_yok and x.hedef.ad in ("sırala", "ters"):
                self.cevapsiz(x, d)               # ver l.ekle(3) zararsızdır; burada sıralı liste istenmiştir
        self.donusler.append(v)
        return None

    def d_Dur(self, d, env):
        if self.donguler:
            self.donguler[-1][0].append(env)
        return None

    def d_Sonraki(self, d, env):
        if self.donguler:
            self.donguler[-1][1].append(env)
        return None

    def d_Dogrula(self, d, env):
        self.kosul(d.kosul, env)
        return env

    def d_Eger(self, d, env):
        cikis = []
        for kosul, g in d.kollar:
            if kosul is not None:
                self.kosul(kosul, env)
            cikis.append(self.govde(g.deyimler, dict(env)))
        if d.kollar[-1][0] is not None:
            cikis.append(env)
        return self.birlestir(cikis)

    def d_Dene(self, d, env):
        iz = {}
        self.izler.append(iz)
        self.dene_ici += 1
        son = self.govde(d.govde.deyimler, dict(env))
        self.dene_ici -= 1
        self.izler.pop()
        # Blok herhangi bir satırında durabilir: verilen değerlerin hepsi olası.
        olmazsa = {ad: v if ad not in iz else _birles(v, iz[ad]) for ad, v in env.items() if ad not in self.ortak}
        olmazsa.update({ad: v for ad, v in iz.items() if ad not in env and ad not in self.ortak}, hata=_YAZI)
        return self.birlestir([son, self.govde(d.hata_govde.deyimler, olmazsa)])

    def d_Tekrar(self, d, env):
        v = self.kullanilan(d.sayi, env)
        if v and v.tur != "sayı" and v.tur in _VERI and self.soylenir(v):
            notlar, oneriler = self.care(d.sayi, v, "sayı")
            if not notlar and v.tur == "yazı":
                notlar, oneriler = self.tirnaksiz_hali(d.sayi)
            self.den.tesh("TYD0307", d.sayi, notlar, oneriler, tur=v.tur)
        return self.dongu(d, env)

    def d_Her(self, d, env):
        v = self.kullanilan(d.liste, env)
        oge = self.oge_degeri(v)
        return self.dongu(d, env, lambda e: self.ata(d.degisken, oge, e))

    def d_Iken(self, d, env):
        return self.dongu(d, env, kosul=d.kosul)

    def dongu(self, d, env, basla=None, kosul=None):
        """Döngünün başına önceki turdan da gelinir: baştaki türler değişmez olana kadar gezilir."""
        bas, isaret = env, len(self.t)
        for tur in range(5):
            del self.t[isaret:]
            self.donguler.append(([], []))
            if kosul is not None:
                self.kosul(kosul, bas)
            ic = dict(bas)
            if basla is not None:
                basla(ic)
            son = self.govde(d.govde.deyimler, ic)
            durlar, sonrakiler = self.donguler.pop()
            geri = self.birlestir([son] + sonrakiler)
            yeni = bas if geri is None else {**{ad: v for ad, v in geri.items() if ad not in self.ortak}, **{
                ad: _birles(v, geri.get(ad, v)) for ad, v in bas.items() if ad in geri or ad not in self.ortak}}
            if tur == 3:                          # hâlâ oturmadıysa değişenlerin türü bilinmez
                yeni = {ad: v if bas.get(ad, _BOS) == v else None for ad, v in yeni.items()}
            if yeni == bas:
                break
            bas = yeni
        else:
            raise _CokUzun()
        if kosul is not None and geri is not None:
            self.kosul(kosul, dict(geri))         # tahmin <> gizli iken: ikinci turda tahmin artık yazı
        sonsuz = kosul is not None and kosul.tur == "Sabit" and kosul.deger is True
        return self.birlestir(durlar + ([] if sonsuz else [bas, geri]))

    def birlestir(self, durumlar):
        durumlar = [e for e in durumlar if e is not None]
        if not durumlar:
            return None
        r = dict(durumlar[0])
        for e in durumlar[1:]:
            for ad, v in e.items():
                r[ad] = _birles(r[ad], v) if ad in r else v
        for ad in self.ortak:                     # bir yolda komut çağrıldı: değer genel türüne döndü
            if ad in r and any(ad not in e for e in durumlar):
                del r[ad]
        return r

    # ------------------------------------------------------------ ekran
    def ekran(self, ogeler, env):
        for d in ogeler:
            tur = d.tur
            if tur == "Oge":
                bagli = AS.OGELER.get(d.ad, (None, False))[1]
                if d.deger is not None and not bagli and AS.OGELER.get(d.ad, ("yazı",))[0] != "yazı":
                    self.oge_listesi(d, self.kullanilan(d.deger, env))
                elif d.deger is not None and not bagli:
                    self.gosterilen(d.deger, self.kullanilan(d.deger, env))
                elif bagli and d.deger is not None and d.deger.tur == "Ad":
                    v = {"giriş": _Deger("yazı", None, "yer"), "kaydırıcı": _SAYI}.get(d.ad, _MANTIK)
                    if d.ad == "seçim":             # seçilen, seçeneklerden biridir
                        s = next((a.deger for a in d.ayarlar if a.ad == "seçenekler"), None)
                        v = self.oge_degeri(self.deger(s, env)) if s is not None else None
                    if d.ad != "tarih_seç":         # tarih, değerin kendi türünde kalır
                        self.kat(self.genel, d.deger.ad, v)
                self.ayarlar(d.ayarlar, env)
                if not bagli and AS.baglanan(d) is not None:
                    self.kat(self.genel, AS.baglanan(d).ad, _SAYI)
                if d.govde is not None:
                    self.ekran(d.govde.deyimler, env)
            elif tur == "Olay":
                self.blok(d, env, env)
            elif tur == "Zamanlayici":
                if d.sure is not None:
                    self.deger(d.sure, env)
                self.blok(d, env, env)
            elif tur == "OgeCagri":
                self.oge_cagrisi(d, env)
                if d.govde is not None:
                    self.ekran(d.govde.deyimler, env)
            elif tur == "EkranEger":
                for kosul, g in d.kollar:
                    if kosul is not None:
                        self.kosul(kosul, env)
                    self.ekran(g.deyimler, env)
            elif tur == "EkranHer":
                oge = self.oge_degeri(self.kullanilan(d.liste, env))
                golge, self.golge = self.golge, self.golge | {d.degisken}
                self.ekran(d.govde.deyimler, dict(env, **{d.degisken: oge}))
                self.golge = golge
            elif tur == "EkranTekrar":
                self.deger(d.sayi, env)
                self.ekran(d.govde.deyimler, env)

    def ayarlar(self, ayarlar, env):
        for a in ayarlar:
            if a.ad == "stil":
                if a.deger is not None and a.deger.tur == "Uye":     # stil kit.başlık
                    self.den.kitaplik_uyesi_yok(a.deger)
            elif a.deger is not None and a.sabit is None:
                self.kullanilan(a.deger, env)

    def oge_listesi(self, d, v):
        """tablo puan, ilerleme "40": değerin türü yanlış (kesin bilinen türlerde)."""
        beklenen = AS.OGELER[d.ad][0]
        if v and beklenen and v.tur in _VERI and v.tur != beklenen and self.soylenir(v):
            self.den.tesh("TYD0568", d.deger, oge=d.ad, beklenen=f"bir {beklenen}", verilen=v.tur, ornek=AS.ORNEKLER[d.ad])

    def oge_cagrisi(self, d, env):
        """kit.Kart(...): öğe kitaplıktaysa girdi sayısı ve adları burada denetlenir."""
        c = d.cagri
        for a in list(c.argumanlar) + [a for _ab, a in c.adli or ()]:
            self.deger(a, env)
        if c.hedef.tur == "Uye" and c.hedef.nesne.tur == "Ad":
            k = self.kitaplik(c.hedef.nesne.ad)
            if k is not None and c.hedef.ad in k.ogeler:
                self.den.komut_cagrisi(c, k.ogeler[c.hedef.ad], c.adli or [], "yok")
            elif k is not None:
                self.den.kitaplik_uyesi_yok(c.hedef)

    # ------------------------------------------------------------ değerler
    def deger(self, d, env):
        f = getattr(self, "i_" + d.tur, None)
        return f(d, env) if f is not None else None

    def kullanilan(self, d, env, deyim=None):
        """Sonucu bir yerde kullanılan değer: cevap vermeyen komut burada "yok" verir."""
        v = self.deger(d, env)
        if d is self.cevap_yok:
            self.cevapsiz(d, deyim)
        return v

    def i_Sayi(self, d, env):
        return _SAYI

    def i_Yazi(self, d, env):
        return _YAZI

    def i_Bicimli(self, d, env):
        for p in d.parcalar:
            if isinstance(p, Dugum):
                self.gosterilen(p, self.kullanilan(p, env))
        return _YAZI

    def i_Sozluk(self, d, env):
        for k, v in d.ciftler:
            self.deger(k, env)
            self.kullanilan(v, env)
        return _YALIN["sözlük"]

    def i_Sabit(self, d, env):
        return _YALIN["yok"] if d.deger is None else _MANTIK

    def i_Paren(self, d, env):
        return self.deger(d.ic, env)

    def i_Tekli(self, d, env):
        self.deger(d.ic, env)
        return _SAYI if d.op == "-" else _MANTIK

    def i_Ad(self, d, env):
        ad = d.ad
        v = self.adin_degeri(ad, env)
        if v and v.tur == "liste":
            yer = self.yeri(ad)
            return _Deger("liste", None if yer in self.kacan else self.bak(self.ogeler, yer))
        return v

    def adin_degeri(self, ad, env):
        if ad in env:
            return env[ad]
        if ad in self.b.program_degerleri and ad not in self.golge:
            if self.islev is None and ad not in self.ortak and not self.ekranda:
                return None                       # en üstte daha değer almamış
            return self.bak(self.genel, ad)
        if ad in self.moduller:
            return _Deger(self.moduller[ad])
        if ad in self.b.hesaplananlar:
            self.disari_cagri(env)                # hesabın çağırdığı komut değer değiştirebilir
            return self.bak(self.genel, ad)
        if ad in self.b.islevler or ad in self.b.turler:
            return _YALIN["işlev"]
        return _YALIN["yerleşik"] if ad in YERLESIKLER else None

    def i_Ikili(self, d, env):
        sol, sag = self.kullanilan(d.sol, env), self.kullanilan(d.sag, env)
        op = d.op
        if op in ("ve", "veya"):
            return _MANTIK
        if op in _KARSILASTIRMA:
            self.karsilastirma(d, sol, sag)
            return _MANTIK
        if sol is _BOS or sag is _BOS:
            return _BOS
        if op == "+":
            for x, v in ((d.sol, sol), (d.sag, sag)):
                self.gosterilen(x, v)
            if sol and sol.tur == "yazı" or sag and sag.tur == "yazı":
                for x, v, w in ((d.sol, sol, sag), (d.sag, sag, sol)):
                    if v and w and v.tur == "yazı" and v.kaynak is not None and w.tur == "sayı" and not self.yazi_cevabi(x, v):
                        self.toplanmaz(d, x, v)
                if self.sayi_sorusu(d.sol, sol) and self.sayi_sorusu(d.sag, sag) and d.sol.alan.get("ad") != d.sag.alan.get("ad"):
                    notlar = [n for x, v in ((d.sol, sol), (d.sag, sag)) for n in self.care(x, v, "sayı")[0]]
                    self.den.tesh("TYD0931", d, [f"Toplamak istiyorsan: {notlar[0]}."] + [
                        n.replace("girdi(...) her zaman yazı verir; ", "") for n in notlar[1:]])
                return _YAZI
            if sol and sag and sol.tur == sag.tur and sol.tur in ("sayı", "liste"):
                return _Deger("liste", _birles(sol.oge, sag.oge)) if sol.tur == "liste" else _SAYI
            return None
        bolen = d.sag
        while bolen.tur == "Paren":
            bolen = bolen.ic
        if op in ("/", "%") and bolen.tur == "Sayi" and bolen.deger == 0 and (not sol or sol.tur == "sayı") \
                and not self.hata_bekleniyor():
            self.den.tesh("TYD0322", d, islem=op)
        if not sol or not sag:
            return None
        if sol.tur == sag.tur == "sayı":
            return _SAYI
        if self.verili(sol) and self.verili(sag):
            self.islem_yanlisi(d, sol, sag, _ISLEMLER.get(op, op))
            return _BOS                           # program burada durur: sonuç hiç oluşmaz
        return None

    def hata_bekleniyor(self) -> bool:
        """dene'nin içinde ya da dene'den çağrılabilecek bir komutta hata bilerek bekleniyor olabilir."""
        if self.dene_var is None:
            self.dene_var = any(x.tur == "Dene" for x in _alt_dugumler(self.den.agac))
        return bool(self.dene_ici) or self.dene_var and self.islev is not None

    def toplanmaz(self, d, x, v):
        """Yan yana yazmak bilerek de istenmiş olabilir (tuş takımı): çare yalnızca toplamak isteyen içindir."""
        notlar, oneriler = self.care(x, v, "sayı")
        self.den.tesh("TYD0931", d, [f"Toplamak istiyorsan: {n}" for n in notlar], oneriler)

    def sayi_sorusu(self, x, v) -> bool:
        """a = girdi("Birinci sayı: "): değerin tek kaynağı, açıkça sayı soran bir girdi."""
        return bool(v) and v.tur == "yazı" and isinstance(v.kaynak, Dugum) and not self.yazi_cevabi(x, v) and any(
            a.tur == "Yazi" and _SAYI_SORUSU.search(kucuk(a.deger)) for a in v.kaynak.argumanlar)

    def yazi_cevabi(self, x, v) -> bool:
        """ad = girdi("Adın? ") ... ad + 1: cevap büyük olasılıkla sayı değil; yan yana yazmak istenmiş olabilir."""
        while x.tur == "Paren":
            x = x.ic
        ad, sorular = x.alan.get("ad") if x.tur == "Ad" else None, []
        if isinstance(v.kaynak, Dugum):
            sorular = [a.deger for a in v.kaynak.argumanlar if a.tur == "Yazi"]
            ad = ad or self.den.girdi_adlari.get(id(v.kaynak.hedef))
        if any(re.search(r"(?<![^\W_])(kaç|sayısı)", kucuk(y)) for y in sorular):      # Kaç harf?, Takımda kaç kişi var?
            return ad in self.yazi_gibi
        return ad in self.yazi_gibi or any(_YAZI_CEVABI.search(kucuk(y)) for y in sorular + [ad or ""])

    def biriken_yazi(self, d, env):
        """toplam_ = 0 ... toplam_ = toplam_ + n, n = girdi(...): 0'dan başlayan toplama yazı ekleniyor"""
        x, ad = d.deger, d.hedef.ad
        if x.tur != "Ikili" or x.op != "+" or x.sol.tur != "Ad" or x.sol.ad != ad or x.sag.tur not in ("Ad", "Cagri"):
            return
        ilkler = [a for a in self.den.atamalari().get(ad, ()) if a is None or not any(
            y.tur == "Ad" and y.ad == ad for y in _alt_dugumler(a))]
        if ilkler and all(a is not None and a.tur == "Sayi" for a in ilkler):
            v = self.deger(x.sag, env)
            if v and v.tur == "yazı" and v.kaynak is not None:
                self.toplanmaz(x, x.sag, v)

    def verili(self, v) -> bool:
        return v.tur in _VERI or self.den.tur_bul(v.tur) is not None

    def karsilastirma(self, d, sol, sag):
        if not sol or not sag or not self.verili(sol) or not self.verili(sag):
            return
        if d.op in ("=", "<>"):
            if {sol.tur, sag.tur} == {"yazı", "sayı"} and not {d.sol.tur, d.sag.tur} <= {"Yazi", "Sayi"}:
                self.hic_esit_olmaz(d, d.sol if sol.tur == "yazı" else d.sag, sol if sol.tur == "yazı" else sag)
        elif not (sol.tur == sag.tur and sol.tur in ("sayı", "yazı")):
            self.islem_yanlisi(d, sol, sag, "karşılaştırma")

    def islem_yanlisi(self, d, sol, sag, islem):
        if not self.soylenir(sol, sag):
            return
        notlar, oneriler = (), ()
        if {sol.tur, sag.tur} <= {"sayı", "yazı"}:
            careler = [self.care(x, v, "sayı") for x, v in ((d.sol, sol), (d.sag, sag)) if v.tur == "yazı"]
            notlar = [n for c in careler for n in c[0]]
            notlar = [n + "." for n in notlar[:-1]] + notlar[-1:]
            oneriler = careler[0][1] if len(careler) == 1 else ()
            if all(isinstance(v.kaynak, Dugum) for v in (sol, sag) if v.tur == "yazı") and not {
                    d.sol.alan.get("ad"), d.sag.alan.get("ad")} & self.yazi_gibi:
                self.nedenler[_konum(d)[:2]] = {id(v.kaynak) for v in (sol, sag) if v.tur == "yazı"}
        self.den.tesh("TYD0301", d, notlar, oneriler, sol=sol.tur, sag=sag.tur, islem=islem)

    def hic_esit_olmaz(self, d, yazi, v):
        notlar, oneriler = self.care(yazi, v, "sayı")
        if not notlar and yazi.tur != "Yazi":     # c = "çık": orada çevrilecek bir sayı yok
            notlar = ["Yazıyı sayıya çevirmek için sayıya(...) kullan."]
        self.den.tesh("TYD0910", d, notlar, oneriler)

    def care(self, d, v, beklenen):
        """Yazı olan değer nerede, nasıl sayı yapılır: (notlar, öneriler)."""
        while d.tur == "Paren":
            d = d.ic
        if beklenen != "sayı" or v.tur != "yazı":
            return (), ()
        if d.tur == "Yazi" and _sayi_yazisi(d.deger):
            sayi = d.deger.strip().replace(",", ".")
            return [f"Sayıları tırnaksız yaz: {sayi}"], [(_konum(d), sayi, f"Şöyle yaz: {sayi}")]
        g = v.kaynak
        if g is None:
            return (), ()
        ad = None if g == "yer" else self.den.girdi_adlari.get(id(g.hedef))
        if g == "yer" or {ad, d.alan.get("ad")} & self.yazi_gibi:
            yeni = f"sayıya({metne_dok(d).strip()})"
            return [f"Kullanıcının yazdığı her zaman yazıdır; burada şöyle yaz: {yeni}"], \
                [(_konum(d), yeni, f"Şöyle yaz: {yeni}")]
        yeni = f"sayıya({metne_dok(g).strip()})"
        satir, yer = g.ilk().satir, _konum(d)[0]
        tam = f"{ad} = {yeni}" if ad is not None else yeni
        nerede = f"{satir}. satırda" if satir != yer else "burada"
        return [f"girdi(...) her zaman yazı verir; {nerede} şöyle yaz: {tam}"], \
            [(_konum(g), yeni, f"Şöyle yaz: {tam}")]

    def kosul(self, d, env):
        v = self.kullanilan(d, env)
        if v and v.tur != "mantık" and self.verili(v) and self.soylenir(v):
            self.den.tesh("TYD0302", d, tur=v.tur)

    def oge_degeri(self, v):
        if v is _BOS:
            return _BOS
        if v and v.tur == "yazı":
            return _YAZI
        return v.oge if v and v.tur == "liste" else None

    # ------------------------------------------------------------ üyeler ve çağrılar
    def kitaplik(self, ad):
        """Yanlışı olmayan TYD kitaplığının denetçisi (tanımları ve türleri)."""
        k = self.den.kitapliklar.get(ad) if ad in self.moduller else None
        return k.den.b if k is not None and k.hata is None and k.den is not None else None

    def kitapliktan(self, ad, v):
        """Kitaplıktaki değerin türü burada takma adıyla anılır: Ürün → kt.Ürün."""
        if not v or v is _BOS:
            return None
        tur = f"{ad}.{v.tur}" if self.den.tur_bul(f"{ad}.{v.tur}") is not None else v.tur
        oge = self.kitapliktan(ad, v.oge) if isinstance(v.oge, _Deger) else None
        return _Deger(tur, oge, "yer" if v.kaynak is not None else None)

    def i_Uye(self, d, env):
        if d.nesne.tur == "Ad" and d.nesne.ad not in env:
            ad, k = d.nesne.ad, self.kitaplik(d.nesne.ad)
            if k is not None:
                if d.ad in k.islevler or d.ad in k.turler:
                    return _YALIN["işlev"]
                if (ad, d.ad) in self.disaridan or any(
                        d.ad == x for t in self.den.kitapliklar.values() if t.den for _a, x in t.den.akis.disaridan):
                    return None                   # başka bir kitaplık da değiştiriyor olabilir
                v = self.kitapliktan(ad, self.den.kitapliklar[ad].den.akis.genel.get(d.ad))
                return v._replace(oge=None) if v else None      # listesine burada başka öğe eklenebilir
        n = self.kullanilan(d.nesne, env)
        self.sahipler[id(d)] = _birles(self.sahipler.get(id(d), _BOS), n)
        if n is None or n is _BOS:
            return n
        tip, imza = self.uye(d, n)
        if imza is not None:
            self.son_imza = imza
            return _YALIN["yöntem"]
        if self.den.tur_bul(n.tur) is not None:
            a = next((a for a in self.den.tur_bul(n.tur).alanlar if a.ad == d.ad), None)
            return self.tip_degeri(a.tip, a.alan.get("ogeler"), n.tur[:n.tur.rfind(".") + 1]) if a is not None else None
        return _Deger(tip) if tip != H else None

    def uye(self, d, n):
        """(tür, imza): denetçinin tablolarından; bilinmeyen türde (H, None)."""
        if n.tur in _VERI or n.tur in ALAN.TURLER or n.tur.startswith("alan:") or self.den.tur_bul(n.tur) is not None:
            isaret = len(self.t)
            sonuc = self.den.tur_uyesi(d, n.tur)
            if n.tur in ("sayı", "mantık") and not self.hata_bekleniyor():
                self.den.tesh("TYD0306", d.ad_b, [self.sayi_uyesi(d, n.tur)], tur=n.tur, uye=d.ad)
            if not self.soylenir(n):
                del self.t[isaret:]
            return sonuc
        return H, None

    @staticmethod
    def sayi_uyesi(d, tur) -> str:
        """x = 5, x.büyük(): sayının noktadan sonra yazılan komutu olmaz."""
        x, ad = metne_dok(d.nesne).strip(), d.ad
        if tur == "sayı" and ad in ("yuvarla", "mutlak", "yazıya"):
            return f"Şöyle yaz: {ad}({x})"
        if ad in YONTEMLER["yazı"]:
            return f"{ad} yazılar içindir. Yazıya çevirip kullanmak için şöyle yaz: yazıya({x}).{ad}(" \
                   + (")" if YONTEMLER["yazı"][ad][0] == 0 else "...)")
        if ad in ("uzunluk", "boy", "length") and tur == "sayı":
            return f"Kaç basamaklı olduğunu bulmak için şöyle yaz: uzunluk(yazıya({x}))"
        if ad in YONTEMLER["liste"]:
            return f"{ad} listeler içindir; {x} ise {'bir sayı' if tur == 'sayı' else 'doğru ya da yanlış'}."
        return f"Değerin kendisi için yalnızca {x} yaz."

    def soylenir(self, *degerler) -> bool:
        """dene'nin içinde hata bilerek bekleniyor olabilir: yalnızca girdi(...) ve kitaplık türü söylenir."""
        return not self.dene_ici or any(v.kaynak is not None or v.tur in self.den.dis_turler for v in degerler)

    def i_Cagri(self, d, env):
        h, adli = d.hedef, d.adli or []
        arg = [self.kullanilan(a, env) for a in d.argumanlar]
        adtur = [self.kullanilan(a, env) for _ab, a in adli]
        if h.tur == "Ad":
            ad = h.ad
            if ad in env or ad in self.b.program_degerleri or ad in self.moduller:
                self.disari_cagri(env)
                return None
            if ad in self.b.turler:
                self.kurucu(d, self.b.turler[ad], arg, adtur)
                if any(a.varsayilan is not None and _cagri_var(a.varsayilan) for a in self.b.turler[ad].alanlar):
                    self.disari_cagri(env)
                return _Deger(ad)
            if ad in self.b.islevler:
                self.girdi_turleri(d, self.b.islevler[ad], arg, adtur)
                self.disari_cagri(env)
                return self.bak(self.donus, ad)
            return self.hazir(d, ad, arg, adtur)
        if h.tur != "Uye":
            self.deger(h, env)
            self.disari_cagri(env)
            return None
        if h.nesne.tur == "Ad" and h.nesne.ad not in env and self.kitaplik(h.nesne.ad) is not None:
            return self.kitaplik_cagrisi(d, h.nesne.ad, arg, adtur, env)
        n = self.kullanilan(h.nesne, env)
        if n is _BOS:
            return _BOS
        if n is None or n.tur in _KOMUT_TURLERI:
            if n is None and h.ad in ("sırala", "ters", "ekle_başa") and not self.b.kopruler \
                    and not self.turde_var(h.ad) and "python" not in self.moduller.values():
                self.cevap_yok, self.cevapsiz_tur = d, "liste"       # komut f(l): k = l.sırala(): bu adlar yalnızca listede var
            self.disari_cagri(env)
            return None
        return self.nesne_cagrisi(d, h, n, arg, adtur, env)

    def turde_var(self, ad) -> bool:
        return any(k.ad == ad for t in [*self.b.turler.values(), *self.den.dis_turler.values()] for k in t.komutlar)

    def disari_cagri(self, env):
        """Çağrılan komut ortak program değerlerini değiştirmiş olabilir."""
        for ad in self.ortak:
            if ad in env and ad not in self.golge:
                del env[ad]

    def girdi_yanlis(self, d, ad, x, v, beklenen, notlar=(), oneriler=()):
        if self.soylenir(v) and (v.kaynak is not None or not self.hata_bekleniyor()):
            self.den.tesh("TYD0321", x, notlar, oneriler, ad=ad, beklenen=beklenen, verilen=v.tur)

    def sayi_istenir(self, d, ad, arg, adtur=()):
        """mutlak("-4"), aralık("1", 5), matematik.karekök("9"): bütün girdileri sayı olan komut"""
        for x, v in list(zip(d.argumanlar, arg)) + [(a, v) for (_ab, a), v in zip(d.adli or [], adtur)]:
            if v and v.tur != "sayı" and self.verili(v):
                notlar, oneriler = self.care(x, v, "sayı")
                if not notlar and v.tur == "yazı":
                    notlar, oneriler = self.tirnaksiz_hali(x)
                self.girdi_yanlis(d, ad, x, v, "sayı", notlar, oneriler)

    def tirnaksiz_hali(self, x):
        """x = "9", l = liste("4", "5"): tırnak içindeki sayıların tırnaksız hâli (notlar, öneriler)"""
        def sayi_mi(y):
            return y.tur == "Yazi" and _sayi_yazisi(y.deger)
        while x.tur == "Paren":
            x = x.ic
        yer, ad = x, None
        if x.tur == "Ad":
            verilen = self.den.atamalari().get(x.ad, ())
            if len(verilen) != 1 or verilen[0] is None:
                return (), ()
            yer, ad = verilen[0], x.ad
        ogeler = yer.argumanlar if yer.tur == "Cagri" and yer.hedef.tur == "Ad" and yer.hedef.ad == "liste" else [yer]
        if not ogeler or not all(map(sayi_mi, ogeler)):
            return (), ()
        yeni = ", ".join(y.deger.strip().replace(",", ".") for y in ogeler)
        yeni = yeni if ogeler == [yer] else f"liste({yeni})"
        satir = yer.ilk().satir
        nerede = f"{satir}. satırda sayıları" if ad and satir != x.ilk().satir else "Sayıları"
        tam = f"{ad} = {yeni}" if ad else yeni
        return [f"{nerede} tırnaksız yaz: {tam}"], [(_konum(yer), yeni, f"Şöyle yaz: {tam}")]

    def uzunluk_girdisi(self, d, x, v):
        notlar, tanim, m = (), self.den.tur_bul(v.tur), metne_dok(x).strip()
        if v.tur == "sayı":
            notlar = [f"Bir sayının kaç basamaklı olduğunu bulmak için şöyle yaz: uzunluk(yazıya({m}))"]
        elif tanim is not None:
            olan = next((a.ad for a in tanim.alanlar if a.tip in ("yazı", "liste", "sözlük")), None)
            notlar = [f"Bir değerini verebilirsin: uzunluk({m}.{olan})"] if olan else ()
        elif v.tur != "mantık":
            return
        self.girdi_yanlis(d, "uzunluk", x, v, "yazı, liste ya da sözlük", notlar)

    def daha_bos(self, x) -> bool:
        """l = liste(), yazdır toplam(l), sonra l.ekle("a"): toplam alınırken liste boş olabilir, boş listenin toplamı 0'dır."""
        if x.tur != "Ad":
            return False
        verilen = self.den.atamalari().get(x.ad, ())
        if not any(a is not None and a.tur == "Cagri" and not a.argumanlar for a in verilen):
            return False
        return len(verilen) > 1 or not any(
            c.tur == "Cagri" and c.hedef.tur == "Uye" and c.hedef.nesne.tur == "Ad" and c.hedef.nesne.ad == x.ad
            and c.hedef.ad in ("ekle", "ekle_başa") and c.ilk().satir < x.ilk().satir for c in _alt_dugumler(self.den.agac))

    def toplam_girdisi(self, d, x, v):
        if v.tur != "liste":
            if self.verili(v):
                self.girdi_yanlis(d, "toplam", x, v, "sayılardan oluşan bir liste",
                                  ["Sayıları önce listeye koy: toplam(liste(4, 5))"])
        elif v.oge and v.oge.tur != "sayı" and self.verili(v.oge) and not self.daha_bos(x):
            notlar, oneriler = (), ()
            if v.oge.kaynak is not None:
                notlar = ["girdi(...) her zaman yazı verir; listeye koyarken sayıya(...) ile çevir."]
            elif v.oge.tur == "yazı":
                notlar, oneriler = self.tirnaksiz_hali(x)
                notlar = notlar or ["Bu listede yazılar var, yazılar toplanmaz. Kaç öğe olduğunu bulmak için şöyle yaz: "
                                    f"uzunluk({metne_dok(x).strip()})"]
            self.girdi_yanlis(d, "toplam", x, v.oge, "sayılardan oluşan bir liste", notlar, oneriler)

    def hazir(self, d, ad, arg, adtur):
        if ad in _SAYI_ISTEYEN:
            self.sayi_istenir(d, ad, arg, adtur)
        elif ad in ("uzunluk", "toplam") and len(arg) == 1 and arg[0]:
            (self.uzunluk_girdisi if ad == "uzunluk" else self.toplam_girdisi)(d, d.argumanlar[0], arg[0])
        if ad == "girdi":
            return _Deger("yazı", None, d)
        if ad == "liste":
            oge = _BOS
            for v in arg:
                oge = _birles(oge, _oge(v))
            if self.karisik_mi(arg):
                self.karisik.add(id(d))
            return _Deger("liste", oge)
        if ad == "aralık":
            return _Deger("liste", _SAYI)
        if ad in ("en_büyük", "en_küçük"):
            self.liste_yanlisi(d, ad, d.argumanlar[0] if len(arg) == 1 else None, arg)
            hepsi = [arg[0].oge] if len(arg) == 1 and arg[0] and arg[0].tur == "liste" else arg
            return _SAYI if hepsi and all(v and v.tur == "sayı" for v in hepsi) else None
        return _YALIN.get(YERLESIKLER[ad][2]) if ad in YERLESIKLER and YERLESIKLER[ad][2] != H else None

    def nesne_cagrisi(self, d, h, n, arg, adtur, env):
        tip, imza = self.uye(h, n)
        if imza is None:
            self.disari_cagri(env)
            return None
        self.den.imza_denetle(d, h.ad, imza, [v.tur if v else H for v in arg], [v.tur if v else H for v in adtur])
        tanim = self.den.tur_bul(n.tur)
        if tanim is not None:
            k = next(k for k in tanim.komutlar if k.ad == h.ad)
            on = n.tur[:n.tur.rfind(".") + 1]
            self.girdi_turleri(d, k, arg, adtur, on)
            self.disari_cagri(env)
            if on:
                return self.kitapliktan(on[:-1], self.kitaplik_donusu(on[:-1], (n.tur[len(on):], h.ad)))
            return self.bak(self.donus, (n.tur, h.ad))
        if n.tur == "alan:matematik":
            self.sayi_istenir(d, h.ad, arg)
        if imza[2] == "yok":
            self.cevap_yok, self.cevapsiz_tur = d, n.tur
        elif n.tur == "yazı":
            self.yazi_komutu = d
            if h.ad in ("tekrar", "parça"):
                self.sayi_istenir(d, h.ad, arg)
        if h.ad in KOMUT_ALAN_YONTEMLER and (arg or adtur):
            self.disari_cagri(env)
        if n.tur == "liste":
            return self.liste_cagrisi(d, h, n, arg)
        if n.tur == "yazı" and h.ad in ("böl", "harfler"):
            return _Deger("liste", _YAZI)
        if n.tur == "alan:dosya" and arg and arg[0] and h.ad != "içindekiler":
            if arg[0].tur in _VERI and arg[0].tur != "yazı":
                self.dosya_adi(d.argumanlar[0], arg[0])
        return _Deger(imza[2]) if imza[2] != H else None

    def liste_cagrisi(self, d, h, n, arg):
        if h.ad in ("öğe", "parça"):
            self.sayi_istenir(d, h.ad, arg)
        if h.ad in ("öğe", "ilk", "son") or h.ad == "sırala" and not d.adli:
            self.liste_yanlisi(d, h.ad, h.nesne, arg)
        if h.nesne.tur == "Ad" and arg and h.ad in ("ekle", "ekle_başa", "koy"):
            self.kat(self.ogeler, self.yeri(h.nesne.ad), _oge(arg[-1]))
        if h.ad == "içerir" and arg and arg[0] and arg[0].tur == "yazı" and n.oge and n.oge.tur == "sayı":
            self.hic_esit_olmaz(d, d.argumanlar[0], arg[0])
        if h.ad in _OGE_VERENLER:
            return n.oge
        if h.ad in ("süz", "parça"):
            return _Deger("liste", n.oge)
        return _YALIN.get(YONTEMLER["liste"][h.ad][2])

    @staticmethod
    def karisik_mi(degerler) -> bool:
        """liste(1, "a"): kesin hem sayı hem yazı var mı? (liste("a", doğru) sıralanabilir)"""
        return {"sayı", "yazı"} <= {v.tur for v in degerler if v}

    def kosullu(self, d) -> bool:
        """Program bu düğüme gelmeyebilir ya da birden çok kez gelebilir mi (eğer, döngü, komut, olay)?"""
        if self.kosullular is None:
            self.kosullular = set()

            def gez(x, icinde):
                if icinde:
                    self.kosullular.add(id(x))
                for c in x.parcalar if x.tur == "Bicimli" else x.cocuklar:
                    if isinstance(c, Dugum):
                        gez(c, icinde or x.tur not in ("Program", "Yazdir", "Atama", "IfadeDeyim", "Cagri", "Uye", "Bicimli",
                                                       "Paren", "Tekli", "Ikili") or x.tur == "Ikili" and x.op in ("ve", "veya"))
            gez(self.den.agac, False)
        return id(d) in self.kosullular

    def liste_yanlisi(self, d, ad, x, arg):
        """en_büyük(liste(1, "a")), boş listede ilk(): listenin ne tuttuğu yazılışından belli.
        x: listenin kendisi (None: en_büyük(1, "a"))"""
        if self.hata_bekleniyor():
            return
        if x is None:
            if self.karisik_mi(arg):
                self.den.tesh("TYD0341", d, ad=ad)
            return
        while x.tur == "Paren":
            x = x.ic
        yeri, degisen = x, []
        if x.tur == "Ad":
            verilen = self.den.atamalari().get(x.ad, ())
            if len(verilen) != 1 or verilen[0] is None or self.yeri(x.ad) in self.kacan or x.ad in self.b.hesaplananlar:
                return
            yeri = verilen[0]
            degisen = [c for c in _alt_dugumler(self.den.agac) if c.tur == "Cagri" and c.hedef.tur == "Uye" and c.hedef.nesne.tur == "Ad"
                       and c.hedef.nesne.ad == x.ad and c.hedef.ad in ("ekle", "ekle_başa", "çıkar", "koy")]
        if yeri.tur != "Cagri" or yeri.hedef.tur != "Ad" or yeri.hedef.ad != "liste" or "liste" in self.b.islevler:
            return
        if ad in ("sırala", "en_büyük", "en_küçük") and id(yeri) in self.karisik:
            if not any(c.hedef.ad in ("çıkar", "koy") for c in degisen):
                self.den.tesh("TYD0341", d, ad=ad)
            return
        # Boş liste: bu satırdan önce (ve hiçbir komutun, döngünün içinde) öğe eklenmiyor olmalı.
        if ad == "sırala" or x.tur != "Ad" or yeri.argumanlar or yeri.adli or self.kosullu(d) or any(
                self.kosullu(c) or c.ilk().satir <= d.ilk().satir for c in degisen):
            return
        self.den.tesh("TYD0342", d, liste=x.ad, ad=ad)

    def kitaplik_donusu(self, ad, anahtar):
        """Kitaplığın komutunun cevabı; kitaplık başka kitaplıktan geçiyorsa (d.kt) en içteki."""
        den = self.den
        for parca in ad.split("."):
            k = den.kitapliklar.get(parca)
            if k is None or k.den is None:
                return None
            den = k.den
        return den.akis.donus.get(anahtar)

    def kitaplik_cagrisi(self, d, takma, arg, adtur, env):
        """kt.Ürün(...), kt.para(...): kitaplıktaki tanıma göre, tek dosyadaki gibi denetlenir."""
        k, ad = self.kitaplik(takma), d.hedef.ad
        self.disari_cagri(env)
        if ad in k.turler:
            self.den.komut_cagrisi(d, _AlanImzasi(k.turler[ad]), d.adli or [], ad)
            self.kurucu(d, k.turler[ad], arg, adtur)
            return _Deger(f"{takma}.{ad}")
        if ad in k.islevler:
            self.den.komut_cagrisi(d, k.islevler[ad], d.adli or [], ad)
            self.girdi_turleri(d, k.islevler[ad], arg, adtur, takma + ".")
            return self.kitapliktan(takma, self.kitaplik_donusu(takma, ad))
        return None

    def eslesen(self, d, girdiler, arg, adtur):
        """[(girdinin tanımı, verilen düğüm, değeri)]: sırayla ve adıyla verilenler."""
        r = list(zip(girdiler, d.argumanlar, arg))
        for (ab, a), v in zip(d.adli or [], adtur):
            g = next((g for g in girdiler if g.ad == ab.metin), None)
            if g is not None:
                r.append((g, a, v))
        return r

    def kurucu(self, d, tanim, arg, adtur):
        for a, x, v in self.eslesen(d, tanim.alanlar, arg, adtur) if not self.dene_ici else ():
            if a.tip in _VERI and v and v.tur in _VERI and v.tur != a.tip:
                self.den.tesh("TYD0314", x, *self.care(x, v, a.tip), ad=a.ad, beklenen=a.tip, verilen=v.tur)

    def girdi_turleri(self, d, f, arg, adtur, on=""):
        """komut iki_katı(n: sayı): iki_katı("7"). Türü yazılmamış ya da bilinmeyen girdide susulur."""
        yanlis = []
        for g, x, v in self.eslesen(d, f.girdiler, arg, adtur):
            b = self.tip_degeri(g.tip, None, on)
            if b is not None and v and self.verili(v) and not self.ayni_tur(b.tur, v.tur) and self.soylenir(v, b):
                yanlis.append((g, x, v, b))
        if len(yanlis) == 2 and not d.adli and self.yeri_karisik(d, f, *yanlis):
            return
        for g, x, v, b in yanlis:
            self.den.tesh("TYD0602", x, *self.care(x, v, b.tur), ad=g.ad, beklenen=b.tur, verilen=v.tur)

    def ayni_tur(self, a, b) -> bool:
        """Aynı kitaplık iki yoldan gelebilir: kt.Ürün ile d.kt.Ürün aynı türdür."""
        ta, tb = self.den.tur_bul(a), self.den.tur_bul(b)
        return a == b or ta is not None and tb is not None and metne_dok(ta) == metne_dok(tb)

    def yeri_karisik(self, d, f, bir, iki) -> bool:
        """tanıt(10, "Ali"): iki girdinin yeri değişmiş; tek iletiyle söylenir."""
        (g1, x1, v1, b1), (g2, x2, v2, b2) = bir, iki
        if not (self.ayni_tur(b1.tur, v2.tur) and self.ayni_tur(b2.tur, v1.tur)):
            return False
        m1, m2 = metne_dok(x1).strip(), metne_dok(x2).strip()
        parcalar = [m2 if a is x1 else m1 if a is x2 else metne_dok(a).strip() for a in d.argumanlar]
        yeni = f"{metne_dok(d.hedef).strip()}({', '.join(parcalar)})"
        yer = _konum(d)
        self.den.tesh("TYD0602", x1, [f"\"{g1.ad}\" ile \"{g2.ad}\" yer değiştirmiş; şöyle yaz: {yeni}"],
                      [(yer, yeni, f"Şöyle yaz: {yeni}")] if yer[0] == yer[2] else (),
                      ad=g1.ad, beklenen=b1.tur, verilen=v1.tur)
        return True

    def dosya_adi(self, x, v):
        m = metne_dok(x).strip()
        yeni = f'"{m}"' if x.tur == "Sayi" else ""
        self.den.tesh("TYD0602", x, [f"Dosyanın adını tırnak içinde yaz: {yeni}"] if yeni else (),
                      [(_konum(x), yeni, f"Şöyle yaz: {yeni}")] if yeni else (),
                      ad="dosyanın adı", beklenen="yazı", verilen=v.tur)

    # ------------------------------------------------------------ program çalışır ama istenen bu değildir
    def gosterilen(self, d, v):
        """selam / yazdır t.alan: komutun parantezi unutulmuş."""
        if not v or v.tur not in _KOMUT_TURLERI:
            return
        while d.tur == "Paren":
            d = d.ic
        if d.tur not in ("Ad", "Uye") or d.tur == "Ad" and d.ad in self.b.turler:
            return
        on, imza = metne_dok(d).strip(), None
        if d.tur == "Ad":
            tanim = self.b.islevler.get(d.ad)
        else:
            k = self.kitaplik(d.nesne.ad) if d.nesne.tur == "Ad" else None
            if k is not None and d.ad in k.turler:
                return
            tanim = k.islevler.get(d.ad) if k is not None else None
            if k is None:
                imza = self.son_imza
        if tanim is not None:
            girdiler = [g.ad for g in tanim.girdiler if g.varsayilan is None]
        else:
            girdiler = [g.ad for g in imza[4] if g.varsayilan is None] if imza and len(imza) == 5 \
                else [] if imza and imza[0] == 0 else ["..."]
        yeni = f"{on}({', '.join(girdiler)})"
        self.den.tesh("TYD0912", d, (), () if girdiler else [(_konum(d), yeni, f"Şöyle yaz: {yeni}")],
                      ad=d.ad, dogru=yeni)

    def cevapsiz(self, d, deyim=None):
        """k = l.sırala(): liste yerinde sıralanır, cevap verilmez; k "yok" olur."""
        self.cevap_yok = None
        h, metin = d.hedef, metne_dok(d).strip()
        ne = {"liste": "listenin kendisini değiştirir", "sözlük": "sözlüğün kendisini değiştirir"}.get(
            self.cevapsiz_tur, "bir iş yapar")
        nesne, oneri = metne_dok(h.nesne).strip(), ()
        if deyim is not None and deyim.tur == "Atama" and deyim.deger is d and h.nesne.tur == "Ad" \
                and deyim.hedef.tur == "Ad" and deyim.hedef.ad == h.nesne.ad and not deyim.alan.get("sabit"):
            yer = deyim.hedef.aralik()[:2] + d.aralik()[2:]
            cozum = f"Başına \"{nesne} =\" koymadan yaz: {metin}"
            oneri = [(yer, metin, f"Şöyle yaz: {metin}")] if yer[0] == yer[2] else ()
        elif ne != "bir iş yapar" and h.nesne.tur in ("Ad", "Uye"):
            cozum = f"Önce tek başına {metin} yaz, alt satırda {nesne} kullan."
        else:
            cozum = "Onu tek başına bir satıra yaz."
        self.den.tesh("TYD0913", d, [cozum], oneri, ad=h.ad, ne=ne)

    def degisebilir(self, d) -> bool:
        return d.tur == "Ad" and d.ad not in self.b.sabitler and d.ad not in self.b.hesaplananlar \
            and d.ad not in self.moduller

    def ise_yaramaz(self, x):
        """puan + 1: hesaplanır ama sonucu ne saklanır ne gösterilir."""
        while x.tur == "Paren":
            x = x.ic
        if any(y.tur == "Ad" and self.moduller.get(y.ad, "").startswith(("python", "köprü#")) for y in _alt_dugumler(x)):
            return                                # başka dilin özelliğine bakmak bir iş yapabilir
        metin = metne_dok(x).strip()
        ok = re.match(r"([^\W\d]\w*) ?<- ?(.+)$", metin)
        if ok:                                    # yaş <- 5
            self.sonuc_bosa(x, f"{ok[1]} = {ok[2]}", "Değer = ile verilir,")
        elif x.tur == "Ikili" and x.op not in _KARSILASTIRMA and x.sag.tur in ("Sayi", "Yazi", "Bicimli") \
                and self.degisebilir(x.sol):
            self.sonuc_bosa(x, f"{x.sol.ad} = {metin}", f"\"{x.sol.ad}\" değişsin istiyorsan")
        else:
            self.sonuc_bosa(x, f"yazdır {metin}", "Görmek istiyorsan")

    def sonucu_atilan(self, x):
        """sayıya(n), ad.büyük(): yeni bir değer verir, eskisini değiştirmez."""
        h = x.hedef
        if any(_cagri_var(a) for a in x.argumanlar) or x.adli:
            return
        if h.tur == "Ad" and self.saf_mi(self.b.islevler.get(h.ad)):
            kaynak = None                         # topla(2, 3): hesapladığı cevap hiçbir yere gitmiyor
        elif h.tur == "Ad" and h.ad in _SAF_KOMUTLAR and h.ad not in self.b.islevler and x.argumanlar:
            kaynak = x.argumanlar[0] if h.ad in ("sayıya", "yazıya", "yuvarla", "mutlak") else None
        elif x is self.yazi_komutu:
            kaynak = h.nesne if YONTEMLER["yazı"][h.ad][2] == "yazı" else None
        else:
            return
        metin = metne_dok(x).strip()
        if kaynak is not None and self.degisebilir(kaynak):
            self.sonuc_bosa(x, f"{kaynak.ad} = {metin}", f"\"{kaynak.ad}\" değişsin istiyorsan")
        else:
            self.sonuc_bosa(x, f"yazdır {metin}", "Görmek istiyorsan")

    def saf_mi(self, f) -> bool:
        """Komut yalnızca hesaplayıp cevap mı veriyor (yazmıyor, değer değiştirmiyor, başkasını çağırmıyor)?"""
        if f is None:
            return False
        cevap = False
        for d in _alt_dugumler(f.govde):
            if d.tur == "Dondur":
                cevap = cevap or d.deger is not None
            elif d.tur == "Atama":
                if d.hedef.tur != "Ad" or d.hedef.ad in self.b.program_degerleri:
                    return False
            elif d.tur == "Cagri":
                if d.hedef.tur != "Ad" or d.hedef.ad not in _SAF_KOMUTLAR or d.hedef.ad in self.b.islevler:
                    return False
            elif d.tur in ("Yazdir", "Dogrula", "Uye", "Hata"):
                return False
        return cevap

    def sonuc_bosa(self, x, yeni, neden):
        if self.dene_ici:
            return                                # dene: sayıya(n): yalnızca olup olmadığına bakılıyor
        if yeni.startswith("yazdır ") and (self.b.pencereler or self.b.oyun):
            self.den.tesh("TYD0911", x, ["Bir değeri değiştirmek için = kullan, ör. puan = puan + 1"])
            return
        self.den.tesh("TYD0911", x, [f"{neden} şöyle yaz: {yeni}"], [(_konum(x), yeni, f"Şöyle yaz: {yeni}")])


@dataclass
class KitaplikBilgisi:
    """kullan "x.tyd" ile gelen kitaplığın incelemesi (Denetci.kitaplik_denetle)."""
    adlar: Set[str]                                   # dışarıdan kit.ad ile ulaşılan adlar
    hata: Optional[Teshis] = None                     # kitaplığın ilk yanlışı
    pencere: Optional[int] = None                     # kitaplıktaki pencerenin satırı
    python_alanlari: List[str] = field(default_factory=list)   # oyunda çalışmayan kitaplıklar
    dosyalar: Dict[str, object] = field(default_factory=dict)  # okunan dosyalar → imza
    arayuz: Optional[str] = None                      # tema / stil / öğe tanımı (oyunda olmaz)
    den: Optional[Denetci] = None                     # tanımlar ve türler (kt.Ürün, kt.para) için


_KITAPLIK_ONBELLEK: Dict[tuple, KitaplikBilgisi] = {}


def _dosya_imzasi(yol):
    try:
        s = os.stat(yol)
    except OSError:
        return None
    return (s.st_mtime_ns, s.st_size)


def kitaplik_incele(yol: str, zincir: Tuple[str, ...] = ()) -> Optional[KitaplikBilgisi]:
    """Kitaplığı çözümleyip denetler (kendi kullan'larıyla birlikte). Dosyalar değişmedikçe
    önbellekten verir: editör her tuşta denetlerken kitaplık yeniden okunmaz."""
    anahtar = (os.path.normcase(yol), tuple(os.path.normcase(z) for z in zincir))
    eski = _KITAPLIK_ONBELLEK.get(anahtar)
    if eski is not None and all(_dosya_imzasi(y) == i for y, i in eski.dosyalar.items()):
        return eski
    if len(zincir) > 30:
        return None
    imza = _dosya_imzasi(yol)
    try:
        with open(yol, encoding="utf-8-sig") as f:
            kod = f.read()
    except (OSError, UnicodeDecodeError):
        return None
    from .birlestir import dartta_alan
    from .cozumleyici import cozumle
    try:
        agac, t = cozumle(kod)
        den = Denetci(agac, os.path.dirname(yol), tuple(zincir) + (yol,))
        bilgi, t2 = den.calistir()
    except RecursionError:
        return None
    hatalar = sorted((x for x in t + t2 if x.onem == "hata"), key=lambda x: (x.satir, x.sutun))
    k = KitaplikBilgisi(
        adlar=(set(bilgi.islevler) | set(bilgi.program_degerleri) | set(bilgi.hesaplananlar)
               | set(bilgi.turler) | {m[0] for m in bilgi.moduller} | set(bilgi.ogeler)
               | set(bilgi.stiller) | {a for a, _d in bilgi.alanlar}),
        hata=hatalar[0] if hatalar else None,
        pencere=next((d.ilk().satir for d in agac.deyimler if d.tur == "Pencere"), None),
        python_alanlari=[d.alan_adi or d.python for _a, d in bilgi.alanlar
                         if not dartta_alan(d, "oyun")],
        dosyalar={yol: imza},
        arayuz=next((Denetci._ARAYUZ_DEYIMLERI[d.tur] for d in agac.deyimler
                     if d.tur in Denetci._ARAYUZ_DEYIMLERI), None),
        den=den)
    for _ad, dosya, _d in bilgi.moduller:
        p = os.path.abspath(os.path.join(os.path.dirname(yol), dosya))
        k.dosyalar.setdefault(p, _dosya_imzasi(p))
    for alt in den.kitapliklar.values():
        k.dosyalar.update(alt.dosyalar)
        k.python_alanlari += alt.python_alanlari
        k.arayuz = k.arayuz or alt.arayuz
    _KITAPLIK_ONBELLEK[anahtar] = k
    return k


def denetle(agac: Dugum, dizin: Optional[str] = None, zincir: Tuple[str, ...] = (), tam: bool = True):
    """tam=False: ağaçta anlaşılmayan satır var; bilinmeyen bir ad orada tanımlanmış olabilir."""
    d = Denetci(agac, dizin, zincir)
    d.tam = tam
    return d.calistir()
