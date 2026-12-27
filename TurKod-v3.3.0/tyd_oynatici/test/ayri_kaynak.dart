// Var olan pencere testleri, programın ayrı isolate'te çalıştığı yoldan da geçsin diye: aynı
// dönüşüm (ProgramTarafi → düz veri → UzakEkran), isolate'siz ve hemen.
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:tyd_oynatici/cizici.dart';
import 'package:tyd_oynatici/program_tarafi.dart';
import 'package:tyd_oynatici/sunucu.dart';
import 'package:tyd_oynatici/yorumlayici.dart';

/// doğru: aşağıdaki işlev programı ayrı çalışıyormuş gibi bağlar (ayri_pencere_test.dart).
bool ayriDene = false;

Widget denenenPencere(
        {Key? key,
        required EkranKaynagi kaynak,
        required String dizin,
        required void Function(TydHata) hataBildir,
        bool panelde = false}) =>
    ayriDene && kaynak is! UzakEkran
        ? AyriTydPencere(
            key: key, kaynak: kaynak, dizin: dizin, hataBildir: hataBildir, panelde: panelde)
        : TydPencere(
            key: key, kaynak: kaynak, dizin: dizin, hataBildir: hataBildir, panelde: panelde);

class AyriTydPencere extends StatefulWidget {
  final EkranKaynagi kaynak;
  final String dizin;
  final bool panelde;
  final void Function(TydHata) hataBildir;
  const AyriTydPencere(
      {super.key,
      required this.kaynak,
      required this.dizin,
      required this.hataBildir,
      this.panelde = false});
  @override
  State<AyriTydPencere> createState() => _AyriTydPencereState();
}

class _Bozuk implements EkranKaynagi {
  final TydHata hata;
  final EkranKaynagi? onceki;
  _Bozuk(this.hata, this.onceki);
  @override
  String get temaAdi => onceki?.temaAdi ?? 'canlı';
  @override
  Map<String, Object?> temaAyarlari() => onceki?.temaAyarlari() ?? {};
  @override
  Map<String, Object?> pencereAyarlari() => throw hata;
  @override
  List<SanalOge> ogeler() => throw hata;
}

class _AyriTydPencereState extends State<AyriTydPencere> {
  EkranKaynagi? _ekran, _saglam;
  int _no = 0;
  final _bitince = <int, Completer<void>>{};
  late final _taraf = ProgramTarafi(_al, durdurSayisi: () => 0, durdurNo: () => 0, sonra: (f) => f());

  Future<void> _gonder(Map<String, Object?> m) {
    final no = ++_no;
    final c = _bitince[no] = Completer<void>();
    _taraf.al({...m, 'no': no});
    return c.future;
  }

  void _al(Map<String, Object?> m) {
    if (!mounted) return;
    final satir = (m['satır'] as int?) ?? 0;
    if (m['hata'] case final String h) widget.hataBildir(TydHata(h, satir));
    if (m['ekran'] case final Map e) {
      _saglam = _ekran = UzakEkran(e, _gonder);
    } else if (m['ekran_hatası'] case final String h) {
      _ekran = _Bozuk(TydHata(h, satir), _saglam);
    }
    if (m['sürer'] != true) _bitince.remove(m['no'])?.complete();
    _bitince.remove(m['bitti'])?.complete();
    if (_no > 0) setState(() {});
  }

  @override
  void initState() {
    super.initState();
    _taraf.kur(0, () => widget.kaynak);
  }

  @override
  void didUpdateWidget(AyriTydPencere eski) {
    super.didUpdateWidget(eski);
    if (!identical(eski.kaynak, widget.kaynak)) _taraf.kur(0, () => widget.kaynak);
  }

  @override
  Widget build(BuildContext context) => TydPencere(
      kaynak: _ekran!, dizin: widget.dizin, panelde: widget.panelde, hataBildir: widget.hataBildir);
}
