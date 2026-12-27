"""TYD oyun alanı: denetim, GDScript üretimi ve (Godot varsa) Python ile eşlik."""
import os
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
from turkod_ide.tyd.cozumleyici import cozumle  # noqa: E402
from turkod_ide.tyd.denetci import denetle  # noqa: E402
from turkod_ide.tyd.gdscript_uretici import gd_kodla, gdscripte  # noqa: E402
from tests.tyd.test_ara_temsil import PROGRAMLAR, python_ciktisi  # noqa: E402

OYUN = '''kullan oyun
oyun.ekran("Deneme", genişlik: 400, yükseklik: 300, arka: "lacivert")
top = oyun.daire(100, 0, yarıçap: 10, renk: "sarı")
komut her_kare(süre):
    top.y = top.y + 100 * süre
komut tuşa_basılınca(tuş):
    eğer tuş = "esc":
        oyun.bitir()
'''


GIRDISIZ_OLAYLAR = '''kullan oyun
top = oyun.daire(100, 0, yarıçap: 10)
komut her_kare():
    top.y = top.y + 3
    eğer top.y > 5:
        yazdır "düştü"
        oyun.bitir()
komut tuşa_basılınca():
    oyun.bitir()
komut çarpışınca(a):
    yazdır a
'''


BOLUMLU = '''kullan oyun
oyun.ekran("Bölümler", genişlik: 400, yükseklik: 300)
oyun.karo("o", renk: "sarı", fizik: "yok")
oyun.karo("k", resim: "k.png")
t = 0
aşama = 0
oyuncu = yok
komut menü():
    oyun.yazı("Menü", 10, 10, ekrana_sabit: doğru)
komut bölüm():
    oyun.harita(liste("........", "..o..o..", "####kk##"), boyut: 50)
    oyuncu = oyun.resim("a.png", 100, 60, fizik: "karakter")
    oyuncu.animasyon_ekle("yürü", liste("a.png", "b.png"), hız: 20)
    oyuncu.oynat("yürü")
    oyuncu.ters = doğru
    oyun.kamera(oyuncu, yakınlık: 2)
oyun.sahne("menü", geçiş: "yok")
komut her_kare(süre):
    t = t + süre
    eğer aşama = 0 ve t > 0.2:
        aşama = 1
        yazdır oyun.sahne_adı()
        oyun.sahne("bölüm")
    eğer aşama = 1 ve t > 2:
        aşama = 2
        yazdır oyun.sahne_adı(), uzunluk(oyun.karolar("o")), uzunluk(oyun.karolar("#")), oyuncu.ters
        yazdır oyuncu.yerde_mi(), oyuncu.ekranda_mı()
        oyun.sahne("menü", geçiş: "yok")
    eğer aşama = 2 ve t > 2.3:
        yazdır uzunluk(oyun.karolar("o")), oyun.sahne_adı()
        oyun.bitir()
'''


UC_BOYUT = '''kullan oyun3b olarak oyun
oyun.ekran("Küpler", genişlik: 640, yükseklik: 400)
z = oyun.zemin()
k = oyun.küp(0, 0.5, 0, renk: "kırmızı")
t = oyun.küre(3, 0.5, 0, yarıçap: 0.5, renk: "mavi")
oyun.kamera_izle(k)
oyun.yazı("Küpler", 16, 12, boyut: 24)
süre_top = 0
aşama = 0
komut her_kare(süre):
    süre_top = süre_top + süre
    k.x = k.x + 2 * süre
    k.döndür(0, 90 * süre, 0)
    eğer aşama = 0 ve k.çarpıştı_mı(t):
        aşama = 1
        yazdır "çarptı", k.x > 1.5, k.çarpıştı_mı(z)
        oyun.bitir()
    eğer süre_top > 5:
        yazdır "zaman doldu"
        oyun.bitir()
'''


def _png(yol, renk=(255, 0, 0)):
    """8x8 tek renkli PNG (test resmi)."""
    import struct
    import zlib
    ham = b"".join(b"\x00" + bytes(renk) * 8 for _ in range(8))

    def parca(tur, veri):
        return (struct.pack(">I", len(veri)) + tur + veri
                + struct.pack(">I", zlib.crc32(tur + veri) & 0xFFFFFFFF))
    with open(yol, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + parca(b"IHDR", struct.pack(">IIBBBBB", 8, 8, 8, 2, 0, 0, 0))
                + parca(b"IDAT", zlib.compress(ham)) + parca(b"IEND", b""))


