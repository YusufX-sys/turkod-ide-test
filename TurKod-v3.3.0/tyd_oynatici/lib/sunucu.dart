// Sunucu kipi: programın mantığı Python'da çalışır (yapay zekâ, kullan, Python kapısı);
// oynatıcı yalnızca çizer. Python ekranı satır satır JSON olarak stdin'den gönderir,
// oynatıcı olayları ve iki yönlü bağları stdout'tan bildirir (calisma.py:_tyd_arayuz_baslat).
import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';

import 'bekci.dart';
import 'cizici.dart';
import 'yorumlayici.dart';

void _yaz(Map<String, Object?> m) => stdout.writeln(jsonEncode(m));

class UzakEkran implements EkranKaynagi {
  final Map veri;

  /// Olayların ve bağların gideceği yer (oynatıcıda stdout; IDE önizlemesinde sürecin stdin'i).
  final void Function(Map<String, Object?>) gonder;
  UzakEkran(this.veri, [this.gonder = _yaz]);

  Map<String, Object?> _harita(Object? m) =>
      m is Map ? {for (final e in m.entries) e.key as String: e.value} : {};

  @override
  String get temaAdi => ((veri['tema'] as Map?)?['ad'] as String?) ?? 'canlı';

  @override
  Map<String, Object?> temaAyarlari() => _harita((veri['tema'] as Map?)?['ayarlar']);

  @override
  Map<String, Object?> pencereAyarlari() => _harita(veri['pencere']);

  @override
  List<SanalOge> ogeler() => [for (final o in (veri['ogeler'] as List? ?? const [])) _oge(o as Map, 0)];

  /// Kutunun tuttuğu sayı; Dart'ta başka görünecekse (çok büyük sayı) Python'un yazdığı kalır.
  Object? _sayi(Object? metin) {
    final n = num.tryParse('$metin');
    return n != null && yaziya(n) == metin ? n : metin;
  }

  SanalOge _oge(Map o, int sira) {
    final k = o['k'] as String;
    final olaylar = <String, void Function()>{
      for (final ad in (o['olaylar'] as List? ?? const []))
        ad as String: () => gonder({'olay': k, 'ad': ad}),
    };
    final cocuklar = (o['cocuklar'] as List? ?? const []);
    return SanalOge(
      o['ad'] as String,
      o['sayı'] == true ? _sayi(o['deger']) : o['deger'],
      _harita(o['ayarlar']),
      cocuklar: [for (var i = 0; i < cocuklar.length; i++) _oge(cocuklar[i] as Map, i)],
      olaylar: olaylar,
      bag: o['bag'] == true ? (v) => gonder({'bag': k, 'deger': v}) : null,
      bagAdi: o['bagAdi'] as String?,
      yol: k,
      uzakEkran: veri,
      yazilan: o['yazılan'] as String?,
      satir: (o['s'] as int?) ?? 0,
      sira: sira,
    );
  }
}

class SunucuUygulamasi extends StatefulWidget {
  final String dizin;
  const SunucuUygulamasi({super.key, required this.dizin});
  @override
  State<SunucuUygulamasi> createState() => _SunucuUygulamasiState();
}

class _SunucuUygulamasiState extends State<SunucuUygulamasi> {
  UzakEkran? _ekran;
  StreamSubscription<String>? _abone;
  late final _bekci = ProgramBekcisi(durdurIlet: (no) => _yaz({'durdur': no}));
  late final _gonder = _bekci.gonderici(_yaz);

  @override
  void initState() {
    super.initState();
    _bekci.yeni();               // 1: ilk ekran (calisma.py)
    _abone = stdin.transform(utf8.decoder).transform(const LineSplitter()).listen((satir) {
      try {
        final m = jsonDecode(satir);
        if (m is! Map || !mounted) return;
        _bekci.kapali = m['ayıkla'] == true;
        _bekci.al(m);
        if (m['ogeler'] is List) {
          setState(() => _ekran = UzakEkran(m, _gonder));
        }
      } catch (_) {}
    }, onDone: () => exit(0));   // Python bitti: pencere de kapanır
  }

  @override
  void dispose() {
    _abone?.cancel();
    _bekci.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final e = _ekran;
    if (e == null) return const ColoredBox(color: Color(0xFF241046));
    return HesapBildirimi(
      bekci: _bekci,
      child: TydPencere(
        key: const ValueKey('sunucu'),
        kaynak: e,
        dizin: widget.dizin,
        hataBildir: (h) => stderr.writeln('Hata (${h.yer}): ${h.mesaj}'),
      ),
    );
  }
}

void sunucuKipi(List<String> args) {
  final dizin = args
      .firstWhere((a) => a.startsWith('--dizin='), orElse: () => '--dizin=${Directory.current.path}')
      .substring(8);
  tydSatir = 0;
  runApp(MaterialApp(
    debugShowCheckedModeBanner: false,
    home: SunucuUygulamasi(dizin: dizin),
  ));
}
