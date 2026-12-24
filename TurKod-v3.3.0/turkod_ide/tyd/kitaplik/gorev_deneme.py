"""Pencere ve oyun görevlerini penceresiz, motorsuz dener (öğrenme kipi, Denetle).

Görev klasöründe tek başına çalışır: python gorev_deneme.py <görev>. Yanında program.py
(programın Python karşılığı) ve _tyd_calisma.py vardır. Düğmelere basılır, zamanlayıcı ve
kareler ilerletilir, tuşlar basılı tutulur; ekrana son satır olarak JSON yazılır:
    {"sorun": ileti ya da null}   program denendi
    {"denenemedi": neden}         program buradaki taklidin bilmediği bir şey kullanıyor
"""
import json
import os
import re
import sys
import traceback

import _tyd_calisma as T

KLASOR = os.path.dirname(os.path.abspath(__file__))
PROGRAM = os.path.join(KLASOR, "program.py")


class Denenemedi(BaseException):
    """Taklitte olmayan özellik: programa yanlış denmez."""


# ------------------------------------------------------------------ oyun taklidi
class Nesne:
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


class Oyun:
    def __init__(self):
        self.nesneler, self.basili, self._ekran = [], set(), (None, {})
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
        return ad in self.basili

    def ses(self, _ad, **_ayar):
        pass

    müzik = ses

    def müzik_durdur(self):
        pass

    def __getattr__(self, ad):
        raise Denenemedi(ad)

    def bul(self, tur):
        return next((n for n in self.nesneler if n.tur == tur and not n.silindi), None)

    def yazilar(self):
        return [T._tyd_yazi(n.metin) for n in self.nesneler if n.tur == "yazı" and not n.silindi]


class Dosya:
    def __init__(self, veri):
        self.veri = veri

    def var_mı(self, ad):
        return ad in self.veri

    def yükle(self, ad):
        if ad not in self.veri:
            raise FileNotFoundError(ad)
        return self.veri[ad]

    def kaydet(self, ad, deger):
        self.veri[ad] = deger

    def __getattr__(self, ad):
        raise Denenemedi(ad)


class Program:
    """Çalıştırılmış program: g değerleri ve komutları; oyunsa oyun, pencereyse ekran."""

    def __init__(self, dosyalar=None):
        self.oyun, self.dosya = Oyun(), Dosya({} if dosyalar is None else dosyalar)
        eski = T._tyd_alan
        taklit = {"oyun": self.oyun, "dosya": self.dosya}
        self.g = {"__name__": "__tyd__", "_tyd_alan": lambda ad: taklit.get(ad) or eski(ad)}
        with open(PROGRAM, encoding="utf-8") as f:
            exec(compile(f.read(), PROGRAM, "exec"), self.g)

    # ------------------------------------------------ oyun
    def kare(self, sayi=1, tus=None):
        self.oyun.basili = {tus} if tus else set()
        for _ in range(sayi):
            self.g["her_kare"](1 / 60)
        self.oyun.basili = set()

    # ------------------------------------------------ pencere
    def ogeler(self):
        k = T._Kurucu()
        self.g["_tyd_ekran"](k)
        sonuc = []

        def gez(liste):
            for o in liste:
                sonuc.append(o)
                gez(o.cocuklar)
        gez(k.kok)
        return sonuc

    def yazilar(self):
        return [T._tyd_yazi(o.deger) for o in self.ogeler() if o.ad == "yazı"]

    def sayilar(self):
        return [[float(s.replace(",", ".")) for s in re.findall(r"-?\d+(?:[.,]\d+)?", y)]
                for y in self.yazilar()]

    def bas(self, dugme):
        o = next((o for o in self.ogeler() if o.ad == "düğme" and T._tyd_yazi(o.deger) == dugme), None)
        if o is not None and "tıklanınca" in o.olaylar:
            o.olaylar["tıklanınca"]()

    def saat(self):
        """Ekrandaki zamanlayıcıların süresi dolar; hiç zamanlayıcı yoksa yanlış döner."""
        z = [o for o in self.ogeler() if o.ad == "zamanlayıcı"]
        for o in z:
            o.olaylar["çalışınca"]()
        return bool(z)


def _yaz(x):
    return T._tyd_yazi(round(x, 1) if isinstance(x, float) else x)


# ------------------------------------------------------------------ görevler
def _artan(once, sonra, fark):
    """Ekrandaki sayılardan biri `fark` kadar değişti mi?"""
    a, b = [s for y in once for s in y], [s for y in sonra for s in y]
    return len(a) == len(b) and any(y - x == fark for x, y in zip(a, b))


