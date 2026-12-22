import 'package:flutter_test/flutter_test.dart';
import 'package:turkod_ide/main.dart';

/// Durum çubuğundaki "Satırı düzelt": backend'in önerisi doğru satıra uygulanır.
void main() {
  List<Map<String, Object>> oneri(List<int> aralik, String metin) => [
        {'aralik': aralik, 'metin': metin, 'aciklama': '"$metin" yaz'}
      ];

  test('sözcük düzeltilir, satır sonları korunur', () {
    const kod = 'ad = "Ece"\r\nYazdır ad\r\n';
    final o = Onarim.coz(oneri([2, 1, 2, 7], 'yazdır'), kod, 0)!;
    expect(o.uygula(kod), 'ad = "Ece"\r\nyazdır ad\r\n');
  });

  test('emoji sütunları kaydırmaz', () {
    const kod = 'yazdır "🎈" "a"\n';
    final o = Onarim.coz(oneri([1, 11, 1, 11], ','), kod, 0)!;
    expect(o.uygula(kod), 'yazdır "🎈", "a"\n');
  });

  test('büyük dosyada pencere kayması eklenir', () {
    const kod = 'a = 1\nb = 2\nYazdır b\n';
    final o = Onarim.coz(oneri([1, 1, 1, 7], 'yazdır'), kod, 2)!;
    expect(o.uygula(kod), 'a = 1\nb = 2\nyazdır b\n');
  });

  test('satır arada değiştiyse uygulanmaz; öneri yoksa düğme de yok', () {
    const kod = 'Yazdır 1\n';
    final o = Onarim.coz(oneri([1, 1, 1, 7], 'yazdır'), kod, 0)!;
    expect(o.uygula('yazdır 1\n'), isNull);
    expect(o.uygula(''), isNull);
    expect(Onarim.coz(null, kod, 0), isNull);
    expect(Onarim.coz(const [], kod, 0), isNull);
    expect(Onarim.coz(oneri([1, 1, 2, 7], 'x'), kod, 0), isNull);
    expect(Onarim.coz(oneri([9, 1, 9, 7], 'x'), kod, 0), isNull);
  });
}
