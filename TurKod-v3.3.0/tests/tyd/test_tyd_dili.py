"""TYD bağdaştırıcısı: denetim, çalıştırma klasörü hazırlığı, ifade çevirisi."""
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.diller import dil_bul  # noqa: E402


class TydDili(unittest.TestCase):
    def setUp(self):
        self.dizin = tempfile.mkdtemp(prefix="tyd_test_")
        self.hedef = tempfile.mkdtemp(prefix="tyd_hedef_")

    def tearDown(self):
        shutil.rmtree(self.dizin, ignore_errors=True)
        shutil.rmtree(self.hedef, ignore_errors=True)

    def yaz(self, ad, icerik):
        with open(os.path.join(self.dizin, ad), "w", encoding="utf-8") as f:
            f.write(icerik)
        return os.path.join(self.dizin, ad)

    def test_kayit(self):
        self.assertEqual(dil_bul("a.tyd").kimlik, "tyd")
        self.assertEqual(dil_bul("untitled:Adsız-3.tyd").kimlik, "tyd")
        self.assertEqual(dil_bul("untitled:3").kimlik, "turkod")
        self.assertEqual(dil_bul("a.tyd").yorum_isareti, "--")

    def test_dogrula_teshisler(self):
        s = dil_bul("a.tyd").dogrula("sonuç = 1\nyazdır sonuc\neger doğru:\n    yazdır 1\n")
        self.assertFalse(s.basarili)
        kodlar = [t["kod"] for t in s.teshisler]
        self.assertIn("TYD0201", kodlar)
        self.assertIn("TYD0901", kodlar)
        h = [t for t in s.teshisler if t["kod"] == "TYD0201"][0]
        self.assertEqual(h["oneriler"][0]["metin"], "sonuç")
        self.assertIn("mu demek istediniz", h["mesaj"])

    def test_obur_dil_bos_satirlarda_yavaslamaz(self):
        from turkod_ide import ast_katmani
        once = time.perf_counter()
        self.assertFalse(ast_katmani.tyd_ye_benziyor("\n" * 20000 + "yazdır(3\n"))
        self.assertLess(time.perf_counter() - once, 5)

    def test_obur_dilin_dosyasina_yazilan_kod(self):
        def ileti(dosya, kod):
            s = dil_bul(dosya).dogrula(kod)
            self.assertFalse(s.basarili, kod)
            return " ".join(h.mesaj for h in s.hatalar)
        for kod in ('yazdır "a"\n', 'x = 5\nyazdır x\n', '3 kez tekrarla:\n    yazdır "a"\n',
                    'komut f(x):\n    ver x\nyazdır f(3)\n', 'pencere "P":\n    yazı "a"\n'):
            m = ileti("a.trpy", kod)
            self.assertIn("TYD diliyle yazılmışa benziyor", m, kod)
            self.assertNotIn("Did you mean", m)
        self.assertIn("parantezle yazılır: yazdır(...)", ileti("a.trpy", 'yazdır "a"\n'))
        for kod in ('fonksiyon f(x):\n    döndür x\nyazdır(f(3))\n', 'içe_aktar math\nyazdır(3)\n',
                    'sınıf Kedi:\n    fonksiyon __init__(kendi, ad):\n        kendi.ad = ad\n'):
            self.assertIn("TürKod diliyle yazılmışa benziyor", ileti("a.tyd", kod), kod)
        # Emin olunamayan yerde öbür dilden söz edilmez.
        for kod in ('fonksiyon f():\n    yazdır "a"\n', 'x = 3 5\n', 'x = "komut f():"\nyazdır(x\n',
                    '# 3 kez tekrarla:\nyazdır(3\n', 'eğer x == 3:\n    3 kez tekrarla:\n        yazdır(x)\n', 'için i in aralık(3):\n    yazdır i\n'):
            m = ileti("a.trpy", kod)
            self.assertNotIn("benziyor", m, kod)
            self.assertNotIn("Did you mean", m)
        for kod in ('komut f(x):\n    döndür x\nyazdır f(3)\n', 'yazdır("a")\nx = [1, 2]\n',
                    'yazdır "fonksiyon f(x):"\nyazdır y\n', 'x = 3\neğer x > 2:\n    kır\n', 'x = 3\ndöndür x\n', 'x = 3\nyazdır y\n'):
            self.assertNotIn("benziyor", ileti("a.tyd", kod), kod)

    def calistir(self, ana):
        py, hata = dil_bul("a.tyd").hazirla(open(ana, encoding="utf-8").read(),
                                            self.dizin, self.hedef)
        self.assertIsNone(hata)
        with open(os.path.join(self.hedef, "program.py"), "w", encoding="utf-8") as f:
            f.write("import _tyd_calisma\n" + py)
        r = subprocess.run([sys.executable, "-X", "utf8", "program.py"], cwd=self.hedef,
                           capture_output=True, text=True, encoding="utf-8")
        return r.stdout + r.stderr

    def test_kullan_tyd_ve_trpy(self):
        self.yaz("hesap.tyd", "komut iki_katı(x):\n    ver x * 2\n")
        self.yaz("araç.trpy", "fonksiyon selam(ad):\n    döndür \"Selam \" + ad\n")
        ana = self.yaz("ana.tyd", 'kullan "hesap.tyd"\nkullan "araç.trpy" olarak a\n'
                                  'yazdır hesap.iki_katı(21), a.selam("Ece")\n')
        self.assertEqual(self.calistir(ana).strip(), "42 Selam Ece")

    def test_cember_kullan(self):
        self.yaz("b.tyd", 'kullan "a.tyd"\n')
        ana = self.yaz("a.tyd", 'kullan "b.tyd"\n')
        py, hata = dil_bul("a.tyd").hazirla(open(ana, encoding="utf-8").read(),
                                            self.dizin, self.hedef)
        self.assertIsNone(py)
        self.assertIn("çember", hata)

    def test_eksik_dosya(self):
        s = dil_bul("a.tyd").dogrula('kullan "yok.tyd"\n', self.dizin)
        self.assertIn("TYD0207", [t["kod"] for t in s.teshisler])

    def test_onizleme(self):
        from turkod_ide.diller.tyd_dili import onizleme
        r = onizleme('x = 1\npencere "A":\n    yazı "a" + x\n')
        self.assertTrue(r["pencereli"])
        self.assertEqual(r["hatalar"], [])
        self.assertEqual(r["ir"]["govde"][-1]["t"], "pencere")
        r = onizleme('pencere:\n    dugme "a"\n')
        self.assertIsNone(r["ir"])
        self.assertEqual(r["hatalar"][0]["satir"], 2)
        self.assertIn("düğme", r["hatalar"][0]["mesaj"])

    def test_ifade_cevir(self):
        d = dil_bul("a.tyd")
        self.assertEqual(d.ifade_cevir("puan * 2 + 1", "puan = 3\n"),
                         "_tyd_topla(_tyd_carp(puan, 2), 1)")
        self.assertEqual(d.ifade_cevir("uzunluk(l) = 2", "l = liste()\n"),
                         "(_tyd_uzunluk(l) == 2)")


if __name__ == "__main__":
    unittest.main()
