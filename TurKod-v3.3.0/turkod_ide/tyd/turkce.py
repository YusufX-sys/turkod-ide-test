"""Türkçe harf kuralları: büyük/küçük harf, ASCII katlama, yazım uzaklığı.

Python'un str.lower()/upper() işlevleri I/ı ve İ/i harflerini Türkçeye göre
çevirmez ("I".lower() == "i", "İ".lower() iki karakter olur); burada önce
Türkçe harfler elle çevrilir.
"""

_KUCUGE = str.maketrans({"I": "ı", "İ": "i"})
_BUYUGE = str.maketrans({"i": "İ", "ı": "I"})
_ASCII = str.maketrans({
    "ç": "c", "Ç": "C", "ğ": "g", "Ğ": "G", "ı": "i", "İ": "I",
    "ö": "o", "Ö": "O", "ş": "s", "Ş": "S", "ü": "u", "Ü": "U",
    "â": "a", "Â": "A", "î": "i", "Î": "I", "û": "u", "Û": "U",
})


def kucuk(metin: str) -> str:
    return metin.translate(_KUCUGE).lower()


def buyuk(metin: str) -> str:
    return metin.translate(_BUYUGE).upper()


def ascii_katla(metin: str) -> str:
    return metin.translate(_ASCII)


def mesafe(a: str, b: str) -> int:
    """Damerau-Levenshtein (yan yana iki harfin yer değiştirmesi 1 sayılır)."""
    la, lb = len(a), len(b)
    d = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(la + 1):
        d[i][0] = i
    for j in range(lb + 1):
        d[0][j] = j
    for i in range(1, la + 1):
        for j in range(1, lb + 1):
            maliyet = 0 if a[i - 1] == b[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + maliyet)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[la][lb]
