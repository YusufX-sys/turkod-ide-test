# TYD çalışma kitaplığı (Godot 4, GDScript).
#
# TYD'den üretilen main.gd bunu T adıyla kullanır. Değer anlamı Python ve Dart hedefleriyle
# aynıdır: tek sayı türü (7 / 2 = 3.5), tam değerler .0 olmadan yazılır, listeler 1'den
# sayılır, Türkçe ı/İ kuralı. GDScript'te istisna olmadığı için ilk hatada oyun durur ve
# satırıyla Türkçe bir ileti yazılır.
#
# dene / olmazsa: dene bloğunun içindeyken (dene_derinligi > 0) hata oyunu durdurmaz; ileti
# "bekleyen" olarak saklanır. main.gd her deyimden sonra bekleyen'e bakar: dene gövdesinden
# çıkar, komuttan null ile döner; dene bitince olmazsa gövdesi hata_al() ile çalışır.
extends RefCounted

static var satir := 0
static var durdu := false
static var kok: Node = null
static var dizin := ""
static var dene_derinligi := 0
static var bekleyen = null
const YOK = "\u0001tyd_yok"


static func hata(mesaj: String) -> void:
	if durdu:
		return
	if dene_derinligi > 0:
		if bekleyen == null:
			bekleyen = mesaj
		return
	durdu = true
	printerr("Hata (%d. satır): %s" % [satir, mesaj])
	if kok != null and kok.is_inside_tree():
		kok.get_tree().quit(1)


# olmazsa: yakalanan hatanın iletisi; bekleyen hata temizlenir.
static func hata_al() -> String:
	var m: String = bekleyen
	bekleyen = null
	return m


# ------------------------------------------------------------------ değerler
static func sayi_mi(x) -> bool:
	return x is int or x is float


# sırala: sayılar ve yazılar karışıksa sıralanamaz (Python, Dart ve JS'te de aynı ileti).
static func _sira_karisik(degerler: Array) -> bool:
	var sayi := false
	var yazi_var := false
	for d in degerler:
		if d is String:
			yazi_var = true
		elif sayi_mi(d):
			sayi = true
	if sayi and yazi_var:
		hata("Liste sıralanamıyor: sayı ile yazı karşılaştırılamaz.")
		return true
	return false


static func tur_adi(x) -> String:
	if x is bool:
		return "doğru/yanlış"
	if sayi_mi(x):
		return "sayı"
	if x is String:
		return "yazı"
	if x is Array:
		return "liste"
	if x is Dictionary:
		return "sözlük"
	if x == null:
		return "yok"
	if x is Object and x.has_method("tyd_tur_adi"):
		return x.tyd_tur_adi()
	return "nesne"


static func kucuk(s: String) -> String:
	return s.replace("I", "ı").replace("İ", "i").to_lower()


static func buyuk(s: String) -> String:
	return s.replace("i", "İ").replace("ı", "I").to_upper()


static func _g12(x: float) -> String:
	var ust := int(floor(log(absf(x)) / log(10.0))) if x != 0.0 else 0
	if ust < -4 or ust >= 12:
		# Python'daki "%.12g": 1.26765060023e+30 (Godot'un kendi "%e"si böyle yazmaz)
		var m := String.num(x / pow(10.0, ust), 11)
		if absf(m.to_float()) >= 10.0:
			ust += 1
			m = String.num(x / pow(10.0, ust), 11)
		if m.contains("."):
			m = m.rstrip("0").rstrip(".")
		return "%se%s%02d" % [m, "-" if ust < 0 else "+", absi(ust)]
	var s := String.num(x, maxi(0, 11 - ust))
	if absf(s.to_float()) >= 1e12:          # 999999999999.96 yuvarlanınca bir basamak büyür
		return "-1e+12" if x < 0.0 else "1e+12"
	return s


static func yazi(x) -> String:
	if x is bool:
		return "doğru" if x else "yanlış"
	if x == null:
		return "yok"
	if x is float:
		if is_nan(x) or is_inf(x):
			return "tanımsız"
		if x == floor(x) and absf(x) < 1e15:
			return str(int(x))
		return _g12(x)
	if x is Array:
		var p := PackedStringArray()
		for e in x:
			p.append("\"%s\"" % e if e is String else yazi(e))
		return "liste(" + ", ".join(p) + ")"
	if x is Dictionary:
		var p := PackedStringArray()
		for k in x:
			p.append(ic_yazi(k) + ": " + ic_yazi(x[k]))
		return "sözlük(" + ", ".join(p) + ")"
	if x is Object and x.has_method("tyd_yazi"):
		return x.tyd_yazi()
	return str(x)


