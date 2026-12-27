"""Kapsamlı denemede (2026-12-23) bulunan hataların kalıcı testleri.

Aynı program altı yolda (Çalıştır'daki Python, EXE'nin Dart'ı, önizleme/web'in yorumlayıcısı,
npm'in JavaScript'i, oyunun Godot'u) aynı çıktıyı vermeli. Buradaki her satır bir zamanlar
hedeflerden birinde yanlıştı: listede gezerken ekleme (Python'da sonsuz döngü), 8 / 2'nin sıra
olarak kullanılması, Türk alfabesine göre sıralama, tarihleri karşılaştırma, 😀 harfi,
taşan tam sayılar, ortak varsayılan liste ..."""
import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide import platform_katmani  # noqa: E402
from turkod_ide.diller.tyd_dili import _cozumle_denetle  # noqa: E402
from turkod_ide.tyd import calisma  # noqa: E402
from turkod_ide.tyd.ara_temsil import ara_temsil  # noqa: E402
from turkod_ide.tyd.birlestir import birlestir  # noqa: E402
from turkod_ide.tyd.dart_uretici import darta  # noqa: E402
from turkod_ide.tyd.js_uretici import JsUretici  # noqa: E402
from turkod_ide.tyd.ogretici_python import python_karsiligi  # noqa: E402
from turkod_ide.tyd.uretici import pythona  # noqa: E402
from turkod_ide.tyd_exe import sdk_bul  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_dil_veri_hata import IR_CALISTIR, NODE, _calistir, _yaz, python_calistir, teshisler  # noqa: E402
from test_oyun_dene import _godot_calistir  # noqa: E402

