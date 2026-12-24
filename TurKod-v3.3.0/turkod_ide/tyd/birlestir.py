"""Her yerde aynı kitaplık: `kullan "x.tyd"` ile gelen TYD kitaplığını programla birleştirir.

Python'da kitaplık gerçek bir modül olarak yüklenir. Python olmayan hedeflerde (EXE'nin Dart
kodu, oynatıcı/önizleme/web'in ara temsili, oyunun GDScript'i, npm/Dart paketleri) kitaplığın
komutları, değerleri ve hesapla değerleri programa `kitaplık.ad` adıyla eklenir ve
`kitaplık.ad` kullanımları bu ada çevrilir. Böylece aynı kitaplık her hedefte aynı çalışır.

Köprüler (.tydk) hedefe göre:
- Köprüde bu hedefin kendi karşılığı varsa (oyun: `godot`, npm paketi: `javascript`,
  Dart paketi: `dart`; EXE: `dart` ya da `c`) köprü yerinde kalır; üretici onu o dilin
  kitaplığına bağlar.
- Yoksa köprünün `tyd "yedek.tyd"` karşılığı kitaplık gibi birleştirilir (yedekteki
  komutlar köprüdeki Türkçe adlarla yazılır).
- İkisi de yoksa BirlestirmeHatasi: program bu hedefte çalışamaz.
"""
import copy
import dataclasses
import os
from typing import Dict, List, Optional, Set

from .agac import Dugum
from . import kopru as KOPRU

# Hedef → köprüde aranan kendi karşılığı (yoksa yalnızca tyd yedeği)
YERLI = {"oyun": "godot", "javascript": "javascript", "dart": "dart", "exe": "dart", "ara": None, "oynatıcı": None,
         "web": "javascript"}


class BirlestirmeHatasi(ValueError):
    pass


def _cocuk_dugumler(d: Dugum):
    """Düğümün anlamsal alanlarındaki alt düğümler (ağacın kayıpsız çocukları değil)."""
    for deger in d.alan.values():
        if isinstance(deger, Dugum):
            yield deger
        elif isinstance(deger, (list, tuple)):
            for x in deger:
                if isinstance(x, Dugum):
                    yield x
                elif isinstance(x, (list, tuple)):
                    for y in x:
                        if isinstance(y, Dugum):
                            yield y


def _ad_dugumu(uye: Dugum, yeni_ad: str):
    """Uye düğümünü (kitaplık.ad) yerinde Ad düğümüne çevirir."""
    uye.tur = "Ad"
    uye.alan = {"ad": yeni_ad, "b": uye.alan.get("ad_b")}


def _yereller(islev: Dugum, globaller: Set[str]) -> Set[str]:
    from .uretici import _yerel_atamalar
    return {g.ad for g in islev.girdiler} | _yerel_atamalar(islev.govde, globaller)


