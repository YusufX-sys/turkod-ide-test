import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:turkod_ide/diller.dart';

List<String> _turler(String satir) =>
    tydParcalari(satir).map((p) => '${satir.substring(p.bas, p.son)}:${p.tur}').toList();

void main() {
  test('tyd dosyası ve adsız TYD sekmesi', () {
    expect(dilBul('a/b.tyd').kimlik, 'tyd');
    expect(dilBul('untitled:Adsız-2.tyd').kimlik, 'tyd');
    expect(dilBul('untitled:Adsız-2.trpy').kimlik, 'turkod');
    expect(tydDili.yorumIsareti, '--');
  });

  test('TYD renklendirme parçaları', () {
    expect(_turler('eğer puan = 3:  -- not'), [
      'eğer:anahtar', 'puan:duz', '=:isaret', '3:sayi', '::isaret', '-- not:not',
    ]);
    expect(_turler('yazdır selamla("a b"), uzunluk(l)'), [
      'yazdır:anahtar', 'selamla:islev', '(:isaret', '"a b":yazi', '):isaret',
      ',:isaret', 'uzunluk:yerlesik', '(:isaret', 'l:duz', '):isaret',
    ]);
    expect(_turler('eger x --1'), ['eger:anahtar', 'x:duz', '-:isaret', '-:isaret', '1:sayi']);
    expect(_turler('komut f(ad: yazı):')[5], 'yazı:tur');
  });

  test('süslü ayraç içinde tırnaklı yazı tek yazıdır', () {
    expect(_turler('yazdır "Ad: {p.al("ad")}!", 1'), [
      'yazdır:anahtar', '"Ad: {p.al("ad")}!":yazi', ',:isaret', '1:sayi',
    ]);
    expect(_turler(r'x = "a\"b" -- "not"'), ['x:duz', '=:isaret', r'"a\"b":yazi', '-- "not":not']);
    expect(_turler('x = "{y'), ['x:duz', '=:isaret', '"{y:yazi']);
  });

  test('anahtar sözcükler arka uçla aynı', () {
    final kaynak = File('../turkod_ide/tyd/sozcuk.py').readAsStringSync();
    final m = RegExp(r'ANAHTARLAR = \(\s*"([^"]+)"\s*"([^"]+)"\s*\)\.split\(\)')
        .firstMatch(kaynak);
    expect(m, isNotNull, reason: 'sozcuk.py ANAHTARLAR bulunamadı');
    final python = '${m!.group(1)}${m.group(2)}'.split(RegExp(r'\s+'))
      ..removeWhere((e) => e.isEmpty);
    expect(tydAnahtarlar.toSet(), python.toSet());
  });
}
