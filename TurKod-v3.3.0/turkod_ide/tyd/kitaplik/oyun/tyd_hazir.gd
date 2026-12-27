# TYD'nin hazır kitaplıkları oyunda (Godot 4): kullan dosya ve kullan tarih.
#
# Python karşılığıyla (turkod_ide/tyd/kitaplik/standart.py: _Dosya, _Tarih, Zaman, Kayit) ve
# Dart karşılığıyla (tyd_oynatici/lib/hazir_kitapliklar.dart) aynı adları, aynı çıktıları ve
# aynı Türkçe hata iletilerini taşır. main.gd bunu yalnızca program dosya ya da tarih
# kullanıyorsa HK adıyla yükler; öbür oyunların main.gd'si değişmez.
#
# Kayıt klasörü: oyunun dosyaları Godot'un "user://" klasöründe durur (oyunun kendi kayıt
# klasörü; Windows, Linux ve macOS'ta çalışır, yazma izni hep vardır). Bu klasörün yeri
# project.godot'taki application/config/custom_user_dir_name ayarıyla oyunun adına bağlanır
# (turkod_ide/diller/tyd_dili.py oyun_projesi_yaz):
#   Windows: %APPDATA%\TurKod\oyun_kayitlari\<oyunun adı> - <dosyanın adı>
#   Linux:   ~/.local/share/TurKod/oyun_kayitlari/<oyunun adı> - <dosyanın adı>
#   macOS:   ~/Library/Application Support/TurKod/oyun_kayitlari/<oyunun adı> - <dosyanın adı>
# Oyunun adı oyun.ekran("Ad", ...) ile verilen başlıktır; TürKod'da oyun her çalıştırıldığında
# (ve oyunun EXE'sinde) aynı klasör kullanılır, bu yüzden rekor bir sonraki oyunda da durur.
# Dosya adı klasör içeremez ve bu klasörün dışına çıkamaz (/, \, .., : ... yasak).
#
# tarih.bekle oyunda yoktur: beklemek oyunu dondurur (denetçi TYD0523); zamanı her_kare ile say.
extends RefCounted

const T = preload("res://tyd.gd")

const GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
const AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos",
		"Eylül", "Ekim", "Kasım", "Aralık"]
const KLASOR = "user://"
const _GUN_US = 86400000000            # bir gün (mikrosaniye)


# Python'daki _yazi gibi: hata iletilerinde değerin yazısı.
static func _yazi(x) -> String:
	return T.yazi(x)


# standart.py _sayi: "gün" bir sayı olmalı; burada "x" var.
static func _sayi(x, ad: String):
	if x is bool or not T.sayi_mi(x):
		T.hata("\"%s\" bir sayı olmalı; burada \"%s\" var." % [ad, _yazi(x)])
		return null
	return x


static func _bagli_mi(ad: String, adlar: Array) -> bool:
	return adlar.has(ad)


# ------------------------------------------------------------------ JSON (kaydet / yükle)
# kaydet sözlüğü bu işaretle saklar: {"(sözlük)": {"Ece": 90}} (anahtarlarda sayı varsa
# [[anahtar, değer], ...]); yükle onu yine sözlük olarak verir. İşaretsiz JSON nesneleri
# (kendi türünden nesne, kayıt) kayıt olur. standart.py _SOZLUK_ISARETI ile aynı.
const SOZLUK_ISARETI = "(sözlük)"


# standart.py _json_e (kaydet: işaretli): TYD değeri → JSON'a yazılabilecek değer.
static func json_e(x):
	if T.silinmis_mi(x):
		return null
	if x is Kayit:
		var o := {}
		for k in x.d:
			o[k] = json_e(x.d[k])
		return o
	if x is Dictionary:
		var hepsi_yazi := true
		for k in x:
			if not k is String:
				hepsi_yazi = false
		if hepsi_yazi:
			var o := {}
			for k in x:
				o[k] = json_e(x[k])
			return {SOZLUK_ISARETI: o}
		var ciftler := []
		for k in x:
			ciftler.append([k, json_e(x[k])])
		return {SOZLUK_ISARETI: ciftler}
	if x is T.TydKayit:                 # kendi türler (tür Ad:): alanlarıyla, sırayla
		var o := {}
		for alan in x.tur["alanlar"]:
			o[alan] = json_e(x.d[alan])
		return o
	if x is Array:
		var l := []
		for e in x:
			l.append(json_e(e))
		return l
	if x is Zaman:
		return x.tyd_yazi()
	if x == null or x is String or x is bool or x is int or x is float:
		return x
	return _yazi(x)


