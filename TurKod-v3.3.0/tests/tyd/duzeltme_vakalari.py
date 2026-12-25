"""Akıllı Düzelt'in TYD vakaları: v(ad, yanlış program, doğru hâli...). Birkaç doğru hâl olabilir; hiç yoksa
hangisinin istendiği bilinemez: program değişmemeli, ne yapılacağı anlatılmalıdır (test_akilli_duzelt.py)."""
V=[]
def v(ad,y,*d): V.append((ad,y.strip("\n")+"\n",[x.strip("\n")+"\n" for x in d]))
v("girdi sayı karşılaştırma",'''
yaş = girdi("Yaşın? ")
eğer yaş > 10:
    yazdır "büyük"
''','''
yaş = sayıya(girdi("Yaşın? "))
eğer yaş > 10:
    yazdır "büyük"
''')
v("girdi ile çarpma",'''
a = girdi("Sayı: ")
b = girdi("Sayı: ")
yazdır a * b
''','''
a = sayıya(girdi("Sayı: "))
b = sayıya(girdi("Sayı: "))
yazdır a * b
''')
v("girdi eksi sayı",'''
yıl = girdi("Doğum yılın? ")
yazdır 2026 - yıl
''','''
yıl = sayıya(girdi("Doğum yılın? "))
yazdır 2026 - yıl
''')
v("tırnaklı sayı",'''
can = "3"
can = can - 1
yazdır can
''','''
can = 3
can = can - 1
yazdır can
''')
v("tırnaklı sayı karşılaştırma",'''
puan = 50
eğer puan > "40":
    yazdır "geçti"
''','''
puan = 50
eğer puan > 40:
    yazdır "geçti"
''')
v("başlangıç yok sayaç",'''
3 kez tekrarla:
    puan = puan + 5
yazdır puan
''','''
puan = 0
3 kez tekrarla:
    puan = puan + 5
yazdır puan
''')
v("başlangıç yok liste",'''
3 kez tekrarla:
    adlar.ekle("Ece")
yazdır adlar
''','''
adlar = liste()
3 kez tekrarla:
    adlar.ekle("Ece")
yazdır adlar
''')
v("başlangıç yok yazı",'''
liste("a", "b") içindeki her x için:
    cümle = cümle + x + "!"
yazdır cümle
''','''
cümle = ""
liste("a", "b") içindeki her x için:
    cümle = cümle + x + "!"
yazdır cümle
''')
v("veya ile değer",'''
renk = "mavi"
eğer renk = "mavi" veya "yeşil":
    yazdır "soğuk"
''','''
renk = "mavi"
eğer renk = "mavi" veya renk = "yeşil":
    yazdır "soğuk"
''')
v("veya ile sayı",'''
x = 2
eğer x = 1 veya 2 veya 3:
    yazdır "küçük"
''','''
x = 2
eğer x = 1 veya x = 2 veya x = 3:
    yazdır "küçük"
''')
v("ve ile aralık",'''
x = 7
eğer x > 5 ve < 10:
    yazdır "arada"
''','''
x = 7
eğer x > 5 ve x < 10:
    yazdır "arada"
''')
v("zincir",'''
x = 7
eğer 5 < x < 10:
    yazdır "arada"
''','''
x = 7
eğer 5 < x ve x < 10:
    yazdır "arada"
''')
v("ve veya karışık",'''
a = 1
b = 2
eğer a = 1 ve b = 3 veya b = 2:
    yazdır "tamam"
''','''
a = 1
b = 2
eğer (a = 1 ve b = 3) veya b = 2:
    yazdır "tamam"
''')
v("koşulda sayı",'''
puan = 5
eğer puan:
    yazdır "var"
''','''
puan = 5
eğer puan <> 0:
    yazdır "var"
''')
v("koşulda liste",'''
l = liste(1)
eğer l:
    yazdır "dolu"
''','''
l = liste(1)
eğer değil l.boş_mu():
    yazdır "dolu"
''')
v("koşulda yazı",'''
ad = girdi("Adın? ")
eğer ad:
    yazdır "Merhaba " + ad
''','''
ad = girdi("Adın? ")
eğer ad <> "":
    yazdır "Merhaba " + ad
''')
v("tanım aşağıda komut",'''
selamla("Ece")
komut selamla(ad):
    yazdır "Merhaba " + ad
''','''
komut selamla(ad):
    yazdır "Merhaba " + ad
selamla("Ece")
''')
v("tanım aşağıda değer",'''
yazdır puan
puan = 5
''','''
puan = 5
yazdır puan
''')
v("tanım aşağıda tür",'''
k = Kedi("Boncuk")
yazdır k.ad

tür Kedi:
    ad: yazı
''','''
tür Kedi:
    ad: yazı

k = Kedi("Boncuk")
yazdır k.ad
''')
v("sabit değişiyor",'''
sabit can = 3
can = can - 1
yazdır can
''','''
can = 3
can = can - 1
yazdır can
''')
v("hazır ad değer",'''
toplam = 0
aralık(1, 3) içindeki her i için:
    toplam = toplam + i
yazdır toplam
''','''
toplam_sonuç = 0
aralık(1, 3) içindeki her i için:
    toplam_sonuç = toplam_sonuç + i
yazdır toplam_sonuç
''','''
toplam = 0
aralık(1, 3) içindeki her i için:
    toplam = toplam + i
yazdır toplam
''')
v("matematik kullan yok",'''
yazdır matematik.karekök(16)
''','''
kullan matematik
yazdır matematik.karekök(16)
''')
v("karekök çıplak",'''
yazdır karekök(16)
''','''
kullan matematik
yazdır matematik.karekök(16)
''')
v("tarih kullan yok",'''
yazdır tarih.bugün().yıl > 2000
''','''
kullan tarih
yazdır tarih.bugün().yıl > 2000
''')
v("yöntem atama",'''
l = liste(1, 2)
l.ekle = 3
yazdır l
''','''
l = liste(1, 2)
l.ekle(3)
yazdır l
''')
v("yöntem parantezsiz",'''
l = liste(3, 1, 2)
l.sırala
yazdır l
''','''
l = liste(3, 1, 2)
l.sırala()
yazdır l
''')
v("listeye çağrı",'''
l = liste(3, 1, 2)
yazdır l(1)
''','''
l = liste(3, 1, 2)
yazdır l.öğe(1)
''')
v("değere çağrı",'''
puan = 3
yazdır puan()
''','''
puan = 3
yazdır puan
''')
v("tekrar yazı",'''
kaç = girdi("Kaç kere? ")
kaç kez tekrarla:
    yazdır "hop"
''','''
kaç = sayıya(girdi("Kaç kere? "))
kaç kez tekrarla:
    yazdır "hop"
''')
v("tekrar liste",'''
l = liste("a", "b")
l kez tekrarla:
    yazdır "hop"
''','''
l = liste("a", "b")
uzunluk(l) kez tekrarla:
    yazdır "hop"
''')
v("dene olmazsasız",'''
dene:
    yazdır 1 / 0
yazdır "bitti"
''','''
dene:
    yazdır 1 / 0
olmazsa:
    yazdır hata
yazdır "bitti"
''')
v("sözlük virgül",'''
s = sözlük("Ece", 90, "Can", 80)
yazdır s.al("Ece")
''','''
s = sözlük("Ece": 90, "Can": 80)
yazdır s.al("Ece")
''')
v("sözlük eşit",'''
s = sözlük("Ece" = 90)
yazdır s.al("Ece")
''','''
s = sözlük("Ece": 90)
yazdır s.al("Ece")
''')
v("sözlük tırnaksız anahtar",'''
s = sözlük(Ece: 90)
yazdır s.al("Ece")
''','''
s = sözlük("Ece": 90)
yazdır s.al("Ece")
''')
v("adlı girdi başta",'''
komut kutu(en, boy):
    ver en * boy
yazdır kutu(boy: 3, 2)
''','''
komut kutu(en, boy):
    ver en * boy
yazdır kutu(2, boy: 3)
''')
v("ver unutulmuş",'''
komut topla(a, b):
    sonuç = a + b
yazdır topla(2, 3)
''','''
komut topla(a, b):
    sonuç = a + b
    ver sonuç
yazdır topla(2, 3)
''')
v("yazdıran komutu yazdır",'''
komut selam():
    yazdır "Merhaba"
yazdır selam()
''','''
komut selam():
    yazdır "Merhaba"
selam()
''')
v("sonsuz döngü",'''
i = 1
i <= 3 iken:
    yazdır i
yazdır "bitti"
''','''
i = 1
i <= 3 iken:
    yazdır i
    i = i + 1
yazdır "bitti"
''')
v("sonsuz geri sayım",'''
i = 3
i > 0 iken:
    yazdır i
''','''
i = 3
i > 0 iken:
    yazdır i
    i = i - 1
''')
v("artış döngü dışında",'''
i = 1
i <= 3 iken:
    yazdır i
i = i + 1
''','''
i = 1
i <= 3 iken:
    yazdır i
    i = i + 1
''')
v("sıfırıncı öğe",'''
l = liste("a", "b", "c")
yazdır l.öğe(0)
''','''
l = liste("a", "b", "c")
yazdır l.öğe(1)
''')
v("sıfırdan sayan döngü",'''
l = liste("a", "b", "c")
aralık(0, uzunluk(l)) içindeki her i için:
    yazdır l.öğe(i)
''','''
l = liste("a", "b", "c")
aralık(1, uzunluk(l)) içindeki her i için:
    yazdır l.öğe(i)
''')
v("bir fazla döngü",'''
l = liste("a", "b", "c")
aralık(1, uzunluk(l) + 1) içindeki her i için:
    yazdır l.öğe(i)
''','''
l = liste("a", "b", "c")
aralık(1, uzunluk(l)) içindeki her i için:
    yazdır l.öğe(i)
''')
v("bir fazla iken",'''
l = liste("a", "b", "c")
i = 0
i < uzunluk(l) iken:
    yazdır l.öğe(i)
    i = i + 1
''','''
l = liste("a", "b", "c")
i = 1
i <= uzunluk(l) iken:
    yazdır l.öğe(i)
    i = i + 1
''')
v("sözlük anahtarı yanlış",'''
s = sözlük("elma": 3)
yazdır s.al("elmaa") + 1
''','''
s = sözlük("elma": 3)
yazdır s.al("elma") + 1
''')
v("tür adı int",'''
komut iki_kat(x: int):
    ver x * 2
yazdır iki_kat(4)
''','''
komut iki_kat(x: sayı):
    ver x * 2
yazdır iki_kat(4)
''')
v("tür adı metin",'''
komut selam(ad: metin):
    yazdır "Selam " + ad
selam("Ece")
''','''
komut selam(ad: yazı):
    yazdır "Selam " + ad
selam("Ece")
''')
v("hesapla içeride",'''
puan = 3
eğer puan > 2:
    hesapla iki = puan * 2
    yazdır iki
''','''
puan = 3
eğer puan > 2:
    iki = puan * 2
    yazdır iki
''')
v("sabit içeride",'''
komut f():
    sabit K = 5
    ver K * 2
yazdır f()
''','''
komut f():
    K = 5
    ver K * 2
yazdır f()
''')
v("test adsız",'''
komut iki(x):
    ver x * 2
test:
    doğrula iki(2) = 4
''','''
komut iki(x):
    ver x * 2
test "iki":
    doğrula iki(2) = 4
''')
v("ters atama",'''
5 = puan
yazdır puan
''','''
puan = 5
yazdır puan
''')
v("harf farkı",'''
puan = 0
Puan = puan + 10
yazdır puan
''','''
puan = 0
puan = puan + 10
yazdır puan
''')
v("eğer içinde tanım",'''
puan = 3
eğer puan > 5:
    ileti = "geçti"
yazdır ileti
''','''
puan = 3
ileti = ""
eğer puan > 5:
    ileti = "geçti"
yazdır ileti
''')
v("süz tırnaklı",'''
komut büyük_mü(x):
    ver x > 2
yazdır liste(1, 2, 3).süz("büyük_mü")
''','''
komut büyük_mü(x):
    ver x > 2
yazdır liste(1, 2, 3).süz(büyük_mü)
''')
v("süz parantezli",'''
komut büyük_mü(x):
    ver x > 2
yazdır liste(1, 2, 3).süz(büyük_mü())
''','''
komut büyük_mü(x):
    ver x > 2
yazdır liste(1, 2, 3).süz(büyük_mü)
''')
v("süslü kapanmamış",'''
ad = "Ece"
yazdır "Merhaba {ad!"
''','''
ad = "Ece"
yazdır "Merhaba {ad}!"
''')
v("liste elemana sayı çevirme",'''
komut ortalama(notlar: liste(sayı)):
    ver toplam(notlar) / uzunluk(notlar)
notlar = liste(1, 2)
yazdır ortalama(notlar)
notlar.ekle("3")
yazdır toplam(notlar)
''','''
komut ortalama(notlar: liste(sayı)):
    ver toplam(notlar) / uzunluk(notlar)
notlar = liste(1, 2)
yazdır ortalama(notlar)
notlar.ekle(3)
yazdır toplam(notlar)
''')
v("sınıf self",'''
tür Kedi:
    ad: yazı
    komut selam():
        yazdır "Miyav " + ad
Kedi("Boncuk").selam()
''','''
tür Kedi:
    ad: yazı
    komut selam():
        yazdır "Miyav " + bu.ad
Kedi("Boncuk").selam()
''')
v("self yazmış",'''
tür Kedi:
    ad: yazı
    komut selam():
        yazdır "Miyav " + self.ad
Kedi("Boncuk").selam()
''','''
tür Kedi:
    ad: yazı
    komut selam():
        yazdır "Miyav " + bu.ad
Kedi("Boncuk").selam()
''')
v("komut içeride tanım",'''
eğer doğru:
    tür Kedi:
        ad: yazı
    k = Kedi("a")
    yazdır k.ad
''','''
tür Kedi:
    ad: yazı
eğer doğru:
    k = Kedi("a")
    yazdır k.ad
''')
v("alan iki kez",'''
tür Kedi:
    ad: yazı
    ad: yazı
yazdır Kedi("a").ad
''','''
tür Kedi:
    ad: yazı
yazdır Kedi("a").ad
''')
v("komut iki kez aynı",'''
komut f():
    ver 1
komut f():
    ver 1
yazdır f()
''','''
komut f():
    ver 1
yazdır f()
''')
v("pencere: giriş adı yok",'''
pencere "P":
    giriş ad
    düğme "Selam":
        tıklanınca:
            ad = ""
''','''
ad = ""
pencere "P":
    giriş ad
    düğme "Selam":
        tıklanınca:
            ad = ""
''')
v("pencere: olay dışarıda",'''
n = 0
pencere "P":
    düğme "Artır"
    tıklanınca:
        n = n + 1
    yazı "{n}"
''','''
n = 0
pencere "P":
    düğme "Artır":
        tıklanınca:
            n = n + 1
    yazı "{n}"
''')
v("pencere: tıklanınca yok",'''
n = 0
pencere "P":
    düğme "Artır":
        n = n + 1
    yazı "{n}"
''','''
n = 0
pencere "P":
    düğme "Artır":
        tıklanınca:
            n = n + 1
    yazı "{n}"
''')
v("pencere: iki tıklanınca",'''
n = 0
pencere "P":
    düğme "Artır":
        tıklanınca:
            n = n + 1
        tıklanınca:
            n = n + 2
    yazı "{n}"
''','''
n = 0
pencere "P":
    düğme "Artır":
        tıklanınca:
            n = n + 1
            n = n + 2
    yazı "{n}"
''')
v("pencere: ayar yazı",'''
pencere "P":
    yazı "Merhaba" boyut "20"
''','''
pencere "P":
    yazı "Merhaba" ile boyut 20
''')
v("zamanlayıcı dışarıda",'''
n = 0
pencere "P":
    yazı "{n}"
her 1 saniyede:
    n = n + 1
''','''
n = 0
pencere "P":
    yazı "{n}"
    her 1 saniyede:
        n = n + 1
''')
v("zamanlayıcı çok hızlı",'''
n = 0
pencere "P":
    yazı "{n}"
    her 0.01 saniyede:
        n = n + 1
''','''
n = 0
pencere "P":
    yazı "{n}"
    her 0.05 saniyede:
        n = n + 1
''')
v("oyun klasörlü kayıt",'''
kullan oyun
kullan dosya
dosya.kaydet("kayit/rekor", 5)
''','''
kullan oyun
kullan dosya
dosya.kaydet("rekor", 5)
''')
v("pencerede girdi",'''
ad = girdi("Adın? ")
pencere "P":
    yazı "Merhaba {ad}"
''','''
ad = ""
pencere "P":
    giriş ad ile etiket "Adın?"
    yazı "Merhaba {ad}"
''')
v("python döngüsü",'''
for i in range(3):
    print(i)
''','''
aralık(0, 2) içindeki her i için:
    yazdır i
''')
v("python fonksiyonu",'''
def topla(a, b):
    return a + b
print(topla(2, 3))
''','''
komut topla(a, b):
    ver a + b
yazdır topla(2, 3)
''')
v("python while",'''
i = 0
while i < 3:
    print(i)
    i += 1
''','''
i = 0
i < 3 iken:
    yazdır i
    i = i + 1
''')
v("üç yanlış birden",'''
puan = 0
eğer puan == 0
    yazdir "sıfır
''','''
puan = 0
eğer puan = 0:
    yazdır "sıfır"
''')
v("çok yanlışlı program",'''
Komut kare(x)
    ver x * x
notlar = [3, 5]
notlar içindeki her n için
    yazdır kare(n
eger uzunluk(notlar) => 2:
    yazdır "iki ya da çok"
''','''
komut kare(x):
    ver x * x
notlar = liste(3, 5)
notlar içindeki her n için:
    yazdır kare(n)
eğer uzunluk(notlar) >= 2:
    yazdır "iki ya da çok"
''')
v("sekme girintisi",'''
eğer doğru:
\tyazdır "a"
\teğer doğru:
\t\tyazdır "b"
''','''
eğer doğru:
    yazdır "a"
    eğer doğru:
        yazdır "b"
''')
v("dur döngü dışında (açıkla)",'''
yazdır "a"
dur
''')
v("eksik girdi (açıkla)",'''
komut topla(a, b):
    ver a + b
yazdır topla(2)
''')
v("bilinmeyen ad (açıkla)",'''
yazdır zxqv + 1
''')
v("sıfıra bölme (açıkla)",'''
a = 5
b = 0
yazdır a / b
''')
v("farklı iki komut (açıkla)",'''
komut f():
    ver 1
komut f():
    ver 2
yazdır f()
''')
v("sonsuz özyineleme (açıkla)",'''
komut f(n):
    ver f(n - 1)
yazdır f(3)
''')
v("listeyi bölme (açıkla)",'''
l = liste(1, 2)
yazdır l / 2
''')
v("hesaplanan değişiyor (açıkla)",'''
a = 1
hesapla b = a * 2
b = 7
yazdır b
''')

