"""TYD dili (.tyd) bağdaştırıcısı."""
import filecmp
import os
import re
import shutil
import unicodedata

try:
    from ..ast_katmani import DogrulamaHatasi, DogrulamaSonucu, turkod_a_benziyor
    from ..tyd.cozumleyici import cozumle
    from ..tyd.denetci import denetle
    from ..tyd.onarim import acikla, onar
    from ..tyd.uretici import Uretici, dugumler, pythona
    from ..tyd.agac import Dugum
    from ..tyd.teshis import Teshis, ileti
    from . import Dil
except ImportError:  # paketsiz çalıştırma
    from ast_katmani import DogrulamaHatasi, DogrulamaSonucu, turkod_a_benziyor  # type: ignore
    from tyd.cozumleyici import cozumle  # type: ignore
    from tyd.denetci import denetle  # type: ignore
    from tyd.onarim import acikla, onar  # type: ignore
    from tyd.uretici import Uretici, dugumler, pythona  # type: ignore
    from tyd.agac import Dugum  # type: ignore
    from tyd.teshis import Teshis, ileti  # type: ignore
    from diller import Dil  # type: ignore

_CALISMA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "tyd", "calisma.py")
# Alan kitaplıkları (kullan yapay_zekâ): çalıştırma klasörüne _tyd_<ad>.py olarak kopyalanır.
_KITAPLIK = os.path.join(os.path.dirname(_CALISMA), "kitaplik")
_KITAPLIKLAR = {"yapay_zeka.py": "_tyd_yapay_zeka.py", "standart.py": "_tyd_standart.py"}


def _python_gerekir(agac, bilgi, hedef="ara"):
    """Pencereli program (hedef "oynatıcı") / önizleme ("ara") Python'suz çalışabilir mi?
    kullan "x.tyd" kitaplıkları ve TYD yedekli köprüler programla birleştirilir; dosya ve tarih
    hazır kitaplıklarının oynatıcıda Dart karşılığı vardır (tyd/birlestir.py)."""
    try:
        from ..tyd.birlestir import python_gerekir
    except ImportError:
        from tyd.birlestir import python_gerekir  # type: ignore
    return python_gerekir(agac, bilgi, hedef)


def _cozumle_denetle(kod, dizin=None, birlestir=True):
    """birlestir: aynı satırdaki yazım ve ad yanlışı tek öneride verilsin mi (editör için)"""
    try:
        agac, teshisler = cozumle(kod or "")
    except RecursionError:          # son çare: çözümleyici sınırı zaten koruyor
        agac, _ = cozumle("")
        teshisler = [Teshis("TYD0112", 1, 1, 1, 2, ileti("TYD0112"))]
    bilgi, ek = denetle(agac, dizin, tam=not teshisler)
    if any(t.onem == "hata" for t in teshisler):
        # Anlaşılmayan satırlar deneyerek onarılır: ileti asıl nedeni söyler, öteki satırlar
        # onarılmış programa göre denetlenir (doğru satırlar boşuna kızarmaz).
        onarilan, bulunan = onar(kod or "")
        if bulunan:
            satirlar = {t.satir for t in bulunan}
            agac2, t2 = cozumle(onarilan)
            ek2 = denetle(agac2, dizin, tam=not t2)[1]
            if birlestir and not t2:      # hâlâ anlaşılmayan satır varsa ad orada tanımlanmış olabilir
                _birlestir(bulunan, ek2, (kod or "").split("\n"), onarilan.split("\n"))
            teshisler, ek = bulunan, [t for t in t2 + ek2 if t.satir not in satirlar]
    teshisler = teshisler + ek
    teshisler.sort(key=lambda t: (t.satir, t.sutun))
    if any(t.onem == "hata" for t in teshisler):
        teshisler = acikla(kod or "", teshisler)
        if turkod_a_benziyor(kod or ""):
            next(t for t in teshisler if t.onem == "hata").notlar.append(
                "Bu program TürKod diliyle yazılmışa benziyor; öyleyse onu .trpy uzantılı bir dosyaya koy.")
    return agac, bilgi, teshisler


# Onarılan satırda kalan ve önerisi olan ad yanlışları: tek ileti ve tek öneride birleşir.
_AD_YANLISLARI = {"TYD0201", "TYD0306", "TYD0308", "TYD0502", "TYD0503", "TYD0504", "TYD0505"}


def _birlestir(onarilanlar, denetimden, asil, onarilan):
    """eğer sıcakık > 30 (hem : eksik hem ad yanlış): öneri ikisini birden düzeltir."""
    for t in onarilanlar:
        if t.kod == "TYD0154":      # notlar.ekle60): eksik olan ( idi; adı düzeltmek 60'ı silerdi
            continue
        e = next((e for e in denetimden if e.satir == t.satir and e.kod in _AD_YANLISLARI and e.oneriler), None)
        if e is None:
            continue
        (s, bas, s2, bit), metin, _aciklama = e.oneriler[0]
        if s == s2 == t.satir:
            satir = onarilan[s - 1]
            yeni = satir[:bas - 1] + metin + satir[bit - 1:]
            t.notlar += [e.ileti] + e.notlar
            t.oneriler = [((s, 1, s, len(asil[s - 1].rstrip("\r")) + 1), yeni, f"Şöyle yaz: {yeni.strip()}")]


