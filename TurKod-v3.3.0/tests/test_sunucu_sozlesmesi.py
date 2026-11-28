"""Sunucu sözleşmesi: her komut, bozuk / eksik / yanlış türde parametreyle
çağrıldığında da yanıt vermeli; hata iletisi kullanıcıya gösterilebilecek
Türkçe bir metin olmalı (Python'un iç İngilizce iletisi değil).

Ağ kapalıdır (socket.connect taklit edilir); ağa çıkan, ses / mikrofon,
güncelleme, sistem ayarı ve AI komutları dolaşmaya katılmaz. Dosya yazan
komutlar geçici bir çalışma klasöründe çalışır.

Çalıştırma (proje kökünde):
    python -m unittest tests.test_sunucu_sozlesmesi
"""
import asyncio
import contextlib
import io
import json
import os
import re
import shutil
import socket
import sys
import tempfile
import unittest
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

# Kullanıcının gerçek ayar / veri klasörüne dokunulmasın (içe aktarmadan önce).
_SANAL_EV = tempfile.mkdtemp(prefix="turkod_sozlesme_ev_")
import atexit  # noqa: E402
atexit.register(shutil.rmtree, _SANAL_EV, True)
for _degisken in ("USERPROFILE", "HOME", "LOCALAPPDATA", "APPDATA",
                  "XDG_DATA_HOME", "XDG_CONFIG_HOME"):
    os.environ[_degisken] = _SANAL_EV

with contextlib.redirect_stdout(io.StringIO()):
    from turkod_ide import server  # noqa: E402


class _SahteWS:
    def __init__(self):
        self.gonderilen = []

    async def send_json(self, veri):
        self.gonderilen.append(veri)


_ASIL_CONNECT = socket.socket.connect
_ASIL_CREATE = socket.create_connection
_YEREL = ("127.0.0.1", "::1", "localhost")


def _adres_yerel_mi(adres):
    return isinstance(adres, tuple) and adres and str(adres[0]) in _YEREL


def _connect_yerel(sock, adres):
    # asyncio'nun kendi iç soket çifti (Windows) yerel adrese bağlanır.
    if not _adres_yerel_mi(adres):
        raise OSError("Testte ağ kapalı.")
    return _ASIL_CONNECT(sock, adres)


def _create_yerel(adres, *a, **k):
    if not _adres_yerel_mi(adres):
        raise OSError("Testte ağ kapalı.")
    return _ASIL_CREATE(adres, *a, **k)


# Dolaşmaya katılmayan komutlar ve nedenleri.
_HARIC = set(server._UZUN_KOMUTLAR) | {
    # Sistem ayarı değiştirir (PATH, dosya ilişkilendirme).
    "sistem_entegrasyonu_ayarla",
    # Güncelleme: indirilen dosyayı uygular / doğrular.
    "guncelleme_uygula", "guncelleme_kurulum_dogrula", "guncelleme_indir_durum",
    # Gerçek terminal penceresi açar.
    "kabuk_penceresi",
    # Ses / mikrofon.
    "kodi_dinle", "kodi_seslendir", "kodi_sus", "kodi_dinlemeyi_durdur",
    # Yerel model indirme kayıtları.
    "yerel_ai_indirme_iptal", "yerel_ai_indirme_temizle", "yerel_ai_indirme_durumu",
    # Dosyayı siler / çöp kutusuna taşır (ayrı testlerde sınanıyor).
    "oge_sil",
}

# Parametre adı bulunamayan (lambda / yardımcı) komutların parametreleri.
_PARAMETRE_DESENI = re.compile(r'params(?:\.get\(|\[)\s*"(\w+)"')

_UZUN_METIN = ("eğer şeker > 3:\n    yazdır('çğıöşü 😀')\n" * 200)[:5000]

# Küçük negatif olmayan tamsayılar ve bool bilerek yok: open(1) gibi bir
# çağrı sunucunun kendi dosya tanıtıcısını kullanır (ayrı testte).
_BOZUK_DEGERLER = (
    ("None", None),
    ("türkçe-emoji", "ğüşİıöç 😀 ü"),
    ("uzun-metin", _UZUN_METIN),
    ("liste", [1, "a", None]),
    ("sözlük", {"x": [1]}),
    ("ondalık", 3.5),
    ("negatif", -7),
    ("dev-sayı", 10 ** 30),
)