# Bozulmuş kitap programlarıyla yapılan sınamalardan kalanlar
v("satırda üç yanlış", 'puan = 5\nEger puan => 3\n  yazdir "Geçtin!\nyazdır pun\n',
  'puan = 5\neğer puan >= 3:\n  yazdır "Geçtin!"\nyazdır puan\n')
v("pencerede her satır yanlış",
  'puan = 0\nPencere "Sayaç\n    yazi "Merhaba\n    Dügme "Artır"\n        tiklaninca\n            puan = puan + 1\n',
  'puan = 0\npencere "Sayaç":\n    yazı "Merhaba"\n    düğme "Artır":\n        tıklanınca:\n            puan = puan + 1\n')
v("komutta her satır yanlış", 'Komut topla(a, b\n    Ver a + b\nYazdir topla(3, 4\n',
  'komut topla(a, b):\n    ver a + b\nyazdır topla(3, 4)\n')
v("python eşitlik ve ise", 'eğer 5 == 5 ise\n    yazdır "eşit"\nDeğilse\n    yazdır "değil"\n',
  'eğer 5 = 5:\n    yazdır "eşit"\ndeğilse:\n    yazdır "değil"\n')
v("tanım yanlış yazılmış", 'puann = 0\n3 kez tekrarla:\n    puan = puan + 1\nyazdır puan\n',
  'puan = 0\n3 kez tekrarla:\n    puan = puan + 1\nyazdır puan\n')
