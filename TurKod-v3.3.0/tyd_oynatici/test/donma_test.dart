// Uzun hesap pencereyi dondurmaz: program ayrı isolate'te çalışır (ayri_program.dart), Durdur
// gerçekten durdurur, basılanlar sırayla çalışır. Örnekleri tests/tyd/test_donma.py üretir.
import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tyd_oynatici/ayri_program.dart';
import 'package:tyd_oynatici/bekci.dart';
import 'package:tyd_oynatici/cizici.dart';
import 'package:tyd_oynatici/ekran.dart';
import 'package:tyd_oynatici/hazir_kitapliklar.dart';
import 'package:tyd_oynatici/program_tarafi.dart';
import 'package:tyd_oynatici/sunucu.dart';
import 'package:tyd_oynatici/web_sabir.dart';
import 'package:tyd_oynatici/yorumlayici.dart';

import 'derlenmis_ogeler.dart' show derlenmisEkran;

final Map ornekler = jsonDecode(File('test/donma_ornekleri.json').readAsStringSync()) as Map;

EkranKaynagi? _yorumla(Object? ir) {
  final m = ir as Map;
  tydHazirKitapliklariKur();
  final y = Yorumlayici(m['program'] as List)..calistir(m['govde'] as List);
  return y.pencere == null ? null : YorumlayiciEkrani(y);
}

EkranKaynagi? _derlenmis(Object? _) => derlenmisEkran();

/// Penceresi elle sürülen program: ekranı okur, olayları gönderir.
class _Kullanici {
  final cikti = <String>[];
  final hatalar = <TydHata>[];
  final TydKurucu kurucu;
  _Kullanici([this.kurucu = _yorumla]);
  late final p = AyriProgram(kurucu,
      cikti: cikti.addAll, hataBildir: hatalar.add, temizle: cikti.clear);

  Future<void> kos(bool Function() kosul, {int saniye = 20}) async {
    final s = Stopwatch()..start();
    while (!kosul()) {
      if (s.elapsed.inSeconds > saniye) fail('beklenen olmadı; ekran: ${yazilar()}');
      await Future<void>.delayed(const Duration(milliseconds: 5));
    }
  }

  Future<void> ac(String ad, {int? enCok}) async {
    p.kur(ornekler[ad], enCok: enCok);
    await kos(() => p.kuruldu);
  }

  List<String> yazilar() =>
      [for (final o in p.ekran?.ogeler() ?? <SanalOge>[]) if (o.ad == 'yazı') '${o.deger}'];
  SanalOge oge(String ad, [Object? deger]) =>
      p.ekran!.ogeler().firstWhere((o) => o.ad == ad && (deger == null || o.deger == deger));
  Future<void> bas(String dugme) =>
      (oge('düğme', dugme).olaylar['tıklanınca']! as Function)() as Future<void>;
  Future<void> durdur() async {
    await kos(() => p.bekci.durdurulabilir);
    p.bekci.durdur();
    await kos(() => !p.bekci.durduruluyor);
  }
}

_Kullanici _kullanici([TydKurucu kurucu = _yorumla]) {
  final k = _Kullanici(kurucu);
  addTearDown(k.p.dispose);
  return k;
}

