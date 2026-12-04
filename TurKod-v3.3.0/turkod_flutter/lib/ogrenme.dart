// Öğrenme kipi: sol kenardaki "Öğrenme" paneli.
//
// TYD'yi adım adım öğreten görevler (arka uç: turkod_ide/ogrenme.py). Görev seçilince
// görevin dosyası editörde açılır; "Denetle" kodu arka uca gönderir, arka uç kodu ayrı
// süreçte çalıştırıp çıktısını ve yapısını görevin kurallarıyla karşılaştırır. Takılınca
// ipuçları sırayla açılır, en sonda çözüm görünür. İlerleme arka uçta saklanır.
part of 'main.dart';

class OgrenmePaneli extends StatefulWidget {
  const OgrenmePaneli({super.key});
  @override
  State<OgrenmePaneli> createState() => _OgrenmePaneliState();
}

class _OgrenmePaneliState extends State<OgrenmePaneli> {
  Map<String, dynamic>? _liste;
  Map<String, dynamic>? _gorev;
  Map<String, dynamic>? _sonuc;
  bool _denetleniyor = false;
  String? _hata;

  /// Panel kapatılıp açılınca seçili görev hatırlansın.
  static String? _sonGorev;

  BackendService get _arka => context.read<BackendService>();

  @override
  void initState() {
    super.initState();
    _yukle();
  }

  Future<void> _yukle() async {
    try {
      final l = await _arka.call('ogrenme_listesi', {});
      if (!mounted) return;
      setState(() {
        _liste = l;
        _hata = null;
      });
      if (_gorev == null && _sonGorev != null) _ac(_sonGorev!, dosyayiAc: false);
    } catch (e) {
      if (mounted) setState(() => _hata = 'Görevler yüklenemedi: $e');
    }
  }

  Future<void> _ac(String kimlik, {bool dosyayiAc = true}) async {
    try {
      final g = await _arka.call('ogrenme_gorev', {'kimlik': kimlik});
      if (!mounted) return;
      setState(() {
        _gorev = g;
        _sonuc = null;
      });
      _sonGorev = kimlik;
      if (dosyayiAc) await context.read<EditorProvider>().openFile(g['dosya'] as String);
    } catch (e) {
      if (mounted) setState(() => _hata = '$e');
    }
  }

  /// Görev dosyasının editördeki (kaydedilmemiş olabilir) içeriği.
  Future<String> _kod(String dosya) async {
    final ed = context.read<EditorProvider>();
    final aktif = ed.activeTab;
    if (aktif != null && yollarAyniMi(aktif.path, dosya)) return ed.activeContent.value;
    for (final t in ed.tabs) {
      if (yollarAyniMi(t.path, dosya)) return t.content;
    }
    try {
      return await File(dosya).readAsString();
    } catch (_) {
      return '';
    }
  }

  Future<void> _denetle() async {
    final g = _gorev;
    if (g == null || _denetleniyor) return;
    setState(() {
      _denetleniyor = true;
      _sonuc = null;
    });
    final ed = context.read<EditorProvider>();
    try {
      final kod = await _kod(g['dosya'] as String);
      // Görev dosyası kaydedilir: çocuğun yazdığı kaybolmasın.
      final i = ed.tabs.indexWhere((t) => yollarAyniMi(t.path, g['dosya'] as String));
      if (i >= 0 && ed.tabs[i].dirty) await ed.saveTab(i);
      final r = await _arka.call('ogrenme_denetle', {'kimlik': g['kimlik'], 'kod': kod});
      if (!mounted) return;
      setState(() => _sonuc = r);
      if (r['basarili'] == true) {
        await _yukle();
        if (mounted) setState(() => _gorev = {...g, 'tamam': true});
      }
    } catch (e) {
      if (mounted) {
        setState(() => _sonuc = {
              'basarili': false,
              'ileti': 'Denetlenemedi.',
              'ayrinti': ['$e'],
            });
      }
    } finally {
      if (mounted) setState(() => _denetleniyor = false);
    }
  }

