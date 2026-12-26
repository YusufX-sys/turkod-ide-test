"""Yapay zekâ TYD'de: sohbete giden kod bozulmaz, Kodi'nin yazdırdığı program TYD'dir ve denetlenir."""
import os
import re
import sys
import unittest
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide import kodi, tyd_yapay_zeka as z  # noqa: E402
from turkod_ide.diller import tyd_dili  # noqa: E402
from turkod_ide.ide_core import AIHatasi, IDECore  # noqa: E402

KOD = 'k = liste(70, 95)\nk içindeki her p için:\n    yazdır p\n'
DOGRU = 'komut selam(ad):\n    ver "Merhaba " + ad\nyazdır selam("Ece")'


class TydYapayZeka(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = IDECore()

    def cagri(self, *cevaplar):
        """_ai_api_cagri yerine sırayla bu cevapları veren taklit; gönderilenler listede kalır."""
        self.gonderilen = []
        sira = iter(cevaplar)

        def sahte(mesaj, **k):
            self.gonderilen.append((mesaj, k.get("sistem")))
            return next(sira)
        for ad, deger in (("_ai_api_cagri", sahte), ("ai_hazir_mi", lambda *a: (True, "")),
                          ("_gorev_atamasi", lambda g: ("groq", "model"))):
            y = mock.patch.object(self.core, ad, deger)
            y.start()
            self.addCleanup(y.stop)

    def test_ozetteki_ornekler_yanlissiz(self):
        for kod in (z.ORNEK_KONSOL, z.ORNEK_PENCERE, z.ORNEK_OYUN):
            r = tyd_dili.dogrula(kod)
            self.assertEqual([t for t in r.teshisler if t["onem"] != "bilgi"], [], kod)

    def test_kodinin_yonergesindeki_tyd_sozcukleri_gecerli(self):
        kod = ('komut topla(a, b):\n    ver a + b\nl = liste(1, 2)\nl.ekle(3)\na = 3\neğer a = 3:\n    yazdır l.öğe(1)\n'
               'değilse eğer a = 4:\n    yazdır topla(1, 2)\ndeğilse:\n    yazdır "Merhaba"\n3 kez tekrarla:\n    yazdır 1\n'
               'l içindeki her x için:\n    yazdır x\ni = 0\ni < 3 iken:\n    i = i + 1\ndene:\n    yazdır 1\nolmazsa:\n    yazdır 2\n')
        self.assertTrue(tyd_dili.dogrula(kod).basarili)
        satir = kodi.KIMLIK.split("İkinci dil TYD")[1].split("\n- ")[0]
        for parca in re.findall(r"`([^`]+)`", satir):
            if parca not in ("--", "kullan oyun", 'pencere "Ad":'):
                self.assertIn(parca, kod)

    def test_sohbete_tyd_kodu_oldugu_gibi_gider(self):
        self.cagri("Bu kod notları yazdırır.\n```tyd\n" + KOD + "```")
        r = self.core.ai_sor("Bu ne yapıyor?", KOD, "notlar.tyd")
        mesaj, sistem = self.gonderilen[0]
        self.assertIn("```tyd\n" + KOD.strip(), mesaj)
        self.assertEqual(sistem, z.SISTEM)
        self.assertEqual(r["parcalar"][1], {"tip": "kod", "icerik": KOD.strip(), "dil": "tyd"})

    def test_aciklama_hata_ve_sadelestirme(self):
        self.cagri(*["tamam"] * 3)
        self.core.ai_kodu_acikla(KOD, "a.tyd")
        self.core.ai_hata_acikla(KOD, "Sıfıra bölünemez.", "a.tyd")
        self.core.ai_kodu_optimize(KOD, "a.tyd")
        for mesaj, sistem in self.gonderilen:
            self.assertIn("```tyd\n", mesaj)
            self.assertNotIn("TürKod", mesaj)
            self.assertEqual(sistem, z.SISTEM)

    def test_turkod_sekmesinde_eskisi_gibi(self):
        self.cagri("tamam")
        self.core.ai_sor("Bu ne?", "yazdır(1)\n", "a.trpy")
        self.assertIn("```python\nprint(1)", self.gonderilen[0][0])
        self.assertIsNone(self.gonderilen[0][1])

    def yazdir(self, eylem, mesaj, baglam=None):
        r = self.core._kodi_cevabi("Hemen!", [{"eylem": "kod_yaz", "hedef": "yeni_sekme", **eylem}],
                                   None, "kodi", mesaj, baglam)
        return next((e for e in r["eylemler"] if e["eylem"] == "kod_yaz"), None)

    def test_kodi_tyd_program_yazdirir(self):
        self.cagri(f"İşte:\n```tyd\n{DOGRU}\n```")
        e = self.yazdir({"istek": "selam veren program", "ad": "selam.trpy"}, "TYD ile selam programı yaz")
        self.assertEqual((e["ad"], e["kod"]), ("selam.tyd", DOGRU))
        self.assertEqual(self.gonderilen[0][1], z.SISTEM)

    def test_yanlis_program_once_akilli_duzeltle_sonra_modelle_duzelir(self):
        self.cagri("```tyd\nx = 3\neğer x == 3:\n    yazdır \"üç\"\n```")
        e = self.yazdir({"istek": "x üç mü", "ad": "a.tyd"}, "x üç mü diye bak")
        self.assertIn("eğer x = 3:", e["kod"])
        self.assertEqual(len(self.gonderilen), 1)
        bozuk = "```tyd\ndef f(x):\n    return [i for i in x]\nprint(f((1)))\n```"
        self.cagri(bozuk, f"```tyd\n{DOGRU}\n```")
        e = self.yazdir({"istek": "selam", "ad": "a.tyd"}, "selam yaz")
        self.assertEqual(e["kod"], DOGRU)
        self.assertIn("satır", self.gonderilen[1][0])

    def test_kisa_yazilan_islem_modele_sorulmadan_duzelir(self):
        """`puan += 1` düzelince satır çok değişmiş görünür ama iş aynıdır."""
        from turkod_ide import tyd_yapay_zeka
        for eski, yeni in (("puan += 1", "puan = puan + 1"), ("puan -= b + 1", "puan = puan - (b + 1)"),
                           ("puan++", "puan = puan + 1"), ("puan *= 2", "puan = puan * 2")):
            kod = f"b = 1\npuan = 3\n{eski}\nyazdır puan, b\n"
            self.assertEqual(tyd_yapay_zeka.onar(self.core, kod), kod.replace(eski, yeni))
        for satir in ("puan = 1", "puan += 1 yaz", "-- puan += 1", 'yazdır "a += 1"'):
            self.assertEqual(tyd_yapay_zeka._uzun_yazilis(satir).count("="), satir.count("="))

    def test_hep_yanlis_yazilan_program_verilmez(self):
        bozuk = "```tyd\ndef f(x):\n    return [i for i in x]\nprint(f((1)))\n```"
        self.cagri(*[bozuk] * 3)
        self.assertIsNone(self.yazdir({"istek": "bir şey", "ad": "a.tyd"}, "yaz"))

    def test_etkin_dosyaya_yazarken_dosyanin_dili(self):
        b = {"aktif_sekme": "oyunum.tyd", "aktif_kod": 'komut selam(ad):\n    ver "Merhaba " + ad\n'}
        self.cagri('```tyd\nyazdır selam("Ali")\n```')
        e = self.yazdir({"istek": "Ali'ye selam", "hedef": "imlec"}, "buraya ekle", b)
        self.assertEqual(e["kod"], 'yazdır selam("Ali")')
        self.assertFalse(kodi.tyd_istegi_mi({"hedef": "degistir"}, "tyd", {"aktif_sekme": "a.trpy"}))
        self.assertFalse(kodi.tyd_istegi_mi({"hedef": "yeni_sekme"}, "python programı yaz", b))
        self.assertTrue(kodi.tyd_istegi_mi({"hedef": "yeni_sekme"}, "bir oyun yaz", b))

    def imlece(self, dosya, satir, *cevaplar):
        """Modelin bu cevaplarıyla imlece kod yazdırır: (kod_yaz eylemi ya da None, istek sayısı)."""
        self.cagri(*[f"```tyd\n{c}\n```" for c in cevaplar])
        e = self.yazdir({"istek": "şunu ekle", "hedef": "imlec"}, "buraya ekle",
                        {"aktif_sekme": "a.tyd", "aktif_kod": dosya, "imlec_satir": satir})
        return e, len(self.gonderilen)

    def test_imlece_eklenen_kod_yerinde_denetlenir(self):
        pencere = 'puan = 0\npencere "A":\n    yazı puan\n'
        dugme = 'düğme "Sıfırla":\n    tıklanınca:\n        puan = 0'
        dongu = "aralık(1, 5) içindeki her i için:\n    yazdır i\n"
        for dosya, satir, kod, girinti in (
                (pencere, 3, dugme, 4), (pencere, 4, dugme, 4), (pencere, 2, dugme, 4), (pencere, None, dugme, 4),
                (pencere + "    \n", 4, dugme, 4),
                (dongu, 2, "eğer i = 3:\n    dur", 4), (dongu, 1, "eğer i = 3:\n    dur", 4),
                (dongu, 3, 'yazdır "Bitti"', 0), (pencere, 1, "can = 3", 0),
                ("x = 3\neğer x >\n", 3, 'yazdır "Merhaba"', 0), ("x = 3\neğer x >\n", 2, "yazdır x", 0)):
            with self.subTest(f"{satir}. satır: {kod}"):
                e, istek = self.imlece(dosya, satir, kod)
                self.assertEqual((e["kod"], e.get("girinti", 0), istek), (kod, girinti, 1))

    def test_imlece_eklenen_yanlis_kod_duzelttirilir(self):
        e, istek = self.imlece("x = 3\neğer x >\n", 3, "yazdır y", "yazdır x")
        self.assertEqual((e["kod"], istek), ("yazdır x", 2))
        self.assertIn("satır 1", self.gonderilen[1][0])      # modelin kendi satırı; dosyadaki yanlış söylenmez
        self.assertNotIn("satır 2", self.gonderilen[1][0])
        # İkinci pencere dosyayı bozar: yanlış eklenen satırda olmasa da kabul edilmez.
        e, istek = self.imlece('pencere "A":\n    yazı 1\n', 3, *['pencere "B":\n    yazı 2'] * 3)
        self.assertEqual((e, istek), (None, 3))

    def test_uzun_dosyada_imlecin_yeri_bilinir(self):
        dosya = "".join(f"değer_{i} = {i}\n" for i in range(400)) + 'pencere "A":\n    yazı değer_399\n'
        self.cagri('```tyd\ndüğme "B"\n```')
        e = self.yazdir({"istek": "düğme", "hedef": "imlec"}, "ekle",
                        {"aktif_sekme": "a.tyd", "aktif_kod": dosya[:2400], "aktif_kod_tam": dosya, "imlec_satir": 402})
        self.assertEqual((e["kod"], e["girinti"]), ('düğme "B"', 4))
        self.assertIn("yazı değer_399", self.gonderilen[0][0])
        self.assertLess(len(self.gonderilen[0][0]), 5000)

    def test_verilemeyen_kodda_neden_dogru_soylenir(self):
        eylem = {"eylem": "kod_yaz", "hedef": "yeni_sekme", "istek": "bir şey", "ad": "a.tyd"}
        self.cagri(*["```tyd\nprint(f((1)))\n```"] * 3)
        r = self.core._kodi_cevabi("", [dict(eylem)], None, "kodi", "yaz", None)
        self.assertIn("yanlış kaldı", r["cevap"])
        self.assertNotIn("ulaşamadım", r["cevap"])
        with mock.patch.object(self.core, "_ai_api_cagri", side_effect=AIHatasi("bağlantı yok")):
            r = self.core._kodi_cevabi("", [dict(eylem)], None, "kodi", "yaz", None)
        self.assertIn("ulaşamadım", r["cevap"])

    def test_turkod_kodu_tyd_dosyasinda_acilmaz(self):
        for mesaj in ("TürKod'da bir oyun yap", "TürKod programını açtım, bana bir program yaz"):
            self.cagri("```python\nprint(1)\n```")
            e = self.yazdir({"istek": "oyun", "ad": "oyun.tyd"}, mesaj, {"aktif_sekme": "a.tyd"})
            self.assertEqual((e["ad"], e["kod"]), ("oyun.trpy", "yazdır(1)"))

    # ------------------------------------------------ yazarken gelen soluk öneriler
    def oner(self, cevap, once, sonra="", dosya="a.tyd"):
        self.core.__dict__.pop("_hayalet_onbellek", None)
        with mock.patch.object(self.core, "_gorev_atamasi", lambda g: ("groq", "m")), \
                mock.patch("turkod_ide.ai.sohbet", return_value=cevap) as s:
            r = self.core.ai_hayalet_tamamla(once, sonra, dosya, zorla=True)
        self.istek = s.call_args
        return r["oneri"]

    def test_oneri_tyd_ile_istenir_ve_cevrilmez(self):
        self.core.ayarlar.ayarlar["ai_tamamlama_cok_satir"] = True
        once = "l = liste(3, 5)\nl içindeki her n için:"
        self.assertEqual(self.oner("yazdır n", once), "\n    yazdır n")
        self.assertIn("TYD", self.istek.kwargs["sistem"])
        self.assertIn("```tyd\n" + once, self.istek.args[2][0]["content"])
        self.assertEqual(self.oner("yazdır l.öğe(1)", "l = liste(3, 5)"), "\nyazdır l.öğe(1)")
        self.assertEqual(self.oner("eğer x > 2:\n    yazdır x", "x = 3\n"), "eğer x > 2:\n    yazdır x")

    def test_yanlis_oneri_gosterilmez(self):
        self.core.ayarlar.ayarlar["ai_tamamlama_cok_satir"] = True
        for cevap in ("print(n)", "yazdır m", "for i in range(3):", "yazdır l[0]"):
            self.assertEqual(self.oner(cevap, "l = liste(3, 5)\nl içindeki her n için:\n    "), "", cevap)

    def test_turkod_onerisi_degismedi(self):
        self.assertEqual(self.oner("print(x)", "x = 3\n", dosya="a.trpy"), "yazdır(x)")

    def test_baglamda_kodun_dili_yazar(self):
        metin = kodi._durum_metni({"aktif_sekme": "a.tyd", "aktif_kod": KOD, "secili_kod": "yazdır p"})
        self.assertIn("```TYD\n" + KOD, metin)
        self.assertNotIn("```TürKod", metin)


if __name__ == "__main__":
    unittest.main()
