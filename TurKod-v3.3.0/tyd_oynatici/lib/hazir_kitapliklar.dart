// TYD'nin hazır kitaplıklarının Dart karşılığı: kullan dosya, tarih, veritabanı ve internet.
//
// Python karşılığıyla (turkod_ide/tyd/kitaplik/standart.py) aynı adları, aynı davranışı ve
// aynı hata iletilerini taşır; böylece bu kitaplıkları kullanan programlar TYD oynatıcıda ve
// EXE'de Python'suz çalışır. dart:io kullanır: yalnızca masaüstü (Windows, Linux, macOS).
// internet'in anlamı yorumlayici.dart TydInternet'te (web'de de çalışır); burada yalnızca isteği
// dart:io HttpClient ile gönderen yol kurulur. veritabanı SQLite'a dart:ffi ile
// bağlanır (ek paket yok): Windows'ta programın yanındaki sqlite3.dll ya da Windows'un
// winsqlite3.dll'i, Linux'ta libsqlite3.so.0, macOS'ta sistemin libsqlite3.dylib'i.
//
// Göreli dosya yolları programın çalıştığı klasöre göredir.
import 'dart:async';
import 'dart:convert';
import 'dart:ffi';
import 'dart:io';
import 'dart:typed_data';

import 'yorumlayici.dart';

/// Masaüstü girişleri (oynatıcı main.dart, EXE) program başlamadan önce çağırır.
void tydHazirKitapliklariKur() {
  tydAlanlar['dosya'] = () => _Dosya();
  tydAlanlar['tarih'] = () => _Tarih();
  tydAlanlar['veritabanı'] = () => _VeritabaniAlani();
  tydAlanlar['internet'] = () => TydInternet();
  tydInternetIstegi = _internetIstegi;
  tydInternetDosyaYazici = _internetDosyaYaz;
}

// ------------------------------------------------------------------ internet
/// kullan internet'in masaüstü yolu: isteği dart:io HttpClient gönderir. Zaman sınırı Python'daki
/// gibi her adım için (bağlanma, cevap, her parça) ayrı sayılır.
Future<TydInternetYaniti> _internetIstegi(String adres, List<int>? veri, Duration sure) async {
  final istemci = HttpClient()
    ..connectionTimeout = sure
    ..userAgent = 'TurKod-TYD/1.0';
  try {
    final uri = Uri.parse(adres);
    final istek = await (veri == null ? istemci.getUrl(uri) : istemci.postUrl(uri)).timeout(sure);
    if (veri != null) {
      istek.headers.set(HttpHeaders.contentTypeHeader, 'application/json; charset=utf-8');
      istek.contentLength = veri.length;
      istek.add(veri);
    }
    final yanit = await istek.close().timeout(sure);
    final govde = BytesBuilder(copy: false);
    await for (final parca in yanit.timeout(sure)) {
      govde.add(parca);
    }
    return TydInternetYaniti(
        yanit.statusCode, govde.takeBytes(), yanit.headers.value(HttpHeaders.contentTypeHeader));
  } on TimeoutException {
    throw TydInternetSorunu('zaman');
  } on SocketException catch (e) {
    final ileti = '${e.message} ${e.osError?.message ?? ''}'.toLowerCase();
    throw TydInternetSorunu(ileti.contains('timed out') ? 'zaman' : 'bağlantı');
  } on IOException {
    throw TydInternetSorunu('bağlantı');           // HttpException, TlsException ...
  } on FormatException {
    throw TydInternetSorunu('bağlantı');
  } on ArgumentError {
    throw TydInternetSorunu('bağlantı');           // adreste site adı yok (http://)
  } finally {
    istemci.close(force: true);
  }
}

void _internetDosyaYaz(String dosya, List<int> veri) {
  try {
    File(dosya).writeAsBytesSync(veri);
  } on FileSystemException {
    throw TydHata('"$dosya" dosyasına yazılamadı. Klasörü var mı, adı doğru mu?');
  }
}

TydYerlesik _y(String ad, int enAz, int? enCok, Yerlesik f, [List<String> adlar = const []]) =>
    TydYerlesik(ad, enAz, enCok, f, adlar: adlar);

num _sayi(Object? x, String ad) {
  if (x is BigInt) throw TydHata('Sayı çok büyük; hesaplanamadı.');
  if (x is bool || x is! num) throw TydHata('"$ad" bir sayı olmalı; burada "${yaziya(x)}" var.');
  return x;
}

/// Seçimli girdi: verilmemişse (tydYok ya da eksik) varsayılan.
Object? _sec(List<Object?> a, int i, Object? varsayilan) =>
    i < a.length && !identical(a[i], tydYok) ? a[i] : varsayilan;

