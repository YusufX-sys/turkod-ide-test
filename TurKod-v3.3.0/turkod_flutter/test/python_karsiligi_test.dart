// Öğren → TYD: Python'da nasıl yazılır? penceresi (sahte arka uç; ağ yok).
import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:turkod_ide/main.dart';
import 'package:turkod_ide/python_karsiligi.dart';

const _tyd = '-- selam\n'
    'x = 5\n'
    'eğer x > 3:\n'
    '    yazdır "büyük"\n'
    'yazdır "bitti"\n';

const _python = '# selam\n'
    'x = 5\n'
    'if x > 3:\n'
    '    print("büyük")\n'
    '\n'
    'print("bitti")\n';

class _SahteArka extends BackendService {
  final istekler = <Map<String, dynamic>>[];
  Map<String, dynamic> yanit = {
    'basarili': true,
    'python': _python,
    'parcalar': [
      {'tyd': [2, 2], 'python': [2, 2]},
      {'tyd': [3, 4], 'python': [3, 4]},
      {'tyd': [4, 4], 'python': [4, 4]},
      {'tyd': [5, 5], 'python': [6, 6]},
    ],
    'notlar': ['Python\'da `eğer` yerine `if` yazılır.', 'yazdır, Python\'da `print(...)` olur.'],
    'hata': null,
  };
  bool bagliDegil = false;

  @override
  bool get isConnected => true;

  @override
  Future<Map<String, dynamic>> call(String command,
      [Map<String, dynamic> params = const {}]) async {
    istekler.add({'komut': command, ...params});
    if (bagliDegil) throw BackendException('bağlı değil');
    return yanit;
  }
}

