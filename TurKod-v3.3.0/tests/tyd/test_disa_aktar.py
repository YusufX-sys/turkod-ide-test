"""turkod dışa_aktar: TYD kitaplığı → Python / npm (JavaScript) / Dart paketi.

Aynı kitaplık üç dilde de aynı sonucu vermeli. Node ve Dart kurulu değilse o dillerin
çalıştırma denemesi atlanır (paketin dosyaları yine denetlenir).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.tyd import disa_aktar as DA  # noqa: E402
from turkod_ide.tyd_exe import sdk_bul, sablon_dizini  # noqa: E402

KITAPLIK = """-- Okul için küçük hesap kitaplığı

-- İki sayının ortalaması
komut ortalama(a: sayı, b: sayı):
    ver (a + b) / 2

-- Notu harfe çevirir
komut harf_notu(puan: sayı, sınır: sayı = 50):
    eğer puan >= 85:
        ver "A"
    değilse eğer puan >= sınır:
        ver "C"
    ver "F"

komut sayıları_topla(sayılar: liste):
    toplam_değer = 0
    sayılar içindeki her s için:
        toplam_değer = toplam_değer + s
    sayaç = sayaç + 1
    ver toplam_değer

komut sözcükler(cümle):
    ver cümle.böl()

sayaç = 0
okul_adı = "Atatürk İlkokulu"
hesapla büyük_ad = okul_adı.büyük()

komut _gizli():
    ver 1
"""

# Her dilde aynı çıkmalı
BEKLENEN = ["4.5 A C C", "6 4 2", "Atatürk İlkokulu ATATÜRK İLKOKULU", 'liste("bir", "iki")', "HATA"]

PY_DENEME = """import sys
sys.path.insert(0, sys.argv[1])
import hesap as h
from hesap._tyd_calisma import _tyd_yazi as y
print(y(h.ortalama(7, 2)), h.harf_notu(90), h.harf_notu(60), h.harf_notu(40, sınır=30))
print(h.sayilari_topla([1, 2, 3]), h.sayıları_topla([4]), h.sayac)
print(h.okul_adi, h.buyuk_ad)
print(y(h.sozcukler("bir iki")))
try:
    h.ortalama("a", 2)
except TypeError as e:
    print("HATA")
"""

JS_DENEME = """import * as h from "./hesap_npm/index.js";
import { yaziya as y } from "./hesap_npm/tyd_calisma.js";
console.log(y(h.ortalama(7, 2)), h.harf_notu(90), h.harf_notu(60), h.harf_notu(40, 30));
console.log(h.sayilari_topla([1, 2, 3]), h.sayıları_topla([4]), h.sayac);
console.log(h.okul_adi, h.buyuk_ad());
console.log(y(h.sozcukler("bir iki")));
try { h.ortalama("a", 2); } catch (e) { console.log(e instanceof h.TydHata ? "HATA" : e); }
"""

DART_DENEME = """import 'package:hesap/hesap.dart' as h;

