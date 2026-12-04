// TYD canlı önizleme: .tyd sekmesinde editörün sağındaki panel.
//
// Kod değiştikçe (kısa bir beklemeyle) arka uç kodu denetleyip ara temsili verir;
// panel programı TYD oynatıcının yorumlayıcısıyla IDE'nin içinde çalıştırır ve
// pencereyi oynatıcının çizicisiyle çizer: önizleme tıklanabilir ve gerçek
// programla aynı görünür. Kodda hata varsa son doğru hâl gösterilmeye devam eder.
//
// Durum korunur: kod değişince program baştan çalışır, ama başlangıç değeri
// değişmeyen program değerleri önizlemede ulaştıkları değerde kalır (ör. 5 kez
// tıklanan sayaç, yazı rengini değiştirince sıfırlanmaz). "Baştan başlat" hepsini sıfırlar.
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:path/path.dart' as p;
import 'package:provider/provider.dart';
import 'package:tyd_oynatici/cizici.dart';
import 'package:tyd_oynatici/ekran.dart';
import 'package:tyd_oynatici/yorumlayici.dart';

import 'main.dart';

bool tydOnizlenebilir(String? yol) => yol != null && yol.toLowerCase().endsWith('.tyd');

/// Önizlemede bir çalıştırmanın / olayın en çok adımı (bitmeyen döngü IDE'yi dondurmasın).
const _adimSiniri = 200000;

Object? _kopya(Object? x) => x is List ? [for (final e in x) _kopya(e)] : x;

class TydOnizlemePaneli extends StatefulWidget {
  final String yol;
  const TydOnizlemePaneli({super.key, required this.yol});
  @override
  State<TydOnizlemePaneli> createState() => _TydOnizlemePaneliState();
}

class _TydOnizlemePaneliState extends State<TydOnizlemePaneli> {
  late final EditorProvider _ed;
  Timer? _zaman;
  Map? _ir;
  Yorumlayici? _y;
  YorumlayiciEkrani? _ekran;
  Map<String, Object?> _baslangic = {};
  List<Map> _hatalar = [];
  String? _calismaHatasi;
  String? _olayHatasi;
  String? _bilgi;
  final ValueNotifier<List<String>> _cikti = ValueNotifier(const []);
  int _surum = 0;
  int _istek = 0;

  @override
  void initState() {
    super.initState();
    _ed = context.read<EditorProvider>();
    _ed.activeContent.addListener(_degisti);
    _yenile();
  }

  @override
  void dispose() {
    _zaman?.cancel();
    _ed.activeContent.removeListener(_degisti);
    _cikti.dispose();
    super.dispose();
  }

  void _degisti() {
    _zaman?.cancel();
    _zaman = Timer(const Duration(milliseconds: 350), _yenile);
  }

  Future<void> _yenile() async {
    final no = ++_istek;
    Map<String, dynamic> r;
    try {
      r = await context.read<BackendService>().call('tyd_onizleme', {
        'kod': _ed.activeContent.value,
        if (!widget.yol.startsWith('untitled:')) 'dosya': widget.yol,
      });
    } catch (_) {
      return; // arka uç meşgul ya da yeniden bağlanıyor: sonraki değişiklikte denenir
    }
    if (!mounted || no != _istek) return;
    final hatalar = [for (final h in (r['hatalar'] as List? ?? const [])) h as Map];
    final ir = r['ir'];
    final bilgi = r['bilgi'];
    if (bilgi is String) {
      setState(() {
        _hatalar = hatalar;
        _bilgi = bilgi;
        _y = null;
        _ekran = null;
      });
      return;
    }
    _bilgi = null;
    if (ir is! Map) {
      setState(() => _hatalar = hatalar);
      return;
    }
    _hatalar = hatalar;
    _calistir(ir);
  }

  void _yaz(String s) {
    final l = [..._cikti.value, s];
    _cikti.value = l.length > 200 ? l.sublist(l.length - 200) : l;
  }