def _teshis_sozlugu(t):
    return {
        "kod": t.kod,
        "onem": t.onem,
        "satir": t.satir,
        "sutun": t.sutun,
        "bitis_satir": t.bitis_satir,
        "bitis_sutun": t.bitis_sutun,
        "mesaj": " ".join([t.ileti] + t.notlar),
        "oneriler": [{"aralik": list(a), "metin": m, "aciklama": ac}
                     for a, m, ac in t.oneriler],
    }


def dogrula(kod, dizin=None):
    agac, bilgi, teshisler = _cozumle_denetle(kod, dizin)
    hatalar = [t for t in teshisler if t.onem == "hata"]
    sonuc = DogrulamaSonucu(
        basarili=not hatalar,
        hatalar=[DogrulamaHatasi(" ".join([t.ileti] + t.notlar), t.satir, t.sutun)
                 for t in hatalar],
        python_kodu=pythona(agac, bilgi) if not hatalar else "",
    )
    sonuc.teshisler = [_teshis_sozlugu(t) for t in teshisler]
    return sonuc


def pythona_cevir(kod, yerel_moduller=None):
    agac, bilgi, teshisler = _cozumle_denetle(kod)
    hatalar = [t for t in teshisler if t.onem == "hata"]
    if hatalar:
        raise ValueError(hatalar[0].metin())
    return pythona(agac, bilgi)


def ifade_cevir(ifade, baglam=""):
    """Hata ayıklayıcının izleme/koşul ifadesini Python ifadesine çevirir."""
    ifade = " ".join((ifade or "").split())
    if not ifade:
        return ""
    kaynak = (baglam or "").rstrip("\n") + "\nizlenen_ifade__ = " + ifade + "\n"
    try:
        agac, _ = cozumle(kaynak)
        bilgi, _ = denetle(agac)
        son = agac.deyimler[-1]
        if son.tur != "Atama":
            return ifade
        return Uretici(agac, bilgi).ifade(son.deger)
    except Exception:
        return ifade


def hazirla(kod, kaynak_dizin, hedef_dizin, dosya=None, hata_ayikla=False):
    """Çalıştırma klasörünü hazırlar: çalışma kitaplığı ve `kullan` edilen
    yerel .tyd / .trpy dosyalarının Python karşılıkları. dosya: programın kaydedildiği dosya
    (oyunun kayıt klasörü için). hata_ayikla: pencereli programın mantığı da Python'da çalışır
    (oynatıcı yalnızca çizer), böylece kullanıcının satırlarında durulabilir."""
    try:
        shutil.copyfile(_CALISMA, os.path.join(hedef_dizin, "_tyd_calisma.py"))
        for kaynak, hedef in _KITAPLIKLAR.items():
            shutil.copyfile(os.path.join(_KITAPLIK, kaynak), os.path.join(hedef_dizin, hedef))
        open(os.path.join(hedef_dizin, "_tyd_program.tydmod"), "w").close()      # çalıştırıcı: ana program TYD
    except OSError as e:
        return None, f"Çalışma kitaplığı hazırlanamadı: {e}"
    agac, bilgi, teshisler = _cozumle_denetle(kod, kaynak_dizin)
    if os.environ.get("TYD_TEST") == "1":
        return _test_hazirla(kod, agac, bilgi, kaynak_dizin, hedef_dizin)
    if bilgi.oyun and hata_ayikla:
        return None, ("Oyunlarda satır satır hata ayıklama yok, çünkü oyun ayrı bir oyun motorunda "
                      "çalışır. Bir değeri görmek için o satıra yazdır koy (yazdır puan), sonra oyunu "
                      "Çalıştır ile aç.")
    if bilgi.oyun and not [t for t in teshisler if t.onem == "hata"]:
        return _oyun_hazirla(agac, bilgi, kaynak_dizin, hedef_dizin, dosya)
    sunucu = bilgi.pencereler and (hata_ayikla or _python_gerekir(agac, bilgi, "oynatıcı"))
    if bilgi.pencereler and not sunucu and not [t for t in teshisler if t.onem == "hata"]:
        return _pencereli_hazirla(agac, bilgi, kaynak_dizin, hedef_dizin)
    gorulen = set()
    try:
        python = _derle(kod, kaynak_dizin, hedef_dizin, gorulen, [])
    except _HazirlikHatasi as e:
        return None, str(e)
    if sunucu:
        # Sunucu kipi: mantık bu Python programında çalışır, TYD oynatıcı yalnızca çizer.
        try:
            from .. import platform_katmani
        except ImportError:
            import platform_katmani  # type: ignore
        oynatici = platform_katmani.tyd_oynatici_yolu()
        if not oynatici:
            return None, ("Pencereli TYD programlarını çalıştıran TYD oynatıcı bulunamadı. "
                          "TürKod'u yeniden kurmayı deneyin.")
        python += (f"_tyd_arayuz_baslat(_tyd_ekran, {oynatici!r}, "
                   f"{(kaynak_dizin or os.getcwd())!r})\n")
    ipucu = _yalniz_tanim_ipucu(agac, bilgi)
    if ipucu:
        python += f"import sys as _tyd_sys\nprint({ipucu!r}, file=_tyd_sys.stderr)\n"
    return python, None


