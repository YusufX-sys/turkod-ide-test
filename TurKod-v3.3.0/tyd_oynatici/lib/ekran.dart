// Yorumlayıcının ekran kaynağı: pencere bloğunun ara temsilini her çizimde
// yeniden hesaplayıp sanal öğelere çevirir (çizim cizici.dart'ta).
import 'cizici.dart';
import 'yorumlayici.dart';

const _sabitler = ['sol', 'orta', 'sağ', 'yay', 'üst', 'alt'];

/// Öğenin "içerik" yuvası: çağıranın alt öğeleri ve onların ortamı.
const _yuva = '\u0001içerik';

class _Yuva {
  final List cocuklar;
  final Ortam? ortam;
  _Yuva(this.cocuklar, this.ortam);
}

class YorumlayiciEkrani implements EkranKaynagi {
  final Yorumlayici y;
  YorumlayiciEkrani(this.y);

  @override
  String get temaAdi => (y.tema?['ad'] as String?) ?? 'canlı';

  @override
  Map<String, Object?> temaAyarlari() =>
      y.tema == null ? {} : ayarlar(y.tema!['ayarlar'] as List, null);

  @override
  Map<String, Object?> pencereAyarlari() => ayarlar(y.pencere!['ayarlar'] as List, null);

  @override
  List<SanalOge> ogeler() {
    tydAdim = 0;
    ekranIzi.clear();
    return _liste(y.pencere!['govde'] as List, null);
  }

  /// Ayarları değerlendirir; önce stiller, sonra öğenin kendi ayarları (stili ezer).
  Map<String, Object?> ayarlar(List ayarlar, Ortam? o, [int derinlik = 0]) {
    final sonuc = <String, Object?>{};
    for (final a in ayarlar) {
      final m = a as Map;
      if (m['ad'] == 'stil') {
        final st = y.stiller[m['sabit']];
        if (st != null && derinlik < 10) sonuc.addAll(this.ayarlar(st, null, derinlik + 1));
      }
    }
    for (final a in ayarlar) {
      final m = a as Map;
      final ad = m['ad'] as String;
      if (ad == 'stil') continue;
      final sabit = m['sabit'];
      if (!m.containsKey('deger')) {
        sonuc[ad] = true;
      } else if (sabit is String &&
          (renkler.containsKey(sabit) || _sabitler.contains(sabit)) &&
          o?.bulan(sabit) == null &&
          !y.program.containsKey(sabit)) {
        sonuc[ad] = sabit;
      } else {
        final v = y.ifade(m['deger'] as Map, o);
        // yazı olarak görünenler dışında (boyut, genişlik ...) sayı double beklenir
        sonuc[ad] = v is BigInt && !yaziAyarlari.contains(ad) ? tydCizimSayisi(v) : v;
      }
    }
    return sonuc;
  }

