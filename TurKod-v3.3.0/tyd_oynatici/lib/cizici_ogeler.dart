// Açılır liste, kaydırıcı, tarih, ilerleme, tablo, sekmeler, menü ve ileti kutusu.
// Ekrandaki yerleri ve temaları cizici.dart'ta; ayarları turkod_ide/tyd/arayuz_sozluk.py'de.
part of 'cizici.dart';

/// Satırda, genişliği verilmemişse kalan yeri dolduran öğeler.
const _dolduranlar = {'giriş', 'seçim', 'kaydırıcı', 'ilerleme', 'tarih_seç', 'tablo', 'sekmeler'};

/// Kendi durumu olan öğeler (odak, kaydırma yeri, açık sekme): yerine geldikleri öğenin
/// durumunu ancak aynı değere bağlıysa devralırlar.
const _durumlular = {'giriş', 'seçim', 'kaydırıcı', 'tarih_seç', 'tablo', 'sekmeler', 'ileti'};

typedef _KisayolIsi = ({Kisayol tus, VoidCallback is_, int katman});

// ------------------------------------------------------------------ kısayol
/// "Ctrl+N", "Ctrl+Shift+S", "F5", "Delete". macOS'ta Ctrl'ün yerini Cmd alır.
/// arayuz_sozluk.py kisayol_coz ile aynı.
class Kisayol {
  final bool ctrl, shift;
  final String tus;
  const Kisayol(this.ctrl, this.shift, this.tus);

  static final _bicim =
      RegExp(r'^(?:(ctrl|cmd)\+)?(?:(shift)\+)?([a-z0-9]|f(?:[1-9]|1[0-2])|delete)$');

  static Kisayol coz(Object? metin) {
    final m = _bicim.firstMatch(yaziya(metin)
        .replaceAll(' ', '').replaceAll('I', 'i').replaceAll('İ', 'i').toLowerCase());
    if (m == null || (m[1] == null && m[3]!.length == 1)) {
      throw TydHata('"${yaziya(metin)}" bir kısayol değil; şöyle yazılır: "Ctrl+N", '
          '"Ctrl+Shift+S" ya da "F5".');
    }
    return Kisayol(m[1] != null, m[2] != null, m[3]!.toUpperCase());
  }

  static bool get _mac => defaultTargetPlatform == TargetPlatform.macOS;

  bool uyar(KeyEvent e) {
    final k = HardwareKeyboard.instance;
    if (k.isAltPressed || k.isShiftPressed != shift) return false;
    if ((_mac ? k.isMetaPressed : k.isControlPressed) != ctrl) return false;
    if ((_mac ? k.isControlPressed : k.isMetaPressed)) return false;
    if (e.logicalKey.keyLabel.toUpperCase() == tus) return true;
    // Üst sıradaki sayılar: Shift ile ya da başka klavyede tuşun yazdığı değişir, yeri değişmez.
    final n = int.tryParse(tus);
    return n != null && e.physicalKey.usbHidUsage == 0x0007001e + (n + 9) % 10;
  }

  /// Yazı kutusunun kendi kısayolları (kopyala, yapıştır, geri al ...) kutudayken onundur.
  bool get yaziyaAit => tus == 'DELETE' || (ctrl && const {'A', 'C', 'V', 'X', 'Y', 'Z'}.contains(tus));

  @override
  String toString() => [
        if (ctrl) _mac ? 'Cmd' : 'Ctrl',
        if (shift) 'Shift',
        tus == 'DELETE' ? 'Delete' : tus,
      ].join('+');
}

// ------------------------------------------------------------------ renkler
extension _OgeRenkleri on Belirtecler {
  /// Açılan panelin (seçenekler, takvim, menü, ileti kutusu) dolu zemini.
  Color get panelZemini => koyu && !canli ? const Color(0xFF1A1A1A) : Colors.white;

  /// Panelin içi: temanın saydam camı değil, düz zemin üstünde okunan renkler.
  Belirtecler get panel => Belirtecler(
          canli: false, rahat: rahat, koyu: koyu && !canli, vurgu: vurgu, kose: kose)
      .zeminde(panelZemini);

  /// Çubuk, çizgi, işaret: zeminde seçilebilen en yakın ton.
  Color belirgin(Color c) {
    if (okunma(c) >= 3) return c;
    final h = HSLColor.fromColor(c);
    for (var fark = 0.02; fark < 1; fark += 0.02) {
      for (final a in [h.lightness + fark, h.lightness - fark]) {
        if (a < 0.02 || a > 0.98) continue;
        final x = h.withLightness(a).toColor();
        if (okunma(x) >= 3) return x;
      }
    }
    return yazi;
  }

  /// Öğenin rengi: `renk` ayarı, yoksa canlı temada yazı rengi, rahat temada vurgu.
  Color isaret(Object? renk) => tonu(renk) ?? (canli ? yazi : belirgin(vurgu));

  MenuStyle panelStili({double enAz = 0, double? enCokBoy}) => MenuStyle(
        backgroundColor: WidgetStatePropertyAll(panelZemini),
        surfaceTintColor: const WidgetStatePropertyAll(Colors.transparent),
        elevation: const WidgetStatePropertyAll(8),
        side: WidgetStatePropertyAll(BorderSide(color: panel.yazi.withValues(alpha: 0.5))),
        shape: WidgetStatePropertyAll(
            RoundedRectangleBorder(borderRadius: BorderRadius.circular(math.min(kose, 12)))),
        minimumSize: WidgetStatePropertyAll(Size(enAz, 0)),
        maximumSize: WidgetStatePropertyAll(Size(double.infinity, enCokBoy ?? double.infinity)),
      );

  /// Panelin içindeki satır düğmesi: üstüne gelince ve odaktayken zemini koyulaşır, odakta çizgisi olur.
  ButtonStyle satirStili({bool secili = false}) {
    final p = panel;
    return ButtonStyle(
      foregroundColor: WidgetStateProperty.resolveWith((s) =>
          s.contains(WidgetState.disabled) ? p.yazi.withValues(alpha: 0.45) : p.yazi),
      iconColor: WidgetStatePropertyAll(p.yazi),
      overlayColor: WidgetStatePropertyAll(p.yazi.withValues(alpha: 0.12)),
      side: WidgetStateProperty.resolveWith((s) => s.contains(WidgetState.focused)
          ? BorderSide(color: p.yazi, width: 2)
          : BorderSide.none),
      textStyle: WidgetStatePropertyAll(
          TextStyle(fontSize: yaziBoyu, fontWeight: secili ? FontWeight.bold : null)),
      minimumSize: WidgetStatePropertyAll(Size(64, dokunma)),
    );
  }
}

// ------------------------------------------------------------------ pencereyle bağ
extension _YeniOgeler on _TydPencereState {
  /// Bağlı değeri değiştirir, sonra `değişince` / `tıklanınca` bloğunu çalıştırır.
  void _degistir(SanalOge s, Object? yeni, String olay) {
    s.bag?.call(yeni);
    _olay(s.olaylar[olay] ?? () {});
  }

  InputDecoration _kutuSusu(Map<String, Object?> a, Belirtecler b, Belirtecler bk, Widget simge) {
    final cerceve = OutlineInputBorder(
      borderRadius: BorderRadius.circular(_sayi(a, 'köşe') ?? b.kose * 0.7),
      borderSide: b.canli
          ? BorderSide(color: b.yazi.withValues(alpha: 0.35))
          : BorderSide(color: b.yazi, width: 2),
    );
    return InputDecoration(
      hintText: a['ipucu'] == null ? 'Seç' : yaziya(a['ipucu']),
      labelText: a['etiket'] == null ? null : yaziya(a['etiket']),
      hintStyle: TextStyle(color: bk.silik(0.6)),
      labelStyle: TextStyle(color: bk.silik(0.8)),
      floatingLabelStyle: TextStyle(color: b.silik(0.8)),
      filled: true,
      fillColor: renkCoz(a['arka']) ?? b.girisZemini,
      border: cerceve,
      enabledBorder: cerceve,
      focusedBorder: cerceve.copyWith(
          borderSide: BorderSide(color: b.canli ? b.yazi : b.vurgu, width: 2)),
      contentPadding: EdgeInsets.symmetric(horizontal: 16, vertical: b.rahat ? 18 : 14),
      suffixIcon: simge,
    );
  }

