"""Pencerenin yeni öğeleri: seçim, kaydırıcı, ilerleme, tablo, sekmeler, menü, ileti, tarih_seç.

Python yolu burada denenir. Aynı programların ara temsili (yorumlayıcı), Dart'a derlenmiş hâli ve
Python'dan beklenen tablolar tyd_oynatici/test/ içine yazılır; pencere_ogeleri_test.dart üç yolu da
aynı adımlarla dener. Yenilemek için: python tests/tyd/test_pencere_ogeleri.py yenile
"""
import json
import os
import re
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from tests.tyd.test_akilli_duzelt import duzelt  # noqa: E402
from tests.tyd.test_pencere_duzeltmeleri import PythonEkrani, _bul, _cozumle  # noqa: E402
from turkod_ide import tyd_araclari  # noqa: E402
from turkod_ide.diller.tyd_dili import _cozumle_denetle  # noqa: E402
from turkod_ide.tyd import arayuz_sozluk as AS, calisma  # noqa: E402
from turkod_ide.tyd.ara_temsil import ara_temsil  # noqa: E402
from turkod_ide.tyd.bicimleyici import bicimlendir  # noqa: E402
from turkod_ide.tyd.dart_uretici import darta  # noqa: E402

DIZIN = os.path.join(KOK, "tyd_oynatici", "test")
ORNEKLER_DOSYASI = os.path.join(DIZIN, "ogeler_ornekleri.json")
DERLENMIS_DOSYASI = os.path.join(DIZIN, "derlenmis_ogeler.dart")

HEPSI = '''tür Kişi:
    ad: yazı
    doğum_yılı: sayı
şehirler = liste("Ankara", "İzmir", "Van")
şehir = ""
yaşlar = liste(7, 8, 9)
yaş = 7
ses = 40
oran = 0.5
açık = yanlış
sıra = 0
sayfa = 1
gün = "05.01.2026"
son = ""
kişiler = liste(Kişi("Ece", 2015), Kişi("Ali", 2014), Kişi("Can", 2016))
pencere "Hepsi" ile genişlik 420, yükseklik 900:
    menü "Dosya":
        seçenek "Yeni" ile kısayol "Ctrl+N":
            tıklanınca:
                son = "yeni"
        seçenek "Sil" ile etkin sıra > 0:
            tıklanınca:
                açık = doğru
    menü "Yardım":
        seçenek "Hakkında"
    yazı "son: {son}"
    seçim şehir ile seçenekler şehirler, etiket "Şehir":
        değişince:
            son = "şehir " + şehir
    seçim yaş ile seçenekler yaşlar, etiket "Yaş"
    yazı "seneye {yaş + 1}"
    kaydırıcı ses ile en_az 0, en_çok 100, adım 5, etiket "Ses":
        değişince:
            son = "ses {ses}"
    kaydırıcı oran ile en_az 0, en_çok 1, adım 0.1, etiket "Oran"
    ilerleme ses ile etiket "Bitti"
    tarih_seç gün ile etiket "Gün"
    tablo kişiler ile başlıklar liste("Ad", "Doğum yılı"), seçilen sıra:
        tıklanınca:
            son = kişiler.öğe(sıra).ad
    sekmeler ile seçilen sayfa:
        sekme "Bir":
            yazı "birinci sayfa"
        sekme "İki":
            yazı "ikinci sayfa"
    ileti açık ile başlık "Silinsin mi?":
        yazı "{kişiler.öğe(sıra).ad} silinecek."
        düğme "Sil":
            tıklanınca:
                kişiler.çıkar(kişiler.öğe(sıra))
                sıra = 0
                açık = yanlış
'''

