"""TYD → öğretici Python (turkod_ide/tyd/ogretici_python.py): çocuğun TYD programının insan
yazmış gibi okunaklı Python karşılığı.

Kısa programlarda üretilen metin tam karşılaştırılır; pencere / oyun / girdi içermeyen
programlarda üretilen Python gerçekten çalıştırılıp TYD'nin kendi çıktısıyla karşılaştırılır.
Kitaptaki ve öğrenme görevlerindeki bütün TYD örnekleri toplu çevrilir."""
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.tyd.ogretici_python import NOTLAR, python_karsiligi  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_dil_veri_hata import python_calistir  # noqa: E402

BAS = ("# Bu, TYD programının Python karşılığıdır.\n"
       "# TYD'de yazdığın her satırın Python'da nasıl yazıldığını yan yana görebilirsin.\n\n")


def cevir(kod):
    r = python_karsiligi(kod)
    assert r["basarili"], r["hata"]
    return r


def py_calistir(py, klasor):
    with open(os.path.join(klasor, "_ogretici.py"), "w", encoding="utf-8") as f:
        f.write(py)
    r = subprocess.run([sys.executable, "-X", "utf8", "_ogretici.py"], cwd=klasor,
                       capture_output=True, encoding="utf-8", timeout=60)
    return r.stdout.splitlines(), r.stderr


def parcalar_gecerli(test, kod, r):
    """Aralıklar 1 tabanlı, dosyanın içinde, ilk <= son; TYD ve Python'da sıralı ve çakışmasız."""
    tyd_n = max(1, len(kod.splitlines()))
    py_n = len(r["python"].splitlines())
    onceki_t = onceki_p = 0
    for p in r["parcalar"]:
        (t1, t2), (p1, p2) = p["tyd"], p["python"]
        test.assertTrue(1 <= t1 <= t2 <= tyd_n, (p, tyd_n))
        test.assertTrue(1 <= p1 <= p2 <= py_n, (p, py_n))
        test.assertGreater(t1, onceki_t, p)
        test.assertGreater(p1, onceki_p, p)
        onceki_t, onceki_p = t2, p2


class Klasorlu(unittest.TestCase):
    def setUp(self):
        self.klasor = tempfile.mkdtemp(prefix="tyd_ogretici_")

    def tearDown(self):
        shutil.rmtree(self.klasor, ignore_errors=True)