  Widget _enCok520(Widget w, Map<String, Object?> a, bool satirda) =>
      a['genişlik'] == null && !satirda
          ? ConstrainedBox(constraints: const BoxConstraints(maxWidth: 520), child: w)
          : w;

  Widget _secim(SanalOge s, Belirtecler b, bool satirda, bool etkin) {
    final a = s.ayarlar;
    final liste = a['seçenekler'];
    if (liste is! List) {
      throw TydHata('seçenekler bir liste ister; burada ${turAdi(liste)} var.', s.satir);
    }
    final uzak = s.uzakEkran != null;            // Python'dan her şey yazı olarak gelir
    final secili = liste.indexWhere(
        (x) => uzak ? yaziya(x) == yaziya(s.deger) : esit(x, s.deger));
    final bk = b.zeminde(renkCoz(a['arka']) ?? b.girisZemini);
    return _enCok520(
        _AcilirKutu(
          b: b,
          etkin: etkin,
          metin: s.deger == null ? '' : yaziya(s.deger),
          ad: yaziya(a['etiket'] ?? a['ipucu'] ?? 'Seç'),
          sus: _kutuSusu(a, b, bk, Icon(Icons.arrow_drop_down, color: bk.yazi)),
          stil: _yaziStili(a, bk),
          icerik: (kapat) => liste.isEmpty
              ? [MenuItemButton(style: b.satirStili(), child: const Text('Seçenek yok'))]
              : [
                  for (final (i, x) in liste.indexed)
                    _SecenekSatiri(
                      key: ValueKey(i),
                      b: b,
                      secili: i == secili,
                      ilk: i == math.max(0, secili),
                      metin: yaziya(x),
                      sec: () {
                        kapat();
                        _degistir(s, x, 'değişince');
                      },
                    ),
                ],
        ),
        a,
        satirda);
  }

  Widget _tarihSec(SanalOge s, Belirtecler b, bool satirda, bool etkin) {
    final a = s.ayarlar;
    final metin = s.deger == null ? '' : yaziya(s.deger);
    final bk = b.zeminde(renkCoz(a['arka']) ?? b.girisZemini);
    return _enCok520(
        _AcilirKutu(
          b: b,
          etkin: etkin,
          metin: metin,
          ad: yaziya(a['etiket'] ?? a['ipucu'] ?? 'Tarih seç'),
          sus: _kutuSusu(a, b, bk, Icon(Icons.calendar_month, color: bk.yazi)),
          stil: _yaziStili(a, bk),
          icerik: (kapat) => [
            _Takvim(
              b: b,
              secili: tarihCoz(metin),
              sec: (gun) {
                kapat();
                _degistir(s, _yeniTarih(s, metin, gun), 'değişince');
              },
            ),
          ],
        ),
        a,
        satirda);
  }

  /// Değer yazıysa yazı, kullan tarih'in günüyse yine öyle bir gün olur (saati değişmez).
  Object? _yeniTarih(SanalOge s, String metin, DateTime gun) {
    final d = s.deger;
    if (d is! TydSirali || d.turAdi != 'zaman') return tarihYaz(metin, gun);
    final eski = DateTime.utc(d.uye('yıl') as int, d.uye('ay') as int, d.uye('gün') as int);
    return (d.uye('ekle') as TydYerlesik).f([gun.difference(eski).inDays]);
  }

  double _sayiDegeri(SanalOge s) {
    final d = s.deger;
    if (d == null || !tydSayiMi(d)) {
      throw TydHata('${s.ad} bir sayı ister; burada ${turAdi(d)} var.', s.satir);
    }
    return tydCizimSayisi(d).toDouble();
  }

  Widget _kaydiriciOgesi(SanalOge s, Belirtecler b, bool satirda, bool etkin) {
    final a = s.ayarlar;
    _sayiDegeri(s);
    final enAz = _sayiAyari(a, 'en_az') ?? 0, enCok = _sayiAyari(a, 'en_çok') ?? 100;
    final adim = _sayiAyari(a, 'adım') ?? (enCok - enAz <= 1 ? (enCok - enAz) / 100 : 1);
    if (enAz >= enCok) {
      throw TydHata('Kaydırıcıda en_az, en_çok değerinden küçük olmalı; burada en_az '
          '${yaziya(enAz)}, en_çok ${yaziya(enCok)}.', s.satir);
    }
    if (adim <= 0) throw TydHata('Kaydırıcının adımı 0\'dan büyük olmalı.', s.satir);
    return _enCok520(
        _Kaydirici(
          oge: s,
          b: b,
          enAz: enAz,
          enCok: enCok,
          adim: adim,
          stil: _yaziStili(a, b, varsayilanRenk: b.yazi),
          degisti: etkin ? (v) => _degistir(s, v, 'değişince') : null,
        ),
        a,
        satirda);
  }

  Widget _ilerleme(SanalOge s, Belirtecler b, bool satirda) {
    final a = s.ayarlar;
    final d = _sayiDegeri(s);
    final oran = d.isNaN ? 0.0 : d.clamp(0.0, 100.0);
    final yuzde = '%${oran.round()}';
    final etiket = a['etiket'] == null ? '' : yaziya(a['etiket']);
    final stil = _yaziStili(a, b, varsayilanRenk: b.yazi);
    return _enCok520(
        Semantics(
          container: true,
          label: etiket.isEmpty ? 'İlerleme' : etiket,
          value: yuzde,
          child: ExcludeSemantics(
            child: Column(mainAxisSize: MainAxisSize.min, spacing: 6, children: [
              _EtiketSatiri(etiket: etiket, deger: yuzde, stil: stil),
              LinearProgressIndicator(
                value: oran / 100,
                minHeight: b.rahat ? 18 : 12,
                borderRadius: BorderRadius.circular(9),
                color: b.isaret(a['renk']),
                backgroundColor: b.yazi.withValues(alpha: 0.22),
              ),
            ]),
          ),
        ),
        a,
        satirda);
  }

  Widget _tablo(SanalOge s, Belirtecler b, bool etkin) {
    final a = s.ayarlar;
    final TabloVerisi veri;
    try {
      veri = tabloVerisi(s.deger, a['başlıklar']);
    } on TydHata catch (h) {
      throw h.satir == 0 ? TydHata(h.mesaj, s.satir) : h;
    }
    final secilir = s.bag != null || s.olaylar['tıklanınca'] != null;
    final secilen = a['seçilen'];
    return _Tablo(
      veri: veri,
      b: b,
      stil: _yaziStili(a, b.zeminde(b.kutuZemini)),
      secilen: secilen is num ? secilen.toInt() : 0,
      dolu: a['yükseklik'] != null,
      bos: a['ipucu'] == null ? 'Tabloda henüz bir şey yok.' : yaziya(a['ipucu']),
      sec: secilir && etkin ? (sira) => _degistir(s, sira, 'tıklanınca') : null,
    );
  }

