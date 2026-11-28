"""TürKod <-> Python çevirisi: gidiş-dönüş, metin/yorum koruması, satır
yapısı, Türkçe harfli/harfsiz yazım eşdeğerliği ve çevrilen kodun gerçekten
çalışması (ayrı süreçte, sys.executable ile).

Çalıştırma (proje kökünde):
    python -m unittest tests.test_ceviri_gidis_donus
"""
import ast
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
        finally:
            for k, v in eski.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
    with contextlib.redirect_stdout(io.StringIO()):
        from turkod_ide import converter, dictionary
    return converter, dictionary


cevirici, sozluk_mod = _turkod_ice_aktar()
ileri = cevirici.turkce_kodu_donustur
geri = cevirici.python_kodu_turkceye_cevir
katla = sozluk_mod._ascii_katlanmis


def calistir(py_kodu, zaman=30):
    """Python kodunu ayrı süreçte çalıştırır: (çıkış kodu, stdout, stderr)."""
    dizin = tempfile.mkdtemp(prefix="turkod_test_calis_")
    try:
        yol = os.path.join(dizin, "program.py")
        with open(yol, "w", encoding="utf-8") as f:
            f.write(py_kodu)
        ortam = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
        r = subprocess.run([sys.executable, "-X", "utf8", yol], cwd=dizin,
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=zaman, env=ortam)
        return r.returncode, r.stdout, r.stderr
    finally:
        shutil.rmtree(dizin, ignore_errors=True)


def gecerli_python(kod):
    try:
        compile(kod, "<test>", "exec")
        return True
    except SyntaxError:
        return False


# (ad, TürKod kodu, beklenen çıktı). Kullanıcı adları ve metinler ASCII:
# Türkçe harfsiz (katlanmış) hâli de aynı çıktıyı vermeli.
PROGRAMLAR = [
    ("kosul", "x = 5\ny = 3\neğer x > y ise:\n    yazdır('buyuk')\ndeğilse:\n    yazdır('kucuk')\n",
     "buyuk\n"),
    ("degilse_eger", "x = 2\neğer x 1 ise:\n    yazdır('bir')\ndeğilse_eğer x 2 ise:\n"
     "    yazdır('iki')\ndeğilse:\n    yazdır('yok')\n", "iki\n"),
    ("icin_aralik", "t = 0\niçin i aralık(5):\n    t += i\nyazdır(t)\n", "10\n"),
    ("icin_icinde", "için k içinde ['a', 'b']:\n    yazdır(k)\n", "a\nb\n"),
    ("dongu", "n = 3\ndöngü n > 0:\n    yazdır(n)\n    n -= 1\n", "3\n2\n1\n"),
    ("liste", "l = [3, 1, 2]\nl.sona_ekle(0)\nyazdır(sıralanmış(l), uzunluk(l), en_büyük(l), "
     "en_küçük(l), toplam(l))\n", "[0, 1, 2, 3] 4 3 0 6\n"),
    ("fonksiyon", "fonksiyon kare(n):\n    döndür n * n\nyazdır(kare(4))\n", "16\n"),
    ("sinif", "sınıf Kedi:\n    fonksiyon __başlat__(kendisi, ad):\n        kendisi.ad = ad\n"
     "    fonksiyon ses(kendisi):\n        döndür kendisi.ad + ' miyav'\n"
     "yazdır(Kedi('tekir').ses())\n", "tekir miyav\n"),
    ("dene", "dene:\n    x = 1 / 0\nhata_yakala SıfıraBölmeHatası:\n    yazdır('sifir')\n"
     "sonunda:\n    yazdır('bitti')\n", "sifir\nbitti\n"),
    ("mantik", "a = Doğru\nb = Yanlış\nyazdır(a ve değil b, a veya b, Hiçlik)\n",
     "True True None\n"),
    ("uretec", "yazdır([x * 2 için x içinde aralık(4) eğer x % 2 == 0])\n", "[0, 4]\n"),
    ("isimsiz", "kare = isimsiz s: s * s\nyazdır(liste(harita(kare, [1, 2])))\n", "[1, 4]\n"),
    ("f_metin", "ad = 'Ali'\nyazdır(f'Merhaba {ad}, {uzunluk(ad)} harf')\n", "Merhaba Ali, 3 harf\n"),
    ("sozluk", "d = {'a': 1}\nyazdır(d.getir('a'), d.getir('b', 0))\n", "1 0\n"),
    ("matematik", "içe_aktar matematik\nyazdır(matematik.karekök(16), matematik.pi > 3)\n",
     "4.0 True\n"),
    ("ile", "içe_aktar io\nile io.StringIO('x') olarak f:\n    yazdır(f.oku())\n", "x\n"),
    ("eslestir", "k = 2\neşleştir k:\n    durumunda 1:\n        yazdır('bir')\n"
     "    durumunda 2:\n        yazdır('iki')\n", "iki\n"),
    ("ise_karsilastirma", "x = 3\neğer x > 2 ise:\n    yazdır('evet')\n", "evet\n"),
    ("tek_ad_ise", "hazir = [1]\neğer hazir ise:\n    yazdır('dolu')\n", "dolu\n"),
    ("degil_ise", "bos = []\neğer bos değil ise:\n    yazdır('bos')\n", "bos\n"),
    ("degil_on_ek", "bos = []\neğer değil bos ise:\n    yazdır('bos')\n", "bos\n"),
    ("ayirici", "yazdır(1, 2, ayırıcı='-', sonlandırıcı='!\\n')\n", "1-2!\n"),
    ("kuresel", "sayac = 0\nfonksiyon art():\n    küresel sayac\n    sayac += 1\nart()\nart()\n"
     "yazdır(sayac)\n", "2\n"),
]


