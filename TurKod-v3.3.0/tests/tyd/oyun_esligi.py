"""Oyun hedefinin (GDScript) hızlı ve yavaş yolunu Python'la karşılaştırmak için ortak araçlar.

toplu_calistir: birçok programı tek Godot'ta sırayla çalıştırır (motoru her program için açmak yavaş).
rastgele_program: tohumdan TYD programı yazar; sayı, yazı, liste, sözlük, kendi tür, komut, dene ve
bilerek yanlış işlemler (0'a bölme, olmayan öğe, yazıyla çıkarma) karışık gelir."""
import contextlib
import io
import os
import random
import shutil
import subprocess
import tempfile

from turkod_ide import platform_katmani
from turkod_ide.diller import dil_bul
from turkod_ide.diller.tyd_dili import _cozumle_denetle
from turkod_ide.tyd.calisma import _tyd_hata_metni
from turkod_ide.tyd.gdscript_uretici import gdscripte
from turkod_ide.tyd.uretici import pythona

KOSUCU = '''extends SceneTree
const T = preload("res://tyd.gd")
class Dinleyen:
	func yazdir(s): print("|" + s)
	func oyun_bitti(satir, mesaj):
		if mesaj != "": print("|HATA %d: %s" % [satir, mesaj])
	func boyut_al(): return Vector2i(800, 600)
	func boyut_ver(_b): pass
func _initialize():
	sirayla()
func sirayla():
	var d := Dinleyen.new()
	await process_frame
	for n in ADET:
		print("#", n)
		printerr("#", n)
		T.sifirla()
		T.onizleme = d
		seed(n)
		var oyun := Node2D.new()
		oyun.set_script(load("res://p%d.gd" % n))
		root.add_child(oyun)
		if oyun.has_method("_process"):       # olaylı oyun: 6 kare (--fixed-fps 4: süre hep 0.25)
			for kare in 6:
				await process_frame
		root.remove_child(oyun)
		oyun.free()
	quit()
'''


def coz(kod, dizin=None):
    agac, bilgi, t = _cozumle_denetle(kod, dizin)
    return agac, bilgi, [x.metin() for x in t if x.onem == "hata"]


def python_calistir(kod):
    """Programın yazdıkları; hatayla durduysa son satır "HATA satır: ileti"."""
    agac, bilgi, hatalar = coz(kod)
    assert not hatalar, hatalar
    cikti = io.StringIO()
    with contextlib.redirect_stdout(cikti):
        try:
            exec(compile(pythona(agac, bilgi), "deneme.tyd", "exec"), {"__name__": "__tyd__"})
        except Exception as e:                       # TYD hatası: satırı programdaki son yer
            satir, tb = 0, e.__traceback__
            while tb:
                if tb.tb_frame.f_code.co_filename == "deneme.tyd":
                    satir = tb.tb_lineno
                tb = tb.tb_next
            print(f"HATA {satir}: {_tyd_hata_metni(e)}")
    return cikti.getvalue().splitlines()


