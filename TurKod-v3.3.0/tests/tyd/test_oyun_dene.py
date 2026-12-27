"""TYD oyunlarında (Godot hedefi) dene / olmazsa ve hata_ver.

GDScript'te istisna yoktur: dene içinde oluşan hata tyd.gd'de "bekleyen hata" olarak saklanır,
üretilen main.gd her deyimden sonra buna bakar. Bu ek denetimler yalnızca dene kullanan
programlarda üretilir; kullanmayanların GDScript'i değişmez. Godot varsa programlar başsız
(headless) çalıştırılır ve çıktı Python'la karşılaştırılır."""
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
from turkod_ide.tyd.cozumleyici import cozumle  # noqa: E402
from turkod_ide.tyd.denetci import denetle  # noqa: E402
from turkod_ide.tyd.gdscript_uretici import gdscripte  # noqa: E402
from tests.tyd.test_ara_temsil import python_ciktisi  # noqa: E402
from tests.tyd.test_dil_veri_hata import BEKLENEN, ORNEK  # noqa: E402
from tests.tyd.test_oyun import BOLUMLU, OYUN, UC_BOYUT  # noqa: E402

# Dene'nin bütün yolları: yardımcıların yakaladığı yanlışlar, hata_ver, komut içinden (iç içe)
# yükselen hata, döngü içinde hata, iç içe dene, olmazsa içinde yeniden hata_ver, ver / dur /
# sonraki ile dene'den çıkış ve hatalı atamanın değeri değiştirmemesi.
DENE = '''sayılar = liste(1, 2, 3)
x = 5
dene:
    x = 10 / 0
    yazdır "olmamalı"
olmazsa:
    yazdır "1:", hata, x
dene:
    yazdır sayılar.öğe(7)
olmazsa:
    yazdır "2:", hata
dene:
    yazdır sayıya("elma")
olmazsa:
    yazdır "3:", hata
komut iç(n):
    eğer n > 2:
        hata_ver("çok büyük: {n}")
    ver n * 10
komut dış(n):
    t = 0
    aralık(1, n) içindeki her i için:
        t = t + iç(i)
        yazdır "ara", t
    ver t
dene:
    yazdır dış(2)
    yazdır dış(5)
    yazdır "olmamalı"
olmazsa:
    yazdır "4:", hata
dene:
    dene:
        hata_ver("içteki")
    olmazsa:
        yazdır "5a:", hata
        hata_ver("yeniden: {hata}")
    yazdır "olmamalı"
olmazsa:
    yazdır "5b:", hata
komut ilk_bölünmeyen(l):
    l içindeki her s için:
        dene:
            eğer s = 3:
                ver s
            yazdır 6 / s
        olmazsa:
            yazdır "6:", hata
    ver yok
yazdır ilk_bölünmeyen(liste(2, 0, 3, 4))
toplam = 0
aralık(1, 5) içindeki her i için:
    dene:
        eğer i = 2:
            sonraki
        eğer i = 4:
            dur
        toplam = toplam + 100 / (i - 3)
    olmazsa:
        yazdır "7:", hata
yazdır "toplam", toplam
d = sözlük("a": 1)
dene:
    eğer d.al("b") > 0:
        yazdır "olmamalı"
    değilse:
        yazdır "olmamalı"
olmazsa:
    yazdır "8:", hata
dene:
    yazdır "boş"
olmazsa:
    yazdır "olmamalı"
dene:
    liste(5, 0, 2) içindeki her s için:
        i = 0
        i < 3 iken:
            i = i + 1
            yazdır 10 / s, i
    yazdır "olmamalı"
olmazsa:
    yazdır "9:", hata
yazdır "son", x
'''

# dene dışındaki hata bugünkü gibi oyunu durdurur.
DISARIDA = '''dene:
    hata_ver("yakalandı")
olmazsa:
    yazdır hata
yazdır "önce"
hata_ver("yakalanmadı")
yazdır "sonra"
'''


def _uret(kod, hizli=False):
    agac, t = cozumle(kod)
    b, t2 = denetle(agac)
    hatalar = [x.ileti for x in t + t2 if x.onem == "hata"]
    assert not hatalar, hatalar
    return gdscripte(agac, b, "", hizli=hizli)


