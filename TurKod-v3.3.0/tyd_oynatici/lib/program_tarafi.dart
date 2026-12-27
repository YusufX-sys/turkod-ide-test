// Programın çalıştığı taraf (ayri_program.dart'ın isolate'i): olayları sırayla çalıştırır, her
// birinden sonra ekranı yeniden kurup düz verilere çevirir. Pencere bunları UzakEkran ile çizer
// (sunucu.dart). Python karşılığı: calisma.py _tyd_arayuz_baslat.
import 'dart:async';

import 'cizici.dart';
import 'yorumlayici.dart';

class ProgramTarafi {
  /// Pencereye ileti.
  final void Function(Map<String, Object?>) gonder;

  /// Durdur'a en son kaçıncı kez basıldı ve hangi olaya kadar olanlar duracak.
  final int Function() durdurSayisi, durdurNo;

  /// Verilen işi, sırada bekleyen iletilerden sonra çalıştırır.
  final void Function(void Function()) sonra;
  ProgramTarafi(this.gonder,
      {required this.durdurSayisi, required this.durdurNo, this.sonra = Timer.run});

  EkranKaynagi? kaynak;
  Map<String, SanalOge> _isleyiciler = {};
  final _yazilanlar = <String, String>{};

  /// Bloğunda hata çıkan ya da Durdur ile kesilen zamanlayıcılar (satır): ekrandan çıkıp geri
  /// gelene ya da program yeniden başlayana kadar durur.
  final _durdurulan = <int>{};
  int _gorulen = 0;
  int? _cizilecek;

  /// Program çalışırken arada çağrılır (tydNabiz).
  void nabiz() {
    if (durdurSayisi() != _gorulen) throw const TydDurduruldu();
  }

  void _hata(Object e) {
    final h = e is TydHata ? e : TydHata(tydHataMetni(e));
    gonder({'hata': h.mesaj, 'satır': h.satir == 0 ? tydSatir : h.satir});
  }

  /// Yeni program: en üstteki kod çalışır, sonra ekran kurulur.
  Future<void> kur(int no, FutureOr<EkranKaynagi?> Function() kurucu) async {
    _gorulen = durdurSayisi();
    kaynak = null;
    _isleyiciler = {};
    _yazilanlar.clear();
    _durdurulan.clear();
    _cizilecek = null;
    tydAdim = 0;
    final bas = <String, Object?>{'no': no};
    try {
      final r = kurucu();
      if (r is Future<EkranKaynagi?>) {
        gonder({'no': no, 'sürer': true});
        bas
          ..remove('no')
          ..['bitti'] = no;
        kaynak = await r;
      } else {
        kaynak = r;
      }
      bas['pencere'] = kaynak != null;
    } catch (e) {
      final h = e is TydHata ? e : TydHata(tydHataMetni(e));
      bas
        ..['kurulamadı'] = h.mesaj
        ..['satır'] = h.satir == 0 ? tydSatir : h.satir
        ..['durduruldu'] = e is TydDurduruldu;
      _gorulen = durdurSayisi();
    }
    bas['dosyalar'] = tydDosyalar;
    _ciz(bas);
  }

  /// Pencereden gelen olay ya da bağ. Sıra, gönderilme sırasıdır; biri bitmeden öteki başlamaz.
  void al(Map m) {
    final no = m['no'] as int;
    _gorulen = durdurSayisi();
    if (m['bag'] case final String k) {
      try {
        _bagla(k, m['deger']);
      } catch (e) {
        _hata(e);
      }
      // Kutunun değişince olayı hemen arkadan gelir: ekran ikisi için bir kez kurulur.
      final ilk = _cizilecek == null;
      _cizilecek = no;
      if (ilk) sonra(_bekleyeniCiz);
      return;
    }
    final o = _isleyiciler[m['olay']];
    final f = o?.olaylar[m['ad']];
    final bekleyenCizim = _cizilecek != null;
    _cizilecek = null;
    if (f == null) {                         // yoklama ya da artık ekranda olmayan öğe
      bekleyenCizim ? _ciz({'no': no}) : gonder({'no': no});
      return;
    }
    if (no <= durdurNo()) {
      // Durdur'dan önce sıraya girmişti. Hiçbir şey değişmedi: ekran (belki yine uzun sürecek)
      // baştan hesaplanmaz.
      final yanit = <String, Object?>{'no': no, 'atlandı': true};
      bekleyenCizim ? _ciz(yanit) : gonder(yanit);
      return;
    }
    final zamanlayici = o!.ad == zamanlayiciOgesi;
    final yanit = <String, Object?>{'no': no};
    try {
      final r = f() as Object?;
      if (r is Future) {
        yanit['sürer'] = true;
        r.then((_) => _ciz({'bitti': no}),
            onError: (Object e) => _ciz({'bitti': no, ..._bozuldu(o, zamanlayici, e)}));
      }
    } catch (e) {
      yanit.addAll(_bozuldu(o, zamanlayici, e));
    }
    _gorulen = durdurSayisi();               // Durdur tam iş biterken geldi: ekran yine yenilenir
    _ciz(yanit);
  }

  Map<String, Object?> _bozuldu(SanalOge o, bool zamanlayici, Object e) {
    if (zamanlayici) _durdurulan.add(o.satir);
    if (e is! TydDurduruldu) {
      _hata(e);
      return const {};
    }
    _gorulen = durdurSayisi();
    return {'durduruldu': true, 'zamanlayıcı': zamanlayici};
  }

  void _bekleyeniCiz() {
    final no = _cizilecek;
    _cizilecek = null;
    if (no != null) _ciz({'no': no});
  }

