"""Sessiz kalan küçük yanlışlar: adı yanlış yazılan yeni değer, kaybolan değişiklik, hesaplanan değere bağlı kutu, tırnakta kalan
hesap; Akıllı Düzelt programın anlamını tahminle değiştirmez; .trpy sınıfı TYD türünden türer."""
import os
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from tests.tyd.test_akilli_duzelt import core, duzelt  # noqa: E402
from tests.tyd.test_trpy_tyd import TrpyTyd  # noqa: E402
from turkod_ide.diller.tyd_dili import _cozumle_denetle  # noqa: E402
from turkod_ide.tyd import duzeltmeler  # noqa: E402


def teshisler(kod):
    return _cozumle_denetle(kod, None)[2]


def kodlar(kod):
    return [(t.satir, t.kod) for t in teshisler(kod)]


class AdiYanlisDeger(unittest.TestCase):
    YANLIS = (
        ("bakye", "bakiye = 100\nbakye = bakiye - 30\nyazdır bakiye\n", 2, "bakiye"),
        ("gecti", "geçti = yanlış\npuan = 70\neğer puan >= 50:\n    gecti = doğru\neğer geçti:\n    yazdır 1\n", 4, "geçti"),
        ("sokr", "skor = 0\n5 kez tekrarla:\n    sokr = skor + 2\nyazdır skor\n", 3, "skor"),
        ("pencere", 'sayı = 0\npencere "P":\n    yazı sayı\n    düğme "a":\n        tıklanınca:\n            sayi = sayı + 1\n',
         6, "sayı"),
        ("komutta", "komut h(bakiye):\n    bakye = bakiye - 3\n    ver bakiye\nyazdır h(5)\n", 2, "bakiye"),
        ("toplan", "toplam = 0\n3 kez tekrarla:\n    toplan = toplam + 1\nyazdır toplam\n", 3, "toplam"))
    DOGRU = (
        "x1 = 1\nx2 = x1 + 1\nyazdır x1\n", "kız = 5\nkaz = kız + 1\nyazdır kız\n", "sayı1 = 5\nsayı2 = sayı1\nyazdır sayı1\n",
        "hız_x = 3\nhız_y = hız_x\nyazdır hız_x\n", "toplam_kız = 3\ntoplam_kaz = toplam_kız + 2\nyazdır toplam_kız\n",
        'ad = "Ece"\nadı = "Can"\nyazdır ad\n', "kart = 5\nkat = 3\nyazdır kart\n",
        "bakiye = 100\nbakye = bakiye - 30\nyazdır bakiye, bakye\n", 'bakiye = 1\nbakye = 2\nyazdır "{bakye} {bakiye}"\n',
        "bakiye = 100\nbakye = bakiye - 30\n",                      # yalnızca değerler: başka dosya kullanıyordur
        "bakiye = 100\nbakye = bakiye - 30\nkomut h():\n    ver bakiye\n")

    def test_not_edilir(self):
        for ad, kod, satir, dogrusu in self.YANLIS:
            with self.subTest(ad):
                t = [x for x in teshisler(kod) if x.kod == "TYD0970"]
                self.assertEqual([(x.satir, x.onem, x.oneriler[0][1]) for x in t], [(satir, "bilgi", dogrusu)])

    def test_bilerek_secilen_adlar_soylenmez(self):
        for kod in self.DOGRU:
            with self.subTest(kod):
                self.assertNotIn("TYD0970", [k for _s, k in kodlar(kod)])


