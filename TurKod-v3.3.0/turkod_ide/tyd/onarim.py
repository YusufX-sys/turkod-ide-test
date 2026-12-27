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
from .denetci import YERLESIKLER, YONTEMLER, denetle
from .sozcuk import AD, ANAHTAR, ANAHTARLAR, CIKINTI, GIRINTI, HATA, ISARET, SATIR, SAYI, SON, YAZI, belirtecle
from .teshis import ESANLAM, GEREKMEZ, Teshis, iceren_ad, ileti, oner, yakinlar
from .turkce import ascii_katla, kucuk

# Yanlış yazılmış olabilecek sözcükler: anahtar sözcükler, hazır komutlar ve yalnızca kendi
# yerinde anlam kazananlar.
SOZCUKLER = tuple(dict.fromkeys(
    list(ANAHTARLAR) + list(YERLESIKLER) + list(AS.OGELER) + list(AS.OLAYLAR)
    + ["sözlük", "test", "dene", "sabit", "tür", "ile", "saniyede", "saniye", "sonra", "içerik", "doğrula"]))
_BILINEN = set(SOZCUKLER) | set(AS.TUM_AYARLAR) | set(AS.RENKLER) | set(AS.HIZALAR) | set(AS.DIKEYLER) \
    | set(AS.TEMALAR) | set(ALANLAR) | {"bu", "hata", "python", "bir"}
# tablo, menü, seçim, adım ... programlarda sık kullanılan değer adlarıdır: tablo 5 → tablo = 5
_BILINEN -= set(AS.YAYGIN_OGELER) | set(AS.YAYGIN_AYARLAR)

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
                  "≥": (">=", "TYD0146"), "≤": ("<=", "TYD0146"), "≠": ("<>", "TYD0146"),
                  "&": ("ve", "TYD0146"), "|": ("veya", "TYD0146")}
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
            bosluk = " " * dogru.isalpha()
            yield kod, re.sub(rf" +{dogru} +", f" {dogru} ", s.koy(t.sutun, s.bitis(t), bosluk + dogru + bosluk)) \
                if bosluk else s.koy(t.sutun, s.bitis(t), dogru), (t.sutun, s.bitis(t)), \
                {"yazilan": t.metin, "dogru": dogru}
        if t.metin == ";" and t is s.b[-1] and not any(x.metin == ";" for x in s.b[:-1]):     # a = 5; b = 6;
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


_TANIMLAYAN = ("komut", "tür", "öğe")


def _sozcukler(s: _Satir):
    """(sütun aralığı, doğrusu, kod, değerler): yanlış yazılmış ya da başka dilden gelen sözcükler."""
    if len(s.b) > 2 and s.b[0].tur == AD and s.b[0].metin == s.b[1].metin and s.b[0].metin not in _BILINEN:
        return                                                  # yazılan yazılan + h: = unutulmuş, ad doğru (yazıya değil)
    if s.b[0].metin == "ve":                                    # ve sonuç  →  ver sonuç
        yield (s.b[0].sutun, s.bitis(s.b[0])), "ver", "TYD0141", {"yazilan": "ve", "dogru": "ver"}
    for i, t in enumerate(s.b[:16]):
        if t.tur != AD or t.metin in _BILINEN and t.metin not in ESANLAM or i and s.b[i - 1].metin == ".":
            continue                                            # d.vur(): noktadan sonraki ad TYD sözcüğü değildir
        if i and s.b[i - 1].metin in _TANIMLAYAN:
            continue                                            # komut topla(a, b): adı kullanıcı koyar (toplam değil)
        yer = (t.sutun, s.bitis(t))
        es = ESANLAM.get(t.metin) or ESANLAM.get(kucuk(t.metin))
        if es:
            yield yer, es, "TYD0152", {"yazilan": t.metin, "dogru": es}
        if i and t.metin in ("vey", "vea"):                     # veya'nın bir harfi düşmüş; ve demek değil
            yield yer, "veya", "TYD0141", {"yazilan": t.metin, "dogru": "veya"}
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


# ------------------------------------------------------------------ konuşur gibi yazılmış satırlar
_CAGRI_ICI = r'\((?:[^()"]|"[^"]*"|\((?:[^()"]|"[^"]*")*\))*\)'
_DEGER = rf'"[^"]*"|\d+(?:\.\d+)?|[^\W\d]\w*(?:\.[^\W\d]\w*)*(?:{_CAGRI_ICI})?(?:\.\w+{_CAGRI_ICI})*'
_PARCA = re.compile(rf"\s*({_DEGER}|<=|>=|<>|==|!=|=>|=<|[-+*/%=<>,']|’)")
_SAYILAR = {"sıfır": "0", "bir": "1", "iki": "2", "üç": "3", "dört": "4", "beş": "5", "altı": "6", "yedi": "7",
            "sekiz": "8", "dokuz": "9", "on": "10", "yirmi": "20", "otuz": "30", "elli": "50", "yüz": "100"}
_EKLER = (("n", r"n?[dt][ea]n"), ("k", r"n?[dt][ea]ki"), ("in", r"n?[iıuü]n"), ("e", r"[yn]?[ea]"), ("i", r"[yn]?[iıuü]"))
_KIYAS = re.compile(r"(büyük|fazla|üstünde|üzerinde|küçük|az|altında|eşit|aynı|farklı)(?:(y?s[ea])|(y?ken)|[td][iıuü]r)?$")
_KIYAS_HARFI = {"büyük": "B", "fazla": "B", "üstünde": "B", "üzerinde": "B", "küçük": "K", "az": "K", "altında": "K",
                "eşit": "E", "aynı": "E", "farklı": "F"}
_ISLEC = {"==": "=", "!=": "<>", "=>": ">=", "=<": "<="}
_TERSI = {"=": "<>", "<>": "=", "<": ">=", ">=": "<", ">": "<=", "<=": ">"}
# (parçaların dizilişi, solun sırası, sağın sırası); n: -den, e: -e, l: ile, B/K/E/F: büyük/küçük/eşit/farklı
_DIZILIS = [(re.compile(d), a, b) for d, a, b in (
    (r"dn[BK]E?", 0, 1), (r"nd[BK]E?", 1, 0), (r"n[BK]E?d", -1, 0), (r"d[BK]E?[dne]", 0, -1),
    (r"d[ed]E", 0, 1), (r"dE[de]", 0, 2), (r"dldE", 0, 2), (r"ddlE", 0, 1), (r"dnF|ddF", 0, 1), (r"din[BK]", 0, 1))]
_ISE = r"(?:ise|o zaman|olursa|olduysa|yap|then)"
_ISE_SOZCUKLERI = {"ise", "ıse", "isse", "o", "zaman", "olursa", "olduysa", "yap", "then", "olsun"}
# eğer yaş varsa: tırnağı unutulmuş yazı değil, TYD'de karşılığı olmayan bir soru
_SIFATLAR = {"var", "asal", "sayı", "yazı", "liste", "harf", "rakam", "tam", "ondalık", "geçerli", "büyük", "küçük"}
_TEKRAR = r"(?:(?:hep |sürekli )?(?:tekrarla|tekrar et|tekrar|devam et|dön))"
_IKEN = re.compile(rf"(.+?)\s+(?:(?:iken|olduğu sürece|olduğu müddetçe|oldukça|sürece|kez tekrarla|döngü|döngüsü)(?: {_TEKRAR})?|ise {_TEKRAR}|{_TEKRAR})$")
_OLANA = re.compile(rf"(.+?)\s+(olana|oluncaya|olmadığı)\s+(?:kadar|dek|sürece)(?: {_TEKRAR})?$")


@lru_cache(maxsize=8192)
def _satirdaki_tanimlar(s) -> Tuple[Optional[str], tuple]:
    """(satırda tanımlanan komut ya da tür, ((değerin adı, ilk değeri), ...))"""
    m = re.match(r"\s*(?:sabit |hesapla )?([^\W\d]\w*)\s*=\s*(.*)", s)
    if m:
        return None, ((m[1], m[2]),)
    m = re.match(r"\s*(?:komut|def|öğe|tür)\s+(\w+)\s*(?:\(([^)]*))?", s)
    if m:
        return m[1], tuple((g, "") for g in re.findall(
            r"([^\W\d]\w*)\s*(?::\s*[\w()]+)?\s*(?:=[^,]*)?(?:,|$)", m[2] or ""))
    m = re.search(r"\bher (\w+) için\b", s)
    return None, ((m[1], ""),) if m else ()


class _Cevre:
    """Satırın çevresi: programda tanımlı değerler ve altındaki blok."""

    def __init__(self, satirlar, n, bilinen, govde, blok):
        self.bilinen, self.govde, self.blok = bilinen, govde if blok else "", blok
        self.degerler: Dict[str, str] = {}
        self.komutlar = set()
        self.ekranda = False
        self.oteki = re.sub(r'"[^"\n]*"', '""', "\n".join(satirlar[:n] + satirlar[n + 1:]))
        for i, s in enumerate(satirlar):
            if i != n:
                komut, degerler = _satirdaki_tanimlar(s)
                self.komutlar |= {komut} - {None}
                for ad, deger in degerler:
                    self.degerler.setdefault(ad, deger)

    def tirnakla(self, x) -> str:
        """Tanınmayan sözcük tırnağı unutulmuş bir yazıdır; ama programda ona benzeyen bir ad varsa yazı sayılmaz."""
        adlar = sorted(self.degerler)
        es = next((a for a in adlar if ascii_katla(kucuk(a)) == ascii_katla(kucuk(x))), None)
        return es or (x if oner(x, adlar) or iceren_ad(x, adlar) else f'"{x}"')

    def tek_basina(self, ilk, ad) -> bool:
        """ad öteki satırlarda önünde `ilk` olmadan geçiyor mu? (sayı yaş = 11, sonra yazdır yaş)"""
        return bool(re.search(rf"(?<![\w.])(?<!{ilk} ){ad}(?!\w)", self.oteki)) and f"{ilk} {ad}" not in self.oteki

    def liste_mi(self, ad) -> bool:
        """İçinde gezilebilir mi? (sayı olduğu belli değerler gezilemez)"""
        return ad in self.degerler and not re.match(r"-?\d|sayıya\(|rastgele\(|doğru|yanlış", self.degerler[ad])

    def sayi_mi(self, ad) -> bool:
        return bool(re.match(r"-?\d|sayıya\(|rastgele\(|uzunluk\(", self.degerler.get(ad, "")))

    def kok(self, ad) -> Tuple[str, str]:
        """meyvelerin → (meyveler, in): ek almış ad, programdaki adın kendisi değilse"""
        for i in range(len(ad) - 1, 0, -1) if ad not in self.degerler else ():
            if ad[:i] in self.degerler:
                tur = next((t for t, ek in _EKLER if re.fullmatch(ek, ad[i:])), None)
                if tur:
                    return ad[:i], tur
        return ad, ""

    def govdedeki_yeni_ad(self) -> Optional[str]:
        """Blokta kullanılan ama hiçbir yerde tanımlanmamış tek ad: döngünün değeri olmalı."""
        adlar = []
        for s in self.govde.split("\n"):
            b = _Satir(s).b if s.strip() else []
            for i, t in enumerate(b):
                parcalar = [t.metin] if t.tur == AD else re.findall(r"\{([^\W\d]\w*)\}", t.metin) if t.tur == YAZI else []
                if t.tur == AD and (i and b[i - 1].metin == "." or b[i + 1:] and b[i + 1].metin in ("=", "(")):
                    continue
                adlar += [a for a in parcalar if a not in _BILINEN | self.komutlar and a not in self.degerler]
        return adlar[0] if len(set(adlar)) == 1 else None


def _sozcukleri_duzelt(metin, cevre) -> str:
    """Eğer, EGER → eğer: tırnak dışındaki anahtar sözcükler doğru yazılışıyla."""
    def biri(m):
        if m[0] in cevre.bilinen - _BILINEN:
            return m[0]
        return _YAZILIS.get(ascii_katla(kucuk(m[0])), m[0])
    parcalar = re.split(r'("[^"]*")', metin)
    return "".join(p if i % 2 else re.sub(r"(?<![\w.])[^\W\d]\w*", biri, p) for i, p in enumerate(parcalar))


_YAZILIS = {ascii_katla(k): k for k in list(ANAHTARLAR) + [
    "büyükse", "büyük", "küçükse", "küçük", "eşitse", "eşit", "ise", "olduğu", "sürece", "olana", "kadar", "defa", "kere"]}


def _parcala(metin, cevre) -> Optional[list]:
    """yaş 7'den büyükse  →  [("d", "yaş"), ("n", "7"), ("B", "büyük"), ("i", "ise")]; anlaşılmazsa None.
    d: değer, n / e / k ...: ek almış değer, o: işleç, B K E F: karşılaştırma sözcüğü, i: ise, w: iken, s: öteki"""
    r, yer, metin = [], 0, metin.strip()
    while yer < len(metin):
        m = _PARCA.match(metin, yer)
        if not m:
            return None
        yer, x = m.end(), m[1]
        onceki = r[-1] if r and r[-1][0] == "d" else None
        ek = next((t for t, e in _EKLER if re.fullmatch(e, x)), None)
        k = _KIYAS.match(x)
        if x in "'’":
            r += [("'", "")] if onceki else [("?", x)]
        elif r and r[-1][0] == "'":
            if ek:
                r[-2:] = [(ek, r[-2][1])]
            elif re.fullmatch(r"y?s[ea]", x):
                r[-1] = ("i", "ise")
            else:
                return None
        elif ek and onceki and x not in cevre.degerler:
            r[-1] = (ek, onceki[1])
        elif x in cevre.degerler:
            r.append(("d", x))
        elif k:
            r.append((_KIYAS_HARFI[k[1]], x))
            r += [("i", "ise")] if k[2] else [("w", "iken")] if k[3] else []
        elif re.fullmatch(r"[-+*/%=<>]+|!=", x):
            r.append(("o", _ISLEC.get(x, x)))
        elif x in ("ama", "fakat"):
            r.append(("&", "ve"))
        elif x in ("ve", "veya", "değil", "ile", "ise", "iken", ","):
            r.append(({"ve": "&", "veya": "&", "değil": "N", "ile": "l", "ise": "i", "iken": "w", ",": ","}[x], x))
        elif x in ("değilse", "değilken"):
            r += [("N", "değil"), ("i", "ise") if x == "değilse" else ("w", "iken")]
        elif re.fullmatch(r"(çift|tek)(y?s[ea])?", x) and onceki:
            r[-1:] = [("d", f"{onceki[1]} % 2"), ("o", "="), ("d", "0" if x[0] == "ç" else "1")] + [("i", "ise")] * (x[-1] in "ea")
        elif x in _SAYILAR:
            r.append(("d", _SAYILAR[x]))
        elif x[0] == '"' or x[0].isdigit() or x[-1] == ")" or "." in x or x in ("doğru", "yanlış", "yok"):
            r.append(("d", x))
        elif re.fullmatch(r"(boş|dolu)(y?s[ea])?", x) and onceki and not cevre.sayi_mi(onceki[1]):
            deger = cevre.degerler.get(onceki[1], "")
            r[-1:] = [("d", f"{onceki[1]}.boş_mu()")] if re.match(r'"|girdi\(|liste\(', deger) else \
                [("d", f"uzunluk({onceki[1]})"), ("o", "="), ("d", "0")]
            r += [("N", "değil")] * (x[0] == "d") + [("i", "ise")] * (x[-1] in "ea")
        elif re.fullmatch(r"(pozitif|negatif)(y?s[ea])?|(artı|eksi)ys[ea]", x) and onceki:
            r += [("o", ">" if x[0] in "pa" else "<"), ("d", "0")] + [("i", "ise")] * (x[-1] in "ea")
        elif re.match(r"katı(y?s[ea])?$", x) and [t for t, _x in r[-2:]] == ["d", "in"]:          # 2'nin katıysa
            r[-2:] = [("d", f"{r[-2][1]} % {r[-1][1]}"), ("o", "="), ("d", "0")] + [("i", "ise")] * (x != "katı")
        elif x.startswith("bölün") and [t for t, _x in r[-2:]] == ["d", "e"]:                     # 3'e bölünüyorsa
            r[-2:] = [("d", f"{r[-2][1]} % {r[-1][1]}"), ("o", "<>" if re.search(r"m[üe]", x) else "="), ("d", "0")] \
                + [("i", "ise")] * (x[-2:] in ("sa", "se"))
        elif re.fullmatch(rf"({'|'.join(_SAYILAR)})y?s[ea]", x) and onceki:                       # beşse
            r += [("d", _SAYILAR[re.sub(r"y?s[ea]$", "", x)]), ("i", "ise")]
        elif re.sub(r"y?s[ea]$", "", x) in cevre.degerler and x[-2:] in ("sa", "se"):             # bittiyse
            r += [("d", re.sub(r"y?s[ea]$", "", x)), ("i", "ise")]
        elif re.fullmatch(r"(doğru|yanlış|yok)(y?s[ea])", x):
            r += [("d", re.match("doğru|yanlış|yok", x)[0]), ("i", "ise")]
        elif re.fullmatch(r"(evet|hayır|tamam|var|yok|.*[aeıioöuü]y)s[ea]", x) and onceki:       # cevap evetse
            r += [("s", re.sub(r"y?s[ea]$", "", x)), ("i", "ise")]
        elif re.search(r"[^aeıioöuü]s[ea]$", x) and onceki:
            return None                                         # Bursa mı, "Bur" mu: belli değil
        else:
            ad, tur = cevre.kok(x)
            m = re.fullmatch(rf"({'|'.join(_SAYILAR)})(?:[dt][ea]n|(y?[ea]))", x)
            if not tur and m:                                   # beşten, ona
                ad, tur = _SAYILAR[m[1]], "e" if m[2] else "n"
            r.append((tur or ("d" if ad in cevre.degerler else "s"), ad))
    i = 1
    while i + 1 < len(r):                                       # puan + 1: tek değer
        if r[i] in [("o", c) for c in "-+*/%"] and r[i - 1][0] == "d" and r[i + 1][0] in "dneki":
            r[i - 1:i + 2] = [(r[i + 1][0], f"{r[i - 1][1]} {r[i][1]} {r[i + 1][1]}")]
        else:
            i += 1
    return None if any(t in ("'", "?") for t, _x in r) else r


