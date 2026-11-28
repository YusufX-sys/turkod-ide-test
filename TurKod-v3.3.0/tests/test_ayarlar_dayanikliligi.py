"""Ayarlar (turkod_ide/settings.py) dayanıklılığı: bozuk dosya, eşzamanlı yazma,
yazılamayan dosya, Türkçe karakterli yol, eksik alanlar, gizli anahtarlar.

Ayar dosyası geçici bir ev klasörüne yönlendirilir (HOME/USERPROFILE); kullanıcının
gerçek ~/.turkod_ayarlar.json dosyasına dokunulmaz. DPAPI taklit edilir.
"""
import contextlib
import io
import json
import os
import shutil
import stat
import sys
import tempfile
import threading
import unittest
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

with contextlib.redirect_stdout(io.StringIO()):
    from turkod_ide import settings  # noqa: E402
    from turkod_ide.settings import AyarlarYoneticisi  # noqa: E402


class _Taban(unittest.TestCase):
    EV_ADI = "ev"

    def setUp(self):
        self.kok = tempfile.mkdtemp(prefix="turkod_ayar_")
        self.addCleanup(shutil.rmtree, self.kok, True)
        self.ev = os.path.join(self.kok, self.EV_ADI)
        os.makedirs(self.ev)
        st = contextlib.ExitStack()
        self.addCleanup(st.close)
        st.enter_context(mock.patch.dict(os.environ, {"HOME": self.ev, "USERPROFILE": self.ev}))
        # Testler arası tutarlılık: DPAPI yok (POSIX gibi) — gerektiğinde test kendisi taklit eder.
        st.enter_context(mock.patch.object(settings.platform_katmani, "gizli_veri",
                                           return_value=None))
        self.yol = os.path.join(self.ev, ".turkod_ayarlar.json")

    def yaz(self, icerik, kip="w"):
        if isinstance(icerik, bytes):
            with open(self.yol, "wb") as f:
                f.write(icerik)
        else:
            with open(self.yol, "w", encoding="utf-8") as f:
                f.write(icerik)

    def disk(self):
        with open(self.yol, encoding="utf-8") as f:
            return json.load(f)


class YuklemeTestleri(_Taban):
    def test_dosya_yoksa_varsayilanlar(self):
        a = AyarlarYoneticisi()
        self.assertEqual(a.dosya_yolu, self.yol)
        self.assertEqual(a.get("tema"), "Modern Koyu")
        self.assertEqual(a.get("yazi_boyutu"), 14)
        self.assertFalse(os.path.exists(self.yol))   # yalnızca okumak dosya yaratmaz

    def test_kayip_alanlar_varsayilandan_gelir(self):
        self.yaz(json.dumps({"tema": "Açık", "bilinmeyen_eski_ayar": 1}))
        a = AyarlarYoneticisi()
        self.assertEqual(a.get("tema"), "Açık")
        self.assertEqual(a.get("girinti_boyutu"), 4)
        self.assertEqual(a.get("son_dosyalar"), [])
        self.assertEqual(a.get("bilinmeyen_eski_ayar"), 1)   # eski anahtar silinmez
        self.assertEqual(a.get("hic_olmayan", "yedek"), "yedek")

    def test_bozuk_json_yedeklenir_varsayilanlarla_acilir(self):
        bozuk = '{"tema": "Açık", "ai_api_key": "sk-123"'   # kapanmamış
        self.yaz(bozuk)
        a = AyarlarYoneticisi()
        self.assertEqual(a.get("tema"), "Modern Koyu")
        with open(self.yol + ".bozuk", encoding="utf-8") as f:
            self.assertEqual(f.read(), bozuk)
        # İlk set() dosyayı geçerli JSON ile yeniden yazar; yedek kalır.
        self.assertTrue(a.set("tema", "Mavi"))
        self.assertEqual(self.disk()["tema"], "Mavi")
        self.assertTrue(os.path.exists(self.yol + ".bozuk"))

    def test_utf8_olmayan_bayt_bozuk_sayilir(self):
        self.yaz(b'{"tema": "\xfe\xff"}')
        a = AyarlarYoneticisi()
        self.assertEqual(a.get("tema"), "Modern Koyu")
        self.assertTrue(os.path.exists(self.yol + ".bozuk"))

    def test_sozluk_olmayan_json_yok_sayilir(self):
        for icerik in ("[1, 2, 3]", "null", '"metin"', "42"):
            with self.subTest(icerik=icerik):
                self.yaz(icerik)
                a = AyarlarYoneticisi()
                self.assertEqual(a.get("tema"), "Modern Koyu")
                self.assertTrue(a.set("tema", "X"))
                self.assertEqual(self.disk()["tema"], "X")

    def test_bom_ile_kaydedilmis_dosya_okunur(self):
        """Not Defteri (eski Windows) UTF-8'i BOM ile kaydeder. Kullanıcı ayar dosyasını
        elle düzenleyip kaydedince TÜM ayarları (API anahtarı dahil) kaybolmamalı."""
        self.yaz("﻿" + json.dumps({"tema": "Açık", "yazi_boyutu": 20}))
        a = AyarlarYoneticisi()
        self.assertEqual(a.get("tema"), "Açık",
                         "UTF-8 BOM'lu ayar dosyası bozuk sayıldı, ayarlar varsayılana döndü")
        self.assertEqual(a.get("yazi_boyutu"), 20)

    def test_sabit_ayar_dosyadan_ve_setten_degismez(self):
        self.yaz(json.dumps({"gelismis_duzeltme": False}))
        a = AyarlarYoneticisi()
        self.assertIs(a.get("gelismis_duzeltme"), True)
        a.set("gelismis_duzeltme", False)
        self.assertIs(a.get("gelismis_duzeltme"), True)
        self.assertIs(self.disk()["gelismis_duzeltme"], True)

    def test_null_deger_korunur(self):
        self.yaz(json.dumps({"kodi_konum": None, "yazi_boyutu": None}))
        a = AyarlarYoneticisi()
        self.assertIsNone(a.get("kodi_konum"))
        # Kayıtlı None, varsayılanın yerini alır (get yedeğe düşmez).
        self.assertIsNone(a.get("yazi_boyutu"))

    def test_varsayilan_yazi_tipi_sisteme_gore(self):
        for sistem, ad in (("win32", "Consolas"), ("darwin", "Menlo"), ("linux", "DejaVu Sans Mono")):
            with self.subTest(sistem=sistem), mock.patch.object(sys, "platform", sistem):
                self.assertEqual(AyarlarYoneticisi().get("yazi_tipi"), ad)


