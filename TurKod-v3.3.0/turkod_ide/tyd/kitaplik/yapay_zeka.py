"""TYD yapay zekâ alanı (`kullan yapay_zekâ olarak yz`).

Bu dosya tek başına çalışır (turkod_ide paketini içe aktarmaz): çalıştırmada
programın klasörüne `_tyd_yapay_zeka.py` adıyla kopyalanır. Adlar Türkçe
tasarlanmıştır (çeviri değil); denetçinin bildiği imzalar tyd/alanlar.py'dedir.

Arkada scikit-learn çalışır (yalnızca model kurulunca yüklenir); veri tablosu saf
Python'dur. Bütün hatalar Türkçedir ve mümkünse doğrusunu önerir.
"""
import csv
import json
import os
import pickle
import random

__all__ = ["veri_oku", "tablo", "örnek_veri", "sınıflandırıcı", "tahminci", "kümeleyici", "yükle"]

_KURULUM = ("Yapay zekâ için \"makine öğrenme araçları\" kütüphanesi kurulu değil. "
            "Terminale şunu yazın: pip yükle makine_öğrenme_araçları")


class YapayZekaHatasi(ValueError):
    pass


# ------------------------------------------------------------------ yardımcılar
def _yazi(x):
    if x is True:
        return "doğru"
    if x is False:
        return "yanlış"
    if x is None:
        return "yok"
    if hasattr(x, "item") and not isinstance(x, (list, str)):
        x = x.item()
    if isinstance(x, float):
        if x == int(x) and abs(x) < 1e15:
            return str(int(x))
        return "%.6g" % x
    return str(x)


def _sade(x):
    """numpy sayılarını ve dizilerini TYD değerlerine çevirir."""
    if hasattr(x, "tolist"):
        x = x.tolist()
    if isinstance(x, list):
        return [_sade(e) for e in x]
    if isinstance(x, float) and x == int(x) and abs(x) < 1e15:
        return int(x)
    return x


def _mesafe(a, b):
    onceki = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        simdi = [i]
        for j, cb in enumerate(b, 1):
            simdi.append(min(onceki[j] + 1, simdi[j - 1] + 1, onceki[j - 1] + (ca != cb)))
        onceki = simdi
    return onceki[-1]


