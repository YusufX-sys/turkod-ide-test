"""kullan internet Python'suz: EXE (Dart, dart:io), TYD oynatıcı (ara temsil), web sayfası
(tarayıcının fetch'i) ve npm paketi (Node.js fetch).

İnternet komutlarının sonucu hemen gelmez: yalnızca onları çağıran komutlar eşzamansız olur
(eszamansiz.py); internet kullanmayan programların üretilen kodu değişmez. Aynı program Python'da,
Dart'ta (EXE ve yorumlayıcı) ve JavaScript'te aynı çıktıyı ve aynı hata iletilerini vermeli.

Gerçek internete istek atılmaz: testler 127.0.0.1'de kendi küçük sunucusunu açar.
"""
import http.server
import json
import os
import shutil
import socket
import sys
import threading
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.diller.tyd_dili import _cozumle_denetle  # noqa: E402
from turkod_ide.tyd.ara_temsil import ara_temsil  # noqa: E402
from turkod_ide.tyd.birlestir import python_gerekir  # noqa: E402
from turkod_ide.tyd.dart_uretici import darta  # noqa: E402
from turkod_ide.tyd.js_uretici import JsUretici  # noqa: E402
from turkod_ide.tyd_exe import sdk_bul  # noqa: E402
from tests.tyd.test_dil_veri_hata import (  # noqa: E402
    NODE, Klasorlu, _calistir, _yaz, python_calistir)

HAVA = {"şehir": "Ankara", "sıcaklık": 21, "günler": ["pzt", "sal"], "rüzgar": {"hız": 5.5}}
ISARETLI = {"(sözlük)": {"Ece": 90, "Ali": 75}}
DOSYA = "indirilen dosya: ğüşiöç\n".encode("utf-8")


