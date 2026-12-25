import 'package:flutter_test/flutter_test.dart';
import 'package:turkod_ide/kodi.dart' show kodiTydYerlestir;

String _yaz(String metin, String kod, [Object? girinti]) {
  final i = metin.indexOf('|');
  final m = kodiTydYerlestir(metin.substring(0, i), metin.substring(i + 1), kod, girinti);
  return m.once + m.kod + m.sonra;
}

void main() {
  test('boş satırda kod o satıra, istenen kadar içeriden yazılır', () {
    expect(_yaz('eğer a:\n|\nyazdır 3', 'yazdır 1\nyazdır 2', 4),
        'eğer a:\n    yazdır 1\n    yazdır 2\nyazdır 3');
  });
  test('dolu satır bölünmez: kod altına yazılır', () {
    expect(_yaz('a = 1|0\nyazdır a', 'b = 2', 0), 'a = 10\nb = 2\nyazdır a');
  });
  test('girinti gelmediyse imlecin satırınınki kullanılır; boş satır boş kalır', () {
    expect(_yaz('komut f():\n    a = 1|', 'b = 2\n\nver b'), 'komut f():\n    a = 1\n    b = 2\n\n    ver b');
  });
  test('boş dosya', () => expect(_yaz('|', 'yazdır 1', 0), 'yazdır 1'));
}
