# TYD Yapay Zekâ Alanı (7. alt proje, ilk dilim): Tasarım

Tarih: 2026-12-03. Dayanak: temel tasarım §9 (yapay zekâ: Python), §10 (Python kapısı).
Proje sahibinin kararı: yapay zekâ alanı "profesyonel dil gibi" olacak (Python düzeyinde güç,
TYD'nin Türkçe ve denetimli tarzında). Oyundaki "gerçekçi grafik kalıpları" yaklaşımı bu alana
uygulanmaz.

## Örnek

```
kullan yapay_zekâ olarak yz

veri = yz.örnek_veri("çiçekler")
eğitim = veri.eğitim_kısmı(0.8)
test = veri.test_kısmı(0.8)

model = yz.sınıflandırıcı(yöntem: "orman", ağaç: 200)
model.öğren(eğitim, hedef: "tür")
yazdır "Başarı: %" + yuvarla(model.başarı(test) * 100)
yazdır model.tahmin_et(çanak_boyu: 5.1, çanak_eni: 3.5, taç_boyu: 1.4, taç_eni: 0.2)
yazdır model.önemler()
```

## Dil eklemeleri

- **Adlı girdiler:** `f(a, ad: değer)`. Adsız girdiler önce gelir. Kendi komutlarında girdi
  adlarıyla eşleşir; kitaplık işlevlerinde izinli adlar tablodan denetlenir (bilinmeyen ad
  öneriyle bildirilir). Python'a `ad=değer` olarak geçer.
- **Alan kullanma:** `kullan yapay_zekâ [olarak yz]`. Alanın üyeleri, döndürdüğü nesnelerin
  (tablo, model) yöntemleri ve girdi sayıları/adları çalıştırmadan önce denetlenir
  (`tyd/alanlar.py`). Çalışma kitaplığı `tyd/kitaplik/yapay_zeka.py`
  (çalıştırmada `_tyd_yapay_zeka.py`).
- **Python kapısı:** `kullan python "sklearn.ensemble" olarak ens`. Herhangi bir Python
  modülü; denetlenmez (TYD0903 bilgisi). `öğe(n)` Python dizilerinde de 1'den sayar.

## Kitaplık (ilk dilim)

| Ad | Ne yapar |
|---|---|
| `veri_oku(dosya, ayraç:)` | CSV / JSON → tablo (sayılar kendiliğinden, ondalık virgül de) |
| `tablo(ad: liste, ...)` | Listelerden tablo |
| `örnek_veri(ad)` | `çiçekler` (sınıflandırma), `şeker` (tahmin), `rakamlar` (8x8 resim); internetsiz |
| `sınıflandırıcı(yöntem:, ...)` | orman, ağaç, komşu, lojistik, sinir_ağı |
| `tahminci(yöntem:, ...)` | doğrusal, orman, ağaç, komşu, sinir_ağı |
| `kümeleyici(küme:)` | k-ortalama |
| `yükle(dosya)` | kaydedilmiş model |

Tablo: `satır_sayısı`, `sütunlar`, `sütun`, `satır`, `ilk`, `seç`, `süz`, `ortalama`,
`en_büyük`, `en_küçük`, `özet`, `eğitim_kısmı`, `test_kısmı`, `kaydet`, `çiz`; `yazdır` ile
düzgün tablo; `uzunluk(tablo)`.
Model: `öğren`, `tahmin_et` (tablo, sayı listesi ya da adlı değerler), `olasılıklar`,
`başarı` (doğruluk ya da R²), `önemler`, `özellikler`, `kaydet`.

Hatalar Türkçe ve önerili ("Tabloda "tur" diye bir sütun yok; "tür" mu demek istediniz?").
Arkada scikit-learn çalışır; kurulu değilse ne yazılacağı söylenir
(`pip yükle makine_öğrenme_araçları`). Grafik için matplotlib (`çiz`).

## Bu dilimde yok

Pencereli programda yapay zekâ (oynatıcı Dart'tır; Python'la bağlantı "Bağlantılar" alt
projesinde), dil modelleriyle sohbet, resim/ses modelleri, GPU ile derin öğrenme (Python kapısıyla
PyTorch kullanılabilir), EXE'ye Dönüştür'de yapay zekâ.
