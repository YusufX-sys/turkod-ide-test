"""TYD biçimlendiricisi: tek ve kanonik biçim, ayarı yoktur.

Yalnızca belirteçlerin arasındaki boşluklara dokunur (ve Türkçe harfsiz
yazılmış anahtar sözcükleri Türkçe yazımına çevirir); notlar ve kodun anlamı
korunur. Sözdizimi hatası olan kod biçimlendirilmez.
"""
from .agac import Dugum
from .cozumleyici import cozumle
from .sozcuk import ANAHTAR, CIKINTI, GIRINTI, ISARET, SATIR, SON

_IKILI = {"+", "-", "*", "/", "%", "=", "<>", "<", ">", "<=", ">=", "==", "!="}
_SIFIR = {GIRINTI, CIKINTI}


class BicimHatasi(Exception):
    pass


def _not_satirlari(on: str, girinti: str, kapanan=(), boy: int = 4):
    """Satır başı önemsizlerinden (boş satırlar, not satırları) kanonik metin. kapanan: burada biten
    blokların kaynaktaki girintileri (dıştan içe); bloğun içine yazılmış not blokta kalır."""
    parcalar = on.replace("\r\n", "\n").split("\n")
    sonuc, bos = [], 0
    for p in parcalar[:-1]:
        icerik = p.strip()
        if not icerik or icerik == "﻿":
            bos += 1
            continue
        sonuc.extend([""] * min(bos, 2))
        bos = 0
        genislik = len(p.expandtabs(4)) - len(p.expandtabs(4).lstrip())
        ic = 0
        while ic < len(kapanan) and genislik >= kapanan[ic]:
            ic += 1
        sonuc.append(girinti + " " * (boy * ic) + icerik)
    sonuc.extend([""] * min(bos, 2))
    on_ek = "﻿" if on.startswith("﻿") else ""
    return on_ek + "".join(s + "\n" for s in sonuc)


def bicimlendir(kaynak: str, girinti_boyu: int = 4) -> str:
    agac, teshisler = cozumle(kaynak)
    if any(t.onem == "hata" and t.kod[3:5] in ("00", "01") for t in teshisler):
        raise BicimHatasi("Kodda sözdizimi hatası var; önce onu düzeltin.")
    belirtecler = list(agac.belirtecler())
    degerli = _degerli_adlar(agac)
    cikti = []
    derinlik = 0
    satir_basi = True
    bekleyen_on = []
    acik, kapanan = [], []  # açık blokların ve son deyimden beri bitenlerin kaynaktaki girintileri
    onceki = None          # önceki gerçek (metinli) belirteç
    kayma = 0              # deyimin girintisi ne kadar değişti (parantez içi devam satırları da kayar)
    for b in belirtecler:
        if b.tur in _SIFIR:
            derinlik += 1 if b.tur == GIRINTI else -1
            if b.tur == GIRINTI:
                acik.append(None)
            elif acik:
                kapanan.insert(0, acik.pop())
            bekleyen_on.append(b.on)
            continue
        on = "".join(bekleyen_on) + b.on
        bekleyen_on = []
        metin = b.deger if b.tur == ANAHTAR else b.metin

        if b.tur == SON:
            # dosya sonundaki notlar ve boş satırlar
            metin = _not_satirlari(on.lstrip("﻿") + "\n", "", kapanan, girinti_boyu).rstrip("\n")
            cikti.append(metin + "\n" if metin else "")
            break
        if b.tur == SATIR:
            yorum = on.strip()
            cikti.append(("  " + yorum if yorum else "") + "\n")
            satir_basi = True
            onceki = None
            continue
        if satir_basi:
            g = " " * (girinti_boyu * max(derinlik, 0))
            if acik and acik[-1] is None:
                acik[-1] = b.sutun - 1
            cikti.append(_not_satirlari(on, g, kapanan, girinti_boyu) + g + metin)
            kayma = len(g) - _genislik(on.lstrip("\ufeff").split("\n")[-1])
            kapanan = []
            satir_basi = False
            onceki = b
            continue
        if "\n" in on:
            # Parantez içi satır devamı: dokunulmaz. Yalnızca deyim sağa kayınca onun gerisinde kalacaksa o da kayar.
            *once, son = on.replace("\r\n", "\n").split("\n")
            if kayma > 0 and _genislik(son) <= len(g):
                son = " " * (_genislik(son) + kayma)
            cikti.append("\n".join(once + [son]) + metin)
            onceki = b
            continue
        if b.tur == ISARET and metin == "-" and id(onceki) in degerli:
            b._tekli = True                    # ilerleme -a, en_az -10
        cikti.append(_bosluk(onceki, b) + metin)
        onceki = b
    sonuc = "".join(cikti)
    if _anlam(cozumle(sonuc)[0].belirtecler()) != _anlam(belirtecler):
        raise BicimHatasi("Bu kodu anlamını değiştirmeden biçimlendiremedim; olduğu gibi bıraktım.")
    # Dosya Windows satır sonuyla (CRLF) yazılmışsa öyle kalır.
    if "\r\n" in kaynak:
        sonuc = sonuc.replace("\r\n", "\n").replace("\n", "\r\n")
    return sonuc


def _genislik(bosluk: str) -> int:
    """Satır başındaki boşluğun genişliği (sekme 4 sayılır)."""
    s = bosluk.expandtabs(4)
    return len(s) - len(s.lstrip(" "))


def _anlam(belirtecler) -> list:
    return [(b.tur, b.deger if b.tur == ANAHTAR else b.metin if b.tur not in _SIFIR | {SATIR, SON} else "")
            for b in belirtecler]


def _degerli_adlar(agac) -> set:
    """Yanına değer yazılan öğe ve ayar adları: ardından gelen - çıkarma değil, eksi işaretidir."""
    adlar, yigin = set(), [agac]
    while yigin:
        d = yigin.pop()
        if d.tur in ("Oge", "Ayar"):
            adlar.add(id(d.ad_b))
        yigin += [c for c in d.cocuklar if isinstance(c, Dugum)]
    return adlar


def _bosluk(onceki, b) -> str:
    o = onceki.metin if onceki.tur != ANAHTAR else onceki.deger
    m = b.metin
    if o == m == "-" and onceki.tur == b.tur == ISARET:
        b._tekli = True
        return " "                             # - -i: bitişik yazılırsa not işareti (--) olurdu
    if b.tur == ISARET and m in (")", ",", ":", "."):
        return ""
    if onceki.tur == ISARET and o in ("(", "."):
        return ""
    if b.tur == ISARET and m == "(" and (onceki.tur == "AD" or o in (")", "öğe")):
        return ""                              # çağrı
    if onceki.tur == ISARET and o == "-" and getattr(onceki, "_tekli", False):
        return ""
    if b.tur == ISARET and m == "-" and (
            onceki.tur == ISARET and o in _IKILI | {"(", ","} or onceki.tur == ANAHTAR):
        b._tekli = True
        return " " if not (onceki.tur == ISARET and o in ("(",)) else ""
    return " "