void main() {
  print([h.ortalama(7, 2), h.harf_notu(90), h.harf_notu(60), h.harf_notu(40, sinir: 30)].map(h.yaziya).join(' '));
  print([h.sayilari_topla([1, 2, 3]), h.sayilari_topla([4]), h.sayac].map(h.yaziya).join(' '));
  print('${h.okul_adi} ${h.buyuk_ad}');
  print(h.yaziya(h.sozcukler('bir iki')));
  try {
    h.ortalama(1, 2);
    h.sozcukler(5);
  } on h.TydHata {
    print('HATA');
  }
}
"""


def _calistir(komut, cwd):
    ortam = dict(os.environ, PYTHONIOENCODING="utf-8")
    r = subprocess.run(komut, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                       env=ortam, timeout=300)
    return r.returncode, r.stdout, r.stderr


class Ortak(unittest.TestCase):
    def setUp(self):
        self.dizin = tempfile.mkdtemp()
        self.yol = os.path.join(self.dizin, "hesap.tyd")
        with open(self.yol, "w", encoding="utf-8") as f:
            f.write(KITAPLIK)

    def tearDown(self):
        shutil.rmtree(self.dizin, ignore_errors=True)

    def satirlar(self, cikti):
        return [s.rstrip() for s in cikti.strip().splitlines()]


class Kitaplik(Ortak):
    def test_yuz(self):
        _a, _b, uyeler, _k = DA.kitapligi_hazirla(self.yol, "python")
        adlar = [u.ad for u in uyeler]
        self.assertEqual(adlar, ["ortalama", "harf_notu", "sayıları_topla", "sözcükler", "sayaç",
                                 "okul_adı", "büyük_ad"])
        self.assertEqual(uyeler[0].aciklama, "İki sayının ortalaması")
        self.assertEqual(uyeler[1].aciklama, "Notu harfe çevirir")
        self.assertEqual(uyeler[1].girdiler, [("puan", "sayı", False), ("sınır", "sayı", True)])
        self.assertEqual(DA._dosya_belgesi(KITAPLIK.splitlines()), "Okul için küçük hesap kitaplığı")

    def test_kitaplik_olmayan_kod(self):
        for kod, parca in [('yazdır "x"\n', "yazdır"),
                           ("komut a():\n    ver 1\neğer doğru:\n    a()\n", "eğer"),
                           ("komut _a():\n    ver 1\n", "dışarıya verilecek"),
                           ("komut a(:\n", "hata var")]:
            with open(self.yol, "w", encoding="utf-8") as f:
                f.write(kod)
            with self.assertRaises(DA.DisaAktarHatasi) as h:
                DA.disa_aktar(self.yol, "python")
            self.assertIn(parca, str(h.exception))

    def test_kullan_yalniz_python(self):
        with open(self.yol, "w", encoding="utf-8") as f:
            f.write('kullan python "math"\nkomut a():\n    ver math.pi\n')
        with self.assertRaises(DA.DisaAktarHatasi):
            DA.disa_aktar(self.yol, "javascript")
        DA.disa_aktar(self.yol, "python")

    def test_adlar(self):
        self.assertEqual(DA.paket_adi("Hesap Makinesi"), "hesap_makinesi")
        self.assertEqual(DA.paket_adi("3boyut"), "tyd_3boyut")
        self.assertEqual(DA.paket_adi("class"), "class_")
        self.assertEqual(DA.npm_adi("Okul_Hesap"), "okul-hesap")
        self.assertEqual(DA.ascii_katla("sayıları_büyüt"), "sayilari_buyut")

    def test_komut_satiri(self):
        cikti = []
        self.assertEqual(DA.disa_aktar_komutu([self.yol], cikti.append), 1)
        self.assertEqual(DA.disa_aktar_komutu([self.yol, "--dil", "cobol"], cikti.append), 1)
        self.assertEqual(DA.disa_aktar_komutu(
            [self.yol, "--dil", "python", "--sürüm", "2.0.1", "--ad", "okul"], cikti.append), 0)
        with open(os.path.join(self.dizin, "okul_python", "pyproject.toml"), encoding="utf-8") as f:
            toml = f.read()
        self.assertIn('version = "2.0.1"', toml)
        self.assertIn('name = "okul"', toml)

    def test_yayin_bilgileri(self):
        """--lisans / --yazar / --adres: LICENSE, CHANGELOG ve paket bilgileri (yayımlanmaz)."""
        ayar = dict(lisans="MIT", yazar="Ayşe Yılmaz", adres="https://example.com/hesap")
        p = DA.disa_aktar(self.yol, "python", **ayar)
        j = DA.disa_aktar(self.yol, "javascript", **ayar)
        d = DA.disa_aktar(self.yol, "dart", yayina_hazir=True, **ayar)
        for klasor in (p, j, d):
            self.assertTrue(os.path.isfile(os.path.join(klasor, "CHANGELOG.md")))
            with open(os.path.join(klasor, "LICENSE"), encoding="utf-8") as f:
                self.assertIn("MIT License", f.read())
        with open(os.path.join(p, "pyproject.toml"), encoding="utf-8") as f:
            toml = f.read()
        self.assertIn('license = {text = "MIT"}', toml)
        self.assertIn('Homepage = "https://example.com/hesap"', toml)
        with open(os.path.join(j, "package.json"), encoding="utf-8") as f:
            paket = json.load(f)
        self.assertEqual((paket["license"], paket["author"], paket["homepage"]),
                         ("MIT", "Ayşe Yılmaz", "https://example.com/hesap"))
        self.assertIn("LICENSE", paket["files"])
        with open(os.path.join(d, "pubspec.yaml"), encoding="utf-8") as f:
            pubspec = f.read()
        self.assertIn("homepage: https://example.com/hesap", pubspec)
        self.assertNotIn("publish_to", pubspec)            # --paketle: yayına hazır
        with open(os.path.join(DA.disa_aktar(self.yol, "dart"), "pubspec.yaml"), encoding="utf-8") as f:
            self.assertIn("publish_to: none", f.read())   # yanlışlıkla yayımlanmasın
        with self.assertRaises(DA.DisaAktarHatasi):
            DA.disa_aktar(self.yol, "python", lisans="GPL")


class Python(Ortak):
    def test_paket(self):
        klasor = DA.disa_aktar(self.yol, "python")
        self.assertTrue(os.path.isfile(os.path.join(klasor, "pyproject.toml")))
        betik = os.path.join(self.dizin, "dene.py")
        with open(betik, "w", encoding="utf-8") as f:
            f.write(PY_DENEME)
        kod, out, err = _calistir([sys.executable, "-I", "-X", "utf8", betik, klasor], self.dizin)
        self.assertEqual(kod, 0, err)
        self.assertEqual(self.satirlar(out), BEKLENEN)

    def test_kopru_ve_kullan(self):
        with open(os.path.join(self.dizin, "yardimci.tyd"), "w", encoding="utf-8") as f:
            f.write("komut iki_katı(x):\n    ver x * 2\n")
        with open(self.yol, "w", encoding="utf-8") as f:
            f.write('kullan python "math"\nkullan "yardimci.tyd"\n\n'
                    'komut daire_alanı(yarıçap: sayı):\n'
                    '    ver yuvarla(math.pi * yarıçap * yarıçap, 2)\n\n'
                    'komut dört_katı(x):\n    ver yardimci.iki_katı(yardimci.iki_katı(x))\n')
        klasor = DA.disa_aktar(self.yol, "python")
        kod, out, err = _calistir([sys.executable, "-I", "-X", "utf8", "-c",
                                   "import sys; sys.path.insert(0, sys.argv[1]); import hesap; "
                                   "print(hesap.daire_alani(2), hesap.dört_katı(3))", klasor], self.dizin)
        self.assertEqual(kod, 0, err)
        self.assertEqual(out.strip(), "12.57 12")

    def test_bagimlilik(self):
        with open(self.yol, "w", encoding="utf-8") as f:
            f.write('kullan python "sklearn.linear_model" olarak lm\nkomut a():\n    ver 1\n')
        klasor = DA.disa_aktar(self.yol, "python")
        with open(os.path.join(klasor, "pyproject.toml"), encoding="utf-8") as f:
            toml = f.read()
        if hasattr(sys, "stdlib_module_names"):
            self.assertIn('dependencies = ["scikit-learn"]', toml)


@unittest.skipUnless(sdk_bul("node"), "Node.js kurulu değil")
class JavaScript(Ortak):
    def test_paket(self):
        klasor = DA.disa_aktar(self.yol, "javascript")
        with open(os.path.join(klasor, "package.json"), encoding="utf-8") as f:
            paket = json.load(f)
        self.assertEqual(paket["name"], "hesap")
        self.assertEqual(paket["type"], "module")
        with open(os.path.join(klasor, "index.d.ts"), encoding="utf-8") as f:
            dts = f.read()
        self.assertIn("export function harf_notu(puan: number, sınır?: number): any;", dts)
        betik = os.path.join(self.dizin, "dene.mjs")
        with open(betik, "w", encoding="utf-8") as f:
            f.write(JS_DENEME)
        kod, out, err = _calistir([sdk_bul("node"), betik], self.dizin)
        self.assertEqual(kod, 0, err)
        self.assertEqual(self.satirlar(out), BEKLENEN)


    def test_kitapligin_ustundeki_blokta_hata(self):
        """Alınan kitaplığın en üstündeki eğer'in içinde çıkan hata da o dosyanın satırını gösterir."""
        os.makedirs(os.path.join(self.dizin, "alt"))
        for ad, kod in (("alt/ek.tyd", "-- ek\na = 0\neğer a = 0:\n    b = 10 / a\n"),
                        ("ana.tyd", 'kullan "alt/ek.tyd" olarak ek\n\nkomut f():\n    ver 1\n')):
            with open(os.path.join(self.dizin, ad), "w", encoding="utf-8") as f:
                f.write(kod)
        DA.disa_aktar(os.path.join(self.dizin, "ana.tyd"), "javascript")
        betik = os.path.join(self.dizin, "dene.mjs")
        with open(betik, "w", encoding="utf-8") as f:
            f.write('import("./ana_npm/index.js").catch((e) => '
                    "console.log(e.stack.match(/(\\w+\\.tyd):(\\d+)/g)[0]));\n")
        _kod, out, err = _calistir([sdk_bul("node"), "--enable-source-maps", betik], self.dizin)
        self.assertEqual(self.satirlar(out), ["ek.tyd:4"], err)

    def test_hata_tyd_satirini_gosterir(self):
        """index.js.map: hata, üretilen JavaScript'in değil TYD dosyasının satırını gösterir."""
        for ad, kod in (("ek.tyd", "-- not\nkomut böl(a, b):\n    c = a\n    ver c / b\n"),
                        ("ana.tyd", 'kullan "ek.tyd" olarak ek\n\ntür Kutu:\n    n: sayı = 1\n    komut aç(x):\n'
                                    "        ver bu.n / x\n\nkomut dene_beni(b):\n    eğer b = 0:\n"
                                    "        ver 10 / b\n    ver ek.böl(1, 0)\n\nkomut kutu_dene():\n"
                                    "    k = Kutu()\n    ver k.aç(0)\n")):
            with open(os.path.join(self.dizin, ad), "w", encoding="utf-8") as f:
                f.write(kod)
        klasor = DA.disa_aktar(os.path.join(self.dizin, "ana.tyd"), "javascript")
        with open(os.path.join(klasor, "index.js.map"), encoding="utf-8") as f:
            harita = json.load(f)
        self.assertEqual([harita["version"], sorted(harita["sources"])], [3, ["ana.tyd", "ek.tyd"]])
        with open(os.path.join(klasor, "package.json"), encoding="utf-8") as f:
            self.assertIn("index.js.map", json.load(f)["files"])
        betik = os.path.join(self.dizin, "dene.mjs")
        with open(betik, "w", encoding="utf-8") as f:
            f.write('import * as h from "./ana_npm/index.js";\n'
                    "for (const is of [() => h.dene_beni(0), () => h.dene_beni(1), () => h.kutu_dene()]) {\n"
                    "  try { is(); } catch (e) { console.log(e.stack.match(/(\\w+\\.tyd):(\\d+)/g).join(' ')); }\n}\n")
        kod, out, err = _calistir([sdk_bul("node"), "--enable-source-maps", betik], self.dizin)
        self.assertEqual(kod, 0, err)
        self.assertEqual(self.satirlar(out), ["ana.tyd:10", "ek.tyd:4 ana.tyd:11", "ana.tyd:6 ana.tyd:15"])


@unittest.skipUnless(sdk_bul("dart") and sablon_dizini(), "Dart kurulu değil")
class Dart(Ortak):
    def test_paket(self):
        DA.disa_aktar(self.yol, "dart")
        proje = os.path.join(self.dizin, "dene")
        os.makedirs(os.path.join(proje, "bin"))
        with open(os.path.join(proje, "pubspec.yaml"), "w", encoding="utf-8") as f:
            f.write("name: dene\nenvironment:\n  sdk: ^3.0.0\n"
                    "dependencies:\n  hesap:\n    path: ../hesap_dart\n")
        with open(os.path.join(proje, "bin", "dene.dart"), "w", encoding="utf-8") as f:
            f.write(DART_DENEME)
        dart = sdk_bul("dart")
        kod, out, err = _calistir([dart, "pub", "get", "--offline"], proje)
        self.assertEqual(kod, 0, out + err)
        kod, out, err = _calistir([dart, "run", "bin/dene.dart"], proje)
        self.assertEqual(kod, 0, out + err)
        self.assertEqual(self.satirlar(out), BEKLENEN)


if __name__ == "__main__":
    unittest.main()