class SessizKalanlar(unittest.TestCase):
    def test_kaybolan_degisiklik(self):
        tur = "tür S:\n    n: sayı\n    komut art():\n        bu.n = bu.n + 1\n    komut iki():\n        bu.art()\n" \
              "    komut anlat():\n        yazdır bu.n\na = 1\n"
        self.assertEqual(kodlar('a = 1\nhesapla s = sözlük("x": a)\ns.koy("y", 2)\nyazdır s\n'), [(3, "TYD0934")])
        self.assertEqual(kodlar(tur + "hesapla s = S(a)\ns.art()\nyazdır s.n\n"), [(11, "TYD0934")])
        self.assertEqual(kodlar(tur + "hesapla s = S(a)\ns.iki()\nyazdır s.n\n"), [(11, "TYD0934")])
        self.assertEqual(kodlar(tur + "hesapla s = S(a)\ns.anlat()\n"), [])
        self.assertEqual(kodlar(tur + "s = S(a)\ns.art()\nyazdır s.n\n"), [])

    def test_hesaplanan_degere_bagli_kutu(self):
        kod = 'ad = "Ece"\nhesapla selam = "Merhaba " + ad\npencere "A":\n    giriş %s\n    yazı selam\n'
        t = teshisler(kod % "selam")
        self.assertEqual([(x.satir, x.kod) for x in t], [(4, "TYD0570")])
        self.assertIn("hesaplanan", t[0].metin())
        self.assertEqual(kodlar(kod % "ad"), [])

    def test_hesaplanan_degere_bagli_yeni_ogeler(self):
        """Önerilen başlangıç öğenin istediği türdendir; seçilen de hesaplanan değeri değiştiremez."""
        for oge, ilk, yaz in (("kaydırıcı h", "0", "kaydırıcı"), ('seçim h ile seçenekler liste("a")', '""', "seçim"),
                              ("tarih_seç h", '""', "tarih_seç"), ("onay h", "yanlış", "onay"),
                              ('ileti h:\n        yazı "x"', "yanlış", "ileti"), ("tablo liste(1) ile seçilen h", "0", "seçilen"),
                              ('sekmeler ile seçilen h:\n        sekme "A":\n            yazı "x"', "1", "seçilen")):
            with self.subTest(oge):
                t = teshisler(f'a = 1\nhesapla h = a + 1\npencere "P":\n    {oge}\n')
                self.assertEqual([(x.satir, x.kod) for x in t], [(4, "TYD0570")])
                self.assertIn(f"cevap = {ilk} yaz, burada {yaz} cevap kullan", t[0].metin())

    def test_tirnakta_kalan(self):
        for kod, beklenen in (('en = 3\nboy = 4\nyazdır "Alan: en * boy"\n', [(3, "TYD0971")]),
                              ('puan = 5\nyazdır "puan"\n', [(2, "TYD0972")]),
                              ('p = 0\npencere "A":\n    yazı "p"\n    düğme "B":\n        tıklanınca:\n            p = p + 1\n',
                               [(3, "TYD0972")]),
                              ('en = 3\nboy = 4\nyazdır "en * boy", en * boy\n', []), ('yazdır "5 + 3"\n', []),
                              ('puan = 5\nyazdır "puan", puan\n', []), ('ad = "Ece"\nyazdır "Ece"\n', [])):
            with self.subTest(kod):
                self.assertEqual(kodlar(kod), beklenen)

    def test_kesin_duran_satirlar(self):
        for kod, beklenen in (('l = liste(1, 2)\nyazdır l.öğe("1")\n', [(2, "TYD0321")]),
                              ('"3" kez tekrarla:\n    yazdır 1\n', [(1, "TYD0307")]),
                              ('yazdır "a".tekrar("3")\n', [(1, "TYD0321")]), ('yazdır "elma".parça("1", 3)\n', [(1, "TYD0321")]),
                              ('l = liste(1, "a")\nyazdır en_büyük(l)\n', [(2, "TYD0341")]),
                              ('l = liste(1, "a")\nl.sırala()\nyazdır l\n', [(2, "TYD0341")]),
                              ('yazdır en_küçük(1, "a")\n', [(1, "TYD0341")]), ("l = liste()\nyazdır l.ilk()\n", [(2, "TYD0342")])):
            with self.subTest(kod):
                self.assertEqual(kodlar(kod), beklenen)

    def test_belki_duran_satirlar_soylenmez(self):
        for kod in ("l = liste()\nl.ekle(1)\nyazdır l.ilk()\n", "l = liste()\neğer uzunluk(l) > 0:\n    yazdır l.ilk()\n",
                    "l = liste()\nkomut ekle_bir():\n    l.ekle(1)\nekle_bir()\nyazdır l.ilk()\n",
                    "l = liste()\ndene:\n    yazdır l.ilk()\nolmazsa:\n    yazdır hata\n",
                    'l = liste("b", doğru)\nl.sırala()\nyazdır l\n',      # sıralanır, program durmaz
                    'l = liste(1, "a")\nl.çıkar("a")\nyazdır en_büyük(l)\n', 'l = liste("b", "a")\nl.sırala()\nyazdır en_büyük(l)\n'):
            with self.subTest(kod):
                self.assertEqual([t.metin() for t in teshisler(kod) if t.onem == "hata"], [])


