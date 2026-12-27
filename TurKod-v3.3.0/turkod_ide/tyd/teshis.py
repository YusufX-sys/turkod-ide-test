"""TYD teşhisleri: hata/uyarı/bilgi kayıtları, Türkçe iletiler ve öneriler.

İletilerin tonu: birinci tekil, sıcak ve saygılı; suçlayan ya da teknik
kelime yok. Her kodun açıklaması IDE'de gösterilebilir.
"""
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

from . import turkce

ILETILER = {
    # 00xx — sözcük
    "TYD0001": "Bu karakteri tanıyamadım: \"{karakter}\".",
    "TYD0003": "Girinti için sekme yerine boşluk kullan (4 boşluk).",
    "TYD0004": "Bu satır üstündeki satırlarla aynı hizada değil; başındaki boşlukları düzelt (4, 8, 12 ...).",
    "TYD0005": "Bu yazının tırnağı kapanmamış; yazının bittiği yere \" koy.",
    "TYD0006": "Yazıları çift tırnakla yaz: \"{icerik}\".",
    "TYD0007": "Ondalık sayılarda nokta kullan: {oneri}.",
    # 01xx — sözdizimi
    "TYD0100": "Burayı anlayamadım: {beklenen} bekliyordum, \"{bulunan}\" geldi.",
    "TYD0101": "Eşitlik için tek = yeter: a = b.",
    "TYD0102": "\"Eşit değil\" için <> yaz: a <> b.",
    "TYD0103": "Köşeli ve süslü parantez yok; liste için liste(...) yaz.",
    "TYD0104": "Bu parantez kapanmamış; bir ) eksik.",
    "TYD0105": "Karşılaştırmaları zincirleyemezsin; ikiye bölüp ve ile birleştir: 1 < x ve x < 5.",
    "TYD0106": "ve ile veya birlikte kullanılınca hangisinin önce yapılacağını parantezle belirt.",
    "TYD0107": "Bu satırın sonunda : eksik; bloktan önce : gelir.",
    "TYD0108": "Bu satırın altına, 4 boşluk içeriden en az bir satır yaz.",
    "TYD0109": "Bu satır gereğinden fazla içeride; başındaki fazladan boşlukları sil.",
    "TYD0111": "Değer yalnızca bir ada verilebilir: puan = 5.",
    "TYD0112": "Burası çok derin iç içe; kodu daha küçük parçalara (komutlara) böl.",
    "TYD0114": "Yazının içindeki {{ kapanmamış; değeri {{ad}} gibi yaz, süslü parantezin kendisi için {{{{ yaz.",
    "TYD0115": "Yazının içindeki {{}} boş; içine bir değer yaz: {{ad}}.",
    "TYD0116": "Sözlükte her öğe anahtar: değer biçiminde yazılır: sözlük(\"Ece\": 90).",
    "TYD0117": "Türün içinde yalnızca değerler ve komutlar olur. Her değer ayrı satıra, yanında ne olduğuyla "
               "yazılır: can: sayı = 3 ya da ad: yazı",
    "TYD0118": "\"dene\" bloğundan sonra \"olmazsa:\" gelmeli.",
    "TYD0119": "\"olmazsa\" yalnızca bir \"dene\" bloğundan sonra gelir.",
    "TYD0120": "Tür tanımı programın en üstünde yazılır; komutun ya da bloğun içinde olmaz.",
    "TYD0121": "\"{tur}\" türünde \"{ad}\" adında hem alan hem komut var; birinin adını değiştir.",
    "TYD0122": "\"{ad}\" alanı iki kez yazıldı.",
    "TYD0124": "Sözlüğün anahtarı yazı ya da sayı olmalı; burada {tur} var.",
    "TYD0125": "\"{ad}\" bir sabit; değeri değiştirilemez. Değişmesi gerekiyorsa başındaki \"sabit\"i sil.",
    "TYD0126": "sabit programın en üstünde yazılır; komutun ya da bloğun içinde olmaz.",
    "TYD0127": "{yontem} bir komut ister: liste.{yontem}(komutun_adı). Burada {tur} var.",
    "TYD0128": "\"{ad}\" komutu tek girdi almalı; {yontem} onu her öğe için bir kez çağırır.",
    "TYD0129": "\"{ad}\" {satir}. satırda tanımlanıyor; program onu buraya gelince henüz tanımıyor. Tanımı kullanıldığı yerin üstüne taşı.",
    "TYD0130": "test bloğu programın en üstünde yazılır; komutun ya da bloğun içinde olmaz.",
    "TYD0131": "\"{ad}\" kitaplığın kendine ait (adı _ ile başlıyor); dışarıdan kullanılamaz.",
    "TYD0132": "Bu liste yalnızca {beklenen} tutar; buraya {verilen} eklenemez.",
    "TYD0133": "Bu sözlüğün {ne} {beklenen} olmalı; burada {verilen} var.",
    "TYD0134": "\"test\" bloğuna bir ad ver: test \"toplama doğru mu\":",
    "TYD0138": "Burada köşeli değil, normal parantez kullanılır: ( ).",
    "TYD0139": "Burada \"{bulunan}\" olmasını beklemiyordum. Karşılaştırmak için =, <, >, <=, >= kullan: puan >= 90.",
    # 0140-0159: deneyerek onarılan satırlar (onarim.py); hepsi "şöyle yaz" önerisiyle gelir
    "TYD0140": "\"{yazilan}\" küçük harfle yazılır: {dogru}.",
    "TYD0141": "\"{yazilan}\" yanlış yazılmış; doğrusu: {dogru}.",
    "TYD0142": "\"{sol}\" ile \"{sag}\" arasına boşluk koy.",
    "TYD0143": "Bu yazının başında \" eksik; yazılar \" ile başlar, \" ile biter.",
    "TYD0144": "Bu tırnak başka bir tırnak; klavyedeki düz çift tırnağı (\") kullan.",
    "TYD0145": "Burada ; değil : (iki nokta) olmalı.",
    "TYD0146": "\"{yazilan}\" yerine {dogru} yazılır.",
    "TYD0147": "Çarpma işareti yıldızdır: *",
    "TYD0148": "Buradan önce virgül eksik; yan yana yazılanların arasına virgül konur.",
    "TYD0149": "yazdır parantez istemez; parantezleri sil.",
    "TYD0150": "Bu satır şöyle yazılır: {dogru}",
    "TYD0151": "\"{yazilan}\" burada gerekmez; onu sil, : (iki nokta) kalsın.",
    "TYD0152": "TYD'de \"{yazilan}\" yerine \"{dogru}\" yazılır.",
    "TYD0153": "Yazılar çift tırnak içinde olur: \"{icerik}\".",
    "TYD0154": "Burada fazladan bir ) var.",
    "TYD0155": "Bu satır {ust}. satırın ({satir}) içinde olmalı: başında {n} boşluk olsun.",
    "TYD0156": "Köşeli parantez yok; \"{ad}\" içindekileri al, öğe ve koy ile kullan. Listede sıra 1'den başlar.",
    "TYD0157": "Satırın sonunda {yazilan} gerekmez.",
    "TYD0158": "Bu satır gerekmez; rastgele sayı için hazır komut var: rastgele(1, 6).",
    "TYD0159": "Bu satırın başında fazladan boşluk var; satır en baştan başlamalı.",
    "TYD0113": "Adlı girdilerden sonra adsız girdi gelemez; adsızları başa yaz.",
    # 02xx — adlar
    "TYD0201": "\"{ad}\" adında bir şey bulamadım.",
    "TYD0160": "Pencerede yazı göstermek için yazdır değil, yazı kullanılır.",
    "TYD0161": "Burada bir ( eksik: {dogru}",
    "TYD0162": "Burada iki nokta değil, virgül kullanılır.",
    "TYD0163": "Adların içinde boşluk olmaz; araya _ konur: {dogru}",
    "TYD0164": "Süslü parantez çift tırnağın içinde olur: {ornek}",
    "TYD0219": "\"{ad}\" hazır bir komutun adı; değere başka bir ad ver, ör. {ad}_sonuç.",
    "TYD0165": "Burada \"{yazilan}\" yazmışsın ama programın geri kalanında \"{dogru}\" yazıyor. "
               "Her yerde aynı adı kullan: {dogru}.",
    "TYD0180": "Türün her değerinin yanına ne olduğu yazılır (sayı, yazı ...): {dogru}",
    "TYD0181": "TYD'de \"{yazilan}\" yazılmaz: {dogru}",
    "TYD0182": "Adların içinde {yazilan} olmaz: {dogru}",
    "TYD0166": "Ondalık sayılar virgülle değil noktayla yazılır: {dogru}.",
    "TYD0167": "Bölme işareti eğik çizgidir: /  Şöyle yaz: {dogru}",
    "TYD0168": "Ayarlardan önce ile yazılır: {dogru}",
    "TYD0169": "Kendine not yazarken satırın başına -- konur: {dogru}",
    "TYD0189": "\"{ad}\" TYD'nin kendi sözcüklerinden, bu yüzden türün içinde değer adı olamaz. "
               "Başka bir ad seç; örneğin {ad}_değer.",
    "TYD0202": "\"{ad}\" TYD'nin kendi sözcüklerinden; başka bir ad seç.",
    "TYD0203": "\"{ad}\" yalnızca bir komutun içinde kullanılabilir.",
    "TYD0204": "\"{ad}\" TYD'de ileride kullanılacak bir sözcük; şimdilik başka bir ad seç.",
    "TYD0205": "\"{ad}\" adında bir {ne} zaten var ({satir}. satırda); birine başka bir ad ver.",
    "TYD0206": "Bu dosyalar birbirini çember gibi kullanıyor: {cember}.",
    "TYD0207": "\"{dosya}\" dosyasını bulamadım.",
    "TYD0208": "\"{ad}\" yalnızca bir döngünün içinde kullanılabilir.",
    "TYD0209": "\"{ad}\" diye bir tür yok; sayı, yazı, mantık, liste, sözlük, herhangi ya da kendi türlerinden biri olabilir.",
    "TYD0210": "\"{ad}\" diye bir alan yok; şunlar var: {liste}. Bir dosya kullanmak için adını tırnakla yaz.",
    # 0211-0214: kullan "x.tyd" ile gelen kitaplık (yazarken denetlenir)
    "TYD0211": "\"{dosya}\" kitaplığında bir yanlış var; önce onu düzelt. {satir}. satırında: {ileti}",
    "TYD0212": "\"{dosya}\" kitaplığında pencere var ({satir}. satırında); kullan ile gelen kitaplıkta "
               "pencere olamaz. Pencereyi programın kendisine yaz; kitaplıkta öğe, stil ve tema olabilir.",
    "TYD0213": "\"{kitaplik}\" kitaplığında \"{ad}\" diye bir şey yok.",
    "TYD0216": "{yazilan} gerekmez; {neden}",
    "TYD0214": "\"{ad}\" bir kitaplık; tek başına kullanılamaz. İçindekileri adıyla kullan: {ad}.komutun_adı(...)",
    # 03xx — türler
    "TYD0301": "{sol} ile {sag} arasında {islem} yapamam.",
    "TYD0302": "Koşul doğru ya da yanlış olmalı; burada {tur} var.",
    "TYD0303": "\"{ad}\" {beklenen} girdi alıyor, burada {verilen} verildi.",
    "TYD0304": "Bu komut {beklenen} vermeli ama burada {verilen} veriyor.",
    "TYD0305": "\"{ad}\" çağrılabilen bir şey değil.",
    "TYD0306": "{tur} türünde \"{uye}\" diye bir şey yok.",
    "TYD0307": "Tekrar sayısı bir sayı olmalı; burada {tur} var.",
    "TYD0308": "\"{islev}\" için \"{ad}\" diye bir girdi yok; şunlar olabilir: {liste}.",
    "TYD0309": "\"{ad}\" girdisi iki kez verildi.",
    "TYD0315": "Bir tarihin \"{ad}\" değeri değiştirilemez; yenisi için ekle(...) ya da "
               "tarih.oluştur(...) kullan.",
    "TYD0316": "\"{alan}.{ad}\" değiştirilemez; hazır kitaplığın değerleri yalnızca okunur.",
    "TYD0314": "\"{ad}\" özelliği {beklenen} ister; burada {verilen} var.",
    "TYD0313": "\"{ad}\" bir yöntem; değer verilemez, çağrılır: {ad}(...).",
    "TYD0312": "\"{islev}\" için \"{ad}\" girdisi verilmedi.",
    "TYD0311": "\"{deger}\" diye bir seçenek yok; şunlardan biri olabilir: {liste}.",
    "TYD0321": "\"{ad}\" {beklenen} ister; burada {verilen} var.",
    "TYD0322": "Hiçbir sayı sıfıra bölünmez; program buraya gelince durur. {islem} işaretinin sağındaki sayıyı değiştir.",
    "TYD0972": "Tırnağın içindeki {ad} yalnızca bir yazıdır, değerin kendisi görünmez. Değeri göstermek için {ad} "
               "tırnağın dışında olsun: {dogru}",
    # 0341-0342: çalışınca duracağı listenin yazılışından belli
    "TYD0341": "Burada hem sayı hem yazı var. {ad} hepsini birbiriyle karşılaştırır, sayıyla yazı karşılaştırılamaz; hepsi "
               "sayı ya da hepsi yazı olsun.",
    "TYD0342": "\"{liste}\" listesi burada boş: {ad} ile alınacak bir öğe yok, program durur. Önce listeye bir şey koy: "
               "{liste}.ekle(...)",
    # 04xx — hesaplanan değerler
    "TYD0401": "\"{ad}\" hesaplanan bir değer; kendiliğinden hesaplanır, elle değiştirilemez.",
    "TYD0402": "Hesaplanan değerin içinde {ad} kullanılamaz; yalnızca hesap yapılabilir.",
    "TYD0403": "Hesaplanan değerler birbirine çember gibi bağlı: {cember}.",
    "TYD0404": "hesapla yalnızca programın en dışında kullanılabilir.",
    # 05xx — ekran
    "TYD0501": "Pencerenin içinde yalnızca öğeler (yazı, düğme ...), eğer ve döngüler olur.",
    "TYD0502": "\"{ad}\" diye bir ekran öğesi ya da olayı yok.",
    "TYD0503": "{oge} için \"{ad}\" diye bir ayar yok.",
    "TYD0504": "\"{deger}\" diye bir {tur} yok; şunlardan biri olabilir: {liste}.",
    "TYD0505": "\"{ad}\" adında bir stil bulamadım.",
    "TYD0506": "{oge} için \"{olay}\" olayı yok; {liste} olabilir.",
    "TYD0507": "{oge} bir program değerine bağlanır; önce programın başında \"{ad} = {ornek}\" yaz.",
    "TYD0508": "Programda yalnızca bir pencere olabilir.",
    "TYD0509": "{ad} yalnızca programın en dışında yazılır.",
    "TYD0510": "\"{olay}:\" bir öğenin içine yazılır: düğme satırının sonuna : koy, bu satırı onun altına 4 boşluk içeriden yaz.",
    "TYD0511": "\"{ad}\" ayarı bir değer istiyor: {ad} {ornek}.",
    "TYD0512": "\"{ad}\" diye bir tema yok; canlı ya da rahat olabilir.",
    "TYD0513": "{oge} içine başka öğe konamaz; öğeleri dizmek için satır, sütun ya da kutu kullan.",
    "TYD0514": "\"{ad}\" ayarı {beklenen} ister; burada {verilen} var.",
    "TYD0515": "{oge} için bir değer adı yaz; örneğin: {ornek}",
    "TYD0519": "içerik yalnızca bir öğe tanımının (öğe Ad(...):) içinde kullanılır.",
    "TYD0520": "\"{ad}\" bir komut; ekranda yalnızca öğeler kullanılır. Öğe yapmak için: öğe {ad}(...):",
    "TYD0521": "\"{ad}\" sahnesi için girdisiz bir komut gerekir: komut {ad}():",
    "TYD0526": "Bu öğede \"{ad}:\" zaten var ({satir}. satır); ikisinin içindekileri tek \"{ad}:\" altında topla.",
    "TYD0525": "Pencerede değer, düğmeye basılınca değişir: düğmenin içine \"tıklanınca:\" yaz, "
               "\"{satir}\" satırını onun altına 4 boşluk içeriden koy.",
    # 0522-0524: oyunda hazır kitaplıklar (dosya ve tarih oyunda da çalışır)
    "TYD0522": "Oyunda {ad} kitaplığı kullanılamaz; oyun kendi başına çalışır. Rekoru ya da "
               "oyunun kaydını saklamak için kullan dosya yaz: dosya.kaydet(\"rekor\", puan) ile "
               "sakla, dosya.yükle(\"rekor\") ile geri al.",
    "TYD0523": "Oyunda {ad} kullanılamaz: beklerken oyun donar. Geçen zamanı her_kare komutunda "
               "say, ör. komut her_kare(süre): içinde geçen = geçen + süre.",
    "TYD0524": "Oyunda klasör yapılamaz: oyunun dosyaları kendi kayıt klasöründe durur. Dosyaya "
               "yalnızca adını ver, ör. dosya.kaydet(\"rekor\", puan).",
    "TYD0518": "Oyun programında pencere, yapay zekâ, Python kapısı ve yalnızca Python'la çalışan köprüler kullanılamaz; oyun kendi başına çalışır.",
    "TYD0528": "Bu sayı oyunda tutulamayacak kadar büyük; oyunda tam sayılar en çok 9223372036854775807 olabilir.",
    "TYD0570": "\"{ad}\" hesaplanan bir değer; kendiliğinden hesaplanır, {oge} onu değiştiremez. Yazılanı tutmak için başka "
               "bir değere bağla: programın başına cevap = {ornek} yaz, burada {yaz} cevap kullan.",
    # 0530-0534: pencerede zamanlayıcı (her 1 saniyede: / 3 saniye sonra:)
    "TYD0530": "Zamanlayıcı en az 0.05 saniyede bir çalışabilir; daha kısa süre bilgisayarı çok "
               "yorar. Örneğin: her 0.1 saniyede:",
    "TYD0531": "Zamanlayıcı yalnızca bir pencerenin içinde çalışır; onu pencere bloğunun içine yaz.",
    "TYD0532": "Zamanlayıcıyı doğrudan pencerenin içine (ya da pencerenin eğer bloğuna) yaz; "
               "{nerede} içine yazılamaz.",
    "TYD0533": "Zamanlayıcının süresi saniye olarak bir sayı olmalı; burada {tur} var.",
    "TYD0534": "Zamanlayıcı şöyle yazılır: her 1 saniyede: (hep tekrarlar) ya da 3 saniye sonra: "
               "(bir kez çalışır).",
    # 0540-0541: girdi() pencerede ve oyunda çalışmaz (önceden söylenir)
    "TYD0540": "Pencereli programda girdi() çalışmaz; pencerede soru sormak için yazı kutusu kullan. "
               "Programın başına {ornek} = \"\" yaz, pencereye giriş {ornek} koy; yazılanı bir "
               "düğmenin tıklanınca: bloğunda {ornek} ile kullan.",
    "TYD0541": "Oyunda girdi() çalışmaz; oyun klavyeyi tuş tuş okur. Bir tuşa basılıyor mu diye "
               "her_kare komutunda bak, ör. eğer oyun.tuş(\"boşluk\"):",
    "TYD0542": "Oyunda {ne} kullanılamaz; tema, stil ve öğe pencereli programlar içindir. Oyunda "
               "görünenleri oyun.yazı(...), oyun.kare(...) gibi oyun komutlarıyla yap.",
    # 0560-0569: seçim, kaydırıcı, tablo, sekmeler, menü, ileti ...
    "TYD0560": "{oge} için {ad} gerekir. Şöyle yaz: {ornek}",
    "TYD0561": "{oge} yalnızca {kap} içinde olur. {cozum}",
    "TYD0562": "{kap} içine doğrudan yalnızca {ic} konur; öteki öğeleri {ic} satırının altına yaz.",
    "TYD0563": "\"{kisayol}\" bir kısayol değil. Kısayol şöyle yazılır: \"Ctrl+N\", \"Ctrl+Shift+S\" ya da \"F5\".",
    "TYD0564": "en_az, en_çok değerinden küçük olmalı; burada en_az {az}, en_çok {cok}.",
    "TYD0565": "\"{ad}\" ayarına bir program değerinin adı yazılır: {oge} o değeri kendisi değiştirir. Programın "
               "başına sıra = {ilk} yaz, burada da {ad} sıra de.",
    "TYD0566": "adım 0'dan büyük olmalı; kaydırıcı her seferinde bu kadar ilerler.",
    "TYD0567": "{oge} bir sayı tutar ama \"{ad}\" burada {tur}. Programın başında {ad} = {ilk} yaz.",
    "TYD0568": "{oge} {beklenen} ister; burada {verilen} var. Örneğin: {ornek}",
    "TYD0569": "{oge} yanına bir değer ister. Şöyle yaz: {ornek}",
    # 06xx — köprü (başka dillerin kitaplıkları)
    "TYD0601": "\"{dosya}\" köprü dosyasında {satir}. satırda: {mesaj}",
    "TYD0602": "\"{ad}\" girdisi {beklenen} ister; burada {verilen} var.",
    "TYD0603": "\"{ad}\" bir komut; değer verilemez, çağrılır: {ad}(...).",
    "TYD0604": "\"{kopru}\" köprüsünde \"{uye}\" diye bir şey yok.",
    # 0605-0607: eşzamansız köprü komutları (Python'da uyarı; web sayfası ve EXE'de hata)
    "TYD0605": "\"{ad}\" sonucunu beklemesi gereken bir komut; {yontem} onu web sayfasında ve EXE'de "
               "bekleyemez. Onun yerine her döngüsüyle öğeleri tek tek işle.",
    "TYD0606": "\"{ad}\" sonucunu beklemesi gereken bir komut; web sayfasında ve EXE'de yalnızca "
               "doğrudan çağrılabilir: {ad}(...).",
    "TYD0607": "\"{ad}\" sonucunu beklemesi gereken bir komut; {yer} içinde web sayfasında ve EXE'de "
               "beklenemez. Onu bir komutun içinde ya da programın en üstünde çağır.",
    # 09xx — bilgi
    "TYD0901": "\"{yazilan}\" yerine \"{dogru}\" yazılır; ikisi de çalışır.",
    "TYD0902": "\"{ad}\" TYD dışı bir modül; içindekileri denetleyemiyorum.",
    "TYD0903": "Python kapısı: \"{ad}\" modülü denetlenmez; adları ve girdileri program çalışınca anlaşılır.",
    "TYD0904": "\"{ad}\" yerine Türkçesi \"{tr}\" yazılabilir; ikisi de çalışır.",
    "TYD0905": "\"{ad}\" bu köprüde yok; denetlenmeden doğrudan {kitaplik} kitaplığına gider.",
    # 0906-0908: program çalışır ama büyük olasılıkla istenen bu değildir
    "TYD0906": "\"{ad}\" ile {satir}. satırdaki \"{diger}\" ayrı değerler: büyük ve küçük harf farklı sayılır.",
    "TYD0907": "\"{ad}\" yalnızca {satir}. satırdaki eğer doğruysa oluşur; değilse program burada durur. "
               "Ondan önce \"{ad}\" için bir başlangıç değeri yaz.",
    "TYD0909": "Burada virgül iki ayrı sayı yazdırır. Ondalık sayı istiyorsan nokta kullan: {dogru}.",
    "TYD0908": "\"{ad}\" cevap vermiyor, o yüzden burada \"yok\" çıkar; cevabı geri vermek için komutun içinde ver kullan.",
    "TYD0910": "Burada yazı ile sayı karşılaştırılıyor; ikisi hiç eşit olmaz (\"5\" bir yazıdır, 5 bir sayıdır).",
    "TYD0911": "Bu satır hiçbir şeyi değiştirmez, ekranda da bir şey göstermez.",
    "TYD0912": "\"{ad}\" bir komut; çalışması için parantez gerekir: {dogru}",
    "TYD0913": "\"{ad}\" {ne}, cevap vermez; burada \"yok\" çıkar.",
    "TYD0914": "3D oyunda \"çarpışınca\" kendiliğinden çalışmaz. Çarpışmaya her_kare komutunun içinde bak, "
               "ör. eğer oyuncu.çarpıştı_mı(duvar):",
    "TYD0915": "\"{ad}\" beklerken program başka iş yapamaz: basılan düğmeler sırada bekler, ekran yenilenmez. Beklemek için pencerenin "
               "içine zamanlayıcı koy: {sure} saniye sonra:",
    "TYD0916": "\"{ad}\" komutu {ne_zaman} yeniden çalışır ve her seferinde \"{deger}\" değerini değiştirir. {cozum}",
    "TYD0917": "\"{ad}\" burada işe yaramaz; {neden}",
    "TYD0317": "\"{ad}\" bir tür, yani kalıp; \"{uye}\" ondan yapılan nesnededir. Önce bir nesne yap, sonra onu "
               "kullan: {ornek} = {dogru} ve {ornek}.{uye}",
    "TYD0215": "\"{ad}\" adı girdilerde iki kez var; her girdinin adı başka olsun.",
    "TYD0318": "{tur} türünde bir değerin içinde gezilemez; içinde gezmek için liste ya da yazı gerekir.",
    "TYD0319": "Listede sıra 1'den başlar; {sira}. öğe yoktur.",
    "TYD0921": "Bu satır hiç çalışmaz: {satir}. satırdaki \"{ad}\" {ne}.",
    "TYD0922": "Bu döngü hiç bitmez: {neden}.",
    "TYD0923": "Buraya hiç sıra gelmez: {alt} doğruysa {satir}. satırdaki {ust} de doğrudur, program orada kalır.{care}",
    "TYD0924": "\"{ad}\" burada kendini durmadan çağırır; program bir süre sonra hata verip durur.",
    "TYD0925": "{yazilan} boştur, içinde hiç sayı yok; küçük sayı önce yazılır.",
    "TYD0926": "\"{ad}\" 0'dan başlıyor ama listede sıra 1'den başlar; {yontem} ilk turda hata verir.",
    "TYD0931": "Burada sayılar toplanmaz, yan yana yazılır: \"40\" ile 1 yan yana gelince 401 olur.",
    "TYD0932": "Bu döngüdeki iş {n} kez yapılır, uzun sürer. Bitene kadar basılan düğmeler sırada bekler, "
               "ekran yenilenmez.",
    "TYD0933": "{yazilan} boştur, içinde hiç sayı yok; - işareti burada çıkarma yapar.",
    "TYD0920": "\"{ad}\" bir tür, yani kalıp; ondan yeni bir nesne yapmak için parantez gerekir: {dogru}",
    "TYD0919": "Burada \"{ad}\", komut bitince unutulan yeni bir değer olur; {tur} türünün kendi \"{ad}\" değeri "
               "değişmez. Onu değiştirmek için şöyle yaz: bu.{ad} = {deger}",
    "TYD0320": "Oyun \"{ad}\" komutuna yalnızca {n} değer verir, burada {verilen} girdi var. Şöyle yaz: {dogru}",
    "TYD0928": "{oge} kutusu {ne} tutar. Programın başında şöyle yaz: {dogru}",
    "TYD0960": "{kisayol} kısayolu {satir}. satırda da var; ikisinden yalnızca biri çalışır. Birine başka bir tuş ver.",
    "TYD0934": "\"{ad}\" her bakıldığında yeniden hesaplanır, o yüzden buradaki değişiklik kaybolur. Değişiklik "
               "kalsın istiyorsan \"{ad}\" değerinin başındaki hesapla sözcüğünü sil.",
    # 0960-0961: sessiz.py (adı yanlış yazılan değer, tırnak içinde kalan hesap)
    "TYD0970": "\"{ad}\" burada yeni bir değer oluyor ama programın hiçbir yerinde kullanılmıyor. \"{es}\" demek "
               "istediysen burada da {es} yaz.",
    "TYD0971": "Tırnağın içindeki {hesap} hesaplanmaz, olduğu gibi yazılır. Sonucu görmek için hesabı tırnağın dışına al: "
               "{dogru}",
    "TYD0918": "Oyun \"{ad}\" adlı komutu çağırmaz, içindekiler hiç çalışmaz. Kendiliğinden çalışması için adı "
               "\"{dogru}\" olmalı.",
}

