"""TYD'nin hazır kitaplıkları: kullan dosya | tarih | internet | veritabanı.

Bu dosya tek başına çalışır: çalıştırma sırasında programın klasörüne
`_tyd_standart.py` adıyla kopyalanır. Yalnızca Python'un kendi modüllerini
kullanır (Windows, Linux ve macOS'ta aynı çalışır). Adlar ve imzalar
tyd/alanlar.py ile aynıdır; tests/tyd/test_standart.py uyumu denetler.

Göreli dosya yolları programın klasörüne göredir (program orada çalışır).
"""
import datetime as _dt
import json as _json
import os as _os
import sqlite3 as _sqlite3
import time as _time
import urllib.error as _ue
import urllib.request as _ur


class TydHatasi(ValueError):
    pass


class DosyaHatasi(TydHatasi):
    pass


class TarihHatasi(TydHatasi):
    pass


class InternetHatasi(TydHatasi):
    pass


class VeritabaniHatasi(TydHatasi):
    pass


def _yazi(x):
    if x is True:
        return "doğru"
    if x is False:
        return "yanlış"
    if x is None:
        return "yok"
    if isinstance(x, float) and x == int(x) and abs(x) < 2 ** 53:
        return str(int(x))
    if isinstance(x, list):
        return "liste(" + ", ".join(_tirnakli(e) for e in x) + ")"
    return str(x)


def _tirnakli(x):
    return f"\"{x}\"" if isinstance(x, str) else _yazi(x)


def _sayi(x, ad):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise TydHatasi(f"\"{ad}\" bir sayı olmalı; burada \"{_yazi(x)}\" var.")
    return x


# ------------------------------------------------------------------ kayıt
class Kayit:
    """JSON nesnesi ya da veritabanı satırı: alanlarına noktayla ulaşılır (kişi.ad)."""

    def __init__(self, alanlar):
        object.__setattr__(self, "_a", dict(alanlar))

    def __getattr__(self, ad):
        a = object.__getattribute__(self, "_a")
        if ad in a:
            return a[ad]
        raise AttributeError(f"Bu kayıtta \"{ad}\" yok; olanlar: {', '.join(a) or '(boş)'}.")

    def __setattr__(self, ad, deger):
        self._a[ad] = deger

    def öğe(self, anahtar):
        if isinstance(anahtar, int) and not isinstance(anahtar, bool):
            degerler = list(self._a.values())
            if not 1 <= anahtar <= len(degerler):
                raise TydHatasi(f"Kayıtta {anahtar}. değer yok, {len(degerler)} değer var.")
            return degerler[anahtar - 1]
        return getattr(self, str(anahtar))

    def anahtarlar(self):
        return list(self._a)

    def __eq__(self, o):
        return isinstance(o, Kayit) and o._a == self._a

    def __str__(self):
        return "kayıt(" + ", ".join(f"{k}: {_tirnakli(v)}" for k, v in self._a.items()) + ")"

    __repr__ = __str__


# kaydet sözlüğü bu işaretle saklar: {"(sözlük)": {"Ece": 90}} (anahtarlarda sayı varsa
# [[anahtar, değer], ...]). yükle onu yine sözlük olarak verir; işaretsiz JSON nesneleri
# (internetten gelen veri, veritabanı satırı, kendi türünden nesne) kayıt olur. Dart'taki
# karşılığı (hazir_kitapliklar.dart) aynı içeriği yazar ve aynı değeri okur.
_SOZLUK_ISARETI = "(sözlük)"


def _sozluk_anahtari_mi(k):
    return isinstance(k, (str, int, float)) and not isinstance(k, bool)


