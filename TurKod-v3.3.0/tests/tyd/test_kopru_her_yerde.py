"""Köprünün sınırlarını genişleten özellikler:
- C kapısı: yapılar (struct), diziler, geri çağrılar (TYD komutu C'ye verilir), yapı kurucusu;
- C köprüsünün WebAssembly hâli web sayfasında (Node.js'le denenir);
- npm (javascript) köprüsü program Python'la çalışırken (Node.js üzerinden);
- Java / .NET: generic türler, TYD komutunun geri çağrı / olay olarak verilmesi, eşzamansız sonuçlar;
- Python köprüsünde eşzamansız (async) işlevler;
- EXE: npm paketleri ve küçük Java ortamı programın yanına.
Gereken araç (Node.js, C derleyicisi, Dart, JPype ...) yoksa o test atlanır."""
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide import platform_katmani, tyd_exe, tyd_web  # noqa: E402
from turkod_ide.diller import dil_bul  # noqa: E402
from turkod_ide.diller.tyd_dili import _cozumle_denetle  # noqa: E402
from turkod_ide.tyd import calisma, kopru  # noqa: E402
from turkod_ide.tyd.ara_temsil import web_kopruleri  # noqa: E402
from turkod_ide.tyd.birlestir import birlestir, python_gerekir  # noqa: E402
from turkod_ide.tyd.dart_uretici import darta  # noqa: E402
from turkod_ide.tyd_exe import sdk_bul  # noqa: E402

NODE = shutil.which("node")

if os.name == "nt":
    SISTEM_C, SWAB = "msvcrt", "_swab"
elif sys.platform == "darwin":
    SISTEM_C, SWAB = "System", "swab"
else:
    SISTEM_C, SWAB = "c", "swab"

# ------------------------------------------------------------------ C: sistem kitaplığıyla
CRT = f"""köprü crt
c "{SISTEM_C}"
geri_çağrı Karşılaştır(a: adres, b: adres) -> tamsayı
tür Bölüm
    özellik bölüm: tamsayı
    özellik kalan: tamsayı
komut Bölüm(bölüm: tamsayı, kalan: tamsayı) -> Bölüm = Bölüm
komut böl(a: tamsayı, b: tamsayı) -> Bölüm = div
komut bayt_değiştir(kaynak: bayt_dizisi, hedef: bayt_dizisi, n: long) -> yok = {SWAB}
komut sırala(d: tamsayı_dizisi, n: uzun_işaretsiz, boyut: uzun_işaretsiz, k: Karşılaştır) -> yok = qsort
"""
CRT_PROGRAM = """kullan "crt.tydk"
b = crt.böl(17, 5)
yazdır b.bölüm, b.kalan
yazdır b
b.kalan = 9
yazdır b
yeni = crt.Bölüm(1, 2)
yazdır yeni.bölüm + yeni.kalan
h = liste(0, 0, 0, 0)
crt.bayt_değiştir(liste(1, 2, 3, 4), h, 4)
yazdır h
çağrılar = liste()
komut karşılaştır(a, b):
    çağrılar.ekle(1)
    ver 0
d = liste(3, 1, 2)
crt.sırala(d, 3, 4, karşılaştır)
yazdır uzunluk(çağrılar) > 0, uzunluk(d)
"""
CRT_BEKLENEN = ["3 2", "Bölüm(bölüm: 3, kalan: 2)", "Bölüm(bölüm: 3, kalan: 9)", "3",
                "liste(2, 1, 4, 3)", "doğru 3"]

