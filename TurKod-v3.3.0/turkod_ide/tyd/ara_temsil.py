"""TYD ara temsili (JSON): TYD oynatıcısının (Flutter) çalıştırdığı biçim.

Denetlenmiş ağaçtan sade bir JSON üretir. Her deyim "s" alanında kaynak
satırını taşır; oynatıcı hata iletilerinde bu satırı gösterir.

Ad kuralı (oynatıcıda): okuma sırası yerel → program değeri → hesaplanan →
yerleşik. Bir komutta ya da olayda değer verilen ad, program değerleri
listesindeyse (`program`) programın değerini değiştirir; değilse yereldir.
"""
import json

from .agac import Dugum

SURUM = 1
ONIZLEMESIZ = ("Yapay zekâ, hazır kitaplık (dosya, tarih, internet, veritabanı) ve Python "
               "kapısı kullanan programlar önizlemede çalışmaz; "
               "programı Çalıştır (F5) ile deneyin: pencere açılır, mantığı Python çalıştırır.")


class _Cevirici:
    def __init__(self, bilgi):
        self.b = bilgi

    def ifade(self, d: Dugum):
        t = d.tur
        if t == "Sayi":
            return {"t": "sayı", "v": d.deger}
        if t == "Yazi":
            return {"t": "yazı", "v": d.deger}
        if t == "Sabit":
            return {"t": "sabit", "v": d.deger}
        if t == "Ad":
            return {"t": "ad", "ad": d.ad, "s": d.b.satir}
        if t == "Paren":
            return self.ifade(d.ic)
        if t == "Tekli":
            return {"t": "tekli", "op": d.op, "ic": self.ifade(d.ic)}
        if t == "Ikili":
            return {"t": "ikili", "op": d.op, "sol": self.ifade(d.sol), "sag": self.ifade(d.sag)}
        if t == "Cagri":
            x = {"t": "çağrı", "hedef": self.ifade(d.hedef),
                 "arg": [self.ifade(a) for a in d.argumanlar], "s": d.ilk().satir}
            if d.adli:
                x["adli"] = {ab.metin: self.ifade(a) for ab, a in d.adli}
            return x
        if t == "Uye":
            return {"t": "üye", "nesne": self.ifade(d.nesne), "ad": d.ad}
        raise ValueError(f"Çevrilemeyen düğüm: {t}")

    def govde(self, deyimler):
        return [x for x in (self.deyim(d) for d in deyimler) if x is not None]

    def deyim(self, d: Dugum):
        t = d.tur
        s = d.ilk().satir if d.ilk() else 0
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
        if t == "Islev":
            return {"t": "komut", "s": s, "ad": d.ad, "girdiler": [
                {"ad": g.ad, "varsayilan": self.ifade(g.varsayilan)
                 if g.varsayilan is not None else None} for g in d.girdiler],
                "govde": self.govde(d.govde.deyimler)}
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
        if t == "Kullan":
            raise ValueError("Bu köprü yalnızca Python'la çalışıyor; köprüye TYD ile yazılmış bir "
                             "yedek ekleyin: tyd \"yedek.tyd\"")
        if t == "KullanAlan":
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
            s = d.ilk().satir if d.ilk() else 0
            if t == "Oge":
                x = {"t": "öğe", "s": s, "ad": d.ad, "ayarlar": self.ayarlar(d.ayarlar),
                     "cocuklar": [], "olaylar": {}}
                if d.deger is not None:
                    x["deger"] = self.ifade(d.deger)
                    if d.deger.tur == "Ad" and d.deger.ad in self.b.baglar:
                        x["bag"] = d.deger.ad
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
        return sonuc


def pencereli_mi(bilgi) -> bool:
    return bool(bilgi.pencereler)


def ara_temsil(agac: Dugum, bilgi, dosya: str = "") -> dict:
    from .birlestir import birlestir
    agac, bilgi = birlestir(agac, bilgi, "ara")       # kullan "x.tyd": kitaplık programa eklenir
    c = _Cevirici(bilgi)
    return {
        "tyd": SURUM,
        "dosya": dosya,
        "program": sorted(bilgi.program_degerleri | set(bilgi.baglar)),
        "govde": c.govde(agac.deyimler),
    }


def json_metni(agac: Dugum, bilgi, dosya: str = "") -> str:
    return json.dumps(ara_temsil(agac, bilgi, dosya), ensure_ascii=False)