static func _sozluk_anahtari_mi(k) -> bool:
	return k is String or k is int or k is float


# Godot'un JSON okuyucusu bütün sayıları ondalık okur: 16 ve daha uzun basamaklı tam sayılar
# yuvarlanmasın diye önce yazıya çevrilir ("\u0001tyd:9007199254740993"), tyd_den geri çevirir.
static func json_isaretle(metin: String) -> String:
	var r := RegEx.create_from_string("\"[^\"\\\\]*(?:\\\\.[^\"\\\\]*)*\"|-?\\d+(?:\\.\\d+)?(?:[eE][-+]?\\d+)?")
	var sonuc := ""
	var yer := 0
	for m in r.search_all(metin):
		var p := m.get_string()
		if p.length() > 15 and p.is_valid_int():
			sonuc += metin.substr(yer, m.get_start() - yer) + "\"\\u0001tyd:" + p + "\""
			yer = m.get_end()
	return sonuc + metin.substr(yer)


# standart.py _tyd_den: JSON → TYD değeri; diziler liste, işaretli nesneler sözlük, öteki
# nesneler kayıt olur. Godot'un JSON okuyucusu bütün sayıları ondalık verir: tam olanlar tam
# sayıya çevrilir (TYD'de tek sayı türü vardır; liste.öğe(2) gibi yerler tam sayı ister).
static func tyd_den(x):
	if x is String and x.begins_with("\u0001tyd:"):
		if x.length() > 25 or str(x.substr(5).to_int()) != x.substr(5):
			T.hata(T.SIGMADI)
			return 0
		return x.substr(5).to_int()
	if x is Dictionary:
		if x.size() == 1 and x.has(SOZLUK_ISARETI):
			var ic = x[SOZLUK_ISARETI]
			if ic is Dictionary:
				var s := {}
				for a in ic:
					s[a] = tyd_den(ic[a])
				return s
			if ic is Array:
				var uygun := true
				for c in ic:
					if not (c is Array and c.size() == 2 and _sozluk_anahtari_mi(c[0])):
						uygun = false
				if uygun:
					var s := {}
					for c in ic:
						s[T._anahtar(tyd_den(c[0]))] = tyd_den(c[1])
					return s
		var k := Kayit.new()
		for a in x:
			k.d[str(a)] = tyd_den(x[a])
		return k
	if x is Array:
		var l := []
		for e in x:
			l.append(tyd_den(e))
		return l
	if x is float and x == floor(x) and absf(x) < 9007199254740992.0:
		return int(x)
	return x


# Python'un json.dumps(değer, ensure_ascii=False, indent=2) çıktısının aynısı.
static func json_yaz(x, girinti: int = 0) -> String:
	var bos := "  ".repeat(girinti + 1)
	var son := "  ".repeat(girinti)
	if x == null:
		return "null"
	if x is bool:
		return "true" if x else "false"
	if x is int:
		return str(x)
	if x is float:
		return _json_sayi(x)
	if x is String:
		return _json_yazi(x)
	if x is Array:
		if x.is_empty():
			return "[]"
		var p := PackedStringArray()
		for e in x:
			p.append(bos + json_yaz(e, girinti + 1))
		return "[\n" + ",\n".join(p) + "\n" + son + "]"
	if x is Dictionary:
		if x.is_empty():
			return "{}"
		var p := PackedStringArray()
		for k in x:
			p.append(bos + _json_yazi(str(k)) + ": " + json_yaz(x[k], girinti + 1))
		return "{\n" + ",\n".join(p) + "\n" + son + "}"
	return _json_yazi(_yazi(x))