class Iletiler(unittest.TestCase):
    def test_yazilisin_dogrusu(self):
        for kod, satir, parca in (("l = liste(1)\nl,ekle(2)\nyazdır l\n", 2, "l.ekle(2)"), ("yaş <- 5\nyazdır yaş\n", 1, "yaş = 5"),
                                  ("a = 5 b = 6\nyazdır a + b\n", 1, "b = 6 alt satıra"), ("1sayı = 5\nyazdır 1sayı + 2\n", 2, "sayı1 + 2")):
            with self.subTest(kod):
                t = teshisler(kod)
                self.assertIn(parca, next(x for x in t if x.satir == satir).metin())
                self.assertNotIn('"1sayı"', " ".join(x.metin() for x in t))
        self.assertEqual(len(teshisler("yaş <- 5\nyazdır yaş\n")), 1)

    def test_eksik_girdinin_adi(self):
        for kod, parca in (("komut topla(a, b):\n    ver a + b\nyazdır topla(3)\n", "Eksik olan: b."),
                           ("l = liste(1)\nl.koy(1)\n", "Eksik olan: yeni_değer."), ('yazdır "a".değiştir("b")\n', "Eksik olan: yeni."),
                           ('tür K:\n    ad: yazı\n    yaş: sayı\nk = K("a")\nyazdır k\n', "Eksik olan: yaş.")):
            with self.subTest(kod):
                self.assertIn(parca, " ".join(t.metin() for t in teshisler(kod)))

    def test_sen_diye_seslenir(self):
        import re
        from turkod_ide.tyd import teshis
        for k, m in teshis.ILETILER.items():
            self.assertIsNone(re.search(r"(?<!\w)(yazın|kullanın|silin|seçin|koyun|verin|değiştirin|taşıyın|istediniz)(?!\w)", m), (k, m))


