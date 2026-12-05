"""TYD köprüsü (.tydk): sözleşme, denetim, Python'da çalışma ve kendiliğinden çıkarma."""
import importlib
import inspect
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
from turkod_ide.tyd.kopru_cikar import (dts_koprusu, kopru_komutu, python_koprusu,  # noqa: E402
                                        sozlukle_cevir)

RENKLER = """-- colorsys için köprü
köprü renk_dönüşümleri
python colorsys
komut kym_den_tdp_ye(k: sayı, y: sayı, m: sayı) -> liste = rgb_to_hsv
"""
ZAMAN = """köprü zaman_kitabı
python datetime
komut tarih_yap(yıl: sayı, ay: sayı, gün: sayı) -> Tarih = date
tür Tarih = date
    özellik yıl: sayı = year
    komut haftanın_günü() -> sayı = isoweekday
    komut değiştir(yıl?: sayı = year, ay?: sayı = month, gün?: sayı = day) -> Tarih = replace
"""


def _calistir(kod, klasor):
    py, hata = dil_bul("a.tyd").hazirla(kod, klasor, klasor)
    assert hata is None, hata
    yol = os.path.join(klasor, "_program.py")
    with open(yol, "w", encoding="utf-8") as f:
        f.write("import _tyd_calisma\n" + py)
    r = subprocess.run([sys.executable, "-X", "utf8", yol], cwd=klasor, capture_output=True,
                       encoding="utf-8", timeout=60)
    return r.stdout.splitlines(), r.stderr


class KlasorluTest(unittest.TestCase):
    def setUp(self):
        self.klasor = tempfile.mkdtemp(prefix="tyd_kopru_")
        for ad, metin in (("renkler.tydk", RENKLER), ("zaman.tydk", ZAMAN)):
            with open(os.path.join(self.klasor, ad), "w", encoding="utf-8") as f:
                f.write(metin)

    def tearDown(self):
        shutil.rmtree(self.klasor, ignore_errors=True)

    def teshisler(self, kod):
        _a, _b, t = _cozumle_denetle(kod, self.klasor)
        return [(x.satir, x.kod) for x in t]


class Cozumleme(unittest.TestCase):
    def test_kopru_dosyasi(self):
        k, h = kopru.coz(ZAMAN)
        self.assertEqual(h, [])
        self.assertEqual(k.ad, "zaman_kitabı")
        self.assertEqual(k.hedefler, {"python": "datetime"})
        d = k.turler["Tarih"].uyeler["değiştir"]
        self.assertEqual([(g.ad, g.yabanci, g.secimli) for g in d.girdiler],
                         [("yıl", "year", True), ("ay", "month", True), ("gün", "day", True)])
        self.assertEqual(d.imza()[:3], (0, 3, "Tarih"))

    def test_yildiz_ve_coklu(self):
        k, h = kopru.coz("köprü a\npython m\nkomut f(x: sayı, s...: sayı, *, y?: yazı, **) -> yok\n")
        self.assertEqual(h, [])
        f = k.uyeler["f"]
        self.assertEqual(f.imza()[:4], (1, None, "yok", None))
        self.assertTrue(f.girdiler[-1].yalniz_adli)

    def test_hatalar(self):
        _k, h = kopru.coz("köprü a\nkomut f(x?: sayı, y: sayı)\nkomut g() -> Bilinmez\nbozuk satır\n")
        metin = " ".join(m for _s, m in h)
        self.assertIn("Önce zorunlu girdiler", metin)
        self.assertIn('"Bilinmez" diye bir tür yok', metin)
        self.assertIn('"bozuk" ile başlayan satırı anlayamadım', metin)
        self.assertIn("hangi kitaplığa bağlandığı yazılmamış", metin)

    def test_yorum(self):
        k, h = kopru.coz("köprü a  -- ad\npython m # eski yorum\nkomut f() -> sayı -- not\n")
        self.assertEqual(h, [])
        self.assertEqual(k.hedefler["python"], "m")


