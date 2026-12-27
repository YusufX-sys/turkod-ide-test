// Köprünün C karşılığı (`c "kitaplık"`): EXE'ye derlenmiş TYD programı C (ve C ile dışa açılan
// C++, Rust, Go, Zig ...) kitaplıklarının işlevlerini dart:ffi ile çağırır. Üretilen kod
// (turkod_ide/tyd/dart_uretici.py) her işlev için türü belli bir bağlama yazar; bu dosya
// kitaplığı bulur, TYD değerlerini C türlerine çevirir ve yazılar için bellek ayırır.
// Yalnızca dart: kitaplıklarını kullanır (yeni paket gerekmez). Web sayfasında kullanılmaz.
import 'dart:convert';
import 'dart:ffi';
import 'dart:io';

import 'yorumlayici.dart';

/// C göstericisi: TYD'de yalnızca taşınır, başka bir C işlevine verilir.
class TydCAdres {
  final Pointer<Void> p;
  TydCAdres(this.p);
  @override
  bool operator ==(Object other) => other is TydCAdres && other.p.address == p.address;
  @override
  int get hashCode => p.address.hashCode;
  @override
  String toString() => 'adres(0x${p.address.toRadixString(16)})';
}

List<String> _dosyaAdlari(String ad) {
  final k = ad.toLowerCase();
  if (k.endsWith('.dll') || k.endsWith('.so') || k.endsWith('.dylib') || k.contains('.so.')) {
    return [ad];
  }
  final ayrac = ad.lastIndexOf(RegExp(r'[\\/]'));
  final taban = ayrac < 0 ? '' : ad.substring(0, ayrac + 1);
  final kok = ayrac < 0 ? ad : ad.substring(ayrac + 1);
  if (Platform.isWindows) return ['$taban$kok.dll', '${taban}lib$kok.dll'];
  if (Platform.isMacOS) return ['${taban}lib$kok.dylib', '$taban$kok.dylib'];
  return ['${taban}lib$kok.so', '$taban$kok.so'];
}

/// Kitaplığı açar: önce programın (EXE'nin) klasöründe, çalışma klasöründe ve köprünün
/// klasöründe (derlendiği bilgisayarda), sonra sistemde arar.
DynamicLibrary tydCKitaplikAc(String ad, String kopruDizini) {
  final klasorler = [
    File(Platform.resolvedExecutable).parent.path,
    Directory.current.path,
    kopruDizini,
  ];
  for (final k in klasorler) {
    if (k.isEmpty) continue;
    for (final a in _dosyaAdlari(ad)) {
      final yol = File(a).isAbsolute ? a : '$k${Platform.pathSeparator}$a';
      if (File(yol).existsSync()) {
        try {
          return DynamicLibrary.open(yol);
        } catch (e) {
          throw TydHata('"$yol" C kitaplığı açılamadı; bilgisayarın türüne (32/64 bit, işlemci) '
              'uygun olmayabilir.');
        }
      }
    }
  }
  final sistemde = [
    ..._dosyaAdlari(ad),
    // Linux'ta sistem kitaplıkları sürüm numarasıyla durur (libm.so.6); Python'da
    // ctypes.util.find_library bunu bulur.
    if (Platform.isLinux && !ad.contains('.so')) ...['lib$ad.so.6', 'lib$ad.so.1', 'lib$ad.so.0'],
  ];
  for (final a in sistemde) {
    try {
      return DynamicLibrary.open(a);
    } catch (_) {}
  }
  throw TydHata('"$ad" C kitaplığı bulunamadı. Kitaplık dosyasını (${_dosyaAdlari(ad).first}) '
      'programın klasörüne koyun.');
}

/// İşlevi ya da değeri kitaplıkta bulur; yoksa Türkçe hata.
T tydCAra<T>(T Function() bul, String yabanci, String kitaplik) {
  try {
    return bul();
  } on ArgumentError {
    throw TydHata('"$yabanci" C kitaplığında ($kitaplik) bulunamadı; kitaplığın sürümü farklı '
        'olabilir.');
  }
}

int tydCTam(Object? v, String komut, String ad) {
  if (v is int) return v;
  if (v is BigInt) {
    if (v.bitLength <= 64) return v.toUnsigned(64).toSigned(64).toInt();     // uint64 de sığar
    throw TydHata('"$komut" komutunun "$ad" girdisi C için çok büyük: ${yaziya(v)}.');
  }
  if (v is double && v == v.truncateToDouble() && v.isFinite) return v.toInt();
  throw TydHata('"$komut" komutunun "$ad" girdisi tam sayı olmalı; burada ${yaziya(v)} var.');
}