static func _json_sayi(x: float) -> String:
	if is_nan(x):
		return "NaN"
	if is_inf(x):
		return "Infinity" if x > 0 else "-Infinity"
	if x == floor(x) and absf(x) < 1e16:
		return "%d.0" % int(x)            # Python: 5.0
	return str(x)


static func _json_yazi(s: String) -> String:
	var p := PackedStringArray()
	for c in s:
		match c:
			"\"":
				p.append("\\\"")
			"\\":
				p.append("\\\\")
			"\n":
				p.append("\\n")
			"\r":
				p.append("\\r")
			"\t":
				p.append("\\t")
			"\b":
				p.append("\\b")
			"\f":
				p.append("\\f")
			_:
				if c.unicode_at(0) < 0x20:
					p.append("\\u%04x" % c.unicode_at(0))
				else:
					p.append(c)
	return "\"" + "".join(p) + "\""


# ------------------------------------------------------------------ kayıt (JSON nesnesi)
# standart.py Kayit: yükle ile gelen JSON nesnesi; alanlarına noktayla ulaşılır (kişi.ad).
class Kayit:
	extends RefCounted
	var d: Dictionary = {}

	func tyd_tur_adi() -> String:
		return "kayıt"

	func tyd_uye(ad: String):
		if d.has(ad):
			return d[ad]
		if ad == "öğe" or ad == "anahtarlar":
			return Callable(self, "tyd_bagli").bind(ad)
		T.hata("Bu kayıtta \"%s\" yok; olanlar: %s." % [ad, ", ".join(PackedStringArray(d.keys())) if not d.is_empty() else "(boş)"])
		return null

	func tyd_bagli(a: Array, ad: String):
		return tyd_cagir(ad, a, {})

	func tyd_ata(ad: String, deger) -> void:
		d[ad] = deger

	func tyd_cagir(ad: String, a: Array, _n: Dictionary):
		match ad:
			"öğe":
				var k = a[0]
				if k is int:
					var degerler := d.values()
					if k < 1 or k > degerler.size():
						T.hata("Kayıtta %d. değer yok, %d değer var." % [k, degerler.size()])
						return null
					return degerler[k - 1]
				return tyd_uye(T.yazi(k))
			"anahtarlar":
				return d.keys()
		if d.has(ad):
			return T.cagir(d[ad], a)
		T.hata("Bu kayıtta \"%s\" yok; olanlar: %s." % [ad, ", ".join(PackedStringArray(d.keys())) if not d.is_empty() else "(boş)"])
		return null

	func tyd_esit(b) -> bool:
		if not b is Kayit or b.d.size() != d.size():
			return false
		for k in d:
			if not b.d.has(k) or not T.esit(d[k], b.d[k]):
				return false
		return true

	func tyd_yazi() -> String:
		var p := PackedStringArray()
		for k in d:
			p.append(k + ": " + T.ic_yazi(d[k]))
		return "kayıt(" + ", ".join(p) + ")"


