// TYD çalışma kitaplığı ve yorumlayıcısı.
//
// Üst düzey `tyd...` işlevleri TYD'nin değer anlamını taşır; hem ara temsili
// (JSON) çalıştıran `Yorumlayici` hem de Dart'a derlenmiş TYD programları
// bunları kullanır. Bu dosya yalnızca dart: kitaplıklarını kullanır (Flutter'sız
// komut satırı programlarına da kopyalanır).
//
// Anlamı Python hedefiyle (turkod_ide/tyd/calisma.py) aynıdır: tek sayı türü,
// 7 / 2 = 3.5, tam değerler .0 olmadan, listeler 1'den sayılır, ı/İ kuralı.
import 'dart:convert';
import 'dart:math' as math;

/// `kullan "kitap.tyd"` ile gelen kitaplığın deyimlerinde satır, dosyasını da taşır: dosya sırası *
/// 1000000 + satır (turkod_ide/tyd/satir_yeri.py). Dosya adları programla gelir.
List<String> tydDosyalar = const [];
const _dosyaBoyu = 1000000;

class TydHata implements Exception {
  final String mesaj;
  int satir;
  TydHata(this.mesaj, [this.satir = 0]);

  String? get dosya {
    final n = satir ~/ _dosyaBoyu;
    return n > 0 && n <= tydDosyalar.length ? tydDosyalar[n - 1] : null;
  }

  /// "4. satır" ya da "kitap.tyd, 4. satır".
  String get yer => '${dosya == null ? '' : '$dosya, '}${satir % _dosyaBoyu}. satır';

  @override
  String toString() => satir <= 0
      ? mesaj
      : dosya == null
          ? '${satir % _dosyaBoyu}. satırda: $mesaj'
          : '$dosya ${satir % _dosyaBoyu}. satırında: $mesaj';
}

const tydDerinlik = 'Komutlar birbirini iç içe çok fazla çağırdı. '
    'Duracağı bir yer yoksa ekle; varsa aynı işi döngüyle yap.';

/// Çalışan deyimin satırı (derlenmiş kod her deyimde günceller; hata iletisi için).
int tydSatir = 0;

/// Derlenmiş komut dönerken: çağıranın satırına geri dönülür (değer önce hesaplanır).
Object? tydDon(int satir, Object? deger) {
  tydSatir = satir;
  return deger;
}

/// Adım sınırı: bu kadar deyimde bir `tydNabiz` çağrılır (Durdur'a basıldı mı diye bakar).
/// `tydNabiz` yoksa program orada durdurulur. null: sınırsız.
/// Her çalıştırmadan / olaydan / çizimden önce `tydAdim` sıfırlanır.
int? tydAdimSiniri;
int tydAdim = 0;
void Function()? tydNabiz;

/// Derlenmiş program her döngü turunda ve her komutun başında çağırır (yorumlayıcı: her deyimde).
@pragma('vm:prefer-inline')
void tydAdimSay() {
  final sinir = tydAdimSiniri;
  if (sinir != null && ++tydAdim > sinir) tydSinirDoldu();
}

void tydSinirDoldu() {
  final nabiz = tydNabiz;
  if (nabiz == null) {
    throw TydHata(tydUzunSurdu, tydSatir);
  }
  tydAdim = 0;
  nabiz();
}

/// Kullanıcı Durdur'a bastı: çalışan blok yarıda kesilir. TydHata değildir, `olmazsa` yakalamaz.
class TydDurduruldu implements Exception {
  const TydDurduruldu();
}

/// Önizlemede kendiliğinden çalışan kodun süresi doldu (`olmazsa` bunu da yakalamaz).
class TydSureDoldu extends TydDurduruldu {
  const TydSureDoldu();
}

const tydUzunSurdu = 'Önizleme durduruldu: program çok uzun sürüyor; '
    'bitmeyen bir döngü olabilir.';

/// yazdır'ın çıktısı ve girdi'nin kaynağı (programa göre değiştirilir).
void Function(String) tydCikti = print;
String Function(String soru)? tydGirdi;

final math.Random _rastgele = math.Random();

/// Derlenmiş komutlarda "bu girdi verilmedi" işareti (varsayılan değer için).
class _YokIsareti {
  const _YokIsareti();
}

const Object tydYok = _YokIsareti();

/// Kullanıcının yazdığı komut (yorumlayıcıda).
class TydKomut {
  final String ad;
  final List girdiler;
  final List govde;

  /// Bekleyen komut (eşzamansız köprü komutunu çağırıyor): yalnızca bekleyerek çağrılır.
  final bool bekler;
  TydKomut(this.ad, this.girdiler, this.govde, {this.bekler = false});
}

typedef Yerlesik = Object? Function(List<Object?> arg);

/// Yerleşik işlev ya da yöntem (en az / en çok girdi denetimiyle).
class TydYerlesik {
  final String ad;
  final int enAz;
  final int? enCok;
  final Yerlesik f;

  /// Girdilerin adları (sırayla): adıyla verilen girdiler bu sıraya dizilir; verilmeyenlerin
  /// yerine tydYok gelir.
  final List<String> adlar;
  TydYerlesik(this.ad, this.enAz, this.enCok, this.f, {this.adlar = const []});
}

/// Üyeleri adıyla okunan TYD değeri (hazır kitaplıkların zaman, kayıt ... değerleri).
abstract class TydNesne {
  String get turAdi;
  Object? uye(String ad);
  void ata(String ad, Object? deger) => throw TydHata('Bu değere "$ad" verilemez.');
}

/// Sırası olan TYD değeri (tarih): t1 < t2 ve liste.sırala() ile karşılaştırılır.
abstract class TydSirali extends TydNesne implements Comparable<Object?> {}

// ------------------------------------------------------------------ değerler
String kucuk(String s) => s.replaceAll('I', 'ı').replaceAll('İ', 'i').toLowerCase();
String buyuk(String s) => s.replaceAll('i', 'İ').replaceAll('ı', 'I').toUpperCase();

/// Ondalık sayının tam sayı gibi yazıldığı sınır (2 üzeri 53: bundan sonrası kesin değildir).
const double tydTamSinir = 9007199254740992;

// ------------------------------------------------------------------ sayılar
// Beş hedefte (Python calisma.py, JavaScript, GDScript, burası) aynı kurallar geçerlidir:
// * Tam sayılar tam kalır. 2 üzeri 53'ten küçükleri int, büyükleri BigInt'tir (web sayfasında int
//   o sınıra kadar kesindir). O sınırdan küçük tam değerli ondalık sayı da (2.0) tam sayıdır.
// * Ondalık sayılarda 12. basamaktan sonraki artık fark sayılmaz: 0.1 + 0.2 = 0.3. Çıkarmada
//   geriye yalnızca artık kalıyorsa sonuç 0'dır (0.3 - 0.1 - 0.2).
const bool _web = identical(1, 1.0);
const int _tamSinir = 9007199254740992;
const double _artik = 5e-13; // |a - b| <= _artik * |a + b| (ve 0.001'den küçük): aynı sayı
const int _enCokBit = 100000; // yaklaşık 30 bin basamak: durmadan büyüyen sayı dondurmasın
const _buyudu = 'Sayı çok büyüdü: 30 bin basamaktan uzun sayılarla hesap yapamam.';
const _sigmadi = 'Sayı çok büyük; hesaplanamadı.';

bool tydSayiMi(Object? x) => x is num || x is BigInt;

/// Pencerede ölçü olarak kullanılan sayı (boyut, kaydırıcının yeri, süre ...): çok büyük tam sayı
/// ondalık olur; ona da sığmıyorsa sonsuz değil 1e300'dür (calisma.py _json_ayarlar ile aynı).
num tydCizimSayisi(Object x) {
  if (x is! BigInt) return x as num;
  final d = x.toDouble();
  return d.isFinite ? d : d.sign * 1e300;
}

/// Tam sayı sonucu: 2 üzeri 53'ten küçükse int, değilse BigInt.
Object tydTamSayi(BigInt x) {
  if (x.bitLength <= 53) {
    final n = x.toInt();
    if (n < tydTamSinir && n > -tydTamSinir) return n;
  }
  if (x.bitLength > _enCokBit || x.isNegative && (-x).bitLength > _enCokBit) throw TydHata(_buyudu);
  return x;
}

/// Başka yerden (C, SQLite, Dart paketi) gelen 64 bitlik tam sayı.
Object? tydDisaridan(Object? x) =>
    !_web && x is int && (x >= tydTamSinir || x <= -tydTamSinir) ? BigInt.from(x) : x;

/// Üretilen kodda ve ara temsilde 2 üzeri 53'ten büyük tam sayı: tydTam('12345678901234567890').
final Map<String, Object> _sabitler = {};
Object tydTam(String s) => _sabitler[s] ??= tydTamSayi(BigInt.parse(s));

/// Tam sayıysa (ya da 2.0 gibi tam değerliyse) BigInt hâli, değilse null.
BigInt? _tamDeger(Object x) {
  if (x is BigInt) return x;
  if (x is int && !_web) return BigInt.from(x);
  final d = (x as num).toDouble();
  return d < tydTamSinir && d > -tydTamSinir && d == d.truncateToDouble() ? BigInt.from(d) : null;
}

double _ondalik(Object x) {
  if (x is num) return x.toDouble();
  final d = (x as BigInt).toDouble();
  if (d.isInfinite) throw TydHata(_sigmadi);
  return d;
}

bool _yakin(double a, double b) {
  final f = a - b;
  return f < 0.001 && f > -0.001 && f.abs() <= _artik * (a + b).abs();
}

/// Sıra, adet ve aşağı/yukarı yuvarlama için: 7.999999999999999 → 8, 2.0 → 2.
Object _tamla(Object x) {
  if (x is double && x < tydTamSinir && x > -tydTamSinir) {
    final t = (x + 0.5).floorToDouble();
    if (t == x || _yakin(x, t)) return t.toInt();
  }
  return x;
}

/// Sıra, adet ... beklenen girdi; int'e sığmayan sayı sınırda kalır.
int _adet(Object? x, String ad) {
  final t = _tamla(_sayiYaDaBuyuk(x, ad));
  if (t is BigInt) return t.isNegative ? -9007199254740991 : 9007199254740991;
  return (t as num).toInt();
}

/// İki sayının sırası (kesin; artık fark sayılır). Biri tanımsızsa null.
int? _sayiSirasi(Object a, Object b) {
  if (a is num && b is num) return a < b ? -1 : a > b ? 1 : a == b ? 0 : null;
  if (a is BigInt && b is BigInt) return a.compareTo(b);
  if (b is BigInt) {
    final c = _sayiSirasi(b, a);
    return c == null ? null : -c;
  }
  final n = b as num;
  if (n.isNaN) return null;
  if (n.isInfinite) return n > 0 ? -1 : 1;
  return (a as BigInt).compareTo(BigInt.from(n));
}

/// Tam bölünmeyen çok büyük son bölüm: aşağı_yuvarla(a / b) tam sayıyı bundan bulur.
(double, BigInt, BigInt)? _sonBolum;

