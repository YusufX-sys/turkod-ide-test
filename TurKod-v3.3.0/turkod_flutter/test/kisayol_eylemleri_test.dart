// Kısayol metni <-> tuş çevirisi (OzelKisayollar), varsayılan eylem listesi
// (buildAppActions) ve kısayollu ipucu metinleri.
import 'package:flutter/services.dart';
import 'package:flutter/widgets.dart' show SingleActivator;
import 'package:flutter_test/flutter_test.dart';
import 'package:turkod_ide/arayuz_turu.dart';
import 'package:turkod_ide/main.dart';
import 'package:turkod_ide/platform_ayarlari.dart';

/// Karşılaştırma için tuş + değiştiriciler.
(int, bool, bool, bool, bool) _imza(SingleActivator a) =>
    (a.trigger.keyId, a.control, a.shift, a.alt, a.meta);

void main() {
  tearDown(() => OzelKisayollar.ayarla(const {}));

  group('OzelKisayollar.coz', () {
    test('değiştiriciler büyük/küçük harf ve boşluktan etkilenmez', () {
      final a = OzelKisayollar.coz(' ctrl + SHIFT + alt + k ')!;
      expect(a.trigger, LogicalKeyboardKey.keyK);
      expect((a.control, a.shift, a.alt, a.meta), (true, true, true, false));
    });

    test('Win ve Cmd ikisi de meta tuşudur', () {
      expect(OzelKisayollar.coz('Win+E')!.meta, isTrue);
      expect(OzelKisayollar.coz('Cmd+E')!.meta, isTrue);
      expect(OzelKisayollar.coz('Cmd+E')!.control, isFalse);
    });

    test('boş, sonu + ile biten ve bilinmeyen tuş adı çözülmez', () {
      expect(OzelKisayollar.coz(''), isNull);
      expect(OzelKisayollar.coz('Ctrl+'), isNull);
      expect(OzelKisayollar.coz('Ctrl+Bilinmeyen Tuş'), isNull);
    });

    test('"Plus" artı tuşudur (eski "Ctrl++" kaydı çözülmez)', () {
      expect(OzelKisayollar.coz('Ctrl+Plus')!.trigger, LogicalKeyboardKey.add);
      expect(OzelKisayollar.coz('Ctrl++'), isNull);
    });

    test('özel tuş adları', () {
      const beklenen = {
        'Up': LogicalKeyboardKey.arrowUp,
        'Down': LogicalKeyboardKey.arrowDown,
        'Left': LogicalKeyboardKey.arrowLeft,
        'Right': LogicalKeyboardKey.arrowRight,
        'PageUp': LogicalKeyboardKey.pageUp,
        'PageDown': LogicalKeyboardKey.pageDown,
        'Enter': LogicalKeyboardKey.enter,
        'Space': LogicalKeyboardKey.space,
        'Tab': LogicalKeyboardKey.tab,
        'Delete': LogicalKeyboardKey.delete,
        'Home': LogicalKeyboardKey.home,
        'End': LogicalKeyboardKey.end,
        '/': LogicalKeyboardKey.slash,
        'F5': LogicalKeyboardKey.f5,
        'F12': LogicalKeyboardKey.f12,
        'Escape': LogicalKeyboardKey.escape,
      };
      beklenen.forEach((ad, tus) {
        expect(OzelKisayollar.coz('Ctrl+$ad')?.trigger, tus, reason: ad);
      });
    });

    test('Türkçe harfler: Ş Ğ Ü Ç Ö küçük harfin tuşudur; İ ve I, i tuşudur', () {
      for (final (b, k) in const [
        ('Ş', 'ş'),
        ('Ğ', 'ğ'),
        ('Ü', 'ü'),
        ('Ç', 'ç'),
        ('Ö', 'ö'),
        ('ş', 'ş'),
      ]) {
        expect(OzelKisayollar.coz('Ctrl+$b')?.trigger.keyId, k.runes.first, reason: b);
      }
      expect(OzelKisayollar.coz('Ctrl+İ')?.trigger, LogicalKeyboardKey.keyI);
      expect(OzelKisayollar.coz('Ctrl+I')?.trigger, LogicalKeyboardKey.keyI);
      expect(OzelKisayollar.coz('Ctrl+ı')?.trigger.keyId, 'ı'.runes.first);
    });
  });

  group('OzelKisayollar.metin -> coz gidiş-dönüşü', () {
    void gidisDonus(SingleActivator a) {
      final m = OzelKisayollar.metin(a);
      final c = OzelKisayollar.coz(m);
      expect(c, isNotNull, reason: m);
      expect(_imza(c!), _imza(a), reason: m);
    }

    test('Türkçe harfler (Ş Ğ Ü Ç Ö)', () {
      for (final h in ['ş', 'ğ', 'ü', 'ç', 'ö']) {
        gidisDonus(SingleActivator(LogicalKeyboardKey(h.runes.first), control: true));
      }
    });

    test('noktasız ı (Türkçe klavyedeki ı tuşu) i tuşuna dönüşmez', () {
      // Türkçe klavyede ı tuşunun mantıksal tuşu U+0131'dir. Kısayol penceresi
      // yakalanan tuşu OzelKisayollar.metin ile kaydeder, coz ile geri okur.
      gidisDonus(SingleActivator(LogicalKeyboardKey('ı'.runes.first), control: true));
    });

    test('artı tuşu ve meta (Win/Cmd) tuşu', () {
      gidisDonus(const SingleActivator(LogicalKeyboardKey.add, control: true));
      gidisDonus(const SingleActivator(LogicalKeyboardKey.keyE, meta: true));
      gidisDonus(const SingleActivator(LogicalKeyboardKey.keyE,
          control: true, shift: true, alt: true, meta: true));
    });

    test('harf, rakam, F tuşları ve gezinme tuşları', () {
      final tuslar = <LogicalKeyboardKey>[
        for (var c = 'a'.codeUnitAt(0); c <= 'z'.codeUnitAt(0); c++)
          LogicalKeyboardKey(c),
        for (var c = '0'.codeUnitAt(0); c <= '9'.codeUnitAt(0); c++)
          LogicalKeyboardKey(c),
        LogicalKeyboardKey.f1, LogicalKeyboardKey.f2, LogicalKeyboardKey.f3,
        LogicalKeyboardKey.f4, LogicalKeyboardKey.f5, LogicalKeyboardKey.f6,
        LogicalKeyboardKey.f7, LogicalKeyboardKey.f8, LogicalKeyboardKey.f9,
        LogicalKeyboardKey.f10, LogicalKeyboardKey.f11, LogicalKeyboardKey.f12,
        LogicalKeyboardKey.arrowUp, LogicalKeyboardKey.arrowDown,
        LogicalKeyboardKey.arrowLeft, LogicalKeyboardKey.arrowRight,
        LogicalKeyboardKey.pageUp, LogicalKeyboardKey.pageDown,
        LogicalKeyboardKey.home, LogicalKeyboardKey.end,
        LogicalKeyboardKey.enter, LogicalKeyboardKey.space, LogicalKeyboardKey.tab,
        LogicalKeyboardKey.delete, LogicalKeyboardKey.escape,
        LogicalKeyboardKey.backspace, LogicalKeyboardKey.insert,
        LogicalKeyboardKey.slash, LogicalKeyboardKey.comma,
        LogicalKeyboardKey.period, LogicalKeyboardKey.minus,
        LogicalKeyboardKey.equal, LogicalKeyboardKey.semicolon,
        LogicalKeyboardKey.bracketLeft, LogicalKeyboardKey.bracketRight,
        LogicalKeyboardKey.backslash, LogicalKeyboardKey.quote,
        LogicalKeyboardKey.backquote,
      ];
      for (final t in tuslar) {
        gidisDonus(SingleActivator(t, control: true, shift: true));
      }
    });

    test('Klavye Kısayolları penceresinin yakalayabileceği her bilinen tuş geri okunur',
        () {
      final bozuk = <String>[];
      for (final k in LogicalKeyboardKey.knownLogicalKeys) {
        // Değiştirici tuşların kendisi kısayolun son tuşu olamaz; etiketi
        // olmayan tuş metne çevrilemez.
        if (LogicalKeyboardKey.collapseSynonyms({k}).any((s) =>
                s == LogicalKeyboardKey.control ||
                s == LogicalKeyboardKey.shift ||
                s == LogicalKeyboardKey.alt ||
                s == LogicalKeyboardKey.meta) ||
            k.keyLabel.isEmpty) {
          continue;
        }
        final a = SingleActivator(k, control: true);
        final m = OzelKisayollar.metin(a);
        final c = OzelKisayollar.coz(m);
        if (c == null || c.trigger != k) {
          bozuk.add('${k.debugName} -> "$m" -> ${c?.trigger.debugName}');
        }
      }
      expect(bozuk, isEmpty, reason: bozuk.join('\n'));
    });
  });

  group('OzelKisayollar.goster', () {
    test('ok, sayfa, boşluk, sil ve artı Türkçe gösterilir', () {
      expect(OzelKisayollar.goster('Ctrl+Alt+Down'), 'Ctrl+Alt+Aşağı');
      expect(OzelKisayollar.goster('Alt+Up'), 'Alt+Yukarı');
      expect(OzelKisayollar.goster('Ctrl+PageDown'), 'Ctrl+Sayfa Aşağı');
      expect(OzelKisayollar.goster('Ctrl+Space'), 'Ctrl+Boşluk');
      expect(OzelKisayollar.goster('Shift+Delete'), 'Shift+Sil');
      expect(OzelKisayollar.goster('Ctrl+Plus'), 'Ctrl++');
      expect(OzelKisayollar.goster(''), '');
      expect(OzelKisayollar.goster('F5'), 'F5');
    });
  });

  group('OzelKisayollar.ayarla / uygula', () {
    test('aynı tablo sürümü artırmaz; değişen tablo artırır', () {
      OzelKisayollar.ayarla({'file.save': 'Ctrl+Alt+S'});
      final s = OzelKisayollar.surum;
      OzelKisayollar.ayarla({'file.save': 'Ctrl+Alt+S'});
      expect(OzelKisayollar.surum, s);
      OzelKisayollar.ayarla({'file.save': 'Ctrl+Alt+D'});
      expect(OzelKisayollar.surum, s + 1);
    });

    test('ham ayar Map değilse ya da değer null ise bozulmaz', () {
      OzelKisayollar.ayarla('bozuk');
      expect(OzelKisayollar.tablo, isEmpty);
      OzelKisayollar.ayarla({'file.save': null});
      expect(OzelKisayollar.tablo, {'file.save': ''});
      final a = buildAppActions().firstWhere((a) => a.id == 'file.save');
      expect(a.activator, isNull);
      expect(a.shortcut, '');
    });

    test('çözülemeyen kayıtlı kısayol eylemin kısayolunu boşaltır, etiketini korur', () {
      final once = buildAppActions().firstWhere((a) => a.id == 'file.save');
      OzelKisayollar.ayarla({'file.save': 'Ctrl+Bilinmeyen'});
      final a = buildAppActions().firstWhere((a) => a.id == 'file.save');
      expect(a.shortcut, '');
      expect(a.activator, isNull);
      expect(a.label, once.label);
      expect(a.menu, once.menu);
      expect(a.icon, once.icon);
    });

    test('eklenti eyleminin kısayolu değişince eklenti bilgisi korunur', () {
      final eklentili = buildAppActions().where((a) => a.eklenti != null).toList();
      if (eklentili.isEmpty) return;
      final hedef = eklentili.first;
      OzelKisayollar.ayarla({hedef.id: 'Ctrl+Alt+Shift+F9'});
      final a = buildAppActions().firstWhere((a) => a.id == hedef.id);
      expect(a.eklenti, hedef.eklenti);
      expect(a.shortcut, 'Ctrl+Alt+Shift+F9');
    });

    test('Türkçe harfle atanan kısayol kaybolmaz', () {
      OzelKisayollar.ayarla({'file.save': 'Ctrl+Ş'});
      final a = buildAppActions().firstWhere((a) => a.id == 'file.save');
      expect(a.activator?.trigger.keyId, 'ş'.runes.first);
      expect(a.shortcut, 'Ctrl+Ş');
    });
  });

  group('buildAppActions (varsayılan eylemler)', () {
    final eylemler = buildAppActions();

    test('her eylemin kimliği benzersiz ve "bölüm.ad" biçiminde', () {
      final gorulen = <String>{};
      final tekrar = <String>[];
      for (final a in eylemler) {
        if (!gorulen.add(a.id)) tekrar.add(a.id);
        expect(RegExp(r'^[a-z_]+\.[a-z_0-9]+$').hasMatch(a.id), isTrue, reason: a.id);
      }
      expect(tekrar, isEmpty);
    });

    test('her eylemin etiketi dolu; menüdeki eylemin menüsü dolu', () {
      for (final a in eylemler) {
        expect(a.label.trim(), isNotEmpty, reason: a.id);
        if (a.menu != null) expect(a.menu!.trim(), isNotEmpty, reason: a.id);
      }
    });

    test('kısayol metni tetikleyiciyle aynı tuşu anlatır', () {
      for (final a in eylemler) {
        final t = a.activator;
        if (t == null) continue;
        expect(a.shortcut, isNotEmpty, reason: '${a.id}: tetikleyici var, metin yok');
        final c = OzelKisayollar.coz(a.shortcut);
        expect(c, isNotNull, reason: '${a.id}: "${a.shortcut}" çözülemedi');
        expect(_imza(c!), _imza(t), reason: '${a.id}: "${a.shortcut}"');
      }
    });

    test('aynı tuş iki eyleme atanmamış (bu sistemde)', () {
      final sahip = <(int, bool, bool, bool, bool), String>{};
      final cakisan = <String>[];
      for (final a in eylemler) {
        final t = a.activator;
        if (t == null) continue;
        final onceki = sahip[_imza(t)];
        if (onceki != null) cakisan.add('${a.shortcut}: $onceki / ${a.id}');
        sahip[_imza(t)] = a.id;
      }
      expect(cakisan, isEmpty, reason: cakisan.join('\n'));
    });

    test('macOS çevirisinden sonra da aynı tuş iki eyleme atanmamış', () {
      // Varsayılan eylemler Ctrl ile yazılır; macOS'ta Ctrl -> Cmd ve
      // sistemKisayolIstisnasi uygulanır (main.dart _sistemeUygunEylem).
      if (suankiIsletim == Isletim.macos) return; // yukarıdaki test bunu sınar
      final sahip = <(int, bool, bool, bool, bool), String>{};
      final cakisan = <String>[];
      for (final a in eylemler) {
        final ist = sistemKisayolIstisnasi(a.id, Isletim.macos);
        final t = ist != null
            ? ist.activator
            : (a.activator == null ? null : platformKisayolu(a.activator!, Isletim.macos));
        if (t == null) continue;
        expect(t.control, isFalse, reason: '${a.id}: macOS\'ta Ctrl kaldı');
        final onceki = sahip[_imza(t)];
        if (onceki != null) cakisan.add('${a.id} / $onceki');
        sahip[_imza(t)] = a.id;
      }
      expect(cakisan, isEmpty, reason: cakisan.join('\n'));
    });

    test('macOS\'ta çalışırken hiçbir kısayolda Ctrl kalmaz', () {
      if (suankiIsletim != Isletim.macos) return;
      for (final a in eylemler) {
        expect(a.activator?.control ?? false, isFalse, reason: a.id);
        expect(a.shortcut.split('+').contains('Ctrl'), isFalse, reason: a.id);
      }
    });

    test('ipuçlarında ve turda geçen eylem kimlikleri gerçekten var', () {
      final kimlikler = {for (final a in eylemler) a.id};
      final metinler = <String>[
        ...kKarsilamaIpuclari,
        for (final t in varsayilanTurAdimlari()) ...[t.metin, t.ipucu ?? ''],
      ];
      final kullanilan = <String>{
        for (final m in metinler)
          for (final e in RegExp(r'\{([a-z_]+\.[a-z_]+)\}').allMatches(m)) e[1]!,
        // Araç çubuğu ve hata ayıklama düğmelerinin ipuçları
        'view.explorer', 'view.terminal', 'view.ai', 'edit.find_in_files',
        'tools.shell', 'file.new_tab', 'run.debug_start', 'run.debug_pause',
        'run.debug_step', 'run.debug_step_into', 'run.debug_step_out',
        'run.debug_stop',
      };
      expect(kullanilan.difference(kimlikler), isEmpty);
    });

    test('eylemlerin kısayolları varsayılan olarak boş değil (temel komutlar)', () {
      final m = {for (final a in eylemler) a.id: a};
      for (final id in ['file.save', 'file.open_file', 'file.new_tab', 'run.run']) {
        expect(m[id]?.shortcut, isNotEmpty, reason: id);
        expect(m[id]?.activator, isNotNull, reason: id);
      }
    });
  });

  group('kisayolluIpucu / kisayolluIpucuMetni', () {
    String kisayol(String id) => OzelKisayollar.goster(
        buildAppActions().firstWhere((a) => a.id == id).shortcut);

    test('yer tutucusuz metin olduğu gibi döner', () {
      expect(kisayolluIpucuMetni('Kısayol yok'), 'Kısayol yok');
      expect(kisayolluIpucuMetni(''), '');
    });

    test('yer tutucu eylemin şu anki kısayoluyla değişir', () {
      expect(kisayolluIpucuMetni('Çalıştır: {run.run}.'), 'Çalıştır: ${kisayol('run.run')}.');
      expect(kisayolluIpucuMetni('Kaydet ({file.save})'), 'Kaydet (${kisayol('file.save')})');
    });

    test('kullanıcı kısayolu değiştirince ipucu da değişir', () {
      expect(kisayolluIpucu('Kaydet', 'file.save'), 'Kaydet (${kisayol('file.save')})');
      OzelKisayollar.ayarla({'file.save': 'Ctrl+Alt+Down'});
      expect(kisayolluIpucu('Kaydet', 'file.save'), 'Kaydet (Ctrl+Alt+Aşağı)');
      expect(kisayolluIpucuMetni('Kaydet: {file.save}'), 'Kaydet: Ctrl+Alt+Aşağı');
    });

    test('kısayolu kaldırılmış eylem: parantezli yer tutucu silinir, düz olan ipucunu gizler',
        () {
      OzelKisayollar.ayarla({'run.run': ''});
      expect(kisayolluIpucu('Çalıştır', 'run.run'), 'Çalıştır');
      expect(kisayolluIpucuMetni('Kodu çalıştırır ({run.run}); durdurur.'),
          'Kodu çalıştırır; durdurur.');
      expect(kisayolluIpucuMetni('Şu tuşlara bas: {run.run}.'), isNull);
    });

    test('bilinmeyen eylem kimliği kısayolsuz sayılır', () {
      expect(kisayolluIpucu('Yok', 'yok.boyle'), 'Yok');
      expect(kisayolluIpucuMetni('X ({yok.boyle})'), 'X');
    });

    test('birden çok yer tutucu', () {
      final m = kisayolluIpucuMetni('{file.save} ve {run.run}');
      expect(m, '${kisayol('file.save')} ve ${kisayol('run.run')}');
    });
  });

  group('Tur ve karşılama metinleri', () {
    test('her tur adımının başlığı ve metni dolu; ilk adım hedefsiz', () {
      final adimlar = varsayilanTurAdimlari();
      expect(adimlar, isNotEmpty);
      expect(adimlar.first.hedef, isNull);
      for (final a in adimlar) {
        expect(a.baslik.trim(), isNotEmpty);
        expect(a.metin.trim(), isNotEmpty);
        if (a.ipucu != null) expect(a.ipucu!.trim(), isNotEmpty);
      }
      // Hedefler benzersiz (aynı bölge iki kez anlatılmaz).
      final hedefler = [for (final a in adimlar) if (a.hedef != null) a.hedef];
      expect(hedefler.toSet().length, hedefler.length);
    });

    test('macOS\'ta tur metinlerinde Ctrl kalmaz', () {
      for (final a in varsayilanTurAdimlari()) {
        for (final m in [a.metin, a.ipucu ?? '']) {
          expect(kisayolluMetin(m, Isletim.macos).contains('Ctrl+'), isFalse, reason: m);
        }
      }
    });

    test('varsayılan tur çevirici yer tutucuları siler', () {
      expect(turKisayolCevirici('çalıştırır ({run.run}); kare'), 'çalıştırır; kare');
      expect(turKisayolCevirici('açılır ({file.new_tab}).'), 'açılır.');
    });

    test('karşılama ipuçları: kısayollar yerine konunca yer tutucu kalmaz', () {
      for (final i in kKarsilamaIpuclari) {
        final m = kisayolluIpucuMetni(i);
        expect(m, isNotNull, reason: i);
        expect(m!.contains('{'), isFalse, reason: m);
        expect(m.contains('}'), isFalse, reason: m);
      }
    });
  });
}
