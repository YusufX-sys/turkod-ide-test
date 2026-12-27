"""TYD oyunlarında (Godot hedefi) kullan dosya ve kullan tarih: rekor / oyun kaydı saklama.

Oyunun dosyaları Godot'un user:// klasöründe (oyunun kendi kayıt klasörü) durur:
<sistemin veri klasörü>/TurKod/oyun_kayitlari/<oyunun adı> (tyd_dili.oyun_kayit_klasoru).
Kitaplık: turkod_ide/tyd/kitaplik/oyun/tyd_hazir.gd (Python karşılığı standart.py ile aynı adlar,
çıktılar, iletiler ve JSON biçimi). Godot varsa oyunlar başsız (headless) çalıştırılır; testler
kayıt klasörünü geçici bir klasöre yönlendirir (APPDATA / XDG_DATA_HOME), gerçek kayıtlara
dokunmaz."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide import platform_katmani  # noqa: E402
from turkod_ide.diller import dil_bul  # noqa: E402
from turkod_ide.diller.tyd_dili import oyun_kayit_klasoru  # noqa: E402
from turkod_ide.tyd import alanlar as ALAN  # noqa: E402
from turkod_ide.tyd.cozumleyici import cozumle  # noqa: E402
from turkod_ide.tyd.denetci import denetle  # noqa: E402
from turkod_ide.tyd.gdscript_uretici import gdscripte  # noqa: E402
from tests.tyd.test_oyun import BOLUMLU, OYUN, UC_BOYUT  # noqa: E402
from tests.tyd.test_oyun_dene import DENE  # noqa: E402
from tests.tyd.test_standart import calistir  # noqa: E402

HAZIR_GD = os.path.join(KOK, "turkod_ide", "tyd", "kitaplik", "oyun", "tyd_hazir.gd")
STANDART = os.path.join(KOK, "turkod_ide", "tyd", "kitaplik", "standart.py")

# Oyunda ve Python'da aynı çıktıyı vermesi gereken program (şimdiki zamana bağlı satır yok).
ORTAK = '''kullan dosya
kullan tarih
puan = 42
dosya.kaydet("rekor", puan)
yazdır dosya.yükle("rekor") + 1
dosya.kaydet("liste", liste(1, 2.5, "a", doğru, yok, liste()))
yazdır dosya.yükle("liste")
dosya.kaydet("sözlük", sözlük("Ece": 90, "Ali": 70))
s = dosya.yükle("sözlük")
yazdır s, s.al("Ece")
dosya.kaydet("sayısözlük", sözlük(1: "bir", 2: "iki"))
yazdır dosya.yükle("sayısözlük")
tür Oyuncu:
    ad: yazı
    puan: sayı = 0
dosya.kaydet("oyuncu", Oyuncu("Ece", puan: 7))
o = dosya.yükle("oyuncu")
yazdır o, o.ad, o.puan, o.öğe(2), o.anahtarlar()
dosya.yaz("not.txt", "merhaba")
dosya.ekle("not.txt", "dünya")
dosya.ekle("not.txt", 3)
yazdır dosya.oku("not.txt")
yazdır dosya.satırlar("not.txt")
yazdır dosya.içindekiler()
dosya.sil("not.txt")
yazdır dosya.var_mı("not.txt"), dosya.var_mı("rekor")
t = tarih.oluştur(2026, 12, 3, saat: 14, dakika: 30)
yazdır t, t.uzun(), t.saat_yazısı(), t.gün_adı, t.ay_adı, t.haftanın_günü, t.yıl, t.ay, t.gün
yazdır t.ekle(gün: 40), t.ekle(hafta: -1000), t.ekle(saat: 9.5), t.ekle(saniye: 59)
yazdır tarih.oluştur(2024, 2, 29).gün_farkı(tarih.oluştur(2026, 12, 3))
yazdır t.saniye_farkı(t.ekle(dakika: 1.5)), t.önce_mi(t.ekle(saniye: 1)), t = tarih.oku("03.12.2026 14:30")
yazdır tarih.oku("03.12.2026"), tarih.oku("2026-12-03 07:05"), tarih.oku("1/2/1900")
yazdır tarih.oku("2026-12-03T07:05:09").saniye, tarih.oku(" 7:5 ").saat_yazısı()
yazdır tarih.oluştur(1, 1, 1).uzun(), tarih.oluştur(9999, 12, 31).uzun()
yazdır tarih.oluştur(1969, 12, 31, saat: 23).gün_adı, tarih.oluştur(1900, 3, 1).ekle(gün: -1)
dosya.kaydet("tarih", t)
yazdır dosya.yükle("tarih")
yazdır tarih.bugün().saat, tarih.şimdi().yıl >= 2026
dene:
    dosya.oku("yok.txt")
olmazsa:
    yazdır "1:", hata
dene:
    tarih.oluştur(2026, 2, 30)
olmazsa:
    yazdır "2:", hata
dene:
    tarih.oku("dün")
olmazsa:
    yazdır "3:", hata
dene:
    t.ekle(gün: "x")
olmazsa:
    yazdır "4:", hata
dene:
    dosya.yaz("bozuk", "[a")
    dosya.yükle("bozuk")
olmazsa:
    yazdır "5:", hata
dene:
    dosya.sil("yok.txt")
olmazsa:
    yazdır "6:", hata
'''

# Oyunda dışarı çıkan ya da klasör içeren adlar.
YASAK_ADLAR = ("../kaçak", "..", "alt/rekor", "C:rekor", "/etc/rekor", "", "a*b")
YASAK = "kullan oyun\nkullan dosya\n" + "".join(
    f'dene:\n    dosya.kaydet("{ad}", 1)\nolmazsa:\n    yazdır hata\n' for ad in YASAK_ADLAR) + \
    'dene:\n    dosya.içindekiler("..")\nolmazsa:\n    yazdır hata\n' \
    'yazdır dosya.içindekiler()\noyun.bitir()\n'

# Rekor: ilk çalışmada kaydedilir, ikinci çalışmada geri gelir (kitaptaki görev).
REKOR = '''kullan oyun
kullan dosya
oyun.ekran("Rekor Testi")
puan = 120
rekor = 0
eğer dosya.var_mı("rekor"):
    rekor = dosya.yükle("rekor")
yazdır "rekor:", rekor
eğer puan > rekor:
    dosya.kaydet("rekor", puan)
    yazdır "Yeni rekor!"
oyun.bitir()
'''


def _uret(kod):
    agac, t = cozumle(kod)
    b, t2 = denetle(agac)
    hatalar = [x.ileti for x in t + t2 if x.onem == "hata"]
    assert not hatalar, hatalar
    return gdscripte(agac, b)


def kodlar(kod):
    a, t = cozumle(kod)
    _, t2 = denetle(a)
    return [x.kod for x in t + t2 if x.onem == "hata"]


def _oyun(kod):
    """ORTAK program oyunda: başlığı verilir, sonunda oyun biter."""
    return "kullan oyun\noyun.ekran(\"Kayıt Testi\")\n" + kod + "oyun.bitir()\n"


class OyundaKayitDenetimi(unittest.TestCase):
    def test_dosya_ve_tarih_oyunda_olur(self):
        self.assertEqual(kodlar(_oyun(ORTAK)), [])
        self.assertEqual(kodlar("kullan oyun3b\nkullan tarih olarak t\nyazdır t.bugün()\n"), [])

    def test_veritabani_ve_internet_dosyayi_onerir(self):
        for alan in ("veritabanı", "internet"):
            a, t = cozumle(f"kullan oyun\nkullan {alan}\n")
            _, t2 = denetle(a)
            bulunan = [x for x in t + t2 if x.kod == "TYD0522"]
            self.assertEqual(len(bulunan), 1, alan)
            self.assertIn("dosya.kaydet(\"rekor\", puan)", bulunan[0].ileti)
        self.assertIn("TYD0518", kodlar("kullan oyun\nkullan yapay_zekâ\n"))

    def test_bekle_ve_klasor_oyunda_yok(self):
        self.assertIn("TYD0523", kodlar("kullan oyun\nkullan tarih\ntarih.bekle(1)\n"))
        self.assertIn("TYD0523", kodlar("kullan oyun\nkullan tarih olarak t\n"
                                        "komut f():\n    t.bekle(1)\n"))
        self.assertIn("TYD0524", kodlar('kullan oyun\nkullan dosya\ndosya.klasör_yap("a")\n'))
        # oyun dışında ikisi de olur
        self.assertEqual(kodlar('kullan tarih\nkullan dosya\ntarih.bekle(0)\n'
                                'dosya.klasör_yap("a")\n'), [])

    def test_uretim(self):
        gd = _uret(_oyun(ORTAK))
        self.assertIn('const HK = preload("res://tyd_hazir.gd")', gd)
        self.assertIn("v_dosya = HK.Dosya.new()", gd)
        self.assertIn("v_tarih = HK.Tarih.new()", gd)
        self.assertIn('T.uye_cagir(v_dosya, "kaydet", ["rekor", v_puan], {})', gd)
        gd = _uret("kullan oyun\nkullan tarih olarak t\nyazdır t.bugün()\n")
        self.assertIn("v_t = HK.Tarih.new()", gd)

    def test_eski_oyunlar_degismez(self):
        """dosya / tarih kullanmayan oyunların main.gd'sinde tyd_hazir.gd yok; dosya eklemek
        main.gd'ye yalnızca yükleme ve kurulum satırlarını ekler."""
        for kod in (OYUN, BOLUMLU, UC_BOYUT, "kullan oyun\n" + DENE):
            gd = _uret(kod)
            self.assertNotIn("tyd_hazir", gd)
            self.assertNotIn("HK", gd)
            ekli = _uret(kod + "kullan dosya\n")
            fark = [s for s in ekli.splitlines() if s not in gd.splitlines()]
            self.assertEqual([s.strip() for s in fark if not s.strip().startswith(("T.satir", "_st = "))],
                             ['const HK = preload("res://tyd_hazir.gd")', "var v_dosya = null",
                              "v_dosya = HK.Dosya.new()"])

    def test_kayit_klasoru(self):
        self.assertEqual(oyun_kayit_klasoru("Uzay Oyunu"), "TurKod/oyun_kayitlari/Uzay Oyunu")
        self.assertEqual(oyun_kayit_klasoru("Çılgın: Top?"), "TurKod/oyun_kayitlari/Çılgın_ Top_")
        self.assertEqual(oyun_kayit_klasoru("../.."), "TurKod/oyun_kayitlari/_")
        self.assertEqual(oyun_kayit_klasoru("  "), "TurKod/oyun_kayitlari/TYD oyunu")
        # aynı adlı iki oyun kayıtlarını karıştırmaz; oyun taşınınca klasör değişmez
        self.assertEqual(oyun_kayit_klasoru("Oyun", os.path.join("a", "top.tyd")), "TurKod/oyun_kayitlari/Oyun - top")
        self.assertEqual(oyun_kayit_klasoru("Oyun", os.path.join("b", "top.tyd")), "TurKod/oyun_kayitlari/Oyun - top")
        self.assertEqual(oyun_kayit_klasoru("Oyun", "uzay.tyd"), "TurKod/oyun_kayitlari/Oyun - uzay")
        self.assertEqual(oyun_kayit_klasoru("Oyun", "c\u0327ic\u0327ek.tyd"), "TurKod/oyun_kayitlari/Oyun - çiçek")
        hedef = tempfile.mkdtemp(prefix="tyd_oyun_kayit_")
        eski = os.environ.get("TYD_GODOT")
        os.environ["TYD_GODOT"] = sys.executable          # yalnızca "bulundu" desin
        try:
            _py, hata = dil_bul("a.tyd").hazirla(REKOR, hedef, hedef)
            self.assertIsNone(hata)
            with open(os.path.join(hedef, "oyun", "project.godot"), encoding="utf-8") as f:
                proje = f.read()
            self.assertIn("config/use_custom_user_dir=true", proje)
            self.assertIn('config/custom_user_dir_name="TurKod/oyun_kayitlari/Rekor Testi"', proje)
            self.assertTrue(os.path.isfile(os.path.join(hedef, "oyun", "tyd_hazir.gd")))
            # Çalıştır (editör ve terminal) dosyanın adını da iletir
            yol = os.path.join(hedef, "rekorum.tyd")
            with open(yol, "w", encoding="utf-8") as f:
                f.write(REKOR)
            from turkod_ide import calistirici
            h = calistirici.Hazirlik(yol)
            self.assertTrue(h.hazirla(), h.hatalar)
            try:
                with open(os.path.join(h._gecici, "oyun", "project.godot"), encoding="utf-8") as f:
                    self.assertIn('oyun_kayitlari/Rekor Testi - rekorum"', f.read())
            finally:
                h.temizle()
        finally:
            if eski is None:
                os.environ.pop("TYD_GODOT")
            else:
                os.environ["TYD_GODOT"] = eski
            shutil.rmtree(hedef, ignore_errors=True)

    def test_kitaplik_uyumu(self):
        """tyd_hazir.gd denetçinin bildiği bütün dosya / tarih / zaman üyelerini taşır; iletiler
        Python karşılığıyla aynıdır."""
        with open(HAZIR_GD, encoding="utf-8") as f:
            gd = f.read()
        with open(STANDART, encoding="utf-8") as f:
            py = f.read()
        for alan in ("dosya", "tarih"):
            for ad in ALAN.ALANLAR[alan]["uyeler"]:
                self.assertIn(f'"{ad}"', gd, f"{alan}.{ad}")
        for ad in ALAN.TURLER["zaman"]:
            self.assertIn(f'"{ad}"', gd, f"zaman.{ad}")
        for ileti in ("diye bir dosya bulamadım. Adını ve klasörünü kontrol et.",
                      "bir klasör, dosya değil.", "kaydet ile saklanmış bir dosyaya benzemiyor.",
                      "diye bir tarih yok.", "bir tarih olarak okunamadı; şöyle yaz: ",
                      "Karşılaştırmak için bir tarih ver (ör. tarih.bugün()).",
                      "ekle(...) ya da tarih.oluştur(...) kullan.",
                      "bir sayı olmalı; burada "):
            self.assertTrue(ileti in py, ileti)
            self.assertTrue(ileti in gd, ileti)
        isaret = re.search(r'_SOZLUK_ISARETI = "([^"]+)"', py).group(1)
        self.assertIn(f'const SOZLUK_ISARETI = "{isaret}"', gd)

    def test_python_ciktisi(self):
        d = tempfile.mkdtemp(prefix="tyd_kayit_py_")
        try:
            cikti = calistir(ORTAK, d)
        finally:
            shutil.rmtree(d, ignore_errors=True)
        self.assertEqual(cikti[0], "43")
        self.assertIn("1: \"yok.txt\" diye bir dosya bulamadım. Adını ve klasörünü kontrol et.",
                      cikti)


