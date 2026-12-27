// TYD çizicisi: ekran kaynağının (yorumlayıcı ya da Dart'a derlenmiş program) verdiği
// sanal öğeleri her çizimde Flutter öğelerine çevirir. Program değerleri durumdur;
// olaydan sonra setState ile ekran güncellenir. Öğeler kimlikleriyle tanınır: üstünde bir
// öğe belirip kaybolsa da yazı kutusu odağını, imlecini ve yazısını kaybetmez.
import 'dart:async';
import 'dart:io';
import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/foundation.dart'
    show defaultTargetPlatform, kIsWeb, listEquals, precisionErrorTolerance;
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';

import 'yorumlayici.dart';

part 'cizici_ogeler.dart';

const renkler = {
  'kırmızı': Color(0xFFE53935), 'turuncu': Color(0xFFFB8C00), 'sarı': Color(0xFFFDD835),
  'yeşil': Color(0xFF43A047), 'turkuaz': Color(0xFF00ACC1), 'mavi': Color(0xFF1E88E5),
  'lacivert': Color(0xFF283593), 'mor': Color(0xFF8E24AA), 'pembe': Color(0xFFD81B60),
  'kahverengi': Color(0xFF6D4C41), 'gri': Color(0xFF757575), 'siyah': Color(0xFF000000),
  'beyaz': Color(0xFFFFFFFF), 'şeffaf': Color(0x00000000),
};

Color? renkCoz(Object? v) {
  if (v is Color) return v;
  if (v is! String) return null;
  final r = renkler[v];
  if (r != null) return r;
  var h = v.trim();
  if (h.startsWith('#')) h = h.substring(1);
  if (h.length == 6) h = 'FF$h';
  if (h.length == 8) {
    final n = int.tryParse(h, radix: 16);
    if (n != null) return Color(n);
  }
  throw TydHata('"$v" bir renk değil; renk adı ya da "#RRGGBB" yazın.');
}

/// İki rengin karşıtlığı: 1 (aynı) - 21 (siyah ile beyaz).
double karsitlik(Color a, Color b) {
  final x = a.computeLuminance(), y = b.computeLuminance();
  return (math.max(x, y) + 0.05) / (math.min(x, y) + 0.05);
}

/// Temanın belirteçleri (Canlı ya da Rahat okunur; rahat kipi her temaya eklenir).
class Belirtecler {
  final bool canli, rahat, koyu;
  final Color vurgu;
  final double kose;
  final Color yazi;

  /// Yazının altındaki zemin: içinde bulunulan kutununki ya da temanınki. Canlı temada iki
  /// renktir (geçişin iki ucu); yazı ikisinin de üstünde okunmalıdır.
  final List<Color>? _zeminler;
  List<Color> get zeminler => _zeminler ?? (canli ? gecis : [arka]);
  Belirtecler({required this.canli, required this.rahat, required this.koyu,
      required this.vurgu, required this.kose, Color? yazi, this._zeminler})
      : yazi = yazi ?? (canli || koyu ? Colors.white : const Color(0xFF111111));

  double get yaziBoyu => rahat ? 22 : 16;
  double get dokunma => rahat ? 56 : 44;

  /// Rengin, zeminin üstüne sürülen boyada en kötü yerdeki karşıtlığı.
  double okunma(Color renk, [Color boya = Colors.transparent]) => zeminler.map((z) {
        final alt = Color.alphaBlend(boya, z);
        return karsitlik(alt, Color.alphaBlend(renk, alt));
      }).reduce(math.min);

  /// Zeminin üstündeki yazının rengi: istenen renk okunuyorsa o, okunmuyorsa koyu ya da
  /// beyazdan daha iyi okunanı. Yalnızca programı yazanın renk seçmediği yazılar içindir.
  Color okunan(Color zemin, Color istenen) {
    if (okunma(istenen, zemin) >= (rahat ? 4.5 : 3)) return istenen;
    const koyuYazi = Color(0xFF111111);
    return okunma(koyuYazi, zemin) > okunma(Colors.white, zemin) ? koyuYazi : Colors.white;
  }

  /// Silik yazı (ipucu, etiket): yazı renginin, zeminde yine de okunan en silik hâli.
  Color silik(double saydamlik) {
    for (var s = saydamlik; s < 1; s += 0.05) {
      final c = yazi.withValues(alpha: s);
      if (okunma(c) >= 3) return c;
    }
    return yazi;
  }

  /// `renk mor`: adıyla seçilen renk, üstünde durduğu zeminde okunmuyorsa aynı rengin okunan en
  /// yakın tonuna getirilir. Siyah, beyaz ve "#8E24AA" gibi renk kodları olduğu gibi kalır.
  Color? tonu(Object? ad) {
    final c = renkCoz(ad);
    if (c == null || !renkler.containsKey(ad) || const {'siyah', 'beyaz', 'şeffaf'}.contains(ad)) return c;
    final en = rahat ? 4.5 : 3.0;
    if (okunma(c) >= en) return c;
    final h = HSLColor.fromColor(c);
    for (var fark = 0.01; fark < 1; fark += 0.01) {
      for (final a in [h.lightness + fark, h.lightness - fark]) {
        if (a < 0.02 || a > 0.98) continue;
        final x = h.withLightness(a).toColor();
        if (okunma(x) >= en) return x;
      }
    }
    return okunan(Colors.transparent, c);
  }

  /// Zemini dolu kutunun içi: temanın yazı rengi orada okunmuyorsa değişir.
  Belirtecler zeminde(Color? zemin) => zemin == null
      ? this
      : Belirtecler(canli: canli, rahat: rahat, koyu: koyu, vurgu: vurgu, kose: kose,
          yazi: okunan(zemin, yazi),
          zeminler: [for (final z in zeminler) Color.alphaBlend(zemin, z)]);
  Color get arka => koyu ? const Color(0xFF000000) : const Color(0xFFFFFDF8);

  /// Arka rengi verilmemiş kutunun ve girişin zemini.
  Color get kutuZemini =>
      canli ? cam(0.14) : (koyu ? const Color(0xFF111111) : Colors.white);
  Color get girisZemini => canli ? cam(0.16, 3.4) : arka;     // silik ipucuna da pay kalır

  /// Canlı temada kutunun saydam zemini: beyaz cam. Üstünde yazı okunmaz olacaksa ([enAz])
  /// cam koyulaşır; rahat kipte her zaman yazının karşıt rengindedir.
  Color cam(double saydamlik, [double enAz = 3]) {
    final acikYazi = yazi.computeLuminance() > 0.5;
    if (rahat) return (acikYazi ? Colors.black : Colors.white).withValues(alpha: 0.35);
    final beyaz = Colors.white.withValues(alpha: saydamlik);
    return !acikYazi || okunma(yazi, beyaz) >= enAz
        ? beyaz
        : Colors.black.withValues(alpha: saydamlik);
  }