def _yalniz_tanim_ipucu(agac, bilgi):
    """Yalnızca komut tanımlayan program hiçbir şey göstermez; acemi neden olmadığını bilsin."""
    komutlar = [d for d in agac.deyimler if d.tur == "Islev"]
    if not komutlar or bilgi.pencereler or any(
            d.tur not in ("Islev", "TurTanim", "Kullan", "KullanAlan", "Hesapla", "Stil", "OgeTanim")
            for d in agac.deyimler):
        return None
    d = next((k for k in komutlar if not k.girdiler), komutlar[0])
    return (f"Bu programda yalnızca tanımlar var; hiçbiri çağrılmadığı için bir şey olmadı. "
            f"Komutu çalıştırmak için en alta şöyle yaz: {d.ad}({', '.join(g.ad for g in d.girdiler)})")


def _trpy_takma_adlari(kod):
    """TürKod çeviricisinin nesne.ad ve f(ad=...) yazılışında değiştirdiği adlar: {"score": "puan"}."""
    try:
        from ..converter import turkce_kodu_donustur
    except ImportError:
        from converter import turkce_kodu_donustur  # type: ignore
    adlar = sorted(set(re.findall(r"[^\W\d]\w*", kod)))
    try:
        satirlar = turkce_kodu_donustur("".join(f"n_.{a}\nf_({a}=1)\n" for a in adlar)).splitlines()
    except Exception:  # noqa: BLE001 - çevrilemeyen sözcük varsa adlar olduğu gibi kalır
        return {}
    if len(satirlar) != 2 * len(adlar):
        return {}
    takma = {}
    for i, a in enumerate(adlar):
        for bicim, s in ((r"n_\.(\w+)", satirlar[2 * i]), (r"f_\((\w+)=1\)", satirlar[2 * i + 1])):
            m = re.fullmatch(bicim, s.strip())
            if m and m[1] != a and m[1].isidentifier():
                takma.setdefault(m[1], a)
    return takma


def trpy_icin_derle(kod, yol, hedef_dizin, gorulen=None):
    """TürKod dilindeki (.trpy) programın içe aktardığı .tyd dosyası: (python, adları, hata).
    Çalışma kitaplığı ve dosyanın kullandığı öteki dosyalar hedef_dizin'e yazılır; bu öteki
    dosyaların yolları gorulen kümesine eklenir."""
    yol = os.path.normpath(yol)
    ad = os.path.basename(yol)
    try:
        agac, bilgi, _t = _cozumle_denetle(kod, os.path.dirname(yol))
        if bilgi.pencereler or bilgi.oyun:
            return None, (), (f"{ad} pencere ya da oyun içeriyor; içe_aktar ile yalnızca komut, tür ve "
                              "değer yazılmış TYD dosyaları kullanılabilir.")
        shutil.copyfile(_CALISMA, os.path.join(hedef_dizin, "_tyd_calisma.py"))
        for kaynak, hedef in _KITAPLIKLAR.items():
            shutil.copyfile(os.path.join(_KITAPLIK, kaynak), os.path.join(hedef_dizin, hedef))
        python = _derle(kod, os.path.dirname(yol), hedef_dizin,
                        set() if gorulen is None else gorulen, [yol])
    except (OSError, _HazirlikHatasi) as e:
        return None, (), str(e).replace(yol, ad)
    takma = _trpy_takma_adlari(kod)
    if takma or bilgi.turler:
        python = python.rstrip("\n") + f"\nfrom _tyd_calisma import _tyd_trpy_adlari\n_tyd_trpy_adlari(globals(), {takma!r})\n"
    return python, [*bilgi.islevler, *bilgi.turler, *bilgi.program_degerleri], None


def _oyun_modulu_mu(yol, gorulen=()):
    """kullan "x.tyd" ile gelen kitaplık (ya da onun kullandığı) oyun motorunu kullanıyor mu?"""
    if yol in gorulen:
        return False
    try:
        with open(yol, encoding="utf-8-sig") as f:
            kod = f.read()
    except OSError:
        return False
    bilgi = _cozumle_denetle(kod, os.path.dirname(yol))[1]
    return bilgi.oyun or any(
        _oyun_modulu_mu(os.path.normpath(os.path.join(os.path.dirname(yol), dosya)), (*gorulen, yol))
        for _ad, dosya, _d in bilgi.moduller if dosya.lower().endswith(".tyd"))


