"""TYD biçimlendiricisi: tek ve kanonik biçim, ayarı yoktur.

Yalnızca belirteçlerin arasındaki boşluklara dokunur (ve Türkçe harfsiz
yazılmış anahtar sözcükleri Türkçe yazımına çevirir); notlar ve kodun anlamı
korunur. Sözdizimi hatası olan kod biçimlendirilmez.
"""
from .cozumleyici import cozumle
from .sozcuk import ANAHTAR, CIKINTI, GIRINTI, ISARET, SATIR, SON

_IKILI = {"+", "-", "*", "/", "%", "=", "<>", "<", ">", "<=", ">=", "==", "!="}
_SIFIR = {GIRINTI, CIKINTI}


class BicimHatasi(Exception):
    pass


def _not_satirlari(on: str, girinti: str):
    """Satır başı önemsizlerinden (boş satırlar, not satırları) kanonik metin."""
    parcalar = on.replace("\r\n", "\n").split("\n")
    sonuc, bos = [], 0
    for p in parcalar[:-1]:
        icerik = p.strip()
        if not icerik or icerik == "﻿":
            bos += 1
            continue
        sonuc.extend([""] * min(bos, 2))
        bos = 0
        sonuc.append(girinti + icerik)
    sonuc.extend([""] * min(bos, 2))
    on_ek = "﻿" if on.startswith("﻿") else ""
    return on_ek + "".join(s + "\n" for s in sonuc)


def bicimlendir(kaynak: str, girinti_boyu: int = 4) -> str:
    agac, teshisler = cozumle(kaynak)
    if any(t.onem == "hata" and t.kod[3:5] in ("00", "01") for t in teshisler):
        raise BicimHatasi("Kodda sözdizimi hatası var; önce onu düzeltin.")
    belirtecler = list(agac.belirtecler())
    cikti = []
    derinlik = 0
    satir_basi = True
    bekleyen_on = []
    onceki = None          # önceki gerçek (metinli) belirteç
    for b in belirtecler:
        if b.tur in _SIFIR:
            derinlik += 1 if b.tur == GIRINTI else -1
            bekleyen_on.append(b.on)
            continue
        on = "".join(bekleyen_on) + b.on
        bekleyen_on = []
        metin = b.deger if b.tur == ANAHTAR else b.metin

        if b.tur == SON:
            # dosya sonundaki notlar ve boş satırlar
            satirlar = [s.strip().lstrip("﻿") for s in on.replace("\r\n", "\n").split("\n")]
            while satirlar and not satirlar[-1]:
                satirlar.pop()
            sonuc, bos = [], 0
            for s in satirlar:
                if not s:
                    bos += 1
                    continue
                sonuc.extend([""] * min(bos, 2))
                bos = 0
                sonuc.append(s)
            cikti.append("".join(s + "\n" for s in sonuc))
            break
        if b.tur == SATIR:
            yorum = on.strip()
            cikti.append(("  " + yorum if yorum else "") + "\n")
            satir_basi = True
            onceki = None
            continue
        if satir_basi:
            g = " " * (girinti_boyu * max(derinlik, 0))
            cikti.append(_not_satirlari(on, g) + g + metin)
            satir_basi = False
            onceki = b
            continue
        if "\n" in on:                          # parantez içi satır devamı: dokunma
            cikti.append(on + metin)
            onceki = b
            continue
        cikti.append(_bosluk(onceki, b) + metin)
        onceki = b
    sonuc = "".join(cikti)
    # Dosya Windows satır sonuyla (CRLF) yazılmışsa öyle kalır.
    if "\r\n" in kaynak:
        sonuc = sonuc.replace("\r\n", "\n").replace("\n", "\r\n")
    return sonuc


def _bosluk(onceki, b) -> str:
    o = onceki.metin if onceki.tur != ANAHTAR else onceki.deger
    m = b.metin
    if b.tur == ISARET and m in (")", ",", ":", "."):
        return ""
    if onceki.tur == ISARET and o in ("(", "."):
        return ""
    if b.tur == ISARET and m == "(" and (onceki.tur == "AD" or o == ")"):
        return ""                              # çağrı
    if onceki.tur == ISARET and o == "-" and getattr(onceki, "_tekli", False):
        return ""
    if b.tur == ISARET and m == "-" and (
            onceki.tur == ISARET and o in _IKILI | {"(", ","} or onceki.tur == ANAHTAR):
        b._tekli = True
        return " " if not (onceki.tur == ISARET and o in ("(",)) else ""
    return " "
