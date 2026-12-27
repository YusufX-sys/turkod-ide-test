"""TYD (.tyd) kod araçları: otomatik tamamlama, Tanıma Git, Adı Değiştir ve
üzerine gelince açıklama.

TürKod (.trpy) araçları düzenli ifadelerle çalışır; TYD'de bunun yerine
çözümleyicinin ağacı (satır / sütun bilgisiyle) ve denetçinin tür bilgisi
kullanılır. Kod yazılırken yarım ya da hatalı olabilir: çözümleyici hatalı
satırı atlayıp devam ettiği için öneriler ve açıklamalar yine çıkar.

Ad anahtarları (bir adın hangi tanıma bağlı olduğu):
  ("p", ad)             programın en üstündeki ad (komut, tür, değer, kullan ...)
  ("y", id(düğüm), ad)  bir komutun / testin / pencerenin içindeki ad ya da girdi
  ("u", Tür, üye)       kendi türünün alanı ya da komutu
  ("m", modül, üye)     kullan "x.tyd" ile gelen dosyadaki ad
  ("ö", tür, üye)       yerleşik türün / kitaplığın / köprünün üyesi
  ("bu", Tür)           türün komutunda nesnenin kendisi
  ("hata",)             olmazsa bloğundaki hata iletisi
"""
import os
import re

try:
    from .tyd.agac import Dugum
    from .tyd.cozumleyici import cozumle
    from .tyd.denetci import Denetci, YERLESIKLER, YONTEMLER, TURLER as TEMEL_TURLER, H
    from .tyd import alanlar as ALAN
    from .tyd import arayuz_sozluk as AS
    from .tyd.sozcuk import ANAHTARLAR, ASCII_ANAHTAR, GELECEK, Belirtec
    from .tyd.turkce import ascii_katla, kucuk
except ImportError:  # paketsiz çalıştırma
    from tyd.agac import Dugum  # type: ignore
    from tyd.cozumleyici import cozumle  # type: ignore
    from tyd.denetci import Denetci, YERLESIKLER, YONTEMLER, TURLER as TEMEL_TURLER, H  # type: ignore
    from tyd import alanlar as ALAN  # type: ignore
    from tyd import arayuz_sozluk as AS  # type: ignore
    from tyd.sozcuk import ANAHTARLAR, ASCII_ANAHTAR, GELECEK, Belirtec  # type: ignore
    from tyd.turkce import ascii_katla, kucuk  # type: ignore

# Yalnızca satır başında anahtar sözcük olanlar (tür Ad:, dene:, sabit X = ...).
SATIR_BASI = ("tür", "dene", "sabit", "test", "doğrula")
_YOKLAMA = "yoklama_tyd_"
_KAPSAM_DUGUMLERI = ("Islev", "OgeTanim", "Test", "Pencere")

# ---------------------------------------------------------------- açıklamalar
ANAHTAR_ACIKLAMALARI = {
    "eğer": "Koşul doğruysa altındaki satırları çalıştırır. Örnek: eğer puan > 50:",
    "değilse": "\"eğer\" koşulu tutmazsa çalışır; \"değilse eğer\" ile yeni bir koşul eklenir.",
    "iken": "Koşul doğru olduğu sürece tekrarlar. Örnek: sayaç < 10 iken:",
    "kez": "Belirli sayıda tekrarlar. Örnek: 5 kez tekrarla:",
    "tekrarla": "Belirli sayıda tekrarlar. Örnek: 5 kez tekrarla:",
    "içindeki": "Listedeki her öğe için çalışır. Örnek: adlar içindeki her ad için:",
    "her": "Listedeki her öğe için çalışır (adlar içindeki her ad için:). Pencerede zamanlayıcıdır: "
           "her 1 saniyede: altındakileri her saniye çalıştırır.",
    "için": "Listedeki her öğe için çalışır. Örnek: adlar içindeki her ad için:",
    "dur": "İçinde bulunulan döngüden hemen çıkar.",
    "sonraki": "Döngünün bu turunu atlayıp sonraki tura geçer.",
    "komut": "Yeni bir komut tanımlar. Örnek: komut selamla(ad: yazı):",
    "ver": "Komuttan bir değer geri verir ve komutu bitirir.",
    "hesapla": "Kendiliğinden yeniden hesaplanan bir değer tanımlar. Örnek: hesapla toplam = a + b",
    "kullan": "Başka bir TYD dosyasını, köprüyü ya da hazır kitaplığı programa ekler. "
              "Örnek: kullan dosya",
    "olarak": "Takma ad verir. Örnek: kullan \"araçlar.tyd\" olarak a",
    "ve": "İki koşul da doğruysa doğru olur.",
    "veya": "Koşullardan biri doğruysa doğru olur.",
    "değil": "Koşulun tersini verir.",
    "doğru": "Mantık değeri: doğru (evet).",
    "yanlış": "Mantık değeri: yanlış (hayır).",
    "yok": "Değer yok anlamına gelen özel değer.",
    "yazdır": "Değerleri ekrana (terminale) yazar. Örnek: yazdır \"Merhaba\", ad",
    "pencere": "Programın penceresini tanımlar; içine düğme, giriş, yazı gibi öğeler konur.",
    "stil": "Öğelere verilecek ortak görünüm ayarlarını tanımlar.",
    "tema": "Pencerenin genel görünümünü seçer: tema canlı ya da tema rahat.",
    "öğe": "Kendi ekran öğeni tanımlar; pencerede bir düğme gibi kullanılır.",
    "olmazsa": "\"dene\" bloğunda hata çıkarsa çalışır; hatanın iletisi \"hata\" adındadır.",
    "tür": "Kendi türünü tanımlar: alanları ve komutları olur. Örnek: tür Kedi:",
    "dene": "Hata çıkabilecek satırları dener; hata olursa \"olmazsa\" bloğu çalışır.",
    "sabit": "Değeri hiç değişmeyen bir ad tanımlar. Örnek: sabit EN_ÇOK = 10",
    "test": "Programını sınayan bir test bloğu. Örnek: test \"toplama doğru\":",
    "doğrula": "Test bloğunda koşulun doğru olduğunu denetler. Örnek: doğrula topla(2, 3) = 5",
}

# Pencerenin öğeleri ve ayarları (arayuz_sozluk.py ile aynı adlar; test denetler).
OGE_ACIKLAMALARI = {
    "yazı": "Pencerede bir yazı gösterir. Örnek: yazı \"Puan: \" + puan ile boyut 28",
    "düğme": "Basılabilen düğme; basılınca tıklanınca: bloğu çalışır. Örnek: düğme \"Artır\":",
    "giriş": "Yazı kutusu; yazılan, adını verdiğin değerde durur. Örnek: giriş ad ile etiket \"Adın\"",
    "onay": "İşaret kutusu; değeri doğru ya da yanlış olur. Örnek: onay sesli ile etiket \"Ses açık\"",
    "resim": "Bir resim dosyasını gösterir. Örnek: resim \"kedi.png\" ile genişlik 200",
    "sütun": "İçindeki öğeleri alt alta dizer.",
    "satır": "İçindeki öğeleri yan yana dizer.",
    "kutu": "İçindeki öğeleri çerçeveli bir kutuda toplar.",
    "seçim": "Açılır liste; seçilen, adını verdiğin değerde durur. Örnek: seçim şehir ile seçenekler "
             "liste(\"Ankara\", \"İzmir\")",
    "kaydırıcı": "Sürüklenerek ayarlanan sayı. Örnek: kaydırıcı ses ile en_az 0, en_çok 100, adım 5",
    "ilerleme": "0 ile 100 arasındaki sayıyı dolan bir çubukla gösterir. Örnek: ilerleme biten * 100 / hepsi",
    "tarih_seç": "Takvimden gün seçtirir; değer \"26.12.2026\" gibi bir yazı ya da kullan tarih ile gelen bir gün "
                 "olur. Örnek: tarih_seç gün ile etiket \"Gün\"",
    "tablo": "Bir listeyi satır satır tablo olarak gösterir. Satırlar liste, sözlük ya da kendi türün olabilir. "
             "Örnek: tablo kişiler ile başlıklar liste(\"Ad\", \"Puan\"), seçilen sıra",
    "sekmeler": "Sayfaları sekmelere ayırır; içine sekme \"Ad\": blokları yazılır.",
    "sekme": "sekmeler bloğundaki bir sayfa. Örnek: sekme \"Ayarlar\":",
    "menü": "Pencerenin en üstünde açılan menü; içine seçenek satırları yazılır. Örnek: menü \"Dosya\":",
    "seçenek": "Menüdeki bir satır; seçilince tıklanınca: bloğu çalışır. Örnek: seçenek \"Yeni\" ile kısayol \"Ctrl+N\":",
    "ileti": "Pencerenin üstünde açılan kutu. Değeri doğru olunca görünür, kapatılınca yanlış olur. "
             "Örnek: ileti soruluyor ile başlık \"Emin misin?\":",
}
AYAR_ACIKLAMALARI = {
    "genişlik": "Öğenin eni. Örnek: genişlik 200", "yükseklik": "Öğenin boyu. Örnek: yükseklik 120",
    "genişle": "Satırda kalan yeri doldurur.", "görünür": "yanlış olunca öğe görünmez.",
    "etkin": "yanlış olunca öğe soluklaşır, kullanılamaz.", "canlandır": "Değişiklikler yumuşak bir hareketle olur.",
    "saydamlık": "0 (görünmez) ile 1 (dolu) arası.", "ölçek": "Öğeyi büyütür ya da küçültür: 1 olduğu gibi, 2 iki katı.",
    "stil": "Yukarıda tanımladığın bir stilin görünümünü verir. Örnek: stil başlık",
    "ipucu": "Üzerine gelince (kutularda boşken içinde) görünen kısa yazı.",
    "boyut": "Yazının büyüklüğü. Örnek: boyut 28", "kalın": "Yazıyı kalın yapar.", "italik": "Yazıyı eğik yapar.",
    "renk": "Rengi. Örnek: renk mavi", "arka": "Arkasındaki renk. Örnek: arka sarı",
    "hizala": "İçindekilerin yeri: sol, orta, sağ ya da yay.", "dikey": "Satırda üst, orta ya da alt.",
    "köşe": "Köşelerin yuvarlaklığı. Örnek: köşe 12", "iç_boşluk": "Kenarla içindekiler arasındaki boşluk.",
    "boşluk": "İçindeki öğelerin arasındaki boşluk.", "kaydır": "Sığmayan içerik kaydırılır.",
    "gölge": "Kutunun altına gölge koyar.", "kenarlık": "Kutunun çizgisinin rengi.", "cam": "Kutuyu buzlu cam gibi yapar.",
    "etiket": "Öğenin yanında ya da üstünde yazan adı. Örnek: etiket \"Adın\"",
    "gizli": "Yazılanlar nokta olarak görünür (parola).", "çok_satırlı": "Kutuya birden çok satır yazılabilir.",
    "seçenekler": "Açılır listede görünecek liste. Örnek: seçenekler liste(\"Ankara\", \"İzmir\")",
    "en_az": "Kaydırıcının en küçük değeri (yazmazsan 0).", "en_çok": "Kaydırıcının en büyük değeri (yazmazsan 100).",
    "adım": "Kaydırıcı her seferinde bu kadar ilerler. Örnek: adım 5",
    "başlıklar": "Tablonun sütun adları. Satırlar sözlük ya da kendi türünse sütun bu adla bulunur.",
    "seçilen": "Seçilenin sırasını tutan değerin adı (ilki 1). Tabloda 0, hiçbiri seçili değil demektir. Örnek: seçilen sıra",
    "başlık": "İleti kutusunun üstündeki yazı. Örnek: başlık \"Emin misin?\"",
    "kısayol": "Klavyeden çalıştırır. Örnek: kısayol \"Ctrl+N\" (Mac'te Cmd+N olur)",
}

