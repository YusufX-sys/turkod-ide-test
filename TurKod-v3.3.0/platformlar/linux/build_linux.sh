#!/usr/bin/env bash
# TürKod — Linux paketi (AppImage + .tar.gz). Windows'taki build_release.ps1'in karşılığı.
#
# Bir Linux makinesinde ya da WSL2 (Ubuntu) içinde, proje kökünden çalıştır:
#     bash platformlar/linux/build_linux.sh --ozel-anahtar ~/gizli/turkod_private.pem
#
# Seçenekler:
#     --ozel-anahtar <pem>   Manifest imzası için özel anahtar (yoksa --imzasiz gerekir)
#     --surum <X.Y.Z>        Boşsa surum.txt okunur (tek sürüm kaynağı)
#     --imzasiz              Manifesti imzalamadan dene (yalnızca deneme paketi)
#     --appimage-yok         Yalnızca .tar.gz üret
#     --indirme-url <url>    Verilirse latest.json + .sig üretilir/güncellenir (güncelleme
#                            bildirimi). Paketin yayındaki https indirme adresi.
#     --mevcut-latest <yol>  Diğer sistemlerin paketlerini içeren latest.json; bu paket
#                            ona eklenir (Windows paketi her zaman bulunmalı).
#
# İmza başka bilgisayarda (özel anahtar CI'a hiç gitmez):
#     --imza-sonra           Derler, imzasız dosya listesini yazar ve yarım paketi
#                            (dist/TurKod-X.Y.Z-linux-<mimari>.yarim.tar.gz) + listeyi
#                            (dist/imza/linux/) bırakır; AppImage / .tar.gz üretmez.
#     --tamamla <yarım.tar.gz> --imza <turkod_ide.manifest.json.sig>
#                            Yarım paketi açar, imzayı koyar, doğrular, paketleri üretir.
#     Ara adım (anahtarın durduğu bilgisayarda):
#         python manifest_imzala.py --imza-uret turkod_ide.manifest.json --ozel-anahtar <pem>
#     Windows'tan hepsini birden: platformlar/paket_imzala.ps1
#
# Gerekenler: flutter (linux masaüstü açık: `flutter config --enable-linux-desktop`),
# clang, cmake, ninja-build, pkg-config, libgtk-3-dev, python3 + pyinstaller ve
# backend bağımlılıkları (nasıl-build-edilir.txt'deki pip listesi), curl.
# AppImage için appimagetool: PATH'te yoksa APPIMAGETOOL=<yol> ver ya da betik indirir.
#
# Paket düzeni (platform_ayarlari.dart ve platform_katmani bunu bekler):
#     TurKod/turkod_flutter            editör (Flutter)
#     TurKod/lib/, TurKod/data/        Flutter kütüphaneleri ve varlıkları
#     TurKod/backend/turkod_backend    sunucu (PyInstaller)
#     TurKod/backend/turkod            `turkod` komutu
#     TurKod/backend/_internal/python_embed/bin/python3   kullanıcı programlarının Python'u
#     TurKod/belgeler/                 kitap ve lisanslar
set -euo pipefail

KOK="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
FLUTTER_DIZINI="$KOK/turkod_flutter"
DIST="$KOK/dist/linux"
CIKIS="$DIST/TurKod"

OZEL_ANAHTAR=""; SURUM=""; IMZASIZ=0; APPIMAGE=1; INDIRME_URL=""; MEVCUT_LATEST=""
IMZA_SONRA=0; TAMAMLA=""; IMZA_DOSYASI=""
while [ $# -gt 0 ]; do
    case "$1" in
        --ozel-anahtar) OZEL_ANAHTAR="$2"; shift 2 ;;
        --surum)        SURUM="$2"; shift 2 ;;
        --imzasiz)      IMZASIZ=1; shift ;;
        --appimage-yok) APPIMAGE=0; shift ;;
        --indirme-url)  INDIRME_URL="$2"; shift 2 ;;
        --mevcut-latest) MEVCUT_LATEST="$2"; shift 2 ;;
        --imza-sonra)   IMZA_SONRA=1; shift ;;
        --tamamla)      TAMAMLA="$2"; shift 2 ;;
        --imza)         IMZA_DOSYASI="$2"; shift 2 ;;
        *) echo "Bilinmeyen seçenek: $1" >&2; exit 2 ;;
    esac
