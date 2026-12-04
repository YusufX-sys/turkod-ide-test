import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:tyd_oynatici/yorumlayici.dart';

/// ornekler.json: tests/tyd/test_ara_temsil.py üretir (Python hedefinin çıktısıyla).
void main() {
  final ornekler =
      jsonDecode(File('test/ornekler.json').readAsStringSync()) as Map<String, dynamic>;
  for (final e in ornekler.entries) {
    test('Python ile aynı çıktı: ${e.key}', () {
      final ir = e.value['ir'] as Map;
      final cikti = StringBuffer();
      Yorumlayici(ir['program'] as List, cikti: (s) => cikti.writeln(s))
          .calistir(ir['govde'] as List);
      expect(cikti.toString(), e.value['cikti']);
    });
  }

  test('adım sınırı bitmeyen döngüyü durdurur', () {
    tydAdimSiniri = 1000;
    tydAdim = 0;
    addTearDown(() => tydAdimSiniri = null);
    final y = Yorumlayici([], cikti: (_) {});
    expect(
        () => y.calistir([
              {'t': 'iken', 's': 2, 'kosul': {'t': 'sabit', 'v': true}, 'govde': [
                {'t': 'atama', 's': 3, 'hedef': {'t': 'ad', 'ad': 'x'}, 'deger': {'t': 'sayı', 'v': 1}}
              ]}
            ]),
        throwsA(isA<TydHata>().having((h) => h.mesaj, 'ileti', contains('bitmeyen'))));
  });

  test('çalışma hataları Türkçe ve satırlı', () {
    final y = Yorumlayici([], cikti: (_) {});
    expect(
        () => y.calistir([
              {'t': 'yazdır', 's': 3, 'degerler': [
                {'t': 'ikili', 'op': '/', 'sol': {'t': 'sayı', 'v': 1}, 'sag': {'t': 'sayı', 'v': 0}}
              ]}
            ]),
        throwsA(isA<TydHata>()
            .having((h) => h.satir, 'satır', 3)
            .having((h) => h.mesaj, 'ileti', 'Sıfıra bölünemez.')));
  });
}