def pencere():
    p = Program()
    once = p.sayilar()
    if not any(once):
        return "Pencerede puan görünmüyor. Yazıya puanı ekle: `yazı \"Puan: \" + puan`"
    p.bas("Artır")
    sonra = p.sayilar()
    if not _artan(once, sonra, 1):
        if once == sonra:
            return ("`Artır` düğmesine bastım ama ekrandaki sayı değişmedi. `tıklanınca:` altına "
                    "`puan = puan + 1` yaz.")
        a = next((x for x in once if x), [0])[0]
        b = next((x for x in sonra if x), [0])[0]
        return (f"`Artır` düğmesine bastım: ekrandaki sayı {_yaz(a)} iken {_yaz(b)} oldu; "
                f"{_yaz(a + 1)} olmalıydı.")


def harika():
    p = Program()

    def var():
        return any("Harika" in y for y in p.yazilar())
    if var():
        return "`Harika!` daha hiçbir düğmeye basmadan görünüyor; puan 5 olunca görünmeli."
    once = p.sayilar()
    for n in range(1, 8):
        p.bas("Artır")
        if n == 1 and not _artan(once, p.sayilar(), 1):
            return "`Artır` düğmesine bastım ama ekrandaki puan 1 artmadı."
        if var() != (n >= 5):
            return (f"Puan {n} iken `Harika!` görünüyor; 5 ya da daha büyükken görünmeli: `eğer puan >= 5:`"
                    if n < 5 else
                    f"Puan {n} oldu ama `Harika!` görünmüyor. 5 ya da daha büyük için: `eğer puan >= 5:`")
    p.bas("Sıfırla")
    if p.sayilar() != once:
        return "`Sıfırla` düğmesine bastım ama puan 0 olmadı. İçine `puan = 0` yaz."
    if var():
        return "`Sıfırla` düğmesinden sonra `Harika!` hâlâ görünüyor."


def geri_sayim():
    p = Program()

    def sayi():
        return next((y[0] for y in p.sayilar() if y), None)
    once = p.yazilar()
    p.saat()
    if p.yazilar() != once:
        return "Sayaç daha `Başlat`a basmadan sayıyor; zamanlayıcıyı `eğer çalışıyor:` içine koy."
    p.bas("Başlat")
    bas = sayi()
    if bas is None:
        return "Pencerede geri sayan sayı görünmüyor."
    if not p.saat():
        return "`Başlat`a bastım ama zamanlayıcı çalışmaya başlamadı."
    if sayi() != bas - 1:
        yeni = sayi()
        return (f"Bir saniye sonra {_yaz(bas)} yerine {_yaz(bas - 1)} görünmeliydi; "
                f"{'sayı görünmüyor' if yeni is None else _yaz(yeni) + ' göründü'}.")
    son = sayi()
    for _ in range(int(bas) + 5):
        if not p.saat():
            break
        son = sayi() if sayi() is not None else 0
        if son < 0:
            return "Sayı 0'da durmadı, eksiye düştü. `eğer kalan = 0:` içine `çalışıyor = yanlış` yaz."
    else:
        return "Sayı 0 oldu ama zamanlayıcı durmadı. `eğer kalan = 0:` içine `çalışıyor = yanlış` yaz."
    if son != 0:
        return f"Zamanlayıcı sayı {_yaz(son)} iken durdu; 0 olunca durmalı."


def oyun_ekran():
    p = Program()
    baslik, ayar = p.oyun._ekran
    if baslik != "Benim Oyunum":
        return "Ekranın başlığı \"Benim Oyunum\" olmalı: `oyun.ekran(\"Benim Oyunum\", arka: \"lacivert\")`"
    if ayar.get("arka") != "lacivert":
        return "Ekranın arka planı lacivert olmalı: `oyun.ekran(\"Benim Oyunum\", arka: \"lacivert\")`"
    y = next((n for n in p.oyun.nesneler if n.tur == "yazı" and n.metin == "Merhaba!"), None)
    if y is None:
        return "Ekranda `Merhaba!` yazısı yok: `oyun.yazı(\"Merhaba!\", 20, 20)`"
    if not (0 <= y.x <= p.oyun.genişlik() / 3 and 0 <= y.y <= p.oyun.yükseklik() / 3):
        return f"`Merhaba!` sol üst köşede değil ({_yaz(y.x)}, {_yaz(y.y)}). 20, 20 gibi küçük sayılar yaz."


def oyun():
    p = Program()
    top = p.oyun.bul("daire")
    if top is None:
        return "Ekranda top yok: `top = oyun.daire(200, 0, yarıçap: 15)`"
    once = top.y
    p.kare(15)
    if top.y == once:
        return "Top düşmüyor. `her_kare` içinde topun `y`'sini büyüt: `top.y = top.y + 150 * süre`"
    if top.y < once:
        return "Top yukarı gidiyor. `y` yukarıdan uzaklıktır: aşağı inmesi için büyümeli (`+`)."


def _tus_yonu(p, sepet, tus, yon):
    sepet.x = 300
    p.kare(6, tus)
    fark = sepet.x - 300
    if fark == 0:
        return f"`{tus}` tuşunu basılı tuttum ama sepet kıpırdamadı."
    if fark * yon < 0:
        return f"`{tus}` tuşuna basınca sepet ters yöne gidiyor. Sola gitmek için `x` küçülür, sağa gitmek için büyür."
    if abs(fark) > 400:
        return "Sepet çok hızlı gidiyor; hızı `süre` ile çarp: `400 * süre`"