class _Birlestirici:
    def __init__(self, hedef: str):
        self.hedef = hedef
        self.yerli = YERLI.get(hedef)
        self.agaclar = []           # birleştirilen ağaçlar canlı kalsın (id(düğüm) anahtarları)
        self.zincir: List[str] = []

    # ----------------------------------------------------------- dosya
    def _yukle(self, yol: str):
        try:
            from ..diller.tyd_dili import _cozumle_denetle
        except ImportError:
            from diller.tyd_dili import _cozumle_denetle  # type: ignore
        ad = os.path.basename(yol)
        if yol in self.zincir:
            raise BirlestirmeHatasi("Bu dosyalar birbirini çember gibi kullanıyor: " + " → ".join(
                os.path.basename(z) for z in self.zincir + [yol]))
        try:
            with open(yol, encoding="utf-8-sig") as f:
                kod = f.read()
        except OSError:
            raise BirlestirmeHatasi(f"\"{ad}\" dosyasını bulamadım.") from None
        agac, bilgi, teshisler = _cozumle_denetle(kod, os.path.dirname(yol))
        hatalar = [t for t in teshisler if t.onem == "hata"]
        if hatalar:
            raise BirlestirmeHatasi(f"{ad}: {hatalar[0].metin()}")
        for d in agac.deyimler:                       # hata iletisi satırı doğru dosyada göstersin
            d.alan["kaynak_dosya"] = yol
        self.zincir.append(yol)
        try:
            agac, bilgi = self.birlestir(agac, bilgi, os.path.dirname(yol))
        finally:
            self.zincir.pop()
        for d in agac.deyimler:
            if d.tur == "Pencere":
                raise BirlestirmeHatasi(f"{ad}: kullan ile gelen kitaplıkta pencere olamaz; pencereyi "
                                        f"programın kendisine yazın (kitaplıkta öğe, stil ve tema olur).")
        for _a, d in bilgi.alanlar:
            if not dartta_alan(d, self.hedef):
                raise BirlestirmeHatasi(f"{ad}: yapay zekâ, Python kapısı ya da \"{d.alan_adi or d.python}\" "
                                        f"kitaplığını kullanan kitaplık {self._hedef_adi()} çalışmaz; "
                                        f"yalnızca Python'la çalışır.")
        return agac, bilgi

    _HEDEF_ADLARI = {"exe": "EXE'de", "web": "web sayfasında", "oyun": "oyunda",
                     "javascript": "npm paketinde", "dart": "Dart paketinde",
                     "ara": "önizlemede", "oynatıcı": "TYD oynatıcıda"}

    def _hedef_adi(self) -> str:
        return self._HEDEF_ADLARI.get(self.hedef, "burada")

    def _yer(self, d: Dugum) -> str:
        """Hata iletisinin başı: programda "3. satırda: ", iç içe kitaplıkta dosyasıyla."""
        b = d.ilk()
        satir = b.satir if b else 0
        if self.zincir:
            return f"{os.path.basename(self.zincir[-1])} {satir}. satırında: "
        return f"{satir}. satırda: "

    # ----------------------------------------------------------- birleştirme
    def birlestir(self, agac: Dugum, bilgi, dizin: Optional[str]):
        if not bilgi.moduller:
            return agac, bilgi
        # Ağaç kopyalanır (çağıranın ağacı Python üreticisi için olduğu gibi kalmalı); bilgideki
        # düğüm kimlikleri (id) kopyalara çevrilir.
        memo: dict = {}
        agac = copy.deepcopy(agac, memo)
        self.agaclar.append(memo)

        def esle(d):
            return memo.get(id(d), d)

        def kimlik(k):
            return id(memo[k]) if k in memo else k

        yeni = dataclasses.replace(
            bilgi, program_degerleri=set(bilgi.program_degerleri),
            hesaplananlar={a: esle(d) for a, d in bilgi.hesaplananlar.items()},
            islevler={a: esle(d) for a, d in bilgi.islevler.items()},
            islev_globalleri={kimlik(k): list(v) for k, v in bilgi.islev_globalleri.items()},
            stiller={a: esle(d) for a, d in bilgi.stiller.items()},
            ogeler={a: esle(d) for a, d in bilgi.ogeler.items()},
            turler={a: esle(d) for a, d in bilgi.turler.items()},
            pencereler=[esle(d) for d in bilgi.pencereler],
            moduller=[], kopruler=list(bilgi.kopruler), alanlar=list(bilgi.alanlar),
            kopru_dugumleri={kimlik(k): v for k, v in bilgi.kopru_dugumleri.items()})
        deyimler: List[Dugum] = []
        kitapliklar: Dict[str, Set[str]] = {}       # takma ad → kitaplığın dışarıya açık adları
        yuklenen: Dict[str, str] = {}               # dosya → ilk takma adı
        self.ayni = {}                              # ikinci takma ad → ilk takma ad
        for d in agac.deyimler:
            if d.tur == "Test":
                continue                         # yalnızca turkod test ile (Python'da) çalışır
            if d.tur != "Kullan":
                deyimler.append(d)
                continue
            uzanti = os.path.splitext(d.dosya)[1].lower()
            yol = os.path.normpath(os.path.join(dizin or "", d.dosya))
            if uzanti == ".tydk":
                k = yeni.kopruler[yeni.kopru_dugumleri[id(d)]] if id(d) in yeni.kopru_dugumleri else None
                if k is None:
                    raise BirlestirmeHatasi(f"{self._yer(d)}\"{d.dosya}\" köprüsü okunamadı.")
                takma = d.takma or k.ad
                if self.yerli and (self.yerli in k.hedefler or (self.hedef == "exe" and "c" in k.hedefler)
                                   or (self.hedef == "web" and KOPRU.c_wasm_bul(k))):
                    deyimler.append(d)
                    yeni.moduller.append((takma, d.dosya, d))
                    continue
                if "tyd" not in k.hedefler:
                    raise BirlestirmeHatasi(
                        f"{self._yer(d)}\"{k.ad}\" köprüsü yalnızca {', '.join(k.hedefler)} için "
                        f"yazılmış; {self._hedef_adi()} çalışması için köprüye TYD ile yazılmış bir "
                        f"yedek ekleyin: tyd \"yedek.tyd\"")
                yol = os.path.normpath(os.path.join(os.path.dirname(yol), k.hedefler["tyd"]))
            elif uzanti == ".tyd":
                takma = d.takma or os.path.splitext(os.path.basename(d.dosya))[0]
            else:
                raise BirlestirmeHatasi(f"{self._yer(d)}\"{d.dosya}\" yalnızca Python'la "
                                        f"kullanılabilir; {self._hedef_adi()} çalışmaz.")
            if yol in yuklenen:
                # Aynı dosya ikinci kez (başka adla) alınmış: Python'daki gibi tek kopyadır,
                # değerleri ortaktır.
                self.ayni[takma] = yuklenen[yol]
                kitapliklar[takma] = kitapliklar[yuklenen[yol]]
                continue
            yuklenen[yol] = takma
            try:
                k_agac, k_bilgi = self._yukle(yol)
            except BirlestirmeHatasi as e:
                if self.zincir:
                    raise                            # iç içe kitaplık: en dıştaki kullan söyler
                raise BirlestirmeHatasi(f"{self._yer(d)}{e}") from None
            adlar = self._ekle(k_agac, k_bilgi, takma, yeni)
            kitapliklar[takma] = adlar
            deyimler += [x for x in k_agac.deyimler if x.tur != "Test"]
        agac.alan["deyimler"] = deyimler
        self._kullanimlari_cevir(deyimler, kitapliklar, yeni, self.ayni)
        yeni.birlesik_agaclar = getattr(bilgi, "birlesik_agaclar", []) + self.agaclar
        return agac, yeni

    def _ekle(self, k_agac, k_bilgi, takma, yeni) -> Set[str]:
        """Kitaplığın en üst düzey adlarını `takma.ad` yapar ve programın bilgisine ekler."""
        self.agaclar.append(k_agac)
        ust = (set(k_bilgi.islevler) | set(k_bilgi.program_degerleri) | set(k_bilgi.hesaplananlar)
               | set(getattr(k_bilgi, "turler", {}))
               | {m[0] for m in k_bilgi.moduller} | set(k_bilgi.ogeler) | set(k_bilgi.stiller)
               | {a for a, _d in k_bilgi.alanlar})
        on = takma + "."

        def cevir(d: Dugum, yereller: Set[str]):
            if d.tur == "Ad" and d.ad in ust and d.ad not in yereller:
                d.alan = dict(d.alan, ad=on + d.ad)
            if d.tur == "OgeCagri" and d.ad in k_bilgi.ogeler:
                d.alan = dict(d.alan, ad=on + d.ad)
            if d.tur == "Ayar" and d.ad == "stil" and d.sabit in k_bilgi.stiller:
                d.alan = dict(d.alan, sabit=on + d.sabit)
            if d.tur == "Her" and d.degisken in ust and d.degisken not in yereller:
                d.alan = dict(d.alan, degisken=on + d.degisken)
            if d.tur == "Kullan" and (d.takma or "") in ust:
                d.alan = dict(d.alan, takma=on + d.takma)
            if d.tur == "KullanAlan" and (d.takma or d.alan_adi) in ust:
                d.alan = dict(d.alan, takma=on + (d.takma or d.alan_adi))
            for c in _cocuk_dugumler(d):
                cevir(c, yereller)

        for d in k_agac.deyimler:
            if d.tur == "Islev":
                globaller = set(k_bilgi.islev_globalleri.get(id(d), []))
                yereller = _yereller(d, globaller)
                cevir(d.govde, yereller)
                for g in d.girdiler:
                    if g.varsayilan is not None:
                        cevir(g.varsayilan, set())
                yeni.islev_globalleri[id(d)] = [on + a if a in ust else a for a in globaller]
                d.alan = dict(d.alan, ad=on + d.ad)
            elif d.tur == "Hesapla":
                cevir(d.deger, set())
                d.alan = dict(d.alan, ad=on + d.ad)
            elif d.tur == "TurTanim":
                for a in d.alanlar:
                    if a.varsayilan is not None:
                        cevir(a.varsayilan, set())
                for k in d.komutlar:
                    globaller = set(k_bilgi.islev_globalleri.get(id(k), []))
                    cevir(k.govde, _yereller(k, globaller) | {"bu"})
                    yeni.islev_globalleri[id(k)] = [on + a if a in ust else a for a in globaller]
                d.alan = dict(d.alan, ad=on + d.ad)
            elif d.tur == "OgeTanim":
                cevir(d.govde, {g.ad for g in d.girdiler})
                for g in d.girdiler:
                    if g.varsayilan is not None:
                        cevir(g.varsayilan, set())
                d.alan = dict(d.alan, ad=on + d.ad)
            elif d.tur == "Stil":
                for a in d.ayarlar:
                    cevir(a, set())
                d.alan = dict(d.alan, ad=on + d.ad)
            elif d.tur == "Kullan":
                if d.takma is None:            # köprünün kendi adı: takma olarak yazılır
                    k = k_bilgi.kopruler[k_bilgi.kopru_dugumleri[id(d)]]
                    d.alan = dict(d.alan, takma=on + k.ad)
                else:
                    cevir(d, set())
            else:
                cevir(d, set())
        for ad in k_bilgi.islevler:
            yeni.islevler[on + ad] = k_bilgi.islevler[ad]
        for ad in k_bilgi.hesaplananlar:
            yeni.hesaplananlar[on + ad] = k_bilgi.hesaplananlar[ad]
        for ad in getattr(k_bilgi, "turler", {}):
            yeni.turler[on + ad] = k_bilgi.turler[ad]
        yeni.program_degerleri |= {on + a for a in k_bilgi.program_degerleri}
        for ad in k_bilgi.ogeler:
            yeni.ogeler[on + ad] = k_bilgi.ogeler[ad]
        for ad in k_bilgi.stiller:
            yeni.stiller[on + ad] = k_bilgi.stiller[ad]
        kayma = len(yeni.kopruler)
        yeni.kopruler += k_bilgi.kopruler
        for anahtar, sira in k_bilgi.kopru_dugumleri.items():
            yeni.kopru_dugumleri[anahtar] = sira + kayma
        for ad, dosya, d in k_bilgi.moduller:
            yeni.moduller.append((on + ad, dosya, d))
        for ad, d in k_bilgi.alanlar:
            yeni.alanlar.append((on + ad, d))
        self.agaclar += getattr(k_bilgi, "birlesik_agaclar", [])
        return ust

    def _kullanimlari_cevir(self, deyimler, kitapliklar, yeni, ayni):
        """Programda `kitaplık.ad` → `kitaplık.ad` adlı tek ad (yerel bir adla gölgelenmemişse)."""
        if not kitapliklar:
            return
        from .uretici import _yerel_atamalar

        def cevir(d: Dugum, yereller: Set[str], islev: Optional[Dugum]):
            if d.tur == "Uye" and d.nesne.tur == "Ad" and d.nesne.ad in kitapliklar \
                    and d.nesne.ad not in yereller:
                takma = d.nesne.ad
                if d.ad not in kitapliklar[takma]:
                    raise BirlestirmeHatasi(f"{self._yer(d)}\"{takma}\" kitaplığında \"{d.ad}\" "
                                            f"diye bir şey yok.")
                _ad_dugumu(d, f"{ayni.get(takma, takma)}.{d.ad}")
                return
            for tur, alan in (("OgeCagri", "ad"), ("Ayar", "sabit")):      # a2.Kart, stil a2.başlık
                deger = d.alan.get(alan) if d.tur == tur else None
                if isinstance(deger, str) and deger.split(".")[0] in ayni:
                    on, _, son = deger.partition(".")
                    d.alan = dict(d.alan, **{alan: f"{ayni[on]}.{son}"})
            if d.tur == "Ad" and d.ad in kitapliklar and d.ad not in yereller:
                raise BirlestirmeHatasi(f"{self._yer(d)}\"{d.ad}\" kitaplığı tek başına "
                                        f"kullanılamaz; {d.ad}.ad biçiminde kullanın.")
            if d.tur == "Atama" and islev is not None and d.hedef.tur == "Uye" \
                    and d.hedef.nesne.tur == "Ad" and d.hedef.nesne.ad in kitapliklar:
                g = yeni.islev_globalleri.setdefault(id(islev), [])
                ad = f"{ayni.get(d.hedef.nesne.ad, d.hedef.nesne.ad)}.{d.hedef.ad}"
                if ad not in g:
                    g.append(ad)
            for c in _cocuk_dugumler(d):
                if c.tur == "Islev":
                    globaller = set(yeni.islev_globalleri.get(id(c), []))
                    for g in c.girdiler:
                        if g.varsayilan is not None:
                            cevir(g.varsayilan, set(), None)
                    cevir(c.govde, _yereller(c, globaller), c)
                elif c.tur in ("Olay", "Zamanlayici"):       # olayın kendi adları (s = 2) kitaplık değildir
                    if c.alan.get("sure") is not None:
                        cevir(c.sure, yereller, islev)
                    cevir(c.govde, yereller | _yerel_atamalar(c.govde, set(yeni.islev_globalleri.get(id(c), []))), islev)
                else:
                    cevir(c, yereller, islev)

        kok = Dugum("Govde", [], deyimler=deyimler)
        cevir(kok, set(), None)