done

hata() { echo "HATA: $*" >&2; exit 1; }
adim() { echo; echo "=== $*"; }

# --- 0. Ön kontrol ---------------------------------------------------------------
adim "0/7 Ön kontrol"
[ "$(uname -s)" = "Linux" ] || hata "Bu betik yalnızca Linux'ta (ya da WSL2'de) çalışır."
[ -n "$SURUM" ] || SURUM="$(tr -d ' \r\n' < "$KOK/surum.txt")"
[ -n "$SURUM" ] || hata "Sürüm bulunamadı (surum.txt boş)."
if [ -n "$TAMAMLA" ]; then
    [ "$IMZA_SONRA" -eq 0 ] || hata "--tamamla ile --imza-sonra birlikte kullanılamaz."
    [ -f "$TAMAMLA" ] || hata "Yarım paket bulunamadı: $TAMAMLA"
    [ -n "$IMZA_DOSYASI" ] && [ -f "$IMZA_DOSYASI" ] || hata "--tamamla için --imza <.sig dosyası> gerekli."
elif [ "$IMZASIZ" -eq 0 ] && [ "$IMZA_SONRA" -eq 0 ]; then
    [ -n "$OZEL_ANAHTAR" ] || hata "--ozel-anahtar gerekli (denemek için --imzasiz)."
    [ -f "$OZEL_ANAHTAR" ] || hata "Özel anahtar bulunamadı: $OZEL_ANAHTAR"
fi
if [ -n "$INDIRME_URL" ] && { [ -n "$TAMAMLA" ] || [ "$IMZA_SONRA" -eq 1 ]; }; then
    hata "--indirme-url ile kullanılamaz: latest.json, anahtarın durduğu bilgisayarda imzalanır."
fi
if [ -n "$INDIRME_URL" ]; then
    [ "$IMZASIZ" -eq 0 ] || hata "--indirme-url imzasız derlemeyle kullanılamaz."
    [ "$APPIMAGE" -eq 1 ] || hata "--indirme-url için AppImage gerekir (.tar.gz kendini güncelleyemez)."
fi
ARACLAR="flutter python3 pyinstaller curl tar"
[ -z "$TAMAMLA" ] || ARACLAR="python3 curl tar"
for k in $ARACLAR; do
    command -v "$k" >/dev/null || hata "'$k' bulunamadı."
done
case "$(uname -m)" in
    x86_64|amd64)  FL_MIMARI="x64";   AI_MIMARI="x86_64" ;;
    aarch64|arm64) FL_MIMARI="arm64"; AI_MIMARI="aarch64" ;;
    *) hata "Desteklenmeyen mimari: $(uname -m)" ;;
esac
echo "Sürüm: $SURUM | Mimari: $AI_MIMARI"

if [ -n "$TAMAMLA" ]; then
adim "1-4/7 Yarım paket açılıyor (derleme başka makinede yapıldı)"
rm -rf "$CIKIS"
mkdir -p "$DIST"
tar -C "$DIST" -xzf "$TAMAMLA"
[ -x "$CIKIS/turkod_flutter" ] || hata "Arşivde TurKod/turkod_flutter yok: $TAMAMLA"
[ -f "$CIKIS/backend/turkod_ide.manifest.json" ] || hata "Yarım pakette dosya listesi yok."
else
# --- 1. Flutter --------------------------------------------------------------------
adim "1/7 Flutter (linux, release)"
# Simge yazı tipi önbelleği (Windows betiğindeki aynı sorun): yeni simgeler boş kare görünmesin.
rm -rf "$FLUTTER_DIZINI/.dart_tool/flutter_build"
( cd "$FLUTTER_DIZINI" && flutter build linux --release )
FLUTTER_CIKTI="$FLUTTER_DIZINI/build/linux/$FL_MIMARI/release/bundle"
[ -x "$FLUTTER_CIKTI/turkod_flutter" ] || hata "Flutter çıktısı yok: $FLUTTER_CIKTI/turkod_flutter"
# TYD oynatıcı: pencereli TYD programlarını çalıştıran ayrı Flutter uygulaması.
OYNATICI_DIZINI="$KOK/tyd_oynatici"
( cd "$OYNATICI_DIZINI" && flutter build linux --release )
OYNATICI_CIKTI="$OYNATICI_DIZINI/build/linux/$FL_MIMARI/release/bundle"
[ -x "$OYNATICI_CIKTI/tyd_oynatici" ] || hata "TYD oynatıcı çıktısı yok: $OYNATICI_CIKTI"

