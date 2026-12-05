"""Rust, Zig, Go ve Swift kitaplıkları için köprü çıkarma (C kapısı üzerinden). Okuma testleri
her yerde çalışır; derleyici bulunan yerde (deneme makinelerinde rustc, go, swiftc) küçük bir
kitaplık derlenir ve çıkarılan köprüyle TYD'den çağrılır."""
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
from turkod_ide.tyd import kopru  # noqa: E402
from turkod_ide.tyd.kopru_cikar import (go_koprusu, kopru_komutu, rust_koprusu,  # noqa: E402
                                        swift_koprusu, zig_koprusu)

RUST = """use std::ffi::CStr;
use std::os::raw::{c_char, c_int};

/// toplar
#[no_mangle]
pub extern "C" fn hesap_add(a: i32, b: i32) -> i32 { a + b }

#[no_mangle]
pub extern "C" fn hesap_scale(value: f64, factor: f32) -> f64 { value * factor as f64 }

#[no_mangle]
pub unsafe extern "C" fn hesap_length(text: *const c_char) -> usize {
    if text.is_null() { 0 } else { CStr::from_ptr(text).to_bytes().len() }
}

#[no_mangle]
pub extern "C" fn hesap_is_even(n: i64) -> bool { n % 2 == 0 }

#[no_mangle]
pub extern "C" fn hesap_version() -> *const c_char { b"1.0\\0".as_ptr() as *const c_char }

#[export_name = "hesap_mul"]
pub extern "C" fn carp(a: c_int, b: c_int) -> c_int { a * b }

#[no_mangle]
pub extern "C" fn hesap_small() -> u8 { 1 }

pub extern "C" fn gizli(a: i32) -> i32 { a }

#[no_mangle]
pub static mut HESAP_COUNTER: i32 = 7;
"""
ZIG = """const std = @import("std");
export fn hesap_add(a: i32, b: i32) i32 {
    return a + b;
}
export fn hesap_length(text: [*:0]const u8) usize {
    return std.mem.len(text);
}
pub export fn hesap_half(x: f32) callconv(.C) f32 { return x / 2; }
export fn hesap_slice(s: []const u8) usize { return s.len; }
export var hesap_counter: i32 = 7;
fn gizli() void {}
"""
GO = """package main

// #include <stdlib.h>
import "C"
import "unsafe"

//export HesapAdd
func HesapAdd(a, b C.int) C.int { return a + b }

//export HesapScale
func HesapScale(value float64, factor C.double) float64 { return value * float64(factor) }

//export HesapGreet
func HesapGreet(name *C.char) *C.char { return C.CString("Merhaba " + C.GoString(name)) }

//export HesapFree
func HesapFree(p unsafe.Pointer) { C.free(p) }

//export HesapPair
func HesapPair() (C.int, C.int) { return 1, 2 }

//export HesapName
func HesapName(s string) C.int { return C.int(len(s)) }

func main() {}
"""
SWIFT = """@_cdecl("hesap_add")
public func hesapAdd(_ a: Int32, _ b: Int32) -> Int32 { return a + b }

@_cdecl("hesap_scale")
public func scale(value: Double, by factor: Float) -> Double { value * Double(factor) }

@_cdecl("hesap_version")
public func version() -> UnsafePointer<UInt8> { return ("1.0" as StaticString).utf8Start }

@_cdecl("hesap_name")
public func name(_ s: String) -> Int { s.count }
"""


def _yaz(klasor, ad, metin):
    with open(os.path.join(klasor, ad), "w", encoding="utf-8") as f:
        f.write(metin)


def _coz(metin):
    k, h = kopru.coz(metin)
    assert h == [], (h, metin)
    return k


