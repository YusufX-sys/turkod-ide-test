"""Hata ayıklayıcı uçtan uca: gerçek alt süreçte TürKod programı çalıştırılır;
kesme noktası, adım (F10/F11/dışına), değişken değeri değiştirme, koşullu ve
"N. geçişte" kesme noktası, istisnada durma, duraklatma, oturumu yarıda
durdurma ve izlenen ifadeler sınanır.

Zaman aşımları cömerttir (yavaş CI makinelerinde de kararlı); testler olay
sırasına bakar, süreye bakmaz.

Çalıştırma (proje kökünde):
    python -m unittest tests.test_hata_ayiklayici_uctan_uca
"""
import contextlib
import io
import os
import queue
import shutil
import sys
import tempfile
import time
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

_SANAL_EV = tempfile.mkdtemp(prefix="turkod_dbg_ev_")
import atexit  # noqa: E402
atexit.register(shutil.rmtree, _SANAL_EV, True)
for _degisken in ("USERPROFILE", "HOME", "LOCALAPPDATA"):
    os.environ[_degisken] = _SANAL_EV

with contextlib.redirect_stdout(io.StringIO()):
    from turkod_ide.ide_core import IDECore  # noqa: E402

_CORE = None
_SURE = 60  # tek bir olay için en uzun bekleme (sn)


def core():
    global _CORE
    if _CORE is None:
        with contextlib.redirect_stdout(io.StringIO()):
            _CORE = IDECore()
    return _CORE


class _Oturum:
    def __init__(self, test, kod, bp, **kw):
        self.test = test
        self.olaylar = queue.Queue()
        self.cikti = []
        self.cikis = queue.Queue()
        c = core()
        # Arayüz her başlatmada koşul / isabet / izleme listesini gönderir;
        # önceki testin ayarları bu oturuma sızmasın.
        kw.setdefault("kosullar", {})
        kw.setdefault("isabetler", {})
        kw.setdefault("izlenenler", [])
        self.sonuc = c.debug_baslat(kod, bp, False, self.cikti.append, self.cikis.put,
                                    lambda ad, veri: self.olaylar.put((ad, veri)),
                                    None, **kw)
        test.assertTrue(self.sonuc.get("ok"), self.sonuc)
        test.addCleanup(c.debug_durdur)

    def bekle(self, istenen="debug_durdu"):
        """İstenen olayı bekler; program önce biterse test düşer."""
        son = time.monotonic() + _SURE
        while True:
            kalan = son - time.monotonic()
            if kalan <= 0:
                self.test.fail(f"{istenen} olayı {_SURE} sn içinde gelmedi")
            try:
                ad, veri = self.olaylar.get(timeout=kalan)
            except queue.Empty:
                continue
            if ad == istenen:
                return veri
            if ad == "debug_bitti":
                self.test.fail(f"program {istenen} olmadan bitti; çıktı: {self.metin()!r}")

    def bitis(self):
        veri = self.bekle("debug_bitti")
        return veri["cikis_kodu"]

    def metin(self):
        return "".join(self.cikti).replace("\r\n", "\n")

    @staticmethod
    def degerler(durus, alan="kuresel"):
        return {d["ad"]: d["deger"] for d in durus.get(alan, [])}


KARE = ("fonksiyon kare(n):\n"      # 1
        "    s = n * n\n"            # 2
        "    döndür s\n"             # 3
        "a = 3\n"                    # 4
        "b = kare(a)\n"              # 5
        "yazdır('sonuç:', b)\n")     # 6