def kodlar(k):
    a, t = cozumle(k)
    _, t2 = denetle(a)
    return [x.kod for x in t + t2 if x.onem == "hata"]


KISA_YOLLAR = '''extends SceneTree
const T = preload("res://tyd.gd")
func dene(islev: Callable) -> Array:
	T.bekleyen = null
	T.dene_derinligi = 1
	var r = islev.call()
	return [typeof(r), str(r), T.bekleyen]
func _initialize():
	var k := {"+": T.topla, "-": T.cikar, "*": T.carp, "/": T.bol, "%": T.kalan, "<": T.az, ">": T.cok,
		"<=": T.en_cok, ">=": T.en_az, "=": T.ayni, "<>": T.baska}
	var d := [0, 1, -3, 7, 0.0, 2.5, -0.5, 6.0, 1 << 30, 1 << 40, 1 << 61, 9223372036854775807,
		-9223372036854775807 - 1, 1e19, 0.1 + 0.2, "a", "ç", "", true, null, [1, 2]]
	var n := 0
	for islem in k:
		for a in d:
			for b in d:
				n += 1
				var x := dene(func(): return T.islem(islem, a, b))
				var y := dene(func(): return k[islem].call(a, b))
				if x != y:
					print(islem, " ", a, " ", b, " ", x, " ", y)
	T.bekleyen = null
	T.dene_derinligi = 0
	T.durdu = true
	for islem in ["<", ">", "<=", ">=", "=", "<>"]:
		if k[islem].call(1, 1) or k[islem].call(1, 2) or k[islem].call(2, 1):
			print("durmuş oyunda doğru: ", islem)
	print(n, " karşılaştırma")
	quit()
'''


