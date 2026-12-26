"""Pencere düzeltmeleri: öğelerin kalıcı kimliği, sayı tutan değere bağlı yazı kutusu.

`tyd_oynatici/test/pencere_ornekleri.json`: aynı programların ara temsili; oynatıcı tarafını
tyd_oynatici/test/pencere_test.dart dener. Yenilemek için:
python tests/tyd/test_pencere_duzeltmeleri.py yenile
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.tyd import calisma  # noqa: E402
from turkod_ide.tyd.ara_temsil import ara_temsil  # noqa: E402
from turkod_ide.tyd.cozumleyici import cozumle  # noqa: E402
from turkod_ide.tyd.dart_uretici import darta  # noqa: E402
from turkod_ide.tyd.denetci import denetle  # noqa: E402
from turkod_ide.tyd.uretici import pythona  # noqa: E402

ORNEKLER_DOSYASI = os.path.join(KOK, "tyd_oynatici", "test", "pencere_ornekleri.json")

PROGRAMLAR = {
    "odak": 'şehir = ""\npencere "Kayıt":\n    eğer şehir = "":\n        yazı "Şehrini de yaz"\n'
            '    giriş şehir\n',
    "iki_kutu": 'ad = ""\nşehir = ""\npencere "Kayıt":\n    giriş ad\n    eğer ad = "":\n'
                '        yazı "Adını yaz"\n    değilse eğer şehir = "":\n        yazı "Şehrini yaz"\n'
                '        yazı "Sonra bitti"\n    giriş şehir\n',
    # Kullanıcı bir harf yazınca kutunun üstündeki satır sayısı değişir.
    "dongu": 'ad = ""\npencere "Döngü":\n    3 kez tekrarla:\n        yazı "bas"\n'
             '    aralık(1, uzunluk(ad) + 1) içindeki her n için:\n        eğer n > uzunluk(ad):\n'
             '            yazı "son {n}"\n        kutu:\n            eğer ad = "":\n'
             '                yazı "boş"\n            giriş ad ile ipucu "k{n}"\n    düğme "Alt"\n',
    "kendi_ogen": 'ad = ""\nşehir = ""\nöğe Soru(başlık):\n    kutu:\n        eğer ad = "":\n'
                  '            yazı "boş"\n        yazı başlık\n        içerik\n\n'
                  'pencere "Öğe":\n    eğer şehir = "":\n        Soru("Fazladan")\n'
                  '    Soru("Adın"):\n        giriş ad\n    Soru("Şehrin"):\n        giriş şehir\n',
    "iki_kol": 'ad = ""\npencere "Kol":\n    eğer ad = "":\n        yazı "Boş"\n'
               '        giriş ad ile ipucu "Adın"\n    değilse:\n        giriş ad\n',
    "adimlar": 'adım = 1\nad = ""\nşehir = ""\npencere "Adım":\n    eğer adım = 1:\n        giriş ad\n'
               '    değilse:\n        giriş şehir\n    düğme "İleri":\n        tıklanınca:\n'
               '            adım = 2\n',
    "kol_gecisi": 'açık = yanlış\npencere "Geçiş":\n    eğer açık:\n        yazı "Açık" ile canlandır\n'
                  '    değilse:\n        yazı "Kapalı" ile canlandır\n    düğme "Değiştir":\n'
                  '        tıklanınca:\n            açık = değil açık\n',
    "sayi": 'yaş = 5\npencere "Yaş":\n    giriş yaş\n    yazı "Seneye: " + (yaş + 1)\n'
            '    düğme "Büyüt":\n        tıklanınca:\n            yaş = yaş + 1\n',
    "gonder": 'yeni = ""\nşeyler = liste()\npencere "Liste":\n    giriş yeni:\n        gönderilince:\n'
              '            şeyler.ekle(yeni)\n            yeni = ""\n    yazı "Sayı: " + uzunluk(şeyler)\n',
    "buyut": 'ad = ""\nyaş = 5\npencere "Büyüt":\n    giriş ad:\n        değişince:\n'
             '            ad = ad.büyük()\n    giriş yaş:\n        değişince:\n            eğer yaş > 99:\n'
             '                yaş = 99\n',
    "sinir": 'yaş = 5\nad = ""\npencere "Sınır":\n    giriş yaş:\n        değişince:\n'
             '            eğer yaş > 99:\n                yaş = 99\n    giriş ad:\n        değişince:\n'
             '            eğer uzunluk(ad) > 5:\n                ad = ad.parça(1, 5)\n',
    "bolme": 'a = 10\nb = 2\npencere "Böl":\n    giriş b\n    yazı "{a / b}"\n',
    "yazi_bagi": 'yaş = "5"\npencere "Yaş":\n    giriş yaş\n    yazı "Kutuda: " + yaş + "!"\n',
    "kaydir": 'pencere "Kaydır" ile genişlik 360, yükseklik 400:\n'
              '    kutu ile yükseklik 200, kaydır:\n        aralık(1, 30) içindeki her n için:\n'
              '            yazı "Satır " + n\n    sütun ile yükseklik 100, kaydır:\n'
              '        aralık(1, 30) içindeki her n için:\n            yazı "Sütun " + n\n',
    "etkin": 'm = 0\npencere "E":\n    kutu ile etkin yanlış:\n        tıklanınca:\n'
             '            m = m + 10\n        yazı "KUTU"\n        düğme "İÇ":\n            tıklanınca:\n'
             '                m = m + 100\n        satır:\n            yazı "DERİN":\n'
             '                tıklanınca:\n                    m = m + 1000\n'
             '    yazı "YAZI" ile etkin yanlış:\n        tıklanınca:\n            m = m + 1\n'
             '    yazı "AÇIK" ile etkin m < 5:\n        tıklanınca:\n            m = m + 5\n',
    "gunler": 'gün = ""\npencere "Gün" ile genişlik 420:\n    satır:\n'
              + "".join(f'        düğme "{g}":\n            tıklanınca:\n                gün = "{g}"\n'
                        for g in ("Pazartesi", "Salı", "Çarşamba", "Perşembe"))
              + '    yazı "Seçilen: {gün}"\n',
    "uzun_yazi": 'k = yanlış\nad = ""\npencere "Uzun":\n    satır:\n        yazı "Not:"\n'
                 '        yazı "Bu cümle pencereye sığmayacak kadar uzun olduğu için alt satıra bölünmeli '
                 've bütünü okunmalı"\n        düğme "Sil"\n    satır:\n'
                 '        yazı "Bu soru da kutuya yer bırakmayacak kadar uzun yazılmış"\n        giriş ad\n'
                 '    onay k ile etiket "Bu onayın adı da pencereye sığmayacak kadar uzun yazılmış bir ad"\n',
    "sigan_satir": 'ad = ""\npencere "Sığan":\n    satır:\n        yazı "Ad:"\n        giriş ad\n'
                   '        düğme "Ekle"\n    satır ile hizala yay, boşluk 20:\n        düğme "a"\n'
                   '        düğme "b"\n    satır:\n        yazı "x"\n        yazı "y"\n',
    "ic_ice_satir": 'ad = ""\npencere "İ":\n    satır:\n        kutu:\n            satır:\n'
                    '                yazı "Ad:"\n                giriş ad\n        kutu:\n'
                    '            düğme "Ekle"\n',
    "kaydir_satir": 'ad = ""\npencere "K":\n    satır ile kaydır:\n        giriş ad\n        düğme "Ekle"\n',
    "renkler": 'pencere "Renkler":\n    düğme "sarı" ile arka sarı\n    düğme "lacivert" ile arka lacivert\n'
               '    düğme "seçtim" ile arka sarı, renk beyaz\n    düğme "düz"\n'
               '    düğme "yeşil" ile arka yeşil\n    yazı "zeminli" ile arka sarı\n'
               '    kutu ile arka beyaz:\n        yazı "içeride"\n        yazı "pembe" ile renk pembe\n'
               '    yazı "dışarıda"\n',
    # Renkli kutunun içindeki saydam öğeler, kendi zemini olan giriş ve kutu.
    "ic_zemin": 'ad = "Ece"\npencere "Zemin":\n    kutu ile arka beyaz:\n        düğme "saydam" ile arka şeffaf\n'
                '        yazı "yazı" ile arka şeffaf\n    kutu ile arka lacivert:\n        yazı "koyuda"\n'
                '        giriş ad\n        kutu:\n            yazı "iç kutu"\n',
    "dugme_sekme": 'a = 0\nb = 0\nk = yanlış\npencere "Sekme":\n    kutu:\n        tıklanınca:\n'
                   '            a = a + 1\n        düğme "İç":\n            tıklanınca:\n'
                   '                b = b + 1\n        onay k ile etiket "Onay"\n    düğme "Son":\n'
                   '        tıklanınca:\n            b = b + 10\n',
    "klavye": 'm = 0\nk = yanlış\nad = ""\npencere "P":\n    onay k ile etiket "Onay"\n'
              '    yazı "Tıklanan yazı":\n        tıklanınca:\n            m = m + 1\n'
              '    kutu:\n        tıklanınca:\n            m = m + 10\n        yazı "Kutum"\n        giriş ad\n'
              '    yazı "Düz yazı"\n    yazı "Sayaç {m}" ile canlandır:\n        tıklanınca:\n'
              '            m = m + 100\n',
    "rahat": 'ad = ""\ntema canlı ile rahat\npencere "R":\n    kutu:\n        yazı "ayarsız yazı"\n'
             '        giriş ad\n    yazı "küçük" ile boyut 12\n    düğme "büyük" ile boyut 28\n',
}
_TONLAR = 'pencere "T":\n' + "".join(f'    yazı "{r}" ile renk {r}\n' for r in (
    "kırmızı", "turuncu", "sarı", "yeşil", "turkuaz", "mavi", "lacivert", "mor", "pembe", "kahverengi", "gri")) \
    + '    yazı "kod" ile renk "#8E24AA"\n    yazı "beyaz" ile renk beyaz\n'
PROGRAMLAR["tonlar"] = _TONLAR
PROGRAMLAR["tonlar_acik"] = "tema rahat\n" + _TONLAR
PROGRAMLAR["yay"] = ('ad = ""\npencere "Y":\n    satır:\n        kutu ile hizala yay:\n            düğme "Uzun bir düğme"\n'
                     '            düğme "Kısa"\n            giriş ad\n        sütun ile hizala yay:\n            sütun ile hizala yay:\n'
                     '                düğme "Sağdaki uzun"\n                düğme "Az"\n    kutu ile hizala yay:\n        düğme "Bütün en"\n')
PROGRAMLAR["ic_zemin_rahat"] = "tema rahat\n" + PROGRAMLAR["ic_zemin"]
PROGRAMLAR["ic_zemin_canli_rahat"] = ("tema canlı ile rahat\n"
                                      + PROGRAMLAR["ic_zemin"].replace("lacivert", "mavi"))
PROGRAMLAR["ic_zemin_koyu"] = "tema rahat ile koyu\n" + PROGRAMLAR["ic_zemin"].replace("lacivert", "sarı")
for _v in ("kırmızı", "turuncu", "sarı", "yeşil", "turkuaz", "mavi", "lacivert", "mor", "pembe",
           "kahverengi", "gri", "siyah", "beyaz", "yok"):
    PROGRAMLAR["vurgu_" + _v] = (("" if _v == "yok" else f"tema canlı ile vurgu {_v}\n")
                                 + 'ad = ""\nk = yanlış\npencere "V":\n    yazı "düz"\n    onay k ile etiket "onay"\n'
                                   '    giriş ad ile ipucu "ipucu1"\n    kutu:\n        yazı "kutuda"\n'
                                   '        giriş ad ile ipucu "ipucu2"\n'
                                 + "".join(f'    kutu ile arka {r}:\n        yazı "{r}"\n        giriş ad ile ipucu "i{r}"\n'
                                           for r in ("sarı", "yeşil", "mavi", "pembe", "lacivert", "gri")))
PROGRAMLAR["vurgu_rahat"] = "tema rahat\n" + PROGRAMLAR["vurgu_yok"]
PROGRAMLAR["vurgu_koyu"] = "tema rahat ile koyu\n" + PROGRAMLAR["vurgu_yok"]
PROGRAMLAR["vurgu_sarı_rahat"] = PROGRAMLAR["vurgu_sarı"].replace("vurgu sarı", "vurgu sarı, rahat")
PROGRAMLAR["duz"] = PROGRAMLAR["rahat"].replace("tema canlı ile rahat\n", "")


def _cozumle(kaynak, klasor=None):
    agac, t = cozumle(kaynak)
    bilgi, t2 = denetle(agac, klasor) if klasor else denetle(agac)
    hatalar = [x for x in t + t2 if x.onem == "hata"]
    assert not hatalar, [str(h) for h in hatalar]
    return agac, bilgi


def ornekler():
    return {ad: ara_temsil(*_cozumle(kaynak)) for ad, kaynak in PROGRAMLAR.items()}


class PythonEkrani:
    """Python'da çalışan pencerenin öbür ucu: ekranı okur, kutuya yazar, düğmeye basar."""

    def __init__(self, kaynak, klasor=None):
        g = {"__name__": "__tyd__"}
        exec(compile(pythona(*_cozumle(kaynak, klasor)), "deneme.tyd", "exec"), g)
        self.g = g
        self.ekranlar = []

    def oyna(self, adimlar):
        """adimlar: her biri son ekrana bakıp oynatıcının göndereceği iletiyi verir."""
        import io
        from unittest import mock
        cikti = io.StringIO()

        def oku():
            son = cikti.getvalue().splitlines()[-1]
            self.ekranlar.append(json.loads(son.replace(calisma._PANEL_ISARETI, "", 1)))
            return self.ekranlar[-1]

        class Girdi:
            @staticmethod
            def readline():
                ekran = oku()
                return json.dumps(adimlar.pop(0)(ekran)) + "\n" if adimlar else ""

        with mock.patch.object(sys, "__stdout__", cikti), mock.patch.object(sys, "stdin", Girdi):
            calisma._tyd_arayuz_baslat(self.g["_tyd_ekran"], "-", ".")
        return self.ekranlar


