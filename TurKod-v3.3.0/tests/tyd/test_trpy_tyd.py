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
            yol = os.path.join(d, *(ad if "." in ad else ad + ".tyd").split("/"))
            os.makedirs(os.path.dirname(yol), exist_ok=True)
            with open(yol, "w", encoding="utf-8") as f:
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

    def test_ceviricinin_degistirdigi_adlar(self):
        """Çevirici o.puan yazısını o.score yapar; .tyd türü ikisini de tanır, listenin kendi komutları bozulmaz."""
        cikti, hatalar = self.calistir(
            "içe_aktar oy\no = oy.Oyuncu('Ece', puan=3)\nyazdır(o.puan, o.boyut(kenar=2), oy.kur(hız=5))\no.puan = 9\n"
            "o.puan += 1\nyazdır(o.puan, o.boyut(1), o)\nl = [1]\nl.sona_ekle(o.başlık)\nyazdır(l, o == oy.Oyuncu('Ece', puan=10))\n",
            oy='tür Oyuncu:\n    ad: yazı\n    puan: sayı = 7\n    başlık: yazı = "b"\n    komut boyut(kenar):\n'
               '        ver bu.puan * kenar\nkomut kur(hız):\n    ver hız + 1\n')
        self.assertEqual(hatalar, [])
        self.assertEqual(cikti.splitlines(), ["3 6 6", '10 10 Oyuncu(ad: "Ece", puan: 10, başlık: "b")', "[1, 'b'] Doğru"])

    def test_olmayan_alan_yine_soylenir(self):
        cikti, _ = self.calistir("içe_aktar kitap\nk = kitap.Kedi('a')\nyazdır(k.puan)\n")
        self.assertIn("Satır Numarası: 3", cikti)
        cikti, _ = self.calistir("içe_aktar kitap\nk = kitap.Kedi('a')\nk.puan = 3\n")
        self.assertIn("diye bir alan yok", cikti)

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

    def test_hazir_modul_ve_py_dosyasi_tyd_dosyasindan_once_gelir(self):
        """Klasördeki ilgisiz .tyd dosyası (yarım ya da pencereli olsa da) hazır modülün,
        .py dosyasının ve paket klasörünün yerine geçmez."""
        cikti, hatalar = self.calistir(
            "içe_aktar rastgele\niçe_aktar json\niçe_aktar zaman\niçe_aktar yardimci\niçe_aktar paket.a\n"
            "yazdır(rastgele.tamsayı(1, 1), json.dumps([1]), zaman.strftime('%Y') > '2000')\n"
            "yazdır(yardimci.kim(), paket.a.kim())\n",
            **{"rastgele": "komut yarım(\n", "json": 'yazdır "tyd"\n', "zaman": 'pencere "A":\n    yazı "a"\n',
               "yardimci": 'komut kim():\n    ver "tyd"\n', "yardimci.py": "def kim():\n    return 'py'\n",
               "paket": 'komut kim():\n    ver "tyd"\n', "paket/a.trpy": "fonksiyon kim():\n    döndür 'trpy'\n"})
        self.assertEqual((hatalar, cikti.splitlines()), ([], ["1 [1] Doğru", "py trpy"]))

    def test_ayni_adli_iki_dosya_soylenir(self):
        """Alt klasörlerdeki aynı adlı dosyalar birbirinin yerine sessizce geçmez."""
        kitap = 'kullan "ortak.tyd" olarak ortak\nkomut f():\n    ver ortak.g()\n'
        ortak = 'komut g():\n    ver "%s"\n'
        _, hatalar = self.calistir(
            "den p1 içe_aktar kitap olarak k1\nden p2 içe_aktar kitap olarak k2\nyazdır(k1.f(), k2.f())\n",
            **{"p1/kitap": kitap, "p2/kitap": kitap, "p1/ortak": ortak % "p1", "p2/ortak": ortak % "p2"})
        self.assertEqual(len(hatalar), 1, hatalar)
        self.assertIn("Aynı adlı iki dosya var", hatalar[0])
        self.assertIn("p1/ortak.tyd", hatalar[0])
        self.assertIn("p2/ortak.tyd", hatalar[0])
        for ek, ad in (({"ortak.trpy": "fonksiyon g():\n    döndür 'kök'\n"}, "ortak.trpy"),
                       ({"ortak.py": "def g():\n    return 'kök'\n"}, "ortak.py")):
            _, hatalar = self.calistir(
                "içe_aktar ortak\nden p1 içe_aktar kitap olarak k1\nyazdır(ortak.g(), k1.f())\n",
                **{"p1/kitap": kitap, "p1/ortak": ortak % "p1", **ek})
            self.assertEqual(len(hatalar), 1, hatalar)
            self.assertIn(f"Aynı adlı iki dosya var: {ad} ve p1/ortak.tyd", hatalar[0])

    def test_ayni_dosya_iki_yerden_kullanilabilir(self):
        cikti, hatalar = self.calistir(
            "içe_aktar kitap\niçe_aktar bir\niçe_aktar iki\nyazdır(kitap.üç_katı(1), bir.f(), iki.f())\n",
            bir='kullan "kitap.tyd" olarak kitap\nkomut f():\n    ver kitap.üç_katı(2)\n',
            iki='kullan "kitap.tyd" olarak kitap\nkomut f():\n    ver kitap.üç_katı(3)\n')
        self.assertEqual((hatalar, cikti.split()), ([], ["3", "6", "9"]))

    def test_birebir_kopya_dosyalar_calisir(self):
        """Her klasöre konmuş aynı ortak.tyd sorun değildir."""
        kitap = 'kullan "ortak.tyd" olarak ortak\nkomut f():\n    ver ortak.g()\n'
        ortak = 'komut g():\n    ver "aynı"\n'
        cikti, hatalar = self.calistir(
            "den p1 içe_aktar kitap olarak k1\nden p2 içe_aktar kitap olarak k2\nyazdır(k1.f(), k2.f())\n",
            **{"p1/kitap": kitap, "p2/kitap": kitap, "p1/ortak": ortak, "p2/ortak": ortak})
        self.assertEqual((hatalar, cikti.split()), ([], ["aynı", "aynı"]))

    def test_tydde_ayni_adli_iki_dosya_soylenir(self):
        ortak = 'komut g():\n    ver "%s"\n'
        _, hatalar = self.calistir("içe_aktar ana2\n", **{
            "ana2": 'kullan "p1/ortak.tyd" olarak a\nkullan "p2/ortak.tyd" olarak b\nyazdır a.g(), b.g()\n',
            "p1/ortak": ortak % "p1", "p2/ortak": ortak % "p2"})
        self.assertIn("Aynı adlı iki dosya var: p1/ortak.tyd ve p2/ortak.tyd", hatalar[0])

    def test_hata_dogru_dosyayi_gosterir(self):
        """Kökteki kitap.trpy, paketteki kitap.tyd sanılmaz; alt klasördeki dosya yoluyla yazılır."""
        trpy = "fonksiyon böl(a, b):\n    sonuç = a\n    döndür sonuç / b\n"
        cikti, _ = self.calistir("içe_aktar kitap\niçe_aktar paket.kitap\nyazdır(kitap.böl(5, 0))\n",
                                 **{"kitap.trpy": trpy, "paket/kitap": KITAP})
        self.assertIn("Dosya: kitap.trpy\nSatır Numarası: 3", cikti)
        for uzanti, kod, satir in ((".tyd", KITAP, 11), (".trpy", trpy, 3)):
            cikti, _ = self.calistir("den paket içe_aktar hesap\nyazdır(hesap.böl(5, 0))\n",
                                     **{"paket/hesap" + uzanti: kod})
            self.assertIn(f"Dosya: paket/hesap{uzanti}\nSatır Numarası: {satir}", cikti)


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
        with open(b, "w", encoding="utf-8") as f:
            f.write('kullan oyun\ntest "x":\n    doğrula 1 = 1\n')
        kod, cikti = calistir(d)                    # oyun: motor istemeyen test çalışır
        self.assertEqual(kod, 0)
        self.assertIn("2 dosya: bütün testler geçti.", cikti)
        with open(b, "w", encoding="utf-8") as f:
            f.write('kullan oyun\ntest "x":\n    doğrula oyun.genişlik() = 1\n')
        kod, cikti = calistir(d)                    # motor isteyen test atlanır; proje başarısız sayılmaz
        self.assertEqual(kod, 0)
        self.assertIn("2 dosya: 1 geçti, 1 oyunda atlanan test var: " + os.path.join("alt", "b.tyd"), cikti)
        with open(b, "w", encoding="utf-8") as f:
            f.write('kullan oyun\ntest "x":\n    doğrula 1 =\n')
        kod, cikti = calistir(d)                    # yazım yanlışı: çalıştırılamayan dosya
        self.assertEqual(kod, 1)
        self.assertIn("2 dosya: 1 geçti, 1 dosyanın testleri çalıştırılamadı: " + os.path.join("alt", "b.tyd"), cikti)


if __name__ == "__main__":
    unittest.main()