def _tek_soru(p, ise, cevre, ozne=None) -> Optional[Tuple[str, str, str]]:
    """Bir karşılaştırma: (sol, işleç, sağ). ozne: önceki sorunun solu (7 den büyük ve 12 den küçük)"""
    degil = p and p[-1][0] == "N"
    p = p[:-1] if degil else p
    # cevap evet ise: tanınmayan sözcük tırnağı unutulmuş yazıdır
    if p and p[0][0] == "s" and {t for t, _x in p[1:]} & set("oBKEFn"):
        p = [("d", p[0][1])] + p[1:]                            # daha tanımlanmamış bir ad
    if len(p) >= 2 and p[0][0] == "d" and not p[0][1][0].isdigit() and not cevre.sayi_mi(p[0][1]) \
            and not {t for t, _x in p} & set("BK") and not {x for t, x in p if t == "o"} - {"=", "<>"}:
        p = [p[0]] + [("d", cevre.tirnakla(x)) if t == "s" else (t, x) for t, x in p[1:]]
    if any(t == "d" and x.strip('"') in _SIFATLAR for t, x in p[1:]) and not any(t == "o" for t, _x in p):
        return None
    if ozne and p and (p[0][0] == "o" or re.fullmatch(r"n[BK]E?|eE", "".join(t for t, _x in p))):
        p = [("d", ozne)] + p
    im = "".join(t for t, _x in p)
    sonuc = None
    if im == "dod" and p[1][1] in _TERSI:
        sonuc = p[0][1], p[1][1], p[2][1]
    elif im == "dNd":
        sonuc = p[0][1], "<>", p[2][1]
    elif re.fullmatch("d[BKE]Nd", im):                           # yaş eşit değil 7
        sonuc = p[0][1], {"B": "<=", "K": ">=", "E": "<>"}[im[1]], p[3][1]
    elif im == "dd" and (ise or degil or p[1][1][0] in '"0123456789') and not p[0][1][0].isdigit():
        sonuc = p[0][1], "=", p[1][1]
    else:
        for desen, a, b in _DIZILIS:
            if desen.fullmatch(im):
                islec = "<>" if "F" in im else ">" if "B" in im else "<" if "K" in im else "="
                sonuc = p[a][1], islec + "=" * (islec in "<>" and "E" in im), p[b][1]
                break
    if sonuc and sonuc[2] in ("doğru", "yanlış") and re.match(r'["\d]|girdi\(|sayıya\(', cevre.degerler.get(sonuc[0], "")):
        return None                                             # eğer şifre doğruysa: neye göre doğru?
    if sonuc and degil:
        sonuc = sonuc[0], _TERSI[sonuc[1]], sonuc[2]
    return sonuc


def _soru(metin, cevre, ise=False) -> Optional[Tuple[str, List[Tuple[str, str, str]], str]]:
    """Konuşur gibi yazılmış koşul: (TYD'deki hâli, karşılaştırmaları, sonundaki sözcük: i (ise) / w (iken) / "")"""
    metin = re.sub(r"\b(büyük|küçük) (?:veya|ya da|ve|ya) (?=eşit)", r"\1 ", metin)
    metin = re.sub(r" ?['’]?(?: ?[yn]?[ea])? (?:veya|ya da|ve) daha (büyük|fazla|küçük|az)(\w*)", r" den \1 eşit\2", metin)
    metin = re.sub(r"\b(\d+) ?['’]? ?y?[ea] eşit (?:veya|ya da) (büyük|küçük)", r"\1 den \2 eşit", metin)
    metin = re.sub(r"\b(\w+) ?['’]? ?(?:veya|ya da|ve) (?:(üstü|üzeri)|altı)(?=y?s[ea]\b| |$)",             # 7 ve üzeri
                   lambda m: m[0] if m[1] in _SAYILAR else f"{m[1]} den {'büyük' if m[2] else 'küçük'} eşit", metin)
    metin = re.sub(r"\b(çift|tek) sayı", r"\1", metin)
    metin = re.sub(r"\ben az\b", ">=", re.sub(r"\ben (?:çok|fazla)\b", "<=", metin))
    p = _parcala(re.sub(r"\bya da\b", "veya", metin), cevre)
    if not p:
        return None
    p = [("d", x) if t == "i" and x in cevre.degerler else (t, x) for t, x in p]             # yaşı 7'den büyükse
    if any(t == "i" and x != "ise" for t, x in p):
        return None                                             # 7'yi geçerse
    son = "w" if p[-1][0] == "w" else "i" if any(t == "i" for t, _x in p) else ""
    p = [x for x in (p[:-1] if son == "w" else p) if x[0] != "i"]
    if "".join(t for t, _x in p[:3]) in ("d,n", "d,e"):          # eğer x, 5'ten büyükse
        del p[1]
    if re.fullmatch("dn[BK]E?n[BK]E?", "".join(t for t, _x in p)):          # 7 den büyük 12 den küçükse
        p.insert(3 + (p[3][0] == "E"), ("&", "ve"))
    if any(t in "w," for t, _x in p) or len({x for t, x in p if t == "&"}) > 1:
        return None
    bolumler = [[]]
    for x in p:
        if x[0] == "&":
            bolumler.append([])
        else:
            bolumler[-1].append(x)
    bag = next((f" {x} " for t, x in p if t == "&"), "")
    r, sorular = [], []
    for b in bolumler:
        onceki = sorular[-1] if sorular else None
        if "".join(t for t, _x in b) == "dodod" and {b[1][1], b[3][1]} <= {"<", ">", "<=", ">="}:       # 7 < yaş < 12
            ikisi = [(b[0][1], b[1][1], b[2][1]), (b[2][1], b[3][1], b[4][1])]
            if len(bolumler) > 1:
                return None
            sorular, bag = ikisi, " ve "
            r = [" ".join(x) for x in ikisi]
            break
        if len(b) == 1 and onceki and onceki[1] == "=" and bag == " ve ":
            return None                                         # yaş = 7 ve 9: ikisi birden olamaz
        elif len(b) == 1 and onceki and onceki[1] == "=" and b[0][1][0] in '"0123456789':     # yaş = 7 veya 9
            x = onceki[0], "=", b[0][1]
        elif [t for t, _x in b] == ["s"] and onceki and onceki[1] == "=" and onceki[2][0] == '"':  # Ankara veya İzmir
            x = onceki[0], "=", cevre.tirnakla(b[0][1])
        elif len(b) == 1 and b[0][0] == "d" and b[0][1][0] not in '"0123456789':
            if bag and not re.match(r"doğru|yanlış|değil |.*([<>=]|içerir\(|_mu\()", cevre.degerler.get(b[0][1], b[0][1])):
                return None                                     # x ve y 3'ten büyükse: x'e ne sorulduğu yazılmamış
            r.append(b[0][1])                                   # eğer bitti:
            if (son == "i" or ise) and not cevre.sayi_mi(b[0][1]):
                sorular.append((b[0][1], "=", "doğru"))         # eğer bittiyse:
            continue
        elif [t for t, _x in b] == ["d", "N"] and not cevre.sayi_mi(b[0][1]) and b[0][1][0] not in '"0123456789':
            r.append(f"değil {b[0][1]}")                        # eğer bitti değilse
            sorular.append((b[0][1], "=", "yanlış"))
            continue
        else:
            x = _tek_soru(b, ise or bool(son), cevre, onceki and onceki[0])
        if x is None or b[-1][0] == "N" and any(y[0] == x[0] for y in sorular) and not any(
                c[-1][0] == "N" for c in bolumler[:-1]):
            return None                                         # x > 1 ve x < 10 değilse: değil ikisini birden tersine çevirir
        sorular.append(x)
        r.append(" ".join(x))
    return (bag.join(r), sorular, son) if sorular else None


def _tekil(ad) -> str:
    return ad[:-3] if ad[-3:] in ("ler", "lar") and len(ad) > 4 else ""


def _cogul(ad) -> str:
    unlu = [c for c in ad if c in "aıoueiöü"]
    return ad + ("lar" if unlu and unlu[-1] in "aıou" and ad not in ("harf", "saat", "kalp", "hal", "rol", "gol") else "ler")


_SER = r"(?:\b(\d+)\s*['’]?\s*(?:[şs][ea]r|[ea]r)|\b(ikişer|üçer|beşer|onar))\b"


def _aralik_cumlesi(g, cevre) -> Optional[str]:
    """1'den 10'a kadar i için  →  aralık(1, 10) içindeki her i için:"""
    sayi = r"(\d+|[^\W\d]\w*?)"
    m = re.match(rf"(.*?)\b{sayi}\s*['’]?\s*n?[dt][ea]n(?: başlayıp| başlayarak)?\s+{sayi}\s*['’]?\s*[yn]?[ea](?:\s+(?:kadar|dek|doğru|geri|geriye)\b(.*)|(\s+{_SER}.*|))$", g) \
        or re.match(rf"(.*?)\b{sayi}\s*(?:ile|-)\s*{sayi}\s+aras(?:ı|ında|ındaki)\b(.*)$", g)
    if not m or re.match(r"(değilse |eğer )", g):
        return None
    ilk, son = (_SAYILAR.get(x, x) for x in (m[2], m[3]))
    if any(not x.isdigit() and x not in cevre.degerler for x in (ilk, son)):
        return None
    geri = re.search(r"\bgeri(?:ye)?\b", g)
    if geri and ilk.isdigit() and son.isdigit() and int(ilk) <= int(son):
        return None
    disi = re.sub(r"\b(?:geri|geriye|doğru)\b", " ", f"{m[1]} {m[m.lastindex]}")
    adim = re.search(_SER, disi)
    if adim:
        disi = disi.replace(adim[0], " ")
        adim = adim[1] or {"ikişer": "2", "üçer": "3", "beşer": "5", "onar": "10"}[adim[2]]
    kalan = [x for x in re.findall(r"\w+|[^\w\s=]", disi)
             if x not in ("her", "için", "olan", "bir", "tekrarla", "say", "sayarak", "döngü", "içindeki", "dön", "tüm")]
    if len(kalan) > 1 or kalan and not kalan[0].isidentifier():
        return None
    kalan = [_tekil(x) or x for x in kalan if x != "sayılar" or cevre.govdedeki_yeni_ad()]
    ad = kalan[0] if kalan else cevre.govdedeki_yeni_ad() or ("i" if "i" not in cevre.bilinen else "sayaç")
    ters = bool(geri) or ilk.isdigit() and son.isdigit() and int(ilk) > int(son)
    adim = f", adım: {'-' * ters}{adim or '1'}" if adim or ters else ""
    return f"aralık({ilk}, {son}{adim}) içindeki her {ad} için:"


_HER_DOLGU = {"her", "için", "içindeki", "içinde", "içinden", "bir", "in", "tane", "olan", "bütün", "tüm", "foreach",
              "elemanı", "elemanları", "öğesi", "öğeleri", "listesindeki", "listesinin", "listesinden", "listesi", "hepsi", "tümü", "tamamı"}


def _her_cumlesi(g, cevre) -> Optional[str]:
    """Sırası karışmış her döngüsü: önce liste, sonra değerin adı. Yalnız biri yazılmışsa öbürü programdan bulunur."""
    g = re.sub(r"(?<![\w.])(\d+) ?\.{2,3} ?(\d+)\b", r"aralık(\1, \2)", g)                 # 1..10 içindeki
    g = re.sub(r"\b(\w+) ?['’]? ?(?:n?[dt][ea]ki|n?[iıuü]n)(?= (?:her|içindeki|içinde|hepsi|tümü|tamamı)\b)",       # l nin içindeki, l'deki her
               lambda m: m[1] if cevre.liste_mi(m[1]) else m[0], g)
    b = [m[1] for m in re.finditer(rf"\s*({_DEGER})", g)]
    if "".join(b) != re.sub(r"\s", "", g) and '"' not in g and "(" not in g \
            or not {"her", "için", "foreach", "içindeki"} & set(b):
        return None
    kalan = [x for x in b if x not in _HER_DOLGU]
    adlar = [cevre.kok(x) for x in kalan]

    def gezilir(x):
        return cevre.liste_mi(x) or x.startswith(("aralık(", "liste(")) or x[-1] == ")" and "." in x
    if b[0] == "için" and kalan and re.fullmatch(r"aralık\([^,]*\)", kalan[-1]):
        return None                     # için i aralık(3): TürKod dilinde 0, 1, 2; hangisi istendi, belli değil
    if len(kalan) == 2:
        for i, j in ((0, 1), (1, 0)):
            if gezilir(adlar[i][0]) and kalan[j].isidentifier() and kalan[j] not in _BILINEN | cevre.komutlar \
                    and not (gezilir(kalan[j]) and b[b.index(kalan[j]) - 1:][:1] != ["her"]):
                return f"{adlar[i][0]} içindeki her {kalan[j]} için:"
    if len(kalan) == 1 and kalan[0].startswith("aralık("):                          # aralık(1, 10) için:
        return f"{kalan[0]} içindeki her {cevre.govdedeki_yeni_ad() or 'i'} için:"
    if len(kalan) == 1 and kalan[0].isidentifier() and kalan[0] not in _BILINEN:
        ad = adlar[0][0]
        if cevre.liste_mi(ad) and (_tekil(ad) or cevre.govdedeki_yeni_ad()):          # meyveler için:
            return f"{ad} içindeki her {cevre.govdedeki_yeni_ad() or _tekil(ad)} için:"
        if cevre.liste_mi(_cogul(ad)) and ad not in cevre.degerler:                  # her meyve için:
            return f"{_cogul(ad)} içindeki her {ad} için:"
    return None


