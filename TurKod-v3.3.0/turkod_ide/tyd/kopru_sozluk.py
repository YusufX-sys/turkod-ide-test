"""Köprü çıkarırken (kopru_cikar.py) yabancı adları Türkçeye çevirmek için sözcükler.

Önce TürKod'un kitaplık tablolarındaki (converter.MODUL_METOTLARI) bütün ad karşılığına
bakılır; yoksa ad sözcüklerine bölünür (get_user, getUser) ve her sözcük burada aranır.
İngilizcede fiil başta, Türkçede sonda olduğu için ilk sözcük fiilse sona alınır
(getUser → kullanıcı_al). Bir sözcük bile bilinmiyorsa ad çevrilmez: yanlış bir Türkçe
ad, İngilizce addan kötüdür.
"""

FIILLER = {
    "get": "al", "set": "ayarla", "add": "ekle", "append": "ekle", "insert": "ekle",
    "remove": "kaldır", "delete": "sil", "create": "oluştur", "make": "yap", "build": "kur",
    "read": "oku", "write": "yaz", "open": "aç", "close": "kapat", "find": "bul",
    "search": "ara", "sort": "sırala", "filter": "süz", "parse": "çözümle",
    "format": "biçimlendir", "load": "yükle", "save": "kaydet", "send": "gönder",
    "fetch": "getir", "start": "başlat", "stop": "durdur", "run": "çalıştır",
    "update": "güncelle", "reset": "sıfırla", "clear": "temizle", "copy": "kopyala",
    "move": "taşı", "show": "göster", "hide": "gizle", "draw": "çiz", "play": "oynat",
    "pause": "duraklat", "check": "denetle", "convert": "dönüştür", "calculate": "hesapla",
    "compute": "hesapla", "generate": "üret", "shuffle": "karıştır", "choose": "seç",
    "pick": "seç", "select": "seç", "split": "böl", "join": "birleştir", "merge": "birleştir",
    "replace": "değiştir", "trim": "kırp", "strip": "kırp", "compare": "karşılaştır",
    "round": "yuvarla", "count": "say", "print": "yazdır", "log": "kaydet", "wait": "bekle",
    "sleep": "uyu", "listen": "dinle", "connect": "bağlan", "disconnect": "bağlantıyı_kes",
    "download": "indir", "upload": "yükle", "encode": "kodla", "decode": "çöz",
    "encrypt": "şifrele", "decrypt": "şifre_çöz", "validate": "doğrula", "verify": "doğrula",
    "render": "çiz", "resize": "boyutlandır", "rotate": "döndür", "scale": "ölçekle",
    "flip": "çevir", "crop": "kırp", "fill": "doldur", "clean": "temizle", "test": "sına",
    "measure": "ölç", "translate": "çevir", "reverse": "ters_çevir", "push": "ekle",
    "pop": "çıkar", "shift": "kaydır", "go": "git", "jump": "zıpla", "turn": "dön",
    "change": "değiştir", "apply": "uygula", "call": "çağır", "use": "kullan",
    "enable": "etkinleştir", "disable": "kapat", "toggle": "değiştir", "register": "kaydet",
    "fit": "uydur", "predict": "tahmin_et", "train": "eğit", "learn": "öğren",
    "evaluate": "değerlendir", "describe": "betimle", "plot": "çiz", "list": "listele",
}