def birlestir(agac: Dugum, bilgi, hedef: str):
    """(ağaç, bilgi) → kitaplıkları birleştirilmiş (ağaç, bilgi). hedef: exe, ara, oyun,
    javascript, dart. Birleştirilemezse BirlestirmeHatasi (Türkçe ileti)."""
    if not bilgi.moduller:
        return agac, bilgi
    onbellek = bilgi.__dict__.setdefault("_birlesik", {})
    if hedef not in onbellek:
        try:
            onbellek[hedef] = _Birlestirici(hedef).birlestir(agac, bilgi, getattr(bilgi, "dizin", None))
        except BirlestirmeHatasi as e:
            onbellek[hedef] = e
    sonuc = onbellek[hedef]
    if isinstance(sonuc, BirlestirmeHatasi):
        raise sonuc
    return sonuc


# Dart karşılığı olan hazır kitaplıklar (tyd_oynatici/lib/hazir_kitapliklar.dart) ve bunların
# çalıştığı hedefler: EXE ve TYD oynatıcı (masaüstü). Canlı önizleme ("ara") bunları kendiliğinden
# çalıştırmaz (her tuşta dosya silmek, beklemek olmasın); web sayfasında dosya kitaplığı olamaz.
DART_ALANLARI = ("dosya", "tarih", "veritabanı")
DART_ALAN_HEDEFLERI = ("exe", "oynatıcı")
# kullan internet: EXE ve oynatıcıda dart:io, web sayfasında tarayıcının fetch'i (yorumlayici.dart
# TydInternet), npm paketinde fetch (tyd_calisma.js). Sonucu beklenir (alanlar.ESZAMANSIZ_UYELER);
# önizlemede yine Python'la çalışır.
INTERNET_HEDEFLERI = ("exe", "oynatıcı", "web", "javascript")


