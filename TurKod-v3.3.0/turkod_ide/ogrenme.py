"""Öğrenme kipi: TYD'yi adım adım öğreten görevler ve denetimleri.

Her görevin bir anlatımı, başlangıç kodu, ipuçları ve çözümü vardır. Çocuk kodu
yazıp "Denetle"ye basınca kod TürKod'un kendi çalıştırma yoluyla (calistirici.Hazirlik)
ayrı bir süreçte, süre sınırıyla çalıştırılır; çıktı ve kodun yapısı görevin
kurallarıyla karşılaştırılır. Pencereli ve oyun görevleri çalıştırılmaz, yalnızca
yapıları denetlenir (pencere açılmasın).

"Python'a geçiş" görevleri ("dil": "python") Python dosyasıdır (<kimlik>.py): aynı
çalıştırma yoluyla Python olarak çalıştırılır, yapıları Python'un ast ağacıyla denetlenir.

İlerleme ve görev dosyaları: <veri klasörü>/ogrenme/ (ilerleme.json, <kimlik>.tyd / .py).
Görevler kitabın Bölüm 22'sini izler ("kitap" alanı sayfa başlığıdır; sayfa
numarası kodi_kilavuz'dan bulunur). tests/test_ogrenme.py her çözümün kendi
denetiminden geçtiğini sınar.
"""
import ast
import json
import os
import re
import shutil
import subprocess
import tempfile

try:
    from . import platform_katmani
except ImportError:  # pragma: no cover
    import platform_katmani  # type: ignore

