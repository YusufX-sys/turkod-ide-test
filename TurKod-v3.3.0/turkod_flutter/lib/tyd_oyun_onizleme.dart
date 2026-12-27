// TYD oyunlarının canlı önizlemesi (Canlı Önizleme panelinin içi).
//
// Oyun önizlemede de gerçek oyun motorunda (Godot) çalışır. Motor bir kez, görünmeden
// açılır ve buraya 127.0.0.1 üzerinden bağlanır; kod değiştikçe oyunun yeni hâli çalışan
// motora gönderilir, motor da çizdiği kareleri yollar. Bağlantı kopunca (panel kapandı)
// motor kendisi kapanır. Karşı taraf: turkod_ide/tyd/kitaplik/oyun/tyd_onizleme.gd
// (bağlantı dili orada anlatılır); başlatma komutu: turkod_ide/tyd_oyun_onizleme.py.
import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:math' as math;
import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:flutter/gestures.dart' show PointerDeviceKind, kPrimaryButton;
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

enum OyunDurumu { kapali, aciliyor, oynuyor, bitti, hata, takildi, motorHatasi }

/// Motorun sürecini başlatır (testler yerine sahtesini koyar).
typedef MotorBaslat = Future<Process> Function(
    List<String> komut, String? klasor, Map<String, String> ortam);

Future<Process> _sureciBaslat(List<String> komut, String? klasor, Map<String, String> ortam) =>
    Process.start(komut.first, komut.sublist(1), workingDirectory: klasor, environment: ortam);

/// Tuşun TYD'deki adı ("sol", "boşluk", "a", "ş" ...); oyunda karşılığı yoksa null.
String? oyunTusu(LogicalKeyboardKey tus, String? harf) {
  final ad = _ozelTuslar[tus];
  if (ad != null) return ad;
  final h = (harf != null && harf.isNotEmpty) ? harf : tus.keyLabel;
  if (h.length != 1 || h.codeUnitAt(0) <= 32 || h.codeUnitAt(0) == 127) return null;
  return h == 'I' ? 'ı' : (h == 'İ' ? 'i' : h.toLowerCase());
}

final _ozelTuslar = {
  LogicalKeyboardKey.arrowLeft: 'sol',
  LogicalKeyboardKey.arrowRight: 'sağ',
  LogicalKeyboardKey.arrowUp: 'yukarı',
  LogicalKeyboardKey.arrowDown: 'aşağı',
  LogicalKeyboardKey.space: 'boşluk',
  LogicalKeyboardKey.enter: 'enter',
  LogicalKeyboardKey.escape: 'esc',
};

final _satirNo = RegExp(r'T\.satir = (\d+)');
final _fareli =
    RegExp('"(fare_x|fare_y|basılı|ekran_tuşu)"|func tyd_(ekrana|nesneye)_basildi');

class OyunMotoru extends ChangeNotifier {
  /// Arka uçtan başlatma komutunu ister: {"komut", "cwd", "ortam"} ya da {"hata"}.
  final Future<Map<String, dynamic>> Function() hazirla;
  final MotorBaslat baslat;
  OyunMotoru({required this.hazirla, this.baslat = _sureciBaslat});

  OyunDurumu durum = OyunDurumu.kapali;

  /// Hata, takılma ya da motorun açılamama iletisi.
  String? ileti;
  bool duraklatildi = false;
  bool sesAcik = false;
  final ValueNotifier<ui.Image?> kare = ValueNotifier(null);
  final ValueNotifier<List<String>> cikti = ValueNotifier(const []);

  Map? _oyun; // en son istenen oyun
  List<String> _gonderilenSatirlar = const [];
  int _no = 0;
  int _oturum = 0;
  ServerSocket? _kapi;
  Socket? _hat;
  Process? _surec;
  Timer? _bekci;
  final List<String> _motorYazisi = [];
  bool _beklet = false;
  bool _silindi = false;
  (int, int) _olcu = (0, 0);

  bool get acik => _hat != null;
  bool get _calisiyor => durum == OyunDurumu.aciliyor || acik;

  /// Oyun klavyeyi kullanıyor (panelde "oynamak için tıkla" yazısı görünür).
  bool get tusKullanir {
    final kod = '${_oyun?['kod'] ?? ''}';
    return kod.contains('"tuş"') || kod.contains('_unhandled_input');
  }

