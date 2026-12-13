// Öğrenme kitabı, lisanslar ve dış bağlantılar (Öğren / Yardım menüleri).
import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:path/path.dart' as p;

import 'platform_ayarlari.dart';

const String kGithubUrl = 'https://github.com/YusufX-sys/turkod-ide';
const String kHataBildirUrl = '$kGithubUrl/issues';
const String kSiteUrl = 'https://yusufx-sys.github.io/turkod-site/';
const String kEposta = 'yusuftndgn.2@gmail.com';
const String kKitapDosyasi = 'TurKod_ile_Kodlama_Macerasi.pdf';
const String kKitapAdi = 'TürKod ile Kodlama Macerası';

/// Kitabın üç ayrı kitap hâli (tools/kitap/kitaplari_bol.py tam kitaptan üretir).
/// Tam kitap da kalır: isteyen hepsini tek kitapta okur.
class KitapBilgisi {
  final String dosya;
  final String ad;
  final String aciklama;
  const KitapBilgisi(this.dosya, this.ad, this.aciklama);
}

const List<KitapBilgisi> kKitaplar = [
  KitapBilgisi('TurKod_Giris_ve_IDE.pdf', "1. Kitap: TürKod'a Giriş ve IDE",
      'Bilgisayar, kurulum ve TürKod IDE kılavuzu'),
  KitapBilgisi('TurKod_Dili.pdf', '2. Kitap: TürKod Dili',
      "yazdır'dan bilmecelere, Türkçe programlama"),
  KitapBilgisi('TYD_Turkce_Yazilim_Dili.pdf', '3. Kitap: TYD',
      'Türkçe Yazılım Dili: pencereler, oyunlar, türler'),
];

/// Programla gelen kitap dosyaları (tam kitap ve üç kitap).
final Set<String> kKitapDosyalari = {kKitapDosyasi, for (final k in kKitaplar) k.dosya};

/// Kurulumda belgeler, programın yanındaki "belgeler" klasöründedir
/// (build_release.ps1 kopyalar). Geliştirme sırasında exe derleme
/// klasöründe çalıştığından üst klasörlerde de aranır. macOS'ta belgeler
/// uygulama paketinin içinde, TurKod.app/Contents/Resources/belgeler altındadır
/// (program Contents/MacOS içinde çalışır).
String? belgeYolu(String ad, {String? baslangic}) {
  var dizin = baslangic ?? p.dirname(Platform.resolvedExecutable);
  for (var i = 0; i < 9; i++) {
    for (final aday in [
      p.join(dizin, 'belgeler', ad),
      p.join(dizin, 'Resources', 'belgeler', ad),
    ]) {
      if (File(aday).existsSync()) return aday;
    }
    final ust = p.dirname(dizin);
    if (ust == dizin) break;
    dizin = ust;
  }
  return null;
}

/// Kodi ve öğrenme kipi tam kitabın sayfa numarasını verir. Ayrı kitaplar kuruluysa
/// o sayfayı içeren kitabı ve oradaki sayfayı döndürür (eşleme
/// belgeler/kitap_sayfalari.json'dadır, tools/kitap/kitaplari_bol.py yazar);
/// değilse tam kitabı. Kitap hiç yoksa null.
({String yol, int sayfa})? kitapSayfasiBul(int tamSayfa, {String? baslangic}) {
  final esleme = belgeYolu('kitap_sayfalari.json', baslangic: baslangic);
  if (esleme != null) {
    try {
      final veri = jsonDecode(File(esleme).readAsStringSync()) as Map<String, dynamic>;
      for (final MapEntry(key: dosya, value: araliklar) in veri.entries) {
        for (final a in araliklar as List) {
          final [ilk, son, burada] = [for (final x in a as List) x as int];
          if (tamSayfa < ilk || tamSayfa > son) continue;
          final yol = belgeYolu(dosya, baslangic: baslangic);
          if (yol != null) return (yol: yol, sayfa: burada + tamSayfa - ilk);
        }
      }
    } catch (_) {
      // Bozuk eşleme dosyası: tam kitaba düşülür.
    }
  }
  final tam = belgeYolu(kKitapDosyasi, baslangic: baslangic);
  return tam == null ? null : (yol: tam, sayfa: tamSayfa);
}

