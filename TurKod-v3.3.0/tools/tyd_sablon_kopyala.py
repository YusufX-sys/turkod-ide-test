"""Build aracı - pakete KONMAZ.

TYD programlarını EXE'ye ve web sayfasına dönüştürmek için gereken derleme şablonunu (TYD oynatıcının
Dart kaynağı ve bir sistemin yerel pencere kodu) paketin içine kopyalar. Kurulu
TürKod bunu `backend/tyd_oynatici_kaynak/` altında arar (turkod_ide/tyd_exe.py).

    python tools/tyd_sablon_kopyala.py <hedef klasör> <windows|linux|macos>
"""
import os
import shutil
import sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OYNATICI = os.path.join(KOK, "tyd_oynatici")
DOSYALAR = ("pubspec.yaml", "pubspec.lock", "analysis_options.yaml", "simge.png",
            "lib/cizici.dart", "lib/cizici_ogeler.dart", "lib/yorumlayici.dart", "lib/hazir_kitapliklar.dart", "lib/c_kopru.dart",
            # Programı pencereden ayrı çalıştıran dosyalar (uzun hesap pencereyi dondurmasın).
            "lib/ayri_program.dart", "lib/bekci.dart", "lib/program_tarafi.dart", "lib/sunucu.dart",
            # Web sayfasına dönüştürme (turkod web): web girişi, köprüler ve sayfa şablonu.
            "lib/ekran.dart", "lib/web_giris.dart", "lib/web_kopru.dart", "lib/web_programi.dart",
            "lib/web_sabir.dart")


def kopyala(hedef, sistem):
    if sistem not in ("windows", "linux", "macos"):
        raise SystemExit(f"Bilinmeyen sistem: {sistem}")
    if os.path.isdir(hedef):
        shutil.rmtree(hedef)
    for d in DOSYALAR:
        kaynak = os.path.join(OYNATICI, *d.split("/"))
        if not os.path.isfile(kaynak):
            if d == "pubspec.lock":
                continue
            raise SystemExit(f"Şablon dosyası yok: {kaynak}")
        yol = os.path.join(hedef, *d.split("/"))
        os.makedirs(os.path.dirname(yol), exist_ok=True)
        shutil.copy2(kaynak, yol)
    shutil.copytree(os.path.join(OYNATICI, sistem), os.path.join(hedef, sistem),
                    ignore=shutil.ignore_patterns("ephemeral", "Pods", "xcuserdata"))
    shutil.copytree(os.path.join(OYNATICI, "web"), os.path.join(hedef, "web"))
    print(f"TYD derleme şablonu ({sistem}) -> {hedef}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    kopyala(sys.argv[1], sys.argv[2])
