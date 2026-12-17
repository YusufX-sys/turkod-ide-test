// Pencerede zamanlayıcı (her 1 saniyede: / 3 saniye sonra:) oynatıcıda: sahte saatle.
// Örnekleri tests/tyd/test_zamanlayici.py üretir (python tests/tyd/test_zamanlayici.py yenile).
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tyd_oynatici/cizici.dart';
import 'package:tyd_oynatici/ekran.dart';
import 'package:tyd_oynatici/yorumlayici.dart';

final Map ornekler =
    jsonDecode(File('test/zamanlayici_ornekleri.json').readAsStringSync()) as Map;

class _Acik {
  final Yorumlayici y;
  final List<TydHata> hatalar;
  final List<String> cikti;
  _Acik(this.y, this.hatalar, this.cikti);
}

Future<_Acik> _ac(WidgetTester t, String ad) async {
  final ir = ornekler[ad] as Map;
  final cikti = <String>[];
  final y = Yorumlayici(ir['program'] as List, cikti: cikti.add);
  if (ir['b'] == true) {
    await y.calistirB(ir['govde'] as List);
  } else {
    y.calistir(ir['govde'] as List);
  }
  final hatalar = <TydHata>[];
  await t.pumpWidget(MaterialApp(
    home: TydPencere(kaynak: YorumlayiciEkrani(y), dizin: '.', hataBildir: hatalar.add),
  ));
  return _Acik(y, hatalar, cikti);
}

Future<void> _bekle(WidgetTester t, int ms) async {
  // Küçük adımlarla: her tıktan sonra ekran yeniden çizilsin.
  for (var i = 0; i < ms ~/ 50; i++) {
    await t.pump(const Duration(milliseconds: 50));
  }
}

void main() {
  testWidgets('geri sayım: eğer ile başlar, her saniye ekranı günceller, kendi durur', (t) async {
    final a = await _ac(t, 'geri_sayim');
    expect(find.text('3'), findsOneWidget);
    await _bekle(t, 2000);
    expect(find.text('3'), findsOneWidget); // çalışıyor = yanlış: zamanlayıcı yok
    await t.tap(find.text('Başlat'));
    await t.pump();
    await _bekle(t, 1000);
    expect(find.text('2'), findsOneWidget);
    await _bekle(t, 1000);
    expect(find.text('1'), findsOneWidget);
    await _bekle(t, 1000);
    expect(find.text('0'), findsOneWidget);
    expect(a.y.program['çalışıyor'], false);
    await _bekle(t, 3000);
    expect(find.text('0'), findsOneWidget); // eğer kapandı: zamanlayıcı durdu
    expect(a.hatalar, isEmpty);
    // Yeniden başlatılınca baştan sayar.
    await t.tap(find.text('Başlat'));
    await t.pump();
    await _bekle(t, 1000);
    expect(find.text('2'), findsOneWidget);
  });

  testWidgets('kesirli süre: her 0.1 saniyede, 1 saniyede 10 kez', (t) async {
    final a = await _ac(t, 'sik');
    await _bekle(t, 1000);
    expect(a.y.program['n'], 10);
    expect(find.text('n: 10'), findsOneWidget);
  });

  testWidgets('saniye sonra: yalnızca bir kez çalışır', (t) async {
    final a = await _ac(t, 'bir_kez');
    expect(find.text('bekle'), findsOneWidget);
    await _bekle(t, 400);
    expect(a.y.program['n'], 0);
    await _bekle(t, 200);
    expect(find.text('oldu 1'), findsOneWidget);
    await _bekle(t, 3000);
    expect(a.y.program['n'], 1);
  });

  testWidgets('bloktaki hata olaydaki gibi gösterilir, zamanlayıcı durur', (t) async {
    final a = await _ac(t, 'hatali');
    await _bekle(t, 3000);
    expect(a.hatalar, hasLength(1));
    expect(a.hatalar.first.satir, 6);
    expect(a.hatalar.first.mesaj, 'Sıfıra bölünemez.');
    expect(a.y.program['n'], 1);
    expect(find.text('n: 1'), findsOneWidget);
  });

  testWidgets('dene / olmazsa zamanlayıcının içinde çalışır', (t) async {
    final a = await _ac(t, 'dene_icinde');
    await _bekle(t, 600);
    expect(find.text('yakalandı'), findsOneWidget);
    expect(a.hatalar, isEmpty);
  });

  testWidgets('çok kısa süre çalışırken de Türkçe söylenir', (t) async {
    final a = await _ac(t, 'kisa_degisken');
    expect(a.hatalar, hasLength(1));
    expect(a.hatalar.first.mesaj, contains('en az 0.05 saniyede'));
    expect(a.hatalar.first.satir, 4);
  });

  testWidgets('pencere kapanınca zamanlayıcı durur', (t) async {
    final a = await _ac(t, 'sik');
    await _bekle(t, 300);
    final n = a.y.program['n'];
    await t.pumpWidget(const SizedBox());
    await _bekle(t, 1000);
    expect(a.y.program['n'], n);
  });

  testWidgets('eşzamansız köprü komutu zamanlayıcıda beklenir', (t) async {
    tydKopruYukleyici = (Map ozet) => TydKopruNesne('yavaş', {
          'iki_katı': (n) => TydYerlesik('iki_katı', 1, 1, (a) async {
                await Future<void>.delayed(const Duration(milliseconds: 20));
                return (a[0] as num) * 2;
              }),
        }, {});
    addTearDown(() => tydKopruYukleyici = null);
    final a = await _ac(t, 'eszamansiz');
    expect(find.text('n: 0'), findsOneWidget);
    await _bekle(t, 1100);
    expect(find.text('n: 2'), findsOneWidget);
    await _bekle(t, 1000);
    expect(find.text('n: 6'), findsOneWidget);
    expect(a.hatalar, isEmpty);
  });
}
