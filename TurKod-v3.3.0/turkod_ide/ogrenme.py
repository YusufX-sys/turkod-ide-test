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
#             "Hesapla", "EkranEger", "Pencere", "Olay") ya da "op:*", "uye:ekle", "alan:oyun",
#             "komut:her_kare", "oge:düğme:Artır", "baslik:Sayaç"
#   en_cok: {"Yazdir": 1} gibi en çok sayılar      degistir: [({ad: değer}, [çıktı]), ...]
#   calistirma: False → yalnızca yapı denetlenir (pencere, oyun)
GOREVLER = [
    # ------------------------------------------------------------- İlk adımlar
    {
        "kimlik": "merhaba", "unite": "İlk adımlar", "baslik": "Merhaba Dünya",
        "kitap": "İlk TYD programın",
        "anlatim": "Her programcının ilk işi dünyaya merhaba demektir! `yazdır` komutu "
                   "ekrana bir şey yazar.\n\n**Görev:** Ekrana tam olarak `Merhaba Dünya!` yazdır.",
        "baslangic": "-- İlk programım: aşağıya yaz\n",
        "kurallar": {"cikti": ["Merhaba Dünya!"]},
        "ipuclari": ["`yazdır` komutunu kullan.",
                     "Yazılar çift tırnak içinde olur: `\"Merhaba Dünya!\"`"],
        "cozum": "yazdır \"Merhaba Dünya!\"\n",
    },
    {
        "kimlik": "carpim", "unite": "İlk adımlar", "baslik": "Bilgisayar hesap yapsın",
        "kitap": "İlk TYD programın",
        "anlatim": "`yazdır` virgülle ayrılmış birkaç şeyi yan yana yazar; hesapları da "
                   "kendisi yapar.\n\n**Görev:** Ekrana `10 x 7 = 70` yazdır. Ama 70'i sen "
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
    # ------------------------------------------------------------- Kararlar
    {
        "kimlik": "sicaklik", "unite": "Kararlar", "baslik": "Hava nasıl?",
        "kitap": "Karar vermek: eğer",
        "anlatim": "`eğer` bir soru sorar; cevap doğruysa altındaki satırlar çalışır, "
                   "değilse `değilse:` bloğu.\n\n**Görev:** `sıcaklık` 30'dan büyükse "
                   "`Çok sıcak!`, değilse `Güzel hava` yazdır. TürKod programını farklı "
                   "sıcaklıklarla da deneyecek!",
        "baslangic": "sıcaklık = 35\n",
        "kurallar": {"kullanir": ["Eger"],
                     "degistir": [({"sıcaklık": "35"}, ["Çok sıcak!"]),
                                  ({"sıcaklık": "20"}, ["Güzel hava"]),
                                  ({"sıcaklık": "30"}, ["Güzel hava"])]},
        "ipuclari": ["`eğer sıcaklık > 30:` ile başla; alt satırı 4 boşluk içeriden yaz.",
                     "Sonra en başa `değilse:` yaz ve altına öbür cevabı."],
        "cozum": "sıcaklık = 35\neğer sıcaklık > 30:\n    yazdır \"Çok sıcak!\"\ndeğilse:\n"
                 "    yazdır \"Güzel hava\"\n",
    },
    {
        "kimlik": "karne", "unite": "Kararlar", "baslik": "Karne notu",
        "kitap": "Karar vermek: eğer",
        "anlatim": "Birden çok seçenek varsa `değilse eğer` kullanırsın.\n\n**Görev:** `puan` "
                   "90 ya da üstüyse `Pekiyi`, 70 ya da üstüyse `İyi`, değilse `Çalışmalısın` yazdır.",
        "baslangic": "puan = 85\n",
        "kurallar": {"kullanir": ["Eger"],
                     "degistir": [({"puan": "95"}, ["Pekiyi"]), ({"puan": "90"}, ["Pekiyi"]),
                                  ({"puan": "85"}, ["İyi"]), ({"puan": "70"}, ["İyi"]),
                                  ({"puan": "40"}, ["Çalışmalısın"])]},
        "ipuclari": ["\"Ya da üstü\" demek `>=` demektir: `puan >= 90`.",
                     "Sıra önemli: önce `eğer puan >= 90:`, sonra `değilse eğer puan >= 70:`, "
                     "en son `değilse:`."],
        "cozum": "puan = 85\neğer puan >= 90:\n    yazdır \"Pekiyi\"\ndeğilse eğer puan >= 70:\n"
                 "    yazdır \"İyi\"\ndeğilse:\n    yazdır \"Çalışmalısın\"\n",
    },
    {
        "kimlik": "kulup", "unite": "Kararlar", "baslik": "Çocuk kulübü",
        "kitap": "Karar vermek: eğer",
        "anlatim": "`ve` iki soruyu birleştirir: ikisi de doğruysa sonuç doğrudur.\n\n"
                   "**Görev:** `yaş` 7 ile 12 arasındaysa (7 ve 12 de olur) "
                   "`Kulübe hoş geldin!`, değilse `Üzgünüm` yazdır.",
        "baslangic": "yaş = 9\n",
        "kurallar": {"kullanir": ["Eger", "op:ve"],
                     "degistir": [({"yaş": "9"}, ["Kulübe hoş geldin!"]),
                                  ({"yaş": "7"}, ["Kulübe hoş geldin!"]),
                                  ({"yaş": "12"}, ["Kulübe hoş geldin!"]),
                                  ({"yaş": "13"}, ["Üzgünüm"]), ({"yaş": "5"}, ["Üzgünüm"])]},
        "ipuclari": ["İki soru: `yaş >= 7` ve `yaş <= 12`.",
                     "`eğer yaş >= 7 ve yaş <= 12:`"],
        "cozum": "yaş = 9\neğer yaş >= 7 ve yaş <= 12:\n    yazdır \"Kulübe hoş geldin!\"\n"
                 "değilse:\n    yazdır \"Üzgünüm\"\n",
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
                   "her birine sırayla bakar. `%` bölümden kalanı verir: `7 % 2` 1'dir.\n\n"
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
        "anlatim": "`iken` bir şey doğru olduğu sürece tekrarlar.\n\n**Görev:** `sayı = 1` ile "
                   "başla; sayı 1000 ya da daha küçük olduğu sürece onu 3 ile çarp. Döngü bitince "
                   "sayıyı yazdır.",
        "baslangic": "sayı = 1\n",
        "kurallar": {"cikti": ["2187"], "kullanir": ["Iken"]},
        "ipuclari": ["`sayı <= 1000 iken:`",
                     "Döngünün içinde `sayı = sayı * 3`; `yazdır sayı` döngünün dışında (başta) olsun."],
        "cozum": "sayı = 1\nsayı <= 1000 iken:\n    sayı = sayı * 3\nyazdır sayı\n",
    },
    # ------------------------------------------------------------- Listeler
    {
        "kimlik": "notlar", "unite": "Listeler", "baslik": "Not listesi",
        "kitap": "Listeler ve yazılar",
        "anlatim": "Listenin komutları noktayla çağrılır: `notlar.ekle(60)`, `notlar.sırala()`. "
                   "`en_küçük` ve `en_büyük` listedeki en küçük ve en büyük sayıyı verir.\n\n"
                   "**Görev:** Listeye 60'ı ekle, sonra `En küçük: 60 En büyük: 95` yazdır.",
        "baslangic": "notlar = liste(70, 95, 82)\n",
        "kurallar": {"cikti": ["En küçük: 60 En büyük: 95"], "kullanir": ["uye:ekle"]},
        "ipuclari": ["`notlar.ekle(60)`",
                     "`yazdır \"En küçük:\", en_küçük(notlar), \"En büyük:\", en_büyük(notlar)`"],
        "cozum": "notlar = liste(70, 95, 82)\nnotlar.ekle(60)\n"
                 "yazdır \"En küçük:\", en_küçük(notlar), \"En büyük:\", en_büyük(notlar)\n",
    },
    {
        "kimlik": "ortalama", "unite": "Listeler", "baslik": "Ortalama",
        "kitap": "TYD'nin hazır komutları",
        "anlatim": "Ortalama = toplam / kaç tane. `toplam(liste)` ve `uzunluk(liste)` hazır "
                   "komutlardır.\n\n**Görev:** Notların ortalamasını yazdır (`76.75` çıkmalı).",
        "baslangic": "notlar = liste(70, 95, 82, 60)\n",
        "kurallar": {"cikti": ["76.75"], "kullanir": ["ad:notlar"]},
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
                   "verilmezse o kullanılır.\n\n**Görev:** `selamla(ad, selam = \"Merhaba\")` "
                   "komutunu yaz. Çıktı `Merhaba, Ali!` ve `Günaydın, Ayşe!` olmalı.",
        "baslangic": "-- komutunu buraya yaz\n\nyazdır selamla(\"Ali\")\n"
                     "yazdır selamla(\"Ayşe\", \"Günaydın\")\n",
        "kurallar": {"cikti": ["Merhaba, Ali!", "Günaydın, Ayşe!"], "kullanir": ["Islev"]},
        "ipuclari": ["`komut selamla(ad, selam = \"Merhaba\"):`",
                     "`ver selam + \", \" + ad + \"!\"`"],
        "cozum": "komut selamla(ad, selam = \"Merhaba\"):\n    ver selam + \", \" + ad + \"!\"\n\n"
                 "yazdır selamla(\"Ali\")\nyazdır selamla(\"Ayşe\", \"Günaydın\")\n",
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
        "kurallar": {"cikti": ["Ece 10 yaşında, seneye 11 olacak."], "kullanir": ["Bicimli"]},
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
        "kimlik": "tur", "unite": "Veriler ve testler", "baslik": "Kendi türün",
        "kitap": "Kendi türün",
        "anlatim": "`tür` ile kendi türünü yaparsın: önce alanlar (`ad: yazı`), sonra komutlar. "
                   "Komutun içinde `bu` o anki nesnedir.\n\n**Görev:** `Kedi` türünü yaz: "
                   "`ad` alanı ve `miyavla()` komutu olsun. Aşağıdaki satırlar `Tekir: miyav!` "
                   "ve `Pamuk: miyav!` yazmalı.",
        "baslangic": "-- türünü buraya yaz\n\nyazdır Kedi(\"Tekir\").miyavla()\n"
                     "yazdır Kedi(\"Pamuk\").miyavla()\n",
        "kurallar": {"cikti": ["Tekir: miyav!", "Pamuk: miyav!"], "kullanir": ["TurTanim"]},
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
        "kurallar": {"cikti": ["liste(70, 90)"], "kullanir": ["Islev", "uye:süz"]},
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
        "kurallar": {"cikti": ["8"], "kullanir": ["Test", "Dogrula"]},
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
                   "değişince ekran kendiliğinden güncellenir.\n\n**Görev:** Başlığı `Sayaç` "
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
                                  "oge:yazı:Harika!"]},
        "ipuclari": ["`düğme \"Sıfırla\":` → `tıklanınca:` → `puan = 0`.",
                     "Pencerenin içinde: `eğer puan >= 5:` ve altında `yazı \"Harika!\"`."],
        "cozum": "puan = 0\npencere \"Sayaç\":\n    yazı \"Puan: \" + puan\n    düğme \"Artır\":\n"
                 "        tıklanınca:\n            puan = puan + 1\n    düğme \"Sıfırla\":\n"
                 "        tıklanınca:\n            puan = 0\n    eğer puan >= 5:\n"
                 "        yazı \"Harika!\"\n",
    },
    {
        "kimlik": "oyun", "unite": "Pencereler", "baslik": "İlk oyun",
        "kitap": "Oyun yap",
        "anlatim": "`kullan oyun` ile oyun yaparsın. `her_kare` komutu saniyede 60 kez kendiliğinden "
                   "çalışır.\n\n**Görev:** Bir oyun ekranı aç, bir `daire` (top) koy ve `her_kare` "
                   "içinde topu aşağı düşür. Oynamak için Çalıştır'a bas (Godot kurulu olmalı).",
        "baslangic": "kullan oyun\noyun.ekran(\"Düşen top\", genişlik: 400, yükseklik: 400)\n",
        "kurallar": {"calistirma": False,
                     "kullanir": ["alan:oyun", "uye:daire", "komut:her_kare"]},
        "ipuclari": ["`top = oyun.daire(200, 0, yarıçap: 15, renk: \"sarı\")`",
                     "`komut her_kare(süre):` ve içinde `top.y = top.y + 150 * süre`."],
        "cozum": "kullan oyun\noyun.ekran(\"Düşen top\", genişlik: 400, yükseklik: 400)\n"
                 "top = oyun.daire(200, 0, yarıçap: 15, renk: \"sarı\")\n"
                 "komut her_kare(süre):\n    top.y = top.y + 150 * süre\n",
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
                                  ({"puan": "30"}, ["Biraz daha çalış"])]},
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
                                   ["Ortalama: 50.0", "Biraz daha çalış"])]},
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
    for c in getattr(d, "cocuklar", ()):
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
    }
    for k in kurallar.get("kullanir", ()):
        tur, _, deger = k.partition(":")
        if tur in anlat:
            if not turler.get(tur):
                eksik.append(f"Kodda {anlat[tur]} kullanılmalı.")
        elif tur == "op":
            if not any(d.tur == "Ikili" and d.op == deger for d in hepsi):
                eksik.append(f"Kodda `{deger}` işlemi kullanılmalı.")
        elif tur == "ad":
            if not any(d.tur == "Ad" and d.ad == deger for d in hepsi
                       if not (d.tur == "Ad" and _atama_hedefi(hepsi, d))):
                eksik.append(f"`{deger}` değerini kullanmalısın.")
        elif tur == "uye":
            if not any(d.tur == "Uye" and d.ad == deger for d in hepsi):
                eksik.append(f"Kodda `.{deger}(...)` kullanılmalı.")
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