class TurkceYolTestleri(_Taban):
    EV_ADI = "Kullanıcılar Ğüşiöç İ"

    def test_turkce_ve_boslukli_ev_klasoru(self):
        a = AyarlarYoneticisi()
        self.assertTrue(a.set("son_proje_dizini", os.path.join(self.ev, "Projelerim Ş")))
        self.assertTrue(a.set("tema", "Gün Batımı"))
        b = AyarlarYoneticisi()
        self.assertEqual(b.get("tema"), "Gün Batımı")
        self.assertEqual(b.get("son_proje_dizini"), os.path.join(self.ev, "Projelerim Ş"))
        with open(self.yol, "rb") as f:
            ham = f.read()
        self.assertIn("Gün Batımı".encode("utf-8"), ham)   # ensure_ascii=False, UTF-8
        artik = [n for n in os.listdir(self.ev) if n.endswith(".tmp")]
        self.assertEqual(artik, [])


class EszamanliYazmaTestleri(_Taban):
    def test_ayni_nesnede_cok_is_parcacigi(self):
        a = AyarlarYoneticisi()
        hatalar = []

        def yaz(i):
            try:
                if not a.set(f"anahtar_{i}", i):
                    hatalar.append(i)
            except Exception as e:  # noqa: BLE001
                hatalar.append(e)

        isler = [threading.Thread(target=yaz, args=(i,)) for i in range(25)]
        for t in isler:
            t.start()
        for t in isler:
            t.join(30)
        self.assertEqual(hatalar, [])
        disk = self.disk()
        for i in range(25):
            self.assertEqual(disk[f"anahtar_{i}"], i)
        self.assertEqual([n for n in os.listdir(self.ev) if n.endswith(".tmp")], [])

    def test_iki_pencere_birbirinin_ayarini_silmez(self):
        a = AyarlarYoneticisi()
        b = AyarlarYoneticisi()       # ikinci backend (ikinci pencere)
        a.set("ai_api_key", "sk-gizli")
        b.set("tema", "Açık")         # b'nin bellekteki kopyası eski
        a.set("yazi_boyutu", 18)
        disk = self.disk()
        self.assertEqual(disk["ai_api_key"], "sk-gizli")
        self.assertEqual(disk["tema"], "Açık")
        self.assertEqual(disk["yazi_boyutu"], 18)
        self.assertEqual(AyarlarYoneticisi().get("tema"), "Açık")

    def test_iki_nesne_es_zamanli(self):
        a, b = AyarlarYoneticisi(), AyarlarYoneticisi()
        engel = threading.Barrier(2)

        def calis(nesne, onek):
            engel.wait(5)
            for i in range(10):
                nesne.set(f"{onek}_{i}", i)

        t1 = threading.Thread(target=calis, args=(a, "a"))
        t2 = threading.Thread(target=calis, args=(b, "b"))
        t1.start(); t2.start(); t1.join(60); t2.join(60)
        disk = self.disk()     # her zaman geçerli JSON kalır
        self.assertIsInstance(disk, dict)
        # Her nesnenin kendi son yazdığı değer diskte.
        self.assertTrue("a_9" in disk or "b_9" in disk)