# ------------------------------------------------------------------ C: derlenmiş kitaplıkla
GEO_C = """typedef struct { double x; double y; } nokta;
typedef int (*islem)(int, int);
nokta nokta_topla(nokta a, nokta b) { nokta n = { a.x + b.x, a.y + b.y }; return n; }
void nokta_kaydir(nokta *n, double dx) { n->x += dx; }
int uygula(islem f, int a, int b) { return f(a, b); }
double toplam(const double *d, int n) { double t = 0; for (int i = 0; i < n; i++) t += d[i]; return t; }
void ikile(int *d, int n) { for (int i = 0; i < n; i++) d[i] *= 2; }
"""
GEO = """köprü geo
c "geo"
geri_çağrı İşlem(a: tamsayı, b: tamsayı) -> tamsayı
tür Nokta
    özellik x: ondalık
    özellik y: ondalık
komut Nokta(x: ondalık, y: ondalık) -> Nokta = Nokta
komut topla(a: Nokta, b: Nokta) -> Nokta = nokta_topla
komut kaydır(n: Nokta_adresi, dx: ondalık) -> yok = nokta_kaydir
komut uygula(f: İşlem, a: tamsayı, b: tamsayı) -> tamsayı
komut toplam(d: ondalık_dizisi, n: tamsayı) -> ondalık
komut ikile(d: tamsayı_dizisi, n: tamsayı) -> yok
"""
GEO_PROGRAM = """kullan "geo.tydk"
b = geo.topla(geo.Nokta(1, 2), geo.Nokta(0.5, 0.5))
yazdır b.x, b.y
geo.kaydır(b, 10)
yazdır b
komut çarp(x, y):
    ver x * y
yazdır geo.uygula(çarp, 6, 7)
yazdır geo.toplam(liste(1.5, 2.5, 3), 3)
d = liste(1, 2, 3)
geo.ikile(d, 3)
yazdır d
"""
GEO_BEKLENEN = ["1.5 2.5", "Nokta(x: 11.5, y: 2.5)", "42", "7", "liste(2, 4, 6)"]

# ------------------------------------------------------------------ npm (Node.js)
SELAM_JS = """exports.selam = (ad) => "Merhaba " + ad + "!";
exports.topla = async (a, b) => a + b;
exports.Sayac = class { constructor(b) { this.deger = b; } artir() { return ++this.deger; } };
exports.hata = () => { throw new TypeError("olmadı"); };
"""
ESM_JS = "export const iki_kati = (x) => x * 2;\n"
SELAM = """köprü selam
javascript selam
komut selamla(ad: yazı) -> yazı = selam
komut topla(a: sayı, b: sayı) -> sayı
komut Sayaç(b: sayı) -> Sayaç = Sayac.new
komut hata() -> yok
tür Sayaç
    komut artır() -> sayı = artir
    özellik değer: sayı = deger
"""
ESM = """köprü esm
javascript esm_paket
komut iki_katı(x: sayı) -> sayı = iki_kati
"""
NPM_PROGRAM = """kullan "selam.tydk"
kullan "esm.tydk"
yazdır selam.selamla("Ece"), selam.topla(2, 3)
s = selam.Sayaç(10)
s.artır()
yazdır s.artır(), s.değer
yazdır esm.iki_katı(21)
selam.hata()
"""
NPM_BEKLENEN = ["Merhaba Ece! 5", "12 12", "42"]

# ------------------------------------------------------------------ Python async
ASYNC = """köprü zaman
python asyncio
komut uyu(saniye: sayı, sonuç: yazı) -> yazı = sleep
"""
ASYNC_PROGRAM = """kullan "zaman.tydk"
yazdır zaman.uyu(0.01, "bitti")
yazdır zaman.uyu(0, "yine")
"""