def _duz(ogeler):
    for o in ogeler:
        yield o
        yield from _duz(o["cocuklar"])


def _bul(ekran, ad):
    return [o for o in _duz(ekran["ogeler"]) if o["ad"] == ad]


def _yaz(metin, sira=0):
    return lambda e: {"bag": _bul(e, "giriş")[sira]["k"], "deger": metin}


class KaliciKimlik(unittest.TestCase):
    def test_ustteki_yazi_kaybolunca_kutunun_kimligi_degismez(self):
        e = PythonEkrani(PROGRAMLAR["odak"]).oyna([_yaz("A")])
        self.assertEqual([len(x["ogeler"]) for x in e], [2, 1])
        self.assertEqual(_bul(e[0], "giriş")[0]["k"], _bul(e[1], "giriş")[0]["k"])

    def test_hizli_yazilan_harf_kaybolmaz(self):
        """İkinci harf, birincinin ekranı gelmeden gönderilir: eski ekranın kimliğiyle."""
        p = PythonEkrani(PROGRAMLAR["odak"])
        p.oyna([_yaz("A"), lambda _: _yaz("An")(p.ekranlar[0])])
        self.assertEqual(p.g["şehir"], "An")

    def test_dongude_ve_kendi_ogende(self):
        for ad in ("iki_kutu", "dongu", "kendi_ogen"):
            e = PythonEkrani(PROGRAMLAR[ad]).oyna([_yaz("A"), _yaz("AB")])
            with self.subTest(ad):
                ilk, son = ([o["k"] for o in _bul(x, "giriş")] for x in (e[0], e[-1]))
                self.assertEqual(son[:len(ilk)], ilk)

    def test_kimlikler_tek(self):
        for ad, kaynak in PROGRAMLAR.items():
            e = PythonEkrani(kaynak).oyna([])
            with self.subTest(ad):
                k = [o["k"] for o in _duz(e[0]["ogeler"])]
                self.assertEqual(len(set(k)), len(k))

    def test_icerik_iki_kez(self):
        kaynak = ('m = 0\nöğe İki():\n    içerik\n    içerik\n\npencere:\n    İki():\n        düğme "a":\n'
                  '            tıklanınca:\n                m = m + 1\n')
        e = PythonEkrani(kaynak)
        e.oyna([lambda x: {"olay": _bul(x, "düğme")[1]["k"], "ad": "tıklanınca"}])
        self.assertEqual(len({o["k"] for o in _bul(e.ekranlar[0], "düğme")}), 2)
        self.assertEqual(e.g["m"], 1)

    def test_dart_uretici_dongude_ve_ogede_iz_birakir(self):
        d = darta(*_cozumle(PROGRAMLAR["kendi_ogen"] + '    2 kez tekrarla:\n        yazı "x"\n'
                            '    liste(1, 2) içindeki her n için:\n        yazı n\n'))
        self.assertIn("ekranIzi.clear();", d)
        self.assertEqual(d.count("ekranIzi.removeLast();"), 3)
        self.assertEqual(d.count(" in ekranDongusu("), 2)