class YazilamayanDosyaTestleri(_Taban):
    def test_tasima_basarisizsa_false_deger_bellekte_sonra_yazilir(self):
        a = AyarlarYoneticisi()
        a.set("tema", "Eski")
        gercek = os.replace
        kilitli = [True]

        def replace(kaynak, hedef):
            if kilitli[0] and os.path.abspath(hedef) == os.path.abspath(self.yol):
                raise PermissionError("antivirüs dosyayı tutuyor")
            return gercek(kaynak, hedef)

        with mock.patch.object(settings.os, "replace", side_effect=replace), \
                mock.patch.object(settings.time, "sleep"):
            self.assertFalse(a.set("tema", "Yeni"))
            self.assertEqual(a.get("tema"), "Yeni")             # bellekte
            self.assertEqual(self.disk()["tema"], "Eski")       # dosya bozulmadı
            self.assertEqual([n for n in os.listdir(self.ev) if n.endswith(".tmp")], [])
            kilitli[0] = False
            # Başka bir ayar değişince bekleyen değer diskteki eskinin altında kalmaz.
            self.assertTrue(a.set("yazi_boyutu", 16))
        disk = self.disk()
        self.assertEqual(disk["tema"], "Yeni")
        self.assertEqual(disk["yazi_boyutu"], 16)

    @unittest.skipUnless(os.name == "nt", "salt okunur dosyanın yerine taşıma Windows'a özgü")
    def test_salt_okunur_dosya_windows(self):
        a = AyarlarYoneticisi()
        a.set("tema", "Eski")
        os.chmod(self.yol, stat.S_IREAD)
        self.addCleanup(os.chmod, self.yol, stat.S_IREAD | stat.S_IWRITE)
        with mock.patch.object(settings.time, "sleep"):
            self.assertFalse(a.set("tema", "Yeni"))
        self.assertEqual(a.get("tema"), "Yeni")
        self.assertEqual(self.disk()["tema"], "Eski")

    def test_klasor_yoksa_false_coktmez(self):
        a = AyarlarYoneticisi()
        a.dosya_yolu = os.path.join(self.kok, "olmayan", "klasor", "ayar.json")
        self.assertFalse(a.set("tema", "X"))
        self.assertEqual(a.get("tema"), "X")

    def test_json_ile_yazilamayan_deger(self):
        a = AyarlarYoneticisi()
        a.set("tema", "Eski")
        self.assertFalse(a.set("bozuk", object()))
        self.assertEqual(self.disk()["tema"], "Eski")    # dosya yarım kalmadı


class GizliAyarTestleri(_Taban):
    @staticmethod
    def _sahte_dpapi(veri, coz):
        return bytes(reversed(veri)) if not coz else bytes(reversed(veri))

    def test_api_anahtari_diskte_duz_durmaz(self):
        with mock.patch.object(settings.platform_katmani, "gizli_veri",
                               side_effect=self._sahte_dpapi):
            a = AyarlarYoneticisi()
            a.set("ai_api_key", "sk-cok-gizli")
            a.set("ai_api_anahtarlari", {"openai": "sk-1", "gemini": "AIza-2", "bos": ""})
            with open(self.yol, encoding="utf-8") as f:
                ham = f.read()
            for gizli in ("sk-cok-gizli", "sk-1", "AIza-2"):
                self.assertNotIn(gizli, ham)
            disk = json.loads(ham)
            self.assertTrue(disk["ai_api_key"].startswith("dpapi:"))
            self.assertTrue(disk["ai_api_anahtarlari"]["openai"].startswith("dpapi:"))
            self.assertEqual(disk["ai_api_anahtarlari"]["bos"], "")
            # Bellekte açık hâli; yeniden açınca çözülür.
            self.assertEqual(a.get("ai_api_key"), "sk-cok-gizli")
            b = AyarlarYoneticisi()
            self.assertEqual(b.get("ai_api_key"), "sk-cok-gizli")
            self.assertEqual(b.get("ai_api_anahtarlari")["gemini"], "AIza-2")
            # Tekrar kaydetmek çift şifreleme yapmaz.
            b.set("tema", "X")
            self.assertEqual(AyarlarYoneticisi().get("ai_api_key"), "sk-cok-gizli")

    def test_dpapi_yoksa_duz_kalir(self):
        a = AyarlarYoneticisi()
        a.set("ai_api_key", "sk-duz")
        self.assertEqual(self.disk()["ai_api_key"], "sk-duz")

    def test_cozulemeyen_anahtar_bos_sayilir(self):
        self.yaz(json.dumps({"ai_api_key": "dpapi:QUJD", "ai_api_anahtarlari": {"x": "dpapi:!!"},
                             "tema": "Açık"}))
        a = AyarlarYoneticisi()      # gizli_veri None döner (başka kullanıcı/bilgisayar)
        self.assertEqual(a.get("ai_api_key"), "")
        self.assertEqual(a.get("ai_api_anahtarlari"), {"x": ""})
        self.assertEqual(a.get("tema"), "Açık")


if __name__ == "__main__":
    unittest.main()
