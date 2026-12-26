#!/usr/bin/env bash
# TürKod — macOS paketi (TurKod.app + .dmg). Windows'taki build_release.ps1'in karşılığı.
#
# Xcode kurulu bir Mac'te, proje kökünden çalıştır:
#     bash platformlar/macos/build_macos.sh --ozel-anahtar ~/gizli/turkod_private.pem \
#         --kimlik "Developer ID Application: Ad Soyad (TAKIMKODU)" --noter-profili turkod
#
# Seçenekler:
#     --ozel-anahtar <pem>   Manifest imzası için özel anahtar (yoksa --imzasiz gerekir)
#     --surum <X.Y.Z>        Boşsa surum.txt okunur
#     --imzasiz              Manifesti imzalamadan dene (yalnızca deneme paketi)
#     --kimlik "<ad>"        codesign kimliği (Developer ID Application). Verilmezse
#                            uygulama yerel (ad-hoc) imzalanır: yalnızca bu Mac'te açılır,
#                            başka Mac'lerde Gatekeeper engeller.
#     --noter-profili <ad>   `xcrun notarytool store-credentials <ad>` ile kaydedilmiş
#                            profil. Verilirse .dmg Apple'a noterliğe gönderilir ve
#                            sonuç .dmg'ye zımbalanır (staple). --kimlik gerektirir.
#     --indirme-url <url>    Verilirse latest.json + .sig üretilir/güncellenir (güncelleme
#                            bildirimi). Paketin yayındaki https indirme adresi.
#     --mevcut-latest <yol>  Diğer sistemlerin paketlerini içeren latest.json; bu paket
#                            ona eklenir (Windows paketi her zaman bulunmalı).
#
# İmza başka bilgisayarda (Mac'siz yayın; özel anahtar CI'a hiç gitmez):
#     --imza-sonra           Derler, imzasız dosya listesini yazar ve yarım paketi
#                            (dist/TurKod-X.Y.Z-macos-<mimari>.yarim.tar.gz) + listeyi
#                            (dist/imza/macos/) bırakır; .dmg üretmez.
#     --tamamla <yarım.tar.gz> --imza <turkod_ide.manifest.json.sig>
#                            Yarım paketi açar, imzayı koyar, doğrular ve .dmg'yi üretir.
#     Ara adım (anahtarın durduğu bilgisayarda):
#         python manifest_imzala.py --imza-uret turkod_ide.manifest.json --ozel-anahtar <pem>
#     Windows'tan hepsini birden: platformlar/paket_imzala.ps1
#
# Gerekenler: Xcode + komut satırı araçları, flutter (macOS masaüstü açık),
# python3 + pyinstaller ve backend bağımlılıkları, curl.
#
# Paket düzeni (platform_ayarlari.dart ve platform_katmani bunu bekler):
#     TurKod.app/Contents/MacOS/TurKod                         editör (Flutter)
#     TurKod.app/Contents/Resources/backend/turkod_backend     sunucu (PyInstaller)
#     TurKod.app/Contents/Resources/backend/turkod             `turkod` komutu
#     TurKod.app/Contents/Resources/backend/_internal/python_embed/bin/python3
#     TurKod.app/Contents/Resources/belgeler/                  kitap ve lisanslar
set -euo pipefail

KOK="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
FLUTTER_DIZINI="$KOK/turkod_flutter"
DIST="$KOK/dist/macos"
IZINLER_APP="$FLUTTER_DIZINI/macos/Runner/Release.entitlements"
IZINLER_BACKEND="$KOK/platformlar/macos/backend.entitlements"

OZEL_ANAHTAR=""; SURUM=""; IMZASIZ=0; KIMLIK=""; NOTER=""; INDIRME_URL=""; MEVCUT_LATEST=""
IMZA_SONRA=0; TAMAMLA=""; IMZA_DOSYASI=""
while [ $# -gt 0 ]; do
    case "$1" in
        --ozel-anahtar)  OZEL_ANAHTAR="$2"; shift 2 ;;
        --surum)         SURUM="$2"; shift 2 ;;
        --imzasiz)       IMZASIZ=1; shift ;;
        --kimlik)        KIMLIK="$2"; shift 2 ;;
        --noter-profili) NOTER="$2"; shift 2 ;;
        --indirme-url)   INDIRME_URL="$2"; shift 2 ;;
        --mevcut-latest) MEVCUT_LATEST="$2"; shift 2 ;;
        --imza-sonra)    IMZA_SONRA=1; shift ;;
        --tamamla)       TAMAMLA="$2"; shift 2 ;;
        --imza)          IMZA_DOSYASI="$2"; shift 2 ;;
        *) echo "Bilinmeyen seçenek: $1" >&2; exit 2 ;;
    esac