def _motorsuz_deyimler(agac, bilgi, dizin):
    """Oyunun testleri Godot açılmadan, Python'da çalışır: oyunun ekranına, nesnelerine ya da kayıt
    dosyalarına (dolaylı da olsa) bakan deyimler çıkarılır; kalanların kullandığı her ad tanımlıdır."""
    motorlu = {ad for ad, d in bilgi.alanlar if d.python is None and d.alan_adi in ("oyun", "oyun3b", "dosya")}
    for ad, dosya, d in bilgi.moduller:
        if id(d) in bilgi.kopru_dugumleri:
            hedefler = bilgi.kopruler[bilgi.kopru_dugumleri[id(d)]].hedefler
            if "python" not in hedefler and "tyd" not in hedefler:
                motorlu.add(ad)
        elif dizin and dosya.lower().endswith(".tyd") and _oyun_modulu_mu(os.path.normpath(os.path.join(dizin, dosya))):
            motorlu.add(ad)

    def adlar(d):
        yerel = {g.ad for g in d.girdiler} if d.tur == "Islev" else ()
        return {x.ad for x in dugumler(d) if x.tur == "Ad" and x.ad not in yerel}

    def kok(d):
        while d.tur not in ("Ad",) and isinstance(d.alan.get("nesne", d.alan.get("hedef")), Dugum):
            d = d.alan.get("nesne", d.alan.get("hedef"))
        return d.ad if d.tur == "Ad" else None

    def degistirdikleri(d, bakilan):
        """Deyimin ve çağırdığı komutların değer verdiği ya da değiştirdiği adlar."""
        for x in dugumler(d):
            if x.tur == "Atama":
                yield kok(x.hedef)
            elif x.tur == "Her":
                yield x.degisken
            elif x.tur == "Cagri":
                yield kok(x.hedef)                      # engeller.ekle(...)
                if x.hedef.tur == "Ad":                 # doldur(engeller)
                    yield from (kok(a) for a in x.argumanlar)
            elif x.tur == "Ad" and x.ad in bilgi.islevler and x.ad not in bakilan:
                bakilan.add(x.ad)
                yield from degistirdikleri(bilgi.islevler[x.ad], bakilan)

    kullanilan = [(d, adlar(d)) for d in agac.deyimler]
    degerler = bilgi.program_degerleri | set(bilgi.hesaplananlar)
    while True:
        once = len(motorlu)
        for d, k in kullanilan:
            if not k & motorlu:
                continue
            if d.tur in ("Islev", "TurTanim", "Hesapla"):
                motorlu.add(d.ad)
            elif d.tur != "Test":
                motorlu |= {a for a in degistirdikleri(d, set()) if a in degerler}
        if len(motorlu) == once:
            break
    dugum_adi = {id(d): ad for ad, d in bilgi.alanlar} | {id(d): ad for ad, _dosya, d in bilgi.moduller}
    return [d for d, k in kullanilan
            if not k & motorlu and dugum_adi.get(id(d)) not in motorlu and d.tur != "Zamanlayici"]


def _test_hazirla(kod, agac, bilgi, kaynak_dizin, hedef_dizin):
    """turkod test: program sessizce çalışır (pencere açılmaz), sonra test blokları çalışır.
    Oyunda oyun motorunu isteyen testler atlanır ve atlandığı yazılır."""
    atlanan = []

    def ayikla(agac, bilgi):
        kalan = _motorsuz_deyimler(agac, bilgi, kaynak_dizin)
        satirlar = {d.ilk().satir for d in kalan if d.tur == "Test"}
        atlanan.extend(d.ilk().satir for d in agac.deyimler if d.tur == "Test" and d.ilk().satir not in satirlar)
        return Dugum(agac.tur, agac.cocuklar, **{**agac.alan, "deyimler": kalan})

    try:
        python = _derle(kod, kaynak_dizin, hedef_dizin, set(), [], ayikla if bilgi.oyun else None)
    except _HazirlikHatasi as e:
        return None, str(e)
    testler = [(d.ad, d.ilk().satir) for d in agac.deyimler if d.tur == "Test"]
    python += ("_tyd_testleri_calistir([" + ", ".join(
        f"({ad!r}, {'None' if satir in atlanan else f'_tyd_test_{satir}'}, {satir})" for ad, satir in testler) + "])\n")
    return python, None


def python_paketi_hazirla(kod, kaynak_dizin, hedef_dizin):
    """EXE için (PyInstaller): Python kodu ve hedef_dizin'e yazılan çalışma kitaplığı /
    modüller. Pencereli programda oynatıcı EXE'nin yanında aranır. (python, hata)"""
    try:
        shutil.copyfile(_CALISMA, os.path.join(hedef_dizin, "_tyd_calisma.py"))
        for kaynak, hedef in _KITAPLIKLAR.items():
            shutil.copyfile(os.path.join(_KITAPLIK, kaynak), os.path.join(hedef_dizin, hedef))
        python = _derle(kod, kaynak_dizin, hedef_dizin, set(), [])
    except OSError as e:
        return None, f"Çalışma kitaplığı hazırlanamadı: {e}"
    except _HazirlikHatasi as e:
        return None, str(e)
    _agac, bilgi, _t = _cozumle_denetle(kod, kaynak_dizin)
    if bilgi.pencereler:
        python += "_tyd_arayuz_baslat(_tyd_ekran, None, None)\n"
    return python, None


def _pencereli_hazirla(agac, bilgi, kaynak_dizin, hedef_dizin):
    """Pencereli program TYD oynatıcısında (Flutter) çalışır: ara temsil
    program.tydj'ye yazılır; dönen Python kodu yalnızca oynatıcıyı başlatır,
    çıktısını ve çıkış kodunu aynen geçirir."""
    try:
        from ..tyd.ara_temsil import ara_temsil
        from .. import platform_katmani
    except ImportError:
        from tyd.ara_temsil import ara_temsil  # type: ignore
        import platform_katmani  # type: ignore
    oynatici = platform_katmani.tyd_oynatici_yolu()
    if not oynatici:
        return None, ("Pencereli TYD programlarını çalıştıran TYD oynatıcı bulunamadı. "
                      "TürKod'u yeniden kurmayı deneyin.")
    kaynak = os.path.join(kaynak_dizin, "program.tyd") if kaynak_dizin else ""
    ir = ara_temsil(agac, bilgi, kaynak, hedef="oynatıcı")
    ir_yolu = os.path.join(hedef_dizin, "program.tydj")
    import json
    with open(ir_yolu, "w", encoding="utf-8") as f:
        json.dump(ir, f, ensure_ascii=False)
    argumanlar = [oynatici, ir_yolu] + _pencere_argumanlari(ir)
    python = _BASLATICI.replace("ARGUMANLAR", repr(argumanlar))
    return python, None