# ------------------------------------------------------------------ Java / .NET
NET = """köprü net
dotnet "System"
komut YazıListesi() -> Liste = Collections.Generic.List[String]
komut hazır_sonuç(x: sayı) -> sayı = Threading.Tasks.Task.FromResult[Int32]
komut bekle(ms: sayı) -> yok = Threading.Tasks.Task.Delay
komut İlerleme() -> İlerleme = Progress[Int32]
tür Liste
    komut ekle(x: yazı) -> yok = Add
    komut sırala(karşılaştır: herhangi) -> yok = Sort
    komut al(i: sayı) -> yazı = get_Item
    özellik sayı_: sayı = Count
tür İlerleme
    komut değişince(k: herhangi) -> yok = ProgressChanged+=
"""
NET_PROGRAM = """kullan "net.tydk"
komut uzunluk_farkı(a, b):
    ver uzunluk(b) - uzunluk(a)
l = net.YazıListesi()
l.ekle("a")
l.ekle("ccc")
l.ekle("bb")
l.sırala(uzunluk_farkı)
yazdır l.sayı_, l.al(0), l.al(2)
yazdır net.hazır_sonuç(41) + 1
net.bekle(10)
komut geldi(kaynak, değer):
    yazdır değer
i = net.İlerleme()
i.değişince(geldi)
yazdır "bağlandı"
"""
JV = """köprü jv
java "java.util"
komut Liste() -> Liste = ArrayList
komut sırala(l: herhangi, karşılaştır: herhangi) -> yok = Collections.sort
komut gelecek(f: herhangi) -> yazı = concurrent.CompletableFuture.supplyAsync
tür Liste
    komut ekle(x: yazı) -> mantık = add
"""
JV_PROGRAM = """kullan "jv.tydk"
komut uzunluk_farkı(a, b):
    ver uzunluk(b) - uzunluk(a)
j = jv.Liste()
j.ekle("a")
j.ekle("ccc")
j.ekle("bb")
jv.sırala(j, uzunluk_farkı)
yazdır j
komut selam():
    ver "Java'dan merhaba"
yazdır jv.gelecek(selam)
"""


def _yaz(klasor, ad, metin):
    os.makedirs(os.path.dirname(os.path.join(klasor, ad)), exist_ok=True)
    with open(os.path.join(klasor, ad), "w", encoding="utf-8") as f:
        f.write(metin)


def _python_calistir(kod, klasor, ortam=None):
    py, hata = dil_bul("a.tyd").hazirla(kod, klasor, klasor)
    assert hata is None, hata
    _yaz(klasor, "_program.py", "import _tyd_calisma\n" + py)
    r = subprocess.run([sys.executable, "-X", "utf8", "_program.py"], cwd=klasor,
                       capture_output=True, encoding="utf-8", timeout=120, env=ortam)
    return r.stdout.splitlines(), r.stderr


def _dart_calistir(kod, klasor):
    agac, bilgi, t = _cozumle_denetle(kod, klasor)
    assert not [x for x in t if x.onem == "hata"], [x.mesaj for x in t]
    _yaz(klasor, "main.dart", darta(agac, bilgi))
    for ad in ("yorumlayici.dart", "c_kopru.dart", "hazir_kitapliklar.dart"):
        shutil.copy2(os.path.join(KOK, "tyd_oynatici", "lib", ad), klasor)
    r = subprocess.run([sdk_bul("dart"), "run", "main.dart"], cwd=klasor, capture_output=True,
                       encoding="utf-8", errors="replace", timeout=300)
    return r.stdout.splitlines(), r.stderr


def _derleyici():
    for ad in ("cc", "gcc", "clang"):
        yol = shutil.which(ad)
        if yol:
            return yol
    return None


def _java_hazir():
    try:
        import jpype  # noqa: F401
    except ImportError:
        return False
    return calisma._java_bul() is not None


def _dotnet_hazir():
    try:
        import pythonnet  # noqa: F401
    except ImportError:
        return False
    return os.name == "nt" or bool(shutil.which("dotnet")) or bool(shutil.which("mono"))


class KlasorluTest(unittest.TestCase):
    def setUp(self):
        self.klasor = tempfile.mkdtemp(prefix="tyd_her_yerde_")

    def tearDown(self):
        shutil.rmtree(self.klasor, ignore_errors=True)


