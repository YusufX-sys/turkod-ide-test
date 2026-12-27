// Canlı Önizleme: pencereli program ayrı isolate'te çalışır; bitmeyen döngü IDE'yi dondurmaz,
// Durdur durdurur, kod değişince durum korunur (sahte arka uç).
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:turkod_ide/main.dart';
import 'package:turkod_ide/tyd_onizleme.dart';

final Map ornekler =
    jsonDecode(File('../tyd_oynatici/test/donma_ornekleri.json').readAsStringSync()) as Map;

class _SahteArka extends BackendService {
  Object? ir;
  @override
  bool get isConnected => true;
  @override
  Future<Map<String, dynamic>> call(String command,
          [Map<String, dynamic> params = const {}]) async =>
      command == 'tyd_onizleme' ? {'hatalar': [], 'ir': ir} : {'ok': true};
}

void main() {
  late _SahteArka arka;
  late EditorProvider ed;
  late TerminalProvider terminal;

  // Isolate gerçek zaman ister: her turda biraz gerçek süre, biraz sahte süre geçer.
  Future<void> gec(WidgetTester t, int ms) async {
    for (var i = 0; i < ms ~/ 20; i++) {
      await t.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
      await t.pump(const Duration(milliseconds: 20));
    }
  }

  Future<void> bekle(WidgetTester t, Finder f) async {
    for (var i = 0; i < 100 && f.evaluate().isEmpty; i++) {
      await gec(t, 100);
    }
    expect(f, findsOneWidget);
  }

  Future<void> ac(WidgetTester t, String ad) async {
    arka = _SahteArka()..ir = ornekler[ad];
    await t.runAsync(() async {
      ed = EditorProvider(arka);
      terminal = TerminalProvider(arka);
    });
    await t.pumpWidget(MultiProvider(
      providers: [
        Provider<BackendService>.value(value: arka),
        ChangeNotifierProvider<EditorProvider>.value(value: ed),
        ChangeNotifierProvider(create: (_) => UiProvider()),
        ChangeNotifierProvider<TerminalProvider>.value(value: terminal),
      ],
      child: const MaterialApp(home: Scaffold(body: TydOnizlemePaneli(yol: 'C:/o/p.tyd'))),
    ));
  }

  Future<void> kapat(WidgetTester t) async {
    await t.pumpWidget(const SizedBox());
    await gec(t, 1000);
    terminal.dispose();
    ed.dispose();
  }

  testWidgets('düğmedeki sonsuz döngü: bildirim, Durdur; kod değişince durum kalır', (t) async {
    await ac(t, 'sonsuz');
    await bekle(t, find.text('iz: '));
    await t.tap(find.text('Ekle'));
    await bekle(t, find.text('iz: e'));
    await t.tap(find.text('Sonsuz'));
    await bekle(t, find.text('Program hesap yapıyor…'));
    await t.tap(find.text('Durdur'));
    await bekle(t, find.text('iz: es'));
    // Yalnızca bir yazı değişti: değerler ulaştıkları yerde kalır.
    arka.ir = jsonDecode(jsonEncode(ornekler['sonsuz']).replaceAll('Ekle', 'Koy'));
    ed.activeContent.value = 'x';
    await bekle(t, find.text('Koy'));
    expect(find.text('iz: es'), findsOneWidget);
    // Baştan başlat hepsini sıfırlar.
    await t.tap(find.byTooltip('Baştan başlat'));
    await bekle(t, find.text('iz: '));
    await kapat(t);
  });

  testWidgets('en üstteki bitmeyen döngü: Durdur; kod düzelince önizleme gelir', (t) async {
    await ac(t, 'baslangic');
    await bekle(t, find.text('Program hesap yapıyor…'));
    await t.tap(find.text('Durdur'));
    await bekle(t, find.textContaining('satırda: Program durduruldu.'));
    ed.activeContent.value = 'y';
    await gec(t, 600); // yeniden çalışıyor, yine bitmiyor
    arka.ir = ornekler['bos_dongu'];
    ed.activeContent.value = 'z';
    await bekle(t, find.text('n: 0'));
    await kapat(t);
  });
}