/// Bağlantıyı, e-postayı (mailto:) ya da dosyayı sistemin varsayılan
/// uygulamasıyla açar (tarayıcı, e-posta istemcisi, PDF okuyucu). Komut
/// sisteme göre platform_ayarlari.disaridaAcKomutu'ndan gelir.
Future<bool> disaridaAc(String hedef) async {
  try {
    final k = disaridaAcKomutu(hedef);
    await Process.start(k.komut, k.argumanlar, mode: ProcessStartMode.detached);
    return true;
  } catch (_) {
    return false;
  }
}

/// "Hangi kitabı açalım?" penceresi: tam kitap ve üç kitap. Seçilen dosyanın adını
/// döndürür (vazgeçilirse null).
Future<String?> kitapSec(BuildContext context, List<KitapBilgisi> parcalar) {
  Widget secenek(BuildContext c, String dosya, String ad, String aciklama, IconData ikon) =>
      SimpleDialogOption(
        onPressed: () => Navigator.pop(c, dosya),
        child: ListTile(
          leading: Icon(ikon),
          title: Text(ad),
          subtitle: Text(aciklama),
          contentPadding: EdgeInsets.zero,
        ),
      );
  return showDialog<String>(
    context: context,
    builder: (c) => SimpleDialog(
      title: const Text('Hangi kitabı açalım?'),
      children: [
        secenek(c, kKitapDosyasi, '$kKitapAdi (tam kitap)', 'Üç kitap bir arada',
            Icons.auto_stories_outlined),
        for (final k in parcalar)
          secenek(c, k.dosya, k.ad, k.aciklama, Icons.menu_book_outlined),
      ],
    ),
  );
}

void _bildir(BuildContext context, String mesaj) {
  if (!context.mounted) return;
  ScaffoldMessenger.maybeOf(context)
      ?.showSnackBar(SnackBar(content: Text(mesaj)));
}

/// Ana uygulama kurar: web adresini programın kendi tarayıcı sekmesinde açar.
/// Açtıysa true; gömülü tarayıcı yoksa (Linux) ya da başlayamazsa false.
Future<bool> Function(BuildContext context, String url)? icTarayicidaAcici;

/// Web adresleri önce programın tarayıcısında, olmazsa bilgisayarın
/// tarayıcısında açılır; e-posta gibi diğer bağlantılar dışarıda açılır.
Future<void> baglantiAc(BuildContext context, String url) async {
  final acici = icTarayicidaAcici;
  if (acici != null && RegExp(r'^https?://', caseSensitive: false).hasMatch(url) &&
      await acici(context, url)) {
    return;
  }
  if (!context.mounted) return;
  if (!await disaridaAc(url) && context.mounted) {
    _bildir(context, 'Açılamadı: $url');
  }
}

Future<void> epostaYaz(BuildContext context) async {
  final konu = Uri.encodeComponent('TürKod IDE hakkında');
  if (!await disaridaAc('mailto:$kEposta?subject=$konu') && context.mounted) {
    _bildir(context, 'E-posta uygulaması açılamadı. Adres: $kEposta');
  }
}

/// Ana uygulama kurar: PDF'i programın içinde, yeni bir PDF sekmesinde açar.
/// Başarılıysa true döner. Kurulmamışsa (testler) kitap dışarıda açılır.
Future<bool> Function(BuildContext context, String yol)? pdfSekmesiAcici;

/// Programla gelen kitabı açar: önce IDE içinde bir PDF sekmesinde, olmazsa
/// sistemin PDF okuyucusuyla; kitap bulunamazsa dokümantasyon sitesine
/// yönlendirir. Üç ayrı kitap da kuruluysa önce hangisinin açılacağı sorulur.
Future<void> kitabiAc(BuildContext context) async {
  var dosya = kKitapDosyasi;
  final parcalar = [for (final k in kKitaplar) if (belgeYolu(k.dosya) != null) k];
  if (parcalar.isNotEmpty) {
    final secim = await kitapSec(context, parcalar);
    if (secim == null || !context.mounted) return;
    dosya = secim;
  }
  final yol = belgeYolu(dosya) ?? belgeYolu(kKitapDosyasi);
  if (yol != null) {
    final acici = pdfSekmesiAcici;
    if (acici != null && await acici(context, yol)) return;
    if (await disaridaAc(yol)) return;
  }
  if (!context.mounted) return;
  _bildir(context,
      '$kKitapAdi kitabı bulunamadı; dokümantasyon sitesi açılıyor.');
  await disaridaAc(kSiteUrl);
}

