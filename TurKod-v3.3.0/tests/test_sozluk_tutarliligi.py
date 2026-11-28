"""Sözlük (TurKod_Sozluk.txt, dictionary.py, modul_sozlugu.py) tutarlılık testleri.

Sözlükteki her kelime tek tek denenir: biçim, Python anahtar kelimeleriyle
çakışma, ESKI_ADLAR, ASCII (Türkçe harfsiz) takma adlar, ters sözlüğün
seçtiği kelimeler ve TürKod -> Python -> TürKod gidiş-dönüşü.

Çalıştırma (proje kökünde):
    python -m unittest tests.test_sozluk_tutarliligi
"""
import ast
import contextlib
import io
import keyword
import os
import re
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if KOK not in sys.path:
    sys.path.insert(0, KOK)


def _turkod_ice_aktar():
    """dictionary.py içe aktarılırken kelime önbelleğini kullanıcının ev
    klasörüne (~/.turkod) yazar. Testler gerçek veri klasörüne dokunmasın diye
    içe aktarma sırasında ev klasörü geçici bir klasöre yönlendirilir."""
    if "turkod_ide.dictionary" not in sys.modules:
        gecici_ev = tempfile.mkdtemp(prefix="turkod_test_ev_")
        eski = {k: os.environ.get(k) for k in ("HOME", "USERPROFILE")}
        os.environ["HOME"] = os.environ["USERPROFILE"] = gecici_ev
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                import turkod_ide.dictionary  # noqa: F401
                import turkod_ide.converter  # noqa: F401
        finally:
            for k, v in eski.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
    with contextlib.redirect_stdout(io.StringIO()):
        from turkod_ide import converter, dictionary, modul_sozlugu
    return dictionary, converter, modul_sozlugu


sozluk_mod, cevirici, modul_sozlugu = _turkod_ice_aktar()
SOZLUK = sozluk_mod.SOZLUK
TAKMA = sozluk_mod.SOZLUK_TAKMA_ADLAR
ileri = cevirici.turkce_kodu_donustur
geri = cevirici.python_kodu_turkceye_cevir
kelime = sozluk_mod._sozluk_kelime
katla = sozluk_mod._ascii_katlanmis

PY_ANAHTAR = set(keyword.kwlist) | {"True", "False", "None", "case"}
SOZLUK_YOLU = os.path.join(KOK, "turkod_ide", "TurKod_Sozluk.txt")
KIMLIK = re.compile(r"^[A-Za-z_ÇŞĞÜÖİçşğüöı][A-Za-z0-9_ÇŞĞÜÖİçşğüöı]*$")
PY_KIMLIK = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

# Ursina'nın ayrı içe aktarılması gereken iki sınıfı: çeviri, aynı satırın
# başına "from ursina.prefabs... import ...; " ekler (bilerek).
URSINA_ALT_MODUL = {"FirstPersonController", "PlatformerController2d"}


def _kanonik_kelimeler():
    """(türkçe, python) — takma ad olmayan, noktasız, anahtar kelime olmayan."""
    for tr in sozluk_mod.TURKCE_KELIMELER:
        py = SOZLUK[rf"\b{tr}\b"].strip()
        if py in PY_ANAHTAR or "." in py or py in URSINA_ALT_MODUL:
            continue
        yield tr, py


def _yinelenen_anahtarlar(dugum, yol=""):
    """Sözlük sabitinde aynı anahtarın iki kez yazıldığı yerler (Python bu
    durumda sessizce ilkini siler)."""
    sonuc = []
    if not isinstance(dugum, ast.Dict):
        return sonuc
    gorulen = set()
    for k, v in zip(dugum.keys, dugum.values):
        if isinstance(k, ast.Constant):
            if k.value in gorulen:
                sonuc.append(f"{yol}{k.value!r} (satır {k.lineno})")
            gorulen.add(k.value)
        if isinstance(v, ast.Dict):
            alt = k.value if isinstance(k, ast.Constant) else "?"
            sonuc.extend(_yinelenen_anahtarlar(v, f"{yol}{alt}/"))
    return sonuc


