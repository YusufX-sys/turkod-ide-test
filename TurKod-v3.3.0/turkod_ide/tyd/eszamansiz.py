"""Eşzamansız köprü komutları: sonucu hemen gelmeyen (JavaScript'te Promise, Dart'ta Future
döndüren) köprü komutlarının web sayfasında ve EXE'de beklenmesi.

Köprüde `eşzamansız komut ...` diye yazılan komut "bekleyen" komuttur; denetçi onun çağrıldığı
üye düğümüne `bekle` işareti koyar. Burada işaret, çağrı zinciri boyunca yayılır: bekleyen bir
köprü komutunu (ya da bekleyen bir komutu) çağıran kullanıcı komutu da bekleyen olur. Üreticiler
yalnızca bu komutları eşzamansız (async) yapar, yalnızca bu çağrıları bekler (await); köprüsüz ya
da bekleyen komutu olmayan programın üretilen kodu değişmez.

Beklemenin garanti edilemediği yerler (süz / dönüştür / bul / sırala'ya verilen komut, değer gibi
kullanılan komut, hesapla, varsayılan değerler, türün komutları, ekran) teşhis olur. Python'da
köprü sonucu her yerde beklendiğinden bunlar uyarıdır; web sayfası ve EXE üretilirken hatadır.
"""
from typing import Dict, List, Optional, Set

from .agac import Dugum
from .teshis import Teshis, ileti

KOMUT_ALAN = {"süz", "dönüştür", "bul", "sırala"}


def _cocuklar(d: Dugum):
    """Düğümün anlamsal alanlarındaki alt düğümler."""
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


def bekleyen_uye(d) -> bool:
    """Köprünün `eşzamansız` komutu (denetçi işaretler)."""
    return isinstance(d, Dugum) and d.tur == "Uye" and bool(d.alan.get("bekle"))


def _yereller(islev: Dugum, bilgi) -> Set[str]:
    from .uretici import _yerel_atamalar
    globaller = set(bilgi.islev_globalleri.get(id(islev), []))
    return {g.ad for g in islev.girdiler} | _yerel_atamalar(islev.govde, globaller)


