"""tokenizer.py sınır durumları: boş dosya, BOM, CRLF, sekme/boşluk karışımı,
kapatılmamış metin/parantez, çok uzun satır, iç içe parantez, f-metin,
token konumlarının kaynak metinle tutarlılığı.

Çalıştırma (proje kökünde):
    python -m unittest tests.test_tokenizer_sinirlari
"""
import contextlib
import io
import os
import sys
import tempfile
import time
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if KOK not in sys.path:
    sys.path.insert(0, KOK)


def _turkod_ice_aktar():
    """dictionary.py içe aktarılırken ~/.turkod'a önbellek yazar; testler
    gerçek ev klasörüne dokunmasın diye geçici klasöre yönlendirilir."""
    if "turkod_ide.dictionary" not in sys.modules:
        gecici_ev = tempfile.mkdtemp(prefix="turkod_test_ev_")
        eski = {k: os.environ.get(k) for k in ("HOME", "USERPROFILE")}
        os.environ["HOME"] = os.environ["USERPROFILE"] = gecici_ev
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                import turkod_ide.converter  # noqa: F401
        finally:
            for k, v in eski.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
    with contextlib.redirect_stdout(io.StringIO()):
        from turkod_ide import converter, tokenizer
    return tokenizer, converter


tk, cevirici = _turkod_ice_aktar()
T = tk.TokenTuru
tokenize = tk.tokenize
TokenizerHatasi = tk.TokenizerHatasi


def turler(kod, **kw):
    return [(t.tur, t.deger) for t in tokenize(kod, **kw)]


def anlamli(kod, **kw):
    """Satır sonu / dosya sonu dışındaki tokenlar (tür, değer)."""
    return [(t.tur, t.deger) for t in tokenize(kod, **kw)
            if t.tur not in (T.YENI_SATIR, T.DOSYA_SONU)]


class BosVeKenarDosyalar(unittest.TestCase):
    def test_bos_dosya(self):
        self.assertEqual(turler(""), [(T.DOSYA_SONU, "")])

    def test_yalniz_bos_satirlar(self):
        self.assertEqual(turler("\n\n\n"), [(T.DOSYA_SONU, "")])

    def test_yalniz_yorum(self):
        self.assertEqual(anlamli("# eğer yazdır\n"), [(T.YORUM, "# eğer yazdır")])

    def test_satir_sonu_olmadan_biten_kod(self):
        self.assertEqual(anlamli("yazdır"), [(T.SOZLUK, "yazdır")])

    def test_bom_ilk_kelimeyi_bozmaz(self):
        # Not Defteri ile kaydedilen dosyalar BOM ile başlar; converter bunu
        # siliyor ama tokenize() silmiyor: ilk kelime "\ufeffyazdır" adlı
        # bilinmeyen bir tanımlayıcı oluyor (renklendirme yanlış, ilk
        # satırdaki tüm sütunlar bir kayık).
        self.assertEqual(anlamli("\ufeffyazdır(1)\n"), anlamli("yazdır(1)\n"))
        ilk = tokenize("\ufeffyazdır(1)\n")[0]
        self.assertEqual((ilk.tur, ilk.deger), (T.SOZLUK, "yazdır"))

    def test_bos_bayt_tokenizer_hatasi_verir(self):
        with self.assertRaises(TokenizerHatasi) as bag:
            tokenize("a = 1\x00\n")
        self.assertEqual(bag.exception.satir, 1)