done

hata() { echo "HATA: $*" >&2; exit 1; }
adim() { echo; echo "=== $*"; }

# --- 0. Ön kontrol ---------------------------------------------------------------
adim "0/8 Ön kontrol"
[ "$(uname -s)" = "Darwin" ] || hata "Bu betik yalnızca macOS'ta çalışır."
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
[ -z "$NOTER" ] || [ -n "$KIMLIK" ] || hata "--noter-profili için --kimlik gerekli."
if [ -n "$INDIRME_URL" ]; then
    [ "$IMZASIZ" -eq 0 ] || hata "--indirme-url imzasız derlemeyle kullanılamaz."
    [ -n "$NOTER" ] || hata "--indirme-url için noterlik (--noter-profili) gerekir: noterliksiz .dmg'yi başka Mac'ler açmaz."
fi
ARACLAR="flutter python3 pyinstaller codesign hdiutil curl file"
[ -z "$TAMAMLA" ] || ARACLAR="python3 codesign hdiutil file"
for k in $ARACLAR; do
    command -v "$k" >/dev/null || hata "'$k' bulunamadı."
done
MIMARI="$(uname -m)"   # arm64 (Apple Silicon) ya da x86_64 (Intel): paket bu Mac'e göre üretilir
echo "Sürüm: $SURUM | Mimari: $MIMARI | İmza: ${KIMLIK:-yerel (ad-hoc)}"

APP="$DIST/TurKod.app"
KAYNAK="$APP/Contents/Resources"
if [ -n "$KIMLIK" ]; then
    IMZA=(--force --timestamp --options runtime --sign "$KIMLIK")
else
    IMZA=(--force --sign -)
fi

if [ -n "$TAMAMLA" ]; then
adim "1-5/8 Yarım paket açılıyor (derleme başka makinede yapıldı)"
rm -rf "$APP"
mkdir -p "$DIST"
tar -C "$DIST" -xzf "$TAMAMLA"
[ -x "$APP/Contents/MacOS/TurKod" ] || hata "Arşivde TurKod.app yok: $TAMAMLA"
[ -f "$KAYNAK/backend/turkod_ide.manifest.json" ] || hata "Yarım pakette dosya listesi yok."
else
# --- 1. Flutter --------------------------------------------------------------------
adim "1/8 Flutter (macos, release)"
rm -rf "$FLUTTER_DIZINI/.dart_tool/flutter_build"
( cd "$FLUTTER_DIZINI" && flutter build macos --release )
FLUTTER_APP="$FLUTTER_DIZINI/build/macos/Build/Products/Release/TurKod.app"
[ -x "$FLUTTER_APP/Contents/MacOS/TurKod" ] || hata "Flutter çıktısı yok: $FLUTTER_APP"
# TYD oynatıcı: pencereli TYD programlarını çalıştıran ayrı Flutter uygulaması.
( cd "$KOK/tyd_oynatici" && flutter build macos --release )
OYNATICI_APP="$KOK/tyd_oynatici/build/macos/Build/Products/Release/tyd_oynatici.app"
[ -x "$OYNATICI_APP/Contents/MacOS/tyd_oynatici" ] || hata "TYD oynatıcı çıktısı yok: $OYNATICI_APP"

# --- 2. PyInstaller ----------------------------------------------------------------
adim "2/8 PyInstaller (onedir)"
rm -rf "$DIST/backend" "$KOK/build/pyi-macos"
( cd "$KOK" && pyinstaller --noconfirm --clean --distpath "$DIST" \
      --workpath "$KOK/build/pyi-macos" turkod_backend.spec )
[ -x "$DIST/backend/turkod_backend" ] || hata "PyInstaller çıktısı yok."