def _tekrar_cumlesi(g, cevre) -> Optional[str]:
    """tekrarla 5 kere, 5 kez tekrar et, beş defa  →  5 kez tekrarla:"""
    if re.fullmatch(r"(?:sürekli|hep|durmadan|sonsuza kadar|sonsuz)(?: (?:tekrarla|tekrar et|dön|döngü))?", g):
        return "doğru iken:"
    m = re.fullmatch(rf"(\w+) kadar {_TEKRAR}", g)
    if m and (m[1].isdigit() or cevre.sayi_mi(m[1])):
        return f"{m[1]} kez tekrarla:"
    m = re.fullmatch(rf"(?:(?:kez|kere|defa|{_TEKRAR}) )*({_DEGER}(?:\s*[-+*]\s*(?:{_DEGER}))*)((?: ?(?:kez|kere|defa|sefer|yap|yapılsın|çalıştır|döngü|{_TEKRAR}))*)", g)
    if not m or not re.search(r"\b(kez|kere|defa|sefer|tekrar\w*)\b", g[:m.start(1)] + m[2]):
        return None
    n = _SAYILAR.get(m[1], m[1]) if m[1] not in cevre.degerler else m[1]
    return f"{n} kez tekrarla:" if not n.isidentifier() or n in cevre.degerler else None


def _iken(soru) -> str:
    """x = 5 iken: bir atama gibi okunur; soru parantez ister"""
    return f"({soru}) iken:" if re.match(r"[\w.]+ = ", soru) else f"{soru} iken:"


def _dongu_cumlesi(g, cevre) -> Optional[str]:
    """sayı < 5 olduğu sürece, sayı 5'ten küçükken, sayı 10 olana kadar  →  ... iken:"""
    m = _OLANA.match(re.sub("^tekrarla ", "", g))
    if m:
        if m[1] in cevre.degerler and not cevre.sayi_mi(m[1]) and m[1].isidentifier():
            return f"değil {m[1]} iken:"                        # bitti olana kadar
        s = _soru(m[1], cevre, ise=True)
        if s is None or len(s[1]) != 1 or " " + s[1][0][1] + " " in m[1] and s[1][0][1] != "=":
            return None                                     # sayı < 5 olana kadar: hangisi istendi, belli değil
        sol, islec, sag = s[1][0]
        if islec == "=" and sag in ("doğru", "yanlış"):          # ad boş olana kadar
            return f"değil {sol} iken:" if sag == "doğru" else f"{sol} iken:"
        return _iken(f"{sol} {_TERSI[islec]} {sag}")
    bas = re.match(r"(?:sürece|döngü|iken|tekrarla) (.+)$", g)
    m = _IKEN.match(g)
    if m and m[1] == "doğru":
        return "doğru iken:"
    if bas or m:
        s = _soru((bas or m)[1], cevre, ise=bool(re.search(r"\b(?:olduğu|oldukça|iken|sürece)\b", g[m.end(1):] if m else "")))
        ad = (bas or m)[1]
        if ad.isidentifier() and ad in cevre.degerler and not cevre.sayi_mi(ad):               # bitti olduğu sürece
            return f"{ad} iken:"
        return _iken(s[0]) if s else None
    s = _soru(g, cevre)
    if s and s[2] == "w":                                    # sayı 5'ten küçükken
        return _iken(s[0])
    return None


def _icinde_sorusu(metin, cevre) -> Optional[str]:
    """elma meyveler içindeyse, meyveler içinde "elma" yoksa  →  (değil) meyveler.içerir("elma")"""
    m = re.match(rf"(\w+) ({_DEGER}) içer(?:iyor|ir)(?:sa|se| ise)?$", metin)
    if m and cevre.liste_mi(m[1]):                               # l "elma" içeriyorsa
        return f"{m[1]}.içerir({m[2] if m[2] in cevre.degerler or not m[2].isidentifier() else cevre.tirnakla(m[2])})"
    metin = re.sub(r"\b(\w+?) ?['’]? ?(?:n?[iıuü]n içinde|n?[dt][ea])(?= |yse$|ysa$|$)",         # isimlerde "Ece" varsa
                   lambda m: f"{m[1]} içinde" if cevre.liste_mi(m[1]) else m[0], metin)
    son = r"( ?(?:değilse|değil ise|yoksa|yok ise))?(?:yse| ?ise| varsa| var ise| var)?$"
    m = re.match(rf"({_DEGER}) (\w+) içinde{son}", metin)
    ne, nerede, degil = (m[1], m[2], m[3]) if m else ("", "", "")
    if not m:
        m = re.match(rf"(\w+) içinde ({_DEGER}){son}", metin)
        ne, nerede, degil = (m[2], m[1], m[3]) if m else ("", "", "")
    if not m:                                                    # şehir "A" ile başlıyorsa
        m = re.match(rf"(\w+) ({_DEGER}) ?(?:ile|['’]?l[ea]) (?:(başlı)|biti)yor(?:sa| ise)?$", metin)
        if m and re.match(r'"|girdi\(', cevre.degerler.get(m[1], "")) and not cevre.sayi_mi(m[2]):
            ne = m[2] if m[2] in cevre.degerler or m[2][0] == '"' else cevre.tirnakla(m[2])
            return f"{m[1]}.{'başlıyor_mu' if m[3] else 'bitiyor_mu'}({ne})"
        return None
    nerede = cevre.kok(nerede)[0]
    if not cevre.liste_mi(nerede):
        return None
    ne = ne if ne in cevre.degerler or not ne.isidentifier() else cevre.tirnakla(ne)
    return f"{'değil ' if degil else ''}{nerede}.içerir({ne})"


def _kosul_cumlesi(g, cevre) -> Optional[str]:
    """eğer yaş 7'den büyükse, yaş 9 ise, değilse yaş > 5  →  (değilse) eğer ...:"""
    if re.fullmatch(r"aksi (?:halde|takdirde|durumda)|değil ise", g):
        return "değilse:"
    m = re.match(r"(değilse eğer|yoksa eğer|değilse|yoksa|eğer) (.+)$", re.sub("^şayet ", "eğer ", g))
    if m is None and not cevre.blok:
        return None
    x = _icinde_sorusu(m[2] if m else g, cevre)
    if x:
        return f"{'eğer' if m is None or m[1] == 'eğer' else 'değilse eğer'} {x}:"
    metin = re.sub(rf"(?: {_ISE})+$", "", m[2] if m else g)
    s = _soru(metin, cevre, ise=metin != (m[2] if m else g))
    if s is None or m is None and not (s[2] == "i" or metin != g) or s[2] == "w":
        return None
    return f"{'eğer' if m is None or m[1] == 'eğer' else 'değilse eğer'} {s[0]}:"


def _zamanlayici_cumlesi(g) -> Optional[str]:
    """her 1 saniye, 2 saniyede bir, her saniye  →  her 1 saniyede:"""
    m = re.fullmatch(r"(?:her )?(\d+(?:\.\d+)?|) ?(?:saniyede|saniye|sn)(?: bir)?", g)
    if m and (g.startswith("her ") or g.endswith(" bir")):
        return f"her {m[1] or '1'} saniyede:"
    m = re.fullmatch(r"(?:her )?(\d*) ?dakikada(?: bir)?", g)
    return f"her {int(m[1] or 1) * 60} saniyede:" if m else None


def _cumleler(s: _Satir, cevre):
    """Konuşur gibi yazılmış blok başı satırının TYD'deki karşılığı: (doğrusu, ileti kodu)"""
    if "--" in s.metin or "#" in s.metin:
        return
    g = " ".join(_sozcukleri_duzelt(s.metin.strip(), cevre).split())
    if not g.endswith(":") and not cevre.blok:
        return
    g = g.rstrip(": ;")
    if re.search(r":\s", re.sub(rf'"[^"]*"|{_CAGRI_ICI}', "", g)):
        return                                              # eğer yaş > 7: yazdır "a"
    def kucuk_fark(yeni):                                   # iki nokta, büyük harf, "ise": onların kendi iletisi var
        return kucuk(re.sub(rf"(?: {_ISE})+$", "", g)) == kucuk(yeni.rstrip(":"))
    dogru = _aralik_cumlesi(g, cevre) or _her_cumlesi(g, cevre) or _tekrar_cumlesi(g, cevre) \
        or _dongu_cumlesi(g, cevre) or _zamanlayici_cumlesi(g)
    if dogru:
        if not kucuk_fark(dogru):
            yield dogru, "TYD0150"
        return
    dogru = _kosul_cumlesi(g, cevre)
    if dogru and not kucuk_fark(dogru):
        yield dogru, "TYD0105" if re.search(r"[<>]=?[^<>=&|]*?[<>]", re.split(r"\b(?:ve|veya|ama|fakat)\b", g)[0]) else "TYD0150"


_ARTIRMA = {"artır": "+", "arttır": "+", "artsın": "+", "azalt": "-", "azalsın": "-", "ekle": "+", "çıkar": "-"}


def _deyimler(s: _Satir, cevre):
    """Konuşur gibi yazılmış tek satırlık işler: (doğrusu, ileti kodu)"""
    if "--" in s.metin or "#" in s.metin:
        return
    g = " ".join(_sozcukleri_duzelt(s.metin.strip(), cevre).split()) if '"' not in s.metin else s.metin.strip()
    d = _DEGER
    m = re.match(r"([^\W\d]\w*) +(\1 ?[-+*/%] ?[^=]+)$", s.metin.strip())
    if m and m[1] in cevre.degerler:                                                 # puan puan + 1
        yield f"{m[1]} = {m[2]}", "TYD0150"
    m = re.match(r"ekrana (?:yaz|yazdır|göster|bas) (.+)$", g) or re.match(r"ekrana (.+) (?:yaz|yazdır|göster|bas)$", g) or re.match(r'(?:yazdır|yaz) ?(?::|=(?= ?")) ?(.+)$', g)
    if m:
        yield f"yazdır {m[1]}", "TYD0150"
    m = re.match(r"([^=]+) (?:ver|döndür)$", g)
    if m and s.gir:                                                                  # a + b ver
        yield f"ver {m[1]}", "TYD0150"
    m = re.match(rf"({d})(?: ekrana)? (?:yazdır|yaz|göster|bas)$", g)
    if m and (m[1][0] == '"' or m[1] in cevre.degerler):                            # "Merhaba" yazdır
        yield f"yazdır {m[1]}", "TYD0150"
    m = re.search(r"(?<![\w.])rastgele ?\(?(\d+) ?(?: ile |-|,| ) ?(\d+)(?: aras\w+)?\)?$", g)
    if m and not g.endswith("))"):                                                   # x = rastgele 1 ile 6
        yield f"{g[:m.start()]}rastgele({m[1]}, {m[2]})", "TYD0150"
    m = re.match(r'([^\W\d]\w* = )?(?:sor|soru)(?: ?\( ?| )("[^"]*") ?\)?$', g)
    if m and (m[1] or "cevap" not in cevre.degerler):                                # x = sor("Adın?")
        yield f"{m[1] or 'cevap = '}girdi({m[2]})", "TYD0150"
    m = re.match(r"(\w+) ([^\W\d]\w*) ?= ?(.+?) ?;?$", g)
    if m and m[1] in _TUR_SOZCUGU and m[2] not in _BILINEN and ";" not in _yazi_disi(m[3], str) and (                      # sayı puan = 5
            _TUR_SOZCUGU[m[1]] or m[2] in cevre.degerler or cevre.tek_basina(m[1], m[2])):
        yield f"{m[2]} = {m[3]}", "TYD0150"
    g = re.sub(r"\b(\w+) listes(?:ine|inden)\b", lambda m: m[1] if m[1] in cevre.degerler else m[0], g)
    yalin = re.sub(r"\b([^\W\d]\w*) ?(?:['’] ?| )(?:y?[eaiıuü]|n?[dt][ea]n)(?= )",
                   lambda m: m[1] if m[1] in cevre.degerler else m[0], g)
    m = re.match(rf"({d}) (?:({d}) )?({'|'.join(_ARTIRMA)})(?: ({d}))?$", yalin)
    if m and not (m[2] and m[4]):                                                    # puanı 1 artır, l ekle 4
        ikisi = [m[1]] + [x for x in (m[2], m[4]) if x]
        hedefler = [x for x in ikisi if cevre.kok(x)[0] in cevre.degerler]
        hedef = next((x for x in hedefler if cevre.degerler[cevre.kok(x)[0]].startswith("liste(")), (hedefler or [None])[0])
        kalan = [x for x in ikisi if x is not hedef]
        if hedef is not None and (kalan or m[3] not in ("ekle", "çıkar")):
            ad, islec = cevre.kok(hedef)[0], _ARTIRMA[m[3]]
            miktar = _SAYILAR.get(kalan[0], kalan[0]) if kalan else "1"
            if re.match(r"liste\(|\[", cevre.degerler[ad]) and m[3] in ("ekle", "çıkar"):
                yield f"{ad}.{m[3]}({miktar})", "TYD0150"
            elif re.match(r"-?\d|sayıya\(", cevre.degerler[ad]) and miktar[0] != '"':
                yield f"{ad} = {ad} {islec} {miktar}", "TYD0150"
    m = re.match(rf"([^\W\d]\w*) ?(?:= ?({d}) olsun|(?:= ?)?([-+*/]) ?=? ?({d}))$", g)
    if m and m[2]:                                                                   # puan = 10 olsun
        yield f"{m[1]} = {m[2]}", "TYD0150"
    elif m and m[1] in cevre.degerler and "=" in g:                                  # puan =+ 1, puan + = 1
        yield f"{m[1]} = {m[1]} {m[3]} {m[4]}", "TYD0150"
    m = re.match(r"(.*)\bgirdi ([^\W\d]\w*(?: \w+)*\??)$", g)
    if m and m[2].split()[0] not in cevre.bilinen:                                    # ad = girdi Adın ne?
        yield f'{m[1]}girdi("{m[2]}")', "TYD0161"
    m = re.match(rf"([^\W\d]\w*) ?(?::=?|olsun|eşittir|eşit)? ?({d})(?: olsun)?$", g)
    if m and m[1] in cevre.bilinen - _BILINEN - cevre.komutlar and m[1] + m[2] != g \
            and not (g == f"{m[1]} {m[2]}" and m[2] in cevre.degerler):               # puan 5, puan: 5 (puan can değil)
        yield f"{m[1]} = {_SAYILAR.get(m[2], m[2])}", "TYD0150"
    m = re.match(rf"([^\W\d]\w*)\.(\w+) ((?:{d})(?: ?, ?(?:{d}))?)$", g)
    if m and m[1] in cevre.degerler and any(tip.get(m[2], (0, 0))[1] == 1 + ("," in _yazi_disi(m[3], str)) for tip in YONTEMLER.values()):
        yield f"{m[1]}.{m[2]}({m[3]})", "TYD0161"                                     # l.ekle 5
    m = re.match(r"([^\W\d]\w*)(?:[?!]+|((?:-\w+)+)) ?=(?!=) ?(.+)$", g)
    if m and not (m[2] and {m[1], *m[2][1:].split("-")} <= cevre.bilinen):            # puan? = 3, en-iyi = 5
        yield f"{m[1]}{(m[2] or '').replace('-', '_')} = {m[3]}", "TYD0150"
    m = re.match(rf"((?:sabit )?[^\W\d]\w*) = ((?:{d})(?: ?, ?(?:{d}))+)$", g)
    if m and not re.fullmatch(r"\d+,\d+", m[2]):                                      # l = 1, 2, 3
        yield f"{m[1]} = liste({m[2]})", "TYD0150"
    m = re.match(r"komut (\w+)(?: ([^\W\d]\w*(?:(?: ?, ?| )[^\W\d]\w*)*))? ?:?$", g)
    if m and cevre.blok and m[1] not in _BILINEN:                                     # komut topla a, b:
        yield f"komut {m[1]}({', '.join(re.findall(r'[^ ,]+', m[2] or ''))}):", "TYD0150"
    for m in re.finditer(r"(?<![\w.\"])([^\W\d]\w*) (?=[\w\"])", re.sub(r'"[^"]*"', lambda x: '"' + "_" * (len(x[0]) - 2) + '"', g)):
        ad = m[1]                                                                     # x = girdi "Adın?"
        if ad in cevre.degerler or ad not in cevre.komutlar and ad not in YERLESIKLER or g[:m.start()].endswith(("komut ", "tür ", "öğe ")):
            continue
        cok = ad in cevre.komutlar or YERLESIKLER[ad][1] != 1
        v = re.match(rf"(?:{d})(?: ?, ?(?:{d}))*" if cok else d, g[m.end():])
        if v and v[0] not in ANAHTARLAR:
            yield f"{g[:m.start()]}{ad}({v[0]}){g[m.end() + v.end():]}", "TYD0161"
    if re.search(r'\bsözlük\((?:.*[(,])?\s*(?:"[^"]*"|\d+) ?= ?', g):                  # sözlük("Ece" = 90)
        yield re.sub(r'("[^"]*"|(?<=[(, ])\d+) ?= ?', r"\1: ", g), "TYD0150"
    for m in re.finditer(r'(?<![\w."])([^\W\d]\w*)\.(\d+)\b', g):                      # yazdır l.1
        if cevre.liste_mi(m[1]) and not re.match(r'"|girdi\(', cevre.degerler[m[1]]):
            yield f"{g[:m.start()]}{m[1]}.öğe({m[2]}){g[m.end():]}", "TYD0150"
    m = re.match(r"(.*[\w\")] ?\* ?)%(\d+(?:\.\d+)?)$", g)                             # fiyat * %20
    if m:
        yield f"{m[1]}{m[2]} / 100", "TYD0150"
    if re.match(r"(yazdır|ver) .*[\w)\"] ?=$", g):                                    # yazdır 5 + 3 =
        yield g.rstrip("= "), "TYD0157"


