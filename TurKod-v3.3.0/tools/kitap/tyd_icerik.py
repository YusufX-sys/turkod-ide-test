"""Kitabın "TYD: Türkçe Yazılım Dili" bölümünün içeriği (Bölüm 22).

Biçim kilavuz_icerik.py ile aynıdır (blok türleri orada anlatılır). Bölümü
`python tools/kitap/kilavuz_ekle.py` ekler / yeniler.

Kod örnekleri doğrulanır: bir ("kod", "x.tyd", ...) bloğunun hemen ardından gelen
("terminal", ...) bloğu, kodun TYD ile gerçekten çalıştırılmasından çıkan çıktıyla
aynı olmalıdır; terminali olmayan .tyd kodu da hatasız denetlenmelidir (adı
"hatali" ile başlayanlar hariç). Denetim: `python tools/kitap/tyd_icerik.py`.

Dil: çocuğa "sen" diye, sıcak ve benzetmeli; Kodi balonları ve Mini Görevler.
"""

BOLUM_NO = 22
BOLUM_ADI = "TYD: Türkçe Yazılım Dili"
ALT_BASLIK = "TürKod'un yeni kardeşi TYD, sayfa sayfa. Pencereli programlar da burada!"

SAYFALAR = [
    # ------------------------------------------------------------------ 1
    ("TYD ile tanış", "TürKod'un yeni kardeşi: Türkçe Yazılım Dili", [
        ("paragraf", "Şimdiye kadar TürKod ile kod yazdın. TürKod, Python'un Türkçe hâli gibidir. Şimdi sana "
                     "yepyeni bir dil tanıtacağım: **TYD**, yani **Türkçe Yazılım Dili**. TYD bir çeviri dili "
                     "değil; baştan Türkçe düşünülerek yapıldı. Cümleleri neredeyse konuşur gibi okunur: "
                     "`3 kez tekrarla:` ya da `meyveler içindeki her meyve için:`."),
        ("paragraf", "TYD'nin en sevdiğim yanı şu: **renkli, düğmeli, modern pencereler** yapmayı çok "
                     "kolaylaştırıyor. Hem de yazarken pencereyi yanında canlı canlı görüyorsun!"),
        ("tablo", ["", "TürKod", "TYD"], [
            ["Dosya", "selam.trpy", "selam.tyd"],
            ["Ekrana yazmak", "yazdır(\"Merhaba\")", "yazdır \"Merhaba\""],
            ["Not (yorum)", "# not", "-- not"],
            ["Tekrar", "için i aralık(3):", "3 kez tekrarla:"],
            ["Eşit mi?", "eğer a == b:", "eğer a = b:"],
            ["Kendi komutun", "fonksiyon selamla(ad):", "komut selamla(ad):"],
            ["Pencere", "Kütüphane gerekir", "pencere \"Başlık\": (dilin içinde)"],
        ], [1.2, 1.7, 2.2]),
        ("kutu", "ipucu", "Yeni bir TYD dosyası için **Dosya → Yeni TYD Dosyası**'nı seç. TürKod dosyanın "
                          "uzantısına (.tyd) bakarak TYD olduğunu anlar; renkleri, denetimi ve çalıştırmayı "
                          "ona göre yapar. İki dili aynı projede yan yana kullanabilirsin."),
        ("kodi", "TürKod'u biliyorsan TYD'yi bir öğleden sonrada öğrenirsin. Hadi başlayalım!"),
    ]),
    # ------------------------------------------------------------------ 2
    ("İlk TYD programın", "Merhaba demenin en kısa yolu", [
        ("kod", "merhaba.tyd", [
            "-- İlk TYD programım",
            "yazdır \"Merhaba, ben TYD!\"",
            "yazdır \"2 + 3 =\", 2 + 3",
        ]),
        ("terminal", ["Merhaba, ben TYD!", "2 + 3 = 5"]),
        ("paragraf", "`yazdır` sözcüğünden sonra parantez gerekmez. Birden çok şeyi **virgülle** ayırırsan "
                     "TYD aralarına boşluk koyarak yan yana yazar. `--` ile başlayan satır bir **nottur**; "
                     "program onu okumaz, sana ve arkadaşlarına hatırlatma olsun diye yazılır."),
        ("baslik", "TYD'nin üç altın kuralı"),
        ("maddeler", [
            "Bir blok (eğer, tekrar, komut ...) **iki noktayla** (`:`) başlar.",
            "Bloğun içindeki satırlar **4 boşluk** içeriden yazılır. TürKod Tab tuşunda bunu kendisi yapar.",
            "Yazılar **çift tırnak** içinde olur: `\"Merhaba\"`.",
        ]),
        ("kutu", "gorev", "Kendi adını ve en sevdiğin hayvanı yazdıran bir TYD programı yaz. Sonra "
                          "`yazdır \"10 x 7 =\", 10 * 7` satırını ekleyip çalıştır."),
    ]),
    # ------------------------------------------------------------------ 3
    ("Değerler ve hesaplar", "Kutulara isim ver, içine bir şey koy", [
        ("kod", "degerler.tyd", [
            "ad = \"Ece\"",
            "yaş = 9",
            "puan = 0",
            "hesapla iki_kat = puan * 2",
            "puan = 7",
            "yazdır ad + \" \" + yaş + \" yaşında\"",
            "yazdır \"Puan:\", puan, \"İki katı:\", iki_kat",
            "yazdır 7 / 2, 10 % 3",
        ]),
        ("terminal", ["Ece 9 yaşında", "Puan: 7 İki katı: 14", "3.5 1"]),
        ("paragraf", "`puan = 0` yazınca **puan** adında bir kutu açılır, içine 0 konur. Bir yazıyla bir sayıyı "
                     "`+` ile birleştirirsen sayı kendiliğinden yazıya döner: `\"Ece \" + 9` sonucu "
                     "`Ece 9` olur. TYD'de tek bir sayı türü vardır: `7 / 2` gerçekten `3.5` eder, "
                     "`10 % 3` ise bölümden kalanı (1) verir."),
        ("kutu", "bilgi", "`hesapla` sihirli bir kutudur: içindeki hesap her bakışında **yeniden yapılır**. "
                          "Yukarıda `iki_kat`, puan 0 iken tanımlandı ama puan 7 olunca kendiliğinden 14 oldu. "
                          "Hesaplanan bir değeri elle değiştiremezsin; TYD buna izin vermez."),
        ("kutu", "bilgi", "**Büyükler için:** Virgüllü sayılarda bilgisayar gözle görülmeyecek kadar küçük bir "
                          "artık bırakır. TYD bu artığı saymaz: `0.1 + 0.2 = 0.3` doğru çıkar. Tam sayılar ne "
                          "kadar büyürse büyüsün tam kalır. Yalnızca oyunda sınır vardır: 19 basamağı aşan "
                          "sayıda oyun durur ve satırını söyler."),
        ("kutu", "gorev", "`kenar = 5` ve `hesapla alan = kenar * kenar` yaz. Alanı yazdır, sonra "
                          "`kenar = 8` deyip alanı yeniden yazdır. Ne oldu?"),
    ]),
    # ------------------------------------------------------------------ 4
    ("Karar vermek: eğer", "Program da düşünüp seçebilir", [
        ("kod", "karar.tyd", [
            "sıcaklık = 28",
            "eğer sıcaklık > 30:",
            "    yazdır \"Çok sıcak, şapkanı al!\"",
            "değilse eğer sıcaklık >= 20:",
            "    yazdır \"Hava güzel, parka gidelim.\"",
            "değilse:",
            "    yazdır \"Montunu unutma.\"",
            "eğer sıcaklık = 28 ve sıcaklık <> 30:",
            "    yazdır \"Tam 28 derece!\"",
        ]),
        ("terminal", ["Hava güzel, parka gidelim.", "Tam 28 derece!"]),
        ("paragraf", "`eğer` bir soru sorar. Cevap **doğru** ise altındaki girintili satırlar çalışır. "
                     "Olmazsa sıradaki `değilse eğer` denenir; hiçbiri olmazsa `değilse` çalışır."),
        ("tablo", ["Yaz", "Anlamı", "Örnek"], [
            ["=", "eşit mi?", "puan = 10"],
            ["<>", "eşit değil mi?", "cevap <> \"evet\""],
            ["<  >", "küçük mü? büyük mü?", "yaş < 12"],
            ["<=  >=", "küçük ya da eşit, büyük ya da eşit", "puan >= 50"],
            ["ve, veya, değil", "soruları birleştirir", "yaş > 7 ve yaş < 12"],
        ], [1.1, 2.2, 2.0]),
        ("kutu", "dikkat", "TYD'de eşitlik için **tek** `=` yeter. Alışkanlıkla `==` yazarsan TYD seni nazikçe "
                           "uyarır: \"Eşitlik için tek = yeter\"."),
    ]),
    # ------------------------------------------------------------------ 4b
    ("Soru sor: girdi", "Programın seninle konuşsun", [
        ("paragraf", "Şimdiye kadar hep program konuştu. `girdi` ile sıra sana gelir: program soruyu yazar, "
                     "bekler ve senin yazdığın cevabı alır."),
        ("kod", "tahmin.tyd", [
            "ad = girdi(\"Adın ne? \")",
            "tuttuğum = 7",
            "tahmin = sayıya(girdi(\"1 ile 10 arasında bir sayı söyle: \"))",
            "eğer tahmin = tuttuğum:",
            "    yazdır \"Bildin, {ad}!\"",
            "değilse eğer tahmin < tuttuğum:",
            "    yazdır \"Daha büyük bir sayıydı, {ad}.\"",
            "değilse:",
            "    yazdır \"Daha küçük bir sayıydı, {ad}.\"",
        ]),
        ("terminal", ["Adın ne? Ece", "1 ile 10 arasında bir sayı söyle: 4", "Daha büyük bir sayıydı, Ece."]),
        ("paragraf", "`girdi` cevabı hep **yazı** olarak verir; sen 4 yazsan bile onun gözünde bu `\"4\"` "
                     "yazısıdır. Onunla hesap yapacaksan ya da karşılaştıracaksan `sayıya(...)` içine al. Tırnağın "
                     "içindeki `{ad}` ise adın değerini oraya koyar. Süslü parantezler Türkçe klavyede "
                     "`AltGr+7` ve `AltGr+0` ile yazılır."),
        ("kutu", "dikkat", "Sayı beklerken \"dört\" diye yazı yazılırsa program durur. Durmasın istersen "
                           "**Dene, olmazsa** sayfasındaki `dene:` bloğunu kullan. Pencereli programda ise soru "
                           "yerine yazı kutusu (`giriş`) olur."),
        ("kutu", "gorev", "`tuttuğum = 7` yerine `tuttuğum = rastgele(1, 10)` yaz: artık cevabı sen de "
                          "bilmiyorsun! Sonra `3 kez tekrarla:` ile üç tahmin hakkı ver."),
    ]),
    # ------------------------------------------------------------------ 5
    ("Tekrar tekrar", "Sıkıcı işleri bilgisayara bırak", [
        ("kod", "tekrar.tyd", [
            "3 kez tekrarla:",
            "    yazdır \"Hip hip hurra!\"",
            "meyveler = liste(\"elma\", \"armut\", \"kiraz\")",
            "meyveler içindeki her meyve için:",
            "    yazdır \"Ben\", meyve, \"severim.\"",
            "sayı = 1",
            "sayı <= 100 iken:",
            "    sayı = sayı * 2",
            "yazdır \"İlk büyük sayı:\", sayı",
        ]),
        ("terminal", ["Hip hip hurra!", "Hip hip hurra!", "Hip hip hurra!", "Ben elma severim.",
                      "Ben armut severim.", "Ben kiraz severim.", "İlk büyük sayı: 128"]),
        ("maddeler", [
            "**kez tekrarla**: kaç kez yapılacağını biliyorsan. `10 kez tekrarla:`",
            "**içindeki her ... için**: bir listenin her öğesi için. Öğenin adını sen seçersin.",
            "**iken**: bir şey doğru olduğu sürece. Yukarıda sayı 100'ü geçene kadar ikiye katlandı.",
            "Döngünün içinde **dur** döngüden çıkar, **sonraki** sıradaki tura geçer.",
        ]),
        ("kutu", "gorev", "`aralık(1, 10) içindeki her sayı için:` ile 1'den 10'a kadar her sayının "
                          "karesini yazdır. Sonra yalnızca çift sayıları yazdırmak için bir `eğer` ekle "
                          "(ipucu: `sayı % 2 = 0`)."),
    ]),
    # ------------------------------------------------------------------ 6
    ("Listeler ve yazılar", "Birçok şeyi tek kutuda taşı", [
        ("kod", "liste.tyd", [
            "notlar = liste(70, 95, 82)",
            "notlar.ekle(60)",
            "notlar.koy(2, 90)",
            "notlar.sırala()",
            "yazdır notlar",
            "yazdır \"İlk not:\", notlar.öğe(1), \"Kaç not:\", uzunluk(notlar)",
            "yazdır \"En yüksek:\", en_büyük(notlar), \"Toplam:\", toplam(notlar)",
            "yazdır \"ırmak\".büyük(), \"İZMİR\".küçük()",
        ]),
        ("terminal", ["liste(60, 70, 82, 90)", "İlk not: 60 Kaç not: 4", "En yüksek: 90 Toplam: 302",
                      "IRMAK izmir"]),
        ("paragraf", "Liste, sıra sıra dizilmiş kutular gibidir. TYD'de liste `liste(...)` ile yapılır; köşeli "
                     "parantez yoktur. Bir listenin komutları nokta ile çağrılır: `notlar.ekle(60)` sona "
                     "ekler, `notlar.koy(2, 90)` ikinci kutudakini çıkarıp yerine 90 koyar."),
        ("kutu", "bilgi", "TYD'de listeler **1'den** sayılır, tıpkı senin gibi! İlk öğe `notlar.öğe(1)`'dir. "
                          "Olmayan bir öğe istersen TYD söyler: \"Listede 5. öğe yok, listede 2 öğe var.\""),
        ("kutu", "bilgi", "TYD Türkçe harfleri bilir: `\"ırmak\".büyük()` doğru biçimde `IRMAK` olur, "
                          "`\"İZMİR\".küçük()` de `izmir`. Başka dillerde bu çoğu zaman yanlış çıkar. Sıralarken de "
                          "Türk alfabesine uyar: çilek, ceviz'den sonra, dut'tan önce gelir."),
    ]),
    # ------------------------------------------------------------------ 7
    ("TYD'nin hazır komutları", "Alet çantandaki her şey", [
        ("tablo", ["Komut", "Ne yapar?", "Örnek → sonuç"], [
            ["uzunluk(x)", "Listenin ya da yazının uzunluğu", "uzunluk(\"kedi\") → 4"],
            ["liste(...)", "Yeni bir liste", "liste(1, 2, 3)"],
            ["aralık(a, b)", "a'dan b'ye sayılar (b dahil)", "aralık(1, 3) → liste(1, 2, 3)"],
            ["aralık(.., adım: n)", "n'er n'er sayar (0.5 de olur)", "aralık(1, 7, adım: 3) → liste(1, 4, 7)"],
            ["sayıya(x)", "Yazıyı sayıya çevirir", "sayıya(\"3,5\") → 3.5"],
            ["yazıya(x)", "Sayıyı yazıya çevirir", "yazıya(12) → \"12\""],
            ["girdi(soru)", "Kullanıcıya soru sorar", "ad = girdi(\"Adın? \")"],
            ["rastgele(a, b)", "a ile b arası rastgele tam sayı", "rastgele(1, 6) → zar!"],
            ["yuvarla(x)", "Okuldaki gibi yuvarlar", "yuvarla(2.5) → 3"],
            ["yuvarla(x, b)", "Virgülden sonra b basamak bırakır", "yuvarla(3.14159, 2) → 3.14"],
            ["mutlak(x)", "Eksi işaretini atar", "mutlak(-4) → 4"],
            ["en_büyük, en_küçük", "En büyük / en küçük", "en_küçük(4, 2, 8) → 2"],
            ["toplam(liste)", "Sayıların toplamı", "toplam(liste(1, 2)) → 3"],
            ["hata_ver(ileti)", "Yanlışı bildirir (bkz. dene)", "hata_ver(\"Sıfır olmaz.\")"],
        ], [1.4, 2.0, 2.2]),
        ("baslik", "Noktayla çağrılanlar"),
        ("tablo", ["Kimin?", "Komutlar"], [
            ["Liste", "ekle(x), ekle_başa(x), koy(sıra, x), çıkar(x), içerir(x), öğe(sıra)"],
            ["", "sırala(), ters(), ilk(), son(), sıra(x), boş_mu()"],
            ["", "parça(baş, son), birleştir(ayraç)"],
            ["", "süz(komut), dönüştür(komut), bul(komut), sırala(göre: komut)"],
            ["Yazı", "büyük(), küçük(), kırp(), böl(ayraç), içerir(x), değiştir(eski, yeni)"],
            ["", "başlıyor_mu(x), bitiyor_mu(x), parça(baş, son), tekrar(n), harfler(), boş_mu()"],
            ["Sözlük", "al(ad), koy(ad, değer), içerir(ad), çıkar(ad), anahtarlar(), değerler()"],
        ], [1.0, 4.4]),
    ]),
    # ------------------------------------------------------------------ 8
    ("Kendi komutunu yaz", "Bir kez öğret, istediğin kadar kullan", [
        ("kod", "komut.tyd", [
            "komut selamla(ad, selam = \"Merhaba\"):",
            "    ver selam + \", \" + ad + \"!\"",
            "",
            "yazdır selamla(\"Ali\")",
            "yazdır selamla(\"Ayşe\", \"Günaydın\")",
            "",
            "altın = 0",
            "komut altın_topla(kaç):",
            "    altın = altın + kaç",
            "",
            "altın_topla(5)",
            "altın_topla(3)",
            "yazdır \"Altınım:\", altın",
        ]),
        ("terminal", ["Merhaba, Ali!", "Günaydın, Ayşe!", "Altınım: 8"]),
        ("paragraf", "`komut` ile kendi komutunu yaparsın. Parantez içindekiler komutun **girdileridir**. "
                     "`selam = \"Merhaba\"` bir varsayılan değerdir: o girdiyi vermezsen \"Merhaba\" kullanılır. "
                     "`ver` komutun cevabını geri verir."),
        ("paragraf", "`altın_topla` ise programın **altın** değerini değiştiriyor. TYD'de bir komut, programın "
                     "en dışında tanımlanmış bir değere doğrudan ekleme yapabilir; özel bir sözcük gerekmez."),
        ("kutu", "gorev", "`komut alan(en, boy):` yaz; dikdörtgenin alanını `ver` ile geri versin. "
                          "`yazdır alan(3, 4)` 12 yazmalı."),
    ]),
    # ------------------------------------------------------------------ 8b
    ("Sözlük ve yazının içinde değer", "Her şeyi adıyla sakla", [
        ("kod", "sozluk.tyd", [
            "puanlar = sözlük(\"Ece\": 90, \"Ali\": 75)",
            "puanlar.koy(\"Can\", 60)",
            "",
            "yazdır puanlar.al(\"Ece\")",
            "yazdır puanlar.al(\"Zeynep\", 0)",
            "",
            "puanlar içindeki her ad için:",
            "    yazdır \"{ad} {puanlar.al(ad)} puan aldı.\"",
        ]),
        ("terminal", ["90", "0", "Ece 90 puan aldı.", "Ali 75 puan aldı.", "Can 60 puan aldı."]),
        ("paragraf", "**Sözlük**, her değeri bir adla saklar: `\"Ece\": 90` demek \"Ece'nin değeri 90\" demektir. "
                     "`koy` yeni bir ad ekler, `al` adın değerini verir. İkinci girdi, ad yoksa ne verileceğidir: "
                     "`al(\"Zeynep\", 0)` Zeynep yoksa 0 verir."),
        ("tablo", ["Sözlük komutu", "Ne yapar?"], [
            ["al(ad), al(ad, yoksa)", "Adın değerini verir"],
            ["koy(ad, değer)", "Ekler ya da değiştirir"],
            ["içerir(ad), çıkar(ad)", "Var mı bakar / siler"],
            ["anahtarlar(), değerler()", "Bütün adlar / bütün değerler"],
        ], [2.2, 3.2]),
        ("paragraf", "Yazının içine **süslü parantezle** değer koyabilirsin: `\"{ad} {puanlar.al(ad)} puan aldı.\"` "
                     "Artık `+` ile parça parça birleştirmen gerekmez. Bu işaretler Türkçe klavyede `AltGr+7` ve "
                     "`AltGr+0`'dır. Süslü parantezin kendisini yazmak için `{{` ve `}}` yaz."),
        ("kutu", "gorev", "Üç arkadaşının yaşını bir sözlüğe koy; her biri için "
                          "`\"{ad} {yaş} yaşında.\"` yazdır."),
    ]),
    # ------------------------------------------------------------------ 8c
    ("Kendi türün", "Bilgiyi ve komutları bir araya topla", [
        ("kod", "tur.tyd", [
            "tür Öğrenci:",
            "    ad: yazı",
            "    puan: sayı = 0",
            "",
            "    komut puan_ekle(kaç: sayı):",
            "        bu.puan = bu.puan + kaç",
            "",
            "    komut geçti_mi():",
            "        ver bu.puan >= 50",
            "",
            "ece = Öğrenci(\"Ece\", 40)",
            "ece.puan_ekle(20)",
            "yazdır ece",
            "yazdır ece.geçti_mi()",
        ]),
        ("terminal", ["Öğrenci(ad: \"Ece\", puan: 60)", "doğru"]),
        ("paragraf", "`tür` ile kendi türünü yaparsın. Önce **alanları** yazarsın: her öğrencinin bir adı ve "
                     "puanı var. `= 0` varsayılan değerdir. Sonra türün **komutları** gelir. Komutun içinde "
                     "`bu`, o anki öğrencidir: `bu.puan` \"bu öğrencinin puanı\" demektir."),
        ("paragraf", "Yeni bir öğrenci için türün adını komut gibi çağır: `Öğrenci(\"Ece\", 40)`. Alanları "
                     "adıyla da verebilirsin: `Öğrenci(ad: \"Ali\")`. Türün komutlarında da öyle: "
                     "`ece.puan_ekle(kaç: 20)`. Alanları aynı olan iki öğrenci eşittir."),
        ("kutu", "bilgi", "TYD alanların türünü denetler: `Öğrenci(\"Ece\", \"çok\")` yazarsan program "
                          "çalışmadan söyler: \"puan\" özelliği sayı ister; burada yazı var."),
    ]),
    # ------------------------------------------------------------------ 8d
    ("Dene, olmazsa", "Yanlış olunca program durmasın", [
        ("kod", "dene.tyd", [
            "komut böl(a, b):",
            "    eğer b = 0:",
            "        hata_ver(\"Sıfıra bölünemez.\")",
            "    ver a / b",
            "",
            "dene:",
            "    yazdır böl(10, 4)",
            "    yazdır böl(1, 0)",
            "    yazdır \"Buraya gelinmez.\"",
            "olmazsa:",
            "    yazdır \"Olmadı: {hata}\"",
            "",
            "yazdır \"Program devam ediyor.\"",
        ]),
        ("terminal", ["2.5", "Olmadı: Sıfıra bölünemez.", "Program devam ediyor."]),
        ("paragraf", "`dene:` bloğundaki satırlar sırayla çalışır. Bir yanlış olursa blok orada durur ve "
                     "`olmazsa:` bloğu çalışır. `hata`, olan yanlışın Türkçe iletisidir. Yanlış olmazsa "
                     "`olmazsa:` hiç çalışmaz."),
        ("paragraf", "`hata_ver` ile yanlışı sen de bildirebilirsin. Onu yakalayan bir `dene` yoksa program "
                     "durur ve iletin ekranda görünür."),
        ("kutu", "ipucu", "Önceden denetleyebildiğin şeyler için `eğer` daha açıktır. `dene` ise "
                          "**önceden bilemediğin** yanlışlar içindir: bir dosya, internet ya da kullanıcının "
                          "yazdığı bir şey. `dene` oyunlarda da çalışır: oyununda bir yanlış olursa oyun "
                          "durmaz, `olmazsa:` çalışır."),
    ]),
    # ------------------------------------------------------------------ 8e
    ("Komutu komuta ver", "Listeyi tek satırda süz, dönüştür, sırala", [
        ("kod", "suz.tyd", [
            "sabit GEÇME_NOTU = 50",
            "",
            "komut geçti_mi(not_):",
            "    ver not_ >= GEÇME_NOTU",
            "",
            "komut iki_katı(x):",
            "    ver x * 2",
            "",
            "notlar = liste(70, 30, 90, 45)",
            "yazdır notlar.süz(geçti_mi)",
            "yazdır notlar.dönüştür(iki_katı)",
            "yazdır notlar.bul(geçti_mi)",
            "yazdır aralık(10, 1, adım: -3)",
        ]),
        ("terminal", ["liste(70, 90)", "liste(140, 60, 180, 90)", "70", "liste(10, 7, 4, 1)"]),
        ("paragraf", "Bir komutun adını başka bir komuta **girdi** olarak verebilirsin. `süz`, listedeki "
                     "her not için `geçti_mi`'yi çağırır ve doğru dediklerini tutar. `dönüştür` her öğeyi "
                     "değiştirir, `bul` uyan ilk öğeyi verir (yoksa `yok`). Sıralamak için: "
                     "`adlar.sırala(göre: uzunluğu)`."),
        ("paragraf", "`sabit` ile yazılan değer hiç değişmez: `GEÇME_NOTU = 60` yazarsan TYD seni hemen "
                     "uyarır. Komut, kullanıldığı satırdan **yukarıda** yazılır."),
        ("kutu", "gorev", "`komut kısa_mı(ad):` yaz (4 harften kısa mı?). Sonra "
                          "`liste(\"Ali\", \"Zeynep\", \"Can\").süz(kısa_mı)` ne yazdırır?"),
    ]),
    # ------------------------------------------------------------------ 8f
    ("Testlerle güvende ol", "Komutların doğru çalışıyor mu? TYD denesin", [
        ("kod", "test.tyd", [
            "komut ortalama(l: liste(sayı)):",
            "    ver toplam(l) / uzunluk(l)",
            "",
            "yazdır ortalama(liste(70, 90))",
            "",
            "test \"ortalama\":",
            "    doğrula ortalama(liste(2, 4)) = 3",
            "    doğrula ortalama(liste(5)) = 5",
            "",
            "test \"boş liste\":",
            "    doğrula ortalama(liste()) = 0",
        ]),
        ("terminal", ["80"]),
        ("paragraf", "`test \"ad\":` bloğu bir denemedir; içindeki `doğrula` satırları doğru olmalıdır. "
                     "Program çalışınca testler **çalışmaz**; onları terminalde `turkod test test.tyd` "
                     "ile ya da Komut Paleti'nde **TYD: Testleri Çalıştır** ile çalıştırırsın "
                     "(`turkod test .` klasördeki hepsini dener):"),
        ("terminal", [
            "✓ ortalama",
            "✗ boş liste (10. satırdaki test) — Sıfıra bölünemez.",
            "",
            "2 test: 1 geçti, 1 kaldı.",
        ]),
        ("paragraf", "`l: liste(sayı)` girdinin yalnızca sayı tutan bir liste olduğunu söyler; "
                     "`sözlük(yazı, sayı)` da olur. Bir kitaplıkta adı `_` ile başlayan komutlar "
                     "kitaplığın kendine aittir, dışarıdan kullanılamaz."),
        ("kutu", "gorev", "Kaldığı görülen testi düzelt: `ortalama` boş listede 0 versin. "
                          "İpucu: `eğer uzunluk(l) = 0:`"),
    ]),
    # ------------------------------------------------------------------ 9
    ("TYD sana nasıl yardım eder?", "Hataların dostça anlatıldığı dil", [
        ("paragraf", "TYD yanlışların çoğunu **program çalışmadan önce**, sen yazarken bulur. Hatalı satır "
                     "kırmızıyla işaretlenir; fareyi üstüne getirince ne olduğunu sıcak bir Türkçeyle söyler. "
                     "Çoğu zaman da doğrusunu önerir: durum çubuğundaki **Satırı düzelt** düğmesine basarsan "
                     "satırı senin yerine düzeltir. Beğenmezsen `Ctrl+Z` ile geri al."),
        ("tablo", ["Sen yazarsın", "TYD der ki"], [
            ["puan = 5 ve sonra: yazdır puann","\"puann\" adında bir şey bulamadım. \"puan\" mu demek istedin? "
                                      "(1. satırda tanımladın)"],
            ["x = \"elma\" - 1", "yazı ile sayı arasında çıkarma yapamam."],
            ["yaş = girdi(\"Yaşın? \") ve sonra: eğer yaş > 10:", "girdi(...) her zaman yazı verir; şöyle yaz: "
                                                            "yaş = sayıya(girdi(\"Yaşın? \"))"],
            ["eğer puan == 5:", "Eşitlik için tek = yeter: a = b."],
            ["eğer doğru", "Bu satırın sonunda : eksik; bloktan önce : gelir."],
            ["dugme \"Tamam\"", "\"dugme\" diye bir ekran öğesi ya da olayı yok. \"düğme\" mu demek "
                                "istedin?"],
            ["yazdır Merhaba Dünya!", "Yazılar çift tırnak içinde olur: \"Merhaba Dünya!\"."],
            ["tekrarla 5 kez:", "Bu satır şöyle yazılır: 5 kez tekrarla:"],
            ["oyunda: ad = girdi(\"Adın?\")", "Oyunda girdi() çalışmaz; oyun klavyeyi tuş tuş okur."],
        ], [1.6, 3.8]),
        ("paragraf", "Pencerede `girdi()` yazarsan yerine yazı kutusu kullanmanı söyler. `kullan \"hesap.tyd\"` "
                     "ile aldığın kitaplıktaki yanlışları ve kitaplıkta olmayan adları da hemen gösterir."),
        ("paragraf", "Programın neden öyle yaptığını merak edersen **Hata Ayıkla**'ya (uğur böceği) bas: satır "
                     "satır ilerler, değerleri görürsün. Pencerede de çalışır: kesme noktasını düğmenin içine "
                     "koy, düğmeye basınca orada durur. Oyunda ise Canlı Önizleme'ye bak."),
        ("kutu", "ipucu", "Klavyende Türkçe harf yoksa `eger`, `yazdir` yazabilirsin; TYD anlar ve yalnızca "
                          "\"eger yerine eğer yazılır; ikisi de çalışır\" diye küçük bir bilgi verir."),
        ("kodi", "Hata yapmak öğrenmenin parçası. TYD kızmaz, ben de kızmam. Söylediğini oku, düzelt, devam!"),
    ]),
    # ------------------------------------------------------------------ 9aa
    ("Sessiz yanlışlar", "Program çalışır ama istediğini yapmaz", [
        ("paragraf", "Bazı yanlışlarda program çökmez; yalnızca **bir şey olmaz**. En çok bunlar şaşırtır: \"Hata yok, "
                     "neden çalışmıyor?\" TYD bunları da yazarken yakalar ve satırın altını **turuncu** çizer. Program yine "
                     "çalışır, ama önce bir oku!"),
        ("tablo", ["Sen yazarsın", "TYD der ki"], [
            ["puan + 1", "Hiçbir şeyi değiştirmez. Şöyle yaz: puan = puan + 1"],
            ["bakye = bakiye - 30", "\"bakiye\" mu demek istedin?"],
            ["yazdır \"Alan: en * boy\"", "Tırnağın içi hesaplanmaz. Hesabı dışarı çıkar."],
            ["oyunda: komut her_karee(sn):", "Oyun bunu çağırmaz; adı \"her_kare\" olmalı."],
            ["i < 5 iken: ama i hiç değişmiyor", "Bu döngü hiç bitmez. Sonuna ekle: i = i + 1"],
            ["türün komutunda: can = 0", "Kedinin kendi canı değişsin istiyorsan: bu.can = 0"],
            ["kilo = girdi(\"Kilon? \") ve sonra: kilo + 1", "40 ile 1 yan yana gelir, 401 olur! Şöyle yaz: kilo = "
                                                        "sayıya(girdi(\"Kilon? \"))"],
        ], [2.3, 3.1]),
        ("baslik", "Ancak çalışırken belli olanlar"),
        ("tablo", ["Sen yazarsın", "TYD der ki"], [
            ["liste(1, 2).öğe(5)", "Listede 5. öğe yok, listede 2 öğe var."],
            ["yazdır 10 / x  (x = 0)", "Sıfıra bölünemez."],
            ["liste(3, \"a\").sırala()", "Liste sıralanamıyor: sayı ile yazı karşılaştırılamaz."],
        ], [2.3, 3.1]),
        ("kutu", "ipucu", "Turuncu çizgi \"yanlış\" demek değil, \"emin misin?\" demektir. Bilerek öyle yazdıysan olduğu gibi "
                          "bırakabilirsin."),
        ("kutu", "gorev", "`puan = 0` yaz, altına yalnızca `puan + 10`, onun altına da `yazdır puan`. Kaç yazdı? "
                          "TYD'nin önerisini uygula, bir daha çalıştır."),
        ("kodi", "Ben de ilk oyunumda bir harfi fazla yazmıştım; top hiç kıpırdamamıştı. Artık önce turuncu çizgilere bakıyorum!"),
    ]),
    # ------------------------------------------------------------------ 9a
    ("Akıllı Düzelt TYD'de", "Hepsini birden düzelten sihirli değnek", [
        ("paragraf", "Programda birkaç yanlış varsa tek tek uğraşma: araç çubuğundaki sihirli değneğe, yani **Düzelt** "
                     "düğmesine bas. Akıllı Düzelt programın tamamına bakar, her düzeltmeyi **deneyerek** yapar ve sonunda "
                     "neyi neden değiştirdiğini anlatan bir rapor verir. Beğenirsen **Uygula** dersin."),
        ("tablo", ["Sen yazmışsın", "Düzelt şöyle yapar"], [
            ["Eger puan => 3", "eğer puan >= 3:"],
            ["yaş = girdi(\"Yaşın? \") ve sonra: eğer yaş > 10:", "yaş = sayıya(girdi(\"Yaşın? \"))"],
            ["puann = 0 ama her yerde puan", "puan = 0"],
            ["print(len(l)) ya da for i in range(3):", "yazdır uzunluk(l), aralık(0, 2) içindeki her i için:"],
            ["l[0]", "l.öğe(1)"],
            ["pencere \"Sayaç", "pencere \"Sayaç\":"],
            ["değeri hiç değişmeyen bir iken döngüsü", "sonuna i = i + 1 ekler"],
        ], [2.6, 2.8]),
        ("baslik", "Emin değilse dokunmaz"),
        ("paragraf", "`yazdır (2 + 3 * 4` satırında parantez nerede kapanacaktı? `(2 + 3) * 4` 20 eder, "
                     "`(2 + 3 * 4)` ise 14. Bunu senden başka kimse bilemez. Böyle yerlerde kodunu değiştirmez; "
                     "ne yapacağını örnekle anlatır."),
        ("paragraf", "Düzelttikten sonra programı bir köşede kısaca çalıştırır da: sıfıra bölme ya da bitmeyen döngü "
                     "varsa satırını söyler. Program dosya yazıyor ya da internete bağlanıyorsa çalıştırmadan önce "
                     "sana sorar. Pencereli programları ve oyunları yalnızca inceler, açmaz."),
        ("kutu", "gorev", "Bir programını boz: iki noktayı sil, bir adı yanlış yaz, tırnağın birini unut. "
                          "Sonra **Düzelt**'e bas ve raporu oku. Hepsini buldu mu?"),
        ("kodi", "Ben düzeltirim ama raporu okumadan geçme! Yanlışını anlayan, onu bir daha yapmaz."),
    ]),
    # ------------------------------------------------------------------ 9b
    ("Öğrenme kipi", "TürKod sana görev versin", [
        ("resim", "tyd_ogrenme.png", "Öğrenme paneli: ilk görev bitti, sıradaki görev bekliyor", 205),
        ("paragraf", "Sol şeritteki **kep** düğmesine (ya da **Öğren → Öğrenme Kipi**) bas: **Öğrenme** "
                     "paneli açılır. İçinde küçük görevler var: önce merhaba demek, sonra kararlar, döngüler, "
                     "listeler, kendi komutların, pencereler, **Oyunlar** birimi (topu yakala, kedi ile fare, rekor!); en "
                     "sonda da Python'a ilk adımların. "
                     "Her görev bu bölümdeki bir sayfaya bağlıdır."),
        ("maddeler", [
            "**Başla** ya da bir göreve bas: görevin dosyası editörde açılır, panel ne yapacağını anlatır.",
            "Kodunu yaz ve **Denetle**'ye bas. TürKod programını çalıştırıp dener: çıktısına bakar, "
            "penceredeki düğmelere basar, oyunda tuşları kullanır. Doğruysa \"Harika, görev tamam!\" der ve görevin yanına yeşil bir işaret koyar.",
            "Yanlışsa neyin eksik olduğunu söyler: \"Çıktıda ... yerine ... olmalı\", \"Kodda `*` işlemi "
            "kullanılmalı\" gibi. Tek bir harf farklıysa hangisi olduğunu da gösterir. Programını başka değerlerle de dener; hile yapamazsın!",
            "Takılırsan **İpucu**'na bas. İpuçları birer birer açılır; hepsi bitince çözüm görünür.",
            "**Kodi'ye sor** beni çağırır: cevabı söylemem ama sana yol gösteririm. **Kitapta oku** bu "
            "kitabın ilgili sayfasını açar.",
        ]),
        ("kutu", "bilgi", "İlerlemen kaydedilir: TürKod'u kapatıp açsan da kaldığın yerden **Devam et**. "
                          "Panelin sağ üstündeki menüden ilerlemeyi sıfırlayıp baştan başlayabilirsin."),
    ]),
    # ------------------------------------------------------------------ 10
    ("İlk pencere", "Düğmeli, renkli bir program", [
        ("kod", "sayac.tyd", [
            "puan = 0",
            "",
            "pencere \"Sayaç\" ile genişlik 360, yükseklik 300:",
            "    yazı \"Puan: \" + puan ile boyut 28, kalın",
            "    düğme \"Artır\":",
            "        tıklanınca:",
            "            puan = puan + 1",
            "    eğer puan >= 5:",
            "        yazı \"Harika!\" ile renk sarı",
        ]),
        ("resim", "tyd_sayac.png", "Artır'a 5 kez basıldı: puan 5 oldu, \"Harika!\" belirdi", 200),
        ("paragraf", "`pencere` bloğunun içine ekranda görünecekleri **yukarıdan aşağı** yazarsın. "
                     "`tıklanınca:` bloğu düğmeye basılınca çalışır. İşin sihirli yanı: **puan değişince "
                     "ekran kendiliğinden güncellenir.** \"Puan: 5\" yazısını ve \"Harika!\"yı sen "
                     "yenilemedin; TYD yeniledi."),
        ("kutu", "gorev", "Bir de \"Sıfırla\" düğmesi ekle; basınca puan 0 olsun."),
    ]),
    # ------------------------------------------------------------------ 11
    ("Ekran öğeleri ve ayarlar", "Pencerenin yapı taşları", [
        ("tablo", ["Öğe", "Ne gösterir?", "Olayı"], [
            ["yazı \"...\"", "Bir yazı", "tıklanınca"],
            ["düğme \"...\"", "Basılabilen düğme", "tıklanınca"],
            ["giriş ad", "Yazı kutusu; yazılan ad değerine gider", "değişince, gönderilince"],
            ["onay kabul", "İşaret kutusu (doğru / yanlış)", "değişince"],
            ["resim \"kedi.png\"", "Bir resim (dosya ya da internet adresi)", "tıklanınca"],
            ["satır:", "İçindekileri yan yana dizer", ""],
            ["sütun:", "İçindekileri alt alta dizer", ""],
            ["kutu:", "Çerçeveli, buzlu cam bir kutu", "tıklanınca"],
        ], [1.4, 2.8, 1.5]),
        ("paragraf", "Her öğenin görünüşünü `ile` sözcüğünden sonra, virgülle ayırarak ayarlarsın: "
                     "`yazı \"Merhaba\" ile boyut 24, kalın, renk mavi`. Sık kullanılan ayarlar:"),
        ("maddeler", [
            "**boyut 20**, **kalın**, **italik**, **renk mor**: yazının görünüşü",
            "**arka sarı**, **köşe 16**, **iç_boşluk 12**: düğmenin ve kutunun görünüşü",
            "**genişlik 200**, **yükseklik 80**, **genişle**: boyut; **hizala orta**, **boşluk 12**: diziliş",
            "**ipucu \"Adın?\"**, **gizli** (şifre gibi), **etiket \"Ad\"**: yazı kutusu için",
            "**kaydır**: içindekiler sığmayınca kaydırılır; **etkin puan > 0**: koşul yanlışken basılamaz",
        ]),
        ("paragraf", "Renkler: kırmızı, turuncu, sarı, yeşil, turkuaz, mavi, lacivert, mor, pembe, kahverengi, "
                     "gri, siyah, beyaz ya da `\"#FF8800\"` gibi bir renk kodu. Adıyla seçtiğin renk zeminde "
                     "okunmuyorsa TYD onun okunan bir tonunu kullanır."),
        ("kutu", "bilgi", "`giriş ad` ile yazı kutusu **ad** değerine bağlanır: sen yazdıkça ad değişir, ad "
                          "değişince kutu da değişir. Bunun için programın başında `ad = \"\"` yazmalısın. "
                          "Başına `yaş = 0` yazarsan kutu sayı alır: `yaş + 1` hemen çalışır."),
    ]),
    # ------------------------------------------------------------------ 11b
    ("Daha çok ekran öğesi", "Listeler, tablolar, menüler ve sorular", [
        ("tablo", ["Öğe", "Ne yapar?", "Olayı"], [
            ["seçim şehir", "Dokununca açılan liste; seçtiğin şey şehir değerine yazılır", "değişince"],
            ["kaydırıcı ses", "Parmağınla çekerek sayı seçersin", "değişince"],
            ["ilerleme 40", "0'dan 100'e dolan çubuk", ""],
            ["tablo kişiler", "Listeni satır satır, düzenli gösterir", "tıklanınca"],
            ["sekmeler: / sekme \"...\":", "Aynı pencerede birkaç sayfa", "değişince"],
            ["menü \"...\": / seçenek \"...\":", "Pencerenin en üstündeki menü", "tıklanınca"],
            ["ileti açık:", "Değer doğru olunca öne çıkan kutu", ""],
            ["tarih_seç gün", "Takvimden gün seçtirir", "değişince"],
        ], [1.6, 2.9, 1.0]),
        ("kod", "ayarlar.tyd", [
            "şehir = \"\"",
            "ses = 50",
            "pencere \"Ayarlar\" ile genişlik 380, yükseklik 340:",
            "    seçim şehir ile seçenekler liste(\"Ankara\", \"İzmir\", \"Van\"), etiket \"Şehrin\"",
            "    kaydırıcı ses ile en_az 0, en_çok 100, adım 5, etiket \"Ses\"",
            "    ilerleme ses ile etiket \"Ses seviyesi\"",
        ]),
        ("paragraf", "Kaydırıcıyı çek, altındaki çubuk da onunla birlikte dolsun! İkisi de aynı `ses` değerine "
                     "bakıyor. Kaydırıcının sınırlarını sen koyarsın: **en_az**, **en_çok** ve kaçar kaçar "
                     "gideceğini söyleyen **adım**."),
        ("kutu", "bilgi", "`tablo`, `menü`, `seçim` gibi sözcükleri değer adı olarak da kullanabilirsin. TYD bunları "
                          "yalnızca pencerede, satırın başında görünce öğe sayar."),
        ("kutu", "gorev", "`sekmeler:` yaz, içine `sekme \"Oyun\":` ve `sekme \"Ayarlar\":` koy. Yukarıdaki öğeleri "
                          "Ayarlar sekmesine taşı."),
    ]),
    # ------------------------------------------------------------------ 11c
    ("Proje: Sınıf listem", "Tablo, menü ve \"Emin misin?\" kutusu", [
        ("kod", "sinif.tyd", [
            "öğrenciler = liste(liste(\"Ece\", 90), liste(\"Ali\", 85))",
            "sıra = 0",
            "ad = \"\"",
            "soru = yanlış",
            "pencere \"Sınıf Listem\" ile genişlik 440, yükseklik 480:",
            "    menü \"Liste\":",
            "        seçenek \"Hepsini sil\" ile kısayol \"Ctrl+D\":",
            "            tıklanınca:",
            "                soru = doğru",
            "    tablo öğrenciler ile başlıklar liste(\"Ad\", \"Puan\"), seçilen sıra",
            "    giriş ad ile ipucu \"Yeni öğrenci\"",
            "    düğme \"Ekle\":",
            "        tıklanınca:",
            "            öğrenciler.ekle(liste(ad, 50))",
            "            ad = \"\"",
            "    ileti soru ile başlık \"Emin misin?\":",
            "        yazı \"Bütün liste silinsin mi?\"",
            "        düğme \"Evet, sil\":",
            "            tıklanınca:",
            "                öğrenciler = liste()",
            "                soru = yanlış",
        ]),
        ("paragraf", "**Tablo** listenin her satırını bir sıraya koyar. Bir satıra dokununca `sıra` onun kaçıncı "
                     "olduğunu söyler: ilk satır 1, hiçbiri seçili değilse 0."),
        ("paragraf", "**ileti** kutusu `soru` doğru olunca açılır. Kapatınca `soru` kendiliğinden yanlış olur, "
                     "böylece bir dahaki sefere yine açılabilir."),
        ("maddeler", [
            "**kısayol \"Ctrl+D\"** ile menüye gitmeden klavyeden de çalışır (Mac'te Cmd). Menüde **Tab** ve ok "
            "tuşlarıyla da gezilir.",
            "Bir sekmeyi `görünür` ile gizlersen sekmelerin sırası da kayar; `seçilen` yalnızca görünen "
            "sekmeleri sayar.",
        ]),
        ("kutu", "dikkat", "Programını web sayfası yapacaksan `Ctrl+N`, `Ctrl+T` ve `Ctrl+W` kullanma: onlar "
                           "tarayıcının kendi kısayolları."),
        ("kutu", "gorev", "\"Seçileni sil\" düğmesi ekle: `eğer sıra > 0:` ise `öğrenciler.çıkar(öğrenciler.öğe(sıra))` "
                          "yaz, sonra `sıra = 0` yap."),
    ]),
    # ------------------------------------------------------------------ 12
    ("Tema ve stil", "Bir kez seç, her yere uygulansın", [
        ("kod", "tema.tyd", [
            "tema canlı ile vurgu lacivert, köşe 12",
            "",
            "stil başlık:",
            "    boyut 30",
            "    kalın",
            "    renk sarı",
            "",
            "pencere \"Merhaba\" ile genişlik 360, yükseklik 300:",
            "    yazı \"Hoş geldin!\" ile stil başlık",
            "    yazı \"Bugün ne yapalım?\" ile stil başlık, boyut 18",
        ]),
        ("paragraf", "**Tema** bütün pencerenin havasını belirler. İki hazır tema var: **canlı** (renk geçişli "
                     "arka plan, buzlu cam kutular, yuvarlak düğmeler) ve **rahat** (rahat okunur: büyük yazı, "
                     "güçlü renkler, büyük düğmeler). `vurgu` temanın ana rengini değiştirir."),
        ("paragraf", "**Stil** ise ayarlara verdiğin bir addır. `başlık` stilini bir kez yazdın, iki yazıda "
                     "kullandın. Öğenin kendi ayarı stili ezer: ikinci yazı 18 boyutunda çıkar."),
        ("resim", "tyd_tema.png", "Solda tema.tyd (canlı, lacivert vurgu); sağda sayaç programı \"tema rahat\" ile",
         160),
        ("kutu", "ipucu", "`tema canlı ile rahat` yazarsan canlı temayı korursun ama yazılar büyür, düğmeler "
                          "genişler. Büyükannen ve büyükbaban için program yaparken çok işe yarar!"),
    ]),
    # ------------------------------------------------------------------ 13
    ("Proje: Alışveriş listem", "Öğrendiklerinin hepsi bir arada", [
        ("kod", "alisveris.tyd", [
            "tema canlı ile vurgu turkuaz",
            "yeni = \"\"",
            "alınacaklar = liste(\"süt\", \"ekmek\")",
            "",
            "pencere \"Alışveriş Listem\" ile genişlik 420, yükseklik 470:",
            "    yazı \"Alışveriş Listem\" ile boyut 26, kalın",
            "    satır:",
            "        giriş yeni ile ipucu \"Ne alalım?\"",
            "        düğme \"Ekle\":",
            "            tıklanınca:",
            "                eğer yeni <> \"\":",
            "                    alınacaklar.ekle(yeni)",
            "                    yeni = \"\"",
            "    kutu ile genişlik 340:",
            "        alınacaklar içindeki her şey için:",
            "            düğme şey:",
            "                tıklanınca:",
            "                    alınacaklar.çıkar(şey)",
            "        eğer uzunluk(alınacaklar) = 0:",
            "            yazı \"Hepsi alındı!\"",
            "    yazı uzunluk(alınacaklar) + \" şey kaldı\" ile italik",
        ]),
        ("maddeler", [
            "**giriş yeni** yazı kutusunu `yeni` değerine bağlar; Ekle'ye basınca yazılan listeye eklenir "
            "ve kutu boşalır.",
            "**içindeki her şey için** listedeki her şey için bir düğme yapar. Düğmeye basınca o şey "
            "listeden çıkar.",
            "Alttaki yazı kaç şey kaldığını hep doğru gösterir; liste değişince kendiliğinden güncellenir.",
        ]),
    ]),
    # ------------------------------------------------------------------ 14
    ("Alışveriş listem çalışıyor", "Haydi dene!", [
        ("resim", "tyd_alisveris.png", "\"elma\" yazılıp Ekle'ye basıldı, sonra \"süt\" düğmesine basılıp silindi",
         300),
        ("paragraf", "Program açılınca listede süt ve ekmek vardı. Yazı kutusuna **elma** yazıp **Ekle**'ye "
                     "bastık: elma listeye girdi, kutu boşaldı. Sonra **süt** düğmesine bastık: süt alındı, "
                     "listeden çıktı. Alttaki yazı her seferinde kaç şey kaldığını söyledi."),
        ("kutu", "gorev", "Programa bir \"Hepsini sil\" düğmesi ekle. İpucu: `tıklanınca:` bloğunda "
                          "`alınacaklar = liste()` yazman yeter."),
        ("kutu", "gorev", "Listede 5'ten fazla şey varsa en altta kırmızı bir \"Liste çok uzun!\" yazısı "
                          "göster."),
        ("kodi", "Bu programı bir kâğıda yazıp buzdolabına asmak yerine bilgisayarda tutuyorsun. Süper!"),
    ]),
    # ------------------------------------------------------------------ 15
    ("Canlı önizleme", "Yazdığını anında gör", [
        ("resim", "tyd_onizleme.png", "Solda kod, sağda Canlı Önizleme: önizlemede Artır'a 5 kez basıldı", 220),
        ("paragraf", "Bir TYD dosyası açınca editörün sağında **Canlı Önizleme** durur; `pencere` yazdığın anda "
                     "pencere orada belirir. "
                     "Kodu kaydetmene ya da çalıştırmana gerek yok: sen yazdıkça pencere hemen değişir. "
                     "Önizleme gerçek bir penceredir; düğmelerine basabilir, kutularına yazabilirsin."),
        ("maddeler", [
            "**Değerler korunur.** Önizlemede puanı 5 yaptıysan, sonra yazının rengini değiştirsen bile "
            "puan 5'te kalır.",
            "**Baştan başlat** düğmesi (yuvarlak ok) programı en baştan çalıştırır.",
            "Kodda hata varsa üstte kırmızı bir şerit hatayı söyler; önizleme son doğru hâlini göstermeye "
            "devam eder.",
            "`yazdır` ile yazılanlar önizlemenin altında görünür.",
            "**Uzun hesap pencereyi dondurmaz.** Program bir saniyeden çok düşünürse altta \"Program hesap "
            "yapıyor…\" yazar. Beklemek istemezsen yanındaki **Durdur**'a bas.",
            "**Oyunlar da burada canlanır!** Kodu değiştirince oyun yeni hâliyle baştan başlar. Oynamak için "
            "oyuna tıkla; yukarıdaki düğmelerle duraklat ya da sesini aç.",
            "Yapay zekâ ya da hazır kitaplık kullanan programlar (dosya silebilir, internete çıkabilir) "
            "yazarken kendiliğinden çalışmaz: **Önizlemede çalıştır** düğmesine basarsın. `matematik` "
            "ise hemen çalışır.",
            "Araç çubuğundaki **Önizleme** düğmesi (ya da **Görünüm → TYD Canlı Önizleme**) önizlemeyi açar "
            "ya da kapatır; kenarından çekip genişletebilirsin.",
        ]),
        ("kutu", "ipucu", "Bir renk ya da boyut deniyorsan önizlemeyi açık tut: `boyut 28`'i `boyut 40` yap ve "
                          "farkı hemen gör. Programı gerçekten çalıştırmak için yine **Çalıştır** (F5) var."),
    ]),
    # ------------------------------------------------------------------ 16
    ("Kendi öğen ve hareket", "Bir kez tasarla, her yerde kullan", [
        ("kod", "kartlar.tyd", [
            "tema canlı ile vurgu mavi",
            "öğe Kart(başlık, renk = \"turuncu\"):",
            "    kutu ile köşe 18, canlandır, genişlik 340:",
            "        yazı başlık ile boyut 22, kalın, renk renk",
            "        içerik",
            "",
            "sayı = 0",
            "açık = doğru",
            "pencere \"Kartlar\" ile genişlik 420, yükseklik 520:",
            "    Kart(\"Sayaç\"):",
            "        yazı \"Değer: \" + sayı ile boyut 30, canlandır 400",
            "        düğme \"Artır\":",
            "            tıklanınca:",
            "                sayı = sayı + 1",
            "    Kart(\"Göster / gizle\", renk: \"sarı\"):",
            "        düğme \"Değiştir\":",
            "            tıklanınca:",
            "                açık = değil açık",
            "        yazı \"Merhaba!\" ile canlandır, görünür açık",
        ]),
        ("resim", "tyd_kartlar.png", "İki Kart, tek tanım: Artır'a bir kez, Değiştir'e bir kez basıldı", 140),
        ("paragraf", "`öğe Kart(...)` kendi ekran parçanı tanımlar; sonra pencerede `Kart(\"Sayaç\")` diye "
                     "istediğin kadar kullanırsın. Kartın içine yazdıkların, tanımdaki **içerik** satırının "
                     "yerine konur. `renk: \"sarı\"` gibi adıyla verilen bilgi varsayılanı değiştirir."),
        ("paragraf", "**canlandır** yazdığın öğe değişince zıplamaz, yumuşakça kayar: sayı süzülerek değişir, "
                     "\"Merhaba!\" yavaşça kaybolur, kutu küçülür. `canlandır 400` hareketin kaç milisaniye "
                     "süreceğini söyler. `saydamlık 0.5` öğeyi soluklaştırır, `ölçek 1.3` büyütür."),
        ("kutu", "gorev", "Üçüncü bir Kart ekle: başlığı \"Puanım\" olsun, rengi yeşil olsun."),
    ]),
    # ------------------------------------------------------------------ 16b
    ("Pencerede zamanlayıcı", "Saat gibi tık tık: her saniye bir şey olsun", [
        ("kod", "geri_sayim.tyd", [
            "kalan = 10",
            "çalışıyor = yanlış",
            "pencere \"Geri Sayım\" ile genişlik 320, yükseklik 260:",
            "    yazı kalan ile boyut 48, kalın",
            "    düğme \"Başlat\":",
            "        tıklanınca:",
            "            kalan = 10",
            "            çalışıyor = doğru",
            "    eğer çalışıyor:",
            "        her 1 saniyede:",
            "            kalan = kalan - 1",
            "            eğer kalan = 0:",
            "                çalışıyor = yanlış",
            "    3 saniye sonra:",
            "        yazdır \"Hazır mısın?\"",
        ]),
        ("paragraf", "Pencerenin içine `her 1 saniyede:` yazarsan altındaki satırlar her saniye kendiliğinden "
                     "çalışır, tıpkı saatin tik takları gibi. Süre kesirli de olabilir: `her 0.5 saniyede:` "
                     "(en az 0.05). `3 saniye sonra:` ise altındakileri yalnızca **bir kez**, pencere açıldıktan "
                     "3 saniye sonra çalıştırır."),
        ("paragraf", "Zamanlayıcıyı durdurmak istersen onu bir `eğer` bloğunun içine koy. Yukarıda **Başlat**'a "
                     "basınca `çalışıyor` doğru olur ve sayı her saniye bir azalır; 0 olunca `çalışıyor` yanlış "
                     "olur ve zamanlayıcı durur. Ekran da her seferinde kendiliğinden güncellenir."),
        ("kutu", "ipucu", "Zamanlayıcı canlı önizlemede de çalışır: Başlat'a bas ve sayının azalışını izle!"),
        ("kutu", "gorev", "Bir saat yap: `kullan tarih` yaz, `saat = tarih.şimdi().saat_yazısı()` ile başla, "
                          "pencerede `yazı saat` göster ve `her 1 saniyede:` içinde saati yenile."),
    ]),
    # ------------------------------------------------------------------ 17
    ("Hazır kitaplıklar", "Dosya, tarih, internet ve veritabanı", [
        ("kod", "anilar.tyd", [
            "kullan dosya",
            "kullan tarih",
            "",
            "doğum = tarih.oluştur(2016, 4, 23)",
            "yazdır doğum.uzun()",
            "yazdır \"100. günüm: \" + doğum.ekle(gün: 100)",
            "",
            "dosya.ekle(\"anılar.txt\", \"Bugün TYD öğrendim\")",
            "yazdır dosya.satırlar(\"anılar.txt\")",
        ]),
        ("terminal", [
            "23 Nisan 2016 Cumartesi",
            "100. günüm: 01.08.2016",
            "liste(\"Bugün TYD öğrendim\")",
        ]),
        ("paragraf", "`kullan` ile TYD'nin hazır alet çantalarını açarsın. Hepsi TürKod'la gelir, ayrıca "
                     "kurman gerekmez:"),
        ("maddeler", [
            "**dosya**: `oku`, `yaz`, `ekle` (sona satır ekler), `satırlar`, `var_mı`, `sil`, "
            "`içindekiler`, `klasör_yap`; `kaydet` ve `yükle` bir listeyi, sözlüğü ya da kendi türünden bir "
            "nesneyi olduğu gibi saklayıp geri getirir (nesne, alanları noktayla okunan bir kayıt olur).",
            "**tarih**: `bugün()`, `şimdi()`, `oluştur(yıl, ay, gün)`, `oku(\"03.12.2026\")`, `bekle(saniye)`. "
            "Bir tarihin `yıl`, `ay`, `gün`, `gün_adı`'na bakabilir; `ekle(gün: 7)` ve `gün_farkı(...)` "
            "ile gün sayabilirsin.",
            "**internet**: `al(adres)` sayfanın yazısını, `veri_al(adres)` hazır veriyi getirir; gelen "
            "veri bir kayıttır, noktayla okunur: `hava.sıcaklık`. `indir` ve `gönder` de var.",
            "**veritabanı**: `aç(\"oyun.db\")` ile açılır. SQL bilmeden `kaydet(\"rekor\", 120)` ve "
            "`al(\"rekor\", 0)`; SQL bilenler için `çalıştır` ve `sorgula`.",
        ]),
        ("kutu", "gorev", "Bir puanı `dosya.kaydet(\"rekor\", puan)` ile sakla; program her açılışta "
                          "rekoru `dosya.yükle` ile okuyup yazsın, yeni puan daha büyükse rekoru güncellesin."),
        ("kutu", "bilgi", "**Büyükler için:** `dosya`, `tarih`, `veritabanı` ve `internet` pencereli "
                          "programlarda ve EXE'de Python olmadan da çalışır; `internet` web sayfasında da "
                          "(site izin veriyorsa). Yapay zekâ Python'la çalışır."),
    ]),
    # ------------------------------------------------------------------ 17b
    ("Matematik kitaplığı", "Karekök, açı, uzaklık: hesap ustası ol", [
        ("kod", "matematik.tyd", [
            "kullan matematik",
            "yazdır matematik.karekök(16), matematik.üs(2, 10)",
            "yazdır yuvarla(matematik.pi, 2), matematik.sin(30), matematik.cos(0)",
            "yazdır matematik.aşağı_yuvarla(3.7), matematik.yukarı_yuvarla(3.2)",
            "yazdır matematik.uzaklık(0, 0, 3, 4)",
            "yazdır matematik.açı(0, 0, 10, 0), matematik.açı(0, 0, 0, 10)",
        ]),
        ("terminal", ["4 1024", "3.14 0.5 1", "3 4", "5", "0 90"]),
        ("tablo", ["Komut", "Ne yapar?"], [
            ["karekök(x), üs(x, n)", "Karekök; x'in n'inci kuvveti"],
            ["pi", "Pi sayısı (3.14159...): çağrılmaz, değerdir"],
            ["sin(a), cos(a), tan(a)", "Açı DERECE ile: sin(90) → 1"],
            ["aşağı_yuvarla(x), yukarı_yuvarla(x)", "3.7 → 3; 3.2 → 4"],
            ["rastgele_ondalık()", "0 ile 1 arasında rastgele bir sayı"],
            ["uzaklık(x1, y1, x2, y2)", "İki nokta arasındaki uzaklık"],
            ["açı(x1, y1, x2, y2)", "Birinciden ikinciye bakışın açısı"],
        ], [2.3, 3.1]),
        ("paragraf", "Açılar ekranın yönüyle ölçülür: **sağ 0**, **aşağı 90** derecedir, çünkü ekranda y "
                     "aşağı doğru büyür. Oyunda bir nesneyi ötekine doğru yürütmek için açıyı bul, sonra "
                     "`x`'e `cos`, `y`'ye `sin` ekle. `uzaklık` da \"Kedi fareye yetişti mi?\" sorusunu "
                     "cevaplar."),
        ("kutu", "bilgi", "`matematik` her yerde çalışır: penceresiz programda, pencerede, canlı önizlemede, "
                          "EXE'de, web sayfasında ve oyunda."),
        ("kutu", "gorev", "`komut hipotenüs(a, b):` yaz; `matematik.karekök(a * a + b * b)` versin. "
                          "`yazdır hipotenüs(3, 4)` 5 yazmalı."),
    ]),
    # ------------------------------------------------------------------ 18
    ("Yapay zekâ", "Öğrenen ve konuşan programlar", [
        ("kod", "bilmece.tyd", [
            "kullan yapay_zekâ olarak yz",
            "yazdır yz.sohbet(\"Bana kısa bir bilmece sor.\", sistem: \"Çocuklarla konuşuyorsun.\")",
            "cevap = girdi(\"Cevabın: \")",
            "yazdır yz.sohbet(\"Cevabım: \" + cevap + \". Doğru mu?\")",
        ]),
        ("paragraf", "`yz.sohbet` bir dil modeline sorar ve cevabını yazı olarak verir; önceki soruları "
                     "hatırlar (`yz.sohbeti_sıfırla()` unutturur). `sistem:` modele nasıl davranacağını söyler. "
                     "TürKod'da çalışırken Ayarlar'da seçtiğin yapay zekâ kullanılır."),
        ("maddeler", [
            "**Öğrenen modeller:** `yz.örnek_veri(\"çiçekler\")` hazır bir tablo verir; "
            "`yz.sınıflandırıcı()` öğrenir (`öğren`), `tahmin_et` ile tahmin eder, `başarı` ile kendini sınar.",
            "**Kendi verin:** `yz.veri_oku(\"notlar.csv\")` ile tabloyu okursun; `tahminci` sayı, "
            "`kümeleyici` benzer şeylerin grubunu bulur.",
            "**Bir kez kur:** öğrenen modeller için terminale `pip yükle makine_öğrenme_araçları` yaz; `yz.sohbet` için "
            "gerekmez.",
            "**Pencerede:** yapay zekâ pencereli programlarda da çalışır; çiçeğin ölçülerini yazınca türünü "
            "söyleyen bir pencere birkaç satırdır.",
        ]),
        ("kutu", "bilgi", "**Büyükler için:** EXE'ye dönüştürülen programda `yz.sohbet`, TürKod olmadığı için "
                          "bilgisayarda açık bir Ollama'yı kullanır; ikisi de yoksa Türkçe bir ileti verir. "
                          "API anahtarları programa hiç verilmez."),
    ]),
    ("Oyun yap", "kullan oyun ile ekranda koşan, zıplayan şeyler", [
        ("kod", "yakala.tyd", [
            "kullan oyun",
            "oyun.ekran(\"Topu Yakala\", genişlik: 600, yükseklik: 400, arka: \"lacivert\")",
            "sepet = oyun.kare(300, 370, genişlik: 100, yükseklik: 20, renk: \"turuncu\")",
            "top = oyun.daire(300, 0, yarıçap: 15, renk: \"sarı\")",
            "puan = 0",
            "tablo = oyun.yazı(\"Puan: 0\", 16, 12, boyut: 26)",
            "komut her_kare(süre):",
            "    top.y = top.y + 200 * süre",
            "    eğer oyun.tuş(\"sol\"):",
            "        sepet.x = sepet.x - 400 * süre",
            "    eğer oyun.tuş(\"sağ\"):",
            "        sepet.x = sepet.x + 400 * süre",
            "    eğer top.çarpıştı_mı(sepet):",
            "        puan = puan + 1",
            "        tablo.metin = \"Puan: \" + puan",
            "        oyun.ses(\"para\")",
            "        top.git(rastgele(20, 580), 0)",
        ]),
        ("resim", "tyd_oyun_yakala.png", "Topu Yakala, Canlı Önizleme'de: sen yazdıkça oyun burada canlanır", 100),
        ("paragraf", "`her_kare` komutu saniyede 60 kez kendiliğinden çalışır; `süre` iki kare arasında "
                     "geçen zamandır. `200 * süre` \"saniyede 200 adım\" demektir. `oyun.tuş(\"sol\")` tuşa "
                     "basılı mı diye bakar, `çarpıştı_mı` iki nesne değiyor mu diye."),
        ("maddeler", [
            "**Fizik:** `fizik: \"dinamik\"` düşer ve seker, `\"sabit\"` zemin olur, `\"karakter\"` "
            "zıplayan kahramandır (`yerde_mi()`, `hız_y = -600`).",
            "**Ses:** `oyun.ses(\"zıplama\")` gibi hazır sesler ya da kendi `.wav` / `.ogg` dosyan; "
            "`oyun.müzik(...)` döngüde çalar.",
        ]),
        ("kutu", "bilgi", "Oyunlar Godot oyun motorunda çalışır. Bir kez kurman yeter: Canlı Önizleme'deki "
                          "**Oyun motorunu kur** düğmesine bas (ya da TürKod Kabuğu'na `godot kur` yaz). Oyunu EXE'ye dönüştürmek için `godot şablon` da kurulabilir; "
                          "`oyun.ekran(..., simge: \"kedi.png\")` yazarsan oyunun da EXE'nin de simgesi olur."),
    ]),
    # ------------------------------------------------------------------ 18a2
    ("Fareyle ve parmakla oyna", "Tıkla, dokun, patlat!", [
        ("kod", "balon.tyd", [
            "kullan oyun",
            "oyun.ekran(\"Balon Patlat\", genişlik: 600, yükseklik: 400, arka: \"lacivert\")",
            "puan = 0",
            "tablo = oyun.yazı(\"Puan: 0\", 16, 12, boyut: 26)",
            "balon = oyun.daire(300, 420, yarıçap: 30, renk: \"kırmızı\")",
            "komut her_kare(süre):",
            "    balon.y = balon.y - 120 * süre",
            "    eğer balon.y < -40:",
            "        balon.git(rastgele(40, 560), 430)",
            "komut nesneye_basılınca(nesne):",
            "    eğer nesne = balon:",
            "        puan = puan + 1",
            "        tablo.metin = \"Puan: {puan}\"",
            "        oyun.ses(\"para\")",
            "        balon.git(rastgele(40, 560), 430)",
        ]),
        ("paragraf", "`nesneye_basılınca` bir şeye basınca kendiliğinden çalışır ve neye bastığını söyler. Telefonda "
                     "**parmağın**, bilgisayarda **fare** aynı işi görür; ayrıca bir şey yazman gerekmez!"),
        ("tablo", ["Yaz", "Ne yapar?"], [
            ["oyun.fare_x, oyun.fare_y", "Farenin ya da parmağın yeri"],
            ["oyun.basılı()", "Şu anda basılı mı?"],
            ["komut ekrana_basılınca(x, y):", "Ekranın herhangi bir yerine basınca çalışır"],
            ["komut nesneye_basılınca(nesne):", "Bir nesneye basınca çalışır"],
            ["oyun.ekran_tuşu(\"sol\", 60, 340)", "Ekrana parmakla basılan bir tuş koyar"],
        ], [2.2, 2.9]),
        ("kutu", "ipucu", "Telefonda klavye yok ya, işte `oyun.ekran_tuşu` onun için! Ekrana koyduğun \"sol\" tuşu, "
                          "`oyun.tuş(\"sol\")` ile gerçek ok tuşu gibi çalışır."),
        ("kutu", "gorev", "Balonu fareden kaçır: `eğer oyun.fare_x > balon.x:` ise balonu biraz sola, değilse sağa "
                          "kaydır. Yakalayabilecek misin?"),
    ]),
    # ------------------------------------------------------------------ 18a3
    ("Oyununu arkadaşlarına gönder", "Tarayıcıda açılan bir web sayfası", [
        ("paragraf", "Oyununu bir **web sayfasına** çevirebilirsin; arkadaşın hiçbir şey kurmadan, tarayıcısında, hatta "
                     "telefonunda oynar. Oyun dosyan açıkken **Çalıştır → Web Sayfası Yap (TYD)** de. Ya da TürKod "
                     "Kabuğu'nda şöyle yaz:"),
        ("terminal", [
            "> turkod godot web",
            "> turkod web balon.tyd --ac",
        ]),
        ("maddeler", [
            "`turkod godot web` oyunun web parçasını kurar. Bir kez yapman yeter.",
            "`--ac` sayfayı hemen tarayıcında açar.",
            "Sayfa açılınca **Oyna** düğmesine bas; tarayıcılar sen basmadan ses çalmaz.",
            "Rekorların o tarayıcıda saklanır; sayfayı kapatıp açsan da durur.",
        ]),
        ("kutu", "dikkat", "Klasördeki `index.html` dosyasına çift tıklamak yetmez. Denemek için `turkod web "
                           "balon_web --ac` yaz. Paylaşmak için klasörün **tamamını** bir web sitesine yükle; bunu bir "
                           "büyüğünle birlikte yap."),
        ("baslik", "Oyununu test et"),
        ("paragraf", "**Testlerle güvende ol** sayfasındaki `test` blokları oyun dosyasında da çalışır. Hesap yapan "
                     "komutların testleri oyun hiç açılmadan denenir; oyundaki nesnelere bakan testler atlanır ve bu yanlış "
                     "sayılmaz."),
        ("kutu", "bilgi", "**Büyükler için:** Sayfa yaklaşık 36 MB'tır, ilk açılış yavaş bağlantıda sürebilir. Kendi Godot "
                          "betiğini de kullanabilirsin: köprü dosyasına `godot \"benim.gd\"` yaz."),
        ("kodi", "Yüzlerce balon aynı anda uçsun mu? Çekinme, dene; ekranı doldursan da oyunun akıcı kalır!"),
    ]),
    # ------------------------------------------------------------------ 18b
    ("Oyunda rekor", "Oyun kapansa da rekorun unutulmasın", [
        ("kod", "rekor.tyd", [
            "kullan oyun",
            "kullan dosya",
            "oyun.ekran(\"Topu Yakala\", genişlik: 600, yükseklik: 400)",
            "puan = 0",
            "rekor = 0",
            "eğer dosya.var_mı(\"rekor\"):",
            "    rekor = dosya.yükle(\"rekor\")",
            "tablo = oyun.yazı(\"Rekor: {rekor}\", 10, 10, boyut: 24)",
            "top = oyun.daire(300, 0, yarıçap: 15, renk: \"sarı\")",
            "komut oyun_bitti():",
            "    eğer puan > rekor:",
            "        dosya.kaydet(\"rekor\", puan)",
            "        tablo.metin = \"Yeni rekor: {puan}!\"",
            "komut her_kare(süre):",
            "    top.y = top.y + 200 * süre",
            "    eğer top.y > 400:",
            "        top.git(rastgele(20, 580), 0)",
            "        oyun_bitti()",
        ]),
        ("paragraf", "Oyun kapanınca değerler unutulur. Ama `kullan dosya` ile rekoru bir dosyaya yazarsan "
                     "oyunu yarın açtığında bile rekor seni bekler! Oyun başlarken `dosya.var_mı` ile bakarız: "
                     "rekor dosyası varsa `dosya.yükle` ile okuruz. Top kaçınca `oyun_bitti` çalışır; puan "
                     "rekordan büyükse `dosya.kaydet` yeni rekoru yazar. Sepeti ve puan saymayı Topu Yakala'dan "
                     "ekleyince oyun tamam!"),
        ("maddeler", [
            "Oyunda `dosya` (`kaydet`, `yükle`, `var_mı`, `sil`, `oku`, `yaz`, `ekle`, `satırlar`, "
            "`içindekiler`), `tarih` ve `matematik` çalışır.",
            "Oyunun dosyaları oyunun kendi kayıt klasöründe durur; adı tırnak içinde, klasörsüz yazılır. "
            "Klasör oyunun ve dosyanın adıyla bulunur: önce programını kaydet; dosyanın adını değiştirirsen rekor "
            "baştan başlar.",
            "`veritabanı`, `internet` ve `tarih.bekle` oyunda yoktur; TYD bunu yazarken söyler.",
        ]),
        ("kutu", "gorev", "Öğrenme panelindeki **Oyunlar** birimini bitir: son görevde bu rekoru kendin "
                          "kaydedeceksin!"),
    ]),
    # ------------------------------------------------------------------ 19
    ("Kamera, harita ve sahneler", "Ekrana sığmayan büyük oyunlar", [
        ("kod", "kosu.tyd", [
            "kullan oyun",
            "oyun.karo(\"o\", renk: \"sarı\", fizik: \"yok\")",
            "oyun.harita(liste(",
            "    \"..........#####..........\",",
            "    \"......o.o.o.......o.o.o..\",",
            "    \"#########################\"), boyut: 50)",
            "oyuncu = oyun.resim(\"koşucu1.png\", 100, 250, fizik: \"karakter\")",
            "oyuncu.animasyon_ekle(\"koş\", liste(\"koşucu1.png\", \"koşucu2.png\"), hız: 8)",
            "oyuncu.oynat(\"koş\")",
            "oyun.kamera(oyuncu)",
            "tablo = oyun.yazı(\"Puan: 0\", 16, 12, ekrana_sabit: doğru)",
        ]),
        ("resim", "tyd_oyun_kamera.png", "Kamera koşucuyu izliyor, puan yazısı ekranda sabit duruyor", 120),
        ("maddeler", [
            "**Harita:** bölümü yazıyla çizersin. `#` hazır zemindir, `.` boş yerdir; başka harfleri "
            "`oyun.karo(...)` ile tanımlarsın. `oyun.karolar(\"o\")` bütün paraları liste olarak verir.",
            "**Kamera:** `oyun.kamera(oyuncu)` kahramanı izler; harita ekrandan büyükse dünya da büyür. "
            "`ekrana_sabit: doğru` olan yazılar kamerayla kaymaz.",
            "**Animasyon:** resimleri sırayla göstererek yürütür; `oyuncu.ters = doğru` resmi sola çevirir.",
            "**Sahneler:** `oyun.sahne(\"bölüm2\")` ekranı karartıp temizler ve `bölüm2` adlı komutunu "
            "çalıştırır. Menü, bölümler ve \"Kaybettin\" ekranı böyle yapılır; `oyun.sahne_adı()` hangi "
            "sahnede olduğunu söyler.",
        ]),
        ("kutu", "gorev", "Haritaya kırmızı dikenler ekle (`oyun.karo(\"d\", renk: \"kırmızı\", fizik: "
                          "\"yok\")`). Koşucu dikene değince `oyun.sahne(\"kaybettin\")` ile \"Kaybettin!\" "
                          "yazan bir sahneye geç."),
    ]),
    # ------------------------------------------------------------------ 20
    ("3D oyun", "kullan oyun3b ile derinliği olan dünyalar", [
        ("kod", "sahne.tyd", [
            "kullan oyun3b olarak oyun",
            "oyun.ekran(\"3D Sahne\", genişlik: 640, yükseklik: 400)",
            "oyun.zemin(renk: \"yeşil\")",
            "k = oyun.küp(-1.5, 0.5, 0, renk: \"turuncu\")",
            "t = oyun.küre(1.5, 0.7, 0, yarıçap: 0.7, renk: \"mavi\")",
            "oyun.küp(0, 0.4, -2, boyut: 0.8, renk: \"mor\")",
            "oyun.kamera(0, 3, 6)",
            "oyun.yazı(\"3D Sahne\", 16, 12, boyut: 24)",
            "komut her_kare(süre):",
            "    k.döndür(0, 60 * süre, 0)",
        ]),
        ("resim", "tyd_oyun_3b.png", "Dönen turuncu küp, mavi küre; gökyüzü, ışık ve gölgeler kendiliğinden",
         120),
        ("paragraf", "3D'de her yerin üç sayısı vardır: **x** sağa, **y** yukarı, **z** sana doğru. "
                     "`oyun.kamera(x, y, z)` kameranın nerede durduğunu söyler; `oyun.kamera_izle(k)` "
                     "kamerayı küpün arkasına koyar. `döndür`, `hareket_et`, `git` ve `çarpıştı_mı` "
                     "2D'dekiler gibi çalışır; tuşlar, yazılar ve sesler de aynıdır."),
        ("kutu", "gorev", "Ok tuşlarıyla küpü yürüt: `eğer oyun.tuş(\"sağ\"):` olunca `k.x = k.x + 3 * süre`. "
                          "Küreye değince `oyun.ses(\"para\")` çalsın."),
    ]),
    ("Köprü: başka dillerin kitaplıkları", "İngilizce kitaplıkları Türkçe konuştur", [
        ("paragraf", "Dünyada milyonlarca hazır kitaplık var, ama çoğu İngilizce konuşur. TYD'nin **köprüsü** "
                     "onlara Türkçe adlar verir. Python'un matematik kitaplığına bak: `sqrt` yerine `karekök` "
                     "yazıyorsun!"),
        ("kod", "kopru.tyd", [
            "kullan python \"math\" olarak m",
            "yazdır m.karekök(81), m.faktöriyel(5)",
            "yazdır yuvarla(m.pi_sayısı, 2)",
        ]),
        ("terminal", ["9 120", "3.14"]),
        ("paragraf", "Köprü bir sözleşme gibidir: hangi komutun kaç girdi aldığını, girdilerin türünü ve ne "
                     "döndürdüğünü bilir. Bu yüzden TürKod, program **daha çalışmadan** \"`karekök` bir sayı "
                     "bekliyor\" diye seni uyarabilir. TürKod'la `math`, `random`, `statistics` ve `colorsys` "
                     "köprüleri gelir."),
        ("baslik", "Kendi köprünü yap"),
        ("kod", "renkler.tydk", [
            "köprü renk_dönüşümleri",
            "python colorsys",
            "komut kym_den_tdp_ye(k: sayı, y: sayı, m: sayı) -> liste = rgb_to_hsv",
        ]),
        ("paragraf", "`.tydk` dosyasında her satır bir Türkçe adı kitaplıktaki adına bağlar. Elle yazmana da "
                     "gerek yok: terminale `turkod köprü python colorsys` yazarsan TürKod köprüyü kendisi "
                     "çıkarır (JavaScript için `turkod köprü dts dosya.d.ts`, C için `turkod köprü c başlık.h`, "
                     "Java için `turkod köprü java hesap.jar`, C# için `turkod köprü dotnet Hesap.dll`; Rust, Go, "
                     "Zig ve Swift için `turkod köprü rust klasör` gibi). Sonra "
                     "`kullan \"renkler.tydk\"` ile kullanırsın."),
        ("kodi", "Köprü, İngilizce bilen bir tercüman arkadaş gibi. Sen Türkçe söylüyorsun, o kitaplığa anlatıyor!"),
    ]),
    ("Kitaplığını dünyayla paylaş", "Bir kez yaz, her yerde kullan", [
        ("paragraf", "Güzel komutlar yazdın mı? Onları bir **kitaplık** dosyasına koy, başka programların da "
                     "kullansın. Kitaplığa komutlar, değerler, hatta kendi öğelerin ve stillerin girer "
                     "(`hesap.Kart(...)` diye kullanılır). Komutun üstündeki `--` notu onun açıklaması olur."),
        ("kod", "hesap.tyd", [
            "-- İki sayının ortalaması",
            "komut ortalama(a: sayı, b: sayı):",
            "    ver (a + b) / 2",
        ]),
        ("paragraf", "`kullan \"hesap.tyd\"` yazan program bu komutu her yerde aynı şekilde kullanır: "
                     "çalıştırınca, canlı önizlemede, EXE'de, web sayfasında, hatta oyununda!"),
        ("baslik", "Başka dillerdeki programcılara hediye"),
        ("terminal", [
            "> turkod dışa_aktar hesap.tyd --dil python",
            "[DIŞA AKTAR] C:\\Kodlarım\\hesap_python",
            "  Kurmak için: pip install ./hesap_python",
        ]),
        ("paragraf", "`--dil javascript` bir npm paketi, `--dil dart` bir Dart paketi yapar. Türkçe harf "
                     "yazamayanlar için adların bir de harfsiz hâli olur: `sayıları_topla` ile birlikte "
                     "`sayilari_topla` da çalışır. Kitaplıktaki türler de pakete girer: `Nokta(3, 4)`. Paketini herkese açmaya hazır mısın? `--lisans MIT "
                     "--paketle` ekle: TürKod paketi yayına hazırlar, yayımlama düğmesine bir büyüğünle "
                     "birlikte sen basarsın."),
        ("kutu", "bilgi", "**Büyükler için:** Köprüye hedef başına karşılık yazılabilir: `python`, "
                          "`javascript` (npm paketi: web'de tarayıcıda, çalıştırırken ve EXE'de Node.js ile), "
                          "`dart` (Dart paketi), `godot` (oyun), `c` (C, C++, Rust, Go, Zig, Swift kitaplıkları; "
                          "kitaplığın `.wasm` hâli yanındaysa web'de de), `java` (JPype ile; EXE'nin yanına küçük "
                          "bir Java konur), `dotnet` (C#, pythonnet ile) ve `tyd \"yedek.tyd\"`. C köprüsünde "
                          "`tür` bir yapı (struct) olur; `tamsayı_dizisi` gibi diziler ve `geri_çağrı` ile TYD "
                          "komutları da geçer. Java ve .NET'e TYD komutu doğrudan verilir; `List[String]` gibi "
                          "generic türler ve `Olay+=` ile olaylar yazılır. Köprüde `eşzamansız komut` diye yazılan "
                          "komutun sonucu her yerde kendiliğinden beklenir. Bir yerde karşılık yoksa TYD ile yazılmış "
                          "yedek çalışır; oyunda bu yedek gerekir."),
        ("kutu", "gorev", "Kendi `hesap.tyd` kitaplığını yaz, içine iki komut koy. Sonra başka bir dosyada "
                          "`kullan \"hesap.tyd\"` ile kullan ve canlı önizlemede dene."),
    ]),
    ("Paylaş ve birleştir", "EXE'ye Dönüştür ve TürKod ile birlikte", [
        ("baslik", "Programını arkadaşına ver"),
        ("paragraf", "**Çalıştır → EXE'ye Dönüştür** TYD programlarında da çalışır. TYD programın önce Dart "
                     "diline çevrilir, sonra gerçek, hızlı bir uygulamaya dönüştürülür. Pencereli program bir "
                     "klasör olur; arkadaşına klasörün tamamını ver. **Çalıştır → Web Sayfası Yap (TYD)** "
                     "ise programını bir web sayfası yapar: klasörü bir siteye yüklersin, herkes tarayıcıda açar."),
        ("baslik", "TürKod ile TYD el ele"),
        ("kod", "ana.tyd", [
            "kullan \"hesap.tyd\"",
            "kullan \"araç.trpy\" olarak a",
            "yazdır hesap.iki_katı(21), a.selam(\"Ece\")",
        ]),
        ("paragraf", "`kullan` başka bir dosyadaki komutları getirir. Bu dosya TYD de olabilir, TürKod da! "
                     "Tersi de olur: TürKod programına `içe_aktar hesap` yazarsan yanındaki `hesap.tyd` "
                     "dosyasının komutları gelir."),
        ("kutu", "bilgi", "**Büyükler için:** Pencereli TYD programları IDE'de TürKod'la gelen TYD "
                          "oynatıcısında çalışır (Flutter). EXE'ye dönüştürmek için bilgisayarda Flutter SDK "
                          "kurulu olmalıdır; yoksa program oynatıcıyla birlikte paylaşılabilir bir klasöre "
                          "konur. Penceresiz programlar tek dosyalık bir uygulama olur. `kullan` ile gelen TYD "
                          "dosyaları programın içine katılır. Yapay zekâ, Python kapısı ya "
                          "da TürKod dosyası kullanan programlar Python'la paketlenir; pencereliyse yanına oynatıcı "
                          "konur. Web sayfasına yalnızca Python gerektirmeyen programlar dönüştürülür. Web sayfası uzun bir "
                          "hesapta bekler; 5 saniye geçince beklemek mi, durdurmak mı istediğini sorar."),
        ("kodi", "TYD ile yaptığın ilk pencereyi bana da göster olur mu? Tebrikler, artık iki dil biliyorsun!"),
    ]),
    # ------------------------------------------------------------------ Python'a geçiş
    ("TYD'den Python'a", "Sıradaki dil: Python", [
        ("paragraf", "TYD'de artık bir ustasın! Sana bir sır vereyim: öğrendiğin her şeyin **Python**'da bir "
                     "karşılığı var. Python dünyanın en sevilen dillerinden biri; oyun yapanlar, bilim "
                     "insanları, yapay zekâ geliştirenler onu kullanır. Python'un sözcükleri İngilizcedir ama "
                     "düşünme biçimi TYD'yle aynıdır: yalnızca kelimeler değişir. TürKod Python dosyalarını "
                     "(`.py`) da açar ve çalıştırır."),
        ("tablo", ["TYD", "Python", "Ne yapar?"], [
            ["yazdır \"Selam\"", "print(\"Selam\")", "Ekrana yazar"],
            ["eğer / değilse eğer / değilse", "if / elif / else", "Karar verir"],
            ["notlar içindeki her n için:", "for n in notlar:", "Listeyi gezer"],
            ["3 kez tekrarla:", "for i in range(3):", "3 kez tekrarlar"],
            ["sayı < 10 iken:", "while sayi < 10:", "Doğru oldukça döner"],
            ["komut kare(x):  ver x * x", "def kare(x):  return x * x", "Kendi komutun"],
            ["doğru, yanlış, yok", "True, False, None", "Büyük harfle başlar!"],
            ["tür Kedi:  bu.ad", "class Kedi:  self.ad", "Kendi türün"],
            ["dene: / olmazsa:", "try: / except:", "Yanlışı yakalar"],
            ["-- not", "# not", "Not satırı"],
        ], [2.3, 2.1, 1.4]),
        ("baslik", "Python'da nasıl yazılır?"),
        ("paragraf", "Bu tabloyu TürKod senin kodunla da yapar! Bir TYD dosyası açıkken **Öğren** menüsünden, "
                     "araç çubuğundaki **Python** düğmesinden ya da Komut Paleti'nden (`Ctrl+Shift+P`) "
                     "**TYD: Python'da nasıl yazılır?**'ı seç. Solda senin kodun, sağda Python'u durur; bir "
                     "satırın üstüne gelince karşılığı iki tarafta da parlar."),
        ("kutu", "gorev", "Daha önce yazdığın bir TYD programını aç ve Python hâline bak. Tablodaki "
                          "sözcüklerden üçünü Python tarafında bul. Sonra **Python dosyası olarak aç** de ve "
                          "Python'u da çalıştır: aynı çıktıyı mı verdi?"),
    ]),
    ("Aynı program, iki dil", "Not ortalaması önce TYD'de, sonra Python'da", [
        ("kod", "ortalama.tyd", [
            "notlar = liste(70, 95, 82, 60)",
            "toplam_puan = 0",
            "notlar içindeki her puan için:",
            "    toplam_puan = toplam_puan + puan",
            "ortalama = toplam_puan / uzunluk(notlar)",
            "yazdır \"Ortalama:\", ortalama",
            "eğer ortalama >= 70:",
            "    yazdır \"Aferin!\"",
        ]),
        ("terminal", ["Ortalama: 76.75", "Aferin!"]),
        ("kod", "ortalama.py", [
            "notlar = [70, 95, 82, 60]",
            "toplam_puan = 0",
            "for puan in notlar:",
            "    toplam_puan = toplam_puan + puan",
            "ortalama = toplam_puan / len(notlar)",
            "print(\"Ortalama:\", ortalama)",
            "if ortalama >= 70:",
            "    print(\"Aferin!\")",
        ]),
        ("paragraf", "İkisi de aynı şeyi yazar! `liste(...)` yerine `[...]`, `uzunluk` yerine `len` geldi."),
        ("kutu", "dikkat", "Python'da eşitlik **iki** eşittir ister: `if puan == 100:` (tek `=` yalnızca "
                           "değer koyar; eşit değil `!=` olur). Girintiye de çok dikkat eder: bloğun bütün "
                           "satırları aynı sayıda boşlukla başlamalı. `print` de hep parantez ister."),
        ("kutu", "gorev", "Öğrenme panelinde en sondaki **Python'a geçiş** birimini aç: altı görevde `print`, "
                          "`if`, `for`, `def` yazacak, sonunda yarım bir programı kendin tamamlayacaksın."),
        ("kutu", "bilgi", "**Büyükler için:** JavaScript'e de aynı yolla geçilir: `yazdır` → `console.log(...)`, "
                          "`eğer` → `if (...) { }`, `komut` → `function`; bloklar girintiyle değil süslü "
                          "parantezle yazılır."),
    ]),
]


