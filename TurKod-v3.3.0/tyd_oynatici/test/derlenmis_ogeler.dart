// ignore_for_file: unused_import, no_leading_underscores_for_local_identifiers
// TürKod tarafından TYD programından üretildi; elle değiştirmeyin.
// ignore_for_file: non_constant_identifier_names, unused_local_variable, dead_code, unnecessary_this, unused_element, prefer_final_locals
import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';

import 'package:tyd_oynatici/ayri_program.dart';
import 'package:tyd_oynatici/cizici.dart';
import 'package:tyd_oynatici/yorumlayici.dart';

Object? v_a$e7$$131$k;
Object? v_g$fc$n;
Object? v_ki$15f$iler;
Object? v_oran;
Object? v_sayfa;
Object? v_ses;
Object? v_son;
Object? v_s$131$ra;
Object? v_ya$15f$;
Object? v_ya$15f$lar;
Object? v_$15f$ehir;
Object? v_$15f$ehirler;

final t_Ki$15f$i = TydTur('Kişi', ['ad', 'doğum_yılı'], <String, Object? Function()>{}, <String, TydTurKomutu>{
});


void _program() {
  tydSatir = 4;
  v_$15f$ehirler = tydCagir(tydYerlesikler['liste'], ['Ankara', 'İzmir', 'Van']);
  tydSatir = 5;
  v_$15f$ehir = '';
  tydSatir = 6;
  v_ya$15f$lar = tydCagir(tydYerlesikler['liste'], [7, 8, 9]);
  tydSatir = 7;
  v_ya$15f$ = 7;
  tydSatir = 8;
  v_ses = 40;
  tydSatir = 9;
  v_oran = 0.5;
  tydSatir = 10;
  v_a$e7$$131$k = false;
  tydSatir = 11;
  v_s$131$ra = 0;
  tydSatir = 12;
  v_sayfa = 1;
  tydSatir = 13;
  v_g$fc$n = '05.01.2026';
  tydSatir = 14;
  v_son = '';
  tydSatir = 15;
  v_ki$15f$iler = tydCagir(tydYerlesikler['liste'], [tydCagirAdli(t_Ki$15f$i, ['Ece', 2015], <String, Object?>{}), tydCagirAdli(t_Ki$15f$i, ['Ali', 2014], <String, Object?>{}), tydCagirAdli(t_Ki$15f$i, ['Can', 2016], <String, Object?>{})]);
}

