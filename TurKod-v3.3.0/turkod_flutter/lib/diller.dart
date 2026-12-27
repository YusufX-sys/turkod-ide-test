/// Dil kaydı (arayüz tarafı): bir sekmenin hangi dille işleneceğini dosya
/// uzantısından seçer. Arka uçtaki `turkod_ide/diller` ile aynı kurallar:
/// kaydedilmemiş sekmeler TürKod; tanınmayan dosyalar ("duz") renklendirilmez,
/// denetlenmez, çalıştırılmaz.
library;

class Dil {
  final String kimlik;
  final String ad;
  final List<String> uzantilar;
  final String? yorumIsareti;
  final bool renklendir;
  final bool denetle;
  final bool calistirilabilir;

  const Dil({
    required this.kimlik,
    required this.ad,
    required this.uzantilar,
    required this.yorumIsareti,
    required this.renklendir,
    required this.denetle,
    required this.calistirilabilir,
  });
}

const turkodDili = Dil(
  kimlik: 'turkod',
  ad: 'TürKod',
  uzantilar: ['.trpy'],
  yorumIsareti: '#',
  renklendir: true,
  denetle: true,
  calistirilabilir: true,
);

/// Python dosyaları çevrilmeden denetlenir ve çalıştırılır; TürKod
/// kelimeleriyle boyanmaz.
const pythonDili = Dil(
  kimlik: 'python',
  ad: 'Python',
  uzantilar: ['.py', '.pyw'],
  yorumIsareti: '#',
  renklendir: false,
  denetle: true,
  calistirilabilir: true,
);

const duzDil = Dil(
  kimlik: 'duz',
  ad: 'Düz metin',
  uzantilar: [],
  yorumIsareti: null,
  renklendir: false,
  denetle: false,
  calistirilabilir: false,
);

/// TYD: TürKod IDE'nin ikinci dili (Türkçe Yazılım Dili).
const tydDili = Dil(
  kimlik: 'tyd',
  ad: 'TYD',
  uzantilar: ['.tyd'],
  yorumIsareti: '--',
  renklendir: true,
  denetle: true,
  calistirilabilir: true,
);

/// TYD köprüsü (.tydk): başka dildeki bir kitaplığın Türkçe sözleşmesi. TYD gibi
/// renklendirilir; kendi başına çalıştırılmaz, TYD programında `kullan` ile kullanılır.
const tydkDili = Dil(
  kimlik: 'tydk',
  ad: 'TYD köprüsü',
  uzantilar: ['.tydk'],
  yorumIsareti: '--',
  renklendir: true,
  denetle: false,
  calistirilabilir: false,
);

const diller = [turkodDili, pythonDili, tydDili, tydkDili];

String? _uzanti(String ad) {
  final nokta = ad.lastIndexOf('.');
  if (nokta <= 0) return null;
  return ad.substring(nokta).toLowerCase();
}

Dil dilBul(String path) {
  if (path.isEmpty) return turkodDili;
  if (path.startsWith('untitled:')) {
    // Kaydedilmemiş sekme ("untitled:Adsız-3.tyd"): adın uzantısı varsa o dil.
    final u = _uzanti(path.substring('untitled:'.length));
    for (final d in diller) {
      if (u != null && d.uzantilar.contains(u)) return d;
    }
    return turkodDili;
  }
  final u = _uzanti(path.replaceAll('\\', '/').split('/').last);
  if (u == null) return duzDil;
  for (final d in diller) {
    if (d.uzantilar.contains(u)) return d;
  }
  return duzDil;
}

// ---------------------------------------------------------------------------
// TYD renklendirme (satır satır, eşzamanlı). Anahtar sözcükler arka uçtaki
// turkod_ide/tyd/sozcuk.py ANAHTARLAR listesiyle aynıdır (test denetler).
// ---------------------------------------------------------------------------

const tydAnahtarlar = [
  'eğer', 'değilse', 'iken', 'kez', 'tekrarla', 'içindeki', 'her', 'için', 'dur',
  'sonraki', 'komut', 'ver', 'hesapla', 'kullan', 'olarak', 've',
  'veya', 'değil', 'doğru', 'yanlış', 'yok', 'yazdır', 'pencere', 'stil', 'tema', 'öğe',
  'olmazsa',
];

/// Bağlama bağlı sözcükler: yalnızca satırın başında anahtar sözcüktür (tür Ad:, dene:).
const tydSatirBasiAnahtarlar = ['tür', 'dene', 'sabit', 'test', 'doğrula'];

/// Pencerede öğe, başka yerde sıradan ad olan sözcükler: yalnızca içerideki bir satırın başında
/// ve ardından bir değer ya da : gelince renklenir (arayuz_sozluk.py YAYGIN_OGELER ile aynı).
const tydSatirBasiOgeler = [
  'seçim', 'kaydırıcı', 'tarih_seç', 'ilerleme', 'tablo', 'sekmeler', 'sekme', 'menü',
  'seçenek', 'ileti',
];

