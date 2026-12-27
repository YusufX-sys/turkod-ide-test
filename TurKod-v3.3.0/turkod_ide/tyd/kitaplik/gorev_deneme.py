"""Pencere ve oyun görevlerini penceresiz, motorsuz dener (öğrenme kipi, Denetle).

Görev klasöründe tek başına çalışır: python gorev_deneme.py <görev>. Yanında program.py
(programın Python karşılığı) ve _tyd_calisma.py vardır. Düğmelere basılır, zamanlayıcı ve
kareler ilerletilir, tuşlar basılı tutulur; ekrana son satır olarak JSON yazılır:
    {"sorun": ileti ya da null}   program denendi
    {"denenemedi": neden}         program buradaki taklidin bilmediği bir şey kullanıyor

Aynı iş pek çok biçimde doğru yazılabilir. Bu yüzden belli bir yazıya ya da ilk nesneye değil,
görevde istenenin olup olmadığına bakılır; emin olunamayan programa yanlış denmez.
"""
import copy
import json
import math
import os
import re
import sys
import time
import traceback

import _tyd_calisma as T

KLASOR = os.path.dirname(os.path.abspath(__file__))
PROGRAM = os.path.join(KLASOR, "program.py")


class Denenemedi(BaseException):
    """Taklitte olmayan özellik: programa yanlış denmez."""


# ------------------------------------------------------------------ oyun taklidi
class Nesne:
    # Başka bir özelliğe (hız_x gibi) değer verilirse taklit yetmez.
    _BILINEN = {"tur", "x", "y", "metin", "renk", "görünür", "ters", "açı", "silindi", "_g", "_y"}

    def __init__(self, tur, x, y, ayar):
        self.tur, self.x, self.y = tur, x, y
        self.metin = self.renk = None
        self.görünür, self.ters, self.açı = True, False, 0
        self.silindi = False
        if ayar.keys() & {"fizik", "kütle", "sekme", "sürtünme"}:
            raise Denenemedi("fizik")
        self._g = ayar.get("genişlik", 50) if tur == "kare" else 2 * ayar.get("yarıçap", 25)
        self._y = ayar.get("yükseklik", 50) if tur == "kare" else 2 * ayar.get("yarıçap", 25)

    def git(self, x, y):
        self.x, self.y = x, y

    def hareket_et(self, dx, dy):
        self.x, self.y = self.x + dx, self.y + dy

    def çarpıştı_mı(self, n):
        if n.silindi or self.silindi:
            return False
        if self.tur == n.tur == "daire":
            return ((self.x - n.x) ** 2 + (self.y - n.y) ** 2) ** 0.5 < (self._g + n._g) / 2
        return abs(self.x - n.x) < (self._g + n._g) / 2 and abs(self.y - n.y) < (self._y + n._y) / 2

    def sil(self):
        self.silindi = True

    def __getattr__(self, ad):
        raise Denenemedi(ad)

    def __setattr__(self, ad, deger):
        if ad not in self._BILINEN:
            raise Denenemedi(ad)
        object.__setattr__(self, ad, deger)


class Oyun:
    def __init__(self):
        self.nesneler, self.basili, self._ekran = [], set(), (None, {})
        self.sorulan = []           # programın baktığı tuşlar
        self._olcu = (900, 520)

    def _ekle(self, tur, x, y, ayar):
        self.nesneler.append(Nesne(tur, x, y, ayar))
        return self.nesneler[-1]

    def ekran(self, baslik=None, **ayar):
        self._ekran = (baslik, ayar)
        self._olcu = (ayar.get("genişlik", self._olcu[0]), ayar.get("yükseklik", self._olcu[1]))

    def kare(self, x, y, **ayar):
        return self._ekle("kare", x, y, ayar)

    def daire(self, x, y, **ayar):
        return self._ekle("daire", x, y, ayar)

    def yazı(self, metin, x, y, **ayar):
        n = self._ekle("yazı", x, y, ayar)
        n.metin, n.renk = metin, ayar.get("renk")
        return n

    def genişlik(self):
        return self._olcu[0]

    def yükseklik(self):
        return self._olcu[1]

    def tuş(self, ad):
        if ad not in self.sorulan:
            self.sorulan.append(ad)
        return ad in self.basili

    def ses(self, _ad, **_ayar):
        pass

    müzik = ses

    def müzik_durdur(self):
        pass

    def __getattr__(self, ad):
        raise Denenemedi(ad)

    def yazilar(self):
        return [T._tyd_yazi(n.metin) for n in self.nesneler
                if n.tur == "yazı" and not n.silindi and n.görünür is not False]


class Dosya:
    def __init__(self, veri):
        self.veri = veri
        self.sorulan = []           # programın aradığı dosyalar

    def var_mı(self, ad):
        self.sorulan.append(ad)
        return ad in self.veri

    def yükle(self, ad):
        self.sorulan.append(ad)
        if ad not in self.veri:
            raise FileNotFoundError(ad)
        return copy.deepcopy(self.veri[ad])

    def kaydet(self, ad, deger):
        self.veri[ad] = copy.deepcopy(deger)

    def __getattr__(self, ad):
        raise Denenemedi(ad)