# Başka dillerden ya da konuşma dilinden gelen sözcüklerin TYD'deki karşılığı.
ESANLAM = {
    "print": "yazdır", "yaz": "yazdır", "göster": "yazdır", "söyle": "yazdır", "input": "girdi",
    "len": "uzunluk", "range": "aralık", "sum": "toplam", "min": "en_küçük", "max": "en_büyük",
    "str": "yazıya", "int": "sayıya", "float": "sayıya", "round": "yuvarla", "abs": "mutlak",
    "randint": "rastgele", "random": "rastgele", "list": "liste", "dict": "sözlük",
    "True": "doğru", "False": "yanlış", "None": "yok", "true": "doğru", "false": "yanlış",
    "and": "ve", "or": "veya", "return": "ver", "döndür": "ver", "dön": "ver", "def": "komut",
    "fonksiyon": "komut", "function": "komut", "break": "dur", "continue": "sonraki",
    "else": "değilse", "yoksa": "değilse", "elif": "değilse eğer", "if": "eğer", "try": "dene",
    "except": "olmazsa", "class": "tür", "import": "kullan", "buton": "düğme", "button": "düğme",
    "tıklayınca": "tıklanınca", "basınca": "tıklanınca",
}

_ONEMLER = {"09": "bilgi"}


def ileti(kod: str, **degerler) -> str:
    return ILETILER[kod].format(**degerler)


