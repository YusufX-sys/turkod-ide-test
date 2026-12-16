"""TYD'nin yeni dil özellikleri: yazı içinde değer ("Merhaba {ad}"), sözlük, kendi türler
(tür Ad: ... bu.alan) ve hata yakalama (dene / olmazsa, hata_ver).

Aynı program her hedefte aynı çıktıyı vermeli: Python burada; Dart (yorumlayıcı ve EXE),
JavaScript ve GDScript kendi testlerinde aynı ÖRNEK ve BEKLENEN ile denenir."""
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
from turkod_ide.tyd.ara_temsil import ara_temsil  # noqa: E402
from turkod_ide.tyd.dart_uretici import darta  # noqa: E402
from turkod_ide.tyd.js_uretici import JsUretici  # noqa: E402
from turkod_ide.tyd_exe import sdk_bul  # noqa: E402
from turkod_ide.tyd.cozumleyici import cozumle  # noqa: E402
from turkod_ide.tyd.denetci import denetle  # noqa: E402

ORNEK = '''tür Öğrenci:
    ad: yazı
    puan: sayı = 0

    komut geçti_mi():
        ver bu.puan >= 50

    komut puan_ekle(kaç: sayı):
        bu.puan = bu.puan + kaç

ece = Öğrenci("Ece", 90)
ali = Öğrenci(ad: "Ali")
ali.puan_ekle(40)
yazdır ece.geçti_mi(), ali.puan
yazdır ece
yazdır "Merhaba {ece.ad}, {ece.puan + 5} puanın var {{süslü}}"
puanlar = sözlük("Ece": 90, "Ali": 75)
puanlar.koy("Can", 60)
yazdır puanlar.al("Ece"), puanlar.al("Zeynep", 0), uzunluk(puanlar)
eğer puanlar.içerir("Ali"):
    puanlar.çıkar("Ali")
puanlar içindeki her ad için:
    yazdır "{ad}: {puanlar.al(ad)}"
yazdır puanlar, puanlar.anahtarlar(), puanlar.değerler()
dene:
    yazdır puanlar.al("Zeynep")
olmazsa:
    yazdır "Olmadı: {hata}"
komut böl(a, b):
    eğer b = 0:
        hata_ver("Sıfıra bölünemez, başka bir sayı seç.")
    ver a / b
dene:
    yazdır böl(10, 4)
    yazdır böl(1, 0)
olmazsa:
    yazdır hata
yazdır liste(ece, Öğrenci("Ece", 90)), ece = Öğrenci("Ece", 90)
'''
BEKLENEN = [
    "doğru 40",
    'Öğrenci(ad: "Ece", puan: 90)',
    "Merhaba Ece, 95 puanın var {süslü}",
    "90 0 3",
    "Ece: 90",
    "Can: 60",
    'sözlük("Ece": 90, "Can": 60) liste("Ece", "Can") liste(90, 60)',
    'Olmadı: Sözlükte "Zeynep" yok.',
    "2.5",
    "Sıfıra bölünemez, başka bir sayı seç.",
    'liste(Öğrenci(ad: "Ece", puan: 90), Öğrenci(ad: "Ece", puan: 90)) doğru',
]


def teshisler(kod):
    agac, t = cozumle(kod)
    _b, t2 = denetle(agac)
    return [x.ileti for x in t + t2]


def python_calistir(kod, klasor):
    py, hata = dil_bul("a.tyd").hazirla(kod, klasor, klasor)
    assert hata is None, hata
    with open(os.path.join(klasor, "_program.py"), "w", encoding="utf-8") as f:
        f.write("import _tyd_calisma\n" + py)
    r = subprocess.run([sys.executable, "-X", "utf8", "_program.py"], cwd=klasor,
                       capture_output=True, encoding="utf-8", timeout=60)
    return r.stdout.splitlines(), r.stderr


NODE = shutil.which("node")
IR_CALISTIR = """import 'dart:convert';
import 'dart:io';
import 'yorumlayici.dart';

void main(List<String> a) {
  final ir = jsonDecode(File(a[0]).readAsStringSync()) as Map;
  Yorumlayici(ir['program'] as List, cikti: (s) => print(s)).calistir(ir['govde'] as List);
}
"""


def _calistir(komut, cwd):
    r = subprocess.run(komut, cwd=cwd, capture_output=True, encoding="utf-8", timeout=300)
    return r.returncode, r.stdout.splitlines(), r.stderr