class Denetim(KlasorluTest):
    def test_dogru_program(self):
        self.assertEqual(self.teshisler(
            'kullan "renkler.tydk" olarak renk\nkullan "zaman.tydk"\n'
            "h = renk.kym_den_tdp_ye(1, 0, 0)\nyazdır h.öğe(1)\n"
            "t = zaman_kitabı.tarih_yap(2026, 12, 5)\nyazdır t.yıl + 1, t.değiştir(gün: 25).yıl\n"), [])

    def test_yanlislar(self):
        kod = ('kullan "renkler.tydk" olarak renk\nkullan "zaman.tydk"\n'
               "renk.kym_den_tdp_ye(1, 0)\n"            # 3: girdi sayısı
               "renk.kym_den_tdpye(1, 0, 0)\n"          # 4: yanlış ad
               "renk.rgb_to_hsv(1, 0, 0)\n"             # 5: İngilizce ad: Türkçesi önerilir
               'renk.kym_den_tdp_ye("a", 0, 0)\n'       # 6: girdi türü
               "t = zaman_kitabı.tarih_yap(2026, 12, 5)\n"
               "t.değiştir(saat: 3)\n"                  # 8: adlı girdi
               't.yıl = "bin"\n'                        # 9: özellik türü
               "t.haftanın_günü = 3\n"                  # 10: komuta değer
               "yazdır t.yil\n"                         # 11: türün üyesi
               "yazdır t.yıl - \"a\"\n")                # 12: dönüş türü bilinir
        self.assertEqual(self.teshisler(kod), [
            (3, "TYD0303"), (4, "TYD0604"), (5, "TYD0904"), (6, "TYD0602"), (8, "TYD0308"),
            (9, "TYD0314"), (10, "TYD0603"), (11, "TYD0306"), (12, "TYD0301")])

    def test_bozuk_kopru_dosyasi(self):
        with open(os.path.join(self.klasor, "bozuk.tydk"), "w", encoding="utf-8") as f:
            f.write("köprü b\nkomut f(\n")
        t = self.teshisler('kullan "bozuk.tydk"\n')
        self.assertIn((1, "TYD0601"), t)

    def test_python_kapisi_yerlesik_kopru(self):
        kod = ('kullan python "math" olarak m\n'
               "yazdır m.karekök(16), m.sqrt(4)\n"   # İngilizce: bilgi
               "m.karekok(1)\n"                       # yazım yanlışı: hata ve öneri
               'm.karekök("a")\n'                     # tür
               "yazdır m.yeni_bir_ad\n")              # köprüde yok: denetlenmeden geçer (bilgi)
        self.assertEqual(self.teshisler(kod), [(2, "TYD0904"), (3, "TYD0604"), (4, "TYD0602"),
                                               (5, "TYD0905")])
        # Köprüsü olmayan modül eskisi gibi denetlenmez.
        self.assertEqual(self.teshisler('kullan python "fractions"\n'), [(1, "TYD0903")])


class Calisma(KlasorluTest):
    def test_python_da_calisir(self):
        cikti, hata = _calistir(
            'kullan "renkler.tydk" olarak renk\nkullan "zaman.tydk"\n'
            "h = renk.kym_den_tdp_ye(1, 0, 0)\nyazdır h, h.öğe(2)\n"
            "t = zaman_kitabı.tarih_yap(2026, 12, 5)\nyazdır t, t.yıl, t.haftanın_günü()\n"
            "u = t.değiştir(gün: 25)\nyazdır u\nt.yıl = 2027\n", self.klasor)
        self.assertEqual(cikti, ["liste(0, 1, 1) 1", "2026-12-05 2026 6", "2026-12-25"], hata)

    def test_yerlesik_kopruler(self):
        cikti, hata = _calistir(
            'kullan python "math" olarak m\nkullan python "random"\n'
            'kullan python "statistics" olarak ist\nkullan python "colorsys" olarak renk\n'
            "yazdır m.karekök(16), m.sqrt(9), m.faktöriyel(5), m.yakın_mı(0.1 + 0.2, 0.3)\n"
            "random.tohum(1)\nx = random.tamsayı(en_az: 1, en_çok: 6)\nyazdır x >= 1 ve x <= 6\n"
            "yazdır ist.ortalama(liste(4, 8, 15, 16, 23, 42))\n"
            "r = ist.doğrusal_regresyon(liste(1, 2, 3), liste(2, 4, 6))\nyazdır r.eğim\n"
            "yazdır renk.kym_den_tdp_ye(kırmızı: 0, yeşil: 1, mavi: 0)\n", self.klasor)
        self.assertEqual(cikti, ["4 3 120 doğru", "doğru", "18", "2", "liste(0.333333333333, 1, 1)"],
                         hata)

    def test_npm_paketi_kurulu_degilse(self):
        with open(os.path.join(self.klasor, "js.tydk"), "w", encoding="utf-8") as f:
            f.write("köprü js_kitabı\njavascript paket\nkomut f() -> sayı\n")
        _c, hata = _calistir('kullan "js.tydk"\nyazdır js_kitabı.f()\n', self.klasor)
        # npm köprüsü Python'da Node.js ile çalışır: paket ya da Node.js yoksa ne yapılacağı söylenir
        self.assertTrue("npm install paket" in hata or "Node.js" in hata, hata)


