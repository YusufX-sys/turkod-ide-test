"""TYD çalışma kitaplığı.

Bu dosya tek başına çalışır (turkod_ide paketini içe aktarmaz): çalıştırma
sırasında programın klasörüne `_tyd_calisma.py` adıyla kopyalanır. İçe
aktarılınca `_tyd_` önekli yardımcıları Python'un yerleşiklerine kaydeder;
TYD'den üretilen Python kodu bunları doğrudan çağırır.
"""
import builtins
import functools
import importlib
import math
import os
import random
import sys
import types

_KUCUGE = str.maketrans({"I": "ı", "İ": "i"})
_BUYUGE = str.maketrans({"i": "İ", "ı": "I"})


# Ondalık sayının tam sayı gibi yazıldığı sınır (2 üzeri 53: bundan sonrası kesin değildir).
_TAM_SINIR = 2 ** 53


def _sade(x):
    """Tam değerli ondalık sayı (8 / 2 = 4.0) tam sayı olur: 4. sırada ya da adette kullanılabilsin."""
    return int(x) if isinstance(x, float) and x.is_integer() and abs(x) < _TAM_SINIR else x


# Yazılar Türk alfabesiyle sıralanır (a b c ç d ... ı i ...): Dart, JS ve Godot hedefleriyle aynı.
class _Alfabe(dict):
    """str.translate tablosu: her harf, sırasını veren başka bir harfe çevrilir (hızlı sıralama)."""

    def __missing__(self, k):
        h = chr(k).translate(_KUCUGE).lower()
        self[k] = y = "".join(chr(1000 + _HARFLER.index(c)) if c in _HARFLER else
                              c if ord(c) < 128 else chr(min(0x20000 + ord(c), 0x10ffff)) for c in h)
        return y


_HARFLER = "aâbcçdefgğhıiîjklmnoöpqrsştuüûvwxyz"
_ALFABE = _Alfabe()


def _siralama_anahtari(s):
    return s.translate(_ALFABE), s


_KOMUT_TURLERI = (type(lambda: 0), type(len))     # komut, hazır komut


def _tyd_yazi(x):
    if isinstance(x, _KopruNesne):
        x = object.__getattribute__(x, "_tyd_n")
    if x is True:
        return "doğru"
    if x is False:
        return "yanlış"
    if x is None:
        return "yok"
    if isinstance(x, float):
        if x != x or x in (float("inf"), float("-inf")):
            return "tanımsız"
        if x == int(x) and abs(x) < _TAM_SINIR:
            return str(int(x))
        return "%.12g" % x
    if isinstance(x, list):
        return "liste(" + ", ".join(_ic_yazi(e) for e in x) + ")"
    if isinstance(x, dict):
        return "sözlük(" + ", ".join(f"{_ic_yazi(k)}: {_ic_yazi(v)}" for k, v in x.items()) + ")"
    if isinstance(x, _TydTur):
        return x._tyd_yazi()
    if type(x) in _KOMUT_TURLERI:
        return "komut"                     # parantezi unutulmuş komut: <function ... at 0x...> değil
    return str(x)


def _ic_yazi(e):
    return '"%s"' % e if isinstance(e, str) else _tyd_yazi(e)


class _TydAdAlani:
    """Komutun içinden program değerine yazmak için: _tyd_ns(globals()).puan = 5
    (`global` satırı gerekmez; döngü değişkeni de olabilir: for _tyd_ns(globals()).x in ...)."""
    __slots__ = ("_g",)

    def __init__(self, g):
        object.__setattr__(self, "_g", g)

    def __setattr__(self, ad, deger):
        self._g[ad] = deger


def _tyd_ns(g):
    return _TydAdAlani(g)


def _tyd_bicim(*parcalar):
    """"Merhaba {ad}": parçalar yazıya çevrilip birleştirilir."""
    return "".join(_tyd_yazi(p) for p in parcalar)


class _TydHata(Exception):
    """hata_ver(...) ile programın verdiği hata."""


def _tyd_hata_ver(ileti):
    raise _TydHata(_tyd_yazi(ileti))


# Python'un İngilizce iletilerindeki tür adlarının TYD karşılıkları (Dart'taki turAdi gibi).
_TUR_ADLARI = {
    "int": "sayı", "float": "sayı", "complex": "sayı", "str": "yazı", "list": "liste",
    "tuple": "liste", "range": "liste", "dict": "sözlük", "bool": "doğru/yanlış",
    "NoneType": "yok", "function": "komut", "method": "komut", "builtin_function_or_method": "komut",
    "Kayit": "kayıt", "_JSNesne": "kayıt", "Zaman": "zaman", "Veritabani": "veritabanı",
}
_ISLEM_ADLARI = {"+": "toplama", "-": "çıkarma", "*": "çarpma", "/": "bölme", "//": "bölme",
                 "%": "kalan", "**": "üs alma", "** or pow()": "üs alma"}


def _py_tur_adi(ad):
    return _TUR_ADLARI.get(ad, ad[:-1] if ad.endswith("_") else ad)


def _tyd_turu(x):
    """Değerin TYD'deki tür adı (hata iletileri için; Dart'taki turAdi ile aynı)."""
    if isinstance(x, bool):
        return "doğru/yanlış"
    if isinstance(x, (int, float)):
        return "sayı"
    if isinstance(x, str):
        return "yazı"
    if isinstance(x, (list, tuple)):
        return "liste"
    if isinstance(x, dict):
        return "sözlük"
    if x is None:
        return "yok"
    return _py_tur_adi(type(x).__name__)


def _komut_adi(ad):
    """"Öğrenci.puan_ekle" → "puan_ekle" (Python'un iletisindeki işlev adı)."""
    ad = ad.rsplit(".", 1)[-1]
    if ad.startswith("_tyd_"):
        return ad[5:]
    return "bu komut" if ad == "<lambda>" else ad[:-1] if ad.endswith("_") else ad


def _turkce_mi(metin):
    """TYD'nin kendi iletileri Türkçedir ve noktayla biter; Python'unkiler öyle değildir."""
    return any(h in metin for h in "çğıöşüÇĞİÖŞÜ") or metin.rstrip().endswith((".", "!", "?"))


def _girdi_sayisi(en_az, en_cok):
    return str(en_az) if en_az == en_cok else f"{en_az} ile {en_cok} arası"


def _gezilemez(tur):
    if tur == "yok":
        return "Buradaki değer yok (boş); içinde gezilemez. Liste ya da yazı olmalı."
    return f"Bir {tur} içinde gezilemez; liste ya da yazı olmalı."


def _tyd_hata_cevir(h):
    """Yanlışın Türkçe iletisi (Dart, JS ve Godot hedefleriyle aynı metin); tanınmayan
    İngilizce bir Python iletisinde None."""
    import re
    if isinstance(h, (_TydHata, _TydDogrulamaHatasi)):
        return str(h)
    if isinstance(h, RecursionError):
        return "Komutlar birbirini iç içe çok fazla çağırdı. Duracağı bir yer yoksa ekle; varsa aynı işi döngüyle yap."
    if isinstance(h, ZeroDivisionError):
        return "Sıfıra bölünemez."
    if isinstance(h, MemoryError):
        return "Bellek yetmedi: program çok büyük bir şey yapmaya çalıştı."
    if isinstance(h, KeyError) and len(h.args) == 1:
        k = h.args[0]
        if isinstance(k, str) and k.startswith("Sözlükte "):
            return k
        return f"Sözlükte {_ic_yazi(k)} yok."
    metin = str(h)
    if isinstance(h, NameError):             # değeri yalnızca çalışmayan bir eğer'de verilen ad
        m = re.search(r"variable '([^']+)'|name '([^']+)' is not defined", metin)
        if m:
            return f"\"{_komut_adi(m.group(1) or m.group(2))}\" henüz bir değer almadı."
    if isinstance(h, OSError) and getattr(h, "filename", None) and not _turkce_mi(metin):
        for tur, neden in ((FileNotFoundError, "böyle bir dosya ya da klasör yok"),
                           (PermissionError, "izin yok"), (IsADirectoryError, "bu bir klasör"),
                           (NotADirectoryError, "yolda klasör olmayan bir ad var"),
                           (FileExistsError, "zaten var")):
            if isinstance(h, tur):
                return f"\"{h.filename}\" ile çalışılamadı: {neden}."
    if isinstance(h, OverflowError):
        return "Sayı çok büyük; hesaplanamadı."
    m = re.match(r"'(\S+)' not supported between instances of '(\w+)' and '(\w+)'", metin)
    if m:
        return f"{_py_tur_adi(m.group(2))} ile {_py_tur_adi(m.group(3))} karşılaştırılamaz."
    m = re.match(r"unsupported operand type\(s\) for (.+?): '(\w+)' and '(\w+)'", metin)
    if m:
        islem = _ISLEM_ADLARI.get(m.group(1), "bu işlemi")
        return f"{_py_tur_adi(m.group(2))} ile {_py_tur_adi(m.group(3))} arasında {islem} yapamam."
    m = re.match(r'can only concatenate (\w+) \(not "(\w+)"\) to \w+', metin)
    if m:
        return f"{_py_tur_adi(m.group(1))} ile {_py_tur_adi(m.group(2))} arasında toplama yapamam."
    m = re.match(r"can't multiply sequence by non-int of type '(\w+)'", metin)
    if m:
        return f"Yazı ya da liste yalnızca tam sayıyla çarpılabilir; burada {_py_tur_adi(m.group(1))} var."
    m = re.match(r"bad operand type for unary (\S+): '(\w+)'", metin)
    if m:
        return f"{_py_tur_adi(m.group(2))} eksi yapılamaz." if m.group(1) == "-" else \
            f"{_py_tur_adi(m.group(2))} ile bu işlem yapılamaz."
    m = re.match(r"object of type '(\w+)' has no len\(\)", metin)
    if m:
        return f"{_py_tur_adi(m.group(1))} türünün uzunluğu olmaz."
    m = re.match(r"(?:'(\w+)' object|argument of type '(\w+)') is not iterable", metin)
    if m:
        return _gezilemez(_py_tur_adi(m.group(1) or m.group(2)))
    if re.match(r"'(\w+)' object is not callable", metin):
        return "Bu bir komut değil; çağrılamaz."
    m = re.match(r"unhashable type: '(\w+)'", metin)
    if m:
        return f"Sözlüğün anahtarı yazı ya da sayı olmalı; burada {_py_tur_adi(m.group(1))} var."
    m = re.match(r"([\w.<>]+)\(\) takes (?:from (\d+) to )?(\d+) positional arguments? but (\d+) "
                 r"(?:was|were) given", metin)
    if m:
        parcalar = m.group(1).split(".")
        bas = 1 if len(parcalar) > 1 and parcalar[-2] != "<locals>" else 0   # tür komutunda bu
        en_cok = int(m.group(3)) - bas
        en_az = int(m.group(2)) - bas if m.group(2) else en_cok
        return (f"\"{_komut_adi(m.group(1))}\" {_girdi_sayisi(en_az, en_cok)} girdi alıyor, "
                f"burada {int(m.group(4)) - bas} verildi.")
    m = re.match(r"([\w.<>]+)\(\) missing \d+ required (?:positional |keyword-only )?arguments?: "
                 r"'([^']+)'", metin)
    if m:
        return f"\"{_komut_adi(m.group(1))}\" için \"{_komut_adi(m.group(2))}\" girdisi verilmedi."
    m = re.match(r"([\w.<>]+)\(\) got an unexpected keyword argument '([^']+)'", metin)
    if m:
        return (f"\"{_komut_adi(m.group(1))}\" komutunun \"{_komut_adi(m.group(2))}\" diye bir "
                f"girdisi yok.")
    m = re.match(r"([\w.<>]+)\(\) got multiple values for argument '([^']+)'", metin)
    if m:
        return f"\"{_komut_adi(m.group(2))}\" girdisi iki kez verildi."
    m = re.match(r"(?:invalid literal for int\(\) with base \d+|could not convert string to "
                 r"float): '(.*)'$", metin, re.DOTALL)
    if m:
        return f"\"{m.group(1)}\" bir sayıya çevrilemiyor."
    m = re.match(r"(?:'\w+' object|module '[^']+') has no attribute '([^']+)'", metin)
    if m:
        return f"\"{m.group(1)}\" diye bir şey bulamadım."
    if re.match(r"(?:list|tuple|string) index out of range", metin):
        return "Listede o sırada bir öğe yok."
    if metin == "math domain error":
        return "Bu sayıyla bu hesap yapılamaz."
    if metin and _turkce_mi(metin):
        return metin                                 # TYD'nin ve kitaplıkların kendi iletisi
    return None