# ------------------------------------------------------------------ dosya
# standart.py _Dosya. Dosya adları oyunun kayıt klasörüne (user://) göredir.
class Dosya:
	extends RefCounted
	const UYELER = ["oku", "satırlar", "yaz", "ekle", "var_mı", "sil", "klasör_yap",
			"içindekiler", "kaydet", "yükle"]

	func tyd_tur_adi() -> String:
		return "dosya kitaplığı"

	func tyd_yazi() -> String:
		return "dosya kitaplığı"

	func tyd_uye(ad: String):
		if UYELER.has(ad):
			return Callable(self, "tyd_bagli").bind(ad)
		T.hata("dosya kitaplığında \"%s\" diye bir şey yok." % ad)
		return null

	func tyd_bagli(a: Array, ad: String):
		return tyd_cagir(ad, a, {})

	# Verilen ad → user:// içindeki yol; klasör ya da dışarı çıkan ad olursa "" (hata verilir).
	static func yol(x) -> String:
		var ad: String = T.yazi(x)
		if ad.strip_edges() == "":
			T.hata("Dosyanın adı boş olamaz; bir ad yaz, ör. dosya.kaydet(\"rekor\", puan).")
			return ""
		var yasak := false
		for c in ["/", "\\", ":", "*", "?", "\"", "<", ">", "|"]:
			if ad.contains(c):
				yasak = true
		if yasak or ad == "." or ad == ".." or ad.begins_with(".."):
			T.hata(("\"%s\" bir dosya adı olarak kullanılamaz. Oyunda dosyalar yalnızca oyunun " +
					"kendi kayıt klasöründe durur; bu yüzden adın içinde klasör (/ ya da \\), .. " +
					"ya da : * ? \" < > | olamaz. Yalnızca dosyanın adını yaz, ör. \"rekor.txt\".") % ad)
			return ""
		return KLASOR + ad

	static func _var(ad: String, tam: String) -> bool:
		if DirAccess.dir_exists_absolute(tam):
			T.hata("\"%s\" bir klasör, dosya değil." % ad)
			return false
		if not FileAccess.file_exists(tam):
			T.hata("\"%s\" diye bir dosya bulamadım. Adını ve klasörünü kontrol et." % ad)
			return false
		return true

	static func _oku(x):
		var tam := yol(x)
		if tam == "" or not _var(T.yazi(x), tam):
			return null
		var f := FileAccess.open(tam, FileAccess.READ)
		if f == null:
			T.hata("\"%s\" ile çalışılamadı." % T.yazi(x))
			return null
		var s := f.get_buffer(f.get_length()).get_string_from_utf8()
		f.close()
		if s != "" and s.unicode_at(0) == 0xFEFF:      # "\uFEFF" yazısı paketlenen oyunda boş yazıya dönüşüyor
			s = s.substr(1)
		return s.replace("\r\n", "\n").replace("\r", "\n")

	# Python'un yazı kipi gibi: Windows'ta satır sonları \r\n yazılır (okurken \n olur).
	static func _yazilacak(s: String) -> String:
		return s.replace("\n", "\r\n") if OS.get_name() == "Windows" else s

	static func _yaz(x, metin: String, ekle: bool) -> void:
		var tam := yol(x)
		if tam == "":
			return
		if DirAccess.dir_exists_absolute(tam):
			T.hata("\"%s\" bir klasör, dosya değil." % T.yazi(x))
			return
		var f: FileAccess = null
		if ekle and FileAccess.file_exists(tam):
			f = FileAccess.open(tam, FileAccess.READ_WRITE)
			if f != null:
				f.seek_end()
				if f.get_position() > 0:
					f.seek(f.get_position() - 1)
					if f.get_8() != 10:
						metin = "\n" + metin      # yaz ile yazılan son satır yeni satırla bitmiyordu
					f.seek_end()
		else:
			f = FileAccess.open(tam, FileAccess.WRITE)
		if f == null:
			T.hata("\"%s\" ile çalışılamadı." % T.yazi(x))
			return
		f.store_string(_yazilacak(metin))
		f.close()

	func tyd_cagir(ad: String, a: Array, _n: Dictionary):
		match ad:
			"oku":
				return _oku(a[0])
			"satırlar":
				var s = _oku(a[0])
				if s == null:
					return null
				if s == "":
					return []
				var l := Array(s.split("\n"))
				if l[-1] == "":
					l.pop_back()
				return l
			"yaz":
				_yaz(a[0], T.yazi(a[1]), false)
				return null
			"ekle":
				_yaz(a[0], T.yazi(a[1]) + "\n", true)
				return null
			"var_mı":
				var tam := yol(a[0])
				if tam == "":
					return false
				return FileAccess.file_exists(tam) or DirAccess.dir_exists_absolute(tam)
			"sil":
				var tam := yol(a[0])
				if tam == "" or not _var(T.yazi(a[0]), tam):
					return null
				if DirAccess.remove_absolute(tam) != OK:
					T.hata("\"%s\" ile çalışılamadı." % T.yazi(a[0]))
				return null
			"klasör_yap":
				T.hata("Oyunda klasör yapılamaz: oyunun dosyaları kendi kayıt klasöründe durur. " +
						"Dosyaya yalnızca adını ver, ör. dosya.kaydet(\"rekor\", puan).")
				return null
			"içindekiler":
				if a.size() > 0 and T.yazi(a[0]) != ".":
					T.hata("Oyunda yalnızca oyunun kendi kayıt klasörüne bakılabilir; " +
							"klasör adı vermeden dosya.içindekiler() yaz.")
					return null
				var adlar := Array(DirAccess.get_files_at(KLASOR))
				adlar.sort_custom(func(x, y): return x.to_lower() < y.to_lower())
				return adlar
			"kaydet":
				var HK = load("res://tyd_hazir.gd")
				var metin: String = HK.json_yaz(HK.json_e(a[1]))
				if T.durdu or T.bekleyen != null:
					return null
				_yaz(a[0], metin, false)
				return null
			"yükle":
				var s = _oku(a[0])
				if s == null:
					return null
				var j := JSON.new()
				if j.parse(load("res://tyd_hazir.gd").json_isaretle(s)) != OK:
					T.hata("\"%s\" kaydet ile saklanmış bir dosyaya benzemiyor." % T.yazi(a[0]))
					return null
				return load("res://tyd_hazir.gd").tyd_den(j.data)
		T.hata("dosya kitaplığında \"%s\" diye bir şey yok." % ad)
		return null