v("satırın kendi adı yanlış", 'puan = 0\n3 kez tekrarla:\n    puan = uan + 1\nyazdır puan\n',
  'puan = 0\n3 kez tekrarla:\n    puan = puan + 1\nyazdır puan\n')
v("okunmayan ad", 'puan = 0\n3 kez tekrarla:\n    pauan = puan + 1\nyazdır puan\n',
  'puan = 0\n3 kez tekrarla:\n    puan = puan + 1\nyazdır puan\n')
v("benzer iki değere dokunulmaz", 'kat = 3\nkart = 5\nyazdır kat\n', 'kat = 3\nkart = 5\nyazdır kat\n')
v("bitişik eğer", 'komut iz(x):\n    ver x\neğeriz(3) = 3:\n    yazdır 1\n',
  'komut iz(x):\n    ver x\neğer iz(3) = 3:\n    yazdır 1\n')
v("içindekiher", 'l = liste(1, 2)\nl içindekiher k için:\n    yazdır k\n', 'l = liste(1, 2)\nl içindeki her k için:\n    yazdır k\n')
v("döngünün sırası", 's = sözlük("a": 1)\nher ad için s içindeki:\n    yazdır ad\n',
  's = sözlük("a": 1)\ns içindeki her ad için:\n    yazdır ad\n')
v("parantez sonda", 's = sözlük("Ece": 90)\nyazdır s.al("Zeynep", 0\n', 's = sözlük("Ece": 90)\nyazdır s.al("Zeynep", 0)\n')
v("parantez karşılaştırmadan önce", 'l = liste(1, 2)\neğer uzunluk(l > 1:\n    yazdır l\n',
  'l = liste(1, 2)\neğer uzunluk(l) > 1:\n    yazdır l\n')
v("hesap parantezi bilinemez", 'yazdır (2 + 3 * 4\n')
v("parantez iki yere de konabilir", 'yazdır yuvarla(7 / 3, 3, yuvarla(-1.45, 1)\n')
v("tırnak ile sözcüğünden önce", 'pencere "Geri Sayım ile genişlik 320, yükseklik 260:\n    yazı "x"\n',
  'pencere "Geri Sayım" ile genişlik 320, yükseklik 260:\n    yazı "x"\n')
v("iç içe listede parantez bilinemez", 'yazdır liste(liste(1, 2, 3, liste(4, 5, 6))\n')
v("karşılaştırmada parantez bilinemez", 'l = liste(3, 4)\nyazdır en_büyük(l, en_küçük(l), l.öğe(1) < l.öğe(2)\n')
v("tahmin oyunu", 'sayı = rastgele(1, 3)\ntahmin = 0\ntahmin <> sayı iken\n    tahmin = girdi("Tahmin: ")\n    eğer tahmin < sayı\n        yazdır "büyük\nyazdır "bildin!\n',
  'sayı = rastgele(1, 3)\ntahmin = 0\ntahmin <> sayı iken:\n    tahmin = sayıya(girdi("Tahmin: "))\n    eğer tahmin < sayı:\n        yazdır "büyük"\nyazdır "bildin!"\n')
