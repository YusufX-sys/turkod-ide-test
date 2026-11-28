// Yardım bağlantıları: web adresleri programın tarayıcısında açılır (sahte
// açıcı; dış süreç başlatılmaz), lisans penceresi.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:turkod_ide/yardim.dart';

void main() {
  late List<String> acilan;

  setUp(() {
    acilan = [];
    icTarayicidaAcici = (c, url) async {
      acilan.add(url);
      return true;
    };
  });
  tearDown(() => icTarayicidaAcici = null);

  Future<void> kur(WidgetTester tester) => tester.pumpWidget(const MaterialApp(
      home: Scaffold(body: Center(child: YardimBaglantilari()))));

  testWidgets('bağlantı düğmeleri programın tarayıcısında açar', (tester) async {
    await kur(tester);
    for (final e in ['Kitap', 'Dokümantasyon', 'GitHub', 'Hata bildir', kEposta, 'Lisanslar']) {
      expect(find.text(e), findsOneWidget, reason: e);
    }
    await tester.tap(find.text('GitHub'));
    await tester.tap(find.text('Hata bildir'));
    await tester.tap(find.text('Dokümantasyon'));
    await tester.pump();
    expect(acilan, [kGithubUrl, kHataBildirUrl, kSiteUrl]);
  });

  testWidgets('büyük harfli şema da web adresi sayılır', (tester) async {
    await kur(tester);
    final ctx = tester.element(find.byType(YardimBaglantilari));
    await baglantiAc(ctx, 'HTTPS://ornek.com');
    expect(acilan, ['HTTPS://ornek.com']);
  });

  testWidgets('lisans penceresi MIT metnini gösterir ve kapanır', (tester) async {
    await kur(tester);
    await tester.tap(find.text('Lisanslar'));
    await tester.pumpAndSettle();
    expect(find.text('TürKod IDE Lisansı'), findsOneWidget);
    expect(find.textContaining('MIT', findRichText: true), findsWidgets);
    expect(find.text('Diğer açık kaynak lisansları'), findsOneWidget);
    await tester.tap(find.text('Kapat'));
    await tester.pumpAndSettle();
    expect(find.text('TürKod IDE Lisansı'), findsNothing);
  });

  test('adresler tutarlı', () {
    expect(kHataBildirUrl, startsWith(kGithubUrl));
    expect(Uri.parse(kSiteUrl).isAbsolute, isTrue);
    expect(kEposta, contains('@'));
    expect(kKitapDosyasi, endsWith('.pdf'));
  });
}
