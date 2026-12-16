// "Python'da nasıl yazılır?" penceresi: açık .tyd dosyasının Python karşılığını
// TYD ile yan yana, satır satır eşleşmiş gösterir (TYD'den Python'a geçiş).
//
// Arka uç (`tyd_python_karsiligi`) Python metnini ve eşleşen parçaları verir:
// her parça bir TYD satır aralığının ([ilk, son], 1 tabanlı) Python'daki
// aralığıdır; parçalar iç içe olabilir. Pencere iki sütunu bu parçaların
// başlarına (ve bitişlerine) göre hizalar: eşleşen satırlar aynı yükseklikte
// durur, kısa kalan tarafa boş satır eklenir. Bir satırın üstüne gelince ya da
// tıklayınca onu içeren en içteki parça iki tarafta da vurgulanır.
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import 'main.dart';
import 'markdown_gorunum.dart';

/// Etkin sekme TYD dosyası mı (Python karşılığı yalnızca onda gösterilir)?
bool pythonKarsiligiVarMi(String? yol) => yol != null && yol.toLowerCase().endsWith('.tyd');

/// Öğren → TYD: Python'da nasıl yazılır? (komut paleti, araç çubuğu, Kodi).
Future<void> pythonKarsiliginiGoster(BuildContext context) async {
  final ed = context.read<EditorProvider>();
  final tab = ed.activeTab;
  if (tab == null || !pythonKarsiligiVarMi(tab.path)) {
    showAppSnackbar(
        context, 'Python karşılığını görmek için önce bir TYD dosyası (.tyd) aç',
        kind: SnackKind.error);
    return;
  }
  final kod = ed.activeContent.value;
  final dosya = tab.filePath;
  await showDialog<void>(
    context: context,
    builder: (_) => PythonKarsiligiPenceresi(
      kod: kod,
      dosya: dosya,
      pythonAc: (python) async {
        await ed.createUntitled(content: python, uzanti: '.py', dirty: true);
        if (context.mounted) {
          showAppSnackbar(context, 'Python kodu yeni sekmede açıldı', kind: SnackKind.success);
        }
      },
    ),
  );
}

// ---------------------------------------------------------------------------
// Eşleşme ve hizalama (saf mantık; testler doğrudan dener)
// ---------------------------------------------------------------------------

/// Bir TYD satır aralığı ile onun Python'daki karşılığı (1 tabanlı, iki uç dahil).
class PythonParcasi {
  final int tydIlk, tydSon, pyIlk, pySon;
  const PythonParcasi(this.tydIlk, this.tydSon, this.pyIlk, this.pySon);

  /// `{"tyd": [ilk, son], "python": [ilk, son]}`; bozuksa null.
  static PythonParcasi? jsondan(Object? m) {
    if (m is! Map) return null;
    final t = m['tyd'], py = m['python'];
    if (t is! List || py is! List || t.length < 2 || py.length < 2) return null;
    final v = [t[0], t[1], py[0], py[1]];
    if (v.any((x) => x is! num)) return null;
    final s = [for (final x in v) (x as num).toInt()];
    if (s[0] < 1 || s[2] < 1 || s[1] < s[0] || s[3] < s[2]) return null;
    return PythonParcasi(s[0], s[1], s[2], s[3]);
  }

  bool tydIcerir(int satir) => satir >= tydIlk && satir <= tydSon;
  bool pyIcerir(int satir) => satir >= pyIlk && satir <= pySon;
}

/// Hizalanmış iki sütun: her sırada sol ve sağ satır numarası (1 tabanlı) ya da
/// boşluk (null). İki liste her zaman aynı uzunluktadır.
class HizaliSatirlar {
  final List<int?> tyd;
  final List<int?> python;
  const HizaliSatirlar(this.tyd, this.python);
}

/// Metnin satırları (sondaki tek satır sonu boş satır sayılmaz).
List<String> metinSatirlari(String metin) {
  final s = metin.replaceAll('\r\n', '\n').split('\n');
  if (s.length > 1 && s.last.isEmpty) s.removeLast();
  return s;
}

