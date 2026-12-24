// Oyunların canlı önizlemesi: motorun yerine buradaki sahte motor bağlanır (gerçek motorla
// deneme: tests/tyd/test_oyun_onizleme.py ve integration_test/oyun_onizleme_test.dart).
import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:turkod_ide/tyd_oyun_onizleme.dart';

class _SahteSurec implements Process {
  final cikis = Completer<int>();
  bool stdinKapandi = false;
  @override
  late final IOSink stdin = IOSink(StreamController<List<int>>()..stream.listen((_) {},
      onDone: () => stdinKapandi = true));
  @override
  Stream<List<int>> get stdout => const Stream.empty();
  @override
  Stream<List<int>> get stderr => const Stream.empty();
  @override
  Future<int> get exitCode => cikis.future;
  @override
  int get pid => 1;
  @override
  bool kill([ProcessSignal signal = ProcessSignal.sigterm]) => true;
}

/// Godot'taki sahnenin (tyd_onizleme.gd) yerine geçer.
class _SahteMotor {
  var surec = _SahteSurec();
  final gelen = <Map>[];
  late String anahtar;
  late int kapi;
  Socket? hat;
  int acilis = 0;

  Future<Process> baslat(List<String> komut, String? klasor, Map<String, String> ortam) async {
    acilis++;
    surec = _SahteSurec();
    final p = ortam['TYD_ONIZLEME']!.split(':');
    kapi = int.parse(p[0]);
    anahtar = p[1];
    return surec;
  }

  Future<void> baglan([String? baskaAnahtar]) async {
    final s = await Socket.connect('127.0.0.1', kapi);
    hat = s;
    s.cast<List<int>>().transform(utf8.decoder).transform(const LineSplitter()).listen(
        (l) => gelen.add(jsonDecode(l) as Map),
        onError: (_) {});
    json({'durum': 'hazır', 'anahtar': baskaAnahtar ?? anahtar, 'no': 0});
  }

  void yolla(String tur, List<int> veri) {
    final b = BytesBuilder()
      ..addByte(tur.codeUnitAt(0))
      ..add((ByteData(4)..setUint32(0, veri.length, Endian.little)).buffer.asUint8List())
      ..add(veri);
    hat!.add(b.takeBytes());
  }

  void json(Map m) => yolla('J', utf8.encode(jsonEncode(m)));

  Map? sonOyun() => gelen.where((m) => m.containsKey('oyun')).lastOrNull;
}

Map _oyun(String kod, {int g = 800, int y = 500}) => {'kod': kod, 'genişlik': g, 'yükseklik': y};

Future<Uint8List> _resim(Color c) async {
  final k = ui.PictureRecorder();
  Canvas(k).drawColor(c, BlendMode.src);
  final r = await k.endRecording().toImage(80, 50);
  return (await r.toByteData(format: ui.ImageByteFormat.png))!.buffer.asUint8List();
}

Future<void> _bekle(bool Function() kosul) async {
  for (var i = 0; i < 300 && !kosul(); i++) {
    await Future<void>.delayed(const Duration(milliseconds: 10));
  }
  expect(kosul(), isTrue);
}