  Future<void> _ipucu() async {
    final g = _gorev;
    if (g == null) return;
    final yeni = await _arka.call('ogrenme_ipucu', {'kimlik': g['kimlik']});
    if (mounted) setState(() => _gorev = yeni);
  }

  Future<void> _kitapta(int sayfa) async {
    final yol = belgeYolu(kKitapDosyasi);
    if (yol == null) return;
    PdfSekmesi.sayfaIstegi.value = (yol: yol, sayfa: sayfa);
    await context.read<EditorProvider>().openFile(yol);
  }

  void _kodiyeSor() {
    final g = _gorev;
    if (g == null) return;
    final kodi = context.read<KodiProvider>();
    kodi.ac();
    final sonuc = _sonuc;
    final ek = sonuc != null && sonuc['basarili'] != true
        ? ' TürKod şunu söyledi: ${[sonuc['ileti'], ...(sonuc['ayrinti'] as List? ?? const [])].join(' ')}'
        : '';
    Future.delayed(const Duration(milliseconds: 700), () {
      kodi.sor('Öğrenme kipinde "${g['baslik']}" görevinde takıldım. Görev: '
          '${(g['anlatim'] as String).replaceAll('\n', ' ')}$ek '
          'Lütfen cevabı söyleme, bana küçük bir ipucu ver.');
    });
  }