PROGRAMLAR = {
    "hepsi": HEPSI,
    "uzun_tablo": 'l = liste()\naralık(1, 200) içindeki her n için:\n    l.ekle(liste("Satır " + n, n))\nsayaç = 0\n'
                  'pencere "Uzun":\n    tablo l ile başlıklar liste("Ad", "No")\n    yazı "sayaç {sayaç}"\n'
                  '    düğme "Artır":\n        tıklanınca:\n            sayaç = sayaç + 1\n',
    "genis_tablo": 'l = liste(liste("Çok uzun bir ad soyad yazısı", "Yine çok uzun bir adres yazısı", "Bir de not"))\n'
                   'pencere "Geniş":\n    tablo l ile başlıklar liste("Ad", "Adres", "Not")\n',
    "bagsiz_sekme": 'sayaç = 0\npencere "S":\n    düğme "Artır":\n        tıklanınca:\n            sayaç = sayaç + 1\n'
                    '    eğer sayaç > 0:\n        yazı "üstte yeni"\n    sekmeler:\n        sekme "A":\n            yazı "a içi"\n'
                    '        sekme "Kapalı" ile etkin yanlış:\n            yazı "kapalı içi"\n        sekme "B":\n'
                    '            yazı "b içi {sayaç}"\n',
    "ic_ice": 'm = 0\nbir = doğru\niki = yanlış\nad = ""\npencere "K":\n    düğme "Arkada" ile kısayol "Ctrl+S":\n'
              '        tıklanınca:\n            m = m + 1\n    giriş ad\n    ileti bir ile başlık "Bir":\n        düğme "Aç" ile kısayol "F5":\n'
              '            tıklanınca:\n                iki = doğru\n        ileti iki ile başlık "İki":\n            yazı "içerideki"\n'
              '    düğme "Yeniden":\n        tıklanınca:\n            bir = doğru\n',
    "satirda": 's = ""\nk = 5\ng = ""\nl = liste(1, 2)\npencere "Satır" ile genişlik 360:\n    satır:\n        yazı "Şehir:"\n'
               '        seçim s ile seçenekler liste("a", "b")\n        düğme "Tamam"\n    satır:\n        kaydırıcı k ile en_çok 10\n'
               '        tarih_seç g\n    satır:\n        kutu ile hizala yay:\n            tablo l ile başlıklar liste("Sayı")\n'
               '            sekmeler:\n                sekme "Bir sekme":\n                    ilerleme 30\n'
               '                sekme "Uzun adlı ikinci sekme":\n                    yazı "x"\n'
               '                sekme "Uzun adlı üçüncü sekme":\n                    yazı "x"\n',
    "etkin_degil": 's = "a"\nk = 5\ng = ""\nl = liste(1, 2)\nr = 0\npencere "E":\n    kutu ile etkin yanlış:\n'
                   '        seçim s ile seçenekler liste("a", "b")\n        kaydırıcı k ile en_çok 10\n        tarih_seç g\n'
                   '        tablo l ile seçilen r\n        düğme "x" ile kısayol "F6":\n            tıklanınca:\n                k = 9\n',
    "gorunmez": 'a = doğru\nk = 0\npencere "G":\n    kutu ile görünür yanlış:\n        ileti a:\n            yazı "kutu"\n'
                '        düğme "x" ile kısayol "F6":\n            tıklanınca:\n                k = 9\n',
    "uzun_secim": 's = 60\nl = liste()\naralık(1, 81) içindeki her n için:\n    l.ekle(n)\npencere "U":\n'
                  '    seçim s ile seçenekler l, etiket "Plaka"\n',
    "uzun_yazilar": 's = ""\nl = liste("Telefonun ekranına tek satırda sığması mümkün olmayan uzun bir seçenek", "b")\n'
                    'pencere "U":\n    menü "Dosya":\n        seçenek "Bütün kayıtları yeni bir dosyaya kaydet" ile kısayol "Ctrl+Shift+S"\n'
                    '    menü "Boş"\n    menü "Yardım":\n        seçenek "Hakkında":\n            tıklanınca:\n                s = "b"\n'
                    '    seçim s ile seçenekler l, etiket "Seç"\n',
    "cok_adimli": 's = 5\npencere "K":\n    kaydırıcı s ile en_çok 5000000\n',
    "yanlis_sinir": 'a = sözlük("x": "5")\ns = 5\npencere "K":\n    kaydırıcı s ile en_çok a.al("x")\n',
    # Çok büyük tam sayı ve türü önceden bilinmeyen ayar: üç yolda da (web, ayrı çalışan program, Python) aynı görünür.
    "dev_sayi": 'b = 9007199254740993\ndev = 1\n400 kez tekrarla:\n    dev = dev * 10\nh = liste(b)\nx = 5\na = doğru\n'
                'm = ""\npencere "D":\n    giriş m ile etiket h.öğe(1), ipucu h.öğe(1)\n    ilerleme b\n'
                '    kaydırıcı dev ile en_çok 10\n    kaydırıcı x ile en_çok dev\n    her dev saniyede:\n        x = 6\n'
                '    ileti a ile başlık h.öğe(1):\n        yazı "iç"\n',
    "liste_sinir": 'l = liste(1, liste(2))\ns = 5\npencere "K":\n    kaydırıcı s ile en_çok l.öğe(2)\n',
    "tarih_iso": 'g = "2026-01-31"\npencere "T":\n    tarih_seç g ile etiket "Gün"\n',
    "tarih_zaman": 'kullan tarih\ng = tarih.oluştur(2026, 1, 5, saat: 14, dakika: 30)\npencere "T":\n    tarih_seç g ile etiket "Gün"\n'
                   '    yazı "{g.gün_adı} {g.saat}"\n',
}
_GOVDE = HEPSI.replace("kişiler = liste(", "açık = doğru\nsıra = 1\nkişiler = liste(").replace(
    '    ileti açık', '    satır:\n        düğme "a" ile kısayol "F7"\n    ileti açık')
