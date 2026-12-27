"""Akıllı Düzelt'in TYD bilgisi: her yanlış için olası düzeltmeler ve açıklamaları.

Buradaki işlevler yalnızca ADAY üretir: `Duzeltme` programın bir değişiklikten sonraki tamamıdır.
Adayın gerçekten işe yaradığına motor (tyd_duzeltici.py) karar verir: programı yeniden denetler,
yanlış gitmediyse ya da yeni bir yanlış çıktıysa aday kullanılmaz. Hangisinin istendiği
bilinemeyen yanlışlar için aday üretilmez; `anlat` ne yapılacağını örnekle anlatır.
"""
import os
import re
from dataclasses import dataclass
from typing import Callable, Dict, Iterator, List, Optional, Tuple

from . import arayuz_sozluk as AS
from .agac import Dugum
from .alanlar import ALANLAR
from .alanlar import TURLER as ALAN_TURLERI
from .denetci import YERLESIKLER, YONTEMLER
from .sessiz import cift_adlar, yanlis_yazilmis_mi
from .onarim import SOZCUKLER, degismeyen_sayac, _en_iyi, _girinti, _icerikli, _koseliler, _python_satiri, _Satir, _yazi_disi
from .sozcuk import ANAHTAR
from .teshis import ESANLAM, Teshis, iceren_ad, oner
from .turkce import ascii_katla, kucuk, mesafe
from .uretici import dugumler

SAYI_YAZISI = re.compile(r"\s*[+-]?\d+([.,]\d+)?\s*")
SIKI = False                       # testler True yapar: aday üreten işlevdeki yanlış gizlenmesin
_KARSILASTIRMA = ("=", "<>", "<", ">", "<=", ">=")

TUR_ESANLAM = {
    "int": "sayı", "float": "sayı", "number": "sayı", "tamsayı": "sayı", "tam_sayı": "sayı", "ondalık": "sayı",
    "double": "sayı", "rakam": "sayı", "str": "yazı", "string": "yazı", "metin": "yazı", "text": "yazı",
    "bool": "mantık", "boolean": "mantık", "doğru_yanlış": "mantık", "list": "liste", "dizi": "liste",
    "array": "liste", "dict": "sözlük", "any": "herhangi", "object": "herhangi",
}
UYE_ESANLAM = {
    "append": "ekle", "add": "ekle", "push": "ekle", "remove": "çıkar", "sil": "çıkar", "kaldır": "çıkar",
    "sort": "sırala", "reverse": "ters", "upper": "büyük", "lower": "küçük", "split": "böl",
    "replace": "değiştir", "strip": "kırp", "trim": "kırp", "join": "birleştir", "index": "sıra",
    "contains": "içerir", "get": "al", "keys": "anahtarlar", "values": "değerler", "startswith": "başlıyor_mu",
    "endswith": "bitiyor_mu", "filter": "süz", "map": "dönüştür", "first": "ilk", "last": "son", "at": "öğe",
    "basıldı": "tuş", "basıldı_mı": "tuş", "basılı": "tuş", "basılı_mı": "tuş", "tuş_basıldı": "tuş",
}
_BOS_DEGER = {"sayı": "0", "yazı": '""', "liste": "liste()", "sözlük": "sözlük()", "mantık": "yanlış"}


@dataclass
class Duzeltme:
    kod: str
    satir: int
    baslik: str
    aciklama: str
    guven: float = 0.9
    kesin: bool = False               # önceki hâlin yanlış olduğu her durumda belli (bitmeyen döngü, eksik :)
    kalip: bool = False               # satır tek anlamı olan bir kalıba uydu; aynı satırda ad yanlışı kalmış olabilir
    tahmin: str = ""                  # ne istendiği tam belli değil: kullanıcıya söylenecek öteki olasılık
    durursa: str = ""                 # yalnızca program çalışırken bu satırda bu iletiyle duruyorsa uygulanır


class Program:
    """Programın denetlenmiş hâli ve yerinde değişiklik için yardımcılar."""

    def __init__(self, kod: str, dizin: Optional[str], denetle: Callable):
        self.kod, self.dizin = kod, dizin
        self.kaynak = kod                  # düzeltmelerden önceki program (motor verir)
        self._denetle = denetle
        self.satirlar = kod.split("\n")
        self.agac, self.bilgi, self.teshisler = denetle(kod, dizin)
        self.hatalar: List[Teshis] = [t for t in self.teshisler if t.onem == "hata"]
        self._tipler = self._babalar = self._turler = None
        self._bas = [0]
        for s in self.satirlar:
            self._bas.append(self._bas[-1] + len(s) + 1)

    def yeni(self, kod) -> "Program":
        return Program(kod, self.dizin, self._denetle)

    @property
    def sozdizimi(self) -> int:
        return sum(t.kod[3:5] in ("00", "01") and t.kod not in _DENETCININ for t in self.hatalar)

    @property
    def ilk_takilan(self) -> int:
        """Anlaşılamayan ilk satır (yoksa çok büyük bir sayı)."""
        return min((t.satir for t in self.hatalar if t.kod[3:5] in ("00", "01") and t.kod not in _DENETCININ),
                   default=10 ** 9)

    @property
    def puan(self) -> Tuple[int, int, int]:
        """Küçük olan iyidir. Bir satır düzelince altındaki yanlışlar yeni görünebilir; bu yüzden önce ilk
        anlaşılamayan satırın yerine, sonra yanlışların sayısına bakılır."""
        return -self.ilk_takilan, self.sozdizimi, len(self.hatalar)

    @property
    def tipler(self) -> Dict[int, str]:
        if self._tipler is None:
            try:
                from ..tyd_araclari import _Kayitci
            except ImportError:
                from tyd_araclari import _Kayitci  # type: ignore
            k = _Kayitci(self.agac, self.dizin)
            k.calistir()
            self._tipler = k.tipler
        return self._tipler

    def tip(self, d) -> str:
        return self.tipler.get(id(d), "herhangi")

    def baba(self, d) -> Optional[Dugum]:
        if self._babalar is None:
            self._babalar = {}
            for x in dugumler(self.agac):
                for c in (x.parcalar if x.tur == "Bicimli" else x.cocuklar):
                    if isinstance(c, Dugum):
                        self._babalar[id(c)] = x
        return self._babalar.get(id(d))

    def atalar(self, d) -> Iterator[Dugum]:
        d = self.baba(d)
        while d is not None:
            yield d
            d = self.baba(d)

    def deyimi(self, d) -> Dugum:
        """Düğümün içinde durduğu deyim (gövdenin ya da programın doğrudan çocuğu)."""
        for a in self.atalar(d):
            if a.tur in ("Govde", "Program"):
                return d
            d = a
        return d

    # ----------------------------------------------------------- yer ve metin
    def yer(self, satir: int, sutun: int) -> int:
        return self._bas[satir - 1] + sutun - 1

    def aralik(self, d) -> Tuple[int, int]:
        a, b, c, e = d.aralik()
        return self.yer(a, b), self.yer(c, e)

    def metin(self, d) -> str:
        a, b = self.aralik(d)
        return self.kod[a:b]

    def dugum(self, t: Teshis, *turler) -> Optional[Dugum]:
        """Teşhisin gösterdiği yeri kapsayan en küçük (istenen türdeki) düğüm."""
        a, b = self.yer(t.satir, t.sutun), self.yer(t.bitis_satir, t.bitis_sutun)
        en, boy = None, None
        for d in dugumler(self.agac):
            if turler and d.tur not in turler or d.ilk() is None:
                continue
            x, y = self.aralik(d)
            if x <= a and b <= y and (boy is None or y - x <= boy):
                en, boy = d, y - x
        return en

    def tam(self, t: Teshis) -> List[Dugum]:
        """Tam olarak teşhisin altını çizdiği düğümler (dıştan içe)."""
        yer = (t.satir, t.sutun, t.bitis_satir, t.bitis_sutun)
        return [d for d in dugumler(self.agac) if d.ilk() is not None and d.aralik() == yer]

    def hepsi(self, *turler) -> List[Dugum]:
        if self._turler is None:            # uzun programda ağaç her soruda yeniden gezilmez
            self._turler = {}
            for i, d in enumerate(dugumler(self.agac)):
                if d.ilk() is not None:
                    self._turler.setdefault(d.tur, []).append((self.aralik(d), i, d))
            for r in self._turler.values():
                r.sort()
        r = [x for tur in dict.fromkeys(turler) for x in self._turler.get(tur, ())]
        return [d for _yer, _i, d in (sorted(r) if len(turler) > 1 else r)]

    # ----------------------------------------------------------- değişiklik
    def yama(self, parcalar) -> str:
        """[(baş, bit, yeni)] parçalarını uygular (sondan başa; çakışan parça olmaz)."""
        kod = self.kod
        for a, b, yeni in sorted(parcalar, reverse=True):
            kod = kod[:a] + yeni + kod[b:]
        return kod

    def degistir(self, *ciftler) -> str:
        return self.yama([(*self.aralik(d), yeni) for d, yeni in ciftler])

    def satir_koy(self, n: int, metin: Optional[str]) -> str:
        """n. satırın yerine (None: satır silinir) metin."""
        return "\n".join(self.satirlar[:n - 1] + ([] if metin is None else [metin]) + self.satirlar[n:])

    def araya(self, n: int, *metinler) -> str:
        """n. satırın önüne satırlar ekler."""
        return "\n".join(self.satirlar[:n - 1] + list(metinler) + self.satirlar[n - 1:])

    def blok(self, d) -> Tuple[int, int]:
        """Deyimin ilk satırı ve son satırından sonraki satır (1'den; sondaki boşluklar hariç)."""
        a, _s, b, sutun = d.aralik()
        if sutun == 1 and b > a:
            b -= 1
        return a, b + 1

    def tasi(self, d, hedef: int, girinti: Optional[int] = None) -> str:
        """Deyimi (üstündeki notlarla) hedef satırın önüne taşır."""
        a, b = self.blok(d)
        while a > 1 and self.satirlar[a - 2].strip().startswith("--"):
            a -= 1
        parca = self.satirlar[a - 1:b - 1]
        if girinti is not None:
            parca = kaydir(parca, girinti - _girinti(parca[0]))
        r = list(self.satirlar)
        if hedef <= a:
            del r[a - 1:b - 1]
            r[hedef - 1:hedef - 1] = parca
        else:
            r[hedef - 1:hedef - 1] = parca
            del r[a - 1:b - 1]
        return "\n".join(r)

    def kullan_yeri(self) -> int:
        """Yeni bir `kullan` ya da başlangıç değeri için ilk uygun satır."""
        n = 1
        for d in self.agac.deyimler:
            if d.tur not in ("Kullan", "KullanAlan", "Tema"):
                break
            n = self.blok(d)[1]
        if n == 1:
            while n <= len(self.satirlar) and self.satirlar[n - 1].strip().startswith("--"):
                n += 1
            if n > len(self.satirlar):
                n = 1
        return n

    def atamalar(self, ad: str) -> List[Dugum]:
        return [d for d in self.hepsi("Atama") if d.hedef.tur == "Ad" and d.hedef.ad == ad]

    def adlar(self, ad: str) -> List[Dugum]:
        return [d for d in self.hepsi("Ad") if d.ad == ad]

    @property
    def adlar_kumesi(self) -> set:
        return set(self.bilgi.program_degerleri) | set(self.bilgi.islevler) | {a for a, _d in self.bilgi.alanlar} \
            | set(re.findall(r"(?m)^\s*(?:sabit |hesapla )?(\w+) = ", self.kod))

    def tanimsiz_kullanim_yok(self, ad: str) -> bool:
        """Ad yalnızca değer aldığı satırlarda mı geçiyor? Anlaşılamayan satırlar ağaçta olmadığı için metne bakılır."""
        disi = "\n".join(_yazi_disi(s.split("--")[0], str) for s in self.satirlar)
        gecen = len(re.findall(rf"(?<!\w){re.escape(ad)}(?!\w)", re.sub(r'"[^"\n]*"', "", disi)))
        return not self.okunan(ad) and gecen <= len(self.atamalar(ad))

    def okunan(self, ad: str) -> int:
        """Adın değer verilmeden kullanıldığı yer sayısı."""
        return sum(not (self.baba(d) is not None and self.baba(d).tur == "Atama" and self.baba(d).hedef is d)
                   for d in self.adlar(ad))

    def yeniden_adlandir(self, ad: str, yeni: str) -> str:
        """Adın tanımını ve bütün kullanımlarını değiştirir."""
        yerler = {self.aralik(d)[0] for d in self.adlar(ad)}
        for d in self.hepsi("Islev", "TurTanim", "OgeTanim", "Girdi", "Hesapla"):
            if d.ad == ad:
                yerler.add(self.yer(d.ad_b.satir, d.ad_b.sutun))
        for d in self.hepsi("Her", "EkranHer"):
            if d.degisken == ad:
                yerler.add(self.yer(d.degisken_b.satir, d.degisken_b.sutun))
        return self.yama([(y, y + len(ad), yeni) for y in yerler])


# Kodu 01xx olan ama denetçiden gelen (satır anlaşılmış) yanlışlar.
_DENETCININ = {"TYD0120", "TYD0121", "TYD0122", "TYD0124", "TYD0125", "TYD0126", "TYD0127", "TYD0128", "TYD0129",
               "TYD0130", "TYD0131", "TYD0132", "TYD0133", "TYD0152", "TYD0153", "TYD0165", "TYD0166", "TYD0142"}

_URETICILER: Dict[str, List[Callable]] = {}


def kodlar(*k):
    def sar(f):
        for x in k:
            _URETICILER.setdefault(x, []).append(f)
        return f
    return sar


def adaylar(p: Program, t: Teshis) -> Iterator[Duzeltme]:
    for f in _URETICILER.get(t.kod, ()):
        try:
            yield from f(p, t)
        except (IndexError, AttributeError, ValueError, KeyError, TypeError):
            if SIKI:
                raise
            continue                          # ağaç eksik (satır anlaşılmamış): bu yoldan aday yok


# ------------------------------------------------------------------ küçük yardımcılar
def kaydir(satirlar: List[str], n: int) -> List[str]:
    if n >= 0:
        return [" " * n + s if s.strip() else s for s in satirlar]
    return [s[min(-n, _girinti(s)):] for s in satirlar]


def bloga_alinan(p, kod) -> str:
    """Araya giren sola yaslı satır yukarıdaki bloğa alındıysa öteki olasılık: altındakilerin kendi eğer satırı unutulmuş."""
    yeni = kod.split("\n")
    fark = [i for i, (a, b) in enumerate(zip(p.satirlar, yeni)) if a != b] if len(yeni) == len(p.satirlar) else []
    if len(fark) != 1:
        return ""
    n = fark[0]
    if p.satirlar[n].strip() != yeni[n].strip():
        # yazdır zar1 zar2  →  yazdır zar1, zar2
        m = next((m for m in re.finditer(r"(?<![\w.])(\w+), *(\w+)(?![\w(.])", yeni[n])
                  if re.search(rf"(?<!\w){m[1]} +{m[2]}(?!\w)", p.satirlar[n]) and _sayi_mi(p, m[1]) and _sayi_mi(p, m[2])), None)
        return f"İki sayı yan yana yazılacak diye düşündüm. Toplanacaksa virgül yerine + yaz: {m[1]} + {m[2]}" if m else ""
    ust = next((s for s in reversed(yeni[:n]) if _icerikli(s)), "")
    alt = next((s for s in yeni[n + 1:] if _icerikli(s)), "")
    if _girinti(p.satirlar[n]) < _girinti(yeni[n]) == _girinti(ust) == _girinti(alt):
        return f"Bu satır yukarıdaki bloğun içinde değilse onu geri çek; altındaki satırların üstüne de kendi satırını " \
               f"yaz (eğer ...: gibi): {alt.strip()[:50]}"
    return ""


def parantez_belirsiz(satir) -> bool:
    """ver 2 * en + boy): fazla ) mi var, ( mi unutulmuş? İkisinin sonucu ayrı."""
    derin, islecler, disi = 0, set(), _yazi_disi(satir, str)
    for c in disi:
        derin += (c == "(") - (c == ")")
        if derin < 0:
            return bool(islecler & set("+-")) and bool(islecler & set("*/%"))
        if derin == 0:
            islecler |= {c} & set("+-*/%")
    return False


def belli_yanlis(p, kod) -> bool:
    """Aday, yanlışı giderse de programın anlamını tahminle değiştiriyor mu? Boşlukları değiştirilen satır belli ki o bloğun değil: içi unutulmuş blok başka bir satırla doldurulmuş ya da
    içi unutulmuş eğer sola alınıp yanındaki satırları içine almış."""
    if kendine_alinan(p, kod):
        return True
    yeni = kod.split("\n")
    if len(yeni) == len(p.satirlar) and any(a != b and b.count(")") < a.count(")") and b.count("(") == a.count("(")
                                            and parantez_belirsiz(a) for a, b in zip(p.satirlar, yeni)):
        return True
    if len(yeni) != len(p.satirlar):
        return False
    fark = [i for i, (a, b) in enumerate(zip(p.satirlar, yeni)) if a != b]
    if len(fark) != 1 or p.satirlar[fark[0]].strip() != yeni[fark[0]].strip():
        return False
    n = fark[0]
    eski, simdi = _girinti(p.satirlar[n]), _girinti(yeni[n])
    ust = next((s for s in reversed(yeni[:n]) if _icerikli(s)), "")
    alt = next((s for s in yeni[n + 1:] if _icerikli(s)), "")
    if simdi > eski:
        if _girinti(ust) == simdi and re.match(r"\s*(ver|dur)\b", ust):
            return True                             # ver'den sonraki satır hiç çalışmaz
        return ust.rstrip().endswith(":") and _girinti(ust) % 4 == 0 and 0 < eski < _girinti(ust) and eski % 4 == 0
    return yeni[n].rstrip().endswith(":") and not re.match(r"\s*(değilse|olmazsa)\b", yeni[n]) \
        and _girinti(alt) >= eski and eski % 4 == 0 and _girinti(ust) >= eski


def kendine_alinan(p, kod) -> bool:
    """komut öde(m): satırının altı boş, hemen altında öde(30) ya da yazdır "Bitti" var: içeri alınan satır komutun
    kendisini çağırıyor ya da komutun hiçbir girdisini kullanmıyorsa o satır komutun değildir; komutun içi unutulmuştur."""
    yeni = kod.split("\n")
    if len(yeni) != len(p.satirlar):
        return False
    for i, (a, b) in enumerate(zip(p.satirlar, yeni)):
        if a != b and a.strip() == b.strip() and not _girinti(a) and _girinti(b):
            ust = next((s for s in reversed(yeni[:i]) if _icerikli(s) and _girinti(s) < _girinti(b)), "")
            m = re.match(r"\s*komut\s+(\w+)\s*(?:\(([^()]*)\))?", ust)
            her = re.search(r"içindeki her (\w+) için\s*:", ust)
            if her and not any(re.search(rf"(?<![\w.]){her[1]}(?!\w)", x) for x in yeni[i:] if _girinti(x) or x == b):
                return True                         # her meyve için: satırının içi boş, altındaki yazdır toplam döngünün değil
            if not m:
                continue
            girdiler = re.findall(r"(?:^|,)\s*(\w+)", m[2] or "")
            icine = [x for x, z in zip(yeni[i:], p.satirlar[i:]) if x != z and x.strip() == z.strip()]
            if re.search(rf"(?<![\w.]){m[1]}\s*\(", _yazi_disi(b, str)) or girdiler and m[1] != "her_kare" and not any(
                    re.search(rf"(?<![\w.])(?:{'|'.join(girdiler)})(?!\w)|^\s*ver\s", x) for x in icine):
                return True
    return False


def tek_harf(ad: str, adlar_) -> Optional[str]:
    """Kısa adlarda tek harflik fark: uan → puan, yarş → yaş. Ancak başka bir kanıt da varsa kullanılır."""
    k = ascii_katla(kucuk(ad))
    yakin = [b for b in dict.fromkeys(adlar_) if b != ad and mesafe(k, ascii_katla(kucuk(b))) <= 1
             and max(len(ad), len(b)) >= 2 and not (len(ad) == len(b) == 1) and not cift_adlar(ad, b)]
    return yakin[0] if len(yakin) == 1 else None


def benzer(ad: str, adlar_) -> Optional[Tuple[int, str]]:
    """Ada açıkça benzeyen TEK ad: (uzaklık, ad). puan1 ile puan2 benzer sayılmaz; kısa adlarda yalnızca
    büyük-küçük ve Türkçe harf farkı kabul edilir."""
    k = ascii_katla(kucuk(ad))
    puanli = sorted((mesafe(k, ascii_katla(kucuk(b))), b) for b in dict.fromkeys(adlar_) if b != ad)
    if not puanli or len(puanli) > 1 and puanli[1][0] == puanli[0][0]:
        return None
    uzaklik, b = puanli[0]
    if uzaklik > (0 if len(ad) < 4 else 1 if len(ad) < 7 else 2):
        return None
    return None if cift_adlar(ad, b) else (uzaklik, b)


def _yalin(d) -> Dugum:
    while d.tur == "Paren":
        d = d.ic
    return d


def _cagri_mi(d, ad) -> bool:
    return d.tur == "Cagri" and d.hedef.tur == "Ad" and d.hedef.ad == ad


def _sayisal(d) -> bool:
    """"30" bir sayı olabilir; "0555" ise numaradır, sayı yapılınca değişir."""
    return d.tur == "Yazi" and bool(SAYI_YAZISI.fullmatch(d.deger)) and not re.match(r"\s*[+-]?0\d", d.deger)


def _sayi(d) -> str:
    return d.deger.strip().replace(",", ".")


def _uye_cagrisi(d, *adlar) -> bool:
    return d.tur == "Cagri" and d.hedef.tur == "Uye" and d.hedef.ad in adlar


# ------------------------------------------------------------------ sayı beklenen yerde yazı
def _hesap_mi(v) -> bool:
    """can - 1, a + b * 2: sayılar sayı olunca kendisi de sayı olan ifade"""
    v = _yalin(v)
    if v.tur == "Ikili":
        return v.op in ("+", "-", "*", "/", "%") and _hesap_mi(v.sol) and _hesap_mi(v.sag)
    return v.tur in ("Sayi", "Ad") or v.tur == "Tekli" and v.op == "-"


def _kaynak_parcalari(p, ad) -> Optional[Tuple[list, bool]]:
    """Adın bütün değerlerini sayı yapan değişiklikler: [(düğüm, yeni)], girdi mi?"""
    parcalar, girdi = [], False
    # seçim = ""  seçim <> 0 iken: başlangıç 0 yapılırsa döngü hiç dönmez
    sifirla = any(d.op in ("=", "<>") and {x.ad if x.tur == "Ad" else p.metin(x) for x in map(_yalin, (d.sol, d.sag))}
                  == {ad, "0"} for d in p.hepsi("Ikili"))
    for a in p.atamalar(ad):
        v = _yalin(a.deger)
        if _cagri_mi(v, "girdi"):
            parcalar.append((v, f"sayıya({p.metin(v)})"))
            girdi = True
        elif _sayisal(v):
            parcalar.append((v, _sayi(v)))
        elif v.tur == "Yazi" and not v.deger.strip():
            if not sifirla:
                parcalar.append((v, "0"))
        elif p.tip(v) != "sayı" and not _hesap_mi(v):
            return None
    return (parcalar, girdi) if parcalar else None


def sayi_yap(p: Program, *dugumler_, satir: int) -> Iterator[Duzeltme]:
    """Değerler sayı olmalı ama yazı: kaynağında (girdi, tırnaklı sayı) düzeltilir."""
    if len(dugumler_) > 1:                      # a * b: ikisi birden düzelmeden yanlış gitmez
        parcalar, girdi = {}, False
        for d in map(_yalin, dugumler_):
            if _sayisal(d):
                parcalar[id(d)] = (d, _sayi(d))
            elif _cagri_mi(d, "girdi"):
                parcalar[id(d)], girdi = (d, f"sayıya({p.metin(d)})"), True
            else:
                k = _kaynak_parcalari(p, d.ad) if d.tur == "Ad" else None
                if k is None:
                    break
                parcalar.update({id(x): (x, y) for x, y in k[0]})
                girdi |= k[1]
        else:
            ilk = min(p.aralik(x)[0] for x, _y in parcalar.values())
            yield Duzeltme(p.degistir(*parcalar.values()), p.kod.count("\n", 0, ilk) + 1,
                           "Değerler sayı yapıldı: " + ", ".join(y for _x, y in parcalar.values())[:90],
                           GIRDI_ACIKLAMA if girdi else TIRNAK_ACIKLAMA, 0.94)
        return
    d = _yalin(dugumler_[0])
    if _sayisal(d):
        yield Duzeltme(p.degistir((d, _sayi(d))), satir, f"{p.metin(d)} tırnaktan çıkarıldı: {_sayi(d)}",
                       TIRNAK_ACIKLAMA, 0.93)
        return
    if _cagri_mi(d, "girdi"):
        yield Duzeltme(p.degistir((d, f"sayıya({p.metin(d)})")), satir, "girdi(...) sayıya çevrildi",
                       GIRDI_ACIKLAMA, 0.95)
        return
    if d.tur != "Ad":
        return
    k = _kaynak_parcalari(p, d.ad)
    if k is not None:
        parcalar, girdi = k
        ilk = p.aralik(parcalar[0][0])[0]
        n = p.kod.count("\n", 0, ilk) + 1
        yield Duzeltme(p.degistir(*parcalar), n, f"\"{d.ad}\" sayı yapıldı: {parcalar[0][1]}",
                       (GIRDI_ACIKLAMA if girdi else TIRNAK_ACIKLAMA)
                       + f" \"{d.ad}\" {satir}. satırda sayı olarak kullanılıyor.", 0.95 if girdi else 0.92)
    # Aynı ad başka yerde yazı olarak gerekiyorsa yalnızca burada çevrilir.
    if any(_cagri_mi(_yalin(a.deger), "girdi") for a in p.atamalar(d.ad)) or _giris_mi(p, d.ad):
        yield Duzeltme(p.degistir((d, f"sayıya({d.ad})")), satir, f"\"{d.ad}\" burada sayıya çevrildi",
                       "Klavyeden gelen (girdi ya da giriş) bir yazıdır; hesap için sayıya(...) ile "
                       "sayıya çevrilir.", 0.88)


TIRNAK_ACIKLAMA = ("Tırnak içindeki \"5\" bir yazıdır, sayı değildir; onunla hesap ve büyük mü küçük mü "
                   "karşılaştırması yapılamaz. Sayılar tırnaksız yazılır.")
GIRDI_ACIKLAMA = ("girdi(...) her zaman yazı verir; kullanıcı 12 yazsa bile o \"12\" yazısıdır. Hesap yapmak ya da "
                  "büyük mü küçük mü diye bakmak için sayıya(...) ile sayıya çevrilir.")


def _giris_mi(p, ad) -> bool:
    return any(d.ad == "giriş" and d.deger is not None and d.deger.tur == "Ad" and d.deger.ad == ad
               for d in p.hepsi("Oge"))


@kodlar("TYD0301")
def _islem(p, t):
    d = next((x for x in p.tam(t) if x.tur in ("Ikili", "Tekli")), None) or p.dugum(t, "Ikili")
    if d.tur == "Tekli":
        yield from sayi_yap(p, d.ic, satir=t.satir)
        return
    sol, sag, op = _yalin(d.sol), _yalin(d.sag), d.op
    ts, tg = p.tip(sol), p.tip(sag)
    deyim = p.deyimi(d)
    if op == "+" and "liste" in (ts, tg) and ts != tg:
        l, x = (sol, sag) if ts == "liste" else (sag, sol)
        if deyim.tur == "Atama" and l.tur == "Ad" and deyim.hedef.tur == "Ad" and deyim.hedef.ad == l.ad \
                and _yalin(deyim.deger) is d:
            basa = l is sag
            yontem = "ekle_başa" if basa else "ekle"
            yield Duzeltme(p.degistir((deyim, f"{l.ad}.{yontem}({p.metin(x)})")), t.satir,
                           f"Listeye {yontem} ile eklendi: {l.ad}.{yontem}({p.metin(x)})",
                           "+ iki listeyi birleştirir; listeye tek bir öğe koymak için ekle kullanılır.", 0.93)
        elif tg != "sayı" and ts != "sayı" and deyim.tur != "Yazdir":      # sayılar + 1: her sayıya mı, sona mı?
            yield Duzeltme(p.degistir((x, f"liste({p.metin(x)})")), t.satir,
                           f"Eklenecek öğe listeye alındı: liste({p.metin(x)})",
                           "+ yalnızca liste ile listeyi birleştirir.", 0.8)
        return
    if op == "*" and {ts, tg} == {"yazı", "sayı"}:
        y, n = (sol, sag) if ts == "yazı" else (sag, sol)
        if y.tur == "Yazi" and not _sayisal(y):
            yield Duzeltme(p.degistir((d, f"{p.metin(y)}.tekrar({p.metin(n)})")), t.satir,
                           f"Yazı tekrar ile çoğaltıldı: {p.metin(y)}.tekrar({p.metin(n)})",
                           "Yazı çarpılmaz; bir yazıyı arka arkaya yazmak için tekrar kullanılır.", 0.94)
            return
    yazilar = [x for x, tip in ((sol, ts), (sag, tg)) if tip == "yazı"]
    if yazilar and op != "+" and not (op == "-" and any(x.tur == "Yazi" and not _sayisal(x) for x in yazilar)):
        yield from sayi_yap(p, *yazilar, satir=t.satir)


@kodlar("TYD0307", "TYD0533")
def _tekrar(p, t):
    d = p.tam(t)[-1] if t.kod == "TYD0533" else p.tam(t)[0]
    tip = p.tip(_yalin(d))
    if tip == "yazı":
        yield from sayi_yap(p, d, satir=t.satir)
    elif tip in ("liste", "sözlük") and t.kod == "TYD0307":
        yield Duzeltme(p.degistir((d, f"uzunluk({p.metin(d)})")), t.satir,
                       f"Tekrar sayısı uzunluk({p.metin(d)}) yapıldı",
                       "\"kez tekrarla\"dan önce kaç kez olduğunu söyleyen bir sayı gelir; listede kaç öğe olduğunu "
                       "uzunluk(...) verir.", 0.88)


@kodlar("TYD0132", "TYD0514", "TYD0314", "TYD0602", "TYD0133")
def _sayi_istenen(p, t):
    if "sayı" not in t.asil_ileti.split(";")[0]:
        return
    d = p.tam(t)[-1]
    if _yalin(d).tur in ("Yazi", "Ad", "Cagri") and p.tip(_yalin(d)) == "yazı":
        yield from sayi_yap(p, d, satir=t.satir)


# ------------------------------------------------------------------ koşullar
def _kosul_metni(p, d, degil=False) -> Optional[Tuple[str, str]]:
    m, tip = p.metin(d), p.tip(_yalin(d))
    if _yalin(d).tur == "Ikili" and d.tur != "Paren" and tip in ("sayı", "yazı"):
        m = f"({m})"
    if tip == "sayı":
        return f"{m} {'=' if degil else '<>'} 0", "0 değilse"
    if tip == "yazı":
        return f'{m} {"=" if degil else "<>"} ""', "boş değilse"
    if tip == "liste":
        return f"{'' if degil else 'değil '}{m}.boş_mu()", "içinde bir şey varsa"
    if tip == "sözlük":
        return f"uzunluk({m}) {'=' if degil else '>'} 0", "içinde bir şey varsa"
    return None


@kodlar("TYD0302")
def _kosul(p, t):
    d = p.tam(t)[0]
    baba = p.baba(d)
    while baba is not None and baba.tur == "Paren":
        d, baba = baba, p.baba(baba)
    # renk = "mavi" veya "yeşil"  →  renk = "mavi" veya renk = "yeşil"
    kok = baba
    while kok is not None and p.baba(kok) is not None and p.baba(kok).tur == "Ikili" and p.baba(kok).op in ("ve", "veya"):
        kok = p.baba(kok)
    if kok is not None and kok.tur == "Ikili" and kok.op in ("ve", "veya"):
        yanlar, isler = [], []

        def duz(x):
            if x.tur == "Ikili" and x.op in ("ve", "veya"):
                duz(x.sol)
                isler.append(x)
                duz(x.sag)
            else:
                yanlar.append(x)
        duz(kok)
        son, parcalar = None, []
        for x in yanlar:
            y = _yalin(x)
            if y.tur == "Ikili" and y.op in _KARSILASTIRMA:
                son = y
            elif son is not None and p.tip(y) not in ("mantık", "herhangi") and p.tip(y) == p.tip(_yalin(son.sag)):
                parcalar.append((x, f"{p.metin(son.sol)} {son.op} {p.metin(x)}"))
            else:
                parcalar = None
                break
        if parcalar and son.op not in ("=", "<>"):
            return                                  # x < 0 veya 10: ikinci yanda ne istendiği bilinemez
        if parcalar:
            ek = ""
            ters = "ve" if son.op == "<>" else "veya"
            if all(i.op != ters for i in isler):
                # x <> 1 veya 2: "ikisi de değilse"; x = 1 ve 2: "ikisinden biriyse" demektir
                parcalar += [(next(c for c in i.cocuklar if not isinstance(c, Dugum)), ters) for i in isler]
                ek = " \"İkisi de değilse\" demek için veya değil ve kullanılır." if ters == "ve" else \
                    " \"İkisinden biriyse\" demek için ve değil veya kullanılır."
            elif any(i.op != ters for i in isler):
                return
            yamalar = [(*(p.aralik(x) if isinstance(x, Dugum) else (p.yer(x.satir, x.sutun), p.yer(*x.bitis))), y)
                       for x, y in parcalar]
            yield Duzeltme(p.yama(yamalar), t.satir, f"Karşılaştırma iki yanda da yazıldı: {parcalar[0][1]}",
                           "ve / veya'nın iki yanında da tam bir soru olmalı. \"x = 1 veya 2\" TYD'ye göre "
                           "\"x = 1\" veya yalnızca \"2\" demektir." + ek, 0.95)
            return
    degil = baba is not None and baba.tur == "Tekli" and baba.op == "değil"
    y = _kosul_metni(p, d, degil)
    if y is None:
        return
    hedef = baba if degil else d
    guven = 0.86
    yield Duzeltme(p.degistir((hedef, y[0])), t.satir, f"Koşul açıkça yazıldı: {y[0]}",
                   f"eğer ve iken bir soru ister (doğru ya da yanlış). \"{p.metin(d)}\" tek başına bir soru değil; "
                   f"\"{y[1]}\" demek için böyle yazılır.", guven)


