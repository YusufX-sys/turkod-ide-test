// Web sayfasında program sayfayla aynı yerde çalışır (tarayıcıda isolate yoktur): uzun hesap
// sürerken sayfa çizilemez. Bitmeyen döngüden yine de çıkılabilsin diye arada sorulur:
// tarayıcının onay kutusu program çalışırken de açılır. Masaüstünde ayri_program.dart kullanılır.
import 'yorumlayici.dart';

class WebSabri {
  /// Onay kutusunu açar: true → beklemeye devam, false → durdur.
  final bool Function(String soru) sor;

  /// Geçen süre (milisaniye) ve "bu iş bitince" çağrılacak işlevi kuran zamanlayıcı.
  final int Function() saat;
  final void Function(void Function()) isBitince;
  WebSabri({required this.sor, required this.saat, required this.isBitince});

  static const ilkSoru = 5000;
  static const soru = 'Program 5 saniyedir hesap yapıyor. Beklemek için Tamam\'a, durdurmak için '
      'İptal\'e bas.';
  static const yineSoru = 'Program hâlâ hesap yapıyor. Beklemek için Tamam\'a, durdurmak için '
      'İptal\'e bas.';

  int? _bas;
  int _siradaki = ilkSoru;
  bool _soruldu = false, _sorulamiyor = false;

  void nabiz() {
    if (_sorulamiyor) return;
    final simdi = saat();
    if (_bas == null) {
      _bas = simdi;
      _siradaki = ilkSoru;
      isBitince(() => _bas = null);
    }
    if (simdi - _bas! < _siradaki) return;
    final devam = sor(_siradaki == ilkSoru ? soru : yineSoru);
    final sure = saat() - simdi;
    if (!devam && !_soruldu && sure < 50) {
      // Kutu hiç açılmadı (başka sitenin içine gömülü sayfada tarayıcı izin vermez): program
      // kendiliğinden kesilmez.
      _sorulamiyor = true;
      return;
    }
    _soruldu = true;
    if (!devam) throw const TydDurduruldu();
    _bas = _bas! + sure;                      // cevap beklerken geçen süre sayılmaz
    _siradaki *= 3;
  }
}
