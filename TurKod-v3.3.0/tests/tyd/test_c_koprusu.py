"""C kapısı: `c "kitaplık"` köprüsü (sözleşme, Python'da ctypes, EXE'de dart:ffi, başlık
dosyasından çıkarma). Sistemin C kitaplığı her sistemde vardır; derleyici bulunursa (Linux ve
macOS deneme makinelerinde) küçük bir C kitaplığı derlenip o da denenir."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.diller import dil_bul  # noqa: E402
from turkod_ide.diller.tyd_dili import _cozumle_denetle  # noqa: E402
from turkod_ide.tyd import kopru  # noqa: E402
from turkod_ide.tyd.birlestir import python_gerekir  # noqa: E402
from turkod_ide.tyd.dart_uretici import darta  # noqa: E402
from turkod_ide.tyd.kopru_cikar import h_koprusu, kopru_komutu  # noqa: E402
from turkod_ide.tyd_exe import sdk_bul  # noqa: E402

if os.name == "nt":
    SISTEM_C = "msvcrt"
elif sys.platform == "darwin":
    SISTEM_C = "System"
else:
    SISTEM_C = "c"

CRT = f"""köprü crt
c "{SISTEM_C}"
komut mutlak(x: tamsayı) -> tamsayı = abs
komut uzun_mutlak(x: long) -> long = labs
komut uzunluk(y: yazı) -> uzun_işaretsiz = strlen
komut sayıya(y: yazı) -> ondalık = atof
komut büyüt(h: tamsayı) -> tamsayı = toupper
"""
PROGRAM = """kullan "crt.tydk"
yazdır crt.mutlak(-42), crt.uzun_mutlak(-5), crt.uzunluk("merhaba"), crt.sayıya("3.25"), crt.büyüt(97)
yazdır crt.uzunluk("çağ")
yazdır crt.mutlak(2.5)
"""
BEKLENEN = ["42 5 7 3.25 65", "5"]
HATA = '"mutlak" komutunun "x" girdisi tam sayı olmalı'

HESAP_H = """/* Örnek */
#ifndef HESAP_H
#define HESAP_H
#include <stddef.h>
#ifdef _WIN32
#  define HESAP_API __declspec(dllexport)
#else
#  define HESAP_API __attribute__((visibility("default")))
#endif
#ifdef __cplusplus
extern "C" {
#endif
typedef struct hesap_kutu hesap_kutu;
typedef enum { HESAP_TAMAM = 0, HESAP_HATA = 1 } hesap_durum;
typedef struct { double x, y; } hesap_nokta;
typedef void (*hesap_geri)(int);

HESAP_API int hesap_add(int a, int b);
HESAP_API double hesap_scale(double value, float factor);
HESAP_API const char *hesap_version(void);
HESAP_API size_t hesap_string_length(const char *text);
HESAP_API hesap_kutu *hesap_create(int start);
HESAP_API int hesap_get(const hesap_kutu *box);
HESAP_API void hesap_free(hesap_kutu *box);
HESAP_API hesap_durum hesap_status(hesap_kutu *box);
HESAP_API void hesap_set_callback(hesap_geri cb);
HESAP_API int hesap_printf(const char *fmt, ...);
HESAP_API hesap_nokta hesap_origin(void);
HESAP_API short hesap_small(void);
HESAP_API extern int hesap_counter;
static inline int hesap_twice(int x) { return x * 2; }
#ifdef __cplusplus
}
#endif
#endif
"""
HESAP_C = """#include <stdlib.h>
#include <string.h>
#include "hesap.h"
struct hesap_kutu { int deger; };
int hesap_counter = 7;
int hesap_add(int a, int b) { hesap_counter++; return a + b; }
double hesap_scale(double value, float factor) { return value * factor; }
const char *hesap_version(void) { return "1.2 çalışıyor"; }
size_t hesap_string_length(const char *text) { return text ? strlen(text) : 0; }
hesap_kutu *hesap_create(int start) { hesap_kutu *k = malloc(sizeof *k); k->deger = start; return k; }
int hesap_get(const hesap_kutu *box) { return box ? box->deger : -1; }
void hesap_free(hesap_kutu *box) { free(box); }
hesap_durum hesap_status(hesap_kutu *box) { return box ? HESAP_TAMAM : HESAP_HATA; }
void hesap_set_callback(hesap_geri cb) { (void)cb; }
int hesap_printf(const char *fmt, ...) { (void)fmt; return 0; }
hesap_nokta hesap_origin(void) { hesap_nokta n = {0, 0}; return n; }
short hesap_small(void) { return 1; }
"""
HESAP_PROGRAM = """kullan "hesap.tydk"
yazdır hesap.ekle(2, 3), hesap.sayaç
yazdır hesap.sürüm(), hesap.yazı_uzunluk("abc")
k = hesap.oluştur(41)
yazdır hesap.al(k), hesap.durum(k), hesap.durum(yok)
hesap.bırak(k)
yazdır hesap.ölçekle(2, 0.5)
"""
HESAP_BEKLENEN = ["5 8", "1.2 çalışıyor 3", "41 0 1", "1"]


def _yaz(klasor, ad, metin):
    with open(os.path.join(klasor, ad), "w", encoding="utf-8") as f:
        f.write(metin)


def _python_calistir(kod, klasor):
    py, hata = dil_bul("a.tyd").hazirla(kod, klasor, klasor)
    assert hata is None, hata
    _yaz(klasor, "_program.py", "import _tyd_calisma\n" + py)
    r = subprocess.run([sys.executable, "-X", "utf8", "_program.py"], cwd=klasor,
                       capture_output=True, encoding="utf-8", timeout=60)
    return r.stdout.splitlines(), r.stderr


def _dart_calistir(kod, klasor):
    agac, bilgi, t = _cozumle_denetle(kod, klasor)
    assert not [x for x in t if x.onem == "hata"], [x.mesaj for x in t]
    _yaz(klasor, "main.dart", darta(agac, bilgi))
    for ad in ("yorumlayici.dart", "c_kopru.dart", "hazir_kitapliklar.dart"):
        shutil.copy2(os.path.join(KOK, "tyd_oynatici", "lib", ad), klasor)
    r = subprocess.run([sdk_bul("dart"), "run", "main.dart"], cwd=klasor, capture_output=True,
                       encoding="utf-8", errors="replace", timeout=300)
    return r.stdout.splitlines(), r.stderr


def _derleyici():
    for ad in ("cc", "gcc", "clang"):
        yol = shutil.which(ad)
        if yol:
            return yol
    return None


class KlasorluTest(unittest.TestCase):
    def setUp(self):
        self.klasor = tempfile.mkdtemp(prefix="tyd_c_")
        _yaz(self.klasor, "crt.tydk", CRT)

    def tearDown(self):
        shutil.rmtree(self.klasor, ignore_errors=True)


class Sozlesme(unittest.TestCase):
    def test_turler_ve_ozet(self):
        k, h = kopru.coz(CRT)
        self.assertEqual(h, [])
        self.assertEqual(k.hedefler, {"c": SISTEM_C})
        u = k.uyeler["uzunluk"]
        self.assertEqual((u.tur, u.c_tur), ("sayı", "uint64"))
        self.assertEqual([(g.tur, g.c_tur) for g in u.girdiler], [("yazı", "char*")])
        o = k.ozet()
        self.assertEqual(o["c"]["mutlak"], [["int32"], "int32"])
        self.assertEqual(o["c"]["uzun_mutlak"], [["long"], "long"])
        self.assertIn("dizin", o)

    def test_hatalar(self):
        def hatalar(govde):
            _k, h = kopru.coz('köprü k\nc "x"\n' + govde)
            return " | ".join(m for _s, m in h)
        self.assertIn("türünü tam yaz", hatalar("komut f(x: sayı) -> tamsayı\n"))
        self.assertIn("dizi türünü", hatalar("komut f(x: liste) -> yok\n"))
        self.assertIn("bir C türü değil", hatalar("komut f(x: kayan) -> yok\n"))
        self.assertIn("seçimli", hatalar("komut f(x?: tamsayı) -> yok\n"))
        self.assertIn("değer yazı olamaz", hatalar("değer ad: yazı\n"))
        self.assertEqual(hatalar("tür Kutu\n    özellik a: tamsayı\n"), "")    # yapı (struct)
        self.assertEqual(hatalar("komut f(x: tamsayı, y: adres) -> yok\n"), "")

    def test_kitaplik_adlari(self):
        self.assertEqual(kopru.c_kitaplik_adlari("hesap", "win32"), ["hesap.dll", "libhesap.dll"])
        self.assertEqual(kopru.c_kitaplik_adlari("hesap", "linux"), ["libhesap.so", "hesap.so"])
        self.assertEqual(kopru.c_kitaplik_adlari("hesap", "darwin"), ["libhesap.dylib", "hesap.dylib"])
        self.assertEqual(kopru.c_kitaplik_adlari("libc.so.6", "linux"), ["libc.so.6"])

    def test_hedefler(self):
        klasor = tempfile.mkdtemp(prefix="tyd_c_")
        try:
            _yaz(klasor, "crt.tydk", CRT)
            a, b, _t = _cozumle_denetle(PROGRAM, klasor)
            self.assertFalse(python_gerekir(a, b, "exe"))        # EXE: dart:ffi
            self.assertTrue(python_gerekir(a, b, "oynatıcı"))    # ara temsil C'yi çağıramaz
            self.assertIn("lookupFunction<Int32 Function(Int32), int Function(int)>", darta(a, b))
        finally:
            shutil.rmtree(klasor, ignore_errors=True)


class Cikarma(unittest.TestCase):
    def test_baslik(self):
        t = h_koprusu(HESAP_H, "hesap")
        k, h = kopru.coz(t)
        self.assertEqual(h, [], t)
        self.assertEqual(k.hedefler, {"c": "hesap"})
        u = k.uyeler
        self.assertEqual(u["ekle"].yabanci, "hesap_add")
        self.assertEqual([(g.ad, g.c_tur) for g in u["ekle"].girdiler], [("a", "int32"), ("b", "int32")])
        self.assertEqual(u["ölçekle"].girdiler[1].c_tur, "float")
        self.assertEqual(u["sürüm"].c_tur, "char*")
        self.assertEqual(u["oluştur"].c_tur, "pointer")             # gizli yapı → adres
        self.assertEqual(u["al"].girdiler[0].c_tur, "pointer")
        self.assertEqual(u["durum"].c_tur, "int32")                 # enum → tamsayı
        self.assertEqual(u["bırak"].c_tur, "void")
        self.assertEqual(u["geri_çağrı_ayarla"].girdiler[0].c_tur, "pointer")
        self.assertEqual((u["sayaç"].cesit, u["sayaç"].yabanci), ("değer", "hesap_counter"))
        for atlanan in ("hesap_printf", "hesap_origin", "hesap_small"):
            self.assertIn(f"--   {atlanan}:", t)
        self.assertNotIn("twice", t)                                # satır içi: kitaplıkta yok

    def test_komut(self):
        klasor = tempfile.mkdtemp(prefix="tyd_c_")
        try:
            _yaz(klasor, "hesap.h", HESAP_H)
            cikti = os.path.join(klasor, "h.tydk")
            satirlar = []
            self.assertEqual(kopru_komutu(["c", os.path.join(klasor, "hesap.h"), "--kitaplık", "hesapkit",
                                           "--çıktı", cikti], satirlar.append), 0)
            with open(cikti, encoding="utf-8") as f:
                self.assertIn('c "hesapkit"', f.read())
            self.assertIn("[KÖPRÜ]", satirlar[0])
        finally:
            shutil.rmtree(klasor, ignore_errors=True)


class PythondaCalisma(KlasorluTest):
    def test_sistem_kitapligi(self):
        out, err = _python_calistir(PROGRAM, self.klasor)
        self.assertEqual(out, BEKLENEN, err)
        self.assertIn(HATA, err)

    def test_kitaplik_yok(self):
        _yaz(self.klasor, "yok.tydk", 'köprü y\nc "boyle_bir_kitaplik_yok_xyz"\nkomut f() -> yok\n')
        out, err = _python_calistir('kullan "yok.tydk"\ny.f()\n', self.klasor)
        self.assertIn("C kitaplığı bulunamadı", err)

    def test_islev_yok(self):
        _yaz(self.klasor, "y.tydk", f'köprü y\nc "{SISTEM_C}"\nkomut f() -> yok = boyle_islev_yok_xyz\n')
        out, err = _python_calistir('kullan "y.tydk"\ny.f()\n', self.klasor)
        self.assertIn("işlevi bulunamadı", err)


@unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
class ExedeCalisma(KlasorluTest):
    def test_sistem_kitapligi(self):
        out, err = _dart_calistir(PROGRAM, self.klasor)
        self.assertEqual(out, BEKLENEN, err)
        self.assertIn(HATA, err + "\n".join(out))


class ExeKitaplikKopyalama(KlasorluTest):
    def test_kitaplik_yanina(self):
        from turkod_ide.tyd_exe import _c_kitapliklarini_koy
        _yaz(self.klasor, "hesap.tydk", 'köprü hesap\nc "hesap"\nkomut ekle(a: tamsayı, b: tamsayı) -> tamsayı\n')
        dosya = kopru.c_kitaplik_adlari("hesap")[0]
        _yaz(self.klasor, dosya, "sahte")
        a, b, _t = _cozumle_denetle('kullan "hesap.tydk"\nyazdır hesap.ekle(1, 2)\n', self.klasor)
        hedef = os.path.join(self.klasor, "cikti")
        os.makedirs(hedef)
        satirlar = []
        _c_kitapliklarini_koy(a, b, hedef, satirlar.append)
        self.assertTrue(os.path.isfile(os.path.join(hedef, dosya)), satirlar)


@unittest.skipUnless(_derleyici(), "C derleyicisi yok")
class DerlenmisKitaplik(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.klasor = tempfile.mkdtemp(prefix="tyd_c_derle_")
        _yaz(cls.klasor, "hesap.h", HESAP_H)
        _yaz(cls.klasor, "hesap.c", HESAP_C)
        dosya = kopru.c_kitaplik_adlari("hesap")[0]
        komut = [_derleyici(), "-shared", "-O1", "-o", dosya, "hesap.c"]
        if os.name != "nt":
            komut.insert(1, "-fPIC")
        r = subprocess.run(komut, cwd=cls.klasor, capture_output=True, encoding="utf-8",
                           errors="replace")
        if r.returncode != 0:
            raise unittest.SkipTest("C kitaplığı derlenemedi: " + r.stderr[-500:])
        _yaz(cls.klasor, "hesap.tydk", h_koprusu(HESAP_H, "hesap"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.klasor, ignore_errors=True)

    def test_python(self):
        out, err = _python_calistir(HESAP_PROGRAM, self.klasor)
        self.assertEqual(out, HESAP_BEKLENEN, err)

    @unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
    def test_exe(self):
        out, err = _dart_calistir(HESAP_PROGRAM, self.klasor)
        self.assertEqual(out, HESAP_BEKLENEN, err)


if __name__ == "__main__":
    unittest.main()