class KesmeNoktasiVeAdimTestleri(unittest.TestCase):
    def test_kesme_noktasinda_durur_ve_degiskenleri_gosterir(self):
        o = _Oturum(self, KARE, [5])
        d = o.bekle()
        self.assertEqual((d["satir"], d["neden"], d["fonksiyon"]), (5, "breakpoint", "ana program"))
        self.assertEqual(o.degerler(d).get("a"), "3")
        self.assertNotIn("b", o.degerler(d))  # 5. satır henüz çalışmadı
        core().debug_devam()
        self.assertEqual(o.bitis(), 0)
        self.assertIn("sonuç: 9", o.metin())

    def test_adim_uzerinden_fonksiyonun_icine_girmez(self):
        o = _Oturum(self, KARE, [5])
        self.assertEqual(o.bekle()["satir"], 5)
        self.assertTrue(core().debug_adim()["ok"])
        d = o.bekle()
        self.assertEqual((d["satir"], d["fonksiyon"]), (6, "ana program"))
        self.assertEqual(o.degerler(d).get("b"), "9")
        core().debug_devam()
        self.assertEqual(o.bitis(), 0)

    def test_icine_ve_disina(self):
        o = _Oturum(self, KARE, [5])
        self.assertEqual(o.bekle()["satir"], 5)
        self.assertTrue(core().debug_icine()["ok"])
        d = o.bekle()
        self.assertEqual((d["satir"], d["fonksiyon"]), (2, "kare"))
        self.assertEqual(o.degerler(d, "yerel"), {"n": "3"})
        self.assertEqual([c["fonksiyon"] for c in d["yigin"]], ["kare", "ana program"])
        self.assertTrue(core().debug_disina()["ok"])
        d = o.bekle()
        self.assertEqual(d["fonksiyon"], "ana program")
        self.assertIn(d["satir"], (5, 6))
        core().debug_devam()
        self.assertEqual(o.bitis(), 0)
        self.assertIn("sonuç: 9", o.metin())

    def test_hic_durmadan_sona_kadar(self):
        # Kesme noktası hiç çalışmayan bir satırda: program olduğu gibi biter.
        # (Derleyicinin attığı ölü kod -"eğer Yanlış:" bloğu- olmasın: oradaki
        # kesme noktası bilerek sonraki çalıştırılabilir satıra kayar.)
        kod = "x = 0\neğer x > 1:\n    yazdır('hiç')\nyazdır('çğıöşü bitti')\n"
        o = _Oturum(self, kod, [3])
        self.assertEqual(o.bitis(), 0)
        self.assertEqual(o.metin().strip(), "çğıöşü bitti")
        self.assertFalse(core().debug_durum()["calistiriliyor"])

    def test_adim_komutu_duraklamadan_reddedilir(self):
        self.assertFalse(core().debug_adim()["ok"])
        self.assertFalse(core().debug_devam()["ok"])
        r = core().debug_degisken_ata("x", "1")
        self.assertFalse(r["ok"])
        self.assertIn("çalışmıyor", r["hata"])


class DegerDegistirmeTestleri(unittest.TestCase):
    def test_yerel_degisken_atamasini_program_kullanir(self):
        kod = ("fonksiyon f(n):\n"
               "    k = n * 2\n"
               "    yazdır('k =', k)\n"
               "    döndür k\n"
               "sonuç = f(5)\n"
               "yazdır('sonuç =', sonuç)\n")
        o = _Oturum(self, kod, [3])
        d = o.bekle()
        self.assertEqual(o.degerler(d, "yerel").get("k"), "10")
        r = core().debug_degisken_ata("k", "100")
        self.assertEqual(r, {"ok": True, "deger": "100"})
        core().debug_breakpoint_ayarla([])
        core().debug_devam()
        self.assertEqual(o.bitis(), 0)
        self.assertIn("k = 100", o.metin())
        self.assertIn("sonuç = 100", o.metin())

    def test_kuresel_degiskene_turkce_ifade_atanir(self):
        kod = "sayaç = 1\nliste = [1, 2]\nyazdır(sayaç, uzunluk(liste))\n"
        o = _Oturum(self, kod, [3])
        o.bekle()
        self.assertTrue(core().debug_degisken_ata("sayaç", "sayaç + 41")["ok"])
        r = core().debug_degisken_ata("liste", "[Doğru, Yanlış, Hiçlik]")
        self.assertEqual(r["ok"], True, r)
        core().debug_devam()
        self.assertEqual(o.bitis(), 0)
        self.assertEqual(o.metin().strip(), "42 3")

    def test_hatali_atama_ve_ad_turkce_hata(self):
        o = _Oturum(self, "x = 1\nyazdır(x)\n", [2])
        o.bekle()
        r = core().debug_degisken_ata("1x", "5")
        self.assertEqual(r, {"ok": False, "hata": "Geçersiz değişken adı."})
        r = core().debug_degisken_ata("x", "tanımsız_ad + 1")
        self.assertFalse(r["ok"])
        self.assertNotIn("NameError", r["hata"])
        self.assertNotIn("is not defined", r["hata"])
        # Başarısız atama değeri değiştirmez.
        core().debug_devam()
        self.assertEqual(o.bitis(), 0)
        self.assertEqual(o.metin().strip(), "1")

    def test_degerlendir_ve_izlenenler(self):
        kod = "liste = [3, 1, 2]\ntoplam = 0\nyazdır(toplam)\n"
        o = _Oturum(self, kod, [3], izlenenler=["uzunluk(liste)", "toplam + 1", "yok_böyle"])
        d = o.bekle()
        izl = {i["ifade"]: i for i in d["izlenenler"]}
        self.assertEqual(izl["uzunluk(liste)"]["deger"], "3")
        self.assertEqual(izl["toplam + 1"]["deger"], "1")
        self.assertIsNone(izl["yok_böyle"]["deger"])
        self.assertTrue(izl["yok_böyle"]["hata"])
        r = core().debug_degerlendir("sıralanmış(liste)")
        self.assertEqual(r, {"ok": True, "deger": "[1, 2, 3]"})
        r = core().debug_degerlendir("")
        self.assertEqual(r, {"ok": False, "hata": "İfade boş."})
        core().debug_devam()
        self.assertEqual(o.bitis(), 0)