# sayı puan = 5: başka dillerden kalan sözcük; doğru olanlar değer adının başında olamaz
_TUR_SOZCUGU = {"değişken": True, "var": True, "let": True, "const": True, "int": True, "string": True, "float": True, "sayı": False,
                "yazı": False, "metin": False, "değer": False, "liste": False}
_HESAP_SOZCUGU = {"bölü": "/", "çarpı": "*", "kere": "*", "artı": "+", "eksi": "-"}


def _hesap_isaretleri(s: _Satir, cevre):
    """10 bölü 2  →  10 / 2;  6 : 2  →  6 / 2  (12:30 saattir, dokunulmaz)"""
    sozler = [t for a, t, b in zip(s.b, s.b[1:], s.b[2:]) if t.metin in _HESAP_SOZCUGU and t.metin not in cevre.degerler
              and _deger_sonu(a) and (_deger_basi(b) or b.metin == "(")]
    if len(sozler) > 1:                                          # 10 bölü 2 artı 3
        yeni = s.metin
        for t in reversed(sozler):
            yeni = yeni[:t.sutun] + _HESAP_SOZCUGU[t.metin] + yeni[s.bitis(t):]
        yield yeni, (sozler[0].sutun, s.bitis(sozler[-1])), "TYD0150", {}
    for a, t, b in zip(s.b, s.b[1:], s.b[2:]):
        if not (_deger_sonu(a) and (_deger_basi(b) or b.metin == "(")):
            continue
        yer = (t.sutun, s.bitis(t))
        if t.metin in _HESAP_SOZCUGU and t.metin not in cevre.degerler:
            dogru = _HESAP_SOZCUGU[t.metin]
            yield s.koy(*yer, dogru), yer, "TYD0147" if dogru == "*" else "TYD0167" if dogru == "/" else "TYD0146", \
                {"yazilan": t.metin, "dogru": dogru}
        bosluklu = s.bitis(a) < t.sutun and s.bitis(t) < b.sutun
        saat = re.fullmatch(r"\d{1,2}:[0-5]\d", f"{a.metin}:{b.metin}") and not bosluklu
        if t.metin == ":" and SAYI in (a.tur, b.tur) and all(x.tur == SAYI or cevre.sayi_mi(x.metin) for x in (a, b)) and not saat \
                and (s.b[0].metin in ("yazdır", "ver") | cevre.degerler.keys() or s.b[1].metin == "=") \
                and "(" not in s.metin[:t.sutun] and not (s.b[1:] and s.b[1].tur == AD and s.b[1].metin not in cevre.degerler):
            yield s.koy(*yer, "/"), yer, "TYD0167", {}


_AYAR_ESANLAM = {"yazı_rengi": "renk", "rengi": "renk", "yazı_boyutu": "boyut", "boyutu": "boyut", "arka_plan": "arka",
                 "arkaplan": "arka", "en": "genişlik", "genişliği": "genişlik", "yüksekliği": "yükseklik"}


def _ayar_listesi(metin, ayarlar) -> Optional[str]:
    """boyut: 28 ve mavi renk  →  boyut 28, renk mavi; tanınmayan bir şey varsa None"""
    b = [m[1] for m in re.finditer(rf"\s*({_DEGER}|[:=,]|-(?=\d))", metin)]
    if "".join(b) != re.sub(r"\s+", "", metin) and '"' not in metin or "-" in b:
        return None
    r, bekleyen = [], None                                        # bekleyen: adı arkadan gelen değer (28 boyut)
    i = 0
    while i < len(b):
        x = b[i] if b[i] in ayarlar else _AYAR_ESANLAM.get(b[i], b[i])
        i += 1
        if x in (",", "ve", "ile"):
            continue
        if x not in ayarlar:
            if bekleyen is not None or x in (":", "="):
                return None
            bekleyen = x
            if x in AS.RENKLER and "renk" in ayarlar and (b[i:i + 1] or [","])[0] in (",", "ve", "ile"):
                r.append(f"renk {x}")                             # ile mavi
                bekleyen = None
            continue
        if bekleyen is not None:
            r.append(f"{x} {bekleyen}")
            bekleyen = None
            continue
        if b[i:i + 1] and b[i] in ":=":
            i += 1
        deger = b[i] if i < len(b) and b[i] not in (",", "ve", "ile") and b[i] not in ayarlar else None
        if ayarlar[x] == "bayrak" and deger not in ("doğru", "yanlış"):
            deger = None
        elif deger is None and ayarlar[x] not in ("bayrak", "süre"):
            return None
        i += deger is not None
        r.append(x if deger is None else f"{x} {deger}")
    return ", ".join(r) if r and bekleyen is None else None


def _oge_ayarlari(s: _Satir, cevre):
    """yazı "a" boyut 28  →  yazı "a" ile boyut 28: (doğrusu, ile unutulmuş mu)"""
    ilk = s.b[0].metin
    ayarlar = AS.PENCERE_AYARLARI if ilk == "pencere" else AS.OGELER[ilk][2] if ilk in AS.OGELER else None
    if ayarlar is None:
        return
    son = s.b[-1].sutun if s.iki_nokta else s.son
    bas = next((i for i, t in enumerate(s.b) if i and t.tur == AD and t.metin == "ile"), None)
    if bas is None:
        i = next((i for i, t in enumerate(s.b) if t.tur == AD and t.metin in ayarlar and t.metin not in cevre.degerler
                  and i > (AS.OGELER.get(ilk, ("yazı",))[0] is not None)), None)
        if i is None:
            return
        once, kalan = s.metin[:s.b[i].sutun].rstrip(" ,"), s.metin[s.b[i].sutun:son]
    else:
        once, kalan = s.metin[:s.b[bas].sutun].rstrip(), s.metin[s.bitis(s.b[bas]):son]
    duzgun = _ayar_listesi(kalan, ayarlar)
    if duzgun:
        yield f"{once} ile {duzgun}{':' if s.iki_nokta else ''}", bas is None


def _adli_girdiler(s: _Satir, bilinen):
    """oyun.ekran("A", genişlik 600)  →  genişlik: 600"""
    derinlik, yerler = 0, []
    for once, a, b in zip(s.b, s.b[1:], s.b[2:]):
        derinlik += {"(": 1, ")": -1}.get(once.metin, 0)
        if derinlik > 0 and once.metin in ("(", ",") and a.tur == AD and _deger_basi(b) and b.tur != AD \
                and a.metin not in bilinen - _BILINEN:              # kare(n 1): arada bir işaret unutulmuş
            yerler.append(s.bitis(a))
    if yerler:
        yeni = s.metin
        for y in reversed(yerler):
            yeni = yeni[:y] + ":" + yeni[y:]
        yield yeni, (yerler[0] - 1, yerler[0])


# "Az kaldı"", bakiye   ""Merhaba": tırnak iki kez yazılmış
_FAZLA_TIRNAK = re.compile(r'(?<=[^\s"(,=])""(?=\s*(?:[,)+]|$))|(?<![\w"!?.])""(?=\w)')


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
        if t.tur not in (AD, HATA, SAYI) or t.metin in bilinen or t.metin == s.b[0].metin:      # puan = puan  10
            continue
        kalan = s.metin[t.sutun:s.son]
        if s.b[0].metin not in _YAZI_ALANLAR | {"yazdır", "ver"} and re.search(
                r'[^<>=!]=[^=]|\bdeğilse\b|\byazdır ["\w]', kalan):
            continue                                    # en-iyi = 5, x = a > 3 ise 1 değilse 2: yazı değil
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
                    and not (t.tur == SAYI and ("," in ic or ":" in ic and "(" in s.metin[:t.sutun] or re.fullmatch(r"[\d.\s*/%+-]+", ic))):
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


def _unutulan_acilis(s: _Satir) -> Optional[int]:
    """a + b) / 2: ) işaretinden sonra bölünüyor ya da çarpılıyor; toplama önce yapılacak, ( unutulmuş. ( konacak yer."""
    acik, bolum = [], 0                                        # bolum: hesabın başladığı belirteç
    for i, t in enumerate(s.b):
        if t.metin == "(":
            acik.append(i)
        elif t.metin == ")" and acik:
            acik.pop()
        elif t.metin == ")":
            if i + 1 == len(s.b) or s.b[i + 1].metin not in ("*", "/", "%"):
                return None
            derin, islecler = 0, set()
            if s.b[bolum].tur == AD and bolum + 1 < i and _deger_basi(s.b[bolum + 1]) and s.b[bolum + 1].metin not in ("(", "-"):
                bolum += 1                                     # yazı a + b) / 2: ilk sözcük öğenin adı
            for a, b in zip(s.b[bolum:i], s.b[bolum + 1:i]):
                derin += {"(": 1, ")": -1}.get(a.metin, 0)
                if not derin and _deger_sonu(a):
                    islecler.add(b.metin)
            return s.b[bolum].sutun if islecler & {"+", "-"} and not islecler & {"*", "/", "%"} else None
        elif not acik and (t.tur == ANAHTAR or t.metin in (",", "=", "<", ">", "<=", ">=", "<>")):
            bolum = i + 1
    return None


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
        y = _unutulan_acilis(s)
        if y is not None:                                       # ver a + b) / 2  →  ver (a + b) / 2
            yield "TYD0161", s.koy(y, y, "("), (y, s.bitis(s.b[-1]))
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
    bas, _bosluk, kalan = m[1].partition(" ") if m else ("", "", "")
    if m and not (bas in _TUR_SOZCUGU and (_TUR_SOZCUGU[bas] or kalan in bilinen)) and not any(x in ANAHTARLAR for x in m[1].split()):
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
    cevre = _Cevre(satirlar, n, bilinen, govde, blok)
    satir = (s.gir, len(s.metin.rstrip()))
    for kod, yazilan, dogru in _baska_yazim(s):
        ekle(-1, kod, s.koy(*tum, dogru), tum,
             {"yazilan": yazilan, "dogru": "<>" if yazilan == "eşit değil" else dogru})
    for dogru, kod in list(_cumleler(s, cevre)) + list(_deyimler(s, cevre)):
        ekle(0, kod, s.metin[:s.gir] + dogru, satir, {"dogru": dogru, "yazilan": "="})
    for yeni, yer, kod, d in _hesap_isaretleri(s, cevre):
        ekle(0, kod, yeni, yer, {**d, "dogru": d.get("dogru") if kod == "TYD0146" else yeni.strip()})
    for yeni, ile_yok in _oge_ayarlari(s, cevre):
        ekle(0 if ile_yok else 12, "TYD0168" if ile_yok else "TYD0150", yeni, tum, {"dogru": yeni.strip()})
    for yeni, yer in _adli_girdiler(s, bilinen):
        ekle(12, "TYD0150", yeni, yer, {"dogru": yeni.strip()})
    m = re.match(r"\s*(?:#+|//+)\s*(.*)", s.metin)
    if m:
        ekle(0, "TYD0169", f"{s.metin[:s.gir]}-- {m[1]}".rstrip(), tum, {"dogru": f"-- {m[1]}".strip()})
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
            silinen = [x for x in s.b if t.sutun <= x.sutun < s.b[-1].sutun]
            if s.b[0].metin in _KOSULLU and not {x.metin for x in silinen} <= _ISE_SOZCUKLERI:
                continue                                        # eğer şehir boşsa: silinirse başka bir soru olur
            if t.tur == AD and t.metin not in bilinen and not any(
                    x.tur in (SAYI, YAZI) or _KIYAS.match(x.metin) for x in silinen):
                yeni = s.metin[:t.sutun].rstrip() + ":"
                ekle(5, "TYD0151", yeni, (t.sutun, s.bitis(t)), {"yazilan": s.metin[t.sutun:s.b[-1].sutun].strip()})
    for dogru in _sira_yanlislari(s):
        ekle(6, "TYD0150", s.koy(*tum, dogru), tum, {"dogru": dogru})
    fazla = _FAZLA_TIRNAK.search(s.metin) if s.metin.count('"') % 2 and '\\"' not in s.metin else None
    if fazla:
        yeni = s.koy(fazla.start(), fazla.end(), '"')
        ekle(0, "TYD0150", yeni, (fazla.start(), fazla.end()), {"dogru": yeni.strip()})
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
        if t.tur == AD and t.metin not in bilinen and not (i and b[i - 1].metin in (".", *_TANIMLAYAN)) \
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
            if hata >= len(once) and not (                   # iki noktası eksik; altındaki satırda da ayrı bir yanlış var
                    a.kod == "TYD0107" and i == n and once[0].satir == i - bas + 1
                    and all(t.satir > i - bas + 1 for t in kalan)):
                continue
            if i - bas + 1 not in hatali and any(t.satir == i - bas + 1 for t in kalan):
                continue          # sağlam satırı bozup altındaki bloğu (ve hatasını) yok etmesin
            if i < n and i - bas + 1 not in hatali and _Satir(satirlar[i]).iki_nokta and not _Satir(a.yeni).iki_nokta:
                continue          # x < 5 iken:  →  x < "5 iken:"  olunca altındaki yanlış yalnızca görünmez olur
            if i == ust and hata and i - bas + 1 not in hatali and _girinti(a.yeni) != _girinti(satirlar[i]):
                continue          # üstteki sağlam satır ancak bütün hatayı açıklıyorsa suçlanır
            if _girinti(a.yeni) > _girinti(satirlar[i]) \
                    and any(t.satir == k - bas + 1 for k in _saranlar(satirlar, i, _girinti(a.yeni)) for t in kalan):
                continue          # anlaşılmayan satırın altında içeri kayan satıra hiç bakılmaz: yanlışı düzelmiş değildir
            puan = (hata, _bilinmeyen_sayisi(a.yeni, bilinen), _girinti(a.yeni) % 4 != 0,
                    not (_girinti(satirlar[i]) % 4 and _girinti(a.yeni) % 4 == 0), a.sira)
            bulunan.append((puan, len(bulunan), a))
    if not bulunan:
        return _iki_yanlis(satirlar, n, bas, son, len(once), kalan_is)
    bulunan.sort(key=lambda x: x[:2])
    # Birkaç düzeltme de satırı anlaşılır yapıyorsa denetçiye de uyan seçilir: toplam(notlar) / 2
    # ile toplam(notlar / 2) ikisi de yazılabilir ama listeyi bölmek olmaz.
    esit = [a for puan, _i, a in bulunan if puan[:4] == bulunan[0][0][:4]][:_AZAMI_ESIT]
    if len(esit) == 1 or len(kaynak) > _AZAMI_DENETLENEN:
        return esit[0]
    kalan_is[0] -= 2 * len(kaynak) * len(esit)
    return min(esit, key=lambda a: _denetci_hatasi(satirlar, a))