/// Büyük tam sayıların ondalık bölümü (Python'daki gibi doğru yuvarlanır).
double _buyukBol(BigInt a, BigInt b) {
  final x = a.abs(), y = b.abs();
  final kay = 64 - (x.bitLength - y.bitLength);
  if (kay < -1000) throw TydHata(_sigmadi);
  final pay = kay > 0 ? x << kay : x, payda = kay < 0 ? y << -kay : y;
  var q = pay ~/ payda;
  if (q * payda != pay) q |= BigInt.one;
  final yari = kay ~/ 2;
  final d = q.toDouble() * math.pow(2.0, -yari) * math.pow(2.0, yari - kay);
  if (d.isInfinite) throw TydHata(_sigmadi);
  return a.isNegative != b.isNegative ? -d : d;
}

Object _topla(Object a, Object b) {
  if (a is int && b is int) {
    final r = a + b;
    if (r < tydTamSinir && r > -tydTamSinir) return r;
  } else if (a is num && b is num) {
    final r = a.toDouble() + b.toDouble();
    if (r < tydTamSinir && r > -tydTamSinir) {
      return r < 0.001 && r > -0.001 && r.abs() <= _artik * (a - b).abs() ? 0 : r;
    }
  }
  final x = _tamDeger(a), y = _tamDeger(b);
  return x != null && y != null ? tydTamSayi(x + y) : _ondalik(a) + _ondalik(b);
}

Object _cikar(Object a, Object b) {
  if (a is int && b is int) {
    final r = a - b;
    if (r < tydTamSinir && r > -tydTamSinir) return r;
  } else if (a is num && b is num) {
    final r = a.toDouble() - b.toDouble();
    if (r < tydTamSinir && r > -tydTamSinir) {
      return r < 0.001 && r > -0.001 && r.abs() <= _artik * (a + b).abs() ? 0 : r;
    }
  }
  final x = _tamDeger(a), y = _tamDeger(b);
  return x != null && y != null ? tydTamSayi(x - y) : _ondalik(a) - _ondalik(b);
}

Object _carp(Object a, Object b) {
  if (a is num && b is num) {
    final r = a.toDouble() * b.toDouble();
    if (r < tydTamSinir && r > -tydTamSinir) return a is int && b is int ? a * b : r;
  }
  final x = _tamDeger(a), y = _tamDeger(b);
  return x != null && y != null ? tydTamSayi(x * y) : _ondalik(a) * _ondalik(b);
}

Object _bol(Object a, Object b) {
  if (b == 0) throw TydHata('Sıfıra bölünemez.');
  if (a is num && b is num) {
    final r = a / b;
    if (r < tydTamSinir && r > -tydTamSinir) return tydSade(r) as Object;
  }
  final x = _tamDeger(a), y = _tamDeger(b);
  if (x == null || y == null) return tydSade(_ondalik(a) / _ondalik(b)) as Object;
  final q = x ~/ y;
  if (q * y == x) return tydTamSayi(q);
  final r = _buyukBol(x, y);
  if (r >= tydTamSinir || r <= -tydTamSinir) _sonBolum = (r, x, y);
  return tydSade(r) as Object;
}

/// Kalan bölenin işaretini alır (Python'daki gibi).
Object _kalan(Object a, Object b) {
  if (b == 0) throw TydHata('Sıfıra bölünemez.');
  if (a is int && b is int) {
    final k = a % b;
    return k != 0 && b < 0 ? k + b : k;
  }
  final x = _tamDeger(a), y = _tamDeger(b);
  if (x != null && y != null) {
    final k = x % y;
    return tydTamSayi(k.sign != 0 && y.isNegative ? k + y : k);
  }
  final m = _ondalik(a), n = _ondalik(b);
  var k = m.remainder(n);
  if (k != 0 && (k < 0) != (n < 0)) k += n;
  final pay = math.min(1e-12 * m.abs(), 0.001); // 0.3 % 0.1 = 0 (0.09999999999999998 değil)
  return k.abs() < pay || (n - k).abs() < pay ? 0 : k;
}

/// Tam değerli ondalık sayı (2.0) tam sayı olur: sıra ve adet olarak kullanılabilsin.
Object? tydSade(Object? x) =>
    x is double && x.isFinite && x == x.truncateToDouble() && x.abs() < tydTamSinir ? x.toInt() : x;

// Yazılar Türk alfabesiyle sıralanır (a b c ç d ... ı i ...): Python, JS ve Godot ile aynı.
final Map<int, int> _alfabe = {
  for (final (i, h) in 'aâbcçdefgğhıiîjklmnoöpqrsştuüûvwxyz'.runes.indexed) h: 1000 + i,
};

int tydYaziKarsilastir(String a, String b) {
  final x = _siraAnahtari(a), y = _siraAnahtari(b);
  for (var i = 0; i < x.length && i < y.length; i++) {
    if (x[i] != y[i]) return x[i] - y[i];
  }
  return x.length != y.length ? x.length - y.length : a.compareTo(b);
}

/// Yazının harflerinin alfabedeki sıraları. sırala() sürerken her yazınınki bir kez hesaplanır.
Map<String, List<int>>? _siraAnahtarlari;

List<int> _siraAnahtari(String s) => _siraAnahtarlari?[s] ?? _siraAnahtariBul(s);

List<int> _siraAnahtariBul(String s) {
  final l = [for (final h in kucuk(s).runes) _alfabe[h] ?? (h < 128 ? h : 0x20000 + h)];
  _siraAnahtarlari?[s] = l;
  return l;
}

/// Yazının harfleri: 😀 tek harftir (UTF-16'da iki birim). Aynı yazıda harf harf ilerleyen
/// döngüler (uzunluk + parça) yavaşlamasın diye son yazı akılda tutulur.
String _sonYazi = '';
List<int>? _sonHarfler;          // null: bütün harfler tek birim, yazının kendisi kullanılır

List<int>? _harfler(String s) {
  if (!identical(s, _sonYazi)) {
    _sonYazi = s;
    _sonHarfler = null;
    for (var i = 0; i < s.length; i++) {
      if (s.codeUnitAt(i) & 0xF800 == 0xD800) {
        _sonHarfler = s.runes.toList(growable: false);
        break;
      }
    }
  }
  return _sonHarfler;
}

int tydHarfSayisi(String s) => _harfler(s)?.length ?? s.length;

/// sırala() için sıra (bütün hedeflerde aynı): sayılar sayı, yazılar alfabe, yanlış doğru'dan
/// önce, listeler öğe öğe, tarihler zaman sırasıyla; türleri ayrı olanlar yazılışlarıyla.
int tydSiraKarsilastir(Object? x, Object? y) {
  if (tydSayiMi(x) && tydSayiMi(y)) return _sayiSirasi(x!, y!) ?? 0;
  if (x is String && y is String) return tydYaziKarsilastir(x, y);
  if (x is bool && y is bool) return (x ? 1 : 0) - (y ? 1 : 0);
  if (x is List && y is List) {
    for (var i = 0; i < x.length && i < y.length; i++) {
      final c = tydSiraKarsilastir(x[i], y[i]);
      if (c != 0) return c;
    }
    return x.length - y.length;
  }
  if (x is TydSirali && y is TydSirali && x.runtimeType == y.runtimeType) return x.compareTo(y);
  return tydYaziKarsilastir(yaziya(x), yaziya(y));
}

String yaziya(Object? x) {
  if (x == true) return 'doğru';
  if (x == false) return 'yanlış';
  if (x == null) return 'yok';
  if (x is double) {
    if (x.isNaN || x.isInfinite) return 'tanımsız';
    if (x == x.truncateToDouble() && x.abs() < tydTamSinir) return x.toInt().toString();
    return _g12(x);
  }
  if (x is List) {
    return 'liste(${x.map(_icYazi).join(', ')})';
  }
  if (x is Map) {
    return 'sözlük(${x.entries.map((e) => '${_icYazi(e.key)}: ${_icYazi(e.value)}').join(', ')})';
  }
  if (x is TydKayit) {
    return '${x.tur.ad}(${x.tur.alanlar.map((a) => '$a: ${_icYazi(x.d[a])}').join(', ')})';
  }
  if (x is TydKomut || x is TydYerlesik || x is Function) return 'komut';
  return x.toString();
}

String _icYazi(Object? e) => e is String ? '"$e"' : yaziya(e);

/// "Merhaba {ad}": parçalar yazıya çevrilip birleştirilir.
String tydBicim(List<Object?> parcalar) => parcalar.map(yaziya).join();

/// Sözlük anahtarı: 0.1 + 0.2 ile 0.3 aynı anahtardır (13 basamağa yuvarlanır), 2.0 ile 2 de.
Object? _anahtar(Object? k) {
  if (k is! num || k is int && k < tydTamSinir && k > -tydTamSinir) return k;
  final d = k.toDouble();
  if (!d.isFinite) return k;
  if (d == d.truncateToDouble()) return tydTamSayi(BigInt.from(k));
  final m = d.abs();
  final kat = math.pow(10.0, math.min(math.max(12 - (math.log(m) / math.ln10).floor(), 3), 300));
  final y = (m * kat + 0.5).floorToDouble() / kat;
  return tydSade(d < 0 ? -y : y);
}

/// sözlük("Ece": 90, "Ali": 75): sıra korunur; anahtar yazı ya da sayıdır.
Object? tydSozlukAnahtari(Object? k) {
  if (k is String || tydSayiMi(k)) return _anahtar(k);
  throw TydHata('Sözlüğün anahtarı yazı ya da sayı olmalı; burada ${turAdi(k)} var.');
}

Map<Object?, Object?> tydSozluk(List<Object?> ogeler) {
  final m = <Object?, Object?>{};
  for (var i = 0; i + 1 < ogeler.length; i += 2) {
    m[tydSozlukAnahtari(ogeler[i])] = ogeler[i + 1];
  }
  return m;
}

/// olmazsa bloğundaki "hata": olan yanlışın Türkçe iletisi (satır öneki olmadan).
String tydHataMetni(Object e) {
  if (e is TydHata) return e.mesaj;
  if (e is NoSuchMethodError && '$e'.contains('mismatched arguments')) {
    return 'Komuta verilen girdi sayısı yanlış.';
  }
  if (e is StackOverflowError) return tydDerinlik;
  if (e is TydSureDoldu) return tydUzunSurdu;
  if (e is TydDurduruldu) return 'Program durduruldu.';
  return 'Beklenmedik bir sorun: $e';
}

// ------------------------------------------------------------------ kendi türler
/// Türün bir komutu: `bu` nesnesi ve girdilerle çağrılır.
class TydTurKomutu {
  final int enAz;
  final int enCok;
  final List<String> adlar;
  final Object? Function(TydKayit bu, List<Object?> arg) f;
  TydTurKomutu(this.enAz, this.enCok, this.adlar, this.f);
}

/// `tür Ad:` ile yazılan tür: alanlar sırayla ya da adıyla verilerek kurulur.
class TydTur {
  final String ad;
  final List<String> alanlar;
  final Map<String, Object? Function()> varsayilanlar;
  final Map<String, TydTurKomutu> komutlar;
  TydTur(this.ad, this.alanlar, this.varsayilanlar, this.komutlar);