class OyundaDeneUretimi(unittest.TestCase):
    def test_denetci_izin_verir(self):
        agac, t = cozumle("kullan oyun\n" + DENE)
        _b, t2 = denetle(agac)
        self.assertEqual([x.ileti for x in t + t2 if x.onem == "hata"], [])

    def test_dene_kullanmayan_oyun_degismez(self):
        """dene yoksa hiçbir ek denetim üretilmez (oyunun GDScript'i önceki gibi)."""
        for kod in (OYUN, BOLUMLU, UC_BOYUT,
                    "kullan oyun\nkomut f(a):\n    ver 1 / a\nyazdır f(0)\nhata_ver(\"x\")\n"):
            gd = _uret(kod)
            for parca in ("bekleyen", "dene_derinligi", "hata_al"):
                self.assertNotIn(parca, gd)
            gd = _uret(kod, hizli=True)
            for parca in ("T.bekleyen", "dene_derinligi", "hata_al"):
                self.assertNotIn(parca, gd)

    def test_dene_uretimi(self):
        gd = _uret("kullan oyun\n" + DENE)
        self.assertIn("T.dene_derinligi = _dd", gd)
        self.assertIn("= T.hata_al()", gd)
        self.assertIn("\tif T.bekleyen != null: return null", gd)    # komut girişi ve deyimler
        self.assertIn("if T.bekleyen != null: break", gd)            # dene içindeki döngü
        self.assertIn("if T.bekleyen == null:", gd)
        self.assertIn("elif T.bekleyen == null:", gd)                # koşulda hata: değilse yok

    def test_dene_uretimi_hizli(self):
        """Hızlı yolda bekleyen hata main.gd'nin _dur değişkeninden görülür; aynı yerlerde bakılır."""
        gd = _uret("kullan oyun\n" + DENE, hizli=True)
        for parca in ("T.dene_derinligi = _dd", "= T.hata_al()", "\tif _dur: return 0", "if _dur: break",
                      "if not _dur:", "elif not _dur:"):
            self.assertIn(parca, gd)

    def test_python_ciktisi(self):
        """Beklenen çıktı Python hedefinde (dene'nin asıl anlamı) böyle."""
        cikti = python_ciktisi(DENE).splitlines()
        self.assertEqual(cikti[:3], ["1: Sıfıra bölünemez. 5", cikti[1], cikti[2]])
        self.assertIn("4: çok büyük: 3", cikti)
        self.assertIn("5b: yeniden: içteki", cikti)


def _godot_calistir(test, kod):
    godot = platform_katmani.godot_bul()
    hedef = tempfile.mkdtemp(prefix="tyd_godot_dene_")
    try:
        _py, hata = dil_bul("a.tyd").hazirla(kod, hedef, hedef)
        test.assertIsNone(hata)
        r = subprocess.run([godot, "--headless", "--path", os.path.join(hedef, "oyun")],
                           capture_output=True, encoding="utf-8", errors="replace",
                           timeout=120, **platform_katmani.gizli_surec_ayarlari())
        satirlar = [s for s in r.stdout.splitlines()
                    if s and not s.startswith(("Godot Engine v", "OpenGL API", "Vulkan"))]
        return r, satirlar
    finally:
        shutil.rmtree(hedef, ignore_errors=True)


@unittest.skipUnless(platform_katmani.godot_bul(), "Godot 4 bulunamadı")
class GodottaDene(unittest.TestCase):
    def test_python_ile_ayni(self):
        beklenen = python_ciktisi(DENE).splitlines()
        r, satirlar = _godot_calistir(self, "kullan oyun\n" + DENE + "oyun.bitir()\n")
        self.assertEqual(satirlar, beklenen, r.stderr[-2000:])
        self.assertNotIn("Hata (", r.stderr)

    def test_dil_ornegi(self):
        """Tür, sözlük, yazı içinde değer ve dene / hata_ver örneği oyunda da aynı çıktıyı verir."""
        r, satirlar = _godot_calistir(self, "kullan oyun\n" + ORNEK + "oyun.bitir()\n")
        self.assertEqual(satirlar, BEKLENEN, r.stderr[-2000:])

    def test_dene_disindaki_hata_oyunu_durdurur(self):
        r, satirlar = _godot_calistir(self, "kullan oyun\n" + DISARIDA + "oyun.bitir()\n")
        self.assertEqual(satirlar, ["yakalandı", "önce"], r.stderr[-2000:])
        self.assertIn("Hata (7. satır): yakalanmadı", r.stderr)
        self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
