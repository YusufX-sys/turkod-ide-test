"""Çıktı çevirici (cikti_cevirici.py) ve Python hata iletilerinin
Türkçeleştirilmesi: hata izi satırları, her yerleşik hata türü, uyarılar,
kullanıcı çıktısının korunması, parça parça gelen çıktı ve çalıştırılan
TürKod programında hata satırının TürKod satırıyla eşleşmesi.

Çalıştırma (proje kökünde):
    python -m unittest tests.test_cikti_ve_hata_cevirisi
"""
import builtins
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if KOK not in sys.path:
    sys.path.insert(0, KOK)


def _turkod_ice_aktar():
    """dictionary.py içe aktarılırken ~/.turkod'a önbellek yazar; testler
    gerçek ev klasörüne dokunmasın diye geçici klasöre yönlendirilir."""
    if "turkod_ide.dictionary" not in sys.modules:
        gecici_ev = tempfile.mkdtemp(prefix="turkod_test_ev_")
        eski = {k: os.environ.get(k) for k in ("HOME", "USERPROFILE")}
        os.environ["HOME"] = os.environ["USERPROFILE"] = gecici_ev
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                import turkod_ide.converter  # noqa: F401
                import turkod_ide.runner  # noqa: F401
        finally:
            for k, v in eski.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
    with contextlib.redirect_stdout(io.StringIO()):
        from turkod_ide import cikti_cevirici, converter, runner
    return cikti_cevirici, converter, runner


cc, cevirici, runner = _turkod_ice_aktar()
with contextlib.redirect_stdout(io.StringIO()):
    runner.hata_aciklamasi("ValueError", "")  # tabloları bir kez kur (yazı basabilir)

YERLESIK_HATALAR = sorted(
    ad for ad, deger in vars(builtins).items()
    if isinstance(deger, type) and issubclass(deger, BaseException)
    and not issubclass(deger, Warning)
    and ad not in ("EnvironmentError", "IOError", "WindowsError")  # OSError'ın takma adları
    and "Group" not in ad)


class HataIziSatirlari(unittest.TestCase):
    def test_iz_basligi_ve_dosya_satirlari(self):
        ornekler = {
            "Traceback (most recent call last):": "Hata izi (en son çağrı en altta):",
            '  File "a.py", line 3, in <module>': '  Dosya "a.py", satır 3, <module> içinde',
            '  File "C:\\k\\b.py", line 12, in hesapla': '  Dosya "C:\\k\\b.py", satır 12, hesapla içinde',
            '  File "a.py", line 7': '  Dosya "a.py", satır 7',
            "During handling of the above exception, another exception occurred:":
                "Yukarıdaki hata işlenirken başka bir hata oluştu:",
            "The above exception was the direct cause of the following exception:":
                "Yukarıdaki hata, aşağıdaki hatanın doğrudan sebebidir:",
            "Exception in thread Thread-1 (calis):": "'Thread-1 (calis)' iş parçacığında hata:",
            "Exception in Tkinter callback": "Tkinter geri çağırmasında hata:",
        }
        for ing, tr in ornekler.items():
            with self.subTest(ing=ing):
                self.assertEqual(cc.satiri_cevir(ing), tr)

    def test_her_yerlesik_hata_turu_turkce_adla_baslar(self):
        for ad in YERLESIK_HATALAR:
            with self.subTest(ad=ad):
                tr = runner.hata_turu_adi(ad)
                self.assertNotEqual(tr, ad, "Türkçe adı yok")
                self.assertTrue(cc.satiri_cevir(f"{ad}: ileti").startswith(tr + ": "))
                self.assertEqual(cc.satiri_cevir(ad), tr)

    def test_iletisiz_bilinmeyen_kullanici_hatasi_aynen_kalir(self):
        self.assertEqual(cc.satiri_cevir("BenimHatam"), "BenimHatam")
        self.assertEqual(cc.satiri_cevir("MyError: x"), "MyError: x")

    def test_girintili_kod_ve_isaret_satirlari_aynen_kalir(self):
        for satir in ("    1/0", "    ^^^^^^^^^^", "  [Previous line repeated 996 more times]"):
            with self.subTest(satir=satir):
                self.assertEqual(cc.satiri_cevir(satir), satir)

    def test_noktali_kutuphane_hatasi(self):
        sonuc = cc.satiri_cevir(
            "json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)")
        self.assertNotIn("Expecting value", sonuc)
        self.assertIn("(json)", sonuc)