const String _kMitMetni = """MIT License

Copyright (c) 2026 Yusuf Tandoğan

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.""";

String _belgeOku(String ad, String yedek) {
  final yol = belgeYolu(ad);
  if (yol == null) return yedek;
  try {
    var metin = File(yol).readAsStringSync();
    if (metin.startsWith('\uFEFF')) metin = metin.substring(1);
    return metin.replaceAll('\r\n', '\n').trim();
  } catch (_) {
    return yedek;
  }
}

bool _lisanslarKayitli = false;

/// Python tarafı bileşenlerin listesini Flutter'ın (gelişmiş) lisans
/// sayfasına ekler; Flutter/Dart paketleri zaten oradadır.
void lisanslariKaydet() {
  if (_lisanslarKayitli) return;
  _lisanslarKayitli = true;
  LicenseRegistry.addLicense(() async* {
    final metin = _belgeOku('UCUNCU_TARAF_LISANSLARI.txt', '');
    if (metin.isNotEmpty) {
      yield LicenseEntryWithLineBreaks(
          ['Python çalışma zamanı ve backend paketleri'], metin);
    }
  });
}

/// Yardım -> Lisanslar: yalnızca TürKod IDE'nin lisansı. Eskiden Flutter'ın
/// lisans sayfası açılıyor, kullanıcı yüzlerce İngilizce bileşen lisansı
/// (abseil-cpp, angle, ...) arasında kayboluyordu. Bileşen lisansları
/// (açık kaynak lisanslarının gereği olarak) küçük bir bağlantıyla erişilebilir
/// kalır.
void lisanslariGoster(BuildContext context) {
  final lisans = _belgeOku('LISANS.txt', _kMitMetni);
  showDialog<void>(
    context: context,
    builder: (dc) {
      final tema = Theme.of(dc);
      return AlertDialog(
        title: const Text('TürKod IDE Lisansı'),
        content: SizedBox(
          width: 560,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'TürKod IDE ücretsiz ve açık kaynaklıdır (MIT Lisansı). '
                'Programı kullanabilir, kopyalayabilir, değiştirebilir ve '
                'paylaşabilirsin; tek koşul bu lisans metnini korumaktır. '
                'Program "olduğu gibi", garantisiz sunulur.',
                style: TextStyle(fontSize: 13),
              ),
              const SizedBox(height: 12),
              Flexible(
                child: Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: tema.colorScheme.surfaceContainerHighest,
                    borderRadius: BorderRadius.circular(4),
                  ),
                  child: SingleChildScrollView(
                    child: SelectableText(lisans,
                        style: const TextStyle(fontSize: 11.5, height: 1.35)),
                  ),
                ),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () {
              lisanslariKaydet();
              showLicensePage(
                context: dc,
                applicationName: 'TürKod IDE',
                applicationLegalese: '© 2026 Yusuf Tandoğan — MIT Lisansı',
              );
            },
            child: Text('Diğer açık kaynak lisansları',
                style: TextStyle(
                    fontSize: 12,
                    color: tema.colorScheme.onSurface.withValues(alpha: 0.6))),
          ),
          FilledButton(
              onPressed: () => Navigator.pop(dc), child: const Text('Kapat')),
        ],
      );
    },
  );
}

/// Hakkında penceresindeki bağlantı düğmeleri.
class YardimBaglantilari extends StatelessWidget {
  const YardimBaglantilari({super.key});

  @override
  Widget build(BuildContext context) {
    Widget dugme(IconData ikon, String etiket, VoidCallback f) => TextButton.icon(
          onPressed: f,
          icon: Icon(ikon, size: 16),
          label: Text(etiket, style: const TextStyle(fontSize: 12)),
        );
    return Wrap(spacing: 4, runSpacing: 0, children: [
      dugme(Icons.menu_book_outlined, 'Kitap', () => kitabiAc(context)),
      dugme(Icons.public, 'Dokümantasyon', () => baglantiAc(context, kSiteUrl)),
      dugme(Icons.code, 'GitHub', () => baglantiAc(context, kGithubUrl)),
      dugme(Icons.bug_report_outlined, 'Hata bildir',
          () => baglantiAc(context, kHataBildirUrl)),
      dugme(Icons.mail_outline, kEposta, () => epostaYaz(context)),
      dugme(Icons.gavel_outlined, 'Lisanslar', () => lisanslariGoster(context)),
    ]);
  }
}