# ---------------------------------------------------------------------- doğrulama
def dogrula():
    """Kod örneklerini TYD ile çalıştırıp kitaptaki çıktılarla karşılaştırır."""
    import contextlib
    import io
    import os
    import sys
    kok = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sys.path.insert(0, kok)
    from turkod_ide.tyd import calisma  # noqa: F401  (yardımcıları kaydeder)
    from turkod_ide.tyd.cozumleyici import cozumle
    from turkod_ide.tyd.denetci import denetle
    from turkod_ide.tyd.uretici import pythona

    import importlib.util
    import tempfile
    from unittest import mock
    for modul, dosya in (("_tyd_standart", "standart.py"), ("_tyd_yapay_zeka", "yapay_zeka.py")):
        spec = importlib.util.spec_from_file_location(
            modul, os.path.join(kok, "turkod_ide", "tyd", "kitaplik", dosya))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        sys.modules[modul] = m
    eski_dizin = os.getcwd()

    sorunlar = []
    for baslik, _, bloklar in SAYFALAR:
        for i, blok in enumerate(bloklar):
            if blok[0] != "kod" or not blok[1].endswith(".tyd"):
                continue
            kaynak = "\n".join(blok[2]) + "\n"
            agac, t = cozumle(kaynak)
            bilgi, t2 = denetle(agac)
            hatalar = [str(x) for x in t + t2 if x.onem == "hata"]
            if hatalar and not blok[1].startswith("hatali"):
                sorunlar.append(f"{baslik} / {blok[1]}: {hatalar}")
                continue
            sonraki = bloklar[i + 1] if i + 1 < len(bloklar) else None
            if sonraki and sonraki[0] == "terminal":
                cikti = io.StringIO()
                os.chdir(tempfile.mkdtemp())

                def girdi(soru, satirlar=sonraki[1], cikti=cikti):     # cevap kitaptaki çıktıdan: "Adın ne? Ece"
                    satir = next(s for s in satirlar if s.startswith(soru))
                    cikti.write(satir + "\n")
                    return satir[len(soru):]
                try:
                    with contextlib.redirect_stdout(cikti), mock.patch("builtins.input", girdi):
                        exec(compile(pythona(agac, bilgi), blok[1], "exec"), {"__name__": "__tyd__"})
                finally:
                    os.chdir(eski_dizin)
                if cikti.getvalue().splitlines() != list(sonraki[1]):
                    sorunlar.append(f"{baslik} / {blok[1]}: çıktı farklı:\n{cikti.getvalue()}")
    return sorunlar


if __name__ == "__main__":
    s = dogrula()
    print("\n".join(s) if s else "Bütün TYD örnekleri doğru.")
    raise SystemExit(1 if s else 0)
