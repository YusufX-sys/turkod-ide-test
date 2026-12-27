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
//
// Program ayrı bir isolate'te çalışır (tyd_oynatici/ayri_program.dart): uzun hesap ya da bitmeyen
// döngü IDE'yi dondurmaz; panelin altında bildirim ve Durdur düğmesi görünür.
//
// Oyunlar (kullan oyun / oyun3b) gerçek oyun motorunda çalışır, görüntüsü bu panelde
// durur (tyd_oyun_onizleme.dart); kod değişince oyun baştan başlar.
import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:path/path.dart' as p;
import 'package:provider/provider.dart';
import 'package:tyd_oynatici/ayri_program.dart';
import 'package:tyd_oynatici/bekci.dart';
import 'package:tyd_oynatici/cizici.dart';
import 'package:tyd_oynatici/ekran.dart';
import 'package:tyd_oynatici/sunucu.dart';
import 'package:tyd_oynatici/yorumlayici.dart';

import 'main.dart';
import 'tyd_oyun_onizleme.dart';

bool tydOnizlenebilir(String? yol) => yol != null && yol.toLowerCase().endsWith('.tyd');

/// Yazarken kendiliğinden çalışan kodun en uzun süresi (saniye): yarım yazılmış bir döngü
/// bilgisayarı durmadan yormasın. Düğmeyle başlayan işte sınır yoktur, Durdur vardır.
const _enCokSaniye = 10;

Object? _kopya(Object? x) => x is List ? [for (final e in x) _kopya(e)] : x;

// Programın isolate'inde yaşar: önceki çalıştırma ve başlangıç değerleri.
Yorumlayici? _oncekiProgram;
Map<String, Object?> _oncekiBaslangic = {};