# Liste, sözlük ve kendi türlerin içindeki değer: yazılar tırnakla gösterilir.
static func ic_yazi(e) -> String:
	return "\"%s\"" % e if e is String else yazi(e)


# "Merhaba {ad}": parçalar yazıya çevrilip birleştirilir.
static func bicim(parcalar: Array) -> String:
	var p := PackedStringArray()
	for x in parcalar:
		p.append(yazi(x))
	return "".join(p)


static func yazdir(degerler: Array) -> void:
	if durdu or bekleyen != null:
		return          # hatadan sonra hiçbir şey yazılmaz (GDScript'te istisna yok)
	var p := PackedStringArray()
	for d in degerler:
		p.append(yazi(d))
	print(" ".join(p))


static func esit(a, b) -> bool:
	if a is Array and b is Array:
		if a.size() != b.size():
			return false
		for i in a.size():
			if not esit(a[i], b[i]):
				return false
		return true
	if a is Dictionary and b is Dictionary:
		if a.size() != b.size():
			return false
		for k in a:
			if not b.has(k) or not esit(a[k], b[k]):
				return false
		return true
	if a is Object and b is Object and a.has_method("tyd_esit"):
		return a.tyd_esit(b)
	if sayi_mi(a) and sayi_mi(b):
		return a == b
	if typeof(a) != typeof(b):
		return false
	return a == b


# ------------------------------------------------------------------ işlemler
static func kosul(v) -> bool:
	if durdu or bekleyen != null:
		return false    # hatadan sonra döngüler ve koşullar hemen biter
	if not v is bool:
		hata("Koşul doğru ya da yanlış olmalı; burada %s var." % tur_adi(v))
		return false
	return v


static func eksi(v):
	if not sayi_mi(v):
		hata("%s eksi yapılamaz." % tur_adi(v))
		return 0
	return -v


static func degil(v) -> bool:
	if not v is bool:
		hata("değil yalnızca doğru/yanlış ile kullanılır.")
		return false
	return not v


static func kez(n) -> int:
	if not sayi_mi(n):
		hata("Tekrar sayısı bir sayı olmalı.")
		return 0
	return maxi(0, int(n))


static func gez(x) -> Array:
	if x is Array:
		return x.duplicate()
	if x is Dictionary:
		return x.keys()
	if x is String:
		var l := []
		for c in x:
			l.append(c)
		return l
	hata("Bir %s içinde gezilemez; liste ya da yazı olmalı." % tur_adi(x))
	return []


static func islem(op: String, a, b):
	match op:
		"=":
			return esit(a, b)
		"<>":
			return not esit(a, b)
		"<", ">", "<=", ">=":
			if not ((sayi_mi(a) and sayi_mi(b)) or (a is String and b is String)):
				hata("%s ile %s karşılaştırılamaz." % [tur_adi(a), tur_adi(b)])
				return false
			match op:
				"<": return a < b
				">": return a > b
				"<=": return a <= b
				_: return a >= b
		"+":
			if a is String or b is String:
				return yazi(a) + yazi(b)
			if a is Array and b is Array:
				return a + b
			if a is bool or b is bool:
				hata("doğru/yanlış değerleriyle toplama yapılamaz.")
				return 0
			if sayi_mi(a) and sayi_mi(b):
				return a + b
			hata("%s ile %s arasında toplama yapamam." % [tur_adi(a), tur_adi(b)])
			return 0
	if not (sayi_mi(a) and sayi_mi(b)):
		var adlar := {"-": "çıkarma", "*": "çarpma", "/": "bölme", "%": "kalan"}
		hata("%s ile %s arasında %s yapamam." % [tur_adi(a), tur_adi(b), adlar.get(op, op)])
		return 0
	match op:
		"-":
			return a - b
		"*":
			return a * b
		"/":
			if b == 0:
				hata("Sıfıra bölünemez.")
				return 0
			var r := float(a) / float(b)
			return int(r) if r == floor(r) and absf(r) < 1e15 else r
		"%":
			if b == 0:
				hata("Sıfıra bölünemez.")
				return 0
			if a is int and b is int:
				return posmod(a, b)
			return fposmod(a, b)
	hata("Bilinmeyen işlem: " + op)
	return null


