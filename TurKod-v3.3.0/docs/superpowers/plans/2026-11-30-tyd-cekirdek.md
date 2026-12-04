# TYD Çekirdeği — Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax.

**Goal:** `.tyd` dosyaları IDE'de denetlenir, çalışır, hata ayıklanır (çekirdek dil, ekransız).
**Architecture:** `turkod_ide/tyd/` paketi: sözcük → kayıpsız ağaç → denetçi → satır korumalı Python üretici + çalışma kitaplığı; `diller/tyd_dili.py` bağdaştırıcısı; Flutter'da `tydDili` ve anlamsal renklendirme.
**Tech Stack:** Python 3.12 (stdlib yalnız), unittest; Flutter.
**Spec:** `docs/superpowers/specs/2026-11-30-tyd-cekirdek-design.md` (bağlayıcı; dilbilgisi, kodlar, yerleşikler oradadır — burada tekrar edilmez).

## Global Constraints
- Yeni pip/pub paketi yok. Üç sistem; `platform_katmani` kuralları. `turkod_ide/` LF.
- TürKod ve `.py` davranışı değişmez; tüm mevcut testler geçer.
- Kullanıcı metinleri Türkçe; teşhislerde "geçersiz", "invalid", "error" geçmez.
- Commit/push yalnız proje sahibi isteyince.

## Review Focus
1. Boş dosya, yalnız not satırları, son satırda satır sonu olmaması → hata yok, çalışır.
2. Karışık girinti/sekme, kapanmamış parantez ya da yazı → çözümleyici çökmez, tek anlaşılır teşhis.
3. Türkçe harfli adlar (`İ`, `ı`) ve ASCII yazımlar → doğru çözümleme, doğru öneri.
4. Bir `.tyd` başka bir `.tyd`/`.trpy` dosyasını `kullan`ır → çalışır; döngüsel `kullan` teşhis edilir.
5. Kesme noktası ve çalışma hatası satırı `.tyd` satırıyla aynı.

## Tasks
Her görev: önce test (kırmızı) → uygulama → test (yeşil) → `python -m unittest discover -s tests -p "test_*.py"`.

- [ ] **T1 Türkçe ve teşhis temeli** — `tyd/turkce.py` (`kucuk`, `buyuk`, `ascii_katla`, `mesafe`), `tyd/teshis.py` (`Teshis` dataclass, `ILETILER` kod→kalıp, `oner(ad, adaylar)`). Test: `tests/tyd/test_turkce_teshis.py`.
- [ ] **T2 Sözcük çözümleyici** — `tyd/sozcuk.py`: `belirtecle(kaynak) -> (list[Belirtec], list[Teshis])`; önemsizler belirtece bağlı; GİRİNTİ/ÇIKINTI; spec §3.1 kodları; ASCII anahtar eşleme. Test: kayıpsız birleştirme, kodlar 0003-0007/0101-0103.
- [ ] **T3 Ağaç ve çözümleyici** — `tyd/agac.py`, `tyd/cozumleyici.py`: `cozumle(kaynak) -> (Agac, list[Teshis])`; spec §3.3; Hata düğümü; `metne_dok`. Test: örnek programlar, 0105/0106, kayıpsızlık, 2000 bozuk girdi.
- [ ] **T4 Denetçi** — `tyd/denetci.py`: `denetle(agac) -> (Bilgi, list[Teshis])`; kapsam §3.4, hesapla §3.5, türler §3.6, öneriler. Test: 0201/0204/0205/0301-0304/0401-0403, öneri metni.
- [ ] **T5 Üretici ve çalışma kitaplığı** — `tyd/uretici.py` (`pythona(agac, bilgi) -> str`, satır korumalı), `tyd/calisma.py` (yardımcılar, `builtins` kaydı, sayı biçimi, 1-tabanlı liste, Türkçe çalışma hataları); `runner.RUNNER_KODU`'na `_tyd_calisma` isteğe bağlı içe aktarımı. Test: §4 örneğinin çıktısı, satır sayısı eşitliği, sayı biçimi.
- [ ] **T6 Bağdaştırıcı ve IDE** — `diller/tyd_dili.py`; `ide_core._python_kodu_hazirla` TYD için `_tyd_calisma.py` + `kullan` modüllerini yazar; `syntax_kontrol` uyarı/öneri alanları; `ifade_cevir`; sunucu `anlamsal_belirtecler`. Test: `tests/test_dil_yonlendirme.py` ekleri, bdb kesme noktası uçtan uca.
- [ ] **T7 Biçimlendirici** — `tyd/bicimleyici.py`: kanonik biçim (4 boşluk, işaret çevresi boşluk, ASCII→Türkçe anahtar). Test: eşkuvvetlilik, belirteç akışı değişmez.
- [ ] **T8 Flutter** — `tydDili`, `untitled:tyd:`, "Yeni TYD dosyası" eylemi, `.tyd` renklendirmesi anlamsal belirteçlerle, dil tablosu eşleşme testi; `integration_test/cok_dil_test.dart` TYD senaryosu.
- [ ] **T9 Dosya ilişkisi** — `.tyd` üç sistem (`platform_katmani`, `turkod.iss`, Info.plist, Linux MIME), `calistirici` dosya kipleri. Test: `tests/test_platform_katmani.py` ekleri.
- [ ] **T10 Son doğrulama** — tüm Python + Flutter testleri, arayüz testi, bağımsız inceleme, sürüm notu.
