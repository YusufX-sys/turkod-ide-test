# TYD Arayüz Alanı (4. alt proje, ilk dilim): Tasarım

Tarih: 2026-12-03. Dayanak: temel tasarım §8.2–8.4, §9 ve §14 madde 4.

## Hedef

TYD ile tek dosyada, modern görünümlü ve durumu ekrana yansıyan bir masaüstü
penceresi yazılabilsin. Bu dilim 4.0 için gereken çekirdeği kurar; canlı önizleme
paneli, görsel tasarımcı, hareket (`canlandır`), kendi öğen (`öğe`) ve web/telefon
paketleme sonraki dilimlerdedir.

## Örnek

```
tema canlı ile vurgu mor

stil başlık:
    boyut 28
    kalın

puan = 0
ad = ""

pencere "Sayaç" ile genişlik 420, yükseklik 560:
    yazı "Merhaba " + ad ile stil başlık
    giriş ad ile ipucu "Adınız"
    kutu:
        yazı "Puan: " + puan
        satır ile boşluk 12:
            düğme "Artır":
                tıklanınca:
                    puan = puan + 1
            düğme "Sıfırla" ile arka kırmızı:
                tıklanınca:
                    puan = 0
    eğer puan >= 5:
        yazı "Harika!" ile renk sarı
```

## Kurallar

- Yeni anahtar sözcükler: `pencere`, `stil`, `tema`. Öğe adları (`yazı`, `düğme`,
  `giriş`, `onay`, `resim`, `sütun`, `satır`, `kutu`), ayar adları ve olay adları
  (`tıklanınca`, `değişince`, `gönderilince`) yalnızca ekran bloğunda anlam taşır;
  başka yerde ad olarak kullanılabilir (`tıklanınca` ileride ayrılmış olarak kalır).
- Öğe satırı: `öğe [değer] [ile ayar, ayar ...] [:]`. Ayar `ad değer` ya da yalnızca
  `ad` (açık/kapalı ayarı: `kalın`, `genişle`, `gizli`). Renk, hizalama ve stil adları
  çıplak yazılır (`renk kırmızı`, `hizala orta`, `stil başlık`); başka değerler ifadedir.
- Ekran bloğunda yalnızca öğeler, `eğer` ve döngüler (koşullu ve tekrarlı öğeler) ve
  olay blokları olur. Değer değiştirmek yalnızca olay bloğunda yapılır.
- `giriş ad` ve `onay kabul` iki yönlü bağdır: yazılan / işaretlenen, program değerine
  yazılır. Bağlanan ad önceden tanımlı bir program değeri olmalıdır.
- Program değerleri durumdur: her olaydan sonra ekran yeniden hesaplanır; değişen
  yerler güncellenir (aynı yerdeki aynı türden öğe korunur, yazı kutusu odağını
  kaybetmez). `hesapla` değerleri de ekranda kendiliğinden güncellenir.
- Programda tek `pencere` olur. Önce programın en dış kodu çalışır, sonra pencere açılır.
- Stil: `stil ad:` altında ayar satırları; `stil başka` satırıyla tek stilden kalıtım.
  Öğenin kendi ayarı stili ezer.
- Tema: `tema canlı` (varsayılan: renk geçişli arka plan, buzlu cam kutular, yuvarlak
  düğmeler) ya da `tema rahat` (rahat okunur: büyük yazı, yüksek karşıtlık, geniş
  dokunma alanı, bulanıklık yok). `rahat` ayarı her temanın üstüne kip olarak eklenir
  (`tema canlı ile rahat`). Tema ayarları: `vurgu`, `köşe`, `koyu`, `rahat`.
- Motor kapısı bu dilimde yoktur.

## Uygulama

- Çözümleyici: `Pencere`, `Stil`, `Tema`, `Oge`, `Ayar`, `Olay`, ekran içi `Eger`/
  `Her`/`Tekrar` düğümleri.
- Sözlük: `tyd/arayuz_sozluk.py` (öğeler, ayarlar ve türleri, olaylar, renkler); denetçi
  ve çalışma katmanı aynı tabloyu kullanır.
- Denetim kodları 05xx: bilinmeyen öğe/ayar/olay/renk/stil, ekran bloğunda deyim,
  bağın tanımsız olması, ikinci pencere.