for _ad, _tema in (("canli", ""), ("canli_sari", "tema canlı ile vurgu sarı\n"), ("rahat", "tema rahat\n"),
                   ("koyu", "tema rahat ile koyu\n")):
    PROGRAMLAR["tema_" + _ad] = _tema + HEPSI
    PROGRAMLAR["tema_kutu_" + _ad] = _tema + _GOVDE

# (satırlar, başlıklar): TYD ifadeleri. Python'un verdiği tablo Dart'ınkiyle aynı olmalı.
TABLOLAR = {
    "listeler": ('liste(liste("Ece", 90), liste("Ali", 7.5), liste("Can"))', 'liste("Ad", "Puan")'),
    "başlıksız": ('liste(liste(1, "a"), liste(2, "b", doğru))', None),
    "sözlük": ('liste(sözlük("ad": "Ece", "doğum yılı": 2015), sözlük("ad": "Ali"))', 'liste("AD", "Doğum Yılı")'),
    "sözlük başlıksız": ('liste(sözlük("ad": "Ece", "puan": 1), sözlük("puan": 2))', None),
    "tür": ('liste(Kişi("Ece", 2015), Kişi("Işıl", 2014.5))', 'liste("Doğum yılı", "Ad")'),
    "tür başlıksız": ('liste(Kişi("Ece", 2015))', None),
    "düz": ('liste("elma", "armut")', 'liste("Meyve")'),
    "boş": ('liste()', 'liste("Ad")'),
    "iç liste": ('liste(liste(liste(1, 2), doğru))', None),
    "fazla": ('liste(liste(1), liste(1, 2, 3))', 'liste("Ad", "Puan")'),
    "yok başlık": ('liste(Kişi("Ece", 1))', 'liste("Ad", "Puanı")'),
    "ondalık ve anahtar": ('liste(sözlük(1: 2.0, "b": 1 / 3), sözlük(1: 1000000 * 1000000, "b": yok))', None),
    "karışık satır": ('liste(liste("a", 1), Kişi("Ece", 2015), sözlük("ad": "Can"), "tek")', 'liste("Ad", "Doğum yılı")'),
    "sözlük içinde liste": ('liste(sözlük("ad": "İnci", "l": liste("x", 1.5)))', 'liste("ad", "L")'),
    "liste değil": ('5', 'liste("Ad")'),
}
_TUR = "tür Kişi:\n    ad: yazı\n    doğum_yılı: sayı\n"


def _tablo_programi(ad):
    satirlar, basliklar = TABLOLAR[ad]
    return f"{_TUR}satırlar = {satirlar}\nbaşlıklar = {basliklar or 'yok'}\n"


def _python_tablosu(ad):
    from turkod_ide.tyd.uretici import pythona
    g = {"__name__": "__tyd__"}
    exec(compile(pythona(*_cozumle(_tablo_programi(ad))), "deneme.tyd", "exec"), g)
    try:
        return calisma._tyd_tablo(g["satırlar"], g["başlıklar"])
    except (TypeError, ValueError) as e:
        return {"hata": calisma._tyd_hata_metni(e)}


