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
  liste               bir liste (seçenekler, başlıklar)
  bağ                 bir program değerinin adı; öğe o değeri okur ve değiştirir (seçilen sıra)
  kısayol             klavye kısayolu yazısı: "Ctrl+N", "Ctrl+Shift+S", "F5"
"""
import re

from .turkce import kucuk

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
_KUTU = {"etiket": "yazı", "köşe": "sayı", "boyut": "sayı", "renk": "renk", "arka": "renk"}
_ICERIK = {"boşluk": "sayı", "hizala": "hiza", "kaydır": "bayrak", "stil": "stil"}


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
                                                          "iç_boşluk": "sayı",
                                                          "kısayol": "kısayol"}),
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
    # Açılır liste: seçim şehir ile seçenekler liste("Ankara", "İzmir"), etiket "Şehir"
    "seçim": ("seçenek", True, _birlestir(_ORTAK, _KUTU, {"seçenekler": "liste"}),
              ("değişince",), False),
    "kaydırıcı": ("sayı", True, _birlestir(_ORTAK, {"en_az": "sayı", "en_çok": "sayı", "adım": "sayı",
                                                    "etiket": "yazı", "renk": "renk"}),
                  ("değişince",), False),
    # Tarih yazı ("26.12.2026") ya da kullan tarih'in verdiği bir gün olarak durur; türü değişmez.
    "tarih_seç": ("tarih", True, _birlestir(_ORTAK, _KUTU), ("değişince",), False),
    # 0-100 arası
    "ilerleme": ("sayı", False, _birlestir(_ORTAK, {"etiket": "yazı", "renk": "renk"}), (), False),
    # Satırlar: listelerin, sözlüklerin ya da kendi türünden nesnelerin listesi. seçilen: dokunulan
    # satırın sırası (1'den başlar, 0: seçilmedi).
    "tablo": ("liste", False, _birlestir(_ORTAK, {"başlıklar": "liste", "seçilen": "bağ", "boyut": "sayı"}),
              ("tıklanınca",), False),
    # seçilen: açık sekmenin sırası; yazılmazsa pencere kendisi hatırlar.
    "sekmeler": (None, False, _birlestir(_ORTAK, {"seçilen": "bağ"}), ("değişince",), True),
    "sekme": ("yazı", False, _birlestir(_ICERIK, {"görünür": "mantık", "etkin": "mantık"}), (), True),
    "menü": ("yazı", False, {"görünür": "mantık", "etkin": "mantık"}, (), True),
    "seçenek": ("yazı", False, {"kısayol": "kısayol", "görünür": "mantık", "etkin": "mantık"},
                ("tıklanınca",), False),
    # İleti kutusu: değer doğruyken pencerenin üstünde durur, kapatılınca değer yanlış olur.
    "ileti": ("mantık", True, _birlestir(_ICERIK, {"başlık": "yazı", "genişlik": "sayı"}), (), True),
}

# Adları günlük sözcükler olan öğeler: programlarda değer adı olarak da geçerler. Yalnızca
# pencerede satırın başında öğedirler (cozumleyici.py oge_basi_mi).
YAYGIN_OGELER = ("seçim", "kaydırıcı", "tarih_seç", "ilerleme", "tablo", "sekmeler", "sekme", "menü",
                 "seçenek", "ileti")
ORTAK_AYARLAR = frozenset(_ORTAK)
YAYGIN_AYARLAR = ("seçenekler", "başlıklar", "seçilen", "adım", "en_az", "en_çok", "başlık", "kısayol")

# Yeri belli olan öğeler: öğe → içine yazıldığı yer; kap → içine yazılabilen öğe.
YERLERI = {"sekme": "sekmeler", "seçenek": "menü", "menü": "pencere"}
ICLERI = {"sekmeler": "sekme", "menü": "seçenek"}
ZORUNLU_AYARLAR = {"seçim": "seçenekler"}
# Öğenin doğru yazılışı (iletilerde ve üzerine gelince).
ORNEKLER = {
    "seçim": 'seçim şehir ile seçenekler liste("Ankara", "İzmir")',
    "kaydırıcı": "kaydırıcı ses ile en_az 0, en_çok 100",
    "tarih_seç": 'tarih_seç gün ile etiket "Doğum günün"',
    "ilerleme": "ilerleme 40",
    "tablo": 'tablo kişiler ile başlıklar liste("Ad", "Puan")',
    "sekmeler": 'sekmeler:',
    "sekme": 'sekme "Oyun":',
    "menü": 'menü "Dosya":',
    "seçenek": 'seçenek "Yeni" ile kısayol "Ctrl+N":',
    "ileti": 'ileti soruluyor ile başlık "Emin misin?":',
}
# Bağlanan değerin programın başındaki ilk hâli.
ILK_DEGER = {"giriş": '""', "seçim": '""', "tarih_seç": '""', "onay": "yanlış", "ileti": "yanlış",
             "kaydırıcı": "0", "tablo": "0", "sekmeler": "1"}
# Başka dillerdeki ve günlük dildeki adlar (küçük harfle, alt çizgisiz) → TYD'deki öğe ya da ayar.
OGE_ESANLAM = {
    "combobox": "seçim", "dropdown": "seçim", "dropdownmenu": "seçim", "select": "seçim", "optionmenu": "seçim",
    "dropdownbutton": "seçim", "açılırliste": "seçim", "açılırkutu": "seçim", "seçimkutusu": "seçim", "seçici": "seçim",
    "slider": "kaydırıcı", "scale": "kaydırıcı", "trackbar": "kaydırıcı", "seekbar": "kaydırıcı",
    "sürgü": "kaydırıcı", "kaydırmaçubuğu": "kaydırıcı",
    "progressbar": "ilerleme", "progress": "ilerleme", "ilerlemeçubuğu": "ilerleme",
    "table": "tablo", "treeview": "tablo", "datatable": "tablo", "datagrid": "tablo", "datagridview": "tablo",
    "tabs": "sekmeler", "tabview": "sekmeler", "tabbar": "sekmeler", "tabcontrol": "sekmeler", "notebook": "sekmeler",
    "tab": "sekme", "menubar": "menü", "menuitem": "seçenek", "menüöğesi": "seçenek", "option": "seçenek",
    "dialog": "ileti", "modal": "ileti", "alert": "ileti", "alertdialog": "ileti", "messagebox": "ileti",
    "iletikutusu": "ileti", "mesajkutusu": "ileti", "iletişimkutusu": "ileti", "popup": "ileti",
    "datepicker": "tarih_seç", "dateentry": "tarih_seç", "takvim": "tarih_seç", "calendar": "tarih_seç",
    "tarihseçici": "tarih_seç", "tarihseçimi": "tarih_seç",
}
AYAR_ESANLAM = {
    "min": "en_az", "minimum": "en_az", "from": "en_az", "enküçük": "en_az", "max": "en_çok", "maximum": "en_çok",
    "maksimum": "en_çok", "enbüyük": "en_çok", "enfazla": "en_çok", "step": "adım", "options": "seçenekler",
    "values": "seçenekler", "items": "seçenekler", "liste": "seçenekler", "değerler": "seçenekler",
    "seçenek": "seçenekler", "headers": "başlıklar", "columns": "başlıklar", "sütunlar": "başlıklar",
    "başlık": "başlıklar", "title": "başlık", "label": "etiket", "yazı": "etiket", "ad": "etiket",
    "selected": "seçilen", "seçili": "seçilen", "shortcut": "kısayol", "accelerator": "kısayol", "tuş": "kısayol",
}


def oge_esanlami(ad):
    """ComboBox, açılır_liste → seçim; tanınmıyorsa None."""
    return OGE_ESANLAM.get(kucuk(ad.replace("I", "i")).replace("_", ""))


def ayar_esanlami(ad, tablo):
    """max → en_çok (öğenin böyle bir ayarı varsa)."""
    x = AYAR_ESANLAM.get(kucuk(ad).replace("_", ""))
    return x if x in tablo else None


# Stil bloğunda yazılmayan ayar türleri: bir öğenin kendisine özgüdürler.
STILSIZ_TURLER = ("liste", "bağ", "kısayol")


def baglanan(d):
    """Öğenin değiştirdiği program değerinin adı (düğüm): giriş ad → ad, tablo l ile seçilen sıra →
    sıra. Bağlanmıyorsa None."""
    tanim = OGELER.get(d.ad)
    if tanim is None:
        return None
    x = d.deger if tanim[1] else next((a.deger for a in d.ayarlar if tanim[2].get(a.ad) == "bağ"), None)
    return x if x is not None and x.tur == "Ad" else None


_KISAYOL = re.compile(r"(?:(ctrl|cmd)\+)?(?:(shift)\+)?([a-z0-9]|f(?:[1-9]|1[0-2])|delete)")


def kisayol_coz(metin):
    """"Ctrl+Shift+S" → (ctrl, shift, tuş); kısayol değilse None. Tek harf kısayol olmaz: yazı
    yazarken çalışırdı. cizici_ogeler.dart kisayolCoz aynı biçimi okur."""
    m = _KISAYOL.fullmatch(metin.replace(" ", "").replace("I", "i").replace("İ", "i").lower())
    if m is None or not m[1] and len(m[3]) == 1:
        return None
    return bool(m[1]), bool(m[2]), m[3].upper()


# Tarayıcının kendine ayırdığı kısayollar: web sayfasına hiç ulaşmaz.
TARAYICI_KISAYOLLARI = {(True, s, t) for s in (False, True) for t in "NTW"}

PENCERE_AYARLARI = {"genişlik": "sayı", "yükseklik": "sayı", "boşluk": "sayı",
                    "hizala": "hiza", "dikey": "dikey", "kaydır": "mantık",
                    "iç_boşluk": "sayı"}
TEMALAR = ("canlı", "rahat")
TEMA_AYARLARI = {"vurgu": "renk", "köşe": "sayı", "koyu": "bayrak", "rahat": "bayrak"}

OLAYLAR = sorted({o for v in OGELER.values() for o in v[3]})
TUM_AYARLAR = sorted({a for v in OGELER.values() for a in v[2]})
