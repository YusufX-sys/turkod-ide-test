"""Oyunların hızlı yolu (gd_turler.py, gd_hizli.py): sonuç, hata iletisi ve satır yavaş yolla ve Python'la
aynı olmalı; türü kesin olan değerlerde işlev çağrısı yazılmamalı."""
import os
import re
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide import platform_katmani  # noqa: E402
from turkod_ide.tyd.gdscript_uretici import gdscripte  # noqa: E402
from tests.tyd.oyun_esligi import coz, python_calistir, rastgele_oyun, rastgele_program, toplu_calistir  # noqa: E402

OYUN = "kullan oyun\n"

# Türü yanlış sanılırsa bozulacak programlar. Hepsi Python'da da çalışır.
TUZAKLAR = {
    "başka adla değişen liste": '''l = liste(1, 2)
m = l
m.ekle("on")
yazdır l, l.öğe(1) + 1, l.öğe(3) + "!"
yazdır l.öğe(3) - 1
''',
    "türün ve sözlüğün içinden değişen liste": '''tür Kutu:
    içi: liste
l = liste(1)
k = Kutu(l)
s = sözlük("a": l)
k.içi.ekle("x")
s.al("a").ekle(2.5)
l içindeki her e için:
    yazdır e + 1
''',
    "iç içe liste": '''l = liste(liste(1), liste(2))
l.öğe(1).ekle("z")
l içindeki her i için:
    i içindeki her e için:
        yazdır e + 1
''',
    "bilinmeyen değerin alanı": '''tür Kutu:
    x: herhangi
k = Kutu(1)
komut boz(n):
    n.x = "yazı"
    ver yok
l = liste(k)
l.dönüştür(boz)
yazdır k.x + 1
yazdır k.x * 2
''',
    "komut değer olarak": '''komut büyük_mü(x):
    ver x > 2
komut iki_kat(x):
    ver x + x
yazdır liste(1, 2, 3, 4).süz(büyük_mü), liste(1, "a", 2.5).dönüştür(iki_kat), iki_kat(4)
yazdır liste(5, 1).bul(büyük_mü), iki_kat("ab")
''',
    "yöntem değer olarak": '''tür Kutu:
    x: sayı
    komut ekle_bana(n):
        ver bu.x + n
k = Kutu(10)
yazdır liste(1, 2).dönüştür(k.ekle_bana), k.ekle_bana(0.5)
yazdır liste("a").dönüştür(k.ekle_bana)
''',
    "adı aynı yerel ve program değeri": '''x = "dış"
komut iç():
    ver x + "!"
komut f(x):
    x = x + 1
    ver x * 2
komut g():
    y = 5
    y = y + 0.5
    ver y
y = "program"
yazdır f(3), iç(), x, y
''',
    "döngü değişkeni ve sınırı değişir": '''n = 3
aralık(1, n) içindeki her i için:
    n = 10
    i = i * 2
    yazdır i, n
l = liste(1, 2, 3)
l içindeki her e için:
    l.ekle(e * 10)
    eğer e = 2:
        l.çıkar(3)
yazdır l
''',
    "sonradan yazı olan sayı": '''x = 1
komut değiştir_x():
    x = "a"
yazdır x + 1
değiştir_x()
yazdır x + 1
yazdır x - 1
''',
    "yok olabilen değer": '''tür Can:
    kaç: sayı
hedef = yok
yazdır hedef = yok, hedef <> yok
hedef = Can(3)
yazdır hedef.kaç + 1, hedef = yok
hedef = yok
yazdır hedef.kaç + 1
''',
    "tam ve ondalık": '''yazdır 4 / 2, 7 / 2, 0.1 + 0.2, 6 / 0.5, 1 / 3, -7 % 3, 7 % -3, 7.5 % 2, -0.5 % 2, 2 * 0.5
x = 10
x = x / 4
yazdır x, x * 2, x * 2 / 5, liste(1, 2, 3).öğe(x * 2 / 5 + 1)
yazdır yuvarla(2.5), yuvarla(-2.5), yuvarla(3.14159, 2), mutlak(-3), mutlak(-2.5), yuvarla(7), -(3 / 2)
l = liste(5, 6, 7)
yazdır l.öğe(4 / 2), l.öğe(6 / 2)
s = sözlük(2: "iki")
yazdır s.al(4 / 2), s.içerir(2), s.içerir(5 / 2), s.al(3, "yok")
yazdır l.öğe(5 / 2)
''',
    "karşılaştırma sınırları": '''a = 0.5
b = a * 2
yazdır b = 1, b <> 1, b < 1, b <= 1, b > 1, b >= 1, 1 = b, 1 < b, 1 > b
c = 1000000.5
yazdır c > 1000000, c < 1000001, c = 1000000.5, c <= 1000000.5, c > 1000000.5, 1000000.5 >= c
yazdır b < c, b = a + 0.5, a + 0.5 >= b, a < b veya b < a, -a < 0, -a > -1
yazdır "a" < "ç", "ç" < "d", "a" = "a", doğru = doğru, doğru <> yanlış, 3 = "3", 1 = 1.0, liste(1, 2.0) = liste(1.0, 2)
''',
    "yan etkili sıra": '''s = 1
komut artır():
    s = s + 1
    ver s
hesapla iki_s = s * 2
yazdır s + artır(), artır() + s, s * artır() - s, s, artır(), s
yazdır s < artır(), iki_s + artır() + iki_s, "{s}{artır()}{s}"
''',
    "sıfıra bölme satırı": '''komut böl_beni(a, b):
    c = a + 1

    ver c / b
yazdır böl_beni(3, 2)
yazdır böl_beni(3, 0)
yazdır "gelmez"
''',
    "sıfırla kalan": '''b = 3
3 kez tekrarla:
    b = b - 1
    yazdır 7 % b
''',
    "iken koşulunda hata": '''l = liste(1, 2, 3)
i = 1
l.öğe(i) > 0 iken:
    i = i + 1
    yazdır i
''',
    "değilse eğer koşulunda hata": '''l = liste(1)
eğer l.öğe(1) = 2:
    yazdır "olmaz"
değilse eğer uzunluk(l) = 1 ve l.öğe(2) = 3:
    yazdır "olmaz"
değilse:
    yazdır "olmaz"
''',
    "ve / veya kısa keser": '''l = liste()
yazdır uzunluk(l) > 0 ve l.öğe(1) = 3, l.boş_mu() veya l.öğe(1) = 3
eğer l.boş_mu() veya l.öğe(1) = 3:
    yazdır "boş"
''',
    "duracağı yer olmayan komut": '''komut sonsuz(n):
    ver sonsuz(n + 1) + 1
yazdır "önce"
yazdır sonsuz(1)
''',
    "varsayılan girdiler": '''n = 5
komut f(a, b = n, c = 2.5):
    ver a + b * c
n = 7
yazdır f(1), f(1, 2), f(1, c: 2), f(1, 2, 3), f("x", 1, 1)
komut g(l = liste()):
    l.ekle(1)
    ver uzunluk(l)
yazdır g(), g(), g(liste(1, 2))
''',
    "döndürmeyen yol": '''komut işaret(x):
    eğer x > 0:
        ver 1
yazdır işaret(5) + 1, işaret(-5)
yazdır işaret(-5) + 1
''',
    "çıkışlar": '''komut ara(l, n):
    l içindeki her e için:
        eğer e = n:
            ver "buldum"
        eğer e > 100:
            dur
        eğer e % 2 = 0:
            sonraki
        yazdır e
    ver "yok"
yazdır ara(liste(1, 2, 3, 7, 500, 9), 7), ara(liste(1, 200, 5), 5)
''',
    "sözlük": '''s = sözlük()
aralık(1, 5) içindeki her i için:
    s.koy(i % 3, s.al(i % 3, 0) + i)
s.koy("a", "yazı")
s.koy(1.0, 9)
yazdır s, s.anahtarlar(), s.değerler()
s içindeki her k için:
    yazdır k, s.al(k)
yazdır s.al("b")
''',
}