ORNEK = r'''
-- listede gezerken değiştirme
l = liste(1, 2, 3)
l içindeki her e için:
    l.ekle(e * 10)
yazdır l
l = liste(1, 2, 3, 4)
l içindeki her e için:
    eğer e <> 3:
        l.çıkar(e)
yazdır l

-- bölmenin tam çıkan sonucu sıra ve adet olur
komut ikili_ara(l, x):
    bas = 1
    son = uzunluk(l)
    bas <= son iken:
        orta = (bas + son - (bas + son) % 2) / 2
        eğer l.öğe(orta) = x:
            ver orta
        değilse eğer l.öğe(orta) < x:
            bas = orta + 1
        değilse:
            son = orta - 1
    ver 0
yazdır ikili_ara(liste(10, 20, 30, 40, 50), 40)
l = liste("a", "b", "c")
l.koy(6 / 2, "ç")
yazdır l.öğe(0.5 * 4), l, "abcdef".parça(4 / 2, 3.0), "ab".tekrar(4 / 2)

-- her çağrının kendi varsayılan listesi
komut topla(x, l = liste()):
    l.ekle(x)
    ver l
komut say(l = liste(1)):
    l içindeki her e için:
        l.ekle(e)
    ver uzunluk(l)
yazdır topla(1), topla(2), topla(3, liste(9)), say(), say()

-- Türk alfabesi
s = liste("zar", "çilek", "Ceviz", "ıhlamur", "incir", "şeker", "süt", "ördek", "ot", "Ağa", "agu", "10", "a")
s.sırala()
yazdır s
yazdır "ç" < "d", "ı" < "i", "Z" < "a", en_büyük("ş", "t", "ö"), en_küçük(liste("ü", "ğ", "h"))
komut kendisi(x):
    ver x
s = liste("ü", "u", "ğ", "g")
s.sırala(göre: kendisi)
yazdır s

-- karışık türlü listeler
s = aralık(1, 3)
s.ekle("x")
s.ekle_başa(yok)
komut uzunluğu(x):
    ver uzunluk("" + x)
s.sırala(göre: uzunluğu)
h = "abc".harfler()
h.ekle(5)
b = "a b".böl(" ")
b.koy(1, liste())
yazdır s, h, b, "abc".böl("")

-- sayılar
yazdır yuvarla(2.5), yuvarla(-2.5), yuvarla(2.675, 2), yuvarla(1.005, 2), yuvarla(1234.5, -2), yuvarla(-0.4)
yazdır aralık(0, 1, adım: 0.25), aralık(1, 0, adım: -0.5), aralık(0, 0.3, adım: 0.1), aralık(2, 1, adım: 0.5)
yazdır 1.1 * 100, 1000000 * 1000000000, 7 % -3, -7 % 3, 0.00001, rastgele(3, 3), rastgele(2, 1) < 3
yazdır doğru = 1, yanlış = 0, doğru = doğru
büyük = 3037000500
yazdır büyük * büyük * 1000.5

-- yazılar
yazdır uzunluk("😀a"), "😀🐱a".parça(2, 3), "😀".harfler(), "a$1".değiştir("$1", "$$&")
"🐱b" içindeki her h için:
    yazdır h

-- alanın adı Python'un / JavaScript'in sözcüğü olabilir
tür Class:
    self: sayı
    init: sayı = 2
yazdır Class(self: 4)

-- iletiler
komut dene_et(n, x):
    dene:
        eğer n = 1:
            eğer x:
                yazdır "olmaz"
        eğer n = 2:
            yazdır x ve doğru
        eğer n = 3:
            yazdır mutlak(x)
        eğer n = 4:
            yazdır yuvarla(x)
        eğer n = 5:
            yazdır toplam(x)
        eğer n = 6:
            yazdır değil x
        eğer n = 7:
            yazdır x < doğru
    olmazsa:
        yazdır hata
aralık(1, 7) içindeki her n için:
    dene_et(n, "yazı")
dene_et(1, 3)
-- büyük sayıda yuvarlama
yazdır yuvarla(1234567890123.4), yuvarla(1234567890123.7), yuvarla(2.675, 2), yuvarla(0.0000001, 3)
-- içeride de doğru ile 1 ayrıdır
karışık = liste(1, doğru, 0)
yazdır karışık.içerir(yanlış), karışık.sıra(doğru), liste(doğru) = liste(1), sözlük("a": 1) = sözlük("a": doğru)
-- iç içe listeler ve mantık değerleri her yerde aynı sırada
çiftler = liste(liste(10, "Ali"), liste(9, "Ece"), liste(9, "Çınar"))
çiftler.sırala()
yazdır çiftler
mantıklar = liste(doğru, yanlış, doğru)
mantıklar.sırala()
yazdır mantıklar
-- yazıyla hesap, komutla koşul olmaz
komut dene_hesap(x, y):
    dene:
        ver x * y
    olmazsa:
        ver hata
yazdır dene_hesap("ab", 2), dene_hesap(3, doğru)
komut dene_koşul(k):
    dene:
        eğer k:
            ver "oldu"
        ver "olmadı"
    olmazsa:
        ver hata
yazdır dene_koşul(dene_hesap), dene_koşul(1 < 2)
-- olmazsa'nın hata'sı yalnızca kendi bloğunda
hata = "benim"
dene:
    hata_ver("dış")
olmazsa:
    dene:
        hata_ver("iç")
    olmazsa:
        yazdır hata
    yazdır hata
yazdır hata
-- varsayılan programın değerini kullanır, aynı adlı girdiyi değil
en = 3
komut alan(en, boy = en):
    ver en * boy
yazdır alan(4), alan(4, 5)
-- Python'un sözcükleri ad olabilir
tür Kutucuk:
    as: yazı
    komut in():
        bu.as = bu.as + "!"
        ver bu.as
kk = Kutucuk("ev")
yazdır kk.in(), kk
-- soldan sağa
sayaç = 0
komut arttır():
    sayaç = sayaç + 1
    ver sayaç
yazdır sayaç, arttır(), sayaç
-- derin çağrı, ondalık toplam, sayı biçimi, büyük sayı
komut aşağı(n):
    eğer n = 0:
        ver 0
    ver 1 + aşağı(n - 1)
yazdır aşağı(1000), toplam(liste(0.1, 0.2, 0.3)) = 0.6, 100000000000000000000 > 5
dene:
    yazdır sayıya("0x10")
olmazsa:
    yazdır hata
yazdır "a😀b".böl(""), "abc".değiştir("", "-"), "a😀b".parça(2, 3)
'''
BEKLENEN = [
    "liste(1, 2, 3, 10, 20, 30)", "liste(3)", "4",
    'b liste("a", "b", "ç") bc abab',
    "liste(1) liste(2) liste(9, 3) 2 2",
    'liste("10", "a", "agu", "Ağa", "Ceviz", "çilek", "ıhlamur", "incir", "ot", "ördek", "süt", "şeker", "zar")',
    "doğru doğru yanlış t ğ",
    'liste("g", "ğ", "u", "ü")',
    'liste(1, 2, 3, "x", yok) liste("a", "b", "c", 5) liste(liste(), "b") liste("a", "b", "c")',
    "3 -3 2.68 1.01 1200 0",
    "liste(0, 0.25, 0.5, 0.75, 1) liste(1, 0.5, 0) liste(0, 0.1, 0.2, 0.3) liste()",
    "110 1000000000000000 -2 2 1e-05 3 doğru",
    "yanlış yanlış doğru",
    "9.22798372302e+21",
    '2 🐱a liste("😀") a$$&',
    "🐱", "b",
    "Class(self: 4, init: 2)",
    "Koşul doğru ya da yanlış olmalı; burada yazı var.",
    "Koşul doğru ya da yanlış olmalı; burada yazı var.",
    '"mutlak" bir sayı bekliyor; burada yazı var.',
    '"yuvarla" bir sayı bekliyor; burada yazı var.',
    "toplam bir liste bekliyor.",
    "değil yalnızca doğru/yanlış ile kullanılır.",
    "yazı ile doğru/yanlış karşılaştırılamaz.",
    "Koşul doğru ya da yanlış olmalı; burada sayı var.",
    '1234567890123 1234567890124 2.68 0',
    'yanlış 2 yanlış yanlış',
    'liste(liste(9, "Çınar"), liste(9, "Ece"), liste(10, "Ali"))',
    'liste(yanlış, doğru, doğru)',
    'yazı ile sayı arasında çarpma yapamam. sayı ile doğru/yanlış arasında çarpma yapamam.',
    'Koşul doğru ya da yanlış olmalı; burada komut var. oldu',
    'iç',
    'dış',
    'benim',
    '12 20',
    'ev! Kutucuk(as: "ev!")',
    '0 1 1',
    '1000 doğru doğru',
    '"0x10" bir sayıya çevrilemiyor.',
    'liste("a", "😀", "b") -a-b-c- 😀b',
]