/// 64 bitlik işaretsiz dönüş (Dart'ta eksi görünürdü).
Object? tydCIsaretsiz(int v) => v < 0 ? BigInt.from(v).toUnsigned(64) : tydDisaridan(v);

double tydCOndalik(Object? v, String komut, String ad) {
  if (v is BigInt) return v.toDouble();
  if (v is num) return v.toDouble();
  throw TydHata('"$komut" komutunun "$ad" girdisi sayı olmalı.');
}

bool tydCMantik(Object? v, String komut, String ad) {
  if (v is bool) return v;
  throw TydHata('"$komut" komutunun "$ad" girdisi doğru ya da yanlış olmalı.');
}

Pointer<Void> tydCAdres(Object? v, String komut, String ad) {
  if (v == null) return nullptr;
  if (v is TydCAdres) return v.p;
  throw TydHata('"$komut" komutunun "$ad" girdisi bir adres (C işlevinden gelen) olmalı.');
}

Object? tydCAdresDon(Pointer<Void> p) => p.address == 0 ? null : TydCAdres(p);

/// Tek duyarlıklı (float) dönüş: 0.1 → 0.1 (0.100000001 değil); Python karşılığıyla aynı.
double tydCTekOndalik(double v) => v.isFinite ? double.parse(v.toStringAsFixed(7)) : v;

// ------------------------------------------------------------------ bellek (yazılar için)
typedef _AyirC = Pointer<Void> Function(IntPtr);
typedef _AyirD = Pointer<Void> Function(int);
typedef _BirakC = Void Function(Pointer<Void>);
typedef _BirakD = void Function(Pointer<Void>);

final DynamicLibrary _bellek =
    Platform.isWindows ? DynamicLibrary.open('ole32.dll') : DynamicLibrary.process();
final _AyirD _ayir =
    _bellek.lookupFunction<_AyirC, _AyirD>(Platform.isWindows ? 'CoTaskMemAlloc' : 'malloc');
final _BirakD _birak =
    _bellek.lookupFunction<_BirakC, _BirakD>(Platform.isWindows ? 'CoTaskMemFree' : 'free');

/// TYD yazısı → C'nin UTF-8, sonu 0 olan yazısı. Ayrılan bellek `ayrilan`a eklenir; çağrıdan
/// sonra tydCBirak ile bırakılır.
Pointer<Int8> tydCYazi(Object? v, List<Pointer<Void>> ayrilan, String komut, String ad) {
  if (v == null) return nullptr;
  if (v is! String) throw TydHata('"$komut" komutunun "$ad" girdisi yazı olmalı.');
  final baytlar = utf8.encode(v);
  final p = _ayir(baytlar.length + 1);
  if (p.address == 0) throw TydHata('Bellek ayrılamadı.');
  ayrilan.add(p);
  final dizi = p.cast<Uint8>().asTypedList(baytlar.length + 1);
  dizi.setAll(0, baytlar);
  dizi[baytlar.length] = 0;
  return p.cast<Int8>();
}

String? tydCYaziOku(Pointer<Int8> p) {
  if (p.address == 0) return null;
  final b = p.cast<Uint8>();
  var n = 0;
  while (b[n] != 0) {
    n++;
  }
  return utf8.decode(b.asTypedList(n), allowMalformed: true);
}

void tydCBirak(List<Pointer<Void>> ayrilan) {
  for (final p in ayrilan) {
    _birak(p);
  }
  ayrilan.clear();
}

// ------------------------------------------------------------------ yapılar (struct)
/// Yapı alanlarına yazılan yazılar (yapı yaşadıkça geçerli kalmalı; bırakılmaz).
final tydCKalici = <Pointer<Void>>[];

/// C'ye verilen geri çağrılar: C onları sonra da çağırabilir, program boyunca tutulur.
final tydCTutulan = <Object>[];

final Pointer<NativeFinalizerFunction> _birakAdresi =
    _bellek.lookup<NativeFinalizerFunction>(Platform.isWindows ? 'CoTaskMemFree' : 'free');
final _yapiBirakici = NativeFinalizer(_birakAdresi);

/// Sıfırlanmış bellek (yeni yapı için).
Pointer<Void> tydCYapiAyir(int boyut) {
  final p = _ayir(boyut);
  if (p.address == 0) throw TydHata('Bellek ayrılamadı.');
  p.cast<Uint8>().asTypedList(boyut).fillRange(0, boyut, 0);
  return p;
}

