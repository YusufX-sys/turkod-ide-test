// UiProvider (panel düzeni, bildirimler, durum çubuğu, Bul kutusu) ve
// ConnectionProvider; zamanlayıcılar testWidgets'ın sahte saatiyle ilerler.
import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:turkod_ide/main.dart';

/// Bağlantı durumunu elle değiştirilebilen sahte arka uç (ağ yok).
class _SahteBaglanti extends BackendService {
  final kontrol = StreamController<bool>.broadcast();
  bool bagli = false;
  @override
  bool get isConnected => bagli;
  @override
  Stream<bool> get connectionStream => kontrol.stream;
}

void main() {
  group('Panel düzeni', () {
    test('kaydedilen düzen geri yüklenince aynısı olur', () {
      final ui = UiProvider()
        ..sidebarWidth = 300
        ..aiWidth = 400
        ..terminalHeight = 200
        ..showAi = false;
      ui.solPanelSec('eklentiler');
      ui.panelleriDegistir('gezgin', 'ai');
      final kayit = ui.layoutSnapshot();
      final yeni = UiProvider()..applyLayout(kayit);
      expect(yeni.layoutSnapshot(), kayit);
      expect(yeni.panelSirasi, ['ai', 'editor', 'gezgin']);
      expect(yeni.solPanel, 'eklentiler');
      ui.dispose();
      yeni.dispose();
    });

    test('bozuk ya da sınır dışı değerler sınırlanır / yok sayılır', () {
      final ui = UiProvider();
      ui.applyLayout('bozuk');
      expect(ui.layoutSnapshot()['gezgin_genislik'], 240);
      ui.applyLayout({
        'gezgin': 'evet',
        'sol_panel': 'bilinmeyen',
        'gezgin_genislik': 5000,
        'ai_genislik': 10,
        'terminal_yukseklik': -3,
        'panel_sirasi': ['gezgin', 'gezgin', 'ai'],
      });
      expect(ui.showExplorer, isTrue);
      expect(ui.solPanel, 'gezgin');
      expect(ui.sidebarWidth, 420);
      expect(ui.aiWidth, 280);
      expect(ui.terminalHeight, 120);
      expect(ui.panelSirasi, UiProvider.varsayilanPanelSirasi);
      expect(ui.panelSirasiVarsayilan, isTrue);
      ui.setSidebarWidth(1);
      ui.setAiWidth(9999);
      ui.setTerminalHeight(300);
      expect((ui.sidebarWidth, ui.aiWidth, ui.terminalHeight), (180.0, 640.0, 300.0));
      ui.dispose();
    });

    test('panel sırası: yer değiştirme, geçersiz sıra, sıfırlama', () {
      final ui = UiProvider();
      ui.yanPanelleriDegistir();
      expect(ui.panelSirasi, ['ai', 'editor', 'gezgin']);
      expect(ui.panelSirasiVarsayilan, isFalse);
      ui.panelleriDegistir('ai', 'ai');
      ui.panelleriDegistir('yok', 'ai');
      expect(ui.panelSirasi, ['ai', 'editor', 'gezgin']);
      ui.panelSirasiAyarla(['editor', 'ai']);
      ui.panelSirasiAyarla(['editor', 'ai', 'x']);
      expect(ui.panelSirasi, ['ai', 'editor', 'gezgin']);
      ui.panelSirasiAyarla(['editor', 'gezgin', 'ai']);
      expect(ui.panelSirasi, ['editor', 'gezgin', 'ai']);
      ui.panelSirasiniSifirla();
      expect(ui.panelSirasiVarsayilan, isTrue);
      ui.dispose();
    });

    test('Gezgin kısayolu ve aktivite çubuğu', () {
      final ui = UiProvider();
      ui.solPanelSec('eklentiler');
      expect((ui.showExplorer, ui.solPanel), (true, 'eklentiler'));
      // Eklentiler açıkken Gezgin kısayolu Gezgin'e geçer (kapatmaz).
      ui.toggleExplorer();
      expect((ui.showExplorer, ui.solPanel), (true, 'gezgin'));
      ui.toggleExplorer();
      expect(ui.showExplorer, isFalse);
      ui.solPanelSec('gezgin');
      expect(ui.showExplorer, isTrue);
      ui.solPanelSec('gezgin');
      expect(ui.showExplorer, isFalse);
      ui.toggleAi();
      expect(ui.showAi, isFalse);
      ui.yanSekmeAyarla('t1');
      expect(ui.yanSekmeId, 't1');
      ui.dispose();
    });
  });

  group('Terminal paneli', () {
    test('Ayarlar sekmesinde terminal açılmaz, bildirim verilir', () {
      final ui = UiProvider();
      ui.sekmeDegisti(kSettingsPath, true);
      ui.toggleTerminal();
      ui.revealTerminal();
      ui.focusTerminal();
      expect(ui.showTerminal, isFalse);
      expect(ui.consumeTerminalFocus(), isFalse);
      expect(ui.toastHistory.length, 3);
      expect(ui.toast, contains('Ayarlar sekmesinin terminali yok'));
      ui.dispose();
    });

    test('focusTerminal odak isteğini bir kez verir', () {
      final ui = UiProvider();
      ui.sekmeDegisti('t1', false);
      final once = ui.terminalFocusTick;
      ui.focusTerminal();
      expect(ui.showTerminal, isTrue);
      expect(ui.terminalFocusTick, once + 1);
      expect(ui.consumeTerminalFocus(), isTrue);
      expect(ui.consumeTerminalFocus(), isFalse);
      // Açıkken revealTerminal bir şey değiştirmez.
      ui.revealTerminal();
      expect(ui.showTerminal, isTrue);
      ui.dispose();
    });
  });

  group('Bildirimler ve durum çubuğu', () {
    testWidgets('bildirim 6 sn sonra kalkar, geçmişte kalır', (tester) async {
      final ui = UiProvider();
      ui.showToast('Kaydedildi', SnackKind.success);
      expect(ui.toast, 'Kaydedildi');
      expect(ui.toastKind, SnackKind.success);
      await tester.pump(const Duration(seconds: 5));
      expect(ui.toast, 'Kaydedildi');
      await tester.pump(const Duration(seconds: 2));
      expect(ui.toast, isNull);
      expect(ui.toastHistory.single.message, 'Kaydedildi');
      expect(RegExp(r'^\d\d:\d\d:\d\d$').hasMatch(ui.toastHistory.single.timeText), isTrue);
      ui.dispose();
    });

    testWidgets('yeni bildirim süreyi baştan başlatır; geçmiş açılınca kalkar',
        (tester) async {
      final ui = UiProvider();
      ui.showToast('bir', SnackKind.info);
      await tester.pump(const Duration(seconds: 4));
      ui.showToast('iki', SnackKind.error);
      await tester.pump(const Duration(seconds: 4));
      expect(ui.toast, 'iki');
      ui.toggleToastHistory();
      expect(ui.toastHistoryOpen, isTrue);
      expect(ui.toast, isNull);
      expect(ui.toastHistory.map((t) => t.message), ['iki', 'bir']);
      ui.clearToastHistory();
      expect(ui.toastHistory, isEmpty);
      ui.showToast('üç', SnackKind.info);
      ui.dismissToast();
      expect(ui.toast, isNull);
      await tester.pump(const Duration(seconds: 7));
      ui.dispose();
    });

    test('geçmiş en çok 200 bildirim tutar, en yenisi başta', () {
      final ui = UiProvider();
      for (var i = 0; i < 250; i++) {
        ui.showToast('b$i', SnackKind.info);
      }
      expect(ui.toastHistory.length, 200);
      expect(ui.toastHistory.first.message, 'b249');
      expect(ui.toastHistory.last.message, 'b50');
      ui.dispose();
    });

    testWidgets('flashStatus 4 sn sonra "Hazır"a döner', (tester) async {
      final ui = UiProvider();
      ui.flashStatus('Kaydedildi');
      expect(ui.statusMessage, 'Kaydedildi');
      await tester.pump(const Duration(seconds: 3));
      ui.flashStatus('Çalışıyor');
      await tester.pump(const Duration(seconds: 3));
      expect(ui.statusMessage, 'Çalışıyor');
      await tester.pump(const Duration(seconds: 2));
      expect(ui.statusMessage, 'Hazır');
      ui.setStatus('Program çalışıyor');
      expect(ui.statusMessage, 'Program çalışıyor');
      ui.dispose();
    });

    test('imleç konumu toplu bildirilir (aynı karede tek bildirim)', () async {
      final ui = UiProvider();
      var bildirim = 0;
      ui.addListener(() => bildirim++);
      ui.setCursor(3, 4);
      ui.setCursor(5, 6);
      expect(ui.cursorLine, 1);
      await Future<void>.delayed(Duration.zero);
      expect((ui.cursorLine, ui.cursorColumn), (5, 6));
      expect(bildirim, 1);
      ui.setCursor(5, 6);
      await Future<void>.delayed(Duration.zero);
      expect(bildirim, 1);
      ui.dispose();
    });

    test('sözdizimi durumu ve sorunlar değişmeyince bildirim yok', () {
      final ui = UiProvider();
      var bildirim = 0;
      ui.addListener(() => bildirim++);
      ui.setSyntaxStatus('Sözdizimi doğru');
      ui.setSyntaxStatus('Sözdizimi doğru');
      expect(bildirim, 1);
      ui.setSorunlar(const []);
      expect(bildirim, 1);
      ui.dispose();
    });
  });

  group('Bul kutusu', () {
    test('seçili metin bir kez önceden doldurulur', () {
      final ui = UiProvider();
      final tik = ui.findFocusTick;
      ui.openFind(true, seed: 'sayı');
      expect((ui.findOpen, ui.findReplaceMode, ui.findFocusTick), (true, true, tik + 1));
      expect(ui.consumeFindSeed(), 'sayı');
      expect(ui.consumeFindSeed(), isNull);
      ui.setFindQuery('x');
      ui.closeFind();
      expect((ui.findOpen, ui.findQuery), (false, ''));
      final v = ui.findOptionsVersion;
      ui.bumpFindOptions();
      expect(ui.findOptionsVersion, v + 1);
      ui.dispose();
    });
  });

  group('Bağlantı durumu', () {
    testWidgets('bağlantı değişince bildirir; başlatıcı yoksa yeniden başlatılamaz',
        (tester) async {
      final b = _SahteBaglanti()..bagli = true;
      final c = ConnectionProvider(b);
      expect(c.connected, isTrue);
      expect(c.yenidenBaslatilabilir, isFalse);
      expect(c.durum, BackendDurum.calisiyor);
      expect(c.sonHata, isNull);
      var bildirim = 0;
      c.addListener(() => bildirim++);
      b.kontrol.add(false);
      await tester.pump();
      expect(c.connected, isFalse);
      expect(bildirim, 1);
      // Kopukluk denetimi zamanlayıcısı başlatıcı yokken sorun çıkarmaz.
      await tester.pump(const Duration(seconds: 4));
      b.kontrol.add(true);
      await tester.pump();
      expect(c.connected, isTrue);
      await c.yenidenBaslat();
      c.dispose();
      await b.kontrol.close();
    });
  });
}