def _tyd_hata_metni(h):
    """olmazsa bloğundaki "hata": olan yanlışın Türkçe iletisi (tanınmayan bir Python
    yanlışında Dart'taki gibi "Beklenmedik bir sorun: ..." ve Python'un iletisi). Blokta hata'ya
    başka bir değer verildiyse o değer."""
    if not isinstance(h, BaseException):
        return h
    tr = _tyd_hata_cevir(h)
    if tr is not None:
        return tr
    return f"Beklenmedik bir sorun: {str(h) or type(h).__name__}"


def _tyd_care(metin):
    """Program yakalanmamış bir yanlışla durunca iletinin sonuna eklenen kısa öğüt (yoksa boş)."""
    for parca, oneri in (
            (" bir sayıya çevrilemiyor.", " Rakamla yazılmalı, örneğin 12."),
            ("yazı ile sayı karşılaştırılamaz.", " girdi ile sorulan cevap yazıdır; sayı olması için sayıya(girdi(...)) yaz."),
            ("sayı ile yazı karşılaştırılamaz.", " girdi ile sorulan cevap yazıdır; sayı olması için sayıya(girdi(...)) yaz."),
            ("Sıfıra bölünemez.", " Bölmeden önce sayının 0 olup olmadığına bak: eğer sayı <> 0:"),
            ("Listede 0. öğe yok", " Listede sıra 1'den başlar.")):
        if metin.endswith(parca) or metin.startswith(parca):
            return oneri
    return ""


def _tyd_sozluk(*ogeler):
    s = {}
    for i in range(0, len(ogeler), 2):
        k = ogeler[i]
        if not isinstance(k, (str, int, float)) or isinstance(k, bool):
            raise TypeError(f"Sözlüğün anahtarı yazı ya da sayı olmalı; burada {_tyd_turu(k)} var.")
        s[k] = ogeler[i + 1]
    return s


def _sozluk_al(s):
    _yok = object()

    def al(anahtar, varsayilan=_yok):
        if anahtar in s and not isinstance(anahtar, bool):
            return s[anahtar]
        if varsayilan is not _yok:
            return varsayilan
        raise KeyError(f"Sözlükte {_ic_yazi(anahtar)} yok.")
    return al


def _sozluk_koy(s):
    def koy(anahtar, deger):
        if not isinstance(anahtar, (str, int, float)) or isinstance(anahtar, bool):
            raise TypeError(f"Sözlüğün anahtarı yazı ya da sayı olmalı; burada {_tyd_turu(anahtar)} var.")
        s[anahtar] = deger
    return koy


def _sozluk_cikar(s):
    def cikar(anahtar):
        if anahtar not in s or isinstance(anahtar, bool):
            raise KeyError(f"Sözlükte {_ic_yazi(anahtar)} yok; çıkarılamadı.")
        del s[anahtar]
    return cikar


_SOZLUK = {
    "al": _sozluk_al, "koy": _sozluk_koy, "çıkar": _sozluk_cikar,
    "içerir": lambda s: (lambda anahtar: anahtar in s and not isinstance(anahtar, bool)),
    "anahtarlar": lambda s: (lambda: list(s.keys())),
    "değerler": lambda s: (lambda: list(s.values())),
}


class _TydAlanTanimi:
    """tür içindeki alan: varsayılanı her nesne için yeniden hesaplanır (None: zorunlu)."""
    __slots__ = ("varsayilan", "ad")

    def __init__(self, varsayilan, ad=None):
        self.varsayilan = varsayilan
        self.ad = ad                    # alanın adı Python'un sözcüğüyse (as, in): as_ = ...(..., "as")


class _TydTur:
    """TYD'de `tür Ad:` ile yazılan türlerin tabanı: alanlar sırayla ya da adıyla verilir."""
    _tyd_alanlar = ()

    def __init_subclass__(cls, **kw):
        super().__init_subclass__(**kw)
        cls._tyd_alanlar = tuple((v.ad or a, v.varsayilan) for a, v in cls.__dict__.items()
                                 if isinstance(v, _TydAlanTanimi))

    def __init__(self, /, *girdiler, **adli):       # "/": alanın adı self de olabilir
        tur = type(self).__name__
        adlar = [a for a, _v in self._tyd_alanlar]
        if len(girdiler) > len(adlar):
            raise TypeError(f"\"{tur}\" en çok {len(adlar)} değer alıyor, burada {len(girdiler)} verildi.")
        degerler = dict(zip(adlar, girdiler))
        for a, v in adli.items():
            a = a[:-1] if a.endswith("_") and a[:-1] in adlar else a
            if a not in adlar:
                raise TypeError(f"\"{tur}\" türünde \"{a}\" diye bir alan yok.")
            if a in degerler:
                raise TypeError(f"\"{a}\" girdisi iki kez verildi.")
            degerler[a] = v
        for a, varsayilan in self._tyd_alanlar:
            if a in degerler:
                object.__setattr__(self, a, degerler[a])
            elif varsayilan is not None:
                object.__setattr__(self, a, varsayilan())
            else:
                raise TypeError(f"\"{tur}\" için \"{a}\" girdisi verilmedi.")

    def __setattr__(self, ad, deger):
        if not any(a == ad for a, _v in self._tyd_alanlar):
            raise AttributeError(f"{type(self).__name__} türünde \"{ad}\" diye bir alan yok.")
        object.__setattr__(self, ad, deger)

    def __eq__(self, diger):
        return type(self) is type(diger) and all(
            _tyd_esit(getattr(self, a), getattr(diger, a)) for a, _v in self._tyd_alanlar)

    __hash__ = object.__hash__

    def _tyd_yazi(self):
        return type(self).__name__ + "(" + ", ".join(
            f"{a}: {_ic_yazi(getattr(self, a))}" for a, _v in self._tyd_alanlar) + ")"

    __str__ = __repr__ = _tyd_yazi


def _tyd_trpy_adlari(genel, takma):
    """.tyd dosyası .trpy programından kullanılınca: çevirici o.puan yazısını o.score yapar. takma
    ({"score": "puan"}) ile türlerin alanları, komutları ve adlı girdiler iki adla da bulunur."""
    def cevir(adli, adlar):
        return {(takma[a] if a not in adlar and takma.get(a) in adlar else a): v for a, v in adli.items()}

    def sar(f):
        k = f.__code__
        adlar = k.co_varnames[:k.co_argcount + k.co_kwonlyargcount]
        if not any(n in adlar for n in takma.values()):
            return f

        @functools.wraps(f)
        def g(*girdiler, **adli):
            return f(*girdiler, **cevir(adli, adlar)) if adli else f(*girdiler)
        return g

    def tur_adlari(tur):
        alanlar = [a for a, _v in tur._tyd_alanlar]
        kur, koy = tur.__init__, tur.__setattr__
        for ad, d in list(vars(tur).items()):
            if isinstance(d, types.FunctionType):
                setattr(tur, ad, sar(d))
        for t, ad in takma.items():
            if t in alanlar or t in vars(tur):
                continue
            if ad in alanlar:
                setattr(tur, t, property(lambda bu, _a=ad: getattr(bu, _a)))
            elif isinstance(vars(tur).get(ad), types.FunctionType):
                setattr(tur, t, vars(tur)[ad])
        tur.__init__ = lambda bu, /, *girdiler, **adli: kur(bu, *girdiler, **cevir(adli, alanlar))
        tur.__setattr__ = lambda bu, ad, deger: koy(
            bu, takma[ad] if ad not in alanlar and takma.get(ad) in alanlar else ad, deger)

    for ad, d in list(genel.items()):
        if getattr(d, "__module__", None) != genel["__name__"]:
            continue
        if isinstance(d, type) and issubclass(d, _TydTur):
            tur_adlari(d)
        elif isinstance(d, types.FunctionType):
            genel[ad] = sar(d)


_TEST_KIPI = os.environ.get("TYD_TEST") == "1"     # turkod test: programın çıktısı gizlenir
_TEST_SURUYOR = False


def _tyd_yazdir(*degerler):
    if _TEST_KIPI and not _TEST_SURUYOR:
        return
    print(("  │ " if _TEST_SURUYOR else "") + " ".join(_tyd_yazi(d) for d in degerler))


class _TydDogrulamaHatasi(Exception):
    """doğrula ... tutmadı."""


def _tyd_dogrula(kosul, satir):
    if kosul is not True:
        raise _TydDogrulamaHatasi(f"{satir}. satır: doğru olmalıydı; bulunan: {_ic_yazi(kosul)}")


def _tyd_dogrula_esit(bulunan, beklenen, satir):
    if not _tyd_esit(bulunan, beklenen):
        raise _TydDogrulamaHatasi(
            f"{satir}. satır: Beklenen: {_ic_yazi(beklenen)}, bulunan: {_ic_yazi(bulunan)}")


def _tyd_testleri_calistir(testler):
    """turkod test: [(ad, işlev, satır)] sırayla çalışır; sonuç ✓ / ✗ ile yazılır."""
    global _TEST_SURUYOR
    if not testler:
        print('Bu dosyada test yok. Test şöyle yazılır:\n  test "toplama":\n      doğrula 2 + 2 = 4')
        return
    kalan = 0
    for ad, islev, satir in testler:
        _TEST_SURUYOR = True
        try:
            islev()
            print(f"✓ {ad}")
        except _TydDogrulamaHatasi as e:
            kalan += 1
            print(f"✗ {ad} — {e}")
        except Exception as e:  # noqa: BLE001 - testteki her yanlış raporlanır
            kalan += 1
            print(f"✗ {ad} ({satir}. satırdaki test) — {_tyd_hata_metni(e)}")
        finally:
            _TEST_SURUYOR = False
    gecen = len(testler) - kalan
    print(f"\n{len(testler)} test: {gecen} geçti" + (f", {kalan} kaldı." if kalan else ". Hepsi tamam!"))
    if kalan:
        raise SystemExit(1)


def _tyd_kosul(x):
    """eğer / iken / ve / veya: yalnızca doğru ya da yanlış olabilir (Python'un "3 de doğru
    sayılır" kuralı TYD'de yoktur; Dart, JS ve Godot'ta da aynı ileti)."""
    if x is True or x is False:
        return x
    if _mantik_degil(x):
        raise TypeError(f"Koşul doğru ya da yanlış olmalı; burada {_tyd_turu(x)} var.")
    return bool(x)                       # köprüden gelen değer (ör. numpy.bool_)


def _mantik_degil(x):
    """Sayı, yazı, liste, komut, tür, tarih ...: doğru/yanlış yerine geçemez."""
    return isinstance(x, (int, float, str, list, dict, _TydTur)) or not hasattr(type(x), "__bool__") \
        and not hasattr(type(x), "__len__") or x is None


def _tyd_degil(x):
    if x is True or x is False:
        return not x
    if _mantik_degil(x):
        raise TypeError("değil yalnızca doğru/yanlış ile kullanılır.")
    return not x


def _tyd_esit(a, b):
    """=: Python'da True == 1'dir, TYD'de doğru ile 1 aynı şey değildir (listelerin içinde de)."""
    if type(a) is type(b):
        if type(a) is list:
            return a is b or len(a) == len(b) and all(map(_tyd_esit, a, b))
        if type(a) is dict:
            return len(a) == len(b) and all(k in b and _tyd_esit(v, b[k]) for k, v in a.items())
        return a == b
    if isinstance(a, bool) is not isinstance(b, bool) and isinstance(a, (int, float)) \
            and isinstance(b, (int, float)):
        return False
    return a == b


def _yalin(x):
    """Python'un == karşılaştırması TYD'ninkiyle aynı mı (0, 1, doğru, yanlış, liste ... değilse)?"""
    return type(x) is str or type(x) in (int, float) and x != 0 and x != 1


def _liste_yeri(liste, x):
    """x'in 0'dan sayılan yeri, yoksa -1."""
    if _yalin(x):
        return liste.index(x) if x in liste else -1
    return next((i for i, y in enumerate(liste) if _tyd_esit(y, x)), -1)


def _tyd_kars(op, a, b):
    """<, >, <=, >=: yazılar Türk alfabesindeki sıraya göre karşılaştırılır."""
    if type(a) is int and type(b) is int:
        pass
    elif isinstance(a, str) and isinstance(b, str):
        a, b = _siralama_anahtari(a), _siralama_anahtari(b)
    elif isinstance(a, (bool, str, list, dict)) or isinstance(b, (bool, str, list, dict)):
        raise TypeError(f"{_tyd_turu(a)} ile {_tyd_turu(b)} karşılaştırılamaz.")
    return a < b if op == "<" else a > b if op == ">" else a <= b if op == "<=" else a >= b


class _TydTaze:
    """Komut girdisinin her çağrıda yeniden hesaplanan varsayılanı: komut f(l = liste())."""
    __slots__ = ("hesapla",)

    def __init__(self, hesapla):
        self.hesapla = hesapla


