"""TYD arayüz sözlüğü: öğeler, ayarlar, olaylar, renkler ve temalar.

Denetçi bu tabloyla denetler; TYD oynatıcı (tyd_oynatici/lib/ekran.dart) aynı
öğeleri, ayarları ve renkleri çizer: birine eklenen öbürüne de eklenir.

Ayar türleri:
  sayı, yazı, mantık  ifade
  bayrak              yalnızca adı yazılır (açık) ya da mantık değeri alır
  renk                çıplak renk adı (kırmızı) ya da "#RRGGBB" yazısı
  hiza                sol / orta / sağ / yay
  dikey               üst / orta / alt
  stil                bir stilin adı
  süre                yalnızca adı yazılır (varsayılan süre) ya da milisaniye (sayı)
"""

RENKLER = {
    "kırmızı": "#E53935", "turuncu": "#FB8C00", "sarı": "#FDD835", "yeşil": "#43A047",
    "turkuaz": "#00ACC1", "mavi": "#1E88E5", "lacivert": "#283593", "mor": "#8E24AA",
    "pembe": "#D81B60", "kahverengi": "#6D4C41", "gri": "#757575", "siyah": "#000000",
    "beyaz": "#FFFFFF", "şeffaf": "#00000000",
}
HIZALAR = ("sol", "orta", "sağ", "yay")
DIKEYLER = ("üst", "orta", "alt")

_ORTAK = {"genişlik": "sayı", "yükseklik": "sayı", "genişle": "bayrak", "görünür": "mantık",
          # Hareket: canlandır (yalnızca adı: 300 ms, ya da süre ms), saydamlık 0-1, ölçek.
          "canlandır": "süre", "saydamlık": "sayı", "ölçek": "sayı",
          "etkin": "mantık", "stil": "stil", "ipucu": "yazı"}
_METIN = {"boyut": "sayı", "kalın": "bayrak", "italik": "bayrak", "renk": "renk"}
_KAP = {"boşluk": "sayı", "hizala": "hiza", "dikey": "dikey", "kaydır": "bayrak"}


def _birlestir(*tablolar):
    sonuc = {}
    for t in tablolar:
        sonuc.update(t)
    return sonuc


# öğe: (değer türü ya da None, bağlanır mı, ayarlar, olaylar, içine öğe alır mı)
OGELER = {
    "yazı": ("yazı", False, _birlestir(_ORTAK, _METIN, {"arka": "renk", "hizala": "hiza"}),
             ("tıklanınca",), False),
    "düğme": ("yazı", False, _birlestir(_ORTAK, _METIN, {"arka": "renk", "köşe": "sayı",
                                                          "iç_boşluk": "sayı"}),
              ("tıklanınca",), False),
    "giriş": ("yazı", True, _birlestir(_ORTAK, {"etiket": "yazı", "gizli": "bayrak",
                                                "çok_satırlı": "bayrak", "köşe": "sayı",
                                                "boyut": "sayı", "renk": "renk",
                                                "arka": "renk"}),
              ("değişince", "gönderilince"), False),
    "onay": ("mantık", True, _birlestir(_ORTAK, {"etiket": "yazı", "renk": "renk"}),
             ("değişince",), False),
    "resim": ("yazı", False, _birlestir(_ORTAK, {"köşe": "sayı"}), ("tıklanınca",), False),
    "sütun": (None, False, _birlestir(_ORTAK, _KAP), (), True),
    "satır": (None, False, _birlestir(_ORTAK, _KAP), (), True),
    "kutu": (None, False, _birlestir(_ORTAK, _KAP, {"arka": "renk", "köşe": "sayı",
                                                    "iç_boşluk": "sayı", "gölge": "bayrak",
                                                    "kenarlık": "renk", "cam": "mantık"}),
             ("tıklanınca",), True),
}

PENCERE_AYARLARI = {"genişlik": "sayı", "yükseklik": "sayı", "boşluk": "sayı",
                    "hizala": "hiza", "dikey": "dikey", "kaydır": "mantık",
                    "iç_boşluk": "sayı"}
TEMALAR = ("canlı", "rahat")
TEMA_AYARLARI = {"vurgu": "renk", "köşe": "sayı", "koyu": "bayrak", "rahat": "bayrak"}

OLAYLAR = sorted({o for v in OGELER.values() for o in v[3]})
TUM_AYARLAR = sorted({a for v in OGELER.values() for a in v[2]})
