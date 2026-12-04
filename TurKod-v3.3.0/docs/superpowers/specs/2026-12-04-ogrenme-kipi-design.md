# Öğrenme kipi: Tasarım (2026-12-04)

## Hedef

TYD'yi hiç bilmeyen bir çocuk, kitaba bakmadan TürKod'un içinde küçük görevlerle öğrensin:
görev → kod yaz → "Denetle" → anında Türkçe geri bildirim → sonraki görev.

## Arka uç: `turkod_ide/ogrenme.py`

- `GOREVLER`: 17 görev, 6 ünite (İlk adımlar, Kararlar, Döngüler, Listeler, Komutlar,
  Pencereler). Her görev: kimlik, ünite, başlık, anlatım (Markdown), başlangıç kodu,
  kurallar, 2+ ipucu, çözüm, kitap (Bölüm 22 sayfa başlığı; sayfa numarası
  `kodi_kilavuz.BOLUMLER`'den bulunur, kitap değişince kendiliğinden doğru kalır).
- Kurallar: `cikti` (tam satırlar), `icerir`, `kullanir` (düğüm türleri, `op:*`, `uye:ekle`,
  `ad:x`, `alan:oyun`, `komut:her_kare`, `oge:düğme:Artır`, `baslik:Sayaç`), `en_cok`
  (`{"Yazdir": 1}`: döngü kullanmaya zorlar), `degistir` (ilk `ad = ...` satırını değiştirip
  yeniden çalıştırır: karar görevlerinde hile yapılamaz), `calistirma: False` (pencere / oyun:
  yalnızca yapı).
- Çalıştırma: `calistirici.Hazirlik` ile (TürKod'un kendi yolu: hatalar her zamanki Türkçe
  biçimde), ayrı süreç, 8 sn sınır (bitmeyen döngü iletisi). Çalıştırma görevinde pencere,
  oyun ya da `kullan` varsa çalıştırılmaz (pencere açılmasın, ağa çıkılmasın).
- İlerleme: `<veri klasörü>/ogrenme/ilerleme.json` (`tamam`, açılan ipucu sayısı); görev
  dosyaları aynı klasörde `<kimlik>.tyd`. İpuçları bitince bir sonraki istek çözümü açar.
- Sunucu komutları: `ogrenme_listesi`, `ogrenme_gorev`, `ogrenme_ipucu`, `ogrenme_denetle`
  (uzun komut havuzunda), `ogrenme_sifirla`.

## Arayüz: `turkod_flutter/lib/ogrenme.dart`

- Sol kenar paneli (`solPanel == 'ogrenme'`): aktivite çubuğunda kep düğmesi, Öğren menüsünde
  "Öğrenme Kipi (TYD görevleri)" (`learn.tasks`). Kodi panel listesinde de var.
- Liste: ilerleme çubuğu, "Başla / Devam et", ünitelere göre görevler (bitenler yeşil).
- Görev: anlatım, Denetle (görev dosyası kaydedilir, editördeki içerik gönderilir), sonuç
  kartı (ayrıntılar + programın çıktısı, başarıda "Sonraki görev"), ipuçları, çözüm,
  "Kodi'ye sor" (cevabı değil ipucu ister), "Kitapta oku (s.N)". Sağ üst menü: sıfırla.

## Sınama

- `tests/test_ogrenme.py`: her çözüm kendi denetiminden geçer, her başlangıç kodu geçmez;
  yanlışların iletileri; ilerleme ve ipucu akışı.
- `tests/test_sunucu_sozlesmesi.py`: yeni komutlar bozuk girdide Türkçe yanıt verir.
- Gerçek IDE'de denendi: panel, Başla, yanlış/doğru cevap, hile (`70`'i elle yazmak),
  ipucu, sonraki görev, yeniden açılışta ilerlemenin korunması.