def _tyd_taze(x):
    return x.hesapla() if type(x) is _TydTaze else x


def _tyd_topla(a, b):
    if isinstance(a, str) or isinstance(b, str):
        return _tyd_yazi(a) + _tyd_yazi(b)
    if isinstance(a, list) and isinstance(b, list):
        return a + b
    if isinstance(a, bool) or isinstance(b, bool):
        raise TypeError("doğru/yanlış değerleriyle toplama yapılamaz.")
    return a + b


_SAYILAR = {int, float}


def _hesaplanabilir(a, b, islem):
    """Python'un "ab" * 2 ya da True - 1 hesapları TYD'de yanlıştır (öteki hedeflerle aynı ileti)."""
    for x in (a, b):
        if x is None or isinstance(x, (bool, str, list, dict, _TydTur)):
            raise TypeError(f"{_tyd_turu(a)} ile {_tyd_turu(b)} arasında {islem} yapamam.")


def _tyd_cikar(a, b):
    if type(a) not in _SAYILAR or type(b) not in _SAYILAR:
        _hesaplanabilir(a, b, "çıkarma")
    return a - b


def _tyd_carp(a, b):
    if type(a) not in _SAYILAR or type(b) not in _SAYILAR:
        _hesaplanabilir(a, b, "çarpma")
    return a * b


def _tyd_eksi(a):
    if a is None or isinstance(a, (bool, str, list, dict, _TydTur)):
        raise TypeError(f"{_tyd_turu(a)} eksi yapılamaz.")
    return -a


def _tyd_bol(a, b):
    if type(a) not in _SAYILAR or type(b) not in _SAYILAR:
        _hesaplanabilir(a, b, "bölme")
    if b == 0:
        raise ZeroDivisionError("Sıfıra bölünemez.")
    return _sade(a / b)


def _tyd_mod(a, b):
    if type(a) not in _SAYILAR or type(b) not in _SAYILAR:
        _hesaplanabilir(a, b, "kalan")
    if b == 0:
        raise ZeroDivisionError("Sıfıra bölünemez.")
    return a % b


def _tyd_kez(n):
    if isinstance(n, bool) or not isinstance(n, (int, float)):
        raise TypeError("Tekrar sayısı bir sayı olmalı.")
    return range(max(0, int(n)))


def _tyd_gez(x):
    if x is None or isinstance(x, (int, float, _TydTur)):
        raise TypeError(_gezilemez(_tyd_turu(x)))
    if isinstance(x, (dict, list)):
        return list(x)                     # döngüde liste değişirse gezinti bozulmasın
    return x


def _tyd_liste(*ogeler):
    return list(ogeler)


def _sayi_iste(x, ad):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        if x is None or isinstance(x, (bool, str, list, dict, _TydTur)):
            raise TypeError(f"\"{ad}\" bir sayı bekliyor; burada {_tyd_turu(x)} var.")
    return x


def _tyd_uzunluk(x):
    if x is None or isinstance(x, (int, float, _TydTur)) or not hasattr(type(x), "__len__"):
        raise TypeError(f"{_tyd_turu(x)} türünün uzunluğu olmaz.")
    return len(x)


def _tyd_sayıya(x):
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return x
    import re
    metin = _tyd_yazi(x).strip()
    # "1_000", "inf", "٣" Python'da sayıdır ama öteki hedeflerde değil: tek biçim geçerlidir.
    if re.fullmatch(r"[+-]?[0-9]+", metin):
        return int(metin)
    if re.fullmatch(r"[+-]?([0-9]+[.,]?[0-9]*|[.,][0-9]+)([eE][+-]?[0-9]+)?", metin):
        return float(metin.replace(",", "."))
    raise ValueError(f"\"{_tyd_yazi(x)}\" bir sayıya çevrilemiyor.")


def _tyd_bag(eski, yeni):
    """giriş kutusuna yazılan: sayı tutan değer sayı kalır. Yazılan (boş, "-", "12a") sayı olarak
    okunamıyorsa değer son sayısını korur; yazı tutan değer yazılanı olduğu gibi alır."""
    if isinstance(eski, (int, float)) and not isinstance(eski, bool) and isinstance(yeni, str):
        try:
            return _tyd_sayıya(yeni)
        except ValueError:
            return eski
    return yeni


def _tyd_yazıya(x):
    return _tyd_yazi(x)


_PANEL_ISARETI = "\x01TYD "


def _tyd_girdi(soru=""):
    if _TEST_KIPI:
        return ""                     # testlerde kimse yazamaz
    if os.environ.get("TYD_ONIZLEME_PANELI"):
        raise RuntimeError("girdi() önizlemede kullanılamaz; programı Çalıştır (F5) ile dene.")
    return input(_tyd_yazi(soru))


def _tyd_rastgele(a, b):
    a, b = int(_sayi_iste(a, "rastgele")), int(_sayi_iste(b, "rastgele"))
    return random.randint(min(a, b), max(a, b))      # rastgele(6, 1) de olur


def _tyd_aralık(a, b=None, adım=1):
    if b is None:
        a, b = 1, a
    a, b, adım = (_sade(_sayi_iste(x, "aralık")) for x in (a, b, adım))
    if adım == 0:
        raise ValueError("aralık'ın adımı 0 olamaz.")
    if not any(isinstance(x, float) for x in (a, b, adım)):
        return list(range(a, b + (1 if adım > 0 else -1), adım))
    # aralık(0, 1, adım: 0.25): 0, 0.25, 0.5, 0.75, 1 (küçük yuvarlama artıkları temizlenir)
    return [_sade(float("%.10f" % (a + i * adım))) for i in range(int((b - a) / adım + 1e-9) + 1)] \
        if (b - a) / adım >= 0 else []


def _tyd_yuvarla(x, basamak=0):
    """Okuldaki gibi yuvarlar: yarım yukarı gider (2.5 → 3, 2.675 → 2.68, -2.5 → -3)."""
    x, basamak = _sayi_iste(x, "yuvarla"), int(_sayi_iste(basamak, "yuvarla"))
    if isinstance(x, int) and basamak >= 0:
        return x
    if isinstance(x, float) and (x != x or abs(x) == float("inf")):
        return x
    kat = 10.0 ** basamak
    if abs(x) * kat >= _TAM_SINIR / 2:
        return _sade(x)                    # yuvarlanacak basamağı kalmamış
    # Önce 15 basamağa: 2.675 * 100 = 267.49999999999994 aslında 267.5'tir.
    buyukluk = math.floor(float("%.15g" % (abs(x) * kat)) + 0.5)
    return _sade(math.copysign(buyukluk / kat, x)) if buyukluk else 0


def _tyd_mutlak(x):
    return abs(_sayi_iste(x, "mutlak"))


def _uc_hatasi(l):
    """en_büyük / en_küçük yapılamadı: Dart'taki gibi ilk karşılaştırılamayan çift söylenir."""
    l = list(l)
    if not l:
        return ValueError("Boş listede en büyük/en küçük yok.")
    en = l[0]
    for x in l[1:]:
        sayilar = all(isinstance(d, (int, float)) and not isinstance(d, bool) for d in (x, en))
        if not (sayilar or (isinstance(x, str) and isinstance(en, str))):
            return TypeError(f"{_tyd_turu(x)} ile {_tyd_turu(en)} karşılaştırılamaz.")
        en = max(x, en)
    return TypeError("Bu değerler karşılaştırılamaz.")


def _uc_listesi(degerler):
    """Tek girdi liste (ya da başka bir dizi) ise onun öğeleri, değilse girdilerin kendisi."""
    if len(degerler) == 1 and not isinstance(degerler[0], (str, dict)) and \
            hasattr(type(degerler[0]), "__iter__"):
        return degerler[0]
    return degerler


def _hepsi_yazi(l):
    return isinstance(l, (list, tuple)) and bool(l) and all(isinstance(x, str) for x in l)


def _uc_denetle(l):
    if isinstance(l, (list, tuple)) and len(l) > 1 \
            and any(x is None or isinstance(x, (bool, list, dict, _TydTur)) for x in l):
        raise TypeError                       # Python doğru > 0 ve liste(1) < liste(2) der; TYD demez


def _tyd_en_büyük(*degerler):
    l = _uc_listesi(degerler)
    try:
        _uc_denetle(l)
        return max(l, key=_siralama_anahtari) if _hepsi_yazi(l) else max(l)
    except (TypeError, ValueError):
        raise _uc_hatasi(l) from None


def _tyd_en_küçük(*degerler):
    l = _uc_listesi(degerler)
    try:
        _uc_denetle(l)
        return min(l, key=_siralama_anahtari) if _hepsi_yazi(l) else min(l)
    except (TypeError, ValueError):
        raise _uc_hatasi(l) from None


def _tyd_toplam(liste):
    if liste is None or isinstance(liste, (str, dict, int, float, _TydTur)) or \
            not hasattr(type(liste), "__iter__"):
        raise TypeError("toplam bir liste bekliyor.")
    t = 0                                  # sum() ondalıkları başka türlü toplar; öteki hedefler böyle
    for x in liste:
        if type(x) not in _SAYILAR and (isinstance(x, bool) or not isinstance(x, (int, float))):
            raise TypeError(f"\"toplam\" bir sayı bekliyor; burada {_tyd_turu(x)} var.")
        t = t + x
    return t


def _liste_oge(liste):
    def oge(sira):
        sira = _sade(sira)
        if not isinstance(sira, int) or isinstance(sira, bool) or not 1 <= sira <= len(liste):
            raise IndexError(f"Listede {_tyd_yazi(sira)}. öğe yok, listede {len(liste)} öğe var.")
        return liste[sira - 1]
    return oge


def _liste_koy(liste):
    """liste.koy(sıra, değer): o sıradaki öğeyi değiştirir (1'den sayılır)."""
    def koy(sira, deger):
        sira = _sade(sira)
        if not isinstance(sira, int) or isinstance(sira, bool) or not 1 <= sira <= len(liste):
            raise IndexError(f"Listede {_tyd_yazi(sira)}. öğe yok, listede {len(liste)} öğe var.")
        liste[sira - 1] = deger
    return koy


def _liste_cikar(liste):
    def cikar(x):
        i = _liste_yeri(liste, x)
        if i < 0:
            raise ValueError(f"{_tyd_yazi(x)} listede yok; çıkarılamadı.")
        del liste[i]
    return cikar


def _dogru_mu(x):
    return x is True


def _sira_denetle(degerler):
    """Sayılar ve yazılar karışıksa sıralanamaz (Dart, JS ve Godot'ta da aynı ileti)."""
    sayi = yazi = False
    for d in degerler:
        if isinstance(d, str):
            yazi = True
        elif isinstance(d, (int, float)) and not isinstance(d, bool):
            sayi = True
    if sayi and yazi:
        raise TypeError("Liste sıralanamıyor: sayı ile yazı karşılaştırılamaz.")


def _sira_karsilastir(x, y):
    """sırala() için sıra (bütün hedeflerde aynı): sayılar sayı, yazılar alfabe, yanlış doğru'dan
    önce, listeler öğe öğe, tarihler zaman sırasıyla; türleri ayrı olanlar yazılışlarıyla."""
    if isinstance(x, (int, float)) and isinstance(y, (int, float)) and isinstance(x, bool) is isinstance(y, bool):
        return (x > y) - (x < y)
    if isinstance(x, list) and isinstance(y, list):
        for p, q in zip(x, y):
            s = _sira_karsilastir(p, q)
            if s:
                return s
        return (len(x) > len(y)) - (len(x) < len(y))
    if type(x) is type(y) and type(x).__lt__ is not object.__lt__ and not isinstance(x, (str, dict)):
        return (y < x) - (x < y)
    a, b = _siralama_anahtari(_tyd_yazi(x)), _siralama_anahtari(_tyd_yazi(y))
    return (a > b) - (a < b)


def _liste_sirala(l):
    def sirala(göre=None):
        import functools
        anahtarlar = list(l) if göre is None else [göre(x) for x in l]
        _sira_denetle(anahtarlar)
        if _hepsi_yazi(anahtarlar):
            anahtarlar = [_siralama_anahtari(a) for a in anahtarlar]
        elif not all(type(a) in _SAYILAR for a in anahtarlar):
            anahtarlar = [functools.cmp_to_key(_sira_karsilastir)(a) for a in anahtarlar]
        sira = sorted(range(len(l)), key=anahtarlar.__getitem__)
        l[:] = [l[i] for i in sira]
    return sirala


def _liste_bul(l):
    def bul(f):
        return next((x for x in l if _dogru_mu(f(x))), None)
    return bul


def _parca_araligi(n, bas, son):
    """parça(baş, son): 1'den sayılır, iki uç da dahil; liste dışına taşan uçlar kırpılır."""
    bas, son = int(_sayi_iste(bas, "parça")), int(_sayi_iste(son, "parça"))
    return max(bas, 1) - 1, max(min(son, n), 0)