class SozlukDosyasiTestleri(unittest.TestCase):
    def test_sozluk_yuklendi(self):
        self.assertGreater(len(SOZLUK), 5000)
        self.assertGreater(len(sozluk_mod.TURKCE_KELIMELER), 5000)

    def test_sozluk_dosyasinda_yinelenen_anahtar_yok(self):
        with open(SOZLUK_YOLU, encoding="utf-8") as f:
            icerik = f.read()
        agac = ast.parse(icerik[icerik.find("{"):icerik.rfind("}") + 1], mode="eval")
        self.assertEqual(_yinelenen_anahtarlar(agac.body), [])

    def test_kaynak_tablolarinda_yinelenen_anahtar_yok(self):
        for dosya in ("dictionary.py", "converter.py", "modul_sozlugu.py"):
            with open(os.path.join(KOK, "turkod_ide", dosya), encoding="utf-8") as f:
                agac = ast.parse(f.read())
            for d in ast.walk(agac):
                if isinstance(d, ast.Assign) and isinstance(d.value, ast.Dict):
                    ad = getattr(d.targets[0], "id", "?")
                    with self.subTest(dosya=dosya, tablo=ad):
                        self.assertEqual(_yinelenen_anahtarlar(d.value), [])

    def test_anahtar_bicimi_ve_bosluklar(self):
        bozuk = []
        for desen, hedef in SOZLUK.items():
            tr = kelime(desen)
            if desen != rf"\b{tr}\b" or not KIMLIK.match(tr):
                bozuk.append(("anahtar", desen))
            if not isinstance(hedef, str) or hedef != hedef.strip() or not hedef:
                bozuk.append(("değer", desen, hedef))
            elif not all(p.isidentifier() for p in hedef.split(".")):
                bozuk.append(("python adı değil", desen, hedef))
        self.assertEqual(bozuk, [])

    def test_turkce_kelime_python_anahtar_kelimesi_degil(self):
        # "in", "is", "as" gibi bir anahtar TürKod kelimesi olsaydı Python'u
        # bilen biri için kod iki anlamlı olurdu.
        self.assertEqual([d for d in SOZLUK if keyword.iskeyword(kelime(d))], [])

    def test_anahtar_ve_sozluk_kelimeleri_ayrik(self):
        from turkod_ide.tokenizer import ANAHTAR_KELIMELER, SOZLUK_KELIMELERI
        self.assertEqual(ANAHTAR_KELIMELER & SOZLUK_KELIMELERI, set())

    def test_blok_kelimeleri_sozlukte_var(self):
        for k in ("fonksiyon", "sınıf", "döngü", "için", "eğer", "değilse_eğer",
                  "değilse", "dene", "hata_yakala", "sonunda", "durumunda"):
            with self.subTest(k=k):
                self.assertIn(rf"\b{k}\b", SOZLUK)
                self.assertIn(rf"\b{katla(k)}\b", SOZLUK)
                self.assertEqual(SOZLUK[rf"\b{k}\b"], SOZLUK[rf"\b{katla(k)}\b"])
        self.assertEqual(sozluk_mod.FONKSIYON_KW, "fonksiyon")
        self.assertEqual(sozluk_mod.SINIF_KW, "sınıf")

    def test_anahtar_kelimelerin_python_karsiliklari(self):
        beklenen = {
            "eğer": "if", "değilse_eğer": "elif", "değilse": "else", "döngü": "while",
            "için": "for", "içinde": "in", "fonksiyon": "def", "sınıf": "class",
            "döndür": "return", "dene": "try", "hata_yakala": "except",
            "sonunda": "finally", "ve": "and", "veya": "or", "değil": "not",
            "Doğru": "True", "Yanlış": "False", "Hiçlik": "None", "geç": "pass",
            "kır": "break", "devam_et": "continue", "isimsiz": "lambda",
            "olarak": "as", "ile": "with", "içe_aktar": "import", "den": "from",
        }
        for tr, py in beklenen.items():
            with self.subTest(tr=tr):
                self.assertEqual(SOZLUK.get(rf"\b{tr}\b"), py)
                self.assertEqual(SOZLUK.get(rf"\b{katla(tr)}\b"), py)