def _yaz(klasor, ad, metin):
    with open(os.path.join(klasor, ad), "w", encoding="utf-8") as f:
        f.write(metin)


class Klasorlu(unittest.TestCase):
    def setUp(self):
        self.klasor = tempfile.mkdtemp(prefix="tyd_dil_")

    def tearDown(self):
        shutil.rmtree(self.klasor, ignore_errors=True)


class Cozumleme(unittest.TestCase):
    def test_ornek_hatasiz(self):
        self.assertEqual(teshisler(ORNEK), [])

    def test_bicimli_yazi(self):
        agac, t = cozumle('yazdır "a {x + 1} b"\n')
        d = agac.deyimler[0].degerler[0]
        self.assertEqual(d.tur, "Bicimli")
        self.assertEqual([p if isinstance(p, str) else p.tur for p in d.parcalar], ["a ", "Ikili", " b"])
        agac, t = cozumle('yazdır "yalnızca {{ süslü }}"\n')
        self.assertEqual(agac.deyimler[0].degerler[0].deger, "yalnızca { süslü }")

    def test_duz_yazi_degismez(self):
        agac, _t = cozumle('yazdır "süslü yok"\n')
        self.assertEqual(agac.deyimler[0].degerler[0].tur, "Yazi")

    def test_baglama_bagli_sozcukler(self):
        # tür, dene ve bu başka yerde sıradan addır: eski programlar bozulmaz
        self.assertEqual(teshisler('tür = "kedi"\ndene = 1\nbu = 2\nyazdır tür, dene, bu\n'), [])


class Denetim(unittest.TestCase):
    def test_yanlislar(self):
        kod = '''tür Kedi:
    ad: yazı
    yaş: sayı = 1
    komut miyav():
        ver "miyav"
k = Kedi("Tekir", "üç")
k.yass = 2
k.miyav = 3
yazdır k.adı
yazdır "{kk}"
x = sözlük(liste(1): 2)
olmazsa:
    yazdır 1
'''
        t = " | ".join(teshisler(kod))
        for parca in ('"yaş" özelliği sayı ister', 'Kedi türünde "yass"', '"miyav" bir yöntem',
                      'Kedi türünde "adı"', '"kk" adında', 'Sözlüğün anahtarı',
                      '"olmazsa" yalnızca bir "dene"'):
            self.assertIn(parca, t)

    def test_yazida_kapanmayan_suslu(self):
        self.assertIn("kapanmamış", " ".join(teshisler('yazdır "{a"\n')))

    def test_dene_olmazsasiz(self):
        self.assertIn("olmazsa", " ".join(teshisler("dene:\n    yazdır 1\n")))

    def test_oyunda_dene_var(self):
        # Oyunda da dene / olmazsa kullanılır (Godot'ta deneme: test_oyun_dene.py).
        t = teshisler("kullan oyun\ndene:\n    yazdır 1\nolmazsa:\n    yazdır hata\n")
        self.assertEqual(t, [])

    def test_tur_girdisi(self):
        kod = ('tür Nokta:\n    x: sayı\n    y: sayı = 0\n'
               'komut göster(n: Nokta):\n    yazdır n.x\ngöster(Nokta(1))\nNokta()\n')
        t = teshisler(kod)
        self.assertEqual(len(t), 1, t)
        self.assertIn('"Nokta"', t[0])


