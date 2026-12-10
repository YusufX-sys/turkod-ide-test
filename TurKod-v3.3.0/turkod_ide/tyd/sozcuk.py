"""TYD sözcük çözümleyicisi.

Kaynağı belirteçlere ayırır. Kayıpsızdır: her belirtecin önündeki boşluk, not
ve boş satırlar `on` alanında saklanır; `"".join(b.on + b.metin)` kaynağın
kendisidir. Girinti GİRİNTİ/ÇIKINTI (metni boş) belirteçleriyle bildirilir.
"""
from dataclasses import dataclass
from typing import List, Tuple

from . import turkce
from .teshis import Teshis, ileti

AD, ANAHTAR, SAYI, YAZI, ISARET, SATIR, GIRINTI, CIKINTI, SON, HATA = (
    "AD", "ANAHTAR", "SAYI", "YAZI", "ISARET", "SATIR", "GIRINTI", "CIKINTI", "SON", "HATA")

ANAHTARLAR = (
    "eğer değilse iken kez tekrarla içindeki her için dur sonraki komut ver "
    "hesapla kullan olarak ve veya değil doğru yanlış yok yazdır pencere stil tema öğe olmazsa"
).split()
ASCII_ANAHTAR = {turkce.ascii_katla(k): k for k in ANAHTARLAR if turkce.ascii_katla(k) != k}

# İleride deyim başlatacak sözcükler: şimdiden ad olarak kullanılamaz. Ekran
# öğelerinin adları (yazı, düğme, satır ...) ve uzak çağrıdaki "sonuç", "hata"
# gibi sık kullanılan kelimeler ayrılmaz; yalnızca kendi bloklarının içinde
# anlam kazanırlar (bağlama bağlı sözcükler).
GELECEK = (
    "canlandır tıklanınca sözleşme bağlantı sor beklerken "
    "gelince önizleme izle"
).split()

_ISARETLER2 = ("<=", ">=", "<>", "==", "!=")
_ISARETLER1 = "()+-*/%=<>,.:[]{}"


@dataclass
class Belirtec:
    tur: str
    metin: str
    satir: int
    sutun: int
    on: str = ""
    deger: str = ""   # ANAHTAR: kanonik yazım; AD: adın kendisi

    @property
    def bitis(self) -> Tuple[int, int]:
        satirlar = self.metin.split("\n")
        if len(satirlar) == 1:
            return self.satir, self.sutun + len(self.metin)
        return self.satir + len(satirlar) - 1, len(satirlar[-1]) + 1


def _harf_mi(c: str) -> bool:
    return c.isalpha() or c == "_"


def _paren_kapanmamis(kaynak: str, i: int, acilis_girintisi: int) -> bool:
    """Parantez içinde satır bitti: sonraki içerikli satır, parantezin açıldığı
    satırdan daha az ya da eşit girintiliyse parantez unutulmuş sayılır (Python
    gibi bütün dosyayı yutmak yerine o satırda kapatılır)."""
    n = len(kaynak)
    while i < n:
        j = i
        while j < n and kaynak[j] in " \t":
            j += 1
        if j < n and kaynak[j] in "\r\n":
            i = j + 1
            continue
        if kaynak.startswith("--", j):
            k = kaynak.find("\n", j)
            if k < 0:
                return False
            i = k + 1
            continue
        if j >= n:
            return False
        girinti = sum(4 if ch == "\t" else 1 for ch in kaynak[i:j])
        return girinti <= acilis_girintisi and kaynak[j] not in ")]}"
    return False