ADLAR = {
    "user": "kullanıcı", "name": "ad", "value": "değer", "key": "anahtar", "item": "öğe",
    "items": "öğeler", "list": "liste", "array": "dizi", "string": "yazı", "text": "metin",
    "number": "sayı", "size": "boyut", "length": "uzunluk", "width": "genişlik",
    "height": "yükseklik", "color": "renk", "colour": "renk", "file": "dosya", "path": "yol",
    "folder": "klasör", "directory": "klasör", "dir": "klasör", "date": "tarih",
    "time": "zaman", "day": "gün", "days": "günler", "month": "ay", "year": "yıl",
    "hour": "saat", "minute": "dakika", "second": "saniye", "data": "veri", "url": "adres",
    "address": "adres", "request": "istek", "response": "yanıt", "error": "hata",
    "message": "ileti", "event": "olay", "element": "öğe", "node": "düğüm", "tree": "ağaç",
    "image": "resim", "picture": "resim", "sound": "ses", "music": "müzik", "point": "nokta",
    "line": "çizgi", "circle": "daire", "rect": "dikdörtgen", "rectangle": "dikdörtgen",
    "square": "kare", "position": "konum", "speed": "hız", "angle": "açı", "score": "puan",
    "player": "oyuncu", "game": "oyun", "level": "seviye", "random": "rastgele",
    "min": "en_küçük", "max": "en_büyük", "sum": "toplam", "average": "ortalama",
    "mean": "ortalama", "median": "ortanca", "first": "ilk", "last": "son", "next": "sonraki",
    "previous": "önceki", "prev": "önceki", "index": "sıra", "id": "kimlik", "type": "tür",
    "option": "seçenek", "options": "seçenekler", "config": "ayar", "settings": "ayarlar",
    "table": "tablo", "row": "satır", "column": "sütun", "cell": "hücre", "page": "sayfa",
    "window": "pencere", "button": "düğme", "input": "girdi", "output": "çıktı",
    "result": "sonuç", "total": "toplam", "price": "fiyat", "email": "e_posta",
    "password": "parola", "header": "başlık", "title": "başlık", "body": "gövde",
    "status": "durum", "code": "kod", "server": "sunucu", "client": "istemci",
    "connection": "bağlantı", "database": "veritabanı", "query": "sorgu", "cache": "önbellek",
    "empty": "boş", "valid": "geçerli", "visible": "görünür", "enabled": "etkin",
    "active": "etkin", "ready": "hazır", "upper": "büyük_harf", "lower": "küçük_harf",
    "char": "karakter", "character": "karakter", "word": "sözcük", "words": "sözcükler",
    "sentence": "cümle", "letter": "harf", "digit": "rakam", "money": "para", "rate": "oran",
    "percent": "yüzde", "distance": "uzaklık", "area": "alan", "volume": "hacim",
    "weight": "ağırlık", "temperature": "sıcaklık", "celsius": "santigrat",
    "fahrenheit": "fahrenhayt", "choice": "seçim", "sqrt": "karekök", "abs": "mutlak",
    "pow": "üs", "power": "üs", "sin": "sinüs", "cos": "kosinüs", "tan": "tanjant",
    "floor": "taban", "ceil": "tavan", "x": "x", "y": "y", "z": "z", "a": "a", "b": "b",
    "n": "n", "i": "i", "count": "sayı", "all": "tümü", "new": "yeni", "old": "eski",
    "default": "varsayılan", "info": "bilgi", "content": "içerik", "source": "kaynak",
    "target": "hedef", "step": "adım", "start": "başlangıç", "end": "son", "stop": "bitiş",
    "left": "sol", "right": "sağ", "top": "üst", "bottom": "alt", "center": "orta",
    "key_code": "tuş_kodu", "mouse": "fare", "keyboard": "klavye", "screen": "ekran",
    "background": "arka_plan", "font": "yazı_tipi", "style": "stil", "theme": "tema",
    "sprite": "kukla", "world": "dünya", "map": "harita", "seed": "tohum", "model": "model",
    "label": "etiket", "labels": "etiketler", "feature": "özellik", "features": "özellikler",
    "sample": "örnek", "samples": "örnekler", "weight_": "ağırlık", "number_of": "sayısı",
    "callback": "geri_çağrı", "handler": "işleyici", "timeout": "zaman_aşımı",
    "encoding": "kodlama", "mode": "kip", "flag": "bayrak", "flags": "bayraklar",
    "args": "girdiler", "kwargs": "adlı_girdiler", "obj": "nesne", "object": "nesne",
    "func": "işlev", "function": "işlev", "fn": "işlev", "iterable": "dizi", "seq": "dizi",
    "sequence": "dizi", "base": "taban", "radius": "yarıçap", "degrees": "derece",
    "radians": "radyan", "unit": "birim", "units": "birimler", "lang": "dil",
    "language": "dil", "country": "ülke", "city": "şehir", "weather": "hava",
    "version": "sürüm", "station": "istasyon", "student": "öğrenci", "teacher": "öğretmen",
    "school": "okul", "book": "kitap", "lesson": "ders", "question": "soru", "answer": "cevap",
    "animal": "hayvan", "car": "araba", "house": "ev", "friend": "arkadaş", "team": "takım",
}

# Bu sözcüklerden biri geçen ad çevrilmez (Türkçede ek ile söylenir; sıra bozulur).
EDATLAR = {"by", "of", "to", "from", "with", "at", "in", "on", "for", "as", "and", "or"}

# Sık görülen kalıplar (bütün ad).
KALIPLAR = {
    "tostring": "yazıya", "touppercase": "büyük_harfe", "tolowercase": "küçük_harfe",
    "isempty": "boş_mu", "length": "uzunluk", "size": "boyut", "keys": "anahtarlar",
    "values": "değerler", "items": "öğeler", "isnan": "sayı_değil_mi",
}
