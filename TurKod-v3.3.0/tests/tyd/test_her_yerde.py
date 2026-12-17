"""Her yerde aynı kitaplık: kullan "x.tyd" ve köprüler Python, EXE (Dart), oynatıcı/web (ara
temsil), oyun (Godot) ve npm/Dart paketlerinde aynı çalışır (tyd/birlestir.py)."""
import json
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
from turkod_ide.diller import dil_bul  # noqa: E402
from turkod_ide.diller.tyd_dili import _cozumle_denetle, onizleme  # noqa: E402
from turkod_ide.tyd import disa_aktar as DA  # noqa: E402
from turkod_ide.tyd.ara_temsil import ara_temsil  # noqa: E402
from turkod_ide.tyd.birlestir import BirlestirmeHatasi, birlestir, python_gerekir  # noqa: E402
from turkod_ide.tyd.dart_uretici import darta  # noqa: E402
from turkod_ide.tyd.gdscript_uretici import gdscripte  # noqa: E402
from turkod_ide.tyd_exe import sdk_bul  # noqa: E402

HESAP = """kullan "araç.tyd"

-- İki sayının ortalaması
komut ortalama(a: sayı, b: sayı):
    ver (a + b) / 2

komut harf_notu(puan: sayı, sınır: sayı = 50):
    eğer puan >= 85:
        ver "A"
    değilse eğer puan >= sınır:
        ver "C"
    ver "F"

komut sayıları_topla(sayılar: liste):
    toplam_değer = 0
    sayılar içindeki her s için:
        toplam_değer = toplam_değer + s
    sayaç = sayaç + 1
    ver araç.iki_katı(toplam_değer) / 2

sayaç = 0
okul_adı = "Atatürk İlkokulu"
hesapla büyük_ad = okul_adı.büyük()
"""

ARAC = "komut iki_katı(x):\n    ver x * 2\n"

METIN_KOPRU = """köprü metin_araçları
tyd "metin_yedek.tyd"
komut tersine_çevir(y: yazı) -> yazı = reverse
"""

METIN_YEDEK = """komut tersine_çevir(y):
    s = ""
    y içindeki her h için:
        s = h + s
    ver s
"""

PROGRAM = """kullan "hesap.tyd"
kullan "metin.tydk" olarak m
yazdır hesap.ortalama(7, 2), hesap.harf_notu(puan: 90), hesap.harf_notu(40, sınır: 30)
yazdır hesap.sayıları_topla(liste(1, 2, 3)), hesap.sayaç
hesap.sayaç = 10
komut artır():
    hesap.sayaç = hesap.sayaç + 1
artır()
yazdır hesap.sayaç, hesap.büyük_ad
yazdır m.tersine_çevir("abc")
"""

BEKLENEN = ["4.5 A C", "6 1", "11 ATATÜRK İLKOKULU", "cba"]

IR_CALISTIR = """import 'dart:convert';
import 'dart:io';
import 'yorumlayici.dart';

void main(List<String> a) {
  final ir = jsonDecode(File(a[0]).readAsStringSync()) as Map;
  Yorumlayici(ir['program'] as List, cikti: (s) => print(s)).calistir(ir['govde'] as List);
}
"""