class EskiAdlarTestleri(unittest.TestCase):
    def test_yeni_ad_sozlukte_var(self):
        eksik = [(e, y) for e, y in sozluk_mod.ESKI_ADLAR.items()
                 if rf"\b{y}\b" not in SOZLUK]
        self.assertEqual(eksik, [])

    def test_eski_adlar_zincir_olusturmaz(self):
        # eski -> yeni -> daha_yeni zinciri olursa ilk adım yanlış kelimeye gider.
        zincir = [(e, y) for e, y in sozluk_mod.ESKI_ADLAR.items()
                  if y in sozluk_mod.ESKI_ADLAR]
        self.assertEqual(zincir, [])

    def test_eski_ad_yeni_adla_ayni_python_adina_gider(self):
        farkli = []
        for e, y in sozluk_mod.ESKI_ADLAR.items():
            for yazim in {e, katla(e)}:
                if SOZLUK.get(rf"\b{yazim}\b") != SOZLUK.get(rf"\b{y}\b"):
                    farkli.append((yazim, SOZLUK.get(rf"\b{yazim}\b"), y,
                                   SOZLUK.get(rf"\b{y}\b")))
        self.assertEqual(farkli, [])

    def test_eski_adlar_cevirisi_yeni_adlarla_ayni(self):
        farkli = []
        for e, y in sozluk_mod.ESKI_ADLAR.items():
            py = SOZLUK[rf"\b{y}\b"]
            if py in PY_ANAHTAR or "." in py:
                continue
            beklenen = ileri(f"x = {y}\n")
            for yazim in {e, katla(e)}:
                if ileri(f"x = {yazim}\n") != beklenen:
                    farkli.append((yazim, ileri(f"x = {yazim}\n"), beklenen))
        self.assertEqual(farkli, [])

    def test_eski_adlar_otomatik_tamamlamada_yok(self):
        kelimeler = set(sozluk_mod.TURKCE_KELIMELER)
        gorunen = [e for e, y in sozluk_mod.ESKI_ADLAR.items()
                   if e in kelimeler and SOZLUK.get(rf"\b{e}\b") == SOZLUK.get(rf"\b{y}\b")
                   and rf"\b{e}\b" in TAKMA]
        self.assertEqual(gorunen, [])
        self.assertEqual([k for k in kelimeler if rf"\b{k}\b" in TAKMA], [])


class TersSozlukTestleri(unittest.TestCase):
    def test_oncelikli_karsiliklar_etkili(self):
        # TERS_SOZLUK_ONCELIK'teki bir madde, Türkçe kelime yeniden
        # adlandırılınca sessizce etkisiz kalıyordu (kod yalnızca koşulu
        # tutan maddeleri uygular). Hepsi gerçekten uygulanmalı.
        etkisiz = [(py, tr, sozluk_mod.TERS_SOZLUK.get(py))
                   for py, tr in sozluk_mod.TERS_SOZLUK_ONCELIK.items()
                   if sozluk_mod.TERS_SOZLUK.get(py) != tr]
        self.assertEqual(etkisiz, [])

    def test_ters_sozluk_takma_ad_ya_da_eski_ad_secmez(self):
        kotu = [(py, tr) for py, tr in sozluk_mod.TERS_SOZLUK.items()
                if rf"\b{tr}\b" in TAKMA or tr in sozluk_mod.ESKI_ADLAR]
        self.assertEqual(kotu, [])

    def test_ters_sozluk_secimi_ileri_yonde_ayni_ada_doner(self):
        kotu = [(py, tr, SOZLUK.get(rf"\b{tr}\b"))
                for py, tr in sozluk_mod.TERS_SOZLUK.items()
                if SOZLUK.get(rf"\b{tr}\b", "").strip() != py]
        self.assertEqual(kotu, [])


