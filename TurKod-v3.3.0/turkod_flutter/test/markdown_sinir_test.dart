// Markdown görüntüleyicinin sınır durumları (AI yanıtları, .md önizleme).
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:turkod_ide/markdown_gorunum.dart';

List<TextSpan> _satirIci(String m, {void Function(String)? baglanti}) => [
      for (final s in markdownSatirIci(m, const TextStyle(fontSize: 13),
          kodZemin: Colors.black, baglantiRengi: Colors.blue, baglanti: baglanti))
        s as TextSpan
    ];

String _duz(List<TextSpan> s) => s.map((e) => e.text ?? '').join();

void main() {
  group('Başlıklar', () {
    test('kapanış # işaretleri silinir', () {
      final b = markdownAyristir('## Başlık ##').single;
      expect(b.tur, MdTur.baslik);
      expect(b.duzey, 2);
      expect(b.metin, 'Başlık');
    });

    test('boşluksuz # ve yedi # başlık değildir', () {
      expect(markdownAyristir('#etiket').single.tur, MdTur.paragraf);
      expect(markdownAyristir('####### yedi').single.tur, MdTur.paragraf);
      expect(markdownAyristir('###### altı').single.duzey, 6);
    });

    test('sonu # ile biten kelime başlıktan silinmez ("C#")', () {
      // CommonMark: kapanış dizisinden önce boşluk olmalı; "C#" başlığın parçası.
      expect(markdownAyristir('## Python ve C#').single.metin, 'Python ve C#');
      expect(markdownAyristir('# F#').single.metin, 'F#');
    });
  });

  group('Kod blokları', () {
    test('~~~ çiti ve dil; içindeki ``` bloğu kapatmaz', () {
      final b = markdownAyristir('~~~python\na = 1\n```\nb = 2\n~~~\nsonra').toList();
      expect(b.first.tur, MdTur.kod);
      expect(b.first.dil, 'python');
      expect(b.first.metin, 'a = 1\n```\nb = 2');
      expect(b.last.tur, MdTur.paragraf);
      expect(b.last.metin, 'sonra');
    });

    test('kod içindeki markdown işaretleri ayrıştırılmaz; boş satırlar korunur', () {
      final b = markdownAyristir('```\n# yorum\n\n- madde\n```').single;
      expect(b.tur, MdTur.kod);
      expect(b.metin, '# yorum\n\n- madde');
    });

    test('Windows satır sonları (CRLF)', () {
      final b = markdownAyristir('# A\r\n\r\nmetin\r\n```\r\nkod\r\n```');
      expect(b.map((x) => x.tur), [MdTur.baslik, MdTur.paragraf, MdTur.kod]);
      expect(b[0].metin, 'A');
      expect(b[2].metin, 'kod');
    });
  });

  group('Listeler', () {
    test('iç içe düzeyler, numaralar ve görev kutuları', () {
      final b = markdownAyristir('1. bir\n2) iki\n  - alt\n    - [x] bitti\n    - [ ] bekliyor')
          .single;
      expect(b.tur, MdTur.liste);
      final o = b.liste;
      expect(o.map((e) => e.duzey), [0, 0, 1, 2, 2]);
      expect(o[0].numara, 1);
      expect(o[1].numara, 2);
      expect(o[2].numara, isNull);
      expect(o[3].gorev, isTrue);
      expect(o[3].metin, 'bitti');
      expect(o[4].gorev, isFalse);
      expect(o[2].gorev, isNull);
    });

    test('girintili devam satırı önceki maddeye eklenir', () {
      final b = markdownAyristir('- uzun bir\n  madde\n- ikinci').single;
      expect(b.liste.map((e) => e.metin), ['uzun bir madde', 'ikinci']);
    });

    test('sekme girintisi dört boşluk sayılır', () {
      final b = markdownAyristir('- a\n\t- b').single;
      expect(b.liste.map((e) => e.duzey), [0, 2]);
    });

    test('boşluksuz tire liste değildir', () {
      expect(markdownAyristir('-5 derece').single.tur, MdTur.paragraf);
      expect(markdownAyristir('**kalın** başlangıç').single.tur, MdTur.paragraf);
    });
  });

  group('Çizgi, alıntı, tablo', () {
    test('***, - - - ve ___ çizgidir; paragraf altındaki --- paragrafa katılır', () {
      for (final c in ['***', '- - -', '___', '----------']) {
        expect(markdownAyristir(c).single.tur, MdTur.cizgi, reason: c);
      }
      final b = markdownAyristir('metin\n---');
      expect(b.single.tur, MdTur.paragraf);
    });

    test('iç içe alıntı', () {
      final b = markdownAyristir('> dış\n>> iç').single;
      expect(b.tur, MdTur.alinti);
      expect(b.cocuklar.first.tur, MdTur.paragraf);
      expect(b.cocuklar.last.tur, MdTur.alinti);
      expect(b.cocuklar.last.cocuklar.single.metin, 'iç');
    });

    test('hizalamalı tablo; boş satırda biter; kenar çizgisiz satırlar', () {
      final b = markdownAyristir('Ad | Yaş\n:--- | ---:\nAli | 9\n| Ayşe | 10 |\n\nsonra');
      expect(b.first.tur, MdTur.tablo);
      expect(b.first.tablo, [
        ['Ad', 'Yaş'],
        ['Ali', '9'],
        ['Ayşe', '10'],
      ]);
      expect(b.last.metin, 'sonra');
    });

    test('ayırıcı satırı olmayan | içeren satır paragraftır', () {
      expect(markdownAyristir('a | b\nc | d').single.tur, MdTur.paragraf);
    });
  });

  group('Satır içi', () {
    test('kelime içindeki _ ve * italik değildir', () {
      final s = _satirIci('degisken_adi_uzun ve 2*3*4');
      expect(s.length, 1);
      expect(_duz(s), 'degisken_adi_uzun ve 2*3*4');
    });

    test('kod içindeki ** kalın yapılmaz', () {
      final s = _satirIci('`**a**` x');
      expect(s.first.text, '**a**');
      expect(s.first.style?.fontWeight, isNot(FontWeight.w700));
    });

    test('kalın içinde italik', () {
      final s = _satirIci('**kalın _eğik_**');
      final egik = s.firstWhere((e) => e.text == 'eğik');
      expect(egik.style?.fontWeight, FontWeight.w700);
      expect(egik.style?.fontStyle, FontStyle.italic);
    });

    test('çıplak bağlantının sonundaki nokta bağlantıya katılmaz', () {
      String? acilan;
      final s = _satirIci('Bak: https://ornek.com/a.', baglanti: (u) => acilan = u);
      final b = s.firstWhere((e) => e.recognizer != null);
      expect(b.text, 'https://ornek.com/a');
      expect(_duz(s), 'Bak: https://ornek.com/a.');
      b.recognizer!.dispose();
      expect(acilan, isNull);
    });

    test('bağlantı verilmezse tanıyıcı kurulmaz', () {
      final s = _satirIci('[TürKod](https://ornek.com)');
      expect(s.single.text, 'TürKod');
      expect(s.single.recognizer, isNull);
    });

    test('adresinde parantez olan bağlantı (Vikipedi) bütün kalır', () {
      final adresler = <String>[];
      final s = _satirIci('[Python](https://tr.wikipedia.org/wiki/Python_(programlama_dili)) dili',
          baglanti: adresler.add);
      final b = s.firstWhere((e) => e.recognizer != null);
      (b.recognizer as dynamic).onTap();
      b.recognizer!.dispose();
      expect(adresler, ['https://tr.wikipedia.org/wiki/Python_(programlama_dili)']);
      expect(_duz(s), 'Python dili');
    });
  });

  test('önbellek: aynı metin aynı sonucu verir, eskiler çıkarılır', () {
    final ilk = markdownAyristirOnbellekli('önbellek ilk');
    expect(identical(markdownAyristirOnbellekli('önbellek ilk'), ilk), isTrue);
    for (var i = 0; i < 120; i++) {
      markdownAyristirOnbellekli('önbellek $i');
    }
    final yeniden = markdownAyristirOnbellekli('önbellek ilk');
    expect(identical(yeniden, ilk), isFalse);
    expect(yeniden.single.metin, 'önbellek ilk');
  });

  testWidgets('boş metin ve yalnızca boşluk hata vermez', (tester) async {
    for (final m in ['', '   \n\n  ', '```', '|', '>']) {
      await tester.pumpWidget(MaterialApp(home: Scaffold(body: MarkdownGorunum(m))));
      expect(tester.takeException(), isNull, reason: m);
    }
  });
}