def _tyd_den(x):
    """JSON → TYD değeri: diziler liste, işaretli nesneler sözlük, öteki nesneler Kayit olur."""
    if isinstance(x, dict):
        if len(x) == 1 and _SOZLUK_ISARETI in x:
            ic = x[_SOZLUK_ISARETI]
            if isinstance(ic, dict):
                return {k: _tyd_den(v) for k, v in ic.items()}
            if isinstance(ic, list) and all(isinstance(c, list) and len(c) == 2
                                            and _sozluk_anahtari_mi(c[0]) for c in ic):
                return {c[0]: _tyd_den(c[1]) for c in ic}
        return Kayit({k: _tyd_den(v) for k, v in x.items()})
    if isinstance(x, list):
        return [_tyd_den(e) for e in x]
    return x


def _kendi_turu_mu(x):
    """TYD'de `tür Ad:` ile yazılmış türden bir nesne mi (çalışma kitaplığının _TydTur'u)?"""
    return any(t.__name__ == "_TydTur" for t in type(x).__mro__[1:])


def _json_e(x, isaretli=True):
    """TYD değeri → JSON. isaretli (kaydet): sözlük işaretiyle saklanır; işaretsiz (internet,
    SQL değeri): sözlük düz JSON nesnesi olur. Kendi türünden nesne alanlarıyla saklanır."""
    if isinstance(x, Kayit):
        return {k: _json_e(v, isaretli) for k, v in x._a.items()}
    if isinstance(x, dict):
        if not isaretli:
            return {(k if isinstance(k, str) else _yazi(k)): _json_e(v, False) for k, v in x.items()}
        if all(isinstance(k, str) for k in x):
            return {_SOZLUK_ISARETI: {k: _json_e(v) for k, v in x.items()}}
        return {_SOZLUK_ISARETI: [[k, _json_e(v)] for k, v in x.items()]}
    if _kendi_turu_mu(x):
        return {a: _json_e(getattr(x, a), isaretli) for a, _v in type(x)._tyd_alanlar}
    if isinstance(x, (list, tuple)):
        return [_json_e(e, isaretli) for e in x]
    if isinstance(x, Zaman):
        return str(x)
    if x is None or isinstance(x, (str, int, float, bool)):
        return x
    return _yazi(x)


def _sql_degeri(d):
    """SQL'e verilen değer: yazı, sayı ve yok olduğu gibi; tarih yazısıyla; liste, sözlük,
    kayıt ... düz JSON yazısı olarak (Dart'taki gibi)."""
    if isinstance(d, int) and not -2 ** 63 <= d < 2 ** 63:
        raise VeritabaniHatasi("Bu sayı veritabanı için çok büyük; yazı olarak sakla: yazıya(sayı).")
    if d is None or isinstance(d, (str, int, float, bool)):
        return d
    if isinstance(d, Zaman):
        return str(d)
    return _json.dumps(_json_e(d, False), ensure_ascii=False, separators=(",", ":"))