  Widget _sekmeler(SanalOge s, int anahtar, Belirtecler b, bool etkin) {
    final a = s.ayarlar;
    final hepsi = [for (final c in s.cocuklar) if (c.ayarlar['görünür'] != false) c];
    if (hepsi.isEmpty) return const SizedBox.shrink();
    final secilen = a['seçilen'];
    var acik = secilen is num
        ? secilen.toInt() - 1
        : hepsi.indexWhere((c) => c.yol == _acikSekmeler[anahtar]);
    acik = acik.clamp(0, hepsi.length - 1);
    final sekme = hepsi[acik], sa = sekme.ayarlar;
    Widget ic = Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: _capraz(sa['hizala'] ?? 'sol'),
      spacing: _sayi(sa, 'boşluk') ?? 12,
      children: _ogeler(sekme.cocuklar, anahtar, b, false, etkin && sa['etkin'] != false),
    );
    ic = Padding(padding: const EdgeInsets.fromLTRB(4, 14, 4, 4), child: ic);
    final dolu = a['yükseklik'] != null;
    if (dolu || sa['kaydır'] == true) {
      ic = SingleChildScrollView(key: ValueKey(sekme.yol), primary: false, child: ic);
    }
    return _EnGenis(
      child: Column(
        mainAxisSize: dolu ? MainAxisSize.max : MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _SekmeSeridi(
            b: b,
            adlar: [for (final c in hepsi) yaziya(c.deger)],
            acilir: [for (final c in hepsi) etkin && c.ayarlar['etkin'] != false],
            acik: acik,
            sec: (i) {
              _acikSekmeler[anahtar] = hepsi[i].yol;
              _degistir(s, i + 1, 'değişince');
            },
          ),
          if (dolu) Expanded(child: ic) else ic,
        ],
      ),
    );
  }

  /// Kısayolu, öğe ekrandayken çalışacak iş olarak yazar; görünen yazısını verir.
  String? _kisayolKur(SanalOge s, VoidCallback? is_) {
    if (s.ayarlar['kısayol'] == null) return null;
    final Kisayol k;
    try {
      k = Kisayol.coz(s.ayarlar['kısayol']);
    } on TydHata catch (h) {
      throw TydHata(h.mesaj, s.satir);
    }
    if (is_ != null) _kisayollar.add((tus: k, is_: is_, katman: _katman));
    return '$k';
  }

  Widget _menuCubugu(List<SanalOge> menuler, Belirtecler b) {
    final stil = b.satirStili();
    return _MenuCubugu(b: b, menuler: [
      for (final m in menuler)
        (
          kimlik: m.yol,
          ad: yaziya(m.deger),
          secenekler: [
            if (m.ayarlar['etkin'] != false)
              for (final s in m.cocuklar)
                if (s.ayarlar['görünür'] != false) _menuSecenegi(s, b, stil),
          ],
        ),
    ]);
  }

  Widget _menuSecenegi(SanalOge s, Belirtecler b, ButtonStyle stil) {
    final g = s.olaylar['tıklanınca'];
    final is_ = s.ayarlar['etkin'] == false ? null : () => _olay(g ?? () {});
    final kisayol = _kisayolKur(s, is_);
    return MenuItemButton(
      key: ValueKey(s.yol),
      style: stil,
      onPressed: is_,
      trailingIcon: kisayol == null
          ? null
          : Padding(
              padding: const EdgeInsets.only(left: 24),
              child: Text(kisayol,
                  style: TextStyle(color: b.panel.silik(0.7), fontSize: b.yaziBoyu - 2)),
            ),
      child: Text(yaziya(s.deger)),
    );
  }

  Widget _iletiKutusu(SanalOge s, int anahtar, Belirtecler b) {
    final a = s.ayarlar;
    _katman = ++_sonKatman;
    final p = b.panel;
    return _Ileti(
      b: b,
      baslik: a['başlık'] == null ? null : yaziya(a['başlık']),
      genislik: _sayi(a, 'genişlik') ?? 440,
      odakAl: !widget.panelde || _kok.hasFocus,
      kapat: () => _degistir(s, false, ''),
      child: DefaultTextStyle.merge(
        style: TextStyle(color: p.yazi),
        child: _EnGenis(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: _capraz(a['hizala'] ?? 'sol'),
            spacing: _sayi(a, 'boşluk') ?? 14,
            children: _ogeler(s.cocuklar, anahtar, p, false, true),
          ),
        ),
      ),
    );
  }

  /// Pencerenin üstündeki menü çubuğu ve açık ileti kutuları gövdeye eklenir.
  Widget _katmanlar(Widget govde, List<SanalOge> menuler, Belirtecler b) {
    final cubuk = menuler.isEmpty ? null : _menuCubugu(menuler, b);
    final kutular = <Widget>[];
    // Kutunun içinde başka bir kutu da olabilir: içeridekiler sonraki turda çizilir.
    for (var tur = 1; _iletiler.isNotEmpty; tur++) {
      final buTur = _iletiler;
      _iletiler = [];
      kutular.addAll(_ogeler(buTur, -tur, b, false, true));
    }
    return Stack(children: [
      Positioned.fill(
        child: ExcludeFocus(
          excluding: kutular.isNotEmpty,
          child: ExcludeSemantics(
            excluding: kutular.isNotEmpty,
            child: Column(children: [?cubuk, Expanded(child: SizedBox.expand(child: govde))]),
          ),
        ),
      ),
      for (final (i, k) in kutular.indexed)
        Positioned.fill(
          key: k.key,
          child: ExcludeFocus(excluding: i < kutular.length - 1, child: k),
        ),
    ]);
  }

  /// Basılan tuş ekrandaki bir kısayolsa işini yapar. Açık ileti kutusu varken yalnızca onun
  /// içindekiler çalışır.
  bool _kisayolCalistir(KeyEvent e) {
    if (e is! KeyDownEvent || _kisayollar.isEmpty) return false;
    final yazida = FocusManager.instance.primaryFocus?.context
            ?.findAncestorStateOfType<EditableTextState>() != null;
    for (final k in _kisayollar) {
      if (k.katman != _sonKatman || !k.tus.uyar(e) || (yazida && k.tus.yaziyaAit)) continue;
      k.is_();
      return true;
    }
    return false;
  }
}

// ------------------------------------------------------------------ tarih
const _ayAdlari = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos',
  'Eylül', 'Ekim', 'Kasım', 'Aralık'];
const _gunAdlari = ['Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi', 'Pazar'];
const _gunKisalari = ['Pt', 'Sa', 'Ça', 'Pe', 'Cu', 'Ct', 'Pz'];

final _gunAyYil = RegExp(r'(\d{1,2})([./])(\d{1,2})[./](\d{4})');
final _yilAyGun = RegExp(r'(\d{4})-(\d{1,2})-(\d{1,2})');

/// Yazıdaki gün ("26.12.2026", "26/12/2026", "2026-12-26"); yoksa ya da öyle bir gün yoksa null.
DateTime? tarihCoz(String metin) {
  final m = _gunAyYil.firstMatch(metin), n = _yilAyGun.firstMatch(metin);
  if (m == null && n == null) return null;
  final (y, a, g) = m != null
      ? (int.parse(m[4]!), int.parse(m[3]!), int.parse(m[1]!))
      : (int.parse(n![1]!), int.parse(n[2]!), int.parse(n[3]!));
  final t = DateTime.utc(y, a, g);
  return t.year == y && t.month == a && t.day == g ? t : null;
}

/// Seçilen gün, eski yazının biçiminde ("2026-01-05" ise yine öyle); boşsa "26.12.2026".
String tarihYaz(String eski, DateTime gun) {
  String iki(int n) => n.toString().padLeft(2, '0');
  final y = gun.year.toString().padLeft(4, '0');
  final m = _gunAyYil.firstMatch(eski);
  if (m != null) {
    return eski.replaceRange(m.start, m.end, '${iki(gun.day)}${m[2]}${iki(gun.month)}${m[2]}$y');
  }
  final n = _yilAyGun.firstMatch(eski);
  if (n != null) return eski.replaceRange(n.start, n.end, '$y-${iki(gun.month)}-${iki(gun.day)}');
  return '${iki(gun.day)}.${iki(gun.month)}.$y';
}

/// Takvim: oklarla gün gün, PageUp / PageDown ile ay ay (Shift ile yıl yıl) gezilir, Enter seçer.
class _Takvim extends StatefulWidget {
  final Belirtecler b;
  final DateTime? secili;
  final void Function(DateTime) sec;
  const _Takvim({required this.b, required this.secili, required this.sec});
  @override
  State<_Takvim> createState() => _TakvimState();
}

class _TakvimState extends State<_Takvim> {
  static DateTime get _bugun {
    final n = DateTime.now();
    return DateTime.utc(n.year, n.month, n.day);
  }