  List<Color> get gecis {
    final h = HSLColor.fromColor(vurgu);
    // İkinci renk vurgunun tonundan 45° ileride; sarı-yeşil bölgeye (55°-160°)
    // düşerse (ör. turuncu → açık yeşil) öbür yöne döner: geçiş hep uyumlu kalır.
    var ton = (h.hue + 45) % 360;
    if (ton >= 55 && ton <= 160) ton = (h.hue - 40 + 360) % 360;
    return [
      h.withLightness((h.lightness * 0.8).clamp(0.15, 0.6)).toColor(),
      h.withHue(ton).withLightness(0.5).toColor(),
    ];
  }
}

/// Ekran kurulurken içinde bulunulan yer: kendi öğesinin çağrıldığı satırlar ve döngü turları.
/// Yorumlayıcı da Dart'a derlenmiş program da ekranı kurarken buraya yazar (Python hedefinde
/// calisma.py:_Kurucu); SanalOge kimliğini buradan alır.
final List<int> ekranIzi = [];

/// Ekrandaki döngü (her / kez tekrarla): turun sırası öğelerin kimliğine girer.
Iterable<T> ekranDongusu<T>(Iterable<T> gezilen) sync* {
  var i = 0;
  for (final x in gezilen) {
    tydAdimSay();
    ekranIzi.add(i++);
    yield x;
    ekranIzi.removeLast();
  }
}

/// Yazı olarak görünen ayarlar: çok büyük tam sayı burada bütün basamaklarıyla kalır, öteki
/// ayarlarda ölçüdür (calisma.py _json_ayarlar ile aynı).
const yaziAyarlari = {'etiket', 'ipucu', 'başlık'};

/// Ekranın sanal öğesi: yorumlayıcı da Dart'a derlenmiş program da ekranı bu
/// biçimde verir; çizici ikisini de aynı biçimde çizer.
class SanalOge {
  final String ad;
  final Object? deger;
  final Map<String, Object?> ayarlar;
  final List<SanalOge> cocuklar;
  final Map<String, void Function()> olaylar;
  final void Function(Object?)? bag;
  final String? bagAdi;
  final int satir;
  final int sira;

  /// Program Python'da çalışıyorsa son gelen ekran (nesnenin kendisi) ve bu kutudan Python'a
  /// son ulaşan yazı: gelen değerin yazılandan önceki değer olup olmadığı buradan anlaşılır.
  final Object? uzakEkran;
  final String? yazilan;

  /// Kimliği: ekrandaki sırasına değil, programda yazıldığı yere (ve döngü turuna) bağlıdır.
  final String yol;
  SanalOge(this.ad, this.deger, this.ayarlar,
      {this.cocuklar = const [], this.olaylar = const {}, this.bag, this.bagAdi, this.satir = 0,
      this.sira = 0, this.uzakEkran, this.yazilan, String? yol})
      : yol = yol ?? [...ekranIzi, satir].join('.');
}

/// Bir öğenin önceki çizimdeki yeri: kimliği ve Flutter'daki anahtarı.
typedef _Yer = ({String kimlik, SanalOge oge, int anahtar});

/// Zamanlayıcı (`her 1 saniyede:` / `3 saniye sonra:`) ekranda görünmez bir sanal öğedir:
/// ayarları {her: doğru/yanlış, süre: saniye}, tek olayı süre dolunca çalışır. Yalnızca
/// pencerenin en üst düzeyinde (eğer blokları dahil) bulunur; çizilmez, çizici kurar.
const zamanlayiciOgesi = 'zamanlayıcı';
const zamanlayiciOlayi = 'çalışınca';

/// En kısa zamanlayıcı süresi (saniye); denetçi de aynı sınırı söyler (TYD0530).
const enKisaZamanlayici = 0.05;

/// Çalışan bir zamanlayıcı: kaynak satırıyla tanınır. Ekranda durduğu sürece çalışır;
/// ekrandan çıkınca (ör. eğer koşulu yanlış olunca) durur, geri gelince baştan başlar.
class _Zamanlayici {
  SanalOge oge;
  Timer? saat;
  int ms = 0;
  bool her = true;
  bool bitti = false;     // bir kez çalışan zamanlayıcı çalıştı
  bool hatali = false;    // bloğunda hata çıktı: hata gösterildi, zamanlayıcı durdu
  bool calisiyor = false; // eşzamansız blok henüz bitmedi: bu sırada gelen tık atlanır
  _Zamanlayici(this.oge);
  void durdur() {
    saat?.cancel();
    saat = null;
  }
}

/// Pencerenin içeriğini veren kaynak.
abstract class EkranKaynagi {
  String get temaAdi;
  Map<String, Object?> temaAyarlari();
  Map<String, Object?> pencereAyarlari();
  List<SanalOge> ogeler();
}

class TydPencere extends StatefulWidget {
  final EkranKaynagi kaynak;
  final String dizin;
  final void Function(TydHata) hataBildir;

  /// IDE'nin önizleme panelinde: kısayollar ve ileti kutusu ancak odak paneldeyken klavyeyi alır.
  final bool panelde;
  const TydPencere(
      {super.key, required this.kaynak, required this.dizin, required this.hataBildir,
      this.panelde = false});
  @override
  State<TydPencere> createState() => _TydPencereState();
}

class _TydPencereState extends State<TydPencere> {
  TydHata? _hata;

  /// Son çizilebilen ekran. Yeni ekran kurulamazsa (kutuya yazılan 0 ile bölme) bu kalır:
  /// yanlış yazılan kutu kaybolmaz, düzeltilebilir.
  ({Map<String, Object?> ayar, List<SanalOge> ogeler})? _sonEkran;
  bool _eskiEkran = false;

  /// Kabın anahtarı (pencerenin kendisi: 0) → içindeki öğelerin son çizimdeki yerleri.
  Map<int, List<_Yer>> _yerler = {}, _yeniYerler = {};
  int _sonAnahtar = 0;

  /// cizici_ogeler.dart: açık sekmeler (öğenin anahtarı → sekmenin kimliği), bu çizimdeki açık
  /// ileti kutuları ve kısayollar. Kutular üst üste birer katmandır (0: pencerenin kendisi).
  final Map<int, String> _acikSekmeler = {};
  List<SanalOge> _iletiler = [];
  List<_KisayolIsi> _kisayollar = [];
  int _katman = 0, _sonKatman = 0;
  final _kok = FocusNode(canRequestFocus: false, skipTraversal: true);

  @override
  void initState() {
    super.initState();
    HardwareKeyboard.instance.addHandler(_odaksizTus);
  }

  /// Pencerede hiçbir öğe odakta değilken de kısayollar çalışır.
  bool _odaksizTus(KeyEvent e) => !widget.panelde && !_kok.hasFocus && _kisayolCalistir(e);

  Belirtecler _belirtecler() {
    final ayar = widget.kaynak.temaAyarlari();
    final canli = widget.kaynak.temaAdi != 'rahat';
    return Belirtecler(
      canli: canli,
      rahat: !canli || ayar['rahat'] == true,
      koyu: ayar['koyu'] == true,
      vurgu: renkCoz(ayar['vurgu']) ?? (canli ? const Color(0xFF6A11CB) : const Color(0xFF1A237E)),
      kose: ((ayar['köşe'] as num?) ?? (canli ? 20 : 12)).toDouble(),
    ).zeminde(Colors.transparent);     // yazının rengi vurgudan gelen zeminde okunan renktir
  }