  TydKayit kur(List<Object?> arg, Map<String, Object?> adli) {
    if (arg.length > alanlar.length) {
      throw TydHata('"$ad" en çok ${alanlar.length} değer alıyor, burada ${arg.length} verildi.');
    }
    final degerler = <String, Object?>{};
    for (var i = 0; i < arg.length; i++) {
      if (!identical(arg[i], tydYok)) degerler[alanlar[i]] = arg[i];
    }
    for (final e in adli.entries) {
      if (!alanlar.contains(e.key)) throw TydHata('"$ad" türünde "${e.key}" diye bir alan yok.');
      if (degerler.containsKey(e.key)) throw TydHata('"${e.key}" girdisi iki kez verildi.');
      degerler[e.key] = e.value;
    }
    final k = TydKayit(this);
    for (final a in alanlar) {
      if (degerler.containsKey(a)) {
        k.d[a] = degerler[a];
      } else if (varsayilanlar.containsKey(a)) {
        k.d[a] = varsayilanlar[a]!();
      } else {
        throw TydHata('"$ad" için "$a" girdisi verilmedi.');
      }
    }
    return k;
  }

  @override
  String toString() => 'tür $ad';
}

/// Kendi türünden bir nesne.
class TydKayit extends TydNesne {
  final TydTur tur;
  final Map<String, Object?> d = {};
  TydKayit(this.tur);

  @override
  String get turAdi => tur.ad;

  @override
  Object? uye(String ad) {
    if (d.containsKey(ad)) return d[ad];
    final k = tur.komutlar[ad];
    if (k != null) {
      return TydYerlesik(ad, k.enAz, k.enCok, (a) => k.f(this, a), adlar: k.adlar);
    }
    throw TydHata('${tur.ad} türünde "$ad" diye bir şey yok.');
  }

  @override
  void ata(String ad, Object? deger) {
    if (!d.containsKey(ad)) throw TydHata('${tur.ad} türünde "$ad" diye bir alan yok.');
    d[ad] = deger;
  }

  @override
  String toString() => yaziya(this);
}

/// Python'daki "%.12g" ile aynı biçim.
String _g12(double x) {
  var s = x != 0 && x.abs() < 1e-4 ? x.toStringAsExponential(11) : x.toStringAsPrecision(12);
  if (s.endsWith('e-4')) return x < 0 ? '-0.0001' : '0.0001'; // 0.0000999999999999989
  final e = s.indexOf('e');
  final us = e < 0 ? 0 : int.parse(s.substring(e + 1));
  if (e >= 0) s = s.substring(0, e);
  if (s.contains('.')) s = s.replaceFirst(RegExp(r'\.?0+$'), '');
  return e < 0 ? s : '${s}e${us < 0 ? '-' : '+'}${us.abs().toString().padLeft(2, '0')}';
}

bool esit(Object? a, Object? b) {
  if (a is num && b is num) return a == b || _yakin(a.toDouble(), b.toDouble());
  if (a is BigInt || b is BigInt) {
    return tydSayiMi(a) && tydSayiMi(b) && _sayiSirasi(a!, b!) == 0;
  }
  if (a is Map && b is Map) {
    if (a.length != b.length) return false;
    for (final e in a.entries) {
      if (!b.containsKey(e.key) || !esit(e.value, b[e.key])) return false;
    }
    return true;
  }
  if (a is TydKayit && b is TydKayit) {
    if (!identical(a.tur, b.tur)) return false;
    for (final k in a.tur.alanlar) {
      if (!esit(a.d[k], b.d[k])) return false;
    }
    return true;
  }
  if (a is List && b is List) {
    if (a.length != b.length) return false;
    for (var i = 0; i < a.length; i++) {
      if (!esit(a[i], b[i])) return false;
    }
    return true;
  }
  return a == b;
}

String turAdi(Object? x) {
  if (x is bool) return 'doğru/yanlış';
  if (tydSayiMi(x)) return 'sayı';
  if (x is String) return 'yazı';
  if (x is List) return 'liste';
  if (x is Map) return 'sözlük';
  if (x == null) return 'yok';
  if (x is TydNesne) return x.turAdi;
  return 'komut';
}

// ------------------------------------------------------------------ işlemler
void tydYazdir(List<Object?> degerler) => tydCikti(degerler.map(yaziya).join(' '));

bool tydKosul(Object? v) {
  if (v is! bool) throw TydHata('Koşul doğru ya da yanlış olmalı; burada ${turAdi(v)} var.');
  return v;
}

Object? tydEksi(Object? v) {
  if (v is BigInt) return -v;
  if (v is! num) throw TydHata('${turAdi(v)} eksi yapılamaz.');
  return -v;
}

bool tydDegil(Object? v) {
  if (v is! bool) throw TydHata('değil yalnızca doğru/yanlış ile kullanılır.');
  return !v;
}

int tydKez(Object? n) {
  if (!tydSayiMi(n)) throw TydHata('Tekrar sayısı bir sayı olmalı.');
  return math.max(0, _adet(n, 'tekrar'));
}

Iterable<Object?> tydGez(Object? l) {
  if (l is List) return List.of(l);
  if (l is Map) return List.of(l.keys);
  if (l is String) return [for (final h in l.runes) String.fromCharCode(h)];
  throw TydHata(l == null
      ? 'Buradaki değer yok (boş); içinde gezilemez. Liste ya da yazı olmalı.'
      : 'Bir ${turAdi(l)} içinde gezilemez; liste ya da yazı olmalı.');
}

/// İkili işlem (ve/veya dışında; onlar kısa devre için ayrı yazılır).
Object? tydIslem(String op, Object? a, Object? b) {
  // İki küçük tam sayı ve iki ondalık sayı burada, en hızlı yoldan hesaplanır.
  if (a is int && b is int) {
    switch (op) {
      case '+':
        final r = a + b;
        if (r < _tamSinir && r > -_tamSinir) return r;
      case '-':
        final r = a - b;
        if (r < _tamSinir && r > -_tamSinir) return r;
      case '*':
        final r = a.toDouble() * b.toDouble();
        if (r < tydTamSinir && r > -tydTamSinir) return a * b;
      case '=':
        return a == b;
      case '<':
        return a < b;
      case '>':
        return a > b;
      case '<=':
        return a <= b;
      case '>=':
        return a >= b;
      case '<>':
        return a != b;
    }
  } else if (a is num && b is num) {
    final x = a.toDouble(), y = b.toDouble();
    switch (op) {
      case '+':
        final r = x + y;
        if (r >= 0.001 && r < tydTamSinir) return r;
      case '-':
        final r = x - y;
        if (r >= 0.001 && r < tydTamSinir) return r;
      case '*':
        final r = x * y;
        if (r < tydTamSinir && r > -tydTamSinir) return r;
      case '=':
        return x == y || _yakin(x, y);
      case '<':
        return x < y && !_yakin(x, y);
      case '>':
        return x > y && !_yakin(x, y);
      case '<=':
        return x <= y || _yakin(x, y);
      case '>=':
        return x >= y || _yakin(x, y);
      case '<>':
        return x != y && !_yakin(x, y);
    }
  }
  switch (op) {
    case '=':
      return esit(a, b);
    case '<>':
      return !esit(a, b);
    case '<':
    case '>':
    case '<=':
    case '>=':
      int? c;
      if (tydSayiMi(a) && tydSayiMi(b)) {
        c = _sayiSirasi(a!, b!);
      } else if (a is String && b is String) {
        c = tydYaziKarsilastir(a, b);
      } else if (a is TydSirali && b is TydSirali && a.runtimeType == b.runtimeType) {
        c = a.compareTo(b);
      } else {
        throw TydHata('${turAdi(a)} ile ${turAdi(b)} karşılaştırılamaz.');
      }
      if (c == null) return false;
      return switch (op) { '<' => c < 0, '>' => c > 0, '<=' => c <= 0, _ => c >= 0 };
    case '+':
      if (tydSayiMi(a) && tydSayiMi(b)) return _topla(a!, b!);
      if (a is String || b is String) return yaziya(a) + yaziya(b);
      if (a is List && b is List) return [...a, ...b];
      if (a is bool || b is bool) {
        throw TydHata('doğru/yanlış değerleriyle toplama yapılamaz.');
      }
      throw TydHata('${turAdi(a)} ile ${turAdi(b)} arasında toplama yapamam.');
  }
  if (!tydSayiMi(a) || !tydSayiMi(b)) {
    const adlar = {'-': 'çıkarma', '*': 'çarpma', '/': 'bölme', '%': 'kalan'};
    throw TydHata('${turAdi(a)} ile ${turAdi(b)} arasında ${adlar[op]} yapamam.');
  }
  switch (op) {
    case '-':
      return _cikar(a!, b!);
    case '*':
      return _carp(a!, b!);
    case '/':
      return _bol(a!, b!);
    case '%':
      return _kalan(a!, b!);
  }
  throw TydHata('Bilinmeyen işlem: $op');
}

String _beklenen(int enAz, int? enCok) {
  if (enAz == enCok) return '$enAz';
  if (enCok == null) return 'en az $enAz';
  return '$enAz ile $enCok arası';
}

void tydGirdiSayisi(String ad, int enAz, int? enCok, int n) {
  if (n < enAz || (enCok != null && n > enCok)) {
    throw TydHata('"$ad" ${_beklenen(enAz, enCok)} girdi alıyor, burada $n verildi.');
  }
}

/// Yerleşik işlevi ya da yöntemi çağırır (derlenmiş kodda kullanıcı komutları
/// doğrudan Dart işlevi olarak çağrılır).
/// Yorumlayıcı kurulunca dolar: yerleşiklerin içinden (süz, dönüştür ...) TYD komutu çağırmak için.
Object? Function(TydKomut komut, List<Object?> arg)? tydKomutCagirici;

Object? tydCagir(Object? hedef, List<Object?> arg) {
  if (hedef is TydTur) return hedef.kur(arg, const {});
  if (hedef is TydKomut) {
    final c = tydKomutCagirici;
    if (c == null) throw TydHata('Bu komut burada çağrılamaz.');
    return c(hedef, arg);
  }
  if (hedef is TydYerlesik) {
    tydGirdiSayisi(hedef.ad, hedef.enAz, hedef.enCok, arg.length);
    return hedef.f(arg);
  }
  if (hedef is Function) return tydDisaridan(Function.apply(hedef, arg));
  throw TydHata('Bu bir komut değil; çağrılamaz.');
}

/// Adlı girdilerle çağrı (hazır kitaplık komutları: tarih.oluştur(2026, 12, 3, saat: 14)).
Object? tydCagirAdli(Object? hedef, List<Object?> arg, Map<String, Object?> adli) {
  if (hedef is TydTur) return hedef.kur(arg, adli);
  if (adli.isEmpty) return tydCagir(hedef, arg);
  if (hedef is! TydYerlesik || hedef.adlar.isEmpty) {
    throw TydHata('Adlı girdiler burada yalnızca kendi komutlarında kullanılabilir.');
  }
  final dizi = List<Object?>.of(arg);
  for (final e in adli.entries) {
    final i = hedef.adlar.indexOf(e.key);
    if (i < 0) throw TydHata('"${hedef.ad}" komutunun "${e.key}" diye bir girdisi yok.');
    if (i < arg.length) throw TydHata('"${e.key}" girdisi iki kez verildi.');
    while (dizi.length <= i) {
      dizi.add(tydYok);
    }
    dizi[i] = e.value;
  }
  return hedef.f(dizi);
}