# ------------------------------------------------------------------ yerleşikler
static func yer(ad: String) -> Callable:
	return Callable(load("res://tyd.gd"), "yer_bagli").bind(ad)


# aralık(a, b, adım: n): b dahil; adım eksi olabilir, 0 olamaz.
static func aralik_adim(a: Array, adim) -> Array:
	var x := 1
	var y := int(_sayi(a[0], "aralık"))
	if a.size() == 2:
		x = y
		y = int(_sayi(a[1], "aralık"))
	var s := int(_sayi(adim, "aralık"))
	if s == 0:
		hata("aralık'ın adımı 0 olamaz.")
		return []
	return range(x, y + (1 if s > 0 else -1), s)


# Komut değer olarak verilince (süz, dönüştür, bul, sırala(göre:)): tek girdiyle çağrılır.
static func _f(f, x):
	return cagir(f, [x])


# parça(baş, son): 1'den sayılır, iki uç dahil; taşan uçlar kırpılır. [i, j)
static func _parca_araligi(n: int, bas, son) -> Array:
	var i: int = max(int(_sayi(bas, "parça")), 1) - 1
	var j: int = max(min(int(_sayi(son, "parça")), n), 0)
	return [i, max(i, j)]


static func yer_bagli(args: Array, ad: String):
	return yer_cagir(ad, args)


static func _sayi(x, ad: String) -> float:
	if not sayi_mi(x):
		hata("\"%s\" bir sayı bekliyor; burada %s var." % [ad, tur_adi(x)])
		return 0.0
	return float(x)


static func _yarim_cift(x: float) -> float:
	var t: float = floor(x)
	var f: float = x - t
	if f > 0.5:
		return t + 1
	if f < 0.5:
		return t
	return t if fmod(t, 2.0) == 0.0 else t + 1


static func _uc(args: Array, buyuk_mu: bool):
	var l: Array = args[0] if args.size() == 1 and args[0] is Array else args
	if l.is_empty():
		hata("Boş listede en büyük/en küçük yok.")
		return null
	var en = l[0]
	for x in l.slice(1):
		if not ((sayi_mi(x) and sayi_mi(en)) or (x is String and en is String)):
			hata("%s ile %s karşılaştırılamaz." % [tur_adi(x), tur_adi(en)])
			return null
		if (x > en) == buyuk_mu and x != en:
			en = x
	return en


static func yer_cagir(ad: String, a: Array):
	match ad:
		"uzunluk":
			if a[0] is Dictionary:
				return a[0].size()
			if a[0] is Array or a[0] is String:
				return a[0].size() if a[0] is Array else a[0].length()
			hata("%s türünün uzunluğu olmaz." % tur_adi(a[0]))
			return 0
		"liste":
			return a.duplicate()
		"sayıya":
			if sayi_mi(a[0]):
				return a[0]
			var m := yazi(a[0]).strip_edges().replace(",", ".")
			if m.is_valid_int():
				return m.to_int()
			if m.is_valid_float():
				return m.to_float()
			hata("\"%s\" bir sayıya çevrilemiyor." % yazi(a[0]))
			return 0
		"yazıya":
			return yazi(a[0])
		"girdi":
			hata("Oyunda girdi kullanılamaz; tuşları oyun.tuş(...) ile okuyun.")
			return ""
		"rastgele":
			return randi_range(int(_sayi(a[0], ad)), int(_sayi(a[1], ad)))
		"aralık":
			return aralik_adim(a, 1)
		"yuvarla":
			var b := int(_sayi(a[1], ad)) if a.size() > 1 else 0
			if b == 0:
				return int(_yarim_cift(_sayi(a[0], ad)))
			var k := pow(10.0, b)
			return _yarim_cift(_sayi(a[0], ad) * k) / k
		"mutlak":
			return absf(_sayi(a[0], ad)) if a[0] is float else absi(int(_sayi(a[0], ad)))
		"en_büyük":
			return _uc(a, true)
		"en_küçük":
			return _uc(a, false)
		"toplam":
			var t = 0
			for x in a[0]:
				t += _sayi(x, ad) if x is float else int(_sayi(x, ad))
			return t
		"hata_ver":
			hata(yazi(a[0]))
			return null
	hata("\"%s\" diye bir komut yok." % ad)
	return null


