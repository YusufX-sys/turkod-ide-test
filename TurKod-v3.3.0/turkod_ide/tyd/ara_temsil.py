"""TYD ara temsili (JSON): TYD oynatıcısının (Flutter) çalıştırdığı biçim.

Denetlenmiş ağaçtan sade bir JSON üretir. Her deyim "s" alanında kaynak
satırını taşır; oynatıcı hata iletilerinde bu satırı gösterir.

Ad kuralı (oynatıcıda): okuma sırası yerel → program değeri → hesaplanan →
yerleşik. Bir komutta ya da olayda değer verilen ad, program değerleri
listesindeyse (`program`) programın değerini değiştirir; değilse yereldir.
"""
import json

from .agac import Dugum
from .arayuz_sozluk import baglanan
from .satir_yeri import SatirYeri, dosyada

SURUM = 1
ONIZLEMESIZ = ("Yapay zekâ, hazır kitaplık (dosya, tarih, internet, veritabanı) ve Python "
               "kapısı kullanan programlar önizlemede çalışmaz; "
               "programı Çalıştır (F5) ile deneyin: pencere açılır, mantığı Python çalıştırır.")


class _Cevirici(SatirYeri):
    def __init__(self, bilgi, kopruler=None, hedef="ara", es=None):
        super().__init__()
        self.b = bilgi
        self.hedef = hedef
        self.kopruler = kopruler or {}      # web: javascript karşılığı olan köprüler (takma → Kopru)
        self.es = es                        # eşzamansız köprü komutları (eszamansiz.py) ya da None

    def kopru_uyesi(self, d):
        if d.tur == "Uye" and d.nesne.tur == "Ad" and d.nesne.ad in self.kopruler:
            return self.kopruler[d.nesne.ad].uyeler.get(d.ad)
        return None

    def ifade(self, d: Dugum):
        t = d.tur
        if t == "Sayi":
            if isinstance(d.deger, int) and abs(d.deger) >= 2 ** 53:
                return {"t": "büyük_sayı", "v": str(d.deger)}     # JSON'da yuvarlanmasın
            return {"t": "sayı", "v": d.deger}
        if t == "Yazi":
            return {"t": "yazı", "v": d.deger}
        if t == "Bicimli":
            return {"t": "biçimli", "parcalar": [
                {"t": "yazı", "v": p} if isinstance(p, str) else self.ifade(p) for p in d.parcalar]}
        if t == "Sozluk":
            return {"t": "sözlük", "ciftler": [[self.ifade(k), self.ifade(v)] for k, v in d.ciftler]}
        if t == "Sabit":
            return {"t": "sabit", "v": d.deger}
        if t == "Ad":
            return {"t": "ad", "ad": d.ad, "s": self.sat(d.b.satir)}
        if t == "Paren":
            return self.ifade(d.ic)
        if t == "Tekli":
            return {"t": "tekli", "op": d.op, "ic": self.ifade(d.ic)}
        if t == "Ikili":
            return {"t": "ikili", "op": d.op, "sol": self.ifade(d.sol), "sag": self.ifade(d.sag)}
        if t == "Cagri":
            x = {"t": "çağrı", "hedef": self.ifade(d.hedef),
                 "arg": [self.ifade(a) for a in d.argumanlar], "s": self.sat(d.ilk().satir)}
            if self.es is not None and self.es.bekler(d):
                x["b"] = True                # sonucu beklenir (yorumlayıcının eşzamansız yolu)
            u = self.kopru_uyesi(d.hedef)
            if d.adli and u is not None:
                # Paket komutlarına girdiler sırayla verilir: adlı girdiler köprüdeki sıraya dizilir.
                adli = {ab.metin: a for ab, a in d.adli}
                for g in [g for g in u.girdiler if not g.yalniz_adli][len(x["arg"]):]:
                    if g.ad not in adli:
                        break
                    x["arg"].append(self.ifade(adli.pop(g.ad)))
                if adli:
                    raise ValueError(f"{self.satirda(d.ilk().satir)}: Web'de \"{d.hedef.ad}\" komutuna "
                                     f"\"{next(iter(adli))}\" girdisi adıyla verilemiyor; "
                                     f"girdileri sırayla yazın.")
                return x
            if d.adli:
                x["adli"] = {ab.metin: self.ifade(a) for ab, a in d.adli}
            return x
        if t == "Uye":
            return {"t": "üye", "nesne": self.ifade(d.nesne), "ad": d.ad}
        raise ValueError(f"Çevrilemeyen düğüm: {t}")

    def govde(self, deyimler):
        return [x for x in (self.deyim(d) for d in deyimler) if x is not None]

    @dosyada
    def deyim(self, d: Dugum):
        t = d.tur
        if t in ("Test", "Dogrula"):
            return None                  # test blokları yalnızca turkod test ile (Python) çalışır
        s = self.sat(d.ilk().satir) if d.ilk() else 0
        if t == "Atama":
            return {"t": "atama", "s": s, "hedef": self.ifade(d.hedef),
                    "deger": self.ifade(d.deger)}
        if t == "Hesapla":
            return {"t": "hesapla", "s": s, "ad": d.ad, "deger": self.ifade(d.deger)}
        if t == "Yazdir":
            return {"t": "yazdır", "s": s, "degerler": [self.ifade(x) for x in d.degerler]}
        if t == "Dondur":
            return {"t": "ver", "s": s, "deger": self.ifade(d.deger) if d.deger else None}
        if t == "Dur":
            return {"t": "dur", "s": s}
        if t == "Sonraki":
            return {"t": "sonraki", "s": s}
        if t == "IfadeDeyim":
            return {"t": "ifade", "s": s, "ifade": self.ifade(d.ifade)}
        if t == "Eger":
            return {"t": "eğer", "s": s, "kollar": [
                [self.ifade(k) if k is not None else None, self.govde(g.deyimler)]
                for k, g in d.kollar]}
        if t == "Tekrar":
            return {"t": "tekrar", "s": s, "sayi": self.ifade(d.sayi),
                    "govde": self.govde(d.govde.deyimler)}
        if t == "Her":
            return {"t": "her", "s": s, "liste": self.ifade(d.liste), "ad": d.degisken,
                    "govde": self.govde(d.govde.deyimler)}
        if t == "Iken":
            return {"t": "iken", "s": s, "kosul": self.ifade(d.kosul),
                    "govde": self.govde(d.govde.deyimler)}
        if t == "TurTanim":
            # Görünen ad: kitaplıktan gelen tür "okul.Öğrenci" olsa da "Öğrenci".
            return {"t": "tür", "s": s, "ad": d.ad, "gorunen": d.ad.rsplit(".", 1)[-1],
                    "alanlar": [{"ad": a.ad, "varsayilan": self.ifade(a.varsayilan)
                                 if a.varsayilan is not None else None} for a in d.alanlar],
                    "komutlar": [self.deyim(k) for k in d.komutlar]}
        if t == "Dene":
            return {"t": "dene", "s": s, "govde": self.govde(d.govde.deyimler),
                    "olmazsa": self.govde(d.hata_govde.deyimler)}
        if t == "Islev":
            x = {"t": "komut", "s": s, "ad": d.ad, "girdiler": [
                {"ad": g.ad, "varsayilan": self.ifade(g.varsayilan)
                 if g.varsayilan is not None else None} for g in d.girdiler],
                "govde": self.govde(d.govde.deyimler)}
            if self.es is not None and d.ad in self.es.komutlar:
                x["eş"] = True               # bekleyen komut: gövdesi eşzamansız çalışır
            return x
        if t == "Tema":
            return {"t": "tema", "s": s, "ad": d.ad, "ayarlar": self.ayarlar(d.ayarlar)}
        if t == "Stil":
            return {"t": "stil", "s": s, "ad": d.ad, "ayarlar": self.ayarlar(d.ayarlar)}
        if t == "OgeTanim":
            return {"t": "öğe_tanım", "s": s, "ad": d.ad, "girdiler": [
                {"ad": g.ad, "varsayilan": self.ifade(g.varsayilan)
                 if g.varsayilan is not None else None} for g in d.girdiler],
                "govde": self.ekran(d.govde.deyimler)}
        if t == "Pencere":
            return {"t": "pencere", "s": s,
                    "baslik": self.ifade(d.baslik) if d.baslik is not None else None,
                    "ayarlar": self.ayarlar(d.ayarlar), "govde": self.ekran(d.govde.deyimler)}
        if t == "Kullan" and id(d) in self.b.kopru_dugumleri:
            k = self.b.kopruler[self.b.kopru_dugumleri[id(d)]]
            ad = d.takma or k.ad
            if ad in self.kopruler:
                return {"t": "köprü", "s": s, "ad": ad, "ozet": k.ozet()}
        if t == "Kullan":
            raise ValueError(f"{self.satirda(d.ilk().satir)}: Bu köprü yalnızca Python'la çalışıyor; köprüye TYD "
                             "ile yazılmış bir yedek ekleyin: tyd \"yedek.tyd\"")
        if t == "KullanAlan":
            from .birlestir import dartta_alan
            if dartta_alan(d, self.hedef):
                # Hazır kitaplığın Dart karşılığı (tyd_oynatici/lib/hazir_kitapliklar.dart).
                return {"t": "alan", "s": s, "ad": d.takma or d.alan_adi, "alan": d.alan_adi}
            raise ValueError(ONIZLEMESIZ)
        raise ValueError(f"Çevrilemeyen deyim: {t}")

    def ayarlar(self, ayarlar):
        sonuc = []
        for a in ayarlar:
            x = {"ad": a.ad}
            if a.deger is not None:
                x["deger"] = self.ifade(a.deger)
            if a.sabit is not None:
                x["sabit"] = a.sabit
            sonuc.append(x)
        return sonuc

    def ekran(self, ogeler):
        sonuc = []
        for d in ogeler:
            t = d.tur
            s = self.sat(d.ilk().satir) if d.ilk() else 0
            if t == "Oge":
                x = {"t": "öğe", "s": s, "ad": d.ad, "ayarlar": self.ayarlar(d.ayarlar),
                     "cocuklar": [], "olaylar": {}}
                if d.deger is not None:
                    x["deger"] = self.ifade(d.deger)
                if baglanan(d) is not None:
                    x["bag"] = baglanan(d).ad
                if d.govde is not None:
                    for c in d.govde.deyimler:
                        if c.tur == "Olay":
                            x["olaylar"][c.ad] = self.govde(c.govde.deyimler)
                    x["cocuklar"] = self.ekran([c for c in d.govde.deyimler if c.tur != "Olay"])
                sonuc.append(x)
            elif t == "OgeCagri":
                x = {"t": "öğe_çağrı", "s": s, "ad": d.ad,
                     "arg": [self.ifade(a) for a in d.cagri.argumanlar],
                     "cocuklar": self.ekran(d.govde.deyimler) if d.govde is not None else []}
                if d.cagri.adli:
                    x["adli"] = {ab.metin: self.ifade(a) for ab, a in d.cagri.adli}
                sonuc.append(x)
            elif t == "Icerik":
                sonuc.append({"t": "içerik", "s": s})
            elif t == "EkranEger":
                sonuc.append({"t": "eğer", "s": s, "kollar": [
                    [self.ifade(k) if k is not None else None, self.ekran(g.deyimler)]
                    for k, g in d.kollar]})
            elif t == "EkranHer":
                sonuc.append({"t": "her", "s": s, "liste": self.ifade(d.liste),
                              "ad": d.degisken, "govde": self.ekran(d.govde.deyimler)})
            elif t == "EkranTekrar":
                sonuc.append({"t": "tekrar", "s": s, "sayi": self.ifade(d.sayi),
                              "govde": self.ekran(d.govde.deyimler)})
            elif t == "Zamanlayici":
                # her 1 saniyede: (her: doğru) / 3 saniye sonra: (her: yanlış); süre saniye.
                sonuc.append({"t": "zamanlayıcı", "s": s, "her": d.tekrar,
                              "sure": self.ifade(d.sure) if d.sure is not None
                              else {"t": "sayı", "v": 1},
                              "govde": self.govde(d.govde.deyimler)})
        return sonuc