# Python'un kullanıcıya gösterilmemesi gereken iç (İngilizce) hata iletileri.
_ING_IC_HATA = re.compile(
    r"object has no attribute|unhashable type|path should be|expected string|"
    r"object is not|must be str|fd is greater|not supported between|"
    r"can only concatenate|argument must be|invalid literal|NoneType|"
    r"object cannot be interpreted|takes \d+ positional|got an unexpected")


def _parametreler(islev):
    import inspect
    try:
        kaynak = inspect.getsource(islev)
    except (OSError, TypeError):
        return []
    return sorted(set(_PARAMETRE_DESENI.findall(kaynak)))


class SunucuSozlesmesiTestleri(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Göreli yollu dosya yazan komutlar (dosya_kaydet "ğüş...") proje
        # klasörüne değil buraya yazsın.
        cls._eski_cwd = os.getcwd()
        cls.klasor = tempfile.mkdtemp(prefix="turkod_sozlesme_")
        os.chdir(cls.klasor)
        cls._yamalar = [mock.patch.object(socket.socket, "connect", _connect_yerel),
                        mock.patch.object(socket, "create_connection", _create_yerel)]
        for y in cls._yamalar:
            y.start()

    @classmethod
    def tearDownClass(cls):
        for y in cls._yamalar:
            y.stop()
        os.chdir(cls._eski_cwd)
        shutil.rmtree(cls.klasor, ignore_errors=True)

    def setUp(self):
        self._sayac = 0

    def _gonder(self, mesaj, ham=None):
        ws = _SahteWS()
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            asyncio.run(asyncio.wait_for(
                server._handle_message(ws, ham if ham is not None else json.dumps(mesaj)),
                timeout=60))
        return [m for m in ws.gonderilen if "event" not in m]

    def _cagir(self, komut, params):
        self._sayac += 1
        kimlik = f"t{self._sayac}"
        yanitlar = self._gonder({"id": kimlik, "command": komut, "params": params})
        return kimlik, yanitlar

    @staticmethod
    def _hata_metni(yanit):
        if "error" in yanit:
            return str(yanit["error"])
        sonuc = yanit.get("result")
        if isinstance(sonuc, dict):
            return str(sonuc.get("hata") or sonuc.get("error") or "")
        return ""

    def _denemeler(self):
        """(komut, açıklama, params) üçlüleri: her komut eksik parametreyle
        ve her bozuk değerle (bütün parametrelerine aynı değer verilerek)."""
        for komut, islev in sorted(server.SYNC_COMMANDS.items()):
            if komut in _HARIC:
                continue
            adlar = _parametreler(islev)
            yield komut, "parametresiz", {}
            if not adlar:
                continue
            for aciklama, deger in _BOZUK_DEGERLER:
                yield komut, aciklama, {ad: deger for ad in adlar}

    def test_her_komut_tek_ve_dogru_bicimli_yanit_verir(self):
        sorunlar = []
        for komut, aciklama, params in self._denemeler():
            kimlik, yanitlar = self._cagir(komut, params)
            if len(yanitlar) != 1:
                sorunlar.append(f"{komut} [{aciklama}]: {len(yanitlar)} yanıt")
                continue
            y = yanitlar[0]
            if y.get("id") != kimlik or not isinstance(y.get("ok"), bool):
                sorunlar.append(f"{komut} [{aciklama}]: bozuk yanıt {str(y)[:120]}")
            elif not y["ok"] and not self._hata_metni(y).strip():
                sorunlar.append(f"{komut} [{aciklama}]: başarısız ama hata metni yok")
        self.assertEqual(sorunlar, [], "\n" + "\n".join(sorunlar))

    def test_yanlis_turde_parametrede_hata_turkce(self):
        """Arayüz beklenmedik türde değer gönderirse (ör. metin yerine liste)
        kullanıcı "'list' object has no attribute 'strip'" görmemeli."""
        sorunlar = {}
        for komut, aciklama, params in self._denemeler():
            _kimlik, yanitlar = self._cagir(komut, params)
            for y in yanitlar:
                metin = self._hata_metni(y)
                if _ING_IC_HATA.search(metin):
                    sorunlar.setdefault(komut, f"[{aciklama}] {metin[:90]}")
        satirlar = [f"{k}: {v}" for k, v in sorted(sorunlar.items())]
        self.assertEqual(satirlar, [], "\n" + "\n".join(satirlar))

    def test_komut_alani_metin_degilse_turkce_hata(self):
        for komut in (["ping"], {"a": 1}, 5):
            yanitlar = self._gonder({"id": "k", "command": komut})
            self.assertEqual(len(yanitlar), 1, komut)
            y = yanitlar[0]
            self.assertEqual(y["id"], "k")
            self.assertFalse(y["ok"])
            self.assertNotRegex(y.get("error", ""), _ING_IC_HATA, komut)

    def test_params_nesne_degilse_bos_sayilir(self):
        for params in ([1, 2], "metin", 5, None):
            y = self._gonder({"id": 1, "command": "ping", "params": params})
            self.assertEqual(len(y), 1)
            self.assertTrue(y[0]["ok"], params)
            self.assertTrue(y[0]["result"]["pong"])

    def test_bozuk_json_ve_nesne_olmayan_mesaj(self):
        for ham in ("{bozuk", "[]", "5", '"metin"', "null"):
            y = self._gonder(None, ham=ham)
            self.assertEqual(len(y), 1, ham)
            self.assertFalse(y[0]["ok"])
            self.assertIn(y[0]["error"], ("Geçersiz JSON.", "Geçersiz mesaj."))

    def test_bilinmeyen_komut_turkce(self):
        y = self._gonder({"id": "x", "command": "böyle_komut_yok_😀"})
        self.assertEqual(y, [{"id": "x", "ok": False,
                              "error": "Bilinmeyen komut: böyle_komut_yok_😀"}])

    def test_eksik_zorunlu_parametre_turkce(self):
        for komut in ("ayar_get", "ayar_set", "dosya_oku"):
            y = self._gonder({"id": 1, "command": komut, "params": {}})
            self.assertEqual(len(y), 1)
            self.assertFalse(y[0]["ok"])
            self.assertTrue(y[0]["error"].startswith("Eksik parametre"), y[0])

    def test_asenkron_komutlar_yanlis_turde_kodda_turkce_hata(self):
        """calistir / duzelt / debug_baslat / terminal_komut: kod (komut) metin
        değilse yakalanmamış AttributeError'ın İngilizce iletisi dönüyordu."""
        denemeler = [("calistir", "kod"), ("duzelt", "kod"),
                     ("debug_baslat", "kod"), ("terminal_komut", "komut")]
        sorunlar = []
        for komut, ad in denemeler:
            for deger in ([1, 2], {"a": 1}, 3.5):
                _k, yanitlar = self._cagir(komut, {ad: deger})
                if len(yanitlar) != 1:
                    sorunlar.append(f"{komut} {deger!r}: {len(yanitlar)} yanıt")
                    continue
                y = yanitlar[0]
                if y["ok"]:
                    sorunlar.append(f"{komut} {deger!r}: başarılı sayıldı")
                elif _ING_IC_HATA.search(self._hata_metni(y)):
                    sorunlar.append(f"{komut} {deger!r}: {self._hata_metni(y)[:80]}")
        self.assertEqual(sorunlar, [], "\n" + "\n".join(sorunlar))


class DosyaTanitici(unittest.TestCase):
    """dosya_oku'ya yol yerine sayı gelirse open() onu bir dosya tanıtıcısı
    sayar: sunucunun kendi açık dosyası (ör. 1 = stdout) okunur ve KAPATILIR.
    0 (stdin) verilirse iş parçacığı sonsuza dek okumada bekler."""

    def test_sayi_yol_dosya_tanitici_olarak_acilmaz(self):
        okuma, yazma = os.pipe()
        try:
            os.write(yazma, b"gizli veri")
            os.close(yazma)
            yazma = None
            sonuc = server.core.dosya_oku(okuma)
            hala_acik = True
            try:
                os.fstat(okuma)
            except OSError:
                hala_acik = False
            self.assertFalse(sonuc.get("ok"), sonuc)
            self.assertTrue(hala_acik, "dosya_oku, sunucunun açık dosya tanıtıcısını kapattı")
        finally:
            for fd in (okuma, yazma):
                if fd is not None:
                    try:
                        os.close(fd)
                    except OSError:
                        pass


if __name__ == "__main__":
    unittest.main()
