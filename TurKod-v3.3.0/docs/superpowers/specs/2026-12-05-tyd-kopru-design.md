# TYD Köprüsü (2026-12-05)

Amaç: diller arasındaki üç sorunu TYD'de çözmek.

1. **Sözleşme** — yabancı bir kitaplık Türkçe adlarla, çalışmadan önce denetlenerek kullanılır.
2. **Dışa aktarma** — TYD'de yazılan kitaplık Python / npm / Dart paketine dönüşür.
3. **Her yerde aynı kitaplık** — aynı TYD kitaplığı ve köprü EXE'de, web'de ve oyunda çalışır.

## 1. Köprü dosyası (`.tydk`)

```
-- colorsys için TYD köprüsü
köprü renk_dönüşümleri          -- Türkçe ad (kullan ... olarak verilmezse bu ad)
python colorsys                 -- hedef dillerdeki karşılıklar (3. adımda: javascript, godot, dart)

komut kym_den_tdp_ye(k: sayı, y: sayı, m: sayı) -> liste = rgb_to_hsv
komut al(adres: yazı, zaman_aşımı?: sayı = timeout) -> Yanıt = get
değer pi: sayı = pi

tür Yanıt = Response
    özellik metin: yazı = text
    özellik durum_kodu: sayı = status_code
    komut veri() -> herhangi = json
```

- Girdi: `ad[?|...][: tür][= yabancı_ad]`. `?` seçimli, `...` sınırsız. Tür verilmezse `herhangi`.
- `-> tür` dönüş (verilmezse `herhangi`); satır sonundaki `= ad` yabancı dildeki adı (verilmezse
  Türkçe adın kendisi). Türler: TYD türleri ve dosyadaki `tür` adları.
- Kullanım: `kullan "renkler.tydk" olarak renk`. `kullan python "math"` için TürKod'la gelen bir
  köprü varsa (`turkod_ide/tyd/kopruler/`) kendiliğinden kullanılır: Türkçe adlar açılır,
  çağrılar denetlenir. Yabancı (İngilizce) adlar da çalışmaya devam eder (eski programlar bozulmaz),
  ama denetlenmez.
- Denetçi: üye adı (öneriyle), girdi sayısı, adlı girdilerin adları, bilinen türlerde girdi türü,
  dönüş türü (köprü türlerinin üyeleri de), özellik atamaları. Teşhisler 06xx.
- Python'da çalışma: `_tyd_kopru(özet)` modülü saran bir vekil döndürür; Türkçe adı yabancı ada,
  Türkçe adlı girdileri yabancı adlara çevirir, dönen nesneyi köprü türüyle sarar, `liste`
  dönüşünde demeti listeye çevirir.

## 1b. Kendiliğinden çıkarma

- `turkod köprü python <modül>`: modül incelenir (`inspect`), imzalar ve tür ipuçları TYD türlerine
  çevrilir. Türkçe adlar TürKod'un 362 kitaplık tablosundan (`converter.MODUL_METOTLARI`) gelir;
  karşılığı olmayan ad olduğu gibi kalır ve dosyada işaretlenir.
- `turkod köprü dts <dosya.d.ts>`: TypeScript bildirimlerinden (`export function`, `export const`,
  `interface`/`class` üyeleri) `javascript` hedefli köprü. Türkçe adlar aynı tablolardan ters
  çevrilen sözcüklerle (bütün ad, yoksa sözcük sözcük) bulunur.

## 2. Dışa aktarma

`turkod dışa_aktar <kitaplık.tyd> --dil python|javascript|dart` — komutları paketin genel API'si olur.
Türkçe adların yanında ASCII takma adları da verilir (ç→c ...), başka ülkedeki programcı yazabilsin.
- Python: `pyproject.toml` + paket (çalışma kitaplığı içine gömülür), `pip install` ile kurulur.
- JavaScript: yeni TYD → JS üretici, ES modülü + `package.json`.
- Dart: mevcut Dart üretici, `pubspec.yaml` + `lib/<ad>.dart`.

## 3. Her yerde aynı kitaplık

- `kullan "kitaplık.tyd"`: Dart (EXE), oynatıcı/web (ara temsil yorumlayıcısı) ve oyun (GDScript)
  üreticilerinde de çalışır.
- Köprüde hedef başına karşılık: `python`, `javascript` (web), `godot` (oyun), `dart` (EXE), ve
  `tyd "yedek.tyd"`: başka karşılık olmayan hedefte bu TYD kodu çalışır.

### Yapılan (tyd/birlestir.py)