# Grafik uygulaması (Windows) çıktı kanallarını yalnızca açıkça verilirse alır:
# çıktı ve hata satırları borudan okunup IDE'nin terminaline aynen aktarılır.
_BASLATICI = """import os, subprocess, sys, threading
def _aktar(kaynak, hedef):
    motor = False   # motorun açılış satırlarından hemen sonraki boş satır da atlanır
    for satir in iter(kaynak.readline, b""):
        if satir.startswith((b"[IMPORTANT:flutter/", b"Godot Engine v", b"OpenGL API ",
                             b"Vulkan ", b"WARNING: ", b"     at: ", b"   at: ",
                             b"ERROR: BUG: Unreferenced static string")) \\
                or (satir.startswith(b"ERROR: ") and b" at exit" in satir):
            motor = True
            continue
        if motor and not satir.strip():
            motor = False
            continue
        motor = False
        hedef.write(satir.decode("utf-8", "replace").replace("\\r\\n", "\\n"))
        hedef.flush()
_p = subprocess.Popen(ARGUMANLAR, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                      stderr=subprocess.PIPE,
                      creationflags=0x08000000 if os.name == "nt" else 0)
_t = [threading.Thread(target=_aktar, args=(_p.stdout, sys.stdout), daemon=True),
      threading.Thread(target=_aktar, args=(_p.stderr, sys.stderr), daemon=True)]
for _x in _t:
    _x.start()
_kod = _p.wait()
for _x in _t:
    _x.join(1)
sys.exit(_kod)
"""


_OYUN_KITAPLIGI = os.path.join(os.path.dirname(_CALISMA), "kitaplik", "oyun")

_PROJE = """; TürKod tarafından TYD oyunundan üretildi.
config_version=5

[application]
config/name="BASLIK"
run/main_scene="res://main.tscn"
config/features=PackedStringArray("4.3")
config/icon="res://simge.png"
config/windows_native_icon="res://simge.ico"
boot_splash/show_image=false
boot_splash/bg_color=Color(0.043, 0.082, 0.188, 1)
boot_splash/minimum_display_time=0
config/use_custom_user_dir=true
config/custom_user_dir_name="KAYIT_KLASORU"

[debug]
settings/gdscript/max_call_stack=4096

[display]
window/size/viewport_width=GENISLIK
window/size/viewport_height=YUKSEKLIK
window/size/mode=1
window/size/initial_position_type=1

[rendering]
renderer/rendering_method="gl_compatibility"
renderer/rendering_method.mobile="gl_compatibility"
"""

_SAHNE = """[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://main.gd" id="1"]

[node name="Oyun" type="Node2D"]
script = ExtResource("1")
"""


def _oyun_hazirla(agac, bilgi, kaynak_dizin, hedef_dizin, dosya=None):
    """Oyun programı Godot 4'te çalışır: çalıştırma klasöründe bir Godot projesi kurulur
    (main.gd TYD'den üretilir); dönen Python kodu Godot'u başlatıp çıktısını aktarır."""
    try:
        from ..tyd.gdscript_uretici import gdscripte
        from .. import platform_katmani
    except ImportError:
        from tyd.gdscript_uretici import gdscripte  # type: ignore
        import platform_katmani  # type: ignore
    godot = platform_katmani.godot_bul()
    if not godot:
        return None, ("TYD oyunları Godot oyun motoruyla çalışır ama Godot henüz kurulu "
                      "değil. Kurmak için terminale şunu yazın: turkod godot kur "
                      "(TürKod Kabuğu'nda: godot kur). Yaklaşık 80 MB indirilir, bir kez yeter.")
    proje = os.path.join(hedef_dizin, "oyun")
    try:
        oyun_projesi_yaz(agac, bilgi, proje, (kaynak_dizin or "").replace("\\", "/"), dosya)
    except ValueError as e:
        return None, str(e)
    python = _BASLATICI.replace("ARGUMANLAR", repr([godot, "--path", proje]))
    return python, None


