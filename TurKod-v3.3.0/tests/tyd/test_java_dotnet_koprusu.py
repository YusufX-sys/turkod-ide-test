"""Java ve .NET kapısı: `java "..."` (JPype) ve `dotnet "..."` (pythonnet) köprüleri.
JPype / Java 9+ ya da pythonnet / .NET yoksa o testler atlanır (deneme makinelerinde kurulur);
javac bulunursa küçük bir Java kitaplığı derlenip .jar'dan köprü çıkarma da denenir."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.diller import dil_bul  # noqa: E402
from turkod_ide.diller.tyd_dili import _cozumle_denetle  # noqa: E402
from turkod_ide.tyd import calisma, kopru  # noqa: E402
from turkod_ide.tyd.birlestir import python_gerekir  # noqa: E402
from turkod_ide.tyd.kopru_cikar import kopru_komutu  # noqa: E402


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


JAVA_HAZIR = _java_hazir()
DOTNET_HAZIR = _dotnet_hazir()

MAT_JAVA = """köprü mat
java "java.lang.Math"
komut karekök(x: sayı) -> sayı = sqrt
komut en_büyük(a: sayı, b: sayı) -> sayı = max
değer pi: sayı = PI
"""
LISTE_JAVA = """köprü jliste
java "java.util"
komut Liste() -> Liste = ArrayList
tür Liste
    komut ekle(x: herhangi) -> mantık = add
    komut boyut() -> sayı = size
komut ters_çevir(l: herhangi) -> yok = Collections.reverse
"""
JAVA_PROGRAM = """kullan "mat.tydk"
kullan "jliste.tydk"
yazdır mat.karekök(81), mat.en_büyük(3, 7), yuvarla(mat.pi, 2)
l = jliste.Liste()
l.ekle("a")
l.ekle("b")
yazdır l.boyut()
"""
HESAP_JAVA = """package ornek;
import java.util.*;
public class Hesap {
    public static final String SURUM = "1.0";
    private int toplam;
    public Hesap(int bas) { toplam = bas; }
    public int ekle(int x) { toplam += x; return toplam; }
    public static String selamla(String ad) { return "Merhaba " + ad + "!"; }
    public static List<String> harfler(String s) {
        List<String> l = new ArrayList<>();
        for (char c : s.toCharArray()) l.add(String.valueOf(c));
        return l;
    }
    public static int bol(int a, int b) { return a / b; }
}
"""
MAT_DOTNET = """köprü mat
dotnet "System.Math"
komut karekök(x: sayı) -> sayı = Sqrt
komut yuvarla(x: sayı, basamak: sayı) -> sayı = Round
değer pi: sayı = PI
"""
SISTEM_DOTNET = """köprü sistem
dotnet "System"
komut birleştir(ayraç: yazı, parçalar: liste) -> yazı = String.Join
komut tam_sayıya(y: yazı) -> sayı = Int32.Parse
komut Liste() -> Liste = Collections.ArrayList
tür Liste
    komut ekle(x: herhangi) -> sayı = Add
    özellik eleman_sayısı: sayı = Count