class AnlamiDegistirmez(unittest.TestCase):
    """Akıllı Düzelt: istenen kesin değilse dokunmaz; kesinse doğru hâline getirir."""

    @classmethod
    def setUpClass(cls):
        duzeltmeler.SIKI = True
        core()

    @classmethod
    def tearDownClass(cls):
        duzeltmeler.SIKI = False

    def ayni_kalir(self, *programlar):
        for kod in programlar:
            with self.subTest(kod):
                self.assertEqual(duzelt(kod)["kod"].rstrip(), kod.rstrip())

    def duzelir(self, *ciftler):
        for kod, beklenen in ciftler:
            with self.subTest(kod):
                r = duzelt(kod)
                self.assertEqual(r["kod"].rstrip(), beklenen.rstrip())
                self.assertEqual(r["rapor"]["durum"], "ok")

    def test_belirsize_dokunmaz(self):
        self.ayni_kalir(
            "kız = 5\nkaz = kız + 1\nyazdır kız\n", "toplam_kız = 3\ntoplam_kaz = toplam_kız + 2\nyazdır toplam_kız\n",
            "hız_x = 3\nx = 0\ny = 0\n4 kez tekrarla:\n    x = x + hız_x\n    y = y + hız_y\nyazdır x, y\n",
            'eğer hava = "yağmurlu" ve değil hava = "karlı":\n    yazdır "Şemsiye al"\n',
            "komut f(n):\n    eğer n <= 1:\n        ver 1\n    ver n * f(n   1)\nyazdır f(5)\n",
            "komut çevre(en, boy):\n    ver 2 * en + boy)\nyazdır çevre(3, 4)\n",
            "kasa = 100\nkomut öde(miktar):\nöde(30)\nöde(20)\nyazdır kasa\n",
            "komut alan(en, boy):\nyazdır 5\nyazdır alan(3, 4)\n",
            "l = liste(1, 2)\nt = 0\nl içindeki her x için:\nyazdır t\n",
            "açı = 45\nacı = 3\nyazdır açı\n", "sınır = 10\nsinir = 5\nyazdır sınır\n",
            "puın = 0\n3 kez tekrarla:\n    puan = puan  10\nyazdır puan\n",
            "komut asal_mı(n):\n    aralık(2, n - 1) içindeki her b için:\n        eğer n % b = 0:\n    ver doğru\nyazdır asal_mı(5)\n",
            'kullan oyun\ntop = oyun.kare(3, 3)\nkomut her_kare(süre):\n    eğer oyun.tuş("sol"):\n        top.x = top.x - 1\n'
            '    eğer oyun.tuş("sağ"):\n    eğer top.x > 500:\n        top.x = 0\n')

    def test_kesin_olan_duzelir(self):
        self.duzelir(
            ("bakiye = 100\nbakye = bakiye - 30\nyazdır bakiye\n", "bakiye = 100\nbakiye = bakiye - 30\nyazdır bakiye\n"),
            ("skor = 0\nsor = skor + 1\nyazdır skor\n", "skor = 0\nskor = skor + 1\nyazdır skor\n"),
            ("can = 3\ncan > 0 iken:\n    cn = can - 1\nyazdır 1\n", "can = 3\ncan > 0 iken:\n    can = can - 1\nyazdır 1\n"),
            ("l = liste(3, 4)\nl içindeki her n için:\n    toplam = toplam + n\nyazdır toplam\n",
             "l = liste(3, 4)\ntoplam = 0\nl içindeki her n için:\n    toplam = toplam + n\nyazdır toplam\n"),
            ('ad = "ece"\nyazdır uzunluk(büyük(ad))\n', 'ad = "ece"\nyazdır uzunluk(ad.büyük())\n'),
            ("komut kare_al(x):\n    ver x * x\nyazdır karal(5)\n", "komut kare_al(x):\n    ver x * x\nyazdır kare_al(5)\n"),
            ("yaş <- 5\nyazdır yaş\n", "yaş = 5\nyazdır yaş\n"), ("1sayı = 5\nyazdır 1sayı + 2\n", "sayı1 = 5\nyazdır sayı1 + 2\n"),
            ('a = 4\nyazdır "Az, a + 1\n', 'a = 4\nyazdır "Az", a + 1\n'),
            ('yazılan = ""\nliste("a", "b") içindeki her h için:\n    yazılan  yazılan + h\nyazdır yazılan\n',
             'yazılan = ""\nliste("a", "b") içindeki her h için:\n    yazılan = yazılan + h\nyazdır yazılan\n'),
            ('s = ""\n3 kez tekrarla:\n    s = s + "x" + " \nyazdır s\n', 's = ""\n3 kez tekrarla:\n    s = s + "x" + " "\nyazdır s\n'),
            ("yazdır \"5 'elma' ve 3 'armut'\n", "yazdır \"5 'elma' ve 3 'armut'\"\n"),
            ("yazdır \"Ali'nin topu'\n", "yazdır \"Ali'nin topu\"\n"),
            ("komut ort(a, b):\n    ver a + b) / 2\nyazdır ort(3, 5)\n", "komut ort(a, b):\n    ver (a + b) / 2\nyazdır ort(3, 5)\n"),
            ('l = liste(3, 4)\nyazdır "Ort:", toplam(l) + 2) / 3\n', 'l = liste(3, 4)\nyazdır "Ort:", (toplam(l) + 2) / 3\n'),
            ("a = 1\neğer a = 1 vey a = 2:\n    yazdır a\n", "a = 1\neğer a = 1 veya a = 2:\n    yazdır a\n"),
            ('yazdır "En uzun:"", 5\n', 'yazdır "En uzun:", 5\n'),
            ('l = liste("a", "b")\ni = 0\ni < uzunluk(l) iken:\n    yazdır l.öğe(i)\n    i = i + 1\n',
             'l = liste("a", "b")\ni = 1\ni <= uzunluk(l) iken:\n    yazdır l.öğe(i)\n    i = i + 1\n'))

    def test_kutu_yeni_bir_degere_baglanmaz(self):
        self.duzelir(
            ('adet = 1\nhesapla tutar = adet * 12\npencere "M":\n    giriş addet\n    yazı "Tutar: {tutar}"\n',
             'adet = 1\nhesapla tutar = adet * 12\npencere "M":\n    giriş adet\n    yazı "Tutar: {tutar}"\n'),
            ('l = liste()\neni = ""\npencere "Y":\n    giriş yeni\n    düğme "Ekle":\n        tıklanınca:\n            l.ekle(yeni)\n'
             '            yeni = ""\n    yazı l\n',
             'l = liste()\nyeni = ""\npencere "Y":\n    giriş yeni\n    düğme "Ekle":\n        tıklanınca:\n            l.ekle(yeni)\n'
             '            yeni = ""\n    yazı l\n'))

    def test_sinif_ture_cevrilir(self):
        self.duzelir((
            'class Nokta:\n    renk = "mavi"\n    def __init__(self, x, y=2):\n        self.x = x\n        self.y = y\n'
            "    def topla(self, k):\n        return self.x + self.y + k\nn = Nokta(3, 4)\nprint(n.topla(1), n.renk)\n",
            'tür Nokta:\n    x: sayı\n    y: sayı = 2\n    renk: yazı = "mavi"\n    komut topla(k):\n'
            "        ver bu.x + bu.y + k\nn = Nokta(3, 4)\nyazdır n.topla(1), n.renk\n"))

    def test_tahmin_soylenir(self):
        for kod in ("a = 4\nb = 5\nyazdır a  b\n", "n <= 3 iken:\n    n = n + 1\nyazdır n\n",
                    'a = 0\nb = 0\npencere "O":\n    düğme "A":\n        tıklanınca:\n            a = a + 1\n        tıklanınca:\n'
                    '            b = b + 1\n    yazı "{a} {b}"\n'):
            with self.subTest(kod):
                r = duzelt(kod)
                self.assertTrue(any("tahmin" in u["baslik"] for u in r["rapor"]["uyarilar"]), r["rapor"])


