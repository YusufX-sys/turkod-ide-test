// Oyunların canlı önizlemesi gerçek uygulamada: görüntü, yazarken değişme, tuşlar, hata,
// F5 ile oynanan oyun. Godot kurulu değilse (CI) kurma düğmesinin göründüğü denenir.
// Çalıştırma: TURKOD_TEST_PROFIL=<turkod_oyunon_... klasörü>
//   flutter test integration_test/oyun_onizleme_test.dart -d <windows|linux|macos>
import 'dart:convert';
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:path/path.dart' as p;
import 'package:provider/provider.dart';
import 'package:turkod_ide/main.dart' as app;
import 'package:turkod_ide/tyd_oyun_onizleme.dart';

import 'ortak_platform.dart';

const _oyun = '''kullan oyun
oyun.ekran("Yakala", genişlik: 800, yükseklik: 500, arka: "lacivert")
sepet = oyun.kare(400, 460, genişlik: 120, yükseklik: 20, renk: "turuncu")
top = oyun.daire(400, 0, yarıçap: 15, renk: "sarı")
yazı = oyun.yazı("Puan: 0", 20, 20, boyut: 28)
komut her_kare(süre):
    eğer oyun.tuş("sağ"):
        sepet.x = sepet.x + 400 * süre
    top.y = top.y + 250 * süre
    eğer top.y > 520:
        top.git(rastgele(20, 780), 0)
komut tuşa_basılınca(tuş):
    yazdır "tuş:", tuş
''';

