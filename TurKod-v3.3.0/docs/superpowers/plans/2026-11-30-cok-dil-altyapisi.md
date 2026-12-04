# IDE'de Çok Dil Altyapısı — Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** IDE'nin her dosyayı TürKod sanması yerine, dili dosya uzantısından seçen bir dil kaydı kurmak; böylece TYD (2. alt proje) tek bir bağdaştırıcı ekleyerek takılabilsin.

**Architecture:** Arka uçta `turkod_ide/diller/` paketi her dil için bir `Dil` nesnesi (doğrula, Python'a çevir, ifade çevir, biçimlendir) tutar; `IDECore` denetim/çalıştırma/hata ayıklama/biçimlendirme işlerinde `dil_bul(dosya, dil)` ile seçer. Flutter'da `diller.dart` aynı kaydın arayüz tarafıdır (yorum işareti, renklendirme olup olmadığı, simge) ve arka uca giden çağrılara `dosya` alanını ekler. Bu alt projede kayıtta üç dil vardır: `turkod` (`.trpy`, adsız sekmeler), `python` (`.py`, çevirisiz), `duz` (diğer her şey: denetim/çalıştırma yok).

**Tech Stack:** Python 3.12 (unittest), Flutter/Dart (flutter_test).

**Spec:** `docs/superpowers/specs/2026-11-30-tyd-dili-temel-design.md` (§6.3, §14 madde 1)

## Global Constraints

- Kod tektir; Windows/Linux/macOS'ta aynı çalışır. Sabit `.exe`, ters eğik çizgili yol, `C:\` yazılmaz; yollar `os.path` / `package:path` ile.
- Yeni pip/pub paketi eklenmez.
- Kullanıcıya görünen her metin Türkçe.
- `turkod_ide/` altındaki dosyalar LF satır sonlu kalır (imzalayıcı CRLF kabul etmez); Git Bash'te `sed -i` kullanılmaz.
- TürKod (`.trpy`) davranışı birebir korunur: mevcut testlerin tamamı değişmeden geçer.
- Protokol geriye uyumludur: `dosya`/`dil` göndermeyen çağrı bugünkü gibi TürKod sayılır.
- Kullanıcıya görünen bir menü/kısayol/ayar değişmez (bu alt projede kitap ve sürüm notu değişikliği yok). Yeni ileti: yalnızca "Bu dosya türü çalıştırılamaz." (bkz. Task 3).
- Commit ve test deposuna gönderim yalnızca proje sahibi isteyince (2026-11-30 kararı). Değişiklik bitince `turkod_ide.manifest.json(.sig)` yeniden imzalanmalıdır; bu, yayın öncesi adımdır, bu planın görevi değildir.

## Review Focus

1. **Kaydedilmemiş (adsız) sekme** — yolu `untitled:` ile başlar ya da boştur → TürKod sayılır (bugünkü davranış). Test: Task 1 `test_adsiz_turkod`, Task 5 `adsiz sekme turkod`.
2. **Büyük harfli uzantı** (`OYUN.TRPY`, `Araç.PY`) → uzantı küçük harfe çevrilerek eşlenir. Test: Task 1 `test_buyuk_harf_uzanti`, Task 5 `buyuk harf uzanti`.
3. **Dil dosyası olmayan sekme** (`.md`, `.json`, `.txt`) → canlı denetim hata göstermez, Çalıştır/Hata ayıkla TürKod çevirisi yapmaz, Türkçe "Bu dosya türü çalıştırılamaz." iletisi döner. Test: Task 3 `test_duz_dosya_calismaz`, Task 3 `test_duz_dosya_denetim_bos`.
4. **`dil` alanı uzantıyla çelişirse** → açık `dil` kazanır; bilinmeyen `dil` değeri uzantıya geri düşer. Test: Task 1 `test_acik_dil_kazanir`, `test_bilinmeyen_dil_geri_duser`.
5. **Eski istemci** (`dosya` göndermiyor) → TürKod. Test: Task 4 `test_dosyasiz_cagri_turkod`.

---

### Task 1: Dil kaydı (arka uç)

**Files:**
- Create: `turkod_ide/diller/__init__.py`
- Test: `tests/test_diller.py`

**Interfaces:**
- Produces:
  - `@dataclass(frozen=True) class Dil` alanları: `kimlik: str`, `ad: str`, `uzantilar: tuple[str, ...]`, `yorum_isareti: str | None`, `calistirilabilir: bool`, `dogrula: Callable[[str], DogrulamaSonucu] | None`, `pythona_cevir: Callable[[str, dict | None], str] | None`, `ifade_cevir: Callable[[str, str], str] | None`, `bicimlendir: Callable[[str], str] | None`.
  - `kaydet(dil: Dil) -> None`
  - `dil_bul(dosya: str | None = None, dil: str | None = None) -> Dil`
  - `kayitli_diller() -> list[Dil]`
  - `VARSAYILAN = "turkod"`
- Kurallar: `dil` kayıtlıysa o; değilse `dosya` uzantısı (küçük harf, `os.path.splitext`); `dosya` boş/None ya da `untitled:` ile başlıyorsa `turkod`; hiçbir uzantıya uymuyorsa `duz`.
- Bu görev `turkod`, `python`, `duz` dillerini şimdilik yalnızca metadata ile kaydeder (`dogrula` vb. Task 2'de bağlanır); `duz`: `uzantilar=()`, `yorum_isareti=None`, `calistirilabilir=False`, işlevler `None`.

- [ ] **Step 1: Failing testleri yaz** — `tests/test_diller.py`:
  - `test_trpy_turkod`: `dil_bul("a/b.trpy").kimlik == "turkod"`
  - `test_py_python`: `dil_bul("x.py").kimlik == "python"`
  - `test_adsiz_turkod`: `dil_bul(None)`, `dil_bul("")`, `dil_bul("untitled:3")` → `"turkod"`
  - `test_buyuk_harf_uzanti`: `dil_bul("OYUN.TRPY").kimlik == "turkod"`, `dil_bul("Araç.PY").kimlik == "python"`
  - `test_bilinmeyen_uzanti_duz`: `.md`, `.json`, uzantısız `"BENIOKU"` → `"duz"`; `dil_bul("x.md").calistirilabilir is False`
  - `test_acik_dil_kazanir`: `dil_bul("x.trpy", dil="python").kimlik == "python"`
  - `test_bilinmeyen_dil_geri_duser`: `dil_bul("x.trpy", dil="yok").kimlik == "turkod"`
  - `test_kayitli_diller`: kimlikler kümesi `{"turkod", "python", "duz"}`; `turkod.uzantilar == (".trpy",)`, `python.uzantilar == (".py", ".pyw")`, yorum işaretleri `"#"`, `"#"`, `None`.
- [ ] **Step 2: Çalıştır, başarısız olduğunu gör** — `python -m unittest tests.test_diller -v` → `ModuleNotFoundError: turkod_ide.diller`
- [ ] **Step 3: `turkod_ide/diller/__init__.py`'yi yaz** (yukarıdaki imzalar; kayıt modül düzeyinde bir sözlük; paket hem `from . import` hem düz import ile çalışmalı — diğer modüllerdeki `try: from .x import … except ImportError: from x import …` kalıbını izle).
- [ ] **Step 4: Testleri çalıştır** — `python -m unittest tests.test_diller -v` → tümü OK.

### Task 2: TürKod ve Python bağdaştırıcıları

**Files:**
- Create: `turkod_ide/diller/turkod_dili.py`, `turkod_ide/diller/python_dili.py`
- Modify: `turkod_ide/diller/__init__.py` (iki bağdaştırıcıyı kaydeder)
- Test: `tests/test_diller.py` (ekleme)

**Interfaces:**
- Consumes: Task 1 `Dil`, `kaydet`, `dil_bul`.
- Produces (kaydedilen `Dil` nesnelerinin işlevleri):
  - `turkod`: `dogrula = ast_katmani.dogrula`; `pythona_cevir(kod, yerel) = converter.turkce_kodu_donustur(kod, yerel_moduller=yerel)`; `ifade_cevir(ifade, baglam)` = bugünkü `IDECore._ifadeyi_cevir` mantığı (bağlamın sonuna ekleyip son satırı alma) taşınır; `bicimlendir` = bugünkü `IDECore.kodu_bicimlendir`'in kullandığı biçimlendirici çağrısı.
  - `python`: `dogrula(kod)` → `ast.parse`; hata varsa `DogrulamaSonucu(basarili=False, hatalar=[DogrulamaHatasi(ast_katmani._hata_mesajini_cevir(e.msg), e.lineno, e.offset)])`, yoksa `basarili=True, python_kodu=kod, agac=ağaç`; `pythona_cevir(kod, yerel) = kod`; `ifade_cevir(ifade, baglam) = ifade`; `bicimlendir = None` (Python dosyası biçimlendirilmez).

- [ ] **Step 1: Failing testleri ekle:**
  - `test_turkod_dogrula_ayni`: örnek `'yazdır("a")'` için `dil_bul("a.trpy").dogrula(k).python_kodu == ast_katmani.dogrula(k).python_kodu`
  - `test_turkod_cevir`: `dil_bul("a.trpy").pythona_cevir('yazdır("a")', None).strip() == 'print("a")'`
  - `test_python_dogrula_hata_turkce`: `dil_bul("a.py").dogrula("def f(:\n")` → `basarili is False`, `hatalar[0].satir == 1`, ileti İngilizce `"invalid syntax"` içermez
  - `test_python_cevirisiz`: `'yazdır = 3\nprint(yazdır)\n'` → `pythona_cevir` aynen döner (TürKod sözlüğü uygulanmaz)
  - `test_turkod_ifade_cevir`: `ifade_cevir("uzunluk(liste)", "liste = [1]\n")` → `"len(liste)"`
- [ ] **Step 2: Çalıştır** → başarısız (`dogrula` None).
- [ ] **Step 3: İki modülü yaz ve kaydet.** `ifade_cevir` mantığı `ide_core.py:6094-6110`'dan taşınır (davranış aynı).
- [ ] **Step 4: Testleri çalıştır** — `python -m unittest tests.test_diller -v` → OK.

### Task 3: IDECore'u dile göre yönlendir

**Files:**
- Modify: `turkod_ide/ide_core.py` — `syntax_kontrol` (2156), `kodu_bicimlendir` (1223), `_python_kodu_hazirla` (5248), `_kodu_calistir` (5377–), `kodu_calistir` (5365), `_debug_baslat` (6230–), `debug_baslat` (6217), `_ifadeyi_cevir` (6094)
- Test: `tests/test_dil_yonlendirme.py`

**Interfaces:**
- Consumes: Task 1–2 `dil_bul`, `Dil` işlevleri.
- Produces (yeni anahtar sözcük parametreleri, varsayılanları geriye uyumlu):
  - `syntax_kontrol(self, kod, dosya=None, dil=None) -> dict`
  - `kodu_bicimlendir(self, kod, dosya=None, dil=None) -> dict`
  - `kodu_calistir(..., dosya=None, ..., dil=None)` ve `debug_baslat(..., dosya=None, ..., dil=None)`
  - `_python_kodu_hazirla(self, kod, dosya, hedef_dizin, dil=None) -> tuple[str | None, str | None]`
  - Hata ayıklama oturumu seçilen `Dil`'i `self._debug_dili` olarak saklar; `_ifadeyi_cevir` onun `ifade_cevir`'ini `self._debug_kodu` bağlamıyla çağırır.
- Kurallar:
  - `syntax_kontrol`: `dil.dogrula is None` → `{"ok": True, "basarili": True, "hatalar": [], "durum": ""}`. TürKod'a özgü ek uyarılar (anahtar kelime kötü kullanımı, ters `den` kontrolü, `_tanimsiz_ad_uyarilari`) yalnızca `dil.kimlik == "turkod"` iken.
  - `kodu_bicimlendir`: `dil.bicimlendir is None` → kod aynen, `"degisti": False` (mevcut dönüş biçimine uy).
  - Çalıştırma/hata ayıklama: `not dil.calistirilabilir` → çeviri ve süreç başlatılmaz; mevcut hata yolundan (`on_output` + `on_exit` / dönüş sözlüğü) **"Bu dosya türü çalıştırılamaz."** iletilir.
  - Yerel modül hazırlama (`yerel_modulleri_hazirla`) yalnızca `turkod` için (TYD desteği 2. alt projede).

- [ ] **Step 1: Failing testleri yaz** (`IDECore` örneğiyle; ağır başlatmayı önlemek için mevcut testlerin `IDECore` kurulum kalıbını izle, ör. `tests/test_ide_ozellikleri.py`):
  - `test_trpy_denetim_degismedi`: aynı kod için `syntax_kontrol(k)` ve `syntax_kontrol(k, dosya="a.trpy")` aynı sonucu verir (hatalı ve hatasız birer örnek)
  - `test_py_denetim_turkod_uyarisi_yok`: `syntax_kontrol("yazdır = 1\n", dosya="a.py")["hatalar"] == []`
  - `test_duz_dosya_denetim_bos`: `syntax_kontrol("# Başlık\n- madde", dosya="BENIOKU.md")` → `basarili True`, `hatalar == []`
  - `test_python_kodu_hazirla_py_cevirisiz`: `_python_kodu_hazirla("print('a')\n", "a.py", tmp)[0] == "print('a')\n"`
  - `test_duz_dosya_calismaz`: `kodu_calistir` (`dosya="x.md"`) çıktısında "Bu dosya türü çalıştırılamaz." geçer ve süreç başlatılmaz (`subprocess.Popen` yamalanıp çağrılmadığı denetlenir)
  - `test_py_bicimlendirilmez`: `kodu_bicimlendir("x=1", dosya="a.py")` kodu değiştirmez
- [ ] **Step 2: Çalıştır** — `python -m unittest tests.test_dil_yonlendirme -v` → başarısız.
- [ ] **Step 3: Yönlendirmeyi uygula** (yukarıdaki imzalar ve kurallar; `dogrula(kod)` ve `turkce_kodu_donustur` doğrudan çağrıları seçilen `Dil` üzerinden yapılır).
- [ ] **Step 4: Yeni ve tüm eski testleri çalıştır** — `python -m unittest discover -s tests -p "test_*.py"` → tümü OK (TürKod davranışı korunmuş olmalı).

### Task 4: Sunucu protokolü

**Files:**
- Modify: `turkod_ide/server.py` — `_cmd_syntax_kontrol` (188), `_cmd_kodu_bicimlendir` (214), `_cmd_calistir`, `_cmd_debug_baslat`, `SYNC_COMMANDS` (≈456)
- Test: `tests/test_dil_yonlendirme.py` (ekleme; `tests/test_sunucu_sozlesmesi.py` kalıbını izle)

**Interfaces:**
- Consumes: Task 3 imzaları.
- Produces:
  - `syntax_kontrol`, `kodu_bicimlendir`, `calistir`, `debug_baslat` komutları isteğe bağlı `dosya` ve `dil` alanlarını `core`'a geçirir.
  - Yeni eşzamanlı komut `dil_listesi` → `[{"kimlik", "ad", "uzantilar", "yorum_isareti", "calistirilabilir"}]` (`kayitli_diller()` sırasıyla).

- [ ] **Step 1: Failing testleri ekle:**
  - `test_dosyasiz_cagri_turkod`: `_cmd_syntax_kontrol({"kod": k})` sonucu `core.syntax_kontrol(k)` ile aynı
  - `test_dosya_alani_iletilir`: `_cmd_syntax_kontrol({"kod": "yazdır = 1\n", "dosya": "a.py"})["hatalar"] == []`
  - `test_dil_listesi`: `SYNC_COMMANDS["dil_listesi"]({})` içinde `kimlik == "turkod"` olan öğenin `uzantilar == [".trpy"]`
- [ ] **Step 2: Çalıştır** → başarısız.
- [ ] **Step 3: Alanları geçir, `dil_listesi`'ni ekle.**
- [ ] **Step 4: Tüm Python testleri** — `python -m unittest discover -s tests -p "test_*.py"` → OK.

### Task 5: Flutter dil kaydı

**Files:**
- Create: `turkod_flutter/lib/diller.dart`
- Test: `turkod_flutter/test/diller_test.dart`

**Interfaces:**
- Produces:
  - `class Dil { final String kimlik; final String ad; final List<String> uzantilar; final String? yorumIsareti; final bool renklendir; final bool denetle; final bool calistirilabilir; }`
  - `Dil dilBul(String path)` — kurallar Task 1 ile aynı (adsız/`untitled:` → turkod; küçük harfli uzantı; bilinmeyen → `duzDil`).
  - Sabitler `turkodDili` (`.trpy`, `#`, renklendir/denetle/çalıştırılabilir true), `pythonDili` (`.py`, `.pyw`, `#`, renklendir false — TürKod kelimeleriyle boyanmaz —, denetle true, çalıştırılabilir true), `duzDil` (hepsi false/null).
  - `diller.dart` `main.dart`'ı import etmez. `EditorTab`'a (main.dart:330) Task 6'da `main.dart` içinde `Dil get dil => dilBul(path);` getter'ı eklenir.
- Not: Kaynak tek olsun diye arka uçtaki `dil_listesi` ileride buraya yüklenebilir; bu görevde sabit tablo yeterlidir (YAGNI).

- [ ] **Step 1: Failing testleri yaz** — `diller_test.dart`:
  - `trpy turkod`, `py python`, `adsiz sekme turkod` (`''`, `'untitled:2'`), `buyuk harf uzanti` (`'OYUN.TRPY'`), `md duz` (`duzDil.calistirilabilir == false`, `yorumIsareti == null`)
- [ ] **Step 2: Çalıştır** — `cd turkod_flutter && flutter test test/diller_test.dart` → derleme hatası.
- [ ] **Step 3: `diller.dart`'ı yaz.**
- [ ] **Step 4: Çalıştır** → geçer.

### Task 6: Flutter'ı dile bağla

**Files:**
- Modify: `turkod_flutter/lib/main.dart` — `EditorTab` eklentisi (330 civarı), `toggleComment` (1030), biçimlendirme çağrıları (3069, 3097, 17882), `calistir` çağrısı (3810), `debug_baslat` çağrısı (4745), renklendirme (`spanBuilder` 11434–11442, mini harita 10098), canlı denetim (13443/13459), Çalıştır düğmesinin etkinliği
- Test: `turkod_flutter/test/diller_test.dart` (ekleme), mevcut testler

**Interfaces:**
- Consumes: Task 5 `Dil`, `dilBul`; Task 4 protokol alanları.
- Kurallar:
  - `syntax_kontrol`, `kodu_bicimlendir`, `calistir`, `debug_baslat` çağrılarına `'dosya': tab.path` eklenir (adsız sekmede de gönderilir; arka uç TürKod sayar).
  - `dil.denetle == false` → canlı denetim çağrısı yapılmaz, Sorunlar listesi o sekme için boş.
  - `dil.renklendir == false` → `spanBuilder` ve mini harita düz metin döner (TürKod kelimeleri boyanmaz).
  - `toggleComment(c, {String yorumIsareti = '#'})`: `yorumIsareti` null olan dilde komut hiçbir şey yapmaz.
  - `dil.calistirilabilir == false` → Çalıştır ve Hata ayıkla düğmeleri/eylemleri devre dışı.
  - Kaydederken biçimlendirme koşulu `endsWith('.trpy')` yerine `tab.dil.kimlik == 'turkod'` (davranış aynı).
- [ ] **Step 1: Failing testler ekle:**
  - `toggleComment yorum isareti yok`: `yorumIsareti: null` ile metin değişmez
  - `toggleComment ozel isaret`: `yorumIsareti: '--'` ile `'a'` → `'-- a'`
- [ ] **Step 2: Çalıştır** → başarısız.
- [ ] **Step 3: Bağlantıları yap.**
- [ ] **Step 4: Doğrula** — `cd turkod_flutter && flutter analyze` → "No issues found"; `flutter test` → tümü geçer.

### Task 7: Uçtan uca doğrulama

**Files:** yok (yalnızca çalıştırma)

- [ ] **Step 1:** `python -m unittest discover -s tests -p "test_*.py"` → tümü OK.
- [ ] **Step 2:** `cd turkod_flutter && flutter analyze && flutter test` → sorun yok, tümü geçer.
- [ ] **Step 3: IDE'de el ile:** (a) `.trpy` dosyası: renklendirme, canlı denetim, çalıştırma, hata ayıklama, kaydederken biçimlendirme bugünkü gibi; (b) `.py` dosyası: `yazdır` kelimesi boyanmaz, `print("a")` çalışır ve çıktı verir, sözdizimi hatası Türkçe; (c) `.md` dosyası: Sorunlar boş, Çalıştır devre dışı; (d) adsız sekme TürKod gibi davranır.
- [ ] **Step 4:** Sonuçları proje sahibine raporla; commit/push yalnızca istenirse.