def _calistir(komut, cwd):
    r = subprocess.run(komut, cwd=cwd, capture_output=True, encoding="utf-8", timeout=300,
                       env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    return r.returncode, r.stdout.replace("\r\n", "\n"), r.stderr


class Ortak(unittest.TestCase):
    def setUp(self):
        self.dizin = tempfile.mkdtemp(prefix="tyd_heryerde_")
        for ad, metin in (("hesap.tyd", HESAP), ("araç.tyd", ARAC), ("metin.tydk", METIN_KOPRU),
                          ("metin_yedek.tyd", METIN_YEDEK), ("program.tyd", PROGRAM)):
            self.yaz(ad, metin)

    def tearDown(self):
        shutil.rmtree(self.dizin, ignore_errors=True)

    def yaz(self, ad, metin):
        with open(os.path.join(self.dizin, ad), "w", encoding="utf-8") as f:
            f.write(metin)

    def cozumle(self, kod=PROGRAM):
        agac, bilgi, t = _cozumle_denetle(kod, self.dizin)
        hatalar = [x for x in t if x.onem == "hata"]
        self.assertEqual(hatalar, [])
        return agac, bilgi

    def python(self, kod=PROGRAM):
        py, hata = dil_bul("a.tyd").hazirla(kod, self.dizin, self.dizin)
        self.assertIsNone(hata)
        yol = os.path.join(self.dizin, "_program.py")
        with open(yol, "w", encoding="utf-8") as f:
            f.write("import _tyd_calisma\n" + py)
        kod_, out, err = _calistir([sys.executable, "-X", "utf8", yol], self.dizin)
        self.assertEqual(kod_, 0, err)
        return out.splitlines()


class Birlestirme(Ortak):
    def test_adlar(self):
        agac, bilgi = self.cozumle()
        a2, b2 = birlestir(agac, bilgi, "ara")
        self.assertIn("hesap.ortalama", b2.islevler)
        self.assertIn("hesap.araç.iki_katı", b2.islevler)
        self.assertIn("m.tersine_çevir", b2.islevler)
        self.assertIn("hesap.sayaç", b2.program_degerleri)
        self.assertIn("hesap.büyük_ad", b2.hesaplananlar)
        self.assertEqual(b2.moduller, [])
        self.assertFalse(python_gerekir(agac, bilgi, "ara"))
        # Asıl ağaç değişmez (Python üreticisi onu kullanır)
        self.assertEqual(agac.deyimler[0].tur, "Kullan")
        self.assertEqual(bilgi.moduller[0][0], "hesap")

    def test_python_karsiligi_olmayan_kopru(self):
        self.yaz("yalniz.tydk", "köprü yalnız\npython math\nkomut kök(x: sayı) -> sayı = sqrt\n")
        agac, bilgi = self.cozumle('kullan "yalniz.tydk"\nyazdır yalnız.kök(4)\n')
        self.assertTrue(python_gerekir(agac, bilgi, "ara"))
        with self.assertRaises(BirlestirmeHatasi) as h:
            birlestir(agac, bilgi, "exe")
        self.assertIn('tyd "yedek.tyd"', str(h.exception))

    def test_kitaplikta_olmayan_ad(self):
        # Denetçi artık yazarken söyler (TYD0213); birleştirici yine de korur.
        agac, bilgi, t = _cozumle_denetle('kullan "hesap.tyd"\nyazdır hesap.yok_böyle(1)\n',
                                          self.dizin)
        self.assertEqual([x.kod for x in t if x.onem == "hata"], ["TYD0213"])
        with self.assertRaises(BirlestirmeHatasi):
            birlestir(agac, bilgi, "ara")

    def test_cember(self):
        self.yaz("a.tyd", 'kullan "b.tyd"\nkomut f():\n    ver 1\n')
        self.yaz("b.tyd", 'kullan "a.tyd"\nkomut g():\n    ver 2\n')
        # Denetçi artık yazarken söyler (TYD0206); birleştirici yine de korur.
        agac, bilgi, t = _cozumle_denetle('kullan "a.tyd"\nyazdır a.f()\n', self.dizin)
        self.assertEqual([x.kod for x in t if x.onem == "hata"], ["TYD0206"])
        with self.assertRaises(BirlestirmeHatasi) as h:
            birlestir(agac, bilgi, "ara")
        self.assertIn("çember", str(h.exception))

    def test_exe_dart_paketi_pubspec(self):
        from turkod_ide.tyd.dart_uretici import exe_bagimliliklari
        from turkod_ide.tyd_exe import pubspec_paket_ekle
        self.yaz("tarih.tydk", 'köprü tarih_biçimi\ndart "package:intl/intl.dart"\n'
                               "komut biçimleyici(kalıp: yazı) -> herhangi = DateFormat.new\n")
        agac, bilgi = self.cozumle('kullan "tarih.tydk"\nb = tarih_biçimi.biçimleyici("d.M.y")\n')
        self.assertEqual(exe_bagimliliklari(agac, bilgi), ["intl"])
        yol = os.path.join(self.dizin, "pubspec.yaml")
        self.yaz("pubspec.yaml", "name: x\ndependencies:\n  flutter:\n    sdk: flutter\n")
        pubspec_paket_ekle(yol, ["intl", "flutter"])
        with open(yol, encoding="utf-8") as f:
            self.assertEqual(f.read(), "name: x\ndependencies:\n  intl: any\n  flutter:\n    sdk: flutter\n")

    def test_onizleme_artik_calisir(self):
        sonuc = onizleme(PROGRAM, os.path.join(self.dizin, "program.tyd"))
        self.assertIsNotNone(sonuc["ir"], sonuc)
        self.assertEqual(sonuc["hatalar"], [])


ARAYUZ_KITAPLIGI = """tema canlı ile vurgu mor
stil başlık:
    boyut 28
    kalın

öğe Kart(başlık):
    kutu ile köşe 18:
        yazı başlık ile stil başlık
        içerik
"""

ARAYUZ_PROGRAMI = """kullan "arayuz.tyd" olarak a
sayı = 0
pencere "Kartlar":
    a.Kart("Sayaç"):
        yazı "Değer: " + sayı ile stil a.başlık, renk sarı
    yazı "Alt" ile stil a.başlık
"""


class KitaplikEkrani(Ortak):
    """Kitaplıktaki öğe, stil ve tema: a.Kart(...), stil a.başlık."""

    def setUp(self):
        super().setUp()
        self.yaz("arayuz.tyd", ARAYUZ_KITAPLIGI)

    def test_denetim(self):
        agac, bilgi = self.cozumle(ARAYUZ_PROGRAMI)
        _a, _b, t = _cozumle_denetle(ARAYUZ_PROGRAMI.replace("a.Kart", "b.Kart"), self.dizin)
        self.assertIn("TYD0502", [x.kod for x in t])          # b kitaplık değil
        self.assertFalse(python_gerekir(agac, bilgi, "ara"))

    def test_ara_temsil(self):
        agac, bilgi = self.cozumle(ARAYUZ_PROGRAMI)
        ir = ara_temsil(agac, bilgi, "")
        turler = [(d["t"], d.get("ad")) for d in ir["govde"]]
        self.assertIn(("tema", "canlı"), turler)
        self.assertIn(("stil", "a.başlık"), turler)
        self.assertIn(("öğe_tanım", "a.Kart"), turler)
        tanim = next(d for d in ir["govde"] if d["t"] == "öğe_tanım")
        ic_yazi = tanim["govde"][0]["cocuklar"][0]
        self.assertEqual(ic_yazi["ayarlar"][0]["sabit"], "a.başlık")
        pencere = ir["govde"][-1]
        self.assertEqual((pencere["govde"][0]["t"], pencere["govde"][0]["ad"]), ("öğe_çağrı", "a.Kart"))
        self.assertEqual(pencere["govde"][1]["ayarlar"][0]["sabit"], "a.başlık")

    def test_dart(self):
        agac, bilgi = self.cozumle(ARAYUZ_PROGRAMI)
        d = darta(agac, bilgi)
        self.assertIn("List<SanalOge> o_a$2e$Kart(", d)
        self.assertIn("...s_a$2e$ba$15f$l$131$k()", d)

    def test_python_sunucu(self):
        """Python sunucu kipi (program başka bir nedenle Python gerektirirse): kitaplığın öğesi
        ve stili Python modülünden gelir. (hazirla burada oynatıcıyı başlatırdı; doğrudan derlenir.)"""
        from turkod_ide.diller.tyd_dili import _derle
        from turkod_ide.tyd import calisma
        py = _derle(ARAYUZ_PROGRAMI, self.dizin, self.dizin, set(), [])
        sys.path.insert(0, self.dizin)
        try:
            for m in ("a", "arayuz"):
                sys.modules.pop(m, None)
            g = {"__name__": "__tyd__"}
            onceki = os.getcwd()
            os.chdir(self.dizin)
            try:
                exec(compile(py.replace("_tyd_arayuz_baslat", "(lambda *a: None)"), "p.tyd", "exec"), g)
            finally:
                os.chdir(onceki)
            k = calisma._Kurucu()
            g["_tyd_ekran"](k)
        finally:
            sys.path.remove(self.dizin)
        kart, alt = k.kok
        self.assertEqual(kart.ad, "kutu")
        self.assertEqual([c.ad for c in kart.cocuklar], ["yazı", "yazı"])
        self.assertEqual(kart.cocuklar[0].ayarlar["boyut"], 28)       # kitaplığın stili
        self.assertEqual(kart.cocuklar[1].ayarlar["renk"], "sarı")
        self.assertTrue(alt.ayarlar["kalın"])


class Python(Ortak):
    def test_ayni_cikti(self):
        self.assertEqual(self.python(), BEKLENEN)


@unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
class DartHedefleri(Ortak):
    def kopyala_calisma(self):
        shutil.copy2(os.path.join(KOK, "tyd_oynatici", "lib", "yorumlayici.dart"), self.dizin)

    def test_exe_dart_koprusu(self):
        """Köprünün dart karşılığı EXE'de doğrudan bağlanır (yedek gerekmez)."""
        self.kopyala_calisma()
        self.yaz("mat.tydk", 'köprü mat\ndart "dart:math"\n'
                             "komut karekök(x: sayı) -> sayı = sqrt\n"
                             "değer pi: sayı = pi\n"
                             "komut üreteç(tohum: sayı) -> Üreteç = Random.new\n"
                             "tür Üreteç = Random\n"
                             "    komut tamsayı(üst: sayı) -> sayı = nextInt\n")
        kod = ('kullan "mat.tydk"\nyazdır mat.karekök(16), yuvarla(mat.pi, 2)\n'
               "ü = mat.üreteç(1)\nz = ü.tamsayı(6)\nyazdır z >= 0 ve z < 6\n")
        agac, bilgi = self.cozumle(kod)
        self.assertFalse(python_gerekir(agac, bilgi, "exe"))
        self.assertTrue(python_gerekir(agac, bilgi, "ara"))      # oynatıcıda yedek yok
        from turkod_ide.tyd.dart_uretici import exe_bagimliliklari
        self.assertEqual(exe_bagimliliklari(agac, bilgi), [])     # dart: paketi indirilmez
        with open(os.path.join(self.dizin, "main.dart"), "w", encoding="utf-8") as f:
            f.write(darta(agac, bilgi))
        kod_, out, err = _calistir([sdk_bul("dart"), "run", "main.dart"], self.dizin)
        self.assertEqual(kod_, 0, out + err)
        self.assertEqual(out.splitlines(), ["4 3.14", "doğru"])

    def test_exe_kodu(self):
        self.kopyala_calisma()
        agac, bilgi = self.cozumle()
        with open(os.path.join(self.dizin, "main.dart"), "w", encoding="utf-8") as f:
            f.write(darta(agac, bilgi))
        kod, out, err = _calistir([sdk_bul("dart"), "run", "main.dart"], self.dizin)
        self.assertEqual(kod, 0, out + err)
        self.assertEqual(out.splitlines(), BEKLENEN)

    def test_oynatici_ara_temsil(self):
        self.kopyala_calisma()
        agac, bilgi = self.cozumle()
        with open(os.path.join(self.dizin, "program.tydj"), "w", encoding="utf-8") as f:
            json.dump(ara_temsil(agac, bilgi, ""), f, ensure_ascii=False)
        with open(os.path.join(self.dizin, "ir.dart"), "w", encoding="utf-8") as f:
            f.write(IR_CALISTIR)
        kod, out, err = _calistir([sdk_bul("dart"), "run", "ir.dart", "program.tydj"], self.dizin)
        self.assertEqual(kod, 0, out + err)
        self.assertEqual(out.splitlines(), BEKLENEN)


HAZIR = """kullan dosya
kullan tarih olarak t
kullan "takvim.tyd"
dosya.yaz("a.txt", "bir")
dosya.ekle("a.txt", 2)
yazdır dosya.satırlar("a.txt"), dosya.var_mı("a.txt"), dosya.var_mı("b.txt")
dosya.kaydet("v.json", liste(1, "iki", 3.5))
k = dosya.yükle("k.json")
k.ad = "Veli"
yazdır dosya.yükle("v.json"), k, k.öğe(2), k.anahtarlar()
z = t.oluştur(2026, 12, 3, saat: 14, dakika: 30)
yazdır z, z.uzun(), z.saat_yazısı(), z.ekle(gün: 30), takvim.kaç_gün(z, z.ekle(hafta: 2))
yazdır t.oku("2024-02-29").gün_adı, t.oku("03.12.2026 09:05")
yazdır t.oluştur(2026, 2, 31)
"""

TAKVIM = """kullan tarih
komut kaç_gün(a, b):
    ver a.gün_farkı(b)
"""

HAZIR_BEKLENEN = ['liste("bir", "2") doğru yanlış',
                  'liste(1, "iki", 3.5) kayıt(ad: "Veli", yaş: 10) 10 liste("ad", "yaş")',
                  "03.12.2026 14:30 3 Aralık 2026 Perşembe 14:30 02.01.2027 14:30 14",
                  "Perşembe 03.12.2026 09:05"]


class HazirKitapliklar(Ortak):
    """kullan dosya / tarih: EXE ve oynatıcıda Dart karşılığıyla, Python'suz (hazir_kitapliklar.dart)."""

    def setUp(self):
        super().setUp()
        self.yaz("takvim.tyd", TAKVIM)
        self.yaz("k.json", '{"ad": "Ali", "yaş": 10}')
        for ad in ("yorumlayici.dart", "hazir_kitapliklar.dart"):
            shutil.copy2(os.path.join(KOK, "tyd_oynatici", "lib", ad), self.dizin)

    def test_hedefler(self):
        agac, bilgi = self.cozumle(HAZIR)
        self.assertFalse(python_gerekir(agac, bilgi, "exe"))
        self.assertFalse(python_gerekir(agac, bilgi, "oynatıcı"))
        self.assertTrue(python_gerekir(agac, bilgi, "ara"))        # önizleme kendiliğinden çalıştırmaz
        self.assertTrue(python_gerekir(agac, bilgi, "web"))
        agac, bilgi = self.cozumle("kullan internet\nyazdır 1\n")
        self.assertFalse(python_gerekir(agac, bilgi, "exe"))        # internet de Dart'ta (dart:io)
        self.assertTrue(python_gerekir(agac, bilgi, "ara"))         # önizlemede Python'la

    @unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
    def test_exe(self):
        agac, bilgi = self.cozumle(HAZIR)
        with open(os.path.join(self.dizin, "main.dart"), "w", encoding="utf-8") as f:
            f.write(darta(agac, bilgi))
        kod, out, err = _calistir([sdk_bul("dart"), "run", "main.dart"], self.dizin)
        self.assertEqual(kod, 1, out + err)
        self.assertEqual(out.splitlines(), HAZIR_BEKLENEN)
        self.assertIn("31.2.2026 diye bir tarih yok.", err)

    @unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
    def test_oynatici(self):
        agac, bilgi = self.cozumle(HAZIR)
        with open(os.path.join(self.dizin, "program.tydj"), "w", encoding="utf-8") as f:
            json.dump(ara_temsil(agac, bilgi, "", hedef="oynatıcı"), f, ensure_ascii=False)
        with open(os.path.join(self.dizin, "ir.dart"), "w", encoding="utf-8") as f:
            f.write(IR_CALISTIR.replace("import 'yorumlayici.dart';",
                                        "import 'yorumlayici.dart';\nimport 'hazir_kitapliklar.dart';")
                    .replace("  final ir", "  tydHazirKitapliklariKur();\n  final ir"))
        kod, out, err = _calistir([sdk_bul("dart"), "run", "ir.dart", "program.tydj"], self.dizin)
        self.assertNotEqual(kod, 0)
        self.assertEqual(out.splitlines(), HAZIR_BEKLENEN)
        self.assertIn("31.2.2026 diye bir tarih yok.", err)
        with self.assertRaises(ValueError):                         # önizlemede kendiliğinden değil
            ara_temsil(agac, bilgi, "")

    def test_python_ayni(self):
        py, hata = dil_bul("a.tyd").hazirla(HAZIR, self.dizin, self.dizin)
        self.assertIsNone(hata)
        yol = os.path.join(self.dizin, "_program.py")
        with open(yol, "w", encoding="utf-8") as f:
            f.write("import _tyd_calisma\n" + py)
        kod, out, err = _calistir([sys.executable, "-X", "utf8", yol], self.dizin)
        self.assertEqual(out.splitlines(), HAZIR_BEKLENEN)
        self.assertIn("31.2.2026 diye bir tarih yok.", err)


WEB_GIRIS = """import 'dart:convert';
import 'dart:io' show File;
import 'web_kopru.dart';
import 'yorumlayici.dart';
import 'ir.dart';

void main() {
  webKopruleriniKur();
  final ir = jsonDecode(irMetni) as Map;
  try {
    Yorumlayici(ir['program'] as List, cikti: print).calistir(ir['govde'] as List);
  } on TydHata catch (h) {
    print('HATA: $h');
  }
}
"""

# Sahte paket: tarayıcıda esm.sh'den gelecek modülün yerine (CommonJS gibi default'lu).
WEB_PAKETI = """globalThis.self = globalThis;
class Sayac { constructor(b) { this.deger = b; } artir(n) { this.deger += n; return this.deger; } }
globalThis.__tydPaketler = {
  "yazi-araclari": { default: { tersine: (s) => [...s].reverse().join(""),
                                parcala: (s, a) => s.split(a), Sayac } },
};
"""


@unittest.skipUnless(sdk_bul("dart") and sdk_bul("node"), "Dart ya da Node yok")
class Web(Ortak):
    """Web sayfasında köprünün javascript karşılığı: yorumlayıcı + web_kopru.dart, dart2js ile
    derlenip Node'da sahte bir paketle çalıştırılır (tarayıcıdaki window.__tydPaketler gibi)."""

    def test_javascript_koprusu(self):
        self.yaz("yazi.tydk", 'köprü yazı_araçları\njavascript "yazi-araclari"\n'
                              "komut tersine(y: yazı) -> yazı\n"
                              "komut parçala(y: yazı, ayraç: yazı) -> liste = parcala\n"
                              "komut sayaç(başlangıç: sayı) -> Sayaç = Sayac.new\n"
                              "tür Sayaç = Sayac\n"
                              "    özellik değer: sayı = deger\n"
                              "    komut artır(n: sayı) -> sayı = artir\n")
        kod = ('kullan "yazi.tydk" olarak y\nkullan "hesap.tyd"\n'
               'yazdır y.tersine("merhaba"), y.parçala(ayraç: ",", y: "a,b")\n'
               "s = y.sayaç(10)\ns.artır(5)\ns.değer = s.değer + 1\nyazdır s.değer, hesap.ortalama(1, 2)\n")
        agac, bilgi = self.cozumle(kod)
        self.assertFalse(python_gerekir(agac, bilgi, "web"))
        ir = ara_temsil(agac, bilgi, "", hedef="web")
        self.assertIn({"t": "köprü", "s": 1, "ad": "y", "ozet": bilgi.kopruler[0].ozet()}, ir["govde"])
        lib = os.path.join(KOK, "tyd_oynatici", "lib")
        for ad in ("yorumlayici.dart", "web_kopru.dart"):
            shutil.copy2(os.path.join(lib, ad), self.dizin)
        with open(os.path.join(self.dizin, "ir.dart"), "w", encoding="utf-8") as f:
            f.write("const irMetni = " + json.dumps(json.dumps(ir, ensure_ascii=False),
                                                   ensure_ascii=False).replace("$", "\\$") + ";\n")
        with open(os.path.join(self.dizin, "giris.dart"), "w", encoding="utf-8") as f:
            f.write(WEB_GIRIS.replace("import 'dart:io' show File;\n", ""))
        kod_, out, err = _calistir([sdk_bul("dart"), "compile", "js", "giris.dart", "-o", "giris.js"],
                                   self.dizin)
        self.assertEqual(kod_, 0, out + err)
        with open(os.path.join(self.dizin, "giris.js"), encoding="utf-8") as f:
            derlenmis = f.read()
        with open(os.path.join(self.dizin, "calistir.js"), "w", encoding="utf-8") as f:
            f.write(WEB_PAKETI + derlenmis)
        kod_, out, err = _calistir([sdk_bul("node"), "calistir.js"], self.dizin)
        self.assertEqual(kod_, 0, out + err)
        self.assertEqual(out.splitlines(), ['abahrem liste("a", "b")', "16 1.5"])

    def test_sayfaya_paket_betigi(self):
        from turkod_ide.tyd_web import paket_adresi, paket_yukleme_betigi
        self.assertEqual(paket_adresi("lodash"), "https://esm.sh/lodash")
        self.assertEqual(paket_adresi("https://x.org/a.js"), "https://x.org/a.js")
        with self.assertRaises(ValueError):
            paket_adresi("node:path")
        self.yaz("l.tydk", 'köprü l\njavascript "lodash"\nkomut parçalara_böl(l: liste, n: sayı) -> liste = chunk\n')
        agac, bilgi = self.cozumle('kullan "l.tydk"\nyazdır l.parçalara_böl(liste(1, 2, 3), 2)\n')
        from turkod_ide.tyd.ara_temsil import web_kopruleri
        betik = paket_yukleme_betigi(web_kopruleri(*birlestir(agac, bilgi, "web")))
        self.assertIn('yukle("lodash", "https://esm.sh/lodash")', betik)
        self.assertIn("flutter_bootstrap.js", betik)
        # Oynatıcıda (masaüstü, önizleme) javascript köprüsü yok: Python'a gider
        self.assertTrue(python_gerekir(agac, bilgi, "ara"))


class Paketler(Ortak):
    """Kitaplık başka kitaplık ve köprü kullanıyorsa da npm / Dart paketine dönüşür."""

    @unittest.skipUnless(sdk_bul("node"), "Node.js yok")
    def test_npm(self):
        klasor = DA.disa_aktar(os.path.join(self.dizin, "hesap.tyd"), "javascript")
        with open(os.path.join(self.dizin, "dene.mjs"), "w", encoding="utf-8") as f:
            f.write(f'import * as h from "./{os.path.basename(klasor)}/index.js";\n'
                    "console.log(h.sayilari_topla([1, 2, 3]), h.sayac, h.harf_notu(60));\n")
        kod, out, err = _calistir([sdk_bul("node"), "dene.mjs"], self.dizin)
        self.assertEqual(kod, 0, err)
        self.assertEqual(out.strip(), "6 1 C")
        # Adlı girdiler (son girdi nesne), varsayılan nesne: hesaplanan değer okunuşta, değer atanır.
        with open(os.path.join(self.dizin, "dene2.mjs"), "w", encoding="utf-8") as f:
            f.write(f'import h, {{ harf_notu }} from "./{os.path.basename(klasor)}/index.js";\n'
                    "console.log(harf_notu(40, { sınır: 30 }), harf_notu({ puan: 90 }), "
                    "h.harf_notu(40, { sinir: 50 }), h.büyük_ad, h.buyuk_ad);\n"
                    "h.sayaç = 5; console.log(h.sayac);\n"
                    "try { harf_notu({ sınır: 1 }); } catch (e) { console.log(e.message); }\n")
        kod, out, err = _calistir([sdk_bul("node"), "dene2.mjs"], self.dizin)
        self.assertEqual(kod, 0, err)
        self.assertEqual(out.splitlines(), ["C A F ATATÜRK İLKOKULU ATATÜRK İLKOKULU", "5",
                                            '"harf_notu" için "puan" girdisi verilmedi.'])

    @unittest.skipUnless(sdk_bul("node"), "Node.js yok")
    def test_npm_javascript_koprusu(self):
        """Köprünün javascript karşılığı npm paketinde o pakete bağlanır (burada Node'un path'i)."""
        self.yaz("yol.tydk", 'köprü yol_araçları\njavascript "node:path"\n'
                             'komut birleştir(parçalar...: yazı) -> yazı = posix.join\n'
                             'komut dosya_adı(yol: yazı) -> yazı = basename\n'
                             'değer ayırıcı: yazı = sep\n')
        self.yaz("yollar.tyd", 'kullan "yol.tydk" olarak y\n\n'
                               'komut tam_yol(klasör, ad):\n    ver y.birleştir(klasör, ad)\n\n'
                               'komut ad_al(yol):\n    ver y.dosya_adı(yol)\n')
        klasor = DA.disa_aktar(os.path.join(self.dizin, "yollar.tyd"), "javascript")
        with open(os.path.join(klasor, "package.json"), encoding="utf-8") as f:
            self.assertNotIn("dependencies", json.load(f))
        with open(os.path.join(self.dizin, "dene.mjs"), "w", encoding="utf-8") as f:
            f.write(f'import * as y from "./{os.path.basename(klasor)}/index.js";\n'
                    'console.log(y.tam_yol("a", "b.txt"), y.ad_al("x/y/z.tyd"));\n')
        kod, out, err = _calistir([sdk_bul("node"), "dene.mjs"], self.dizin)
        self.assertEqual(kod, 0, err)
        self.assertEqual(out.strip(), "a/b.txt z.tyd")

    @unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
    def test_dart(self):
        DA.disa_aktar(os.path.join(self.dizin, "hesap.tyd"), "dart")
        proje = os.path.join(self.dizin, "dene")
        os.makedirs(os.path.join(proje, "bin"))
        with open(os.path.join(proje, "pubspec.yaml"), "w", encoding="utf-8") as f:
            f.write("name: dene\nenvironment:\n  sdk: ^3.0.0\n"
                    "dependencies:\n  hesap:\n    path: ../hesap_dart\n")
        with open(os.path.join(proje, "bin", "dene.dart"), "w", encoding="utf-8") as f:
            f.write("import 'package:hesap/hesap.dart' as h;\n\nvoid main() {\n"
                    "  print([h.sayilari_topla([1, 2, 3]), h.sayac, h.harf_notu(60)]"
                    ".map(h.yaziya).join(' '));\n"
                    "  h.sayac = 7;\n"
                    "  print([h.harf_notu(40, sinir: 30), h.sayac, h.buyuk_ad].map(h.yaziya).join(' '));\n}\n")
        dart = sdk_bul("dart")
        kod, out, err = _calistir([dart, "pub", "get", "--offline"], proje)
        self.assertEqual(kod, 0, out + err)
        kod, out, err = _calistir([dart, "run", "bin/dene.dart"], proje)
        self.assertEqual(kod, 0, out + err)
        self.assertEqual(out.splitlines(), ["6 1 C", "C 7 ATATÜRK İLKOKULU"])

    @unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
    def test_dart_koprusu(self):
        """Köprünün dart karşılığı Dart paketinde o kitaplığa bağlanır (burada dart:math)."""
        self.yaz("mat.tydk", "köprü mat\ndart \"dart:math\"\n"
                             "komut karekök(x: sayı) -> sayı = sqrt\n"
                             "komut en_büyük(a: sayı, b: sayı) -> sayı = max\n"
                             "değer pi: sayı = pi\n"
                             "komut rastgele_üreteci(tohum: sayı) -> Üreteç = Random.new\n"
                             "tür Üreteç = Random\n"
                             "    komut tamsayı(üst: sayı) -> sayı = nextInt\n")
        self.yaz("geometri.tyd", 'kullan "mat.tydk"\n\n'
                                 "komut hipotenüs(a, b):\n    ver mat.karekök(a * a + b * b)\n\n"
                                 "komut daire(r):\n    ver mat.en_büyük(0, mat.pi * r * r)\n\n"
                                 "komut zar(tohum):\n    ü = mat.rastgele_üreteci(tohum)\n"
                                 "    ver ü.tamsayı(6) + 1\n")
        DA.disa_aktar(os.path.join(self.dizin, "geometri.tyd"), "dart")
        proje = os.path.join(self.dizin, "dene")
        os.makedirs(os.path.join(proje, "bin"))
        with open(os.path.join(proje, "pubspec.yaml"), "w", encoding="utf-8") as f:
            f.write("name: dene\nenvironment:\n  sdk: ^3.0.0\n"
                    "dependencies:\n  geometri:\n    path: ../geometri_dart\n")
        with open(os.path.join(proje, "bin", "dene.dart"), "w", encoding="utf-8") as f:
            f.write("import 'package:geometri/geometri.dart' as g;\n\nvoid main() {\n"
                    "  final z = g.zar(3) as num;\n"
                    "  print([g.hipotenus(3, 4), z >= 1 && z <= 6].map(g.yaziya).join(' '));\n}\n")
        dart = sdk_bul("dart")
        kod, out, err = _calistir([dart, "pub", "get", "--offline"], proje)
        self.assertEqual(kod, 0, out + err)
        kod, out, err = _calistir([dart, "run", "bin/dene.dart"], proje)
        self.assertEqual(kod, 0, out + err)
        self.assertEqual(out.strip(), "5 doğru")


class Oyun(Ortak):
    OYUN = ('kullan oyun\nkullan "hesap.tyd"\nkullan "metin.tydk" olarak m\n'
            'kullan "zaman.tydk"\n'
            'yazdır hesap.ortalama(7, 2), hesap.harf_notu(puan: 90), m.tersine_çevir("abc")\n'
            'yazdır zaman.milisaniye() >= 0\n'
            'oyun.bitir()\n')
    ZAMAN = 'köprü zaman\ngodot Time\ntyd "zaman_yedek.tyd"\nkomut milisaniye() -> sayı = get_ticks_msec\n'

    def setUp(self):
        super().setUp()
        self.yaz("zaman.tydk", self.ZAMAN)
        self.yaz("zaman_yedek.tyd", "komut milisaniye():\n    ver 0\n")

    def test_denetim_izin_verir(self):
        agac, bilgi = self.cozumle(self.OYUN)
        self.assertTrue(bilgi.oyun)

    def test_gdscript(self):
        agac, bilgi = self.cozumle(self.OYUN)
        gd = gdscripte(agac, bilgi, "")
        self.assertIn("func k_hesap_u2e_ortalama(", gd)
        self.assertIn('v_zaman = T.godot_nesnesi("Time")', gd)
        self.assertIn('T.godot_cagir(v_zaman, "get_ticks_msec", [])', gd)

    @unittest.skipUnless(platform_katmani.godot_bul(), "Godot 4 bulunamadı")
    def test_godot_ta_ayni_cikti(self):
        hedef = os.path.join(self.dizin, "calisma")
        os.makedirs(hedef)
        _py, hata = dil_bul("a.tyd").hazirla(self.OYUN, self.dizin, hedef)
        self.assertIsNone(hata)
        r = subprocess.run([platform_katmani.godot_bul(), "--headless", "--path",
                            os.path.join(hedef, "oyun")], capture_output=True, encoding="utf-8",
                           timeout=120)
        satirlar = [s for s in r.stdout.splitlines() if s and not s.startswith("Godot Engine")]
        self.assertEqual(satirlar[-2:], ["4.5 A cba", "doğru"], r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
