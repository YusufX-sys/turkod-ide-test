"""Anlaşılmayan satırı deneyerek onarır: ileti, yanlışın asıl nedenini söylesin.

Çözümleyici bir satırı anlamadığında yalnızca nerede takıldığını bilir ("satır sonu
bekliyordum"). Burada o satır için olası düzeltmeler (harf yanlışı, tırnak, iki nokta,
virgül, girinti ...) üretilir ve her biri gerçekten denenir: satır düzeltilmiş hâliyle
yeniden çözümlenir. Hatayı gideren düzeltme, iletiyi ve "şöyle yaz" önerisini belirler.
Hiçbiri gidermezse çözümleyicinin kendi iletisi kalır.

Onarılan metin yalnızca teşhis içindir; kullanıcının kodu ancak öneriye basınca değişir.
"""
import re
from collections import OrderedDict
from dataclasses import dataclass, field, replace
from functools import lru_cache
from typing import Dict, List, Optional, Tuple

from . import arayuz_sozluk as AS
from .alanlar import ALANLAR
from .cozumleyici import cozumle
from .denetci import YERLESIKLER, denetle
from .sozcuk import AD, ANAHTAR, ANAHTARLAR, CIKINTI, GIRINTI, HATA, ISARET, SATIR, SAYI, SON, YAZI, belirtecle
from .teshis import ESANLAM, Teshis, ileti, oner, yakinlar
from .turkce import kucuk

# Yanlış yazılmış olabilecek sözcükler: anahtar sözcükler, hazır komutlar ve yalnızca kendi
# yerinde anlam kazananlar.
SOZCUKLER = tuple(dict.fromkeys(
    list(ANAHTARLAR) + list(YERLESIKLER) + list(AS.OGELER) + list(AS.OLAYLAR)
    + ["sözlük", "test", "dene", "sabit", "tür", "ile", "saniyede", "saniye", "sonra", "içerik", "doğrula"]))
_BILINEN = set(SOZCUKLER) | set(AS.TUM_AYARLAR) | set(AS.RENKLER) | set(AS.HIZALAR) | set(AS.DIKEYLER) \
    | set(AS.TEMALAR) | set(ALANLAR) | {"bu", "hata", "python", "bir"}

_YAZI_ALANLAR = set(AS.OGELER) | {"pencere", "test"}

_SAYILI_KOMUTLAR = {k for k, v in YERLESIKLER.items() if v[1] is not None}     # istenen sayıda girdi almayanlar

_AZAMI_ONARIM = 12          # bir programda onarılacak satır sayısı
_AZAMI_ESIT = 8             # denetçiyle karşılaştırılacak düzeltme sayısı
_AZAMI_DENETLENEN = 20_000  # bundan uzun programda denetçiyle karşılaştırma yapılmaz
_AZAMI_ISLENEN = 400_000    # bir denetimde çözümlenecek toplam harf (uzun dosyada yazmak yavaşlamasın)


@dataclass
class Aday:
    sira: int                         # eşitlikte küçük olan seçilir
    kod: str
    satir: int                        # 0'dan sayılır
    yeni: str                         # satırın düzeltilmiş hâli
    yer: Tuple[int, int]              # altı çizilecek sütunlar (1'den)
    degerler: Dict[str, object] = field(default_factory=dict)
    sozcuk: Optional[str] = None      # yalnızca bir sözcük değişiyorsa: doğrusu
    aciklama: Optional[str] = None


def _hatalar(metin) -> List[Teshis]:
    return [t for t in cozumle(metin)[1] if t.onem == "hata"]


def _girinti(satir) -> int:
    return len(satir) - len(satir.lstrip(" \t"))


def _yazi_disi(metin, islem) -> str:
    """`islem`i yalnızca tırnakların dışında kalan parçalara uygular."""
    parcalar = re.split(r"""("[^"]*"|'[^']*')""", metin)
    return "".join(p if i % 2 else islem(p) for i, p in enumerate(parcalar))


def _girdilere_bol(metin) -> List[str]:
    """a, f(b, c)  →  ["a", "f(b, c)"]"""
    r, derinlik, tirnak = [""], 0, False
    for c in metin:
        tirnak ^= c == '"'
        derinlik += 0 if tirnak else {"(": 1, ")": -1}.get(c, 0)
        if c == "," and not derinlik and not tirnak:
            r.append("")
        else:
            r[-1] += c
    return [x.strip() for x in r]


def _icerikli(satir) -> bool:
    s = satir.strip()
    return bool(s) and not s.startswith("--")


def _komsu(satirlar, n, yon) -> Optional[int]:
    n += yon
    while 0 <= n < len(satirlar):
        if _icerikli(satirlar[n]):
            return n
        n += yon
    return None


def _pencere(satirlar, n) -> Tuple[int, int]:
    """Denemenin çözümleneceği satırlar: hatanın olduğu yerin çevresindeki en dış deyimler."""
    def bas_mi(i):
        s = satirlar[i]
        return _icerikli(s) and _girinti(s) == 0 and not s.startswith(("değilse", "degilse", "olmazsa"))
    bas, son, sayac = n, n + 1, 0
    while bas > 0:
        bas -= 1
        sayac += bas_mi(bas)
        if sayac == 2:
            break
    sayac = 0
    while son < len(satirlar):
        sayac += bas_mi(son)
        if sayac == 3:
            break
        son += 1
    return bas, son


class _Satir:
    """Bir satırın belirteçleri; sütunlar satırın kendisine göredir (0'dan)."""

    def __init__(self, metin):
        self.metin = metin
        self.gir = _girinti(metin)
        belirtecler, self.teshisler = belirtecle(metin[self.gir:])
        self.b = [t for t in belirtecler
                  if t.tur not in (SATIR, SON, GIRINTI, CIKINTI) and t.satir == 1]
        for t in self.b:
            t.sutun += self.gir - 1
        self.son = self.bitis(self.b[-1]) if self.b else len(metin)
        self.iki_nokta = bool(self.b) and self.b[-1].metin == ":"

    @staticmethod
    def bitis(t):
        return t.sutun + len(t.metin)

    def koy(self, bas, bit, metin):
        return self.metin[:bas] + metin + self.metin[bit:]

    def govde(self):
        return self.metin[self.gir:self.son]


def _deger_sonu(t):
    return t.tur in (AD, SAYI, YAZI) or t.metin in (")", "doğru", "yanlış", "yok")


def _deger_basi(t):
    return t.tur in (AD, SAYI, YAZI) or t.metin in ("doğru", "yanlış", "yok")


