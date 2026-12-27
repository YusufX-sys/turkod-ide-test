"""TYD → GDScript üretici (oyun alanı, Godot 4).

`kullan oyun` içeren programdan Godot projesinin `main.gd` betiğini üretir. Değer anlamı
`tyd.gd` (T) çalışma kitaplığından gelir; oyun nesneleri ve API `tyd_oyun.gd`'dedir (O).
Program değerleri betik değişkenidir, komutlar işlevdir, `hesapla` işlevdir; olay komutları
(`her_kare`, `tuşa_basılınca`) Godot'un `_process` / `_unhandled_input` işlevlerinden
çağrılır. Her deyimden önce `T.satir` yazılır: hata iletisi kaynak satırını söyler.

Adlar ASCII'ye kodlanır (GDScript adlarında Türkçe harf kullanılmaz): ş → _u15f_.

dene / olmazsa: GDScript'te istisna yoktur. Program `dene` kullanıyorsa (yalnızca o zaman)
`tyd.gd`'nin "bekleyen hata" durumuyla çevrilir: dene içinde T.hata oyunu durdurmaz, iletiyi
T.bekleyen'e yazar. Her deyimden sonra bekleyen'e bakılır: dene gövdesinde kalan deyimler
atlanır (döngü içindeyse break), komutlarda `return null` ile çağırana dönülür; dene bitince
olmazsa gövdesi `hata` = ileti ile çalışır. Godot'un kendi hataları (TYD yardımcılarının
denetlemediği yanlışlar) yakalanamaz.
"""
import hashlib
import os
from typing import List, Set

from .agac import Dugum
from .denetci import YERLESIKLER, Bilgi
from .satir_yeri import SatirYeri, dosyada
from .uretici import _yerel_atamalar, dugumler, girdiye_bakar

YOK = '"\\u0001tyd_yok"'
# Oyunda da çalışan hazır kitaplıklar (kitaplik/oyun/tyd_hazir.gd): alan adı → GDScript sınıfı.
# Dosyalar oyunun kendi kayıt klasöründe (Godot'un user:// klasörü) durur; ayrıntı tyd_hazir.gd.
OYUN_HAZIR = {"dosya": "Dosya", "tarih": "Tarih"}
# İşlem → tyd.gd'deki kısa yolu (iki sayıda T.islem'den 3-6 kat hızlı, sonuç aynı).
_ISLEMLER = {"+": "topla", "-": "cikar", "*": "carp", "/": "bol", "%": "kalan"}
_KARSILASTIRMALAR = {"<": "az", ">": "cok", "<=": "en_cok", ">=": "en_az", "=": "ayni", "<>": "baska"}
_KODSUZ = ("Hesapla", "Islev", "TurTanim", "Test", "Dogrula")   # yerinde kod üretilmez


def _dene_var_mi(deyimler) -> bool:
    """Programın (komutlar ve türlerin komutları dahil) bir yerinde dene var mı?"""
    for d in deyimler:
        if d.tur == "Dene":
            return True
        if d.tur in ("Test", "Dogrula"):
            continue                        # oyunda üretilmez
        govdeler = [getattr(d, "govde", None)]
        if d.tur == "Eger":
            govdeler += [g for _k, g in d.kollar]
        if d.tur == "TurTanim":
            govdeler += [k.govde for k in d.komutlar]
        for g in govdeler:
            if isinstance(g, Dugum) and g.tur == "Govde" and _dene_var_mi(g.deyimler):
                return True
    return False


def betik_yolu(k):
    """Köprü kullanıcının kendi Godot betiğine bağlıysa (godot "benim.gd") betiğin tam yolu; değilse None."""
    hedef = k.hedefler.get("godot", "")
    if not hedef.lower().endswith(".gd"):
        return None
    return os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(k.dosya)) if k.dosya else "", hedef))


def betik_adi(k):
    """Betiğin oyun projesindeki yeri (aynı adlı iki betik karışmasın diye yolunun özetiyle)."""
    yol = betik_yolu(k)
    return f"betik/{hashlib.md5(os.path.normcase(yol).encode('utf-8')).hexdigest()[:8]}.gd"


def gd_kodla(ad: str) -> str:
    return "".join(c if (c.isascii() and (c.isalnum() or c == "_")) else f"_u{ord(c):x}_"
                   for c in ad)


