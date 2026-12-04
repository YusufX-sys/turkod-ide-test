# TYD (Türkçe Yazılım Dili): Temel Tasarım

Tarih: 2026-11-30
Durum: Taslak (onay bekliyor)
Kapsam: Dilin kimliği, ilkeleri, mimarisi ve alt projelerin sırası. Her alt proje
kendi tasarım belgesiyle ayrıca ayrıntılandırılır.

---

## 1. Amaç ve neden

TürKod bugün tek bir dil sunar: **TürKod dili** (`.trpy`), Python'un kelime kelime
Türkçeleştirilmiş hâli. Sözlük (`turkod_ide/TurKod_Sozluk.txt`) ve regex tabanlı çevirici
(`turkod_ide/converter.py`) kodu satır satır Python'a çevirir. Bu yaklaşımın sınırları
proje incelemesinde açıkça görüldü:

- Dilin kendi dilbilgisi yoktur; Python'un yapısı Türkçe kelimelerle yazılır.
- Kütüphaneler mekanik çevrilir: `tk.düğme(pencere, gid_metin=..., komut=...).paketle()`,
  `küme` (= `set`), `başlık_yap`, aynı şeyin birden çok adı. Yeni başlayana Python'un
  ayrıntıları (pack/grid, mainloop, geri çağırma) görünür.
- Kitapta ve sitede pencereli program yapmayı öğreten bölüm yoktur.

**TYD**, TürKod IDE'nin içinde TürKod diliyle yan yana duran, sıfırdan tasarlanmış ikinci
dildir. Çeviri dili değildir: kendi dilbilgisi, kendi çözümleyicisi, kendi denetimi vardır.
İki dil aynı IDE'de birlikte kullanılır ve birbirinin dosyalarını içe aktarabilir.

Ürünün ve projenin genel adı **TürKod** olarak kalır. IDE'de iki dil bulunur:

| Dil | Uzantı | Nedir |
|---|---|---|
| TürKod dili | `.trpy` | Python'un Türkçe hâli (bugünkü) |
| TYD — Türkçe Yazılım Dili | `.tyd` | Sıfırdan tasarlanan, genel amaçlı, uzmanlık alanları olan dil |

`.tyd` uzantısını kullanan bilinen yaygın bir program yoktur (2026-11-30 araştırması).

## 2. Kimin için

Modern, güzel ve sağlam programlar yapmak isteyen ama kodlamanın zor olduğunu düşünen
herkes: **çocuklar, yetişkinler ve yaşlılar**. TürKod'un bugünkü kitabı 7 yaş ve üstüne
yazılmıştır; TYD bu kitleyi korur ve yetişkinlerle yaşlıları açıkça kapsar.

Sonuç olarak:
- Başlaması çok kolay, derinliği olan bir dil ("alçak taban, yüksek tavan, geniş duvarlar").
- Hata iletileri her yaşa saygılı, sıcak ve açık (çocuksu değil, resmî değil).
- Dilin ürettiği programlar da herkese uygun: okunaklı yazı, renk karşıtlığı, büyütülebilir
  yazı, klavyeyle kullanım.

## 3. Hedefler, hedef olmayanlar, kaçınılacaklar

### Hedefler
1. **Kontrollü** (üç anlamıyla birlikte):
   - (A) Hatalar program çalışmadan yakalanır.
   - (B) Görünüm ve davranış sınırsız ayarlanabilir; yazar tam olarak istediğini elde eder.
   - (C) Ekran durumun aynasıdır; durum değişince ekran kendiliğinden ve tahmin edilebilir
     biçimde güncellenir.
2. **Uzmanlık alanları:** arayüz, yapay zekâ, 2D oyun, 3D oyun.
3. **Orta düzey standart kitaplık:** diğer günlük işler (dosya, veri, internet, tarih,
   otomasyon...).
4. **Her dile bağlantı:** "arka uç + arayüz" düzeni; arka uç Python, C, C#, Go, JavaScript...
   hangi dilde olursa olsun.
5. **Programlar her yerde çalışır:** Windows, Linux, macOS, web, telefon (alanın izin verdiği
   ölçüde; bkz. §9).