# ------------------------------------------------------------------ dosya
class _Dosya:
    """kullan dosya: yazı dosyaları, klasörler ve değer kaydetme."""

    @staticmethod
    def _var(yol):
        if not _os.path.exists(yol):
            raise DosyaHatasi(f"\"{yol}\" diye bir dosya bulamadım. Adını ve klasörünü kontrol et.")
        if _os.path.isdir(yol):
            raise DosyaHatasi(f"\"{yol}\" bir klasör, dosya değil.")

    def oku(self, yol):
        self._var(yol)
        with open(yol, encoding="utf-8-sig") as f:
            return f.read()

    def satırlar(self, yol):
        return self.oku(yol).splitlines()

    def yaz(self, yol, metin):
        with open(yol, "w", encoding="utf-8") as f:
            f.write(_yazi(metin))

    def ekle(self, yol, metin):
        """Dosyanın sonuna bir satır ekler (dosya yoksa açılır)."""
        bas = ""
        if _os.path.isfile(yol) and _os.path.getsize(yol):
            with open(yol, "rb") as f:
                f.seek(-1, 2)
                if f.read(1) != b"\n":
                    bas = "\n"          # yaz ile yazılan son satır yeni satırla bitmiyordu
        with open(yol, "a", encoding="utf-8") as f:
            f.write(bas + _yazi(metin) + "\n")

    def var_mı(self, yol):
        return _os.path.exists(yol)

    def sil(self, yol):
        self._var(yol)
        _os.remove(yol)

    def klasör_yap(self, yol):
        _os.makedirs(yol, exist_ok=True)

    def içindekiler(self, klasör="."):
        if not _os.path.isdir(klasör):
            raise DosyaHatasi(f"\"{klasör}\" diye bir klasör bulamadım.")
        return sorted(_os.listdir(klasör), key=str.lower)

    def kaydet(self, yol, değer):
        """Listeyi, sözlüğü, kaydı, sayıyı ... olduğu gibi saklar; yükle ile geri alınır
        (kendi türünden nesne alanlarıyla saklanır, kayıt olarak geri gelir)."""
        with open(yol, "w", encoding="utf-8") as f:
            _json.dump(_json_e(değer), f, ensure_ascii=False, indent=2)

    def yükle(self, yol):
        self._var(yol)
        try:
            with open(yol, encoding="utf-8-sig") as f:
                return _tyd_den(_json.load(f))
        except ValueError:
            raise DosyaHatasi(f"\"{yol}\" kaydet ile saklanmış bir dosyaya benzemiyor.") from None


# ------------------------------------------------------------------ tarih
_GUNLER = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")
_AYLAR = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos",
          "Eylül", "Ekim", "Kasım", "Aralık")


class Zaman:
    """Bir gün ve saat. Özellikleri okunur; değiştirmek için ekle ile yenisi yapılır."""

    def __init__(self, d):
        object.__setattr__(self, "_d", d)

    def __setattr__(self, ad, _deger):
        raise TarihHatasi(f"Bir tarihin \"{ad}\" değeri değiştirilemez; yenisi için "
                        f"ekle(...) ya da tarih.oluştur(...) kullan.")

    yıl = property(lambda s: s._d.year)
    ay = property(lambda s: s._d.month)
    gün = property(lambda s: s._d.day)
    saat = property(lambda s: s._d.hour)
    dakika = property(lambda s: s._d.minute)
    saniye = property(lambda s: s._d.second)
    haftanın_günü = property(lambda s: s._d.isoweekday())
    gün_adı = property(lambda s: _GUNLER[s._d.weekday()])
    ay_adı = property(lambda s: _AYLAR[s._d.month - 1])

    def ekle(self, gün=0, hafta=0, saat=0, dakika=0, saniye=0):
        fark = _dt.timedelta(days=_sayi(gün, "gün"), weeks=_sayi(hafta, "hafta"),
                             hours=_sayi(saat, "saat"), minutes=_sayi(dakika, "dakika"),
                             seconds=_sayi(saniye, "saniye"))
        return Zaman(self._d + fark)

    def _diger(self, diger):
        if not isinstance(diger, Zaman):
            raise TarihHatasi("Karşılaştırmak için bir tarih ver (ör. tarih.bugün()).")
        return diger._d

    def gün_farkı(self, diğer):
        """Bu tarihten diğerine kaç gün var (diğeri önceyse eksi)."""
        return (self._diger(diğer).date() - self._d.date()).days

    def saniye_farkı(self, diğer):
        return round((self._diger(diğer) - self._d).total_seconds(), 3)

    def önce_mi(self, diğer):
        return self._d < self._diger(diğer)

    def uzun(self):
        """3 Aralık 2026 Perşembe"""
        return f"{self.gün} {self.ay_adı} {self.yıl} {self.gün_adı}"

    def saat_yazısı(self):
        return f"{self.saat:02d}:{self.dakika:02d}"

    def __eq__(self, o):
        return isinstance(o, Zaman) and o._d == self._d

    # t1 < t2 (önce mi?) ve liste.sırala(): tarihler zaman sırasına göre
    def __lt__(self, o):
        return self._d < o._d if isinstance(o, Zaman) else NotImplemented

    def __gt__(self, o):
        return self._d > o._d if isinstance(o, Zaman) else NotImplemented

    def __le__(self, o):
        return self._d <= o._d if isinstance(o, Zaman) else NotImplemented

    def __ge__(self, o):
        return self._d >= o._d if isinstance(o, Zaman) else NotImplemented

    def __hash__(self):
        return hash(self._d)

    def __str__(self):
        d = self._d
        if (d.hour, d.minute, d.second) == (0, 0, 0):
            return f"{d.day:02d}.{d.month:02d}.{d.year}"
        return f"{d.day:02d}.{d.month:02d}.{d.year} {d.hour:02d}:{d.minute:02d}"

    __repr__ = __str__