class KullaniciCiktisiKorunur(unittest.TestCase):
    def test_iz_disindaki_hata_benzeri_satir_cevrilmez(self):
        durum = {"iz": False}
        metin = ("ValueError: sayı negatif olamaz\n"
                 "Traceback (most recent call last):\n"
                 '  File "a.py", line 1, in <module>\n'
                 "    1/0\n"
                 "ZeroDivisionError: division by zero\n"
                 "KeyError\n")
        satirlar = cc.metni_cevir(metin, durum).split("\n")
        self.assertEqual(satirlar[0], "ValueError: sayı negatif olamaz")
        self.assertEqual(satirlar[1], "Hata izi (en son çağrı en altta):")
        self.assertTrue(satirlar[4].startswith("Sıfıra Bölme Hatası: "))
        # İz bitti: kullanıcının yazdırdığı "KeyError" olduğu gibi kalır.
        self.assertEqual(satirlar[5], "KeyError")

    def test_zincirli_hata_izi(self):
        durum = {"iz": False}
        metin = ("Traceback (most recent call last):\n"
                 '  File "a.py", line 2, in <module>\n'
                 "KeyError: 'a'\n"
                 "\n"
                 "During handling of the above exception, another exception occurred:\n"
                 "\n"
                 "Traceback (most recent call last):\n"
                 '  File "a.py", line 4, in <module>\n'
                 "ValueError: x\n")
        satirlar = cc.metni_cevir(metin, durum).split("\n")
        self.assertTrue(satirlar[2].startswith("Sözlük Anahtar Hatası"))
        self.assertTrue(satirlar[8].startswith("Geçersiz Değer Hatası"))

    def test_siradan_satirlar_ve_satir_sonlari_korunur(self):
        metin = "selam dünya\r\n\r\n[INFO] Sunucu başladı\n1 + 1 = 2\n\n"
        self.assertEqual(cc.metni_cevir(metin, {"iz": False}), metin)
        self.assertEqual(cc.metni_cevir(metin), metin)

    def test_cevrilen_satirda_cr_korunur(self):
        self.assertEqual(cc.metni_cevir("Traceback (most recent call last):\r\nx\r\n"),
                         "Hata izi (en son çağrı en altta):\r\nx\r\n")


class Uyarilar(unittest.TestCase):
    def test_kullanici_dosyasindaki_uyari_satir_numarasina_doner(self):
        cc._onceki_kullanici_uyarisi = False
        yol = os.path.join("C:" if os.name == "nt" else "/tmp", "x", "turkce_kod_calisma.py")
        self.assertEqual(cc.satiri_cevir(f"{yol}:3: UserWarning: dikkat"),
                         "Satır 3: Uyarı: dikkat")
        # Ardından gelen kaynak satırı TürKod'a geri çevrilir.
        self.assertEqual(cc.satiri_cevir("  print(len(a))"), "  yazdır(uzunluk(a))")
        # Yalnızca bir satır: sonraki satır olduğu gibi kalır.
        self.assertEqual(cc.satiri_cevir("  print(len(a))"), "  print(len(a))")

    def test_kutuphane_uyarisi_onemsiz_notu(self):
        yol = os.path.join("C:" if os.name == "nt" else "", "py", "site-packages", "np", "x.py")
        sonuc = cc.satiri_cevir(f"{yol}:5: RuntimeWarning: divide by zero encountered in divide")
        self.assertIn("Çalışma Zamanı Uyarısı", sonuc)
        self.assertIn("kütüphanenin kendi kodunda", sonuc)
        cc._onceki_kullanici_uyarisi = False

    def test_gecersiz_kacis_dizisi(self):
        cc._onceki_kullanici_uyarisi = False
        sonuc = cc.satiri_cevir("/t/turkce_kod_calisma.py:4: SyntaxWarning: invalid escape sequence '\\d'")
        self.assertTrue(sonuc.startswith("Satır 4: Sözdizimi Uyarısı: "))
        self.assertIn("geçersiz bir kaçış dizisi", sonuc)
        cc._onceki_kullanici_uyarisi = False

    def test_ansi_renkli_ursina_uyarisi(self):
        sonuc = cc.satiri_cevir("\x1b[93mwarning: missing texture: 'a.png'\x1b[0m")
        self.assertNotIn("\x1b", sonuc)
        self.assertTrue(sonuc.startswith("Uyarı: Doku (resim) bulunamadı: 'a.png'"))