class SatirSonuVeGirinti(unittest.TestCase):
    def test_crlf_ve_lf_ayni_tokenlar(self):
        lf = "eğer x ise:\n    yazdır(1)\nyazdır(2)\n"
        crlf = lf.replace("\n", "\r\n")
        a = [(t.tur, t.deger.replace("\r\n", "\n"), t.satir, t.sutun) for t in tokenize(lf)]
        b = [(t.tur, t.deger.replace("\r\n", "\n"), t.satir, t.sutun) for t in tokenize(crlf)]
        self.assertEqual(a, b)

    def test_girinti_ve_cikinti_tokenlari(self):
        tur_listesi = [t.tur for t in tokenize("eğer x:\n    y = 1\nz = 2\n")]
        self.assertEqual(tur_listesi.count(T.GIRINTI), 1)
        self.assertEqual(tur_listesi.count(T.GIRINTI_BITISI), 1)

    def test_sekme_girintisi_tek_basina_gecerli(self):
        tur_listesi = [t.tur for t in tokenize("eğer x:\n\tyazdır(1)\n\tyazdır(2)\n")]
        self.assertEqual(tur_listesi.count(T.GIRINTI), 1)

    def test_sekme_bosluk_karisimi_satir_bilgili_hata(self):
        with self.assertRaises(TokenizerHatasi) as bag:
            tokenize("eğer x:\n\tyazdır(1)\n        yazdır(2)\n")
        self.assertEqual(bag.exception.satir, 3)

    def test_uyusmayan_cikinti(self):
        with self.assertRaises(TokenizerHatasi) as bag:
            tokenize("eğer x:\n    a\n  b\n")
        self.assertEqual(bag.exception.satir, 3)


class KapatilmamisYapilar(unittest.TestCase):
    def test_kapatilmamis_tek_satirlik_metin(self):
        with self.assertRaises(TokenizerHatasi) as bag:
            tokenize("x = 1\ny = 'ab\n")
        self.assertEqual(bag.exception.satir, 2)

    def test_kapatilmamis_cok_satirli_metin_turkce_ileti(self):
        with self.assertRaises(TokenizerHatasi) as bag:
            tokenize("x = 1\ny = '''abc\nq\n")
        self.assertEqual(bag.exception.satir, 2)
        self.assertIn("kod eksik bitiyor", bag.exception.mesaj)

    def test_kapatilmamis_parantez_turkce_ileti(self):
        with self.assertRaises(TokenizerHatasi) as bag:
            tokenize("a = 1\nx = (1,\n2\n")
        self.assertIn("kapatılmamış parantez", bag.exception.mesaj)

    def test_hata_sutunu_bir_tabanli_ve_python_ile_ayni(self):
        # Token.sutun ve SyntaxError.offset 1 tabanlıdır; TokenizerHatasi.sutun
        # da öyle olmalı. tokenizer.py TokenError sütununu her zaman 0 tabanlı
        # sayıp 1 ekliyor; Python 3.12'de kapatılmamış metin hatası zaten 1
        # tabanlı geldiği için sütun bir fazla (tırnağın sağı) çıkıyordu.
        for kod in ("x = 'ab\n", "yazdır('ab\n", "x = 1\nçğü = 'ab\n",
                    "x = 1\ny = '''abc\nq\n"):
            with self.subTest(kod=kod):
                try:
                    compile(kod, "<test>", "exec")
                except SyntaxError as e:
                    beklenen = (e.lineno, e.offset)
                with self.assertRaises(TokenizerHatasi) as bag:
                    tokenize(kod)
                self.assertEqual((bag.exception.satir, bag.exception.sutun), beklenen)

    def test_cok_derin_parantez_tokenizer_hatasi(self):
        # Başka bir istisna türüyle (SyntaxError, RecursionError) çökmemeli.
        with self.assertRaises(TokenizerHatasi):
            tokenize("x = " + "(" * 300 + "1" + ")" * 300 + "\n")

    def test_kabul_edilebilir_derinlik(self):
        kod = "x = " + "(" * 150 + "1" + ")" * 150 + "\n"
        self.assertEqual(sum(1 for t in tokenize(kod) if t.deger == "("), 150)