def _saranlar(satirlar, n, gir):
    """gir kadar içeriden başlasa n. satırı içine alacak satırlar, içten dışa"""
    i = _komsu(satirlar, n, -1)
    while i is not None and gir:
        if _girinti(satirlar[i]) < gir:
            gir = _girinti(satirlar[i])
            yield i
        i = _komsu(satirlar, i, -1)


def _iki_yanlis(satirlar, n, bas, son, once, kalan_is) -> Optional[Aday]:
    """Aynı satırda bir sözcük yanlışı ve bir yanlış daha: YAZDIR "Toplam:" TOPLAM"""
    if re.match(r"\s*(for|while|if|elif|def|class|import|from)\b", satirlar[n]) \
            or re.match(rf"\s*{_TEKRAR} {_TEKRAR}\s*:", satirlar[n]):
        return None                                             # başka dilin satırı: _python_satiri karar verdi
    bilinen, bulunan = _adlar(satirlar, n), []
    ilkler = [a for a in _adaylar(satirlar, n, bilinen, "\n".join(satirlar)) if a.sozcuk is not None and a.sira == 2
              and len(a.degerler.get("yazilan", "...")) > 2]     # l de yoksa: "de" yanlış yazılmış bir sözcük değil
    for ilk in ilkler[:4]:
        yeni = satirlar[:n] + [ilk.yeni] + satirlar[n + 1:]
        for a in _adaylar(yeni, n, bilinen, "\n".join(yeni)):
            if a.kod in ("TYD0004", "TYD0155", "TYD0159") or any(
                    ilk.sozcuk in y for y in re.findall(r'"[^"]*"', a.yeni)):
                continue                                        # düzelen sözcük yazıya dönüşüyorsa ikisi de tahmindir
            deneme = "\n".join(satirlar[bas:n] + [a.yeni] + satirlar[n + 1:son])
            kalan_is[0] -= len(deneme)
            if kalan_is[0] <= 0:
                break
            kalan = _hatalar(deneme)
            if len(kalan) < once and all(t.satir != n - bas + 1 for t in kalan):
                puan = (len(kalan), _bilinmeyen_sayisi(a.yeni, bilinen), a.sira)
                bulunan.append((puan, len(bulunan), replace(ilk, yeni=a.yeni, sozcuk=None)))
    return min(bulunan, key=lambda x: x[:2])[2] if bulunan else None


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


def _bosluklu_adlari_birlestir(satirlar) -> Dict[int, Teshis]:
    """en yüksek = 5, sonra yazdır en yüksek: ad geçtiği her satırda birleşir (satirlar değişir)."""
    r: Dict[int, Teshis] = {}
    adlar, sozcukler = set(), sorted(ANAHTARLAR)
    for x in satirlar:
        m = re.match(r"\s*(?:sabit |hesapla )?([^\W\d]\w*(?: \w+)+)\s*=(?!=).*[^:\s]\s*$", x)
        parcalar = m[1].split() if m else []
        if parcalar and parcalar[0] in _TUR_SOZCUGU and any(re.search(rf"\S.*(?<![\w.]){m[1]}(?!\w)", y) for y in satirlar):
            del parcalar[0]                                     # yazı rengi = "mavi", sonra yazdır yazı rengi
        if m and sum(bool(re.search(rf"(?<![\w.]){m[1]}(?!\w)", y)) for y in satirlar) > 1 and not any(
                a in _BILINEN or a in ESANLAM or kucuk(a) in ANAHTARLAR or oner(a, sozcukler) for a in parcalar):
            adlar.add(m[1])                                     # Eğer kalan = 0, hesala kat = 2: ad değil
    for i, x in enumerate(satirlar) if adlar and _hatalar("\n".join(satirlar)) else ():
        for ad in sorted(adlar, key=len, reverse=True):
            desen = rf"(?<![\w.]){ad}(?!\w)"
            yeni = _yazi_disi(satirlar[i].split("--")[0], lambda p: re.sub(desen, ad.replace(" ", "_"), p))
            if yeni != satirlar[i].split("--")[0]:
                yer = re.search(desen, x)
                yeni += satirlar[i][len(satirlar[i].split("--")[0]):]
                satirlar[i] = yeni
                yer = (yer.start() + 1, yer.end() + 1) if yer else (1, len(x) + 1)
                r[i] = _teshis(Aday(0, "TYD0163", i, yeni, yer, {"dogru": ad.replace(" ", "_")}), x)
    return r


def _buyuk_harfli_sozcukler(satirlar) -> Dict[int, Teshis]:
    """EĞER TOPLAM > 5:  ve altında  YAZDIR "a": tek tek düzelince öteki hâlâ yanlış olduğundan ikisi birden
    küçültülür (satirlar değişir)."""
    r: Dict[int, Teshis] = {}
    adlar = {ad for x in satirlar for komut, degerler in [_satirdaki_tanimlar(x)]
             for ad in [komut, *(d[0] for d in degerler)]}
    for x in satirlar:                                          # Ver: sayı, Kutu(Ver: 3), ... olarak Ver
        b = _Satir(x).b if x != x.lower() else []
        adlar |= {t.metin for once, t, sonra in zip([None] + b, b, b[1:] + [None]) if once and once.metin == "olarak"
                  or sonra and (sonra.metin == "=" or sonra.metin == ":" and sonra is not b[-1])}
    for i, x in enumerate(satirlar):
        b = _Satir(x).b if _icerikli(x) and x != x.lower() else []
        yanlis = [t for once, t in zip([None] + b, b) if t.tur == AD and t.metin != kucuk(t.metin) and t.metin not in adlar
                  and (kucuk(t.metin) in ANAHTARLAR or kucuk(t.metin) == "yazdır") and (once is None or once.metin != ".")]
        for t in reversed(yanlis):
            satirlar[i] = satirlar[i][:t.sutun] + kucuk(t.metin) + satirlar[i][t.sutun + len(t.metin):]
        if yanlis:
            t = yanlis[0]
            r[i] = _teshis(Aday(0, "TYD0140", i, satirlar[i], (t.sutun + 1, t.sutun + len(t.metin) + 1),
                                {"yazilan": t.metin, "dogru": kucuk(t.metin)},
                                sozcuk=kucuk(t.metin) if len(yanlis) == 1 else None), x)
    return r


def onar(kaynak: str) -> Tuple[str, List[Teshis]]:
    """(onarılmış metin, onarılan satırların teşhisleri). Satır sayısı değişmez."""
    satirlar = [s.rstrip("\r") for s in kaynak.split("\n")]
    asil = list(satirlar)
    bulunan = {**_buyuk_harfli_sozcukler(satirlar), **_bosluklu_adlari_birlestir(satirlar)}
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


# ------------------------------------------------------------------ onarılamayan satır: ne yapılacağını anlat
_YOL = {
    "not": "Kendine not yazarken önüne -- konur, {yazilan} değil: {dogru}",
    "değilse": "Bu değilse boşta kaldı. Üstünde, onunla aynı hizada başlayan bir eğer olmalı.",
    "tek_satır": "{bas}: kendi satırında durur; yapılacak iş alt satıra, 4 boşluk içeriden yazılır.",
    "tıklanınca": "tıklanınca: ayrı bir satıra yazılır. Önce {oge}: yaz; altına 4 boşluk içeriden tıklanınca: koy; "
                  "yapılacak işi de onun altına, 4 boşluk daha içeriden yaz.",
    "olana_kadar": "Burada iken kullanılır; iken, sorduğun şey doğru oldukça tekrarlar. {soru} oldukça tekrarlasın "
                   "istiyorsan {iken} yaz. {soru} olunca dursun istiyorsan {tersi} yaz.",
    "tekrarla": "Kaç kez tekrarlanacağını başa yaz: 5 kez tekrarla:  Durmadan tekrarlasın istiyorsan: doğru iken:",
    "her": "Hangi listenin içinde gezeceğini başa yaz: {ornek}",
    "arasında": "İki sayının arasında mı diye şöyle sorulur: {dogru}  Böyle yazınca iki uç da ({a} ve {b}) içinde sayılır.",
    "tersi": "Bir sorunun bütününü tersine çevirmek için parantez içine al, başına değil koy: {dogru}",
    "ikisi_birden": "{ad} aynı anda hem {a} hem {b} olamaz. Biri yeterse veya kullan: {dogru}",
    "iç_komut": "{ad} komutu başka satırların içinde kalmış. komut satırı en solda başlar, hiçbir şeyin içine yazılmaz; onu "
                "altındakilerle birlikte dışarı al.",
    "değiştir": "İki değerin yerini değiştirmek için birini önce kenara koy, alt alta yaz: {dogru}",
    "virgül": "İki soru virgülle ayrılmaz. İkisi de doğru olmalıysa araya ve koy, biri yeterse veya: {dogru}",
    "soru": "Bu bir soru. Bir kez sormak için başına eğer koy: eğer {soru}:  Doğru oldukça tekrarlamak için sonuna "
            "iken koy: {iken}",
    "neyle": "Neyle karşılaştırılacağını da yaz: {ornek}",
    "say": "Sayarak ilerlemek için şöyle yazılır: {dogru}",
    "karşılaştır": "\"{bulunan}\" yazan yeri anlayamadım. eğer'den sonra bir soru yazılır; sorarken =, <, >, <=, >= "
                   "kullan: eğer puan >= 90:",
    "gerekmez": "{yazilan} gerekmez; {neden}",
    "sözcük": "\"{ad}\" TYD'nin kendi sözcüklerinden; başka bir ad seç.",
    "bölme": "Bölme işareti tek eğik çizgidir: /  Şöyle yaz: {dogru}",
    "noktalı": "Her iş kendi satırına yazılır. ; işaretini sil, ondan sonrasını alt satıra yaz.",
    "ayrı_satır": "Her iş kendi satırına yazılır. {bas} burada kalsın, {is_} alt satıra yazılsın.",
    "komutsuz": "{ad} adında bir komut bulamadım. Komutu önce tanımla; bu satırdan yukarıya komut {ad}({girdi}): yaz, "
                "yapacağı işi altına 4 boşluk içeriden koy.",
    "çizgili": "Adların içinde - olmaz (çıkarma sanılır); burada da şöyle yaz: {dogru}",
    "sayma": "1'den {n}'e kadar saymak için şöyle yaz: aralık(1, {n}) içindeki her {i} için:  0'dan başlayıp {n} kez "
             "dönmek için: aralık(0, {son}) içindeki her {i} için:",
    "yan_yana": "Birkaç şeyi yan yana yazdırmak için araya ve değil virgül konur: {dogru}",
    "tek_tek": "Bir satırda tek değer verilir. Bunları alt alta yaz: {dogru}",
    "seçim": "Bir değeri soruya göre seçmek için eğer kullan. Önce eğer {soru}: yaz, altına 4 boşluk içeriden {ad} = {a} "
             "koy. Sonra değilse: yaz, altına {ad} = {b} koy.",
    "üs": "Bir sayıyı kendisiyle birkaç kez çarpmak için programın başına kullan matematik yaz, sonra: "
          "matematik.üs({a}, {b})",
    "nokta": "{ad} için virgül değil nokta kullanılır: {dogru}",
    "ok": "Değer <- ile değil = ile verilir: {dogru}",
    "rakamla": "Adlar rakamla başlamaz; rakamı sona al: {dogru}",
    "oyunda_basma": "tıklanınca düğmeli pencereler içindir. Oyunda fareyle ya da parmakla basmak için şöyle yaz: "
                    "komut ekrana_basılınca(x, y):  Bir nesneye basılınca: komut nesneye_basılınca(nesne):",
    "pencerede": "{ad} yalnızca pencerenin içinde olur. Önce pencere \"Başlık\": yaz, bu satırı onun altına 4 boşluk "
                 "içeriden koy.",
    "pencere": "\"{bulunan}\" yazan yeri anlayamadım. Ayarlar başlıktan sonra ile konarak, aralarına virgülle yazılır: "
               "pencere \"Başlık\" ile genişlik 300, yükseklik 200:",
    "öğe_ayarı": "\"{bulunan}\" yazan yeri anlayamadım. Ayarlar ile konarak, aralarına virgülle yazılır: {ornek}",
    "blok": "\"{bulunan}\" yazan yeri anlayamadım. Altında başka satırlar olan bir satır şunlardan biri gibi yazılır: "
            "eğer puan > 5:  5 kez tekrarla:  puan < 5 iken:",
    "atama": "\"{bulunan}\" yazan yeri anlayamadım. = işaretinin sağına tek bir değer ya da hesap yazılır: "
             "puan = 5 + 3",
    "deyim": "\"{bulunan}\" yazan yeri anlayamadım. Bir satırda tek iş olur; ekrana yazmak için yazdır \"Merhaba\", "
             "bir değer vermek için puan = 5 yaz.",
    "yarım": "Satır yarım kalmış; {isaret} sağına bir değer yaz.",
    "adsız": "= işaretinin soluna değerin adını yaz: puan = 5",
    "yüzde": "Bir sayının yüzde 20'si şöyle bulunur: sayı * 20 / 100",
    "bekle": "Beklemek için programın başına kullan tarih yaz, sonra: tarih.bekle({sure})",
    "bilinmeyen": "\"{ad}\" diye bir komut bilmiyorum. Ekrana yazmak için yazdır \"Merhaba\", bir değer vermek için "
                  "puan = 5 yazılır.",
    # program anlaşılıyor ama satırdaki yanlışın çaresi denetçinin söylediğinden daha belli
    "başlangıç": "\"{ad}\" daha bir değer almamış. {yer} başlangıç değerini yaz: {ad} = {deger}",
    "başka_sayaç": "\"{ad}\" daha bir değer almamış. {eski} demek istediysen burada da {eski} yaz: {dogru}  Ayrı bir "
                   "değerse {yer} şunu yaz: {ad} = {deger}",
    "liste_artı": "Bir listenin bütününe sayı eklenmez. Listeye yeni bir öğe koymak için {liste}.ekle({x}) yaz. Listedeki "
                  "her sayıya {x} eklemek için hepsini tek tek al: {liste} içindeki her {i} için:",
    "liste_yazı": "Yazı ile liste + ile birleşmez. İkisini yan yana göstermek için araya virgül koy: {dogru}",
    "ve_veya": "{bag} sözcüğünün iki yanına da tam bir soru yazılır: {dogru}",
    "yöntem": "{ad} şöyle yazılır: {dogru}",
    "yerinde": "{ad} cevap vermez, listenin kendisini değiştirir. Önce ayrı bir satıra {dogru} yaz, sonra {liste} "
               "adını kullan.",
    "rakamla_yaz": "\"{ad}\" bir sayıysa rakamla yaz: {n}  Bir yazıysa çift tırnak içine al: \"{ad}\"",
    "tanımsız": "\"{ad}\" adında bir şey bulamadım. Adı yukarıdaki satırlarda yazdığın gibi yaz ya da önce ona bir "
                "değer ver: {ad} = 5",
    "matematik": "{ad} matematik kitaplığında. Programın başına kullan matematik yaz, sonra: matematik.{ad}(...)",
    "sözlükten": "Sözlükteki bir şeyi almak için al kullan: {dogru}",
    "rastgele_öğe": "Listeden rastgele bir şey seçmek için şöyle yaz: {dogru}",
    "rastgele": "rastgele iki sayı ister, en küçüğü ve en büyüğü: rastgele(1, 6)",
    "öğe": "Listedeki bir şeyi sırasıyla almak için öğe kullan: {dogru}",
    "listeye": "Listeye yeni bir şey koymak için ekle kullan: {dogru}",
    "çıkar": "Listeden bir şey silmek için çıkar kullan: {dogru}",
    "çıkar_sıra": "Listeden bir şey silmek için çıkar kullan. İçindeki {n} silinsin istiyorsan {liste}.çıkar({n}), "
                  "{n}. sıradaki silinsin istiyorsan {liste}.çıkar({liste}.öğe({n})) yaz.",
    "koy": "Listedeki ya da sözlükteki bir şeyi değiştirmek için koy kullan: {dogru}",
    "soruldu": "girdi ile sorulan cevap yazıdır, onunla hesap yapılmaz. {satir}. satırı şöyle yaz: {dogru}",
    "komutun_içinde": "\"{ad}\" yalnızca {komut} komutunun içinde bilinir. Dışarıda kullanmak için o komutun sonuna "
                      "ver {ad} yaz, burada da komutun cevabını kullan: {komut}(...)",
    "ters": "Ad solda, değer sağda durur: {dogru}",
}
# Çözümleyicinin yalnızca nerede takıldığını söyleyen iletileri
_TAKILDI = {"TYD0001", "TYD0100", "TYD0107", "TYD0139", "TYD0202", "TYD0501", "TYD0534"}
_KOSULLU = ("eğer", "değilse")