class KosulluKesmeNoktasiTestleri(unittest.TestCase):
    DONGU = ("toplam = 0\n"
             "için i içinde aralık(10):\n"
             "    toplam = toplam + i\n"
             "yazdır('toplam', toplam)\n")

    def test_kosul_dogru_olunca_durur(self):
        o = _Oturum(self, self.DONGU, [3], kosullar={"3": "i == 7"})
        d = o.bekle()
        degerler = o.degerler(d)
        self.assertEqual((degerler["i"], degerler["toplam"]), ("7", "21"))
        # Koşul bir daha tutmaz: devam program sonuna gider.
        core().debug_devam()
        self.assertEqual(o.bitis(), 0)
        self.assertIn("toplam 45", o.metin())

    def test_kosul_turkce_mantik_kelimeleriyle(self):
        o = _Oturum(self, self.DONGU, [3], kosullar={"3": "i > 2 ve i % 2 == 0"})
        self.assertEqual(o.degerler(o.bekle())["i"], "4")
        core().debug_devam()
        self.assertEqual(o.degerler(o.bekle())["i"], "6")
        core().debug_breakpoint_ayarla([], {}, {})
        core().debug_devam()
        self.assertEqual(o.bitis(), 0)

    def test_n_gecisinde_durur(self):
        o = _Oturum(self, self.DONGU, [3], isabetler={"3": 4})
        self.assertEqual(o.degerler(o.bekle())["i"], "3")
        core().debug_breakpoint_ayarla([], {}, {})
        core().debug_devam()
        self.assertEqual(o.bitis(), 0)

    def test_calisirken_eklenen_kesme_noktasi(self):
        kod = "x = 0\nyazdır('a')\nyazdır('b')\nx = 5\nyazdır(x)\n"
        o = _Oturum(self, kod, [2])
        self.assertEqual(o.bekle()["satir"], 2)
        core().debug_breakpoint_ayarla([4])
        core().debug_devam()
        d = o.bekle()
        self.assertEqual((d["satir"], d["neden"]), (4, "breakpoint"))
        core().debug_devam()
        self.assertEqual(o.bitis(), 0)
        self.assertEqual(o.metin().split(), ["a", "b", "5"])