_BICIMLER = ("%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M", "%d.%m.%Y", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S",
             "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%H:%M")


class _Tarih:
    """kullan tarih: bugünün tarihi, saat, gün sayma ve bekleme."""

    def şimdi(self):
        return Zaman(_dt.datetime.now().replace(microsecond=0))

    def bugün(self):
        return Zaman(_dt.datetime.combine(_dt.date.today(), _dt.time()))

    def oluştur(self, yıl, ay, gün, saat=0, dakika=0, saniye=0):
        try:
            return Zaman(_dt.datetime(*(int(_sayi(v, a)) for v, a in (
                (yıl, "yıl"), (ay, "ay"), (gün, "gün"), (saat, "saat"), (dakika, "dakika"),
                (saniye, "saniye")))))
        except ValueError:
            raise TarihHatasi(f"{_yazi(gün)}.{_yazi(ay)}.{_yazi(yıl)} diye bir tarih yok.") from None

    def oku(self, metin):
        """"03.12.2026", "03.12.2026 14:30", "2026-12-03" ya da "14:30" yazısından tarih."""
        s = _yazi(metin).strip()
        for b in _BICIMLER:
            try:
                d = _dt.datetime.strptime(s, b)
            except ValueError:
                continue
            if b == "%H:%M":
                d = _dt.datetime.combine(_dt.date.today(), d.time())
            return Zaman(d)
        raise TarihHatasi(f"\"{s}\" bir tarih olarak okunamadı; şöyle yaz: \"03.12.2026\" "
                        f"ya da \"03.12.2026 14:30\".")

    def bekle(self, saniye):
        if _sayi(saniye, "saniye") < 0:
            raise TarihHatasi("Eksi saniye beklenemez.")
        son = _time.monotonic() + saniye
        while (kalan := son - _time.monotonic()) > 0:
            _time.sleep(min(kalan, 0.05))          # azar azar: Durdur beklemeyi de keser


# ------------------------------------------------------------------ internet
_TARAYICI = "TurKod-TYD/1.0"


def _istek(adres, veri=None, sure=20):
    adres = _yazi(adres).strip()
    if not adres.lower().startswith(("http://", "https://")):
        raise InternetHatasi(f"\"{adres}\" bir internet adresine benzemiyor; https:// ile başlamalı.")
    basliklar = {"User-Agent": _TARAYICI}
    if veri is not None:
        basliklar["Content-Type"] = "application/json; charset=utf-8"
    istek = _ur.Request(adres, data=veri, headers=basliklar)
    try:
        return _ur.urlopen(istek, timeout=sure)
    except _ue.HTTPError as e:
        nedenler = {401: "giriş gerekiyor", 403: "bu sayfaya izin yok", 404: "sayfa bulunamadı",
                    429: "çok sık istek yapıldı, biraz bekle", 500: "sitede bir sorun var",
                    503: "site şu an meşgul"}
        raise InternetHatasi(f"{adres} açılamadı: {nedenler.get(e.code, 'site hata verdi')} "
                        f"({e.code}).") from None
    except (_ue.URLError, OSError) as e:
        neden = getattr(e, "reason", e)
        if "timed out" in str(neden).lower():
            raise InternetHatasi(f"{adres} çok geç cevap verdi; internetini kontrol edip "
                            f"yeniden dene.") from None
        raise InternetHatasi(f"{adres} adresine bağlanamadım. İnternete bağlı mısın? "
                        f"Adres doğru mu?") from None