/// Parçaların başlarını ve bitişlerini (son + 1) hiza noktası yapar ve iki
/// tarafta da sırası bozulmayan en ağır nokta dizisini seçer (başlar bitişlerden
/// çok daha ağırdır: bir satırın karşılığıyla aynı hizada başlaması önceliklidir).
/// İki nokta arasındaki satırlar yan yana konur, kısa kalan tarafa boş satır eklenir.
HizaliSatirlar satirlariHizala(int tydSayisi, int pySayisi, List<PythonParcasi> parcalar) {
  final agirlik = <(int, int), int>{};
  void ekle((int, int) n, int w) {
    if (n.$1 > tydSayisi + 1 || n.$2 > pySayisi + 1) return;
    agirlik[n] = (agirlik[n] ?? 0) + w;
  }

  for (final p in parcalar) {
    ekle((p.tydIlk, p.pyIlk), 100);
    ekle((p.tydSon + 1, p.pySon + 1), 1);
  }
  final noktalar = agirlik.keys.toList()
    ..sort((a, b) => a.$1 != b.$1 ? a.$1.compareTo(b.$1) : a.$2.compareTo(b.$2));
  // En ağır, iki koordinatta da kesin artan zincir (küçük n için O(n²)).
  final enIyi = List<int>.filled(noktalar.length, 0);
  final onceki = List<int>.filled(noktalar.length, -1);
  var bas = -1;
  for (var i = 0; i < noktalar.length; i++) {
    final (ti, pi) = noktalar[i];
    var deger = 0;
    for (var j = 0; j < i; j++) {
      final (tj, pj) = noktalar[j];
      if (tj < ti && pj < pi && enIyi[j] > deger) {
        deger = enIyi[j];
        onceki[i] = j;
      }
    }
    enIyi[i] = deger + agirlik[noktalar[i]]!;
    if (bas < 0 || enIyi[i] > enIyi[bas]) bas = i;
  }
  final zincir = <(int, int)>[];
  for (var i = bas; i >= 0; i = onceki[i]) {
    zincir.insert(0, noktalar[i]);
  }
  final secilen = <(int, int)>[(1, 1)];
  for (final n in [...zincir, (tydSayisi + 1, pySayisi + 1)]) {
    if (n != secilen.last) secilen.add(n);
  }
  final tyd = <int?>[], python = <int?>[];
  for (var i = 0; i + 1 < secilen.length; i++) {
    final (t0, p0) = secilen[i];
    final (t1, p1) = secilen[i + 1];
    final boy = (t1 - t0) > (p1 - p0) ? t1 - t0 : p1 - p0;
    for (var k = 0; k < boy; k++) {
      tyd.add(t0 + k < t1 ? t0 + k : null);
      python.add(p0 + k < p1 ? p0 + k : null);
    }
  }
  return HizaliSatirlar(tyd, python);
}

/// Satırı içeren en içteki (en kısa) parçanın sırası; yoksa null.
int? enIcParca(List<PythonParcasi> parcalar, int satir, {required bool tyd}) {
  int? bulunan;
  var enKisa = 1 << 30;
  for (var i = 0; i < parcalar.length; i++) {
    final p = parcalar[i];
    final icerir = tyd ? p.tydIcerir(satir) : p.pyIcerir(satir);
    if (!icerir) continue;
    final boy = tyd ? p.tydSon - p.tydIlk : p.pySon - p.pyIlk;
    if (boy < enKisa) {
      enKisa = boy;
      bulunan = i;
    }
  }
  return bulunan;
}

// ---------------------------------------------------------------------------
// Python renklendirme (satır satır; TYD'deki tydSpanlar ile aynı renk paleti)
// ---------------------------------------------------------------------------

const pythonAnahtarlar = {
  'False', 'None', 'True', 'and', 'as', 'assert', 'async', 'await', 'break', 'class',
  'continue', 'def', 'del', 'elif', 'else', 'except', 'finally', 'for', 'from', 'global',
  'if', 'import', 'in', 'is', 'lambda', 'nonlocal', 'not', 'or', 'pass', 'raise',
  'return', 'try', 'while', 'with', 'yield', 'match', 'case', 'self',
};