class Eszamansiz:
    def __init__(self, agac: Dugum, bilgi):
        self.agac = agac
        self.b = bilgi
        self.komutlar: Set[str] = set()       # bekleyen kullanıcı komutları
        self.noktalar: Set[int] = set()       # id(Cagri): burada beklenir (await)
        self.sorunlar: List[tuple] = []       # (düğüm, kod, değerler)
        self._icerir: Dict[int, bool] = {}
        if self._isaret_var(agac):
            self._coz()

    # ----------------------------------------------------------- yardımcılar
    def _isaret_var(self, d) -> bool:
        if bekleyen_uye(d):
            return True
        return any(self._isaret_var(c) for c in _cocuklar(d))

    def _komut_mu(self, ad: str, yereller: Set[str]) -> bool:
        return ad in self.b.islevler and ad not in yereller and ad not in self.b.program_degerleri

    @property
    def bos(self) -> bool:
        return not self.noktalar and not self.komutlar

    def bekler(self, d: Dugum) -> bool:
        """Bu çağrının sonucu beklenir mi?"""
        return id(d) in self.noktalar

    def icerir(self, d) -> bool:
        """Düğümün içinde (kendisi dahil) beklenen bir çağrı var mı?"""
        if not self.noktalar or not isinstance(d, Dugum):
            return False
        k = id(d)
        if k not in self._icerir:
            self._icerir[k] = k in self.noktalar or any(self.icerir(c) for c in _cocuklar(d))
        return self._icerir[k]

    def ileti(self) -> str:
        d, kod, degerler = self.sorunlar[0]
        b = d.ilk()
        return f"{b.satir if b else 0}. satırda: {ileti(kod, **degerler)}"

    def hata_ver(self):
        """Web sayfası / EXE üretirken: beklenemeyen yer varsa Türkçe iletiyle ValueError."""
        if self.sorunlar:
            raise ValueError(self.ileti())

    def teshisler(self) -> List[Teshis]:
        sonuc, gorulen = [], set()
        for d, kod, degerler in self.sorunlar:
            if id(d) in gorulen:
                continue
            gorulen.add(id(d))
            s, c, bs, bc = d.aralik()
            sonuc.append(Teshis(kod, s, c, bs, bc, ileti(kod, **degerler), onem="uyarı"))
        return sonuc

    # ----------------------------------------------------------- çözüm
    def _coz(self):
        ust = [d for d in self.agac.deyimler if d.tur == "Islev"]
        yereller = {id(f): _yereller(f, self.b) for f in ust}
        # 1) Hangi komut doğrudan bekliyor, hangilerini çağırıyor?
        dogrudan, cagrilar = set(), {}
        for f in ust:
            cagrilan: Set[str] = set()
            if self._tara(f.govde, yereller[id(f)], cagrilan):
                dogrudan.add(f.ad)
            cagrilar[f.ad] = cagrilan
        # 2) Çağrı zinciri boyunca yay: bekleyen komutu çağıran da bekler.
        self.komutlar = set(dogrudan)
        degisti = True
        while degisti:
            degisti = False
            for ad, cagrilan in cagrilar.items():
                if ad not in self.komutlar and cagrilan & self.komutlar:
                    self.komutlar.add(ad)
                    degisti = True
        # 3) Bekleme noktaları ve beklenemeyen yerler
        for d in self.agac.deyimler:
            self._ust_deyim(d, yereller)

    def _tara(self, d, yereller, cagrilan) -> bool:
        """Komut gövdesi: doğrudan bekleyen köprü çağrısı var mı; hangi komutları çağırıyor?"""
        var = False
        if d.tur == "Cagri":
            if bekleyen_uye(d.hedef):
                var = True
            elif d.hedef.tur == "Ad" and self._komut_mu(d.hedef.ad, yereller):
                cagrilan.add(d.hedef.ad)
        for c in _cocuklar(d):
            var = self._tara(c, yereller, cagrilan) or var
        return var

    def _ust_deyim(self, d, yereller):
        t = d.tur
        if t in ("Test", "Dogrula"):
            return                                   # testler yalnızca Python'da çalışır
        if t == "Islev":
            for g in d.girdiler:
                if g.varsayilan is not None:
                    self._gez(g.varsayilan, set(), "bir girdinin varsayılan değeri")
            self._gez(d.govde, yereller[id(d)], None)
        elif t == "Hesapla":
            self._gez(d.deger, set(), "hesapla")
        elif t == "TurTanim":
            for a in d.alanlar:
                if a.varsayilan is not None:
                    self._gez(a.varsayilan, set(), "türün alanı")
            for k in d.komutlar:
                self._gez(k.govde, _yereller(k, self.b) | {"bu"}, "türün komutu")
        elif t in ("Pencere", "OgeTanim"):
            self._gez(d, set(), "ekran")             # olay blokları beklenebilir (aşağıda)
        elif t in ("Stil", "Tema"):
            self._gez(d, set(), "stil")
        else:
            self._gez(d, set(), None)                # programın en üstü: beklenebilir

    def _sorun(self, d, kod, **degerler):
        self.sorunlar.append((d, kod, degerler))

    @staticmethod
    def _cagri_adi(c) -> str:
        h = c.hedef
        if h.tur == "Ad":
            return h.ad
        if h.tur == "Uye" and h.nesne.tur == "Ad":
            return f"{h.nesne.ad}.{h.ad}"
        return h.ad if h.tur == "Uye" else "komut"

    def _deger_kullanimi(self, d, yereller, yontem) -> bool:
        """Bekleyen komut çağrılmadan değer gibi kullanılıyorsa teşhis (True)."""
        ad = None
        if d.tur == "Ad" and d.ad in self.komutlar and self._komut_mu(d.ad, yereller):
            ad = d.ad
        elif bekleyen_uye(d):
            ad = f"{d.nesne.ad}.{d.ad}" if d.nesne.tur == "Ad" else d.ad
        if ad is None:
            return False
        if yontem:
            self._sorun(d, "TYD0605", ad=ad, yontem=yontem)
        else:
            self._sorun(d, "TYD0606", ad=ad)
        return True

    def _gez(self, d, yereller, yer: Optional[str], yontem: Optional[str] = None):
        t = d.tur
        if t == "Olay":
            self._gez(d.govde, yereller, None)       # düğmeye basınca: olay beklenebilir
            return
        if t == "Zamanlayici":                       # zamanlayıcının bloğu da olay gibi
            if d.sure is not None:
                self._gez(d.sure, yereller, yer)
            self._gez(d.govde, yereller, None)
            return
        if self._deger_kullanimi(d, yereller, yontem):
            if t == "Uye":
                self._gez(d.nesne, yereller, yer)
            return
        if t == "Cagri":
            h = d.hedef
            bekler = bekleyen_uye(h) or (h.tur == "Ad" and h.ad in self.komutlar
                                         and self._komut_mu(h.ad, yereller))
            if bekler:
                self.noktalar.add(id(d))
                if yer is not None:
                    self._sorun(d, "TYD0607", ad=self._cagri_adi(d), yer=yer)
            if h.tur == "Uye":
                self._gez(h.nesne, yereller, yer)
            elif h.tur != "Ad":
                self._gez(h, yereller, yer)
            alt = h.ad if h.tur == "Uye" and h.ad in KOMUT_ALAN else None
            for a in d.argumanlar:
                self._gez(a, yereller, yer, alt)
            for _ab, a in (getattr(d, "adli", None) or []):
                self._gez(a, yereller, yer, alt)
            return
        for c in _cocuklar(d):
            self._gez(c, yereller, yer)


def coz(agac: Dugum, bilgi) -> Eszamansiz:
    """Birleştirilmiş (ya da tek dosyalık) program için çözüm (üreticiler kullanır)."""
    return Eszamansiz(agac, bilgi)