v("girdi döngüde yeniden sorulunca", 'x = girdi("Sayı: ")\nx <> 5 iken:\n    x = girdi("Sayı: ")\n',
  'x = sayıya(girdi("Sayı: "))\nx <> 5 iken:\n    x = sayıya(girdi("Sayı: "))\n')
v("toplama eklenen girdi", 'puan = 0\n3 kez tekrarla:\n    n = girdi("Not: ")\n    puan = puan + n\nyazdır puan / 3\n',
  'puan = 0\n3 kez tekrarla:\n    n = sayıya(girdi("Not: "))\n    puan = puan + n\nyazdır puan / 3\n')
v("düğmenin içi", 'puan = 0\npencere "Sayaç"\n    yazı puan\n    düğme "Artır"\n        puan = puan + 1\n',
  'puan = 0\npencere "Sayaç":\n    yazı puan\n    düğme "Artır":\n        tıklanınca:\n            puan = puan + 1\n')
v("işaret yazısı", 'işlem = girdi("İşlem: ")\neğer işlem = -\n    yazdır 1\n', 'işlem = girdi("İşlem: ")\neğer işlem = "-":\n    yazdır 1\n')
v("1den 10a kadar", 'için i 1den 10a kadar:\n    yazdır 7 * i\n', 'aralık(1, 10) içindeki her i için:\n    yazdır 7 * i\n')
v("1'den 10'a kadar", "i 1'den 10'a kadar\n    yazdır 7 * i\n", 'aralık(1, 10) içindeki her i için:\n    yazdır 7 * i\n')
v("son öğe python gibi", 'm = ["a", "b"]\nyazdır m[len(m)-1]\n', 'm = liste("a", "b")\nyazdır m.öğe(uzunluk(m))\n')
v("dön ile sonuç", 'komut kare(x)\n    dön x * x\nyazdır kare(3)\n', 'komut kare(x):\n    ver x * x\nyazdır kare(3)\n')
v("komuta verilen girdi", 'komut kare(x):\n    ver x * x\nad = girdi("Adın: ")\nn = girdi("Sayı: ")\nyazdır ad, kare(n)\n',
  'komut kare(x):\n    ver x * x\nad = girdi("Adın: ")\nn = sayıya(girdi("Sayı: "))\nyazdır ad, kare(n)\n')
v("komuta verilen iki girdi", 'komut alan(x, y):\n    ver x * y\na = girdi("En: ")\nb = girdi("Boy: ")\nyazdır alan(a, b)\n',
  'komut alan(x, y):\n    ver x * y\na = sayıya(girdi("En: "))\nb = sayıya(girdi("Boy: "))\nyazdır alan(a, b)\n')
v("içinde mi sorusu", 't = sözlük("Ali": "555")\nk = "Ali"\neğer k t içinde:\n    yazdır t[k]\ndeğilse\n    yazdır "yok"\n',
  't = sözlük("Ali": "555")\nk = "Ali"\neğer t.içerir(k):\n    yazdır t.al(k)\ndeğilse:\n    yazdır "yok"\n')
v("python in sorusu", 'l = [1, 2]\nif 3 not in l:\n    print(1)\nelse:\n    print(2)\n',
  'l = liste(1, 2)\neğer değil l.içerir(3):\n    yazdır 1\ndeğilse:\n    yazdır 2\n')
v("türün alanı ve parantezsiz komut", 'tür A:\n    hız: sayı = 0\n    komut hızlan():\n        hız = hız + 10\n    komut kes():\n        hız = 0\na = A()\na.hızlan\nyazdır a.hız\n',
  'tür A:\n    hız: sayı = 0\n    komut hızlan():\n        bu.hız = bu.hız + 10\n    komut kes():\n        bu.hız = 0\na = A()\na.hızlan()\nyazdır a.hız\n')
v("tuş basıldı mı", 'kullan oyun\nx = 0\nkomut her_kare(süre):\n    eğer oyun.basıldı("boşluk")\n        x = x + 1\n',
  'kullan oyun\nx = 0\nkomut her_kare(süre):\n    eğer oyun.tuş("boşluk"):\n        x = x + 1\n')
v("tırnak artıdan önce, ile sonda", 'p = 3\npencere "S":\n    yazı "Puan:  + p ile boyut 28, kalın\n',
  'p = 3\npencere "S":\n    yazı "Puan: " + p ile boyut 28, kalın\n')
v("tırnak ayardan önce", 'ad = ""\npencere "S":\n    giriş ad ile etiket "Yeni görev, genişle\n',
  'ad = ""\npencere "S":\n    giriş ad ile etiket "Yeni görev", genişle\n')
v("nesnenin adı and değil", 'tür H:\n    ad: yazı = "x"\nh = H()\ndef al():\n    return h.and\nprint(al())\n',
  'tür H:\n    ad: yazı = "x"\nh = H()\nkomut al():\n    ver h.ad\nyazdır al()\n')
v("tırnak artıdan önce", 'puan = 3\nyazdır "Puan: + puan\n', 'puan = 3\nyazdır "Puan:" + puan\n')
v("her_kare girdisi", 'kullan oyun\nx = 0\nkomut her_kare(sür)\n    x = x + süre\n',
  'kullan oyun\nx = 0\nkomut her_kare(süre):\n    x = x + süre\n')
v("noktadan sonrası sözcük değil",
  'tür D:\n    can: sayı = 3\n    komut vur():\n        ver bu.can <= 0\nd = D()\neğer d.vur()\n    yazdır 1\n',
  'tür D:\n    can: sayı = 3\n    komut vur():\n        ver bu.can <= 0\nd = D()\neğer d.vur():\n    yazdır 1\n')
v("kullan satırı", 'kullan mtematik\nyazdır matematik.pi\n', 'kullan matematik\nyazdır matematik.pi\n')
v("renk tırnaksız", 'kullan oyun\ntop = oyun.daire(1, 2, renk: mavi)\n', 'kullan oyun\ntop = oyun.daire(1, 2, renk: "mavi")\n')
v("başlangıç hangisi", 'k = 100\nx > 1 iken:\n    x = x / 3\nyazdır x\n')
v("arada kalan satır", 'komut a():\n    x = 1\ny = 2\n    yazdır x + y\na()\n', 'komut a():\n    x = 1\n    y = 2\n    yazdır x + y\na()\n')
v("görünmeyen karakter", 'yazdır\u00a0"a"\u200b\n', 'yazdır "a"\n')

# Bağımsız ölçümde bulunanlar ve komşuları: yazarın istemediği bir program ortaya çıkmamalı
v("sayaç adı yanlış", 'puan = 0\n3 kez tekrarla:\n    paun = paun + 1\nyazdır puan\n',
  'puan = 0\n3 kez tekrarla:\n    puan = puan + 1\nyazdır puan\n')
v("sayaç adı pencerede yanlış",
  'puan = 0\npencere "A":\n    yazı puan\n    düğme "Artır":\n        tıklanınca:\n            pauan = pauan + 1\n',
  'puan = 0\npencere "A":\n    yazı puan\n    düğme "Artır":\n        tıklanınca:\n            puan = puan + 1\n')
v("yazı biriktirenin adı yanlış", 'metin = ""\nliste("a", "b") içindeki her h için:\n    metn = metn + h\nyazdır metin\n',
  'metin = ""\nliste("a", "b") içindeki her h için:\n    metin = metin + h\nyazdır metin\n')