class Program:
    """Çalıştırılmış program: g değerleri ve komutları; oyunsa oyun, pencereyse ekran."""

    def __init__(self, dosyalar=None):
        self.oyun, self.dosya = Oyun(), Dosya({} if dosyalar is None else dosyalar)
        self.saatler = {}           # ekrandaki zamanlayıcılar: satır → [kalan süre, süre, her mi]
        eski = T._tyd_alan
        taklit = {"oyun": self.oyun, "dosya": self.dosya}
        self.g = {"__name__": "__tyd__", "_tyd_alan": lambda ad: taklit.get(ad) or eski(ad)}
        with open(PROGRAM, encoding="utf-8") as f:
            exec(compile(f.read(), PROGRAM, "exec"), self.g)

    # ------------------------------------------------ oyun
    def kare(self, sayi=1, tus=None, sure=1 / 60):
        yeni = tus is not None and tus not in self.oyun.basili
        self.oyun.basili = {tus} if tus else set()
        if yeni and "tuşa_basılınca" in self.g:
            self.g["tuşa_basılınca"](tus)
        for _ in range(sayi):
            self.g["her_kare"](sure)
        self.oyun.basili = set()

    def nesne(self, sira):
        return self.oyun.nesneler[sira]

    def adli(self, ad):
        """Programda bu adla tutulan nesnenin sırası; yoksa None."""
        n = self.g.get(ad)
        return self.oyun.nesneler.index(n) if isinstance(n, Nesne) and not n.silindi else None

    def siralar(self, tur):
        return [i for i, n in enumerate(self.oyun.nesneler) if n.tur == tur and not n.silindi]

    # ------------------------------------------------ pencere
    def ogeler(self):
        k = T._Kurucu()
        self.g["_tyd_ekran"](k)
        sonuc = []

        def gez(liste):
            for o in liste:
                if o.ayarlar.get("görünür") is not False and (o.ad != "ileti" or o.deger is True):
                    sonuc.append(o)
                    gez(o.cocuklar)
        gez(k.kok)
        return sonuc

    def yazilar(self):
        return [T._tyd_yazi(o.deger) for o in self.ogeler() if o.ad == "yazı"]

    def bas(self, dugme):
        """Düğmeye basar. Düğme o an ekranda yoksa ne olacağı bilinemez."""
        o = next((o for o in self.ogeler() if o.ad == "düğme" and T._tyd_yazi(o.deger) == dugme), None)
        if o is None:
            raise Denenemedi(dugme)
        if "tıklanınca" in o.olaylar and o.ayarlar.get("etkin") is not False:
            o.olaylar["tıklanınca"]()
        self._saatleri_kur()

    def _saatleri_kur(self):
        """Oynatıcıdaki gibi: ekrana gelen zamanlayıcı baştan başlar, ekrandan çıkan durur."""
        z = {o.satir: o for o in self.ogeler() if o.ad == "zamanlayıcı"}
        self.saatler = {k: v for k, v in self.saatler.items() if k in z}
        for satir, o in z.items():
            sure, her = o.ayarlar["süre"], o.ayarlar["her"]
            if isinstance(sure, bool) or not isinstance(sure, (int, float)) or sure < 0.05:
                raise Denenemedi("süre")
            eski = self.saatler.get(satir)
            if eski is None or eski[0] is not None and eski[1:] != [sure, her]:
                self.saatler[satir] = [sure, sure, her]
        return z

    def ilerle(self, sure=1):
        """Bu kadar saniye geçer; süresi dolan zamanlayıcıların bloğu çalışır."""
        for _ in range(100):
            z = self._saatleri_kur()
            calisan = {satir: s for satir, s in self.saatler.items() if s[0] is not None}
            satir = min(calisan, key=lambda x: calisan[x][0], default=None)
            doldu = satir is not None and calisan[satir][0] <= sure + 1e-6
            gecen = calisan[satir][0] if doldu else sure
            for s in calisan.values():
                s[0] -= gecen
            if not doldu:
                return
            sure -= gecen
            s = self.saatler[satir]
            s[0] = s[1] if s[2] else None          # "sonra": bir kez çalışır
            z[satir].olaylar["çalışınca"]()
        raise Denenemedi("zamanlayıcı")