def oyun_tus():
    p = Program()
    sepet = p.oyun.bul("kare")
    if sepet is None:
        return "Ekranda sepet yok."
    once = sepet.x
    p.kare(6)
    if sepet.x != once:
        return "Hiçbir tuşa basmadan sepet kendiliğinden hareket ediyor."
    return _tus_yonu(p, sepet, "sol", -1) or _tus_yonu(p, sepet, "sağ", 1)


def oyun_puan():
    p = Program()
    sepet, top = p.oyun.bul("kare"), p.oyun.bul("daire")
    if sepet is None or top is None:
        return "Ekranda sepet ve top olmalı."
    p.kare(1)
    if any("Puan: 1" in y for y in p.oyun.yazilar()):
        return "Top daha sepete değmeden puan artıyor. `eğer top.çarpıştı_mı(sepet):` içine yaz."
    yerler = set()
    for n in range(1, 7):
        top.x, top.y = sepet.x, sepet.y
        p.kare(1)
        if not any(f"Puan: {n}" in y for y in p.oyun.yazilar()):
            return (f"Top sepete {n}. kez değdi ama ekranda `Puan: {n}` yazmıyor; "
                    f"\"{' '.join(p.oyun.yazilar())}\" yazıyor.")
        if top.y > sepet.y - 100:
            return "Top sepete değince yukarı dönmedi: `top.git(rastgele(20, 580), 0)`"
        yerler.add(top.x)
    if len(yerler) == 1:
        return "Top hep aynı yere dönüyor. Yeri rastgele olsun: `rastgele(20, 580)`"


def oyun_uzaklik():
    def dene(uzaklik):
        p = Program()
        daireler = [n for n in p.oyun.nesneler if n.tur == "daire"]
        if len(daireler) < 2:
            raise Denenemedi("kedi ve fare")
        kedi, fare = daireler[:2]
        kedi.x, kedi.y, fare.x, fare.y = 200, 200, 200 + uzaklik, 200
        p.kare(1)
        return any("Yakalandın!" in y for y in p.oyun.yazilar()), (fare.x, fare.y)
    yakin, yer = dene(30)
    if not yakin:
        return "Kedi fareye 30 kadar yaklaştı ama yazı `Yakalandın!` olmadı."
    if yer != (500, 100):
        return "Fare yakalanınca `fare.git(500, 100)` ile kaçmalı."
    if dene(80)[0]:
        return "Kedi fareden 80 uzaktayken de `Yakalandın!` yazıyor; uzaklık 40'tan küçükken yazmalı."


def oyun_rekor():
    p = Program({"rekor": 7})
    if p.g.get("rekor") != 7:
        return ("Dosyada 7 rekoru vardı ama oyun başlayınca `rekor` 7 olmadı. "
                "`eğer dosya.var_mı(\"rekor\"):` içine `rekor = dosya.yükle(\"rekor\")` yaz.")
    dosyalar = {}
    p = Program(dosyalar)
    for puan, beklenen in ((3, 3), (1, 3), (5, 5)):
        p.g["puan"] = puan
        p.g["oyun_bitti"]()
        if dosyalar.get("rekor") != beklenen or p.g.get("rekor") != beklenen:
            eski = "ilk oyunda" if puan == 3 else f"rekor {_yaz(3)} iken"
            return (f"Oyun {eski} {puan} puanla bitti; rekor {beklenen} olmalı, dosyada "
                    f"{_yaz(dosyalar.get('rekor'))} var. Puan rekordan büyükse rekoru güncelle, sonra kaydet.")


GOREVLER = {f.__name__: f for f in (pencere, harika, geri_sayim, oyun_ekran, oyun, oyun_tus, oyun_puan,
                                    oyun_uzaklik, oyun_rekor)}


def main(gorev):
    try:
        return {"sorun": GOREVLER[gorev]()}
    except Denenemedi as e:
        return {"denenemedi": str(e)}
    except KeyError as e:
        if traceback.extract_tb(e.__traceback__)[-1].filename == __file__:
            return {"denenemedi": str(e)}      # görevin beklediği komut ya da değer başka adla yazılmış
        hata = e
    except Exception as e:  # noqa: BLE001 - programın kendi yanlışı kullanıcıya anlatılır
        hata = e
    satir = next((c.lineno for c in reversed(traceback.extract_tb(hata.__traceback__))
                  if c.filename == PROGRAM), 0)
    return {"sorun": f"Programı denerken {satir}. satırda sorun çıktı: {T._tyd_hata_metni(hata)}"}


if __name__ == "__main__":
    sonuc = main(sys.argv[1])
    sys.stdout.write("\n" + json.dumps(sonuc, ensure_ascii=False) + "\n")