def _parcalar(s: _Satir):
    """Satırın koşul bölümü: belirteçlerin (ilk, sondan sonraki) sırası."""
    b = s.b
    i = 0
    if b[0].metin in ("değilse", "degilse") and len(b) > 1:
        i = 2
    elif b[0].metin in ("eğer", "eger", "ver", "yazdır", "doğrula", "yazdir"):
        i = 1
    elif len(b) > 1 and b[1].metin == "=" and not any(x.metin == "iken" for x in b):
        i = 2
    j = len(b)
    if b[-1].metin == ":":
        j -= 1
    if j and b[j - 1].metin == "iken":
        j -= 1
    return i, j


def _satir_adayi(p, t, yeni, baslik, aciklama, guven, kesin=False, **k):
    return Duzeltme(p.satir_koy(t.satir, yeni), t.satir, baslik, aciklama, guven, kesin, **k)


@kodlar("TYD0159", "TYD0004")
def _dugmenin_ici(p, t):
    """düğme "Artır" (iki nokta da tıklanınca: da yok) altında puan = puan + 1"""
    n = t.satir - 1
    ust = next((i for i in range(n - 1, -1, -1) if _icerikli(p.satirlar[i])), None)
    if ust is None or not re.match(r"\s*düğme\b", p.satirlar[ust]) or p.satirlar[ust].rstrip().endswith(":"):
        return
    g = _girinti(p.satirlar[ust])
    son = n
    while son < len(p.satirlar) and (not p.satirlar[son].strip() or _girinti(p.satirlar[son]) > g):
        son += 1
    ic = p.satirlar[n:son]
    if _girinti(p.satirlar[n]) <= g or not re.match(r"\s*(\w+(\.\w+)*\s*(=|\()|yazdır\b|eğer\b)", ic[0]):
        return
    fark = g + 8 - _girinti(ic[0])
    yeni = p.satirlar[:ust] + [p.satirlar[ust].rstrip() + ":", " " * (g + 4) + "tıklanınca:"] + kaydir(ic, fark) \
        + p.satirlar[son:]
    yield Duzeltme("\n".join(yeni), ust + 1, "Düğmeye tıklanınca: eklendi",
                   "Düğmeye basılınca olacaklar, düğmenin altındaki tıklanınca: bloğuna yazılır; düğme satırı da iki "
                   "nokta ile biter.", 0.97)


@kodlar("TYD0100", "TYD0107")
def _isaret_yazisi(p, t):
    """eğer işlem = -  →  eğer işlem = "-":"""
    eski = p.satirlar[t.satir - 1].rstrip()
    yeni = _yazi_disi(eski, lambda x: re.sub(r"(=|<>)\s*([-+*/%])(?=\s*(:|$|ve\b|veya\b|iken\b))", r'\1 "\2"', x))
    if yeni != eski:
        if re.match(r"\s*(değilse )?eğer\b", yeni) and not yeni.endswith(":"):
            yeni += ":"
        yield _satir_adayi(p, t, yeni, "İşaret tırnağa alındı", "Tek başına + - * / bir hesap işaretidir; yazı olarak "
                           "karşılaştırılacaksa çift tırnak içine alınır.", 0.95)


@kodlar("TYD0202", "TYD0006", "TYD0100", "TYD0101", "TYD0103", "TYD0107", "TYD0201")
def _birden_ona_kadar(p, t):
    """için i 1den 10a kadar:  →  aralık(1, 10) içindeki her i için:"""
    m = re.match(r"(\s*)(?:(?:her|için|for)\s+)?([^\W\d]\w*)\s+(?:için\s+)?(\d+)\s*['’]?\s*[dt][ea]n\s+(\d+)\s*['’]?\s*"
                 r"[yn]?[ea]\s+kadar\s*(?:için)?\s*:?$", p.satirlar[t.satir - 1].rstrip())
    if m:
        yield _satir_adayi(p, t, f"{m[1]}aralık({m[3]}, {m[4]}) içindeki her {m[2]} için:", "Sayma döngüsü düzeltildi",
                           f"{m[3]} ile {m[4]} arasındaki sayıları tek tek almak için aralık({m[3]}, {m[4]}) kullanılır; "
                           "ikisi de içindedir.", 0.95)


def kolun_basi(p, t) -> bool:
    """değilse: üstündeki eğer satırı anlaşılmadığı için boşta kaldıysa yeri doğrudur, içeri alınmaz."""
    if t.kod != "TYD0004":
        return False
    satir = p.satirlar[t.satir - 1]
    return bool(re.match(r"\s*(değilse|olmazsa)\b", satir)) and any(
        _girinti(s) == _girinti(satir) and re.match(r"\s*(değilse eğer|eğer|dene)\b", s) for s in p.satirlar[:t.satir - 1])


def _uyelik(satir, bilinen=None) -> Optional[Tuple[str, str]]:
    """x in y, x y içinde  →  y.içerir(x). (yeni satır, soru); böyle bir soru yoksa None."""
    x = r'("[^"]*"|(?<![\w.])\d+(?:\.\d+)?|(?!(?:if|elif|while|not|eğer|ve|veya|değil)\b)[^\W\d]\w*)'
    y = r"((?!(?:in|not)\b)[^\W\d]\w*)"
    for desen, ne, nerede, degil in (
            (rf"{x} (?:not|değil) in {y}", 1, 2, "değil "), (rf"{x} in {y}", 1, 2, ""),
            (rf"{x} {y} içinde(?:yse| ise| varsa)?(?!\w)", 1, 2, ""),
            (rf"{y} içinde {x}(?: varsa| var mı| var)?(?=\s*:?$)", 2, 1, "")):
        m = re.search(desen, satir)
        if m and (bilinen is None or m[nerede] in bilinen and (m[ne][0] in '"0123456789' or m[ne] in bilinen)):
            soru = f"{degil}{m[nerede]}.içerir({m[ne]})"
            return satir[:m.start()] + soru + satir[m.end():], soru
    return None


@kodlar("TYD0139", "TYD0151", "TYD0100", "TYD0101", "TYD0107")
def _icinde_mi(p, t):
    """eğer isim telefon içinde / eğer isim in telefon  →  eğer telefon.içerir(isim)"""
    eski = p.satirlar[t.satir - 1].rstrip()
    eski = re.sub(r"^(\s*)if\b", r"\1eğer", re.sub(r"^(\s*)(elif|else if)\b", r"\1değilse eğer", eski))
    if not re.match(r"\s*(değilse\s+)?eğer\b", eski):
        return
    yeni = _uyelik(eski, p.adlar_kumesi)
    if yeni is not None:
        yield _satir_adayi(p, t, yeni[0].rstrip(" :") + ":", f"Şöyle soruldu: {yeni[1]}",
                           "Bir şeyin listede, sözlükte ya da yazıda olup olmadığını içerir(...) söyler.", 0.96)


@kodlar("TYD0105")
def _zincir(p, t):
    s = _Satir(p.satirlar[t.satir - 1])
    i, j = _parcalar(s)
    derinlik, isler = 0, []
    for k in range(i, j):
        m = s.b[k].metin
        derinlik += {"(": 1, ")": -1}.get(m, 0)
        if derinlik == 0 and m in ("ve", "veya"):
            isler.append((k, "|"))
        elif derinlik == 0 and m in _KARSILASTIRMA:
            isler.append((k, m))
    yeni, degisti = s.metin, []
    for (a, x), (b, y) in reversed(list(zip(isler, isler[1:]))):
        if "|" in (x, y):
            continue
        orta = s.metin[s.b[a + 1].sutun:s.bitis(s.b[b - 1])]
        yer = s.bitis(s.b[b - 1])
        yeni = yeni[:yer] + f" ve {orta}" + yeni[yer:]
        degisti.append(orta)
    if degisti:
        yield _satir_adayi(p, t, yeni, f"Karşılaştırma ikiye bölündü: {yeni.strip()}",
                           "TYD'de 5 < x < 10 tek seferde sorulmaz; iki soru ve ile birleştirilir.", 0.97)


@kodlar("TYD0106")
def _ve_veya(p, t):
    s = _Satir(p.satirlar[t.satir - 1])
    i, j = _parcalar(s)
    derinlik, bolumler, bas = 0, [], i
    for k in range(i, j):
        m = s.b[k].metin
        derinlik += {"(": 1, ")": -1}.get(m, 0)
        if derinlik == 0 and m == "veya":
            bolumler.append((bas, k))
            bas = k + 1
    bolumler.append((bas, j))
    yeni = s.metin
    for a, b in reversed(bolumler):
        d = 0
        for k in range(a, b):
            d += {"(": 1, ")": -1}.get(s.b[k].metin, 0)
            if d == 0 and s.b[k].metin == "ve":
                x, y = s.b[a].sutun, s.bitis(s.b[b - 1])
                yeni = yeni[:x] + "(" + yeni[x:y] + ")" + yeni[y:]
                break
    if yeni != s.metin:
        yield _satir_adayi(p, t, yeni, f"Parantez kondu: {yeni.strip()}",
                           "ve ile veya yan yana gelince hangisinin önce yapılacağı belli olmaz. Ben önce ve'yi "
                           "parantez içine aldım (matematikteki çarpma gibi). Sen önce veya'yı istiyorsan parantezi "
                           "onun çevresine taşı.", 0.78, tahmin="Önce veya'ya bakılsın istiyorsan parantezi veya'nın iki "
                           "yanının çevresine taşı.")


@kodlar("TYD0100")
def _eksik_sol(p, t):
    """x > 5 ve < 10  →  x > 5 ve x < 10"""
    s = _Satir(p.satirlar[t.satir - 1])
    i, j = _parcalar(s)
    yeni, eklenen = s.metin, None
    for k in range(j - 1, i, -1):
        if s.b[k].metin in _KARSILASTIRMA and s.b[k - 1].metin in ("ve", "veya"):
            q = next((q for q in range(k - 2, i - 1, -1) if s.b[q].metin in _KARSILASTIRMA), None)
            if q is None:
                return
            r = q - 1
            while r > i and s.b[r - 1].metin not in ("ve", "veya", "(", "değil") + _KARSILASTIRMA:
                r -= 1
            eklenen = s.metin[s.b[r].sutun:s.bitis(s.b[q - 1])]
            yeni = yeni[:s.b[k].sutun] + eklenen + " " + yeni[s.b[k].sutun:]
    if eklenen:
        yield _satir_adayi(p, t, yeni, f"ve / veya'dan sonra {eklenen} yazıldı",
                           "ve / veya'nın iki yanında da tam bir soru olmalı: neyin karşılaştırıldığı ikinci yanda "
                           "da yazılır.", 0.96)


@kodlar("TYD0143")
def _acilis_tirnagi(p, t):
    """yazdır 2 + 3 =", 2 + 3: eksik tırnak, sayılarla başlayan yazının en başındaydı"""
    satir = p.satirlar[t.satir - 1]
    if satir.count('"') != 1:
        return
    i = satir.index('"')
    bas = max(satir.rfind(x, 0, i) + len(x) for x in ("(", ", ", "yazdır ", "yazı ", " = " if satir[:i].count("=") < 2
                                                     and "yazdır" not in satir[:i] else "("))
    if bas > 0 and re.match(r"\s*\d[\d\s+*/x=-]*$", satir[bas:i]):
        yield _satir_adayi(p, t, satir[:bas] + '"' + satir[bas:], "Yazının başına \" kondu",
                           "Her yazı \" ile başlar, \" ile biter; burada baştaki unutulmuştu.", 0.9)


@kodlar("TYD0005")
def _kapanis_tirnagi(p, t):
    """pencere "Sayaç:  →  pencere "Sayaç":"""
    satir = p.satirlar[t.satir - 1].rstrip()
    m = re.search(r" ile (\w+)\b", satir[satir.rfind('"') + 1:])
    if satir.count('"') % 2 and m and m[1] in AS.TUM_AYARLAR:       # pencere "Sayaç ile genişlik 300:
        bas = satir.rfind('"') + 1
        y = bas + m.start()
        arti = re.search(r"\s*\+ ([^\W\d]\w*)", satir[bas:y])
        if arti and (arti[1] in p.adlar_kumesi or arti[1] in YERLESIKLER):     # yazı "Puan:  + puan ile boyut 28
            return
        yield _satir_adayi(p, t, satir[:y] + '"' + satir[y:], "Yazının sonuna \" kondu",
                           "Yazı, ile sözcüğünden önce bitiyordu; tırnağı kapanmamıştı.", 0.94)
    if satir.count('"') % 2 and satir.endswith(":"):
        yield _satir_adayi(p, t, satir[:-1].rstrip() + '":', "Yazının sonuna \" kondu",
                           "Her yazı \" ile başlar, \" ile biter. Satırın sonundaki iki nokta yazının dışında kalır.", 0.95)


@kodlar("TYD0005")
def _yazi_nerede_biter(p, t):
    """yazdır "Puan:  + puan  →  "Puan: " + puan;  "ŞEKER.küçük()  →  "ŞEKER".küçük()"""
    satir = p.satirlar[t.satir - 1].rstrip()
    if satir.count('"') % 2 == 0:
        return
    i = satir.rindex('"')
    govde = satir[i + 1:]
    if not govde and p.satirlar[t.satir - 1] != satir and re.search(r"[+,(]\s*$", satir[:i]):      # ad + " : yazı tek boşluk
        yield _satir_adayi(p, t, satir + ' "', "Yazının sonuna \" kondu", "Yazı bir boşluktu; tırnağı kapanmamıştı.", 0.95)
        return
    m = re.search(r", (\w+)(?=[ ,:]|$)", govde)
    if m and m[1] in AS.TUM_AYARLAR and " ile " in satir[:i]:       # giriş ad ile etiket "Adın, genişle:
        yield _satir_adayi(p, t, satir[:i + 1] + govde[:m.start()] + '"' + govde[m.start():], "Yazının sonuna \" kondu",
                           f"Yazı, {m[1]} ayarından önce bitiyordu; tırnağı kapanmamıştı.", 0.94)
        return
    ayar = re.search(r" ile (\w+)\b", govde)
    m = re.search(r"\s*\+ ([^\W\d]\w*)\b(?![^+]*\w \w)",
                  govde[:ayar.start()] if ayar and ayar[1] in AS.TUM_AYARLAR else govde)
    tanidik = set(p.adlar_kumesi)
    if m and (m[1] in tanidik or m[1] in YERLESIKLER):
        v = re.search(r"\s*,\s*([^\W\d]\w*)$", govde[:m.start()])
        if v and v[1] in tanidik:                       # "Alçak, zar1 + zar2: hesap virgülden sonra başlıyor
            yield _satir_adayi(p, t, satir[:i + 1] + govde[:v.start()] + '"' + govde[v.start():], "Yazının sonuna \" kondu",
                               "Yazı virgülden önce bitiyordu; tırnağı kapanmamıştı.", 0.92)
            return
        ara = " " if govde[:m.start(1)].endswith("  + ") else ""
        yield _satir_adayi(p, t, satir[:i + 1] + govde[:m.start()] + ara + '" + ' + govde[m.start(1):],
                           "Yazının sonuna \" kondu", "Yazı, artı işaretinden önce bitiyordu; tırnağı kapanmamıştı.", 0.9)
    m = re.search(r"\.(" + "|".join(sorted(YONTEMLER["yazı"], key=len, reverse=True)) + r")\(", govde)
    if m and m.start() > 0:
        yield _satir_adayi(p, t, satir[:i + 1] + govde[:m.start()] + '"' + govde[m.start():], "Yazının sonuna \" kondu",
                           f"Yazı .{m[1]}(...) komutundan önce bitiyordu; tırnağı kapanmamıştı.", 0.9)