class TamMetin(unittest.TestCase):
    def esit(self, kod, beklenen):
        r = cevir(kod)
        self.assertEqual(r["python"], BAS + beklenen)
        compile(r["python"], "x.py", "exec")
        parcalar_gecerli(self, kod, r)
        return r

    def test_yazdir_ve_degerler(self):
        r = self.esit('-- İlk programım\nad = "Ece"\nyaş = 9\nyazdır "Merhaba", ad\n'
                      'yazdır ad + " " + yaş + " yaşında"   -- yazıya çevrilir\n',
                      '# İlk programım\nad = "Ece"\nyaş = 9\nprint("Merhaba", ad)\n'
                      'print(ad + " " + str(yaş) + " yaşında")  # yazıya çevrilir\n')
        self.assertIn(NOTLAR["str"], r["notlar"])
        self.assertNotIn(NOTLAR["gosterim"], r["notlar"])
        self.assertEqual(r["parcalar"], [
            {"tyd": [2, 2], "python": [5, 5]}, {"tyd": [3, 3], "python": [6, 6]},
            {"tyd": [4, 4], "python": [7, 7]}, {"tyd": [5, 5], "python": [8, 8]}])

    def test_eger_degilse(self):
        self.esit('puan = 85\neğer puan >= 90 ve puan <> 100:\n    yazdır "Pekiyi"\n'
                  'değilse eğer puan = 85 veya değil puan > 50:\n    yazdır "İyi"\ndeğilse:\n'
                  '    yazdır "Çalış"\n',
                  'puan = 85\nif puan >= 90 and puan != 100:\n    print("Pekiyi")\n'
                  'elif puan == 85 or not puan > 50:\n    print("İyi")\nelse:\n    print("Çalış")\n')

    def test_donguler_ve_aralik(self):
        r = self.esit('aralık(1, 10) içindeki her sayı için:\n    eğer sayı % 2 = 0:\n        sonraki\n'
                      '    yazdır sayı\n3 kez tekrarla:\n    yazdır "hurra"\nn = 5\n'
                      'aralık(n) içindeki her i için:\n    yazdır i\nx = 1\nx < 100 iken:\n'
                      '    x = x * 3\n    eğer x > 50:\n        dur\nyazdır aralık(10, 1, adım: -3)\n',
                      'for sayı in range(1, 11):\n    if sayı % 2 == 0:\n        continue\n'
                      '    print(sayı)\nfor _ in range(3):\n    print("hurra")\nn = 5\n'
                      'for i in range(1, n + 1):\n    print(i)\nx = 1\nwhile x < 100:\n'
                      '    x = x * 3\n    if x > 50:\n        break\nprint(list(range(10, 0, -3)))\n')
        self.assertIn(NOTLAR["aralik"], r["notlar"])

    def test_komut_global_ve_adli_girdi(self):
        r = self.esit('altın = 0\n\nkomut topla(kaç, sınır = 30):\n    eğer altın + kaç > sınır:\n'
                      '        ver yanlış\n    altın = altın + kaç\n    ver doğru\n\n'
                      'topla(5)\ntopla(40, sınır: 50)\nyazdır altın\n',
                      'altın = 0\n\n\ndef topla(kaç, sınır=30):\n    global altın\n'
                      '    if altın + kaç > sınır:\n        return False\n    altın = altın + kaç\n'
                      '    return True\n\n\ntopla(5)\ntopla(40, sınır=50)\nprint(altın)\n')
        self.assertIn(NOTLAR["global"], r["notlar"])
        self.assertIn({"tyd": [3, 3], "python": [7, 8]}, r["parcalar"])

    def test_bicimli_yazi_ve_sozluk(self):
        self.esit('puanlar = sözlük("Ece": 90, "Ali": 75)\npuanlar.koy("Can", 60)\n'
                  'puanlar.çıkar("Ali")\npuanlar içindeki her ad için:\n'
                  '    yazdır "{ad}: {puanlar.al(ad)} {{süslü}}"\n'
                  'yazdır puanlar.al("Zeynep", 0), puanlar.içerir("Ece")\n',
                  'puanlar = {"Ece": 90, "Ali": 75}\npuanlar["Can"] = 60\ndel puanlar["Ali"]\n'
                  'for ad in puanlar:\n    print(f"{ad}: {puanlar[ad]} {{süslü}}")\n'
                  'print(puanlar.get("Zeynep", 0), "Ece" in puanlar)\n')

    def test_bicimli_icinde_tirnak(self):
        r = cevir('s = sözlük("a": 1)\nyazdır "Değer: {s.al("a")}"\n')
        self.assertIn('print(f\'Değer: {s["a"]}\')', r["python"])

    def test_tur_class_olur(self):
        r = self.esit('tür Öğrenci:\n    ad: yazı\n    puan: sayı = 0\n    notlar: liste(sayı) = liste()\n\n'
                      '    komut puan_ekle(kaç):\n        bu.puan = bu.puan + kaç\n\n'
                      'ece = Öğrenci("Ece")\nece.puan_ekle(20)\nece.notlar.ekle(90)\n'
                      'yazdır ece.ad, ece.puan, uzunluk(ece.notlar)\n',
                      '\n' 'class Öğrenci:\n    def __init__(self, ad, puan=0, notlar=None):\n'
                      '        self.ad = ad\n        self.puan = puan\n'
                      '        self.notlar = notlar if notlar is not None else []\n\n'
                      '    def puan_ekle(self, kaç):\n        self.puan = self.puan + kaç\n\n\n'
                      'ece = Öğrenci("Ece")\nece.puan_ekle(20)\nece.notlar.append(90)\n'
                      'print(ece.ad, ece.puan, len(ece.notlar))\n')
        self.assertIn(NOTLAR["tur"], r["notlar"])

    def test_dene_olmazsa_hata_ver(self):
        r = self.esit('komut böl(a, b):\n    eğer b = 0:\n        hata_ver("Sıfıra bölünemez.")\n'
                      '    ver a / b\n\ndene:\n    yazdır böl(1, 0)\nolmazsa:\n    yazdır "Olmadı: " + hata\n'
                      'dene:\n    yazdır 1\nolmazsa:\n    yazdır "yok"\n',
                      '\n' 'def böl(a, b):\n    if b == 0:\n        raise ValueError("Sıfıra bölünemez.")\n'
                      '    return a / b\n\n\ntry:\n    print(böl(1, 0))\nexcept Exception as hata:\n'
                      '    print("Olmadı: " + str(hata))\ntry:\n    print(1)\nexcept Exception:\n'
                      '    print("yok")\n')
        self.assertIn(NOTLAR["hata"], r["notlar"])

    def test_liste_yontemleri(self):
        r = self.esit('komut geçti_mi(n):\n    ver n >= 50\n\nkomut iki_katı(x):\n    ver x * 2\n\n'
                      'notlar = liste(70, 30, 90)\nyazdır notlar.süz(geçti_mi), notlar.dönüştür(iki_katı)\n'
                      'yazdır notlar.bul(geçti_mi), notlar.öğe(2), notlar.parça(1, 2), notlar.son()\n'
                      'adlar = liste("Zeynep", "Ali")\nadlar.sırala(göre: uzunluk)\nnotlar.ters()\n'
                      'yazdır adlar.birleştir(", "), notlar.birleştir("-")\n',
                      '\n' 'def geçti_mi(n):\n    return n >= 50\n\n\ndef iki_katı(x):\n    return x * 2\n\n\n'
                      'notlar = [70, 30, 90]\nprint([x for x in notlar if geçti_mi(x)], '
                      '[iki_katı(x) for x in notlar])\n'
                      'print(next((x for x in notlar if geçti_mi(x)), None), notlar[1], notlar[0:2], '
                      'notlar[-1])\n'
                      'adlar = ["Zeynep", "Ali"]\nadlar.sort(key=len)\nnotlar.reverse()\n'
                      'print(", ".join(adlar), "-".join(str(x) for x in notlar))\n')
        self.assertIn(NOTLAR["sira"], r["notlar"])

    def test_yazi_yontemleri(self):
        self.esit('s = " Merhaba Dünya "\nt = s.kırp()\nyazdır t.böl(" "), t.değiştir("a", "e"), '
                  't.başlıyor_mu("Mer"), t.içerir("Dü"), "ha".tekrar(3), t.boş_mu()\n',
                  's = " Merhaba Dünya "\nt = s.strip()\nprint(t.split(" "), t.replace("a", "e"), '
                  't.startswith("Mer"), "Dü" in t, "ha" * 3, len(t) == 0)\n')

    def test_sabit_hesapla_ve_test(self):
        r = self.esit('sabit GEÇME = 50\nkenar = 5\nhesapla alan = kenar * kenar\nyazdır alan\n\n'
                      'test "geçme notu":\n    doğrula 60 >= GEÇME\n    doğrula alan = 25\n',
                      'GEÇME = 50  # sabit: değeri değişmez\nkenar = 5\n'
                      'def alan():  # hesapla: her kullanıldığında yeniden hesaplanır\n'
                      '    return kenar * kenar\nprint(alan())\n\n\n'
                      'def test_geçme_notu():\n    assert 60 >= GEÇME\n    assert alan() == 25\n')
        self.assertIn(NOTLAR["hesapla"], r["notlar"])
        self.assertIn(NOTLAR["test"], r["notlar"])

    def test_yerlesikler(self):
        r = self.esit('l = liste(3, -1, 7)\nyazdır uzunluk(l), en_büyük(l), en_küçük(3, 4), toplam(l)\n'
                      'yazdır yuvarla(3.14159, 2), mutlak(-4), yazıya(5) + "!", sayıya("3.5")\n'
                      'yazdır rastgele(1, 1)\n',
                      'import random\n\nl = [3, -1, 7]\nprint(len(l), max(l), min(3, 4), sum(l))\n'
                      'print(round(3.14159, 2), abs(-4), str(5) + "!", float("3.5"))\n'
                      'print(random.randint(1, 1))\n')
        self.assertIn("import random\n", r["python"])

    def test_kullan_python_kopru(self):
        self.esit('kullan python "math" olarak m\nyazdır m.karekök(81), yuvarla(m.pi_sayısı, 2)\n'
                  'kullan python "random"\nyazdır random.tamsayı(en_az: 1, en_çok: 1)\n',
                  'import math as m\nprint(m.sqrt(81), round(m.pi, 2))\nimport random\n'
                  'print(random.randint(a=1, b=1))\n')

    def test_ozel_sozcuk_adlari(self):
        r = self.esit('pass = 3\nyazdır pass\n', 'pass_ = 3\nprint(pass_)\n')
        self.assertTrue(any("pass_" in n for n in r["notlar"]))

    def test_dosya_kitapligi(self):
        r = self.esit('kullan dosya\ndosya.yaz("a.txt", "Merhaba")\ndosya.ekle("a.txt", "Dünya")\n'
                      'yazdır dosya.oku("a.txt"), dosya.var_mı("a.txt")\n',
                      'from pathlib import Path\nPath("a.txt").write_text("Merhaba", encoding="utf-8")\n'
                      'with open("a.txt", "a", encoding="utf-8") as f:\n    f.write("Dünya\\n")\n'
                      'print(Path("a.txt").read_text(encoding="utf-8"), Path("a.txt").exists())\n')
        self.assertIn({"tyd": [1, 1], "python": [4, 4]}, r["parcalar"])
        self.assertIn({"tyd": [3, 3], "python": [6, 7]}, r["parcalar"])
        self.assertIn(NOTLAR["dosya_ekle"], r["notlar"])

    def test_matematik_kitapligi(self):
        r = self.esit('kullan matematik\nyazdır matematik.karekök(3 * 3 + 7)\n'
                      'yazdır yuvarla(matematik.sin(30), 2), matematik.aşağı_yuvarla(matematik.pi)\n'
                      'a = 1\nyazdır matematik.açı(a + 1, a, 5, 9)\n',
                      'import math\nprint(math.sqrt(3 * 3 + 7))\n'
                      'print(round(math.sin(math.radians(30)), 2), math.floor(math.pi))\n'
                      'a = 1\nprint(math.degrees(math.atan2(9 - a, 5 - (a + 1))))\n')
        self.assertIn(NOTLAR["aci"], r["notlar"])
        self.assertIn(NOTLAR["gosterim"], r["notlar"])
        for n in r["notlar"]:
            self.assertNotIn("hazır bir karşılığı yok", n)

    def test_matematik_butun_uyeler(self):
        for uye, girdi in (("karekök", "2"), ("üs", "2, 3"), ("sin", "1"), ("cos", "1"), ("tan", "1"),
                           ("aşağı_yuvarla", "2.5"), ("yukarı_yuvarla", "2.5"),
                           ("rastgele_ondalık", ""), ("uzaklık", "0, 0, 3, 4"),
                           ("açı", "0, 0, 1, 1")):
            with self.subTest(uye=uye):
                py = cevir(f"kullan matematik\nx = matematik.{uye}({girdi})\nyazdır x\n")["python"]
                self.assertNotIn("matematik", py)
                exec(compile(py, "x.py", "exec"), {"print": lambda *_: None})

    def test_butun_hazir_komut_ve_yontemler_cevrilir(self):
        """denetci.YERLESIKLER ve YONTEMLER'in her biri Python karşılığına çevrilir (TYD adı kalmaz)."""
        from turkod_ide.tyd.denetci import YERLESIKLER, YONTEMLER
        ornek = {"uzunluk": "uzunluk(l)", "liste": "liste(1)", "sayıya": 'sayıya("3")',
                 "yazıya": "yazıya(3)", "girdi": 'girdi("?")', "rastgele": "rastgele(1, 6)",
                 "aralık": "aralık(3)", "yuvarla": "yuvarla(2.5)", "mutlak": "mutlak(-1)",
                 "en_büyük": "en_büyük(l)", "en_küçük": "en_küçük(l)", "toplam": "toplam(l)"}
        self.assertEqual(set(ornek) | {"hata_ver"}, set(YERLESIKLER))
        girdiler = {"ekle": "1", "çıkar": "1", "içerir": "1", "öğe": "1", "süz": "f", "dönüştür": "f",
                    "bul": "f", "parça": "1, 2", "sıra": "1", "birleştir": '", "', "ekle_başa": "1",
                    "böl": '" "', "değiştir": '"a", "b"', "başlıyor_mu": '"a"', "bitiyor_mu": '"a"',
                    "tekrar": "2", "al": '"a"', "koy": '"a", 1'}
        degisken = {"liste": "l", "yazı": "y", "sözlük": "s"}
        for tur, yontemler in YONTEMLER.items():
            for ad in yontemler:
                with self.subTest(tur=tur, yontem=ad):
                    kod = ('komut f(x):\n    ver x\n\nl = liste(1, 2)\ny = "a b"\n'
                           's = sözlük("a": 1)\n'
                           f'yazdır {degisken[tur]}.{ad}({girdiler.get(ad, "")})\n')
                    if ad in ("ekle", "koy", "çıkar", "sırala", "ters", "ekle_başa"):
                        kod = kod.replace("yazdır ", "")
                    py = cevir(kod)["python"].splitlines()[-1]
                    self.assertNotIn(f".{ad}(", py)
                    compile(py, "x.py", "exec")
        for ad, cagri in ornek.items():
            with self.subTest(yerlesik=ad):
                py = cevir(f"l = liste(1, 2)\nyazdır {cagri}\n")["python"].splitlines()[-1]
                self.assertNotIn(ad + "(", py)
        self.assertIn('raise ValueError("Olmaz")', cevir('hata_ver("Olmaz")\n')["python"])


