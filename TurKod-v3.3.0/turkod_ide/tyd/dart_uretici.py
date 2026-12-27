"""TYD → Dart üretici (EXE'ye Dönüştür için).

Denetlenmiş ağaçtan tek bir `main.dart` üretir. Değer anlamı TYD oynatıcının
çalışma kitaplığındaki (tyd_oynatici/lib/yorumlayici.dart) `tyd...` işlevleriyle
sağlanır; pencereli programın ekranı oynatıcının çizicisiyle (cizici.dart) çizilir.
Böylece IDE'de oynatıcıyla çalışan program ile derlenen program aynı davranır.

Adlar: program değerleri ve yerel adlar `v_`, komutlar `k_`, hesaplanan değerler
`h_` (her okunuşta yeniden hesaplanan getter), stiller `s_` önekini alır; Türkçe
harfler `$<onaltılık>$` biçiminde kodlanır (Dart adları ASCII'dir).
"""
from typing import List, Optional, Set

from . import arayuz_sozluk as AS
from .agac import Dugum
from .denetci import YERLESIKLER, Bilgi
from .eszamansiz import coz as eszamansiz_coz
from .satir_yeri import SatirYeri, dosyada
from .uretici import _yerel_atamalar, girdiye_bakar


def _kodla(ad: str) -> str:
    return "".join(c if (c.isascii() and (c.isalnum() or c == "_")) else f"${ord(c):x}$"
                   for c in ad)


def dart_yazi(metin: str) -> str:
    kacis = {"\\": "\\\\", "'": "\\'", "$": "\\$", "\n": "\\n", "\r": "\\r", "\t": "\\t"}
    return "'" + "".join(kacis.get(c, c) for c in metin) + "'"


def _sayi(deger) -> str:
    if isinstance(deger, int) and abs(deger) >= 2 ** 53:
        return f"tydTam('{deger}')"        # BigInt (yorumlayici.dart: sayılar)
    if isinstance(deger, float):
        r = repr(deger)
        return r if ("." in r or "e" in r) else r + ".0"
    return str(deger)