class MetinVeYorumKorumaTestleri(unittest.TestCase):
    def test_metin_turleri_ve_yorum(self):
        # Her örnekte yalnızca satır başındaki yazdır( çevrilir; metin ve
        # yorum içleri aynen kalır.
        ornekler = [
            'yazdır("""çok\neğer satırlı\nyazdır ise:\n""")\n',
            "yazdır('o\\'nun eğer yazdır')\n",
            'yazdır("a \\" yazdır \\" b")\n',
            "yazdır(b'yazdir')\n",
            "yazdır(u'yazdır')\n",
            'yazdır("\\N{BULLET} yazdır")\n',
            'yazdır("a # yazdır")\n',
            "yazdır('a', 'yazdır'  # 'yorum' yazdır\n)\n",
            "yazdır('''a''')  # yazdır \"tırnak\n",
        ]
        for kod in ornekler:
            with self.subTest(kod=kod):
                self.assertEqual(ileri(kod), "print(" + kod[len("yazdır("):])
        for kod in ("x = 1  # don't eğer yazdır\n", "# sadece yorum: eğer yazdır ise:\n"):
            with self.subTest(kod=kod):
                self.assertEqual(ileri(kod), kod)

    def test_f_metin_ifadeleri_cevrilir_metni_cevrilmez(self):
        ornekler = {
            'yazdır(F"{uzunluk([1])} uzunluk")\n': 'print(F"{len([1])} uzunluk")\n',
            'yazdır(rf"{uzunluk([1])} \\d uzunluk")\n': 'print(rf"{len([1])} \\d uzunluk")\n',
            'yazdır(f"""\n{uzunluk([1])}\nuzunluk\n""")\n': 'print(f"""\n{len([1])}\nuzunluk\n""")\n',
            'yazdır(f"{{yazdır}}")\n': 'print(f"{{yazdır}}")\n',
            "d = {'yazdır': 1}\nyazdır(f\"{d['yazdır']}\")\n":
                "d = {'yazdır': 1}\nprint(f\"{d['yazdır']}\")\n",
            'g = 5\nyazdır(f"{3:>{g}}")\n': 'g = 5\nprint(f"{3:>{g}}")\n',
            "yazdır(f'{1}' 'yazdır')\n": "print(f'{1}' 'yazdır')\n",
        }
        for kod, beklenen in ornekler.items():
            with self.subTest(kod=kod):
                self.assertEqual(ileri(kod), beklenen)

    def test_ters_yonde_metin_ve_yorum_korunur(self):
        kod = "x = 'print len if'  # for while print\ny = \"\"\"\nif x:\n    print\n\"\"\"\n"
        self.assertEqual(geri(kod), kod)