class Dogruluk(Klasorlu):
    """Üretilen Python gerçekten çalışır ve TYD ile aynı çıktıyı verir."""
    PROGRAMLAR = [
        'ad = "Ece"\nyaş = 9\nyazdır ad + " " + yaş + " yaşında"\nyazdır "Puan:", 7 * 3, 7 / 2, 10 % 3\n',
        'toplam_ = 0\naralık(1, 100) içindeki her i için:\n    eğer i % 3 = 0 veya i % 5 = 0:\n'
        '        toplam_ = toplam_ + i\nyazdır toplam_\naralık(10, 1, adım: -4) içindeki her i için:\n'
        '    yazdır i\n',
        'komut fib(n):\n    eğer n <= 1:\n        ver n\n    ver fib(n - 1) + fib(n - 2)\n\n'
        'aralık(0, 10) içindeki her i için:\n    yazdır fib(i)\n',
        'sayaç = 0\nkomut artır(kaç = 1):\n    sayaç = sayaç + kaç\n\nartır()\nartır(kaç: 4)\n'
        'yazdır "Sayaç: {sayaç}, iki katı {sayaç * 2}"\n',
        'tür Hesap:\n    sahip: yazı\n    bakiye: sayı = 0\n\n    komut yatır(m):\n'
        '        bu.bakiye = bu.bakiye + m\n\n    komut özet():\n        ver "{bu.sahip}: {bu.bakiye} TL"\n\n'
        'h = Hesap("Ece")\nh.yatır(50)\nh.yatır(25)\nyazdır h.özet()\nyazdır Hesap(sahip: "Ali", bakiye: 5).özet()\n',
        'komut böl(a, b):\n    eğer b = 0:\n        hata_ver("Sıfıra bölünemez.")\n    ver a / b\n\n'
        'dene:\n    yazdır böl(9, 4)\n    yazdır böl(1, 0)\nolmazsa:\n    yazdır "Olmadı: " + hata\n',
        'adlar = liste("Zeynep", "Ali", "Can")\nadlar.sırala()\nyazdır adlar.birleştir(", ")\n'
        'yazdır adlar.öğe(1), adlar.ilk(), adlar.son(), uzunluk(adlar)\n'
        'metin = "bir iki üç"\nparçalar = metin.böl(" ")\nyazdır parçalar.birleştir("-")\n'
        'yazdır metin.parça(1, 3), "ha".tekrar(2), metin.değiştir("iki", "2")\n',
        'puanlar = sözlük("Ece": 90, "Ali": 75)\npuanlar.koy("Can", 60)\n'
        'puanlar içindeki her ad için:\n    yazdır ad, puanlar.al(ad)\n'
        'yazdır puanlar.al("Yok", 0), uzunluk(puanlar)\n',
        'komut kare(x):\n    ver x * x\n\nkomut büyük_mü(x):\n    ver x > 10\n\n'
        'sayılar = liste(2, 5, 4)\nkareler = sayılar.dönüştür(kare)\nbüyükler = kareler.süz(büyük_mü)\n'
        'yazdır toplam(kareler), uzunluk(büyükler), en_büyük(kareler), kareler.sıra(25), kareler.sıra(3)\n',
        'x = 10\nx > 0 iken:\n    x = x - 3\n    eğer x = 4:\n        dur\nyazdır x\n'
        'kenar = 3\nhesapla alan = kenar * kenar\nyazdır alan\nkenar = 4\nyazdır alan\n',
        'kullan dosya\ndosya.ekle("a.txt", "bir")\ndosya.ekle("a.txt", 2)\n'
        'yazdır dosya.satırlar("a.txt").birleştir(", ")\neğer dosya.var_mı("a.txt"):\n'
        '    yazdır uzunluk(dosya.oku("a.txt"))\ndosya.sil("a.txt")\n',
        'kullan python "random" olarak r\nkullan python "math"\n'
        'yazdır r.tamsayı(en_az: 4, en_çok: 4), math.tabana_yuvarla(2.7), math.faktöriyel(5)\n',
        'kullan matematik\nm = matematik\n'
        'yazdır yuvarla(matematik.uzaklık(1, 2, 4, 7), 3), yuvarla(matematik.karekök(2), 4)\n'
        'yazdır yuvarla(matematik.cos(37), 5), yuvarla(matematik.açı(3, 4, 1, -5), 4)\n'
        'yazdır matematik.yukarı_yuvarla(2.1), matematik.aşağı_yuvarla(-2.1)\n'
        .replace('m = matematik\n', ''),
        '-- notlar korunur\nsayılar = liste(1, 2, 3)   -- üç sayı\nçiftler = 0\n\n'
        'sayılar içindeki her s için:\n    -- çift mi?\n    eğer s % 2 = 0:\n        çiftler = çiftler + 1\n'
        'yazdır "Çift sayısı: " + çiftler\n',
    ]

    def test_ayni_cikti(self):
        for kod in self.PROGRAMLAR:
            with self.subTest(kod=kod.splitlines()[0]):
                r = cevir(kod)
                beklenen, hata = python_calistir(kod, self.klasor)
                self.assertTrue(beklenen, hata)
                cikti, hata = py_calistir(r["python"], self.klasor)
                self.assertEqual(hata, "")
                self.assertEqual(cikti, beklenen)
                parcalar_gecerli(self, kod, r)