def toplu_calistir(programlar, hizli=True, sure=300):
    """[(yazdıkları, Godot'un kendi hataları)]: programlar başsız tek Godot'ta sırayla çalışır."""
    hedef = tempfile.mkdtemp(prefix="tyd_toplu_")
    try:
        _py, hata = dil_bul("a.tyd").hazirla("kullan oyun\noyun.bitir()\n", hedef, hedef)
        assert hata is None, hata
        oyun = os.path.join(hedef, "oyun")
        for n, kod in enumerate(programlar):
            agac, bilgi, hatalar = coz(kod)
            assert not hatalar, (hatalar, kod)
            with open(os.path.join(oyun, f"p{n}.gd"), "w", encoding="utf-8") as f:
                f.write(gdscripte(agac, bilgi, "", hizli=hizli))
        with open(os.path.join(oyun, "kosucu.gd"), "w", encoding="utf-8") as f:
            f.write(KOSUCU.replace("ADET", str(len(programlar))))
        r = subprocess.run([platform_katmani.godot_bul(), "--headless", "--fixed-fps", "4", "--path", oyun,
                            "--script", "res://kosucu.gd"], capture_output=True, encoding="utf-8", errors="replace",
                           timeout=sure, **platform_katmani.gizli_surec_ayarlari(),
                           # Oyun kayıtları (user://) kullanıcının klasörüne değil geçici klasöre yazılsın.
                           env=dict(os.environ, APPDATA=hedef, XDG_DATA_HOME=hedef, HOME=hedef))
    finally:
        shutil.rmtree(hedef, ignore_errors=True)

    def bol(metin):
        parcalar, simdi = {}, None
        for s in metin.splitlines():
            if s.startswith("#") and s[1:].isdigit():
                simdi = parcalar.setdefault(int(s[1:]), [])
            elif simdi is not None:
                simdi.append(s)
        return parcalar
    cikti, hatalar = bol(r.stdout), bol(r.stderr)
    return [([s[1:] for s in cikti.get(n, ["yok"]) if s.startswith("|")],
             [s for s in hatalar.get(n, []) if "ERROR" in s or s.strip().startswith("at:")])
            for n in range(len(programlar))]


