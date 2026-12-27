// TYD programının web sayfası hâli (turkod web <dosya.tyd>): program, derlenirken
// web_programi.dart'a gömülür; yorumlayıcı tarayıcıda çalışır, pencereyi çizici çizer.
// Penceresiz programın yazdırdıkları sayfada gösterilir. Derleme:
//   flutter build web -t lib/web_giris.dart
import 'dart:async';
import 'dart:convert';
import 'dart:js_interop';
import 'dart:js_interop_unsafe';

import 'package:flutter/material.dart';

import 'cizici.dart';
import 'ekran.dart';
import 'web_kopru.dart';
import 'web_programi.dart';
import 'web_sabir.dart';
import 'yorumlayici.dart';

/// Çok uzun süren işte kullanıcıya sorulur (web_sabir.dart).
void webSabriniKur() {
  final saat = Stopwatch()..start();
  final sabir = WebSabri(
    sor: (s) => globalContext.callMethod<JSBoolean>('confirm'.toJS, s.toJS).toDart,
    saat: () => saat.elapsedMilliseconds,
    isBitince: Timer.run,
  );
  tydAdimSiniri = 5000;
  tydNabiz = sabir.nabiz;
}

Future<void> main() async {
  webKopruleriniKur();
  webInternetiKur();          // kullan internet: tarayıcının fetch'i
  webSabriniKur();
  final ir = jsonDecode(webProgrami) as Map;
  final cikti = <String>[];
  final y = Yorumlayici(ir['program'] as List, cikti: cikti.add);
  String? hata;
  try {
    if (ir['b'] == true) {
      await y.calistirB(ir['govde'] as List);   // eşzamansız köprü komutunu bekliyor
    } else {
      y.calistir(ir['govde'] as List);
    }
  } on TydHata catch (h) {
    hata = h.toString();
  } on TydDurduruldu catch (e) {
    hata = tydHataMetni(e);
  }
  if (hata != null || y.pencere == null) {
    runApp(_YaziSayfasi(satirlar: cikti, hata: hata));
    return;
  }
  runApp(MaterialApp(
    debugShowCheckedModeBanner: false,
    title: webBasligi,
    home: TydPencere(
      kaynak: YorumlayiciEkrani(y),
      dizin: '',
      hataBildir: (h) => debugPrint('Hata (${h.yer}): ${h.mesaj}'),
    ),
  ));
}

/// Penceresiz program: yazdırdıkları (ya da hata) koyu bir terminal görünümünde.
class _YaziSayfasi extends StatelessWidget {
  final List<String> satirlar;
  final String? hata;
  const _YaziSayfasi({required this.satirlar, this.hata});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: webBasligi,
      home: Scaffold(
        backgroundColor: const Color(0xFF0B1530),
        body: SelectionArea(
          child: ListView(padding: const EdgeInsets.all(24), children: [
            for (final s in satirlar)
              Text(s,
                  style: const TextStyle(
                      color: Color(0xFFE2E8F0), fontSize: 16, fontFamily: 'monospace', height: 1.5)),
            if (hata != null) ...[
              const SizedBox(height: 12),
              Text('Program çalışırken bir sorun çıktı.\n$hata',
                  style: const TextStyle(color: Color(0xFFF87171), fontSize: 16)),
            ],
          ]),
        ),
      ),
    );
  }
}