- Python dışı hedeflerde kitaplık programla **birleştirilir**: komutlar, değerler ve hesapla
  değerleri `kitaplık.ad` adıyla programa eklenir, `kitaplık.ad` kullanımları bu ada çevrilir
  (yerel adla gölgelenen hariç). İç içe kitaplıklar (`hesap.araç.iki_katı`) ve çember denetimi var.
  Programın ağacı kopyalanır; Python üreticisi asıl ağacı kullanmaya devam eder.
- Hedefler: `exe` (darta), `ara` (ara_temsil: oynatıcı, önizleme, web), `oyun` (gdscripte),
  `javascript` / `dart` (dışa aktarma). Köprü: hedefin kendi karşılığı varsa (oyun→`godot`,
  npm→`javascript`, Dart paketi→`dart`) köprü yerinde kalır ve üretici bağlar; yoksa `tyd` yedeği
  birleştirilir; ikisi de yoksa BirlestirmeHatasi ("köprüye tyd yedeği ekleyin"). Python'da `tyd`
  yedeği, köprünün Python karşılığı yoksa modül olarak yüklenir.
- `python_gerekir(agac, bilgi, hedef)`: EXE, web, önizleme ve pencereli çalıştırma bu kararla
  Python'a mı oynatıcıya mı gideceğini seçer (eskiden her `kullan` Python demekti).
- Bağlamalar: Godot `T.godot_nesnesi/çağır/al/ata` (tekil nesne ya da yeni nesne, `callv`/`get`/`set`);
  npm `import * as` + `T.kopru` vekil nesnesi (CommonJS default'una da bakılır), package.json
  bağımlılığı; Dart `import ... as _paketN` + her üye için dinamik çağrı işlevi (`TydKopruNesne`),
  pubspec bağımlılığı. EXE'de Dart paketleri bağlanmaz (oynatıcı şablonunun bağımlılıkları sabit):
  orada `tyd` yedeği çalışır.

## 4. Eksiklerin kapatılması (2026-12-05, ikinci tur)

- EXE'de Dart paketleri artık bağlanıyor: `exe_bagimliliklari` pubspec'e eklenir, `dart pub get`
  çalışır (yukarıdaki "EXE'de Dart paketleri bağlanmaz" notu geçersiz). Web sayfasında köprünün
  javascript karşılığı: index.html paketleri `import()` ile `window.__tydPaketler`'e yükler
  (npm adı → esm.sh), `tyd_oynatici/lib/web_kopru.dart` Türkçe adları bağlar.
- Kitaplıkta öğe, stil, tema (pencere olamaz): `kit.Kart(...)`, `stil kit.başlık`.
- Hazır kitaplıklar Dart'ta: `tyd_oynatici/lib/hazir_kitapliklar.dart` (`dosya`, `tarih`; Python'la
  aynı çıktı ve hata iletileri). `birlestir.DART_ALANLARI` / `dartta_alan(d, hedef)`: yalnızca `exe`
  ve `oynatıcı` hedeflerinde; önizleme (`ara`) kendiliğinden çalıştırmaz, web'de dosya yok.
  Yorumlayıcıda `TydNesne`, `tydAlanlar`, `tydCagirAdli` (hazır kitaplık komutlarına adlı girdi).
  `internet` (Dart HTTP'si eşzamansız) ve `veritabanı` (sqlite3 pub paketi gerekir) Python'da kaldı.
  (Güncel durum: `veritabanı` 2026-12-13 turunda dart:ffi ile, `internet` 2026-12-17 turunda eşzamansız olarak
  Python'suz çalışır oldu; `matematik` her hedefte, `dosya` ve `tarih` oyunda da var.)
- Köprü çıkarma: sözlük genişledi, edatlı kalıplar (-e/-den hâli, `…By…` → `…e_göre_…`; yumuşayan
  sözcükler çevrilmez). TypeScript: generic sınırı, aşırı yükleme birleştirme, statik üyeler
  (`Sınıf.üye`), get/set, enum, `type` takma adı, `const f: (x) => y`, çağrı imzalı nesne,
  `typeof f`; dışa açık olmayan ve birleşen arayüzler tek tür. 393 gerçek .d.ts ve 35 Python
  modülünde hatasız.
- Paketler: adlı girdiler (npm: son girdi nesne, `T.adliGirdiler`; Dart: seçimliler adlı), npm
  varsayılan nesnesi (hesapla getter, değer setter), Dart setter. `--lisans MIT --yazar --adres
  --paketle`: CHANGELOG/LICENSE, wheel, `npm pack`, `dart pub publish --dry-run`. Yayımlamaz.