# ad: (imza, açıklama)
YERLESIK_ACIKLAMALARI = {
    "uzunluk": ("uzunluk(değer) → sayı", "Listenin, yazının ya da sözlüğün öğe sayısını verir."),
    "liste": ("liste(öğeler…) → liste", "Yeni bir liste yapar. Örnek: liste(1, 2, 3)"),
    "sözlük": ("sözlük(anahtar: değer, …) → sözlük",
               "Anahtar-değer çiftlerinden bir sözlük yapar. Örnek: sözlük(\"Ece\": 90)"),
    "sayıya": ("sayıya(değer) → sayı", "Yazıyı sayıya çevirir. Örnek: sayıya(\"42\") → 42"),
    "yazıya": ("yazıya(değer) → yazı", "Değeri yazıya çevirir. Örnek: yazıya(42) → \"42\""),
    "girdi": ("girdi(soru) → yazı", "Kullanıcıdan klavyeyle bir yazı alır."),
    "rastgele": ("rastgele(en_az, en_çok) → sayı", "İki sayı arasında rastgele bir tam sayı verir."),
    "aralık": ("aralık(son) / aralık(baş, son, adım: n) → liste",
               "Sayı listesi yapar. Örnek: aralık(1, 5) → 1, 2, 3, 4, 5"),
    "yuvarla": ("yuvarla(sayı, basamak) → sayı", "Sayıyı yuvarlar. Örnek: yuvarla(3.146, 2) → 3.15"),
    "mutlak": ("mutlak(sayı) → sayı", "Sayının işaretsiz hâlini verir: mutlak(-5) → 5"),
    "en_büyük": ("en_büyük(değerler…)", "En büyük değeri verir: en_büyük(3, 7, 1) → 7"),
    "en_küçük": ("en_küçük(değerler…)", "En küçük değeri verir: en_küçük(3, 7, 1) → 1"),
    "toplam": ("toplam(liste) → sayı", "Listedeki sayıların toplamını verir."),
    "hata_ver": ("hata_ver(ileti)", "Programda bir hata oluşturur; \"dene\" ile yakalanabilir."),
}

TUR_ACIKLAMALARI = {
    "sayı": "Sayı türü: 5, -3, 2.5 gibi.",
    "yazı": "Yazı türü: \"Merhaba\" gibi tırnak içindeki harfler.",
    "mantık": "Mantık türü: doğru ya da yanlış.",
    "liste": "Liste türü: sıralı öğeler. Örnek: liste(1, 2, 3)",
    "sözlük": "Sözlük türü: anahtar-değer çiftleri.",
    "herhangi": "Herhangi bir türden değer olabilir.",
}

# tür: {yöntem: (imza, açıklama)}
YONTEM_ACIKLAMALARI = {
    "liste": {
        "ekle": ("ekle(öğe)", "Listenin sonuna bir öğe ekler."),
        "ekle_başa": ("ekle_başa(öğe)", "Listenin başına bir öğe ekler."),
        "koy": ("koy(sıra, öğe)", "Verilen sıradaki öğenin yerine yenisini koyar."),
        "çıkar": ("çıkar(öğe)", "Öğeyi listeden çıkarır."),
        "içerir": ("içerir(öğe) → mantık", "Öğe listede varsa doğru verir."),
        "sırala": ("sırala(göre: komut)", "Listeyi küçükten büyüğe sıralar."),
        "ters": ("ters()", "Listenin sırasını tersine çevirir."),
        "öğe": ("öğe(sıra)", "Verilen sıradaki öğeyi verir (ilk öğe 1'dir)."),
        "süz": ("süz(komut) → liste", "Komutun doğru dediği öğelerden yeni bir liste yapar."),
        "dönüştür": ("dönüştür(komut) → liste", "Her öğeyi komuttan geçirip yeni bir liste yapar."),
        "bul": ("bul(komut)", "Komutun doğru dediği ilk öğeyi verir."),
        "parça": ("parça(baş, son) → liste", "Listenin bir parçasını verir."),
        "ilk": ("ilk()", "Listenin ilk öğesini verir."),
        "son": ("son()", "Listenin son öğesini verir."),
        "sıra": ("sıra(öğe) → sayı", "Öğenin listedeki sırasını verir."),
        "birleştir": ("birleştir(ayraç) → yazı", "Öğeleri aralarına ayraç koyarak tek yazı yapar."),
        "boş_mu": ("boş_mu() → mantık", "Liste boşsa doğru verir."),
    },
    "yazı": {
        "büyük": ("büyük() → yazı", "Yazıyı büyük harfe çevirir."),
        "küçük": ("küçük() → yazı", "Yazıyı küçük harfe çevirir."),
        "böl": ("böl(ayraç) → liste", "Yazıyı parçalara ayırır: \"a b\".böl() → \"a\", \"b\""),
        "içerir": ("içerir(parça) → mantık", "Yazının içinde parça varsa doğru verir."),
        "değiştir": ("değiştir(eski, yeni) → yazı", "Yazıdaki bir parçayı başkasıyla değiştirir."),
        "kırp": ("kırp() → yazı", "Baştaki ve sondaki boşlukları siler."),
        "başlıyor_mu": ("başlıyor_mu(parça) → mantık", "Yazı bu parçayla başlıyorsa doğru verir."),
        "bitiyor_mu": ("bitiyor_mu(parça) → mantık", "Yazı bu parçayla bitiyorsa doğru verir."),
        "parça": ("parça(baş, son) → yazı", "Yazının bir parçasını verir."),
        "tekrar": ("tekrar(kez) → yazı", "Yazıyı art arda tekrarlar: \"ab\".tekrar(2) → \"abab\""),
        "harfler": ("harfler() → liste", "Yazının harflerinden bir liste yapar."),
        "boş_mu": ("boş_mu() → mantık", "Yazı boşsa doğru verir."),
    },
    "sözlük": {
        "al": ("al(anahtar, yoksa)", "Anahtarın değerini verir; anahtar yoksa ikinci girdiyi."),
        "koy": ("koy(anahtar, değer)", "Anahtara bir değer koyar."),
        "içerir": ("içerir(anahtar) → mantık", "Anahtar sözlükte varsa doğru verir."),
        "çıkar": ("çıkar(anahtar)", "Anahtarı ve değerini sözlükten çıkarır."),
        "anahtarlar": ("anahtarlar() → liste", "Sözlüğün anahtarlarının listesi."),
        "değerler": ("değerler() → liste", "Sözlüğün değerlerinin listesi."),
    },
}

# kitaplık: {üye: açıklama}
_FARE_ACIKLAMALARI = {
    "fare_x": "Farenin (ya da ekrana dokunan parmağın) oyundaki x yeri; sağa gidince büyür.",
    "fare_y": "Farenin (ya da ekrana dokunan parmağın) oyundaki y yeri; aşağı inince büyür.",
    "basılı": "Farenin sol düğmesi basılıysa ya da ekrana bir parmak değiyorsa doğru verir.",
    "ekran_tuşu": "Ekrana, parmakla basılan bir tuş koyar; klavyedeki tuş gibi çalışır: "
                  "oyun.ekran_tuşu(\"sol\", 60, 340)",
}

# Oyunda kendiliğinden çalışan komutlar: ne zaman çalıştıkları
OLAY_ACIKLAMALARI = {
    "her_kare": "Oyun her çizildiğinde (saniyede yaklaşık 60 kez) çalışır.",
    "tuşa_basılınca": "Klavyede (ya da ekrandaki tuşlarda) bir tuşa basılınca çalışır.",
    "çarpışınca": "İki nesne birbirine çarpınca çalışır.",
    "ekrana_basılınca": "Fareyle ya da parmakla ekrana basılınca çalışır; x ve y basılan yerdir.",
    "nesneye_basılınca": "Fareyle ya da parmakla bir nesneye basılınca çalışır; basılan nesne girdisine verilir.",
}

