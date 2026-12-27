"""Akıllı Düzelt'in TYD motoru.

Düzeltme adayları tyd/duzeltmeler.py'den ve denetçinin önerilerinden gelir; burada her aday
gerçekten denenir: program yeniden denetlenir, yanlış gitmediyse ya da başka bir yanlış çıktıysa
aday kullanılmaz. Hangisinin istendiği bilinemeyen yanlışa dokunulmaz, ne yapılacağı anlatılır.
Konsol programları sonda (izin varsa) boş bir klasörde kısa süre çalıştırılır: çalışırken çıkan
yanlışlar ve bitmeyen döngüler de bulunur. Pencereli programlar ve oyunlar yalnızca denetlenir.
"""
import difflib
import json
import os
import re
import shutil
import tempfile
import time
import traceback
from typing import Dict, List, Optional

try:
    from .akilli_duzeltici import AkilliDuzeltici, Bulgu
    from .diller.tyd_dili import _cozumle_denetle, _derle
    from .tyd.denetci import YERLESIKLER
    from .tyd.duzeltmeler import (JS_ILETI, JS_ONERI, SUSLU_ILETI, SUSLU_ONERI, Duzeltme, Program, adaylar,
                                  anlasilmayan_tanim, anlat, ayri_deger_olabilir, benzer, deger_yerinde, girinti_adayi,
                                  bloga_alinan, belli_yanlis, js_satiri, kaliplar, kolun_basi, olasilik, pythondan, satirin_sessizleri, sessiz, siniftan, suphe,
                                  suslu_satir, susludan, tek_basina_onar, tirnakli_degerler, topluca, yazi_girdileri,
                                  yeri_dogru, zararli)
except ImportError:
    from akilli_duzeltici import AkilliDuzeltici, Bulgu  # type: ignore
    from diller.tyd_dili import _cozumle_denetle, _derle  # type: ignore
    from tyd.denetci import YERLESIKLER  # type: ignore
    from tyd.duzeltmeler import (JS_ILETI, JS_ONERI, SUSLU_ILETI, SUSLU_ONERI, Duzeltme, Program, adaylar,  # type: ignore
                                 anlasilmayan_tanim, anlat, ayri_deger_olabilir, benzer, deger_yerinde, girinti_adayi,
                                 bloga_alinan, belli_yanlis, js_satiri, kaliplar, kolun_basi, olasilik, pythondan, satirin_sessizleri, sessiz, siniftan, suphe,
                                 suslu_satir, susludan, tek_basina_onar, tirnakli_degerler, topluca, yazi_girdileri,
                                 yeri_dogru, zararli)

# U+200D emojileri birleştirir (aile, meslek): emojiden sonra gelen silinmez
_GORUNMEZ = re.compile("[\u200b\u200c\u200e\u200f\u2060\ufeff\u00ad]|"
                       "(?<![\u2600-\u27bf\ufe0f\U0001f000-\U0001faff])\u200d")
_AZAMI_DUZELTME = 80
_AZAMI_SURE = 20.0                 # denetim için; çok uzun ve çok yanlışlı programda yarıda kalıp anlatır
_CALISMA_SURESI = 2.5
_SESSIZ_BILGILER = {"TYD0902", "TYD0903", "TYD0904", "TYD0905"}      # yanlış değil, yalnızca bilgi
# denetçinin önerisi tahmin olabilir: ad yanlışına _ad_onerisi, eksik parantezin yerine adaylar() karar verir
_ONERISIZ = {"TYD0201", "TYD0104"}

# Programı deneyen küçük başlatıcı: sorulara kendisi cevap verir, beklemez, takılırsa kaldığı satırı söyler.
_DENEME = '''
import builtins, json, os, random, sys, threading, time
KOK, SURE, CEVAPLAR = __KOK__, __SURE__, __CEVAPLAR__
ISARET = "\\x02TYD-DENEME "
sys.path.insert(0, KOK)
import _tyd_calisma
soru = [0]
def cevapla(*a, **k):
    soru[0] += 1
    n = soru[0] - 1
    return CEVAPLAR[n] if n < len(CEVAPLAR) else str((n - len(CEVAPLAR)) % 1000 + 1)
builtins.input = cevapla
time.sleep = lambda *a, **k: None
random.seed(7)
bitti = threading.Lock()
def yaz(**v):
    if bitti.acquire(blocking=False):
        v["soru"] = soru[0]
        sys.__stderr__.write("\\n" + ISARET + json.dumps(v) + "\\n")
        sys.__stderr__.flush()
def satiri(cerceve):
    n = 0
    while cerceve is not None:
        if cerceve.f_code.co_filename == "program.tyd":
            n = cerceve.f_lineno
            break
        cerceve = cerceve.f_back
    return n
ana = threading.main_thread().ident
def bekci():
    time_bekle(SURE)
    yaz(durum="zaman_asimi", satir=satiri(sys._current_frames().get(ana)))
    os._exit(3)
time_bekle = threading.Event().wait
threading.Thread(target=bekci, daemon=True).start()
with open(os.path.join(KOK, "program.py"), encoding="utf-8") as f:
    kod = compile(f.read(), "program.tyd", "exec")
class Sessiz:
    encoding = "utf-8"
    def write(self, s): return len(s)
    def flush(self): pass
    def reconfigure(self, **k): pass
    def isatty(self): return False
sys.stdout = Sessiz()
try:
    exec(kod, {"__name__": "__main__", "__file__": "program.tyd"})
    yaz(durum="ok")
except SystemExit:
    yaz(durum="ok")
except BaseException as h:
    iz, n = h.__traceback__, 0
    while iz is not None:
        if iz.tb_frame.f_code.co_filename == "program.tyd":
            n = iz.tb_lineno
        iz = iz.tb_next
    yaz(durum="hata", satir=n, tip=type(h).__name__, mesaj=str(_tyd_calisma._tyd_hata_metni(h)))
os._exit(0)
'''
_ISARET = "\x02TYD-DENEME "
_YAZIYLA_HESAP = re.compile(r"\byazı\b.*(karşılaştırılamaz|arasında (?!toplama))")
_SAYI_YERINE_YAZI = re.compile(_YAZIYLA_HESAP.pattern + r"|\byazı\b.*arasında toplama|bir sayı bekliyor; burada yazı")
_MANTIK_YERINE_YAZI = re.compile(r"yalnızca doğru/yanlış")