class DartUretici(SatirYeri):
    def __init__(self, agac: Dugum, bilgi: Bilgi):
        super().__init__()
        self.agac = agac
        self.b = bilgi
        self.yereller: List[Set[str]] = []   # iç içe yerel ad kümeleri
        self.sayac = 0
        self.hata_yigini = []             # iç içe olmazsa bloklarının hata değişkenleri
        # dart karşılığı olan köprüler (yalnızca Dart paketi): takma ad → Kopru
        self.kopruler = {}
        # c karşılığı olan köprüler (C kitaplığı, dart:ffi ile): takma ad → Kopru
        self.c_kopruler = {}
        for d in agac.deyimler:
            if d.tur == "Kullan" and id(d) in bilgi.kopru_dugumleri:
                k = bilgi.kopruler[bilgi.kopru_dugumleri[id(d)]]
                if "dart" in k.hedefler:
                    self.kopruler[d.takma or k.ad] = k
                elif "c" in k.hedefler:
                    self.c_kopruler[d.takma or k.ad] = k
        # eşzamansız köprü komutları: bekleyen komutlar async, çağrıları await olur
        self.es = eszamansiz_coz(agac, bilgi)

    _TANIMLAR = ("Islev", "Hesapla", "TurTanim", "Stil", "Tema", "Pencere", "OgeTanim", "Test")

    def ust_bekler(self) -> bool:
        """Programın en üstündeki kod bir sonucu bekliyor mu (_program async olur)?"""
        return any(self.es.icerir(d) for d in self.agac.deyimler if d.tur not in self._TANIMLAR)

    @staticmethod
    def alan_var(d: Dugum) -> bool:
        """Hazır kitaplığın Dart karşılığı var mı (hazir_kitapliklar.dart: dosya, tarih, veritabanı)?"""
        from .birlestir import dartta_alan
        return dartta_alan(d, "exe")

    def alanlar(self) -> List[str]:
        return [a for a, d in self.b.alanlar if self.alan_var(d)]

    def kopru(self, d: Dugum):
        if d.tur == "Uye" and d.nesne.tur == "Ad" and not self.yerel_mi(d.nesne.ad):
            k = self.kopruler.get(d.nesne.ad) or self.c_kopruler.get(d.nesne.ad)
            if k is not None:
                return k, k.uyeler.get(d.ad)
        return None

    # ----------------------------------------------------------- adlar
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
        if ad in self.kopruler or ad in self.c_kopruler:
            return "v_" + _kodla(ad)
        if ad in self.b.hesaplananlar:
            return "h_" + _kodla(ad)
        if ad in self.b.program_degerleri or ad in self.b.baglar:
            return "v_" + _kodla(ad)
        if ad in self.b.islevler:
            return "k_" + _kodla(ad)
        if ad in self.b.turler:
            return "t_" + _kodla(ad)
        if ad in YERLESIKLER:
            return f"tydYerlesikler[{dart_yazi(ad)}]"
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
            return dart_yazi(d.deger)
        if t == "Bicimli":
            return "tydBicim([" + ", ".join(
                dart_yazi(p) if isinstance(p, str) else self.ifade(p) for p in d.parcalar) + "])"
        if t == "Sozluk":
            return "tydSozluk([" + ", ".join(
                f"{self.ifade(k)}, {self.ifade(v)}" for k, v in d.ciftler) + "])"
        if t == "Sabit":
            return {True: "true", False: "false", None: "null"}[d.deger]
        if t == "Ad":
            return self.ad(d.ad)
        if t == "Paren":
            return f"({self.ifade(d.ic)})"
        if t == "Tekli":
            return f"tyd{'Eksi' if d.op == '-' else 'Degil'}({self.ifade(d.ic)})"
        if t == "Ikili":
            if d.op in ("ve", "veya"):
                return (f"(tydKosul({self.ifade(d.sol)}) {'&&' if d.op == 've' else '||'} "
                        f"tydKosul({self.ifade(d.sag)}))")
            return f"tydIslem({dart_yazi(d.op)}, {self.ifade(d.sol)}, {self.ifade(d.sag)})"
        if t == "Cagri":
            h = d.hedef
            komut = (h.tur == "Ad" and not self.yerel_mi(h.ad) and h.ad in self.b.islevler
                     and h.ad not in self.b.program_degerleri)
            ku = self.kopru(h)
            if h.tur == "Ad" and not self.yerel_mi(h.ad) and h.ad in self.b.turler \
                    and h.ad not in self.b.program_degerleri:
                # Tür kurucusu: alanlar sırayla ya da adıyla
                arg = ", ".join(self.ifade(a) for a in d.argumanlar)
                adli = ", ".join(f"{dart_yazi(ab.metin)}: {self.ifade(a)}" for ab, a in (d.adli or []))
                return f"tydCagirAdli(t_{_kodla(h.ad)}, [{arg}], <String, Object?>{{{adli}}})"
            if d.adli and ku is not None and ku[1] is not None:
                # Paket komutlarına girdiler sırayla verilir: adlı girdiler köprüdeki sıraya dizilir.
                adli = {ab.metin: a for ab, a in d.adli}
                parcalar = [self.ifade(a) for a in d.argumanlar]
                for g in [g for g in ku[1].girdiler if not g.yalniz_adli][len(parcalar):]:
                    if g.ad not in adli:
                        break
                    parcalar.append(self.ifade(adli.pop(g.ad)))
                if adli:
                    raise ValueError(f"{self.satirda(d.ilk().satir)}: Dart'ta \"{h.ad}\" komutuna "
                                     f"\"{next(iter(adli))}\" girdisi adıyla verilemiyor; "
                                     f"girdileri sırayla yazın.")
                return f"tydCagir({self.ifade(h)}, [{', '.join(parcalar)}])"
            if d.adli and not komut:
                # Hazır kitaplık komutları (tarih.oluştur(..., saat: 14)): çalışırken adlar sıraya dizilir.
                arg = ", ".join(self.ifade(a) for a in d.argumanlar)
                adli = ", ".join(f"{dart_yazi(ab.metin)}: {self.ifade(a)}" for ab, a in d.adli)
                return f"tydCagirAdli({self.ifade(h)}, [{arg}], {{{adli}}})"
            if komut:
                f = self.b.islevler[h.ad]
                parcalar = [self.ifade(a) for a in d.argumanlar]
                adli = {ab.metin: a for ab, a in (d.adli or [])}
                if adli:
                    for g in f.girdiler[len(parcalar):]:
                        parcalar.append(self.ifade(adli[g.ad]) if g.ad in adli else "tydYok")
                    while parcalar and parcalar[-1] == "tydYok":
                        parcalar.pop()
                return f"k_{_kodla(h.ad)}({', '.join(parcalar)})"
            arg = ", ".join(self.ifade(a) for a in d.argumanlar)
            return f"tydCagir({self.ifade(h)}, [{arg}])"
        if t == "Uye":
            return f"tydUye({self.ifade(d.nesne)}, {dart_yazi(d.ad)})"
        raise ValueError(f"Çevrilemeyen düğüm: {t}")

    def kosul(self, d: Dugum) -> str:
        return f"tydKosul({self.ifade(d)})"

    # ----------------------------------------------------------- deyimler
    def govde(self, deyimler, g: int, olayda=False) -> List[str]:
        satirlar = []
        for d in deyimler:
            satirlar += self.deyim(d, g, olayda)
        return satirlar

    @dosyada
    def deyim(self, d: Dugum, g: int, olayda=False) -> List[str]:
        t = d.tur
        i = "  " * g
        satir = self.sat(d.ilk().satir) if d.ilk() else 0
        on = f"{i}tydSatir = {satir};"
        if t in ("Test", "Dogrula"):
            return []                    # test blokları yalnızca turkod test ile (Python) çalışır
        if t == "Atama":
            h = d.hedef
            if h.tur == "Uye" and (self.kopruler or self.c_kopruler or self.alanlar() or self.b.turler):
                return [on, f"{i}tydKopruAta({self.ifade(h.nesne)}, {dart_yazi(h.ad)}, "
                            f"{self.ifade(d.deger)});"]
            if h.tur != "Ad":
                return [on, f"{i}throw TydHata('Bu değer değiştirilemiyor.');"]
            return [on, f"{i}{self.ad(h.ad)} = {self.ifade(d.deger)};"]
        if t in ("Hesapla", "Islev", "Tema", "Stil", "Pencere", "OgeTanim", "TurTanim"):
            return []                                # üst düzeyde tanımlanır
        if t == "Yazdir":
            return [on, f"{i}tydYazdir([{', '.join(self.ifade(x) for x in d.degerler)}]);"]
        if t == "Dondur":
            if olayda:
                ek = [f"{i}{self.ifade(d.deger)};"] if d.deger is not None else []
                return [on] + ek + [f"{i}return;"]
            return [on, f"{i}return tydDon(_satir, {self.ifade(d.deger) if d.deger is not None else 'null'});"]
        if t == "Dur":
            return [f"{i}break;"]
        if t == "Sonraki":
            return [f"{i}continue;"]
        if t == "IfadeDeyim":
            return [on, f"{i}{self.ifade(d.ifade)};"]
        if t == "Eger":
            sonuc = [on]
            for n, (kosul, govde) in enumerate(d.kollar):
                if kosul is None:
                    sonuc.append(f"{i}}} else {{")
                else:
                    bas = "if" if n == 0 else "} else if"
                    sonuc.append(f"{i}{bas} ({self.kosul(kosul)}) {{")
                sonuc += self.govde(govde.deyimler, g + 1, olayda)
            sonuc.append(f"{i}}}")
            return sonuc
        if t == "Tekrar":
            s = self._yeni("_i")
            return ([on, f"{i}for (var {s} = 0, {s}n = tydKez({self.ifade(d.sayi)}); "
                     f"{s} < {s}n; {s}++) {{", f"{i}  tydAdimSay();"]
                    + self.govde(d.govde.deyimler, g + 1, olayda) + [f"{i}}}"])
        if t == "Her":
            e = self._yeni("_e")
            return ([on, f"{i}for (final {e} in tydGez({self.ifade(d.liste)})) {{",
                     f"{i}  tydAdimSay();", f"{i}  {self.ad(d.degisken)} = {e};"]
                    + self.govde(d.govde.deyimler, g + 1, olayda) + [f"{i}}}"])
        if t == "Iken":
            return ([on, f"{i}while ({self.kosul(d.kosul)}) {{", f"{i}  tydAdimSay();"]
                    + self.govde(d.govde.deyimler, g + 1, olayda) + [f"{i}}}"])
        if t == "Dene":
            h, m = self._yeni("_h"), self._yeni("_hata")
            sonuc = ([on, f"{i}Object? {h};", f"{i}try {{"]
                     + self.govde(d.govde.deyimler, g + 1, olayda)
                     + [f"{i}}} catch (e) {{", f"{i}  if (e is TydDurduruldu) rethrow;", f"{i}  {h} = e;", f"{i}}}",
                        f"{i}if ({h} != null) {{", f"{i}  Object? {m} = tydHataMetni({h});"])
            self.hata_yigini.append(m)            # hata yalnızca bu bloğun içinde geçerlidir
            sonuc += self.govde(d.hata_govde.deyimler, g + 1, olayda) + [f"{i}}}"]
            self.hata_yigini.pop()
            return sonuc
        if t == "Kullan" and id(d) in self.b.kopru_dugumleri:
            k = self.b.kopruler[self.b.kopru_dugumleri[id(d)]]
            if (d.takma or k.ad) in self.kopruler or (d.takma or k.ad) in self.c_kopruler:
                return []                          # dosyanın başında tanımlandı
        if t == "Kullan":
            raise ValueError(f"{self.satirda(d.ilk().satir)}: Bu köprü EXE'de çalışmıyor; köprüye TYD "
                             "ile yazılmış bir yedek ekleyin: tyd \"yedek.tyd\"")
        if t == "KullanAlan" and self.alan_var(d):
            return [f"{i}v_{_kodla(d.takma or d.alan_adi)} = tydAlanAc({dart_yazi(d.alan_adi)});"]
        if t == "KullanAlan":
            raise ValueError(f"{self.satirda(d.ilk().satir)}: Yapay zekâ, hazır kitaplık ve Python "
                             "kapısı kullanan kod Dart'a henüz çevrilemiyor; bunlar yalnızca "
                             "Python'la çalışır.")
        raise ValueError(f"Çevrilemeyen deyim: {t}")

    # ----------------------------------------------------------- tanımlar
    @dosyada
    def tur_tanimi(self, d: Dugum) -> List[str]:
        """tür Ad: → komutları üst düzey işlev (ilk girdi bu), tür bir TydTur nesnesi."""
        out = []
        komutlar = []
        for k in d.komutlar:
            islev = f"m_{_kodla(d.ad)}_{_kodla(k.ad)}"
            out += self.komut(k, islev)
            enaz = sum(1 for g in k.girdiler if g.varsayilan is None)
            adlar = ", ".join(dart_yazi(g.ad) for g in k.girdiler)
            komutlar.append(f"  {dart_yazi(k.ad)}: TydTurKomutu({enaz}, {len(k.girdiler)}, [{adlar}], "
                            f"(bu, a) => Function.apply({islev}, [bu, ...a])),")
        alanlar = ", ".join(dart_yazi(a.ad) for a in d.alanlar)
        varsayilan = ", ".join(f"{dart_yazi(a.ad)}: () => {self.ifade(a.varsayilan)}"
                               for a in d.alanlar if a.varsayilan is not None)
        out += [f"final t_{_kodla(d.ad)} = TydTur({dart_yazi(d.ad.rsplit('.', 1)[-1])}, [{alanlar}], "
                f"<String, Object? Function()>{{{varsayilan}}}, <String, TydTurKomutu>{{"]
        out += komutlar + ["});", ""]
        return out

    def varsayilan(self, d: Dugum, g: Dugum, ad: str, satirlar: List[str]) -> str:
        """Girdinin varsayılanı; girdilerden biriyle aynı adı kullanıyorsa dışarıda hesaplanır."""
        deger = self.ifade(g.varsayilan)
        if not girdiye_bakar(d, g.varsayilan) or self.es.icerir(g.varsayilan):
            return deger
        islev = f"d_{ad}_{_kodla(g.ad)}"
        satirlar.insert(0, f"Object? {islev}() => {deger};")
        return f"{islev}()"

    @dosyada
    def komut(self, d: Dugum, ad: Optional[str] = None) -> List[str]:
        globaller = set(self.b.islev_globalleri.get(id(d), []))
        zorunlu = [g for g in d.girdiler if g.varsayilan is None]
        secimli = [g for g in d.girdiler if g.varsayilan is not None]
        parametreler = ", ".join(["Object? v_bu"] * (ad is not None)
                                 + [f"Object? v_{_kodla(g.ad)}" for g in zorunlu])
        if secimli:
            ek = ", ".join(f"Object? v_{_kodla(g.ad)} = tydYok" for g in secimli)
            parametreler = f"{parametreler}, [{ek}]" if parametreler else f"[{ek}]"
        girdi_adlari = {g.ad for g in d.girdiler} | ({"bu"} if ad is not None else set())
        yereller = (_yerel_atamalar(d.govde, globaller) - girdi_adlari)
        if ad is None and d.ad in self.es.komutlar:    # bekleyen komut: Future döndürür
            satirlar = [f"Future<Object?> k_{_kodla(d.ad)}({parametreler}) async {{"]
        else:
            satirlar = [f"Object? {ad or 'k_' + _kodla(d.ad)}({parametreler}) {{"]
        for g in secimli:
            satirlar.append(f"  if (identical(v_{_kodla(g.ad)}, tydYok)) "
                            f"v_{_kodla(g.ad)} = {self.varsayilan(d, g, ad or 'k_' + _kodla(d.ad), satirlar)};")
        for y in sorted(yereller):
            satirlar.append(f"  Object? v_{_kodla(y)};")
        self.yereller.append(girdi_adlari | yereller)
        satirlar += ["  final _satir = tydSatir;", "  tydAdimSay();"]
        satirlar += self.govde(d.govde.deyimler, 1)
        self.yereller.pop()
        satirlar += ["  return tydDon(_satir, null);", "}", ""]
        return satirlar

    def ayar_haritasi(self, ayarlar, tablo=None) -> str:
        parcalar = []
        for a in ayarlar:
            if a.ad == "stil" and a.sabit:
                parcalar.insert(0, f"...s_{_kodla(a.sabit)}()")
        for a in ayarlar:
            if a.ad == "stil":
                continue
            anahtar = dart_yazi(a.ad)
            if a.deger is None:
                parcalar.append(f"{anahtar}: true")
                continue
            secenekler = AS.RENKLER.keys() | set(AS.HIZALAR) | set(AS.DIKEYLER)
            if a.sabit is not None and a.sabit in secenekler and not self.yerel_mi(a.sabit) \
                    and a.sabit not in self.b.program_degerleri:
                parcalar.append(f"{anahtar}: {dart_yazi(a.sabit)}")
            else:
                parcalar.append(f"{anahtar}: {self.ifade(a.deger)}")
        return "<String, Object?>{" + ", ".join(parcalar) + "}"

    # ----------------------------------------------------------- ekran
    def ekran(self, ogeler, liste: str, g: int) -> List[str]:
        i = "  " * g
        sonuc = []
        for d in ogeler:
            t = d.tur
            satir = self.sat(d.ilk().satir) if d.ilk() else 0
            sonuc.append(f"{i}tydSatir = {satir};")
            if t == "Oge":
                sonuc += self.oge(d, liste, g)
            elif t == "OgeCagri":
                tanim = self.b.ogeler[d.ad]
                icerik = "const <SanalOge>[]"
                if d.govde is not None:
                    icerik = self._yeni("_c")
                    sonuc.append(f"{i}final {icerik} = <SanalOge>[];")
                    sonuc += self.ekran(d.govde.deyimler, icerik, g)
                parcalar = [icerik] + [self.ifade(a) for a in d.cagri.argumanlar]
                adli = {ab.metin: a for ab, a in (d.cagri.adli or [])}
                for gi in tanim.girdiler[len(d.cagri.argumanlar):]:
                    parcalar.append(self.ifade(adli[gi.ad]) if gi.ad in adli else "tydYok")
                while parcalar[-1] == "tydYok":
                    parcalar.pop()
                sonuc += [f"{i}ekranIzi.add({satir});",
                          f"{i}{liste}.addAll(o_{_kodla(d.ad)}({', '.join(parcalar)}));",
                          f"{i}ekranIzi.removeLast();"]
            elif t == "Icerik":
                sonuc.append(f"{i}{liste}.addAll(icerik);")
            elif t == "EkranEger":
                for n, (kosul, govde) in enumerate(d.kollar):
                    if kosul is None:
                        sonuc.append(f"{i}}} else {{")
                    else:
                        bas = "if" if n == 0 else "} else if"
                        sonuc.append(f"{i}{bas} ({self.kosul(kosul)}) {{")
                    sonuc += self.ekran(govde.deyimler, liste, g + 1)
                sonuc.append(f"{i}}}")
            elif t == "EkranHer":
                self.yereller.append({d.degisken})
                sonuc.append(f"{i}for (var v_{_kodla(d.degisken)} in "
                             f"ekranDongusu(tydGez({self.ifade(d.liste)}))) {{")
                sonuc += self.ekran(d.govde.deyimler, liste, g + 1)
                sonuc.append(f"{i}}}")
                self.yereller.pop()
            elif t == "EkranTekrar":
                s = self._yeni("_i")
                sonuc.append(f"{i}for (final {s} in "
                             f"ekranDongusu(Iterable.generate(tydKez({self.ifade(d.sayi)})))) {{")
                sonuc += self.ekran(d.govde.deyimler, liste, g + 1)
                sonuc.append(f"{i}}}")
            elif t == "Zamanlayici":
                sonuc += self.zamanlayici(d, liste, g)
        return sonuc

    def zamanlayici(self, d: Dugum, liste: str, g: int) -> List[str]:
        """her 1 saniyede: / 3 saniye sonra: → görünmez SanalOge (cizici.dart kurar ve çalıştırır)."""
        i = "  " * g
        satir = self.sat(d.ilk().satir)
        globaller = set(self.b.islev_globalleri.get(id(d), []))
        yereller = _yerel_atamalar(d.govde, globaller) - {a for k in self.yereller for a in k}
        govde = [f"{i}    Object? v_{_kodla(y)};" for y in sorted(yereller)]
        self.yereller.append(yereller)
        govde += self.govde(d.govde.deyimler, g + 2, olayda=True)
        self.yereller.pop()
        bas = "() async {" if self.es.icerir(d.govde) else "() {"
        sure = self.ifade(d.sure) if d.sure is not None else "1"
        ayar = f"<String, Object?>{{'her': {'true' if d.tekrar else 'false'}, 'süre': {sure}}}"
        olay = f"{dart_yazi('çalışınca')}: {bas}\n" + "\n".join(govde) + f"\n{i}  }}"
        return [f"{i}{liste}.add(SanalOge({dart_yazi('zamanlayıcı')}, null, {ayar}, "
                f"olaylar: {{\n{i}  {olay}\n{i}}}, satir: {satir}, sira: {liste}.length));"]

    def oge(self, d: Dugum, liste: str, g: int) -> List[str]:
        i = "  " * g
        satir = self.sat(d.ilk().satir)
        cocuklar = [c for c in (d.govde.deyimler if d.govde else []) if c.tur != "Olay"]
        olaylar = [c for c in (d.govde.deyimler if d.govde else []) if c.tur == "Olay"]
        sonuc = []
        c_ad = None
        if cocuklar:
            c_ad = self._yeni("_c")
            sonuc.append(f"{i}final {c_ad} = <SanalOge>[];")
            if d.ad == "ileti" and d.deger is not None:       # kapalı kutunun içi hesaplanmaz
                sonuc += [f"{i}if ({self.ifade(d.deger)} == true) {{", *self.ekran(cocuklar, c_ad, g + 1), f"{i}}}"]
            else:
                sonuc += self.ekran(cocuklar, c_ad, g)
            sonuc.append(f"{i}tydSatir = {satir};")
        deger = self.ifade(d.deger) if d.deger is not None else "null"
        argumanlar = [dart_yazi(d.ad), deger, self.ayar_haritasi(d.ayarlar)]
        if c_ad:
            argumanlar.append(f"cocuklar: {c_ad}")
        if olaylar:
            parcalar = []
            for o in olaylar:
                globaller = set(self.b.islev_globalleri.get(id(o), []))
                yereller = _yerel_atamalar(o.govde, globaller) - {
                    a for k in self.yereller for a in k}
                govde = [f"{i}    Object? v_{_kodla(y)};" for y in sorted(yereller)]
                self.yereller.append(yereller)
                govde += self.govde(o.govde.deyimler, g + 2, olayda=True)
                self.yereller.pop()
                bas = "() async {" if self.es.icerir(o.govde) else "() {"
                parcalar.append(f"{dart_yazi(o.ad)}: {bas}\n" + "\n".join(govde) + f"\n{i}  }}")
            argumanlar.append("olaylar: {\n" + f"{i}  " + f",\n{i}  ".join(parcalar) + "\n" + i + "}")
        bagli = AS.baglanan(d)
        if bagli is not None:
            v = self.ad(bagli.ad)
            yeni = f"tydBag({v}, v)" if d.ad == "giriş" else "v"
            argumanlar += [f"bag: (v) {{ {v} = {yeni}; }}", f"bagAdi: {dart_yazi(bagli.ad)}"]
        argumanlar += [f"satir: {satir}", f"sira: {liste}.length"]
        sonuc.append(f"{i}{liste}.add(SanalOge({', '.join(argumanlar)}));")
        return sonuc

    @dosyada
    def oge_tanimi(self, d: Dugum) -> List[str]:
        """öğe Ad(girdiler): → List<SanalOge> o_Ad(icerik, girdiler...) (çağıranın alt öğeleri
        "icerik" olarak gelir; varsayılan değerli girdiler isteğe bağlıdır)."""
        zorunlu = [g for g in d.girdiler if g.varsayilan is None]
        secimli = [g for g in d.girdiler if g.varsayilan is not None]
        params = ["List<SanalOge> icerik"] + [f"Object? v_{_kodla(g.ad)}" for g in zorunlu]
        if secimli:
            params.append("[" + ", ".join(f"Object? v_{_kodla(g.ad)} = tydYok" for g in secimli) + "]")
        out = [f"List<SanalOge> o_{_kodla(d.ad)}({', '.join(params)}) {{"]
        for g in secimli:
            out.append(f"  if (identical(v_{_kodla(g.ad)}, tydYok)) "
                       f"v_{_kodla(g.ad)} = {self.varsayilan(d, g, 'o_' + _kodla(d.ad), out)};")
        out.append("  final _c0 = <SanalOge>[];")
        self.yereller.append({g.ad for g in d.girdiler})
        out += self.ekran(d.govde.deyimler, "_c0", 1)
        self.yereller.pop()
        out += ["  return _c0;", "}", ""]
        return out

    # ----------------------------------------------------------- dosya
    def uret(self, pencereli: bool, sonda_bekle: bool = False) -> str:
        deyimler = self.agac.deyimler
        self.es.hata_ver()
        # Pencereli program pencereden ayrı bir isolate'te çalışır (ayri_program.dart). Köprülü olan
        # pencereyle aynı yerde kalır: C ve Dart paketleri hep aynı iş parçacığını bekleyebilir.
        ayri = pencereli and not self.kopruler and not self.c_kopruler
        out = ["// TürKod tarafından TYD programından üretildi; elle değiştirmeyin.",
               "// ignore_for_file: non_constant_identifier_names, unused_local_variable, "
               "dead_code, unnecessary_this, unused_element, prefer_final_locals",
               *(["import 'dart:async';"] if ayri else []),
               "import 'dart:convert';",
               "import 'dart:io';",
               ""]
        if pencereli:
            out += ["import 'package:flutter/material.dart';", "",
                    "import 'cizici.dart';"]
            if ayri:
                out.insert(-1, "import 'ayri_program.dart';")
        if not pencereli or self.c_kopruler:
            out.append("import 'dart:ffi';")
        out += ["import 'yorumlayici.dart';"]
        if self.alanlar():
            out.append("import 'hazir_kitapliklar.dart';")
        if self.c_kopruler:
            out.append("import 'c_kopru.dart';")
        for n, k in enumerate(self.kopruler.values()):
            out.append(f"import {dart_yazi(k.hedefler['dart'])} as _paket{n};")
        out.append("")
        for n, (ad, k) in enumerate(self.kopruler.items()):
            out += self._kopru_tanimi(n, ad, k)
        for n, (ad, k) in enumerate(self.c_kopruler.items()):
            out += self._c_kopru_tanimi(n, ad, k)
        for ad in sorted(self.b.program_degerleri | self.b.baglar | set(self.alanlar())):
            out.append(f"Object? v_{_kodla(ad)};")
        out.append("")
        for d in deyimler:
            if d.tur == "Hesapla":
                out.append(f"Object? get h_{_kodla(d.ad)} => {self.ifade(d.deger)};")
            elif d.tur == "Islev":
                out += self.komut(d)
            elif d.tur == "TurTanim":
                out += self.tur_tanimi(d)
            elif d.tur == "Stil":
                out.append(f"Map<String, Object?> s_{_kodla(d.ad)}() => "
                           f"{self.ayar_haritasi(d.ayarlar)};")
            elif d.tur == "OgeTanim":
                out += self.oge_tanimi(d)
        kur = ["  tydHazirKitapliklariKur();"] if self.alanlar() else []
        bekler = self.ust_bekler()
        govde = self.govde(deyimler, 1)
        if self.dosyalar:                         # kitaplıktan gelen satırların dosyaları
            kur.insert(0, f"  tydDosyalar = const [{', '.join(map(dart_yazi, self.dosyalar))}];")
        out += ["", "Future<void> _program() async {" if bekler else "void _program() {"] + kur + govde + ["}", ""]
        ana = (_AYRI_MAIN if ayri else _PENCERELI_MAIN) if pencereli else _KONSOL_MAIN.replace(
            "SONDA_BEKLE", "true" if sonda_bekle else "false")
        if bekler and ayri:
            ana = ana.replace("  _program();\n  return _Ekran();", "  return _program().then((_) => _Ekran());")
        elif bekler:                              # en üstteki kod bir sonucu bekliyor
            ana = ana.replace("void main() {", "Future<void> main() async {").replace(
                "    _program();", "    await _program();")
        if pencereli:
            out += self._ekran_sinifi() + ana.splitlines()
        else:
            out += ana.splitlines()
        return "\n".join(out) + "\n"

    def kitaplik_uret(self) -> str:
        """Kitaplık kipi (turkod dışa_aktar --dil dart): main yok; en üstteki değer atamaları
        hazirla() içinde, kitaplığın genel yüzü (lib/<ad>.dart) ilk kullanımda bunu çağırır."""
        deyimler = self.agac.deyimler
        self.es.hata_ver()
        if self.ust_bekler():
            ilk = next(d for d in deyimler if d.tur not in self._TANIMLAR and self.es.icerir(d))
            raise ValueError(f"{ilk.ilk().satir}. satırda: Kitaplığın en üstünde sonucu beklenen "
                             "bir köprü komutu çağrılamaz; onu bir komutun içine al.")
        out = ["// TürKod tarafından TYD kitaplığından üretildi; elle değiştirmeyin.",
               "// ignore_for_file: non_constant_identifier_names, unused_local_variable, "
               "dead_code, unused_element, prefer_final_locals, unused_import",
               "import 'tyd_calisma.dart';"]
        for n, k in enumerate(self.kopruler.values()):
            out.append(f"import {dart_yazi(k.hedefler['dart'])} as _paket{n};")
        out.append("")
        for n, (ad, k) in enumerate(self.kopruler.items()):
            out += self._kopru_tanimi(n, ad, k)
        for ad in sorted(self.b.program_degerleri | set(self.alanlar())):   # kullan matematik
            out.append(f"Object? v_{_kodla(ad)};")
        out.append("")
        for d in deyimler:
            if d.tur == "Hesapla":
                out.append(f"Object? get h_{_kodla(d.ad)} => {self.ifade(d.deger)};")
            elif d.tur == "Islev":
                out += self.komut(d)
            elif d.tur == "TurTanim":
                out += self.tur_tanimi(d)
        govde = self.govde(deyimler, 1)
        if self.dosyalar:
            govde.insert(0, f"  tydDosyalar = const [{', '.join(map(dart_yazi, self.dosyalar))}];")
        out += ["", "void hazirla() {"] + govde + ["}"]
        return "\n".join(out) + "\n"

    def _kopru_tanimi(self, n: int, ad: str, k) -> List[str]:
        """Dart paketine bağlanan köprü: Türkçe adlar Dart adlarına dinamik çağrıyla bağlanır
        (Dart'ta adla üye aranamaz; her üye için küçük bir işlev üretilir)."""
        def donus(tur, ifade):
            if tur in k.turler:
                return f"_kopru{n}Tur{_kodla(tur)}({ifade})"
            if tur == "liste":
                return f"tydKopruListe({ifade})"
            return ifade

        def uyeler(uyeler, nesne):
            al, ata = [], []
            for u in uyeler.values():
                yol = ".".join(u.yabanci.split("."))
                if u.cesit == "komut":
                    enaz = sum(1 for g in u.girdiler if not g.secimli and not g.coklu and not g.yalniz_adli)
                    encok = "null" if any(g.coklu for g in u.girdiler) else str(
                        sum(1 for g in u.girdiler if not g.yalniz_adli))
                    cagri = f'Function.apply({nesne}{yol}, tydKopruCoz(a))'
                    if u.eszamansiz:                 # Future: sonuç gelince çevrilir
                        cagri = f"(a) async => {donus(u.tur, f'await {cagri}')}"
                    else:
                        cagri = f"(a) => {donus(u.tur, cagri)}"
                    al.append(f"    {dart_yazi(u.ad)}: (dynamic n) => TydYerlesik({dart_yazi(u.ad)}, "
                              f"{enaz}, {encok}, {cagri}),")
                else:
                    al.append(f"    {dart_yazi(u.ad)}: (dynamic n) => {donus(u.tur, nesne + yol)},")
                    if u.cesit == "özellik":
                        ata.append(f"    {dart_yazi(u.ad)}: (dynamic n, Object? v) => {nesne}{yol} = v,")
            return al, ata

        out = []
        for t in k.turler.values():
            al, ata = uyeler(t.uyeler, "n.")
            out += [f"TydKopruNesne? _kopru{n}Tur{_kodla(t.ad)}(Object? n) => n == null ? null : "
                    f"TydKopruNesne(n, {{", *al, "  }, {", *ata, "  });", ""]
        al, ata = uyeler(k.uyeler, f"_paket{n}.")
        out += [f"final v_{_kodla(ad)} = TydKopruNesne({dart_yazi(k.hedefler['dart'])}, {{",
                *al, "  }, {", *ata, "  });", ""]
        return out

    def _c_kopru_tanimi(self, n: int, ad: str, k) -> List[str]:
        """C kitaplığına bağlanan köprü (dart:ffi): her işlev türü belli bir bağlamayla bulunur
        (kitaplık ve işlevler ilk kullanımda açılır: Dart'ta en üstteki final'lar tembeldir).
        Yapılar Struct sınıfı olur (bellek C tarafında, TydCYapi onu sarar); dizi girdileri
        çağrıdan önce C belleğine kopyalanıp sonra listeye geri yazılır; geri çağrılar
        NativeCallable ile TYD komutunu çağırır."""
        import os
        dizin = os.path.dirname(os.path.abspath(k.dosya)) if k.dosya else ""
        kit = f"_c{n}kit"
        kitaplik = k.hedefler["c"]
        out = [f"final {kit} = tydCKitaplikAc({dart_yazi(kitaplik)}, {dart_yazi(dizin)});"]

        def yapi_sinifi(y):
            return f"_c{n}y_{_kodla(y)}"

        def geri_turu(g):
            return f"_c{n}g_{_kodla(g)}"

        def yerel(c_tur):
            """(dart:ffi yerel türü, Dart türü)"""
            if c_tur.startswith("struct:"):
                return yapi_sinifi(c_tur[7:]), yapi_sinifi(c_tur[7:])
            if c_tur.startswith("struct*:"):
                t = f"Pointer<{yapi_sinifi(c_tur[8:])}>"
                return t, t
            if c_tur.startswith("cb:"):
                t = f"Pointer<NativeFunction<{geri_turu(c_tur[3:])}>>"
                return t, t
            if c_tur.endswith("[]"):
                t = f"Pointer<{_C_DIZI[c_tur][0]}>"
                return t, t
            return _C_YEREL[c_tur]

        def tyd_e(c_tur, ifade):
            """C değeri → TYD değeri"""
            if c_tur.startswith("struct*:"):
                y = c_tur[8:]
                return f"(({ifade}).address == 0 ? null : {yapi_sinifi(y)}_sar(({ifade}).cast<Void>(), false))"
            if c_tur.startswith("struct:"):
                return f"{yapi_sinifi(c_tur[7:])}_kopya({ifade})"
            return _c_donus(c_tur, ifade)

        def c_ye(c_tur, ifade, komut, gad, dizi_no=None):
            """TYD değeri → C girdisi"""
            if c_tur.startswith("struct:"):
                return f"tydCYapiAl({ifade}, {dart_yazi(c_tur[7:])}, {komut}, {gad}).cast<{yapi_sinifi(c_tur[7:])}>().ref"
            if c_tur.startswith("struct*:"):
                return f"tydCYapiAl({ifade}, {dart_yazi(c_tur[8:])}, {komut}, {gad}, bos: true).cast<{yapi_sinifi(c_tur[8:])}>()"
            if c_tur.startswith("cb:"):
                return f"{geri_turu(c_tur[3:])}_yap({ifade}, {komut}, {gad})"
            if c_tur.endswith("[]"):
                return f"_d{dizi_no}"
            return {"int32": "tydCTam", "int64": "tydCTam", "uint32": "tydCTam", "uint64": "tydCTam",
                    "long": "tydCTam", "ulong": "tydCTam", "double": "tydCOndalik", "float": "tydCOndalik",
                    "bool": "tydCMantik", "pointer": "tydCAdres"}.get(c_tur, "") + f"({ifade}, {komut}, {gad})" \
                if c_tur != "char*" else f"tydCYazi({ifade}, _s, {komut}, {gad})"

        # ---- yapılar
        for t in k.turler.values():
            sinif = yapi_sinifi(t.ad)
            alanlar = list(t.uyeler.values())
            out.append(f"final class {sinif} extends Struct {{")
            for i, u in enumerate(alanlar):
                yt, dt = yerel(u.c_tur)
                notu = "" if yt.startswith("Pointer") else f"@{yt}() "
                out.append(f"  {notu}external {dt} f{i};")
            out.append("}")
            al = ", ".join(f"{dart_yazi(u.ad)}: (dynamic n) => {tyd_e(u.c_tur, f'p.cast<{sinif}>().ref.f{i}')}"
                           for i, u in enumerate(alanlar))
            ata = []
            for i, u in enumerate(alanlar):
                deger = c_ye(u.c_tur, "v", dart_yazi(t.ad), dart_yazi(u.ad)).replace("_s, ", "tydCKalici, ")
                ata.append(f"{dart_yazi(u.ad)}: (dynamic n, Object? v) {{ p.cast<{sinif}>().ref.f{i} = {deger}; }}")
            adlar = ", ".join(dart_yazi(u.ad) for u in alanlar)
            out += [f"TydCYapi {sinif}_sar(Pointer<Void> p, bool sahip) => TydCYapi({dart_yazi(t.ad)}, [{adlar}], p, sahip,",
                    f"    {{{al}}},",
                    f"    {{{', '.join(ata)}}});",
                    f"TydCYapi {sinif}_yeni() => {sinif}_sar(tydCYapiAyir(sizeOf<{sinif}>()), true);",
                    f"TydCYapi {sinif}_kopya({sinif} k) {{",
                    f"  final y = {sinif}_yeni();",
                    f"  final h = y.p.cast<{sinif}>().ref;"]
            out += [f"  h.f{i} = k.f{i};" for i in range(len(alanlar))]
            out += ["  return y;", "}"]

        # ---- geri çağrılar
        for g in k.geri_cagrilar.values():
            tur = geri_turu(g.ad)
            c_imza = f"{yerel(g.c_tur)[0]} Function({', '.join(yerel(x.c_tur)[0] for x in g.girdiler)})"
            out.append(f"typedef {tur} = {c_imza};")
            girdiler = ", ".join(f"{yerel(x.c_tur)[1]} g{i}" for i, x in enumerate(g.girdiler))
            tyd_girdiler = ", ".join(tyd_e(x.c_tur, f"g{i}") for i, x in enumerate(g.girdiler))
            cagri = f"tydCagir(f, [{tyd_girdiler}])"
            if g.c_tur == "void":
                govde, istisna = f"{{ {cagri}; }}", ""
            else:
                donus = c_ye(g.c_tur, cagri, dart_yazi(g.ad), "'dönüş'").replace("_s, ", "tydCKalici, ")
                govde = f"=> {donus}"
                istisna = {"double": ", exceptionalReturn: 0.0", "float": ", exceptionalReturn: 0.0",
                           "bool": ", exceptionalReturn: false", "pointer": "", "char*": ""}.get(g.c_tur,
                                                                                                ", exceptionalReturn: 0")
            out += [f"Pointer<NativeFunction<{tur}>> {tur}_yap(Object? f, String komut, String ad) {{",
                    "  if (f == null) return nullptr;",
                    f"  final c = NativeCallable<{tur}>.isolateLocal(({girdiler}) {govde}{istisna});",
                    "  c.keepIsolateAlive = false;           // program bitince kapanabilsin",
                    "  tydCTutulan.add(c);",
                    "  return c.nativeFunction;",
                    "}"]

        # ---- işlevler ve değerler
        al = []
        for u in k.uyeler.values():
            f = f"_c{n}_{_kodla(u.ad)}"
            if u.c_tur.startswith("yeni:"):                     # yapı kurucusu
                y = u.c_tur[5:]
                atamalar = " ".join(f"tydKopruAta(y, {dart_yazi(g.ad)}, a[{i}]);" for i, g in enumerate(u.girdiler))
                sayi = len(u.girdiler)
                al.append(f"    {dart_yazi(u.ad)}: (dynamic n) => TydYerlesik({dart_yazi(u.ad)}, 0, {sayi}, "
                          f"(a) {{ final y = {yapi_sinifi(y)}_yeni(); {atamalar} return y; }}),")
                continue
            if u.cesit == "değer":
                if u.c_tur.startswith("struct:"):
                    ifade = (f"{yapi_sinifi(u.c_tur[7:])}_sar(tydCAra(() => {kit}.lookup<{yapi_sinifi(u.c_tur[7:])}>"
                             f"({dart_yazi(u.yabanci)}), {dart_yazi(u.yabanci)}, {dart_yazi(kitaplik)}).cast<Void>(), false)")
                else:
                    ifade = _c_donus(u.c_tur, f"tydCAra(() => {kit}.lookup<{_C_YEREL[u.c_tur][0]}>({dart_yazi(u.yabanci)}), "
                                              f"{dart_yazi(u.yabanci)}, {dart_yazi(kitaplik)}).value")
                al.append(f"    {dart_yazi(u.ad)}: (dynamic n) => {ifade},")
                continue
            c_imza = f"{yerel(u.c_tur)[0]} Function(" + ", ".join(yerel(g.c_tur)[0] for g in u.girdiler) + ")"
            d_imza = f"{yerel(u.c_tur)[1]} Function(" + ", ".join(yerel(g.c_tur)[1] for g in u.girdiler) + ")"
            out.append(f"final {f} = tydCAra(() => {kit}.lookupFunction<{c_imza}, {d_imza}>("
                       f"{dart_yazi(u.yabanci)}), {dart_yazi(u.yabanci)}, {dart_yazi(kitaplik)});")
            onceden, sonradan, argler = [], [], []
            for i, g in enumerate(u.girdiler):
                komut, gad = dart_yazi(u.ad), dart_yazi(g.ad)
                if g.c_tur.endswith("[]"):
                    tip = _C_DIZI[g.c_tur][1]
                    onceden.append(f"final _d{i} = tydCDizi{tip}(a[{i}], _s, {komut}, {gad});")
                    sonradan.append(f"tydCDiziGeri{tip}(a[{i}], _d{i});")
                argler.append(c_ye(g.c_tur, f"a[{i}]", komut, gad, i))
            cagri = f"{f}({', '.join(argler)})"
            if u.c_tur == "void":
                govde = " ".join(onceden + [f"{cagri};"] + sonradan + ["return null;"])
            else:
                govde = " ".join(onceden + [f"final _r = {cagri};"] + sonradan
                                 + [f"return {tyd_e(u.c_tur, '_r')};"])
            sayi = len(u.girdiler)
            al.append(f"    {dart_yazi(u.ad)}: (dynamic n) => TydYerlesik({dart_yazi(u.ad)}, {sayi}, {sayi}, "
                      f"(a) {{ final _s = <Pointer<Void>>[]; try {{ {govde} }} finally {{ tydCBirak(_s); }} }}),")
        out += [f"final v_{_kodla(ad)} = TydKopruNesne({dart_yazi('c:' + kitaplik)}, {{", *al,
                "  }, {});", ""]
        return out

    def _ekran_sinifi(self) -> List[str]:
        tema = next((d for d in self.agac.deyimler if d.tur == "Tema"), None)
        pencere = next(d for d in self.agac.deyimler if d.tur == "Pencere")
        out = ["class _Ekran implements EkranKaynagi {",
               "  @override",
               f"  String get temaAdi => {dart_yazi(tema.ad if tema else 'canlı')};",
               "  @override",
               "  Map<String, Object?> temaAyarlari() => "
               f"{self.ayar_haritasi(tema.ayarlar) if tema else '{}'};",
               "  @override",
               f"  Map<String, Object?> pencereAyarlari() => {self.ayar_haritasi(pencere.ayarlar)};",
               "  @override",
               "  List<SanalOge> ogeler() {",
               "    ekranIzi.clear();",
               "    final _c0 = <SanalOge>[];"]
        out += self.ekran(pencere.govde.deyimler, "_c0", 2)
        out += ["    return _c0;", "  }", "}", ""]
        return out