  /// Oyun fareye ya da dokunmaya bakıyor (öteki oyunlara fare hiç yollanmaz).
  bool get fareKullanir => _fareli.hasMatch('${_oyun?['kod'] ?? ''}');

  /// Oyunun yeni hâlini gösterir. Yalnızca satır numaraları değiştiyse (boş satır ya da
  /// açıklama eklendi) çalışan oyun baştan başlatılmaz.
  void goster(Map oyun) {
    final eski = _oyun;
    _oyun = oyun;
    if (eski != null &&
        durum != OyunDurumu.kapali &&
        eski['genişlik'] == oyun['genişlik'] &&
        eski['yükseklik'] == oyun['yükseklik'] &&
        '${eski['kod']}'.replaceAll(_satirNo, '') == '${oyun['kod']}'.replaceAll(_satirNo, '')) {
      return;
    }
    // Motor açılamıyorsa her tuşta yeniden denenmez; ↻ düğmesi yeniden dener.
    if (durum != OyunDurumu.motorHatasi) bastan();
  }

  /// Oyunu baştan başlatır (motor kapandıysa yeniden açar).
  void bastan() {
    if (_oyun == null) return;
    if (acik) {
      _gonder();
    } else if (!_calisiyor) {
      unawaited(_ac());
    }
  }

  void duraklat(bool d) {
    duraklatildi = d;
    _yolla({'duraklat': d || _beklet});
    notifyListeners();
  }

  /// TürKod simge durumundayken ya da oyun kendi penceresinde oynanırken önizleme bekler.
  void beklet(bool b) {
    if (_beklet == b) return;
    _beklet = b;
    _yolla({'duraklat': b || duraklatildi});
  }

  void ses(bool acikMi) {
    sesAcik = acikMi;
    _yolla({'ses': acikMi});
    notifyListeners();
  }

  void tus(String ad, bool basildi) => _yolla({'tuş': ad, 'bas': basildi});
  void tuslariBirak() {
    _bekleyenFare.clear();
    _yolla({'bırak': 1});
  }

  /// Fare ya da parmak. [yer]: oyun resminin oranı olarak (sol üst 0, 0; sağ alt 1, 1); motor onu
  /// oyunun kendi ölçüsüne çevirir. [bas]: true bastı, false bıraktı, null kımıldadı. [parmak]:
  /// dokunan parmağın numarası, fareyse null. Kımıldamalar ekran karesinden sık yollanmaz.
  void fare(Offset yer, {bool? bas, int? parmak}) {
    if (!fareKullanir) return;
    final m = <String, Object?>{'fare': [yer.dx, yer.dy], if (parmak != null) 'parmak': parmak};
    if (bas == null) {
      _bekleyenFare[parmak] = m;
      _fareZamani ??= Timer(const Duration(milliseconds: 16), _fareYolla);
      return;
    }
    _fareYolla(); // basmadan önceki son yer
    _yolla({...m, 'bas': bas});
  }

  final Map<int?, Map<String, Object?>> _bekleyenFare = {};
  Timer? _fareZamani;

  void _fareYolla() {
    _fareZamani?.cancel();
    _fareZamani = null;
    _bekleyenFare.values.forEach(_yolla);
    _bekleyenFare.clear();
  }

  /// Panelin piksel ölçüsü: motor bundan büyük kare yollamaz.
  void olcu(int genislik, int yukseklik) {
    if (_olcu == (genislik, yukseklik)) return;
    _olcu = (genislik, yukseklik);
    _yolla({'ölçü': [genislik, yukseklik]});
  }

  void _yolla(Map<String, Object?> m) {
    try {
      _hat?.add(utf8.encode('${jsonEncode(m)}\n'));
    } catch (_) {} // bağlantı o anda kopmuş: kapanışı _kapandi bildirir
  }

  void _gonder() {
    final oyun = _oyun!;
    _no++;
    _gonderilenSatirlar = _satirlari(oyun);
    duraklatildi = false;
    ileti = null;
    cikti.value = const [];
    durum = OyunDurumu.oynuyor;
    _yolla({
      'no': _no,
      'oyun': oyun['kod'],
      'genişlik': oyun['genişlik'],
      'yükseklik': oyun['yükseklik'],
      'al': 1,
    });
    if (_beklet) _yolla({'duraklat': true});
    notifyListeners();
  }