def _liste_parca(l):
    def parca(bas, son):
        i, j = _parca_araligi(len(l), bas, son)
        return l[i:j]
    return parca


def _liste_uc(l, ilk):
    def uc():
        if not l:
            raise IndexError(f"Liste boş; {'ilk' if ilk else 'son'} öğe yok.")
        return l[0] if ilk else l[-1]
    return uc


def _liste_sira(l):
    def sira(x):
        return _liste_yeri(l, x) + 1
    return sira


_LISTE = {
    "ekle": lambda l: l.append,
    "çıkar": _liste_cikar,
    "içerir": lambda l: (lambda x: _liste_yeri(l, x) >= 0),
    "sırala": _liste_sirala,
    "ters": lambda l: l.reverse,
    "öğe": _liste_oge,
    "süz": lambda l: (lambda f: [x for x in l if _dogru_mu(f(x))]),
    "dönüştür": lambda l: (lambda f: [f(x) for x in l]),
    "bul": _liste_bul,
    "parça": _liste_parca,
    "ilk": lambda l: _liste_uc(l, True),
    "son": lambda l: _liste_uc(l, False),
    "sıra": _liste_sira,
    "birleştir": lambda l: (lambda ayrac="": _tyd_yazi(ayrac).join(_tyd_yazi(x) for x in l)),
    "ekle_başa": lambda l: (lambda x: l.insert(0, x)),
    "boş_mu": lambda l: (lambda: len(l) == 0),
    "koy": _liste_koy,
}


def _yazi_parca(s):
    def parca(bas, son):
        i, j = _parca_araligi(len(s), bas, son)
        return s[i:j]
    return parca


_YAZI = {
    "büyük": lambda s: (lambda: s.translate(_BUYUGE).upper()),
    "küçük": lambda s: (lambda: s.translate(_KUCUGE).lower()),
    "böl": lambda s: (lambda ayrac=None: s.split() if ayrac is None else
                      s.split(_tyd_yazi(ayrac)) if _tyd_yazi(ayrac) else list(s)),
    "içerir": lambda s: (lambda x: _tyd_yazi(x) in s),
    "değiştir": lambda s: (lambda eski, yeni: s.replace(_tyd_yazi(eski), _tyd_yazi(yeni))),
    "kırp": lambda s: s.strip,
    "başlıyor_mu": lambda s: (lambda x: s.startswith(_tyd_yazi(x))),
    "bitiyor_mu": lambda s: (lambda x: s.endswith(_tyd_yazi(x))),
    "parça": _yazi_parca,
    "tekrar": lambda s: (lambda n: s * max(0, int(_sayi_iste(n, "tekrar")))),
    "harfler": lambda s: (lambda: list(s)),
    "boş_mu": lambda s: (lambda: len(s) == 0),
}


def _tyd_alan(ad):
    """kullan yapay_zekâ: alanın çalışma kitaplığı (programın klasörüne kopyalanır)."""
    if ad == "yapay_zekâ":
        return importlib.import_module("_tyd_yapay_zeka")
    # Hazır kitaplıklar: dosya, tarih, internet, veritabanı
    return getattr(importlib.import_module("_tyd_standart"), ad)


def _tyd_python(modul):
    """Python kapısı: herhangi bir Python modülü (denetlenmez)."""
    try:
        return importlib.import_module(modul)
    except ModuleNotFoundError as e:
        kok = (e.name or modul).split(".")[0]
        raise ModuleNotFoundError(
            f"\"{kok}\" adında bir Python kütüphanesi kurulu değil. Kurmak için terminale "
            f"şunu yazın: pip yükle {kok}") from None


def _python_oge(nesne):
    def oge(sira):
        try:
            return nesne[sira - 1] if isinstance(sira, int) and sira >= 1 else nesne[sira]
        except (IndexError, KeyError):
            raise IndexError(f"{_tyd_yazi(sira)}. öğe yok.") from None
    return oge


def _tyd_uye(nesne, ad):
    if isinstance(nesne, dict):
        if ad in _SOZLUK:
            return _SOZLUK[ad](nesne)
        if type(nesne) is not dict and hasattr(nesne, ad):
            return getattr(nesne, ad)           # Python'un sözlükten türemiş nesnesi (Counter.most_common)
        raise AttributeError(f"sözlük türünde \"{ad}\" diye bir şey yok.")
    if isinstance(nesne, _TydTur):
        try:
            return getattr(nesne, ad)
        except AttributeError:
            if hasattr(nesne, ad + "_"):       # komutun adı Python'un sözcüğü: in → in_
                return getattr(nesne, ad + "_")
            raise AttributeError(f"{type(nesne).__name__} türünde \"{ad}\" diye bir şey yok.") from None
    tablo = _LISTE if isinstance(nesne, list) else _YAZI if isinstance(nesne, str) else None
    if tablo is not None:
        if ad in tablo:
            return tablo[ad](nesne)
        if type(nesne) not in (list, str) and hasattr(nesne, ad):
            return getattr(nesne, ad)
        tur = "liste" if isinstance(nesne, list) else "yazı"
        raise AttributeError(f"{tur} türünde \"{ad}\" diye bir şey yok.")
    try:
        return getattr(nesne, ad)
    except AttributeError:
        hesapla = getattr(nesne, "_h_" + ad, None) if isinstance(nesne, type(os)) else None
        if hesapla is not None:
            return hesapla()               # kullan ile gelen dosyanın hesapla değeri
        if ad == "öğe" and hasattr(nesne, "__getitem__"):
            return _python_oge(nesne)      # Python dizileri de 1'den sayılır
        raise AttributeError(f"\"{ad}\" diye bir şey bulamadım.") from None


# ------------------------------------------------------------------ köprü (.tydk)
# Köprü, yabancı kitaplığın Türkçe sözleşmesidir (bkz. turkod_ide/tyd/kopru.py). Burada
# Türkçe adlar ve adlı girdiler kitaplığın kendi adlarına çevrilir; dönen nesne köprüde
# tanımlı bir türse o da sarılır. Köprüde olmayan adlar kitaplığa olduğu gibi gider.
def _kopru_coz(x):
    return object.__getattribute__(x, "_tyd_n") if isinstance(x, _KopruNesne) else x


def _yol_parcalari(yol):
    """"Collections.Generic.List[String].Add" → parçalar (köşeli ayraç içindeki noktalar bölünmez)."""
    parcalar, derinlik, bas = [], 0, 0
    for i, c in enumerate(yol):
        if c == "[":
            derinlik += 1
        elif c == "]":
            derinlik -= 1
        elif c == "." and derinlik == 0:
            parcalar.append(yol[bas:i])
            bas = i + 1
    parcalar.append(yol[bas:])
    return [p for p in parcalar if p]


def _kopru_yol(nesne, yol):
    kok = nesne
    for parca in _yol_parcalari(yol):
        if parca.endswith("]") and "[" in parca:
            # generic tür: List[String] (.NET); Java'da tür girdileri silinir, yok sayılır
            ad, girdi = parca[:-1].split("[", 1)
            nesne = getattr(nesne, ad)
            turler = [_generic_tur(t.strip(), kok) for t in _ust_virgul(girdi)]
            try:
                nesne = nesne[turler[0] if len(turler) == 1 else tuple(turler)]
            except TypeError:
                pass
            continue
        nesne = getattr(nesne, parca)
    return nesne


def _ust_virgul(metin):
    parcalar, derinlik, bas = [], 0, 0
    for i, c in enumerate(metin):
        derinlik += c == "["
        derinlik -= c == "]"
        if c == "," and derinlik == 0:
            parcalar.append(metin[bas:i])
            bas = i + 1
    return parcalar + [metin[bas:]]


def _generic_tur(ad, kok):
    """Generic türün girdisi: String, Int32 (System'den), System.IO.Path, köprünün kendi türü ..."""
    if "." not in ad and "[" not in ad:
        try:
            import System                                   # .NET
            if hasattr(System, ad):
                return getattr(System, ad)
        except ImportError:
            pass
        return getattr(kok, ad)
    try:
        return _kopru_yol(importlib.import_module(ad.split(".")[0]), ".".join(_yol_parcalari(ad)[1:]))
    except (ImportError, AttributeError):
        return _kopru_yol(kok, ad)


def _kopru_donus(deger, tur, kopru):
    if isinstance(deger, _JSNesne) and deger._yol:
        deger = deger._al()                                  # Node.js'teki değeri oku
    deger = _bekle(deger)
    if "java" in kopru["hedefler"] or "dotnet" in kopru["hedefler"]:
        deger = _yabanci_deger(deger, tur)
    if tur == "liste" and isinstance(deger, (tuple, set, frozenset)):
        return list(deger)
    if deger is not None and tur in kopru["turler"]:
        return _KopruNesne(deger, kopru["turler"][tur], kopru)
    return deger


def _kopru_islev(islev, yabanci_girdiler, girdiler, tur, kopru):
    def cagir(*adsiz, **adli):
        ceviri = {}
        for ad, deger in adli.items():
            if ad in girdiler:
                ad = yabanci_girdiler[girdiler.index(ad)]
            ceviri[ad] = _kopru_coz(deger)
        if "java" in kopru["hedefler"] or "dotnet" in kopru["hedefler"]:
            return _kopru_donus(_yabanci_cagir(islev, [_kopru_coz(a) for a in adsiz], ceviri, kopru),
                                tur, kopru)
        return _kopru_donus(islev(*[_kopru_coz(a) for a in adsiz], **ceviri), tur, kopru)
    return cagir


class _KopruNesne:
    __slots__ = ("_tyd_n", "_tyd_u", "_tyd_k")

    def __init__(self, nesne, uyeler, kopru):
        object.__setattr__(self, "_tyd_n", nesne)
        object.__setattr__(self, "_tyd_u", uyeler)
        object.__setattr__(self, "_tyd_k", kopru)

    def __getattr__(self, ad):
        nesne = object.__getattribute__(self, "_tyd_n")
        kopru = object.__getattribute__(self, "_tyd_k")
        u = object.__getattribute__(self, "_tyd_u").get(ad)
        if u is None:
            return getattr(nesne, ad)
        yabanci, cesit, yabanci_girdiler, girdiler, tur = u
        olay = yabanci.endswith(("+=", "-="))
        yol = yabanci[:-2] if olay else yabanci
        try:
            deger = _kopru_yol(nesne, yol)
        except AttributeError:
            raise AttributeError(f"\"{ad}\" köprüde var ama kitaplıkta \"{yol}\" bulunamadı; "
                                 "kitaplığın sürümü farklı olabilir.") from None
        if olay:
            return _olay_komutu(nesne, yol, yabanci[-2:])
        if cesit == "komut":
            if "dotnet" in kopru["hedefler"]:
                parcalar = _yol_parcalari(yol)
                ust = _kopru_yol(nesne, ".".join(parcalar[:-1])) if len(parcalar) > 1 else nesne
                deger = _NetCagri(deger, ust, parcalar[-1])
            return _kopru_islev(deger, yabanci_girdiler, girdiler, tur, kopru)
        return _kopru_donus(deger, tur, kopru)

    def __setattr__(self, ad, deger):
        u = object.__getattribute__(self, "_tyd_u").get(ad)
        yol = (u[0] if u else ad).split(".")
        hedef = _kopru_yol(object.__getattribute__(self, "_tyd_n"), ".".join(yol[:-1])) \
            if len(yol) > 1 else object.__getattribute__(self, "_tyd_n")
        setattr(hedef, yol[-1], _kopru_coz(deger))

    def __str__(self):
        return str(object.__getattribute__(self, "_tyd_n"))

    __repr__ = __str__

    def __eq__(self, diger):
        return object.__getattribute__(self, "_tyd_n") == _kopru_coz(diger)

    def __hash__(self):
        return hash(object.__getattribute__(self, "_tyd_n"))

    def __iter__(self):
        return iter(object.__getattribute__(self, "_tyd_n"))

    def __len__(self):
        return len(object.__getattribute__(self, "_tyd_n"))

    def __getitem__(self, sira):
        return object.__getattribute__(self, "_tyd_n")[sira]