KITAPLIK_ACIKLAMALARI = {
    "oyun": _FARE_ACIKLAMALARI,
    "oyun3b": _FARE_ACIKLAMALARI,
    "dosya": {
        "oku": "Dosyanın içindekini yazı olarak okur: dosya.oku(\"notlar.txt\")",
        "satırlar": "Dosyanın satırlarını liste olarak okur.",
        "yaz": "Dosyaya yazar (eski içeriği siler): dosya.yaz(\"a.txt\", \"merhaba\")",
        "ekle": "Dosyanın sonuna ekler.",
        "var_mı": "Dosya varsa doğru verir.",
        "sil": "Dosyayı siler.",
        "klasör_yap": "Yeni bir klasör açar.",
        "içindekiler": "Klasördeki dosyaların listesini verir.",
        "kaydet": "Bir değeri (sayı, liste, sözlük, kendi türünden nesne ...) dosyaya kaydeder: "
                  "dosya.kaydet(\"rekor\", puan)",
        "yükle": "kaydet ile kaydedilen değeri geri yükler; sözlük sözlük olarak, nesne alanlarıyla "
                 "(noktayla okunan kayıt) gelir.",
    },
    "tarih": {
        "şimdi": "Şu anki tarih ve saat.",
        "bugün": "Bugünün tarihi.",
        "oluştur": "Verilen yıl, ay ve günden bir tarih yapar.",
        "oku": "Yazıdan bir tarih okur.",
        "bekle": "Verilen saniye kadar bekler.",
    },
    "internet": {
        "al": "Bir internet adresindeki sayfayı yazı olarak alır.",
        "veri_al": "Bir adresten hazır veri (JSON) alır; noktayla okunur: hava.sıcaklık",
        "indir": "Bir adresteki dosyayı indirir.",
        "gönder": "Bir adrese veri gönderir.",
    },
    "veritabanı": {"aç": "Bir veritabanı dosyasını açar (yoksa yapar)."},
    "matematik": {
        "karekök": "Sayının karekökünü verir: matematik.karekök(16) → 4",
        "üs": "Sayının üssünü verir: matematik.üs(2, 3) → 8",
        "pi": "Pi sayısı: 3.14159... (dairenin çevresi / çapı)",
        "sin": "Açının sinüsü; açı DERECE ile verilir: matematik.sin(90) → 1",
        "cos": "Açının kosinüsü; açı DERECE ile verilir: matematik.cos(0) → 1",
        "tan": "Açının tanjantı; açı DERECE ile verilir: matematik.tan(45) → 1",
        "aşağı_yuvarla": "Sayıyı aşağıya, tam sayıya yuvarlar: matematik.aşağı_yuvarla(3.7) → 3",
        "yukarı_yuvarla": "Sayıyı yukarıya, tam sayıya yuvarlar: matematik.yukarı_yuvarla(3.2) → 4",
        "rastgele_ondalık": "0 ile 1 arasında rastgele bir ondalık sayı verir.",
        "uzaklık": "İki nokta arasındaki uzaklık: matematik.uzaklık(0, 0, 3, 4) → 5",
        "açı": "Birinci noktadan ikinciye bakışın açısı (derece; sağ 0, aşağı 90): "
               "matematik.açı(x1, y1, x2, y2)",
    },
}

# Pencerede zamanlayıcı: "her 1 saniyede:" / "3 saniye sonra:" (bağlama bağlı sözcükler).
ZAMANLAYICI_ACIKLAMALARI = {
    "saniyede": ("her … saniyede:", "Pencerede zamanlayıcı: altındaki satırlar belli aralıkla hep "
                 "tekrar çalışır. Örnek: her 1 saniyede: (kesirli olabilir, en az 0.05). Durdurmak "
                 "için bir eğer bloğunun içine koy."),
    "saniye": ("… saniye sonra:", "Pencerede zamanlayıcı: altındaki satırlar verilen süre geçince "
               "bir kez çalışır. Örnek: 3 saniye sonra:"),
    "sonra": ("… saniye sonra:", "Pencerede zamanlayıcı: altındaki satırlar verilen süre geçince "
              "bir kez çalışır. Örnek: 3 saniye sonra:"),
}

_TUR_GORUNEN = {"işlev": "komut", "yerleşik": "yerleşik komut", "yöntem": "komut",
                "modül": "TYD dosyası", "python": "Python modülü"}


# ---------------------------------------------------------------- yardımcılar
def _eslesir(aday, kelime):
    """aday, yazılan kelimeyle başlıyor mu? ASCII yazım da eşleşir (eg → eğer)."""
    if not kelime:
        return True
    a, k = kucuk(aday), kucuk(kelime)
    if a == k:
        return False
    return a.startswith(k) or ascii_katla(a).startswith(ascii_katla(k))


def ad_gecerli_mi(ad):
    return bool(ad) and ad.isidentifier()


def _alici_ifadesi(metin):
    """'yazdır notlar.süz(f).' gibi satır parçasının sonundaki (noktadan önceki)
    ifade: notlar.süz(f). Parantez ve tırnakların içi atlanır."""
    j = len(metin)
    derinlik = 0
    while j > 0:
        c = metin[j - 1]
        if c in ")]":
            derinlik += 1
        elif c in "([":
            if derinlik == 0:
                break
            derinlik -= 1
        elif c in "\"'":
            k = metin.rfind(c, 0, j - 1)
            if k < 0:
                break
            j = k
            continue
        elif derinlik == 0 and not (c.isalnum() or c in "_."):
            break
        j -= 1
    return metin[j:].strip()


def _belge(onler):
    """Bir tanımın hemen üstündeki "--" notları (boş satırla ayrılmamış)."""
    satirlar = "".join(onler).split("\n")[:-1]
    notlar = []
    for s in reversed(satirlar):
        s = s.strip()
        if not s.startswith("--"):
            break
        notlar.append(s[2:].strip())
    return " ".join(reversed(notlar)).strip()


def _satir_notu(on):
    """Satır sonundaki not: x = 5 -- puan."""
    on = (on or "").strip()
    return on[2:].strip() if on.startswith("--") else ""


class _Kayitci(Denetci):
    """Denetçinin tür çıkarımını kaydeder: ifade düğümü → tür."""

    def __init__(self, agac, dizin=None):
        super().__init__(agac, dizin)
        self.tipler = {}

    def ifade(self, d, kapsam):
        tip = super().ifade(d, kapsam)
        self.tipler[id(d)] = tip
        return tip

    def atama(self, d, kapsam):
        super().atama(d, kapsam)
        if d.hedef.tur == "Ad":
            self.tipler[id(d.hedef)] = self.tipler.get(id(d.deger), H)

    def deyim(self, d, kapsam, ust_duzey):
        super().deyim(d, kapsam, ust_duzey)
        if d.tur == "Her":
            self.tipler[id(d.degisken_b)] = kapsam.bul(d.degisken) or H


class _Alan:
    """Ad kapsamı (komut, test, pencere, öğe ya da olmazsa bloğu)."""

    def __init__(self, ust, dugum=None, tur_adi=None):
        self.ust = ust
        self.dugum = dugum
        self.tur_adi = tur_adi
        self.yereller = {}      # ad -> anahtar
        self.bas = self.bit = 0