  void _olay(void Function() f) {
    try {
      final r = f() as Object?;
      if (r is Future) {
        // Eşzamansız olay (köprü komutunu bekliyor): bitince ekran yeniden çizilir.
        r.then((_) {
          if (mounted) setState(() {});
        }, onError: (Object e) {
          _olayHatasi(e);
          if (mounted) setState(() {});
        });
      }
    } catch (e) {
      _olayHatasi(e);
    }
    setState(() {});
  }

  void _olayHatasi(Object e) {
    final h = e is TydHata ? e : TydHata(tydHataMetni(e));
    if (h.satir == 0) h.satir = tydSatir;
    widget.hataBildir(h);
  }

  // ------------------------------------------------------------ zamanlayıcılar
  final Map<int, _Zamanlayici> _zamanlayicilar = {};

  /// Her çizimde: ekrandaki zamanlayıcılar çalışır, ekrandan çıkanlar durur. Çalışanın
  /// bloğu en son çizimdeki hâliyle çalışır (önizlemede kod değişse de).
  void _zamanlayicilariKur(List<SanalOge> ogeler) {
    final gorulen = <int>{};
    for (final s in ogeler) {
      if (s.ad != zamanlayiciOgesi) continue;
      gorulen.add(s.satir);
      final z = _zamanlayicilar.putIfAbsent(s.satir, () => _Zamanlayici(s));
      z.oge = s;
      var sure = s.ayarlar['süre'];
      if (sure is BigInt) sure = tydCizimSayisi(sure);
      if (sure is! num || sure.isNaN) {
        throw TydHata('Zamanlayıcının süresi saniye olarak bir sayı olmalı.', s.satir);
      }
      if (sure < enKisaZamanlayici) {
        throw TydHata('Zamanlayıcı en az 0.05 saniyede bir çalışabilir; daha kısa süre '
            'bilgisayarı çok yorar.', s.satir);
      }
      final ms = (math.min(sure, 1e9) * 1000).round();       // 1e9 saniye: 31 yıl; daha büyüğü taşardı
      final her = s.ayarlar['her'] == true;
      if (z.bitti || z.hatali || (z.saat != null && z.ms == ms && z.her == her)) continue;
      z.durdur();
      z.ms = ms;
      z.her = her;
      final sureD = Duration(milliseconds: ms);
      z.saat = her
          ? Timer.periodic(sureD, (_) => _zamanlayiciCalistir(z))
          : Timer(sureD, () {
              z.bitti = true;
              z.saat = null;
              _zamanlayiciCalistir(z);
            });
    }
    for (final satir in _zamanlayicilar.keys.where((k) => !gorulen.contains(k)).toList()) {
      _zamanlayicilar.remove(satir)!.durdur();
    }
  }

  void _zamanlayiciCalistir(_Zamanlayici z) {
    final f = z.oge.olaylar[zamanlayiciOlayi];
    if (!mounted || f == null || z.calisiyor || z.hatali) return;
    try {
      final r = f() as Object?;
      if (r is Future) {
        // Eşzamansız blok (köprü komutunu bekliyor): bitince ekran yeniden çizilir.
        z.calisiyor = true;
        r.then((_) {
          z.calisiyor = false;
          if (mounted) setState(() {});
        }, onError: (Object e) {
          z.calisiyor = false;
          _zamanlayiciHatasi(z, e);
        });
      }
    } catch (e) {
      _zamanlayiciHatasi(z, e);
      return;
    }
    if (mounted) setState(() {});
  }

  /// Bloktaki hata olaylardaki gibi gösterilir; aynı hata durmadan yağmasın diye
  /// zamanlayıcı durur (kod değişince ya da ekrandan çıkıp geri gelince yeniden başlar).
  void _zamanlayiciHatasi(_Zamanlayici z, Object e) {
    z.hatali = true;
    z.durdur();
    _olayHatasi(e);
    if (mounted) setState(() {});
  }

  @override
  void didUpdateWidget(TydPencere eski) {
    super.didUpdateWidget(eski);
    if (!identical(eski.kaynak, widget.kaynak)) {
      for (final z in _zamanlayicilar.values) {
        z.hatali = false;       // yeni kod (önizleme): hatalı zamanlayıcı yeniden denenir
      }
      // Başka programın ekranı gösterilmez; Python'dan gelen her ekran ise yeni bir kaynaktır.
      if (_sonEkran?.ogeler.every((s) => s.uzakEkran == null) ?? false) _sonEkran = null;
    }
  }

  Widget _govde(Map<String, Object?> ayar, List<SanalOge> ogeler, Belirtecler b) {
    _yeniYerler = {};
    _iletiler = [];
    _kisayollar = [];
    _katman = _sonKatman = 0;
    final cocuklar = _ogeler([
      for (final s in ogeler) if (s.ad != zamanlayiciOgesi && s.ad != 'menü') s
    ], 0, b, false, true);
    final bosluk = ((ayar['iç_boşluk'] as num?) ?? 24).toDouble();
    final govde = Padding(
      padding: EdgeInsets.all(bosluk),
      child: Column(
        crossAxisAlignment: _capraz(ayar['hizala'] ?? 'orta'),
        mainAxisAlignment: _ana(ayar['dikey'] ?? 'üst'),
        spacing: ((ayar['boşluk'] as num?) ?? 14).toDouble(),
        children: cocuklar,
      ),
    );
    final katmanli = _katmanlar(
        ayar['kaydır'] != false ? SingleChildScrollView(child: govde) : govde,
        [for (final s in ogeler) if (s.ad == 'menü' && s.ayarlar['görünür'] != false) s],
        b);
    _yerler = _yeniYerler;
    return katmanli;
  }