# ------------------------------------------------------------------ düzeltmeler
_ISARET_DUZELT = {"×": ("*", "TYD0147"), "·": ("*", "TYD0147"), "÷": ("/", "TYD0146"),
                  "≥": (">=", "TYD0146"), "≤": ("<=", "TYD0146"), "≠": ("<>", "TYD0146")}
_IKILI_DUZELT = {"=>": ">=", "=<": "<=", "><": "<>", "&&": "ve", "||": "veya"}
_KIVRIK = "“”„‟«»″"


def _karakterler(s: _Satir):
    if any(c in s.metin for c in _KIVRIK):
        yeni = "".join('"' if c in _KIVRIK else c for c in s.metin)
        i = min(s.metin.index(c) for c in _KIVRIK if c in s.metin)
        yield "TYD0144", yeni, (i, i + 1), {}
    if any(t.kod == "TYD0006" for t in s.teshisler):
        parca, ilk = s.metin, None
        for t in reversed([t for t in s.b if t.tur == YAZI and t.metin[0] == "'"]):
            ic = t.metin[1:-1]
            if '"' not in ic:
                parca = parca[:t.sutun] + f'"{ic}"' + parca[s.bitis(t):]
                ilk = t
        if ilk is not None:
            yield "TYD0006", parca, (ilk.sutun, s.bitis(ilk)), {"icerik": ilk.metin[1:-1]}
    for t in s.b:
        if t.tur == HATA and t.metin in _ISARET_DUZELT:
            dogru, kod = _ISARET_DUZELT[t.metin]
            yield kod, s.koy(t.sutun, s.bitis(t), dogru), (t.sutun, s.bitis(t)), \
                {"yazilan": t.metin, "dogru": dogru}
        if t.metin == ";" and t is s.b[-1]:
            yer = (t.sutun, s.bitis(t))
            yield "TYD0145", s.koy(*yer, ":"), yer, {}
            if t is s.b[-1]:
                yield "TYD0157", s.koy(*yer, ""), yer, {"yazilan": ";"}
    for a, b in zip(s.b, s.b[1:]):
        iki = a.metin + b.metin
        if iki in _IKILI_DUZELT and s.bitis(a) == b.sutun:
            yer = (a.sutun, s.bitis(b))
            yield "TYD0146", s.koy(*yer, _IKILI_DUZELT[iki]), yer, \
                {"yazilan": iki, "dogru": _IKILI_DUZELT[iki]}
    for a, v, b in zip(s.b, s.b[1:], s.b[2:]):                  # x = 1,5  →  x = 1.5
        if v.metin == "," and a.tur == b.tur == SAYI and a.metin.isdigit() and b.metin.isdigit() \
                and s.bitis(a) == v.sutun and s.bitis(v) == b.sutun:
            yer, dogru = (a.sutun, s.bitis(b)), f"{a.metin}.{b.metin}"
            yield "TYD0166", s.koy(*yer, dogru), yer, {"dogru": dogru}
        if v.metin == ":" and a.tur == b.tur == SAYI and s.bitis(a) < v.sutun and s.bitis(v) < b.sutun:
            yer = (v.sutun, s.bitis(v))                         # 6 : 2  →  6 / 2  (10:30 saat olabilir)
            yield "TYD0146", s.koy(*yer, "/"), yer, {"yazilan": ":", "dogru": "/"}
    m = re.match(r"kullan ([\w/]+\.(?:tyd|trpy)\b)", s.govde())
    if m:                                                       # kullan hesap.tyd
        yer = (s.gir + m.start(1), s.gir + m.end(1))
        yield "TYD0153", s.koy(*yer, f'"{m[1]}"'), yer, {"icerik": m[1]}
    esit = [t for t in s.b if t.metin == "=="]
    if esit:
        yer = (esit[0].sutun, s.bitis(esit[0]))
        yield "TYD0101", s.koy(*yer, "="), yer, {}
    farkli = [t for t in s.b if t.metin == "!="]
    if farkli:
        yer = (farkli[0].sutun, s.bitis(farkli[0]))
        yield "TYD0102", s.koy(*yer, "<>"), yer, {}
    m = re.match(r"([\w.]+)\s*([-+*/])=\s*(.+)$", s.govde())
    if m:
        tek = re.fullmatch(r'[\w.]+|"[^"]*"|[\w.]+\([^()]*\)', m[3]) or m[2] == "+"
        sag = m[3] if tek else f"({m[3]})"                     # x -= 3 - 1  →  x = x - (3 - 1)
        dogru = f"{m[1]} = {m[1]} {m[2]} {sag}"
        yield "TYD0150", s.koy(s.gir, s.son, dogru), (s.gir, s.son), {"dogru": dogru}
    m = re.match(r"([\w.]+)\s*(\+\+|--)$", s.metin.strip())
    if m:
        dogru = f"{m[1]} = {m[1]} {m[2][0]} 1"
        yield "TYD0150", s.metin[:s.gir] + dogru, (s.gir, len(s.metin.rstrip())), {"dogru": dogru}


def _bitis_siniri(ifade):
    """range(a, b)'nin sonu TYD'de dahildir: sayı ise bir eksiği, değilse "b - 1"."""
    ifade = ifade.strip()
    return str(int(ifade) - 1) if ifade.isdigit() else f"{ifade} - 1"


def _python_satiri(s: _Satir, govde):
    """Başka dilden gelen satırın tamamının TYD'deki karşılığı. `govde`: altındaki blok."""
    g = s.govde()
    if re.search(r":\s*\S", _yazi_disi(g, lambda p: re.sub(r"\([^()]*\)", "", p)).replace('"', "")) \
            and s.b[0].metin in ("if", "elif", "else", "while", "for"):
        return                                                 # if x == 3: print(x)
    ilk = s.b[0].metin
    dogru = None
    if ilk in ("for", "her"):
        m = re.match(r"for (\w+) in range\s*\((.+)\)\s*:?$", g)
        if m:
            i, sinirlar = m[1], _girdilere_bol(m[2])
            if len(sinirlar) == 1:
                sinirlar.insert(0, "0")
                if not re.search(rf"\b{re.escape(i)}\b", govde):
                    yield f"{sinirlar[1]} kez tekrarla:"
            if len(sinirlar) == 2:                             # range(0, 10, 2)'nin karşılığı yok
                dogru = f"aralık({sinirlar[0]}, {_bitis_siniri(sinirlar[1])}) içindeki her {i} için:"
        else:
            m = re.match(r"for (\w+) in (.+?)\s*:?$", g)
            if m:
                dogru = f"{m[2]} içindeki her {m[1]} için:"
    elif ilk in ("if", "elif", "else", "while", "def", "class", "return", "try", "except"):
        kalip = {"if": (r"if (.+?)\s*:?$", r"eğer \1:"), "elif": (r"elif (.+?)\s*:?$", r"değilse eğer \1:"),
                 "while": (r"while (.+?)\s*:?$", r"\1 iken:"), "def": (r"def (.+?)\s*:?$", r"komut \1:"),
                 "class": (r"class (\w+).*$", r"tür \1:"), "return": (r"return\b(.*)$", r"ver\1"),
                 "try": (r"try\s*:?$", "dene:"), "except": (r"except.*$", "olmazsa:")}
        if ilk == "else":
            m = re.match(r"else if (.+?)\s*:?$", g)
            dogru = f"değilse eğer {m[1]}:" if m else ("değilse:" if re.match(r"else\s*:?$", g) else None)
        else:
            desen, yeni = kalip[ilk]
            if re.match(desen, g):
                dogru = re.sub(desen, yeni, g)
        if dogru:
            def isaretler(p):
                p = p.replace("==", "=").replace("!=", "<>")
                return re.sub(r"(?<![\w.])and\b", "ve", re.sub(r"(?<![\w.])or\b", "veya", p))
            dogru = _yazi_disi(dogru, isaretler)
    if dogru:
        yield dogru


