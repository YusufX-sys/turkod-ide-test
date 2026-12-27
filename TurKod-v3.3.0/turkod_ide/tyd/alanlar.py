"""TYD alanları (`kullan yapay_zekâ`): denetçinin bildiği adlar ve imzalar.

Her üye: (en az adsız girdi, en çok adsız girdi (None: sınırsız), dönüş türü,
izinli adlı girdiler (None: her ad olur)). Çalışma kitaplığı
(tyd/kitaplik/yapay_zeka.py) aynı adları taşır; tests/tyd/test_yapay_zeka.py
ikisinin uyumunu denetler.
"""
H = "herhangi"

_MODEL_AYAR = {"rastgele_tohum"}
_SINIFLANDIRICI = {"yöntem", "ağaç", "derinlik", "komşu", "katmanlar", "tekrar"} | _MODEL_AYAR
_TAHMINCI = _SINIFLANDIRICI

ALANLAR = {
    "yapay_zekâ": {
        "modul": "_tyd_yapay_zeka",
        "uyeler": {
            "veri_oku": (1, 1, "tablo", {"ayraç"}),
            "tablo": (0, 0, "tablo", None),
            "örnek_veri": (1, 1, "tablo", set()),
            "sınıflandırıcı": (0, 0, "model", _SINIFLANDIRICI),
            "tahminci": (0, 0, "model", _TAHMINCI),
            "kümeleyici": (0, 0, "model", {"küme"} | _MODEL_AYAR),
            "yükle": (1, 1, "model", set()),
            "sohbet": (1, 1, "yazı", {"sistem"}),
            "sohbeti_sıfırla": (0, 0, "yok", set()),
        },
    },
}

# Hazır kitaplıklar (tyd/kitaplik/standart.py → _tyd_standart.py): yalnızca Python'un
# kendi modülleri; üç sistemde aynı çalışır.
_STD = "_tyd_standart"
ALANLAR["dosya"] = {"modul": _STD, "uyeler": {
    "oku": (1, 1, "yazı", set()),
    "satırlar": (1, 1, "liste", set()),
    "yaz": (2, 2, "yok", set()),
    "ekle": (2, 2, "yok", set()),
    "var_mı": (1, 1, "mantık", set()),
    "sil": (1, 1, "yok", set()),
    "klasör_yap": (1, 1, "yok", set()),
    "içindekiler": (0, 1, "liste", set()),
    "kaydet": (2, 2, "yok", set()),
    "yükle": (1, 1, H, set()),
}}
ALANLAR["tarih"] = {"modul": _STD, "uyeler": {
    "şimdi": (0, 0, "zaman", set()),
    "bugün": (0, 0, "zaman", set()),
    "oluştur": (3, 3, "zaman", {"saat", "dakika", "saniye"}),
    "oku": (1, 1, "zaman", set()),
    "bekle": (1, 1, "yok", set()),
}}
ALANLAR["internet"] = {"modul": _STD, "uyeler": {
    "al": (1, 1, "yazı", set()),
    "veri_al": (1, 1, H, set()),
    "indir": (2, 2, "yok", set()),
    "gönder": (2, 2, "yazı", set()),
}}
# Sonucu hemen gelmeyen (EXE'de Future, web'de ve npm paketinde Promise) hazır kitaplık
# komutları: denetçi bunları eşzamansız köprü komutu gibi işaretler (eszamansiz.py), üreticiler
# yalnızca bunları bekler. Python'da ve kullanmayan programlarda hiçbir şey değişmez.
ESZAMANSIZ_UYELER = {"internet": {"al", "veri_al", "indir", "gönder"}}
ALANLAR["veritabanı"] = {"modul": _STD, "uyeler": {
    "aç": (1, 1, "veritabanı", set()),
}}
# Matematik: saf hesap, her hedefte çalışır (Python, EXE, oynatıcı, web, npm paketi, oyun,
# canlı önizleme). Açılar DERECE cinsindendir (oyundaki nesne.açı gibi). Yazı olarak
# verilen üye ("pi": "sayı") bir değerdir, çağrılmaz. Karşılıkları: standart.py (Python),
# yorumlayici.dart (TydMatematik), tyd_calisma.js (Matematik), tyd_oyun.gd (Matematik).
ALANLAR["matematik"] = {"modul": _STD, "uyeler": {
    "karekök": (1, 1, "sayı", set()),
    "üs": (2, 2, "sayı", set()),
    "pi": "sayı",
    "sin": (1, 1, "sayı", set()),
    "cos": (1, 1, "sayı", set()),
    "tan": (1, 1, "sayı", set()),
    "aşağı_yuvarla": (1, 1, "sayı", set()),
    "yukarı_yuvarla": (1, 1, "sayı", set()),
    "rastgele_ondalık": (0, 0, "sayı", set()),
    "uzaklık": (4, 4, "sayı", set()),
    "açı": (4, 4, "sayı", set()),
}}
# Python'suz, her hedefte (oyunda da) çalışan hazır kitaplıklar.
HER_YERDE_ALANLARI = ("matematik",)

