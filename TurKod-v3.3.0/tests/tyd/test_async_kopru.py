"""Eşzamansız köprü komutları (`eşzamansız komut ...`): Promise / Future dönen köprü komutunun
sonucu web sayfasında (yorumlayıcı), npm paketinde (JavaScript) ve EXE'de (Dart) beklenir.

Yalnızca bekleyen komutlar (ve onları çağıranlar) eşzamansız olur; köprüsüz ya da bekleyen
komutu olmayan programların üretilen kodu değişmez. Python'da sonuç zaten her yerde beklenir:
beklenemeyen yerler Python'da uyarı, web sayfası ve EXE'de hatadır.
"""
import json
import os
import shutil
import sys
import unittest
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.diller.tyd_dili import _cozumle_denetle  # noqa: E402
from turkod_ide.tyd import eszamansiz, kopru  # noqa: E402
from turkod_ide.tyd.ara_temsil import ara_temsil  # noqa: E402
from turkod_ide.tyd.dart_uretici import DartUretici, darta  # noqa: E402
from turkod_ide.tyd.js_uretici import JsUretici  # noqa: E402
from turkod_ide.tyd.kopru_cikar import dts_koprusu  # noqa: E402
from turkod_ide.tyd_exe import sdk_bul  # noqa: E402
from tests.tyd.test_dil_veri_hata import (  # noqa: E402
    NODE, ORNEK as DIL_ORNEK, Klasorlu, _calistir, _yaz, python_calistir)

KOPRU = """köprü yavaş
python yavas_py
javascript "./yavas.mjs"
dart "yavas.dart"
eşzamansız komut iki_katı(x: sayı) -> sayı = ikiKati
komut selam(ad: yazı) -> yazı = selam
komut sayaç() -> Sayaç = sayac
eşzamansız komut liste_al() -> liste = liste
eşzamansız komut hatalı() -> yok = hatali
tür Sayaç = Sayac
    eşzamansız komut artır(k: sayı) -> sayı = artir
"""
YAVAS_PY = """import asyncio

async def ikiKati(x):
    await asyncio.sleep(0.001)
    return x * 2

def selam(ad):
    return "Merhaba " + ad

class Sayac:
    def __init__(self):
        self.n = 0
    async def artir(self, k):
        self.n += k
        return self.n

def sayac():
    return Sayac()

async def liste():
    return [1, 2, 3]

async def hatali():
    raise ValueError("olmadı")
"""
YAVAS_JS = """const bekle = () => new Promise((r) => setTimeout(r, 2));
export async function ikiKati(x) { await bekle(); return x * 2; }
export function selam(ad) { return "Merhaba " + ad; }
class Sayac { constructor() { this.n = 0; } async artir(k) { await bekle(); this.n += k; return this.n; } }
export function sayac() { return new Sayac(); }
export async function liste() { return [1, 2, 3]; }
export async function hatali() { await bekle(); throw new Error("olmadı"); }
"""
YAVAS_DART = """Future<num> ikiKati(num x) async {
  await Future<void>.delayed(const Duration(milliseconds: 2));
  return x * 2;
}

String selam(String ad) => 'Merhaba $ad';

class Sayac {
  num n = 0;
  Future<num> artir(num k) async {
    await Future<void>.delayed(const Duration(milliseconds: 2));
    n += k;
    return n;
  }
}

Sayac sayac() => Sayac();

Future<List<int>> liste() async => [1, 2, 3];

Future<void> hatali() async {
  await Future<void>.delayed(const Duration(milliseconds: 2));
  throw StateError('olmadı');
}
"""
PROGRAM = """kullan "yavaş.tydk"

komut dört_katı(x):
    ver yavaş.iki_katı(yavaş.iki_katı(x))

komut özet(x):
    d = dört_katı(x) + 1
    ver "sonuç {d}"

komut düz(x):
    ver x + 1

yazdır yavaş.selam("Ece"), düz(1)
yazdır özet(5)
s = yavaş.sayaç()
s.artır(2)
yazdır s.artır(3)
toplam = 0
yavaş.liste_al() içindeki her x için:
    toplam = toplam + yavaş.iki_katı(x)
yazdır toplam
dene:
    yavaş.hatalı()
olmazsa:
    yazdır "yakalandı"
eğer dört_katı(1) = 4 ve yavaş.iki_katı(1) = 2:
    yazdır "tamam"
"""
BEKLENEN = ["Merhaba Ece 2", "sonuç 21", "5", "12", "yakalandı", "tamam"]