def _alt_alta(s: _Satir, cevre, bas, is_, disi) -> Optional[str]:
    """eğer x > 3: yazdır "a" değilse: yazdır "b"  →  dört satır; altında zaten blok varsa öneri yok"""
    ic = " " * (s.gir + 4)
    d = re.search(r"\s+değilse\s*:?\s*(?=\S)", disi)
    if d and re.match(r"eğer\b", disi[d.end():]) or d and " değilse" in disi[d.end():]:
        return None
    if d:
        is_ = f"{is_[:d.start()]}\n{s.metin[:s.gir]}değilse:\n{ic}{is_[d.end():]}"
    return None if cevre.blok else f"{s.metin[:s.gir]}{bas}:\n{ic}{is_}"


# a = 5 b = 6: iki değer tek satırda
_IKI_ATAMA = re.compile(r"((?:sabit )?[^\W\d]\w* ?=(?!=) ?(?:\"_*\"|[\w.]+(?:\([^()]*\))?)) ([^\W\d]\w* ?=(?!=) ?[^=]+)$")


def _yol_goster(s: _Satir, cevre, t) -> Optional[Tuple[str, dict, Optional[str]]]:
    """Onarılamayan satır için (_YOL anahtarı, değerleri, varsa satırın yerine yazılacak metin)"""
    ham = s.metin.strip()
    disi = re.sub(r'"[^"]*"', lambda m: '"' + "_" * (len(m[0]) - 2) + '"', ham)
    m = re.match(rf"(.*(?:^|[ (=,])({_DEGER})) ?// ?({_DEGER})\)*$", ham)
    if m and all(x.isdigit() or x in cevre.degerler for x in (m[2], m[3])):                       # 7 // 2
        return "bölme", {"dogru": re.sub(r" ?// ?", " / ", ham)}, None
    m = re.match(r"pencere ?(?:= ?(?:\w+\.)?(Tk)|\.(mainloop|title|geometry)) ?\((.*)\)$", ham)
    if m:                                                       # pencere = Tk(), pencere.mainloop()
        baslik = m[3] if re.fullmatch(r'"[^"]*"', m[3]) else '"Başlık"'
        neden = f"başlık pencere sözcüğünün yanına yazılır: pencere {baslik}:" if m[2] == "title" else GEREKMEZ[m[1] or m[2]]
        return "gerekmez", {"yazilan": ham, "neden": neden}, None
    parcalar = _yazi_disi(ham.rstrip(" ;"), lambda x: x.replace(";", "\n")).split("\n")
    if len(parcalar) > 1 and all(x.strip() for x in parcalar) and not cevre.blok and not s.iki_nokta:
        return "noktalı", {}, None
    m = re.search(r"#|(?<!:)//|/\*", disi)
    if m and re.search(r"[^\W\d]|^\s*$", ham[m.end():] if m.start() else ""):
        metin = ham[m.end():].strip(" #/*")
        return "not", {"yazilan": m[0], "dogru": f"{ham[:m.start()]}-- {metin}".strip()}, None
    ilk, bulunan = s.b[0].metin, s.metin[t.sutun - 1:t.bitis_sutun - 1].strip() if t.satir == t.bitis_satir else ""
    g = " ".join(_sozcukleri_duzelt(ham, cevre).split())
    m = re.match(r"için ([^\W\d]\w*) (?:için |içinde )?aralık ?\( ?(\d+) ?\)", g)
    if m and int(m[2]) > 1:
        return "sayma", {"i": m[1], "n": m[2], "son": int(m[2]) - 1}, None
    if ilk in ("değilse", "degilse") and "önce bir" in t.ileti:
        return "değilse", {}, None
    m = re.match(r"((?:eğer|değilse|\w[^:]*(?:iken|tekrarla|için)|tıklanınca)\b[^:]*?)\s*(:)\s*(\S.*)$", disi) \
        or re.match(r"(tıklanınca)()\s+(\S.*)$", disi)
    if m:
        bas = ham[:m.end(1)]
        return "tek_satır", {"bas": bas}, _alt_alta(s, cevre, bas, ham[m.start(3):], disi[m.start(3):])
    if not cevre.ekranda:
        yapilan = r"((?:yazdır|ver|dur|sonraki)\b.*|\w+ ?[=(].*)$"
        m = re.match(rf"((?:değilse )?eğer .+?s[ea]) {yapilan}", disi)
        dogru = _kosul_cumlesi(" ".join(ham[:m.end(1)].split()), cevre) if m else None
        if dogru:                                               # eğer yaş 5 ten büyükse yazdır "a"
            return "tek_satır", {"bas": dogru[:-1]}, _alt_alta(s, cevre, dogru[:-1], ham[m.start(2):], disi[m.start(2):])
        for desen, yeni in ((rf"((?:değilse )?eğer .+?) ise:? {yapilan}", r"\1"),               # eğer x = 5 ise yazdır "a"
                            (rf"(\w+) (?:kez|kere|defa) tekrarla {yapilan}", r"\1 kez tekrarla"),
                            (rf"(\w+) (?:kez|kere|defa) {yapilan}", r"\1 kez tekrarla"),          # 2 kez yazdır "a"
                            (r"(\w+) (?:kez|kere|defa) (.+) (?:yazdır|yaz)$", r"\1 kez tekrarla")):   # 2 kez "a" yazdır
            m = re.match(desen, disi)
            if m:
                bas, is_ = re.sub(r"^(\w+)$" if "kez" in yeni else r"^(.+)$", yeni, ham[:m.end(1)]), ham[m.start(2):]
                if desen.endswith("(?:yazdır|yaz)$"):
                    is_ = f"yazdır {ham[m.start(2):m.end(2)]}"
                return "tek_satır", {"bas": bas}, _alt_alta(s, cevre, bas, is_, disi[m.start(2):])
    m = re.match(r"(\w+ = .*?\S) (yazdır .+)$", disi)
    if m and not s.iki_nokta and not cevre.blok:                 # puan = 70 yazdır puan
        return "ayrı_satır", {"bas": ham[:m.end(1)], "is_": ham[m.start(2):]}, None
    m = _IKI_ATAMA.match(disi)
    if m and not s.iki_nokta and not cevre.blok:                 # a = 5 b = 6
        return "ayrı_satır", {"bas": ham[:m.end(1)], "is_": ham[m.start(2):]}, \
            f"{s.metin[:s.gir]}{ham[:m.end(1)]}\n{s.metin[:s.gir]}{ham[m.start(2):]}"
    m = re.match(r"([^\W\d]\w*) ?, ?([^\W\d]\w*) ?(\(.*\))$", ham)
    if m and any(m[2] in tip for tip in YONTEMLER.values()):     # l,ekle(2)
        return "nokta", {"ad": m[2], "dogru": f"{m[1]}.{m[2]}{m[3]}"}, f"{s.metin[:s.gir]}{m[1]}.{m[2]}{m[3]}"
    m = re.match(r"(.+?)\s+(tıklanınca|değişince|gönderilince)\s*:?$", disi)
    if m and ilk in AS.OGELER:
        return "tıklanınca", {"oge": ham[:m.end(1)]}, None
    g = g.rstrip(": ;")
    m = _OLANA.match(g)
    if m:
        x = _soru(m[1], cevre, ise=True)
        if x and len(x[1]) == 1:
            sol, islec, sag = x[1][0]
            return "olana_kadar", {"soru": x[0], "iken": _iken(x[0]), "tersi": _iken(f"{sol} {_TERSI[islec]} {sag}")}, None
    m = re.search(r"\b(\d+)\s*['’]?\s*[yn]?[ea] (?:kadar|dek)(?: say| git)?$", g)
    if m and not g.startswith(_KOSULLU):
        adim = re.search(r"\b(\d+) ?['’]?(?:[şs][ea]r|[ea]r)\b", g)
        aralik = f"aralık(0, {m[1]}, adım: {adim[1]})" if adim else f"aralık(1, {m[1]})"
        return "say", {"dogru": f"{aralik} içindeki her {cevre.govdedeki_yeni_ad() or 'i'} için:"}, None
    m = re.match(r"(.+?) (?:olduğunda|olunca|ise)(?: dur| yap| tekrarla)?$", g)
    x = _soru(m[1], cevre, ise=True) if m and not g.startswith(_KOSULLU) else None
    if x:                                                       # puan < 5 olduğunda
        return "soru", {"soru": x[0], "iken": _iken(x[0])}, None
    if re.fullmatch(rf"{_TEKRAR}(?: {_TEKRAR})?|döngü", g):
        return "tekrarla", {}, None
    if t.kod == "TYD0534" and re.search(r"\b(saniye|dakika|saat|salise|sn)", g):
        return None
    m = re.search(r"\b([^\W\d]\w*) için$", g)
    if m and cevre.liste_mi(m[1]):                                                                 # bütün l için
        return "her", {"ornek": f"{m[1]} içindeki her {cevre.govdedeki_yeni_ad() or 'öğe'} için:"}, None
    m = re.match(r"(?:her|için) (?:bir )?([^\W\d]\w*)\b", g) or re.match(r"([^\W\d]\w*) için$", g) \
        or re.search(r"\bher (?:bir )?([^\W\d]\w*)(?: için)?$", g)
    if m and (g.startswith(("her ", "için ")) or g.endswith(" için") or " her " in g):
        ad = m[1] if m[1] not in ANAHTARLAR else "öğe"
        listeler = [x for x, v in cevre.degerler.items() if re.match(r"liste\(|aralık\(|sözlük\(", v)]
        return "her", {"ornek": f"{listeler[0] if len(listeler) == 1 else _cogul(ad)} içindeki her {ad} için:"}, None
    onek = re.match(r"(değilse eğer|değilse|eğer) (.+)$", g)
    if onek:
        eger = "eğer" if onek[1] == "eğer" else "değilse eğer"
        m = re.fullmatch(rf"(.+?)(?: ise)? {_TEKRAR}", onek[2])
        x = _soru(m[1], cevre) if m else None
        if x:                                                                                      # eğer a > 3 ise tekrarla
            return "soru", {"soru": x[0], "iken": _iken(x[0])}, None
        p = _parcala(onek[2].replace("arasındaysa", "arasında"), cevre) or []
        im = "".join(x[0] for x in p if x[0] not in "iw")
        if re.fullmatch(r"d[dne][lo&]?[dne]s", im) and p[[x[0] for x in p].index("s")][1] in ("arasında", "arası"):
            a, b = p[1][1], [x for x in p if x[0] in "dne"][2][1]
            return "arasında", {"dogru": f"{eger} {p[0][1]} >= {a} ve {p[0][1]} <= {b}:", "a": a, "b": b}, None
        m = re.fullmatch(r"(.+) (?:değilse|değil(?: ise)?)", onek[2])
        x = _soru(m[1], cevre) if m else None
        if x:                                                   # x > 1 ve x < 10 değilse
            return "tersi", {"dogru": f"{eger} değil ({x[0]}):"}, None
        x = _ikisi_birden(onek[2], cevre)
        if x:
            return "ikisi_birden", {**x, "dogru": f"{eger} {x['dogru']}:"}, None
        if "," in im:
            x = _soru(re.sub(r"\s*,\s*", " ve ", onek[2]), cevre)
            if x:
                return "virgül", {"dogru": f"{eger} {x[0]}:"}, None
        kiyas = [x[0] for x in p if x[0] in "BKEF"]
        m = re.match(r"([^\W\d][\w.]*) ?(<=|>=|<>|<|>|=)$", onek[2])
        if m:
            return "neyle", {"ornek": f"{eger} {m[1]} {m[2]} 10:"}, None
        if len(kiyas) == 1 and im in ("d" + kiyas[0], kiyas[0] + "d"):
            ad = next(x[1] for x in p if x[0] == "d")
            return "neyle", {"ornek": f"{eger} {ad} {dict(B='>', K='<', E='=', F='<>')[kiyas[0]]} 10:"}, None
        m = re.search(r"\w+['’]\w*", disi)
        if t.kod == "TYD0107" and m and s.metin.rstrip().endswith(":"):         # 'nin katıysa: tırnak sanıldı
            return "karşılaştır", {"bulunan": m[0]}, None
        return ("karşılaştır", {"bulunan": bulunan}, None) if bulunan and t.kod != "TYD0107" else None
    m = re.search(rf"({_DEGER})\s*(?:\^|\*\s?\*)\s*({_DEGER})", ham)
    if m:
        return "üs", {"a": m[1], "b": m[2]}, None
    m = re.match(r"(\d+)([^\W\d]\w*)\s*=", ham)
    if m:
        return "rakamla", {"dogru": f"{m[2]}{m[1]}{ham[m.end(2):]}"}, None
    sozcuk = next((x.metin for x in s.b if x.tur == ANAHTAR and x.metin in cevre.degerler), None)
    if sozcuk and t.kod == "TYD0100":                           # değil = 5, sonra yazdır değil + 1
        return "sözcük", {"ad": sozcuk}, None
    if t.kod == "TYD0202" and s.b[1:] and s.b[1].metin == "=" or t.kod == "TYD0001" or sozcuk:
        return None
    m = re.match(r"([^\W\d]\w*) = (.+?) ise (.+) değilse (.+)$", g)
    if m:
        x = _soru(m[2], cevre)
        return "seçim", {"ad": m[1], "soru": x[0] if x else m[2], "a": m[3], "b": m[4]}, None
    m = re.match(r"((?:[^\W\d]\w* ?, ?)+[^\W\d]\w*) ?=(?!=) ?(.+)$", g)
    if m:                                                       # a, b = 1, 2  (a, b = b, a sırayla yazılamaz)
        sol, sag = [x.strip() for x in m[1].split(",")], [x.strip() for x in _girdilere_bol(m[2])]
        if len(sol) == 2 and sag == sol[::-1]:                  # a, b = b, a
            return "değiştir", {"dogru": f"yedek = {sol[0]}  {sol[0]} = {sol[1]}  {sol[1]} = yedek"}, None
        uyar = len(sol) == len(sag) and not any(re.search(rf"\b{x}\b", m[2]) for x in sol)
        return "tek_tek", {"dogru": "  ".join(f"{a} = {b}" for a, b in zip(sol, sag if uyar else "1234567"))}, None
    if t.kod == "TYD0100" and any(x.metin == "tıklanınca" for x in s.b[:2]) and not cevre.ekranda \
            and re.search(r"(?m)^kullan oyun", cevre.oteki):    # tıklanınca:   ya da   top tıklanınca:
        return "oyunda_basma", {}, None
    if ilk in set(AS.OGELER) | set(AS.OLAYLAR) and s.b[1:] and s.b[1].metin not in ("=", ".") and t.kod == "TYD0100" \
            and not cevre.ekranda and ilk not in cevre.degerler:
        return "pencerede", {"ad": ilk}, None
    if t.kod == "TYD0501":
        return None
    if t.kod == "TYD0107":
        return None
    x = _soru(g, cevre) if (s.iki_nokta or cevre.blok) and re.search(r"[<>=]", g) else None
    if x and not x[2]:
        return "soru", {"soru": x[0], "iken": _iken(x[0])}, None
    if re.search(r"\d ?%$", g):                                 # 100 - 20%
        return "yüzde", {}, None
    m = re.search(r"([-+*/%=<>(,])$|\b(ve|veya|değil)$", g)
    if m and not s.iki_nokta:                                   # puan =
        return "yarım", {"isaret": f"{m[1]} işaretinin" if m[1] else f"{m[2]} sözcüğünün"}, None
    if ham[0] == "=":
        return "adsız", {}, None
    if re.search(r"%\d", disi):
        return "yüzde", {}, None
    if not bulunan:
        return None
    m = re.match(r"(\d+(?:\.\d+)?) (?:saniye|sn) bekle$", g)
    if m and not cevre.ekranda:
        return "bekle", {"sure": m[1]}, None
    if s.b[0].tur == AD and s.b[1:] and s.b[1].metin not in ("=", ".", "(") and not s.iki_nokta and not cevre.blok \
            and ilk not in cevre.bilinen | cevre.komutlar and ilk not in _BILINEN:
        if ilk == "bekle" and not cevre.ekranda:
            return "bekle", {"sure": s.b[1].metin if s.b[1].tur == SAYI else "3"}, None
        return "bilinmeyen", {"ad": ilk}, None
    if ilk == "pencere":
        return "pencere", {"bulunan": bulunan}, None
    if ilk in AS.OGELER and cevre.ekranda and t.kod != "TYD0534":
        ornek = {"düğme": 'düğme "Tamam" ile renk mavi, kalın', "resim": 'resim "kedi.png" ile genişlik 100, yükseklik 80'}
        return "öğe_ayarı", {"bulunan": bulunan, "ornek": ornek.get(ilk, 'yazı "Merhaba" ile boyut 28, renk mavi')}, None
    if s.iki_nokta or cevre.blok:
        return "blok", {"bulunan": bulunan}, None
    return "atama" if re.match(r"(?:sabit )?\w+ =(?!=)", g) else "deyim", {"bulunan": bulunan}, None


