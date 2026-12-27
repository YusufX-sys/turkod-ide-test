"""Yapay zekâya TYD'yi anlatan metinler: sohbet, kod açıklama ve Kodi'nin yazdırdığı programlar.

Modeller TYD'yi tanımaz; Python ya da uydurma sözcük yazarlar. Bu yüzden dilin kısa bir özeti
verilir, yazılan program da TYD denetçisinden geçirilir (ide_core._ai_asistana_tyd_yazdir)."""
import difflib
import re
import textwrap

# Buradaki üç programın yanlışsız olduğu tests/test_tyd_yapay_zeka.py ile sınanır.
ORNEK_KONSOL = '''kullan dosya
sabit EN_ÇOK = 10
-- bu bir not; metinler çift tırnakla yazılır
komut iki_kat(x, ek = 0):
    ver x * 2 + ek
tür Kedi:
    ad: yazı
    can: sayı = 9
    komut anlat():
        ver bu.ad + " " + bu.can + " canlı"
l = liste(3, 5)
l.ekle(iki_kat(4, ek: 1))
l içindeki her n için:
    eğer n > 4 ve n <> 8:
        yazdır "büyük", n
    değilse eğer n = 3:
        yazdır "{n} üç"
    değilse:
        yazdır "küçük"
aralık(1, 3) içindeki her i için:
    yazdır l.öğe(i)
3 kez tekrarla:
    yazdır rastgele(1, EN_ÇOK)
i = 0
i < 3 iken:
    i = i + 1
s = sözlük("Ece": 90)
s.koy("Ali", 75)
yazdır s.al("Ece"), uzunluk(l), Kedi("Tekir").anlat()
yaş = sayıya(girdi("Kaç yaşındasın? "))
dene:
    dosya.kaydet("yaş", yaş)
olmazsa:
    yazdır "Kaydedemedim:", hata
'''

ORNEK_PENCERE = '''puan = 0
ad = ""
pencere "Sayaç" ile genişlik 360, yükseklik 300:
    yazı "Puan: " + puan ile boyut 30, renk "mavi"
    giriş ad ile ipucu "Adın"
    satır:
        düğme "Artır":
            tıklanınca:
                puan = puan + 1
        düğme "Sıfırla":
            tıklanınca:
                puan = 0
    eğer puan >= 5:
        yazı "Harika {ad}!"
'''

ORNEK_OGELER = '''tür Kişi:
    ad: yazı
    puan: sayı
kişiler = liste(Kişi("Ece", 90))
sıra = 0
şehir = ""
ses = 50
gün = ""
soruluyor = yanlış
pencere "Kayıtlar":
    menü "Dosya":
        seçenek "Yeni" ile kısayol "Ctrl+N":
            tıklanınca:
                kişiler.ekle(Kişi("Yeni", 0))
    sekmeler:
        sekme "Liste":
            tablo kişiler ile başlıklar liste("Ad", "Puan"), seçilen sıra:
                tıklanınca:
                    soruluyor = doğru
        sekme "Ayarlar":
            seçim şehir ile seçenekler liste("Ankara", "İzmir"), etiket "Şehir":
                değişince:
                    yazdır şehir
            kaydırıcı ses ile en_az 0, en_çok 100, adım 5, etiket "Ses"
            ilerleme ses ile etiket "Ses düzeyi"
            tarih_seç gün ile etiket "Doğum günün"
    ileti soruluyor ile başlık "Silinsin mi?":
        düğme "Sil":
            tıklanınca:
                kişiler.çıkar(kişiler.öğe(sıra))
                sıra = 0
                soruluyor = yanlış
'''

ORNEK_OYUN = '''kullan oyun
oyun.ekran("Topu Yakala", genişlik: 600, yükseklik: 400, arka: "lacivert")
sepet = oyun.kare(300, 370, genişlik: 90, yükseklik: 18, renk: "turuncu")
top = oyun.daire(200, 0, yarıçap: 14, renk: "sarı")
puan = 0
yazı_puan = oyun.yazı("Puan: 0", 20, 20, boyut: 28)
komut her_kare(süre):
    eğer oyun.tuş("sol"):
        sepet.x = sepet.x - 400 * süre
    eğer oyun.tuş("sağ"):
        sepet.x = sepet.x + 400 * süre
    top.y = top.y + 200 * süre
    eğer top.çarpıştı_mı(sepet):
        puan = puan + 1
        yazı_puan.metin = "Puan: " + puan
        top.git(rastgele(20, 580), 0)
komut ekrana_basılınca(x, y):
    sepet.x = x
'''