def pencereli_mi(bilgi) -> bool:
    return bool(bilgi.pencereler)


def _wasm(k):
    from .kopru import c_wasm_bul
    return c_wasm_bul(k)


def web_kopruleri(agac: Dugum, bilgi) -> dict:
    """Birleştirilmiş programda javascript karşılığıyla kalan köprüler: takma ad → Kopru."""
    sonuc = {}
    for d in agac.deyimler:
        if d.tur == "Kullan" and id(d) in bilgi.kopru_dugumleri:
            k = bilgi.kopruler[bilgi.kopru_dugumleri[id(d)]]
            if "javascript" in k.hedefler or _wasm(k):     # C köprüsü: .wasm hâli varsa
                sonuc[d.takma or k.ad] = k
    return sonuc


def ara_temsil(agac: Dugum, bilgi, dosya: str = "", hedef: str = "ara") -> dict:
    """hedef: "ara" (önizleme), "oynatıcı" (pencereli program: dosya / tarih hazır kitaplıkları
    da Dart'ta) ya da "web" (köprülerin javascript karşılığı bağlanır)."""
    from .birlestir import birlestir
    agac, bilgi = birlestir(agac, bilgi, hedef)       # kullan "x.tyd": kitaplık programa eklenir
    kopruler = web_kopruleri(agac, bilgi) if hedef == "web" else {}
    es = None
    from .birlestir import dartta_alan
    internet = any(d.alan_adi == "internet" and dartta_alan(d, hedef) for _a, d in bilgi.alanlar)
    if kopruler or internet:                # internet.al ...: sonucu beklenir (oynatıcı, web)
        from .eszamansiz import coz
        es = coz(agac, bilgi)
        es.hata_ver()
        es = None if es.bos else es
    c = _Cevirici(bilgi, kopruler, hedef, es)
    ir = {
        "tyd": SURUM,
        "dosya": dosya,
        "program": sorted(bilgi.program_degerleri | set(bilgi.baglar) | set(kopruler)
                          | {a for a, _d in bilgi.alanlar}),
        "govde": c.govde(agac.deyimler),
    }
    if c.dosyalar:                           # kitaplıktan gelen satırların dosyaları (satir_yeri.py)
        ir["govde"].insert(0, {"t": "dosyalar", "adlar": c.dosyalar})
    if es is not None and _bekleyen_yay(ir["govde"]):
        ir["b"] = True                       # en üstteki kod bir sonucu bekliyor
    return ir