# ------------------------------------------------------------------ tarih
# Takvim hesabı (saat dilimsiz, Python'daki gibi): gün sayısı 1970-01-01'den.
static func gun_sayisi(y: int, m: int, g: int) -> int:
	y -= 1 if m <= 2 else 0
	var era := floori(y / 400.0)
	var yoe := y - era * 400
	var doy := floori((153 * (m + (-3 if m > 2 else 9)) + 2) / 5.0) + g - 1
	var doe := yoe * 365 + floori(yoe / 4.0) - floori(yoe / 100.0) + doy
	return era * 146097 + doe - 719468


static func takvim(gun: int) -> Array:
	var z := gun + 719468
	var era := floori(z / 146097.0)
	var doe := z - era * 146097
	var yoe := floori((doe - floori(doe / 1460.0) + floori(doe / 36524.0) - floori(doe / 146096.0)) / 365.0)
	var y := yoe + era * 400
	var doy := doe - (365 * yoe + floori(yoe / 4.0) - floori(yoe / 100.0))
	var mp := floori((5 * doy + 2) / 153.0)
	var d := doy - floori((153 * mp + 2) / 5.0) + 1
	var m := mp + (3 if mp < 10 else -9)
	return [y + (1 if m <= 2 else 0), m, d]


static func _ay_gunu(y: int, m: int) -> int:
	if m == 2:
		return 29 if (y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)) else 28
	return 30 if [4, 6, 9, 11].has(m) else 31


# Alanlardan zaman; geçersizse (31 Şubat, 25. saat ...) null.
static func kur(y: int, m: int, g: int, s: int = 0, dk: int = 0, sn: int = 0) -> Zaman:
	if y < 1 or y > 9999 or m < 1 or m > 12 or g < 1 or g > _ay_gunu(y, m):
		return null
	if s < 0 or s > 23 or dk < 0 or dk > 59 or sn < 0 or sn > 59:
		return null
	var z := Zaman.new()
	z.us = gun_sayisi(y, m, g) * _GUN_US + ((s * 60 + dk) * 60 + sn) * 1000000
	return z


static func simdi() -> Zaman:
	var t := Time.get_datetime_dict_from_system()   # yerel saat
	return kur(t["year"], t["month"], t["day"], t["hour"], t["minute"], t["second"])


static func bugun() -> Zaman:
	var t := Time.get_datetime_dict_from_system()
	return kur(t["year"], t["month"], t["day"])