class _Yazar:
    def __init__(self, tohum, dene):
        self.r = random.Random(tohum)
        self.dene = dene
        self.satirlar = []
        self.adlar = {"s": ["a", "b", "n"], "y": ["ad", "söz"], "l": ["l", "m"], "k": ["kp"], "d": ["sö"], "m": ["var_mı"]}
        self.sayac = 0
        self.komutta = False

    def sec(self, *x):
        return self.r.choice(x)

    def sayi(self, d=2):
        r = self.r.random()
        if d <= 0 or r < 0.3:
            return self.sec(*self.adlar["s"], str(self.r.randint(0, 9)), str(self.r.randint(0, 9)),
                            self.sec("0.5", "2.5", "0.1", "100", "4000000000", "-3", "1.25"))
        if r < 0.62:
            return f"{self.sayi(d - 1)} {self.sec('+', '-', '*', '+', '-')} {self.sayi(d - 1)}"
        if r < 0.7:
            return f"({self.sayi(d - 1)}) {self.sec('/', '%')} {self.sec('2', '3', '7', '0.5', '4', self.sayi(0))}"
        if r < 0.76:
            return f"{self.sec(*self.adlar['l'])}.öğe({self.sec('1', '2', '3', self.sayi(0))})"
        if r < 0.8:
            return f"uzunluk({self.sec(*self.adlar['l'], *self.adlar['y'])})"
        if r < 0.85:
            return f"{self.sec(*self.adlar['k'])}.{self.sec('x', 'y')}"
        if r < 0.89:
            return f"{self.adlar['d'][0]}.al({self.sec(self.yazi(0), self.sayi(0))}, {self.sayi(0)})"
        if r < 0.93:
            return self.sec(f"yuvarla({self.sayi(d - 1)})", f"mutlak({self.sayi(d - 1)})", f"-({self.sayi(d - 1)})",
                            f"yuvarla({self.sayi(d - 1)}, 1)")
        if r < 0.97 and not self.komutta:
            return self.sec(f"kat({self.sayi(0)})", f"kat({self.sayi(0)}, {self.sayi(0)})", f"in({self.r.randint(1, 6)})",
                            f"{self.adlar['k'][0]}.topla({self.sayi(0)})", "iki_n")
        return f"({self.sayi(d - 1)})"

    def yazi(self, d=1):
        r = self.r.random()
        if d <= 0 or r < 0.5:
            return self.sec(*self.adlar["y"], '"x"', '"elma"', '""')
        if r < 0.75:
            return f"{self.yazi(d - 1)} + {self.sec(self.sayi(0), self.yazi(0), 'yazıya(' + self.sayi(1) + ')')}"
        if r < 0.9:
            return '"{%s}-{%s}"' % (self.sec(*self.adlar["s"]), self.sec(*self.adlar["y"], *self.adlar["l"]))
        return f"{self.sec(*self.adlar['y'])}.{self.sec('büyük()', 'parça(1, 2)', 'küçük()')}"

    def kosul(self, d=1):
        r = self.r.random()
        if d > 0 and r < 0.25:
            return f"({self.kosul(d - 1)}) {self.sec('ve', 'veya')} ({self.kosul(d - 1)})"
        if r < 0.7:
            return f"{self.sayi(1)} {self.sec('<', '>', '<=', '>=', '=', '<>')} {self.sayi(1)}"
        if r < 0.8:
            return f"{self.yazi(0)} {self.sec('=', '<>', '<')} {self.yazi(1)}"
        return self.sec("var_mı", "değil var_mı", f"l.içerir({self.sayi(0)})", f"{self.adlar['d'][0]}.içerir({self.yazi(0)})",
                        "m.boş_mu()", "boşluk = yok", "boşluk <> yok")

    def yaz(self, g, s):
        self.satirlar.append("    " * g + s)

    def govde(self, g, derin, dongude=False):
        for _ in range(self.r.randint(1, 4)):
            self.deyim(g, derin, dongude)

    def deyim(self, g, derin, dongude):
        r = self.r.random()
        y = self.yaz
        if r < 0.24:
            y(g, f"{self.sec(*self.adlar['s'])} = {self.sayi()}")
        elif r < 0.3:
            y(g, f"{self.sec(*self.adlar['y'])} = ({self.yazi()}).parça(1, 12)")
        elif r < 0.34:
            y(g, f"var_mı = {self.kosul(0)}")
        elif r < 0.4:
            y(g, self.sec(f"l.ekle({self.sayi(1)})", f"l.koy({self.sec('1', '2', self.sayi(0))}, {self.sayi(1)})",
                          "m.ekle_başa(1)", "l.ters()", f"l = l + liste({self.sayi(0)})"))
        elif r < 0.46:
            y(g, self.sec(f"kp.x = {self.sayi(1)}", f"kp.y = kp.y + {self.sayi(0)}",
                          f"sö.koy({self.sec(self.yazi(0), self.sayi(0))}, {self.sayi(1)})", "kp = Kutu(1, y: 2.5)"))
        elif r < 0.62:
            y(g, f"yazdır {self.sec(self.sayi(), self.yazi(), self.kosul(), 'l', 'sö', 'kp')}, {self.sec(*self.adlar['s'])}")
        elif r < 0.65 and not self.komutta:
            y(g, self.sec("artır()", f"artır({self.sayi(0)})", "kp.kay(1, 2)", f"kp.kay({self.sayi(0)}, b: 3)"))
        elif r < 0.68:
            y(g, self.sec("boşluk = yok", "boşluk = Kutu(1, 2)", "boşluk = 5"))
        elif derin <= 0:
            y(g, f"yazdır {self.sayi()}")
        elif r < 0.8:
            y(g, f"eğer {self.kosul()}:")
            self.govde(g + 1, derin - 1, dongude)
            if self.r.random() < 0.3:
                y(g, f"değilse eğer {self.kosul()}:")
                self.govde(g + 1, derin - 1, dongude)
            if self.r.random() < 0.5:
                y(g, "değilse:")
                self.govde(g + 1, derin - 1, dongude)
        elif r < 0.85:
            y(g, self.sec(f"aralık({self.sec('1', 'uzunluk(l)', '-2')}, {self.sec('3', '4')}) içindeki her i için:",
                          "l içindeki her i için:", "aralık(5, 1, adım: -2) içindeki her i için:",
                          "aralık(0, 1, adım: 0.5) içindeki her i için:", "sö içindeki her i için:"))
            y(g + 1, "yazdır i")
            self.govde(g + 1, derin - 1, True)
        elif r < 0.89:
            y(g, f"{self.r.randint(0, 4)} kez tekrarla:")
            self.govde(g + 1, derin - 1, True)
        elif r < 0.93:
            self.sayac += 1
            c = f"c{self.sayac}"
            y(g, f"{c} = 0")
            y(g, f"({c} < {self.r.randint(1, 4)}) ve ({self.kosul(0)}) iken:")
            y(g + 1, f"{c} = {c} + 1")
            self.govde(g + 1, derin - 1, True)
        elif r < 0.97 and self.dene:
            y(g, "dene:")
            self.govde(g + 1, derin - 1, dongude)
            y(g, "olmazsa:")
            y(g + 1, "yazdır \"!\", hata")
            self.govde(g + 1, derin - 1, dongude)
        elif dongude and self.r.random() < 0.6:
            y(g, f"eğer {self.kosul(0)}:")
            y(g + 1, self.sec("dur", "sonraki"))
        else:
            y(g, f"yazdır {self.sayi()}")

    def program(self):
        y, r = self.yaz, self.r
        y(0, "tür Kutu:")
        y(1, "x: sayı")
        y(1, "y: sayı = 1")
        y(1, "komut topla(e):")
        y(2, "ver bu.x + bu.y + e")
        y(1, "komut kay(a, b = 2):")
        y(2, "bu.x = bu.x + a")
        y(2, "bu.y = bu.y - b")
        y(0, f"a = {self.sec('0', '5', '1.5', '7')}")
        y(0, f"b = {self.sec('2', '0.5', '3')}")
        y(0, "n = 3")
        y(0, 'ad = "Ece"')
        y(0, 'söz = "ılık"')
        y(0, f"l = liste({self.sec('1, 2, 3', '1, 2.5, 3', '4')})")
        y(0, "m = liste()")
        y(0, 'sö = sözlük("x": 1, 2: 5)')
        y(0, "kp = Kutu(3)")
        y(0, "var_mı = doğru")
        y(0, "boşluk = yok")
        y(0, "hesapla iki_n = n * 2")
        y(0, f"komut kat(z, k = {self.sec('2', 'n', '0.5')}):")
        self.komutta = True
        if r.random() < 0.5:
            y(1, f"eğer z > {self.sec('3', 'k', '2.5')}:")
            y(2, f"ver {self.sec('z', 'k - z', '0', 'z / k')}")
        y(1, f"ver z * k{self.sec('', ' + 1', ' - n')}")
        y(0, "komut in(z):")
        y(1, "eğer z <= 1:")
        y(2, "ver 1")
        y(1, f"ver z {self.sec('*', '+', '-')} in(z - 1)")
        y(0, "komut artır(kaç = 1):")
        self.adlar["s"].append("kaç")
        self.govde(1, 1)
        y(1, "n = n + kaç")
        self.adlar["s"].remove("kaç")
        self.komutta = False
        for _ in range(r.randint(5, 12)):
            self.deyim(0, 2, False)
        y(0, "yazdır a, b, n, ad, söz, l, m, sö, kp, var_mı, iki_n")
        return "\n".join(self.satirlar) + "\n"