def _oku(yanit):
    with yanit:
        ham = yanit.read()
        kod = yanit.headers.get_content_charset() or "utf-8"
    return ham.decode(kod, "replace")


class _Internet:
    """kullan internet: sayfa ve veri alma, dosya indirme, veri gönderme."""

    def al(self, adres):
        return _oku(_istek(adres))

    def veri_al(self, adres):
        """JSON veren bir adresten liste / kayıt."""
        metin = _oku(_istek(adres))
        try:
            return _tyd_den(_json.loads(metin))
        except ValueError:
            raise InternetHatasi(f"{_yazi(adres)} veri (JSON) vermedi; yazı için internet.al "
                            f"kullan.") from None

    def indir(self, adres, dosya):
        yanit = _istek(adres, sure=60)
        with yanit, open(dosya, "wb") as f:
            while True:
                parca = yanit.read(65536)
                if not parca:
                    break
                f.write(parca)

    def gönder(self, adres, değer):
        """Değeri JSON olarak gönderir; sitenin cevabını yazı olarak verir."""
        veri = _json.dumps(_json_e(değer, False), ensure_ascii=False).encode("utf-8")
        return _oku(_istek(adres, veri=veri))


# ------------------------------------------------------------------ veritabanı
class Veritabani:
    """SQLite veritabanı dosyası. Satırlar kayıt olarak gelir (satır.ad)."""

    def __init__(self, yol):
        self._yol = yol
        try:
            self._b = _sqlite3.connect(yol)
        except _sqlite3.Error:
            raise VeritabaniHatasi(f"\"{yol}\" veritabanı açılamadı.") from None

    def _calistir(self, sql, degerler):
        if self._b is None:
            raise VeritabaniHatasi("Veritabanı kapatıldı; yeniden açmak için veritabanı.aç(...).")
        try:
            return self._b.execute(_yazi(sql), [_sql_degeri(d) for d in degerler])
        except _sqlite3.Error as e:
            raise VeritabaniHatasi(_sql_hatasi(str(e))) from None

    def çalıştır(self, sql, *değerler):
        """Tablo kurma, ekleme, silme, güncelleme (değerler ? yerine konur)."""
        self._calistir(sql, değerler)
        self._b.commit()

    def sorgula(self, sql, *değerler):
        imlec = self._calistir(sql, değerler)
        adlar = [s[0] for s in imlec.description or ()]
        return [Kayit(zip(adlar, satir)) for satir in imlec.fetchall()]

    def ilk(self, sql, *değerler):
        satirlar = self.sorgula(sql, *değerler)
        return satirlar[0] if satirlar else None

    def tablolar(self):
        return [k.name for k in self.sorgula(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' "
            "AND name != '_tyd_degerler' ORDER BY name")]

    # Kolay saklama: SQL bilmeden ad → değer.
    def kaydet(self, ad, değer):
        self._calistir("CREATE TABLE IF NOT EXISTS _tyd_degerler (ad TEXT PRIMARY KEY, deger TEXT)", ())
        self._calistir("INSERT OR REPLACE INTO _tyd_degerler VALUES (?, ?)",
                       (_yazi(ad), _json.dumps(_json_e(değer), ensure_ascii=False,
                                               separators=(",", ":"))))
        self._b.commit()

    def al(self, ad, varsayılan=None):
        self._calistir("CREATE TABLE IF NOT EXISTS _tyd_degerler (ad TEXT PRIMARY KEY, deger TEXT)", ())
        satir = self._calistir("SELECT deger FROM _tyd_degerler WHERE ad = ?", (_yazi(ad),)).fetchone()
        return _tyd_den(_json.loads(satir[0])) if satir else varsayılan

    def kapat(self):
        if self._b is not None:
            self._b.close()
            self._b = None

    def __str__(self):
        return f"veritabanı(\"{self._yol}\")"


