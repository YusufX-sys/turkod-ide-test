// Pencere, öğe ve zamanlayıcı testlerinin tamamı bir kez de programın pencereden ayrı çalıştığı
// yoldan geçer: odak, imleç, kaydırma, kısayol, hata ve zamanlayıcı iki yolda da aynıdır.
import 'package:flutter_test/flutter_test.dart';

import 'ayri_kaynak.dart';
import 'pencere_ogeleri_test.dart' as ogeler;
import 'pencere_test.dart' as pencere;
import 'zamanlayici_test.dart' as zamanlayici;

void main() {
  ayriDene = true;
  group('pencere', pencere.main);
  group('öğeler', ogeler.main);
  group('zamanlayıcı', zamanlayici.main);
}
