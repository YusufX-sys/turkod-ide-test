#!/usr/bin/env bash
# TürKod arayüz (entegrasyon) testlerini Linux ya da macOS'ta çalıştırır.
#
# Testler turkod_flutter/integration_test/ içindedir: gerçek uygulamayı gerçek
# Python sunucusuyla açar, menülere tıklar, editöre yazar, kısayollara basar ve
# sonucu denetler. Windows'ta aynı testler `flutter test ... -d windows` ile çalışır.
#
# Kullanım (proje kökünden):  bash platformlar/arayuz_testleri.sh [sonuç klasörü]
# Gerekenler: flutter (masaüstü açık), python3 + requirements.txt paketleri;
# Linux'ta ayrıca Xvfb ve ImageMagick (ekransız masaüstü ve ekran görüntüleri).
#
# Çıkış kodu: herhangi bir test çöker ya da bir madde "KALDI" olursa 1.
# Sonuç klasörüne her testin günlüğü, raporları, OZET.txt ve ekran görüntüleri yazılır.
# (macOS'un hazır bash'i 3.2'dir: "set -u" ve boş dizi açılımı kullanılmaz.)
set -o pipefail

KOK="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SONUC="${1:-$KOK/../sonuc}"
mkdir -p "$SONUC"
SONUC="$(cd "$SONUC" && pwd)"
# Önceki çalıştırmadan kalan sonuçlar özeti bozmasın (eski .log'daki "KALDI"
# yeni çalıştırmayı da düşürürdü). Yalnızca bu betiğin yazdığı dosyalar silinir.
rm -f "$SONUC"/*.log "$SONUC"/*.txt
rm -rf "$SONUC/ekranlar"
mkdir -p "$SONUC/ekranlar"

case "$(uname -s)" in
    Linux)  CIHAZ="linux" ;;
    Darwin) CIHAZ="macos" ;;
    MINGW*|MSYS*|CYGWIN*) CIHAZ="windows" ;;   # Git Bash: karşılaştırma için Windows
    *) echo "Desteklenmeyen sistem: $(uname -s)" >&2; exit 2 ;;
esac

# --- Ekran: Linux'ta ekransız masaüstü (Xvfb) ------------------------------------
if [ "$CIHAZ" = "linux" ] && [ -z "${DISPLAY:-}" ]; then
    Xvfb :99 -screen 0 1400x900x24 >/dev/null 2>&1 &
    XVFB=$!
    export DISPLAY=:99
    sleep 2
fi

# --- Ekran görüntüleri: 20 saniyede bir (en çok 60) --------------------------------
(
    n=0
    while [ $n -lt 60 ]; do
        sleep 20
        n=$((n + 1))
        dosya="$SONUC/ekranlar/$(printf '%02d' $n).png"
        if [ "$CIHAZ" = "macos" ]; then
            screencapture -x "$dosya" 2>/dev/null
        elif [ "$CIHAZ" = "linux" ]; then
            import -window root "$dosya" 2>/dev/null
        fi   # Windows: ekran görüntüsü alınmaz
    done
) &
EKRAN=$!

temizle() {
    kill "$EKRAN" 2>/dev/null
    [ -n "${XVFB:-}" ] && kill "$XVFB" 2>/dev/null
}
trap temizle EXIT

cd "$KOK/turkod_flutter" || exit 2
flutter pub get >/dev/null || exit 2

COKEN=""
# calistir <günlük adı> <test dosyası> <profil klasörü> [aşama]
calistir() {
    local ad="$1" dosya="$2" profil="$3" asama="${4:-1}"
    echo
    echo "=== $ad ($dosya, $CIHAZ)"
    TURKOD_TEST_PROFIL="$profil" TURKOD_TEST_ASAMA="$asama" \
        flutter test "integration_test/$dosya" -d "$CIHAZ" 2>&1 | tee "$SONUC/$ad.log"
    local kod=$?
    # Testin profil klasörüne yazdığı rapor dosyaları
    local kabuk_yolu="$profil"
    [ "$CIHAZ" = "windows" ] && command -v cygpath >/dev/null && kabuk_yolu="$(cygpath -u "$profil")"
    cp "$kabuk_yolu"/*.txt "$SONUC/" 2>/dev/null
    [ $kod -eq 0 ] || COKEN="$COKEN $ad"
}

# Testler, kullanıcının ayarlarına dokunmamak için adı belli önekle başlayan boş bir
# profil klasörü ister (testin içindeki güvenlik denetimi).
yeni_profil() {
    local d
    d="$(mktemp -d "${TMPDIR:-/tmp}/$1XXXXXX")"
    # Windows'ta uygulamaya Windows yolu verilir (C:\...).
    if [ "$CIHAZ" = "windows" ] && command -v cygpath >/dev/null; then cygpath -w "$d"; else echo "$d"; fi
}

PROFIL="$(yeni_profil turkod_eksik_)"
calistir duzeltmeler-1 duzeltmeler_test.dart "$PROFIL" 1
calistir duzeltmeler-2 duzeltmeler_test.dart "$PROFIL" 2   # aynı profil: kurtarma denetimi
calistir eksikler eksikler_test.dart "$(yeni_profil turkod_eksik_)"
calistir turkce-ceviri turkce_ceviri_test.dart "$(yeni_profil turkod_ceviri_)"
calistir yeni-ozellikler yeni_ozellikler_test.dart "$(yeni_profil turkod_yeni_)"
calistir buyuk-dosya buyuk_dosya_test.dart "$(yeni_profil turkod_buyuk_)"
calistir pdf-araclari pdf_araclari_test.dart "$(yeni_profil turkod_pdf_)"
# Oyun önizlemesi CI'da gerçek motorla denenir: Godot'u TürKod'un kendi kurucusu indirir.
# (Kurulamazsa test, "Oyun motorunu kur" düğmesinin göründüğünü dener.)
if [ -n "${CI:-}" ]; then
    PY=python3; command -v python3 >/dev/null || PY=python
    (cd "$KOK" && $PY -X utf8 -c 'from turkod_ide import godot_yoneticisi as g; g.komut(["kur"])')
    TYD_GODOT="$(cd "$KOK" && $PY -c 'from turkod_ide import platform_katmani as p; print(p.godot_bul() or "")' | tail -1 | tr -d '\r')"
    export TYD_GODOT
    echo "=== oyun-motoru (tests/tyd/test_oyun*.py, $CIHAZ)"
    (cd "$KOK" && $PY -X utf8 -m unittest tests.tyd.test_oyun_onizleme tests.tyd.test_oyun \
        tests.tyd.test_oyun_dene tests.tyd.test_oyun_kayit) 2>&1 | tee "$SONUC/oyun-motoru.log"
    [ "${PIPESTATUS[0]}" -eq 0 ] || COKEN="$COKEN oyun-motoru"
fi
calistir oyun-onizleme oyun_onizleme_test.dart "$(yeni_profil turkod_oyunon_)"

# --- Özet ------------------------------------------------------------------------
{
    echo "TürKod arayüz testleri — $CIHAZ — $(date '+%Y-%m-%d %H:%M')"
    echo
    echo "Geçen maddeler: $(cat "$SONUC"/*.log | grep -c '|GEÇTİ|')"
    echo "Kalan maddeler: $(cat "$SONUC"/*.log | grep -c '|KALDI|')"
    cat "$SONUC"/*.log | grep '|KALDI|' | sed 's/^/  /'
    echo
    echo "Eksik raporu (bilgi için; testi düşürmez):"
    cat "$SONUC"/eksikler.log | grep '^RAPOR|EKSİK|' | sed 's/^/  /'
    [ -z "$COKEN" ] || echo "Çöken ya da başarısız biten testler:$COKEN"
} | tee "$SONUC/OZET.txt"

if [ -n "$COKEN" ] || grep -q '|KALDI|' "$SONUC"/*.log; then
    exit 1
fi
echo "Bütün arayüz testleri geçti."