  List<SanalOge> _liste(List ogeler, Ortam? o) {
    final sonuc = <SanalOge>[];
    for (final x in ogeler) {
      final d = x as Map;
      tydSatir = (d['s'] as int?) ?? tydSatir;
      try {
        switch (d['t']) {
          case 'öğe':
            sonuc.add(_oge(d, o, sonuc.length));
          case 'eğer':
            for (final kol in d['kollar'] as List) {
              if (kol[0] == null || y.kosul(kol[0] as Map, o)) {
                sonuc.addAll(_liste(kol[1] as List, o));
                break;
              }
            }
          case 'her':
            for (final e in ekranDongusu(tydGez(y.ifade(d['liste'] as Map, o)))) {
              final io = Ortam(o)..d[d['ad'] as String] = e;
              sonuc.addAll(_liste(d['govde'] as List, io));
            }
          case 'öğe_çağrı':
            sonuc.addAll(_ogeCagir(d, o));
          case 'içerik':
            // Öğeyi çağıranın alt öğeleri, çağıranın ortamında çizilir.
            final yuva = o?.bulan(_yuva)?.d[_yuva];
            if (yuva is _Yuva) sonuc.addAll(_liste(yuva.cocuklar, yuva.ortam));
          case 'tekrar':
            final n = tydKez(y.ifade(d['sayi'] as Map, o));
            for (final _ in ekranDongusu(Iterable.generate(n))) {
              sonuc.addAll(_liste(d['govde'] as List, o));
            }
          case 'zamanlayıcı':
            final sure = y.ifade(d['sure'] as Map, o);
            // Görünmez öğe: çizici zamanlayıcıyı kurar, süre dolunca blok olay gibi çalışır.
            final govde = d['govde'] as List;
            sonuc.add(SanalOge(
              zamanlayiciOgesi,
              null,
              {'her': d['her'] == true, 'süre': sure is BigInt ? tydCizimSayisi(sure) : sure},
              olaylar: {
                zamanlayiciOlayi: govde.any((x) => (x as Map)['b'] == true)
                    ? () => y.olayB(govde, Ortam(o)) // eşzamansız köprü komutunu bekliyor
                    : () => y.olay(govde, Ortam(o)),
              },
              satir: (d['s'] as int?) ?? 0,
              sira: sonuc.length,
            ));
        }
      } on TydHata catch (h) {
        if (h.satir == 0) h.satir = (d['s'] as int?) ?? 0;
        rethrow;
      }
    }
    return sonuc;
  }

  /// Kendi öğen: girdiler yeni bir ortama bağlanır, öğenin ekran bloğu orada çizilir.
  List<SanalOge> _ogeCagir(Map d, Ortam? o) {
    final ad = d['ad'] as String;
    final t = y.ogeTanimlari[ad];
    if (t == null) throw TydHata('"$ad" diye bir öğe yok.');
    final girdiler = t['girdiler'] as List;
    final arg = [for (final a in d['arg'] as List) y.ifade(a as Map, o)];
    final adli = <String, Object?>{
      for (final e in ((d['adli'] as Map?) ?? const {}).entries)
        e.key as String: y.ifade(e.value as Map, o),
    };
    final ortam = Ortam();
    for (var i = 0; i < girdiler.length; i++) {
      final g = girdiler[i] as Map;
      final gad = g['ad'] as String;
      if (i < arg.length) {
        ortam.d[gad] = arg[i];
      } else if (adli.containsKey(gad)) {
        ortam.d[gad] = adli[gad];
      } else if (g['varsayilan'] != null) {
        ortam.d[gad] = y.ifade(g['varsayilan'] as Map, null);
      } else {
        throw TydHata('"$ad" için "$gad" girdisi verilmedi.');
      }
    }
    ortam.d[_yuva] = _Yuva((d['cocuklar'] as List?) ?? const [], o);
    ekranIzi.add((d['s'] as int?) ?? 0);
    final sonuc = _liste(t['govde'] as List, ortam);
    ekranIzi.removeLast();
    return sonuc;
  }

  SanalOge _oge(Map d, Ortam? o, int sira) {
    final bag = d['bag'] as String?;
    final deger = d.containsKey('deger') ? y.ifade(d['deger'] as Map, o) : null;
    return SanalOge(
      d['ad'] as String,
      deger,
      ayarlar(d['ayarlar'] as List, o),
      // Kapalı ileti kutusunun içi hesaplanmaz (içinde seçili satır gibi daha olmayan şeyler olabilir).
      cocuklar: d['ad'] == 'ileti' && deger != true
          ? const []
          : _liste((d['cocuklar'] as List?) ?? const [], o),
      olaylar: {
        for (final e in ((d['olaylar'] as Map?) ?? const {}).entries)
          e.key as String: (e.value as List).any((x) => (x as Map)['b'] == true)
              ? () => y.olayB(e.value as List, Ortam(o)) // eşzamansız köprü komutunu bekliyor
              : () => y.olay(e.value as List, Ortam(o)),
      },
      bag: bag == null
          ? null
          : (v) => y.program[bag] = d['ad'] == 'giriş' ? tydBag(y.program[bag], v) : v,
      bagAdi: bag,
      satir: (d['s'] as int?) ?? 0,
      sira: sira,
    );
  }
}