class TokenTurleri(unittest.TestCase):
    def test_anahtar_sozluk_tanimlayici(self):
        self.assertEqual(anlamli("eğer yazdır benim_adim"),
                         [(T.ANAHTAR, "eğer"), (T.SOZLUK, "yazdır"), (T.TANIMLAYICI, "benim_adim")])

    def test_harfsiz_anahtar_kelimeler_de_anahtar(self):
        for tr in ("eğer", "değilse_eğer", "değilse", "döngü", "için", "içinde", "fonksiyon",
                   "sınıf", "döndür", "geç", "kır", "Doğru", "Yanlış", "Hiçlik", "değil"):
            harfsiz = cevirici._ascii_katlanmis(tr)
            with self.subTest(tr=tr):
                self.assertEqual(anlamli(tr), [(T.ANAHTAR, tr)])
                self.assertEqual(anlamli(harfsiz), [(T.ANAHTAR, harfsiz)])

    def test_kullanici_adi_sozluk_kelimesinden_once_gelir(self):
        self.assertEqual(anlamli("uzunluk = 3", kullanici_adlari={"uzunluk"})[0],
                         (T.KULLANICI, "uzunluk"))

    def test_metin_onekleri(self):
        for kod, tur in (("b'x'", T.METIN), ("rb'x'", T.METIN), ("u'x'", T.METIN),
                         ("r'x'", T.METIN), ("'''x'''", T.METIN)):
            with self.subTest(kod=kod):
                self.assertEqual(anlamli(kod), [(tur, kod)])
        for kod in ("f'x'", "F'x'", "rf'x'", "Rf'x'", "fR'x'"):
            with self.subTest(kod=kod):
                self.assertTrue(all(t == T.F_METIN for t, _ in anlamli(kod)), anlamli(kod))

    def test_f_metin_icindeki_ifade_sozluk_kelimesi(self):
        tokenlar = anlamli('f"{yazdır} metin"')
        self.assertIn((T.SOZLUK, "yazdır"), tokenlar)
        self.assertNotIn((T.SOZLUK, "metin"), tokenlar)

    def test_noktalama_ve_islec(self):
        for d in "()[]{},:;.":
            self.assertIn((T.NOKTALAMA, d), anlamli(f"a{d}b" if d not in "([{" else f"a{d}b{dict(zip('([{', ')]}'))[d]}"))
        self.assertIn((T.ISLEC, "=="), anlamli("a == b"))
        self.assertIn((T.ISLEC, ":="), anlamli("(a := b)"))

    def test_korunacak_ve_cevrilebilir_tokenlar(self):
        tokenlar = tokenize("yazdır('a')  # yorum\neğer x:\n    geç\n")
        self.assertEqual([t.deger for t in tk.korunacak_tokenlar(tokenlar)], ["'a'", "# yorum"])
        self.assertEqual([t.deger for t in tk.cevrilebilir_tokenlar(tokenlar)],
                         ["yazdır", "eğer", "geç"])


class KonumTutarliligi(unittest.TestCase):
    """converter, token konumlarından kaynak metni kesip saklıyor; konumlar
    Türkçe harfler, çok satırlı metinler ve f-metinlerde de doğru olmalı."""

    def test_konumlar_kaynaktaki_degeri_verir(self):
        kod = ('ğ = "çş"\neğer ğ:\n    yazdır(f"{ğ} ü {uzunluk(ğ)}")  # ı yorum\n'
               'm = """a\nüç\n"""\nyazdır(m, \'\'\'x\n\'\'\')\n')
        baslar = cevirici._satir_baslari(kod)
        for t in tokenize(kod):
            if not t.deger or t.tur in (T.GIRINTI, T.GIRINTI_BITISI):
                continue
            bas = cevirici._pozisyon_hesapla(kod, t.satir, t.sutun, baslar)
            bit = cevirici._pozisyon_hesapla(kod, t.son_satir, t.son_sutun, baslar)
            with self.subTest(token=str(t)):
                self.assertEqual(kod[bas:bit], t.deger)

    def test_sutunlar_bir_tabanli(self):
        tokenlar = tokenize("x = 1")
        self.assertEqual([(t.sutun, t.son_sutun) for t in tokenlar[:3]], [(1, 2), (3, 4), (5, 6)])


class Performans(unittest.TestCase):
    def test_cok_uzun_satir(self):
        kod = "x = " + "+".join(["1"] * 20000) + "\n"
        bas = time.perf_counter()
        tokenlar = tokenize(kod)
        self.assertEqual(sum(1 for t in tokenlar if t.tur == T.SAYI), 20000)
        self.assertLess(time.perf_counter() - bas, 10)

    def test_cok_satirli_dosya(self):
        kod = "yazdır(1)\n" * 20000
        self.assertEqual(sum(1 for t in tokenize(kod) if t.tur == T.SOZLUK), 20000)


if __name__ == "__main__":
    unittest.main()
