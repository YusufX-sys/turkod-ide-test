# TYD Oyun Alanı, 2D (10. alt proje, ilk dilim): Tasarım

Tarih: 2026-12-03. Dayanak: temel tasarım §9 ve §9.1 (Godot, GDScript üretimi).

## Örnek

```
kullan oyun

oyun.ekran("Topu Yakala", genişlik: 800, yükseklik: 500, arka: "lacivert")
sepet = oyun.kare(400, 460, genişlik: 120, yükseklik: 20, renk: "turuncu")
top = oyun.daire(400, 0, yarıçap: 15, renk: "sarı")
puan = 0
yazı = oyun.yazı("Puan: 0", 20, 20, boyut: 28)

komut her_kare(süre):
    eğer oyun.tuş("sol"):
        sepet.x = sepet.x - 400 * süre
    eğer oyun.tuş("sağ"):
        sepet.x = sepet.x + 400 * süre
    top.y = top.y + 250 * süre
    eğer top.çarpıştı_mı(sepet):
        puan = puan + 1
        yazı.metin = "Puan: " + puan
        top.git(rastgele(20, 780), 0)
    eğer top.y > 520:
        top.git(rastgele(20, 780), 0)
```

## Kurallar

- `kullan oyun [olarak ad]` programı oyun yapar: GDScript'e çevrilir, Godot 4'te çalışır.
  Aynı programda pencere, yapay zekâ ve Python kapısı olmaz (TYD0518).
- Programın en dış kodu oyun açılınca bir kez çalışır (sahneyi kurar).
- Olay komutları (adlarıyla tanınır): `komut her_kare(süre):` her karede (süre: saniye),
  `komut tuşa_basılınca(tuş):` bir tuşa basılınca (tuş: "sol", "boşluk", "a" ...).
