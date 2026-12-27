// Pencereli program pencereden ayrı bir isolate'te çalışır: uzun hesap, büyük dosya ya da
// bitmeyen döngü sürerken pencere çizilir, kaydırılır, taşınır, kapatılır. Program ekranını düz
// veri olarak gönderir (program_tarafi.dart), pencere onu UzakEkran ile çizer; Python'da çalışan
// programla aynı yoldur (sunucu.dart).
//
// Durdur: meşgul isolate ileti okuyamaz; bu yüzden iki tarafın da gördüğü küçük bir bellek
// kullanılır (dart:ffi). Program her birkaç bin deyimde oraya bakar.
//
// Web sayfasında isolate yoktur, bu dosya orada kullanılmaz (web_sabir.dart).
import 'dart:async';
import 'dart:ffi';
import 'dart:io';
import 'dart:isolate';
import 'dart:ui' show AppExitResponse;

import 'package:flutter/material.dart';

import 'bekci.dart';
import 'c_kopru.dart' show tydCYapiAyir;
import 'cizici.dart';
import 'program_tarafi.dart';
import 'sunucu.dart' show UzakEkran;
import 'yorumlayici.dart';

/// Programı çalıştırıp ekranını veren işlev (penceresiz programda null). Isolate'in içinde
/// çağrılır: en üstte tanımlı bir işlev olmalıdır.
typedef TydKurucu = FutureOr<EkranKaynagi?> Function(Object? veri);

/// Kaç deyimde bir Durdur'a bakıldığı (yaklaşık 0.1 - 1 milisaniye).
const _nabizAdimi = 2000;

// Ortak belleğin gözleri.
const _durdurSayisi = 0, _durdurNo = 1, _alinanCikti = 2;

void _programIsolate((SendPort, int, TydKurucu) bilgi) {
  final (kapi, adres, kurucu) = bilgi;
  final bellek = Pointer<Int64>.fromAddress(adres);
  final gelen = ReceivePort();

  // Yazdırılanlar toplu gider. Durmadan yazdıran program pencereyi iletiye boğmasın diye
  // yazılanlar alınana kadar beklenir.
  var satirlar = <String>[];
  var yigin = 0;
  final son = Stopwatch()..start();
  void ciktiyiGonder() {
    son.reset();
    if (satirlar.isEmpty) return;
    kapi.send({'çıktı': satirlar, 'yığın': ++yigin});
    satirlar = [];
  }

  final taraf = ProgramTarafi((m) {
    ciktiyiGonder();
    kapi.send(m);
  }, durdurSayisi: () => bellek[_durdurSayisi], durdurNo: () => bellek[_durdurNo]);

  tydCikti = (s) {
    if (satirlar.isEmpty) Timer.run(ciktiyiGonder);
    satirlar.add(s);
  };
  tydAdimSiniri = _nabizAdimi;
  Stopwatch? sure;                 // önizleme: kendiliğinden çalışan kodun süresi
  var enCok = Duration.zero;
  tydNabiz = () {
    taraf.nabiz();
    if (son.elapsedMilliseconds >= 50) {
      ciktiyiGonder();
      while (yigin - bellek[_alinanCikti] > 2) {
        taraf.nabiz();
        sleep(const Duration(milliseconds: 2));
      }
    }
    if (sure != null && sure!.elapsed > enCok) {
      sure = null;
      throw const TydSureDoldu();
    }
  };

  gelen.listen((m) async {
    if (m is! Map) return;
    if (!m.containsKey('kur')) {
      sure = null;
      taraf.al(m);
      return;
    }
    satirlar = [];
    kapi.send({'temizle': true});
    if (m['süre'] case final int s) {
      enCok = Duration(seconds: s);
      sure = Stopwatch()..start();
    } else {
      sure = null;
    }
    await taraf.kur(m['no'] as int, () => kurucu(m['kur']));
  });
  kapi.send(gelen.sendPort);
}