  late DateTime _gun = widget.secili ?? _bugun;
  final _odak = FocusNode();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) _odak.requestFocus();
    });
  }

  @override
  void dispose() {
    _odak.dispose();
    super.dispose();
  }

  void _git(DateTime g) {
    if (g.year < 1 || g.year > 9999) return;
    setState(() => _gun = g);
  }

  /// Aynı gün, başka ay (31 Ocak → 28 Şubat).
  void _ay(int fark) {
    final son = DateTime.utc(_gun.year, _gun.month + fark + 1, 0);
    _git(DateTime.utc(son.year, son.month, math.min(_gun.day, son.day)));
  }

  KeyEventResult _tus(FocusNode n, KeyEvent e) {
    if (e is KeyUpEvent || !n.hasPrimaryFocus) return KeyEventResult.ignored;
    final yil = HardwareKeyboard.instance.isShiftPressed;
    final gun = <LogicalKeyboardKey, int>{
      LogicalKeyboardKey.arrowLeft: -1, LogicalKeyboardKey.arrowRight: 1,
      LogicalKeyboardKey.arrowUp: -7, LogicalKeyboardKey.arrowDown: 7,
    }[e.logicalKey];
    if (gun != null) {
      _git(_gun.add(Duration(days: gun)));
    } else if (e.logicalKey == LogicalKeyboardKey.pageUp) {
      _ay(yil ? -12 : -1);
    } else if (e.logicalKey == LogicalKeyboardKey.pageDown) {
      _ay(yil ? 12 : 1);
    } else if (e is KeyDownEvent &&
        (e.logicalKey == LogicalKeyboardKey.enter ||
            e.logicalKey == LogicalKeyboardKey.numpadEnter ||
            e.logicalKey == LogicalKeyboardKey.space)) {
      widget.sec(_gun);
    } else {
      return KeyEventResult.ignored;
    }
    return KeyEventResult.handled;
  }

  @override
  Widget build(BuildContext context) {
    final b = widget.b, p = b.panel;
    final yazi = TextStyle(color: p.yazi, fontSize: b.rahat ? 18 : 15);
    final ilk = DateTime.utc(_gun.year, _gun.month);
    final bas = ilk.subtract(Duration(days: ilk.weekday - 1));
    final kare = b.rahat ? 44.0 : 38.0;
    Widget ok(IconData simge, String ad, int fark) => IconButton(
        icon: Icon(simge, color: p.yazi), tooltip: ad, onPressed: () => _ay(fark));

    Widget gun(DateTime g) {
      final secili = g == widget.secili, buAy = g.month == _gun.month;
      final dolgu = secili ? p.belirgin(b.vurgu) : Colors.transparent;
      return Semantics(
        button: true,
        selected: secili,
        label: '${g.day} ${_ayAdlari[g.month - 1]} ${g.year} ${_gunAdlari[g.weekday - 1]}',
        onTap: () => widget.sec(g),
        excludeSemantics: true,
        child: InkWell(
          canRequestFocus: false,
          borderRadius: BorderRadius.circular(8),
          onTap: () => widget.sec(g),
          child: Container(
            width: kare,
            height: kare,
            alignment: Alignment.center,
            decoration: BoxDecoration(
              color: dolgu,
              borderRadius: BorderRadius.circular(8),
              border: g == _gun
                  ? Border.all(color: p.yazi, width: 2)
                  : g == _bugun
                      ? Border.all(color: p.yazi.withValues(alpha: 0.4))
                      : null,
            ),
            child: Text('${g.day}',
                style: yazi.copyWith(
                    color: secili ? p.okunan(dolgu, Colors.white) : (buAy ? p.yazi : p.silik(0.55)),
                    fontWeight: secili ? FontWeight.bold : null)),
          ),
        ),
      );
    }

    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 8),
      child: SizedBox(
        width: kare * 7,
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          Row(children: [
            ok(Icons.keyboard_double_arrow_left, 'Önceki yıl', -12),
            ok(Icons.chevron_left, 'Önceki ay', -1),
            Expanded(
              child: Semantics(
                liveRegion: true,
                child: Text('${_ayAdlari[_gun.month - 1]} ${_gun.year}',
                    textAlign: TextAlign.center,
                    style: yazi.copyWith(fontWeight: FontWeight.bold)),
              ),
            ),
            ok(Icons.chevron_right, 'Sonraki ay', 1),
            ok(Icons.keyboard_double_arrow_right, 'Sonraki yıl', 12),
          ]),
          ExcludeSemantics(
            child: Row(children: [
              for (final g in _gunKisalari)
                SizedBox(
                    width: kare,
                    child: Text(g,
                        textAlign: TextAlign.center, style: yazi.copyWith(color: p.silik(0.75)))),
            ]),
          ),
          Focus(
            focusNode: _odak,
            onKeyEvent: _tus,
            child: Column(children: [
              for (var h = 0; h < 6; h++)
                Row(children: [
                  for (var i = 0; i < 7; i++) gun(bas.add(Duration(days: h * 7 + i))),
                ]),
            ]),
          ),
          TextButton(
              onPressed: () => widget.sec(_bugun),
              style: b.satirStili(),
              child: const Text('Bugün')),
        ]),
      ),
    );
  }
}

// ------------------------------------------------------------------ menü çubuğu
/// Açılan panelin satırları: panel pencereden geniş olmaz, uzun yazılar alta iner.
Widget _panelSatirlari(BuildContext context, List<Widget> satirlar) => ConstrainedBox(
      constraints:
          BoxConstraints(maxWidth: math.max(120, MediaQuery.sizeOf(context).width - 32)),
      child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: satirlar),
    );

typedef _Menu = ({String kimlik, String ad, List<Widget> secenekler});

/// Flutter'ın menü çubuğuna Tab ile gelinmez. Burada çubuk tek duraktır: sağ ve sol ok menüler
/// arasında gezer; Enter, boşluk ve aşağı ok menüyü açıp ilk seçeneğe geçer. Kapanınca odak çubuğa döner.
class _MenuCubugu extends StatefulWidget {
  final Belirtecler b;
  final List<_Menu> menuler;
  const _MenuCubugu({required this.b, required this.menuler});
  @override
  State<_MenuCubugu> createState() => _MenuCubuguState();
}

class _MenuCubuguState extends State<_MenuCubugu> {
  late final _odak = FocusNode()..addListener(() => setState(() {}));
  final _parcalar = <String, ({MenuController denet, FocusNode grup})>{};
  int _gezilen = 0;
  bool _klavyeyle = false;

  ({MenuController denet, FocusNode grup}) _parca(_Menu m) => _parcalar.putIfAbsent(
      m.kimlik,
      () => (denet: MenuController(), grup: FocusNode(canRequestFocus: false, skipTraversal: true)));

  int get _yer => math.min(_gezilen, widget.menuler.length - 1);

  @override
  void dispose() {
    _odak.dispose();
    for (final p in _parcalar.values) {
      p.grup.dispose();
    }
    super.dispose();
  }

  void _git(int yon) {
    for (var i = _yer + yon; i >= 0 && i < widget.menuler.length; i += yon) {
      if (widget.menuler[i].secenekler.isEmpty) continue;
      setState(() => _gezilen = i);
      return;
    }
  }

  void _ac() {
    final m = widget.menuler[_yer];
    if (m.secenekler.isEmpty) return;
    final p = _parca(m);
    _klavyeyle = true;
    p.denet.open();
    // Açılırken odağı önce menünün adı alır; ilk seçeneğe ondan sonra geçilir.
    WidgetsBinding.instance.addPostFrameCallback((_) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted && p.denet.isOpen) p.grup.traversalDescendants.firstOrNull?.requestFocus();
      });
      WidgetsBinding.instance.scheduleFrame();
    });
  }

  void _kapandi() {
    if (!_klavyeyle) return;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      // Sağ ve sol okla yandaki menü açılmış ya da odağı bir ileti kutusu almış olabilir.
      if (!mounted || _parcalar.values.any((p) => p.denet.isOpen)) return;
      _klavyeyle = false;
      if (FocusManager.instance.primaryFocus is FocusScopeNode?) _odak.requestFocus();
    });
  }

  KeyEventResult _tus(FocusNode n, KeyEvent e) {
    if (e is KeyUpEvent || !n.hasPrimaryFocus) return KeyEventResult.ignored;
    final k = e.logicalKey;
    if (k == LogicalKeyboardKey.arrowRight) {
      _git(1);
    } else if (k == LogicalKeyboardKey.arrowLeft) {
      _git(-1);
    } else if (e is KeyDownEvent &&
        (k == LogicalKeyboardKey.enter || k == LogicalKeyboardKey.numpadEnter ||
            k == LogicalKeyboardKey.space || k == LogicalKeyboardKey.arrowDown)) {
      _ac();
    } else {
      return KeyEventResult.ignored;
    }
    return KeyEventResult.handled;
  }

  @override
  Widget build(BuildContext context) {
    final b = widget.b, stil = b.satirStili();
    final odakta = _odak.hasPrimaryFocus;
    return Semantics(
      container: true,
      explicitChildNodes: true,
      label: 'Menü çubuğu',
      value: odakta ? widget.menuler[_yer].ad : null,
      child: Focus(
        focusNode: _odak,
        canRequestFocus: widget.menuler.any((m) => m.secenekler.isNotEmpty),
        onKeyEvent: _tus,
        child: Row(children: [
          Expanded(
            child: MenuBar(
              style: b.panelStili().copyWith(
                    shape: const WidgetStatePropertyAll(RoundedRectangleBorder()),
                    elevation: const WidgetStatePropertyAll(1),
                    side: const WidgetStatePropertyAll(BorderSide.none),
                    padding: const WidgetStatePropertyAll(EdgeInsets.symmetric(horizontal: 4)),
                  ),
              children: [
                for (final (i, m) in widget.menuler.indexed)
                  SubmenuButton(
                    key: ValueKey(m.kimlik),
                    controller: _parca(m).denet,
                    onOpen: () => _gezilen = i,
                    onClose: _kapandi,
                    style: odakta && i == _yer
                        ? stil.copyWith(
                            side: WidgetStatePropertyAll(BorderSide(color: b.panel.yazi, width: 2)))
                        : stil,
                    menuStyle: b.panelStili(enAz: 180),
                    menuChildren: [
                      if (m.secenekler.isNotEmpty)
                        Focus(
                          focusNode: _parca(m).grup,
                          child: _panelSatirlari(context, m.secenekler),
                        ),
                    ],
                    child: Text(m.ad),
                  ),
              ],
            ),
          ),
        ]),
      ),
    );
  }
}

