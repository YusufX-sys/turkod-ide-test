// TYD çizicisi: ekran kaynağının (yorumlayıcı ya da Dart'a derlenmiş program) verdiği
// sanal öğeleri her çizimde Flutter öğelerine çevirir. Program değerleri durumdur;
// olaydan sonra setState ile ekran güncellenir, aynı yerdeki öğeleri Flutter korur
// (yazı kutusu odağını kaybetmez).
import 'dart:async';
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/material.dart';

import 'yorumlayici.dart';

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

/// Temanın belirteçleri (Canlı ya da Rahat okunur; rahat kipi her temaya eklenir).
class Belirtecler {
  final bool canli, rahat, koyu;
  final Color vurgu;
  final double kose;
  Belirtecler({required this.canli, required this.rahat, required this.koyu,
      required this.vurgu, required this.kose});

  double get yaziBoyu => rahat ? 22 : 16;
  double get dokunma => rahat ? 56 : 44;
  Color get yazi => canli ? Colors.white : (koyu ? Colors.white : const Color(0xFF111111));
  Color get arka => koyu ? const Color(0xFF000000) : const Color(0xFFFFFDF8);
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

/// Ekranın sanal öğesi: yorumlayıcı da Dart'a derlenmiş program da ekranı bu
/// biçimde verir; çizici ikisini de aynı biçimde çizer.
class SanalOge {
  final String ad;
  final Object? deger;
  final Map<String, Object?> ayarlar;
  final List<SanalOge> cocuklar;
  final Map<String, void Function()> olaylar;
  final void Function(Object?)? bag;
  final int satir;
  final int sira;
  SanalOge(this.ad, this.deger, this.ayarlar,
      {this.cocuklar = const [], this.olaylar = const {}, this.bag, this.satir = 0,
      this.sira = 0});
}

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
  const TydPencere(
      {super.key, required this.kaynak, required this.dizin, required this.hataBildir});
  @override
  State<TydPencere> createState() => _TydPencereState();
}

class _TydPencereState extends State<TydPencere> {
  final Map<String, TextEditingController> _denetciler = {};
  final Map<String, FocusNode> _odaklar = {};
  TydHata? _hata;