  void _calistir(Map ir, {bool sifirla = false}) {
    _cikti.value = const []; // çıktı bu çalıştırmanınki (program baştan çalışır)
    tydCikti = _yaz;
    tydGirdi = null;
    tydAdimSiniri = _adimSiniri;
    tydAdim = 0;
    final y = Yorumlayici(ir['program'] as List);
    String? hata;
    try {
      y.calistir(ir['govde'] as List);
    } on TydHata catch (h) {
      hata = h.toString();
    }
    final baslangic = <String, Object?>{
      for (final e in y.program.entries)
        if (e.value is! TydKomut) e.key: _kopya(e.value),
    };
    final eski = _y;
    if (!sifirla && eski != null) {
      for (final ad in baslangic.keys) {
        if (_baslangic.containsKey(ad) &&
            esit(_baslangic[ad], baslangic[ad]) &&
            eski.program.containsKey(ad)) {
          y.program[ad] = eski.program[ad];
        }
      }
    }
    setState(() {
      _ir = ir;
      _y = y;
      _ekran = y.pencere == null ? null : YorumlayiciEkrani(y);
      _baslangic = baslangic;
      _calismaHatasi = hata;
      _olayHatasi = null;
      if (sifirla) _surum++;
    });
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final ekran = _ekran;
    Widget govde;
    if (_bilgi != null) {
      govde = _ileti(cs, Icons.info_outline, 'Önizleme yok', _bilgi!);
    } else if (_y == null) {
      govde = Center(
          child: Text(_hatalar.isEmpty ? 'Önizleme hazırlanıyor…' : 'Kod düzelince önizleme açılacak.',
              style: TextStyle(color: cs.onSurfaceVariant)));
    } else if (_calismaHatasi != null) {
      govde = _ileti(cs, Icons.error_outline, 'Program çalışırken durdu', _calismaHatasi!);
    } else if (ekran != null) {
      govde = ClipRect(
        child: TydPencere(
          key: ValueKey(_surum),
          kaynak: ekran,
          dizin: widget.yol.startsWith('untitled:') ? '.' : p.dirname(widget.yol),
          hataBildir: (h) {
            if (mounted) setState(() => _olayHatasi = h.toString());
          },
        ),
      );
    } else {
      govde = _ileti(cs, Icons.terminal, 'Bu programda pencere yok',
          'Pencere eklemek için:  pencere "Başlık":\nProgramın çıktısı aşağıda.');
    }
    return Material(
      color: cs.surface,
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Container(
          height: 34,
          padding: const EdgeInsets.only(left: 10),
          color: cs.surfaceContainerHigh,
          child: Row(children: [
            Icon(Icons.preview_outlined, size: 16, color: cs.primary),
            const SizedBox(width: 6),
            const Expanded(
                child: Text('Canlı Önizleme',
                    style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600))),
            IconButton(
              tooltip: 'Baştan başlat',
              iconSize: 16,
              visualDensity: VisualDensity.compact,
              onPressed: _ir == null ? null : () => _calistir(_ir!, sifirla: true),
              icon: const Icon(Icons.restart_alt),
            ),
            IconButton(
              tooltip: 'Önizlemeyi kapat (Görünüm → TYD Canlı Önizleme)',
              iconSize: 16,
              visualDensity: VisualDensity.compact,
              onPressed: () => context.read<UiProvider>().toggleTydOnizleme(),
              icon: const Icon(Icons.close),
            ),
          ]),
        ),
        if (_hatalar.isNotEmpty)
          _serit(cs, cs.errorContainer, cs.onErrorContainer,
              '${_hatalar.first['satir']}. satır: ${_hatalar.first['mesaj']}'
              '${_hatalar.length > 1 ? '  (+${_hatalar.length - 1} hata)' : ''}'
              '${_y != null ? '\nÖnizleme son doğru hâli gösteriyor.' : ''}'),
        if (_olayHatasi != null)
          _serit(cs, cs.tertiaryContainer, cs.onTertiaryContainer, _olayHatasi!),
        Expanded(child: govde),
        ValueListenableBuilder<List<String>>(
          valueListenable: _cikti,
          builder: (context, satirlar, _) => satirlar.isEmpty
              ? const SizedBox.shrink()
              : Container(
                  constraints: BoxConstraints(maxHeight: ekran == null ? 400 : 110),
                  color: cs.surfaceContainerLowest,
                  child: ListView(
                    shrinkWrap: true,
                    reverse: true,
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                    children: [
                      for (final s in satirlar.reversed)
                        Text(s,
                            style: const TextStyle(fontFamily: 'Consolas', fontSize: 12.5)),
                    ],
                  ),
                ),
        ),
      ]),
    );
  }

  Widget _serit(ColorScheme cs, Color arka, Color yazi, String metin) => Container(
        color: arka,
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
        child: Text(metin, style: TextStyle(color: yazi, fontSize: 12.5)),
      );

  Widget _ileti(ColorScheme cs, IconData simge, String baslik, String metin) => Center(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            Icon(simge, color: cs.onSurfaceVariant),
            const SizedBox(height: 8),
            Text(baslik, style: const TextStyle(fontWeight: FontWeight.w600)),
            const SizedBox(height: 6),
            Text(metin, textAlign: TextAlign.center, style: TextStyle(color: cs.onSurfaceVariant)),
          ]),
        ),
      );
}