v("iki sayaçtan birinin adı yanlış",
  'evet = 0\nhayır = 0\nliste("e", "h") içindeki her c için:\n    eğer c = "e":\n        evt = evt + 1\n    değilse:\n'
  '        hayır = hayir + 1\nyazdır evet, hayır\n',
  'evet = 0\nhayır = 0\nliste("e", "h") içindeki her c için:\n    eğer c = "e":\n        evet = evet + 1\n    değilse:\n'
  '        hayır = hayır + 1\nyazdır evet, hayır\n')
v("başlangıcı yok ama kendi adı var", 'toplam_kız = 12\n3 kez tekrarla:\n    toplam_kaz = toplam_kaz + 1\nyazdır toplam_kız, toplam_kaz\n')
v("numaralı sayaçlar ayrıdır", 'puan1 = 0\n2 kez tekrarla:\n    puan2 = puan2 + 1\nyazdır puan1, puan2\n',
  'puan1 = 0\npuan2 = 0\n2 kez tekrarla:\n    puan2 = puan2 + 1\nyazdır puan1, puan2\n')
v("liste adlı değer", 'liste = liste("a")\nyazdır listee\n', 'liste_sonuç = liste("a")\nyazdır liste_sonuç\n')
v("liste adlı değer yazının içinde", 'liste = liste("a")\nyazdır "Hepsi: {lste}"\n', 'liste_sonuç = liste("a")\nyazdır "Hepsi: {liste_sonuç}"\n')
v("liste(1) hangisi (açıkla)", 'liste = liste("a", "b")\nyazdır liste(1)\n')
v("anlaşılmayan satırdan sonraki satır", 'TOPLAM = 5750\nYAZDIR "Ödenecek: " TOPLAM\nEĞER TOPLAM > 5500:\n    YAZDIR "Çok"\n',
  'TOPLAM = 5750\nyazdır "Ödenecek: ", TOPLAM\neğer TOPLAM > 5500:\n    yazdır "Çok"\n')
v("anlaşılmayan satır yerini koruyan satırı bozmaz", 'x = 5\nq w e r t y\nyazdır x\neğer x > 3:\n    yazdır "a"\n')
v("adında boşluk olan değer", 'doğum yılı = 2010\nyaş = 2026 - doğum yılı\neğer yaş < 18\n    yazdır "Yaşın " yaş\n',
  'doğum_yılı = 2010\nyaş = 2026 - doğum_yılı\neğer yaş < 18:\n    yazdır "Yaşın ", yaş\n')
v("ondalık virgül hesapta", 'd = girdi("Santigrat: ")\nf = d * 1,8 + 32\nyazdır d "derece" f "fahrenhayt"\n',
  'd = sayıya(girdi("Santigrat: "))\nf = d * 1.8 + 32\nyazdır d, "derece", f, "fahrenhayt"\n')
v("ondalık virgül koşulda", 'boy = 1.9\neğer boy > 1,80:\n    yazdır "uzun"\n', 'boy = 1.9\neğer boy > 1.80:\n    yazdır "uzun"\n')
v("süslü ayraç", 'x = 5\nif (x > 3) {\n    yazdır "a"\n}\n', 'x = 5\neğer x > 3:\n    yazdır "a"\n')
v("süslü ayraç TYD sözcükleriyle", 'x = 5\neğer x > 3 {\nyazdır "a"\n}\ndeğilse {\nyazdır "b"\n}\n',
  'x = 5\neğer x > 3:\n    yazdır "a"\ndeğilse:\n    yazdır "b"\n')
v("javascript", 'let isim = "Lale";\nconst yas = 30;\nconsole.log("Merhaba " + isim);\nif (yas >= 18 && isim != "") {\n'
  '    console.log("Yetişkin");\n} else {\n    console.log("Çocuk");\n}\n',
  'isim = "Lale"\nyas = 30\nyazdır "Merhaba " + isim\neğer yas >= 18 ve isim <> "":\n    yazdır "Yetişkin"\ndeğilse:\n    yazdır "Çocuk"\n')
v("javascript döngü ve komut", 'function kare(n) {\n  return n * n;\n}\nlet t = 0;\nfor (let i = 1; i <= 3; i++) {\n  t += kare(i);\n}\n'
  'while (t > 10) {\n  t--;\n}\nconsole.log(t); // son\n',
  'komut kare(n):\n    ver n * n\nt = 0\naralık(1, 3) içindeki her i için:\n    t = t + kare(i)\nt > 10 iken:\n    t = t - 1\nyazdır t -- son\n')
v("süslü ayraçlı ama karşılığı yok (açıkla)", 'x = 5\nswitch (x) {\n    case 5: yazdır "a"\n}\n')
v("pencerede yazdır", 'ad = ""\npencere "Giriş":\n    giriş ad ile ipucu "Adınız"\n    düğme "Gir":\n        tıklanınca:\n'
  '            mesaj = "Hoş geldin " + ad\n    yazdır mesaj\n',
  'ad = ""\nmesaj = ""\npencere "Giriş":\n    giriş ad ile ipucu "Adınız"\n    düğme "Gir":\n        tıklanınca:\n'
  '            mesaj = "Hoş geldin " + ad\n    yazı mesaj\n')
v("pencerede yazdır, değer var", 'mesaj = "selam"\npencere "A":\n    düğme "B":\n        tıklanınca:\n            mesaj = "x"\n    yazdır mesaj\n',
  'mesaj = "selam"\npencere "A":\n    düğme "B":\n        tıklanınca:\n            mesaj = "x"\n    yazı mesaj\n')
v("tırnaksız yazının içinde değer adı (açıkla)", 'ad = "Ayşe"\nyazdır Merhaba ad\n')
v("sayı isteyen komuta tırnaklı sayı", 'komut kdv(fiyat: sayı):\n    ver fiyat * 1.2\nyazdır kdv("100")\n',
  'komut kdv(fiyat: sayı):\n    ver fiyat * 1.2\nyazdır kdv(100)\n')
v("sayı isteyen komut sessizce yazı birleştirir", 'komut iki_katı(n: sayı):\n    ver n + n\nyazdır iki_katı("7")\n',
  'komut iki_katı(n: sayı):\n    ver n + n\nyazdır iki_katı(7)\n')
v("türün komutuna tırnaklı sayı", 'tür H:\n    b: sayı = 50\n    komut çek(m: sayı):\n        bu.b = bu.b - m\nh = H()\nh.çek("30")\nyazdır h.b\n',
  'tür H:\n    b: sayı = 50\n    komut çek(m: sayı):\n        bu.b = bu.b - m\nh = H()\nh.çek(30)\nyazdır h.b\n')
v("kitaplığa tırnaklı sayı", 'kullan matematik\nyazdır matematik.karekök("16")\n', 'kullan matematik\nyazdır matematik.karekök(16)\n')
v("listede tırnaklı sayılar", 'sayılar = liste("4", "5")\nt = 0\nsayılar içindeki her s için:\n    t = t + s\nyazdır t * 2\n',
  'sayılar = liste(4, 5)\nt = 0\nsayılar içindeki her s için:\n    t = t + s\nyazdır t * 2\n')
v("sayı olmayan yazı verilmiş (açıkla)", 'komut azalt(n):\n    ver n - 1\nyazdır azalt("beş")\n')
v("girdilerin yeri karışmış", 'komut kimlik(ad: yazı, yaş: sayı):\n    yazdır "{ad} {yaş + 1} yaşına girecek"\nkimlik(9, "Ece")\n',
  'komut kimlik(ad: yazı, yaş: sayı):\n    yazdır "{ad} {yaş + 1} yaşına girecek"\nkimlik("Ece", 9)\n')