  Belirtecler _belirtecler() {
    final ayar = widget.kaynak.temaAyarlari();
    final canli = widget.kaynak.temaAdi != 'rahat';
    return Belirtecler(
      canli: canli,
      rahat: !canli || ayar['rahat'] == true,
      koyu: ayar['koyu'] == true,
      vurgu: renkCoz(ayar['vurgu']) ?? (canli ? const Color(0xFF6A11CB) : const Color(0xFF1A237E)),
      kose: ((ayar['köşe'] as num?) ?? (canli ? 20 : 12)).toDouble(),
    );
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
    final h = e is TydHata ? e : TydHata('Beklenmedik bir sorun: $e');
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
      final sure = s.ayarlar['süre'];
      if (sure is! num || sure.isNaN) {
        throw TydHata('Zamanlayıcının süresi saniye olarak bir sayı olmalı.', s.satir);
      }
      if (sure < enKisaZamanlayici) {
        throw TydHata('Zamanlayıcı en az 0.05 saniyede bir çalışabilir; daha kısa süre '
            'bilgisayarı çok yorar.', s.satir);
      }
      final ms = (sure * 1000).round();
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
    }
  }

  @override
  Widget build(BuildContext context) {
    final b = _belirtecler();
    Widget govde;
    try {
      final ayar = widget.kaynak.pencereAyarlari();
      final ogeler = widget.kaynak.ogeler();
      _zamanlayicilariKur(ogeler);
      final cocuklar = [
        for (final s in ogeler)
          if (s.ad != zamanlayiciOgesi) _oge(s, b, false)
      ];
      final bosluk = ((ayar['iç_boşluk'] as num?) ?? 24).toDouble();
      govde = Column(
        crossAxisAlignment: _capraz(ayar['hizala'] ?? 'orta'),
        mainAxisAlignment: _ana(ayar['dikey'] ?? 'üst'),
        spacing: ((ayar['boşluk'] as num?) ?? 14).toDouble(),
        children: cocuklar,
      );
      govde = Padding(padding: EdgeInsets.all(bosluk), child: govde);
      if (ayar['kaydır'] != false) {
        govde = SingleChildScrollView(child: govde);
      }
      _hata = null;
    } catch (e) {
      final h = e is TydHata ? e : TydHata('Beklenmedik bir sorun: $e');
      if (h.satir == 0) h.satir = tydSatir;
      if (_hata?.mesaj != h.mesaj) {
        _hata = h;
        widget.hataBildir(h);
      }
      govde = Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Text('Ekran çizilemedi.\n$h', style: TextStyle(color: b.yazi, fontSize: 16)),
        ),
      );
    }
    final tema = ThemeData(
      useMaterial3: true,
      colorScheme: ColorScheme.fromSeed(
        seedColor: b.vurgu,
        brightness: b.canli || b.koyu ? Brightness.dark : Brightness.light,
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
              child: Material(type: MaterialType.transparency, child: govde)),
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

  double? _sayi(Map<String, Object?> a, String ad) => (a[ad] as num?)?.toDouble();

  TextStyle _yaziStili(Map<String, Object?> a, Belirtecler b, {Color? varsayilanRenk}) =>
      TextStyle(
        fontSize: _sayi(a, 'boyut') ?? b.yaziBoyu,
        fontWeight: a['kalın'] == true ? FontWeight.bold : null,
        fontStyle: a['italik'] == true ? FontStyle.italic : null,
        color: renkCoz(a['renk']) ?? varsayilanRenk ?? b.yazi,
      );

  Widget _oge(SanalOge s, Belirtecler b, bool satirda) {
    final ad = s.ad;
    final a = s.ayarlar;
    final deger = s.deger;
    VoidCallback? olay(String isim) {
      final g = s.olaylar[isim];
      return g == null ? null : () => _olay(g);
    }

    final etkin = a['etkin'] != false;
    Widget w;
    switch (ad) {
      case 'yazı':
        w = Text(yaziya(deger), style: _yaziStili(a, b),
            textAlign: switch (a['hizala']) {
              'orta' => TextAlign.center, 'sağ' => TextAlign.right, _ => null });
        if (a['arka'] != null) {
          w = Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
              decoration: BoxDecoration(
                  color: renkCoz(a['arka']), borderRadius: BorderRadius.circular(8)),
              child: w);
        }
        final t = olay('tıklanınca');
        if (t != null) w = GestureDetector(onTap: t, child: w);
      case 'düğme':
        final arka = renkCoz(a['arka']) ?? (b.canli ? Colors.white : b.vurgu);
        final on = renkCoz(a['renk']) ??
            (b.canli && a['arka'] == null ? b.gecis.first : Colors.white);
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
      case 'giriş':
        final bag = s.bag;
        final metin = yaziya(deger);
        final anahtar = '${s.satir}#${s.sira}';
        final c = _denetciler.putIfAbsent(anahtar, () => TextEditingController(text: metin));
        final odak = _odaklar.putIfAbsent(anahtar, FocusNode.new);
        // Yazılırken dışarıdan (ör. Python'dan gecikmeli) gelen değer kutuyu ezmesin.
        if (c.text != metin && !odak.hasFocus) c.text = metin;
        final kose = _sayi(a, 'köşe') ?? b.kose * 0.7;
        final cerceve = OutlineInputBorder(
          borderRadius: BorderRadius.circular(kose),
          borderSide: b.canli
              ? BorderSide(color: Colors.white.withValues(alpha: 0.35))
              : BorderSide(color: b.yazi, width: 2),
        );
        w = TextField(
          controller: c,
          focusNode: odak,
          enabled: etkin,
          obscureText: a['gizli'] == true,
          maxLines: a['çok_satırlı'] == true ? null : 1,
          style: _yaziStili(a, b),
          cursorColor: b.canli ? Colors.white : b.vurgu,
          decoration: InputDecoration(
            hintText: a['ipucu'] == null ? null : yaziya(a['ipucu']),
            labelText: a['etiket'] == null ? null : yaziya(a['etiket']),
            hintStyle: TextStyle(color: b.yazi.withValues(alpha: 0.6)),
            labelStyle: TextStyle(color: b.yazi.withValues(alpha: 0.8)),
            filled: true,
            fillColor: renkCoz(a['arka']) ??
                (b.canli ? Colors.white.withValues(alpha: b.rahat ? 0.25 : 0.16) : b.arka),
            border: cerceve,
            enabledBorder: cerceve,
            focusedBorder: cerceve.copyWith(
                borderSide: BorderSide(color: b.canli ? Colors.white : b.vurgu, width: 2)),
            contentPadding: EdgeInsets.symmetric(horizontal: 16, vertical: b.rahat ? 18 : 14),
          ),
          onChanged: (v) {
            bag?.call(v);
            final g = s.olaylar['değişince'];
            if (g != null) {
              _olay(g);
            } else {
              setState(() {});
            }
          },
          onSubmitted: (_) {
            final g = s.olaylar['gönderilince'];
            if (g != null) _olay(g);
          },
        );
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

        w = InkWell(
          borderRadius: BorderRadius.circular(8),
          onTap: () => degis(!secili),
          child: Padding(
            padding: const EdgeInsets.symmetric(vertical: 4, horizontal: 4),
            child: Row(mainAxisSize: MainAxisSize.min, children: [
              Transform.scale(
                scale: b.rahat ? 1.4 : 1,
                child: Checkbox(
                  value: secili,
                  onChanged: etkin ? degis : null,
                  side: BorderSide(color: b.yazi, width: 2),
                  checkColor: b.canli ? b.gecis.first : Colors.white,
                  fillColor: WidgetStateProperty.resolveWith((s) =>
                      s.contains(WidgetState.selected)
                          ? (renkCoz(a['renk']) ?? (b.canli ? Colors.white : b.vurgu))
                          : Colors.transparent),
                ),
              ),
              if (a['etiket'] != null) Text(yaziya(a['etiket']), style: _yaziStili(a, b)),
            ]),
          ),
        );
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
        final t = olay('tıklanınca');
        if (t != null) w = GestureDetector(onTap: t, child: w);
      case 'sütun':
      case 'satır':
      case 'kutu':
        final yatay = ad == 'satır';
        final cocuklar = [for (final c in s.cocuklar) _oge(c, b, yatay)];
        final bosluk = _sayi(a, 'boşluk') ?? 12;
        if (yatay) {
          w = a['kaydır'] == true
              ? Wrap(spacing: bosluk, runSpacing: bosluk, children: cocuklar)
              : Row(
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
        }
        if (ad == 'kutu') w = _kutu(w, a, b, olay('tıklanınca'));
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
    if ((g != null || h != null) && ad != 'resim') {
      w = canli
          ? AnimatedContainer(duration: sure, curve: Curves.easeOutCubic, width: g, height: h, child: w)
          : SizedBox(width: g, height: h, child: w);
    }
    if (a['ipucu'] != null && ad != 'giriş') {
      w = Tooltip(message: yaziya(a['ipucu']), child: w);
    }
    final olcek = _sayi(a, 'ölçek');
    if (olcek != null || canli) {
      w = AnimatedScale(scale: olcek ?? 1.0, duration: sure, curve: Curves.easeOutBack, child: w);
    }
    final saydam = _sayi(a, 'saydamlık');
    final gorunur = a['görünür'] != false;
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
    if (satirda && (a['genişle'] == true || (ad == 'giriş' && a['genişlik'] == null))) {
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

  Widget _kutu(Widget ic, Map<String, Object?> a, Belirtecler b, VoidCallback? tik) {
    final kose = BorderRadius.circular(_sayi(a, 'köşe') ?? b.kose);
    final cam = a['cam'] ?? (b.canli && a['arka'] == null);
    final kenar = renkCoz(a['kenarlık']);
    Widget w = AnimatedContainer(
      duration: _sure(a, b),
      curve: Curves.easeOutCubic,
      padding: EdgeInsets.all(_sayi(a, 'iç_boşluk') ?? (b.rahat ? 20 : 16)),
      decoration: BoxDecoration(
        color: renkCoz(a['arka']) ??
            (b.canli
                ? Colors.white.withValues(alpha: b.rahat ? 0.24 : 0.14)
                : (b.koyu ? const Color(0xFF111111) : Colors.white)),
        borderRadius: kose,
        border: Border.all(
            color: kenar ??
                (b.canli ? Colors.white.withValues(alpha: 0.3) : b.yazi),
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
    if (tik != null) w = GestureDetector(onTap: tik, child: w);
    return w;
  }

  @override
  void dispose() {
    for (final c in _denetciler.values) {
      c.dispose();
    }
    for (final o in _odaklar.values) {
      o.dispose();
    }
    for (final z in _zamanlayicilar.values) {
      z.durdur();
    }
    _zamanlayicilar.clear();
    super.dispose();
  }
}