class GosterimNotu(unittest.TestCase):
    def test_dogru_yanlis_yok_liste(self):
        for kod in ('yazdır 3 > 2\n', 'x = yok\nyazdır x\n', 'yazdır liste(1, 2)\n',
                    'yazdır sözlük("a": 1)\n', 'yazdır 6 / 2\n', 'yazdır "Sonuç: " + yazıya(2 > 1)\n',
                    'l = liste(1)\nyazdır "Liste: {l}"\n', 'a = 10 / 4\nyazdır a\n'):
            with self.subTest(kod=kod):
                self.assertIn(NOTLAR["gosterim"], cevir(kod)["notlar"])

    def test_gerekmeyen_yerde_not_yok(self):
        for kod in ('yazdır 7 / 2\n', 'yazdır "a", 1, 2.5\n', 'l = liste(1)\nyazdır uzunluk(l)\n'):
            with self.subTest(kod=kod):
                self.assertNotIn(NOTLAR["gosterim"], cevir(kod)["notlar"])

    def test_kesirli_hesap_notu(self):
        """0.1 + 0.2 Python'da 0.30000000000000004 yazar; not yalnızca böyle hesapta çıkar."""
        for kod in ('yazdır 0.1 + 0.2\n', 'fiyat = 9.99\nadet = 3\nyazdır "Tutar: {fiyat * adet}"\n',
                    'yazdır toplam(liste(0.1, 0.2))\n', 't = 0\nliste(0.1, 0.2) içindeki her x için:\n    t = t + x\nyazdır t\n',
                    'toplam_ = 0\nkomut ekle_(x):\n    toplam_ = toplam_ + x\nekle_(0.1)\nyazdır toplam_\n',
                    'tür K:\n    a: sayı\n    komut iki():\n        ver bu.a * 2\nk = K(0.1)\nyazdır k.iki()\n',
                    'l = liste(0.1, 0.2)\nyazdır l.öğe(1) + l.son()\n',
                    'komut kat(x):\n    ver x * 3\nyazdır kat(0.1)\n',
                    'tür Ürün:\n    fiyat: sayı\nü = Ürün(0.1)\nyazdır ü.fiyat * 3\n'):
            with self.subTest(kod=kod):
                self.assertEqual(cevir(kod)["notlar"].count(NOTLAR["kesir"]), 1)
        for kod in ('komut f(x):\n    yazdır x\nkomut g():\n    x = 5\n    yazdır x + 1\nf(0.1)\ng()\n',
                    'tür Ürün:\n    fiyat: sayı\nü = Ürün(0.1)\nfiyat = 2\nyazdır fiyat * 3\n', 'yazdır 0.1\n', 'x = 0.1\nyazdır "x: " + x\n', 'yazdır 0.5 + 0.25\n', 'yazdır 2 * 3\n', 'yazdır 7 / 2\n',
                    'x = 1\neğer x > 0.1:\n    yazdır x\n', 'yazdır "0.1 + 0.2"\n',
                    'tür Ürün:\n    ad: yazı\n    fiyat: sayı\n    adet: sayı\nü = Ürün("a", 0.1, 2)\nyazdır ü.adet * 3\n'):
            with self.subTest(kod=kod):
                self.assertNotIn(NOTLAR["kesir"], cevir(kod)["notlar"])

    def test_kesirli_karsilastirma_notu(self):
        """0.1 + 0.2 = 0.3 TYD'de doğru, Python'da yanlıştır: karşılaştıran programda söylenir."""
        for kod in ('yazdır 0.1 + 0.2 = 0.3\n', 'x = 0\nx < 1 iken:\n    x = x + 0.1\nyazdır x\n',
                    't = 0.1 * 3\neğer t <> 0.3:\n    yazdır t\n'):
            with self.subTest(kod=kod):
                self.assertEqual(cevir(kod)["notlar"].count(NOTLAR["kesir_kars"]), 1)
        for kod in ('yazdır 0.1 + 0.2\n', 'yazdır 1 + 2 = 3\n', 'yazdır 0.5 + 0.25 = 0.75\n',
                    'x = 5\neğer x > 0.1:\n    yazdır x\n'):
            with self.subTest(kod=kod):
                self.assertNotIn(NOTLAR["kesir_kars"], cevir(kod)["notlar"])

    def test_not_tek_kez(self):
        r = cevir('yazdır doğru\nyazdır yok\nyazdır liste(1)\n')
        self.assertEqual(r["notlar"].count(NOTLAR["gosterim"]), 1)
        self.assertEqual(r["python"], BAS + "print(True)\nprint(None)\nprint([1])\n")


