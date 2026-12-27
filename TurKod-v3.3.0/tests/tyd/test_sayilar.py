"""Sayılar her hedefte aynıdır ve çocuğun beklediği gibi davranır.

* 0.1 + 0.2 = 0.3 doğrudur: bilgisayarın ondalık sayılarda bıraktığı çok küçük artık (12. basamaktan
  sonrası) karşılaştırmada fark sayılmaz; 0.3 - 0.1 - 0.2 tam 0 olur.
* Tam sayılar ne kadar büyürse büyüsün tam kalır (Python, önizleme, EXE, npm). Godot'ta büyük sayı
  yoktur: oyun yanlış sayı göstermek yerine satırını söyleyip durur.
* Büyümesi hiç durmayan sayı programı dondurmaz: 30 bin basamakta Türkçe bir ileti çıkar."""
import json
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide import platform_katmani  # noqa: E402
from turkod_ide.diller.tyd_dili import _cozumle_denetle  # noqa: E402
from turkod_ide.tyd import calisma  # noqa: E402
from turkod_ide.tyd.ara_temsil import ara_temsil  # noqa: E402
from turkod_ide.tyd.dart_uretici import darta  # noqa: E402
from turkod_ide.tyd.js_uretici import JsUretici  # noqa: E402
from turkod_ide.tyd.kitaplik import standart  # noqa: E402
from turkod_ide.tyd_exe import sdk_bul  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_dil_veri_hata import IR_CALISTIR, NODE, _calistir, _yaz, python_calistir, teshisler  # noqa: E402
from test_oyun_dene import _godot_calistir  # noqa: E402