def ornekler():
    calisma._EKRAN.update(tema=("canlı", None), stiller={})      # başka testlerin temasından kalan olmasın
    return {
        "programlar": {ad: ara_temsil(*_cozumle(k), hedef="oynatıcı") for ad, k in PROGRAMLAR.items()},
        "tablolar": {ad: {"program": ara_temsil(*_cozumle(_tablo_programi(ad))), "beklenen": _python_tablosu(ad)}
                     for ad in TABLOLAR},
        "python": PythonEkrani(HEPSI).oyna([])[0],
        "python_ileti": PythonEkrani(_GOVDE).oyna([])[0],
    }


def derlenmis():
    d = re.sub(r"import '(ayri_program|cizici|yorumlayici)\.dart';", r"import 'package:tyd_oynatici/\1.dart';",
               darta(*_cozumle(HEPSI)))
    return ("// ignore_for_file: unused_import, no_leading_underscores_for_local_identifiers\n" + d + "\nEkranKaynagi derlenmisEkran() {\n  _program();\n"
            "  return _Ekran();\n}\n\nObject? derlenmisDeger(String ad) => switch (ad) {\n"
            + "".join(f"      '{a}' => {re.search(r'bag: .*?bagAdi: ' + chr(39) + a, d) and _dart_adi(a)},\n"
                      for a in ("şehir", "yaş", "ses", "sıra", "sayfa", "gün", "açık"))
            + "      _ => null,\n    };\n")


def _dart_adi(ad):
    from turkod_ide.tyd.dart_uretici import _kodla
    return "v_" + _kodla(ad)


def _hatalar(kod, onem="hata"):
    return [(t.satir, t.kod) for t in _cozumle_denetle(kod, None)[2] if onem is None or t.onem == onem]


ON = 'a = 0\ns = ""\nb = yanlış\nl = liste("x", "y")\npencere "P":\n'


def _ic(govde):
    return ON + "".join(f"    {x}\n" for x in govde.split("\n"))