# --------------------------------------------------------------------- görevler
# kurallar:
#   cikti: beklenen çıktı satırları (tam)          icerir: çıktıda geçmesi gereken yazılar
#   kullanir: koddaki düğüm türleri ("Tekrar", "Her", "Iken", "Eger", "Islev", "Dondur",
#             "Hesapla", "EkranEger", "Pencere", "Olay", "Zamanlayici", "Sabit") ya da "op:*",
#             "uye:ekle", "alan:oyun", "komut:her_kare", "oge:düğme:Artır", "baslik:Sayaç",
#             "yazi:sol" (kodda bu yazı geçmeli)
#   en_cok: {"Yazdir": 1} gibi en çok sayılar      degistir: [({ad: değer}, [çıktı]), ...]
#             (metinde sınır varsa sınır ve hemen altı / üstü de denenir)
#   degistir_varsa: aynısı; kodda `ad = ...` satırı yoksa ya da deneme çalışmazsa sorulmaz
#   calistirma: False → çıktıya bakılmaz (pencere, oyun; Godot gerekmez): yapı denetlenir, sonra
#               program _dene ile penceresiz denenir
#   davranis: "kullanir"dakilerden yalnızca yolu söyleyenler ("Eger" gibi): program denenince
#             istenen oluyorsa aranmaz, iş başka yolla da doğru yapılabilir
#   izin: çalıştırılan görevde kullanılabilecek hazır kitaplıklar ("matematik", "dosya");
#         dosya görevlerinde dosya adları tırnak içinde, klasörsüz yazılmalıdır.
GOREVLER = [
    # ------------------------------------------------------------- İlk adımlar
    {
        "kimlik": "merhaba", "unite": "İlk adımlar", "baslik": "Merhaba Dünya",
        "kitap": "İlk TYD programın",
        "anlatim": "Her programcının ilk işi dünyaya merhaba demektir! `yazdır` komutu "
                   "ekrana bir şey yazar. Yazılar çift tırnak içinde olur:\n\n"
                   "```\nyazdır \"Selam!\"\n```\n\n"
                   "**Görev:** Ekrana tam olarak `Merhaba Dünya!` yazdır.",
        "baslangic": "-- İlk programım: aşağıya yaz\n",
        "kurallar": {"cikti": ["Merhaba Dünya!"]},
        "ipuclari": ["Yazının başına da sonuna da çift tırnak (`\"`) koy.",
                     "Şöyle: `yazdır \"Merhaba Dünya!\"`"],
        "cozum": "yazdır \"Merhaba Dünya!\"\n",
    },
    {
        "kimlik": "carpim", "unite": "İlk adımlar", "baslik": "Bilgisayar hesap yapsın",
        "kitap": "İlk TYD programın",
        "anlatim": "`yazdır` virgülle ayrılmış birkaç şeyi yan yana yazar; hesapları da "
                   "kendisi yapar. Tırnağın içindekiler olduğu gibi yazılır, dışındakiler hesaplanır:\n\n"
                   "```\nyazdır \"2 + 3 =\", 2 + 3\n```\n\nBu, `2 + 3 = 5` yazar. Çarpma işareti "
                   "yıldızdır: `*`\n\n**Görev:** Ekrana `10 x 7 = 70` yazdır. Ama 70'i sen "
                   "yazma, bilgisayar `10 * 7` ile hesaplasın!",
        "baslangic": "",
        "kurallar": {"cikti": ["10 x 7 = 70"], "kullanir": ["op:*"]},
        "ipuclari": ["Çarpma işareti yıldızdır: `10 * 7`.",
                     "Önce yazıyı, sonra virgülle hesabı yaz: `yazdır \"10 x 7 =\", ...`"],
        "cozum": "yazdır \"10 x 7 =\", 10 * 7\n",
    },
    {
        "kimlik": "degerler", "unite": "İlk adımlar", "baslik": "Değerlere isim ver",
        "kitap": "Değerler ve hesaplar",
        "anlatim": "Bir değere isim verip onu sonra kullanabilirsin: `ad = \"Ece\"`. "
                   "Yazıları `+` ile birleştirirsin.\n\n**Görev:** `ad` ve `yaş` değerlerini "
                   "kullanarak ekrana `Ece 9 yaşında` yazdır.",
        "baslangic": "ad = \"Ece\"\nyaş = 9\n",
        "kurallar": {"cikti": ["Ece 9 yaşında"], "kullanir": ["ad:ad", "ad:yaş"]},
        "ipuclari": ["`ad` ve `yaş` adlarını `yazdır` satırında kullan, \"Ece\" yazma.",
                     "Arada boşluk olmalı: `ad + \" \" + yaş + \" yaşında\"`"],
        "cozum": "ad = \"Ece\"\nyaş = 9\nyazdır ad + \" \" + yaş + \" yaşında\"\n",
    },
    {
        "kimlik": "hesapla", "unite": "İlk adımlar", "baslik": "Sihirli kutu: hesapla",
        "kitap": "Değerler ve hesaplar",
        "anlatim": "`hesapla` ile yazılan değer, her bakışında yeniden hesaplanır.\n\n"
                   "**Görev:** `kenar = 5` ve `hesapla alan = kenar * kenar` yaz, alanı yazdır. "
                   "Sonra `kenar = 8` deyip alanı yeniden yazdır. Çıktı `25` ve `64` olmalı.",
        "baslangic": "kenar = 5\n",
        "kurallar": {"cikti": ["25", "64"], "kullanir": ["Hesapla"]},
        "ipuclari": ["`hesapla alan = kenar * kenar` satırını ekle.",
                     "`yazdır alan`, sonra `kenar = 8`, sonra yine `yazdır alan`."],
        "cozum": "kenar = 5\nhesapla alan = kenar * kenar\nyazdır alan\nkenar = 8\nyazdır alan\n",
    },
    {
        "kimlik": "soru", "unite": "İlk adımlar", "baslik": "Soru sor",
        "kitap": "Soru sor: girdi",
        "anlatim": "`girdi(\"Adın ne? \")` ekranda soru sorar, yazılan cevabı sana verir: "
                   "`ad = girdi(\"Adın ne? \")`. Cevap hep yazıdır. Onunla hesap yapacaksan `sayıya` ile "
                   "sayıya çevir: `yaş = sayıya(girdi(\"Kaç yaşındasın? \"))`.\n\n**Görev:** Önce adını, "
                   "sonra yaşını sor. Cevaplar `Ece` ve `9` ise ekrana `Ece seneye 10 yaşında olacak` "
                   "yazdır.",
        "baslangic": "ad = girdi(\"Adın ne? \")\n",
        "kurallar": {"cevaplar": [(("Ece", "9"), "Ece seneye 10 yaşında olacak"),
                                  (("Can", "11"), "Can seneye 12 yaşında olacak")]},
        "ipuclari": ["İkinci satırda yaşı sor: `yaş = sayıya(girdi(\"Kaç yaşındasın? \"))`",
                     "Seneye bir yaş büyür: `yazdır \"{ad} seneye {yaş + 1} yaşında olacak\"`"],
        "cozum": "ad = girdi(\"Adın ne? \")\nyaş = sayıya(girdi(\"Kaç yaşındasın? \"))\n"
                 "yazdır \"{ad} seneye {yaş + 1} yaşında olacak\"\n",
    },
    # ------------------------------------------------------------- Kararlar
    {
        "kimlik": "sicaklik", "unite": "Kararlar", "baslik": "Hava nasıl?",
        "kitap": "Karar vermek: eğer",
        "anlatim": "`eğer` bir soru sorar; cevap doğruysa altındaki satırlar çalışır, "
                   "değilse `değilse:` satırının altındakiler:\n\n"
                   "```\neğer yaş > 10:\n    yazdır \"Büyüksün\"\ndeğilse:\n    yazdır \"Küçüksün\"\n```\n\n"
                   "Soru satırı `:` ile biter. Altındaki satır 4 boşluk içeriden başlar; satırın sonunda "
                   "Enter'a basınca TürKod boşlukları kendisi koyar.\n\n**Görev:** `sıcaklık` 30'dan büyükse "
                   "`Çok sıcak!`, değilse `Güzel hava` yazdır. TürKod programını farklı "
                   "sıcaklıklarla da deneyecek!",
        "baslangic": "sıcaklık = 35\n",
        "kurallar": {"kullanir": ["Eger"],
                     "degistir": [({"sıcaklık": "35"}, ["Çok sıcak!"]),
                                  ({"sıcaklık": "20"}, ["Güzel hava"]),
                                  ({"sıcaklık": "30"}, ["Güzel hava"]),
                                  ({"sıcaklık": "31"}, ["Çok sıcak!"])]},
        "ipuclari": ["`eğer sıcaklık > 30:` ile başla; alt satırı 4 boşluk içeriden yaz.",
                     "Sonra en başa `değilse:` yaz ve altına öbür cevabı."],
        "cozum": "sıcaklık = 35\neğer sıcaklık > 30:\n    yazdır \"Çok sıcak!\"\ndeğilse:\n"
                 "    yazdır \"Güzel hava\"\n",
    },
    {
        "kimlik": "karne", "unite": "Kararlar", "baslik": "Karne notu",
        "kitap": "Karar vermek: eğer",
        "anlatim": "Birden çok seçenek varsa `değilse eğer` kullanırsın. `>=` \"büyük ya da eşit\" "
                   "demektir:\n\n```\neğer yaş >= 18:\n    yazdır \"Yetişkin\"\n"
                   "değilse eğer yaş >= 13:\n    yazdır \"Genç\"\ndeğilse:\n    yazdır \"Çocuk\"\n```\n\n"
                   "**Görev:** `puan` "
                   "90 ya da üstüyse `Pekiyi`, 70 ya da üstüyse `İyi`, değilse `Çalışmalısın` yazdır.",
        "baslangic": "puan = 85\n",
        "kurallar": {"kullanir": ["Eger"],
                     "degistir": [({"puan": "95"}, ["Pekiyi"]), ({"puan": "90"}, ["Pekiyi"]),
                                  ({"puan": "85"}, ["İyi"]), ({"puan": "70"}, ["İyi"]),
                                  ({"puan": "40"}, ["Çalışmalısın"]),
                                  ({"puan": "89"}, ["İyi"]), ({"puan": "69"}, ["Çalışmalısın"])]},
        "ipuclari": ["\"Ya da üstü\" demek `>=` demektir: `puan >= 90`.",
                     "Sıra önemli: önce `eğer puan >= 90:`, sonra `değilse eğer puan >= 70:`, "
                     "en son `değilse:`."],
        "cozum": "puan = 85\neğer puan >= 90:\n    yazdır \"Pekiyi\"\ndeğilse eğer puan >= 70:\n"
                 "    yazdır \"İyi\"\ndeğilse:\n    yazdır \"Çalışmalısın\"\n",
    },
    {
        "kimlik": "kulup", "unite": "Kararlar", "baslik": "Çocuk kulübü",
        "kitap": "Karar vermek: eğer",
        "anlatim": "`ve` iki soruyu birleştirir: ikisi de doğruysa sonuç doğrudur. `>=` \"büyük ya da "
                   "eşit\", `<=` \"küçük ya da eşit\" demektir:\n\n"
                   "```\neğer saat >= 9 ve saat <= 17:\n```\n\n"
                   "**Görev:** `yaş` 7 ile 12 arasındaysa (7 ve 12 de olur) "
                   "`Kulübe hoş geldin!`, değilse `Üzgünüm` yazdır.",
        "baslangic": "yaş = 9\n",
        "kurallar": {"kullanir": ["Eger", "op:ve"],
                     "degistir": [({"yaş": "9"}, ["Kulübe hoş geldin!"]),
                                  ({"yaş": "7"}, ["Kulübe hoş geldin!"]),
                                  ({"yaş": "12"}, ["Kulübe hoş geldin!"]),
                                  ({"yaş": "13"}, ["Üzgünüm"]), ({"yaş": "5"}, ["Üzgünüm"]),
                                  ({"yaş": "6"}, ["Üzgünüm"])]},
        "ipuclari": ["İki soru: `yaş >= 7` ve `yaş <= 12`.",
                     "`eğer yaş >= 7 ve yaş <= 12:`"],
        "cozum": "yaş = 9\neğer yaş >= 7 ve yaş <= 12:\n    yazdır \"Kulübe hoş geldin!\"\n"
                 "değilse:\n    yazdır \"Üzgünüm\"\n",
    },
    {
        "kimlik": "sabit", "unite": "Kararlar", "baslik": "Hiç değişmeyen değer",
        "kitap": "Komutu komuta ver",
        "anlatim": "`sabit` ile yazılan değer program boyunca hiç değişmez: `sabit GEÇME_NOTU = 50`. "
                   "Sabitlerin adı genellikle BÜYÜK harfle yazılır.\n\n**Görev:** `GEÇME_NOTU` "
                   "adında 50 değerli bir sabit yap. `puan` geçme notu ya da üstündeyse `Geçti`, "
                   "değilse `Kaldı` yazdır. 50 sayısını `eğer` satırına yazma, sabiti kullan!",
        "baslangic": "puan = 65\n",
        "kurallar": {"kullanir": ["Sabit", "ad:GEÇME_NOTU", "Eger"],
                     "degistir": [({"puan": "65"}, ["Geçti"]), ({"puan": "50"}, ["Geçti"]),
                                  ({"puan": "30"}, ["Kaldı"]), ({"puan": "49"}, ["Kaldı"])]},
        "ipuclari": ["En üste `sabit GEÇME_NOTU = 50` yaz.",
                     "`eğer puan >= GEÇME_NOTU:` ve altına `yazdır \"Geçti\"`; sonra `değilse:`."],
        "cozum": "sabit GEÇME_NOTU = 50\npuan = 65\neğer puan >= GEÇME_NOTU:\n    yazdır \"Geçti\"\n"
                 "değilse:\n    yazdır \"Kaldı\"\n",
    },
    # ------------------------------------------------------------- Döngüler
    {
        "kimlik": "hurra", "unite": "Döngüler", "baslik": "Hip hip hurra!",
        "kitap": "Tekrar tekrar",
        "anlatim": "Aynı şeyi defalarca yazmak yerine bilgisayara tekrarlat: `3 kez tekrarla:`\n\n"
                   "**Görev:** Ekrana 5 kez `Hip hip hurra!` yazdır. Ama yalnızca **bir** "
                   "`yazdır` satırı kullanabilirsin!",
        "baslangic": "",
        "kurallar": {"cikti": ["Hip hip hurra!"] * 5, "kullanir": ["Tekrar"],
                     "en_cok": {"Yazdir": 1}},
        "ipuclari": ["`5 kez tekrarla:` yaz.",
                     "`yazdır` satırını bir alt satıra, 4 boşluk içeriden yaz."],
        "cozum": "5 kez tekrarla:\n    yazdır \"Hip hip hurra!\"\n",
    },
    {
        "kimlik": "ciftler", "unite": "Döngüler", "baslik": "Çift sayılar",
        "kitap": "Tekrar tekrar",
        "anlatim": "`aralık(1, 10)` 1'den 10'a sayıların listesidir. `içindeki her ... için:` "
                   "her birine sırayla bakar. `%` bölümden kalanı verir: `7 % 2` 1'dir. Kalan 0 mı "
                   "diye `eğer` ile bakabilirsin: `eğer 9 % 3 = 0:`.\n\n"
                   "**Görev:** 1'den 10'a kadar çift sayıları alt alta yazdır.",
        "baslangic": "",
        "kurallar": {"cikti": ["2", "4", "6", "8", "10"], "kullanir": ["Her"],
                     "en_cok": {"Yazdir": 1}},
        "ipuclari": ["`aralık(1, 10) içindeki her sayı için:`",
                     "Çift sayının 2'ye bölümünden kalan 0'dır: `eğer sayı % 2 = 0:`"],
        "cozum": "aralık(1, 10) içindeki her sayı için:\n    eğer sayı % 2 = 0:\n"
                 "        yazdır sayı\n",
    },
    {
        "kimlik": "katlar", "unite": "Döngüler", "baslik": "Bin'i geçene kadar",
        "kitap": "Tekrar tekrar",
        "anlatim": "`iken` bir şey doğru olduğu sürece tekrarlar. Önce soru, sonra `iken:` yazılır:\n\n"
                   "```\ncan > 0 iken:\n    can = can - 1\n```\n\n**Görev:** `sayı = 1` ile "
                   "başla; sayı 1000 ya da daha küçük olduğu sürece onu 3 ile çarp. Döngü bitince "
                   "sayıyı yazdır.",
        "baslangic": "sayı = 1\n",
        "kurallar": {"cikti": ["2187"], "kullanir": ["Iken"],
                     "degistir_varsa": [({"sayı": "1000"}, ["3000"]), ({"sayı": "1001"}, ["1001"])]},
        "ipuclari": ["`sayı <= 1000 iken:`",
                     "Döngünün içinde `sayı = sayı * 3`; `yazdır sayı` döngünün dışında (başta) olsun."],
        "cozum": "sayı = 1\nsayı <= 1000 iken:\n    sayı = sayı * 3\nyazdır sayı\n",
    },
    # ------------------------------------------------------------- Listeler
    {
        "kimlik": "notlar", "unite": "Listeler", "baslik": "Not listesi",
        "kitap": "Listeler ve yazılar",
        "anlatim": "Listenin komutları noktayla çağrılır: `notlar.ekle(60)`, `notlar.sırala()`. "
                   "Hazır komutların ise içine listenin adı yazılır: `en_küçük(notlar)` en küçük, "
                   "`en_büyük(notlar)` en büyük sayıyı verir.\n\n"
                   "**Görev:** Listeye 60'ı ekle, sonra `En küçük: 60 En büyük: 95` yazdır.",
        "baslangic": "notlar = liste(70, 95, 82)\n",
        "kurallar": {"cikti": ["En küçük: 60 En büyük: 95"], "kullanir": ["uye:ekle"]},
        "ipuclari": ["`notlar.ekle(60)`",
                     "`yazdır \"En küçük:\", en_küçük(notlar), \"En büyük:\", en_büyük(notlar)`"],
        "cozum": "notlar = liste(70, 95, 82)\nnotlar.ekle(60)\n"
                 "yazdır \"En küçük:\", en_küçük(notlar), \"En büyük:\", en_büyük(notlar)\n",
    },
    {
        "kimlik": "koy", "unite": "Listeler", "baslik": "Yanlış notu düzelt",
        "kitap": "Listeler ve yazılar",
        "anlatim": "`koy(sıra, değer)` listedeki bir öğenin yerine yenisini koyar. Listeler 1'den "
                   "sayılır: `notlar.koy(1, 80)` ilk notu 80 yapar.\n\n**Görev:** Öğretmen ikinci "
                   "notu yanlış yazmış: 45 değil 55 olmalı. Notu `koy` ile düzelt ve listeyi yazdır: "
                   "`liste(70, 55, 82)` çıkmalı.",
        "baslangic": "notlar = liste(70, 45, 82)\n",
        "kurallar": {"cikti": ["liste(70, 55, 82)"], "kullanir": ["uye:koy"]},
        "ipuclari": ["İkinci not 2. sıradadır: `notlar.koy(2, ...)`.",
                     "`notlar.koy(2, 55)` yaz, sonra `yazdır notlar`."],
        "cozum": "notlar = liste(70, 45, 82)\nnotlar.koy(2, 55)\nyazdır notlar\n",
    },
    {
        "kimlik": "ortalama", "unite": "Listeler", "baslik": "Ortalama",
        "kitap": "TYD'nin hazır komutları",
        "anlatim": "Ortalama = toplam / kaç tane. `toplam(liste)` ve `uzunluk(liste)` hazır "
                   "komutlardır.\n\n**Görev:** Notların ortalamasını yazdır (`76.75` çıkmalı).",
        "baslangic": "notlar = liste(70, 95, 82, 60)\n",
        "kurallar": {"cikti": ["76.75"], "kullanir": ["ad:notlar"],
                     "degistir_varsa": [({"notlar": "liste(50, 60, 70)"}, ["60"])]},
        "ipuclari": ["`toplam(notlar)` notların toplamını verir.",
                     "`yazdır toplam(notlar) / uzunluk(notlar)`"],
        "cozum": "notlar = liste(70, 95, 82, 60)\nyazdır toplam(notlar) / uzunluk(notlar)\n",
    },
    # ------------------------------------------------------------- Komutlar
    {
        "kimlik": "alan", "unite": "Komutlar", "baslik": "Kendi komutun",
        "kitap": "Kendi komutunu yaz",
        "anlatim": "`komut ad(girdiler):` ile kendi komutunu yaparsın; `ver` cevabı geri verir.\n\n"
                   "**Görev:** `alan(en, boy)` komutunu yaz; dikdörtgenin alanını versin. "
                   "Aşağıdaki iki satır `12` ve `30` yazmalı.",
        "baslangic": "-- komutunu buraya yaz\n\nyazdır alan(3, 4)\nyazdır alan(5, 6)\n",
        "kurallar": {"cikti": ["12", "30"], "kullanir": ["Islev", "Dondur"]},
        "ipuclari": ["`komut alan(en, boy):` ile başla.",
                     "İçine 4 boşluk içeriden `ver en * boy` yaz."],
        "cozum": "komut alan(en, boy):\n    ver en * boy\n\nyazdır alan(3, 4)\nyazdır alan(5, 6)\n",
    },
    {
        "kimlik": "selamla", "unite": "Komutlar", "baslik": "Varsayılan girdi",
        "kitap": "Kendi komutunu yaz",
        "anlatim": "Bir girdiye varsayılan değer verebilirsin: `selam = \"Merhaba\"`. Çağırırken "
                   "verilmezse o kullanılır. Komut cevabı `ver` ile geri verir; `yazdır` onu ekrana "
                   "yazar.\n\n**Görev:** `selamla(ad, selam = \"Merhaba\")` "
                   "komutunu yaz. Çıktı `Merhaba, Ali!` ve `Günaydın, Ayşe!` olmalı.",
        "baslangic": "-- komutunu buraya yaz\n\nyazdır selamla(\"Ali\")\n"
                     "yazdır selamla(\"Ayşe\", \"Günaydın\")\n",
        "kurallar": {"cikti": ["Merhaba, Ali!", "Günaydın, Ayşe!"], "kullanir": ["Islev", "Dondur"]},
        "ipuclari": ["`komut selamla(ad, selam = \"Merhaba\"):`",
                     "`ver selam + \", \" + ad + \"!\"`"],
        "cozum": "komut selamla(ad, selam = \"Merhaba\"):\n    ver selam + \", \" + ad + \"!\"\n\n"
                 "yazdır selamla(\"Ali\")\nyazdır selamla(\"Ayşe\", \"Günaydın\")\n",
    },
    {
        "kimlik": "matematik", "unite": "Komutlar", "baslik": "Matematik kitaplığı",
        "kitap": "Matematik kitaplığı",
        "anlatim": "`kullan matematik` ile hazır hesap komutları gelir: `matematik.karekök(16)` 4 "
                   "verir, `matematik.üs(2, 3)` 8.\n\n**Görev:** `hipotenüs(a, b)` komutunu yaz: dik "
                   "üçgenin uzun kenarı, `a * a + b * b`'nin kareköküdür. Aşağıdaki iki satır `5` ve "
                   "`10` yazmalı.",
        "baslangic": "kullan matematik\n\n-- komutunu buraya yaz\n\nyazdır hipotenüs(3, 4)\n"
                     "yazdır hipotenüs(6, 8)\n",
        "kurallar": {"cikti": ["5", "10"], "kullanir": ["Islev", "alan:matematik", "uye:karekök"],
                     "izin": ["matematik"]},
        "ipuclari": ["`komut hipotenüs(a, b):` ile başla.",
                     "İçine 4 boşluk içeriden `ver matematik.karekök(a * a + b * b)` yaz."],
        "cozum": "kullan matematik\n\nkomut hipotenüs(a, b):\n    ver matematik.karekök(a * a + b * b)\n\n"
                 "yazdır hipotenüs(3, 4)\nyazdır hipotenüs(6, 8)\n",
    },
    # ------------------------------------------------------------- Veriler ve testler
    {
        "kimlik": "bicimli", "unite": "Veriler ve testler", "baslik": "Yazının içinde değer",
        "kitap": "Sözlük ve yazının içinde değer",
        "anlatim": "Yazının içine süslü parantezle değer koyabilirsin: `\"Merhaba {ad}!\"`. "
                   "Süslünün içine hesap da yazılır: `{yaş + 1}`.\n\n"
                   "**Görev:** `Ece 10 yaşında, seneye 11 olacak.` yazdır. `+` kullanma, "
                   "değerleri süslü parantezle koy.",
        "baslangic": "ad = \"Ece\"\nyaş = 10\n",
        "kurallar": {"cikti": ["Ece 10 yaşında, seneye 11 olacak."], "kullanir": ["Bicimli"],
                     "degistir_varsa": [({"yaş": "20"}, ["Ece 20 yaşında, seneye 21 olacak."])]},
        "ipuclari": ["`yazdır \"{ad} ...\"` diye başla.",
                     "`yazdır \"{ad} {yaş} yaşında, seneye {yaş + 1} olacak.\"`"],
        "cozum": "ad = \"Ece\"\nyaş = 10\nyazdır \"{ad} {yaş} yaşında, seneye {yaş + 1} olacak.\"\n",
    },
    {
        "kimlik": "sozluk", "unite": "Veriler ve testler", "baslik": "Sözlük",
        "kitap": "Sözlük ve yazının içinde değer",
        "anlatim": "Sözlük her değeri bir adla saklar: `sözlük(\"Ece\": 90)`. `koy` ekler, "
                   "`al` adın değerini verir; `içindeki her ad için` adları sırayla gezer.\n\n"
                   "**Görev:** Sözlüğe `Can`'ı 60 puanla ekle, sonra her öğrenciyi `Ece: 90` "
                   "biçiminde yazdır.",
        "baslangic": "puanlar = sözlük(\"Ece\": 90, \"Ali\": 75)\n",
        "kurallar": {"cikti": ["Ece: 90", "Ali: 75", "Can: 60"], "kullanir": ["Sozluk", "uye:koy", "Her"]},
        "ipuclari": ["`puanlar.koy(\"Can\", 60)`",
                     "`puanlar içindeki her ad için:` ve içinde `yazdır \"{ad}: {puanlar.al(ad)}\"`"],
        "cozum": "puanlar = sözlük(\"Ece\": 90, \"Ali\": 75)\npuanlar.koy(\"Can\", 60)\n"
                 "puanlar içindeki her ad için:\n    yazdır \"{ad}: {puanlar.al(ad)}\"\n",
    },
    {
        "kimlik": "kaydet", "unite": "Veriler ve testler", "baslik": "Sözlüğü dosyaya sakla",
        "kitap": "Hazır kitaplıklar",
        "anlatim": "`kullan dosya` ile programın bir şeyi dosyaya saklayıp sonra geri alabilir: "
                   "`dosya.kaydet(\"ad\", değer)` saklar, `dosya.yükle(\"ad\")` geri getirir. Sözlük "
                   "yine sözlük olarak döner!\n\n**Görev:** `puanlar` sözlüğünü `\"puanlar\"` adıyla "
                   "kaydet. Sonra onu `geri` adıyla yükle ve Ali'nin puanını yazdır: `75` çıkmalı.",
        "baslangic": "kullan dosya\npuanlar = sözlük(\"Ece\": 90, \"Ali\": 75)\n",
        "kurallar": {"cikti": ["75"], "kullanir": ["alan:dosya", "uye:kaydet", "uye:yükle", "ad:geri"],
                     "izin": ["dosya"]},
        "ipuclari": ["`dosya.kaydet(\"puanlar\", puanlar)`",
                     "`geri = dosya.yükle(\"puanlar\")`, sonra `yazdır geri.al(\"Ali\")`."],
        "cozum": "kullan dosya\npuanlar = sözlük(\"Ece\": 90, \"Ali\": 75)\n"
                 "dosya.kaydet(\"puanlar\", puanlar)\ngeri = dosya.yükle(\"puanlar\")\n"
                 "yazdır geri.al(\"Ali\")\n",
    },
    {
        "kimlik": "tur", "unite": "Veriler ve testler", "baslik": "Kendi türün",
        "kitap": "Kendi türün",
        "anlatim": "`tür` ile kendi türünü yaparsın: önce alanlar (`ad: yazı`), sonra komutlar. "
                   "Komutun içinde `bu` o anki nesnedir:\n\n"
                   "```\ntür Araba:\n    marka: yazı\n\n    komut korna():\n"
                   "        ver \"{bu.marka}: düt!\"\n```\n\n**Görev:** `Kedi` türünü yaz: "
                   "`ad` alanı ve `miyavla()` komutu olsun. Aşağıdaki satırlar `Tekir: miyav!` "
                   "ve `Pamuk: miyav!` yazmalı.",
        "baslangic": "-- türünü buraya yaz\n\nyazdır Kedi(\"Tekir\").miyavla()\n"
                     "yazdır Kedi(\"Pamuk\").miyavla()\n",
        "kurallar": {"cikti": ["Tekir: miyav!", "Pamuk: miyav!"], "kullanir": ["TurTanim", "Dondur"]},
        "ipuclari": ["`tür Kedi:` ve içinde `ad: yazı`.",
                     "`komut miyavla():` ve içinde `ver \"{bu.ad}: miyav!\"`"],
        "cozum": "tür Kedi:\n    ad: yazı\n\n    komut miyavla():\n        ver \"{bu.ad}: miyav!\"\n\n"
                 "yazdır Kedi(\"Tekir\").miyavla()\nyazdır Kedi(\"Pamuk\").miyavla()\n",
    },
    {
        "kimlik": "dene", "unite": "Veriler ve testler", "baslik": "Dene, olmazsa",
        "kitap": "Dene, olmazsa",
        "anlatim": "`dene:` bloğunda bir yanlış olursa program durmaz, `olmazsa:` bloğu çalışır; "
                   "`hata` yanlışın iletisidir.\n\n**Görev:** `böl(1, 0)` program durdurmasın: "
                   "`dene` ile çağır, olmazsa `Olmadı: Sıfıra bölünemez.` yazdır.",
        "baslangic": "komut böl(a, b):\n    eğer b = 0:\n        hata_ver(\"Sıfıra bölünemez.\")\n"
                     "    ver a / b\n\nyazdır böl(1, 0)\n",
        "kurallar": {"cikti": ["Olmadı: Sıfıra bölünemez."], "kullanir": ["Dene"]},
        "ipuclari": ["`dene:` yaz, altına 4 boşluk içeriden `yazdır böl(1, 0)`.",
                     "Sonra `olmazsa:` ve içinde `yazdır \"Olmadı: {hata}\"`"],
        "cozum": "komut böl(a, b):\n    eğer b = 0:\n        hata_ver(\"Sıfıra bölünemez.\")\n"
                 "    ver a / b\n\ndene:\n    yazdır böl(1, 0)\nolmazsa:\n"
                 "    yazdır \"Olmadı: {hata}\"\n",
    },
    {
        "kimlik": "suz", "unite": "Veriler ve testler", "baslik": "Komutu komuta ver",
        "kitap": "Komutu komuta ver",
        "anlatim": "Bir komutu başka bir komuta girdi olarak verebilirsin: `notlar.süz(geçti_mi)` "
                   "listede `geçti_mi`'nin doğru dediklerini tutar.\n\n**Görev:** `geçti_mi` "
                   "komutunu yaz (50 ve üstü geçer) ve geçen notları yazdır: `liste(70, 90)`.",
        "baslangic": "notlar = liste(70, 30, 90, 45)\n",
        "kurallar": {"cikti": ["liste(70, 90)"], "kullanir": ["Islev", "uye:süz"],
                     "degistir_varsa": [({"notlar": "liste(50, 49, 51)"}, ["liste(50, 51)"])]},
        "ipuclari": ["`komut geçti_mi(not_):` ve içinde `ver not_ >= 50`.",
                     "Komut, kullanıldığı satırdan yukarıda olmalı. Sonra `yazdır notlar.süz(geçti_mi)`."],
        "cozum": "komut geçti_mi(not_):\n    ver not_ >= 50\n\nnotlar = liste(70, 30, 90, 45)\n"
                 "yazdır notlar.süz(geçti_mi)\n",
    },
    {
        "kimlik": "test", "unite": "Veriler ve testler", "baslik": "Testlerle güvende ol",
        "kitap": "Testlerle güvende ol",
        "anlatim": "`test \"ad\":` bloğu komutlarının doğru çalıştığını denetler; içinde "
                   "`doğrula` yazılır. Testler program çalışınca değil, `turkod test` ile çalışır.\n\n"
                   "**Görev:** `iki_katı` komutu için bir test yaz: `doğrula iki_katı(3) = 6`. "
                   "Program yine `8` yazmalı.",
        "baslangic": "komut iki_katı(x):\n    ver x * 2\n\nyazdır iki_katı(4)\n",
        "kurallar": {"cikti": ["8"], "kullanir": ["Test", "Dogrula", "test_eder:iki_katı"]},
        "ipuclari": ["`test \"iki katı\":` ile başla.",
                     "İçine 4 boşluk içeriden `doğrula iki_katı(3) = 6` yaz."],
        "cozum": "komut iki_katı(x):\n    ver x * 2\n\nyazdır iki_katı(4)\n\n"
                 "test \"iki katı\":\n    doğrula iki_katı(3) = 6\n",
    },
    # ------------------------------------------------------------- Pencereler
    {
        "kimlik": "pencere", "unite": "Pencereler", "baslik": "İlk pencere",
        "kitap": "İlk pencere",
        "anlatim": "`pencere` bloğuna ekranda görünecekleri yukarıdan aşağı yazarsın. Değer "
                   "değişince ekran kendiliğinden güncellenir. Düğmeye basılınca olacaklar `tıklanınca:` "
                   "satırının altına yazılır:\n\n"
                   "```\npencere \"Işık\":\n    yazı ışık\n    düğme \"Aç\":\n        tıklanınca:\n"
                   "            ışık = \"açık\"\n```\n\n**Görev:** Başlığı `Sayaç` "
                   "olan bir pencere yap. İçinde puanı gösteren bir `yazı` ve basınca puanı 1 "
                   "artıran `Artır` düğmesi olsun. Önizlemede dene!",
        "baslangic": "puan = 0\n",
        "kurallar": {"calistirma": False,
                     "kullanir": ["Pencere", "baslik:Sayaç", "oge:yazı", "oge:düğme:Artır",
                                  "Olay"]},
        "ipuclari": ["`pencere \"Sayaç\":` ile başla; içine `yazı \"Puan: \" + puan`.",
                     "Düğme: `düğme \"Artır\":`, içine `tıklanınca:`, onun içine `puan = puan + 1`."],
        "cozum": "puan = 0\npencere \"Sayaç\":\n    yazı \"Puan: \" + puan\n    düğme \"Artır\":\n"
                 "        tıklanınca:\n            puan = puan + 1\n",
    },
    {
        "kimlik": "harika", "unite": "Pencereler", "baslik": "Harika!",
        "kitap": "İlk pencere",
        "anlatim": "Pencerede de `eğer` kullanılır: koşul doğruysa öğe görünür.\n\n**Görev:** "
                   "Sayaç penceresine bir de `Sıfırla` düğmesi ekle (puanı 0 yapsın). Puan 5 ya da "
                   "daha büyükse `Harika!` yazısı görünsün.",
        "baslangic": "puan = 0\npencere \"Sayaç\":\n    yazı \"Puan: \" + puan\n    düğme \"Artır\":\n"
                     "        tıklanınca:\n            puan = puan + 1\n",
        "kurallar": {"calistirma": False,
                     "kullanir": ["Pencere", "oge:düğme:Artır", "oge:düğme:Sıfırla", "EkranEger",
                                  "oge:yazı:Harika!"],
                     "davranis": ["EkranEger", "oge:yazı:Harika!"]},
        "ipuclari": ["`düğme \"Sıfırla\":` → `tıklanınca:` → `puan = 0`.",
                     "Pencerenin içinde: `eğer puan >= 5:` ve altında `yazı \"Harika!\"`."],
        "cozum": "puan = 0\npencere \"Sayaç\":\n    yazı \"Puan: \" + puan\n    düğme \"Artır\":\n"
                 "        tıklanınca:\n            puan = puan + 1\n    düğme \"Sıfırla\":\n"
                 "        tıklanınca:\n            puan = 0\n    eğer puan >= 5:\n"
                 "        yazı \"Harika!\"\n",
    },
    {
        "kimlik": "geri_sayim", "unite": "Pencereler", "baslik": "Geri sayım",
        "kitap": "Pencerede zamanlayıcı",
        "anlatim": "Pencerenin içine `her 1 saniyede:` yazarsan altındaki satırlar her saniye kendiliğinden "
                   "çalışır. Bir `eğer`in içine koyarsan yalnızca koşul doğruyken çalışır; böylece "
                   "durdurabilirsin.\n\n**Görev:** `Başlat`a basınca sayı her saniye 1 azalsın, 0 olunca "
                   "dursun. Önizlemede dene!",
        "baslangic": "kalan = 10\nçalışıyor = yanlış\npencere \"Geri Sayım\":\n"
                     "    yazı kalan ile boyut 48, kalın\n    düğme \"Başlat\":\n        tıklanınca:\n"
                     "            kalan = 10\n            çalışıyor = doğru\n",
        "kurallar": {"calistirma": False,
                     "kullanir": ["Pencere", "oge:düğme:Başlat", "Zamanlayici", "zaman_eger", "op:-"],
                     "davranis": ["zaman_eger", "op:-"]},
        "ipuclari": ["Pencerenin içine (4 boşluk içeriden) `eğer çalışıyor:` yaz; içine `her 1 saniyede:`.",
                     "Zamanlayıcının içinde `kalan = kalan - 1`; altına `eğer kalan = 0:` ve onun içine "
                     "`çalışıyor = yanlış`."],
        "cozum": "kalan = 10\nçalışıyor = yanlış\npencere \"Geri Sayım\":\n"
                 "    yazı kalan ile boyut 48, kalın\n    düğme \"Başlat\":\n        tıklanınca:\n"
                 "            kalan = 10\n            çalışıyor = doğru\n    eğer çalışıyor:\n"
                 "        her 1 saniyede:\n            kalan = kalan - 1\n            eğer kalan = 0:\n"
                 "                çalışıyor = yanlış\n",
    },
    # ------------------------------------------------------------- Oyunlar
    # Oyun görevlerinde Godot gerekmez: yapıları denetlenir, sonra küçük bir taklitle denenirler (_dene).
    {
        "kimlik": "oyun_ekran", "unite": "Oyunlar", "baslik": "Oyun ekranı",
        "kitap": "Oyun yap",
        "anlatim": "`kullan oyun` ile oyun yaparsın. `oyun.ekran(...)` oyunun penceresini açar, "
                   "`oyun.yazı(\"Merhaba\", 20, 20)` ekrana yazı koyar. İlk sayı soldan, ikincisi "
                   "yukarıdan uzaklıktır. Arka planın rengini başlıktan sonra `arka: \"mavi\"` diye "
                   "söylersin.\n\n**Görev:** Başlığı `Benim Oyunum`, arka planı `lacivert` olan "
                   "bir oyun ekranı aç. Sol üst köşeye `Merhaba!` yazısı koy.",
        "baslangic": "kullan oyun\n",
        "kurallar": {"calistirma": False,
                     "kullanir": ["alan:oyun", "uye:ekran", "yazi:Benim Oyunum", "yazi:lacivert",
                                  "uye:yazı", "yazi:Merhaba!"]},
        "ipuclari": ["`oyun.ekran(\"Benim Oyunum\", arka: \"lacivert\")`",
                     "`oyun.yazı(\"Merhaba!\", 20, 20, boyut: 32)`"],
        "cozum": "kullan oyun\noyun.ekran(\"Benim Oyunum\", arka: \"lacivert\")\n"
                 "oyun.yazı(\"Merhaba!\", 20, 20, boyut: 32)\n",
    },
    {
        "kimlik": "oyun", "unite": "Oyunlar", "baslik": "Düşen top",
        "kitap": "Oyun yap",
        "anlatim": "`top = oyun.daire(200, 0)` ekrana bir top koyar; topun yeri `top.x` ve `top.y`'dir. "
                   "`komut her_kare(süre):` yazarsan içindekiler saniyede 60 kez kendiliğinden çalışır; "
                   "`süre` iki kare arasında geçen zamandır. `y` büyüdükçe top aşağı iner: "
                   "`top.y = top.y + 100 * süre`.\n\n**Görev:** Bir `daire` (top) koy ve `her_kare` içinde topu aşağı "
                   "düşür. Top, Canlı Önizleme'de sen yazdıkça düşmeye başlar; kendi penceresinde oynamak "
                   "için Çalıştır'a bas (Godot kurulu olmalı; denetlemek için gerekmez).",
        "baslangic": "kullan oyun\noyun.ekran(\"Düşen top\", genişlik: 400, yükseklik: 400)\n",
        "kurallar": {"calistirma": False,
                     "kullanir": ["alan:oyun", "uye:daire", "komut:her_kare"]},
        "ipuclari": ["`top = oyun.daire(200, 0, yarıçap: 15, renk: \"sarı\")`",
                     "`komut her_kare(süre):` ve içinde `top.y = top.y + 150 * süre`."],
        "cozum": "kullan oyun\noyun.ekran(\"Düşen top\", genişlik: 400, yükseklik: 400)\n"
                 "top = oyun.daire(200, 0, yarıçap: 15, renk: \"sarı\")\n"
                 "komut her_kare(süre):\n    top.y = top.y + 150 * süre\n",
    },
    {
        "kimlik": "oyun_tus", "unite": "Oyunlar", "baslik": "Tuşlarla yürüt",
        "kitap": "Oyun yap",
        "anlatim": "`oyun.tuş(\"sol\")` sol ok tuşuna basılıyken doğrudur. Nesnenin `x`'i soldan, `y`'si "
                   "yukarıdan uzaklığıdır.\n\n**Görev:** `her_kare` komutunu yaz: sol ok tuşuna "
                   "basılıyken sepet sola, sağ ok tuşuna basılıyken sağa gitsin (saniyede 400 adım).",
        "baslangic": "kullan oyun\noyun.ekran(\"Sepet\", genişlik: 600, yükseklik: 400)\n"
                     "sepet = oyun.kare(300, 370, genişlik: 100, yükseklik: 20, renk: \"turuncu\")\n",
        "kurallar": {"calistirma": False,
                     "kullanir": ["komut:her_kare", "Eger", "uye:tuş", "yazi:sol", "yazi:sağ"],
                     "davranis": ["Eger"]},
        "ipuclari": ["`komut her_kare(süre):` ve içinde `eğer oyun.tuş(\"sol\"):`.",
                     "Sola gitmek için `sepet.x = sepet.x - 400 * süre`; sağ için `+`."],
        "cozum": "kullan oyun\noyun.ekran(\"Sepet\", genişlik: 600, yükseklik: 400)\n"
                 "sepet = oyun.kare(300, 370, genişlik: 100, yükseklik: 20, renk: \"turuncu\")\n"
                 "komut her_kare(süre):\n    eğer oyun.tuş(\"sol\"):\n"
                 "        sepet.x = sepet.x - 400 * süre\n    eğer oyun.tuş(\"sağ\"):\n"
                 "        sepet.x = sepet.x + 400 * süre\n",
    },
    {
        "kimlik": "oyun_puan", "unite": "Oyunlar", "baslik": "Puan topla",
        "kitap": "Oyun yap",
        "anlatim": "`top.çarpıştı_mı(sepet)` top sepete değiyorsa doğrudur. Bir yazının `metin`'ini "
                   "değiştirirsen ekrandaki yazı da değişir: `tablo.metin = \"Puan: {puan}\"`. "
                   "`top.git(x, y)` topu oraya götürür, `rastgele(20, 580)` arada bir sayı seçer."
                   "\n\n**Görev:** Top sepete değince puan 1 "
                   "artsın, yazı `Puan: 1` gibi güncellensin ve top yukarıda rastgele bir yere dönsün.",
        "baslangic": "kullan oyun\noyun.ekran(\"Topu Yakala\", genişlik: 600, yükseklik: 400)\n"
                     "sepet = oyun.kare(300, 370, genişlik: 100, yükseklik: 20, renk: \"turuncu\")\n"
                     "top = oyun.daire(300, 0, yarıçap: 15, renk: \"sarı\")\npuan = 0\n"
                     "tablo = oyun.yazı(\"Puan: 0\", 16, 12, boyut: 26)\n"
                     "komut her_kare(süre):\n    top.y = top.y + 200 * süre\n"
                     "    eğer oyun.tuş(\"sol\"):\n        sepet.x = sepet.x - 400 * süre\n"
                     "    eğer oyun.tuş(\"sağ\"):\n        sepet.x = sepet.x + 400 * süre\n",
        "kurallar": {"calistirma": False,
                     "kullanir": ["uye:çarpıştı_mı", "ad:puan", "uye:metin"],
                     "davranis": ["uye:çarpıştı_mı", "ad:puan", "uye:metin"]},
        "ipuclari": ["`her_kare`ın içine `eğer top.çarpıştı_mı(sepet):` ekle.",
                     "İçine `puan = puan + 1`, `tablo.metin = \"Puan: {puan}\"` ve "
                     "`top.git(rastgele(20, 580), 0)`."],
        "cozum": "kullan oyun\noyun.ekran(\"Topu Yakala\", genişlik: 600, yükseklik: 400)\n"
                 "sepet = oyun.kare(300, 370, genişlik: 100, yükseklik: 20, renk: \"turuncu\")\n"
                 "top = oyun.daire(300, 0, yarıçap: 15, renk: \"sarı\")\npuan = 0\n"
                 "tablo = oyun.yazı(\"Puan: 0\", 16, 12, boyut: 26)\n"
                 "komut her_kare(süre):\n    top.y = top.y + 200 * süre\n"
                 "    eğer oyun.tuş(\"sol\"):\n        sepet.x = sepet.x - 400 * süre\n"
                 "    eğer oyun.tuş(\"sağ\"):\n        sepet.x = sepet.x + 400 * süre\n"
                 "    eğer top.çarpıştı_mı(sepet):\n        puan = puan + 1\n"
                 "        tablo.metin = \"Puan: {puan}\"\n        top.git(rastgele(20, 580), 0)\n",
    },
    {
        "kimlik": "oyun_uzaklik", "unite": "Oyunlar", "baslik": "Kedi fareyi kovalıyor",
        "kitap": "Matematik kitaplığı",
        "anlatim": "Kedi, `matematik.açı` ile fareye dönüp ona doğru yürüyor. "
                   "`matematik.uzaklık(x1, y1, x2, y2)` iki nokta arasındaki uzaklığı verir.\n\n"
                   "**Görev:** Kedi fareye 40'tan daha çok yaklaşırsa yazı `Yakalandın!` olsun ve fare "
                   "`fare.git(500, 100)` ile kaçsın.",
        "baslangic": "kullan oyun\nkullan matematik\n"
                     "oyun.ekran(\"Kedi ile Fare\", genişlik: 600, yükseklik: 400)\n"
                     "kedi = oyun.daire(100, 200, yarıçap: 25, renk: \"turuncu\")\n"
                     "fare = oyun.daire(400, 200, yarıçap: 12, renk: \"gri\")\n"
                     "durum = oyun.yazı(\"Kaç fare!\", 16, 12, boyut: 24)\n"
                     "komut her_kare(süre):\n"
                     "    yön = matematik.açı(kedi.x, kedi.y, fare.x, fare.y)\n"
                     "    kedi.x = kedi.x + matematik.cos(yön) * 120 * süre\n"
                     "    kedi.y = kedi.y + matematik.sin(yön) * 120 * süre\n"
                     "    eğer oyun.tuş(\"sol\"):\n        fare.x = fare.x - 300 * süre\n"
                     "    eğer oyun.tuş(\"sağ\"):\n        fare.x = fare.x + 300 * süre\n"
                     "    eğer oyun.tuş(\"yukarı\"):\n        fare.y = fare.y - 300 * süre\n"
                     "    eğer oyun.tuş(\"aşağı\"):\n        fare.y = fare.y + 300 * süre\n",
        "kurallar": {"calistirma": False,
                     "kullanir": ["alan:matematik", "uye:uzaklık", "uye:metin", "yazi:Yakalandın!",
                                  "uye:git"]},
        "ipuclari": ["`her_kare`ın sonuna `eğer matematik.uzaklık(kedi.x, kedi.y, fare.x, fare.y) < 40:`",
                     "İçine `durum.metin = \"Yakalandın!\"` ve `fare.git(500, 100)`."],
        "cozum": "kullan oyun\nkullan matematik\n"
                 "oyun.ekran(\"Kedi ile Fare\", genişlik: 600, yükseklik: 400)\n"
                 "kedi = oyun.daire(100, 200, yarıçap: 25, renk: \"turuncu\")\n"
                 "fare = oyun.daire(400, 200, yarıçap: 12, renk: \"gri\")\n"
                 "durum = oyun.yazı(\"Kaç fare!\", 16, 12, boyut: 24)\n"
                 "komut her_kare(süre):\n"
                 "    yön = matematik.açı(kedi.x, kedi.y, fare.x, fare.y)\n"
                 "    kedi.x = kedi.x + matematik.cos(yön) * 120 * süre\n"
                 "    kedi.y = kedi.y + matematik.sin(yön) * 120 * süre\n"
                 "    eğer oyun.tuş(\"sol\"):\n        fare.x = fare.x - 300 * süre\n"
                 "    eğer oyun.tuş(\"sağ\"):\n        fare.x = fare.x + 300 * süre\n"
                 "    eğer oyun.tuş(\"yukarı\"):\n        fare.y = fare.y - 300 * süre\n"
                 "    eğer oyun.tuş(\"aşağı\"):\n        fare.y = fare.y + 300 * süre\n"
                 "    eğer matematik.uzaklık(kedi.x, kedi.y, fare.x, fare.y) < 40:\n"
                 "        durum.metin = \"Yakalandın!\"\n        fare.git(500, 100)\n",
    },
    {
        "kimlik": "oyun_rekor", "unite": "Oyunlar", "baslik": "Rekoru sakla",
        "kitap": "Oyunda rekor",
        "anlatim": "Oyun kapanınca puan unutulur. Ama `kullan dosya` ile rekoru bir dosyaya saklarsan "
                   "oyunu yeniden açtığında rekor seni bekler! `dosya.var_mı(\"rekor\")` dosya varsa "
                   "doğrudur, `dosya.yükle(\"rekor\")` içindekini verir, `dosya.kaydet(\"rekor\", rekor)` "
                   "saklar.\n\n**Görev:** İki yere kod ekle: 1) Oyun "
                   "başlarken `rekor` dosyası varsa rekoru `dosya.yükle` ile al. 2) `oyun_bitti` komutunda "
                   "puan rekordan büyükse rekoru güncelle ve `dosya.kaydet` ile sakla.",
        "baslangic": "kullan oyun\nkullan dosya\n"
                     "oyun.ekran(\"Topu Yakala\", genişlik: 600, yükseklik: 400)\n"
                     "sepet = oyun.kare(300, 370, genişlik: 100, yükseklik: 20, renk: \"turuncu\")\n"
                     "top = oyun.daire(300, 0, yarıçap: 15, renk: \"sarı\")\npuan = 0\nrekor = 0\n"
                     "-- 1) Burada rekoru dosyadan yükle\n\n"
                     "tablo = oyun.yazı(\"Puan: 0\", 16, 12, boyut: 26)\n"
                     "komut oyun_bitti():\n    -- 2) Burada rekoru kaydet\n"
                     "    puan = 0\n    tablo.metin = \"Puan: 0  Rekor: {rekor}\"\n"
                     "komut her_kare(süre):\n    top.y = top.y + 200 * süre\n"
                     "    eğer oyun.tuş(\"sol\"):\n        sepet.x = sepet.x - 400 * süre\n"
                     "    eğer oyun.tuş(\"sağ\"):\n        sepet.x = sepet.x + 400 * süre\n"
                     "    eğer top.çarpıştı_mı(sepet):\n        puan = puan + 1\n"
                     "        tablo.metin = \"Puan: {puan}\"\n        top.git(rastgele(20, 580), 0)\n"
                     "    eğer top.y > 400:\n        top.git(rastgele(20, 580), 0)\n        oyun_bitti()\n",
        "kurallar": {"calistirma": False,
                     "kullanir": ["alan:dosya", "uye:var_mı", "uye:yükle", "uye:kaydet", "ad:rekor"]},
        "ipuclari": ["1) `eğer dosya.var_mı(\"rekor\"):` ve içine `rekor = dosya.yükle(\"rekor\")`.",
                     "2) `oyun_bitti`in başına `eğer puan > rekor:`; içine `rekor = puan` ve "
                     "`dosya.kaydet(\"rekor\", rekor)`."],
        "cozum": "kullan oyun\nkullan dosya\n"
                 "oyun.ekran(\"Topu Yakala\", genişlik: 600, yükseklik: 400)\n"
                 "sepet = oyun.kare(300, 370, genişlik: 100, yükseklik: 20, renk: \"turuncu\")\n"
                 "top = oyun.daire(300, 0, yarıçap: 15, renk: \"sarı\")\npuan = 0\nrekor = 0\n"
                 "eğer dosya.var_mı(\"rekor\"):\n    rekor = dosya.yükle(\"rekor\")\n\n"
                 "tablo = oyun.yazı(\"Puan: 0\", 16, 12, boyut: 26)\n"
                 "komut oyun_bitti():\n    eğer puan > rekor:\n        rekor = puan\n"
                 "        dosya.kaydet(\"rekor\", rekor)\n"
                 "    puan = 0\n    tablo.metin = \"Puan: 0  Rekor: {rekor}\"\n"
                 "komut her_kare(süre):\n    top.y = top.y + 200 * süre\n"
                 "    eğer oyun.tuş(\"sol\"):\n        sepet.x = sepet.x - 400 * süre\n"
                 "    eğer oyun.tuş(\"sağ\"):\n        sepet.x = sepet.x + 400 * süre\n"
                 "    eğer top.çarpıştı_mı(sepet):\n        puan = puan + 1\n"
                 "        tablo.metin = \"Puan: {puan}\"\n        top.git(rastgele(20, 580), 0)\n"
                 "    eğer top.y > 400:\n        top.git(rastgele(20, 580), 0)\n        oyun_bitti()\n",
    },
    # ------------------------------------------------------------- Python'a geçiş
    # "dil": "python" görevlerinin dosyası .py'dir ve Python olarak çalıştırılır;
    # "kullanir" Python ağacının düğüm adlarıyla ("If", "For", "FunctionDef", "Return")
    # ya da "cagri:print", "uye:append", "ad:yas" biçiminde yazılır.
    {
        "kimlik": "py_merhaba", "unite": "Python'a geçiş", "baslik": "Merhaba Python",
        "kitap": "TYD'den Python'a", "dil": "python",
        "anlatim": "Artık TYD'yi biliyorsun; sıra gerçek programcıların da kullandığı **Python**'da! "
                   "Bu dosya bir Python dosyası (`.py`). Üstteki `#` ile başlayan satırlar not "
                   "satırıdır, programın TYD hâlini gösterir.\n\n**Görev:** Önce \"Denetle\"ye bas "
                   "ve ne olduğuna bak. Sonra programı değiştir: `Merhaba Python!` 3 kez değil, "
                   "**5 kez** yazılsın.",
        "baslangic": "# TYD'de:\n#   3 kez tekrarla:\n#       yazdır \"Merhaba Python!\"\n#\n"
                     "# Python'da:\nfor i in range(3):\n    print(\"Merhaba Python!\")\n",
        "kurallar": {"cikti": ["Merhaba Python!"] * 5, "kullanir": ["For"],
                     "en_cok": {"print": 1}},
        "ipuclari": ["`range(3)` TYD'deki `3 kez`in Python'daki karşılığıdır.",
                     "Yalnızca sayıyı değiştir: `for i in range(5):`"],
        "cozum": "# TYD'de:\n#   5 kez tekrarla:\n#       yazdır \"Merhaba Python!\"\n#\n"
                 "# Python'da:\nfor i in range(5):\n    print(\"Merhaba Python!\")\n",
    },
    {
        "kimlik": "py_print", "unite": "Python'a geçiş", "baslik": "print ve değerler",
        "kitap": "TYD'den Python'a", "dil": "python",
        "anlatim": "TYD'deki `yazdır`, Python'da `print(...)` olur. Python'da yazdırılacak şeyler "
                   "**parantez içine** yazılır; virgülle ayrılanlar yine aralarında boşlukla yan "
                   "yana çıkar.\n\n**Görev:** `ad` ve `yas` değerlerini kullanarak ekrana "
                   "`Ece 9 yaşında` yazdır.",
        "baslangic": "# TYD'de:\n#   ad = \"Ece\"\n#   yaş = 9\n#   yazdır ad, yaş, \"yaşında\"\n#\n"
                     "# Python'da değerlere ad verirken Türkçe harf kullanmamak alışkanlıktır:\n"
                     "ad = \"Ece\"\nyas = 9\n",
        "kurallar": {"cikti": ["Ece 9 yaşında"],
                     "kullanir": ["cagri:print", "ad:ad", "ad:yas"]},
        "ipuclari": ["TYD'de `yazdır ad` → Python'da `print(ad)`.",
                     "`print(ad, yas, \"yaşında\")`"],
        "cozum": "ad = \"Ece\"\nyas = 9\nprint(ad, yas, \"yaşında\")\n",
    },
    {
        "kimlik": "py_if", "unite": "Python'a geçiş", "baslik": "if ve else",
        "kitap": "TYD'den Python'a", "dil": "python",
        "anlatim": "TYD'deki `eğer` Python'da `if`, `değilse` de `else` olur. Satırın sonundaki "
                   "iki nokta ve alt satırın 4 boşluk içeriden yazılması aynıdır.\n\n**Görev:** "
                   "`puan` 50 ya da üstüyse `Geçtin!`, değilse `Biraz daha çalış` yazdır. "
                   "TürKod programını farklı puanlarla da deneyecek!",
        "baslangic": "# TYD'de:\n#   eğer puan >= 50:\n#       yazdır \"Geçtin!\"\n#   değilse:\n"
                     "#       yazdır \"Biraz daha çalış\"\n#\n# Python'da:\npuan = 70\n",
        "kurallar": {"kullanir": ["If"],
                     "degistir": [({"puan": "70"}, ["Geçtin!"]), ({"puan": "50"}, ["Geçtin!"]),
                                  ({"puan": "30"}, ["Biraz daha çalış"]),
                                  ({"puan": "49"}, ["Biraz daha çalış"])]},
        "ipuclari": ["`eğer` → `if`, `değilse` → `else`, `yazdır` → `print(...)`.",
                     "`if puan >= 50:` ve altına 4 boşluk içeriden `print(\"Geçtin!\")`; sonra en "
                     "başa `else:`."],
        "cozum": "puan = 70\nif puan >= 50:\n    print(\"Geçtin!\")\nelse:\n"
                 "    print(\"Biraz daha çalış\")\n",
    },
    {
        "kimlik": "py_for", "unite": "Python'a geçiş", "baslik": "for döngüsü ve liste",
        "kitap": "TYD'den Python'a", "dil": "python",
        "anlatim": "Python'da liste köşeli parantezle yazılır: `[\"elma\", \"armut\"]`. TYD'deki "
                   "`içindeki her ... için` döngüsü Python'da `for ... in` olur; listenin `ekle` "
                   "komutu da `append`.\n\n**Görev:** Listeye `muz`u ekle, sonra her meyveyi "
                   "`Meyve: elma` biçiminde alt alta yazdır. Yalnızca **bir** `print` kullan!",
        "baslangic": "# TYD'de:\n#   meyveler = liste(\"elma\", \"armut\", \"kiraz\")\n"
                     "#   meyveler.ekle(\"muz\")\n#   meyveler içindeki her meyve için:\n"
                     "#       yazdır \"Meyve:\", meyve\n#\n# Python'da:\n"
                     "meyveler = [\"elma\", \"armut\", \"kiraz\"]\n",
        "kurallar": {"cikti": ["Meyve: elma", "Meyve: armut", "Meyve: kiraz", "Meyve: muz"],
                     "kullanir": ["For", "uye:append"], "en_cok": {"print": 1}},
        "ipuclari": ["`ekle` → `append`: `meyveler.append(\"muz\")`",
                     "`for meyve in meyveler:` ve altına 4 boşluk içeriden "
                     "`print(\"Meyve:\", meyve)`."],
        "cozum": "meyveler = [\"elma\", \"armut\", \"kiraz\"]\nmeyveler.append(\"muz\")\n"
                 "for meyve in meyveler:\n    print(\"Meyve:\", meyve)\n",
    },
    {
        "kimlik": "py_def", "unite": "Python'a geçiş", "baslik": "def ile kendi komutun",
        "kitap": "TYD'den Python'a", "dil": "python",
        "anlatim": "TYD'deki `komut` Python'da `def` olur, `ver` de `return`.\n\n**Görev:** "
                   "`kare(sayi)` komutunu Python'da yaz; sayının kendisiyle çarpımını versin. "
                   "Aşağıdaki iki satır `16` ve `49` yazmalı.",
        "baslangic": "# TYD'de:\n#   komut kare(sayı):\n#       ver sayı * sayı\n#\n"
                     "# Python'da komutunu buraya yaz:\n\n\nprint(kare(4))\nprint(kare(7))\n",
        "kurallar": {"cikti": ["16", "49"], "kullanir": ["FunctionDef", "Return"]},
        "ipuclari": ["`komut` → `def`, `ver` → `return`. `def kare(sayi):` ile başla.",
                     "İçine 4 boşluk içeriden `return sayi * sayi` yaz. Komut, kullanıldığı "
                     "satırlardan yukarıda olmalı."],
        "cozum": "def kare(sayi):\n    return sayi * sayi\n\n\nprint(kare(4))\nprint(kare(7))\n",
    },
    {
        "kimlik": "py_tamamla", "unite": "Python'a geçiş", "baslik": "Yarım programı tamamla",
        "kitap": "TYD'den Python'a", "dil": "python",
        "anlatim": "Son görev! Not ortalaması programının yarısı Python'a çevrildi. `sum` "
                   "TYD'deki `toplam`, `len` de `uzunluk` demektir.\n\n**Görev:** Programı "
                   "tamamla: ortalama 70 ya da üstüyse `Aferin!`, değilse `Biraz daha çalış` "
                   "yazsın. TürKod programı başka notlarla da deneyecek!",
        "baslangic": "# TYD'de:\n#   notlar = liste(70, 95, 82, 60)\n"
                     "#   ortalama = toplam(notlar) / uzunluk(notlar)\n"
                     "#   yazdır \"Ortalama:\", ortalama\n#   eğer ortalama >= 70:\n"
                     "#       yazdır \"Aferin!\"\n#   değilse:\n#       yazdır \"Biraz daha çalış\"\n"
                     "#\n# Python'da:\nnotlar = [70, 95, 82, 60]\n"
                     "ortalama = sum(notlar) / len(notlar)\nprint(\"Ortalama:\", ortalama)\n"
                     "# Şimdi eğer / değilse kısmını sen yaz:\n",
        "kurallar": {"kullanir": ["If"],
                     "degistir": [({"notlar": "[70, 95, 82, 60]"}, ["Ortalama: 76.75", "Aferin!"]),
                                  ({"notlar": "[40, 50, 60]"},
                                   ["Ortalama: 50.0", "Biraz daha çalış"]),
                                  ({"notlar": "[70, 70]"}, ["Ortalama: 70.0", "Aferin!"]),
                                  ({"notlar": "[69, 69]"}, ["Ortalama: 69.0", "Biraz daha çalış"])]},
        "ipuclari": ["`eğer ortalama >= 70:` → `if ortalama >= 70:`",
                     "`if` ve `else` en başta; içlerindeki `print` 4 boşluk içeride olmalı."],
        "cozum": "notlar = [70, 95, 82, 60]\nortalama = sum(notlar) / len(notlar)\n"
                 "print(\"Ortalama:\", ortalama)\nif ortalama >= 70:\n    print(\"Aferin!\")\n"
                 "else:\n    print(\"Biraz daha çalış\")\n",
    },
]