class Cozum:
    """Bir TYD kaynağının çözümü: adların tanımları, kullanıldıkları yerler,
    kapsamlar ve türler."""

    def __init__(self, kod, dizin=None):
        self.kod = kod or ""
        self.dizin = dizin
        self.agac, self.teshisler = cozumle(self.kod)
        self.den = _Kayitci(self.agac, dizin)
        try:
            self.den.calistir()
        except Exception:   # denetçi yarım kodda takılırsa elde olanla devam edilir
            pass
        self.bilgi = self.den.b
        self.belirtecler = [b for b in self.agac.belirtecler()]
        self._sira = {id(b): i for i, b in enumerate(self.belirtecler)}
        self.tanimlar = {}      # anahtar -> (belirteç, çeşit, düğüm, sahip)
        self.refler = []        # (belirteç, anahtar, tür)
        self.bagsiz = []        # f(ad: değer) girdilerinden hangi komutun olduğu bilinmeyenler
        self.program = _Alan(None)
        self.kapsamlar = []     # _Alan (program dışındakiler)
        try:
            self._program_tanimlari()
            for d in self.agac.deyimler:
                self._gez(d, self.program)
            self._kapsam_sinirlari()
        except Exception:
            pass

    # ----------------------------------------------------------- tanımlar
    def _tanim(self, anahtar, b, cesit, dugum, sahip=None):
        if b is None:
            return
        if anahtar not in self.tanimlar:
            self.tanimlar[anahtar] = (b, cesit, dugum, sahip)
        self.refler.append((b, anahtar, None))

    def kullan_adi(self, d):
        for ad, _dosya, m in self.bilgi.moduller:
            if m is d:
                return ad
        if d.takma:
            return d.takma
        return os.path.splitext(os.path.basename(d.dosya))[0]

    def _program_tanimlari(self):
        for d in self.agac.deyimler:
            t = d.tur
            if t == "Islev":
                self._tanim(("p", d.ad), d.ad_b, "komut", d)
            elif t == "TurTanim":
                self._tanim(("p", d.ad), d.ad_b, "tür", d)
                for a in d.alanlar:
                    self._tanim(("u", d.ad, a.ad), a.ad_b, "alan", a, d)
                for k in d.komutlar:
                    self._tanim(("u", d.ad, k.ad), k.ad_b, "yöntem", k, d)
            elif t == "OgeTanim":
                self._tanim(("p", d.ad), d.ad_b, "öğe", d)
            elif t == "Hesapla":
                self._tanim(("p", d.ad), d.ad_b, "hesapla", d)
            elif t == "Stil":
                self._tanim(("p", d.ad), d.ad_b, "stil", d)
            elif t == "Kullan":
                ad = self.kullan_adi(d)
                b = d.cocuklar[-2] if d.takma else (d.cocuklar[1] if len(d.cocuklar) > 1 else None)
                if d.takma and not (isinstance(b, Belirtec) and b.metin == d.takma):
                    b = next((x for x in d.cocuklar if isinstance(x, Belirtec) and x.tur == "AD"
                              and x.metin == d.takma), None)
                cesit = "köprü" if d.dosya.lower().endswith(".tydk") else "modül"
                self._tanim(("p", ad), b, cesit, d)
            elif t == "KullanAlan":
                ad = d.takma or (d.alan_adi if d.python is None else d.python.split(".")[-1])
                b = d.ad_b if isinstance(d.ad_b, Belirtec) else None
                self._tanim(("p", ad), b, "kitaplık" if d.python is None else "python", d)
        self._program_degerleri(self.agac.deyimler)

    def _program_degerleri(self, deyimler):
        for d in deyimler:
            if not isinstance(d, Dugum):
                continue
            if d.tur in _KAPSAM_DUGUMLERI + ("TurTanim", "Stil", "Tema", "Hata"):
                continue
            if d.tur == "Atama" and d.hedef.tur == "Ad":
                self._tanim(("p", d.hedef.ad), d.hedef.b,
                            "sabit" if d.alan.get("sabit") else "değer", d)
            elif d.tur == "Her":
                self._tanim(("p", d.degisken), d.degisken_b, "değer", d)
            self._program_degerleri([c for c in d.cocuklar if isinstance(c, Dugum)])

    def _yerelleri_tara(self, dugum, alan):
        """Komutun (testin, pencerenin ...) içinde değer verilen adlar: program
        değeri değilse o kapsamın yerel adıdır (denetçideki gibi)."""
        for c in dugum.cocuklar:
            if not isinstance(c, Dugum) or c.tur in ("Islev", "TurTanim", "OgeTanim"):
                continue
            ad = b = None
            if c.tur == "Atama" and c.hedef.tur == "Ad":
                ad, b = c.hedef.ad, c.hedef.b
            elif c.tur in ("Her", "EkranHer"):
                ad, b = c.degisken, c.degisken_b
            if ad and ad not in alan.yereller and ad not in self.bilgi.program_degerleri:
                anahtar = ("y", id(alan.dugum), ad)
                alan.yereller[ad] = anahtar
                self._tanim(anahtar, b, "değer", c, alan.dugum)
            self._yerelleri_tara(c, alan)

    # ----------------------------------------------------------- ad çözme
    def coz(self, ad, alan):
        k = alan
        while k is not None:
            if ad in k.yereller:
                return k.yereller[ad]
            k = k.ust
        return ("p", ad)

    def olasi_sahipler(self, ad, bakilan=()):
        """Türü bilinmeyen nesnenin (listeden, döngüden, komuttan gelen) .ad üyesi neyin olabilir:
        kendi türlerin adları; hazır bir değer ya da dışarıdan gelen veri de olabiliyorsa None."""
        sahipler = [t for t, d in self.bilgi.turler.items()
                    if any(x.ad == ad for x in d.alanlar + d.komutlar)]
        # Hazır kitaplıkların değerleri (oyun nesnesinin x'i, tablonun sütunu) ancak kitaplık kullanılıyorsa gelir.
        # Kullanılan .tyd dosyasında bu adda bir üye geçmiyorsa oradan gelen nesne de karışmaz.
        diger = [d for d in self.agac.deyimler if d.tur == "Kullan" and self._dosyada_gecer(d, ad, bakilan)]
        hazir = [*YONTEMLER.values(), *(ALAN.TURLER.values() if diger or any(
            d.tur == "KullanAlan" for d in self.agac.deyimler) else ())]
        disaridan = bool(diger) or any(d.tur == "KullanAlan" and
                        (d.python is not None or d.alan_adi not in ALAN.OYUN_ALANLARI + ("matematik", "tarih"))
                        for d in self.agac.deyimler)
        return sahipler + ([None] if disaridan or any(ad in tablo for tablo in hazir) else [])

    def _dosyada_gecer(self, d, ad, bakilan):
        """kullan "arac.tyd": o dosyadaki nesnelerde .ad üyesi olabilir mi? Dosya okunamıyorsa olabilir."""
        yol = os.path.abspath(os.path.join(self.dizin, d.dosya)) if self.dizin else ""
        if yol in bakilan:
            return False
        mc = _modul_cozumu(yol) if yol.lower().endswith(".tyd") else None
        return mc is None or any(k[0] == "ö" and k[2] == ad for _b, k, _t in mc.refler) \
            or bool(mc.olasi_sahipler(ad, (*bakilan, yol)))

    def uye_anahtari(self, d):
        tip = self.den.tipler.get(id(d.nesne))
        if tip in (None, H) and self.den.akis is not None:
            # Döngüden, listeden gelen nesne: akış türünü kesin biliyorsa ve ad tek türde varsa odur.
            v = self.den.akis.sahipler.get(id(d))
            if v and v.tur in self.bilgi.turler and [d.ad] == [
                    x.ad for t in self.bilgi.turler.values() for x in t.alanlar + t.komutlar if x.ad == d.ad]:
                tip = v.tur
        if tip in self.bilgi.turler:
            return ("u", tip, d.ad)
        if tip == "modül" and d.nesne.tur == "Ad":
            return ("m", d.nesne.ad, d.ad)
        return ("ö", tip or H, d.ad)

    def tur_komutu(self, tur, ad):
        t = self.bilgi.turler.get(tur)
        if t is None:
            return None
        return next((k for k in t.komutlar if k.ad == ad), None)

    def _adli_anahtari(self, hedef, ad, alan):
        """f(ad: değer): girdinin adı, çağrılan komutun girdisine bağlanır."""
        if hedef.tur == "Ad":
            k = self.coz(hedef.ad, alan)
            if k[0] != "p":
                return None
            n = k[1]
            for tablo in (self.bilgi.islevler, self.bilgi.ogeler):
                f = tablo.get(n)
                if f is not None and any(g.ad == ad for g in f.girdiler):
                    return ("y", id(f), ad)
            t = self.bilgi.turler.get(n)
            if t is not None and any(a.ad == ad for a in t.alanlar):
                return ("u", n, ad)
        elif hedef.tur == "Uye":
            k = _turunu_bul(self, self.uye_anahtari(hedef))
            if k[0] == "u":
                f = self.tur_komutu(k[1], k[2])
                if f is not None and any(g.ad == ad for g in f.girdiler):
                    return ("y", id(f), ad)
        return None

    # ----------------------------------------------------------- gezinti
    def _ref(self, b, anahtar, tip=None):
        if isinstance(b, Belirtec):
            self.refler.append((b, anahtar, tip))

    def _tip_refleri(self, dugum):
        """girdi / alan türünde kendi türünün adı: a: Kedi, liste(Kedi)."""
        for b in dugum.cocuklar[1:]:
            if isinstance(b, Belirtec) and b.tur == "AD" and b.metin in self.bilgi.turler:
                self._ref(b, ("p", b.metin))

    def _islev_gez(self, f, tur_adi=None):
        alan = _Alan(self.program, f, tur_adi)
        if tur_adi:
            alan.yereller["bu"] = ("bu", tur_adi)
        for g in f.girdiler:
            anahtar = ("y", id(f), g.ad)
            alan.yereller[g.ad] = anahtar
            self._tanim(anahtar, g.ad_b, "girdi", g, f)
            self._tip_refleri(g)
            if g.varsayilan is not None:
                self._gez(g.varsayilan, self.program)
        self._yerelleri_tara(f.govde, alan)
        self._gez(f.govde, alan)
        self.kapsamlar.append(alan)

    def _gez(self, d, alan):
        t = d.tur
        if t == "Ad":
            self._ref(d.b, self.coz(d.ad, alan), self.den.tipler.get(id(d)))
            return
        if t == "Bicimli":
            for p in d.parcalar:
                if isinstance(p, Dugum):
                    self._gez(p, alan)
            return
        if t == "Uye":
            self._gez(d.nesne, alan)
            self._ref(d.ad_b, self.uye_anahtari(d), self.den.tipler.get(id(d)))
            return
        if t == "Cagri":
            self._gez(d.hedef, alan)
            for a in d.argumanlar:
                self._gez(a, alan)
            for ab, a in (d.alan.get("adli") or []):
                k = self._adli_anahtari(d.hedef, ab.metin, alan)
                if k is not None:
                    self._ref(ab, k)
                else:
                    self.bagsiz.append(ab)
                self._gez(a, alan)
            return
        if t in ("Islev", "OgeTanim"):
            self._islev_gez(d)
            return
        if t == "TurTanim":
            for a in d.alanlar:
                self._tip_refleri(a)
                if a.varsayilan is not None:
                    self._gez(a.varsayilan, self.program)
            for k in d.komutlar:
                self._islev_gez(k, d.ad)
            return
        if t in ("Test", "Pencere"):
            yeni = _Alan(alan, d)
            self._yerelleri_tara(d, yeni)
            for c in d.cocuklar:
                if isinstance(c, Dugum):
                    self._gez(c, yeni)
            self.kapsamlar.append(yeni)
            return
        if t in ("Her", "EkranHer"):
            self._gez(d.liste, alan)
            if not self._tanimli_belirtec(d.degisken_b):
                self._ref(d.degisken_b, self.coz(d.degisken, alan),
                          self.den.tipler.get(id(d.degisken_b)))
            self._gez(d.govde, alan)
            return
        if t == "Dene":
            self._gez(d.govde, alan)
            hata = _Alan(alan, d.hata_govde)
            hata.yereller["hata"] = ("hata",)
            self._gez(d.hata_govde, hata)
            if d.hata_govde.ilk() is not None:
                self.kapsamlar.append(hata)
            return
        if t == "Hata":
            # Hatalı satırdaki adlar da bilinen adlara bağlanır (Adı Değiştir onları da değiştirir).
            onceki = None
            for b in d.cocuklar:
                if isinstance(b, Belirtec) and b.tur == "AD" and not (
                        onceki is not None and onceki.metin == "."):
                    k = self.coz(b.metin, alan)
                    if k in self.tanimlar:
                        self._ref(b, k)
                if isinstance(b, Belirtec):
                    onceki = b
            return
        for c in d.cocuklar:
            if isinstance(c, Dugum):
                self._gez(c, alan)

    def _tanimli_belirtec(self, b):
        return any(x is b for x, _k, _t in self.refler)

    def _kapsam_sinirlari(self):
        """Kapsamların satır aralığı. Programın en üstündeki bir komutun aralığı,
        sonraki deyime kadar uzar: komutun sonuna yazılan yeni satır da içindedir."""
        ust = self.agac.deyimler
        sonraki = {}
        for i, d in enumerate(ust):
            bas = ust[i + 1].ilk().satir - 1 if i + 1 < len(ust) and ust[i + 1].ilk() else 10 ** 9
            sonraki[id(d)] = bas
            if d.tur == "TurTanim":
                for j, k in enumerate(d.komutlar):
                    sonraki[id(k)] = (d.komutlar[j + 1].ilk().satir - 1
                                      if j + 1 < len(d.komutlar) else bas)
        for a in self.kapsamlar:
            r = a.dugum.aralik()
            a.bas = r[0]
            a.bit = max(r[2], sonraki.get(id(a.dugum), r[2]))

    # ----------------------------------------------------------- sorgular
    def kapsam(self, satir, girintili=True):
        """satır numarasındaki en içteki kapsam (girintisiz satır: program)."""
        if not girintili:
            return self.program
        en = self.program
        for a in self.kapsamlar:
            if a.bas <= satir <= a.bit and (en is self.program or a.bas >= en.bas):
                en = a
        return en

    def konumdaki(self, satir, sutun):
        """(belirteç, anahtar, tür) ya da None; imleç adın hemen sonunda da olabilir."""
        aday = None
        for b, k, tip in self.refler:
            if b.satir == satir and b.sutun <= sutun <= b.sutun + len(b.metin):
                if aday is None or (aday[0].sutun + len(aday[0].metin) == sutun
                                    and b.sutun == sutun) \
                        or (aday[0] is b and aday[2] is None and tip is not None):
                    aday = (b, k, tip)
        return aday

    def konumdaki_belirtec(self, satir, sutun):
        for b in self.belirtecler:
            if b.satir == satir and b.metin and b.tur not in ("SATIR",) \
                    and b.sutun <= sutun <= b.sutun + len(b.metin):
                return b
        return None

    def ada_gore(self, ad):
        """Konum bilinmiyorsa: önce programdaki ad, sonra herhangi bir yerel ad."""
        if ("p", ad) in self.tanimlar:
            return ("p", ad)
        for k in self.tanimlar:
            if k[0] == "y" and k[2] == ad:
                return k
        for k in self.tanimlar:
            if k[0] == "u" and k[2] == ad:
                return k
        return ("p", ad)

    def onler(self, dugum):
        """Düğümün ilk belirtecinden önceki boşluk ve notlar (girinti belirteçleri dahil)."""
        ilk = dugum.ilk() if isinstance(dugum, Dugum) else dugum
        if ilk is None:
            return []
        i = self._sira.get(id(ilk))
        parcalar = [ilk.on]
        while i is not None and i > 0:
            i -= 1
            b = self.belirtecler[i]
            if b.metin:
                break
            parcalar.insert(0, b.on)
        return parcalar

    def belge(self, dugum):
        metin = _belge(self.onler(dugum))
        if not metin and isinstance(dugum, Dugum):
            son = [b for b in dugum.belirtecler() if b.tur == "SATIR"]
            if son and dugum.tur in ("Atama", "Hesapla", "Alan"):
                metin = _satir_notu(son[-1].on)
        return metin