/// Programın isolate'inde çalışır: programı baştan çalıştırır, durumunu öncekinden taşır.
EkranKaynagi? _onizlemeKur(Object? veri) {
  final (ir, sifirla) = veri as (Map, bool);
  final y = Yorumlayici(ir['program'] as List);
  final eski = sifirla ? null : _oncekiProgram;
  final eskiBaslangic = _oncekiBaslangic;
  _oncekiProgram = y;
  _oncekiBaslangic = {};
  try {
    y.calistir(ir['govde'] as List);
  } finally {
    final baslangic = _oncekiBaslangic = <String, Object?>{
      for (final e in y.program.entries)
        if (e.value is! TydKomut) e.key: _kopya(e.value),
    };
    if (eski != null) {
      for (final ad in baslangic.keys) {
        if (eskiBaslangic.containsKey(ad) &&
            esit(eskiBaslangic[ad], baslangic[ad]) &&
            eski.program.containsKey(ad)) {
          y.program[ad] = eski.program[ad];
        }
      }
    }
  }
  return y.pencere == null ? null : YorumlayiciEkrani(y);
}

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
  AyriProgram? _program;

  /// Program en az bir kez çalıştı; penceresi var.
  bool _hazir = false, _pencereVar = false;
  List<Map> _hatalar = [];
  String? _calismaHatasi;
  String? _olayHatasi;
  String? _bilgi;
  final ValueNotifier<List<String>> _cikti = ValueNotifier(const []);
  int _surum = 0;
  int _istek = 0;

  // Python gerektiren programlar (yapay zekâ, hazır kitaplık, kullan): düğmeyle
  // çalıştırılır; mantık Python'da, ekranı bu panel çizer (calisma.py, panel kipi).
  bool _calistirilabilir = false;
  Process? _surec;
  UzakEkran? _uzakEkran;
  ProgramBekcisi? _bekci;
  bool _kodDegisti = false;
  bool _baslatiliyor = false;

  // Oyun: gerçek motorda, görünmeden çalışır; panel görüntüsünü gösterir.
  late final OyunMotoru _motor;
  bool _oyunMu = false;
  bool _motorYok = false;

  // Motorun içine doğrudan ulaşan (köprülü) oyun yazarken kendiliğinden çalışmaz: düğmeyle
  // ve her seferinde yeni açılan motorda çalıştırılır.
  Map? _izinliOyun;

  // Motor kurulurken arka uca arada sorulur (kurulum başka sekmeden de başlamış olabilir).
  Timer? _kurulum;
  DateTime? _kurulumIstendi;
  bool _kuruluyor = false;

  @override
  void initState() {
    super.initState();
    final arka = context.read<BackendService>();
    _motor = OyunMotoru(
        hazirla: () => arka.call('tyd_oyun_onizleme_hazirla',
            {if (!widget.yol.startsWith('untitled:')) 'dosya': widget.yol}))
      ..addListener(_motorDegisti);
    _ed = context.read<EditorProvider>();
    _ed.activeContent.addListener(_degisti);
    _yenile();
  }

  @override
  void dispose() {
    _surec?.kill();
    _bekci?.dispose();
    _program?.dispose();
    _zaman?.cancel();
    _kurulum?.cancel();
    _motor
      ..removeListener(_motorDegisti)
      ..dispose();
    _ed.activeContent.removeListener(_degisti);
    _cikti.dispose();
    super.dispose();
  }

  void _motorDegisti() {
    if (mounted) setState(() {});
  }

  /// Oyun motorunu terminalde kurar; bitince önizleme kendiliğinden açılır.
  void _motoruKur() {
    context.read<UiProvider>().revealTerminal();
    unawaited(context.read<TerminalProvider>().sendCommand('turkod godot kur'));
    _kurulumIstendi = DateTime.now();
    setState(() => _kurulumuIzle(true));
  }

  /// [suruyor]: arka uca göre kurulum sürüyor. Komut başlayana kadar biraz beklenir;
  /// kurulum yarıda kaldıysa düğme yeniden açılır.
  void _kurulumuIzle(bool suruyor) {
    final i = _kurulumIstendi;
    _kuruluyor = _motorYok &&
        (suruyor || (i != null && DateTime.now().difference(i) < const Duration(seconds: 15)));
    if (_kuruluyor) {
      _kurulum ??= Timer.periodic(const Duration(seconds: 3), (_) => _yenile());
    } else {
      _kurulum?.cancel();
      _kurulum = null;
    }
  }

  void _izinliBaslat() {
    _kodDegisti = false;
    _motor
      ..kapat()
      ..goster(_izinliOyun!);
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
    final oyun = r['oyun'];
    _motorYok = r['motor_yok'] == true;
    if (oyun is Map || bilgi is String || ir is Map) _kurulumuIzle(r['kuruluyor'] == true);
    if (oyun is Map) {
      _pythonDurdur();
      final izinli = oyun['izin'] == true;
      if (_izinliOyun != null && !izinli) _motor.kapat();
      _kodDegisti = izinli && _motor.durum != OyunDurumu.kapali;
      setState(() {
        _hatalar = hatalar;
        _bilgi = null;
        _calistirilabilir = false;
        _ir = null;
        _programiKapat();
        _olayHatasi = null;
        _calismaHatasi = null;
        _oyunMu = true;
        _izinliOyun = izinli ? oyun : null;
      });
      if (!izinli) _motor.goster(oyun);
      return;
    }
    if (_oyunMu && (bilgi is String || ir is Map)) {
      _oyunMu = false; // program artık oyun değil: motor kapanır
      _izinliOyun = null;
      _kodDegisti = false;
      _motor.kapat();
    }
    if (bilgi is String) {
      setState(() {
        _hatalar = hatalar;
        _bilgi = bilgi;
        _calistirilabilir = r['calistirilabilir'] == true;
        _programiKapat();
        if (_surec != null) _kodDegisti = true;
      });
      return;
    }
    _pythonDurdur();
    _calistirilabilir = false;
    _bilgi = null;
    if (ir is! Map) {
      setState(() => _hatalar = hatalar);
      return;
    }
    _hatalar = hatalar;
    _calistir(ir);
  }

  /// Python gerektiren programı panelde çalıştırır (önceki çalışma durdurulur).
  Future<void> _pythonBaslat() async {
    _pythonDurdur();
    setState(() {
      _baslatiliyor = true;
      _olayHatasi = null;
      _calismaHatasi = null;
      _kodDegisti = false;
    });
    _cikti.value = const [];
    Map<String, dynamic> r;
    try {
      r = await context.read<BackendService>().call('tyd_onizleme_hazirla', {
        'kod': _ed.activeContent.value,
        if (!widget.yol.startsWith('untitled:')) 'dosya': widget.yol,
      });
    } catch (e) {
      if (mounted) setState(() => _baslatiliyor = false);
      return;
    }
    if (!mounted) return;
    final komut = r['komut'];
    if (komut is! List || komut.isEmpty) {
      setState(() {
        _baslatiliyor = false;
        _calismaHatasi = '${r['hata'] ?? 'Program hazırlanamadı.'}';
      });
      return;
    }
    final Process surec;
    try {
      surec = await Process.start(
        komut.first as String,
        [for (final a in komut.skip(1)) a as String],
        workingDirectory: r['cwd'] as String?,
        environment: {
          for (final e in ((r['ortam'] as Map?) ?? const {}).entries) '${e.key}': '${e.value}',
        },
      );
    } catch (e) {
      setState(() {
        _baslatiliyor = false;
        _calismaHatasi = 'Program başlatılamadı: $e';
      });
      return;
    }
    if (!mounted) {
      surec.kill();
      return;
    }
    final bekci = ProgramBekcisi(durdurIlet: (no) => _pythonaGonder({'durdur': no}));
    final gonder = bekci.gonderici(_pythonaGonder);
    setState(() {
      _surec = surec;
      _bekci = bekci;
      _baslatiliyor = false;
    });
    surec.stdout.transform(utf8.decoder).transform(const LineSplitter()).listen((satir) {
      if (!identical(_surec, surec) || !mounted) return;
      if (satir.startsWith('\u0001TYD ')) {
        try {
          final m = jsonDecode(satir.substring(5));
          if (m is! Map) return;
          bekci.al(m);
          if (m['ogeler'] is List) setState(() => _uzakEkran = UzakEkran(m, gonder));
        } catch (_) {}
      } else {
        _yaz(satir);
      }
    });
    surec.stderr.transform(utf8.decoder).transform(const LineSplitter()).listen((satir) {
      if (!identical(_surec, surec) || !mounted || satir.trim().isEmpty) return;
      if (satir.startsWith('Hata (')) {
        setState(() => _olayHatasi = satir);
      } else {
        _yaz(satir);
      }
    });
    unawaited(surec.exitCode.then((_) {
      if (identical(_surec, surec) && mounted) setState(() => _surec = null);
    }));
  }

  void _pythonDurdur() {
    _surec?.kill();
    _surec = null;
    _uzakEkran = null;
    final b = _bekci;
    _bekci = null;
    // Bildirimi dinleyen öğe ekrandan kalktıktan sonra.
    if (b != null) WidgetsBinding.instance.addPostFrameCallback((_) => b.dispose());
  }

  void _programiKapat() {
    final p = _program;
    _program = null;
    _hazir = _pencereVar = false;
    if (p == null) return;
    p.kapat();
    WidgetsBinding.instance.addPostFrameCallback((_) => p.dispose());
  }

  void _pythonaGonder(Map<String, Object?> m) {
    try {
      _surec?.stdin.writeln(jsonEncode(m));
    } catch (_) {}
  }

  void _yaz(String s) => _hepsiniYaz([s]);

  void _hepsiniYaz(List<String> satirlar) {
    if (!mounted) return;
    final l = [
      ..._cikti.value,
      ...satirlar.length > 200 ? satirlar.sublist(satirlar.length - 200) : satirlar
    ];
    _cikti.value = l.length > 200 ? l.sublist(l.length - 200) : l;
  }

  void _calistir(Map ir, {bool sifirla = false}) {
    final program = _program ??= AyriProgram(
      _onizlemeKur,
      cikti: _hepsiniYaz,
      temizle: () {
        if (mounted) _cikti.value = const []; // çıktı bu çalıştırmanınki (program baştan çalışır)
      },
      hataBildir: (h) {
        if (mounted) setState(() => _olayHatasi = h.toString());
      },
    )..addListener(_programDegisti);
    setState(() {
      _ir = ir;
      _olayHatasi = null;
      if (sifirla) _surum++;
    });
    program.kur((ir, sifirla), enCok: _enCokSaniye);
  }

  void _programDegisti() {
    final p = _program;
    if (!mounted || p == null || !p.kuruldu) return;
    final hata = p.kurulamadi?.toString(), pencere = p.ekran != null;
    if (hata == _calismaHatasi && pencere == _pencereVar && _hazir) return;
    setState(() {
      _hazir = true;
      _pencereVar = pencere;
      _calismaHatasi = hata;
    });
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final program = _program;
    Widget govde;
    final uzak = _uzakEkran;
    if (_izinliOyun != null && _motor.durum == OyunDurumu.kapali) {
      govde = _ileti(cs, Icons.play_circle_outline, 'Önizlemede çalıştır',
          'Bu oyun oyun motorunun özel komutlarını kullanıyor; yazarken kendiliğinden çalıştırılmaz.',
          dugme: FilledButton.icon(
            key: const ValueKey('onizleme.oyunCalistir'),
            icon: const Icon(Icons.play_arrow, size: 18),
            label: const Text('Önizlemede çalıştır'),
            onPressed: _izinliBaslat,
          ));
    } else if (_oyunMu) {
      govde = _motor.durum == OyunDurumu.motorHatasi
          ? _ileti(cs, Icons.error_outline, 'Oyun önizlenemedi', _motor.ileti ?? '')
          : OyunGorunumu(
              motor: _motor,
              baskaYerde: context.watch<TerminalProvider?>()?.programCalisiyor ?? false,
            );
    } else if (_motorYok) {
      govde = _ileti(cs, Icons.sports_esports_outlined, 'Oyun motoru kurulu değil', _bilgi ?? '',
          dugme: FilledButton.icon(
            key: const ValueKey('onizleme.motorKur'),
            icon: !_kuruluyor
                ? const Icon(Icons.download, size: 18)
                : const SizedBox(
                    width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2)),
            label: Text(_kuruluyor ? 'Kuruluyor…' : 'Oyun motorunu kur'),
            onPressed: _kuruluyor ? null : _motoruKur,
          ));
    } else if (_bilgi != null && uzak != null) {
      govde = ClipRect(
        child: HesapBildirimi(
          bekci: _bekci!,
          child: TydPencere(
            panelde: true,
            kaynak: uzak,
            dizin: widget.yol.startsWith('untitled:') ? '.' : p.dirname(widget.yol),
            hataBildir: (h) {
              if (mounted) setState(() => _olayHatasi = h.toString());
            },
          ),
        ),
      );
    } else if (_bilgi != null && _calistirilabilir) {
      govde = Center(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            Icon(Icons.play_circle_outline, color: cs.primary, size: 30),
            const SizedBox(height: 8),
            Text(_surec != null ? 'Program çalışıyor' : 'Önizlemede çalıştır',
                style: const TextStyle(fontWeight: FontWeight.w600)),
            const SizedBox(height: 6),
            Text(_surec != null ? 'Programın çıktısı aşağıda.' : _bilgi!,
                textAlign: TextAlign.center, style: TextStyle(color: cs.onSurfaceVariant)),
            const SizedBox(height: 12),
            if (_surec == null)
              FilledButton.icon(
                key: const ValueKey('onizleme.calistir'),
                icon: _baslatiliyor
                    ? const SizedBox(
                        width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                    : const Icon(Icons.play_arrow, size: 18),
                label: const Text('Önizlemede çalıştır'),
                onPressed: _baslatiliyor ? null : _pythonBaslat,
              ),
          ]),
        ),
      );
    } else if (_bilgi != null) {
      govde = _ileti(cs, Icons.info_outline, 'Önizleme yok', _bilgi!);
    } else if (program == null || !_hazir) {
      final metin = Center(
          child: Text(_hatalar.isEmpty ? 'Önizleme hazırlanıyor…' : 'Kod düzelince önizleme açılacak.',
              style: TextStyle(color: cs.onSurfaceVariant)));
      govde = program == null ? metin : HesapBildirimi(bekci: program.bekci, child: metin);
    } else if (_calismaHatasi != null) {
      govde = HesapBildirimi(
          bekci: program.bekci,
          child: _ileti(cs, Icons.error_outline, 'Program çalışırken durdu', _calismaHatasi!));
    } else if (_pencereVar) {
      govde = ClipRect(
        child: AyriPencere(
          program: program,
          surum: _surum,
          panelde: true,
          dizin: widget.yol.startsWith('untitled:') ? '.' : p.dirname(widget.yol),
        ),
      );
    } else {
      govde = HesapBildirimi(
          bekci: program.bekci,
          child: _ileti(cs, Icons.terminal, 'Bu programda pencere yok',
              'Pencere eklemek için:  pencere "Başlık":\nProgramın çıktısı aşağıda.'));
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
            if (_surec != null)
              IconButton(
                tooltip: 'Programı durdur',
                iconSize: 16,
                visualDensity: VisualDensity.compact,
                onPressed: () => setState(_pythonDurdur),
                icon: const Icon(Icons.stop_circle_outlined),
              ),
            if (_oyunMu) ...[
              IconButton(
                key: const ValueKey('onizleme.duraklat'),
                tooltip: _motor.duraklatildi ? 'Oyunu sürdür' : 'Oyunu duraklat',
                iconSize: 16,
                visualDensity: VisualDensity.compact,
                onPressed: _motor.durum == OyunDurumu.oynuyor
                    ? () => _motor.duraklat(!_motor.duraklatildi)
                    : null,
                icon: Icon(_motor.duraklatildi ? Icons.play_arrow : Icons.pause),
              ),
              IconButton(
                key: const ValueKey('onizleme.ses'),
                tooltip: _motor.sesAcik ? 'Oyunun sesini kapat' : 'Oyunun sesini aç',
                iconSize: 16,
                visualDensity: VisualDensity.compact,
                onPressed: () => _motor.ses(!_motor.sesAcik),
                icon: Icon(_motor.sesAcik ? Icons.volume_up : Icons.volume_off),
              ),
            ],
            IconButton(
              tooltip: 'Baştan başlat',
              iconSize: 16,
              visualDensity: VisualDensity.compact,
              onPressed: _izinliOyun != null
                  ? _izinliBaslat
                  : _oyunMu
                  ? _motor.bastan
                  : _motorYok
                  ? _yenile
                  : _calistirilabilir
                  ? _pythonBaslat
                  : _ir == null
                      ? null
                      : () => _calistir(_ir!, sifirla: true),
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
              '${_hazir || _oyunMu ? '\nÖnizleme son doğru hâli gösteriyor.' : ''}'),
        if (_oyunMu &&
            (_motor.durum == OyunDurumu.hata || _motor.durum == OyunDurumu.takildi) &&
            _motor.ileti != null)
          _serit(cs, cs.errorContainer, cs.onErrorContainer, _motor.ileti!),
        if (_kodDegisti && (_surec != null || _izinliOyun != null))
          _serit(cs, cs.secondaryContainer, cs.onSecondaryContainer,
              'Kod değişti; yeni hâlini görmek için baştan başlat (↻).'),
        if (_olayHatasi != null)
          _serit(cs, cs.tertiaryContainer, cs.onTertiaryContainer, _olayHatasi!),
        Expanded(child: govde),
        ValueListenableBuilder<List<String>>(
          valueListenable: _oyunMu ? _motor.cikti : _cikti,
          builder: (context, satirlar, _) => satirlar.isEmpty
              ? const SizedBox.shrink()
              : Container(
                  constraints: BoxConstraints(maxHeight: !_pencereVar && !_oyunMu ? 400 : 110),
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

  Widget _ileti(ColorScheme cs, IconData simge, String baslik, String metin, {Widget? dugme}) =>
      Center(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            Icon(simge, color: cs.onSurfaceVariant),
            const SizedBox(height: 8),
            Text(baslik, style: const TextStyle(fontWeight: FontWeight.w600)),
            const SizedBox(height: 6),
            Text(metin, textAlign: TextAlign.center, style: TextStyle(color: cs.onSurfaceVariant)),
            if (dugme != null) ...[const SizedBox(height: 12), dugme],
          ]),
        ),
      );
}