class _OyunYazari(_Yazar):
    """Oyun nesneleri: konum, çarpışma, silinen nesne, metin, renk, fizik, matematik, kendi türün alanında nesne."""

    def __init__(self, tohum, siler, fizikli):
        super().__init__(tohum, False)
        self.siler, self.fizikli = siler, fizikli
        self.nesneler = ["top", "kutu", "g.şekil"]

    def nesne(self):
        return self.sec(*self.nesneler)

    def sayi(self, d=2):
        r = self.r.random()
        if d > 0 and r < 0.35:
            return f"{self.nesne()}.{self.sec('x', 'y', 'x', 'y', 'açı')}"
        if d > 0 and r < 0.42:
            return self.sec(f"mt.uzaklık(top.x, top.y, {self.nesne()}.x, {self.sayi(0)})", f"mt.sin({self.sayi(0)})",
                            f"mt.karekök({self.sayi(0)})", f"mt.cos({self.nesne()}.açı)", "mt.pi", "g.hız", "süre")
        return self.sec("n", "a", "b", str(self.r.randint(0, 20)), "0.5", "-7", "g.hız") if d <= 0 or r < 0.7 else \
            f"({self.sayi(d - 1)}) {self.sec('+', '-', '*', '/')} {self.sec('2', '3', '0.25', self.sayi(0))}"

    def kosul(self, d=1):
        r = self.r.random()
        if r < 0.3:
            return f"{self.nesne()}.çarpıştı_mı({self.nesne()})"
        if r < 0.4:
            return self.sec(f"{self.nesne()}.görünür", f"{self.nesne()}.ekranda_mı()", "hedef = yok", "hedef <> yok",
                            f"{self.nesne()} = top")
        return f"{self.sayi(1)} {self.sec('<', '>', '<=', '>=', '=', '<>')} {self.sayi(1)}"

    def deyim(self, g, derin, dongude):
        r, y, o = self.r.random(), self.yaz, self.nesne()
        if r < 0.3:
            y(g, f"{o}.{self.sec('x', 'y', 'x', 'y', 'açı')} = {self.sayi()}")
        elif r < 0.4:
            y(g, self.sec(f"{o}.hareket_et({self.sayi(1)}, {self.sayi(0)})", f"{o}.git({self.sayi(0)}, {self.sayi(1)})"))
        elif r < 0.47:
            y(g, self.sec(f"{o}.görünür = {self.sec('doğru', 'yanlış', self.kosul(0))}", f'{o}.renk = "{self.sec("mavi", "sarı")}"',
                          f"{o}.ters = değil {o}.ters"))
        elif r < 0.54:
            y(g, self.sec(f'skor.metin = "P: " + {self.sayi(1)}', "skor.metin = yazıya(n)", "yazdır skor.metin"))
        elif r < 0.62:
            y(g, self.sec(f"g.hız = {self.sayi(1)}", "g.git_g(süre)", f"hedef = {self.sec('yok', 'top', 'kutu')}",
                          "g.şekil = kutu", "top = oyun.kare(1, 2)", f"n = n + {self.sayi(0)}"))
        elif r < 0.66 and self.siler:
            y(g, self.sec(f"{o}.sil()", "listem.çıkar(top)"))
        elif r < 0.69 and self.fizikli:
            y(g, self.sec("top.hız_x = 30", "yazdır top.hız_x, top.hız_y", "top.it(5, 5)"))
        elif r < 0.8:
            y(g, f"yazdır {self.sec(self.sayi(), self.kosul(), o)}, n")
        elif derin <= 0:
            y(g, f"yazdır {o}")
        elif r < 0.92:
            y(g, f"eğer {self.kosul()}:")
            self.govde(g + 1, derin - 1, dongude)
            if self.r.random() < 0.4:
                y(g, "değilse:")
                self.govde(g + 1, derin - 1, dongude)
        else:
            y(g, "listem içindeki her e için:")
            self.nesneler.append("e")
            self.govde(g + 1, derin - 1, True)
            self.nesneler.remove("e")

    def program(self):
        y = self.yaz
        f = ', fizik: "dinamik"' if self.fizikli else ""
        for s in ("kullan oyun", "kullan matematik olarak mt", "tür Gezen:", "    şekil: herhangi", "    hız: sayı = 3",
                  "    komut git_g(s):", "        bu.şekil.x = bu.şekil.x + bu.hız * s", "        ver bu.hız",
                  f"top = oyun.daire(100, 100, yarıçap: 10{f})", "kutu = oyun.kare(105.5, 98, genişlik: 30, yükseklik: 20)",
                  'skor = oyun.yazı("0", 10, 10)', "g = Gezen(oyun.daire(130, 100))",
                  f"listem = liste(top, {self.sec('kutu', 'oyun.kare(5, 5)', 'skor')}, oyun.daire(120, 90, yarıçap: 4))",
                  "n = 0", "a = 5", "b = 2.5", "hedef = yok"):
            y(0, s)
        y(0, "komut her_kare(süre):")
        y(1, "n = n + 1")
        for _ in range(self.r.randint(4, 9)):
            self.deyim(1, 2, False)
        y(1, "yazdır top, kutu, g, n, skor.metin")
        return "\n".join(self.satirlar) + "\n"


def rastgele_oyun(tohum):
    return _OyunYazari(tohum, tohum % 3 == 1, tohum % 3 == 2).program()


def rastgele_program(tohum, dene=False):
    return _Yazar(tohum, dene).program()