class GidisDonusTestleri(unittest.TestCase):
    """Sözlükteki her kelime için iki yönlü çeviri."""

    def test_her_turkce_kelime_python_karsiligina_cevrilir(self):
        kotu = []
        for tr, py in _kanonik_kelimeler():
            sonuc = ileri(f"x = {tr}\ny = {tr}(1)\n")
            if sonuc != f"x = {py}\ny = {py}(1)\n":
                kotu.append((tr, py, sonuc))
        self.assertEqual(kotu[:20], [])

    def test_python_turkod_python_her_kelime(self):
        kotu = []
        for py, tr in sorted(sozluk_mod.TERS_SOZLUK.items()):
            if py in PY_ANAHTAR or py in URSINA_ALT_MODUL:
                continue
            kod = f"x = {py}\n"
            trk = geri(kod)
            if ileri(trk) != kod:
                kotu.append((py, trk, ileri(trk)))
        self.assertEqual(kotu[:20], [])

    def test_metin_ve_yorumdaki_kelimeler_cevrilmez(self):
        kotu = []
        for tr, py in _kanonik_kelimeler():
            kod = f"a = '{tr}'  # {tr} ise:\nb = \"{tr} eğer\"\n"
            if ileri(kod) != kod:
                kotu.append((tr, ileri(kod)))
        self.assertEqual(kotu[:20], [])

    def test_f_metinde_yalnizca_ifade_cevrilir(self):
        kotu = []
        for tr, py in _kanonik_kelimeler():
            kod = f'yazdır(f"{tr} {{{tr}}} {{{{{tr}}}}}")\n'
            beklenen = f'print(f"{tr} {{{py}}} {{{{{tr}}}}}")\n'
            if ileri(kod) != beklenen:
                kotu.append((tr, ileri(kod)))
        self.assertEqual(kotu[:20], [])

    def test_ascii_takma_adlar_kanonik_kelimeyle_ayni_cevrilir(self):
        kotu = []
        for desen in sorted(TAKMA):
            yazim = kelime(desen)
            py = SOZLUK[desen].strip()
            if py in PY_ANAHTAR or "." in py or py in URSINA_ALT_MODUL:
                continue
            if ileri(f"x = {yazim}\n") != f"x = {py}\n":
                kotu.append((yazim, py, ileri(f"x = {yazim}\n")))
        self.assertEqual(kotu[:20], [])

    def test_turkce_harfli_her_kelimenin_harfsiz_yazimi_calisir(self):
        # Türkçe klavyesi olmayan çocuk "yazdir", "uzunluk", "karekok" yazar.
        # İki anlamlı harfsiz yazımlar (dondurulmus: dondurulmuş / döndürülmüş)
        # bilerek hiçbirine bağlanmaz (bkz. bir sonraki test).
        anlamlar = {}
        for tr, py in _kanonik_kelimeler():
            anlamlar.setdefault(katla(tr), set()).add(py)
        eksik = []
        for tr, py in _kanonik_kelimeler():
            yazim = katla(tr)
            if len(anlamlar[yazim]) > 1:
                continue
            if yazim != tr and rf"\b{yazim}\b" not in SOZLUK:
                eksik.append((tr, yazim))
        self.assertEqual(eksik[:20], [])

    def test_iki_anlamli_harfsiz_yazim_rastgele_birine_baglanmaz(self):
        # İki farklı kanonik kelime aynı harfsiz yazıma katlanıyorsa
        # (dondurulmuş -> frozen, döndürülmüş -> rotated: ikisi de
        # "dondurulmus") _sozluk_ascii_takma_adlari ilk geleni takma ad yapıp
        # ikincisini atlıyor: "dondurulmus" yazan çocuk hangisini kastederse
        # etsin sözlük dosyasındaki sıraya göre "frozen" alıyor. Kodun kendi
        # yorumu bu durumda takma ad eklenmemesini söylüyor.
        gruplar = {}
        for desen, py in SOZLUK.items():
            if desen in TAKMA:
                continue
            tr = kelime(desen)
            if katla(tr) != tr:
                gruplar.setdefault(katla(tr), {})[tr] = py
        belirsiz = []
        for yazim, kelimeler in sorted(gruplar.items()):
            if len(set(kelimeler.values())) > 1 and rf"\b{yazim}\b" in TAKMA:
                belirsiz.append((yazim, kelimeler, SOZLUK[rf"\b{yazim}\b"]))
        self.assertEqual(belirsiz, [])