class ParcaliCikti(unittest.TestCase):
    def test_bolunmus_satirlar_birlestirilip_cevrilir(self):
        cikti = []
        c = cc.SatirCevirici(cikti.append, bekleme=0, aralik=0)
        for parca in ("selam\nTrace", "back (most recent call last):\n  File \"a.py\", li",
                      "ne 1, in <module>\nZeroDivisionError: divi", "sion by zero\nAdın: "):
            c.besle(parca)
        c.bitir()
        metin = "".join(cikti)
        self.assertEqual(metin.split("\n")[0], "selam")
        self.assertIn("Hata izi (en son çağrı en altta):\n", metin)
        self.assertIn('  Dosya "a.py", satır 1, <module> içinde\n', metin)
        self.assertIn("Sıfıra Bölme Hatası: bir sayı 0'a bölünemez!\n", metin)
        self.assertTrue(metin.endswith("Adın: "))

    def test_gercek_python_hata_izi(self):
        r = subprocess.run([sys.executable, "-c", "def f():\n    return 1/0\nf()\n"],
                           capture_output=True, text=True, timeout=60)
        cikti = []
        c = cc.SatirCevirici(cikti.append, bekleme=0, aralik=0)
        c.besle(r.stderr)
        c.bitir()
        metin = "".join(cikti)
        self.assertNotIn("Traceback", metin)
        self.assertNotIn(", line ", metin)
        self.assertIn("Sıfıra Bölme Hatası", metin)


class HataAciklamalari(unittest.TestCase):
    """runner.hata_aciklamasi: yeni başlayanların en sık gördüğü iletiler."""

    def _uret(self, kod):
        try:
            exec(kod, {})
        except BaseException as e:  # noqa: BLE001
            return type(e).__name__, str(e)
        self.fail(f"hata oluşmadı: {kod}")

    def test_sik_hatalar_turkce(self):
        kodlar = ["1/0", "[][1]", "{}['a']", "int('x')", "tanimsiz_ad", "None.x", "len(5)",
                  "1 + 'a'", "'a' + 1", "a, b = [1]", "for x in 5: pass", "[1].index(9)",
                  "1 < 'a'", "{[1]: 2}", "[].pop()", "','.join([1])", "s = 'ab'; s[0] = 'x'",
                  "import tanimsiz_modul_zz", "open('tanimsiz_dosya_zz.txt')"]
        for kod in kodlar:
            tip, mesaj = self._uret(kod)
            with self.subTest(kod=kod, mesaj=mesaj):
                self.assertNotEqual(runner.hata_aciklamasi(tip, mesaj).strip(), mesaj.strip())

    def test_liste_ve_metin_indeksi_tamsayi_olmali(self):
        # liste["a"], metin["x"]: yeni başlayanların çok sık yaptığı hata;
        # açıklama İngilizce kalıyordu ("slice indices" var, "list indices" yok).
        for kod in ("[1]['a']", "'ab'['a']", "[1][1.5]"):
            tip, mesaj = self._uret(kod)
            with self.subTest(kod=kod):
                aciklama = runner.hata_aciklamasi(tip, mesaj)
                self.assertNotIn("indices must be integers", aciklama)

    def test_ozyineleme_iletisi_yarim_cevrilmez(self):
        # HATA_MESAJLARI yalnızca baştaki parçayı değiştiriyor:
        # "...(sonsuz döngü olabilir)! while calling a Python object".
        for mesaj in ("maximum recursion depth exceeded while calling a Python object",
                      "maximum recursion depth exceeded in comparison"):
            with self.subTest(mesaj=mesaj):
                aciklama = runner.hata_aciklamasi("RecursionError", mesaj)
                self.assertIn("fonksiyon kendini çok fazla çağırdı", aciklama)
                self.assertNotIn("while calling", aciklama)
                self.assertNotIn("in comparison", aciklama)

    def test_ad_hatasi_turkod_adini_gosterir(self):
        self.assertEqual(runner.hata_aciklamasi("NameError", "name 'number' is not defined"),
                         "'sayı' adında bir değişken/fonksiyon tanımlı değil!")