static func cagir(hedef, args: Array):
	if hedef is Dictionary and hedef.has("alanlar") and hedef.has("komutlar"):
		return kayit_yap(hedef, args, {})        # tür değer olarak verilip çağrılınca
	if hedef is Callable:
		if hedef.get_method() == "yer_bagli" or hedef.get_method() == "tyd_bagli":
			return hedef.call(args)
		return hedef.callv(args)
	hata("Bu bir komut değil; çağrılamaz.")
	return null


# ------------------------------------------------------------------ köprü (godot karşılığı)
# Köprüdeki `godot Sınıf` satırı: Godot'un tekil nesnesi (Time, Input, OS ...) ya da
# yeni bir nesnesi; köprü üyeleri bu nesnenin yöntemleri ve özellikleridir.
static func godot_nesnesi(ad: String):
	if Engine.has_singleton(ad):
		return Engine.get_singleton(ad)
	if ClassDB.class_exists(ad) and ClassDB.can_instantiate(ad):
		var n = ClassDB.instantiate(ad)
		if n is Node and kok != null:
			kok.add_child(n)
		return n
	hata("Godot'ta \"%s\" diye bir sınıf yok; köprüdeki godot satırına bakın." % ad)
	return null


static func godot_cagir(nesne, yontem: String, a: Array):
	if durdu or bekleyen != null or nesne == null or silinmis_mi(nesne):
		return null
	if not nesne.has_method(yontem):
		hata("Godot'taki nesnede \"%s\" diye bir yöntem yok." % yontem)
		return null
	return nesne.callv(yontem, a)


static func godot_al(nesne, ad: String):
	if durdu or bekleyen != null or nesne == null or silinmis_mi(nesne):
		return null
	return nesne.get(ad)


static func godot_ata(nesne, ad: String, deger) -> void:
	if durdu or bekleyen != null or nesne == null or silinmis_mi(nesne):
		return
	nesne.set(ad, deger)


# ------------------------------------------------------------------ üyeler
static func silinmis_mi(nesne) -> bool:
	if nesne is Object and not is_instance_valid(nesne):
		hata("Bu nesne artık yok (silindi ya da sahne değişti).")
		return true
	return false


static func uye(nesne, ad: String):
	if silinmis_mi(nesne):
		return null
	if nesne is Object and nesne.has_method("tyd_uye"):
		return nesne.tyd_uye(ad)
	if nesne is Array or nesne is String:
		hata("\"%s\" bir komut; parantezle çağrılır: %s(...)." % [ad, ad])
		return null
	hata("\"%s\" diye bir şey bulamadım." % ad)
	return null


static func ata(nesne, ad: String, deger) -> void:
	if durdu or bekleyen != null or silinmis_mi(nesne):
		return
	if nesne is Object and nesne.has_method("tyd_ata"):
		nesne.tyd_ata(ad, deger)
		return
	hata("Bu değere \"%s\" verilemez." % ad)


