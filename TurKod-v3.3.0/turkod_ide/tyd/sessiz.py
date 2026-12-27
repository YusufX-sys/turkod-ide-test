"""Yazılışı doğru ama istenen işi yapmayan satırlar; program çalışmadan söylenir.

Hiç çalışmayan satır, bitmeyen döngü, sırası gelmeyen koşul, kendini durmadan çağıran komut ... Hepsi
"bilgi"dir: program yine çalışır. Emin olunamayan yerde susulur (doğru programda uyarı çıkmamalı).
"""
import re

from .agac import Dugum, metne_dok
from .turkce import ascii_katla, kucuk, mesafe

_UZUN = 1_000_000                          # bu kadar dönen döngü pencereyi saniyelerce dondurur
_TERS = {"<": ">", ">": "<", "<=": ">=", ">=": "<="}


def _gez(d):
    yield d
    for c in d.parcalar if d.tur == "Bicimli" else d.cocuklar:
        if isinstance(c, Dugum):
            yield from _gez(c)


def _sayi(d):
    """Sabit sayının değeri (-3 de); sayı değilse None."""
    if d.tur == "Paren":
        return _sayi(d.ic)
    if d.tur == "Tekli" and d.op == "-":
        n = _sayi(d.ic)
        return None if n is None else -n
    return d.deger if d.tur == "Sayi" else None


def _yaz(d) -> str:
    return metne_dok(d).strip()


def _yer(d):
    return d.aralik()


def cift_adlar(a, b) -> bool:
    """x1 / x2, hız_x / hız_y, boy_a / boy_b: bilerek seçilmiş çiftler, birbirinin yanlış yazılmışı değil"""
    a, b = ascii_katla(kucuk(a)), ascii_katla(kucuk(b))
    p, q = a.split("_"), b.split("_")
    return a != b and (re.sub(r"\d", "", a) == re.sub(r"\d", "", b) or len(p) == len(q) > 1 and any(
        x != y and len(x) == len(y) < 3 for x, y in zip(p, q)))


def yanlis_yazilmis_mi(ad, es, kendi_sayar) -> bool:
    """`ad`, `es` yazılmak istenirken yanlış yazılmış olabilir mi? Bilerek seçilmiş çiftler (x1 / x2, kız / kaz, boy_a /
    boy_b) sayılmaz. kendi_sayar: değer es'ten hesaplanıyor (bakye = bakiye - 30)."""
    a, b = ascii_katla(kucuk(ad)), ascii_katla(kucuk(es))
    if ad == es or kucuk(ad) == kucuk(es):
        return False                              # Sayı / sayı: harf_farki söyler
    if a == b:
        return True                               # gecti / geçti
    if cift_adlar(a, b):
        return False
    p, q = a.split("_"), b.split("_")
    ayri = [(x, z) for x, z in zip(p, q) if x != z]
    if len(p) == len(q) > 1 and len(ayri) == 1 and len(ayri[0][0]) == len(ayri[0][1]) < 5 \
            and sorted(ayri[0][0]) != sorted(ayri[0][1]):
        return False                              # toplam_kız / toplam_kaz
    uzaklik, kisa = mesafe(a, b), min(len(a), len(b))
    if uzaklik > 1:
        return kendi_sayar and uzaklik == 2 and kisa >= 8 and a.count("_") == b.count("_")
    if len(a) == len(b) and sorted(a) != sorted(b):
        return kendi_sayar and kisa >= 5          # toplan = toplam + x; kız / kaz, kızlar / kazlar ayrı olabilir
    if a.startswith(b) or b.startswith(a):
        return kendi_sayar and kisa >= 4          # puan / puanı, sayı / sayım: ekli hâli ayrı bir ad olabilir
    return kisa >= 4                              # bakye / bakiye, sokr / skor; kat / kart ayrı olabilir


