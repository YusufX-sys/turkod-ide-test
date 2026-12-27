"""TYD çözümleyicisi: belirteçlerden kayıpsız ağaç.

Elle yazılmış özyinelemeli iniş; ifadeler Pratt yöntemiyle. Bir deyimde hata
olursa o deyimin belirteçleri (ve varsa bloğu) bir `Hata` düğümüne alınır,
teşhis yazılır ve sonraki satırdan devam edilir: tek seferde birçok hata
bildirilir, çözümleyici hiçbir girdide çökmez ve hiçbir karakteri kaybetmez.
"""
from typing import List, Optional, Tuple

from .agac import Dugum
from .sozcuk import (AD, ANAHTAR, CIKINTI, GIRINTI, HATA, ISARET, SATIR, SAYI, SON, YAZI,
                     Belirtec, belirtecle)
from .teshis import Teshis, ileti

_KARSILASTIRMA = ("=", "<>", "<", ">", "<=", ">=", "==", "!=")
_ONCELIK = {"veya": 1, "ve": 2, "+": 5, "-": 5, "*": 6, "/": 6, "%": 6}
for _k in _KARSILASTIRMA:
    _ONCELIK[_k] = 4


class _Kurtar(Exception):
    pass


_AZAMI_DERINLIK = 100


def _tanim(b: Belirtec) -> str:
    if b.tur == SATIR:
        return "satır sonu"
    if b.tur == SON:
        return "dosya sonu"
    if b.tur in (GIRINTI, CIKINTI):
        return "girinti"
    return b.metin


def _yazi_coz(metin: str) -> str:
    ic = metin[1:-1] if len(metin) >= 2 and metin[-1] == metin[0] else metin[1:]
    sonuc, i = [], 0
    while i < len(ic):
        c = ic[i]
        if c == "\\" and i + 1 < len(ic):
            sonuc.append({"n": "\n", "t": "\t", "\"": "\"", "'": "'", "\\": "\\"}.get(
                ic[i + 1], "\\" + ic[i + 1]))
            i += 2
            continue
        sonuc.append(c)
        i += 1
    return "".join(sonuc)


def _sayi_coz(metin: str):
    m = metin.replace("_", "")
    try:
        return int(m) if "." not in m else float(m)
    except ValueError:
        return 0