/// Hazır kitaplıklar (kullan dosya, kullan tarih ...): ad → kitaplığı kuran işlev. Masaüstünde
/// hazir_kitapliklar.dart doldurur (web sayfasında dosya kitaplığı olamaz). matematik saf
/// hesaptır: her yerde hazırdır (web, önizleme, EXE, oynatıcı, Dart paketi).
final Map<String, Object Function()> tydAlanlar = {'matematik': () => TydMatematik()};

Object tydAlanAc(String ad) {
  final kur = tydAlanlar[ad];
  if (kur == null) throw TydHata('"$ad" hazır kitaplığı burada çalışmıyor.');
  return kur();
}

/// kullan matematik. Açılar DERECE cinsindendir (oyundaki nesne.açı gibi). Anlamı Python
/// (kitaplik/standart.py _Matematik), JavaScript (tyd_calisma.js) ve oyun (tyd_oyun.gd)
/// karşılıklarıyla aynıdır: tam değerler tam sayı olur; açı hesapları 12 basamağa yuvarlanır
/// (sin(30) = 0.5, cos(90) = 0), böylece her hedefte aynı sonuç çıkar.
class TydMatematik extends TydNesne {
  @override
  String get turAdi => 'matematik kitaplığı';

  @override
  String toString() => 'matematik kitaplığı';

  // Girdiler üst düzeydeki _sayi ile denetlenir: '"karekök" bir sayı bekliyor; burada yazı var.'

  static num _sade(num x) {
    if (x is int) return x;
    if (x.isNaN || x.isInfinite) throw TydHata('Sonuç çok büyük; hesaplanamıyor.');
    return tydSade(x) as num;
  }

  /// Tam sayının tam üssü tam çıkar: matematik.üs(2, 100).
  static Object _us(Object x, Object u) {
    if (x is num && u is num && u >= 0) {
      final r = math.pow(x.toDouble(), u.toDouble());
      // 2 üzeri 50'den küçükse ondalık hesabın payı yarımdan azdır
      if (r.abs() < 1125899906842624 && _tamDeger(x) != null && _tamDeger(u) != null) return r.round();
    }
    final eksi = u is BigInt ? u.isNegative : (u as num) < 0;
    if (x == 0 && eksi) throw TydHata('Sıfıra bölünemez.');
    final t = _tamDeger(x), n = _tamDeger(u);
    if (t != null && n != null && !eksi) {
      final b = t.abs();
      if (b <= BigInt.one) return b == BigInt.zero || n.isEven ? b.toInt() : t.toInt();
      if (BigInt.from(b.bitLength - 1) * n >= BigInt.from(_enCokBit)) throw TydHata(_buyudu);
      return tydTamSayi(t.pow(n.toInt()));
    }
    final a = _ondalik(x), k = _ondalik(u);
    if (a < 0 && k != k.floorToDouble()) throw TydHata('Eksi bir sayının kesirli üssü alınamaz.');
    return _sade(math.pow(a, k));
  }

  /// Aşağı / yukarı yuvarlar: 7.999999999999999 sekizdir; çok büyük a / b tam bölümden bulunur.
  static Object _yuvarlaTam(Object x, bool yukari) {
    final t = _tamla(x);
    if (t is! double) return t;
    final son = _sonBolum;
    if (son != null && t == son.$1) {
      final q = son.$2 ~/ son.$3, tersIsaret = son.$2.isNegative != son.$3.isNegative;
      return tydTamSayi(yukari
          ? (tersIsaret ? q : q + BigInt.one)
          : (tersIsaret ? q - BigInt.one : q));
    }
    return _sade(yukari ? t.ceilToDouble() : t.floorToDouble());
  }

  static double _yuv12(double x) {
    final k = (x.abs() * 1e12 + 0.5).floorToDouble() / 1e12;
    return x < 0 ? -k : k;
  }

  static double _radyan(num a) => a * math.pi / 180;

  TydYerlesik _k(String ad, int n, Object? Function(List<num> x) f) =>
      _y(ad, n, n, (a) => f([for (final e in a) _sayi(e, ad)]));

  @override
  Object? uye(String ad) {
    switch (ad) {
      case 'pi':
        return math.pi;
      case 'karekök':
        return _k(ad, 1, (x) {
          if (x[0] < 0) throw TydHata('Eksi bir sayının karekökü alınamaz.');
          return _sade(math.sqrt(x[0]));
        });
      case 'üs':
        return _y(ad, 2, 2, (a) => _us(_sayiYaDaBuyuk(a[0], ad), _sayiYaDaBuyuk(a[1], ad)));
      case 'sin':
        return _k(ad, 1, (x) => _sade(_yuv12(math.sin(_radyan(x[0])))));
      case 'cos':
        return _k(ad, 1, (x) => _sade(_yuv12(math.cos(_radyan(x[0])))));
      case 'tan':
        return _k(ad, 1, (x) {
          final r = _radyan(x[0]);
          if (_yuv12(math.cos(r)) == 0) {
            throw TydHata('${yaziya(x[0])} derecenin tanjantı yok (tanımsız).');
          }
          return _sade(_yuv12(math.tan(r)));
        });
      case 'aşağı_yuvarla':
        return _y(ad, 1, 1, (a) => _yuvarlaTam(_sayiYaDaBuyuk(a[0], ad), false));
      case 'yukarı_yuvarla':
        return _y(ad, 1, 1, (a) => _yuvarlaTam(_sayiYaDaBuyuk(a[0], ad), true));
      case 'rastgele_ondalık':
        return _k(ad, 0, (x) => _rastgele.nextDouble());
      case 'uzaklık':
        return _k(ad, 4, (x) {
          final dx = (x[2] - x[0]).toDouble(), dy = (x[3] - x[1]).toDouble();
          return _sade(math.sqrt(dx * dx + dy * dy));
        });
      case 'açı':
        return _k(ad, 4, (x) {
          if (x[2] == x[0] && x[3] == x[1]) {
            throw TydHata('İki nokta aynı yerde; aradaki açı bulunamaz.');
          }
          final dx = (x[2] - x[0]).toDouble(), dy = (x[3] - x[1]).toDouble();
          return _sade(_yuv12(math.atan2(dy, dx) * 180 / math.pi));
        });
    }
    throw TydHata('matematik kitaplığında "$ad" diye bir şey yok.');
  }
}

TydYerlesik _y(String ad, int enAz, int? enCok, Yerlesik f, {List<String> adlar = const []}) =>
    TydYerlesik(ad, enAz, enCok, f, adlar: adlar);

Object? tydUye(Object? nesne, String ad) {
  if (nesne is TydNesne) return nesne.uye(ad);
  if (nesne is Map) {
    switch (ad) {
      case 'al':
        return _y(ad, 1, 2, (a) {
          final k = _anahtar(a[0]);
          if (nesne.containsKey(k)) return nesne[k];
          if (a.length > 1 && !identical(a[1], tydYok)) return a[1];
          throw TydHata('Sözlükte ${_icYazi(a[0])} yok.');
        });
      case 'koy':
        return _y(ad, 2, 2, (a) {
          nesne[tydSozlukAnahtari(a[0])] = a[1];
          return null;
        });
      case 'içerir':
        return _y(ad, 1, 1, (a) => nesne.containsKey(_anahtar(a[0])));
      case 'çıkar':
        return _y(ad, 1, 1, (a) {
          final k = _anahtar(a[0]);
          if (!nesne.containsKey(k)) {
            throw TydHata('Sözlükte ${_icYazi(a[0])} yok; çıkarılamadı.');
          }
          nesne.remove(k);
          return null;
        });
      case 'anahtarlar':
        return _y(ad, 0, 0, (a) => List<Object?>.of(nesne.keys));
      case 'değerler':
        return _y(ad, 0, 0, (a) => List<Object?>.of(nesne.values));
    }
    throw TydHata('sözlük türünde "$ad" diye bir şey yok.');
  }
  if (nesne is TydKopruNesne) {
    final f = nesne.al[ad];
    if (f == null) throw TydHata('"$ad" bu köprüde yok.');
    return tydDisaridan(f(nesne.n));
  }
  if (nesne is List) {
    switch (ad) {
      case 'ekle':
        return _y(ad, 1, 1, (a) {
          nesne.add(a[0]);
          return null;
        });
      case 'çıkar':
        return _y(ad, 1, 1, (a) {
          final i = nesne.indexWhere((e) => esit(e, a[0]));
          if (i < 0) throw TydHata('${yaziya(a[0])} listede yok; çıkarılamadı.');
          nesne.removeAt(i);
          return null;
        });
      case 'içerir':
        return _y(ad, 1, 1, (a) => nesne.any((e) => esit(e, a[0])));
      case 'sırala':
        return _y(ad, 0, 1, (a) {
          final gore = a.isNotEmpty && !identical(a[0], tydYok) ? a[0] : null;
          // Kararlı sıralama: anahtar bir kez hesaplanır, eşitlerde eski sıra korunur.
          final ciftler = [
            for (var i = 0; i < nesne.length; i++)
              (i, gore == null ? nesne[i] : tydCagir(gore, [nesne[i]]), nesne[i])
          ];
          _siraDenetle(ciftler.map((c) => c.$2));
          _siraAnahtarlari = {};
          ciftler.sort((p, q) {
            final c = tydSiraKarsilastir(p.$2, q.$2);
            return c != 0 ? c : p.$1.compareTo(q.$1);
          });
          _siraAnahtarlari = null;
          nesne
            ..clear()
            ..addAll(ciftler.map((c) => c.$3));
          return null;
        }, adlar: const ['göre']);
      case 'süz':
        return _y(ad, 1, 1,
            (a) => <Object?>[for (final x in List.of(nesne)) if (tydCagir(a[0], [x]) == true) x]);
      case 'dönüştür':
        return _y(ad, 1, 1, (a) => <Object?>[for (final x in List.of(nesne)) tydCagir(a[0], [x])]);
      case 'bul':
        return _y(ad, 1, 1, (a) {
          for (final x in List.of(nesne)) {
            if (tydCagir(a[0], [x]) == true) return x;
          }
          return null;
        });
      case 'parça':
        return _y(ad, 2, 2, (a) {
          final r = _parcaAraligi(nesne.length, a[0], a[1]);
          return r == null ? <Object?>[] : List<Object?>.of(nesne.getRange(r.$1, r.$2));
        });
      case 'ilk':
        return _y(ad, 0, 0, (a) {
          if (nesne.isEmpty) throw TydHata('Liste boş; ilk öğe yok.');
          return nesne.first;
        });
      case 'son':
        return _y(ad, 0, 0, (a) {
          if (nesne.isEmpty) throw TydHata('Liste boş; son öğe yok.');
          return nesne.last;
        });
      case 'sıra':
        return _y(ad, 1, 1, (a) => nesne.indexWhere((e) => esit(e, a[0])) + 1);
      case 'birleştir':
        return _y(ad, 0, 1, (a) => nesne.map(yaziya).join(a.isEmpty ? '' : yaziya(a[0])));
      case 'ekle_başa':
        return _y(ad, 1, 1, (a) {
          nesne.insert(0, a[0]);
          return null;
        });
      case 'boş_mu':
        return _y(ad, 0, 0, (a) => nesne.isEmpty);
      case 'ters':
        return _y(ad, 0, 0, (a) {
          final t = nesne.reversed.toList();
          nesne
            ..clear()
            ..addAll(t);
          return null;
        });
      case 'öğe':
        return _y(ad, 1, 1, (a) {
          final s = tydSayiMi(a[0]) ? _tamla(a[0]!) : a[0];
          if (s is! int || s < 1 || s > nesne.length) {
            throw TydHata('Listede ${yaziya(s)}. öğe yok, listede ${nesne.length} öğe var.');
          }
          return nesne[s - 1];
        });
      case 'koy':
        return _y(ad, 2, 2, (a) {
          final s = tydSayiMi(a[0]) ? _tamla(a[0]!) : a[0];
          if (s is! int || s < 1 || s > nesne.length) {
            throw TydHata('Listede ${yaziya(s)}. öğe yok, listede ${nesne.length} öğe var.');
          }
          nesne[s - 1] = a[1];
          return null;
        });
    }
    throw TydHata('liste türünde "$ad" diye bir şey yok.');
  }
  if (nesne is String) {
    switch (ad) {
      case 'büyük':
        return _y(ad, 0, 0, (a) => buyuk(nesne));
      case 'küçük':
        return _y(ad, 0, 0, (a) => kucuk(nesne));
      case 'böl':
        return _y(ad, 0, 1, (a) => a.isEmpty
            ? List<Object?>.of(nesne.trim().split(RegExp(r'\s+')).where((e) => e.isNotEmpty))
            : yaziya(a[0]).isEmpty
                ? <Object?>[for (final h in nesne.runes) String.fromCharCode(h)]
                : List<Object?>.of(nesne.split(yaziya(a[0]))));
      case 'içerir':
        return _y(ad, 1, 1, (a) => nesne.contains(yaziya(a[0])));
      case 'değiştir':
        return _y(ad, 2, 2, (a) => nesne.replaceAll(yaziya(a[0]), yaziya(a[1])));
      case 'kırp':
        return _y(ad, 0, 0, (a) => nesne.trim());
      case 'başlıyor_mu':
        return _y(ad, 1, 1, (a) => nesne.startsWith(yaziya(a[0])));
      case 'bitiyor_mu':
        return _y(ad, 1, 1, (a) => nesne.endsWith(yaziya(a[0])));
      case 'parça':
        return _y(ad, 2, 2, (a) {
          final h = _harfler(nesne);
          final r = _parcaAraligi(h?.length ?? nesne.length, a[0], a[1]);
          if (r == null) return '';
          return h == null ? nesne.substring(r.$1, r.$2) : String.fromCharCodes(h, r.$1, r.$2);
        });
      case 'tekrar':
        return _y(ad, 1, 1, (a) {
          final n = _adet(a[0], 'tekrar');
          return n <= 0 ? '' : nesne * n;
        });
      case 'harfler':
        return _y(ad, 0, 0, (a) => <Object?>[for (final r in nesne.runes) String.fromCharCode(r)]);
      case 'boş_mu':
        return _y(ad, 0, 0, (a) => nesne.isEmpty);
    }
    throw TydHata('yazı türünde "$ad" diye bir şey yok.');
  }
  throw TydHata('"$ad" diye bir şey bulamadım.');
}

