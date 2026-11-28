// Küçük, saf işlevler: güncelleme penceresinin renkleri, tarayıcı adresi,
// arka uç hata zarfı, temalar, eklenti listesi, EXE komutu (üç sistem).
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:turkod_ide/guncelleme.dart';
import 'package:turkod_ide/main.dart';
import 'package:turkod_ide/platform_ayarlari.dart';

/// call() yerine verilen işlevi çalıştıran sahte arka uç (ağ yok).
class _SahteArkaUc extends BackendService {
  final Future<Map<String, dynamic>> Function(String komut) cevap;
  _SahteArkaUc(this.cevap);

  @override
  bool get isConnected => true;

  @override
  Future<Map<String, dynamic>> call(String command,
          [Map<String, dynamic> params = const {}]) =>
      cevap(command);
}

double _kontrast(Color a, Color b) {
  final x = a.computeLuminance(), y = b.computeLuminance();
  return x > y ? (x + 0.05) / (y + 0.05) : (y + 0.05) / (x + 0.05);
}

void main() {
  group('GuncellemeRenkleri', () {
    test('hex: #rrggbb, küçük harf, saydamlık yazılmaz', () {
      expect(GuncellemeRenkleri.hex(const Color(0xFF000000)), '#000000');
      expect(GuncellemeRenkleri.hex(const Color(0xFFFFFFFF)), '#ffffff');
      expect(GuncellemeRenkleri.hex(const Color(0xFF2ECC71)), '#2ecc71');
      expect(GuncellemeRenkleri.hex(const Color(0x803B82F6)), '#3b82f6');
      expect(GuncellemeRenkleri.hex(const Color(0xFF0A0B0C)), '#0a0b0c');
    });

    test('her temada pencere renkleri temadan gelir ve yazı okunur', () {
      for (final d in AppThemeRegistry.definitions) {
        final t = AppThemeRegistry.build(d.name);
        final r = GuncellemeRenkleri.temadan(t);
        expect(r.zemin, t.colorScheme.surface, reason: d.name);
        expect(r.yazi, t.colorScheme.onSurface, reason: d.name);
        expect(r.vurgu, t.colorScheme.primary, reason: d.name);
        expect(r.soluk.a, 1.0, reason: '${d.name}: soluk renk opak olmalı');
        expect(r.iz.a, 1.0, reason: '${d.name}: iz rengi opak olmalı');
        expect(_kontrast(r.yazi, r.zemin), greaterThan(7), reason: d.name);
        expect(_kontrast(r.soluk, r.zemin), greaterThan(3), reason: d.name);
        // hex her rengi geri okunabilir biçimde yazar
        for (final c in [r.zemin, r.yazi, r.soluk, r.vurgu, r.iz]) {
          final h = GuncellemeRenkleri.hex(c);
          expect(RegExp(r'^#[0-9a-f]{6}$').hasMatch(h), isTrue, reason: h);
          final geri = Color(int.parse('FF${h.substring(1)}', radix: 16));
          expect(GuncellemeRenkleri.hex(geri), h);
        }
      }
    });
  });

  group('Temalar', () {
    test('adlar benzersiz; bilinmeyen ad ilk temaya düşer', () {
      final adlar = [for (final d in AppThemeRegistry.definitions) d.name];
      expect(adlar.toSet().length, adlar.length);
      expect(AppThemeRegistry.find('Böyle Bir Tema Yok').name, adlar.first);
      expect(identical(AppThemeRegistry.build('Böyle Bir Tema Yok'),
          AppThemeRegistry.build(adlar.first)), isTrue);
    });

    test('her temada yazı, kod renkleri ve düğme yazısı okunur', () {
      for (final d in AppThemeRegistry.definitions) {
        final t = AppThemeRegistry.build(d.name);
        expect(t.brightness, d.brightness, reason: d.name);
        expect(_kontrast(d.onSurface, d.surface), greaterThan(7), reason: d.name);
        expect(_kontrast(d.onSurface, d.surfaceHigh), greaterThan(4.5), reason: d.name);
        // Düğme yazısı (büyük/kalın yazı ve arayüz öğesi eşiği: 3).
        expect(_kontrast(d.onPrimary, d.primary), greaterThanOrEqualTo(3), reason: d.name);
        final s = d.syntax;
        final renkler = {
          'anahtar kelime': s.keyword,
          'metin': s.string,
          'sayı': s.number,
          'yorum': s.comment,
          'fonksiyon': s.function,
          'tür': s.typeColor,
          'değişken': s.variable,
          'işleç': s.operatorColor,
          'noktalama': s.punctuation,
        };
        renkler.forEach((ad, c) {
          expect(_kontrast(c, d.surface), greaterThan(3), reason: '${d.name}: $ad');
        });
      }
    });

    test('palet lerp ve copyWith alanları korur', () {
      final a = AppThemeRegistry.definitions.first.syntax;
      final b = AppThemeRegistry.definitions.last.syntax;
      expect(a.lerp(b, 0).keyword, a.keyword);
      expect(a.lerp(b, 1).keyword, b.keyword);
      expect(a.copyWith().string, a.string);
    });
  });

  group('Tarayıcı adresi', () {
    test('boş yazı ana sayfayı açar; "google" da ana sayfa', () {
      expect(tarayiciAdresi(''), kTarayiciAnaSayfa);
      expect(tarayiciAdresi('   '), kTarayiciAnaSayfa);
      expect(tarayiciAdresi('Google'), kTarayiciAnaSayfa);
    });

    test('şemalı adres olduğu gibi kalır', () {
      expect(tarayiciAdresi('https://ornek.com/a?b=1'), 'https://ornek.com/a?b=1');
      expect(tarayiciAdresi('  http://localhost:8000/  '), 'http://localhost:8000/');
      expect(tarayiciAdresi('file:///C:/a.html'), 'file:///C:/a.html');
    });

    test('alan adı https ile açılır (yol, port, sorgu ile)', () {
      expect(tarayiciAdresi('ornek.com'), 'https://ornek.com');
      expect(tarayiciAdresi('www.meb.gov.tr'), 'https://www.meb.gov.tr');
      expect(tarayiciAdresi('ornek.com/yol?x=1'), 'https://ornek.com/yol?x=1');
      expect(tarayiciAdresi('ornek.com:8080'), 'https://ornek.com:8080');
    });

    test('cümle Google\'da aranır, Türkçe harfler kodlanır', () {
      final a = tarayiciAdresi('python döngü nedir');
      expect(a, startsWith('https://www.google.com/search?q='));
      expect(Uri.parse(a).queryParameters['q'], 'python döngü nedir');
      // Nokta içerse de boşluklu yazı aramadır.
      expect(tarayiciAdresi('a.b c'), startsWith('https://www.google.com/search?q='));
      // & ve # sorguyu bölmez.
      expect(Uri.parse(tarayiciAdresi('a & b #c')).queryParameters['q'], 'a & b #c');
    });

    test('yerel sunucu adresi (localhost / IP) aranmaz, açılır', () {
      // TürKod'da yazılan web programları yerel sunucuda çalışır; adres
      // çubuğuna "localhost:8000" ya da "127.0.0.1:5000" yazılabilir.
      expect(tarayiciAdresi('localhost:8000'), 'http://localhost:8000');
      expect(tarayiciAdresi('127.0.0.1:5000/sayfa'), 'http://127.0.0.1:5000/sayfa');
    });

    test('Edge kimliği silinir', () {
      expect(kromKimligi('Mozilla/5.0 Chrome/120.0 Safari/537.36 Edg/120.0.1'),
          'Mozilla/5.0 Chrome/120.0 Safari/537.36');
      expect(kromKimligi('X EdgA/1.2 Y'), 'X Y');
    });
  });

  group('Arka uç hata zarfı', () {
    test('fromResult: error, hata, hatalar sırası', () {
      expect(BackendException.fromResult({'error': 'E', 'hata': 'H'}).message, 'E');
      expect(BackendException.fromResult({'hata': 'H'}).message, 'H');
      expect(BackendException.fromResult({}).message, 'İşlem tamamlanamadı.');
      expect(
          BackendException.fromResult({
            'hata': 'H',
            'hatalar': [
              {'satir': 3, 'mesaj': 'beklenmeyen girinti'}
            ]
          }).message,
          'Satır 3: beklenmeyen girinti');
      final r = {'ok': false, 'anahtar_yok': true};
      expect(BackendException.fromResult(r).data, same(r));
      expect(BackendException.fromResult(r).toString(), 'İşlem tamamlanamadı.');
    });

    test('callSonuc: ok:false zarfı istisna yerine sonuç olarak döner', () async {
      final b = _SahteArkaUc((_) async =>
          throw BackendException('yok', data: {'ok': false, 'anahtar_yok': true}));
      final r = await b.callSonuc('ai_sor');
      expect(r['ok'], false);
      expect(r['anahtar_yok'], true);
    });

    test('callSonuc: başarılı sonuç olduğu gibi döner', () async {
      final b = _SahteArkaUc((_) async => {'ok': true, 'x': 1});
      expect(await b.callSonuc('a'), {'ok': true, 'x': 1});
    });

    test('callSonuc: bağlantı kopması ve verisiz hata yine fırlatılır', () async {
      final kopuk = _SahteArkaUc((_) async => throw BackendException('Bağlantı koptu'));
      await expectLater(kopuk.callSonuc('a'), throwsA(isA<BackendException>()));
      final okSuz = _SahteArkaUc((_) async => throw BackendException('x', data: {'hata': 'y'}));
      await expectLater(okSuz.callSonuc('a'), throwsA(isA<BackendException>()));
      final baska = _SahteArkaUc((_) async => throw StateError('beklenmedik'));
      await expectLater(baska.callSonuc('a'), throwsStateError);
    });

    test('bağlı değilken call istisna atar (ağa çıkmaz)', () async {
      final b = BackendService();
      expect(b.isConnected, isFalse);
      await expectLater(b.call('surum'), throwsA(isA<BackendException>()));
      b.dispose();
    });
  });

  group('Bağlantı hatası açıklaması', () {
    test('ağ, anahtar ve sınır hataları Türkçe anlatılır', () {
      expect(baglantiHatasiAciklamasi('getaddrinfo failed'), contains('internet'));
      expect(baglantiHatasiAciklamasi('Read timed out'), contains('internet'));
      expect(baglantiHatasiAciklamasi('Error 403 Forbidden'), contains('API anahtarı'));
      expect(baglantiHatasiAciklamasi('429 Too Many Requests'), contains('istek sınırı'));
    });

    test('uzun bilinmeyen hata 120 harfte kesilir', () {
      final uzun = 'x' * 300;
      final a = baglantiHatasiAciklamasi(uzun);
      expect(a.length, 121);
      expect(a.endsWith('…'), isTrue);
      expect(baglantiHatasiAciklamasi('kısa'), 'kısa');
    });
  });

  group('Yapay zekâ atamaları', () {
    test('anahtar gidiş-dönüşü', () {
      const a = AiAtama('groq', 'llama-3.3-70b');
      expect(AiAtama.anahtardan(a.anahtar), a);
      expect(AiAtama.anahtardan(null), isNull);
      expect(AiAtama.anahtardan('ayraçsız'), isNull);
      expect(AiAtama.anahtardan('\u0001model'), isNull);
      expect(a.toJson(), {'saglayici': 'groq', 'model': 'llama-3.3-70b'});
      expect(AiAtama.coz(a.toJson()), a);
      expect(AiAtama.coz('metin'), isNull);
      final kume = <AiAtama>{a}..add(AiAtama('groq', ['llama', '3.3', '70b'].join('-')));
      expect(kume.length, 1);
    });

    test('sağlayıcı kataloğu eksik alanlarla okunur', () {
      final s = AiSaglayici.fromJson({'id': 'groq'});
      expect(s.ad, 'groq');
      expect(s.anahtarGerekli, isTrue);
      expect(s.yerel, isFalse);
      expect(AiSaglayici.fromJson({'id': 'yerel', 'yerel': true, 'anahtar_gerekli': false})
          .anahtarGerekli, isFalse);
    });

    test('görev listeleri: bulut görevleri tüm görevlerin içinde', () {
      for (final k in kBulutGorevleri.keys) {
        expect(kAiGorevleri.containsKey(k), isTrue);
      }
      expect(kAiGorevleri.containsKey('tamamlama'), isTrue);
      expect(kEskiSaglayiciAdlari['ollama'], 'yerel');
    });
  });

  group('Küçük yardımcılar', () {
    test('pdfYoluMu ve ozelSekmeMi', () {
      expect(pdfYoluMu('KITAP.PDF'), isTrue);
      expect(pdfYoluMu('a.pdf.trpy'), isFalse);
      expect(ozelSekmeMi(kSettingsPath), isTrue);
      expect(ozelSekmeMi(kTarayiciPath), isTrue);
      expect(ozelSekmeMi(null), isFalse);
      expect(ozelSekmeMi('internal'), isFalse);
    });

    test('trBuyuk: i/ı ayrımı', () {
      expect(trBuyuk('eklenti'), 'EKLENTİ');
      expect(trBuyuk('ışık'), 'IŞIK');
      expect(trBuyuk('çöğüş'), 'ÇÖĞÜŞ');
    });

    test('findAction', () {
      final eylemler = buildAppActions();
      expect(findAction(eylemler, 'file.save')?.id, 'file.save');
      expect(findAction(eylemler, 'yok.yok'), isNull);
    });
  });

  group('Eklentiler', () {
    test('kimlikler benzersiz, metinler dolu, eklentiBul buluyor', () {
      final kimlikler = <String>{};
      for (final e in kEklentiler) {
        expect(kimlikler.add(e.id), isTrue, reason: e.id);
        expect(eklentiBul(e.id), same(e));
      }
      expect(eklentiBul('yok'), isNull);
      for (final id in [
        kEklentiParcaciklar,
        kEklentiOdak,
        kEklentiMarkdown,
        kEklentiKaralama,
        kEklentiGorev
      ]) {
        expect(eklentiBul(id), isNotNull, reason: id);
      }
    });

    test('günlük görevler ve parçacıklar boş değil', () {
      expect(kGunlukGorevler, isNotEmpty);
      for (final (ad, aciklama, ipucu) in kGunlukGorevler) {
        expect(ad.trim(), isNotEmpty);
        expect(aciklama.trim(), isNotEmpty);
        expect(ipucu.trim(), isNotEmpty);
      }
      final adlar = <String>{};
      for (final (ad, kod) in kYerlesikParcaciklar) {
        expect(adlar.add(ad), isTrue, reason: 'iki kez: $ad');
        expect(kod.trim(), isNotEmpty, reason: ad);
      }
    });

    test('motor türünün adı', () {
      expect(metalVar({}), isFalse);
      expect(metalVar({
        'hizlandirma': {'metal': true}
      }), isTrue);
      expect(motorTuruAdi('cuda', {}), contains('CUDA'));
      expect(motorTuruAdi('vulkan', {}), contains('Vulkan'));
      expect(motorTuruAdi('cpu', {}), contains('CPU'));
      expect(
          motorTuruAdi('cpu', {
            'hizlandirma': {'metal': true}
          }),
          contains('Metal'));
    });
  });

  group('EXE / uygulama komutu (üç sistem)', () {
    test('Windows ve Linux/macOS tırnakları', () {
      final a = ExeAyarlari()
        ..ad = '  Uzay Oyunu  '
        ..pencere = ExePencere.yok
        ..kaynakAcik = true
        ..klasorlu = true
        ..simge = 'simge.ico'
        ..ekler.addAll(['resimler', 'ses dosyası.wav']);
      expect(
          a.komut(r'C:\Kodlar\oyun.trpy', Isletim.windows),
          r'turkod exe_yap C:\Kodlar\oyun.trpy --ad "Uzay Oyunu" --terminalsiz '
          r'--kaynak-acik --klasorlu --simge simge.ico --dosya-ekle resimler '
          r'--dosya-ekle "ses dosyası.wav"');
      for (final i in [Isletim.linux, Isletim.macos]) {
        expect(
            a.komut(r'/home/ali/$oyun.trpy', i),
            r'turkod exe_yap "/home/ali/\$oyun.trpy" --ad "Uzay Oyunu" --terminalsiz '
            r'--kaynak-acik --klasorlu --simge simge.ico --dosya-ekle resimler '
            r'--dosya-ekle "ses dosyası.wav"');
      }
    });

    test('boş ad / klasör / simge yazılmaz; sonda bekle yalnızca konsolda', () {
      final a = ExeAyarlari()
        ..ad = '   '
        ..kayitYeri = ' '
        ..simge = ' '
        ..sondaBekle = true;
      expect(a.komut('a.trpy', Isletim.linux), 'turkod exe_yap a.trpy');
      a.pencere = ExePencere.konsol;
      expect(a.komut('a.trpy', Isletim.linux),
          'turkod exe_yap a.trpy --windows-konsolu --sonda-bekle');
    });

    test('kayıt klasörü: boş, göreli ve mutlak', () {
      final kod = p.join(p.current, 'Kodlar', 'Oyun');
      expect(exeKayitKlasoru(kod, ''), kod);
      expect(exeKayitKlasoru(kod, 'cikti'), p.join(kod, 'cikti'));
      expect(exeKayitKlasoru(kod, p.join('..', 'Hazir')),
          p.join(p.current, 'Kodlar', 'Hazir'));
      final mutlak = p.join(p.current, 'Baska');
      expect(exeKayitKlasoru(kod, mutlak), mutlak);
    });

    test('etiketler ve uzantılar sisteme göre', () {
      expect(exeDonusturEtiketi(Isletim.windows), "EXE'ye Dönüştür…");
      expect(exeDonusturEtiketi(Isletim.linux), 'Uygulamaya Dönüştür…');
      expect(exeDonusturEtiketi(Isletim.macos), 'Uygulamaya Dönüştür…');
      expect(programUzantisi('turkod', Isletim.macos), '.app');
      expect(programUzantisi('konsol', Isletim.macos), '');
      expect(programUzantisi('yok', Isletim.linux), '');
      expect(programUzantisi('yok', Isletim.windows), '.exe');
    });
  });
}