class Denetim(unittest.TestCase):
    def test_oyun_hatalari(self):
        self.assertEqual(kodlar(OYUN), [])
        on = "kullan oyun\nt = oyun.daire(1, 2)\n"
        self.assertIn("TYD0306", kodlar(on + "t.xx = 3\n"))
        self.assertIn("TYD0313", kodlar(on + "t.git = 3\n"))
        self.assertIn("TYD0314", kodlar(on + 't.x = "a"\n'))
        self.assertIn("TYD0311", kodlar(on + 'yazdır oyun.tuş("sl")\n'))
        self.assertIn("TYD0311", kodlar('kullan oyun\nt = oyun.kare(1, 2, renk: "kirmizi")\n'))
        self.assertEqual(kodlar('kullan oyun\nt = oyun.kare(1, 2, renk: "#FF8800")\n'), [])
        self.assertIn("TYD0518", kodlar('kullan oyun\npencere:\n    yazı "a"\n'))
        self.assertIn("TYD0518", kodlar("kullan oyun\nkullan yapay_zekâ\n"))

    def test_fizik_ve_ses(self):
        on = "kullan oyun\n"
        self.assertEqual(kodlar(on + 'z = oyun.kare(1, 2, fizik: "sabit")\n'
                                'o = oyun.daire(1, 2, fizik: "dinamik", sekme: 0.8, kütle: 2)\n'
                                'o.it(10, 0)\no.hız_x = 5\nyazdır o.yerde_mi()\n'
                                'oyun.yerçekimi(0)\noyun.duvarlar()\n'
                                'oyun.ses("para")\noyun.ses("benim.wav", düzey: 0.5)\n'
                                'oyun.müzik("tema.ogg")\noyun.müzik_durdur()\n'
                                'komut çarpışınca(a, b):\n    yazdır a, b\n'), [])
        self.assertIn("TYD0311", kodlar(on + 'o = oyun.kare(1, 2, fizik: "dinamk")\n'))
        self.assertIn("TYD0311", kodlar(on + 'oyun.ses("zıpla")\n'))
        self.assertIn("TYD0308", kodlar(on + 'o = oyun.kare(1, 2, sekmek: 1)\n'))

    def test_kamera_sahne_harita(self):
        self.assertEqual(kodlar(BOLUMLU), [])
        on = "kullan oyun\n"
        self.assertIn("TYD0521", kodlar(on + 'oyun.sahne("menü")\n'))
        self.assertIn("TYD0521", kodlar(on + 'komut menü(a):\n    yazdır a\noyun.sahne("menü")\n'))
        self.assertIn("TYD0311", kodlar(on + 'komut m():\n    yazdır 1\noyun.sahne("m", geçiş: "kara")\n'))
        self.assertIn("TYD0311", kodlar(on + 'oyun.karo("o", fizik: "yk")\n'))
        self.assertIn("TYD0314", kodlar(on + 'o = oyun.kare(1, 2)\no.ters = 3\n'))
        self.assertIn("TYD0308", kodlar(on + 'oyun.kamera(yok, yakinlik: 2)\n'))

    def test_uc_boyut(self):
        self.assertEqual(kodlar(UC_BOYUT), [])
        on = "kullan oyun3b\n"
        self.assertIn("TYD0306", kodlar(on + "k = oyun3b.küp(0, 0, 0)\nk.w = 1\n"))
        self.assertIn("TYD0303", kodlar(on + "k = oyun3b.küp(0, 0)\n"))
        self.assertIn("TYD0311", kodlar(on + 'k = oyun3b.küre(0, 0, 0, renk: "mavii")\n'))
        self.assertIn("TYD0306", kodlar(on + "oyun3b.kare(1, 2)\n"))   # 2D nesnesi 3D'de yok
        self.assertIn("TYD0522", kodlar(on + "kullan internet\n"))   # tarih/dosya oyunda olur
        a, _ = cozumle(UC_BOYUT)
        b, _ = denetle(a)
        self.assertTrue(b.oyun)
        self.assertIn("v_oyun = O3.Oyun3B.new(self)", gdscripte(a, b))

    def test_simge(self):
        from turkod_ide.tyd_exe import _oyun_simgesi
        self.assertEqual(kodlar('kullan oyun\noyun.ekran("A", simge: "kedi.png")\n'), [])
        d = tempfile.mkdtemp()
        try:
            _png(os.path.join(d, "kedi.png"))
            iletiler = []
            a, _ = cozumle('kullan oyun\noyun.ekran("A", simge: "kedi.png")\n')
            self.assertEqual(_oyun_simgesi(a, d, {}, iletiler.append), os.path.join(d, "kedi.png"))
            a, _ = cozumle('kullan oyun\noyun.ekran("A")\n')
            self.assertTrue(_oyun_simgesi(a, d, {}, iletiler.append).endswith("program-logo.ico"))
            self.assertTrue(_oyun_simgesi(a, d, {"simge": "yok.ico"}, iletiler.append)
                            .endswith("program-logo.ico"))
            self.assertIn("Simge bulunamadı", iletiler[-1])
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_dosyalar_exe_icin_toplanir(self):
        from turkod_ide.tyd_exe import _oyun_dosyalari
        d = tempfile.mkdtemp()
        try:
            for ad in ("a.png", "b.png", "k.png", "yok.txt"):
                open(os.path.join(d, ad), "wb").close()
            a, _ = cozumle(BOLUMLU)
            self.assertEqual(sorted(y for y, _t in _oyun_dosyalari(a, d)), ["a.png", "b.png", "k.png"])
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_parca_parca_yazilan_ve_kitapliktaki_dosyalar(self):
        """"yürü{i}.png" ve "yürü" + i + ".png" kareleri, kullanılan kitaplığın resimleri de alınır."""
        from turkod_ide.diller.tyd_dili import _cozumle_denetle
        from turkod_ide.tyd_exe import _oyun_dosyalari
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "kare"))
            for ad in ("yürü1.png", "yürü2.png", "kare/k1.png", "kare/k2.txt", "gizli.png", "ortak.png", "yürü.txt"):
                open(os.path.join(d, *ad.split("/")), "wb").close()
            with open(os.path.join(d, "t.tyd"), "w", encoding="utf-8") as f:
                f.write('kullan oyun\nkomut kur():\n    oyun.resim("ortak.png", 1, 1)\n')
            agac, bilgi, _t = _cozumle_denetle(
                'kullan oyun\nkullan "t.tyd" olarak t\nt.kur()\ni = 1\nk = oyun.resim("yürü{i}.png", 1, 1)\n'
                'm = oyun.resim("kare/k" + i + ".png", 1, 1)\nyazdır "bitti" + i + "."\n', d)
            self.assertEqual(sorted(y for y, _t in _oyun_dosyalari(agac, d, bilgi)),
                             ["kare/k1.png", "ortak.png", "yürü1.png", "yürü2.png"])