def oyun_projesi_yaz(agac, bilgi, proje, dizin, dosya=None):
    """Godot projesini kurar: project.godot, main.tscn, TYD'den main.gd ve kitaplıklar.
    dizin: resim/ses dosyalarının aranacağı klasör ("" ise oyunun EXE'sinin yanı)."""
    try:
        from ..tyd.birlestir import birlestir
        from ..tyd.gdscript_uretici import betik_adi, betik_yolu, gdscripte
    except ImportError:
        from tyd.birlestir import birlestir  # type: ignore
        from tyd.gdscript_uretici import betik_adi, betik_yolu, gdscripte  # type: ignore
    os.makedirs(proje, exist_ok=True)
    main = gdscripte(agac, bilgi, dizin)
    for k in birlestir(agac, bilgi, "oyun")[1].kopruler:      # köprülerin kendi .gd betikleri
        if betik_yolu(k):
            hedef = os.path.join(proje, *betik_adi(k).split("/"))
            os.makedirs(os.path.dirname(hedef), exist_ok=True)
            shutil.copyfile(betik_yolu(k), hedef)
    # Pencere baştan oyunun adı ve boyutuyla, küçültülmüş açılır; tyd_oyun.gd hazır
    # olunca (simge ve başlık yerindeyken) ortaya getirir.
    baslik, genislik, yukseklik = _oyun_ekrani(agac)
    proje_dosyasi = (_PROJE.replace("KAYIT_KLASORU", oyun_kayit_klasoru(baslik, dosya))
                     .replace("BASLIK", baslik.replace("\\", "").replace('"', "'"))
                     .replace("GENISLIK", str(genislik)).replace("YUKSEKLIK", str(yukseklik)))
    for ad, icerik in (("project.godot", proje_dosyasi), ("main.tscn", _SAHNE), ("main.gd", main)):
        with open(os.path.join(proje, ad), "w", encoding="utf-8", newline="\n") as f:
            f.write(icerik)
    for ad in ("tyd.gd", "tyd_oyun.gd", "tyd_oyun3b.gd", "tyd_hazir.gd"):
        shutil.copyfile(os.path.join(_OYUN_KITAPLIGI, ad), os.path.join(proje, ad))
    # Pencere simgesi TürKod'un program simgesi: Windows'ta .ico (project.godot), diğer
    # sistemlerde PNG baytları (simge.dat; .png olsaydı Godot onu dokuya çevirirdi).
    for kaynak, hedef in (("program-logo.ico", "simge.ico"), ("program-logo.png", "simge.dat"),
                          ("program-logo.png", "simge.png")):
        yol = program_simgesi(kaynak)
        if yol:
            shutil.copyfile(yol, os.path.join(proje, hedef))


def _oyun_ekrani(agac):
    """Pencere baştan doğru olsun: oyun.ekran("Başlık", genişlik: g, yükseklik: y) düz
    değerlerse onlar; yoksa Türkçe ad ve 960x540."""
    def bul(d):
        if getattr(d, "tur", None) == "Cagri" and d.hedef.tur == "Uye" and d.hedef.ad == "ekran":
            return d
        for c in getattr(d, "cocuklar", []):
            if hasattr(c, "cocuklar"):
                bulunan = bul(c)
                if bulunan is not None:
                    return bulunan
        return None
    baslik, genislik, yukseklik = "TYD oyunu", 960, 540
    d = bul(agac)
    if d is not None:
        if d.argumanlar and d.argumanlar[0].tur == "Yazi" and d.argumanlar[0].deger.strip():
            baslik = d.argumanlar[0].deger
        for ab, a in (d.adli or []):
            if a.tur == "Sayi" and 120 <= a.deger <= 8000:
                if ab.metin == "genişlik":
                    genislik = int(a.deger)
                elif ab.metin == "yükseklik":
                    yukseklik = int(a.deger)
    return baslik, genislik, yukseklik


def oyun_kayit_klasoru(baslik, dosya=None):
    """Oyunun kayıt klasörü (Godot'un user:// klasörü), sistemin veri klasörüne göre:
    Windows'ta %APPDATA%, Linux'ta ~/.local/share (XDG_DATA_HOME), macOS'ta
    ~/Library/Application Support altında TurKod/oyun_kayitlari/<oyunun adı> - <dosyanın adı>.

    kullan dosya ile oyunda kaydedilen dosyalar (rekor, oyun kaydı ...) burada durur. Klasör
    oyunun adına (oyun.ekran("Ad", ...)) ve programın dosya adına bağlıdır: TürKod'da oyun her
    çalıştırıldığında ve oyunun EXE'sinde aynı klasör kullanılır, aynı adlı iki oyunun kayıtları
    karışmaz. Klasörün yolu katılmaz: oyun başka yere taşınınca rekor kaybolmasın. Kaydedilmemiş
    programda (dosya=None) yalnızca oyunun adı kullanılır."""
    def temiz(metin):
        metin = unicodedata.normalize("NFC", metin)      # macOS adları ayrışık verebilir (c + ¸)
        return "".join(c if (c.isalnum() or c in " -_.") else "_" for c in metin).strip(" .")[:60].strip(" .")
    ad = temiz(baslik) or "TYD oyunu"
    dosya_adi = temiz(os.path.splitext(os.path.basename(dosya))[0]) if dosya else ""
    return "TurKod/oyun_kayitlari/" + ad + (f" - {dosya_adi}" if dosya_adi else "")


def program_simgesi(ad="program-logo.ico"):
    """TürKod program simgesi: geliştirmede turkod_ide/, paketli derlemede <_MEIPASS>/."""
    paket = os.path.dirname(os.path.dirname(_CALISMA))
    for kok in (paket, os.path.dirname(paket)):
        yol = os.path.join(kok, ad)
        if os.path.isfile(yol):
            return yol
    return None