class SatirYapisiTestleri(unittest.TestCase):
    def test_crlf_ve_tek_cr_lf_olur(self):
        self.assertEqual(ileri("yazdır(1)\r\nyazdır(2)\r\n"), "print(1)\nprint(2)\n")
        self.assertEqual(ileri("yazdır(1)\ryazdır(2)\r"), "print(1)\nprint(2)\n")

    def test_bom_silinir(self):
        self.assertEqual(ileri("\ufeffyazdır(1)\n"), "print(1)\n")

    def test_bos_ve_bosluklu_dosya(self):
        for kod in ("", "\n\n", "    \n", "\t\n"):
            with self.subTest(kod=kod):
                self.assertEqual(ileri(kod), kod)

    def test_satir_sonu_olmayan_son_satir(self):
        self.assertEqual(ileri("yazdır(1)  # son"), "print(1)  # son")

    def test_sekme_girintisi_korunur(self):
        self.assertEqual(ileri("eğer Doğru ise:\n\tyazdır(1)\n"), "if True:\n\tprint(1)\n")

    def test_satir_devami_ve_parantez_icinde_satir(self):
        self.assertEqual(ileri("x = 1 + \\\n    uzunluk([1])\n"), "x = 1 + \\\n    len([1])\n")
        self.assertEqual(ileri("x = (1,\n  uzunluk([2]))  # eğer\n"),
                         "x = (1,\n  len([2]))  # eğer\n")

    def test_satir_sayisi_her_programda_korunur(self):
        for ad, kod, _ in PROGRAMLAR:
            for yazim in (kod, katla(kod), kod.replace("\n", "\r\n")):
                with self.subTest(ad=ad, yazim=yazim[:20]):
                    self.assertEqual(ileri(yazim).count("\n"), kod.count("\n"))

    def test_cok_uzun_satir(self):
        kod = "x = " + " + ".join(["uzunluk([1])"] * 3000) + "\n"
        py = ileri(kod)
        self.assertEqual(py, "x = " + " + ".join(["len([1])"] * 3000) + "\n")


class TurkceHarfsizYazimTestleri(unittest.TestCase):
    """TürKod'da "yazdir" = "yazdır", "eger" = "eğer" (Türkçe klavyesi olmayan
    çocuk). Aynı program iki yazımla aynı Python kodunu vermeli."""

    def test_programlar_iki_yazimla_ayni_python(self):
        for ad, kod, _ in PROGRAMLAR:
            with self.subTest(ad=ad):
                self.assertEqual(ileri(katla(kod)), ileri(kod))

    def test_harfsiz_eger_tek_ad_ise(self):
        # "eğer hazır ise:" -> "if hazır:" çalışıyor; harfsiz yazımı
        # "eger hazir ise:" -> "if == hazir:" (sözdizimi hatası) oluyordu.
        self.assertEqual(ileri("hazir = 1\neger hazir ise:\n    gec\n"),
                         "hazir = 1\nif hazir:\n    pass\n")

    def test_harfsiz_degil_ise(self):
        self.assertEqual(ileri("x = 1\neger x degil ise:\n    gec\n"),
                         "x = 1\nif not x:\n    pass\n")

    def test_harfsiz_degil_on_ek_ise(self):
        self.assertEqual(ileri("a = 1\neger degil a ise:\n    gec\n"),
                         "a = 1\nif not a:\n    pass\n")

    def test_kullanici_adinin_harfsiz_yazimi_ayni_kutu(self):
        self.assertEqual(ileri("sayı = 5\nyazdır(sayi)\n"), "sayı = 5\nprint(sayı)\n")


class IseKalibiTestleri(unittest.TestCase):
    def test_metin_ile_esitlik(self):
        # "eğer yaş 18 ise:" -> "if yaş == 18:" çalışıyor, ama sağ taraf
        # metin olunca "if cevap 'evet':" (sözdizimi hatası) çıkıyordu.
        self.assertEqual(ileri("cevap = 'evet'\neğer cevap 'evet' ise:\n    geç\n"),
                         "cevap = 'evet'\nif cevap == 'evet':\n    pass\n")

    def test_icinde_ise(self):
        # "eğer 'elma' içinde meyveler ise:" -> "if 'elma' in == meyveler:"
        kod = "meyveler = ['elma']\neğer 'elma' içinde meyveler ise:\n    geç\n"
        self.assertEqual(ileri(kod), "meyveler = ['elma']\nif 'elma' in meyveler:\n    pass\n")

    def test_icinde_ise_ad_ile(self):
        kod = "m = [1]\nx = 1\neğer x içinde m ise:\n    geç\n"
        self.assertEqual(ileri(kod), "m = [1]\nx = 1\nif x in m:\n    pass\n")

    def test_ise_kaliplari_gecerli_python_uretir(self):
        kodlar = [
            "x = 1\neğer x 1 ise:\n    geç\n",
            "x = 1\neğer x Doğru ise:\n    geç\n",
            "x = 1\neğer x Hiçlik ise:\n    geç\n",
            "x = 1\neğer x > 0 ve x 1 ise:\n    geç\n",
            "x = 1\ndöngü x 2 ise:\n    x = 2\n",
            "a = [1]\neğer a[0] 1 ise:\n    geç\n",
            "a = 'x'\neğer uzunluk(a) 1 ise:\n    geç\n",
            "a = 'x'\neğer a.büyük_harf() 'X' ise:\n    geç\n",
        ]
        for kod in kodlar:
            for yazim in (kod, katla(kod)):
                with self.subTest(kod=yazim):
                    self.assertTrue(gecerli_python(ileri(yazim)), ileri(yazim))