# ================================================================== sözleşme
class Sozlesme(KlasorluTest):
    def test_c_turleri_ozeti(self):
        k, h = kopru.coz(CRT, "crt.tydk")
        self.assertEqual(h, [])
        o = k.ozet()
        self.assertEqual(o["yapilar"]["Bölüm"], [["bölüm", "int32"], ["kalan", "int32"]])
        self.assertEqual(o["geri"]["Karşılaştır"], [["pointer", "pointer"], "int32"])
        uye = o["uyeler"]
        self.assertEqual(uye["böl"][4], "Bölüm")
        self.assertIn("uint8[]", o["c"]["bayt_değiştir"][0])
        self.assertIn("cb:Karşılaştır", o["c"]["sırala"][0])

    def test_c_hatalari(self):
        hatalar = [
            ('köprü a\npython math\ngeri_çağrı G(a: tamsayı) -> tamsayı\n', "yalnızca C"),
            ('köprü a\nc "x"\nkomut f() -> tamsayı_dizisi\n', "dizi döndüremez"),
            ('köprü a\nc "x"\ntür A\n    özellik b: B\ntür B\n    özellik c: tamsayı\n', "Yapı içinde yapı"),
            ('köprü a\nc "x"\nkomut f(l: liste) -> yok\n', "dizi türünü"),
        ]
        for metin, parca in hatalar:
            with self.subTest(parca=parca):
                _k, h = kopru.coz(metin, "a.tydk")
                self.assertIn(parca, " | ".join(m for _s, m in h))

    def test_generic_ve_olay_adlari(self):
        k, _h = kopru.coz(NET, "net.tydk")
        self.assertEqual(k.ozet()["uyeler"]["YazıListesi"][0], "Collections.Generic.List[String]")
        self.assertEqual(k.ozet()["turler"]["İlerleme"]["değişince"][0], "ProgressChanged+=")
        self.assertEqual(calisma._yol_parcalari("A.List[Dictionary[String, Int32]].Add"),
                         ["A", "List[Dictionary[String, Int32]]", "Add"])

    def test_npm_python_ile_calisir(self):
        _yaz(self.klasor, "selam.tydk", SELAM)
        a, b, t = _cozumle_denetle('kullan "selam.tydk"\nyazdır selam.selamla("a")\n', self.klasor)
        self.assertFalse([x for x in t if x.onem == "hata"], [x.mesaj for x in t])
        self.assertFalse(python_gerekir(a, b, "web"))      # web: tarayıcıda
        self.assertTrue(python_gerekir(a, b, "exe"))       # EXE: Python + Node.js


# ================================================================== C
class CSistemKitapligi(KlasorluTest):
    def setUp(self):
        super().setUp()
        _yaz(self.klasor, "crt.tydk", CRT)

    def test_python(self):
        out, err = _python_calistir(CRT_PROGRAM, self.klasor)
        self.assertEqual(out, CRT_BEKLENEN, err)

    @unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
    def test_exe(self):
        out, err = _dart_calistir(CRT_PROGRAM, self.klasor)
        self.assertEqual(out, CRT_BEKLENEN, err)

    def test_webde_wasm_yoksa_python(self):
        a, b, _t = _cozumle_denetle(CRT_PROGRAM, self.klasor)
        self.assertTrue(python_gerekir(a, b, "web"))