class Cevrilemeyenler(unittest.TestCase):
    def test_pencere_atlanir(self):
        kod = ('puan = 0\n-- pencere\npencere "Sayaç":\n    yazı "Puan: " + puan\n'
               '    düğme "Artır":\n        tıklanınca:\n            puan = puan + 1\n'
               'yazdır "bitti"\n')
        r = cevir(kod)
        self.assertEqual(r["python"], BAS + "puan = 0\n# pencere\n"
                         "# (pencere burada: TYD'ye özgü, Python'a çevrilmedi)\nprint(\"bitti\")\n")
        self.assertIn(NOTLAR["pencere"], r["notlar"])
        self.assertIn({"tyd": [3, 7], "python": [6, 6]}, r["parcalar"])
        parcalar_gecerli(self, kod, r)

    def test_oyun_notu(self):
        kod = ('kullan oyun\noyun.ekran("Top", genişlik: 400, yükseklik: 400)\n'
               'top = oyun.daire(200, 0, yarıçap: 15, renk: "sarı")\n'
               'komut her_kare(süre):\n    top.y = top.y + 150 * süre\n')
        r = cevir(kod)
        self.assertIn(NOTLAR["oyun"], r["notlar"])
        self.assertIn("# kullan oyun:", r["python"])
        compile(r["python"], "x.py", "exec")

    def test_hatali_kod(self):
        r = python_karsiligi('yazdır "a"\nx = = 3\n')
        self.assertFalse(r["basarili"])
        self.assertIn("2. satırda", r["hata"])
        self.assertEqual((r["python"], r["parcalar"], r["notlar"]), ("", [], []))
        self.assertFalse(python_karsiligi('yazdır bilinmeyen\n')["basarili"])

    def test_bos_ve_yanlis_girdi(self):
        self.assertTrue(python_karsiligi("")["basarili"])
        self.assertEqual(python_karsiligi("")["python"], BAS.rstrip("\n") + "\n")
        self.assertEqual(python_karsiligi(None)["python"], BAS.rstrip("\n") + "\n")
        self.assertTrue(python_karsiligi(["liste"])["basarili"])


