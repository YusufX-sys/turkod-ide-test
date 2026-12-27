"""TYD → Python üretici (satır korumalı).

Her TYD deyimi, kaynaktaki ilk satırıyla aynı numaralı Python satırına yazılır;
yardımcı kod aynı satıra eklenir. Böylece hata ayıklayıcının kesme noktaları ve
hata iletilerindeki satır numaraları kullanıcının .tyd dosyasıyla aynıdır.
Yardımcılar `_tyd_` önekli yerleşik adlardır (bkz. calisma.py).
"""
import keyword
from typing import Dict, List, Optional, Set

from .agac import Dugum
from .denetci import YERLESIKLER, Bilgi

_KARSILASTIRMA = {"=": "==", "<>": "!=", "<": "<", ">": ">", "<=": "<=", ">=": ">="}


def py_ad(ad: str) -> str:
    if keyword.iskeyword(ad) or ad.startswith("_tyd_") or ad.startswith("_h_"):
        return ad + "_"
    return ad


def _sabit_mi(d: Dugum) -> bool:
    """Her hesaplanışta aynı, değiştirilemeyen değer mi (5, -1, "a", doğru)?"""
    if d.tur in ("Paren", "Tekli"):
        return _sabit_mi(d.ic)
    return d.tur in ("Sayi", "Yazi", "Sabit")


def _mantik_mi(d: Dugum) -> bool:
    """Sonucu kesinlikle doğru/yanlış olan ifade (koşul denetimi gerekmez)."""
    if d.tur == "Paren":
        return _mantik_mi(d.ic)
    if d.tur == "Sabit":
        return isinstance(d.deger, bool)
    if d.tur == "Tekli":
        return d.op != "-"
    return d.tur == "Ikili" and (d.op in _KARSILASTIRMA or d.op in ("ve", "veya"))


def _sayi_mi(d: Dugum) -> bool:
    """Sonucu kesinlikle sayı olan ifade (karşılaştırması denetimsiz, hızlı yazılır)."""
    while d.tur == "Paren":
        d = d.ic
    return d.tur == "Sayi" or (d.tur == "Tekli" and d.op == "-") or (
        d.tur == "Ikili" and d.op in ("-", "*", "/", "%"))


def _tam_sabit_mi(d: Dugum) -> bool:
    """5, -3"""
    while d.tur == "Paren" or d.tur == "Tekli" and d.op == "-":
        d = d.ic
    return d.tur == "Sayi" and type(d.deger) is int