# Web sayfasında köprünün javascript karşılığı yerine (web_kopru.dart): eşzamansız komutlar Future döner.
IR_CALISTIR = """import 'dart:convert';
import 'dart:io';
import 'yorumlayici.dart';

class _Sayac {
  num n = 0;
}

TydKopruNesne _sayac(_Sayac s) => TydKopruNesne(s, {
      'artır': (n) => TydYerlesik('artır', 1, 1, (a) async {
            await Future<void>.delayed(const Duration(milliseconds: 2));
            s.n += a[0] as num;
            return s.n;
          }),
    }, {});

Future<void> main(List<String> a) async {
  tydKopruYukleyici = (Map ozet) => TydKopruNesne('yavaş', {
        'iki_katı': (n) => TydYerlesik('iki_katı', 1, 1, (a) async {
              await Future<void>.delayed(const Duration(milliseconds: 2));
              return (a[0] as num) * 2;
            }),
        'selam': (n) => TydYerlesik('selam', 1, 1, (a) => 'Merhaba ${a[0]}'),
        'sayaç': (n) => TydYerlesik('sayaç', 0, 0, (a) => _sayac(_Sayac())),
        'liste_al': (n) => TydYerlesik('liste_al', 0, 0, (a) async => <Object?>[1, 2, 3]),
        'hatalı': (n) => TydYerlesik('hatalı', 0, 0, (a) async {
              await Future<void>.delayed(const Duration(milliseconds: 2));
              throw StateError('olmadı');
            }),
      }, {});
  final ir = jsonDecode(File(a[0]).readAsStringSync()) as Map;
  final y = Yorumlayici(ir['program'] as List, cikti: (s) => print(s));
  try {
    if (ir['b'] == true) {
      await y.calistirB(ir['govde'] as List);
    } else {
      y.calistir(ir['govde'] as List);
    }
  } on TydHata catch (h) {
    print('HATA: $h');
  }
}
"""


class Klasor(Klasorlu):
    def setUp(self):
        super().setUp()
        _yaz(self.klasor, "yavaş.tydk", KOPRU)

    def denetle(self, kod):
        agac, bilgi, t = _cozumle_denetle(kod, self.klasor)
        return agac, bilgi, t


class Sozlesme(unittest.TestCase):
    def test_eszamansiz_komut(self):
        k, h = kopru.coz(KOPRU)
        self.assertEqual(h, [])
        self.assertTrue(k.uyeler["iki_katı"].eszamansiz)
        self.assertFalse(k.uyeler["selam"].eszamansiz)
        self.assertTrue(k.turler["Sayaç"].uyeler["artır"].eszamansiz)
        self.assertEqual(k.ozet()["bekleyen"], ["iki_katı", "liste_al", "hatalı", "Sayaç.artır"])
        # özetteki üye listeleri değişmez (Python'un çalışma kitaplığı beş öğe bekler)
        self.assertEqual(len(k.ozet()["uyeler"]["iki_katı"]), 5)

    def test_ascii_yazim_ve_eszamansizsiz_ozet(self):
        k, h = kopru.coz("köprü a\njavascript a\neszamansiz komut b() -> sayı\nkomut c()\n")
        self.assertEqual(h, [])
        self.assertTrue(k.uyeler["b"].eszamansiz)
        k, h = kopru.coz("köprü a\njavascript a\nkomut c()\n")
        self.assertNotIn("bekleyen", k.ozet())

    def test_yanlis_yerde(self):
        _k, h = kopru.coz("köprü a\njavascript a\neşzamansız değer b: sayı\n")
        self.assertIn("yalnızca komut", h[0][1])
        _k, h = kopru.coz('köprü a\nc "a"\neşzamansız komut b() -> tamsayı\n')
        self.assertTrue(any("eşzamansız yazmayın" in m for _s, m in h), h)

    def test_dts_promise(self):
        metin = dts_koprusu("export declare function getData(url: string): Promise<string>;\n"
                            "export declare function add(a: number, b: number): number;\n"
                            "export declare class Client { fetchUser(id: number): Promise<User>; }\n"
                            "export interface User { name: string; }\n", "paket")
        self.assertIn("eşzamansız komut veri_al(adres: yazı = url) -> yazı = getData", metin)
        self.assertIn("\nkomut ekle(a: sayı, b: sayı) -> sayı = add", metin)
        self.assertIn("    eşzamansız komut kullanıcı_getir(kimlik: sayı = id) -> Kullanıcı = fetchUser",
                      metin)
        k, h = kopru.coz(metin)
        self.assertEqual(h, [])