# standart.py Zaman: bir gün ve saat. Özellikleri okunur; değiştirmek için ekle ile yenisi.
class Zaman:
	extends RefCounted
	var us: int = 0                       # 1970-01-01 00:00'dan beri mikrosaniye (saat dilimsiz)
	const YONTEMLER = ["ekle", "gün_farkı", "saniye_farkı", "önce_mi", "uzun", "saat_yazısı"]

	func tyd_tur_adi() -> String:
		return "zaman"

	@warning_ignore("integer_division")
	func gun() -> int:                    # tam bölme aşağı yuvarlanır (1970'ten önce de)
		var q: int = us / _GUN_US
		if q * _GUN_US > us:
			q -= 1
		return q

	func gunun_us() -> int:
		return us - gun() * _GUN_US

	@warning_ignore("integer_division")
	func alanlar() -> Array:          # [yıl, ay, gün, saat, dakika, saniye]
		var t: Array = load("res://tyd_hazir.gd").takvim(gun())
		var sn: int = gunun_us() / 1000000
		return [t[0], t[1], t[2], sn / 3600, (sn / 60) % 60, sn % 60]

	func haftanin_gunu() -> int:      # Pazartesi 1 ... Pazar 7 (1970-01-01 Perşembe)
		return posmod(gun() + 3, 7) + 1

	func tyd_uye(ad: String):
		var a := alanlar()
		match ad:
			"yıl": return a[0]
			"ay": return a[1]
			"gün": return a[2]
			"saat": return a[3]
			"dakika": return a[4]
			"saniye": return a[5]
			"haftanın_günü": return haftanin_gunu()
			"gün_adı": return GUNLER[haftanin_gunu() - 1]
			"ay_adı": return AYLAR[a[1] - 1]
		if YONTEMLER.has(ad):
			return Callable(self, "tyd_bagli").bind(ad)
		T.hata("zaman türünde \"%s\" diye bir şey yok." % ad)
		return null

	func tyd_bagli(a: Array, ad: String):
		return tyd_cagir(ad, a, {})

	func tyd_ata(ad: String, _deger) -> void:
		T.hata("Bir tarihin \"%s\" değeri değiştirilemez; yenisi için ekle(...) ya da tarih.oluştur(...) kullan." % ad)

	func _diger(o) -> Zaman:
		if not o is Zaman:
			T.hata("Karşılaştırmak için bir tarih ver (ör. tarih.bugün()).")
			return null
		return o

	func tyd_cagir(ad: String, a: Array, n: Dictionary):
		var H = load("res://tyd_hazir.gd")
		match ad:
			"ekle":
				var carpanlar := {"gün": 86400, "hafta": 604800, "saat": 3600, "dakika": 60, "saniye": 1}
				var tam := 0
				var ondalik := 0.0
				for k in n:
					if not carpanlar.has(k):
						T.hata("\"ekle\" komutunun \"%s\" diye bir girdisi yok." % k)
						return null
				for k in carpanlar:
					var v = H._sayi(n.get(k, 0), k)
					if v == null:
						return null
					if v is int:
						tam += v * carpanlar[k] * 1000000
					else:
						ondalik += v * carpanlar[k] * 1000000.0
				var z := Zaman.new()
				z.us = us + tam + int(T._yarim_cift(ondalik))
				var y: int = z.alanlar()[0]
				if y < 1 or y > 9999:
					T.hata("Bu tarih takvimin dışına çıkıyor; yıl 1 ile 9999 arasında olmalı.")
					return null
				return z
			"gün_farkı":
				var o := _diger(a[0])
				return null if o == null else o.gun() - gun()
			"saniye_farkı":
				var o := _diger(a[0])
				if o == null:
					return null
				return T._yarim_cift(float(o.us - us) / 1000.0) / 1000.0
			"önce_mi":
				var o := _diger(a[0])
				return null if o == null else us < o.us
			"uzun":
				var t := alanlar()
				return "%d %s %d %s" % [t[2], AYLAR[t[1] - 1], t[0], GUNLER[haftanin_gunu() - 1]]
			"saat_yazısı":
				var t := alanlar()
				return "%02d:%02d" % [t[3], t[4]]
		T.hata("zaman türünde \"%s\" diye bir şey yok." % ad)
		return null

	func tyd_esit(b) -> bool:
		return b is Zaman and b.us == us

	func tyd_sira() -> int:               # t1 < t2 ve liste.sırala()
		return us

	func tyd_yazi() -> String:
		var t := alanlar()
		var gun_yazisi := "%02d.%02d.%d" % [t[2], t[1], t[0]]
		if t[3] == 0 and t[4] == 0 and t[5] == 0:
			return gun_yazisi
		return gun_yazisi + " %02d:%02d" % [t[3], t[4]]