# --- 2. PyInstaller ----------------------------------------------------------------
adim "2/7 PyInstaller (onedir)"
rm -rf "$DIST/backend" "$KOK/build/pyi-linux"
( cd "$KOK" && pyinstaller --noconfirm --clean --distpath "$DIST" \
      --workpath "$KOK/build/pyi-linux" turkod_backend.spec )
[ -x "$DIST/backend/turkod_backend" ] || hata "PyInstaller çıktısı yok."

# --- 3. Gömülü Python --------------------------------------------------------------
adim "3/7 python_embed (kullanıcı programlarını çalıştıran Python)"
bash "$KOK/platformlar/python_embed_hazirla.sh" "$DIST/backend/_internal/python_embed"

# --- 4. Paket düzeni ---------------------------------------------------------------
adim "4/7 Paket düzeni"
rm -rf "$CIKIS"
mkdir -p "$CIKIS"
cp -a "$FLUTTER_CIKTI/." "$CIKIS/"
cp -a "$DIST/backend" "$CIKIS/backend"
# TYD oynatıcı ve EXE derleme şablonu backend/ altında (manifest bunları da kapsar).
cp -a "$OYNATICI_CIKTI" "$CIKIS/backend/tyd_oynatici"
python3 "$KOK/tools/tyd_sablon_kopyala.py" "$CIKIS/backend/tyd_oynatici_kaynak" linux
if [ -d "$KOK/belgeler" ]; then
    cp -a "$KOK/belgeler" "$CIKIS/belgeler"
    rm -f "$CIKIS/belgeler/KITAP_BAKIM.md"    # iç belge (kitabın bakımı): pakete girmez
else
    echo "UYARI: belgeler/ yok; kitap ve lisanslar pakete girmeyecek." >&2
fi
fi   # tamamla değilse (adım 1-4)

# --- 5. Manifest imzası ------------------------------------------------------------
adim "5/7 Manifest imzası"
if [ -n "$TAMAMLA" ]; then
    # Başka bilgisayarda atılan imza konur; dosya listesi ve imza birlikte doğrulanır.
    cp "$IMZA_DOSYASI" "$CIKIS/backend/turkod_ide.manifest.json.sig"
    python3 "$KOK/manifest_imzala.py" --dogrula "$CIKIS/backend" \
        || hata "İmza bu paketin dosya listesiyle eşleşmiyor (başka bir derlemenin imzası olabilir)."
elif [ "$IMZA_SONRA" -eq 1 ]; then
    python3 "$KOK/manifest_imzala.py" --liste-yaz --dizin "$CIKIS/backend" --surum "$SURUM" \
        --ust --haric "_internal/python_embed/*/site-packages/*" --haric "_internal/python_embed/bin/[!p]*" --haric "_internal/python_embed/bin/pip*"
elif [ "$IMZASIZ" -eq 1 ]; then
    echo "UYARI: --imzasiz: manifest imzalanmadı (yalnızca deneme)." >&2
else
    python3 "$KOK/manifest_imzala.py" --dizin "$CIKIS/backend" --surum "$SURUM" \
        --ozel-anahtar "$OZEL_ANAHTAR" --ust --haric "_internal/python_embed/*/site-packages/*" --haric "_internal/python_embed/bin/[!p]*" --haric "_internal/python_embed/bin/pip*"
fi

# --- 6. Duman testi ----------------------------------------------------------------
adim "6/7 Duman testi"
"$CIKIS/backend/turkod" --surum | grep -q "$SURUM" || hata "turkod --surum sürümü göstermedi."
DENEME="$(mktemp -d)"
printf 'yazdır("turkod_ok", 2 + 3)\n' > "$DENEME/deneme.trpy"
"$CIKIS/backend/turkod" "$DENEME/deneme.trpy" | grep -q "turkod_ok 5" \
    || hata "turkod bir .trpy dosyasını çalıştıramadı."