# --- 3. Paket düzeni ---------------------------------------------------------------
adim "3/8 Paket düzeni"
APP="$DIST/TurKod.app"
rm -rf "$APP"
cp -R "$FLUTTER_APP" "$APP"
KAYNAK="$APP/Contents/Resources"
cp -R "$DIST/backend" "$KAYNAK/backend"
# TYD oynatıcı ve EXE derleme şablonu backend/ altında (manifest bunları da kapsar).
mkdir -p "$KAYNAK/backend/tyd_oynatici"
cp -R "$OYNATICI_APP" "$KAYNAK/backend/tyd_oynatici/"
python3 "$KOK/tools/tyd_sablon_kopyala.py" "$KAYNAK/backend/tyd_oynatici_kaynak" macos
if [ -d "$KOK/belgeler" ]; then
    cp -R "$KOK/belgeler" "$KAYNAK/belgeler"
    rm -f "$KAYNAK/belgeler/KITAP_BAKIM.md"   # iç belge (kitabın bakımı): pakete girmez
else
    echo "UYARI: belgeler/ yok; kitap ve lisanslar pakete girmeyecek." >&2
fi

# --- 4. Gömülü Python --------------------------------------------------------------
adim "4/8 python_embed (kullanıcı programlarını çalıştıran Python)"
bash "$KOK/platformlar/python_embed_hazirla.sh" "$KAYNAK/backend/_internal/python_embed"

# --- 5. codesign (içten dışa) ------------------------------------------------------
# Manifest (adım 6) codesign'dan SONRA üretilir: codesign Mach-O dosyalarının içine
# imza yazar, manifest ise dosyaların son hâlinin SHA-256'sını tutmalı (Windows'ta
# da manifest Authenticode'dan sonra imzalanır).
adim "5/8 codesign"
if [ -n "$KIMLIK" ]; then
    IMZA=(--force --timestamp --options runtime --sign "$KIMLIK")
else
    IMZA=(--force --sign -)
fi
# a) backend/ içindeki her Mach-O dosyası, en derindekinden başlayarak.
#    Çalıştırılabilir olanlar (turkod_backend, turkod, python3.x) izinlerle imzalanır.
find "$KAYNAK/backend" -type f -print0 |
    while IFS= read -r -d '' f; do
        tur="$(file -b "$f")"
        case "$tur" in *Mach-O*) ;; *) continue ;; esac
        printf '%s\t%s\n' "$(awk -F/ '{print NF}' <<<"$f")" "$f"
    done | sort -rn | cut -f2- |
    while IFS= read -r f; do
        if file -b "$f" | grep -q "executable"; then
            codesign "${IMZA[@]}" --entitlements "$IZINLER_BACKEND" "$f"
        else
            codesign "${IMZA[@]}" "$f"
        fi
    done
# a2) backend/ içindeki TYD oynatıcı bir .app paketidir: önce çerçeveleri, sonra
#     paketin kendisi mühürlenir (TürKod'un uygulama izinleriyle; kum havuzu yok).
OYNATICI_PAKET="$KAYNAK/backend/tyd_oynatici/tyd_oynatici.app"
if [ -d "$OYNATICI_PAKET" ]; then
    if [ -d "$OYNATICI_PAKET/Contents/Frameworks" ]; then
        for c in "$OYNATICI_PAKET/Contents/Frameworks/"*; do
            codesign "${IMZA[@]}" "$c"
        done
    fi
    codesign "${IMZA[@]}" --entitlements "$IZINLER_APP" "$OYNATICI_PAKET"
fi
# b) Flutter'ın kendi çerçeveleri (FlutterMacOS.framework ve eklentiler).
if [ -d "$APP/Contents/Frameworks" ]; then
    for c in "$APP/Contents/Frameworks/"*; do
        codesign "${IMZA[@]}" "$c"
    done
fi
# c) Uygulamanın kendisi (en son; içeriği mühürler).
codesign "${IMZA[@]}" --entitlements "$IZINLER_APP" "$APP"
codesign --verify --strict --verbose=2 "$APP"
fi   # tamamla değilse (adım 1-5)

# --- 6. Manifest + 7. duman testi --------------------------------------------------
adim "6/8 Manifest imzası"
if [ -n "$TAMAMLA" ]; then
    # Başka bilgisayarda atılan imza konur; dosya listesi ve imza birlikte doğrulanır.
    cp "$IMZA_DOSYASI" "$KAYNAK/backend/turkod_ide.manifest.json.sig"
    python3 "$KOK/manifest_imzala.py" --dogrula "$KAYNAK/backend" \
        || hata "İmza bu paketin dosya listesiyle eşleşmiyor (başka bir derlemenin imzası olabilir)."
    codesign "${IMZA[@]}" --entitlements "$IZINLER_APP" "$APP"
    codesign --verify --strict --verbose=2 "$APP"