static func uye_cagir(nesne, ad: String, a: Array, n: Dictionary):
	if durdu or bekleyen != null or silinmis_mi(nesne):
		return null
	if nesne is Object and nesne.has_method("tyd_cagir"):
		return nesne.tyd_cagir(ad, a, n)
	if nesne is Dictionary:
		return _sozluk_cagir(nesne, ad, a)
	if nesne is Array:
		match ad:
			"ekle":
				nesne.append(a[0])
				return null
			"çıkar":
				for i in nesne.size():
					if esit(nesne[i], a[0]):
						nesne.remove_at(i)
						return null
				hata("%s listede yok; çıkarılamadı." % yazi(a[0]))
				return null
			"içerir":
				for e in nesne:
					if esit(e, a[0]):
						return true
				return false
			"sırala":
				var once = func(x, y): return x < y if sayi_mi(x) and sayi_mi(y) else yazi(x) < yazi(y)
				if n.has("göre"):
					# Kararlı sıralama (eşit anahtarlar yerini korur): ekleyerek sıralama.
					var anahtar := []
					for e in nesne:
						anahtar.append(_f(n["göre"], e))
					if _sira_karisik(anahtar):
						return null
					var sira := []
					for k in nesne.size():
						var yer := sira.size()
						while yer > 0 and once.call(anahtar[k], anahtar[sira[yer - 1]]):
							yer -= 1
						sira.insert(yer, k)
					var eski: Array = nesne.duplicate()
					for k in sira.size():
						nesne[k] = eski[sira[k]]
					return null
				if _sira_karisik(nesne):
					return null
				nesne.sort_custom(once)
				return null
			"süz":
				var l := []
				for e in nesne:
					var v = _f(a[0], e)
					if typeof(v) == TYPE_BOOL and v:
						l.append(e)
				return l
			"dönüştür":
				var l := []
				for e in nesne:
					l.append(_f(a[0], e))
				return l
			"bul":
				for e in nesne:
					var v = _f(a[0], e)
					if typeof(v) == TYPE_BOOL and v:
						return e
				return null
			"parça":
				var r := _parca_araligi(nesne.size(), a[0], a[1])
				return nesne.slice(r[0], r[1])
			"ilk", "son":
				if nesne.is_empty():
					hata("Liste boş; %s öğe yok." % ad)
					return null
				return nesne[0] if ad == "ilk" else nesne[-1]
			"sıra":
				for i in nesne.size():
					if esit(nesne[i], a[0]):
						return i + 1
				return 0
			"birleştir":
				var ayrac := yazi(a[0]) if a.size() > 0 else ""
				var parcalar := PackedStringArray()
				for e in nesne:
					parcalar.append(yazi(e))
				return ayrac.join(parcalar)
			"ekle_başa":
				nesne.insert(0, a[0])
				return null
			"boş_mu":
				return nesne.is_empty()
			"ters":
				nesne.reverse()
				return null
			"öğe":
				var s = a[0]
				if not s is int or s < 1 or s > nesne.size():
					hata("Listede %s. öğe yok, listede %d öğe var." % [yazi(s), nesne.size()])
					return null
				return nesne[s - 1]
			"koy":
				var s = a[0]
				if not s is int or s < 1 or s > nesne.size():
					hata("Listede %s. öğe yok, listede %d öğe var." % [yazi(s), nesne.size()])
					return null
				nesne[s - 1] = a[1]
				return null
		hata("liste türünde \"%s\" diye bir şey yok." % ad)
		return null
	if nesne is String:
		match ad:
			"büyük":
				return buyuk(nesne)
			"küçük":
				return kucuk(nesne)
			"kırp":
				return nesne.strip_edges()
			"içerir":
				return nesne.contains(yazi(a[0]))
			"değiştir":
				return nesne.replace(yazi(a[0]), yazi(a[1]))
			"başlıyor_mu":
				return nesne.begins_with(yazi(a[0]))
			"bitiyor_mu":
				return nesne.ends_with(yazi(a[0]))
			"parça":
				var r := _parca_araligi(nesne.length(), a[0], a[1])
				return nesne.substr(r[0], r[1] - r[0])
			"tekrar":
				return nesne.repeat(max(0, int(_sayi(a[0], ad))))
			"harfler":
				var l := []
				for c in nesne:
					l.append(c)
				return l
			"boş_mu":
				return nesne.is_empty()
			"böl":
				if a.is_empty():
					return Array(nesne.split(" ", false))
				return Array(nesne.split(yazi(a[0])))
		hata("yazı türünde \"%s\" diye bir şey yok." % ad)
		return null
	hata("\"%s\" diye bir şey bulamadım." % ad)
	return null


# ------------------------------------------------------------------ sözlük
# Sözlüğün anahtarı yazı ya da sayıdır; tam değerli ondalık sayılar tam sayı olarak saklanır
# (Godot'ta 1 ile 1.0 ayrı anahtardır, TYD'de aynı sayı).
static func _anahtar(k):
	if k is float and k == floor(k) and absf(k) < 1e15:
		return int(k)
	if k is String or k is int or k is float:
		return k
	hata("Sözlüğün anahtarı yazı ya da sayı olmalı; burada %s var." % tur_adi(k))
	return null


static func sozluk_yap(ogeler: Array) -> Dictionary:
	var s := {}
	for i in range(0, ogeler.size(), 2):
		s[_anahtar(ogeler[i])] = ogeler[i + 1]
	return s


