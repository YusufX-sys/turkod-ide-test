"""Akıllı Düzelt TYD'de: yanlış düzeltme yapmaz, düzeltemediğini anlatır, doğru programa dokunmaz."""
import os
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from tests.tyd.duzeltme_vakalari import DOGRULAR, V  # noqa: E402
from turkod_ide import ogrenme, tyd_duzeltici  # noqa: E402
from turkod_ide.diller.tyd_dili import dogrula  # noqa: E402
from turkod_ide.ide_core import IDECore  # noqa: E402
from turkod_ide.tyd import duzeltmeler  # noqa: E402

_core = None


def core():
    global _core
    if _core is None:
        _core = IDECore()
        _core.ai_hazir_mi = lambda *a, **k: (False, "")      # yapay zekâ bu testlerde kapalı
    return _core


def duzelt(kod, **k):
    return core().duzelt_kod(kod, dosya="a.tyd", **k)


def _yalin(kod):
    return [s.rstrip() for s in kod.split("\n") if s.strip()]


class AkilliDuzelt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        duzeltmeler.SIKI = True          # aday üretirken çıkan iç yanlış gizlenmesin
        core()

    @classmethod
    def tearDownClass(cls):
        duzeltmeler.SIKI = False

    def test_vakalar(self):
        with ThreadPoolExecutor(3) as havuz:
            sonuclar = list(havuz.map(lambda v: duzelt(v[1]), V))
        for (ad, yanlis, dogrular), r in zip(V, sonuclar):
            with self.subTest(ad):
                self.assertTrue(r["ok"], r)
                if dogrular:
                    self.assertIn(_yalin(r["kod"]), [_yalin(d) for d in dogrular], ad)
                    continue
                self.assertEqual(_yalin(r["kod"]), _yalin(yanlis))
                self.assertNotEqual(r["rapor"]["durum"], "ok")
                self.assertTrue(any(u["oneri"] for u in r["rapor"]["uyarilar"]), r["rapor"])

    def test_dogru_programlara_dokunulmaz(self):
        cozumler = []

        def gez(v):
            if isinstance(v, dict):
                if isinstance(v.get("cozum"), str) and dogrula(v["cozum"]).basarili:
                    cozumler.append(v["cozum"])
                for x in v.values():
                    gez(x)
            elif isinstance(v, (list, tuple)):
                for x in v:
                    gez(x)
        for ad in dir(ogrenme):
            if isinstance(getattr(ogrenme, ad), (list, dict)):
                gez(getattr(ogrenme, ad))
        cozumler = list(dict.fromkeys(cozumler))
        self.assertGreater(len(cozumler), 25)
        for kod in cozumler:
            with self.subTest(kod[:60]):
                r = duzelt(kod, calistirma_izni=False)
                self.assertEqual(_yalin(r["kod"]), _yalin(kod))
                self.assertEqual(r["rapor"]["durum"], "ok")

    def test_tuhaf_ama_dogru_programlar(self):
        with ThreadPoolExecutor(3) as havuz:
            sonuclar = list(havuz.map(duzelt, DOGRULAR))
        for kod, r in zip(DOGRULAR, sonuclar):
            with self.subTest(kod[:60]):
                self.assertEqual(_yalin(r["kod"]), _yalin(kod))
                self.assertEqual(r["rapor"]["durum"], "ok")

    def test_her_duzeltme_anlatilir(self):
        r = duzelt('yaş = girdi("Yaşın? ")\neger yaş => 10\n    yazdır "büyük\n')
        self.assertEqual(r["kod"].rstrip(), 'yaş = sayıya(girdi("Yaşın? "))\neğer yaş >= 10:\n    yazdır "büyük"')
        for d in r["rapor"]["duzeltmeler"]:
            self.assertTrue(d["satir"] and d["baslik"] and len(d["aciklama"]) > 30, d)
        self.assertIn("Şimdi:", r["rapor"]["duzeltmeler"][0]["aciklama"])

    def test_son_soz_dogrudur(self):
        """Kuşku, tahmin ya da kalan yanlış varken "hatasız çalışıyor" ya da "hata bulamadım" denmez."""
        def soz(kod):
            r = duzelt(kod)
            return r["mesaj"], r["rapor"]
        for ad, kod, anahtar in (
                ("tahmin: sabit", "sabit K = 1\nK = 2\nyazdır K\n", "sabit"),
                ("tahmin: ve ile veya", "a = doğru\neğer a ve a veya a:\n    yazdır 1\n", "parantez"),
                ("tahmin: hangi satırlar içeride", 'n = 4\neğer n < 5:\nyazdır "a"\nyazdır "b"\n', 'yazdır "b"'),
                ("tahmin: tırnak nerede kapanıyor", 'yaş = 11\nyazdır "Yaşın, yaş\n', "tırnağı en sona"),
                ("tahmin: sözlükteki ad", 's = sözlük("anne": 1)\nyazdır s.al("ane")\n', "başka bir şeyse"),
                ("tahmin: koşula bağlı değer", 'x = 1\neğer x > 5:\n    y = "a"\nyazdır y\n', "y ne olsun"),
                ("tahmin: birkaç satır birlikte düzelirken", "a = doğru\n" + "eğer a ve a veya a:\n    yazdır 1\n" * 4, "parantez"),
                ("tahmin: sıra 0'dan mı 1'den mi", "l = liste(1, 2, 3)\nyazdır l[1]\n", "l.öğe(2)"),
                ("tahmin: cevaplar toplanacak mı", 'a = girdi("Birinci: ")\nb = girdi("İkinci: ")\nyazdır "Toplam:", a + b\n',
                 "yan yana"),
                ("kuşku: yazı ile sayı hiç eşit olmaz", 'x = "7"\nyazdır x = 7\n', "hiç eşit olmaz"),
                ("kuşku: 0'dan sayılan sıra", "l = [4, 5, 6]\ni = 1\nprint(l[i])\n", "l.öğe(i + 1)"),
                ("kuşku: cevapsız komut", 'komut f():\n    yazdır 1\ns = f()\nyazdır "S: " + s\n', ""),
                ("kuşku: binlik nokta", "maaş = 40.000\nyazdır maaş\n", "40000"),
                ("kuşku: ondalık virgül", "yazdır 3,5 * 2\n", "3.5"),
                ("kuşku: hesapla durmadan artırıyor",
                 "s = 0\nkomut artır():\n    s = s + 1\n    ver s\nhesapla iki = artır() * 2\nyazdır iki\n", "hesapla"),
                ("kuşku: komutun kendisi", "komut kare(n):\n    ver n * n\nyazdır kare\n", "kare(")):
            with self.subTest(ad):
                mesaj, rapor = soz(kod)
                self.assertNotIn("hatasız çalışıyor", mesaj)
                self.assertNotIn("bulamadım", mesaj)
                self.assertTrue(any(anahtar in u["baslik"] + u["oneri"] for u in rapor["uyarilar"]), rapor["uyarilar"])
        self.assertIn("hatasız çalışıyor", soz("a = 5\nyazdır a / 2)\n")[0])
        self.assertIn("hatasız çalışıyor", soz("l = [4, 5]\nfor i in range(len(l)):\n    print(l[i])\n")[0])
        self.assertIn("bulamadım", soz("a = 5\nyazdır a / 2\n")[0])
        self.assertIn("bulamadım", soz('x = ""\n3 kez tekrarla:\n    yazdır x = 1\n    x = 1\n')[0])
        # Pencereli program çalıştırılıp denenmez: çalıştığı söylenemez
        self.assertNotIn("çalışıyor", soz('pencere "A"\n    yazı "a"\n')[0])

    def test_oneri_programa_uyar(self):
        """Programda girdi yokken girdi anlatılmaz; anlaşılan satırlar için boşuna uyarı verilmez."""
        def oneriler(kod):
            return " ".join(f"{u['baslik']} {u['oneri']}" for u in duzelt(kod)["rapor"]["uyarilar"])
        self.assertNotIn("girdi", oneriler('komut azalt(n):\n    ver n - 1\nyazdır azalt("beş")\n'))
        self.assertNotIn("girdi(", oneriler('l = liste("Ada")\nyazdır l.öğe(1) - 3\n'))
        self.assertNotIn("Liste", oneriler("yazdır doğru + 1\n"))
        s = oneriler('x = 5\nq w e r t y\nyazdır x\neğer x > 3:\n    yazdır "a"\n')
        self.assertNotIn("hizada", s)                       # yeri doğru olan satır
        self.assertNotIn('"c" adında', oneriler("a = 1\nb = 2\nc = a b\nyazdır c\n"))
        self.assertNotIn("yalnızca 5 yaz", oneriler("x = 5\neğer x < 3 q x = 5:\n    yazdır 1\n"))
        self.assertIn("a / b", oneriler("a = 6\nb = 2\nyazdır a : b\n"))
        self.assertIn("liste(85, 90)", oneriler("notlar = 85,90\nyazdır notlar\n"))
        self.assertIn("'merhaba'", oneriler('yazdır "Ali "merhaba" dedi"\n'))
        self.assertIn("* koy", oneriler("yazdır 2(3 + 4)\n"))
        self.assertIn("l.parça(2, 3)", oneriler("l = [1, 2, 3, 4]\nprint(l[1:3])\n"))

    def test_calisirken_cikan_yanlis(self):
        r = duzelt("a = 0\nyazdır 5\nyazdır 10 / a\n")
        self.assertEqual(r["rapor"]["durum"], "hata")
        u = r["rapor"]["uyarilar"][0]
        self.assertEqual(u["satir"], 3)
        self.assertIn("Sıfıra bölünemez", u["baslik"] + u["aciklama"])
        self.assertIn("eğer", u["oneri"])

    def test_bitmeyen_dongunun_satiri(self):
        r = duzelt("n = 1\ndoğru iken:\n    n = n + 1\n")
        self.assertEqual(r["rapor"]["durum"], "zaman_asimi")
        self.assertIn(r["rapor"]["uyarilar"][0]["satir"], (2, 3))

    def test_soru_soran_program_takilmaz(self):
        r = duzelt('cevap = ""\ncevap <> "elma" iken:\n    cevap = girdi("Meyve? ")\nyazdır "bildin"\n')
        self.assertEqual((r["rapor"]["durum"], r["rapor"]["duzeltmeler"]), ("ok", []))

    def test_riskler(self):
        self.assertEqual(core().calistirma_riskleri("yazdır 1\n", "a.tyd"), [])
        self.assertTrue(core().calistirma_riskleri('kullan dosya\ndosya.yaz("a.txt", "b")\n', "a.tyd"))
        self.assertTrue(core().calistirma_riskleri('kullan python "os" olarak os\n', "a.tyd"))
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "ic.tyd"), "w", encoding="utf-8") as f:
                f.write('kullan dosya\nkomut yaz():\n    dosya.yaz("a.txt", "b")\n')
            self.assertTrue(core().calistirma_riskleri('kullan "ic.tyd"\nic.yaz()\n', os.path.join(d, "ana.tyd")))

    def test_riskli_program_izinsiz_calismaz(self):
        with tempfile.TemporaryDirectory() as d:
            hedef = os.path.join(d, "iz.txt").replace("\\", "/")
            r = duzelt(f'kullan dosya\ndosya.yaz("{hedef}", "b"\n')
            self.assertFalse(os.path.exists(hedef))
        self.assertIn(', "b")', r["kod"])
        self.assertIn("çalıştırmadım", r["dogrulama"])

    def test_uzun_ve_cok_yanlisli_program_hizli(self):
        satirlar = "".join(
            f"komut hesap{i}(a, b):\n    c = a * {i} + b\n    eğer c > 10:\n        yazdır \"büyük\", c\n    ver c\n"
            for i in range(100)).split("\n")
        for i in range(3, len(satirlar), 20):
            satirlar[i] = satirlar[i].replace("yazdır", "yazdri").replace('"', "", 1)
        bas = time.perf_counter()
        r = duzelt("\n".join(satirlar), calistirma_izni=False)
        self.assertEqual(r["rapor"]["durum"], "ok")
        self.assertLess(time.perf_counter() - bas, 15)           # bu bilgisayarda 1-2 sn; CI makineleri yavaş olabilir

    def test_yapay_zeka_yalniz_yanlis_satira_dokunur(self):
        m = tyd_duzeltici.TydDuzeltici(core(), None, False)
        kod = 'yazdır "bir"\nyazdır "iki"\nyazdır "üç"\nyazdır "dört"\nyazdır (2 + 3 * 4\n'
        m._ai_istemi(kod, "")
        self.assertIsNone(m._ai_kodu_al('```tyd\nyazdır "BİR"\nyazdır "iki"\nyazdır "üç"\nyazdır "dört"\n'
                                        'yazdır (2 + 3) * 4\n```'))
        self.assertIn("(2 + 3) * 4", m._ai_kodu_al('```tyd\n' + kod.replace("(2 + 3 * 4", "(2 + 3) * 4") + '```'))

    def test_ic_yanlis_programi_bozmaz(self):
        eski = tyd_duzeltici.TydDuzeltici.calistir
        tyd_duzeltici.TydDuzeltici.calistir = lambda *a: 1 / 0
        yaz, sys.stderr = sys.stderr, open(os.devnull, "w", encoding="utf-8")
        try:
            r = duzelt("yazdır 1\n")
        finally:
            sys.stderr.close()
            sys.stderr = yaz
            tyd_duzeltici.TydDuzeltici.calistir = eski
        self.assertFalse(r["ok"])
        self.assertIn("değiştirilmedi", r["hata"])


if __name__ == "__main__":
    unittest.main()