@dataclass
class Teshis:
    kod: str
    satir: int
    sutun: int
    bitis_satir: int
    bitis_sutun: int
    ileti: str
    onem: str = ""
    etiketler: List[Tuple[Tuple[int, int, int, int], str]] = field(default_factory=list)
    notlar: List[str] = field(default_factory=list)
    oneriler: List[Tuple[Tuple[int, int, int, int], str, str]] = field(default_factory=list)
    asil_ileti: str = ""        # onarim.acikla iletiyi değiştirse de denetçinin sözü: düzeltici adları buradan okur

    def __post_init__(self):
        self.asil_ileti = self.asil_ileti or self.ileti
        if not self.onem:
            self.onem = _ONEMLER.get(self.kod[3:5], "hata")

    def metin(self) -> str:
        parcalar = [f"{self.satir}. satırda: {self.ileti}"]
        parcalar += self.notlar
        return " ".join(parcalar)

    def __str__(self) -> str:
        return self.metin()


def _uygun(ad: str, aday: str) -> bool:
    sinir = max(1, len(ad) // 3)
    if turkce.mesafe(ad, aday) <= sinir:
        return True
    if turkce.mesafe(turkce.kucuk(ad), turkce.kucuk(aday)) <= sinir:
        return True
    return turkce.ascii_katla(turkce.kucuk(ad)) == turkce.ascii_katla(turkce.kucuk(aday))


def yakinlar(ad: str, adaylar: Sequence[str]) -> List[str]:
    """Yazımı `ad`a yakın adaylar, en yakını başta."""
    katli = turkce.ascii_katla(turkce.kucuk(ad))
    puanli = [(turkce.mesafe(katli, turkce.ascii_katla(turkce.kucuk(a))), i, a)
              for i, a in enumerate(adaylar) if a != ad and _uygun(ad, a)]
    return [a for _puan, _i, a in sorted(puanli)]


# Python'da pencere yapanların alışkanlıkları: TYD'de bunların hiçbiri yazılmaz.
_DIZER = "öğeler pencerede yazdığın sırayla kendiliğinden dizilir. Bu satırı sil."
_ACAR = "pencere şöyle açılır: pencere \"Başlık\":  Onu zaten yazdıysan bu satırı sil."
GEREKMEZ = {"mainloop": "pencere kendiliğinden açık kalır. Bu satırı sil.", "pack": _DIZER, "grid": _DIZER, "place": _DIZER,
            "Tk": _ACAR, "tkinter": _ACAR, "Tkinter": _ACAR,
            "geometry": "pencerenin boyu başlığın yanına yazılır: pencere \"Başlık\" ile genişlik 300, yükseklik 200:",
            "Label": "yazı göstermek için pencerenin içine şöyle yaz: yazı \"Merhaba\"",
            "Button": "düğme koymak için pencerenin içine şöyle yaz: düğme \"Tamam\":",
            "Entry": "yazı kutusu için önce ad = \"\" yaz, sonra pencerenin içine şöyle yaz: giriş ad",
            "Combobox": "açılır liste için önce şehir = \"\" yaz, sonra pencerenin içine şöyle yaz: "
                        "seçim şehir ile seçenekler liste(\"Ankara\", \"İzmir\")",
            "Scale": "kaydırıcı için önce ses = 50 yaz, sonra pencerenin içine şöyle yaz: kaydırıcı ses ile en_az 0, en_çok 100",
            "Progressbar": "ilerleme çubuğu için pencerenin içine şöyle yaz: ilerleme 40",
            "Treeview": "tablo için pencerenin içine şöyle yaz: tablo kişiler ile başlıklar liste(\"Ad\", \"Puan\")",
            "Notebook": "sekmeler için pencerenin içine sekmeler: yaz, altına sekme \"Oyun\": gibi sekmelerini koy.",
            "messagebox": "ileti kutusu için önce açık = yanlış yaz, pencerenin içine ileti açık ile başlık \"Merhaba\": koy; "
                          "açık = doğru olunca kutu görünür."}


def iceren_ad(ad: str, adaylar: Sequence[str]) -> Optional[str]:
    """kazanan → kazanan_isim: aynı sözcükleri taşıyan, daha uzun ya da daha kısa ad."""
    def parcala(a):
        return {x for x in turkce.ascii_katla(turkce.kucuk(a)).split("_") if x}
    p = parcala(ad)
    if max(map(len, p), default=0) < 2:
        return None
    return next((a for a in adaylar if parcala(a) and (p < parcala(a) or parcala(a) < p or (
        a != ad and len(p) > 1 and p == parcala(a)))), None)      # kelime_gizli ile gizli_kelime


def oner(ad: str, adaylar: Sequence[str]) -> Optional[str]:
    """En yakın adı döndürür; yakın bir aday yoksa None."""
    return next(iter(yakinlar(ad, adaylar)), None)