- Nesnelerin özellikleri değer gibi okunur ve verilir: `top.x = top.x + 5`.
- Sayılar, yazılar, listeler ve hatalar TYD'nin her yerdeki anlamıyla aynıdır
  (`7 / 2 = 3.5`, listeler 1'den). Hata olunca oyun durur ve satırıyla Türkçe söylenir.

## Oyun API'si (ilk dilim)

| Ad | Ne yapar |
|---|---|
| `ekran(başlık, genişlik:, yükseklik:, arka:)` | Pencere başlığı, boyutu, arka plan rengi |
| `kare(x, y, genişlik:, yükseklik:, renk:)` | Dikdörtgen nesne (x, y: ortası) |
| `daire(x, y, yarıçap:, renk:)` | Daire nesne |
| `resim(dosya, x, y, ölçek:)` | Resim nesnesi (programın klasörüne göre) |
| `yazı(metin, x, y, boyut:, renk:)` | Yazı nesnesi (x, y: sol üst) |
| `tuş(ad)` | Tuş basılı mı |
| `genişlik()`, `yükseklik()` | Ekranın boyutu |
| `bitir()` | Oyunu kapatır |

Nesne: özellikler `x`, `y`, `açı`, `görünür`, `renk`, `metin`; yöntemler `git(x, y)`,
`hareket_et(dx, dy)`, `çarpıştı_mı(nesne)`, `ekranda_mı()`, `sil()`.

## Uygulama

- `tyd/gdscript_uretici.py`: denetlenmiş ağaç → `main.gd` (program değerleri betik değişkeni,
  komutlar işlev, `hesapla` işlev, olay komutları `_process` / `_unhandled_input`).
- `tyd/kitaplik/oyun/tyd.gd`: TYD değer anlamı (yazıya çevirme, toplama, bölme, 1'den sayılan
  listeler, Türkçe hatalar, satır izleme) ve oyun API'si. Godot sınıflarının adları ASCII'dir;
  Türkçe adlar bir tabloyla eşlenir.
- IDE: `hazirla` Godot projesini (project.godot, main.tscn, main.gd, tyd.gd) çalıştırma
  klasöründe kurar; dönen Python kodu Godot'u başlatıp çıktısını aktarır. Godot'un yeri:
  `TYD_GODOT` ortam değişkeni, PATH, TürKod veri klasöründeki `godot/` (motoru indirip yöneten
  parça sonraki dilimde).

## Bu dilimde yok

Fizik motoru, sesler, kamera, sprite animasyonları, karo haritalar, sahne geçişleri, 3D,
gerçekçi grafik kalıpları, motoru indirme, oyunu EXE'ye dönüştürme (dışa aktarma şablonları),
hata ayıklayıcı köprüsü.

## İkinci dilim: fizik ve ses (2026-12-03)

- **Fizik (Godot'un fizik motoru):** `kare`, `daire`, `resim`'e `fizik: "dinamik" | "sabit" |
  "karakter"` ve `kütle`, `sekme`, `sürtünme`. Nesne bir RigidBody2D / StaticBody2D /
  CharacterBody2D'nin içine konur (görünüm gövdenin çocuğu); `x`, `y`, `git` gövdeye uygulanır
  (dinamik gövde ışınlanır).
  - Nesne: `hız_x`, `hız_y` özellikleri; `it(x, y)` (dinamik), `yerde_mi()` (karakter).
  - Oyun: `yerçekimi(g)` (varsayılan 980), `duvarlar()` (ekranın dört kenarına görünmez sabit duvar).
  - Karakterler her fizik adımında (`_physics_process` → `T.fizik_adimi`) yerçekimi alıp
    `move_and_slide` ile hareket eder.
  - Olay: `komut çarpışınca(a, b):` dinamik ve karakter nesneler bir şeye ilk değdiğinde
    (b duvarsa `yok`).
- **Ses:** `oyun.ses(ad_ya_da_dosya, düzey:)`, `oyun.müzik(dosya, düzey:)` (döngüde),
  `oyun.müzik_durdur()`. Hazır sesler dosyasız, çalışırken sentezlenir: zıplama, para,
  patlama, tık, başarı, hata. Dosyalar .wav / .ogg / .mp3 (programın klasörüne göre).
  Noktalı değer dosya sayılır ve denetlenmez; noktasızsa hazır ses adı denetlenir.
- Godot'un 32 bitlik konum/hız değerleri 0.01'e yuvarlanarak TYD'ye verilir.

## Üçüncü dilim: Godot'u indirip yönetme (2026-12-03)

- `turkod_ide/godot_yoneticisi.py`; komutlar: TürKod Kabuğu'nda `godot kur | durum | kaldır`,
  terminalde `turkod godot ...`. Godot yokken oyun çalıştırılırsa bu komut söylenir.
- Sürüm sabit: `SURUM = "4.6.2-stable"`. Paket Godot'un GitHub sürüm sayfasından
  (`platform_katmani.godot_paketi`: win64 / linux x86_64-arm64 / macos universal) indirilir,
  aynı sayfadaki `SHA512-SUMS.txt` ile doğrulanır; tutmazsa kurulmaz. Zip dışına yazan yol
  reddedilir. Yer: `<veri klasörü>/godot/`; sisteme kurulum ve PATH değişikliği yoktur.
- `TYD_GODOT_ADRES` indirme adresini değiştirir (ayna / deneme sunucusu, `{dosya}` içerir).
- Testler yerel bir HTTP sunucusuyla çalışır (internete çıkılmaz): `tests/test_godot_yoneticisi.py`.

## Dördüncü dilim: oyunu EXE'ye dönüştürme (2026-12-03)

- `tyd_exe._oyun_exe`: geçici klasörde Godot projesi (`oyun_projesi_yaz`, dosya yolu kökü boş:
  oyun dosyaları EXE'nin yanında aranır) + `export_presets.cfg`; `godot --headless
  --export-pack <hedef> oyun.pck` (şablon gerektirmez). Çıktı `<ad>/`: `<ad>.exe` +
  `<ad>.pck` (Godot yanındaki aynı adlı .pck'yi açar) + `oyun.resim/ses/müzik`'teki düz
  dosyalar. macOS: `.app` paketi, paket `Contents/Resources/Godot.pck`.
- Çalıştırıcı: kuruluysa Godot'un dışa aktarma şablonu (`godot şablon`: ~1.25 GB .tpz bir kez
  indirilir, SHA-512 doğrulanır, yalnızca bu sistemin çalıştırıcısı saklanır, paket silinir);
  yoksa Godot'un kendisi (164 MB, başlıkta "(DEBUG)"; TürKod bunu söyler ve `godot şablon`u önerir).
- Bu dilimde yok: oyunun kendi simgesi (Windows'ta rcedit gerekir), web ve telefon dışa aktarma.

## Dilim 5: kamera, karo harita, animasyon, sahneler (2026-12-03)

- `oyun.kamera(nesne, yakınlık:)` nesneye bağlı bir Camera2D kurar (yumuşak izleme);
  `oyun.kamera()` kaldırır. `oyun.dünya(g, y)` kamera sınırlarını ve `duvarlar()`ın
  çevrelediği alanı belirler (harita kendiliğinden dünya olur).
- `ekrana_sabit: doğru` (kare, daire, resim, yazı): nesne bir CanvasLayer'a konur, kamera
  taşımaz (puan yazısı). Fizik alamaz. `ekranda_mı` kamerayı hesaba katar.
- `oyun.karo(harf, renk: | resim:, fizik: "sabit" | "yok" | "dinamik")`, `oyun.harita(liste
  ("....", "####"), boyut: 40)`, `oyun.karolar(harf)` → o harften kurulan, silinmemiş
  nesneler. `#` hazırdır (kahverengi, sabit); `.` ve boşluk boş yerdir.
- Animasyon (yalnızca resim nesnesi): `animasyon_ekle(ad, liste(resimler), hız: 8)`,
  `oynat(ad)`, `durdur()`; özellik `ters` (yatay çevirme). Dokular `T.doku` ile bir kez yüklenir.
- Sahneler: `oyun.sahne("ad", geçiş: "kararma" | "yok")` nesneleri, duvarları, kamerayı ve
  ekrana sabit katmanı siler (müzik sürer), sonra girdisiz `ad` komutunu çalıştırır
  (main.gd `tyd_sahne`). Denetçi: komut yoksa ya da girdi istiyorsa TYD0521. Silinmiş bir
  nesneye erişim Türkçe hata verir (`T.silinmis_mi`). `oyun.sahne_adı()`.
- EXE: oyunda yazılan ve programın klasöründe bulunan her dosya adı (animasyon listeleri,
  karo `resim:` dahil) EXE'nin yanına kopyalanır.
- Sınama: `tests/tyd/test_oyun.py` (denetim, dosya toplama, Godot headless: harita, karolar,
  sahne geçişi, kamera, animasyon).

## Simge (2026-12-04)

- Godot projesine TürKod program simgesi konur: `simge.ico` (`config/windows_native_icon`,
  Windows) ve `simge.dat` (PNG baytları; Linux/macOS'ta `Oyun._init` `DisplayServer.set_icon`
  ile verir; `.png` olsaydı Godot dokuya çevirir, ham dosya pakete girmezdi).
- `oyun.ekran(..., simge: "kedi.png")` çalışırken pencere simgesini değiştirir.
- EXE (Windows + şablon kurulu): `--export-pack` yerine `--export-release`, preset'te
  `custom_template/release`, `application/modify_resources`, `application/icon`,
  `product_name` / `file_description`. Godot 4.6 PE kaynaklarını kendisi yazar (rcedit
  gerekmez); PNG simgeyi .ico'ya kendisi çevirir. Simge sırası: EXE penceresinde seçilen,
  `oyun.ekran(simge:)`, TürKod simgesi. Şablon yoksa EXE simgesi değişmez (uyarı).
- macOS (.app, icns) ve Linux'ta EXE simgesi değişmez; yalnızca pencere simgesi.

## Açılışta Godot görünmez (2026-12-04)

- project.godot: `boot_splash/show_image=false`, zemin TürKod laciverti; `config/name` ve pencere
  boyutu `oyun.ekran(...)` düz değerlerinden; `config/icon` (PNG) + `config/windows_native_icon`.
- Pencere küçültülmüş açılır (`window/size/mode=1`, ortalanmış); `tyd_oyun.gd` ikinci karede
  pencereyi açar. Godot ekran dışı konumu ekranın köşesine çektiği için bu yol seçildi.
- Başlık `DisplayServer.window_set_title` ile yazılır (Window.title geliştirme sürümünde
  " (DEBUG)" ekler); Godot açılışta başlığı yeniden yazdığı için ilk 10 karede ve 0,5 sn'de de.
- Ölçüm (Windows, Godot 4.6.2 editör ikilisi): pencere ~1,5-2 sn'de ilk kez görünür ve o anda
  başlık "Topu Yakala", simge TürKod'unki. Küçültülmüş evrede (~0,5 sn) görev çubuğu düğmesinde
  kısa süre Godot'un başlığı olabilir.


## Canlı önizleme (2026-12-24)

Oyunlar da Canlı Önizleme panelinde çalışır; F5'e basmadan, yazdıkça görünür ve oynanır.

- **Gerçek motor, görünmeden.** Oyun önizlemede de Godot'ta çalışır (fizik, ses, 3D F5'tekiyle
  aynı). Ayrı bir yorumlayıcı yazılmadı: iki motorun davranışı zamanla ayrılırdı. `--headless`
  kullanılamaz (görüntü üretmez); pencere küçültülmüş ve odaksız açılır, Windows'ta ilk
  göründüğü anda gizlenir (`tyd_oyun_onizleme.py` içindeki başlatıcı). Linux/macOS'ta motor
  görev çubuğunda / Dock'ta küçültülmüş durabilir.
- **Motor bir kez açılır.** Açılış ~3 sn; kod değişince yalnızca `main.gd` metni gönderilir ve
  oyun kendi `SubViewport`'unda yeniden kurulur (1 saniyenin altında). `T.sifirla()` önceki oyunun
  statik değerlerini siler.
- **Bağlantı:** panel 127.0.0.1'de rastgele kapı açar, motora kapıyı ve tek kullanımlık anahtarı
  ortam değişkeniyle verir. Motor → panel: JPEG kare ve JSON durum; panel → motor: satır satır
  JSON (oyun, tuş, duraklat, ses, ölçü). Kare, önceki kare alınınca ve en çok 30/sn yollanır;
  değişmeyen kare yollanmaz. Bağlantı kopunca motor kapanır.
- **Yalnızca doğru kod gider.** Kodda hata varken son doğru oyun oynamaya devam eder. Yalnızca
  boş satır / açıklama eklendiyse oyun baştan başlamaz.
- **Yazarken rahatsız etmez:** ses kapalı başlar (düğmeyle açılır), klavye ancak oyuna
  tıklanınca oyuna geçer, rekor dosyaları asıl oyununkinden ayrı klasördedir.
- **Hatalar:** çalışma hatası satırıyla şeritte görünür, motor açık kalır. 6 sn kare çizilemezse
  bitmeyen döngü sayılır: satır söylenir, motor kapanır, kod değişince yeniden açılır.
- **Bekleme:** duraklatınca, TürKod simge durumundayken ve oyun F5 ile kendi penceresinde
  oynanırken önizleme durur.
- Godot kurulu değilse panelde **Oyun motorunu kur** düğmesi vardır (`turkod godot kur`).
  Kurulum sürerken `<veri>/godot.kuruluyor` kilidi durur: ikinci kurulum başlamaz, hangi
  sekmeden bakılırsa bakılsın "Kuruluyor…" görünür, yarıda kalırsa düğme geri gelir.
- **`godot` köprüsü kullanan oyun kendiliğinden çalışmaz.** Köprü motorun kendi komutlarını
  çağırabilir (ör. `OS.shell_open`): Python gerektiren programlar gibi **Önizlemede çalıştır**
  düğmesiyle, her seferinde yeni açılan motorda çalışır.
- Ölçüm (4 çekirdek, Radeon R5 M430): oynarken bir çekirdeğin ~%29'u, dururken ~%4'ü; ~190 MB.
- Oyun değişince baştan başlar; pencereli programlardaki gibi değer koruma yoktur.

## Hız: türü kesin değerlerde düz GDScript (2026-12-26)

- Neden: GDScript'te işlev çağrısı bir toplamadan ~20 kat pahalı; eski üretici her işlemi bir çağrıyla yazıyordu.
- `tyd/gd_turler.py`: bütün programı gezen tür çıkarımı. Tür yalnızca her yolda kesinse kullanılır; tam
  sayıların sınırı da izlenir (64 bite sığmayabilen işlem `T.topla` / `T.carp` ile kalır).
- `tyd/gd_hizli.py` (`HizliUretici`): kesin türlerde `a + b`, `t.position.x`, `l[i - 1]`, `kayıt.d["can"]`;
  gerisi `GdUretici`'nin (yavaş yol) aynısı. `gdscripte(..., hizli=False)` yavaş yolu üretir.
- Çalışan satır ve "durdu / bekleyen hata" bilgisi main.gd'nin `_st` ve `_dur` değişkenlerinde
  (`T.satir_al`, `T._dur_yaz`); hata verebilen deyimden sonra `if _dur: return`.
- Sayının anlamı yalnızca tyd.gd'dedir; `_hesap`, `_ondalik` ve `_karsilastir` düz işlemi ancak sonucu kesin
  aynıysa yazar. Birbirine çok yakın ondalıkların karşılaştırması (`YAKIN`, `UZAK`), 0'a çok yakın çıkan toplama
  ve çıkarma (0.3 - 0.1 - 0.2), çok büyük ondalıklı sonuç ve ondalıkla `%` hep `T.az`, `T.cikar`, `T.carp`,
  `T.kalan` ile yapılır. Ondalık değişken GDScript'te `float` diye tanımlanmaz: çok büyük tam sayı da tutabilir.
- Yeni oyun komutu ya da olayı eklenince: `gd_turler`'deki tablolarda yoksa cevabı ve girdileri "bilinmiyor"
  sayılır, yani doğru ama yavaş yol kullanılır. Nesne silen ya da fizik kuran yeni komut `_ZARARSIZ`'a yazılmaz.
- Sınama: `tests/tyd/test_oyun_hiz.py` (tuzak programlar, rastgele programlar: hızlı yol = yavaş yol = Python).