const pythonYerlesikler = {
  'print', 'input', 'len', 'range', 'int', 'str', 'float', 'bool', 'list', 'dict', 'set',
  'tuple', 'abs', 'round', 'min', 'max', 'sum', 'sorted', 'reversed', 'enumerate', 'zip',
  'map', 'filter', 'open', 'isinstance', 'type', 'super', 'any', 'all', 'Exception',
  'ValueError', 'TypeError', 'KeyError', 'IndexError', 'ZeroDivisionError',
};

final RegExp _pyDesen = RegExp(
  r'''(#.*)|([rRbBfFuU]{0,2}(?:"(?:[^"\\]|\\.)*"?|'(?:[^'\\]|\\.)*'?))'''
  r'|(\d[\d_]*(?:\.\d[\d_]*)?(?:[eE][+-]?\d+)?)'
  r'|([A-Za-z_À-ɏ][A-Za-z0-9_À-ɏ]*)'
  r'|([-+*/%=<>!&|^~@:.,()\[\]{}]+)',
  unicode: true,
);

List<TextSpan> pythonSpanlar(String text, AppSyntaxPalette p, TextStyle base) {
  if (text.isEmpty) return const [];
  final spans = <TextSpan>[];
  var son = 0;
  for (final m in _pyDesen.allMatches(text)) {
    if (m.start > son) spans.add(TextSpan(text: text.substring(son, m.start), style: base));
    final TextStyle stil;
    if (m.group(1) != null) {
      stil = base.copyWith(color: p.comment, fontStyle: FontStyle.italic);
    } else if (m.group(2) != null) {
      stil = base.copyWith(color: p.string);
    } else if (m.group(3) != null) {
      stil = base.copyWith(color: p.number);
    } else if (m.group(4) != null) {
      final k = m.group(4)!;
      final sonra = text.substring(m.end).trimLeft();
      if (pythonAnahtarlar.contains(k)) {
        stil = base.copyWith(color: p.keyword, fontWeight: FontWeight.w600);
      } else if (pythonYerlesikler.contains(k) || sonra.startsWith('(')) {
        stil = base.copyWith(color: p.function);
      } else if (RegExp(r'^[A-Z]').hasMatch(k)) {
        stil = base.copyWith(color: p.typeColor);
      } else {
        stil = base;
      }
    } else {
      stil = base.copyWith(color: p.operatorColor);
    }
    spans.add(TextSpan(text: text.substring(m.start, m.end), style: stil));
    son = m.end;
  }
  if (son < text.length) spans.add(TextSpan(text: text.substring(son), style: base));
  return spans;
}

// ---------------------------------------------------------------------------
// Pencere
// ---------------------------------------------------------------------------

class PythonKarsiligiPenceresi extends StatefulWidget {
  /// Editördeki TYD kodu (kaydedilmemiş olabilir).
  final String kod;

  /// Dosyanın yolu (kaydedilmemiş sekmede null): `kullan` ile çağrılan dosyalar
  /// onun klasöründe aranır.
  final String? dosya;

  /// "Python dosyası olarak aç": Python metniyle yeni adsız .py sekmesi açar.
  final Future<void> Function(String python)? pythonAc;

  const PythonKarsiligiPenceresi({super.key, required this.kod, this.dosya, this.pythonAc});

  @override
  State<PythonKarsiligiPenceresi> createState() => _PythonKarsiligiPenceresiState();
}

class _PythonKarsiligiPenceresiState extends State<PythonKarsiligiPenceresi> {
  bool _yukleniyor = true;
  String _python = '';
  List<PythonParcasi> _parcalar = const [];
  List<String> _notlar = const [];
  String? _hata;

  /// Fareyle üstüne gelinen ve tıklanıp sabitlenen parça.
  int? _ustunde;
  int? _secili;
  bool _kopyalandi = false;
  Timer? _kopyaZamani;
  final ScrollController _dikey = ScrollController();