class PythonYolu(unittest.TestCase):
    def oyna(self, *adimlar, kaynak=HEPSI):
        p = PythonEkrani(kaynak)
        return p, p.oyna(list(adimlar))

    def setUp(self):
        from turkod_ide.tyd.kitaplik import standart
        sys.modules.setdefault("_tyd_standart", standart)

    @staticmethod
    def bag(oge, deger, sira=0):
        return lambda e: {"bag": _bul(e, oge)[sira]["k"], "deger": deger}

    @staticmethod
    def olay(oge, ad="tıklanınca", sira=0):
        return lambda e: {"olay": _bul(e, oge)[sira]["k"], "ad": ad}

    def test_ogeler_oynaticiya_hazir_gider(self):
        _p, e = self.oyna()
        self.assertEqual(_bul(e[0], "seçim")[0]["ayarlar"]["seçenekler"], ["Ankara", "İzmir", "Van"])
        self.assertEqual(_bul(e[0], "kaydırıcı")[0]["deger"], 40)
        self.assertEqual(_bul(e[0], "tablo")[0]["deger"], {
            "basliklar": ["Ad", "Doğum yılı"], "sayilar": [False, True],
            "satirlar": [["Ece", "2015"], ["Ali", "2014"], ["Can", "2016"]]})
        self.assertEqual([_bul(e[0], x)[0]["bagAdi"] for x in ("tablo", "sekmeler", "ileti")], ["sıra", "sayfa", "açık"])

    def test_secim_secenegin_turunu_korur(self):
        p, e = self.oyna(self.bag("seçim", "İzmir"), self.olay("seçim", "değişince"), self.bag("seçim", "9", 1))
        self.assertEqual((p.g["şehir"], p.g["yaş"], p.g["son"]), ("İzmir", 9, "şehir İzmir"))
        self.assertIn("seneye 10", [o["deger"] for o in _bul(e[-1], "yazı")])

    def test_kaydirici_ve_geri_bildirim(self):
        p, e = self.oyna(self.bag("kaydırıcı", 55), self.bag("kaydırıcı", 0.3, 1))
        self.assertEqual((p.g["ses"], p.g["oran"]), (55, 0.3))
        self.assertEqual([o.get("yazılan") for o in _bul(e[-1], "kaydırıcı")], ["55", "0.3"])

    def test_tablo_satiri_ve_ileti(self):
        p, e = self.oyna(self.bag("tablo", 2), self.olay("tablo"), self.olay("seçenek", sira=1),
                         self.olay("düğme"))
        self.assertEqual(p.g["son"], "Ali")
        # Kapalı kutunun içi hesaplanmaz: sıra 0 iken kişiler.öğe(sıra) hata vermez.
        self.assertEqual([len(_bul(x, "ileti")[0]["cocuklar"]) for x in e], [0, 0, 0, 2, 0])
        self.assertEqual([len(_bul(x, "tablo")[0]["deger"]["satirlar"]) for x in e], [3, 3, 3, 3, 2])
        p, _e = self.oyna(self.bag("tablo", 1), self.olay("seçenek", sira=1), self.bag("ileti", False))
        self.assertIs(p.g["açık"], False)

    def test_tarih_kendi_turunde_kalir(self):
        p, _e = self.oyna(self.bag("tarih_seç", "28.02.2026"))
        self.assertEqual(p.g["gün"], "28.02.2026")
        p, e = self.oyna(self.bag("tarih_seç", "07.01.2026 14:30"), kaynak=PROGRAMLAR["tarih_zaman"])
        self.assertEqual(calisma._tyd_yazi(p.g["g"]), "07.01.2026 14:30")
        self.assertEqual(_bul(e[-1], "yazı")[0]["deger"], "Çarşamba 14")

    def test_yanlis_deger_ogenin_satiriyla_soylenir(self):
        import contextlib
        import io
        for govde, ileti in (("ilerleme x()", "ilerleme bir sayı ister; burada yazı var."),
                             ("tablo x()", "tablo bir liste ister; burada yazı var."),
                             ("seçim s ile seçenekler x()", "seçenekler bir liste ister; burada yazı var.")):
            kod = 's = ""\nkomut x():\n    ver liste("a", 1).öğe(1)\npencere "P":\n    ' + govde + "\n"
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                p = PythonEkrani(kod)
                with self.assertRaises(IndexError):      # hiç ekran gönderilmedi
                    p.oyna([])
            self.assertIn(f"Hata (5. satır): {ileti}", err.getvalue())

    def test_kitapliktaki_oge(self):
        """Kitaplığın öğesindeki kaydırıcı kitaplığın değerine bağlanır (Dart yolunda da)."""
        import tempfile
        with tempfile.TemporaryDirectory() as k:
            with open(os.path.join(k, "kit.tyd"), "w", encoding="utf-8") as f:
                f.write("ses = 5\nl = liste(1, 2)\nsıra = 0\nöğe Ses():\n    kaydırıcı ses\n    tablo l ile seçilen sıra\n")
            agac, bilgi = _cozumle('kullan "kit.tyd"\npencere:\n    kit.Ses()\n', k)
            bilgi.dizin = k
            metin = json.dumps(ara_temsil(agac, bilgi, os.path.join(k, "a.tyd")), ensure_ascii=False)
            self.assertIn('"bag": "kit.ses"', metin)
            self.assertIn('"bag": "kit.sıra"', metin)