def _atama_hedefi(hepsi, ad_dugumu):
    return any(d.tur == "Atama" and d.hedef is ad_dugumu for d in hepsi)


def _cozumle(kod):
    try:
        from .tyd.cozumleyici import cozumle
        from .tyd.denetci import denetle
    except ImportError:  # pragma: no cover
        from tyd.cozumleyici import cozumle  # type: ignore
        from tyd.denetci import denetle  # type: ignore
    agac, t = cozumle(kod)
    bilgi, t2 = denetle(agac)
    return agac, bilgi, [x for x in t + t2 if x.onem == "hata"]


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


def denetle(kimlik, kod, kaydet=True):
    """Görevi denetler. {"basarili", "ileti", "ayrinti": [..], "cikti": [..]}"""
    g = _gorev(kimlik)
    k = g["kurallar"]
    if not kod.strip():
        return {"basarili": False, "ileti": "Daha bir şey yazmadın. Haydi başla!",
                "ayrinti": [], "cikti": []}
    if _python_mu(g):
        return _denetle_python(kimlik, kod, k, kaydet)
    agac, bilgi, hatalar = _cozumle(kod)
    if hatalar:
        h = hatalar[0]
        return {"basarili": False, "ileti": "Kodda bir yanlış var; önce onu düzeltelim.",
                "ayrinti": [f"{h.satir}. satır: {' '.join([h.ileti] + list(h.notlar))}"],
                "cikti": []}
    eksik = _yapi_eksikleri(agac, bilgi, k)
    cikti = []
    if k.get("calistirma", True) and (bilgi.pencereler or bilgi.oyun or bilgi.alanlar
                                       or bilgi.moduller):
        # Pencere / oyun açılmasın, internete çıkılmasın: bu görev yalnızca yazdırır.
        return {"basarili": False, "ileti": "Bu görevde pencere, oyun ya da `kullan` gerekmiyor.",
                "ayrinti": ["Yalnızca `yazdır` ile ekrana yazan bir program yeter."], "cikti": []}
    if k.get("calistirma", True):
        cikti, hatali = _calistir_ve_karsilastir(kod, k, eksik, ".tyd")
        if hatali:
            return hatali
    return _sonuclandir(kimlik, eksik, cikti, kaydet)