class Izleme:
    """Pencerenin art arda hâlleri: ekrandaki yazılar ve programdaki sayılar."""

    def __init__(self, p):
        self.p, self.yazilar, self.gorunum, self.degerler = p, [], [], []
        self.kaydet()

    def kaydet(self):
        ogeler = [o for o in self.p.ogeler() if o.ad != "zamanlayıcı"]
        self.yazilar.append([T._tyd_yazi(o.deger) for o in ogeler if o.deger is not None])
        self.gorunum.append([(o.ad, T._tyd_yazi(o.deger), T._tyd_yazi(list(o.ayarlar.values())))
                             for o in ogeler])
        self.degerler.append({a: round(v, 6) for a, v in self.p.g.items() if not a.startswith("_")
                              and isinstance(v, (int, float)) and not isinstance(v, bool)})

    def degisti(self, i=0, j=-1):
        return self.gorunum[i] != self.gorunum[j]

    def diziler(self):
        """Her hâlde görülen sayılar (küme listesi). Her hâlde aynen duran yazılar ("10 saniyelik
        sayaç") sayılmaz. Ekranda hiç sayı yok ama görünüm değişiyorsa (yıldızlar, renk) programdaki
        değerlere bakılır."""
        duran = set.intersection(*(set(y) for y in self.yazilar))
        kalan = [[m for m in y if m not in duran] for y in self.yazilar]
        sonuc = [[set().union(*(sayilar(m) for m in y)) for y in kalan]]
        if any(_EKSILI.search(m) for m in kalan[0]):       # "- 0 -": tire eksi değil, süs
            sonuc.append([set().union(*(sayilar(m, False) for m in y)) for y in kalan])
        if not any(sonuc[0]) and self.degisti():
            sonuc += [[{d[ad]} if ad in d else set() for d in self.degerler] for ad in self.degerler[0]]
        return sonuc

    def fark(self, i):
        """i. hâlde kaybolan ve i + 1. hâlde beliren sayı; tek tek belli değilse None."""
        a, b = self.diziler()[0][i:i + 2]
        return (min(a - b), min(b - a)) if len(a - b) == len(b - a) == 1 else None


# "Puan-3" ve "5-3" yazılarındaki tire eksi değildir.
_EKSILI = re.compile(r"(?<!\w)-\d")
_SAYI = re.compile(r"((?<!\w)-)?(\d+)(?:[.,](\d+))?")


def sayilar(metin, eksi=True):
    """Yazıda okunabilen sayılar. "1,5" hem bir buçuk hem 1 ve 5; "1:05" hem 1 ve 5 hem 65 saniye."""
    sonuc = set()
    for m in _SAYI.finditer(metin):
        isaret = -1 if m[1] and eksi else 1
        sonuc.add(isaret * int(m[2]))
        if m[3]:
            sonuc |= {round(isaret * float(f"{m[2]}.{m[3]}"), 6), int(m[3])}
    return sonuc | {int(d) * 60 + int(s) for d, s in re.findall(r"(\d+):(\d\d)(?!\d)", metin)}


def _yaz(x):
    return T._tyd_yazi(round(x, 1) if isinstance(x, float) else x)


# ------------------------------------------------------------------ görevler
def _baslangiclar(dizi):
    """Artan sayacın başta olabileceği değerler: başta görünenler ve (başta "Henüz basmadın" gibi
    bir yazı varsa) ilk adımdan sonra görünenlerin bir eksiği."""
    return sorted(dizi[0] | {x - 1 for x in dizi[1]})


def _artiyor(dizi, a, adim):
    return all(a + n in dizi[n] for n in range(1, adim + 1))


_BASIS = 10            # Artır'a kaç kez basılır: 3'te duran, 8'de kaybolan ya da şansa bağlı artan sayaç görülsün


def pencere():
    p = Program()
    iz = Izleme(p)
    for _ in range(_BASIS):
        p.bas("Artır")
        iz.kaydet()

    def surer():
        """Sayı 3'ten sonra da artıyor mu? Bir yerden sonra "Tebrikler!" gibi bir yazı çıkabilir: o zaman
        programdaki değere bakılır."""
        degerler = [[{d.get(ad)} for d in iz.degerler] for ad in iz.degerler[0]]
        return any(_artiyor(d, a, _BASIS) for d in iz.diziler() + degerler for a in _baslangiclar(d) if a is not None)
    ilk = any(_artiyor(d, a, 3) for d in iz.diziler() for a in _baslangiclar(d))
    if ilk and surer():
        return None
    if not any(sayilar(m) for y in iz.yazilar for m in y):
        if iz.degisti():
            raise Denenemedi("sayı")               # puan başka bir yolla gösteriliyor
        return "Pencerede puan görünmüyor. Yazıya puanı ekle: `yazı \"Puan: \" + puan`"
    if not iz.degisti(0, 1):
        return ("`Artır` düğmesine bastım ama ekrandaki sayı değişmedi. `tıklanınca:` altına "
                "`puan = puan + 1` yaz.")
    for n in range(_BASIS):
        if not iz.degisti(n, n + 1):
            return (f"`Artır` düğmesine {n + 1}. kez bastım ama ekrandaki sayı artık değişmedi; her basışta "
                    "1 artmalı. `tıklanınca:` altına `puan = puan + 1` yaz.")
        fark = iz.fark(n)
        if fark and fark[1] != fark[0] + 1:
            return (f"`Artır` düğmesine bastım: ekrandaki sayı {_yaz(fark[0])} iken {_yaz(fark[1])} oldu; "
                    f"{_yaz(fark[0] + 1)} olmalıydı.")
    if ilk:
        raise Denenemedi("sayı")                   # başta doğru artıyor, sonra başka bir yolla gösteriliyor
    return ("`Artır` düğmesine üç kez bastım ama her basışta 1 artan bir sayı göremedim. `tıklanınca:` "
            "altına `puan = puan + 1` yaz.")