def _yazi_sonu(kaynak, i, n, suslu):
    """Yazının bittiği yer. suslu: "{x.al("a")}" gibi süslü parantezin içindeki tırnaklar
    yazıyı bitirmez ({{ ve }} süslünün kendisidir)."""
    c = kaynak[i]
    j, derinlik = i + 1, 0
    while j < n and kaynak[j] not in "\r\n":
        k = kaynak[j]
        if k == "\\" and j + 1 < n and kaynak[j + 1] not in "\r\n":
            j += 2
            continue
        if suslu and k == "{":
            if derinlik == 0 and kaynak[j + 1:j + 2] == "{":
                j += 2
                continue
            derinlik += 1
        elif suslu and k == "}":
            if derinlik == 0 and kaynak[j + 1:j + 2] == "}":
                j += 2
                continue
            derinlik = max(0, derinlik - 1)
        elif k in "\"'" and derinlik > 0:      # süslünün içindeki yazı
            ic, kapandi = _yazi_sonu(kaynak, j, n, suslu=False)
            if not kapandi:
                return ic, False
            j = ic
            continue
        elif k == c:
            return j + 1, True
        j += 1
    return j, False


def belirtecle(kaynak: str) -> Tuple[List[Belirtec], List[Teshis]]:
    belirtecler: List[Belirtec] = []
    teshisler: List[Teshis] = []
    i, n = 0, len(kaynak)
    satir, sutun = 1, 1
    on = []                 # bekleyen önemsizler
    yigin = [0]             # girinti düzeyleri
    derinlik = 0            # parantez derinliği
    acilis_girintisi = 0    # ilk parantezin açıldığı satırın girintisi
    satir_basi = True       # mantıksal satırın başında mıyız

    def tesh(kod, s, c, uz=1, **d):
        teshisler.append(Teshis(kod, s, c, s, c + uz, ileti(kod, **d)))

    def ilerle(metin):
        nonlocal satir, sutun
        for ch in metin:
            if ch == "\n":
                satir += 1
                sutun = 1
            else:
                sutun += 1

    def ekle(tur, metin, s, c, deger=""):
        belirtecler.append(Belirtec(tur, metin, s, c, "".join(on), deger))
        on.clear()

    if kaynak.startswith("﻿"):
        on.append("﻿")
        i = 1

    while True:
        # --- satır başında: boş/not satırlarını önemsize kat, girintiyi ölç
        if satir_basi and derinlik == 0:
            while True:
                j = i
                bosluk = 0
                while j < n and kaynak[j] in " \t":
                    if kaynak[j] == "\t":
                        tesh("TYD0003", satir, (j - i) + 1)
                        bosluk += 4
                    else:
                        bosluk += 1
                    j += 1
                k = j
                if kaynak.startswith("--", k) and (k + 2 >= n or kaynak[k + 2] in " \r\n\t"):
                    while k < n and kaynak[k] != "\n":
                        k += 1
                if k < n and kaynak[k] in "\r\n":
                    son = k + 2 if kaynak.startswith("\r\n", k) else k + 1
                    parca = kaynak[i:son]
                    on.append(parca)
                    ilerle(parca)
                    i = son
                    continue
                if k >= n:                       # dosya sonu
                    parca = kaynak[i:n]
                    on.append(parca)
                    ilerle(parca)
                    i = n
                    break
                # içerikli satır: girinti
                parca = kaynak[i:j]
                on.append(parca)
                ilerle(parca)
                i = j
                if bosluk > yigin[-1]:
                    yigin.append(bosluk)
                    ekle(GIRINTI, "", satir, sutun)
                else:
                    while bosluk < yigin[-1]:
                        yigin.pop()
                        ekle(CIKINTI, "", satir, sutun)
                    if bosluk != yigin[-1]:
                        tesh("TYD0004", satir, 1, sutun - 1 or 1)
                break
            satir_basi = False
            if i >= n:
                break

        if i >= n:
            break
        c = kaynak[i]

        # --- boşluk ve not (satır içi)
        if c in " \t":
            j = i
            while j < n and kaynak[j] in " \t":
                j += 1
            on.append(kaynak[i:j])
            ilerle(kaynak[i:j])
            i = j
            continue
        if kaynak.startswith("--", i) and (i + 2 >= n or kaynak[i + 2] in " \r\n\t"):
            j = i
            while j < n and kaynak[j] not in "\r\n":
                j += 1
            on.append(kaynak[i:j])
            ilerle(kaynak[i:j])
            i = j
            continue

        # --- satır sonu
        if c in "\r\n":
            metin = "\r\n" if kaynak.startswith("\r\n", i) else c
            if derinlik > 0 and not _paren_kapanmamis(kaynak, i + len(metin), acilis_girintisi):
                on.append(metin)
            else:
                derinlik = 0
                ekle(SATIR, metin, satir, sutun)
                satir_basi = True
            ilerle(metin)
            i += len(metin)
            continue

        s0, c0 = satir, sutun
        # --- ad / anahtar sözcük
        if _harf_mi(c):
            j = i + 1
            while j < n and (_harf_mi(kaynak[j]) or kaynak[j].isdigit()):
                j += 1
            kelime = kaynak[i:j]
            if kelime in ANAHTARLAR:
                ekle(ANAHTAR, kelime, s0, c0, kelime)
            elif kelime in ASCII_ANAHTAR:
                ekle(ANAHTAR, kelime, s0, c0, ASCII_ANAHTAR[kelime])
            else:
                ekle(AD, kelime, s0, c0, kelime)
            ilerle(kelime)
            i = j
            continue

        # --- sayı
        if c.isdigit():
            j = i
            while j < n and (kaynak[j].isdigit() or kaynak[j] == "_"):
                j += 1
            if j + 1 < n and kaynak[j] == "." and kaynak[j + 1].isdigit():
                j += 1
                while j < n and (kaynak[j].isdigit() or kaynak[j] == "_"):
                    j += 1
            ekle(SAYI, kaynak[i:j], s0, c0)
            ilerle(kaynak[i:j])
            i = j
            continue

        # --- yazı
        if c in "\"'":
            j, kapandi = _yazi_sonu(kaynak, i, n, suslu=True)
            if not kapandi:                       # "{" kapanmamış: süslüsüz yeniden bak
                j, kapandi = _yazi_sonu(kaynak, i, n, suslu=False)
            metin = kaynak[i:j]
            if not kapandi:
                tesh("TYD0005", s0, c0, len(metin))
            elif c == "'":
                tesh("TYD0006", s0, c0, len(metin), icerik=metin[1:-1])
            ekle(YAZI, metin, s0, c0)
            ilerle(metin)
            i = j
            continue

        # --- işaretler
        iki = kaynak[i:i + 2]
        if iki in _ISARETLER2:
            if iki == "==":
                tesh("TYD0101", s0, c0, 2)
            elif iki == "!=":
                tesh("TYD0102", s0, c0, 2)
            ekle(ISARET, iki, s0, c0)
            ilerle(iki)
            i += 2
            continue
        if c in _ISARETLER1:
            if c in "[]{}":
                tesh("TYD0103", s0, c0)
            if c in "([{":
                if derinlik == 0:
                    acilis_girintisi = yigin[-1]
                derinlik += 1
            elif c in ")]}" and derinlik > 0:
                derinlik -= 1
            ekle(ISARET, c, s0, c0)
            ilerle(c)
            i += 1
            continue

        # --- tanınmayan karakter
        tesh("TYD0001", s0, c0, karakter=c)
        ekle(HATA, c, s0, c0)
        ilerle(c)
        i += 1

    # dosya sonu: açık satırı kapat, girintileri boşalt
    if belirtecler and belirtecler[-1].tur not in (SATIR, GIRINTI, CIKINTI):
        ekle(SATIR, "", satir, sutun)
    while len(yigin) > 1:
        yigin.pop()
        ekle(CIKINTI, "", satir, sutun)
    ekle(SON, "", satir, sutun)
    return belirtecler, teshisler


def yeniden_birlestir(belirtecler: List[Belirtec]) -> str:
    return "".join(b.on + b.metin for b in belirtecler)