static func _sozluk_cagir(s: Dictionary, ad: String, a: Array):
	match ad:
		"al":
			var k = _anahtar(a[0])
			if s.has(k):
				return s[k]
			if a.size() > 1:
				return a[1]
			hata("Sözlükte %s yok." % ic_yazi(a[0]))
			return null
		"koy":
			s[_anahtar(a[0])] = a[1]
			return null
		"içerir":
			return s.has(_anahtar(a[0]))
		"çıkar":
			var k = _anahtar(a[0])
			if not s.has(k):
				hata("Sözlükte %s yok; çıkarılamadı." % ic_yazi(a[0]))
				return null
			s.erase(k)
			return null
		"anahtarlar":
			return s.keys()
		"değerler":
			return s.values()
	hata("sözlük türünde \"%s\" diye bir şey yok." % ad)
	return null


# ------------------------------------------------------------------ kendi türler (tür Ad:)
# Tür tanımı bir Dictionary'dir: ad, alanlar (adlar), varsayılanlar (Callable ya da null:
# zorunlu), komutlar (ad → [Callable, girdi adları]). Komutların ilk girdisi nesnenin
# kendisidir (bu). main.gd tanımı _ready'de T.tur_tanim ile kurar.
static func tur_tanim(ad: String, alanlar: Array, varsayilanlar: Array, komutlar: Dictionary) -> Dictionary:
	return {"ad": ad, "alanlar": alanlar, "varsayilanlar": varsayilanlar, "komutlar": komutlar}


static func kayit_yap(tur: Dictionary, a: Array, n: Dictionary):
	if durdu or bekleyen != null:
		return null
	var alanlar: Array = tur["alanlar"]
	if a.size() > alanlar.size():
		hata("\"%s\" en çok %d değer alıyor, burada %d verildi." % [tur["ad"], alanlar.size(), a.size()])
		return null
	for k in n:
		if not alanlar.has(k):
			hata("\"%s\" türünde \"%s\" diye bir alan yok." % [tur["ad"], k])
			return null
		if alanlar.find(k) < a.size():
			hata("\"%s\" girdisi iki kez verildi." % k)
			return null
	var kayit := TydKayit.new()
	kayit.tur = tur
	for i in alanlar.size():
		var alan: String = alanlar[i]
		if i < a.size():
			kayit.d[alan] = a[i]
		elif n.has(alan):
			kayit.d[alan] = n[alan]
		elif tur["varsayilanlar"][i] != null:
			kayit.d[alan] = tur["varsayilanlar"][i].call()
		else:
			hata("\"%s\" için \"%s\" girdisi verilmedi." % [tur["ad"], alan])
			return null
	return kayit


class TydKayit:
	extends RefCounted
	var tur: Dictionary = {}
	var d: Dictionary = {}

	func tyd_tur_adi() -> String:
		return tur["ad"]

	func tyd_uye(ad: String):
		if d.has(ad):
			return d[ad]
		if tur["komutlar"].has(ad):
			# Komut değer olarak okunursa: bu'yu başa koyup çağıran bağlı komut
			return Callable(self, "tyd_bagli").bind(ad)
		load("res://tyd.gd").hata("%s türünde \"%s\" diye bir şey yok." % [tur["ad"], ad])
		return null

	func tyd_bagli(a: Array, ad: String):
		return tyd_cagir(ad, a, {})

	func tyd_ata(ad: String, deger) -> void:
		if d.has(ad):
			d[ad] = deger
			return
		load("res://tyd.gd").hata("%s türünde \"%s\" diye bir alan yok." % [tur["ad"], ad])

	func tyd_cagir(ad: String, a: Array, n: Dictionary):
		if not tur["komutlar"].has(ad):
			if d.has(ad):
				return load("res://tyd.gd").cagir(d[ad], a)
			load("res://tyd.gd").hata("%s türünde \"%s\" diye bir şey yok." % [tur["ad"], ad])
			return null
		var k: Array = tur["komutlar"][ad]
		var girdiler: Array = [self] + a
		var adlar: Array = k[1]
		for i in range(a.size(), adlar.size()):
			girdiler.append(n.get(adlar[i], load("res://tyd.gd").YOK))
		while girdiler.size() > a.size() + 1 and girdiler[-1] is String \
				and girdiler[-1] == load("res://tyd.gd").YOK:
			girdiler.pop_back()
		return k[0].callv(girdiler)

	func tyd_esit(b) -> bool:
		if not b is TydKayit or b.tur["ad"] != tur["ad"]:
			return false
		var T = load("res://tyd.gd")
		for alan in tur["alanlar"]:
			if not T.esit(d[alan], b.d[alan]):
				return false
		return true

	func tyd_yazi() -> String:
		var T = load("res://tyd.gd")
		var p := PackedStringArray()
		for alan in tur["alanlar"]:
			p.append(alan + ": " + T.ic_yazi(d[alan]))
		return tur["ad"] + "(" + ", ".join(p) + ")"