v("yüzde", 'maaş = 1000\nyazdır maaş * %10\n', 'maaş = 1000\nyazdır maaş * 10 / 100\n')
v("yüzde ve sonda", 'maaş = 1000\nyeni = maaş + maaş * 25%\nyazdır yeni\n', 'maaş = 1000\nyeni = maaş + maaş * 25 / 100\nyazdır yeni\n')
v("yüzde eklemek (açıkla)", 'maaş = 1000\nyazdır maaş + %10\n')
v("çarpma işareti unutulmuş", 'en = 4\nboy = 6\nalan_ = en boy\nyazdır alan_\n', 'en = 4\nboy = 6\nalan_ = en * boy\nyazdır alan_\n')
v("sayıyla ad arasında çarpma", 'boy = 6\nçevre = 4 boy\nyazdır çevre\n', 'boy = 6\nçevre = 4 * boy\nyazdır çevre\n')
v("aradaki işaret bilinemez (açıkla)", 'a = 4\nb = 6\nc = a b\nyazdır c\n')
v("ve yerine virgül", 'a = 5\nb = 6\neğer a > 1, b > 1:\n    yazdır "ikisi de"\n', 'a = 5\nb = 6\neğer a > 1 ve b > 1:\n    yazdır "ikisi de"\n')
v("sözle karşılaştırma", 'yaş = 20\neğer yaş büyüktür 18:\n    yazdır "yetişkin"\n', 'yaş = 20\neğer yaş > 18:\n    yazdır "yetişkin"\n')
v("18'den büyükse", "yaş = 20\neğer yaş 18'den büyükse:\n    yazdır \"yetişkin\"\n", 'yaş = 20\neğer yaş > 18:\n    yazdır "yetişkin"\n')
v("TürKod dilinden gelen", 'fonksiyon kare(x):\n    döndür x * x\niçin i aralık(3):\n    yazdır(kare(i))\n',
  'komut kare(x):\n    ver x * x\naralık(0, 2) içindeki her i için:\n    yazdır(kare(i))\n')
v("sayacı kullanılmayan için aralık", 'için i aralık(3):\n    yazdır "tık"\n', '3 kez tekrarla:\n    yazdır "tık"\n')
v("için aralık nereden başlar (açıkla)", 'için i aralık(3):\n    yazdır i\n')
v("yazının dışında kalan ünlem", 'yazdır "Süre doldu"!\n', 'yazdır "Süre doldu!"\n')
v("yazının sonunda yanlış tırnak", "yazdır \"Güle güle'\n", 'yazdır "Güle güle"\n')
v("açılan parantez unutulmuş", 'h = liste("fil")\nh.ekle"maymun")\nyazdır h\n', 'h = liste("fil")\nh.ekle("maymun")\nyazdır h\n')
v("uzunluk parantezi arada kalmış", 'l = liste(1, 2)\nyazdır "Toplam", uzunluk(l, "satır"\n', 'l = liste(1, 2)\nyazdır "Toplam", uzunluk(l), "satır"\n')
v("ayarların arasında virgül yok", 'pencere "A":\n    yazı "a" ile boyut 18 renk mavı\n', 'pencere "A":\n    yazı "a" ile boyut 18, renk mavi\n')
v("para biçimi", 'fiyat = 1.250,50\nyazdır fiyat\n', 'fiyat = 1250.50\nyazdır fiyat\n')
v("komutun adı değer yerinde", 'toplm = 0\nliste(5, 6) içindeki her s için:\n    toplm = toplm + s\nyazdır "Sonuç", toplam\n',
  'toplm = 0\nliste(5, 6) içindeki her s için:\n    toplm = toplm + s\nyazdır "Sonuç", toplm\n')
v("türün komutu parantezsiz yazdırılmış", 'tür Top:\n    r: sayı\n    komut alan():\n        ver 3 * bu.r * bu.r\nt = Top(2)\nyazdır t.alan\n',
  'tür Top:\n    r: sayı\n    komut alan():\n        ver 3 * bu.r * bu.r\nt = Top(2)\nyazdır t.alan()\n')
v("döngüdeki nesnenin alanı", 'tür O:\n    ad: yazı\n    can: sayı = 9\nl = liste(O("A"), O("B"))\nl içindeki her o için:\n    yazdır o.adı, o.cann\n',
  'tür O:\n    ad: yazı\n    can: sayı = 9\nl = liste(O("A"), O("B"))\nl içindeki her o için:\n    yazdır o.ad, o.can\n')
v("ver, hiç komut yokken", 'x = 4\nver x * 2\n', 'x = 4\nyazdır x * 2\n')
v("tırnaklı yanlış", 'bitti = "yanlış"\neğer değil bitti:\n    yazdır "sürüyor"\n', 'bitti = yanlış\neğer değil bitti:\n    yazdır "sürüyor"\n')
v("toplamı istenen girdiler", 'a = girdi("Birinci: ")\nb = girdi("İkinci: ")\nyazdır "Toplamları:", a + b\n',
  'a = sayıya(girdi("Birinci: "))\nb = sayıya(girdi("İkinci: "))\nyazdır "Toplamları:", a + b\n')
v("pencerede toplanan girişler", 'a = ""\nb = ""\nsonuç = 0\npencere "Hesap":\n    giriş a\n    giriş b\n    düğme "Topla":\n        tıklanınca:\n'
  '            sonuç = a + b\n    yazı sonuç\n',
  'a = ""\nb = ""\nsonuç = 0\npencere "Hesap":\n    giriş a\n    giriş b\n    düğme "Topla":\n        tıklanınca:\n'
  '            sonuç = sayıya(a) + sayıya(b)\n    yazı sonuç\n')
v("yazının altındaki olay (açıkla)", 'puan = 0\npencere "Oyun":\n    yazı "Puan: {puan}"\n    tıklanınca:\n        puan = puan + 1\n')
v("kısa adlı iki sayaç (açıkla)", 'kız = 3\n5 kez tekrarla:\n    kaz = kaz + 1\nyazdır kız\n')
v("iki benzer sayaçtan hangisi (açıkla)", 'puanA = 0\npuanB = 0\npuan = puan + 1\nyazdır puanA, puanB\n')
v("sayaç başka yerde doğru yazılmış", 'puan = 0\n3 kez tekrarla:\n    puan = puan + 1\neğer puan > 2:\n    paun = paun + 10\nyazdır puan\n',
  'puan = 0\n3 kez tekrarla:\n    puan = puan + 1\neğer puan > 2:\n    puan = puan + 10\nyazdır puan\n')
v("tanımı anlaşılmayan ad başka ada çevrilmez (açıkla)", 'a = 3\nb = 4\ntoplam_ = a b\nyazdır toplam_\n')
v("tek satırda süslü ayraç", 'x = 5;\nif (x > 3) { console.log("a"); } else { console.log("b"); }\n',
  'x = 5\neğer x > 3:\n    yazdır "a"\ndeğilse:\n    yazdır "b"\n')
v("süslü ayraç alt satırda", "let x = 3;\nif (x == 3)\n{\n    console.log('üç');\n}\n", 'x = 3\neğer x = 3:\n    yazdır "üç"\n')
v("süslü ayraç ve iki nokta", 'eğer 5 > 3: {\n    yazdır "a"\n}\n', 'eğer 5 > 3:\n    yazdır "a"\n')
v("süslü ayraçlı programda ikinci yanlış", 'x = 5;\nif (x => 3) {\n    console.log("a");\n}\n', 'x = 5\neğer x >= 3:\n    yazdır "a"\n')
v("javascript listesi", 'const l = [1, 2];\nif (l[0] === 1) {\n    l.push(3);\n}\nconsole.log(l.length);\n',
  'l = liste(1, 2)\neğer l.öğe(1) = 1:\n    l.ekle(3)\nyazdır uzunluk(l)\n')