class KullaniciTanimlariTestleri(unittest.TestCase):
    def tanim(self, kod):
        return sozluk_mod.kullanici_tanimlari(kod)

    def test_temel_tanimlar(self):
        kod = ("fonksiyon hesapla(a, b=2, *c, **d):\n    geç\n"
               "sınıf Kutu(Temel):\n    geç\n"
               "sayaç = 0\nsayaç += 1\nx, *y = [1, 2]\n"
               "için i, j içinde [(1, 2)]:\n    geç\n"
               "içe_aktar matematik olarak m\n"
               "ile aç('a') olarak dosya_:\n    geç\n"
               "dene:\n    geç\nhata_yakala Hata olarak h:\n    geç\n"
               "kare = isimsiz s: s\n"
               "eğer (n := 3):\n    geç\n")
        t = self.tanim(kod)
        for ad in ("hesapla", "a", "b", "c", "d", "Kutu", "sayaç", "x", "y", "i", "j",
                   "m", "dosya_", "h", "kare", "s", "n"):
            with self.subTest(ad=ad):
                self.assertIn(ad, t)

    def test_anahtar_kelimeler_tanim_sayilmaz(self):
        t = self.tanim("değilse:\n    geç\ndene:\n    geç\nDoğru = 1\n")
        self.assertNotIn("değilse", t)
        self.assertNotIn("dene", t)
        self.assertNotIn("Doğru", t)

    def test_cok_satirli_cagridaki_anahtar_argumanlar_tanim_degil(self):
        t = self.tanim("düğme(\n    metin='a',\n    genişlik=3,\n)\n")
        self.assertNotIn("metin", t)
        self.assertNotIn("genişlik", t)

    def test_karsilastirma_tanim_degil(self):
        self.assertNotIn("x", self.tanim("x == 3\n"))

    def test_yalniz_oznitelik_adlari_turkod_tanimlarini_dislar(self):
        kod = ("sınıf A:\n    fonksiyon uzunluk(kendisi):\n        döndür 1\n"
               "    fonksiyon b(kendisi):\n        kendisi.renk = 1\n"
               "        döndür kendisi.uzunluk()\n")
        oz = sozluk_mod.yalniz_oznitelik_adlari(kod)
        self.assertIn("renk", oz)
        self.assertNotIn("uzunluk", oz)

    def test_yalniz_oznitelik_adlari_python_tanimlarini_da_dislar(self):
        # converter._isimleri_sakla bu işlevi Python -> TürKod yönünde de
        # (Python kodu üzerinde) çağırır. "def say" bir tanımdır; yalnızca
        # öznitelik sayılırsa "def count" -> "fonksiyon say" olur ama
        # "self.count()" çağrısı çevrilmez (AttributeError).
        kod = ("class K:\n    def count(self):\n        return 2\n"
               "    def g(self):\n        return self.count()\n")
        self.assertNotIn("count", sozluk_mod.yalniz_oznitelik_adlari(kod))


class ModulSozluguTestleri(unittest.TestCase):
    def test_modul_adlari_gecerli(self):
        kotu = [(tr, py) for tr, py in cevirici.MODUL_CEVIRILERI.items()
                if not all(KIMLIK.match(p) for p in tr.split("."))
                or not all(PY_KIMLIK.match(p) for p in py.split("."))]
        self.assertEqual(kotu, [])

    def test_ek_tablo_adlari_gecerli(self):
        kotu = []
        for modul, tablo in modul_sozlugu.MODUL_METOTLARI_EK.items():
            for tr, py in tablo.items():
                parcalar = tr.split(".")
                if (not all(KIMLIK.match(p) for p in parcalar)
                        or any(keyword.iskeyword(p) for p in parcalar)
                        or not all(p.isidentifier() for p in py.split("."))
                        or tr != tr.strip() or py != py.strip()):
                    kotu.append((modul, tr, py))
        self.assertEqual(kotu[:20], [])

    def test_ek_tablo_modulleri_bilinen_moduller(self):
        bilinmeyen = [m for m in modul_sozlugu.MODUL_METOTLARI_EK
                      if m not in cevirici.MODUL_CEVIRILERI]
        self.assertEqual(bilinmeyen, [])

    def test_standart_modul_uyeleri_iki_yonde(self):
        for tr, py in (("matematik.karekök", "math.sqrt"), ("matematik.pi", "math.pi"),
                       ("rastgele.rastgele_tamsayı", "random.randint")):
            with self.subTest(tr=tr):
                modul_tr = tr.split(".")[0]
                modul_py = py.split(".")[0]
                kod = f"içe_aktar {modul_tr}\nx = {tr}\n"
                py_kod = f"import {modul_py}\nx = {py}\n"
                self.assertEqual(ileri(kod), py_kod)
                # Ters yön kanonik adı seçebilir (pi -> pi_sayısı); geri
                # çevrilince aynı Python adına dönmeli.
                self.assertEqual(ileri(geri(py_kod)), py_kod)


if __name__ == "__main__":
    unittest.main()