class Cozumleyici:
    def __init__(self, belirtecler: List[Belirtec], teshisler: List[Teshis]):
        self.b = belirtecler
        self.i = 0
        self.teshisler = teshisler
        self.derinlik = 0
        self.derin_bildirildi = False
        self.oge_ici = 0                     # ekran öğesinin bloğunda mıyız (düğme "..." :)
        self.test_ici = False                # doğrula yalnızca test bloğunda anahtar sözcük

    def _dal(self):
        """İç içe düzey sayacı: çok derin kodda Python'un yığını taşmadan
        anlaşılır bir teşhisle durulur."""
        self.derinlik += 1
        if self.derinlik > _AZAMI_DERINLIK:
            if not self.derin_bildirildi:
                self.derin_bildirildi = True
                self.tesh("TYD0112", self.b_aralik(self.simdi))
            raise _Kurtar()

    # ----------------------------------------------------------- yardımcılar
    @property
    def simdi(self) -> Belirtec:
        return self.b[self.i]

    def bak(self, n=1) -> Belirtec:
        return self.b[min(self.i + n, len(self.b) - 1)]

    def anahtar_mi(self, kelime, b=None) -> bool:
        b = b or self.simdi
        return b.tur == ANAHTAR and b.deger == kelime

    def isaret_mi(self, isaret, b=None) -> bool:
        b = b or self.simdi
        return b.tur == ISARET and b.metin == isaret

    def al(self) -> Belirtec:
        b = self.simdi
        if b.tur != SON:
            self.i += 1
        return b

    def tesh(self, kod, aralik, **d):
        s, c, bs, bc = aralik
        self.teshisler.append(Teshis(kod, s, c, bs, bc, ileti(kod, **d)))

    def b_aralik(self, b: Belirtec):
        bs, bc = b.bitis
        return (b.satir, b.sutun, bs, max(bc, b.sutun + 1))

    def bekle_isaret(self, isaret, beklenen=None) -> Belirtec:
        if self.isaret_mi(isaret):
            return self.al()
        if isaret == ":":
            j = self.i
            while self.b[j].tur not in (SATIR, SON):
                j += 1
            if j > self.i and self.isaret_mi(":", self.b[j - 1]):   # : yerinde, arada fazlalık var
                self.tesh("TYD0139", self.b_aralik(self.simdi), bulunan=_tanim(self.simdi))
            else:
                self.tesh("TYD0107", self.b_aralik(self.simdi))
        else:
            self.tesh("TYD0100", self.b_aralik(self.simdi),
                      beklenen=beklenen or f"\"{isaret}\"", bulunan=_tanim(self.simdi))
        raise _Kurtar()

    def _blok_basi(self):
        """Bloğu eksik olan satırın son belirteci (altına satır yazılacak yer)."""
        j = self.i
        while j > 0 and (self.b[j].tur in (SATIR, SON, GIRINTI, CIKINTI) or j == self.i):
            j -= 1
        return self.b_aralik(self.b[j])

    def bekle_anahtar(self, kelime) -> Belirtec:
        if self.anahtar_mi(kelime):
            return self.al()
        self.tesh("TYD0100", self.b_aralik(self.simdi),
                  beklenen=f"\"{kelime}\"", bulunan=_tanim(self.simdi))
        raise _Kurtar()

    def bekle_ad(self) -> Belirtec:
        if self.simdi.tur == AD:
            return self.al()
        self.tesh("TYD0100", self.b_aralik(self.simdi), beklenen="bir ad",
                  bulunan=_tanim(self.simdi))
        raise _Kurtar()

    # ----------------------------------------------------------- program
    def program(self) -> Dugum:
        cocuklar, deyimler = [], []
        while self.simdi.tur != SON:
            if self.simdi.tur == CIKINTI:          # artık çıkıntı: yut
                cocuklar.append(self.al())
                continue
            d = self.deyim()
            cocuklar.append(d)
            deyimler.append(d)
        cocuklar.append(self.al())                 # SON
        return Dugum("Program", cocuklar, deyimler=deyimler)

    def deyim(self) -> Dugum:
        bas = self.i
        if self.simdi.tur == GIRINTI:
            self.tesh("TYD0109", self.b_aralik(self.bak()))
            return self._hata_blok(bas)
        try:
            return self._deyim()
        except _Kurtar:
            return self._hata_satir(bas)

    def _hata_satir(self, bas) -> Dugum:
        # Hatanın olduğu satırın sonuna kadar (ve hemen ardındaki blok) Hata düğümüne.
        self.i = max(self.i, bas)
        while self.simdi.tur not in (SATIR, SON):
            self.i += 1
        if self.simdi.tur == SATIR:
            self.i += 1
        if self.simdi.tur == GIRINTI:
            return self._hata_blok(bas)
        if self.i == bas:                         # ilerleme güvencesi
            self.al()
        return Dugum("Hata", self.b[bas:self.i])

    def _hata_blok(self, bas) -> Dugum:
        derinlik = 0
        while self.simdi.tur != SON:
            t = self.al()
            if t.tur == GIRINTI:
                derinlik += 1
            elif t.tur == CIKINTI:
                derinlik -= 1
                if derinlik <= 0:
                    break
        return Dugum("Hata", self.b[bas:self.i])

    def satir_sonu(self, cocuklar):
        if self.simdi.tur == SATIR:
            cocuklar.append(self.al())
            return
        if self.simdi.tur == SON:
            return
        self.tesh("TYD0100", self.b_aralik(self.simdi), beklenen="satır sonu",
                  bulunan=_tanim(self.simdi))
        raise _Kurtar()

    def _deyim(self) -> Dugum:
        b = self.simdi
        if b.tur == ANAHTAR:
            k = b.deger
            if self.isaret_mi("=", self.bak()) and k not in ("doğru", "yanlış", "yok"):
                self.tesh("TYD0202", self.b_aralik(b), ad=b.metin)   # pencere = 1
                raise _Kurtar()
            if k == "eğer":
                return self.eger()
            if k == "komut":
                return self.islev()
            if k == "hesapla":
                c = [self.al()]
                ad = self.bekle_ad()
                c += [ad, self.bekle_isaret("=")]
                deger = self.ifade()
                c.append(deger)
                self.satir_sonu(c)
                return Dugum("Hesapla", c, ad=ad.metin, ad_b=ad, deger=deger)
            if k == "yazdır":
                c = [self.al()]
                degerler = []
                if self.simdi.tur not in (SATIR, SON):
                    degerler.append(self.ifade())
                    c.append(degerler[-1])
                    while self.isaret_mi(","):
                        c.append(self.al())
                        degerler.append(self.ifade())
                        c.append(degerler[-1])
                self.satir_sonu(c)
                return Dugum("Yazdir", c, degerler=degerler)
            if k == "ver":
                c = [self.al()]
                deger = None
                if self.simdi.tur not in (SATIR, SON):
                    deger = self.ifade()
                    c.append(deger)
                self.satir_sonu(c)
                return Dugum("Dondur", c, deger=deger)
            if k in ("dur", "sonraki"):
                c = [self.al()]
                self.satir_sonu(c)
                return Dugum("Dur" if k == "dur" else "Sonraki", c)
            if k == "kullan":
                # kullan "dosya.tyd" | kullan python "modül" | kullan <alan>  [olarak ad]
                c = [self.al()]
                dosya = python = alan = None
                if self.simdi.tur == YAZI:
                    b = self.al()
                    c.append(b)
                    dosya = _yazi_coz(b.metin)
                elif self.simdi.tur == AD and self.simdi.metin == "python" \
                        and self.bak().tur == YAZI:
                    c.append(self.al())
                    b = self.al()
                    c.append(b)
                    python = _yazi_coz(b.metin)
                elif self.simdi.tur == AD:
                    b = self.al()
                    c.append(b)
                    alan = b.metin
                else:
                    self.tesh("TYD0100", self.b_aralik(self.simdi),
                              beklenen="tırnak içinde bir dosya adı ya da bir alan adı",
                              bulunan=_tanim(self.simdi))
                    raise _Kurtar()
                takma = None
                if self.anahtar_mi("olarak"):
                    c.append(self.al())
                    t = self.bekle_ad()
                    c.append(t)
                    takma = t.metin
                self.satir_sonu(c)
                if dosya is not None:
                    return Dugum("Kullan", c, dosya=dosya, takma=takma)
                return Dugum("KullanAlan", c, alan_adi=alan, python=python, takma=takma,
                             ad_b=c[-1] if takma else b)
            if k == "değilse":
                self.tesh("TYD0100", self.b_aralik(b), beklenen="önce bir \"eğer\"",
                          bulunan="değilse")
                raise _Kurtar()
            if k == "pencere":
                return self.pencere()
            if k == "öğe":
                return self.oge_tanimi()
            if k == "stil":
                return self.stil()
            if k == "tema":
                c = [self.al()]
                ad = self.bekle_ad()
                c.append(ad)
                ayarlar = self.ile_ayarlar(c)
                self.satir_sonu(c)
                return Dugum("Tema", c, ad=ad.metin, ad_b=ad, ayarlar=ayarlar)

        # her 1 saniyede: / 3 saniye sonra: yalnızca pencerede olur; burada da çözülür ki denetçi
        # "pencerenin içine yaz" desin.
        if self.zamanlayici_mi():
            return self.zamanlayici()

        # tür Ad:  /  dene:   (bağlama bağlı sözcükler: yalnızca satır başında, bu biçimde)
        if b.tur == AD and b.metin == "tür" and self.bak().tur == AD and self.isaret_mi(":", self.bak(2)):
            return self.tur_tanimi()
        if b.tur == AD and b.metin == "dene" and self.isaret_mi(":", self.bak()):
            return self.dene()
        if b.tur == AD and b.metin == "test" and (
                (self.bak().tur == YAZI and self.isaret_mi(":", self.bak(2))) or self.isaret_mi(":", self.bak())):
            return self.test_blogu()
        if b.tur == AD and b.metin == "doğrula" and self.test_ici and self.bak().tur not in (SATIR, SON) \
                and not self.isaret_mi("=", self.bak()):
            c = [self.al()]
            kosul = self.ifade()
            c.append(kosul)
            self.satir_sonu(c)
            return Dugum("Dogrula", c, kosul=kosul)
        if b.tur == ANAHTAR and b.deger == "olmazsa":
            self.tesh("TYD0119", self.b_aralik(b))
            raise _Kurtar()

        # sabit AD = ifade   (bağlama bağlı sözcük: yalnızca satır başında, bu biçimde)
        if b.tur == AD and b.metin == "sabit" and self.bak().tur == AD and self.isaret_mi("=", self.bak(2)):
            c = [self.al()]
            hedef = self.temel()
            c += [hedef, self.al()]
            deger = self.ifade()
            c.append(deger)
            self._ondalik_virgul(deger)
            self.satir_sonu(c)
            return Dugum("Atama", c, hedef=hedef, deger=deger, sabit=True)

        # Atama: "hedef = ifade" (hedef bir ad ya da a.b)
        if b.tur == AD:
            kayit_i, kayit_t = self.i, len(self.teshisler)
            try:
                hedef = self.son_ek(self.temel())
            except _Kurtar:
                hedef = None
            if hedef is not None and self.isaret_mi("="):
                c = [hedef, self.al()]
                if hedef.tur not in ("Ad", "Uye"):
                    self.tesh("TYD0111", hedef.aralik())
                deger = self.ifade()
                c.append(deger)
                self._ondalik_virgul(deger)
                self.satir_sonu(c)
                return Dugum("Atama", c, hedef=hedef, deger=deger)
            self.i = kayit_i
            del self.teshisler[kayit_t:]

        # İfadeyle başlayan deyimler
        ifade = self.ifade()
        c = [ifade]
        if self.anahtar_mi("kez"):
            c.append(self.al())
            c.append(self.bekle_anahtar("tekrarla"))
            c.append(self.bekle_isaret(":"))
            govde = self.govde(c)
            return Dugum("Tekrar", c, sayi=ifade, govde=govde)
        if self.anahtar_mi("içindeki"):
            c.append(self.al())
            c.append(self.bekle_anahtar("her"))
            ad = self.bekle_ad()
            c.append(ad)
            c.append(self.bekle_anahtar("için"))
            c.append(self.bekle_isaret(":"))
            govde = self.govde(c)
            return Dugum("Her", c, liste=ifade, degisken=ad.metin, degisken_b=ad, govde=govde)
        if self.anahtar_mi("iken"):
            c.append(self.al())
            c.append(self.bekle_isaret(":"))
            govde = self.govde(c)
            return Dugum("Iken", c, kosul=ifade, govde=govde)
        # "f(x) = 3" gibi: değer yalnızca bir ada verilir
        if ifade.tur == "Ikili" and ifade.op == "=" and not ifade.parenli \
                and ifade.sol.tur not in ("Ad", "Uye"):
            self.tesh("TYD0111", ifade.sol.aralik())
        self.satir_sonu(c)
        return Dugum("IfadeDeyim", c, ifade=ifade)

    def _ondalik_virgul(self, deger) -> Optional[Dugum]:
        # x = 3,5  →  "3.5 yazın"
        if (deger.tur == "Sayi" and self.isaret_mi(",") and not self.simdi.on
                and self.bak().tur == SAYI and not self.bak().on):
            sayi = deger.ilk()
            self.tesh("TYD0007", (sayi.satir, sayi.sutun, self.bak().satir,
                                  self.bak().bitis[1]),
                      oneri=f"{sayi.metin}.{self.bak().metin}")
            raise _Kurtar()
        return None

    def govde(self, c) -> Dugum:
        self._dal()
        try:
            return self._govde(c)
        finally:
            self.derinlik -= 1

    def _govde(self, c) -> Dugum:
        gc, deyimler = [], []
        if self.simdi.tur == SATIR:
            gc.append(self.al())
        elif self.simdi.tur != SON:
            self.tesh("TYD0100", self.b_aralik(self.simdi), beklenen="satır sonu",
                      bulunan=_tanim(self.simdi))
            raise _Kurtar()
        if self.simdi.tur != GIRINTI:
            self.tesh("TYD0108", self._blok_basi())
            g = Dugum("Govde", gc, deyimler=deyimler)
            c.append(g)
            return g
        gc.append(self.al())
        while self.simdi.tur not in (CIKINTI, SON):
            d = self.deyim()
            gc.append(d)
            deyimler.append(d)
        if self.simdi.tur == CIKINTI:
            gc.append(self.al())
        g = Dugum("Govde", gc, deyimler=deyimler)
        c.append(g)
        return g

    def eger(self) -> Dugum:
        c = [self.al()]
        kollar: List[Tuple[Optional[Dugum], Dugum]] = []
        kosul = self.ifade()
        c += [kosul, self.bekle_isaret(":")]
        kollar.append((kosul, self.govde(c)))
        while self.anahtar_mi("değilse"):
            c.append(self.al())
            if self.anahtar_mi("eğer"):
                c.append(self.al())
                kosul = self.ifade()
                c += [kosul, self.bekle_isaret(":")]
                kollar.append((kosul, self.govde(c)))
                continue
            c.append(self.bekle_isaret(":"))
            kollar.append((None, self.govde(c)))
            break
        return Dugum("Eger", c, kollar=kollar)

    def test_blogu(self) -> Dugum:
        c = [self.al()]                              # test
        ad = None
        if self.simdi.tur == YAZI:
            ad = self.al()
            c.append(ad)
        else:
            self.tesh("TYD0134", self.b_aralik(c[0]))
        c.append(self.al())                          # :
        eski, self.test_ici = self.test_ici, True
        try:
            govde = self.govde(c)
        finally:
            self.test_ici = eski
        return Dugum("Test", c, ad=_yazi_coz(ad.metin) if ad else "test", govde=govde,
                     girdiler=[], donus=None)

    def tip_oku(self, gc):
        """Girdi / alan türü: sayı, liste(sayı), sözlük(yazı, sayı) ... (tip, tip_b, öğe türleri)."""
        t = self.bekle_ad()
        gc.append(t)
        ogeler = None
        if t.metin in ("liste", "sözlük") and self.isaret_mi("("):
            gc.append(self.al())
            ogeler = [self.bekle_ad()]
            gc.append(ogeler[0])
            if t.metin == "sözlük":
                gc.append(self.bekle_isaret(","))
                ogeler.append(self.bekle_ad())
                gc.append(ogeler[1])
            gc.append(self.bekle_isaret(")"))
        return t.metin, t, ogeler

    def dene(self) -> Dugum:
        c = [self.al(), self.al()]                   # dene :
        govde = self.govde(c)
        if not self.anahtar_mi("olmazsa"):
            self.tesh("TYD0118", self.b_aralik(c[0]))
            return Dugum("Dene", c, govde=govde, hata_govde=Dugum("Govde", [], deyimler=[]))
        c.append(self.al())
        c.append(self.bekle_isaret(":"))
        hata_govde = self.govde(c)
        return Dugum("Dene", c, govde=govde, hata_govde=hata_govde)

    def tur_tanimi(self) -> Dugum:
        """tür Ad:  alan: tür [= varsayılan] ... komut ad(...): ..."""
        c = [self.al()]
        ad = self.al()
        c += [ad, self.al()]                         # ad :
        alanlar, komutlar = [], []
        gc = []
        if self.simdi.tur == SATIR:
            gc.append(self.al())
        if self.simdi.tur != GIRINTI:
            self.tesh("TYD0108", self._blok_basi())
            raise _Kurtar()
        gc.append(self.al())
        self._dal()
        try:
            while self.simdi.tur not in (CIKINTI, SON):
                bas = self.i
                try:
                    if self.anahtar_mi("komut"):
                        k = self.islev()
                        komutlar.append(k)
                        gc.append(k)
                        continue
                    if self.simdi.tur == AD and self.isaret_mi(":", self.bak()):
                        ac = [self.al(), self.al()]
                        _tm, t, ogeler = self.tip_oku(ac)
                        varsayilan = None
                        if self.isaret_mi("="):
                            ac.append(self.al())
                            varsayilan = self.ifade()
                            ac.append(varsayilan)
                        self.satir_sonu(ac)
                        a = Dugum("Alan", ac, ad=ac[0].metin, ad_b=ac[0], tip=t.metin, tip_b=t,
                                  varsayilan=varsayilan, ogeler=ogeler)
                        alanlar.append(a)
                        gc.append(a)
                        continue
                    if self.simdi.tur == ANAHTAR and self.isaret_mi(":", self.bak()):   # sonraki: Düğüm = yok
                        b = self.al()
                        self.tesh("TYD0189", self.b_aralik(b), ad=b.metin)
                        alanlar.append(Dugum("Alan", [b], ad=b.metin, ad_b=b, tip="herhangi", tip_b=b, ogeler=None,
                                             varsayilan=Dugum("Hata", [b])))
                        raise _Kurtar()
                    self.tesh("TYD0117", self.b_aralik(self.simdi))
                    # can, ad  /  can = 3: adları bilinsin ki her kullanıldıkları yerde ayrıca hata çıkmasın
                    while self.simdi.tur == AD:
                        b = self.al()
                        alanlar.append(Dugum("Alan", [b], ad=b.metin, ad_b=b, tip="herhangi", tip_b=b, ogeler=None,
                                             varsayilan=Dugum("Hata", [b]) if self.isaret_mi("=") else None))
                        if not self.isaret_mi(","):
                            break
                        self.al()
                    raise _Kurtar()
                except _Kurtar:
                    gc.append(self._hata_satir(bas))
        finally:
            self.derinlik -= 1
        if self.simdi.tur == CIKINTI:
            gc.append(self.al())
        g = Dugum("Govde", gc, deyimler=[])
        c.append(g)
        return Dugum("TurTanim", c, ad=ad.metin, ad_b=ad, alanlar=alanlar, komutlar=komutlar)

    def islev(self) -> Dugum:
        c = [self.al()]
        ad = self.bekle_ad()
        c += [ad, self.bekle_isaret("(")]
        girdiler = []
        if not self.isaret_mi(")"):
            while True:
                gc = [self.bekle_ad()]
                tur = None
                varsayilan = ogeler = None
                if self.isaret_mi(":"):
                    gc.append(self.al())
                    tur, _t, ogeler = self.tip_oku(gc)
                if self.isaret_mi("="):
                    gc.append(self.al())
                    varsayilan = self.ifade()
                    gc.append(varsayilan)
                g = Dugum("Girdi", gc, ad=gc[0].metin, ad_b=gc[0], tip=tur, varsayilan=varsayilan,
                          ogeler=ogeler)
                girdiler.append(g)
                c.append(g)
                if self.isaret_mi(","):
                    c.append(self.al())
                    continue
                break
        c.append(self.bekle_isaret(")", "\")\" ya da \",\""))
        donus = None                 # dönüş türü yazılmaz; dil kendisi çıkarır
        c.append(self.bekle_isaret(":"))
        govde = self.govde(c)
        return Dugum("Islev", c, ad=ad.metin, ad_b=ad, girdiler=girdiler, donus=donus,
                     govde=govde)

    # ----------------------------------------------------------- ekran
    def ile_mi(self) -> bool:
        return self.simdi.tur == AD and self.simdi.metin == "ile"

    def _ayar_sonu_mu(self, b) -> bool:
        return b.tur in (SATIR, SON) or (b.tur == ISARET and b.metin in (",", ":"))

    def ayar(self) -> Dugum:
        ad = self.al() if self.anahtar_mi("stil") else self.bekle_ad()
        c = [ad]
        deger, sabit = None, None
        if not self._ayar_sonu_mu(self.simdi):
            if self.simdi.tur == AD and self._ayar_sonu_mu(self.bak()):
                sabit = self.simdi.metin
            deger = self.ifade()
            c.append(deger)
            if ad.metin == "stil" and deger.tur == "Uye" and deger.nesne.tur == "Ad":
                sabit = f"{deger.nesne.ad}.{deger.ad}"      # kitaplıktaki stil: kit.başlık
        return Dugum("Ayar", c, ad=ad.metin, ad_b=ad, deger=deger, sabit=sabit)

    def ayar_listesi(self, c) -> List[Dugum]:
        ayarlar = [self.ayar()]
        c.append(ayarlar[-1])
        while self.isaret_mi(","):
            c.append(self.al())
            ayarlar.append(self.ayar())
            c.append(ayarlar[-1])
        return ayarlar

    def ile_ayarlar(self, c) -> List[Dugum]:
        if not self.ile_mi():
            return []
        c.append(self.al())
        return self.ayar_listesi(c)

    def stil(self) -> Dugum:
        c = [self.al()]
        ad = self.bekle_ad()
        c += [ad, self.bekle_isaret(":")]
        ayarlar: List[Dugum] = []

        def satir():
            sc = []
            ayarlar.extend(self.ayar_listesi(sc))
            self.satir_sonu(sc)
            return Dugum("AyarSatiri", sc)

        govde = self.ozel_govde(c, satir)
        return Dugum("Stil", c, ad=ad.metin, ad_b=ad, ayarlar=ayarlar, govde=govde)

    def girdiler(self, c) -> List[Dugum]:
        """( ad [: tür] [= varsayılan], ... ) — komut ve öğe tanımı için."""
        c.append(self.bekle_isaret("("))
        girdiler = []
        if not self.isaret_mi(")"):
            while True:
                gc = [self.bekle_ad()]
                tur = varsayilan = ogeler = None
                if self.isaret_mi(":"):
                    gc.append(self.al())
                    tur, _t, ogeler = self.tip_oku(gc)
                if self.isaret_mi("="):
                    gc.append(self.al())
                    varsayilan = self.ifade()
                    gc.append(varsayilan)
                g = Dugum("Girdi", gc, ad=gc[0].metin, ad_b=gc[0], tip=tur, varsayilan=varsayilan,
                          ogeler=ogeler)
                girdiler.append(g)
                c.append(g)
                if self.isaret_mi(","):
                    c.append(self.al())
                    continue
                break
        c.append(self.bekle_isaret(")", "\")\" ya da \",\""))
        return girdiler

    def oge_tanimi(self) -> Dugum:
        """öğe Ad(girdiler): ekran bloğu — kendi öğen."""
        c = [self.al()]
        ad = self.bekle_ad()
        c.append(ad)
        girdiler = self.girdiler(c)
        c.append(self.bekle_isaret(":"))
        govde = self.ozel_govde(c, self.ekran_deyim)
        return Dugum("OgeTanim", c, ad=ad.metin, ad_b=ad, girdiler=girdiler, donus=None,
                     govde=govde)

    def pencere(self) -> Dugum:
        c = [self.al()]
        baslik = None
        if not (self.ile_mi() or self.isaret_mi(":")):
            baslik = self.ifade()
            c.append(baslik)
        ayarlar = self.ile_ayarlar(c)
        c.append(self.bekle_isaret(":"))
        govde = self.ozel_govde(c, self.ekran_deyim)
        return Dugum("Pencere", c, baslik=baslik, ayarlar=ayarlar, govde=govde)

    def _ad_mi(self, b, metin) -> bool:
        return b.tur == AD and b.metin == metin

    def zamanlayici_mi(self) -> bool:
        """Satır bir zamanlayıcı mı: "her ..." ile başlıyor ya da "... saniye sonra:" ile bitiyor
        (yanlış yazılmış bir süre birimi de olsa: zamanlayıcı nasıl yazılır, söylenir)."""
        if self.anahtar_mi("her"):
            return True
        j = self.i + 1
        while self.b[j].tur not in (SATIR, SON) and j + 2 < len(self.b):
            if self._ad_mi(self.b[j], "sonra") and self.isaret_mi(":", self.b[j + 1]) \
                    and self.b[j + 2].tur in (SATIR, SON):
                once = self.b[j - 1]
                return once.tur == AD and (once.metin.startswith("saniye")
                                           or once.metin in ("sn", "salise", "dakika", "saat"))
            j += 1
        return False

    def zamanlayici(self) -> Dugum:
        """Pencerede zamanlayıcı: `her 1 saniyede:` (hep tekrarlar; `her saniyede:` 1 saniye,
        sonuna `bir` de yazılabilir) ya da `3 saniye sonra:` (bir kez çalışır). Süre saniyedir,
        kesirli olabilir; altındaki blok bir olay bloğu gibi çalışır."""
        c = []
        if self.anahtar_mi("her"):
            tekrar = True
            c.append(self.al())
            sure = None
            if not self._ad_mi(self.simdi, "saniyede"):
                sure = self.ifade()
                c.append(sure)
            if not self._ad_mi(self.simdi, "saniyede"):
                self.tesh("TYD0534", self.b_aralik(self.simdi))
                raise _Kurtar()
            c.append(self.al())
            if self._ad_mi(self.simdi, "bir") and self.isaret_mi(":", self.bak()):
                c.append(self.al())                    # her 2 saniyede bir:
        else:
            tekrar = False
            sure = self.ifade()
            c.append(sure)
            if not (self._ad_mi(self.simdi, "saniye") and self._ad_mi(self.bak(), "sonra")):
                self.tesh("TYD0534", self.b_aralik(self.simdi))
                raise _Kurtar()
            c += [self.al(), self.al()]
        c.append(self.bekle_isaret(":"))
        govde = self.govde(c)
        return Dugum("Zamanlayici", c, tekrar=tekrar, sure=sure, govde=govde, donus=None)

    def ozel_govde(self, c, deyim_fn) -> Dugum:
        """Girintili blok; her satırı `deyim_fn` çözer (hatada satır atlanır)."""
        self._dal()
        try:
            gc, deyimler = [], []
            if self.simdi.tur == SATIR:
                gc.append(self.al())
            elif self.simdi.tur != SON:
                self.tesh("TYD0100", self.b_aralik(self.simdi), beklenen="satır sonu",
                          bulunan=_tanim(self.simdi))
                raise _Kurtar()
            if self.simdi.tur != GIRINTI:
                self.tesh("TYD0108", self._blok_basi())
                g = Dugum("Govde", gc, deyimler=deyimler)
                c.append(g)
                return g
            gc.append(self.al())
            while self.simdi.tur not in (CIKINTI, SON):
                bas = self.i
                if self.simdi.tur == GIRINTI:
                    self.tesh("TYD0109", self.b_aralik(self.bak()))
                    d = self._hata_blok(bas)
                else:
                    try:
                        d = deyim_fn()
                    except _Kurtar:
                        d = self._hata_satir(bas)
                gc.append(d)
                deyimler.append(d)
            if self.simdi.tur == CIKINTI:
                gc.append(self.al())
            g = Dugum("Govde", gc, deyimler=deyimler)
            c.append(g)
            return g
        finally:
            self.derinlik -= 1

    def oge_basi_mi(self) -> bool:
        """Satır bir ekran öğesiyle mi başlıyor? tablo, menü, seçim gibi günlük sözcükler değer adı ya da
        kendi öğen de olabilir: `menü içindeki her y için:`, `menü.Kart("a")`, `tablo(3)` (öğe tablo(n):)."""
        from .arayuz_sozluk import OGELER, YAYGIN_OGELER
        b, n = self.simdi, self.bak()
        if b.tur != AD or b.metin not in OGELER or n.tur == ANAHTAR and n.deger in ("içindeki", "kez"):
            return False
        if b.metin not in YAYGIN_OGELER:
            return True
        if n.tur == ISARET and n.metin not in ("(", ":", "-"):
            return False
        if n.tur == ISARET and n.metin == "(" and any(
                self.anahtar_mi("öğe", x) and y.metin == b.metin for x, y in zip(self.b, self.b[1:])):
            return False
        j = self.i + 1
        while self.b[j].tur not in (SATIR, SON):
            if self.anahtar_mi("içindeki", self.b[j]) and self.anahtar_mi("her", self.b[j + 1]) \
                    or self.anahtar_mi("kez", self.b[j]) and self.anahtar_mi("tekrarla", self.b[j + 1]):
                return False
            j += 1
        return True

    def ekran_deyim(self) -> Dugum:
        from .arayuz_sozluk import OLAYLAR
        b = self.simdi
        if self.anahtar_mi("eğer"):
            c = [self.al()]
            kollar = []
            kosul = self.ifade()
            c += [kosul, self.bekle_isaret(":")]
            kollar.append((kosul, self.ozel_govde(c, self.ekran_deyim)))
            while self.anahtar_mi("değilse"):
                c.append(self.al())
                if self.anahtar_mi("eğer"):
                    c.append(self.al())
                    kosul = self.ifade()
                    c += [kosul, self.bekle_isaret(":")]
                    kollar.append((kosul, self.ozel_govde(c, self.ekran_deyim)))
                    continue
                c.append(self.bekle_isaret(":"))
                kollar.append((None, self.ozel_govde(c, self.ekran_deyim)))
                break
            return Dugum("EkranEger", c, kollar=kollar)
        if self.zamanlayici_mi():
            return self.zamanlayici()
        if b.tur == AD and b.metin in OLAYLAR and self.isaret_mi(":", self.bak()):
            c = [self.al(), self.al()]
            govde = self.govde(c)
            return Dugum("Olay", c, ad=b.metin, ad_b=b, govde=govde)
        if self.oge_basi_mi():
            return self.oge()
        if b.tur == AD and b.metin == "içerik" and self.bak().tur in (SATIR, SON):
            c = [self.al()]
            self.satir_sonu(c)
            return Dugum("Icerik", c)
        bas = self.i
        ifade = self.ifade()
        c = [ifade]
        if self.anahtar_mi("kez"):
            c.append(self.al())
            c.append(self.bekle_anahtar("tekrarla"))
            c.append(self.bekle_isaret(":"))
            govde = self.ozel_govde(c, self.ekran_deyim)
            return Dugum("EkranTekrar", c, sayi=ifade, govde=govde)
        if self.anahtar_mi("içindeki"):
            c.append(self.al())
            c.append(self.bekle_anahtar("her"))
            ad = self.bekle_ad()
            c.append(ad)
            c.append(self.bekle_anahtar("için"))
            c.append(self.bekle_isaret(":"))
            govde = self.ozel_govde(c, self.ekran_deyim)
            return Dugum("EkranHer", c, liste=ifade, degisken=ad.metin, degisken_b=ad,
                         govde=govde)
        if ifade.tur == "Cagri" and ifade.hedef.tur == "Uye" and ifade.hedef.nesne.tur == "Ad":
            # kitaplıktaki öğe: kit.Kart("Ece") (kullan "kit.tyd")
            govde = None
            if self.isaret_mi(":"):
                c.append(self.al())
                govde = self.ozel_govde(c, self.ekran_deyim)
            else:
                self.satir_sonu(c)
            return Dugum("OgeCagri", c, cagri=ifade, ad=f"{ifade.hedef.nesne.ad}.{ifade.hedef.ad}",
                         ad_b=ifade.hedef.ad_b, govde=govde)
        if ifade.tur == "Cagri" and ifade.hedef.tur == "Ad":   # kendi öğen: Kişi("Ece")
            govde = None
            if self.isaret_mi(":"):
                c.append(self.al())
                govde = self.ozel_govde(c, self.ekran_deyim)
            else:
                self.satir_sonu(c)
            return Dugum("OgeCagri", c, cagri=ifade, ad=ifade.hedef.ad, ad_b=ifade.hedef.b,
                         govde=govde)
        if ifade.tur == "Ad":                  # bilinmeyen öğe adı: denetçi öneri verir
            self.i = bas
            return self.oge()
        b = self.b[bas]
        if ifade.tur == "Ikili" and ifade.op == "=" and ifade.sol.tur in ("Ad", "Uye"):
            # puan = puan + 1: düğmenin içine doğrudan yazılmış
            satir = "".join(x.on + x.metin for x in self.b[bas:self.i]).strip()
            bs, bc = self.b[self.i - 1].bitis
            if any(x.metin == "girdi" and y.metin == "(" for x, y in zip(self.b[bas:self.i], self.b[bas + 1:self.i])):
                self.tesh("TYD0540", (b.satir, b.sutun, bs, bc), ornek=ifade.sol.ad)      # pencerede soru sorulmaz
                raise _Kurtar()
            self.tesh("TYD0525", (b.satir, b.sutun, bs, bc), satir=satir)
            onceki = self.teshisler[-2] if len(self.teshisler) > 1 else None
            if self.oge_ici and not (onceki and onceki.kod == "TYD0525" and onceki.satir == b.satir - 1):
                bosluk = " " * (b.sutun + 3)
                self.teshisler[-1].oneriler.append((
                    (b.satir, b.sutun, bs, bc), f"tıklanınca:\n{bosluk}{satir}", "\"tıklanınca:\" içine al"))
            raise _Kurtar()
        self.tesh("TYD0501", self.b_aralik(b))
        raise _Kurtar()

    def oge(self) -> Dugum:
        ad = self.al()
        c = [ad]
        deger = None
        if not (self.ile_mi() or self._ayar_sonu_mu(self.simdi)):
            deger = self.ifade()
            c.append(deger)
        ayarlar = self.ile_ayarlar(c)
        govde = None
        if self.isaret_mi(":"):
            c.append(self.al())
            self.oge_ici += 1
            try:
                govde = self.ozel_govde(c, self.ekran_deyim)
            finally:
                self.oge_ici -= 1
        else:
            self.satir_sonu(c)
        return Dugum("Oge", c, ad=ad.metin, ad_b=ad, deger=deger, ayarlar=ayarlar, govde=govde)

    # ----------------------------------------------------------- ifadeler
    def ifade(self, min_oncelik=0) -> Dugum:
        self._dal()
        try:
            return self._ifade(min_oncelik)
        finally:
            self.derinlik -= 1

    def _ifade(self, min_oncelik=0) -> Dugum:
        sol = self.on_ek()
        while True:
            b = self.simdi
            op = None
            if b.tur == ISARET and b.metin in _ONCELIK:
                op = b.metin
            elif b.tur == ANAHTAR and b.deger in ("ve", "veya"):
                op = b.deger
            if op is None:
                return sol
            onc = _ONCELIK[op]
            if onc <= min_oncelik:
                return sol
            opb = self.al()
            sag = self.ifade(onc)
            if op in ("ve", "veya"):
                diger = "veya" if op == "ve" else "ve"
                for yan in (sol, sag):
                    if yan.tur == "Ikili" and yan.op == diger and not yan.parenli:
                        self.tesh("TYD0106", self.b_aralik(opb))
            if op in _KARSILASTIRMA:
                if (self.simdi.tur == ISARET and self.simdi.metin in _KARSILASTIRMA):
                    self.tesh("TYD0105", self.b_aralik(self.simdi))
                    raise _Kurtar()
                op = {"==": "=", "!=": "<>"}.get(op, op)
            sol = Dugum("Ikili", [sol, opb, sag], op=op, sol=sol, sag=sag, parenli=False)

    def on_ek(self) -> Dugum:
        b = self.simdi
        if b.tur == ISARET and b.metin == "-":
            opb = self.al()
            ic = self.ifade(6)
            return self.son_ek(Dugum("Tekli", [opb, ic], op="-", ic=ic))
        if self.anahtar_mi("değil"):
            opb = self.al()
            ic = self.ifade(3)
            return Dugum("Tekli", [opb, ic], op="değil", ic=ic)
        return self.son_ek(self.temel())

    def temel(self) -> Dugum:
        b = self.simdi
        if b.tur == SAYI:
            self.al()
            return Dugum("Sayi", [b], deger=_sayi_coz(b.metin))
        if b.tur == YAZI:
            self.al()
            parcalar = self.bicimli(b)
            if parcalar is not None and any(isinstance(p, Dugum) for p in parcalar):
                return Dugum("Bicimli", [b], parcalar=parcalar)
            if parcalar is not None:                 # yalnızca {{ / }}: düz yazı
                return Dugum("Yazi", [b], deger="".join(parcalar))
            return Dugum("Yazi", [b], deger=_yazi_coz(b.metin))
        if b.tur == AD and b.metin == "sözlük" and self.isaret_mi("(", self.bak()) \
                and self.bak().satir == b.satir:
            return self.sozluk()
        if b.tur == AD:
            self.al()
            return Dugum("Ad", [b], ad=b.metin, b=b)
        if b.tur == ANAHTAR and b.deger in ("doğru", "yanlış", "yok"):
            self.al()
            return Dugum("Sabit", [b], deger={"doğru": True, "yanlış": False, "yok": None}[b.deger])
        if b.tur == ISARET and b.metin == "(":
            ac = self.al()
            ic = self.ifade()
            if not self.isaret_mi(")"):
                self.tesh("TYD0104", self.b_aralik(ac))
                raise _Kurtar()
            kapa = self.al()
            if ic.tur == "Ikili":
                ic.alan["parenli"] = True
            return Dugum("Paren", [ac, ic, kapa], ic=ic)
        if b.tur == ANAHTAR:
            self.tesh("TYD0202", self.b_aralik(b), ad=b.metin)
            raise _Kurtar()
        if b.tur == HATA:
            raise _Kurtar()                        # sözcük çözümleyici zaten bildirdi
        self.tesh("TYD0100", self.b_aralik(b), beklenen="bir değer", bulunan=_tanim(b))
        raise _Kurtar()

    def sozluk(self) -> Dugum:
        """sözlük("Ece": 90, "Ali": 75)"""
        c = [self.al()]
        ac = self.al()
        c.append(ac)
        ciftler = []
        if not self.isaret_mi(")"):
            while True:
                k = self.ifade()
                c.append(k)
                if not self.isaret_mi(":"):
                    self.tesh("TYD0116", k.aralik())
                    raise _Kurtar()
                c.append(self.al())
                v = self.ifade()
                c.append(v)
                ciftler.append((k, v))
                if self.isaret_mi(","):
                    c.append(self.al())
                    continue
                break
        if not self.isaret_mi(")"):
            self.tesh("TYD0104", self.b_aralik(ac))
            raise _Kurtar()
        c.append(self.al())
        return Dugum("Sozluk", c, ciftler=ciftler)

    def bicimli(self, b: Belirtec):
        """"Merhaba {ad}": değerli yazı ise [yazı | ifade düğümü] parçaları, değilse None.
        {{ ve }} süslü parantezin kendisidir. İfadenin belirteçleri yazının içindeki yerine
        kaydırılır: teşhisler doğru sütunu gösterir."""
        ham = b.metin
        if "{" not in ham and "}" not in ham:
            return None
        bas = 1
        son = len(ham) - 1 if len(ham) >= 2 and ham[-1] == ham[0] else len(ham)
        parcalar, yazi, i = [], [], bas
        while i < son:
            ch = ham[i]
            if ch == "\\" and i + 1 < son:
                yazi.append(_yazi_coz('"' + ham[i:i + 2] + '"'))
                i += 2
                continue
            if ham.startswith("{{", i) or ham.startswith("}}", i):
                yazi.append(ch)
                i += 2
                continue
            if ch == "{":
                j = i + 1
                tirnak = None
                while j < son and (ham[j] != "}" or tirnak):
                    if ham[j] in "\"'" and (tirnak is None or tirnak == ham[j]):
                        tirnak = None if tirnak else ham[j]
                    j += 1
                if j >= son:
                    self.tesh("TYD0114", (b.satir, b.sutun + i, b.satir, b.sutun + i + 1))
                    raise _Kurtar()
                metin = ham[i + 1:j]
                if not metin.strip():
                    self.tesh("TYD0115", (b.satir, b.sutun + i, b.satir, b.sutun + j + 1))
                    raise _Kurtar()
                i += len(metin) - len(metin.lstrip())          # "{ ad }": baştaki boşluk girinti sanılmasın
                metin = metin.strip()
                if yazi:
                    parcalar.append("".join(yazi))
                    yazi = []
                parcalar.append(self._ic_ifade(metin, b.satir, b.sutun + i + 1))
                i = j + 1
                continue
            yazi.append(ch)
            i += 1
        if yazi:
            parcalar.append("".join(yazi))
        return parcalar

    def _ic_ifade(self, metin, satir, sutun) -> Dugum:
        belirtecler, teshisler = belirtecle(metin)
        for t in belirtecler:
            if t.satir == 1:
                t.sutun += sutun - 1
            t.satir += satir - 1
        for t in teshisler:
            if t.satir == 1:
                t.sutun += sutun - 1
                t.bitis_sutun += sutun - 1
            t.satir += satir - 1
            t.bitis_satir += satir - 1
        self.teshisler.extend(teshisler)
        if teshisler:
            raise _Kurtar()
        alt = Cozumleyici(belirtecler, self.teshisler)
        d = alt.ifade()
        if alt.simdi.tur not in (SATIR, SON):
            alt.tesh("TYD0100", alt.b_aralik(alt.simdi), beklenen="yazının içinde tek bir değer",
                     bulunan=_tanim(alt.simdi))
            raise _Kurtar()
        return d

    def _son_satir(self):
        return self.b[self.i - 1].satir if self.i else 1

    def son_ek(self, sol: Dugum) -> Dugum:
        while True:
            if self.isaret_mi("(") and self.simdi.satir == self._son_satir():
                ac = self.al()
                c = [sol, ac]
                argumanlar, adli = [], []
                if not self.isaret_mi(")"):
                    while True:
                        if self.simdi.tur == AD and self.isaret_mi(":", self.bak()):
                            # adlı girdi: ad: değer
                            ad = self.al()
                            iki = self.al()
                            a = self.ifade()
                            adli.append((ad, a))
                            c += [ad, iki, a]
                        else:
                            a = self.ifade()
                            if adli:
                                self.tesh("TYD0113", a.aralik())
                            argumanlar.append(a)
                            c.append(a)
                        if self.isaret_mi(","):
                            c.append(self.al())
                            continue
                        break
                if not self.isaret_mi(")"):
                    self.tesh("TYD0104", self.b_aralik(ac))
                    raise _Kurtar()
                c.append(self.al())
                sol = Dugum("Cagri", c, hedef=sol, argumanlar=argumanlar, adli=adli)
                continue
            if self.isaret_mi("."):
                nokta = self.al()
                ad = self.bekle_ad() if self.simdi.tur != ANAHTAR else self.al()
                sol = Dugum("Uye", [sol, nokta, ad], nesne=sol, ad=ad.metin, ad_b=ad)
                continue
            return sol


def cozumle(kaynak: str):
    belirtecler, teshisler = belirtecle(kaynak)
    agac = Cozumleyici(belirtecler, teshisler).program()
    return agac, teshisler