class Denetim(unittest.TestCase):
    def test_dogru_programlar(self):
        for ad, kod in PROGRAMLAR.items():
            with self.subTest(ad):
                self.assertEqual(_hatalar(kod, None), [])

    def test_gunluk_sozcukler_deger_adi_kalir(self):
        kod = ('menü = 2\ntablo = liste(1, 2)\nseçim = "a"\nileti = "b"\nsekme = 3\nkaydırıcı = 1\nseçenekler = 4\n'
               'başlık = "x"\nadım = 5\ntür Menü:\n    tablo: sayı = 1\nöğe tablo2(seçenek):\n    yazı seçenek\n'
               'komut sekmeler(ileti):\n    ver ileti\npencere başlık:\n    tablo içindeki her menü için:\n        yazı menü\n'
               '    menü kez tekrarla:\n        yazı seçim + ileti\n    menü + 1 kez tekrarla:\n        tablo2(sekme)\n'
               '    tablo.ters() içindeki her n için:\n        yazı "{n} {sekmeler(adım)} {seçenekler} {kaydırıcı}"\n')
        self.assertEqual([k for _s, k in _hatalar(kod)], [])

    def test_kendi_ogesi_ayni_adli(self):
        kod = 'öğe tablo(ad):\n    yazı ad\npencere "P":\n    tablo("a")\n    tablo("b"):\n        yazı "c"\n'
        self.assertEqual(_hatalar(kod), [])
        self.assertEqual([o["ad"] for o in PythonEkrani(kod).oyna([])[0]["ogeler"]], ["yazı", "yazı"])

    def test_yanlislar(self):
        for govde, beklenen in (
                ("seçim s", [(6, "TYD0560")]),
                ('seçim s ile seçenekler "a"', [(6, "TYD0514")]),
                ("seçim yeni ile seçenekler l", [(6, "TYD0507")]),
                ("kaydırıcı s", [(6, "TYD0567")]),
                ("kaydırıcı a ile en_az 5, en_çok 5", [(6, "TYD0564")]),
                ("kaydırıcı a ile adım 0", [(6, "TYD0566")]),
                ('ilerleme "4"', [(6, "TYD0568")]),
                ("ilerleme s", [(6, "TYD0568")]),
                ("ilerleme", [(6, "TYD0569")]),
                ("tablo a", [(6, "TYD0568")]),
                ("tablo l ile seçilen 3", [(6, "TYD0565")]),
                ("tablo l ile seçilen s", [(6, "TYD0567")]),
                ("tablo l ile seçilen yeni", [(6, "TYD0507")]),
                ('sekme "a":\n    yazı "x"', [(6, "TYD0561")]),
                ('sekmeler:\n    yazı "x"', [(7, "TYD0562")]),
                ('kutu:\n    menü "A":\n        seçenek "x"', [(7, "TYD0561")]),
                ('menü "A":\n    düğme "x"', [(7, "TYD0562")]),
                ('seçenek "x"', [(6, "TYD0561")]),
                ('düğme "x" ile kısayol "N"', [(6, "TYD0563")]),
                ('düğme "x" ile kısayol "Alt+N"', [(6, "TYD0563")]),
                ('seçim s ile seçenekler l:\n    tıklanınca:\n        a = 1', [(7, "TYD0506")]),
                ('tablo l:\n    yazı "x"', [(7, "TYD0513")]),
                ("ileti yeni:\n    yazı \"x\"", [(6, "TYD0507")])):
            with self.subTest(govde):
                self.assertEqual(_hatalar(_ic(govde)), beklenen)

    def test_bilgiler(self):
        iki = 'düğme "x" ile kısayol "F5"\ndüğme "y" ile kısayol "f5"'
        self.assertEqual(_hatalar(_ic(iki), None), [(7, "TYD0960")])
        kollar = 'eğer a > 1:\n    düğme "x" ile kısayol "F5"\ndeğilse:\n    düğme "y" ile kısayol "F5"'
        self.assertEqual(_hatalar(_ic(kollar), None), [])

    def test_secimin_degeri_her_turden_olur(self):
        kod = ('tür K:\n    ad: yazı\nb = doğru\nn = yok\nk = K("a")\ng = yok\npencere "P":\n    seçim b ile seçenekler liste(doğru, yanlış)\n'
               '    seçim n ile seçenekler liste(K("a"))\n    seçim k ile seçenekler liste(K("a"))\n    tarih_seç g\n')
        self.assertEqual(_hatalar(kod, None), [])
        self.assertEqual(_hatalar(kod.replace("n = yok", "n = liste()").replace("g = yok", "g = 5"), None),
                         [(9, "TYD0928"), (11, "TYD0928")])

    def test_yazi_verilen_ileti_kendi_ornegini_gosterir(self):
        t = _cozumle_denetle(_ic('ileti "Merhaba"'), None)[2]
        self.assertEqual([x.kod for x in t], ["TYD0515"])
        self.assertIn(AS.ORNEKLER["ileti"], t[0].metin())

    def test_stil_ogeye_ozgu_ayari_almaz(self):
        self.assertEqual(_hatalar('stil x:\n    seçenekler liste(1)\n'), [(2, "TYD0503")])

    def test_baska_dildeki_ad(self):
        for ad, oge in (("ComboBox", "seçim"), ("slider", "kaydırıcı"), ("açılır_liste", "seçim"), ("progressbar", "ilerleme")):
            t = [x for x in _cozumle_denetle(_ic(f"{ad} s"), None)[2] if x.kod == "TYD0502"]
            self.assertIn(AS.ORNEKLER[oge], t[0].metin())

    def test_iletiler_turkce_ve_dolu(self):
        for ad in AS.YAYGIN_OGELER:
            self.assertTrue(AS.ORNEKLER[ad].startswith(ad))
            self.assertIn(ad, tyd_araclari.OGE_ACIKLAMALARI)
        for ad, v in AS.OGELER.items():
            self.assertIn(ad, tyd_araclari.OGE_ACIKLAMALARI)
            for a in v[2]:
                self.assertIn(a, tyd_araclari.AYAR_ACIKLAMALARI)