_SURE = 8  # bir çalıştırmanın en çok süresi (saniye)


def _python_mu(g):
    return g.get("dil") == "python"


def _uzanti(g):
    return ".py" if _python_mu(g) else ".tyd"


def _gorev(kimlik):
    for g in GOREVLER:
        if g["kimlik"] == kimlik:
            return g
    raise ValueError(f"\"{kimlik}\" diye bir görev yok.")


# --------------------------------------------------------------------- ilerleme
def klasor():
    k = os.path.join(platform_katmani.veri_klasoru(), "ogrenme")
    os.makedirs(k, exist_ok=True)
    return k


def _ilerleme_yolu():
    return os.path.join(klasor(), "ilerleme.json")


def ilerleme_oku():
    try:
        with open(_ilerleme_yolu(), encoding="utf-8") as f:
            v = json.load(f)
        if isinstance(v, dict):
            v.setdefault("tamam", [])
            v.setdefault("ipucu", {})
            return v
    except (OSError, ValueError):
        pass
    return {"tamam": [], "ipucu": {}}


def _ilerleme_yaz(v):
    gecici = _ilerleme_yolu() + ".tmp"
    with open(gecici, "w", encoding="utf-8") as f:
        json.dump(v, f, ensure_ascii=False, indent=1)
    os.replace(gecici, _ilerleme_yolu())