class CalisanProgramdaHataSatiri(unittest.TestCase):
    """Çevrilen kod TürKod koduyla satır satır eşleşir; çalıştırıcının
    gösterdiği "Satır Numarası" TürKod dosyasındaki satır olmalı."""

    def _calistir(self, turkod):
        dizin = tempfile.mkdtemp(prefix="turkod_test_runner_")
        try:
            kod_yolu = os.path.join(dizin, "turkce_kod_calisma.py")
            with open(kod_yolu, "w", encoding="utf-8") as f:
                f.write(cevirici.turkce_kodu_donustur(turkod))
            yol = os.path.join(dizin, "runner.py")
            with open(yol, "w", encoding="utf-8") as f:
                f.write(runner.runner_kodu_uret(kod_yolu, ek_yollar=[dizin]))
            ortam = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
            return subprocess.run([sys.executable, "-X", "utf8", yol], cwd=dizin,
                                  capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", timeout=60, env=ortam)
        finally:
            shutil.rmtree(dizin, ignore_errors=True)

    def test_hata_satiri_turkod_satiri(self):
        ornekler = [
            ('m = """a\nb\nc"""\nx = [1]\nyazdır(x[5])\n', 5, "Liste İndeks Hatası"),
            ("fonksiyon f():\n    döndür 1 / 0\n\n\nf()\n", 2, "Sıfıra Bölme Hatası"),
            ("x = 1 + \\\n    2\ny = uzunluk(5)\n", 3, "Veri Tipi Hatası"),
            ('ad = "a"\n# yorum eğer\nyazdır(f"{ad + 1}")\n', 3, "Veri Tipi Hatası"),
            ("x = 1\r\ny = x / 0\r\n", 2, "Sıfıra Bölme Hatası"),
            ("\ufeffx = 1\ny = tanimsiz_ad\n", 2, "Tanımsız İsim Hatası"),
            ("den matematik içe_aktar (\n    karekök,\n    pi,\n)\nyazdır(karekök(-1))\n", 5,
             "Geçersiz Değer Hatası"),
            ("sınıf A:\n    fonksiyon b(kendisi):\n        döndür kendisi.yok\nA().b()\n", 3,
             "Özellik / Metot Bulunamadı Hatası"),
            ("eger Dogru ise:\n    yazdir(uzunluk(3))\n", 2, "Veri Tipi Hatası"),
        ]
        for kod, satir, tur in ornekler:
            with self.subTest(kod=kod):
                r = self._calistir(kod)
                self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                self.assertIn(f"Satır Numarası: {satir}", r.stdout)
                self.assertIn(f"[HATA]: {tur}", r.stdout)

    def test_basarili_program_cikti_ve_kodu(self):
        r = self._calistir("için i aralık(3):\n    yazdır(i, Doğru, Hiçlik)\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(r.stdout.split("\n")[:3],
                         ["0 Doğru Hiçlik", "1 Doğru Hiçlik", "2 Doğru Hiçlik"])


if __name__ == "__main__":
    unittest.main()
