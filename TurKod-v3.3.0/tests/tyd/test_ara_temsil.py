"""Ara temsil (JSON) ve TYD oynatıcısıyla eşlik.

`tyd_oynatici/test/ornekler.json`: aynı programların ara temsili ve Python
hedefindeki çıktısı. Dart tarafı (yorumlayici_test.dart) aynı çıktıyı vermelidir.
Dosyayı yenilemek için: python tests/tyd/test_ara_temsil.py yenile
"""
import contextlib
import io
import json
import os
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.tyd import calisma  # noqa: E402,F401
from turkod_ide.tyd.ara_temsil import ara_temsil  # noqa: E402
from turkod_ide.tyd.cozumleyici import cozumle  # noqa: E402
from turkod_ide.tyd.denetci import denetle  # noqa: E402
from turkod_ide.tyd.uretici import pythona  # noqa: E402

ORNEKLER_DOSYASI = os.path.join(KOK, "tyd_oynatici", "test", "ornekler.json")

PROGRAMLAR = {
    "temel": 'puan = 0\nhesapla iki_kat = puan * 2\n\nkomut selamla(ad):\n'
             '    ver "Merhaba " + ad\n\n3 kez tekrarla:\n    puan = puan + 1\n\n'
             'eğer iki_kat = 6:\n    yazdır selamla("Ayşe"), "İki katı: " + iki_kat\n'
             'değilse:\n    yazdır "Beklenmedik"\n\naralık(1, 3) içindeki her sayı için:\n'
             '    yazdır sayı * 10\n',
    "sayilar": "yazdır 7 / 2, 4 / 2, 0.1 + 0.2, 10 % 3, 2 * 3, 1 / 3, -5 + 2\n"
               "yazdır yuvarla(2.5), yuvarla(3.14159, 2), mutlak(-4), 1000000 * 1000000\n",
    "liste": 'l = liste(3, 1, 2)\nl.sırala()\nl.ekle(9)\n'
             'yazdır l, l.öğe(1), uzunluk(l), l.içerir(2), doğru, yok\n'
             'yazdır en_büyük(l), en_küçük(4, 2, 8), toplam(l), liste("a", 1) + liste(2)\n',
    "yazi": 'yazdır "ılık".büyük(), "İZMİR".küçük(), "a b  c".böl(), "x-y".böl("-")\n'
            'yazdır "  boş  ".kırp(), "elma".değiştir("e", "E"), "kalem".içerir("ale")\n'
            'yazdır sayıya("3,5") + 1, yazıya(12) + "!", "Puan: " + 3\n',
    "dongu": "i = 0\ni < 10 iken:\n    i = i + 1\n    eğer i = 2:\n        sonraki\n"
             "    eğer i > 4:\n        dur\n    yazdır i\n",
    "komut": "puan = 0\nkomut artır(n = 1):\n    puan = puan + n\n    gecici = 1\n"
             "artır()\nartır(5)\nyazdır puan\n"
             "komut fakt(n):\n    eğer n <= 1:\n        ver 1\n    ver n * fakt(n - 1)\n"
             "yazdır fakt(10)\n",
    # ver, dur ve sonraki iç içe blokların (eğer, dene, olmazsa, döngü) hepsinden doğru yere çıkar
    "cikis": 'komut ara(l, aranan):\n    l içindeki her x için:\n        dene:\n'
             '            eğer x = aranan:\n                ver "bulundu " + x\n'
             '            eğer x = 0:\n                hata_ver("sıfır")\n'
             '        olmazsa:\n            ver hata + "!"\n    ver "yok"\n'
             "yazdır ara(liste(3, 1, 2), 1), ara(liste(3, 0, 2), 2), ara(liste(3), 9)\n"
             "t = 0\naralık(1, 4) içindeki her i için:\n    3 kez tekrarla:\n        t = t + 1\n"
             "        dene:\n            eğer i = 2:\n                dur\n"
             "            eğer i = 3:\n                sonraki\n            t = t + 10\n"
             "        olmazsa:\n            t = t + 1000\n    eğer i = 4:\n        dur\n    t = t + 100\n"
             "yazdır t\nkomut boş():\n    2 kez tekrarla:\n        ver\n    yazdır \"buraya gelmez\"\n"
             "yazdır boş()\n",
}


def _cozumle(kaynak):
    agac, t = cozumle(kaynak)
    bilgi, t2 = denetle(agac)
    hatalar = [x for x in t + t2 if x.onem == "hata"]
    assert not hatalar, [str(h) for h in hatalar]
    return agac, bilgi