/// Ekran kurulamadı: çizici son ekranı gösterip iletiyi yazar.
class _BozukEkran implements EkranKaynagi {
  final TydHata hata;
  final EkranKaynagi? onceki;
  _BozukEkran(this.hata, this.onceki);
  @override
  String get temaAdi => onceki?.temaAdi ?? 'canlı';
  @override
  Map<String, Object?> temaAyarlari() => onceki?.temaAyarlari() ?? {};
  @override
  Map<String, Object?> pencereAyarlari() => throw hata;
  @override
  List<SanalOge> ogeler() => throw hata;
}

/// Ayrı isolate'te çalışan program ve son ekranı.
class AyriProgram extends ChangeNotifier {
  final TydKurucu kurucu;
  final FutureOr<void> Function(List<String> satirlar) cikti;
  final void Function(TydHata) hataBildir;

  /// Program yeniden kurulurken: eski çıktı silinir.
  final void Function()? temizle;

  final Pointer<Int64> _bellek = tydCYapiAyir(24).cast<Int64>();
  final _gelen = ReceivePort();
  final _hatalar = ReceivePort();
  SendPort? _giden;
  final _bekleyenler = <Map<String, Object?>>[];     // isolate açılana kadar
  Isolate? _isolate;
  bool _kapandi = false;
  Future<void> _yazma = Future.value();

  late final ProgramBekcisi bekci = ProgramBekcisi(
    durdurIlet: (no) {
      _bellek[_durdurNo] = no;
      _bellek[_durdurSayisi] = _bellek[_durdurSayisi] + 1;
    },
    yokla: (no) => _gonder({'no': no}),
  );
  late final _olayGonder = bekci.gonderici(_gonder);

  EkranKaynagi? ekran;
  EkranKaynagi? _saglam;

  /// En üstteki kodun hatası (program hiç başlayamadı).
  TydHata? kurulamadi;

  /// Son kur() iletisinin numarası.
  int _kurNo = 0;

  /// En üstteki kod bitti; [pencereVar]: programda pencere bloğu var.
  bool kuruldu = false, pencereVar = false;

  AyriProgram(this.kurucu,
      {required this.cikti, required this.hataBildir, this.temizle}) {
    _gelen.listen((m) => _al(m));
    _hatalar.listen((h) => stderr.writeln('${(h as List).first}'));
    Isolate.spawn(_programIsolate, (_gelen.sendPort, _bellek.address, kurucu),
            onError: _hatalar.sendPort, errorsAreFatal: false, debugName: 'TYD programı')
        .then((i) {
      _isolate = i;
      if (_kapandi) i.kill(priority: Isolate.immediate);
    });
  }

  void _gonder(Map<String, Object?> m) {
    final g = _giden;
    g == null ? _bekleyenler.add(m) : g.send(m);
  }

  /// Programı (yeniden) çalıştırır; çalışan bir iş varsa durur. [enCok]: en üstteki kodun
  /// en uzun süresi (saniye).
  void kur(Object? veri, {int? enCok}) {
    if (bekci.sonNo > 0) bekci.durdurIlet(bekci.sonNo);
    _gonder({'kur': veri, 'süre': enCok, 'no': _kurNo = bekci.yeni()});
  }

  void _al(Object? m) {
    if (_kapandi) return;
    if (m is SendPort) {
      _giden = m;
      _bekleyenler.forEach(m.send);
      _bekleyenler.clear();
      return;
    }
    if (m is! Map) return;
    if (m['çıktı'] case final List satirlar) {
      final yigin = m['yığın'] as int;
      _yazma = _yazma.then((_) => cikti(satirlar.cast<String>())).catchError((_) {}).then((_) {
        if (!_kapandi) _bellek[_alinanCikti] = yigin;
      });
      return;
    }
    if (m['temizle'] == true) {
      _yazma = _yazma.then((_) => temizle?.call());
      return;
    }
    if (m['hata'] case final String h) {
      hataBildir(TydHata(h, m['satır'] as int));
      return;
    }
    bekci.al(m);
    if (m['no'] ?? m['bitti'] case final int no when no < _kurNo) return;   // eski programın yanıtı
    if (m.containsKey('dosyalar')) {
      tydDosyalar = (m['dosyalar'] as List).cast<String>();
      kuruldu = true;
      pencereVar = m['pencere'] == true;
      final h = m['kurulamadı'];
      kurulamadi = h is String ? TydHata(h, m['satır'] as int) : null;
      _saglam = ekran = null;
    }
    if (m['ekran'] case final Map e) {
      _saglam = ekran = UzakEkran(e, _olayGonder);
    } else if (m['ekran_hatası'] case final String h) {
      ekran = _BozukEkran(TydHata(h, m['satır'] as int), _saglam);
    }
    notifyListeners();
  }