def _kitap_sayfasi(baslik):
    try:
        from .kodi_kilavuz import BOLUMLER
    except ImportError:  # pragma: no cover
        try:
            from kodi_kilavuz import BOLUMLER  # type: ignore
        except ImportError:
            return None
    for b in BOLUMLER:
        if b[0] == baslik:
            return b[3]
    return None


def liste():
    """Görevler (ünite sırasıyla), hangileri bitti, sıradaki görev."""
    il = ilerleme_oku()
    gorevler = [{"kimlik": g["kimlik"], "unite": g["unite"], "baslik": g["baslik"],
                 "tamam": g["kimlik"] in il["tamam"]} for g in GOREVLER]
    sonraki = next((g["kimlik"] for g in gorevler if not g["tamam"]), None)
    return {"gorevler": gorevler, "sonraki": sonraki,
            "tamam": sum(1 for g in gorevler if g["tamam"]), "toplam": len(gorevler)}


def gorev(kimlik):
    """Görevin anlatımı ve dosyası (yoksa başlangıç koduyla açılır)."""
    g = _gorev(kimlik)
    dosya = os.path.join(klasor(), kimlik + _uzanti(g))
    if not os.path.isfile(dosya):
        with open(dosya, "w", encoding="utf-8", newline="\n") as f:
            f.write(g["baslangic"])
    il = ilerleme_oku()
    acilan = int(il["ipucu"].get(kimlik, 0))
    sira = [x["kimlik"] for x in GOREVLER].index(kimlik)
    return {"kimlik": kimlik, "baslik": g["baslik"], "unite": g["unite"],
            "anlatim": g["anlatim"], "dosya": dosya, "tamam": kimlik in il["tamam"],
            "dil": g.get("dil", "tyd"),
            "ipuclari": g["ipuclari"][:acilan], "ipucu_kaldi": len(g["ipuclari"]) - acilan,
            "cozum": g["cozum"] if acilan > len(g["ipuclari"]) else None,
            "kitap": g.get("kitap"), "kitap_sayfa": _kitap_sayfasi(g.get("kitap")),
            "no": sira + 1, "toplam": len(GOREVLER),
            "sonraki": GOREVLER[sira + 1]["kimlik"] if sira + 1 < len(GOREVLER) else None}