def _ice_aktar(s: _Satir):
    m = re.match(r"(?:import|from) (\w+)", s.govde())
    if not m:
        return
    if m[1] == "random":
        yield "TYD0158", "", {}
    elif m[1] in ("math", "time", "datetime", "json", "os"):
        karsilik = {"math": "matematik", "datetime": "tarih", "json": "dosya", "os": "dosya", "time": "tarih"}[m[1]]
        yield "TYD0152", f"kullan {karsilik}", {"yazilan": s.govde(), "dogru": f"kullan {karsilik}"}


def _deger_turu(deger) -> str:
    """Türün alanına yazılan başlangıç değerinden alanın türü: 3 → sayı, "a" → yazı."""
    deger = deger.strip()
    if re.fullmatch(r"-?\d+(\.\d+)?", deger):
        return "sayı"
    if re.fullmatch(r'"[^"]*"', deger):
        return "yazı"
    if deger in ("doğru", "yanlış"):
        return "mantık"
    m = re.match(r"(liste|sözlük)\(", deger)
    return m[1] if m else "herhangi"


def _tur_ici(satirlar, n, s: _Satir, kaynak):
    """Türün içindeki satır: can = 3  /  can  /  sayı can = 3  →  can: sayı = 3 (tür sözcüğü bilinmiyorsa
    türün kullanıldığı yerdeki ilk girdilerden)."""
    ust = next((i for i in range(n - 1, -1, -1) if _icerikli(satirlar[i]) and _girinti(satirlar[i]) < s.gir), None)
    m = ust is not None and re.match(r"\s*(?:tür|sınıf|class|struct)\s+(\w+)\s*:?", satirlar[ust])
    if not m:
        return
    turler, g = r"sayı|yazı|mantık|liste|sözlük|herhangi", s.govde()
    a = re.match(r"([^\W\d]\w*)\s*=(?!=)\s*(.+)$", g)
    if a:
        yield f"{a[1]}: {_deger_turu(a[2])} = {a[2]}"
    a = re.match(rf"(?:({turler})\s+([^\W\d]\w*)|([^\W\d]\w*)\s+({turler}))(\s*=.*)?$", g)
    if a:
        yield f"{a[2] or a[3]}: {a[1] or a[4]}{a[5] or ''}"
    if re.fullmatch(r"[^\W\d]\w*", g):
        sira = sum(_icerikli(x) and _girinti(x) == s.gir and not re.match(r"\s*komut\b", x) for x in satirlar[ust + 1:n])
        cagri = re.search(rf"\b{re.escape(m[1])}\((.+)\)", kaynak)
        girdiler = _girdilere_bol(cagri[1]) if cagri else []
        yield f"{g}: {_deger_turu(girdiler[sira]) if sira < len(girdiler) else 'herhangi'}"


def _baska_yazim(s: _Satir):
    """Bütün satırı değiştiren öteki alışkanlıklar: (kod, yazılan, doğrusu)."""
    g = s.govde()
    m = re.match(r"(sınıf|sinif|Sınıf|struct)\s+(\w+)\s*(?:\(\s*\))?\s*:?$", g)
    if m:
        yield "TYD0152", g, f"tür {m[2]}:"
    m = re.match(r"(.*?[=(,]\s*|yazdır\s+|ver\s+)(yeni|new)\s+(\w+\(.*)$", g)
    if m:                                                      # k = yeni Kedi()
        yield "TYD0181", m[2], m[1] + m[3]
    m = re.match(r"(\w+(?:\.\w+)*\.\w+)\s+([^=(<>].*)$", g)
    if m and not g.endswith(":"):                              # l.ekle 5
        yield "TYD0161", g, f"{m[1]}({m[2]})"
    m = re.match(r"(\w+(?:\.\w+)*)\.öğe\(([^()]+)\)\s*=(?!=)\s*(.+)$", g)
    if m:                                                      # l.öğe(1) = 5
        yield "TYD0152", g, f"{m[1]}.koy({m[2]}, {m[3]})"
    yeni = _yazi_disi(g, lambda p: re.sub(r"\s(?:eşit\s+değil|esit\s+degil|eşit\s+değilse)\s", " <> ", p))
    if yeni != g:                                              # a eşit değil 3
        yield "TYD0152", "eşit değil", yeni
    m = re.match(r"([^\W\d]\w*(?:-[^\W\d]\w*)+)(\s*=(?!=).*)$", g)
    if m:                                                      # en-iyi = 3
        yield "TYD0182", "-", m[1].replace("-", "_") + m[2]
    m = re.match(r"([^\W\d]\w*)[?!]+(\s*=(?!=).*)$", g)
    if m:                                                      # bitti? = doğru
        yield "TYD0182", g[len(m[1])], m[1] + m[2]


def _sozcukler(s: _Satir):
    """(sütun aralığı, doğrusu, kod, değerler): yanlış yazılmış ya da başka dilden gelen sözcükler."""
    if s.b[0].metin == "ve":                                    # ve sonuç  →  ver sonuç
        yield (s.b[0].sutun, s.bitis(s.b[0])), "ver", "TYD0141", {"yazilan": "ve", "dogru": "ver"}
    for i, t in enumerate(s.b[:16]):
        if t.tur != AD or t.metin in _BILINEN and t.metin not in ESANLAM or i and s.b[i - 1].metin == ".":
            continue                                            # d.vur(): noktadan sonraki ad TYD sözcüğü değildir
        yer = (t.sutun, s.bitis(t))
        es = ESANLAM.get(t.metin) or ESANLAM.get(kucuk(t.metin))
        if es:
            yield yer, es, "TYD0152", {"yazilan": t.metin, "dogru": es}
        for w in yakinlar(t.metin, SOZCUKLER)[:5]:
            kod = "TYD0140" if kucuk(t.metin) == w else "TYD0141"
            yield yer, w, kod, {"yazilan": t.metin, "dogru": w}


