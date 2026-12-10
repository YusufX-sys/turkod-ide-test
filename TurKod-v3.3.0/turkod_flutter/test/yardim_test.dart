import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:turkod_ide/yardim.dart';

void main() {
  test('belge, kurulum klasöründe ya da üst klasörlerde bulunur', () {
    final kok = Directory.systemTemp.createTempSync('turkod_belge_');
    addTearDown(() => kok.deleteSync(recursive: true));
    final belgeler = Directory(p.join(kok.path, 'belgeler'))..createSync();
    File(p.join(belgeler.path, kKitapDosyasi)).writeAsStringSync('%PDF');

    // Kurulum: <kurulum>\turkod_flutter.exe yanında belgeler\
    expect(belgeYolu(kKitapDosyasi, baslangic: kok.path),
        p.join(belgeler.path, kKitapDosyasi));

    // Geliştirme: build\windows\x64\runner\Release içinden yukarı doğru
    final derin = Directory(p.join(kok.path, 'build', 'windows', 'x64', 'runner', 'Release'))
      ..createSync(recursive: true);
    expect(belgeYolu(kKitapDosyasi, baslangic: derin.path),
        p.join(belgeler.path, kKitapDosyasi));

    expect(belgeYolu('olmayan.pdf', baslangic: derin.path), isNull);
  });

  test('macOS: belgeler uygulama paketinin Resources klasöründe bulunur', () {
    final kok = Directory.systemTemp.createTempSync('turkod_belge_mac_');
    addTearDown(() => kok.deleteSync(recursive: true));
    final icerik = p.join(kok.path, 'TurKod.app', 'Contents');
    final belgeler = Directory(p.join(icerik, 'Resources', 'belgeler'))
      ..createSync(recursive: true);
    File(p.join(belgeler.path, kKitapDosyasi)).writeAsStringSync('%PDF');
    final macos = Directory(p.join(icerik, 'MacOS'))..createSync();
    expect(belgeYolu(kKitapDosyasi, baslangic: macos.path),
        p.join(belgeler.path, kKitapDosyasi));
  });

  test('projedeki belgeler gerçekten var', () {
    final proje = p.dirname(Directory.current.path);
    for (final ad in [...kKitapDosyalari, 'LISANS.txt', 'SORUMLULUK_REDDI.txt',
        'UCUNCU_TARAF_LISANSLARI.txt']) {
      expect(File(p.join(proje, 'belgeler', ad)).existsSync(), isTrue, reason: ad);
    }
  });

  testWidgets('kitap seçimi: tam kitap ve üç kitap', (tester) async {
    String? secilen = 'yok';
    await tester.pumpWidget(MaterialApp(
      home: Builder(
        builder: (c) => TextButton(
          onPressed: () async => secilen = await kitapSec(c, kKitaplar),
          child: const Text('aç'),
        ),
      ),
    ));
    await tester.tap(find.text('aç'));
    await tester.pumpAndSettle();
    expect(find.text('Hangi kitabı açalım?'), findsOneWidget);
    expect(find.text('$kKitapAdi (tam kitap)'), findsOneWidget);
    for (final k in kKitaplar) {
      expect(find.text(k.ad), findsOneWidget);
    }
    await tester.tap(find.text('2. Kitap: TürKod Dili'));
    await tester.pumpAndSettle();
    expect(secilen, 'TurKod_Dili.pdf');
    expect(find.text('Hangi kitabı açalım?'), findsNothing);
  });
}