  @override
  Widget build(BuildContext context) {
    final b = _belirtecler();
    Widget govde;
    _eskiEkran = false;
    try {
      final ayar = widget.kaynak.pencereAyarlari();
      final ogeler = widget.kaynak.ogeler();
      _zamanlayicilariKur(ogeler);
      govde = _govde(ayar, ogeler, b);
      _sonEkran = (ayar: ayar, ogeler: ogeler);
      _hata = null;
    } catch (e) {
      final h = e is TydHata ? e : TydHata(tydHataMetni(e));
      if (h.satir == 0) h.satir = tydSatir;
      if (_hata?.mesaj != h.mesaj) {
        _hata = h;
        widget.hataBildir(h);
      }
      final son = _sonEkran;
      _eskiEkran = son != null;
      govde = son != null
          ? _govde(son.ayar, son.ogeler, b)
          : Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Text('Ekran çizilemedi.\n$h', style: TextStyle(color: b.yazi, fontSize: 16)),
              ),
            );
    }
    // İleti gelip gidince üstteki öğelerin yeri değişmez: kutu odağını korur.
    govde = Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      Expanded(child: govde),
      if (_eskiEkran)
        Container(
          color: const Color(0xFFFFF3E0),
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
          child: Text('$_hata', style: const TextStyle(color: Color(0xFF111111), fontSize: 14)),
        ),
    ]);
    final tema = ThemeData(
      useMaterial3: true,
      colorScheme: ColorScheme.fromSeed(
        seedColor: b.vurgu,
        brightness: b.yazi.computeLuminance() > 0.5 ? Brightness.dark : Brightness.light,
      ),
      textTheme: Typography.material2021().englishLike.apply(
            bodyColor: b.yazi, displayColor: b.yazi, fontSizeFactor: 1),
    );
    return Theme(
      data: tema,
      child: DefaultTextStyle(
        style: TextStyle(color: b.yazi, fontSize: b.yaziBoyu),
        child: Container(
          decoration: b.canli
              ? BoxDecoration(
                  gradient: LinearGradient(
                      begin: Alignment.topLeft, end: Alignment.bottomRight, colors: b.gecis))
              : BoxDecoration(color: b.arka),
          child: SizedBox.expand(
              child: Material(
                  type: MaterialType.transparency,
                  child: Focus(
                      focusNode: _kok,
                      onKeyEvent: (_, e) => _kisayolCalistir(e)
                          ? KeyEventResult.handled
                          : KeyEventResult.ignored,
                      child: govde))),
        ),
      ),
    );
  }

  CrossAxisAlignment _capraz(Object? h) => switch (h) {
        'sol' => CrossAxisAlignment.start,
        'sağ' => CrossAxisAlignment.end,
        'yay' => CrossAxisAlignment.stretch,
        _ => CrossAxisAlignment.center,
      };

  MainAxisAlignment _ana(Object? h) => switch (h) {
        'orta' => MainAxisAlignment.center,
        'sağ' || 'alt' => MainAxisAlignment.end,
        'yay' => MainAxisAlignment.spaceBetween,
        _ => MainAxisAlignment.start,
      };

  double? _sayi(Map<String, Object?> a, String ad) => _sayiAyari(a, ad)?.toDouble();

  num? _sayiAyari(Map<String, Object?> a, String ad) {
    final x = a[ad];
    if (x == null) return null;
    if (tydSayiMi(x)) return tydCizimSayisi(x);
    // '#tür': program ayrı çalışıyorsa değer buraya yazıya çevrilmiş gelir (program_tarafi.dart).
    throw TydHata('"$ad" ayarı sayı ister; burada ${a['$ad#tür'] ?? turAdi(x)} var.');
  }

  TextStyle _yaziStili(Map<String, Object?> a, Belirtecler b, {Color? varsayilanRenk}) =>
      TextStyle(
        // Rahat kipte boyutu verilmiş yazı da ayarsız yazı kadar büyür.
        fontSize: (_sayi(a, 'boyut') ?? 16) + (b.yaziBoyu - 16),
        fontWeight: a['kalın'] == true ? FontWeight.bold : null,
        fontStyle: a['italik'] == true ? FontStyle.italic : null,
        color: varsayilanRenk ?? b.tonu(a['renk']) ?? b.yazi,
      );

  /// Bir kabın öğeleri. Her öğe kimliğiyle tanınır ve anahtarını çizimden çizime taşır; bu
  /// sırada başka öğeler gelip gitse de odağı ve imleci yerinde kalır. Yeni öğe, yerine
  /// geldiği öğenin (eğer / değilse kolları) anahtarını devralır: geçiş yumuşak kalır.
  List<Widget> _ogeler(List<SanalOge> hepsi, int kap, Belirtecler b, bool satirda, bool etkin) {
    // İleti kutusu yazıldığı yerde yer kaplamaz: açıksa pencerenin üstünde çizilir (_katmanlar).
    final ogeler = kap < 0 ? hepsi : [for (final s in hepsi) if (s.ad != 'ileti') s];
    if (kap >= 0) _iletiler.addAll(hepsi.where((s) => s.ad == 'ileti' && s.deger == true));
    final eski = _yerler[kap] ?? const <_Yer>[];
    final anahtarlar = {for (final y in eski) y.kimlik: y.anahtar};
    final sayim = <String, int>{};
    final kimlikler = [
      for (final s in ogeler) '${s.yol}~${sayim[s.yol] = (sayim[s.yol] ?? 0) + 1}'
    ];
    final alinan = {for (final k in kimlikler) anahtarlar[k]};
    int devral(int i) {
      final s = ogeler[i];
      for (final j in {i, eski.length - ogeler.length + i}) {
        if (j < 0 || j >= eski.length) continue;
        final y = eski[j];
        if (y.oge.ad != s.ad || alinan.contains(y.anahtar)) continue;
        if (_durumlular.contains(s.ad) && (s.bagAdi == null || s.bagAdi != y.oge.bagAdi)) continue;
        alinan.add(y.anahtar);
        return y.anahtar;
      }
      return ++_sonAnahtar;
    }

    final yerler = _yeniYerler[kap] = [
      for (final (i, s) in ogeler.indexed)
        (kimlik: kimlikler[i], oge: s, anahtar: anahtarlar[kimlikler[i]] ?? devral(i))
    ];
    return [
      for (final y in yerler)
        KeyedSubtree(
            key: ValueKey(y.anahtar), child: _oge(y.oge, y.anahtar, b, satirda, etkin))
    ];
  }

  Widget _oge(SanalOge s, int anahtar, Belirtecler b, bool satirda, bool kapEtkin) {
    final ad = s.ad;
    final a = s.ayarlar;
    final deger = s.deger;
    VoidCallback? olay(String isim) {
      final g = s.olaylar[isim];
      return g == null ? null : () => _olay(g);
    }

    final iletiSayisi = _iletiler.length, kisayolSayisi = _kisayollar.length;
    String? kisayol;
    final etkin = kapEtkin && a['etkin'] != false;     // etkin olmayan kabın içi de etkin değildir
    // Tıklanan yazı / resim / kutu: klavyeyle de ulaşılır, Enter ve boşlukla da çalışır.
    // Düğme bunları kendisi yapar.
    Widget tiklanan(Widget w, double kose) => ad == 'düğme' || ad == 'tablo' || s.olaylar['tıklanınca'] == null
        ? w
        : _Tiklanan(tik: etkin ? olay('tıklanınca') : null, renk: b.yazi, kose: kose, child: w);
    Widget w;
    switch (ad) {
      case 'yazı':
        final zemin = renkCoz(a['arka']);
        w = Text(yaziya(deger), style: _yaziStili(a, b.zeminde(zemin)),
            textAlign: switch (a['hizala']) {
              'orta' => TextAlign.center, 'sağ' => TextAlign.right, _ => null });
        if (zemin != null) {
          w = Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
              decoration: BoxDecoration(
                  color: zemin, borderRadius: BorderRadius.circular(8)),
              child: w);
        }
      case 'düğme':
        final arka = renkCoz(a['arka']) ?? (b.canli ? Colors.white : b.vurgu);
        final on = renkCoz(a['renk']) ??
            b.okunan(arka, b.canli && a['arka'] == null ? b.gecis.first : Colors.white);
        w = FilledButton(
          onPressed: etkin ? (olay('tıklanınca') ?? () {}) : null,
          style: FilledButton.styleFrom(
            backgroundColor: arka,
            foregroundColor: on,
            minimumSize: Size(b.dokunma * 2, b.dokunma),
            padding: EdgeInsets.symmetric(
                horizontal: _sayi(a, 'iç_boşluk') ?? 24, vertical: 12),
            shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(_sayi(a, 'köşe') ?? b.dokunma / 2)),
            textStyle: _yaziStili(a, b, varsayilanRenk: on),
          ),
          child: Text(yaziya(deger)),
        );
        w = _OdakHalkasi(renk: b.yazi, kose: _sayi(a, 'köşe') ?? b.dokunma / 2, child: w);
        kisayol = _kisayolKur(s, etkin ? olay('tıklanınca') : null);
      case 'giriş':
        final bag = s.bag;
        final zemin = renkCoz(a['arka']);
        final bk = b.zeminde(zemin ?? b.girisZemini);
        final kose = _sayi(a, 'köşe') ?? b.kose * 0.7;
        final cerceve = OutlineInputBorder(
          borderRadius: BorderRadius.circular(kose),
          borderSide: b.canli
              ? BorderSide(color: b.yazi.withValues(alpha: 0.35))
              : BorderSide(color: b.yazi, width: 2),
        );
        w = _YaziKutusu(oge: s, donuk: _eskiEkran, kur: (c, odak, yazildi) => TextField(
          controller: c,
          focusNode: odak,
          enabled: etkin,
          obscureText: a['gizli'] == true,
          maxLines: a['çok_satırlı'] == true ? null : 1,
          style: _yaziStili(a, bk),
          cursorColor: b.canli ? bk.yazi : b.vurgu,
          decoration: InputDecoration(
            hintText: a['ipucu'] == null ? null : yaziya(a['ipucu']),
            labelText: a['etiket'] == null ? null : yaziya(a['etiket']),
            hintStyle: TextStyle(color: bk.silik(0.6)),
            labelStyle: TextStyle(color: bk.silik(0.8)),
            floatingLabelStyle: TextStyle(color: b.silik(0.8)),
            filled: true,
            fillColor: zemin ?? b.girisZemini,
            border: cerceve,
            enabledBorder: cerceve,
            focusedBorder: cerceve.copyWith(
                borderSide: BorderSide(color: b.canli ? b.yazi : b.vurgu, width: 2)),
            contentPadding: EdgeInsets.symmetric(horizontal: 16, vertical: b.rahat ? 18 : 14),
          ),
          onChanged: (v) {
            yazildi(v);
            bag?.call(v);
            final g = s.olaylar['değişince'];
            if (g != null) {
              _olay(g);
            } else {
              setState(() {});
            }
          },
          onEditingComplete: () {},     // Enter'dan sonra kutu odakta kalır: hemen yenisi yazılır
          onSubmitted: (_) {
            final g = s.olaylar['gönderilince'];
            if (g != null) _olay(g);
          },
        ));
        if (a['genişlik'] == null && !satirda) {
          w = ConstrainedBox(constraints: const BoxConstraints(maxWidth: 520), child: w);
        }
      case 'onay':
        final bag = s.bag;
        final secili = deger == true;
        void degis(bool? v) {
          if (!etkin) return;
          bag?.call(v ?? false);
          final g = s.olaylar['değişince'];
          if (g != null) {
            _olay(g);
          } else {
            setState(() {});
          }
        }

        // Tek durak: sekme tuşu satırda bir kez durur, ekran okuyucu kutuyu adıyla okur.
        w = MergeSemantics(child: InkWell(
          borderRadius: BorderRadius.circular(8),
          focusColor: b.yazi.withValues(alpha: 0.25),
          onTap: etkin ? () => degis(!secili) : null,
          child: Padding(
            padding: const EdgeInsets.symmetric(vertical: 4, horizontal: 4),
            child: Row(mainAxisSize: MainAxisSize.min, children: [
              Transform.scale(
                scale: b.rahat ? 1.4 : 1,
                child: ExcludeFocus(child: Checkbox(
                  value: secili,
                  onChanged: etkin ? degis : null,
                  side: BorderSide(color: b.yazi, width: 2),
                  checkColor: b.canli ? b.okunan(Colors.white, b.gecis.first) : Colors.white,
                  fillColor: WidgetStateProperty.resolveWith((s) =>
                      s.contains(WidgetState.selected)
                          ? (renkCoz(a['renk']) ?? (b.canli ? Colors.white : b.vurgu))
                          : Colors.transparent),
                )),
              ),
              if (a['etiket'] != null)
                Flexible(child: Text(yaziya(a['etiket']), style: _yaziStili(a, b))),
            ]),
          ),
        ));
      case 'resim':
        final kaynak = yaziya(deger);
        final g = _sayi(a, 'genişlik'), h = _sayi(a, 'yükseklik');
        // Web'de resim sayfanın yanındaki adresten okunur (dosya sistemi yoktur).
        if (kIsWeb || kaynak.startsWith('http://') || kaynak.startsWith('https://')) {
          w = Image.network(kaynak, width: g, height: h, fit: BoxFit.cover);
        } else {
          final yol = File(kaynak).isAbsolute ? kaynak : '${widget.dizin}/$kaynak';
          w = Image.file(File(yol), width: g, height: h, fit: BoxFit.cover,
              errorBuilder: (c, e, s) => Text('Resim bulunamadı: $kaynak'));
        }
        if (a['köşe'] != null) {
          w = ClipRRect(borderRadius: BorderRadius.circular(_sayi(a, 'köşe')!), child: w);
        }
      case 'sütun':
      case 'satır':
      case 'kutu':
        final yatay = ad == 'satır';
        final kaydir = a['kaydır'] == true;
        final zemin = renkCoz(a['arka']);
        final ic = ad != 'kutu' ? b : b.zeminde(zemin ?? b.kutuZemini);
        final cocuklar = _ogeler(s.cocuklar, anahtar, ic, yatay && !kaydir, etkin);
        final bosluk = _sayi(a, 'boşluk') ?? 12;
        if (yatay) {
          w = kaydir
              ? Wrap(spacing: bosluk, runSpacing: bosluk, children: cocuklar)
              : _Satir(
                  daralan: [
                    for (final c in s.cocuklar)
                      if (c.ad != 'ileti') c.ayarlar['genişlik'] == null &&
                          const {'yazı', 'onay', 'kutu', 'sütun', 'satır'}.contains(c.ad)
                  ],
                  mainAxisSize: a['hizala'] == null ? MainAxisSize.min : MainAxisSize.max,
                  mainAxisAlignment: _ana(a['hizala']),
                  crossAxisAlignment: switch (a['dikey']) {
                    'üst' => CrossAxisAlignment.start,
                    'alt' => CrossAxisAlignment.end,
                    _ => CrossAxisAlignment.center,
                  },
                  spacing: bosluk,
                  children: cocuklar,
                );
        } else {
          w = Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: _capraz(a['hizala'] ?? (ad == 'kutu' ? 'sol' : 'orta')),
            spacing: bosluk,
            children: cocuklar,
          );
          if (a['hizala'] == 'yay') w = _EnGenis(child: w);
          // Verilen yüksekliğe sığmayan içerik kutunun içinde kayar.
          if (kaydir) w = SingleChildScrollView(primary: false, child: w);
        }
        if (ad == 'kutu') w = _kutu(w, a, b);
      case 'seçim':
        w = _secim(s, b, satirda, etkin);
      case 'tarih_seç':
        w = _tarihSec(s, b, satirda, etkin);
      case 'kaydırıcı':
        w = _kaydiriciOgesi(s, b, satirda, etkin);
      case 'ilerleme':
        w = _ilerleme(s, b, satirda);
      case 'tablo':
        w = _tablo(s, b, etkin);
      case 'sekmeler':
        w = _sekmeler(s, anahtar, b, etkin);
      case 'ileti':
        return _iletiKutusu(s, anahtar, b);
      default:
        throw TydHata('"$ad" diye bir ekran öğesi yok.', s.satir);
    }
    final g = _sayi(a, 'genişlik'), h = _sayi(a, 'yükseklik');
    final sure = _sure(a, b);
    final canli = a['canlandır'] != null && a['canlandır'] != false;
    // Hareket: içerik değişince (yazı, düğmenin yazısı, resim) yumuşak geçiş.
    if (canli && sure > Duration.zero && (ad == 'yazı' || ad == 'düğme' || ad == 'resim')) {
      w = AnimatedSwitcher(
        duration: sure,
        transitionBuilder: (c, an) => FadeTransition(
            opacity: an, child: ScaleTransition(scale: Tween(begin: 0.85, end: 1.0).animate(an), child: c)),
        child: KeyedSubtree(key: ValueKey('$ad|${yaziya(deger)}|${a['renk']}|${a['boyut']}'), child: w),
      );
    }
    w = tiklanan(w, ad == 'kutu' ? (_sayi(a, 'köşe') ?? b.kose) : _sayi(a, 'köşe') ?? 8);
    if ((g != null || h != null) && ad != 'resim') {
      w = canli
          ? AnimatedContainer(duration: sure, curve: Curves.easeOutCubic, width: g, height: h, child: w)
          : SizedBox(width: g, height: h, child: w);
    }
    // Yazı kutusunun, açılır listenin, tarihin ve tablonun ipucusu boşken içinde yazar.
    if ((a['ipucu'] != null || kisayol != null) &&
        !const {'giriş', 'seçim', 'tarih_seç', 'tablo'}.contains(ad)) {
      w = Tooltip(
          message: [if (a['ipucu'] != null) yaziya(a['ipucu']), if (kisayol != null) '($kisayol)'].join(' '),
          child: w);
    }
    final olcek = _sayi(a, 'ölçek');
    if (olcek != null || canli) {
      w = AnimatedScale(scale: olcek ?? 1.0, duration: sure, curve: Curves.easeOutBack, child: w);
    }
    final saydam = _sayi(a, 'saydamlık');
    final gorunur = a['görünür'] != false;
    if (!gorunur) {
      // Görünmeyen kabın içindeki ileti kutusu açılmaz, kısayol çalışmaz.
      _iletiler.length = iletiSayisi;
      _kisayollar.length = kisayolSayisi;
    }
    if (canli) {
      // Görünürlük de yumuşak: önce solar, sonra yer kaplamayı bırakır.
      w = AnimatedSize(
        duration: sure,
        curve: Curves.easeOutCubic,
        child: AnimatedOpacity(
          opacity: gorunur ? (saydam ?? 1.0).clamp(0.0, 1.0) : 0.0,
          duration: sure,
          child: gorunur ? w : const SizedBox.shrink(),
        ),
      );
    } else if (!gorunur) {
      w = const SizedBox.shrink();
    } else if (saydam != null) {
      w = Opacity(opacity: saydam.clamp(0.0, 1.0), child: w);
    }
    if (satirda && (a['genişle'] == true || (_dolduranlar.contains(ad) && a['genişlik'] == null))) {
      w = Expanded(child: w);
    }
    return w;
  }

  /// canlandır: yalnızca adı → 300 ms, sayı → o kadar ms. Rahat okunur kipte hareket yok.
  Duration _sure(Map<String, Object?> a, Belirtecler b) {
    final c = a['canlandır'];
    if (c == null || c == false || b.rahat) return Duration.zero;
    final ms = c is num ? c.toInt() : 300;
    return Duration(milliseconds: ms.clamp(0, 10000));
  }

  Widget _kutu(Widget ic, Map<String, Object?> a, Belirtecler b) {
    final kose = BorderRadius.circular(_sayi(a, 'köşe') ?? b.kose);
    final cam = a['cam'] ?? (b.canli && a['arka'] == null);
    final kenar = renkCoz(a['kenarlık']);
    Widget w = AnimatedContainer(
      duration: _sure(a, b),
      curve: Curves.easeOutCubic,
      padding: EdgeInsets.all(_sayi(a, 'iç_boşluk') ?? (b.rahat ? 20 : 16)),
      decoration: BoxDecoration(
        color: renkCoz(a['arka']) ?? b.kutuZemini,
        borderRadius: kose,
        border: Border.all(
            color: kenar ??
                (b.canli ? b.yazi.withValues(alpha: 0.3) : b.yazi),
            width: b.canli ? 1 : 2),
        boxShadow: a['gölge'] == true
            ? [BoxShadow(color: Colors.black.withValues(alpha: 0.25), blurRadius: 24,
                offset: const Offset(0, 8))]
            : null,
      ),
      child: ic,
    );
    if (cam == true && !b.rahat) {
      w = ClipRRect(
        borderRadius: kose,
        child: BackdropFilter(filter: ui.ImageFilter.blur(sigmaX: 14, sigmaY: 14), child: w),
      );
    }
    return w;
  }

  @override
  void dispose() {
    for (final z in _zamanlayicilar.values) {
      z.durdur();
    }
    _zamanlayicilar.clear();
    HardwareKeyboard.instance.removeHandler(_odaksizTus);
    _kok.dispose();
    super.dispose();
  }
}