  /// Pencere kapanırken: süren iş (dosyaya yazmak gibi) biraz beklenir, sonra kesilir.
  Future<void> bitmesiniBekle(Duration enCok) async {
    final s = Stopwatch()..start();
    final son = bekci.sonNo;                    // sonradan çalan zamanlayıcı beklenmez
    while (bekci.bekliyor(son) && s.elapsed < enCok) {
      await Future<void>.delayed(const Duration(milliseconds: 20));
    }
    await _yazma.timeout(const Duration(seconds: 1), onTimeout: () {});
    kapat();
  }

  void kapat() {
    if (_kapandi) return;
    _kapandi = true;
    bekci.durdurIlet(bekci.sonNo + 1);          // ortak bellek bilerek geri verilmez (24 bayt)
    _isolate?.kill(priority: Isolate.immediate);
    _gelen.close();
    _hatalar.close();
  }

  @override
  void dispose() {
    kapat();
    bekci.dispose();
    super.dispose();
  }
}

/// Ayrı çalışan programın penceresi.
class AyriPencere extends StatelessWidget {
  final AyriProgram program;
  final String dizin;
  final bool panelde;

  /// Değişince pencere (açık sekme, kaydırma yeri ...) baştan kurulur.
  final Object? surum;
  const AyriPencere(
      {super.key, required this.program, required this.dizin, this.panelde = false, this.surum});

  @override
  Widget build(BuildContext context) => HesapBildirimi(
        bekci: program.bekci,
        child: ListenableBuilder(
          listenable: program,
          builder: (context, _) {
            final e = program.ekran;
            if (e == null) return const ColoredBox(color: Color(0xFF241046));
            return TydPencere(
              // Yeni program hiç çizilemediyse eskisinin ekranı gösterilmez.
              key: ValueKey((surum, e is _BozukEkran && e.onceki == null)),
              kaynak: e,
              dizin: dizin,
              panelde: panelde,
              hataBildir: program.hataBildir,
            );
          },
        ),
      );
}

/// Pencere kapatılırken süren işe en çok bu kadar süre tanınır.
const _kapanmaPayi = Duration(seconds: 2);

/// Oynatıcının ve EXE'nin main() işlevi: programı ayrı çalıştırır, ilk ekran gelince (ya da
/// hesap uzarsa boş) pencereyi açar. [hata]: program başlayamadı.
Future<void> tydAyriCalistir(TydKurucu kurucu, Object? veri,
    {required String dizin,
    required FutureOr<void> Function(List<String>) cikti,
    required void Function(TydHata) hataBildir,
    required void Function(TydHata) hata}) async {
  WidgetsFlutterBinding.ensureInitialized();
  final p = AyriProgram(kurucu, cikti: cikti, hataBildir: hataBildir);
  AppLifecycleListener(onExitRequested: () async {
    await p.bitmesiniBekle(_kapanmaPayi);
    return AppExitResponse.exit;
  });
  var acik = false;
  void bak() {
    if (p.kurulamadi case final h?) {
      p.removeListener(bak);
      p.bekci.removeListener(bak);
      p._yazma.then((_) => hata(h));
      return;
    }
    if (p.kuruldu && !p.pencereVar) {
      p._yazma.then((_) => exit(0));
      return;
    }
    if (acik || p.ekran == null && !p.bekci.mesgul) return;
    acik = true;
    runApp(MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'TYD',
      home: AyriPencere(program: p, dizin: dizin),
    ));
  }

  p.addListener(bak);
  p.bekci.addListener(bak);
  p.kur(veri);
}