def gd_yazi(metin: str) -> str:
    kacis = {"\\": "\\\\", '"': '\\"', "\n": "\\n", "\r": "\\r", "\t": "\\t"}
    return '"' + "".join(kacis.get(c, c) for c in metin) + '"'


def _sayi(deger) -> str:
    if isinstance(deger, int) and abs(deger) >= 2 ** 63:
        # Denetçi söyler (TYD0528); denetlenmeden gelen kod da yanlış sayıyla çalışmasın
        raise ValueError(f"{deger} oyunda tutulamayacak kadar büyük; oyunda tam sayılar en çok "
                         "9223372036854775807 olabilir.")
    if isinstance(deger, float) and 1e15 <= deger < 2 ** 53 and deger.is_integer():
        return str(int(deger))            # Godot uzun ondalığı bir eksik okuyabiliyor
    if isinstance(deger, float):
        r = repr(deger)
        return r if ("." in r or "e" in r) else r + ".0"
    return str(deger)


class GdUretici(SatirYeri):
    """Her işlemi denetleyen (yavaş) yol. Oyunlar gd_hizli.HizliUretici ile üretilir: türü kesin olan
    değerlerde kısa kod yazar, gerisini buradan alır. İkisinin çıktısı aynı olmalıdır."""
    SATIR = "T.satir"                     # çalışan deyimin satırı burada tutulur

    def __init__(self, agac: Dugum, bilgi: Bilgi, dizin: str = ""):
        super().__init__()
        self.agac = agac
        self.b = bilgi
        self.dizin = dizin
        self.yereller: List[Set[str]] = []
        self.sayac = 0
        self.cagrilar = None              # komut -> çağırdığı adlar (ozyineli)
        # godot karşılığı olan köprüler: takma ad → Kopru (Godot sınıfına/tekiline bağlanır)
        self.kopruler = {}
        for d in agac.deyimler:
            if d.tur == "Kullan" and id(d) in bilgi.kopru_dugumleri:
                k = bilgi.kopruler[bilgi.kopru_dugumleri[id(d)]]
                if "godot" in k.hedefler:
                    self.kopruler[d.takma or k.ad] = k
        # dene kipi: program dene kullanıyorsa her deyimden sonra bekleyen hataya bakılır.
        self.dene_kipi = _dene_var_mi(agac.deyimler)
        self.baglam = []            # ("komut"|"dongu"|"dene", dene'nin derinlik değişkeni)
        self.hata_yigini: List[str] = []     # olmazsa bloklarındaki "hata" değişkenleri

    # ----------------------------------------------------------- dene kipi
    def _cikis(self):
        """Bekleyen hata varsa yapılacak şey: "return null", "break", "ic" (kalan deyimler
        bir if'in içine alınır) ya da None (dene dışında: hata oyunu zaten durdurur)."""
        if not self.dene_kipi:
            return None
        dongude = False
        for tur, _ad in reversed(self.baglam):
            if tur == "dongu":
                dongude = True
            elif tur == "komut":
                return "return null"
            else:
                return "break" if dongude else "ic"
        return None

    def _derinlik_geri(self, sinir):
        """ver / dur / sonraki dene'den çıkarken: sınıra (komut ya da döngü) kadar olan en dıştaki
        dene'nin derinlik değişkeni (T.dene_derinligi buna geri alınır) ya da None."""
        ad = None
        for tur, isim in reversed(self.baglam):
            if tur == sinir or tur == "komut":
                break
            if tur == "dene":
                ad = isim
        return ad

    def _yeni(self, onek):
        self.sayac += 1
        return f"{onek}{self.sayac}"

    def yerel_mi(self, ad):
        return any(ad in k for k in self.yereller)

    def tur_mu(self, ad):
        return (ad in self.b.turler and not self.yerel_mi(ad)
                and ad not in self.b.program_degerleri)

    def komut_mu(self, ad):
        return (ad in self.b.islevler and not self.yerel_mi(ad)
                and ad not in self.b.program_degerleri)

    def kopru(self, d: Dugum):
        """d bir köprü üyesiyse (köprü.ad): (Kopru, köprü.Uye); değilse None."""
        if d.tur == "Uye" and d.nesne.tur == "Ad" and d.nesne.ad in self.kopruler                 and not self.yerel_mi(d.nesne.ad):
            k = self.kopruler[d.nesne.ad]
            return k, k.uyeler[d.ad]
        return None

    def ad(self, ad: str) -> str:
        if ad == "hata" and self.hata_yigini:
            return self.hata_yigini[-1]
        if self.yerel_mi(ad):
            return "v_" + gd_kodla(ad)
        if ad in self.kopruler:
            return "v_" + gd_kodla(ad)
        if ad in self.b.hesaplananlar:
            return f"h_{gd_kodla(ad)}()"
        if self.tur_mu(ad):
            return f"t_{gd_kodla(ad)}"
        if ad in self.b.program_degerleri or any(a[0] == ad for a in self.b.alanlar):
            return "v_" + gd_kodla(ad)
        if ad in self.b.islevler:
            return f'Callable(self, "k_{gd_kodla(ad)}")'
        if ad in YERLESIKLER:
            return f"T.yer({gd_yazi(ad)})"
        return "v_" + gd_kodla(ad)

    # ----------------------------------------------------------- ifadeler
    def ifade(self, d: Dugum) -> str:
        t = d.tur
        if t == "Sayi":
            return _sayi(d.deger)
        if t == "Yazi":
            return gd_yazi(d.deger)
        if t == "Bicimli":
            return "T.bicim([" + ", ".join(
                self.degerler(d.parcalar)) + "])"
        if t == "Sozluk":
            return "T.sozluk_yap([" + ", ".join(
                self.degerler([x for cift in d.ciftler for x in cift])) + "])"
        if t == "Sabit":
            return {True: "true", False: "false", None: "null"}[d.deger]
        if t == "Ad":
            return self.ad(d.ad)
        if t == "Paren":
            return f"({self.ifade(d.ic)})"
        if t == "Tekli":
            return f"T.{'eksi' if d.op == '-' else 'degil'}({self.ifade(d.ic)})"
        if t == "Ikili":
            if d.op in ("ve", "veya"):
                return f"({self.kosul(d.sol)} {'and' if d.op == 've' else 'or'} {self.kosul(d.sag)})"
            islev = _ISLEMLER.get(d.op) or _KARSILASTIRMALAR[d.op]
            return f"T.{islev}({', '.join(self.degerler([d.sol, d.sag]))})"
        if t == "Cagri":
            return self.cagri(d)
        if t == "Uye":
            ku = self.kopru(d)
            if ku is not None:
                nesne, u = self.ifade(d.nesne), ku[1]
                if u.cesit == "komut":
                    return f"Callable({nesne}, {gd_yazi(u.yabanci)})"
                return f"T.godot_al({nesne}, {gd_yazi(u.yabanci)})"
            return f"T.uye({self.ifade(d.nesne)}, {gd_yazi(d.ad)})"
        raise ValueError(f"Çevrilemeyen düğüm: {t}")

    def kosul(self, d: Dugum) -> str:
        """Koşul: değer doğru/yanlış mı, oyun durmuş mu? Karşılaştırmalar buna kendileri bakar."""
        ic = d
        while ic.tur == "Paren":
            ic = ic.ic
        metin = self.ifade(ic)
        kendisi = ic.tur == "Ikili" and (ic.op in _KARSILASTIRMALAR or ic.op in ("ve", "veya"))
        return metin if kendisi else f"T.kosul({metin})"

    def degerler(self, dugumler_) -> List[str]:
        """Yan yana hesaplanan değerler. GDScript değişkeni en son okur: yazdır s, artır() satırında
        s'nin artmadan önceki değeri T.deger ile alınır (öteki hedefler soldan sağa hesaplar)."""
        sonuc, cagri_var = [], False
        for x in reversed(dugumler_):
            if isinstance(x, str):
                sonuc.append(gd_yazi(x))
                continue
            metin = self.ifade(x)
            ic = x
            while ic.tur == "Paren":
                ic = ic.ic
            if cagri_var and ic.tur == "Ad" and not self.yerel_mi(ic.ad) and ic.ad in self.b.program_degerleri:
                metin = f"T.deger({metin})"
            cagri_var = cagri_var or any(y.tur == "Cagri" for y in dugumler(x))
            sonuc.append(metin)
        return sonuc[::-1]

    def ozyineli(self, d: Dugum) -> bool:
        """Komut kendini (araya başka komutlar girse de) çağırabilir mi?"""
        if self.cagrilar is None:
            self.cagrilar = {}
            for x in self.agac.deyimler:
                for k in [x] if x.tur == "Islev" else x.komutlar if x.tur == "TurTanim" else []:
                    self.cagrilar.setdefault(k.ad, set()).update(
                        y.hedef.ad for y in dugumler(k) if y.tur == "Cagri" and y.hedef.tur in ("Ad", "Uye"))
        bakilan, sira = set(), [d.ad]
        while sira:
            for ad in self.cagrilar.get(sira.pop(), ()):
                if ad == d.ad:
                    return True
                if ad not in bakilan:
                    bakilan.add(ad)
                    sira.append(ad)
        return False

    @staticmethod
    def derinlik_say(satirlar: List[str]) -> List[str]:
        """Kendini çağıran komut: girişte derinlik artar, her dönüşte azalır. Godot 2048. çağrıda
        Türkçe bir ileti vermeden yanlış sonuçla devam ederdi."""
        sonuc = ["\tif T.cok_derin(): return null"]
        for n, s in enumerate(satirlar):
            i, govde = s[:len(s) - len(s.lstrip("\t"))], s.strip()
            on, _, deger = govde.rpartition(": return null") if govde.endswith(": return null") else ("", "", "")
            if on:                                   # if T.bekleyen != null: return null
                sonuc += [f"{i}{on}:", f"{i}\tT.derinlik -= 1", f"{i}\treturn null"]
            elif govde == "return null" or govde == "return":
                sonuc += [f"{i}T.derinlik -= 1", s]
            elif govde.startswith("return "):
                sonuc += [f"{i}var _rd{n} = {govde[7:]}", f"{i}T.derinlik -= 1", f"{i}return _rd{n}"]
            else:
                sonuc.append(s)
        return sonuc

    def cagri(self, d: Dugum) -> str:
        h = d.hedef
        konumlu = self.degerler(d.argumanlar)
        adli = {ab.metin: a for ab, a in (d.adli or [])}
        ku = self.kopru(h)
        if ku is not None:
            # Godot yöntemleri yalnızca sırayla girdi alır: adlı girdiler köprüdeki sıraya dizilir.
            girdiler = [g for g in ku[1].girdiler if not g.yalniz_adli]
            parcalar = list(konumlu)
            for g in girdiler[len(parcalar):]:
                if g.ad not in adli:
                    break
                parcalar.append(self.ifade(adli.pop(g.ad)))
            if adli:
                raise ValueError(f"{self.satirda(d.ilk().satir)}: Godot'ta \"{h.ad}\" komutuna "
                                 f"\"{next(iter(adli))}\" girdisi adıyla verilemiyor; "
                                 f"girdileri sırayla yazın.")
            return (f"T.godot_cagir({self.ifade(h.nesne)}, {gd_yazi(ku[1].yabanci)}, "
                    f"[{', '.join(parcalar)}])")
        if h.tur == "Ad" and self.tur_mu(h.ad):
            sozluk = "{" + ", ".join(f"{gd_yazi(k)}: {self.ifade(v)}" for k, v in adli.items()) + "}"
            return f"T.kayit_yap(t_{gd_kodla(h.ad)}, [{', '.join(konumlu)}], {sozluk})"
        if h.tur == "Ad" and self.komut_mu(h.ad):
            f = self.b.islevler[h.ad]
            parcalar = list(konumlu)
            for g in f.girdiler[len(parcalar):]:
                parcalar.append(self.ifade(adli[g.ad]) if g.ad in adli else YOK)
            while parcalar and parcalar[-1] == YOK:
                parcalar.pop()
            return f"k_{gd_kodla(h.ad)}({', '.join(parcalar)})"
        sozluk = "{" + ", ".join(f"{gd_yazi(k)}: {self.ifade(v)}" for k, v in adli.items()) + "}"
        if h.tur == "Ad" and h.ad in YERLESIKLER and not self.yerel_mi(h.ad) \
                and h.ad not in self.b.program_degerleri:
            if h.ad == "aralık" and "adım" in adli:
                return f"T.aralik_adim([{', '.join(konumlu)}], {self.ifade(adli['adım'])})"
            return f"T.yer_cagir({gd_yazi(h.ad)}, [{', '.join(konumlu)}])"
        if h.tur == "Uye":
            return (f"T.uye_cagir({self.ifade(h.nesne)}, {gd_yazi(h.ad)}, "
                    f"[{', '.join(konumlu)}], {sozluk})")
        return f"T.cagir({self.ifade(h)}, [{', '.join(konumlu)}])"

    # ----------------------------------------------------------- deyimler
    def govde(self, deyimler, g: int) -> List[str]:
        cikis = self._cikis()
        if cikis is None:
            satirlar = []
            for d in deyimler:
                satirlar += self.deyim(d, g)
            return satirlar or ["\t" * g + "pass"]
        # dene kipi: her deyimden sonra bekleyen hataya bakılır
        satirlar = []
        parcalar = [d for d in deyimler if d.tur not in _KODSUZ]
        g0 = g
        for n, d in enumerate(parcalar):
            parca = self.deyim(d, g)
            satirlar += parca
            son = parca[-1].strip()
            if son.startswith(("return", "break", "continue")) and \
                    len(parca[-1]) - len(parca[-1].lstrip("\t")) == g:
                break                    # sonrası zaten çalışmaz
            if cikis == "ic":
                if n < len(parcalar) - 1:
                    satirlar.append("\t" * g + "if T.bekleyen == null:")
                    g += 1
            else:
                satirlar.append("\t" * g + f"if T.bekleyen != null: {cikis}")
        return satirlar or ["\t" * g0 + "pass"]

    def atama(self, h: Dugum, deger: str) -> str:
        ku = self.kopru(h) if h.tur == "Uye" else None
        if ku is not None:
            return f"T.godot_ata({self.ifade(h.nesne)}, {gd_yazi(ku[1].yabanci)}, {deger})"
        if h.tur == "Uye":
            return f"T.ata({self.ifade(h.nesne)}, {gd_yazi(h.ad)}, {deger})"
        return f"{self.ad(h.ad)} = {deger}"

    def dene(self, d: Dugum, g: int, on: str) -> List[str]:
        """dene: gövde T.dene_derinligi artmışken çalışır; hata bekliyorsa olmazsa çalışır."""
        i = "\t" * g
        dd, h = self._yeni("_dd"), self._yeni("_h")
        sonuc = [on, f"{i}var {dd} = T.dene_derinligi", f"{i}T.dene_derinligi = {dd} + 1"]
        self.baglam.append(("dene", dd))
        sonuc += self.govde(d.govde.deyimler, g)
        self.baglam.pop()
        sonuc += [f"{i}T.dene_derinligi = {dd}", f"{i}if T.bekleyen != null:",
                  f"{i}\tvar {h} = T.hata_al()"]
        self.hata_yigini.append(h)
        sonuc += self.govde(d.hata_govde.deyimler, g + 1)
        self.hata_yigini.pop()
        return sonuc

    @dosyada
    def deyim(self, d: Dugum, g: int) -> List[str]:
        t = d.tur
        i = "\t" * g
        satir = self.sat(d.ilk().satir) if d.ilk() else 0
        on = f"{i}{self.SATIR} = {satir}"
        if t == "Atama":
            if self._cikis() is not None:
                # dene kipinde: değer hatasızsa atanır (Python'da x = 1 / 0 x'i değiştirmez)
                a = self._yeni("_a")
                return [on, f"{i}var {a} = {self.ifade(d.deger)}", f"{i}if T.bekleyen == null:",
                        f"{i}\t{self.atama(d.hedef, a)}"]
            return [on, f"{i}{self.atama(d.hedef, self.ifade(d.deger))}"]
        if t in _KODSUZ:
            return []                       # test blokları yalnızca turkod test ile (Python'da)
        if t == "Dene":
            return self.dene(d, g, on)
        if t == "Kullan" and id(d) in self.b.kopru_dugumleri:
            k = self.b.kopruler[self.b.kopru_dugumleri[id(d)]]
            ad = d.takma or k.ad
            if ad in self.kopruler and betik_yolu(k):
                asil = f", {gd_yazi(betik_yolu(k).replace(os.sep, '/'))}" if self.dizin else ""
                return [on, f"{i}v_{gd_kodla(ad)} = T.godot_betigi({gd_yazi('res://' + betik_adi(k))}{asil})"]
            if ad in self.kopruler:
                return [on, f"{i}v_{gd_kodla(ad)} = T.godot_nesnesi({gd_yazi(k.hedefler['godot'])})"]
        if t == "Kullan":
            raise ValueError(f"{self.satirda(d.ilk().satir)}: Bu köprü oyunda çalışmıyor; köprüye "
                             "godot karşılığı ya da TYD ile yazılmış bir yedek ekleyin: "
                             "tyd \"yedek.tyd\"")
        if t == "KullanAlan" and d.python is None and d.alan_adi == "matematik":
            return [on, f"{i}v_{gd_kodla(d.takma or d.alan_adi)} = O.Matematik.new()"]  # tyd_oyun.gd
        if t == "KullanAlan":
            ad = d.takma or d.alan_adi
            if d.alan_adi in OYUN_HAZIR:        # kullan dosya / tarih: tyd_hazir.gd (HK)
                return [on, f"{i}v_{gd_kodla(ad)} = HK.{OYUN_HAZIR[d.alan_adi]}.new()"]
            sinif = "O3.Oyun3B" if d.alan_adi == "oyun3b" else "O.Oyun"
            return [on, f"{i}v_{gd_kodla(ad)} = {sinif}.new(self)"]
        if t == "Yazdir":
            return [on, f"{i}T.yazdir([{', '.join(self.degerler(d.degerler))}])"]
        if t == "Dondur":
            deger = self.ifade(d.deger) if d.deger is not None else "null"
            dd = self._derinlik_geri("komut") if self.dene_kipi else None
            if dd is not None:            # dene içinden ver: değer hatasızsa dönülür
                r = self._yeni("_r")
                return [on, f"{i}var {r} = {deger}", f"{i}if T.bekleyen == null:",
                        f"{i}\tT.dene_derinligi = {dd}", f"{i}\tT.satir = _satir", f"{i}\treturn {r}"]
            r = self._yeni("_r")              # değer hesaplanır, sonra çağıranın satırına dönülür
            return [on, f"{i}var {r} = {deger}", f"{i}T.satir = _satir", f"{i}return {r}"]
        if t in ("Dur", "Sonraki"):
            dd = self._derinlik_geri("dongu") if self.dene_kipi else None
            geri = [f"{i}T.dene_derinligi = {dd}"] if dd is not None else []
            return geri + [f"{i}{'break' if t == 'Dur' else 'continue'}"]
        if t == "IfadeDeyim":
            return [on, f"{i}{self.ifade(d.ifade)}"]
        if t == "Eger":
            sonuc = [on]
            for n, (kosul, govde) in enumerate(d.kollar):
                if kosul is None and self._cikis() is not None:
                    sonuc.append(f"{i}elif T.bekleyen == null:")   # koşulda hata: hiçbir kol
                elif kosul is None:
                    sonuc.append(f"{i}else:")
                else:
                    sonuc.append(f"{i}{'if' if n == 0 else 'elif'} {self.kosul(kosul)}:")
                sonuc += self.govde(govde.deyimler, g + 1)
            return sonuc
        if t == "Tekrar":
            s = self._yeni("_i")
            return ([on, f"{i}for {s} in range(T.kez({self.ifade(d.sayi)})):"]
                    + self.dongu_govdesi(d, g + 1))
        if t == "Her":
            e = self._yeni("_e")
            return ([on, f"{i}for {e} in T.gez({self.ifade(d.liste)}):",
                     f"{i}\t{self.ad(d.degisken)} = {e}"]
                    + self.dongu_govdesi(d, g + 1))
        if t == "Iken":
            # Koşul her turda yeniden hesaplanır: hata verirse iletide yine bu satır yazmalı.
            return ([on, f"{i}while true:", "\t" + on, f"{i}\tif not ({self.kosul(d.kosul)}): break"]
                    + self.dongu_govdesi(d, g + 1))
        raise ValueError(f"Oyunda kullanılamayan deyim: {t}")

    def dongu_govdesi(self, d: Dugum, g: int) -> List[str]:
        self.baglam.append(("dongu", None))
        try:
            return self.govde(d.govde.deyimler, g)
        finally:
            self.baglam.pop()

    @dosyada
    def tur_tanimi(self, d: Dugum):
        """tür Ad: → alan varsayılanı işlevleri, bu'lu komut işlevleri ve _ready'de kurulan tanım."""
        tk = gd_kodla(d.ad)
        islevler, varsayilanlar, komutlar = [], [], []
        for a in d.alanlar:
            if a.varsayilan is None:
                varsayilanlar.append("null")
            else:
                f = f"td_{tk}_{gd_kodla(a.ad)}"
                islevler += [f"func {f}():", f"\treturn {self.ifade(a.varsayilan)}", ""]
                varsayilanlar.append(f'Callable(self, "{f}")')
        for k in d.komutlar:
            f = f"m_{tk}_{gd_kodla(k.ad)}"
            islevler += self.komut(k, ad=f, bu=True)
            adlar = ", ".join(gd_yazi(g.ad) for g in k.girdiler)
            komutlar.append(f'{gd_yazi(k.ad)}: [Callable(self, "{f}"), [{adlar}]]')
        alanlar = ", ".join(gd_yazi(a.ad) for a in d.alanlar)
        gorunen = gd_yazi(d.ad.rsplit(".", 1)[-1])   # kitaplıktan gelen tür: "okul.Öğrenci" → "Öğrenci"
        kur = (f"\tt_{tk} = T.tur_tanim({gorunen},[{alanlar}], [{', '.join(varsayilanlar)}], "
               f"{{{', '.join(komutlar)}}})")
        return islevler, kur

    @dosyada
    def komut(self, d: Dugum, ad=None, bu=False) -> List[str]:
        globaller = set(self.b.islev_globalleri.get(id(d), []))
        parametreler = ["v_bu"] if bu else []
        for g in d.girdiler:
            p = f"v_{gd_kodla(g.ad)}"
            parametreler.append(p if g.varsayilan is None else f"{p} = {YOK}")
        girdi_adlari = {g.ad for g in d.girdiler} | ({"bu"} if bu else set())
        yereller = _yerel_atamalar(d.govde, globaller) - girdi_adlari
        satirlar = [f"func {ad or 'k_' + gd_kodla(d.ad)}({', '.join(parametreler)}):"]
        if self.dene_kipi:                  # hata bekliyorken komut hiç çalışmaz
            satirlar.append("\tif T.bekleyen != null: return null")
        for g in d.girdiler:
            if g.varsayilan is not None:
                p, deger = f"v_{gd_kodla(g.ad)}", self.ifade(g.varsayilan)
                if girdiye_bakar(d, g.varsayilan):
                    islev = f"d_{ad or 'k_' + gd_kodla(d.ad)}_{gd_kodla(g.ad)}"
                    satirlar[:0] = [f"func {islev}():", f"\treturn {deger}", ""]
                    deger = f"{islev}()"
                satirlar.append(f"\tif typeof({p}) == TYPE_STRING and {p} == {YOK}: {p} = {deger}")
        for y in sorted(yereller):
            satirlar.append(f"\tvar v_{gd_kodla(y)} = null")
        self.yereller.append(girdi_adlari | yereller)
        eski, self.baglam = self.baglam, [("komut", None)]
        satirlar.append("\tvar _satir = T.satir")
        govde = self.govde(d.govde.deyimler, 1) + ["\tT.satir = _satir", "\treturn null"]
        satirlar += self.derinlik_say(govde) if self.ozyineli(d) else govde
        self.baglam = eski
        self.yereller.pop()
        return satirlar + [""]

    def olay_cagrisi(self, ad: str, *verilen: str) -> str:
        """Olay komutu yazıldığı kadar girdiyle çağrılır: komut her_kare(): süreyi istemez."""
        adet = len(self.b.islevler[ad].girdiler)
        return f"k_{gd_kodla(ad)}({', '.join(verilen[:adet])})"

    def degisken(self, ad: str) -> str:
        """Program değerinin (betik değişkeninin) tanımı."""
        return f"var v_{gd_kodla(ad)} = null"

    def ek_degiskenler(self) -> List[str]:
        """main.gd'nin başındaki, programda olmayan değişkenler (hızlı yolda kullanılır)."""
        return []

    def uret(self) -> str:
        out = ["# TürKod tarafından TYD programından üretildi; elle değiştirmeyin.",
               "extends Node2D", "",
               'const T = preload("res://tyd.gd")',
               'const O = preload("res://tyd_oyun.gd")',
               'const O3 = preload("res://tyd_oyun3b.gd")', ""]
        if any(d.alan_adi in OYUN_HAZIR for _a, d in self.b.alanlar):
            # Yalnızca dosya / tarih kullanan oyunlarda: öbür oyunların main.gd'si değişmez.
            out.insert(-1, 'const HK = preload("res://tyd_hazir.gd")')
        adlar = sorted(set(self.b.program_degerleri) | {a[0] for a in self.b.alanlar}
                       | set(self.kopruler))
        for ad in adlar:
            out.append(self.degisken(ad))
        turler = [d for d in self.agac.deyimler if d.tur == "TurTanim"]
        for d in turler:
            out.append(f"var t_{gd_kodla(d.ad)} = null")
        out += self.ek_degiskenler()
        out.append("")
        kurulumlar = []
        for d in self.agac.deyimler:
            if d.tur == "Hesapla":
                out += [f"func h_{gd_kodla(d.ad)}():", f"\treturn {self.ifade(d.deger)}", ""]
            elif d.tur == "Islev":
                out += self.komut(d)
            elif d.tur == "TurTanim":
                islevler, kur = self.tur_tanimi(d)
                out += islevler
                kurulumlar.append(kur)
        out += ["func _ready():", "\tT.kok = self", f"\tT.dizin = {gd_yazi(self.dizin)}"]
        turler = [f"[{gd_yazi(t.yabanci)}, {gd_yazi(t.ad)}, {{" + ", ".join(
            f"{gd_yazi(u.ad)}: [{gd_yazi(u.yabanci)}, {gd_yazi(u.cesit)}, [{', '.join(gd_yazi(g.ad) for g in u.girdiler)}]]"
            for u in t.uyeler.values()) + "}]" for k in self.b.kopruler if "godot" in k.hedefler for t in k.turler.values()]
        if turler:
            out.append(f"\tT.kopru_turleri = [{', '.join(turler)}]")
        out += kurulumlar
        govde = self.govde(self.agac.deyimler, 1)
        if self.dosyalar:                         # kitaplıktan gelen satırların dosyaları (satir_yeri.py)
            out.append(f"\tT.dosyalar = [{', '.join(map(gd_yazi, self.dosyalar))}]")
        out += govde
        out.append("")
        if "her_kare" in self.b.islevler:
            out += ["func _process(delta):", "\tif T.durdu: return",
                    "\t" + self.olay_cagrisi("her_kare", "delta"), ""]
        out += ["func _physics_process(delta):", "\tif T.durdu: return",
                "\tT.fizik_adimi(delta)", ""]
        if "çarpışınca" in self.b.islevler:
            # tyd.gd çarpışmayı ana düğümün "tyd_carpisma" işleviyle bildirir
            out += ["func tyd_carpisma(a, b):", "\tif T.durdu: return",
                    "\t" + self.olay_cagrisi("çarpışınca", "a", "b"), ""]
        # oyun.sahne("ad"): ekran temizlenince aynı adlı (girdisiz) komut çalışır.
        sahneler = [ad for ad, f in self.b.islevler.items()
                    if all(g.varsayilan is not None for g in f.girdiler)]
        if sahneler:
            out += ["func tyd_sahne(ad):", "\tmatch ad:"]
            for ad in sahneler:
                out += [f"\t\t{gd_yazi(ad)}:", f"\t\t\tk_{gd_kodla(ad)}()", "\t\t\treturn true"]
            out += ["\treturn false", ""]
        # Fare / dokunma: tyd_oyun.gd'deki Dokunma ana düğümün bu işlevlerini çağırır.
        for ad, islev, girdiler in (("ekrana_basılınca", "tyd_ekrana_basildi", ("x", "y")),
                                    ("nesneye_basılınca", "tyd_nesneye_basildi", ("nesne",))):
            if ad in self.b.islevler:
                out += [f"func {islev}({', '.join(girdiler)}):", "\tif T.durdu: return",
                        "\t" + self.olay_cagrisi(ad, *girdiler), ""]
        if "tuşa_basılınca" in self.b.islevler:
            if any(d.tur == "Uye" and d.ad == "ekran_tuşu" for ana in self.agac.deyimler for d in dugumler(ana)):
                out += ["func tyd_tusa_basildi(tus):", "\tif T.durdu: return",
                        "\t" + self.olay_cagrisi("tuşa_basılınca", "tus"), ""]
            out += ["func _unhandled_input(olay):", "\tif T.durdu: return",
                    "\tif olay is InputEventKey and olay.pressed and not olay.echo:",
                    "\t\t" + self.olay_cagrisi("tuşa_basılınca", "T.tus_adi(olay)"), ""]
        return "\n".join(out) + "\n"


def gdscripte(agac: Dugum, bilgi: Bilgi, dizin: str = "", hizli: bool = True) -> str:
    """hizli=False: her işlemi denetleyen yol (testler iki yolun sonucunu karşılaştırır)."""
    from .birlestir import birlestir
    from .gd_hizli import HizliUretici
    agac, bilgi = birlestir(agac, bilgi, "oyun")      # kullan "x.tyd": kitaplık oyuna eklenir
    return (HizliUretici if hizli else GdUretici)(agac, bilgi, dizin).uret()