def _ortam(veri):
    # Godot'un veri klasörü: Windows'ta APPDATA, Linux'ta XDG_DATA_HOME, macOS'ta ev klasörünün içi.
    return dict(os.environ, APPDATA=veri, XDG_DATA_HOME=veri, **({"HOME": veri} if sys.platform == "darwin" else {}))


def _godot(test, kod, veri):
    """Oyunu başsız çalıştırır; (sonuç, çıktı satırları, kayıt klasörü)."""
    hedef = tempfile.mkdtemp(prefix="tyd_godot_kayit_")
    try:
        _py, hata = dil_bul("a.tyd").hazirla(kod, hedef, hedef)
        test.assertIsNone(hata)
        with open(os.path.join(hedef, "oyun", "project.godot"), encoding="utf-8") as f:
            ad = re.search(r'custom_user_dir_name="([^"]+)"', f.read()).group(1)
        r = subprocess.run([platform_katmani.godot_bul(), "--headless", "--quit-after", "3000",
                            "--path", os.path.join(hedef, "oyun")],
                           capture_output=True, encoding="utf-8", errors="replace", timeout=180,
                           env=_ortam(veri), **platform_katmani.gizli_surec_ayarlari())
        # boş satırlar da çıktıdır (dosya.oku'nun son satır sonu); motorun açılış satırları ve
        # ardındaki boş satırlar atlanır
        satirlar = [s for s in r.stdout.splitlines()
                    if not s.startswith(("Godot Engine v", "OpenGL API", "Vulkan"))]
        while satirlar and not satirlar[0]:
            satirlar.pop(0)
        while satirlar and not satirlar[-1]:
            satirlar.pop()
        if sys.platform == "darwin" and not os.path.isdir(os.path.join(veri, "TurKod")):
            veri = os.path.join(veri, "Library", "Application Support")
        return r, satirlar, os.path.join(veri, *ad.split("/"))
    finally:
        shutil.rmtree(hedef, ignore_errors=True)


