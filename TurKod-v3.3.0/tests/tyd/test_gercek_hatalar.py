"""Yayımlanmış programdaki iki hata:

1. dosya.kaydet / veritabanı.kaydet sözlüğü "{'Ece': 90}" yazısı olarak saklıyordu. Artık sözlük
   {"(sözlük)": {...}} işaretiyle saklanır ve yükle / al onu yine sözlük olarak verir; kendi
   türünden nesne alanlarıyla saklanır, kayıt olarak (noktayla okunur) geri gelir. İşaretsiz JSON
   nesneleri (internet.veri_al, veritabanı satırı) eskisi gibi kayıttır. Python ve Dart aynı
   dosya içeriğini yazar, aynı değeri okur.
2. Python hedefinde olmazsa'daki "hata" bazı yanlışlarda İngilizceydi. Artık Dart, JS (ve
   Godot) ile aynı Türkçe metindir.
"""
import json
import os
import shutil
import sqlite3
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.diller.tyd_dili import _cozumle_denetle  # noqa: E402
from turkod_ide.tyd.ara_temsil import ara_temsil  # noqa: E402
from turkod_ide.tyd.dart_uretici import darta  # noqa: E402
from turkod_ide.tyd.js_uretici import JsUretici  # noqa: E402
from turkod_ide.tyd.kitaplik import standart  # noqa: E402
from turkod_ide.tyd_exe import sdk_bul  # noqa: E402
from tests.tyd.test_dil_veri_hata import (  # noqa: E402
    IR_CALISTIR, NODE, Klasorlu, _calistir, _yaz, python_calistir, teshisler)

KAYDET = '''kullan dosya
kullan veritabanı

tür Öğrenci:
    ad: yazı
    puan: sayı = 0

dosya.kaydet("k.json", sözlük("Ece": 90, "Ali": 75))
p = dosya.yükle("k.json")
yazdır p, p.al("Ece")
p.koy("Can", 60)
yazdır uzunluk(p)
dosya.kaydet("l.json", liste(sözlük("a": 1), sözlük(1: "bir", "iki": 2.5), sözlük(), "ş"))
yazdır dosya.yükle("l.json")
dosya.kaydet("t.json", Öğrenci("Ece", 90))
o = dosya.yükle("t.json")
yazdır o.ad, o.puan
vt = veritabanı.aç("v.db")
vt.kaydet("s", sözlük("Ece": 90, "iç": sözlük(2: liste(1, 2))))
yazdır vt.al("s")
vt.kaydet("t", liste(Öğrenci("Ali", 70)))
yazdır vt.al("t")
vt.kapat()
'''
KAYDET_BEKLENEN = [
    'sözlük("Ece": 90, "Ali": 75) 90',
    "3",
    'liste(sözlük("a": 1), sözlük(1: "bir", "iki": 2.5), sözlük(), "ş")',
    "Ece 90",
    'sözlük("Ece": 90, "iç": sözlük(2: liste(1, 2)))',
    'liste(kayıt(ad: "Ali", puan: 70))',
]
DOSYALAR = {
    "k.json": '{\n  "(sözlük)": {\n    "Ece": 90,\n    "Ali": 75\n  }\n}',
    "t.json": '{\n  "ad": "Ece",\n  "puan": 90\n}',
}
VT_DEGERLERI = [
    ("s", '{"(sözlük)":{"Ece":90,"iç":{"(sözlük)":[[2,[1,2]]]}}}'),
    ("t", '[{"ad":"Ali","puan":70}]'),
]

HATALAR = '''komut kendisi(x):
    ver x

l = liste(3, "a", 1)
dene:
    yazdır toplam(liste(1, "a"))
olmazsa:
    yazdır hata
dene:
    l.sırala()
olmazsa:
    yazdır hata
dene:
    yazdır uzunluk(5)
olmazsa:
    yazdır hata
dene:
    l.sırala(göre: kendisi)
olmazsa:
    yazdır hata
'''
HATALAR_BEKLENEN = [
    '"toplam" bir sayı bekliyor; burada yazı var.',
    "Liste sıralanamıyor: sayı ile yazı karşılaştırılamaz.",
    "sayı türünün uzunluğu olmaz.",
    "Liste sıralanamıyor: sayı ile yazı karşılaştırılamaz.",
]


def _dosyalar(klasor):
    sonuc = {}
    for ad in ("k.json", "l.json", "t.json"):
        with open(os.path.join(klasor, ad), encoding="utf-8", newline="") as f:
            sonuc[ad] = f.read().replace("\r\n", "\n")
    b = sqlite3.connect(os.path.join(klasor, "v.db"))
    try:
        sonuc["v.db"] = b.execute("SELECT ad, deger FROM _tyd_degerler ORDER BY ad").fetchall()
    finally:
        b.close()
    return sonuc