final RegExp _tydOgeArdi = RegExp(r'^(\s*:|\s+(?!içindeki\b|kez\b)["\wçğıöşüÇĞİÖŞÜ])');

const tydTurler = ['sayı', 'yazı', 'mantık', 'liste', 'sözlük', 'herhangi'];

/// Köprü dosyalarının (.tydk) sözcükleri (turkod_ide/tyd/kopru.py ile aynı).
const tydkAnahtarlar = [
  'köprü', 'kopru', 'komut', 'değer', 'deger', 'tür', 'tur', 'özellik', 'ozellik',
  'python', 'javascript', 'godot', 'dart', 'c', 'java', 'dotnet', 'tyd',
];

const tydYerlesikler = [
  'uzunluk', 'liste', 'sayıya', 'yazıya', 'girdi', 'rastgele', 'aralık',
  'yuvarla', 'mutlak', 'en_büyük', 'en_küçük', 'toplam', 'hata_ver',
  // ekran öğeleri ve olaylar (pencere bloğunda)
  'düğme', 'giriş', 'onay', 'resim', 'sütun', 'satır', 'kutu',
  'tıklanınca', 'değişince', 'gönderilince',
];

String _asciiKatla(String s) {
  const tablo = {
    'ç': 'c', 'ğ': 'g', 'ı': 'i', 'ö': 'o', 'ş': 's', 'ü': 'u',
    'Ç': 'C', 'Ğ': 'G', 'İ': 'I', 'Ö': 'O', 'Ş': 'S', 'Ü': 'U',
  };
  return s.split('').map((c) => tablo[c] ?? c).join();
}

final Set<String> _tydAnahtarKumesi = {
  ...tydAnahtarlar,
  ...tydAnahtarlar.map(_asciiKatla),
};

/// Renklendirme parçası: [bas, son) aralığı ve türü
/// (anahtar, yazi, sayi, not, tur, yerlesik, islev, isaret, duz).
class TydParca {
  final int bas;
  final int son;
  final String tur;
  const TydParca(this.bas, this.son, this.tur);
}

final RegExp _tydDesen = RegExp(
  r'(--(?=\s|$).*)|("(?:[^"\\]|\\.)*"?)|(\d[\d_]*(?:\.\d[\d_]*)?)'
  r'|([A-Za-z_À-ɏ][A-Za-z0-9_À-ɏ]*)'
  r'|(<>|<=|>=|[-+*/%=<>(),.:])',
  unicode: true,
);

/// Yazının bittiği yer (kapanan tırnaktan sonrası). Süslü ayraç içindeki değerde
/// tırnaklı yazı olabilir: "{p.al("a")}" tek bir yazıdır (arka uçta sozcuk.py _yazi_sonu).
int _yaziSonu(String s, int bas) {
  var j = bas + 1;
  var derinlik = 0;
  while (j < s.length) {
    final c = s[j];
    if (c == r'\') {
      j += 2;
      continue;
    }
    if (c == '"') {
      if (derinlik == 0) return j + 1;
      j = _yaziSonu(s, j);
      continue;
    }
    if (c == '{') {
      derinlik++;
    } else if (c == '}' && derinlik > 0) {
      derinlik--;
    }
    j++;
  }
  return s.length;
}

List<TydParca> tydParcalari(String satir, {bool kopru = false}) {
  final sonuc = <TydParca>[];
  var i = 0;
  while (i < satir.length) {
    final eslesme = _tydDesen.allMatches(satir, i).iterator;
    if (!eslesme.moveNext()) break;
    final m = eslesme.current;
    i = m.end;
    String tur;
    if (m.group(1) != null) {
      tur = 'not';
    } else if (m.group(2) != null) {
      i = kopru ? m.end : _yaziSonu(satir, m.start);
      sonuc.add(TydParca(m.start, i, 'yazi'));
      continue;
    } else if (m.group(3) != null) {
      tur = 'sayi';
    } else if (m.group(4) != null) {
      final k = m.group(4)!;
      if (kopru ? tydkAnahtarlar.contains(k) : _tydAnahtarKumesi.contains(k)) {
        tur = 'anahtar';
      } else if (!kopru &&
          tydSatirBasiAnahtarlar.contains(k) &&
          satir.substring(0, m.start).trim().isEmpty) {
        tur = 'anahtar';
      } else if (!kopru && k == 'bu' && m.end < satir.length && satir[m.end] == '.') {
        tur = 'anahtar';
      } else if (tydTurler.contains(k)) {
        tur = 'tur';
      } else if (tydYerlesikler.contains(k)) {
        tur = 'yerlesik';
      } else if (!kopru &&
          m.start > 0 &&
          tydSatirBasiOgeler.contains(k) &&
          satir.substring(0, m.start).trim().isEmpty &&
          _tydOgeArdi.hasMatch(satir.substring(m.end))) {
        tur = 'yerlesik';
      } else if (m.end < satir.length && satir[m.end] == '(') {
        tur = 'islev';
      } else {
        tur = 'duz';
      }
    } else {
      tur = 'isaret';
    }
    sonuc.add(TydParca(m.start, m.end, tur));
  }
  return sonuc;
}
