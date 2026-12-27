"""Oyunlarda fare ve dokunma: denetim, üretim ve (Godot varsa) gerçek motorda basmalar."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide import platform_katmani, tyd_araclari  # noqa: E402
from turkod_ide.diller.tyd_dili import _cozumle_denetle, oyun_projesi_yaz  # noqa: E402
from turkod_ide.tyd.gdscript_uretici import gdscripte  # noqa: E402

BALON = '''kullan oyun
oyun.ekran("Balon", genişlik: 400, yükseklik: 300)
balon = oyun.daire(100, 100, yarıçap: 20, renk: "kırmızı")
kutu = oyun.kare(200, 100, genişlik: 100, yükseklik: 20, renk: "mavi")
kutu.açı = 90
üst = oyun.kare(100, 100, genişlik: 10, yükseklik: 10)
gizli = oyun.kare(300, 200)
gizli.görünür = yanlış
puan = oyun.yazı("Puan", 10, 10, ekrana_sabit: doğru)
top = oyun.kare(350, 50, genişlik: 20, yükseklik: 20, fizik: "sabit")
komut ekrana_basılınca(x, y):
    yazdır "ekran", x, y, oyun.basılı()
komut nesneye_basılınca(nesne):
    eğer nesne = balon:
        yazdır "balon"
        balon.sil()
    değilse eğer nesne = üst:
        yazdır "üst"
        üst.sil()
    değilse:
        yazdır "başka", nesne = kutu, nesne = puan, nesne = top
'''

# Ana sahneyi açar, verilen basmaları yapar (F: fare, P: parmak), araya kareler koyar.
DENEYEN = '''extends SceneTree
const T = preload("res://tyd.gd")
var kok_dugum
func fare(x, y, bas = null):
	var o = InputEventMouseMotion.new() if bas == null else InputEventMouseButton.new()
	if bas != null:
		o.button_index = MOUSE_BUTTON_LEFT
		o.pressed = bas
	o.position = Vector2(x, y)
	root.push_input(o, true)
func parmak(no, x, y, bas = null):
	var o = InputEventScreenDrag.new() if bas == null else InputEventScreenTouch.new()
	o.index = no
	if bas != null:
		o.pressed = bas
	o.position = Vector2(x, y)
	root.push_input(o, true)
func kare(n = 2):
	for i in n:
		await process_frame
func _initialize():
	kok_dugum = load("res://main.tscn").instantiate()
	root.add_child(kok_dugum)
	await kare(3)
BASMALAR
	print("bitti")
	quit()
'''


def teshisler(kod):
    return [(t.kod, t.onem) for t in _cozumle_denetle(kod, None)[2]]


def ileti(kod, no):
    return next(t for t in _cozumle_denetle(kod, None)[2] if t.kod == no)


class Denetim(unittest.TestCase):
    def test_dogru_program(self):
        self.assertEqual(teshisler(BALON), [])
        self.assertEqual(teshisler('''kullan oyun3b
k = oyun3b.küp(0, 0, 0)
oyun3b.ekran_tuşu("sol", 60, 300, boyut: 80, renk: "sarı")
oyun3b.ekran_tuşu("boşluk", 300, 300, yazı: "Zıpla")
komut nesneye_basılınca(n):
    n.x = n.x + 1
komut her_kare(süre):
    eğer oyun3b.basılı() ve oyun3b.fare_x > 100:
        k.x = k.x + süre
'''), [])

    def test_girdisiz_olaylar(self):
        kod = ('kullan oyun\noyun.ekran("a")\nkomut ekrana_basılınca():\n    yazdır 1\n'
               'komut nesneye_basılınca():\n    yazdır 2\n')
        self.assertEqual(teshisler(kod), [])
        gd = _uret(kod)
        self.assertIn("func tyd_ekrana_basildi(x, y):\n\tif T.durdu: return\n\tk_ekrana_bas_u131_l_u131_nca()", gd)
        self.assertIn("func tyd_nesneye_basildi(nesne):", gd)

    def test_fazla_girdi(self):
        t = ileti('kullan oyun\noyun.ekran("a")\nkomut ekrana_basılınca(x, y, z):\n    yazdır x\n', "TYD0320")
        self.assertIn("komut ekrana_basılınca(x, y):", t.ileti)

    def test_baska_adlar_soylenir(self):
        for ad, girdi, dogru in (("fareye_basılınca", "", "ekrana_basılınca"),
                                 ("tıklayınca", "n", "nesneye_basılınca"), ("ekrana_dokununca", "x, y", "ekrana_basılınca"),
                                 ("ekrana_basilinca", "x, y", "ekrana_basılınca"),
                                 ("nesneye_basınca", "nesne", "nesneye_basılınca")):
            with self.subTest(ad):
                t = ileti(f'kullan oyun\noyun.ekran("a")\nkomut {ad}({girdi}):\n    yazdır 1\n', "TYD0918")
                self.assertEqual(t.oneriler[0][1], dogru)

    def test_tiklaninca_oyunda(self):
        """tıklanınca pencerenin sözcüğü: oyunda olayın adı söylenir, Akıllı Düzelt onu yazar."""
        from tests.tyd.test_akilli_duzelt import duzelt
        for girdi, dogru in (("x, y", "ekrana_basılınca"), ("", "ekrana_basılınca"), ("n", "nesneye_basılınca")):
            kod = f'kullan oyun\noyun.ekran("a")\nkomut tıklanınca({girdi}):\n    yazdır 1\n'
            self.assertIn(dogru, ileti(kod, "TYD0204").metin())
            self.assertEqual(duzelt(kod)["kod"], kod.replace("tıklanınca", dogru))
        kod = 'kullan oyun\noyun.ekran("a")\ntıklanınca:\n    yazdır 1\n'
        self.assertIn("ekrana_basılınca", ileti(kod, "TYD0100").metin())
        self.assertNotIn("oyun.kare", duzelt("kullan oyun\nyazdır oyun.fare\n")["kod"])

    def test_cagrilan_komuta_karisilmaz(self):
        kod = 'kullan oyun\noyun.ekran("a")\nkomut basılınca(x, y):\n    yazdır x\nbasılınca(1, 2)\n'
        self.assertEqual(teshisler(kod), [])

    def test_fare_yeri_degistirilemez(self):
        for alan in ("oyun", "oyun3b"):
            t = ileti(f"kullan {alan}\n{alan}.fare_x = 5\n", "TYD0316")
            self.assertIn(f"{alan}.fare_x", t.ileti)

    def test_yanlis_tus_adi(self):
        self.assertIn(("TYD0311", "hata"), teshisler('kullan oyun\noyun.ekran_tuşu("space", 1, 2)\n'))

    def test_fareye_ozel_adlar(self):
        """Başka dillerden gelen adlar (oyun.mouse_x, oyun.fare()) nereye bakılacağını söyler."""
        for yanlis, dogru in (("fare.x", "fare_x"), ("mouse_x", "fare_x"), ("farex", "fare_x"), ("basıldı()", "basılı"),
                              ("tıklandı()", "basılı"), ("fare_basılı()", "basılı"), ("dokunma_x", "fare_x")):
            with self.subTest(yanlis):
                ts = _cozumle_denetle(f"kullan oyun\nyazdır oyun.{yanlis}\n", None)[2]
                self.assertTrue(any(dogru in " ".join([t.ileti, *t.notlar]) for t in ts), [t.metin() for t in ts])

    def test_cocugun_deneyecegi_yazimlar(self):
        """top.tıklandı_mı(), top tıklanınca:, parantezsiz oyun.basılı, tuştan önce yazılan yer."""
        from tests.tyd.test_akilli_duzelt import duzelt
        bas = 'kullan oyun\noyun.ekran("a")\ntop = oyun.daire(1, 2)\n'
        for govde, no in (("eğer top.tıklandı_mı():\n    yazdır 1\n", "TYD0306"),
                          ("eğer top.basılı():\n    yazdır 1\n", "TYD0306"), ("top tıklanınca:\n    yazdır 1\n", "TYD0100")):
            self.assertIn("komut nesneye_basılınca(nesne):", ileti(bas + govde, no).metin())
        for kosul in ("oyun.basılı", "oyun.basılı ve top.x > 1"):
            kod = bas + f"eğer {kosul}:\n    yazdır 1\n"
            self.assertIn("oyun.basılı()", ileti(kod, "TYD0302").metin())
            self.assertEqual(duzelt(kod)["kod"], kod.replace("oyun.basılı", "oyun.basılı()"))
        self.assertIn('ekran_tuşu("sol", 60, 340)', ileti(bas + 'oyun.ekran_tuşu(60, 340, "sol")\n', "TYD0311").metin())
        self.assertEqual(teshisler(bas + 'oyun.ekran_tuşu(5, 60, 340)\n'), [])
        self.assertIn("nesneye basılınca çalışan", ileti(bas + "komut tıklanınca(n):\n    yazdır 1\n", "TYD0204").metin())

    def test_tamamlama(self):
        def oner(kelime, once, bas="kullan oyun\n", son=""):
            r = tyd_araclari.tamamlama_onerileri(kelime, f"{bas}{once}{kelime}\n{son}", once, 2)
            return [o["kelime"] for o in r["oneriler"]]
        for ad in ("oyun", "oyun3b"):
            adlar = oner("", f"{ad}.", f"kullan {ad}\n")
            for uye in ("fare_x", "fare_y", "basılı", "ekran_tuşu", "müzik_durdur"):
                self.assertIn(uye, adlar)
        self.assertEqual(oner("ekr", "komut "), ["ekrana_basılınca"])
        self.assertEqual(oner("ekr", "komut ", bas="a = 1\n"), [])

    def test_uzerine_gelince(self):
        kod = "kullan oyun\nyazdır oyun.fare_x\nkomut ekrana_basılınca(x, y):\n    yazdır x\n"
        self.assertIn("parmağın", tyd_araclari.kelime_aciklamasi("fare_x", kod, 2, 14)["aciklama"])
        self.assertIn("parmakla ekrana basılınca", tyd_araclari.kelime_aciklamasi(
            "ekrana_basılınca", kod, 3, 9)["aciklama"])

    def test_ogrenme_gorevi_yanlis_saymaz(self):
        """Görev fareyle de çözülebilir: denenemeyen oyun yanlış sayılmaz."""
        from turkod_ide import ogrenme
        gorev = next(g for g in ogrenme.GOREVLER if g["kimlik"] == "oyun_tus")
        ek = "komut ekrana_basılınca(x, y):\n    yazdır oyun.fare_x, oyun.basılı()\n"
        r = ogrenme.denetle("oyun_tus", gorev["cozum"] + ek, kaydet=False)
        self.assertTrue(r["basarili"], r)


def _uret(kod):
    agac, bilgi, _t = _cozumle_denetle(kod, None)
    return gdscripte(agac, bilgi)


class Uretim(unittest.TestCase):
    def test_kullanmayan_oyun_degismez(self):
        gd = _uret('kullan oyun\noyun.ekran("a")\nkomut tuşa_basılınca(tuş):\n    yazdır tuş\n')
        for ad in ("tyd_ekrana", "tyd_nesneye", "tyd_tusa"):
            self.assertNotIn(ad, gd)

    def test_ekran_tusu_kitapliktan_gelse_de_haber_verir(self):
        d = tempfile.mkdtemp(prefix="tyd_fare_")
        self.addCleanup(shutil.rmtree, d, True)
        with open(os.path.join(d, "t.tyd"), "w", encoding="utf-8") as f:
            f.write('kullan oyun\nkomut kur():\n    oyun.ekran_tuşu("sol", 50, 250)\n')
        agac, bilgi, _t = _cozumle_denetle(
            'kullan oyun\nkullan "t.tyd" olarak t\nt.kur()\nkomut tuşa_basılınca(tuş):\n    yazdır tuş\n', d)
        self.assertIn("func tyd_tusa_basildi(tus):", gdscripte(agac, bilgi))


@unittest.skipUnless(platform_katmani.godot_bul(), "Godot kurulu değil")
class Motorda(unittest.TestCase):
    def dene(self, kod, basmalar):
        klasor = tempfile.mkdtemp(prefix="tyd_fare_")
        self.addCleanup(shutil.rmtree, klasor, True)
        agac, bilgi, ts = _cozumle_denetle(kod, None)
        self.assertEqual([t.metin() for t in ts if t.onem == "hata"], [])
        oyun_projesi_yaz(agac, bilgi, klasor, "", "fare_denemesi")
        with open(os.path.join(klasor, "dene.gd"), "w", encoding="utf-8", newline="\n") as f:
            f.write(DENEYEN.replace("BASMALAR", "\n".join("\t" + b for b in basmalar)))
        r = subprocess.run([platform_katmani.godot_bul(), "--headless", "--path", klasor, "-s", "dene.gd"],
                           capture_output=True, timeout=90, **platform_katmani.gizli_surec_ayarlari())
        cikti = (r.stdout + r.stderr).decode("utf-8", "replace")
        self.assertNotIn("SCRIPT ERROR", cikti)
        satirlar = [s.strip() for s in cikti.splitlines()
                    if s.strip() and not s.startswith(("Godot Engine", "OpenGL", "WARNING", "   at"))]
        self.assertIn("bitti", satirlar, cikti)
        return satirlar[:satirlar.index("bitti")]

    def test_fare(self):
        self.assertEqual(self.dene(BALON, [
            "fare(100, 100, true)", "fare(100, 100, false)", "await kare()",       # üstteki kare
            "fare(100, 100, true)", "fare(100, 100, false)", "await kare()",       # artık balon
            "fare(100, 100, true)", "fare(100, 100, false)",                       # kimse kalmadı
            "fare(200, 140, true)", "fare(200, 140, false)",                       # dönmüş kutu
            "fare(240, 100, true)", "fare(240, 100, false)",                       # dönmeden önceki yeri
            "fare(300, 200, true)", "fare(300, 200, false)",                       # görünmeyen
            "fare(15, 20, true)", "fare(15, 20, false)",                           # yazı
            "fare(350, 50, true)", "fare(350, 50, false)"]),                       # fizikli
            ["ekran 100 100 doğru", "üst", "ekran 100 100 doğru", "balon", "ekran 100 100 doğru",
             "ekran 200 140 doğru", "başka doğru yanlış yanlış", "ekran 240 100 doğru", "ekran 300 200 doğru",
             "ekran 15 20 doğru", "başka yanlış doğru yanlış", "ekran 350 50 doğru", "başka yanlış yanlış doğru"])

    def test_dokunma_ve_cok_parmak(self):
        kod = '''kullan oyun
oyun.ekran("a", genişlik: 400, yükseklik: 300)
komut ekrana_basılınca(x, y):
    yazdır "bastı", x, y
komut söyle():
    yazdır oyun.basılı(), oyun.fare_x, oyun.fare_y
'''
        soyle = 'kok_dugum.call("k_s_uf6_yle")'
        self.assertEqual(self.dene(kod, [
            soyle,                                                   # hiç dokunulmadı: ekranın ortası
            "parmak(0, 10, 20, true)", soyle, "parmak(0, 12, 22)", soyle,
            "parmak(1, 200, 100, true)", soyle, "parmak(0, 50, 50)", soyle,   # son basan izlenir
            "parmak(1, 200, 100, false)", soyle, "parmak(0, 50, 50, false)", soyle]),
            ["yanlış 200 150", "bastı 10 20", "doğru 10 20", "doğru 12 22", "bastı 200 100", "doğru 200 100",
             "doğru 200 100", "doğru 50 50", "yanlış 50 50"])

    def test_kamera_varken_dunyadaki_yer(self):
        kod = '''kullan oyun
oyun.ekran("a", genişlik: 400, yükseklik: 300)
oyun.dünya(4000, 300)
uzak = oyun.kare(2000, 150, genişlik: 40, yükseklik: 40)
can = oyun.yazı("Can", 5, 5, ekrana_sabit: doğru)
oyun.kamera(uzak)
komut ekrana_basılınca(x, y):
    yazdır x, y, oyun.fare_x = x
komut nesneye_basılınca(n):
    yazdır n = uzak, n = can
'''
        self.assertEqual(self.dene(kod, ["fare(200, 150, true)", "fare(200, 150, false)",
                                         "fare(10, 15, true)", "fare(10, 15, false)"]),
                         ["2000 150 doğru", "doğru yanlış", "1810 15 doğru", "yanlış doğru"])

    def test_ekran_tusu(self):
        kod = '''kullan oyun
oyun.ekran("a", genişlik: 400, yükseklik: 300)
oyun.ekran_tuşu("sol", 50, 250)
oyun.ekran_tuşu("sağ", 130, 250)
oyun.ekran_tuşu("boşluk", 350, 250, yazı: "Zıpla")
komut tuşa_basılınca(tuş):
    yazdır "tuş", tuş
komut ekrana_basılınca(x, y):
    yazdır "ekran", x
komut nesneye_basılınca(n):
    yazdır "olmamalı", n
komut söyle():
    yazdır oyun.tuş("sol"), oyun.tuş("sağ"), oyun.tuş("boşluk"), oyun.basılı()
'''
        soyle = 'kok_dugum.call("k_s_uf6_yle")'
        self.assertEqual(self.dene(kod, [
            "parmak(0, 50, 250, true)", soyle, "parmak(1, 350, 250, true)", soyle,      # yürürken zıpla
            "parmak(0, 130, 250)", soyle, "parmak(0, 130, 250, false)", soyle,          # sol'dan sağ'a kaydı
            "parmak(2, 200, 50, true)", soyle, "parmak(1, 0, 0, false)", "parmak(2, 0, 0, false)", soyle]),
            ["tuş sol", "doğru yanlış yanlış yanlış", "tuş boşluk", "doğru yanlış doğru yanlış", "tuş sağ",
             "yanlış doğru doğru yanlış", "yanlış yanlış doğru yanlış", "ekran 200", "yanlış yanlış doğru doğru",
             "yanlış yanlış yanlış yanlış"])

    def test_uc_boyut(self):
        kod = '''kullan oyun3b
oyun3b.ekran("a", genişlik: 400, yükseklik: 300)
oyun3b.kamera(0, 0, 10)
arka = oyun3b.küp(0, 0, -5, boyut: 2)
ön = oyun3b.küre(0, 0, 0, yarıçap: 1)
yan = oyun3b.küp(3, 0, 0, boyut: 1)
komut nesneye_basılınca(n):
    yazdır n = arka, n = ön, n = yan
    n.sil()
komut ekrana_basılınca(x, y):
    yazdır x, y
'''
        self.assertEqual(self.dene(kod, [
            "fare(200, 150, true)", "fare(200, 150, false)", "await kare()",
            "fare(200, 150, true)", "fare(200, 150, false)", "await kare()",
            "var p: Vector2 = root.get_camera_3d().unproject_position(Vector3(3, 0, 0))",
            "fare(int(p.x), int(p.y), true)", "print(p.x > 257)"])[:-1] + ["doğru"],
            ["200 150", "yanlış doğru yanlış", "200 150", "doğru yanlış yanlış", "258 150", "yanlış yanlış doğru",
             "doğru"])

    def test_sahne_degisince(self):
        kod = '''kullan oyun
oyun.ekran("a", genişlik: 400, yükseklik: 300)
komut bir():
    oyun.ekran_tuşu("sol", 50, 250)
    oyun.kare(200, 100)
komut iki():
    oyun.daire(200, 100)
bir()
komut nesneye_basılınca(n):
    yazdır n
    oyun.sahne("iki", geçiş: "yok")
komut söyle():
    yazdır oyun.tuş("sol")
'''
        self.assertEqual(self.dene(kod, [
            "fare(200, 100, true)", "fare(200, 100, false)", "await kare(4)", "fare(200, 100, true)",
            "fare(200, 100, false)", "await kare(3)", "fare(50, 250, true)", 'kok_dugum.call("k_s_uf6_yle")']),
            ["kare(200, 100)", "daire(200, 100)", "yanlış"])


if __name__ == "__main__":
    unittest.main()