v("süslü ayraç kapanmamış (açıkla)", 'eğer 5 > 3 {\n    yazdır "a"\n')
v("girintili programda let", 'let x = 5;\neğer x > 3:\n    yazdır x\n', 'x = 5\neğer x > 3:\n    yazdır x\n')
v("tek satırda blok", 'x = 5\neğer x > 3: yazdır "a"\ndeğilse: yazdır "b"\n', 'x = 5\neğer x > 3:\n    yazdır "a"\ndeğilse:\n    yazdır "b"\n')
v("noktalı virgülle iki iş", 'a = 5; b = 6\nyazdır a + b\n', 'a = 5\nb = 6\nyazdır a + b\n')
v("kesmeli yazı tek tırnakta", "yazdır 'Ali'nin evi'\n", 'yazdır "Ali\'nin evi"\n')
v("sayıya bitişik ad", 'en = 4\nyazdır 2en\n', 'en = 4\nyazdır 2 * en\n')
v("sayının yanındaki ünlem (açıkla)", 'x = 3!\nyazdır x\n')
v("pencerede artı unutulmuş", 'p = 0\npencere "P":\n    yazı "Puan: " p ile renk kırmızı boyut 20\n    düğme "Artır":\n        tıklanınca:\n            p += 1\n',
  'p = 0\npencere "P":\n    yazı "Puan: " + p ile renk kırmızı, boyut 20\n    düğme "Artır":\n        tıklanınca:\n            p = p + 1\n')
v("komutun iki satırı dışarıda", 'komut topla(a, b):\nc = a + b\nver c\nyazdır topla(2, 3)\n', 'komut topla(a, b):\n    c = a + b\n    ver c\nyazdır topla(2, 3)\n')
v("türün alanı yanlış yazılmış", 'tür T:\n    can: sayı = 3\n    komut vur():\n        cna = can - 1\nt = T()\nt.vur()\nyazdır t.can\n',
  'tür T:\n    can: sayı = 3\n    komut vur():\n        bu.can = bu.can - 1\nt = T()\nt.vur()\nyazdır t.can\n')
v("listeye eklenen girdi toplanıyor", 'l = liste()\n3 kez tekrarla:\n    l.ekle(girdi("Not: "))\nyazdır toplam(l)\n',
  'l = liste()\n3 kez tekrarla:\n    l.ekle(sayıya(girdi("Not: ")))\nyazdır toplam(l)\n')
v("aralıkta tırnaklı sayılar", 'aralık("1", "3") içindeki her i için:\n    yazdır i\n', 'aralık(1, 3) içindeki her i için:\n    yazdır i\n')

v("tek satırda liste kurma (açıkla)", 'komut f(x):\n    ver [i for i in x]\nyazdır f(liste(1, 2))\n')
v("lambda (açıkla)", 'f = lambda x: x + 1\nyazdır f(2)\n')

# Tuhaf ama doğru programlar: hiçbirine dokunulmamalı
# --- bağımsız incelemede bulunanlar
v("başta tür sözcüğü", 'sayı yaş = 11\nyazdır yaş\n', 'yaş = 11\nyazdır yaş\n')
v("başta değer sözcüğü", 'değer x = 5\nx = x + 1\nyazdır x\n', 'x = 5\nx = x + 1\nyazdır x\n')
v("başta int", 'int x = 5\nint y = 6\nyazdır x + y\n', 'x = 5\ny = 6\nyazdır x + y\n')
v("tür sözcüğü adın parçası", 'yazı rengi = "mavi"\nyazdır yazı rengi\n', 'yazı_rengi = "mavi"\nyazdır yazı_rengi\n')
v("adın yarısı kullanılıyor (hangi ad?)", 'benim yaş = 5\nyazdır yaş\n')
v("iki noktayla bölme", 'yazdır 6 : 2\n', 'yazdır 6 / 2\n')
v("saat", 'yazdır 10:30\n', 'yazdır "10:30"\n')
v("sıfır yerine O", 'yaş = 2O\nyazdır yaş + 1\n', 'yaş = 20\nyazdır yaş + 1\n')
v("ya da", 'x = 5\neğer x = 3 ya da x = 5:\n    yazdır "evet"\n', 'x = 5\neğer x = 3 veya x = 5:\n    yazdır "evet"\n')
v("den büyük veya eşitse", "x = 5\neğer x 5'ten büyük veya eşitse:\n    yazdır 1\n", "x = 5\neğer x >= 5:\n    yazdır 1\n")
v("den büyük değilse", "x = 5\neğer x 5'ten büyük değilse:\n    yazdır 1\n", "x = 5\neğer x <= 5:\n    yazdır 1\n")
v("tek satırda if zinciri", 'x = 3\nif x == 3: print("üç")\nelif x == 4: print("dört")\nelse: print("başka")\n',
  'x = 3\neğer x = 3:\n    yazdır "üç"\ndeğilse eğer x = 4:\n    yazdır "dört"\ndeğilse:\n    yazdır "başka"\n')
v("köşeli sıralar 0'dan sayılmış", 'l = [1, 2, 3]\nyazdır l[0]\nyazdır l[2]\n',
  'l = liste(1, 2, 3)\nyazdır l.öğe(1)\nyazdır l.öğe(3)\n')
v("python sıraları 0'dan sayar", 'l = [1, 2, 3]\nprint(l[2])\nl[1] = 7\nl[1] += 5\nprint(l)\n',
  'l = liste(1, 2, 3)\nyazdır l.öğe(3)\nl.koy(2, 7)\nl.koy(2, l.öğe(2) + 5)\nyazdır l\n')
v("python sözlüğünde sayı bir addır", 't = {1: "a", 2: "b"}\nprint(t[1])\n', 't = sözlük(1: "a", 2: "b")\nyazdır t.al(1)\n')
v("javascript sıraları 0'dan sayar", 'let l = [1, 2, 3];\nconsole.log(l[0]);\nconsole.log(l[2]);\nl[1] = 7;\n',
  'l = liste(1, 2, 3)\nyazdır l.öğe(1)\nyazdır l.öğe(3)\nl.koy(2, 7)\n')
v("sözlüğe noktayla ulaşma", 'o = sözlük("ad": "Ece", "yaş": 9)\nyazdır o.ad, o.yaş + 1\n',
  'o = sözlük("ad": "Ece", "yaş": 9)\nyazdır o.al("ad"), o.al("yaş") + 1\n')
v("sözlükte olmayana noktayla ulaşma", 's = sözlük("ad": "Ece")\nyazdır s.soyad\n')
v("javascript şablon yazısı", 'let ad = "Ece";\nconsole.log(`Merhaba ${ad} {x}`);\nconsole.log("{ad}");\n',
  'ad = "Ece"\nyazdır "Merhaba {ad} {{x}}"\nyazdır "{{ad}}"\n')
v("javascript birkaç satırlık not", '/* ilk\nprogram */\nlet x = 5;\nif (x > 3) {\n  console.log("a");\n}\n',
  '-- ilk\n-- program\nx = 5\neğer x > 3:\n    yazdır "a"\n')
v("içi boş süslü blok", 'for (let i = 0; i < 3; i++) {\n}\nconsole.log("bitti");\n')
v("döngünün sınırı içeride değişiyor", 'let n = 3;\nfor (let i = 0; i < n; i++) {\n  n = n - 1;\n  console.log(i);\n}\n')
v("sayaç döngüden sonra da kullanılıyor", 'for (var i = 0; i < 3; i++) {\n  console.log(i);\n}\nconsole.log(i);\n')
v("yazının içinde çift tırnak", 'yazdır "Ali "merhaba" dedi"\n')
v("çoğul adda virgüllü sayı (liste de olabilir)", 'notlar = 85,90\nyazdır notlar\n')
v("numara sayı yapılmaz", 'tel = "0555"\nyazdır tel * 2\n')
v("virgülle liste", 'l = 1, 2, 3\nyazdır l\n', 'l = liste(1, 2, 3)\nyazdır l\n')
v("çift ise", 'x = 4\neğer x çift ise:\n    yazdır "çift"\n', 'x = 4\neğer x % 2 = 0:\n    yazdır "çift"\n')
v("eksi eksi", 'x = 5\nx--\nyazdır x\n', 'x = 5\nx = x - 1\nyazdır x\n')
v("eksi eksi döngüde", 'x = 3\nx > 0 iken:\n    yazdır x\n    x--\n', 'x = 3\nx > 0 iken:\n    yazdır x\n    x = x - 1\n')
v("komutun girdisi sözlük", 'def yaz(k):\n    print(k["ad"])\nyaz({"ad": "Ece"})\n',
  'komut yaz(k):\n    yazdır k.al("ad")\nyaz(sözlük("ad": "Ece"))\n')
