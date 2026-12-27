# TYD hedeflerini karşılıyor mu? (26 Aralık 2026)

**Kısa cevap: Çoğunu büyük ölçüde karşılıyor, tamamını değil.** Küçük ve orta boy masaüstü programlar,
pencereler ve klavyeyle oynanan 2B oyunlar için kullanılabilir bir dil. Telefon programı, büyük oyun ya da
mağazaya konacak bir ürün için henüz uygun değil. En önemli hedef olan "hiç bilmeyen biri kolay öğrensin" ise
gerçek insanlarla hiç denenmedi; bu konuda elimizde kanıt yok.

## Sonuç

| Karar | 24 Aralık | 25 Aralık | 26 Aralık |
|---|---|---|---|
| Karşılıyor | 3 | 3 | 4 |
| Büyük ölçüde | 27 | 37 | 38 |
| Kısmen | 25 | 16 | 14 |
| Karşılamıyor | 6 | 5 | 5 |
| Ölçülemiyor | 5 | 5 | 5 |

Ölçülebilen 61 hedefin 42'si karşılanıyor ya da büyük ölçüde karşılanıyor.

## Güçlü yanlar

- **Hata iletileri:** 50 yeni yazım yanlışının 50'sinde satır, 46'sında neden doğru söylendi.
- **Doğru programa dokunmuyor:** 105 yeni doğru programın 104'ü kabul edildi. Son ölçümde 42 doğru programın
  hiçbirinde yanlış alarm çıkmadı.
- **Hatayı çalışmadan söylemek:** 24 Aralık'ta %67'ydi, 25 Aralık'taki yeni 127 yanlışlı programda %77.
- **Oyunların canlı önizlemesi:** Kod yazıldıkça oyun yanında değişiyor, yarım kalan satırda son doğru oyun
  sürüyor. Bu, "yazarak çalış, sonucu hemen gör" hedefini oyunlarda da sağlıyor. Oyunların zengin olması,
  hızı ya da web ve telefonda çalışması konusunda bir şey değiştirmiyor.

## Karşılanmayan beş hedef

1. **Akıllı Düzelt asla yanlış düzeltmesin.** Son ölçümde 150 yanlış programın 10'unda anlamı bozup "hatasız"
   dedi (önceki sürüm: 15). Bunların 9'u, adı yanlış yazılan değerler için hazırlanan 40 zor programdandı.
2. **Olaylar pencereyi asla dondurmasın.** Uzun hesap pencereyi hâlâ birkaç saniye donduruyor. Yalnızca çok
   uzun bazı döngüler için yazarken uyarı var.
3. **Telefonda çalışsın.** Hiç yapılmadı.
4. **Flutter'ın tüm gücüne erişim.** Kullanıcı hazır öğelerin dışına çıkamıyor.
5. **Paket yöneticisi.** Yok. Paket yayımlama bilerek bırakıldı, ama sürüm sabitleme de yok.

## Önemli eksikler

- Büyük sayılar bazı yerlerde uyarısız yuvarlanıyor; aynı program farklı sonuç verebiliyor.
- `0.1 + 0.2 = 0.3` yanlış çıkıyor.
- Pencerede açılır liste, tablo, menü, sekme ve kaydırıcı gibi öğeler yok.
- Oyunlarda fare ve dokunma yok; oyunlar web sayfası yapılamıyor. Ağır oyunlar düz Godot'tan yaklaşık
  10-20 kat yavaş.
- Değer verirken yapılan ad yanlışı (`bakye = bakiye - 30`) hâlâ sessiz.

## 27 Aralık'ta kapatılanlar

Yukarıdaki beş önemli eksik ile 2. hedef (donma) için çalışıldı. Her iş ayrı bir incelemeciyle, birleşmiş hâli de
bir kez daha sınandı. 66 hedefin tablosu yeniden ölçülmedi; aşağıdakiler kararları kendiliğinden yükseltmez.

