import 'package:flutter_test/flutter_test.dart';
import 'package:turkod_ide/diller.dart';

void main() {
  test('trpy turkod', () => expect(dilBul('a/b.trpy').kimlik, 'turkod'));
  test('py python', () => expect(dilBul('x.py').kimlik, 'python'));
  test('tydk köprü: renkli, çalıştırılmaz', () {
    final d = dilBul('kitaplik/renkler.TYDK');
    expect(d.kimlik, 'tydk');
    expect(d.renklendir, isTrue);
    expect(d.calistirilabilir, isFalse);
    final p = tydParcalari('köprü renkler  -- not', kopru: true);
    expect(p.first.tur, 'anahtar');
    expect(p.last.tur, 'not');
    expect(tydParcalari('köprü renkler').first.tur, isNot('anahtar'));
  });
  test('tyd pencere öğeleri: satır başında renkli, değer adı olunca değil', () {
    for (final s in [
      '    tablo kişiler ile başlıklar b', '    seçim şehir:',
      '    menü "Dosya":', '    sekmeler:', '    seçenek "Yeni"', '    ileti açık:', '    kaydırıcı ses',
    ]) {
      expect(tydParcalari(s).first.tur, 'yerlesik', reason: s);
    }
    for (final s in [
      'tablo = liste(1)', '    tablo = 5', '    tablo.ekle(1)', '    menü kez tekrarla:',
      '    tablo içindeki her n için:', 'seçim', '    yazdır tablo',
    ]) {
      expect(tydParcalari(s).where((p) => p.tur == 'yerlesik' && s.substring(p.bas, p.son) != 'yazdır'), isEmpty, reason: s);
    }
  });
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