class Uretim(unittest.TestCase):
    def test_gdscript(self):
        a, _ = cozumle(OYUN)
        b, _ = denetle(a)
        gd = gdscripte(a, b, "C:/oyun", hizli=False)
        self.assertIn("extends Node2D", gd)
        self.assertIn("v_oyun = O.Oyun.new(self)", gd)
        self.assertIn('T.ata(v_top, "y", T.topla(T.uye(v_top, "y"), '
                      'T.carp(100, v_s_ufc_re)))', gd)
        self.assertIn("func _process(delta):", gd)
        self.assertIn("(T.tus_adi(olay))", gd)
        self.assertEqual(gd_kodla("tuşa_basılınca"), "tu_u15f_a_bas_u131_l_u131_nca")

    def test_girdisiz_olay_komutlari(self):
        """komut her_kare(): süre istemeden yazılabilir; Godot'a yazılan kadar girdi verilir."""
        agac, _t = cozumle(GIRDISIZ_OLAYLAR)
        bilgi, _t = denetle(agac)
        gd = gdscripte(agac, bilgi)
        for ad, cagri in (("her_kare", "()"), ("tuşa_basılınca", "()"), ("çarpışınca", "(a)")):
            self.assertIn(f"\tk_{gd_kodla(ad)}{cagri}\n", gd)

    def test_kosullar(self):
        """Yavaş yol: karşılaştırma koşulda T.kosul istemez; öbür koşullar ister."""
        def satirlar(kosul):
            a, t = cozumle("kullan oyun\ni = 1\nb = doğru\nl = liste(1)\ntop = oyun.daire(1, 2)\n"
                           f"eğer {kosul}:\n    yazdır i\n")
            b, t2 = denetle(a)
            self.assertFalse([x for x in t + t2 if x.onem == "hata"])
            return next(s.strip() for s in gdscripte(a, b, "", hizli=False).splitlines() if s.strip().startswith("if "))
        for kosul, beklenen in (
                ("i % 2 = 0", "if T.ayni(T.kalan(v_i, 2), 0):"),
                ("(i <= 3)", "if T.en_cok(v_i, 3):"),
                ("i <> 3 ve b", "if (T.baska(v_i, 3) and T.kosul(v_b)):"),
                ("b", "if T.kosul(v_b):"),
                ("değil i < 3", "if T.kosul(T.degil(T.az(v_i, 3))):"),
                ("l.içerir(1)", 'if T.kosul(T.uye_cagir(v_l, "içerir", [1], {})):')):
            self.assertEqual(satirlar(kosul), beklenen)

    def test_proje_kurulur(self):
        hedef = tempfile.mkdtemp(prefix="tyd_oyun_")
        try:
            eski = os.environ.get("TYD_GODOT")
            os.environ["TYD_GODOT"] = sys.executable      # yalnızca "bulundu" desin
            try:
                py, hata = dil_bul("a.tyd").hazirla(OYUN, hedef, hedef)
            finally:
                if eski is None:
                    os.environ.pop("TYD_GODOT")
                else:
                    os.environ["TYD_GODOT"] = eski
            self.assertIsNone(hata)
            for ad in ("project.godot", "main.tscn", "main.gd", "tyd.gd", "tyd_oyun.gd",
                       "simge.ico", "simge.dat"):
                self.assertTrue(os.path.isfile(os.path.join(hedef, "oyun", ad)), ad)
            with open(os.path.join(hedef, "oyun", "project.godot"), encoding="utf-8") as f:
                self.assertIn('config/windows_native_icon="res://simge.ico"', f.read())
            self.assertIn("--path", py)
        finally:
            shutil.rmtree(hedef, ignore_errors=True)