  static List<String> _satirlari(Map oyun) =>
      [for (final m in _satirNo.allMatches('${oyun['kod']}')) m.group(1)!];

  /// Motorun bildirdiği satır, gönderildiğinden beri kayan koda göre.
  String _simdikiSatir(Object? satir) {
    final i = _gonderilenSatirlar.indexOf('$satir');
    final simdi = _satirlari(_oyun!);
    return i >= 0 && simdi.length == _gonderilenSatirlar.length ? simdi[i] : '$satir';
  }

  // ---------------------------------------------------------------- motorun açılması
  Future<void> _ac() async {
    final oturum = ++_oturum;
    bool gecersiz() => _silindi || oturum != _oturum;
    durum = OyunDurumu.aciliyor;
    ileti = null;
    _motorYazisi.clear();
    notifyListeners();
    ServerSocket? kapi;
    try {
      final r = await hazirla();
      if (gecersiz()) return;
      final komut = r['komut'];
      if (komut is! List || komut.isEmpty) {
        return _acilamadi('${r['hata'] ?? 'Oyun önizlemesi hazırlanamadı.'}');
      }
      kapi = await ServerSocket.bind(InternetAddress.loopbackIPv4, 0);
      if (gecersiz()) {
        await kapi.close();
        return;
      }
      _kapi = kapi;
      final rastgele = math.Random.secure();
      final anahtar = [for (var i = 0; i < 16; i++) rastgele.nextInt(16).toRadixString(16)].join();
      kapi.listen((s) => _baglandi(s, anahtar, oturum), onError: (_) {});
      final surec = await baslat([for (final k in komut) '$k'], r['cwd'] as String?, {
        for (final e in ((r['ortam'] as Map?) ?? const {}).entries) '${e.key}': '${e.value}',
        'TYD_ONIZLEME': '${kapi.port}:$anahtar',
      });
      for (final akis in [surec.stdout, surec.stderr]) {
        akis
            .transform(const Utf8Decoder(allowMalformed: true))
            .transform(const LineSplitter())
            .listen((s) {
          if (gecersiz() || s.trim().isEmpty) return;
          _motorYazisi.add(s.trim());
          if (_motorYazisi.length > 40) _motorYazisi.removeAt(0);
        }, onError: (_) {});
      }
      if (gecersiz()) {
        _surecBirak(surec);
        return;
      }
      _surec = surec;
      unawaited(surec.exitCode.then((_) {
        if (!gecersiz()) _kapandi();
      }));
      _bekci = Timer(const Duration(seconds: 60), () {
        if (!gecersiz() && !acik) _acilamadi('Oyun motoru açılamadı (60 saniye beklendi).');
      });
    } catch (e) {
      if (!gecersiz()) _acilamadi('Oyun motoru başlatılamadı: $e');
    }
  }

  void _acilamadi(String neden) {
    _birak();
    durum = OyunDurumu.motorHatasi;
    ileti = neden;
    notifyListeners();
  }

  void _kapandi() {
    final hata = _motorYazisi.where((s) => s.contains('ERROR')).lastOrNull;
    _acilamadi('Oyun motoru kapandı. Yeniden açmak için ↻ düğmesine bas.'
        '${hata == null ? '' : '\n$hata'}');
  }

