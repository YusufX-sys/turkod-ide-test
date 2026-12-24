# TYD Çekirdeği (2. alt proje): Tasarım

Tarih: 2026-11-30 · Durum: Taslak (onay bekliyor)
Üst belge: `2026-11-30-tyd-dili-temel-design.md` (§6.2, §7, §8, §11, §13.4, §15).
Bu belge üst belgeyle çelişirse, gerekçesi yazılı olan bu belge geçerlidir (§9 "Sapmalar").

## 1. Amaç

`.tyd` dosyaları TürKod IDE'de yazılabilsin, denetlensin, çalışsın ve hata ayıklansın.
Bu aşamanın dili **konsolda çalışan, ekransız** çekirdektir: değerler, hesaplanan değerler,
koşullar, döngüler, işlevler, listeler, modüller, Türkçe hata iletileri. Ekran öğeleri
(`pencere`, `düğme` ...), stil, bağlantılar ve `sor` sonraki alt projelerdedir; çekirdek
bunların sözcüklerini **ayırır** (kullanıcı adı yapılamaz) ama işlemez.

**Bitti sayılma ölçütü:** IDE'de bir `.tyd` sekmesinde §4'teki örnek program yazılır,
canlı denetimde hatalar Türkçe görünür, Ctrl+R ile çalışır, kesme noktasında durur,
yazım hatasında "şunu mu demek istediniz" önerisi çıkar; `.tyd` ↔ `.trpy` birbirini içe
aktarır.

## 2. Kapsam

### Var
- Değer tanımlama ve değiştirme (`=`), program düzeyi değerler, işlev içi yerel değerler.
- `hesapla` (salt okunur, her okunuşta yeniden hesaplanır; atama ve döngü derleme hatası).
- Sayı, yazı, mantık (`doğru`/`yanlış`), `yok`, liste.
- İşlemler `+ - * / %`, karşılaştırma `= <> < > <= >=`, mantık `ve veya değil`.
- `eğer / değilse eğer / değilse`, `N kez tekrarla`, `L içindeki her x için`, `koşul iken`,
  `dur`, `sonraki`.
- `komut ad(girdiler):` / `ver` (dönüş türü yazılmaz; dil kendisi çıkarır).
- Yerleşik işlevler (§3.6), liste yöntemleri.
- `yazdır` (deyim), `girdi(...)` (işlev).
- `kullan "dosya"` ile `.tyd` / `.trpy` / Python modülü içe aktarma.
- Teşhisler (§5), "şunu mu demek istediniz", ASCII/Türkçe harf toleransı.
- Kayıpsız sözdizimi ağacı, kanonik biçimlendirici.
- Python'a satır korumalı üretim, çalışma kitaplığı, IDE bağdaştırıcısı (`tyd`), hata
  ayıklayıcı, `turkod dosya.tyd` ve çift tıklama dosya ilişkisi (üç sistem).

### Yok (sonraki alt projeler)
Ekran ve olaylar (`tıklanınca`), stil/tema, `sözleşme`/`bağlantı`/`sor`, `test` blokları,
`izle`, sınıflar/kayıtlar, paket yöneticisi, öğrenme kipi, Kodi desteği, EXE'ye dönüştürme
(çalışabilir ama sınanmaz), Dart/Godot hedefleri.

## 3. Dil (çekirdek)

### 3.1 Sözcük kuralları
- Dosya UTF-8; BOM atılır; metin NFC'ye normalleştirilir. CRLF kabul edilir.
- **Girinti:** yalnızca boşluk; sekme → `TYD0003`. Blok, `:` ile biten satırdan sonra
  daha fazla girintiyle başlar (önerilen 4). Çıkıntı önceki bir düzeye denk gelmeli
  (`TYD0004`; en yakın düzeye oturtulup devam edilir).
- Parantez içinde satır sonu ve girinti yok sayılır.
- **Not:** `--` ve ardından boşluk ya da satır sonu; satır sonuna kadar. (`x --1` not değildir.)
- **Adlar:** harf ya da `_` ile başlar, harf/rakam/`_` ile sürer (Türkçe harfler dahil).
  Büyük/küçük harf duyarlı. Adlar NFKC'ye normalleştirilir.
