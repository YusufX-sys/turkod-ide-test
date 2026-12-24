// Canlı Önizleme paneli oyunla açılınca: motor kurma düğmesi, izin isteyen oyun, açık
// TürKod Kabuğu (sahte arka uç; motor hiç başlatılmaz).
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:turkod_ide/main.dart';
import 'package:turkod_ide/tyd_onizleme.dart';

class _SahteArka extends BackendService {
  Map<String, dynamic> onizleme = {};
  final istekler = <String>[];
  @override
  bool get isConnected => true;
  @override
  Future<Map<String, dynamic>> call(String command,
      [Map<String, dynamic> params = const {}]) async {
    istekler.add(command == 'terminal_komut' ? 'terminal: ${params['komut']}' : command);
    if (command == 'tyd_onizleme') return {'hatalar': [], 'ir': null, ...onizleme};
    if (command == 'tyd_oyun_onizleme_hazirla') return {'hata': 'Sahte motor açılmaz.'};
    return {'ok': true};
  }
}

void main() {
  late _SahteArka arka;
  late EditorProvider ed;
  late TerminalProvider terminal;

  Future<void> ac(WidgetTester tester, Map<String, dynamic> yanit) async {
    arka = _SahteArka()..onizleme = yanit;
    ed = EditorProvider(arka);
    terminal = TerminalProvider(arka);
    await tester.pumpWidget(MultiProvider(
      providers: [
        Provider<BackendService>.value(value: arka),
        ChangeNotifierProvider<EditorProvider>.value(value: ed),
        ChangeNotifierProvider(create: (_) => UiProvider()),
        ChangeNotifierProvider<TerminalProvider>.value(value: terminal),
      ],
      child: const MaterialApp(home: Scaffold(body: TydOnizlemePaneli(yol: 'C:/o/oyun.tyd'))),
    ));
    await tester.pump();
  }

  Future<void> kapat(WidgetTester tester) async {
    await tester.pumpWidget(const SizedBox());
    await tester.pump(const Duration(seconds: 1));
    terminal.dispose();
    ed.dispose();
  }

  Finder dugme(String ad) => find.byKey(ValueKey(ad));
  bool acikMi(WidgetTester t, String ad) => t.widget<FilledButton>(dugme(ad)).onPressed != null;
  final oyun = {'kod': 'A', 'genişlik': 400, 'yükseklik': 300, 'izin': false};

  testWidgets('motor yoksa kurma düğmesi; kurulum yarıda kalırsa düğme geri gelir', (tester) async {
    await ac(tester, {'bilgi': 'Motor bir kez indirilir.', 'motor_yok': true, 'kuruluyor': false});
    expect(find.text('Oyun motoru kurulu değil'), findsOneWidget);
    await tester.tap(dugme('onizleme.motorKur'));
    await tester.pump();
    expect(arka.istekler, contains('terminal: turkod godot kur'));
    expect((find.text('Kuruluyor…').evaluate().length, acikMi(tester, 'onizleme.motorKur')),
        (1, false));
    // Kurulum sürüyor: arka uç söylediği sürece beklenir.
    arka.onizleme['kuruluyor'] = true;
    await tester.pump(const Duration(seconds: 40));
    await tester.pump();
    expect(find.text('Kuruluyor…'), findsOneWidget);
    // Bitince önizleme kendiliğinden açılır.
    arka.onizleme = {'oyun': oyun};
    await tester.pump(const Duration(seconds: 3));
    await tester.pump();
    expect(find.text('Oyun motoru kurulu değil'), findsNothing);
    expect(arka.istekler, contains('tyd_oyun_onizleme_hazirla'));
    await kapat(tester);
  });

  testWidgets('başka sekmeden başlatılan kurulum da görünür, hata olunca düğme açılır',
      (tester) async {
    await ac(tester, {'bilgi': 'Motor bir kez indirilir.', 'motor_yok': true, 'kuruluyor': true});
    await tester.pump();
    expect(acikMi(tester, 'onizleme.motorKur'), isFalse);
    arka.onizleme['kuruluyor'] = false;
    await tester.pump(const Duration(seconds: 3));
    await tester.pump();
    expect(acikMi(tester, 'onizleme.motorKur'), isTrue);
    await kapat(tester);
  });

  testWidgets('motorun kendi komutlarını kullanan oyun ancak düğmeyle çalışır', (tester) async {
    await ac(tester, {'oyun': {...oyun, 'izin': true}});
    await tester.pump();
    expect(dugme('onizleme.oyunCalistir'), findsOneWidget);
    expect(arka.istekler, isNot(contains('tyd_oyun_onizleme_hazirla')));
    ed.activeContent.value = 'değişti';
    await tester.pump(const Duration(milliseconds: 400));
    await tester.pump();
    expect(arka.istekler, isNot(contains('tyd_oyun_onizleme_hazirla')));
    await tester.tap(dugme('onizleme.oyunCalistir'));
    await tester.pump();
    expect(arka.istekler, contains('tyd_oyun_onizleme_hazirla'));
    await kapat(tester);
  });

  testWidgets('açık TürKod Kabuğu oyunu bekletmez', (tester) async {
    await ac(tester, {'oyun': oyun});
    await tester.pump();
    await tester.pump();
    expect(find.text('Oyun önizlenemedi'), findsOneWidget); // sahte motor açılmaz
    expect(find.text('Sahte motor açılmaz.'), findsOneWidget);
    await tester.runAsync(terminal.kabukBaslat);
    expect((terminal.isRunning, terminal.programCalisiyor), (true, false));
    await kapat(tester);
  });

}
