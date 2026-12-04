# TYD hazır kitaplıkları: Tasarım (2026-12-03)

## Hedef

Dosya, tarih, internet ve veritabanı işleri Python kapısına gerek kalmadan, denetlenen
Türkçe adlarla yapılabilsin. Yeni bağımlılık yok: yalnızca Python'un kendi modülleri
(`os`, `json`, `datetime`, `urllib`, `sqlite3`); Windows, Linux ve macOS'ta aynı çalışır.

## Kullanım

```
kullan dosya          # oku yaz ekle satırlar var_mı sil klasör_yap içindekiler kaydet yükle
kullan tarih          # şimdi bugün oluştur(yıl, ay, gün, saat:, dakika:, saniye:) oku bekle
kullan internet       # al veri_al indir gönder
kullan veritabanı     # aç(yol) → veritabanı: çalıştır sorgula ilk tablolar kaydet al kapat
```

- `zaman` türü: `yıl ay gün saat dakika saniye haftanın_günü gün_adı ay_adı` (salt okunur,
  değer verilirse TYD0315); `ekle(gün:, hafta:, saat:, dakika:, saniye:)`, `gün_farkı`,
  `saniye_farkı`, `önce_mi`, `uzun()` ("3 Aralık 2026 Perşembe"), `saat_yazısı()`.
  Yazıya çevrilince "03.12.2026" ya da "03.12.2026 14:05".
- JSON nesneleri ve veritabanı satırları **kayıt** olur: alanlar noktayla okunur (`s.ad`),
  `öğe(ad ya da sıra)`, `anahtarlar()`; yazdırılınca `kayıt(ad: "Ece", yaş: 9)`.
- `dosya.kaydet/yükle` ve `vt.kaydet/al` değerleri JSON olarak saklar (liste, kayıt, sayı ...).
- Göreli yollar programın klasörüne göredir (program orada çalışır).

## Uygulama

- İmzalar: `tyd/alanlar.py` (`ALANLAR["dosya" | "tarih" | "internet" | "veritabanı"]`,
  `TURLER["zaman" | "veritabanı"]`, `SALT_OKUNUR`). Kitaplık: `tyd/kitaplik/standart.py`,
  çalıştırırken `_tyd_standart.py` olarak kopyalanır; `_tyd_alan(ad)` modülün aynı adlı
  nesnesini verir. `tests/tyd/test_standart.py` imza uyumunu ve davranışı denetler
  (internet yerel bir HTTP sunucusuyla, dışarıya çıkmadan).
- Hatalar `DosyaHatasi / TarihHatasi / InternetHatasi / VeritabaniHatasi` (TydHatasi);
  çalıştırıcı (`runner.py`) `_tyd_` önekli modülleri kullanıcı kodu saymaz, hatayı
  kullanıcının satırında "[HATA]: Dosya Hatası" gibi gösterir.
- Pencereli programlarda sunucu kipiyle çalışır. Önizleme ve EXE'ye dönüştürme şimdilik
  yok (yapay zekâ alanıyla aynı); oyunlarla (Godot) birlikte kullanılamaz (TYD0518).
