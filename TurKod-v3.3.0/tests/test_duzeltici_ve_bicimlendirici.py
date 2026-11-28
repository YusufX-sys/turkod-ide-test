"""Akıllı Düzelt (yalnızca statik, kod çalıştırılmadan) ve Biçimlendir için
özellik testleri: tipik çocuk hataları düzeltiliyor mu, sonuç sözdizimsel
olarak geçerli mi, doğru kod bozulmadan kalıyor mu; biçimlendirme ikinci kez
uygulanınca değişmiyor mu, anlamı koruyor mu, TürKod yazım düzenine uyuyor mu.

Çalıştırma (proje kökünde):
    python -m unittest tests.test_duzeltici_ve_bicimlendirici
"""
import ast
import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

_SANAL_EV = tempfile.mkdtemp(prefix="turkod_duz_bic_ev_")
import atexit  # noqa: E402
atexit.register(shutil.rmtree, _SANAL_EV, True)
for _degisken in ("USERPROFILE", "HOME", "LOCALAPPDATA"):
    os.environ[_degisken] = _SANAL_EV

with contextlib.redirect_stdout(io.StringIO()):
    from turkod_ide.ide_core import IDECore  # noqa: E402
    from turkod_ide.converter import turkce_kodu_donustur  # noqa: E402
    from turkod_ide.kod_araclari import BicimlendirmeHatasi, bicimlendir  # noqa: E402

_CORE = None


def core():
    global _CORE
    if _CORE is None:
        with contextlib.redirect_stdout(io.StringIO()):
            _CORE = IDECore()
    return _CORE


def duzelt(kod):
    with contextlib.redirect_stdout(io.StringIO()), \
            contextlib.redirect_stderr(io.StringIO()):
        return core().duzelt_kod(kod, calistirma_izni=False)


def gecerli_mi(kod):
    try:
        ast.parse(turkce_kodu_donustur(kod))
        return True
    except SyntaxError:
        return False


def ast_imzasi(kod):
    return ast.dump(ast.parse(turkce_kodu_donustur(kod)))


# (açıklama, hatalı kod, beklenen düzeltilmiş kod)
COCUK_HATALARI = [
    ("eğer'de eksik iki nokta",
     "x = 5\neğer x > 3\n    yazdır(x)\n", "x = 5\neğer x > 3:\n    yazdır(x)\n"),
    ("için'de eksik iki nokta",
     "için i içinde aralık(3)\n    yazdır(i)\n", "için i içinde aralık(3):\n    yazdır(i)\n"),
    ("döngü'de eksik iki nokta",
     "x = 0\ndöngü x < 3\n    x = x + 1\n", "x = 0\ndöngü x < 3:\n    x = x + 1\n"),
    ("değilse'de eksik iki nokta",
     "x = 1\neğer x > 0:\n    yazdır(1)\ndeğilse\n    yazdır(2)\n",
     "x = 1\neğer x > 0:\n    yazdır(1)\ndeğilse:\n    yazdır(2)\n"),
    ("fonksiyonda eksik iki nokta",
     "fonksiyon selam(ad)\n    yazdır(ad)\n", "fonksiyon selam(ad):\n    yazdır(ad)\n"),
    ("blok girintisiz",
     "eğer Doğru:\nyazdır(1)\n", "eğer Doğru:\n    yazdır(1)\n"),
    ("gereksiz girinti",
     "x = 1\n    yazdır(x)\n", "x = 1\nyazdır(x)\n"),
    ("sekme ve boşluk karışık",
     "eğer Doğru:\n    yazdır(1)\n\tyazdır(2)\n", "eğer Doğru:\n    yazdır(1)\n    yazdır(2)\n"),
    ("kapanmayan parantez",
     "yazdır((1 + 2)\n", "yazdır((1 + 2))\n"),
    ("kapanmayan parantez, sonraki satır sağlam",
     "yazdır('merhaba'\nyazdır('dünya')\n", "yazdır('merhaba')\nyazdır('dünya')\n"),
    ("fazla kapanan parantez",
     "yazdır(1))\n", "yazdır(1)\n"),
    ("kapanmayan köşeli parantez",
     "liste = [1, 2, 3\nyazdır(liste)\n", "liste = [1, 2, 3]\nyazdır(liste)\n"),
    ("kapanmayan tırnak",
     'yazdır("merhaba)\n', 'yazdır("merhaba")\n'),
    ("karşılaştırmada tek eşittir",
     "x = 3\neğer x = 3:\n    yazdır(x)\n", "x = 3\neğer x == 3:\n    yazdır(x)\n"),
    ("parantezsiz yazdır",
     "yazdır 'merhaba'\n", "yazdır('merhaba')\n"),
    ("yanlış yazılmış komut",
     "yazdr('merhaba')\n", "yazdır('merhaba')\n"),
    ("yanlış yazılmış yerleşik",
     "x = uzunlk([1])\nyazdır(x)\n", "x = uzunluk([1])\nyazdır(x)\n"),
    ("iki hata birden",
     "x = 5\neğer x > 3\n    yazdr(x)\n", "x = 5\neğer x > 3:\n    yazdır(x)\n"),
    # 'tamsayı' yerine alt çizgiyle 'tam_sayı': sözlük doğru adayı ('tamsayı',
    # benzerlik %93) bulur ama "eksik bileşik kelime" kuralı onu
    # 'tam_sayı_demeti'ne (int_tuple, tanımsız) çeviriyor.
    ("alt çizgiyle yazılmış tamsayı",
     "x = tam_sayı('3')\nyazdır(x + 1)\n", "x = tamsayı('3')\nyazdır(x + 1)\n"),
]