def harika():
    p = Program()
    iz = Izleme(p)

    def var():
        return "Harika!" in (y.strip() for y in p.yazilar())
    gorundu = [var()]
    for _ in range(_BASIS - 1):                    # 10'dan sonra yazı "Süper!" olabilir
        p.bas("Artır")
        iz.kaydet()
        gorundu.append(var())
    # Puan 5'e kadar birer artmalı; sonrasında durabilir ("en çok 5").
    adaylar = [a for d in iz.diziler() for a in _baslangiclar(d) if _artiyor(d, a, min(7, max(3, int(5 - a))))]
    if gorundu[0] and not any(a >= 5 for a in adaylar):
        return "`Harika!` daha hiçbir düğmeye basmadan görünüyor; puan 5 olunca görünmeli."
    if not adaylar:
        if iz.degisti() and not any(iz.diziler()[0]):
            raise Denenemedi("sayı")
        return "`Artır` düğmesine bastım ama ekrandaki puan 1 artmadı."
    if not any(all(g == (a + n >= 5) for n, g in enumerate(gorundu)) for a in adaylar):
        a = min(adaylar, key=abs)
        n = next(n for n, g in enumerate(gorundu) if g != (a + n >= 5))
        if a + n < 5:
            return (f"Puan {_yaz(a + n)} iken `Harika!` görünüyor; 5 ya da daha büyükken görünmeli: "
                    "`eğer puan >= 5:`")
        return (f"Puan {_yaz(a + n)} oldu ama `Harika!` görünmüyor. 5 ya da daha büyük için: "
                "`eğer puan >= 5:`")
    p.bas("Sıfırla")
    iz = Izleme(p)
    kaldi = var()
    for _ in range(3):
        p.bas("Artır")
        iz.kaydet()
    if not any(_artiyor(d, 0, 3) for d in iz.diziler()):
        return "`Sıfırla` düğmesine bastım ama puan 0 olmadı. İçine `puan = 0` yaz."
    if kaldi:
        return "`Sıfırla` düğmesinden sonra `Harika!` hâlâ görünüyor."


def _azaliyor(dizi, i):
    """i. hâlden başlayarak iki saniye boyunca birer azalan bir sayı var mı?"""
    return any(x - 1 in dizi[i + 1] and x - 2 in dizi[i + 2] for x in dizi[i])


def geri_sayim():
    p = Program()
    iz = Izleme(p)
    for _ in range(2):
        p.ilerle()
        iz.kaydet()
    if any(_azaliyor(d, 0) for d in iz.diziler()):
        return "Sayaç daha `Başlat`a basmadan sayıyor; zamanlayıcıyı `eğer çalışıyor:` içine koy."
    p = Program()
    once = Izleme(p)                               # Başlat'tan önce ve sonra görünen sayılar
    p.bas("Başlat")
    once.kaydet()
    iz = Izleme(p)
    calisti = bool(p.saatler)
    en_buyuk = max([x for m in iz.yazilar[0] for x in sayilar(m)] + list(iz.degerler[0].values()), default=0)
    bas = time.monotonic()
    for _ in range(int(min(max(en_buyuk, 5), 3700)) + 4):
        if time.monotonic() - bas > 3:
            raise Denenemedi("uzun sayım")         # yavaş bilgisayar: "bitmeyen döngü" sanılmasın
        p.ilerle()
        iz.kaydet()
    sorunlar = []
    for d in iz.diziler():
        for a in sorted(d[0] or {x + 1 for x in d[1]}):
            if a >= 1 and a == int(a) and int(a) + 3 < len(d):
                n, sorun = _geri_sayiyor(iz, d, int(a))
                if not sorun:
                    ilk = max(once.diziler()[0][0], default=0)
                    if ilk > a + 1 and not any(ilk in x[0] for x in iz.diziler()):
                        return (f"Pencerede {_yaz(ilk)} yazıyordu, `Başlat`a basınca {_yaz(a)} oldu. Sayım pencerede "
                                f"görünen sayıdan başlamalı: `Başlat`ın içine `kalan = {_yaz(ilk)}` yaz.")
                    return None
                sorunlar.append((n, sorun))
    if not iz.degisti(0, 1):
        if not any(sayilar(m) for m in iz.yazilar[0]):
            return "Pencerede geri sayan sayı görünmüyor."
        if not calisti:
            return "`Başlat`a bastım ama zamanlayıcı çalışmaya başlamadı."
        return ("`Başlat`a bastım, bir saniye geçti ama sayı değişmedi. `her 1 saniyede:` içine "
                "`kalan = kalan - 1` yaz.")
    n, sorun = max(sorunlar, key=lambda x: x[0], default=(0, None))
    if n:
        return sorun
    fark = iz.fark(0)
    if fark and fark[1] != fark[0] - 1:
        return (f"Bir saniye sonra {_yaz(fark[0])} yerine {_yaz(fark[0] - 1)} görünmeliydi; "
                f"{_yaz(fark[1])} göründü.")
    if fark or not any(iz.diziler()[0]) or en_buyuk > 3700:
        raise Denenemedi("sayı")                   # çok uzun sayım ya da sayı başka bir yolla gösteriliyor
    return "`Başlat`a bastım ama ekrandaki sayı her saniye 1 azalmadı: `kalan = kalan - 1`"


