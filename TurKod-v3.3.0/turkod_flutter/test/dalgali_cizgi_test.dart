import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:turkod_ide/main.dart';

/// Hatalı satırın kırmızı dalgalı çizgisi: hata düzelince ekrandan silinmeli.
/// Not: 2026-12-22'de çalışan programda görülen "çizgi kalıyor" hatası burada tekrarlanamadı
/// (test ortamı satırları kendiliğinden yeniden çiziyor); düzeltme canlı programda denendi.
class _SahteArka extends BackendService {
  @override
  bool get isConnected => true;

  @override
  Future<Map<String, dynamic>> call(String command,
      [Map<String, dynamic> params = const {}]) async {
    if (command != 'syntax_kontrol') return {};
    final hatali = (params['kod'] as String).contains('> 30\n');
    return {
      'basarili': !hatali,
      'hatalar': [
        if (hatali)
          {
            'satir': 2,
            'sutun': 12,
            'mesaj': ': eksik',
            'oneriler': [
              {
                'aralik': [2, 1, 2, 15],
                'metin': 'eğer sayı > 30:',
                'aciklama': 'a'
              }
            ],
          },
      ],
      'uyarilar': [],
    };
  }
}

late BuildContext _ctx;

/// Editördeki "redAccent" piksellerinin sayısı.
Future<int> _kirmizi(WidgetTester t, GlobalKey anahtar) async {
  final sinir =
      anahtar.currentContext!.findRenderObject()! as RenderRepaintBoundary;
  final veri = await t.runAsync(() async {
    final resim = await sinir.toImage();
    return resim.toByteData(format: ui.ImageByteFormat.rawRgba);
  });
  final Uint8List b = veri!.buffer.asUint8List();
  var sayi = 0;
  for (var i = 0; i < b.length; i += 4) {
    if (b[i] > 200 && b[i + 1] < 130 && b[i + 2] < 130) sayi++;
  }
  return sayi;
}

void main() {
  testWidgets('hata düzelince dalgalı çizgi silinir', (t) async {
    await t.binding.setSurfaceSize(const Size(900, 500));
    final b = _SahteArka();
    final anahtar = GlobalKey();
    await t.pumpWidget(MultiProvider(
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
          body: RepaintBoundary(
            key: anahtar,
            child: Builder(builder: (c) {
              _ctx = c;
              return const CodeEditor();
            }),
          ),
        ),
      ),
    ));
    final ed = _ctx.read<EditorProvider>();
    await ed.createUntitled(name: 'dene.tyd', content: '');
    Future<void> yaz(String kod) async {
      ed.replaceActiveContent(kod);
      for (var i = 0; i < 5; i++) {
        await t.pump(const Duration(milliseconds: 500));
      }
    }

    await yaz('sayı = 1\neğer sayı > 30:\n    yazdır sayı\n');
    final temiz = await _kirmizi(t, anahtar);
    await yaz('sayı = 1\neğer sayı > 30\n    yazdır sayı\n');
    expect(_ctx.read<UiProvider>().sorunlar, hasLength(1));
    expect(await _kirmizi(t, anahtar), greaterThan(temiz));
    onarimiUygula(_ctx, _ctx.read<UiProvider>().sorunlar.single.onarim!);
    for (var i = 0; i < 5; i++) {
      await t.pump(const Duration(milliseconds: 500));
    }
    expect(ed.activeContent.value, 'sayı = 1\neğer sayı > 30:\n    yazdır sayı\n');
    expect(_ctx.read<UiProvider>().sorunlar, isEmpty);
    expect(await _kirmizi(t, anahtar), temiz);

    await t.pumpWidget(const SizedBox());
    await t.pump(const Duration(seconds: 60));
    await t.binding.setSurfaceSize(null);
  });
}