# Çalışırken çıkan yanlış: (iletideki kalıp, ne yapmalı)
_CALISMA_ANLAT = [
    (r"Sıfıra bölünemez", "Bölmeden önce bölenin 0 olup olmadığına bak: eğer b <> 0: ... Liste boşken ortalama almak da "
                          "sıfıra bölmedir."),
    (r"Listede (-?\d+)\. öğe yok, listede 0 öğe", "Liste daha boş; öğe almadan önce listeye ekle ile bir şey konmalı ya da "
                                               "eğer değil l.boş_mu(): diye bakılmalı."),
    (r"Listede (-?\d+)\. öğe yok", "Listede sıra 1'den başlar ve uzunluk(l) ile biter. Sayacın buradaki değerini görmek "
                                 "için bu satırın üstüne yazdır ile onu yazdır."),
    (r"Liste boş", "Önce listede bir şey var mı diye bak: eğer değil l.boş_mu():"),
    (r"Sözlükte .* yok", "Aranan ad sözlükte harfi harfine aynı yazılmış olmalı. Olmayabilecek bir ad için ikinci değer "
                        "ver: s.al(\"ad\", 0) yoksa 0 verir."),
    (r"sayıya çevrilemiyor", "sayıya(...) yalnızca \"12\" ya da \"3.5\" gibi yazıları çevirir. Kullanıcı başka bir şey "
                            "yazabilirse dene: / olmazsa: ile yakala."),
    (r"iç içe çok fazla çağırdı", "Komut kendini çağırıyor ama duracağı yer yok. Komutun başına \"eğer n = 0: ver 0\" gibi, "
                           "kendini çağırmadan bittiği bir durum yaz."),
    (r"henüz bir değer almadı", "Bu adın değerini veren satır çalışmamış. Üstte ona bir başlangıç değeri ver."),
    (r"bir komut değil; çağrılamaz", "Parantezin önünde yalnızca bir komutun adı olur. Çarpmak istediysen araya * koy: "
                                     "2 * (3 + 4)"),
    (r"Liste sıralanamıyor", "Listede hem sayı hem yazı var. Sıralamak için hepsi sayı ya da hepsi yazı olmalı."),
    (r"(yazı ile sayı|sayı ile yazı)|bekliyor; burada yazı", "Tırnak içindeki \"5\" bir yazıdır, sayı değildir. Hesap "
                                       "yapacağın değerleri tırnaksız yaz; elinde yazı varsa sayıya(...) ile çevir."),
    (r"yalnızca doğru/yanlış", "Tırnak içindeki \"doğru\" bir yazıdır. doğru ve yanlış değerlerini tırnaksız yaz."),
    (r"uzunluğu olmaz", "uzunluk(...) bir yazıda kaç harf, listede ya da sözlükte kaç öğe olduğunu söyler; başka değerlerde "
                        "çalışmaz."),
    (r"türünde .* diye bir şey yok", "Noktadan sonraki adı türün içinde nasıl yazdıysan öyle yaz."),
    (r"diye bir şey bulamadım", "Noktadan sonraki ad bu değerde yok. Değerin sayı mı, yazı mı, liste mi olduğuna bak; her "
                                "birinin kendi komutları var."),
    (r"yok ile|ile yok", "Buradaki değerlerden biri \"yok\". Cevap vermeyen bir komutun sonucu olabilir; komutun sonuna "
                         "ver yaz. bul(...) da aradığını bulamayınca yok verir."),
]
_GIRDI_ONERISI = ("İkisinden biri yazı, öbürü sayı. girdi(...) hep yazı verir; sayı olarak kullanacaksan sayıya(girdi(...)) yaz. "
                  "Yazıyla birleştirmek için yazıya(...) var.")


def tyd_riskleri(kod, dizin=None, gorulen=None) -> List[str]:
    """Denemek için çalıştırılınca bilgisayarda iz bırakabilecek işler (izin istenir)."""
    try:
        agac, _bilgi, _t = _cozumle_denetle(kod or "", dizin)
    except Exception:  # noqa: BLE001 - denetlenemeyen program zaten çalıştırılmaz
        return []
    if agac is None:
        return []
    gorulen = gorulen if gorulen is not None else set()
    sonuc = []
    adlar = {"dosya": "dosya okuma ya da yazma", "internet": "internete bağlanma",
             "veritabanı": "veritabanı dosyası oluşturma", "yapay_zekâ": "yapay zekâ modeli çalıştırma"}
    for d in agac.deyimler:
        r = None
        if d.tur == "KullanAlan":
            r = f"Python kitaplığı kullanma ({d.python})" if d.python is not None else adlar.get(d.alan_adi)
        elif d.tur == "Kullan":
            yol = os.path.abspath(os.path.join(dizin or ".", d.dosya))
            if d.dosya.lower().endswith(".tyd"):
                if yol not in gorulen and os.path.isfile(yol):
                    gorulen.add(yol)
                    try:
                        with open(yol, encoding="utf-8-sig") as f:
                            sonuc += [x for x in tyd_riskleri(f.read(), os.path.dirname(yol), gorulen)
                                      if x not in sonuc]
                    except (OSError, UnicodeDecodeError):
                        pass
            else:
                r = f"başka bir dosyayı çalıştırma ({d.dosya})"
        if r and r not in sonuc:
            sonuc.append(r)
    return sonuc


def _denetle(kod, dizin):
    # Satırın yazım yanlışı ile ad yanlışı ayrı ayrı düzeltilir: adın hangi yerde yanlış olduğuna
    # bütün program anlaşılınca karar verilir.
    return _cozumle_denetle(kod, dizin, birlestir=False)