// ------------------------------------------------------------------ kayıt
// Kayit (JSON nesnesi, veritabanı satırı) ve JSON ↔ TYD dönüşümü yorumlayici.dart'ta: internet
// kitaplığı web sayfasında da aynısını kullanır.
Object? _tydDen(Object? x) => tydJsondan(x);

Object? _jsonE(Object? x, [bool isaretli = true]) => tydJsona(x, isaretli);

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
          final l = List<Object?>.of(s.split('\n'));
          if (l.last == '') l.removeLast();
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
          final metin = tydJsonYaz(_jsonE(a[1]), girinti: '  ');
          _io(yol, () => File(yol).writeAsStringSync(_yazilacak(metin)));
          return null;
        });
      case 'yükle':
        return _y(ad, 1, 1, (a) {
          final yol = yaziya(a[0]);
          final metin = _oku(yol);
          try {
            return _tydDen(tydJsonOku(metin));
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
class Zaman extends TydSirali {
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
  int compareTo(Object? diger) => d.compareTo((diger as Zaman).d);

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
          var kalan = Duration(microseconds: (s * 1000000).round());
          final gecen = Stopwatch()..start();
          // Pencereli programda azar azar beklenir: Durdur beklemeyi de keser.
          while (tydNabiz != null && kalan - gecen.elapsed > const Duration(milliseconds: 20)) {
            sleep(const Duration(milliseconds: 20));
            tydNabiz!();
          }
          kalan -= gecen.elapsed;
          if (kalan > Duration.zero) sleep(kalan);
          return null;
        });
    }
    throw TydHata('tarih kitaplığında "$ad" diye bir şey yok.');
  }
}

// ------------------------------------------------------------------ veritabanı
typedef _P = Pointer<Void>;

/// SQLite'ın C işlevleri (yalnızca veritabanı.aç çağrılınca yüklenir).
class _Sqlite {
  final DynamicLibrary k;
  _Sqlite(this.k);

  late final open = k.lookupFunction<Int32 Function(_P, _P, Int32, _P), int Function(_P, _P, int, _P)>(
      'sqlite3_open_v2');
  late final close = k.lookupFunction<Int32 Function(_P), int Function(_P)>('sqlite3_close_v2');
  late final errmsg = k.lookupFunction<_P Function(_P), _P Function(_P)>('sqlite3_errmsg');
  late final prepare = k.lookupFunction<Int32 Function(_P, _P, Int32, _P, _P),
      int Function(_P, _P, int, _P, _P)>('sqlite3_prepare_v2');
  late final paramCount =
      k.lookupFunction<Int32 Function(_P), int Function(_P)>('sqlite3_bind_parameter_count');
  late final bindNull = k.lookupFunction<Int32 Function(_P, Int32), int Function(_P, int)>(
      'sqlite3_bind_null');
  late final bindInt = k.lookupFunction<Int32 Function(_P, Int32, Int64), int Function(_P, int, int)>(
      'sqlite3_bind_int64');
  late final bindDouble = k.lookupFunction<Int32 Function(_P, Int32, Double),
      int Function(_P, int, double)>('sqlite3_bind_double');
  late final bindText = k.lookupFunction<Int32 Function(_P, Int32, _P, Int32, IntPtr),
      int Function(_P, int, _P, int, int)>('sqlite3_bind_text');
  late final step = k.lookupFunction<Int32 Function(_P), int Function(_P)>('sqlite3_step');
  late final columnCount =
      k.lookupFunction<Int32 Function(_P), int Function(_P)>('sqlite3_column_count');
  late final columnName =
      k.lookupFunction<_P Function(_P, Int32), _P Function(_P, int)>('sqlite3_column_name');
  late final columnType =
      k.lookupFunction<Int32 Function(_P, Int32), int Function(_P, int)>('sqlite3_column_type');
  late final columnInt =
      k.lookupFunction<Int64 Function(_P, Int32), int Function(_P, int)>('sqlite3_column_int64');
  late final columnDouble = k.lookupFunction<Double Function(_P, Int32), double Function(_P, int)>(
      'sqlite3_column_double');
  late final columnText =
      k.lookupFunction<_P Function(_P, Int32), _P Function(_P, int)>('sqlite3_column_text');
  late final columnBytes =
      k.lookupFunction<Int32 Function(_P, Int32), int Function(_P, int)>('sqlite3_column_bytes');
  late final finalize = k.lookupFunction<Int32 Function(_P), int Function(_P)>('sqlite3_finalize');

