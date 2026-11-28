// Eklenti pencereleri: odak zamanlayıcı, günün görevi, karalama defteri,
// parçacığı imlece ekleme ve "eklenti etkin değil" sorusu (sahte ayarlar).
import 'package:flutter/gestures.dart' show kSecondaryButton;
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:turkod_ide/main.dart';

class _Ayarlar extends SettingsProvider {
  _Ayarlar(super.backend);
  final Set<String> kurulu = {};
  final Map<String, dynamic> degerler = {};
  final kayitlar = <(String, dynamic)>[];

  @override
  bool get loaded => true;
  @override
  Set<String> get eklentiler => kurulu;
  @override
  Future<void> eklentiAyarla(String id, bool yuklu) async {
    yuklu ? kurulu.add(id) : kurulu.remove(id);
    notifyListeners();
  }

  @override
  String getString(String key, {String fallback = ''}) =>
      degerler[key]?.toString() ?? fallback;
  @override
  int getInt(String key, {int fallback = 0}) => degerler[key] as int? ?? fallback;
  @override
  Future<void> setValue(String key, dynamic value) async {
    kayitlar.add((key, value));
    degerler[key] = value;
    notifyListeners();
  }
}

late BuildContext _ctx;

void main() {
  late BackendService backend;
  late _Ayarlar ayarlar;
  late UiProvider ui;
  late EditorProvider ed;

  setUp(() {
    backend = BackendService(); // hiç bağlanmaz
    ayarlar = _Ayarlar(backend);
    ui = UiProvider();
    ed = EditorProvider(backend);
  });
  tearDown(() {
    ed.dispose();
    ui.dispose();
    ayarlar.dispose();
    backend.dispose();
  });

  Future<void> kur(WidgetTester tester, {Widget? govde}) async {
    tester.binding.defaultBinaryMessenger
        .setMockMethodCallHandler(SystemChannels.platform, (_) async => null);
    addTearDown(() => tester.binding.defaultBinaryMessenger
        .setMockMethodCallHandler(SystemChannels.platform, null));
    await tester.pumpWidget(MultiProvider(
      providers: [
        Provider<BackendService>.value(value: backend),
        ChangeNotifierProvider<SettingsProvider>.value(value: ayarlar),
        ChangeNotifierProvider<UiProvider>.value(value: ui),
        ChangeNotifierProvider<EditorProvider>.value(value: ed),
      ],
      child: MaterialApp(
        theme: AppThemeRegistry.build('Modern Koyu'),
        home: Scaffold(
          body: Center(
            child: Builder(builder: (c) {
              _ctx = c;
              return govde ?? const SizedBox();
            }),
          ),
        ),
      ),
    ));
  }

  group('Odak zamanlayıcı', () {
    testWidgets('odak bitince mola başlar; mola bitince yeni odak; duraklat', (tester) async {
      ayarlar.degerler['odak_suresi_dk'] = 1;
      await kur(tester, govde: const OdakZamanlayici());
      expect(find.text('01:00'), findsOneWidget);

      await tester.tap(find.byType(OdakZamanlayici));
      await tester.pump(const Duration(seconds: 10));
      expect(find.text('00:50'), findsOneWidget);
      // Duraklat: süre ilerlemez; yeniden başlat: kaldığı yerden.
      await tester.tap(find.byType(OdakZamanlayici));
      await tester.pump(const Duration(seconds: 30));
      expect(find.text('00:50'), findsOneWidget);
      await tester.tap(find.byType(OdakZamanlayici));
      await tester.pump(const Duration(seconds: 50));
      expect(ui.toast, contains('Odak süresi bitti (1. tur)'));
      expect(find.text('05:00'), findsOneWidget); // kısa mola

      await tester.tap(find.byType(OdakZamanlayici));
      await tester.pump(const Duration(minutes: 5));
      expect(ui.toast, contains('Mola bitti'));
      expect(find.text('01:00'), findsOneWidget);
      ui.dismissToast();
    });

    testWidgets('dördüncü odaktan sonra uzun mola (15 dk)', (tester) async {
      ayarlar.degerler['odak_suresi_dk'] = 1;
      await kur(tester, govde: const OdakZamanlayici());
      for (var tur = 1; tur <= 4; tur++) {
        await tester.tap(find.byType(OdakZamanlayici));
        await tester.pump(const Duration(minutes: 1));
        expect(ui.toast, contains('($tur. tur)'));
        if (tur < 4) {
          expect(find.text('05:00'), findsOneWidget);
          await tester.tap(find.byType(OdakZamanlayici));
          await tester.pump(const Duration(minutes: 5));
        }
      }
      expect(find.text('15:00'), findsOneWidget);
      ui.dismissToast();
    });

    testWidgets('süre ayarı 1-180 dakikayla sınırlanır', (tester) async {
      ayarlar.degerler['odak_suresi_dk'] = 999;
      await kur(tester, govde: const OdakZamanlayici());
      expect(find.text('180:00'), findsOneWidget);
    });

    testWidgets('sağ tık menüsünden süre seçilir ve kaydedilir', (tester) async {
      await kur(tester, govde: const OdakZamanlayici());
      expect(find.text('25:00'), findsOneWidget);
      await tester.tap(find.byType(OdakZamanlayici), buttons: kSecondaryButton);
      await tester.pumpAndSettle();
      expect(find.text('Odak süresi'), findsOneWidget);
      await tester.tap(find.text('45 dakika'));
      await tester.pumpAndSettle();
      expect(ayarlar.kayitlar, [('odak_suresi_dk', 45)]);
      expect(find.text('45:00'), findsOneWidget);
    });
  });

  group('Günün görevi', () {
    testWidgets('eklenti etkin değilse sorulur; Vazgeç ile açılmaz', (tester) async {
      await kur(tester);
      gununGoreviniAc(_ctx);
      await tester.pumpAndSettle();
      expect(find.textContaining('eklentisi etkin değil'), findsOneWidget);
      await tester.tap(find.text('Vazgeç'));
      await tester.pumpAndSettle();
      expect(find.textContaining('Günün Görevi:'), findsNothing);
      expect(ayarlar.kurulu, isEmpty);
    });

    testWidgets('Etkinleştir ile kurulur ve görev açılır; "Başka görev" değiştirir',
        (tester) async {
      await kur(tester);
      gununGoreviniAc(_ctx);
      await tester.pumpAndSettle();
      await tester.tap(find.text('Etkinleştir'));
      await tester.pumpAndSettle();
      expect(ayarlar.kurulu, contains(kEklentiGorev));
      expect(ui.toast, contains('etkinleştirildi'));
      final ilk = tester.widget<Text>(find.textContaining('Günün Görevi:')).data;
      await tester.tap(find.text('Başka görev'));
      await tester.pump();
      final ikinci = tester.widget<Text>(find.textContaining('Günün Görevi:')).data;
      expect(ikinci, isNot(ilk));
      // Listenin sonundan başa döner.
      for (var i = 0; i < kGunlukGorevler.length - 1; i++) {
        await tester.tap(find.text('Başka görev'));
        await tester.pump();
      }
      expect(tester.widget<Text>(find.textContaining('Günün Görevi:')).data, ilk);
      ui.dismissToast();
      await tester.tap(find.text('Kapat'));
      await tester.pumpAndSettle();
    });
  });

  group('Karalama defteri', () {
    testWidgets('yazılan not kısa süre sonra kaydedilir', (tester) async {
      ayarlar.kurulu.add(kEklentiKaralama);
      ayarlar.degerler['karalama_notlari'] = 'eski not';
      await kur(tester);
      karalamaDefteriniAc(_ctx);
      await tester.pumpAndSettle();
      expect(find.text('eski not'), findsOneWidget);
      await tester.enterText(find.byType(TextField), 'yeni not');
      await tester.pump();
      expect(find.text('Kaydediliyor…'), findsOneWidget);
      await tester.pump(const Duration(seconds: 1));
      expect(ayarlar.kayitlar.last, ('karalama_notlari', 'yeni not'));
      expect(find.text('Kaydedildi'), findsOneWidget);
      await tester.tap(find.text('Kapat'));
      await tester.pumpAndSettle();
    });

    testWidgets('hemen kapatılırsa bekleyen not yine kaydedilir', (tester) async {
      ayarlar.kurulu.add(kEklentiKaralama);
      await kur(tester);
      karalamaDefteriniAc(_ctx);
      await tester.pumpAndSettle();
      // Boş defterde "İmlece ekle" kapalıdır.
      expect(tester.widget<TextButton>(find.widgetWithText(TextButton, 'İmlece ekle')).onPressed,
          isNull);
      await tester.enterText(find.byType(TextField), 'son not');
      await tester.pump();
      await tester.tap(find.text('Kapat'));
      await tester.pumpAndSettle();
      expect(ayarlar.kayitlar.single, ('karalama_notlari', 'son not'));
    });
  });

  group('İmlece ekleme (parçacık / karalama)', () {
    testWidgets('satırın girintisine uyar, imleç \$0 yerine konur', (tester) async {
      await kur(tester);
      final c = TextEditingController.fromValue(const TextEditingValue(
          text: 'eğer x:\n    \nson', selection: TextSelection.collapsed(offset: 12)));
      ed.uiController = c;
      addTearDown(() => ed.uiController = null);
      imleceEkle(_ctx, 'döngü i için aralık(3):\n    \$0\nbitti');
      expect(c.text, 'eğer x:\n    döngü i için aralık(3):\n        \n    bitti\nson');
      expect(c.selection.baseOffset, 'eğer x:\n    döngü i için aralık(3):\n        '.length);
    });

    testWidgets('\$0 yoksa imleç sona; seçili metnin yerine geçer', (tester) async {
      await kur(tester);
      final c = TextEditingController.fromValue(const TextEditingValue(
          text: 'a = SEÇİLİ', selection: TextSelection(baseOffset: 4, extentOffset: 10)));
      ed.uiController = c;
      addTearDown(() => ed.uiController = null);
      imleceEkle(_ctx, '42');
      expect(c.text, 'a = 42');
      expect(c.selection.baseOffset, 6);
    });

    testWidgets('açık dosya yoksa bildirim', (tester) async {
      await kur(tester);
      ed.uiController = null;
      imleceEkle(_ctx, 'x');
      expect(ui.toast, 'Önce bir dosya aç.');
      ui.dismissToast();
    });
  });
}