  Future<void> _sifirla() async {
    final evet = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: const Text('İlerleme sıfırlansın mı?'),
        content: const Text('Bitirdiğin görevlerin işaretleri ve açtığın ipuçları silinir. '
            'Yazdığın görev dosyaları silinmez.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('Vazgeç')),
          FilledButton(onPressed: () => Navigator.pop(c, true), child: const Text('Sıfırla')),
        ],
      ),
    );
    if (evet != true) return;
    final l = await _arka.call('ogrenme_sifirla', {});
    if (mounted) {
      setState(() {
        _liste = l;
        _gorev = null;
        _sonuc = null;
      });
    }
    _sonGorev = null;
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final g = _gorev;
    return Container(
      color: cs.surfaceContainer,
      child: Column(children: [
        PanelBasligi(
          ikon: Icons.school_outlined,
          baslik: 'Öğrenme',
          surukleId: 'gezgin',
          eylemler: [
            if (g != null)
              IconButton(
                tooltip: 'Görev listesi',
                iconSize: 18,
                visualDensity: VisualDensity.compact,
                icon: const Icon(Icons.list_alt),
                onPressed: () {
                  setState(() {
                    _gorev = null;
                    _sonuc = null;
                  });
                  _sonGorev = null;
                },
              ),
            PopupMenuButton<String>(
              tooltip: 'Diğer',
              iconSize: 18,
              icon: const Icon(Icons.more_vert),
              onSelected: (s) {
                if (s == 'sifirla') _sifirla();
              },
              itemBuilder: (_) => const [
                PopupMenuItem(value: 'sifirla', child: Text('İlerlemeyi sıfırla…')),
              ],
            ),
          ],
        ),
        Expanded(
          child: _hata != null
              ? Padding(
                  padding: const EdgeInsets.all(16),
                  child: Text(_hata!, style: TextStyle(color: cs.error)))
              : _liste == null
                  ? const Center(child: CircularProgressIndicator())
                  : g == null
                      ? _listeGorunumu(cs)
                      : _gorevGorunumu(cs, g),
        ),
      ]),
    );
  }

  Widget _listeGorunumu(ColorScheme cs) {
    final l = _liste!;
    final gorevler = [for (final x in l['gorevler'] as List) x as Map];
    final tamam = l['tamam'] as int;
    final toplam = l['toplam'] as int;
    final sonraki = l['sonraki'] as String?;
    final ogeler = <Widget>[
      Padding(
        padding: const EdgeInsets.fromLTRB(14, 12, 14, 4),
        child: Text(
            tamam == toplam
                ? 'Bütün görevleri bitirdin, sen bir kod kahramanısın!'
                : 'TYD\'yi küçük görevlerle öğren. Kodunu yaz, "Denetle"ye bas; '
                    'TürKod hemen söyler.',
            style: TextStyle(fontSize: 12.5, color: cs.onSurfaceVariant)),
      ),
      Padding(
        padding: const EdgeInsets.fromLTRB(14, 6, 14, 2),
        child: Row(children: [
          Expanded(
            child: ClipRRect(
              borderRadius: BorderRadius.circular(4),
              child: LinearProgressIndicator(
                  value: toplam == 0 ? 0 : tamam / toplam, minHeight: 7),
            ),
          ),
          const SizedBox(width: 10),
          Text('$tamam / $toplam', style: const TextStyle(fontSize: 12)),
        ]),
      ),
      if (sonraki != null)
        Padding(
          padding: const EdgeInsets.fromLTRB(14, 8, 14, 6),
          child: FilledButton.icon(
            icon: const Icon(Icons.play_arrow, size: 18),
            label: Text(tamam == 0 ? 'Başla' : 'Devam et'),
            onPressed: () => _ac(sonraki),
          ),
        ),
    ];
    String? unite;
    for (final x in gorevler) {
      if (x['unite'] != unite) {
        unite = x['unite'] as String;
        ogeler.add(Padding(
          padding: const EdgeInsets.fromLTRB(14, 12, 14, 2),
          child: Text(unite.toUpperCase(),
              style: TextStyle(
                  fontSize: 10.5,
                  letterSpacing: 0.6,
                  fontWeight: FontWeight.w600,
                  color: cs.onSurfaceVariant)),
        ));
      }
      final bitti = x['tamam'] == true;
      ogeler.add(ListTile(
        dense: true,
        visualDensity: VisualDensity.compact,
        leading: Icon(bitti ? Icons.check_circle : Icons.radio_button_unchecked,
            size: 19, color: bitti ? Colors.green.shade600 : cs.outline),
        title: Text(x['baslik'] as String, style: const TextStyle(fontSize: 13)),
        selected: x['kimlik'] == sonraki,
        onTap: () => _ac(x['kimlik'] as String),
      ));
    }
    return ListView(padding: const EdgeInsets.only(bottom: 12), children: ogeler);
  }

  Widget _gorevGorunumu(ColorScheme cs, Map<String, dynamic> g) {
    final ipuclari = [for (final x in g['ipuclari'] as List) x as String];
    final kalan = g['ipucu_kaldi'] as int;
    final cozum = g['cozum'] as String?;
    final sonuc = _sonuc;
    final sayfa = g['kitap_sayfa'];
    return ListView(padding: const EdgeInsets.fromLTRB(14, 10, 14, 16), children: [
      Text('Görev ${g['no']} / ${g['toplam']} · ${g['unite']}',
          style: TextStyle(fontSize: 11.5, color: cs.onSurfaceVariant)),
      const SizedBox(height: 4),
      Row(children: [
        if (g['tamam'] == true)
          Padding(
            padding: const EdgeInsets.only(right: 6),
            child: Icon(Icons.check_circle, size: 18, color: Colors.green.shade600),
          ),
        Expanded(
          child: Text(g['baslik'] as String,
              style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
        ),
      ]),
      const SizedBox(height: 8),
      MarkdownGorunum(g['anlatim'] as String, yaziBoyutu: 13),
      const SizedBox(height: 12),
      Wrap(spacing: 8, runSpacing: 8, children: [
        FilledButton.icon(
          icon: _denetleniyor
              ? const SizedBox(
                  width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.fact_check_outlined, size: 18),
          label: Text(_denetleniyor ? 'Denetleniyor…' : 'Denetle'),
          onPressed: _denetleniyor ? null : _denetle,
        ),
        OutlinedButton.icon(
          icon: const Icon(Icons.edit_note, size: 18),
          label: const Text('Dosyayı aç'),
          onPressed: () =>
              context.read<EditorProvider>().openFile(g['dosya'] as String),
        ),
      ]),
      if (sonuc != null) ...[
        const SizedBox(height: 12),
        _SonucKarti(
          sonuc: sonuc,
          sonraki: g['sonraki'] as String?,
          sonrakineGec: (k) => _ac(k),
        ),
      ],
      const SizedBox(height: 14),
      for (var i = 0; i < ipuclari.length; i++)
        Card(
          margin: const EdgeInsets.only(bottom: 6),
          color: cs.tertiaryContainer.withValues(alpha: 0.55),
          child: Padding(
            padding: const EdgeInsets.all(10),
            child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Icon(Icons.lightbulb_outline, size: 18, color: cs.tertiary),
              const SizedBox(width: 8),
              Expanded(child: MarkdownGorunum('**İpucu ${i + 1}:** ${ipuclari[i]}', yaziBoyutu: 12.5)),
            ]),
          ),
        ),
      if (cozum != null)
        Card(
          margin: const EdgeInsets.only(bottom: 6),
          child: Padding(
            padding: const EdgeInsets.all(10),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              const Text('Çözüm', style: TextStyle(fontWeight: FontWeight.w700)),
              const SizedBox(height: 4),
              const Text('Kopyalamak yerine kendin yazarsan daha iyi öğrenirsin!',
                  style: TextStyle(fontSize: 11.5)),
              const SizedBox(height: 6),
              SelectableText(cozum,
                  style: TextStyle(fontFamily: kMonoFontFamily, fontSize: 12.5)),
            ]),
          ),
        ),
      Wrap(spacing: 4, children: [
        if (cozum == null)
          TextButton.icon(
            icon: const Icon(Icons.lightbulb_outline, size: 17),
            label: Text(kalan > 0 ? 'İpucu ($kalan kaldı)' : 'Çözümü göster'),
            onPressed: _ipucu,
          ),
        TextButton.icon(
          icon: const KodiSimgesi(boyut: 17),
          label: const Text("Kodi'ye sor"),
          onPressed: _kodiyeSor,
        ),
        if (sayfa is int)
          TextButton.icon(
            icon: const Icon(Icons.menu_book_outlined, size: 17),
            label: Text('Kitapta oku (s.$sayfa)'),
            onPressed: () => _kitapta(sayfa),
          ),
      ]),
    ]);
  }
}

