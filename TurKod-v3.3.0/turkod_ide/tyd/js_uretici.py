"""TYD → JavaScript üretici (kitaplıkları npm paketine dönüştürmek için).

Denetlenmiş bir TYD kitaplığından ES modülü üretir. Değer anlamı çalışma kitaplığındaki
(kitaplik/tyd_calisma.js) işlevlerle sağlanır; bu kitaplık Python (calisma.py) ve Dart
(tyd_oynatici/lib/yorumlayici.dart) çalışma kitaplıklarıyla aynı davranır.

Adlar Dart üreticideki gibidir: değerler ve yerel adlar `v_`, komutlar `k_`, hesaplanan
değerler `h_` (her çağrıda yeniden hesaplanır) önekini alır; ASCII dışı harfler `$<onaltılık>$`
biçiminde kodlanır. Dışarıya Türkçe adlarla (ve ASCII takma adlarıyla) verilir.
"""
import json
import os
from typing import List, Set

from .agac import Dugum
from .denetci import YERLESIKLER, Bilgi
from .dart_uretici import _kodla
from .eszamansiz import coz as eszamansiz_coz
from .uretici import _yerel_atamalar, girdiye_bakar


def _katla(ad: str) -> str:
    return ad.translate(str.maketrans("çÇğĞıİöÖşŞüÜâÂîÎûÛ", "cCgGiIoOsSuUaAiIuU"))


def js_yazi(metin: str) -> str:
    return json.dumps(metin, ensure_ascii=False)


class _Satir(str):
    """Üretilen JavaScript satırı; yer = (TYD dosyası ya da None, satır, sütun)."""
    yer = None


def _isaretle(satirlar, d: Dugum, dosya) -> List[str]:
    """Henüz yeri bilinmeyen satırlara d deyiminin yerini yazar (içerideki deyimler kendi yerini korur)."""
    b = d.ilk()
    for i, s in enumerate(satirlar):
        if b is not None and getattr(s, "yer", None) is None:
            satirlar[i] = _Satir(s)
            satirlar[i].yer = (dosya, b.satir, b.sutun)
    return satirlar


_TABAN64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"


def _vlq(n: int) -> str:
    n = -n << 1 | 1 if n < 0 else n << 1
    sonuc = ""
    while True:
        n, basamak = n >> 5, n & 31
        sonuc += _TABAN64[basamak | (32 if n else 0)]
        if not n:
            return sonuc


def satir_haritasi(satirlar, ana_yol: str) -> dict:
    """Kaynak haritası (v3): üretilen index.js'in her satırı TYD dosyasındaki yerine bağlanır."""
    kaynaklar: List[str] = []
    parcalar, onceki = [], (0, 0, 0)
    for s in satirlar:
        yer = getattr(s, "yer", None)
        if yer is None:
            parcalar.append("A")               # yeri yok: önceki satırın yeri sanılmasın
        else:
            yol = yer[0] or ana_yol
            if yol not in kaynaklar:
                kaynaklar.append(yol)
            simdi = (kaynaklar.index(yol), yer[1] - 1, max(yer[2] - 1, 0))
            parcalar.append("A" + "".join(_vlq(a - b) for a, b in zip(simdi, onceki)))
            onceki = simdi
        parcalar += [""] * s.count("\n")
    icerik = []
    for yol in kaynaklar:
        with open(yol, encoding="utf-8-sig") as f:
            icerik.append(f.read())
    dizin = os.path.dirname(os.path.abspath(ana_yol))
    adlar = [os.path.relpath(os.path.abspath(y), dizin).replace(os.sep, "/")
             if os.path.splitdrive(os.path.abspath(y))[0] == os.path.splitdrive(dizin)[0]
             else os.path.basename(y) for y in kaynaklar]
    return {"version": 3, "file": "index.js", "sources": adlar, "sourcesContent": icerik, "names": [],
            "mappings": ";".join(parcalar)}