def python_ciktisi(kaynak):
    agac, bilgi = _cozumle(kaynak)
    cikti = io.StringIO()
    with contextlib.redirect_stdout(cikti):
        exec(compile(pythona(agac, bilgi), "deneme.tyd", "exec"), {"__name__": "__tyd__"})
    return cikti.getvalue()


def ornekler():
    sonuc = {}
    for ad, kaynak in PROGRAMLAR.items():
        agac, bilgi = _cozumle(kaynak)
        sonuc[ad] = {"ir": ara_temsil(agac, bilgi), "cikti": python_ciktisi(kaynak)}
    return sonuc


EKRANLI = '''tema canlı ile vurgu mor
stil başlık:
    boyut 28
    kalın
puan = 0
ad = ""
pencere "Sayaç" ile genişlik 420:
    yazı "Merhaba " + ad ile stil başlık, renk sarı
    giriş ad ile ipucu "Adınız"
    satır:
        düğme "Artır":
            tıklanınca:
                puan = puan + 1
    eğer puan >= 5:
        yazı "Harika!"
'''


class AraTemsil(unittest.TestCase):
    def test_ornekler_guncel(self):
        with open(ORNEKLER_DOSYASI, encoding="utf-8") as f:
            kayitli = json.load(f)
        self.assertEqual(kayitli, json.loads(json.dumps(ornekler(), ensure_ascii=False)),
                         "ornekler.json eski: python tests/tyd/test_ara_temsil.py yenile")

    def test_ekran(self):
        agac, bilgi = _cozumle(EKRANLI)
        ir = ara_temsil(agac, bilgi)
        tema, stil, _, _, pencere = ir["govde"]
        self.assertEqual(tema["t"], "tema")
        self.assertEqual(tema["ayarlar"][0]["sabit"], "mor")
        self.assertEqual([a["ad"] for a in stil["ayarlar"]], ["boyut", "kalın"])
        self.assertEqual(pencere["ayarlar"][0]["deger"]["v"], 420)
        yazi, giris, satir, eger = pencere["govde"]
        self.assertEqual(yazi["ayarlar"][0]["sabit"], "başlık")
        self.assertEqual(giris["bag"], "ad")
        dugme = satir["cocuklar"][0]
        self.assertEqual(dugme["olaylar"]["tıklanınca"][0]["t"], "atama")
        self.assertEqual(eger["t"], "eğer")
        self.assertIn("puan", ir["program"])

    def test_ekran_denetimi(self):
        def kodlar(k):
            a, t = cozumle(k)
            _, t2 = denetle(a)
            return [x.kod for x in t + t2 if x.onem == "hata"]
        self.assertIn("TYD0502", kodlar('pencere:\n    dugme "A"\n'))
        self.assertIn("TYD0503", kodlar('pencere:\n    yazı "A" ile boyutt 3\n'))
        self.assertIn("TYD0504", kodlar('pencere:\n    yazı "A" ile renk kirmizi\n'))
        self.assertIn("TYD0505", kodlar('pencere:\n    yazı "A" ile stil yok_stil\n'))
        self.assertIn("TYD0506", kodlar('pencere:\n    yazı "A":\n        değişince:\n'
                                        '            yazdır 1\n'))
        self.assertIn("TYD0507", kodlar('pencere:\n    giriş ad\n'))
        self.assertIn("TYD0525", kodlar('x = 0\npencere:\n    x = 3\n'))
        self.assertIn("TYD0508", kodlar('pencere:\n    yazı "a"\npencere:\n    yazı "b"\n'))
        self.assertIn("TYD0511", kodlar('pencere:\n    yazı "a" ile boyut\n'))
        self.assertIn("TYD0512", kodlar('tema parlak\n'))
        self.assertIn("TYD0513", kodlar('pencere:\n    düğme "a":\n        yazı "b"\n'))
        self.assertIn("TYD0514", kodlar('pencere:\n    yazı "a" ile boyut "büyük"\n'))
        self.assertIn("TYD0509", kodlar('eğer doğru:\n    tema canlı\n'))
        self.assertEqual(kodlar(EKRANLI), [])


if __name__ == "__main__":
    if sys.argv[1:] == ["yenile"]:
        with open(ORNEKLER_DOSYASI, "w", encoding="utf-8", newline="\n") as f:
            json.dump(ornekler(), f, ensure_ascii=False, indent=1)
            f.write("\n")
        print("Yazıldı:", ORNEKLER_DOSYASI)
    else:
        unittest.main()