  @override
  void initState() {
    super.initState();
    _yukle();
  }

  @override
  void dispose() {
    _kopyaZamani?.cancel();
    _dikey.dispose();
    super.dispose();
  }

  Future<void> _yukle() async {
    try {
      final r = await context
          .read<BackendService>()
          .call('tyd_python_karsiligi', {'kod': widget.kod, 'dosya': widget.dosya});
      if (!mounted) return;
      setState(() {
        _yukleniyor = false;
        _python = '${r['python'] ?? ''}';
        _parcalar = [
          for (final x in (r['parcalar'] as List? ?? const []))
            if (PythonParcasi.jsondan(x) case final p?) p,
        ];
        _notlar = [for (final x in (r['notlar'] as List? ?? const [])) '$x'];
        final hata = r['hata'];
        _hata = hata is String && hata.trim().isNotEmpty
            ? hata
            : r['basarili'] == false
                ? 'Bu kodun Python karşılığı çıkarılamadı.'
                : null;
      });
    } on BackendException catch (e) {
      if (mounted) {
        setState(() {
          _yukleniyor = false;
          _hata = 'Python karşılığı alınamadı: ${e.message}';
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _yukleniyor = false;
          _hata = 'Python karşılığı alınamadı: $e';
        });
      }
    }
  }

  Future<void> _kopyala() async {
    await Clipboard.setData(ClipboardData(text: _python));
    if (!mounted) return;
    setState(() => _kopyalandi = true);
    _kopyaZamani?.cancel();
    _kopyaZamani = Timer(const Duration(seconds: 2), () {
      if (mounted) setState(() => _kopyalandi = false);
    });
  }

  Future<void> _dosyaOlarakAc() async {
    final ac = widget.pythonAc;
    if (ac == null) return;
    final nav = Navigator.of(context);
    await ac(_python);
    if (mounted) nav.maybePop();
  }