def _calistir_ve_karsilastir(kod, k, eksik, uzanti):
    """Kodu çalıştırıp çıktıyı kurallarla karşılaştırır; farkları `eksik`e ekler.
    (çıktı, program hatayla biterse denetim sonucu ya da None)"""
    cikti, hata = _calistir(kod, uzanti=uzanti)
    if hata:
        return cikti, {"basarili": False, "ileti": "Program çalışırken bir sorun çıktı.",
                       "ayrinti": [hata], "cikti": cikti}
    if "cikti" in k and cikti != k["cikti"]:
        eksik.insert(0, _cikti_farki(k["cikti"], cikti))
    for parca in k.get("icerir", ()):
        if not any(parca in s for s in cikti):
            eksik.insert(0, f"Çıktıda \"{parca}\" görünmeli.")
    for degerler, beklenen in k.get("degistir", ()):
        deneme = _degistir(kod, degerler)
        ad, deger = next(iter(degerler.items()))
        if deneme is None:
            eksik.insert(0, f"Kodda `{ad} = ...` satırı kalmalı; TürKod onu değiştirip deniyor.")
            break
        c2, h2 = _calistir(deneme, uzanti=uzanti)
        if h2 or c2 != beklenen:
            eksik.insert(0, f"{ad} {deger} olunca çıktı {_satirlar(beklenen)} olmalıydı, "
                            f"{_satirlar(c2) if not h2 else 'hata'} oldu.")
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
            return f"Çıktıda \"{c}\" yerine \"{b}\" olmalı."
    return "Çıktı beklenenden farklı."