- **Sayı:** `12`, `3.5`, `1_000`. Ondalık ayırıcı nokta; `3,5` yazılırsa `TYD0007`
  ("Ondalık için nokta kullanın: 3.5").
- **Yazı:** `"..."` (tek satır). Kaçışlar `\"`, `\\`, `\n`, `\t`. Kapatılmamış → `TYD0005`.
  Tek tırnak `'...'` → `TYD0006` ("Yazıları çift tırnakla yazın").
- **İşaretler:** `( ) , . : + - * / % = <> < > <= >=`. `==` → `TYD0101`, `!=` → `TYD0102`
  (öneri `<>`). `[ ] { }` → `TYD0103` ("Liste için liste(...) yazın").

### 3.2 Ayrılmış sözcükler
Çekirdekte işleyenler:
`eğer değilse iken kez tekrarla içindeki her için dur sonraki komut ver hesapla
kullan olarak ve veya değil doğru yanlış yok yazdır`

Gelecek için ayrılmış (kullanılırsa `TYD0204`: "Bu sözcük TYD'de ileride kullanılacak"):
`pencere stil tema öğe canlandır tıklanınca sözleşme bağlantı sor beklerken gelince olmazsa
önizleme izle`

Ekran öğelerinin adları (`yazı`, `düğme`, `giriş`, `satır`, `kutu` ...) ve uzak çağrıdaki
`sonuç`, `hata` gibi sık kullanılan kelimeler **ayrılmaz**: bağlama bağlı sözcüklerdir,
yalnızca kendi bloklarının (pencere, `sor`) içinde anlam kazanır. (Uygulama sırasında
değişti: bu kelimeler en sık kullanılan değişken adlarıdır.)

Tür adları (yalnızca tür yerinde anlamlı, başka yerde ad olabilir): `sayı yazı mantık liste
herhangi`. Not: `yazı` hem tür adı hem gelecekteki öğe adıdır; tür yerinde tür, deyim başında
ayrılmış sözcüktür.

**ASCII yazım:** Ayrılmış sözcüklerin Türkçe harfsiz biçimleri (`eger`, `degilse`, `icin`,
`dondur` ...) **kabul edilir** ve aynı anlama gelir; biçimlendirici kanonik Türkçe yazıma
çevirir; denetim bir kez bilgi düzeyinde ipucu verir (`TYD0901`). Kullanıcı adlarında
ASCII katlama yoktur; yalnızca öneri için kullanılır.

