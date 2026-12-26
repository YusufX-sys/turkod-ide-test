import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:turkod_ide/guncelleme.dart';
import 'package:turkod_ide/platform_ayarlari.dart';

void main() {
  testWidgets('imza uyarısı: sorun varsa bir kez, yoksa hiç çıkmaz', (t) async {
    final dosya = File(p.join(veriKlasoru(), 'imza_uyarisi.txt'));
    final eski = dosya.existsSync() ? dosya.readAsStringSync() : null;
    addTearDown(() {
      if (eski != null) {
        dosya.writeAsStringSync(eski);
      } else if (dosya.existsSync()) {
        dosya.deleteSync();
      }
    });
    late BuildContext c;
    await t.pumpWidget(MaterialApp(home: Builder(builder: (x) {
      c = x;
      return const SizedBox();
    })));
    Future<void> sor(Map<String, dynamic> yanit) async {
      imzaUyarisiGoster(c, (_, [params = const {}]) async => yanit);
      await t.pumpAndSettle();
    }

    await sor({'uyar': false});
    expect(find.byType(Dialog), findsNothing);
    final sorun = {'uyar': true, 'mesaj': 'Eksik dosya', 'detay': 'deneme-${DateTime.now()}'};
    await sor(sorun);
    expect(find.text("TürKod'un bazı dosyaları değişmiş"), findsOneWidget);
    expect(find.textContaining('Eksik dosya'), findsOneWidget);
    await t.tap(find.text('Tamam'));
    await t.pumpAndSettle();
    await sor(sorun);
    expect(find.byType(Dialog), findsNothing);
    // Düzelip yeniden bozulursa yine söylenir.
    await sor({'uyar': false});
    await sor(sorun);
    expect(find.byType(Dialog), findsOneWidget);
  });
}