/// C yapısı: bellek C tarafında; alanlar Türkçe adlarıyla okunup yazılır. Bizim ayırdığımız
/// bellek (sahip) nesne silinince bırakılır; C'nin gösterdiği belleğe dokunulmaz.
class TydCYapi extends TydKopruNesne implements Finalizable {
  final String yapi;
  final List<String> alanlar;
  final Pointer<Void> p;
  TydCYapi(this.yapi, this.alanlar, this.p, bool sahip, Map<String, Object? Function(dynamic)> al,
      Map<String, void Function(dynamic, Object?)> ata)
      : super(p, al, ata) {
    if (sahip) _yapiBirakici.attach(this, p, detach: this);
  }
  @override
  String toString() =>
      '$yapi(${[for (final a in alanlar) '$a: ${yaziya(al[a]!(p))}'].join(', ')})';
}

Pointer<Void> tydCYapiAl(Object? v, String yapi, String komut, String ad, {bool bos = false}) {
  if (v == null && bos) return nullptr;
  if (v is TydCYapi && v.yapi == yapi) return v.p;
  throw TydHata('"$komut" komutunun "$ad" girdisi bir $yapi olmalı.');
}

// ------------------------------------------------------------------ diziler
List<Object?> _liste(Object? v, String komut, String ad) {
  if (v is List<Object?>) return v;
  throw TydHata('"$komut" komutunun "$ad" girdisi bir liste olmalı.');
}

Pointer<T> _diziAyir<T extends NativeType>(int n, int boyut, List<Pointer<Void>> ayrilan) {
  final p = tydCYapiAyir((n == 0 ? 1 : n) * boyut);
  ayrilan.add(p);
  return p.cast<T>();
}

Pointer<Int32> tydCDiziInt32(Object? v, List<Pointer<Void>> s, String komut, String ad) {
  final l = _liste(v, komut, ad);
  final p = _diziAyir<Int32>(l.length, 4, s);
  for (var i = 0; i < l.length; i++) {
    p[i] = tydCTam(l[i], komut, ad);
  }
  return p;
}

Pointer<Int64> tydCDiziInt64(Object? v, List<Pointer<Void>> s, String komut, String ad) {
  final l = _liste(v, komut, ad);
  final p = _diziAyir<Int64>(l.length, 8, s);
  for (var i = 0; i < l.length; i++) {
    p[i] = tydCTam(l[i], komut, ad);
  }
  return p;
}

Pointer<Uint8> tydCDiziUint8(Object? v, List<Pointer<Void>> s, String komut, String ad) {
  final l = _liste(v, komut, ad);
  final p = _diziAyir<Uint8>(l.length, 1, s);
  for (var i = 0; i < l.length; i++) {
    p[i] = tydCTam(l[i], komut, ad);
  }
  return p;
}

Pointer<Double> tydCDiziDouble(Object? v, List<Pointer<Void>> s, String komut, String ad) {
  final l = _liste(v, komut, ad);
  final p = _diziAyir<Double>(l.length, 8, s);
  for (var i = 0; i < l.length; i++) {
    p[i] = tydCOndalik(l[i], komut, ad);
  }
  return p;
}

Pointer<Float> tydCDiziFloat(Object? v, List<Pointer<Void>> s, String komut, String ad) {
  final l = _liste(v, komut, ad);
  final p = _diziAyir<Float>(l.length, 4, s);
  for (var i = 0; i < l.length; i++) {
    p[i] = tydCOndalik(l[i], komut, ad);
  }
  return p;
}

// Çağrıdan sonra C'nin dizide yaptığı değişiklik listeye geri yazılır.
void tydCDiziGeriInt32(Object? v, Pointer<Int32> p) {
  final l = v as List<Object?>;
  for (var i = 0; i < l.length; i++) {
    l[i] = p[i];
  }
}

void tydCDiziGeriInt64(Object? v, Pointer<Int64> p) {
  final l = v as List<Object?>;
  for (var i = 0; i < l.length; i++) {
    l[i] = tydDisaridan(p[i]);
  }
}

void tydCDiziGeriUint8(Object? v, Pointer<Uint8> p) {
  final l = v as List<Object?>;
  for (var i = 0; i < l.length; i++) {
    l[i] = p[i];
  }
}

void tydCDiziGeriDouble(Object? v, Pointer<Double> p) {
  final l = v as List<Object?>;
  for (var i = 0; i < l.length; i++) {
    l[i] = p[i];
  }
}

void tydCDiziGeriFloat(Object? v, Pointer<Float> p) {
  final l = v as List<Object?>;
  for (var i = 0; i < l.length; i++) {
    l[i] = tydCTekOndalik(p[i]);
  }
}