DOGRU_KODLAR = [
    "x = 5\neğer x > 3:\n    yazdır('büyük')\ndeğilse:\n    yazdır('küçük')\n",
    "fonksiyon topla(a, b):\n    döndür a + b\nyazdır(topla(2, 3))\n",
    "ad = 'Ali'\nyazdır(f'Merhaba {ad}, eğer gelirsen')\n# eğer yorum değilse\n",
    "s = 'için içinde döngü değilse yazdr'\nyazdır(s)\n",
    "sınıf Kedi:\n    fonksiyon __init__(kendisi, ad):\n        kendisi.ad = ad\n"
    "k = Kedi('Tekir')\nyazdır(k.ad)\n",
    "x = 0\ndöngü x < 3:\n    x += 1\n    eğer x == 2:\n        kır\nyazdır(x)\n",
    "ad = girdi_al('Adın: ')\nyaş = tamsayı(girdi_al('Yaş: '))\nyazdır(ad, yaş + 1)\n",
    "sayaç = 0\nfonksiyon artır():\n    küresel sayaç\n    sayaç += 1\nartır()\nyazdır(sayaç)\n",
    "liste = [3, 1, 2]\nyazdır(sıralanmış(liste), uzunluk(liste))\n",
    "dene:\n    x = 1 / 0\nhata_yakala ZeroDivisionError:\n    yazdır('sıfır')\n",
]


class AkilliDuzeltTestleri(unittest.TestCase):
    def test_cocuk_hatalari_duzeltilir_ve_sonuc_gecerli(self):
        sorunlar = []
        for aciklama, hatali, beklenen in COCUK_HATALARI:
            self.assertFalse(gecerli_mi(hatali) and hatali == beklenen, aciklama)
            r = duzelt(hatali)
            yeni = r.get("kod")
            if not r.get("ok"):
                sorunlar.append(f"{aciklama}: ok değil {r.get('hata')}")
            elif not gecerli_mi(yeni or ""):
                sorunlar.append(f"{aciklama}: sonuç sözdizimsel olarak geçersiz {yeni!r}")
            elif yeni.rstrip("\n") != beklenen.rstrip("\n"):
                sorunlar.append(f"{aciklama}: {hatali!r} -> {yeni!r} (beklenen {beklenen!r})")
        self.assertEqual(sorunlar, [], "\n" + "\n".join(sorunlar))

    def test_dogru_kod_degismez(self):
        for kod in DOGRU_KODLAR:
            self.assertTrue(gecerli_mi(kod), kod)
            r = duzelt(kod)
            self.assertTrue(r.get("ok"), r)
            self.assertEqual(r["kod"].rstrip("\n"), kod.rstrip("\n"))

    def test_duzeltme_ikinci_kez_bir_sey_degistirmez(self):
        for aciklama, hatali, _beklenen in COCUK_HATALARI[:10]:
            ilk = duzelt(hatali)["kod"]
            ikinci = duzelt(ilk)["kod"]
            self.assertEqual(ikinci.rstrip("\n"), ilk.rstrip("\n"), aciklama)

    def test_bos_kod(self):
        self.assertEqual(duzelt("   \n"), {"ok": False, "hata": "Düzeltilecek kod bulunamadı."})