class AkilliDuzelt(unittest.TestCase):
    def test_sik_yanlislar(self):
        for once, sonra in (
                ("combobox s ile options l", "seçim s ile seçenekler l"),
                ("slider a ile min 0, max 10", "kaydırıcı a ile en_az 0, en_çok 10"),
                ("progressbar a", "ilerleme a"),
                ("table l", "tablo l"),
                ("dropdown s ile seçenekler l", "seçim s ile seçenekler l"),
                ('tabs:\n    tab "A":\n        yazı "x"', 'sekmeler:\n    sekme "A":\n        yazı "x"'),
                ('menu "A":\n    secenek "b"', 'menü "A":\n    seçenek "b"'),
                ("kaydırıcı a ile en_az 0 en_çok 5", "kaydırıcı a ile en_az 0, en_çok 5"),
                ("kaydırıcı a ile en az 0, en çok 10", "kaydırıcı a ile en_az 0, en_çok 10"),
                ("seçim s seçenekler l", "seçim s ile seçenekler l"),
                ('seçim s ile seçenekler "a", "b"', 'seçim s ile seçenekler liste("a", "b")'),
                ('seçim s:\n    seçenek "a"\n    seçenek "b"', 'seçim s ile seçenekler liste("a", "b")'),
                ("düğme \"x\" ile kısayol Ctrl+S", 'düğme "x" ile kısayol "Ctrl+S"'),
                ("düğme \"x\" ile kısayol \"control-shift-s\"", 'düğme "x" ile kısayol "Ctrl+Shift+S"'),
                ("tablo l:\ntıklanınca:\n    a = 1", "tablo l:\n    tıklanınca:\n        a = 1")):
            with self.subTest(once):
                self.assertEqual(duzelt(_ic(once))["kod"], _ic(sonra))

    def test_baslangic_degeri(self):
        for oge, ilk in (("seçim yeni ile seçenekler l", '""'), ("kaydırıcı yeni", "0"), ("tarih_seç yeni", '""'),
                         ('ileti yeni:\n    yazı "x"', "yanlış"), ("tablo l ile seçilen yeni", "0")):
            self.assertEqual(duzelt(_ic(oge))["kod"], f"yeni = {ilk}\n" + _ic(oge))
        self.assertEqual(duzelt(_ic("kaydırıcı s"))["kod"], _ic("kaydırıcı s").replace('s = ""', "s = 0"))

    def test_gunluk_sozcukler_deger_adi_sayilir(self):
        for ad in ("tablo", "menü", "seçim", "ileti", "adım", "başlık", "seçenekler"):
            for once in (f"{ad} 5\n", f"int {ad} = 5;\n", f"{ad}: 5\n"):
                with self.subTest(once):
                    self.assertEqual(duzelt(f"{once}yazdır {ad}\n")["kod"], f"{ad} = 5\nyazdır {ad}\n")

    def test_dogru_programa_dokunmaz(self):
        for ad in ("hepsi", "ic_ice", "satirda"):
            self.assertEqual(duzelt(PROGRAMLAR[ad])["kod"], PROGRAMLAR[ad])