/// sırala: sayılar ve yazılar karışıksa sıralanamaz (Python, JS ve Godot'ta da aynı ileti).
void _siraDenetle(Iterable<Object?> degerler) {
  var sayi = false, yazi = false;
  for (final d in degerler) {
    if (d is String) {
      yazi = true;
    } else if (tydSayiMi(d)) {
      sayi = true;
    }
  }
  if (sayi && yazi) throw TydHata('Liste sıralanamıyor: sayı ile yazı karşılaştırılamaz.');
}

/// parça(baş, son): 1'den sayılır, iki uç dahil; taşan uçlar kırpılır. Boşsa null.
(int, int)? _parcaAraligi(int n, Object? bas, Object? son) {
  final i = math.max(_adet(bas, 'parça'), 1) - 1;
  final j = math.max(math.min(_adet(son, 'parça'), n), 0);
  return i >= j ? null : (i, j);
}

/// Sayı girdisi; 2 üzeri 53'ten büyük tam sayı ondalığa çevrilir (karekök, sin ...).
num _sayi(Object? x, String ad) {
  final n = _sayiYaDaBuyuk(x, ad);
  return n is num ? n : _ondalik(n);
}

/// Sayı girdisi olduğu gibi: num ya da BigInt.
Object _sayiYaDaBuyuk(Object? x, String ad) {
  if (x is num || x is BigInt) return x!;
  throw TydHata('"$ad" bir sayı bekliyor; burada ${turAdi(x)} var.');
}

/// Okuldaki gibi yuvarlar: yarım yukarı gider (2.5 → 3, 2.675 → 2.68, -2.5 → -3).
Object? _yuvarla(Object x, int basamak) {
  if (x is BigInt) {
    if (basamak >= 0) return x;
    if (basamak < -30103) return 0;
    final kat = BigInt.from(10).pow(-basamak);
    final y = (x.abs() * BigInt.two + kat) ~/ (kat * BigInt.two) * kat;
    return tydTamSayi(x.isNegative ? -y : y);
  }
  x as num;
  if (x is int && basamak >= 0) return x;
  if (!x.isFinite) return x;
  final kat = math.pow(10.0, basamak);
  final k = x.abs() * kat;
  if (k >= tydTamSinir / 2 || basamak >= 0 && x == x.truncateToDouble()) return tydSade(x); // yuvarlanacak basamağı kalmamış
  // Önce 15 basamağa: 2.675 * 100 = 267.49999999999994 aslında 267.5'tir.
  // 14 basamaktan uzunsa artığa yer yoktur: olduğu gibi yuvarlanır.
  final b = ((k >= 1e14 ? k : double.parse(k.toStringAsPrecision(15))) + 0.5).floorToDouble();
  return b == 0 ? 0 : tydSade(x < 0 ? -(b / kat) : b / kat);
}

Object? _uc(List<Object?> a, bool Function(int) daha) {
  final l = a.length == 1 && a[0] is List ? a[0] as List : a;
  if (l.isEmpty) throw TydHata('Boş listede en büyük/en küçük yok.');
  var en = l.first;
  for (final x in l.skip(1)) {
    final c = tydSayiMi(x) && tydSayiMi(en)
        ? _sayiSirasi(x!, en!) ?? 0
        : x is String && en is String
            ? tydYaziKarsilastir(x, en)
            : x is TydSirali && en is TydSirali && x.runtimeType == en.runtimeType
            ? x.compareTo(en)
            : throw TydHata('${turAdi(x)} ile ${turAdi(en)} karşılaştırılamaz.');
    if (daha(c)) en = x;
  }
  return en;
}

/// sayıya("3,5"): bütün hedeflerde aynı biçim geçerlidir ("0x10", "NaN" sayı değildir).
final RegExp _sayiBicimi = RegExp(r'^[+-]?([0-9]+\.?[0-9]*|\.[0-9]+)([eE][+-]?[0-9]+)?$');

final RegExp _tamBicimi = RegExp(r'^([+-]?)0*([0-9]+)$');

Object? _sayiOku(Object? x) {
  final m = yaziya(x).trim().replaceFirst(',', '.');
  if (!_sayiBicimi.hasMatch(m)) return null;
  final tam = _tamBicimi.firstMatch(m);
  if (tam != null) {
    final r = tam.group(2)!;
    if (r.length > 30103) throw TydHata(_buyudu);
    if (r.length > 15) return tydTamSayi(BigInt.parse('${tam.group(1) == '-' ? '-' : ''}$r'));
    return int.parse(tam.group(1) == '-' ? '-$r' : r);
  }
  return double.parse(m.endsWith('.') ? '${m}0' : m.replaceFirst('.e', '.0e'));
}

/// giriş kutusuna yazılan: sayı tutan değer sayı kalır. Yazılan (boş, "-", "12a") sayı olarak
/// okunamıyorsa değer son sayısını korur; yazı tutan değer yazılanı olduğu gibi alır.
Object? tydBag(Object? eski, Object? yeni) =>
    tydSayiMi(eski) && yeni is String ? _sayiOku(yeni) ?? eski : yeni;

List<Object?> _ondalikAralik(double x, double y, double adim) {
  final n = (y - x) / adim;
  return [
    if (n >= 0)
      for (var i = 0; i <= (n + 1e-9).floor(); i++)
        tydSade(double.parse((x + i * adim).toStringAsFixed(10))),
  ];
}

/// İki uç da dahil rastgele tam sayı; rastgele(6, 1) de olur.
Object _rastgeleTam(Object x, Object y) {
  if (x is int && y is int) {
    final n = (y - x).abs() + 1;
    if (n <= 1 << 30) return math.min(x, y) + _rastgele.nextInt(n);
    if (n < tydTamSinir) return math.min(x, y) + (_rastgele.nextDouble() * n).floor();
  }
  final a = _tamDeger(x)!, b = _tamDeger(y)!;
  final n = (b - a).abs() + BigInt.one;
  var r = BigInt.zero;
  for (var i = 0; i < n.bitLength + 24; i += 24) {
    r = (r << 24) + BigInt.from(_rastgele.nextInt(1 << 24));
  }
  return tydTamSayi((a < b ? a : b) + r % n);
}