class SayiTutanKutu(unittest.TestCase):
    def test_sayi_sayi_kalir(self):
        p = PythonEkrani(PROGRAMLAR["sayi"])
        e = p.oyna([_yaz("7"), _yaz("3,5"), _yaz(""), _yaz("12a"), _yaz(" 8 ")])
        self.assertEqual([_bul(x, "yazı")[0]["deger"] for x in e],
                         ["Seneye: 6", "Seneye: 8", "Seneye: 4.5", "Seneye: 4.5", "Seneye: 4.5", "Seneye: 9"])
        self.assertEqual(p.g["yaş"], 8)

    def test_son_yazilan_geri_bildirilir(self):
        """Oynatıcı 99'un eski değer mi, sınırlanmış yeni değer mi olduğunu buradan anlar."""
        olay = lambda e: {"olay": _bul(e, "giriş")[0]["k"], "ad": "değişince"}      # noqa: E731
        e = PythonEkrani(PROGRAMLAR["sinir"]).oyna([_yaz("500"), olay, _yaz("9999"), olay])
        self.assertEqual([(_bul(x, "giriş")[0]["deger"], _bul(x, "giriş")[0].get("yazılan")) for x in e],
                         [("5", None), ("500", "500"), ("99", "500"), ("9999", "9999"), ("99", "9999")])

    def test_yazi_yazi_kalir(self):
        p = PythonEkrani(PROGRAMLAR["yazi_bagi"])
        p.oyna([_yaz("7")])
        self.assertEqual(p.g["yaş"], "7")

    def test_oynatici_degerin_sayi_oldugunu_bilir(self):
        for ad, beklenen in (("sayi", True), ("yazi_bagi", False)):
            e = PythonEkrani(PROGRAMLAR[ad]).oyna([])
            self.assertEqual(_bul(e[0], "giriş")[0].get("sayı", False), beklenen)

    def test_onay_kutusu_eskisi_gibi(self):
        p = PythonEkrani(PROGRAMLAR["klavye"])
        p.oyna([lambda e: {"bag": _bul(e, "onay")[0]["k"], "deger": True}])
        self.assertIs(p.g["k"], True)

    def test_kitapliktaki_ve_python_sozcugu_olan_degerler(self):
        klasor = tempfile.mkdtemp(prefix="tyd_pencere_")
        self.addCleanup(shutil.rmtree, klasor, True)
        with open(os.path.join(klasor, "pencerekit.tyd"), "w", encoding="utf-8") as f:
            f.write('kat = 2\nöğe Kat():\n    giriş kat\n    yazı "iki katı {kat * 2}"\n')
        kaynak = ('kullan "pencerekit.tyd" olarak kit\npass = ""\npencere:\n    kit.Kat()\n'
                  '    giriş pass\n    yazı "parola: {pass}"\n')
        with open(os.path.join(klasor, "pencerekit.py"), "w", encoding="utf-8") as f:
            f.write(pythona(*_cozumle('kat = 2\nöğe Kat():\n    giriş kat\n    yazı "iki katı {kat * 2}"\n')))
        sys.path.insert(0, klasor)
        self.addCleanup(sys.path.remove, klasor)
        self.addCleanup(sys.modules.pop, "pencerekit", None)
        e = PythonEkrani(kaynak, klasor).oyna([_yaz("5"), _yaz("gizli", 1)])
        self.assertEqual([o["deger"] for o in _bul(e[-1], "yazı")], ["iki katı 10", "parola: gizli"])

    def test_dart_uretici(self):
        self.assertIn("bag: (v) { v_ya$15f$ = tydBag(v_ya$15f$, v); }", darta(*_cozumle(PROGRAMLAR["sayi"])))


class Ornekler(unittest.TestCase):
    def test_ornekler_guncel(self):
        with open(ORNEKLER_DOSYASI, encoding="utf-8") as f:
            kayitli = json.load(f)
        self.assertEqual(kayitli, json.loads(json.dumps(ornekler(), ensure_ascii=False)),
                         "pencere_ornekleri.json eski: python tests/tyd/test_pencere_duzeltmeleri.py yenile")


if __name__ == "__main__":
    if sys.argv[1:] == ["yenile"]:
        metin = json.dumps(ornekler(), ensure_ascii=False, indent=1) + "\n"      # önce üretilir: hata dosyayı boşaltmasın
        with open(ORNEKLER_DOSYASI, "w", encoding="utf-8", newline="\n") as f:
            f.write(metin)
        print("Yazıldı:", ORNEKLER_DOSYASI)
    else:
        unittest.main()