# (program satırı, beklenen çıktı): bütün hedeflerde, oyunda da
ONDALIK = [
    # karşılaştırma
    ("yazdır 0.1 + 0.2 = 0.3, 0.1 + 0.2 <> 0.3, 0.1 + 0.2 > 0.3, 0.1 + 0.2 < 0.3", "doğru yanlış yanlış yanlış"),
    ("yazdır 0.1 + 0.2 <= 0.3, 0.1 + 0.2 >= 0.3, 0.3 >= 0.1 + 0.2, 1.1 * 3 = 3.3", "doğru doğru doğru doğru"),
    ("yazdır 0.3 - 0.1 - 0.2 = 0, 0.3 - 0.1 - 0.2, 0.000001 = 0, 0.000001 > 0", "doğru 0 yanlış doğru"),
    ("yazdır 0.1 = 0.1000001, 0.1 < 0.1000001, 1 = 1.00000001, 0.00001 = 0.000011", "yanlış doğru yanlış yanlış"),
    ("yazdır 1000000000001 = 1000000000002, 9007199254740991 = 9007199254740990", "yanlış yanlış"),
    ("yazdır 1000000000000.5 = 1000000000001, 123456.789 = 123456.788", "yanlış yanlış"),
    ("yazdır 3 = 3.0, 0 = 0.0, doğru = 1, \"0.3\" = 0.3, 2.5 > 2, 2 < 2.5", "doğru doğru yanlış yanlış doğru doğru"),
    ("yazdır 0.1 + 0.2 - 0.3, 100.3 - 100 - 0.3, 0.1 * 3 - 0.3, -0.3 + 0.1 + 0.2", "0 0 0 0"),
    ("yazdır 1.0001 - 1, 0.0000003 - 0.0000001", "0.0001 2e-07"),
    # yazılış: 0.30000000000000004 görünmez
    ("yazdır 0.1 + 0.2, 1.1 * 1.1, 0.3 / 0.1, 0.7 + 0.1, \"toplam: \" + (0.1 + 0.2), yazıya(0.1 + 0.2)",
     "0.3 1.21 3 0.8 toplam: 0.3 0.3"),
    ("yazdır 1 - 0.9, 4.35 * 100, 1.005 * 1000, 999999999999.9, 1234567890123.5", "0.1 435 1005 1e+12 1.23456789012e+12"),
    ("yazdır 0.3 % 0.1, 1 % 0.1, 0.7 % 0.2, 5.5 % 2, -5.5 % 2, 5.5 % -2, 0.5 % 2", "0 0 0.1 1.5 0.5 -0.5 0.5"),
    # liste
    ("l = liste(0.1, 0.1 + 0.2, 5)", ""),
    ("yazdır l.içerir(0.3), l.sıra(0.3), l = liste(0.1, 0.3, 5), l, l.sıra(0.30001)",
     "doğru 2 doğru liste(0.1, 0.3, 5) 0"),
    ("l.çıkar(0.3)", ""),
    ("yazdır l, liste(liste(0.1 + 0.2), 1) = liste(liste(0.3), 1), liste(0.1) = liste(0.2)", "liste(0.1, 5) doğru yanlış"),
    ("yazdır en_büyük(0.1 + 0.2, 0.3, 0.2), en_küçük(liste(0.3, 0.1 + 0.2)), toplam(liste(0.1, 0.2, -0.3))", "0.3 0.3 0"),
    ("m = liste(0.5, 0.1 + 0.2, 2, 0.3, -1)", ""),
    ("m.sırala()", ""),
    ("yazdır m, toplam(liste(0.1, 0.2)) = 0.3", "liste(-1, 0.3, 0.3, 0.5, 2) doğru"),
    ("komut üç_ondalık_mı(x):\n    ver x = 0.3", ""),
    ("yazdır liste(0.1, 0.1 + 0.2).bul(üç_ondalık_mı), liste(0.3, 0.1 + 0.2, 1).süz(üç_ondalık_mı)", "0.3 liste(0.3, 0.3)"),
    # sözlük anahtarı
    ("s = sözlük(0.3: \"a\", 2: \"b\")", ""),
    ("yazdır s.al(0.1 + 0.2), s.içerir(0.1 + 0.2), s.al(2.0), s.al(0.2 * 10), s.al(0.30001, \"yok\")", "a doğru b b yok"),
    ("s.koy(0.1 + 0.2, \"c\")", ""),
    ("yazdır s, s = sözlük(0.1 + 0.2: \"c\", 2: \"b\"), uzunluk(s)", 'sözlük(0.3: "c", 2: "b") doğru 2'),
    # döngü: 0.1'er sayınca tam 10 kez döner, tam değerde durur
    ("x = 0\nn = 0\nx < 1 iken:\n    x = x + 0.1\n    n = n + 1\nyazdır n, x", "10 1"),
    ("y = 0\ny <> 1 iken:\n    y = y + 0.1\nyazdır y", "1"),
    ("z = 1\nn = 0\nz > 0 iken:\n    z = z - 0.1\n    n = n + 1\nyazdır n, z", "10 0"),
    ("eğer 0.1 + 0.7 = 0.8:\n    yazdır \"eşit\"\ndeğilse:\n    yazdır \"değil\"", "eşit"),
    # sıra, adet, yuvarlama: 3.0000000000000004 üçtür
    ("k = liste(\"a\", \"b\", \"c\", \"d\", \"e\", \"f\", \"g\", \"h\")", ""),
    ("yazdır k.öğe(0.1 * 30), k.öğe((0.1 + 0.7) * 10), k.parça(0.1 * 30, (0.1 + 0.7) * 10)",
     'c h liste("c", "d", "e", "f", "g", "h")'),
    ("n = 0\n(0.1 + 0.7) * 10 kez tekrarla:\n    n = n + 1\nyazdır n, \"ab\".tekrar((0.1 + 0.7) * 10)", "8 abababababababab"),
    ("yazdır matematik.aşağı_yuvarla((0.1 + 0.7) * 10), matematik.yukarı_yuvarla(1.1 * 10), matematik.aşağı_yuvarla(2.999)",
     "8 11 2"),
    # uzun sayıda yuvarlamak sayıyı bozmaz
    ("x = 58554078808.5 - 0.5", ""),
    ("yazdır yuvarla(x, 4) - x, yuvarla(x + 0.25, 4) - x, yuvarla(1000000000000001.0), yuvarla(1234567890123456.0 / 2 + 0.5)",
     "0 0.25 1000000000000001 617283945061729"),
    ("yazdır yuvarla(3000000000000000.5 - 0.5), yuvarla(300000000000.5) - 300000000000, yuvarla(1234567890123.457, 3) = 1234567890123.457",
     "3000000000000000 1 doğru"),
    ("yazdır yuvarla(1234567890123.457, 3) - 1234567890123, yuvarla(2.675, 2), yuvarla(1.005, 2), yuvarla(-2.5), yuvarla(1000.5)",
     "0.45703125 2.68 1.01 -3 1001"),
    ("yazdır aralık(0, 1, adım: 0.25), aralık(1, 0.1 * 30), uzunluk(aralık(0, 1, adım: 0.1))",
     "liste(0, 0.25, 0.5, 0.75, 1) liste(1, 2, 3) 11"),
    ("tür Nokta:\n    x: sayı", ""),
    ("yazdır Nokta(0.1 + 0.2) = Nokta(0.3)", "doğru"),
]
# 2 üzeri 53'ten büyük ama oyunun da tam tuttuğu (64 bit) sayılar
ORTA = [
    ("yazdır 9007199254740991 + 2, 9007199254740993 - 1, 3000000001 * 3000000001",
     f"{2**53 + 1} {2**53} {3000000001**2}"),
    ("yazdır 10468761923156701 - 7079151609646949.0, 9007199254740993 - 1.0, 9007199254740995 + -3.0, 1.0 - 9007199254740993",
     f"3389610313509752 {2**53} {2**53} {-2**53}"),
    ("yazdır 9007199254740993 = 9007199254740992, 9007199254740993 > 9007199254740992, 9007199254740993 % 10",
     "yanlış doğru 3"),
    ("yazdır 9007199254740994 / 2, 9007199254740993 * 3 / 3, 123456789012345678 % 1000, -123456789012345678 % 1000",
     f"{(2**53 + 2) // 2} {2**53 + 1} 678 322"),
    ("yazdır matematik.üs(3, 35), matematik.üs(-3, 35), matematik.üs(10, 15), matematik.üs(7, 0), matematik.üs(2, 53)",
     f"{3**35} {-3**35} {10**15} 1 {2**53}"),
    ("yazdır 4503599627370496.0 * 4, 9007199254740991.0 + 9.0, 0.5 * 4 * 4503599627370496", f"{2**54} {2**53 + 8} {2**53}"),
    ("yazdır toplam(liste(9007199254740991, 1, 1)), -9007199254740993, mutlak(-9007199254740993)",
     f"{2**53 + 1} {-2**53 - 1} {2**53 + 1}"),
    ("yazdır sayıya(\"9007199254740993\") + 1, yazıya(9007199254740993), \"no: \" + 9007199254740993",
     f"{2**53 + 2} {2**53 + 1} no: {2**53 + 1}"),
    ("b = liste(9007199254740993, 5, 9007199254740992, 0.5)", ""),
    ("b.sırala()", ""),
    ("yazdır b, b.sıra(9007199254740993), en_büyük(b)", f"liste(0.5, 5, {2**53}, {2**53 + 1}) 4 {2**53 + 1}"),
    ("yazdır matematik.aşağı_yuvarla(9007199254740993), yuvarla(9007199254740993), matematik.aşağı_yuvarla(9007199254740993 / 2)",
     f"{2**53 + 1} {2**53 + 1} {2**52}"),
    ("d = sözlük(9007199254740993: \"tek\", 9007199254740992: \"çift\")", ""),
    ("yazdır d.al(9007199254740993), d.al(9007199254740991 + 1), uzunluk(d)", "tek çift 2"),
    ("yazdır 9007199254740993 + 0.5 > 5, 9007199254740993 * 0.5, 1.5 * 9007199254740993", "doğru 4503599627370496 1.35107988821e+16"),
]
# Yalnızca büyük tam sayısı olan hedeflerde (oyunda satırını söyleyip durur)
_FAKT = math.factorial(30)
BUYUK = [
    ("f = 1\naralık(1, 30) içindeki her i için:\n    f = f * i\nyazdır f", str(_FAKT)),
    ("yazdır f / 1000000, f % 1000007, f % -1000007, -f % 1000007, f - 1 + 1 = f, f + 1 > f, f <= f",
     f"{_FAKT // 10**6} {_FAKT % 1000007} {_FAKT % -1000007} {-_FAKT % 1000007} doğru doğru doğru"),
    ("yazdır matematik.üs(2, 100), matematik.üs(-7, 41), matematik.üs(10, 20) / 3, matematik.üs(10, 20) / matematik.üs(10, 18)",
     f"{2**100} {(-7)**41} {'%.12g' % (10**20 / 3)} 100"),
    ("yazdır matematik.aşağı_yuvarla(matematik.üs(10, 20) / 3), matematik.yukarı_yuvarla(matematik.üs(10, 20) / 3)",
     f"{10**20 // 3} {10**20 // 3 + 1}"),
    ("yazdır matematik.üs(10, 400) / matematik.üs(10, 399), matematik.üs(10, 400) / (matematik.üs(10, 399) * 3)", "10 3.33333333333"),
    ("yazdır f + 0.5, f * 0.5, f * 1.0 = f, f = f * 1.0, f > 1.5, 0.5 < f, f = \"a\"",
     f"{'%.12g' % (_FAKT + 0.5)} {'%.12g' % (_FAKT * 0.5)} doğru doğru doğru doğru yanlış"),
    ("yazdır 123456789012345678901234567890, -123456789012345678901234567890 + 1",
     "123456789012345678901234567890 -123456789012345678901234567889"),
    ("yazdır sayıya(\"123456789012345678901\") + 1, yazıya(f).böl(\"\").parça(1, 2), uzunluk(yazıya(f))",
     f"123456789012345678902 liste(\"2\", \"6\") {len(str(_FAKT))}"),
    ("g = liste(f, 3, f - 1, 0.5, -f)", ""),
    ("g.sırala()", ""),
    ("yazdır g.sıra(f), g.sıra(f - 1), g.içerir(f + 1), en_büyük(g) = f, en_küçük(g) = -f, toplam(liste(f, 1, -f))",
     "5 4 yanlış doğru doğru 1"),
    ("d = sözlük(f: \"büyük\")", ""),
    ("yazdır d.al(f + 1 - 1), d.içerir(f + 1), d", f"büyük yanlış sözlük({_FAKT}: \"büyük\")"),
    ("yazdır matematik.karekök(matematik.üs(10, 40)), mutlak(-f) = f, yuvarla(f) = f, f - f, f - (f - 5)", "1e+20 doğru doğru 0 5"),
    ("yazdır yuvarla(123456789012345678901, -3), yuvarla(-123456789012345678901, -3)", "123456789012345679000 -123456789012345679000"),
    ("yazdır aralık(f, f + 2) = liste(f, f + 1, f + 2), \"{f}\" = yazıya(f)", "doğru doğru"),
    ("a = 0\nb = 1\n200 kez tekrarla:\n    c = a + b\n    a = b\n    b = c\nyazdır a", None),
]
_a, _b = 0, 1
for _ in range(200):
    _a, _b = _b, _a + _b