@kodlar("TYD0004", "TYD0108", "TYD0109", "TYD0100")
def _girintileri_yuvarla(p, t):
    """Birkaç satırın başında bir iki boşluk eksik ya da fazla: hepsi en yakın 4'ün katına getirilir."""
    if not any(_icerikli(s) and _girinti(s) % 4 for s in p.satirlar):
        return
    yeni = [" " * ((_girinti(s) + 1) // 4 * 4) + s.strip() if s.strip() else s for s in p.satirlar]
    yield Duzeltme("\n".join(yeni), t.satir, "Satırların başındaki boşluklar düzeltildi",
                   "Bloğun içindeki satırlar 4 boşluk içeriden yazılır; bazı satırlarda bir boşluk eksik ya da fazlaydı.",
                   0.93)


@kodlar("TYD0141")
def _girdi_adi(p, t):
    """komut her_kare(sür)  →  girdinin adı süredir, TYD sözcüğü değil"""
    satir = p.satirlar[t.satir - 1].rstrip()
    m = re.match(r"(\s*(?:komut|öğe)\s+(\w+)\()([^()]*)\)\s*:?$", satir)
    if not m:
        return
    girdi = "süre" if m[2] == "her_kare" else m[3]
    yield _satir_adayi(p, t, f"{m[1]}{girdi}):", f"Şöyle yazıldı: {m[1].strip()}{girdi}):",
                       "her_kare komutuna geçen zaman verilir; girdisinin adı süredir." if m[2] == "her_kare"
                       else "Satırın sonunda : eksikti; bloktan önce : gelir.", 0.92)


@kodlar("TYD0100", "TYD0153", "TYD0201", "TYD0210", "TYD0211")
def _python_adi(p, t):
    """kullan python math olarak m  →  kullan python "math" olarak m"""
    satir = p.satirlar[t.satir - 1]
    m = re.match(r"\s*kullan python ([\w.]+)(?=\s|$)", satir)
    if m:
        yield _satir_adayi(p, t, satir[:m.start(1)] + f'"{m[1]}"' + satir[m.end(1):], f"Ad tırnağa alındı: \"{m[1]}\"",
                           "Python kitaplığının adı çift tırnak içinde yazılır.", 0.96)


@kodlar("TYD0534")
def _her_sirasi(p, t):
    """her ad için puanlar içindeki:  →  puanlar içindeki her ad için:"""
    satir = p.satirlar[t.satir - 1]
    m = re.match(r"(\s*)her\s+(\w+)\s+(?:için\s+(.+?)\s+içindeki|içinde\s+(.+?))\s*:?\s*$", satir)
    if m:
        yield _satir_adayi(p, t, f"{m[1]}{m[3] or m[4]} içindeki her {m[2]} için:", "Döngünün sözcükleri sıraya kondu",
                           "Önce neyin içinde gezileceği yazılır: puanlar içindeki her ad için:", 0.95, True)


@kodlar("TYD0100", "TYD0141", "TYD0201", "TYD0107")
def _bitisik_sozcuk(p, t):
    """eğerpuan >= 5: → eğer puan;  vermatematik.pi → ver matematik.pi (kalan kısım programda tanıdık bir ad)"""
    satir = p.satirlar[t.satir - 1]
    m = re.match(r"(\s*)(değilse eğer|eğer|ver|yazdır|komut|sabit|hesapla|kullan|iken|yazı|düğme|giriş)(\w+)", satir)
    if m and (m[3] in p.adlar_kumesi or m[3] in ALANLAR or m[3] in YERLESIKLER) and m[2] + m[3] not in p.adlar_kumesi:
        yield _satir_adayi(p, t, m[1] + m[2] + " " + satir[m.start(3):], f"Araya boşluk kondu: {m[2]} {m[3]}",
                           f"\"{m[2]}\" ayrı bir sözcüktür; sonrakine bitişik yazılmaz.", 0.95)


@kodlar("TYD0100", "TYD0107", "TYD0140", "TYD0141", "TYD0153")
def _iki_kucuk(p, t):
    """içindekiher sayı için: → içindeki her sayı için;  Sayaç[5] → Sayaç(5)"""
    satir = p.satirlar[t.satir - 1]
    yeni = _yazi_disi(satir, lambda x: re.sub(r"\biçindekiher\b", "içindeki her", x))
    if yeni != satir:
        yield _satir_adayi(p, t, yeni, "Araya boşluk kondu: içindeki her",
                           "\"içindeki\" ile \"her\" iki ayrı sözcüktür.", 0.96)
    m = re.search(r"([^\W\d]+)(?= her \w+ için)", satir)
    if m and m[1] != "içindeki" and mesafe(ascii_katla(kucuk(m[1])), "icindeki") <= 2:
        yield _satir_adayi(p, t, satir[:m.start()] + "içindeki" + satir[m.end():], f"{m[1]} yerine içindeki yazıldı",
                           "Döngü şöyle yazılır: liste içindeki her öğe için:", 0.96)


@kodlar("TYD0100", "TYD0151", "TYD0153", "TYD0155", "TYD0156", "TYD0157", "TYD0158")
def _koseli_cagri(p, t):
    """Sayaç[5], komut topla[a, b]:  →  yuvarlak parantez"""
    satir = p.satirlar[t.satir - 1]
    komutlar = set(re.findall(r"(?m)^\s*(?:komut|öğe|tür)\s+(\w+)", p.kod)) | set(YERLESIKLER)
    yeni = _yazi_disi(satir, lambda x: re.sub(
        r"\b(\w+)\[([^\[\]]*)\]", lambda m: f"{m[1]}({m[2]})" if m[1] in komutlar else m[0], x))
    if yeni != satir:
        yield _satir_adayi(p, t, yeni, "Köşeli parantez yerine ( ) kondu",
                           "Komuta verilen değerler yuvarlak parantez içinde yazılır.", 0.95)


@kodlar("TYD0104")
def _parantez_kapat(p, t):
    """Eksik ) hangi yerlere konabilir? Tek yer varsa ya da satırın sonuysa oraya; yoksa anlatılır."""
    satir = p.satirlar[t.satir - 1]
    ac = t.sutun - 1
    if ac >= len(satir) or satir[ac] != "(":
        ac, derin = None, []
        for i, c in enumerate(_yazi_disi(satir.split("--")[0], str)):
            if c == "(":
                derin.append(i)
            elif c == ")" and derin:
                derin.pop()
        if len(derin) != 1:
            return
        ac = derin[0]
    if not re.search(r"\w$", satir[:ac]) and len(re.findall(r"[-+*/%]", _yazi_disi(satir[ac:], str))) > 1:
        return                              # hesap parantezi: yeri sonucu değiştirir
    s = _Satir(satir)
    yerler = [s.bitis(b) for b in s.b if b.sutun > ac and b.metin not in ("(", ",", ":", ".")]
    son = len(satir[:s.son].rstrip().rstrip(":").rstrip())
    if not yerler or re.match(r"\s*,", satir[ac + 1:]):        # artır(   ekranda_mı(, 5
        yerler = [ac + 1]
    olur = []
    for y in sorted({y for y in yerler if y <= son}, reverse=True):
        aday = _satir_adayi(p, t, satir[:y] + ")" + satir[y:], "Parantez kapatıldı",
                            "Açılan her ( için bir ) gerekir; burada biri eksikti.", 0.93)
        if re.search(r"(?<![\w.])\d+\.[^\W\d]", satir[:y] + ")" + satir[y:]) or satir[y:].lstrip().startswith("("):
            continue                        # liste(3, 1.içerir(...)): sayının komutu olmaz
        q = p.yeni(aday.kod)
        if q.puan < p.puan and not any(x.satir == t.satir and x.kod[3:5] in ("00", "01", "03") for x in q.hatalar):
            olur.append((y, aday))
            if y == son and not re.search(r"[<>=]", _yazi_disi(satir[ac:s.son], str)):
                break
    kars = re.search(r"\s*(<>|<=|>=|[<>=])", _yazi_disi(satir[ac:s.son], str))
    once = [a for y, a in olur if kars and y <= ac + kars.start()]
    olur = [(y, a) for y, a in olur if not _karisik_liste(a.kod.split("\n")[t.satir - 1])]
    if len(olur) > 1 and len(once) == 1:    # eğer uzunluk(l > 3: karşılaştırma komutun dışındadır
        yield once[0]
    elif olur and (len(olur) == 1 or olur[0][0] == son and not re.search(r"[<>=]", _yazi_disi(satir[ac:s.son], str))):
        yield olur[0][1]


def _karisik_liste(satir) -> bool:
    """liste(1, 2, liste(3, 4)): ortadaki ) unutulmuş olabilir (liste(liste(1, 2), liste(3, 4))); hangisi, bilinemez."""
    disi = _yazi_disi(satir.split("--")[0], str)
    for m in re.finditer(r"(?<!\w)liste\(", disi):
        derin, bas, parcalar = 0, m.end(), []
        for i in range(m.end(), len(disi)):
            if disi[i] == "(":
                derin += 1
            elif disi[i] in ",)" and derin == 0:
                parcalar.append(disi[bas:i].strip())
                bas = i + 1
                if disi[i] == ")":
                    break
            elif disi[i] == ")":
                derin -= 1
        if len({x.startswith("liste(") for x in parcalar if x}) > 1:
            return True
    return False


def _yalniz_parantez(eski, yeni) -> bool:
    if re.match(r"\s*(komut|öğe)\b", yeni):       # tanımda ) hep en sondadır
        return False
    return yeni.count(")") > eski.count(")") and yeni.replace(")", "").rstrip(" :") == eski.replace(")", "").rstrip(" :")


def _parantez_belirsiz(satir) -> bool:
    """ver (a + b / 2: hesap parantezinin nerede kapanacağı sonucu değiştirir, bilinemez."""
    disi = _yazi_disi(re.sub(r'"[^"]*"', lambda m: '"' + "a" * (len(m[0]) - 2) + '"', satir.split("--")[0]), str)
    acik = []
    for i, c in enumerate(disi):
        if c == "(":
            acik.append(i)
        elif c == ")" and acik:
            acik.pop()
    return any(not re.search(r"\w$", disi[:i]) and len(re.findall(r"[-+*/%]", disi[i:])) > 1 for i in acik)


def tek_basina_onar(p, t):
    """Satır, altındaki yanlış satırlardan ayrı olarak onarılır: onların yanlışı bunu gizlemesin."""
    n = t.satir - 1
    if t.kod[3:5] not in ("00", "01") and not (t.kod == "TYD0201" and re.match(r"\s*(ver|yazdır|dur)\w", p.satirlar[n])):
        return
    eski = p.satirlar[n]
    if t.kod == "TYD0104" and eski.count("(") != eski.count(")") or _parantez_belirsiz(eski):
        return
    alt = next((s for s in p.satirlar[n + 1:] if s.strip() and not s.strip().startswith("--")), "")
    g = _girinti(p.satirlar[n])
    ic = _girinti(alt) > g
    # Uzun programda yalnızca satırın içinde bulunduğu en dış blok çözümlenir.
    bas = 0 if n < 120 else next((i for i in range(n, 0, -1) if p.satirlar[i][:1].strip()
                                  and not p.satirlar[i].startswith(("değilse", "olmazsa", "--"))), 0)
    for govde in ('yazdır 1', 'yazı "a"', 'tıklanınca:', 'x: sayı') if ic or eski.rstrip().endswith(":") else ("",):
        satirlar = p.satirlar[bas:n + 1] + ([" " * (g + 4) + govde] if govde else [])
        if govde.endswith(":"):
            satirlar.append(" " * (g + 8) + "yazdır 1")
        a = None
        for _ in range(3):                  # satırda iki yanlış olabilir: yazdri küçük"
            b = _en_iyi(satirlar, n - bas, [60_000])
            if b is None or b.satir != n - bas:
                break
            a, satirlar[n - bas] = b, b.yeni
        if a is not None and a.yeni.count('"') - eski.count('"') != 2 and not _yalniz_parantez(eski, a.yeni) \
                and a.yeni.count("_") <= eski.count("_"):
            yield _satir_adayi(p, t, a.yeni, f"Şöyle yazıldı: {a.yeni.strip()[:90]}", _ONARIM_ACIKLAMA, 0.88)


@kodlar("TYD0109", "TYD0004")
def _arada_kalan(p, t):
    """İçerideki iki satırın arasındaki satır dışarıda kalmış: girintisi unutulan odur."""
    n = t.satir - 1
    ust = [i for i in range(n - 1, -1, -1) if _icerikli(p.satirlar[i])][:2]
    if len(ust) < 2:
        return
    a, b = ust
    g = _girinti(p.satirlar[n])
    if g % 4 == 0 and _girinti(p.satirlar[a]) < g == _girinti(p.satirlar[b]) and not p.satirlar[a].rstrip().endswith(":") \
            and not re.match(r"\s*(kullan|komut|tür|pencere|öğe)\b", p.satirlar[a]):
        yield Duzeltme(p.satir_koy(a + 1, " " * g + p.satirlar[a].strip()), a + 1, "Satır 4 boşluk içeri alındı",
                       "Üstündeki ve altındaki satır bloğun içinde; bu satır da onların hizasında olmalıydı.", 0.86)


def topluca(p, t):
    """Satırda birkaç yanlış birden varsa (Eger puan => 3): hepsi bir arada düzeltilir."""
    n = t.satir - 1
    eski = p.satirlar[n]
    m = re.match(r"(\s*)([^\W\d]+)(?=[\s:(\"]|$)(.*)$", eski.split("--")[0].rstrip() if '"' not in eski else eski.rstrip())
    if not m or t.kod[3:5] not in ("00", "01") or _parantez_belirsiz(eski):
        return
    soz, kalan = m[2], m[3]
    k = ascii_katla(kucuk(soz))
    komut = min(((mesafe(k, ascii_katla(a)), a) for a in _SATIR_BASI), default=(9, ""))
    if soz not in _SATIR_BASI and komut[0] <= (0 if len(soz) < 4 else 1 if len(soz) < 7 else 2) \
            and not re.match(r"\s*[=.]", kalan):
        soz = komut[1]
    acilis = re.match(r'(\s*\(?\s*)([^",()]+")(?=\s*([,+)]|$))', kalan)
    if kalan.count('"') % 2 and acilis:         # yazdır küçük", c: baştaki tırnak unutulmuş
        kalan = acilis[1] + '"' + acilis[2] + kalan[acilis.end():]
    elif kalan.count('"') % 2:
        i = kalan.rindex('"')
        kalan = kalan.rstrip(": ") + ('":' if soz in _BLOK_BASI else '"') if kalan[i + 1:].strip(" :") else kalan
    kalan = _yazi_disi(kalan, lambda x: re.sub(r"=>", ">=", re.sub(r"=<", "<=", x)).replace("==", "=").replace("!=", "<>"))
    if soz == "eğer":
        kalan = re.sub(r"\s+ise\s*(?=:?$)", "", kalan)
    disi = _yazi_disi(re.sub(r'"[^"]*"', '""', kalan), str)
    if disi.count("(") == disi.count(")") + 1:
        kalan = kalan.rstrip(": ") + ")" + (":" if kalan.rstrip().endswith(":") else "")
    alt = next((s for s in p.satirlar[n + 1:] if s.strip()), "")
    if soz in _BLOK_BASI or _girinti(alt) > _girinti(eski) and not kalan.rstrip().endswith(":"):
        kalan = kalan.rstrip(" ;:.,") + ":"
    yeni = m[1] + soz + kalan
    if _yalniz_parantez(eski, yeni) or yeni.count(")") > eski.count(")") and _karisik_liste(yeni):
        return                              # parantezin yerini _parantez_kapat seçer; o seçemediyse bilinemez
    if yeni != eski:
        yield _satir_adayi(p, t, yeni, f"Şöyle yazıldı: {yeni.strip()[:90]}",
                           "Bu satırda birkaç yazım yanlışı bir aradaydı; hepsi düzeltildi.", 0.88)


@kodlar("TYD0109", "TYD0004")
def _ustunde_iki_nokta(p, t):
    """Bu satır içeride çünkü üstündeki bir blok başı; onun iki noktası unutulmuş (gerekirse bununki de)."""
    n = t.satir - 1
    a = next((i for i in range(n - 1, -1, -1) if _icerikli(p.satirlar[i])), None)
    if a is None or _girinti(p.satirlar[a]) >= _girinti(p.satirlar[n]) or p.satirlar[a].rstrip().endswith(":"):
        return
    q, ilk = p, None
    for satir in (a + 1, t.satir):
        d = next(topluca(q, Teshis("TYD0107", satir, 1, satir, 1, "")), None)
        if d is None:
            break
        ilk = ilk or d
        yield d
        q = p.yeni(d.kod)
    if ilk is not None and q.kod != ilk.kod:
        yield Duzeltme(q.kod, ilk.satir, ilk.baslik, ilk.aciklama, ilk.guven)


@kodlar("TYD0100")
def _son_virgul(p, t):
    s = _Satir(p.satirlar[t.satir - 1])
    if s.metin[:s.son].rstrip().endswith(","):
        k = len(s.metin[:s.son].rstrip()) - 1
        yield _satir_adayi(p, t, s.metin[:k] + s.metin[s.son:], "Sondaki virgül silindi",
                           "Virgül iki değerin arasına konur; sonuncudan sonra konmaz.", 0.94)


@kodlar("TYD0107")
def _iki_nokta(p, t):
    """Satırda başka yanlış da varsa denetçi öneremez; iki nokta kesin eksikse yine konur."""
    s = _Satir(p.satirlar[t.satir - 1])
    if not s.iki_nokta:
        yield _satir_adayi(p, t, s.metin[:s.son] + ":" + s.metin[s.son:], "Satırın sonuna : kondu",
                           "Altına blok gelen satırlar (eğer, komut, iken, tekrarla ...) iki nokta ile biter.", 0.96, True)


@kodlar("TYD0100")
def _ile_unutulmus(p, t):
    """yazı "Merhaba" boyut 20  →  yazı "Merhaba" ile boyut 20"""
    s = _Satir(p.satirlar[t.satir - 1])
    if s.b[0].metin not in AS.OGELER or any(b.metin == "ile" for b in s.b):
        return
    ayar = next((b for b in s.b[1:] if b.metin in AS.OGELER[s.b[0].metin][2]), None)
    if ayar is not None and ayar.sutun + 1 >= t.sutun:
        yield _satir_adayi(p, t, s.koy(ayar.sutun, ayar.sutun, "ile "), f"Ayarın önüne ile kondu: ile {ayar.metin}",
                           "Öğenin ayarları ile sözcüğünden sonra yazılır, aralarına virgül konur: "
                           "yazı \"Merhaba\" ile boyut 20, kalın.", 0.96)


# ------------------------------------------------------------------ adlar
def _gezilen_tipi(p, d) -> str:
    """Döngü değişkeninin türü, gezilen liste programda öğeleriyle yazılmışsa: liste(3, 4), aralık(1, 5)"""
    her = next((a for a in p.atalar(d) if a.tur in ("Her", "EkranHer") and a.degisken == d.ad), None) if d.tur == "Ad" else None
    if her is None:
        return "herhangi"
    v = _yalin(her.liste)
    if v.tur == "Ad":
        ekler = [c for c in p.hepsi("Cagri") if _uye_cagrisi(c, "ekle", "ekle_başa", "koy") and p.metin(c.hedef.nesne) == v.ad]
        verilen = p.atamalar(v.ad)
        if len(verilen) != 1 or any(p.tip(_yalin(c.argumanlar[-1])) != "sayı" for c in ekler if c.argumanlar):
            return "herhangi"
        v = _yalin(verilen[0].deger)
    if _cagri_mi(v, "aralık"):
        return "sayı"
    tipler = {p.tip(_yalin(x)) for x in v.argumanlar} if _cagri_mi(v, "liste") else set()
    return tipler.pop() if len(tipler) == 1 else "herhangi"


def _baslangic(p, ad) -> Optional[str]:
    """Hiç başlangıç değeri verilmemiş adın olası ilk değeri (kendine ekleyen satırdan)."""
    for a in p.atamalar(ad):
        for x in dugumler(a.deger):
            if x.tur == "Ikili" and x.op in ("+", "-", "*", "/") and _yalin(x.sol).tur == "Ad" and _yalin(x.sol).ad == ad:
                y = _yalin(x.sag)
                # cümle + x + "!": zincirde yazı varsa yazıdır
                zincir = [y] + [z.sag for z in p.atalar(x) if z.tur == "Ikili" and z.op == "+"]
                tipler = {"yazı" if _yalin(z).tur == "Bicimli" else p.tip(_yalin(z)) for z in zincir}
                tipler |= {_gezilen_tipi(p, _yalin(z)) for z in zincir}
                if x.op == "+" and "yazı" in tipler:
                    return '""'
                if x.op == "+" and "liste" in tipler:
                    return "liste()"
                if x.op == "*":
                    return "1"
                return "0" if "sayı" in tipler or x.op == "-" else None
    for c in p.hepsi("Cagri"):
        if c.hedef.tur == "Uye" and c.hedef.nesne.tur == "Ad" and c.hedef.nesne.ad == ad:
            if c.hedef.ad in ("ekle", "ekle_başa"):
                return "liste()"
            if c.hedef.ad == "koy" and c.argumanlar and p.tip(_yalin(c.argumanlar[0])) == "yazı":
                return "sözlük()"
    return None


_DEGERIN_TURU = {"0": "sayı", "1": "sayı", '""': "yazı", "liste()": "liste", "sözlük()": "sözlük"}


def _benzer_sayac(p, ad, deger) -> Tuple[Optional[str], bool]:
    """Başlangıcı olmayan paun = paun + 1 için üstte değeri verilmiş benzer ad (puan) ve onun istendiği kesin mi?

    Ayrı bir sayaç da olabilir (toplam_kız, toplam_kaz); yalnızca kendi satırında geçen, hiçbir yerde kullanılmayan
    değer ise yanlış yazılmıştır."""
    if deger is None:
        return None, False
    tur = _DEGERIN_TURU.get(deger)
    yakin = [a for a in sorted(p.bilgi.program_degerleri) if a != ad and p.atamalar(a) and max(len(a), len(ad)) > 2
             and (benzer(ad, [a]) or tek_harf(ad, [a])) and p.tip(_yalin(p.atamalar(a)[0].deger)) in (tur, "herhangi")]
    if not yakin:
        return None, False

    def kendi_satirinda(d):
        return any(a.tur == "Atama" and a.hedef.tur == "Ad" and a.hedef.ad == ad
                   or a.tur == "IfadeDeyim" and _uye_cagrisi(_yalin(a.ifade), "ekle", "ekle_başa", "koy")
                   and _yalin(a.ifade).hedef.nesne is d for a in p.atalar(d))
    return yakin[0], len(yakin) == 1 and max(len(yakin[0]), len(ad)) > 3 and all(kendi_satirinda(d) for d in p.adlar(ad))


def anlasilmayan_tanim(p, ad) -> bool:
    """Ad, anlaşılmayan bir satırda tanımlanmış: yanlış yazılmış değil, o satır düzelince yerine oturur."""
    a = re.escape(ad)
    return not p.atamalar(ad) and ad not in p.bilgi.islevler and ad not in p.bilgi.turler and re.search(
        rf"(?m)^\s*(?:(?:sabit|hesapla)\s+)?{a}\s*=(?!=)|^\s*(?:komut|tür|öğe)\s+{a}\b", p.kod) is not None


def yazi_olabilir(p, ad) -> bool:
    """Tırnağı unutulmuş bir yazı mı? Programda ona benzeyen ya da onu içeren bir ad varsa bilinemez."""
    adlar_ = sorted(p.bilgi.program_degerleri - {ad})
    return oner(ad, adlar_) is None and iceren_ad(ad, adlar_) is None


def ayri_deger_olabilir(p, ad) -> bool:
    es, kesin = _benzer_sayac(p, ad, _baslangic(p, ad))
    return es is not None and not kesin


def _kendi_komutu(p, ad, cagri) -> Optional[str]:
    """kare_al tanımlanmış, karal(5) ya da kare(5) çağrılmış: programın tek komutu, başka hiçbir yerde kullanılmıyor,
    girdi sayısı da uyuyor."""
    if len(p.bilgi.islevler) != 1 or ad in YERLESIKLER or oner(ad, YERLESIKLER) is not None:
        return None
    (es, k), = p.bilgi.islevler.items()
    zorunlu = sum(g.varsayilan is None for g in k.girdiler)
    a, b = ascii_katla(kucuk(ad)), ascii_katla(kucuk(es))
    if p.adlar(es) or cagri.adli or not zorunlu <= len(cagri.argumanlar) <= len(k.girdiler) \
            or re.sub(r"\d", "", a) == re.sub(r"\d", "", b):
        return None
    parca = min(len(a), len(b)) >= 3 and (a in b.split("_") or b in a.split("_"))
    return es if parca or min(len(a), len(b)) >= 5 and mesafe(a, b) <= 2 else None


@kodlar("TYD0201")
def _bilinmeyen(p, t):
    adli = [d for d in p.tam(t) if d.tur == "Ad"]
    if not adli:
        return
    d = adli[-1]
    ad, baba = d.ad, p.baba(d)
    if anlasilmayan_tanim(p, ad):
        return
    # kullan unutulmuş
    if baba is not None and baba.tur == "Uye" and baba.nesne is d and ad in ALANLAR and ad != "yapay_zekâ":
        yield Duzeltme(p.araya(p.kullan_yeri(), f"kullan {ad}"), t.satir, f"Programın başına kullan {ad} yazıldı",
                       f"{ad} bir hazır kitaplık; kullanmadan önce programın başında \"kullan {ad}\" ile alınır.", 0.98)
        return
    mat = {u for u in ALANLAR["matematik"]["uyeler"]}
    if ad in mat and (ad == "pi" or baba is not None and baba.tur == "Cagri" and baba.hedef is d):
        kod = p.degistir((d, f"matematik.{ad}"))
        if not any(a == "matematik" for a, _d in p.bilgi.alanlar):
            q = p.kullan_yeri()
            r = kod.split("\n")
            kod = "\n".join(r[:q - 1] + ["kullan matematik"] + r[q - 1:])
        yield Duzeltme(kod, t.satir, f"matematik.{ad} yapıldı",
                       f"{ad} matematik kitaplığındadır: programın başına \"kullan matematik\" yazılır, sonra "
                       f"matematik.{ad} diye kullanılır.", 0.97)
        return
    # türün içinde bu. unutulmuş ya da self yazılmış
    tur = next((a for a in p.atalar(d) if a.tur == "TurTanim"), None)
    if tur is not None:
        if ad in ("self", "this", "ben", "kendi") and baba.tur == "Uye":
            yield Duzeltme(p.degistir((d, "bu")), t.satir, f"{ad} yerine bu yazıldı",
                           "Türün içindeki komut kendi nesnesine \"bu\" diye seslenir: bu.ad.", 0.98)
            return
        if ad in {a.ad for a in tur.alanlar} | {k.ad for k in tur.komutlar}:
            parcalar = [(d, f"bu.{ad}")]
            a = p.deyimi(d)
            if a.tur == "Atama" and a.hedef.tur == "Ad" and a.hedef.ad == ad:        # hız = hız + 10
                parcalar += [(x, f"bu.{ad}") for x in [a.hedef, *dugumler(a.deger)] if x.tur == "Ad" and x.ad == ad
                             and x is not d]
            yield Duzeltme(p.degistir(*parcalar), t.satir, f"bu.{ad} yapıldı",
                           f"\"{ad}\" bu türün kendi parçası; türün içindeki komutta başına \"bu.\" yazılır.", 0.97)
            return
    if baba is not None and baba.tur == "Sozluk" and any(k is d for k, _v in baba.ciftler):
        parcalar = [(k, f'"{k.ad}"') for k, _v in baba.ciftler if k.tur == "Ad" and k.ad not in p.bilgi.program_degerleri]
        yield Duzeltme(p.degistir(*parcalar), t.satir, f"Sözlüğün anahtarı tırnağa alındı: \"{ad}\"",
                       "Sözlükte aranan ad bir yazıdır; yazılar çift tırnak içinde olur.", 0.94)
        return
    deger = _baslangic(p, ad)
    es, kesin = _benzer_sayac(p, ad, deger)
    if es is not None:
        if kesin:                               # puan = 0 ... paun = paun + 1: değeri hiç kullanılmayan ikinci bir sayaç
            yield Duzeltme(p.degistir(*[(x, es) for x in p.adlar(ad)]), t.satir, f"Ad düzeltildi: {ad} → {es}",
                           f"\"{ad}\" diye bir değer yok, \"{es}\" var; bu satır {es} değerini değiştirmeliydi. Bir ad her "
                           "yerde harfi harfine aynı yazılır.", 0.92)
        return                                  # ayrı bir değer de olabilir: `olasilik` ikisini de anlatır
    # veır, sonrsaki: satırda yalnızca yanlış yazılmış bir TYD sözcüğü var
    for _a, metin, _ac in t.oneriler:
        if p.satirlar[t.satir - 1].strip() == ad and metin in SOZCUKLER:
            yield Duzeltme(p.degistir((d, metin)), t.satir, f"\"{ad}\" yerine {metin} yazıldı",
                           f"\"{ad}\" yanlış yazılmış; TYD'nin sözcüğü {metin}.", 0.95)
            return
    yakin = any(o[1] != f'"{ad}"' for o in t.oneriler)
    if yakin and not p.atamalar(ad) and benzer(ad, [a for a in p.bilgi.program_degerleri]) is not None:
        return                                  # adlr.ekle(...): adlar yanlış yazılmış
    # eöl(1, 0): çağrılan kendi komutun
    if baba is not None and baba.tur == "Cagri" and baba.hedef is d:
        # büyük(ad): değerin kendi komutu, ad.büyük() diye yazılır
        ilk = baba.argumanlar[0] if baba.argumanlar and not baba.adli else None
        if ilk is not None and ad in YONTEMLER.get(p.tip(ilk), ()) and ilk.tur in ("Ad", "Uye", "Cagri", "Yazi"):
            kalan = ", ".join(p.metin(x) for x in baba.argumanlar[1:])
            dogru = f"{p.metin(ilk)}.{ad}({kalan})"
            yield Duzeltme(p.degistir((baba, dogru)), t.satir, f"Şöyle yazıldı: {dogru}",
                           f"{ad} değerin kendi komutudur; değerin adından sonra noktayla yazılır.", 0.93)
            return
        es = _kendi_komutu(p, ad, baba)
        if es is not None:
            yield Duzeltme(p.degistir(*[(x, es) for x in p.adlar(ad)]), t.satir, f"Ad düzeltildi: {ad} → {es}",
                           f"\"{ad}\" diye bir komut yok. Programdaki tek komut \"{es}\" ve hiç kullanılmıyordu.", 0.88)
            return
        es = tek_harf(ad, list(p.bilgi.islevler) + list(p.bilgi.turler))
        if es is not None:
            yield Duzeltme(p.degistir(*[(x, es) for x in p.adlar(ad)]), t.satir, f"Ad düzeltildi: {ad} → {es}",
                           f"\"{ad}\" diye bir komut yok, \"{es}\" var.", 0.9)
    # vr -n, verr (a + b): satırın başındaki TYD sözcüğü yanlış yazılmış
    if p.satirlar[t.satir - 1].strip().startswith(ad) and re.match(r"\w+\s", p.satirlar[t.satir - 1].strip()):
        soz = tek_harf(ad, ("ver", "yazdır", "yazı", "düğme"))
        if soz is not None and ad not in p.bilgi.islevler:
            y = p.yer(t.satir, t.sutun)
            yield Duzeltme(p.yama([(y, y + len(ad), soz)]), t.satir, f"\"{ad}\" yerine {soz} yazıldı",
                           f"\"{ad}\" yanlış yazılmış; TYD'nin sözcüğü {soz}.", 0.92)
    if baba is not None and baba.tur == "Uye" and baba.nesne is d:
        es = tek_harf(ad, [a for a, _d in p.bilgi.alanlar] + [
            m[1] or m[2] for m in re.finditer(r'(?m)^kullan "([^"]+)\.tydk?"(?: olarak (\w+))?', p.kod)]
            + (["bu"] if tur is not None else []))
        if es is not None and not p.atamalar(ad):
            yield Duzeltme(p.degistir(*[(x, es) for x in p.adlar(ad)]), t.satir, f"Ad düzeltildi: {ad} → {es}",
                           "Türün içindeki komut kendi nesnesine \"bu\" diye seslenir." if es == "bu" else
                           f"Programın başındaki kullan satırında kitaplığın adı \"{es}\".", 0.93)
            return
    # puann = 0 ... puan = puan + 1: başlangıcı verilmiş ama adı yanlış yazılmış
    okunmayan = [a for a in p.bilgi.program_degerleri if a != ad and p.tanimsiz_kullanim_yok(a) and p.atamalar(a)
                 and p.aralik(p.atamalar(a)[0]) < p.aralik(d)]
    es = (benzer(ad, okunmayan) or (0, None))[1] or tek_harf(ad, okunmayan)
    kendi = next((a for a in p.atalar(d) if a.tur == "Atama" and a.hedef.tur == "Ad"), None)
    if es is not None and kendi is not None and kendi.hedef.ad != es and p.atamalar(kendi.hedef.ad)[0] is not kendi \
            and tek_harf(ad, [kendi.hedef.ad]):
        return                                  # pan = puan + 10, can = ıan - 1: ıan can da olabilir, pan da
    if es is not None:
        yield Duzeltme(p.yeniden_adlandir(es, ad), p.atamalar(es)[0].ilk().satir, f"Ad düzeltildi: {es} → {ad}",
                       f"Programın geri kalanında \"{ad}\" yazıyor. Bir ad her yerde harfi harfine aynı yazılır.", 0.93)
        return
    # puan = uan + 1: satırın kendi adı yanlış yazılmış; ver no_ >= 50: komutun girdisi
    atama = next((a for a in p.atalar(d) if a.tur == "Atama" and a.hedef.tur == "Ad"), None)
    islev = next((a for a in p.atalar(d) if a.tur == "Islev"), None)
    yakindakiler = ([atama.hedef.ad] if atama is not None and p.atamalar(atama.hedef.ad)[0] is not atama else []) \
        + ([g.ad for g in islev.girdiler] if islev is not None else [])
    es = tek_harf(ad, yakindakiler)
    if es is None and len(ad) == 3:
        uzun = [a for a in list(p.bilgi.program_degerleri) + yakindakiler + [h.ad for h in p.hepsi("Hesapla")]
                if len(a) > 3]
        es = tek_harf(ad, uzun)
    if es is not None and not p.atamalar(ad):
        yield Duzeltme(p.degistir(*[(x, es) for x in p.adlar(ad)]), t.satir, f"Ad düzeltildi: {ad} → {es}",
                       f"\"{ad}\" diye bir şey yok, \"{es}\" var. Bir ad her yerde harfi harfine aynı yazılır.", 0.87)
        return
    # renk: mavi, liste(mavi, "mor"), top.renk = mavi, pencere Sayaç: yazı bekleyen yerdeki çıplak sözcük
    yazi_yeri = None
    if ad in AS.RENKLER and (baba is None or baba.tur != "Uye"):
        yazi_yeri = "Renkler de yazıdır"
    elif baba is not None and baba.tur in ("Pencere", "OgeYerlestir", "Oge") and p.metin(baba).split()[0] in (
            "pencere", "düğme", "resim"):
        yazi_yeri = "Ekranda görünecek yazı ya da dosya adı bir yazıdır"
    elif baba is not None and baba.tur == "Cagri" and baba.hedef is not d and d in baba.argumanlar:
        kardes = [x for x in baba.argumanlar if x is not d]
        if kardes and _cagri_mi(baba, "liste") and all(p.tip(_yalin(x)) == "yazı" or _yalin(x).tur == "Ad"
                                                       and _yalin(x).ad not in p.bilgi.program_degerleri
                                                       for x in kardes) and any(x.tur == "Yazi" for x in kardes):
            yazi_yeri = "Listedeki öteki öğeler gibi bu da bir yazıdır"
        elif baba.hedef.tur == "Uye" and p.tip(baba.hedef.nesne) == "alan:dosya" and baba.argumanlar[0] is d:
            yazi_yeri = "Dosyanın adı bir yazıdır"
    if yazi_yeri is not None:
        yield Duzeltme(p.degistir((d, f'"{ad}"')), t.satir, f"Yazı tırnağa alındı: \"{ad}\"",
                       f"{yazi_yeri}; yazılar çift tırnak içinde olur.", 0.92)
        return
    if baba is not None and baba.tur == "Uye" and baba.nesne is d and not p.atamalar(ad):
        es = tek_harf(ad, [a for a in p.bilgi.program_degerleri if len(a) > 2]) if len(ad) > 2 else None
        if es is not None:
            yield Duzeltme(p.degistir(*[(x, es) for x in p.adlar(ad)]), t.satir, f"Ad düzeltildi: {ad} → {es}",
                           f"\"{ad}\" diye bir şey yok, \"{es}\" var. Bir ad her yerde harfi harfine aynı yazılır.", 0.87)
            return
        yalniz_yazi = set(YONTEMLER["yazı"]) - {y for k, v in YONTEMLER.items() if k != "yazı" for y in v}
        if baba.ad in yalniz_yazi and len(p.adlar(ad)) == 1:
            yield Duzeltme(p.degistir((d, f'"{ad}"')), t.satir, f"Yazı tırnağa alındı: \"{ad}\"",
                           f".{baba.ad} yazılar içindir; yazılar çift tırnak içinde olur.", 0.88)
            return
    # başlangıç değeri unutulmuş
    if deger is not None and any(p.metin(p.atamalar(a)[0].deger) != deger for a in okunmayan):
        return                  # k = 100 ... x = x / 3: başlangıcı belki de adı yanlış yazılan k'dir, bilinemez
    if deger is not None and degismeyen_sayac(p.satirlar, ad):
        return                  # puan = 0 ... skor = skor + 5 ... yazdır puan: skor belki de puan'dır; `olasilik` anlatır
    if deger is not None and (p.atamalar(ad) or deger != '""'):
        ilk = min((p.aralik(x)[0], x) for x in p.adlar(ad))[1] if p.adlar(ad) else d
        ust = [a for a in [ilk] + list(p.atalar(ilk)) if p.baba(a) is p.agac][0]
        n = p.kullan_yeri() if ust.tur in ("Islev", "TurTanim", "OgeTanim", "Pencere") else p.blok(ust)[0]
        while n > 1 and p.satirlar[n - 2].strip().startswith("--"):
            n -= 1
        donguler = [a for x in p.adlar(ad) for a in p.atalar(x) if a.tur in ("Iken", "Her", "Tekrar") and p.atamalar(ad)
                    and a in p.atalar(p.atamalar(ad)[0])]
        tahmin = f"{ad} başka bir sayıdan başlayacaksa {deger} yerine onu yaz." if deger in ("0", "1") and any(
            x.tur == "Ad" and x.ad == ad for k in p.hepsi("Iken") for x in dugumler(k.kosul)) else \
            f"Dıştaki döngünün her turunda baştan başlasın istiyorsan {ad} = {deger} satırını o döngünün içine al." \
            if len({id(a) for a in donguler}) > 1 else ""
        yield Duzeltme(p.araya(n, f"{ad} = {deger}"), t.satir, f"Başlangıç değeri verildi: {ad} = {deger}",
                       f"Bir değere ekleme yapmadan önce onun bir başlangıcı olmalı; \"{ad}\" ilk kullanıldığında daha "
                       "yoktu.", 0.94, tahmin=tahmin)
        return
    # mesaj yalnızca düğmeye basılınca değer alıyor ama pencerede gösteriliyor
    pencere = p.hepsi("Pencere")
    olayda = [a for a in p.atamalar(ad) if any(x.tur in ("Olay", "Zamanlayici") for x in p.atalar(a))]
    if len(pencere) == 1 and pencere[0] in p.atalar(d) and olayda and len(olayda) == len(p.atamalar(ad)):
        deger = _BOS_DEGER.get(p.tip(_yalin(olayda[0].deger)))
        if deger is not None:
            n = p.blok(pencere[0])[0]
            while n > 1 and p.satirlar[n - 2].strip().startswith("--"):
                n -= 1
            yield Duzeltme(p.araya(n, f"{ad} = {deger}"), t.satir, f"Başlangıç değeri verildi: {ad} = {deger}",
                           f"\"{ad}\" ancak {olayda[0].ilk().satir}. satır çalışınca değer alıyor; ama pencere açılır açılmaz "
                           "gösteriliyor. Pencereden önce bir başlangıcı olmalı.", 0.94)
        return
    # renk = mavi: yazıyla karşılaştırılan çıplak sözcük
    if baba is not None and baba.tur == "Ikili" and baba.op in ("=", "<>"):
        obur = _yalin(baba.sol if baba.sag is d else baba.sag)
        if p.tip(obur) == "yazı" and obur.tur != "Yazi" and tek_harf(ad, p.adlar_kumesi) is None and yazi_olabilir(p, ad):     # ard = "=": belki de ad'dır
            yield Duzeltme(p.degistir((d, f'"{ad}"')), t.satir, f"Yazı tırnağa alındı: \"{ad}\"",
                           "Yazılar çift tırnak içinde olur; tırnaksız sözcük bir değerin adı sanılır.", 0.9)


@kodlar("TYD0129")
def _tanim_asagida(p, t):
    m = re.match(r'"(.+?)" (\d+)\. satırda', t.asil_ileti)
    ad, n = m[1], int(m[2])
    hedef = next(d for d in p.agac.deyimler if p.blok(d)[0] <= t.satir < p.blok(d)[1])
    tanim = next(d for d in p.agac.deyimler if p.blok(d)[0] <= n < p.blok(d)[1])
    a = p.blok(hedef)[0]
    while a > 1 and p.satirlar[a - 2].strip().startswith("--"):
        a -= 1
    if tanim.tur in ("Islev", "TurTanim", "OgeTanim", "Hesapla"):
        # Aynı yerde kullanılan öteki aşağıdaki tanımlar da birlikte taşınır (ilki bittiğinde sıra ona gelir).
        ne = {"Islev": "Komut", "TurTanim": "Tür", "OgeTanim": "Öğe"}.get(tanim.tur, "Hesap")
        yield Duzeltme(p.tasi(tanim, a), t.satir, f"\"{ad}\" tanımı yukarı taşındı ({t.satir}. satırın üstüne)",
                       f"Program yukarıdan aşağıya okunur. {ne} kullanılmadan önce tanımlanmış olmalı.", 0.95)
    elif tanim.tur == "Atama" and len(p.atamalar(ad)) == 1 and (
            _yalin(tanim.deger).tur in ("Sayi", "Yazi", "Sabit", "Sozluk") or _cagri_mi(_yalin(tanim.deger), "liste")
            or _cagri_mi(_yalin(tanim.deger), "girdi")):
        yield Duzeltme(p.tasi(tanim, a), t.satir, f"{p.metin(tanim)[:50]} satırı yukarı taşındı",
                       f"Program yukarıdan aşağıya okunur. \"{ad}\" kullanılmadan önce değerini almalı.", 0.9)


@kodlar("TYD0205", "TYD0219")
def _ad_cakismasi(p, t):
    ad = re.match(r'"(.+?)"', t.asil_ileti)[1]
    iki = next((d for d in p.hepsi("Islev", "TurTanim", "OgeTanim") if d.ad_b.satir == t.satir and d.ad == ad), None)
    if iki is not None:
        ilk = next(d for d in p.hepsi(iki.tur) if d.ad == ad)
        if ilk is not iki and [s.rstrip() for s in p.metin(ilk).split("\n")] == [s.rstrip() for s in p.metin(iki).split("\n")]:
            a, b = p.blok(iki)
            yield Duzeltme("\n".join(p.satirlar[:a - 1] + p.satirlar[b - 1:]), t.satir,
                           f"İki kez yazılmış \"{ad}\" bir kez bırakıldı",
                           "Aynı komut harfi harfine iki kez yazılmıştı; biri yeter.", 0.97)
        return
    # kare = kare(5): değerin adı komutun adıyla aynı
    yeni = f"{ad}_sonuç"
    if p.adlar(yeni) or not p.atamalar(ad):
        return
    ilk = p.atamalar(ad)[0]
    if any(_cagri_mi(c, "liste") and len(c.argumanlar) == 1 and p.tip(_yalin(c.argumanlar[0])) == "sayı"
           and p.aralik(c) > p.aralik(ilk) for c in p.hepsi("Cagri")) and ad == "liste":
        return                              # liste(1): birinci öğe mi, içinde 1 olan yeni bir liste mi?
    yanlislar = {m[1] for m in (re.match(r'"(.+?)"', x.asil_ileti) for x in p.hatalar if x.kod == "TYD0201")
                 if m and not p.atamalar(m[1]) and (benzer(m[1], p.bilgi.program_degerleri | set(p.bilgi.islevler)
                                                           | {ad}) or (0, ""))[1] == ad}
    parcalar = [(d, yeni) for x in {ad} | yanlislar for d in p.adlar(x)     # listee: aynı değerin yanlış yazılmışı
                if not (p.baba(d) is not None and p.baba(d).tur == "Cagri" and p.baba(d).hedef is d)]
    yield Duzeltme(p.degistir(*parcalar), t.satir, f"Değerin adı değiştirildi: {ad} → {yeni}",
                   f"\"{ad}\" bir komutun adı. Değere de aynı ad verilirse komut kaybolur; ikisinin adı ayrı olmalı.", 0.88)


@kodlar("TYD0202", "TYD0204")
def _ayrilmis_ad(p, t):
    ad = re.match(r'"(.+?)"', t.asil_ileti)[1]
    if ad == "tıklanınca" and t.oneriler:                 # oyunda: komut tıklanınca(x, y)
        olay = t.oneriler[0][1]
        yield Duzeltme(p.satir_koy(t.satir, p.satirlar[t.satir - 1].replace(ad, olay, 1)), t.satir,
                       f"Olayın adı yazıldı: {olay}", "tıklanınca pencerenin sözcüğüdür; oyunda fareyle ya da parmakla "
                       f"basılınca oyun {olay} komutunu çağırır.", 0.95)
        return
    m = re.match(rf"(\s*){re.escape(ad)}\s*=(?!=)(.+)$", p.satirlar[t.satir - 1])
    es = tek_harf(ad, [a for a in re.findall(r"(?<![\w.])[^\W\d]\w*(?!\w|\()", _yazi_disi(m[2], str))
                       if a in p.bilgi.program_degerleri]) if m else None
    if es is not None and len(re.findall(rf"(?<![\w.]){re.escape(ad)}(?!\w)", p.kod)) == 1:      # sor = skor + 1
        yield Duzeltme(p.satir_koy(t.satir, f"{m[1]}{es} ={m[2]}"), t.satir, f"Ad düzeltildi: {ad} → {es}",
                       f"\"{ad}\" başka hiçbir yerde geçmiyor; bu satır \"{es}\" değerini değiştirmeliydi.", 0.9)
        return
    yeni = f"{ad}_1"
    desen = re.compile(rf"(?<![\w.]){re.escape(ad)}(?!\w)")
    kod = "\n".join(_yazi_disi(s, lambda x: desen.sub(yeni, x)) for s in p.kod.split("\n"))
    kod = re.sub(r"\{" + re.escape(ad) + r"\}", "{" + yeni + "}", kod)
    if t.kod == "TYD0202" and re.search(rf"(?m)^\s*{re.escape(ad)}\b(?!\s*=)", p.kod):
        return                                  # sözcük kendi anlamıyla da kullanılıyor
    yield Duzeltme(kod, t.satir, f"Ad değiştirildi: {ad} → {yeni}",
                   f"\"{ad}\" TYD'nin kendi sözcüklerinden; değere, komuta ad olamaz. Sen daha güzel bir ad "
                   "seçebilirsin.", 0.75)


@kodlar("TYD0125")
def _sabit(p, t):
    ad = re.match(r'"(.+?)"', t.asil_ileti)[1]
    a = next(d for d in p.atamalar(ad) if d.alan.get("sabit"))
    b = a.cocuklar[0]
    x = p.yer(b.satir, b.sutun)
    yield Duzeltme(p.yama([(x, p.aralik(a.hedef)[0], "")]), b.satir, f"\"{ad}\" sabit olmaktan çıkarıldı",
                   f"sabit \"bu değer hiç değişmeyecek\" demektir ama program {t.satir}. satırda onu değiştiriyor.", 0.93,
                   tahmin=f"{ad} hiç değişmesin istiyorsan başına yine sabit yaz ve onu değiştiren satırı sil: "
                          f"{p.satirlar[t.satir - 1].strip()[:60]}")


@kodlar("TYD0126", "TYD0404")
def _iceride_sabit(p, t):
    d = p.dugum(t, "Atama", "Hesapla")
    ne = "sabit" if t.kod == "TYD0126" else "hesapla"
    x = p.aralik(d)[0]
    y = p.yer(t.bitis_satir, t.bitis_sutun)
    kod = p.kod[:x] + p.kod[y:].lstrip(" ")
    yield Duzeltme(kod, t.satir, f"{ne} sözcüğü silindi",
                   f"{ne} yalnızca programın en dışında (hiç boşluksuz satırda) yazılır. Komutun ya da bloğun içinde "
                   "olağan bir değer yeter.", 0.93)


@kodlar("TYD0120", "TYD0130", "TYD0509")
def _iceride_tanim(p, t):
    d = p.dugum(t, "TurTanim", "Test", "Stil", "Tema", "OgeTanim")
    ust = next(a for a in p.atalar(d) if p.baba(a) is p.agac)
    n = p.blok(ust)[0]
    if d.tur == "Test":
        n = p.blok(ust)[1]
    yield Duzeltme(p.tasi(d, n, 0), t.satir, f"{p.satirlar[p.blok(d)[0] - 1].strip()[:40]} en dışa taşındı",
                   "Tür, test, öğe, stil ve tema programın en dışında yazılır; komutun, bloğun ya da pencerenin içinde "
                   "olmaz.", 0.92)


@kodlar("TYD0122")
def _alan_iki_kez(p, t):
    a = [d for d in p.hepsi("Alan") if d.ad_b.satir == t.satir][0]
    ilk = next(d for d in p.hepsi("Alan") if d.ad == a.ad and p.baba(p.baba(d)) is p.baba(p.baba(a)))
    if ilk is not a and p.metin(ilk).split() == p.metin(a).split():
        yield Duzeltme(p.satir_koy(t.satir, None), t.satir, f"İkinci \"{a.ad}\" satırı silindi",
                       "Aynı alan iki kez yazılmıştı; biri yeter.", 0.97)


# ------------------------------------------------------------------ bloklar
@kodlar("TYD0118")
def _olmazsa_yok(p, t):
    s = p.satirlar
    g = _girinti(s[t.satir - 1])
    son = t.satir
    if any(_girinti(x) == g and kucuk(x.strip()).startswith("olmazsa") for x in s[t.satir:]):
        return                              # olmazsa var; arada anlaşılmayan bir satır bloğu bölmüş
    for i in range(t.satir, len(s)):
        if _icerikli(s[i]):
            if _girinti(s[i]) <= g:
                break
            son = i + 1
    yield Duzeltme(p.araya(son + 1, " " * g + "olmazsa:", " " * (g + 4) + "yazdır hata"), t.satir,
                   "olmazsa: bölümü eklendi",
                   "dene, \"şunu dene; bir yanlış çıkarsa olmazsa bölümünü yap\" demektir; ikisi birlikte yazılır. "
                   "Yanlış çıkarsa ne olduğunu gösteren \"yazdır hata\" satırını koydum; onun yerine kendi satırlarını "
                   "yazabilirsin.", 0.9)


@kodlar("TYD0134")
def _adsiz_test(p, t):
    s = p.satirlar
    ad = "deneme"
    for i in range(t.satir, len(s)):
        m = re.search(r"doğrula\s+(\w+)", s[i])
        if m:
            ad = m[1].replace("_", " ")
            break
    yeni = re.sub(r"test\s*:", f'test "{ad}":', s[t.satir - 1], count=1)
    yield _satir_adayi(p, t, yeni, f"Teste ad verildi: test \"{ad}\":",
                       "Her testin bir adı olur; test başarısız olursa hangisi olduğu bu addan anlaşılır.", 0.92)


@kodlar("TYD0111")
def _ters_atama(p, t):
    satir = p.satirlar[t.satir - 1]
    g, govde = _girinti(satir), satir.strip()
    m = re.fullmatch(r"(.+?)\.(öğe|al)\((.+)\)\s*=\s*([^=].*)", govde)
    if m:
        yeni = f"{m[1]}.koy({m[3]}, {m[4]})"
        yield _satir_adayi(p, t, " " * g + yeni, f"koy kullanıldı: {yeni}",
                           "Listenin ya da sözlüğün içindeki bir değer = ile değil, koy ile değiştirilir: "
                           "l.koy(2, \"yeni\").", 0.95)
        return
    s = _Satir(satir)
    esit = [b for b in s.b if b.metin == "="]
    if len(esit) == 1:
        sol, sag = satir[g:esit[0].sutun].strip(), satir[s.bitis(esit[0]):s.son].strip()
        if re.fullmatch(r"[^\W\d]\w*(\.\w+)*", sag) and sag not in ("doğru", "yanlış", "yok"):
            yield _satir_adayi(p, t, " " * g + f"{sag} = {sol}" + satir[s.son:], f"Yönü düzeltildi: {sag} = {sol}",
                               "Önce değerin adı, sonra = ve en sonda değeri yazılır.", 0.94)


@kodlar("TYD0113")
def _adli_once(p, t):
    satir = p.satirlar[t.satir - 1]
    for m in re.finditer(r"\w+\(", satir):
        bas, d, tirnak = m.end(), 1, False
        for i in range(bas, len(satir)):
            tirnak ^= satir[i] == '"'
            if not tirnak:
                d += {"(": 1, ")": -1}.get(satir[i], 0)
            if d == 0:
                from .onarim import _girdilere_bol
                girdiler = _girdilere_bol(satir[bas:i])
                adli = [x for x in girdiler if re.match(r"[^\W\d]\w*\s*:", x)]
                yeni = ", ".join([x for x in girdiler if x not in adli] + adli)
                if adli and len(adli) < len(girdiler) and yeni != ", ".join(girdiler):
                    yield _satir_adayi(p, t, satir[:bas] + yeni + satir[i:], f"Girdilerin sırası düzeltildi: ({yeni})",
                                       "Önce adsız girdiler, sonra adıyla verilenler (boy: 3) yazılır.", 0.9)
                break


@kodlar("TYD0114")
def _susluyu_kapat(p, t):
    satir = p.satirlar[t.satir - 1]
    i = satir.find("{", t.sutun - 1)
    m = re.match(r"\{\s*\w+(\.\w+)*(\([^(){}\"]*\))?", satir[i:]) if i >= 0 else None
    if m:
        yeni = satir[:i + m.end()] + "}" + satir[i + m.end():]
        yield _satir_adayi(p, t, yeni, f"Süslü parantez kapatıldı: {m[0]}}}",
                           "Yazının içine bir değer koyarken adı { } arasına yazılır; kapanış } unutulmuştu.", 0.94)


@kodlar("TYD0116")
def _sozluk_bicimi(p, t):
    from .onarim import _girdilere_bol
    satir = p.satirlar[t.satir - 1]
    m = re.search(r"sözlük\(", satir)
    d, tirnak = 1, False
    for i in range(m.end(), len(satir)):
        tirnak ^= satir[i] == '"'
        d += 0 if tirnak else {"(": 1, ")": -1}.get(satir[i], 0)
        if d == 0:
            break
    else:
        return
    g = _girdilere_bol(satir[m.end():i])
    if not any(":" in _yazi_disi(x, str).split('"')[-1] for x in g):
        if all(re.match(r'("[^"]*"|\w+)\s*=\s*\S', x) for x in g):
            yeni = ", ".join(re.sub(r'^("[^"]*"|\w+)\s*=\s*', r"\1: ", x) for x in g)
        elif len(g) % 2 == 0:
            yeni = ", ".join(f"{a}: {b}" for a, b in zip(g[::2], g[1::2]))
        else:
            return
        yield _satir_adayi(p, t, satir[:m.end()] + yeni + satir[i:], f"Sözlük şöyle yazıldı: sözlük({yeni[:50]})",
                           "Sözlükte her anahtarın yanına iki nokta ile değeri yazılır: sözlük(\"Ece\": 90, \"Can\": 80).",
                           0.95)


# ------------------------------------------------------------------ çağrılar
@kodlar("TYD0305")
def _cagrilmaz(p, t):
    h = p.tam(t)[-1]
    c = p.baba(h)
    if c.tur != "Cagri" or c.hedef is not h:
        return
    tip, arg = p.tip(h), c.argumanlar
    if h.tur == "Ad" and tip == "herhangi":
        a = p.atamalar(h.ad)
        tip = p.tip(_yalin(a[0].deger)) if a else tip
    m = p.metin(h)
    if tip == "liste" and len(arg) == 1:
        yield Duzeltme(p.degistir((c, f"{m}.öğe({p.metin(arg[0])})")), t.satir, f"{m}.öğe({p.metin(arg[0])}) yapıldı",
                       "Listenin bir öğesi öğe ile alınır. Sıra 1'den başlar.", 0.95)
    elif tip == "sözlük" and len(arg) == 1:
        yield Duzeltme(p.degistir((c, f"{m}.al({p.metin(arg[0])})")), t.satir, f"{m}.al({p.metin(arg[0])}) yapıldı",
                       "Sözlükteki değer al ile alınır.", 0.95)
    elif tip in ("sayı", "yazı", "mantık", "liste", "sözlük") and not arg:
        yield Duzeltme(p.degistir((c, m)), t.satir, f"{m} parantezsiz yazıldı",
                       f"\"{m}\" bir komut değil, bir değer; değerin adından sonra parantez olmaz.", 0.95)
    elif tip == "sayı" and len(arg) == 1:
        yield Duzeltme(p.degistir((c, f"{m} * ({p.metin(arg[0])})")), t.satir, f"Çarpma işareti kondu: {m} * (...)",
                       "Matematikte 2(3 + 1) diye yazılan çarpma, programda * ile yazılır.", 0.85)


@kodlar("TYD0303")
def _girdi_sayisi(p, t):
    c = next(d for d in p.tam(t) if d.tur == "Cagri")
    baba = p.baba(c)
    if c.hedef.tur == "Ad" and not c.argumanlar and not c.adli and baba is not None and baba.tur == "Cagri":
        if _uye_cagrisi(baba, "süz", "dönüştür", "bul") or any(a is c for _ab, a in (baba.adli or [])):
            yield Duzeltme(p.degistir((c, c.hedef.ad)), t.satir, f"{c.hedef.ad} parantezsiz verildi",
                           f"Burada komut çalıştırılmaz, adı verilir; {baba.hedef.ad if baba.hedef.tur == 'Uye' else 'komut'} "
                           "onu her öğe için kendisi çağırır.", 0.97)


@kodlar("TYD0127")
def _komut_adi(p, t):
    d = p.tam(t)[-1]
    if d.tur == "Yazi" and d.deger in p.bilgi.islevler:
        yield Duzeltme(p.degistir((d, d.deger)), t.satir, f"{d.deger} tırnaksız yazıldı",
                       "Tırnak içindeki bir yazıdır; burada komutun kendisi istenir, o yüzden adı tırnaksız yazılır.", 0.97)


@kodlar("TYD0306")
def _kisa_uye(p, t):
    """notlar.kle(60)  →  notlar.ekle(60): o türde tek harf farklı yalnızca bir komut var"""
    u = next((d for d in p.hepsi("Uye") if d.ad_b.satir == t.satir and d.ad_b.sutun == t.sutun), None)
    if u is None or t.oneriler:
        return
    tip = p.tip(u.nesne)
    es = tek_harf(u.ad, YONTEMLER.get(tip) or ALAN_TURLERI.get(tip) or ())
    if es is not None:
        y = p.yer(t.satir, t.sutun)
        yield Duzeltme(p.yama([(y, y + len(u.ad), es)]), t.satir, f"{u.ad} yerine {es} yazıldı",
                       f"\"{u.ad}\" diye bir komut yok; doğrusu {es}.", 0.92)


@kodlar("TYD0306", "TYD0604")
def _uye(p, t):
    u = next((d for d in p.hepsi("Uye") if d.ad_b.satir == t.satir and d.ad_b.sutun == t.sutun), None)
    if u is None:
        return
    tip, ad = p.tip(u.nesne), u.ad
    c = p.baba(u)
    if ad in ("length", "len", "uzunluk", "size", "count", "boyut") and tip in ("liste", "yazı", "sözlük"):
        hedef = c if c.tur == "Cagri" and c.hedef is u and not c.argumanlar else u
        m = p.metin(u.nesne)
        yield Duzeltme(p.degistir((hedef, f"uzunluk({m})")), t.satir, f"uzunluk({m}) yapıldı",
                       "Kaç öğe ya da harf olduğunu uzunluk(...) komutu verir.", 0.96)
        return
    es = UYE_ESANLAM.get(ad)
    if tip == "sözlük" and es == "ekle" and c.tur == "Cagri" and len(c.argumanlar) == 2 \
            or tip == "sözlük" and ad == "ekle" and c.tur == "Cagri" and len(c.argumanlar) == 2:
        es = "koy"
    if es and (tip not in YONTEMLER or es in YONTEMLER[tip]):
        x = p.yer(u.ad_b.satir, u.ad_b.sutun)
        yield Duzeltme(p.yama([(x, x + len(ad), es)]), t.satir, f"{ad} yerine {es} yazıldı",
                       f"Bunun TYD'deki adı \"{es}\".", 0.95)


@kodlar("TYD0209")
def _tur_adi(p, t):
    ad = re.match(r'"(.+?)"', t.asil_ileti)[1]
    es = TUR_ESANLAM.get(ad.lower().replace("i̇", "i"))
    if es:
        x = p.yer(t.satir, t.sutun)
        yield Duzeltme(p.yama([(x, x + len(ad), es)]), t.satir, f"Tür adı düzeltildi: {ad} → {es}",
                       "TYD'de türlerin adı Türkçedir: sayı, yazı, mantık (doğru/yanlış), liste, sözlük.", 0.97)


@kodlar("TYD0207")
def _dosya(p, t):
    ad = re.match(r'"(.+?)"', t.asil_ileti)[1]
    dosyalar = [f for f in os.listdir(p.dizin or ".") if f.endswith((".tyd", ".trpy", ".py"))]
    o = next((f for f in dosyalar if os.path.splitext(f)[0] == os.path.splitext(ad)[0]), None) or oner(ad, dosyalar)
    if o and o != ad:
        x = p.yer(t.satir, 1)
        i = p.kod.index(ad, x)
        yield Duzeltme(p.yama([(i, i + len(ad), o)]), t.satir, f"Dosyanın adı düzeltildi: {o}",
                       f"\"{ad}\" adında bir dosya yok; bu klasörde \"{o}\" var.", 0.85)


# ------------------------------------------------------------------ pencere
def _gosterilen_kutu(p, ad) -> Optional[str]:
    """isim = "" ... giriş ad ... yazı isim: ad hiçbir yerde okunmuyor, gösterilen isim ise hiç değişmiyor. yeni = "" ...
    giriş ein ... liste.ekle(yeni): yeni hep boş, kullanılıyor ama hiç dolmuyor."""
    def satirlari(a):
        return [s for s in p.satirlar if re.search(rf"(?<![\w.]){re.escape(a)}(?!\w)", " ".join(
            [_yazi_disi(s, str)] + re.findall(r"\{[^}]*\}", s)))]
    if any(not re.match(r"\s*giriş\b", s) for s in satirlari(ad)):
        return None
    for a in sorted(p.bilgi.program_degerleri - {ad}):
        ata, oteki = p.atamalar(a), satirlari(a)
        if len(ata) == 1 and _yalin(ata[0].deger).tur == "Yazi" and any(re.match(r"\s*yazı\b", s) for s in oteki) \
                and not any(re.match(r"\s*(giriş|seçim)\b", s) for s in oteki):
            return a
        if ata and p.okunan(a) and all(_yalin(x.deger).tur == "Yazi" and not _yalin(x.deger).deger for x in ata) \
                and not any(re.match(r"\s*(giriş|seçim)\b", s) for s in oteki):
            return a
    return None


@kodlar("TYD0507", "TYD0540")
def _giris(p, t):
    if t.kod == "TYD0507":
        m = re.search(r'"(\w+) = (.+?)" yaz', t.asil_ileti)
        ad, deger = m[1], m[2]
        if deger == '""' and _gosterilen_kutu(p, ad):
            return                              # `olasilik` anlatır
        # giriş addet, adet = 1: kutu programdaki değere bağlanmalı; yeni bir addet kutuya yazılanı boşa götürür
        varolan = [a for a in sorted(p.bilgi.program_degerleri) if a != ad and p.atamalar(a) and not _giris_mi(p, a)]
        es = tek_harf(ad, varolan) or (benzer(ad, varolan) or (0, None))[1]
        baska = [x for x in p.adlar(ad) if p.baba(x) is None or p.baba(x).tur != "Oge"]
        if es is not None:
            if yanlis_yazilmis_mi(ad, es, True) and baska and not p.okunan(es):       # yeni = "" yerine eni = ""
                yield Duzeltme(p.yeniden_adlandir(es, ad), p.atamalar(es)[0].ilk().satir, f"Ad düzeltildi: {es} → {ad}",
                               f"Programın geri kalanında \"{ad}\" yazıyor. Bir ad her yerde harfi harfine aynı yazılır.", 0.93)
            elif yanlis_yazilmis_mi(ad, es, True) and not baska:
                yield Duzeltme(p.degistir(*[(x, es) for x in p.adlar(ad)]), t.satir, f"Ad düzeltildi: {ad} → {es}",
                               f"\"{ad}\" diye bir değer yok, \"{es}\" var. Bir ad her yerde harfi harfine aynı yazılır.", 0.9)
            return
        if not baska and any(yanlis_yazilmis_mi(ad, x, True) for x in {d.ad for d in p.hepsi("Ad")}):
            return                              # giriş eisim, sonra "Merhaba " + isim: hangisi doğru, o ad da tanımsız
        kod = p.araya(p.kullan_yeri(), f"{ad} = {deger}")
        if not t.asil_ileti.startswith("giriş"):
            yield Duzeltme(kod, t.satir, f"Programın başına {ad} = {deger} yazıldı",
                           "Bu öğe, kullanıcının seçtiğini bir değerde saklar; o değer programın başında "
                           "başlangıcıyla tanımlanır.", 0.95)
            return
        yield Duzeltme(kod, t.satir, f"Programın başına {ad} = {deger} yazıldı",
                       "Yazı kutusuna yazılan bir değerde saklanır; o değer programın başında başlangıcıyla "
                       "tanımlanır.", 0.95)
        return
    # ad = girdi("Adın?")  →  ad = "" ve pencerede: giriş ad ile etiket "Adın?"
    c = next(d for d in p.tam(t) if _cagri_mi(d, "girdi")) if any(d.tur == "Cagri" for d in p.tam(t)) \
        else p.baba(p.tam(t)[-1])
    a = p.deyimi(c)
    if a.tur != "Atama" or p.baba(a) is not p.agac or a.hedef.tur != "Ad" or len(p.hepsi("Pencere")) != 1:
        return
    if _yalin(a.deger) is not c:
        return
    ad = a.hedef.ad
    if _giris_mi(p, ad):
        return
    soru = c.argumanlar[0].deger.strip() if c.argumanlar and c.argumanlar[0].tur == "Yazi" else ""
    ic = next(i for i in range(p.blok(p.hepsi("Pencere")[0])[0], len(p.satirlar)) if _icerikli(p.satirlar[i])) + 1
    g = " " * _girinti(p.satirlar[ic - 1])
    r = p.degistir((a.deger, '""')).split("\n")
    r.insert(ic - 1, f"{g}giriş {ad}" + (f' ile etiket "{soru}"' if soru else ""))
    yield Duzeltme("\n".join(r), t.satir, f"Soru pencereye taşındı: giriş {ad}",
                   "girdi(...) soruyu terminalde sorar; pencereli programda terminal görünmez. Pencerede soru bir yazı "
                   f"kutusuyla (giriş) sorulur, yazılan \"{ad}\" değerinde durur.", 0.88)


@kodlar("TYD0510")
def _olay_disarida(p, t):
    s = p.satirlar
    g = _girinti(s[t.satir - 1])
    ust = next(i for i in range(t.satir - 2, -1, -1) if _icerikli(s[i]))
    m = s[ust].strip()
    if _girinti(s[ust]) != g or m.split()[0] not in ("düğme", "giriş", "onay", "kaydırıcı", "seçim", "tarih_seç", "tablo",
                                                         "sekmeler", "seçenek"):
        return                              # yazı, resim: düğme satırı unutulmuş da olabilir, bilinemez
    son = t.satir
    while son < len(s) and (not s[son].strip() or _girinti(s[son]) > g):
        son += 1
    r = list(s)
    r[t.satir - 1:son] = kaydir(s[t.satir - 1:son], 4)
    if not m.endswith(":"):
        r[ust] = s[ust].rstrip() + ":"
    yield Duzeltme("\n".join(r), t.satir, f"{s[t.satir - 1].strip()} bloğu {m[:40]} öğesinin içine alındı",
                   "tıklanınca: hangi öğeye tıklanınca olacağını, o öğenin altına 4 boşluk içeriden yazılarak gösterir; "
                   "öğenin satırı da : ile biter.", 0.96)


def _ayni_yazilan(ad, adlar_):
    """menu → menü, Kaydırıcı → kaydırıcı"""
    return next((a for a in adlar_ if ascii_katla(kucuk(a)) == ascii_katla(kucuk(ad))), None)


@kodlar("TYD0502", "TYD0503", "TYD0561", "TYD0562")
def _baska_dil_ogeleri(p, t):
    """tabs: / tab "A":, slider ses ile min 0, max 10  →  sekmeler: / sekme "A":, kaydırıcı ses ile en_az 0, en_çok 10
    (iç içe öğeler ancak birlikte düzelince doğru olur)"""
    parcalar, degisen = [], []

    def yaz(b, yeni):
        a = p.yer(b.satir, b.sutun)
        parcalar.append((a, a + len(b.metin), yeni))
        if f"{b.metin} → {yeni}" not in degisen:
            degisen.append(f"{b.metin} → {yeni}")

    for d in p.hepsi("Oge"):
        ad = d.ad if d.ad in AS.OGELER else AS.oge_esanlami(d.ad) or _ayni_yazilan(d.ad, AS.OGELER)
        if ad is None:
            continue
        if ad != d.ad:
            yaz(d.ad_b, ad)
        tablo, var = AS.OGELER[ad][2], {a.ad for a in d.ayarlar}
        for a in d.ayarlar:
            if a.ad not in tablo:
                x = AS.ayar_esanlami(a.ad, tablo) or _ayni_yazilan(a.ad, tablo)
                if x is not None and x not in var:
                    var.add(x)
                    yaz(a.ad_b, x)
    if parcalar:
        yield Duzeltme(p.yama(parcalar), t.satir, "TYD'deki adı yazıldı: " + ", ".join(degisen[:4]),
                       "Ekran öğelerinin ve ayarlarının TYD'de Türkçe adları var; başka dillerdeki adları tanınmaz.", 0.95)


@kodlar("TYD0560", "TYD0561")
def _secenek_satirlari(p, t):
    """seçim s: / seçenek "a" / seçenek "b"  →  seçim s ile seçenekler liste("a", "b")"""
    for d in p.hepsi("Oge"):
        a, son = p.blok(d)
        if d.ad != "seçim" or not a <= t.satir < son or d.govde is None or any(x.ad == "seçenekler" for x in d.ayarlar):
            continue
        ic = d.govde.deyimler
        secenekler = [c for c in ic if c.tur == "Oge" and c.ad == "seçenek"]
        if not secenekler or any(c.deger is None or c.ayarlar or c.govde is not None for c in secenekler) or any(
                c.tur != "Olay" for c in ic if c not in secenekler):
            return
        s = p.satirlar[a - 1].rstrip()
        s = s[:-1].rstrip() if s.endswith(":") else s
        s += (", " if d.ayarlar else " ile ") + f"seçenekler liste({', '.join(p.metin(c.deger) for c in secenekler)})"
        silinen = {c.ilk().satir for c in secenekler}
        kalan = [x for n, x in enumerate(p.satirlar[a:son - 1], a + 1) if n not in silinen]
        yield Duzeltme("\n".join(p.satirlar[:a - 1] + [s + (":" if len(secenekler) < len(ic) else "")] + kalan
                                 + p.satirlar[son - 1:]), t.satir, "Seçenekler listeye alındı",
                       "Açılır listenin seçenekleri tek bir liste olarak seçim satırına yazılır.", 0.95)


@kodlar("TYD0514", "TYD0100", "TYD0101")
def _liste_ayari(p, t):
    """seçenekler "a", "b"  →  seçenekler liste("a", "b")"""
    s = p.satirlar[t.satir - 1]
    deger = r'(?:"[^"]*"|\d+(?:\.\d+)?)'
    m = re.search(rf"\b(seçenekler|başlıklar)\s+({deger}(?:\s*,\s*{deger})*)(?=\s*(?:,|:|$))", s)
    if m and _icerikli(s) and s.split()[0] in ("seçim", "tablo"):
        yield _satir_adayi(p, t, f"{s[:m.start(2)]}liste({m[2]}){s[m.end(2):]}", f"{m[1]} listeye alındı",
                           "Birden çok değer bir listede durur: liste(\"a\", \"b\").", 0.96)


@kodlar("TYD0153", "TYD0100", "TYD0101", "TYD0503")
def _en_az_en_cok(p, t):
    """kaydırıcı ses ile en az 0, en çok 10  →  en_az 0, en_çok 10"""
    s = p.satirlar[t.satir - 1]
    yeni = re.sub(r'("[^"]*"|--.*)|\ben (az|çok)(?= )', lambda m: m[1] or f"en_{m[2]}", s)
    if yeni != s and s.split()[0] == "kaydırıcı":
        yield _satir_adayi(p, t, yeni, "Ayarın adı alt çizgiyle yazıldı", "Ayar adları tek sözcüktür; iki sözcük alt "
                           "çizgiyle birleşir: en_az, en_çok.", 0.96)


@kodlar("TYD0201", "TYD0100", "TYD0563")
def _kisayol(p, t):
    """kısayol Ctrl+N, kısayol "Ctrl-N", kısayol "N"  →  kısayol "Ctrl+N\""""
    s = p.satirlar[t.satir - 1]
    m = re.search(r'\bkısayol\s+(?:"([^"]*)"|((?:\w+\s*[+-]\s*)*\w+)(?=\s*(?:,|:|$)))', s)
    if not m or t.kod != "TYD0563" and m[2] is None or m[2] is not None and m[2] in p.adlar_kumesi:
        return
    parcalar = [x for x in re.split(r"[\s+-]+", m[1] if m[2] is None else m[2]) if x]
    adlar_ = {"control": "Ctrl", "ctrl": "Ctrl", "kontrol": "Ctrl", "shift": "Shift", "üstkarakter": "Shift", "cmd": "Ctrl",
              "command": "Ctrl", "del": "Delete", "sil": "Delete"}
    parcalar = [adlar_.get(kucuk(x), x.upper() if len(x) < 4 else x) for x in parcalar]
    if len(parcalar) == 1 and len(parcalar[0]) == 1:
        parcalar = ["Ctrl"] + parcalar                     # tek harf yazı yazarken de basılır
    yeni = "+".join(parcalar)
    if AS.kisayol_coz(yeni) is not None:
        yield _satir_adayi(p, t, f'{s[:m.start()]}kısayol "{yeni}"{s[m.end():]}', f'Kısayol yazıldı: "{yeni}"',
                           "Kısayol çift tırnak içinde, tuşların arasına + konarak yazılır: \"Ctrl+N\", \"F5\".", 0.95)


@kodlar("TYD0567")
def _sayi_tutan(p, t):
    """ses = "" ... kaydırıcı ses  →  ses = 0"""
    ad = re.search(r'ama "(\w+)"', t.asil_ileti)[1]
    ilk = re.search(r" = (\d+) yaz", t.asil_ileti)[1]
    parcalar = []
    for a in p.atamalar(ad):
        x = _yalin(a.deger)
        if x.tur != "Yazi" or x.deger.strip() and not re.fullmatch(r"\d+(\.\d+)?", x.deger.strip()):
            return
        parcalar.append((a.deger, x.deger.strip() or ilk))
    if parcalar:
        yield Duzeltme(p.degistir(*parcalar), t.satir, f"{ad} sayı yapıldı", f"\"{ad}\" değerini bu öğe değiştirir ve ona "
                       "hep sayı koyar; başlangıcı da tırnaksız bir sayı olmalı.", 0.94)


@kodlar("TYD0526")
def _iki_olay(p, t):
    d = next(x for x in p.hepsi("Olay") if x.ad_b.satir == t.satir)
    ilk = next(x for x in p.baba(d).deyimler if x.tur == "Olay" and x.ad == d.ad)
    a, b = p.blok(d)
    c = p.blok(ilk)[1]
    govde = p.satirlar[a:b - 1]
    r = p.satirlar[:c - 1] + govde + p.satirlar[c - 1:a - 1] + p.satirlar[b - 1:]
    yield Duzeltme("\n".join(r), t.satir, f"İki {d.ad}: bloğu birleştirildi",
                   f"Bir öğenin tek {d.ad}: bölümü olur; ikisinin satırları sırayla tek bölümde toplandı.", 0.95,
                   tahmin=f"İki satır grubu ayrı düğmeler içinse {p.metin(d).split(chr(10))[1].strip()[:50]} satırının üstüne "
                          f"kendi düğme satırını ve {d.ad}: satırını yaz.")


@kodlar("TYD0530")
def _hizli_zamanlayici(p, t):
    x, y = p.yer(t.satir, t.sutun), p.yer(t.bitis_satir, t.bitis_sutun)
    yield Duzeltme(p.yama([(x, y, "0.05")]), t.satir, "Süre 0.05 saniye yapıldı",
                   "Zamanlayıcı en az 0.05 saniyede bir çalışabilir (saniyede 20 kez); daha hızlısı bilgisayarı "
                   "çok yorar.", 0.95)


@kodlar("TYD0531", "TYD0532")
def _zamanlayici_yeri(p, t):
    d = p.dugum(t, "Zamanlayici")
    pen = p.hepsi("Pencere")
    if len(pen) != 1:
        return
    g = _girinti(p.satirlar[pen[0].govde.deyimler[0].ilk().satir - 1])
    kod = p.tasi(d, p.blok(pen[0])[1], g)
    yield Duzeltme(kod, t.satir, "Zamanlayıcı pencerenin içine taşındı",
                   "Zamanlayıcı pencere açıkken çalışır; bu yüzden doğrudan pencere: bloğunun içine yazılır.", 0.94)


@kodlar("TYD0501")
def _pencerede_deyim(p, t):
    satir = p.satirlar[t.satir - 1]
    pen = next((i for i in range(t.satir - 1, -1, -1) if _icerikli(p.satirlar[i]) and _girinti(p.satirlar[i]) == 0), None)
    if pen is None or not p.satirlar[pen].startswith("pencere"):
        return
    ilk = next(i for i in range(pen + 1, len(p.satirlar)) if _icerikli(p.satirlar[i]))
    if _girinti(satir) == _girinti(p.satirlar[ilk]) and re.match(r"\s*[^\W\d]\w*\s*=\s*[^=]", satir):
        r = list(p.satirlar)
        del r[t.satir - 1]
        r.insert(pen, satir.strip())
        yield Duzeltme("\n".join(r), t.satir, f"{satir.strip()[:40]} pencerenin üstüne taşındı",
                       "Pencerenin içinde yalnızca ekranda görünenler yazılır; değerler programın başında verilir.", 0.9)


# ------------------------------------------------------------------ uyarılar (program çalışır ama istenen bu değil)
@kodlar("TYD0901")
def _yazilis(p, t):
    x, y = p.yer(t.satir, t.sutun), p.yer(t.bitis_satir, t.bitis_sutun)
    dogru = re.search(r'yerine "(.+?)"', t.asil_ileti)[1]
    yield Duzeltme(p.yama([(x, y, dogru)]), t.satir, f"{p.kod[x:y]} yerine {dogru} yazıldı",
                   "İkisi de çalışır; sözcüğün doğru yazılışı budur.", 0.99)


@kodlar("TYD0908")
def _cevap_yok(p, t):
    c = next(d for d in p.tam(t) if d.tur == "Cagri")
    f = p.bilgi.islevler[c.hedef.ad]
    son = f.govde.deyimler[-1]
    x = p.deyimi(c)
    if any(d.tur == "Yazdir" for d in dugumler(f.govde)):
        if x.tur == "Yazdir" and len(x.degerler) == 1 and x.degerler[0] is c:
            yield Duzeltme(p.degistir((x, p.metin(c))), t.satir, f"yazdır silindi: {p.metin(c)}",
                           f"\"{f.ad}\" zaten kendisi ekrana yazıyor; başına yazdır konunca bir de \"yok\" yazılırdı.", 0.93)
        return
    satir = son.ilk().satir
    g = " " * _girinti(p.satirlar[satir - 1])
    if son.tur == "Atama" and son.hedef.tur == "Ad" and not son.alan.get("sabit") \
            and son.hedef.ad not in p.bilgi.islev_globalleri.get(id(f), []):
        ad = son.hedef.ad
        yield Duzeltme(p.araya(p.blok(son)[1], f"{g}ver {ad}"), satir, f"Komutun sonuna ver {ad} eklendi",
                       f"Komutun içindeki \"{ad}\" dışarıdan görünmez; sonucu dışarıya ver ile verir. ver olmadığı için "
                       "burada \"yok\" çıkıyordu.", 0.92)
    elif son.tur == "IfadeDeyim" and son.ifade.tur != "Cagri":
        yield Duzeltme(p.degistir((son, f"ver {p.metin(son)}")), satir, f"ver eklendi: ver {p.metin(son)}",
                       "Komut sonucu ver ile verir; yalnızca hesabı yazmak yetmez.", 0.95)


@kodlar("TYD0907")
def _belki_yok(p, t):
    ad = re.match(r'"(.+?)" yalnızca (\d+)', t.asil_ileti)
    ad, n = ad[1], int(ad[2])
    a = next(x for x in p.atamalar(ad) if x.ilk().satir >= n)
    tip = p.tip(_yalin(a.deger))
    deger = _BOS_DEGER.get(tip, "yok")
    ust = next(d for d in p.hepsi("Eger", "Dene", "Her", "Iken", "Tekrar") if d.ilk().satir == n)
    g = " " * _girinti(p.satirlar[ust.ilk().satir - 1])
    yield Duzeltme(p.araya(n, f"{g}{ad} = {deger}"), t.satir, f"Başlangıç değeri verildi: {ad} = {deger}",
                   f"\"{ad}\" yalnızca {n}. satırdaki koşul doğruysa oluşuyordu; koşul yanlış olunca program burada "
                   "dururdu. Başta bir değeri olunca hep çalışır.", 0.88,
                   tahmin=f"Koşul yanlışken {ad} ne olsun, sen seç: {deger} yerine istediğin değeri yaz.")


@kodlar("TYD0906")
def _harf_farki(p, t):
    m = re.match(r'"(.+?)" ile (\d+)\. satırdaki "(.+?)"', t.asil_ileti)
    ad, dogru = m[1], m[3]
    yield Duzeltme(p.degistir(*[(d, dogru) for d in p.adlar(ad)]), t.satir, f"{ad} yerine {dogru} yazıldı",
                   f"Büyük ve küçük harf ayrı sayılır: \"{ad}\" ile \"{dogru}\" iki ayrı değer olurdu.", 0.88)


# ------------------------------------------------------------------ teşhis çıkmayan sessiz yanlışlar
def sessiz(p: Program) -> Iterator[Duzeltme]:
    """Denetçinin yanlış demediği ama büyük olasılıkla istenmeyen kod."""
    for f in (_eksi_eksi, _yanlis_yontem, _turun_alani, _bitisik_hesapla, _okunmayan_ad, _yazi_sayi_kars, _sonradan_girdi, _biriken_girdi, _listede_yazi_sayi, _oyunda_klasor, _yontem_deyimi, _toplanan_girdi, _sifirdan_sayan, _sozluk_anahtari, _bitmeyen_dongu,
              _verilen_degerler, _parantezsiz_komut, _komutdeger_yerinde, _olmayan_alan, _toplanan_giris):
        try:
            yield from f(p)
        except (IndexError, AttributeError, ValueError, KeyError, TypeError, StopIteration):
            if SIKI:
                raise
            continue


def _yanlis_yontem(p):
    """h = s.harıler(): türü bilinmeyen bir değerde, hiçbir türde olmayan komut"""
    hepsi = {y for v in YONTEMLER.values() for y in v} | {y for v in ALAN_TURLERI.values() for y in v}
    kendi = {a.ad for t in p.hepsi("TurTanim") for a in t.alanlar + t.komutlar}
    if any(d.python is not None for d in p.hepsi("KullanAlan")) or p.hepsi("Kullan"):
        return
    for c in p.hepsi("Cagri"):
        h = c.hedef
        if h.tur != "Uye" or h.ad in hepsi | kendi or p.tip(h.nesne) != "herhangi":
            continue
        es = benzer(h.ad, hepsi | kendi)
        if es is not None:
            y = p.aralik(h)[1] - len(h.ad)
            yield Duzeltme(p.yama([(y, y + len(h.ad), es[1])]), h.ilk().satir, f"{h.ad} yerine {es[1]} yazıldı",
                           f"\"{h.ad}\" diye bir komut yok; doğrusu {es[1]}. Program bu satıra gelince dururdu.", 0.92)


def _turun_alani(p):
    """türün komutunda hız = 5: yeni bir değer oluyor, nesnenin hızı değişmiyor"""
    for tur in p.hepsi("TurTanim"):
        alanlar = {a.ad for a in tur.alanlar}
        for k in tur.komutlar:
            girdiler = {g.ad for g in k.girdiler}
            ic = list(dugumler(k))
            for a in ic:
                if a.tur != "Atama" or a.hedef.tur != "Ad" or a.hedef.ad in girdiler:
                    continue
                ad = a.hedef.ad
                es = None if ad in alanlar else tek_harf(ad, [x.ad for x in dugumler(a.deger) if x.tur == "Uye"
                                                              and p.metin(x.nesne) == "bu" and x.ad in alanlar])
                if es is not None and len(ad) > 2 and sum(x.tur == "Ad" and x.ad == ad for x in ic) == 1:
                    yield Duzeltme(p.degistir((a.hedef, f"bu.{es}")), a.ilk().satir, f"Ad düzeltildi: {ad} → bu.{es}",
                                   f"\"{ad}\" hiçbir yerde kullanılmıyor; bu satır nesnenin {es} değerini değiştirmeliydi.", 0.9)
                if ad not in alanlar:
                    continue
                if sum(x.tur == "Ad" and x.ad == ad for x in ic) == sum(
                        x.tur == "Atama" and x.hedef.tur == "Ad" and x.hedef.ad == ad for x in ic):     # hiç okunmuyor
                    yield Duzeltme(p.degistir((a.hedef, f"bu.{ad}")), a.ilk().satir, f"bu.{ad} yapıldı",
                                   f"\"{ad}\" bu türün kendi parçası; \"bu.\" yazılmazsa nesnenin değeri değişmez, komut "
                                   "bitince kaybolan yeni bir değer olur.", 0.94)


def _okunmayan_ad(p):
    """puan = 0 ... pauan = puan + 1: hiç kullanılmayan değer, kullanılan birinin yanlış yazılmışı"""
    adlar_ = list(dict.fromkeys(a.hedef.ad for a in p.hepsi("Atama") if a.hedef.tur == "Ad"))
    for ad in adlar_:
        if p.okunan(ad) or not p.atamalar(ad) or _giris_mi(p, ad):
            continue
        ilk = p.atamalar(ad)[0]
        es = _karisan(p, ad, ilk, adlar_)
        # Yalnızca satırın kendi sağında geçiyorsa (puaan = puan + 1) ya da içerideki bir satırda Türkçe harfleri hiç
        # yazılmamışsa (gecti = doğru) kesindir; yoksa `suphe` sorar.
        # acı / açı, sınır / sinir, kaz = kız + 1 ayrı değerler olabilir.
        if es is None:
            continue
        kendinde = any(x.tur == "Ad" and x.ad == es[1] for x in dugumler(ilk.deger))
        harfsiz = kucuk(ad) == ascii_katla(kucuk(es[1])) and _girinti(p.satirlar[ilk.ilk().satir - 1]) > 0 and len(
            {p.tip(_yalin(ilk.deger)), p.tip(_yalin(p.atamalar(es[1])[0].deger))} - {"herhangi"}) == 1
        if (kendinde and (yanlis_yazilmis_mi(ad, es[1], True) or kucuk(ad) == kucuk(es[1])) or harfsiz) and not any(a.alan.get("sabit") for a in p.atamalar(es[1]) + p.atamalar(ad)):
            yield Duzeltme(p.yeniden_adlandir(ad, es[1]), ilk.ilk().satir, f"Ad düzeltildi: {ad} → {es[1]}",
                           f"\"{ad}\" programın hiçbir yerinde kullanılmıyor, \"{es[1]}\" ise kullanılıyor; harf yanlışı "
                           "olduğu için değer değişmiyordu.", 0.86)


def _karisan(p, ad, ilk, adlar_) -> Optional[Tuple[int, str]]:
    aday = [a for a in adlar_ if a != ad and p.okunan(a) and p.atamalar(a)
            and p.aralik(p.atamalar(a)[0]) < p.aralik(ilk)
            and len({p.tip(_yalin(x.deger)) for x in (p.atamalar(a)[0], ilk)} - {"herhangi"}) < 2]
    es = tek_harf(ad, [x.ad for x in dugumler(ilk.deger) if x.tur == "Ad" and x.ad in aday])
    return (1, es) if es is not None else benzer(ad, aday)


def suphe(p: Program) -> Iterator[Tuple[int, str, str]]:
    """Yanlış olabilecek ama doğru da olabilecek yerler: (satır, ileti, öneri). Bunlara dokunulmaz."""
    adlar_ = list(dict.fromkeys(a.hedef.ad for a in p.hepsi("Atama") if a.hedef.tur == "Ad"))
    for ad in adlar_:
        if not p.okunan(ad) and p.atamalar(ad) and not _giris_mi(p, ad):
            ilk = p.atamalar(ad)[0]
            es = _karisan(p, ad, ilk, adlar_)
            if es is not None and not any(t.kod == "TYD0970" and t.satir == ilk.ilk().satir for t in p.teshisler):
                yield (ilk.ilk().satir, f"\"{ad}\" bir değer alıyor ama hiçbir yerde kullanılmıyor.",
                       f"\"{es[1]}\" yazmak istediysen adı düzelt; ayrı bir değerse sorun yok.")
    yield from _kuskulu_siralar(p)
    for d in p.hepsi("Sayi"):
        m = p.metin(d)
        if re.fullmatch(r"[1-9]\d{0,2}\.000", m):
            yield (d.ilk().satir, f"{m} burada yalnızca {m[:-4]} demek; nokta ondalık bölümü ayırır.",
                   f"{m[:-4]} bin demek istediysen noktasız yaz: {m.replace('.', '')}")
    for n, satir in enumerate(p.satirlar, 1):
        m = re.sub(r'"[^"]*"', "§", _notu_ayir(satir)[0])
        y = re.findall(r"(?<![\w.,])\d+,\d+(?![\w.,])", m) if re.match(r"\s*yazdır\s", m) else []
        if len(y) == 1 and m.count(",") == 1 and "(" not in m and re.search(rf"{y[0]}\s*[*/+-]|[*/+-]\s*{y[0]}", m):
            yield (n, f"Burada virgül iki ayrı değer yazdırır: {y[0].replace(',', ' ve ')}.",
                   f"Ondalık sayı istediysen nokta kullan: {y[0].replace(',', '.')}")
    for h in p.hepsi("Hesapla"):
        k = next((x.hedef.ad for x in dugumler(h.deger) if x.tur == "Cagri" and x.hedef.tur == "Ad"
                  and p.bilgi.islev_globalleri.get(id(p.bilgi.islevler.get(x.hedef.ad)))), None)
        if k is not None:
            yield (h.ilk().satir, f"\"{h.ad}\" her kullanıldığında {k}() yeniden çalışır ve başka bir değeri de değiştirir.",
                   f"Bir kez hesaplansın istiyorsan baştaki hesapla sözcüğünü sil: {h.ad} = ...")
    for d in p.hepsi("Ikili"):
        sol, sag = _yalin(d.sol), _yalin(d.sag)
        if d.op in ("=", "<>") and {p.tip(sol), p.tip(sag)} == {"yazı", "sayı"} and {sol.tur, sag.tur} != {"Yazi", "Sayi"} \
                and all(x.tur != "Ad" or p.atamalar(x.ad) and all(p.tip(_yalin(a.deger)) == p.tip(x) for a in p.atamalar(x.ad))
                        for x in (sol, sag)):               # döngüde türü değişen değer eşit de olabilir
            yield (d.ilk().satir, f"Burada bir yazı ile bir sayı karşılaştırılıyor: {p.metin(d)[:60]}. İkisi hiç eşit olmaz.",
                   "Tırnak içindeki \"7\" bir yazıdır. Sayı olarak karşılaştırmak istiyorsan değeri tırnaksız ver.")
    for c in p.hepsi("Cagri"):
        for tur, v in _istenenler(p, c):
            if {tur, p.tip(_yalin(v))} == {"sayı", "yazı"}:
                yield (c.ilk().satir, f"\"{c.hedef.ad}\" burada bir {tur} istiyor ama {p.metin(v)[:40]} bir {p.tip(_yalin(v))}.",
                       "Komutun tanımında girdinin yanına ne istediği yazılmış. Ya verdiğin değeri ona uydur ya da tanımdaki "
                       "türü değiştir.")
    for d in p.hepsi("Ad"):
        if (d.ad in YERLESIKLER or d.ad in p.bilgi.islevler) and not p.atamalar(d.ad) and deger_yerinde(p, d) \
                and d.ad not in p.bilgi.program_degerleri and not _komut_mu_soruluyor(p, d):
            yield (d.ilk().satir, f"\"{d.ad}\" bir komutun adı; burada cevabı değil, komutun kendisi duruyor.",
                   f"Cevabını istiyorsan parantezle çağır: {d.ad}(...). Bir değer istiyorsan onun adını yaz.")


def _kuskulu_siralar(p) -> Iterator[Tuple[int, str, str]]:
    """0'dan sayılan programda l[i], l.öğe(i) oldu ama i'nin başlangıcı değişmedi: bir yanındaki öğe geliyor olabilir"""
    kaynak = _yazisiz(p.kaynak)
    if "[" not in kaynak or not _SIFIRDAN.search(kaynak):
        return
    for c in p.hepsi("Cagri"):
        if not _uye_cagrisi(c, "öğe", "koy") or c.hedef.nesne.tur != "Ad" or p.tip(c.hedef.nesne) == "sözlük" or not \
                re.search(rf"(?<![\w.]){c.hedef.nesne.ad}\[", kaynak):
            continue
        x = _yalin(c.argumanlar[0])
        if x.tur in ("Sayi", "Yazi") or _cagri_mi(x, "uzunluk"):
            continue
        if x.tur == "Ad":
            ilk = next((p.metin(a.liste.argumanlar[0]) for a in p.atalar(c) if a.tur == "Her" and a.degisken == x.ad
                        and _cagri_mi(a.liste, "aralık")), None) or next(iter(p.metin(a.deger) for a in p.atamalar(x.ad)), "")
            if ilk == "1" and not re.search(rf"(?<!\w){x.ad}\s*(=|in\s+range\()\s*1\b", kaynak):
                continue                            # sayma 1'den başlatıldı: sıra doğru
        m, l = p.metin(x), c.hedef.nesne.ad
        dogru = m[:-4] if m.endswith(" - 1") else f"{m} + 1"
        yield (c.ilk().satir, f"TYD'de sıra 1'den başlar. {m} sayısı 0'dan sayıyorsa burada bir önceki öğe gelir.",
               f"Öyleyse bir ekle: {l}.{c.hedef.ad}({dogru}{')' if c.hedef.ad == 'öğe' else ', ...)'}")


def _bitisik_hesapla(p):
    """hesaplakat = n * 10, programda kat kullanılıyor  →  hesapla kat = ..."""
    for a in p.hepsi("Atama"):
        ad = a.hedef.ad if a.hedef.tur == "Ad" else ""
        for k in ("hesapla", "sabit"):
            kalan = ad[len(k):]
            if ad.startswith(k) and kalan and p.okunan(kalan) and not p.okunan(ad) and not p.atamalar(kalan):
                y = p.aralik(a.hedef)[0]
                yield Duzeltme(p.yama([(y, y + len(ad), f"{k} {kalan}")]), a.ilk().satir, f"Araya boşluk kondu: {k} {kalan}",
                               f"{k} ayrı bir sözcüktür; bitişik yazılınca \"{ad}\" diye başka bir ad oluyordu.", 0.93)


def _yazi_sayi_kars(p):
    """yaş = girdi(...); eğer yaş > 10  →  yazı ile sayı hiç eşit olmaz, karşılaştırılamaz."""
    for d in p.hepsi("Ikili"):
        if d.op not in _KARSILASTIRMA:
            continue
        sol, sag = _yalin(d.sol), _yalin(d.sag)
        if {p.tip(sol), p.tip(sag)} != {"yazı", "sayı"} or {sol.tur, sag.tur} == {"Yazi", "Sayi"} and d.op in ("=", "<>"):
            continue                                # yazdır "1" = 1: bilerek denenmiş
        y = sol if p.tip(sol) == "yazı" else sag
        if d.op in ("=", "<>") and y.tur == "Ad":
            verilen = [_yalin(a.deger) for a in p.atamalar(y.ad)]
            if p.deyimi(d).tur == "Yazdir" and all(v.tur == "Yazi" for v in verilen):
                continue                            # x = "7"  yazdır x = 7: eşit mi diye bakılıyor; `suphe` söyler
            if any(p.tip(v) == "sayı" for v in verilen):
                continue                            # seçim = ""  seçim <> 0 iken: seçim = sayıya(girdi(...))
        satir = d.ilk().satir
        if _sayisal(y) or y.tur in ("Ad", "Cagri"):
            yield from sayi_yap(p, y, satir=satir)


def _sonradan_girdi(p):
    """tahmin = 0 ... tahmin = girdi("Tahmin: "): bir sayı olarak başlayan değer yazıya dönüyor"""
    for ad in dict.fromkeys(a.hedef.ad for a in p.hepsi("Atama") if a.hedef.tur == "Ad"):
        atamalar = p.atamalar(ad)
        girdiler = [a for a in atamalar if _cagri_mi(_yalin(a.deger), "girdi")]
        obur = {p.tip(_yalin(a.deger)) for a in atamalar if a not in girdiler}
        if not girdiler or not obur or not obur <= {"sayı", "yok", "yazı"} or "yazı" in obur and any(
                _yalin(a.deger).tur != "Yazi" or _yalin(a.deger).deger for a in atamalar if a not in girdiler):
            continue
        sayiyla = yaziyla = False
        for d in p.hepsi("Ikili"):
            s, g = _yalin(d.sol), _yalin(d.sag)
            if d.op not in _KARSILASTIRMA + ("-", "*", "/", "%") or not any(x.tur == "Ad" and x.ad == ad for x in (s, g)):
                continue
            o = g if s.tur == "Ad" and s.ad == ad else s
            if o.tur == "Yazi" and not o.deger or o.tur == "Yok":
                yaziyla = yaziyla or "sayı" not in obur and o.tur == "Yazi" and p.baba(d) is not None and p.baba(d).tur == "Eger"
            elif p.tip(o) == "sayı":
                sayiyla = True
            elif p.tip(o) == "yazı":
                yaziyla = True
        if sayiyla and not yaziyla:
            yield Duzeltme(p.degistir(*[(_yalin(a.deger), f"sayıya({p.metin(_yalin(a.deger))})") for a in girdiler]),
                           girdiler[0].ilk().satir, "girdi(...) sayıya çevrildi",
                           GIRDI_ACIKLAMA + f" \"{ad}\" sayılarla karşılaştırılıyor; yazı olarak kalırsa hiçbir sayıya "
                           "eşit olmaz.", 0.94)


def yazi_girdileri(p, hepsi=False) -> List[Duzeltme]:
    """Sayıya çevrilmemiş her girdi(...) için (hepsi: birlikte) onu sayıya çeviren öneri. Motor deneyerek seçer."""
    yerler = [c for c in p.hepsi("Cagri") if _cagri_mi(c, "girdi") and p.baba(c) is not None
              and not _cagri_mi(p.baba(c), "sayıya")]
    aciklama = GIRDI_ACIKLAMA + " Programı çalıştırınca hesap burada durdu; çevirince sonuna kadar gitti."

    def oneri(cc):
        return Duzeltme(p.degistir(*[(c, f"sayıya({p.metin(c)})") for c in cc]), cc[0].ilk().satir,
                        "girdi(...) sayıya çevrildi", aciklama, 0.9)
    return ([oneri(yerler)] if yerler else []) if hepsi else [oneri([c]) for c in yerler]


def _biriken_girdi(p):
    """toplam = 0 ... n = girdi("Not: ") ... toplam = toplam + n: 0'dan başlayan toplama yazı ekleniyor"""
    for a in p.hepsi("Atama"):
        v = _yalin(a.deger)
        if a.hedef.tur != "Ad" or v.tur != "Ikili" or v.op != "+":
            continue
        s, g = _yalin(v.sol), _yalin(v.sag)
        ilk = p.atamalar(a.hedef.ad)[0] if p.atamalar(a.hedef.ad) else None
        if s.tur != "Ad" or s.ad != a.hedef.ad or ilk is None or _yalin(ilk.deger).tur != "Sayi":
            continue
        kaynak = g
        if g.tur == "Ad":
            ata = p.atamalar(g.ad)
            kaynak = _yalin(ata[0].deger) if len(ata) == 1 else g
            if any(d.op in _KARSILASTIRMA and any(x.tur == "Ad" and x.ad == g.ad for x in (_yalin(d.sol), _yalin(d.sag)))
                   and any(p.tip(x) == "yazı" and x.tur == "Yazi" for x in (_yalin(d.sol), _yalin(d.sag)))
                   for d in p.hepsi("Ikili")):
                continue                        # n = "son" diye de bakılıyor: her zaman sayı değil
        if _cagri_mi(kaynak, "girdi"):
            yield Duzeltme(p.degistir((kaynak, f"sayıya({p.metin(kaynak)})")), kaynak.ilk().satir,
                           "girdi(...) sayıya çevrildi", GIRDI_ACIKLAMA + f" Çevrilmezse \"{a.hedef.ad}\" toplanmaz, "
                           "yazılar yan yana dizilir: 0 + 3 + 5 yerine \"035\".", 0.94)


def _listede_yazi_sayi(p):
    """notlar = liste(1, 2)  notlar.ekle("3"): sayı listesine karışan tırnaklı sayı"""
    for a in p.hepsi("Atama"):
        v = _yalin(a.deger)
        if a.hedef.tur != "Ad" or not _cagri_mi(v, "liste") or len(p.atamalar(a.hedef.ad)) != 1:
            continue
        ogeler = list(v.argumanlar)
        ogeler += [c.argumanlar[0] for c in p.hepsi("Cagri") if _uye_cagrisi(c, "ekle", "ekle_başa")
                   and c.hedef.nesne.tur == "Ad" and c.hedef.nesne.ad == a.hedef.ad and len(c.argumanlar) == 1]
        yazilar = [x for x in ogeler if _sayisal(_yalin(x))]
        if yazilar and len(yazilar) < len(ogeler) and all(p.tip(_yalin(x)) == "sayı" for x in ogeler if x not in yazilar):
            yield Duzeltme(p.degistir(*[(x, _sayi(_yalin(x))) for x in yazilar]), yazilar[0].ilk().satir,
                           f"Listedeki {p.metin(yazilar[0])} tırnaktan çıkarıldı",
                           TIRNAK_ACIKLAMA + f" \"{a.hedef.ad}\" listesindeki öteki öğeler sayı.", 0.92)


def _oyunda_klasor(p):
    if not p.bilgi.oyun:
        return
    for c in p.hepsi("Cagri"):
        if c.hedef.tur == "Uye" and p.tip(c.hedef.nesne) == "alan:dosya" and c.argumanlar \
                and c.argumanlar[0].tur == "Yazi" and re.search(r"[/\\]", c.argumanlar[0].deger):
            ad = re.split(r"[/\\]", c.argumanlar[0].deger)[-1]
            if ad:
                hepsi = [x for x in p.hepsi("Yazi") if x.deger == c.argumanlar[0].deger]
                yield Duzeltme(p.degistir(*[(x, f'"{ad}"') for x in hepsi]), c.ilk().satir,
                               f"Dosyanın adı kısaltıldı: \"{ad}\"",
                               "Oyunun dosyaları kendi kayıt klasöründe durur; klasör adı yazılmaz.", 0.93)


_PARANTEZSIZ = {"liste": ("sırala", "ters"), "yazı": ("büyük", "küçük", "kırp", "harfler", "böl"), "sözlük": ()}
_YENI_YAZI = ("büyük", "küçük", "kırp", "değiştir", "tekrar", "parça")
_YOK_VEREN = ("ekle", "çıkar", "sırala", "ters", "ekle_başa", "koy")


def _yontem_deyimi(p):
    for d in p.hepsi("IfadeDeyim", "Atama"):
        satir = d.ilk().satir
        if d.tur == "Atama":
            h, v = d.hedef, _yalin(d.deger)
            if h.tur == "Uye":                                      # l.ekle = 3
                y = YONTEMLER.get(p.tip(h.nesne), {}).get(h.ad)
                if y and y[1] == 1 and y[2] == "yok":
                    yeni = f"{p.metin(h)}({p.metin(d.deger)})"
                    yield Duzeltme(p.degistir((d, yeni)), satir, f"Parantezle yazıldı: {yeni}",
                                   f"{h.ad} bir komut; ona verilen değer = ile değil parantez içinde yazılır.", 0.95)
            elif _uye_cagrisi(v, *_YOK_VEREN) and p.tip(v.hedef.nesne) == "liste" and v.hedef.nesne.tur == "Ad" \
                    and h.tur == "Ad" and h.ad == v.hedef.nesne.ad:  # l = l.sırala()
                yield Duzeltme(p.degistir((d, p.metin(d.deger))), satir, f"{h.ad} = silindi: {p.metin(v)}",
                               f"{v.hedef.ad} listenin kendisini değiştirir, yeni bir liste vermez; {h.ad} = yazılınca "
                               f"\"{h.ad}\" yok olurdu.", 0.96)
            continue
        x = _yalin(d.ifade)
        if x.tur == "Uye" and x.ad in _PARANTEZSIZ.get(p.tip(x.nesne), ()):       # l.sırala
            x_metin = p.metin(x) + "()"
            if x.ad in _YENI_YAZI and x.nesne.tur == "Ad":
                x_metin = f"{x.nesne.ad} = {x_metin}"
            yield Duzeltme(p.degistir((d, x_metin)), satir, f"Parantez eklendi: {x_metin}",
                           f"{x.ad} bir komut; çalışması için sonuna parantez konur. Parantezsiz yazılınca hiçbir şey "
                           "olmaz.", 0.96)
        elif x.tur == "Uye" and any(k.ad == x.ad and all(g.varsayilan is not None for g in k.girdiler)
                                    for tt in p.hepsi("TurTanim") if tt.ad == p.tip(x.nesne) for k in tt.komutlar):
            yield Duzeltme(p.degistir((d, p.metin(x) + "()")), satir, f"Parantez eklendi: {p.metin(x)}()",
                           "Komut, adının sonuna parantez konunca çalışır; parantezsiz yazılınca hiçbir şey olmaz.", 0.95)
        elif x.tur == "Ad" and x.ad in p.bilgi.islevler and x.ad not in p.bilgi.program_degerleri \
                and all(g.varsayilan is not None for g in p.bilgi.islevler[x.ad].girdiler):       # selamla
            yield Duzeltme(p.degistir((d, f"{x.ad}()")), satir, f"Parantez eklendi: {x.ad}()",
                           "Komut, adının sonuna parantez konunca çalışır.", 0.95)
        elif _uye_cagrisi(x, *_YENI_YAZI) and p.tip(x.hedef.nesne) == "yazı" and x.hedef.nesne.tur == "Ad":
            ad = x.hedef.nesne.ad                                    # ad.büyük() tek başına
            yield Duzeltme(p.degistir((d, f"{ad} = {p.metin(x)}")), satir, f"Sonuç saklandı: {ad} = {p.metin(x)}",
                           f"{x.hedef.ad} yazıyı değiştirmez, yeni bir yazı verir; sonucu saklanmazsa kaybolur.", 0.9)


# yaşadığın, boya, kaçıncı ve notun başlığı sayı sormaz
_SAYI_SORUSU = re.compile(r"\b(sayı(?!n\b)|kaç(?!ıncı)|rakam|puan|not[uı](?!n \w)|yaş(?!a|gün)|boy(?!a|n)|kilo|fiyat|tutar)", re.I)


def _toplanan_girdi(p):
    """a = girdi("1. sayı: ")  b = girdi("2. sayı: ")  yazdır a + b  →  "35" değil 8"""
    def toplam_mi(d):
        """yazdır "Toplamları:", a + b;  toplam_ = a + b"""
        x, b = p.deyimi(d), p.baba(d)
        yazilar = [_yalin(y).deger for y in x.degerler if _yalin(y).tur == "Yazi"] if x.tur == "Yazdir" else [
            x.hedef.ad] if x.tur == "Atama" and x.hedef.tur == "Ad" else []
        return b is x and any(re.match(r"\W*toplam", kucuk(y)) for y in yazilar)      # "Topladığım çiçekler:" değil

    def sorusu(d, toplam=False):
        if d.tur != "Ad":
            return None
        a = p.atamalar(d.ad)
        v = _yalin(a[0].deger) if len(a) == 1 else None
        return v if v is not None and _cagri_mi(v, "girdi") and v.argumanlar and v.argumanlar[0].tur == "Yazi" \
            and (_SAYI_SORUSU.search(v.argumanlar[0].deger)
                 or toplam and not re.search(r"\b(ad|isim|soyad|kelime|sözcük|harf|yazı|cümle)", v.argumanlar[0].deger, re.I)) \
            else None
    for d in p.hepsi("Ikili"):
        if d.op != "+" or re.search(r"(?i)yan yana|birleş|bitişik", p.metin(p.deyimi(d))):
            continue
        s, g = sorusu(_yalin(d.sol), toplam_mi(d)), sorusu(_yalin(d.sag), toplam_mi(d))
        if s is not None and g is not None:
            parcalar = {id(x): (x, f"sayıya({p.metin(x)})") for x in (s, g)}
            yield Duzeltme(p.degistir(*parcalar.values()), s.ilk().satir, "Girilen sayılar sayıya çevrildi",
                           GIRDI_ACIKLAMA + " Çevrilmezse 3 + 5 yerine yazılar yan yana konur: 35.", 0.9,
                           tahmin="" if all(re.search(r"\b(sayı|rakam)", x.argumanlar[0].deger, re.I) for x in (s, g)) else
                           "Cevaplar sayı değil de yan yana konacak yazılarsa sayıya( ile sonundaki ) işaretini sil.")


def _sifirdan_sayan(p):
    """Listede sıra 1'den başlar: aralık(0, uzunluk(l)) + l.öğe(i)"""
    for d in p.hepsi("Her"):
        if not _cagri_mi(d.liste, "aralık") or d.liste.adli:
            continue
        a = d.liste.argumanlar
        i = d.degisken
        siralar = [c for c in dugumler(d.govde) if _uye_cagrisi(c, "öğe") and c.hedef.nesne.tur == "Ad" and c.argumanlar
                   and any(x.tur == "Ad" and x.ad == i for x in dugumler(c.argumanlar[0]))]
        if not siralar or any(c.argumanlar[0].tur != "Ad" for c in siralar):
            continue                                                 # öğe(i + 1): sıfırdan saymak doğru
        l = siralar[0].hedef.nesne.ad
        if any(c.hedef.nesne.ad != l for c in siralar) or any(
                _uye_cagrisi(c, "ekle", "çıkar", "ekle_başa") for c in dugumler(d.govde)):
            continue
        son = re.sub(r"\s", "", p.metin(a[-1]))
        bas = p.metin(a[0]) if len(a) == 2 else "1"
        if son in (f"uzunluk({l})", f"uzunluk({l})+1", f"uzunluk({l})-1") and bas in ("0", "1") \
                and (bas, son) not in (("1", f"uzunluk({l})"), ("1", f"uzunluk({l})-1")):
            dogru = f"aralık(1, uzunluk({l}))"
            yield Duzeltme(p.degistir((d.liste, dogru)), d.ilk().satir, f"Sayma düzeltildi: {dogru}",
                           "Listede ilk öğe 1. sıradadır (0. öğe yoktur) ve aralık son sayıyı da içerir. Bu yüzden "
                           "1'den uzunluğa kadar sayılır.", 0.95)
    for d in p.hepsi("Iken"):
        k = _yalin(d.kosul)
        if k.tur != "Ikili" or k.op not in ("<", "<=") or _yalin(k.sol).tur != "Ad":
            continue
        i = _yalin(k.sol).ad
        m = re.fullmatch(r"uzunluk\((\w+)\)", re.sub(r"\s", "", p.metin(k.sag)))
        siralar = [c for c in dugumler(d.govde) if _uye_cagrisi(c, "öğe") and c.argumanlar
                   and any(x.tur == "Ad" and x.ad == i for x in dugumler(c.argumanlar[0]))]
        ilk = [a for a in p.atamalar(i) if p.aralik(a)[1] <= p.aralik(d)[0]]
        if not m or not siralar or any(c.argumanlar[0].tur != "Ad" for c in siralar) or not ilk:
            continue
        v = _yalin(ilk[-1].deger)
        if v.tur == "Sayi" and v.deger == 0:
            arttiran = [a for a in p.atamalar(i) if p.aralik(d)[0] < p.aralik(a)[0] < p.aralik(d)[1]]
            if len(arttiran) == 1 and p.aralik(arttiran[0])[0] > max(p.aralik(c)[0] for c in siralar):
                yield Duzeltme(p.degistir((v, "1"), (k, f"{p.metin(k.sol)} <= {p.metin(k.sag)}")), d.ilk().satir,
                               f"Sayma 1'den başlatıldı: {i} = 1, {p.metin(k.sol)} <= {p.metin(k.sag)}",
                               "Listede ilk öğe 1. sıradadır; 0. öğe yoktur. Sayaç 1'den başlar ve uzunluğa eşit "
                               "olana kadar gider.", 0.93)
    for c in p.hepsi("Cagri"):
        if _uye_cagrisi(c, "öğe") and c.argumanlar and _yalin(c.argumanlar[0]).tur == "Sayi" \
                and _yalin(c.argumanlar[0]).deger == 0 and p.tip(c.hedef.nesne) == "liste" \
                and not any(a.tur == "Dene" for a in p.atalar(c)):
            yield Duzeltme(p.degistir((c.argumanlar[0], "1")), c.ilk().satir, "öğe(0) yerine öğe(1) yazıldı",
                           "Listede sıra 1'den başlar: ilk öğe öğe(1), ikinci öğe öğe(2). 0. öğe yoktur.", 0.93)


def _sozluk_anahtari(p):
    """Bütün anahtarları belli olan sözlükte olmayan ama birine çok benzeyen anahtar."""
    for a in p.hepsi("Atama"):
        if a.hedef.tur != "Ad" or _yalin(a.deger).tur != "Sozluk" or len(p.atamalar(a.hedef.ad)) != 1:
            continue
        ad = a.hedef.ad
        ciftler = _yalin(a.deger).ciftler
        if not ciftler or any(k.tur != "Yazi" for k, _v in ciftler):
            continue
        anahtarlar = [k.deger for k, _v in ciftler]
        kullanim = [x for x in p.adlar(ad) if x is not a.hedef]
        babalar = [p.baba(x) for x in kullanim]
        if any(b.tur != "Uye" or b.nesne is not x for x, b in zip(kullanim, babalar)):
            if any(b.tur in ("Cagri", "Atama") for b in babalar):
                continue                                             # sözlük başka yere veriliyor: orada değişebilir
        cagrilar = [p.baba(b) for b in babalar if b.tur == "Uye"]
        if any(_uye_cagrisi(c, "koy", "çıkar", "içerir") for c in cagrilar):
            continue                                                 # olup olmadığına bakılıyor: olmayabilir
        for c in cagrilar:
            if _uye_cagrisi(c, "al") and len(c.argumanlar) == 1 and c.argumanlar[0].tur == "Yazi":
                k = c.argumanlar[0].deger
                o = (benzer(k, anahtarlar) or (0, None))[1] if k not in anahtarlar else None
                if o is None and k not in anahtarlar and len(k) > 2:        # ane → anne; alo ile ali ayrı adlardır
                    o = next((a for a in (tek_harf(k, anahtarlar),) if a and len(a) != len(k)), None)
                if o:
                    yield Duzeltme(p.degistir((c.argumanlar[0], f'"{o}"')), c.ilk().satir,
                                   f"Sözlükteki ad düzeltildi: \"{k}\" → \"{o}\"",
                                   f"Sözlükte \"{k}\" yok, \"{o}\" var. Aranan ad harfi harfine aynı olmalı.", 0.92,
                                   tahmin=f"\"{k}\" gerçekten başka bir şeyse onu sözlüğe de ekle ya da olmayınca ne "
                                          f"olacağını yaz: {ad}.al(\"{k}\", 0)", durursa=f'"{k}" yok')


def _bitmeyen_dongu(p):
    """Koşulundaki değer döngünün içinde hiç değişmeyen iken döngüsü."""
    for d in p.hepsi("Iken"):
        k = _yalin(d.kosul)
        adlar = {x.ad for x in dugumler(k) if x.tur == "Ad"}
        govde = list(dugumler(d.govde))
        if any(x.tur in ("Dur", "Dondur") for x in govde) or any(x.tur == "Cagri" for x in dugumler(k)):
            continue
        if any(x.tur == "Cagri" and (x.hedef.tur == "Ad" and x.hedef.ad in p.bilgi.islevler
                                     or x.hedef.tur == "Uye" and x.hedef.ad not in YONTEMLER["yazı"]
                                     and x.hedef.ad not in YONTEMLER["liste"]) for x in govde):
            continue                                                 # çağrılan komut değeri değiştirebilir
        icte = [x for x in govde if x.tur == "Atama" and x.hedef.tur == "Ad" and x.hedef.ad in adlar]
        satir = d.ilk().satir
        if k.tur != "Ikili" or k.op not in _KARSILASTIRMA or _yalin(k.sol).tur != "Ad" or not _yalin(k.sag).tur in (
                "Sayi", "Ad", "Yazi", "Cagri"):
            continue
        ad, op = _yalin(k.sol).ad, k.op
        oncekiler = [a for a in p.atamalar(ad) if p.aralik(a)[1] <= p.aralik(d)[0]]
        if not oncekiler:
            continue
        # can > 0 iken: cn = can - 1: değişmesi gereken can, adı yanlış yazılmış
        yanlis = [x for x in govde if x.tur == "Atama" and x.hedef.tur == "Ad" and not icte and not p.okunan(x.hedef.ad)
                  and tek_harf(x.hedef.ad, [ad]) and any(z.tur == "Ad" and z.ad == ad for z in dugumler(x.deger))]
        if yanlis:
            if len(yanlis) == 1:
                x = yanlis[0]
                yield Duzeltme(p.degistir((x.hedef, ad)), x.ilk().satir, f"Ad düzeltildi: {x.hedef.ad} → {ad}",
                               f"\"{ad}\" döngünün içinde hiç değişmiyordu, döngü sonsuza kadar sürerdi; \"{x.hedef.ad}\" ise "
                               "hiçbir yerde kullanılmıyor.", 0.9, True)
            continue
        ilk = _yalin(oncekiler[-1].deger)
        g = " " * _girinti(p.satirlar[d.govde.deyimler[0].ilk().satir - 1])
        sonu = p.blok(d)[1]
        if icte:
            # i > 0 iken: i = i + 1: yanlış yöne sayıyor
            if len(icte) == 1 and ilk.tur == "Sayi" and op in ("<", "<=", ">", ">=") and _yalin(k.sag).tur == "Sayi":
                m = re.fullmatch(rf"{re.escape(ad)}\s*=\s*{re.escape(ad)}\s*([+-])\s*(\d+(?:\.\d+)?)", p.metin(icte[0]))
                yukari = op in ("<", "<=")
                saglaniyor = eval_kars(ilk.deger, op, _yalin(k.sag).deger)      # noqa: PGH001 - kendi işlevimiz
                if m and saglaniyor and float(m[2]) > 0 and (m[1] == "+") != yukari:
                    yeni = f"{ad} = {ad} {'+' if yukari else '-'} {m[2]}"
                    yield Duzeltme(p.degistir((icte[0], yeni)), icte[0].ilk().satir, f"Sayma yönü düzeltildi: {yeni}",
                                   f"Döngü {p.metin(k)} olduğu sürece sürer; {ad} yanlış yöne gittiği için hiç "
                                   "bitmezdi.", 0.85, True, tahmin="Sayma yönü doğruydu da koşul yanlışsa bu satırı eski "
                                   "hâline getir, koşuldaki işareti çevir.")
            continue
        if ilk.tur == "Cagri" and _cagri_mi(ilk, "girdi") or _cagri_mi(ilk, "sayıya") and _cagri_mi(_yalin(ilk.argumanlar[0]), "girdi"):
            yeni = p.metin(oncekiler[-1])
            yield Duzeltme(p.araya(sonu, g + yeni), satir, "Soru döngünün içinde yeniden soruldu",
                           f"\"{ad}\" döngünün içinde hiç değişmiyordu; döngü sonsuza kadar sürerdi. Cevap her turda "
                           "yeniden sorulmalı.", 0.88, True)
            continue
        # artış döngünün altında, içeriye alınmamış
        kardes = p.baba(d).deyimler
        n = next(i for i, x in enumerate(kardes) if x is d)
        alt = kardes[n + 1] if n + 1 < len(kardes) else None
        desen = re.compile(rf"{re.escape(ad)}\s*=\s*{re.escape(ad)}\s*[-+*/]")
        if alt is not None and alt.tur == "Atama" and desen.match(p.metin(alt)):
            a, b = p.blok(alt)
            r = list(p.satirlar)
            r[a - 1:b - 1] = kaydir(r[a - 1:b - 1], 4)
            yield Duzeltme("\n".join(r), a, f"{p.metin(alt)} döngünün içine alındı",
                           f"Bu satır döngünün dışında kalmıştı; \"{ad}\" hiç değişmediği için döngü bitmezdi. Döngünün "
                           "içindeki satırlar 4 boşluk içeriden yazılır.", 0.95, True)
        elif ilk.tur == "Sayi" and op in ("<", "<=", ">", ">=") and p.tip(_yalin(k.sag)) == "sayı":
            yeni = f"{ad} = {ad} {'+' if op in ('<', '<=') else '-'} 1"
            yield Duzeltme(p.araya(sonu, g + yeni), satir, f"Döngünün sonuna {yeni} eklendi",
                           f"\"{ad}\" döngünün içinde hiç değişmiyordu; {p.metin(k)} hep doğru kalır, döngü sonsuza "
                           "kadar sürerdi.", 0.9, True,
                           tahmin=f"{ad} her turda birer birer değişiyor; başka türlü değişecekse bu satırı düzelt.")


def eval_kars(a, op, b) -> bool:
    return {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[op]


# ------------------------------------------------------------------ Python alışkanlığı
_PY_SATIR = re.compile(r"(?m)^\s*(def \w+\(|for \w+ in |while .+:|if .+:|elif .+:|else\s*:|return\b|print\s*\(|class \w+|"
                       r"try\s*:|except\b|import \w|from \w+ import)")
_PY_CAGRI = {"len": "uzunluk", "str": "yazıya", "int": "sayıya", "float": "sayıya", "input": "girdi", "abs": "mutlak",
             "max": "en_büyük", "min": "en_küçük", "sum": "toplam", "round": "yuvarla"}


_PY_IZI = re.compile(r"==|!=|[-+*/]=|\b(True|False|None|and|or|elif|len|str|int|range|input)\b|\belse\s*:|\w\[|'")


_KOSELI_SIRA = re.compile(r"(?<![\w.])([^\W\d]\w*)\[\s*(\d+)\s*\]")
# Sıranın 0'dan sayıldığını gösteren: l[0], range(...) ve başka dilin satırları
_SIFIRDAN = re.compile(r"(?m)\w\[\s*0\s*\]|\brange\s*\(|^\s*(print\s*\(|(for|while|if|def)\b.*:|(let|const|var)\s|console\.log)")


def _yazisiz(kod) -> str:
    return re.sub(r'"[^"\n]*"', '""', kod)


def _bir_artir(satir, kaynak) -> str:
    """Sıfırdan sayılan programda l[2] üçüncü öğedir  →  l[3]. (l[0]'ı `_koseliler` 1 yapar; sözlükte sayı bir addır.)
    l[1] += 5 de l[1] = l[1] + 5 yapılır."""
    satir = re.sub(r"^(\s*)([^\W\d]\w*\[[^\[\]]+\])\s*([-+*/])=\s*(.+)$", lambda m: f"{m[1]}{m[2]} = {m[2]} {m[3]} " + (
        m[4] if m[3] == "+" or re.fullmatch(r"[\w.]+", m[4]) else f"({m[4]})"), satir)
    if not _SIFIRDAN.search(_yazisiz(kaynak)):
        return satir
    return _yazi_disi(satir, lambda x: _KOSELI_SIRA.sub(
        lambda m: m[0] if m[2] == "0" or re.search(rf"(?m)^\s*(?:\w+\s+)?{m[1]}\s*=\s*(sözlük\(|\{{)", kaynak)
        else f"{m[1]}[{int(m[2]) + 1}]", x))


def _koseli_cevir(satir, kaynak, kod) -> Optional[str]:
    """Köşeli ayraçlı satırın TYD'deki hâli; sırası tırnaklı olan (k["ad"]) liste değil sözlüktür"""
    yeni = next((y for _k, y, _d in _koseliler(_Satir(_bir_artir(satir, kaynak)), kod)), None)
    return yeni if yeni is None else re.sub(r'\.öğe\((?="[^"]*"\))', ".al(", yeni)


@kodlar("TYD0156", "TYD0103")
def _koseli_sira(p, t):
    """l[0] ... l[2]  →  l.öğe(1) ... l.öğe(3): sayılı sıraların hepsi birlikte çevrilir ki aynı yerden sayılsın"""
    satirlar, n = list(p.satirlar), t.satir - 1
    if not _KOSELI_SIRA.search(_yazisiz(satirlar[n])):
        return
    sifirdan = _SIFIRDAN.search(_yazisiz(p.kaynak)) is not None
    for i, satir in enumerate(satirlar):
        if (i == n or sifirdan) and _KOSELI_SIRA.search(_yazisiz(_notu_ayir(satir)[0])):
            asil, notu = _notu_ayir(satir)
            yeni = _koseli_cevir(asil, p.kaynak, p.kod)
            if yeni is None:
                continue
            satirlar[i] = " " * _girinti(satir) + yeni + notu
    m = _KOSELI_SIRA.search(_yazisiz(p.satirlar[n]))
    liste_mi = re.search(rf"(?m)^\s*{m[1]}\s*=\s*(sözlük\(|\{{)", p.kod) is None
    yield Duzeltme("\n".join(satirlar), t.satir, "Köşeli ayraç yerine öğe yazıldı" if liste_mi else
                   "Köşeli ayraç yerine al yazıldı",
                   "TYD'de köşeli ayraç yoktur. Listede sıra 1'den başlar: ilk öğe öğe(1), ikinci öğe öğe(2)." if liste_mi
                   else "TYD'de köşeli ayraç yoktur; sözlükteki değer al(...) ile alınır.", 0.93, kalip=True,
                   tahmin="" if sifirdan or not liste_mi else
                   f"TYD'de ilk öğe {m[1]}.öğe(1) ile alınır. Sen 0'dan sayarak yazdıysan sayıyı bir artır: "
                   f"{m[1]}.öğe({int(m[2]) + 1})")


@kodlar("TYD0306")
def _sozlukte_nokta(p, t):
    """kişi.ad  →  kişi.al("ad"): sözlüğün içindekine noktayla ulaşılmaz"""
    for u in p.hepsi("Uye"):
        if u.ad_b.satir != t.satir or u.ad_b.sutun != t.sutun or p.tip(u.nesne) != "sözlük" or u.nesne.tur != "Ad":
            continue
        baba, ilk = p.baba(u), p.atamalar(u.nesne.ad)
        if baba is not None and baba.tur == "Cagri" and baba.hedef is u or not ilk \
                or f'"{u.ad}"' not in "".join(p.metin(a.deger) for a in ilk):
            continue
        yield Duzeltme(p.degistir((u, f'{u.nesne.ad}.al("{u.ad}")')), t.satir,
                       f"Sözlükten değer alındı: {u.nesne.ad}.al(\"{u.ad}\")",
                       "Sözlükteki bir değer adıyla istenir: al(\"ad\"). Nokta, türlerin içindekiler ve komutlar içindir.", 0.95)


def _sabit_turu(metin) -> Optional[str]:
    metin = metin.strip()
    return "yazı" if re.fullmatch(r""""[^"]*"|'[^']*'""", metin) else "sayı" if re.fullmatch(r"-?\d+(\.\d+)?", metin) else \
        "mantık" if metin in ("True", "False", "doğru", "yanlış", "Doğru", "Yanlış") else None


def siniftan(p: Program) -> Optional[Duzeltme]:
    """class Kedi: / def __init__(self, ad): self.ad = ad  →  tür Kedi: / ad: yazı. Yalnızca alanları __init__'te tek tek
    verilen, başka sınıftan türemeyen sınıf; ötesi (türetme, __init__'te hesap) anlatılır, çevrilmez."""
    m = re.search(r"(?m)^class (\w+)(?:\(\))?:[ \t]*$", p.kod)
    if m is None or not re.search(r"(?m)^\s+def \w+\(self\b", p.kod):
        return None
    bas = p.kod[:m.start()].count("\n")
    son = next((i for i in range(bas + 1, len(p.satirlar)) if _icerikli(p.satirlar[i]) and not _girinti(p.satirlar[i])),
               len(p.satirlar))
    alanlar, sabitler, komutlar, i, ic = [], [], [], bas + 1, _girinti(next((s for s in p.satirlar[bas + 1:son] if _icerikli(s)), ""))
    cagri = re.search(rf"(?<![\w.]){m[1]}\(([^()]*)\)", "\n".join(p.satirlar[son:]))
    verilen = [x.strip() for x in re.findall(r'(?:"[^"]*"|[^,"])+', cagri[1])] if cagri else []

    def deger(x):
        return {"True": "doğru", "False": "yanlış"}.get(x.strip(), re.sub(r"^'([^'\"]*)'$", r'"\1"', x.strip()))
    while i < son:
        s = p.satirlar[i]
        i += 1
        if not s.strip():
            continue
        if _girinti(s) != ic:
            return None
        a = re.fullmatch(r"\s*(\w+)\s*=\s*(.+?)\s*", s)
        d = re.fullmatch(r"\s*def (\w+)\(self(?:,\s*(.*))?\):\s*", s)
        if a and _sabit_turu(a[2]):
            sabitler.append(f"{a[1]}: {_sabit_turu(a[2])} = {deger(a[2])}")
            continue
        if d is None:
            return None
        govde = []
        while i < son and (not p.satirlar[i].strip() or _girinti(p.satirlar[i]) > ic):
            govde.append(p.satirlar[i])
            i += 1
        if d[1] != "__init__":
            if d[1].startswith("__"):
                return None
            komutlar += [" " * ic + f"komut {d[1]}({d[2] or ''}):"] + [
                _yazi_disi(x, lambda y: re.sub(r"(?<![\w.])self(?=\.)", "bu", y)) for x in govde]
            continue
        girdiler = [x.strip() for x in d[2].split(",")] if d[2] else []
        adlar_ = [re.split(r"\s*[=:]", x)[0] for x in girdiler]
        esler = [re.fullmatch(r"\s*self\.(\w+)\s*=\s*(.+?)\s*", x) for x in govde if x.strip()]
        if None in esler or [e[2] for e in esler if e[2] in adlar_] != adlar_:
            return None                             # girdi sırası tür kurulurken de aynı olmalı
        for e in esler:
            if e[2] in adlar_:
                k = adlar_.index(e[2])
                var = re.search(r"=\s*(.+)$", girdiler[k])
                tur = _sabit_turu(var[1]) if var else _sabit_turu(verilen[k]) if k < len(verilen) else None
                if var and tur is None:
                    return None
                alanlar.append(f"{e[1]}: {tur or 'herhangi'}" + (f" = {deger(var[1])}" if var else ""))
            elif _sabit_turu(e[2]):
                sabitler.append(f"{e[1]}: {_sabit_turu(e[2])} = {deger(e[2])}")
            else:
                return None
    alanlar += sabitler                             # Nokta(3, 4) ilk alanları doldurur; başlangıcı belli olanlar sonda
    if not komutlar and not alanlar or len({x.split(":")[0] for x in alanlar}) < len(alanlar):
        return None
    yeni = [f"tür {m[1]}:"] + [" " * ic + x for x in alanlar] + komutlar
    return Duzeltme("\n".join(p.satirlar[:bas] + yeni + p.satirlar[son:]), bas + 1, f"class yerine tür yazıldı: {m[1]}",
                    "TYD'de kendi türün tür ile yazılır: önce alanları (ad: yazı), sonra komutları. Komutun içinde nesnenin "
                    "kendisi bu'dur (bu.ad), girdilere yazılmaz.", 0.9)


def pythondan(p: Program) -> Optional[Duzeltme]:
    """Python gibi yazılmış programın tamamı TYD'ye çevrilir (yalnızca satır satır karşılığı olanlar)."""
    satirlar = list(p.satirlar)
    ilk = _PY_SATIR.search(p.kod)
    if ilk is None:
        return None
    sonuc, sayi, rastgele = [], 0, "random" in p.kod
    hatali = {t.satir for t in p.hatalar}
    sinifli = re.search(r"(?m)^\s*(def|class) ", p.kod) is not None
    for n, satir in enumerate(satirlar):
        g, govde = _girinti(satir), satir.strip()
        if not govde or govde.startswith("--"):
            sonuc.append(satir)
            continue
        if govde.startswith("#"):
            sonuc.append(" " * g + "--" + govde[1:])
            continue
        if re.match(r"(import|from) random\b", govde) or re.match(r"if __name__\s*==", govde):
            sonuc.append(None)
            continue
        if n + 1 not in hatali and not _PY_SATIR.search(satir) and not _PY_IZI.search(
                re.sub(r'"[^"]*"', '""', govde)):
            sonuc.append(satir)             # doğru satıra dokunulmaz (adı self ya da print olan değer olabilir)
            continue
        eski = govde
        s = _Satir(satir)
        if s.b:
            alt = "\n".join(satirlar[n + 1:])
            yeni = [y for y in _python_satiri(s, alt)]
            if yeni:
                govde = yeni[-1]
            if govde.startswith("dene:") or govde.startswith("olmazsa:"):
                pass
        m = re.fullmatch(r"([\w.]+)\s*([-+*/])=\s*(.+)", govde)
        if m:
            sag = m[3] if m[2] in "+" or re.fullmatch(r"[\w.]+", m[3]) else f"({m[3]})"
            govde = f"{m[1]} = {m[1]} {m[2]} {sag}"
        m = re.fullmatch(r"print\s*\((.*)\)", govde)
        if m:
            govde = f"yazdır {m[1]}" if m[1].strip() else 'yazdır ""'
        govde = re.sub(r"""\bf(["'])""", r"\1", govde)
        if '"' not in govde:
            govde = re.sub(r"'([^']*)'", r'"\1"', govde)

        def cevir(x):
            x = re.sub(r"(?<!\w)(len|str|int|float|input|abs|max|min|sum|round)\s*\(", lambda m: _PY_CAGRI[m[1]] + "(", x)
            x = re.sub(r"\brandom\.randint\(|\brandint\(", "rastgele(", x)
            for a, b in (("True", "doğru"), ("False", "yanlış"), ("None", "yok"), ("and", "ve"), ("or", "veya"),
                         ("not", "değil"), ("break", "dur"), ("continue", "sonraki"), ("self", "bu")):
                if a == "self" and not sinifli:
                    continue
                x = re.sub(rf"(?<![\w.]){a}\b", b, x)         # h.and: noktadan sonraki ad sözcük değildir
            x = x.replace("==", "=").replace("!=", "<>")
            return re.sub(r"\.([a-z]+)(?=\()", lambda m: "." + (m[1] if m[1] == "sil" else UYE_ESANLAM.get(m[1], m[1])), x)
        if re.match(r"(if|elif|while|eğer|değilse eğer)\b", govde) and " in " in govde:
            govde = (_uyelik(govde) or (govde,))[0]
        govde = _yazi_disi(govde, cevir)
        satir_yeni = " " * g + govde
        s = _Satir(satir_yeni)
        if s.b and re.search(r"[\[\]{}]", _yazi_disi(govde, str)):
            for _ in range(3):
                if re.search(r"\[[^\[\]]*:", _yazisiz(satir_yeni)):        # l[1:3]
                    break
                kose = _koseli_cevir(satir_yeni, p.kaynak, p.kod)
                if kose is None or " " * g + kose == satir_yeni:
                    break
                satir_yeni = " " * g + kose
        sayi += eski != satir_yeni.strip()
        sonuc.append(satir_yeni)
    if not sayi and not rastgele:
        return None
    kod = "\n".join(s for s in sonuc if s is not None)
    n = p.kod.count("\n", 0, ilk.start()) + 1
    return Duzeltme(kod, n, f"Python gibi yazılmış satırlar TYD'ye çevrildi ({sayi} satır)",
                    "Bu satırlar Python diliyle yazılmıştı. TYD'de print yerine yazdır, if yerine eğer, for yerine "
                    "\"... içindeki her x için:\", def yerine komut yazılır.", 0.86)


# ------------------------------------------------------------------ tek anlamı olan satır kalıpları
# Her işlev satırı (notsuz) alır, yalnızca başka türlü okunamayan bir yanlışı düzeltir; yoksa satırı aynen verir.
_AD = r"[^\W\d]\w*"
_SAYI = r"\d+(?:\.\d+)?"


def _notu_ayir(satir) -> Tuple[str, str]:
    """yazdır a  -- not  →  ("yazdır a", "  -- not")"""
    m = re.search(r"\s*(?<!\S)--", re.sub(r'"[^"]*"', lambda m: "a" * len(m[0]), satir))
    return (satir[:m.start()], satir[m.start():]) if m else (satir, "")


def _maskele(satir) -> Tuple[str, List[str]]:
    """Yazıları §0§ gibi işaretlerle değiştirir: içlerindeki virgül ve işaretler karışmasın."""
    yazilar: List[str] = []

    def al(m):
        yazilar.append(m[0])
        return f"§{len(yazilar) - 1}§"
    return re.sub(r'"[^"]*"', al, satir), yazilar


def _ac(satir, yazilar) -> str:
    return re.sub(r"§(\d+)§", lambda m: yazilar[int(m[1])], satir)


def _taninan(p, n) -> set:
    """Öteki satırlarda geçen adlar."""
    return {"hata"} | {x for i, s in enumerate(p.satirlar) if i != n
                       for x in re.findall(_AD, re.sub(r'"[^"]*"', "", _notu_ayir(s)[0]))} | p.adlar_kumesi


def _sayi_mi(p, ad) -> bool:
    a = p.atamalar(ad)
    return bool(a) and all(p.tip(_yalin(x.deger)) == "sayı" for x in a)


def _k_buyuk_harf(p, s, n):
    m = re.match(rf"(\s*)({_AD})(?!\s*[=.(\w])(\s+{_AD})?", s)
    if not m or m[2].isupper() is False or kucuk(m[2]) not in _SATIR_BASI:
        return s
    ikinci = kucuk(m[3]) if m[3] and kucuk(m[2]) == "değilse" and kucuk(m[3]).strip() == "eğer" else m[3] or ""
    return m[1] + kucuk(m[2]) + ikinci + s[m.end():]


def _k_son_isaret(p, s, n):
    """yazdır "Süre doldu"!  →  yazdır "Süre doldu!\""""
    if s.count('"') % 2:
        return s
    parca = re.split(r'("[^"]*")', s)
    for i in range(2, len(parca), 2):
        m = re.match(r"\s*([!?…]+|\.(?=\s*$))(?=\s*([,)+:]|$))", parca[i])
        if m:
            parca[i - 1] = parca[i - 1][:-1] + m[1] + '"'
            parca[i] = parca[i][m.end():]
    return "".join(parca)


def _k_yanlis_kapanis(p, s, n):
    """yazdır "Güle güle'  →  yazdır "Güle güle\""""
    if '"' not in s and s.count("'") > 2 and s.count("'") % 2:      # yazdır 'Ali'nin evi'
        return re.sub(r"^(\s*yazdır )'(.*)'$", r'\1"\2"', s)
    if s.count('"') % 2 == 0:
        return s
    if re.search(r"""(?<![\w'])'[^'"]+'\s*\)*\s*:?$""", s):      # "5 'elma' ve 3 'armut': tek tırnak sözcüğün kendi tırnağı
        return s
    y = re.sub(r"'(?=\s*\)*\s*:?$)", '"', s)
    return y if y != s else re.sub(r"""(?<=[\s(,])'(?=[^'"]*"\s*\)*\s*:?$)""", '"', s)


def _k_yuzde(p, s, n):
    """maaş * %10, maaş * 10%  →  maaş * 10 / 100"""
    m, y = _maskele(s)
    m = re.sub(rf"\*\s*%\s*({_SAYI})(?![\w.])", r"* \1 / 100", m)
    m = re.sub(rf"\*\s*({_SAYI})\s*%(?=\s*($|[),:+-]))", r"* \1 / 100", m)
    return _ac(re.sub(rf"((?:=|\(|,|\+|-|\byazdır|\bver)\s*)%\s*({_SAYI})\s*\*", r"\1\2 / 100 *", m), y)


def _k_acik_parantez(p, s, n):
    """l.ekle"a")  →  l.ekle("a")"""
    m, y = _maskele(s)
    if m.count(")") != m.count("(") + 1:
        return s
    yerler = [x for x in re.finditer(rf"({_AD})\s?(?=§\d+§)", m) if m[x.start() - 1:x.start()] == "."
              or x[1] in YERLESIKLER or x[1] in p.bilgi.islevler]
    return _ac(m[:yerler[0].end(1)] + "(" + m[yerler[0].end():], y) if len(yerler) == 1 else s


def _k_sifir(p, s, n):
    """yaş = 2O (O harfi)  →  20"""
    m, y = _maskele(s)
    return _ac(re.sub(r"(?<![\w.])\d+[oO][\doO]*(?!\w)", lambda x: re.sub("[oO]", "0", x[0]), m), y)


def _k_para(p, s, n):
    """fiyat = 1.250,50  →  fiyat = 1250.50"""
    return re.sub(rf"^(\s*(?:sabit |hesapla )?{_AD}\s*=\s*)(\d{{1,3}}(?:\.\d{{3}})+),(\d{{1,2}})$",
                  lambda m: m[1] + m[2].replace(".", "") + "." + m[3], s)


def _k_ondalik(p, s, n):
    """f = d * 1,8 + 32;  eğer boy > 1,80:  parantezin ve yazdır satırının dışında virgülün başka anlamı yoktur"""
    if not re.match(rf"\s*((?:sabit |hesapla )?{_AD}(\.{_AD})*\s*=(?!=)|(değilse )?eğer\b|ver\b)", s) or _cogul_virgul(s):
        return s
    m, y = _maskele(s)
    derin, disi = 0, []
    for c in m:
        derin += {"(": 1, ")": -1}.get(c, 0)
        disi.append(c if derin <= 0 else "·")
    yerler = [x.start(1) for x in re.finditer(r"(?<![\w.,])\d+(,)\d+(?![\w.,])", "".join(disi))]
    if len(yerler) != disi.count(","):
        return s
    for i in yerler:
        m = m[:i] + "." + m[i + 1:]
    return _ac(m, y)


def _k_yan_yana(p, s, n):
    """yazdır "Yaşın " yaş "!"  →  aralarına virgül"""
    m = re.match(r"\s*(yazdır|yazı|düğme)\s", s)
    if s.count('"') % 2 or not m:
        return s
    b, taninan = _Satir(s).b, _taninan(p, n)
    if m[1] != "yazdır":                            # öğe tek değer alır: yazı "Puan: " + puan ile boyut 20
        b = b[:next((i for i, x in enumerate(b) if x.metin == "ile"), len(b))]

    def deger(x):
        return x.tur in ("YAZI", "SAYI") or x.tur == "AD" and x.metin in taninan
    if any(x.tur == "AD" and x.metin not in taninan and x.metin not in YERLESIKLER and b[i].metin != "."
           for i, x in enumerate(b[1:])):
        return s                                    # yazdır "Merhaba" dünya: dünya bir yazı olabilir
    yerler = [_Satir.bitis(x) for x, z in zip(b[1:], b[2:]) if "YAZI" in (x.tur, z.tur)
              and (deger(x) or x.metin == ")") and (deger(z) or z.metin in YERLESIKLER)]
    for i in reversed(yerler):
        s = s[:i] + (("," if s[i:i + 1] == " " else ", ") if m[1] == "yazdır" else " +" if s[i:i + 1] == " " else " + ") + s[i:]
    return s


def _k_ve_virgul(p, s, n):
    """eğer a > 1, b > 1:  →  eğer a > 1 ve b > 1:"""
    from .onarim import _girdilere_bol
    m = re.match(r"(\s*(?:değilse\s+)?eğer\s+)(.+?)(\s*:?)$", s) or re.match(r"(\s*)(.+?)(\s+iken\s*:?)$", s)
    parcalar = _girdilere_bol(m[2]) if m else []
    if len(parcalar) < 2 or any(not re.search(r"[<>=]", _maskele(x)[0]) or re.search(r"\bveya\b", _maskele(x)[0])
                                for x in parcalar):
        return s
    return m[1] + " ve ".join(parcalar) + m[3]


_DEGER = rf"(?:§\d+§|{_SAYI}|{_AD}(?:\.{_AD})*(?:\([^()]*\))?)"
_IKINCI = rf"(?:({_SAYI}|§\d+§)\s*['’]?|({_AD})['’])"
_SOZLE = [(re.compile(rf"(?<=[\w§)])\s+{a}\s+(?=[\w§(-])"), f" {b} ") for a, b in (
    (r"büyük(?:tür)?\s+(?:veya\s+|ya\s+da\s+)?eşit(?:tir)?", ">="),
    (r"küçük(?:tür)?\s+(?:veya\s+|ya\s+da\s+)?eşit(?:tir)?", "<="),
    (r"eşit\s+değil(?:dir)?", "<>"), ("büyüktür", ">"), ("küçüktür", "<"), ("eşittir", "="))]
_SON_SOZ = r"(?:\s+ise)?(?=\s*(?::|$|\bve\b|\bveya\b|\biken\b))"
_SOZLE_SONDA = [(re.compile(rf"({_DEGER})\s+{_IKINCI}\s*{ek}{_SON_SOZ}"), b) for ek, b in (
    (r"[dt][ea]n\s+büyük\s+(?:veya\s+)?eşit(?:se|tir)?", ">="), (r"[dt][ea]n\s+küçük\s+(?:veya\s+)?eşit(?:se|tir)?", "<="),
    (r"[dt][ea]n\s+büyük\s+değil(?:se|dir)?", "<="), (r"[dt][ea]n\s+küçük\s+değil(?:se|dir)?", ">="),
    (r"[dt][ea]n\s+büyük(?:se|tür)?", ">"), (r"[dt][ea]n\s+küçük(?:se|tür)?", "<"),
    (r"[yn]?[eaıiuü]\s+eşit\s+değil(?:se|dir)?", "<>"), (r"[yn]?[eaıiuü]\s+eşit(?:se|tir)?", "="))]


def _k_sozle(p, s, n):
    """eğer yaş büyüktür 18: / eğer yaş 18'den büyükse:  →  eğer yaş > 18:"""
    if not re.match(r"\s*(değilse\s+)?eğer\b", s) and not re.search(r"\biken\s*:?$", s):
        return re.sub(rf"^(\s*{_AD})\s+eşittir\s+(?=\S)", r"\1 = ", s)                    # x eşittir 5
    m, y = _maskele(s)
    m = re.sub(r"\s+ya\s+da\s+", " veya ", m)
    for desen, isaret in _SOZLE:
        m = desen.sub(isaret, m)
    for desen, isaret in _SOZLE_SONDA:
        m = desen.sub(lambda x: f"{x[1]} {isaret} {x[2] or x[3]}", m)
    return _ac(m, y)


_CARPIM_ADI = re.compile(r"(alan|hacim|çarpım|tutar|ücret)", re.I)


def _k_carpma(p, s, n):
    """çevre = 4 boy  →  4 * boy;  alan_ = en boy  →  en * boy (adından belli)"""
    m, y = _maskele(s)
    s = _ac(re.sub(rf"(?<![\w.§])({_SAYI})(?=({_AD})(?![\w(]))",
                   lambda x: f"{x[1]} * " if _sayi_mi(p, x[2]) else x[0], m), y)        # yazdır 2en
    m = re.match(rf"\s*(?:(?:hesapla |sabit )?({_AD})\s*=(?!=)\s*|ver\s+)(.+)$", s)
    if not m or re.search(r'["§,]', m[2]):
        return s
    sag = re.sub(rf"(?<![\w.])({_SAYI})\s*(?=({_AD})(?![\w(]))",
                 lambda x: f"{x[1]} * " if _sayi_mi(p, x[2]) else x[0], m[2])
    if m[1] and _CARPIM_ADI.match(m[1]):
        sag = re.sub(rf"(?<![\w.])({_AD}) (?=({_AD})(?![\w(]))",
                     lambda x: f"{x[1]} * " if _sayi_mi(p, x[1]) and _sayi_mi(p, x[2]) else x[0], sag)
    return s[:m.start(2)] + sag


def _k_ayar_virgul(p, s, n):
    """yazı "a" ile boyut 18 renk mavi  →  ... ile boyut 18, renk mavi"""
    b = _Satir(s).b if s.count('"') % 2 == 0 else []
    ayarlar = AS.PENCERE_AYARLARI if b and b[0].metin == "pencere" else AS.OGELER[b[0].metin][2] \
        if b and b[0].metin in AS.OGELER else {}
    ile = next((i for i, x in enumerate(b) if x.metin == "ile"), len(b))
    for i in range(len(b) - 1, ile + 1, -1):
        once = b[i - 1]
        if b[i].metin not in ayarlar or once.metin == "," or ayarlar.get(once.metin, "bayrak") != "bayrak":
            continue
        if once.metin == "ve":                      # boyut 18 ve renk mavi
            s = s[:_Satir.bitis(b[i - 2])] + "," + s[_Satir.bitis(once):]
        else:
            s = s[:_Satir.bitis(once)] + "," + s[_Satir.bitis(once):]
    return s


def _k_ok(p, s, n):
    """yaş <- 5"""
    return re.sub(r"^(\s*[^\W\d]\w*) ?<- ?(?=\S)", r"\1 = ", s)


def _k_rakamli_ad(p, s, n):
    """1sayı = 5, sonra yazdır 1sayı + 2: ad rakamla başlamaz"""
    adlar_ = {m[1]: m[3] + m[2] for m in re.finditer(r"(?m)^\s*(?:sabit |hesapla )?((\d+)([^\W\d]\w*))\s*=(?!=)", p.kaynak)}
    if len(set(adlar_.values())) < len(adlar_) or any(re.search(rf"(?<![\w.]){y}(?!\w)", p.kaynak) for y in adlar_.values()):
        return s                                    # sayı1 zaten başka bir değer
    for a, yeni in adlar_.items():
        s = _yazi_disi(s, lambda x: re.sub(rf"(?<![\w.]){a}(?!\w)", yeni, x))
    return s


_KALIPLAR = [
    (_k_buyuk_harf, "Sözcük küçük harfle yazıldı", "TYD'nin sözcükleri küçük harfle yazılır."),
    (_k_ok, "<- yerine = yazıldı", "TYD'de bir değer = ile verilir: yaş = 5."),
    (_k_rakamli_ad, "Adın başındaki rakam sona alındı", "Adlar rakamla başlamaz; rakam sonda olabilir: sayı1."),
    (_k_yanlis_kapanis, "Yazının tırnağı düzeltildi", "Bir yazı çift tırnakla başlar, yine çift tırnakla biter; burada "
                                                      "bir ucunda tek tırnak vardı."),
    (_k_son_isaret, "Yazının dışında kalan işaret içeri alındı", "Ünlem, soru işareti ve nokta da yazının parçasıdır; "
                                                               "tırnağın içinde olur."),
    (_k_acik_parantez, "Unutulan ( kondu", "Komuta verilen değerler parantez içinde yazılır; açan parantez eksikti."),
    (_k_yuzde, "Yüzde hesabı yazıldı", "TYD'de % bölümden kalanı bulur. Yüzde 10 almak için 10 ile çarpıp 100'e bölersin: "
                                       "maaş * 10 / 100."),
    (_k_sifir, "O harfi yerine 0 yazıldı", "Sayının içinde sıfır rakamı (0) yerine O harfi vardı; ikisi birbirine çok benzer."),
    (_k_para, "Sayı noktayla yazıldı", "Sayının binlik bölümleri ayrılmaz, kuruşundan önce virgül değil nokta konur: "
                                       "1250.50."),
    (_k_ondalik, "Ondalık sayı noktayla yazıldı", "Ondalık sayılarda virgül değil nokta kullanılır: 1.8."),
    (_k_ayar_virgul, "Ayarların arasına virgül kondu", "Öğenin birkaç ayarı varsa aralarına virgül konur: ile boyut 18, "
                                                     "renk mavi."),
    (_k_ve_virgul, "Virgül yerine ve yazıldı", "İki sorunun ikisi de doğru olsun istiyorsan aralarına ve yazılır."),
    (_k_sozle, "Karşılaştırma işaretle yazıldı", "TYD'de büyüktür >, küçüktür <, eşittir = işaretiyle yazılır."),
    (_k_carpma, "Çarpma işareti kondu", "Matematikte yan yana yazılan çarpma, programda * ile yazılır."),
    (_k_yan_yana, "Değerlerin arasındaki işaret kondu", "Değerler yan yana yazılmaz: yazdır'da aralarına virgül, pencerede "
                                                        "görünen yazıda + konur."),
]


def kaliplar(p, t) -> Iterator[Duzeltme]:
    """Satırdaki tek anlamlı yanlışlar birlikte düzeltilir; satırda başka yanlış da varsa onunla birlikte denenir."""
    n = t.satir - 1
    if n >= len(p.satirlar) or t.kod[3:5] not in ("00", "01", "02"):
        return
    asil, notu = _notu_ayir(p.satirlar[n])
    yeni, adimlar = asil, []
    for f, baslik, aciklama in _KALIPLAR:
        y = f(p, yeni, n)
        if y != yeni:
            adimlar.append((baslik, aciklama))
            yeni = y
    if not adimlar or len(adimlar) == 1 and adimlar[0][0] == _KALIPLAR[0][1] and t.kod == "TYD0201":
        return
    alt = next((s for s in p.satirlar[n + 1:] if _icerikli(s)), "")
    if not yeni.rstrip().endswith(":") and (yeni.split() or [""])[0] in _BLOK_BASI and _girinti(alt) > _girinti(asil):
        yeni = yeni.rstrip() + ":"
    tahmin = "Yan yana duran iki değer çarpılacak diye düşündüm. Toplanacaksa * yerine + yaz." \
        if any(b == "Çarpma işareti kondu" for b, _a in adimlar) and not re.search(r"\d \* ", yeni) else ""
    d = Duzeltme(p.satir_koy(t.satir, yeni + notu), t.satir, " ve ".join(
        [b if i == 0 else kucuk(b[0]) + b[1:] for i, (b, _a) in enumerate(adimlar[-2:])]),
                 " ".join(a for _b, a in adimlar), 0.93, kalip=True, tahmin=tahmin)
    yield d
    q = p.yeni(d.kod)
    if any(x.satir == t.satir and x.kod[3:5] in ("00", "01") for x in q.hatalar):
        t2 = Teshis("TYD0100", t.satir, 1, t.satir, 1, "")
        for e in [*topluca(q, t2), *tek_basina_onar(q, t2)]:
            yield Duzeltme(e.kod, t.satir, d.baslik, d.aciklama + " " + e.aciklama, 0.88, kalip=True, tahmin=tahmin)


_BASKA_DIL_TURU = {"int", "float", "double", "char", "str", "string", "bool", "boolean", "var", "let", "const"}
_TUR_SOZCUGU = _BASKA_DIL_TURU | {"değer", "değişken", "sayı", "tamsayı", "ondalık", "yazı", "metin", "liste", "sözlük",
                                  "mantık"}


def _tek_basina_gecen(p, sozler) -> bool:
    """Son sözcük programda ayrı bir ad olarak da geçiyor, adın bütünü ise başka hiçbir yerde yok."""
    kod = "\n".join(re.sub(r'"([^"]*)"', lambda m: " ".join(re.findall(r"\{[^{}]*\}", m[1])), _notu_ayir(s)[0])
                    for s in p.satirlar)
    butun = r"\s+".join(map(re.escape, sozler))
    kalan, kac = re.subn(rf"(?<![\w.]){butun}(?!\w)", "", kod)
    return kac == 1 and re.search(rf"(?<![\w.]){re.escape(sozler[-1])}(?!\w)", kalan) is not None


def _tur_sozcugu(p, sozler) -> Optional[str]:
    """sayı yaş = 11, int x = 5, değer x = 5: baştaki sözcük adın parçası değil, değerin türü  →  yaş, x"""
    ilk = kucuk(sozler[0])
    if len(sozler) != 2 or ilk not in _TUR_SOZCUGU or not (ilk in _BASKA_DIL_TURU or _tek_basina_gecen(p, sozler)):
        return None
    return sozler[1]


def _son_sozu_ad_mi(p, sozler) -> bool:
    return _tek_basina_gecen(p, sozler) and not p.atamalar(sozler[-1])


def _bosluklu_ad(satir) -> List[str]:
    m = re.match(rf"\s*(?:sabit |hesapla )?({_AD}(?: {_AD}){{1,2}})\s*=(?!=)", satir)
    return m[1].split() if m else []


@kodlar("TYD0100", "TYD0163", "TYD0142", "TYD0202", "TYD0151", "TYD0148")
def _adinda_bosluk(p, t):
    """doğum yılı = 2010  →  doğum_yılı, geçtiği her yerde"""
    m = re.match(rf"\s*(?:sabit |hesapla )?({_AD}(?: {_AD}){{1,2}})\s*=(?!=)", p.satirlar[t.satir - 1])
    sozler = m[1].split() if m else []
    yalin = _tur_sozcugu(p, sozler) if m else None
    if yalin is not None:
        yield _satir_adayi(p, t, p.satirlar[t.satir - 1].replace(m[1], yalin, 1), f"Baştaki {sozler[0]} silindi: {yalin}",
                           f"TYD'de bir ada değer verirken önüne türü yazılmaz; {yalin} = ... yeter.", 0.95, kalip=True)
        return
    if not m or any(x in ANAHTAR or x in SOZCUKLER for x in sozler) or sozler[0] in p.adlar_kumesi \
            or any(mesafe(ascii_katla(kucuk(sozler[0])), k) <= 2 for k in ("sabit", "hesapla", "yazdir")):
        return
    if _son_sozu_ad_mi(p, sozler):
        return                                          # benim yaş = 5 ... yazdır yaş: hangi ad? `olasilik` anlatır
    yeni = "_".join(sozler)
    desen = re.compile(rf"(?<![\w.]){re.escape(m[1])}(?!\w)")
    satirlar = [re.sub(r"\{[^{}]*\}", lambda x: desen.sub(yeni, x[0]), _yazi_disi(s, lambda x: desen.sub(yeni, x)))
                for s in p.satirlar]
    yield Duzeltme("\n".join(satirlar), t.satir, f"Adın içindeki boşluğa _ kondu: {yeni}",
                   "Bir adın içinde boşluk olmaz; sözcükler alt çizgiyle birleştirilir. Adın geçtiği her yer değişti.",
                   0.95, kalip=True)


_TEK_SATIR = re.compile(r"(\s*)((?:eğer|if|değilse eğer|elif|else if)\s[^:]+|değilse|else|dene|olmazsa|[^:]+\s(?:iken|tekrarla|için))"
                        r"\s*:\s*([^\s:].*)$")


@kodlar("TYD0100", "TYD0107", "TYD0108", "TYD0101", "TYD0152")
def _tek_satirda_blok(p, t):
    """eğer x > 3: yazdır "a"  →  yazdır "a" alt satıra, içeri"""
    maske, yazilar = _maskele(p.satirlar[t.satir - 1])
    m = _TEK_SATIR.match(maske)
    if not m or m[2].count("(") != m[2].count(")"):
        return
    bas = re.sub(r"^if\b", "eğer", re.sub(r"^(elif|else if)\b", "değilse eğer", re.sub(r"^else$", "değilse", m[2])))
    bas = bas.replace("==", "=").replace("!=", "<>")
    ic = re.sub(r"^print\s*\((.*)\)$", r"yazdır \1", m[3])
    satirlar = [_ac(f"{m[1]}{bas}:", yazilar), _ac(f"{m[1]}    {ic}", yazilar)]
    yield Duzeltme("\n".join(p.satirlar[:t.satir - 1] + satirlar + p.satirlar[t.satir:]), t.satir,
                   "İki noktadan sonrası alt satıra alındı", "Bloğun içindekiler iki noktanın yanına değil, altındaki satıra "
                   "4 boşluk içeriden yazılır.", 0.95, kalip=True)


def _olayin_icinde(p, n) -> Optional[bool]:
    """Satır pencerenin içinde mi: None (değil), False (ekranda görünen yer), True (tıklanınca gibi bir olayın içi)"""
    g = _girinti(p.satirlar[n])
    for i in range(n - 1, -1, -1):
        s = p.satirlar[i]
        if _icerikli(s) and _girinti(s) < g:
            g, bas = _girinti(s), s.split()[0].rstrip(":")
            if bas in AS.OLAYLAR or re.match(r"\s*(her .+ saniyede|.+ saniye sonra)\s*:?$", s):
                return True
            if bas in ("pencere", "öğe"):
                return False
    return None


@kodlar("TYD0004", "TYD0160", "TYD0501")
def _pencerede_yazdir(p, t):
    """Ekranda görünecek yazı: yazdır mesaj  →  yazı mesaj"""
    from .onarim import _girdilere_bol
    m = re.match(r"(\s*)yazd[ıi]r (.+)$", _notu_ayir(p.satirlar[t.satir - 1])[0])
    if m and _olayin_icinde(p, t.satir - 1) is False and len(_girdilere_bol(m[2])) == 1:
        yield _satir_adayi(p, t, f"{m[1]}yazı {m[2]}", f"yazdır yerine yazı kullanıldı: yazı {m[2][:50]}",
                           "yazdır terminale yazar. Pencerenin içinde bir yazı göstermek için yazı kullanılır.", 0.95,
                           kalip=True)


@kodlar("TYD0202", "TYD0100", "TYD0534", "TYD0151", "TYD0107")
def _icin_aralik(p, t):
    """için i aralık(3):  TürKod dilinde 0, 1, 2 demektir. Başka programda 1'den mi 0'dan mı başlayacağı bilinemez."""
    from .onarim import _girdilere_bol
    m = _ICIN_ARALIK.match(p.satirlar[t.satir - 1])
    if not m:
        return
    a = _girdilere_bol(m[3])
    g, alt = len(m[1]), []
    for s in p.satirlar[t.satir:]:
        if _icerikli(s) and _girinti(s) <= g:
            break
        alt.append(s)
    if len(a) == 1 and not re.search(rf"(?<!\w){re.escape(m[2])}(?!\w)", "\n".join(alt)):
        yeni = f"{a[0]} kez tekrarla:"
    elif _TURKOD_IZI.search(p.kaynak) and len(a) in (1, 2) and a[-1].isdigit():
        yeni = f"aralık({a[0] if len(a) == 2 else 0}, {int(a[-1]) - 1}) içindeki her {m[2]} için:"
    else:
        return
    yield _satir_adayi(p, t, m[1] + yeni, f"Döngü şöyle yazıldı: {yeni}",
                       "TYD'de döngü \"aralık(1, 3) içindeki her i için:\" diye yazılır; ilk ve son sayı da içindedir.", 0.92)


_ICIN_ARALIK = re.compile(rf"(\s*)(?:için|her)\s+({_AD})\s+(?:için\s+|içinde\s+)?aralık\s*\((.+)\)\s*(?:içinde|içindeki)?\s*:?\s*$")
_TURKOD_IZI = re.compile(r"(?m)^\s*(fonksiyon|döndür|yoksa|sınıf)\b|^\s*yazdır\(.*\)\s*$")


@kodlar("TYD0203")
def _komutsuz_ver(p, t):
    """Hiç komut yokken ver x * 2  →  yazdır x * 2"""
    m = re.match(r"(\s*)ver (.+)$", p.satirlar[t.satir - 1])
    if m and not re.search(r"(?m)^\s*(komut|fonksiyon|def|tür|function)\b", p.kaynak):
        yield _satir_adayi(p, t, f"{m[1]}yazdır {m[2]}", f"ver yerine yazdır yazıldı: yazdır {m[2][:50]}",
                           "ver yalnızca bir komutun içinde, sonucu dışarı vermek için kullanılır. Sonucu ekranda "
                           "göstermek için yazdır yazılır.", 0.9)


def yeri_dogru(p, n) -> bool:
    """Satır üstündeki bir satırla aynı hizada ve arada açık kalmış blok yok: yeri doğru, içeri alınmaz."""
    g, arada = _girinti(p.satirlar[n]), False
    alt = next((s for s in p.satirlar[n + 1:] if _icerikli(s)), "")
    if _girinti(alt) == g and re.match(r"\s*(değilse|olmazsa)\b", alt):
        return False                            # girintisi unutulan iki satır: altındaki değilse boşta kalmış
    if re.match(r"\s*(ver|dur|sonraki)\b", p.satirlar[n]):
        return False                            # yalnızca komutun ya da döngünün içinde olur
    for i in range(n - 1, -1, -1):
        s = p.satirlar[i]
        if not _icerikli(s) or _girinti(s) > g:
            arada = arada or _icerikli(s)
            continue
        return _girinti(s) == g and (arada or not (
            _notu_ayir(s)[0].rstrip().endswith(":") or kucuk(s.split()[0].rstrip(":")) in _BLOK_BASI
            or re.search(r"\b(iken|tekrarla|için)\s*$", _notu_ayir(s)[0])))
    return False


# Python'un tek satırlık kısaltmaları: [x for x in l], lambda x: x + 1, "a" if x > 3 else "b"
_KISALTMA = re.compile(r"\[[^\[\]]*\bfor\b[^\[\]]*\bin\b|\blambda\b|\S\s+if\b.+\belse\b")


def _ic_tirnak(satir) -> List[str]:
    """"Ali "merhaba" dedi"  →  ["merhaba"]: iki yazının arasında tırnağa bitişik duran sözcükler"""
    m = re.match(r'\s*yazdır "[^"]*"([^"\s][^"]*[^"\s]|\w)"[^"]*"\s*$', satir)
    return re.findall(_AD, m[1]) if m and not re.search(r"[+,()]", m[1]) else []


def _cogul_virgul(satir):
    """notlar = 85,90: ondalık sayı mı, iki sayılık bir liste mi?"""
    return re.match(rf"\s*(\w+l[ae]r[ıi]?)\s*=\s*({_SAYI}),({_SAYI})\s*$", _notu_ayir(satir)[0])


# 6 : 2 bölme de olabilir, ekranda görünecek yazı da; 10:30 ise saattir
_IKI_NOKTA_ARASI = re.compile(rf"(?<![\w.:])(?!\d{{1,2}}:\d\d(?!\w))({_SAYI})\s*:\s*({_SAYI})(?![\w.:])")


def zararli(p, d) -> bool:
    """Denetçi kabul etse de yazarın istediğini bozan aday: yeri doğru satırı içeri almak, değerin adını yazıya katmak"""
    yeni = d.kod.split("\n")
    if len(yeni) != len(p.satirlar):
        return False
    fark = [i for i, (a, b) in enumerate(zip(p.satirlar, yeni)) if a != b]
    if len(fark) != 1:
        return False
    n = fark[0]
    eski, yeni = p.satirlar[n], yeni[n]
    if eski.strip() == yeni.strip():
        alt = next((s for s in p.satirlar[n + 1:] if _icerikli(s)), "")
        return _girinti(yeni) > _girinti(eski) and yeri_dogru(p, n) and (
            _girinti(eski) >= _girinti(alt) or eski.rstrip().endswith(":"))
    if _KISALTMA.search(_maskele(eski)[0]):
        return True
    sozler = _bosluklu_ad(eski)
    if sozler and yeni.split("=")[0].split()[-1:] == ["_".join(sozler)] and _son_sozu_ad_mi(p, sozler):
        return True
    if "[" in eski and "[" not in yeni and _bir_artir(eski, p.kaynak) != eski:                 # l[0] ... l[2]  →  l.öğe(2)
        return True
    if _IKI_NOKTA_ARASI.search(_maskele(eski)[0]) and yeni.count('"') > eski.count('"'):       # 6 : 2  →  "6 : 2"
        return True
    if any(ad not in re.findall(r"\.(\w+)", eski) and any(ad in v and v[ad][0] for v in YONTEMLER.values())
           and not any(k.ad == ad for tur in p.hepsi("TurTanim") for k in tur.alanlar + tur.komutlar)
           for ad in re.findall(r"\.(\w+)(?!\w|\s*\()", _maskele(yeni)[0])):                 # s.ad  →  s.al
        return True
    if eski.count('"') > 3 and yeni != eski and re.sub(r"[,\s]", "", yeni) == re.sub(r"[,\s]", "", eski) \
            and set(_ic_tirnak(eski)) - _taninan(p, n) - set(YERLESIKLER):       # "Ali "merhaba" dedi"  →  "Ali ",merhaba,...
        return True
    if '"' in eski:
        return False
    if _cogul_virgul(eski):
        return True
    if re.match(rf"\s*{_AD}\s*=", eski) and re.search(r'"(?=[^"]*\d)[\d\W]+"$', yeni):       # x = 3!  →  x = "3!"
        return True
    if '""' in yeni and "'" in eski and "''" not in eski:        # 'Ali'nin evi'  →  "Ali",nin,evi,""
        return True
    icleri = [re.sub(r"\{[^{}]*\}", "", x).strip() for x in re.findall(r'"([^"]*)"', yeni)]
    return any(" " in x and set(re.findall(_AD, x)) & degerler(p) for x in icleri)


def degerler(p) -> set:
    return {a for a in p.bilgi.program_degerleri if p.atamalar(a)}


def girinti_adayi(p, d) -> Optional[str]:
    """Yalnızca t. satırı içeri alan aday: altındaki satır da bloğun içinde olabilir mi? (o satırın metni)"""
    yeni = d.kod.split("\n")
    if len(yeni) != len(p.satirlar):
        return None
    fark = [i for i, (a, b) in enumerate(zip(p.satirlar, yeni)) if a != b]
    if len(fark) != 1 or p.satirlar[fark[0]].strip() != yeni[fark[0]].strip():
        return None
    n = fark[0]
    alt = next((s for s in p.satirlar[n + 1:n + 2] if _icerikli(s)), "")
    m = next((re.match(r"\s*komut (\w+)", s) for s in reversed(p.satirlar[:n]) if _icerikli(s)), None)
    if d.kesin or re.match(r"\s*ver\b", yeni[n]) or re.match(r"\s*(değilse|olmazsa)\b", alt) \
            or m and re.search(rf"(?<!\w){re.escape(m[1])}\(", alt):       # selam("Ece"): komutun kendisi çağrılıyor
        return None
    return alt if alt and _girinti(yeni[n]) > _girinti(p.satirlar[n]) == _girinti(alt) else None


# ------------------------------------------------------------------ süslü ayraçlı program (JavaScript, C ...)
_JS_SATIR = re.compile(r"(?m)^\s*((let|const|var)\s+\w+\s*=|console\.log\s*\(|function\s+\w+\s*\()")


def _js_yazi(m, js) -> str:
    """'a', "a" ve `Merhaba ${ad}`  →  "a", "Merhaba {ad}"; JavaScript'te "{x}" düz yazıdır"""
    ic = m[1:-1]
    if m[0] == "`":
        parcalar = re.split(r"\$\{([^{}]*)\}", ic)
        return '"' + "".join("{" + _js_ifade(x) + "}" if i % 2 else re.sub(r"[{}]", r"\g<0>\g<0>", x)
                             for i, x in enumerate(parcalar)) + '"'
    if m[0] == "'" and '"' in ic:
        return m
    return '"' + (re.sub(r"[{}]", r"\g<0>\g<0>", ic) if js else ic) + '"'


def _js_parcala(kod):
    """[[derinlik, metin, not, blok mu, satırın girintisi]]; ayraçlar uyuşmuyorsa None. Yazılar §0§ ile maskelenir."""
    deyimler, yazilar, derin, js = [], [], 0, _JS_SATIR.search(kod) is not None
    kod = re.sub(r"(?ms)^[ \t]*/\*.*?\*/[ \t]*$", lambda m: "\n".join(                   # /* birkaç satırlık not */
        "// " + re.sub(r"^\s*/?\*+|\*+/\s*$", "", x).strip() for x in m[0].split("\n")), kod)
    for satir in kod.split("\n"):
        def al(m):
            yazilar.append(_js_yazi(m[0], js))
            return f"§{len(yazilar) - 1}§"
        s = re.sub(r""""[^"]*"|'[^']*'|`[^`"]*`""", al, satir)
        m = re.search(r"//|(?<!\S)--(?=\s|$)", s)
        notu = _ac(s[m.end():], yazilar).strip() if m else None
        s = s[:m.start()] if m else s
        if re.search(r"`|/\*|\?", s):
            return None                             # birkaç satırlık yazı, satır içi not, x > 3 ? "a" : "b"
        once, parantez, parca, sozluk, g = len(deyimler), 0, "", 0, _girinti(satir)
        for c in s + "\n":
            if c == "{" and (sozluk or parantez or re.search(r"[=(,\[]\s*$|\breturn\s*$", parca)):
                sozluk += 1
            elif c == "}" and sozluk:
                sozluk -= 1
            elif c == "{":
                parca = parca.rstrip().rstrip(":")                  # eğer x > 3: {
                if parca.strip() or not deyimler or deyimler[-1][3] or deyimler[-1][2] is not None:
                    deyimler.append([derin, parca.strip(), None, True, g])
                else:                               # if (x > 3) altındaki satırda tek başına {
                    deyimler[-1][3] = True
                derin, parca = derin + 1, ""
                continue
            elif c in "}\n" or c == ";" and not parantez:
                if parca.strip():
                    deyimler.append([derin, parca.strip(), None, False, g])
                parca = ""
                if c == "}":
                    derin -= 1
                    if derin < 0:
                        return None
                continue
            parantez += {"(": 1, "[": 1, ")": -1, "]": -1}.get(c, 0)
            parca += c
        if sozluk or parantez:
            return None                             # birkaç satıra yayılmış çağrı: karşılığı bir satırda yok
        if notu is not None:
            if len(deyimler) > once:
                deyimler[-1][2] = notu
            else:
                deyimler.append([derin, "", notu, False, g])
        elif not satir.strip():
            deyimler.append([derin, "", None, False, g])
    return (deyimler, yazilar) if derin == 0 else None


def _js_ifade(x) -> str:
    x = re.sub(r"[!=]==?", lambda m: "=" if m[0][0] == "=" else "<>", x)
    x = re.sub(r"\s*&&\s*", " ve ", re.sub(r"\s*\|\|\s*", " veya ", x))
    x = re.sub(r"!(?=[\w(§])", "değil ", x)
    for a, b in (("true", "doğru"), ("false", "yanlış"), ("null", "yok"), ("undefined", "yok")):
        x = re.sub(rf"(?<![\w.]){a}\b", b, x)
    for a, b in (("parseInt", "sayıya"), ("parseFloat", "sayıya"), ("Number", "sayıya"), ("prompt", "girdi"),
                 ("String", "yazıya")):
        x = re.sub(rf"(?<![\w.]){a}\s*\(", f"{b}(", x)
    x = re.sub(r"([\w.]+)\.length\b", r"uzunluk(\1)", x.replace(".push(", ".ekle("))
    return re.sub(r"(?<![\w)\]])\[([^\[\]]*)\]", r"liste(\1)", x).strip()


def _js_icteki(x) -> str:
    """(a > 3)  →  a > 3 (parantez bütününü sarıyorsa)"""
    x = x.strip()
    derin = 0
    for i, c in enumerate(x):
        derin += {"(": 1, ")": -1}.get(c, 0)
        if derin == 0 and i < len(x) - 1:
            return x
    return x[1:-1].strip() if x.startswith("(") and x.endswith(")") else x


def _js_blok(s) -> Optional[str]:
    """Süslü ayraçtan önceki bölümün TYD'deki blok başı"""
    m = re.match(r"(else\s+if|elif|değilse\s+eğer|if|eğer|while)\b\s*(.+)$", s)
    if m:
        k = _js_ifade(_js_icteki(m[2]))
        return f"{k} iken:" if m[1] == "while" else f"{'eğer' if m[1] in ('if', 'eğer') else 'değilse eğer'} {k}:"
    if re.match(r"(else|değilse|yoksa)$", s):
        return "değilse:"
    if re.match(r"(try|dene)$", s):
        return "dene:"
    if re.match(r"(catch\b.*|olmazsa)$", s):
        return "olmazsa:"
    m = re.match(rf"(?:function|fonksiyon|komut)\s+({_AD}\s*\([^()]*\))$", s)
    if m:
        return f"komut {m[1]}:"
    m = re.match(rf"for\s*\(\s*(?:let|const|var)\s+({_AD})\s+of\s+(.+)\)$", s)
    if m:
        return f"{_js_ifade(m[2])} içindeki her {m[1]} için:"
    m = re.match(rf"for\s*\(\s*(?:(?:let|var|int)\s+)?({_AD})\s*=\s*([^;]+);\s*\1\s*(<=?|>=?)\s*([^;]+);"
                 rf"\s*(?:\1(\+\+|--)|(\+\+|--)\1|\1\s*([+-])=\s*(\d+))\s*\)$", s)
    if m:
        artan, son = (m[5] or m[6] or m[7])[0] == "+", _js_ifade(m[4])
        adim = f", adım: {'' if artan else '-'}{m[8] or 1}" if not artan or m[8] else ""
        if artan != (m[3][0] == "<"):
            return None
        if len(m[3]) == 1:
            fark = -1 if artan else 1
            son = str(int(son) + fark) if son.isdigit() else f"{son} {'-' if artan else '+'} 1"
        return f"aralık({_js_ifade(m[2])}, {son}{adim}) içindeki her {m[1]} için:"
    if s.split()[0] in _BLOK_BASI + tuple(AS.OLAYLAR) or re.search(r"\b(iken|tekrarla|için)$", s):
        return s + ":"
    return None


def _js_sayac_oynuyor(deyimler, i) -> bool:
    """for döngüsünün sayacı ya da sınırı içeride değişiyor, ya da sayaç döngüden sonra da kullanılıyor: aralık(...) aynı
    işi yapmaz"""
    derin, s = deyimler[i][:2]
    m = re.match(rf"for\s*\(\s*((?:let|var|int)\s+)?({_AD})\s*=[^;]*;([^;]*);", s)
    if not m:
        return False
    son = next((j for j in range(i + 1, len(deyimler)) if deyimler[j][1] and deyimler[j][0] <= derin), len(deyimler))
    for ad in set(re.findall(_AD, m[3])):
        desen = re.compile(rf"(?<![\w.]){ad}\s*(=(?!=)|\+\+|--|[-+*/]=|\.(push|pop|shift|unshift|splice)\b)|(\+\+|--)\s*{ad}\b")
        if any(desen.search(x[1]) for x in deyimler[i + 1:son]):
            return True
    for x in deyimler[son:] if not (m[1] or "").startswith(("let", "int")) else ():
        if re.search(rf"(?<![\w.]){m[2]}(?!\w)", x[1]):
            return not re.match(rf"for\s*\(\s*(?:\w+\s+)?{m[2]}\s*=|(?:let|var|const|int)?\s*{m[2]}\s*=(?!=)", x[1])
    return False


def _js_deyim(s) -> Optional[str]:
    s = re.sub(rf"^(?:let|const|var|int|float|double|string|String|bool)\s+(?={_AD}\s*=)", "", s)
    m = re.match(rf"({_AD}(?:\.{_AD})*)\s*(\+\+|--)$", s)
    if m:
        return f"{m[1]} = {m[1]} {m[2][0]} 1"
    m = re.match(rf"({_AD}(?:\.{_AD})*)\s*([-+*/])=\s*(.+)$", s)
    if m:
        v = _js_ifade(m[3])
        return f"{m[1]} = {m[1]} {m[2]} " + (v if m[2] == "+" or re.fullmatch(r"[\w.§]+(\([^()]*\))?", v) else f"({v})")
    m = re.match(r"(?:console\.log|alert|print|yazdır)\s*\((.*)\)$", s)
    if m:
        return f"yazdır {_js_ifade(m[1])}" if m[1].strip() else 'yazdır ""'
    m = re.match(r"return\b\s*(.*)$", s)
    if m:
        return f"ver {_js_ifade(m[1])}".rstrip()
    if s in ("break", "continue"):
        return {"break": "dur", "continue": "sonraki"}[s]
    if re.match(r"(let|const|var|case|default|switch|new|class|import|export|do|printf|cout|System)\b|.*=>", s):
        return None
    return _js_ifade(s)


def suslu_satir(kod) -> int:
    """{ ile açılan ilk bloğun satırı; süslü ayraçlı blok yoksa 0."""
    for n, satir in enumerate(kod.split("\n"), 1):
        s = re.split(r"//|(?<!\S)--(?=\s|$)", re.sub(r""""[^"]*"|'[^']*'""", "§", satir))[0].rstrip()
        if s.endswith("{") and '"' not in s and not re.search(r"[=(,\[{]\s*\{$|^\s*[\w§]+\s*:\s*\{$", s) \
                or re.search(r"\b(if|eğer|else|değilse|while|for|iken)\b.*\{.*\}\s*$|=>\s*\{", s):
            return n
    return 0


def js_satiri(kod) -> int:
    """console.log(...) ya da function ile yazılmış ilk satır; yoksa 0."""
    m = re.search(r"(?m)^\s*(console\.log\s*\(|function\s+\w+\s*\()", kod)
    return kod.count("\n", 0, m.start(1)) + 1 if m else 0


def susludan(p: Program) -> Optional[Duzeltme]:
    """Blokları { } ile yazılmış programın tamamı TYD'ye çevrilir; tek bir satırın karşılığı yoksa hiç dokunulmaz."""
    ilk = suslu_satir(p.kod) or (p.kod.count("\n", 0, m.start(1)) + 1 if (m := _JS_SATIR.search(p.kod)) else 0) \
        or next((n for n, x in enumerate(p.satirlar, 1)                     # a = 5; b = 6
                 if re.match(r"[^();]+(\([^();]*\))*[^();]*;\s*[^\s;]", _maskele(_notu_ayir(x)[0])[0])), 0)
    parcalar = _js_parcala(p.kod) if ilk else None
    if parcalar is None:
        return None
    deyimler, yazilar = parcalar
    satirlar = []
    suslu = any(d[3] for d in deyimler)
    for i, (derin, s, notu, blok, g) in enumerate(deyimler):
        if suslu and s.endswith(":") and not blok:
            return None                             # hem : hem { ile yazılmış bloklar
        if blok and s and (_js_sayac_oynuyor(deyimler, i) or next(
                (x[0] for x in deyimler[i + 1:] if x[1] or x[3]), 0) <= derin):
            return None                             # içi boş blok: altındaki satır onun içine girmesin
        yeni = "" if not s and not blok else _js_blok(s) if blok and s else None if blok else _js_deyim(s)
        if yeni is None:
            return None
        if re.search(r"[\[\]{}]", yeni):               # l[0], {a: 1}
            yeni = _koseli_cevir(_ac(yeni, yazilar), p.kaynak, "\n".join(satirlar)) or yeni
        if notu is not None:
            yeni = f"{yeni} -- {notu}".strip()
        satirlar.append(" " * (4 * derin if suslu else g) + _ac(yeni, yazilar) if yeni else "")
    if p.kod.endswith("\n") and satirlar and satirlar[-1]:
        satirlar.append("")
    return Duzeltme("\n".join(satirlar), ilk, "Başka dilin yazımı TYD'ye çevrildi", "let, console.log ve satır "
                    "sonundaki ; başka dillerindir. TYD'de değer x = 5 diye verilir, ekrana yazdır ile yazılır ve her iş ayrı "
                    "satırdadır." if not suslu else
                    "Bu program başka bir dil gibi, { ve } ile yazılmıştı. TYD'de blok başlatan satır : ile biter, içindeki "
                    "satırlar 4 boşluk içeriden yazılır; bloğu kapatan bir işaret yoktur.", 0.9)


SUSLU_ILETI = "Bu program { ve } ile yazılmış; TYD'de bloklar süslü ayraçla yazılmaz."
JS_ILETI = "Bu satır başka bir dille (JavaScript) yazılmış; TYD onu tanımaz."
JS_ONERI = ("Koduna dokunmadım; bütün satırların TYD'deki karşılığını bulamadım. Değer vermek için x = 5, ekrana yazmak için "
            "yazdır \"a\", x yaz; satırın sonundaki ; işaretini sil.")
SUSLU_ONERI = ("Koduna dokunmadım; bir yerinin TYD'deki karşılığından emin olamadım. { yerine satırın sonuna : koy, içindeki "
               "satırları 4 boşluk içeri al, } işaretini sil. Örneğin: eğer x > 3: altına, 4 boşluk içeriden: yazdır \"a\"")


# ------------------------------------------------------------------ komuta verilen değerler
def _istenenler(p, c) -> List[Tuple[str, Dugum]]:
    """Çağrıdaki değerler ve komutun (ya da türün) onlar için yazdığı tür: [("sayı", düğüm)]"""
    h, tanim = c.hedef, None
    if h.tur == "Ad" and not p.atamalar(h.ad):
        tanim = p.bilgi.islevler.get(h.ad) or p.bilgi.turler.get(h.ad)
    elif h.tur == "Uye":
        tip = p.tip(h.nesne)
        olan = [k for t in p.hepsi("TurTanim") if tip in (t.ad, "herhangi") for k in t.komutlar if k.ad == h.ad]
        if len(olan) == 1 and not (tip == "herhangi" and any(h.ad in v for v in YONTEMLER.values())):
            tanim = olan[0]
    if tanim is None:
        return []
    girdiler = tanim.alanlar if tanim.tur == "TurTanim" else tanim.girdiler
    adli = {ad.metin if hasattr(ad, "metin") else ad: v for ad, v in c.adli or []}
    return [(g.tip or "", v) for g, v in zip(girdiler, c.argumanlar)] \
        + [(g.tip or "", adli[g.ad]) for g in girdiler if g.ad in adli]


def _eksi_eksi(p):
    """x--  →  x = x - 1: iki çizgi TYD'de not başlatır, satır hiçbir şey yapmaz"""
    for n, satir in enumerate(p.satirlar, 1):
        m = re.match(rf"(\s*)({_AD})--\s*$", satir)
        if m and _sayi_mi(p, m[2]):
            yeni = f"{m[2]} = {m[2]} - 1"
            yield Duzeltme(p.satir_koy(n, m[1] + yeni), n, f"Bir azaltma yazıldı: {yeni}",
                           "TYD'de -- işareti not başlatır; bu satır değeri değiştirmiyordu.", 0.95)


def _verilen_degerler(p, satir=None):
    """kdv("100") → kdv(100);  kimlik(9, "Ece") → kimlik("Ece", 9): komut hangi türü istediğini yazmış"""
    for c in p.hepsi("Cagri"):
        if satir is not None and c.ilk().satir != satir:
            continue
        ikili = [(tur, v, p.tip(_yalin(v))) for tur, v in _istenenler(p, c)]
        ters = [(tur, v, tip) for tur, v, tip in ikili if {tur, tip} == {"sayı", "yazı"}]
        if not ters:
            continue
        ad = c.hedef.ad
        if len(ters) == 2 and ters[0][0] != ters[1][0] and not any(_sayisal(_yalin(v)) for _t, v, _tip in ters):
            (_t, a, _), (_t, b, _) = ters
            yield Duzeltme(p.degistir((a, p.metin(b)), (b, p.metin(a))), c.ilk().satir,
                           f"{ad} komutuna verilenlerin yeri değişti",
                           f"\"{ad}\" önce {ters[0][0]}, sonra {ters[1][0]} istiyor; ikisi ters sırada verilmişti.", 0.93)
            continue
        for tur, v, _tip in ters:
            v = _yalin(v)
            if tur == "sayı" and (v.tur in ("Ad", "Cagri") or _sayisal(v)):
                yield from sayi_yap(p, v, satir=c.ilk().satir)


def tirnakli_degerler(p, mantik=False) -> List[Duzeltme]:
    """Tırnaktan çıkarılınca program sürebilir mi diye denenecek değerler: önce tek tek, sonra listesiyle birlikte."""
    if mantik:
        return [Duzeltme(p.degistir((d, d.deger)), d.ilk().satir, f"{d.deger} tırnaktan çıkarıldı",
                         "doğru ve yanlış, tırnaksız yazılınca evet-hayır değeridir; tırnak içinde yalnızca bir yazıdır.",
                         0.9) for d in p.hepsi("Yazi") if d.deger in ("doğru", "yanlış")]

    def oneri(dd):
        return Duzeltme(p.degistir(*[(d, _sayi(d)) for d in dd]), dd[0].ilk().satir,
                        f"{', '.join(p.metin(d) for d in dd)[:60]} tırnaktan çıkarıldı", TIRNAK_ACIKLAMA, 0.9)
    tekler = [d for d in p.hepsi("Yazi") if _sayisal(d)]
    gruplar = [[x for x in map(_yalin, c.argumanlar) if _sayisal(x)] for c in p.hepsi("Cagri")]
    return [oneri([d]) for d in tekler] + [oneri(g) for g in gruplar if len(g) > 1]


def deger_yerinde(p, d) -> bool:
    """yazdır x, x + 1, eğer x: değerinin kullanıldığı yer (komutun kendisi olarak verilmesi değil)"""
    b = p.baba(d)
    while b is not None and b.tur == "Paren":
        d, b = b, p.baba(b)
    return b is not None and (b.tur in ("Yazdir", "Ikili", "Tekli", "Bicimli") or b.tur == "Iken" and b.kosul is d
                              or b.tur == "Eger" and any(kosul is d for kosul, _govde in b.kollar))


def _komut_mu_soruluyor(p, d) -> bool:
    """eğer seçilen = selam: cevabı değil, hangi komut olduğu soruluyor olabilir"""
    b = p.baba(d)
    return b is not None and b.tur == "Ikili" and b.op in ("=", "<>") \
        and p.tip(_yalin(b.sag if b.sol is d else b.sol)) in ("işlev", "herhangi")


def _parantezsiz_komut(p, satir=None):
    """yazdır t.alan  →  yazdır t.alan()"""
    def olur(girdiler):
        return all(g.varsayilan is not None for g in girdiler)
    for d in p.hepsi("Uye", "Ad"):
        if satir is not None and d.ilk().satir != satir or not deger_yerinde(p, d) or _komut_mu_soruluyor(p, d):
            continue
        if d.tur == "Ad":
            k = p.bilgi.islevler.get(d.ad)
            komut = k is not None and not p.atamalar(d.ad) and d.ad not in p.bilgi.program_degerleri and olur(k.girdiler)
        else:
            tip = p.tip(d.nesne)
            y = YONTEMLER.get(tip, {}).get(d.ad)
            komut = y is not None and y[0] == 0 and y[2] != "yok" or any(
                k.ad == d.ad and olur(k.girdiler) for t in p.hepsi("TurTanim") if t.ad == tip for k in t.komutlar)
        if komut:
            m = p.metin(d)
            yield Duzeltme(p.degistir((d, m + "()")), d.ilk().satir, f"Parantez eklendi: {m}()",
                           "Bu bir komut; cevabını almak için adının sonuna parantez konur.", 0.95)


def _komutdeger_yerinde(p, satir=None):
    """toplm = toplm + s ... yazdır toplam: hazır komutun adı, hiç okunmayan değerin adı sanılmış"""
    for d in p.hepsi("Ad"):
        if satir is not None and d.ilk().satir != satir or d.ad not in YERLESIKLER or p.atamalar(d.ad) \
                or not deger_yerinde(p, d):
            continue
        okunmayan = [a for a in sorted(degerler(p)) if all(any(
            x.tur == "Atama" and x.hedef.tur == "Ad" and x.hedef.ad == a for x in p.atalar(y)) for y in p.adlar(a))]
        es = benzer(d.ad, okunmayan)
        if es is not None:
            yield Duzeltme(p.degistir((d, es[1])), d.ilk().satir, f"Ad düzeltildi: {d.ad} → {es[1]}",
                           f"\"{d.ad}\" hazır bir komutun adı; senin değerinin adı \"{es[1]}\" ve başka hiçbir yerde "
                           "kullanılmıyordu.", 0.9)


def _olmayan_alan(p, satir=None):
    """döngüdeki o nesnesi için o.adı: hiçbir türde yok, kendi türündeki ad'a benziyor"""
    kendi = {a.ad for t in p.hepsi("TurTanim") for a in t.alanlar + t.komutlar}
    if not kendi or any(d.python is not None for d in p.hepsi("KullanAlan")) or p.hepsi("Kullan"):
        return
    hepsi = {y for v in YONTEMLER.values() for y in v} | {y for v in ALAN_TURLERI.values() for y in v} | kendi
    for u in p.hepsi("Uye"):
        if satir is not None and u.ad_b.satir != satir or u.ad in hepsi or p.tip(u.nesne) not in {"herhangi"} | {
                t.ad for t in p.hepsi("TurTanim")} or any(x.tur == "Dene" for x in p.atalar(u)):
            continue
        es = (benzer(u.ad, kendi) or (0, None))[1] or tek_harf(u.ad, kendi)
        if es is not None:
            y = p.yer(u.ad_b.satir, u.ad_b.sutun)
            yield Duzeltme(p.yama([(y, y + len(u.ad), es)]), u.ad_b.satir, f"{u.ad} yerine {es} yazıldı",
                           f"Türünde \"{u.ad}\" diye bir şey yok, \"{es}\" var. Program bu satıra gelince dururdu.", 0.92)


def _toplanan_giris(p):
    """sonuç = 0 ... düğmede sonuç = a + b (giriş a, giriş b): sayı bekleyen yere iki yazı yan yana konuyor"""
    for a in p.hepsi("Atama"):
        v = _yalin(a.deger)
        if a.hedef.tur != "Ad" or v.tur != "Ikili" or v.op != "+":
            continue
        obur = [x for x in p.atamalar(a.hedef.ad) if x is not a]
        yanlar = [_yalin(v.sol), _yalin(v.sag)]
        if obur and all(p.tip(_yalin(x.deger)) == "sayı" for x in obur) and all(
                y.tur == "Ad" and _giris_mi(p, y.ad) and all(_yalin(x.deger).tur == "Yazi" for x in p.atamalar(y.ad))
                for y in yanlar):
            yield Duzeltme(p.degistir(*[(y, f"sayıya({y.ad})") for y in yanlar]), a.ilk().satir, "Girilenler sayıya çevrildi",
                           f"\"\" ile başlayan bir yazı kutusuna yazılan hep yazıdır. Çevrilmezse 3 + 5 yerine yazılar yan yana konur: 35. "
                           f"\"{a.hedef.ad}\" başta sayı olduğu için toplam istediğini anladım.", 0.92)


_KESIN_SESSIZLER = (_verilen_degerler, _parantezsiz_komut, _komutdeger_yerinde, _olmayan_alan)


def satirin_sessizleri(p, t) -> Iterator[Duzeltme]:
    """Sessiz yanlışlardan bu satırdakiler: denetçi aynı yeri yanlış diye gösterdiyse de çözüm budur."""
    if t.kod[3:5] in ("00", "01") or p.sozdizimi:
        return
    for f in _KESIN_SESSIZLER:
        try:
            yield from f(p, t.satir)
        except (IndexError, AttributeError, ValueError, KeyError, TypeError):
            if SIKI:
                raise


# ------------------------------------------------------------------ düzeltilmeyenler: ne yapılmalı?
_BLOK_BASI = ("eğer", "değilse", "komut", "tür", "pencere", "düğme", "satır", "sütun", "dene", "olmazsa", "tıklanınca",
              "değişince", "öğe")
_SATIR_BASI = _BLOK_BASI + ("yazdır", "ver", "kullan", "sabit", "hesapla", "yazı", "giriş")
_ONARIM_ACIKLAMA = ("Bu satırdaki bir sözcük yanlış ya da bitişik yazılmıştı (komutkare yerine komut kare gibi) ya da küçük "
                    "bir işaret eksikti.")
_ANLAT = {
    "TYD0104": "Açılan her ( için bir ) gerekir. Hesapta parantezin yeri sonucu değiştirir: (2 + 3) * 4 = 20, "
               "(2 + 3 * 4) = 14. Hangisini istiyorsan oraya ) koy.",
    "TYD0108": "Alt satıra 4 boşluk içeriden, burada ne yapılacağını yaz. Örneğin: yazdır \"merhaba\"",
    "TYD0119": "Yanlış çıkabilecek satırların üstüne \"dene:\" yaz ve onları 4 boşluk içeri al; olmazsa: ondan sonra gelir.",
    "TYD0201": "Üç olasılık var: adı yanlış yazdın (yukarıdaki satırlarda nasıl yazdığına bak); ona daha önce değer "
               "vermedin ({ad} = 5 gibi); ya da bu bir yazıydı, o zaman çift tırnağa al: \"{ad}\".",
    "TYD0203": "ver, komutun sonucunu dışarı verir. Komutun içinde değilsen sonucu göstermek için yazdır kullan; komutun "
               "içinde olacaksa satırı 4 boşluk içeri al.",
    "TYD0205": "İki ayrı şeyin adı aynı; hangisini istediğini bilemem. Birine başka bir ad ver ve "
               "onu kullanan satırları da değiştir.",
    "TYD0208": "dur döngüyü bitirir, sonraki bir sonraki tura geçer; ikisi de döngünün içinde olur. Döngünün "
               "içindeyse satırı içeri al. Programı bitirmek istiyorsan bir şey yazman gerekmez, son satırda kendi biter.",
    "TYD0301": "Bu iki değerle bu hesap yapılamaz. Listenin öğelerini tek tek almak için l.öğe(1), toplamı için "
               "toplam(l), kaç öğe olduğunu öğrenmek için uzunluk(l) kullan. Yazıyı sayıya sayıya(...) çevirir.",
    "TYD0303": "Komutun tanımındaki parantezin içine bak: orada kaç ad varsa çağırırken o kadar değer yazılır, "
               "aralarına virgül konur.",
    "TYD0304": "Komutun başındaki -> işaretinden sonra ne verileceği yazılı. Ya ver satırını ona göre değiştir ya da "
               "-> bölümünü sil.",
    "TYD0312": "Komutun tanımındaki parantezin içine bak; varsayılan değeri (= ile) olmayan her girdi verilmelidir.",
    "TYD0401": "hesapla ile yapılan değer başka değerlerden kendiliğinden hesaplanır. Elle değiştireceksen baştaki "
               "\"hesapla\" sözcüğünü sil; hesaplanmasını istiyorsan bu satırı sil ve hesapta kullanılan değeri değiştir.",
    "TYD0403": "Birinin hesabı ötekine, ötekininki buna bağlı; hangisinin önce hesaplanacağı bulunamaz. Birine düz bir "
               "değer ver.",
    "TYD0508": "İki pencerenin içindekileri tek pencerede topla. Başka bir sayfa göstermek için bir değer tut ve eğer "
               "ile hangisinin görüneceğini seç: eğer sayfa = 2:",
    "TYD0909": "Ondalık sayıysa noktayla yaz (3.5); iki ayrı sayıysa bir şey yapmana gerek yok.",
    "TYD0100": "Satırı yavaşça oku: tırnaklar, parantezler ve satır sonundaki iki nokta yerinde mi? Sözcüklerin sırasını "
               "kitaptaki örnekle karşılaştır.",
}


_ANLAT_HESAP = {
    "mantık": "doğru ve yanlış ile hesap yapılmaz; onlar bir sorunun cevabıdır. eğer ile sorup ona göre hesap yap.",
    "sözlük": "Sözlükteki bir değerle hesap yapmak için önce onu al: s.al(\"ad\")",
    "kitaplık": "Kitaplığın kendisiyle hesap yapılmaz, içindekilerle yapılır. Kitaplığın adından sonra nokta koyup istediğini "
                "yaz: matematik.pi",
    "komut": "Komutun kendisiyle hesap yapılmaz, verdiği cevapla yapılır. Cevabı almak için adından sonra parantez aç ve "
             "komuta ne vereceğini yaz: uzunluk(\"elma\")",
    "yok": "Buradaki değerlerden biri \"yok\". Cevap vermeyen bir komutun sonucu olabilir; komutun sonuna ver yaz.",
    "yazı": "Yazıyla hesap yapılmaz; tırnak içindeki \"5\" de bir yazıdır. Sayıyı tırnaksız yaz ya da yazıyı sayıya(...) ile "
            "sayıya çevir.",
}


def olasilik(p: Program, t: Teshis) -> str:
    """Programa bakınca birkaç şey istenmiş olabileceği görülüyorsa: olasılıklar ve her biri için ne yazılacağı."""
    satir = p.satirlar[t.satir - 1] if t.satir <= len(p.satirlar) else ""
    m = re.match(r'"(.+?)"', t.asil_ileti)
    if parantez_belirsiz(satir):
        return "İki olasılık var: ) fazladan yazıldıysa onu sil. Önce toplansın istiyorsan ( unutulmuştur; toplananların " \
               "başına ( koy: 2 * (en + boy)"
    if t.kod == "TYD0201" and m:
        ad, deger = m[1], _baslangic(p, m[1])
        komut = next((k for a in p.atamalar(ad) for k in p.atalar(a) if k.tur == "Islev"), None)
        if komut is not None and not any(k is komut for d in p.tam(t) for k in p.atalar(d)):
            return f"\"{ad}\" yalnızca {komut.ad} komutunun içinde var; dışarıdan görünmez. Komutun sonuna ver {ad} yaz, " \
                   f"dışarıda da komutun cevabını kullan: x = {komut.ad}(...)"
        eski = degismeyen_sayac(p.satirlar, ad) if deger is not None else []
        if eski and deger in ("liste()", "sözlük()"):
            return f"İki olasılık var: \"{eski[0]}\" demek istediysen {ad} yerine {eski[0]} yaz. \"{ad}\" ayrı bir " \
                   f"{deger[:-2]} ise en başa şunu yaz: {ad} = {deger}"
        if eski:
            return f"{eski[0]} hiç değişmiyor, {ad} ise hiçbir yerde kullanılmıyor. İkisi aynı değerse her yerde aynı adı yaz."
        iceren = iceren_ad(ad, sorted(p.bilgi.program_degerleri))
        if iceren is not None and not p.atamalar(ad):
            return f"İki olasılık var: \"{iceren}\" demek istediysen {ad} yerine {iceren} yaz. {ad} bir yazıysa çift tırnağa " \
                   f"al: \"{ad}\""
        es, kesin = _benzer_sayac(p, ad, deger)
        if es is not None and not kesin:
            return f"İki olasılık var: \"{es}\" demek istediysen {ad} yerine {es} yaz. \"{ad}\" ayrı bir değerse en başa " \
                   f"şunu yaz: {ad} = {deger}"
    k = re.search(r'"(\w+) = ""\s*" yaz', t.asil_ileti) if t.kod == "TYD0507" else None
    kutu = _gosterilen_kutu(p, k[1]) if k else None
    if kutu:
        return f"İki olasılık var: kutuya yazılan \"{kutu}\" değerine gitsin istiyorsan giriş {kutu} yaz. \"{k[1]}\" ayrı " \
               f"bir değerse en başa şunu yaz: {k[1]} = \"\""
    if t.kod == "TYD0510":
        return "Düğme satırını unuttuysan bu satırın üstüne düğme \"Artır\": yaz. Yazının kendisine tıklanacaksa üstteki " \
               "satırın sonuna : koy. İkisinde de bu satırı ve altındakileri 4 boşluk içeri al."
    if t.kod in ("TYD0205", "TYD0219") and m and m[1] == "liste":
        return "\"liste\" yeni liste yapan komutun adı. Değerine başka bir ad ver (listem gibi). Birinci öğesini almak için de " \
               "listem.öğe(1) yaz."
    m = re.match(r'sözlük türünde "(.+?)"', t.asil_ileti)
    if m:
        return f"Sözlüğün içindekine noktayla değil adıyla ulaşılır: al(\"{m[1]}\"). Olmayabilecek bir ad için ikinci değer " \
               f"ver: al(\"{m[1]}\", 0) yoksa 0 verir."
    if t.asil_ileti.startswith('yazı türünde "öğe"'):
        return "Bir yazının harflerini listeye ayırmak için harfler() kullanılır: \"Ece\".harfler().öğe(1) ilk harfi verir."
    m = _ICIN_ARALIK.match(satir)
    if m and "," not in m[3] and m[3].strip().isdigit():
        i, n = m[2], int(m[3])
        return f"1'den {n}'e kadar saymak için: aralık(1, {n}) içindeki her {i} için: 0'dan başlayıp {n} kez dönmek için: " \
               f"aralık(0, {n - 1}) içindeki her {i} için:"
    if m and "," in m[3]:
        return f"Sayma döngüsü şöyle yazılır: aralık({m[3].strip()}) içindeki her {m[2]} için: İlk ve son sayı da içindedir."
    s = _notu_ayir(satir)[0]
    if t.kod[3:5] not in ("00", "01", "02"):
        return ""
    if _KISALTMA.search(_maskele(s)[0]):
        return "Bu kısaltma Python'a özgü; TYD'de her iş kendi satırında yazılır. Liste kuracaksan önce boş liste aç, sonra " \
               "döngüyle doldur: l = liste() altına aralık(1, 3) içindeki her i için: onun altına, 4 boşluk içeriden: " \
               "l.ekle(i). Hesap için komut, seçim için eğer / değilse yaz."
    m = re.match(r"\s*yazd[ıi]r (.+)$", s)
    if m and _olayin_icinde(p, t.satir - 1) is False:
        return "Pencerenin içinde yazdır değil yazı kullanılır ve tek bir değer alır. Birkaç değeri + ile birleştir: " \
               "yazı \"Puan: \" + puan"
    if t.kod[3:5] == "02":
        return ""
    m = re.match(rf"\s*{_AD}(\s*,\s*{_AD})+\s*=", s)
    if m:
        return "Bir satırda tek bir ada değer verilir. Her biri için ayrı satır yaz: a = 1 ve altına b = 2"
    m = re.match(r"\s*(?:değilse\s+)?eğer\s+(.+?)\s*:?$", _maskele(s)[0])
    if m and re.search(r",(?![^()]*\))", m[1]):
        return "Soruların arasına virgül değil sözcük konur: ikisi de doğru olsun istiyorsan ve, biri yetiyorsa veya yaz. Her " \
               "soru tam olmalı: x = 1 veya x = 2"
    m = re.match(rf"\s*(?:yazdır |ver |{_AD}\s*=)\s*({_AD}|{_SAYI})\s*:\s*({_AD}|{_SAYI})\s*$", s)
    if m and {m[1], m[2]} & degerler(p):
        return f"Bölmek için iki nokta değil / kullanılır: {m[1]} / {m[2]}"
    m = re.match(r"\s*yazdır (.+)$", s)
    adlar_ = [x for x in re.findall(_AD, s)[1:] if x in degerler(p)]
    if m and '"' not in s and adlar_ and " " in m[1].strip() and not re.search(r"[(+*/=]", m[1]):
        once = m[1][:re.search(rf"(?<!\w){adlar_[0]}(?!\w)", m[1]).start()].strip(" ,")
        ornek = f'yazdır "{once}", {adlar_[0]}' if once else f"yazdır {adlar_[0]}"
        return f"\"{adlar_[0]}\" senin bir değerin. Onun içindekini göstermek istiyorsan tırnağın dışında bırak: {ornek}. Hepsi " \
               f"düz yazıysa bütününü tırnağa al: yazdır \"{m[1].strip()}\""
    m = re.search(rf"({_AD}|{_SAYI})\s*([+-])\s*%\s*({_SAYI})", s)
    if m:
        return f"% işareti TYD'de yüzde değildir. {m[1]} değerine yüzde {m[3]} {'eklemek' if m[2] == '+' else 'indirim yapmak'} " \
               f"için: {m[1]} {m[2]} {m[1]} * {m[3]} / 100"
    if re.search(rf"(?<![\w)])\s*%\s*{_SAYI}|{_SAYI}\s*%\s*$", _maskele(s)[0]):
        return "% işareti TYD'de yüzde değildir. Bir sayının yüzde 10'u şöyle bulunur: sayı * 10 / 100. Ekranda % işaretini " \
               "göstermek için onu tırnağa al: \"%10\""
    m = re.search(rf"({_AD})\[(\d+):(\d+)\]", _maskele(s)[0])
    if m and int(m[2]) < int(m[3]):
        return f"Listenin bir bölümünü almak için parça yazılır. Python'daki {m[0]} yerine: " \
               f"{m[1]}.parça({int(m[2]) + 1}, {m[3]})"
    m = _IKI_NOKTA_ARASI.search(_maskele(s)[0])
    if m and "[" not in s:
        return f"İki olasılık var: bölmek istediysen {m[1]} / {m[2]} yaz. Ekranda {m[0]} yazısı görünsün istediysen tırnağa " \
               f"al: \"{m[0]}\""
    m = _cogul_virgul(s)
    if m:
        return f"İki olasılık var: iki ayrı sayı bir arada duracaksa liste yaz: {m[1]} = liste({m[2]}, {m[3]}). Ondalık bir " \
               f"sayıysa nokta kullan: {m[1]} = {m[2]}.{m[3]}"
    m = re.match(rf"\s*({_AD})\s*=\s*([^,()=]+(?:,[^,()=]+)+)$", s)
    if m:
        return f"Birkaç değeri tek bir adda tutmak için liste yazılır: {m[1]} = liste({m[2].strip()})"
    if re.match(rf"\s*{_AD}\s*=[^,()=]+(,\s*{_AD}\s*=[^,()=]+)+$", s):
        return "Bir satırda tek iş yapılır. Virgülden sonrasını alttaki satıra yaz."
    m = re.search(rf"({_AD})\s+(çift|tek)(?:\s+(?:mi|ise))*\s*:?\s*$", s)
    if m and m[1] in degerler(p):
        return f"Bir sayının {m[2]} olup olmadığı 2'ye bölümünden kalana bakılarak bulunur: " \
               f"{m[1]} % 2 = {0 if m[2] == 'çift' else 1}"
    if set(_ic_tirnak(s)) - set(YERLESIKLER):
        ic = re.match(r'\s*yazdır "(.*)"\s*$', s)[1]
        return "Yazının içinde bir daha çift tırnak olursa yazı orada biter. İçeridekileri tek tırnak yap: yazdır \"" \
               + ic.replace('"', "'") + '"'
    sozler = _bosluklu_ad(s)
    if sozler and _son_sozu_ad_mi(p, sozler):
        return f"Bir adın içinde boşluk olmaz. Aşağıda {sozler[-1]} diye kullanmışsın; aynı değerse burada da yalnızca " \
               f"{sozler[-1]} yaz. İki sözcüklü bir ad istiyorsan her yerde şöyle yaz: {'_'.join(sozler)}"
    m = re.match(rf"\s*(?:sabit |hesapla )?{_AD}\s*=\s*({_SAYI})\s*([!?;:'#$&]+)\s*$", s)
    if m:
        return f"Sayının yanında başka işaret olmaz; yalnızca {m[1]} yaz. Bir yazı istiyorsan tırnağa al: \"{m[1]}{m[2]}\""
    m = re.search(rf"=\s*({_AD}) ({_AD})\s*$", s)
    if m and {m[1], m[2]} <= degerler(p):
        return f"{m[1]} ile {m[2]} arasında bir işaret eksik: çarpmak için {m[1]} * {m[2]}, toplamak için {m[1]} + {m[2]} yaz."
    return ""


def anlat(t: Teshis) -> str:
    """Kendiliğinden düzeltilemeyen yanlış için ne yapılacağı."""
    ad = re.match(r'"(.+?)"', t.asil_ileti)
    metin = _ANLAT.get(t.kod, "")
    if t.kod == "TYD0301" and "liste" not in t.asil_ileti:
        metin = _ANLAT_HESAP["kitaplık" if re.search(r"\bkitapl(ık|ığı)\b", t.asil_ileti) else "komut" if re.search(r"\bkomut\b", t.asil_ileti) else "mantık" if "mantık" in t.asil_ileti else "sözlük" if "sözlük" in t.asil_ileti else
                             "yok" if re.search(r"\byok\b", t.asil_ileti) else "yazı"]
    elif t.kod == "TYD0201" and ad and ad[1] == "bu":
        metin = "bu yalnızca bir türün içindeki komutta, o nesnenin kendisi demektir. Dışarıda önce nesneyi kur, sonra onun " \
                "adını yaz: t = Top() ve altında yazdır t.hız"
    return metin.replace("{ad}", ad[1] if ad else "ad")


# ANAHTAR ve ESANLAM: testlerin ve motorun kullandığı ortak adlar
__all__ = ["ANAHTAR", "ESANLAM", "YERLESIKLER", "Duzeltme", "Program", "adaylar", "anlat", "pythondan", "sessiz"]
