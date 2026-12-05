// TYD'nin hazır kitaplıklarının Dart karşılığı: kullan dosya ve kullan tarih.
//
// Python karşılığıyla (turkod_ide/tyd/kitaplik/standart.py) aynı adları, aynı davranışı ve
// aynı hata iletilerini taşır; böylece bu kitaplıkları kullanan programlar TYD oynatıcıda ve
// EXE'de Python'suz çalışır. dart:io kullanır: yalnızca masaüstü (Windows, Linux, macOS).
// internet ve veritabanı Python'da kalır (birlestir.py DART_ALANLARI).
//
// Göreli dosya yolları programın çalıştığı klasöre göredir.
import 'dart:convert';
import 'dart:io';

import 'yorumlayici.dart';

/// Masaüstü girişleri (oynatıcı main.dart, EXE) program başlamadan önce çağırır.
void tydHazirKitapliklariKur() {
  tydAlanlar['dosya'] = () => _Dosya();
  tydAlanlar['tarih'] = () => _Tarih();
}

TydYerlesik _y(String ad, int enAz, int? enCok, Yerlesik f, [List<String> adlar = const []]) =>
    TydYerlesik(ad, enAz, enCok, f, adlar: adlar);

String _tirnakli(Object? x) => x is String ? '"$x"' : yaziya(x);

num _sayi(Object? x, String ad) {
  if (x is bool || x is! num) throw TydHata('"$ad" bir sayı olmalı; burada "${yaziya(x)}" var.');
  return x;
}

/// Seçimli girdi: verilmemişse (tydYok ya da eksik) varsayılan.
Object? _sec(List<Object?> a, int i, Object? varsayilan) =>
    i < a.length && !identical(a[i], tydYok) ? a[i] : varsayilan;

// ------------------------------------------------------------------ kayıt
/// JSON nesnesi: alanlarına noktayla ulaşılır (kişi.ad).
class Kayit extends TydNesne {
  final Map<String, Object?> a;
  Kayit(Map<String, Object?> alanlar) : a = Map.of(alanlar);

  @override
  String get turAdi => 'kayıt';

  @override
  Object? uye(String ad) {
    switch (ad) {
      case 'öğe':
        return _y(ad, 1, 1, (g) {
          final k = g[0];
          if (k is int) {
            final degerler = a.values.toList();
            if (k < 1 || k > degerler.length) {
              throw TydHata('Kayıtta $k. değer yok, ${degerler.length} değer var.');
            }
            return degerler[k - 1];
          }
          return _alan(yaziya(k));
        });
      case 'anahtarlar':
        return _y(ad, 0, 0, (g) => a.keys.toList());
    }
    return _alan(ad);
  }

  Object? _alan(String ad) {
    if (a.containsKey(ad)) return a[ad];
    throw TydHata('Bu kayıtta "$ad" yok; olanlar: ${a.isEmpty ? '(boş)' : a.keys.join(', ')}.');
  }

  @override
  void ata(String ad, Object? deger) => a[ad] = deger;

  @override
  bool operator ==(Object other) {
    if (other is! Kayit || other.a.length != a.length) return false;
    for (final e in a.entries) {
      if (!other.a.containsKey(e.key) || !esit(e.value, other.a[e.key])) return false;
    }
    return true;
  }

  @override
  int get hashCode => Object.hashAll(a.keys);

  @override
  String toString() =>
      'kayıt(${a.entries.map((e) => '${e.key}: ${_tirnakli(e.value)}').join(', ')})';
}

/// JSON → TYD değeri: nesneler kayıt, diziler liste olur.
Object? _tydDen(Object? x) {
  if (x is Map) return Kayit({for (final e in x.entries) e.key as String: _tydDen(e.value)});
  if (x is List) return [for (final e in x) _tydDen(e)];
  return x;
}

Object? _jsonE(Object? x) {
  if (x is Kayit) return {for (final e in x.a.entries) e.key: _jsonE(e.value)};
  if (x is List) return [for (final e in x) _jsonE(e)];
  if (x is Zaman) return x.toString();
  if (x == null || x is String || x is num || x is bool) return x;
  return yaziya(x);
}