DENELI = '''komut böl_ya_da(a, b):
    dene:
        ver a / b
    olmazsa:
        ver 0 - 1
    ver 99
komut derin(n):
    ver derin(n + 1)
hata = 5
t = 0
aralık(1, 4) içindeki her i için:
    dene:
        t = t + 10 / (i - 2)
        eğer i = 3:
            sonraki
        yazdır "tur", i, t
    olmazsa:
        yazdır hata, t
yazdır böl_ya_da(1, 2) + böl_ya_da(1, 0), hata
2 kez tekrarla:
    dene:
        derin(1)
    olmazsa:
        yazdır hata
l = liste(1)
dene:
    l.ekle(l.öğe(5))
olmazsa:
    yazdır l
dene:
    (l.öğe(3) = yok) iken:
        yazdır "olmaz"
        dur
    eğer l.öğe(2) = yok:
        yazdır "olmaz"
    değilse:
        yazdır "olmaz"
olmazsa:
    yazdır hata, l
'''
# Komutun kendisi değerleri değiştirince: girdiler ve nesne yazıldıkları sırayla hesaplanır.
YAN_ETKI = '''n = 10
l = liste()
s = sözlük()
komut al():
    n = n + 10
    ver l
komut sözlüğü_al():
    n = n + 10
    ver s
al().ekle(n / 2)
al().ekle(n * 0.5)
sözlüğü_al().koy("a", n / 4)
yazdır l, s, n
'''