_NESNE = (2, 2, "nesne")
_FIZIK = {"fizik", "kütle", "sekme", "sürtünme"}
HAZIR_SESLER = ("zıplama", "para", "patlama", "tık", "başarı", "hata")

ALANLAR["oyun"] = {
    "hedef": "godot",
    "uyeler": {
        "ekran": (0, 1, "yok", {"genişlik", "yükseklik", "arka", "simge"}),
        "kare": _NESNE + ({"genişlik", "yükseklik", "renk", "ekrana_sabit"} | _FIZIK,),
        "daire": _NESNE + ({"yarıçap", "renk", "ekrana_sabit"} | _FIZIK,),
        "resim": (3, 3, "nesne", {"ölçek", "ekrana_sabit"} | _FIZIK),
        "yazı": (3, 3, "nesne", {"boyut", "renk", "ekrana_sabit"}),
        "tuş": (1, 1, "mantık", set()),
        # Fare ve dokunma birdir: parmak da farenin sol düğmesi gibi "basar". Kamera varken yer
        # dünyadaki yerdir (nesnenin x, y'siyle karşılaştırılabilir); oyun3b'de ekrandaki yerdir.
        "fare_x": "sayı",
        "fare_y": "sayı",
        "basılı": (0, 0, "mantık", set()),
        # Ekranda duran, klavye tuşunun yerine geçen düğme (telefon ve tablet için).
        "ekran_tuşu": (3, 3, "nesne", {"yazı", "boyut", "renk"}),
        "genişlik": (0, 0, "sayı", set()),
        "yükseklik": (0, 0, "sayı", set()),
        "bitir": (0, 0, "yok", set()),
        "yerçekimi": (1, 1, "yok", set()),
        "duvarlar": (0, 0, "yok", set()),
        "ses": (1, 1, "yok", {"düzey"}),
        "müzik": (1, 1, "yok", {"düzey"}),
        "müzik_durdur": (0, 0, "yok", set()),
        # Kamera ve dünya: kamera bir nesneyi izler; dünya ekrandan büyük olabilir.
        "kamera": (0, 1, "yok", {"yakınlık"}),
        "dünya": (2, 2, "yok", set()),
        # Sahneler: ekran temizlenir, aynı adlı komut çalışır.
        "sahne": (1, 1, "yok", {"geçiş"}),
        "sahne_adı": (0, 0, "yazı", set()),
        # Karo harita: yazı satırlarından bölüm.
        "karo": (1, 1, "yok", {"renk", "resim", "fizik"}),
        "harita": (1, 1, "yok", {"boyut"}),
        "karolar": (1, 1, "liste", set()),
    },
}

# 3D oyun (kullan oyun3b): 2D oyunun pencere, tuş, yazı, ses ve müzik komutları da vardır.
_NESNE3 = (3, 3, "nesne3b")
ALANLAR["oyun3b"] = {
    "hedef": "godot",
    "uyeler": {
        "ekran": ALANLAR["oyun"]["uyeler"]["ekran"],
        "küp": _NESNE3 + ({"boyut", "renk"},),
        "küre": _NESNE3 + ({"yarıçap", "renk"},),
        "zemin": (0, 0, "nesne3b", {"genişlik", "renk"}),
        "kamera": (3, 3, "yok", {"bak"}),
        "kamera_izle": (1, 1, "yok", {"uzaklık", "yükseklik"}),
        **{ad: ALANLAR["oyun"]["uyeler"][ad] for ad in
           ("yazı", "tuş", "fare_x", "fare_y", "basılı", "ekran_tuşu", "genişlik", "yükseklik", "bitir", "ses", "müzik", "müzik_durdur")},
    },
}
OYUN_ALANLARI = ("oyun", "oyun3b")
# Oyunda da çalışan hazır kitaplıklar (kitaplik/oyun/tyd_hazir.gd): dosyalar oyunun kendi kayıt
# klasöründe (user://) durur; tarih.bekle ve dosya.klasör_yap oyunda yoktur (TYD0523, TYD0524).
OYUN_HAZIR_ALANLARI = ("dosya", "tarih")