def _geri_sayiyor(iz, dizi, a):
    """Sayı a'dan 0'a birer inip durdu mu? (doğru giden adım sayısı, sorun ya da None)"""
    n = next((n for n in range(1, a) if a - n not in dizi[n]), a)
    if n < a or not iz.degisti(a - 1, a):           # 0 yerine "Bitti!" de yazabilir
        if not iz.degisti(n - 1, n):
            return n - 1, f"Zamanlayıcı sayı {a - n + 1} iken durdu; 0 olunca durmalı."
        return n - 1, (f"Sayı {a - n + 1} olduktan bir saniye sonra {a - n} görünmeliydi. Zamanlayıcının "
                       "içinde her saniye yalnızca 1 azalt: `kalan = kalan - 1`")
    if -1 in dizi[a + 1]:
        return a, "Sayı 0'da durmadı, eksiye düştü. `eğer kalan = 0:` içine `çalışıyor = yanlış` yaz."
    if _azaliyor(dizi, a) or _azaliyor(dizi, a + 1):
        return a, ("Sayı 0 olunca durmadı, yeniden saymaya başladı. `eğer kalan = 0:` içine "
                   "`çalışıyor = yanlış` yaz.")
    return a, None


def oyun_ekran():
    p = Program()
    baslik, ayar = p.oyun._ekran
    if baslik != "Benim Oyunum":
        return "Ekranın başlığı \"Benim Oyunum\" olmalı: `oyun.ekran(\"Benim Oyunum\", arka: \"lacivert\")`"
    if ayar.get("arka") != "lacivert":
        return "Ekranın arka planı lacivert olmalı: `oyun.ekran(\"Benim Oyunum\", arka: \"lacivert\")`"
    yazilar = [n for n in p.oyun.nesneler if n.tur == "yazı" and n.metin == "Merhaba!"
               and not n.silindi and n.görünür is not False]
    if not yazilar:
        return "Ekranda `Merhaba!` yazısı yok: `oyun.yazı(\"Merhaba!\", 20, 20)`"
    if not any(0 <= y.x <= p.oyun.genişlik() / 3 and 0 <= y.y <= p.oyun.yükseklik() / 3 for y in yazilar):
        y = yazilar[0]
        return f"`Merhaba!` sol üst köşede değil ({_yaz(y.x)}, {_yaz(y.y)}). 20, 20 gibi küçük sayılar yaz."


def _yollar(p, kare, sure=1 / 60):
    """Her dairenin kare kare `y` değerleri."""
    yollar = {}
    for i in range(kare + 1):
        if i:
            p.kare(sure=sure)
        for d in p.siralar("daire"):
            yollar.setdefault(d, []).append(p.nesne(d).y)
    return list(yollar.values())