  // ---------------------------------------------------------------- motordan gelenler
  void _baglandi(Socket s, String anahtar, int oturum) {
    if (_silindi || oturum != _oturum || acik) return s.destroy();
    s.setOption(SocketOption.tcpNoDelay, true);
    s.done.ignore(); // motor kapanırken yarım kalan yazma hata sayılmaz
    final tampon = BytesBuilder(copy: false);
    var gerekli = 5;
    s.listen((veri) {
      if (_silindi || oturum != _oturum) return s.destroy();
      tampon.add(veri);
      if (tampon.length < gerekli) return;
      final b = tampon.takeBytes();
      var i = 0;
      gerekli = 5;
      while (b.length - i >= 5) {
        final n = ByteData.sublistView(b, i + 1, i + 5).getUint32(0, Endian.little);
        if (n > 64 << 20) return s.destroy();
        if (b.length - i - 5 < n) {
          gerekli = 5 + n;
          break;
        }
        final paket = Uint8List.sublistView(b, i + 5, i + 5 + n);
        i += 5 + n;
        if (b[i - n - 5] == 0x4B) {
          if (identical(s, _hat)) unawaited(_kareGeldi(paket, oturum));
          continue;
        }
        final Object? m;
        try {
          m = jsonDecode(utf8.decode(paket));
        } catch (_) {
          return s.destroy();
        }
        if (identical(s, _hat)) {
          if (m is Map) _ileti(m);
          if (oturum != _oturum) return; // takılan motor bırakıldı
        } else if (m is Map && m['anahtar'] == anahtar && !acik) {
          _hat = s;
          _bekci?.cancel();
          unawaited(_kapi?.close());
          _kapi = null;
          _yolla({'ses': sesAcik, 'ölçü': [_olcu.$1, _olcu.$2]});
          _gonder();
        } else {
          return s.destroy(); // başka bir program bağlanmaya çalışmış
        }
      }
      tampon.add(Uint8List.sublistView(b, i));
    }, onError: (_) {}, onDone: s.destroy, cancelOnError: true);
  }

  Future<void> _kareGeldi(Uint8List jpeg, int oturum) async {
    ui.Image? resim;
    try {
      final kodCozucu = await ui.instantiateImageCodec(jpeg);
      resim = (await kodCozucu.getNextFrame()).image;
      kodCozucu.dispose();
    } catch (_) {} // bozuk kare atlanır
    if (_silindi || oturum != _oturum) return resim?.dispose();
    if (resim != null) {
      final eski = kare.value;
      kare.value = resim;
      eski?.dispose();
    }
    _yolla({'al': 1});
  }

  /// Oyun bitmeyen döngüye girdi; motor kendini kapatıyor. Kod bu arada değiştiyse yeni
  /// hâli için motor hemen yeniden açılır.
  void _takildi(Map m) {
    final satir = _simdikiSatir(m['satır']);
    _birak();
    if (m['no'] != _no) {
      unawaited(_ac());
      return;
    }
    durum = OyunDurumu.takildi;
    ileti = 'Oyun $satir. satırda takıldı: bitmeyen bir döngü olabilir. '
        'Döngünün durma koşulunu düzeltince önizleme yeniden başlar.';
    notifyListeners();
  }

  void _ileti(Map m) {
    if (m['durum'] == 'takıldı') return _takildi(m);
    if (m['no'] != _no) return; // değiştirilen oyundan kalan
    final yazilan = m['yazdır'];
    if (yazilan is List) {
      final l = [...cikti.value, for (final s in yazilan) '$s'];
      cikti.value = l.length > 200 ? l.sublist(l.length - 200) : l;
    }
    switch (m['durum']) {
      case 'bitti':
        durum = OyunDurumu.bitti;
      case 'hata':
        durum = OyunDurumu.hata;
        ileti = m['satır'] == 0
            ? '${m['mesaj']}'
            : 'Hata (${_simdikiSatir(m['satır'])}. satır): ${m['mesaj']}';
      default:
        return;
    }
    notifyListeners();
  }

  // ---------------------------------------------------------------- kapanış
  static void _surecBirak(Process? s) {
    if (s == null) return;
    // Başlatıcı stdin kapanınca motoru durdurur ve klasörünü siler.
    s.stdin.close().catchError((_) {});
  }

  void _birak() {
    _oturum++;
    _fareZamani?.cancel();
    _fareZamani = null;
    _bekleyenFare.clear();
    _bekci?.cancel();
    _hat?.destroy();
    _hat = null;
    unawaited(_kapi?.close());
    _kapi = null;
    _surecBirak(_surec);
    _surec = null;
  }

  /// Motoru kapatır (panel kapandı ya da program artık oyun değil).
  void kapat() {
    _birak();
    _oyun = null;
    durum = OyunDurumu.kapali;
    ileti = null;
    duraklatildi = false;
    cikti.value = const [];
    final eski = kare.value;
    kare.value = null;
    eski?.dispose();
    if (!_silindi) notifyListeners();
  }