/// Yazı kutusunun durumu: yazılan metin, imleç ve odak.
class _YaziKutusu extends StatefulWidget {
  final SanalOge oge;

  /// Yeni ekran kurulamadı, önceki ekran duruyor: değeri eskidir, yazılana dokunulmaz.
  final bool donuk;
  final Widget Function(TextEditingController, FocusNode, void Function(String) yazildi) kur;
  const _YaziKutusu({required this.oge, required this.donuk, required this.kur});
  @override
  State<_YaziKutusu> createState() => _YaziKutusuState();
}

class _YaziKutusuState extends State<_YaziKutusu> {
  late final _metin = TextEditingController(text: yaziya(widget.oge.deger));
  final _odak = FocusNode();

  /// Sayı tutan kutuda son yazılandan sonra değerin olması gereken hâli. Değer buysa kutuda
  /// yazılı olan ("3,50", "12a", boş) kalır; program değeri değiştirince kutu da değişir.
  Object? _beklenen;

  /// Programın son bildirdiği değer ve yazılıp henüz geri gelmemiş olanlar: Python'da çalışan
  /// programda değer gecikmeli gelir, yazılırken kutuyu ezmemeli.
  late String _son = _metin.text;
  final _bekleyen = <String>{};
  Object? _yazarkenEkran;

