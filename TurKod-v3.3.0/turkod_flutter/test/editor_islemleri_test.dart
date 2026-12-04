// Editör komutları (yorum satırı yap, satırı çoğalt / taşı, satıra git,
// imleçteki kelime) ve küçük veri sınıfları.
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:turkod_ide/main.dart';

TextEditingController _c(String t, int bas, [int? son]) => TextEditingController.fromValue(
    TextEditingValue(text: t, selection: TextSelection(baseOffset: bas, extentOffset: son ?? bas)));

void main() {
  group('Yorum işareti dile göre', () {
    test('toggleComment yorum isareti yok: metin değişmez', () {
      final c = _c('a', 0);
      toggleComment(c, yorumIsareti: null);
      expect(c.text, 'a');
    });
    test('toggleComment ozel isaret', () {
      final c = _c('a', 0);
      toggleComment(c, yorumIsareti: '--');
      expect(c.text, '-- a');
      toggleComment(c, yorumIsareti: '--');
      expect(c.text, 'a');
    });
  });

  group('Yorum satırı yap / kaldır', () {
    test('tek satır: başına "# " eklenir, tekrar basınca kalkar', () {
      final c = _c('yazdır(1)', 3);
      toggleComment(c);
      expect(c.text, '# yazdır(1)');
      toggleComment(c);
      expect(c.text, 'yazdır(1)');
    });

    test('girintili satırlar: girinti korunur', () {
      final c = _c('eğer x:\n    yazdır(x)', 0, 21);
      toggleComment(c);
      expect(c.text, '# eğer x:\n#     yazdır(x)');
      toggleComment(c);
      expect(c.text, 'eğer x:\n    yazdır(x)');
      final d = _c('    # yazdır(x)', 6);
      toggleComment(d);
      expect(d.text, '    yazdır(x)');
    });

    test('boş satırlara dokunulmaz; karışık seçimde hepsi yorum olur', () {
      final c = _c('a\n\n# b\nc', 0, 8);
      toggleComment(c);
      expect(c.text, '# a\n\n# # b\n# c');
    });

    test('seçim değişen satırları kapsar', () {
      final c = _c('a\nb\nc', 2, 3);
      toggleComment(c);
      expect(c.text, 'a\n# b\nc');
      expect(c.selection, const TextSelection(baseOffset: 2, extentOffset: 5));
    });

    test('seçim alt satırın başında bitiyorsa o satır yorum yapılmaz', () {
      // Fareyle iki satır seçilince seçim üçüncü satırın 0. sütununda biter;
      // VS Code / PyCharm gibi editörler o satıra dokunmaz.
      final c = _c('a\nb\nc', 0, 4); // "a\nb\n" seçili
      toggleComment(c);
      expect(c.text, '# a\n# b\nc');
    });

    test('null denetleyici yok sayılır', () {
      toggleComment(null);
      duplicateCurrentLine(null);
      moveCurrentLine(null, true);
    });
  });

  group('Satırı çoğalt', () {
    test('imlecin satırı alta kopyalanır, imleç aynı sütunda kopyaya geçer', () {
      final c = _c('bir\niki\nüç', 5); // "iki"nin "k"si
      duplicateCurrentLine(c);
      expect(c.text, 'bir\niki\niki\nüç');
      expect(c.selection.baseOffset, 9);
      expect(c.text.substring(c.selection.baseOffset), 'ki\nüç');
    });

    test('çok satırlı seçim blok olarak çoğaltılır', () {
      final c = _c('a\nb\nc', 0, 3);
      duplicateCurrentLine(c);
      expect(c.text, 'a\nb\na\nb\nc');
    });

    test('son satır ve boş metin', () {
      final c = _c('x', 1);
      duplicateCurrentLine(c);
      expect(c.text, 'x\nx');
      final b = _c('', 0);
      duplicateCurrentLine(b);
      expect(b.text, '\n');
    });
  });

  group('Satırı taşı', () {
    test('yukarı / aşağı; imleç sütunu korunur', () {
      final c = _c('bir\niki\nüç', 6); // "iki" sütun 2
      moveCurrentLine(c, true);
      expect(c.text, 'iki\nbir\nüç');
      expect(c.selection.baseOffset, 2);
      moveCurrentLine(c, false);
      expect(c.text, 'bir\niki\nüç');
      expect(c.selection.baseOffset, 6);
    });

    test('ilk satır yukarı, son satır aşağı gitmez', () {
      final c = _c('a\nb', 0);
      moveCurrentLine(c, true);
      expect(c.text, 'a\nb');
      final d = _c('a\nb', 3);
      moveCurrentLine(d, false);
      expect(d.text, 'a\nb');
    });

    test('kısa satırla yer değişince imleç satır sonuna sıkıştırılır', () {
      final c = _c('uzun satır\nk', 9);
      moveCurrentLine(c, false);
      expect(c.text, 'k\nuzun satır');
      expect(c.selection.baseOffset, 2 + 9);
    });
  });

  group('Satıra git ve imlecin satırı', () {
    test('geçerli satıra gider; geçersizse imleç kıpırdamaz', () {
      final c = _c('a\nbb\nccc', 0);
      jumpToLineIn(c, 3);
      expect(c.selection.baseOffset, 5);
      expect(cursorLineOf(c), 3);
      jumpToLineIn(c, 0);
      jumpToLineIn(c, 4);
      expect(c.selection.baseOffset, 5);
      jumpToLineIn(c, 1);
      expect(cursorLineOf(c), 1);
    });

    test('geçersiz seçimde satır 1', () {
      final c = TextEditingController(text: 'a\nb');
      c.selection = const TextSelection.collapsed(offset: -1);
      expect(cursorLineOf(c), 1);
    });
  });

  group('İmleçteki kelime (Tanıma Git, Adı Değiştir)', () {
    test('Türkçe harfli ad bütün alınır', () {
      expect(imlectekiKelime(_c('yazdır(sayı_çarpımı)', 10)), 'sayı_çarpımı');
      expect(imlectekiKelime(_c('İşlem = 1', 0)), 'İşlem');
      expect(imlectekiKelime(_c('ağaç', 4)), 'ağaç');
    });

    test('seçim varsa seçili metin; boşluk ya da işaret üstünde null', () {
      expect(imlectekiKelime(_c('a = b + c', 0, 5)), 'a = b');
      expect(imlectekiKelime(_c('a  b', 2)), isNull);
      expect(imlectekiKelime(_c('(', 0)), isNull);
      expect(imlectekiKelime(_c('a   b', 1, 4)), isNull);
      expect(imlectekiKelime(null), isNull);
    });
  });

  group('Veri sınıfları', () {
    test('EditorTab: adsız, özel sekme ve PDF', () {
      final adsiz = EditorTab(path: 'untitled:1', name: 'Adsız', content: '');
      expect(adsiz.isUntitled, isTrue);
      expect(adsiz.filePath, isNull);
      final ayar = EditorTab(path: kSettingsPath, name: 'Ayarlar', content: '');
      expect(ayar.filePath, isNull);
      final pdf = EditorTab(path: 'a/Kitap.PDF', name: 'Kitap.PDF', content: '');
      expect(pdf.isPdf, isTrue);
      expect(pdf.filePath, 'a/Kitap.PDF');
      expect(adsiz.id == ayar.id, isFalse);
    });

    test('AiMessage düz metni kod bloklarını çitle yazar', () {
      final m = AiMessage(role: AiRole.assistant, parts: [
        AiPart(type: 'metin', content: 'Örnek:'),
        AiPart(type: 'kod', content: 'yazdır(1)', language: 'turkod'),
        AiPart(type: 'kod', content: 'x'),
      ]);
      expect(m.duzMetin, 'Örnek:\n\n```turkod\nyazdır(1)\n```\n\n```\nx\n```');
    });

    test('FixReport: eksik alanlar ve bozuk ögeler', () {
      expect(FixReport.fromJson(null), isNull);
      expect(FixReport.fromJson('x'), isNull);
      final r = FixReport.fromJson({
        'ozet': 'Tamam',
        'durum': 'ok',
        'saglik': 92.6,
        'duzeltmeler': [
          {'satir': 3, 'baslik': 'Girinti', 'guven': 80, 'seviye': 'hata'},
          'bozuk',
          {'baslik': 'Satırsız'},
        ],
        'dusunceler': ['bir', 2],
      })!;
      expect(r.summary, 'Tamam');
      expect(r.health, 92);
      expect(r.runs, 0);
      expect(r.fixes.length, 2);
      expect(r.fixes.first.line, 3);
      expect(r.fixes.first.level, 'hata');
      expect(r.fixes.last.line, isNull);
      expect(r.fixes.last.level, 'bilgi');
      expect(r.warnings, isEmpty);
      expect(r.thoughts, ['bir', '2']);
      expect(FixItem.listFrom('liste değil'), isEmpty);
    });

    test('FileNode varsayılanları', () {
      final n = FileNode(name: 'a', path: '/a', isDir: true);
      expect(n.children, isEmpty);
      expect(n.expanded || n.loaded, isFalse);
      expect(n.fazlaOge, 0);
    });
  });
}