def _oneri(ad, adaylar):
    adaylar = [a for a in adaylar if a != ad]
    if not adaylar:
        return ""
    en = min(adaylar, key=lambda a: _mesafe(ad.lower(), a.lower()))
    if _mesafe(ad.lower(), en.lower()) <= max(1, len(ad) // 3):
        return f" \"{en}\" mu demek istediniz?"
    return ""


def _sayi_mi(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _sklearn():
    try:
        import sklearn  # noqa: F401
    except ImportError:
        raise YapayZekaHatasi(_KURULUM) from None


# ------------------------------------------------------------------ tablo
class Tablo:
    """Sütunlu veri: her sütunun bir adı ve eşit uzunlukta değerleri vardır."""

    def __init__(self, sutunlar):
        self._s = {ad: list(degerler) for ad, degerler in sutunlar.items()}
        boylar = {len(v) for v in self._s.values()}
        if len(boylar) > 1:
            raise YapayZekaHatasi("Tablonun sütunları aynı uzunlukta olmalı; burada "
                                  + ", ".join(f"{a}: {len(v)}" for a, v in self._s.items()) + ".")

    # -- temel
    def __len__(self):
        return self.satır_sayısı()

    def satır_sayısı(self):
        return len(next(iter(self._s.values()), []))

    def sütunlar(self):
        return list(self._s)

    def _sutun_adi(self, ad):
        if ad not in self._s:
            raise YapayZekaHatasi(f"Tabloda \"{_yazi(ad)}\" diye bir sütun yok."
                                  + _oneri(str(ad), self._s)
                                  + f" Sütunlar: {', '.join(self._s)}.")
        return ad

    def sütun(self, ad):
        return list(self._s[self._sutun_adi(ad)])

    def satır(self, sira):
        n = self.satır_sayısı()
        if not isinstance(sira, int) or not 1 <= sira <= n:
            raise YapayZekaHatasi(f"Tabloda {_yazi(sira)}. satır yok; tabloda {n} satır var.")
        return [v[sira - 1] for v in self._s.values()]

    def _satirlar(self, siralar):
        return Tablo({a: [v[i] for i in siralar] for a, v in self._s.items()})

    def ilk(self, kac=5):
        return self._satirlar(range(min(int(kac), self.satır_sayısı())))

    def seç(self, *adlar):
        return Tablo({a: self._s[self._sutun_adi(a)] for a in adlar})

    def süz(self, sutun, deger):
        v = self._s[self._sutun_adi(sutun)]
        return self._satirlar([i for i, x in enumerate(v) if x == deger])

    def _sayilar(self, sutun):
        v = [x for x in self._s[self._sutun_adi(sutun)] if x is not None]
        if not v or not all(_sayi_mi(x) for x in v):
            raise YapayZekaHatasi(f"\"{sutun}\" sütunu sayılardan oluşmuyor.")
        return v

    def ortalama(self, sutun):
        v = self._sayilar(sutun)
        return _sade(sum(v) / len(v))

    def en_büyük(self, sutun):
        return max(self._s[self._sutun_adi(sutun)])

    def en_küçük(self, sutun):
        return min(self._s[self._sutun_adi(sutun)])

    def özet(self):
        satirlar = [f"{self.satır_sayısı()} satır, {len(self._s)} sütun"]
        for a, v in self._s.items():
            dolu = [x for x in v if x is not None]
            if dolu and all(_sayi_mi(x) for x in dolu):
                satirlar.append(f"  {a}: sayı, en küçük {_yazi(min(dolu))}, en büyük "
                                f"{_yazi(max(dolu))}, ortalama {_yazi(sum(dolu) / len(dolu))}")
            else:
                farkli = sorted({_yazi(x) for x in dolu})
                ornek = ", ".join(farkli[:5]) + (" ..." if len(farkli) > 5 else "")
                satirlar.append(f"  {a}: yazı, {len(farkli)} farklı değer ({ornek})")
        return "\n".join(satirlar)

    # -- eğitim / test
    def _bolum(self, oran, tohum):
        if not _sayi_mi(oran) or not 0 < oran < 1:
            raise YapayZekaHatasi("Oran 0 ile 1 arasında olmalı; örneğin 0.8 (yüzde 80 eğitim).")
        siralar = list(range(self.satır_sayısı()))
        random.Random(tohum).shuffle(siralar)
        k = int(round(len(siralar) * oran))
        return siralar[:k], siralar[k:]

    def eğitim_kısmı(self, oran=0.8, tohum=0):
        return self._satirlar(self._bolum(oran, tohum)[0])

    def test_kısmı(self, oran=0.8, tohum=0):
        return self._satirlar(self._bolum(oran, tohum)[1])

    # -- dosya ve grafik
    def kaydet(self, dosya):
        with open(dosya, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(self.sütunlar())
            for i in range(self.satır_sayısı()):
                w.writerow([v[i] for v in self._s.values()])

    def çiz(self, x=None, y=None, renk=None, başlık=None):
        try:
            import matplotlib.pyplot as plt
        except ImportError:
            raise YapayZekaHatasi("Grafik için \"grafik çizimi\" kütüphanesi kurulu değil. "
                                  "Terminale şunu yazın: pip yükle grafik_çizimi") from None
        sayisal = [a for a in self._s if all(_sayi_mi(v) for v in self._s[a] if v is not None)]
        x = self._sutun_adi(x) if x is not None else (sayisal[0] if sayisal else None)
        y = self._sutun_adi(y) if y is not None else (sayisal[1] if len(sayisal) > 1 else None)
        if x is None or y is None:
            raise YapayZekaHatasi("Çizmek için iki sayı sütunu gerekli: çiz(x: \"...\", y: \"...\").")
        fig, ax = plt.subplots()
        if renk is not None:
            r = self._s[self._sutun_adi(renk)]
            for grup in sorted(set(r), key=_yazi):
                s = [i for i, v in enumerate(r) if v == grup]
                ax.scatter([self._s[x][i] for i in s], [self._s[y][i] for i in s], label=_yazi(grup))
            ax.legend(title=renk)
        else:
            ax.scatter(self._s[x], self._s[y])
        ax.set_xlabel(x)
        ax.set_ylabel(y)
        ax.set_title(başlık or f"{y} - {x}")
        plt.show()

    def __str__(self):
        adlar = self.sütunlar()
        n = self.satır_sayısı()
        gosterilen = min(n, 10)
        hucreler = [[_yazi(self._s[a][i]) for a in adlar] for i in range(gosterilen)]
        genislik = [max([len(a)] + [len(h[j]) for h in hucreler]) for j, a in enumerate(adlar)]
        cizgi = "  ".join("-" * g for g in genislik)
        satirlar = ["  ".join(a.ljust(g) for a, g in zip(adlar, genislik)), cizgi]
        satirlar += ["  ".join(c.ljust(g) for c, g in zip(h, genislik)) for h in hucreler]
        if n > gosterilen:
            satirlar.append(f"... ({n} satırın ilk {gosterilen} satırı)")
        return "\n".join(satirlar)


def _sayiya(metin, ondalik_virgul):
    m = metin.strip()
    if m == "":
        return None
    if ondalik_virgul:
        m = m.replace(".", "").replace(",", ".") if m.count(",") == 1 else m
    try:
        return int(m)
    except ValueError:
        try:
            return float(m)
        except ValueError:
            return None


# ------------------------------------------------------------------ sohbet (dil modeli)
_SOHBET_GECMISI = []


def _istek(adres, veri, sure=180):
    import urllib.error
    import urllib.request
    istek = urllib.request.Request(adres, data=json.dumps(veri).encode("utf-8"),
                                   headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(istek, timeout=sure) as y:
        return json.loads(y.read().decode("utf-8"))


def _ollama(soru, sistem):
    """TürKod dışında (ör. EXE): bilgisayarda açık bir Ollama varsa onu kullanır."""
    import urllib.error
    import urllib.request
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=3) as y:
            modeller = json.loads(y.read().decode("utf-8")).get("models") or []
    except (OSError, ValueError):
        raise YapayZekaHatasi(
            "Sohbet için bir yapay zekâ gerekiyor. Programı TürKod'da çalıştır (Ayarlar'da "
            "seçili yapay zekâ kullanılır) ya da bilgisayarda Ollama'yı aç.") from None
    if not modeller:
        raise YapayZekaHatasi("Ollama açık ama içinde model yok. Önce bir model indir "
                              "(ör. terminalde: ollama pull llama3.2).")
    mesajlar = [{"role": "system", "content": sistem}] + _SOHBET_GECMISI[-16:] + \
        [{"role": "user", "content": soru}]
    cevap = _istek("http://127.0.0.1:11434/api/chat",
                   {"model": modeller[0]["name"], "messages": mesajlar, "stream": False})
    return (cevap.get("message") or {}).get("content", "")


def sohbet(soru, sistem=None):
    """Dil modeline sorar, cevabını yazı olarak verir. Önceki sorular hatırlanır
    (sohbeti_sıfırla ile unutulur)."""
    soru = str(soru)
    sistem = str(sistem) if sistem else "Kısa, anlaşılır ve Türkçe cevap ver."
    adres = os.environ.get("TYD_SOHBET_ADRES")
    if adres:
        try:
            y = _istek(adres, {"anahtar": os.environ.get("TYD_SOHBET_ANAHTARI", ""), "soru": soru,
                               "sistem": sistem, "gecmis": _SOHBET_GECMISI[-16:]})
        except OSError:
            raise YapayZekaHatasi("TürKod'a ulaşılamadı; TürKod kapanmış olabilir.") from None
        if y.get("hata"):
            raise YapayZekaHatasi(f"Yapay zekâ cevap veremedi: {y['hata']}")
        cevap = y.get("cevap", "")
    else:
        cevap = _ollama(soru, sistem)
    _SOHBET_GECMISI.extend([{"role": "user", "content": soru},
                            {"role": "assistant", "content": cevap}])
    return cevap


def sohbeti_sıfırla():
    _SOHBET_GECMISI.clear()


def veri_oku(dosya, ayraç=None):
    """CSV ya da JSON dosyasından tablo. Sayılar kendiliğinden sayıya çevrilir."""
    if not os.path.isfile(dosya):
        raise YapayZekaHatasi(f"\"{dosya}\" dosyasını bulamadım.")
    if dosya.lower().endswith(".json"):
        with open(dosya, encoding="utf-8-sig") as f:
            kayitlar = json.load(f)
        if not isinstance(kayitlar, list) or not all(isinstance(k, dict) for k in kayitlar):
            raise YapayZekaHatasi("JSON dosyası bir kayıt listesi olmalı: [{\"ad\": ..., ...}, ...]")
        adlar = list(dict.fromkeys(a for k in kayitlar for a in k))
        return Tablo({a: [k.get(a) for k in kayitlar] for a in adlar})
    with open(dosya, encoding="utf-8-sig", newline="") as f:
        metin = f.read()
    if ayraç is None:
        ilk = metin.split("\n", 1)[0]
        ayraç = max((";", ",", "\t"), key=ilk.count)
    satirlar = [s for s in csv.reader(metin.splitlines(), delimiter=ayraç) if any(h.strip() for h in s)]
    if not satirlar:
        raise YapayZekaHatasi(f"\"{dosya}\" boş.")
    adlar = [a.strip() or f"sütun_{i + 1}" for i, a in enumerate(satirlar[0])]
    sutunlar = {a: [] for a in adlar}
    for s in satirlar[1:]:
        for i, a in enumerate(adlar):
            sutunlar[a].append(s[i] if i < len(s) else "")
    sonuc = {}
    for a, v in sutunlar.items():
        sayilar = [_sayiya(x, ayraç != ",") for x in v]
        dolu = [x for x in v if x.strip()]
        if dolu and all(s is not None for s, x in zip(sayilar, v) if x.strip()):
            sonuc[a] = sayilar
        else:
            sonuc[a] = [x.strip() or None for x in v]
    return Tablo(sonuc)


def tablo(**sutunlar):
    """Listelerden tablo: yz.tablo(boy: liste(150, 160), kilo: liste(45, 52))."""
    if not sutunlar:
        raise YapayZekaHatasi("Tablo için en az bir sütun yazın: tablo(boy: liste(150, 160)).")
    for a, v in sutunlar.items():
        if not isinstance(v, list):
            raise YapayZekaHatasi(f"\"{a}\" sütunu bir liste olmalı.")
    return Tablo(sutunlar)


_ORNEKLER = {
    "çiçekler": ("load_iris", ["çanak_boyu", "çanak_eni", "taç_boyu", "taç_eni"], "tür"),
    "şeker": ("load_diabetes", ["yaş", "cinsiyet", "beden_kitle", "tansiyon", "kolesterol",
                                "ldl", "hdl", "kolesterol_oranı", "trigliserit", "kan_şekeri"],
              "ilerleme"),
    "rakamlar": ("load_digits", [f"piksel_{i}" for i in range(1, 65)], "rakam"),
}


def örnek_veri(ad):
    """İnternetsiz örnek veri: çiçekler (3 tür süsen), şeker (hastalık ilerlemesi),
    rakamlar (8x8 el yazısı rakam resimleri)."""
    if ad not in _ORNEKLER:
        raise YapayZekaHatasi(f"\"{ad}\" diye bir örnek veri yok; şunlar var: "
                              + ", ".join(_ORNEKLER) + "." + _oneri(str(ad), _ORNEKLER))
    _sklearn()
    from sklearn import datasets
    yukle, adlar, hedef = _ORNEKLER[ad]
    v = getattr(datasets, yukle)()
    sutunlar = {a: [_sade(r[i]) for r in v.data] for i, a in enumerate(adlar)}
    if ad == "çiçekler":
        sutunlar[hedef] = [str(v.target_names[t]) for t in v.target]
    else:
        sutunlar[hedef] = [_sade(t) for t in v.target]
    return Tablo(sutunlar)


# ------------------------------------------------------------------ modeller
_SINIF = {"orman", "ağaç", "komşu", "lojistik", "sinir_ağı"}
_TAHMIN = {"doğrusal", "orman", "ağaç", "komşu", "sinir_ağı"}


def _yontem(tur, yontem, secenekler):
    if yontem not in secenekler:
        raise YapayZekaHatasi(f"{tur} için \"{_yazi(yontem)}\" diye bir yöntem yok; şunlar olabilir: "
                              + ", ".join(sorted(secenekler)) + "." + _oneri(str(yontem), secenekler))


def _katmanlar(k):
    if k is None:
        return (64,)
    if isinstance(k, (int, float)):
        return (int(k),)
    return tuple(int(x) for x in k)


class Model:
    def __init__(self, tur, yontem, motor):
        self.tur = tur                 # "sınıflandırıcı" | "tahminci" | "kümeleyici"
        self.yontem = yontem
        self._motor = motor
        self._ozellikler = None
        self._hedef = None

    def __str__(self):
        durum = (f"öğrendi, {len(self._ozellikler)} özellik" if self._ozellikler
                 else "henüz öğrenmedi")
        return f"model({self.tur}, {self.yontem}, {durum})"

    # -- öğrenme
    def _x(self, t, ozellikler):
        satirlar = []
        for i in range(t.satır_sayısı()):
            satir = []
            for a in ozellikler:
                v = t._s[a][i]
                if not _sayi_mi(v):
                    raise YapayZekaHatasi(
                        f"\"{a}\" sütununda sayı olmayan bir değer var ({_yazi(v)}). Model yalnızca "
                        "sayılarla öğrenir; o sütunu bırakmak için tablo.seç(...) kullanın.")
                satir.append(v)
            satirlar.append(satir)
        return satirlar

    def _ogret(self, *veri):
        """scikit-learn'ün İngilizce uyarıları (ConvergenceWarning ...) ekrana dökülmesin."""
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self._motor.fit(*veri)

    def öğren(self, veri, hedef=None):
        if not isinstance(veri, Tablo):
            raise YapayZekaHatasi("öğren bir tablo bekliyor: model.öğren(veri, hedef: \"sütun\").")
        if veri.satır_sayısı() == 0:
            raise YapayZekaHatasi("Boş bir tablodan öğrenilemez.")
        if self.tur == "kümeleyici":
            if hedef is not None:
                raise YapayZekaHatasi("Kümeleyici hedefsiz öğrenir; \"hedef\" yazmayın.")
            ozellikler = veri.sütunlar()
            self._ogret(self._x(veri, ozellikler))
        else:
            if hedef is None:
                raise YapayZekaHatasi(f"{self.tur.capitalize()} neyi öğreneceğini bilmeli: "
                                      "model.öğren(veri, hedef: \"sütun_adı\").")
            veri._sutun_adi(hedef)
            ozellikler = [a for a in veri.sütunlar() if a != hedef]
            y = veri._s[hedef]
            if self.tur == "tahminci" and not all(_sayi_mi(v) for v in y):
                raise YapayZekaHatasi(f"Tahminci sayı tahmin eder; \"{hedef}\" sütunu sayı değil. "
                                      "Sınıf tahmini için yz.sınıflandırıcı() kullanın.")
            self._ogret(self._x(veri, ozellikler), y)
        self._ozellikler, self._hedef = ozellikler, hedef
        return self

    def _ogrendi_mi(self):
        if self._ozellikler is None:
            raise YapayZekaHatasi("Model henüz öğrenmedi; önce model.öğren(...) yazın.")

    def _girdi(self, x, adlar):
        """tablo | sayı listesi | adlı değerler → (satırlar, tek mi)"""
        self._ogrendi_mi()
        if isinstance(x, Tablo):
            for a in self._ozellikler:
                x._sutun_adi(a)
            return self._x(x, self._ozellikler), False
        if adlar:
            if x is not None:
                raise YapayZekaHatasi("Ya bir tablo/liste ya da adlı değerler verin, ikisini birden değil.")
            for a in adlar:
                if a not in self._ozellikler:
                    raise YapayZekaHatasi(f"Model \"{a}\" diye bir özellik bilmiyor." + _oneri(a, self._ozellikler)
                                          + f" Özellikler: {', '.join(self._ozellikler)}.")
            eksik = [a for a in self._ozellikler if a not in adlar]
            if eksik:
                raise YapayZekaHatasi("Şu özellikler eksik: " + ", ".join(eksik) + ".")
            return [[adlar[a] for a in self._ozellikler]], True
        if isinstance(x, list):
            if len(x) != len(self._ozellikler):
                raise YapayZekaHatasi(f"Model {len(self._ozellikler)} sayı bekliyor "
                                      f"({', '.join(self._ozellikler)}); burada {len(x)} var.")
            return [x], True
        raise YapayZekaHatasi("tahmin_et bir tablo, bir sayı listesi ya da adlı değerler bekliyor.")

    def tahmin_et(self, x=None, **adlar):
        satirlar, tek = self._girdi(x, adlar)
        sonuc = _sade(self._motor.predict(satirlar))
        if self.tur == "kümeleyici":
            sonuc = [s + 1 for s in sonuc]           # kümeler de 1'den sayılır
        return sonuc[0] if tek else sonuc

    def olasılıklar(self, x=None, **adlar):
        if self.tur != "sınıflandırıcı" or not hasattr(self._motor, "predict_proba"):
            raise YapayZekaHatasi("Olasılıkları yalnızca sınıflandırıcı verir.")
        satirlar, tek = self._girdi(x, adlar)
        if not tek:
            raise YapayZekaHatasi("olasılıklar tek bir örnek için çalışır (adlı değerler ya da bir liste).")
        p = self._motor.predict_proba(satirlar)[0]
        siniflar = [_sade(s) for s in self._motor.classes_]
        sira = sorted(range(len(p)), key=lambda i: -p[i])
        return Tablo({"sınıf": [siniflar[i] for i in sira],
                      "olasılık": [round(float(p[i]), 4) for i in sira]})

    def başarı(self, veri):
        self._ogrendi_mi()
        if self.tur == "kümeleyici":
            raise YapayZekaHatasi("Kümeleyicinin doğru cevabı yoktur; başarısı ölçülemez.")
        if not isinstance(veri, Tablo):
            raise YapayZekaHatasi("başarı bir tablo bekliyor (genellikle test kısmı).")
        veri._sutun_adi(self._hedef)
        return round(float(self._motor.score(self._x(veri, self._ozellikler),
                                             veri._s[self._hedef])), 4)

    def önemler(self):
        self._ogrendi_mi()
        m = self._motor
        if hasattr(m, "feature_importances_"):
            degerler = list(m.feature_importances_)
        elif hasattr(m, "coef_"):
            import numpy
            katsayi = numpy.abs(numpy.atleast_2d(m.coef_)).mean(axis=0)
            toplam = float(katsayi.sum()) or 1.0
            degerler = [float(k) / toplam for k in katsayi]
        else:
            raise YapayZekaHatasi(f"\"{self.yontem}\" yöntemi özelliklerin önemini söyleyemez; "
                                  "orman, ağaç, doğrusal ya da lojistik kullanın.")
        sira = sorted(range(len(degerler)), key=lambda i: -degerler[i])
        return Tablo({"özellik": [self._ozellikler[i] for i in sira],
                      "önem": [round(float(degerler[i]), 4) for i in sira]})

    def özellikler(self):
        self._ogrendi_mi()
        return list(self._ozellikler)

    def kaydet(self, dosya):
        self._ogrendi_mi()
        with open(dosya, "wb") as f:
            pickle.dump({"tyd_model": 1, "tur": self.tur, "yontem": self.yontem,
                         "motor": self._motor, "ozellikler": self._ozellikler,
                         "hedef": self._hedef}, f)


def _tohum(ayarlar):
    return int(ayarlar.get("rastgele_tohum", 0))


def sınıflandırıcı(yöntem="orman", ağaç=100, derinlik=None, komşu=5, katmanlar=None,
                   tekrar=500, rastgele_tohum=0):
    """Sınıf tahmin eden model (ör. çiçeğin türü). Yöntemler: orman, ağaç, komşu,
    lojistik, sinir_ağı."""
    _yontem("Sınıflandırıcı", yöntem, _SINIF)
    _sklearn()
    if yöntem == "orman":
        from sklearn.ensemble import RandomForestClassifier as M
        motor = M(n_estimators=int(ağaç), max_depth=derinlik, random_state=rastgele_tohum)
    elif yöntem == "ağaç":
        from sklearn.tree import DecisionTreeClassifier as M
        motor = M(max_depth=derinlik, random_state=rastgele_tohum)
    elif yöntem == "komşu":
        from sklearn.neighbors import KNeighborsClassifier as M
        motor = M(n_neighbors=int(komşu))
    elif yöntem == "lojistik":
        from sklearn.linear_model import LogisticRegression as M
        motor = M(max_iter=int(tekrar))
    else:
        from sklearn.neural_network import MLPClassifier as M
        motor = M(hidden_layer_sizes=_katmanlar(katmanlar), max_iter=int(tekrar),
                  random_state=rastgele_tohum)
    return Model("sınıflandırıcı", yöntem, motor)


def tahminci(yöntem="doğrusal", ağaç=100, derinlik=None, komşu=5, katmanlar=None,
             tekrar=500, rastgele_tohum=0):
    """Sayı tahmin eden model (ör. evin fiyatı). Yöntemler: doğrusal, orman, ağaç,
    komşu, sinir_ağı."""
    _yontem("Tahminci", yöntem, _TAHMIN)
    _sklearn()
    if yöntem == "doğrusal":
        from sklearn.linear_model import LinearRegression as M
        motor = M()
    elif yöntem == "orman":
        from sklearn.ensemble import RandomForestRegressor as M
        motor = M(n_estimators=int(ağaç), max_depth=derinlik, random_state=rastgele_tohum)
    elif yöntem == "ağaç":
        from sklearn.tree import DecisionTreeRegressor as M
        motor = M(max_depth=derinlik, random_state=rastgele_tohum)
    elif yöntem == "komşu":
        from sklearn.neighbors import KNeighborsRegressor as M
        motor = M(n_neighbors=int(komşu))
    else:
        from sklearn.neural_network import MLPRegressor as M
        motor = M(hidden_layer_sizes=_katmanlar(katmanlar), max_iter=int(tekrar),
                  random_state=rastgele_tohum)
    return Model("tahminci", yöntem, motor)


def kümeleyici(küme=3, rastgele_tohum=0):
    """Benzer satırları gruplara ayırır (hedefsiz öğrenme). Kümeler 1'den sayılır."""
    if not isinstance(küme, int) or küme < 1:
        raise YapayZekaHatasi("Küme sayısı 1 ya da daha büyük bir tam sayı olmalı.")
    _sklearn()
    from sklearn.cluster import KMeans
    return Model("kümeleyici", "k_ortalama", KMeans(n_clusters=küme, n_init=10,
                                                     random_state=rastgele_tohum))


def yükle(dosya):
    """model.kaydet(...) ile kaydedilmiş modeli geri yükler. Model dosyası çalıştırılabilir
    Python nesneleri içerir: yalnızca kendi kaydettiğiniz ya da güvendiğiniz dosyaları yükleyin."""
    if not os.path.isfile(dosya):
        raise YapayZekaHatasi(f"\"{dosya}\" dosyasını bulamadım.")
    _sklearn()
    with open(dosya, "rb") as f:
        try:
            v = pickle.load(f)
        except Exception:
            v = None
    if not isinstance(v, dict) or v.get("tyd_model") != 1:
        raise YapayZekaHatasi(f"\"{dosya}\" bir TYD modeli değil.")
    m = Model(v["tur"], v["yontem"], v["motor"])
    m._ozellikler, m._hedef = v["ozellikler"], v["hedef"]
    return m