def _dizin(dosya):
    if not dosya or str(dosya).startswith("untitled:"):
        return None
    return os.path.dirname(os.path.abspath(dosya))


def _coz(kod, dosya=None):
    return Cozum(kod, _dizin(dosya))


# ---------------------------------------------------------------- tür bilgisi
def tur_gorunen(cozum, tip):
    if not tip or tip == H:
        return None
    if tip.startswith("köprü#"):
        try:
            return cozum.den.gorunen_tur(tip)
        except Exception:
            return None
    if tip.startswith("alan:"):
        return f"{tip[5:]} kitaplığı"
    return _TUR_GORUNEN.get(tip, tip)


def _modul_yolu(cozum, ad):
    for m_ad, dosya, _d in cozum.bilgi.moduller:
        if m_ad == ad and dosya.lower().endswith(".tyd"):
            if cozum.dizin is None:
                return None
            yol = os.path.join(cozum.dizin, dosya)
            return yol if os.path.isfile(yol) else None
    return None


_MODUL_ONBELLEK = {}


def _modul_cozumu(yol):
    try:
        anahtar = (os.path.abspath(yol), os.path.getmtime(yol))
    except OSError:
        return None
    c = _MODUL_ONBELLEK.get(anahtar[0])
    if c is not None and c[0] == anahtar[1]:
        return c[1]
    try:
        with open(yol, encoding="utf-8-sig") as f:
            icerik = f.read().replace("\r\n", "\n").replace("\r", "\n")
    except (OSError, UnicodeDecodeError):
        return None
    cozum = Cozum(icerik, os.path.dirname(os.path.abspath(yol)))
    _MODUL_ONBELLEK[anahtar[0]] = (anahtar[1], cozum)
    return cozum


def _modul_uyeleri(cozum):
    """kullan "x.tyd" ile gelen dosyanın dışarıya açık adları: (ad, çeşit)."""
    sonuc = []
    for k, (_b, cesit, _d, _s) in cozum.tanimlar.items():
        if k[0] == "p" and not k[1].startswith("_") and cesit not in ("modül", "köprü",
                                                                     "kitaplık", "python"):
            sonuc.append((k[1], cesit))
    return sonuc


def uyeler(cozum, tip, alici=None):
    """Türün üyeleri: [(ad, ikon)]."""
    if not tip:
        tip = H
    if tip in cozum.bilgi.turler:
        t = cozum.bilgi.turler[tip]
        gizli = alici != "bu"
        return ([(a.ad, "🔹") for a in t.alanlar if not (gizli and a.ad.startswith("_"))]
                + [(k.ad, "🔧") for k in t.komutlar if not (gizli and k.ad.startswith("_"))])
    if tip == "modül" and alici:
        yol = _modul_yolu(cozum, alici)
        mc = _modul_cozumu(yol) if yol else None
        if mc is None:
            return []
        return [(ad, "🔧" if cesit in ("komut", "öğe") else "📦") for ad, cesit in _modul_uyeleri(mc)]
    if tip.startswith("köprü#"):
        try:
            _i, _k, uy, _t = cozum.den.kopru_cozumle(tip)
        except Exception:
            return []
        return [(u.ad, "🔧" if u.cesit == "komut" else "🔹") for u in uy.values()]
    if tip.startswith("alan:"):
        alan = ALAN.ALANLAR.get(tip[5:])
        return [(a, "📦") for a in (alan or {}).get("uyeler", {})]
    if tip in ALAN.TURLER:
        return [(a, "🔹" if isinstance(v, str) else "🔧") for a, v in ALAN.TURLER[tip].items()]
    if tip in YONTEMLER:
        return [(a, "🔧") for a in YONTEMLER[tip]]
    if tip == H:
        # Türü bilinmiyor (listeden, döngüden gelen nesne): önce programın kendi türlerininkiler.
        sonuc = list(dict.fromkeys(x for t in cozum.bilgi.turler for x in uyeler(cozum, t)))
        gorulen = {a for a, _i in sonuc}
        for tablo in YONTEMLER.values():
            for a in tablo:
                if a not in gorulen:
                    gorulen.add(a)
                    sonuc.append((a, "🔧"))
        return sonuc
    return []


# ---------------------------------------------------------------- tamamlama
_SABLONLAR = (
    ("eğer", "eğer … :", "eğer $0:\n\t"),
    ("eğer", "eğer … değilse …", "eğer $0:\n\t\ndeğilse:\n\t"),
    ("komut", "komut …(…):", "komut $0():\n\t"),
    ("tekrarla", "… kez tekrarla:", "$0 kez tekrarla:\n\t"),
    ("her", "… içindeki her … için:", "$0 içindeki her öğe için:\n\tyazdır öğe"),
    ("iken", "… iken:", "$0 iken:\n\t"),
    ("tür", "tür …:", "tür $0:\n\tad: yazı"),
    ("dene", "dene … olmazsa …", "dene:\n\t$0\nolmazsa:\n\tyazdır hata"),
    ("test", "test \"…\":", "test \"$0\":\n\tdoğrula "),
)
# Yalnızca pencerenin (ya da kendi öğenin) içinde önerilen şablonlar: zamanlayıcı.
_EKRAN_SABLONLARI = (
    ("her", "her … saniyede:", "her $0 saniyede:\n\t"),
    ("saniye", "her … saniyede:", "her $0 saniyede:\n\t"),
    ("saniye", "… saniye sonra:", "$0 saniye sonra:\n\t"),
    ("sonra", "… saniye sonra:", "$0 saniye sonra:\n\t"),
    ("seçim", "seçim … ile seçenekler …", "seçim $0 ile seçenekler liste(\"\", \"\"), etiket \"\""),
    ("sekmeler", "sekmeler: sekme …:", "sekmeler:\n\tsekme \"$0\":\n\t\t"),
    ("menü", "menü …: seçenek …:", "menü \"Dosya\":\n\tseçenek \"$0\":\n\t\ttıklanınca:\n\t\t\t"),
    ("ileti", "ileti … ile başlık …:", "ileti $0 ile başlık \"\":\n\t"),
)