class PythonTurkodPythonTestleri(unittest.TestCase):
    """Python -> TürKod -> Python: yapı (AST) ve davranış aynı kalmalı."""

    def assertAyniAst(self, py):
        tr = geri(py)
        geri_py = ileri(tr)
        self.assertEqual(ast.dump(ast.parse(geri_py)), ast.dump(ast.parse(py)),
                         f"\nTürKod:\n{tr}\nPython:\n{geri_py}")

    def test_kucuk_programlar_ayni_ast(self):
        programlar = [
            "x = [1, 2]\nwhile 3 not in x:\n    x.append(3)\nprint(x)\n",
            "for i in range(len([1, 2])):\n    print(i)\n",
            "d = {'a': 1}\nfor k, v in d.items():\n    print(k, v)\n",
            "print(list(map(lambda x: x * 2, [1, 2])), list(filter(None, [0, 1])))\n",
            "import math\nprint(math.floor(2.7), math.sqrt(9), math.pi > 3)\n",
            "x = 5\nprint('big' if x > 3 else 'small')\n",
            "try:\n    1/0\nexcept ZeroDivisionError as e:\n    print('z')\nfinally:\n    print('f')\n",
            "def f(n):\n    if n <= 1:\n        return 1\n    return n * f(n - 1)\nprint(f(5))\n",
            "s = 'a,b'\nprint(s.split(','), ','.join(['x', 'y']), s.upper().lower())\n",
            "print(f'{len([1])} {\"x\".upper()}')\n",
            "class A:\n    def __init__(self, n):\n        self.n = n\n    def __repr__(self):\n"
            "        return f'A({self.n})'\nprint(A(3))\n",
            "async def f():\n    return 1\n",
            "x = 1\nmatch x:\n    case 1:\n        print('bir')\n    case _:\n        pass\n",
            "with open('a') as f, open('b') as g:\n    pass\n",
            "a, *b = [1, 2, 3]\nglobal_x = [i for i in range(3) if i]\n",
        ]
        for py in programlar:
            with self.subTest(py=py):
                self.assertAyniAst(py)

    def test_standart_kutuphane_dosyalari_ayni_ast(self):
        import bisect
        import colorsys
        import heapq
        import keyword
        import shlex
        for modul in (colorsys, bisect, heapq, keyword, shlex):
            with self.subTest(modul=modul.__name__):
                with open(modul.__file__, encoding="utf-8") as f:
                    self.assertAyniAst(f.read())

    def _ayni_davranis(self, py):
        tr = geri(py)
        geri_py = ileri(tr)
        a, b = calistir(py), calistir(geri_py)
        self.assertEqual((a[0], a[1]), (b[0], b[1]),
                         f"\nTürKod:\n{tr}\nPython:\n{geri_py}\nHata:\n{b[2][-400:]}")

    def test_kullanici_metodu_self_ile_cagrilinca(self):
        # "def count(self)" -> "fonksiyon say(kendisi)" oluyor ama
        # "self.count()" çevrilmiyordu: geri çevrilen programda
        # AttributeError: 'K' object has no attribute 'count'.
        for py in (
            "class K:\n    def count(self):\n        return 2\n    def g(self):\n"
            "        return self.count() + 1\nprint(K().g())\n",
            "class Oyuncu:\n    def move(self):\n        return 1\n    def tick(self):\n"
            "        return self.move()\nprint(Oyuncu().tick())\n",
            "class A:\n    def size(self):\n        return 4\n    def area(self):\n"
            "        return self.size() ** 2\nprint(A().area())\n",
        ):
            with self.subTest(py=py):
                self._ayni_davranis(py)

    def test_kullanici_metodu_self_olmadan(self):
        for py in (
            "class A:\n    def wrap(self, x):\n        return x * 2\nprint(A().wrap(3))\n",
            "def f(text):\n    return text + '!'\nprint(f(text='a'))\n",
            "class P:\n    def __init__(self, name):\n        self.name = name\n"
            "p = P(name='x')\nprint(p.name)\n",
            "def g(*, color='r'):\n    return color\nprint(g(color='b'))\n",
            "class C:\n    count = 0\n    def inc(self):\n        C.count += 1\n"
            "        return C.count\nprint(C().inc())\n",
        ):
            with self.subTest(py=py):
                self._ayni_davranis(py)

    def test_standart_modul_api_si_korunur(self):
        # Gerçek bir modül Python -> TürKod -> Python çevrilince genel
        # API'si (textwrap.wrap, string.Formatter.parse) kaybolmamalı.
        import string
        import textwrap
        denemeler = {
            textwrap: "print(M.wrap('bir iki uc dort', 7), M.fill('a b c', width=3))",
            string: "print(M.Formatter().format('{0}{a}', 1, a=2))",
        }
        dizin = tempfile.mkdtemp(prefix="turkod_test_modul_")
        try:
            for modul, deneme in denemeler.items():
                with self.subTest(modul=modul.__name__):
                    with open(modul.__file__, encoding="utf-8") as f:
                        kaynak = f.read()
                    with open(os.path.join(dizin, "M.py"), "w", encoding="utf-8") as f:
                        f.write(ileri(geri(kaynak)))
                    beklenen = subprocess.run(
                        [sys.executable, "-c", f"import {modul.__name__} as M\n{deneme}"],
                        capture_output=True, text=True, cwd=dizin, timeout=60)
                    sonuc = subprocess.run(
                        [sys.executable, "-c", f"import M\n{deneme}"],
                        capture_output=True, text=True, cwd=dizin, timeout=60)
                    self.assertEqual(sonuc.stdout, beklenen.stdout, sonuc.stderr[-300:])
        finally:
            shutil.rmtree(dizin, ignore_errors=True)