def _tyd_kopru(ozet):
    hedef = ozet["hedefler"].get("python")
    if not hedef and ozet["hedefler"].get("c"):
        return _CKopru(ozet)
    if not hedef and ozet["hedefler"].get("java"):
        return _KopruNesne(_java_kok(ozet), ozet["uyeler"], ozet)
    if not hedef and ozet["hedefler"].get("dotnet"):
        return _KopruNesne(_dotnet_kok(ozet), ozet["uyeler"], ozet)
    if not hedef and ozet["hedefler"].get("tyd"):
        # TYD yedeği: köprüdeki Türkçe adlarla yazılmış TYD kitaplığı (derlenmiş modül)
        return _tyd_kullan(ozet["hedefler"]["tyd"])
    if not hedef and ozet["hedefler"].get("javascript"):
        # npm paketi: Node.js üzerinden (program Python'la çalışırken)
        return _KopruNesne(_JSKanal.ac(ozet).kok, ozet["uyeler"], ozet)
    if not hedef:
        raise ImportError(f"\"{ozet['ad']}\" köprüsünün Python karşılığı yok; bu köprü "
                          f"{', '.join(ozet['hedefler'])} için yazılmış.")
    return _KopruNesne(_tyd_python(hedef), ozet["uyeler"], ozet)


# ------------------------------------------------------------------ Java ve .NET kapısı
# `java "java.lang.Math"` (JPype) ve `dotnet "System.Math"` (pythonnet): karşılık bir sınıf ya da
# paket / ad alanıdır; köprü onu bir Python modülü gibi kullanır. Köprünün klasöründeki .jar ve
# .dll dosyaları yüklenir (EXE'de EXE'nin yanındakiler). Bu dosya tek başına çalıştığından
# sistem ayrımı os.name / sys.platform ile yapılır.
def _kopru_klasorleri(ozet):
    klasorler = [ozet.get("dizin") or ""]
    if getattr(sys, "frozen", False):
        klasorler.insert(0, os.path.dirname(sys.executable))
    elif sys.argv and sys.argv[0]:
        klasorler.append(os.path.dirname(os.path.abspath(sys.argv[0])))
    klasorler.append(os.getcwd())
    sonuc = []
    for k in klasorler:
        if k and os.path.isdir(k) and os.path.abspath(k) not in sonuc:
            sonuc.append(os.path.abspath(k))
    return sonuc


def _klasordeki(klasorler, uzanti):
    return [os.path.join(k, f) for k in klasorler for f in sorted(os.listdir(k))
            if f.lower().endswith(uzanti)]


def _java_surumu(java_ev):
    """JDK/JRE klasörünün ana sürümü (release dosyasından); bilinmezse 0."""
    try:
        with open(os.path.join(java_ev, "release"), encoding="utf-8", errors="replace") as f:
            for satir in f:
                if satir.startswith("JAVA_VERSION="):
                    s = satir.split("=", 1)[1].strip().strip('"')
                    parca = s.split(".")
                    return int(parca[1] if parca[0] == "1" else parca[0].split("-")[0])
    except (OSError, ValueError, IndexError):
        pass
    return 0


def _jvm_dosyasi(java_ev):
    if os.name == "nt":
        adlar = [("bin", "server", "jvm.dll"), ("bin", "client", "jvm.dll"), ("jre", "bin", "server", "jvm.dll")]
    elif sys.platform == "darwin":
        adlar = [("lib", "server", "libjvm.dylib"), ("lib", "libjli.dylib"), ("jre", "lib", "server", "libjvm.dylib")]
    else:
        adlar = [("lib", "server", "libjvm.so"), ("jre", "lib", "amd64", "server", "libjvm.so"),
                 ("lib", "client", "libjvm.so")]
    for a in adlar:
        yol = os.path.join(java_ev, *a)
        if os.path.isfile(yol):
            return yol
    return None


def _java_bul():
    """Java 9 ya da yenisinin JVM dosyası: JAVA_HOME, PATH'teki java ve sistemin bilinen
    klasörleri taranır; en yeni sürüm seçilir (JPype 1.x Java 9+ ister)."""
    import glob
    import shutil
    if getattr(sys, "frozen", False):
        # EXE: TürKod'un yanına koyduğu küçük Java ortamı (java klasörü) önce
        jvm = _jvm_dosyasi(os.path.join(os.path.dirname(sys.executable), "java"))
        if jvm:
            return jvm
    adaylar = []
    for d in ("JAVA_HOME", "JDK_HOME", "JRE_HOME"):
        if os.environ.get(d):
            adaylar.append(os.environ[d])
    java = shutil.which("java")
    if java:
        adaylar.append(os.path.dirname(os.path.dirname(os.path.realpath(java))))
    if os.name == "nt":
        for kok in {os.environ.get("ProgramFiles", r"C:\Program Files"),
                    os.environ.get("ProgramW6432", r"C:\Program Files")}:
            adaylar += glob.glob(os.path.join(kok, "*", "jdk*")) + glob.glob(os.path.join(kok, "*", "jre*"))
            adaylar += glob.glob(os.path.join(kok, "Java", "*"))
    elif sys.platform == "darwin":
        adaylar += glob.glob("/Library/Java/JavaVirtualMachines/*/Contents/Home")
        adaylar += glob.glob(os.path.expanduser("~/Library/Java/JavaVirtualMachines/*/Contents/Home"))
        adaylar += glob.glob("/opt/homebrew/opt/openjdk*/libexec/openjdk.jdk/Contents/Home")
        adaylar += glob.glob("/usr/local/opt/openjdk*/libexec/openjdk.jdk/Contents/Home")
    else:
        adaylar += glob.glob("/usr/lib/jvm/*") + glob.glob("/usr/java/*") + glob.glob("/opt/java/*")
    adaylar += glob.glob(os.path.expanduser(os.path.join("~", ".jdks", "*")))
    en_iyi = None
    for ev in adaylar:
        jvm = _jvm_dosyasi(ev) if os.path.isdir(ev) else None
        if not jvm:
            continue
        surum = _java_surumu(ev)
        if surum and surum < 9:
            continue
        if en_iyi is None or surum > en_iyi[0]:
            en_iyi = (surum, jvm)
    return en_iyi[1] if en_iyi else None


def _java_kok(ozet):
    try:
        import jpype
    except ImportError:
        raise ImportError("Java kitaplıklarını kullanmak için JPype gerekli. Kurmak için terminale "
                          "şunu yazın: pip yükle JPype1") from None
    klasorler = _kopru_klasorleri(ozet)
    yollar = _klasordeki(klasorler, ".jar") + klasorler
    if not jpype.isJVMStarted():
        jvm = _java_bul()
        if jvm is None:
            raise ImportError("Bilgisayarda Java 9 ya da daha yeni bir sürüm bulunamadı. Java'yı kurun "
                              "(ör. adoptium.net) ya da JAVA_HOME'u Java'nın klasörüne ayarlayın.")
        try:
            jpype.startJVM(jvm, classpath=yollar, convertStrings=True)
        except (OSError, RuntimeError) as e:
            raise ImportError(f"Java başlatılamadı ({e}).") from None
        yukleyici = None
    else:
        # Java bir kez başlar: sonradan gelen köprünün .jar'ları kendi yükleyicisiyle açılır.
        URL = jpype.JClass("java.net.URL")
        dosya = jpype.JClass("java.io.File")
        adresler = [dosya(y).toURI().toURL() for y in yollar]
        yukleyici = jpype.JClass("java.net.URLClassLoader")(
            jpype.JArray(URL)(adresler), jpype.JClass("java.lang.ClassLoader").getSystemClassLoader())
    ozet["_yukleyici"] = yukleyici
    ad = ozet["hedefler"]["java"]
    if ad.rsplit(".", 1)[-1][:1].islower():
        return jpype.JPackage(ad)               # paket (java.util): üyeler sınıflardır
    try:
        return jpype.JClass(ad, loader=yukleyici) if yukleyici else jpype.JClass(ad)
    except Exception:
        raise ImportError(f"\"{ad}\" Java'da bulunamadı. Sınıfın adı doğru mu, .jar dosyası köprünün "
                          "klasöründe mi?") from None


_DOTNET_YUKLU = []


def _dotnet_kok(ozet):
    try:
        import pythonnet
    except ImportError:
        raise ImportError(".NET (C#) kitaplıklarını kullanmak için pythonnet gerekli. Kurmak için "
                          "terminale şunu yazın: pip yükle pythonnet") from None
    if not _DOTNET_YUKLU:
        hatalar = []
        # Önce .NET (dotnet), olmazsa Windows'ta .NET Framework, Linux/macOS'ta Mono
        for calisma in ("coreclr", "netfx" if os.name == "nt" else "mono"):
            try:
                pythonnet.load(calisma)
                break
            except Exception as e:              # pythonnet çeşitli türlerde hata verir
                hatalar.append(str(e).splitlines()[0] if str(e) else type(e).__name__)
        else:
            raise ImportError("Bilgisayarda .NET bulunamadı. .NET'i kurun (dotnet.microsoft.com). "
                              f"({'; '.join(hatalar)})")
        _DOTNET_YUKLU.append(True)
    import clr
    for dll in _klasordeki(_kopru_klasorleri(ozet), ".dll"):
        try:
            clr.AddReference(dll)
        except Exception:
            pass                                # .NET kitaplığı olmayan .dll (ör. C kitaplığı)
    ad = ozet["hedefler"]["dotnet"]
    parcalar = ad.split(".")
    for i in range(len(parcalar), 0, -1):
        try:
            nesne = importlib.import_module(".".join(parcalar[:i]))
        except ImportError:
            continue
        try:
            for p in parcalar[i:]:
                nesne = getattr(nesne, p)
            return nesne
        except AttributeError:
            break
    raise ImportError(f"\"{ad}\" .NET'te bulunamadı. Adı doğru mu, .dll dosyası köprünün klasöründe mi?")


# ------------------------------------------------------------------ npm paketi (Node.js)
# Köprünün javascript karşılığı program Python'la çalışırken Node.js'te açılır: Node bir
# aracı betik çalıştırır, Python ona satır satır JSON gönderir. JS nesneleri Node'da kalır,
# Python'a numarası gelir (_JSNesne). Promise sonuçları beklenir.
_JS_ARACI = r"""
const yol = require("path"), fs = require("fs"), url = require("url");
const dizin = process.argv[2];
const nesneler = [null];
const kodla = (v) => {
  if (v === undefined || v === null) return null;
  if (typeof v === "number" || typeof v === "string" || typeof v === "boolean") return v;
  if (typeof v === "bigint") return Number(v);
  if (Array.isArray(v)) return v.map(kodla);
  nesneler.push(v); return { $n: nesneler.length - 1, $f: typeof v === "function" };
};
const coz = (v) => {
  if (v && typeof v === "object" && !Array.isArray(v) && "$n" in v) return nesneler[v.$n];
  if (Array.isArray(v)) return v.map(coz);
  return v;
};
// yazdır: Python ve internetten gelen veriyle aynı biçim (kayıt(...), liste(...)).
const yazi = (v, ic) => {
  if (v === true) return "doğru";
  if (v === false) return "yanlış";
  if (v === null || v === undefined) return "yok";
  if (typeof v === "string") return ic ? '"' + v + '"' : v;
  if (typeof v === "number") return Number.isFinite(v) ? String(Number(v.toPrecision(12))) : "tanımsız";
  if (Array.isArray(v)) return "liste(" + v.map((x) => yazi(x, true)).join(", ") + ")";
  const p = typeof v === "object" ? Object.getPrototypeOf(v) : undefined;
  if (p === null || p === Object.prototype)
    return "kayıt(" + Object.entries(v).map(([k, x]) => k + ": " + yazi(x, true)).join(", ") + ")";
  return typeof v === "function" ? "komut" : String(v);
};
const yolu_bul = (n, y) => {
  let ust = n, d = n;
  const p = y ? y.split(".") : [];
  for (let i = 0; i < p.length; i++) {
    ust = d;
    if (d === null || d === undefined) throw new Error('"' + y + '" bulunamadı');
    let s = d[p[i]];
    if (s === undefined && i === 0 && d.default) { ust = d.default; s = ust[p[i]]; }
    d = s;
  }
  return [ust, p.length ? p[p.length - 1] : null, d];
};
async function yukle(ad) {
  const { createRequire } = require("module");
  const iste = createRequire(yol.join(dizin, "_tyd.js"));
  try { return iste(ad); } catch (e) {
    if (e.code !== "ERR_REQUIRE_ESM" && e.code !== "ERR_PACKAGE_PATH_NOT_EXPORTED") throw e;
  }
  let d = dizin;
  for (;;) {
    const pj = yol.join(d, "node_modules", ad, "package.json");
    if (fs.existsSync(pj)) {
      const p = JSON.parse(fs.readFileSync(pj, "utf8"));
      let giris = p.module || p.main || "index.js";
      const ex = p.exports && (p.exports["."] || p.exports);
      if (typeof ex === "string") giris = ex;
      else if (ex && (ex.import || ex.default)) giris = typeof (ex.import || ex.default) === "string" ? (ex.import || ex.default) : (ex.import || ex.default).default;
      return await import(url.pathToFileURL(yol.join(d, "node_modules", ad, giris)).href);
    }
    const ust = yol.dirname(d);
    if (ust === d) throw new Error('"' + ad + '" paketi bulunamadı');
    d = ust;
  }
}
const rl = require("readline").createInterface({ input: process.stdin });
const yaz = (o) => process.stdout.write(JSON.stringify(o) + "\n");
let sira = Promise.resolve();
rl.on("line", (satir) => { sira = sira.then(() => isle(JSON.parse(satir))); });
async function isle(m) {
  try {
    let sonuc;
    if (m.op === "yukle") { nesneler[0] = await yukle(m.ad); sonuc = { $n: 0, $f: false }; yaz({ s: sonuc }); return; }
    const n = nesneler[m.n];
    const [ust, son, d] = yolu_bul(n, m.yol);
    if (m.op === "al") sonuc = d;
    else if (m.op === "ata") { ust[son] = coz(m.deger); sonuc = null; }
    else if (m.op === "cagir") {
      if (typeof d !== "function") throw new Error('"' + m.yol + '" bir komut değil');
      sonuc = son === null ? d(...coz(m.args)) : d.apply(ust, coz(m.args));
    } else if (m.op === "yeni") sonuc = new d(...coz(m.args));
    else if (m.op === "yazi") sonuc = yazi(d);
    else if (m.op === "uye") {        // komut, sahibini (this) yitirmesin diye yoluyla kalır
      if (typeof d === "function") { yaz({ s: { $f: true } }); return; }
      sonuc = d;
    }
    if (sonuc && typeof sonuc.then === "function") sonuc = await sonuc;
    yaz({ s: kodla(sonuc) });
  } catch (e) {
    yaz({ h: (e && e.message) || String(e), t: (e && e.name) || "Error" });
  }
}
"""