class Okuma(unittest.TestCase):
    def test_rust(self):
        t = rust_koprusu(RUST, "hesap")
        k = _coz(t)
        self.assertEqual(k.hedefler, {"c": "hesap"})
        u = k.uyeler
        self.assertEqual((u["ekle"].yabanci, [g.c_tur for g in u["ekle"].girdiler], u["ekle"].c_tur),
                         ("hesap_add", ["int32", "int32"], "int32"))
        self.assertEqual(u["ölçekle"].girdiler[1].c_tur, "float")
        self.assertEqual(u["uzunluk"].girdiler[0].c_tur, "char*")
        self.assertEqual(u["uzunluk"].c_tur, "uint64")
        self.assertEqual(u["çift_mi"].c_tur, "bool")
        self.assertEqual(u["sürüm"].c_tur, "char*")
        self.assertEqual(u["çarp"].yabanci, "hesap_mul")              # export_name
        self.assertEqual((u["sayaç"].cesit, u["sayaç"].yabanci), ("değer", "HESAP_COUNTER"))
        self.assertIn("--   hesap_small:", t)
        self.assertNotIn("gizli", t)                                   # no_mangle yok: dışa açık değil

    def test_zig(self):
        t = zig_koprusu(ZIG, "hesap")
        u = _coz(t).uyeler
        self.assertEqual(u["ekle"].yabanci, "hesap_add")
        self.assertEqual(u["uzunluk"].girdiler[0].c_tur, "char*")
        self.assertEqual(u["yarım"].c_tur, "float")                   # callconv atlanır
        self.assertEqual(u["sayaç"].cesit, "değer")
        self.assertIn("--   hesap_slice:", t)
        self.assertNotIn("gizli", t)

    def test_go(self):
        t = go_koprusu(GO, "hesapgo")
        u = _coz(t).uyeler
        self.assertEqual([(g.ad, g.c_tur) for g in u["ekle"].girdiler], [("a", "int32"), ("b", "int32")])
        self.assertEqual(u["ekle"].yabanci, "HesapAdd")                # HesapAdd: önek atıldı
        self.assertEqual(u["ölçekle"].girdiler[0].c_tur, "double")
        self.assertEqual(u["bırak"].girdiler[0].c_tur, "pointer")
        self.assertIn("--   HesapPair: birden çok değer", t)
        self.assertIn("--   HesapName:", t)

    def test_swift(self):
        t = swift_koprusu(SWIFT, "hesap")
        u = _coz(t).uyeler
        self.assertEqual(u["ekle"].yabanci, "hesap_add")
        self.assertEqual([g.ad for g in u["ölçekle"].girdiler], ["değer", "factor"])   # iç ad
        self.assertEqual(u["sürüm"].c_tur, "char*")
        self.assertIn("--   hesap_name:", t)

    def test_komut_ve_cargo(self):
        klasor = tempfile.mkdtemp(prefix="tyd_dil_")
        try:
            os.makedirs(os.path.join(klasor, "src"))
            _yaz(klasor, "Cargo.toml", '[package]\nname = "hesap-kit"\n\n[lib]\ncrate-type = ["cdylib"]\n')
            _yaz(os.path.join(klasor, "src"), "lib.rs", RUST)
            cikti = os.path.join(klasor, "h.tydk")
            satirlar = []
            self.assertEqual(kopru_komutu(["rust", klasor, "--çıktı", cikti], satirlar.append), 0, satirlar)
            with open(cikti, encoding="utf-8") as f:
                self.assertIn('c "hesap_kit"', f.read())               # Cargo.toml'dan, - → _
            _yaz(klasor, "a.zig", ZIG)                                  # köprü c dosya.zig de olur
            self.assertEqual(kopru_komutu(["c", os.path.join(klasor, "a.zig"), "--çıktı", cikti],
                                          satirlar.append), 0, satirlar)
            _yaz(klasor, "bos.go", "package main\nfunc main() {}\n")
            satirlar = []
            self.assertEqual(kopru_komutu(["go", os.path.join(klasor, "bos.go")], satirlar.append), 1)
            self.assertIn("//export", satirlar[0])
        finally:
            shutil.rmtree(klasor, ignore_errors=True)


