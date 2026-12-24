"""TürKod dilindeki (.trpy) program aynı klasördeki TYD dosyasını (.tyd) içe aktarır."""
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

from turkod_ide import calistirici, platform_katmani  # noqa: E402

KITAP = '''ÇARPAN = 3
komut üç_katı(x):
    ver x * ÇARPAN
tür Kedi:
    ad: yazı
    komut ses(kaç: sayı = 1):
        ver bağır(bu.ad) + " miyav".tekrar(kaç)
komut bağır(a):
    ver a.büyük()
komut böl(a, b):
    ver a / b
'''


class TrpyTyd(unittest.TestCase):
    def calistir(self, program, **dosyalar):
        d = tempfile.mkdtemp(prefix="trpy_tyd_")
        self.addCleanup(shutil.rmtree, d, True)
        for ad, kod in {"kitap": KITAP, **dosyalar}.items():
            with open(os.path.join(d, ad + ".tyd"), "w", encoding="utf-8") as f:
                f.write(kod)
        yol = os.path.join(d, "ana.trpy")
        with open(yol, "w", encoding="utf-8") as f:
            f.write(program)
        with contextlib.redirect_stdout(io.StringIO()):
            h = calistirici.Hazirlik(yol)
            if not h.hazirla():
                return "", h.hatalar
        self.addCleanup(h.temizle)
        r = subprocess.run(h.komut, cwd=h.cwd, capture_output=True, encoding="utf-8", timeout=60,
                           env=calistirici._ortam(), **platform_katmani.gizli_surec_ayarlari())
        return r.stdout, []

    def test_komut_tur_ve_deger(self):
        cikti, hatalar = self.calistir(
            "içe_aktar kitap\nden kitap içe_aktar Kedi, üç_katı\n"
            "yazdır(kitap.üç_katı(5), üç_katı(2), kitap.ÇARPAN)\nk = Kedi('tekir')\nyazdır(k.ses(2), k.ad)\n")
        self.assertEqual(hatalar, [])
        self.assertEqual(cikti.splitlines(), ["15 6 3", "TEKİR miyav miyav tekir"])

    def test_calisma_hatasi_tyd_dosyasini_ve_satirini_soyler(self):
        cikti, _ = self.calistir("içe_aktar kitap\nyazdır(kitap.böl(1, 0))\n")
        self.assertIn("Dosya: kitap.tyd", cikti)
        self.assertIn("Satır Numarası: 11", cikti)

    def test_tyd_dosyasi_baska_tyd_kullanir(self):
        cikti, hatalar = self.calistir(
            "içe_aktar üst\nyazdır(üst.altı_katı(2))\n",
            üst='kullan "kitap.tyd" olarak kitap\nkomut altı_katı(x):\n    ver kitap.üç_katı(x) * 2\n')
        self.assertEqual((cikti.split(), hatalar), (["12"], []))

    def test_yanlis_tyd_bir_kez_ve_dosyanin_adiyla_soylenir(self):
        _, hatalar = self.calistir("içe_aktar bozuk\nden bozuk içe_aktar f\n", bozuk="komut f(:\n    ver 1\n")
        self.assertEqual(len(hatalar), 1, hatalar)
        self.assertTrue(hatalar[0].startswith("bozuk.tyd: 1. satır"), hatalar)

    def test_pencereli_tyd_ice_aktarilmaz(self):
        _, hatalar = self.calistir("içe_aktar p\n", p='pencere "A":\n    yazı "a"\n')
        self.assertIn("pencere ya da oyun", hatalar[0])


class KlasorTesti(unittest.TestCase):
    def test_klasordeki_butun_testler(self):
        """turkod test <klasör>: testi olan her dosya çalışır, kalan dosyalar adıyla söylenir."""
        d = tempfile.mkdtemp(prefix="tyd_testler_")
        self.addCleanup(shutil.rmtree, d, True)
        os.mkdir(os.path.join(d, "alt"))
        for ad, kod in (("a.tyd", 'komut iki(x):\n    ver x * 2\ntest "iki":\n    doğrula iki(2) = 4\n'),
                        ("alt/b.tyd", 'kullan "../a.tyd" olarak a\ntest "yanlış":\n    doğrula a.iki(2) = 5\n'),
                        ("c.tyd", "yazdır 1\n")):
            with open(os.path.join(d, ad), "w", encoding="utf-8") as f:
                f.write(kod)

        def calistir(*arg):
            r = subprocess.run([sys.executable, "-X", "utf8", "-c",
                                "import sys; from turkod_ide.calistirici import cli_main; "
                                "sys.exit(cli_main(sys.argv[1:]))", "test", *arg],
                               cwd=KOK, capture_output=True, encoding="utf-8", timeout=60,
                               **platform_katmani.gizli_surec_ayarlari())
            return r.returncode, r.stdout
        kod, cikti = calistir(d)
        self.assertEqual(kod, 1)
        self.assertIn("✓ iki", cikti)
        self.assertIn("2 dosya: 1 geçti, 1 dosyada kalan test var: " + os.path.join("alt", "b.tyd"), cikti)
        a, b = os.path.join(d, "a.tyd"), os.path.join(d, "alt", "b.tyd")
        kod, cikti = calistir(a, b)                 # ikinci dosya sessizce atlanıyordu
        self.assertEqual(kod, 1)
        self.assertIn("kalan test var: " + b, cikti)
        os.remove(b)
        kod, cikti = calistir(d)
        self.assertEqual(kod, 0)
        self.assertIn("1 dosya: bütün testler geçti.", cikti)


if __name__ == "__main__":
    unittest.main()