Future<bool> _kosulBekle(WidgetTester t, bool Function() kosul, {int sn = 25}) async {
  final son = DateTime.now().add(Duration(seconds: sn));
  while (DateTime.now().isBefore(son)) {
    await t.pump(const Duration(milliseconds: 50));
    await Future<void>.delayed(const Duration(milliseconds: 50));
    if (kosul()) return true;
  }
  return false;
}

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('Oyunların canlı önizlemesi', (t) async {
    final ev = Platform.environment['TURKOD_TEST_PROFIL'] ?? '';
    if (!p.basename(ev).startsWith('turkod_oyunon_')) {
      fail('Güvenlik: TURKOD_TEST_PROFIL bir sandbox klasörü değil ($ev).');
    }
    File(p.join(ev, '.turkod_ayarlar.json')).writeAsStringSync(
        jsonEncode({'arayuz_turu_goruldu': true, 'son_proje_dizini': ev}));
    final dosya = p.join((Directory(p.join(ev, 'proje'))..createSync()).path, 'yakala.tyd');
    File(dosya).writeAsStringSync(_oyun);

    Future<void> resimCek(String ad) async {
      final v = t.binding.renderViews.first;
      final r = await (v.debugLayer! as OffsetLayer).toImage(v.paintBounds);
      final b = await r.toByteData(format: ui.ImageByteFormat.png);
      File(p.join(ev, '$ad.png')).writeAsBytesSync(b!.buffer.asUint8List());
    }

    app.main(const []);
    expect(await _kosulBekle(t, () => find.text('Dosya').evaluate().isNotEmpty, sn: 90), isTrue,
        reason: 'Ana pencere açılmadı');
    final ctx = t.element(find.text('Dosya').first);
    final ed = ctx.read<app.EditorProvider>();
    final uiS = ctx.read<app.UiProvider>();
    final terminal = ctx.read<app.TerminalProvider>();
    final backend = ctx.read<app.BackendService>();
    expect(await _kosulBekle(t, () => backend.isConnected, sn: 60), isTrue,
        reason: 'Arka uç bağlanmadı');
    if (!uiS.tydOnizleme) uiS.toggleTydOnizleme();
    await ed.openFile(dosya);

    final kurDugmesi = find.byKey(const ValueKey('onizleme.motorKur'));
    final gorunum = find.byType(OyunGorunumu);
    expect(
        await _kosulBekle(
            t, () => gorunum.evaluate().isNotEmpty || kurDugmesi.evaluate().isNotEmpty),
        isTrue,
        reason: 'Oyun önizlemesi açılmadı');
    if (kurDugmesi.evaluate().isNotEmpty) {
      expect(find.text('Oyun motoru kurulu değil'), findsOneWidget);
      return; // bu bilgisayarda Godot yok
    }
    OyunMotoru motor() => t.widget<OyunGorunumu>(gorunum).motor;
    expect(await _kosulBekle(t, () => motor().kare.value != null, sn: 60), isTrue,
        reason: 'Görüntü gelmedi: ${motor().durum} ${motor().ileti}');
    await _kosulBekle(t, () => false, sn: 1);
    await resimCek('1_ilk');

    // Yazdıkça oyun değişir; motor yeniden açılmaz.
    final onceki = motor();
    ed.updateContent(
        '${ed.activeContent.value.replaceFirst('"lacivert"', '"yeşil"')}yazdır "yeni hâl"\n');
    expect(await _kosulBekle(t, () => motor().cikti.value.contains('yeni hâl')), isTrue,
        reason: 'Kod değişince oyun değişmedi: ${motor().durum} ${motor().ileti}');
    expect(identical(onceki, motor()), isTrue);

    // Yarım kalan kod: son doğru oyun oynamaya devam eder.
    final dogru = ed.activeContent.value;
    ed.updateContent('$dogru\neğer top.y >');
    expect(
        await _kosulBekle(
            t, () => find.textContaining('son doğru hâli').evaluate().isNotEmpty),
        isTrue);
    expect(motor().durum, OyunDurumu.oynuyor);
    ed.updateContent(dogru);

    // Tıklayınca tuşlar oyuna gider, editöre yazılmaz.
    await t.tap(gorunum);
    await t.pump();
    await t.sendKeyEvent(LogicalKeyboardKey.arrowRight);
    await t.sendKeyEvent(LogicalKeyboardKey.space);
    expect(await _kosulBekle(t, () => motor().cikti.value.contains('tuş: boşluk')), isTrue,
        reason: '${motor().cikti.value}');
    expect(motor().cikti.value, contains('tuş: sağ'));
    expect(ed.activeContent.value, dogru);
    await _kosulBekle(t, () => false, sn: 1);
    await resimCek('2_oynarken');

    // Çalışırken hata: satırıyla söylenir, düzelince oyun sürer.
    ed.updateContent(dogru.replaceFirst('250 * süre', '250 / (top.x - top.x)'));
    expect(
        await _kosulBekle(
            t, () => find.textContaining('Hata (9. satır)').evaluate().isNotEmpty),
        isTrue,
        reason: '${motor().durum} ${motor().ileti}');
    await resimCek('3_hata');
    ed.updateContent(dogru);
    expect(await _kosulBekle(t, () => motor().durum == OyunDurumu.oynuyor), isTrue);

    // Kısayol oyun odaktayken de çalışır: oyun kendi penceresinde açılır, önizleme bekler.
    await t.tap(gorunum);
    await t.pump();
    await t.sendKeyDownEvent(kisayolTusu);
    await t.sendKeyEvent(LogicalKeyboardKey.keyR);
    await t.sendKeyUpEvent(kisayolTusu);
    expect(
        await _kosulBekle(
            t, () => find.textContaining('kendi penceresinde').evaluate().isNotEmpty),
        isTrue,
        reason: terminal.output);
    await terminal.stop();
    expect(await _kosulBekle(t, () => !terminal.isRunning), isTrue);

    // Program artık oyun değil: motor kapanır.
    final son = motor();
    ed.updateContent('yazdır "merhaba"\n');
    expect(await _kosulBekle(t, () => gorunum.evaluate().isEmpty), isTrue);
    expect(son.acik, isFalse);
    File(p.join(ev, 'oyun_onizleme_raporu.txt')).writeAsStringSync('TAMAM\n');
  }, timeout: const Timeout(Duration(minutes: 5)));
}