# Koşulu hata veren eğer'in öbür kolları çalışmaz (yan etkileri de olmaz).
KOSULDA_HATA = '''a = 0
b = 5
l = liste()
komut f():
    eğer 1 / a > 2:
        ver 1
    değilse eğer b = 5:
        l.ekle("olmaz")
        b = 6
    ver 2
dene:
    f()
olmazsa:
    yazdır hata, l, b
dene:
    eğer 1 / a > 2:
        b = 7
    değilse eğer b = 5:
        b = 8
olmazsa:
    yazdır hata, b
'''

# Yuvarlama artığı, çok büyük ve 0'a yakın ondalıklar: karar hep tyd.gd'dedir (T.topla, T.az ...).
ONDALIKLAR = '''a = 0.3
b = a - 0.1 - 0.2
yazdır b, b = 0, b < 0, a % 0.1, 0.1 + 0.2 - a, a - 0.1 - 0.2 = 0
eğer a - 0.1 - 0.2 < 0:
    yazdır "eksi"
dene:
    yazdır 5 / (a - 0.1 - 0.2)
olmazsa:
    yazdır hata
x = 4503599627370496.0
yazdır x * 4, x * 4 + 1, x + x + 1, x * 3 / 3
s = 0
10 kez tekrarla:
    s = s + 0.1
s = s - 1
yazdır s, s = 0, 1 / (s + 2)
'''

# Oyun nesneleriyle: silinmiş nesne, fizikli nesne, yok, tür içinde nesne (yavaş yolla karşılaştırılır).
OYUNLAR = {
    "silinen nesne": '''kullan oyun
top = oyun.daire(100, 50, yarıçap: 10)
kutu = oyun.kare(105, 50)
n = 0
komut her_kare(süre):
    n = n + 1
    eğer n = 1:
        yazdır top.çarpıştı_mı(kutu)
        kutu.sil()
        yazdır top.çarpıştı_mı(kutu), kutu.x
    eğer n = 3:
        yazdır top.çarpıştı_mı(kutu), top.x + 1

        yazdır kutu.x + 1
        yazdır "gelmez"
''',
    "silinene yazma": '''kullan oyun
l = liste(oyun.kare(1, 2), oyun.kare(3, 4))
n = 0
komut her_kare(süre):
    n = n + 1
    l.öğe(1).x = n / 2
    yazdır l
    eğer n = 2:
        l.öğe(2).sil()
    l içindeki her k için:
        k.x = k.x + 0.25
''',
    "fizik": '''kullan oyun
zemin = oyun.kare(100, 300, genişlik: 400, yükseklik: 20, fizik: "sabit")
top = oyun.daire(100, 100, yarıçap: 10, fizik: "dinamik")
adam = oyun.kare(150, 270, genişlik: 20, yükseklik: 20, fizik: "karakter")
komut her_kare(süre):
    adam.x = adam.x + 1.5
    top.x = top.x + 2
    adam.açı = adam.açı + 5
    yazdır top.x, top.y, adam, adam.yerde_mi(), adam.açı, zemin.x, top.çarpıştı_mı(zemin)
''',
    "değişen hedef": '''kullan oyun
kullan matematik
tür Ok:
    şekil: herhangi
    hız: sayı = 10
    komut git_ok(süre):
        bu.şekil.x = bu.şekil.x + bu.hız * süre
        bu.hız = bu.hız * 1.1
        ver matematik.uzaklık(bu.şekil.x, bu.şekil.y, 0, 0)
ok = Ok(oyun.kare(3, 4))
hedef = yok
komut her_kare(süre):
    yazdır ok.git_ok(süre), ok, hedef = yok
    hedef = ok.şekil
    hedef.y = hedef.y / 3
    hedef.görünür = değil hedef.görünür
    yazdır hedef.görünür, hedef.y > 1, matematik.sin(30), matematik.cos(hedef.y), matematik.karekök(2)
    eğer hedef.y < 0.1:
        yazdır matematik.karekök(hedef.y - 5)
''',
    "ifadenin ortasında değişen konum": '''kullan oyun
top = oyun.daire(1, 2)
komut her_kare(süre):
    yazdır top.x, top.git(5, 6), top.x, top.hareket_et(1.5, 0), top.x + top.y
    top.git(1, 2)
''',
    "yanlış tür": '''kullan oyun
top = oyun.daire(1, 2)
s = sözlük("x": "a")
komut her_kare(süre):
    top.x = 5
    yazdır top.x

    top.y = s.al("x")
    yazdır "gelmez"
''',
    "bitir": '''kullan oyun
n = 0
komut kapat():
    oyun.bitir()
    ver 5
komut her_kare(süre):
    n = n + 1
    yazdır n
    n < 10 iken:
        n = n + kapat()
        yazdır "gelmez"
''',
}