def ipucu(kimlik):
    """Bir ipucu daha açar; ipuçları bitince çözümü açar."""
    g = _gorev(kimlik)
    il = ilerleme_oku()
    il["ipucu"][kimlik] = min(int(il["ipucu"].get(kimlik, 0)) + 1, len(g["ipuclari"]) + 1)
    _ilerleme_yaz(il)
    return gorev(kimlik)


def sifirla():
    _ilerleme_yaz({"tamam": [], "ipucu": {}})
    return liste()


# --------------------------------------------------------------------- denetim
def _dugumler(d):
    yield d
    cocuklar = list(getattr(d, "cocuklar", ()))
    if getattr(d, "tur", None) == "Bicimli":            # "Merhaba {ad}": süslü parantezin içi de sayılır
        cocuklar += d.parcalar
    for c in cocuklar:
        if hasattr(c, "tur"):
            yield from _dugumler(c)


def _yazi_degeri(d):
    return d.deger if d is not None and getattr(d, "tur", None) == "Yazi" else None


def _yapi_eksikleri(agac, bilgi, kurallar):
    """Koddaki yapılar: eksik olanların Türkçe açıklamaları."""
    hepsi = list(_dugumler(agac))
    turler = {}
    for d in hepsi:
        turler[d.tur] = turler.get(d.tur, 0) + 1
    eksik = []
    anlat = {
        "Tekrar": "`kez tekrarla` döngüsü", "Her": "`içindeki her ... için` döngüsü",
        "Iken": "`iken` döngüsü", "Eger": "`eğer`", "Islev": "kendi komutun (`komut`)",
        "Dondur": "`ver`", "Hesapla": "`hesapla`", "EkranEger": "pencerenin içinde `eğer`",
        "Pencere": "`pencere`", "Olay": "`tıklanınca:` bloğu",
        "Bicimli": "yazının içinde süslü parantezle değer (`\"{ad}\"`)", "Sozluk": "`sözlük(...)`",
        "TurTanim": "kendi türün (`tür`)", "Dene": "`dene:` ve `olmazsa:`",
        "Test": "bir `test` bloğu", "Dogrula": "`doğrula`",
        "Zamanlayici": "pencerede zamanlayıcı (`her 1 saniyede:`)",
    }
    for k in kurallar.get("kullanir", ()):
        tur, _, deger = k.partition(":")
        if tur == "Sabit":
            if not any(d.tur == "Atama" and d.alan.get("sabit") for d in hepsi):
                eksik.append("Kodda bir `sabit` kullanılmalı: `sabit AD = değer`.")
        elif tur == "zaman_eger":
            if not any(d.tur == "EkranEger" and any(x.tur == "Zamanlayici" for x in _dugumler(d))
                       for d in hepsi):
                eksik.append("Zamanlayıcı durdurulabilmeli: onu pencerenin içinde bir `eğer` "
                             "bloğuna koy (`eğer çalışıyor:`).")
        elif tur == "test_eder":
            if turler.get("Test") and turler.get("Dogrula") and not _test_eder_mi(hepsi, bilgi, deger):
                eksik.append(f"Testin `{deger}` komutunu denemiyor: `doğrula {deger}(3) = 6` gibi yaz.")
        elif tur == "yazi":
            if not any(d.tur == "Yazi" and d.deger == deger for d in hepsi):
                eksik.append(f"Kodda \"{deger}\" yazısı geçmeli.")
        elif tur in anlat:
            if not turler.get(tur):
                eksik.append(f"Kodda {anlat[tur]} kullanılmalı.")
        elif tur == "op":
            if not any(d.tur == "Ikili" and d.op == deger for d in hepsi):
                if any(d.tur == "Yazi" and re.search(rf"\d\s*{re.escape(deger)}\s*\d", str(d.deger))
                       for d in hepsi):
                    eksik.append(f"`{deger}` işlemi tırnağın içinde kalmış; tırnağın dışına çıkar ki "
                                 "bilgisayar hesaplasın.")
                else:
                    eksik.append(f"Kodda `{deger}` işlemi kullanılmalı.")
        elif tur == "ad":
            if not any(d.tur == "Ad" and d.ad == deger for d in hepsi
                       if not (d.tur == "Ad" and _atama_hedefi(hepsi, d))):
                eksik.append(f"`{deger}` değerini kullanmalısın.")
        elif tur == "uye":
            if not any(d.tur == "Uye" and d.ad == deger for d in hepsi):
                ozellik = deger in ("metin", "x", "y", "renk", "görünür")  # çağrılmayan özellikler
                eksik.append(f"Kodda `.{deger}{'' if ozellik else '(...)'}` kullanılmalı.")
        elif tur == "alan":
            if not any(a[1].alan_adi == deger for a in bilgi.alanlar):
                eksik.append(f"Kodun başında `kullan {deger}` olmalı.")
        elif tur == "komut":
            if deger not in bilgi.islevler:
                eksik.append(f"`komut {deger}(...):` yazmalısın.")
        elif tur == "baslik":
            if not any(d.tur == "Pencere" and _yazi_degeri(d.baslik) == deger for d in hepsi):
                eksik.append(f"Pencerenin başlığı \"{deger}\" olmalı: `pencere \"{deger}\":`")
        elif tur == "oge":
            ad, _, metin = deger.partition(":")
            if not any(d.tur == "Oge" and d.ad == ad
                       and (not metin or _yazi_degeri(d.deger) == metin) for d in hepsi):
                eksik.append(f"Pencerede `{ad} \"{metin}\"` olmalı." if metin
                             else f"Pencerede bir `{ad}` olmalı.")
    for tur, en_cok in kurallar.get("en_cok", {}).items():
        if turler.get(tur, 0) > en_cok:
            ad = {"Yazdir": "`yazdır`"}.get(tur, tur)
            eksik.append(f"En çok {en_cok} {ad} satırı kullanabilirsin; döngüyle dene.")
    return eksik