def _bitisikler(s: _Satir):
    """Arada boşluk unutulmuş: yazdıralan → yazdır alan"""
    for t in s.b[:16]:
        if t.tur != AD or t.metin in _BILINEN:
            continue
        for w in SOZCUKLER:
            if len(t.metin) <= len(w):
                continue
            if t.metin.startswith(w):
                yield t, w, t.metin[len(w):]
            if t.metin.endswith(w):
                yield t, t.metin[:-len(w)], w


def _sira_yanlislari(s: _Satir):
    """Sözcüklerin sırası yanlış: iken sayı < 5:  /  tekrarla 5 kez:  /  her x için liste içindeki:"""
    g = s.govde().rstrip(":").strip()
    for desen, yeni in ((r"[İi]ken (.+)$", r"\1 iken:"),
                        (r"tekrarla (\w+) kez$", r"\1 kez tekrarla:"),
                        (r"tekrarla (\w+)$", r"\1 kez tekrarla:"),
                        (r"(\w+) (?:defa|kere) tekrarla$", r"\1 kez tekrarla:"),
                        (r"(\w+) tekrarla$", r"\1 kez tekrarla:"),
                        (r"(\w+) kez$", r"\1 kez tekrarla:"),
                        (r"her (\w+) için (.+?)(?: içindeki)?$", r"\2 içindeki her \1 için:"),
                        (r"her (\w+) içindeki (.+?)(?: için)?$", r"\2 içindeki her \1 için:"),
                        (r"(.+?) içindeki her (\w+)$", r"\1 içindeki her \2 için:"),
                        (r"(.+?) içindeki (\w+) için$", r"\1 içindeki her \2 için:")):
        if re.match(desen, g):
            yield re.sub(desen, yeni, g)


def _tirnaklar(s: _Satir):
    """Tırnak sayısı tek ise eksik tırnağın konabileceği yerler. İlk tırnaktan sonrası (0-1, 2-3 ...
    arası) yazının içidir: orada kapanış, tırnakların dışında ise açılış eksik olabilir."""
    t = [i for i, c in enumerate(s.metin) if c == '"' and s.metin[i - 1:i] != "\\"]
    if len(t) % 2 == 0 or len(t) > 9:
        return
    sinir = [s.gir] + t + [len(s.metin)]
    # çok satırlı çağrının içi: satır yazıyla başlar (oyun haritası). 3, elma": sayı yazıya katılmaz
    if s.b[0].tur not in (AD, ANAHTAR, SAYI) and s.metin[s.gir] not in "('-":
        yield "TYD0143", s.koy(s.gir, s.gir, '"'), (s.gir, t[0] + 1)

    def bos_yazi(k):                                # yeni = "  →  yeni = ""
        return k % 2 == 1 and not s.metin[sinir[k] - 1].isalnum() and not re.search(r"\w", s.metin[sinir[k] + 1:sinir[k + 1]])
    for k in sorted(range(len(sinir) - 1), key=lambda k: not bos_yazi(k)):
        bas, son = sinir[k], sinir[k + 1]
        if k % 2:                                   # yazının içi: kapanış eksik
            ic = s.metin[bas + 1:son]
            yerler = [m.start() for m in re.finditer(r",| \+|\)| ile | olarak |:", ic)] + [len(ic.rstrip())]
            for y in dict.fromkeys(yerler):
                if ic[:y].strip() or not re.search(r"\w", ic):
                    y += bas + 1
                    yield "TYD0005", s.koy(y, y, '"'), (bas, y)
        elif son < len(s.metin):                    # yazının dışı: açılış eksik
            yerler = [bas + (k > 0) + m.start() for m in re.finditer(r"\w+|[^\w\s]", s.metin[bas + (k > 0):son])]
            if k == 0:
                yerler = yerler[1:]                 # satırın ilk sözcüğü yazının içinde olamaz
            if s.metin[son - 1:son] == " ":
                yerler.append(son - 1)
            for y in reversed(yerler):
                yield "TYD0143", s.koy(y, y, '"'), (y, son + 1)


def _tirnaksizlar(s: _Satir, bilinen, kaynak=""):
    """Hiç tırnak konmamış yazı: yazdır Merhaba Dünya!"""
    if s.b[0].metin in ("eğer", "değilse", "komut", "tür", "kullan", "tema", "stil"):
        return
    degerler = set()
    if re.search(r"\w: *\w", s.metin):               # yalnızca Puan: puan biçiminde gerekir
        degerler = bilinen - _BILINEN - set(re.findall(r"(?m)^\s*(?:komut|tür|öğe)\s+(\w+)", kaynak))
    for t in s.b[1:9]:
        if t.tur not in (AD, HATA, SAYI) or t.metin in bilinen:
            continue
        kalan = s.metin[t.sutun:s.son]
        kesim = [m.start() for m in re.finditer(r"\s*,|\)|\s*:\s*$| ile | \+ ", kalan)] + [len(kalan)]
        for y in dict.fromkeys(kesim):
            ic = kalan[:y].rstrip() + " " * (kalan[y - 1:y + 2] == "  +")     # yazı Puan:  + puan
            m = re.match(r"\w+: *(\w.*)", ic)
            benzeri = m and re.fullmatch(r"[^\W\dA-ZÇĞİÖŞÜ]\w{2,}", m[1]) and m[1] not in bilinen \
                and oner(m[1], sorted(degerler))
            if benzeri and benzeri.rstrip("0123456789") != m[1].rstrip("0123456789"):       # Puan: pun
                yeni = ic[:m.start(1)] + "{" + benzeri + "}"
                yield s.koy(t.sutun, t.sutun + len(ic), f'"{yeni}"'), (t.sutun, t.sutun + len(ic)), yeni
            if m and any(b.tur == AD and b.metin in degerler
                         for b in s.b if t.sutun + m.start(1) <= b.sutun < t.sutun + len(ic)):
                if kalan[y:y + 2] == "+ " or kalan[y:y + 3] == " + ":
                    continue
                yeni = ic[:m.start(1)] + "{" + m[1] + "}"                     # yazı(Puan: puan) → "Puan: {puan}"
                if '"' not in yeni and "(" not in yeni:         # olmazsa düz yazı: Kalan: can hakkın var
                    yield s.koy(t.sutun, t.sutun + len(ic), f'"{yeni}"'), (t.sutun, t.sutun + len(ic)), yeni
            if ic and '"' not in ic and "'" not in ic and not any(c in ic for c in _KIVRIK + "()[]{};#^") and "//" not in ic \
                    and not (t.tur == SAYI and ("," in ic or ":" in ic and "(" in s.metin[:t.sutun] or re.fullmatch(r"[\d.\s*/+-]+", ic))):
                yield s.koy(t.sutun, t.sutun + len(ic), f'"{ic}"'), (t.sutun, t.sutun + len(ic)), ic