rm -rf "$DENEME"
echo "turkod komutu bir .trpy dosyasını çalıştırdı."

if [ "$IMZA_SONRA" -eq 1 ]; then
    adim "7/7 Yarım paket (imza bekliyor)"
    YARIM="$KOK/dist/TurKod-$SURUM-linux-$AI_MIMARI.yarim.tar.gz"
    rm -f "$YARIM"
    tar -C "$DIST" -czf "$YARIM" TurKod
    mkdir -p "$KOK/dist/imza/linux"
    cp "$CIKIS/backend/turkod_ide.manifest.json" "$KOK/dist/imza/linux/"
    echo "Hazır: $YARIM"
    echo "İmzalanacak liste: $KOK/dist/imza/linux/turkod_ide.manifest.json"
    exit 0
fi

# --- 7. Paketler -------------------------------------------------------------------
adim "7/7 Paketler"
TAR="$KOK/dist/TurKod-$SURUM-linux-$AI_MIMARI.tar.gz"
tar -C "$DIST" -czf "$TAR" TurKod
echo "Hazır: $TAR"

if [ "$APPIMAGE" -eq 1 ]; then
    APPDIR="$DIST/TurKod.AppDir"
    rm -rf "$APPDIR"
    mkdir -p "$APPDIR/usr/lib" "$APPDIR/usr/share/applications" \
             "$APPDIR/usr/share/icons/hicolor/256x256/apps"
    cp -a "$CIKIS" "$APPDIR/usr/lib/turkod"
    install -m 755 "$KOK/platformlar/linux/AppRun" "$APPDIR/AppRun"
    # .desktop dosyasının adı uygulama kimliğiyle aynı (my_application.cc: g_set_prgname
    # ve application-id = org.turkod.TurKod): Wayland'de pencere bu adla eşleşir.
    cp "$KOK/platformlar/linux/turkod.desktop" "$APPDIR/org.turkod.TurKod.desktop"
    cp "$KOK/platformlar/linux/turkod.desktop" \
       "$APPDIR/usr/share/applications/org.turkod.TurKod.desktop"
    cp "$FLUTTER_DIZINI/assets/icon/app_icon.png" "$APPDIR/turkod.png"
    cp "$FLUTTER_DIZINI/assets/icon/app_icon.png" \
       "$APPDIR/usr/share/icons/hicolor/256x256/apps/turkod.png"

    ARAC="${APPIMAGETOOL:-$(command -v appimagetool || true)}"
    if [ -z "$ARAC" ]; then
        ARAC="$KOK/build/appimagetool-$AI_MIMARI.AppImage"
        if [ ! -x "$ARAC" ]; then
            echo "appimagetool indiriliyor..."
            mkdir -p "$KOK/build"
            curl -fL --retry 3 -o "$ARAC" \
                "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-$AI_MIMARI.AppImage" \
                || hata "appimagetool indirilemedi (APPIMAGETOOL=<yol> ver ya da --appimage-yok)."
            chmod +x "$ARAC"
        fi
    fi
    APPIMAGE_DOSYASI="$KOK/dist/TurKod-$SURUM-$AI_MIMARI.AppImage"
    # FUSE olmayan ortamlarda (WSL2, Docker) appimagetool kendini açarak çalışır.
    ARCH="$AI_MIMARI" APPIMAGE_EXTRACT_AND_RUN=1 "$ARAC" "$APPDIR" "$APPIMAGE_DOSYASI"
    echo "Hazır: $APPIMAGE_DOSYASI"
fi

# --- 8. Güncelleme bildirimi (latest.json + .sig) ----------------------------------
if [ -n "$INDIRME_URL" ]; then
    adim "8/8 latest.json"
    python3 "$KOK/surum_imzala.py" --platform "linux-$AI_MIMARI" \
        --kurulum "$APPIMAGE_DOSYASI" --url "$INDIRME_URL" --ozel-anahtar "$OZEL_ANAHTAR" \
        ${MEVCUT_LATEST:+--mevcut "$MEVCUT_LATEST"}
fi

echo
echo "Tamam."
