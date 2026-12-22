# TYD dilini geliştirme ve kitabı üçe bölme: Tasarım

Tarih: 2026-12-10
Durum: Kullanıcı "sen seç, başla; çok kapsamlı olsun" dedi. Bu belgedeki kararlar
inşa edenindir; kullanıcı okuyup düzeltebilir.

## 1. Amaç

TYD'nin çekirdeği bugün küçük:
- değer verme, `hesapla`;
- `eğer`, `kez tekrarla`, `içindeki her ... için`, `iken`;
- `komut` / `ver`, `kullan`;
- listeler, ekran öğeleri.

Gerçek programlar için gereken parçalar eksik:
- kendi veri türleri;
- anahtar-değer verisi;
- hata yakalama;
- yazı içinde değer;
- test.

Bu iş dili "kolay başla, profesyonel düzeye çık" hedefine taşır.

### Kullanıcının koşulu (her kararın ölçütü)

> Satır satır okunduğunda tek okuyuşta anlaşılsın. Türkçe kelimelerle cümle kurmayalım:
> kelimeler çorba olmasın.

Bundan çıkan kurallar:
- Her yapının tek ve kısa bir yazılışı vardır.
- Bir satır en çok bir yeni kavram taşır.
- Anahtar kelime az olur; ekli, uzun Türkçe kalıplar yazılmaz. Örneğin `... değerine göre seçilirse` gibi bir kalıp yoktur.
- Yeni kelimeler mümkünse **bağlama bağlı** olur: yalnızca satır başında ve belirli bir işaretle birlikte anahtar kelimedir. Kullanıcının `tür`, `dene`, `test` adlı değerleri bozulmaz.
- Nesnenin kendi alanları her zaman `bu.` ile yazılır. Okuyan, adın nereden geldiğini satıra bakarak anlar.

## 2. Hedefler ve hedef olmayanlar

**Hedefler**
- Her yeni özellik beş hedefte aynı anlamla çalışır:
  - Python (çalıştır, Python EXE);
  - Dart EXE;
  - oynatıcı (canlı önizleme, pencereli program, web);
  - npm dışa aktarma;
  - Godot oyunu.
- Bir hedefte imkânsızsa derleme sırasında Türkçe ve açık bir ileti verilir. Hiçbir özellik sessizce bozulmaz.
- Yanlışlar program çalışmadan bulunur. Bunlar:
  - bilinmeyen alan;
  - eksik ya da fazla girdi;
  - yanlış tür;
  - yazı içindeki `{ad}`'da bilinmeyen ad.