# Bekleme yalnızca bu düğümlerin içinde kalır (tanımlar; olay blokları kendi başına çalışır).
_SINIRLAR = ("komut", "tür", "öğe_tanım", "pencere", "hesapla", "tema", "stil", "zamanlayıcı")


def _bekleyen_yay(x) -> bool:
    """Beklenen çağrıyı (b) içeren her ifadeyi / deyimi de b ile işaretler; yorumlayıcı
    yalnızca b'li düğümleri eşzamansız yoldan çalıştırır. Döndürür: x'in içinde bekleme var mı."""
    if isinstance(x, list):
        var = False
        for e in x:
            var = _bekleyen_yay(e) or var
        return var
    if not isinstance(x, dict) or x.get("t") == "köprü":
        return False
    if "t" not in x:                         # adlı girdiler, ayarlar ...: yalnızca değerleri
        var = False
        for v in x.values():
            var = _bekleyen_yay(v) or var
        return var
    var = False
    for k, v in x.items():
        if k == "olaylar":
            for govde in v.values():
                _bekleyen_yay(govde)         # olay: kendi başına (yorumlayıcı govdeye bakar)
        elif isinstance(v, (list, dict)):
            var = _bekleyen_yay(v) or var
    if x.get("b"):
        var = True
    if x.get("t") in _SINIRLAR:
        return False
    if var:
        x["b"] = True
    return var


def json_metni(agac: Dugum, bilgi, dosya: str = "") -> str:
    return json.dumps(ara_temsil(agac, bilgi, dosya), ensure_ascii=False)