class _JSKanal:
    _kanallar = {}

    def __init__(self, paket, dizin):
        import shutil
        import subprocess
        import tempfile
        node = shutil.which("node")
        if node is None:
            for aday in ([r"C:\Program Files\nodejs\node.exe"] if os.name == "nt" else
                         ["/usr/local/bin/node", "/opt/homebrew/bin/node", "/usr/bin/node"]):
                if os.path.isfile(aday):
                    node = aday
                    break
        if node is None:
            raise ImportError(f"\"{paket}\" bir JavaScript (npm) paketi; Python'la çalışırken Node.js "
                              "gerekli. Node.js'i kurun (nodejs.org) ya da köprüye TYD yedeği yazın.")
        betik = os.path.join(tempfile.gettempdir(), "_tyd_node_aracisi.js")
        with open(betik, "w", encoding="utf-8") as f:
            f.write(_JS_ARACI)
        ayar = {"creationflags": 0x08000000} if os.name == "nt" else {}
        self.surec = subprocess.Popen([node, betik, dizin or os.getcwd()], stdin=subprocess.PIPE,
                                      stdout=subprocess.PIPE, encoding="utf-8", **ayar)
        try:
            self.istek({"op": "yukle", "ad": paket})
        except RuntimeError as e:
            neden = str(e).splitlines()[0]
            if "Cannot find module" in neden or "bulunamadı" in neden:
                neden = "paket kurulu değil"
            raise ImportError(f"\"{paket}\" npm paketi yüklenemedi ({neden}). Köprünün klasöründe şunu "
                              f"çalıştırın: npm install {paket}") from None
        self.kok = _JSNesne(self, 0, "")

    @classmethod
    def ac(cls, ozet):
        paket, dizin = ozet["hedefler"]["javascript"], ozet.get("dizin") or ""
        if getattr(sys, "frozen", False):
            # EXE: paket EXE'nin yanındaki node_modules klasöründe
            exe_dizini = os.path.dirname(sys.executable)
            if os.path.isdir(os.path.join(exe_dizini, "node_modules", paket)) or not os.path.isdir(dizin):
                dizin = exe_dizini
        anahtar = (paket, dizin)
        if anahtar not in cls._kanallar:
            cls._kanallar[anahtar] = cls(paket, dizin)
        return cls._kanallar[anahtar]

    def istek(self, m):
        import json
        self.surec.stdin.write(json.dumps(m, ensure_ascii=False, default=self._kodla) + "\n")
        self.surec.stdin.flush()
        satir = self.surec.stdout.readline()
        if not satir:
            raise RuntimeError("Node.js beklenmedik biçimde kapandı")
        yanit = json.loads(satir)
        if "h" in yanit:
            raise RuntimeError(f"JavaScript hatası ({yanit.get('t', 'Error')}): {yanit['h']}")
        return self._coz(yanit["s"])

    def _kodla(self, v):
        if isinstance(v, _JSNesne):
            if v._yol:
                return {"$n": self.istek({"op": "al", "n": v._n, "yol": v._yol})._n}
            return {"$n": v._n}
        if isinstance(v, _KopruNesne):
            return self._kodla(object.__getattribute__(v, "_tyd_n"))
        if callable(v):
            raise TypeError("JavaScript paketine Node.js üzerinden komut verilemiyor (geri çağrı); bu "
                            "özellik web sayfasında çalışır.")
        raise TypeError(f"{_tyd_yazi(v)} JavaScript'e verilemiyor.")

    def _coz(self, v):
        if isinstance(v, dict) and "$n" in v:
            return _JSNesne(self, v["$n"], "")
        if isinstance(v, list):
            return [self._coz(x) for x in v]
        return v


class _JSNesne:
    """Node.js'teki bir JS nesnesi (ya da onun bir yolu: paket.a.b); çağrılınca Node'da çalışır."""
    __slots__ = ("_k", "_n", "_yol")

    def __init__(self, kanal, n, yol):
        object.__setattr__(self, "_k", kanal)
        object.__setattr__(self, "_n", n)
        object.__setattr__(self, "_yol", yol)

    def __getattr__(self, ad):
        if ad.startswith("__"):
            raise AttributeError(ad)
        if self._n and not self._yol:       # JavaScript'in verdiği nesne: içindeki sayı, liste hemen okunur
            deger = self._k.istek({"op": "uye", "n": self._n, "yol": ad})
            if not (isinstance(deger, dict) and "$f" in deger):
                return deger
        return _JSNesne(self._k, self._n, f"{self._yol}.{ad}" if self._yol else ad)

    def __setattr__(self, ad, deger):
        self._k.istek({"op": "ata", "n": self._n, "yol": f"{self._yol}.{ad}" if self._yol else ad,
                       "deger": deger})

    def __call__(self, *args):
        if self._yol.endswith(".new"):
            return self._k.istek({"op": "yeni", "n": self._n, "yol": self._yol[:-4], "args": list(args)})
        return self._k.istek({"op": "cagir", "n": self._n, "yol": self._yol, "args": list(args)})

    def _al(self):
        return self._k.istek({"op": "al", "n": self._n, "yol": self._yol}) if self._yol else self

    def __str__(self):
        return self._k.istek({"op": "yazi", "n": self._n, "yol": self._yol})

    __repr__ = __str__


# ------------------------------------------------------------------ eşzamansız sonuçlar
# TYD eşzamanlıdır: Python'un async komutları (coroutine), Java'nın Future'ı ve .NET'in Task'ı
# bitene kadar beklenir, sonucu verilir. Python için tek bir olay döngüsü kullanılır (async
# kitaplıkların nesneleri çağrılar arasında aynı döngüye bağlı kalır).
_ASYNC_DONGU = []


def _bekle(deger):
    if deger is None or isinstance(deger, (str, int, float, list, bool)):
        return deger
    import inspect
    if inspect.isawaitable(deger):
        import asyncio
        if not _ASYNC_DONGU:
            _ASYNC_DONGU.append(asyncio.new_event_loop())
        dongu = _ASYNC_DONGU[0]

        async def bekle():
            return await deger
        return dongu.run_until_complete(bekle())
    tur = type(deger)
    ad = f"{tur.__module__}.{tur.__name__}"
    if "Task" in ad and hasattr(deger, "GetAwaiter"):                 # .NET Task / Task<T>
        return deger.GetAwaiter().GetResult()
    if ad.startswith(("java", "jpype", "_jpype")) and hasattr(deger, "get") and hasattr(deger, "isDone"):
        return deger.get()                                            # Java Future
    return deger


# ------------------------------------------------------------------ .NET temsilci ve olaylar
def _net_tip(t):
    """System.Type → pythonnet'in Python türü (generic türler de: Comparison`1[String])."""
    if t.IsGenericType and not t.IsGenericTypeDefinition:
        taban = _net_tip(t.GetGenericTypeDefinition())
        girdiler = [_net_tip(a) for a in t.GetGenericArguments()]
        return taban[girdiler[0] if len(girdiler) == 1 else tuple(girdiler)]
    ad = t.Name.split("`")[0]
    if t.IsNested:
        return getattr(_net_tip(t.DeclaringType), ad)
    return getattr(importlib.import_module(t.Namespace), ad)


class _NetCagri:
    """.NET yöntemi: TYD komutu temsilci (delegate) bekleyen girdiye verilince uygun temsilci
    türüne sarılır (List.Sort(karşılaştır), Array.ForEach(..., yazdır))."""
    __slots__ = ("islev", "ust", "ad")

    def __init__(self, islev, ust, ad):
        self.islev, self.ust, self.ad = islev, ust, ad

    def __call__(self, *args, **adli):
        try:
            return self.islev(*args, **adli)
        except TypeError:
            if adli or not any(callable(a) and not hasattr(a, "GetType") for a in args):
                raise
        import clr
        import System
        delege = System.Type.GetType("System.Delegate")
        tur = clr.GetClrType(self.ust) if isinstance(self.ust, type) else self.ust.GetType()
        for m in tur.GetMethods():
            parametreler = list(m.GetParameters())
            if m.Name != self.ad or len(parametreler) != len(args) or m.ContainsGenericParameters:
                continue
            yeni = []
            for a, p in zip(args, parametreler):
                pt = p.ParameterType
                if callable(a) and not hasattr(a, "GetType") and delege.IsAssignableFrom(pt):
                    yeni.append(_net_tip(pt)(a))
                else:
                    yeni.append(a)
            try:
                return getattr(self.ust, self.ad)(*yeni)
            except TypeError:
                continue
        raise TypeError(f"\"{self.ad}\" komutuna verilen komut, .NET'in beklediği biçime uymuyor "
                        "(girdi sayısına bakın).")


def _olay_komutu(nesne, yol, islem):
    """Köprüde `= Click+=`: komut bir TYD komutunu .NET olayına bağlar (-= çözer)."""
    parcalar = _yol_parcalari(yol)
    ust = _kopru_yol(nesne, ".".join(parcalar[:-1])) if len(parcalar) > 1 else nesne
    ad = parcalar[-1]

    def bagla(komut):
        baglanti = getattr(ust, ad)
        if islem == "+=":
            baglanti += komut
        else:
            baglanti -= komut
        try:
            setattr(ust, ad, baglanti)
        except (AttributeError, TypeError):
            pass
    bagla.__name__ = ad
    return bagla


def _yabanci_deger(deger, tur):
    """Java / .NET değeri → TYD değeri (JInt → sayı, Java listesi → liste ...)."""
    if deger is None or isinstance(deger, (str, list)):
        return deger
    if isinstance(deger, bool):
        return bool(deger)
    if isinstance(deger, int):
        return int(deger)
    if isinstance(deger, float):
        return float(deger)
    if tur == "liste":
        try:
            return [_yabanci_deger(x, "") for x in deger]
        except TypeError:
            pass
    return deger


def _yabanci_cagir(islev, adsiz, adli, kopru):
    dil = "Java" if "java" in kopru["hedefler"] else ".NET"
    try:
        return _bekle(islev(*adsiz, **adli))
    except TypeError as e:
        mesaj = str(e)
        if "No matching overloads" in mesaj or "No method matches" in mesaj or "overload" in mesaj:
            turler = ", ".join(_tyd_tur_adi(a) for a in adsiz) or "girdisiz"
            raise TypeError(f"Bu girdiler ({turler}) {dil} komutunun hiçbir biçimine uymuyor; girdilerin "
                            "sayısına ve türüne bakın.") from None
        raise
    except Exception as e:
        tur = type(e)
        kaynak = f"{tur.__module__}.{tur.__name__}"
        if kaynak.startswith(("java", "System", "jpype", "_jpype")) or "java" in kaynak.lower():
            mesaj = None
            for al in ("getMessage", "Message"):        # Java: getMessage(), .NET: Message
                try:
                    m = getattr(e, al)
                    mesaj = m() if callable(m) else m
                    break
                except Exception:
                    continue
            raise RuntimeError(f"{dil} hatası ({tur.__name__.split('.')[-1]}): "
                               f"{mesaj if mesaj is not None else e}") from None
        raise