class YerlesikKopruler(unittest.TestCase):
    def test_her_ad_kitaplikta_var(self):
        """TürKod'la gelen köprülerdeki her yabancı ad ve adlı girdi Python'da gerçekten var."""
        for dosya in sorted(os.listdir(kopru.KOPRU_KLASORU)):
            k, h = kopru.dosyadan(os.path.join(kopru.KOPRU_KLASORU, dosya))
            self.assertEqual(h, [], dosya)
            modul = importlib.import_module(k.hedefler["python"])
            kaynaklar = [(modul, k.uyeler)] + [(getattr(modul, t.yabanci), t.uyeler)
                                               for t in k.turler.values()]
            for nesne, uyeler in kaynaklar:
                for u in uyeler.values():
                    with self.subTest(dosya=dosya, uye=u.ad):
                        hedef = nesne
                        for parca in u.yabanci.split("."):
                            hedef = getattr(hedef, parca)
                        if u.cesit != "komut":
                            continue
                        try:
                            imza = inspect.signature(hedef)
                        except (TypeError, ValueError):
                            continue
                        if any(p.kind is p.VAR_KEYWORD for p in imza.parameters.values()):
                            continue
                        for g in u.girdiler:
                            if not g.coklu:
                                self.assertIn(g.yabanci, imza.parameters)


