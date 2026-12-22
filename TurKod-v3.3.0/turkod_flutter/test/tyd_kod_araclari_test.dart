// TYD kod araçları (arayüz tarafı): otomatik tamamlama, açıklama, Tanıma Git ve
// Adı Değiştir isteklerine TYD sekmesinde giden ek bilgiler; TürKod istekleri
// değişmez. Çalıştır menüsünde "TYD: Testleri Çalıştır" yalnızca .tyd sekmesinde.
import 'package:flutter_test/flutter_test.dart';
import 'package:turkod_ide/main.dart';

void main() {
  group('kod araçlarının dili', () {
    test('TürKod ve TYD; Python ve düz metin değil', () {
      expect(kodAraclariDili('turkod'), isTrue);
      expect(kodAraclariDili('tyd'), isTrue);
      expect(kodAraclariDili('python'), isFalse);
      expect(kodAraclariDili('duz'), isFalse);
      expect(kodAraclariDili('tydk'), isFalse);
    });
  });

  group('tydAracBilgisi', () {
    test('TYD dosyasında dil, dosya ve konum gider', () {
      expect(tydAracBilgisi('/proje/oyun.tyd', satir: 3, sutun: 7), {
        'dil': 'tyd',
        'dosya': '/proje/oyun.tyd',
        'satir': 3,
        'sutun': 7,
      });
      expect(tydAracBilgisi(r'C:\proje\A.TYD'), {'dil': 'tyd', 'dosya': r'C:\proje\A.TYD'});
    });

    test('kaydedilmemiş TYD sekmesi de TYD sayılır', () {
      final b = tydAracBilgisi('untitled:Adsız-2.tyd', satir: 1);
      expect(b['dil'], 'tyd');
      expect(b['satir'], 1);
    });

    test('TürKod, Python ve boş yol için istek değişmez', () {
      expect(tydAracBilgisi('/proje/a.trpy', satir: 3, sutun: 2), isEmpty);
      expect(tydAracBilgisi('untitled:Adsız-1.trpy'), isEmpty);
      expect(tydAracBilgisi('/proje/a.py'), isEmpty);
      expect(tydAracBilgisi(null), isEmpty);
      expect(tydAracBilgisi(''), isEmpty);
    });
  });

  group('TYD: Testleri Çalıştır', () {
    test('Çalıştır menüsünde, yalnızca .tyd sekmesinde görünür', () {
      final a = buildAppActions().firstWhere((a) => a.id == 'run.tyd_test');
      expect(a.menu, 'Çalıştır');
      expect(a.menudeGoster, isNotNull);
      expect(tydTestMenudeGorunur('/p/a.tyd'), isTrue);
      expect(tydTestMenudeGorunur('untitled:Adsız-3.tyd'), isTrue);
      expect(tydTestMenudeGorunur('/p/a.trpy'), isFalse);
      expect(tydTestMenudeGorunur('/p/a.tydk'), isFalse);
      expect(tydTestMenudeGorunur(null), isFalse);
    });

    test('başka eylemlerin menü koşulu yok (menüde eskisi gibi)', () {
      final kosullu =
          buildAppActions().where((a) => a.menudeGoster != null).map((a) => a.id);
      expect(kosullu, ['run.tyd_test']);
    });

    // macOS'ta kısayollar Cmd'ye çevrilirken de aynı kopyalama kullanılır.
    test('kısayolu değiştirilince menü koşulu ve eklentisi kaybolmaz', () {
      addTearDown(() => OzelKisayollar.ayarla(null));
      final once = {for (final a in buildAppActions()) a.id: a};
      OzelKisayollar.ayarla({for (final id in once.keys) id: 'Ctrl+Alt+F9'});
      for (final a in buildAppActions()) {
        final e = once[a.id]!;
        expect(a.shortcut, 'Ctrl+Alt+F9', reason: a.id);
        expect(a.menudeGoster == null, e.menudeGoster == null, reason: a.id);
        expect(a.eklenti, e.eklenti, reason: a.id);
        expect(a.menu, e.menu, reason: a.id);
        expect(a.label, e.label, reason: a.id);
      }
    });
  });
}
