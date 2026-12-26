"""Köprüden gelen ve köprüye verilen değerler: JavaScript nesneleri okunur yazılır, Godot konumu
liste(x, y) ile verilir, uymayan değer Türkçe söylenir; yapay zekâ İngilizce uyarı dökmez."""
import contextlib
import importlib.util
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

from turkod_ide import calistirici, platform_katmani  # noqa: E402
from turkod_ide.diller import dil_bul  # noqa: E402


class Ortak(unittest.TestCase):
    def setUp(self):
        self.dizin = tempfile.mkdtemp(prefix="tyd_kopru_")
        self.addCleanup(shutil.rmtree, self.dizin, True)

    def yaz(self, ad, metin):
        yol = os.path.join(self.dizin, *ad.split("/"))
        os.makedirs(os.path.dirname(yol), exist_ok=True)
        with open(yol, "w", encoding="utf-8") as f:
            f.write(metin)
        return yol

    def calistir(self, kod):
        with contextlib.redirect_stdout(io.StringIO()):
            h = calistirici.Hazirlik(self.yaz("ana.tyd", kod))
            self.assertTrue(h.hazirla(), h.hatalar)
        self.addCleanup(h.temizle)
        r = subprocess.run(h.komut, cwd=h.cwd, capture_output=True, encoding="utf-8", timeout=90,
                           env=calistirici._ortam(), **platform_katmani.gizli_surec_ayarlari())
        return r.stdout.splitlines(), r.stderr


@unittest.skipUnless(shutil.which("node"), "Node.js yok")
class JavaScript(Ortak):
    def test_nesne_ve_liste_okunur_yazilir(self):
        self.yaz("node_modules/veri/package.json", '{"name": "veri", "main": "index.js"}')
        self.yaz("node_modules/veri/index.js",
                 'module.exports = {bilgi: () => ({ad: "x", sayilar: [1, 0.1 + 0.2], ic: {var: true, yok: null}})};\n')
        self.yaz("veri.tydk", "köprü veri\njavascript veri\nkomut bilgi() -> herhangi = bilgi\n")
        cikti, _ = self.calistir('kullan "veri.tydk" olarak v\nb = v.bilgi()\nyazdır b\nyazdır b.sayilar\nyazdır b.ad\n')
        self.assertEqual(cikti, ['kayıt(ad: "x", sayilar: liste(1, 0.3), ic: kayıt(var: doğru, yok: yok))',
                                 "liste(1, 0.3)", "x"])

    def test_nesnenin_icindeki_deger_kullanilir(self):
        self.yaz("node_modules/stok/package.json", '{"name": "stok", "main": "index.js"}')
        self.yaz("node_modules/stok/index.js",
                 'module.exports = {hepsi: () => [{ad: "kalem", adet: 3, etiket: ["a", "b"], ic: {renk: "mavi", n: 2},\n'
                 '  iki() { return this.adet * 2; }}]};\n')
        self.yaz("stok.tydk", "köprü stok\njavascript stok\nkomut hepsi() -> liste = hepsi\n")
        cikti, hata = self.calistir(
            'kullan "stok.tydk" olarak s\nk = s.hepsi().öğe(1)\nyazdır k.adet + 4, k.ic.n * 5, k.iki()\n'
            "yazdır uzunluk(k.etiket)\nk.etiket içindeki her e için:\n    yazdır e\n"
            "k.adet = 10\nyazdır k.iki(), k.ic.renk, k.adet > 9\nyazdır k + 1\n")
        self.assertEqual(cikti[:5], ["7 10 6", "2", "a", "b", "20 mavi doğru"], hata)
        self.assertNotIn("_JSNesne", "\n".join(cikti) + hata)

    def test_npm_paketinde_de(self):
        kitaplik = os.path.join(KOK, "turkod_ide", "tyd", "kitaplik", "tyd_calisma.js")
        shutil.copyfile(kitaplik, os.path.join(self.dizin, "tyd_calisma.mjs"))
        self.yaz("d.mjs", 'import { yaziya } from "./tyd_calisma.mjs";\n'
                          'console.log(yaziya({ ad: "x", l: [1, { a: true }] }), yaziya(new Date(0) instanceof Date));\n')
        r = subprocess.run([shutil.which("node"), "d.mjs"], cwd=self.dizin, capture_output=True, encoding="utf-8",
                           timeout=60, **platform_katmani.gizli_surec_ayarlari())
        self.assertEqual(r.stdout.strip(), 'kayıt(ad: "x", l: liste(1, kayıt(a: doğru))) doğru', r.stderr)