### 3.3 Dilbilgisi (özet)
```
program     := { deyim }
deyim       := basit SATIR | blok
basit       := atama | hesapla | yazdir | ver | "dur" | "sonraki" | kullan | ifade
atama       := hedef "=" ifade                       -- hedef: ad | ad "." ad
hesapla     := "hesapla" AD "=" ifade
yazdir      := "yazdır" ifade { "," ifade }
ver         := "ver" [ ifade ]
kullan      := "kullan" YAZI [ "olarak" AD ]
blok        := eger | tekrar | her | iken | komut
eger        := "eğer" ifade ":" govde { "değilse" "eğer" ifade ":" govde } [ "değilse" ":" govde ]
tekrar      := ifade "kez" "tekrarla" ":" govde
her         := ifade "içindeki" "her" AD "için" ":" govde
iken        := ifade "iken" ":" govde
komut       := "komut" AD "(" [ girdi { "," girdi } ] ")" ":" govde
girdi       := AD [ ":" TUR ] [ "=" ifade ]
govde       := SATIR GİRİNTİ { deyim } ÇIKINTI
ifade       := Pratt; öncelik (düşükten yükseğe):
               veya < ve < değil < karşılaştırma < + - < * / % < tekli - < çağrı/üye
```
- Karşılaştırmalar zincirlenmez (`1 < x < 5` → `TYD0105`).
- `ve` ile `veya` aynı düzeyde parantezsiz karışırsa → `TYD0106` ("Hangisinin önce
  yapılacağını parantezle belirtin").
- `=` ifade içinde karşılaştırmadır; deyim başında hedefe atamadır. Koşulda atama olmaz.
- `tekrar`/`her`/`iken` satırları ifadeyle başlar; çözümleyici satırı satır sonundaki
  anahtar sözcüklere (`kez tekrarla :`, `için :`, `iken :`) bakarak sınıflar.

### 3.4 Değerler ve kapsam
- Program düzeyinde ilk atama bir **program değeri** tanımlar.
- İşlev içinde, program değeriyle aynı adlı atama **program değerini değiştirir**
  (üretici `global` yazar). Programda olmayan bir ada işlev içinde atama **yerel** değer
  tanımlar. Girdiler yereldir.
- Tanımlanmadan okunan ad → `TYD0201`. Aynı adla iki işlev → `TYD0205`.
- Program değerinin işlevde gölgelenmesi mümkün değildir (bilinçli: tek kural, sürpriz yok).

### 3.5 Hesaplanan değerler
- `hesapla ad = ifade`: program düzeyinde; ifade yan etkisiz olmalı (işlev çağrısı
  yalnızca yerleşik saf işlevler ve kullanıcı işlevleri; `yazdır`/`girdi` yasak → `TYD0402`).
- Atama → `TYD0401`. Döngüsel bağımlılık → `TYD0403` ("`a`, `b`'ye; `b` de `a`'ya bağlı").
- Çalışma: her okunuşta yeniden hesaplanır (tutarlı; önbellek yok). Arayüz alanı tepkisel
  güncellemeyi bu bağımlılık grafiğinin üstüne kuracak.

### 3.6 Türler ve yerleşikler
- Türler: `sayı`, `yazı`, `mantık`, `liste`, `yok`, `herhangi` (bilinmeyen; denetlenmez).
- Çıkarım: yerel, iki yönlü; tür yalnızca işlev imzasında isteğe bağlı yazılır.
  Kesin uyumsuzluklar derleme hatasıdır (ör. `yazı - sayı` → `TYD0301`; `eğer` koşulu
  mantık değil → `TYD0302`; çağrıda girdi sayısı → `TYD0303`; `verir sayı` ama yazı
  döndürüyor → `TYD0304`). Belirsizlikte `herhangi` (hata yok).
- `+`: iki yan sayı → toplama; en az bir yan yazı → birleştirme (sayı yazıya döner).
  `liste + liste` → birleştirme.
- **Sayılar:** tek tür. `7 / 2 = 3.5`. Yazıya dönüşte tam değerler `.0`suz, kayan nokta
  gürültüsü 12 anlamlı basamağa yuvarlanır (`0.1 + 0.2` → `0.3`). Sıfıra bölme →
  çalışma hatası "Sıfıra bölünemez".
- **Mantık yazımı:** `doğru` / `yanlış`; `yok`.
- **Yerleşik işlevler:** `uzunluk(x)`, `liste(...)`, `sayıya(x)`, `yazıya(x)`,
  `girdi(soru)`, `rastgele(a, b)` (tam sayı, uçlar dahil), `aralık(a, b)` (a..b dahil),
  `yuvarla(x, basamak=0)`, `mutlak(x)`, `en_büyük(...)`, `en_küçük(...)`, `toplam(liste)`.
  (2026-12-23) `yuvarla` okuldaki gibidir: yarım yukarı (2.5 → 3, 2.675 → 2.68); `aralık`
  ondalıklı adım alır; tam çıkan bölme (`6 / 2`) tam sayıdır, sıra ve adet olarak kullanılır;
  tam sayı 64 bite sığmazsa EXE, önizleme ve oyunda ondalık sonuca geçilir (Python'da kesin kalır).
- **Karşılaştırma ve sıralama** (2026-12-23): yazılar Türk alfabesine göre (a b c ç d ... ı i ...,
  büyük/küçük harf ayrımı yalnızca eşitlikte), tarihler zaman sırasına göre; `doğru = 1` yanlıştır.
  `eğer` / `iken` / `ve` / `veya` yalnızca doğru/yanlış alır (her hedefte aynı ileti).
- **Döngü** (2026-12-23): `liste içindeki her x için:` listenin o anki kopyasında gezer; gövdede
  ekleme/çıkarma gezintiyi bozmaz. Komutun varsayılan değeri her çağrıda yeniden hesaplanır.
- **Liste yöntemleri:** `.ekle(x)`, `.çıkar(x)`, `.içerir(x)`, `.sırala()`, `.ters()`;
  `liste.öğe(i)` 1'den başlar (1-tabanlı; insanlar böyle sayar) — sınır dışı → "Listede
  5. öğe yok, listede 3 öğe var".
- **Yazı yöntemleri:** `.büyük()`, `.küçük()` (Türkçe ı/İ kuralıyla), `.böl(ayraç)`,
  `.içerir(x)`, `.değiştir(eski, yeni)`, `.kırp()`.

### 3.7 Modüller
- `kullan "hesap.tyd"` → `hesap` adıyla; `kullan "araç.trpy" olarak a`; `kullan "math"`
  (uzantısız ve yerel dosya yoksa Python modülü).
- `.tyd` modüllerinin tanımları denetlenir; `.trpy` ve Python modülleri `herhangi`
  (denetlenmez; ilk kullanımda bilgi ipucu `TYD0902`).
- Döngüsel `kullan` → `TYD0206`.

## 4. Örnek (bitti ölçütü programı)
```
-- puan örneği
puan = 0
hesapla iki_kat = puan * 2

komut selamla(ad):
    ver "Merhaba " + ad

3 kez tekrarla:
    puan = puan + 1

eğer iki_kat = 6:
    yazdır selamla("Ayşe"), "İki katı: " + iki_kat
değilse:
    yazdır "Beklenmedik"

aralık(1, 3) içindeki her sayı için:
    yazdır sayı * 10
```
Çıktı: `Merhaba Ayşe İki katı: 6`, `10`, `20`, `30`.

## 5. Teşhisler

- Veri: `Teşhis(kod, önem: hata|uyarı|bilgi, satır, sütun, bitiş_satır, bitiş_sütun,
  ileti, etiketler: [(aralık, metin)], notlar: [str], öneriler: [(aralık, yeni_metin,
  açıklama)])`. Sütunlar karakter (IDE'nin istediği), 1 tabanlı.
- Aralıklar: `TYD00xx` sözcük, `01xx` sözdizimi, `02xx` ad, `03xx` tür, `04xx` hesaplanan,
  `09xx` bilgi.
- **Ton:** birinci tekil, sıcak, saygılı; "geçersiz", "illegal", "hata kodu" yok.
  Örnek: `3. satırda "sonuc" adında bir şey bulamadım. "sonuç" mu demek istediniz?
  (1. satırda tanımladınız)`.
- Öneri: Damerau-Levenshtein ≤ max(1, uzunluk/3), Türkçe katlanmış ve ASCII katlanmış
  karşılaştırma; adaylar kapsamdaki adlar + ayrılmış sözcükler.
- Kurtarma: çözümleyici hatada `Hata` düğümü üretip senkron noktasına (satır sonu / blok)
  atlar; ad/tür denetimi `herhangi` ile art arda hatayı yutar. Her yanlış bir kez.
- Çalışma hataları (sıfıra bölme, liste sınırı, sayıya çevrilemeyen yazı ...) Türkçe ve
  `.tyd` satır numarasıyla gösterilir (mevcut çalıştırıcı hata yazıcısı + TYD ileti tablosu).
- `.tyd` için TürKod'a özgü uyarılar (anahtar kelime gölgeleme vb.) çalışmaz.

## 6. Mimari

```
turkod_ide/tyd/
  sozcuk.py       belirteçler (+ önemsizler: boşluk/not), GİRİNTİ/ÇIKINTI, ASCII anahtar eşleme
  agac.py         kayıpsız ağaç: Dugum(tur, cocuklar), Belirtec(tur, metin, onemsizler);
                  metne_dok(agac) == kaynak
  cozumleyici.py  özyinelemeli iniş + Pratt; olay listesi → ağaç; Hata düğümleri
  teshis.py       Teşhis, ileti tablosu (kod → Türkçe kalıp), öneri (mesafe, katlama)
  denetci.py      kapsam/ad çözümleme, hesaplanan bağımlılık grafiği, tür çıkarımı
  uretici.py      satır korumalı Python metni (bkz. §9)
  calisma.py      çalışma kitaplığı → çalışma klasörüne `_tyd_calisma.py` olarak yazılır
  bicimleyici.py  kanonik biçim; yalnızca önemsizlere dokunur
  turkce.py       Türkçe büyük/küçük harf, ASCII katlama
turkod_ide/diller/tyd_dili.py   Dil("tyd", "TYD", (".tyd",), "--", True, ...)
```
- Bağdaştırıcı arayüzü 1. alt projedekiyle aynıdır (`dogrula`, `pythona_cevir`,
  `ifade_cevir`, `bicimlendir`). `dogrula` `DogrulamaSonucu` döndürür; `hatalar` yalnızca
  `hata` önemindeki teşhislerdir, uyarı/bilgi `uyarilar` alanına eklenir (§7).
- Flutter: `diller.dart`'a `tydDili` (`.tyd`, `--`, renklendir **true**, denetle, çalıştır).
  Renklendirme bu aşamada **arka uçtan gelen anlamsal belirteçlerle** yapılır (yeni
  komut `anlamsal_belirtecler {kod, dosya}` → `[satır, sütun, uzunluk, tür]`); TürKod'un
  sözlük renklendiricisi `.tyd`'ye uygulanmaz.
- Yerel modüller: `_python_kodu_hazirla` `.tyd` için `kullan` edilen `.tyd`/`.trpy`
  dosyalarını çalışma klasörüne `.py` olarak derler (mevcut `yerel_modulleri_hazirla`
  genelleştirilir; uzantı listesi dil kaydından gelir).
- Hata ayıklayıcı ifadeleri (`ifade_cevir`): ifade TYD ifadesi olarak çözümlenir,
  bağlamdaki adlarla Python ifadesine üretilir.
- Kabuk (`turkod kabuk`) TYD desteklemez (sonraki).

## 7. IDE ve protokol değişiklikleri
- `syntax_kontrol` yanıtındaki `uyarilar` TYD teşhislerinden de dolar (önem: uyarı/bilgi),
  `öneriler` alanı eklenir (IDE şimdilik göstermeyebilir; protokol hazır).
- `dil_listesi` `tyd`'yi içerir; Flutter sabit tablosu güncellenir ve iki tablonun aynı
  olduğunu sınayan bir test eklenir (1. alt projeden ertelenen küçük konu).
- Yeni dosya menüsü: "Yeni TYD dosyası" (adsız `.tyd` sekmesi). Adsız TYD sekmesi için
  sekme yolu `untitled:tyd:N` (dil kaydı `untitled:tyd:` önekini `tyd` sayar).
- Dosya ilişkisi: `.tyd` üç sistemde (`platform_katmani` windows/linux/macos,
  `turkod.iss`, Info.plist) `.trpy` ile aynı biçimde.

## 8. Sınama
- `tests/tyd/` altında: sözcük, çözümleyici, denetçi, üretici, çalışma, biçimleyici,
  bağdaştırıcı, uçtan uca.
- **Altın testler:** `tests/tyd/ornekler/*.tyd` → beklenen teşhis metni ve beklenen çıktı
  (`*.beklenen`); güncelleme bayrağı ile yeniden yazılır.
- **Kayıpsızlık:** her örnek için `metne_dok(cozumle(x)) == x`.
- **Satır koruma:** her örnekte üretilen Python satır sayısı = kaynak satır sayısı ve
  her deyim kendi satırında (bdb ile kesme noktası testi).
- **Bozma testi:** geçerli örneklerden belirteç silme/ekleme/çoğaltma ile 2000 rastgele
  bozuk girdi (sabit tohum); çözümleyici asla çökmez, takılmaz, kayıpsız kalır.
  (Hypothesis yeni bağımlılık olduğundan kullanılmaz; `random` yeterli.)
- Teşhis ton testi: hiçbir iletide "geçersiz", "invalid", "error" geçmez.
- Arayüz: `integration_test/cok_dil_test.dart`'a `.tyd` senaryosu (çalıştır, Sorunlar).

## 9. Sapmalar (üst belgeye göre) ve gerekçeleri
1. **Python hedefi metin üretir, AST değil.** Üst belge §6.2 Python AST istiyordu. Mevcut
   çalıştırıcı, hata ayıklayıcı ve EXE metin dosyası derliyor; değiştirmeden kullanmak için
   üretici **satır korumalı metin** üretir: her TYD deyimi aynı numaralı Python satırına
   düşer; yardımcı kod aynı satıra `;` ile eklenir. Böylece bdb ve hata izleri doğru satırı
   gösterir. Sütun bilgisi zaten TYD'nin kendi denetiminden gelir (Python'un sütununa
   ihtiyaç yok). Bedel: üretici biraz daha dikkatli; satır koruma testleri bunu zorlar.
   AST'ye geçiş gerekirse yalnızca `uretici.py` değişir.
2. **Çalışma kitaplığı yükleme:** üretilen kod yardımcılara `_tyd_` önekli yerleşik adlarla
   erişir; `_tyd_calisma` modülü içe aktarılınca bunları `builtins`'e kaydeder. Çalıştırıcı
   ön kodu (`RUNNER_KODU`) program çalışmadan önce `_tyd_calisma`'yı **varsa** içe aktarır
   (TürKod programlarında dosya olmadığından etkisi yoktur). Böylece ilk satıra ek kod
   gerekmez ve içe aktarılan `.tyd` modülleri de yardımcıları görür.
3. **Hesaplanan değerler her okunuşta yeniden hesaplanır** (önbelleksiz); tepkisel graf
   arayüz alanında.
4. **Listeler 1'den sayılır** (`öğe(1)` ilk öğe) — üst belgede belirtilmemişti; hedef
   kitle için doğal sayma.

## 10. Uygulama sonrası değişiklik (2026-12-01, proje sahibinin kararı)
`işlev ad(ad: yazı) verir yazı:` / `döndür` yazımı yeni başlayanlar için fazla karmaşık
bulundu. Yerine: **`komut`** (TürKod kitabındaki "kendi komutunu yap" anlatımıyla aynı),
**`ver`** (sonucu ver), ve **dönüş türü yazılmaz** (dil kendisi çıkarır). Girdi türleri
(`ad: yazı`) isteğe bağlı olarak kalır; örneklerde ve kitapta türsüz biçim gösterilir.

## 11. Akıllı Düzelt TYD'de (2026-12-24)
- `turkod_ide/tyd_duzeltici.py` (motor) ve `turkod_ide/tyd/duzeltmeler.py` (öneri üreticileri).
  `ide_core.duzelt_kod` dosyanın diline göre TürKod ya da TYD düzelticisini seçer.
- **Kural: her öneri denenir.** Üretici programın düzeltilmiş hâlinin tamamını verir; motor onu yeniden
  çözümleyip denetler, yanlış azalmıyorsa atar. Sonunda konsol programı kısaca çalıştırılır
  (`girdi` yerine hazır cevaplar, 2,5 sn sınır).
- **Emin değilse dokunmaz.** Birden çok anlamlı düzeltme varsa (hesap parantezi, iç içe liste, belirsiz ad)
  kod değişmez, ne yapılacağı `anlat()` ile söylenir. Yeni bir üretici eklerken "başka ne kastedilmiş
  olabilir?" sorusunun cevabı varsa üretici susmalıdır.
- Pencereli programlar, oyunlar ve yapay zekâ / internet kullananlar çalıştırılmaz; dosya yazanlar için izin sorulur.
- Sınama: `tests/tyd/duzeltme_vakalari.py` (yanlış → doğru örnekleri, hiç dokunulmaması gerekenler) ve
  `tests/tyd/test_akilli_duzelt.py`. Testlerde `duzeltmeler.SIKI = True`: üreticideki iç yanlış gizlenmez.
