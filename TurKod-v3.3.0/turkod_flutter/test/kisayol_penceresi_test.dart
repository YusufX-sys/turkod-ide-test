// Klavye Kısayolları penceresi: tuş yakalama, çakışma sorusu, düzenleyiciye
// ayrılmış tuşlar, varsayılana döndürme (sahte ayarlar; ağ yok).
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:turkod_ide/main.dart';

class _Ayarlar extends SettingsProvider {
  _Ayarlar(super.backend);
  final kayitlar = <(String, dynamic)>[];
  @override
  bool get loaded => true;
  @override
  Future<void> setValue(String key, dynamic value) async {
    kayitlar.add((key, value is Map ? Map.of(value) : value));
  }
}

Future<void> _bas(WidgetTester tester, SingleActivator a) async {
  final degistiriciler = [
    if (a.control) LogicalKeyboardKey.controlLeft,
    if (a.shift) LogicalKeyboardKey.shiftLeft,
    if (a.alt) LogicalKeyboardKey.altLeft,
    if (a.meta) LogicalKeyboardKey.metaLeft,
  ];
  for (final d in degistiriciler) {
    await tester.sendKeyDownEvent(d);
  }
  await tester.sendKeyEvent(a.trigger);
  for (final d in degistiriciler.reversed) {
    await tester.sendKeyUpEvent(d);
  }
  await tester.pump();
}