_KONSOL_MAIN = r"""void _utf8Konsol() {
  if (!Platform.isWindows) return;
  try {
    final k = DynamicLibrary.open('kernel32.dll');
    final f = k.lookupFunction<Int32 Function(Uint32), int Function(int)>('SetConsoleOutputCP');
    final g = k.lookupFunction<Int32 Function(Uint32), int Function(int)>('SetConsoleCP');
    f(65001);
    g(65001);
  } catch (_) {}
}

void main() {
  _utf8Konsol();
  tydGirdi = (soru) {
    stdout.write(soru);
    return stdin.readLineSync(encoding: utf8) ?? '';
  };
  try {
    _program();
  } catch (e) {
    final h = e is TydHata ? e : TydHata(tydHataMetni(e));
    if (h.satir == 0) h.satir = tydSatir;
    stderr.writeln('Hata (${h.yer}): ${h.mesaj}');
    exitCode = 1;
  }
  if (SONDA_BEKLE) {
    stdout.write('\nKapatmak için Enter tuşuna basın...');
    stdin.readLineSync();
  }
}"""

_HATA_PENCERESI = r"""void _hataPenceresi(String ileti) {
  runApp(MaterialApp(
    debugShowCheckedModeBanner: false,
    home: Scaffold(
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Text('Program çalışırken bir sorun çıktı.\n\n$ileti',
              style: const TextStyle(fontSize: 16)),
        ),
      ),
    ),
  ));
}

"""