def _iki_yol(test, programlar, python=False):
    """Programları hızlı ve yavaş yolla (istenirse Python'da) çalıştırıp karşılaştırır."""
    adlar, kodlar = list(programlar), list(programlar.values())
    hizli = toplu_calistir(kodlar)
    yavas = toplu_calistir(kodlar, hizli=False)

    def satirsiz(cikti):         # yavaş yol "değilse eğer" koşulundaki hatada eğer'in satırını yazar
        return [re.sub(r"^HATA \d+", "HATA", s) for s in cikti]
    for ad, kod, h, y in zip(adlar, kodlar, hizli, yavas):
        with test.subTest(program=ad):
            test.assertEqual(h[1], [], kod)          # Godot'un kendi (İngilizce) hatası çıkmadı
            test.assertEqual(satirsiz(h[0]), satirsiz(y[0]), kod)
            if python:
                beklenen = python_calistir(kod[len(OYUN):])
                if beklenen and beklenen[-1].startswith("HATA "):    # oyunda başa bir satır eklendi
                    no, ileti = beklenen[-1][5:].split(":", 1)
                    beklenen[-1] = f"HATA {int(no) + 1}:{ileti}"
                if python == "kesin" or satirsiz(y[0]) == satirsiz(beklenen):
                    test.assertEqual(h[0], beklenen, kod)
    return hizli