- IDE desteği:
  - renklendirme;
  - tamamlama (`bu.`'dan sonra alanlar);
  - biçimlendirici;
  - Kodi'nin bilgisi;
  - öğrenme kipine yeni görevler.
- Kitap ve sürüm notları güncellenir.

**Hedef olmayanlar**
- Kalıtım (bir türün başka türden türemesi). İlk sürümde yok; ileride eklenebilir.
- Köşeli/süslü parantezli liste ve sözlük yazımı (dilin ilkesi).
- Eşzamansız (async) TYD kodu: yorumlayıcı eşzamanlı çalışır.

## 3. Fazlar

### Faz 1: Veri ve hata (önce bu)

**1a. Yazı içinde değer**

```
yazdır "Merhaba {ad}, {puan + 5} puanın var"
yazı "Skor: {skor}"                     -- pencerede de: skor değişince güncellenir
yazdır "Süslü parantez yazmak için {{ ve }}"
```

- Ayraçlar yalnızca yazının içindedir; dilin "süslü parantez yok" ilkesi bozulmaz.
- İçerideki ifade denetlenir: yanlış ad yazılırsa satırı ve sütunu gösterilir.
- Değer, `yazdır`daki gibi yazıya döner: sayılar `.0`suz, `doğru`/`yanlış`, `liste(...)`.
- Ağaçta `Bicimli` düğümü olur. Her hedef kendi `yaziya` işleviyle birleştirir.

**1b. Sözlük**

```
puanlar = sözlük("Ece": 90, "Ali": 75)
puanlar.koy("Can", 60)
yazdır puanlar.al("Ece")                -- 90
yazdır puanlar.al("Zeynep", 0)          -- yoksa 0
eğer puanlar.içerir("Ali"):
    puanlar.çıkar("Ali")
puanlar içindeki her ad için:
    yazdır "{ad}: {puanlar.al(ad)}"
yazdır uzunluk(puanlar), puanlar.anahtarlar(), puanlar.değerler()
```

- `sözlük(...)` içinde `anahtar: değer` çiftleri vardır; anahtar bir yazı ya da sayıdır.
- Sıra korunur.
- Olmayan anahtar için hata iletisi: `Sözlükte "Zeynep" yok.`
- Yazıya dönüşü: `sözlük("Ece": 90, "Ali": 75)`.
- `sözlük` türü köprülerde de kullanılabilir (Python `dict`, JS nesne, Dart `Map`).

**1c. Kendi türler**

```
tür Öğrenci:
    ad: yazı
    puan: sayı = 0

    komut geçti_mi():
        ver bu.puan >= 50

    komut puan_ekle(kaç: sayı):
        bu.puan = bu.puan + kaç

ece = Öğrenci("Ece", 90)
ali = Öğrenci(ad: "Ali")
ali.puan_ekle(40)
yazdır ece.geçti_mi(), ali.puan            -- doğru 40
yazdır ece                                -- Öğrenci(ad: "Ece", puan: 90)
```

Yazım:
- `tür Ad:` satır başında, ardından büyük harfle başlayan bir ad ve `:` gelirse tür tanımıdır.
- Alan satırları `ad: tür` ya da `ad: tür = varsayılan` biçimindedir. Türü yazmak zorunludur; bu bir sözleşmedir.
- Komutlar türün içinde yazılır; nesneye `bu` ile ulaşılır. `bu` yalnızca türün komutlarında anlamlıdır, başka yerde bir addır.

Kurma ve kullanma:
- Kurmak için tür adı komut gibi çağrılır. Girdiler sırayla ya da adıyla verilebilir.
- Varsayılanı olmayan alan verilmezse derleme hatası çıkar.
- `nesne.alan = değer` ile alan değiştirilir.
- Olmayan alana yazmak derleme hatasıdır. Öneri verilir: `"puann" mı? "puan" mı demek istediniz?`.
- Alanın türü denetlenir.
- Tür adı komut girdisinde tür olarak yazılabilir: `komut göster(ö: Öğrenci):`.

Anlam:
- İki nesne, alanları eşitse eşittir.
- Nesne listede ve sözlükte değer olarak durur.

Hedeflerdeki karşılığı:
- Python'da `_TydTur` tabanlı bir sınıf olur.
- Dart, JS ve GDScript'te çalışma kitaplığındaki ortak bir "tür tanımı + kayıt" yapısı kullanılır.
- Oynatıcıda yorumlayıcı aynı yapıyı kurar.

**1d. Hata yakalama**

```
dene:
    yaş = sayıya(girdi("Yaşın kaç? "))
olmazsa:
    yazdır "Bir sayı yazmalıydın: {hata}"

komut böl(a, b):
    eğer b = 0:
        hata_ver("Sıfıra bölünemez, başka bir sayı seç.")
    ver a / b
```

- `dene:` satır başında `:` ile anahtar kelimedir.
- `olmazsa:` her zaman anahtar kelimedir. Zaten ayrılmıştı.
- `olmazsa` bloğunda `hata` adı, olan yanlışın Türkçe iletisini taşır. Bu iletide satır numarası yoktur.
- `hata_ver(yazı)` yerleşik komuttur. Programı durdurur ya da en yakın `olmazsa`ya gider.
- `dur`, `sonraki` ve `ver` `dene`nin içinden de çalışır; yakalanmazlar.
- **Godot oyununda** GDScript'in istisnası yok, ama `dene` / `olmazsa` oyunda da çalışır (2026-12-16): üretilen kod her adımdan sonra bekleyen bir yanlış olup olmadığına bakar (`tyd.gd`, `bekleyen`). Yakalanmayan `hata_ver` oyunu Türkçe iletiyle durdurur.

### Faz 2: Daha az kodla daha çok iş

- **Sabit değer:** `sabit EN_YÜKSEK = 100`. Değiştirilirse derleme hatası verilir. Ekranda kullanılınca güncelleme gerektirmez.
- **Komutu değer olarak verme**, liste yöntemleri:
  - `notlar.süz(geçti_mi)` (komut `doğru` verenleri tutar);
  - `notlar.dönüştür(iki_katı)`;
  - `notlar.sırala(göre: puan_al)`;
  - `notlar.bul(geçti_mi)` (ilk uyan, yoksa `yok`).
- **Liste ve yazı yöntemleri:**
  - liste: `parça(baş, son)` (1'den sayılır, uçlar dahil), `ilk()`, `son()`, `sıra(x)`, `birleştir(ayraç)`, `ekle_başa(x)`, `boş_mu()`;
  - yazı: `başlıyor_mu(x)`, `bitiyor_mu(x)`, `parça(baş, son)`, `tekrar(n)`, `uzunluk`, `harfler()`.
- **Adımlı sayma:** `aralık(10, 1, adım: -1)`.
- **Birden çok değerle karşılaştırma:** `eğer renk içinde liste("kırmızı", "mavi"):` yazılmaz (çorba). Bunun yerine `liste(...).içerir(renk)` kullanılır. Yeni yazım eklenmez; ilke gereği bilinçli olarak yok.

### Faz 3: Büyük programlar

- **Test blokları:**

```
test "geçme notu":
    doğrula Öğrenci("Ece", 90).geçti_mi()
    doğrula Öğrenci("Ali", 10).geçti_mi() = yanlış
```

  - `test "ad":` satır başında `test` + yazı + `:` gelirse test bloğudur.
  - `doğrula <koşul>` yalnızca test bloğunda anahtar kelimedir.
  - Program çalışınca testler çalışmaz. `turkod test dosya.tyd` ile ve IDE'deki "Testleri Çalıştır" ile çalışır.
  - Çıktı: `✓ geçme notu`. Başarısız olursa satırı ve iki değeri söylenir: `Beklenen: yanlış, bulunan: doğru`.
- **Liste ve sözlük öğe türleri** (isteğe bağlı): girdide `liste(sayı)`, `sözlük(yazı, sayı)`. Yanlış öğe eklenirse derleme hatası verilir.
- **Kitaplıkta gizli adlar:** `_` ile başlayan komut ve değerler `kullan` ile dışarı açılmaz.

### Faz 4: Kitap üçe bölünür

Bugün tek PDF var: 166 sayfa, 22 bölüm. Üç kitap ve bir tam kitap olur:

| Kitap | İçerik | Dosya |
|---|---|---|
| 1. TürKod'a Giriş | Bölüm 1-4 (bilgisayar, programlama dili, kurulum, IDE haritası), Bölüm 20 (Büyükler için not), Bölüm 21 (IDE tam kılavuzu) | `TurKod_Giris_ve_IDE.pdf` |
| 2. TürKod Dili | Bölüm 5-19 (yazdır'dan bilmecelere, Kodi'nin sözlüğü) | `TurKod_Dili.pdf` |
| 3. TYD: Türkçe Yazılım Dili | Bölüm 22, yeni özelliklerle büyütülmüş (türler, sözlük, dene, testler, yeni Mini Görevler) | `TYD_Turkce_Yazilim_Dili.pdf` |
| Tam kitap | Üçü bir arada (bugünkü dosya adı korunur) | `TurKod_ile_Kodlama_Macerasi.pdf` |

Nasıl yapılır:
- Asıl kaynak tam kitap olarak kalır. Bugünkü araçlar (`kilavuz_ekle.py` ...) onunla çalışmaya devam eder.
- Yeni `tools/kitap/kitaplari_bol.py`, tam kitaptan üç kitabı üretir. Her kitabın kendi kapağı, kendi İçindekiler'i, 1'den başlayan sayfa numaraları ve kendi sertifikası olur.
- Tam kitap "Kitap 1 / 2 / 3" ayraç sayfalarıyla düzenlenir. Bölüm sırası kitaplara göre yeniden dizilir: Giriş → TürKod Dili → TYD. Bölüm numaraları kitap içinde yeniden verilmez: "BÖLÜM 21" hapı tam kitapla tutarlı kalır, böylece Kodi'nin ve öğrenme kipinin bağları tek tabloyla eşlenir. (İnşa edenin kararı. Kullanıcı her kitapta 1'den başlayan bölüm numarası isterse ikinci adımda yapılır.)

Programdaki karşılığı:
- **Öğren menüsü:** "TürKod'a Giriş", "TürKod Dili", "TYD" ve "Tam kitap (hepsi bir arada)".
- **Notlar (kalem/yazı)** kitap başına ayrı saklanır. Tam kitaptaki eski notlar tam kitapta kalır.
- **Öğrenme kipinin "Kitapta oku"su** TYD kitabının ilgili sayfasını açar. Kodi'nin sayfa bağları da doğru kitabı ve sayfayı açar (`kodi_bilgisi_uret.py` kitap + sayfa üretir).
- Kurulum, Linux/macOS paketleri ve güncelleme dört PDF'i taşır.

### Faz 5: Kitap içeriği ve kapanış

- TYD kitabına yeni sayfalar eklenir; her yeni özellik için çocuk diliyle bir sayfa, örnek, terminal çıktısı ve Mini Görev:
  - "Kendi türün";
  - "Sözlük: isim etiketli kutular";
  - "Hata olunca ne yapalım? dene / olmazsa";
  - "Yazının içine değer koy";
  - "Komutu komuta ver";
  - "Testlerle güvende ol".
- Öğrenme kipine 5-6 yeni görev eklenir.
- Sürüm notları güncellenir; tam liste sohbete yazılmaz.
- Her fazın sonunda yerel testler, test deposuna gönderme ve CI çalıştırılır.

## 4. Hedef yetenek tablosu

| Özellik | Python | Dart EXE | Oynatıcı / web | npm | Oyun |
|---|---|---|---|---|---|
| Yazı içinde değer | ✓ | ✓ | ✓ | ✓ | ✓ |
| Sözlük | ✓ | ✓ | ✓ | ✓ | ✓ |
| Kendi türler | ✓ | ✓ | ✓ | ✓ | ✓ |
| dene / olmazsa | ✓ | ✓ | ✓ | ✓ | derleme iletisi |
| hata_ver | ✓ | ✓ | ✓ | ✓ | oyunu durdurur |
| sabit, liste yöntemleri | ✓ | ✓ | ✓ | ✓ | ✓ |
| test blokları | ✓ (`turkod test`) | — (EXE'ye girmez) | — | — | — |

## 5. Sınama

- Her özellik için `tests/tyd/` altında ayrı bir dosya: çözümleme, denetim (teşhis kodları) ve çalışma.
- Aynı program dört hedefte (Python, Dart yorumlayıcısı, derlenmiş Dart, JS) çalıştırılıp çıktılar karşılaştırılır. Dart yoksa o hedef atlanır.
- GDScript'te üretilen kodun sözdizimi Godot varsa denetlenir.
- `tools/kitap/tyd_icerik.py` kitaptaki örnekleri çalıştırıp çıktıyı karşılaştırır.

## 6. İnşa edenin kararları (kullanıcının denetimine)

1. `tür`, `dene`, `test` bağlama bağlı kelimelerdir. Bu yüzden eski programlarda bu adlarla tanımlanmış değerler bozulmaz.
2. Nesnenin alanına türün içinde de `bu.` ile ulaşılır; çıplak ad kullanılmaz. Okunurluk için böyle.
3. Kalıtım yok.
4. Oyunda `dene` başta yoktu (GDScript sınırı); 2026-12-16 turunda eklendi.
5. Tam kitap ayraç sayfalarıyla korunur, bölüm numaraları değişmez.
6. Yazıda `{` yazmak için `{{` gerekir. Eski programlarda `{` içeren yazılar artık değer gibi okunur; denetçi bunu bilinmeyen ad olarak gösterir ve `{{` önerir.