// ------------------------------------------------------------------ dosya
/// Python'un yazı kipi gibi: Windows'ta satır sonları \r\n yazılır, okurken \n olur.
String _yazilacak(String s) => Platform.isWindows ? s.replaceAll('\n', '\r\n') : s;

String _okunan(String s) {
  if (s.startsWith('﻿')) s = s.substring(1);
  return s.replaceAll('\r\n', '\n').replaceAll('\r', '\n');
}

class _Dosya extends TydNesne {
  @override
  String get turAdi => 'dosya kitaplığı';

  static void _var(String yol) {
    final tur = FileSystemEntity.typeSync(yol);
    if (tur == FileSystemEntityType.notFound) {
      throw TydHata('"$yol" diye bir dosya bulamadım. Adını ve klasörünü kontrol et.');
    }
    if (tur == FileSystemEntityType.directory) throw TydHata('"$yol" bir klasör, dosya değil.');
  }

  static String _oku(String yol) {
    _var(yol);
    try {
      return _okunan(utf8.decode(File(yol).readAsBytesSync()));
    } on FormatException {
      throw TydHata('"$yol" bir yazı dosyası değil (UTF-8 olarak okunamadı).');
    }
  }

  static T _io<T>(String yol, T Function() f) {
    try {
      return f();
    } on FileSystemException catch (e) {
      throw TydHata('"$yol" ile çalışılamadı: ${e.osError?.message ?? e.message}');
    }
  }

  @override
  Object? uye(String ad) {
    switch (ad) {
      case 'oku':
        return _y(ad, 1, 1, (a) => _oku(yaziya(a[0])));
      case 'satırlar':
        return _y(ad, 1, 1, (a) {
          final s = _oku(yaziya(a[0]));
          if (s.isEmpty) return <Object?>[];
          final l = s.split('\n');
          if (l.last.isEmpty) l.removeLast();
          return l;
        });
      case 'yaz':
        return _y(ad, 2, 2, (a) {
          final yol = yaziya(a[0]);
          _io(yol, () => File(yol).writeAsStringSync(_yazilacak(yaziya(a[1]))));
          return null;
        });
      case 'ekle':
        return _y(ad, 2, 2, (a) {
          final yol = yaziya(a[0]);
          var bas = '';
          final f = File(yol);
          if (f.existsSync() && f.lengthSync() > 0) {
            final r = f.openSync();
            try {
              r.setPositionSync(f.lengthSync() - 1);
              if (r.readByteSync() != 10) bas = '\n'; // yaz ile yazılan son satır \n ile bitmiyordu
            } finally {
              r.closeSync();
            }
          }
          _io(yol, () => f.writeAsStringSync(_yazilacak('$bas${yaziya(a[1])}\n'),
              mode: FileMode.append));
          return null;
        });
      case 'var_mı':
        return _y(ad, 1, 1,
            (a) => FileSystemEntity.typeSync(yaziya(a[0])) != FileSystemEntityType.notFound);
      case 'sil':
        return _y(ad, 1, 1, (a) {
          final yol = yaziya(a[0]);
          _var(yol);
          _io(yol, () => File(yol).deleteSync());
          return null;
        });
      case 'klasör_yap':
        return _y(ad, 1, 1, (a) {
          final yol = yaziya(a[0]);
          _io(yol, () => Directory(yol).createSync(recursive: true));
          return null;
        });
      case 'içindekiler':
        return _y(ad, 0, 1, (a) {
          final klasor = yaziya(_sec(a, 0, '.'));
          final d = Directory(klasor);
          if (!d.existsSync()) throw TydHata('"$klasor" diye bir klasör bulamadım.');
          final adlar = [
            for (final e in d.listSync(followLinks: false))
              e.path.substring(e.path.lastIndexOf(Platform.pathSeparator) + 1)
          ];
          adlar.sort((x, y) => x.toLowerCase().compareTo(y.toLowerCase()));
          return adlar;
        });
      case 'kaydet':
        return _y(ad, 2, 2, (a) {
          final yol = yaziya(a[0]);
          final metin = const JsonEncoder.withIndent('  ').convert(_jsonE(a[1]));
          _io(yol, () => File(yol).writeAsStringSync(_yazilacak(metin)));
          return null;
        });
      case 'yükle':
        return _y(ad, 1, 1, (a) {
          final yol = yaziya(a[0]);
          final metin = _oku(yol);
          try {
            return _tydDen(jsonDecode(metin));
          } on FormatException {
            throw TydHata('"$yol" kaydet ile saklanmış bir dosyaya benzemiyor.');
          }
        });
    }
    throw TydHata('dosya kitaplığında "$ad" diye bir şey yok.');
  }
}