class Denetci(Klasor):
    def test_hatasiz_ve_isaretli(self):
        agac, bilgi, t = self.denetle(PROGRAM)
        self.assertEqual([x.metin() for x in t], [])
        es = eszamansiz.coz(agac, bilgi)
        self.assertEqual(es.komutlar, {"dört_katı", "özet"})        # düz bekleyen değil
        self.assertEqual(es.sorunlar, [])

    def test_beklenemeyen_yerler(self):
        kod = ('kullan "yavaş.tydk"\n'
               "komut f(x):\n    ver yavaş.iki_katı(x)\n"
               "l = liste(1, 2).dönüştür(f)\n"
               "g = f\n"
               "hesapla h = yavaş.iki_katı(2)\n"
               "tür T:\n    a: sayı\n    komut b():\n        ver f(1)\n")
        _a, _b, t = self.denetle(kod)
        kodlar = [(x.kod, x.onem, x.satir) for x in t]
        self.assertEqual(kodlar, [("TYD0605", "uyarı", 4), ("TYD0606", "uyarı", 5),
                                  ("TYD0607", "uyarı", 6), ("TYD0607", "uyarı", 10)])
        self.assertIn("dönüştür onu web sayfasında ve EXE'de bekleyemez", t[0].ileti)
        self.assertIn("türün komutu içinde", t[3].ileti)
        # web sayfası, EXE ve npm paketi üretilemez; Türkçe ileti
        agac, bilgi, _t = self.denetle(kod)
        for uret in (lambda: darta(agac, bilgi), lambda: JsUretici(agac, bilgi).uret([]),
                     lambda: ara_temsil(agac, bilgi, "", hedef="web")):
            with self.assertRaises(ValueError) as e:
                uret()
            self.assertIn("4. satırda", str(e.exception))

    def test_python_uyarida_calisir(self):
        kod = ('kullan "yavaş.tydk"\n'
               "komut f(x):\n    ver yavaş.iki_katı(x)\n"
               "yazdır liste(1, 2).dönüştür(f)\n")
        _yaz(self.klasor, "yavas_py.py", YAVAS_PY)
        out, err = python_calistir(kod, self.klasor)
        self.assertEqual(out, ["liste(2, 4)"], err)


class AyniKalir(Klasor):
    """Bekleyen komutu olmayan programlarda eşzamansız çözüm hiçbir şeyi değiştirmez."""

    def _ciktilar(self, kod):
        agac, bilgi, t = self.denetle(kod)
        self.assertFalse([x for x in t if x.onem == "hata"], [x.metin() for x in t])
        return [darta(agac, bilgi), JsUretici(agac, bilgi).uret([]),
                json.dumps(ara_temsil(agac, bilgi, "", hedef="web"), ensure_ascii=False)]

    def test_kopruusuz_ve_eszamansizsiz(self):
        _yaz(self.klasor, "sade.tydk", KOPRU.replace("eşzamansız ", "").replace("köprü yavaş", "köprü sade"))
        programlar = [DIL_ORNEK, PROGRAM.replace("yavaş", "sade")]
        for kod in programlar:
            once = self._ciktilar(kod)
            with mock.patch.object(eszamansiz.Eszamansiz, "_isaret_var", lambda self, d: False):
                sonra = self._ciktilar(kod)
            self.assertEqual(once, sonra)
            for c in once:
                self.assertNotIn("async", c)
                self.assertNotIn("await", c)
                self.assertNotIn('"b": true', c)
            self.assertIn("void _program() {", once[0])

    def test_eszamansiz_program_degisir(self):
        agac, bilgi, _t = self.denetle(PROGRAM)
        dart = darta(agac, bilgi)
        self.assertIn("Future<Object?> k_d$f6$rt_kat$131$(Object? v_x) async {", dart)
        self.assertIn("Object? k_d$fc$z(Object? v_x) {", dart)            # düz: değişmez
        self.assertIn("Future<void> _program() async {", dart)
        self.assertIn("    await _program();", dart)
        js = JsUretici(agac, bilgi).uret([])
        self.assertIn("async function k_d$f6$rt_kat$131$(v_x) {", js)
        self.assertIn("\nfunction k_d$fc$z(v_x) {", js)


