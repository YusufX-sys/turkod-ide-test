"""yz.sohbet: TürKod'da çalışan TYD programı dil modeline arka uç üzerinden sorar."""
import contextlib
import http.server
import importlib.util
import io
import json
import os
import sys
import threading
import unittest
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide.tyd.cozumleyici import cozumle  # noqa: E402
from turkod_ide.tyd.denetci import denetle  # noqa: E402

KITAPLIK = os.path.join(KOK, "turkod_ide", "tyd", "kitaplik", "yapay_zeka.py")


def _kitaplik():
    spec = importlib.util.spec_from_file_location("_tyd_yapay_zeka", KITAPLIK)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    sys.modules["_tyd_yapay_zeka"] = m
    return m


class _Sahte(http.server.BaseHTTPRequestHandler):
    gelenler = []

    def do_POST(self):
        veri = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        _Sahte.gelenler.append(veri)
        cevap = {"cevap": f"{len(veri['gecmis']) // 2 + 1}. soru: {veri['soru']}"}
        if veri.get("anahtar") != "gizli":
            cevap = {"hata": "yetkisiz"}
        govde = json.dumps(cevap).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(govde)))
        self.end_headers()
        self.wfile.write(govde)

    def log_message(self, *a):
        pass


class Kitaplik(unittest.TestCase):
    def test_denetim(self):
        a, t = cozumle('kullan yapay_zekâ olarak yz\nyazdır yz.sohbet("Merhaba", sistem: "Kısa ol")\n'
                       'yz.sohbeti_sıfırla()\n')
        _, t2 = denetle(a)
        self.assertEqual([x.kod for x in t + t2 if x.onem == "hata"], [])

    def test_turkod_uzerinden_ve_gecmis(self):
        s = http.server.HTTPServer(("127.0.0.1", 0), _Sahte)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        try:
            m = _kitaplik()
            ortam = {"TYD_SOHBET_ADRES": f"http://127.0.0.1:{s.server_port}/tyd_sohbet",
                     "TYD_SOHBET_ANAHTARI": "gizli"}
            with mock.patch.dict(os.environ, ortam):
                self.assertEqual(m.sohbet("Merhaba"), "1. soru: Merhaba")
                self.assertEqual(m.sohbet("Nasılsın?", sistem="Şiir gibi yaz"), "2. soru: Nasılsın?")
                self.assertEqual(_Sahte.gelenler[-1]["sistem"], "Şiir gibi yaz")
                self.assertEqual(len(_Sahte.gelenler[-1]["gecmis"]), 2)
                m.sohbeti_sıfırla()
                self.assertEqual(m.sohbet("Yeni"), "1. soru: Yeni")
            with mock.patch.dict(os.environ, dict(ortam, TYD_SOHBET_ANAHTARI="yanlış")):
                with self.assertRaisesRegex(m.YapayZekaHatasi, "cevap veremedi: yetkisiz"):
                    m.sohbet("x")
        finally:
            s.shutdown()
            s.server_close()

    def test_turkod_disinda_ollama_yoksa(self):
        m = _kitaplik()
        ortam = {k: v for k, v in os.environ.items() if not k.startswith("TYD_SOHBET")}
        with mock.patch.dict(os.environ, ortam, clear=True), \
                mock.patch("urllib.request.urlopen", side_effect=OSError("kapalı")):
            with self.assertRaisesRegex(m.YapayZekaHatasi, "Ollama"):
                m.sohbet("Merhaba")


class ArkaUc(unittest.TestCase):
    def test_adres_anahtarla_korunur(self):
        from fastapi.testclient import TestClient
        with contextlib.redirect_stdout(io.StringIO()):
            from turkod_ide import server
        c = TestClient(server.app)
        self.assertIn("TürKod'da çalışan", c.post("/tyd_sohbet", json={"anahtar": "x",
                                                                     "soru": "a"}).json()["hata"])
        with mock.patch.object(server.core, "ai_hazir_mi", return_value=(True, "")), \
                mock.patch.object(server.core, "_ai_api_cagri", return_value="Merhaba!") as cagri:
            y = c.post("/tyd_sohbet", json={"anahtar": server._TYD_SOHBET_ANAHTARI, "soru": "Selam",
                                            "gecmis": [{"role": "user", "content": "a"},
                                                       {"role": "bot", "content": "b"}]}).json()
        self.assertEqual(y, {"cevap": "Merhaba!"})
        self.assertEqual(cagri.call_args.kwargs["gecmis_listesi"], [{"role": "user", "content": "a"}])
        with mock.patch.object(server.core, "ai_hazir_mi", return_value=(False, "AI kapalı")):
            y = c.post("/tyd_sohbet", json={"anahtar": server._TYD_SOHBET_ANAHTARI, "soru": "a"}).json()
        self.assertEqual(y, {"hata": "AI kapalı"})


if __name__ == "__main__":
    unittest.main()