def _dart_hazirla(klasor):
    for ad in ("yorumlayici.dart", "c_kopru.dart", "hazir_kitapliklar.dart"):
        shutil.copy2(os.path.join(KOK, "tyd_oynatici", "lib", ad), klasor)


class Denetim(unittest.TestCase):
    def test_ornekler_hatasiz(self):
        self.assertEqual(teshisler(KAYDET), [])
        self.assertEqual(teshisler(HATALAR), [])


class Kitaplik(unittest.TestCase):
    """standart.py'nin JSON çevirisi (Python): sözlük işaretli, kayıt ve tür işaretsiz."""

    def test_gidip_gelme(self):
        for deger in ({"Ece": 90}, {1: "bir", 2.5: "iki", "a": [1, {}]}, [{"x": {"y": 1}}], {}):
            self.assertEqual(standart._tyd_den(json.loads(json.dumps(standart._json_e(deger)))),
                             deger)

    def test_isaretsiz_nesne_kayit(self):
        k = standart._tyd_den({"sıcaklık": 12, "şehir": "Van"})
        self.assertIsInstance(k, standart.Kayit)
        self.assertEqual(k.sıcaklık, 12)
        # internet.gönder ve SQL değeri: sözlük düz JSON nesnesi.
        self.assertEqual(standart._json_e({"a": 1, 2: "b"}, False), {"a": 1, "2": "b"})
        self.assertEqual(standart._sql_degeri({"a": 1}), '{"a":1}')
        self.assertEqual(standart._sql_degeri(k), '{"sıcaklık":12,"şehir":"Van"}')


class Kaydet(Klasorlu):
    def test_python(self):
        out, err = python_calistir(KAYDET, self.klasor)
        self.assertEqual(out, KAYDET_BEKLENEN, err)
        d = _dosyalar(self.klasor)
        for ad, metin in DOSYALAR.items():
            self.assertEqual(d[ad], metin)
        self.assertEqual(d["v.db"], VT_DEGERLERI)

    @unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
    def test_dart_ayni_icerik(self):
        out, err = python_calistir(KAYDET, self.klasor)
        self.assertEqual(out, KAYDET_BEKLENEN, err)
        python_dosyalari = _dosyalar(self.klasor)
        dart_klasor = os.path.join(self.klasor, "dart")
        os.mkdir(dart_klasor)
        _dart_hazirla(dart_klasor)
        agac, bilgi, _t = _cozumle_denetle(KAYDET, dart_klasor)
        _yaz(dart_klasor, "main.dart", darta(agac, bilgi, sonda_bekle=False))
        kod, out, err = _calistir([sdk_bul("dart"), "run", "main.dart"], dart_klasor)
        self.assertEqual(out, KAYDET_BEKLENEN, err)
        self.assertEqual(_dosyalar(dart_klasor), python_dosyalari)
        # Dart'ın yazdığını Python, Python'un yazdığını Dart aynı değerle okur.
        oku = ('kullan dosya\nkullan veritabanı\nyazdır dosya.yükle("k.json")\n'
               'yazdır dosya.yükle("l.json")\nvt = veritabanı.aç("v.db")\nyazdır vt.al("s")\n')
        beklenen = ['sözlük("Ece": 90, "Ali": 75)', KAYDET_BEKLENEN[2], KAYDET_BEKLENEN[4]]
        out, err = python_calistir(oku, dart_klasor)
        self.assertEqual(out, beklenen, err)
        _yaz(self.klasor, "program.tydj", json.dumps(
            ara_temsil(*_cozumle_denetle(oku, self.klasor)[:2], "", hedef="oynatıcı"),
            ensure_ascii=False))
        _dart_hazirla(self.klasor)
        _yaz(self.klasor, "ir.dart", IR_CALISTIR.replace(
            "import 'yorumlayici.dart';",
            "import 'yorumlayici.dart';\nimport 'hazir_kitapliklar.dart';").replace(
            "  final ir =", "  tydHazirKitapliklariKur();\n  final ir ="))
        kod, out, err = _calistir([sdk_bul("dart"), "run", "ir.dart", "program.tydj"], self.klasor)
        self.assertEqual(out, beklenen, err)