BUYUK[-1] = (BUYUK[-1][0], str(_a))

COK_BUYUDU = "Sayı çok büyüdü: 30 bin basamaktan uzun sayılarla hesap yapamam."
HATALAR = [
    ("x = 7\n500 kez tekrarla:\n    x = x * x", COK_BUYUDU),
    ("x = matematik.üs(10, 1000000000)", COK_BUYUDU),
    ("x = matematik.üs(9, matematik.üs(9, 30))", COK_BUYUDU),
    ("x = matematik.üs(2, 99999)\nx = x + x", COK_BUYUDU),
    ("x = matematik.üs(10, 400) * 0.5", "Sayı çok büyük; hesaplanamadı."),
    ("x = matematik.üs(10, 400) / 3", "Sayı çok büyük; hesaplanamadı."),
    ("x = matematik.karekök(matematik.üs(10, 400))", "Sayı çok büyük; hesaplanamadı."),
    ("x = matematik.üs(10, 20) / 0", "Sıfıra bölünemez."),
    ("x = matematik.üs(10, 20) + liste(yok).ilk()", "sayı ile yok arasında toplama yapamam."),
    ("x = liste(1).öğe(matematik.üs(10, 20))", "Listede 100000000000000000000. öğe yok, listede 1 öğe var."),
    ("x = 1 / (0.3 - 0.1 - 0.2)", "Sıfıra bölünemez."),
]
SIGMADI = "Bu hesabın sonucu oyunda tutulamayacak kadar büyük; oyunda tam sayılar en çok 9223372036854775807 olabilir."


