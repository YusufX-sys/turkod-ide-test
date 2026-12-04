"""Python dosyaları (.py): çevrilmeden denetlenir ve çalıştırılır."""
import ast

try:
    from ..ast_katmani import DogrulamaHatasi, DogrulamaSonucu, _hata_mesajini_cevir
    from . import Dil
except ImportError:  # paketsiz çalıştırma
    from ast_katmani import DogrulamaHatasi, DogrulamaSonucu, _hata_mesajini_cevir  # type: ignore
    from diller import Dil  # type: ignore


def dogrula(kod):
    try:
        agac = ast.parse(kod or "")
    except SyntaxError as e:
        return DogrulamaSonucu(False, [DogrulamaHatasi(
            _hata_mesajini_cevir(e.msg or ""), e.lineno, e.offset)])
    return DogrulamaSonucu(True, [], kod or "", agac)


def pythona_cevir(kod, yerel_moduller=None):
    return kod


def ifade_cevir(ifade, baglam=""):
    return ifade


DIL = Dil("python", "Python", (".py", ".pyw"), "#", True,
          dogrula=dogrula, pythona_cevir=pythona_cevir, ifade_cevir=ifade_cevir)