class IstisnaVeDurdurmaTestleri(unittest.TestCase):
    def test_yakalanmamis_istisnada_hata_satirinda_durur(self):
        kod = "a = 1\nb = 0\nyazdır(a / b)\nyazdır('buraya gelinmez')\n"
        o = _Oturum(self, kod, [1])
        self.assertEqual(o.bekle()["satir"], 1)
        core().debug_breakpoint_ayarla([])
        core().debug_devam()
        d = o.bekle()
        self.assertEqual((d["satir"], d["neden"]), (3, "hata"))
        self.assertIn("Sıfıra Bölme", d["hata"])
        self.assertEqual(o.degerler(d).get("b"), "0")
        core().debug_devam()
        self.assertEqual(o.bitis(), 1)
        self.assertNotIn("buraya gelinmez", o.metin())

    def test_fonksiyon_icindeki_istisnada_yigin(self):
        kod = ("fonksiyon böl(x):\n"
               "    döndür 10 / x\n"
               "yazdır(böl(0))\n")
        o = _Oturum(self, kod, [3])
        o.bekle()
        core().debug_breakpoint_ayarla([])
        core().debug_devam()
        d = o.bekle()
        self.assertEqual((d["satir"], d["neden"], d["fonksiyon"]), (2, "hata", "böl"))
        self.assertEqual(o.degerler(d, "yerel"), {"x": "0"})
        core().debug_durdur()

    def test_yarida_durdurma_sureci_bitirir(self):
        kod = "x = 0\ndöngü Doğru:\n    x = x + 1\n"
        o = _Oturum(self, kod, [3])
        o.bekle()
        surec = core()._debug_oturumu.process
        r = core().debug_durdur()
        self.assertTrue(r["ok"])
        o.bitis()
        surec.wait(timeout=_SURE)
        self.assertIsNotNone(surec.poll())
        self.assertFalse(core().debug_durum()["calistiriliyor"])
        self.assertFalse(core().debug_adim()["ok"])

    def test_sonsuz_donguyu_duraklat(self):
        kod = "x = 0\ndöngü Doğru:\n    x = x + 1\n"
        o = _Oturum(self, kod, [])  # kesme noktası yok: ilk satırda durur
        d = o.bekle()
        self.assertEqual((d["satir"], d["neden"]), (1, "baslangic"))
        core().debug_devam()
        o.bekle("debug_devam")
        self.assertTrue(core().debug_duraklat()["ok"])
        d = o.bekle()
        self.assertEqual(d["neden"], "duraklat")
        self.assertIn(d["satir"], (2, 3))
        self.assertGreater(int(o.degerler(d)["x"]), 0)
        core().debug_durdur()
        o.bitis()

    def test_sozdizimi_hatasinda_oturum_baslamaz(self):
        r = core().debug_baslat("eğer x\n    yazdır(1)\n", [1])
        self.assertFalse(r["ok"])
        self.assertTrue(r["hata"])
        self.assertTrue(r["hatalar"])
        self.assertFalse(core().debug_durum()["calistiriliyor"])

    def test_girdi_al_hata_ayiklamada_calisir(self):
        kod = "ad = girdi_al('Ad: ')\nyazdır('Merhaba', ad)\n"
        o = _Oturum(self, kod, [2])
        # Program girdi beklerken arayüz terminali girdiyi programa iletir.
        r = core().terminal_komut("Çiğdem 😀")
        self.assertEqual(r.get("kip"), "stdin", r)
        d = o.bekle()
        self.assertEqual(o.degerler(d).get("ad"), "'Çiğdem 😀'")
        core().debug_devam()
        self.assertEqual(o.bitis(), 0)
        self.assertIn("Merhaba Çiğdem 😀", o.metin())