def _tyd_tur_adi(x):
    if isinstance(x, bool):
        return "mantık"
    if isinstance(x, (int, float)):
        return "sayı"
    if isinstance(x, str):
        return "yazı"
    if isinstance(x, list):
        return "liste"
    if isinstance(x, dict):
        return "sözlük"
    return "yok" if x is None else type(x).__name__


# ------------------------------------------------------------------ C kapısı
# `c "kitaplık"` köprüsü: C (ve C ile dışa açılan C++, Rust, Go ...) kitaplığının işlevleri
# ctypes ile çağrılır. Türler köprüde tam yazılır (kopru.C_TURLERI).
class _CAdres:
    """C göstericisi (adres): TYD'de yalnızca taşınır, başka bir C işlevine verilir."""
    __slots__ = ("deger",)

    def __init__(self, deger):
        self.deger = deger

    def __eq__(self, o):
        return isinstance(o, _CAdres) and o.deger == self.deger

    def __hash__(self):
        return hash(self.deger)

    def __str__(self):
        return f"adres(0x{self.deger:x})"

    __repr__ = __str__


def _c_kitaplik_adlari(ad):
    if os.path.splitext(ad)[1].lower() in (".dll", ".so", ".dylib") or ".so." in ad:
        return [ad]
    taban, kok = os.path.split(ad)
    if os.name == "nt":
        adlar = [kok + ".dll", "lib" + kok + ".dll"]
    elif sys.platform == "darwin":
        adlar = ["lib" + kok + ".dylib", kok + ".dylib"]
    else:
        adlar = ["lib" + kok + ".so", kok + ".so"]
    return [os.path.join(taban, a) for a in adlar]


def _c_kitaplik_ac(ad, dizin):
    import ctypes
    import ctypes.util
    klasorler = [os.path.dirname(os.path.abspath(sys.argv[0])) if sys.argv and sys.argv[0] else "",
                 os.getcwd(), dizin or ""]
    if getattr(sys, "frozen", False):
        klasorler.insert(0, os.path.dirname(sys.executable))
    for k in klasorler:
        for a in _c_kitaplik_adlari(ad):
            yol = a if os.path.isabs(a) else os.path.join(k, a)
            if k and os.path.isfile(yol):
                try:
                    return ctypes.CDLL(os.path.abspath(yol))
                except OSError as e:
                    raise ImportError(f"\"{yol}\" C kitaplığı açılamadı ({e}); bilgisayarın türüne "
                                      "(32/64 bit, işlemci) uygun olmayabilir.") from None
    for a in _c_kitaplik_adlari(ad) + [ctypes.util.find_library(ad) or ""]:
        if not a:
            continue
        try:
            return ctypes.CDLL(a)
        except OSError:
            continue
    raise ImportError(f"\"{ad}\" C kitaplığı bulunamadı. Kitaplık dosyasını ({_c_kitaplik_adlari(ad)[0]}) "
                      "programın ya da köprünün klasörüne koyun.")


def _c_turleri():
    import ctypes
    return {"int32": ctypes.c_int32, "int64": ctypes.c_int64, "uint32": ctypes.c_uint32,
            "uint64": ctypes.c_uint64, "long": ctypes.c_long, "ulong": ctypes.c_ulong,
            "double": ctypes.c_double, "float": ctypes.c_float,
            "bool": ctypes.c_bool, "char*": ctypes.c_char_p, "pointer": ctypes.c_void_p, "void": None,
            "uint8": ctypes.c_uint8}


_TAM_C = ("int32", "int64", "uint32", "uint64", "long", "ulong", "uint8")


def _c_girdi(deger, c_tur, komut, ad):
    if c_tur in _TAM_C:
        if isinstance(deger, bool) or not isinstance(deger, (int, float)) or deger != int(deger):
            raise TypeError(f"\"{komut}\" komutunun \"{ad}\" girdisi tam sayı olmalı; "
                            f"burada {_tyd_yazi(deger)} var.")
        return int(deger)
    if c_tur in ("double", "float"):
        if isinstance(deger, bool) or not isinstance(deger, (int, float)):
            raise TypeError(f"\"{komut}\" komutunun \"{ad}\" girdisi sayı olmalı.")
        return float(deger)
    if c_tur == "bool":
        if not isinstance(deger, bool):
            raise TypeError(f"\"{komut}\" komutunun \"{ad}\" girdisi doğru ya da yanlış olmalı.")
        return deger
    if c_tur == "char*":
        if deger is None:
            return None
        if not isinstance(deger, str):
            raise TypeError(f"\"{komut}\" komutunun \"{ad}\" girdisi yazı olmalı.")
        return deger.encode("utf-8")
    if deger is None:                                       # adres
        return None
    if isinstance(deger, _CAdres):
        return deger.deger
    raise TypeError(f"\"{komut}\" komutunun \"{ad}\" girdisi bir adres (C işlevinden gelen) olmalı.")


def _c_donus(deger, c_tur):
    if c_tur == "char*":
        return None if deger is None else deger.decode("utf-8", "replace")
    if c_tur == "pointer":
        return None if not deger else _CAdres(deger)
    if c_tur == "float":
        return round(deger, 7)                              # tek duyarlıklı: 0.1 → 0.1 (0.100000001 değil)
    return deger


class _CKopru:
    """C kitaplığı: işlevler, değerler, yapılar (ctypes.Structure, alanları Türkçe adlarıyla),
    dizi girdileri (çağrıdan sonra listeye geri yazılır) ve geri çağrılar (CFUNCTYPE)."""

    def __init__(self, ozet):
        self._ozet = ozet
        self._k = _c_kitaplik_ac(ozet["hedefler"]["c"], ozet.get("dizin"))
        self._islevler = {}
        self._yapilar = {}
        self._geri_turleri = {}
        self._tutulan = []           # C'ye verilen geri çağrılar: C onları sonra da çağırabilir

    # ---------------------------------------------------------------- türler
    def _ct(self, c_tur):
        import ctypes
        if c_tur.startswith("struct:"):
            return self._yapi(c_tur[7:])
        if c_tur.startswith("struct*:"):
            return ctypes.POINTER(self._yapi(c_tur[8:]))
        if c_tur.startswith("cb:"):
            return self._geri_turu(c_tur[3:])
        if c_tur.endswith("[]"):
            return ctypes.POINTER(_c_turleri()[c_tur[:-2]])
        return _c_turleri()[c_tur]

    def _yapi(self, ad):
        import ctypes
        if ad in self._yapilar:
            return self._yapilar[ad]
        alanlar = self._ozet.get("yapilar", {}).get(ad)
        if alanlar is None:
            raise LookupError(f"\"{ad}\" diye bir C yapısı yok.")
        kopru = self

        def okuyucu(a, t):
            def oku(nesne):
                return kopru._c_deger(getattr(nesne, "_a_" + a), t)
            return oku

        def yazici(a, t):
            def yaz(nesne, deger):
                if t.startswith("struct:"):
                    if not isinstance(deger, kopru._yapi(t[7:])):
                        raise TypeError(f"\"{a}\" alanı bir {t[7:]} olmalı.")
                    setattr(nesne, "_a_" + a, deger)
                    return
                c = _c_girdi(deger, t, ad, a)
                if t == "char*":
                    nesne.__dict__.setdefault("_tyd_yazilar", {})[a] = c   # bellekte kalsın
                setattr(nesne, "_a_" + a, c)
            return yaz

        def yazi(nesne):
            return f"{ad}(" + ", ".join(f"{a}: {_tyd_yazi(getattr(nesne, a))}" for a, _t in alanlar) + ")"

        govde = {"_fields_": [("_a_" + a, self._ct(t)) for a, t in alanlar], "__str__": yazi,
                 "__repr__": yazi}
        for a, t in alanlar:
            govde[a] = property(okuyucu(a, t), yazici(a, t))
        sinif = type(ad, (ctypes.Structure,), govde)
        self._yapilar[ad] = sinif
        return sinif

    def _geri_turu(self, ad):
        import ctypes
        if ad not in self._geri_turleri:
            girdiler, donus = self._ozet["geri"][ad]
            self._geri_turleri[ad] = ctypes.CFUNCTYPE(_c_turleri()[donus], *[_c_turleri()[t] for t in girdiler])
        return self._geri_turleri[ad]

    def _c_deger(self, deger, c_tur):
        """C'den gelen değer → TYD değeri."""
        if c_tur.startswith("struct*:"):
            return deger.contents if deger else None
        if c_tur.startswith("struct:"):
            return deger
        if c_tur in ("pointer", "char*", "float"):
            if c_tur == "char*" and isinstance(deger, int):     # geri çağrıya gelen char*
                import ctypes
                deger = ctypes.c_char_p(deger).value
            return _c_donus(deger, c_tur)
        return deger

    def _girdi(self, deger, c_tur, komut, ad, sonra):
        """TYD değeri → C girdisi; sonra: çağrıdan sonra yapılacaklar (diziyi geri yazma)."""
        import ctypes
        if c_tur.endswith("[]"):
            if not isinstance(deger, list):
                raise TypeError(f"\"{komut}\" komutunun \"{ad}\" girdisi bir liste olmalı.")
            taban = c_tur[:-2]
            dizi = (_c_turleri()[taban] * max(len(deger), 1))(*[_c_girdi(x, taban, komut, ad) for x in deger])

            def geri_yaz(liste=deger, dizi=dizi, taban=taban):
                liste[:] = [_c_donus(dizi[i], taban) for i in range(len(liste))]
            sonra.append(geri_yaz)
            return dizi
        if c_tur.startswith(("struct:", "struct*:")):
            yapi_adi = c_tur.split(":", 1)[1]
            if deger is None and c_tur.startswith("struct*:"):
                return None
            if not isinstance(deger, self._yapi(yapi_adi)):
                raise TypeError(f"\"{komut}\" komutunun \"{ad}\" girdisi bir {yapi_adi} olmalı.")
            return deger                                     # gösterici ise ctypes kendisi byref yapar
        if c_tur.startswith("cb:"):
            if deger is None:
                return None
            if not callable(deger):
                raise TypeError(f"\"{komut}\" komutunun \"{ad}\" girdisi bir komut olmalı.")
            girdiler, donus = self._ozet["geri"][c_tur[3:]]
            kopru = self

            def kopru_islevi(*c_girdiler):
                sonuc = deger(*[kopru._c_deger(x, t) for x, t in zip(c_girdiler, girdiler)])
                if donus == "void":
                    return None
                if donus == "char*":
                    b = (sonuc or "").encode("utf-8")
                    kopru._tutulan.append(b)
                    return b
                return _c_girdi(sonuc, donus, c_tur[3:], "dönüş")
            sarili = self._geri_turu(c_tur[3:])(kopru_islevi)
            self._tutulan.append(sarili)
            return sarili
        return _c_girdi(deger, c_tur, komut, ad)

    # ---------------------------------------------------------------- üyeler
    def __getattr__(self, ad):
        if ad.startswith("_"):
            raise AttributeError(ad)
        ozet = self._ozet
        u = ozet["uyeler"].get(ad)
        if u is None:
            raise AttributeError(f"\"{ad}\" bu C köprüsünde yok.")
        yabanci, cesit, _yg, girdiler, _tur = u
        c_girdiler, c_donus = ozet["c"][ad]
        if c_donus.startswith("yeni:"):                     # yapı kurucusu
            sinif = self._yapi(c_donus[5:])

            def kur(*args):
                if len(args) > len(girdiler):
                    raise TypeError(f"\"{ad}\" en çok {len(girdiler)} girdi alıyor.")
                nesne = sinif()
                for g, a in zip(girdiler, args):
                    setattr(nesne, g, a)
                return nesne
            kur.__name__ = ad
            return kur
        if cesit == "değer":
            try:
                return self._c_deger(self._ct(c_donus).in_dll(self._k, yabanci).value
                                     if not c_donus.startswith("struct") else
                                     self._ct(c_donus).in_dll(self._k, yabanci), c_donus)
            except ValueError:
                raise LookupError(f"\"{ad}\" köprüde var ama C kitaplığında \"{yabanci}\" "
                                  "değeri bulunamadı.") from None
        f = self._islevler.get(ad)
        if f is None:
            try:
                f = getattr(self._k, yabanci)
            except AttributeError:
                raise LookupError(f"\"{ad}\" köprüde var ama C kitaplığında \"{yabanci}\" "
                                  "işlevi bulunamadı.") from None
            f.argtypes = [self._ct(t) for t in c_girdiler]
            f.restype = self._ct(c_donus)
            self._islevler[ad] = f

        def komut(*args):
            if len(args) != len(girdiler):
                raise TypeError(f"\"{ad}\" {len(girdiler)} girdi alıyor, burada {len(args)} verildi.")
            sonra = []
            c_args = [self._girdi(a, t, ad, g, sonra) for a, t, g in zip(args, c_girdiler, girdiler)]
            sonuc = f(*c_args)
            for s in sonra:
                s()
            return self._c_deger(sonuc, c_donus)
        komut.__name__ = ad
        return komut

    def __str__(self):
        return f"C kitaplığı {self._ozet['hedefler']['c']}"