// ------------------------------------------------------------------ açılan kutu
/// Basınca altında panel açılan kutu (seçim, tarih_seç). Enter, boşluk ve aşağı ok açar; Esc kapatır.
class _AcilirKutu extends StatefulWidget {
  final Belirtecler b;
  final bool etkin;
  final String metin, ad;
  final InputDecoration sus;
  final TextStyle stil;
  final List<Widget> Function(VoidCallback kapat) icerik;
  const _AcilirKutu({required this.b, required this.etkin, required this.metin, required this.ad,
      required this.sus, required this.stil, required this.icerik});
  @override
  State<_AcilirKutu> createState() => _AcilirKutuState();
}

class _AcilirKutuState extends State<_AcilirKutu> {
  final _menu = MenuController();
  late final _odak = FocusNode()..addListener(() => setState(() {}));
  bool _acik = false;
  double _en = 0;

  @override
  void didUpdateWidget(_AcilirKutu eski) {
    super.didUpdateWidget(eski);
    if (_acik && !widget.etkin) {
      WidgetsBinding.instance.addPostFrameCallback((_) => _menu.close());
    }
  }

  @override
  void dispose() {
    _odak.dispose();
    super.dispose();
  }

  void _ac() {
    if (!widget.etkin) return;
    if (_menu.isOpen) {
      _menu.close();
      return;
    }
    setState(() {
      _en = context.size?.width ?? 0;
      _acik = true;
    });
    _menu.open();
  }

  void _kapat() {
    _menu.close();
    _odak.requestFocus();
  }

  KeyEventResult _tus(FocusNode n, KeyEvent e) {
    if (!n.hasPrimaryFocus || e is! KeyDownEvent) return KeyEventResult.ignored;
    if (e.logicalKey == LogicalKeyboardKey.escape && _menu.isOpen) {
      _menu.close();
      return KeyEventResult.handled;
    }
    if (e.logicalKey != LogicalKeyboardKey.enter && e.logicalKey != LogicalKeyboardKey.numpadEnter &&
        e.logicalKey != LogicalKeyboardKey.space && e.logicalKey != LogicalKeyboardKey.arrowDown) {
      return KeyEventResult.ignored;
    }
    _ac();
    return KeyEventResult.handled;
  }

