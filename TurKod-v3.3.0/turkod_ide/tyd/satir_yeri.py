"""Hata iletisindeki satır, `kullan "kitap.tyd"` ile gelen kitaplıkta doğru dosyayı göstersin.

Python olmayan hedeflerde (önizleme, EXE, oyun) kitaplık programa eklenir; çalışan deyimin satırı tek
bir sayıdır. Sayı dosyayı da taşır: dosya sırası * 1000000 + satır (dosya sırası 0: programın kendisi).
Dosya adları programla birlikte gider; hata iletisi yazılırken ikisi ayrılır.
"""
import functools
import os
from typing import List

DOSYA_BOYU = 1_000_000


class SatirYeri:
    """Üreticilerin ortak bölümü: şu an çevrilen deyimin dosyası."""

    def __init__(self):
        self.dosyalar: List[str] = []
        self._dosya = 0

    def sat(self, satir: int) -> int:
        return self._dosya * DOSYA_BOYU + satir

    def satirda(self, satir: int) -> str:
        """Üretirken çıkan iletinin başı: "4. satırda" ya da "kitap.tyd 4. satırında"."""
        return f"{self.dosyalar[self._dosya - 1]} {satir}. satırında" if self._dosya else f"{satir}. satırda"


def dosyada(islev):
    """Deyimi çeviren işlev: kitaplıktan gelen deyimde (birlestir.py işaretler) dosyayı değiştirir."""
    @functools.wraps(islev)
    def sarmal(self, d, *a, **k):
        yol = d.alan.get("kaynak_dosya")
        if yol is None:                           # iç deyimler içinde bulundukları dosyadadır
            return islev(self, d, *a, **k)
        ad, eski = os.path.basename(yol), self._dosya
        if ad not in self.dosyalar:
            self.dosyalar.append(ad)
        self._dosya = self.dosyalar.index(ad) + 1
        try:
            return islev(self, d, *a, **k)
        finally:
            self._dosya = eski
    return sarmal