  @override
  void dispose() {
    _silindi = true;
    kapat();
    kare.dispose();
    cikti.dispose();
    super.dispose();
  }
}

/// Oyunun görüntüsü. Tıklanınca klavye oyuna geçer; editöre tıklanınca geri döner.
class OyunGorunumu extends StatefulWidget {
  final OyunMotoru motor;

  /// Oyun F5 ile kendi penceresinde oynanıyor: önizleme bekler.
  final bool baskaYerde;
  const OyunGorunumu({super.key, required this.motor, this.baskaYerde = false});
  @override
  State<OyunGorunumu> createState() => _OyunGorunumuState();
}

class _OyunGorunumuState extends State<OyunGorunumu> {
  final FocusNode _odak = FocusNode(debugLabel: 'oyunOnizleme');
  final Map<PhysicalKeyboardKey, String> _basili = {};

  /// Oyunun üstünde basan fare ve parmaklar: işaretçi numarası → parmak (fareyse null).
  final Map<int, int?> _basan = {};
  Size _boy = Size.zero;
  late final AppLifecycleListener _yasam;
  bool _gizli = false;

  @override
  void initState() {
    super.initState();
    _odak.addListener(_odakDegisti);
    _yasam = AppLifecycleListener(
      onHide: () => _bekletAyarla(gizli: true),
      onShow: () => _bekletAyarla(gizli: false),
    );
    widget.motor.beklet(widget.baskaYerde);
  }

  @override
  void didUpdateWidget(OyunGorunumu eski) {
    super.didUpdateWidget(eski);
    widget.motor.beklet(_gizli || widget.baskaYerde);
  }

  @override
  void dispose() {
    _yasam.dispose();
    _odak.dispose();
    super.dispose();
  }

  void _bekletAyarla({required bool gizli}) {
    _gizli = gizli;
    widget.motor.beklet(gizli || widget.baskaYerde);
  }

  void _odakDegisti() {
    if (!_odak.hasFocus) {
      _basili.clear();
      _basan.clear();
      widget.motor.tuslariBirak();
    }
    if (mounted) setState(() {});
  }

  KeyEventResult _tus(FocusNode _, KeyEvent e) {
    if (e is KeyUpEvent) {
      final ad = _basili.remove(e.physicalKey);
      if (ad == null) return KeyEventResult.ignored;
      widget.motor.tus(ad, false);
      return KeyEventResult.handled;
    }
    if (_basili.containsKey(e.physicalKey)) return KeyEventResult.handled; // basılı tutuluyor
    final k = HardwareKeyboard.instance;
    if (k.isControlPressed || k.isAltPressed || k.isMetaPressed) return KeyEventResult.ignored;
    final ad = oyunTusu(e.logicalKey, e.character);
    if (ad == null) return KeyEventResult.ignored; // F5 gibi kısayollar TürKod'a gider
    _basili[e.physicalKey] = ad;
    widget.motor.tus(ad, true);
    return KeyEventResult.handled;
  }

  /// Paneldeki yer → oyun resminin içindeki oran; resmin dışıysa (kenardaki boşluk) taşar.
  Offset? _oran(Offset yer) {
    final r = widget.motor.kare.value;
    if (r == null || _boy.isEmpty) return null;
    final resim = _resimYeri(Size(r.width.toDouble(), r.height.toDouble()), _boy);
    return Offset((yer.dx - resim.left) / resim.width, (yer.dy - resim.top) / resim.height);
  }

  static bool _dokunma(PointerEvent e) => e.kind != PointerDeviceKind.mouse && e.kind != PointerDeviceKind.trackpad;

  void _fareBasti(PointerDownEvent e) {
    final o = _oran(e.localPosition);
    if (o == null || o.dx < 0 || o.dy < 0 || o.dx > 1 || o.dy > 1) return;
    if (!_dokunma(e) && e.buttons & kPrimaryButton == 0) return;
    int? parmak;
    if (_dokunma(e)) {
      parmak = 0;
      while (_basan.containsValue(parmak)) {
        parmak = parmak! + 1;
      }
    }
    _basan[e.pointer] = parmak;
    widget.motor.fare(o, bas: true, parmak: parmak);
  }