  static _Sqlite? _tek;
  static _Sqlite yukle() {
    if (_tek != null) return _tek!;
    final adaylar = Platform.isWindows
        ? [
            '${File(Platform.resolvedExecutable).parent.path}${Platform.pathSeparator}sqlite3.dll',
            'sqlite3.dll',
            'winsqlite3.dll',
          ]
        : Platform.isMacOS
            ? ['libsqlite3.dylib', '/usr/lib/libsqlite3.dylib']
            : ['libsqlite3.so.0', 'libsqlite3.so'];
    for (final a in adaylar) {
      try {
        return _tek = _Sqlite(DynamicLibrary.open(a));
      } on ArgumentError {
        continue;
      }
    }
    throw TydHata(Platform.isLinux
        ? 'SQLite bu bilgisayarda yok; kurmak için: sudo apt install libsqlite3-0'
        : 'SQLite bu bilgisayarda bulunamadı.');
  }
}

typedef _AyirC = _P Function(IntPtr);
typedef _BirakC = Void Function(_P);
final DynamicLibrary _bellek =
    Platform.isWindows ? DynamicLibrary.open('ole32.dll') : DynamicLibrary.process();
final _ayir = _bellek.lookupFunction<_AyirC, _P Function(int)>(
    Platform.isWindows ? 'CoTaskMemAlloc' : 'malloc');
final _birak = _bellek.lookupFunction<_BirakC, void Function(_P)>(
    Platform.isWindows ? 'CoTaskMemFree' : 'free');

/// Sonu 0 olan UTF-8 yazı; bırakmak çağıranın işi.
(_P, int) _cYazi(String s) {
  final b = utf8.encode(s);
  final p = _ayir(b.length + 1);
  p.cast<Uint8>().asTypedList(b.length + 1)
    ..setAll(0, b)
    ..[b.length] = 0;
  return (p, b.length);
}

String _cOku(_P p, [int? uzunluk]) {
  if (p.address == 0) return '';
  final b = p.cast<Uint8>();
  var n = uzunluk ?? 0;
  if (uzunluk == null) {
    while (b[n] != 0) {
      n++;
    }
  }
  return utf8.decode(b.asTypedList(n), allowMalformed: true);
}

const _sqlCeviri = [
  ('no such table: ', '"{}" diye bir tablo yok; önce CREATE TABLE ile kur.'),
  ('no such column: ', '"{}" diye bir sütun yok.'),
  ('UNIQUE constraint failed: ', 'Bu değer zaten var ({}); aynısı iki kez eklenemez.'),
  ('table ', 'Tablo zaten var: {}. Yalnızca yoksa kurmak için: CREATE TABLE IF NOT EXISTS ...'),
  ('near ', 'SQL cümlesinde yazım yanlışı var, şuranın yakınında: {}'),
];

/// SQLite'ın İngilizce iletisi → Python karşılığıyla (standart.py _sql_hatasi) aynı Türkçe ileti.
String _sqlHatasi(String ileti) {
  for (final (bas, tr) in _sqlCeviri) {
    if (!ileti.startsWith(bas)) continue;
    var kalan = ileti.substring(bas.length);
    if (bas == 'table ') kalan = kalan.replaceAll(' already exists', '');
    if (bas == 'near ') kalan = kalan.replaceAll(': syntax error', '');
    return tr.replaceAll('{}', kalan);
  }
  return 'Veritabanı hatası: $ileti';
}

class _VeritabaniAlani extends TydNesne {
  @override
  String get turAdi => 'veritabanı kitaplığı';

  @override
  Object? uye(String ad) {
    if (ad == 'aç') return _y(ad, 1, 1, (a) => _Veritabani(yaziya(a[0])));
    throw TydHata('veritabanı kitaplığında "$ad" diye bir şey yok.');
  }
}

/// SQLite veritabanı dosyası. Satırlar kayıt olarak gelir (satır.ad).
class _Veritabani extends TydNesne {
  final String yol;
  final _Sqlite s = _Sqlite.yukle();
  _P _b = nullptr;

  _Veritabani(this.yol) {
    final (ad, _) = _cYazi(yol);
    final tutucu = _ayir(sizeOf<IntPtr>());
    try {
      final sonuc = s.open(ad, tutucu, 6, nullptr); // OKU_YAZ | OLUŞTUR
      _b = tutucu.cast<_P>().value;
      if (sonuc != 0) {
        if (_b.address != 0) s.close(_b);
        _b = nullptr;
        throw TydHata('"$yol" veritabanı açılamadı.');
      }
    } finally {
      _birak(ad);
      _birak(tutucu);
    }
  }

  @override
  String get turAdi => 'veritabanı';

  @override
  String toString() => 'veritabanı("$yol")';

