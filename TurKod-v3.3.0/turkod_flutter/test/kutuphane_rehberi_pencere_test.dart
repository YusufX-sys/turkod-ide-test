// Öğren → Kütüphane Rehberi penceresi (sahte arka uç; ağ yok).
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:turkod_ide/main.dart';

class _SahteRehber extends BackendService {
  final komutlar = <String>[];
  bool listeHatasi = false;

  static const _liste = [
    {
      'py': 'turtle',
      'ad': 'Kaplumbağa',
      'turkce_ad': 'kaplumbağa',
      'kategori': 'Çizim',
      'standart': true,
      'ozet': 'Ekrana çizim yapar',
      'turkce_adlar': ['kaplumbağa'],
    },
    {
      'py': 'chess',
      'ad': 'Satranç (python-chess)',
      'turkce_ad': 'satranç',
      'kategori': 'Oyun',
      'standart': false,
      'ozet': 'Satranç tahtası ve kurallar',
      'turkce_adlar': ['satranç'],
    },
  ];

  @override
  bool get isConnected => true;

  @override
  Future<Map<String, dynamic>> call(String command,
      [Map<String, dynamic> params = const {}]) async {
    komutlar.add('$command ${params['py'] ?? ''}'.trim());
    if (command == 'kutuphane_listesi') {
      if (listeHatasi) throw BackendException('bağlı değil');
      return {'ok': true, 'kutuphaneler': _liste};
    }
    if (command == 'kutuphane_ayrintisi') {
      if (params['py'] == 'chess') {
        return {'ok': false, 'hata': "'chess' adlı bir kütüphane rehberde yok."};
      }
      return {
        'ok': true,
        'py': 'turtle',
        'ad': 'Kaplumbağa',
        'turkce_ad': 'kaplumbağa',
        'kategori': 'Çizim',
        'standart': true,
        'ozet': 'Ekrana çizim yapar',
        'aciklama': 'Python: `forward` ile ilerler.\n- madde bir',
        'aciklama_turkod': 'TürKod: `ileri_git` ile ilerler.\n- madde bir',
        'ornek_python': 'import turtle',
        'ornek_turkod': 'içe_aktar kaplumbağa',
        'turkce_adlar': ['kaplumbağa', 'tosba'],
        'uyeler': [
          ['ileri_git', 'forward'],
          ['çember', 'circle'],
          ['yazı_yaz', 'write'],
        ],
        'metotlar': [
          ['renk', 'color'],
        ],
      };
    }
    return {'ok': true};
  }
}

void main() {
  late _SahteRehber b;

  Future<void> ac(WidgetTester tester, {Size boyut = const Size(1400, 1100)}) async {
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = boyut;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(Provider<BackendService>.value(
      value: b,
      child: MaterialApp(
        theme: AppThemeRegistry.build('Modern Koyu'),
        home: const Scaffold(body: Center(child: KutuphaneRehberi())),
      ),
    ));
    await tester.pumpAndSettle();
  }

  setUp(() => b = _SahteRehber());
  tearDown(() => b.dispose());

  testWidgets('liste yüklenir, ilk kütüphanenin ayrıntısı gösterilir', (tester) async {
    await ac(tester);
    expect(find.text('Kütüphane Rehberi'), findsOneWidget);
    expect(find.text('2 kütüphane'), findsOneWidget);
    expect(b.komutlar, ['kutuphane_listesi', 'kutuphane_ayrintisi turtle']);
    expect(find.text('Ekrana çizim yapar'), findsWidgets);
    expect(find.text('Python ile birlikte gelir'), findsOneWidget);
    expect(find.text('4 Türkçe karşılık'), findsOneWidget);
    expect(find.text('içe_aktar kaplumbağa'), findsWidgets);
    expect(find.text('Modül üyeleri', findRichText: true), findsNothing);
    expect(find.textContaining('Modül üyeleri (3)'), findsOneWidget);
    expect(find.textContaining('Nesne metotları (1)'), findsOneWidget);
    // Varsayılan TürKod: açıklama ve örnek Türkçe adlarla.
    expect(find.textContaining('ileri_git', findRichText: true), findsWidgets);
  });

  testWidgets('Python seçilince açıklama ve örnek Python adlarıyla', (tester) async {
    await ac(tester);
    await tester.tap(find.text('Python').first);
    await tester.pumpAndSettle();
    expect(find.text('import turtle'), findsOneWidget);
    expect(find.textContaining('forward ile ilerler', findRichText: true), findsWidgets);
  });

  testWidgets('arama Türkçe harfsiz yazımı tanır; eşleşme yoksa ileti', (tester) async {
    await ac(tester);
    final arama = find.widgetWithText(TextField, 'Kütüphane ara (ad, konu, Türkçe ad)…');
    await tester.enterText(arama, 'SATRANC');
    await tester.pumpAndSettle();
    expect(find.text('Satranç (python-chess)'), findsOneWidget);
    expect(find.text('Kaplumbağa'), findsWidgets); // sağdaki ayrıntı başlığı
    await tester.enterText(arama, 'böyle bir şey yok');
    await tester.pumpAndSettle();
    expect(find.text('Eşleşen kütüphane yok.'), findsOneWidget);
  });

  testWidgets('ayrıntı alınamazsa sunucunun iletisi; ayrıntı bir kez istenir',
      (tester) async {
    await ac(tester);
    await tester.tap(find.text('Satranç (python-chess)'));
    await tester.pumpAndSettle();
    expect(find.text("'chess' adlı bir kütüphane rehberde yok."), findsOneWidget);
    await tester.tap(find.text('Kaplumbağa').first);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Satranç (python-chess)'));
    await tester.pumpAndSettle();
    expect(b.komutlar.where((k) => k.startsWith('kutuphane_ayrintisi')).length, 2);
  });

  testWidgets('liste alınamazsa hata iletisi', (tester) async {
    b.listeHatasi = true;
    await ac(tester);
    expect(find.textContaining('Kütüphane listesi alınamadı: bağlı değil'), findsOneWidget);
  });

  testWidgets('üye araması: Python adıyla ve eşleşme yokken', (tester) async {
    await ac(tester);
    final arama = find.byKey(const ValueKey('kutuphane_uye_arama'));
    await tester.enterText(arama, 'circ');
    await tester.pumpAndSettle();
    expect(find.text('çember'), findsOneWidget);
    expect(find.text('ileri_git'), findsNothing);
    await tester.enterText(arama, 'zzz');
    await tester.pumpAndSettle();
    expect(find.text('Eşleşen ad yok.'), findsOneWidget);
  });

  testWidgets('üye araması da liste araması gibi Türkçe büyük harfi ve harfsiz yazımı tanır',
      (tester) async {
    await ac(tester);
    final arama = find.byKey(const ValueKey('kutuphane_uye_arama'));
    await tester.enterText(arama, 'İLERİ');
    await tester.pumpAndSettle();
    expect(find.text('ileri_git'), findsOneWidget, reason: '"İLERİ" -> ileri_git');
    // Büyük harf kilidi açıkken yazılan "YAZI" (I, ı'nın büyüğüdür).
    await tester.enterText(arama, 'YAZI');
    await tester.pumpAndSettle();
    expect(find.text('yazı_yaz'), findsOneWidget, reason: '"YAZI" -> yazı_yaz');
    await tester.enterText(arama, 'cember');
    await tester.pumpAndSettle();
    expect(find.text('çember'), findsOneWidget, reason: '"cember" -> çember');
  });
}