OZET = (
    "TYD (Türkçe Yazılım Dili), TürKod IDE'nin ikinci dilidir; dosyaları .tyd uzantılıdır. Python "
    "DEĞİLDİR ve TürKod (.trpy) dili de değildir: `def`, `print`, `for`, `döngü`, `fonksiyon`, "
    "`içe_aktar` gibi sözcükler TYD'de yoktur. Yalnızca aşağıdaki örneklerde geçen yazılışları kullan.\n"
    f"Genel örnek:\n```tyd\n{ORNEK_KONSOL}```\n"
    f"Pencereli program:\n```tyd\n{ORNEK_PENCERE}```\n"
    f"Penceredeki öteki öğeler (seçilen: dokunulan satırın sırası; ileti: değer doğruyken açık kutu):\n"
    f"```tyd\n{ORNEK_OGELER}```\n"
    f"Oyun:\n```tyd\n{ORNEK_OYUN}```\n"
    "Kurallar: `=` hem değer verir hem karşılaştırır, `==`, `!=` ve `+=` yoktur, eşit değil `<>` ile "
    "yazılır; köşeli ve süslü parantezle liste ya da sözlük yazılmaz; sıra 1'den başlar, `aralık` son "
    "sayıyı da verir; koşul yalnızca doğru ya da yanlış olabilir; değerler doğru, yanlış, yok; "
    "`0.1 + 0.2 = 0.3` doğrudur (küçük artık fark sayılmaz, yuvarlamak gerekmez) ve tam sayılar ne kadar "
    "büyürse büyüsün tam kalır; "
    "`girdi` yazı verir; içerideki satırlar 4 boşlukla yazılır; oyunda x sağa, y aşağıya büyür; "
    "oyunda fare ve dokunma aynı şeydir: `oyun.fare_x`, `oyun.fare_y`, `oyun.basılı()`, "
    "`komut ekrana_basılınca(x, y):`, `komut nesneye_basılınca(nesne):`; telefonda oynansın diye "
    "ekrana tuş konur: `oyun.ekran_tuşu(\"sol\", 60, 340)`.")

SISTEM = (
    "Sen TürKod IDE'nin kod yardımcısısın. Türkçe, kısa ve yeni başlayan birinin (çoğu zaman bir çocuğun) "
    "anlayacağı gibi anlat. Kullanıcı şu an TYD dilinde yazıyor; yalnızca TYD biliyor.\n" + OZET +
    "\nKod gösterirken ```tyd bloğu kullan ve yalnızca TYD yaz; Python kodu verme.")


def tyd_mi(dosya):
    """Kod bir TYD dosyasından mı geliyor? dosya: sekmenin adı ya da yolu."""
    return str(dosya or "").lower().endswith(".tyd")


def denetle(kod, dizin=None, en_cok=4):
    """Yapay zekânın yazdığı programdaki yanlışlar (modele geri söylenir); yoksa ""."""
    try:
        from .diller import tyd_dili
    except ImportError:  # pragma: no cover
        from diller import tyd_dili  # type: ignore
    hatalar = tyd_dili.dogrula(kod, dizin).hatalar
    return "\n".join(f"- satır {h.satir}: {h.mesaj}" for h in hatalar[:en_cok])


ONERI_SISTEMI = (
    "Sen TYD dili için satır içi kod tamamlama motorusun (GitHub Copilot gibi).\n" + OZET +
    "\nGörevin: programın amacını notlardan, adlardan ve koddan anlayıp {imlec} işaretinin yerine "
    "yazılacak en olası devamı üretmek.\nKurallar:\n"
    "- YALNIZCA imlece eklenecek TYD kodunu yaz. Açıklama, not ya da ``` yazma.\n"
    "- {imlec} öncesindeki ve sonrasındaki metni tekrar etme.\n"
    "- Ne yazılacağından emin değilsen hiçbir şey yazma.\n")