  /// Ekranı kurup yanıtla birlikte gönderir. Kurulamazsa pencerede önceki ekran kalır.
  void _ciz(Map<String, Object?> yanit) {
    final k = kaynak;
    if (k != null) {
      try {
        yanit['ekran'] = _ekran(k);
      } catch (e) {
        final h = e is TydHata
            ? e
            : TydHata(e is TydDurduruldu && e is! TydSureDoldu
                ? 'Ekran hesaplanırken durduruldu; pencerede önceki hâli duruyor.'
                : tydHataMetni(e));
        yanit
          ..['ekran_hatası'] = h.mesaj
          ..['satır'] = h.satir == 0 ? tydSatir : h.satir;
        if (e is TydDurduruldu) {
          yanit['durduruldu'] = true;
          _gorulen = durdurSayisi();
        }
      }
    }
    gonder(yanit);
  }

  // ------------------------------------------------------------------ ekran → düz veri
  Map<String, Object?> _ekran(EkranKaynagi k) {
    tydAdim = 0;
    final isleyiciler = <String, SanalOge>{};
    final duran = <int>{};

    List<Object?> hepsi(List<SanalOge> ogeler, String ust) {
      final sonuc = <Object?>[];
      final sayim = <String, int>{};
      for (final o in ogeler) {
        if (o.ad == zamanlayiciOgesi && _durdurulan.contains(o.satir)) {
          duran.add(o.satir);
          continue;
        }
        final n = sayim[o.yol] = (sayim[o.yol] ?? 0) + 1;
        final yol = '$ust${o.yol}${n > 1 ? '~$n' : ''}';
        isleyiciler[yol] = o;
        tydSatir = o.satir;
        sonuc.add({
          'ad': o.ad,
          'deger': _deger(o),
          'k': yol,
          's': o.satir,
          'ayarlar': {
            for (final e in o.ayarlar.entries)
              if (o.ad != 'tablo' || e.key != 'başlıklar') ..._ayar(e.key, e.value),
          },
          'olaylar': o.olaylar.keys.toList(),
          'bag': o.bag != null,
          'bagAdi': o.bagAdi,
          'yazılan': _yazilanlar[yol],
          'cocuklar': hepsi(o.cocuklar, '$yol/'),
        });
      }
      return sonuc;
    }

    Map<String, Object?> sadeHarita(Map<String, Object?> m) =>
        {for (final e in m.entries) e.key: _sade(e.value)};

    final ayar = sadeHarita(k.pencereAyarlari());
    final veri = {
      'pencere': ayar,
      'ogeler': hepsi(k.ogeler(), ''),
      'tema': {'ad': k.temaAdi, 'ayarlar': sadeHarita(k.temaAyarlari())},
    };
    _durdurulan.retainAll(duran);
    _isleyiciler = isleyiciler;
    return veri;
  }

  Map<String, Object?> _ayar(String ad, Object? x) => switch (x) {
        List() when ad == 'seçenekler' => {ad: [for (final o in x) yaziya(o)]},
        BigInt() when yaziAyarlari.contains(ad) => {ad: '$x'},
        null || num() || String() || bool() || BigInt() => {ad: _sade(x)},
        // Türü de gider: sayı beklenen ayarda "burada liste var" denebilsin (cizici.dart _sayiAyari).
        _ => {ad: _sade(x), '$ad#tür': turAdi(x)},
      };

  Object? _sade(Object? x) => switch (x) {
        null || num() || String() || bool() => x,
        BigInt() => tydCizimSayisi(x),
        _ => yaziya(x),
      };

  Object? _deger(SanalOge o) {
    final d = o.deger;
    switch (o.ad) {
      case 'kaydırıcı' || 'ilerleme':
        if (!tydSayiMi(d)) throw TydHata('${o.ad} bir sayı ister; burada ${turAdi(d)} var.', o.satir);
      case 'seçim':
        final l = o.ayarlar['seçenekler'];
        if (l is! List) throw TydHata('seçenekler bir liste ister; burada ${turAdi(l)} var.', o.satir);
      case 'tablo':
        try {
          final v = tabloVerisi(d, o.ayarlar['başlıklar']);
          return {'basliklar': v.basliklar, 'sayilar': v.sayilar, 'satirlar': v.satirlar};
        } on TydHata catch (h) {
          throw h.satir == 0 ? TydHata(h.mesaj, o.satir) : h;
        }
      case 'giriş':
        return d is BigInt ? d : _sade(d);   // kutu sayı tutuyorsa sayı olarak kalır
    }
    if (d is BigInt) return o.ad == 'kaydırıcı' || o.ad == 'ilerleme' ? d : '$d';
    return _sade(d);
  }

  /// Pencereden gelen yeni değer: seçenek ve gün kendi türüyle saklanır (calisma.py
  /// _tyd_ogeye_baglan).
  void _bagla(String yol, Object? yeni) {
    final o = _isleyiciler[yol], bag = o?.bag;
    if (o == null || bag == null) return;
    if (yeni is String || o.ad == 'kaydırıcı') _yazilanlar[yol] = yaziya(yeni);
    final eski = o.deger;
    if (o.ad == 'seçim') {
      for (final x in o.ayarlar['seçenekler'] as List) {
        if (yaziya(x) == yeni) return bag(x);
      }
      return;
    }
    if (o.ad == 'tarih_seç' && eski is TydSirali && eski.turAdi == 'zaman') {
      final gun = tarihCoz('$yeni');
      if (gun == null) return;
      final g = DateTime.utc(eski.uye('yıl') as int, eski.uye('ay') as int, eski.uye('gün') as int);
      return bag((eski.uye('ekle') as TydYerlesik).f([gun.difference(g).inDays]));
    }
    bag(yeni);
  }
}
