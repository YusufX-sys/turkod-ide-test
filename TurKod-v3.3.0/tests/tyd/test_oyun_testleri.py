"""turkod test: oyun dosyasındaki testler. Oyun motoru istemeyenler çalışır, ötekiler atlanır."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide import platform_katmani  # noqa: E402

BAS = '''kullan oyun
kullan dosya
oyun.ekran("Deneme", genişlik: 480)
sabit EN = 10
puan = 0
can = 3
engeller = liste()
sayılar = liste(1, 2, 3)
top = oyun.daire(10, 10, yarıçap: 5)
yazı1 = oyun.yazı("Puan: {puan}", 1, 1)
3 kez tekrarla:
    engeller.ekle(oyun.kare(1, 1))
dosya.kaydet("rekor", 5)

tür Araba:
    hız: sayı = 2
    komut hızlan(n):
        bu.hız = bu.hız + n

komut puan_ver(n):
    puan = puan + n
    ver puan

komut göster():
    yazı1.metin = "{puan}"

komut kazan():
    puan_ver(1)
    göster()

komut iki_kat(top):
    ver top * 2

komut yeni_oyun():
    can = 5
    top.x = 0

yeni_oyun()

komut her_kare(süre):
    can = can - 1
    top.x = top.x + 1
'''


class OyunTestleri(unittest.TestCase):
    def calistir(self, kod, ek=None):
        d = tempfile.mkdtemp(prefix="tyd_oyun_testi_")
        self.addCleanup(shutil.rmtree, d, True)
        for ad, metin in {"a.tyd": kod, **(ek or {})}.items():
            with open(os.path.join(d, ad), "w", encoding="utf-8") as f:
                f.write(metin)
        r = subprocess.run([sys.executable, "-X", "utf8", "-c",
                            "import sys; from turkod_ide.calistirici import cli_main; "
                            "sys.exit(cli_main(sys.argv[1:]))", "test", os.path.join(d, "a.tyd")],
                           cwd=KOK, capture_output=True, encoding="utf-8", timeout=60,
                           **platform_katmani.gizli_surec_ayarlari())
        self.assertEqual(sorted(os.listdir(d)), sorted({"a.tyd", *(ek or {})}))    # kayıt dosyası yazılmadı
        return r.returncode, r.stdout + r.stderr

    def test_motor_isteyen_atlanir(self):
        kod, c = self.calistir(BAS + '''
test "hesap":
    doğrula iki_kat(4) = 8
test "değer":
    doğrula puan_ver(EN) = 10
    doğrula puan = 10
test "tür":
    a = Araba()
    a.hızlan(3)
    doğrula a.hız = 5
test "liste":
    doğrula uzunluk(sayılar) = 3
test "nesne":
    doğrula top.x = 0
test "dolaylı":
    kazan()
    doğrula puan = 1
test "motorun doldurduğu liste":
    doğrula uzunluk(engeller) = 3
test "motorlu komutun değiştirdiği değer":
    doğrula can = 5
test "yazının içinde":
    yazdır "{top.x}"
test "kayıt":
    doğrula dosya.yükle("rekor") = 5
''')
        self.assertEqual(kod, 0, c)
        for ad in ("hesap", "değer", "tür", "liste"):
            self.assertIn(f"✓ {ad}\n", c)
        for ad in ("nesne", "dolaylı", "motorun doldurduğu liste", "motorlu komutun değiştirdiği değer",
                   "yazının içinde", "kayıt"):
            self.assertIn(f"– {ad}: atlandı\n", c)
        self.assertIn("10 test: 4 geçti, 6 atlandı.", c)
        self.assertIn("oyun açılmadan çalışır", c)

    def test_kalan_test_yine_kalir(self):
        kod, c = self.calistir(BAS + 'test "yanlış":\n    doğrula iki_kat(4) = 9\ntest "n":\n    doğrula top.x = 0\n')
        self.assertEqual(kod, 1)
        self.assertIn("✗ yanlış — ", c)
        self.assertIn("2 test: 0 geçti, 1 atlandı, 1 kaldı.", c)

    def test_kitapliklar(self):
        """Oyun kullanan kitaplığa bakan test atlanır, oyunsuz kitaplığın hesabı denenir."""
        kod, c = self.calistir(
            'kullan oyun\nkullan "çizim.tyd" olarak ç\nkullan "hesap.tyd" olarak h\nk = ç.kur()\n'
            'test "hesap":\n    doğrula h.topla(1, 2) = 3\ntest "çizim":\n    doğrula ç.iki() = 2\n',
            {"çizim.tyd": "kullan oyun\nkomut kur():\n    ver oyun.kare(1, 2)\nkomut iki():\n    ver 2\n",
             "hesap.tyd": "komut topla(a, b):\n    ver a + b\n"})
        self.assertEqual(kod, 0, c)
        self.assertIn("✓ hesap\n", c)
        self.assertIn("– çizim: atlandı", c)

    def test_atlanan_yoksa_eskisi_gibi(self):
        kod, c = self.calistir('kullan oyun\ntest "x":\n    doğrula 1 = 1\n')
        self.assertEqual((kod, "1 test: 1 geçti. Hepsi tamam!" in c, "atlan" in c), (0, True, False), c)


if __name__ == "__main__":
    unittest.main()
