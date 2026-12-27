// seçim, kaydırıcı, ilerleme, tablo, sekmeler, menü, ileti, tarih_seç. Aynı adımlar yorumlayıcıda ve
// Dart'a derlenmiş programda denenir; Python yolu tests/tyd/test_pencere_ogeleri.py'dedir (örnekleri
// de o üretir: python tests/tyd/test_pencere_ogeleri.py yenile).
import 'dart:convert';
import 'dart:io';
import 'dart:math' as math;

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tyd_oynatici/cizici.dart';
import 'package:tyd_oynatici/ekran.dart';
import 'package:tyd_oynatici/hazir_kitapliklar.dart';
import 'package:tyd_oynatici/sunucu.dart';
import 'package:tyd_oynatici/yorumlayici.dart';

import 'derlenmis_ogeler.dart' as derlenmis;

import 'ayri_kaynak.dart';

final Map ornekler = jsonDecode(File('test/ogeler_ornekleri.json').readAsStringSync()) as Map;

typedef Deger = Object? Function(String ad);

Future<void> _goster(WidgetTester t, EkranKaynagi k, Size boyut) async {
  t.view.physicalSize = boyut;
  t.view.devicePixelRatio = 1;
  addTearDown(t.view.reset);
  await t.pumpWidget(MaterialApp(
      home: denenenPencere(kaynak: k, dizin: '.', hataBildir: (h) => fail('Ekran hatası: $h'))));
  await t.pump();
}

Future<Yorumlayici> _ac(WidgetTester t, String ad, {Size boyut = const Size(420, 1000)}) async {
  tydHazirKitapliklariKur();
  final ir = ornekler['programlar'][ad] as Map;
  final y = Yorumlayici(ir['program'] as List, cikti: (_) {})..calistir(ir['govde'] as List);
  await _goster(t, YorumlayiciEkrani(y), boyut);
  return y;
}

Future<void> _tus(WidgetTester t, LogicalKeyboardKey k, {LogicalKeyboardKey? basili}) async {
  if (basili != null) await t.sendKeyDownEvent(basili);
  await t.sendKeyEvent(k);
  if (basili != null) await t.sendKeyUpEvent(basili);
  await t.pumpAndSettle();
}

Future<void> _dokun(WidgetTester t, Finder f) async {
  await t.ensureVisible(f);
  await t.tap(f);
  await t.pumpAndSettle();
}

Finder _slider(int i) => find.byType(Slider).at(i);

