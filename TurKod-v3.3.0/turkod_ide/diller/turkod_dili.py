"""TürKod dili (.trpy) bağdaştırıcısı: bugünkü işlevleri sarar."""
try:
    from ..ast_katmani import dogrula
    from ..converter import turkce_kodu_donustur
    from . import Dil
except ImportError:  # paketsiz çalıştırma
    from ast_katmani import dogrula  # type: ignore
    from converter import turkce_kodu_donustur  # type: ignore
    from diller import Dil  # type: ignore


def pythona_cevir(kod, yerel_moduller=None):
    return turkce_kodu_donustur(kod, yerel_moduller=yerel_moduller)


def ifade_cevir(ifade, baglam=""):
    """Tek bir TürKod ifadesini Python ifadesine çevirir.

    İfade, programın sonuna eklenmiş bir satır gibi çevrilir: programdaki
    kullanıcı adları (sözlük kelimeleriyle aynı adlar) ifadede de çevrilmeden
    kalır."""
    ifade = " ".join((ifade or "").split())
    if not ifade:
        return ""
    try:
        if baglam:
            cevrilmis = turkce_kodu_donustur(baglam.rstrip("\n") + "\n" + ifade)
            return cevrilmis.rstrip("\n").rsplit("\n", 1)[-1].strip()
        return turkce_kodu_donustur(ifade).strip()
    except Exception:
        return ifade


def bicimlendir(kod, girinti=4):
    try:
        from ..kod_araclari import bicimlendir as _b
    except ImportError:
        from kod_araclari import bicimlendir as _b  # type: ignore
    return _b(kod, girinti)


DIL = Dil("turkod", "TürKod", (".trpy",), "#", True,
          dogrula=dogrula, pythona_cevir=pythona_cevir,
          ifade_cevir=ifade_cevir, bicimlendir=bicimlendir)