def _kitap_ve_gorevler():
    """(ad, kod) çiftleri: kitaptaki .tyd kod blokları ve TYD görevlerinin çözümleri."""
    sys.path.insert(0, os.path.join(KOK, "tools", "kitap"))
    import tyd_icerik
    from turkod_ide import ogrenme
    ornekler = []
    for baslik, _, bloklar in tyd_icerik.SAYFALAR:
        for b in bloklar:
            if b[0] == "kod" and b[1].endswith(".tyd") and not b[1].startswith("hatali"):
                ornekler.append((f"kitap/{b[1]}", "\n".join(b[2]) + "\n"))
    for g in ogrenme.GOREVLER:
        if g.get("dil", "tyd") == "tyd":
            ornekler.append((f"görev/{g['kimlik']}", g["cozum"]))
    return ornekler


_CALISTIRILMAZ = ("pencere", "oyun", "yapay_zekâ", "kullan_tyd", "kopru", "tarih", "veritabani")


def _icinde_calistir(py, klasor):
    eski = os.getcwd()
    cikti = io.StringIO()
    os.chdir(klasor)
    try:
        with contextlib.redirect_stdout(cikti):
            exec(compile(py, "program.py", "exec"), {"__name__": "__ogretici__"})
    finally:
        os.chdir(eski)
    return cikti.getvalue().splitlines()