_SQL = (
    ("no such table: ", "\"{}\" diye bir tablo yok; önce CREATE TABLE ile kur."),
    ("no such column: ", "\"{}\" diye bir sütun yok."),
    ("UNIQUE constraint failed: ", "Bu değer zaten var ({}); aynısı iki kez eklenemez."),
    ("table ", "Tablo zaten var: {}. Yalnızca yoksa kurmak için: CREATE TABLE IF NOT EXISTS ..."),
    ("near ", "SQL cümlesinde yazım yanlışı var, şuranın yakınında: {}"),
    ("Incorrect number of bindings supplied", "? sayısı ile verilen değer sayısı tutmuyor.{}"),
)


def _sql_hatasi(ileti):
    for bas, tr in _SQL:
        if ileti.startswith(bas):
            kalan = ileti[len(bas):]
            if bas == "table ":
                kalan = kalan.replace(" already exists", "")
            if bas == "near ":
                kalan = kalan.replace(": syntax error", "")
            if bas.startswith("Incorrect"):
                kalan = ""
            return tr.format(kalan)
    return f"Veritabanı hatası: {ileti}"


class _VeritabaniAlani:
    """kullan veritabanı"""

    def aç(self, yol):
        return Veritabani(_yazi(yol))


# ------------------------------------------------------------------ matematik
# kullan matematik: saf hesap. Açılar DERECE cinsindendir (oyundaki nesne.açı gibi). Dart
# (yorumlayici.dart TydMatematik), JavaScript (tyd_calisma.js) ve oyun (tyd_oyun.gd)
# karşılıkları aynı adları, aynı sonuçları ve aynı iletileri verir: tam değerler tam sayı
# olur; açı hesapları 12 basamağa yuvarlanır (sin(30) = 0.5, cos(90) = 0).
import builtins as _builtins  # noqa: E402
import math as _math  # noqa: E402
import random as _random  # noqa: E402


class MatematikHatasi(TydHatasi):
    pass


def _m_tur(x):
    if isinstance(x, bool):
        return "doğru/yanlış"
    if x is None:
        return "yok"
    if isinstance(x, str):
        return "yazı"
    if isinstance(x, list):
        return "liste"
    if isinstance(x, dict):
        return "sözlük"
    return type(x).__name__


def _m_sayi(x, ad):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise MatematikHatasi(f"\"{ad}\" bir sayı bekliyor; burada {_m_tur(x)} var.")
    return x


def _m_sade(x):
    """Tam değer tam sayı olur (2.0 → 2); sonsuz / tanımsız sonuç hatadır."""
    if isinstance(x, int):
        return x
    if x != x or x in (float("inf"), float("-inf")):
        raise MatematikHatasi("Sonuç çok büyük; hesaplanamıyor.")
    return int(x) if x == int(x) and abs(x) < 2 ** 53 else x


def _m_tam(x):
    """Tam sayı ya da 2 üzeri 53'ten küçük tam değerli ondalık (2.0): ikisi de tam sayıdır."""
    return isinstance(x, int) or -2.0 ** 53 < x < 2.0 ** 53 and x.is_integer()


_M_BIT = 100000          # calisma.py _EN_BUYUK: yaklaşık 30 bin basamak


def _m_us(x, y):
    """Tam sayının tam üssü: matematik.üs(2, 100) tam çıkar."""
    if abs(x) > 1 and (abs(x).bit_length() - 1) * y >= _M_BIT or (r := x ** y).bit_length() > _M_BIT:
        raise MatematikHatasi("Sayı çok büyüdü: 30 bin basamaktan uzun sayılarla hesap yapamam.")
    return r


