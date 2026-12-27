// Pencerenin çizimi ve klavyeyle kullanımı. Programların ara temsilini
// tests/tyd/test_pencere_duzeltmeleri.py üretir (python ... yenile).
import 'dart:convert';
import 'dart:io';
import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tyd_oynatici/cizici.dart';
import 'package:tyd_oynatici/ekran.dart';
import 'package:tyd_oynatici/sunucu.dart';
import 'package:tyd_oynatici/yorumlayici.dart';

import 'ayri_kaynak.dart';

final Map ornekler = jsonDecode(File('test/pencere_ornekleri.json').readAsStringSync()) as Map;

Future<Yorumlayici> _ac(WidgetTester t, String ad, {Size boyut = const Size(420, 700)}) async {
  t.view.physicalSize = boyut;
  t.view.devicePixelRatio = 1;
  addTearDown(t.view.reset);
  final ir = ornekler[ad] as Map;
  final y = Yorumlayici(ir['program'] as List, cikti: (_) {})..calistir(ir['govde'] as List);
  await t.pumpWidget(MaterialApp(
    home: denenenPencere(
        kaynak: YorumlayiciEkrani(y),
        dizin: '.',
        hataBildir: (h) => fail('Ekran hatası: $h')),
  ));
  return y;
}

/// Odaktaki kutuya klavyeden yazar: önce tıklanan kutu dışında hiçbir şey odaklanmaz.
Future<void> _klavyedenYaz(WidgetTester t, String harfler) async {
  for (final h in harfler.split('')) {
    expect(t.testTextInput.hasAnyClients, isTrue, reason: 'kutu odağını yitirdi ("$h" yazılamadı)');
    final e = _odaktaki(t).controller;
    final yer = e.selection.isValid ? e.selection.extentOffset : e.text.length;
    t.testTextInput.updateEditingValue(TextEditingValue(
        text: e.text.replaceRange(yer, yer, h),
        selection: TextSelection.collapsed(offset: yer + 1)));
    await t.pump();
    await t.pump();
  }
}

EditableText _odaktaki(WidgetTester t) =>
    t.widgetList<EditableText>(find.byType(EditableText)).singleWhere((e) => e.focusNode.hasFocus);

String _kutudaki(WidgetTester t, int i) =>
    t.widgetList<EditableText>(find.byType(EditableText)).elementAt(i).controller.text;

Color _renk(WidgetTester t, String yazi) =>
    t.renderObject<RenderParagraph>(find.text(yazi)).text.style!.color!;

double _boyut(WidgetTester t, String yazi) =>
    t.renderObject<RenderParagraph>(find.text(yazi)).text.style!.fontSize!;

double _karsitlik(Color a, Color b) {
  final x = a.computeLuminance(), y = b.computeLuminance();
  return (math.max(x, y) + 0.05) / (math.min(x, y) + 0.05);
}

Future<void> _tus(WidgetTester t, LogicalKeyboardKey k) async {
  await t.sendKeyEvent(k);
  await t.pump();
}