class Sessiz:
    def __init__(self, den):
        self.den, self.b = den, den.b
        self.dugumler = list(_gez(den.agac))
        # dene: içindeki döngüyü hata bitirebilir (sayıya(girdi()) sayı olmayınca); komutlar da oradan çağrılabilir.
        deneler = [d for d in self.dugumler if d.tur == "Dene"]
        self.denenen = {id(x) for d in deneler for x in _gez(d.govde)} | (
            {id(x) for f in self.dugumler if f.tur == "Islev" for x in _gez(f)} if deneler else set())

    def bak(self):
        for d in self.dugumler:
            if d.tur == "Govde":
                self.hic_calismayan(d)
            elif d.tur == "Iken":
                self.bitmeyen_dongu(d)
            elif d.tur == "Eger":
                self.sirasi_gelmeyen(d)
            elif d.tur == "Islev":
                self.durmayan_komut(d)
            elif d.tur == "Cagri":
                self.ters_aralik(d)
            elif d.tur in ("Her", "EkranHer"):
                self.sifirdan_sira(d)
        self.donduran_dongu()
        self.adi_yanlis_deger()
        self.tirnakta_kalan_hesap()

    # ------------------------------------------------------------------ hiç kullanılmayan, adı yanlış yazılmış değer
    def okunanlar(self):
        """Değer verilen yerler dışında geçen bütün adlar (yazıların içindeki {ad}'lar da)."""
        hedefler = {id(d.hedef) for d in self.dugumler if d.tur == "Atama"}
        return {d.ad for d in self.dugumler if d.tur == "Ad" and id(d) not in hedefler}

    def kitaplik_gibi(self) -> bool:
        """En üstte yalnızca tanım ve değer varsa dosyayı başka bir program kullanıyordur: değerler orada okunur."""
        return all(d.tur in ("Atama", "Hesapla", "Islev", "TurTanim", "OgeTanim", "Stil", "Test", "Kullan", "KullanAlan")
                   for d in self.den.agac.deyimler)

    def adi_yanlis_deger(self):
        """bakiye = 100, bakye = bakiye - 30, yazdır bakiye: yeni değer hiçbir yerde okunmuyor."""
        if self.kitaplik_gibi():
            return
        okunan = self.okunanlar()
        # (değer, içinde olduğu komut); komutun kendi değerleri yalnızca o komutta görünür
        yerler = [(d, None) for d in self.dugumler if d.tur == "Atama"]
        komutlar = [f for f in self.dugumler if f.tur == "Islev"]
        icte = {id(x): f for f in komutlar for x in _gez(f) if x.tur == "Atama"}
        yerler = [(d, icte.get(id(d))) for d, _f in yerler if d.hedef.tur == "Ad"]
        soylenen = set()
        for d, f in yerler:
            ad = d.hedef.ad
            if ad in okunan | soylenen or ad in self.b.baglar or d.alan.get("sabit") or ad.startswith("_") \
                    or ad in self.b.sabitler:
                continue
            gorunen = {x.hedef.ad for x, g in yerler if g is None or g is f} | (
                {g.ad for g in f.girdiler} if f is not None else set())
            sagdaki = {x.ad for x in _gez(d.deger) if x.tur == "Ad"}
            aday = [e for e in sorted(gorunen & okunan) if yanlis_yazilmis_mi(ad, e, e in sagdaki)]
            if len(aday) > 1:
                aday = [e for e in aday if e in sagdaki] or aday
            if len(aday) == 1 and not any(t.kod == "TYD0919" and t.satir == d.ilk().satir for t in self.den.t):
                soylenen.add(ad)
                self.den.tesh("TYD0970", d.hedef, (), [(_yer(d.hedef), aday[0], f"\"{aday[0]}\" yaz")], ad=ad, es=aday[0])

    def tirnakta_kalan_hesap(self):
        """en = 3, boy = 4, yazdır "Alan: en * boy": en ile boy başka hiçbir yerde kullanılmıyor, hesap tırnakta kalmış."""
        kendi = {id(x) for d in self.dugumler if d.tur == "Atama" and d.hedef.tur == "Ad"
                 for x in _gez(d) if x.tur == "Ad" and x.ad == d.hedef.ad}          # puan = puan + 1: puan görülmüyor
        okunan, atamalar = {d.ad for d in self.dugumler if d.tur == "Ad" and id(d) not in kendi}, self.den.atamalari()

        def bos_sayi(ad):
            return ad not in okunan and bool(atamalar.get(ad)) and all(v is not None and _sayi(v) is not None for v in atamalar[ad])

        def bos_deger(ad):
            return ad not in okunan and bool(atamalar.get(ad)) and ad not in self.b.baglar
        for d in self.dugumler:
            pencerede = d.tur == "Oge" and d.ad == "yazı" and d.deger is not None
            if d.tur != "Yazdir" and not pencerede:
                continue
            for x in [d.deger] if pencerede else d.degerler:
                m = re.fullmatch(r"(?:(.*?[:=])\s*)?([^\W\d]\w*)", x.deger) if x.tur == "Yazi" else None
                if m and bos_deger(m[2]):
                    dogru = (f'"{m[1]} " + {m[2]}' if pencerede else f'"{m[1]}", {m[2]}') if m[1] else m[2]
                    self.den.tesh("TYD0972", x, (), [(_yer(x), dogru, f"Şöyle yaz: {dogru}")], ad=m[2],
                                  dogru=("yazı " if pencerede else "yazdır ") + dogru)
                    continue
                if pencerede:
                    continue
                m = re.fullmatch(r"(.*?)(\w+(?: ?[-+*/] ?\w+)+)", x.deger) if x.tur == "Yazi" else None
                adlar = [a for a in re.findall(r"\w+", m[2]) if not a.isdigit()] if m else []
                if not adlar or not all(map(bos_sayi, adlar)) or m[1] and not re.search(r"[:=]\s*$", m[1]):
                    continue
                once = f'"{m[1].rstrip()}", ' if m[1].strip() else ""
                self.den.tesh("TYD0971", x, (), [(_yer(x), once + m[2], f"Şöyle yaz: {once}{m[2]}")], hesap=m[2],
                              dogru=f"yazdır {once}{m[2]}")

    def hazir_mi(self, d, ad) -> bool:
        """Hazır komut mu (programda aynı adla başka bir şey yok)?"""
        return d.tur == "Cagri" and d.hedef.tur == "Ad" and d.hedef.ad == ad and ad not in self.b.islevler \
            and ad not in self.b.program_degerleri

    # ------------------------------------------------------------------ hiç çalışmayan satır
    def hic_calismayan(self, govde):
        for once, sonra in zip(govde.deyimler, govde.deyimler[1:]):
            if once.tur in ("Dondur", "Dur", "Sonraki"):
                ad, ne = {"Dondur": ("ver", "komutu bitirir"), "Dur": ("dur", "döngüden çıkarır"),
                          "Sonraki": ("sonraki", "döngünün başına döndürür")}[once.tur]
                self.den.tesh("TYD0921", sonra, ad=ad, ne=ne, satir=once.ilk().satir)
                return

    # ------------------------------------------------------------------ bitmeyen döngü
    def bitmeyen_dongu(self, d):
        kosul = list(_gez(d.kosul))
        if id(d) in self.denenen or any(x.tur in ("Cagri", "Uye", "Hata") for x in kosul):
            return
        adlar = list(dict.fromkeys(x.ad for x in kosul if x.tur == "Ad"))
        govde = list(_gez(d.govde))
        # Kendi komutları ve kitaplıklar değeri değiştirebilir ya da programı bitirebilir.
        for x in govde:
            if x.tur in ("Dur", "Dondur", "Hata") or x.tur == "Cagri" and (
                    x.hedef.tur != "Ad" or x.hedef.ad in self.b.islevler or x.hedef.ad == "hata_ver"):
                return
        if any(a in self.b.hesaplananlar for a in adlar):
            return
        atamalar = [x for x in govde if x.tur == "Atama" and x.hedef.tur == "Ad" and x.hedef.ad in adlar]
        if any(x.tur in ("Her", "EkranHer") and x.degisken in adlar for x in govde):
            return
        k = d.kosul
        while k.tur == "Paren":
            k = k.ic
        n = _sayi(k.sag) if k.tur == "Ikili" and k.sol.tur == "Ad" else None
        yon = "-" if n is not None and k.op in (">", ">=") else "+"
        if not adlar:
            if d.kosul.tur == "Sabit" and d.kosul.deger is True:
                self.den.tesh("TYD0922", d.kosul, ["Döngüden çıkmak istediğin yere dur yaz."],
                              neden="koşulu hep doğru")
        elif not atamalar:
            ad = adlar[0]
            care = f"Döngünün sonuna şöyle bir satır ekle: {ad} = {ad} {yon} 1" if n is not None else \
                f"Döngünün içinde \"{ad}\" değerini değiştir ya da istediğin yerde dur yaz."
            self.den.tesh("TYD0922", d.kosul, [care], neden=f"\"{ad}\" döngünün içinde hiç değişmiyor")
        elif n is not None and k.op in _TERS and len(atamalar) == 1:
            a = atamalar[0].deger                     # i > 0 iken: i = i + 1
            adim = _sayi(a.sag) if a.tur == "Ikili" and a.op in ("+", "-") and a.sol.tur == "Ad" \
                and a.sol.ad == k.sol.ad else None
            if adim and (a.op == "+") == (adim > 0) and k.op in (">", ">=") \
                    or adim and (a.op == "+") != (adim > 0) and k.op in ("<", "<="):
                ad = k.sol.ad
                buyuyor = k.op in (">", ">=")
                yeni = f"{ad} = {ad} {'-' if buyuyor else '+'} {_yaz(a.sag).lstrip('-')}"
                self.den.tesh("TYD0922", d.kosul, [f"Belki şöyle olmalı: {yeni}"],
                              neden=f"\"{ad}\" hep {'büyüyor' if buyuyor else 'küçülüyor'}, koşul hep doğru kalıyor")

    # ------------------------------------------------------------------ sırası gelmeyen koşul
    def sirasi_gelmeyen(self, d):
        """puan > 50 üstteyse alttaki puan > 80'e hiç sıra gelmez."""
        ustler = []
        for kosul, _govde in d.kollar:
            if kosul is None:
                return
            k = kosul
            while k.tur == "Paren":
                k = k.ic
            n = _sayi(k.sag) if k.tur == "Ikili" and k.op in ("<", ">", "<=", ">=", "=") else None
            if n is None or k.sol.tur != "Ad" or k.sol.ad in self.b.hesaplananlar:
                continue
            for ad, op, m, ust in ustler:
                if ad == k.sol.ad and self.kapsar(op, m, k.op, n):
                    care = "" if op == "=" else (" Sayısı büyük olan koşulu üste yaz." if op in (">", ">=")
                                                 else " Sayısı küçük olan koşulu üste yaz.")
                    self.den.tesh("TYD0923", kosul, alt=_yaz(kosul), ust=_yaz(ust), satir=ust.ilk().satir, care=care)
                    return
            ustler.append((k.sol.ad, k.op, n, kosul))

    @staticmethod
    def kapsar(op, m, op2, n) -> bool:
        """x op2 n doğruysa x op m de hep doğru mu?"""
        if op == "=":
            return op2 == "=" and n == m
        if op in (">", ">="):
            return op2 in (">", ">=", "=") and (n > m or n == m and (op == ">=" or op2 == ">"))
        return op2 in ("<", "<=", "=") and (n < m or n == m and (op == "<=" or op2 == "<"))

    # ------------------------------------------------------------------ kendini durmadan çağıran komut
    def durmayan_komut(self, f):
        if self.b.islevler.get(f.ad) is not f:
            return
        for d in f.govde.deyimler:
            if d.tur not in ("IfadeDeyim", "Atama", "Yazdir", "Dondur"):
                return                                # eğer, döngü, dene: belki orada duruyor
            for x in _gez(d):
                if x.tur == "Ikili" and x.op in ("ve", "veya"):
                    return                            # n = 0 veya f(n - 1): ikinci yana bakılmayabilir
                if x.tur == "Cagri" and x.hedef.tur == "Ad" and x.hedef.ad == f.ad:
                    ad = f.girdiler[0].ad if f.girdiler else None
                    self.den.tesh("TYD0924", x, [f"Komutun başına duracağı yeri yaz, ör. eğer {ad} = 0: altına ver 0"
                                                 if ad else "Komutun başında bir koşulla ver yazıp onu durdur."],
                                  ad=f.ad)
                    return
            if d.tur == "Dondur":
                return

    # ------------------------------------------------------------------ aralık
    def ters_aralik(self, d):
        if self.hazir_mi(d, "aralık") and not d.adli and len(d.argumanlar) == 1:
            x = d.argumanlar[0]                       # aralık(1-10): 1'den 10'a değil, 1 - 10 = -9
            a, b = map(_sayi, (x.sol, x.sag)) if x.tur == "Ikili" and x.op == "-" else (None, None)
            if a is not None and b is not None and a - b < 1:
                yeni = f"aralık({_yaz(x.sol)}, {_yaz(x.sag)})"
                self.den.tesh("TYD0933", d, [f"{_yaz(x.sol)} ile {_yaz(x.sag)} arasını saymak için virgül koy: {yeni}"],
                              [(_yer(d), yeni, f"Şöyle yaz: {yeni}")], yazilan=_yaz(d))
            return
        if not self.hazir_mi(d, "aralık") or d.adli or len(d.argumanlar) != 2:
            return
        a, b = map(_sayi, d.argumanlar)
        if a is not None and b is not None and a > b:
            yeni = f"aralık({_yaz(d.argumanlar[0])}, {_yaz(d.argumanlar[1])}, adım: -1)"
            self.den.tesh("TYD0925", d, [f"Geriye saymak için şöyle yaz: {yeni}"],
                          [(_yer(d), yeni, f"Şöyle yaz: {yeni}")], yazilan=_yaz(d))

    # ------------------------------------------------------------------ pencereyi bekleten uzun döngü
    def kac_kez(self, d):
        """Döngünün yazılışından belli olan tur sayısı; belli değilse 1."""
        if d.tur == "Tekrar":
            return max(_sayi(d.sayi) or 1, 1)
        if d.tur == "Her" and self.hazir_mi(d.liste, "aralık") and not d.liste.adli:
            uclar = [_sayi(a) for a in d.liste.argumanlar]
            if None not in uclar and uclar:
                return max(uclar[-1] - (uclar[0] if len(uclar) == 2 else 1) + 1, 1)
        return 1

    def en_cok_tur(self, d):
        """İç içe döngülerle birlikte en içtekinin kaç kez çalıştığı. Yarıda kesilebilen döngü sayılmaz."""
        kez = self.kac_kez(d)
        if kez > 1 and any(x.tur in ("Dur", "Dondur") or self.hazir_mi(x, "hata_ver") for x in _gez(d.govde)):
            kez = 1
        return kez * max((self.en_cok_tur(c) for c in d.cocuklar if isinstance(c, Dugum)), default=1)

    def donduran_dongu(self):
        """Olayda ya da olayın çağırdığı komutta milyonlarca kez dönen döngü bitene kadar düğmeler ve ekran bekler."""
        sira = [x for d in self.den.agac.deyimler if d.tur in ("Pencere", "OgeTanim") for x in _gez(d)
                if x.tur in ("Olay", "Zamanlayici")] if self.b.pencereler else []
        gorulen = set()

        def bak_(d):
            if d.tur in ("Tekrar", "Her"):
                n = self.en_cok_tur(d)
                if n >= _UZUN:
                    self.den.tesh("TYD0932", d.sayi if d.tur == "Tekrar" else d.liste,
                                  ["Sayıyı küçült ya da işi parçalara böl: pencerenin içine her 0.1 saniyede: yaz, her "
                                   "seferinde işin birazını yap."], n=f"{n / 1_000_000:.4g} milyon")
                    return
            for c in d.cocuklar:
                if isinstance(c, Dugum):
                    bak_(c)
        while sira:
            d = sira.pop(0)
            if id(d) not in gorulen:
                gorulen.add(id(d))
                sira += [f for _c, f in self.den.cagrilan_komutlar(d)]
                bak_(d)

    def ilk_turda(self, d):
        """Döngünün ilk turunda çalışacağı kesin olan düğümler (eğer i > 0: ile korunan yerler dışarıda)."""
        if d.tur in ("Dene", "Iken", "Tekrar", "Her") or d.tur == "Ikili" and d.op in ("ve", "veya"):
            return
        yield d
        if d.tur in ("Eger", "EkranEger"):
            yield from self.ilk_turda(d.kollar[0][0])
            return
        for c in d.parcalar if d.tur == "Bicimli" else d.cocuklar:
            if isinstance(c, Dugum):
                yield from self.ilk_turda(c)
            if isinstance(c, Dugum) and any(x.tur in ("Dondur", "Dur", "Sonraki") for x in _gez(c)):
                return                                 # eğer i = 0: sonraki

    def sifirdan_sira(self, d):
        """aralık(0, uzunluk(l)) içindeki her i için: l.öğe(i)  (ilk öğe 1'dir)"""
        l = d.liste
        if not self.hazir_mi(l, "aralık") or l.adli or len(l.argumanlar) != 2 or _sayi(l.argumanlar[0]) != 0:
            return
        for x in self.ilk_turda(d.govde) if id(d) not in self.denenen else ():
            if x.tur == "Cagri" and id(x) in self.den.listeden \
                    and x.argumanlar[0].tur == "Ad" and x.argumanlar[0].ad == d.degisken:
                son = l.argumanlar[1]
                if son.tur == "Ikili" and son.op == "-" and _sayi(son.sag) == 1:
                    son = son.sol                     # aralık(0, uzunluk(l) - 1)  →  aralık(1, uzunluk(l))
                nesne = x.hedef.nesne if x.hedef.tur == "Uye" else None
                if son.tur == "Sayi" and nesne is not None and nesne.tur == "Ad":
                    yeni = f"aralık(1, uzunluk({nesne.ad}))"          # aralık(0, 2): 1'den 2'ye saymak son öğeyi atlardı
                else:
                    yeni = f"aralık(1, {_yaz(son)})"
                self.den.tesh("TYD0926", l, [f"Şöyle yaz: {yeni}"], [(_yer(l), yeni, f"Şöyle yaz: {yeni}")],
                              ad=d.degisken, yontem=_yaz(x))
                return


def bak(den):
    Sessiz(den).bak()