class _Sunucu(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _yanit(self, kod, govde, tur="text/plain; charset=utf-8"):
        self.send_response(kod)
        self.send_header("Content-Type", tur)
        self.send_header("Content-Length", str(len(govde)))
        self.end_headers()
        self.wfile.write(govde)

    def do_GET(self):
        if self.path == "/hava":
            self._yanit(200, json.dumps(HAVA, ensure_ascii=False).encode("utf-8"),
                        "application/json; charset=utf-8")
        elif self.path == "/isaretli":
            self._yanit(200, json.dumps(ISARETLI, ensure_ascii=False).encode("utf-8"),
                        "application/json")
        elif self.path == "/merhaba":
            self._yanit(200, "Merhaba dünya!".encode("utf-8"))
        elif self.path == "/eski":
            self._yanit(200, "Çok güzel".encode("latin-1"), "text/plain; charset=ISO-8859-1")
        elif self.path == "/dosya":
            self._yanit(200, DOSYA, "application/octet-stream")
        else:
            self._yanit(404, b"yok")

    def do_POST(self):
        govde = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.path == "/yanki":
            # Gelen JSON yazısı olduğu gibi geri döner: her hedef aynı yazıyı göndermeli.
            tur = self.headers.get("Content-Type", "")
            self._yanit(200, b"[" + tur.encode() + b"] " + govde)
        else:
            self._yanit(500, b"bozuk")


def _bos_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


ORNEK = '''kullan internet

adres = "ADRES"
hava = internet.veri_al("{adres}/hava")
yazdır hava.şehir, hava.sıcaklık, hava.rüzgar.hız
yazdır hava.günler, hava.anahtarlar()
yazdır hava
yazdır internet.al("{adres}/merhaba"), internet.al("{adres}/eski")
notlar = internet.veri_al("{adres}/isaretli")
yazdır notlar, notlar.al("Ece")
yazdır internet.gönder("{adres}/yanki", sözlük("ad": "Ece", "puanlar": liste(90, 70), "geçti": doğru, "not": yok))

komut sıcaklık(şehir):
    h = internet.veri_al("{adres}/hava")
    ver "{şehir}: {h.sıcaklık} derece"

komut rapor():
    yazdır sıcaklık("Ankara")

rapor()
dene:
    internet.al("{adres}/olmayan")
olmazsa:
    yazdır hata
dene:
    internet.veri_al("{adres}/merhaba")
olmazsa:
    yazdır hata
dene:
    internet.al("ftp://örnek.com")
olmazsa:
    yazdır hata
dene:
    internet.gönder("{adres}/bozuk", 1)
olmazsa:
    yazdır hata
dene:
    internet.al("KAPALI")
olmazsa:
    yazdır hata
internet.indir("{adres}/dosya", "inen.txt")
yazdır "bitti"
'''


def _beklenen(adres, kapali):
    return [
        "Ankara 21 5.5",
        'liste("pzt", "sal") liste("şehir", "sıcaklık", "günler", "rüzgar")',
        'kayıt(şehir: "Ankara", sıcaklık: 21, günler: liste("pzt", "sal"), rüzgar: kayıt(hız: 5.5))',
        "Merhaba dünya! Çok güzel",
        'sözlük("Ece": 90, "Ali": 75) 90',
        '[application/json; charset=utf-8] {"ad": "Ece", "puanlar": [90, 70], "geçti": true, '
        '"not": null}',
        "Ankara: 21 derece",
        f"{adres}/olmayan açılamadı: sayfa bulunamadı (404).",
        f"{adres}/merhaba veri (JSON) vermedi; yazı için internet.al kullan.",
        '"ftp://örnek.com" bir internet adresine benzemiyor; https:// ile başlamalı.',
        f"{adres}/bozuk açılamadı: sitede bir sorun var (500).",
        f"{kapali} adresine bağlanamadım. İnternete bağlı mısın? Adres doğru mu?",
        "bitti",
    ]


class Hedefler(unittest.TestCase):
    def cozumle(self, kod):
        agac, bilgi, t = _cozumle_denetle(kod, KOK)
        self.assertEqual([x.metin() for x in t if x.onem == "hata"], [])
        return agac, bilgi

    def test_python_gerekmez(self):
        agac, bilgi = self.cozumle(ORNEK)
        for hedef in ("exe", "oynatıcı", "web"):
            self.assertFalse(python_gerekir(agac, bilgi, hedef), hedef)
        self.assertTrue(python_gerekir(agac, bilgi, "ara"))       # canlı önizleme Python'la

    def test_beklenemeyen_yerde_python(self):
        # hesapla / pencere içinde internet: EXE ve pencereli program bugünkü gibi Python'la.
        agac, bilgi = self.cozumle('kullan internet\nhesapla x = internet.al("http://a")\n'
                                   'yazdır 1\n')
        self.assertTrue(python_gerekir(agac, bilgi, "exe"))
        self.assertTrue(python_gerekir(agac, bilgi, "oynatıcı"))
        agac, bilgi = self.cozumle('kullan internet\npencere "P":\n    yazı internet.al("http://a")\n')
        self.assertTrue(python_gerekir(agac, bilgi, "oynatıcı"))
        with self.assertRaises(ValueError):                        # web: açık bir Türkçe ileti
            ara_temsil(agac, bilgi, "", hedef="web")

    def test_yalnizca_bekleyenler_eszamansiz(self):
        agac, bilgi = self.cozumle(ORNEK.replace("ADRES", "http://x"))
        dart = darta(agac, bilgi)
        self.assertIn("Future<Object?> k_s$131$cakl$131$k(", dart)
        self.assertIn("Future<void> main() async", dart)
        self.assertIn("tydHazirKitapliklariKur();", dart)
        ir = ara_temsil(agac, bilgi, "", hedef="oynatıcı")
        self.assertTrue(ir.get("b"))
        # internet kullanmayan program: eşzamansız hiçbir şey yok
        agac, bilgi = self.cozumle("komut iki_kat(x):\n    ver x * 2\nyazdır iki_kat(3)\n")
        dart = darta(agac, bilgi)
        self.assertNotIn("async", dart)
        self.assertNotIn("await", dart)
        self.assertNotIn("b", ara_temsil(agac, bilgi, "", hedef="oynatıcı"))

    def test_web_ara_temsili(self):
        agac, bilgi = self.cozumle(ORNEK.replace("ADRES", "http://x"))
        ir = ara_temsil(agac, bilgi, "", hedef="web")
        self.assertTrue(ir.get("b"))
        self.assertIn({"t": "alan", "s": 1, "ad": "internet", "alan": "internet"}, ir["govde"])


class Calistir(Klasorlu):
    @classmethod
    def setUpClass(cls):
        cls.sunucu = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Sunucu)
        cls.adres = f"http://127.0.0.1:{cls.sunucu.server_address[1]}"
        cls.kapali = f"http://127.0.0.1:{_bos_port()}"
        threading.Thread(target=cls.sunucu.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.sunucu.shutdown()
        cls.sunucu.server_close()

    def setUp(self):
        super().setUp()
        self.kod = ORNEK.replace("ADRES", self.adres).replace("KAPALI", self.kapali)
        self.beklenen = _beklenen(self.adres, self.kapali)

    def indirilen(self):
        with open(os.path.join(self.klasor, "inen.txt"), "rb") as f:
            self.assertEqual(f.read(), DOSYA)
        os.remove(os.path.join(self.klasor, "inen.txt"))

    def test_python(self):
        out, err = python_calistir(self.kod, self.klasor)
        self.assertEqual(out, self.beklenen, err)
        self.indirilen()

    @unittest.skipUnless(sdk_bul("dart"), "Dart SDK yok")
    def test_dart(self):
        for ad in ("yorumlayici.dart", "c_kopru.dart", "hazir_kitapliklar.dart"):
            shutil.copy2(os.path.join(KOK, "tyd_oynatici", "lib", ad), self.klasor)
        agac, bilgi, _t = _cozumle_denetle(self.kod, self.klasor)
        # EXE'nin kodu
        _yaz(self.klasor, "main.dart", darta(agac, bilgi, sonda_bekle=False))
        kod, out, err = _calistir([sdk_bul("dart"), "run", "main.dart"], self.klasor)
        self.assertEqual(out, self.beklenen, err)
        self.indirilen()
        # TYD oynatıcının yorumlayıcısı (ara temsil; en üstteki kod beklediği için calistirB)
        _yaz(self.klasor, "program.tydj", json.dumps(ara_temsil(agac, bilgi, "", hedef="oynatıcı"),
                                                    ensure_ascii=False))
        _yaz(self.klasor, "ir.dart", IR_BEKLEYEN)
        kod, out, err = _calistir([sdk_bul("dart"), "run", "ir.dart", "program.tydj"], self.klasor)
        self.assertEqual(out, self.beklenen, err)
        self.indirilen()

    @unittest.skipUnless(NODE, "Node.js yok")
    def test_javascript(self):
        agac, bilgi, _t = _cozumle_denetle(self.kod, self.klasor)
        _yaz(self.klasor, "program.mjs", JsUretici(agac, bilgi).uret([]))
        shutil.copy2(os.path.join(KOK, "turkod_ide", "tyd", "kitaplik", "tyd_calisma.js"), self.klasor)
        kod, out, err = _calistir([NODE, "program.mjs"], self.klasor)
        self.assertEqual(out, self.beklenen, err)
        self.indirilen()


# Oynatıcının main.dart'ı gibi: hazır kitaplıklar kurulur, bekleyen program calistirB ile çalışır.
IR_BEKLEYEN = """import 'dart:convert';
import 'dart:io';
import 'hazir_kitapliklar.dart';
import 'yorumlayici.dart';

Future<void> main(List<String> a) async {
  tydHazirKitapliklariKur();
  final ir = jsonDecode(File(a[0]).readAsStringSync()) as Map;
  final y = Yorumlayici(ir['program'] as List, cikti: (s) => print(s));
  if (ir['b'] == true) {
    await y.calistirB(ir['govde'] as List);
  } else {
    y.calistir(ir['govde'] as List);
  }
}
"""


if __name__ == "__main__":
    unittest.main()
