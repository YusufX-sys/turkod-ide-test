// TYD oynatıcı: TürKod IDE'nin pencereli TYD programlarını çalıştıran Flutter
// uygulaması. Kullanım: tyd_oynatici <program.tydj> [--baslik=...] [--genislik=N]
// [--yukseklik=N] (pencere başlığı ve boyutu yerel pencere kodunda okunur).
// Program pencereden ayrı bir isolate'te çalışır (ayri_program.dart): uzun hesap pencereyi dondurmaz.
import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';

import 'ayri_program.dart';
import 'cizici.dart';
import 'ekran.dart';
import 'hazir_kitapliklar.dart';
import 'sunucu.dart';
import 'yorumlayici.dart';

void _hataYaz(TydHata h) {
  stderr.writeln('Hata (${h.yer}): ${h.mesaj}');
}

/// IDE'den çalışırken hata terminale yazılıp çıkılır; paylaşılan pakette (terminal
/// yok) hata bir pencerede gösterilir.
void _hataPenceresi(String ileti, bool goster) {
  if (!goster) {
    stderr.writeln('Hata: $ileti');
    exit(1);
  }
  runApp(MaterialApp(
    debugShowCheckedModeBanner: false,
    home: Scaffold(
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Text('Program çalışırken bir sorun çıktı.\n\n$ileti',
              style: const TextStyle(fontSize: 16)),
        ),
      ),
    ),
  ));
}

/// Ayrı isolate'te: ara temsili çalıştırır, pencere varsa ekranını verir.
FutureOr<EkranKaynagi?> _yorumla(Object? veri) {
  final ir = veri as Map;
  tydHazirKitapliklariKur();       // kullan dosya / tarih ...
  final y = Yorumlayici(ir['program'] as List);
  EkranKaynagi? ekran() => y.pencere == null ? null : YorumlayiciEkrani(y);
  if (ir['b'] == true) {           // en üstteki kod bir sonucu bekliyor (internet)
    return y.calistirB(ir['govde'] as List).then((_) => ekran());
  }
  y.calistir(ir['govde'] as List);
  return ekran();
}

Future<void> _ciktiYaz(List<String> satirlar) {
  stdout.writeln(satirlar.join('\n'));
  return stdout.flush();
}

void main(List<String> args) {
  if (args.contains('--sunucu')) {
    sunucuKipi(args);    // mantık Python'da, oynatıcı yalnızca çizer
    return;
  }
  var dosya = args.firstWhere((a) => !a.startsWith('--'), orElse: () => '');
  // Argümansız açılınca (paylaşılan program paketi): yanındaki program.tydj.
  final paket = dosya.isEmpty;
  if (paket) {
    dosya = '${File(Platform.resolvedExecutable).parent.path}${Platform.pathSeparator}program.tydj';
  }
  Map ir;
  try {
    ir = jsonDecode(File(dosya).readAsStringSync()) as Map;
  } catch (e) {
    _hataPenceresi('Program okunamadı: $dosya', paket);
    return;
  }
  // Göreli dosya yolları programın klasörüne göre (klasör bütün isolate'lerde ortaktır).
  final klasor = paket
      ? File(Platform.resolvedExecutable).parent.path
      : ((ir['dosya'] as String?) ?? '').isEmpty
          ? ''
          : File(ir['dosya'] as String).parent.path;
  if (klasor.isNotEmpty && Directory(klasor).existsSync()) Directory.current = klasor;
  final kaynak = (ir['dosya'] as String?) ?? '';
  tydAyriCalistir(
    _yorumla,
    ir,
    dizin: kaynak.isEmpty ? Directory.current.path : File(kaynak).parent.path,
    cikti: _ciktiYaz,
    hataBildir: _hataYaz,
    hata: (h) {
      _hataYaz(h);
      _hataPenceresi(h.toString(), paket);
    },
  );
}