class TydDuzeltici(AkilliDuzeltici):
    def __init__(self, core, progress_callback=None, calistir=True, dizin=None):
        super().__init__(core, progress_callback, calistir=calistir)
        self._mesaj_bekleme = 0            # iletiler beklemeden gider
        self.dizin = dizin if dizin and os.path.isdir(dizin) else None
        self._programlar: Dict[str, Program] = {}
        self._denemeler: Dict[str, dict] = {}
        self._son_an = 0.0
        self._asil = ""
        self._yazim_notu = 0               # "ikisi de çalışır" denen yerler: bakılması gerekmez
        self._tahminler: List[tuple] = []        # (düzeltilen satırın metni, öteki olasılık, altındaki satırın metni)

    # ------------------------------------------------------------------ denetim ve deneme
    def program(self, kod) -> Program:
        p = self._programlar.get(kod)
        if p is None:
            if len(self._programlar) > 40:
                self._programlar.clear()
            p = self._programlar[kod] = Program(kod, self.dizin, _denetle)
            p.kaynak = self._asil or kod
        return p

    def _suresi_doldu(self):
        return time.time() > self._son_an

    def dene(self, kod) -> dict:
        """Programı çalıştırır: {"durum": ok | hata | zaman_asimi | atlandi | girdi, "satir", "mesaj"}."""
        if kod in self._denemeler:
            return self._denemeler[kod]
        p = self.program(kod)
        if p.hatalar:
            return {"durum": "sozdizimi", "satir": p.hatalar[0].satir, "mesaj": p.hatalar[0].metin()}
        if p.bilgi.pencereler or p.bilgi.oyun or not self.python_exe \
                or any(d.alan_adi in ("yapay_zekâ", "internet") for _a, d in p.bilgi.alanlar if d.python is None):
            return {"durum": "atlandi"}         # yapay zekâ ve internet yanıtı beklenmez
        sonuc = self._bir_deneme(kod, [])
        if sonuc["durum"] == "zaman_asimi" and sonuc.get("soru"):
            # Döngü bir cevabı bekliyor olabilir ("evet", "çık"): programdaki yazılar cevap olarak denenir.
            yazilar = list(dict.fromkeys(d.deger for d in p.hepsi("Yazi") if d.deger and len(d.deger) < 20))[:60]
            sonuc = self._bir_deneme(kod, yazilar)
            if sonuc["durum"] != "ok":
                sonuc = {"durum": "girdi"}
        elif sonuc["durum"] == "hata" and sonuc.get("soru"):
            sonuc["girdili"] = True
        self._denemeler[kod] = sonuc
        return sonuc

    def _bir_deneme(self, kod, cevaplar) -> dict:
        d = tempfile.mkdtemp(prefix="turkod_tyd_")
        try:
            try:
                from .diller import tyd_dili
            except ImportError:
                from diller import tyd_dili  # type: ignore
            shutil.copyfile(tyd_dili._CALISMA, os.path.join(d, "_tyd_calisma.py"))
            for kaynak, hedef in tyd_dili._KITAPLIKLAR.items():
                shutil.copyfile(os.path.join(tyd_dili._KITAPLIK, kaynak), os.path.join(d, hedef))
            with open(os.path.join(d, "program.py"), "w", encoding="utf-8") as f:
                f.write(_derle(kod, self.dizin, d, set(), []))
            self.calistirma_sayisi += 1
            betik = _DENEME.replace("__KOK__", repr(d)).replace("__SURE__", repr(_CALISMA_SURESI)) \
                .replace("__CEVAPLAR__", repr(cevaplar))
            r, _yol = self.core._kontrol_calistir(self.python_exe, betik, _CALISMA_SURESI + 8)
            i = (r.stderr or "").rfind(_ISARET)
            if i < 0:
                return {"durum": "atlandi"}
            v = json.loads(r.stderr[i + len(_ISARET):].splitlines()[0])
            v["son"] = v.get("mesaj", "")
            return v
        except Exception:  # noqa: BLE001 - deneme yapılamazsa düzeltici yalnızca denetimle sürer
            return {"durum": "atlandi"}
        finally:
            shutil.rmtree(d, ignore_errors=True)

    # AkilliDuzeltici'nin yapay zekâ aşaması bu üç işlevi kullanır
    def _sozdizimi_durumu(self, kod):
        h = self.program(kod).hatalar
        return {"satir": h[0].satir, "mesaj": " ".join([h[0].ileti] + h[0].notlar), "tip": h[0].kod} if h else None

    def _calistir(self, kod):
        return {"durum": "ok"}             # yapay zekâya yalnızca denetçinin bulduğu yanlışlar sorulur

    @staticmethod
    def _daha_iyi(yeni, eski, kayma=0):
        return False

    def _riskler(self, kod):
        return tyd_riskleri(kod, self.dizin)

    def _ai_kodu_al(self, cevap):
        """Yapay zekâ yalnızca yanlış olan satırlara (ve komşularına) dokunabilir."""
        aday = super()._ai_kodu_al(cevap)
        if not aday:
            return None
        eski = self.program(self._ai_girdisi)
        yerler = {t.satir + i for t in eski.hatalar for i in (-1, 0, 1)}
        aday = aday.strip("\n") + "\n"
        for tur, a1, a2, _b1, _b2 in difflib.SequenceMatcher(
                None, [s.rstrip() for s in eski.satirlar], [s.rstrip() for s in aday.split("\n")],
                autojunk=False).get_opcodes():
            if tur != "equal" and any(eski.satirlar[i].strip() and i + 1 not in yerler for i in range(a1, a2)):
                return None
        return aday

    def _ai_istemi(self, kod, hata):
        self._ai_girdisi = kod
        return (
            "Aşağıdaki program TYD (Türkçe Yazılım Dili) ile yazılmış. TYD Python değildir; kısa örneği:\n"
            "```tyd\nkomut iki_kat(x):\n    ver x * 2\nl = liste(3, 5)\nl.ekle(iki_kat(4))\n"
            "l içindeki her n için:\n    eğer n > 4 ve n <> 8:\n        yazdır \"büyük\", n\n"
            "    değilse:\n        yazdır \"{n} küçük\"\naralık(1, 3) içindeki her i için:\n    yazdır l.öğe(i)\n"
            "i = 0\ni < 3 iken:\n    i = i + 1\ns = sözlük(\"Ece\": 90)\nyazdır s.al(\"Ece\"), uzunluk(l)\n```\n"
            "Köşeli parantez, == ve += yoktur; listede sıra 1'den başlar; aralık son sayıyı içerir.\n"
            "Programda bir hata var; hatayı KESİNLİKLE gider.\nKurallar:\n"
            "- Programın amacını, yapısını, adlarını ve çıktı metinlerini koru; en az değişikliği yap.\n"
            "- Yanıtında YALNIZCA programın tamamını içeren tek bir kod bloğu ver, açıklama yazma.\n\n"
            f"Hata: {hata}\n\n```tyd\n{kod}\n```")

    # ------------------------------------------------------------------ akış
    def calistir(self, kod):
        bas = time.time()
        self._son_an = bas + _AZAMI_SURE
        asil = (kod or "").replace("\r\n", "\n").replace("\r", "\n")
        if not asil.strip():
            return {"ok": False, "hata": "Düzeltilecek kod bulunamadı."}
        n = len(asil.splitlines())
        self.dusun(f"📖 {n} satırlık TYD programını okuyorum…")
        kod = self._asil = self._temizle(asil)
        p = self.program(kod)
        if p.hatalar:
            self.dusun(f"🔎 {len(p.hatalar)} yanlış buldum; her birini deneyerek düzeltiyorum…")
            suslu = suslu_satir(kod)
            d = susludan(p)
            if d is not None and self.program(d.kod).sozdizimi < p.sozdizimi:
                kod = self._uygula(p, d, "sozdizimi")
            elif suslu or js_satiri(kod):       # yarım yamalak çevirmek kodu daha da karıştırır
                n, ileti, oneri = (suslu, SUSLU_ILETI, SUSLU_ONERI) if suslu else (js_satiri(kod), JS_ILETI, JS_ONERI)
                self._uyari_ekle(n, ileti, oneri, "hata", "sozdizimi")
                return self._rapor(asil, kod, {"durum": "sozdizimi", "metin": f"{n}. satır: {ileti}"},
                                   time.time() - bas)
        kod = self._komuta_verileni_duzelt(self._hatalari_duzelt(kod))
        if self.program(kod).hatalar:
            kod = self._ai_asamasi(kod)
        if not self.program(kod).hatalar:
            kod = self._uyarilari_duzelt(kod)
            kod = self._sessizleri_duzelt(kod)
            kod = self._girdiyi_duzelt(kod)
            kod = self._tirnagi_duzelt(kod)
        son = self._sonuc(kod)
        return self._rapor(asil, kod, son, time.time() - bas)

    def _temizle(self, kod):
        """Sekmeler ve görünmeyen karakterler (başka yerden yapıştırılan kod)."""
        yeni = _GORUNMEZ.sub("", kod).replace("\u00a0", " ").replace("\u3000", " ")
        if yeni != kod:
            self._duzeltme_ekle(Bulgu(None, "Görünmeyen karakterler temizlendi",
                                      "Kod başka bir yerden yapıştırılınca araya gözle görülmeyen karakterler "
                                      "karışabilir; program onları tanımaz.", 0.99, "temizlik"))
        satirlar = yeni.split("\n")
        if any("\t" in s[:len(s) - len(s.lstrip())] for s in satirlar):
            def bas(s):
                govde = s.lstrip(" \t")
                return s[:len(s) - len(govde)].expandtabs(4) + govde
            satirlar = [bas(s) for s in satirlar]
            self._duzeltme_ekle(Bulgu(None, "Sekmeler 4 boşluğa çevrildi",
                                      "TYD'de içeride olan satırların başına sekme değil 4 boşluk konur; ikisi "
                                      "karışınca satırlar aynı hizada görünür ama değildir.", 0.99, "temizlik"))
        return "\n".join(satirlar)

    # ----------------------------------------------------------- yanlışlar
    def _hatalari_duzelt(self, kod):
        bakilan, toplu = set(), set()
        for _ in range(_AZAMI_DUZELTME):
            p = self.program(kod)
            if not p.hatalar or self._suresi_doldu():
                break
            if len(p.hatalar) >= 4 and kod not in toplu:
                toplu.add(kod)
                kod2 = self._birlikte_duzelt(p)
                if kod2 is not None:
                    kod = kod2
                    continue
            yeni = None
            sirali = sorted(p.hatalar, key=lambda t: (t.kod[3:5] not in ("00", "01"), t.kod == "TYD0104", t.satir))
            python = siniftan(p)
            if python is None or not self._uygun_mu(p, None, python):
                python = pythondan(p)
            if python is not None and self._uygun_mu(p, None, python):
                yeni = python
            for t in sirali if yeni is None else ():
                anahtar = (t.kod, t.asil_ileti, p.satirlar[t.satir - 1] if t.satir <= len(p.satirlar) else "")
                if anahtar in bakilan or self._suresi_doldu():
                    continue
                yeni = next((d for d in self._adaylar(p, t) if self._uygun_mu(p, t, d)), None)
                if yeni is not None:
                    break
                bakilan.add(anahtar)
            if yeni is None:
                break
            kod = self._uygula(p, yeni, "sozdizimi" if p.sozdizimi else "anlam")
        return kod

    def _birlikte_duzelt(self, p):
        """Çok yanlışlı programda birbirinden bağımsız satırlar bir seferde düzeltilir (her biri için programı baştan
        denetlemek uzun programda yavaştır). Denetimden geçemeyen satır geri alınır, sonra tek tek bakılır."""
        secilen = {}
        for t in p.hatalar:
            if t.kod in ("TYD0104", "TYD0201") or t.satir in secilen:
                continue
            d = next(self._adaylar(p, t), None)
            yeni = d.kod.split("\n") if d is not None else []
            if len(yeni) == len(p.satirlar) and [i + 1 for i, (a, b) in enumerate(zip(p.satirlar, yeni)) if a != b] \
                    == [t.satir]:
                secilen[t.satir] = (d, yeni[t.satir - 1])
        for _ in range(3):
            if len(secilen) < 3:
                return None
            satirlar = list(p.satirlar)
            for n, (_d, metin) in secilen.items():
                satirlar[n - 1] = metin
            y = self.program("\n".join(satirlar))
            hatali = {x.satir for x in y.hatalar}
            # Düzelen satırların altından yeni yanlışlar görünebilir; düzeltilen satır ve altındaki sağlam olmalı.
            komsu = {next((i for i in range(n + 1, len(satirlar) + 1) if satirlar[i - 1].strip()), 0) for n in secilen}
            if not hatali & (set(secilen) | komsu - {x.satir for x in p.hatalar}) and y.ilk_takilan >= p.ilk_takilan:
                for n in sorted(secilen):
                    d, metin = secilen[n]
                    self._uygula(p, Duzeltme(p.satir_koy(n, metin), n, d.baslik, d.aciklama, d.guven,
                                              tahmin=d.tahmin), "sozdizimi")
                return y.kod
            secilen = {n: v for n, v in secilen.items() if not hatali & {n, next(
                (i for i in range(n + 1, len(satirlar) + 1) if satirlar[i - 1].strip()), 0)}}
        return None

    def _adaylar(self, p, t):
        for d in self._butun_adaylar(p, t):
            if d.kalip or not zararli(p, d):
                yield d

    def _butun_adaylar(self, p, t):
        yield from kaliplar(p, t)
        yield from adaylar(p, t)
        yield from satirin_sessizleri(p, t)
        if t.kod == "TYD0201":
            yield from self._ad_onerisi(p, t)
        elif t.kod not in _ONERISIZ and not kolun_basi(p, t) and not (
                t.kod == "TYD0507" and any(d.tur == "Ad" and len(p.adlar(d.ad)) > 1 for d in p.tam(t))):
            for (s1, c1, s2, c2), metin, aciklama in t.oneriler:
                yeni = p.yama([(p.yer(s1, c1), p.yer(s2, c2), metin)])
                sonraki = metin.strip().split("\n")[0]
                baslik = "Satır içeri alındı" if metin and not metin.strip() and (s1, c1) == (s2, c2) else \
                    "Gereksiz satır silindi" if not metin.strip() and s1 == s2 else (
                    aciklama.rstrip(".") if not sonraki else f"Şöyle yazıldı: {sonraki[:90]}")
                yield Duzeltme(yeni, t.satir, baslik, " ".join([t.ileti] + t.notlar), 0.9, t.kod == "TYD0210",
                               tahmin=bloga_alinan(p, yeni))
        yield from tek_basina_onar(p, t)
        yield from topluca(p, t)

    def _ad_onerisi(self, p, t):
        """Bilinmeyen ad: yalnızca tek bir ada açıkça benziyorsa düzeltilir."""
        d = next((x for x in reversed(p.tam(t)) if x.tur == "Ad"), None)
        if d is None:
            return
        ad = d.ad
        if ayri_deger_olabilir(p, ad) or anlasilmayan_tanim(p, ad):
            return
        bilinen = list(p.bilgi.program_degerleri) + list(p.bilgi.islevler) + list(p.bilgi.turler) \
            + [a for a, _d in p.bilgi.alanlar] + [h.ad for h in p.hepsi("Hesapla")] \
            + ["doğru", "yanlış", "sözlük"]
        if any(a.tur == "Dene" for a in p.atalar(d)):
            bilinen.append("hata")
        islev = next((a for a in p.atalar(d) if a.tur == "Islev"), None)
        if islev is not None:
            bilinen += [g.ad for g in islev.girdiler]
            bilinen += [x.hedef.ad for x in p.hepsi("Atama") if x.hedef.tur == "Ad" and islev in p.atalar(x)]
        bilinen += [x.degisken for x in p.hepsi("Her", "EkranHer") if x in p.atalar(d)] + list(YERLESIKLER)
        es = benzer(ad, bilinen)
        if es is not None and not (es[1] in YERLESIKLER and not p.atamalar(es[1]) and deger_yerinde(p, d)):
            uzaklik, dogru = es
            guven = 0.96 if not uzaklik else 0.9 if uzaklik == 1 else 0.84
            if p.tanimsiz_kullanim_yok(dogru) and p.atamalar(dogru) and len(p.adlar(ad)) > 1 and dogru not in YERLESIKLER:
                # puaı = 65 ... puan, puan: yanlış yazılan, bir kez geçen tanımdır
                yield Duzeltme(p.yeniden_adlandir(dogru, ad), t.satir, f"Ad düzeltildi: {dogru} → {ad}",
                               f"Programın geri kalanında \"{ad}\" yazıyor. Bir ad her yerde harfi harfine aynı "
                               "yazılır.", guven)
            hepsi = p.adlar(ad) if not p.atamalar(ad) else [d]
            yield Duzeltme(p.degistir(*[(x, dogru) for x in hepsi]), t.satir, f"Ad düzeltildi: {ad} → {dogru}",
                           f"\"{ad}\" diye bir şey yok, \"{dogru}\" var. Bir ad her yerde harfi harfine aynı "
                           "yazılır.", guven)
        # yazdır Merhaba: büyük harfle başlayan, başka yerde geçmeyen sözcük yazıdır
        baba = p.baba(d)
        if ad[:1].isupper() and len(p.adlar(ad)) == 1 and baba is not None and (
                baba.tur in ("Yazdir", "Oge") or baba.tur == "Atama" and baba.deger is d
                or baba.tur == "Ikili" and baba.op == "+" and "yazı" in (p.tip(baba.sol), p.tip(baba.sag))
                or baba.tur == "Cagri" and baba.hedef is not d and p.tip(d) != "komut"):
            yield Duzeltme(p.degistir((d, f'"{ad}"')), t.satir, f"Yazı tırnağa alındı: \"{ad}\"",
                           "Yazılar çift tırnak içinde olur; tırnaksız sözcük bir değerin adı sanılır.", 0.82)

    def _uygun_mu(self, p, t, d) -> bool:
        """Aday yanlışı gideriyor ve yenisini çıkarmıyor mu?"""
        if d.kod == p.kod or belli_yanlis(p, d.kod):
            return False
        y = self.program(d.kod)
        if d.kesin and t is not None and not any(x.satir <= t.satir for x in y.hatalar):
            return True
        if d.kalip:                     # satır artık anlaşılıyor; içinde ad ya da tür yanlışı kaldıysa sıradaki turda bakılır
            eski, yeni = ([x.satir for x in q.hatalar if x.kod[3:5] in ("00", "01")] for q in (p, y))
            return t.satir not in yeni and (len(yeni) < len(eski) or min(yeni, default=10 ** 9) > min(eski, default=0))
        if not y.puan < p.puan:
            # kullan satırı düzelince başka bir satırın yanlışı değişik görünebilir; yeri aynıysa sorun değil
            if t is not None and t.kod != "TYD0108" and y.sozdizimi and y.ilk_takilan == t.satir <= p.ilk_takilan \
                    and len(y.hatalar) <= len(p.hatalar) and next(
                        x.kod for x in y.hatalar if x.satir == t.satir) == "TYD0108":
                return True             # deilse: → değilse: (altındaki satır da içeri alınacak, sıradaki yanlış o)
            kalan = {x.satir for x in p.hatalar if x is not t}
            return len(y.hatalar) < len(p.hatalar) and {x.satir for x in y.hatalar} <= kalan
        if t is None:
            return True
        eski = {(x.kod, x.asil_ileti) for x in p.hatalar}
        yeni = [x for x in y.hatalar if (x.kod, x.asil_ileti) not in eski]
        if any(x.satir == t.satir and x.kod == t.kod for x in yeni):
            return False
        if not yeni:
            return True
        # Satır artık anlaşıldığı için ortaya çıkan ad yanlışları olabilir; ama düzeltilen satırda anlam
        # yanlışı kalıyorsa (listeyi bölmek gibi) düzeltme büyük olasılıkla yanlıştır.
        degisen = {i + 1 for i, (a, b) in enumerate(zip(p.satirlar, y.satirlar)) if a != b}
        if not d.kesin and any(x.satir in degisen and x.kod[3:5] in ("00", "03")
                               and "sayıya(" not in x.metin() for x in yeni):       # girdi: sırası gelince
            return False
        # Altındaki bloğun hizasını bozan aday satırı düzeltmemiştir.
        alt = next((i + 1 for i in range(max(degisen, default=0), len(y.satirlar)) if y.satirlar[i].strip()), 0)
        bicim = [(s.rstrip()[-1:] == ":", len(s) - len(s.lstrip())) for q in (p, y) for i in degisen
                 for s in q.satirlar[i - 1:i]]
        if bicim[:len(degisen)] != bicim[len(degisen):] and not d.kesin and any(
                x.satir == alt and x.kod in ("TYD0004", "TYD0109") for x in yeni):
            return False
        return p.sozdizimi > 0

    def _uygula(self, p, d, kategori):
        eski, yeni = p.satirlar, d.kod.split("\n")
        aciklama, tahmin = d.aciklama, d.tahmin
        if len(eski) == len(yeni):
            fark = [(a.strip(), b.strip()) for a, b in zip(eski, yeni) if a != b]
            if len(fark) == 1 and fark[0][0] != fark[0][1] and max(map(len, fark[0])) <= 120:
                aciklama += f"\nÖnce: {fark[0][0]}\nŞimdi: {fark[0][1]}"
                m = re.match(r'([^"]*"[^",]+)"(,[^"]*)$', fark[0][1])       # yazdır "Yaşın, yaş
                if m and m[1] + m[2] == fark[0][0]:
                    tahmin = tahmin or f"Virgülden sonrası da yazının içindeyse tırnağı en sona koy: {fark[0][0]}\""
        self._duzeltme_ekle(Bulgu(d.satir, d.baslik, aciklama, d.guven, kategori))
        alt = girinti_adayi(p, d)
        if tahmin or alt is not None:
            degisen = next((b for a, b in zip(eski, yeni) if a != b), "") if len(eski) == len(yeni) else next(
                (b for i, b in enumerate(yeni) if i >= len(eski) or b != eski[i]), "")
            self._tahminler.append((degisen, tahmin or "Yalnızca bu satırı içeri aldım. Altındaki satır da bu bloğun içinde "
                                    f"olacaksa onun başına da 4 boşluk koy: {alt.strip()[:60]}", alt))
        return d.kod

    # ----------------------------------------------------------- uyarılar ve sessiz yanlışlar
    def _uyarilari_duzelt(self, kod):
        bakilan = set()
        while not self._suresi_doldu():
            p = self.program(kod)
            yeni = None
            for t in p.teshisler:
                anahtar = (t.kod, t.asil_ileti, t.satir)
                if t.onem == "hata" or anahtar in bakilan:
                    continue
                for d in adaylar(p, t):
                    y = self.program(d.kod)
                    if not y.hatalar and len(y.teshisler) < len(p.teshisler):
                        yeni = d
                        break
                if yeni is not None:
                    break
                bakilan.add(anahtar)
            if yeni is None:
                return kod
            kod = self._uygula(p, yeni, "anlam")
        return kod

    def _sessizleri_duzelt(self, kod):
        reddedilen = set()
        while not self._suresi_doldu():
            p = self.program(kod)
            yeni = None
            for d in sessiz(p):
                if d.kod in reddedilen or d.kod == kod:
                    continue
                y = self.program(d.kod)
                if y.hatalar or len(y.teshisler) > len(p.teshisler) or d.durursa and not self._burada_duruyor(p, d) \
                        or self._bozdu_mu(kod, d):
                    reddedilen.add(d.kod)
                    continue
                yeni = d
                break
            if yeni is None:
                return kod
            kod = self._uygula(p, yeni, "anlam")
        return kod

    def _burada_duruyor(self, p, d) -> bool:
        """Program gerçekten bu satırda bu iletiyle mi duruyor? (olmayan adı bilerek soran program durmaz)"""
        s = self.dene(p.kod)
        if s["durum"] == "hata":
            return s["satir"] == d.satir and d.durursa in s["mesaj"]
        return s["durum"] == "atlandi" and not p.hepsi("Dene")

    def _tirnagi_duzelt(self, kod):
        """Program, tırnaklı yazılmış bir sayı (ya da "doğru") yüzünden duruyorsa: hangisi tırnaktan çıkınca sonuna kadar
        gidiyor, denenerek bulunur. Birden çoğu uyuyorsa hangisi olduğu bilinemez, dokunulmaz."""
        s = self.dene(kod)
        mantik = s["durum"] == "hata" and _MANTIK_YERINE_YAZI.search(s["mesaj"])
        if s["durum"] != "hata" or not (mantik or _SAYI_YERINE_YAZI.search(s["mesaj"])):
            return kod
        p = self.program(kod)
        adaylar_ = tirnakli_degerler(p, bool(mantik))
        if len(adaylar_) > 6:
            return kod
        olan = [d for d in adaylar_ if self._girdi_uygun_mu(p, d)]
        return self._uygula(p, olan[0], "calisma") if len(olan) == 1 else kod

    def _girdiyi_duzelt(self, kod):
        """Program, sorulan soruya verilen cevap yazı kaldığı için duruyorsa (komuta verilip orada çarpılan girdi gibi):
        hangi girdi sayıya çevrilince program sonuna kadar gidiyor, denenerek bulunur."""
        s = self.dene(kod)
        if s["durum"] != "hata" or not s.get("girdili") or not _SAYI_YERINE_YAZI.search(s["mesaj"]):
            return kod
        p = self.program(kod)
        tekler = yazi_girdileri(p)
        if not 1 <= len(tekler) <= 4:
            return kod
        olan = [d for d in tekler if self._girdi_uygun_mu(p, d)]
        if not olan and len(tekler) > 1:
            olan = [d for d in yazi_girdileri(p, hepsi=True) if self._girdi_uygun_mu(p, d)]
        return self._uygula(p, olan[0], "calisma") if len(olan) == 1 else kod

    def _komuta_verileni_duzelt(self, kod):
        """toplam(notlar), notlar'da girdi(...) var: denetçi hazır komuta verilen yazıyı söyledi ama nerede sayıya
        çevrileceği belli değil. _tirnagi_duzelt ve _girdiyi_duzelt gibi denenerek bulunur."""
        p = self.program(kod)
        if not p.hatalar or any(t.kod != "TYD0321" for t in p.hatalar):
            return kod
        for adaylar_ in (tirnakli_degerler(p), yazi_girdileri(p), yazi_girdileri(p, hepsi=True)):
            olan = [d for d in adaylar_ if self._girdi_uygun_mu(p, d)] if len(adaylar_) <= 6 else []
            if olan:
                return self._uygula(p, olan[0], "anlam") if len(olan) == 1 else kod
        return kod

    def _girdi_uygun_mu(self, p, d) -> bool:
        y = self.program(d.kod)
        return not self._suresi_doldu() and not y.hatalar and len(y.teshisler) <= len(p.teshisler) \
            and self.dene(d.kod)["durum"] == "ok" and not any(True for _ in sessiz(y))

    def _bozdu_mu(self, once, d) -> bool:
        """Düzeltmeden sonra program eskisinden kötü mü çalışıyor?"""
        b = self.dene(d.kod)
        sira = {"hata": 0, "zaman_asimi": 0, "atlandi": 1, "girdi": 1, "ok": 2}
        if d.kesin or sira.get(b["durum"], 1) == 2:      # eskisini çalıştırmaya gerek yok
            return b["durum"] == "zaman_asimi"
        a = self.dene(once)
        if b.get("girdili"):
            return a["durum"] == "ok"
        return sira.get(b["durum"], 1) < sira.get(a["durum"], 1)

    # ----------------------------------------------------------- sonuç
    @staticmethod
    def _asil_yanlislar(p):
        """Başka bir satırın yanlışından doğan iletiler gösterilmez: değeri anlaşılmayan satırda verilen ad, üstündeki
        satır anlaşılmadığı için hizası bozuk sanılan satır."""
        anlasilmayan = [t.satir for t in p.hatalar if t.kod[3:5] in ("00", "01") and t.kod != "TYD0004"]
        verilen = {m[1] for n in anlasilmayan if n <= len(p.satirlar)
                   for m in [re.match(r"\s*(?:sabit |hesapla )?(\w+)\s*=", p.satirlar[n - 1])] if m}
        kalan = [t for t in p.hatalar if not (
            t.kod == "TYD0004" and any(n < t.satir for n in anlasilmayan) and yeri_dogru(p, t.satir - 1)
            or t.kod == "TYD0201" and any(t.asil_ileti.startswith(f'"{ad}"') for ad in verilen))]
        return kalan or p.hatalar

    def _tahminleri_anlat(self, kod):
        satirlar = kod.split("\n")
        for metin, oneri, alt in self._tahminler:
            n = next((i for i, s in enumerate(satirlar) if s == metin), None)
            if n is None or alt is not None and (n + 1 >= len(satirlar) or satirlar[n + 1] != alt):
                continue                        # satır sonradan yine değişti ya da altındaki de içeri alındı
            self._uyari_ekle(n + 1, f"Burada ne istediğini tahmin ettim: {metin.strip()[:80]}", oneri, "bilgi")

    def _ozet(self, son, n, hata_uyari):
        k = len(self.uyarilar) - self._yazim_notu
        if son["durum"] != "ok":
            if n:
                return f"{n} sorunu düzelttim ama iş bitmedi: bakman gereken {k} yer daha var, aşağıda anlattım."
            return f"Kodunu değiştirmedim. Bakman gereken {k} yer var; ne yapabileceğini aşağıda anlattım."
        if n and k:
            return f"{n} sorun buldum ve düzelttim. {k} yere bir de sen bak; nedenini aşağıda yazdım."
        if n:
            return f"{n} sorun buldum ve düzelttim; " + (
                "kod artık hatasız çalışıyor." if son.get("denendi") else "denetleyince başka yanlış görmedim.")
        if k:
            return f"Kodunu değiştirmedim ama {k} yere bir bak; nedenini aşağıda yazdım."
        return "Kodda düzeltilmesi gereken bir hata bulamadım. 👍"

    def _sonuc(self, kod):
        p = self.program(kod)
        hatalar = self._asil_yanlislar(p)
        for t in hatalar[:12]:
            oneri = olasilik(p, t)
            if not oneri:
                oneri = anlat(t)
                (s1, c1, s2, c2), metin, _a = t.oneriler[0] if t.oneriler else ((1, 1, 1, 1), "", "")
                if metin.strip() and t.kod not in _ONERISIZ:
                    d = Duzeltme(p.yama([(p.yer(s1, c1), p.yer(s2, c2), metin)]), t.satir, "", "")
                    if not zararli(p, d) and not any(x.satir == t.satir and x.kod[3:5] in ("00", "01")
                                                     for x in self.program(d.kod).hatalar):
                        oneri = (oneri + " " if oneri else "") + f"Belki: {metin.strip()[:90]}"
            self._uyari_ekle(t.satir, " ".join([t.ileti] + t.notlar), oneri, "hata", "sozdizimi")
        for t in p.teshisler:
            if t.onem != "hata" and t.kod not in _SESSIZ_BILGILER and not (t.kod == "TYD0908" and p.sozdizimi):
                self._uyari_ekle(t.satir, " ".join([t.ileti] + t.notlar), anlat(t), "bilgi")
                self._yazim_notu += t.kod == "TYD0901"
        soylenen = {u.satir for u in self.uyarilar}
        for satir, mesaj, oneri in () if p.hatalar else suphe(p):
            if satir not in soylenen:
                self._uyari_ekle(satir, mesaj, oneri, "bilgi")
        self._tahminleri_anlat(kod)
        if p.hatalar:
            t = hatalar[0]
            kalan = f" (toplam {len(hatalar)} yer)" if len(hatalar) > 1 else ""
            return {"durum": "sozdizimi", "metin": f"{t.satir}. satır hâlâ düzeltilmeli{kalan}: {t.ileti}"}
        if p.bilgi.pencereler or p.bilgi.oyun:
            ne = "Oyunu" if p.bilgi.oyun else "Pencereli programı"
            return {"durum": "ok", "metin": f"{ne} baştan sona denetledim, yanlış görmedim. Nasıl göründüğüne bakmak için "
                                             "Çalıştır'a (F5) bas."}
        s = self.dene(kod)
        if s["durum"] == "ok":
            return {"durum": "ok", "denendi": True, "metin": "Programı baştan sona çalıştırıp denedim, hatasız bitti."
                    + (" Sorulara cevap olarak 1, 2, 3 ... yazdım." if s.get("soru") else "")}
        if s["durum"] == "hata":
            girdi = bool(s.get("girdili") or p.bilgi.baglar or any(
                c.hedef.tur == "Ad" and c.hedef.ad == "girdi" for c in p.hepsi("Cagri")))
            oneri = _GIRDI_ONERISI if girdi and _SAYI_YERINE_YAZI.search(s["mesaj"]) else next(
                (o for k, o in _CALISMA_ANLAT if re.search(k, s["mesaj"])), "")
            if s.get("girdili"):
                self._uyari_ekle(s["satir"] or None, f"Sorulara 1, 2, 3 ... diye cevap verince program burada durdu: "
                                 f"{s['mesaj']}", oneri, "uyari", "calisma")
                return {"durum": "ok", "metin": "Denetlerken yanlış görmedim; ama program verilen cevaba göre durabilir."}
            self._uyari_ekle(s["satir"] or None, s["mesaj"], oneri, "hata", "calisma")
            return {"durum": "hata", "metin": f"Program {s['satir']}. satırda duruyor: {s['mesaj']}"}
        if s["durum"] == "zaman_asimi":
            self._uyari_ekle(s.get("satir") or None, "Program çok uzun sürdü; büyük olasılıkla bitmeyen bir döngü var.",
                             "iken döngüsünün içinde, koşuldaki değeri değiştiren bir satır (i = i + 1) ya da dur olmalı.",
                             "uyari", "calisma")
            return {"durum": "zaman_asimi", "metin": f"Program {_CALISMA_SURESI:g} saniyede bitmedi; en son "
                                                     f"{s.get('satir')}. satırdaydı."}
        if s["durum"] == "girdi":
            return {"durum": "ok", "metin": "Denetlerken yanlış görmedim. Kullanıcıdan cevap beklediği için programı sonuna "
                                            "kadar deneyemedim."}
        neden = "Güvenlik için programı çalıştırmadım; " if self.python_hata else ""
        return {"durum": "ok", "metin": f"{neden}programı baştan sona denetledim, yanlış görmedim."}


def duzelt(core, kod, progress_callback=None, calistir=True, dosya: Optional[str] = None) -> dict:
    """Akıllı Düzelt (TYD). Beklenmedik bir iç yanlışta kod değiştirilmeden Türkçe bir ileti döner."""
    dizin = os.path.dirname(dosya) if dosya and os.path.isabs(dosya) else None
    try:
        return TydDuzeltici(core, progress_callback, calistir, dizin).calistir(kod)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        return {"ok": False, "hata": "Bu programa bakarken bir sorun çıktı; kodun değiştirilmedi."}