BICIM_ORNEKLERI = [
    "x=1+2*3\nyazdır( x )\n",
    "eğer x>3 :\n  yazdır('a')\ndeğilse:\n        yazdır('b')\n",
    "liste=[1,2,\n   3,4]\nyazdır(liste[1:3],liste[::-1])\n",
    "d={'a':1,'b':[1,2]}\nyazdır(d['a'])\n",
    "fonksiyon f(a,b=2,*args,**kw):\n\tdöndür a+b\n",
    "x = -1\ny = x**-2\n",
    "s = '''çok\n   satırlı    metin  \n'''\nyazdır(s)\n",
    "yazdır(f'{1+2}  boşluk  {\"a\"}')\n",
    "x = 1  # yorum   \n\n\n\n\ny = 2\n",
    "x = (1 +\n     2)\n",
    "x = 1 + \\\n    2\n",
    "kare = isimsiz x: x*2\n",
    "sınıf A:\n    fonksiyon f(kendisi):\n        # yorum\n        geç\n\n    # sonra\n"
    "    fonksiyon g(kendisi): döndür 1\n",
    "x = [i*2 için i içinde aralık(10) eğer i%2==0]\n",
    "yazdır(1, sep='', end = '')\n",
    "fonksiyon f(x: tamsayı = 3) -> tamsayı:\n    döndür x\n",
    "x=1\r\ny=2\r\n",
    "yazdır(-x, +y, ~z)\n",
    "x = 1 if a else-1\n",
    "x = [\n    1,\n    2,\n]\n",
]


class BicimlendirmeTestleri(unittest.TestCase):
    def test_idempotent_ve_anlam_korunur(self):
        for kod in BICIM_ORNEKLERI:
            with self.subTest(kod=kod):
                ilk = bicimlendir(kod)
                self.assertEqual(bicimlendir(ilk), ilk)
                self.assertEqual(ast_imzasi(ilk), ast_imzasi(kod))
                self.assertFalse(any(s != s.rstrip() for s in ilk.split("\n")
                                     if "'''" not in kod))

    def test_girinti_genisligi(self):
        kod = "eğer Doğru:\n  eğer Doğru:\n      yazdır(1)\n"
        self.assertEqual(bicimlendir(kod, 2), "eğer Doğru:\n  eğer Doğru:\n    yazdır(1)\n")
        self.assertEqual(bicimlendir(kod, 8),
                         "eğer Doğru:\n        eğer Doğru:\n                yazdır(1)\n")
        # Geçersiz genişlik varsayılana (4) düşer.
        self.assertEqual(bicimlendir(kod, 0), bicimlendir(kod))

    def test_sozdizimi_hatasinda_turkce_hata(self):
        with self.assertRaises(BicimlendirmeHatasi) as bag:
            bicimlendir("eğer x\n    yazdır(1)\n")
        self.assertIn("sözdizimi", str(bag.exception))
        r = core().kodu_bicimlendir("yazdır((1)\n")
        self.assertFalse(r["ok"])

    def test_sonda_satir_sonu_yoksa_eklenmez(self):
        r = core().kodu_bicimlendir("x=1")
        self.assertEqual(r, {"ok": True, "kod": "x = 1", "degisti": True})

    def test_turkce_anahtar_kelimeden_sonra_bosluk_korunur(self):
        """kod_araclari._bosluk: "Anahtar kelimeden sonra (eğer (x), içinde
        [..]) boşluk korunur" diyor ama yalnızca Python anahtar kelimelerine
        bakıyor (keyword.iskeyword); TürKod'un 'eğer', 'içinde', 'döndür',
        'değil' kelimeleri ad sayılıp çağrıya benzetiliyor."""
        ornekler = {
            "eğer (a ve b):\n    geç\n": "eğer (a ve b):\n    geç\n",
            "eğer x içinde [1, 2]:\n    geç\n": "eğer x içinde [1, 2]:\n    geç\n",
            "fonksiyon f(a):\n    döndür (a + 1)\n": "fonksiyon f(a):\n    döndür (a + 1)\n",
            "y = değil (x)\n": "y = değil (x)\n",
        }
        for kod, beklenen in ornekler.items():
            with self.subTest(kod=kod):
                self.assertEqual(bicimlendir(kod), beklenen)

    def test_dekorator_isaretinden_sonra_bosluk_konmaz(self):
        kod = "@dekor\nfonksiyon f():\n    geç\n"
        self.assertEqual(bicimlendir(kod), kod)

    def test_virgulden_sonra_dilim_bosluklu(self):
        self.assertEqual(bicimlendir("x = y[1:2, ::3]\n"), "x = y[1:2, ::3]\n")


if __name__ == "__main__":
    unittest.main()