class _SonucKarti extends StatelessWidget {
  final Map<String, dynamic> sonuc;
  final String? sonraki;
  final void Function(String) sonrakineGec;
  const _SonucKarti({required this.sonuc, required this.sonraki, required this.sonrakineGec});

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final basarili = sonuc['basarili'] == true;
    final renk = basarili ? Colors.green.shade600 : Colors.orange.shade700;
    final ayrinti = [for (final x in sonuc['ayrinti'] as List? ?? const []) '$x'];
    final cikti = [for (final x in sonuc['cikti'] as List? ?? const []) '$x'];
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: renk.withValues(alpha: 0.10),
        border: Border.all(color: renk.withValues(alpha: 0.55)),
        borderRadius: BorderRadius.circular(10),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Icon(basarili ? Icons.celebration : Icons.info_outline, color: renk, size: 20),
          const SizedBox(width: 8),
          Expanded(
            child: Text('${sonuc['ileti']}',
                style: TextStyle(fontWeight: FontWeight.w700, color: renk)),
          ),
        ]),
        for (final a in ayrinti)
          Padding(
            padding: const EdgeInsets.only(top: 6),
            child: MarkdownGorunum('• $a', yaziBoyutu: 12.5),
          ),
        if (cikti.isNotEmpty) ...[
          const SizedBox(height: 8),
          Text('Programının çıktısı:', style: TextStyle(fontSize: 11.5, color: cs.onSurfaceVariant)),
          const SizedBox(height: 3),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: cs.surfaceContainerHighest,
              borderRadius: BorderRadius.circular(6),
            ),
            child: Text(cikti.take(12).join('\n') + (cikti.length > 12 ? '\n…' : ''),
                style: TextStyle(fontFamily: kMonoFontFamily, fontSize: 12)),
          ),
        ],
        if (basarili && sonraki != null) ...[
          const SizedBox(height: 10),
          FilledButton.icon(
            icon: const Icon(Icons.arrow_forward, size: 18),
            label: const Text('Sonraki görev'),
            onPressed: () => sonrakineGec(sonraki!),
          ),
        ],
      ]),
    );
  }
}