def _virguller(s: _Satir):
    bosluk = []
    derinlik = 0
    yazdir = s.b[0].metin in ("yazdır", "yazdir")
    for a, b in zip(s.b, s.b[1:]):
        derinlik += {"(": 1, ")": -1, "ile": 1}.get(a.metin, 0)     # ile boyut 28, kalın
        if (yazdir or derinlik > 0) and _deger_sonu(a) and _deger_basi(b) and a is not s.b[0]:
            bosluk.append((s.bitis(a), b))
    for y, b in bosluk[:4]:
        yield s.koy(y, y, ","), (b.sutun, s.bitis(b))
    if len(bosluk) > 1:
        yeni = s.metin
        for y, _b in reversed(bosluk):
            yeni = yeni[:y] + "," + yeni[y:]
        yield yeni, (bosluk[0][1].sutun, s.bitis(bosluk[0][1]))


def _olasi_kapanis(s: _Satir) -> List[int]:
    """Kapanmamış çağrının büyük olasılıkla bittiği yer: doğrula iki_katı(3 = 6  →  iki_katı(3) = 6"""
    yigin = []
    for i, t in enumerate(s.b):
        if t.metin == "(":
            yigin.append(i)
        elif t.metin == ")" and yigin:
            yigin.pop()
    if not yigin or not yigin[0] or s.b[yigin[0] - 1].tur != AD:
        return []
    acan, derinlik = yigin[0], 0
    kosul = s.b[0].metin in ("eğer", "değilse", "doğrula") or any(t.metin == "iken" for t in s.b)
    sayan = s.b[0].metin == "yazdır" and (
        s.b[acan - 1].metin in _SAYILI_KOMUTLAR             # en_büyük("elma", "armut": yazılar da onun girdisi
        or s.b[acan - 1].metin in ("en_büyük", "en_küçük") and s.b[acan + 1:] and s.b[acan + 1].tur != YAZI)
    for a, t, b in zip(s.b[acan:], s.b[acan + 1:], s.b[acan + 2:]):
        derinlik += {"(": 1, ")": -1}.get(t.metin, 0)
        if not derinlik and a.metin != "(" and (
                kosul and t.metin in ("=", "<", ">", "<=", ">=", "<>", "ve", "veya")
                or sayan and t.metin == "," and b.tur == YAZI):
            return [s.bitis(a)]
    return []


def _parantezler(s: _Satir, bilinen, komutlar):
    acilan = [t for t in s.b if t.metin == "("]
    kapanan = [t for t in s.b if t.metin == ")"]
    if len(acilan) > len(kapanan):
        yer = (acilan[0].sutun, s.bitis(acilan[0]))
        son = s.b[-1].sutun if s.iki_nokta else s.son
        yerler = _olasi_kapanis(s) + [son]
        for a, b in zip(s.b, s.b[1:]):
            if a.sutun >= acilan[0].sutun and (_deger_sonu(a) and not _deger_basi(b) and b.metin != "("
                                               and (b.metin != "." or a.tur == YAZI) or a.metin == "("):
                yerler.append(s.bitis(a))
        for y in dict.fromkeys(yerler):
            y = len(s.metin[:y].rstrip())
            yield "TYD0104", s.koy(y, y, ")"), yer
    elif len(kapanan) > len(acilan):
        for i, t in enumerate(s.b[:-1]):                        # oyun_bitti)  →  oyun_bitti()
            if t.tur != AD or s.b[i + 1].metin == "(" or t.sutun > kapanan[-1].sutun:
                continue
            for k in sorted(komutlar, key=len, reverse=True):
                kalan = t.metin[len(k):]
                if t.metin.startswith(k) and (not kalan or kalan[0].isdigit() or kalan in bilinen):
                    y = t.sutun + len(k)
                    yeni = s.koy(y, y + (s.metin[y:y + 1] == " "), "(")
                    yield "TYD0161", yeni, (t.sutun, s.bitis(t))
                    break
        for t in reversed(kapanan):
            yield "TYD0154", s.koy(t.sutun, s.bitis(t), ""), (t.sutun, s.bitis(t))


def _koseliler(s: _Satir, kaynak):
    """puanlar["Can"] = 60  →  puanlar.koy("Can", 60);  [1, 2]  →  liste(1, 2)"""
    g = s.govde()
    susler = re.findall(r"\{([^{}]*)\}", _yazi_disi(g, lambda p: p.replace('"', "")) if '"' not in g else
                        "".join(re.split(r'"[^"]*"', g)))
    if s.b[0].metin == "yazdır" and "[" not in g and susler and not any(":" in x for x in susler):
        ilk = s.bitis(s.b[0]) - s.gir                          # yazdır {ad} yaşında: tırnak unutulmuş
        if '"' in g or "," in g:
            yeni = _yazi_disi(g, lambda p: re.sub(r"\{[^{}]*\}", r'"\g<0>"', p))
        else:
            yeni = f'{g[:ilk]} "{g[ilk:].strip()}"'
        yield "TYD0164", yeni, {"ornek": f'"{{{susler[0]}}}"'}
        return
    if any(c in t.metin for t in s.b if t.tur == YAZI for c in "[]{}") or not re.search(r"[\[\]{}]", g):
        return
    if re.search(r"\]\s*(\[|[-+*/]=)|\{$|\[\s*-", g):
        return                                                 # l[1][2], l[1] += 5, l[-1]: tek satırda karşılığı yok
    cagri = re.search(r"([.]?)(\w+)\[", g)
    if cagri and (cagri[1] or g.startswith("komut ") or cagri[2] in YERLESIKLER and cagri[2] != "liste"
                  or re.search(rf"(?m)^\s*(komut|def) {re.escape(cagri[2])}\b", kaynak)):
        yield "TYD0138", g.replace("[", "(").replace("]", ")"), {}       # notlar.ekle[60]
    def sozluk_mu(ad):
        return re.search(rf"(?m)^\s*{re.escape(ad)}\s*=\s*(sözlük\(|\{{)", kaynak)

    def sira(ad, ic):
        if sozluk_mu(ad):
            return ic
        son = re.fullmatch(r"\s*(?:len|uzunluk)\((\w+)\)\s*-\s*1\s*", ic)
        if son:                                                # l[len(l) - 1]: son öğe
            return f"uzunluk({son[1]})"
        return "1" if ic.strip() == "0" else ic                # Python 0'dan, TYD 1'den sayar

    def eris(metin):
        """n[i]  →  n.öğe(i)"""
        once = None
        while once != metin:
            once = metin
            metin = re.sub(r"\b(?!liste\b|sözlük\b)([^\W\d]\w*)\[([^\[\]]+)\]",
                           lambda m: f"{m[1]}.{'al' if sozluk_mu(m[1]) else 'öğe'}({sira(m[1], m[2])})", metin)
        return metin

    if re.search(r"\[[^\[\]]*\bfor\b", g):                      # [i for i in x]: tek satırda çevrilemez
        return
    ad = re.search(r"(\w+)\[", g)
    m = re.match(r"([^\W\d]\w*)\[(.+?)\]\s*=\s*([^=].*)$", g)
    yeni = f"{m[1]}.koy({eris(sira(m[1], m[2]))}, {eris(m[3])})" if m else eris(g)
    if yeni != g and "[" not in yeni:
        yield "TYD0156", yeni, {"ad": ad[1]}
    yeni = re.sub(r"\bliste\s*\[", "[", yeni)
    if not re.search(r"[\w)\]]\[", yeni):
        yeni = yeni.replace("[", "liste(").replace("]", ")")
        yeni = re.sub(r"\{([^{}:]+)\}", r"liste(\1)", yeni)
        yield "TYD0103", yeni.replace("{", "sözlük(").replace("}", ")"), {}