def _yoklama_turu(kod, satir, alici, dizin):
    """Alıcı ifadenin türü: imlecin satırı "yoklama_tyd_ = <alıcı>" yapılıp
    denetlenir (yarım satır yüzünden tür bilgisi kaybolmasın). (tür, çözüm)"""
    satirlar = kod.split("\n")
    if satir is None or not 1 <= satir <= len(satirlar):
        satirlar.append("")
        satir = len(satirlar)
    eski = satirlar[satir - 1]
    girinti = eski[:len(eski) - len(eski.lstrip(" \t"))]
    satirlar[satir - 1] = f"{girinti}{_YOKLAMA} = {alici}"
    cozum = Cozum("\n".join(satirlar), dizin)
    for d in _deyimler(cozum.agac):
        if d.tur == "Atama" and d.hedef.tur == "Ad" and d.hedef.ad == _YOKLAMA \
                and d.hedef.b.satir == satir:
            return cozum.den.tipler.get(id(d.deger), H), cozum
    return H, cozum


def _deyimler(dugum):
    for c in dugum.cocuklar:
        if isinstance(c, Dugum):
            yield c
            yield from _deyimler(c)


def _ayar_yeri(once):
    """İmleç bir öğenin ayar adı yazılacak yerindeyse (yazı "x" ile kalın, |) o öğenin henüz
    yazılmamış ayarları; değilse None."""
    sade = re.sub(r'"[^"]*"', '""', once)
    m = re.match(r"\s*(\w+)\b(?:.*?\s)?ile\s+(.*)$", sade)
    if not m or sade.count('"') % 2 or "--" in sade:
        return None
    tablo = {"pencere": AS.PENCERE_AYARLARI, "tema": AS.TEMA_AYARLARI}.get(m.group(1))
    tablo = tablo or AS.OGELER.get(m.group(1), (None, None, None))[2]
    yazilan = m.group(2).split(",")
    if tablo is None or yazilan[-1].strip() or m.group(2).count("(") != m.group(2).count(")"):
        return None
    var = {y.split()[0] for y in yazilan if y.strip()}
    return sorted((a for a in tablo if a not in var), key=lambda a: a in AS.ORTAK_AYARLAR)    # öğeye özgü olanlar önce


def tamamlama_onerileri(kelime, kod, once="", satir=None, dosya=None):
    kelime = kelime or ""
    kod = kod or ""
    once = once or ""
    dizin = _dizin(dosya)
    try:
        satir = int(satir) if satir is not None else None
    except (TypeError, ValueError):
        satir = None

    # ---- nokta sonrası: türüne göre üyeler
    if once.rstrip().endswith("."):
        alici = _alici_ifadesi(once.rstrip()[:-1])
        if not alici or alici[0].isdigit():
            return {"ok": True, "oneriler": []}
        try:
            tip, cozum = _yoklama_turu(kod, satir, alici, dizin)
            liste = uyeler(cozum, tip, alici if alici.isidentifier() else None)
        except Exception:
            liste = uyeler(Cozum(""), H)
        oneriler, gorulen = [], set()
        for ad, ikon in liste:
            if ad not in gorulen and _eslesir(ad, kelime):
                gorulen.add(ad)
                oneriler.append({"ikon": ikon, "kelime": ad})
        return {"ok": True, "oneriler": oneriler[:30]}

    ayarlar = _ayar_yeri(once)
    if ayarlar is not None:
        return {"ok": True, "oneriler": [{"ikon": "📚", "kelime": a} for a in ayarlar if _eslesir(a, kelime)]}

    if len(kelime) < 2:
        return {"ok": True, "oneriler": []}

    oneriler, gorulen = [], set()

    def ekle(ad, ikon):
        if ad and ad not in gorulen and ad != _YOKLAMA and _eslesir(ad, kelime):
            gorulen.add(ad)
            oneriler.append({"ikon": ikon, "kelime": ad})

    # kullan <kitaplık>
    if once.strip() in ("kullan",) + tuple(k for k, v in ASCII_ANAHTAR.items() if v == "kullan"):
        for ad in list(ALAN.ALANLAR) + ["python"]:
            ekle(ad, "📦")
        return {"ok": True, "oneriler": oneriler[:15]}

    try:
        cozum = Cozum(kod, dizin)
    except Exception:
        cozum = None
    girintili = once[:1] in (" ", "\t")
    kapsam = cozum.kapsam(satir, girintili) if (cozum and satir) else None
    ekran = False

    if once.strip() == "komut" and not girintili and cozum is not None and cozum.den.b.oyun:
        for ad in OLAY_ACIKLAMALARI:             # komut ekrana_basılınca(x, y): ...
            ekle(ad, "📚")

    # 1) bulunulan kapsamın adları (girdiler, yerel değerler, bu, hata)
    k = kapsam
    while k is not None and k is not cozum.program:
        for ad in sorted(k.yereller, key=lambda a: (len(a), a)):
            ekle(ad, "📌")
        if k.dugum is not None and k.dugum.tur in ("Pencere", "OgeTanim"):
            ekran = True
        k = k.ust

    # 2) programdaki adlar
    if cozum is not None:
        adlar = [kk[1] for kk, v in cozum.tanimlar.items() if kk[0] == "p"]
        for ad in sorted(adlar, key=lambda a: (len(a), a)):
            ekle(ad, "📌")

    # 3) anahtar sözcükler (Türkçe yazımı; ASCII yazım önerilmez)
    for ad in sorted(ANAHTARLAR + list(SATIR_BASI), key=lambda a: (len(a), a)):
        if ad == "doğrula" and not (kapsam is not None and kapsam.dugum is not None
                                    and kapsam.dugum.tur == "Test"):
            continue
        ekle(ad, "⭐")

    # 4) kod şablonları (yalnızca satır başında; zamanlayıcı yalnızca pencerede)
    if not once.strip():
        gorulen_sablon = set()
        for tetik, ad, sablon in _SABLONLAR + (_EKRAN_SABLONLARI if ekran else ()):
            if ad not in gorulen_sablon and (_eslesir(tetik, kelime) or kucuk(tetik) == kucuk(kelime)):
                gorulen_sablon.add(ad)
                oneriler.append({"ikon": "🧩", "kelime": ad, "sablon": sablon})

    # 5) yerleşik komutlar, türler, (pencerede) ekran öğeleri
    for ad in YERLESIKLER:
        ekle(ad, "📚")
    for ad in ("sayı", "yazı", "mantık", "liste", "sözlük", "herhangi"):
        ekle(ad, "📚")
    if ekran:
        for ad in list(AS.OGELER) + list(AS.OLAYLAR):
            ekle(ad, "📚")
    return {"ok": True, "oneriler": oneriler[:15]}


# ---------------------------------------------------------------- tanıma git
def _konum_anahtari(cozum, ad, satir, sutun):
    if satir is not None and sutun is not None:
        r = cozum.konumdaki(satir, sutun)
        if r is not None and (not ad or r[0].metin == ad):
            return r
    return None


def _turunu_bul(cozum, anahtar):
    """Türü bilinmeyen nesnenin üyesi (kedi.can) yalnızca bir türde varsa o türünkidir."""
    if anahtar[:2] == ("ö", H):
        sahipler = cozum.olasi_sahipler(anahtar[2])
        if len(sahipler) == 1 and sahipler[0]:
            return ("u", sahipler[0], anahtar[2])
    return anahtar


