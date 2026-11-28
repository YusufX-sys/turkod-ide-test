<#
TürKod — Linux ve macOS kurulum paketlerini Mac / Linux bilgisayar olmadan üretir.

Derleme GitHub Actions'ta ("Kurulum paketi" iş akışı, .github/workflows/paket.yml),
imza BU bilgisayarda atılır: özel anahtar hiçbir yere gönderilmez. CI'a geri verilen
şey yalnızca imzadır (gizli değildir).

Kullanım (proje kökünden, TurKod-v3.3.0):
    powershell -ExecutionPolicy Bypass -File platformlar\paket_imzala.ps1
        Yeni derleme başlatır, bekler, imzalar, paketleri tamamlatır ve indirir.
    powershell -ExecutionPolicy Bypass -File platformlar\paket_imzala.ps1 -Calistirma 123456
        Daha önce bitmiş bir "hazirla" çalıştırmasını kullanır (derleme yeniden yapılmaz).

Sonuç: dist\paketler\ (AppImage, .tar.gz, .dmg) ve dist\paketler\sinav\ (kurulum sınavının
ekran görüntüleri ve günlükleri). latest.json ve yayın elle yapılır (sonda yazılır).
#>
param(
    [string]$Calistirma = "",
    [string]$OzelAnahtar = "C:\gizli\turkod_private.pem",
    [string]$Depo = "YusufX-sys/turkod-ide-test",
    [string]$Dal = "main",
    [string]$Cikti = ""
)
$ErrorActionPreference = "Stop"
$Kok = Split-Path -Parent $PSScriptRoot
if (-not $Cikti) { $Cikti = Join-Path $Kok "dist\paketler" }

function Adim($metin) { Write-Host ""; Write-Host "=== $metin" -ForegroundColor Cyan }
function Hata($metin) { Write-Host "HATA: $metin" -ForegroundColor Red; exit 1 }

$gh = (Get-Command gh -ErrorAction SilentlyContinue).Source
if (-not $gh) { $gh = "C:\Program Files\GitHub CLI\gh.exe" }
if (-not (Test-Path $gh)) { Hata "GitHub CLI (gh) bulunamadı." }
if (-not (Test-Path $OzelAnahtar)) { Hata "Özel anahtar bulunamadı: $OzelAnahtar" }
$Imzalayici = Join-Path $Kok "manifest_imzala.py"

function Calistirmalar() {
    $j = & $gh run list --repo $Depo --workflow paket.yml --limit 20 --json databaseId | ConvertFrom-Json
    return @($j | ForEach-Object { [string]$_.databaseId })
}

# Başlatılan çalıştırmanın numarası: başlatmadan önceki listede olmayan ilk numara.
function Baslat([string[]]$alanlar) {
    $once = Calistirmalar
    & $gh workflow run paket.yml --repo $Depo --ref $Dal @alanlar | Out-Null
    if ($LASTEXITCODE -ne 0) { Hata "İş akışı başlatılamadı." }
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Seconds 3
        $yeni = Calistirmalar | Where-Object { $once -notcontains $_ } | Select-Object -First 1
        if ($yeni) { return $yeni }
    }
    Hata "Başlatılan çalıştırma listede görünmedi."
}

function Bekle([string]$no) {
    Write-Host "Bekleniyor: https://github.com/$Depo/actions/runs/$no"
    & $gh run watch $no --repo $Depo --exit-status --interval 30 | Out-Null
    if ($LASTEXITCODE -ne 0) {
        & $gh run view $no --repo $Depo --log-failed | Select-Object -Last 40
        Hata "Çalıştırma $no başarısız oldu (yukarıdaki günlüğe bakın)."
    }
}

# --- 1. Derleme (hazirla) ---------------------------------------------------------
if (-not $Calistirma) {
    Adim "1/4 Derleme başlatılıyor (Linux + macOS, 15-25 dakika)"
    $Calistirma = Baslat @("-f", "asama=hazirla")
    Bekle $Calistirma
} else {
    Adim "1/4 Var olan derleme kullanılıyor: $Calistirma"
}

# --- 2. Dosya listelerini indir ve imzala ----------------------------------------
Adim "2/4 Dosya listeleri indirilip bu bilgisayarda imzalanıyor"
$Gecici = Join-Path $env:TEMP ("turkod_paket_" + $Calistirma)
if (Test-Path $Gecici) { Remove-Item $Gecici -Recurse -Force }
New-Item -ItemType Directory -Force $Gecici | Out-Null
$Imzalar = @{}
foreach ($sistem in @("linux", "macos")) {
    $hedef = Join-Path $Gecici $sistem
    & $gh run download $Calistirma --repo $Depo -n "$sistem-liste" -D $hedef 2>$null | Out-Null
    $liste = Join-Path $hedef "turkod_ide.manifest.json"
    if (-not (Test-Path $liste)) {
        Write-Host "UYARI: $sistem listesi yok (o sistemin derlemesi başarısız mı?); atlanıyor." -ForegroundColor Yellow
        continue
    }
    & python $Imzalayici --imza-uret $liste --ozel-anahtar $OzelAnahtar
    if ($LASTEXITCODE -ne 0) { Hata "$sistem listesi imzalanamadı." }
    $Imzalar[$sistem] = (Get-Content -Raw "$liste.sig").Trim()
}
if ($Imzalar.Count -eq 0) { Hata "İmzalanacak liste bulunamadı." }

# --- 3. Paketleri tamamlat (tamamla) ----------------------------------------------
Adim "3/4 Paketler tamamlanıyor ve kurulum sınavı yapılıyor (5-10 dakika)"
$alanlar = @("-f", "asama=tamamla", "-f", "hazirla_no=$Calistirma")
if ($Imzalar.ContainsKey("linux")) { $alanlar += @("-f", "imza_linux=$($Imzalar['linux'])") }
if ($Imzalar.ContainsKey("macos")) { $alanlar += @("-f", "imza_macos=$($Imzalar['macos'])") }
$Tamamla = Baslat $alanlar
Bekle $Tamamla

# --- 4. Sonuçları indir -----------------------------------------------------------
Adim "4/4 Paketler indiriliyor: $Cikti"
New-Item -ItemType Directory -Force $Cikti | Out-Null
foreach ($sistem in $Imzalar.Keys) {
    & $gh run download $Tamamla --repo $Depo -n "$sistem-paketler" -D $Cikti | Out-Null
    & $gh run download $Tamamla --repo $Depo -n "$sistem-sinav" -D (Join-Path $Cikti "sinav\$sistem") 2>$null | Out-Null
}
Get-ChildItem $Cikti -File | ForEach-Object { "{0,-50} {1,8:N1} MB" -f $_.Name, ($_.Length / 1MB) }
Remove-Item $Gecici -Recurse -Force -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "Tamam. Kurulum sınavının ekran görüntüleri: $Cikti\sinav" -ForegroundColor Green
Write-Host "Yayın için latest.json (her paket için, Windows'unkinden sonra):"
Write-Host "  python surum_imzala.py --platform linux-x86_64 --kurulum <AppImage> --url <yayın adresi> --ozel-anahtar $OzelAnahtar --mevcut dist\latest.json"
Write-Host "  python surum_imzala.py --platform macos-arm64 --kurulum <dmg> --url <yayın adresi> --ozel-anahtar $OzelAnahtar --mevcut dist\paketler\latest.json"
Write-Host "Son dosya: dist\paketler\latest.json (+ .sig). Ayrıntı: nasıl-build-edilir.txt, bölüm 8."