# tarih.oku'nun tanıdığı biçimler (Python: %d.%m.%Y %H:%M:%S ...): [desen, alan sırası].
const BICIMLER = [
	["^(\\d{1,2})\\.(\\d{1,2})\\.(\\d{4}) (\\d{1,2}):(\\d{1,2}):(\\d{1,2})$", ["g", "a", "y", "s", "d", "n"]],
	["^(\\d{1,2})\\.(\\d{1,2})\\.(\\d{4}) (\\d{1,2}):(\\d{1,2})$", ["g", "a", "y", "s", "d"]],
	["^(\\d{1,2})\\.(\\d{1,2})\\.(\\d{4})$", ["g", "a", "y"]],
	["^(\\d{1,2})/(\\d{1,2})/(\\d{4})$", ["g", "a", "y"]],
	["^(\\d{4})-(\\d{1,2})-(\\d{1,2})[ T](\\d{1,2}):(\\d{1,2}):(\\d{1,2})$", ["y", "a", "g", "s", "d", "n"]],
	["^(\\d{4})-(\\d{1,2})-(\\d{1,2}) (\\d{1,2}):(\\d{1,2})$", ["y", "a", "g", "s", "d"]],
	["^(\\d{4})-(\\d{1,2})-(\\d{1,2})$", ["y", "a", "g"]],
	["^(\\d{1,2}):(\\d{1,2})$", ["s", "d"]],
]


# standart.py _Tarih: bugünün tarihi, saat ve gün sayma (bekle oyunda yok).
class Tarih:
	extends RefCounted
	const UYELER = ["şimdi", "bugün", "oluştur", "oku", "bekle"]

	func tyd_tur_adi() -> String:
		return "tarih kitaplığı"

	func tyd_yazi() -> String:
		return "tarih kitaplığı"

	func tyd_uye(ad: String):
		if UYELER.has(ad):
			return Callable(self, "tyd_bagli").bind(ad)
		T.hata("tarih kitaplığında \"%s\" diye bir şey yok." % ad)
		return null

	func tyd_bagli(a: Array, ad: String):
		return tyd_cagir(ad, a, {})

	func tyd_cagir(ad: String, a: Array, n: Dictionary):
		var H = load("res://tyd_hazir.gd")
		match ad:
			"şimdi":
				return H.simdi()
			"bugün":
				return H.bugun()
			"oluştur":
				var adlar := ["yıl", "ay", "gün", "saat", "dakika", "saniye"]
				var v := []
				for i in adlar.size():
					var x = a[i] if i < a.size() else n.get(adlar[i], 0)
					var s = H._sayi(x, adlar[i])
					if s == null:
						return null
					v.append(int(s))
				var z = H.kur(v[0], v[1], v[2], v[3], v[4], v[5])
				if z == null:
					T.hata("%s.%s.%s diye bir tarih yok." % [T.yazi(a[2]), T.yazi(a[1]), T.yazi(a[0])])
				return z
			"oku":
				var s := T.yazi(a[0]).strip_edges()
				for b in BICIMLER:
					var r := RegEx.create_from_string(b[0])
					var m := r.search(s)
					if m == null:
						continue
					var v := {}
					for i in b[1].size():
						v[b[1][i]] = m.get_string(i + 1).to_int()
					var z
					if v.has("y"):
						z = H.kur(v["y"], v["a"], v["g"], v.get("s", 0), v.get("d", 0), v.get("n", 0))
					else:
						var t := Time.get_datetime_dict_from_system()
						z = H.kur(t["year"], t["month"], t["day"], v["s"], v["d"])
					if z != null:
						return z
				T.hata("\"%s\" bir tarih olarak okunamadı; şöyle yaz: \"03.12.2026\" ya da \"03.12.2026 14:30\"." % s)
				return null
			"bekle":
				T.hata("Oyunda tarih.bekle kullanılamaz: beklerken oyun donar. Geçen zamanı " +
						"her_kare komutunda say, ör. komut her_kare(süre): içinde geçen = geçen + süre.")
				return null
		T.hata("tarih kitaplığında \"%s\" diye bir şey yok." % ad)
		return null