| Eksik | Şimdi | Kalan |
|---|---|---|
| Büyük sayılar, 0.1 + 0.2 | Çalıştır, önizleme, EXE, web ve npm'de tam sayı tam kalır; 0.1 + 0.2 = 0.3 doğru | Oyunda 19 basamağı aşan sayı Türkçe hata verir; üs ve çok uzun ondalıkların son basamağı yere göre değişebilir |
| Pencere öğeleri | seçim, kaydırıcı, ilerleme, tablo, sekmeler, menü, ileti, tarih_seç, kısayol | Dosya seçme, ikinci pencere, sağ tık, grafik yok |
| Oyunda fare, dokunma, web | Fare ve parmak aynı olaylarla çalışır; oyun web sayfası olur | Safari, Firefox ve gerçek telefonda denenmedi; oyun kolu yok |
| Oyun hızı | 1000 nesneli kare 74 ms'den 5-7 ms'ye indi (çizim hariç); hesapların çoğu elle yazılmış Godot kodunun 1-3 katı | Sıralama ve asal sayma 5-6 kat; 3B nesneler ve köprülü oyun az hızlandı |
| Sessiz ad yanlışı | bakye = bakiye - 30 ve tırnakta kalan hesap yazarken söylenir | Kısa ve birbirine çok benzeyen adlarda bilerek susar |
| Olaylar pencereyi dondurmasın | Pencere çizilmeye devam eder, Durdur düğmesi çıkar | Web sayfası bekler; C ya da Dart paketi kullanan EXE donabilir |

## Son ölçümden sonra düzeltilenler

Aşağıdakiler yeniden ölçülmedi, bu yüzden hiçbir karar yükseltilmedi:

- Akıllı Düzelt, adı farklı yazılan liste, sözlük, yazı ve yazı kutusu için boş değer uydurmuyor; iki olasılığı
  anlatıp kodu olduğu gibi bırakıyor.
- İki sayı sorusunun cevabını toplamak (4 ve 6 için 46) artık yazarken söyleniyor.
- 0'dan başlayan döngü için önerilen aralık son öğeyi atlamıyor.

## Bu değerlendirmeye ne kadar güvenilir?

- Dili ben geliştirdim. Kararları bu yüzden benden ayrı çalışan yapay zekâ incelemecileri verdi; 25 Aralık
  kararlarını bir başkası çürütmeye çalıştı ve dört kararı düşürdü. Yine de hepsi yapay zekâ.
- Deneme programlarını da yapay zekâ yazdı. Yüzdeler seçilen programlara bağlı; günler arasındaki küçük farklar
  anlamlı olmayabilir.
- 26 Aralık'ta yalnızca 15 hedef yeniden ölçüldü (6, 8, 12, 15, 16, 19, 21, 27, 28, 41, 44, 54, 61, 62, 63) ve o kararları
  ayrıca çürütmeye çalışan olmadı. Kalan 51 hedefte 25 Aralık'ın kararı geçerli.
- Sınırda olan kararlar: 13, 27, 54, 62.
- **En değerli sonraki adım:** 3-5 gerçek kişinin (birkaçı çocuk) ilk 10 görevi yardımsız yapması, takıldıkları
  yerlerin ve sürenin yazılması.

## Ek: 66 hedefin tamamı