def _tyd_kullan(dosya):
    ad = os.path.splitext(os.path.basename(dosya))[0]
    return importlib.import_module(ad)


# ------------------------------------------------------------------ ekran (sunucu kipi)
# Pencereli program Python gerektiriyorsa (yapay zekâ, kullan, Python kapısı) mantık burada
# çalışır; TYD oynatıcı (Flutter) yalnızca çizer. İkisi satır satır JSON konuşur:
#   Python → oynatıcı: {"tema": {...}, "pencere": {...}, "ogeler": [öğe, ...]}
#   oynatıcı → Python: {"olay": kimlik, "ad": "tıklanınca"} | {"bag": kimlik, "deger": v}
_EKRAN = {"tema": ("canlı", None), "stiller": {}}


def _tyd_ekran_tema(ad, ayarlar):
    _EKRAN["tema"] = (ad, ayarlar)


def _tyd_ekran_stil(ad, ayarlar):
    _EKRAN["stiller"][ad] = ayarlar


def _tyd_stil_al(ad):
    # kit.başlık: kitaplığın stili, kitaplık yüklenirken "başlık" adıyla kaydedildi
    f = _EKRAN["stiller"].get(ad) or _EKRAN["stiller"].get(ad.rsplit(".", 1)[-1])
    return dict(f()) if f else {}


class _Oge:
    def __init__(self, kurucu, ad, deger, ayarlar, olaylar, bag, satir):
        self.kurucu = kurucu
        self.ad, self.deger, self.ayarlar = ad, deger, ayarlar
        self.olay_adlari, self.bag, self.satir = olaylar or {}, bag, satir
        self.olaylar = {}
        self.cocuklar = []

    def __enter__(self):
        self.kurucu.yigin.append(self.cocuklar)
        return self

    def __exit__(self, tur, _deger, _iz):
        self.kurucu.yigin.pop()
        if tur is None and self.olay_adlari:
            # Olay işlevleri blokta tanımlandı: adlarıyla çağıranın yerellerinden alınır.
            import sys
            yereller = sys._getframe(1).f_locals
            for olay, ad in self.olay_adlari.items():
                if ad in yereller:
                    self.olaylar[olay] = yereller[ad]
        return False


class _Kurucu:
    def __init__(self):
        self.kok = []
        self.yigin = [self.kok]
        self.turlar = []            # içinde bulunulan ekran döngülerinin kaçıncı turda olduğu

    def dongu(self, gezilen):
        """Ekrandaki döngü (her / kez tekrarla): turun sırası öğelerin kimliğine girer."""
        for i, x in enumerate(gezilen):
            self.turlar.append(i)
            yield x
            self.turlar.pop()

    def oge(self, ad, deger, ayarlar, olaylar=None, bag=None, satir=0):
        import sys
        o = _Oge(self, ad, deger, ayarlar, olaylar, bag, satir)
        # Kimlik: öğenin satırı, kendi öğesinin içindeyse onun çağrıldığı yerler ve döngü turları.
        # Ekrandaki sırasına bakmaz; üstünde bir öğe belirip kaybolunca değişmez.
        cerceve = sys._getframe(1)
        o.degerler = cerceve.f_globals          # bağlanan değer öğenin yazıldığı dosyanındır
        yerler = [satir]
        while cerceve is not None and cerceve.f_code.co_name != "_tyd_ekran":
            cerceve = cerceve.f_back
            if cerceve is not None:
                yerler.append(cerceve.f_lasti)  # f_lineno uzun pencerede çok yavaş
        o.kimlik = ".".join(map(str, yerler[::-1])) + "".join(f"_{t}" for t in self.turlar)
        self.yigin[-1].append(o)
        return o

    def zamanlayici(self, her, sure, satir, islev):
        """her 1 saniyede: / 3 saniye sonra: görünmez bir öğedir; süreyi oynatıcı sayar,
        dolunca "çalışınca" olayını gönderir (cizici.dart)."""
        if self.durdurulan is not None and satir in self.durdurulan:
            self.gorulen_durmus.add(satir)     # bloğunda hata çıktı: ekrandan çıkana dek durur
            return None
        o = _Oge(self, "zamanlayıcı", None, {"her": her, "süre": sure}, None, None, satir)
        o.olaylar["çalışınca"] = islev
        o.kimlik = f"z{satir}"
        self.yigin[-1].append(o)
        return o

    # _tyd_arayuz_baslat verir: hatası çıkan zamanlayıcıların satırları ve bu çizimde
    # ekranda (durmuş olarak) görülenler.
    durdurulan = None
    gorulen_durmus = None

    def icerik_ekle(self, icerik):
        self.yigin[-1].extend(icerik)

    def icerikli(self, oge_islevi, *arg, **adli):
        """Kendi öğen alt öğelerle: blok içindekiler toplanır, kapanınca öğeye verilir."""
        kurucu = self

        class _Icerikli:
            def __enter__(self):
                self.cocuklar = []
                kurucu.yigin.append(self.cocuklar)
                return self

            def __exit__(self, tur, _d, _i):
                kurucu.yigin.pop()
                if tur is None:
                    oge_islevi(kurucu, *arg, _icerik=self.cocuklar, **adli)
                return False

        return _Icerikli()


def _json_deger(x):
    if x is None or isinstance(x, (bool, int, float, str)):
        return x
    return _tyd_yazi(x)


def _tyd_arayuz_baslat(ekran, oynatici, dizin):
    """Pencereyi açar: oynatıcıyı başlatır, her olaydan sonra ekranı yeniden kurup gönderir."""
    import json
    import os
    import subprocess
    import sys
    import threading
    import traceback

    program_dosyasi = ekran.__code__.co_filename
    isleyiciler = {}
    yazilanlar = {}             # kutunun kimliği: oynatıcıdan son gelen yazı (geri bildirilir)
    durdurulan = set()          # bloğunda hata çıkan zamanlayıcılar (satır)

    def kur():
        k = _Kurucu()
        k.durdurulan, k.gorulen_durmus = durdurulan, set()
        ekran(k)
        durdurulan.intersection_update(k.gorulen_durmus)   # ekrandan çıkan yeniden başlayabilir
        isleyiciler.clear()

        def cevir(o, yol):
            isleyiciler[yol] = o
            deger = o.deger
            if o.ad == "onay":
                deger = deger is True
            elif o.ad != "resim" or deger is not None:
                deger = "" if (o.ad == "giriş" and deger is None) else _tyd_yazi(deger)
            veri = {"ad": o.ad, "deger": deger, "k": yol, "s": o.satir,
                    "ayarlar": {a: _json_deger(v) for a, v in o.ayarlar.items()},
                    "olaylar": sorted(o.olaylar), "bag": o.bag is not None,
                    "cocuklar": hepsi(o.cocuklar, yol + "/")}
            if o.bag is not None:
                veri["bagAdi"] = o.bag
                if yol in yazilanlar:
                    veri["yazılan"] = yazilanlar[yol]
                if isinstance(o.deger, (int, float)) and not isinstance(o.deger, bool):
                    veri["sayı"] = True         # kutu sayı tutuyor (yazılanı _tyd_bag çevirir)
            return veri

        def hepsi(ogeler, ust):
            sonuc, sayim = [], {}
            for o in ogeler:
                n = sayim[o.kimlik] = sayim.get(o.kimlik, 0) + 1     # içerik iki kez yazılmış olabilir
                sonuc.append(cevir(o, ust + o.kimlik + (f"~{n}" if n > 1 else "")))
            return sonuc

        ogeler = hepsi(k.kok, "")
        _baslik, pencere = ekran.__defaults__[0]()
        tema_ad, tema_ayar = _EKRAN["tema"]
        return {"tema": {"ad": tema_ad, "ayarlar": {a: _json_deger(v) for a, v in
                                                     (tema_ayar() if tema_ayar else {}).items()}},
                "pencere": {a: _json_deger(v) for a, v in pencere.items()}, "ogeler": ogeler}

    def hata_yaz(e):
        satir = 0
        for cerceve in traceback.extract_tb(e.__traceback__):
            if cerceve.filename == program_dosyasi:
                satir = cerceve.lineno
        print(f"Hata ({satir}. satır): {_tyd_hata_metni(e)}", file=sys.stderr, flush=True)

    if oynatici is None or dizin is None:
        # EXE'ye dönüştürülmüş program: oynatıcı EXE'nin yanındaki tyd_oynatici klasöründe,
        # programın dosyaları da EXE'nin klasöründe.
        kok = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False)
                                              else sys.argv[0]))
        if dizin is None:
            dizin = kok
        if oynatici is None:
            if os.name == "nt":
                goreli = ("tyd_oynatici", "tyd_oynatici.exe")
            elif sys.platform == "darwin":
                goreli = ("tyd_oynatici", "tyd_oynatici.app", "Contents", "MacOS", "tyd_oynatici")
            else:
                goreli = ("tyd_oynatici", "tyd_oynatici")
            oynatici = os.path.join(kok, *goreli)
        if oynatici != "-" and not os.path.isfile(oynatici):
            print("Pencereyi çizen TYD oynatıcı bulunamadı; programın klasörünü bütün "
                  "olarak kopyaladığından emin ol.", file=sys.stderr, flush=True)
            return
    if oynatici == "-":
        # Önizleme paneli (IDE): ekran işaretli satırlarla stdout'a yazılır, olaylar stdin'den
        # gelir; programın kendi yazdırdıkları düz satır olarak kalır.
        def ekrana(metin):
            sys.__stdout__.write(_PANEL_ISARETI + metin + "\n")
            sys.__stdout__.flush()

        def olaylar():
            return iter(sys.stdin.readline, "")

        def bitir():
            pass
    else:
        baslik, pencere = ekran.__defaults__[0]()
        argumanlar = [oynatici, "--sunucu", f"--dizin={dizin}"]
        if baslik is not None:
            argumanlar.append(f"--baslik={_tyd_yazi(baslik)}")
        for ad, arg in (("genişlik", "--genislik="), ("yükseklik", "--yukseklik=")):
            if isinstance(pencere.get(ad), (int, float)):
                argumanlar.append(arg + str(int(pencere[ad])))
        p = subprocess.Popen(argumanlar, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE,
                             creationflags=0x08000000 if os.name == "nt" else 0)

        def hatalari_aktar():
            for satir in iter(p.stderr.readline, b""):
                if not satir.startswith((b"[IMPORTANT:flutter/", b"[ERROR:flutter/")):
                    sys.stderr.write(satir.decode("utf-8", "replace").replace("\r\n", "\n"))
                    sys.stderr.flush()

        threading.Thread(target=hatalari_aktar, daemon=True).start()

        def ekrana(metin):
            try:
                p.stdin.write((metin + "\n").encode("utf-8"))
                p.stdin.flush()
            except OSError:
                pass

        def olaylar():
            return (b.decode("utf-8", "replace") for b in iter(p.stdout.readline, b""))

        def bitir():
            p.wait()

    def gonder():
        try:
            veri = kur()
        except Exception as e:      # ekran kurulamadı: önceki hâl kalır
            hata_yaz(e)
            return
        ekrana(json.dumps(veri, ensure_ascii=False))

    gonder()
    for satir in olaylar():
        try:
            m = json.loads(satir)
        except ValueError:
            continue
        if not isinstance(m, dict):
            continue
        o = isleyiciler.get(m.get("bag") or m.get("olay"))
        if o is None:
            continue
        try:
            if "bag" in m and o.bag:
                if isinstance(m.get("deger"), str):
                    yazilanlar[m["bag"]] = m["deger"]
                o.degerler[o.bag] = _tyd_bag(o.degerler.get(o.bag), m.get("deger"))
            elif "olay" in m and m.get("ad") in o.olaylar:
                o.olaylar[m["ad"]]()
        except Exception as e:      # olaydaki hata pencereyi kapatmaz
            hata_yaz(e)
            if o.ad == "zamanlayıcı":
                durdurulan.add(o.satir)   # aynı hata durmadan yağmasın: zamanlayıcı durur
        gonder()
    bitir()


# Python'un 1000 çağrılık sınırı topla(1000) gibi doğru programlara yetmez (öteki hedefler yapar).
sys.setrecursionlimit(max(sys.getrecursionlimit(), 6000 if sys.version_info >= (3, 11) else 2000))

for _ad, _deger in list(globals().items()):
    if _ad.startswith("_tyd_") or _ad in ("_TydTur", "_TydAlanTanimi", "_TydTaze"):
        setattr(builtins, _ad, _deger)