  @override
  Widget build(BuildContext context) {
    final boyut = MediaQuery.sizeOf(context);
    final cs = Theme.of(context).colorScheme;
    return Dialog(
      insetPadding: const EdgeInsets.all(24),
      child: SizedBox(
        width: boyut.width * 0.9,
        height: boyut.height * 0.88,
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          _baslik(cs),
          const Divider(height: 1),
          Expanded(child: _govde(cs)),
        ]),
      ),
    );
  }

  Widget _baslik(ColorScheme cs) => Padding(
        padding: const EdgeInsets.fromLTRB(16, 10, 8, 10),
        child: Row(children: [
          Icon(Icons.translate, color: cs.primary),
          const SizedBox(width: 10),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              const Text("Python'da nasıl yazılır?",
                  style: TextStyle(fontSize: 17, fontWeight: FontWeight.w600)),
              const SizedBox(height: 2),
              Text(
                  'Solda senin TYD kodun, sağda aynı programın Python hâli. Bir satırın üstüne '
                  'gel ya da tıkla: karşılığı iki tarafta da parlar.',
                  style: TextStyle(fontSize: 12, color: cs.onSurfaceVariant)),
            ]),
          ),
          IconButton(
            tooltip: 'Kapat',
            icon: const Icon(Icons.close),
            onPressed: () => Navigator.maybePop(context),
          ),
        ]),
      );

  Widget _govde(ColorScheme cs) {
    if (_yukleniyor) {
      return const Center(
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          CircularProgressIndicator(),
          SizedBox(height: 12),
          Text('Python karşılığı hazırlanıyor…'),
        ]),
      );
    }
    final pythonVar = _python.trim().isNotEmpty;
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      if (_hata != null) _hataKutusu(cs, _hata!),
      if (pythonVar) Expanded(child: _sutunlar(cs)) else const Spacer(),
      if (_notlar.isNotEmpty) _notKutusu(cs),
      _dugmeler(pythonVar),
    ]);
  }

  Widget _hataKutusu(ColorScheme cs, String hata) => Container(
        key: const ValueKey('pk.hata'),
        margin: const EdgeInsets.fromLTRB(16, 12, 16, 4),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: cs.errorContainer,
          borderRadius: BorderRadius.circular(10),
        ),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(Icons.error_outline, color: cs.onErrorContainer),
          const SizedBox(width: 10),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text('Bu kodu Python\'a çeviremedim',
                  style: TextStyle(fontWeight: FontWeight.w700, color: cs.onErrorContainer)),
              const SizedBox(height: 4),
              SelectableText(hata, style: TextStyle(color: cs.onErrorContainer)),
              const SizedBox(height: 4),
              Text('Önce kodundaki hatayı düzelt, sonra yeniden dene.',
                  style: TextStyle(fontSize: 12, color: cs.onErrorContainer)),
            ]),
          ),
        ]),
      );

  Widget _notKutusu(ColorScheme cs) => Container(
        key: const ValueKey('pk.notlar'),
        margin: const EdgeInsets.fromLTRB(16, 8, 16, 0),
        padding: const EdgeInsets.all(12),
        constraints: const BoxConstraints(maxHeight: 160),
        decoration: BoxDecoration(
          color: cs.tertiaryContainer.withValues(alpha: 0.55),
          borderRadius: BorderRadius.circular(10),
        ),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const KodiSimgesi(boyut: 26),
          const SizedBox(width: 10),
          Expanded(
            child: SingleChildScrollView(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                const Text("Kodi'nin notları",
                    style: TextStyle(fontWeight: FontWeight.w700)),
                for (final n in _notlar)
                  Padding(
                    padding: const EdgeInsets.only(top: 4),
                    child: MarkdownGorunum('• $n', yaziBoyutu: 12.5),
                  ),
              ]),
            ),
          ),
        ]),
      );

  Widget _dugmeler(bool pythonVar) => Padding(
        padding: const EdgeInsets.fromLTRB(16, 10, 16, 12),
        child: Wrap(alignment: WrapAlignment.end, spacing: 8, runSpacing: 8, children: [
          OutlinedButton.icon(
            key: const ValueKey('pk.kopyala'),
            icon: Icon(_kopyalandi ? Icons.check : Icons.copy, size: 18),
            label: Text(_kopyalandi ? 'Kopyalandı!' : 'Kopyala'),
            onPressed: pythonVar ? _kopyala : null,
          ),
          FilledButton.icon(
            key: const ValueKey('pk.dosya_ac'),
            icon: const Icon(Icons.open_in_new, size: 18),
            label: const Text('Python dosyası olarak aç'),
            onPressed: pythonVar && widget.pythonAc != null ? _dosyaOlarakAc : null,
          ),
        ]),
      );

  Widget _sutunlar(ColorScheme cs) {
    final tydSatirlari = metinSatirlari(widget.kod);
    final pySatirlari = metinSatirlari(_python);
    final hiza = satirlariHizala(tydSatirlari.length, pySatirlari.length, _parcalar);
    final palet = Theme.of(context).extension<AppSyntaxPalette>() ?? AppSyntaxPalette.fallback;
    final temel = TextStyle(fontFamily: kMonoFontFamily, fontSize: 13.5, color: cs.onSurface);
    final etkin = _ustunde ?? _secili;
    final vurgu = etkin != null && etkin < _parcalar.length ? _parcalar[etkin] : null;

    Widget sutun(bool tyd) {
      final satirlar = tyd ? tydSatirlari : pySatirlari;
      final sira = tyd ? hiza.tyd : hiza.python;
      final haneler = '${satirlar.length}'.length;
      return LayoutBuilder(
        builder: (context, kisit) => SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          child: ConstrainedBox(
            constraints: BoxConstraints(minWidth: kisit.maxWidth),
            child: IntrinsicWidth(
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                for (final no in sira)
                  PythonKarsiligiSatiri(
                    key: no == null ? null : ValueKey('pk.${tyd ? 'tyd' : 'py'}.$no'),
                    no: no,
                    haneler: haneler,
                    vurgulu: no != null &&
                        vurgu != null &&
                        (tyd ? vurgu.tydIcerir(no) : vurgu.pyIcerir(no)),
                    spanlar: no == null
                        ? const []
                        : tyd
                            ? tydSpanlar(satirlar[no - 1], palet, temel)
                            : pythonSpanlar(satirlar[no - 1], palet, temel),
                    ustuneGelince: no == null
                        ? null
                        : (gel) {
                            final i = gel ? enIcParca(_parcalar, no, tyd: tyd) : null;
                            if (i != _ustunde) setState(() => _ustunde = i);
                          },
                    tiklaninca: no == null
                        ? null
                        : () {
                            final i = enIcParca(_parcalar, no, tyd: tyd);
                            setState(() => _secili = i == _secili ? null : i);
                          },
                  ),
              ]),
            ),
          ),
        ),
      );
    }

    Widget sutunBasligi(String ad, IconData simge) => Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
          color: cs.surfaceContainerHigh,
          child: Row(children: [
            Icon(simge, size: 16, color: cs.primary),
            const SizedBox(width: 6),
            Text(ad, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13)),
          ]),
        );

    return Container(
      margin: const EdgeInsets.fromLTRB(16, 12, 16, 0),
      decoration: BoxDecoration(
        border: Border.all(color: cs.outlineVariant),
        borderRadius: BorderRadius.circular(8),
        color: cs.surface,
      ),
      clipBehavior: Clip.antiAlias,
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Row(children: [
          Expanded(child: sutunBasligi('TYD (senin kodun)', Icons.edit_note)),
          Container(width: 1, height: 30, color: cs.outlineVariant),
          Expanded(child: sutunBasligi('Python', Icons.code)),
        ]),
        Divider(height: 1, color: cs.outlineVariant),
        Expanded(
          child: Scrollbar(
            controller: _dikey,
            child: SingleChildScrollView(
              controller: _dikey,
              padding: const EdgeInsets.symmetric(vertical: 6),
              child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Expanded(child: sutun(true)),
                Expanded(
                  child: Container(
                    decoration: BoxDecoration(
                        border: Border(left: BorderSide(color: cs.outlineVariant))),
                    child: sutun(false),
                  ),
                ),
              ]),
            ),
          ),
        ),
      ]),
    );
  }
}