def _m_yuvarla(x, yukari):
    """Aşağı / yukarı yuvarlar: 7.999999999999999 sekizdir; çok büyük a / b tam bölümden bulunur."""
    if isinstance(x, int):
        return x
    if -2.0 ** 53 < x < 2.0 ** 53:
        t = _math.floor(x + 0.5)
        if t == x or abs(x - t) < 0.001 and abs(x - t) <= 5e-13 * abs(x + t):
            return t
        return _math.ceil(x) if yukari else _math.floor(x)
    son = getattr(_builtins, "_tyd_son_bolum", (None, 0, 1))
    if x == son[0]:
        return -(-son[1] // son[2]) if yukari else son[1] // son[2]
    return _m_sade(x)


def _m_yuv12(x):
    k = _math.floor(abs(x) * 1e12 + 0.5) / 1e12
    return -k if x < 0 else k


def _m_radyan(a):
    return a * _math.pi / 180


class _Matematik:
    """kullan matematik"""
    pi = _math.pi

    def __setattr__(self, ad, deger):
        raise MatematikHatasi(f"Bu değere \"{ad}\" verilemez.")

    def karekök(self, x):
        x = _m_sayi(x, "karekök")
        if x < 0:
            raise MatematikHatasi("Eksi bir sayının karekökü alınamaz.")
        return _m_sade(_math.sqrt(x))

    def üs(self, x, y):
        x, y = _m_sayi(x, "üs"), _m_sayi(y, "üs")
        if x == 0 and y < 0:
            raise MatematikHatasi("Sıfıra bölünemez.")
        if x < 0 and y != _math.floor(y):
            raise MatematikHatasi("Eksi bir sayının kesirli üssü alınamaz.")
        if y >= 0 and _m_tam(x) and _m_tam(y):
            return _m_us(int(x), int(y))
        x, y = float(x), float(y)
        try:
            return _m_sade(_math.pow(x, y))
        except OverflowError:
            raise MatematikHatasi("Sonuç çok büyük; hesaplanamıyor.") from None

    def sin(self, açı):
        return _m_sade(_m_yuv12(_math.sin(_m_radyan(_m_sayi(açı, "sin")))))

    def cos(self, açı):
        return _m_sade(_m_yuv12(_math.cos(_m_radyan(_m_sayi(açı, "cos")))))

    def tan(self, açı):
        r = _m_radyan(_m_sayi(açı, "tan"))
        if _m_yuv12(_math.cos(r)) == 0:
            raise MatematikHatasi(f"{_yazi(açı)} derecenin tanjantı yok (tanımsız).")
        return _m_sade(_m_yuv12(_math.tan(r)))

    def aşağı_yuvarla(self, x):
        return _m_yuvarla(_m_sayi(x, "aşağı_yuvarla"), False)

    def yukarı_yuvarla(self, x):
        return _m_yuvarla(_m_sayi(x, "yukarı_yuvarla"), True)

    def rastgele_ondalık(self):
        return _random.random()

    def uzaklık(self, x1, y1, x2, y2):
        x1, y1, x2, y2 = (_m_sayi(v, "uzaklık") for v in (x1, y1, x2, y2))
        dx, dy = float(x2 - x1), float(y2 - y1)
        return _m_sade(_math.sqrt(dx * dx + dy * dy))

    def açı(self, x1, y1, x2, y2):
        x1, y1, x2, y2 = (_m_sayi(v, "açı") for v in (x1, y1, x2, y2))
        if x1 == x2 and y1 == y2:
            raise MatematikHatasi("İki nokta aynı yerde; aradaki açı bulunamaz.")
        dx, dy = float(x2 - x1), float(y2 - y1)
        return _m_sade(_m_yuv12(_math.atan2(dy, dx) * 180 / _math.pi))

    def __str__(self):
        return "matematik kitaplığı"


dosya = _Dosya()
tarih = _Tarih()
internet = _Internet()
veritabanı = _VeritabaniAlani()
matematik = _Matematik()