v("0 yazılana kadar soran döngü", 'seçim = ""\nseçim <> 0 iken:\n    seçim = girdi("Çıkmak için 0 yaz: ")\nyazdır "Güle güle"\n',
  'seçim = ""\nseçim <> 0 iken:\n    seçim = sayıya(girdi("Çıkmak için 0 yaz: "))\nyazdır "Güle güle"\n')
v("soru işaretli kısa koşul", 'let a = 5;\nlet b = a > 3 ? "x" : "y";\nconsole.log(b);\n')
DOGRULAR = ['''tür N:
    x: sayı = 1
    komut k():
        x = 5
        ver x + bu.x
n = N()
yazdır n.k()
''','''c = 0
c = girdi("Ad: ")
eğer c = "Ece":
    yazdır "selam"
''','''cevap = 0
cevap = girdi("Ad: ")
yazdır cevap
''','''toplam = 0
n = ""
n <> "4" iken:
    n = girdi("Sayı: ")
    eğer n <> "4":
        toplam = toplam + sayıya(n)
yazdır toplam
''','''yazılan = ""
3 kez tekrarla:
    h = girdi("Harf: ")
    yazılan = yazılan + h
yazdır yazılan
''','''cevap = girdi("Kaç? ")
eğer cevap = "3":
    yazdır "üç"
''','''l = liste("a", "b", "c")
aralık(0, uzunluk(l) - 1) içindeki her i için:
    yazdır l.öğe(i + 1)
''','''i = 0
i < 3 iken:
    i = i + 1
    yazdır i
i = 10
i > 0 iken:
    i = i - 3
yazdır i
''','''doğru iken:
    c = girdi("çık? ")
    eğer c = "2":
        dur
yazdır "bitti"
''','''l = liste(1, "a", 2)
l içindeki her x için:
    yazdır x
''','''l = liste("1", "2")
l.ekle("3")
yazdır l
''','''ad = girdi("Ad: ")
soyad = girdi("Soyad: ")
yazdır ad + soyad
''','''s = sözlük("bir": 1)
yazdır s.al("iki", 0)
s.koy("iki", 2)
yazdır s.al("iki")
''','''s = sözlük("ad": "Ece", "ada": "Büyükada")
yazdır s.al("ad"), s.al("ada")
''','''x = 5
y = x
yazdır x
kart = 3
kat = 4
yazdır kart
''','''komut yaz_sonuc(x):
    yazdır x
yaz_sonuc(3)
sonuç = yaz_sonuc(4)
''','''komut bul(l, x):
    l içindeki her y için:
        eğer y = x:
            ver doğru
    ver yanlış
yazdır bul(liste(1, 2), 2)
''','''t = "3"
u = "4"
yazdır t + u, uzunluk(t + u)
''','''n = 100
sayac = 0
n > 1 iken:
    eğer n % 2 = 0:
        n = n / 2
    değilse:
        n = 3 * n + 1
    sayac = sayac + 1
yazdır sayac
''','''yıl = girdi("Yıl: ")
yazdır "Yıl " + yıl + " güzeldi"
''','''puan1 = 5
puan2 = 6
yazdır puan1
''','''toplam1 = 0
toplam2 = 0
3 kez tekrarla:
    toplam1 = toplam1 + 1
yazdır toplam1
''','''l = liste(3, 1, 2)
m = l.sırala()
yazdır l
''','''l = liste(3, 1, 2)
l.sırala()
yazdır l.ilk(), l
''','''s = "merhaba"
yazdır s.büyük()
b = s.büyük()
yazdır s, b
''','''a = 3
yazdır a = 3, a <> 4
b = a = 3
yazdır b
''','''sınıf = "5A"
eğer sınıf = "5A" veya sınıf = "5B":
    yazdır "beşler"
''','''telefon = "0555"
yazdır telefon
numara = "007"
yazdır "Ajan " + numara
''','''i = 0
i < 5 iken:
    eğer i = 3:
        dur
    i = i + 1
yazdır i
''','''komut faktöriyel(n):
    eğer n <= 1:
        ver 1
    ver n * faktöriyel(n - 1)
yazdır faktöriyel(5)
''','''kod = "a, b"
print_adı = 3
yazdır kod.böl(", "), print_adı
''','''-- print("merhaba") ve if x == 5: eskiden böyleydi
yazdır "a == b, l[0] ve if"
''','''kalan = 3
pencere "A":
    yazı kalan
    her 1 saniyede:
        kalan = kalan - 1
''','''eski = girdi("Şifre: ")
yeni = "1234"
eğer eski = yeni:
    yazdır "tamam"
değilse:
    yazdır "yanlış"
''','''l = liste()
aralık(1, 3) içindeki her i için:
    l.ekle(girdi("{i}. ad: "))
yazdır l.birleştir(", ")
''','''stok = sözlük("elma": 3, "armut": 5)
dene:
    yazdır stok.al("elmas")
olmazsa:
    yazdır "elmas satmıyoruz"
''','''s = sözlük("ali": 1)
eğer s.içerir("alo"):
    yazdır s.al("alo")
değilse:
    yazdır "alo yok"
''','''s = sözlük("a": 1)
komut bak():
    ver s.al("b")
dene:
    yazdır bak()
olmazsa:
    yazdır "yok"
''','''s = sözlük("kalem": 1)
pencere "A":
    düğme "Bak":
        tıklanınca:
            dene:
                yazdır s.al("kalemm")
            olmazsa:
                yazdır "yok"
''','''komut göster(kod: yazı):
    yazdır "Kod " + kod
göster("0555")
tel = "555"
yazdır tel + "1"
''','''isimler = liste("Ece")
resimler = liste()
resimler.ekle("a.png")
yazdır isimler, resimler
''','''fiyat = 3.5
yazdır 1, 2, 3
oran = 100 % 30
yazdır oran * 10 / 100, fiyat
''','''süs = "{{a}} yok"
yazdır süs
yazdır "if (x > 3) {{"
''','''yazdır "1" = 1, 1 = 1.0
yazdır "a; b" -- not; not
''','''komut selam():
    ver "selam"
komut veda():
    ver "hoşça kal"
seçilen = selam
eğer seçilen = selam:
    yazdır seçilen()
işler = liste(selam, veda)
eğer işler.öğe(1) <> veda:
    yazdır "ilk iş selam"
''','''a = girdi("Birinci çiçek: ")
b = girdi("İkinci çiçek: ")
yazdır "Topladığım çiçekler:", a + b
c = girdi("Bir rakam: ")
d = girdi("Bir rakam daha: ")
yazdır "Yan yana:", c + d
''','''a = girdi("Yaşadığın şehir: ")
b = girdi("Boya rengi: ")
c = girdi("Kaçıncı sınıf, hangi şube? ")
yazdır a + b
yazdır b + c
''','''x = "7"
yazdır x = 7
''','''seçim = ""
seçim <> 0 iken:
    seçim = sayıya(girdi("Çıkmak için 0 yaz: "))
yazdır "Güle güle"
''','''aile = "👨‍👩‍👧"
yazdır aile, uzunluk(aile)
''']