def _calistir(kod, klasor):
    py, hata = dil_bul("a.tyd").hazirla(kod, klasor, klasor)
    assert hata is None, hata
    _yaz(klasor, "_program.py", "import _tyd_calisma\n" + py)
    r = subprocess.run([sys.executable, "-X", "utf8", "_program.py"], cwd=klasor, capture_output=True,
                       encoding="utf-8", errors="replace", timeout=120)
    return r.stdout.splitlines(), r.stderr


class Derleme(unittest.TestCase):
    """Gerçek kitaplık: derlenir, köprüsü çıkarılır, TYD'den çağrılır."""

    def setUp(self):
        self.klasor = tempfile.mkdtemp(prefix="tyd_dil_derle_")

    def tearDown(self):
        shutil.rmtree(self.klasor, ignore_errors=True)

    def _derle(self, komut, ortam=None):
        r = subprocess.run(komut, cwd=self.klasor, capture_output=True, encoding="utf-8", errors="replace",
                           timeout=600, env=ortam)
        if r.returncode != 0:
            self.skipTest("derlenemedi: " + (r.stderr or r.stdout)[-400:])

    def _dene(self, dil, kaynak_adi, kitaplik, program, beklenen):
        cikti = os.path.join(self.klasor, "kit.tydk")
        satirlar = []
        self.assertEqual(kopru_komutu([dil, os.path.join(self.klasor, kaynak_adi), "--kitaplık", kitaplik,
                                       "--çıktı", cikti], satirlar.append), 0, satirlar)
        out, err = _calistir('kullan "kit.tydk" olarak k\n' + program, self.klasor)
        self.assertEqual(out, beklenen, err)

    @unittest.skipUnless(shutil.which("rustc"), "rustc yok")
    def test_rust(self):
        _yaz(self.klasor, "lib.rs", RUST)
        self._derle(["rustc", "--edition", "2021", "--crate-type", "cdylib", "-O", "-o",
                     kopru.c_kitaplik_adlari("hesap")[0], "lib.rs"])
        self._dene("rust", "lib.rs", "hesap",
                   'yazdır k.ekle(2, 3), k.ölçekle(2, 0.5), k.uzunluk("abc"), k.çift_mi(4)\n'
                   'yazdır k.sürüm(), k.çarp(6, 7), k.sayaç\n',
                   ["5 1 3 doğru", "1.0 42 7"])

    @unittest.skipUnless(shutil.which("go"), "go yok")
    def test_go(self):
        _yaz(self.klasor, "hesap.go", GO)
        ortam = dict(os.environ, CGO_ENABLED="1")
        self._derle(["go", "build", "-buildmode=c-shared", "-o", kopru.c_kitaplik_adlari("hesapgo")[0],
                     "hesap.go"], ortam)
        self._dene("go", "hesap.go", "hesapgo",
                   'yazdır k.ekle(2, 3), k.ölçekle(2, 0.5), k.selamla("Ece")\n',
                   ["5 1 Merhaba Ece"])

    @unittest.skipUnless(shutil.which("swiftc"), "swiftc yok")
    def test_swift(self):
        # String girdili @_cdecl işlevini Swift derlemez (köprüye de alınmaz): derlenecek kaynaktan çıkarılır
        _yaz(self.klasor, "hesap.swift", SWIFT.split('@_cdecl("hesap_name")')[0])
        self._derle(["swiftc", "-emit-library", "-module-name", "hesap", "-o",
                     kopru.c_kitaplik_adlari("hesap")[0], "hesap.swift"])
        self._dene("swift", "hesap.swift", "hesap",
                   'yazdır k.ekle(2, 3), k.ölçekle(2, 0.5), k.sürüm()\n',
                   ["5 1 1.0"])

    @unittest.skipUnless(shutil.which("zig"), "zig yok")
    def test_zig(self):
        _yaz(self.klasor, "hesap.zig", ZIG)
        self._derle(["zig", "build-lib", "-dynamic", "-O", "ReleaseSafe", "hesap.zig"])
        self._dene("zig", "hesap.zig", "hesap",
                   'yazdır k.ekle(2, 3), k.uzunluk("abcd"), k.yarım(3), k.sayaç\n',
                   ["5 4 1.5 7"])


if __name__ == "__main__":
    unittest.main()