TARIH = '''kullan tarih
l = liste(tarih.oluştur(2025, 1, 5), tarih.oluştur(2024, 12, 30), tarih.oluştur(2024, 2, 15))
l.sırala()
yazdır l
yazdır l.öğe(1) < l.öğe(2), l.öğe(1) >= l.öğe(2), en_büyük(l), en_küçük(l)
'''
TARIH_BEKLENEN = ["liste(15.02.2024, 30.12.2024, 05.01.2025)", "doğru yanlış 05.01.2025 15.02.2024"]


class Klasorlu(unittest.TestCase):
    def setUp(self):
        self.klasor = tempfile.mkdtemp(prefix="tyd_kapsamli_")

    def tearDown(self):
        shutil.rmtree(self.klasor, ignore_errors=True)

    def coz(self, kod):
        agac, bilgi, t = _cozumle_denetle(kod, self.klasor)
        self.assertEqual([x.metin() for x in t if x.onem == "hata"], [])
        return agac, bilgi


class Python(Klasorlu):
    def test_ornek(self):
        out, err = python_calistir(ORNEK, self.klasor)
        self.assertEqual(out, BEKLENEN, err)

    def test_tarih(self):
        out, err = python_calistir(TARIH, self.klasor)
        self.assertEqual(out, TARIH_BEKLENEN, err)

    def test_varsayilan_her_deyimde(self):
        """Taze varsayılan, gövde hangi deyimle başlarsa başlasın hesaplanır; satırlar kaymaz."""
        for govde in ("l.ekle(1)", "eğer uzunluk(l) = 0:\n        l.ekle(1)", "2 kez tekrarla:\n        l.ekle(1)",
                      "l içindeki her x için:\n        yazdır x\n    l.ekle(1)",
                      "uzunluk(l) < 2 iken:\n        l.ekle(1)",
                      "dene:\n        l.ekle(1)\n    olmazsa:\n        yazdır hata"):
            kod = f"komut f(l = liste()):\n    {govde}\n    ver uzunluk(l)\nyazdır f() = f()\n"
            out, err = python_calistir(kod, self.klasor)
            self.assertEqual(out, ["doğru"], govde + err)
            agac, bilgi = self.coz(kod)
            self.assertEqual(pythona(agac, bilgi).count("\n"), kod.count("\n"))


@unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
class DartHedefleri(Klasorlu):
    def setUp(self):
        super().setUp()
        for ad in ("yorumlayici.dart", "c_kopru.dart", "hazir_kitapliklar.dart"):
            shutil.copy2(os.path.join(KOK, "tyd_oynatici", "lib", ad), self.klasor)

    def test_exe(self):
        _yaz(self.klasor, "main.dart", darta(*self.coz(ORNEK)))
        _kod, out, err = _calistir([sdk_bul("dart"), "run", "main.dart"], self.klasor)
        self.assertEqual(out, BEKLENEN, err)

    def test_tarih(self):
        _yaz(self.klasor, "main.dart", darta(*self.coz(TARIH)))
        _kod, out, err = _calistir([sdk_bul("dart"), "run", "main.dart"], self.klasor)
        self.assertEqual(out, TARIH_BEKLENEN, err)

    def test_onizleme(self):
        agac, bilgi = self.coz(ORNEK)
        _yaz(self.klasor, "program.tydj", json.dumps(ara_temsil(agac, bilgi, ""), ensure_ascii=False))
        _yaz(self.klasor, "ir.dart", IR_CALISTIR)
        _kod, out, err = _calistir([sdk_bul("dart"), "run", "ir.dart", "program.tydj"], self.klasor)
        self.assertEqual(out, BEKLENEN, err)


@unittest.skipUnless(NODE, "Node.js yok")
class JavaScript(Klasorlu):
    def test_ornek(self):
        agac, bilgi = self.coz(ORNEK)
        _yaz(self.klasor, "program.mjs", JsUretici(agac, bilgi).uret([]))
        shutil.copy2(os.path.join(KOK, "turkod_ide", "tyd", "kitaplik", "tyd_calisma.js"), self.klasor)
        _kod, out, err = _calistir([NODE, "program.mjs"], self.klasor)
        self.assertEqual(out, BEKLENEN, err)


SILINMIS = '''kullan oyun
kullan tarih
l = liste(oyun.kare(1, 1), oyun.kare(2, 2))
s = l.ilk()
n = 0
komut her_kare(süre):
    n = n + 1
    eğer n = 1:
        s.sil()
    eğer n = 3:
        yazdır l.içerir(s), l.sıra(l.son()), "{s}"
        l.çıkar(s)
        dene:
            s.x = 5
        olmazsa:
            yazdır uzunluk(l), hata
        yazdır tarih.oluştur(2024, 1, 1) < tarih.oluştur(2025, 1, 1)
        oyun.bitir()
'''