def _pencere_argumanlari(ir):
    """Başlık ve boyut düz değerse yerel pencereye baştan verilir."""
    pencere = next((d for d in ir["govde"] if d["t"] == "pencere"), None)
    if pencere is None:
        return []
    sonuc = []
    b = pencere.get("baslik")
    if b and b.get("t") == "yazı":
        sonuc.append("--baslik=" + b["v"])
    for a in pencere.get("ayarlar", []):
        d = a.get("deger") or {}
        if a["ad"] in ("genişlik", "yükseklik") and d.get("t") == "sayı":
            sonuc.append(("--genislik=" if a["ad"] == "genişlik" else "--yukseklik=")
                         + str(int(d["v"])))
    return sonuc


class _HazirlikHatasi(Exception):
    pass


def ayni_adli_iletisi(yol, oteki):
    """Kullanılan dosyalar çalıştırma klasöründe yan yana durur; aynı adlı iki dosya karışırdı."""
    try:
        kok = os.path.commonpath([os.path.dirname(yol), os.path.dirname(oteki)])
        adlar = [os.path.relpath(y, kok).replace(os.sep, "/") for y in (yol, oteki)]
    except ValueError:          # ayrı sürücüler
        adlar = [yol, oteki]
    return (f"Aynı adlı iki dosya var: {adlar[0]} ve {adlar[1]}. Bir programda ikisi birlikte "
            "kullanılamıyor; birinin adını değiştir.")


def _ayni_dosya(a, b):
    try:
        return a == b or os.path.samefile(a, b)
    except OSError:
        return False


def ayni_kaynak(a, b):
    """Aynı dosya ya da birebir kopyası (her klasöre konmuş ortak.tyd): karışmaları sorun olmaz."""
    if _ayni_dosya(a, b):
        return True
    try:
        return os.path.splitext(a)[1] == os.path.splitext(b)[1] and filecmp.cmp(a, b, shallow=False)
    except OSError:
        return False


def _derle(kod, kaynak_dizin, hedef_dizin, gorulen, zincir, ayikla=None):
    agac, bilgi, teshisler = _cozumle_denetle(kod, kaynak_dizin)
    hatalar = [t for t in teshisler if t.onem == "hata"]
    if hatalar:
        onek = f"{zincir[-1]}: " if zincir else ""
        raise _HazirlikHatasi(onek + hatalar[0].metin())
    for _ad, dosya, _d in bilgi.moduller:
        uzanti = os.path.splitext(dosya)[1].lower()
        if uzanti == ".tydk" and kaynak_dizin and id(_d) in bilgi.kopru_dugumleri:
            # Python karşılığı olmayan köprü: TYD yedeği (tyd "yedek.tyd") modül olarak derlenir.
            k = bilgi.kopruler[bilgi.kopru_dugumleri[id(_d)]]
            if "python" in k.hedefler or "tyd" not in k.hedefler:
                continue
            dosya = os.path.join(os.path.dirname(dosya), k.hedefler["tyd"])
            uzanti = ".tyd"
        if uzanti not in (".tyd", ".trpy") or not kaynak_dizin:
            continue
        yol = os.path.normpath(os.path.join(kaynak_dizin, dosya))
        if yol in zincir:
            raise _HazirlikHatasi("Bu dosyalar birbirini çember gibi kullanıyor: "
                                  + " → ".join(os.path.basename(z) for z in zincir + [yol]))
        if yol in gorulen:
            continue
        hedef = os.path.join(hedef_dizin, os.path.splitext(os.path.basename(dosya))[0] + ".py")
        for g in gorulen:
            if (_ayni_dosya(hedef, os.path.join(hedef_dizin, os.path.splitext(os.path.basename(g))[0] + ".py"))
                    and not ayni_kaynak(g, yol)):
                raise _HazirlikHatasi(ayni_adli_iletisi(g, yol))
        gorulen.add(yol)
        try:
            with open(yol, encoding="utf-8-sig") as f:
                icerik = f.read()
        except OSError:
            raise _HazirlikHatasi(f"\"{dosya}\" dosyasını bulamadım.") from None
        if uzanti == ".tyd":
            py = _derle(icerik, os.path.dirname(yol), hedef_dizin, gorulen, zincir + [yol])
            open(hedef[:-3] + ".tydmod", "w").close()   # hata iletisinde .tyd adı için
        else:
            try:
                from ..converter import turkce_kodu_donustur
            except ImportError:
                from converter import turkce_kodu_donustur  # type: ignore
            py = turkce_kodu_donustur(icerik)
        with open(hedef, "w", encoding="utf-8") as f:
            f.write(py)
    return pythona(ayikla(agac, bilgi) if ayikla else agac, bilgi)


def bicimlendir(kod, girinti=4):
    try:
        from ..tyd.bicimleyici import BicimHatasi, bicimlendir as _b
        from ..kod_araclari import BicimlendirmeHatasi
    except ImportError:
        from tyd.bicimleyici import BicimHatasi, bicimlendir as _b  # type: ignore
        from kod_araclari import BicimlendirmeHatasi  # type: ignore
    try:
        return _b(kod or "", girinti)
    except BicimHatasi as e:
        raise BicimlendirmeHatasi(str(e)) from None