class Calistir(Klasor):
    def setUp(self):
        super().setUp()
        _yaz(self.klasor, "yavas_py.py", YAVAS_PY)
        _yaz(self.klasor, "yavas.mjs", YAVAS_JS)
        _yaz(self.klasor, "yavas.dart", YAVAS_DART)

    def test_python(self):
        out, err = python_calistir(PROGRAM, self.klasor)
        self.assertEqual(out, BEKLENEN, err)

    @unittest.skipUnless(NODE, "Node.js yok")
    def test_javascript(self):
        agac, bilgi, _t = self.denetle(PROGRAM)
        _yaz(self.klasor, "program.mjs", JsUretici(agac, bilgi).uret([]))
        shutil.copy2(os.path.join(KOK, "turkod_ide", "tyd", "kitaplik", "tyd_calisma.js"), self.klasor)
        kod, out, err = _calistir([NODE, "program.mjs"], self.klasor)
        self.assertEqual(out, BEKLENEN, err)

    @unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
    def test_exe_dart(self):
        shutil.copy2(os.path.join(KOK, "tyd_oynatici", "lib", "yorumlayici.dart"), self.klasor)
        agac, bilgi, _t = self.denetle(PROGRAM)
        _yaz(self.klasor, "main.dart", darta(agac, bilgi, sonda_bekle=False))
        kod, out, err = _calistir([sdk_bul("dart"), "run", "main.dart"], self.klasor)
        self.assertEqual(out, BEKLENEN, err)

    @unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
    def test_web_yorumlayici(self):
        shutil.copy2(os.path.join(KOK, "tyd_oynatici", "lib", "yorumlayici.dart"), self.klasor)
        agac, bilgi, _t = self.denetle(PROGRAM)
        ir = ara_temsil(agac, bilgi, "", hedef="web")
        self.assertTrue(ir["b"])
        komutlar = {d["ad"]: d for d in ir["govde"] if d["t"] == "komut"}
        self.assertTrue(komutlar["özet"].get("eş"))
        self.assertNotIn("eş", komutlar["düz"])
        _yaz(self.klasor, "program.tydj", json.dumps(ir, ensure_ascii=False))
        _yaz(self.klasor, "ir.dart", IR_CALISTIR)
        kod, out, err = _calistir([sdk_bul("dart"), "run", "ir.dart", "program.tydj"], self.klasor)
        self.assertEqual(out, BEKLENEN, err)


class PencereOlayi(Klasor):
    PENCERE = ('kullan "yavaş.tydk"\n'
               "sonuç = 0\n"
               "pencere \"Deneme\":\n"
               "    yazı sonuç\n"
               "    düğme \"Hesapla\":\n"
               "        tıklanınca:\n"
               "            sonuç = yavaş.iki_katı(21)\n"
               "    düğme \"Sıfırla\":\n"
               "        tıklanınca:\n"
               "            sonuç = 0\n")

    def test_olay_eszamansiz(self):
        agac, bilgi, t = self.denetle(self.PENCERE)
        self.assertEqual([x.metin() for x in t], [])
        dart = darta(agac, bilgi)
        self.assertEqual(dart.count("'tıklanınca': () async {"), 1)
        self.assertEqual(dart.count("'tıklanınca': () {"), 1)
        self.assertIn("void _program() {", dart)                         # en üst beklemiyor
        ir = ara_temsil(agac, bilgi, "", hedef="web")
        self.assertNotIn("b", ir)
        metin = json.dumps(ir, ensure_ascii=False)
        self.assertEqual(metin.count('"b": true'), 2)     # olaydaki atama ve iki_katı çağrısı


if __name__ == "__main__":
    unittest.main()