def _sayi(deger) -> str:
    if isinstance(deger, float):
        return repr(deger)
    if abs(deger) >= 2 ** 53:
        return f"{deger}n"                  # BigInt (tyd_calisma.js: sayılar)
    return str(deger)


_TUR_DENETIMI = ("sayı", "yazı", "mantık", "liste")


def _her_yerde(d: Dugum) -> bool:
    """kullan matematik / internet: JavaScript'te de çalışan hazır kitaplık (tyd_calisma.js
    alanAc; internet fetch ile, sonucu beklenir)."""
    from .alanlar import HER_YERDE_ALANLARI
    return d.python is None and (d.alan_adi in HER_YERDE_ALANLARI or d.alan_adi == "internet")


class JsUretici:
    def __init__(self, agac: Dugum, bilgi: Bilgi):
        self.agac = agac
        self.b = bilgi
        self.yereller: List[Set[str]] = []
        self.sayac = 0
        self.dosya = None                 # çevrilen deyimin TYD dosyası (None: kitaplığın kendisi)
        self.satirlar: List[str] = []
        self.hata_yigini = []             # iç içe olmazsa bloklarının hata değişkenleri
        # javascript karşılığı olan köprüler: takma ad → Kopru (npm paketine bağlanır)
        self.kopruler = {}
        for d in agac.deyimler:
            if d.tur == "Kullan" and id(d) in bilgi.kopru_dugumleri:
                k = bilgi.kopruler[bilgi.kopru_dugumleri[id(d)]]
                if "javascript" in k.hedefler:
                    self.kopruler[d.takma or k.ad] = k
        # eşzamansız köprü komutları: bekleyen komutlar async, çağrıları await olur
        self.es = eszamansiz_coz(agac, bilgi)

    def kopru(self, d: Dugum):
        if d.tur == "Uye" and d.nesne.tur == "Ad" and d.nesne.ad in self.kopruler                 and not self.yerel_mi(d.nesne.ad):
            k = self.kopruler[d.nesne.ad]
            return k, k.uyeler.get(d.ad)
        return None

    def _yeni(self, onek="_t"):
        self.sayac += 1
        return f"{onek}{self.sayac}"

    def yerel_mi(self, ad):
        return any(ad in k for k in self.yereller)

    def ad(self, ad: str) -> str:
        if ad == "hata" and self.hata_yigini:
            return self.hata_yigini[-1]
        if self.yerel_mi(ad):
            return "v_" + _kodla(ad)
        if ad in self.kopruler:
            return "v_" + _kodla(ad)
        if ad in self.b.hesaplananlar:
            return f"h_{_kodla(ad)}()"
        if ad in self.b.program_degerleri:
            return "v_" + _kodla(ad)
        if ad in self.b.islevler:
            return "k_" + _kodla(ad)
        if ad in self.b.turler:
            return "t_" + _kodla(ad)
        if ad in YERLESIKLER:
            return f"T.yerlesikler[{js_yazi(ad)}]"
        return "v_" + _kodla(ad)

    # ----------------------------------------------------------- ifadeler
    def ifade(self, d: Dugum) -> str:
        s = self._ifade(d)
        if d.tur == "Cagri" and self.es.bekler(d):
            return f"(await {s})"                 # sonucu hemen gelmeyen köprü komutu
        return s

    def _ifade(self, d: Dugum) -> str:
        t = d.tur
        if t == "Sayi":
            return _sayi(d.deger)
        if t == "Yazi":
            return js_yazi(d.deger)
        if t == "Bicimli":
            return "T.bicim([" + ", ".join(
                js_yazi(p) if isinstance(p, str) else self.ifade(p) for p in d.parcalar) + "])"
        if t == "Sozluk":
            return "T.sozluk([" + ", ".join(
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
                return (f"(T.kosul({self.ifade(d.sol)}) {'&&' if d.op == 've' else '||'} "
                        f"T.kosul({self.ifade(d.sag)}))")
            return f"T.islem({js_yazi(d.op)}, {self.ifade(d.sol)}, {self.ifade(d.sag)})"
        if t == "Cagri":
            h = d.hedef
            if h.tur == "Ad" and not self.yerel_mi(h.ad) and h.ad in self.b.turler \
                    and h.ad not in self.b.program_degerleri:
                # Tür kurucusu: alanlar sırayla ya da adıyla.
                arg = ", ".join(self.ifade(a) for a in d.argumanlar)
                adli = ", ".join(f"{js_yazi(ab.metin)}: {self.ifade(a)}" for ab, a in (d.adli or []))
                return f"T.kur(t_{_kodla(h.ad)}, [{arg}], {{{adli}}})"
            komut = (h.tur == "Ad" and not self.yerel_mi(h.ad) and h.ad in self.b.islevler
                     and h.ad not in self.b.program_degerleri)
            ku = self.kopru(h)
            if d.adli and ku is not None and ku[1] is not None:
                # Paket komutları yalnızca sırayla girdi alır: adlı girdiler köprüdeki sıraya dizilir.
                adli = {ab.metin: a for ab, a in d.adli}
                parcalar = [self.ifade(a) for a in d.argumanlar]
                for g in [g for g in ku[1].girdiler if not g.yalniz_adli][len(parcalar):]:
                    if g.ad not in adli:
                        break
                    parcalar.append(self.ifade(adli.pop(g.ad)))
                if adli:
                    raise ValueError(f"{d.ilk().satir}. satırda: JavaScript'te \"{h.ad}\" komutuna "
                                     f"\"{next(iter(adli))}\" girdisi adıyla verilemiyor; "
                                     f"girdileri sırayla yazın.")
                return f"T.cagir({self.ifade(h)}, [{', '.join(parcalar)}])"
            if d.adli and not komut and (h.tur == "Uye" or (h.tur == "Ad" and h.ad in YERLESIKLER
                                                            and not self.yerel_mi(h.ad))):
                # Yerleşik komut / liste yöntemi: aralık(1, 9, adım: 2), sırala(göre: f)
                arg = ", ".join(self.ifade(a) for a in d.argumanlar)
                adli = ", ".join(f"{js_yazi(ab.metin)}: {self.ifade(a)}" for ab, a in d.adli)
                return f"T.cagirAdli({self.ifade(h)}, [{arg}], {{{adli}}})"
            if d.adli and not komut:
                raise ValueError(f"{d.ilk().satir}. satırda: Adlı girdiler JavaScript'te yalnızca "
                                 "kendi komutlarında, türlerde ve hazır komutlarda kullanılabilir; "
                                 "buradaki girdileri sırayla yazın.")
            if komut:
                f = self.b.islevler[h.ad]
                parcalar = [self.ifade(a) for a in d.argumanlar]
                adli = {ab.metin: a for ab, a in (d.adli or [])}
                if adli:
                    for g in f.girdiler[len(parcalar):]:
                        parcalar.append(self.ifade(adli[g.ad]) if g.ad in adli else "T.YOK")
                    while parcalar and parcalar[-1] == "T.YOK":
                        parcalar.pop()
                return f"k_{_kodla(h.ad)}({', '.join(parcalar)})"
            arg = ", ".join(self.ifade(a) for a in d.argumanlar)
            return f"T.cagir({self.ifade(h)}, [{arg}])"
        if t == "Uye":
            return f"T.uye({self.ifade(d.nesne)}, {js_yazi(d.ad)})"
        raise ValueError(f"Çevrilemeyen düğüm: {t}")

    def kosul(self, d: Dugum) -> str:
        return f"T.kosul({self.ifade(d)})"

    # ----------------------------------------------------------- deyimler
    def govde(self, deyimler, g: int) -> List[str]:
        satirlar, eski = [], self.dosya
        for d in deyimler:
            self.dosya = d.alan.get("kaynak_dosya") or eski        # içindeki deyimler de o dosyadadır
            satirlar += _isaretle(self.deyim(d, g), d, self.dosya)
        self.dosya = eski
        return satirlar

    def deyim(self, d: Dugum, g: int) -> List[str]:
        t = d.tur
        i = "  " * g
        if t == "Atama":
            h = d.hedef
            if h.tur == "Uye":
                return [f"{i}T.ata({self.ifade(h.nesne)}, {js_yazi(h.ad)}, {self.ifade(d.deger)});"]
            if h.tur != "Ad":
                return [f"{i}throw new T.TydHata(\"Bu değer değiştirilemiyor.\");"]
            return [f"{i}{self.ad(h.ad)} = {self.ifade(d.deger)};"]
        if t in ("Hesapla", "Islev", "TurTanim", "Test"):
            return []                             # test blokları yalnızca turkod test ile çalışır
        if t == "Dene":
            h, m = self._yeni("_h"), self._yeni("_hata")
            sonuc = ([f"{i}try {{"] + self.govde(d.govde.deyimler, g + 1)
                     + [f"{i}}} catch ({h}) {{", f"{i}  let {m} = T.hataMetni({h});"])
            self.hata_yigini.append(m)            # hata yalnızca bu bloğun içinde geçerlidir
            sonuc += self.govde(d.hata_govde.deyimler, g + 1) + [f"{i}}}"]
            self.hata_yigini.pop()
            return sonuc
        if t == "Kullan" and id(d) in self.b.kopru_dugumleri:
            k = self.b.kopruler[self.b.kopru_dugumleri[id(d)]]
            if (d.takma or k.ad) in self.kopruler:
                return []                         # dosyanın başında içe aktarıldı
        if t == "Kullan":
            raise ValueError(f"{d.ilk().satir}. satırda: Bu köprü JavaScript'te çalışmıyor; köprüye "
                             "javascript karşılığı ya da TYD ile yazılmış bir yedek ekleyin: "
                             "tyd \"yedek.tyd\"")
        if t == "KullanAlan" and _her_yerde(d):
            return [f"{i}{self.ad(d.takma or d.alan_adi)} = T.alanAc({js_yazi(d.alan_adi)});"]
        if t == "KullanAlan":
            raise ValueError(f"{d.ilk().satir}. satırda: Yapay zekâ, hazır kitaplık (matematik "
                             "dışında) ve Python kapısı JavaScript'te çalışmıyor; bunlar yalnızca "
                             "Python'la çalışır.")
        if t == "Yazdir":
            return [f"{i}T.yazdir([{', '.join(self.ifade(x) for x in d.degerler)}]);"]
        if t == "Dondur":
            return [f"{i}return {self.ifade(d.deger) if d.deger is not None else 'null'};"]
        if t == "Dur":
            return [f"{i}break;"]
        if t == "Sonraki":
            return [f"{i}continue;"]
        if t == "IfadeDeyim":
            return [f"{i}{self.ifade(d.ifade)};"]
        if t == "Eger":
            sonuc = []
            for n, (kosul, govde) in enumerate(d.kollar):
                if kosul is None:
                    sonuc.append(f"{i}}} else {{")
                else:
                    bas = "if" if n == 0 else "} else if"
                    sonuc.append(f"{i}{bas} ({self.kosul(kosul)}) {{")
                sonuc += self.govde(govde.deyimler, g + 1)
            sonuc.append(f"{i}}}")
            return sonuc
        if t == "Tekrar":
            s = self._yeni("_i")
            return ([f"{i}for (let {s} = 0, {s}n = T.kez({self.ifade(d.sayi)}); {s} < {s}n; {s}++) {{"]
                    + self.govde(d.govde.deyimler, g + 1) + [f"{i}}}"])
        if t == "Her":
            e = self._yeni("_e")
            return ([f"{i}for (const {e} of T.gez({self.ifade(d.liste)})) {{",
                     f"{i}  {self.ad(d.degisken)} = {e};"]
                    + self.govde(d.govde.deyimler, g + 1) + [f"{i}}}"])
        if t == "Iken":
            return ([f"{i}while ({self.kosul(d.kosul)}) {{"]
                    + self.govde(d.govde.deyimler, g + 1) + [f"{i}}}"])
        raise ValueError(f"Çevrilemeyen deyim: {t}")

    # ----------------------------------------------------------- tanımlar
    def komut(self, d: Dugum, tur=None) -> List[str]:
        globaller = set(self.b.islev_globalleri.get(id(d), []))
        zorunlu = [g for g in d.girdiler if g.varsayilan is None]
        parametreler = ", ".join(
            f"v_{_kodla(g.ad)}" + ("" if g.varsayilan is None else " = T.YOK") for g in d.girdiler)
        girdi_adlari = {g.ad for g in d.girdiler}
        ad = f"k_{_kodla(d.ad)}"
        sayi = "arguments.length"
        if tur is not None:                    # türün komutu: nesne gizli ilk girdi (bu)
            girdi_adlari.add("bu")
            parametreler = "v_bu" + (", " + parametreler if parametreler else "")
            ad = f"m_{_kodla(tur)}__{_kodla(d.ad)}"
            sayi = "arguments.length - 1"
        yereller = _yerel_atamalar(d.govde, globaller) - girdi_adlari
        bekler = tur is None and d.ad in self.es.komutlar
        satirlar = [f"{'async ' if bekler else ''}function {ad}({parametreler}) {{",
                    f"  T.girdiSayisi({js_yazi(d.ad)}, {len(zorunlu)}, {len(d.girdiler)}, "
                    f"{sayi});"]
        for g in d.girdiler:
            v = f"v_{_kodla(g.ad)}"
            if g.varsayilan is not None:
                deger = self.ifade(g.varsayilan)
                if girdiye_bakar(d, g.varsayilan) and not self.es.icerir(g.varsayilan):
                    satirlar.insert(0, f"const d_{ad}_{_kodla(g.ad)} = () => {deger};")
                    deger = f"d_{ad}_{_kodla(g.ad)}()"
                satirlar.append(f"  if ({v} === T.YOK) {v} = {deger};")
            elif g.tip in _TUR_DENETIMI:
                satirlar.append(f"  T.turDenetle({js_yazi(d.ad)}, {js_yazi(g.ad)}, {v}, "
                                f"{js_yazi(g.tip)});")
        for y in sorted(yereller):
            satirlar.append(f"  let v_{_kodla(y)} = null;")
        self.yereller.append(girdi_adlari | yereller)
        satirlar += self.govde(d.govde.deyimler, 1)
        self.yereller.pop()
        satirlar += ["  return null;", "}", ""]
        return satirlar

    def tur_tanimi(self, d: Dugum) -> List[str]:
        """tür Ad: → komutları m_ işlevleri, tanımı t_ (T.tur: alanlar + varsayılanlar + komutlar)."""
        satirlar = []
        self.dosya = d.alan.get("kaynak_dosya")
        for k in d.komutlar:
            satirlar += _isaretle(self.komut(k, tur=d.ad), k, self.dosya)
        alanlar = ", ".join(
            f"[{js_yazi(a.ad)}, " + ("null" if a.varsayilan is None
                                    else f"() => {self.ifade(a.varsayilan)}") + "]"
            for a in d.alanlar)
        def adlar(k):
            return json.dumps([[g.ad] + ([_katla(g.ad)] if _katla(g.ad) != g.ad else [])
                               for g in k.girdiler], ensure_ascii=False)
        komutlar = ", ".join(
            f"{js_yazi(k.ad)}: T.yontem(m_{_kodla(d.ad)}__{_kodla(k.ad)}, {adlar(k)}, "
            f"{sum(1 for g in k.girdiler if g.varsayilan is None)})" for k in d.komutlar)
        satirlar.append(f"const t_{_kodla(d.ad)} = T.tur({js_yazi(d.ad.rsplit('.', 1)[-1])}, "
                        f"[{alanlar}], {{{komutlar}}});")
        satirlar.append("")
        return satirlar

    def uret(self, disariya) -> str:
        """disariya: [(tydAdı, [dışarıdaki adlar])] — komutlar ve değerler."""
        deyimler = self.agac.deyimler
        self.es.hata_ver()
        out = ["// TürKod tarafından TYD kitaplığından üretildi; elle değiştirmeyin.",
               'import * as T from "./tyd_calisma.js";']
        for n, (ad, k) in enumerate(self.kopruler.items()):
            out.append(f"import * as _paket{n} from {js_yazi(k.hedefler['javascript'])};")
        out.append("")
        for n, (ad, k) in enumerate(self.kopruler.items()):
            out.append(f"const v_{_kodla(ad)} = T.kopru(_paket{n}, "
                       f"{json.dumps(k.ozet(), ensure_ascii=False)});")
        alanlar = {a for a, d in self.b.alanlar if _her_yerde(d)}          # kullan matematik
        for ad in sorted(set(self.b.program_degerleri) | alanlar):
            out.append(f"let v_{_kodla(ad)} = null;")
        out.append("")
        for d in deyimler:
            if d.tur == "Hesapla":
                out += _isaretle([f"function h_{_kodla(d.ad)}() {{ return {self.ifade(d.deger)}; }}"], d,
                                 d.alan.get("kaynak_dosya"))
            elif d.tur == "Islev":
                self.dosya = d.alan.get("kaynak_dosya")
                out += _isaretle(self.komut(d), d, self.dosya)
        for d in deyimler:
            if d.tur == "TurTanim":
                out += _isaretle(self.tur_tanimi(d), d, d.alan.get("kaynak_dosya"))
        self.dosya = None
        out += ["", "// Kitaplığın en üstündeki değerler"]
        out += self.govde(deyimler, 0)
        out.append("")
        # Dışarıya açılan komutlar adlı girdileri de alır: harf_notu(40, { sınır: 30 }).
        for ad, _adlar in disariya:
            if ad in self.b.islevler:
                f = self.b.islevler[ad]
                adlar = [[g.ad] + ([_katla(g.ad)] if _katla(g.ad) != g.ad else []) for g in f.girdiler]
                zorunlu = sum(1 for g in f.girdiler if g.varsayilan is None)
                bekler = ad in self.es.komutlar          # Promise döndürür
                out.append(f"{'async ' if bekler else ''}function d_{_kodla(ad)}(...a) {{ return T.disari("
                           f"{'await ' if bekler else ''}k_{_kodla(ad)}(...T.adliGirdiler("
                           f"{js_yazi(ad)}, a, {json.dumps(adlar, ensure_ascii=False)}, {zorunlu}))); }}")
        aktar, varsayilan = [], []
        for ad, _adlar in disariya:
            if ad in self.b.turler and ad not in self.b.islevler:
                out.append(f"function d_{_kodla(ad)}(...a) {{ return T.kurDisari(t_{_kodla(ad)}, a); }}")
        for ad, adlar in disariya:
            if ad in self.b.islevler or ad in self.b.turler:
                ic = "d_" + _kodla(ad)
                varsayilan += [f"  {js_yazi(a)}: {ic}," for a in adlar]
            elif ad in self.b.hesaplananlar:
                ic = "h_" + _kodla(ad)
                varsayilan += [f"  get {js_yazi(a)}() {{ return {ic}(); }}," for a in adlar]
            else:
                ic = "v_" + _kodla(ad)
                varsayilan += [f"  get {js_yazi(a)}() {{ return {ic}; }}, "
                               f"set {js_yazi(a)}(d) {{ {ic} = d; }}," for a in adlar]
            aktar += [f"{ic} as {a}" for a in adlar]
        out.append("export { " + ", ".join(aktar) + " };")
        out.append('export { TydHata } from "./tyd_calisma.js";')
        # Varsayılan nesne: hesaplanan değerler okunuşta hesaplanır, değerler değiştirilebilir
        # (import kitaplık from "..."; kitaplık.büyük_ad; kitaplık.sayaç = 10).
        out += ["", "export default {"] + varsayilan + ["};", "//# sourceMappingURL=index.js.map"]
        self.satirlar = out                        # satir_haritasi için
        return "\n".join(out) + "\n"
