"""TYD → GDScript üretici (oyun alanı, Godot 4).

`kullan oyun` içeren programdan Godot projesinin `main.gd` betiğini üretir. Değer anlamı
`tyd.gd` (T) çalışma kitaplığından gelir; oyun nesneleri ve API `tyd_oyun.gd`'dedir (O).
Program değerleri betik değişkenidir, komutlar işlevdir, `hesapla` işlevdir; olay komutları
(`her_kare`, `tuşa_basılınca`) Godot'un `_process` / `_unhandled_input` işlevlerinden
çağrılır. Her deyimden önce `T.satir` yazılır: hata iletisi kaynak satırını söyler.

Adlar ASCII'ye kodlanır (GDScript adlarında Türkçe harf kullanılmaz): ş → _u15f_.
"""
from typing import List, Set

from .agac import Dugum
from .denetci import YERLESIKLER, Bilgi
from .uretici import _yerel_atamalar

YOK = '"\\u0001tyd_yok"'


def gd_kodla(ad: str) -> str:
    return "".join(c if (c.isascii() and (c.isalnum() or c == "_")) else f"_u{ord(c):x}_"
                   for c in ad)


def gd_yazi(metin: str) -> str:
    kacis = {"\\": "\\\\", '"': '\\"', "\n": "\\n", "\r": "\\r", "\t": "\\t"}
    return '"' + "".join(kacis.get(c, c) for c in metin) + '"'


def _sayi(deger) -> str:
    if isinstance(deger, float):
        r = repr(deger)
        return r if ("." in r or "e" in r) else r + ".0"
    return str(deger)