@unittest.skipUnless(platform_katmani.godot_bul(), "Godot 4 bulunamadı")
class GodotEsligi(unittest.TestCase):
    """Aynı programlar Godot'ta da Python'daki çıktıyı verir (değer anlamı eşliği)."""

    def test_oyun_exe(self):
        """Oyun EXE'si: paket (.pck), çalıştırıcı ve kullanılan dosyalar bir klasörde."""
        from turkod_ide.tyd_exe import tyd_exe_yap
        kaynak = tempfile.mkdtemp(prefix="tyd_oyun_kaynak_")
        try:
            os.makedirs(os.path.join(kaynak, "sesler"))
            with open(os.path.join(kaynak, "sesler", "bip.wav"), "wb") as f:
                f.write(b"RIFF")
            dosya = os.path.join(kaynak, "deneme_oyun.tyd")
            with open(dosya, "w", encoding="utf-8") as f:
                f.write('kullan oyun\noyun.ses("sesler/bip.wav")\noyun.ses("para")\n'
                        'k = oyun.kare(10, 10)\n')
            iletiler = []
            program = tyd_exe_yap(dosya, {}, iletiler.append)
            self.assertIsNotNone(program, iletiler)
            klasor = os.path.join(kaynak, "deneme_oyun")
            pck = os.path.join(klasor, "deneme_oyun.app", "Contents", "Resources", "Godot.pck") \
                if sys.platform == "darwin" else os.path.join(klasor, "deneme_oyun.pck")
            self.assertTrue(os.path.isfile(pck), iletiler)
            self.assertTrue(os.path.isfile(os.path.join(klasor, "sesler", "bip.wav")))
        finally:
            shutil.rmtree(kaynak, ignore_errors=True)

    def test_fizik_karakter_iner_ve_ziplar(self):
        godot = platform_katmani.godot_bul()
        hedef = tempfile.mkdtemp(prefix="tyd_godot_")
        try:
            k = ('kullan oyun\n'
                 'z = oyun.kare(450, 505, genişlik: 900, yükseklik: 30, fizik: "sabit")\n'
                 'o = oyun.kare(100, 440, genişlik: 36, yükseklik: 48, fizik: "karakter")\n'
                 'oyun.ses("zıplama")\nn = 0\nkomut her_kare(süre):\n    n = n + 1\n'
                 '    eğer n = 30:\n        yazdır o.yerde_mi(), yuvarla(o.y)\n'
                 '        o.hız_y = -700\n'
                 '    eğer n = 45:\n        yazdır o.yerde_mi(), o.y < 460\n        oyun.bitir()\n')
            _py, hata = dil_bul("a.tyd").hazirla(k, hedef, hedef)
            self.assertIsNone(hata)
            r = subprocess.run([godot, "--headless", "--path", os.path.join(hedef, "oyun")],
                               capture_output=True, encoding="utf-8", errors="replace",
                               timeout=120, **platform_katmani.gizli_surec_ayarlari())
            satirlar = [s for s in r.stdout.splitlines() if s and not s.startswith("Godot Engine")]
            self.assertEqual(satirlar, ["doğru 466", "yanlış doğru"], r.stderr[-1500:])
        finally:
            shutil.rmtree(hedef, ignore_errors=True)

    def test_girdisiz_her_kare_calisir(self):
        hedef = tempfile.mkdtemp(prefix="tyd_godot_")
        self.addCleanup(shutil.rmtree, hedef, True)
        _py, hata = dil_bul("a.tyd").hazirla(GIRDISIZ_OLAYLAR, hedef, hedef)
        self.assertIsNone(hata)
        r = subprocess.run([platform_katmani.godot_bul(), "--headless", "--path", os.path.join(hedef, "oyun")],
                           capture_output=True, encoding="utf-8", timeout=60,
                           **platform_katmani.gizli_surec_ayarlari())
        self.assertIn("düştü", r.stdout, r.stdout + r.stderr)
        self.assertNotIn("Parse Error", r.stdout + r.stderr)

    def test_uc_boyut_carpisma(self):
        godot = platform_katmani.godot_bul()
        hedef = tempfile.mkdtemp(prefix="tyd_godot_")
        try:
            _py, hata = dil_bul("a.tyd").hazirla(UC_BOYUT, hedef, hedef)
            self.assertIsNone(hata)
            r = subprocess.run([godot, "--headless", "--path", os.path.join(hedef, "oyun")],
                               capture_output=True, encoding="utf-8", errors="replace",
                               timeout=120, **platform_katmani.gizli_surec_ayarlari())
            satirlar = [s for s in r.stdout.splitlines() if s and not s.startswith("Godot Engine")]
            self.assertEqual(satirlar, ["çarptı doğru doğru"], r.stdout[-1500:] + r.stderr[-1500:])
        finally:
            shutil.rmtree(hedef, ignore_errors=True)

    def test_kamera_sahne_harita_animasyon(self):
        godot = platform_katmani.godot_bul()
        hedef = tempfile.mkdtemp(prefix="tyd_godot_")
        try:
            for ad, renk in (("a.png", (255, 0, 0)), ("b.png", (0, 255, 0)), ("k.png", (0, 0, 255))):
                _png(os.path.join(hedef, ad), renk)
            _py, hata = dil_bul("a.tyd").hazirla(BOLUMLU, hedef, hedef)
            self.assertIsNone(hata)
            r = subprocess.run([godot, "--headless", "--path", os.path.join(hedef, "oyun")],
                               capture_output=True, encoding="utf-8", errors="replace",
                               timeout=120, **platform_katmani.gizli_surec_ayarlari())
            satirlar = [s for s in r.stdout.splitlines() if s and not s.startswith("Godot Engine")]
            self.assertEqual(satirlar, ["menü", "bölüm 2 6 doğru", "doğru doğru", "0 menü"],
                             r.stdout[-1500:] + r.stderr[-1500:])
        finally:
            shutil.rmtree(hedef, ignore_errors=True)

    def test_kisa_yollar_islem_ile_ayni(self):
        """main.gd'nin kullandığı kısa yollar her değer çiftinde T.islem ile aynı sonucu (ve türü),
        yanlış türde aynı iletiyi verir; durmuş oyunda karşılaştırmalar yanlış döner."""
        hedef = tempfile.mkdtemp(prefix="tyd_godot_")
        try:
            _py, hata = dil_bul("a.tyd").hazirla("kullan oyun\noyun.bitir()\n", hedef, hedef)
            self.assertIsNone(hata)
            with open(os.path.join(hedef, "oyun", "esitlik.gd"), "w", encoding="utf-8") as f:
                f.write(KISA_YOLLAR)
            r = subprocess.run([platform_katmani.godot_bul(), "--headless", "--path",
                                os.path.join(hedef, "oyun"), "--script", "res://esitlik.gd"],
                               capture_output=True, encoding="utf-8", errors="replace",
                               timeout=120, **platform_katmani.gizli_surec_ayarlari())
            satirlar = [s for s in r.stdout.splitlines() if s and not s.startswith("Godot Engine")]
            self.assertEqual(satirlar, ["4851 karşılaştırma"], r.stderr[-1500:])
        finally:
            shutil.rmtree(hedef, ignore_errors=True)

    def test_python_ile_ayni(self):
        godot = platform_katmani.godot_bul()
        hedef = tempfile.mkdtemp(prefix="tyd_godot_")
        try:
            kaynak = PROGRAMLAR["sayilar"] + PROGRAMLAR["liste"] + PROGRAMLAR["yazi"] \
                + PROGRAMLAR["dongu"] + PROGRAMLAR["komut"]
            beklenen = python_ciktisi(kaynak)
            _py, hata = dil_bul("a.tyd").hazirla("kullan oyun\n" + kaynak + "oyun.bitir()\n",
                                                 hedef, hedef)
            self.assertIsNone(hata)
            r = subprocess.run([godot, "--headless", "--path", os.path.join(hedef, "oyun")],
                               capture_output=True, encoding="utf-8", errors="replace",
                               timeout=120, **platform_katmani.gizli_surec_ayarlari())
            satirlar = [s for s in r.stdout.splitlines()
                        if s and not s.startswith(("Godot Engine v", "OpenGL API", "Vulkan"))]
            self.assertEqual("\n".join(satirlar) + "\n", beklenen, r.stderr[-2000:])
        finally:
            shutil.rmtree(hedef, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