def _iniyor(yol):
    """Top gerçekten aşağı iniyor mu? Yerinde titreyen, bir kez kıpırdayıp duran ya da yukarı çıkıp
    alttan yeniden giren top inmiyordur; havaya atılıp düşen, zıplayan, yukarıdan yeniden başlayan iniyor."""
    inis = en_uzun = 0
    inisler = []                                   # başa her dönüşten önce kaç adım indi
    boy = max(yol) - min(yol)
    for a, b in zip(yol, yol[1:]):
        if b < a:
            inisler.append(inis if b <= min(yol) + boy / 4 else 0)
        inis = 0 if b < a else inis + (b > a)
        en_uzun = max(en_uzun, inis)
    if en_uzun >= 15:
        return True
    if inis >= 2 and yol == sorted(yol) and (boy >= 40 or yol[-1] > yol[len(yol) // 2]):
        return True                                # saniyede bir adım inen ya da hızla dibe varan
    if boy >= 40 and inisler and min(inisler) >= 3:
        return True                                # hızlı inip hep yukarıdan yeniden başlayan
    # Kar tanesi gibi sallanarak inen: 1,5 saniye boyunca her an, az öncekinden aşağıda.
    ust_uste = 0
    for a, b in zip(yol, yol[20:]):
        ust_uste = ust_uste + 1 if b > a else 0
        if ust_uste >= 70:
            return True
    return False


def oyun():
    def dusuyor(yollar):
        return any(_iniyor(y) for y in yollar)
    p = Program()
    if not p.siralar("daire"):
        return "Ekranda top yok: `top = oyun.daire(200, 0, yarıçap: 15)`"
    yollar = _yollar(p, 180)
    if dusuyor(yollar) and dusuyor(_yollar(Program(), 180)):     # iki kez: rastgele gezinen top şansla inmesin
        inenler = [y for y in yollar if _iniyor(y)]
        # Üç saniyede yüksekliğin onda birini bile inmeyen topun aşağı varması yarım dakikadan uzun sürer.
        if max(sum(max(b - a, 0) for a, b in zip(y, y[1:])) for y in inenler) < p.oyun.yükseklik() / 10:
            return ("Top düşüyor ama o kadar yavaş ki düştüğü görülmüyor. Hızını büyüt: "
                    "`top.y = top.y + 150 * süre`")
        # Kareler iki kat uzun sürerse top iki kat inmeli; yolu hiç değişmiyorsa süre'ye bakmıyordur.
        uzun = _yollar(Program(), 180, 1 / 30)
        if all(y in uzun for y in inenler):
            return ("Top düşüyor ama hızı bilgisayara bağlı: hızlı bilgisayarda çabuk, yavaş bilgisayarda ağır düşer. "
                    "Hızı `süre` ile çarp: `top.y = top.y + 150 * süre`")
        return None
    for tus in p.oyun.sorulan + ["boşluk"]:        # "başlamak için boşluğa bas"
        yeni = Program()
        yeni.kare(1, tus)
        if dusuyor(_yollar(yeni, 60)):
            return None
    adimlar = [(sum(b > a for a, b in zip(y, y[1:])), sum(b < a for a, b in zip(y, y[1:]))) for y in yollar]
    if any(asagi * 10 >= yukari and asagi for asagi, yukari in adimlar):
        return ("Top kıpırdıyor ama aşağı inmeye devam etmiyor. Her karede topun eski yerine ekle: "
                "`top.y = top.y + 150 * süre`")
    if any(yukari for _asagi, yukari in adimlar):
        return "Top yukarı gidiyor. `y` yukarıdan uzaklıktır: aşağı inmesi için büyümeli (`+`)."
    return "Top düşmüyor. `her_kare` içinde topun `y`'sini büyüt: `top.y = top.y + 150 * süre`"


def _tus_yonu(sira, tus, ters, yon):
    p = Program()
    p.kare(1, tus)
    kipirdadi = p.nesne(sira).x != Program().nesne(sira).x
    if not kipirdadi:                              # kenarda başlıyor olabilir: önce öteki yana gitsin
        p = Program()
        p.kare(12, ters)
    bas = p.nesne(sira).x
    p.kare(1, tus)
    ilk = abs(p.nesne(sira).x - bas)
    yol = [p.nesne(sira).x]
    for _ in range(20):
        p.kare(1, tus)
        yol.append(p.nesne(sira).x)
    fark = yol[-1] - bas
    # Kenardan çıkıp öteki kenardan girmek bir iki adımı ters gösterir; rastgele gezinen hep döner.
    if sum((b - a) * yon < 0 for a, b in zip(yol, yol[1:])) > 2 and len({b > a for a, b in zip(yol, yol[1:])}) == 2:
        return f"`{tus}` tuşunu basılı tuttum; sepet bir sağa bir sola gitti. Hep aynı yöne gitmeli."
    if fark == 0 and not kipirdadi:
        return f"`{tus}` tuşunu basılı tuttum ama sepet kıpırdamadı."
    if len(set(yol)) == 1:
        return (f"`{tus}` tuşunu basılı tuttum ama sepet bir kez kıpırdayıp durdu. Her karede sepetin eski "
                f"yerine ekle: `sepet.x = sepet.x {'-' if yon < 0 else '+'} 400 * süre`")
    # Öteki kenardan giren sepet sonunda ters yanda kalabilir: adımların çoğuna bakılır.
    if fark * yon < 0 and sum((b - a) * yon < 0 for a, b in zip(yol, yol[1:])) * 2 > sum(
            a != b for a, b in zip(yol, yol[1:])):
        return f"`{tus}` tuşuna basınca sepet ters yöne gidiyor. Sola gitmek için `x` küçülür, sağa gitmek için büyür."
    if ilk > 100:
        return "Sepet çok hızlı gidiyor; hızı `süre` ile çarp: `400 * süre`"


def _sepet_sorunu(sira):
    p = Program()
    once = p.nesne(sira).x
    p.kare(6)
    if p.nesne(sira).x != once:
        return "Hiçbir tuşa basmadan sepet kendiliğinden hareket ediyor."
    return _tus_yonu(sira, "sol", "sağ", -1) or _tus_yonu(sira, "sağ", "sol", 1)


def oyun_tus():
    p = Program()
    sepet = p.adli("sepet")
    adaylar = [i for i, n in enumerate(p.oyun.nesneler) if not n.silindi] if sepet is None else [sepet]
    if not adaylar:
        return "Ekranda sepet yok."
    sorunlar = [_sepet_sorunu(i) for i in adaylar]
    if None in sorunlar:
        return None
    return next((s for s in sorunlar if "kıpırdamadı" not in s), sorunlar[0])


def _puan_sorunu(sepet_no, top_no):
    def topu_koy(x, y):
        """Topu buraya koyup bir kare ilerletir. Top silinip yenisi çizildiyse yenisine bakılır."""
        top.x, top.y = x, y
        p.kare()
        return top if not top.silindi else p.nesne((p.siralar("daire") or [top_no])[-1])

    def puan():
        d = p.g.get("puan")
        return d if isinstance(d, (int, float)) and not isinstance(d, bool) else 0

    # Top sepetin uzağından aşağı iner: puan artmamalı.
    p = Program()
    sepet, top = p.nesne(sepet_no), p.nesne(top_no)
    en, boy = p.oyun.genişlik(), p.oyun.yükseklik()
    uzak = 20 if sepet.x > en / 2 else en - 20
    bos_yer = abs(uzak - sepet.x) > (sepet._g + top._g) / 2 + 20
    for y in range(0, int(boy) + 100, 10) if bos_yer else ():
        once = puan()
        top = topu_koy(uzak, y)
        if puan() > once:
            return ("Top daha sepete değmeden puan artıyor. Puanı yalnızca `eğer top.çarpıştı_mı(sepet):` "
                    "içinde artır.")
        if y == 100 and (abs(top.x - uzak) > 60 or abs(top.y - y) > 60):
            raise Denenemedi("topun yeri")         # topun yerini program başka değerlerde tutuyor
    p = Program()
    sepet, top = p.nesne(sepet_no), p.nesne(top_no)
    dizi, yerler = [set().union(*map(sayilar, p.oyun.yazilar()))], set()
    for n in range(1, 17):
        top = topu_koy(sepet.x, sepet.y)
        yazilar = p.oyun.yazilar()
        yer, degiyor = (top.x, top.y), top.çarpıştı_mı(sepet)
        if bos_yer:                                # yazı bir sonraki karede yenileniyor olabilir
            top = topu_koy(uzak, boy / 4)
            yazilar += p.oyun.yazilar()
        dizi.append(set().union(*map(sayilar, yazilar)))
        if n <= 3:
            if not any(_artiyor(dizi, a, n) for a in dizi[0] | {0}):
                return (f"Top sepete {n}. kez değdi ama ekranda `Puan: {n}` yazmıyor; "
                        f"\"{' '.join(p.oyun.yazilar())}\" yazıyor.")
            if degiyor or yer[1] > sepet.y - (100 if sepet.y >= 200 else 0):
                return "Top sepete değince yukarı dönmedi: `top.git(rastgele(20, 580), 0)`"
        if not degiyor:
            yerler.add(yer)
        if n >= 3 and len(yerler) > 1:
            return None
    return "Top hep aynı yere dönüyor. Yeri rastgele olsun: `rastgele(20, 580)`"


def oyun_puan():
    p = Program()
    if "çarpışınca" in p.g:
        raise Denenemedi("çarpışınca")
    sepet, top = p.adli("sepet"), p.adli("top")
    sepetler = p.siralar("kare") if sepet is None else [sepet]
    toplar = p.siralar("daire") if top is None else [top]
    if not sepetler or not toplar:
        return "Ekranda sepet ve top olmalı."
    ciftler = [(s, t) for s in sepetler for t in toplar if s != t][:12]
    sorunlar = [_puan_sorunu(s, t) for s, t in ciftler]
    if None in sorunlar:
        return None
    if len(ciftler) != 1:
        raise Denenemedi("sepet ve top")           # hangisinin sepet, hangisinin top olduğu belli değil
    return sorunlar[0]


def oyun_uzaklik():
    adim = 0                                       # kedinin bir karede yürüdüğü

    def dene(uzaklik):
        p = Program()
        kedi, fare = p.adli("kedi"), p.adli("fare")
        if kedi is None or fare is None:
            daireler = p.siralar("daire")
            if len(daireler) != 2:
                raise Denenemedi("kedi ve fare")
            kedi, fare = daireler
        kedi, fare = p.nesne(kedi), p.nesne(fare)
        kedi.x, kedi.y, fare.x, fare.y = 200, 150, 200 + uzaklik, 150
        p.kare()
        yer = (fare.x, fare.y)
        yazilar = p.oyun.yazilar()
        nonlocal adim
        adim = yurudu = ((kedi.x - 200) ** 2 + (kedi.y - 150) ** 2) ** 0.5
        p.kare()
        return any("Yakalandın!" in y for y in yazilar + p.oyun.yazilar()), yer, yurudu

    def yakin_mi(yer, x, y, pay):
        return abs(yer[0] - x) <= pay and abs(yer[1] - y) <= pay
    yazdi, yer, yurudu = dene(250)
    if not yazdi and (yurudu > 60 or not yakin_mi(yer, 450, 150, 60)):
        raise Denenemedi("yer")                    # nesnelerin yerini program başka değerlerde tutuyor
    yakin, yer, _yurudu = dene(30)
    if not yakin:
        return "Kedi fareye 30 kadar yaklaştı ama yazı `Yakalandın!` olmadı."
    if not yakin_mi(yer, 500, 100, 20):
        return "Fare yakalanınca `fare.git(500, 100)` ile kaçmalı."
    if not dene(39)[0]:
        return "Kedi fareye 39 kadar yaklaştı ama yazı `Yakalandın!` olmadı; uzaklık 40'tan küçükken yazmalı."
    for uzaklik in (80, 50, math.ceil(41 + 2 * adim)):     # sonuncusu: iki karede de 40'ın hemen üstünde
        yazdi, _yer, yurudu = dene(uzaklik)
        if yazdi and uzaklik - 2 * yurudu > 40:
            return (f"Kedi fareden {uzaklik} uzaktayken de `Yakalandın!` yazıyor; uzaklık 40'tan "
                    "küçükken yazmalı.")


def oyun_rekor():
    try:
        yuklendi = Program({"rekor": 7}).g["rekor"] == 7
    except Exception:  # noqa: BLE001 - rekoru sözlük gibi başka bir biçimde saklıyor olabilir
        yuklendi = True
    dosyalar = {}
    rekor = 0
    for puan in (3, 1, 5):
        p = Program(dosyalar)                      # oyun yeniden açılır: rekor hatırlanmalı
        p.g["puan"] = puan
        p.g["oyun_bitti"]()
        eski, rekor = rekor, max(rekor, puan)
        oyun_ = f"Rekor {eski} iken oyun" if eski else "İlk oyun"
        if not dosyalar:
            return (f"{oyun_} {puan} puanla bitti ama rekor dosyaya kaydedilmedi. `oyun_bitti` "
                    "içinde puan rekordan büyükse `dosya.kaydet(\"rekor\", rekor)` yaz.")
        if p.g["rekor"] != rekor:
            if not yuklendi and eski:
                break
            return (f"{oyun_} {puan} puanla bitti; `rekor` {rekor} olmalı ama "
                    f"{_yaz(p.g['rekor'])} oldu. Puan rekordan büyükse önce `rekor = puan` yaz, sonra kaydet.")
        yeni = Program(dosyalar)
        hatirlanan = yeni.g["rekor"]
        if hatirlanan != rekor:
            aranan = yeni.dosya.sorulan
            if aranan and not set(aranan) & set(dosyalar):
                return (f"Rekoru \"{next(iter(dosyalar))}\" adıyla kaydediyorsun ama başlarken "
                        f"\"{aranan[0]}\" dosyasını arıyorsun. İkisinin adı aynı olmalı.")
            if not yuklendi:
                break
            return (f"{oyun_} {puan} puanla bitti; rekor {rekor} olmalı ama oyunu yeniden açınca "
                    f"{_yaz(hatirlanan)} oldu. Puan rekordan büyükse rekoru güncelle, sonra kaydet.")
    else:
        return None
    return ("Dosyada 7 rekoru vardı ama oyun başlayınca `rekor` 7 olmadı. "
            "`eğer dosya.var_mı(\"rekor\"):` içine `rekor = dosya.yükle(\"rekor\")` yaz.")


GOREVLER = {f.__name__: f for f in (pencere, harika, geri_sayim, oyun_ekran, oyun, oyun_tus, oyun_puan,
                                    oyun_uzaklik, oyun_rekor)}


def main(gorev):
    time.sleep = lambda _sure: None            # tarih.bekle: deneme beklemez
    try:
        return {"sorun": GOREVLER[gorev]()}
    except Denenemedi as e:
        return {"denenemedi": str(e)}
    except Exception as e:  # noqa: BLE001 - programın kendi yanlışı kullanıcıya anlatılır
        hata = e
    yer = traceback.extract_tb(hata.__traceback__)
    if isinstance(hata, EOFError) or yer[-1].filename == __file__ and not isinstance(hata, FileNotFoundError):
        # Yanlış programda değil denemede: görevin beklediği komut ya da değer başka adla
        # yazılmış ya da taklit bu kullanımı bilmiyor.
        return {"denenemedi": str(hata)}
    satir = next((c.lineno for c in reversed(yer) if c.filename == PROGRAM), 0)
    return {"sorun": f"Programı denerken {satir}. satırda sorun çıktı: {T._tyd_hata_metni(hata)}"}


if __name__ == "__main__":
    sonuc = main(sys.argv[1])
    sys.stdout.write("\n" + json.dumps(sonuc, ensure_ascii=False) + "\n")