void main() {
  late _SahteArka b;
  String? acilan;

  Future<void> ac(WidgetTester tester, {String? dosya = 'C:/oyun/selam.tyd'}) async {
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(1400, 1000);
    addTearDown(tester.view.reset);
    await tester.pumpWidget(Provider<BackendService>.value(
      value: b,
      child: MaterialApp(
        theme: AppThemeRegistry.build('Modern Koyu'),
        home: Scaffold(
          body: PythonKarsiligiPenceresi(
            kod: _tyd,
            dosya: dosya,
            pythonAc: (py) async => acilan = py,
          ),
        ),
      ),
    ));
    await tester.pumpAndSettle();
  }

  bool vurgulu(WidgetTester tester, String anahtar) =>
      tester.widget<PythonKarsiligiSatiri>(find.byKey(ValueKey(anahtar))).vurgulu;

  double ust(WidgetTester tester, String anahtar) =>
      tester.getTopLeft(find.byKey(ValueKey(anahtar))).dy;

  setUp(() {
    b = _SahteArka();
    acilan = null;
  });
  tearDown(() => b.dispose());

  testWidgets('arka uca kod ve dosya gider; iki sütun ve renkli Python görünür', (tester) async {
    await ac(tester);
    expect(b.istekler, [
      {'komut': 'tyd_python_karsiligi', 'kod': _tyd, 'dosya': 'C:/oyun/selam.tyd'}
    ]);
    expect(find.text("Python'da nasıl yazılır?"), findsOneWidget);
    expect(find.text('TYD (senin kodun)'), findsOneWidget);
    expect(find.text('Python'), findsOneWidget);
    expect(find.text('    print("büyük")', findRichText: true), findsOneWidget);
    expect(find.text('eğer x > 3:', findRichText: true), findsOneWidget);
    // Python anahtar sözcüğü renklendirilir.
    final satir = tester.widget<PythonKarsiligiSatiri>(find.byKey(const ValueKey('pk.py.3')));
    final ifSpan = satir.spanlar.firstWhere((s) => s.text == 'if');
    expect(ifSpan.style?.fontWeight, FontWeight.w600);
    expect(find.byType(CircularProgressIndicator), findsNothing);
  });

  testWidgets('kaydedilmemiş sekmede dosya null gider', (tester) async {
    await ac(tester, dosya: null);
    expect(b.istekler.single['dosya'], isNull);
    expect(b.istekler.single.containsKey('dosya'), isTrue);
  });

  testWidgets('eşleşen satırlar aynı hizada; Python fazla satırına TYD tarafında boşluk', (tester) async {
    await ac(tester);
    for (final (t, p) in [(1, 1), (2, 2), (3, 3), (4, 4), (5, 6)]) {
      expect(ust(tester, 'pk.tyd.$t'), ust(tester, 'pk.py.$p'), reason: 'TYD $t ↔ Python $p');
    }
    // Python'un 5. satırı (boş) TYD'de karşılıksız: TYD 5. satır bir satır aşağıda.
    expect(ust(tester, 'pk.tyd.5') - ust(tester, 'pk.tyd.4'), PythonKarsiligiSatiri.yukseklik * 2);
    expect(find.byType(PythonKarsiligiSatiri), findsNWidgets(12)); // 6 sıra × 2 sütun
  });

  testWidgets('tıklanan satırın en içteki parçası iki tarafta vurgulanır', (tester) async {
    await ac(tester);
    expect(vurgulu(tester, 'pk.tyd.4'), isFalse);
    await tester.tap(find.byKey(const ValueKey('pk.tyd.4')));
    await tester.pump();
    expect(vurgulu(tester, 'pk.tyd.4'), isTrue);
    expect(vurgulu(tester, 'pk.py.4'), isTrue);
    expect(vurgulu(tester, 'pk.tyd.3'), isFalse, reason: 'en içteki parça: yalnızca 4. satır');
    expect(vurgulu(tester, 'pk.py.3'), isFalse);

    // Python tarafında "if" satırı: eğer bloğunun tamamı (3-4) vurgulanır.
    await tester.tap(find.byKey(const ValueKey('pk.py.3')));
    await tester.pump();
    for (final k in ['pk.tyd.3', 'pk.tyd.4', 'pk.py.3', 'pk.py.4']) {
      expect(vurgulu(tester, k), isTrue, reason: k);
    }
    expect(vurgulu(tester, 'pk.py.6'), isFalse);

    // Aynı satıra yeniden tıklayınca vurgu kalkar.
    await tester.tap(find.byKey(const ValueKey('pk.py.3')));
    await tester.pump();
    expect(vurgulu(tester, 'pk.tyd.3'), isFalse);
  });

  testWidgets('fare üstüne gelince karşılığı vurgulanır, çıkınca söner', (tester) async {
    await ac(tester);
    final fare = await tester.createGesture(kind: PointerDeviceKind.mouse);
    await fare.addPointer(location: Offset.zero);
    addTearDown(fare.removePointer);
    await fare.moveTo(tester.getCenter(find.byKey(const ValueKey('pk.tyd.5'))));
    await tester.pump();
    expect(vurgulu(tester, 'pk.tyd.5'), isTrue);
    expect(vurgulu(tester, 'pk.py.6'), isTrue);
    expect(vurgulu(tester, 'pk.py.5'), isFalse);
    await fare.moveTo(tester.getCenter(find.text("Python'da nasıl yazılır?")));
    await tester.pump();
    expect(vurgulu(tester, 'pk.py.6'), isFalse);
  });

  testWidgets('Kodi\'nin notları kutusu', (tester) async {
    await ac(tester);
    expect(find.byKey(const ValueKey('pk.notlar')), findsOneWidget);
    expect(find.text("Kodi'nin notları"), findsOneWidget);
    expect(find.textContaining('yerine', findRichText: true), findsWidgets);
    expect(find.textContaining('print(...)', findRichText: true), findsWidgets);
  });

  testWidgets('not yoksa not kutusu da yok', (tester) async {
    b.yanit = {...b.yanit, 'notlar': []};
    await ac(tester);
    expect(find.byKey(const ValueKey('pk.notlar')), findsNothing);
  });

  testWidgets('kodda hata varsa ileti gösterilir, düğmeler kapalı', (tester) async {
    b.yanit = {
      'basarili': false,
      'python': '',
      'parcalar': [],
      'notlar': [],
      'hata': '3. satır: "eğer" satırının sonunda ":" olmalı',
    };
    await ac(tester);
    expect(find.byKey(const ValueKey('pk.hata')), findsOneWidget);
    expect(find.text("Bu kodu Python'a çeviremedim"), findsOneWidget);
    expect(find.text('3. satır: "eğer" satırının sonunda ":" olmalı'), findsOneWidget);
    expect(find.byType(PythonKarsiligiSatiri), findsNothing);
    final kopyala = tester.widget<ButtonStyleButton>(find.byKey(const ValueKey('pk.kopyala')));
    expect(kopyala.onPressed, isNull);
    final dosyaAc = tester.widget<ButtonStyleButton>(find.byKey(const ValueKey('pk.dosya_ac')));
    expect(dosyaAc.onPressed, isNull);
  });

  testWidgets('arka uç yanıt vermezse anlaşılır ileti', (tester) async {
    b.bagliDegil = true;
    await ac(tester);
    expect(find.text('Python karşılığı alınamadı: bağlı değil'), findsOneWidget);
  });

  testWidgets('Kopyala Python metnini panoya koyar', (tester) async {
    String? pano;
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(SystemChannels.platform,
        (call) async {
      if (call.method == 'Clipboard.setData') {
        pano = (call.arguments as Map)['text'] as String?;
      }
      return null;
    });
    addTearDown(() => tester.binding.defaultBinaryMessenger
        .setMockMethodCallHandler(SystemChannels.platform, null));
    await ac(tester);
    await tester.tap(find.byKey(const ValueKey('pk.kopyala')));
    await tester.pump();
    expect(pano, _python);
    expect(find.text('Kopyalandı!'), findsOneWidget);
    await tester.pump(const Duration(seconds: 3));
    expect(find.text('Kopyala'), findsOneWidget);
  });

  testWidgets('Python dosyası olarak aç: Python metni yeni sekmeye gider', (tester) async {
    await ac(tester);
    await tester.tap(find.byKey(const ValueKey('pk.dosya_ac')));
    await tester.pumpAndSettle();
    expect(acilan, _python);
  });

  group('saf mantık', () {
    test('satirlariHizala: parçasız iki metin üstten yan yana', () {
      final h = satirlariHizala(2, 3, const []);
      expect(h.tyd, [1, 2, null]);
      expect(h.python, [1, 2, 3]);
    });

    test('satirlariHizala: Python başına eklenen satırlar (import) TYD tarafında boşluk', () {
      final h = satirlariHizala(2, 4, const [PythonParcasi(1, 1, 3, 3), PythonParcasi(2, 2, 4, 4)]);
      expect(h.tyd, [null, null, 1, 2]);
      expect(h.python, [1, 2, 3, 4]);
    });

    test('satirlariHizala: TYD uzun, Python kısa; bozuk sıralı parça yok sayılır', () {
      final h = satirlariHizala(3, 2, const [
        PythonParcasi(1, 2, 1, 1),
        PythonParcasi(3, 3, 2, 2),
        PythonParcasi(3, 3, 1, 1), // sırayı bozan parça
      ]);
      expect(h.tyd, [1, 2, 3]);
      expect(h.python, [1, null, 2]);
    });

    test('satirlariHizala: araya giren Python satırları; başlangıç hizası bitişten önemli', () {
      // TYD 2 → Python 4 (Python 2-3 yardımcı satırlar); A'nın bitişi (2,2) ile
      // B'nin başı (2,4) çatışır: baş kazanır.
      final h = satirlariHizala(2, 4, const [PythonParcasi(1, 1, 1, 1), PythonParcasi(2, 2, 4, 4)]);
      expect(h.tyd, [1, null, null, 2]);
      expect(h.python, [1, 2, 3, 4]);
    });

    test('enIcParca en kısa parçayı seçer', () {
      const ps = [PythonParcasi(1, 5, 1, 6), PythonParcasi(2, 2, 2, 3)];
      expect(enIcParca(ps, 2, tyd: true), 1);
      expect(enIcParca(ps, 4, tyd: true), 0);
      expect(enIcParca(ps, 9, tyd: true), isNull);
      expect(enIcParca(ps, 6, tyd: false), 0);
    });

    test('PythonParcasi.jsondan bozuk girdiyi atar', () {
      expect(PythonParcasi.jsondan({'tyd': [1, 2], 'python': [3, 4]})?.pySon, 4);
      expect(PythonParcasi.jsondan({'tyd': [2, 1], 'python': [3, 4]}), isNull);
      expect(PythonParcasi.jsondan({'tyd': [1], 'python': [3, 4]}), isNull);
      expect(PythonParcasi.jsondan('x'), isNull);
    });

    test('pythonKarsiligiVarMi yalnızca .tyd', () {
      expect(pythonKarsiligiVarMi('a/b/Oyun.TYD'), isTrue);
      expect(pythonKarsiligiVarMi('untitled:Adsız-2.tyd'), isTrue);
      expect(pythonKarsiligiVarMi('a.py'), isFalse);
      expect(pythonKarsiligiVarMi(null), isFalse);
    });

    test('pythonSpanlar: anahtar, yazı, not, sayı', () {
      const base = TextStyle();
      final s = pythonSpanlar('if x > 3:  # not', AppSyntaxPalette.fallback, base);
      expect(s.map((e) => e.text).join(), 'if x > 3:  # not');
      expect(s.firstWhere((e) => e.text == 'if').style?.color, AppSyntaxPalette.fallback.keyword);
      expect(s.firstWhere((e) => e.text == '3').style?.color, AppSyntaxPalette.fallback.number);
      expect(s.firstWhere((e) => e.text == '# not').style?.color, AppSyntaxPalette.fallback.comment);
      final y = pythonSpanlar('print(f"a{b}")', AppSyntaxPalette.fallback, base);
      expect(y.firstWhere((e) => e.text == 'f"a{b}"').style?.color, AppSyntaxPalette.fallback.string);
    });
  });
}