### Hedef: doğrudan Flutter (2026-12-03 kararı)

Proje sahibinin kararı: arayüz en hızlı çalışsın diye Python/Flet ara katmanı
kullanılmaz, doğrudan Flutter kullanılır (temel tasarım §9'daki "önce Flet" satırının
yerini alır). İki yol birlikte:

- **Yazarken ve çalıştırırken: TYD oynatıcı** (`tyd_oynatici/`, Flutter masaüstü
  uygulaması). IDE ile birlikte hazır derlenmiş gelir; kullanıcı Flutter kurmaz, pencere
  anında açılır. Program `tyd/ara_temsil.py` ile JSON ara temsile (`program.tydj`)
  çevrilir; oynatıcıdaki Dart yorumlayıcısı (`lib/yorumlayici.dart`) mantığı, `lib/ekran.dart`
  ekranı çalıştırır. Ekran her olaydan sonra yeniden hesaplanır; eşlemeyi Flutter yapar.
- **EXE'ye Dönüştür'de: Dart'a derleme** (sonraki dilim). Program Dart koduna çevrilir ve
  Flutter SDK varsa yerel olarak derlenir.

Ayrıntılar:
- IDE, `pencere` içeren programı oynatıcıyla çalıştırır (`tyd_dili.hazirla`); oluşan
  Python dosyası yalnızca oynatıcıyı başlatıp çıktısını borudan IDE terminaline aktarır.
  Penceresiz programlar Python hedefinde çalışmayı sürdürür.
- Oynatıcının yeri: `platform_katmani.tyd_oynatici_yolu()` (ortam değişkeni
  `TYD_OYNATICI`, paketli uygulamada backend yanındaki `tyd_oynatici/`, geliştirmede
  `tyd_oynatici/build/...`). Başlık ve boyut düz değerse yerel pencere koduna argümanla
  verilir (`--baslik=`, `--genislik=`, `--yukseklik=`; Windows, Linux, macOS).
- Eşlik: `tests/tyd/test_ara_temsil.py` örnek programların ara temsilini ve Python
  çıktısını `tyd_oynatici/test/ornekler.json`'a yazar; `yorumlayici_test.dart` aynı
  çıktıyı ister.
- Olaydaki hata pencereyi kapatmaz; `Hata (N. satır): ...` olarak hata çıktısına yazılır.
- Bu dilimde yok: pencereli programda `kullan` (TYD0516) ve `girdi`, hata ayıklayıcı,
  canlı önizleme paneli, oynatıcının kurulum paketine eklenmesi.

### EXE'ye Dönüştür (Dart'a derleme, 2026-12-03)