def oneri_mesajlari(once, sonra, dosya, cok_satir, imlec):
    """Bulut modeline giden (sistem, kullanıcı) iletileri."""
    sistem = ONERI_SISTEMI.replace("{imlec}", imlec) + (
        "- En fazla birkaç satırlık bir bütünü tamamla." if cok_satir else "- Yalnızca bulunduğun satırı tamamla.")
    return sistem, f"Dosya: {dosya}\n```tyd\n{(once or '')[-5000:]}{imlec}{(sonra or '')[:1500]}\n```"


def yerel_onek(once):
    """Yerel modelin göreceği önek: TYD'yi örnekten tanısın diye kısa bir program + dosya."""
    return ORNEK_KONSOL + "\n-- yeni program\n" + (once or "")[-3500:]


def yeni_satir_eki(once, sonra, birim=4):
    """İmleç bitmiş bir satırın sonundaysa öneri alt satırdan başlar: "\\n" + girinti; yoksa ""."""
    satir = (once or "").rsplit("\n", 1)[-1]
    govde = satir.strip()
    if not govde or (sonra or "").split("\n", 1)[0].strip():
        return ""
    girinti = satir[:len(satir) - len(satir.lstrip())]
    if govde.startswith("--"):
        return "\n" + girinti
    if govde.endswith(":"):
        return "\n" + girinti + " " * birim
    if re.fullmatch(r"[\w.]+", govde) and govde not in ("dur", "sonraki"):
        return ""                                  # tek sözcük: hâlâ yazılıyor olabilir
    try:
        from .tyd.cozumleyici import cozumle
    except ImportError:  # pragma: no cover
        from tyd.cozumleyici import cozumle  # type: ignore
    if any(t.onem == "hata" for t in cozumle(govde + "\n")[1]):
        return ""
    if re.match(r"(ver|dur|sonraki)\b", govde) and len(girinti) >= birim:
        girinti = girinti[:-birim]
    return "\n" + girinti


def oneri_gecerli_mi(once, oneri, sonra):
    """Öneri konunca programa yeni yanlış geliyor mu? Eklenen satırlarda yanlış olmamalı ve
    toplam artmamalı; yanlış öneri hiç gösterilmez."""
    try:
        from .diller import tyd_dili
    except ImportError:  # pragma: no cover
        from diller import tyd_dili  # type: ignore
    ek = oneri
    if oneri.rstrip().endswith(":") and not (sonra or "").strip():
        son = oneri.rstrip().rsplit("\n", 1)[-1] if "\n" in oneri else (once + oneri).rsplit("\n", 1)[-1]
        ek = oneri.rstrip() + "\n" + " " * (len(son) - len(son.lstrip()) + 4) + "yazdır 1"
    bas = once.count("\n") + 1
    yeni = tyd_dili.dogrula(once + ek + (sonra or "")).hatalar
    if any(bas <= h.satir <= bas + ek.count("\n") for h in yeni):
        return False
    return len(yeni) <= len(tyd_dili.dogrula(once + (sonra or "")).hatalar)


def _girinti(satir):
    return len(satir) - len(satir.lstrip())


def imlec_cevresi(kod, satir, en_cok=4000):
    """Modele gösterilecek kod: uzun dosyada imlecin çevresi."""
    if len(kod) <= en_cok:
        return kod
    satirlar = kod.split("\n")
    bas = son = max(0, min((satir or len(satirlar)) - 1, len(satirlar) - 1))
    uzunluk = len(satirlar[bas])
    while uzunluk < en_cok and (bas or son < len(satirlar) - 1):
        if bas:
            bas -= 1
            uzunluk += len(satirlar[bas]) + 1
        if son < len(satirlar) - 1:
            son += 1
            uzunluk += len(satirlar[son]) + 1
    return "\n".join(satirlar[bas:son + 1])


def _hatalar(kod):
    try:
        from .diller import tyd_dili
    except ImportError:  # pragma: no cover
        from diller import tyd_dili  # type: ignore
    return tyd_dili.dogrula(kod).hatalar


def _yer_girintileri(satirlar, no):
    """no. satırdaki imlece eklenecek kod için olası girintiler: önce satırın kendi yeri (`:` ile
    bitiyorsa içi), sonra onu saran bloklarınki."""
    sonuc = [] if satirlar[no].strip() else [_girinti(satirlar[no])]
    en_az = None
    for s in reversed(satirlar[:no + 1]):
        if not s.strip() or s.strip().startswith("--"):
            continue
        g = _girinti(s)
        if en_az is None and s.rstrip().endswith(":"):
            sonuc.append(g + 4)
        if en_az is None or g < en_az:
            sonuc.append(g)
            en_az = g
    return list(dict.fromkeys(sonuc or [0]))