def _ikisi_birden(metin, cevre) -> Optional[dict]:
    """yaş = 7 ve 9, yaş 7 ve 9 ise: bir değer aynı anda iki şeye eşit olamaz"""
    x = _soru(re.sub(rf"(?: {_ISE})+$", "", metin).replace(" ve ", " veya "), cevre, ise=True) if metin.count(" ve ") == 1 else None
    if x and len(x[1]) == 2 and x[1][0][:2] == x[1][1][:2] and x[1][0][1] == "=" and _soru(metin, cevre, ise=True) is None:
        return {"ad": x[1][0][0], "a": x[1][0][2], "b": x[1][1][2], "dogru": x[0]}
    return None


def _ic_komut(satirlar, n) -> Optional[str]:
    """n. satırı içine alan ya da kendisi olan, sola dayalı başlamayan komutun adı (türün komutları değil)"""
    ad, gir, i = None, _girinti(satirlar[n]) + 1, n
    while i is not None:
        if _girinti(satirlar[i]) < gir:
            gir = _girinti(satirlar[i])
            m = re.match(r"\s+komut (\w+)", satirlar[i])
            ad = m[1] if m else ad
            if ad and re.match(r"tür\b", satirlar[i]):
                return None
        i = _komsu(satirlar, i, -1) if gir else None
    return ad


def _cevre_kur(satirlar, n) -> Tuple[_Satir, _Cevre]:
    s, alt = _Satir(satirlar[n]), _komsu(satirlar, n, 1)
    blok = alt is not None and _girinti(satirlar[alt]) > s.gir
    son = next((i for i in range(n + 1, len(satirlar)) if _icerikli(satirlar[i]) and _girinti(satirlar[i]) <= s.gir),
               len(satirlar))
    c = _Cevre(satirlar, n, _adlar(satirlar, n), "\n".join(satirlar[n + 1:son]), blok)
    c.ekranda = _ekranda_mi(satirlar, n)
    return s, c


_UYE_ESANLAM = {"boyut": "uzunluk", "boy": "uzunluk", "length": "uzunluk", "size": "uzunluk", "len": "uzunluk",
                "büyük_harf": "büyük", "büyüt": "büyük", "upper": "büyük", "küçük_harf": "küçük", "küçült": "küçük",
                "lower": "küçük"}


def _komutun_icinde(satirlar, n, ad) -> Optional[str]:
    """ad yalnızca bir komutun içinde değer aldıysa ve n. satır o komutun dışındaysa komutun adı"""
    komut, icinde = None, set()
    for i, s in enumerate(satirlar):
        if _icerikli(s) and not _girinti(s):
            m = re.match(r"komut (\w+)", s)
            komut = m[1] if m else None
        if i == n:
            buradaki = komut
        if re.match(rf"\s*{re.escape(ad)}\s*=(?!=)", s):
            icinde.add(komut)
    return next(iter(icinde)) if len(icinde) == 1 and None not in icinde and buradaki not in icinde else None


def degismeyen_sayac(satirlar, ad) -> List[str]:
    """puan = 0 ... skor = skor + 5 ... yazdır puan: skor hiç okunmuyor, gösterilen puan ise hiç değişmiyor.
    Belki ikisi aynı değerdir; başa skor = 0 koymak programı düzeltmez."""
    yalin = [re.sub(r'"[^"]*"', lambda m: " ".join(re.findall(r"\{[^}]*\}", m[0])), s).split("--")[0] for s in satirlar]

    def gecen(a):
        return [i for i, s in enumerate(yalin) if re.search(rf"(?<![\w.]){re.escape(a)}(?!\w)", s)]

    def verilen(a, i):
        return re.match(rf"\s*{re.escape(a)}\s*=(?!=)", yalin[i])

    def eklenen(a, i):
        return re.match(rf"\s*{re.escape(a)}\s*\.\s*(ekle|ekle_başa|koy)\s*\(", yalin[i])
    kendi = gecen(ad)
    if not kendi or not all(verilen(ad, i) or eklenen(ad, i) for i in kendi):
        return []
    r = []
    # oyuncular = liste(...) ... oyuncu.ekle("Naz"): oyuncu hiç okunmuyor; boş bir liste daha açmak işe yaramaz
    kap = next((m for m in (eklenen(ad, i) for i in kendi) if m), None)
    if kap:
        tur = "sözlük" if kap[1] == "koy" else "liste"
        for i, s in enumerate(yalin[:kendi[0]]):
            m = re.match(rf"\s*([^\W\d]\w*)\s*=\s*{tur}\s*\(", s)
            if m and m[1] != ad and m[1] not in r and any(j != i and not eklenen(m[1], j) for j in gecen(m[1])):
                r.append(m[1])
        return r
    if any('"' in satirlar[i] for i in kendi):                       # metin = "" ... yazı_ = yazı_ + "*"
        for i, s in enumerate(satirlar[:kendi[0]]):
            m = re.match(r'([^\W\d]\w*)\s*=\s*"[^"{]*"\s*$', s)
            if m and m[1] != ad:
                oteki = [j for j in gecen(m[1]) if j != i]
                if any(re.match(r"\s*(yazdır|yazı)\b", yalin[j]) for j in oteki) and not set(oteki) & set(kendi) \
                        and not any(verilen(m[1], j) or re.match(r"\s*giriş\b", yalin[j]) for j in oteki):
                    r.append(m[1])
        return r
    for i, s in enumerate(yalin[:kendi[0]]):
        m = re.match(r"([^\W\d]\w*)\s*=\s*-?\d+(?:\.\d+)?\s*$", s)
        if m and m[1] != ad:
            oteki = [j for j in gecen(m[1]) if j != i]
            if any(re.match(r"\s*(yazdır|yazı)\b", yalin[j]) for j in oteki) and not set(oteki) & set(kendi) and not any(
                    verilen(m[1], j) or re.match(rf"\s*(giriş|onay|her|seçim|kaydırıcı|tarih_seç)\b", yalin[j]) or re.search(rf"\bher {m[1]} için", yalin[j])
                    for j in oteki):
                r.append(m[1])
    return r


def _baslangicsiz(satirlar, n, ad, cevre) -> Optional[dict]:
    """puan = puan + 1, daha önce puan = 0 denmeden: nereye, hangi başlangıç değeri yazılmalı"""
    m = re.match(rf"\s*{re.escape(ad)}\s*=\s*(.*)", satirlar[n])
    if not m or not re.search(rf"(?<![\w.]){re.escape(ad)}(?![\w(])", _yazi_disi(m[1], str)) or ad in cevre.degerler:
        return None
    dis = n
    while dis > 0 and _girinti(satirlar[dis]) > 0:
        dis = _komsu(satirlar, dis, -1)
        if dis is None:
            return None
    yer = "Bu satırdan önce" if dis == n else "Programın başına" \
        if re.match(r"(komut|pencere|öğe|tür|def)\b", satirlar[dis]) else "Döngüden önce" \
        if re.search(r"\b(tekrarla|iken|için)\b", satirlar[dis]) else f"{dis + 1}. satırdan önce"
    return {"ad": ad, "yer": yer, "deger": '""' if '"' in m[1] else "1" if re.search(r"\*", m[1]) else "0"}