def _bosluklu_adlar(s: _Satir, bilinen):
    """Adın içine boşluk konmuş: en küçük(n)  →  en_küçük(n);  GEÇME NOTU = 50  →  GEÇME_NOTU = 50"""
    for a, b in zip(s.b, s.b[1:]):
        birlesik = f"{a.metin}_{b.metin}"
        if a.tur in (AD, ANAHTAR) and b.tur in (AD, ANAHTAR):
            if birlesik in bilinen:
                yield "TYD0163", birlesik, (a.sutun, s.bitis(b)), {"dogru": birlesik}
            elif birlesik == "arka_plan":
                yield "TYD0152", "arka", (a.sutun, s.bitis(b)), {"yazilan": "arka plan", "dogru": "arka"}
    m = re.match(r"(?:sabit |hesapla )?([^\W\d]\w*(?: \w+)+)\s*=", s.govde())
    if m and not any(x in ANAHTARLAR for x in m[1].split()):
        dogru = m[1].replace(" ", "_")
        yield "TYD0163", dogru, (s.gir + m.start(1), s.gir + m.end(1)), {"dogru": dogru}


def _girintiler(satirlar, n):
    """Satırın başında olabilecek boşluk sayıları (üstündeki satırlara göre)."""
    simdi = _girinti(satirlar[n])
    ust = _komsu(satirlar, n, -1)
    if ust is None:
        return [(0, None)] if simdi else []
    g = _girinti(satirlar[ust])
    olasi = []
    if satirlar[ust].split("--")[0].rstrip().endswith(":"):
        olasi.append((g + 4, ust))
    olasi.append((g, None))
    i = ust
    while i is not None:
        d = _girinti(satirlar[i])
        if d < min(x for x, _ in olasi):
            olasi.append((d, None))
        i = _komsu(satirlar, i, -1)
    if simdi and simdi == g and not satirlar[n].lstrip().startswith(("değilse", "degilse", "olmazsa")):
        olasi = [x for x in olasi if x[0]]          # üstüyle aynı hizada: bloktan çıkarmak yanıltır
    alt = _komsu(satirlar, n, 1)
    if alt is not None and _girinti(satirlar[alt]) % 4 == 0:
        olasi.append((_girinti(satirlar[alt]), None))
    return [(d, b) for d, b in dict(olasi).items() if d != simdi]


def _ekranda_mi(satirlar, n) -> bool:
    """Satır bir pencerenin ya da öğe tanımının içinde mi?"""
    for i in range(n - 1, -1, -1):
        if _icerikli(satirlar[i]) and _girinti(satirlar[i]) == 0:
            return satirlar[i].startswith(("pencere", "Pencere", "öğe"))
    return False