class GdUretici:
    def __init__(self, agac: Dugum, bilgi: Bilgi, dizin: str = ""):
        self.agac = agac
        self.b = bilgi
        self.dizin = dizin
        self.yereller: List[Set[str]] = []
        self.sayac = 0
        # godot karşılığı olan köprüler: takma ad → Kopru (Godot sınıfına/tekiline bağlanır)
        self.kopruler = {}
        for d in agac.deyimler:
            if d.tur == "Kullan" and id(d) in bilgi.kopru_dugumleri:
                k = bilgi.kopruler[bilgi.kopru_dugumleri[id(d)]]
                if "godot" in k.hedefler:
                    self.kopruler[d.takma or k.ad] = k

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
                gd_yazi(p) if isinstance(p, str) else self.ifade(p) for p in d.parcalar) + "])"
        if t == "Sozluk":
            return "T.sozluk_yap([" + ", ".join(
                f"{self.ifade(k)}, {self.ifade(v)}" for k, v in d.ciftler) + "])"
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
                return (f"(T.kosul({self.ifade(d.sol)}) {'and' if d.op == 've' else 'or'} "
                        f"T.kosul({self.ifade(d.sag)}))")
            return f"T.islem({gd_yazi(d.op)}, {self.ifade(d.sol)}, {self.ifade(d.sag)})"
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

    def cagri(self, d: Dugum) -> str:
        h = d.hedef
        konumlu = [self.ifade(a) for a in d.argumanlar]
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
                raise ValueError(f"Godot'ta \"{h.ad}\" komutuna \"{next(iter(adli))}\" girdisi "
                                 f"adıyla verilemiyor; girdileri sırayla yazın.")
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
        satirlar = []
        for d in deyimler:
            satirlar += self.deyim(d, g)
        return satirlar or ["\t" * g + "pass"]

    def deyim(self, d: Dugum, g: int) -> List[str]:
        t = d.tur
        i = "\t" * g
        satir = d.ilk().satir if d.ilk() else 0
        on = f"{i}T.satir = {satir}"
        if t == "Atama":
            h = d.hedef
            ku = self.kopru(h) if h.tur == "Uye" else None
            if ku is not None:
                return [on, f"{i}T.godot_ata({self.ifade(h.nesne)}, {gd_yazi(ku[1].yabanci)}, "
                            f"{self.ifade(d.deger)})"]
            if h.tur == "Uye":
                return [on, f"{i}T.ata({self.ifade(h.nesne)}, {gd_yazi(h.ad)}, {self.ifade(d.deger)})"]
            return [on, f"{i}{self.ad(h.ad)} = {self.ifade(d.deger)}"]
        if t in ("Hesapla", "Islev", "TurTanim", "Test", "Dogrula"):
            return []                       # test blokları yalnızca turkod test ile (Python'da)
        if t == "Dene":
            raise ValueError("Oyunda dene/olmazsa kullanılamaz; değeri önce eğer ile denetleyin.")
        if t == "Kullan" and id(d) in self.b.kopru_dugumleri:
            k = self.b.kopruler[self.b.kopru_dugumleri[id(d)]]
            ad = d.takma or k.ad
            if ad in self.kopruler:
                return [on, f"{i}v_{gd_kodla(ad)} = T.godot_nesnesi({gd_yazi(k.hedefler['godot'])})"]
        if t == "Kullan":
            raise ValueError("Bu köprü oyunda çalışmıyor; köprüye godot karşılığı ya da TYD ile "
                             "yazılmış bir yedek ekleyin: tyd \"yedek.tyd\"")
        if t == "KullanAlan":
            ad = d.takma or d.alan_adi
            sinif = "O3.Oyun3B" if d.alan_adi == "oyun3b" else "O.Oyun"
            return [on, f"{i}v_{gd_kodla(ad)} = {sinif}.new(self)"]
        if t == "Yazdir":
            return [on, f"{i}T.yazdir([{', '.join(self.ifade(x) for x in d.degerler)}])"]
        if t == "Dondur":
            return [on, f"{i}return {self.ifade(d.deger) if d.deger is not None else 'null'}"]
        if t == "Dur":
            return [f"{i}break"]
        if t == "Sonraki":
            return [f"{i}continue"]
        if t == "IfadeDeyim":
            return [on, f"{i}{self.ifade(d.ifade)}"]
        if t == "Eger":
            sonuc = [on]
            for n, (kosul, govde) in enumerate(d.kollar):
                if kosul is None:
                    sonuc.append(f"{i}else:")
                else:
                    sonuc.append(f"{i}{'if' if n == 0 else 'elif'} T.kosul({self.ifade(kosul)}):")
                sonuc += self.govde(govde.deyimler, g + 1)
            return sonuc
        if t == "Tekrar":
            s = self._yeni("_i")
            return ([on, f"{i}for {s} in range(T.kez({self.ifade(d.sayi)})):"]
                    + self.govde(d.govde.deyimler, g + 1))
        if t == "Her":
            e = self._yeni("_e")
            return ([on, f"{i}for {e} in T.gez({self.ifade(d.liste)}):",
                     f"{i}\t{self.ad(d.degisken)} = {e}"]
                    + self.govde(d.govde.deyimler, g + 1))
        if t == "Iken":
            return ([on, f"{i}while T.kosul({self.ifade(d.kosul)}):"]
                    + self.govde(d.govde.deyimler, g + 1))
        raise ValueError(f"Oyunda kullanılamayan deyim: {t}")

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

    def komut(self, d: Dugum, ad=None, bu=False) -> List[str]:
        globaller = set(self.b.islev_globalleri.get(id(d), []))
        parametreler = ["v_bu"] if bu else []
        for g in d.girdiler:
            p = f"v_{gd_kodla(g.ad)}"
            parametreler.append(p if g.varsayilan is None else f"{p} = {YOK}")
        girdi_adlari = {g.ad for g in d.girdiler} | ({"bu"} if bu else set())
        yereller = _yerel_atamalar(d.govde, globaller) - girdi_adlari
        satirlar = [f"func {ad or 'k_' + gd_kodla(d.ad)}({', '.join(parametreler)}):"]
        for g in d.girdiler:
            if g.varsayilan is not None:
                p = f"v_{gd_kodla(g.ad)}"
                satirlar.append(f"\tif typeof({p}) == TYPE_STRING and {p} == {YOK}: "
                                f"{p} = {self.ifade(g.varsayilan)}")
        for y in sorted(yereller):
            satirlar.append(f"\tvar v_{gd_kodla(y)} = null")
        self.yereller.append(girdi_adlari | yereller)
        satirlar += self.govde(d.govde.deyimler, 1)
        self.yereller.pop()
        satirlar += ["\treturn null", ""]
        return satirlar

    def uret(self) -> str:
        out = ["# TürKod tarafından TYD programından üretildi; elle değiştirmeyin.",
               "extends Node2D", "",
               'const T = preload("res://tyd.gd")',
               'const O = preload("res://tyd_oyun.gd")',
               'const O3 = preload("res://tyd_oyun3b.gd")', ""]
        adlar = sorted(set(self.b.program_degerleri) | {a[0] for a in self.b.alanlar}
                       | set(self.kopruler))
        for ad in adlar:
            out.append(f"var v_{gd_kodla(ad)} = null")
        turler = [d for d in self.agac.deyimler if d.tur == "TurTanim"]
        for d in turler:
            out.append(f"var t_{gd_kodla(d.ad)} = null")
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
        out += kurulumlar
        out += self.govde(self.agac.deyimler, 1)
        out.append("")
        if "her_kare" in self.b.islevler:
            out += ["func _process(delta):", "\tif T.durdu: return",
                    f"\tk_{gd_kodla('her_kare')}(delta)", ""]
        out += ["func _physics_process(delta):", "\tif T.durdu: return",
                "\tT.fizik_adimi(delta)", ""]
        if "çarpışınca" in self.b.islevler:
            # tyd.gd çarpışmayı ana düğümün "tyd_carpisma" işleviyle bildirir
            out += ["func tyd_carpisma(a, b):", "\tif T.durdu: return",
                    f"\tk_{gd_kodla('çarpışınca')}(a, b)", ""]
        # oyun.sahne("ad"): ekran temizlenince aynı adlı (girdisiz) komut çalışır.
        sahneler = [ad for ad, f in self.b.islevler.items()
                    if all(g.varsayilan is not None for g in f.girdiler)]
        if sahneler:
            out += ["func tyd_sahne(ad):", "\tmatch ad:"]
            for ad in sahneler:
                out += [f"\t\t{gd_yazi(ad)}:", f"\t\t\tk_{gd_kodla(ad)}()", "\t\t\treturn true"]
            out += ["\treturn false", ""]
        if "tuşa_basılınca" in self.b.islevler:
            out += ["func _unhandled_input(olay):", "\tif T.durdu: return",
                    "\tif olay is InputEventKey and olay.pressed and not olay.echo:",
                    f"\t\tk_{gd_kodla('tuşa_basılınca')}(T.tus_adi(olay))", ""]
        return "\n".join(out) + "\n"


def gdscripte(agac: Dugum, bilgi: Bilgi, dizin: str = "") -> str:
    from .birlestir import birlestir
    agac, bilgi = birlestir(agac, bilgi, "oyun")      # kullan "x.tyd": kitaplık oyuna eklenir
    return GdUretici(agac, bilgi, dizin).uret()