# Oyunda tam sayı 64 bittir; sığmayan sonuç satırıyla söylenir (test_sayilar.py). Burada sığan hâlleri:
OYUNDA = ORNEK.replace("1" + "0" * 20, "1" + "0" * 18).replace("büyük * büyük * 1000.5", "büyük * 1000.51237 * büyük")


@unittest.skipUnless(platform_katmani.godot_bul(), "Godot 4 bulunamadı")
class Godot(Klasorlu):
    def test_oyunda_ayni(self):
        r, satirlar = _godot_calistir(self, "kullan oyun\n" + OYUNDA + "oyun.bitir()\n")
        beklenen = [f"{3037000500 * 1000.51237 * 3037000500:.12g}" if x == "9.22798372302e+21" else x for x in BEKLENEN]
        self.assertEqual(satirlar, beklenen, r.stderr[-2000:])

    def test_silinmis_nesne(self):
        """Silinmiş nesne önceki karelerden bir listede kalmışsa Godot'un İngilizce hatası çıkmaz."""
        r, satirlar = _godot_calistir(self, SILINMIS)
        self.assertEqual(satirlar, ["doğru 2 silinmiş nesne",
                                    "1 Bu nesne artık yok (silindi ya da sahne değişti).", "doğru"],
                         r.stderr[-2000:])
        self.assertNotIn("SCRIPT ERROR", r.stderr)


PENCERE = '''i = "dış"
n = 0
öğe Kart(l = liste(), i = 5):
    l içindeki her i için:
        yazı "öğe {i}"
    yazı "son {i}"
pencere "P":
    yazı "önce {i}"
    liste(1, 2) içindeki her i için:
        düğme "D{i}":
            tıklanınca:
                eğer i = 1:
                    ver
                n = n + i
    yazı "sonra {i} {n}"
    Kart(liste(7))
    Kart()
'''


class Pencere(Klasorlu):
    def test_olayda_ver(self):
        """`ver` tıklanınca bloğunda çökmemeli (denetçi: AttributeError: donus)."""
        self.assertEqual(teshisler(PENCERE), [])

    def test_dongu_adi_disariyi_bozmaz(self):
        """Python'la çalışan pencerede döngünün adı program değerini gölgelemez."""
        agac, bilgi = self.coz(PENCERE)
        ns = {}
        exec(compile(pythona(agac, bilgi), "p.tyd", "exec"), ns)

        def yazilar(ogeler):
            return [o["deger"] for o in ogeler if o["ad"] == "yazı"]

        cerceveler = []
        cikti = io.StringIO()
        olaylar = io.StringIO("".join(json.dumps({"olay": k, "ad": "tıklanınca"}) + "\n" for k in ("10_0", "10_1")))
        with mock.patch.object(sys, "__stdout__", cikti), mock.patch.object(sys, "stdin", olaylar), \
                contextlib.redirect_stdout(cikti):
            calisma._tyd_arayuz_baslat(ns["_tyd_ekran"], "-", ".")
        for s in cikti.getvalue().splitlines():
            if s.startswith(calisma._PANEL_ISARETI):
                cerceveler.append(yazilar(json.loads(s[len(calisma._PANEL_ISARETI):])["ogeler"]))
        self.assertEqual(cerceveler[0], ["önce dış", "sonra dış 0", "öğe 7", "son 5", "son 5"])
        self.assertEqual([c[1] for c in cerceveler], ["sonra dış 0", "sonra dış 0", "sonra dış 2"])


