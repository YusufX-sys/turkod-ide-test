# TYD: kalan eksikler (2026-12-04)

## Python gerektiren programların EXE'si

- `tyd_exe._python_programi`: `kullan`, yapay zekâ, hazır kitaplık ya da Python kapısı
  içeren (oyun olmayan) program `tyd_dili.python_paketi_hazirla` ile Python'a çevrilir ve
  TürKod'un EXE dönüştürücüsüne (`exe_donusturucu.exe_yap(..., tyd={...})`, PyInstaller)
  verilir. EXE'nin giriş kodu çalıştırıcı şablonudur; şablon `_tyd_calisma`'yı içe aktarır.
- Yalnızca kullanılan kitaplıklar pakete girer (`_tyd_yapay_zeka` scikit-learn/scipy getirir).
  Çalıştırıcı şablonu ursina'ya değindiği için PyInstaller panda3d, numpy, scipy, PIL'i de
  toplar; Python kapısı yoksa bunlar `--exclude-module` ile dışarıda kalır (saat örneği:
  176 MB → 68 MB, 27 MB'ı oynatıcı).
- Pencereli program: klasörlü EXE, `pencere="yok"`; oynatıcı `tyd_oynatici/` altına
  kopyalanır (`platform_katmani.tyd_oynatici_paketi`), `_tyd_arayuz_baslat(ekran, None, None)`
  onu EXE'nin yanında bulur.

## Önizleme panelinde Python

- `onizleme()` bu programlar için `calistirilabilir: True` döner; yazarken çalıştırılmaz
  (yan etki: dosya, internet). Paneldeki "Önizlemede çalıştır" `tyd_onizleme_hazirla`'yı çağırır:
  program geçici klasöre hazırlanır, panel `python onizleme.py`'yi kendisi başlatır.
- Panel kipi (`_tyd_arayuz_baslat(ekran, "-", dizin)`): ekran `\x01TYD ` önekli JSON satırı
  olarak stdout'a, olaylar stdin'den; `yazdır` düz satır kalır. `girdi()` panelde Türkçe hata.
  `UzakEkran(veri, gonder)` olayları sürecin stdin'ine yazar.

## yz.sohbet

- TürKod'da: arka uç `POST /tyd_sohbet` (yalnızca 127.0.0.1), her açılışta üretilen ve
  ortam değişkeniyle (`TYD_SOHBET_ADRES`, `TYD_SOHBET_ANAHTARI`) yalnızca alt süreçlere
  verilen anahtarla; Ayarlar'daki "sohbet" görevi ve modeli kullanılır (`_ai_api_cagri`,
  `gecmis_listesi`). API anahtarları programa verilmez.
- TürKod dışında (EXE): `127.0.0.1:11434` Ollama; yoksa Türkçe ileti.

## Web sayfası

- `tyd_web.web_yap` (`turkod web <dosya> [--ac]`, Çalıştır → Web Sayfası Yap (TYD)):
  ara temsil `lib/web_programi.dart`'a gömülür, `flutter build web -t lib/web_giris.dart
  --no-web-resources-cdn` (internetsiz çalışır), `<base href="./">` (alt klasörde de açılır).
  Python gerektiren programlar ve oyunlar dönüştürülmez. Derleme klasörü kalıcı
  (`<veri>/tyd_derleme/web`). Şablona `web/`, `simge.png` ve web Dart dosyaları eklendi.

## 3D (kullan oyun3b)

- `tyd_oyun3b.gd`: `Oyun3B` 2D `Oyun`'dan türer (pencere davranışı, tuş, yazı, ses ortak);
  gökyüzü, yönlü ışık (gölgeli), kamera; `küp`, `küre`, `zemin`, `kamera(x, y, z, bak:)`,
  `kamera_izle(nesne)`. `nesne3b`: x/y/z, dönüş_x/y/z, renk, görünür; git, hareket_et,
  döndür, çarpıştı_mı (küre yaklaşımı; zemine değme), sil. Fizik yok.
- Denetçi `OYUN_ALANLARI = ("oyun", "oyun3b")`; GDScript üretici `O3.Oyun3B.new(self)`.

## Yapılmayanlar

- Görsel tasarımcı (ayrı iş). Telefon: Android SDK bu bilgisayarda yok; iOS için Mac gerekir.
- 3D fizik, resim/ses üreten modeller.