void main() {
  group('kalıcı kimlik', () {
    testWidgets('üstteki yazı kaybolunca kutu odağını korur', (t) async {
      final y = await _ac(t, 'odak');
      await t.tap(find.byType(TextField));
      await t.pump();
      await _klavyedenYaz(t, 'Ankara');
      expect(y.program['şehir'], 'Ankara');
      expect(find.text('Şehrini de yaz'), findsNothing);
    });

    testWidgets('Enter ile gönderince kutu odakta kalır, hemen yenisi yazılır', (t) async {
      final y = await _ac(t, 'gonder');
      await t.tap(find.byType(TextField));
      await t.pump();
      for (final s in ['süt', 'ekmek']) {
        await _klavyedenYaz(t, s);
        await t.testTextInput.receiveAction(TextInputAction.done);
        await t.pump();
        await t.pump();
      }
      expect(yaziya(y.program['şeyler']), 'liste("süt", "ekmek")');
      expect(find.text('Sayı: 2'), findsOneWidget);
    });

    testWidgets('yazarken program değeri değiştirirse kutu da değişir', (t) async {
      final y = await _ac(t, 'buyut');
      await t.tap(find.byType(TextField).first);
      await t.pump();
      await _klavyedenYaz(t, 'ece');
      expect((y.program['ad'], _kutudaki(t, 0)), ('ECE', 'ECE'));
      await t.tap(find.byType(TextField).last);
      await t.pump();
      await _klavyedenYaz(t, '00');
      expect((y.program['yaş'], _kutudaki(t, 1)), (99, '99'));
    });

    testWidgets('program değeri sınırlarsa kutu hep programdaki değeri gösterir', (t) async {
      final y = await _ac(t, 'sinir');
      Future<void> yaz(int kutu, String s) async {
        await t.enterText(find.byType(TextField).at(kutu), s);
        await t.pump();
      }

      for (final s in ['500', '9999', '991']) {
        await yaz(0, s);
        expect((y.program['yaş'], _kutudaki(t, 0)), (99, '99'), reason: s);
      }
      // Yarım kalan sayıya dokunulmaz.
      for (final s in ['', '-', '1,', '1,5']) {
        await yaz(0, s);
        expect(_kutudaki(t, 0), s);
      }
      for (final s in ['abcdefgh', 'abcdef', 'abcdeyz']) {
        await yaz(1, s);
        expect((y.program['ad'], _kutudaki(t, 1)), ('abcde', 'abcde'), reason: s);
      }
      await _klavyedenYaz(t, 'k');
      expect(_kutudaki(t, 1), 'abcde');
      expect(_odaktaki(t).controller.selection, const TextSelection.collapsed(offset: 5));
      FocusManager.instance.primaryFocus!.unfocus();
      await t.pumpAndSettle();
      expect((_kutudaki(t, 0), _kutudaki(t, 1)), ('1,5', 'abcde'));
    });

    testWidgets('büyük harfe çeviren kutuda imleç yerinde kalır', (t) async {
      final y = await _ac(t, 'buyut');
      await t.tap(find.byType(TextField).first);
      await t.pump();
      await _klavyedenYaz(t, 'ayşe');
      _odaktaki(t).controller.selection = const TextSelection.collapsed(offset: 1);
      await _klavyedenYaz(t, 'xyz');
      expect((y.program['ad'], _kutudaki(t, 0)), ('AXYZYŞE', 'AXYZYŞE'));
      expect(_odaktaki(t).controller.selection.extentOffset, 4);
    });

    testWidgets('Python ekranında sınırlanan değer: iki ekran birden gelse de', (t) async {
      Future<void> ciz(Map veri) => t.pumpWidget(MaterialApp(
          home: TydPencere(
              kaynak: UzakEkran(veri, (_) {}), dizin: '.', hataBildir: (h) => fail('$h'))));
      Map ekran(String deger, [String? yazilan]) => {
            'ogeler': [
              {'ad': 'giriş', 'deger': deger, 'sayı': true, 'k': '1', 's': 1, 'ayarlar': {},
                'olaylar': [], 'bag': true, 'bagAdi': 'yaş', 'cocuklar': [], 'yazılan': ?yazilan}
            ]
          };
      await ciz(ekran('99'));
      await t.tap(find.byType(TextField));
      await t.enterText(find.byType(TextField), '9999');
      await t.pump();
      expect(_kutudaki(t, 0), '9999');        // yanıt gelmedi: yazılana dokunulmaz
      await ciz(ekran('99', '999'));          // önceki yazılanın ekranı
      expect(_kutudaki(t, 0), '9999');
      final son = ekran('99', '9999');
      await ciz(son);
      expect(_kutudaki(t, 0), '99');
      // Aynısı yeniden yazılırsa eski ekran yanıt sayılmaz.
      await t.enterText(find.byType(TextField), '9999');
      await t.pump();
      await ciz(son);
      expect(_kutudaki(t, 0), '9999');
      await ciz(ekran('99', '9999'));
      expect(_kutudaki(t, 0), '99');
    });

    testWidgets('ekran kurulamayınca önceki ekran ve kutu kalır, düzeltilebilir', (t) async {
      final ir = ornekler['bolme'] as Map;
      final y = Yorumlayici(ir['program'] as List, cikti: (_) {})..calistir(ir['govde'] as List);
      final hatalar = <String>[];
      await t.pumpWidget(MaterialApp(
          home: denenenPencere(
              kaynak: YorumlayiciEkrani(y), dizin: '.', hataBildir: (h) => hatalar.add('$h'))));
      await t.tap(find.byType(TextField));
      await t.pump();
      await t.enterText(find.byType(TextField), '0');
      await t.pump();
      expect(hatalar, hasLength(1));
      expect(find.text(hatalar.single), findsOneWidget);
      expect((_kutudaki(t, 0), _odaktaki(t).focusNode.hasFocus), ('0', true));
      expect(find.text('5'), findsOneWidget);          // önceki sonuç
      FocusManager.instance.primaryFocus!.unfocus();
      await t.pumpAndSettle();
      expect(_kutudaki(t, 0), '0');
      await t.enterText(find.byType(TextField), '4');
      await t.pump();
      expect((find.text('2.5').evaluate().length, find.text(hatalar.single).evaluate().length), (1, 0));
    });

    testWidgets('araya öğe girip çıkan iki kutu', (t) async {
      final y = await _ac(t, 'iki_kutu');
      await t.tap(find.byType(TextField).last);
      await t.pump();
      await _klavyedenYaz(t, 'Van');
      await t.tap(find.byType(TextField).first);
      await t.pump();
      await _klavyedenYaz(t, 'Ece');
      expect((y.program['ad'], y.program['şehir']), ('Ece', 'Van'));
      expect((_kutudaki(t, 0), _kutudaki(t, 1)), ('Ece', 'Van'));
    });

    testWidgets('döngüdeki kutu: liste uzayıp kısalırken imleç yerinde kalır', (t) async {
      final y = await _ac(t, 'dongu', boyut: const Size(420, 1600));
      await t.tap(find.byType(TextField).first);
      await t.pump();
      await _klavyedenYaz(t, 'abd');
      expect(find.byType(TextField), findsNWidgets(4));
      // İmleç ortaya alınır, araya bir harf yazılır.
      _odaktaki(t).controller.selection = const TextSelection.collapsed(offset: 2);
      await _klavyedenYaz(t, 'c');
      expect(y.program['ad'], 'abcd');
      expect(_odaktaki(t).controller.selection.extentOffset, 3);
      // Silinince liste kısalır, kutu yine odakta.
      t.testTextInput.updateEditingValue(
          const TextEditingValue(text: 'a', selection: TextSelection.collapsed(offset: 1)));
      await t.pump();
      expect(find.byType(TextField), findsNWidgets(2));
      await _klavyedenYaz(t, 'z');
      expect(y.program['ad'], 'az');
    });

    testWidgets('kendi öğenin içindeki kutular', (t) async {
      final y = await _ac(t, 'kendi_ogen');
      await t.tap(find.byType(TextField).last);
      await t.pump();
      await _klavyedenYaz(t, 'Van');
      await t.tap(find.byType(TextField).first);
      await t.pump();
      await _klavyedenYaz(t, 'Ece');
      expect((y.program['ad'], y.program['şehir']), ('Ece', 'Van'));
    });

    testWidgets('eğer / değilse kollarında aynı değere bağlı kutu', (t) async {
      final y = await _ac(t, 'iki_kol');
      await t.tap(find.byType(TextField));
      await t.pump();
      await _klavyedenYaz(t, 'Ece');
      expect(y.program['ad'], 'Ece');
    });

    testWidgets('başka değere bağlı kutu öncekinin yazısını almaz', (t) async {
      final y = await _ac(t, 'adimlar');
      await t.tap(find.byType(TextField));
      await t.pump();
      await _klavyedenYaz(t, 'Ece');
      await t.tap(find.text('İleri'));
      await t.pump();
      expect(_kutudaki(t, 0), '');
      expect((y.program['ad'], y.program['şehir']), ('Ece', ''));
    });

    testWidgets('eğer / değilse arasında canlandırma yumuşak geçer', (t) async {
      await _ac(t, 'kol_gecisi');
      await t.tap(find.text('Değiştir'));
      await t.pump();
      await t.pump(const Duration(milliseconds: 100));
      expect(find.text('Kapalı'), findsOneWidget); // solarken ikisi de görünür
      expect(find.text('Açık'), findsOneWidget);
      await t.pumpAndSettle();
      expect(find.text('Kapalı'), findsNothing);
    });

    testWidgets('Python\'dan gelen ekranda da kutu odağını korur', (t) async {
      final giden = <Map>[];
      Map giris(String metin) => {
            'ad': 'giriş', 'deger': metin, 'k': '3', 's': 3, 'ayarlar': {}, 'olaylar': [],
            'bag': true, 'bagAdi': 'şehir', 'cocuklar': [],
          };
      final yazi = {
        'ad': 'yazı', 'deger': 'Şehrini de yaz', 'k': '2', 's': 2, 'ayarlar': {}, 'olaylar': [],
        'bag': false, 'cocuklar': [],
      };
      Future<void> ciz(List ogeler) => t.pumpWidget(MaterialApp(
          home: TydPencere(
              kaynak: UzakEkran({'ogeler': ogeler}, giden.add),
              dizin: '.',
              hataBildir: (h) => fail('$h'))));
      await ciz([yazi, giris('')]);
      await t.tap(find.byType(TextField));
      await t.pump();
      await _klavyedenYaz(t, 'A');
      await ciz([giris('A')]);
      await _klavyedenYaz(t, 'n');
      expect(giden.last, {'bag': '3', 'deger': 'An'});
    });
  });

  group('sayı tutan kutu', () {
    testWidgets('sayı sayı kalır, okunamayan yazılan kutuda durur', (t) async {
      final y = await _ac(t, 'sayi');
      expect(find.text('Seneye: 6'), findsOneWidget);
      Future<void> yaz(String s) async {
        await t.enterText(find.byType(TextField), s);
        await t.pump();
      }

      await yaz('7');
      expect(find.text('Seneye: 8'), findsOneWidget);
      await yaz(' 3,5 ');
      expect(y.program['yaş'], 3.5);
      for (final s in ['', '-', '12a', '3,']) {
        await yaz(s);
        expect(y.program['yaş'], s == '3,' ? 3 : 3.5);
        expect(_kutudaki(t, 0), s);
      }
      await yaz('12a');
      // Kutudan çıkılınca da yazılan durur; program değeri değiştirince kutu yenilenir.
      FocusManager.instance.primaryFocus!.unfocus();
      await t.pumpAndSettle();
      expect(_kutudaki(t, 0), '12a');
      await t.tap(find.text('Büyüt'));
      await t.pump();
      expect(_kutudaki(t, 0), '4');
      expect(find.text('Seneye: 5'), findsOneWidget);
    });

    testWidgets('yazı tutan kutu eskisi gibi', (t) async {
      final y = await _ac(t, 'yazi_bagi');
      await t.enterText(find.byType(TextField), '7');
      await t.pump();
      expect(y.program['yaş'], '7');
      await t.enterText(find.byType(TextField), '');
      await t.pump();
      expect(find.text('Kutuda: !'), findsOneWidget);
    });

    testWidgets('Python ekranında kutu sayı tuttuğunu bilir', (t) async {
      final giden = <Map>[];
      Future<void> ciz(String deger) => t.pumpWidget(MaterialApp(
          home: TydPencere(
              kaynak: UzakEkran({
                'ogeler': [
                  {'ad': 'giriş', 'deger': deger, 'sayı': true, 'k': '1', 's': 1, 'ayarlar': {},
                    'olaylar': [], 'bag': true, 'bagAdi': 'yaş', 'cocuklar': []}
                ]
              }, giden.add),
              dizin: '.',
              hataBildir: (h) => fail('$h'))));
      await ciz('5');
      await t.enterText(find.byType(TextField), '12a');
      expect(giden.single, {'bag': '1', 'deger': '12a'});
      FocusManager.instance.primaryFocus!.unfocus();
      await t.pump();
      await ciz('5');
      expect(_kutudaki(t, 0), '12a');
      await ciz('9');
      expect(_kutudaki(t, 0), '9');
    });
  });

  testWidgets('kaydır: kutunun ve sütunun içi kayar', (t) async {
    await _ac(t, 'kaydir', boyut: const Size(360, 400));
    for (final (ilk, son, boy) in [('Satır 1', 'Satır 30', 200.0), ('Sütun 1', 'Sütun 30', 100.0)]) {
      final kap = find.ancestor(of: find.text(ilk), matching: find.byType(SingleChildScrollView)).first;
      final gorunen = t.getRect(kap);
      expect(gorunen.height, lessThanOrEqualTo(boy));
      expect(gorunen.contains(t.getCenter(find.text(son))), isFalse);
      await t.drag(kap, const Offset(0, -3000));
      await t.pumpAndSettle();
      expect(gorunen.contains(t.getCenter(find.text(son))), isTrue, reason: son);
    }
  });

  testWidgets('etkin yanlış: kutu, yazı ve kutunun içindekiler tıklanmaz', (t) async {
    final y = await _ac(t, 'etkin');
    for (final s in ['KUTU', 'İÇ', 'DERİN', 'YAZI']) {
      await t.tap(find.text(s), warnIfMissed: false);
      await t.pump();
      expect(y.program['m'], 0, reason: s);
    }
    await t.tap(find.text('AÇIK'));
    await t.pump();
    await t.tap(find.text('AÇIK'), warnIfMissed: false);
    await t.pump();
    expect(y.program['m'], 5);
  });

  group('satır', () {
    testWidgets('sığmayan düğmeler alt sıraya geçer', (t) async {
      final y = await _ac(t, 'gunler');
      for (final g in ['Pazartesi', 'Salı', 'Çarşamba', 'Perşembe']) {
        final r = t.getRect(find.widgetWithText(FilledButton, g));
        expect(r.left >= 24 && r.right <= 396, isTrue, reason: '$g: $r');
        await t.tap(find.text(g));
        await t.pump();
        expect(y.program['gün'], g);
      }
    });

    testWidgets('uzun yazı satırlara bölünür', (t) async {
      final y = await _ac(t, 'uzun_yazi');
      final uzun = t.getRect(find.textContaining('Bu cümle'));
      expect(uzun.right, lessThanOrEqualTo(396));
      expect(uzun.height, greaterThan(40));
      final sil = t.getRect(find.widgetWithText(FilledButton, 'Sil'));
      expect(sil.right, lessThanOrEqualTo(396));
      expect(sil.left, greaterThanOrEqualTo(uzun.right)); // yazı daraldı, düğme yanında kaldı
      expect(t.getSize(find.byType(TextField)).width, greaterThanOrEqualTo(140));
      await t.tap(find.textContaining('Bu onayın'));
      await t.pump();
      expect(y.program['k'], true);
      expect(t.getRect(find.textContaining('Bu onayın')).right, lessThanOrEqualTo(396));
    });

    testWidgets('sığan satır Row ile aynı yerdedir', (t) async {
      await _ac(t, 'sigan_satir');
      Rect r(Finder f) => t.getRect(f);
      expect(r(find.text('Ad:')).left, 24);
      final kutu = r(find.byType(TextField)), ekle = r(find.widgetWithText(FilledButton, 'Ekle'));
      expect(kutu.left, r(find.text('Ad:')).right + 12);
      expect(ekle.left, kutu.right + 12);
      expect(ekle.right, 396);
      expect(ekle.center.dy, kutu.center.dy);
      expect(r(find.widgetWithText(FilledButton, 'a')).left, 24);
      expect(r(find.widgetWithText(FilledButton, 'b')).right, 396);
      final x = r(find.text('x')), y = r(find.text('y'));
      expect(y.left, x.right + 12);
      expect((x.left + y.right) / 2, closeTo(210, 0.01)); // içeriği kadar geniş, ortada
    });

    testWidgets('satırdaki kutunun içindeki satırda giriş', (t) async {
      final y = await _ac(t, 'ic_ice_satir');
      expect(t.getSize(find.byType(TextField)).width, greaterThanOrEqualTo(100));
      expect(t.getRect(find.widgetWithText(FilledButton, 'Ekle')).right, lessThanOrEqualTo(396));
      await t.enterText(find.byType(TextField), 'a');
      expect(y.program['ad'], 'a');
    });

    testWidgets('satırdaki kutunun ve sütunun içinde hizala yay', (t) async {
      await _ac(t, 'yay');
      double en(String yazi) => t.getSize(find.widgetWithText(FilledButton, yazi)).width;
      expect(en('Kısa'), en('Uzun bir düğme'));
      expect(en('Az'), en('Sağdaki uzun'));
      expect(en('Bütün en'), greaterThan(en('Uzun bir düğme') + en('Az')));   // satırda değil: bütün en
    });

    testWidgets('satır ile kaydır içinde giriş çizilir', (t) async {
      final y = await _ac(t, 'kaydir_satir');
      await t.enterText(find.byType(TextField), 'a');
      expect(y.program['ad'], 'a');
    });
  });

  testWidgets('renk verilmemiş yazı açık zeminde okunur, verilen renge dokunulmaz', (t) async {
    await _ac(t, 'renkler');
    const sari = Color(0xFFFDD835);
    expect(_karsitlik(_renk(t, 'sarı'), sari), greaterThan(4.5));
    expect(_karsitlik(_renk(t, 'zeminli'), sari), greaterThan(4.5));
    expect(_karsitlik(_renk(t, 'içeride'), Colors.white), greaterThan(4.5));
    for (final s in ['lacivert', 'seçtim', 'yeşil', 'dışarıda']) {
      expect(_renk(t, s), Colors.white, reason: s);
    }
    expect(_renk(t, 'pembe'), const Color(0xFFD81B60));
    expect(_renk(t, 'düz').toARGB32(), isNot(0xFF111111)); // temanın kendi rengi
  });

  for (final (ad, en) in [('tonlar', 3.0), ('tonlar_acik', 4.5)]) {
    testWidgets('adıyla seçilen renk zeminde okunan tonuyla yazılır: $ad', (t) async {
      await _ac(t, ad);
      final kap = t
          .widgetList<Container>(find.byType(Container))
          .map((c) => c.decoration)
          .whereType<BoxDecoration>()
          .map((d) => d.gradient)
          .whereType<LinearGradient>()
          .firstOrNull;
      final zeminler = kap?.colors ?? const [Color(0xFFFFFDF8)];
      for (final r in renkler.keys) {
        if (const {'siyah', 'beyaz', 'şeffaf'}.contains(r)) continue;
        final c = _renk(t, r);
        for (final z in zeminler) {
          expect(_karsitlik(c, z), greaterThanOrEqualTo(en), reason: '$r $c / $z');
        }
        final fark = (HSLColor.fromColor(c).hue - HSLColor.fromColor(renkler[r]!).hue).abs();
        expect(math.min(fark, 360 - fark), lessThan(4), reason: '$r hâlâ $r olmalı');
      }
      expect(_renk(t, 'kod'), const Color(0xFF8E24AA));       // renk kodu: tam o renk
      expect(_renk(t, 'beyaz'), Colors.white);
    });
  }

  for (final ad in ['ic_zemin', 'ic_zemin_rahat', 'ic_zemin_koyu', 'ic_zemin_canli_rahat']) {
    testWidgets('renkli kutunun içi: her yazı kendi zemininde okunur ($ad)', (t) async {
      await _ac(t, ad);
      final renkli = Color(switch (ad) {
        'ic_zemin_koyu' => 0xFFFDD835, 'ic_zemin_canli_rahat' => 0xFF1E88E5, _ => 0xFF283593 });
      // Girişin ve iç kutunun kendi zemini: canlı temada renkli kutunun üstünde cam.
      Color ust(Color c) => Color.alphaBlend(c, renkli);
      final giris = t.widget<TextField>(find.byType(TextField));
      final kutu = t
          .widgetList<AnimatedContainer>(find.byType(AnimatedContainer))
          .map((k) => (k.decoration! as BoxDecoration).color!)
          .elementAt(2);
      for (final (ne, yazi, zemin) in [
        ('saydam', _renk(t, 'saydam'), Colors.white),
        ('yazı', _renk(t, 'yazı'), Colors.white),
        ('koyuda', _renk(t, 'koyuda'), renkli),
        ('giriş', giris.style!.color!, ust(giris.decoration!.fillColor!)),
        ('iç kutu', _renk(t, 'iç kutu'), ust(kutu)),
      ]) {
        expect(_karsitlik(yazi, zemin), greaterThan(4.5), reason: ne);
      }
    });
  }

  for (final ad in ornekler.keys.cast<String>().where((a) => a.startsWith('vurgu_'))) {
    testWidgets('her vurguda ayarsız yazı ve ipucu okunur: $ad', (t) async {
      await _ac(t, ad, boyut: const Size(420, 2400));
      // Bir öğenin altındaki olası zeminler: kapsayan boyalar geçişin iki ucunun üstüne sürülür.
      List<Color> zeminler(Finder f) {
        final boyalar = <Decoration>[];
        f.evaluate().single.visitAncestorElements((e) {
          final w = e.widget;
          // AnimatedContainer'ın boyasını içindeki Container sürer: bir kez sayılır.
          if (w is Container && w.decoration != null) boyalar.add(w.decoration!);
          return true;
        });
        final dis = boyalar.removeLast() as BoxDecoration;
        var z = dis.gradient?.colors ?? [dis.color!];
        for (final d in boyalar.reversed.cast<BoxDecoration>()) {
          z = [for (final x in z) Color.alphaBlend(d.color!, x)];
        }
        return z;
      }

      void dene(String ne, Color yazi, List<Color> zemin) {
        for (final z in zemin) {
          expect(_karsitlik(Color.alphaBlend(yazi, z), z), greaterThanOrEqualTo(2.99), reason: '$ad: $ne');
        }
      }

      for (final s in ['düz', 'onay', 'kutuda', 'sarı', 'yeşil', 'mavi', 'pembe', 'lacivert', 'gri']) {
        dene(s, _renk(t, s), zeminler(find.text(s)));
      }
      for (final e in find.byType(TextField).evaluate()) {
        final d = (e.widget as TextField).decoration!;
        final z = [
          for (final x in zeminler(find.byWidget(e.widget))) Color.alphaBlend(d.fillColor!, x)
        ];
        dene(d.hintText!, d.hintStyle!.color!, z);
        dene('${d.hintText} yazılan', (e.widget as TextField).style!.color!, z);
      }
    });
  }

  group('klavye', () {
    testWidgets('odaktaki düğmenin halkası var, tıklananın yok', (t) async {
      await _ac(t, 'dugme_sekme');
      int halka(String yazi) => find
          .ancestor(of: find.widgetWithText(FilledButton, yazi), matching: find.byType(CustomPaint))
          .evaluate()
          .where((e) => '${(e.widget as CustomPaint).foregroundPainter.runtimeType}' == '_Halka')
          .length;
      await t.tap(find.text('İç'));
      await t.pump();
      expect((halka('İç'), halka('Son')), (0, 0));
      await _tus(t, LogicalKeyboardKey.tab); // kutu
      await _tus(t, LogicalKeyboardKey.tab);
      await t.pump();
      expect((halka('İç'), halka('Son')), (1, 0));
    });

    testWidgets('düğmede ve onayda da sekme bir kez durur', (t) async {
      final y = await _ac(t, 'dugme_sekme');
      for (final beklenen in [(1, 0, false), (1, 1, false), (1, 1, true), (1, 11, true), (2, 11, true)]) {
        await _tus(t, LogicalKeyboardKey.tab);
        await _tus(t, beklenen.$3 && !(y.program['k'] as bool)
            ? LogicalKeyboardKey.space
            : LogicalKeyboardKey.enter);
        expect((y.program['a'], y.program['b'], y.program['k']), beklenen);
      }
    });

    testWidgets('sekme her öğede bir kez durur; Enter ve boşluk tıklar', (t) async {
      final y = await _ac(t, 'klavye');
      await _tus(t, LogicalKeyboardKey.tab);
      await _tus(t, LogicalKeyboardKey.space);
      expect(y.program['k'], true);
      await _tus(t, LogicalKeyboardKey.tab);
      expect(find.byType(CustomPaint).evaluate().where((e) =>
          '${(e.widget as CustomPaint).foregroundPainter.runtimeType}' == '_Halka'), hasLength(1));
      await _tus(t, LogicalKeyboardKey.enter);
      await _tus(t, LogicalKeyboardKey.space);
      expect(y.program['m'], 2);
      await _tus(t, LogicalKeyboardKey.tab);
      await _tus(t, LogicalKeyboardKey.enter);
      expect(y.program['m'], 12);
      // Kutunun içindeki giriş: boşluk ve Enter kutuyu tıklamaz.
      await _tus(t, LogicalKeyboardKey.tab);
      expect(_odaktaki(t).focusNode.hasPrimaryFocus, isTrue);
      await _tus(t, LogicalKeyboardKey.space);
      await _tus(t, LogicalKeyboardKey.enter);
      expect(y.program['m'], 12);
      // Düz yazıda durmaz; yazısı değişen (canlandır) öğede odak kalır.
      await _tus(t, LogicalKeyboardKey.tab);
      await _tus(t, LogicalKeyboardKey.enter);
      await t.pumpAndSettle();
      await _tus(t, LogicalKeyboardKey.enter);
      expect(y.program['m'], 212);
      await t.pumpAndSettle();
      await _tus(t, LogicalKeyboardKey.tab); // baştaki onaya döner
      await _tus(t, LogicalKeyboardKey.space);
      expect(y.program['k'], false);
    });

    testWidgets('etkin olmayan öğede durmaz', (t) async {
      final y = await _ac(t, 'etkin');
      await _tus(t, LogicalKeyboardKey.tab);
      await _tus(t, LogicalKeyboardKey.enter);
      expect(y.program['m'], 5); // tek durak: AÇIK
    });

    testWidgets('ekran okuyucu onay kutusunu adıyla okur', (t) async {
      final s = t.ensureSemantics();
      await _ac(t, 'klavye');
      expect(t.getSemantics(find.byType(Checkbox)),
          isSemantics(label: 'Onay', hasCheckedState: true, isChecked: false, hasTapAction: true));
      expect(t.getSemantics(find.text('Tıklanan yazı')),
          isSemantics(label: 'Tıklanan yazı', isButton: true, hasTapAction: true));
      s.dispose();
    });
  });

  testWidgets('canlı temada rahat: kutunun içi daha okunur, boyutlu yazı da büyür', (t) async {
    // Kutunun zemini, geçişin en açık yerinin üstünde.
    double enKotu(WidgetTester t) {
      final kutu = t.widgetList<AnimatedContainer>(find.byType(AnimatedContainer)).first;
      final zemin = (kutu.decoration! as BoxDecoration).color!;
      final gecis = (t
              .widgetList<Container>(find.byType(Container))
              .map((c) => c.decoration)
              .whereType<BoxDecoration>()
              .firstWhere((d) => d.gradient != null)
              .gradient! as LinearGradient)
          .colors;
      return [
        for (final g in gecis) _karsitlik(Color.alphaBlend(zemin, g), _renk(t, 'ayarsız yazı'))
      ].reduce(math.min);
    }

    await _ac(t, 'duz');
    final duz = enKotu(t);
    expect((_boyut(t, 'küçük'), _boyut(t, 'büyük')), (12, 28));
    await t.pumpWidget(const SizedBox());
    await _ac(t, 'rahat');
    final rahat = enKotu(t);
    debugPrint('en kötü karşıtlık: düz ${duz.toStringAsFixed(2)}, rahat ${rahat.toStringAsFixed(2)}');
    expect(rahat, greaterThan(math.max(duz, 4.5)));
    expect((_boyut(t, 'küçük'), _boyut(t, 'büyük')), (18, 34));
  });
}