void main() {
  for (final (yol, ac) in <(String, Future<Deger> Function(WidgetTester))>[
    ('yorumlayıcı', (t) async {
      final y = await _ac(t, 'hepsi');
      return (ad) => y.program[ad];
    }),
    ('derlenmiş', (t) async {
      await _goster(t, derlenmis.derlenmisEkran(), const Size(420, 1000));
      return derlenmis.derlenmisDeger;
    }),
  ]) {
    group(yol, () {
      testWidgets('seçim: seçilen kendi türüyle değere gider', (t) async {
        final d = await ac(t);
        await _dokun(t, find.text('Şehir'));
        await _dokun(t, find.text('İzmir'));
        expect(d('şehir'), 'İzmir');
        expect(find.text('son: şehir İzmir'), findsOneWidget);
        await _dokun(t, find.text('7'));
        await _dokun(t, find.text('9').last);
        expect(d('yaş'), 9);
        expect(find.text('seneye 10'), findsOneWidget);
      });

      testWidgets('kaydırıcı adım adım, ondalık artıksız', (t) async {
        final d = await ac(t);
        await t.ensureVisible(_slider(0));
        await t.tapAt(t.getCenter(_slider(0)));
        await t.pumpAndSettle();
        expect(d('ses'), 50);
        expect(find.text('son: ses 50'), findsOneWidget);
        expect(find.text('%50'), findsOneWidget);
        final r = t.getRect(_slider(1));
        for (var x = r.left + 2; x < r.right; x += 9) {
          await t.tapAt(Offset(x, r.center.dy));
          await t.pump();
        }
        await t.pumpAndSettle();
        expect(find.text('1'), findsWidgets);
      });

      testWidgets('tabloda satıra dokunmak, menü ve ileti kutusu', (t) async {
        final d = await ac(t);
        await _dokun(t, find.text('Ali'));
        expect(d('sıra'), 2);
        expect(find.text('son: Ali'), findsOneWidget);
        await _dokun(t, find.text('Dosya'));
        await _dokun(t, find.text('Sil'));
        expect(d('açık'), true);
        expect(find.text('Ali silinecek.'), findsOneWidget);
        await _dokun(t, find.text('Sil'));
        expect((d('açık'), d('sıra')), (false, 0));
        expect(find.text('Ali silinecek.'), findsNothing);
        expect(find.text('2014'), findsNothing);
      });

      testWidgets('sekme, bağlı değeri değiştirir', (t) async {
        final d = await ac(t);
        await _dokun(t, find.text('İki'));
        expect(d('sayfa'), 2);
        expect(find.text('ikinci sayfa'), findsOneWidget);
        expect(find.text('birinci sayfa'), findsNothing);
      });

      testWidgets('tarih_seç: takvimden gün', (t) async {
        final d = await ac(t);
        await _dokun(t, find.text('05.01.2026'));
        expect(find.text('Ocak 2026'), findsOneWidget);
        await _dokun(t, find.byTooltip('Sonraki ay'));
        await _dokun(t, find.text('14'));
        expect(d('gün'), '14.02.2026');
        expect(find.text('Şubat 2026'), findsNothing);
      });

      testWidgets('kısayol, hiçbir şey odakta değilken', (t) async {
        await ac(t);
        await _tus(t, LogicalKeyboardKey.keyN, basili: LogicalKeyboardKey.controlLeft);
        expect(find.text('son: yeni'), findsOneWidget);
      });
    });
  }

  test('tablolar Python ile aynı', () {
    for (final e in (ornekler['tablolar'] as Map).entries) {
      final ir = e.value['program'] as Map, beklenen = e.value['beklenen'] as Map;
      final y = Yorumlayici(ir['program'] as List)..calistir(ir['govde'] as List);
      Object? sonuc;
      try {
        final v = tabloVerisi(y.program['satırlar'], y.program['başlıklar']);
        sonuc = {'basliklar': v.basliklar, 'sayilar': v.sayilar, 'satirlar': v.satirlar};
      } on TydHata catch (h) {
        sonuc = {'hata': h.mesaj};
      }
      expect(jsonDecode(jsonEncode(sonuc)), beklenen, reason: e.key as String);
    }
  });

  group('Python ekranı', () {
    testWidgets('değerler Python\'a gider', (t) async {
      final giden = <Map>[];
      await _goster(t, UzakEkran(ornekler['python'] as Map, giden.add), const Size(420, 1000));
      expect(find.text('Can'), findsOneWidget);
      await _dokun(t, find.text('Şehir'));
      await _dokun(t, find.text('Van'));
      expect(giden.map((m) => m['deger'] ?? m['ad']), ['Van', 'değişince']);
      giden.clear();
      await _dokun(t, find.text('Can'));
      expect(giden.map((m) => m['deger'] ?? m['ad']), [3, 'tıklanınca']);
      giden.clear();
      // Yeni ekran gelene kadar kaydırıcı gönderilen değerde durur.
      await t.tapAt(t.getCenter(_slider(0)));
      await t.pumpAndSettle();
      expect(giden.first['deger'], 50);
      expect(find.text('50'), findsOneWidget);
      expect(t.takeException(), isNull);
    });

    testWidgets('ileti kutusu kapanınca yanlış gönderir', (t) async {
      final giden = <Map>[];
      await _goster(t, UzakEkran(ornekler['python_ileti'] as Map, giden.add), const Size(420, 1000));
      expect(find.text('Silinsin mi?'), findsOneWidget);
      await _tus(t, LogicalKeyboardKey.escape);
      expect(giden.first['deger'], false);
    });
  });

  testWidgets('uzun seçenekler telefonda ekrandan taşmaz', (t) async {
    await _ac(t, 'uzun_yazilar', boyut: const Size(320, 800));
    await _dokun(t, find.text('Dosya'));
    var r = t.getRect(find.byType(MenuItemButton));
    expect((r.left >= 0, r.right <= 320), (true, true), reason: '$r');
    await _tus(t, LogicalKeyboardKey.escape);
    await _dokun(t, find.text('Seç').first);
    r = t.getRect(find.byType(MenuItemButton).first);
    expect((r.left >= 0, r.right <= 320), (true, true), reason: '$r');
    expect(t.takeException(), isNull);
  });

  testWidgets('milyonlarca adımlı kaydırıcıda adımların izi tek tek çizilmez', (t) async {
    final y = await _ac(t, 'cok_adimli');
    final sekil = SliderTheme.of(t.element(find.byType(Slider))).tickMarkShape!;
    expect(sekil.getPreferredSize(sliderTheme: const SliderThemeData(), isEnabled: true).width,
        greaterThan(0));                         // 0 olunca Flutter bütün adımları dolaşır
    await t.tapAt(t.getCenter(_slider(0)));
    await t.pumpAndSettle();
    expect(y.program['s'], 2500000);
  });

  testWidgets('sayı olmayan sınır Türkçe söylenir', (t) async {
    final ir = ornekler['programlar']['yanlis_sinir'] as Map;
    final y = Yorumlayici(ir['program'] as List, cikti: (_) {})..calistir(ir['govde'] as List);
    final hatalar = <TydHata>[];
    await t.pumpWidget(MaterialApp(
        home: TydPencere(kaynak: YorumlayiciEkrani(y), dizin: '.', hataBildir: hatalar.add)));
    expect([for (final h in hatalar) (h.satir, h.mesaj)],
        [(4, '"en_çok" ayarı sayı ister; burada yazı var.')]);
  });

  testWidgets('çok büyük tam sayı: ölçü olur, etikette bütün basamaklarıyla kalır', (t) async {
    await _ac(t, 'dev_sayi');
    expect(t.takeException(), isNull);
    expect(find.text('9007199254740993'), findsNWidgets(3));     // etiket, ipucu, başlık
    expect(find.text('%100'), findsOneWidget);
    expect([for (final s in t.widgetList<Slider>(find.byType(Slider))) s.value], [10, 5]);
    await t.pump(const Duration(seconds: 5));
    expect(find.text('6'), findsNothing);                        // süre taşıp hemen dolmadı
    await t.pumpWidget(const SizedBox());
  });

  testWidgets('ayardaki yanlış türün adı programın ayrı çalıştığı yolda da doğrudur', (t) async {
    final ir = ornekler['programlar']['liste_sinir'] as Map;
    final y = Yorumlayici(ir['program'] as List, cikti: (_) {})..calistir(ir['govde'] as List);
    final hatalar = <String>[];
    await t.pumpWidget(MaterialApp(
        home: denenenPencere(
            kaynak: YorumlayiciEkrani(y), dizin: '.', hataBildir: (h) => hatalar.add(h.mesaj))));
    expect(hatalar, ['"en_çok" ayarı sayı ister; burada liste var.']);
  });

  group('durum korunur', () {
    testWidgets('uzun tablo: kaydırma yeri yeniden çizimde kalır, bütün satırlar çizilmez', (t) async {
      await _ac(t, 'uzun_tablo', boyut: const Size(420, 700));
      expect(find.text('Satır 199'), findsNothing);
      await t.drag(find.text('Satır 3'), const Offset(0, -600));
      await t.pumpAndSettle();
      expect(find.text('Satır 3'), findsNothing);
      final konum = t.getTopLeft(find.text('Satır 16'));
      await _dokun(t, find.text('Artır'));
      expect(find.text('sayaç 1'), findsOneWidget);
      expect(t.getTopLeft(find.text('Satır 16')), konum);
    });

    testWidgets('bağsız sekmeler: üstüne öğe gelince açık sekme kalır; kapalı sekme açılmaz', (t) async {
      await _ac(t, 'bagsiz_sekme');
      await _dokun(t, find.text('Kapalı'));
      expect(find.text('a içi'), findsOneWidget);
      await _dokun(t, find.text('B'));
      await _dokun(t, find.text('Artır'));
      expect(find.text('üstte yeni'), findsOneWidget);
      expect(find.text('b içi 1'), findsOneWidget);
    });

    testWidgets('açık listede ve sekmede klavye odağı kalır', (t) async {
      await _ac(t, 'bagsiz_sekme');
      await _dokun(t, find.text('A'));
      await _tus(t, LogicalKeyboardKey.arrowRight);
      expect(find.text('b içi 0'), findsOneWidget);
      await _tus(t, LogicalKeyboardKey.arrowLeft);
      expect(find.text('a içi'), findsOneWidget);
    });
  });

  group('klavye', () {
    testWidgets('seçim: aç, oklarla gez, seç, odak kutuya döner', (t) async {
      final y = await _ac(t, 'uzun_secim');
      await _tus(t, LogicalKeyboardKey.tab);
      await _tus(t, LogicalKeyboardKey.enter);
      expect(find.text('60'), findsWidgets);
      expect(t.getRect(find.text('60').last).bottom, lessThan(1000));    // seçili satır görünür
      await _tus(t, LogicalKeyboardKey.arrowDown);
      await _tus(t, LogicalKeyboardKey.enter);
      expect(y.program['s'], 61);
      await _tus(t, LogicalKeyboardKey.space);
      await _tus(t, LogicalKeyboardKey.escape);
      expect(find.text('62'), findsNothing);
      await _tus(t, LogicalKeyboardKey.arrowDown);
      expect(find.text('62'), findsOneWidget);
    });

    testWidgets('menü çubuğu: Tab ile gelinir, oklar gezer, kapanınca odak çubuğa döner', (t) async {
      final y = await _ac(t, 'uzun_yazilar');
      await _tus(t, LogicalKeyboardKey.tab);
      await _tus(t, LogicalKeyboardKey.arrowDown);
      expect(find.textContaining('Bütün kayıtları'), findsOneWidget);
      await _tus(t, LogicalKeyboardKey.escape);
      expect(find.textContaining('Bütün kayıtları'), findsNothing);
      await _tus(t, LogicalKeyboardKey.arrowRight);         // içi boş menü atlanır
      await _tus(t, LogicalKeyboardKey.enter);
      expect(find.text('Hakkında'), findsOneWidget);
      await _tus(t, LogicalKeyboardKey.enter);
      expect(y.program['s'], 'b');
      expect(find.text('Hakkında'), findsNothing);
      await _tus(t, LogicalKeyboardKey.enter);
      expect(find.text('Hakkında'), findsOneWidget);
      await _tus(t, LogicalKeyboardKey.escape);
      await _tus(t, LogicalKeyboardKey.tab);                // çubuk tek duraktır: sıradaki açılır liste
      await _tus(t, LogicalKeyboardKey.enter);
      expect(find.textContaining('Telefonun ekranına'), findsOneWidget);
    });

    testWidgets('menüden açılan ileti kutusu odağı alır', (t) async {
      final y = await _ac(t, 'hepsi');
      y.program['sıra'] = 2;
      await _tus(t, LogicalKeyboardKey.keyN, basili: LogicalKeyboardKey.controlLeft);
      await _tus(t, LogicalKeyboardKey.tab);
      await _tus(t, LogicalKeyboardKey.enter);
      await _tus(t, LogicalKeyboardKey.arrowDown);
      await _tus(t, LogicalKeyboardKey.enter);
      expect(y.program['açık'], true);
      expect(find.text('Ali silinecek.'), findsOneWidget);
      await _tus(t, LogicalKeyboardKey.escape);     // odak kutuda değilse Esc onu kapatmaz
      expect(y.program['açık'], false);
    });

    testWidgets('tablo: oklar satır gezer, Enter dokunur, End sona gider', (t) async {
      final y = await _ac(t, 'hepsi');
      await _dokun(t, find.text('Ece'));
      await _tus(t, LogicalKeyboardKey.arrowDown);
      expect(y.program['sıra'], 1);
      await _tus(t, LogicalKeyboardKey.enter);
      expect(y.program['sıra'], 2);
      await _tus(t, LogicalKeyboardKey.end);
      await _tus(t, LogicalKeyboardKey.space);
      expect(y.program['sıra'], 3);
    });

    testWidgets('kaydırıcı: ok bir adım', (t) async {
      final y = await _ac(t, 'hepsi');
      await t.ensureVisible(_slider(0));
      await t.tapAt(t.getCenter(_slider(0)));
      await t.pumpAndSettle();
      for (var i = 0; i < 12 && y.program['ses'] == 50; i++) {
        await _tus(t, LogicalKeyboardKey.arrowRight);
        if (y.program['ses'] == 50) await _tus(t, LogicalKeyboardKey.tab);
      }
      expect(y.program['ses'], 55);
    });

    testWidgets('takvim: oklar, PageDown, Enter; eski yazının biçimi korunur', (t) async {
      final y = await _ac(t, 'tarih_iso');
      await _tus(t, LogicalKeyboardKey.tab);
      await _tus(t, LogicalKeyboardKey.enter);
      await _tus(t, LogicalKeyboardKey.pageDown);
      expect(find.text('Şubat 2026'), findsOneWidget);
      await _tus(t, LogicalKeyboardKey.arrowLeft);
      await _tus(t, LogicalKeyboardKey.enter);
      expect(y.program['g'], '2026-02-27');
    });

    testWidgets('kullan tarih\'in günü yine öyle bir gün olur', (t) async {
      final y = await _ac(t, 'tarih_zaman');
      await _tus(t, LogicalKeyboardKey.tab);
      await _tus(t, LogicalKeyboardKey.enter);
      await _tus(t, LogicalKeyboardKey.arrowRight);
      await _tus(t, LogicalKeyboardKey.arrowRight);
      await _tus(t, LogicalKeyboardKey.enter);
      expect(yaziya(y.program['g']), '07.01.2026 14:30');
      expect(find.text('Çarşamba 14'), findsOneWidget);
    });

    testWidgets('ileti: arkadakine ulaşılmaz, kısayollar kutunundur, kapanınca odak döner', (t) async {
      final y = await _ac(t, 'ic_ice');
      expect(find.text('Bir'), findsOneWidget);
      await t.tap(find.text('Yeniden'), warnIfMissed: false);
      await _tus(t, LogicalKeyboardKey.keyS, basili: LogicalKeyboardKey.controlLeft);
      expect(y.program['m'], 0);
      await _tus(t, LogicalKeyboardKey.f5);
      expect(find.text('içerideki'), findsOneWidget);
      for (var i = 0; i < 6; i++) {
        await _tus(t, LogicalKeyboardKey.tab);
        expect(
            FocusManager.instance.primaryFocus!.context!.findAncestorWidgetOfExactType<TextField>(),
            isNull);
      }
      await _tus(t, LogicalKeyboardKey.escape);
      expect(find.text('içerideki'), findsNothing);
      expect(find.text('Bir'), findsOneWidget);
      await _tus(t, LogicalKeyboardKey.escape);
      expect(find.text('Bir'), findsNothing);
      await _tus(t, LogicalKeyboardKey.keyS, basili: LogicalKeyboardKey.controlLeft);
      expect(y.program['m'], 1);
      await t.tap(find.byType(TextField));
      await t.pump();
      final odak = FocusManager.instance.primaryFocus;
      y.program['bir'] = true;
      await _tus(t, LogicalKeyboardKey.keyS, basili: LogicalKeyboardKey.controlLeft);
      expect((y.program['m'], find.text('Bir').evaluate().length), (2, 1));
      await _tus(t, LogicalKeyboardKey.escape);
      expect(FocusManager.instance.primaryFocus, odak);
    });

    testWidgets('önizleme panelinde odak başka yerdeyken kısayol çalışmaz', (t) async {
      final ir = ornekler['programlar']['hepsi'] as Map;
      final y = Yorumlayici(ir['program'] as List)..calistir(ir['govde'] as List);
      await t.pumpWidget(MaterialApp(
          home: Material(
              child: Column(children: [
        const TextField(autofocus: true),
        Expanded(
            child: denenenPencere(
                kaynak: YorumlayiciEkrani(y), dizin: '.', panelde: true, hataBildir: (_) {})),
      ]))));
      await t.pump();
      await _tus(t, LogicalKeyboardKey.keyN, basili: LogicalKeyboardKey.controlLeft);
      expect(y.program['son'], '');
    });

    test('kısayol yazısı: macOS\'ta Cmd', () {
      expect('${Kisayol.coz('ctrl+shift+s')}', 'Ctrl+Shift+S');
      debugDefaultTargetPlatformOverride = TargetPlatform.macOS;
      expect('${Kisayol.coz('Ctrl+N')}', 'Cmd+N');
      debugDefaultTargetPlatformOverride = null;
      expect(() => Kisayol.coz('N'), throwsA(isA<TydHata>()));
      expect(() => Kisayol.coz('Alt+N'), throwsA(isA<TydHata>()));
    });
  });

  testWidgets('etkin değil: hiçbiri değişmez; görünmeyen kutunun iletisi ve kısayolu yok', (t) async {
    var y = await _ac(t, 'etkin_degil');
    await t.tapAt(t.getCenter(_slider(0)));
    await t.tap(find.text('a').first, warnIfMissed: false);
    await t.tap(find.text('2').first, warnIfMissed: false);
    await _tus(t, LogicalKeyboardKey.f6);
    expect((y.program['k'], y.program['r'], y.program['s']), (5, 0, 'a'));
    expect(find.text('b'), findsNothing);
    y = await _ac(t, 'gorunmez');
    expect(find.text('kutu'), findsNothing);
    await _tus(t, LogicalKeyboardKey.f6);
    expect(y.program['k'], 0);
  });

  group('telefon genişliğinde taşma yok', () {
    for (final ad in ['hepsi', 'satirda', 'genis_tablo', 'uzun_tablo', 'ic_ice', 'tema_kutu_rahat', 'tema_rahat']) {
      testWidgets(ad, (t) async {
        for (final en in [320.0, 360.0]) {
          await _ac(t, ad, boyut: Size(en, 640));
          expect(t.takeException(), isNull);
          for (final e in find.byType(Text).evaluate()) {
            final r = e.renderObject as RenderBox;
            if (!r.attached || !r.hasSize) continue;
            final kayan = Scrollable.maybeOf(e, axis: Axis.horizontal) != null;
            if (!kayan) {
              expect(r.localToGlobal(Offset.zero).dx, greaterThanOrEqualTo(-0.1), reason: '$ad $en');
              expect(r.localToGlobal(Offset(r.size.width, 0)).dx, lessThanOrEqualTo(en + 0.1),
                  reason: '$ad $en ${(e.widget as Text).data}');
            }
          }
          await t.pumpWidget(const SizedBox());
        }
      });
    }

    testWidgets('açılan liste ve takvim ekrana sığar', (t) async {
      await _ac(t, 'tema_rahat', boyut: const Size(360, 640));
      await _dokun(t, find.text('05.01.2026'));
      expect(t.takeException(), isNull);
      for (final x in ['Pt', 'Pz']) {
        expect(t.getRect(find.text(x)).left, greaterThanOrEqualTo(0));
        expect(t.getRect(find.text(x)).right, lessThanOrEqualTo(360));
      }
    });
  });

  group('okunurluk', () {
    double karsitlikOlc(Color a, Color b) {
      final x = a.computeLuminance(), y = b.computeLuminance();
      return (math.max(x, y) + 0.05) / (math.min(x, y) + 0.05);
    }

    Future<void> okunur(WidgetTester t, {Set<String>? yalniz}) async {
      final kok = t.renderObject<RenderRepaintBoundary>(find.byKey(const ValueKey('resim')));
      late ByteData piksel;
      late int en;
      await t.runAsync(() async {
        final r = await kok.toImage();
        en = r.width;
        piksel = (await r.toByteData())!;
        r.dispose();
      });
      Color al(int x, int y) {
        final i = (y * en + x) * 4;
        return Color.fromARGB(255, piksel.getUint8(i), piksel.getUint8(i + 1), piksel.getUint8(i + 2));
      }

      var bakilan = 0;
      for (final e in find.byType(RichText).evaluate()) {
        final p = e.renderObject;
        if (p is! RenderParagraph || !p.attached || p.text.toPlainText().trim().isEmpty) continue;
        if (yalniz != null && !yalniz.contains(p.text.toPlainText())) continue;
        final r = p.localToGlobal(Offset.zero) & p.size;
        if (r.top < 0 || r.bottom > 1000 || r.left < 3 || r.right > 417) continue;
        final renk = p.text.style?.color;
        if (renk == null) continue;
        final zemin = al(r.left.floor() - 2, r.center.dy.floor());
        final k = karsitlikOlc(Color.alphaBlend(renk, zemin), zemin);
        bakilan++;
        expect(k, greaterThanOrEqualTo(2.9), reason: '"${p.text.toPlainText()}" $renk / $zemin');
      }
      expect(bakilan, greaterThanOrEqualTo(yalniz?.length ?? 12));
    }

    for (final tema in ['canli', 'canli_sari', 'rahat', 'koyu']) {
      testWidgets(tema, (t) async {
        Future<void> goster(String ad) async {
          t.view.physicalSize = const Size(420, 1000);
          t.view.devicePixelRatio = 1;
          addTearDown(t.view.reset);
          final ir = ornekler['programlar'][ad] as Map;
          final y = Yorumlayici(ir['program'] as List)..calistir(ir['govde'] as List);
          await t.pumpWidget(RepaintBoundary(
              key: const ValueKey('resim'),
              child: MaterialApp(
                  key: ValueKey(ad),
                  home: denenenPencere(
                      kaynak: YorumlayiciEkrani(y), dizin: '.', hataBildir: (h) => fail('$h')))));
          await t.pumpAndSettle();
        }

        await goster('tema_$tema');
        await okunur(t);
        await _dokun(t, find.text('Dosya'));
        // Arkada kalanlar menünün altındadır; etkin olmayan Sil bilerek soluktur.
        await okunur(t, yalniz: {'Yeni', 'Ctrl+N'});
        await _tus(t, LogicalKeyboardKey.escape);
        await _dokun(t, find.text('Ali'));
        await okunur(t);
        await goster('tema_kutu_$tema');
        await okunur(t, yalniz: {'Silinsin mi?', 'Ece silinecek.'});
      });
    }
  });

  testWidgets('ekran okuyucu adları', (t) async {
    final s = t.ensureSemantics();
    await _ac(t, 'hepsi');
    expect(t.getSemantics(find.bySemanticsLabel('Şehir').first),
        isSemantics(label: 'Şehir', isButton: true, hasTapAction: true));
    expect(find.bySemanticsLabel(RegExp('^Ses')), findsWidgets);
    final surgu = t.getSemantics(_slider(0));
    expect((surgu.label.contains('Ses'), surgu.getSemanticsData().value), (true, '40'));
    expect(t.getSemantics(find.bySemanticsLabel('Bitti')).value, '%40');
    expect(find.bySemanticsLabel('Ad: Ali, Doğum yılı: 2014'), findsOneWidget);
    expect(t.getSemantics(find.bySemanticsLabel('Bir')), isSemantics(isSelected: true, isButton: true));
    s.dispose();
  });
}