void main() {
  group('ayrı program', () {
    test('basılanlar sırayla çalışır, biri bitmeden öteki başlamaz', () async {
      final k = _kullanici();
      await k.ac('sonsuz');
      expect(k.yazilar(), ['iz: ', 'ad: , seçilen: Ece']);
      unawaited(k.bas('Uzun'));
      unawaited(k.bas('Ekle'));
      k.oge('giriş').bag!('Ali');
      k.oge('seçim').bag!('Can');
      unawaited(k.bas('Uzun'));
      await k.bas('Ekle');
      expect(k.yazilar(), ['iz: uUeuUe', 'ad: Ali, seçilen: Can']);
      expect(k.hatalar, isEmpty);
    });

    test('Durdur sonsuz döngüyü keser; olmazsa yakalamaz, program çalışmaya devam eder', () async {
      final k = _kullanici();
      await k.ac('sonsuz');
      unawaited(k.bas('Sonsuz'));
      unawaited(k.bas('Ekle'));
      k.oge('giriş').bag!('Can');
      final s = Stopwatch()..start();
      await k.kos(() => k.p.bekci.mesgul);
      expect(s.elapsedMilliseconds, inInclusiveRange(800, 1800));
      expect(k.p.bekci.metin, 'Program hesap yapıyor… Bastıkların sırada bekliyor.');
      s.reset();
      await k.durdur();
      expect(s.elapsedMilliseconds, lessThan(500));
      expect(k.p.bekci.metin, 'Durdurdum. Programı kullanmaya devam edebilirsin. '
          'Sırada bekleyen 1 tıklama yapılmadı.');
      expect(k.yazilar(), ['iz: s', 'ad: Can, seçilen: Ece']);     // yazılan kaybolmadı
      await k.bas('Ekle');
      expect(k.yazilar().first, 'iz: se');
      expect(k.hatalar, isEmpty);
    });

    test('hata satırıyla bildirilir, sonraki olaylar çalışır', () async {
      final k = _kullanici();
      await k.ac('sonsuz');
      await k.bas('Hata');
      expect(k.hatalar.single.satir, 32);
      await k.bas('Ekle');
      expect(k.yazilar().first, 'iz: he');
    });

    test('ekrandan kalkmış öğeye basmak zararsızdır', () async {
      final k = _kullanici();
      await k.ac('sonsuz');
      await k.bas('Ekle');
      await k.bas('Ekle');
      final gizli = k.oge('düğme', 'Gizli').olaylar['tıklanınca']! as Function;
      unawaited(k.bas('Ekle'));
      await (gizli() as Future<void>);
      expect(k.yazilar().first, 'iz: eee');
    });

    test('ekranın kendi hesabı da durdurulur, düğmeler çalışmaya devam eder', () async {
      final k = _kullanici();
      await k.ac('hesapla');
      expect(k.yazilar(), ['sonuç: 1']);
      final onceki = k.p.ekran!;
      unawaited(k.bas('Büyüt'));
      await k.durdur();
      expect(() => k.p.ekran!.ogeler(), throwsA(isA<TydHata>()));   // çizici önceki ekranı gösterir
      final kucult = onceki.ogeler().firstWhere((o) => o.deger == 'Küçült');
      await ((kucult.olaylar['tıklanınca']! as Function)() as Future<void>);
      expect(k.yazilar(), ['sonuç: 5']);
    });

    test('atlanan tıklama uzun süren ekranı yeniden hesaplatmaz', () async {
      final k = _kullanici();
      await k.ac('hesapla');
      final dugme = k.oge('düğme', 'Büyüt').olaylar['tıklanınca']! as Function;
      for (var i = 0; i < 4; i++) {
        unawaited(dugme() as Future<void>);
      }
      await k.kos(() => k.p.bekci.durdurulabilir);
      final s = Stopwatch()..start();
      await k.durdur();
      expect(s.elapsedMilliseconds, lessThan(1000));
      expect(k.p.bekci.metin, endsWith('Sırada bekleyen 3 tıklama yapılmadı.'));
    });

    test('tarih.bekle de kesilir', () async {
      final k = _kullanici();
      await k.ac('bekleme');
      unawaited(k.bas('Uyu'));
      await k.durdur();
      expect(k.yazilar(), ['n: 0']);
    });

    test('en üstteki sonsuz döngü: Durdur ve süre sınırı', () async {
      final k = _kullanici();
      k.p.kur(ornekler['baslangic']);
      await k.durdur();
      expect(k.p.kurulamadi!.mesaj, 'Program durduruldu.');
      await k.kos(() => !k.p.bekci.mesgul);
      k.p.kur(ornekler['baslangic'], enCok: 1);
      await k.kos(() => k.p.kurulamadi!.mesaj.startsWith('Önizleme durduruldu'));
      expect(k.p.kurulamadi!.satir, inInclusiveRange(2, 3));
      // Döngü dene / olmazsa içindeyse de süre sınırı geçerlidir.
      k.p.kur(ornekler['baslangic_dene'], enCok: 1);
      await k.kos(() => !k.p.bekci.calisiyor, saniye: 5);
      expect(k.p.kurulamadi!.mesaj, startsWith('Önizleme durduruldu'));
      // Kod değişince çalışan iş kendiliğinden durur.
      k.p.kur(ornekler['baslangic']);
      await Future<void>.delayed(const Duration(milliseconds: 100));
      final gorulen = <String>[];
      k.p.addListener(() => gorulen.add('${k.p.kurulamadi?.mesaj}'));
      k.p.kur(ornekler['bos_dongu']);
      await k.kos(() => k.p.kurulamadi == null && k.p.ekran != null);
      expect(gorulen, ['null']);                 // kesilen eski kodun iletisi görünmez
      expect(k.yazilar(), ['n: 0']);
    });

    test('durmadan yazdıran program: yazılanlar sürerken gelir, bellek dolmaz', () async {
      final k = _kullanici();
      await k.ac('yazdiran');
      unawaited(k.bas('Yaz'));
      await k.kos(() => k.cikti.length > 1000);
      await k.durdur();
      await k.p.bitmesiniBekle(const Duration(seconds: 2));
      expect(k.cikti.first, 'satır 1');
      expect(k.cikti.last, 'satır ${k.cikti.length}');               // hiçbiri kaybolmadı
    });

    test('iç içe çağrı: ayrı isolate\'te de en az 600; sonsuzu Türkçe söylenir', () async {
      final k = _kullanici();
      await k.ac('ozyineleme');
      await k.bas('Say');
      expect(k.yazilar(), ['sonuç: 600']);
      await k.bas('Derin');
      expect(k.hatalar.single.mesaj, tydDerinlik);
      await k.bas('Say');
      expect(k.yazilar(), ['sonuç: 600']);
    });

    test('EXE\'ye derlenmiş program da ayrı çalışır', () async {
      final k = _kullanici(_derlenmis);
      k.p.kur(null);
      await k.kos(() => k.p.kuruldu);
      k.oge('seçim').bag!('Van');
      await (k.oge('seçim').olaylar['değişince']! as Function)();
      expect(k.oge('seçim').deger, 'Van');
      expect(k.hatalar, isEmpty);
    });

    test('kapanırken süren iş beklenir, bitmeyen kesilir', () async {
      final k = _kullanici();
      await k.ac('sonsuz');
      unawaited(k.bas('Sonsuz'));
      final s = Stopwatch()..start();
      await k.p.bitmesiniBekle(const Duration(milliseconds: 500));
      expect(s.elapsedMilliseconds, inInclusiveRange(450, 1500));
    });
  });

  testWidgets('pencere hesap sürerken çizilir, kaydırılır; Durdur düğmesi', (t) async {
    late _Kullanici k;
    // Gerçek isolate gerçek zaman ister: her turda biraz gerçek süre, biraz sahte süre geçer.
    Future<void> gec(int ms) async {
      for (var i = 0; i < ms ~/ 20; i++) {
        await t.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
        await t.pump(const Duration(milliseconds: 20));
      }
    }

    await t.binding.setSurfaceSize(const Size(400, 320));
    addTearDown(() => t.binding.setSurfaceSize(null));
    await t.runAsync(() async {
      k = _kullanici();
      await k.ac('sonsuz');
    });
    await t.pumpWidget(MaterialApp(home: AyriPencere(program: k.p, dizin: '.')));
    await gec(100);
    await t.enterText(find.byType(TextField).first, 'Ece');
    await gec(100);
    expect(find.text('ad: Ece, seçilen: Ece'), findsOneWidget);

    await t.tap(find.text('Sonsuz'));
    await gec(500);
    expect(find.text('Durdur'), findsNothing);                 // kısa iş sessizce biter
    await gec(1000);
    expect(find.text('Program hesap yapıyor…'), findsOneWidget);
    await t.enterText(find.byType(TextField).first, 'Ada');  // kutuya yazılabilir
    final once = t.getTopLeft(find.byType(TextField).first);
    await t.drag(find.byType(SingleChildScrollView).first, const Offset(0, -40));
    await gec(100);
    expect(t.getTopLeft(find.byType(TextField).first).dy, lessThan(once.dy));
    expect(find.text('ad: Ece, seçilen: Ece'), findsOneWidget); // ekran önceki hâlinde

    final kaymis = t.getTopLeft(find.byType(TextField).first);
    await t.tap(find.text('Durdur'));
    await gec(300);
    expect(find.text('Durdurdum. Programı kullanmaya devam edebilirsin.'), findsOneWidget);
    expect(find.text('ad: Ada, seçilen: Ece'), findsOneWidget);
    expect(find.text('iz: s'), findsOneWidget);
    expect(t.getTopLeft(find.byType(TextField).first), kaymis); // kaydırma yeri korundu
    expect(t.widget<EditableText>(find.byType(EditableText).first).focusNode.hasFocus, isTrue);
    await gec(5200);
    expect(find.textContaining('Durdurdum'), findsNothing);
    await t.pumpWidget(const SizedBox());
    await t.runAsync(() async => k.p.kapat());
  });

  testWidgets('zamanlayıcı: Durdur onu da durdurur, geç kalan tıklar birikmez', (t) async {
    late _Kullanici k;
    await t.runAsync(() async {
      k = _kullanici();
      await k.ac('zamanlayici');
    });
    Future<void> gec(int ms) async {
      for (var i = 0; i < ms ~/ 20; i++) {
        await t.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
        await t.pump(const Duration(milliseconds: 20));
      }
    }

    await t.pumpWidget(MaterialApp(home: AyriPencere(program: k.p, dizin: '.')));
    await gec(2200);
    expect(find.text('Program hesap yapıyor…'), findsOneWidget);
    await t.tap(find.text('Durdur'));
    await gec(300);
    expect(find.text('Durdurdum. Programı kullanmaya devam edebilirsin. Zamanlayıcı da durdu.'),
        findsOneWidget);
    expect(find.text('n: 3'), findsOneWidget);
    await gec(600);
    expect(find.text('n: 3'), findsOneWidget);
    await t.tap(find.text('Bas'));
    await gec(100);
    expect(find.text('n: 103'), findsOneWidget);
    await gec(5000);
    await t.pumpWidget(const SizedBox());
    await t.runAsync(() async => k.p.kapat());
  });

  testWidgets('oynatıcının açılışı: pencere ilk ekranla gelir; başlayamayan program bildirilir',
      (t) async {
    final hatalar = <TydHata>[];
    Future<void> baslat(Object? ir) async {
      await t.runAsync(() => tydAyriCalistir(_yorumla, ir,
          dizin: '.', cikti: (_) {}, hataBildir: hatalar.add, hata: hatalar.add));
      for (var i = 0; i < 40; i++) {
        await t.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
        await t.pump(const Duration(milliseconds: 20));
      }
    }

    final ir = ornekler['bos_dongu'] as Map;
    final bozuk = {...ir, 'govde': [{'t': 'yok', 's': 4}]};
    await baslat(bozuk);
    expect(hatalar.single.satir, 4);
    expect(find.byType(TydPencere), findsNothing);
    await baslat(ir);
    expect(find.text('n: 0'), findsOneWidget);
    await t.pumpWidget(const SizedBox());
  });

  testWidgets('program geç yanıt verirken kutuya yazılan harfler ve imleç yerinde kalır', (t) async {
    final giden = <Map>[];
    Map ekran(String ad, String? yazilan) => {
          'ogeler': [
            {'ad': 'giriş', 'deger': ad, 'k': '3', 'olaylar': ['değişince'], 'ayarlar': {},
              'bag': true, 'bagAdi': 'ad', 'yazılan': yazilan},
            {'ad': 'giriş', 'deger': '', 'k': '4', 'olaylar': [], 'ayarlar': {},
              'bag': true, 'bagAdi': 'öteki'},
          ]
        };
    Future<void> goster(String ad, String? yazilan) => t.pumpWidget(MaterialApp(
        home: TydPencere(
            kaynak: UzakEkran(ekran(ad, yazilan), giden.add),
            dizin: '.',
            hataBildir: (h) => fail('$h'))));
    String kutu() => t.widget<EditableText>(find.byType(EditableText).first).controller.text;

    await goster('', null);
    await t.enterText(find.byType(TextField).first, 'a');
    await t.enterText(find.byType(TextField).first, 'ab');
    // değişince: ad = ad.büyük() → ilk harfin yanıtı, ikincisi yazıldıktan sonra gelir.
    await goster('a', 'a');
    await goster('A', 'a');
    expect(kutu(), 'ab');
    // Odak öteki kutuya geçse de henüz ulaşmamış yazı silinmez.
    await t.tap(find.byType(TextField).last);
    await t.pump();
    await goster('A', 'a');
    expect(kutu(), 'ab');
    await goster('ab', 'ab');
    await goster('AB', 'ab');
    expect(kutu(), 'AB');
  });

  group('bekçi', () {
    test('kapanırken yalnızca o ana kadarki işler beklenir; yazılan harf tıklama sayılmaz', () {
      final b = ProgramBekcisi(durdurIlet: (_) {});
      addTearDown(b.dispose);
      final gonder = b.gonderici((_) {});
      gonder({'bag': '3', 'deger': 'a'});
      gonder({'olay': '3', 'ad': 'değişince'});
      gonder({'olay': '4', 'ad': 'tıklanınca'});
      expect((b.bekliyor(3), b.bekliyor(0)), (true, false));
      b.al({'no': 3});
      gonder({'olay': '5', 'ad': zamanlayiciOlayi});
      expect((b.bekliyor(3), b.calisiyor), (false, true));
    });

    test('eşzamansız iş beklerken "hesap yapıyor" denmez, yoklama yanıtsız kalınca denir', () async {
      final yoklama = <int>[];
      final b = ProgramBekcisi(durdurIlet: (_) {}, yokla: yoklama.add);
      addTearDown(b.dispose);
      final giden = <Map>[];
      var bitti = false;
      unawaited(b.gonderici(giden.add)({'olay': 'a', 'ad': 'tıklanınca'}).then((_) => bitti = true));
      b.al({'no': 1, 'sürer': true});
      await Future<void>.delayed(const Duration(milliseconds: 800));
      expect(yoklama, [2]);
      expect((b.mesgul, bitti), (false, false));
      await Future<void>.delayed(const Duration(milliseconds: 1000));
      expect(b.mesgul, isTrue);
      b.al({'no': 2, 'bitti': 1});
      await Future<void>.delayed(const Duration(milliseconds: 500));
      expect((b.mesgul, bitti, b.metin), (false, true, null));
    });

    testWidgets('Python ekranı: numara gider, yanıt gelince biter', (t) async {
      final giden = <Map>[];
      final b = ProgramBekcisi(durdurIlet: (no) => giden.add({'durdur': no}));
      final veri = {
        'ogeler': [
          {'ad': 'düğme', 'deger': 'Bas', 'k': '3', 'olaylar': ['tıklanınca'], 'ayarlar': {}}
        ]
      };
      await t.pumpWidget(MaterialApp(
          home: HesapBildirimi(
              bekci: b,
              child: TydPencere(
                  kaynak: UzakEkran(veri, b.gonderici(giden.add)),
                  dizin: '.',
                  hataBildir: (h) => fail('$h')))));
      await t.tap(find.text('Bas'));
      await t.pump(const Duration(milliseconds: 1200));
      expect(giden, [{'olay': '3', 'ad': 'tıklanınca', 'no': 1}]);
      await t.pump();
      await t.tap(find.text('Durdur'));
      await t.pump();
      expect(giden.last, {'durdur': 1});
      expect(find.text('Durduruluyor…'), findsOneWidget);
      expect(find.text('Durdur'), findsNothing);
      await t.pump(const Duration(seconds: 4));
      await t.pump();                                        // hâlâ yanıt yok: yeniden basılabilir
      expect(find.text('Durdur'), findsOneWidget);
      b.al({'no': 1, 'durduruldu': true});
      await t.pump();
      expect(find.text('Durdurdum. Programı kullanmaya devam edebilirsin.'), findsOneWidget);
      await t.pump(const Duration(seconds: 6));
      expect(b.metin, isNull);
      await t.pumpWidget(const SizedBox());
      b.dispose();
    });
  });

  test('ekran düz veriye çevrilir: çizici aynı öğeleri görür', () {
    // Bütün öğe örnekleri iki yoldan: doğrudan yorumlayıcı ve ayrı programın gönderdiği veri.
    for (final dosya in ['ogeler_ornekleri.json', 'pencere_ornekleri.json', 'zamanlayici_ornekleri.json']) {
      final hepsi = jsonDecode(File('test/$dosya').readAsStringSync()) as Map;
      final programlar = {
        for (final e in hepsi.entries)
          if (e.value is Map && (e.value as Map)['govde'] is List && (e.value as Map)['b'] != true)
            e.key: e.value as Map,
        if (hepsi['programlar'] case final Map p) ...p.cast<Object?, Map>(),
      };
      for (final e in programlar.entries) {
        final EkranKaynagi? dogrudan;
        final giden = <Map>[];
        final taraf = ProgramTarafi(giden.add, durdurSayisi: () => 0, durdurNo: () => 0);
        try {
          dogrudan = _yorumla(e.value);
        } catch (_) {
          continue;                          // köprü ister
        }
        if (dogrudan == null) continue;
        List<SanalOge> ogeler;
        try {
          ogeler = dogrudan.ogeler();
        } catch (_) {
          continue;
        }
        unawaited(taraf.kur(1, () => dogrudan));
        final veri = giden.last['ekran'];
        expect(veri, isNotNull, reason: '$dosya ${e.key}: ${giden.last}');
        final uzak = UzakEkran(veri as Map);
        String yaz(List<SanalOge> l) => [
              for (final o in l)
                '${o.ad}|${o.ad == 'tablo' || o.deger == null ? '' : yaziya(o.deger)}|${o.satir}|'
                    '${o.olaylar.keys.toList()}|${o.bag != null}|'
                    '${{for (final a in o.ayarlar.entries) if (a.key != 'başlıklar' && !a.key.endsWith('#tür')) a.key: a.key == 'seçenekler' ? (a.value as List).map(yaziya).toList() : yaziya(a.value)}}|'
                    '(${yaz(o.cocuklar)})'
            ].join('\n');
        expect(yaz(uzak.ogeler()), yaz(ogeler), reason: '$dosya ${e.key}');
        expect(uzak.temaAdi, dogrudan.temaAdi);
      }
    }
  });

  group('web sabrı', () {
    test('5 saniyede sorar; Tamam bekler, İptal durdurur; kısa işte sormaz', () {
      var an = 0, cevap = true;
      final sorular = <int>[], bitince = <void Function()>[];
      final w = WebSabri(
          sor: (_) {
            sorular.add(an);
            an += 2000;                       // kullanıcı okuyor
            return cevap;
          },
          saat: () => an,
          isBitince: bitince.add);
      for (; an < 4900; an += 100) {
        w.nabiz();
      }
      bitince.removeLast()();
      for (var i = 0; i < 45; i++, an += 100) {
        w.nabiz();
      }
      expect(sorular, isEmpty);               // iki ayrı iş, ikisi de kısa
      for (var i = 0; i < 100; i++, an += 100) {
        w.nabiz();
      }
      expect(sorular, hasLength(1));
      cevap = false;
      expect(() {
        for (var i = 0; i < 100; i++, an += 100) {
          w.nabiz();
        }
      }, throwsA(isA<TydDurduruldu>()));
    });

    test('kutu açılamıyorsa (gömülü sayfa) program kesilmez', () {
      var an = 0, soru = 0;
      final w = WebSabri(
          sor: (_) {
            soru++;
            return false;
          },
          saat: () => an,
          isBitince: (_) {});
      for (; an < 60000; an += 500) {
        w.nabiz();
      }
      expect(soru, 1);
    });
  });
}