void main() {
  late _SahteMotor sahte;
  late OyunMotoru motor;
  setUp(() {
    sahte = _SahteMotor();
    motor = OyunMotoru(
        hazirla: () async => {'komut': ['motor'], 'cwd': null, 'ortam': {}}, baslat: sahte.baslat);
  });

  Future<void> ac([String kod = 'A']) async {
    motor.goster(_oyun(kod));
    expect(motor.durum, OyunDurumu.aciliyor);
    await _bekle(() => sahte.acilis == 1);
    await sahte.baglan();
    await _bekle(() => sahte.sonOyun() != null);
  }

  test('motor bir kez açılır, kod değişince yeni oyun çalışan motora gider', () async {
    await ac();
    expect(sahte.sonOyun()!['oyun'], 'A');
    expect(sahte.gelen.first['ses'], isFalse); // yazarken ses çıkmaz
    motor.goster(_oyun('B', g: 640, y: 360));
    await _bekle(() => sahte.sonOyun()!['oyun'] == 'B');
    expect((sahte.sonOyun()!['genişlik'], sahte.sonOyun()!['yükseklik']), (640, 360));
    expect(sahte.acilis, 1);
    motor.dispose();
    await _bekle(() => sahte.surec.stdinKapandi);
  });

  test('motor açılırken yazılan son hâl gösterilir', () async {
    motor.goster(_oyun('A'));
    motor.goster(_oyun('B'));
    await _bekle(() => sahte.acilis == 1);
    await sahte.baglan();
    await _bekle(() => sahte.sonOyun() != null);
    expect(sahte.gelen.where((m) => m.containsKey('oyun')).map((m) => m['oyun']), ['B']);
    motor.dispose();
  });

  test('yalnızca satırlar kaydıysa oyun baştan başlamaz, hata yeni satırı söyler', () async {
    await ac('T.satir = 2\nx\nT.satir = 3\ny');
    motor.goster(_oyun('T.satir = 4\nx\nT.satir = 7\ny'));
    sahte.json({'durum': 'hata', 'satır': 3, 'mesaj': 'Sıfıra bölünemez.', 'no': 1});
    await _bekle(() => motor.durum == OyunDurumu.hata);
    expect(motor.ileti, 'Hata (7. satır): Sıfıra bölünemez.');
    expect(sahte.gelen.where((m) => m.containsKey('oyun')), hasLength(1));
    motor.dispose();
  });

  test('yazılanlar görünür; değiştirilen oyundan kalan iletiler atılır', () async {
    await ac();
    sahte.json({'yazdır': ['bir', 'iki'], 'no': 1});
    await _bekle(() => motor.cikti.value.length == 2);
    motor.goster(_oyun('B'));
    expect(motor.cikti.value, isEmpty);
    sahte.json({'durum': 'hata', 'satır': 1, 'mesaj': 'eski', 'no': 1});
    sahte.json({'yazdır': ['yeni'], 'no': 2});
    await _bekle(() => motor.cikti.value.isNotEmpty);
    expect(motor.cikti.value, ['yeni']);
    expect(motor.durum, OyunDurumu.oynuyor);
    motor.dispose();
  });

  test('parça parça ve bitişik gelen kareler', () async {
    await ac();
    final r = await _resim(const Color(0xFFFF0000));
    final paket = (BytesBuilder()
          ..addByte(0x4B)
          ..add((ByteData(4)..setUint32(0, r.length, Endian.little)).buffer.asUint8List())
          ..add(r))
        .takeBytes();
    final ikisi = [...paket, ...paket];
    for (var i = 0; i < ikisi.length; i += 7) {
      sahte.hat!.add(ikisi.sublist(i, i + 7 > ikisi.length ? ikisi.length : i + 7));
      if (i % 70 == 0) await sahte.hat!.flush();
    }
    // Her kareye karşılık bir "al" gider (biri de oyunla birlikte gitmişti).
    await _bekle(() => sahte.gelen.where((m) => m.containsKey('al')).length == 3);
    expect((motor.kare.value!.width, motor.kare.value!.height), (80, 50));
    motor.dispose();
  });

  test('yanlış anahtarla bağlanan program oyunu alamaz', () async {
    motor.goster(_oyun('A'));
    await _bekle(() => sahte.acilis == 1);
    await sahte.baglan('yanlış');
    await Future<void>.delayed(const Duration(milliseconds: 100));
    expect(sahte.gelen, isEmpty);
    expect(motor.acik, isFalse);
    await sahte.baglan();
    await _bekle(() => motor.acik);
    motor.dispose();
  });

  test('bitmeyen döngü: satır söylenir, kod değişince motor yeniden açılır', () async {
    await ac();
    sahte.json({'durum': 'takıldı', 'satır': 4, 'no': 1});
    await _bekle(() => motor.durum == OyunDurumu.takildi);
    expect(motor.ileti, contains('4. satırda takıldı'));
    expect(motor.acik, isFalse); // ölmekte olan motora oyun yollanmaz
    sahte.surec.cikis.complete(1);
    await Future<void>.delayed(const Duration(milliseconds: 20));
    expect(motor.durum, OyunDurumu.takildi);
    motor.goster(_oyun('A')); // aynı kod: yeniden takılmasın
    expect(motor.durum, OyunDurumu.takildi);
    expect(sahte.acilis, 1);
    motor.goster(_oyun('B'));
    await _bekle(() => sahte.acilis == 2);
    await sahte.baglan();
    await _bekle(() => motor.durum == OyunDurumu.oynuyor);
    expect(sahte.sonOyun()!['oyun'], 'B');
    motor.dispose();
  });

  test('motor takılıyken kod düzeltilirse yeni motorda düzelen oyun açılır', () async {
    await ac();
    motor.goster(_oyun('B')); // motor takılı: bunu okuyamaz
    sahte.json({'durum': 'takıldı', 'satır': 4, 'no': 1});
    await _bekle(() => sahte.acilis == 2);
    expect(motor.durum, OyunDurumu.aciliyor);
    await sahte.baglan();
    await _bekle(() => motor.durum == OyunDurumu.oynuyor);
    await _bekle(() => sahte.sonOyun()!['no'] == 3);
    expect(sahte.sonOyun()!['oyun'], 'B');
    motor.dispose();
  });

  test('motor hazırlanamazsa ya da kapanırsa neden söylenir', () async {
    final m = OyunMotoru(hazirla: () async => {'hata': 'Motor kurulu değil.'});
    m.goster(_oyun('A'));
    await _bekle(() => m.durum == OyunDurumu.motorHatasi);
    expect(m.ileti, 'Motor kurulu değil.');
    m.dispose();
    await ac();
    sahte.surec.cikis.complete(3);
    await _bekle(() => motor.durum == OyunDurumu.motorHatasi);
    expect(motor.ileti, contains('Oyun motoru kapandı'));
    motor.goster(_oyun('B')); // her tuşta yeniden denenmez
    expect((motor.durum, sahte.acilis), (OyunDurumu.motorHatasi, 1));
    motor.bastan();
    await _bekle(() => sahte.acilis == 2);
    motor.dispose();
  });

  test('Türkçe tuş adları', () {
    expect(oyunTusu(LogicalKeyboardKey.arrowRight, null), 'sağ');
    expect(oyunTusu(LogicalKeyboardKey.space, ' '), 'boşluk');
    expect(oyunTusu(LogicalKeyboardKey.enter, '\r'), 'enter');
    expect(oyunTusu(LogicalKeyboardKey.keyI, 'I'), 'ı');
    expect(oyunTusu(LogicalKeyboardKey.keyI, 'İ'), 'i');
    expect(oyunTusu(LogicalKeyboardKey.semicolon, 'ş'), 'ş');
    expect(oyunTusu(LogicalKeyboardKey.f5, null), isNull);
    expect(oyunTusu(LogicalKeyboardKey.tab, '\t'), isNull);
    expect(oyunTusu(LogicalKeyboardKey.shiftLeft, null), isNull);
  });

  testWidgets('tıklayınca klavye oyuna geçer, odak gidince tuşlar bırakılır', (tester) async {
    final editor = FocusNode();
    addTearDown(editor.dispose);
    await tester.runAsync(() => ac('T.uye_cagir(v_oyun, "tuş", ["sol"], {})'));
    await tester.pumpWidget(MaterialApp(
        home: Column(children: [
      Focus(focusNode: editor, autofocus: true, child: const SizedBox(height: 20)),
      Expanded(child: OyunGorunumu(motor: motor)),
    ])));
    await tester.pump();
    expect(find.text('Oynamak için oyuna tıkla'), findsOneWidget);
    expect(editor.hasFocus, isTrue); // önizleme açılınca yazı yazılan yer değişmez
    await tester.sendKeyEvent(LogicalKeyboardKey.arrowLeft);
    await tester.tap(find.byType(OyunGorunumu));
    await tester.pump();
    expect(find.text('Oynamak için oyuna tıkla'), findsNothing);
    await tester.sendKeyDownEvent(LogicalKeyboardKey.arrowLeft);
    await tester.sendKeyRepeatEvent(LogicalKeyboardKey.arrowLeft);
    editor.requestFocus();
    await tester.pump();
    await tester.sendKeyUpEvent(LogicalKeyboardKey.arrowLeft);
    await tester.runAsync(() => _bekle(() => sahte.gelen.any((m) => m.containsKey('bırak'))));
    expect([for (final m in sahte.gelen) if (m.containsKey('tuş')) (m['tuş'], m['bas'])],
        [('sol', true)]);
    await tester.pumpWidget(const SizedBox());
    await tester.runAsync(() async => motor.dispose());
  });

  testWidgets('duraklatma, bitiş ve F5 ile oynanan oyun', (tester) async {
    await tester.runAsync(ac);
    Widget ekran({bool baska = false}) =>
        MaterialApp(home: OyunGorunumu(motor: motor, baskaYerde: baska));
    await tester.pumpWidget(ekran());
    motor.duraklat(true);
    await tester.pump();
    expect(find.text('Duraklatıldı'), findsOneWidget);
    motor.duraklat(false);
    await tester.pumpWidget(ekran(baska: true));
    expect(find.textContaining('kendi penceresinde'), findsOneWidget);
    await tester.runAsync(() => _bekle(() =>
        sahte.gelen.where((m) => m.containsKey('duraklat')).map((m) => m['duraklat']).join(' ') ==
        'true false true'));
    await tester.pumpWidget(ekran());
    sahte.json({'durum': 'bitti', 'no': 1});
    await tester.runAsync(() => _bekle(() => motor.durum == OyunDurumu.bitti));
    await tester.pump();
    expect(find.textContaining('Oyun bitti'), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
    await tester.runAsync(() async => motor.dispose());
  });
}