@unittest.skipUnless(platform_katmani.godot_bul(), "Godot 4 bulunamadı")
class IkiYolAyni(unittest.TestCase):
    def test_tuzaklar(self):
        _iki_yol(self, {ad: OYUN + k for ad, k in TUZAKLAR.items()}, python="kesin")

    def test_dene(self):
        _iki_yol(self, {"dene": OYUN + DENELI}, python="kesin")

    def test_yan_etki_ve_kosulda_hata(self):
        _iki_yol(self, {"yan etki": OYUN + YAN_ETKI, "koşulda hata": OYUN + KOSULDA_HATA}, python="kesin")

    def test_ondaliklar(self):
        _iki_yol(self, {"ondalıklar": OYUN + ONDALIKLAR})

    def test_yanlis_renk_her_seferinde_soylenir(self):
        kod = OYUN + ('top = oyun.daire(1, 2)\nr = "abc" + "x"\n2 kez tekrarla:\n    dene:\n        top.renk = r\n'
                      '        yazdır "olmaz"\n    olmazsa:\n        yazdır hata\n')
        sonuc = _iki_yol(self, {"renk": kod})[0][0]
        self.assertEqual(len(sonuc), 2)
        self.assertNotIn("olmaz", sonuc)

    def test_oyun_nesneleri(self):
        sonuc = _iki_yol(self, OYUNLAR)
        self.assertEqual(sonuc[0][0][-1], "HATA 14: Bu nesne artık yok (silindi ya da sahne değişti).")
        self.assertEqual(sonuc[5][0][-1], 'HATA 8: "y" bir sayı olmalı; burada yazı var.')
        self.assertEqual(sonuc[6][0], ["1"])

    def test_tasan_sayilar(self):
        """64 bite sığmayan sayıda iki yol aynı yere (T.topla, T.carp) gider."""
        _iki_yol(self, {"taşma": OYUN + 'x = 3\nt = 1\naralık(1, 30) içindeki her i için:\n    x = x * x\n'
                                        '    t = t * i\n    yazdır x, t, t + x, x - t\n',
                        "toplama": OYUN + "a = 1\nb = 1\n100 kez tekrarla:\n    c = a + b\n    a = b\n    b = c\n"
                                          "    yazdır c, c - a, 0 - c\n"})

    def test_yuvarlama_artigi(self):
        """Ondalıkta kalan artık (0.3 - 0.1 - 0.2) hızlı yolda da 0'dır; büyük tam sonuç yuvarlanmaz."""
        kodlar = [
            "a = 0.3\nb = 0.1\nc = 0.2\nyazdır a - b - c, a - b - c = 0, b + c - a\n",
            "komut f(a, b):\n    yazdır a - b, a - b = 0, a - b < 0, a - b > 0\nf(0.1 * 3, 0.3)\nf(1.1 * 1.1, 1.21)\n",
            "t = 0.0\n10 kez tekrarla:\n    t = t + 0.1\nyazdır t = 1, t - 1, (t - 1) * 1000000000000000000\n"
            '10 kez tekrarla:\n    t = t - 0.1\nyazdır t, t = 0\neğer t > 0:\n    yazdır "artı"\n',
            "t = 1\nt > 0 iken:\n    t = t - 0.1\nyazdır t\n",
            "tür K:\n    v: sayı\nk = K(0.3)\nk.v = k.v - 0.1\nk.v = k.v - 0.2\nyazdır k.v, k.v = 0\n",
            "a = 1.5\nb = 3000000000000000000\nyazdır a * 2 * b\nx = 0.1 + 0.2\n"
            'eğer x - 0.3 = 0 ve x > 0:\n    yazdır "tamam"\n',
            "a = 9007199254740993\nyazdır a * 3 / 3, a / 3 * 3, a % 10\n",
            "x = 7.3\nyazdır x % 0.1, 1.2 % 0.4, 0.3 % 0.1\nz = 0.9\nyazdır z % 0.3 = 0\n"]
        _iki_yol(self, {f"artık {n}": OYUN + k for n, k in enumerate(kodlar)}, python="kesin")

    def test_buyuk_ondalik_carpim_durur(self):
        """Tam değerli ama 64 bite sığmayan ondalık çarpım iki yolda da satırıyla hata verir."""
        s = _iki_yol(self, {"büyük": OYUN + "a = 3037000500 * 1000.5\nb = a * 3037000500\nyazdır b\n"})
        self.assertRegex(s[0][0][-1], r"^HATA 3: Bu hesabın sonucu oyunda tutulamayacak")

    def test_rastgele_programlar(self):
        programlar = {}
        for tohum in range(90):
            kod = OYUN + rastgele_program(tohum, dene=tohum % 3 == 0)
            if not coz(kod)[2] and not coz(kod[len(OYUN):])[2]:
                programlar[f"tohum {tohum}"] = kod
        self.assertGreater(len(programlar), 70)
        _iki_yol(self, programlar, python=True)

    def test_rastgele_oyunlar(self):
        programlar = {f"oyun {t}": rastgele_oyun(t) for t in range(90)}
        programlar = {ad: k for ad, k in programlar.items() if not coz(k)[2]}
        self.assertGreater(len(programlar), 70)
        _iki_yol(self, programlar)