  @override
  Widget build(BuildContext context) {
    final b = widget.b;
    return MenuAnchor(
      controller: _menu,
      childFocusNode: _odak,
      style: b.panelStili(enAz: _en, enCokBoy: 420),
      alignmentOffset: const Offset(0, 4),
      onClose: () {
        if (mounted) setState(() => _acik = false);
      },
      menuChildren: _acik
          ? [
              CallbackShortcuts(
                bindings: {const SingleActivator(LogicalKeyboardKey.escape): _kapat},
                child: _panelSatirlari(context, widget.icerik(_kapat)),
              ),
            ]
          : const [],
      builder: (context, _, _) => Semantics(
        container: true,
        button: true,
        enabled: widget.etkin,
        expanded: _acik,
        label: widget.ad,
        value: widget.metin,
        onTap: widget.etkin ? _ac : null,
        child: ExcludeSemantics(
          child: Focus(
            focusNode: _odak,
            canRequestFocus: widget.etkin,
            onKeyEvent: _tus,
            child: CustomPaint(
              foregroundPainter:
                  _odak.hasPrimaryFocus ? _Halka(b.yazi, math.min(b.kose * 0.7, 20)) : null,
              child: MouseRegion(
                cursor: widget.etkin ? SystemMouseCursors.click : MouseCursor.defer,
                child: GestureDetector(
                  behavior: HitTestBehavior.opaque,
                  onTap: widget.etkin
                      ? () {
                          _odak.requestFocus();
                          _ac();
                        }
                      : null,
                  child: Opacity(
                    opacity: widget.etkin ? 1 : 0.5,
                    child: InputDecorator(
                      decoration: widget.sus,
                      isFocused: _odak.hasFocus,
                      isEmpty: widget.metin.isEmpty,
                      child: Text(widget.metin,
                          style: widget.stil, maxLines: 1, overflow: TextOverflow.ellipsis),
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Açılır listenin bir satırı. Liste açılınca seçili olan (yoksa ilki) odaktadır ve görünür.
class _SecenekSatiri extends StatefulWidget {
  final Belirtecler b;
  final bool secili, ilk;
  final String metin;
  final VoidCallback sec;
  const _SecenekSatiri({super.key, required this.b, required this.secili, required this.ilk,
      required this.metin, required this.sec});
  @override
  State<_SecenekSatiri> createState() => _SecenekSatiriState();
}

class _SecenekSatiriState extends State<_SecenekSatiri> {
  final _odak = FocusNode();

  @override
  void initState() {
    super.initState();
    if (!widget.ilk) return;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      _odak.requestFocus();
      Scrollable.ensureVisible(context, alignment: 0.5);
    });
  }

  @override
  void dispose() {
    _odak.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Semantics(
        selected: widget.secili,
        child: MenuItemButton(
          focusNode: _odak,
          style: widget.b.satirStili(secili: widget.secili),
          closeOnActivate: false,
          onPressed: widget.sec,
          leadingIcon: widget.secili
              ? const Icon(Icons.check, size: 20)
              : const SizedBox(width: 20),
          child: Text(widget.metin),
        ),
      );
}

// ------------------------------------------------------------------ kaydırıcı ve ilerleme
/// Üstte solda adı, sağda değeri. Sığmayan ad alt satıra iner.
class _EtiketSatiri extends StatelessWidget {
  final String etiket, deger;
  final TextStyle stil;
  const _EtiketSatiri({required this.etiket, required this.deger, required this.stil});
  @override
  Widget build(BuildContext context) => Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        spacing: 12,
        children: [
          Flexible(child: Text(etiket, style: stil)),
          Text(deger, style: stil.copyWith(fontWeight: FontWeight.bold)),
        ],
      );
}

/// Adımların izi çizilmez. noTickMark olmaz: onda Flutter her adım için ayrı ayrı çizim yapar,
/// en_çok 1000000 olan kaydırıcı takılırdı.
class _IzsizAdim extends SliderTickMarkShape {
  const _IzsizAdim();
  @override
  Size getPreferredSize({required SliderThemeData sliderTheme, required bool isEnabled}) =>
      const Size.square(8);
  @override
  void paint(PaintingContext context, Offset center,
      {required RenderBox parentBox,
      required SliderThemeData sliderTheme,
      required Animation<double> enableAnimation,
      required Offset thumbCenter,
      required bool isEnabled,
      required TextDirection textDirection}) {}
}

class _Kaydirici extends StatefulWidget {
  final SanalOge oge;
  final Belirtecler b;
  final num enAz, enCok, adim;
  final TextStyle stil;
  final void Function(num)? degisti;
  const _Kaydirici({required this.oge, required this.b, required this.enAz, required this.enCok,
      required this.adim, required this.stil, required this.degisti});
  @override
  State<_Kaydirici> createState() => _KaydiriciState();
}

class _KaydiriciState extends State<_Kaydirici> {
  /// Program Python'daysa değer gecikmeli döner: gönderilen değer geri gelene kadar o gösterilir,
  /// yoksa sürüklerken düğme ileri geri zıplar.
  num? _gonderilen;

  num get _deger {
    final s = widget.oge, g = _gonderilen;
    if (g != null && s.uzakEkran != null && s.yazilan != yaziya(g)) return g;
    return tydCizimSayisi(s.deger!);
  }

  int get _adimSayisi => ((widget.enCok - widget.enAz) / widget.adim - 1e-9).ceil();

  /// Kaçıncı adımdaki değer: 0.1 adımla 0.30000000000000004 değil 0.3 olur.
  num _adimdaki(int i) {
    if (i >= _adimSayisi) return widget.enCok;
    final v = widget.enAz + i * widget.adim;
    if (v is int) return v;
    return num.parse(v.toStringAsFixed(math.max(_basamak(widget.enAz), _basamak(widget.adim))));
  }

  static int _basamak(num x) {
    final m = x.toString();
    return m.contains('e') || !m.contains('.') ? (m.contains('e') ? 10 : 0) : m.length - m.indexOf('.') - 1;
  }

  @override
  Widget build(BuildContext context) {
    final b = widget.b, a = widget.oge.ayarlar;
    final etiket = a['etiket'] == null ? '' : yaziya(a['etiket']);
    final n = _adimSayisi;
    final yer = ((_deger - widget.enAz) / widget.adim).toDouble();
    final renk = b.isaret(a['renk']);
    final degisti = widget.degisti;
    return Column(mainAxisSize: MainAxisSize.min, children: [
      ExcludeSemantics(
          child: _EtiketSatiri(etiket: etiket, deger: yaziya(_deger), stil: widget.stil)),
      _OdakHalkasi(
        renk: b.yazi,
        kose: 12,
        child: SliderTheme(
          data: SliderThemeData(
            activeTrackColor: renk,
            thumbColor: renk,
            inactiveTrackColor: b.yazi.withValues(alpha: 0.3),
            disabledActiveTrackColor: b.yazi.withValues(alpha: 0.4),
            disabledInactiveTrackColor: b.yazi.withValues(alpha: 0.2),
            disabledThumbColor: b.yazi.withValues(alpha: 0.5),
            overlayColor: renk.withValues(alpha: 0.15),
            tickMarkShape: const _IzsizAdim(),
            trackHeight: b.rahat ? 8 : 5,
            thumbShape: RoundSliderThumbShape(enabledThumbRadius: b.rahat ? 14 : 10),
            showValueIndicator: ShowValueIndicator.never,
          ),
          child: MergeSemantics(
            child: Semantics(
              label: etiket.isEmpty ? 'Kaydırıcı' : etiket,
              child: Slider(
                value: yer.isNaN ? 0 : yer.clamp(0, n).toDouble(),
                max: n.toDouble(),
                divisions: n,
                semanticFormatterCallback: (v) => yaziya(_adimdaki(v.round())),
                onChanged: degisti == null
                    ? null
                    : (v) {
                        final yeni = _adimdaki(v.round());
                        if (yeni == _deger) return;
                        setState(() => _gonderilen = yeni);
                        degisti(yeni);
                      },
              ),
            ),
          ),
        ),
      ),
    ]);
  }
}

// ------------------------------------------------------------------ tablo
/// tablo öğesinin çizilecek hâli: hücreler yazıdır; sayı sütunları sağa yaslanır.
class TabloVerisi {
  final List<String> basliklar;
  final List<bool> sayilar;
  final List<List<String>> satirlar;
  const TabloVerisi(this.basliklar, this.sayilar, this.satirlar);
}

/// Satır liste, sözlük, kayıt ya da kendi türünden nesne olabilir; sözlükte ve nesnede sütun,
/// başlığın adıyla bulunur ("Doğum yılı" → doğum_yılı). calisma.py _tyd_tablo ile aynı.
TabloVerisi tabloVerisi(Object? satirlar, Object? basliklar) {
  if (satirlar is Map && satirlar['sayilar'] is List) {
    return TabloVerisi(                          // Python hazırladı
        [for (final x in satirlar['basliklar'] as List) '$x'],
        [for (final x in satirlar['sayilar'] as List) x == true],
        [for (final s in satirlar['satirlar'] as List) [for (final x in s as List) '$x']]);
  }
  if (satirlar is! List) throw TydHata('tablo bir liste ister; burada ${turAdi(satirlar)} var.');
  if (basliklar != null && basliklar is! List) {
    throw TydHata('başlıklar bir liste ister; burada ${turAdi(basliklar)} var.');
  }
  Map<String, Object?>? alanlar(Object? s) => switch (s) {
        Map() => {for (final e in s.entries) yaziya(e.key): e.value},
        TydKayit() => s.d,
        Kayit() => s.a,
        _ => null,
      };
  String sade(String ad) => kucuk(ad).trim().replaceAll(' ', '_');

  var adlar = basliklar == null ? null : [for (final x in basliklar as List) yaziya(x)];
  if (adlar == null && satirlar.isNotEmpty) adlar = alanlar(satirlar.first)?.keys.toList();
  final sonuc = <List<Object?>>[];
  final bulunan = <int>{};
  final olanlar = <String>{};
  for (final (n, s) in satirlar.indexed) {
    final a = alanlar(s);
    if (a == null) {
      final h = s is List ? List<Object?>.of(s) : <Object?>[s];
      if (adlar != null && h.length > adlar.length) {
        throw TydHata('Tablonun ${n + 1}. satırında ${h.length} değer var ama '
            '${adlar.length} başlık yazılmış.');
      }
      bulunan.addAll([for (var i = 0; i < (adlar?.length ?? 0); i++) i]);
      sonuc.add(h);
      continue;
    }
    final sadeler = {for (final k in a.keys) sade(k): k};
    final h = <Object?>[];
    for (final (i, x) in (adlar ?? const <String>[]).indexed) {
      final k = a.containsKey(x) ? x : sadeler[sade(x)];
      if (k != null) bulunan.add(i);
      h.add(k == null ? null : a[k]);
    }
    olanlar.addAll(a.keys);
    sonuc.add(h);
  }
  for (final (i, x) in (adlar ?? const <String>[]).indexed) {
    if (satirlar.isNotEmpty && !bulunan.contains(i)) {
      throw TydHata('Tablodaki "$x" başlığının altına konacak bir değer yok; '
          'olanlar: ${olanlar.join(', ')}.');
    }
  }
  final en = sonuc.fold(adlar?.length ?? 0, (m, h) => math.max(m, h.length));
  Object? hucre(List<Object?> h, int i) => i < h.length ? h[i] : null;
  return TabloVerisi(
    adlar ?? const [],
    [
      for (var i = 0; i < en; i++)
        sonuc.any((h) => hucre(h, i) != null) &&
            sonuc.every((h) => hucre(h, i) == null || hucre(h, i) is num)
    ],
    [
      for (final h in sonuc)
        [for (var i = 0; i < en; i++) hucre(h, i) == null ? '' : yaziya(hucre(h, i))]
    ],
  );
}

/// Başlığı yerinde duran, satırları kayan tablo. Tek sekme durağıdır: oklarla satır satır
/// gezilir, Enter ya da boşluk satıra dokunmak gibidir.
class _Tablo extends StatefulWidget {
  final TabloVerisi veri;
  final Belirtecler b;
  final TextStyle stil;
  final int secilen;

  /// Yüksekliği verildi: tablo o yüksekliği doldurur.
  final bool dolu;
  final String bos;
  final void Function(int sira)? sec;
  const _Tablo({required this.veri, required this.b, required this.stil, required this.secilen,
      required this.dolu, required this.bos, required this.sec});
  @override
  State<_Tablo> createState() => _TabloState();
}

class _TabloState extends State<_Tablo> {
  static const _enCokBoy = 360.0, _enGenisSutun = 280.0;
  final _dikey = ScrollController(), _yatay = ScrollController();
  late final _odak = FocusNode()..addListener(() => setState(() {}));
  int _gezilen = 0;
  final _satirlar = <int, GlobalKey>{};

  @override
  void dispose() {
    _dikey.dispose();
    _yatay.dispose();
    _odak.dispose();
    super.dispose();
  }

  int get _sayisi => widget.veri.satirlar.length;

  void _git(int i) {
    final yeni = math.max(0, math.min(i, _sayisi - 1));
    setState(() => _gezilen = yeni);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final c = _satirlar[yeni]?.currentContext;
      if (!mounted || !_dikey.hasClients) return;
      if (c == null) {
        // Ekrandan uzak satır daha çizilmedi (Home, End): önce yaklaşık yerine gidilir.
        _dikey.jumpTo(_dikey.position.maxScrollExtent * yeni / math.max(1, _sayisi - 1));
        return;
      }
      final alt = Scrollable.of(c).position;
      for (final p in [ScrollPositionAlignmentPolicy.keepVisibleAtEnd,
        ScrollPositionAlignmentPolicy.keepVisibleAtStart]) {
        alt.ensureVisible(c.findRenderObject()!, alignmentPolicy: p);
      }
    });
  }

  KeyEventResult _tus(FocusNode n, KeyEvent e) {
    if (e is KeyUpEvent || !n.hasPrimaryFocus || _sayisi == 0) return KeyEventResult.ignored;
    final k = e.logicalKey;
    if (k == LogicalKeyboardKey.arrowDown) {
      _git(_gezilen + 1);
    } else if (k == LogicalKeyboardKey.arrowUp) {
      _git(_gezilen - 1);
    } else if (k == LogicalKeyboardKey.home) {
      _git(0);
    } else if (k == LogicalKeyboardKey.end) {
      _git(_sayisi - 1);
    } else if (e is KeyDownEvent && widget.sec != null &&
        (k == LogicalKeyboardKey.enter || k == LogicalKeyboardKey.numpadEnter ||
            k == LogicalKeyboardKey.space)) {
      widget.sec!(math.min(_gezilen, _sayisi - 1) + 1);
    } else {
      return KeyEventResult.ignored;
    }
    return KeyEventResult.handled;
  }

  /// Sütunun eni: en uzun hücresi kadar.
  List<double> _enler(TextStyle baslikStili) {
    final v = widget.veri, olcek = MediaQuery.textScalerOf(context);
    double olc(String s, TextStyle stil) {
      final p = TextPainter(
          text: TextSpan(text: s, style: DefaultTextStyle.of(context).style.merge(stil)),
          textDirection: TextDirection.ltr, textScaler: olcek)
        ..layout();
      final en = p.width;
      p.dispose();
      return en;
    }

    return [
      for (var i = 0; i < v.sayilar.length; i++)
        () {
          var uzun = '';
          for (final s in v.satirlar) {
            if (s[i].length > uzun.length) uzun = s[i];
          }
          final baslik = i < v.basliklar.length ? olc(v.basliklar[i], baslikStili) : 0.0;
          return (math.max(olc(uzun, baslikStili), baslik) + 26).clamp(48.0, _enGenisSutun);
        }(),
    ];
  }

  @override
  Widget build(BuildContext context) {
    final v = widget.veri, b = widget.b;
    final ic = b.zeminde(b.kutuZemini);
    final baslikStili = widget.stil.copyWith(fontWeight: FontWeight.bold);
    final dogal = _enler(baslikStili);
    final toplam = dogal.fold(0.0, (t, x) => t + x);
    final satirBoyu = b.dokunma;
    final sinir = BorderSide(color: ic.yazi.withValues(alpha: b.canli ? 0.35 : 0.6));

    Widget satir(List<String> hucreler, List<double> enler, TextStyle stil) => Row(children: [
          for (final (i, x) in hucreler.indexed)
            SizedBox(
              width: enler[i],
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                child: Text(x, style: stil,
                    textAlign: v.sayilar[i] ? TextAlign.right : TextAlign.left),
              ),
            ),
        ]);

    Widget veriSatiri(int i, List<double> enler) {
      final secili = widget.secilen == i + 1;
      final dolgu = secili
          ? (b.canli ? Colors.white : ic.belirgin(b.vurgu))
          : i.isOdd ? ic.yazi.withValues(alpha: 0.06) : Colors.transparent;
      final stil = secili
          ? widget.stil.copyWith(
              color: ic.okunan(dolgu, Colors.white), fontWeight: FontWeight.bold)
          : widget.stil;
      final h = v.satirlar[i];
      final sec = widget.sec == null
          ? null
          : () {
              _odak.requestFocus();
              setState(() => _gezilen = i);
              widget.sec!(i + 1);
            };
      return Semantics(
        key: _satirlar.putIfAbsent(i, GlobalKey.new),
        container: true,
        button: sec != null,
        selected: secili,
        label: [
          for (final (n, x) in h.indexed)
            if (x.isNotEmpty) n < v.basliklar.length ? '${v.basliklar[n]}: $x' : x
        ].join(', '),
        onTap: sec,
        excludeSemantics: true,
        child: InkWell(
          canRequestFocus: false,
          onTap: sec,
          child: Container(
            constraints: BoxConstraints(minHeight: satirBoyu),
            alignment: Alignment.centerLeft,
            decoration: BoxDecoration(color: dolgu),
            foregroundDecoration: _odak.hasPrimaryFocus && _gezilen == i
                ? BoxDecoration(border: Border.all(color: secili ? stil.color! : ic.yazi, width: 2))
                : null,
            child: satir(h, enler, stil),
          ),
        ),
      );
    }

    final durak = widget.sec != null || _sayisi > 8;
    return _DogalOlcu(
      dogal: Size(math.max(toplam, 160) + 2, math.min(_enCokBoy, satirBoyu * (_sayisi + 1)) + 2),
      child: LayoutBuilder(builder: (context, k) {
        final yer = (k.maxWidth.isFinite ? k.maxWidth : math.max(toplam, 160) + 2) - 2;
        // Az yer kaplayan tablo biraz genişler; sığmayan yana kayar.
        final en = math.max(math.max(toplam, 160.0), math.min(yer, 520.0)).toDouble();
        final fazla = dogal.isEmpty ? 0.0 : (en - toplam) / dogal.length;
        final enler = [for (final x in dogal) x + fazla];
        final Widget liste = _sayisi == 0
            ? Padding(
                padding: const EdgeInsets.all(14),
                child: Text(widget.bos, style: widget.stil.copyWith(color: ic.silik(0.75))))
            : Scrollbar(
                controller: _dikey,
                child: ListView.builder(
                  controller: _dikey,
                  primary: false,
                  shrinkWrap: !widget.dolu,
                  padding: EdgeInsets.zero,
                  itemCount: _sayisi,
                  itemBuilder: (_, i) => veriSatiri(i, enler),
                ),
              );
        final govde = SizedBox(
          width: en,
          child: Column(
            mainAxisSize: widget.dolu ? MainAxisSize.max : MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (v.basliklar.isNotEmpty)
                Semantics(
                  header: true,
                  child: Container(
                    constraints: BoxConstraints(minHeight: satirBoyu),
                    alignment: Alignment.centerLeft,
                    decoration: BoxDecoration(border: Border(bottom: sinir)),
                    child: satir(v.basliklar, enler, baslikStili),
                  ),
                ),
              if (widget.dolu)
                Expanded(child: liste)
              else
                ConstrainedBox(
                    constraints: const BoxConstraints(maxHeight: _enCokBoy), child: liste),
            ],
          ),
        );
        return Focus(
          focusNode: _odak,
          canRequestFocus: durak,
          onKeyEvent: _tus,
          child: CustomPaint(
            foregroundPainter: _odak.hasPrimaryFocus ? _Halka(b.yazi, 8) : null,
            child: Container(
              clipBehavior: Clip.antiAlias,
              decoration: BoxDecoration(
                  color: b.kutuZemini, borderRadius: BorderRadius.circular(8),
                  border: Border.fromBorderSide(sinir)),
              child: SingleChildScrollView(
                  controller: _yatay, scrollDirection: Axis.horizontal, primary: false, child: govde),
            ),
          ),
        );
      }),
    );
  }
}

/// Kayan liste ve LayoutBuilder doğal ölçüsünü söyleyemez; hizala yay onu sorar.
class _DogalOlcu extends SingleChildRenderObjectWidget {
  final Size dogal;
  const _DogalOlcu({required this.dogal, super.child});
  @override
  RenderObject createRenderObject(BuildContext context) => _DogalOlcuCizimi(dogal);
  @override
  void updateRenderObject(BuildContext context, _DogalOlcuCizimi renderObject) =>
      renderObject.dogal = dogal;
}

class _DogalOlcuCizimi extends RenderProxyBox {
  Size _dogal;
  _DogalOlcuCizimi(this._dogal);
  set dogal(Size v) {
    if (v == _dogal) return;
    _dogal = v;
    markNeedsLayout();
  }

  @override
  double computeMinIntrinsicWidth(double height) => math.min(160, _dogal.width);
  @override
  double computeMaxIntrinsicWidth(double height) => _dogal.width;
  @override
  double computeMinIntrinsicHeight(double width) => _dogal.height;
  @override
  double computeMaxIntrinsicHeight(double width) => _dogal.height;
  @override
  Size computeDryLayout(BoxConstraints constraints) => constraints.constrain(_dogal);
}

// ------------------------------------------------------------------ sekmeler
/// Sekme adları: tek durak; sağ ve sol ok sekme değiştirir. Sığmazsa yana kayar.
class _SekmeSeridi extends StatefulWidget {
  final Belirtecler b;
  final List<String> adlar;
  final List<bool> acilir;
  final int acik;
  final void Function(int) sec;
  const _SekmeSeridi({required this.b, required this.adlar, required this.acilir,
      required this.acik, required this.sec});
  @override
  State<_SekmeSeridi> createState() => _SekmeSeridiState();
}

class _SekmeSeridiState extends State<_SekmeSeridi> {
  late final _odak = FocusNode()..addListener(() => setState(() {}));
  final _acikYer = GlobalKey();

  @override
  void didUpdateWidget(_SekmeSeridi eski) {
    super.didUpdateWidget(eski);
    if (eski.acik == widget.acik) return;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final c = _acikYer.currentContext;
      if (c == null || !c.mounted) return;
      Scrollable.of(c).position.ensureVisible(c.findRenderObject()!, alignment: 0.5);
    });
  }

  @override
  void dispose() {
    _odak.dispose();
    super.dispose();
  }

  void _git(int bas, int yon) {
    for (var i = bas; i >= 0 && i < widget.adlar.length; i += yon) {
      if (!widget.acilir[i]) continue;
      if (i != widget.acik) widget.sec(i);
      return;
    }
  }

  KeyEventResult _tus(FocusNode n, KeyEvent e) {
    if (e is KeyUpEvent) return KeyEventResult.ignored;
    final k = e.logicalKey;
    if (k == LogicalKeyboardKey.arrowRight) {
      _git(widget.acik + 1, 1);
    } else if (k == LogicalKeyboardKey.arrowLeft) {
      _git(widget.acik - 1, -1);
    } else if (k == LogicalKeyboardKey.home) {
      _git(0, 1);
    } else if (k == LogicalKeyboardKey.end) {
      _git(widget.adlar.length - 1, -1);
    } else {
      return KeyEventResult.ignored;
    }
    return KeyEventResult.handled;
  }

  @override
  Widget build(BuildContext context) {
    final b = widget.b, renk = b.isaret(null);
    return Focus(
      focusNode: _odak,
      canRequestFocus: widget.acilir.contains(true),
      onKeyEvent: _tus,
      child: DecoratedBox(
        decoration:
            BoxDecoration(border: Border(bottom: BorderSide(color: b.yazi.withValues(alpha: 0.35)))),
        child: SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          primary: false,
          child: Row(children: [
            for (final (i, ad) in widget.adlar.indexed)
              Semantics(
                key: i == widget.acik ? _acikYer : null,
                container: true,
                button: true,
                inMutuallyExclusiveGroup: true,
                selected: i == widget.acik,
                enabled: widget.acilir[i],
                label: ad,
                hint: 'sekme ${i + 1} / ${widget.adlar.length}',
                onTap: widget.acilir[i] ? () => widget.sec(i) : null,
                excludeSemantics: true,
                child: InkWell(
                  canRequestFocus: false,
                  onTap: widget.acilir[i]
                      ? () {
                          _odak.requestFocus();
                          if (i != widget.acik) widget.sec(i);
                        }
                      : null,
                  child: Container(
                    constraints: BoxConstraints(minHeight: b.dokunma, minWidth: 56),
                    alignment: Alignment.center,
                    padding: const EdgeInsets.symmetric(horizontal: 16),
                    decoration: BoxDecoration(
                        border: Border(
                            bottom: BorderSide(
                                color: i == widget.acik ? renk : Colors.transparent, width: 4))),
                    foregroundDecoration: _odak.hasPrimaryFocus && i == widget.acik
                        ? BoxDecoration(border: Border.all(color: b.yazi, width: 2))
                        : null,
                    child: Text(ad,
                        style: TextStyle(
                            color: widget.acilir[i] ? b.yazi : b.yazi.withValues(alpha: 0.45),
                            fontSize: b.yaziBoyu,
                            fontWeight: i == widget.acik ? FontWeight.bold : null)),
                  ),
                ),
              ),
          ]),
        ),
      ),
    );
  }
}

// ------------------------------------------------------------------ ileti kutusu
/// Pencerenin üstünde duran kutu. Arkasındakilere dokunulmaz; × ya da Esc kapatır, klavye odağı
/// kapanınca eski yerine döner.
class _Ileti extends StatefulWidget {
  final Belirtecler b;
  final String? baslik;
  final double genislik;
  final bool odakAl;
  final VoidCallback kapat;
  final Widget child;
  const _Ileti({required this.b, required this.baslik, required this.genislik, required this.odakAl,
      required this.kapat, required this.child});
  @override
  State<_Ileti> createState() => _IletiState();
}

class _IletiState extends State<_Ileti> {
  final _odak = FocusScopeNode();
  FocusNode? _onceki;

  @override
  void initState() {
    super.initState();
    if (!widget.odakAl) return;
    _onceki = FocusManager.instance.primaryFocus;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) _odak.requestFocus();
    });
  }

  @override
  void dispose() {
    final o = _onceki;
    if (o != null) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (o.context?.mounted ?? false) o.requestFocus();
      });
    }
    _odak.dispose();
    super.dispose();
  }

  KeyEventResult _tus(FocusNode _, KeyEvent e) {
    if (e is! KeyDownEvent || e.logicalKey != LogicalKeyboardKey.escape) {
      return KeyEventResult.ignored;
    }
    widget.kapat();
    return KeyEventResult.handled;
  }

  @override
  Widget build(BuildContext context) {
    final b = widget.b, p = b.panel;
    return FocusScope(
      node: _odak,
      onKeyEvent: _tus,
      child: Stack(children: [
        const Positioned.fill(child: ModalBarrier(dismissible: false, color: Color(0x8A000000))),
        Center(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: ConstrainedBox(
              constraints: BoxConstraints(maxWidth: widget.genislik),
              child: Semantics(
                container: true,
                scopesRoute: true,
                namesRoute: true,
                explicitChildNodes: true,
                label: widget.baslik ?? 'İleti',
                child: Material(
                  color: b.panelZemini,
                  elevation: 12,
                  clipBehavior: Clip.antiAlias,
                  shape: RoundedRectangleBorder(
                      side: BorderSide(color: p.yazi.withValues(alpha: 0.5)),
                      borderRadius: BorderRadius.circular(b.kose)),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Padding(
                        padding: const EdgeInsets.fromLTRB(20, 10, 8, 0),
                        child: Row(children: [
                          Expanded(
                            child: Text(widget.baslik ?? '',
                                style: TextStyle(
                                    color: p.yazi, fontSize: b.yaziBoyu + 4,
                                    fontWeight: FontWeight.bold)),
                          ),
                          _OdakHalkasi(
                            renk: p.yazi,
                            kose: 24,
                            child: IconButton(
                                onPressed: widget.kapat,
                                tooltip: 'Kapat',
                                icon: Icon(Icons.close, color: p.yazi)),
                          ),
                        ]),
                      ),
                      Flexible(
                        child: SingleChildScrollView(
                          primary: false,
                          padding: const EdgeInsets.fromLTRB(20, 8, 20, 20),
                          child: widget.child,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ]),
    );
  }
}