def _daha_acik(satirlar, t) -> Optional[Tuple[str, dict, Optional[str]]]:
    """Denetçinin bulduğu yanlış için daha açık bir çare: (_YOL anahtarı, değerleri, satırın yeni hâli)"""
    n = t.satir - 1
    s, cevre = _cevre_kur(satirlar, n)
    if not s.b:
        return None
    g, bas = s.metin, s.metin[:s.gir]
    if t.kod == "TYD0201" and t.satir == t.bitis_satir:
        ad = g[t.sutun - 1:t.bitis_sutun - 1]
        m = re.match(r"\s*([^\W\d]\w*) ?<- ?(.+)$", g.rstrip())
        if m:                                                   # yaş <- 5
            return "ok", {"dogru": f"{m[1]} = {m[2]}"}, f"{bas}{m[1]} = {m[2]}"
        m = re.search(rf"([^\W\d]\w*) ?, ?{re.escape(ad)}(\((?:[^()]|\([^()]*\))*\))", g)
        if m and m.end(1) < t.sutun and m[1] in cevre.degerler and any(ad in tip for tip in YONTEMLER.values()) \
                and not re.search(rf"(?<!\w){m[1]}(?!\w)", m[2]):                  # yazdır l,ilk()
            dogru = f"{m[1]}.{ad}{m[2]}"
            return "nokta", {"ad": ad, "dogru": dogru}, g[:m.start()] + dogru + g[m.end():]
        for m in re.finditer(r"[^\W\d]\w*(?:-[^\W\d]\w*)+", g):       # en-iyi = 3, sonra yazdır en-iyi
            if m.start() < t.sutun <= m.end() and any(re.match(rf"\s*{m[0]}\s*=", x) for x in satirlar[:n]):
                return "çizgili", {"dogru": g.replace(m[0], m[0].replace("-", "_")).strip()}, None
        if ad in ALANLAR["matematik"]["uyeler"] and g[t.bitis_sutun - 1:].startswith("(") \
                and not re.search(r"(?m)^kullan matematik\b", "\n".join(satirlar)):
            return "matematik", {"ad": ad}, None
        m = re.match(r"\s*([^\W\d]\w*) *= *([^\W\d]\w*) *=(?!=) *(.+)$", g)
        if m and m[2] == ad:                                    # a = b = 3
            return "tek_tek", {"dogru": f"{ad} = {m[3].strip()}  {m[1]} = {ad}"}, None
        if ad in _SAYILAR and not s.iki_nokta:                                      # x = üç
            return "rakamla_yaz", {"ad": ad, "n": _SAYILAR[ad]}, None
        komutlar = [i for i, x in enumerate(satirlar) if re.match(rf"\s+komut {re.escape(ad)}\b", x)]
        ic = _ic_komut(satirlar, komutlar[0]) if komutlar else _ic_komut(satirlar, n) if ad in cevre.degerler else None
        if ic:
            return "iç_komut", {"ad": ic}, None
        if any("mu demek" in x for x in t.notlar):
            benzeri = t.oneriler[0][1] if t.oneriler else ad
            if len(ad) == len(benzeri) == 1 and ascii_katla(kucuk(benzeri)) != ascii_katla(kucuk(ad)):       # x ile y benzemez
                return "tanımsız", {"ad": ad}, None
            return None
        if ad == "bekle" and not cevre.ekranda:
            return "bekle", {"sure": re.match(r"\( *(\d*)", g[t.bitis_sutun - 1:] + "(")[1] or "3"}, None
        if ad in cevre.komutlar:
            return None
        if g[t.bitis_sutun - 1:].startswith("(") and ad not in cevre.degerler and not any(
                ad in tip for tip in YONTEMLER.values()):
            return "komutsuz", {"ad": ad, "girdi": "" if re.match(r"\( *\)", g[t.bitis_sutun - 1:]) else "..."}, None
        komut = _komutun_icinde(satirlar, n, ad)
        if komut:
            return "komutun_içinde", {"ad": ad, "komut": komut}, None
        d = _baslangicsiz(satirlar, n, ad, cevre)
        eski = degismeyen_sayac(satirlar, ad) if d else []
        if eski:
            return "başka_sayaç", {**d, "yer": d["yer"][0].lower() + d["yer"][1:], "eski": eski[0], "dogru": re.sub(
                rf"(?<![\w.]){re.escape(ad)}(?!\w)", eski[0], g.strip())}, None
        if d:
            return "başlangıç", d, None
        m = re.match(_CAGRI_ICI, g[t.bitis_sutun - 1:])
        for tip in YONTEMLER.values():
            if ad in tip and m:                                 # sırala(l) → l.sırala()
                girdiler = _girdilere_bol(m[0][1:-1])
                deyim = g[:t.sutun - 1].strip() == "" and g[t.bitis_sutun - 1 + m.end():].strip() == ""
                if girdiler[0] and re.fullmatch(_DEGER, girdiler[0]):
                    dogru = f"{girdiler[0]}.{ad}({', '.join(girdiler[1:])})"
                    if tip[ad][2] == "yok" and not deyim:       # x = sırala(l)
                        return "yerinde", {"ad": ad, "dogru": dogru, "liste": girdiler[0]}, None
                    if deyim and tip[ad][2] != "yok":
                        return "yöntem", {"ad": ad, "dogru": dogru}, None
                    return "yöntem", {"ad": ad, "dogru": dogru}, g[:t.sutun - 1] + dogru + g[t.bitis_sutun - 1 + m.end():]
    if t.kod == "TYD0306":
        m = re.match(rf"\s*([^\W\d]\w*)\.(?:sil|kaldır|at|remove)\(({_DEGER})\)\s*$", g)
        if m and re.match(r"liste\(", cevre.degerler.get(m[1], "")):
            if m[2].isdigit():                                  # l.sil(2): 2 mi silinsin, ikincisi mi?
                return "çıkar_sıra", {"liste": m[1], "n": m[2]}, None
            dogru = f"{m[1]}.çıkar({m[2]})"
            return "çıkar", {"dogru": dogru}, bas + dogru
        m = re.search(rf'({_DEGER.split("|")[0]}|(?<![\w.])[^\W\d]\w*)\.(\w+)(\(\))?', g)
        if m and g[t.sutun - 1:t.bitis_sutun - 1] == m[2] and m[2] in _UYE_ESANLAM and not t.oneriler \
                and re.match(r"(yazı|liste|sözlük) türünde", t.asil_ileti):
            asil = _UYE_ESANLAM[m[2]]                           # l.boyut(), isim.büyük_harf()
            dogru = f"uzunluk({m[1]})" if asil == "uzunluk" else f"{m[1]}.{asil}()"
            return "yöntem", {"ad": asil, "dogru": dogru}, g[:m.start()] + dogru + g[m.end():]
        m = re.search(r"([^\W\d]\w*)\.rastgele(?:\(\))?", g)
        if m and cevre.liste_mi(m[1]):
            dogru = f"{m[1]}.öğe(rastgele(1, uzunluk({m[1]})))"
            return "rastgele_öğe", {"dogru": dogru}, g[:m.start()] + dogru + g[m.end():]
        m = re.search(rf"(?<![\w.])([^\W\d]\w*)\.{re.escape(g[t.sutun - 1:t.bitis_sutun - 1])}(?!\()", g)
        if m and re.match(r"sözlük\(", cevre.degerler.get(m[1], "")):                  # s.renk
            anahtar = f'"{g[t.sutun - 1:t.bitis_sutun - 1]}"'
            if anahtar + ":" in cevre.degerler[m[1]].replace(" :", ":"):
                yazili = cevre.degerler[m[1]].replace(" :", ":")
                yeni = _yazi_disi(g, lambda x: re.sub(                  # aynı satırdaki öteki s.boy da birlikte
                    rf"(?<![\w.]){m[1]}\.([^\W\d]\w*)(?![\w(])",
                    lambda y: f'{m[1]}.al("{y[1]}")' if f'"{y[1]}":' in yazili else y[0], x))
                return "sözlükten", {"dogru": f"{m[1]}.al({anahtar})"}, yeni
    if t.kod == "TYD0303":
        m = re.search(r"(?<![\w.])rastgele\( *(\d+) *- *(\d+) *\)", g)
        if m:                                                   # rastgele(1-6)
            dogru = f"rastgele({m[1]}, {m[2]})"
            return "satır", {"dogru": (g[:m.start()] + dogru + g[m.end():]).strip()}, g[:m.start()] + dogru + g[m.end():]
        m = re.search(r"(?<![\w.])rastgele\(([^(),]*)\)", g)
        if m and re.match(r"liste\(", cevre.degerler.get(m[1], "")):
            dogru = f"{m[1]}.öğe(rastgele(1, uzunluk({m[1]})))"
            return "rastgele_öğe", {"dogru": dogru}, g[:m.start()] + dogru + g[m.end():]
        if m and m[1].strip().isdigit():
            return "rastgele", {}, None
    if t.kod == "TYD0305":
        m = re.search(r"(?<![\w.])([^\W\d]\w*)\(([^()]*)\)", g)
        if m and re.match(r"sözlük\(", cevre.degerler.get(m[1], "")) and m[2].strip():
            dogru = f"{m[1]}.al({m[2]})"
            return "sözlükten", {"dogru": dogru}, g[:m.start()] + dogru + g[m.end():]
        if m and re.match(r"liste\(", cevre.degerler.get(m[1], "")) and m[2].strip() and "," not in m[2]:
            dogru = f"{m[1]}.öğe({m[2]})"
            return "öğe", {"dogru": dogru}, g[:m.start()] + dogru + g[m.end():]
    if t.kod == "TYD0301":
        for ad in re.findall(r"(?<![\w.])[^\W\d]\w*(?!\w*\()", re.sub(r'"[^"]*"', "", g)) if not t.notlar and "yazı" in t.ileti else ():
            sor = next((i for i, x in enumerate(satirlar[:n]) if re.match(rf"\s*{ad} *= *girdi\(.*\)\s*$", x)), None)
            if sor is not None:                                 # a = girdi("a? "), sonra a * 2
                deger = satirlar[sor].split("=", 1)[1].strip()
                return "soruldu", {"satir": sor + 1, "dogru": f"{ad} = sayıya({deger})"}, None
        m = re.match(r"\s*(?:([^\W\d]\w*) *= *)?([^\W\d]\w*) *\+ *(.+)$", g)
        if m and (m[1] or m[2]) == m[2] and re.match(r"liste\(", cevre.degerler.get(m[2], "")) \
                and re.fullmatch(_DEGER, m[3].strip()) and not cevre.liste_mi(m[3].strip()) \
                and not m[3].strip().startswith("liste("):
            dogru = f"{m[2]}.ekle({m[3].strip()})"
            return "listeye", {"dogru": dogru}, bas + dogru
        m = re.search(rf"(?<![\w.])([^\W\d]\w*) *\+ *({_DEGER})", g)
        if m and cevre.degerler.get(m[1], "").startswith("liste(") and t.asil_ileti.startswith("liste ile sayı"):
            i = next(x for x in (_tekil(m[1]), "n", "sayı") if x and x not in cevre.bilinen)
            return "liste_artı", {"liste": m[1], "x": m[2], "i": i}, None
        m = re.match(r'\s*yazdır ("[^"]*") *\+ *([^\W\d]\w*)\s*$', g)
        if m and cevre.degerler.get(m[2], "").startswith("liste("):
            return "liste_yazı", {"dogru": f"yazdır {m[1]}, {m[2]}"}, f"{bas}yazdır {m[1]}, {m[2]}"
    if t.kod == "TYD0111":
        m = re.match(r"\s*(yok|doğru|yanlış) *=", g)
        if m:
            return "sözcük", {"ad": m[1]}, None
        m = re.match(r"\s*([^\W\d]\w*)(\.(?:öğe|al))?\((.+?)\) *= *(.+)$", g.rstrip())
        if m and re.match("" if m[2] else r"(?:liste|sözlük)\(", cevre.degerler.get(m[1], "")) and m[1] in cevre.degerler:   # l.öğe(1) = 5
            dogru = f"{m[1]}.koy({m[3]}, {m[4]})"
            return "koy", {"dogru": dogru}, bas + dogru
        m = re.match(r'\s*(\d+(?:\.\d+)?|"[^"]*") *= *([^\W\d]\w*)$', g.rstrip())
        if m and m[2] not in ANAHTARLAR:
            return "ters", {"dogru": f"{m[2]} = {m[1]}"}, f"{bas}{m[2]} = {m[1]}"
    if t.kod == "TYD0302":
        m = re.match(rf"\s*yazdır ((?:{_DEGER})(?: ve (?:{_DEGER}))+)\s*$", g)
        if m:                                                   # yazdır isim ve puan
            dogru = "yazdır " + ", ".join(x[1] for x in re.finditer(rf"({_DEGER})(?: ve |$)", m[1]))
            return "yan_yana", {"dogru": dogru}, bas + dogru
        m = re.match(r"\s*((?:değilse )?eğer) (.+?) *:\s*$", g)
        x = _ikisi_birden(m[2], cevre) if m else None
        if x:
            return "ikisi_birden", {**x, "dogru": f"{m[1]} {x['dogru']}:"}, None
        m = re.match(r"\s*((?:değilse )?eğer) ([^\W\d]\w*) *:", g)
        if m and cevre.sayi_mi(m[2]):
            return "neyle", {"ornek": f"{m[1]} {m[2]} > 10:"}, None
    adaylar = [bas + x for x, _kod in (_deyimler if t.kod == "TYD0204" else _cumleler)(s, cevre)] + [x for x, _yok in _oge_ayarlari(s, cevre)]
    for yeni in adaylar:
        if yeni.replace('"', "").split() != g.replace('"', "").split():
            bag = re.search(r"\b(veya|ve)\b", yeni)
            if t.kod == "TYD0302" and bag:
                return "ve_veya", {"bag": bag[1], "dogru": yeni.strip()}, yeni
            return "satır", {"dogru": yeni.strip()}, yeni
    return None


_ACIKLANAN = {"TYD0111", "TYD0201", "TYD0204", "TYD0301", "TYD0302", "TYD0303", "TYD0305", "TYD0306", "TYD0307", "TYD0503", "TYD0504",
              "TYD0514"}


def _caresi_soylendi(t: Teshis, satir: str) -> bool:
    """Denetçi türleri bilerek çaresini zaten söyledi mi? (rastgele(l): listeyi bilmez, onu buradaki kurallar anlatır)"""
    return (t.kod == "TYD0302" and bool(t.oneriler or t.notlar)
            or t.kod == "TYD0303" and bool(t.oneriler) and not re.search(r"(?<![\w.])rastgele\([^\W\d]\w*\)", satir)
            or t.kod == "TYD0201" and any("bu." in x for x in t.notlar))


def acikla(kaynak: str, teshisler: List[Teshis]) -> List[Teshis]:
    """Çaresi söylenmemiş yanlışların iletisini, satırda yazılana göre açıklar. Teşhislerin kodu ve yeri değişmez."""
    satirlar = [s.rstrip("\r") for s in kaynak.split("\n")]
    takilan = {t.satir for t in teshisler if t.onem == "hata" and t.kod in _TAKILDI | {"TYD0540"}}
    tanimlanamayan = {m[1] for n in takilan if n <= len(satirlar) for m in [re.match(
        r"\s*(?:(?:sabit|hesapla|komut|tür|öğe) )?([^\W\d]\w*)\s*(?:=|\(|:|\w)", satirlar[n - 1])] if m}
    for n in {t.satir for t in teshisler if t.onem == "hata" and t.satir <= len(satirlar)}:
        m = re.match(r"\s*([^\W\d]\w*) ?<- ?\S", satirlar[n - 1])                 # yaş <- 5, sonra yazdır yaş
        tanimlanamayan |= {m[1]} if m else set()
        takilan |= {n} if m else set()
        m = _IKI_ATAMA.match(satirlar[n - 1].strip()) if n in takilan else None
        tanimlanamayan |= {m[2].split("=")[0].strip()} if m else set()
    rakamli = {m[1] + m[2]: (n, m[2] + m[1]) for n, x in enumerate(satirlar, 1)       # 1sayı = 5, sonra yazdır 1sayı
               for m in [re.match(r"\s*(?:sabit |hesapla )?(\d+)([^\W\d]\w*)\s*=(?!=)", x)] if m}
    r, bakilan, anlatilan = [], 0, {}
    for t in teshisler:
        if t.onem != "hata" or t.satir > len(satirlar):
            r.append(t)
            continue
        satir = satirlar[t.satir - 1]
        if t.kod == "TYD0201" and t.satir not in takilan and satir[t.sutun - 1:t.bitis_sutun - 1] in tanimlanamayan:
            continue                                            # adı tanımlayan satır anlaşılmadı: asıl yanlış orada
        gecen = [a for a, (n, _y) in rakamli.items() if n != t.satir and re.search(rf"(?<![\w.]){a}(?!\w)", re.sub(r'"[^"]*"', "", satir))]
        if gecen:
            yeni = satir
            for a in gecen:
                yeni = _yazi_disi(yeni, lambda x: re.sub(rf"(?<![\w.]){a}(?!\w)", rakamli[a][1], x))
            if not any(x.satir == t.satir for x in r):
                t.ileti, t.notlar = _YOL["rakamla"].format(dogru=yeni.strip()), []
                t.oneriler = [((t.satir, 1, t.satir, len(satir) + 1), yeni, f"Şöyle yaz: {yeni.strip()}")]
                r.append(t)
            continue
        yol = None
        if t.kod in _TAKILDI and not t.oneriler and _icerikli(satir):
            if any(x.satir == t.satir and x.kod in _TAKILDI for x in r):
                continue                                        # aynı satırın ikinci iletisi yeni bir şey söylemez
            s, cevre = _cevre_kur(satirlar, t.satir - 1)
            yol = _yol_goster(s, cevre, t) if s.b else None
            if yol and yol[0] == "değilse":
                ust = _komsu(satirlar, t.satir - 1, -1)
                while ust is not None and _girinti(satirlar[ust]) > s.gir:
                    ust = _komsu(satirlar, ust, -1)
                if ust is not None and ust + 1 in takilan and _girinti(satirlar[ust]) == s.gir:
                    continue                                    # üstündeki eğer anlaşılmadı: asıl yanlış orada
        elif _caresi_soylendi(t, satir):
            pass                                                # denetçi türleri bilerek çaresini zaten söyledi
        elif t.kod in _ACIKLANAN and len(kaynak) <= _AZAMI_DENETLENEN and bakilan < _AZAMI_ONARIM:
            bakilan += 1
            yol = _daha_acik(satirlar, t)
            if yol and yol[2] is not None and _satir_hatasi(satirlar, t.satir - 1, yol[2]):
                yol = None
        if yol:
            anahtar, degerler, yeni = yol
            if t.kod in _TAKILDI:
                anlatilan[t.satir] = t
            if any(x.satir == t.satir and x.oneriler and x.oneriler[0][1] == yeni for x in r):
                continue
            t.ileti = _YOL[anahtar].format(**degerler) if anahtar in _YOL else ileti("TYD0150", **degerler)
            t.notlar, t.oneriler = [], []
            if any(x.satir == t.satir and x.ileti == t.ileti for x in r):
                continue
            if yeni is not None:
                t.oneriler = [((t.satir, 1, t.satir, len(satir) + 1), yeni, f"Şöyle yaz: {yeni.strip()}")]
        r.append(t)
    # satırın ne olması gerektiği söylendiyse takıldığı öteki yerler ("tırnak kapanmamış") yalnızca kafa karıştırır
    return [t for t in r if t.kod[3:5] not in ("00", "01") or anlatilan.get(t.satir, t) is t]


def _satir_hatasi(satirlar, n, yeni) -> bool:
    """Satır `yeni` hâliyle yazılsa hâlâ yanlış mı?"""
    metin = "\n".join(satirlar[:n] + [yeni] + satirlar[n + 1:])
    agac, t = cozumle(metin)
    return any(x.onem == "hata" and x.satir == n + 1 for x in t + denetle(agac)[1])