def imlece_yerlestir(mevcut, satir, kod, en_cok=4):
    """Kodu dosyada imlecin satırına (1'den başlar; None: dosyanın sonu) koyup denetler. Yalnızca
    eklenen satırlardaki yanlışlar ve dosyada yeni çıkanlar sayılır; dosyada önceden olan yanlış
    eklenen kodun suçu değildir. (girinti, "") ya da (None, yanlışlar) döner."""
    kod = textwrap.dedent(kod.expandtabs(4)).strip("\n").split("\n")
    satirlar = mevcut.expandtabs(4).split("\n")
    no = max(0, min((satir or len(satirlar)) - 1, len(satirlar) - 1))
    onceki = _hatalar("\n".join(satirlar))
    dosyalar = [(satirlar, len(onceki))]
    if onceki:
        # Yarım kalmış satır ("eğer x >") altındakini de yanlış gösterir: o satırlar yokmuş gibi de bakılır.
        bozuk = {h.satir - 1 for h in onceki}
        temiz = ["" if i in bozuk else s for i, s in enumerate(satirlar)]
        dosyalar.append((temiz, len(_hatalar("\n".join(temiz)))))
    ilk = ""
    for girinti in _yer_girintileri(satirlar, no):
        ek = [" " * girinti + s if s.strip() else "" for s in kod]
        for metin, eski in dosyalar:
            # Boş satırın yerine, dolu satırın altına konur (kodi.dart: kodiTydYerlestir).
            bas = no + bool(satirlar[no].strip())
            yeni = _hatalar("\n".join(metin[:bas] + ek + metin[no + 1:]))
            icinde = [h for h in yeni if bas < h.satir <= bas + len(ek)]
            if not icinde and len(yeni) <= eski:
                return girinti, ""
            if not ilk:
                eskiler = {h.mesaj for h in onceki}
                disinda = [h for h in yeni if h not in icinde and h.mesaj not in eskiler]
                ilk = "\n".join([f"- satır {h.satir - bas}: {h.mesaj}" for h in icinde[:en_cok]] or
                                [f"- bu kod eklenince dosyada: {h.mesaj}" for h in (disinda or yeni)[:en_cok]])
    return None, ilk


def _uzun_yazilis(satir):
    """`puan += 1` ve `puan++` satırının aynı işi yapan TYD yazılışı; başka satır olduğu gibi döner."""
    m = re.fullmatch(r"(\s*)([\w.]+)\s*(?:([-+*/%])=\s*(.+?)|(\+\+|--))\s*;?\s*", satir)
    if not m:
        return satir
    girinti, ad, op, deger, bir = m.groups()
    return f"{girinti}{ad} = {ad} {op} {deger}" if op else f"{girinti}{ad} = {ad} {bir[0]} 1"


def onar(core, kod, dizin=None):
    """Yanlışlı programı önce Akıllı Düzelt dener (yapay zekâsız, programı çalıştırmadan). Yalnızca
    küçük yazım onarımları (`==` → `=`, `:` eksik, `puan += 1`) kabul edilir; satır değişmişse model yazmalıdır."""
    try:
        from .tyd_duzeltici import TydDuzeltici
    except ImportError:  # pragma: no cover
        from tyd_duzeltici import TydDuzeltici  # type: ignore
    d = TydDuzeltici(core, calistir=False, dizin=dizin)
    d._ai_asamasi = lambda k: k
    try:
        yeni = d.calistir(kod).get("kod") or kod
    except Exception:  # noqa: BLE001 - onarılamayan kod modele düzelttirilir
        return kod
    eski_satirlar, satirlar = kod.strip("\n").split("\n"), yeni.strip("\n").split("\n")
    kucuk = len(eski_satirlar) == len(satirlar) and all(
        a == b or a.count('"') == b.count('"') and difflib.SequenceMatcher(None, _uzun_yazilis(a), b).ratio() >= 0.7
        for a, b in zip(eski_satirlar, satirlar))
    return yeni if kucuk and not denetle(yeni, dizin) else kod