class Toplu(Klasorlu):
    def test_kitap_ve_gorevler(self):
        from turkod_ide.tyd import calisma  # noqa: F401  (TYD yardımcılarını kaydeder)
        from turkod_ide.diller.tyd_dili import _cozumle_denetle
        from turkod_ide.tyd.uretici import pythona
        ornekler = _kitap_ve_gorevler()
        self.assertGreater(len(ornekler), 40)
        sayac = {"hepsi": 0, "derlenen": 0, "calistirilan": 0, "ayni": 0, "notlu_farkli": 0}
        farklar = []
        for ad, kod in ornekler:
            with self.subTest(ad=ad):
                r = python_karsiligi(kod)
                self.assertTrue(r["basarili"], (ad, r["hata"]))
                sayac["hepsi"] += 1
                parcalar_gecerli(self, kod, r)
                notlar = {k for k, v in NOTLAR.items() if v in r["notlar"]}
                compile(r["python"], ad, "exec")         # pencereli / oyunlu olanlar da derlenir
                sayac["derlenen"] += 1
                if notlar & set(_CALISTIRILMAZ) or "girdi(" in kod or (
                        "kullan " in kod and "kullan python" not in kod):
                    continue
                agac, bilgi, _t = _cozumle_denetle(kod)
                beklenen = _icinde_calistir(pythona(agac, bilgi), self.klasor)
                cikti = _icinde_calistir(r["python"], self.klasor)
                sayac["calistirilan"] += 1
                if cikti == beklenen:
                    sayac["ayni"] += 1
                elif notlar & {"gosterim", "tur", "hata"}:
                    sayac["notlu_farkli"] += 1           # fark çocuğa notla anlatılıyor
                else:
                    farklar.append((ad, beklenen, cikti))
        self.assertEqual(farklar, [])
        self.assertEqual(sayac["derlenen"], sayac["hepsi"])
        print(f"\n[öğretici Python] {sayac['hepsi']} örnek çevrildi, {sayac['derlenen']} derlendi; "
              f"{sayac['calistirilan']} çalıştırıldı: {sayac['ayni']} aynı çıktı, "
              f"{sayac['notlu_farkli']} yalnızca yazılışı farklı (notla anlatılıyor).", file=sys.stderr)