class Kitaplik(Klasorlu):
    def test_ayni_dosya_iki_adla(self):
        """Aynı .tyd iki adla alınınca Python'daki gibi tek kopyadır (değerleri ortak)."""
        _yaz(self.klasor, "araç.tyd", "sayaç = 0\nkomut artır():\n    sayaç = sayaç + 1\n    ver sayaç\n"
                                      'yazdır "yüklendi"\n')
        kod = 'kullan "araç.tyd"\nkullan "araç.tyd" olarak b\nyazdır araç.artır(), b.sayaç, b.artır(), araç.sayaç\n'
        beklenen = ["yüklendi", "1 1 2 2"]
        out, err = python_calistir(kod, self.klasor)
        self.assertEqual(out, beklenen, err)
        if NODE:
            agac, bilgi = birlestir(*self.coz(kod), "javascript")
            _yaz(self.klasor, "program.mjs", JsUretici(agac, bilgi).uret([]))
            shutil.copy2(os.path.join(KOK, "turkod_ide", "tyd", "kitaplik", "tyd_calisma.js"), self.klasor)
            _kod, out, err = _calistir([NODE, "program.mjs"], self.klasor)
            self.assertEqual(out, beklenen, err)


class PythonKarsiligi(unittest.TestCase):
    """Python'da nasıl yazılır?: gösterilen Python kodu gerçekten çalışmalı."""

    def calistir(self, kod):
        r = python_karsiligi(kod, None)
        self.assertTrue(r["basarili"], r)
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            exec(compile(r["python"], "o.py", "exec"), {"__name__": "o"})
        return cikti.getvalue().splitlines(), r

    def test_calisan_kod(self):
        out, r = self.calistir('''puan = 1
komut gölge(puan):
    puan = puan + 100
    ver puan
yazdır gölge(1), puan
komut topla(x, l = liste()):
    l.ekle(x)
    ver l
yazdır topla(1), topla(2)
l = liste(1, 2, 3)
l içindeki her e için:
    l.ekle(e)
yazdır l, liste(1, 2).birleştir(3)
6 / 3 kez tekrarla:
    yazdır "tur"
orta = 4 / 2
yazdır l.öğe(orta), l.parça(2 / 1, 6 / 2), aralık(0, 1, adım: 0.5), aralık(4 / 2)
tablo = liste(liste(1, 2), liste(3, 4))
tablo.öğe(1).koy(2, "x")
yazdır tablo
komut ikili(n):
    eğer n < 2:
        ver yazıya(n)
    ver ikili((n - n % 2) / 2) + 1
yazdır uzunluk(ikili(4))
''')
        self.assertEqual(out[:3], ["101 1", "[1] [2]", "[1, 2, 3, 1, 2, 3] 132"])
        self.assertEqual(out[3:7], ["tur", "tur", "2 [2, 3] [0.0, 0.5, 1.0] [1, 2]", "[[1, 'x'], [3, 4]]"])
        out, _r = self.calistir('''tahta = liste(liste(0, 0), liste(0, 0))
aralık(1, 2) içindeki her i için:
    tahta.öğe(i).koy(i, i * 5)
yazdır tahta
sınıf = liste(sözlük(1: "Ece"))
sınıf.öğe(1).koy(1, "Ali")
yazdır sınıf
stok = sözlük("elma": 0, "armut": 3)
stok içindeki her ad için:
    eğer stok.al(ad) = 0:
        stok.çıkar(ad)
yazdır stok
komut ortalama(l):
    toplam = 0
    l içindeki her x için:
        toplam = toplam + x
    ver toplam
yazdır ortalama(liste(1, 2))
dene:
    hata_ver("dış")
olmazsa:
    dene:
        hata_ver("iç")
    olmazsa:
        yazdır hata
    yazdır hata
puan = 5
komut göster(puan = puan):
    ver puan
yazdır göster(), göster(2)
''')
        self.assertEqual(out, ["[[5, 0], [0, 10]]", "[{1: 'Ali'}]", "{'armut': 3}", "3", "iç", "dış", "5 2"])

    def test_notlar(self):
        _out, r = self.calistir("l = liste(1, 2)\nl içindeki her e için:\n    l.ekle(e)\n")
        self.assertTrue(re.search("kopyasında gezilir", " ".join(r["notlar"])))


if __name__ == "__main__":
    unittest.main()