6. **Modern ve güzel varsayılan görünüm:** hiçbir ayar yazmadan.
7. **En sağlam yol, yazarak çalışmak ve canlı önizleme**; görsel tasarımcı ayarlardan açılan ek.
8. **Profesyonel düzey.** TYD bir öğrenme oyuncağı değildir. Oyunlar, arayüzler, yapay zekâ
   ve diğer işler gerçekten kullanılabilir, yayımlanabilir, profesyonel düzeyde ürünler
   çıkarır. Kolay başlangıç tavanı alçaltmaz:
   - Her uzmanlık alanında motorun tüm gücüne erişim: TYD'nin tasarlanmış Türkçe arayüzü
     yaygın işleri kolaylaştırır; geri kalan her şey motor kapısıyla (Godot, Flutter,
     Python) eksiksiz kullanılabilir.
   - Büyük projeler için: modüller ve paketler, sözleşmeler, testler (`test` blokları),
     paket yöneticisi, sürüm denetimine uygun düz metin dosyalar, başarım ölçümü (profil),
     her hedef için üretime hazır paketleme (imzalı masaüstü, mağazaya uygun telefon, web).
   - Başarım: oyun döngüsü ve ağır hesap Python'dan geçmez; ilgili hedefin yerel dilinde
     (GDScript/C#, Dart, ya da C/C++ çekirdekli kütüphaneler) çalışır.

### Hedef olmayanlar
- TürKod dilinin yerine geçmek: TürKod dili kalır, iki dil yan yana yaşar.
- Blok tabanlı (Scratch benzeri) bir düzenleyici.
- Serbest doğal dil: TYD Türkçe gibi okunur ama her şeyin tek ve sabit bir yazılışı vardır.

### Kaçınılacaklar (çalışsa bile başarısızlık sayılır)
- **"Okuması kolay, yazması zor" dil** (AppleScript dersi).
- Kelime kelime kütüphane çevirisi (TürKod'daki `küme`/`başlık_yap` karmaşası).
- Sürümden sürüme ya da seviyeden seviyeye kelimelerin yazılışını değiştirmek.
- Kullanıcıya iç mekanizmaları göstermek (React hook'ları, SwiftUI'nin çoklu durum
  sarmalayıcıları, elle `update()`).
- Hataları ancak çalışırken bulmak (QML'in çalışma anı bağ döngüleri).
- Dilin yalnızca bir kısmını anlayan görsel tasarımcı (Qt Design Studio dersi).
- Mutlak konumlu form tasarımcısı (VB/Delphi dönemi; büyütme ve erişilebilirlikle bozulur).
- Pencereyi donduran olaylar.

## 4. Kısıtlar

- **Üç sistem, tek kod** (CLAUDE.md): sisteme özgü kod yalnızca `platform_katmani`,
  `platform_ayarlari.dart`, yerel pencere kodu ve paketleme betiklerinde.
- **Yeni bağımlılık** (pip/pub paketi, motor, SDK) eklemeden önce proje sahibinin onayı
  alınır; üç sistemi desteklemesi denetlenir. Bu belgede adı geçen Flet, Godot vb. ilkesel
  olarak onaylanmıştır; her birinin eklenmesi kendi alt projesinde ayrıca onaylanır.
- **Gömülü CPython 3.12**: kullanıcı programları IDE ile gelen Python'da çalışır.
- **İmza**: `turkod_ide/` altındaki her değişiklik kaynak bildirimini yeniden imzalamayı
  gerektirir.
- **Kitap, site, sürüm notları**: kullanıcıya görünen her değişiklikte güncellenir
  (`belgeler/KITAP_BAKIM.md`, sürüm notları kuralları).
- **Kullanıcı metinleri Türkçe.**

## 5. Değerlendirilen yaklaşımlar

### 5.1 Dilin çalışma biçimi
| Yaklaşım | Artı | Eksi | Karar |
|---|---|---|---|
| Kendi yorumlayıcısı olan bağımsız dil | Tam bağımsızlık | Tüm altyapı sıfırdan, yavaş, kütüphane yok | Reddedildi |
| Doğrudan Python'a derleme | Mevcut altyapı hazır | Dil tek altyapıya kilitlenir, oyunlarda yavaş | Tek başına reddedildi |
| **Kendi ara temsili + birden çok hedef dil** | Dil hiçbir altyapıya kilitlenmez; her alan uzman dilinde çalışır | Her hedef ayrı üreteç, kitaplık, hata ayıklama köprüsü | **Seçildi** |

### 5.2 Arayüz motoru
| Seçenek | Karar ve neden |
|---|---|
| tkinter / customtkinter | Reddedildi: modern olamaz, telefon ve web yok. |
| **Flet (Python'dan Flutter)** | **Seçildi (ilk aşama)**: masaüstü, web, telefon; IDE ile aynı teknoloji (Flutter); 1.x "ekran durumun aynası" modeli. |
| Doğrudan Dart/Flutter | **Sonraki hedef**: telefonda ve web'de Python taşımadan doğal çalışma. |
| HTML/CSS/JS | Reddedildi: masaüstü uygulaması ikinci sınıf kalır. |

### 5.3 Oyun motoru
| Seçenek | Karar ve neden |
|---|---|
| pygame / Ursina | Reddedildi: ciddi 2D/3D için güçsüz, platform desteği zayıf. |
| **Godot (GDScript üretimi)** | **Seçildi**: MIT lisanslı, güçlü 2D/3D, masaüstü/web/telefon; GDScript girintili ve sade, üretimi kolay; gerekirse C#/C++. |
| Unity | Reddedildi: kapalı, ücret/şart riski. |
| Unreal | Reddedildi: çok ağır, yeni başlayana uygun değil. |
| raylib, Bevy | Reddedildi: editör/sahne sistemi yok ya da çok genç. |

### 5.4 Öğrenme düzeni
| Seçenek | Karar ve neden |
|---|---|
| Hedy gibi seviyeli dil | Reddedildi: kod seviyeler arasında geçersizleşir, yetişkinler duvara çarpar, çok dilbilgisi. |
| **Tek dil + IDE'de öğrenme kipi** | **Seçildi**: dilbilgisi hiç değişmez; öneriler, hata iletisinin dili, hazır kalıplar ve dersler seviyeye göre ayarlanır. |

### 5.5 Çalışma biçimi
| Seçenek | Karar |
|---|---|
| **Yazarak + canlı önizleme** | **Asıl yol, en sağlam parça.** |
| Görsel tasarımcı (sürükle-bırak) | **Ayarlardan açılan ek**; kodu okur ve yazar, ayrı dosya biçimi yoktur. |
| Bloklar | Reddedildi. |

## 6. Mimari

### 6.1 Katmanlar

```
 Uzmanlık alanları:      Arayüz · Yapay zekâ · 2D oyun · 3D oyun   (derin, kendi hedefleriyle)
 Orta düzey kitaplık:    dosya · yazı · tarih · matematik · veri · veritabanı · internet
                          · otomasyon · komut satırı · temel ses/görüntü
 TYD çekirdeği:          dilbilgisi · denetim · ara temsil · hata iletileri
```

### 6.2 Derleyici hattı

```
.tyd metni (NFC)
 → Sözcük çözümleyici  (belirteçler + boşluk/yorum "önemsizleri", GİRİNTİ/ÇIKINTI,
                        karakter↔UTF-8 bayt sütun tablosu)
 → Çözümleyici         (elle yazılmış özyinelemeli iniş + Pratt; olay listesi →
                        kayıpsız yeşil ağaç; Hata düğümleriyle kurtarma)
 → Türlü ağaç görünümü (kırmızı imleçler)
 → Ad çözümleme        (kapsamlar, simge tablosu, Türkçe/ASCII katlanmış "şunu mu
                        demek istediniz" dizini)
 → Tür denetimi        (yerel, iki yönlü çıkarım; sınırlarda açık tür; Hata türü
                        art arda hataları yutar) → Teşhis listesi
 → TYD ara temsili     (arayüz blokları, durum, olaylar, bağlantılar şekerden arındırılır;
                        her düğüm kaynak aralığını taşır)
 → Hedef üreteçleri:
     Python  : Python ast düğümleri (copy_location; UTF-8 bayt sütunları)
               → compile(ağaç, "<.tyd dosyasının gerçek yolu>") → mevcut çalıştırıcı + bdb
     Dart    : (sonraki aşama) Flutter kodu
     GDScript: (sonraki aşama) Godot sahneleri ve betikleri
```

Kararlar ve gerekçeleri:
- **Çözümleyici elle yazılır.** Türkçe hata iletileri, birden çok hatanın tek seferde
  bildirilmesi ve kayıpsız ağaç üzerinde tam denetim için. Ayrıştırıcı üretici, tree-sitter
  ve yeni paket kullanılmaz.
- **Kayıpsız ağaç** (Roslyn/rowan tarzı): `yazdır(çözümle(x)) == x` her zaman doğrudur.
  Biçimlendirici, görsel tasarımcı ve önizleme bu ağacı paylaşır.
- **Python hedefi metin değil, Python AST üretir.** Böylece hata ayıklayıcı (bdb), Python
  hata izleri ve `linecache` kullanıcının `.tyd` dosyasını ve satırını gösterir; kaynak
  haritası gerekmez. Türkçe harfler UTF-8'de 2 bayt olduğu için sütunlar bayta çevrilir.
  `ast.fix_missing_locations` ve `exec(metin)` kullanılmaz; her düğümün gerçek bir kaynak
  konumu olduğu testle zorlanır.
- **Satırları korumak:** Birden çok kaynak satırı tek Python deyimine indirilmez (adım adım
  hata ayıklama bozulur). Eklenen yardımcı kod, onu tetikleyen kullanıcı satırının konumunu
  alır ya da ayrı çalışma kitaplığı modülünde durur.
- **Python anahtar kelimeleri ve yerleşik adlarıyla çakışan kullanıcı adları** yeniden
  adlandırılır; hata ayıklayıcı için özgün ad tablosu tutulur.

### 6.3 IDE ile birleşme (çok dil altyapısı)

Bugün IDE tek dil varsayar (arayüzden arka uca giden hiçbir komutta dil bilgisi yok; `.py`
dosyaları bile TürKod gibi işleniyor; `main.dart` içinde ~34 `.trpy` sabiti). Önce bir
**dil kaydı** kurulur:

- **Arka uç:** `turkod_ide/diller/` altında her dil için bir bağdaştırıcı. Arayüz:
  `uzanti`, `ad`, `dogrula(kod) → teşhisler`, `pythona_cevir(kod) → ast.Module`
  (konumlu), `ifade_cevir(ifade, bağlam)` (hata ayıklayıcı izleme/koşul), yerel modül
  hazırlama, isteğe bağlı `bicimlendir`, `ad_degistir`, `duzelt`, `ozet` (yapay zekâya),
  `tamam_mi` (kabuk). TürKod dili bağdaştırıcısı bugünkü işlevleri sarar.
- **Dil seçimi** dosya uzantısından yapılır; protokole isteğe bağlı `dil` alanı eklenir.
- **Arayüz (Flutter):** dile göre renklendirme (anlamsal belirteçler arka uçtaki gerçek
  çözümleyiciden gelir; LSP biçimiyle), yorum işareti, blok açma kuralı, simge, yeni dosya
  adı, tamamlama.
- **İki dil birlikte:** `.trpy` ve `.tyd` birbirini içe aktarabilir (ikisi de Python
  modülüne derlenir). Yerel modül çözümü iki uzantıyı da tanır.
- **Değişmeden yeniden kullanılanlar:** çalıştırıcı ön kodu (`RUNNER_ORTAK`), bdb hata
  ayıklayıcı ve protokolü, EXE paketleme, `cikti_cevirici`, süreç yönetimi, çalışma anı
  değer tabloları.
- **Dile özgü uyarlananlar:** akıllı düzeltici, hayalet tamamlama, Python↔dil çevirisi
  (TYD için ilk aşamada kapalı), Kodi.

### 6.4 Hedef yetenek tablosu

Derleyici her hedefin yeteneklerini bilir; seçilen hedefte çalışmayacak bir yapıyı
**çalıştırmadan önce Türkçe bildirir** ("Bu bağlantı web'de çalışmaz; adres bağlantısı
kullanın.").

| | Masaüstü | Web | Android | iOS |
|---|---|---|---|---|
| Arayüz (Flet → sonra Dart) | ✓ | ✓ | ✓ | ✓ |
| Yapay zekâ (Python) | ✓ | kısıtlı | kısıtlı | kısıtlı |
| 2D/3D oyun (Godot) | ✓ | ✓ | ✓ | ✓ (Mac gerekir) |
| Bağlantı: Python modülü | ✓ | ✓ (saf Python) | ✓ | ✓ |
| Bağlantı: C kütüphanesi | ✓ | ✗ | gelişmiş | gelişmiş |
| Bağlantı: ayrı program | ✓ | ✗ | ✗ | ✗ |
| Bağlantı: uzak sunucu | ✓ | ✓ (CORS) | ✓ | ✓ |

## 7. Dilin ilkeleri

1. **Asıl kaynak her zaman koddur.** Tasarımcı, biçimlendirici ve önizleme kodun üstünde
   çalışır; yalnızca küçük metin düzeltmeleri (aralık + yeni metin) üretir, dosyayı
   baştan yazmaz. Yeni eklenen kod yalnızca kendi alt ağacında biçimlendirilir.
2. **Önce denetle, sonra çalıştır.** Bilinmeyen adlar, yanlış türler, döngüsel bağlar,
   hesaplanan değere atama, sözleşme uyumsuzlukları, hedefte çalışmayan yapılar
   çalıştırmadan yakalanır. Kullanıcı tür yazmak zorunda değildir (sınırlar hariç).
3. **Tek "durum" kavramı.** Değerler değişince ekran güncellenir; hesaplanan değerler salt
   okunurdur ve yan etkisizdir; değişiklikler yalnızca olaylarda yapılır. Kullanıcıya
   hook, sarmalayıcı, elle güncelleme görünmez; derleyici bunları üretir.
4. **Stil sırası sabit ve açıktır:** tema → tema ayarı → stil → öğenin kendi ayarı →
   durumlar/hareket. Sonraki her zaman kazanır. CSS benzeri öncelik hesabı yoktur.
5. **Bağlantıların hepsi aynı yoldan geçer:** Türkçe sözleşme + JSON-RPC 2.0 + dört hâlli
   uzak çağrı.
6. **Motorlara kendi ince katmanımızla bağlanılır.** Sürümler sabitlenir; motor değişince
   yalnızca bu katman güncellenir, kullanıcının kodu bozulmaz.
7. **Konumlar korunur.** Hata ayıklayıcı, hata iletileri ve EXE her hedefte kullanıcının
   kendi satırını gösterir.
8. **Türkçe kuralları:** ekler yalnızca dilin sabit kelimelerinde; kullanıcı adlarına ek
   gelmez; AltGr isteyen işaret yok; mantık için `ve`/`veya`; programlar olay tabanlı;
   ı/İ için kendi Türkçe katlama kuralımız (Python'un `lower()`'ı kullanılmaz).
9. **Hata iletileri bir arayüzdür** (§11).
10. **Herkese uygun varsayılanlar:** rahat okunur kip, %200'e kadar yazı büyütme, renk
    karşıtlığı, ekran okuyucu etiketleri, klavyeyle kullanım.
11. **Sağlamlık ilk günden** (§13).

## 8. Sözdizimi (taslak 2)

Taslak 2, iki sürümün (A ve B) ölçümüyle (§13.2) düzeltilmiştir. Gerçek insan denemesinden
sonra yeniden gözden geçirilecektir (§13.3).

### 8.1 Genel kurallar
- **Bloklar:** iki nokta + girinti (4 boşluk; sekme yasak, dostça iletiyle).
- **Not:** `--` ve ardından boşluk; satırın sonuna kadar.
- **Değer verme ve değiştirme:** `=` yalnızca deyim olarak. `puan = 0`.
- **Karşılaştırma:** `=` (eşit; koşul bağlamında), `<>` (eşit değil; Excel ile aynı),
  `<`, `>`, `<=`, `>=`. `==` yazana dostça uyarı ("TYD'de eşitlik için tek `=` yeter").
- **Mantık:** `ve`, `veya`, `değil`. Gizli işlem önceliğine güvenilmez; `ve` ile `veya`
  aynı koşulda gruplanmadan karışırsa denetleyici parantez ister.
- **İşlemler:** `+ - * /`. Yazı ile değer `+` ile birleşir, sayı kendiliğinden yazıya döner.
- **Listeler:** `liste("elma", "armut")`, `liste()`, `meyveler.ekle(x)`, `uzunluk(meyveler)`.
  Köşeli ve süslü parantez yoktur.
- **Döngüler:** `meyveler içindeki her meyve için:`, `3 kez tekrarla:`.
- **Koşul:** `eğer ...:` / `değilse eğer ...:` / `değilse:`.
- **Ekler:** yalnızca dilin kendi kelimelerinde (`tıklanınca`, `içindeki`, `değilse`).
  Kullanıcı adlarına ek gelmez (`işler'e ekle` değil, `işler.ekle(...)`).
- **Büyük/küçük harf duyarlı**, anahtar kelimeler katlanmaz. ASCII yazımı (`dongu`) dostça
  ipucuyla kabul edilir ya da önerilir (inşa edene: §15).
- Yalnızca ı/i, İ/I, ç/c gibi harflerle ayrışan iki ad için uyarı.

### 8.2 Değerler ve durum
- Program düzeyindeki değerler durumdur; ekranda kullanılan bir değer değişince ekran
  güncellenir. Ayrı bir `durum` anahtar kelimesi yoktur (kullanıcı adlarıyla çakışıyordu).
- `hesapla iki_kat = puan * 2`: salt okunur, kendiliğinden yeniden hesaplanır; atama
  derleme hatasıdır; döngüsel bağımlılık derleme hatasıdır ve döngüyü adlarıyla söyler.
- Değişiklikler yalnızca olay bloklarında (`tıklanınca:` vb.).
- İki yönlü bağ yalnızca giriş öğelerinde: `giriş ad` → yazılan, `ad` değerine yazılır.
- Dış dünyayla konuşmak için ayrı bir `izle` yapısı düşünülebilir; durumu türetmek için
  kullanılması uyarı verir (inşa edene: §15).

### 8.3 Ekran
- Öğeler: `pencere`, `yazı`, `düğme`, `giriş`, `onay`, `resim`, `sütun`, `satır`, `kutu`
  (ilk küme; arayüz alt projesinde genişletilir).
- **Bir öğenin içindekiler varsayılan olarak alt alta dizilir.** Yan yana için `satır`.
- **Ayarlar `ile` sözcüğünden sonra, virgülle:** `yazı "Merhaba" ile boyut 20, kalın`.
  Parantezler yalnızca çağrı içindir (ayar/çağrı belirsizliği kalkar).
- İçindekiler ve olaylar öğenin altında, girintili blokta (görünürlük; uzak bağ yok).
- Konumlandırma akış düzenidir (sütun/satır/yığın, `genişle`, hizalama, boşluk, kırılma
  noktaları). Mutlak konum yalnızca motor kapısından.
- Yalnızca belirli bir üst öğede geçerli ayarlar (ör. `genişle` yalnızca satır/sütun
  içinde) denetlenir ve Türkçe bildirilir.
- **Ekran blokları statik olarak çözümlenebilir tutulur:** öğe ağacının içinde keyfi kod
  yoktur (koşullu ve tekrarlı öğeler hariç). Karmaşık ifadeler tasarımcıda "kodda
  düzenlenir" diye gösterilir.

### 8.4 Stil, tema, hareket (beş katman + kapı)
1. `tema canlı` — hazır tema.
2. `tema canlı: vurgu mor, köşeler 24` — tema ayarı (tohum renk, roller, boşluk, köşe,
   yazı tipi, cam/bulanıklık belirteçleri).
3. `stil büyük:` / `... ile stil büyük` — adlandırılmış stil; tek bir stilden kalıtım.
4. Öğenin kendi ayarı (`ile boyut 20`) — stili ezer.
5. Durumlar ve hareket: bir özellik `canlandır` ile işaretlenir (süre, eğri); durumlar ve
   geçişler dilde tanımlanır (Slint/QML'den).
6. **Motor kapısı:** doğrudan Flet/Flutter (ya da Godot) öğesi yazılabilir; denetlenmez ve
   bu açıkça belirtilir.

**Temalar:** varsayılan **Canlı** (renk geçişli arka plan, buzlu cam kartlar, yuvarlak
düğmeler). **Rahat okunur** hem ayrı bir tema hem her temanın üstüne eklenen bir kiptir:
yazıyı büyütür, karşıtlığı artırır, dokunma alanlarını genişletir, hareketi azaltır.
Bileşenler kipi kendisi denetlemez; kip yalnızca belirteçleri değiştirir. Her temanın açık
ve koyu hâli vardır.

### 8.5 Kendi öğen
```
öğe Kişi(ad: yazı, meslek: yazı):
    kutu ile köşe 16, iç boşluk 12:
        yazı ad ile kalın
        yazı meslek
```
Türlü girdiler, alt içerik yuvası, çıkış olayları. Ortak durum üst öğede ya da sözleşmede
tutulur; öğe yalnızca kendi arayüz durumunu tutabilir. Her öğe girdi varsayılanlarından
otomatik bir önizleme alır.

### 8.6 Bağlantılar ve uzak çağrı
```
sözleşme Hava:
    işlev sıcaklık(şehir: yazı) verir sayı

bağlantı hava = adres "https://ornek.com/api" ile sözleşme Hava

sor hava.sıcaklık("Ankara"):
    beklerken: yazı "Bekleyin..."
    gelince: yazı "Ankara'da " + sonuç + " derece"
    olmazsa: yazı "Hava durumunu alamadım: " + hata.ileti
```
- Bağlantı türleri: `python "dosya.py"` (TürKod/Python modülü, doğrudan çağrı),
  `c_kütüphanesi "ad"` (sisteme göre `.dll/.so/.dylib`, `platform_katmani` çözer),
  `program "ad"` (her dilde ayrı süreç, stdin/stdout üzerinden JSON-RPC, LSP çerçevelemesi,
  yeniden başlatma), `adres "..."` (HTTP/WebSocket üzerinden JSON-RPC ya da OpenAPI REST).
- **Ortak tel biçimi JSON-RPC 2.0**; ikili yoğun çağrılar için isteğe bağlı MessagePack.
- **Sözleşme TYD'de, Türkçe yazılır** (kayıtlar, seçenek türleri, işlevler, olay akışları,
  türlü hatalar). Derleyici bundan: Python istemci kodu ve denetimler; **OpenRPC + JSON
  Schema** (ve HTTP için OpenAPI) çıktısı üretir; böylece hazır üreteçlerle Go, C#, Rust,
  JavaScript, C arka uç iskeletleri çıkarılabilir. İleride `.proto` ve WIT dışa aktarımı.
- **Uzak çağrının dört hâli** dilin parçasıdır: bekliyor, yükleniyor (`beklerken`), hata
  (`olmazsa`, hazır ad `hata`), başarılı (`gelince`, hazır ad `sonuç`). `olmazsa` kolu
  yazılmamışsa uyarı. Çağrılar asenkron çalışır; engelleyen arka uçlar olay döngüsünün
  dışına gönderilir (Flet 1.x'te pencere donmasını önler). Zaman aşımı, görünüm kaldırılınca
  iptal, isteğe bağlı önbellek anahtarı ve yeniden deneme.

## 9. Uzmanlık alanları

| Alan | İlk hedef | Sonraki hedef | Not |
|---|---|---|---|
| Arayüz | Python + Flet 1.x (bildirimsel bileşenler + gözlemlenebilir durum) | Dart/Flutter | Flet sürümü sabitlenir; masaüstü istemcisi IDE ile birlikte dağıtılır (`FLET_VIEW_PATH` ya da önbellek), internet gerekmez. Masaüstü paketleme `flet pack` (PyInstaller). Web/telefon "gelişmiş paketleme" (Flutter SDK, Android SDK, iOS için Mac). |
| Yapay zekâ | Python (numpy, scikit-learn, PyTorch, yerel modeller) | — | Ağır kütüphaneler programla gelmez; isteğe bağlı kurulur. Türkçe arayüz sıfırdan tasarlanır. |
| 2D oyun | Godot (GDScript üretimi) | C# gerekirse | Motor (~100–150 MB) ilk oyun projesinde IDE tarafından indirilir ve yönetilir. Godot hata ayıklayıcısına köprü gerekir. |
| 3D oyun | Godot (GDScript üretimi) | C# gerekirse | Aynı. |

### 9.1 Yüksek grafikli, gerçekçi oyunlar kolay kodla

**Kapasite aralığı:** Undertale gibi 2D piksel sanatlı, hikâye ve diyalog ağırlıklı
oyunlardan GTA gibi açık dünyalı, gerçekçi 3D oyunlara kadar. Bu yüzden oyun alanı şunları
da kapsar: diyalog ve hikâye ağaçları, karo haritalar, sprite animasyonları, kayıt/yükleme;
açık dünya için parça parça yükleme (streaming), uzaklığa göre ayrıntı (LOD), araç ve
yaya yapay zekâsı, gece-gündüz döngüsü, büyük sahnelerin başarımı. GTA ölçeğinde bir oyunun
dil ve motor tarafı TYD ile yazılabilir olmalıdır; içerik (modeller, haritalar, sesler)
miktarı ise yapımcıya bağlıdır.

Godot 4'ün modern çizim hattı (Vulkan/Forward+, fiziksel tabanlı malzemeler, küresel
aydınlatma, gölgeler, hacimsel sis, gerçekçi gökyüzü, ekran uzayı yansımaları, son işlem
efektleri) TYD'de birkaç satırla kullanılabilir olmalıdır. Bunun için:
- **Hazır gerçekçilik kalıpları:** `ortam gerçekçi gündüz`, `gökyüzü bulutlu`, `sis hafif`,
  `su göl`, `ışık güneş ile saat 17:30` gibi tek satırlık, ayarlanabilir sahne kalıpları;
  arkada motorun tüm ince ayarları açık kalır (beş katmanlı stil düzeninin oyun karşılığı).
- **Fiziksel malzemeler:** `malzeme taş`, `malzeme ıslak_metal` gibi hazır PBR malzemeleri;
  kendi dokularıyla tam malzeme tanımı.
- **Varlık hattı:** glTF modelleri, animasyonları (iskelet, karıştırma), sesleri ve dokuları
  sürükleyip bırakarak içe aktarma; ücretsiz/açık lisanslı varlık kitaplıklarından ekleme
  (lisans bilgisi korunur).
- **Hazır davranışlar:** birinci/üçüncü şahıs karakter, araç, fizik, kamera takibi, yol
  bulma, kaplama (LOD) — tek satırla eklenir, her ayrıntısı değiştirilebilir.
- **Kalite seviyeleri:** `kalite yüksek / orta / düşük / otomatik`; web ve telefonda
  donanıma göre otomatik düşürülür, derleyici yapılamayan efektleri önceden bildirir.
- Gerçekçiliğin bir kısmı varlıklara (modeller, dokular) bağlıdır; dil bunu kolaylaştırır
  ama varlık kalitesinin yerini tutmaz. Yüksek ayarlar güçlü bir ekran kartı ister.

Her alanın Türkçe arayüzü **tasarlanır, çevrilmez**: bir işin tek adı vardır, alanlar arası
kavramlar (durum, olay, `sor`, stil, hata iletileri) aynıdır. Alanlar `kullan oyun2d` gibi
açıkça etkinleştirilir (kesin biçim inşa edene: §15).

## 10. Orta düzey standart kitaplık

Kapsam: dosya ve klasör, yazı işleme (Türkçe ı/İ kuralıyla), tarih ve saat, matematik ve
istatistik, veri dosyaları (CSV, JSON, Excel), veritabanı (SQLite), internet (web/API
verisi, indirme, e-posta), otomasyon (zamanlayıcı, dosya izleme), komut satırı programları,
temel ses ve görüntü.

Kurallar:
1. Adlar sıfırdan tasarlanır; her işin tek adı vardır (`dosya.oku(...)`).
2. Arkada Python'un sağlam kütüphaneleri çalışır; kullanıcı görmez; hatalar Türkçe ve
   TYD'nin kelimeleriyle gelir.
3. Yetmediği yerde **Python kapısı**: herhangi bir Python kütüphanesi doğrudan
   kullanılabilir; denetlenmez ve bu açıkça söylenir.

## 11. Hata iletileri

- **Veri modeli:** `Teşhis(kod="TYD0123", önem, ana_aralık, etiketler[], notlar[],
  öneriler[MetinDüzeltmesi])`. IDE'de her kodun Türkçe açıklaması gösterilir; makineyle
  uygulanabilir öneriler tek tıkla düzeltmedir.
- **Biçim:** satır numarası → kodun kendisi → altı çizili sorun → birinci tekil, sıcak ve
  saygılı bir cümle ("Burayı anlayamadım", "`sonuç` adında bir şey bulamadım") → soru
  biçiminde öneri ("`sonuç` mu demek istediniz? (2. satırda tanımladınız)").
  "Geçersiz", "hata kodu" gibi suçlayıcı/teknik kelimeler kullanılmaz.
- Uyumsuzluklarda hem tanım hem kullanım gösterilir.
- "Şunu mu demek istediniz": Damerau-Levenshtein, eşik ad uzunluğunun ~1/3'ü; Türkçe
  katlanmış ve ASCII katlanmış biçimler de karşılaştırılır.
- Art arda hata yok: Hata türü sonraki hataları yutar; her yanlış bir kez bildirilir.
- **Tek sözlük:** hata iletileri, kitap, dersler ve site aynı kelimeleri kullanır.
- **Öğrenme kipi** iletinin uzunluğunu ve kelimelerini seviyeye göre ayarlar; dilbilgisini
  değiştirmez.
- Çalışma anı hataları da kaynak satırını ve Türkçe adları gösterir (ad eşleme tablosu).

## 12. Araçlar ve IDE deneyimi

- **Belge nesnesi:** metin + yeşil ağaç + analiz sonuçları; renklendirme, teşhisler,
  tamamlama, biçimlendirici, tasarımcı ve derleyici aynı nesneyi okur. Her tuş vuruşunda
  (100–200 ms gecikmeli) tüm dosya yeniden çözümlenir; artımlı çözümleme ancak ölçüm
  gerektirirse eklenir.
- **Renklendirme:** arka uçtaki çözümleyiciden anlamsal belirteçler (LSP kodlaması).
  Başta mevcut WebSocket protokolü üzerinden LSP biçimli iletiler; dış editörler (VS Code)
  istenirse ileride pygls ile LSP sunucusu (yeni bağımlılık, onay gerekir).
- **Biçimlendirici:** tek kanonik biçim, seçenek yok; yalnızca boşluk önemsizlerine dokunur;
  `biçimle(biçimle(x)) == biçimle(x)`.
- **Canlı önizleme:** program ayrı bir süreçte çalışır; hatasız her düzenlemede yeniden
  derlenip arayüz değiştirilir, öğe kimliği (bildirim yolu) eşleşen yerlerde durum korunur.
  Kodda hata varsa son çalışan önizleme ekranda kalır, üstünde uyarı çıkar. Önizleme asla
  IDE arka uç sürecinde çalışmaz.
- **Önizleme blokları:** `önizleme "Telefon, koyu, rahat okunur": genişlik 390, koyu,
  rahat okunur` — açık/koyu, Canlı/Rahat okunur, yazı ölçeği, telefon/masaüstü genişliği,
  örnek veri çeşitlemeleri yan yana.
- **Görsel tasarımcı** (ayarlardan açılır, varsayılan kapalı): ekranı anlatan bölümün
  tamamını düzenler (gizli alt küme yok); olay gövdeleri kodda kalır. Her işlem metin
  düzeltmelerine dönüşür → yeniden çözümleme → editör ve tasarımcı güncellenir. Seçim,
  bildirim yoluyla kimliklendirildiği için yeniden çözümlemede korunur.
- **Öğrenme kipi:** tamamlamada seviyeye uygun kelimeler, seviyeye uygun hata dili, yeni
  dosyada seviyeye uygun başlangıç kalıbı, ders sırası.
- **Kodi ve yapay zekâ:** modeller TYD'yi hiç görmemiş olacak. Gerekenler: örnekli TYD
  kılavuzu (sistem iletisi ve hayalet tamamlama özeti), etkin dosyanın dilini Kodi'ye
  iletmek, `kod_yaz` döngüsünde TYD denetleyicisiyle doğrulama + düzeltme turu, dile duyarlı
  kod çiti etiketleri. Küçük yerel modeller için örnekler ve sıkı denetim özellikle önemli.

## 13. Ölçüm ve doğrulama

### 13.1 Öğrenilebilirlik ilkesi
Sözdizimi kararları ölçümle verilir ve her büyük değişiklikte yeniden ölçülür.

### 13.2 Yapılan ilk ölçüm (2026-11-30)
- **Yöntem:** iki sözdizimi sürümü (A: ilk taslak; B: "doğal Türkçe" seçenekler), her biri
  için tek sayfalık kart; oku-tahmin et (8), yaz (10), hatayı bul (3) sınavı; üç kişi tipi
  (10 yaş çocuk, Excel bilen 42 yaş yetişkin, 71 yaş emekli öğretmen) yapay zekâ ile
  canlandırıldı, her biri yalnızca kendi kartını gördü; cevaplar kimlik gizlenerek
  puanlandı. Ayrıca 10 görev dört biçimde yazılıp otomatik ölçüldü; Bilişsel Boyutlar
  (Green & Petre) değerlendirmesi yapıldı.
- **Bulgular:**
  - TYD (A/B) aynı görevler için Python+Flet ve TürKod+tkinter'e göre ~yarı kelime ve
    kavram (32–33'e karşı 60–63 farklı kelime; 59–63'e karşı 118–120 kavram), ~beşte bir
    sözdizimi tuşlaması (Shift 63–83'e karşı 303–406) istiyor.
  - Puanlar tavanda (iki sürüm de 62/63): yapay zekâ katılımcılar girinti/iki nokta gibi
    gerçek acemi hatalarını yapmıyor. **Ölçüm sürümleri puanla ayırt edemedi.**
  - Güvenilir bulgular: kart eksikleri (işlemler, renkler, çok girdili öğe, kutu dizilişi,
    kutu temizleme), belirsiz kurallar (stil ile öğe ayarı önceliği), `h`/`s` gibi kısa
    adların anlaşılmaması, B'de ilk `hem`in unutulması ve `ya…ya da`nın "yalnızca biri"
    anlaşılması, B'de uzaktaki olayların bağı gizlemesi, A'da ayar parantezinin çağrıyla
    karışması.
  - Bilişsel Boyutlar: okumada B, yazma ve hata bulmada A daha iyi → taslak 2 bunların
    karmasıdır (§8).
- Malzeme: oturum çalışma klasöründe (kartlar, sınavlar, cevap anahtarı, puanlama raporu,
  ölçüm betiği). Alt proje "Sözdizimi doğrulama" kapsamında proje içine taşınmalıdır.

### 13.3 Sözdizimini dondurmadan önce doğrulama
Geniş bir deneme grubu yoktur; doğrulama **yapay zekâ + proje sahibi** ile yapılır:
- **Proje sahibi gerçek kullanıcı olarak:** her görevi kartla, editörde, zaman tutarak
  yazar; takıldığı yerleri not eder. Tek bir gerçek insan bile yapay zekânın göremediği
  girinti/iki nokta/klavye sorunlarını gösterir.
- **Güçlendirilmiş yapay zekâ benzetimi** (ilk ölçümün tavan sorununu aşmak için):
  - Gerçek acemi hata modelleri: literatürdeki sıklıklarla girinti, iki nokta, tırnak,
    kelime sırası hataları cevaplara bilinçli enjekte edilir ve hata iletilerinin bunları
    bulup bulmadığı, anlaşılır olup olmadığı ölçülür.
  - Her kişi tipi birçok kez, farklı başlangıçlarla çalıştırılır; tek cevap yerine dağılım.
  - "Ne yapar?" yerine süre ve adım isteyen görevler: kartı görmeden, yalnızca hata
    iletilerinden yola çıkarak düzeltme.
- **Yayından sonra** gerçek kullanıcı verisi (isteğe bağlı, kişisel veri içermeyen hata
  türü sayımları) ile sürekli iyileştirme; büyük sürümlerde sözdizimi değişikliği yalnızca
  otomatik dönüştürücüyle.
- Sınanacak kararlar: `=` hem atama hem eşitlik, `<>`, `ile` ile ayarlar,
  `içindeki her ... için`, `sor/beklerken/gelince/olmazsa`, `--` not işareti.
- Taslak 2'nin özellikle sınanacak kararları: `=` hem atama hem eşitlik, `<>`, `ile` ile
  ayarlar, `içindeki her ... için`, `sor/beklerken/gelince/olmazsa`, `--` not işareti.
- Hedef eşikler (inşa edene önerilen başlangıç): ilk pencere ≤ 3 satır; "ne yapar"
  doğruluğu ≥ %80; yeni başlayanın ilk çalışan arayüzü ≤ 10 dakika.

### 13.4 Derleyici sağlamlığı
- Her aşama için altın (snapshot) testler: belirteçler, ağaç dökümü, teşhis metni, üretilen
  Python (`ast.dump`), program çıktısı.
- Kayıpsızlık: her dosya için `yazdır(çözümle(x)) == x`.
- Konum testleri: üretilen her Python düğümünün gerçek bir kaynak konumu vardır.
- Bulanıklaştırma (Hypothesis ile üretilen programlar; geçerli dosyalardan belirteç
  silme/ekleme): çözümleyici asla çökmez, asla takılmaz, asla bilgi kaybetmez.
- Her motor kontrolü için çizim testleri; üç sistemde CI (`platform-denemesi.yml`).

## 14. Alt projeler ve sıra

**Yayın:** TYD **4.x sürümüyle** çıkar. Henüz yayımlanmamış 4.0, TYD yeterince
geliştirilene kadar bekler; TYD hazır olmadan yeni sürüm yayımlanmaz. Geliştirme sırasında
yayın olmadığı için kullanıcıya görünen ara durum yoktur; TYD'nin kitap, site ve sürüm
notları (`4.0 notlar.txt`) payı geliştirme boyunca ya da yayın öncesinde hazırlanır.
"Yeterince geliştirildi" eşiği (hangi alt projelerin 4.0'a girmesi şart) 1. ve 2. alt
projelerden sonra proje sahibiyle belirlenir.

Her biri kendi tasarım → plan → uygulama döngüsünden geçer. Bir sonraki tasarım ve plan
**yalnızca 1. alt proje** içindir (inşa edenin kararı).

1. **IDE'de çok dil altyapısı** — dil kaydı (arka uç + Flutter), protokolde dil, dosyaya göre
   renklendirme/tamamlama/çalıştırma; TürKod dili bağdaştırıcısı. (`.py` dosyalarının
   TürKod gibi işlenmesi sorununu da çözer.)
2. **TYD çekirdeği** — sözcük çözümleyici, kayıpsız ağaç, çözümleyici, ad çözümleme, tür
   denetimi, teşhisler, ara temsil, Python hedefi, biçimlendirici, `.tyd` dosya ilişkisi
   (üç sistem), EXE/Uygulamaya Dönüştür, hata ayıklayıcı.
3. **Sözdizimi doğrulama** — gerçek insan denemesi (anket), sonuçlara göre sözdizimini
   dondurma. (2 ile paralel başlar; 2'nin sözdizimi kısmı bu sonuçla kesinleşir.)
4. **Arayüz alanı (Flet)** — öğeler, durum/bileşen üretimi, temalar (Canlı, Rahat okunur),
   stil katmanları, hareket, canlı önizleme, önizleme blokları, Flet istemcisinin çevrimdışı
   dağıtımı.
5. **Orta düzey standart kitaplık.**
6. **Bağlantılar** — sözleşme, JSON-RPC, dört bağlantı türü, OpenRPC/OpenAPI çıktısı,
   hedef yetenek denetimi.
7. **Yapay zekâ alanı.**
8. **Kodi ve yapay zekâ desteği** — örnekli kılavuz, doğrulama döngüsü.
9. **Dart/Flutter hedefi.**
10. **Oyun alanı (Godot hedefi)** — 2D ve 3D, gerçekçi grafik kalıpları, fiziksel
    malzemeler, varlık hattı, hazır davranışlar, kalite seviyeleri, motor yönetimi, hata
    ayıklama köprüsü.
11. **Görsel tasarımcı.**
12. **Kitap, site, sürüm notları** — her alt projede kendi payı; ayrıca TYD'ye ayrılmış
    kitap bölümleri ve sitede "TYD Öğrenin" bölümü.

## 15. İnşa edenin verdiği kararlar (proje sahibinin kontrolüne)

- **Durum çekirdekte gerçektir:** durum, `hesapla` ve olaylar ilk günden ara temsilde ve
  çalışma kitaplığında vardır; ekran gelmeden de hesaplanan değerler kendiliğinden güncellenir.
- **Sayılar:** tek `sayı` türü; `7 / 2 = 3.5`; tam değerler `.0` olmadan gösterilir;
  yazıya çevirmede kayan nokta gürültüsü gizlenir (`0.1 + 0.2` → `0.3`); kesin ondalık
  gereken işler için standart kitaplıkta `tam_ondalık`.
- **`.trpy` ↔ `.tyd`:** ilk yayında TYD'nin içe aktardığı TürKod/Python modülleri
  "bilinmeyen" türdedir ve denetlenmez (bu kullanıcıya söylenir); hata ayıklayıcı aynı
  oturumda iki dil arasında adım atar (ikisi de gerçek dosya adlarıyla derlenir).
- **Çözümleyici taslak 2'ye göre kurulur;** anahtar kelimeler tek tabloda tutulur, doğrulama
  sonucundaki değişiklikler ucuz kalır.

## 16. İnşa edene bırakılanlar

- Anahtar kelimelerin tam listesi ve ASCII yazımlarının (ör. `dongu`) kabul mü, yalnızca
  öneri mi olacağı (gerçek insan denemesine göre).
- `izle` benzeri dış dünya yapısının biçimi.
- Alan etkinleştirme sözdiziminin kesin biçimi (`kullan oyun2d`).
- Durumlar/geçişler sözdiziminin kesin biçimi.
- Tür sisteminin ayrıntıları (iki yönlü çıkarımın kuralları, Python kapısında "bilinmeyen"
  tür).
- Ara temsilin veri yapıları.
- Flet ve Godot için tam sürüm sabitlemesi ve ince katmanın sınırları.
- Hata kodlarının numaralandırılması.

## 17. Riskler

| Risk | Azaltma |
|---|---|
| Kapsam çok büyük | Alt projeler sırayla; her biri kendi başına kullanılabilir değer üretir; çekirdek baştan çok hedefe hazır. |
| Geniş gerçek insan denemesi yok | Proje sahibinin kendi denemesi + hata enjekteli, çok tekrarlı benzetim (§13.3); yayından sonra veriyle iyileştirme. |
| "Kolay" ile "profesyonel" çatışması | Katmanlı tasarım: kolay Türkçe arayüz + eksiksiz motor kapısı; profesyonel araçlar (test, paket, profil, üretim paketleme) çekirdek kapsamında. |
| Flet API değişiklikleri (0.28 → 1.0 → 1.1 kırdı) | İnce katman, sürüm sabitleme, her denetim için çizim testi. |
| Flet istemcisi ilk çalıştırmada GitHub'dan iner | İstemci IDE ile dağıtılır; `FLET_VIEW_PATH`/önbellek. |
| Flet 1.x'te engelleyen olaylar pencereyi dondurur | Derleyici olayları her zaman asenkron üretir; engelleyen işler döngü dışına. |
| Telefon/web paketleme araçları ağır (GB'lar) | Masaüstü varsayılan; telefon/web "gelişmiş paketleme", IDE yönetir. |
| Godot motoru büyük, ayrı hata ayıklayıcı | İsteğe bağlı indirme; hata ayıklama köprüsü ayrı alt proje. |
| Ekran bloklarında keyfi kod tasarımcıyı imkânsız kılar | Ekran sözdizimi baştan kısıtlı (§8.3). |
| Türkçe büyük/küçük harf ve UTF-8 bayt sütunları | Kendi katlama tablosu; bayt sütun tablosu; konum testleri. |
| Modeller TYD bilmez, Kodi yanlış kod yazar | Örnekli kılavuz + denetleyici + düzeltme turu. |
| Küçük çekirdek ekipler (Flet) | Apache-2.0/MIT lisanslar, ince katman sayesinde motor değiştirilebilir. |