final Map<String, TydYerlesik> tydYerlesikler = {
  'uzunluk': _y('uzunluk', 1, 1, (a) {
    final x = a[0];
    if (x is List) return x.length;
    if (x is Map) return x.length;
    if (x is String) return tydHarfSayisi(x);
    throw TydHata('${turAdi(x)} türünün uzunluğu olmaz.');
  }),
  'liste': _y('liste', 0, null, (a) => List<Object?>.of(a)),
  'sayıya': _y('sayıya', 1, 1, (a) {
    final x = a[0];
    if (tydSayiMi(x)) return x;
    return _sayiOku(x) ?? (throw TydHata('"${yaziya(x)}" bir sayıya çevrilemiyor.'));
  }),
  'yazıya': _y('yazıya', 1, 1, (a) => yaziya(a[0])),
  'girdi': _y('girdi', 0, 1, (a) {
    final g = tydGirdi;
    if (g == null) {
      throw TydHata('Pencereli programda girdi kullanılamaz; giriş öğesini kullanın.');
    }
    return g(a.isEmpty ? '' : yaziya(a[0]));
  }),
  'rastgele': _y('rastgele', 2, 2, (a) {
    final x = _tamla(_sayiYaDaBuyuk(a[0], 'rastgele')), y = _tamla(_sayiYaDaBuyuk(a[1], 'rastgele'));
    return _rastgeleTam(x is num ? x.toInt() : x, y is num ? y.toInt() : y);
  }),
  'aralık': _y('aralık', 1, 3, (a) {
    Object al(int i) => _tamla(_sayiYaDaBuyuk(a[i], 'aralık'));
    Object x = 1, y = al(0);
    if (a.length >= 2 && !identical(a[1], tydYok)) {
      x = y;
      y = al(1);
    }
    final adim = a.length >= 3 && !identical(a[2], tydYok) ? al(2) : 1;
    if (adim == 0) throw TydHata("aralık'ın adımı 0 olamaz.");
    if (x is int && y is int && adim is int) {
      return adim > 0
          ? <Object?>[for (var i = x; i <= y; i += adim) i]
          : <Object?>[for (var i = x; i >= y; i += adim) i];
    }
    if (x is BigInt || y is BigInt || adim is BigInt) {
      final bas = _tamDeger(x), son = _tamDeger(y), adimB = _tamDeger(adim);
      if (bas != null && son != null && adimB != null) {
        return <Object?>[
          for (var i = bas; adimB.isNegative ? i >= son : i <= son; i += adimB) tydTamSayi(i)
        ];
      }
    }
    // aralık(0, 1, adım: 0.25): 0, 0.25, 0.5, 0.75, 1 (küçük yuvarlama artıkları temizlenir)
    return _ondalikAralik(_ondalik(x), _ondalik(y), _ondalik(adim));
  }, adlar: const ['başlangıç', 'bitiş', 'adım']),
  'yuvarla': _y('yuvarla', 1, 2, (a) {
    final x = _sayiYaDaBuyuk(a[0], 'yuvarla');
    final b = a.length > 1 ? _adet(a[1], 'yuvarla') : 0;
    return _yuvarla(x, b);
  }),
  'mutlak': _y('mutlak', 1, 1, (a) {
    final x = _sayiYaDaBuyuk(a[0], 'mutlak');
    return x is BigInt ? x.abs() : (x as num).abs();
  }),
  'en_büyük': _y('en_büyük', 1, null, (a) => _uc(a, (c) => c > 0)),
  'en_küçük': _y('en_küçük', 1, null, (a) => _uc(a, (c) => c < 0)),
  'hata_ver': _y('hata_ver', 1, 1, (a) => throw TydHata(yaziya(a[0]))),
  'toplam': _y('toplam', 1, 1, (a) {
    final l = a[0];
    if (l is! List) throw TydHata('toplam bir liste bekliyor.');
    Object t = 0;
    for (final x in l) {
      t = _topla(t, _sayiYaDaBuyuk(x, 'toplam'));
    }
    return t;
  }),
};

// ------------------------------------------------------------------ yorumlayıcı
// Bloğu erken bitiren deyimler. Fırlatılmaz, blok() ve deyim() bunları değer olarak döndürür
// (null: sonuna kadar çalıştı): web sayfasında her fırlatma, komut çağırmaktan yüz kat uzun sürer.
class _Dur {
  const _Dur();
}

class _Sonraki {
  const _Sonraki();
}

class _Ver {
  final Object? deger;
  const _Ver(this.deger);
}

class Ortam {
  final Map<String, Object?> d = {};
  final Ortam? ust;
  Ortam([this.ust]);
  Ortam? bulan(String ad) {
    Ortam? o = this;
    while (o != null) {
      if (o.d.containsKey(ad)) return o;
      o = o.ust;
    }
    return null;
  }
}

class Yorumlayici {
  final Map<String, Object?> program = {};
  final Set<String> programAdlari;
  final Map<String, Map> hesaplananlar = {};
  final Map<String, List> stiller = {};
  final Map<String, Map> ogeTanimlari = {};      // öğe Ad(...): (kendi öğeler)
  Map? tema;
  Map? pencere;

  Yorumlayici(Iterable programAdlari, {void Function(String)? cikti})
      : programAdlari = programAdlari.map((e) => e.toString()).toSet() {
    if (cikti != null) tydCikti = cikti;
    tydKomutCagirici = (k, arg) => komutCagir(k, arg);
  }

  void calistir(List govde) => blok(govde, null);

  Object? blok(List govde, Ortam? o) {
    for (final d in govde) {
      final cikis = deyim(d as Map, o);
      if (cikis != null) return cikis;
    }
    return null;
  }

  /// Olay bloğu (tıklanınca, zamanlayıcı ...): `ver` bloğu bitirir.
  void olay(List govde, Ortam o) {
    tydAdim = 0;
    blok(govde, o);
  }

  /// Eşzamansız köprü komutunu bekleyen olay bloğu.
  Future<void> olayB(List govde, Ortam o) async {
    tydAdim = 0;
    await blokB(govde, o);
  }

  Object? deyim(Map d, Ortam? o) {
    tydSatir = (d['s'] as int?) ?? tydSatir;
    final sinir = tydAdimSiniri;
    if (sinir != null && ++tydAdim > sinir) tydSinirDoldu();
    try {
      return _deyim(d, o);
    } on TydHata catch (h) {
      if (h.satir == 0) h.satir = (d['s'] as int?) ?? 0;
      rethrow;
    } on TydDurduruldu {
      rethrow;
    } on StackOverflowError {
      throw TydHata(tydDerinlik,
          (d['s'] as int?) ?? 0);
    } catch (e) {
      throw TydHata('Beklenmedik bir sorun: $e', (d['s'] as int?) ?? 0);
    }
  }

  Object? _deyim(Map d, Ortam? o) {
    switch (d['t']) {
      case 'atama':
        final deger = ifade(d['deger'] as Map, o);
        final h = d['hedef'] as Map;
        if (h['t'] == 'üye') {
          tydKopruAta(ifade(h['nesne'] as Map, o), h['ad'] as String, deger);
          return null;
        }
        if (h['t'] != 'ad') throw TydHata('Bu değer değiştirilemiyor.');
        ata(h['ad'] as String, deger, o);
      case 'köprü':
        // Köprünün javascript karşılığı (yalnızca web sayfasında: web_kopru.dart bağlar).
        final yukle = tydKopruYukleyici;
        final ozet = d['ozet'] as Map;
        if (yukle == null) {
          throw TydHata('"${ozet['ad']}" köprüsü JavaScript paketine bağlı; yalnızca web '
              'sayfasında çalışır.');
        }
        program[d['ad'] as String] = yukle(ozet);
      case 'alan':
        program[d['ad'] as String] = tydAlanAc(d['alan'] as String);
      case 'dosyalar':
        tydDosyalar = [for (final a in d['adlar'] as List) a as String];
      case 'hesapla':
        hesaplananlar[d['ad'] as String] = d['deger'] as Map;
      case 'yazdır':
        tydYazdir([for (final x in d['degerler'] as List) ifade(x as Map, o)]);
      case 'ver':
        return _Ver(d['deger'] == null ? null : ifade(d['deger'] as Map, o));
      case 'dur':
        return const _Dur();
      case 'sonraki':
        return const _Sonraki();
      case 'ifade':
        ifade(d['ifade'] as Map, o);
      case 'eğer':
        for (final kol in d['kollar'] as List) {
          final k = kol[0];
          if (k == null || kosul(k as Map, o)) {
            return blok(kol[1] as List, o);
          }
        }
      case 'tekrar':
        final n = tydKez(ifade(d['sayi'] as Map, o));
        for (var i = 0; i < n; i++) {
          final cikis = blok(d['govde'] as List, o);
          if (cikis is _Ver) return cikis;
          if (cikis is _Dur) break;
        }
      case 'her':
        for (final x in tydGez(ifade(d['liste'] as Map, o))) {
          ata(d['ad'] as String, x, o);
          final cikis = blok(d['govde'] as List, o);
          if (cikis is _Ver) return cikis;
          if (cikis is _Dur) break;
        }
      case 'iken':
        while (kosul(d['kosul'] as Map, o)) {
          final cikis = blok(d['govde'] as List, o);
          if (cikis is _Ver) return cikis;
          if (cikis is _Dur) break;
        }
      case 'komut':
        program[d['ad'] as String] = TydKomut(
            d['ad'] as String, d['girdiler'] as List, d['govde'] as List,
            bekler: d['eş'] == true);
      case 'tür':
        program[d['ad'] as String] = turKur(d);
      case 'dene':
        try {
          return blok(d['govde'] as List, o);
        } on TydHata catch (h) {
          final geri = _hataAc(h.mesaj, o);
          try {
            return blok(d['olmazsa'] as List, o);
          } finally {
            geri();
          }
        }
      case 'tema':
        tema = d;
      case 'stil':
        stiller[d['ad'] as String] = d['ayarlar'] as List;
      case 'pencere':
        pencere = d;
      case 'öğe_tanım':
        ogeTanimlari[d['ad'] as String] = d;
      default:
        throw TydHata('Bu deyimi çalıştıramıyorum: ${d['t']}');
    }
    return null;
  }

  TydTur turKur(Map d) {
    final alanlar = [for (final a in d['alanlar'] as List) (a as Map)['ad'] as String];
    final varsayilanlar = <String, Object? Function()>{
      for (final a in d['alanlar'] as List)
        if ((a as Map)['varsayilan'] != null)
          a['ad'] as String: () => ifade(a['varsayilan'] as Map, null),
    };
    final komutlar = <String, TydTurKomutu>{};
    for (final k in d['komutlar'] as List) {
      final km = k as Map;
      final girdiler = km['girdiler'] as List;
      final komut = TydKomut(km['ad'] as String, girdiler, km['govde'] as List);
      komutlar[komut.ad] = TydTurKomutu(
          girdiler.where((g) => (g as Map)['varsayilan'] == null).length,
          girdiler.length,
          [for (final g in girdiler) (g as Map)['ad'] as String],
          (bu, arg) => komutCagir(komut, arg, const {}, bu));
    }
    return TydTur((d['gorunen'] ?? d['ad']) as String, alanlar, varsayilanlar, komutlar);
  }

  void ata(String ad, Object? deger, Ortam? o) {
    if (o == null) {
      program[ad] = deger;
      return;
    }
    final bulan = o.bulan(ad);
    if (bulan != null) {
      bulan.d[ad] = deger;
    } else if (programAdlari.contains(ad)) {
      program[ad] = deger;
    } else {
      o.d[ad] = deger;
    }
  }

  /// olmazsa bloğunun hata'sı yalnızca o blokta geçerlidir: eski değeri geri koyan işlevi döndürür
  /// (iç içe olmazsa dıştakinin iletisini, programın kendi hata değerini bozmaz).
  void Function() _hataAc(String mesaj, Ortam? o) {
    final yer = o == null ? program : o.bulan('hata')?.d ?? (programAdlari.contains('hata') ? program : o.d);
    final vardi = yer.containsKey('hata'), eski = yer['hata'];
    yer['hata'] = mesaj;
    return () => vardi ? yer['hata'] = eski : yer.remove('hata');
  }