class Cikarma(unittest.TestCase):
    def test_sozluk(self):
        self.assertEqual(sozlukle_cevir("getUser"), "kullanıcı_al")
        self.assertEqual(sozlukle_cevir("convert_temperature"), "sıcaklık_dönüştür")
        self.assertEqual(sozlukle_cevir("isValid"), "geçerli_mi")
        self.assertEqual(sozlukle_cevir("hasKey"), "anahtar_var_mı")
        self.assertEqual(sozlukle_cevir("listCities"), "şehirler_listele")
        self.assertIsNone(sozlukle_cevir("getUserById"))       # edat: çevrilmez
        self.assertIsNone(sozlukle_cevir("frobnicate"))        # bilinmeyen sözcük
        # Edatlı kalıplar: -e / -den hâli; yumuşayabilen sözcük (kimlik → kimliğe) çevrilmez.
        self.assertEqual(sozlukle_cevir("toArray"), "diziye")
        self.assertEqual(sozlukle_cevir("toList"), "listeye")
        self.assertEqual(sozlukle_cevir("fromJson"), "jsondan")
        self.assertEqual(sozlukle_cevir("fromText"), "metinden")
        self.assertEqual(sozlukle_cevir("sortByName"), "ada_göre_sırala")
        self.assertEqual(sozlukle_cevir("filterByDate"), "tarihe_göre_süz")
        self.assertEqual(sozlukle_cevir("indexOf"), "sırasını_bul")
        # Tek sözcüklü komut fiil, değer ad olur.
        self.assertEqual(sozlukle_cevir("start"), "başlat")
        self.assertEqual(sozlukle_cevir("start", fiil_olabilir=False), "başlangıç")
        self.assertEqual(sozlukle_cevir("map"), "eşle")

    def test_dts_genis(self):
        """Generic, aşırı yükleme, statik üye, get/set, enum, tür takma adı, işlev türlü değer."""
        metin = """export type UserId = string;
export declare function first<T>(items: T[]): T | undefined;
export declare function parse<T extends string>(text: T): number;
export declare function format(value: number): string;
export declare function format(value: Date, pattern: string, locale?: string): string;
export declare const sortByName: <T extends { name: string }>(items: T[]) => T[];
export declare enum Color { Red, Green = 5 }
export declare enum Mode { Fast = "fast" }
export declare const enum Hidden { A }
export declare class User<T = any> {
  constructor(id: UserId);
  constructor(id: UserId, name: string);
  static create(name: string): User;
  static readonly count: number;
  get name(): string;
  set name(v: string);
  get(key: string): T;
  map<U>(fn: (value: T, index: number) => U, start: number = 0): Array<U>;
  isActive?(): boolean;
}
"""
        k, h = kopru.coz(dts_koprusu(metin, "ornek"))
        self.assertEqual(h, [])
        u = k.uyeler
        self.assertEqual(u["ilk"].tur, "herhangi")
        self.assertEqual(u["çözümle"].girdiler[0].tur, "yazı")            # T extends string
        b = u["biçimlendir"]                                                # iki imza tek komut
        self.assertEqual(b.yabanci, "format")
        self.assertEqual([(g.tur, g.secimli) for g in b.girdiler],
                         [("herhangi", False), ("yazı", True), ("yazı", True)])
        self.assertEqual((u["ada_göre_sırala"].cesit, u["ada_göre_sırala"].tur), ("komut", "liste"))
        self.assertEqual((u["renk_yeşil"].yabanci, u["renk_yeşil"].tur), ("Color.Green", "sayı"))
        self.assertEqual(u["kip_hızlı"].tur, "yazı")
        self.assertFalse(any("Hidden" in x.yabanci for x in u.values()))    # const enum: çalışırken yok
        self.assertEqual((u["kullanıcı_oluştur"].yabanci, u["kullanıcı_oluştur"].tur),
                         ("User.create", "Kullanıcı"))
        self.assertEqual(u["kullanıcı_sayı"].yabanci, "User.count")
        self.assertEqual([g.ad for g in u["Kullanıcı"].girdiler], ["kimlik", "ad"])
        self.assertTrue(u["Kullanıcı"].girdiler[1].secimli)
        t = k.turler["Kullanıcı"].uyeler
        self.assertEqual((t["ad"].cesit, t["ad"].tur), ("özellik", "yazı"))   # get/set
        self.assertEqual(t["al"].yabanci, "get")
        self.assertEqual([(g.ad, g.secimli) for g in t["eşle"].girdiler],
                         [("işlev", False), ("başlangıç", True)])
        self.assertEqual(t["eşle"].tur, "liste")
        self.assertEqual(t["etkin_mi"].tur, "mantık")

    def test_python(self):
        k, h = kopru.coz(python_koprusu("math"))
        self.assertEqual(h, [])
        self.assertEqual(k.ad, "matematik")
        self.assertEqual(k.uyeler["karekök"].yabanci, "sqrt")
        k, h = kopru.coz(python_koprusu("fractions"))
        self.assertEqual(h, [])
        self.assertTrue(k.turler)

    def test_dts(self):
        metin = """/** yorum */
export declare function getWeather(city: string, days?: number): Weather;
export function frobnicate(x: number): void;
export const version: string;
export interface Weather { city: string; temperature: number; getDays(): Day[]; }
export declare class Station {
  constructor(name: string);
  fetchData(url: string, timeout?: number): Promise<any>;
}
"""
        t = dts_koprusu(metin, "hava-durumu")
        k, h = kopru.coz(t)
        self.assertEqual(h, [])
        self.assertEqual(k.hedefler, {"javascript": "hava-durumu"})
        u = k.uyeler["hava_al"]
        self.assertEqual((u.yabanci, u.tur), ("getWeather", "Hava"))
        self.assertEqual([(g.ad, g.yabanci, g.tur, g.secimli) for g in u.girdiler],
                         [("şehir", "city", "yazı", False), ("günler", "days", "sayı", True)])
        self.assertIn("frobnicate", k.uyeler)
        self.assertIn("-- Türkçesi yok", t)
        self.assertEqual(k.turler["Hava"].uyeler["sıcaklık"].tur, "sayı")
        self.assertIn("veri_getir", k.turler["İstasyon"].uyeler)   # Türkçe büyük İ

    def test_komut(self):
        klasor = tempfile.mkdtemp(prefix="tyd_kopru_")
        try:
            cikti = os.path.join(klasor, "m.tydk")
            satirlar = []
            self.assertEqual(kopru_komutu(["python", "colorsys", "--çıktı", cikti], satirlar.append), 0)
            self.assertTrue(os.path.isfile(cikti))
            self.assertIn("[KÖPRÜ]", satirlar[0])
            satirlar = []
            self.assertEqual(kopru_komutu(["python", "yok_boyle_modul_x"], satirlar.append), 1)
            self.assertIn("pip yükle", satirlar[0])
        finally:
            shutil.rmtree(klasor, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