  void _yazildi(String v) {
    final d = widget.oge.deger;
    _yazarkenEkran = widget.oge.uzakEkran;
    _beklenen = tydSayiMi(d) ? tydBag(_beklenen ?? d, v) : null;
    _bekleyen.add(yaziya(_beklenen ?? v));
  }

  /// Gelen değer yazılandan sonraki değer mi: program burada çalışıyorsa her zaman öyledir.
  bool get _guncel => widget.oge.uzakEkran == null
      ? widget.oge.bag != null
      : widget.oge.yazilan == _metin.text && !identical(widget.oge.uzakEkran, _yazarkenEkran);

  /// İmleç yerinde kalır; sondaysa ya da yazı kısaldıysa yeni yazının sonuna gelir.
  TextSelection _imlec(String yeni) {
    final eski = _metin.text.length, s = _metin.selection;
    if (!s.isValid) return TextSelection.collapsed(offset: yeni.length);
    int yer(int i) => i >= eski ? yeni.length : math.min(i, yeni.length);
    return s.copyWith(baseOffset: yer(s.baseOffset), extentOffset: yer(s.extentOffset));
  }

  @override
  Widget build(BuildContext context) {
    if (widget.donuk) return widget.kur(_metin, _odak, _yazildi);
    final metin = yaziya(widget.oge.deger);
    // Son yazılan programa henüz ulaşmadı: gelen değer ondan önceki hâldir, harf silmesin.
    final yolda = widget.oge.uzakEkran != null &&
        _bekleyen.isNotEmpty &&
        widget.oge.yazilan != _metin.text;
    if (_metin.text == metin || (_beklenen != null && yaziya(_beklenen) == metin)) {
      _bekleyen.clear();
    } else if (!yolda &&
        (_guncel || !_odak.hasFocus || (metin != _son && !_bekleyen.contains(metin)))) {
      // Değeri program değiştirdi (ör. gönderilince: yeni = ""): kutu da değişir.
      _beklenen = null;
      _bekleyen.clear();
      _metin.value = TextEditingValue(text: metin, selection: _imlec(metin));
    }
    _son = metin;
    return widget.kur(_metin, _odak, _yazildi);
  }

