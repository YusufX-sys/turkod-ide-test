// Pencere / ekran widget testleri: arayüz turu, güncelleme panelleri,
// karşılama ekranı ve EXE'ye (uygulamaya) dönüştürme paneli.
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:provider/provider.dart';
import 'package:turkod_ide/arayuz_turu.dart';
import 'package:turkod_ide/guncelleme.dart';
import 'package:turkod_ide/main.dart';
import 'package:turkod_ide/platform_ayarlari.dart';

/// Testin içinde context almak için.
late BuildContext _ctx;

Widget _uygulama({Widget? govde}) => MaterialApp(
      theme: AppThemeRegistry.build('Modern Koyu'),
      home: Scaffold(
        body: Builder(builder: (c) {
          _ctx = c;
          return govde ?? const SizedBox.expand();
        }),
      ),
    );

void main() {
  group('Arayüz turu', () {
    final hedef = GlobalKey(debugLabel: 'test-hedef');
    final yokHedef = GlobalKey(debugLabel: 'agacta-yok');

    List<TurAdimi> adimlar() => [
          const TurAdimi(ikon: Icons.flag, baslik: 'Birinci', metin: 'İlk adım'),
          TurAdimi(
              hedef: hedef,
              ikon: Icons.flag,
              baslik: 'İkinci',
              metin: 'Kaydet ({file.save})',
              ipucu: 'Ctrl+S ile kaydet'),
          // Kapalı paneli anlatan adım atlanır.
          TurAdimi(hedef: yokHedef, ikon: Icons.flag, baslik: 'Gizli', metin: 'x'),
        ];

    Future<void> ac(WidgetTester tester, List<TurAdimi> liste,
        {List<bool>? kayitlar, bool herAcilista = true}) async {
      await tester.binding.setSurfaceSize(const Size(1200, 800));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      await tester.pumpWidget(_uygulama(
          govde: Align(
              alignment: Alignment.topLeft,
              child: SizedBox(key: hedef, width: 200, height: 120))));
      arayuzTurunuGoster(_ctx,
          herAcilista: herAcilista,
          herAcilistaKaydet: (v) async => kayitlar?.add(v),
          adimlar: liste);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 400));
    }

    Future<void> kapanmasiniBekle(WidgetTester tester) async {
      for (var i = 0; i < 10; i++) {
        await tester.pump(const Duration(milliseconds: 100));
      }
      // Nabız zamanlayıcısı (4,2 sn) ve ölçüm zamanlayıcısı kapanınca iptal edilir.
      await tester.pump(const Duration(seconds: 5));
    }

    testWidgets('görünmeyen bölüm atlanır; tuşlarla ileri / geri; Bitir kapatır',
        (tester) async {
      final kayitlar = <bool>[];
      await ac(tester, adimlar(), kayitlar: kayitlar);
      expect(find.text('Birinci'), findsOneWidget);
      expect(find.text('1 / 2'), findsOneWidget);
      expect(find.text('Gizli'), findsNothing);
      expect(find.text('İleri'), findsOneWidget);

      await tester.sendKeyEvent(LogicalKeyboardKey.enter);
      await tester.pump(const Duration(milliseconds: 400));
      expect(find.text('İkinci'), findsOneWidget);
      expect(find.text('2 / 2'), findsOneWidget);
      expect(find.text('Bitir'), findsOneWidget);
      // Yer tutucu silinir; macOS'ta Ctrl yerine Cmd yazılır.
      expect(find.text('Kaydet'), findsOneWidget);
      expect(find.text('${kisayolTusuAdi()}+S ile kaydet'), findsOneWidget);

      await tester.sendKeyEvent(LogicalKeyboardKey.arrowLeft);
      await tester.pump(const Duration(milliseconds: 400));
      expect(find.text('Birinci'), findsOneWidget);
      // İlk adımda geri gidilmez.
      await tester.sendKeyEvent(LogicalKeyboardKey.arrowLeft);
      await tester.pump(const Duration(milliseconds: 400));
      expect(find.text('1 / 2'), findsOneWidget);

      await tester.tap(find.text('Her açılışta göster'));
      await tester.pump();
      expect(kayitlar, [false]);

      await tester.tap(find.text('İleri'));
      await tester.pump(const Duration(milliseconds: 400));
      await tester.tap(find.text('Bitir'));
      await kapanmasiniBekle(tester);
      expect(find.text('İkinci'), findsNothing);
    });

    testWidgets('Esc turu kapatır; tur açıkken ikinci kez açılmaz', (tester) async {
      await ac(tester, adimlar());
      arayuzTurunuGoster(_ctx,
          herAcilista: true, herAcilistaKaydet: (_) async {}, adimlar: adimlar());
      await tester.pump(const Duration(milliseconds: 400));
      expect(find.text('Birinci'), findsOneWidget);

      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await kapanmasiniBekle(tester);
      expect(find.text('Birinci'), findsNothing);

      // Kapandıktan sonra yeniden açılabilir.
      arayuzTurunuGoster(_ctx,
          herAcilista: true, herAcilistaKaydet: (_) async {}, adimlar: adimlar());
      await tester.pump(const Duration(milliseconds: 400));
      expect(find.text('Birinci'), findsOneWidget);
      await tester.tap(find.text('Turu atla'));
      await kapanmasiniBekle(tester);
      expect(find.text('Birinci'), findsNothing);
    });

    testWidgets('hiç görünen adım yoksa tur kendiliğinden kapanır', (tester) async {
      await ac(tester, [
        TurAdimi(hedef: yokHedef, ikon: Icons.flag, baslik: 'Gizli', metin: 'x'),
      ]);
      await kapanmasiniBekle(tester);
      expect(find.text('Gizli'), findsNothing);
      expect(find.byType(Checkbox), findsNothing);
    });

    testWidgets('varsayılan turun ilk adımı açılır', (tester) async {
      await ac(tester, varsayilanTurAdimlari());
      expect(find.text(varsayilanTurAdimlari().first.baslik), findsOneWidget);
      // Ağaçta yalnızca hedefsiz adımlar var.
      expect(find.text('1 / 1'), findsOneWidget);
      expect(find.text('Bitir'), findsOneWidget);
      await tester.tap(find.text('Bitir'));
      await kapanmasiniBekle(tester);
    });
  });

  group('Güncelleme panelleri (menüden denetleme)', () {
    testWidgets('denetlenemezse hata iletisi gösterilir', (tester) async {
      await tester.pumpWidget(_uygulama());
      var bitti = false;
      guncellemeKontrolEt(_ctx, (c, [prm = const {}]) async => throw BackendException('ağ yok'),
              sessiz: false)
          .then((_) => bitti = true);
      await tester.pumpAndSettle();
      expect(find.text('Güncelleme denetlenemedi'), findsOneWidget);
      expect(find.text('ağ yok'), findsOneWidget);
      await tester.tap(find.text('Tamam'));
      await tester.pumpAndSettle();
      expect(bitti, isTrue);
    });

    testWidgets('açılıştaki sessiz denetimde hata gösterilmez', (tester) async {
      await tester.pumpWidget(_uygulama());
      var bitti = false;
      guncellemeKontrolEt(_ctx, (c, [prm = const {}]) async => throw StateError('x'))
          .then((_) => bitti = true);
      await tester.pumpAndSettle();
      expect(find.byType(Dialog), findsNothing);
      expect(bitti, isTrue);
    });

    testWidgets('güncel program: kurulu sürüm yazılır', (tester) async {
      await tester.pumpWidget(_uygulama());
      guncellemeKontrolEt(
          _ctx, (c, [prm = const {}]) async => {'ok': true, 'guncelleme_var': false, 'mevcut': '4.0'},
          sessiz: false);
      await tester.pumpAndSettle();
      expect(find.text('Programın Güncel'), findsOneWidget);
      expect(find.text('Kurulu sürüm: 4.0'), findsOneWidget);
      await tester.tap(find.text('Tamam'));
      await tester.pumpAndSettle();
      expect(find.byType(Dialog), findsNothing);
    });

    testWidgets('yeni sürüm: notlar gösterilir; kurulamıyorsa indirme sayfası önerilir',
        (tester) async {
      await tester.pumpWidget(_uygulama());
      final komutlar = <String>[];
      var kaydedildi = false;
      guncellemeKontrolEt(_ctx, (c, [prm = const {}]) async {
        komutlar.add(c);
        return {
          'ok': true,
          'guncelleme_var': true,
          'mevcut': '4.0',
          'yeni': '4.1',
          'notlar': '  Yeni özellikler  ',
          'kurulabilir': false,
        };
      }, sessiz: false, kaydet: () async => kaydedildi = true);
      await tester.pumpAndSettle();
      expect(find.text('Yeni sürüm yayınlandı'), findsOneWidget);
      expect(find.text('TürKod 4.1  (kurulu sürüm: 4.0)'), findsOneWidget);
      expect(find.text('Yeni özellikler'), findsOneWidget);
      await tester.tap(find.text('Yükle'));
      await tester.pumpAndSettle();
      expect(find.text('Yeni sürüm var'), findsOneWidget);
      // Kurulamayan sistemde dosyalar kaydedilmez, indirme başlamaz.
      expect(kaydedildi, isFalse);
      expect(komutlar, ['guncelleme_kontrol']);
      await tester.tap(find.text('Tamam'));
      await tester.pumpAndSettle();
      expect(find.byType(Dialog), findsNothing);
    });

    testWidgets('yeni sürüm: Atla paneli kapatır, başka bir şey yapmaz', (tester) async {
      await tester.pumpWidget(_uygulama());
      final komutlar = <String>[];
      var bitti = false;
      guncellemeKontrolEt(_ctx, (c, [prm = const {}]) async {
        komutlar.add(c);
        return {'guncelleme_var': true, 'yeni': '4.1', 'kurulabilir': false};
      }, sessiz: false)
          .then((_) => bitti = true);
      await tester.pumpAndSettle();
      expect(find.text('TürKod 4.1'), findsOneWidget);
      await tester.tap(find.text('Atla'));
      await tester.pumpAndSettle();
      expect(find.byType(Dialog), findsNothing);
      expect(bitti, isTrue);
      expect(komutlar, ['guncelleme_kontrol']);
    });
  });

  group('Karşılama ekranı', () {
    late BackendService backend;
    late EditorProvider ed;

    Future<void> goster(WidgetTester tester, {Size boyut = const Size(1000, 1400)}) async {
      await tester.binding.setSurfaceSize(boyut);
      addTearDown(() => tester.binding.setSurfaceSize(null));
      await tester.pumpWidget(MultiProvider(
        providers: [
          Provider<BackendService>.value(value: backend),
          ChangeNotifierProvider<EditorProvider>.value(value: ed),
        ],
        child: _uygulama(govde: const KarsilamaEkrani()),
      ));
      await tester.pump();
    }

    setUp(() {
      backend = BackendService(); // hiç bağlanmaz
      ed = EditorProvider(backend);
    });
    tearDown(() {
      ed.dispose();
      backend.dispose();
    });

    testWidgets('son dosya yokken bilgi metni; başlık, kartlar ve ipucu', (tester) async {
      await goster(tester);
      expect(find.text('TürKod IDE'), findsOneWidget);
      expect(find.textContaining('Henüz dosya açmadın'), findsOneWidget);
      for (final k in ['Yeni Dosya', 'Dosya Aç', 'Klasör Aç', 'Kitabı Oku',
          'Arayüz Turu', 'Komut Paleti']) {
        expect(find.text(k), findsOneWidget, reason: k);
      }
      expect(find.text('Günün İpucu'), findsOneWidget);
      // Kartların eylemleri gerçekten var ve kısayolları gösterilir.
      final eylemler = {for (final a in buildAppActions()) a.id: a};
      for (final id in ['file.new_tab', 'file.open_file', 'file.open', 'learn.book',
          'help.tour', 'view.palette']) {
        expect(eylemler.containsKey(id), isTrue, reason: id);
      }
      final yeni = OzelKisayollar.goster(eylemler['file.new_tab']!.shortcut);
      expect(find.byTooltip('Yeni Dosya ($yeni)'), findsOneWidget);
      // Gösterilen ipucunda yer tutucu ya da başka sistemin adı kalmaz.
      final hepsi = [
        for (final t in tester.widgetList<Text>(find.byType(Text))) t.data ?? ''
      ];
      final ipucu = hepsi[hepsi.indexOf('Günün İpucu') + 1];
      expect(ipucu.length, greaterThan(20));
      for (final m in [ipucu]) {
        expect(m.contains('{'), isFalse, reason: m);
        if (suankiIsletim == Isletim.macos) expect(m.contains('Ctrl+'), isFalse, reason: m);
        if (suankiIsletim != Isletim.windows) expect(m.contains("EXE'ye"), isFalse, reason: m);
      }
    });

    testWidgets('son dosyalar: en çok altı tanesi, adı ve klasörüyle', (tester) async {
      final kok = p.join(p.current, 'kodlar');
      ed.recentFiles.addAll([
        for (var i = 1; i <= 8; i++) p.join(kok, 'dosya$i.trpy'),
      ]);
      await goster(tester);
      expect(find.textContaining('Henüz dosya açmadın'), findsNothing);
      for (var i = 1; i <= 6; i++) {
        expect(find.text('dosya$i.trpy'), findsOneWidget);
      }
      expect(find.text('dosya7.trpy'), findsNothing);
      expect(find.text(kok), findsNWidgets(6));
    });

    testWidgets('dar pencerede taşma olmaz', (tester) async {
      ed.recentFiles.add(p.join(p.current, 'kitap.pdf'));
      await goster(tester, boyut: const Size(420, 1600));
      expect(tester.takeException(), isNull);
      expect(find.text('kitap.pdf'), findsOneWidget);
    });
  });

  group('EXE / uygulama paneli', () {
    final dosya = p.join(p.current, 'oyunlar', 'uzay.trpy');

    Future<Future<String?>> ac(WidgetTester tester, ExeAyarlari ayar) async {
      await tester.binding.setSurfaceSize(const Size(1000, 1600));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      await tester.pumpWidget(_uygulama());
      final sonuc = showDialog<String>(
          context: _ctx, builder: (_) => ExeDonusturmePaneli(dosya: dosya, ayar: ayar));
      await tester.pumpAndSettle();
      return sonuc;
    }

    testWidgets('başlık ve düğme sistemin adını taşır; Vazgeç komut vermez',
        (tester) async {
      final sonuc = await ac(tester, ExeAyarlari());
      final etiket = exeDonusturEtiketi().replaceAll('…', '');
      expect(find.text(etiket), findsNWidgets(2)); // başlık + düğme
      expect(find.text('uzay.trpy'), findsOneWidget);
      expect(find.text('Çalışacak komut'), findsOneWidget);
      expect(find.text(ExeAyarlari().komut(dosya)), findsOneWidget);
      await tester.tap(find.text('Vazgeç'));
      await tester.pumpAndSettle();
      expect(await sonuc, isNull);
    });

    testWidgets('ad yazılınca komut ve oluşacak dosya değişir; düğme komutu döndürür',
        (tester) async {
      final ayar = ExeAyarlari();
      final sonuc = await ac(tester, ayar);
      await tester.enterText(find.byType(TextField).first, 'Uzay Oyunu');
      await tester.pump();
      expect(ayar.ad, 'Uzay Oyunu');
      final beklenen = ayar.komut(dosya);
      expect(beklenen, contains('--ad'));
      expect(find.text(beklenen), findsOneWidget);
      final uzanti = programUzantisi('turkod');
      expect(
          find.text('Oluşacak dosya: ${p.join(p.dirname(dosya), 'Uzay Oyunu$uzanti')}'),
          findsOneWidget);
      await tester.tap(find.widgetWithText(FilledButton, exeDonusturEtiketi().replaceAll('…', '')));
      await tester.pumpAndSettle();
      expect(await sonuc, beklenen);
    });

    testWidgets('"pencere kapanmasın" yalnızca konsol seçilince değiştirilebilir',
        (tester) async {
      final ayar = ExeAyarlari();
      final sonuc = await ac(tester, ayar);
      CheckboxListTile tik(String baslik) => tester.widget<CheckboxListTile>(
          find.widgetWithText(CheckboxListTile, baslik));
      expect(tik('Program bitince pencere kapanmasın').onChanged, isNull);

      await tester.tap(find.text(suankiIsletim == Isletim.windows
          ? 'Windows konsolunda'
          : 'Sistem terminalinde'));
      await tester.pump();
      expect(ayar.pencere, ExePencere.konsol);
      expect(tik('Program bitince pencere kapanmasın').onChanged, isNotNull);
      await tester.tap(find.text('Program bitince pencere kapanmasın'));
      await tester.pump();
      expect(ayar.sondaBekle, isTrue);
      expect(find.text(ayar.komut(dosya)), findsOneWidget);
      expect(ayar.komut(dosya), endsWith('--windows-konsolu --sonda-bekle'));
      // macOS'ta pencereli program .app paketidir (zaten klasör); konsolda değil.
      expect(tik('Tek dosya yerine klasör yap').onChanged, isNotNull);

      await tester.tap(find.text('Terminal olmadan'));
      await tester.pump();
      expect(tik('Program bitince pencere kapanmasın').onChanged, isNull);
      expect(ayar.komut(dosya).contains('--sonda-bekle'), isFalse);
      expect(tik('Tek dosya yerine klasör yap').onChanged == null,
          suankiIsletim == Isletim.macos);
      await tester.tap(find.text('Vazgeç'));
      await tester.pumpAndSettle();
      await sonuc;
    });

    testWidgets('eklenen dosya çipi silinince komuttan çıkar', (tester) async {
      final ayar = ExeAyarlari()..ekler.addAll(['resimler', 'ses.wav']);
      final sonuc = await ac(tester, ayar);
      expect(find.widgetWithText(InputChip, 'resimler'), findsOneWidget);
      await tester.tap(find.descendant(
          of: find.widgetWithText(InputChip, 'resimler'),
          matching: find.byIcon(Icons.clear)));
      await tester.pump();
      expect(ayar.ekler, ['ses.wav']);
      expect(find.text(ayar.komut(dosya)), findsOneWidget);
      await tester.tap(find.text('Vazgeç'));
      await tester.pumpAndSettle();
      await sonuc;
    });
  });
}