  void _fareGezdi(PointerEvent e) {
    final o = _oran(e.localPosition);
    if (o == null || e is PointerMoveEvent && !_basan.containsKey(e.pointer)) return;
    widget.motor.fare(Offset(o.dx.clamp(0.0, 1.0), o.dy.clamp(0.0, 1.0)), parmak: _basan[e.pointer]);
  }

  void _fareKalkti(PointerEvent e) {
    if (!_basan.containsKey(e.pointer)) return;
    final parmak = _basan.remove(e.pointer);
    final o = _oran(e.localPosition) ?? Offset.zero;
    widget.motor.fare(Offset(o.dx.clamp(0.0, 1.0), o.dy.clamp(0.0, 1.0)), bas: false, parmak: parmak);
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final m = widget.motor;
    return ListenableBuilder(
      listenable: m,
      builder: (context, _) => Focus(
        focusNode: _odak,
        onKeyEvent: _tus,
        child: GestureDetector(
          behavior: HitTestBehavior.opaque,
          onTapDown: (_) => _odak.requestFocus(),
          child: LayoutBuilder(builder: (context, k) {
            final oran = MediaQuery.devicePixelRatioOf(context);
            _boy = k.biggest;
            m.olcu((k.maxWidth * oran).round(), (k.maxHeight * oran).round());
            return Stack(fit: StackFit.expand, children: [
              Listener(
                behavior: HitTestBehavior.opaque,
                onPointerDown: _fareBasti,
                onPointerMove: _fareGezdi,
                onPointerHover: _fareGezdi,
                onPointerUp: _fareKalkti,
                onPointerCancel: _fareKalkti,
                child: CustomPaint(painter: _KareCizer(m.kare, _odak.hasFocus ? cs.primary : null)),
              ),
              if (_ustYazi(m) case final yazi?)
                Align(
                  alignment: m.durum == OyunDurumu.oynuyor && !m.duraklatildi
                      ? const Alignment(0, 0.96)
                      : Alignment.center,
                  child: Container(
                    margin: const EdgeInsets.all(10),
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
                    decoration: BoxDecoration(
                        color: cs.inverseSurface.withValues(alpha: 0.86),
                        borderRadius: BorderRadius.circular(8)),
                    child: Text(yazi,
                        textAlign: TextAlign.center,
                        style: TextStyle(color: cs.onInverseSurface, fontSize: 12.5)),
                  ),
                ),
            ]);
          }),
        ),
      ),
    );
  }

  String? _ustYazi(OyunMotoru m) => switch (m.durum) {
        OyunDurumu.aciliyor => 'Oyun motoru açılıyor…',
        OyunDurumu.bitti => 'Oyun bitti. Yeniden oynamak için ↻ düğmesine bas.',
        OyunDurumu.oynuyor when widget.baskaYerde =>
          'Oyun kendi penceresinde çalışıyor; önizleme bekliyor.',
        OyunDurumu.oynuyor when m.duraklatildi => 'Duraklatıldı',
        OyunDurumu.oynuyor when m.tusKullanir && !_odak.hasFocus =>
          'Oynamak için oyuna tıkla',
        _ => null,
      };
}

/// Oyunun resmi panelde nerede çizilir (orantılı sığdırılır, ortalanır).
Rect _resimYeri(Size kaynak, Size alan) => Alignment.center
    .inscribe(applyBoxFit(BoxFit.contain, kaynak, alan).destination, Offset.zero & alan);

class _KareCizer extends CustomPainter {
  final ValueNotifier<ui.Image?> kare;
  final Color? cerceve;
  _KareCizer(this.kare, this.cerceve) : super(repaint: kare);

  @override
  void paint(Canvas canvas, Size size) {
    final r = kare.value;
    if (r == null || size.isEmpty) return;
    final kaynak = Size(r.width.toDouble(), r.height.toDouble());
    final hedef = _resimYeri(kaynak, size);
    canvas.drawImageRect(
        r, Offset.zero & kaynak, hedef, Paint()..filterQuality = FilterQuality.medium);
    if (cerceve != null) {
      canvas.drawRect(
          hedef.deflate(1),
          Paint()
            ..color = cerceve!
            ..style = PaintingStyle.stroke
            ..strokeWidth = 2);
    }
  }

  @override
  bool shouldRepaint(_KareCizer eski) => eski.kare != kare || eski.cerceve != cerceve;
}