DIL = Dil("tyd", "TYD", (".tyd",), "--", True,
          dogrula=dogrula, pythona_cevir=pythona_cevir, ifade_cevir=ifade_cevir,
          bicimlendir=bicimlendir, hazirla=hazirla)


ONIZ_BILGI = "Bu program Python'da çalışır (yapay zekâ, hazır kitaplık, Python kapısı ya da kullan). Dosya silmek, internete çıkmak gibi işler yapabileceği için yazarken kendiliğinden çalıştırılmaz."


def onizleme_hazirla(kod, dosya=None):
    """Önizleme panelinde çalıştırma (Python gerektiren programlar): programı geçici bir
    klasöre hazırlar; panel komutu kendisi başlatır, ekranı işaretli satırlardan çizer.
    {"komut": [...], "cwd": ..., "ortam": {...}} ya da {"hata": ...}"""
    import hashlib
    import tempfile
    try:
        from .. import calistirici, platform_katmani
    except ImportError:
        import calistirici  # type: ignore
        import platform_katmani  # type: ignore
    kaynak_dizin = (os.path.dirname(dosya) if dosya and not str(dosya).startswith("untitled:")
                    else os.path.expanduser("~"))
    anahtar = hashlib.sha1(str(dosya or "adsiz").encode("utf-8")).hexdigest()[:10]
    hedef = os.path.join(tempfile.gettempdir(), f"turkod_onizleme_{anahtar}")
    shutil.rmtree(hedef, ignore_errors=True)
    os.makedirs(hedef, exist_ok=True)
    python, hata = python_paketi_hazirla(kod, kaynak_dizin, hedef)
    if python is None:
        return {"hata": hata}
    python = python.replace("_tyd_arayuz_baslat(_tyd_ekran, None, None)",
                            f"_tyd_arayuz_baslat(_tyd_ekran, '-', {kaynak_dizin!r})")
    program = os.path.join(hedef, "program.py")
    with open(program, "w", encoding="utf-8") as f:
        f.write(python)
    with open(os.path.join(hedef, "onizleme.py"), "w", encoding="utf-8") as f:
        f.write(_ONIZLEME_BASLATICI)
    python_exe = calistirici.python_exe_bul()
    if not python_exe:
        return {"hata": "Python bulunamadı. TürKod'u yeniden kurmayı deneyin."}
    ortam = calistirici._ortam()
    fark = {k: v for k, v in ortam.items() if os.environ.get(k) != v}
    for k in ("TYD_SOHBET_ADRES", "TYD_SOHBET_ANAHTARI"):
        if k in os.environ:
            fark[k] = os.environ[k]
    fark["TYD_ONIZLEME_PANELI"] = "1"
    fark["PYTHONUTF8"] = "1"
    return {"komut": [python_exe, "-u", os.path.join(hedef, "onizleme.py")], "cwd": kaynak_dizin,
            "ortam": fark}


# Önizleme başlatıcısı: programı çalıştırır, hatayı TYD satırıyla Türkçe yazar.
_ONIZLEME_BASLATICI = """import os, runpy, sys, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _tyd_calisma  # noqa: F401  (TYD yardımcıları)
program = os.path.join(os.path.dirname(os.path.abspath(__file__)), "program.py")
try:
    runpy.run_path(program, run_name="__tyd__")
except SystemExit:
    pass
except BaseException as e:
    satir = 0
    for c in traceback.extract_tb(e.__traceback__):
        if c.filename == program:
            satir = c.lineno
    print(f"Hata ({satir}. satır): {_tyd_hata_metni(e)}", file=sys.stderr, flush=True)
"""


def onizleme(kod, dosya=None):
    """Canlı önizleme için: {"ir": ara temsil ya da None, "hatalar": [...],
    "pencereli": bool}. Hata varsa ara temsil üretilmez (önizleme son doğru hâlini
    göstermeyi sürdürür)."""
    try:
        from ..tyd.ara_temsil import ara_temsil
    except ImportError:
        from tyd.ara_temsil import ara_temsil  # type: ignore
    dizin = os.path.dirname(dosya) if dosya and not str(dosya).startswith("untitled:") else None
    agac, bilgi, teshisler = _cozumle_denetle(kod, dizin)
    hatalar = [{"satir": t.satir, "mesaj": " ".join([t.ileti] + t.notlar)}
               for t in teshisler if t.onem == "hata"]
    ir = None
    if not hatalar and bilgi.oyun:
        # Oyun önizlemede de gerçek motorda (Godot) çalışır: panel bu metni motora gönderir.
        try:
            from ..tyd_oyun_onizleme import oyun_metni
        except ImportError:
            from tyd_oyun_onizleme import oyun_metni  # type: ignore
        return {"ir": None, "hatalar": [], "pencereli": False, **oyun_metni(agac, bilgi, dizin)}
    if not hatalar and _python_gerekir(agac, bilgi):
        # Python gerektirir: önizleme panelinde düğmeyle çalıştırılır (onizleme_hazirla).
        return {"ir": None, "hatalar": [], "pencereli": bool(bilgi.pencereler),
                "bilgi": ONIZ_BILGI, "calistirilabilir": True}
    if not hatalar:
        ir = ara_temsil(agac, bilgi, os.path.join(dizin, "program.tyd") if dizin else "")
    return {"ir": ir, "hatalar": hatalar, "pencereli": bool(bilgi.pencereler)}