class Uretici:
    def __init__(self, agac: Dugum, bilgi: Bilgi):
        self.agac = agac
        self.b = bilgi
        self.satirlar: Dict[int, str] = {}
        self.yereller: Optional[Set[str]] = None     # işlev içindeyken yerel adlar
        self.hata_yigini: List[str] = []             # olmazsa bloklarının yakalanan hata adları
        self.tazeler: List[str] = []                 # gövdenin ilk satırında hesaplanacak girdiler
        self.ekran_adlari: Dict[str, str] = {}       # pencere döngüsünün adı → Python'daki adı

    # ----------------------------------------------------------- ifadeler
    def ad(self, ad: str) -> str:
        if ad == "hata" and self.hata_yigini:
            return f"_tyd_hata_metni({self.hata_yigini[-1]})"
        if self.yereller is not None and ad in self.yereller:
            return self.ekran_adlari.get(ad) or py_ad(ad)
        if ad in self.b.hesaplananlar:
            return f"_h_{ad}()"
        kullanici = ad in self.b.program_degerleri or ad in self.b.islevler or ad in self.b.turler or any(
            m[0] == ad for m in self.b.moduller) or any(a[0] == ad for a in self.b.alanlar)
        if ad in YERLESIKLER and not kullanici:
            return f"_tyd_{ad}"
        return py_ad(ad)

    def ifade(self, d: Dugum) -> str:
        t = d.tur
        if t == "Sayi":
            return repr(d.deger)
        if t == "Yazi":
            return repr(d.deger)
        if t == "Bicimli":
            return "_tyd_bicim(" + ", ".join(
                repr(p) if isinstance(p, str) else self.ifade(p) for p in d.parcalar) + ")"
        if t == "Sozluk":
            return "_tyd_sozluk(" + ", ".join(
                f"{self.ifade(k)}, {self.ifade(v)}" for k, v in d.ciftler) + ")"
        if t == "Sabit":
            return repr(d.deger)
        if t == "Ad":
            return self.ad(d.ad)
        if t == "Paren":
            return f"({self.ifade(d.ic)})"
        if t == "Tekli":
            ic = self.ifade(d.ic)
            if d.op == "-":
                return f"(-{ic})" if _sayi_mi(d.ic) else f"_tyd_eksi({ic})"
            return f"(not {ic})" if _mantik_mi(d.ic) else f"_tyd_degil({ic})"
        if t == "Ikili":
            sol, sag, op = self.ifade(d.sol), self.ifade(d.sag), d.op
            if op == "+":
                return f"_tyd_topla({sol}, {sag})"
            if op == "/":
                return f"_tyd_bol({sol}, {sag})"
            if op == "%":
                return f"_tyd_mod({sol}, {sag})"
            if op in ("ve", "veya"):
                return f"({self.kosul(d.sol)} {'and' if op == 've' else 'or'} {self.kosul(d.sag)})"
            sabit = self.tam_mi(d.sol) and self.tam_mi(d.sag)
            if op in ("=", "<>") and not sabit and not any(x.tur in ("Yazi", "Bicimli") for x in (d.sol, d.sag)):
                # doğru ile 1, yanlış ile 0 Python'da eşittir; 0.1 + 0.2 ile 0.3 değildir. TYD'de tersi
                if d.sol.tur == "Ad" and _tam_sabit_mi(d.sag) and sol.isidentifier():
                    # puan = 5: tam sayı yerinde karşılaştırılır (sık yazılır, hızlı olmalı)
                    esit = f"({sol} == {sag} if {sol}.__class__ is _tyd_int else _tyd_esit({sol}, {sag}))"
                    return esit if op == "=" else f"(not {esit})"
                return f"{'' if op == '=' else '(not '}_tyd_esit({sol}, {sag}){'' if op == '=' else ')'}"
            if op in ("-", "*") and not sabit:
                return f"_tyd_{'cikar' if op == '-' else 'carp'}({sol}, {sag})"
            if op in ("<", ">", "<=", ">=") and not sabit:
                return f"_tyd_kars({op!r}, {sol}, {sag})"
            return f"({sol} {_KARSILASTIRMA.get(op, op)} {sag})"
        if t == "Cagri":
            parcalar = [self.ifade(a) for a in d.argumanlar]
            parcalar += [f"{py_ad(ab.metin)}={self.ifade(a)}" for ab, a in (d.adli or [])]
            return f"{self.ifade(d.hedef)}({', '.join(parcalar)})"
        if t == "Uye":
            return f"_tyd_uye({self.ifade(d.nesne)}, {d.ad!r})"
        raise ValueError(f"Üretilemeyen düğüm: {t}")

    def tam_mi(self, d: Dugum) -> bool:
        """Sonucu kesinlikle Python'un int'i: 5, -3, uzunluk(l). İki yanı da böyleyse işlem doğrudan yazılır."""
        return _tam_sabit_mi(d) or d.tur == "Cagri" and d.hedef.tur == "Ad" and self.ad(d.hedef.ad) == "_tyd_uzunluk"

    def kosul(self, d: Dugum) -> str:
        """eğer / iken / ve / veya koşulu: doğru/yanlış olduğu bilinmiyorsa çalışırken denetlenir."""
        return self.ifade(d) if _mantik_mi(d) else f"_tyd_kosul({self.ifade(d)})"

    # ------------------------------------------------- her çağrıda taze varsayılanlar
    # komut f(l = liste()): Python varsayılanı bir kez hesaplar ve her çağrıda aynı listeyi
    # verir; TYD'de (öteki hedeflerde de) her çağrının kendi listesi olur. Varsayılan
    # _TydTaze(lambda: ...) yazılır; değeri gövdenin ilk deyiminin başında hesaplanır
    # (ayrı satır eklenmez, satır numaraları korunur).
    def girdi_metni(self, gi: Dugum) -> str:
        metin = py_ad(gi.ad)
        if gi.varsayilan is None:
            return metin
        if _sabit_mi(gi.varsayilan):
            return f"{metin}={self.ifade(gi.varsayilan)}"
        self.tazeler.append(metin)
        return f"{metin}=_TydTaze(lambda: {self.ifade(gi.varsayilan)})"

    def tazele(self, satir: int, girinti: int):
        """Basit deyimin önüne: l = _tyd_taze(l); deyim"""
        for ad in self.tazeler:
            self.yaz(satir, girinti, f"{ad} = _tyd_taze({ad})")
        self.tazeler = []

    def tazeyle(self, ifade: str) -> str:
        """Bloklu deyimin (eğer, her, iken ...) başlığındaki ifadenin içine."""
        if not self.tazeler:
            return ifade
        on = ", ".join(f"({ad} := _tyd_taze({ad}))" for ad in self.tazeler)
        self.tazeler = []
        return f"({on}, {ifade})[-1]"

    # ----------------------------------------------------------- deyimler
    def yaz(self, satir: int, girinti: int, metin: str):
        onceki = self.satirlar.get(satir)
        self.satirlar[satir] = (onceki + "; " + metin) if onceki else ("    " * girinti + metin)

    def govde(self, deyimler: List[Dugum], girinti: int):
        for d in deyimler:
            self.deyim(d, girinti)

    def hedef_ad(self, ad: str) -> str:
        """Değer verilen ad: komutun içinde program değeriyse modülün değerine yazılır."""
        if ad == "hata" and self.hata_yigini:
            return self.hata_yigini[-1]          # olmazsa bloğunun hata'sı
        if self.yereller is not None and ad not in self.yereller:
            return f"_tyd_ns(globals()).{py_ad(ad)}"
        return py_ad(ad)

    def deyim(self, d: Dugum, g: int):
        t = d.tur
        satir = d.ilk().satir
        if self.tazeler and t not in ("Eger", "Tekrar", "Her", "Iken", "Dene"):
            self.tazele(satir, g)
        if t == "Atama":
            h = d.hedef
            if h.tur == "Uye" and keyword.iskeyword(h.ad):
                self.yaz(satir, g, f"setattr({self.ifade(h.nesne)}, {h.ad!r}, {self.ifade(d.deger)})")
                return
            hedef = f"{self.ifade(h.nesne)}.{h.ad}" if h.tur == "Uye" else self.hedef_ad(h.ad)
            self.yaz(satir, g, f"{hedef} = {self.ifade(d.deger)}")
        elif t == "Hesapla":
            self.yaz(satir, g, f"def _h_{d.ad}(): return {self.ifade(d.deger)}")
        elif t == "Yazdir":
            self.yaz(satir, g, f"_tyd_yazdir({', '.join(self.ifade(x) for x in d.degerler)})")
        elif t == "Dondur":
            self.yaz(satir, g, "return" + (f" {self.ifade(d.deger)}" if d.deger else ""))
        elif t == "Dur":
            self.yaz(satir, g, "break")
        elif t == "Sonraki":
            self.yaz(satir, g, "continue")
        elif t == "Kullan" and id(d) in self.b.kopru_dugumleri:
            k = self.b.kopruler[self.b.kopru_dugumleri[id(d)]]
            self.yaz(satir, g, f"{py_ad(d.takma or k.ad)} = _tyd_kopru({k.ozet()!r})")
        elif t == "Kullan":
            ad = d.takma or __import__("os").path.splitext(
                __import__("os").path.basename(d.dosya))[0]
            self.yaz(satir, g, f"{py_ad(ad)} = _tyd_kullan({d.dosya!r})")
        elif t == "Tema":
            self.yaz(satir, g, f"_tyd_ekran_tema({d.ad!r}, lambda: {self.ayar_sozlugu(d.ayarlar)})")
        elif t == "Stil":
            self.yaz(satir, g, f"_tyd_ekran_stil({d.ad!r}, lambda: {self.ayar_sozlugu(d.ayarlar)})")
        elif t == "Pencere":
            self.pencere(d, g)
        elif t == "OgeTanim":
            self.oge_tanimi(d, g)
        elif t == "KullanAlan":
            if d.python is not None and id(d) in self.b.kopru_dugumleri:
                k = self.b.kopruler[self.b.kopru_dugumleri[id(d)]]
                ad = d.takma or d.python.split(".")[-1]
                self.yaz(satir, g, f"{py_ad(ad)} = _tyd_kopru({k.ozet()!r})")
            elif d.python is not None:
                ad = d.takma or d.python.split(".")[-1]
                self.yaz(satir, g, f"{py_ad(ad)} = _tyd_python({d.python!r})")
            else:
                self.yaz(satir, g, f"{py_ad(d.takma or d.alan_adi)} = _tyd_alan({d.alan_adi!r})")
        elif t == "IfadeDeyim":
            self.yaz(satir, g, self.ifade(d.ifade))
        elif t == "Eger":
            self.eger(d, g)
        elif t == "Tekrar":
            self.yaz(satir, g, f"for _tyd_s{g} in _tyd_kez({self.tazeyle(self.ifade(d.sayi))}):")
            self.govde(d.govde.deyimler, g + 1)
        elif t == "Her":
            self.yaz(satir, g, f"for {self.hedef_ad(d.degisken)} in "
                               f"_tyd_gez({self.tazeyle(self.ifade(d.liste))}):")
            self.govde(d.govde.deyimler, g + 1)
        elif t == "Iken":
            self.yaz(satir, g, f"while {self.tazeyle(self.kosul(d.kosul))}:")
            self.govde(d.govde.deyimler, g + 1)
        elif t == "Islev":
            self.islev(d, g)
        elif t == "TurTanim":
            self.tur_tanimi(d, g)
        elif t == "Test":
            self.test_blogu(d, g)
        elif t == "Dogrula":
            k = d.kosul
            if k.tur == "Ikili" and k.op == "=" and not k.parenli:
                self.yaz(satir, g, f"_tyd_dogrula_esit({self.ifade(k.sol)}, {self.ifade(k.sag)}, {satir})")
            else:
                self.yaz(satir, g, f"_tyd_dogrula({self.ifade(k)}, {satir})")
        elif t == "Dene":
            self.yaz(satir, g, "try:")
            self.govde(d.govde.deyimler, g + 1)
            olmazsa = next(c for c in d.cocuklar if getattr(c, "tur", None) == "ANAHTAR"
                           and c.deger == "olmazsa")
            ad = f"_tyd_h{olmazsa.satir}"
            self.yaz(olmazsa.satir, g, f"except Exception as {ad}:")
            self.hata_yigini.append(ad)
            if d.hata_govde.deyimler:
                self.govde(d.hata_govde.deyimler, g + 1)
            else:
                self.yaz(olmazsa.satir + 1, g + 1, "pass")
            self.hata_yigini.pop()
        elif t == "Hata":
            raise ValueError("Hatalı kod üretilemez")

    def eger(self, d: Dugum, g: int):
        kol = 0
        bas_satir = d.ilk().satir
        degilse_satir = []
        for c in d.cocuklar:
            if getattr(c, "tur", None) == "ANAHTAR" and c.deger == "değilse":
                degilse_satir.append(c.satir)
        for i, (kosul, govde) in enumerate(d.kollar):
            satir = bas_satir if i == 0 else degilse_satir[i - 1]
            if kosul is None:
                self.yaz(satir, g, "else:")
            else:
                self.yaz(satir, g, f"{'if' if i == 0 else 'elif'} {self.tazeyle(self.kosul(kosul))}:")
            self.govde(govde.deyimler, g + 1)
            kol += 1

    def tur_tanimi(self, d: Dugum, g: int):
        """tür Ad: → class Ad(_TydTur): alanlar _TydAlanTanimi, komutlar bu'lu yöntemler."""
        self.yaz(d.ilk().satir, g, f"class {py_ad(d.ad)}(_TydTur):")
        for a in d.alanlar:
            v = "None" if a.varsayilan is None else f"lambda: {self.ifade(a.varsayilan)}"
            self.yaz(a.ilk().satir, g + 1, f"{py_ad(a.ad)} = _TydAlanTanimi({v}{f', {a.ad!r}' if py_ad(a.ad) != a.ad else ''})")
        for k in d.komutlar:
            self.islev(k, g + 1, bu=True)

    def test_blogu(self, d: Dugum, g: int):
        """test "ad": → def _tyd_test_<satır>(): (yalnızca turkod test ile çalışır)."""
        satir = d.ilk().satir
        globaller = self.b.islev_globalleri.get(id(d), [])
        eski = self.yereller
        self.yereller = _yerel_atamalar(d.govde, set(globaller))
        self.yaz(satir, g, f"def _tyd_test_{satir}():")
        if d.govde.deyimler:
            self.govde(d.govde.deyimler, g + 1)
        else:
            self.yaz(satir + 1, g + 1, "pass")
        self.yereller = eski

    def islev(self, d: Dugum, g: int, bu=False):
        globaller = self.b.islev_globalleri.get(id(d), [])
        girdiler = ["bu"] if bu else []
        yereller = {"bu"} if bu else set()
        for gi in d.girdiler:
            yereller.add(gi.ad)
            girdiler.append(self.girdi_metni(gi))
        yereller |= _yerel_atamalar(d.govde, set(globaller))
        self.yaz(d.ilk().satir, g, f"def {py_ad(d.ad)}({', '.join(girdiler)}):")
        eski = self.yereller
        self.yereller = yereller
        bas = len(self.satirlar)
        self.govde(d.govde.deyimler, g + 1)
        self.tazeler = []
        self.yereller = eski

    # ----------------------------------------------------------- ekran (sunucu kipi)
    # Pencere bir Python işlevine (_tyd_ekran) çevrilir; çalışma katmanı (calisma.py) her
    # çizimde onu çağırıp sanal ağacı kurar ve TYD oynatıcıya gönderir. Öğeler `with`
    # bloklarıdır; olaylar iç işlevlerdir (satır numaraları korunur) ve öğenin bloğu
    # kapanırken adlarıyla alınır.
    _SABIT_SECENEKLER = None

    def ayar_sozlugu(self, ayarlar) -> str:
        from .arayuz_sozluk import DIKEYLER, HIZALAR, RENKLER
        secenekler = set(RENKLER) | set(HIZALAR) | set(DIKEYLER)
        parcalar = []
        for a in ayarlar:
            if a.ad == "stil" and a.sabit:
                parcalar.insert(0, f"**_tyd_stil_al({a.sabit!r})")
        for a in ayarlar:
            if a.ad == "stil":
                continue
            if a.deger is None:
                parcalar.append(f"{a.ad!r}: True")
            elif a.sabit is not None and a.sabit in secenekler and a.sabit not in self.b.program_degerleri \
                    and not (self.yereller and a.sabit in self.yereller):
                parcalar.append(f"{a.ad!r}: {a.sabit!r}")
            else:
                parcalar.append(f"{a.ad!r}: {self.ifade(a.deger)}")
        return "{" + ", ".join(parcalar) + "}"

    def pencere(self, d: Dugum, g: int):
        baslik = self.ifade(d.baslik) if d.baslik is not None else "None"
        eski = self.yereller
        self.yereller = set()
        self.yaz(d.ilk().satir, g,
                 f"def _tyd_ekran(_e, _p=lambda: ({baslik}, {self.ayar_sozlugu(d.ayarlar)})):")
        self._dongu_adlari, self._oge_girdileri = [], []
        self.ekran(d.govde.deyimler, g + 1)
        self.yereller = eski

    def oge_tanimi(self, d: Dugum, g: int):
        """öğe Ad(girdiler): → def _tyd_oge_Ad(_e, girdiler, _icerik=()): ekran bloğu."""
        girdiler = []
        for gi in d.girdiler:
            girdiler.append(self.girdi_metni(gi))
        eski = self.yereller
        self.yereller = {gi.ad for gi in d.girdiler}
        self._dongu_adlari, self._oge_girdileri = [], [gi.ad for gi in d.girdiler]
        self.yaz(d.ilk().satir, g,
                 f"def _tyd_oge_{py_ad(d.ad)}(_e, {''.join(x + ', ' for x in girdiler)}_icerik=()):")
        self.ekran(d.govde.deyimler, g + 1)
        self.tazeler = []
        self.yereller = eski

    def ekran(self, ogeler, g: int):
        for d in ogeler:
            t = d.tur
            satir = d.ilk().satir
            if t == "Oge":
                self.oge(d, g)
            elif t == "OgeCagri":
                if "." in d.ad:                  # kitaplıktaki öğe: kit._tyd_oge_Kart
                    on, ad = d.ad.rsplit(".", 1)
                    islev = f"{py_ad(on)}._tyd_oge_{py_ad(ad)}"
                else:
                    islev = f"_tyd_oge_{py_ad(d.ad)}"
                parcalar = [self.ifade(a) for a in d.cagri.argumanlar]
                parcalar += [f"{py_ad(ab.metin)}={self.ifade(a)}" for ab, a in (d.cagri.adli or [])]
                arg = "".join(", " + p for p in parcalar)
                if d.govde is None:
                    self.tazele(satir, g)
                    self.yaz(satir, g, f"{islev}(_e{arg})")
                else:
                    # Alt öğeler önce toplanır, blok kapanınca öğeye "içerik" olarak verilir.
                    self.yaz(satir, g, f"with {self.tazeyle(f'_e.icerikli({islev}{arg})')}:")
                    self.ekran(d.govde.deyimler, g + 1)
            elif t == "Icerik":
                self.tazele(satir, g)
                self.yaz(satir, g, "_e.icerik_ekle(_icerik)")
            elif t == "EkranEger":
                degilse = [c.satir for c in d.cocuklar
                           if getattr(c, "tur", None) == "ANAHTAR" and c.deger == "değilse"]
                for i, (kosul, govde) in enumerate(d.kollar):
                    s = satir if i == 0 else degilse[i - 1]
                    if kosul is None:
                        self.yaz(s, g, "else:")
                    else:
                        self.yaz(s, g, f"{'if' if i == 0 else 'elif'} "
                                       f"{self.tazeyle(self.kosul(kosul))}:")
                    self.ekran(govde.deyimler, g + 1)
            elif t == "EkranHer":
                # Döngünün adı yalnızca döngüde geçerlidir. Program değeriyle (ya da öğenin girdisiyle)
                # aynıysa Python'da başka adla yazılır; yoksa döngüden sonra (ve önce) o ad bozulurdu.
                eski_ad = self.ekran_adlari.get(d.degisken)
                yeni_mi = d.degisken not in self.yereller
                ad = py_ad(d.degisken)
                b = self.b
                if not yeni_mi or d.degisken in b.program_degerleri or d.degisken in b.islevler \
                        or d.degisken in b.hesaplananlar or d.degisken in b.turler \
                        or any(d.degisken == m[0] for m in b.moduller + b.alanlar):
                    ad = f"_tyd_d{satir}_{d.degisken}"
                self.yaz(satir, g, f"for {ad} in _e.dongu(_tyd_gez({self.tazeyle(self.ifade(d.liste))})):")
                self.yereller.add(d.degisken)
                self.ekran_adlari[d.degisken] = ad
                self._dongu_adlari.append(d.degisken)
                self.ekran(d.govde.deyimler, g + 1)
                self._dongu_adlari.pop()
                if yeni_mi:
                    self.yereller.discard(d.degisken)
                if eski_ad is None:
                    del self.ekran_adlari[d.degisken]
                else:
                    self.ekran_adlari[d.degisken] = eski_ad
            elif t == "EkranTekrar":
                self.yaz(satir, g, f"for _tyd_e{g} in _e.dongu(_tyd_kez({self.tazeyle(self.ifade(d.sayi))})):")
                self.ekran(d.govde.deyimler, g + 1)
            elif t == "Zamanlayici":
                self.zamanlayici(d, g)

    def zamanlayici(self, d: Dugum, g: int):
        """her 1 saniyede: / 3 saniye sonra: → bloğu bir iç işlev; kaydı aynı satırda, işlevin
        varsayılan değerinde yapılır (adı çağrılınca çözülür). Oynatıcı süreyi sayar, olay gönderir."""
        satir = d.ilk().satir
        ad = f"_tyd_olay_{satir}"
        sure = self.ifade(d.sure) if d.sure is not None else "1"
        self.yaz(satir, g, f"def {ad}(_tyd_kayit=_e.zamanlayici({d.tekrar!r}, {sure}, {satir}, "
                           f"lambda: {ad}())):")
        globaller = self.b.islev_globalleri.get(id(d), [])
        eski = self.yereller
        self.yereller = _yerel_atamalar(d.govde, set(globaller))
        self.govde(d.govde.deyimler, g + 1)
        self.yereller = eski

    def oge(self, d: Dugum, g: int):
        satir = d.ilk().satir
        deger = self.ifade(d.deger) if d.deger is not None else "None"
        from .arayuz_sozluk import baglanan
        bagli = baglanan(d)
        bag = py_ad(bagli.ad) if bagli is not None else None
        govde = d.govde.deyimler if d.govde is not None else []
        olaylar = [c for c in govde if c.tur == "Olay"]
        cocuklar = [c for c in govde if c.tur != "Olay"]
        adlar = {o.ad: f"_tyd_olay_{o.ilk().satir}" for o in olaylar}
        cagri = (f"_e.oge({d.ad!r}, {deger}, {self.ayar_sozlugu(d.ayarlar)}, "
                 f"olaylar={adlar!r}, bag={bag!r}, satir={satir})")
        if not govde:
            self.tazele(satir, g)
            self.yaz(satir, g, cagri)
            return
        if d.ad == "ileti":                  # kapalı kutunun içi hesaplanmaz (seçili satır olmayabilir)
            self.yaz(satir, g, f"for _tyd_i{g} in {self.tazeyle(cagri)}.acikken():")
        else:
            self.yaz(satir, g, f"with {self.tazeyle(cagri)}:")
        for o in olaylar:
            self.olay(o, adlar[o.ad], g + 1)
        self.ekran(cocuklar, g + 1)

    def olay(self, d: Dugum, ad: str, g: int):
        # Döngünün adları ve öğenin girdileri: olay çalışınca o anki değerleriyle, yerel olarak.
        dis = list(dict.fromkeys(self._oge_girdileri + self._dongu_adlari))
        globaller = [a for a in self.b.islev_globalleri.get(id(d), []) if a not in dis]
        varsayilanlar = ", ".join(f"{py_ad(a)}={self.ekran_adlari.get(a) or py_ad(a)}" for a in dis)
        self.yaz(d.ilk().satir, g, f"def {ad}({varsayilanlar}):")
        eski, eski_adlar = self.yereller, self.ekran_adlari
        self.yereller = set(dis) | _yerel_atamalar(d.govde, set(globaller))
        self.ekran_adlari = {}
        self.govde(d.govde.deyimler, g + 1)
        self.yereller, self.ekran_adlari = eski, eski_adlar

    def uret(self) -> str:
        self.govde(self.agac.deyimler, 0)
        son = max(self.satirlar) if self.satirlar else 0
        sb = self.agac.cocuklar[-1] if self.agac.cocuklar else None
        toplam = (sb.satir - (1 if sb.sutun == 1 else 0)) if sb is not None else son
        return "\n".join(self.satirlar.get(i, "") for i in range(1, max(son, toplam) + 1)) + "\n"