class TrpyTuretme(TrpyTyd):
    ARABA = ('tür Araba:\n    marka: yazı\n    kapı: sayı = 4\n    komut anlat():\n        ver bu.marka + " " + yazıya(bu.kapı)\n')

    def cikti(self, kod):
        return self.calistir("içe_aktar araba\n" + kod, araba=self.ARABA)[0]

    def test_trpy_sinifi_turden_turer(self):
        self.assertEqual(self.cikti("sınıf Taksi(araba.Araba):\n    geç\nt = Taksi('T', 2)\nyazdır(t.anlat(), t)\n").split("\n")[0],
                         'T 2 Taksi(marka: "T", kapı: 2)')
        self.assertEqual(self.cikti(
            "sınıf Taksi(araba.Araba):\n    fonksiyon __başlat__(kendisi, m):\n        süper().__başlat__(m, 3)\n"
            "        kendisi.ücret = 5\n    fonksiyon anlat(kendisi):\n"
            "        döndür 'Taksi ' + süper().anlat() + ' ' + str(kendisi.ücret)\nyazdır(Taksi('T').anlat())\n").split("\n")[0],
            "Taksi T 3 5")

    def test_turu_kurmayan_sinif_anlatilir(self):
        c = self.cikti("sınıf Taksi(araba.Araba):\n    fonksiyon __başlat__(kendisi, m):\n        kendisi.ücret = 5\n"
                       "t = Taksi('T')\nyazdır(t.kapı)\n")
        self.assertIn('"kapı" daha değer almadı', c)
        self.assertIn("süper().__başlat__", c)

    def test_olmayan_alanin_adi_yazildigi_gibi(self):
        for satir in ("yazdır(a.puan)", "a.puan = 5"):
            c = self.cikti(f"a = araba.Araba('T')\n{satir}\n")
            self.assertIn('"puan"', c)
            self.assertNotIn("score", c)
        self.assertIn("marka, kapı, anlat", self.cikti("a = araba.Araba('T')\nyazdır(a.puan)\n"))


for _ad in [a for a in dir(TrpyTyd) if a.startswith("test_")]:
    setattr(TrpyTuretme, _ad, None)                  # üst sınıfın testleri burada yeniden çalışmasın
del TrpyTyd


if __name__ == "__main__":
    unittest.main()
