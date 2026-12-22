import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:turkod_ide/main.dart';

/// "Satırı düzelt" düğmesi gerçek editör ve durum çubuğuyla.
late BuildContext _ctx;

Widget _uygulama(BackendService b, Widget govde) => MultiProvider(
      providers: [
        Provider<BackendService>.value(value: b),
        ChangeNotifierProvider(create: (_) => ConnectionProvider(b)),
        ChangeNotifierProvider(create: (_) => UiProvider()),
        ChangeNotifierProvider(create: (_) => SettingsProvider(b)),
        ChangeNotifierProvider(create: (_) => LanguageProvider(b)),
        ChangeNotifierProvider(create: (_) => EditorProvider(b)),
        ChangeNotifierProvider(create: (_) => TerminalProvider(b)),
        ChangeNotifierProvider(
            create: (c) => BreakpointProvider(b, c.read<EditorProvider>())),
      ],
      child: MaterialApp(
        home: Scaffold(
          body: Builder(builder: (c) {
            _ctx = c;
            return govde;
          }),
        ),
      ),
    );

Future<void> _kapat(WidgetTester t) async {
  await t.pumpWidget(const SizedBox());
  await t.pump(const Duration(seconds: 60));
  await t.binding.setSurfaceSize(null);
}

void main() {
  testWidgets('düğmeye basınca satır düzelir, imleç o satırda kalır, geri alınır',
      (t) async {
    await t.binding.setSurfaceSize(const Size(1200, 700));
    await t.pumpWidget(_uygulama(
        BackendService(),
        const Column(children: [
          Expanded(child: CodeEditor()),
          StatusBar(actions: []),
        ])));
    final ed = _ctx.read<EditorProvider>();
    await ed.createUntitled(name: 'dene.tyd', content: '');
    final kod =
        '${List.generate(100, (i) => 'x$i = $i').join('\n')}\nYazdır x1\n';
    ed.replaceActiveContent(kod);
    await t.pump(const Duration(seconds: 1));
    final ui = _ctx.read<UiProvider>();
    ui.setSyntaxStatus('Satır 101: "Yazdır" küçük harfle yazılır: yazdır');
    ui.setSorunlar(const [
      Sorun(
        satir: 101,
        hata: true,
        mesaj: 'm',
        onarim: Onarim(
            satir: 101,
            bas: 0,
            bit: 6,
            metin: 'yazdır',
            aciklama: '"yazdır" yaz',
            satirMetni: 'Yazdır x1'),
      ),
    ]);
    await t.pump();
    await t.tap(find.text('Satırı düzelt'));
    await t.pump(const Duration(seconds: 1));
    expect(ed.activeContent.value, kod.replaceFirst('Yazdır', 'yazdır'));
    expect(ed.caretModelLine!(), 101);
    ed.undo!();
    await t.pump(const Duration(seconds: 1));
    expect(ed.activeContent.value, kod);
    await _kapat(t);
  });

  for (final genislik in [1200.0, 683.0, 560.0, 520.0, 480.0, 440.0, 400.0, 360.0]) {
    testWidgets('durum çubuğu $genislik genişlikte taşmaz', (t) async {
      await t.binding.setSurfaceSize(Size(genislik, 300));
      await t.pumpWidget(_uygulama(
          BackendService(),
          // Test yazı tipinde her harf kare: gerçek genişliğe yaklaştırılır.
          const MediaQuery(
              data: MediaQueryData(textScaler: TextScaler.linear(0.58)),
              child: Align(
                  alignment: Alignment.bottomCenter,
                  child: StatusBar(actions: [])))));
      final ed = _ctx.read<EditorProvider>();
      await ed.createUntitled(name: 'topu_yakala_oyunum.tyd', content: '');
      ed.replaceActiveContent('Yazdır 1');
      final ui = _ctx.read<UiProvider>();
      ui.setSyntaxStatus('Satır 1: "Yazdır" küçük harfle yazılır: yazdır');
      ui.setSorunlar(const [
        Sorun(
          satir: 1,
          hata: true,
          mesaj: 'm',
          onarim: Onarim(
              satir: 1,
              bas: 0,
              bit: 6,
              metin: 'yazdır',
              aciklama: 'a',
              satirMetni: 'Yazdır 1'),
        ),
      ]);
      await t.pump();
      expect(t.takeException(), isNull);
      if (genislik == 1200) expect(find.text('Satırı düzelt'), findsOneWidget);
      await _kapat(t);
    });
  }
}