  @override
  void dispose() {
    _metin.dispose();
    _odak.dispose();
    super.dispose();
  }
}

/// Tıklanınca bloğu olan yazı, resim ya da kutu. Sekme tuşuyla ulaşılır, çevresinde halka
/// görünür; Enter ya da boşluk tıklamak gibidir. tik yoksa (etkin yanlış) hiçbiri olmaz.
class _Tiklanan extends StatefulWidget {
  final VoidCallback? tik;
  final Color renk;
  final double kose;
  final Widget child;
  const _Tiklanan({required this.tik, required this.renk, required this.kose, required this.child});
  @override
  State<_Tiklanan> createState() => _TiklananState();
}

class _TiklananState extends State<_Tiklanan> {
  late final _odak = FocusNode()..addListener(() => setState(() {}));

  @override
  void dispose() {
    _odak.dispose();
    super.dispose();
  }

  KeyEventResult _tus(FocusNode _, KeyEvent e) {
    final tik = widget.tik;
    // Odak içerideki bir öğedeyse (kutunun içindeki düğme, giriş) tuş onundur.
    if (tik == null || !_odak.hasPrimaryFocus || e is! KeyDownEvent) return KeyEventResult.ignored;
    if (e.logicalKey != LogicalKeyboardKey.enter &&
        e.logicalKey != LogicalKeyboardKey.numpadEnter &&
        e.logicalKey != LogicalKeyboardKey.space) {
      return KeyEventResult.ignored;
    }
    tik();
    return KeyEventResult.handled;
  }

  @override
  Widget build(BuildContext context) {
    return Semantics(
      container: true,
      button: true,
      enabled: widget.tik != null,
      child: Focus(
        focusNode: _odak,
        canRequestFocus: widget.tik != null,
        onKeyEvent: _tus,
        child: CustomPaint(
          foregroundPainter: _odak.hasPrimaryFocus ? _Halka(widget.renk, widget.kose) : null,
          child: GestureDetector(onTap: widget.tik, child: widget.child),
        ),
      ),
    );
  }
}

/// Düğmenin halkası: odağı düğmenin kendisi yönetir, burada yalnızca görünür kılınır.
class _OdakHalkasi extends StatefulWidget {
  final Color renk;
  final double kose;
  final Widget child;
  const _OdakHalkasi({required this.renk, required this.kose, required this.child});
  @override
  State<_OdakHalkasi> createState() => _OdakHalkasiState();
}

class _OdakHalkasiState extends State<_OdakHalkasi> {
  bool _odakta = false;

  @override
  Widget build(BuildContext context) => Focus(
        canRequestFocus: false,
        skipTraversal: true,
        includeSemantics: false,
        onFocusChange: (v) => setState(() => _odakta = v),
        child: CustomPaint(
            foregroundPainter: _odakta ? _Halka(widget.renk, widget.kose) : null,
            child: widget.child),
      );
}

/// Klavye odağının halkası: yan yana açık ve koyu iki çizgi, her zeminde görünür.
class _Halka extends CustomPainter {
  final Color renk;
  final double kose;
  _Halka(this.renk, this.kose);

  @override
  void paint(Canvas canvas, Size size) {
    final karsi = renk.computeLuminance() > 0.5 ? const Color(0xFF111111) : Colors.white;
    for (final (uzaklik, r) in [(2.0, karsi), (4.0, renk)]) {
      canvas.drawRRect(
          RRect.fromRectAndRadius((Offset.zero & size).inflate(uzaklik), Radius.circular(kose + uzaklik)),
          Paint()
            ..style = PaintingStyle.stroke
            ..strokeWidth = 2
            ..color = r);
    }
  }

  @override
  bool shouldRepaint(_Halka eski) => eski.renk != renk || eski.kose != kose;
}

/// hizala yay, satırın içindeki kapta: satır öğelerini önce sınırsız ölçer; "bütün en" orada
/// kabın en geniş öğesi kadardır.
class _EnGenis extends SingleChildRenderObjectWidget {
  const _EnGenis({super.child});
  @override
  RenderObject createRenderObject(BuildContext context) => _EnGenisCizimi();
}

class _EnGenisCizimi extends RenderProxyBox {
  BoxConstraints _sinir(BoxConstraints c) =>
      c.hasBoundedWidth ? c : c.tighten(width: child!.getMaxIntrinsicWidth(double.infinity));

  @override
  Size computeDryLayout(BoxConstraints constraints) => child!.getDryLayout(_sinir(constraints));