  /// SQL'i çalıştırır; satırlar (sütun adı → değer) döner.
  List<Kayit> _calistir(Object? sql, List<Object?> degerler) {
    if (_b.address == 0) {
      throw TydHata('Veritabanı kapatıldı; yeniden açmak için veritabanı.aç(...).');
    }
    final ayrilan = <_P>[];
    final (metin, uzunluk) = _cYazi(yaziya(sql));
    ayrilan.add(metin);
    final tutucu = _ayir(sizeOf<IntPtr>());
    ayrilan.add(tutucu);
    _P komut = nullptr;
    try {
      if (s.prepare(_b, metin, uzunluk, tutucu, nullptr) != 0) {
        throw TydHata(_sqlHatasi(_cOku(s.errmsg(_b))));
      }
      komut = tutucu.cast<_P>().value;
      if (komut.address == 0) return [];
      if (s.paramCount(komut) != degerler.length) {
        throw TydHata('? sayısı ile verilen değer sayısı tutmuyor.');
      }
      for (var i = 0; i < degerler.length; i++) {
        final d = degerler[i];
        final sira = i + 1;
        if (d == null) {
          s.bindNull(komut, sira);
        } else if (d is bool) {
          s.bindInt(komut, sira, d ? 1 : 0);
        } else if (d is int) {
          s.bindInt(komut, sira, d);
        } else if (d is BigInt) {
          if (!d.isValidInt) {
            throw TydHata('Bu sayı veritabanı için çok büyük; yazı olarak sakla: yazıya(sayı).');
          }
          s.bindInt(komut, sira, d.toInt());
        } else if (d is double) {
          s.bindDouble(komut, sira, d);
        } else {
          // Tarih yazısıyla; liste, sözlük, kayıt ... düz JSON yazısı olarak (Python'daki gibi).
          final yazi = d is String
              ? d
              : d is Zaman
                  ? d.toString()
                  : tydJsonYaz(_jsonE(d, false));
          final (p, n) = _cYazi(yazi);
          ayrilan.add(p);
          s.bindText(komut, sira, p, n, 0); // SQLITE_STATIC: yazı adım bitene dek yerinde
        }
      }
      final satirlar = <Kayit>[];
      while (true) {
        final r = s.step(komut);
        if (r == 101) break; // SQLITE_DONE
        if (r != 100) throw TydHata(_sqlHatasi(_cOku(s.errmsg(_b))));
        final satir = <String, Object?>{};
        for (var i = 0; i < s.columnCount(komut); i++) {
          satir[_cOku(s.columnName(komut, i))] = switch (s.columnType(komut, i)) {
            1 => tydDisaridan(s.columnInt(komut, i)),
            2 => s.columnDouble(komut, i),
            5 => null,
            _ => _cOku(s.columnText(komut, i), s.columnBytes(komut, i)),
          };
        }
        satirlar.add(Kayit(satir));
      }
      return satirlar;
    } finally {
      if (komut.address != 0) s.finalize(komut);
      for (final p in ayrilan) {
        _birak(p);
      }
    }
  }

  static const _degerTablosu =
      'CREATE TABLE IF NOT EXISTS _tyd_degerler (ad TEXT PRIMARY KEY, deger TEXT)';

  @override
  Object? uye(String ad) {
    switch (ad) {
      case 'çalıştır':
        return _y(ad, 1, null, (a) {
          _calistir(a[0], a.sublist(1));
          return null;
        });
      case 'sorgula':
        return _y(ad, 1, null, (a) => _calistir(a[0], a.sublist(1)));
      case 'ilk':
        return _y(ad, 1, null, (a) {
          final satirlar = _calistir(a[0], a.sublist(1));
          return satirlar.isEmpty ? null : satirlar.first;
        });
      case 'tablolar':
        return _y(ad, 0, 0, (a) => [
              for (final k in _calistir(
                  "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' "
                  "AND name != '_tyd_degerler' ORDER BY name",
                  const []))
                k.a['name'],
            ]);
      case 'kaydet':
        return _y(ad, 2, 2, (a) {
          _calistir(_degerTablosu, const []);
          _calistir('INSERT OR REPLACE INTO _tyd_degerler VALUES (?, ?)',
              [yaziya(a[0]), tydJsonYaz(_jsonE(a[1]))]);
          return null;
        });
      case 'al':
        return _y(ad, 1, 2, (a) {
          _calistir(_degerTablosu, const []);
          final satir =
              _calistir('SELECT deger FROM _tyd_degerler WHERE ad = ?', [yaziya(a[0])]);
          if (satir.isEmpty) return _sec(a, 1, null);
          return _tydDen(tydJsonOku(satir.first.a['deger'] as String));
        });
      case 'kapat':
        return _y(ad, 0, 0, (a) {
          if (_b.address != 0) {
            s.close(_b);
            _b = nullptr;
          }
          return null;
        });
    }
    throw TydHata('veritabanında "$ad" diye bir şey yok.');
  }
}
