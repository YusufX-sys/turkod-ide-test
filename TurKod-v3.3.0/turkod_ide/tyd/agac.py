"""Kayıpsız sözdizimi ağacı.

Her düğüm çocuklarını (alt düğümler ve belirteçler) kaynak sırasıyla tutar;
`metne_dok(dugum)` kaynağın o parçasını harfi harfine geri verir. `alan`
sözlüğü, denetçi ve üreticinin kolayca ulaşması için anlamlı çocukları adlandırır.
"""
from typing import Dict, Iterator, List, Optional, Tuple, Union

from .sozcuk import Belirtec


class Dugum:
    __slots__ = ("tur", "cocuklar", "alan")

    def __init__(self, tur: str, cocuklar=None, **alan):
        self.tur = tur
        self.cocuklar: List[Union["Dugum", Belirtec]] = list(cocuklar or [])
        self.alan: Dict[str, object] = alan

    def __getattr__(self, ad):
        if ad.startswith("__") or ad == "alan":     # copy.deepcopy: henüz kurulmamış düğüm
            raise AttributeError(ad)
        try:
            return self.alan[ad]
        except KeyError:
            raise AttributeError(ad) from None

    def belirtecler(self) -> Iterator[Belirtec]:
        for c in self.cocuklar:
            if isinstance(c, Belirtec):
                yield c
            else:
                yield from c.belirtecler()

    def ilk(self) -> Optional[Belirtec]:
        for b in self.belirtecler():
            if b.metin:
                return b
        return None

    def son(self) -> Optional[Belirtec]:
        son = None
        for b in self.belirtecler():
            if b.metin and b.tur != "SATIR":
                son = b
        return son

    def aralik(self) -> Tuple[int, int, int, int]:
        i, s = self.ilk(), self.son()
        if i is None or s is None:
            return (1, 1, 1, 1)
        if s is None:                    # yalnızca satır sonu: içi boş gövde
            return (i.satir, i.sutun, i.satir, i.sutun)
        bs, bc = s.bitis
        return (i.satir, i.sutun, bs, bc)

    def __repr__(self):
        return f"Dugum({self.tur})"


def metne_dok(dugum: Union[Dugum, Belirtec]) -> str:
    if isinstance(dugum, Belirtec):
        return dugum.on + dugum.metin
    return "".join(b.on + b.metin for b in dugum.belirtecler())


def dok(dugum: Dugum, girinti: int = 0) -> str:
    """Testler için okunaklı ağaç dökümü."""
    satirlar = []

    def gez(d, g):
        if isinstance(d, Belirtec):
            if d.metin:
                satirlar.append("  " * g + f"{d.tur} {d.metin!r}")
            return
        ekler = " ".join(f"{k}={v!r}" for k, v in d.alan.items()
                         if isinstance(v, (str, int, bool)))
        satirlar.append("  " * g + d.tur + (f" [{ekler}]" if ekler else ""))
        for c in d.cocuklar:
            gez(c, g + 1)

    gez(dugum, girinti)
    return "\n".join(satirlar)