  bool kosul(Map k, Ortam? o) => tydKosul(ifade(k, o));

  Object? ifade(Map d, Ortam? o) {
    switch (d['t']) {
      case 'sayı':
      case 'yazı':
      case 'sabit':
        return d['v'];
      case 'ad':
        return oku(d['ad'] as String, o);
      case 'tekli':
        final v = ifade(d['ic'] as Map, o);
        return d['op'] == '-' ? tydEksi(v) : tydDegil(v);
      case 'ikili':
        final op = d['op'] as String;
        if (op == 've' || op == 'veya') {
          final a = kosul(d['sol'] as Map, o);
          if (op == 've' && !a) return false;
          if (op == 'veya' && a) return true;
          return kosul(d['sag'] as Map, o);
        }
        return tydIslem(op, ifade(d['sol'] as Map, o), ifade(d['sag'] as Map, o));
      case 'çağrı':
        final hedef = ifade(d['hedef'] as Map, o);
        final arg = [for (final a in d['arg'] as List) ifade(a as Map, o)];
        final adli = <String, Object?>{
          for (final e in ((d['adli'] as Map?) ?? const {}).entries)
            e.key as String: ifade(e.value as Map, o),
        };
        if (hedef is TydKomut) return komutCagir(hedef, arg, adli);
        return tydCagirAdli(hedef, arg, adli);
      case 'üye':
        return tydUye(ifade(d['nesne'] as Map, o), d['ad'] as String);
      case 'biçimli':
        return tydBicim([for (final p in d['parcalar'] as List) ifade(p as Map, o)]);
      case 'sözlük':
        return tydSozluk([
          for (final c in d['ciftler'] as List) ...[
            ifade((c as List)[0] as Map, o),
            ifade(c[1] as Map, o),
          ]
        ]);
      case 'büyük_sayı':
        return tydTam(d['v'] as String);
    }
    throw TydHata('Bu ifadeyi anlayamadım: ${d['t']}');
  }

  Object? oku(String ad, Ortam? o) {
    final bulan = o?.bulan(ad);
    if (bulan != null) return bulan.d[ad];
    if (program.containsKey(ad)) return program[ad];
    final h = hesaplananlar[ad];
    if (h != null) return ifade(h, null);
    final y = tydYerlesikler[ad];
    if (y != null) return y;
    throw TydHata('"$ad" henüz bir değer almadı.');
  }

  Object? komutCagir(TydKomut k, List<Object?> arg,
      [Map<String, Object?> adli = const {}, TydKayit? bu]) {
    if (k.bekler) {
      throw TydHata('"${k.ad}" sonucunu beklemesi gereken bir komut; burada beklenemiyor.');
    }
    final cikis = blok(k.govde, _komutOrtami(k, arg, adli, bu));
    return cikis is _Ver ? cikis.deger : null;
  }

  Ortam _komutOrtami(TydKomut k, List<Object?> arg, Map<String, Object?> adli, TydKayit? bu) {
    final girdiler = k.girdiler;
    final enAz = girdiler.where((g) => g['varsayilan'] == null).length;
    if (adli.isEmpty) tydGirdiSayisi(k.ad, enAz, girdiler.length, arg.length);
    final o = Ortam();
    if (bu != null) o.d['bu'] = bu;
    for (var i = 0; i < girdiler.length; i++) {
      final g = girdiler[i] as Map;
      final ad = g['ad'] as String;
      if (i < arg.length && !identical(arg[i], tydYok)) {
        o.d[ad] = arg[i];
      } else if (adli.containsKey(ad)) {
        o.d[ad] = adli[ad];
      } else if (g['varsayilan'] != null) {
        o.d[ad] = ifade(g['varsayilan'] as Map, null);
      } else {
        throw TydHata('"${k.ad}" için "$ad" girdisi verilmedi.');
      }
    }
    return o;
  }

  // ---------------------------------------------------------------- eşzamansız yol
  // Web sayfasında köprünün eşzamansız komutu (Promise) beklenir. Ara temsilde beklenen
  // çağrıyı içeren deyim ve ifadeler "b" ile işaretlidir (turkod_ide/tyd/ara_temsil.py);
  // yalnızca onlar buradan çalışır, işaretsiz olanlar eşzamanlı yoldan (yukarıdaki işlevler).

  Future<void> calistirB(List govde) => blokB(govde, null);

  Future<Object?> blokB(List govde, Ortam? o) async {
    for (final d in govde) {
      final m = d as Map;
      final cikis = m['b'] == true ? await deyimB(m, o) : deyim(m, o);
      if (cikis != null) return cikis;
    }
    return null;
  }

  Future<Object?> deyimB(Map d, Ortam? o) async {
    tydSatir = (d['s'] as int?) ?? tydSatir;
    final sinir = tydAdimSiniri;
    if (sinir != null && ++tydAdim > sinir) tydSinirDoldu();
    try {
      return await _deyimB(d, o);
    } on TydHata catch (h) {
      if (h.satir == 0) h.satir = (d['s'] as int?) ?? 0;
      rethrow;
    } on TydDurduruldu {
      rethrow;
    } on StackOverflowError {
      throw TydHata(tydDerinlik,
          (d['s'] as int?) ?? 0);
    } catch (e) {
      throw TydHata('Beklenmedik bir sorun: $e', (d['s'] as int?) ?? 0);
    }
  }

  Future<Object?> _deyimB(Map d, Ortam? o) async {
    switch (d['t']) {
      case 'atama':
        final deger = await ifadeB(d['deger'] as Map, o);
        final h = d['hedef'] as Map;
        if (h['t'] == 'üye') {
          tydKopruAta(await ifadeB(h['nesne'] as Map, o), h['ad'] as String, deger);
          return null;
        }
        if (h['t'] != 'ad') throw TydHata('Bu değer değiştirilemiyor.');
        ata(h['ad'] as String, deger, o);
      case 'yazdır':
        final degerler = <Object?>[];
        for (final x in d['degerler'] as List) {
          degerler.add(await ifadeB(x as Map, o));
        }
        tydYazdir(degerler);
      case 'ver':
        return _Ver(d['deger'] == null ? null : await ifadeB(d['deger'] as Map, o));
      case 'ifade':
        await ifadeB(d['ifade'] as Map, o);
      case 'eğer':
        for (final kol in d['kollar'] as List) {
          final k = kol[0];
          if (k == null || tydKosul(await ifadeB(k as Map, o))) {
            return await blokB(kol[1] as List, o);
          }
        }
      case 'tekrar':
        final n = tydKez(await ifadeB(d['sayi'] as Map, o));
        for (var i = 0; i < n; i++) {
          final cikis = await blokB(d['govde'] as List, o);
          if (cikis is _Ver) return cikis;
          if (cikis is _Dur) break;
        }
      case 'her':
        for (final x in tydGez(await ifadeB(d['liste'] as Map, o))) {
          ata(d['ad'] as String, x, o);
          final cikis = await blokB(d['govde'] as List, o);
          if (cikis is _Ver) return cikis;
          if (cikis is _Dur) break;
        }
      case 'iken':
        while (tydKosul(await ifadeB(d['kosul'] as Map, o))) {
          final cikis = await blokB(d['govde'] as List, o);
          if (cikis is _Ver) return cikis;
          if (cikis is _Dur) break;
        }
      case 'dene':
        try {
          return await blokB(d['govde'] as List, o);
        } on TydHata catch (h) {
          final geri = _hataAc(h.mesaj, o);
          try {
            return await blokB(d['olmazsa'] as List, o);
          } finally {
            geri();
          }
        }
      default:
        return _deyim(d, o);
    }
    return null;
  }

  Future<Object?> ifadeB(Map d, Ortam? o) async {
    if (d['b'] != true) return ifade(d, o);
    switch (d['t']) {
      case 'tekli':
        final v = await ifadeB(d['ic'] as Map, o);
        return d['op'] == '-' ? tydEksi(v) : tydDegil(v);
      case 'ikili':
        final op = d['op'] as String;
        if (op == 've' || op == 'veya') {
          final a = tydKosul(await ifadeB(d['sol'] as Map, o));
          if (op == 've' && !a) return false;
          if (op == 'veya' && a) return true;
          return tydKosul(await ifadeB(d['sag'] as Map, o));
        }
        final sol = await ifadeB(d['sol'] as Map, o);
        return tydIslem(op, sol, await ifadeB(d['sag'] as Map, o));
      case 'çağrı':
        final hedef = await ifadeB(d['hedef'] as Map, o);
        final arg = <Object?>[];
        for (final a in d['arg'] as List) {
          arg.add(await ifadeB(a as Map, o));
        }
        final adli = <String, Object?>{};
        for (final e in ((d['adli'] as Map?) ?? const {}).entries) {
          adli[e.key as String] = await ifadeB(e.value as Map, o);
        }
        if (hedef is TydKomut) {
          return hedef.bekler ? await komutCagirB(hedef, arg, adli) : komutCagir(hedef, arg, adli);
        }
        final r = tydCagirAdli(hedef, arg, adli);
        return r is Future ? await r : r;      // köprünün eşzamansız komutu
      case 'üye':
        return tydUye(await ifadeB(d['nesne'] as Map, o), d['ad'] as String);
      case 'biçimli':
        final parcalar = <Object?>[];
        for (final p in d['parcalar'] as List) {
          parcalar.add(await ifadeB(p as Map, o));
        }
        return tydBicim(parcalar);
      case 'sözlük':
        final ogeler = <Object?>[];
        for (final c in d['ciftler'] as List) {
          ogeler.add(await ifadeB((c as List)[0] as Map, o));
          ogeler.add(await ifadeB(c[1] as Map, o));
        }
        return tydSozluk(ogeler);
    }
    return ifade(d, o);
  }

  Future<Object?> komutCagirB(TydKomut k, List<Object?> arg,
      [Map<String, Object?> adli = const {}]) async {
    final cikis = await blokB(k.govde, _komutOrtami(k, arg, adli, null));
    return cikis is _Ver ? cikis.deger : null;
  }
}

// ------------------------------------------------------------------ köprü
/// Köprünün dart karşılığı: Dart paketindeki kitaplık ya da nesne. Türkçe adlar `al` /
/// `ata` işlevleriyle paketin kendi adlarına bağlanır (dinamik çağrı).
/// Web sayfasında köprünün javascript karşılığını yükleyen işlev (web_kopru.dart kurar).
TydKopruNesne Function(Map ozet)? tydKopruYukleyici;

class TydKopruNesne {
  final Object? n;
  final Map<String, Object? Function(dynamic n)> al;
  final Map<String, void Function(dynamic n, Object? v)> ata;
  TydKopruNesne(this.n, this.al, this.ata);
  @override
  String toString() => n.toString();
}

List<Object?> tydKopruCoz(List<Object?> a) => [
      for (final x in a)
        x is TydKopruNesne ? x.n : x is BigInt && !_web && x.isValidInt ? x.toInt() : x
    ];

Object? tydKopruListe(Object? x) => x is Iterable && x is! List ? x.toList() : x;