| No | Hedef | 24 Aralık | 25 Aralık | 26 Aralık | Kalan eksik |
|---|---|---|---|---|---|
| 1 | Kitabı okuyan, öğrendiğiyle kendi programını yazabilsin (kolay başlangıç) | büyük ölçüde | karşılıyor | karşılıyor | Kabul edilmeyen tek program "sayı_ = yok iken:" satırıydı. Dil burada parantez istiyor: (sayı_ = yok) iken:. İleti doğrusunu gösteriyor ama kitapta geçmiyor. Bunu yine bir yapay zekâ ölçtü; gerçek okurla deneme 2. maddede. |
| 2 | Kodlama bilmeyen çocuk, yetişkin ve yaşlı gerçekten kolay başlasın | ölçülemiyor | ölçülemiyor | ölçülemiyor | 5-8 gerçek kişi (birkaç çocuk, bir yetişkin, bir yaşlı) kitapla 4-5 görevi yazmalı. Süre, takılınan yer ve hata iletisinin anlaşılıp anlaşılmadığı not edilmeli. |
| 3 | Satır satır, tek okuyuşta anlaşılsın; Türkçe kelimeler çorba olmasın | büyük ölçüde | büyük ölçüde | büyük ölçüde | Gerçek okurla "bu program ne yapar?" sınavı yapılmadı. Belgedeki en az %80 doğru cevap hedefi hâlâ ölçülmedi. |
| 4 | "Okuması kolay, yazması zor" dil olmasın | kısmen | büyük ölçüde | büyük ölçüde | "kitaplar içindeki kitapları gez:" iletisi genel kaldı. "aralık(1-10)" sessizce kabul ediliyor ve hiçbir şey yapmıyor. Kalıbın kendisi hâlâ ezber istiyor; ileti çok iyi yardım ediyor ama gerçek kişiyle denenmedi. |
| 5 | Her şeyin tek ve sabit bir yazılışı olsun | büyük ölçüde | büyük ölçüde | büyük ölçüde | Aynı iş yine iki türlü yazılıyor: pencerede "genişlik 600", oyunda "genişlik: 600"; uzunluk(l) ama l.ilk(). Yazıyla değeri birleştirmenin yine üç yolu var: +, virgül ve {ad}. |
| 6 | Temel yazım hatalarında ileti gerçek nedeni ve doğru satırı söylesin | karşılıyor | büyük ölçüde | karşılıyor | "l,ekle(2)", "yaş &lt;- 5" ve "a = 5 b = 6" için ileti belirsiz. "1sayı" adında ikinci satır adı tırnağa aldırıyor. Bunlar daha seyrek yanlışlar. |
| 7 | Daha zor acemi hatalarında da ileti gerçek nedeni söylesin | kısmen | büyük ölçüde | büyük ölçüde | JavaScript yazımında ileti yanıltıyor ("; değil : olmalı"). append, split, "left" tuşu ve çarpıştı için doğrusu yazılmıyor. Setler farklı olduğu için %46 ile %63 kaba bir karşılaştırmadır; puanı tek başıma verdim. |
| 8 | Acemi hatası sessiz kalmasın, program çalışmadan yakalansın | kısmen | kısmen | kısmen | En bilinen acemi programı sessiz: iki girdi alıp a + b yazınca 4 ve 6 için 46 çıkıyor. Akıllı Düzelt bunu düzeltiyor ama editör söylemiyor. Değer verirken yanlış ad ve tırnak içinde kalan hesap da sessiz. |
| 9 | Hata iletileri sıcak ve her yaşa saygılı olsun | büyük ölçüde | büyük ölçüde | büyük ölçüde | Hitap hâlâ karışık: "mu demek istediniz", "taşıyın", "yazın" ile "yaz", "koy", "sil" yan yana. "yerleşik ile sayı arasında toplama yapamam" ve "işlev" gibi sözleri acemi bilmez. |
| 10 | AltGr isteyen işaret olmasın (dilin ilkesi) | büyük ölçüde | büyük ölçüde | büyük ölçüde | İlke kâğıt üzerinde hâlâ bozuk: kitap "{ad}" yazımını öneriyor. Zorunlu değil, virgül ya da + ile aynı sonuç alınıyor. |
| 11 | Hatalar program çalışmadan yakalanır (genel) | kısmen | büyük ölçüde | büyük ölçüde | Dörtte biri hâlâ önceden görülmüyor. En büyük boşluk hazır komutlara verilen yanlış türler ve girdiyle yapılan toplama. Oranlar benim seçtiğim programlara bağlı. |
| 12 | Bilinmeyen adlar önceden bulunur | büyük ölçüde | büyük ölçüde | büyük ölçüde | Değer verirken yapılan ad yanlışı 4 denemenin 4'ünde sessiz (sokr = skor + 2). Komutun içinde yalnız bir koşulda oluşan ad da ancak çalışırken duruyor. |
| 13 | Bilinmeyen alanlar önceden bulunur | kısmen | büyük ölçüde | büyük ölçüde | Sözlükten alınan nesne (s.al("a").odası), türü yazılmamış komut girdisi ve sayının olmayan özelliği (puan.değer) hâlâ ancak çalışırken duruyor. |
| 14 | Eksik ya da fazla girdi önceden bulunur | büyük ölçüde | büyük ölçüde | büyük ölçüde | İleti çoğunda yine yalnız sayıyı söylüyor ("2 girdi alıyor, burada 1 verildi"). Eksik girdinin adını yalnız bir denemede söyledi. |
| 15 | Yanlış türler önceden bulunur | kısmen | kısmen | büyük ölçüde | Karışık listede en_büyük ve sırala, sözlükten alınan yazıyla hesap, türü yazılmamış komut girdisi, öğe("1"), tekrar("3") ve parça("1", 3) hâlâ çalışırken duruyor. |
| 16 | Hesaplanan değere atama ve çember gibi bağlı değerler yakalanır | büyük ölçüde | büyük ölçüde | büyük ölçüde | Aynı türden kayıplar sürüyor: hesaplanan sözlükte s.koy("y", 2) ve hesaplanan nesnede n.art() sessizce kayboluyor. Listeyi başka ada alıp eklemek ve hesapla z = rastgele(1, 6) da söylenmiyor. |
| 17 | Seçilen hedefte çalışmayacak yapı önceden, Türkçe söylenir | büyük ölçüde | büyük ölçüde | büyük ölçüde | Web uyarısı hâlâ yazarken değil, dönüştürürken çıkıyor. Python gerektiren programda hangi satırın engel olduğu söylenmiyor. Aynı programda hem oyun hem oyun3b kullanınca uyarı çıkmıyor. Telefon denenmedi. |
| 18 | Tür yazmak zorunlu değildir | karşılıyor | karşılıyor | karşılıyor | Kendi türünün alanlarında tür yazmak yine zorunlu; bu bilinçli bir karar. |
| 19 | Akıllı Düzelt asla yanlış düzeltme yapmaz | karşılamıyor | karşılamıyor | karşılamıyor | "Asla" sözü tutulmuyor. Aynı yanlış listelerde sürüyor: kitaplar varken kitap.ekle(...) yazınca boş bir kitap listesi uyduruyor ve "kod artık hatasız çalışıyor" diyor. Sözlük, yazı biriktirme ve yazı kutusunda da böyle. |
| 20 | Akıllı Düzelt çok açıklayıcıdır | büyük ölçüde | büyük ölçüde | büyük ölçüde | Sessiz yanlış içeren 16 programda "düzeltilmesi gereken bir hata bulamadım" dedi. Örnek: girdiye 1 eklemek. Yanlış düzelttiği yerlerde de güven %90 ve üstü gösteriyor. |
| 21 | Akıllı Düzelt neredeyse her sorunu çözer | kısmen | kısmen | kısmen | Başlatılmamış toplam, 0'dan başlayan liste sırası, büyük(ad), %10, f"..." ve class düzelmiyor. Boşta kalan hesap ve yanlış sıralı koşul yalnızca anlatılıyor. Adı yanlış yazılan komutu (karal / kare_al) bulamıyor. |
| 22 | Akıllı Düzelt hızlıdır | karşılıyor | karşılıyor | karşılıyor | 1000 satıra yakın yanlışlı programda yazarken denetim yarım saniyeyi buluyor. Bilgisayar başka işlerle paylaşıldığı için süreler oynuyor. |
| 23 | Ekran durumun aynasıdır: değer değişince ekran kendiliğinden ve tahmin edilebilir biçimde güncellenir | büyük ölçüde | büyük ölçüde | büyük ölçüde | Yeni açık: program yazılanı sınırlıyorsa (en çok 5 harf, en çok 99) kutu ile değer ayrı düşüyor. Değer 99 iken kutuda 9999 yazıyor, kutudan çıkınca da düzelmiyor. Yazılanı büyük harfe çeviren kutuda araya harf eklenince imleç sona atlıyor. |
| 24 | Görünüm ve davranış sınırsız ayarlanabilir; yazar tam olarak istediğini elde eder | kısmen | kısmen | kısmen | Hedef “sınırsız” diyor. İleti kutusu, dosya seçme, ikinci pencere, klavye kısayolu, sağ tık, sürükleme ve yazı tipi seçimi yok. Listedeki her satıra kendi işaret ya da yazı kutusu bağlanamıyor. Sürükle-bırak tasarımcıyı eksik saymadım. |
| 25 | Hiçbir ayar yazmadan modern ve güzel görünüm | büyük ölçüde | büyük ölçüde | büyük ölçüde | Kutunun içindeki yazı kutusunun silik ipucu yazısı ayarsız temada zor okunuyor (karşıtlık 2,6). Canlı temanın hâlâ tek hâli var, koyusu yok; dil bunu artık açıkça söylüyor. |
| 26 | Asıl çalışma yolu yazarak çalışmak ve canlı önizleme | büyük ölçüde | büyük ölçüde | büyük ölçüde | Dosya ya da tarih kullanan program yazarken kendiliğinden görünmüyor, düğme gerekiyor; bu bilinçli bir güvenlik kararı. Telefon, koyu ve rahat görünümler yan yana gösterilmiyor. Paneli IDE'nin içinde açmadım. |
| 27 | Programlar herkese uygun: okunaklı yazı, karşıtlık, büyütülebilir yazı, klavye | kısmen | büyük ölçüde | büyük ölçüde | Canlı temada yazıların çoğu 3 ile 4,5 arasında. Seçilen siyah ya da beyaz okunmayabiliyor (rahat temada beyaz 1,0) ve uyarı yok. Yazıyı %200'e büyüten bir dil ayarı yok. |
| 28 | Olaylar pencereyi asla dondurmaz | karşılamıyor | karşılamıyor | karşılamıyor | Hedef "asla" diyor; hesap hâlâ ekranı çizen yerde. i &lt; 30000000 iken, sayısı bir değerde duran tekrar ve komuta verilen büyük sınır için uyarı da yok. |
| 29 | pack, grid, hook, mainloop gibi iç ayrıntılar kullanıcıya görünmez | büyük ölçüde | büyük ölçüde | büyük ölçüde | Küçük bir pürüz: mainloop() yazana “bu gerekmiyor” demek yerine “komut mainloop(): yaz” diye tanımlaması öneriliyor. Bunun dışında eksik görmedim. |
| 30 | Her özellik beş yerde (Çalıştır, EXE/Dart, önizleme-web, npm, oyun) aynı anlamda çalışır | büyük ölçüde | büyük ölçüde | büyük ölçüde | Farkların nedenleri aynı duruyor. Yeni 8 farkın 5'i büyük sayılar (21 faktöriyel, 2 üzeri 70). Diğerleri: iç içe 3000 çağrı, kendini içeren sözlük, ß harfi. Sıradan kullanıcı en çok büyük sayılara rastlar. |
| 31 | Bir yerde çalışmayan şey, çalıştırmadan önce açık Türkçe iletiyle söylenir; sessizce bozulmaz | büyük ölçüde | büyük ölçüde | büyük ölçüde | Büyük sayının başka yerde yuvarlanacağı hiç söylenmiyor; bir programda karşılaştırmanın cevabı sessizce tersine döndü. Derin çağrı sınırının yere göre değiştiği de söylenmiyor. Web'de tarih ve dosya için hâlâ "Python gerektirir" deniyor. npm'de seçenek verilmezse TYD satırı görünmüyor. |
| 32 | Programlar Windows, Linux ve macOS'ta çalışır | büyük ölçüde | büyük ölçüde | büyük ölçüde | macOS'ta yeni denemeler hiç çalışmadı: son iki seferde GitHub boş Mac bulamadı, iş iptal oldu. macOS'ta EXE, önizleme ve oyunun doğru çalıştığına kanıt yok. GitHub'daki Windows adımında 64 Dart, Flutter ve Godot testi hâlâ atlanıyor. |
| 33 | Programlar web'de çalışır | kısmen | kısmen | kısmen | Oyunlar hâlâ web sayfasına dönüştürülemiyor; oysa ilk tasarımın tablosunda oyun için web işaretli. tarih, dosya ve veritabanı da web'de yok. Gerçek tarayıcıda denemedim; web derlemesi bu işte yasaktı. |
| 34 | Programlar telefonda çalışır (Android, iOS) | karşılamıyor | karşılamıyor | karşılamıyor | Telefon programı üretmek için hiçbir şey yapılmamış; hedeften vazgeçildiğine dair yazılı karar da görmedim. Web sayfası belki telefonun tarayıcısında açılır, ama denemedim ve oyunlar için o yol da kapalı. |
| 35 | Oyun döngüsü ve ağır hesap Python'dan geçmez, hızlıdır | kısmen | kısmen | kısmen | Kalabalık oyun belirgin hızlanmadı: 300 top 17 ms (eski hâli 12), 1000 top 36 ms; akıcılık sınırı 16,7 ms. Oyunda döngü, elle yazılmış Godot kodundan hâlâ yaklaşık 13-24 kat yavaş. F5'te penceresiz programın hesabı hâlâ Python'dan geçiyor ve düz Python'dan yavaş. |
| 36 | Arayüz alanı | kısmen | kısmen | kısmen | Açılır liste, kaydırıcı, sekme, menü, tablo, ilerleme çubuğu, tarih seçici, simge, grafik, ileti kutusu, dosya seçme, kısayol ve ikinci pencere hâlâ yok. Küçük programlara yeter, yönetim programına yetmez. |
| 37 | Yapay zekâ alanı | kısmen | kısmen | kısmen | Asıl engel duruyor: tabloda şehir gibi bir yazı sütunu ya da tek boş hücre varsa model öğrenmiyor. Yazıyı sayıya döngüyle elle çevirince oldu; hazır komut yok. Resim ve ses modeli de yok. Sohbeti denemedim. |
| 38 | 2D oyun alanı | büyük ölçüde | büyük ölçüde | büyük ölçüde | Fare, dokunma ve oyun kolu yok. Saydamlık, boyut değiştirme, çizim sırası, parçacık, ışık, yol bulma, oyun içi düğme, tam ekran ve duraklatma da yok. Klavyeli küçük masaüstü oyunlarına yeter. |
| 39 | 3D oyun alanı | kısmen | kısmen | kısmen | Hazır model, doku, malzeme, fizik, ışık, sahne, animasyon, sis, su ve kalite ayarı dilde yok. Oyunlar hâlâ Godot'un en basit çizim kipiyle kuruluyor. Dört alanın en zayıfı olmayı sürdürüyor. |
| 40 | Orta düzey standart kitaplık (dosya, veri, internet, tarih, otomasyon) | kısmen | kısmen | kısmen | Excel, e-posta, dosya kopyalama ve taşıma, dosya izleme, komut satırı girdisi yok. İnternet isteğine anahtar eklenemiyor. Zamanlayıcı yalnızca pencerede var. Çoğu Python kapısıyla yapılabilir, ama Türkçe ve denetimli olmaz. |
| 41 | Başka dillere bağlantı: Python, JavaScript, C | büyük ölçüde | büyük ölçüde | büyük ölçüde | JavaScript'e TYD komutu Çalıştır'da verilemiyor; bunu Türkçe söylüyor. Sınıf nesnesi [object Object], Map ise [object Map] diye yazılıyor. C'de yapı alan işlev için bir değişiklik görmedim. |
| 42 | Başka dillere bağlantı: Java, C#, Go | büyük ölçüde | büyük ölçüde | büyük ölçüde | Kullanıcının JPype, pythonnet ya da Go derleyicisini ayrıca kurması gerekiyor. Eksikse çıkan ileti Türkçe ve ne yazılacağını söylüyor. Kendi Java, C# ve Go programlarımı çalıştıramadım; kanıt yalnızca projenin kendi testleri. |
| 43 | Motor kapısı: Python'un tüm gücüne erişim | büyük ölçüde | büyük ölçüde | büyük ölçüde | Köşeli parantez, with kalıbı ve Python sınıfından türetme yok (türetme bilerek bırakılmış). Sözlükten türemiş Python nesnelerinin kendi komutları kullanılamıyor (hatalar listesinde). Adım adım değer üreten nesneler ekrana İngilizce ve okunmaz yazılıyor. |
| 44 | Motor kapısı: Godot'un tüm gücüne erişim | kısmen | kısmen | kısmen | Motorun döndürdüğü nesnenin komutları hâlâ kullanılamıyor. Kendi Godot betiğini eklemek çalışmadı. Köprüyü kendiliğinden çıkaran yol yok; İngilizce adları bilmek gerekiyor. |
| 45 | Motor kapısı: Flutter'ın tüm gücüne erişim | karşılamıyor | karşılamıyor | karşılamıyor | Kullanıcı 8 hazır öğenin dışına çıkamıyor. Tasarımın 8.4 bölümünde söz verilen kapı arayüzde yok. |
| 46 | Büyük proje: modüller (10-20 dosya) | büyük ölçüde | büyük ölçüde | büyük ölçüde | Ana dosyayı, sürümü ve gereken kütüphaneleri tutan proje dosyası yok. dosya kitaplığını kullanan proje npm paketine ve önizlemeye giremiyor; bunu açıkça söylüyor. .trpy'den .tyd kullanımı sık alan adlarında bozuluyor (hatalar listesinde). |
| 47 | Sözleşmeler: yanlışlar çalışmadan önce bulunur | kısmen | büyük ölçüde | büyük ölçüde | Komutun döndürdüğü değer izlenmiyor: v.en_eski(f).kmm ya da toplam_km(f).büyük() ancak çalışınca hata veriyor. Parantezi unutulan komut ve başka dosyadaki sabitin değiştirilmesi de kaçıyor. Komutun ne döndürdüğünü yazmanın yolu yok. |
| 48 | Testler (test blokları) | büyük ölçüde | büyük ölçüde | büyük ölçüde | Oyun dosyasındaki testler çalışmıyor ve özet bunları "kalan test var" diye sayıyor; yazım yanlışı olan dosya da öyle sayılıyor. Yani oyun projesi hep başarısız görünebilir. Kodun ne kadarının sınandığını gösteren ölçüm yok. |
| 49 | Paket yöneticisi | karşılamıyor | karşılamıyor | karşılamıyor | Sürüm sabitleme ve projenin neye ihtiyaç duyduğunu yazan liste yok. Bugün çalışan proje, yarın yeni bir paket sürümüyle bozulabilir. |
| 50 | Başarım: ölçüm aracı (profil) ve hız | karşılamıyor | kısmen | kısmen | Hedefin ilk yarısı olan ölçüm aracı hâlâ yok: programın neresinin yavaş olduğunu gösteren bir şey bulamadım. Ağır hesaplı oyunlarda 10-20 kat fark yine hissedilir. Kararı yalnızca hız yükseltti. |
| 51 | Üretime hazır paketleme (imzalı masaüstü, telefon, web) | kısmen | kısmen | kısmen | İmzalama, telefon paketi, kurulum programı, oyunun web çıktısı ve kullanıcının kendi şirket adı ile sürümü yok. Mağazaya hazır değil. |
| 52 | Profesyonel düzey: öğrenme oyuncağı değil, yayımlanabilir ürün | kısmen | kısmen | kısmen | Hedefin saydığı paket yöneticisi, ölçüm aracı, imza, telefon paketi ve Flutter kapısı hâlâ yok; arayüz öğesi de artmadı. Arkadaşa verilecek küçük program ve oyunlara uygun, satılacak ürüne henüz değil. |
| 53 | Hiç bilmeyen çocuk, kitabı açmadan TürKod'un içinde küçük görevlerle öğrenir (öğrenme kipi) | ölçülemiyor | ölçülemiyor | ölçülemiyor | Gerçek çocukla deneme yok; “öğrenir” demek için bu şart. Reddedilen 6 doğru çözüm işi yapıyordu ama istenen kalıbı kullanmıyordu. Harika! görevinde yazıyı bir değerde tutan çalışan program da reddediliyor. |
| 54 | Denetle düğmesi yanlışı yakalar, doğru geri bildirim verir | kısmen | büyük ölçüde | büyük ölçüde | Rastgele artan ya da 3'te duran sayaç, 8'de kaybolan Harika!, Başlat'ta 5'ten başlayan geri sayım, çok yavaş ya da süre'siz düşen top övülüyor. Elle yazılan 11 ve 4 de geçiyor. |
| 55 | TYD'den Python'a geçiş yolu | büyük ölçüde | büyük ölçüde | büyük ölçüde | 0.1 + 0.2 farkı (0.3 yerine 0.30000000000000004) hâlâ notlarda yok. Pencere ve oyun Python'a taşınmıyor; program bunu söylüyor. Python görevlerinde while, soru sorma, sınıf ve sözlük yok. |
| 56 | IDE desteği: renklendirme, tamamlama, tanıma git, ad değiştirme, biçimlendirme | büyük ölçüde | büyük ölçüde | büyük ölçüde | Program başka bir .tyd dosyası kullanınca döngüdeki nesnede tanıma git yanlış satıra gidiyor, ad değiştirme de yapılamıyor (program bozulmuyor). Pencerede ile yazınca ayarlar (kalın, renk ...) önerilmiyor. Renkleri ekranda görmedim. |
| 57 | IDE desteği: hata ayıklayıcı | kısmen | büyük ölçüde | büyük ölçüde | Oyunlarda hata ayıklama yok; ama artık çalışıyormuş gibi görünmüyor, nedeni ve yerine ne yapılacağı Türkçe söyleniyor. Gerçek pencereyle ve IDE ekranında denemedim. |
| 58 | IDE desteği: Kodi ve yapay zekâ, birinci dil kadar | kısmen | büyük ölçüde | büyük ölçüde | Gerçek yapay zekâyla başarı oranı bilinmiyor; ağ kullanmadım. Yapay zekâların sık yaptığı puan += 1 yanlışını Kodi kendi düzeltemiyor, modele geri soruyor. Üç denemede düzelmezse kod verilmiyor. |
| 59 | Kaçınılan tuzak: kelime kelime kitaplık çevirisi | büyük ölçüde | büyük ölçüde | büyük ölçüde | Hazır olmayan kitaplıklar için üretilen köprüde İngilizce kalan adlar ve “herhangi” türleri eski ölçümdeki eksik; yeni başlayana uygun değil. |
| 60 | Kaçınılan tuzak: sürümden sürüme kelimelerin yazılışını değiştirmek | ölçülemiyor | ölçülemiyor | ölçülemiyor | Değişmedi: yaklaşık üç haftalık bir geçmiş ve TYD yayımlanmadı. Asıl sınav, kullanıcıların elinde eski programlar varken gelecek. |
| 61 | Kaçınılan tuzak: kullanıcıya iç mekanizmaları göstermek | büyük ölçüde | büyük ölçüde | büyük ölçüde | .trpy içinden .tyd türünde olmayan puan alanı istenince "score" diye bir şey bulamadım yazıyor. Başka dillerin nesneleri [object Object] ve &lt;SceneTree#25367152033> diye görünüyor. |
| 62 | Kaçınılan tuzak: hataları ancak çalışırken bulmak | kısmen | büyük ölçüde | büyük ölçüde | Sözlükten alınan nesnenin alanı, türü yazılmamış girdi, sıfır tutan değere bölme, kısa listede öğe(5), boş listede ilk() ve cevap vermeyen komutla hesap çalışırken duruyor. |
| 63 | TürKod dili ve TYD yan yana yaşar | kısmen | kısmen | büyük ölçüde | .trpy'de .tyd türünden sınıf türetince "en çok 0 değer alıyor" deyip duruyor (önceki sürümde de böyle). --kontrol, .tyd türünün olmayan alanını görmüyor. |
| 64 | Tek üründe iki Türkçe dil yeni başlayana yardım mı ediyor, kafasını mı karıştırıyor? | ölçülemiyor | ölçülemiyor | ölçülemiyor | Ölçmek için iki küçük gerçek grup gerekir: biri yalnızca TYD ile, öbürü iki dili birden görerek başlasın; ilk çalışan programa kadar geçen süre ve karıştırılan sözcükler sayılsın. |
| 65 | Sürdürülebilirlik: kod büyüklüğü, tekrar, bağımlılıklar | kısmen | kısmen | kısmen | Tek kişinin emeği görünüyor; o durursa altı yolu eş tutacak kimse yok. Penceresiz programı EXE yapmak için Flutter, oyun için Godot gerekiyor (eski bulgu, yeniden bakmadım). |
| 66 | Gerçek kullanıcı kanıtı | ölçülemiyor | ölçülemiyor | ölçülemiyor | En ucuz adım aynı: 3-5 gerçek kişi ilk 10 görevi yardımsız yapsın, takıldıkları yer ve süre yazılsın. |