def _test_eder_mi(hepsi, bilgi, komut):
    """Bir test bloğu komutu (kendi yazdığı başka bir komutla da olabilir) kullanıyor ve bir
    `doğrula` yalnızca sabit değerlere değil, bir hesaba bakıyor mu?"""
    for t in hepsi:
        if t.tur != "Test":
            continue
        ici = list(_dugumler(t))
        if any(d.tur == "Ad" and (d.ad == komut or d.ad in bilgi.islevler) for d in ici) \
                and any(x.tur == "Ad" for d in ici if d.tur == "Dogrula" for x in _dugumler(d)):
            return True
    return False


def _atama_hedefi(hepsi, ad_dugumu):
    return any(d.tur == "Atama" and d.hedef is ad_dugumu for d in hepsi)


def _cozumle(kod):
    """(ağaç, bilgi, teşhisler): editörün yazarken gösterdiği teşhislerin aynısı."""
    try:
        from .diller.tyd_dili import _cozumle_denetle
    except ImportError:  # pragma: no cover
        from diller.tyd_dili import _cozumle_denetle  # type: ignore
    return _cozumle_denetle(kod)


def _calistir(kod, girdi="", uzanti=".tyd"):
    """Kodu TürKod'un çalıştırma yoluyla ayrı süreçte çalıştırır: (çıktı satırları, hata).
    Dil uzantıdan seçilir (.tyd TYD, .py Python; calistirici.Hazirlik)."""
    try:
        from . import calistirici
    except ImportError:  # pragma: no cover
        import calistirici  # type: ignore
    dizin = tempfile.mkdtemp(prefix="turkod_ogrenme_")
    try:
        yol = os.path.join(dizin, "gorev" + uzanti)
        with open(yol, "w", encoding="utf-8", newline="\n") as f:
            f.write(kod)
        h = calistirici.Hazirlik(yol)
        if not h.hazirla():
            return [], " ".join(h.hatalar)
        try:
            r = subprocess.run(h.komut, cwd=h.cwd, input=girdi, capture_output=True,
                               encoding="utf-8", errors="replace", timeout=_SURE,
                               env=calistirici._ortam(),
                               **platform_katmani.gizli_surec_ayarlari())
        except subprocess.TimeoutExpired:
            dongu = "while" if uzanti == ".py" else "iken"
            return [], ("Program çok uzun sürdü; bitmeyen bir döngü olabilir mi? "
                        f"(`{dongu}` koşulu hiç yanlış olmuyor olabilir.)")
        finally:
            h.temizle()
        satirlar = r.stdout.replace("\r\n", "\n").split("\n")
        while satirlar and not satirlar[-1].strip():
            satirlar.pop()
        if "[HATA]" in r.stdout or (r.returncode != 0 and r.stderr.strip()):
            bas = next((i for i, s in enumerate(satirlar) if s.startswith("=====")), len(satirlar))
            hata = _hata_ozeti(satirlar[bas:] or r.stderr.splitlines())
            return satirlar[:bas], hata
        return [s.rstrip() for s in satirlar], None
    finally:
        shutil.rmtree(dizin, ignore_errors=True)