void main() {
  late BackendService backend;
  late _Ayarlar ayarlar;

  setUp(() {
    backend = BackendService();
    ayarlar = _Ayarlar(backend);
  });
  tearDown(() {
    OzelKisayollar.ayarla(const {});
    ayarlar.dispose();
    backend.dispose();
  });

  Future<void> ac(WidgetTester tester) async {
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(1200, 900);
    addTearDown(tester.view.reset);
    await tester.pumpWidget(ChangeNotifierProvider<SettingsProvider>.value(
      value: ayarlar,
      child: MaterialApp(
        theme: AppThemeRegistry.build('Modern Koyu'),
        home: Scaffold(body: Builder(builder: (c) {
          return Center(
              child: TextButton(
                  onPressed: () => kisayolPenceresiniAc(c), child: const Text('aç')));
        })),
      ),
    ));
    await tester.tap(find.text('aç'));
    await tester.pumpAndSettle();
  }

  Future<void> ara(WidgetTester tester, String metin) async {
    await tester.enterText(find.widgetWithText(TextField, 'Komut ya da tuş ara'), metin);
    await tester.pumpAndSettle();
  }

  Finder satir(String etiket) => find.ancestor(
      of: find.text(etiket), matching: find.byType(ListTile));

  AppAction eylem(String id) => buildAppActions().firstWhere((a) => a.id == id);

  testWidgets('yeni tuş atanır, kaydedilir ve varsayılana döndürülür', (tester) async {
    await ac(tester);
    expect(find.text('Klavye Kısayolları'), findsOneWidget);
    await ara(tester, 'Tümünü Kaydet');
    expect(satir('Tümünü Kaydet'), findsOneWidget);

    await tester.tap(find.descendant(of: satir('Tümünü Kaydet'), matching: find.byTooltip('Değiştir')));
    await tester.pumpAndSettle();
    expect(find.text("'Tümünü Kaydet' için tuşa basın"), findsOneWidget);
    // Değiştirici tek başına yakalanmaz.
    await tester.sendKeyEvent(LogicalKeyboardKey.shiftLeft);
    await tester.pump();
    expect(find.text('Tuş birleşimine basın… (Esc: vazgeç)'), findsOneWidget);
    await _bas(tester, const SingleActivator(LogicalKeyboardKey.f11,
        control: true, alt: true, shift: true));
    expect(find.text('Ctrl+Shift+Alt+F11'), findsOneWidget);
    await tester.tap(find.text('Ata'));
    await tester.pumpAndSettle();

    expect(OzelKisayollar.tablo, {'file.save_all': 'Ctrl+Shift+Alt+F11'});
    expect(ayarlar.kayitlar.last.$1, 'kisayollar');
    expect(ayarlar.kayitlar.last.$2, {'file.save_all': 'Ctrl+Shift+Alt+F11'});
    expect(eylem('file.save_all').activator?.trigger, LogicalKeyboardKey.f11);

    await tester.tap(find.descendant(
        of: satir('Tümünü Kaydet'), matching: find.byTooltip('Varsayılana döndür')));
    await tester.pumpAndSettle();
    expect(OzelKisayollar.tablo, isEmpty);
    expect(ayarlar.kayitlar.last.$2, isEmpty);
  });

  testWidgets('başka komutun tuşu atanınca sorulur; Ata deyince ondan kaldırılır',
      (tester) async {
    await ac(tester);
    final kaydet = eylem('file.save');
    await ara(tester, 'Tümünü Kaydet');
    await tester.tap(find.descendant(of: satir('Tümünü Kaydet'), matching: find.byTooltip('Değiştir')));
    await tester.pumpAndSettle();
    await _bas(tester, kaydet.activator!);
    await tester.tap(find.text('Ata'));
    await tester.pumpAndSettle();
    expect(find.text('Kısayol kullanımda'), findsOneWidget);
    expect(find.textContaining("'${kaydet.label}' için kullanılıyor"), findsOneWidget);
    await tester.tap(find.widgetWithText(FilledButton, 'Ata'));
    await tester.pumpAndSettle();
    expect(OzelKisayollar.tablo['file.save'], '');
    expect(OzelKisayollar.tablo['file.save_all'], isNotEmpty);
    expect(eylem('file.save').activator, isNull);
    expect(eylem('file.save_all').activator?.trigger, kaydet.activator!.trigger);
  });

  testWidgets('çakışmada Vazgeç: hiçbir şey değişmez', (tester) async {
    await ac(tester);
    final kaydet = eylem('file.save');
    await ara(tester, 'Tümünü Kaydet');
    await tester.tap(find.descendant(of: satir('Tümünü Kaydet'), matching: find.byTooltip('Değiştir')));
    await tester.pumpAndSettle();
    await _bas(tester, kaydet.activator!);
    await tester.tap(find.text('Ata'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Vazgeç'));
    await tester.pumpAndSettle();
    expect(OzelKisayollar.tablo, isEmpty);
    expect(ayarlar.kayitlar, isEmpty);
  });

  testWidgets('düzenleyicinin kendi tuşu (Geri Al) atanamaz ve değiştirilemez',
      (tester) async {
    await ac(tester);
    await ara(tester, 'Geri Al');
    expect(find.descendant(of: satir('Geri Al'), matching: find.byIcon(Icons.lock_outline)),
        findsOneWidget);
    await ara(tester, 'Tümünü Kaydet');
    await tester.tap(find.descendant(of: satir('Tümünü Kaydet'), matching: find.byTooltip('Değiştir')));
    await tester.pumpAndSettle();
    await _bas(tester, platformKisayoluTest(const SingleActivator(LogicalKeyboardKey.keyZ, control: true)));
    await tester.tap(find.text('Ata'));
    await tester.pumpAndSettle();
    expect(find.text('Bu tuş ayrılmış'), findsOneWidget);
    await tester.tap(find.text('Tamam'));
    await tester.pumpAndSettle();
    expect(OzelKisayollar.tablo, isEmpty);
  });

  testWidgets('kısayolu kaldır, Esc ile vazgeç, Tümünü Sıfırla', (tester) async {
    await ac(tester);
    await ara(tester, 'Tümünü Kaydet');
    await tester.tap(find.descendant(of: satir('Tümünü Kaydet'), matching: find.byTooltip('Değiştir')));
    await tester.pumpAndSettle();
    await tester.sendKeyEvent(LogicalKeyboardKey.escape);
    await tester.pumpAndSettle();
    expect(OzelKisayollar.tablo, isEmpty);

    await tester.tap(find.descendant(of: satir('Tümünü Kaydet'), matching: find.byTooltip('Değiştir')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Kısayolu kaldır'));
    await tester.pumpAndSettle();
    expect(OzelKisayollar.tablo, {'file.save_all': ''});
    expect(find.descendant(of: satir('Tümünü Kaydet'), matching: find.text('—')), findsOneWidget);

    await tester.tap(find.text('Tümünü Sıfırla'));
    await tester.pumpAndSettle();
    expect(OzelKisayollar.tablo, isEmpty);
    await tester.tap(find.text('Kapat'));
    await tester.pumpAndSettle();
    expect(find.text('Klavye Kısayolları'), findsNothing);
  });

  testWidgets('arama tuş adıyla da bulur; eşleşmeyen gizlenir', (tester) async {
    await ac(tester);
    final kaydet = eylem('file.save');
    await ara(tester, OzelKisayollar.metin(kaydet.activator!));
    expect(satir(kaydet.label), findsOneWidget);
    await ara(tester, 'böyle bir komut yok');
    expect(find.byType(ListTile), findsNothing);
  });
}

/// Testte basılacak tuş: macOS'ta Ctrl yerine Cmd (editörün Geri Al'ı gibi).
SingleActivator platformKisayoluTest(SingleActivator a) {
  final mac = buildAppActions().firstWhere((e) => e.id == 'file.save').activator!.meta;
  return mac
      ? SingleActivator(a.trigger, meta: true, shift: a.shift, alt: a.alt)
      : a;
}