class _Ekran implements EkranKaynagi {
  @override
  String get temaAdi => 'canlı';
  @override
  Map<String, Object?> temaAyarlari() => {};
  @override
  Map<String, Object?> pencereAyarlari() => <String, Object?>{'genişlik': 420, 'yükseklik': 900};
  @override
  List<SanalOge> ogeler() {
    ekranIzi.clear();
    final _c0 = <SanalOge>[];
    tydSatir = 17;
    final _c1 = <SanalOge>[];
    tydSatir = 18;
    _c1.add(SanalOge('seçenek', 'Yeni', <String, Object?>{'kısayol': 'Ctrl+N'}, olaylar: {
      'tıklanınca': () {
        tydSatir = 20;
        v_son = 'yeni';
      }
    }, satir: 18, sira: _c1.length));
    tydSatir = 21;
    _c1.add(SanalOge('seçenek', 'Sil', <String, Object?>{'etkin': tydIslem('>', v_s$131$ra, 0)}, olaylar: {
      'tıklanınca': () {
        tydSatir = 23;
        v_a$e7$$131$k = true;
      }
    }, satir: 21, sira: _c1.length));
    tydSatir = 17;
    _c0.add(SanalOge('menü', 'Dosya', <String, Object?>{}, cocuklar: _c1, satir: 17, sira: _c0.length));
    tydSatir = 24;
    final _c2 = <SanalOge>[];
    tydSatir = 25;
    _c2.add(SanalOge('seçenek', 'Hakkında', <String, Object?>{}, satir: 25, sira: _c2.length));
    tydSatir = 24;
    _c0.add(SanalOge('menü', 'Yardım', <String, Object?>{}, cocuklar: _c2, satir: 24, sira: _c0.length));
    tydSatir = 26;
    _c0.add(SanalOge('yazı', tydBicim(['son: ', v_son]), <String, Object?>{}, satir: 26, sira: _c0.length));
    tydSatir = 27;
    _c0.add(SanalOge('seçim', v_$15f$ehir, <String, Object?>{'seçenekler': v_$15f$ehirler, 'etiket': 'Şehir'}, olaylar: {
      'değişince': () {
        tydSatir = 29;
        v_son = tydIslem('+', 'şehir ', v_$15f$ehir);
      }
    }, bag: (v) { v_$15f$ehir = v; }, bagAdi: 'şehir', satir: 27, sira: _c0.length));
    tydSatir = 30;
    _c0.add(SanalOge('seçim', v_ya$15f$, <String, Object?>{'seçenekler': v_ya$15f$lar, 'etiket': 'Yaş'}, bag: (v) { v_ya$15f$ = v; }, bagAdi: 'yaş', satir: 30, sira: _c0.length));
    tydSatir = 31;
    _c0.add(SanalOge('yazı', tydBicim(['seneye ', tydIslem('+', v_ya$15f$, 1)]), <String, Object?>{}, satir: 31, sira: _c0.length));
    tydSatir = 32;
    _c0.add(SanalOge('kaydırıcı', v_ses, <String, Object?>{'en_az': 0, 'en_çok': 100, 'adım': 5, 'etiket': 'Ses'}, olaylar: {
      'değişince': () {
        tydSatir = 34;
        v_son = tydBicim(['ses ', v_ses]);
      }
    }, bag: (v) { v_ses = v; }, bagAdi: 'ses', satir: 32, sira: _c0.length));
    tydSatir = 35;
    _c0.add(SanalOge('kaydırıcı', v_oran, <String, Object?>{'en_az': 0, 'en_çok': 1, 'adım': 0.1, 'etiket': 'Oran'}, bag: (v) { v_oran = v; }, bagAdi: 'oran', satir: 35, sira: _c0.length));
    tydSatir = 36;
    _c0.add(SanalOge('ilerleme', v_ses, <String, Object?>{'etiket': 'Bitti'}, satir: 36, sira: _c0.length));
    tydSatir = 37;
    _c0.add(SanalOge('tarih_seç', v_g$fc$n, <String, Object?>{'etiket': 'Gün'}, bag: (v) { v_g$fc$n = v; }, bagAdi: 'gün', satir: 37, sira: _c0.length));
    tydSatir = 38;
    _c0.add(SanalOge('tablo', v_ki$15f$iler, <String, Object?>{'başlıklar': tydCagir(tydYerlesikler['liste'], ['Ad', 'Doğum yılı']), 'seçilen': v_s$131$ra}, olaylar: {
      'tıklanınca': () {
        tydSatir = 40;
        v_son = tydUye(tydCagir(tydUye(v_ki$15f$iler, 'öğe'), [v_s$131$ra]), 'ad');
      }
    }, bag: (v) { v_s$131$ra = v; }, bagAdi: 'sıra', satir: 38, sira: _c0.length));
    tydSatir = 41;
    final _c3 = <SanalOge>[];
    tydSatir = 42;
    final _c4 = <SanalOge>[];
    tydSatir = 43;
    _c4.add(SanalOge('yazı', 'birinci sayfa', <String, Object?>{}, satir: 43, sira: _c4.length));
    tydSatir = 42;
    _c3.add(SanalOge('sekme', 'Bir', <String, Object?>{}, cocuklar: _c4, satir: 42, sira: _c3.length));
    tydSatir = 44;
    final _c5 = <SanalOge>[];
    tydSatir = 45;
    _c5.add(SanalOge('yazı', 'ikinci sayfa', <String, Object?>{}, satir: 45, sira: _c5.length));
    tydSatir = 44;
    _c3.add(SanalOge('sekme', 'İki', <String, Object?>{}, cocuklar: _c5, satir: 44, sira: _c3.length));
    tydSatir = 41;
    _c0.add(SanalOge('sekmeler', null, <String, Object?>{'seçilen': v_sayfa}, cocuklar: _c3, bag: (v) { v_sayfa = v; }, bagAdi: 'sayfa', satir: 41, sira: _c0.length));
    tydSatir = 46;
    final _c6 = <SanalOge>[];
    if (v_a$e7$$131$k == true) {
      tydSatir = 47;
      _c6.add(SanalOge('yazı', tydBicim([tydUye(tydCagir(tydUye(v_ki$15f$iler, 'öğe'), [v_s$131$ra]), 'ad'), ' silinecek.']), <String, Object?>{}, satir: 47, sira: _c6.length));
      tydSatir = 48;
      _c6.add(SanalOge('düğme', 'Sil', <String, Object?>{}, olaylar: {
        'tıklanınca': () {
          tydSatir = 50;
          tydCagir(tydUye(v_ki$15f$iler, 'çıkar'), [tydCagir(tydUye(v_ki$15f$iler, 'öğe'), [v_s$131$ra])]);
          tydSatir = 51;
          v_s$131$ra = 0;
          tydSatir = 52;
          v_a$e7$$131$k = false;
        }
      }, satir: 48, sira: _c6.length));
    }
    tydSatir = 46;
    _c0.add(SanalOge('ileti', v_a$e7$$131$k, <String, Object?>{'başlık': 'Silinsin mi?'}, cocuklar: _c6, bag: (v) { v_a$e7$$131$k = v; }, bagAdi: 'açık', satir: 46, sira: _c0.length));
    return _c0;
  }
}

void _hataPenceresi(String ileti) {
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

FutureOr<EkranKaynagi?> _baslat(Object? _) {
  _program();
  return _Ekran();
}

void main() => tydAyriCalistir(
      _baslat,
      null,
      dizin: File(Platform.resolvedExecutable).parent.path,
      cikti: (satirlar) => satirlar.forEach(tydCikti),
      hataBildir: (h) => stderr.writeln('Hata (${h.yer}): ${h.mesaj}'),
      hata: (h) => _hataPenceresi(h.toString()),
    );

EkranKaynagi derlenmisEkran() {
  _program();
  return _Ekran();
}

Object? derlenmisDeger(String ad) => switch (ad) {
      'şehir' => v_$15f$ehir,
      'yaş' => v_ya$15f$,
      'ses' => v_ses,
      'sıra' => v_s$131$ra,
      'sayfa' => v_sayfa,
      'gün' => v_g$fc$n,
      'açık' => v_a$e7$$131$k,
      _ => null,
    };