_AYRI_MAIN = _HATA_PENCERESI + r"""FutureOr<EkranKaynagi?> _baslat(Object? _) {
  _program();
  return _Ekran();
}

void main() => tydAyriCalistir(
      _baslat,
      null,
      dizin: File(Platform.resolvedExecutable).parent.path,
      cikti: (satirlar) => satirlar.forEach(tydCikti),
      hataBildir: (h) => stderr.writeln('Hata (${h.yer}): ${h.mesaj}'),
      hata: (h) => _hataPenceresi(h.toString()),
    );"""

_PENCERELI_MAIN = _HATA_PENCERESI + r"""void main() {
  try {
    _program();
  } catch (e) {
    final h = e is TydHata ? e : TydHata(tydHataMetni(e));
    if (h.satir == 0) h.satir = tydSatir;
    _hataPenceresi(h.toString());
    return;
  }
  runApp(MaterialApp(
    debugShowCheckedModeBanner: false,
    home: TydPencere(
      kaynak: _Ekran(),
      dizin: File(Platform.resolvedExecutable).parent.path,
      hataBildir: (h) => stderr.writeln('Hata (${h.yer}): ${h.mesaj}'),
    ),
  ));
}"""


# C türü → (dart:ffi yerel türü, Dart türü)
_C_YEREL = {"int32": ("Int32", "int"), "int64": ("Int64", "int"), "uint32": ("Uint32", "int"),
            "uint64": ("Uint64", "int"), "long": ("Long", "int"), "ulong": ("UnsignedLong", "int"),
            "double": ("Double", "double"), "float": ("Float", "double"),
            "bool": ("Bool", "bool"), "char*": ("Pointer<Int8>", "Pointer<Int8>"),
            "pointer": ("Pointer<Void>", "Pointer<Void>"), "void": ("Void", "void")}