def program(parcalar):
    return "kullan matematik\n" + "".join(k + "\n" for k, _b in parcalar)


def beklenen(parcalar):
    return [b for _k, b in parcalar if b]


def hatali(parcalar):
    return "kullan matematik\nx = 0\n" + "".join(
        "dene:\n" + "".join(f"    {s}\n" for s in k.split("\n")) + "    yazdır \"olmadı\"\nolmazsa:\n    yazdır hata\n"
        for k, _h in parcalar)


HEPSI = program(ONDALIK + ORTA + BUYUK) + hatali(HATALAR).replace("kullan matematik\n", "")
HEPSI_BEKLENEN = beklenen(ONDALIK + ORTA + BUYUK) + [h for _k, h in HATALAR]


class Klasorlu(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.klasor = tempfile.mkdtemp(prefix="tyd_sayi_")

    def tearDown(self):
        shutil.rmtree(self.klasor, ignore_errors=True)

    def coz(self, kod):
        agac, bilgi, t = _cozumle_denetle(kod, self.klasor)
        self.assertEqual([x.metin() for x in t if x.onem == "hata"], [])
        return agac, bilgi


class Python(Klasorlu):
    def test_hepsi(self):
        out, err = python_calistir(HEPSI, self.klasor)
        self.assertEqual(out, HEPSI_BEKLENEN, err)

    def test_yakinlik(self):
        esit = calisma._tyd_esit
        for a, b in ((0.1 + 0.2, 0.3), (sum([0.1] * 1000), 100), (1e-20, 1e-20 * (1 + 1e-15)), (float("inf"), float("inf"))):
            self.assertTrue(esit(a, b) and esit(b, a), (a, b))
            self.assertFalse(calisma._tyd_kars("<", a, b) or calisma._tyd_kars(">", b, a), (a, b))
        for a, b in ((1e-6, 0), (9.1e-31, 0), (1.6e-19, 9.1e-31), (10 ** 400, 1.5), (float("inf"), 1.0),
                     (float("nan"), float("nan")), (10 ** 15 + 1.0, 10 ** 15), (2 ** 53 + 1, 2.0 ** 53)):
            self.assertFalse(esit(a, b) or esit(b, a), (a, b))
        self.assertTrue(calisma._tyd_kars(">", 9.1e-31, 0))

    def test_listede_arama(self):
        """Hızlı arama da = karşılaştırmasıyla aynı yeri bulur; listede her tür olabilir."""
        degerler = [0, 1, 0.0, True, False, None, "0.3", 0.3, 0.1 + 0.2, 3, 3.0, -0.3, 1e-13, 1e10, 1e10 + 0.0005, 2 ** 53,
                    2 ** 70, 10 ** 400, float("inf"), float("nan"), [0.3], {"a": 1}, 1 / 3, 0.3333333333333]
        r = random.Random(5)
        for _ in range(3000):
            liste = [r.choice(degerler) for _ in range(r.randint(0, 6))]
            x = r.choice(degerler)
            self.assertEqual(calisma._liste_yeri(liste, x),
                             next((i for i, y in enumerate(liste) if calisma._tyd_esit(y, x)), -1), (liste, x))

    def test_test_blogu(self):
        """doğrula da aynı eşitliği kullanır."""
        from turkod_ide.tyd.uretici import pythona
        agac, bilgi = self.coz('test "kuruş":\n    doğrula 0.1 + 0.2 = 0.3\n    doğrula 0.1 + 0.2 <= 0.3\n'
                               "    doğrula liste(0.1 + 0.2) = liste(0.3)\n")
        genel = {}
        exec(pythona(agac, bilgi), genel)
        genel["_tyd_test_1"]()

    def test_kaydet_yukle(self):
        kod = ('kullan dosya\nkullan veritabanı\nd = liste(123456789012345678901234567890, 0.1 + 0.2, sözlük(12345678901234567890: 1))\n'
               'dosya.kaydet("a.json", d)\nyazdır dosya.yükle("a.json") = d, dosya.yükle("a.json")\n'
               'v = veritabanı.aç("a.db")\nv.kaydet("x", d)\nyazdır v.al("x") = d\n'
               'v.çalıştır("CREATE TABLE t (n INTEGER)")\nv.çalıştır("INSERT INTO t VALUES (?)", 9007199254740993)\n'
               'yazdır v.ilk("SELECT n FROM t").n + 1\n'
               'dene:\n    v.çalıştır("INSERT INTO t VALUES (?)", 123456789012345678901)\nolmazsa:\n    yazdır hata\nv.kapat()\n')
        bekle = ["doğru liste(123456789012345678901234567890, 0.3, sözlük(12345678901234567890: 1))", "doğru",
                 "9007199254740994", "Bu sayı veritabanı için çok büyük; yazı olarak sakla: yazıya(sayı)."]
        out, err = python_calistir(kod, self.klasor)
        self.assertEqual(out, bekle, err)
        dart = sdk_bul("dart")
        if dart:
            for ad in ("yorumlayici.dart", "c_kopru.dart", "hazir_kitapliklar.dart"):
                shutil.copy2(os.path.join(KOK, "tyd_oynatici", "lib", ad), self.klasor)
            for d in ("a.json", "a.db"):
                os.remove(os.path.join(self.klasor, d))
            _yaz(self.klasor, "main.dart", darta(*self.coz(kod)))
            _kod, out, err = _calistir([dart, "run", "main.dart"], self.klasor)
            self.assertEqual(out, bekle, err)
            with open(os.path.join(self.klasor, "a.json"), encoding="utf-8") as f:
                self.assertEqual(json.load(f)[0], 123456789012345678901234567890)

    def test_pencereye_giden_buyuk_sayi(self):
        self.assertEqual(calisma._json_deger(5), 5)
        self.assertEqual(calisma._json_deger(2 ** 60), str(2 ** 60))
        self.assertEqual(calisma._tyd_bag(2 ** 60, str(2 ** 60 + 1)), 2 ** 60 + 1)
        # boyut gibi ayarlar sayı bekler; etiket yazıdır ve tam görünür
        ayar = calisma._json_ayarlar({"boyut": 2 ** 60, "genişlik": 10 ** 400, "köşe": 5, "etiket": 2 ** 60})
        self.assertEqual(ayar, {"boyut": 2.0 ** 60, "genişlik": 1e300, "köşe": 5, "etiket": str(2 ** 60)})
        self.assertIs(type(ayar["boyut"]), float)
        # yazıya çevrilen değerin türü de gider: "boyut" sayı ister; burada liste var
        self.assertEqual(calisma._json_ayarlar({"başlık": 2 ** 60, "boyut": [2]}),
                         {"başlık": str(2 ** 60), "boyut": "liste(2)", "boyut#tür": "liste"})

    def test_us_kitapligi_tek_basina(self):
        self.assertEqual(standart.matematik.üs(3, 100), 3 ** 100)
        self.assertEqual(standart.matematik.aşağı_yuvarla(2 ** 70), 2 ** 70)


def rastgele_program(tohum):
    """Her işlemi her büyüklükten sayılarla yapan program (hedefler birbiriyle karşılaştırılır)."""
    r = random.Random(tohum)
    sayilar = []
    for bit in (3, 20, 40, 52, 53, 54, 62, 63, 64, 70, 130, 300, 1100):
        sayilar += [str(r.getrandbits(bit)), "-" + str(r.getrandbits(bit) + 1)]
    sayilar += ["0.1", "0.25", "-3.7", "4503599627370496.0", "9007199254740991", "9007199254740992",
                "9007199254740993", "9223372036854775807", "9223372036854775808", "1", "0"]
    satirlar = [f"l = liste({', '.join(sayilar)})", "l içindeki her a için:", "    l içindeki her b için:"]
    for op in ("+", "-", "*", "/", "%", "<", "<=", "="):
        satirlar += ["        dene:", f"            yazdır a {op} b", "        olmazsa:", "            yazdır hata"]
    return "\n".join(satirlar) + "\n"


@unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
class DartHedefleri(Klasorlu):
    def setUp(self):
        super().setUp()
        for ad in ("yorumlayici.dart", "c_kopru.dart", "hazir_kitapliklar.dart"):
            shutil.copy2(os.path.join(KOK, "tyd_oynatici", "lib", ad), self.klasor)

    def exe(self, kod):
        _yaz(self.klasor, "main.dart", darta(*self.coz(kod)))
        return _calistir([sdk_bul("dart"), "run", "main.dart"], self.klasor)[1:]

    def onizleme(self, kod):
        _yaz(self.klasor, "program.tydj", json.dumps(ara_temsil(*self.coz(kod), ""), ensure_ascii=False))
        _yaz(self.klasor, "ir.dart", IR_CALISTIR)
        return _calistir([sdk_bul("dart"), "run", "ir.dart", "program.tydj"], self.klasor)[1:]

    def test_exe(self):
        out, err = self.exe(HEPSI)
        self.assertEqual(out, HEPSI_BEKLENEN, err)

    def test_onizleme(self):
        out, err = self.onizleme(HEPSI)
        self.assertEqual(out, HEPSI_BEKLENEN, err)

    def test_rastgele(self):
        kod = rastgele_program(1)
        bekle, _ = python_calistir(kod, self.klasor)
        out, err = self.exe(kod)
        self.assertEqual(out, bekle, err)

    @unittest.skipUnless(NODE, "Node.js yok")
    def test_web(self):
        """Web sayfası: aynı yorumlayıcı JavaScript'e derlenmiş (orada int 2 üzeri 53'e kadar tamdır)."""
        program_ = HEPSI + rastgele_program(2)
        ir = json.dumps(ara_temsil(*self.coz(program_), ""), ensure_ascii=False)
        _yaz(self.klasor, "web.dart", "import 'dart:convert';\nimport 'yorumlayici.dart';\n"
             f"const p = r'''{ir}''';\nvoid main() {{\n  final ir = jsonDecode(p) as Map;\n"
             "  Yorumlayici(ir['program'] as List, cikti: print).calistir(ir['govde'] as List);\n}\n")
        k, _o, err = _calistir([sdk_bul("dart"), "compile", "js", "-O2", "web.dart", "-o", "web.js"], self.klasor)
        self.assertEqual(k, 0, err or _o)
        _yaz(self.klasor, "calistir.js", "globalThis.self = globalThis;\nrequire('./web.js');\n")
        _kod, out, err = _calistir([NODE, "calistir.js"], self.klasor)
        bekle, _ = python_calistir(program_, self.klasor)
        self.assertEqual(out, bekle, err)


@unittest.skipUnless(NODE, "Node.js yok")
class JavaScript(Klasorlu):
    def js(self, kod, disariya=()):
        _yaz(self.klasor, "program.mjs", JsUretici(*self.coz(kod)).uret(disariya))
        shutil.copy2(os.path.join(KOK, "turkod_ide", "tyd", "kitaplik", "tyd_calisma.js"), self.klasor)
        return _calistir([NODE, "program.mjs"], self.klasor)[1:]

    def test_hepsi(self):
        out, err = self.js(HEPSI)
        self.assertEqual(out, HEPSI_BEKLENEN, err)

    def test_rastgele(self):
        kod = rastgele_program(1)
        bekle, _ = python_calistir(kod, self.klasor)
        out, err = self.js(kod)
        self.assertEqual(out, bekle, err)

    def test_disaridan(self):
        """Paketi kullanan kod BigInt verebilir; büyük sonuç BigInt olarak döner."""
        self.js("komut kare(x: sayı):\n    ver x * x\n", [("kare", ["kare"])])
        _yaz(self.klasor, "a.mjs", 'import {kare} from "./program.mjs";\n'
             "console.log(kare(3), kare(5n), kare(12345678901n), kare(12345678901));\n")
        _k, out, err = _calistir([NODE, "a.mjs"], self.klasor)
        self.assertEqual(out, [f"9 25 {12345678901 ** 2}n {12345678901 ** 2}n"], err)

    def test_json(self):
        """internet.veri_al / gönder: JSON'daki büyük tam sayı bozulmaz."""
        _yaz(self.klasor, "a.mjs", 'import * as T from "./tyd_calisma.js";\n'
             "const s = '{\"a\": 12345678901234567890, \"b\": \"12345678901234567890\", \"c\": [1, 2.5, 1e3]}';\n"
             "const v = T.tydDen(T.jsonOku(s));\nT.yazdir([v]);\nconsole.log(T.jsonMetni(T.jsonE(v, false)));\n")
        self.js("x = 1\n")
        _k, out, err = _calistir([NODE, "a.mjs"], self.klasor)
        self.assertEqual(out, ['kayıt(a: 12345678901234567890, b: "12345678901234567890", c: liste(1, 2.5, 1000))',
                               '{"a": 12345678901234567890, "b": "12345678901234567890", "c": [1, 2.5, 1000]}'], err)


@unittest.skipUnless(platform_katmani.godot_bul(), "Godot 4 bulunamadı")
class Godot(Klasorlu):
    def test_ayni(self):
        parcalar = ONDALIK + ORTA
        r, satirlar = _godot_calistir(self, "kullan oyun\n" + program(parcalar) + "oyun.bitir()\n")
        self.assertEqual(satirlar, beklenen(parcalar), r.stderr[-2000:])

    def test_sigmayan_sayi_soylenir(self):
        """Oyunda büyük tam sayı yoktur: yanlış sayı yerine satırıyla ileti."""
        parcalar = [(f"x = {i}", SIGMADI) for i in (
            "9223372036854775807 + 1", "-9223372036854775807 - 5", "3037000500 * 3037000500", "matematik.üs(2, 63)",
            "matematik.üs(10, 400)", "toplam(liste(9223372036854775807, 1))", "4611686018427387904 * 4",
            "sayıya(\"9223372036854775808\")")]
        r, satirlar = _godot_calistir(self, "kullan oyun\n" + hatali(parcalar) + "yazdır 9223372036854775806 + 1, "
                                      "-9223372036854775807, 3037000499 * 3037000499\noyun.bitir()\n")
        self.assertEqual(satirlar, [h for _k, h in parcalar] + [
            f"9223372036854775807 -9223372036854775807 {3037000499 ** 2}"], r.stderr[-2000:])
        r, satirlar = _godot_calistir(self, "kullan oyun\nf = 1\naralık(1, 30) içindeki her i için:\n    f = f * i\nyazdır f\n")
        self.assertEqual(satirlar, [])
        self.assertIn(f"Hata (4. satır): {SIGMADI}", r.stderr)

    def test_kaydet_yukle(self):
        kod = ('kullan oyun\nkullan dosya\nd = liste(9007199254740993, 0.1 + 0.2, sözlük(9007199254740993: 1))\n'
               'dosya.kaydet("sayi_deneme.json", d)\nyazdır dosya.yükle("sayi_deneme.json") = d, dosya.yükle("sayi_deneme.json")\n'
               'dosya.sil("sayi_deneme.json")\noyun.bitir()\n')
        r, satirlar = _godot_calistir(self, kod)
        self.assertEqual(satirlar, ["doğru liste(9007199254740993, 0.3, sözlük(9007199254740993: 1))"], r.stderr[-2000:])


@unittest.skipUnless(shutil.which("node"), "Node.js yok")
class Kopruler(Klasorlu):
    """npm paketine ve WebAssembly'ye büyük tam sayı yuvarlanmadan gider, yuvarlanmadan döner."""

    def test_npm(self):
        paket = os.path.join(self.klasor, "node_modules", "sayi_paketi")
        os.makedirs(paket)
        with open(os.path.join(paket, "index.js"), "w", encoding="utf-8") as f:
            f.write("exports.ayni = (x) => x; exports.tur = (x) => typeof x; exports.dev = () => 2n ** 70n; exports.on = () => 10n;")
        kanal = calisma._JSKanal("sayi_paketi", self.klasor)
        try:
            p = kanal.kok
            for v in (5, -7, 0.5, 9007199254740991, 9007199254740993, -(2 ** 80), [1, 2 ** 70, "a"]):
                self.assertEqual(p.ayni(v), v)
            self.assertEqual([p.tur(5), p.tur(2 ** 60), p.dev(), p.on()], ["number", "bigint", 2 ** 70, 10])
        finally:
            kanal.surec.kill()
            kanal.surec.wait()
            kanal.surec.stdin.close()
            kanal.surec.stdout.close()

    def test_webassembly(self):
        from turkod_ide.tyd_web import _WASM_JS
        ayni = [0, 97, 115, 109, 1, 0, 0, 0, 1, 6, 1, 96, 1, 126, 1, 126, 3, 2, 1, 0, 7, 5, 1, 1, 102, 0, 0,
                10, 6, 1, 4, 0, 32, 0, 11]                 # f(x: i64): i64 = x
        betik = os.path.join(self.klasor, "dene.js")
        with open(betik, "w", encoding="utf-8") as f:
            f.write("globalThis.window = globalThis;\nglobalThis.fetch = async () => ({ arrayBuffer: async () => "
                    f"new Uint8Array({ayni}).buffer }});\n{_WASM_JS}\n"
                    'window.__tydWasm("", { f: [["int64"], "int64"] }, {}).then((n) => {\n'
                    "  for (const x of [5, -7, 9007199254740993n, -9223372036854775807n]) { const r = n.f(x); console.log(typeof r, String(r)); }\n"
                    "  for (const x of [2n ** 64n, 0.5]) try { n.f(x); console.log('olmadı'); } catch (e) { console.log(e.message); }\n});\n")
        r = subprocess.run(["node", betik], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.stdout.splitlines(), [
            "number 5", "number -7", "bigint 9007199254740993", "bigint -9223372036854775807",
            '"f" komutuna verilen sayı C için çok büyük: 18446744073709551616.',
            '"f" komutuna tam sayı verilmeli; burada 0.5 var.'], r.stderr[-2000:])


class YazarkenSoyle(unittest.TestCase):
    def test_oyunda_sigmayan_sayi(self):
        """Oyuna sığmayan sayı çalıştırmadan önce söylenir; başka programda sorun değildir."""
        self.assertEqual(teshisler("x = 9223372036854775808\nyazdır x\n"), [])
        self.assertEqual(teshisler("kullan oyun\nx = 9223372036854775807\nyazdır x\n"), [])
        kodlar = [t.kod for t in _cozumle_denetle("kullan oyun\nx = 9223372036854775808\nyazdır x\n", None)[2]
                  if t.onem == "hata"]
        self.assertEqual(kodlar, ["TYD0528"])


if __name__ == "__main__":
    unittest.main()