@unittest.skipUnless(platform_katmani.godot_bul(), "Godot 4 bulunamadı")
class Godot(Ortak):
    def oyunu_calistir(self, kod):
        hedef = os.path.join(self.dizin, "calisma")
        os.makedirs(hedef)
        _py, hata = dil_bul("a.tyd").hazirla(kod, self.dizin, hedef)
        self.assertIsNone(hata)
        r = subprocess.run([platform_katmani.godot_bul(), "--headless", "--path", os.path.join(hedef, "oyun")],
                           capture_output=True, encoding="utf-8", timeout=120,
                           **platform_katmani.gizli_surec_ayarlari())
        return [s for s in r.stdout.splitlines() if s and not s.startswith("Godot Engine")], r.stdout + r.stderr

    def test_renk(self):
        self.yaz("c.tydk", "köprü c\ngodot Line2D\ndeğer renk: herhangi = default_color\n")
        dene = "dene:\n    c.renk = %s\nolmazsa:\n    yazdır hata\n"
        satirlar, hepsi = self.oyunu_calistir(
            'kullan oyun\nkullan "c.tydk" olarak c\n'
            + "".join(f"c.renk = {r}\nyazdır c.renk\n" for r in ('"kırmızı"', "liste(1, 0, 0)", '"blue"', '"#00FF00"'))
            + dene % '"olmayan"' + dene % "liste(255, 0, 0)" + "yazdır c.renk\n"
            "komut her_kare(süre):\n    oyun.bitir()\n")
        self.assertEqual(satirlar[-7:], [
            "#E53935", "#FF0000", "#0000FF", "#00FF00",
            '"default_color" değeri renk olmalı ("kırmızı" ya da "#E53935" gibi); "olmayan" verildi.',
            '"default_color" değeri renk olmalı ("kırmızı" ya da "#E53935" gibi); liste(255, 0, 0) verildi.',
            "#00FF00"], hepsi)

    def test_nokta_listesi_ve_bos_nesne(self):
        self.yaz("çizgi.tydk", "köprü çizgi\ngodot Line2D\ndeğer noktalar: herhangi = points\n"
                               "değer doku: herhangi = texture\n")
        self.yaz("örgü.tydk", "köprü örgü\ngodot ConvexPolygonShape3D\ndeğer noktalar: herhangi = points\n")
        satirlar, hepsi = self.oyunu_calistir(
            'kullan oyun\nkullan "çizgi.tydk" olarak c\nkullan "örgü.tydk" olarak ö\n'
            "c.noktalar = liste(liste(1, 2), liste(3, 4.5))\nyazdır c.noktalar\n"
            "ö.noktalar = liste(liste(1, 2, 3))\nyazdır ö.noktalar\n"
            "c.doku = yok\nyazdır c.doku\n"
            "dene:\n    c.noktalar = liste(liste(1, 2), 3)\nolmazsa:\n    yazdır hata\n"
            "yazdır c.noktalar\nc.noktalar = liste()\nyazdır c.noktalar\n"
            "komut her_kare(süre):\n    oyun.bitir()\n")
        self.assertEqual(satirlar[-6:], [
            "liste(liste(1, 2), liste(3, 4.5))", "liste(liste(1, 2, 3))", "yok",
            '"points" değeri liste(liste(x, y), ...) olmalı; liste(liste(1, 2), 3) verildi.',
            "liste(liste(1, 2), liste(3, 4.5))", "liste()"], hepsi)

    def test_konum_listeyle_verilir_ve_alinir(self):
        self.yaz("ışık.tydk", "köprü ışık\ngodot PointLight2D\nkomut konum_ver(v: herhangi) = set_position\n"
                              "komut konum_al() -> herhangi = get_position\n"
                              "komut parlaklık_ver(n: sayı) = set_energy\n"
                              "değer parlaklık: sayı = energy\ndeğer yer: herhangi = position\n")
        kod = ('kullan oyun\nkullan "ışık.tydk" olarak ışık\nışık.konum_ver(liste(5, 6.5))\nyazdır ışık.konum_al()\n'
               "ışık.parlaklık = 3\nyazdır ışık.parlaklık\nışık.yer = liste(1, 2)\nyazdır ışık.yer\n"
               'dene:\n    ışık.konum_ver(7)\nolmazsa:\n    yazdır hata\n'
               'dene:\n    ışık.konum_ver(liste(1, "a"))\nolmazsa:\n    yazdır "olmadı"\nyazdır ışık.konum_al()\n'
               "komut her_kare(süre):\n    oyun.bitir()\n")
        hedef = os.path.join(self.dizin, "calisma")
        os.makedirs(hedef)
        _py, hata = dil_bul("a.tyd").hazirla(kod, self.dizin, hedef)
        self.assertIsNone(hata)
        r = subprocess.run([platform_katmani.godot_bul(), "--headless", "--path", os.path.join(hedef, "oyun")],
                           capture_output=True, encoding="utf-8", timeout=120)
        satirlar = [s for s in r.stdout.splitlines() if s and not s.startswith("Godot Engine")]
        self.assertEqual(satirlar[-6:], ["liste(5, 6.5)", "3", "liste(1, 2)",
                                         "set_position komutunun 1. girdisi liste(x, y) olmalı; 7 verildi.",
                                         "olmadı", "liste(1, 2)"], r.stdout + r.stderr)


@unittest.skipUnless(importlib.util.find_spec("sklearn"), "scikit-learn yok")
class YapayZeka(Ortak):
    def test_ingilizce_uyari_dokulmez(self):
        cikti, hata = self.calistir(
            'kullan yapay_zekâ olarak yz\nt = yz.örnek_veri("çiçekler")\n'
            'm = yz.sınıflandırıcı(yöntem: "sinir_ağı", rastgele_tohum: 1)\nm.öğren(t, hedef: "tür")\nyazdır "tamam"\n')
        self.assertEqual(cikti, ["tamam"])
        self.assertNotIn("Warning", hata)


if __name__ == "__main__":
    unittest.main()
