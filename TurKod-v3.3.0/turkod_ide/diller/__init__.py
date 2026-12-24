"""Dil kaydı: IDE'nin hangi dosyayı hangi dille işleyeceğini seçer.

Her dil bir `Dil` nesnesidir; denetleme, Python'a çevirme, hata ayıklayıcı
ifadesi çevirme ve biçimlendirme işlevlerini taşır. Seçim önce açıkça
verilen dil kimliğine, sonra dosya uzantısına bakar. Kaydedilmemiş sekmeler
TürKod sayılır; tanınmayan dosyalar ("duz") denetlenmez ve çalıştırılmaz.
"""
import os
from dataclasses import dataclass
from typing import Callable, Optional, Tuple

VARSAYILAN = "turkod"


@dataclass(frozen=True)
class Dil:
    kimlik: str
    ad: str
    uzantilar: Tuple[str, ...]
    yorum_isareti: Optional[str]
    calistirilabilir: bool
    dogrula: Optional[Callable] = None        # (kod) -> DogrulamaSonucu
    pythona_cevir: Optional[Callable] = None  # (kod, yerel_moduller) -> str
    ifade_cevir: Optional[Callable] = None    # (ifade, baglam_kodu) -> str
    bicimlendir: Optional[Callable] = None    # (kod, girinti) -> str
    # (kod, kaynak_dizin|None, hedef_dizin, dosya|None) -> (python_kodu|None, hata|None):
    # çalıştırma klasörünü hazırlar (çalışma kitaplığı, içe aktarılan dosyalar). Hata ayıklarken
    # ayrıca hata_ayikla=True verilir.
    hazirla: Optional[Callable] = None


_KAYIT = {}


def kaydet(dil: Dil) -> None:
    _KAYIT[dil.kimlik] = dil


def kayitli_diller():
    return list(_KAYIT.values())


def dil_bul(dosya: Optional[str] = None, dil: Optional[str] = None) -> Dil:
    if dil and dil in _KAYIT:
        return _KAYIT[dil]
    if not dosya or not isinstance(dosya, str):
        return _KAYIT[VARSAYILAN]
    if dosya.startswith("untitled:"):
        # Kaydedilmemiş sekme ("untitled:Adsız-3.tyd"): adın uzantısı varsa o
        # dil, yoksa TürKod.
        uzanti = os.path.splitext(dosya[len("untitled:"):])[1].lower()
        for d in _KAYIT.values():
            if uzanti and uzanti in d.uzantilar:
                return d
        return _KAYIT[VARSAYILAN]
    uzanti = os.path.splitext(dosya)[1].lower()
    if uzanti:
        for d in _KAYIT.values():
            if uzanti in d.uzantilar:
                return d
    return _KAYIT["duz"]


try:
    from . import turkod_dili, python_dili, tyd_dili
except ImportError:  # paketsiz çalıştırma
    import turkod_dili  # type: ignore
    import python_dili  # type: ignore
    import tyd_dili  # type: ignore

kaydet(turkod_dili.DIL)
kaydet(python_dili.DIL)
kaydet(tyd_dili.DIL)
kaydet(Dil("duz", "Düz metin", (), None, False))