/// Bir sütunun tek satırı (boş satırsa [no] null). Satırların yüksekliği sabittir:
/// iki sütun bu sayede hizalı kalır.
class PythonKarsiligiSatiri extends StatelessWidget {
  static const double yukseklik = 22;
  final int? no;
  final int haneler;
  final bool vurgulu;
  final List<TextSpan> spanlar;
  final void Function(bool gel)? ustuneGelince;
  final VoidCallback? tiklaninca;

  const PythonKarsiligiSatiri({
    super.key,
    required this.no,
    required this.haneler,
    required this.vurgulu,
    required this.spanlar,
    this.ustuneGelince,
    this.tiklaninca,
  });

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final numaraStili = TextStyle(
        fontFamily: kMonoFontFamily, fontSize: 12, color: cs.onSurfaceVariant.withValues(alpha: 0.7));
    final icerik = Container(
      height: yukseklik,
      decoration: BoxDecoration(
        color: vurgulu ? cs.primary.withValues(alpha: 0.16) : null,
        border: Border(
            left: BorderSide(color: vurgulu ? cs.primary : Colors.transparent, width: 3)),
      ),
      padding: const EdgeInsets.only(right: 12),
      child: Row(children: [
        SizedBox(
          width: 14 + 8.0 * haneler,
          child: Text(no == null ? '' : '$no', textAlign: TextAlign.right, style: numaraStili),
        ),
        const SizedBox(width: 12),
        Text.rich(TextSpan(children: spanlar), maxLines: 1, softWrap: false),
      ]),
    );
    if (no == null) return icerik;
    return MouseRegion(
      cursor: SystemMouseCursors.click,
      onEnter: (_) => ustuneGelince?.call(true),
      onExit: (_) => ustuneGelince?.call(false),
      child: GestureDetector(
        behavior: HitTestBehavior.opaque,
        onTap: tiklaninca,
        child: icerik,
      ),
    );
  }
}