def _int(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        return None


def tanim_bul(kod, ad, dosya=None, satir=None, sutun=None):
    ad = (ad or "").strip()
    satir, sutun = _int(satir), _int(sutun)
    cozum = _coz(kod, dosya)
    # kullan "araçlar.tyd" satırında dosya adının üzerindeyse: o dosyayı aç
    if satir is not None and sutun is not None:
        b = cozum.konumdaki_belirtec(satir, sutun)
        if b is not None and b.tur == "YAZI":
            for d in cozum.agac.deyimler:
                if d.tur == "Kullan" and any(x is b for x in d.cocuklar) and cozum.dizin:
                    yol = os.path.join(cozum.dizin, d.dosya)
                    if os.path.isfile(yol):
                        return {"ok": True, "satir": 1, "sutun": 1, "yol": yol}
    if not ad or not ad_gecerli_mi(ad):
        return {"ok": False, "hata": "Geçerli bir ad seçilmedi."}
    r = _konum_anahtari(cozum, ad, satir, sutun)
    anahtar = _turunu_bul(cozum, r[1]) if r else cozum.ada_gore(ad)
    if anahtar in cozum.tanimlar:
        b = cozum.tanimlar[anahtar][0]
        return {"ok": True, "satir": b.satir, "sutun": b.sutun, "yol": None}
    if anahtar[0] == "m":
        yol = _modul_yolu(cozum, anahtar[1])
        mc = _modul_cozumu(yol) if yol else None
        if mc is not None and ("p", anahtar[2]) in mc.tanimlar:
            b = mc.tanimlar[("p", anahtar[2])][0]
            return {"ok": True, "satir": b.satir, "sutun": b.sutun, "yol": yol}
    if r is None:
        # Konumsuz: kullan ile gelen dosyalarda ara.
        for m_ad, _dosya, _d in cozum.bilgi.moduller:
            yol = _modul_yolu(cozum, m_ad)
            mc = _modul_cozumu(yol) if yol else None
            if mc is not None and ("p", ad) in mc.tanimlar and not ad.startswith("_"):
                b = mc.tanimlar[("p", ad)][0]
                return {"ok": True, "satir": b.satir, "sutun": b.sutun, "yol": yol}
    if anahtar[0] == "ö" or ad in YERLESIKLER or ad in ANAHTAR_ACIKLAMALARI:
        return {"ok": False, "hata": f"'{ad}' TYD'nin hazır bir adı; tanımı programında değil."}
    return {"ok": False, "hata": f"'{ad}' için tanım bulunamadı."}


# ---------------------------------------------------------------- adı değiştir
def _yasak_ad(yeni):
    if yeni in ANAHTARLAR or yeni in ASCII_ANAHTAR or yeni in SATIR_BASI:
        return f"'{yeni}' bir TYD anahtar sözcüğü; ad olarak kullanılamaz."
    if yeni in GELECEK:
        return f"'{yeni}' TYD'de ileride kullanılacak bir sözcük; başka bir ad seç."
    if yeni in YERLESIKLER or yeni in TEMEL_TURLER or yeni in ("bu", "hata"):
        return f"'{yeni}' TYD'nin hazır bir adı; başka bir ad seç."
    return None


def ad_degistir(kod, eski, yeni, satir=None, sutun=None, dosya=None):
    eski, yeni = (eski or "").strip(), (yeni or "").strip()
    if not ad_gecerli_mi(eski):
        return {"ok": False, "hata": "Değiştirilecek ad geçersiz."}
    if not ad_gecerli_mi(yeni):
        return {"ok": False, "hata": f"'{yeni}' geçerli bir ad değil (harfle başlamalı, "
                                     "boşluk içermemeli)."}
    yasak = _yasak_ad(yeni)
    if yasak:
        return {"ok": False, "hata": yasak}
    kod = kod or ""
    cozum = _coz(kod, dosya)
    r = _konum_anahtari(cozum, eski, _int(satir), _int(sutun))
    anahtar = _turunu_bul(cozum, r[1]) if r else cozum.ada_gore(eski)
    # Listeden, döngüden ya da komuttan gelen nesnenin üyesi: kedi.can hangi türün?
    belirsiz = [b for b, k, _t in cozum.refler if k == ("ö", H, eski)]
    sahipler = cozum.olasi_sahipler(eski) if belirsiz else []
    if len(sahipler) > 1 and (anahtar[0] == "u" or anahtar[:2] == ("ö", H)) and any(sahipler):
        adlar = " ya da ".join(s or "hazır bir değer" for s in sahipler)
        return {"ok": False, "hata": f"{belirsiz[0].satir}. satırdaki '{eski}' neyin adı, emin "
                                     f"olamadım: {adlar}. Programın bozulmasın diye hiçbir şeyi "
                                     "değiştirmedim; bu adı elle değiştir."}
    if anahtar not in cozum.tanimlar:
        if anahtar[0] == "m":
            return {"ok": False, "hata": f"'{eski}' başka bir dosyada tanımlı; adını o dosyada "
                                         "değiştir."}
        if anahtar[0] in ("ö", "bu", "hata") or eski in YERLESIKLER:
            return {"ok": False, "hata": f"'{eski}' TYD'nin hazır bir adı; değiştirilemez."}
        return {"ok": False, "hata": f"Kodda '{eski}' adının tanımı bulunamadı."}
    tanim_b, cesit, _d, _s = cozum.tanimlar[anahtar]
    if tanim_b.tur != "AD":
        return {"ok": False, "hata": f"'{eski}' adı dosyanın adından geliyor; değiştirmek için "
                                     f"'kullan \"…\" olarak {yeni}' yaz."}
    # Aynı yerde aynı adla başka bir tanım varsa karışır.
    # Komutun içindeki ad ile programdaki aynı ad da karışır: skor = 1 programın skor'unu değiştirir.
    if anahtar[0] == "p":
        cakisan = [k for k in cozum.tanimlar if k == ("p", yeni) or k[0] == "y" and k[-1] == yeni]
    elif anahtar[0] == "y":
        cakisan = [k for k in (("y", anahtar[1], yeni), ("p", yeni)) if k in cozum.tanimlar]
    else:
        cakisan = [k for k in ((anahtar[0], anahtar[1], yeni),) if k in cozum.tanimlar]
    if cakisan:
        b = cozum.tanimlar[cakisan[0]][0]
        return {"ok": False, "hata": f"'{yeni}' adı zaten {b.satir}. satırda kullanılıyor."}
    bagsiz = next((b for b in cozum.bagsiz if b.metin == eski), None)
    if bagsiz is not None and anahtar[0] in ("y", "u"):
        return {"ok": False, "hata": f"{bagsiz.satir}. satırdaki '{eski}:' hangi komutun girdisi, emin olamadım. "
                                     "Programın bozulmasın diye hiçbir şeyi değiştirmedim; bu adı elle değiştir."}
    yerler = {}
    for b, k, _t in cozum.refler:
        if _turunu_bul(cozum, k) == anahtar and b.metin == eski:
            yerler[(b.satir, b.sutun)] = b
    if not yerler:
        return {"ok": False, "hata": f"Kodda '{eski}' adı bulunamadı."}
    satirlar = kod.split("\n")
    for (s, c), b in sorted(yerler.items(), reverse=True):
        metin = satirlar[s - 1]
        if metin[c - 1:c - 1 + len(eski)] != eski:
            continue
        satirlar[s - 1] = metin[:c - 1] + yeni + metin[c - 1 + len(eski):]
    return {"ok": True, "kod": "\n".join(satirlar), "sayi": len(yerler)}


# ---------------------------------------------------------------- açıklama
def _girdi_metni(g):
    try:
        from .tyd.agac import metne_dok
    except ImportError:
        from tyd.agac import metne_dok  # type: ignore
    return " ".join(metne_dok(g).split())


def _donus_turu(cozum, f):
    turler = set()

    def gez(d):
        for c in d.cocuklar:
            if not isinstance(c, Dugum) or c.tur in ("Islev", "TurTanim"):
                continue
            if c.tur == "Dondur" and c.deger is not None:
                turler.add(cozum.den.tipler.get(id(c.deger), H))
            gez(c)
    try:
        gez(f.govde)
    except Exception:
        return None
    turler.discard(None)
    if len(turler) == 1:
        return tur_gorunen(cozum, turler.pop())
    return None


def _komut_imzasi(cozum, f, on=""):
    girdiler = ", ".join(_girdi_metni(g) for g in f.girdiler)
    donus = _donus_turu(cozum, f)
    anahtar = "öğe" if f.tur == "OgeTanim" else "komut"
    return f"{anahtar} {on}{f.ad}({girdiler})" + (f" → {donus}" if donus else "")


def _birlestir(*parcalar):
    return " ".join(p for p in parcalar if p)


def _yerlesik_uye_aciklamasi(cozum, tip, uye):
    if tip in YONTEM_ACIKLAMALARI and uye in YONTEM_ACIKLAMALARI[tip]:
        imza, ac = YONTEM_ACIKLAMALARI[tip][uye]
        return {"baslik": f"{tip}.{imza}", "aciklama": ac}
    if tip in YONTEMLER and uye in YONTEMLER[tip]:
        return {"baslik": f"{tip}.{uye}(…)", "aciklama": f"{tip} değerinin komutu."}
    if tip == H:
        for t, tablo in YONTEM_ACIKLAMALARI.items():
            if uye in tablo:
                imza, ac = tablo[uye]
                return {"baslik": f"{t}.{imza}", "aciklama": ac}
        return None
    if tip.startswith("alan:"):
        alan = tip[5:]
        imza = (ALAN.ALANLAR.get(alan) or {}).get("uyeler", {}).get(uye)
        if imza is None:
            return None
        ac = (KITAPLIK_ACIKLAMALARI.get(alan) or {}).get(uye)
        if isinstance(imza, str):                   # değer (matematik.pi): çağrılmaz
            return {"baslik": f"{alan}.{uye}: {tur_gorunen(cozum, imza)}",
                    "aciklama": ac or f"{alan} kitaplığının değeri."}
        donus = tur_gorunen(cozum, imza[2]) if len(imza) > 2 else None
        ac = (KITAPLIK_ACIKLAMALARI.get(alan) or {}).get(uye) or f"{alan} kitaplığının komutu."
        return {"baslik": f"{alan}.{uye}(…)" + (f" → {donus}" if donus and donus != "yok" else ""),
                "aciklama": ac}
    if tip.startswith("köprü#"):
        try:
            _i, k, uy, tur = cozum.den.kopru_cozumle(tip)
        except Exception:
            return None
        u = uy.get(uye)
        if u is None:
            return None
        sahip = tur or k.ad
        if u.cesit == "komut":
            girdiler = ", ".join(g.ad for g in u.girdiler)
            donus = cozum.den.gorunen_tur(u.tur) if u.tur and u.tur != H else None
            return {"baslik": f"komut {sahip}.{u.ad}({girdiler})" + (f" → {donus}" if donus else ""),
                    "aciklama": f"{k.ad} köprüsünün komutu."}
        return {"baslik": f"{sahip}.{u.ad}: {cozum.den.gorunen_tur(u.tur)}",
                "aciklama": f"{k.ad} köprüsünün {u.cesit}i."}
    if tip in ALAN.TURLER and uye in ALAN.TURLER[tip]:
        v = ALAN.TURLER[tip][uye]
        if isinstance(v, str):
            return {"baslik": f"{tip}.{uye}: {v}", "aciklama": f"{tip} değerinin özelliği."}
        return {"baslik": f"{tip}.{uye}(…)", "aciklama": f"{tip} değerinin komutu."}
    return None


def _tanim_aciklamasi(cozum, anahtar, tip=None, uzak=""):
    """Kullanıcının tanımladığı adın açıklaması."""
    b, cesit, d, sahip = cozum.tanimlar[anahtar]
    yer = f" ({b.satir}. satır{uzak})"
    belge = ""
    tip_metni = tur_gorunen(cozum, tip)
    if cesit == "komut":
        olay = OLAY_ACIKLAMALARI.get(d.ad, "") if cozum.den.b.oyun and not uzak else ""
        return {"baslik": _komut_imzasi(cozum, d),
                "aciklama": _birlestir(cozum.belge(d), olay, f"Senin tanımladığın komut{yer}."),
                "satir": b.satir}
    if cesit == "yöntem":
        return {"baslik": _komut_imzasi(cozum, d, f"{sahip.ad}."),
                "aciklama": _birlestir(cozum.belge(d), f"{sahip.ad} türünün komutu{yer}."),
                "satir": b.satir}
    if cesit == "öğe":
        return {"baslik": _komut_imzasi(cozum, d),
                "aciklama": _birlestir(cozum.belge(d), f"Senin tanımladığın ekran öğesi{yer}."),
                "satir": b.satir}
    if cesit == "tür":
        alanlar = ", ".join(_girdi_metni(a) for a in d.alanlar)
        komutlar = ", ".join(f"{k.ad}()" for k in d.komutlar)
        ozet = _birlestir(f"Alanları: {alanlar}." if alanlar else "",
                          f"Komutları: {komutlar}." if komutlar else "")
        return {"baslik": f"tür {d.ad}",
                "aciklama": _birlestir(cozum.belge(d), ozet, f"Senin tanımladığın tür{yer}."),
                "satir": b.satir}
    if cesit == "alan":
        tur = d.tip if d.tip else None
        return {"baslik": f"{sahip.ad}.{d.ad}" + (f": {tur}" if tur else ""),
                "aciklama": _birlestir(cozum.belge(d), f"{sahip.ad} türünün alanı{yer}."),
                "satir": b.satir}
    if cesit == "girdi":
        tur = d.tip or tip_metni
        ne = "öğesinin" if sahip.tur == "OgeTanim" else "komutunun"
        return {"baslik": f"{d.ad}" + (f": {tur}" if tur else ""),
                "aciklama": f"{sahip.ad} {ne} girdisi{yer}.", "satir": b.satir}
    if cesit == "hesapla":
        tip_metni = tip_metni or tur_gorunen(cozum, cozum.den.program.turler.get(d.ad))
        return {"baslik": f"hesapla {d.ad}" + (f": {tip_metni}" if tip_metni else ""),
                "aciklama": _birlestir(cozum.belge(d),
                                       f"Değeri kendiliğinden yeniden hesaplanır{yer}."),
                "satir": b.satir}
    if cesit in ("modül", "köprü"):
        return {"baslik": f"kullan \"{d.dosya}\"" + (f" olarak {d.takma}" if d.takma else ""),
                "aciklama": ("Köprü: başka dildeki bir kitaplık" if cesit == "köprü"
                             else f"Bu dosyanın adları {anahtar[1]}.ad diye kullanılır")
                + f"{yer}.", "satir": b.satir}
    if cesit in ("kitaplık", "python"):
        if cesit == "kitaplık":
            uy = ", ".join((ALAN.ALANLAR.get(d.alan_adi) or {}).get("uyeler", {}))
            return {"baslik": f"kullan {d.alan_adi}" + (f" olarak {d.takma}" if d.takma else ""),
                    "aciklama": f"Hazır kitaplık{yer}. Komutları: {uy}.", "satir": b.satir}
        return {"baslik": f"kullan python \"{d.python}\"", "aciklama": f"Python modülü{yer}.",
                "satir": b.satir}
    if cesit == "stil":
        return {"baslik": f"stil {d.ad}", "aciklama": f"Senin tanımladığın stil{yer}.",
                "satir": b.satir}
    # değer / sabit
    if tip_metni is None:
        if anahtar[0] == "p":
            tip_metni = tur_gorunen(cozum, cozum.den.program.turler.get(anahtar[1]))
        if tip_metni is None and isinstance(d, Dugum) and d.tur == "Atama":
            tip_metni = tur_gorunen(cozum, cozum.den.tipler.get(id(d.hedef)))
    belge = cozum.belge(d) if isinstance(d, Dugum) and d.tur == "Atama" else ""
    ad = anahtar[-1]
    if cesit == "sabit":
        return {"baslik": f"sabit {ad}" + (f": {tip_metni}" if tip_metni else ""),
                "aciklama": _birlestir(belge, f"Değeri değişmeyen ad{yer}."), "satir": b.satir}
    if anahtar[0] == "y":
        ne = {"Islev": "komutunun", "OgeTanim": "öğesinin", "Test": "testinin",
              "Pencere": "penceresinin"}.get(sahip.tur if sahip else "", "")
        sahip_adi = getattr(sahip, "ad", None) if sahip is not None and sahip.tur != "Pencere" else None
        yerel = f"{sahip_adi} {ne} içindeki değer" if sahip_adi and ne else "Yerel değer"
        if sahip is not None and sahip.tur == "Test":
            yerel = "Testin içindeki değer"
        return {"baslik": f"{ad}" + (f": {tip_metni}" if tip_metni else ""),
                "aciklama": _birlestir(belge, f"{yerel}{yer}."), "satir": b.satir}
    return {"baslik": f"{ad}" + (f": {tip_metni}" if tip_metni else ""),
            "aciklama": _birlestir(belge, f"Senin tanımladığın değer (ilk: {b.satir}. satır{uzak})."),
            "satir": b.satir}


def _hazir_ad_aciklamasi(ad):
    if ad in YERLESIK_ACIKLAMALARI:
        imza, ac = YERLESIK_ACIKLAMALARI[ad]
        return {"ok": True, "baslik": imza, "aciklama": ac + " (TYD'nin yerleşik komutu)"}
    if ad in ANAHTAR_ACIKLAMALARI:
        return {"ok": True, "baslik": ad, "aciklama": ANAHTAR_ACIKLAMALARI[ad]}
    if ad in ZAMANLAYICI_ACIKLAMALARI:
        imza, ac = ZAMANLAYICI_ACIKLAMALARI[ad]
        return {"ok": True, "baslik": imza, "aciklama": ac}
    if ad in TUR_ACIKLAMALARI:
        return {"ok": True, "baslik": ad, "aciklama": TUR_ACIKLAMALARI[ad]}
    if ad in AS.OGELER:
        return {"ok": True, "baslik": ad, "aciklama": OGE_ACIKLAMALARI[ad]}
    if ad in AS.OLAYLAR:
        return {"ok": True, "baslik": ad, "aciklama": "Ekran öğesinin olayı: o olunca altındaki "
                                                    "satırlar çalışır."}
    if ad in ALAN.ALANLAR:
        uy = ", ".join(ALAN.ALANLAR[ad].get("uyeler", {}))
        return {"ok": True, "baslik": f"kullan {ad}",
                "aciklama": f"Hazır kitaplık. Komutları: {uy}."}
    if ad in AYAR_ACIKLAMALARI:
        return {"ok": True, "baslik": ad, "aciklama": AYAR_ACIKLAMALARI[ad] + " (öğe ayarı)"}
    return None


def kelime_aciklamasi(kelime, kod="", satir=None, sutun=None, dosya=None):
    kelime = (kelime or "").strip()
    bos = {"ok": True, "baslik": None}
    if not kelime or not ad_gecerli_mi(kelime):
        return bos
    satir, sutun = _int(satir), _int(sutun)
    try:
        cozum = _coz(kod, dosya)
    except Exception:
        return _hazir_ad_aciklamasi(kelime) or bos
    r = None
    if satir is not None and sutun is not None:
        b = cozum.konumdaki_belirtec(satir, sutun)
        if b is None:
            return bos                          # not ya da boşluk
        if b.tur == "ANAHTAR":
            return _hazir_ad_aciklamasi(b.deger) or bos
        if b.tur == "YAZI":
            r = cozum.konumdaki(satir, sutun)   # {ad} yazının içinde
            if r is None:
                return bos
        else:
            r = _konum_anahtari(cozum, kelime, satir, sutun)
    anahtar, tip = (r[1], r[2]) if r else (cozum.ada_gore(kelime), None)
    try:
        if anahtar in cozum.tanimlar:
            return dict(ok=True, **_tanim_aciklamasi(cozum, anahtar, tip))
        if anahtar[0] == "bu":
            return {"ok": True, "baslik": f"bu: {anahtar[1]}",
                    "aciklama": f"{anahtar[1]} türünün komutunda nesnenin kendisi."}
        if anahtar[0] == "hata":
            return {"ok": True, "baslik": "hata: yazı",
                    "aciklama": "\"dene\" bloğunda çıkan hatanın iletisi."}
        if anahtar[0] == "m":
            yol = _modul_yolu(cozum, anahtar[1])
            mc = _modul_cozumu(yol) if yol else None
            if mc is not None and ("p", anahtar[2]) in mc.tanimlar:
                return dict(ok=True, **_tanim_aciklamasi(
                    mc, ("p", anahtar[2]), None, f", {os.path.basename(yol)}"))
            return bos
        if anahtar[0] == "ö":
            a = _yerlesik_uye_aciklamasi(cozum, anahtar[1] or H, anahtar[2])
            return dict(ok=True, **a) if a else bos
    except Exception:
        pass
    return _hazir_ad_aciklamasi(kelime) or bos
