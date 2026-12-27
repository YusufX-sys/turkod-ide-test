// Web sayfasında köprünün javascript karşılığı: index.html paketleri yükleyip
// window.__tydPaketler'e koyar (turkod_ide/tyd_web.py); burada TYD'nin Türkçe adları
// paketin kendi adlarına bağlanır. Yalnızca web girişinden (web_giris.dart) kullanılır.
//
// Köprü özeti (turkod_ide/tyd/kopru.py ozet()): uyeler = {türkçe: [yabancı, çeşit,
// yabancı girdiler, türkçe girdiler, tür]}, turler = {TürAdı: uyeler}. Yabancı ad "a.b"
// yolu olabilir; ".new" ile biten ad yeni nesne kurar (new Sınıf(...)). bekleyen = ["ad",
// "Tür.ad"]: eşzamansız komutlar (Promise); sonuçları Future olur, yorumlayıcı bekler.
//
// kullan internet de burada tarayıcıya bağlanır (webInternetiKur): istekleri fetch gönderir;
// anlamı ve iletileri yorumlayici.dart TydInternet'te (masaüstüyle aynı kod).
import 'dart:async';
import 'dart:convert';
import 'dart:js_interop';
import 'dart:js_interop_unsafe';

import 'yorumlayici.dart';

/// web_giris.dart main() başında çağırır: kullan internet tarayıcının fetch'iyle çalışır.
/// Web sayfası dosya yazamaz: internet.indir Türkçe bir iletiyle durur.
void webInternetiKur() {
  tydAlanlar['internet'] = () => TydInternet();
  tydInternetIstegi = _fetchIstegi;
}

Future<TydInternetYaniti> _fetchIstegi(String adres, List<int>? veri, Duration sure) async {
  final secenekler = JSObject();
  if (veri != null) {
    final basliklar = JSObject();
    basliklar['Content-Type'] = 'application/json; charset=utf-8'.toJS;
    secenekler['method'] = 'POST'.toJS;
    secenekler['headers'] = basliklar;
    secenekler['body'] = utf8.decode(veri).toJS;
  }
  try {
    final yanit = await globalContext
        .callMethod<JSPromise<JSObject>>('fetch'.toJS, adres.toJS, secenekler)
        .toDart
        .timeout(sure);
    final durum = (yanit['status'] as JSNumber).toDartInt;
    final tur = (yanit['headers'] as JSObject)
        .callMethod<JSString?>('get'.toJS, 'content-type'.toJS)
        ?.toDart;
    final tampon = await yanit.callMethod<JSPromise<JSArrayBuffer>>('arrayBuffer'.toJS).toDart
        .timeout(sure);
    return TydInternetYaniti(durum, tampon.toDart.asUint8List(), tur);
  } on TimeoutException {
    throw TydInternetSorunu('zaman');
  } catch (_) {
    // fetch yalnızca "olmadı" der. Tarayıcı çevrimdışıysa bağlantı yoktur; değilse çoğunlukla
    // site tarayıcıdan okunmaya izin vermiyordur (CORS) ya da adres yanlıştır.
    final navigator = globalContext['navigator'];
    final cevrimici = navigator == null ? null : (navigator as JSObject)['onLine'];
    final cevrimdisi = cevrimici != null && cevrimici.typeofEquals('boolean') &&
        !(cevrimici as JSBoolean).toDart;
    throw TydInternetSorunu(cevrimdisi ? 'bağlantı' : 'tarayıcı');
  }
}

/// web_giris.dart main() başında çağırır.
void webKopruleriniKur() {
  tydKopruYukleyici = (Map ozet) {
    // npm paketi ya da C köprüsünün WebAssembly hâli (index.html "c:<kitaplık>" adıyla yükler)
    final hedefler = ozet['hedefler'] as Map;
    final hedef = (hedefler['javascript'] ?? 'c:${hedefler['c']}') as String;
    final paketler = globalContext['__tydPaketler'];
    final paket = paketler == null ? null : (paketler as JSObject)[hedef];
    if (paket == null) {
      throw TydHata('"$hedef" JavaScript paketi yüklenemedi (internet bağlantısını ya da paketin '
          'adını denetleyin).');
    }
    return _sar(paket as JSObject, ozet['uyeler'] as Map, ozet, '');
  };
}

