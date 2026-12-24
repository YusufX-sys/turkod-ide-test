// Çok dil altyapısı: gerçek uygulamada .trpy, .py ve .md dosyaları.
// Çalıştırma: TURKOD_TEST_PROFIL=<turkod_cokdil_... klasörü>
//   flutter test integration_test/cok_dil_test.dart -d <windows|linux|macos>
import 'dart:convert';
import 'dart:io';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:path/path.dart' as p;
import 'package:provider/provider.dart';
import 'package:turkod_ide/main.dart' as app;

import 'ortak_platform.dart';

Future<bool> _kosulBekle(WidgetTester t, bool Function() kosul,
    {int sn = 20}) async {
  final son = DateTime.now().add(Duration(seconds: sn));
  while (DateTime.now().isBefore(son)) {
    await t.pump(const Duration(milliseconds: 100));
    await Future<void>.delayed(const Duration(milliseconds: 100));
    if (kosul()) return true;
  }
  return false;
}

Future<void> _bekle(WidgetTester t, Duration d) async {
  await _kosulBekle(t, () => false, sn: d.inSeconds);
}

Future<void> _calistir(WidgetTester t) async {
  await t.sendKeyDownEvent(kisayolTusu);
  await t.sendKeyEvent(LogicalKeyboardKey.keyR);
  await t.sendKeyUpEvent(kisayolTusu);
}

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('Çok dil: .trpy, .py ve .md gerçek uygulamada', (t) async {
    final ev = Platform.environment['TURKOD_TEST_PROFIL'] ?? '';
    if (!p.basename(ev).startsWith('turkod_cokdil_')) {
      fail('Güvenlik: TURKOD_TEST_PROFIL bir sandbox klasörü değil ($ev).');
    }
    File(p.join(ev, '.turkod_ayarlar.json')).writeAsStringSync(
        jsonEncode({'arayuz_turu_goruldu': true, 'son_proje_dizini': ev}));
    final proje = Directory(p.join(ev, 'proje'))..createSync();
    final trpy = p.join(proje.path, 'oyun.trpy');
    final py = p.join(proje.path, 'arac.py');
    final md = p.join(proje.path, 'BENIOKU.md');
    File(trpy).writeAsStringSync('eğer x\n');
    File(py).writeAsStringSync("yazdır = 'python adı'\nprint(yazdır, 2 + 3)\n");
    File(md).writeAsStringSync('# Başlık\neğer x\n');

    app.main(const []);
    expect(
        await _kosulBekle(t, () => find.text('Dosya').evaluate().isNotEmpty,
            sn: 90),
        isTrue,
        reason: 'Ana pencere açılmadı');
    final ctx = t.element(find.text('Dosya').first);
    final ed = ctx.read<app.EditorProvider>();
    final ui = ctx.read<app.UiProvider>();
    final terminal = ctx.read<app.TerminalProvider>();
    final backend = ctx.read<app.BackendService>();
    expect(await _kosulBekle(t, () => backend.isConnected, sn: 60), isTrue,
        reason: 'Arka uç bağlanmadı');

    // .trpy: hatalı kod Sorunlar'a düşer (denetim çalışıyor).
    await ed.openFile(trpy);
    expect(await _kosulBekle(t, () => ui.sorunlar.isNotEmpty, sn: 15), isTrue,
        reason: '.trpy dosyasındaki hata Sorunlar listesine düşmedi');

    // .md: aynı metin denetlenmez.
    await ed.openFile(md);
    await _bekle(t, const Duration(seconds: 3));
    expect(ui.sorunlar, isEmpty, reason: '.md dosyası TürKod gibi denetlendi');

    // .md çalıştırılamaz.
    await _calistir(t);
    expect(
        await _kosulBekle(
            t,
            () => find
                .textContaining('çalıştırılamaz', findRichText: true)
                .evaluate()
                .isNotEmpty,
            sn: 15),
        isTrue,
        reason: '.md için "çalıştırılamaz" iletisi görünmedi');

    // .py çevrilmeden çalışır (yazdır burada sıradan bir Python adı).
    await ed.openFile(py);
    await _bekle(t, const Duration(seconds: 2));
    expect(ui.sorunlar, isEmpty, reason: '.py dosyasında yanlış uyarı çıktı');
    await _calistir(t);
    expect(
        await _kosulBekle(
            t, () => terminal.output.contains('python adı 5'),
            sn: 30),
        isTrue,
        reason: '.py çıktısı gelmedi: ${terminal.output}');

    // .tyd: yazım hatası Sorunlar'a öneriyle düşer, düzeltilince çalışır.
    final tyd = p.join(proje.path, 'puan.tyd');
    File(tyd).writeAsStringSync('sonuç = 1\nyazdır sonuc\n');
    await ed.openFile(tyd);
    expect(
        await _kosulBekle(
            t,
            () => ui.sorunlar.any((s) => s.mesaj.contains('mu demek istediniz')),
            sn: 15),
        isTrue,
        reason: 'TYD önerisi Sorunlar listesine düşmedi: ${ui.sorunlar}');
    final tyd2 = p.join(proje.path, 'puan2.tyd');
    File(tyd2).writeAsStringSync('puan = 0\n3 kez tekrarla:\n    puan = puan + 1\n'
        'yazdır "TYD puanı: " + puan\n');
    await ed.openFile(tyd2);
    await _bekle(t, const Duration(seconds: 2));
    expect(ui.sorunlar, isEmpty, reason: 'Doğru TYD kodunda sorun çıktı: ${ui.sorunlar}');
    await _calistir(t);
    expect(
        await _kosulBekle(
            t, () => terminal.output.contains('TYD puanı: 3'),
            sn: 30),
        isTrue,
        reason: '.tyd çıktısı gelmedi: ${terminal.output}');

    // Akıllı Düzelt .tyd dosyasında: birkaç yanlış bir arada, raporda Uygula.
    final tyd3 = p.join(proje.path, 'bozuk.tyd');
    File(tyd3).writeAsStringSync('puan = 5\nEger puan => 3\n    yazdir "Geçtin!\nyazdır pun\n');
    await ed.openFile(tyd3);
    await _bekle(t, const Duration(seconds: 2));
    await t.tap(find.text('Araçlar').first);
    expect(await _kosulBekle(t, () => find.text('Düzelt').evaluate().isNotEmpty, sn: 10), isTrue,
        reason: 'Araçlar menüsünde Düzelt yok');
    await t.tap(find.text('Düzelt').last);
    expect(await _kosulBekle(t, () => find.text('Uygula').evaluate().isNotEmpty, sn: 60), isTrue,
        reason: 'Akıllı Düzelt raporu .tyd için açılmadı');
    await t.tap(find.text('Uygula').last);
    await _bekle(t, const Duration(seconds: 2));
    expect(ed.activeContent.value.trimRight(),
        'puan = 5\neğer puan >= 3:\n    yazdır "Geçtin!"\nyazdır puan');
  });
}