def _adaylar(satirlar, n, bilinen, kaynak) -> List[Aday]:
    s = _Satir(satirlar[n])
    if not s.b:
        return []
    alt = _komsu(satirlar, n, 1)
    blok = alt is not None and _girinti(satirlar[alt]) > s.gir    # altında içeriden satır var
    govde = []                                                    # altındaki blok
    for i in range(n + 1, len(satirlar)):
        if _icerikli(satirlar[i]) and _girinti(satirlar[i]) <= s.gir and govde:
            break
        govde.append(satirlar[i])
    govde = "\n".join(govde)
    r: List[Aday] = []

    def ekle(sira, kod, yeni, yer, degerler=None, **k):
        if yeni != s.metin:
            a = Aday(sira, kod, n, yeni, (yer[0] + 1, max(yer[1], yer[0] + 1) + 1), degerler or {}, **k)
            r.append(a)
            if blok and not yeni.rstrip().endswith(":") and kod != "TYD0107" and "--" not in yeni:
                r.append(Aday(sira, kod, n, yeni.rstrip() + ":", a.yer, a.degerler))

    tum = (s.gir, s.son)
    for kod, yeni, yer, d in _karakterler(s):
        ekle(0, kod, yeni, yer, d)
    if s.gir and s.b[0].metin == "yazdır" and _ekranda_mi(satirlar, n):
        yer = (s.gir, s.bitis(s.b[0]))
        ekle(-1, "TYD0160", s.koy(*yer, "yazı"), yer, sozcuk="yazı")
    for kod, dogru, yer, d in _bosluklu_adlar(s, bilinen):
        ekle(-1, kod, s.koy(*yer, dogru), yer, d)
    for a, t in zip(s.b, s.b[1:-1]):
        if a.tur == YAZI and t.metin == ":":        # puanlar.koy("Can": 60)
            yer = (t.sutun, s.bitis(t))
            ekle(1, "TYD0162", s.koy(*yer, ","), yer)
    for dogru in _python_satiri(s, govde):
        ekle(1, "TYD0152", s.koy(*tum, dogru), tum, {"yazilan": s.b[0].metin, "dogru": dogru})
    for kod, dogru, d in _ice_aktar(s):
        ekle(1, kod, s.koy(*tum, dogru), tum, d, aciklama=None if dogru else "Bu satırı sil")
    for dogru in _tur_ici(satirlar, n, s, kaynak):
        ekle(-1, "TYD0180", s.koy(*tum, dogru), tum, {"dogru": dogru})
    for kod, yazilan, dogru in _baska_yazim(s):
        ekle(1, kod, s.koy(*tum, dogru), tum,
             {"yazilan": yazilan, "dogru": "<>" if yazilan == "eşit değil" else dogru})
    for kod, dogru, d in _koseliler(s, kaynak):
        ekle(1, kod, s.koy(*tum, dogru), tum, d)
    for yer, dogru, kod, d in _sozcukler(s):
        ekle(2, kod, s.koy(*yer, dogru), yer, d, sozcuk=dogru)
    for t, sol, sag in _bitisikler(s):
        yer = (t.sutun, s.bitis(t))
        ekle(3, "TYD0142", s.koy(*yer, f"{sol} {sag}"), yer, {"sol": sol, "sag": sag})
    if s.iki_nokta and len(s.b) > 3 and s.b[1].metin == "=":     # puan = 0:
        ekle(0, "TYD0151", s.metin[:s.b[-1].sutun].rstrip(), (s.b[-1].sutun, s.son), {"yazilan": ":"})
    if not s.iki_nokta:
        ekle(4, "TYD0107", s.koy(s.son, s.son, ":"), (s.b[-1].sutun, s.son))
    else:
        # eğer x > 3 ise:  →  fazla sözcük;  pencere Geri Sayım: ise tırnağı unutulmuş yazıdır
        yazisiz = s.b[0].metin in _YAZI_ALANLAR and s.b[1].tur == AD and s.b[1].metin not in bilinen
        for t in s.b[1:-1][-2:] if not yazisiz else ():
            if t.tur == AD and t.metin not in bilinen:
                yeni = s.metin[:t.sutun].rstrip() + ":"
                ekle(5, "TYD0151", yeni, (t.sutun, s.bitis(t)), {"yazilan": s.metin[t.sutun:s.b[-1].sutun].strip()})
    for dogru in _sira_yanlislari(s):
        ekle(6, "TYD0150", s.koy(*tum, dogru), tum, {"dogru": dogru})
    for kod, yeni, yer in _tirnaklar(s):
        ekle(7, kod, yeni, yer)
    carpi = [t for a, t, b in zip(s.b, s.b[1:], s.b[2:])
             if t.metin in ("x", "X") and _deger_sonu(a) and (_deger_basi(b) or b.metin == "(")]
    if carpi:
        yeni = s.metin
        for t in reversed(carpi):
            yeni = yeni[:t.sutun] + "*" + yeni[s.bitis(t):]
        ekle(8, "TYD0147", yeni, (carpi[0].sutun, s.bitis(carpi[0])))
    m = re.match(r"(yazd[ıi]r)\s*\((.*)\)$", s.govde())
    if m:
        ekle(9, "TYD0149", s.koy(*tum, f"{m[1]} {m[2]}"), tum)
    komutlar = set(re.findall(r"(?m)^\s*(?:komut|def|tür)\s+(\w+)", kaynak)) | set(YERLESIKLER)
    for kod, yeni, yer in _parantezler(s, bilinen, komutlar):
        ekle(10, kod, yeni, yer, {"dogru": yeni.strip()})
    for yeni, yer in _virguller(s):
        ekle(11, "TYD0148", yeni, yer)
    for yeni, yer, ic in _tirnaksizlar(s, bilinen, kaynak):
        ekle(13, "TYD0153", yeni, yer, {"icerik": ic})
    for bosluk, ust in _girintiler(satirlar, n):
        yer = (s.gir, s.son)
        d = {"n": bosluk}
        if ust is not None:
            kod, d = "TYD0155", {"ust": ust + 1, "satir": satirlar[ust].strip(), "n": bosluk}
        else:
            kod = "TYD0004" if bosluk else "TYD0159"
        r.append(Aday(12, kod, n, " " * bosluk + s.metin.lstrip(" \t"),
                      (yer[0] + 1, yer[1] + 1), d,
                      aciklama=f"Satırın başına {bosluk} boşluk koy" if bosluk else "Baştaki boşlukları sil"))
    return r


def _bilinmeyen_sayisi(satir, bilinen) -> int:
    """Satırda programın başka yerinde geçmeyen, hazır da olmayan adlar: az olan düzeltme daha olası."""
    b = _Satir(satir).b
    sayi = 0
    for i, t in enumerate(b):
        if t.tur == AD and t.metin not in bilinen and not (i and b[i - 1].metin == ".") \
                and not (i + 1 < len(b) and b[i + 1].metin == ":" and i + 2 < len(b)):
            sayi += 1
    return sayi


@lru_cache(maxsize=8192)
def _satir_adlari(satir) -> frozenset:
    return frozenset(t.metin for t in belirtecle(satir)[0] if t.tur == AD)


def _adlar(satirlar, haric) -> set:
    return _BILINEN.union(*(_satir_adlari(s) for i, s in enumerate(satirlar) if i != haric))


_TANIM = re.compile(r"\s*(komut|def|tür|öğe|kullan)\b|\s*[^\W\d]\w*\s*=")      # öteki satırların bir düzeltmeyi etkileyen kısmı
_onceki: "OrderedDict[tuple, tuple]" = OrderedDict()      # son bulunan düzeltmeler
_AZAMI_ONCEKI = 200


def _en_iyi(satirlar, n, kalan_is: List[int]) -> Optional[Aday]:
    """_en_iyi_ara'nın sonucu. Yazarken ve Akıllı Düzelt'te aynı yanlış satır defalarca sorulur; çevresi ve
    programdaki adlar aynıysa önceki cevap verilir."""
    bas, son = _pencere(satirlar, n)
    anahtar = (n - bas, tuple(satirlar[bas:son]), frozenset(_adlar(satirlar, -1)),
               tuple(s for i, s in enumerate(satirlar) if not bas <= i < son and _TANIM.match(s)))
    v = _onceki.get(anahtar)
    if v is None:
        eldeki = kalan_is[0]
        a = _en_iyi_ara(satirlar, n, kalan_is)
        if kalan_is[0] > 0:
            _onceki[anahtar] = (a and replace(a, satir=a.satir - bas), eldeki - kalan_is[0])
            while len(_onceki) > _AZAMI_ONCEKI:
                try:
                    _onceki.popitem(last=False)
                except KeyError:            # başka bir iş parçacığı boşaltmış
                    break
        return a
    a, bedel = v
    kalan_is[0] -= bedel                    # sonuç önceki çağrılara göre değişmesin
    return a and replace(a, satir=a.satir + bas)