  @override
  void performLayout() {
    child!.layout(_sinir(constraints), parentUsesSize: true);
    size = child!.size;
  }
}

/// satır: öğeler sığıyorsa Row ile aynıdır. Sığmıyorsa önce yazılar ve kaplar daralır (yazı
/// satırlara bölünür), o da yetmezse öğeler alt sıraya geçer; hiçbir öğe kenarda kesilmez.
class _Satir extends Row {
  /// Çocukların sırasıyla: daralabilir mi (genişliği verilmemiş yazı, onay ya da kap).
  final List<bool> daralan;
  const _Satir({required this.daralan, super.mainAxisSize, super.mainAxisAlignment,
      super.crossAxisAlignment, super.spacing, super.children});

  @override
  RenderFlex createRenderObject(BuildContext context) => _SatirCizimi(
      daralan: daralan,
      mainAxisSize: mainAxisSize,
      mainAxisAlignment: mainAxisAlignment,
      crossAxisAlignment: crossAxisAlignment,
      textDirection: getEffectiveTextDirection(context),
      spacing: spacing);

  @override
  void updateRenderObject(BuildContext context, _SatirCizimi renderObject) {
    super.updateRenderObject(context, renderObject);
    renderObject.daralan = daralan;
  }
}

class _SatirCizimi extends RenderFlex {
  _SatirCizimi({required this._daralan, super.mainAxisSize, super.mainAxisAlignment,
      super.crossAxisAlignment, super.textDirection, super.spacing});

  List<bool> _daralan;
  set daralan(List<bool> v) {
    if (listEquals(_daralan, v)) return;
    _daralan = v;
    markNeedsLayout();
  }

  /// Yerini dolduran öğe (giriş, genişle) bundan dar kalıyorsa satır sığmıyor demektir.
  static const _enDar = 44.0;

  /// Daralan yazı ya da kap bundan dar olmaz; o zaman alt sıraya geçilir.
  static const _okunurGenislik = 140.0;

  bool _doldurur(RenderBox c) => ((c.parentData! as FlexParentData).flex ?? 0) > 0;

  @override
  void performLayout() {
    final enCok = constraints.maxWidth;
    final cocuklar = getChildrenAsList();
    final serbest = BoxConstraints(maxHeight: constraints.maxHeight);
    final aralar = spacing * math.max(0, cocuklar.length - 1);
    if (enCok.isFinite) {
      final dogal = [
        for (final c in cocuklar)
          _doldurur(c) ? _enDar : ChildLayoutHelper.layoutChild(c, serbest).width
      ];
      if (dogal.fold(aralar, (t, g) => t + g) > enCok + precisionErrorTolerance) {
        _sigdir(cocuklar, dogal, enCok, aralar);
        return;
      }
    } else if (cocuklar.any(_doldurur)) {
      // Satırın içindeki satır önce sınırsız ölçülür: dolduracak bir yer yok, okunur genişlik yeter.
      final dogal = [
        for (final c in cocuklar)
          _doldurur(c) ? _okunurGenislik : ChildLayoutHelper.layoutChild(c, serbest).width
      ];
      _sigdir(cocuklar, dogal, dogal.fold(aralar, (t, g) => t + g), aralar);
      return;
    }
    super.performLayout();
  }

  void _sigdir(List<RenderBox> cocuklar, List<double> dogal, double enCok, double aralar) {
    bool esner(int i) => _doldurur(cocuklar[i]) || _daralan[i];
    double istek(int i) =>
        constraints.hasBoundedWidth && _doldurur(cocuklar[i]) ? double.infinity : dogal[i];

    // Tek sıra: esnemeyenlerden kalan yer eşit bölünür; payından azını isteyen istediğini alır.
    var kalan = enCok - aralar;
    final esneyenler = <int>[];
    for (var i = 0; i < cocuklar.length; i++) {
      esner(i) ? esneyenler.add(i) : kalan -= dogal[i];
    }
    esneyenler.sort((a, b) => istek(a).compareTo(istek(b)));
    final pay = <int, double>{};
    for (final (n, i) in esneyenler.indexed) {
      pay[i] = math.min(istek(i), kalan / (esneyenler.length - n));
      kalan -= pay[i]!;
    }
    final tekSira = esneyenler.isNotEmpty &&
        pay.entries.every((e) => e.value >= math.min(istek(e.key), _okunurGenislik));

    final siralar = <List<int>>[[]];
    if (tekSira) {
      siralar.first.addAll([for (var i = 0; i < cocuklar.length; i++) i]);
    } else {
      pay.clear();
      var dolu = 0.0;
      for (var i = 0; i < cocuklar.length; i++) {
        final g = math.min(enCok, _doldurur(cocuklar[i]) ? _okunurGenislik : dogal[i]);
        if (siralar.last.isNotEmpty && dolu + spacing + g > enCok + precisionErrorTolerance) {
          siralar.add([]);
        }
        dolu = siralar.last.isEmpty ? g : dolu + spacing + g;
        siralar.last.add(i);
        pay[i] = g;
      }
      // Yerini dolduran öğeler sıralarında kalan yeri paylaşır.
      for (final sira in siralar) {
        final dolduran = [for (final i in sira) if (_doldurur(cocuklar[i])) i];
        final bos = enCok - spacing * (sira.length - 1) - sira.fold(0.0, (t, i) => t + pay[i]!);
        for (final i in dolduran) {
          pay[i] = pay[i]! + bos / dolduran.length;
        }
      }
    }

    final boyutlar = [
      for (var i = 0; i < cocuklar.length; i++)
        ChildLayoutHelper.layoutChild(
            cocuklar[i],
            BoxConstraints(
                minWidth: _doldurur(cocuklar[i]) ? pay[i]! : 0, maxWidth: pay[i] ?? dogal[i]))
    ];
    double genislik(List<int> sira) =>
        sira.fold(spacing * (sira.length - 1), (t, i) => t + boyutlar[i].width);
    final en = mainAxisSize == MainAxisSize.max
        ? enCok
        : siralar.map(genislik).fold(0.0, (a, b) => math.max(a, b));
    var ust = 0.0;
    for (final sira in siralar) {
      final boy = sira.fold(0.0, (t, i) => math.max(t, boyutlar[i].height));
      final bos = math.max(0.0, en - genislik(sira));
      final yay = mainAxisAlignment == MainAxisAlignment.spaceBetween && sira.length > 1;
      var sol = switch (mainAxisAlignment) {
        MainAxisAlignment.center => bos / 2,
        MainAxisAlignment.end => bos,
        _ => 0.0,
      };
      for (final i in sira) {
        final fark = boy - boyutlar[i].height;
        (cocuklar[i].parentData! as FlexParentData).offset = Offset(
            sol,
            ust + switch (crossAxisAlignment) {
              CrossAxisAlignment.start => 0,
              CrossAxisAlignment.end => fark,
              _ => fark / 2,
            });
        sol += boyutlar[i].width + spacing + (yay ? bos / (sira.length - 1) : 0);
      }
      ust += boy + spacing;
    }
    size = constraints.constrain(Size(en, ust - spacing));
  }
}