class KutuphaneTablosuTestleri(unittest.TestCase):
    def test_tkinter_sabitleri_baska_kutuphaneye_sizmaz(self):
        # TK_SABITLER (".pencere" -> ".Tk", ".ilerleme_çubuğu" ->
        # ".Progressbar") her nesneye ve modül tablosundan ÖNCE uygulanıyor:
        # modül tablosundaki streamlit.ilerleme_çubuğu -> streamlit.progress
        # maddesi hiç çalışmıyordu.
        ornekler = {
            "içe_aktar streamlit\nx = streamlit.ilerleme_çubuğu(3)\n":
                "import streamlit\nx = streamlit.progress(3)\n",
            "içe_aktar streamlit\nx = streamlit.renk_seçici('a')\n":
                "import streamlit\nx = streamlit.color_picker('a')\n",
            "içe_aktar pyautogui\nx = pyautogui.pencere\n":
                "import pyautogui\nx = pyautogui.Window\n",
        }
        for kod, beklenen in ornekler.items():
            with self.subTest(kod=kod):
                self.assertEqual(ileri(kod), beklenen)

    def test_tkinter_sabitleri_tkinter_da_calisir(self):
        kod = "içe_aktar tkinter olarak tk\np = tk.pencere()\nb = tk.düğme(p)\n"
        self.assertEqual(ileri(kod), "import tkinter as tk\np = tk.Tk()\nb = tk.Button(p)\n")


class CevrilenKodCalisirTestleri(unittest.TestCase):
    def test_programlar_beklenen_ciktiyi_verir(self):
        for ad, kod, beklenen in PROGRAMLAR:
            for yazim_adi, yazim in (("türkçe", kod), ("harfsiz", katla(kod))):
                with self.subTest(ad=ad, yazim=yazim_adi):
                    kodu, cikti, hata = calistir(ileri(yazim))
                    self.assertEqual(kodu, 0, f"{ileri(yazim)}\n{hata[-400:]}")
                    if beklenen is not None:
                        self.assertEqual(cikti, beklenen)

    def test_ise_metin_programi_calisir(self):
        kod = "cevap = 'evet'\neğer cevap 'evet' ise:\n    yazdır('tamam')\n"
        self.assertEqual(calistir(ileri(kod))[1], "tamam\n")

    def test_icinde_ise_programi_calisir(self):
        kod = "meyveler = ['elma']\neğer 'elma' içinde meyveler ise:\n    yazdır('var')\n"
        self.assertEqual(calistir(ileri(kod))[1], "var\n")


if __name__ == "__main__":
    unittest.main()