/// (üst nesne, son ad, değer): "a.b.c" yolu; ilk adımda yoksa modülün default'una bakılır.
(JSObject, String, JSAny?) _yol(JSObject n, String yol) {
  var ust = n;
  JSAny? d = n;
  final parcalar = yol.split('.');
  for (var i = 0; i < parcalar.length; i++) {
    if (d == null || !d.typeofEquals('object') && !d.typeofEquals('function')) {
      return (ust, parcalar[i], null);
    }
    ust = d as JSObject;
    var s = ust[parcalar[i]];
    if (s == null && i == 0) {
      final varsayilan = ust['default'];
      if (varsayilan != null) {
        ust = varsayilan as JSObject;
        s = ust[parcalar[i]];
      }
    }
    d = s;
  }
  return (ust, parcalar.last, d);
}

JSAny? _js(Object? x) {
  if (x is TydKopruNesne) return x.n as JSAny?;
  if (x == null) return null;
  if (x is BigInt) return globalContext.callMethod<JSAny?>('BigInt'.toJS, '$x'.toJS);
  return x.jsify();
}

Object? _dart(JSAny? v) {
  if (v == null) return null;
  if (v.typeofEquals('string') || v.typeofEquals('number') || v.typeofEquals('boolean')) {
    return v.dartify();
  }
  if (v.typeofEquals('bigint')) {
    return tydTam(globalContext.callMethod<JSString>('String'.toJS, v).toDart);
  }
  if (v.instanceOfString('Array')) {
    return [for (final e in (v as JSArray<JSAny?>).toDart) _dart(e)];
  }
  return v;                                       // nesne: olduğu gibi (üyeleri köprüden)
}

Object? _donus(JSAny? v, String tur, Map ozet) {
  final turler = ozet['turler'] as Map;
  if (v != null && turler.containsKey(tur) && !v.typeofEquals('string') &&
      !v.typeofEquals('number') && !v.typeofEquals('boolean') && !v.typeofEquals('bigint')) {
    return _sar(v as JSObject, turler[tur] as Map, ozet, tur);
  }
  return _dart(v);
}

TydKopruNesne _sar(JSObject n, Map uyeler, Map ozet, String turAdi) {
  final bekleyen = (ozet['bekleyen'] as List?) ?? const [];
  final al = <String, Object? Function(dynamic)>{};
  final ata = <String, void Function(dynamic, Object?)>{};
  uyeler.forEach((tr, u) {
    final l = u as List;
    final ad = tr as String;
    final yabanci = l[0] as String;
    final cesit = l[1] as String;
    final tur = l[4] as String;
    if (cesit == 'komut') {
      al[ad] = (dynamic x) => TydYerlesik(ad, 0, null, (a) {
            final kur = yabanci.endsWith('.new');
            final (ust, son, f) = _yol(x as JSObject, kur ? yabanci.substring(0, yabanci.length - 4) : yabanci);
            if (f == null || !f.typeofEquals('function')) {
              throw TydHata('"$ad" köprüde var ama pakette "$yabanci" bulunamadı; paketin sürümü '
                  'farklı olabilir.');
            }
            final girdiler = [for (final g in a) _js(g)];
            final sonuc = kur
                ? (f as JSFunction).callAsConstructorVarArgs<JSObject>(girdiler)
                : ust.callMethodVarArgs<JSAny?>(son.toJS, girdiler);
            if (bekleyen.contains(turAdi.isEmpty ? ad : '$turAdi.$ad') &&
                sonuc != null && sonuc.instanceOfString('Promise')) {
              // eşzamansız komut: sonuç gelince çevrilir (yorumlayıcı Future'ı bekler)
              return (sonuc as JSPromise<JSAny?>).toDart.then((v) => _donus(v, tur, ozet));
            }
            return _donus(sonuc, tur, ozet);
          });
    } else {
      al[ad] = (dynamic x) {
        final (_, _, d) = _yol(x as JSObject, yabanci);
        return _donus(d, tur, ozet);
      };
      if (cesit == 'özellik') {
        ata[ad] = (dynamic x, Object? v) {
          final (ust, son, _) = _yol(x as JSObject, yabanci);
          ust[son] = _js(v);
        };
      }
    }
  });
  return TydKopruNesne(n, al, ata);
}
