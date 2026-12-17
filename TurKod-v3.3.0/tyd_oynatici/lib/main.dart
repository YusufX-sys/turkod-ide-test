// TYD oynatıcı: TürKod IDE'nin pencereli TYD programlarını çalıştıran Flutter
// uygulaması. Kullanım: tyd_oynatici <program.tydj> [--baslik=...] [--genislik=N]
// [--yukseklik=N] (pencere başlığı ve boyutu yerel pencere kodunda okunur).
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';

import 'cizici.dart';
import 'ekran.dart';
import 'hazir_kitapliklar.dart';
import 'sunucu.dart';
import 'yorumlayici.dart';

void _hataYaz(TydHata h) {
  stderr.writeln('Hata (${h.satir}. satır): ${h.mesaj}');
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

Future<void> main(List<String> args) async {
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
  // Hazır kitaplıklar (kullan dosya / tarih); göreli dosya yolları programın klasörüne göre.
  tydHazirKitapliklariKur();
  final klasor = paket
      ? File(Platform.resolvedExecutable).parent.path
      : ((ir['dosya'] as String?) ?? '').isEmpty
          ? ''
          : File(ir['dosya'] as String).parent.path;
  if (klasor.isNotEmpty && Directory(klasor).existsSync()) Directory.current = klasor;
  final y = Yorumlayici(ir['program'] as List, cikti: (s) => stdout.writeln(s));
  try {
    if (ir['b'] == true) {
      await y.calistirB(ir['govde'] as List);   // en üstteki kod bir sonucu bekliyor (internet)
    } else {
      y.calistir(ir['govde'] as List);
    }
  } on TydHata catch (h) {
    _hataYaz(h);
    _hataPenceresi(h.toString(), paket);
    return;
  }
  if (y.pencere == null) exit(0);
  final kaynak = (ir['dosya'] as String?) ?? '';
  final dizin = kaynak.isEmpty ? Directory.current.path : File(kaynak).parent.path;
  runApp(MaterialApp(
    debugShowCheckedModeBanner: false,
    title: 'TYD',
    home: TydPencere(kaynak: YorumlayiciEkrani(y), dizin: dizin, hataBildir: _hataYaz),
  ));
}