def dartta_alan(d: Dugum, hedef: str) -> bool:
    """`kullan <alan>` bu hedefte Python'suz çalışır mı?"""
    if d.python is not None:
        return False
    if d.alan_adi in _oyun_alanlari():
        return True
    from . import alanlar as ALAN
    if d.alan_adi in ALAN.HER_YERDE_ALANLARI:
        return True                 # matematik: saf hesap, her hedefte (önizleme, web, oyun ...)
    if hedef == "oyun" and d.alan_adi in ALAN.OYUN_HAZIR_ALANLARI:
        return True                 # dosya / tarih oyunda: kitaplik/oyun/tyd_hazir.gd
    if d.alan_adi == "internet":
        return hedef in INTERNET_HEDEFLERI
    return d.alan_adi in DART_ALANLARI and hedef in DART_ALAN_HEDEFLERI


def python_gerekir(agac: Dugum, bilgi, hedef: str = "ara") -> bool:
    """Program bu hedefte Python'suz çalışamıyor mu? (yapay zekâ, internet, veritabanı, Python
    kapısı, yalnızca Python karşılığı olan köprü ...)"""
    if any(not dartta_alan(d, hedef) for _a, d in bilgi.alanlar):
        return True
    try:
        b_agac, b_bilgi = birlestir(agac, bilgi, hedef)
    except BirlestirmeHatasi:
        return True
    if hedef in ("exe", "oynatıcı") and any(d.python is None and d.alan_adi == "internet"
                                           for _a, d in b_bilgi.alanlar):
        # internet beklenemeyen bir yerde (hesapla, ekran, süz'e verilen komut ...): EXE ve
        # pencereli program bugünkü gibi Python'la çalışır.
        from .eszamansiz import coz
        if coz(b_agac, b_bilgi).sorunlar:
            return True
    return False


def _oyun_alanlari():
    from . import alanlar as ALAN
    return ALAN.OYUN_ALANLARI