- `turkod exe_yap program.tyd` (IDE'deki panel de bunu kullanır) `tyd_exe.tyd_exe_yap`'a gider.
- `tyd/dart_uretici.py` denetlenmiş ağaçtan tek bir `main.dart` üretir: program değerleri
  Dart değişkenleri, komutlar Dart işlevleri, `hesapla` getter, stiller harita işlevleri,
  olaylar kapanışlardır. Değer anlamı oynatıcının `yorumlayici.dart`'ındaki üst düzey
  `tyd...` işlevlerinden gelir; ekranı oynatıcının çizicisi (`cizici.dart`) çizer
  (`EkranKaynagi` arayüzü: yorumlayıcı da derlenmiş kod da sanal öğe verir).
- Pencereli: proje `veri_klasoru()/tyd_derleme/<dosya kimliği>` altında kurulur (sonraki
  derlemeler hızlı), başlık/boyut/simge yerel pencere koduna yazılır, `flutter build
  <sistem> --release` çıktısı `<ad>/` klasörüne (macOS: `<ad>.app`) konur; düz yollu
  resimler yanına kopyalanır.
- Penceresiz: `dart compile exe` ile tek dosya (Windows'ta konsol UTF-8'e çevrilir).
- Flutter SDK yoksa pencereli program oynatıcıyla paketlenir (oynatıcı yanındaki
  `program.tydj`'yi açar; başlık ve boyut bu durumda varsayılandır); penceresiz için SDK şarttır.
- Ölçülen (Windows): penceresiz 7 sn / 6 MB; pencereli ilk derleme 94 sn / 26.7 MB.
- Yok: `kullan` ile çok dosyalı TYD programı, Linux/macOS'ta deneme.

### Canlı önizleme (2026-12-03)

- `.tyd` sekmesinde editörün sağında panel (`turkod_flutter/lib/tyd_onizleme.dart`);
  Görünüm → TYD Canlı Önizleme ile açılır/kapanır, genişliği sürüklenir, düzenle kaydedilir.
- IDE, `tyd_oynatici`'yı yerel paket olarak kullanır: önizleme oynatıcının yorumlayıcısı ve
  çizicisiyle IDE'nin içinde çalışır (gerçek programla aynı görünüm, tıklanabilir).
- Kod değişince 350 ms sonra arka uca `tyd_onizleme` (ara temsil + hatalar) sorulur. Hata
  varsa şeritte ilk hata gösterilir, önizleme son doğru hâlde kalır.
- Durum koruma: program baştan çalışır; başlangıç değeri değişmeyen program değerleri
  önizlemedeki değerlerini korur. "Baştan başlat" her şeyi sıfırlar.
- Güvenlik: her çalıştırma / olay / çizim en çok 200 000 adım (`tydAdimSiniri`); bitmeyen
  döngü IDE'yi dondurmaz, Türkçe iletiyle durur. `girdi` önizlemede kullanılamaz.
- `yazdır` çıktısı panelin altında; penceresiz programda panel yalnızca çıktıyı gösterir.

### Sunucu kipi: pencere + Python (2026-12-03)

- Pencereli program `kullan` (TYD/TürKod dosyası), `kullan yapay_zekâ` ya da Python kapısı
  içeriyorsa mantık Python'da çalışır; TYD oynatıcı `--sunucu` ile açılır ve yalnızca çizer.
- Python üretici pencereyi `_tyd_ekran(_e, _p=lambda: (başlık, ayarlar))` işlevine çevirir;
  öğeler `with _e.oge(...)` blokları, olaylar iç işlevlerdir (döngü değişkenleri varsayılan
  girdiyle yakalanır, program değerleri `global`). Satır numaraları korunur.
- `calisma._tyd_arayuz_baslat` her olaydan sonra ekranı yeniden kurar ve satır satır JSON
  gönderir (`{"tema", "pencere", "ogeler"}`); oynatıcı `{"olay": kimlik, "ad"}` ve
  `{"bag": kimlik, "deger"}` bildirir. Olaydaki hata pencereyi kapatmaz (satırıyla yazılır);
  pencere kapanınca program biter. `girdi` IDE terminalinden okur.
- Odaktaki yazı kutusu dışarıdan gelen değerle ezilmez (gecikmeli yanıtta yazılan kaybolmaz).
- Önizleme bu programları çalıştırmaz (bilgi iletisi); EXE'ye dönüştürme henüz yok.

### Kendi öğen ve hareket (2026-12-03)

- `öğe Ad(girdiler):` üst düzeyde bir ekran bloğu tanımlar (`öğe` artık anahtar sözcük).
  Ekranda `Ad(arg, ad: değer)` diye çağrılır; `:` ile alt öğe verilirse tanımdaki
  `içerik` satırının yerine konur (çağıranın ortamında çizilir).
- Denetim: bilinmeyen öğe TYD0502 (öneriyle), girdi sayısı TYD0303/0312, tanım dışında
  `içerik` TYD0519, ekranda komut çağrısı TYD0520, iç blokta tanım TYD0509.
- Hedefler: ara temsil `öğe_tanım` / `öğe_çağrı` / `içerik` (oynatıcıda yeni `Ortam` +
  `_Yuva`); Python `_tyd_oge_Ad(_e, ..., _icerik=())` ve `_e.icerikli(...)`; Dart
  `List<SanalOge> o_Ad(icerik, ...)`, isteğe bağlı girdiler `tydYok` ile.
- Hareket: her öğede `canlandır [süre ms]` (yalnızca `canlandır` = 300 ms), `saydamlık`
  (0-1), `ölçek`. Çizici AnimatedSwitcher/Scale/Opacity/Size ve kutuda AnimatedContainer
  kullanır; rahat okunur temada süre 0'dır.