# Olay komutları (oyun): adıyla tanınır, oyun kendisi çağırır.
OYUN_OLAYLARI = {"her_kare": 1, "tuşa_basılınca": 1, "çarpışınca": 2, "ekrana_basılınca": 2,
                 "nesneye_basılınca": 1}
# Oyunun tanımadığı ama bu olaylar için yazılan adlar (Türkçe harfsiz, alt çizgisiz).
OLAY_ESANLAM = {
    "herkarede": "her_kare", "guncelle": "her_kare", "update": "her_kare", "process": "her_kare",
    "tusabasinca": "tuşa_basılınca", "tusbasilinca": "tuşa_basılınca", "tusabasildi": "tuşa_basılınca",
    "tusabasildiginda": "tuşa_basılınca", "carpinca": "çarpışınca", "carpisti": "çarpışınca",
    "carpistiginda": "çarpışınca", "degince": "çarpışınca",
}
# Oyunun olmayan ama bunlar için yazılan üyeleri (Türkçe harfsiz, alt çizgisiz).
UYE_ESANLAM = {
    "mousex": "fare_x", "mousey": "fare_y", "dokunmax": "fare_x", "dokunmay": "fare_y", "imlecx": "fare_x",
    "imlecy": "fare_y", "parmakx": "fare_x", "parmaky": "fare_y", "tiklandi": "basılı", "tiklandimi": "basılı",
    "basildi": "basılı", "basildimi": "basılı", "farebasili": "basılı", "farebasilimi": "basılı", "dokunuyormu": "basılı",
    "dokunuldu": "basılı", "mousepressed": "basılı", "dugme": "ekran_tuşu",
}
FARE_ADLARI = {"fare", "mouse", "imlec", "dokunma", "parmak"}
# Fareye / dokunmaya verilen adlar: girdisi bir taneyse nesneye, değilse ekrana basılmıştır.
BASMA_ESANLAM = {
    "tiklaninca", "tiklayinca", "tiklandiginda", "basilinca", "dokununca", "dokunulunca", "farebasilinca",
    "fareyebasilinca", "faretiklaninca", "fareyetiklaninca", "ekranatiklaninca", "ekranatiklayinca", "ekranabasinca",
    "ekranadokununca", "ekranadokunulunca", "nesneyetiklaninca", "nesneyetiklayinca", "nesneyebasinca",
    "nesneyedokununca", "nesneyedokunulunca", "onclick", "mousedown", "onmousedown", "click",
}