class Araclar(unittest.TestCase):
    def test_bicimleyici(self):
        for ad in ("hepsi", "ic_ice", "satirda"):
            self.assertEqual(bicimlendir(PROGRAMLAR[ad]).rstrip("\n"), PROGRAMLAR[ad].rstrip("\n"))

    def test_bicimleyici_eksi_isareti(self):
        kod = ('a = 5\npencere "P":\n    ilerleme -a\n    kaydırıcı a ile en_az -10, en_çok a - 1\n'
               '    a - 1 kez tekrarla:\n        yazı a - 1 ile boyut -a\n')
        self.assertEqual(bicimlendir(kod), kod)
        self.assertEqual(bicimlendir(kod.replace("-a", "- a").replace("-10", "- 10")), kod)

    def test_ayar_tamamlama(self):
        r = tyd_araclari.tamamlama_onerileri("", HEPSI, "    kaydırıcı ses ile en_az 0, ", 30)
        adlar = [x["kelime"] for x in r["oneriler"]]
        self.assertEqual(adlar[:3], ["en_çok", "adım", "etiket"])

    def test_oge_tamamlama_ve_aciklama(self):
        satir = HEPSI.split("\n").index('    ilerleme ses ile etiket "Bitti"') + 1
        adlar = [x["kelime"] for x in tyd_araclari.tamamlama_onerileri("ka", HEPSI, "    ka", satir)["oneriler"]]
        self.assertIn("kaydırıcı", adlar)
        a = tyd_araclari.kelime_aciklamasi("tablo", HEPSI, HEPSI[:HEPSI.index("    tablo")].count("\n") + 1, 5)
        self.assertIn("satır", a["aciklama"])

    def test_yeniden_adlandirma(self):
        satir = HEPSI[:HEPSI.index("sıra = 0")].count("\n") + 1
        r = tyd_araclari.ad_degistir(HEPSI, "sıra", "no", satir, 1)
        self.assertTrue(r["ok"], r)
        self.assertIn("seçilen no:", r["kod"])

    def test_web_tarayicinin_kisayolu(self):
        from turkod_ide.tyd_web import tarayici_kisayollari
        self.assertEqual(tarayici_kisayollari(_cozumle(HEPSI)[0]), ["Ctrl+N"])

    def test_exe_projesinde_eksik_dart_dosyasi_yok(self):
        """Üretilen programın ve oynatıcının içe aktardığı her yerel dosya derleme klasörüne konur."""
        import tempfile
        from turkod_ide import tyd_exe
        agac, bilgi = _cozumle(HEPSI)
        for hedef in ("windows", "linux", "macos"):
            with tempfile.TemporaryDirectory() as k:
                try:
                    tyd_exe._proje_hazirla(k, os.path.join(KOK, "tyd_oynatici"), hedef, darta(agac, bilgi),
                                           "deneme", agac, None)
                except FileNotFoundError as e:
                    self.fail(f"{hedef}: {e}")
                lib = os.path.join(k, "lib")
                for d in os.listdir(lib):
                    with open(os.path.join(lib, d), encoding="utf-8") as f:
                        for ad in re.findall(r"^(?:import|part) '([\w/.]+\.dart)'", f.read(), re.M):
                            self.assertTrue(os.path.isfile(os.path.join(lib, ad)), f"{hedef}: {d} → {ad}")

    def test_sablon_dosyalari(self):
        """Yeni Dart dosyası EXE ve web şablonuna da konur."""
        with open(os.path.join(KOK, "tools", "tyd_sablon_kopyala.py"), encoding="utf-8") as f:
            self.assertIn("lib/cizici_ogeler.dart", f.read())


class Ornekler(unittest.TestCase):
    def test_guncel(self):
        with open(ORNEKLER_DOSYASI, encoding="utf-8") as f:
            self.assertEqual(json.load(f), json.loads(json.dumps(ornekler(), ensure_ascii=False)),
                             "eski: python tests/tyd/test_pencere_ogeleri.py yenile")
        with open(DERLENMIS_DOSYASI, encoding="utf-8") as f:
            self.assertEqual(f.read(), derlenmis())


if __name__ == "__main__":
    if sys.argv[1:] == ["yenile"]:
        metin, dart = json.dumps(ornekler(), ensure_ascii=False, indent=1) + "\n", derlenmis()
        for yol, x in ((ORNEKLER_DOSYASI, metin), (DERLENMIS_DOSYASI, dart)):
            with open(yol, "w", encoding="utf-8", newline="\n") as f:
                f.write(x)
            print("Yazıldı:", yol)
    else:
        unittest.main()