class HizliUretim(unittest.TestCase):
    """Üretilen kod: türü kesin olanda çağrı yok; kuşkuda eski yol."""

    def uret(self, kod):
        agac, bilgi, hatalar = coz(OYUN + kod)
        self.assertEqual(hatalar, [])
        return gdscripte(agac, bilgi)

    def test_kesin_turlerde_cagri_yok(self):
        gd = self.uret('''top = oyun.daire(1, 2)
l = liste(1, 2, 3)
komut her_kare(süre):
    t = 0
    top.x = top.x + 60 * süre
    eğer top.x > 800:
        top.x = 0
    aralık(1, 100) içindeki her i için:
        t = t + i * 2
        eğer i % 3 = 0:
            t = t - l.öğe(2)
''')
        govde = gd[gd.index("func k_her_kare"):gd.index("func _ready")]
        for yavas in ("T.topla", "T.carp", "T.cikar", "T.kalan", "T.ayni", "T.uye(", "T.ata(", "T.gez", "T.satir"):
            self.assertNotIn(yavas, govde)
        self.assertIn("for _e2 in range(1, 100 + 1):".replace("_e2", re.search(r"for (_e\d+)", govde)[1]), govde)

    def test_supheli_turde_eski_yol(self):
        """Değeri verilmeden okunabilen ya da türü değişebilen değerde her işlem denetlenir."""
        for kod in ("komut f():\n    ver x + 1\neğer oyun.genişlik() > 5:\n    x = 1\nyazdır f()\n",
                    'x = 1\nkomut f():\n    ver x + 1\nkomut g():\n    x = "a"\ng()\nyazdır f()\n',
                    "komut f(a):\n    ver a + 1\nyazdır liste(1).dönüştür(f)\n",
                    "kullan dosya\nx = dosya.yükle(\"rekor\")\nyazdır x + 1\n"):
            self.assertIn("T.topla(", self.uret(kod), kod)

    def test_bilinmeyen_olay_komutu(self):
        """Programın çağırmadığı komutu yeni bir oyun olayı çağırabilir: girdilerinin türü bilinmez."""
        gd = self.uret("x = 0\nkomut fare_oynayınca(yatay):\n    x = yatay\nkomut her_kare():\n    yazdır x + 1\n")
        self.assertIn("T.topla(v_x, 1)", gd)

    def test_buyuyebilen_sayi_denetlenir(self):
        gd = self.uret("x = 2\n100 kez tekrarla:\n    x = x * x\nyazdır x\n")
        self.assertIn("T.carp(v_x, v_x)", gd)
        self.assertNotIn("v_x: int", gd)

    def test_yakin_ondaliklar_kitaplikta_karsilastirilir(self):
        """0.1 + 0.2 = 0.3 gibi yakın sayılarda karar tyd.gd'dedir (T.ayni, T.cok ...)."""
        gd = self.uret("a = 0.1\nb = a + 0.2\nyazdır b = 0.3, b > 0.3, b <= a\n")
        for islev in ("T.ayni(", "T.cok(", "T.en_cok("):
            self.assertIn(islev, gd)

    def test_ondalik_sonuc_denetlenir(self):
        """Düz ondalık sonuç 0'a çok yakınsa ya da çok büyükse hesap T.cikar / T.carp ile yapılır."""
        gd = self.uret("a = 0.3\nb = 1.5\na = a - b\nb = a * b\nc = a / b\nd = a % b\n")
        for yavas in ("T.cikar(v_a, v_b)", "T.carp(v_a, v_b)", "T.bol(v_a, v_b)", "T.kalan(v_a, v_b)"):
            self.assertIn(yavas, gd)
        self.assertNotIn(": float = 0.0", gd)       # değişken ondalık diye tanımlanmaz: büyük tam sayı tutabilir

    def test_silen_oyunda_nesne_denetlenir(self):
        kod = "t = oyun.daire(1, 2)\nkomut her_kare(süre):\n    t.x = t.x + süre\n"
        self.assertNotIn("is_instance_valid", self.uret(kod))
        self.assertIn("is_instance_valid", self.uret(kod + "    t.sil()\n"))
        self.assertIn("govde == null", self.uret(kod + 'k = oyun.kare(1, 2, fizik: "sabit")\n'))

    def test_uzun_ifade_hizli_uretilir(self):
        """İç içe ifadede her parça bir kez üretilir (yoksa süre katlanarak artar)."""
        gd = self.uret("a = 1.5\nyazdır " + " + ".join(["a * 2"] * 150) + "\n")
        self.assertLess(len(gd), 20000)


if __name__ == "__main__":
    unittest.main()