void tydKopruAta(Object? nesne, String ad, Object? deger) {
  if (nesne is TydNesne) {
    nesne.ata(ad, deger);
    return;
  }
  if (nesne is TydKopruNesne && nesne.ata.containsKey(ad)) {
    nesne.ata[ad]!(nesne.n, deger is TydKopruNesne ? deger.n : deger);
    return;
  }
  throw TydHata('Bu değere "$ad" verilemez.');
}

// ------------------------------------------------------------------ kayıt ve JSON
// Masaüstündeki hazır kitaplıklar (hazir_kitapliklar.dart: dosya, veritabanı) ve her yerdeki
// internet kitaplığı (aşağıda) aynı kaydı ve aynı JSON dönüşümünü kullanır. Python karşılığı:
// kitaplik/standart.py Kayit, _tyd_den, _json_e.

/// JSON nesnesi (internetten gelen veri, veritabanı satırı): alanlarına noktayla ulaşılır
/// (kişi.ad).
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
  String toString() => 'kayıt(${a.entries.map((e) => '${e.key}: ${_icYazi(e.value)}').join(', ')})';
}

/// kaydet sözlüğü bu işaretle saklar: {"(sözlük)": {"Ece": 90}} (anahtarlarda sayı varsa
/// [[anahtar, değer], ...]). yükle onu yine sözlük olarak verir; işaretsiz JSON nesneleri
/// (internetten gelen veri, veritabanı satırı, kendi türünden nesne ...) kayıt olur.
const _sozlukIsareti = '(sözlük)';

/// JSON yazısını okur; int'e sığmayan tam sayılar yuvarlanmaz (BigInt olur).
Object? tydJsonOku(String metin) {
  if (!_uzunRakam.hasMatch(metin)) return jsonDecode(metin);
  final isaretli = metin.replaceAllMapped(_jsonParcasi, (m) {
    final p = m[0]!;
    return p.length > 15 && _jsonTam.hasMatch(p) ? '"$_jsonBuyuk$p"' : p;
  });
  return jsonDecode(isaretli, reviver: (_, v) => v is String && v.startsWith('\u0001tyd:')
      ? tydTamSayi(BigInt.parse(v.substring(5)))
      : v);
}

/// Değeri JSON yazısına çevirir (BigInt tam sayı olarak yazılır).
String tydJsonYaz(Object? x, {String? girinti}) {
  var buyuk = false;
  final metin = JsonEncoder.withIndent(girinti, (Object? n) {
    if (n is! BigInt) throw JsonUnsupportedObjectError(n);
    buyuk = true;
    return '\u0001tyd:$n';
  }).convert(x);
  return buyuk ? metin.replaceAllMapped(_jsonIsaretli, (m) => m[1]!) : metin;
}

const _jsonBuyuk = r'\u0001tyd:';
final _uzunRakam = RegExp(r'\d{16}');
final _jsonTam = RegExp(r'^-?\d+$');
final _jsonIsaretli = RegExp(r'"\\u0001tyd:(-?\d+)"');
final _jsonParcasi =
    RegExp(r'"[^"\\]*(?:\\.[^"\\]*)*"|-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?', dotAll: true);

/// JSON → TYD değeri: diziler liste, işaretli nesneler sözlük, öteki nesneler kayıt olur.
Object? tydJsondan(Object? x) {
  if (x is Map) {
    if (x.length == 1 && x.containsKey(_sozlukIsareti)) {
      final ic = x[_sozlukIsareti];
      if (ic is Map) {
        return <Object?, Object?>{for (final e in ic.entries) e.key: tydJsondan(e.value)};
      }
      if (ic is List &&
          ic.every((c) => c is List && c.length == 2 && (c[0] is String || tydSayiMi(c[0])))) {
        return <Object?, Object?>{for (final c in ic) _anahtar((c as List)[0]): tydJsondan(c[1])};
      }
    }
    return Kayit({for (final e in x.entries) e.key as String: tydJsondan(e.value)});
  }
  if (x is List) return [for (final e in x) tydJsondan(e)];
  return x;
}

/// TYD değeri → JSON. isaretli (kaydet): sözlük işaretiyle saklanır; işaretsiz (internet, SQL
/// değeri): sözlük düz JSON nesnesi olur. Kendi türünden nesne alanlarıyla saklanır; öteki
/// değerler (tarih ...) yazısıyla.
Object? tydJsona(Object? x, [bool isaretli = true]) {
  if (x is Kayit) return {for (final e in x.a.entries) e.key: tydJsona(e.value, isaretli)};
  if (x is Map) {
    if (!isaretli) {
      return {
        for (final e in x.entries)
          (e.key is String ? e.key as String : yaziya(e.key)): tydJsona(e.value, false)
      };
    }
    if (x.keys.every((k) => k is String)) {
      return {_sozlukIsareti: {for (final e in x.entries) e.key as String: tydJsona(e.value)}};
    }
    return {
      _sozlukIsareti: [
        for (final e in x.entries) [e.key, tydJsona(e.value)]
      ]
    };
  }
  if (x is TydKayit) {
    return {for (final a in x.tur.alanlar) a: tydJsona(x.d[a], isaretli)};
  }
  if (x is List) return [for (final e in x) tydJsona(e, isaretli)];
  if (x == null || x is String || tydSayiMi(x) || x is bool) return x;
  return yaziya(x);
}

// ------------------------------------------------------------------ internet
// kullan internet: al, veri_al, indir, gönder. Anlamı ve iletileri Python karşılığıyla
// (kitaplik/standart.py _Internet) aynıdır. Komutların sonucu hemen gelmez (Future): üretici
// (dart_uretici.py) ve ara temsil (ara_temsil.py "b") bu çağrıları bekler. İsteği gönderen
// işlev girişte kurulur: masaüstünde (EXE, oynatıcı) hazir_kitapliklar.dart dart:io ile, web
// sayfasında web_kopru.dart tarayıcının fetch'i ile.

/// Sitenin cevabı: durum kodu, gövdenin baytları ve Content-Type başlığı.
class TydInternetYaniti {
  final int durum;
  final List<int> govde;
  final String? icerikTuru;
  TydInternetYaniti(this.durum, this.govde, [this.icerikTuru]);
}

/// İstek gönderilemedi. tur: 'bağlantı' (bağlanamadı), 'zaman' (geç cevap) ya da 'tarayıcı'
/// (web sayfasında: site tarayıcıdan okunmaya izin vermiyor).
class TydInternetSorunu implements Exception {
  final String tur;
  TydInternetSorunu(this.tur);
}

typedef TydInternetIstegi = Future<TydInternetYaniti> Function(
    String adres, List<int>? veri, Duration sure);

/// İsteği gönderen işlev (veri verilirse POST, JSON). Kurulmadıysa internet burada çalışmaz.
TydInternetIstegi? tydInternetIstegi;

/// internet.indir'in dosyaya yazması (yalnızca masaüstü; web sayfası dosya yazamaz).
void Function(String dosya, List<int> veri)? tydInternetDosyaYazici;

const _internetNedenleri = {
  401: 'giriş gerekiyor',
  403: 'bu sayfaya izin yok',
  404: 'sayfa bulunamadı',
  429: 'çok sık istek yapıldı, biraz bekle',
  500: 'sitede bir sorun var',
  503: 'site şu an meşgul',
};

Future<TydInternetYaniti> _internetIstek(Object? adres, {List<int>? veri, int sure = 20}) async {
  final a = yaziya(adres).trim();
  final k = a.toLowerCase();
  if (!k.startsWith('http://') && !k.startsWith('https://')) {
    throw TydHata('"$a" bir internet adresine benzemiyor; https:// ile başlamalı.');
  }
  final istek = tydInternetIstegi;
  if (istek == null) throw TydHata('"internet" hazır kitaplığı burada çalışmıyor.');
  final TydInternetYaniti y;
  try {
    y = await istek(a, veri, Duration(seconds: sure));
  } on TydInternetSorunu catch (s) {
    throw TydHata(switch (s.tur) {
      'zaman' => '$a çok geç cevap verdi; internetini kontrol edip yeniden dene.',
      'tarayıcı' => '$a okunamadı: Bu site tarayıcıdan okunmaya izin vermiyor (ya da adres '
          'yanlış). Aynı program bilgisayarda çalışınca okuyabilir.',
      _ => '$a adresine bağlanamadım. İnternete bağlı mısın? Adres doğru mu?',
    });
  }
  if (y.durum >= 400) {
    throw TydHata('$a açılamadı: ${_internetNedenleri[y.durum] ?? 'site hata verdi'} '
        '(${y.durum}).');
  }
  return y;
}

/// Gövde yazıya: Content-Type'taki karakter kümesiyle (yoksa UTF-8); bozuk baytlar � olur.
String _internetYazisi(TydInternetYaniti y) {
  final m = RegExp(r'charset\s*=\s*"?([^";\s]+)', caseSensitive: false)
      .firstMatch(y.icerikTuru ?? '');
  final k = (m?.group(1) ?? 'utf-8').toLowerCase();
  if (k == 'iso-8859-1' || k == 'latin1' || k == 'latin-1' || k == 'l1') {
    return latin1.decode(y.govde, allowInvalid: true);
  }
  return utf8.decode(y.govde, allowMalformed: true);
}

/// JSON yazısı Python'un json.dumps'ı gibi (", " ve ": " ayraçlarıyla): her hedef aynı yazıyı
/// gönderir.
String _jsonMetni(Object? x) {
  if (x is Map) {
    return '{${x.entries.map((e) => '${jsonEncode(e.key)}: ${_jsonMetni(e.value)}').join(', ')}}';
  }
  if (x is List) return '[${x.map(_jsonMetni).join(', ')}]';
  return tydJsonYaz(x);
}

class TydInternet extends TydNesne {
  @override
  String get turAdi => 'internet kitaplığı';

  @override
  String toString() => 'internet kitaplığı';

  @override
  Object? uye(String ad) {
    switch (ad) {
      case 'al':
        return _y(ad, 1, 1, (a) async => _internetYazisi(await _internetIstek(a[0])));
      case 'veri_al':
        return _y(ad, 1, 1, (a) async {
          final metin = _internetYazisi(await _internetIstek(a[0]));
          final Object? veri;
          try {
            veri = tydJsonOku(metin);
          } on FormatException {
            throw TydHata('${yaziya(a[0])} veri (JSON) vermedi; yazı için internet.al kullan.');
          }
          return tydJsondan(veri);
        });
      case 'indir':
        return _y(ad, 2, 2, (a) async {
          final yaz = tydInternetDosyaYazici;
          if (yaz == null) {
            throw TydHata('Web sayfası bilgisayara dosya kaydedemez; internet.indir yerine '
                'internet.al ya da internet.veri_al kullan.');
          }
          final y = await _internetIstek(a[0], sure: 60);
          yaz(yaziya(a[1]), y.govde);
          return null;
        });
      case 'gönder':
        return _y(ad, 2, 2, (a) async {
          final govde = utf8.encode(_jsonMetni(tydJsona(a[1], false)));
          return _internetYazisi(await _internetIstek(a[0], veri: govde));
        });
    }
    throw TydHata('internet kitaplığında "$ad" diye bir şey yok.');
  }
}