class PythondaCalisma(Klasorlu):
    def test_ornek(self):
        out, err = python_calistir(ORNEK, self.klasor)
        self.assertEqual(out, BEKLENEN, err)

    def test_yakalanmayan_hata_ver(self):
        out, err = python_calistir('hata_ver("Dur burada")\nyazdır "olmaz"\n', self.klasor)
        self.assertEqual(out, [])
        self.assertIn("Dur burada", err)

    def test_dene_icinde_dongu_ve_ver(self):
        kod = '''komut bul(l):
    için_değil = 0
    l içindeki her x için:
        dene:
            eğer x = 3:
                ver "üç bulundu"
            eğer x = 1:
                sonraki
            hata_ver("x: {x}")
        olmazsa:
            yazdır hata
    ver "yok"
yazdır bul(liste(1, 2, 3, 4))
'''
        out, err = python_calistir(kod, self.klasor)
        self.assertEqual(out, ["x: 2", "üç bulundu"], err)

    def test_suslu_icinde_tirnak(self):
        kod = ('p = sözlük("Ece": 90)\nyazdır "Ece: {p.al("Ece")}, Ali: {p.al("Ali", "yok")}"\n'
               'yazdır "a {{b}} \\"c\\" {uzunluk("dört")}"\n')
        out, err = python_calistir(kod, self.klasor)
        self.assertEqual(out, ["Ece: 90, Ali: yok", 'a {b} "c" 4'], err)

    def test_komutta_program_degeri_ve_dene(self):
        # Komutun ilk deyimi eğer/dene olunca da program değeri değişebilmeli (eskiden
        # "global" satırı sözdizimi hatası veriyordu).
        kod = '''sayaç = 0
son = ""
komut artır(n):
    eğer n > 0:
        sayaç = sayaç + n
    l = liste(1, 2)
    l içindeki her son için:
        sayaç = sayaç + son
komut dene_bak():
    dene:
        hata_ver("içeride")
    olmazsa:
        ver "komutta: {hata}"
artır(5)
yazdır sayaç, son
yazdır dene_bak()
dene:
    hata_ver("dışarıda")
olmazsa:
    eğer hata = "dışarıda":
        yazdır "yakalandı: {hata}"
'''
        out, err = python_calistir(kod, self.klasor)
        self.assertEqual(out, ["8 2", "komutta: içeride", "yakalandı: dışarıda"], err)

    def test_tur_komutuna_adli_girdi_ve_bagli_komut(self):
        kod = '''tür Kutu:
    en: sayı
    komut alan(çarpan: sayı = 1):
        ver bu.en * bu.en * çarpan
k = Kutu(3)
f = k.alan
yazdır k.alan(çarpan: 2), f()
'''
        self.assertEqual(teshisler(kod), [])
        out, err = python_calistir(kod, self.klasor)
        self.assertEqual(out, ["18 9"], err)

    def test_kitapliktan_tur(self):
        with open(os.path.join(self.klasor, "okul.tyd"), "w", encoding="utf-8") as f:
            f.write('tür Öğrenci:\n    ad: yazı\n    puan: sayı = 0\n\n'
                    '    komut geçti_mi():\n        ver bu.puan >= 50\n')
        out, err = python_calistir('kullan "okul.tyd"\ne = okul.Öğrenci("Ece", 90)\n'
                                   'yazdır e.geçti_mi(), e\n', self.klasor)
        self.assertEqual(out, ['doğru Öğrenci(ad: "Ece", puan: 90)'], err)


@unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
class DartHedefleri(Klasorlu):
    def setUp(self):
        super().setUp()
        for ad in ("yorumlayici.dart", "c_kopru.dart", "hazir_kitapliklar.dart"):
            shutil.copy2(os.path.join(KOK, "tyd_oynatici", "lib", ad), self.klasor)
        self.agac, self.bilgi, t = _cozumle_denetle(ORNEK, self.klasor)
        self.assertEqual([x.ileti for x in t], [])

    def test_exe(self):
        _yaz(self.klasor, "main.dart", darta(self.agac, self.bilgi))
        kod, out, err = _calistir([sdk_bul("dart"), "run", "main.dart"], self.klasor)
        self.assertEqual(out, BEKLENEN, err)

    def test_oynatici(self):
        import json
        _yaz(self.klasor, "program.tydj", json.dumps(ara_temsil(self.agac, self.bilgi, ""),
                                                    ensure_ascii=False))
        _yaz(self.klasor, "ir.dart", IR_CALISTIR)
        kod, out, err = _calistir([sdk_bul("dart"), "run", "ir.dart", "program.tydj"], self.klasor)
        self.assertEqual(out, BEKLENEN, err)


@unittest.skipUnless(NODE, "Node.js yok")
class JavaScript(Klasorlu):
    def test_ornek(self):
        agac, bilgi, t = _cozumle_denetle(ORNEK, self.klasor)
        self.assertEqual([x.ileti for x in t], [])
        _yaz(self.klasor, "program.mjs", JsUretici(agac, bilgi).uret([]))
        shutil.copy2(os.path.join(KOK, "turkod_ide", "tyd", "kitaplik", "tyd_calisma.js"), self.klasor)
        kod, out, err = _calistir([NODE, "program.mjs"], self.klasor)
        self.assertEqual(out, BEKLENEN, err)


if __name__ == "__main__":
    unittest.main()