"""
DOTNET_PROGRAM = """kullan "mat.tydk"
kullan "sistem.tydk"
yazdır mat.karekök(81), mat.yuvarla(2.567, 2), yuvarla(mat.pi, 2)
yazdır sistem.birleştir(", ", liste("a", "b", "c")), sistem.tam_sayıya("42") + 1
l = sistem.Liste()
l.ekle("x")
l.ekle(3)
yazdır l.eleman_sayısı
yazdır sistem.tam_sayıya("kedi")
"""


def _yaz(klasor, ad, metin):
    with open(os.path.join(klasor, ad), "w", encoding="utf-8") as f:
        f.write(metin)


def _calistir(kod, klasor, ortam=None):
    py, hata = dil_bul("a.tyd").hazirla(kod, klasor, klasor)
    assert hata is None, hata
    _yaz(klasor, "_program.py", "import _tyd_calisma\n" + py)
    r = subprocess.run([sys.executable, "-X", "utf8", "_program.py"], cwd=klasor, capture_output=True,
                       encoding="utf-8", errors="replace", timeout=180, env=ortam)
    return r.stdout.splitlines(), r.stderr


class KlasorluTest(unittest.TestCase):
    def setUp(self):
        self.klasor = tempfile.mkdtemp(prefix="tyd_jn_")

    def tearDown(self):
        shutil.rmtree(self.klasor, ignore_errors=True)


class Sozlesme(KlasorluTest):
    def test_hedefler(self):
        for metin, hedef in ((MAT_JAVA, "java"), (MAT_DOTNET, "dotnet")):
            k, h = kopru.coz(metin)
            self.assertEqual(h, [])
            self.assertEqual(list(k.hedefler), [hedef])
            self.assertIn("dizin", k.ozet())

    def test_exe_python_ile(self):
        _yaz(self.klasor, "mat.tydk", MAT_JAVA)
        a, b, t = _cozumle_denetle('kullan "mat.tydk"\nyazdır mat.karekök(4)\n', self.klasor)
        self.assertEqual([x.ileti for x in t if x.onem == "hata"], [])
        self.assertTrue(python_gerekir(a, b, "exe"))

    def test_denetim(self):
        _yaz(self.klasor, "mat.tydk", MAT_JAVA)
        _a, _b, t = _cozumle_denetle('kullan "mat.tydk"\nyazdır mat.karekök("x")\n', self.klasor)
        self.assertTrue([x for x in t if x.onem == "hata"])

    def test_kitaplik_dosyalari(self):
        from turkod_ide.tyd_exe import _kopru_kitaplik_dosyalari
        _yaz(self.klasor, "j.tydk", MAT_JAVA)
        for ad in ("a.jar", "b.dll", "c.txt"):
            _yaz(self.klasor, ad, "x")
        k, _h = kopru.coz(MAT_JAVA, os.path.join(self.klasor, "j.tydk"))
        self.assertEqual([os.path.basename(x) for x in _kopru_kitaplik_dosyalari(k)], ["a.jar"])
        k.hedefler = {"dotnet": "System"}
        self.assertEqual([os.path.basename(x) for x in _kopru_kitaplik_dosyalari(k)], ["b.dll"])


class JavaBulma(KlasorluTest):
    def test_surum(self):
        for metin, beklenen in (('JAVA_VERSION="21.0.8"', 21), ('JAVA_VERSION="1.8.0_481"', 8),
                                ('JAVA_VERSION="17"', 17)):
            _yaz(self.klasor, "release", metin + "\n")
            self.assertEqual(calisma._java_surumu(self.klasor), beklenen)
        os.remove(os.path.join(self.klasor, "release"))
        self.assertEqual(calisma._java_surumu(self.klasor), 0)


class KurulumYokken(KlasorluTest):
    """JPype / pythonnet kurulu değilse ne kurulacağı Türkçe söylenir."""

    def test_iletiler(self):
        sahte = os.path.join(self.klasor, "sahte")
        os.makedirs(sahte)
        for modul in ("jpype", "pythonnet"):
            _yaz(sahte, modul + ".py", "raise ImportError('yok')\n")
        ortam = dict(os.environ, PYTHONPATH=sahte + os.pathsep + os.environ.get("PYTHONPATH", ""))
        _yaz(self.klasor, "mat.tydk", MAT_JAVA)
        _out, err = _calistir('kullan "mat.tydk"\nyazdır mat.karekök(4)\n', self.klasor, ortam)
        self.assertIn("pip yükle JPype1", err)
        _yaz(self.klasor, "mat.tydk", MAT_DOTNET)
        _out, err = _calistir('kullan "mat.tydk"\nyazdır mat.karekök(4)\n', self.klasor, ortam)
        self.assertIn("pip yükle pythonnet", err)


@unittest.skipUnless(JAVA_HAZIR, "JPype ya da Java 9+ yok")
class JavaCalisma(KlasorluTest):
    def test_hazir_siniflar(self):
        _yaz(self.klasor, "mat.tydk", MAT_JAVA)
        _yaz(self.klasor, "jliste.tydk", LISTE_JAVA)
        out, err = _calistir(JAVA_PROGRAM, self.klasor)
        self.assertEqual(out, ["9 7 3.14", "2"], err)

    def test_sinif_yok(self):
        _yaz(self.klasor, "y.tydk", 'köprü y\njava "ornek.BoyleSinifYok"\nkomut f() -> yok\n')
        _out, err = _calistir('kullan "y.tydk"\ny.f()\n', self.klasor)
        self.assertIn("Java'da bulunamadı", err)

    def test_cikarma(self):
        cikti = os.path.join(self.klasor, "m.tydk")
        satirlar = []
        self.assertEqual(kopru_komutu(["java", "java.lang.Math", "--çıktı", cikti], satirlar.append), 0,
                         satirlar)
        with open(cikti, encoding="utf-8") as f:
            metin = f.read()
        k, h = kopru.coz(metin)
        self.assertEqual(h, [])
        self.assertEqual(k.hedefler, {"java": "java.lang"})
        self.assertEqual(k.uyeler["mutlak"].yabanci, "Math.abs")
        self.assertEqual(k.uyeler["pi"].cesit, "değer")


@unittest.skipUnless(JAVA_HAZIR and shutil.which("javac") and shutil.which("jar"), "javac yok")
class JavaKitapligi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.klasor = tempfile.mkdtemp(prefix="tyd_jar_")
        kaynak = os.path.join(cls.klasor, "src", "ornek")
        os.makedirs(kaynak)
        _yaz(kaynak, "Hesap.java", HESAP_JAVA)
        cikti = os.path.join(cls.klasor, "out")
        for komut in (["javac", "--release", "11", "-d", cikti, os.path.join(kaynak, "Hesap.java")],
                      ["jar", "cf", os.path.join(cls.klasor, "hesap.jar"), "-C", cikti, "."]):
            r = subprocess.run(komut, capture_output=True, encoding="utf-8", errors="replace")
            if r.returncode != 0:
                raise unittest.SkipTest("Java kitaplığı derlenemedi: " + r.stderr[-400:])
        shutil.rmtree(os.path.join(cls.klasor, "src"))
        shutil.rmtree(cikti)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.klasor, ignore_errors=True)

    def test_jar_koprusu(self):
        cikti = os.path.join(self.klasor, "hesap.tydk")
        satirlar = []
        self.assertEqual(kopru_komutu(["java", os.path.join(self.klasor, "hesap.jar"), "--çıktı", cikti],
                                      satirlar.append), 0, satirlar)
        with open(cikti, encoding="utf-8") as f:
            metin = f.read()
        k, h = kopru.coz(metin)
        self.assertEqual(h, [], metin)
        self.assertEqual(k.hedefler, {"java": "ornek"})
        self.assertIn("Hesap", k.turler)
        program = ('kullan "hesap.tydk"\n'
                   'yazdır hesap.selamla("Ece"), hesap.SURUM\n'
                   'yazdır uzunluk(hesap.harfler("kedi"))\n'
                   'h = hesap.Hesap(10)\n'
                   'h.ekle(5)\n'
                   'yazdır h.ekle(2)\n'
                   'yazdır hesap.bol(7, 0)\n')
        out, err = _calistir(program, self.klasor)
        self.assertEqual(out, ["Merhaba Ece! 1.0", "4", "17"], err)
        self.assertIn("Java hatası (ArithmeticException)", err)


@unittest.skipUnless(DOTNET_HAZIR, "pythonnet ya da .NET yok")
class DotnetCalisma(KlasorluTest):
    def test_hazir_turler(self):
        _yaz(self.klasor, "mat.tydk", MAT_DOTNET)
        _yaz(self.klasor, "sistem.tydk", SISTEM_DOTNET)
        out, err = _calistir(DOTNET_PROGRAM, self.klasor)
        if "NET bulunamadı" in err:
            self.skipTest(".NET çalışma ortamı yüklenemedi: " + err[-300:])
        self.assertEqual(out, ["9 2.57 3.14", "a, b, c 43", "2"], err)
        self.assertIn(".NET hatası (FormatException)", err)

    def test_cikarma(self):
        cikti = os.path.join(self.klasor, "m.tydk")
        satirlar = []
        sonuc = kopru_komutu(["dotnet", "System.Math", "--çıktı", cikti], satirlar.append)
        if sonuc and any("NET bulunamadı" in s for s in satirlar):
            self.skipTest(".NET çalışma ortamı yüklenemedi")
        self.assertEqual(sonuc, 0, satirlar)
        with open(cikti, encoding="utf-8") as f:
            k, h = kopru.coz(f.read())
        self.assertEqual(h, [])
        self.assertEqual(k.hedefler, {"dotnet": "System"})
        self.assertEqual(k.uyeler["mutlak"].yabanci, "Math.Abs")
        self.assertEqual(k.uyeler["mutlak"].tur, "sayı")


if __name__ == "__main__":
    unittest.main()