class TurkceHata(Klasorlu):
    def test_python(self):
        out, err = python_calistir(HATALAR, self.klasor)
        self.assertEqual(out, HATALAR_BEKLENEN, err)

    @unittest.skipUnless(NODE, "Node.js yok")
    def test_javascript(self):
        agac, bilgi, _t = _cozumle_denetle(HATALAR, self.klasor)
        _yaz(self.klasor, "program.mjs", JsUretici(agac, bilgi).uret([]))
        shutil.copy2(os.path.join(KOK, "turkod_ide", "tyd", "kitaplik", "tyd_calisma.js"), self.klasor)
        kod, out, err = _calistir([NODE, "program.mjs"], self.klasor)
        self.assertEqual(out, HATALAR_BEKLENEN, err)

    @unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
    def test_dart_ir(self):
        _dart_hazirla(self.klasor)
        agac, bilgi, _t = _cozumle_denetle(HATALAR, self.klasor)
        _yaz(self.klasor, "program.tydj", json.dumps(ara_temsil(agac, bilgi, ""), ensure_ascii=False))
        _yaz(self.klasor, "ir.dart", IR_CALISTIR)
        kod, out, err = _calistir([sdk_bul("dart"), "run", "ir.dart", "program.tydj"], self.klasor)
        self.assertEqual(out, HATALAR_BEKLENEN, err)


class PythonIletileri(unittest.TestCase):
    """Python'un İngilizce iletileri Dart'taki Türkçe metinlere çevrilir."""

    @classmethod
    def setUpClass(cls):
        from turkod_ide.tyd import calisma
        cls.c = calisma

    def metin(self, islev):
        try:
            islev()
        except Exception as e:  # noqa: BLE001
            return self.c._tyd_hata_metni(e)
        self.fail("hata bekleniyordu")

    def test_islemler(self):
        m = self.metin
        self.assertEqual(m(lambda: 1 - "a"), "sayı ile yazı arasında çıkarma yapamam.")
        self.assertEqual(m(lambda: 1 + [1]), "sayı ile liste arasında toplama yapamam.")
        self.assertEqual(m(lambda: [1] + 1), "liste ile sayı arasında toplama yapamam.")
        self.assertEqual(m(lambda: 1 < "a"), "sayı ile yazı karşılaştırılamaz.")
        self.assertEqual(m(lambda: -"a"), "yazı eksi yapılamaz.")
        self.assertEqual(m(lambda: 1 / 0), "Sıfıra bölünemez.")
        self.assertEqual(m(lambda: len(5)), "sayı türünün uzunluğu olmaz.")
        self.assertEqual(m(lambda: [x for x in 5]), "Bir sayı içinde gezilemez; liste ya da yazı olmalı.")
        bes = 5
        self.assertEqual(m(lambda: bes()), "Bu bir komut değil; çağrılamaz.")
        self.assertEqual(m(lambda: {}["Ece"]), 'Sözlükte "Ece" yok.')
        self.assertEqual(m(lambda: int("x")), '"x" bir sayıya çevrilemiyor.')

    def test_yerlesikler(self):
        m, c = self.metin, self.c
        self.assertEqual(m(lambda: c._tyd_en_büyük([3, "a"])), "yazı ile sayı karşılaştırılamaz.")
        self.assertEqual(m(lambda: c._tyd_en_küçük([])), "Boş listede en büyük/en küçük yok.")
        self.assertEqual(m(lambda: c._tyd_toplam(5)), "toplam bir liste bekliyor.")
        self.assertEqual(m(lambda: c._tyd_gez(True)),
                         "Bir doğru/yanlış içinde gezilemez; liste ya da yazı olmalı.")
        self.assertEqual(c._tyd_en_büyük(5), 5)

    def test_komut_girdileri(self):
        def ekle(a, b=1):
            return a + b
        self.assertEqual(self.metin(lambda: ekle(1, 2, 3)), '"ekle" 1 ile 2 arası girdi alıyor, burada 3 verildi.')
        self.assertEqual(self.metin(lambda: ekle()), '"ekle" için "a" girdisi verilmedi.')

    def test_turkce_ve_taninmayan(self):
        self.assertEqual(self.metin(lambda: self.c._tyd_hata_ver("Olmadı!")), "Olmadı!")
        self.assertEqual(self.metin(lambda: [].pop()), "Beklenmedik bir sorun: pop from empty list")

    def test_sirala_karisik_degil(self):
        l = [3, 1, 2.5]
        self.c._liste_sirala(l)()
        self.assertEqual(l, [1, 2.5, 3])
        l = [{"b": 1}, {"a": 2}]                 # Python karşılaştıramaz: Dart gibi yazıyla
        self.c._liste_sirala(l)()
        self.assertEqual(l, [{"a": 2}, {"b": 1}])
        l = ["b", "a", "c"]
        self.c._liste_sirala(l)(göre=lambda x: -ord(x))
        self.assertEqual(l, ["c", "b", "a"])


if __name__ == "__main__":
    unittest.main()
