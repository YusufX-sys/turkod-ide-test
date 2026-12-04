import 'package:flutter_test/flutter_test.dart';
import 'package:turkod_ide/diller.dart';

void main() {
  test('trpy turkod', () => expect(dilBul('a/b.trpy').kimlik, 'turkod'));
  test('py python', () => expect(dilBul('x.py').kimlik, 'python'));
  test('adsiz sekme turkod', () {
    expect(dilBul('').kimlik, 'turkod');
    expect(dilBul('untitled:2').kimlik, 'turkod');
  });
  test('buyuk harf uzanti', () {
    expect(dilBul('OYUN.TRPY').kimlik, 'turkod');
    expect(dilBul('Araç.PY').kimlik, 'python');
  });
  test('md duz', () {
    final d = dilBul('BENIOKU.md');
    expect(d.kimlik, 'duz');
    expect(d.calistirilabilir, isFalse);
    expect(d.yorumIsareti, isNull);
    expect(dilBul('BENIOKU').kimlik, 'duz');
  });
  test('python TurKod kelimeleriyle boyanmaz', () {
    expect(pythonDili.renklendir, isFalse);
    expect(pythonDili.denetle, isTrue);
  });
}