// ------------------------------------------------------------------ tarih
const _gunler = ['Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi', 'Pazar'];
const _aylar = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos',
  'Eylül', 'Ekim', 'Kasım', 'Aralık'];

String _iki(int n) => n.toString().padLeft(2, '0');

/// Bir gün ve saat (saat dilimsiz: Python'daki gibi yaz saati kayması olmadan hesaplanır;
/// bu yüzden alanlar DateTime.utc içinde tutulur).
class Zaman extends TydNesne {
  final DateTime d;
  Zaman(this.d);

  @override
  String get turAdi => 'zaman';

  Zaman _diger(Object? o) {
    if (o is! Zaman) throw TydHata('Karşılaştırmak için bir tarih ver (ör. tarih.bugün()).');
    return o;
  }

  @override
  Object? uye(String ad) {
    switch (ad) {
      case 'yıl':
        return d.year;
      case 'ay':
        return d.month;
      case 'gün':
        return d.day;
      case 'saat':
        return d.hour;
      case 'dakika':
        return d.minute;
      case 'saniye':
        return d.second;
      case 'haftanın_günü':
        return d.weekday;
      case 'gün_adı':
        return _gunler[d.weekday - 1];
      case 'ay_adı':
        return _aylar[d.month - 1];
      case 'ekle':
        return _y(ad, 0, 5, (a) {
          num g(int i, String n) => _sayi(_sec(a, i, 0), n);
          final saniye = g(0, 'gün') * 86400 + g(1, 'hafta') * 604800 + g(2, 'saat') * 3600 +
              g(3, 'dakika') * 60 + g(4, 'saniye');
          return Zaman(d.add(Duration(microseconds: (saniye * 1000000).round())));
        }, const ['gün', 'hafta', 'saat', 'dakika', 'saniye']);
      case 'gün_farkı':
        return _y(ad, 1, 1, (a) {
          final o = _diger(a[0]).d;
          return DateTime.utc(o.year, o.month, o.day)
              .difference(DateTime.utc(d.year, d.month, d.day))
              .inDays;
        });
      case 'saniye_farkı':
        return _y(ad, 1, 1, (a) {
          final us = _diger(a[0]).d.difference(d).inMicroseconds;
          return (us / 1000).round() / 1000;
        });
      case 'önce_mi':
        return _y(ad, 1, 1, (a) => d.isBefore(_diger(a[0]).d));
      case 'uzun':
        return _y(ad, 0, 0, (a) => '${d.day} ${_aylar[d.month - 1]} ${d.year} ${_gunler[d.weekday - 1]}');
      case 'saat_yazısı':
        return _y(ad, 0, 0, (a) => '${_iki(d.hour)}:${_iki(d.minute)}');
    }
    throw TydHata('zaman türünde "$ad" diye bir şey yok.');
  }

  @override
  void ata(String ad, Object? deger) => throw TydHata('Bir tarihin "$ad" değeri değiştirilemez; '
      'yenisi için ekle(...) ya da tarih.oluştur(...) kullan.');

  @override
  bool operator ==(Object other) => other is Zaman && other.d == d;

  @override
  int get hashCode => d.hashCode;

  @override
  String toString() {
    final gun = '${_iki(d.day)}.${_iki(d.month)}.${d.year}';
    if (d.hour == 0 && d.minute == 0 && d.second == 0) return gun;
    return '$gun ${_iki(d.hour)}:${_iki(d.minute)}';
  }
}

/// Alanlardan tarih; geçersizse (31 Şubat, 25. saat ...) null.
DateTime? _kur(int yil, int ay, int gun, [int saat = 0, int dakika = 0, int saniye = 0]) {
  if (yil < 1 || yil > 9999) return null;
  final t = DateTime.utc(yil, ay, gun, saat, dakika, saniye);
  if (t.year != yil || t.month != ay || t.day != gun || t.hour != saat || t.minute != dakika ||
      t.second != saniye) {
    return null;
  }
  return t;
}