class TydTestleri(unittest.TestCase):
    KEDI = ("tür Kedi:\n    can: sayı\n\n    komut düş():\n        bu.can = bu.can - 1\n"
            "        ver bu.can\n\nk = Kedi(9)\nl = liste(70, 4.0)\ndoğru_mu = doğru\nk.düş()\nyazdır k.can\n")
    PENCERE = ('puan = 0\npencere "Sayaç":\n    yazı puan\n    düğme "Artır":\n'
               "        tıklanınca:\n            puan = puan + 1\n")

    def oynatici(self, olaylar):
        """Pencere açmayan oynatıcı: ekranı her aldığında sıradaki olayı yollar, sonra kapanır."""
        klasor = tempfile.mkdtemp(prefix="turkod_oynatici_")
        self.addCleanup(shutil.rmtree, klasor, True)
        betik = os.path.join(klasor, "oynatici.py")
        with open(betik, "w", encoding="utf-8") as f:
            f.write("import sys, json\nfor olay in " + repr(olaylar) + ":\n    sys.stdin.readline()\n"
                    "    print(json.dumps(olay), flush=True)\nsys.stdin.readline()\n")
        yol = os.path.join(klasor, "oynatici.bat" if os.name == "nt" else "oynatici.sh")
        with open(yol, "w", encoding="utf-8") as f:
            f.write(f'@"{sys.executable}" -X utf8 "{betik}"\n' if os.name == "nt"
                    else f'#!/bin/sh\nexec "{sys.executable}" -X utf8 "{betik}"\n')
        os.chmod(yol, 0o755)
        eski = os.environ.get("TYD_OYNATICI")
        os.environ["TYD_OYNATICI"] = yol
        self.addCleanup(lambda: os.environ.update(TYD_OYNATICI=eski) if eski is not None
                        else os.environ.pop("TYD_OYNATICI", None))

    def test_turun_komutuna_girilir_degerler_tyd_gibi_gorunur(self):
        o = _Oturum(self, self.KEDI, [11], dil="tyd")
        d = o.bekle()
        self.assertEqual(d["satir"], 11)
        self.assertEqual(o.degerler(d), {"k": "Kedi(can: 9)", "l": "liste(70, 4)", "doğru_mu": "doğru"})
        tipler = {x["ad"]: x["tip"] for x in d["kuresel"]}
        self.assertEqual((tipler["l"], tipler["doğru_mu"], tipler["k"]), ("liste", "mantık", "Kedi"))
        self.assertEqual([c["ad"] for x in d["kuresel"] if x["ad"] == "l" for c in x["cocuklar"]],
                         ["[1]", "[2]"])
        core().debug_icine()
        d = o.bekle()
        self.assertEqual((d["satir"], d["fonksiyon"]), (5, "düş"))
        core().debug_adim()
        self.assertEqual(o.bekle()["satir"], 6)
        core().debug_adim()
        self.assertEqual(o.bekle()["satir"], 12)
        core().debug_devam()
        self.assertEqual(o.bitis(), 0)
        self.assertIn("8", o.metin())

    def test_pencerede_yalnizca_kullanicinin_satirlarinda_durur(self):
        self.oynatici([{"olay": "4", "ad": "tıklanınca"}] * 2)     # öğenin kimliği satırıdır
        o = _Oturum(self, self.PENCERE, [6], dil="tyd")
        d = o.bekle()
        self.assertEqual((d["satir"], d["fonksiyon"], o.degerler(d)), (6, "olay", {"puan": "0"}))
        core().debug_adim()                       # olay bitti: pencere sürer, ikinci tıklamada durur
        d = o.bekle()
        self.assertEqual((d["satir"], o.degerler(d)), (6, {"puan": "1"}))
        core().debug_devam()
        self.assertEqual(o.bitis(), 0)

    def test_cember_olan_kayitlar_ve_kitapliklar(self):
        """Birbirini gösteren kayıtlar okunur; kullan alanları değer gibi listelenmez."""
        kod = ('kullan dosya\nkullan tarih\ntür Hesap:\n    ad: yazı\n    eş: herhangi = yok\n'
               'a = Hesap("A")\nb = Hesap("B")\na.eş = b\nb.eş = a\n_puan = 3\n'
               'gün = tarih.bugün()\nyazdır "son"\n')
        o = _Oturum(self, kod, [12], dil="tyd")
        d = o.bekle()
        degerler = o.degerler(d)
        self.assertEqual(set(degerler), {"a", "b", "_puan", "gün"})
        self.assertEqual(degerler["a"], 'Hesap(ad: "A", eş: Hesap(ad: "B", eş: ...))')
        core().debug_devam()
        self.assertEqual(o.bitis(), 0)

    def test_pencere_satirinda_bir_kez_durur_ic_adlar_gorunmez(self):
        self.oynatici([{"olay": "4", "ad": "tıklanınca"}])
        o = _Oturum(self, self.PENCERE, [2, 3], dil="tyd")
        duruslar = [o.bekle()]
        core().debug_devam()
        ad, veri = "", None
        while ad != "debug_bitti":
            ad, veri = o.olaylar.get(timeout=_SURE)
            if ad == "debug_durdu":
                duruslar.append(veri)
                core().debug_devam()
        # Pencere bir kez açılır; yazı satırı ekran her çizildiğinde yeniden çalışır.
        self.assertEqual([(d["satir"], d["fonksiyon"]) for d in duruslar],
                         [(2, "ana program"), (3, "pencere"), (3, "pencere")])
        for d in duruslar:
            self.assertEqual((o.degerler(d, "yerel"), set(o.degerler(d))), ({}, {"puan"}))

    def test_pencerede_kesme_noktasi_yokken_adim_adim(self):
        self.oynatici([])
        o = _Oturum(self, self.PENCERE, [], dil="tyd")
        satirlar = [o.bekle()["satir"]]
        for _ in range(2):
            core().debug_adim()
            ad, veri = o.olaylar.get(timeout=_SURE)
            while ad not in ("debug_durdu", "debug_bitti"):
                ad, veri = o.olaylar.get(timeout=_SURE)
            if ad == "debug_bitti":
                break
            satirlar.append(veri["satir"])
        self.assertEqual(satirlar, [1, 2])        # gizli başlatma satırları görünmez

    def test_olayda_dururken_durdurulur(self):
        self.oynatici([{"olay": "4", "ad": "tıklanınca"}])
        o = _Oturum(self, self.PENCERE, [6], dil="tyd")
        o.bekle()
        core().debug_durdur()
        o.bitis()
        self.assertNotIn("Hata", o.metin())

    def test_oyunda_yapilamadigi_soylenir(self):
        r = core().debug_baslat("kullan oyun\nk = oyun.kare(1, 2)\n", [2], dil="tyd")
        self.assertFalse(r["ok"])
        self.assertIn("Oyunlarda satır satır hata ayıklama yok", r["hata"])


if __name__ == "__main__":
    unittest.main()
