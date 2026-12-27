// Programın hesabı pencereden ayrı yerde yapılır (ayri_program.dart: ayrı isolate; sunucu.dart:
// Python). Bekçi, programa gönderilen olaylara yanıt gelip gelmediğini izler: en eskisi bir
// saniyedir bekliyorsa pencerenin altında küçük bir bildirim ve Durdur düğmesi görünür.
//
// İletiler: giden her olayda "no" (sıra numarası) vardır. Yanıttaki "no", o numaraya kadar
// hepsinin bittiğini söyler. Eşzamansız olayda (internet) "sürer" gelir, sonu "bitti" ile bildirilir.
import 'dart:async';

import 'package:flutter/material.dart';

class _Is {
  final int adim;
  final bool tiklama;
  final bitince = Completer<void>();
  _Is(this.adim, this.tiklama);
}

class ProgramBekcisi extends ChangeNotifier {
  /// Durdur'a basıldı: `no` ve öncesi durur. Programa bu işlev ulaştırır.
  final void Function(int no) durdurIlet;

  /// Bekleyen eşzamansız iş varken program arada yoklanır (yanıt gelmezse hesap yapıyordur).
  final void Function(int no)? yokla;
  ProgramBekcisi({required this.durdurIlet, this.yokla});

  static const _adimSuresi = Duration(milliseconds: 100);

  /// Kaç adım (0.1 saniye) yanıtsız kalınca bildirim görünür.
  static const sabir = 10;

  int _no = 0, _adim = 0, _bos = 0, _sonucAdimi = 0, _durdurNo = 0, _durdurAdimi = 0;
  int _atlanan = 0, _sonYoklama = 0;
  bool _durdu = false, _zamanlayiciDurdu = false;
  Timer? _saat;
  final _bekleyen = <int, _Is>{}; // eklenme sırasıyla
  final _suren = <int, _Is>{};
  bool _kapali = false;

  bool mesgul = false, durduruluyor = false;
  String? _sonuc;

  int get sonNo => _no;

  bool get bosta => _bekleyen.isEmpty && _suren.isEmpty;

  /// Program şu an hesap yapıyor ya da sırada olay var (internetten yanıt beklemek sayılmaz).
  bool get calisiyor => _bekleyen.isNotEmpty;

  /// [no] ve öncesinden yanıtı gelmemiş iş var.
  bool bekliyor(int no) => _bekleyen.isNotEmpty && _bekleyen.keys.first <= no;

  /// Satır satır hata ayıklanan program durduğu yerde bekler: bildirim gösterilmez.
  set kapali(bool k) => _kapali = k;

  String? get metin {
    if (durduruluyor) {
      return _adim - _durdurAdimi < 30
          ? 'Durduruluyor…'
          : 'Durduruluyor… Program elindeki işi bitirince duracak.';
    }
    if (!mesgul) return _sonuc;
    final sirada = _bekleyen.values.skip(1).any((i) => i.tiklama);
    return 'Program hesap yapıyor…${sirada ? ' Bastıkların sırada bekliyor.' : ''}';
  }

  /// Yeni bir ileti gidiyor: sıra numarası.
  int yeni({bool tiklama = false}) {
    _bekleyen[++_no] = _Is(_adim, tiklama);
    _saat ??= Timer.periodic(_adimSuresi, (_) => _ilerle());
    return _no;
  }

  /// Ekranın olaylarını gönderen işlev: numara verir; dönen Future olay bitince tamamlanır
  /// (zamanlayıcı, önceki turu bitmeden yenisini başlatmaz).
  Future<void> Function(Map<String, Object?>) gonderici(void Function(Map<String, Object?>) ilet) =>
      (m) {
        final no = yeni(tiklama: const {'tıklanınca', 'gönderilince'}.contains(m['ad']));
        final bitince = _bekleyen[no]!.bitince.future;
        ilet({...m, 'no': no});
        return bitince;
      };