DateTime _simdi() {
  final n = DateTime.now();
  return DateTime.utc(n.year, n.month, n.day, n.hour, n.minute, n.second);
}

/// tarih.oku'nun tanıdığı biçimler (Python: %d.%m.%Y %H:%M:%S ...): (desen, alan sırası).
final _bicimler = <(RegExp, List<String>)>[
  (RegExp(r'^(\d{1,2})\.(\d{1,2})\.(\d{4}) (\d{1,2}):(\d{1,2}):(\d{1,2})$'), ['g', 'a', 'y', 's', 'd', 'n']),
  (RegExp(r'^(\d{1,2})\.(\d{1,2})\.(\d{4}) (\d{1,2}):(\d{1,2})$'), ['g', 'a', 'y', 's', 'd']),
  (RegExp(r'^(\d{1,2})\.(\d{1,2})\.(\d{4})$'), ['g', 'a', 'y']),
  (RegExp(r'^(\d{1,2})/(\d{1,2})/(\d{4})$'), ['g', 'a', 'y']),
  (RegExp(r'^(\d{4})-(\d{1,2})-(\d{1,2})[ T](\d{1,2}):(\d{1,2}):(\d{1,2})$'), ['y', 'a', 'g', 's', 'd', 'n']),
  (RegExp(r'^(\d{4})-(\d{1,2})-(\d{1,2}) (\d{1,2}):(\d{1,2})$'), ['y', 'a', 'g', 's', 'd']),
  (RegExp(r'^(\d{4})-(\d{1,2})-(\d{1,2})$'), ['y', 'a', 'g']),
  (RegExp(r'^(\d{1,2}):(\d{1,2})$'), ['s', 'd']),
];

class _Tarih extends TydNesne {
  @override
  String get turAdi => 'tarih kitaplığı';

  @override
  Object? uye(String ad) {
    switch (ad) {
      case 'şimdi':
        return _y(ad, 0, 0, (a) => Zaman(_simdi()));
      case 'bugün':
        return _y(ad, 0, 0, (a) {
          final n = _simdi();
          return Zaman(DateTime.utc(n.year, n.month, n.day));
        });
      case 'oluştur':
        return _y(ad, 3, 6, (a) {
          const adlar = ['yıl', 'ay', 'gün', 'saat', 'dakika', 'saniye'];
          final v = [for (var i = 0; i < 6; i++) _sayi(_sec(a, i, 0), adlar[i]).toInt()];
          return Zaman(_kur(v[0], v[1], v[2], v[3], v[4], v[5]) ??
              (throw TydHata('${yaziya(a[2])}.${yaziya(a[1])}.${yaziya(a[0])} diye bir tarih yok.')));
        }, const ['yıl', 'ay', 'gün', 'saat', 'dakika', 'saniye']);
      case 'oku':
        return _y(ad, 1, 1, (a) {
          final s = yaziya(a[0]).trim();
          for (final (desen, sira) in _bicimler) {
            final m = desen.firstMatch(s);
            if (m == null) continue;
            final v = {for (var i = 0; i < sira.length; i++) sira[i]: int.parse(m.group(i + 1)!)};
            final bugun = _simdi();
            final t = sira.contains('y')
                ? _kur(v['y']!, v['a']!, v['g']!, v['s'] ?? 0, v['d'] ?? 0, v['n'] ?? 0)
                : _kur(bugun.year, bugun.month, bugun.day, v['s']!, v['d']!);
            if (t != null) return Zaman(t);
          }
          throw TydHata('"$s" bir tarih olarak okunamadı; şöyle yaz: "03.12.2026" '
              'ya da "03.12.2026 14:30".');
        });
      case 'bekle':
        return _y(ad, 1, 1, (a) {
          final s = _sayi(a[0], 'saniye');
          if (s < 0) throw TydHata('Eksi saniye beklenemez.');
          sleep(Duration(microseconds: (s * 1000000).round()));
          return null;
        });
    }
    throw TydHata('tarih kitaplığında "$ad" diye bir şey yok.');
  }
}