# C dizi türü → (dart:ffi öğe türü, c_kopru.dart yardımcılarının adı)
_C_DIZI = {"int32[]": ("Int32", "Int32"), "int64[]": ("Int64", "Int64"), "double[]": ("Double", "Double"),
           "float[]": ("Float", "Float"), "uint8[]": ("Uint8", "Uint8")}


def _c_donus(c_tur: str, ifade: str) -> str:
    if c_tur == "char*":
        return f"tydCYaziOku({ifade})"
    if c_tur == "pointer":
        return f"tydCAdresDon({ifade})"
    if c_tur == "float":
        return f"tydCTekOndalik({ifade})"
    if c_tur in ("int64", "long"):
        return f"tydDisaridan({ifade})"
    if c_tur in ("uint64", "ulong"):
        return f"tydCIsaretsiz({ifade})"
    return ifade


def c_kopruleri(agac: Dugum, bilgi: Bilgi) -> list:
    """EXE'nin (darta) bağlandığı C köprüleri (kitaplık dosyaları EXE'nin yanına kopyalanır)."""
    from .birlestir import birlestir
    agac, bilgi = birlestir(agac, bilgi, "exe")
    return list(DartUretici(agac, bilgi).c_kopruler.values())


def dart_bagimliliklari(kopruler) -> List[str]:
    """Köprülerin dart karşılıklarından pubspec bağımlılıkları: package:ad/... → ad."""
    sonuc = []
    for k in kopruler:
        hedef = k.hedefler.get("dart", "")
        if hedef.startswith("package:"):
            p = hedef[len("package:"):].split("/")[0]
            if p and p not in sonuc:
                sonuc.append(p)
    return sonuc


def exe_bagimliliklari(agac: Dugum, bilgi: Bilgi) -> List[str]:
    """EXE'nin (darta) kullandığı Dart paketleri."""
    from .birlestir import birlestir
    agac, bilgi = birlestir(agac, bilgi, "exe")
    return dart_bagimliliklari(DartUretici(agac, bilgi).kopruler.values())


def darta(agac: Dugum, bilgi: Bilgi, sonda_bekle: bool = False) -> str:
    from .birlestir import birlestir
    agac, bilgi = birlestir(agac, bilgi, "exe")       # kullan "x.tyd": kitaplık programa eklenir
    return DartUretici(agac, bilgi).uret(bool(bilgi.pencereler), sonda_bekle)