# ------------------------------------------------------------------ oyun yardımcıları
const RENKLER = {
	"kırmızı": Color("#E53935"), "turuncu": Color("#FB8C00"), "sarı": Color("#FDD835"),
	"yeşil": Color("#43A047"), "turkuaz": Color("#00ACC1"), "mavi": Color("#1E88E5"),
	"lacivert": Color("#283593"), "mor": Color("#8E24AA"), "pembe": Color("#D81B60"),
	"kahverengi": Color("#6D4C41"), "gri": Color("#757575"), "siyah": Color("#000000"),
	"beyaz": Color("#FFFFFF"), "şeffaf": Color(0, 0, 0, 0),
}

const TUSLAR = {
	"sol": KEY_LEFT, "sağ": KEY_RIGHT, "yukarı": KEY_UP, "aşağı": KEY_DOWN,
	"boşluk": KEY_SPACE, "enter": KEY_ENTER, "esc": KEY_ESCAPE,
}


static func renk(ad) -> Color:
	if ad is String and RENKLER.has(ad):
		return RENKLER[ad]
	if ad is String and ad.begins_with("#") and Color.html_is_valid(ad):
		return Color(ad)
	hata("\"%s\" bir renk değil; renk adı ya da \"#RRGGBB\" yazın." % yazi(ad))
	return Color.WHITE


static func tus_kodu(ad: String) -> int:
	if TUSLAR.has(ad):
		return TUSLAR[ad]
	if ad.length() == 1:
		return buyuk(ad).unicode_at(0)
	hata("\"%s\" diye bir tuş yok." % ad)
	return 0


static func tus_adi(olay: InputEventKey) -> String:
	for ad in TUSLAR:
		if TUSLAR[ad] == olay.keycode:
			return ad
	var k := olay.key_label if olay.key_label != 0 else olay.keycode
	if k > 0 and k < 0x110000:
		return kucuk(String.chr(k))
	return ""


static func ayar(n: Dictionary, ad: String, varsayilan):
	return n[ad] if n.has(ad) else varsayilan


# ------------------------------------------------------------------ fizik
static var karakterler: Array = []
static var yercekimi := 980.0
static var _temaslar := {}


static func yercekimi_ayarla(k: Node, g: float) -> void:
	yercekimi = g
	PhysicsServer2D.area_set_param(k.get_world_2d().space, PhysicsServer2D.AREA_PARAM_GRAVITY, g)


static func fizik_adimi(delta: float) -> void:
	# Karakterler: yerçekimi + kayarak hareket; yeni temaslar çarpışma olarak bildirilir.
	var yeni := {}
	for g in karakterler.duplicate():
		if not is_instance_valid(g):
			karakterler.erase(g)
			continue
		var c: CharacterBody2D = g
		if not c.is_on_floor():
			c.velocity.y += yercekimi * delta
		c.move_and_slide()
		for i in c.get_slide_collision_count():
			var diger = c.get_slide_collision(i).get_collider()
			if diger == null:
				continue
			var anahtar := "%d:%d" % [c.get_instance_id(), diger.get_instance_id()]
			yeni[anahtar] = true
			if not _temaslar.has(anahtar):
				carpisma_bildir(c, diger)
	_temaslar = yeni


static func carpisma_bildir(a, b) -> void:
	# komut çarpışınca(a, b): a çarpan nesne, b çarpılan nesne (duvarsa yok).
	if durdu or kok == null or not kok.has_method("tyd_carpisma"):
		return
	var na = a.get_meta("tyd_nesne") if a is Node and a.has_meta("tyd_nesne") else null
	var nb = b.get_meta("tyd_nesne") if b is Node and b.has_meta("tyd_nesne") else null
	if na != null:
		kok.call("tyd_carpisma", na, nb)