def _en_iyi_ara(satirlar, n, kalan_is: List[int]) -> Optional[Aday]:
    """`kalan_is[0]`: denetimin tamamında daha çözümlenebilecek harf sayısı."""
    bas, son = _pencere(satirlar, n)
    once = _hatalar("\n".join(satirlar[bas:son]))
    if not once:
        return None
    komsular = [n, _komsu(satirlar, n, -1), _komsu(satirlar, n, 1)] + [bas + t.satir - 1 for t in once[:4]]
    ust = next((i for i in range(n - 1, bas - 1, -1)        # girintisi eksik olan blok başı olabilir
                if _icerikli(satirlar[i]) and _girinti(satirlar[i]) < _girinti(satirlar[n])), None)
    komsular.append(ust)
    komsular.append(next((i for i in range(n - 1, bas - 1, -1)      # bloğun ilk satırı 5 boşlukla başlamış
                          if _icerikli(satirlar[i]) and _girinti(satirlar[i]) % 4), None))
    for i in range(n - 1, bas - 1, -1):             # üstte kapanmamış parantez: komut her_kare(süre:
        disi = _yazi_disi(satirlar[i].split("--")[0], str).split('"')[::2]
        if sum(p.count("(") - p.count(")") for p in disi) > 0:
            komsular.append(i)
            break
    kaynak = "\n".join(satirlar)
    gorulen, hatali = set(), {t.satir for t in once}
    bulunan: List[Tuple[tuple, int, Aday]] = []
    for i in dict.fromkeys(k for k in komsular if k is not None and bas <= k < son):
        if kalan_is[0] <= 0:
            break
        kalan_is[0] -= len(kaynak)
        bilinen = _adlar(satirlar, i)
        for a in _adaylar(satirlar, i, bilinen, kaynak):
            if (i, a.yeni) in gorulen:
                continue
            gorulen.add((i, a.yeni))
            deneme = "\n".join(satirlar[bas:i] + [a.yeni] + satirlar[i + 1:son])
            kalan_is[0] -= len(deneme)
            if kalan_is[0] <= 0:
                break
            kalan = _hatalar(deneme)
            hata = len(kalan)
            if hata >= len(once):
                continue
            if i - bas + 1 not in hatali and any(t.satir == i - bas + 1 for t in kalan):
                continue          # sağlam satırı bozup altındaki bloğu (ve hatasını) yok etmesin
            if i == ust and hata and i - bas + 1 not in hatali and _girinti(a.yeni) != _girinti(satirlar[i]):
                continue          # üstteki sağlam satır ancak bütün hatayı açıklıyorsa suçlanır
            puan = (hata, _bilinmeyen_sayisi(a.yeni, bilinen), _girinti(a.yeni) % 4 != 0,
                    not (_girinti(satirlar[i]) % 4 and _girinti(a.yeni) % 4 == 0), a.sira)
            bulunan.append((puan, len(bulunan), a))
    if not bulunan:
        return None
    bulunan.sort(key=lambda x: x[:2])
    # Birkaç düzeltme de satırı anlaşılır yapıyorsa denetçiye de uyan seçilir: toplam(notlar) / 2
    # ile toplam(notlar / 2) ikisi de yazılabilir ama listeyi bölmek olmaz.
    esit = [a for puan, _i, a in bulunan if puan[:4] == bulunan[0][0][:4]][:_AZAMI_ESIT]
    if len(esit) == 1 or len(kaynak) > _AZAMI_DENETLENEN:
        return esit[0]
    kalan_is[0] -= 2 * len(kaynak) * len(esit)
    return min(esit, key=lambda a: _denetci_hatasi(satirlar, a))


def _denetci_hatasi(satirlar, a: Aday) -> int:
    metin = "\n".join(satirlar[:a.satir] + [a.yeni] + satirlar[a.satir + 1:])
    metin = re.sub(r'(?m)^kullan (python\b|").*$', "", metin)     # başka dosyalar burada okunmaz
    return sum(t.onem == "hata" for t in denetle(cozumle(metin)[0])[1])


def _teshis(a: Aday, eski: str) -> Teshis:
    satir = a.satir + 1
    if a.sozcuk is not None:
        oneri = ((satir, a.yer[0], satir, a.yer[1]), a.sozcuk, f"\"{a.sozcuk}\" yaz")
    else:
        oneri = ((satir, 1, satir, len(eski) + 1), a.yeni, a.aciklama or f"Şöyle yaz: {a.yeni.strip()}")
    return Teshis(a.kod, satir, a.yer[0], satir, a.yer[1], ileti(a.kod, **a.degerler), oneriler=[oneri])


def _altindan(satirlar, t) -> bool:
    """Boş bloğun nedeni altındaki satır mı? (blok başından daha solda ve girintisi 4'ün katı değil)"""
    alt = _komsu(satirlar, t.satir - 1, 1) if t.kod == "TYD0108" else None
    return alt is not None and _girinti(satirlar[alt]) < _girinti(satirlar[t.satir - 1]) \
        and _girinti(satirlar[alt]) % 4 != 0


def onar(kaynak: str) -> Tuple[str, List[Teshis]]:
    """(onarılmış metin, onarılan satırların teşhisleri). Satır sayısı değişmez."""
    satirlar = [s.rstrip("\r") for s in kaynak.split("\n")]
    asil = list(satirlar)
    bulunan: Dict[int, Teshis] = {}
    atla = set()
    kalan_is = [_AZAMI_ISLENEN]
    for _ in range(_AZAMI_ONARIM):
        hata = min((t for t in _hatalar("\n".join(satirlar)) if t.satir - 1 not in atla),
                   key=lambda t: t.satir + 1.5 * _altindan(satirlar, t),
                   default=None)
        if hata is None:
            break
        if kalan_is[0] <= 0:
            break
        n = hata.satir - 1
        a = _en_iyi(satirlar, n, kalan_is)
        if a is None:
            atla.add(n)
            continue
        satirlar[a.satir] = a.yeni
        ilk = bulunan.get(a.satir)
        if ilk is None:
            bulunan[a.satir] = _teshis(a, asil[a.satir])
        else:                           # satırda ikinci bir yanlış: öneri ikisini birden düzeltsin
            ilk.oneriler = [((a.satir + 1, 1, a.satir + 1, len(asil[a.satir]) + 1), a.yeni,
                             f"Şöyle yaz: {a.yeni.strip()}")]
    return "\n".join(satirlar), [bulunan[k] for k in sorted(bulunan)]