elif [ "$IMZA_SONRA" -eq 1 ]; then
    python3 "$KOK/manifest_imzala.py" --liste-yaz --dizin "$KAYNAK/backend" --surum "$SURUM" \
        --haric "_internal/python_embed/*/site-packages/*" --haric "_internal/python_embed/bin/[!p]*" --haric "_internal/python_embed/bin/pip*"
    codesign "${IMZA[@]}" --entitlements "$IZINLER_APP" "$APP"
    codesign --verify --strict --verbose=2 "$APP"
elif [ "$IMZASIZ" -eq 1 ]; then
    echo "UYARI: --imzasiz: manifest imzalanmadı (yalnızca deneme)." >&2
else
    python3 "$KOK/manifest_imzala.py" --dizin "$KAYNAK/backend" --surum "$SURUM" \
        --ozel-anahtar "$OZEL_ANAHTAR" --haric "_internal/python_embed/*/site-packages/*" --haric "_internal/python_embed/bin/[!p]*" --haric "_internal/python_embed/bin/pip*"
    # Manifest dosyası backend/ içine yazıldı: uygulama mührü yenilenir.
    codesign "${IMZA[@]}" --entitlements "$IZINLER_APP" "$APP"
    codesign --verify --strict --verbose=2 "$APP"
fi

adim "7/8 Duman testi"
"$KAYNAK/backend/turkod" --surum | grep -q "$SURUM" || hata "turkod --surum sürümü göstermedi."
DENEME="$(mktemp -d)"
printf 'yazdır("turkod_ok", 2 + 3)\n' > "$DENEME/deneme.trpy"
"$KAYNAK/backend/turkod" "$DENEME/deneme.trpy" | grep -q "turkod_ok 5" \
    || hata "turkod bir .trpy dosyasını çalıştıramadı."
rm -rf "$DENEME"
echo "turkod komutu bir .trpy dosyasını çalıştırdı."

if [ "$IMZA_SONRA" -eq 1 ]; then
    adim "8/8 Yarım paket (imza bekliyor)"
    YARIM="$KOK/dist/TurKod-$SURUM-macos-$MIMARI.yarim.tar.gz"
    rm -f "$YARIM"
    tar -C "$DIST" -czf "$YARIM" TurKod.app
    mkdir -p "$KOK/dist/imza/macos"
    cp "$KAYNAK/backend/turkod_ide.manifest.json" "$KOK/dist/imza/macos/"
    echo "Hazır: $YARIM"
    echo "İmzalanacak liste: $KOK/dist/imza/macos/turkod_ide.manifest.json"
    exit 0
fi

# --- 8. .dmg + noterlik ------------------------------------------------------------
adim "8/8 .dmg"
DMG="$KOK/dist/TurKod-$SURUM-macos-$MIMARI.dmg"
SAHNE="$(mktemp -d)"
cp -R "$APP" "$SAHNE/"
ln -s /Applications "$SAHNE/Applications"     # sürükle-bırak kurulum
rm -f "$DMG"
hdiutil create -volname "TürKod" -srcfolder "$SAHNE" -ov -format UDZO "$DMG"
rm -rf "$SAHNE"
if [ -n "$KIMLIK" ]; then
    codesign --force --timestamp --sign "$KIMLIK" "$DMG"
fi
if [ -n "$NOTER" ]; then
    echo "Noterliğe gönderiliyor (birkaç dakika sürebilir)..."
    xcrun notarytool submit "$DMG" --keychain-profile "$NOTER" --wait
    xcrun stapler staple "$DMG"
    spctl --assess --type open --context context:primary-signature --verbose=2 "$DMG" || true
fi
echo "Hazır: $DMG"

# --- 9. Güncelleme bildirimi (latest.json + .sig) ----------------------------------
if [ -n "$INDIRME_URL" ]; then
    adim "9/9 latest.json"
    python3 "$KOK/surum_imzala.py" --platform "macos-$MIMARI" \
        --kurulum "$DMG" --url "$INDIRME_URL" --ozel-anahtar "$OZEL_ANAHTAR" \
        ${MEVCUT_LATEST:+--mevcut "$MEVCUT_LATEST"}
fi
[ -n "$KIMLIK" ] || echo "NOT: Yerel (ad-hoc) imza: bu .dmg yalnızca bu Mac'te denemek içindir."
echo
echo "Tamam."