def dugumler(d):
    """Düğüm ve altındaki bütün düğümler (yazının içindeki {değer}ler de)."""
    yigin = [d]
    while yigin:
        x = yigin.pop()
        if isinstance(x, Dugum):
            yield x
            yigin += [c for c in (x.parcalar if x.tur == "Bicimli" else x.cocuklar) if isinstance(c, Dugum)]


def girdiye_bakar(d: Dugum, varsayilan: Dugum) -> bool:
    """komut alan(en, boy = en): varsayılandaki en programın değeridir, ilk girdi değil. Girdiyle
    aynı adı kullanan varsayılan öteki hedeflerde komutun dışındaki bir işlevde hesaplanır."""
    adlar = {g.ad for g in d.girdiler}
    return any(x.tur == "Ad" and x.ad in adlar for x in dugumler(varsayilan))


def _yerel_atamalar(govde: Dugum, globaller: Set[str]) -> Set[str]:
    sonuc = set()

    def gez(deyimler):
        for d in deyimler:
            if d.tur == "Atama" and d.hedef.tur == "Ad" and d.hedef.ad not in globaller:
                sonuc.add(d.hedef.ad)
            elif d.tur == "Her" and d.degisken not in globaller:
                sonuc.add(d.degisken)
            if d.tur == "Eger":
                for _, g in d.kollar:
                    gez(g.deyimler)
            elif d.tur in ("Tekrar", "Her", "Iken"):
                gez(d.govde.deyimler)
            elif d.tur == "Dene":
                gez(d.govde.deyimler)
                if "hata" not in globaller:
                    sonuc.add("hata")
                gez(d.hata_govde.deyimler)

    gez(govde.deyimler)
    return sonuc


def pythona(agac: Dugum, bilgi: Bilgi) -> str:
    return Uretici(agac, bilgi).uret()