# Pencere ve oyun görevlerini denerken programın kullanabileceği hazır kitaplıklar: oyun ve dosya
# taklittir, ötekiler yalnızca hesap yapar. Başka bir kullan (Python, internet, kendi dosyan ...)
# gerçek dosyalara ya da internete dokunabilir; o program denenmez.
_DENEME_IZINLI = ("oyun", "dosya", "matematik", "tarih")


def _denenmez(bilgi):
    """Programın denenmesine engel olan `kullan` satırı; yoksa ""."""
    for _ad, d in bilgi.alanlar:
        if d.python is not None or d.alan_adi not in _DENEME_IZINLI:
            return f"kullan python \"{d.python}\"" if d.python is not None else f"kullan {d.alan_adi}"
    return f"kullan \"{bilgi.moduller[0][1]}\"" if bilgi.moduller else ""


def _dene(kimlik, kod, agac, bilgi):
    """Pencere / oyun görevini pencere açmadan dener (tyd/kitaplik/gorev_deneme.py): düğmelere
    basılır, tuşlar basılı tutulur, kareler ilerletilir. "Testler" görevinde test blokları
    çalışır. Bulunan sorun, sorun yoksa None, program denenemiyorsa ""."""
    try:
        from . import calistirici
        from .diller import tyd_dili
    except ImportError:  # pragma: no cover
        import calistirici  # type: ignore
        from diller import tyd_dili  # type: ignore
    python_exe = calistirici.python_exe_bul()
    if not python_exe or _denenmez(bilgi):
        return ""
    testler = kimlik == "test"
    dizin = tempfile.mkdtemp(prefix="turkod_ogrenme_")
    try:
        shutil.copyfile(tyd_dili._CALISMA, os.path.join(dizin, "_tyd_calisma.py"))
        for kaynak, hedef in (("standart.py", "_tyd_standart.py"), ("gorev_deneme.py", "gorev_deneme.py")):
            shutil.copyfile(os.path.join(tyd_dili._KITAPLIK, kaynak), os.path.join(dizin, hedef))
        if testler:
            python = "import _tyd_calisma\n" + tyd_dili._test_hazirla(kod, agac, bilgi, None, dizin)[0]
        else:
            python = tyd_dili._derle(kod, None, dizin, set(), [])
        with open(os.path.join(dizin, "program.py"), "w", encoding="utf-8", newline="\n") as f:
            f.write(python)
        komut = ["program.py"] if testler else ["gorev_deneme.py", kimlik]
        ortam = calistirici._ortam()
        if testler:
            ortam["TYD_TEST"] = "1"
        try:
            r = subprocess.run([python_exe, "-X", "utf8", *komut], cwd=dizin, capture_output=True,
                               stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace",
                               timeout=_SURE, env=ortam, **platform_katmani.gizli_surec_ayarlari())
        except subprocess.TimeoutExpired:
            return ("Program çok uzun sürdü; bitmeyen bir döngü olabilir mi? "
                    "(`iken` koşulu hiç yanlış olmuyor olabilir.)")
        if testler:
            if r.returncode == 0:
                return None
            satirlar = [s.strip(" │✗") for s in r.stdout.splitlines()]
            neden = next((s for s in satirlar if "Beklenen" in s), "")
            return f"Testini çalıştırdım, geçmedi. {neden}".strip()
        sonuc = json.loads(r.stdout.strip().splitlines()[-1])
        return "" if "denenemedi" in sonuc else sonuc["sorun"]
    except Exception:  # noqa: BLE001 - deneme yapılamadıysa görev yalnızca yapısıyla denetlenir
        return ""
    finally:
        shutil.rmtree(dizin, ignore_errors=True)


def _hata_ozeti(satirlar):
    satir = aciklama = None
    for s in satirlar:
        if s.startswith("Satır Numarası:"):
            satir = s.split(":", 1)[1].strip()
        elif s.startswith("Açıklama:"):
            aciklama = s.split(":", 1)[1].strip()
    if aciklama:
        return f"{satir}. satırda hata: {aciklama}" if satir and satir != "?" else aciklama
    return " ".join(s for s in satirlar if s.strip() and not s.startswith("====="))[:400]


def _degistir(kod, degerler):
    """İlk `ad = ...` satırındaki değeri değiştirir (görevi farklı değerlerle denemek için)."""
    for ad, deger in degerler.items():
        kod, n = re.subn(rf"(?m)^({re.escape(ad)}\s*=\s*).*$",
                         lambda m, d=deger: m.group(1) + d, kod, count=1)
        if not n:
            return None
    return kod


def _sonradan_degisiyor(kod, ad):
    """notlar = liste(), sonra notlar.ekle(70): ilk satırı değiştirip denemek doğru programı yanlış gösterir."""
    a = re.escape(ad)
    return len(re.findall(rf"(?m)^{a}\s*=(?!=)", kod)) > 1 or bool(
        re.search(rf"(?<![\w.]){a}\.(?:ekle|ekle_başa|çıkar|koy|sırala|ters)\(", kod))


def denetle(kimlik, kod, kaydet=True):
    """Görevi denetler. {"basarili", "ileti", "ayrinti": [..], "cikti": [..]}"""
    g = _gorev(kimlik)
    k = g["kurallar"]
    if not kod.strip():
        return {"basarili": False, "ileti": "Daha bir şey yazmadın. Haydi başla!",
                "ayrinti": [], "cikti": []}
    if _python_mu(g):
        return _denetle_python(kimlik, kod, k, kaydet)
    agac, bilgi, teshisler = _cozumle(kod)
    hatalar = [t for t in teshisler if t.onem == "hata"]
    if hatalar:
        h = hatalar[0]
        return {"basarili": False, "ileti": "Kodda bir yanlış var; önce onu düzeltelim.",
                "ayrinti": [f"{h.satir}. satır: {' '.join([h.ileti] + list(h.notlar))}"],
                "cikti": []}
    eksik = _yapi_eksikleri(agac, bilgi, k)
    yol_eksikleri = _yapi_eksikleri(agac, bilgi, {"kullanir": k.get("davranis", ())})
    cikti = []
    izin = set(k.get("izin", ()))
    if k.get("calistirma", True) and (bilgi.pencereler or bilgi.oyun or bilgi.moduller
                                       or any(d.alan_adi not in izin for _a, d in bilgi.alanlar)):
        # Pencere / oyun açılmasın, internete çıkılmasın: bu görev yalnızca yazdırır.
        izinli = ", ".join(f"`kullan {a}`" for a in sorted(izin))
        return {"basarili": False,
                "ileti": "Bu görevde pencere, oyun ya da başka bir `kullan` gerekmiyor." if izin
                else "Bu görevde pencere, oyun ya da `kullan` gerekmiyor.",
                "ayrinti": [f"Yalnızca {izinli} ve `yazdır` yeter." if izin
                            else "Yalnızca `yazdır` ile ekrana yazan bir program yeter."], "cikti": []}
    if k.get("calistirma", True) and "dosya" in izin:
        sorun = _dosya_sorunu(agac, bilgi)
        if sorun:
            return {"basarili": False, "ileti": "Bu görevde dosyayla yalnızca küçük bir iş yapıyoruz.",
                    "ayrinti": [sorun], "cikti": []}
    if k.get("calistirma", True):
        cikti, hatali = _calistir_ve_karsilastir(kod, k, eksik, ".tyd")
        if hatali:
            hatali["ayrinti"] = _supheler(teshisler) + hatali["ayrinti"]
            return hatali
    denenemedi = False
    if all(e in yol_eksikleri for e in eksik) and (kimlik == "test" or not k.get("calistirma", True)):
        sorun = _dene(kimlik, kod, agac, bilgi)
        denenemedi = sorun == ""
        # İstenen oluyorsa hangi yolla yapıldığına bakılmaz.
        eksik = [] if sorun is None else [sorun] + eksik if sorun else eksik
    elif eksik:
        eksik = _supheler(teshisler) + eksik
    sonuc = _sonuclandir(kimlik, eksik, cikti, kaydet)
    if denenemedi and sonuc["basarili"]:
        satir = _denenmez(bilgi)
        neden = (f"`{satir}` satırı bu görevde gerekmiyor; dosyalarına ya da internete dokunmasın diye "
                 "programını burada çalıştırmadım." if satir else "onu buradan deneyemedim.")
        sonuc["ayrinti"] = [f"Programının yapısı tamam ama {neden} Önizlemede dene: görevde istenen "
                            "oluyor mu?"]
    return sonuc