@unittest.skipUnless(_derleyici(), "C derleyicisi yok")
class CDerlenmisKitaplik(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.klasor = tempfile.mkdtemp(prefix="tyd_geo_")
        _yaz(cls.klasor, "geo.c", GEO_C)
        dosya = kopru.c_kitaplik_adlari("geo")[0]
        komut = [_derleyici(), "-shared", "-O1", "-o", dosya, "geo.c"]
        if os.name != "nt":
            komut.insert(1, "-fPIC")
        r = subprocess.run(komut, cwd=cls.klasor, capture_output=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            raise unittest.SkipTest("C kitaplığı derlenemedi: " + r.stderr[-500:])
        _yaz(cls.klasor, "geo.tydk", GEO)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.klasor, ignore_errors=True)

    def test_python(self):
        out, err = _python_calistir(GEO_PROGRAM, self.klasor)
        self.assertEqual(out, GEO_BEKLENEN, err)

    @unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
    def test_exe(self):
        out, err = _dart_calistir(GEO_PROGRAM, self.klasor)
        self.assertEqual(out, GEO_BEKLENEN, err)


# ------------------------------------------------------------------ WebAssembly (web sayfası)
def _wasm_modulu():
    """C'den derlenmiş gibi küçük bir WebAssembly kitaplığı: hesap_add, hesap_length (strlen),
    malloc, free, hesap_square64 (i64), hesap_half (f32), hesap_hello (yazı), hesap_counter (değer)."""
    def uleb(n):
        out = bytearray()
        while True:
            b, n = n & 0x7F, n >> 7
            out.append(b | (0x80 if n else 0))
            if not n:
                return bytes(out)

    def leb(n):
        out = bytearray()
        while True:
            b, n = n & 0x7F, n >> 7
            if (n == 0 and not b & 0x40) or (n == -1 and b & 0x40):
                out.append(b)
                return bytes(out)
            out.append(b | 0x80)

    def vec(ogeler):
        return uleb(len(ogeler)) + b"".join(ogeler)

    def bolum(no, govde):
        return bytes([no]) + uleb(len(govde)) + govde

    def ad(s):
        return uleb(len(s.encode())) + s.encode()

    def tur(girdi, cikti):
        return b"\x60" + vec([bytes([t]) for t in girdi]) + vec([bytes([t]) for t in cikti])

    def govde(yerel, kod):
        g = vec([uleb(n) + bytes([t]) for n, t in yerel]) + kod + b"\x0b"
        return uleb(len(g)) + g

    i32, i64, f32 = 0x7F, 0x7E, 0x7D
    turler = [tur([i32, i32], [i32]), tur([i32], [i32]), tur([i32], []), tur([i64], [i64]),
              tur([f32], [f32]), tur([], [i32])]
    kodlar = [
        govde([], b"\x20\x00\x20\x01\x6a"),
        govde([(1, i32)], b"\x20\x00\x21\x01\x02\x40\x03\x40\x20\x01\x2d\x00\x00\x45\x0d\x01"
              b"\x20\x01\x41\x01\x6a\x21\x01\x0c\x00\x0b\x0b\x20\x01\x20\x00\x6b"),
        govde([], b"\x23\x00\x23\x00\x20\x00\x6a\x24\x00"),
        govde([], b""),
        govde([], b"\x20\x00\x20\x00\x7e"),
        govde([], b"\x20\x00\x43" + struct.pack("<f", 2.0) + b"\x95"),
        govde([], b"\x41" + leb(32)),
    ]
    globaller = [bytes([i32, 1]) + b"\x41" + leb(1024) + b"\x0b", bytes([i32, 0]) + b"\x41" + leb(16) + b"\x0b"]
    disari = [("memory", 2, 0), ("hesap_add", 0, 0), ("hesap_length", 0, 1), ("malloc", 0, 2),
              ("free", 0, 3), ("hesap_square64", 0, 4), ("hesap_half", 0, 5), ("hesap_hello", 0, 6),
              ("hesap_counter", 3, 1)]
    veri = [b"\x00\x41" + leb(16) + b"\x0b" + vec([bytes([b]) for b in struct.pack("<i", 7)]),
            b"\x00\x41" + leb(32) + b"\x0b" + vec([bytes([b]) for b in b"merhaba\x00"])]
    return (b"\x00asm\x01\x00\x00\x00" + bolum(1, vec(turler)) + bolum(3, vec([uleb(i) for i in [0, 1, 1, 2, 3, 4, 5]]))
            + bolum(5, vec([b"\x00\x01"])) + bolum(6, vec(globaller))
            + bolum(7, vec([ad(a) + bytes([k]) + uleb(i) for a, k, i in disari]))
            + bolum(10, vec(kodlar)) + bolum(11, vec(veri)))


WASM_KOPRU = """köprü hesap
c "hesap"
komut ekle(a: tamsayı, b: tamsayı) -> tamsayı = hesap_add
komut uzunluk(y: yazı) -> tamsayı = hesap_length
komut kare(x: uzun_tamsayı) -> uzun_tamsayı = hesap_square64
komut yarım(x: tek_ondalık) -> tek_ondalık = hesap_half
komut selam() -> yazı = hesap_hello
değer sayaç: tamsayı = hesap_counter
"""
WASM_PROGRAM = """kullan "hesap.tydk"
yazdır hesap.ekle(2, 3), hesap.uzunluk("çağ"), hesap.selam(), hesap.sayaç
"""


class CWebAssembly(KlasorluTest):
    def setUp(self):
        super().setUp()
        _yaz(self.klasor, "hesap.tydk", WASM_KOPRU)
        with open(os.path.join(self.klasor, "hesap.wasm"), "wb") as f:
            f.write(_wasm_modulu())

    def _kopruler(self):
        a, b, t = _cozumle_denetle(WASM_PROGRAM, self.klasor)
        self.assertFalse([x for x in t if x.onem == "hata"], [x.mesaj for x in t])
        return a, b

    def test_web_hedefi(self):
        a, b = self._kopruler()
        self.assertFalse(python_gerekir(a, b, "web"))
        kopruler = web_kopruleri(*birlestir(a, b, "web"))
        self.assertEqual([k.hedefler.get("c") for k in kopruler.values()], ["hesap"])
        self.assertEqual([ad for ad, _y in tyd_web.wasm_dosyalari(kopruler)], ["hesap.wasm"])
        os.remove(os.path.join(self.klasor, "hesap.wasm"))
        a, b = self._kopruler()
        self.assertTrue(python_gerekir(a, b, "web"))         # .wasm yoksa web'de çalışmaz

    @unittest.skipUnless(NODE, "Node.js yok")
    def test_yukleyici_node(self):
        a, b = self._kopruler()
        betik = tyd_web.paket_yukleme_betigi(web_kopruleri(*birlestir(a, b, "web")))
        # yalnızca paket yükleme kısmı (sonrası Flutter'ı başlatır: tarayıcı ister)
        satirlar = betik.replace('<script type="module">', "").splitlines()
        son_satir = max(i for i, s in enumerate(satirlar) if "await Promise.all(" in s)
        betik = "\n".join(satirlar[:son_satir + 1])
        on = ("globalThis.window = globalThis; const fs = await import('fs');\n"
              f"process.chdir({json.dumps(self.klasor)});\n"
              "globalThis.fetch = async (p) => ({ arrayBuffer: async () => fs.readFileSync(p) });\n")
        son = ("\n{ const h = window.__tydPaketler['c:hesap']; const s = [h.hesap_add(2, 3), "
               "h.hesap_length('çağ'), h.hesap_square64(3000000), h.hesap_half(3), h.hesap_hello(), "
               "h.hesap_counter];\ntry { h.hesap_add(2.5, 1); } catch (e) { s.push(e.message); }\n"
               "console.log(JSON.stringify(s)); }\n")
        _yaz(self.klasor, "dene.mjs", on + betik + son)
        r = subprocess.run([NODE, "dene.mjs"], cwd=self.klasor, capture_output=True,
                           encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        sonuc = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(sonuc[:6], [5, 5, 9000000000000, 1.5, "merhaba", 7])
        self.assertIn("tam sayı verilmeli", sonuc[6])


# ================================================================== npm (Python + Node.js)
@unittest.skipUnless(NODE, "Node.js yok")
class NpmPythonda(KlasorluTest):
    def setUp(self):
        super().setUp()
        _yaz(self.klasor, "selam.tydk", SELAM)
        _yaz(self.klasor, "esm.tydk", ESM)
        _yaz(self.klasor, os.path.join("node_modules", "selam", "index.js"), SELAM_JS)
        _yaz(self.klasor, os.path.join("node_modules", "selam", "package.json"),
             '{"name": "selam", "main": "index.js", "dependencies": {"esm_paket": "1"}}')
        _yaz(self.klasor, os.path.join("node_modules", "esm_paket", "i.js"), ESM_JS)
        _yaz(self.klasor, os.path.join("node_modules", "esm_paket", "package.json"),
             '{"name": "esm_paket", "type": "module", "exports": {".": {"import": "./i.js"}}}')

    def test_calisma(self):
        out, err = _python_calistir(NPM_PROGRAM, self.klasor)
        self.assertEqual(out, NPM_BEKLENEN, err)
        self.assertIn("olmadı", err)

    def test_paket_yok(self):
        shutil.rmtree(os.path.join(self.klasor, "node_modules"))
        out, err = _python_calistir('kullan "selam.tydk"\nyazdır selam.selamla("a")\n', self.klasor)
        self.assertIn("npm install selam", err)

    def test_exe_yanina_klasorler(self):
        k, _h = kopru.coz(SELAM, os.path.join(self.klasor, "selam.tydk"))
        goreli = sorted(g for _k, g in tyd_exe._npm_klasorleri(k))
        self.assertEqual(goreli, [os.path.join("node_modules", "esm_paket"),
                                  os.path.join("node_modules", "selam")])


class NodeYokken(KlasorluTest):
    def test_ileti(self):
        _yaz(self.klasor, "selam.tydk", SELAM)
        ozet = kopru.coz(SELAM, os.path.join(self.klasor, "selam.tydk"))[0].ozet()
        with mock.patch("shutil.which", return_value=None), mock.patch("os.path.isfile", return_value=False):
            with self.assertRaises(ImportError) as h:
                calisma._JSKanal("selam", self.klasor)
        self.assertIn("Node.js", str(h.exception))
        self.assertEqual(ozet["hedefler"]["javascript"], "selam")


# ================================================================== Python async
class PythonEszamansiz(KlasorluTest):
    def test_async_islev(self):
        _yaz(self.klasor, "zaman.tydk", ASYNC)
        out, err = _python_calistir(ASYNC_PROGRAM, self.klasor)
        self.assertEqual(out, ["bitti", "yine"], err)


# ================================================================== Java / .NET
@unittest.skipUnless(_dotnet_hazir(), "pythonnet ya da .NET yok")
class DotnetGenisletme(KlasorluTest):
    def test_generic_geri_cagri_olay_task(self):
        _yaz(self.klasor, "net.tydk", NET)
        out, err = _python_calistir(NET_PROGRAM, self.klasor)
        if not out and ("RuntimeError" in err or "clr" in err.lower()):
            self.skipTest(".NET çalışma ortamı yüklenemedi: " + err[-300:])
        self.assertEqual(out, ["3 ccc a", "42", "bağlandı"], err)


@unittest.skipUnless(_java_hazir(), "JPype ya da Java 9+ yok")
class JavaGenisletme(KlasorluTest):
    def test_geri_cagri_ve_future(self):
        _yaz(self.klasor, "jv.tydk", JV)
        out, err = _python_calistir(JV_PROGRAM, self.klasor)
        self.assertEqual(out, ["[ccc, bb, a]", "Java'dan merhaba"], err)


class JavaOrtami(KlasorluTest):
    def test_exe_yanindaki_java_once(self):
        ev = os.path.join(self.klasor, "java")
        jvm = calisma._jvm_dosyasi(ev)
        self.assertIsNone(jvm)
        if os.name == "nt":
            parca = ("bin", "server", "jvm.dll")
        elif sys.platform == "darwin":
            parca = ("lib", "server", "libjvm.dylib")
        else:
            parca = ("lib", "server", "libjvm.so")
        _yaz(ev, os.path.join(*parca), "")
        with mock.patch.object(sys, "frozen", True, create=True), \
                mock.patch.object(sys, "executable", os.path.join(self.klasor, "program.exe")):
            self.assertEqual(calisma._java_bul(), os.path.join(ev, *parca))

    def test_jdk_yoksa_uyari(self):
        satirlar = []
        with mock.patch.object(platform_katmani, "jdk_bul", return_value=None):
            tyd_exe._java_ortami_koy(self.klasor, [], satirlar.append)
        self.assertIn("Java 9", satirlar[0])
        self.assertFalse(os.path.exists(os.path.join(self.klasor, "java")))

    @unittest.skipUnless(platform_katmani.jdk_bul(), "jlink'i olan JDK yok")
    def test_jlink(self):
        satirlar = []
        tyd_exe._java_ortami_koy(self.klasor, [], satirlar.append)
        self.assertTrue(calisma._jvm_dosyasi(os.path.join(self.klasor, "java")), satirlar)
        self.assertIn("java.sql", satirlar[-1])


if __name__ == "__main__":
    unittest.main()