TURLER = {
    "tablo": {
        "satır_sayısı": (0, 0, "sayı", set()),
        "sütunlar": (0, 0, "liste", set()),
        "sütun": (1, 1, "liste", set()),
        "satır": (1, 1, "liste", set()),
        "ilk": (0, 1, "tablo", set()),
        "seç": (1, None, "tablo", set()),
        "süz": (2, 2, "tablo", set()),
        "ortalama": (1, 1, "sayı", set()),
        "en_büyük": (1, 1, H, set()),
        "en_küçük": (1, 1, H, set()),
        "özet": (0, 0, "yazı", set()),
        "eğitim_kısmı": (0, 1, "tablo", {"tohum"}),
        "test_kısmı": (0, 1, "tablo", {"tohum"}),
        "kaydet": (1, 1, "yok", set()),
        "çiz": (0, 0, "yok", {"x", "y", "renk", "başlık"}),
    },
    # Özellik: dönüş türü yazı olarak (değer okunur ve verilir); yöntem: imza.
    "nesne": {
        "x": "sayı", "y": "sayı", "açı": "sayı", "görünür": "mantık", "renk": "yazı",
        "metin": "yazı", "hız_x": "sayı", "hız_y": "sayı",
        "git": (2, 2, "yok", set()),
        "it": (2, 2, "yok", set()),
        "yerde_mi": (0, 0, "mantık", set()),
        "hareket_et": (2, 2, "yok", set()),
        "çarpıştı_mı": (1, 1, "mantık", set()),
        "ekranda_mı": (0, 0, "mantık", set()),
        "sil": (0, 0, "yok", set()),
        "ters": "mantık",
        "animasyon_ekle": (2, 2, "yok", {"hız"}),
        "oynat": (1, 1, "yok", set()),
        "durdur": (0, 0, "yok", set()),
    },
    "zaman": {
        "yıl": "sayı", "ay": "sayı", "gün": "sayı", "saat": "sayı", "dakika": "sayı",
        "saniye": "sayı", "haftanın_günü": "sayı", "gün_adı": "yazı", "ay_adı": "yazı",
        "ekle": (0, 0, "zaman", {"gün", "hafta", "saat", "dakika", "saniye"}),
        "gün_farkı": (1, 1, "sayı", set()),
        "saniye_farkı": (1, 1, "sayı", set()),
        "önce_mi": (1, 1, "mantık", set()),
        "uzun": (0, 0, "yazı", set()),
        "saat_yazısı": (0, 0, "yazı", set()),
    },
    "veritabanı": {
        "çalıştır": (1, None, "yok", set()),
        "sorgula": (1, None, "liste", set()),
        "ilk": (1, None, H, set()),
        "tablolar": (0, 0, "liste", set()),
        "kaydet": (2, 2, "yok", set()),
        "al": (1, 2, H, set()),
        "kapat": (0, 0, "yok", set()),
    },
    "nesne3b": {
        "x": "sayı", "y": "sayı", "z": "sayı", "dönüş_x": "sayı", "dönüş_y": "sayı",
        "dönüş_z": "sayı", "görünür": "mantık", "renk": "yazı",
        "git": (3, 3, "yok", set()),
        "hareket_et": (3, 3, "yok", set()),
        "döndür": (3, 3, "yok", set()),
        "çarpıştı_mı": (1, 1, "mantık", set()),
        "sil": (0, 0, "yok", set()),
    },
    "model": {
        "öğren": (1, 1, "model", {"hedef"}),
        "tahmin_et": (0, 1, H, None),
        "olasılıklar": (0, 1, "tablo", None),
        "başarı": (1, 1, "sayı", set()),
        "önemler": (0, 0, "tablo", set()),
        "özellikler": (0, 0, "liste", set()),
        "kaydet": (1, 1, "yok", set()),
    },
}

from .arayuz_sozluk import RENKLER as _RENKLER  # noqa: E402

# Özellikleri yalnızca okunan türler (değer verilirse TYD0315).
SALT_OKUNUR = {"zaman"}

# Sabit seçenekler (yöntem: "orman" ...): denetçi yanlış yazımı önerisiyle bildirir.
SECENEKLER = {
    ("sınıflandırıcı", "yöntem"): ("orman", "ağaç", "komşu", "lojistik", "sinir_ağı"),
    ("tahminci", "yöntem"): ("doğrusal", "orman", "ağaç", "komşu", "sinir_ağı"),
    ("örnek_veri", 0): ("çiçekler", "şeker", "rakamlar"),
    ("tuş", 0): ("sol", "sağ", "yukarı", "aşağı", "boşluk", "enter", "esc",
                 *"abcçdefgğhıijklmnoöprsştuüvyz", *"0123456789"),
}
SECENEKLER[("ekran_tuşu", 0)] = SECENEKLER[("tuş", 0)]
for _islev, _ayar in (("kare", "renk"), ("daire", "renk"), ("yazı", "renk"), ("ekran", "arka"),
                      ("ekran_tuşu", "renk"),
                      ("küp", "renk"), ("küre", "renk"), ("zemin", "renk")):
    SECENEKLER[(_islev, _ayar)] = tuple(_RENKLER)
for _islev in ("kare", "daire", "resim"):
    SECENEKLER[(_islev, "fizik")] = ("dinamik", "sabit", "karakter")
# Hazır ses adları; noktalı değer (ör. "zıp.wav") dosya adıdır, denetlenmez.
SECENEKLER[("ses", 0)] = HAZIR_SESLER
SECENEKLER[("sahne", "geçiş")] = ("kararma", "yok")
SECENEKLER[("karo", "fizik")] = ("sabit", "yok", "dinamik")
SECENEKLER[("karo", "renk")] = tuple(_RENKLER)
DOSYA_DA_OLUR = {("ses", 0), ("müzik", 0)}