def _supheler(teshisler):
    """Program çalışsa da yanlışın asıl nedeni olabilecekler (ör. Sayı / sayı, ver ya da parantez
    unutulmuş, sayıyla karşılaştırılan girdi, sonucu kullanılmayan hesap)."""
    return [f"{t.satir}. satır: {' '.join([t.ileti] + list(t.notlar))}" for t in teshisler
            if t.kod in ("TYD0906", "TYD0907", "TYD0908", "TYD0910", "TYD0911", "TYD0912", "TYD0913",
                         "TYD0970", "TYD0971", "TYD0972")]


_DOSYA_IZINLI = ("kaydet", "yükle", "var_mı", "oku", "yaz", "ekle", "satırlar")


def _dosya_sorunu(agac, bilgi):
    """Dosya görevinde program yalnızca geçici görev klasöründeki dosyalara dokunabilir:
    dosya adı tırnak içinde ve klasörsüz yazılır, silme / klasör işleri yoktur."""
    adlar = {a for a, d in bilgi.alanlar if d.alan_adi == "dosya"}
    hepsi = [d for d in _dugumler(agac) if hasattr(d, "alan")]
    cagrilan = set()
    for d in hepsi:
        if d.tur != "Cagri" or d.hedef.tur != "Uye" or d.hedef.nesne.tur != "Ad" \
                or d.hedef.nesne.ad not in adlar:
            continue
        uye = d.hedef.ad
        if uye not in _DOSYA_IZINLI:
            return f"Bu görevde `dosya.{uye}` kullanılmaz; `dosya.kaydet` ve `dosya.yükle` yeter."
        ilk = d.argumanlar[0] if d.argumanlar else None
        if ilk is None or ilk.tur != "Yazi" or not ilk.deger or ilk.deger.startswith(".") \
                or any(c in ilk.deger for c in "/\\:"):
            return "Dosyanın adını tırnak içinde ve klasörsüz yaz: `\"puanlar\"` gibi."
        cagrilan.add(id(d.hedef.nesne))
    if any(d.tur == "Ad" and d.ad in adlar and id(d) not in cagrilan for d in hepsi):
        return "`dosya`yı yalnızca `dosya.kaydet(...)` ya da `dosya.yükle(...)` diye kullan."
    return None


def _cevaplarla_dene(kod, cevaplar, eksik, uzanti):
    """Soru soran görev: program sorulara verilen cevaplarla çalıştırılır."""
    cikti = []
    for girdiler, beklenen in cevaplar:
        cikti, hata = _calistir(kod, "\n".join(girdiler) + "\n", uzanti)
        ne = " ve ".join(f"\"{g}\"" for g in girdiler)
        if hata:
            return cikti, {"basarili": False, "ileti": "Program çalışırken bir sorun çıktı.",
                           "ayrinti": [f"Sorulara {ne} diye cevap verdim. {hata}"], "cikti": cikti}
        if not any(beklenen in s for s in cikti):
            eksik.insert(0, f"Sorulara {ne} diye cevap verdim; `{beklenen}` yazmalıydı, ekranda "
                            f"{_satirlar(cikti)} yazdı.")
            break
    return cikti, None


def _calistir_ve_karsilastir(kod, k, eksik, uzanti):
    """Kodu çalıştırıp çıktıyı kurallarla karşılaştırır; farkları `eksik`e ekler.
    (çıktı, program hatayla biterse denetim sonucu ya da None)"""
    if "cevaplar" in k:
        return _cevaplarla_dene(kod, k["cevaplar"], eksik, uzanti)
    cikti, hata = _calistir(kod, uzanti=uzanti)
    if hata:
        return cikti, {"basarili": False, "ileti": "Program çalışırken bir sorun çıktı.",
                       "ayrinti": [hata], "cikti": cikti}
    if "cikti" in k and cikti != k["cikti"]:
        eksik.insert(0, _cikti_farki(k["cikti"], cikti))
    for parca in k.get("icerir", ()):
        if not any(parca in s for s in cikti):
            eksik.insert(0, f"Çıktıda \"{parca}\" görünmeli.")
    # Çıktısı zaten yanlış olan program sınır değerleriyle ayrıca denenmez.
    sinirlar = () if eksik else k.get("degistir_varsa", ())
    for degerler, beklenen in (*k.get("degistir", ()), *sinirlar):
        deneme = _degistir(kod, degerler)
        ad, deger = next(iter(degerler.items()))
        if sinirlar and (deneme is None or _sonradan_degisiyor(kod, ad)):
            break
        if deneme is None:
            eksik.insert(0, f"Kodda `{ad} = ...` satırı kalmalı; TürKod onu değiştirip deniyor.")
            break
        c2, h2 = _calistir(deneme, uzanti=uzanti)
        if h2 and sinirlar:
            break
        if h2 or c2 != beklenen:
            yazim = "" if h2 or len(c2) != len(beklenen) else next(
                (y for b, c in zip(beklenen, c2) if (y := _yazim_farki(b, c))), "")
            eksik.insert(0, f"{ad} {deger} olunca çıktı {_satirlar(beklenen)} olmalıydı, "
                            f"{_satirlar(c2) if not h2 else 'hata'} oldu.{' ' + yazim if yazim else ''}")
            break
    return cikti, None


def _sonuclandir(kimlik, eksik, cikti, kaydet):
    if eksik:
        return {"basarili": False, "ileti": "Az kaldı! Şunlara bir bak:", "ayrinti": eksik,
                "cikti": cikti}
    if kaydet:
        il = ilerleme_oku()
        if kimlik not in il["tamam"]:
            il["tamam"].append(kimlik)
            _ilerleme_yaz(il)
    return {"basarili": True, "ileti": "Harika, görev tamam!", "ayrinti": [], "cikti": cikti}


# Python görevlerinde aranan yapılar ve TYD karşılıkları (eksikse anlatılır).
_PY_YAPILAR = {
    "If": "`if` (TYD'de `eğer`)",
    "For": "`for ... in` döngüsü (TYD'de `içindeki her ... için`)",
    "While": "`while` döngüsü (TYD'de `iken`)",
    "FunctionDef": "kendi komutun: `def` (TYD'de `komut`)",
    "Return": "`return` (TYD'de `ver`)",
    "ClassDef": "kendi türün: `class` (TYD'de `tür`)",
    "Try": "`try:` ve `except:` (TYD'de `dene:` ve `olmazsa:`)",
}


def _py_yapi_eksikleri(agac, kurallar):
    hepsi = list(ast.walk(agac))
    turler = {}
    cagrilar = {}
    for d in hepsi:
        turler[type(d).__name__] = turler.get(type(d).__name__, 0) + 1
        if isinstance(d, ast.Call) and isinstance(d.func, ast.Name):
            cagrilar[d.func.id] = cagrilar.get(d.func.id, 0) + 1
    eksik = []
    for kural in kurallar.get("kullanir", ()):
        tur, _, deger = kural.partition(":")
        if tur in _PY_YAPILAR:
            if not turler.get(tur):
                eksik.append(f"Kodda {_PY_YAPILAR[tur]} kullanılmalı.")
        elif tur == "cagri":
            if not cagrilar.get(deger):
                eksik.append(f"Kodda `{deger}(...)` kullanılmalı.")
        elif tur == "uye":
            if not any(isinstance(d, ast.Attribute) and d.attr == deger for d in hepsi):
                eksik.append(f"Kodda `.{deger}(...)` kullanılmalı.")
        elif tur == "ad":
            if not any(isinstance(d, ast.Name) and d.id == deger
                       and isinstance(d.ctx, ast.Load) for d in hepsi):
                eksik.append(f"`{deger}` değerini kullanmalısın.")
    for ad, en_cok in kurallar.get("en_cok", {}).items():
        if cagrilar.get(ad, 0) > en_cok:
            eksik.append(f"En çok {en_cok} `{ad}` satırı kullanabilirsin; döngüyle dene.")
    return eksik


def _denetle_python(kimlik, kod, k, kaydet):
    """Python görevi: Python olarak denetlenir ve çalıştırılır (TürKod'un .py yolu)."""
    try:
        agac = ast.parse(kod)
    except SyntaxError:
        try:
            from .diller.python_dili import dogrula
        except ImportError:  # pragma: no cover
            from diller.python_dili import dogrula  # type: ignore
        h = dogrula(kod).hatalar[0]
        return {"basarili": False, "ileti": "Kodda bir yanlış var; önce onu düzeltelim.",
                "ayrinti": [f"{h.satir}. satır: {h.mesaj}" if h.satir else h.mesaj],
                "cikti": []}
    if any(isinstance(d, (ast.Import, ast.ImportFrom)) for d in ast.walk(agac)):
        # Pencere açılmasın, internete çıkılmasın: bu görevler yalnızca yazdırır.
        return {"basarili": False, "ileti": "Bu görevde `import` gerekmiyor.",
                "ayrinti": ["Yalnızca `print` ile ekrana yazan bir program yeter."], "cikti": []}
    eksik = _py_yapi_eksikleri(agac, k)
    cikti, hatali = _calistir_ve_karsilastir(kod, k, eksik, ".py")
    if hatali:
        return hatali
    return _sonuclandir(kimlik, eksik, cikti, kaydet)


def _satirlar(lst):
    if not lst:
        return "boş"
    return " / ".join(f"\"{s}\"" for s in lst)


def _sade(metin):
    """Büyük/küçük harf, boşluk ve noktalama farkı gözetmeden karşılaştırma için."""
    metin = metin.replace("I", "ı").replace("İ", "i").lower()
    return "".join(c for c in metin if c.isalnum())


def _harfsiz(metin):
    """Türkçe harfler de ASCII'ye indirilmiş: İyi / Iyi, Üzgünüm / Uzgunum aynı sayılır."""
    return _sade(metin).translate(str.maketrans("çğıöşüâîû", "cgiosuaiu"))


def _yazim_farki(beklenen, yazilan):
    """İki yazı yalnızca birkaç harf ya da işaretle ayrılıyorsa farkın yeri; değilse ""."""
    if beklenen == yazilan:
        return ""
    ayni = _harfsiz(beklenen) == _harfsiz(yazilan)
    b, y = beklenen.split(), yazilan.split()
    if len(b) != len(y):
        return "Neredeyse oldu: boşluklara dikkat et." if ayni else ""
    farkli = [(x, z) for x, z in zip(b, y) if x != z]
    if not ayni and (len(farkli) != 1 or not _tek_harf(*farkli[0])):
        return ""
    if not farkli:
        return "Neredeyse oldu: fazladan boşluk var."
    x, z = farkli[0]
    if len(x) == len(z):
        i = next(i for i in range(len(x)) if x[i] != z[i])
        return f"Neredeyse oldu, yalnızca bir harf farklı: \"{z}\" sözcüğünde {z[i]} yerine {x[i]} yaz." \
            if sum(p != q for p, q in zip(x, z)) == 1 else f"Neredeyse oldu: \"{z}\" yerine \"{x}\" yaz."
    return f"Neredeyse oldu: \"{z}\" yerine \"{x}\" yaz."


def _tek_harf(a, b):
    """Uzunca iki sözcük en çok bir harfle (ya da yer değiştirmiş iki harfle) ayrılıyor."""
    try:
        from .tyd.turkce import mesafe
    except ImportError:  # pragma: no cover
        from tyd.turkce import mesafe  # type: ignore
    return min(len(a), len(b)) >= 4 and mesafe(a, b) <= 1 and not any(c.isdigit() for c in a + b)


def _cikti_farki(beklenen, cikti):
    if not cikti:
        return f"Program hiçbir şey yazdırmadı; {_satirlar(beklenen)} yazmalı."
    if len(cikti) != len(beklenen):
        return (f"Çıktı {len(beklenen)} satır olmalı, senin programın {len(cikti)} satır yazdı: "
                f"{_satirlar(cikti[:6])}{' ...' if len(cikti) > 6 else ''}")
    for b, c in zip(beklenen, cikti):
        if b != c:
            if _sade(b) == _sade(c):
                return f"Neredeyse! \"{c}\" yerine tam olarak \"{b}\" olmalı (büyük harfe, boşluklara ve işaretlere dikkat)."
            yazim = _yazim_farki(b, c)
            if yazim:
                return f"{yazim} Çıktı tam olarak \"{b}\" olmalı."
            return f"Çıktıda \"{c}\" yerine \"{b}\" olmalı."
    return "Çıktı beklenenden farklı."