class Sunucu(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with contextlib.redirect_stdout(io.StringIO()):
            from turkod_ide import server
        cls.server = server

    def test_komut_kayitli_ve_sozlesmeye_uyar(self):
        self.assertIs(self.server.SYNC_COMMANDS["tyd_python_karsiligi"],
                      self.server._cmd_tyd_python_karsiligi)
        r = self.server._cmd_tyd_python_karsiligi({"kod": 'yazdır "Merhaba"\n', "dosya": None})
        self.assertEqual(set(r), {"basarili", "python", "parcalar", "notlar", "hata"})
        self.assertTrue(r["basarili"])
        self.assertEqual(r["python"], BAS + 'print("Merhaba")\n')
        self.assertEqual(r["parcalar"], [{"tyd": [1, 1], "python": [4, 4]}])

    def test_bozuk_parametreler(self):
        for params in ({}, {"kod": None}, {"kod": [1, "a"], "dosya": 5}, {"kod": 3.5, "dosya": {"x": 1}},
                       {"kod": 'yazdır ("a"\n', "dosya": "C:/yok/a.tyd"}):
            with self.subTest(params=params):
                r = self.server._cmd_tyd_python_karsiligi(params)
                self.assertIsInstance(r["basarili"], bool)
                if not r["basarili"]:
                    self.assertTrue(r["hata"])


if __name__ == "__main__":
    unittest.main()