# ------------------------------------------------------------------ dosyalar ve ses
static func dosya_yolu(x) -> String:
	# TürKod'da çalışırken programın klasörüne, EXE'de EXE'nin yanına göre (dizin boşsa).
	var yol := yazi(x)
	if not yol.is_absolute_path():
		var kok_dizin := dizin if dizin != "" else OS.get_executable_path().get_base_dir()
		yol = kok_dizin.path_join(yol)
	return yol


static var _dokular := {}


static func doku(x) -> Texture2D:
	# Resim dosyası → doku (aynı dosya bir kez yüklenir).
	var yol := dosya_yolu(x)
	if _dokular.has(yol):
		return _dokular[yol]
	var img: Image = null
	if FileAccess.file_exists(yol):
		img = Image.load_from_file(yol)
	if img == null:
		hata("\"%s\" resmini açamadım." % yazi(x))
		return null
	var d := ImageTexture.create_from_image(img)
	_dokular[yol] = d
	return d


static var _ses_onbellek := {}


static func ses_akisi(ad: String) -> AudioStream:
	if "." in ad:
		var yol := dosya_yolu(ad)
		if not FileAccess.file_exists(yol):
			hata("\"%s\" ses dosyasını bulamadım." % ad)
			return null
		match yol.get_extension().to_lower():
			"wav":
				return AudioStreamWAV.load_from_file(yol)
			"ogg":
				return AudioStreamOggVorbis.load_from_file(yol)
			"mp3":
				var m := AudioStreamMP3.new()
				m.data = FileAccess.get_file_as_bytes(yol)
				return m
		hata("Ses dosyası .wav, .ogg ya da .mp3 olmalı.")
		return null
	if not _ses_onbellek.has(ad):
		var s := _sentez(ad)
		if s == null:
			return null
		_ses_onbellek[ad] = s
	return _ses_onbellek[ad]


const _HZ = 22050


static func _ton(o: PackedFloat32Array, f0: float, f1: float, sure: float, dalga: String,
		guc: float) -> void:
	# f0'dan f1'e kayan bir ton; zarf: başta hızlı açılır, sona doğru söner.
	var n := int(sure * _HZ)
	var faz := 0.0
	for i in n:
		var t := float(i) / n
		var f := lerpf(f0, f1, t)
		faz += f / _HZ
		var v: float
		match dalga:
			"kare":
				v = 1.0 if fmod(faz, 1.0) < 0.5 else -1.0
			"gürültü":
				v = randf_range(-1.0, 1.0)
			_:
				v = sin(faz * TAU)
		var zarf := minf(1.0, t * 40.0) * pow(1.0 - t, 1.5)
		o.append(v * zarf * guc)


static func _sentez(ad: String) -> AudioStreamWAV:
	var o := PackedFloat32Array()
	match ad:
		"zıplama":
			_ton(o, 280, 820, 0.18, "kare", 0.35)
		"para":
			_ton(o, 988, 988, 0.07, "kare", 0.3)
			_ton(o, 1319, 1319, 0.24, "kare", 0.3)
		"patlama":
			_ton(o, 0, 0, 0.5, "gürültü", 0.8)
			for i in range(1, o.size()):            # yumuşat: daha boğuk bir patlama
				o[i] = o[i - 1] * 0.82 + o[i] * 0.18
			for i in o.size():
				o[i] *= 3.0
		"tık":
			_ton(o, 1800, 1500, 0.035, "sinüs", 0.6)
		"başarı":
			for f in [523.0, 659.0, 784.0]:
				_ton(o, f, f, 0.09, "kare", 0.25)
			_ton(o, 1047, 1047, 0.3, "kare", 0.25)
		"hata":
			_ton(o, 180, 120, 0.35, "kare", 0.3)
		_:
			hata("\"%s\" diye hazır bir ses yok; zıplama, para, patlama, tık, başarı ya da hata olabilir. Kendi dosyan için adını uzantısıyla yaz (ör. \"ses.wav\")." % ad)
			return null
	var b := PackedByteArray()
	b.resize(o.size() * 2)
	for i in o.size():
		b.encode_s16(i * 2, int(clampf(o[i], -1.0, 1.0) * 32000.0))
	var s := AudioStreamWAV.new()
	s.format = AudioStreamWAV.FORMAT_16_BITS
	s.mix_rate = _HZ
	s.stereo = false
	s.data = b
	return s