@unittest.skipUnless(platform_katmani.godot_bul(), "Godot 4 bulunamadı")
class GodottaKayit(unittest.TestCase):
    def setUp(self):
        self.veri = tempfile.mkdtemp(prefix="tyd_kayit_veri_")

    def tearDown(self):
        shutil.rmtree(self.veri, ignore_errors=True)

    def test_python_ile_ayni(self):
        """Aynı program oyunda ve Python'da aynı çıktıyı verir; kaydet'in yazdığı dosyalar
        (JSON) bayt bayt aynıdır."""
        pdizin = tempfile.mkdtemp(prefix="tyd_kayit_py_")
        try:
            beklenen = calistir(ORTAK, pdizin)
            r, satirlar, klasor = _godot(self, _oyun(ORTAK), self.veri)
            self.assertEqual(satirlar, beklenen, r.stderr[-3000:])
            self.assertNotIn("SCRIPT ERROR", r.stderr)
            for ad in ("rekor", "liste", "sözlük", "sayısözlük", "oyuncu", "tarih"):
                with open(os.path.join(pdizin, ad), "rb") as f, \
                        open(os.path.join(klasor, ad), "rb") as g:
                    self.assertEqual(g.read(), f.read(), ad)
        finally:
            shutil.rmtree(pdizin, ignore_errors=True)

    def test_rekor_sonraki_oyunda_durur(self):
        r, satirlar, klasor = _godot(self, REKOR, self.veri)
        self.assertEqual(satirlar, ["rekor: 0", "Yeni rekor!"], r.stderr[-3000:])
        self.assertTrue(klasor.endswith(os.path.join("TurKod", "oyun_kayitlari", "Rekor Testi")))
        self.assertTrue(os.path.isfile(os.path.join(klasor, "rekor")))
        r, satirlar, _k = _godot(self, REKOR, self.veri)          # aynı yer, ikinci kez
        self.assertEqual(satirlar, ["rekor: 120"], r.stderr[-3000:])

    def test_yasakli_yollar(self):
        r, satirlar, klasor = _godot(self, YASAK, self.veri)
        self.assertEqual(len(satirlar), len(YASAK_ADLAR) + 2, (satirlar, r.stderr[-3000:]))
        for s in satirlar[:len(YASAK_ADLAR)]:
            self.assertTrue("bir dosya adı olarak kullanılamaz" in s or "adı boş olamaz" in s, s)
        self.assertIn("yalnızca oyunun kendi kayıt klasörüne", satirlar[-2])
        self.assertEqual(satirlar[-1], "liste()")                    # hiçbir şey yazılmadı
        # kayıt klasörünün dışına (ve içinde bir klasöre) hiçbir dosya yazılmadı
        for kok, _d, dosyalar in os.walk(self.veri):
            for d in dosyalar:
                self.assertTrue(os.path.join(kok, d).startswith(os.path.join(klasor, "logs")),
                                os.path.join(kok, d))


if __name__ == "__main__":
    unittest.main()