  /// Programdan gelen yanıt.
  void al(Map m) {
    if (m['atlandı'] == true && (_bekleyen[m['no']]?.tiklama ?? false)) _atlanan++;
    if (m['durduruldu'] == true) {
      _durdu = true;
      if (m['zamanlayıcı'] == true) _zamanlayiciDurdu = true;
    }
    final no = m['no'];
    if (no is int) {
      for (final n in _bekleyen.keys.takeWhile((n) => n <= no).toList()) {
        final i = _bekleyen.remove(n)!;
        if (n == no && m['sürer'] == true) {
          _suren[n] = i;
        } else {
          i.bitince.complete();
        }
      }
      if (durduruluyor && no >= _durdurNo) _durdurmaBitti();
    }
    _suren.remove(m['bitti'])?.bitince.complete();
    if (bosta && !mesgul && _sonuc == null) _dur();
  }

  /// Düğme görünür mü? İş hemen durmadıysa biraz sonra yeniden basılabilir (olay durdu ama
  /// arkasından ekranın hesabı da uzun sürüyor olabilir).
  bool get durdurulabilir =>
      durduruluyor ? _adim - _durdurAdimi >= 30 : mesgul;

  void durdur() {
    if (!durdurulabilir) return;
    durduruluyor = true;
    _durdurNo = _no;
    _durdurAdimi = _adim;
    _atlanan = 0;
    _durdu = _zamanlayiciDurdu = false;
    durdurIlet(_no);
    notifyListeners();
  }

  void _durdurmaBitti() {
    durduruluyor = false;
    mesgul = false;
    _sonuc = !_durdu && _atlanan == 0
        ? null                       // iş, düğmeye basılırken zaten bitmişti
        : 'Durdurdum. Programı kullanmaya devam edebilirsin.'
            '${_zamanlayiciDurdu ? ' Zamanlayıcı da durdu.' : ''}'
            '${_atlanan > 0 ? ' Sırada bekleyen $_atlanan tıklama yapılmadı.' : ''}';
    _sonucAdimi = _adim;
    notifyListeners();
  }

  void _ilerle() {
    final onceki = metin;
    _adim++;
    if (_bekleyen.isNotEmpty) {
      _bos = 0;
      if (!_kapali && !mesgul && _adim - _bekleyen.values.first.adim >= sabir) {
        mesgul = true;
        _sonuc = null;
      }
    } else if (mesgul && ++_bos >= 3) {
      mesgul = false;                // kısa aralarla çalışan işte bildirim yanıp sönmesin
    }
    if (_sonuc != null && _adim - _sonucAdimi >= 50) _sonuc = null;
    if (_suren.isNotEmpty && yokla != null && _bekleyen.isEmpty && _adim - _sonYoklama >= 5) {
      _sonYoklama = _adim;
      yokla!(yeni());
    }
    if (metin != onceki) notifyListeners();
    if (bosta && !mesgul && _sonuc == null) _dur();
  }

  void _dur() {
    _saat?.cancel();
    _saat = null;
    _bos = 0;
  }

  @override
  void dispose() {
    _dur();
    super.dispose();
  }
}

/// Pencerenin altındaki küçük bildirim. Pencerenin üstünde durur: hiçbir öğenin yeri değişmez.
class HesapBildirimi extends StatelessWidget {
  final ProgramBekcisi bekci;
  final Widget child;
  const HesapBildirimi({super.key, required this.bekci, required this.child});

  @override
  Widget build(BuildContext context) => Stack(fit: StackFit.expand, children: [
        child,
        ListenableBuilder(
          listenable: bekci,
          builder: (context, _) {
            final metin = bekci.metin;
            if (metin == null) return const SizedBox.shrink();
            return Align(
              alignment: Alignment.bottomCenter,
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Material(
                  color: const Color(0xFF1B2440),
                  elevation: 6,
                  borderRadius: BorderRadius.circular(14),
                  child: Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
                    child: Row(mainAxisSize: MainAxisSize.min, spacing: 10, children: [
                      Flexible(
                        child: Padding(
                          padding: const EdgeInsets.symmetric(vertical: 8),
                          child: Semantics(
                            liveRegion: true,
                            child: Text(metin,
                                style: const TextStyle(color: Colors.white, fontSize: 14)),
                          ),
                        ),
                      ),
                      if (bekci.durdurulabilir)
                        TextButton(
                          key: const ValueKey('hesap.durdur'),
                          style: TextButton.styleFrom(foregroundColor: const Color(0xFFFFD54F)),
                          onPressed: bekci.durdur,
                          child: const Text('Durdur'),
                        ),
                    ]),
                  ),
                ),
              ),
            );
          },
        ),
      ]);
}
