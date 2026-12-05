# TYD çalışma kitaplığı (Godot 4, GDScript).
#
# TYD'den üretilen main.gd bunu T adıyla kullanır. Değer anlamı Python ve Dart hedefleriyle
# aynıdır: tek sayı türü (7 / 2 = 3.5), tam değerler .0 olmadan yazılır, listeler 1'den
# sayılır, Türkçe ı/İ kuralı. GDScript'te istisna olmadığı için ilk hatada oyun durur ve
# satırıyla Türkçe bir ileti yazılır.
extends RefCounted

static var satir := 0
static var durdu := false
static var kok: Node = null
static var dizin := ""
const YOK = "\u0001tyd_yok"


static func hata(mesaj: String) -> void:
	if durdu:
		return
	durdu = true
	printerr("Hata (%d. satır): %s" % [satir, mesaj])
	if kok != null and kok.is_inside_tree():
		kok.get_tree().quit(1)


# ------------------------------------------------------------------ değerler
static func sayi_mi(x) -> bool:
	return x is int or x is float


static func tur_adi(x) -> String:
	if x is bool:
		return "doğru/yanlış"
	if sayi_mi(x):
		return "sayı"
	if x is String:
		return "yazı"
	if x is Array:
		return "liste"
	if x == null:
		return "yok"
	return "nesne"


static func kucuk(s: String) -> String:
	return s.replace("I", "ı").replace("İ", "i").to_lower()


static func buyuk(s: String) -> String:
	return s.replace("i", "İ").replace("ı", "I").to_upper()


static func _g12(x: float) -> String:
	var ust := int(floor(log(absf(x)) / log(10.0))) if x != 0.0 else 0
	if ust < -4 or ust >= 12:
		return "%e" % x
	return String.num(x, maxi(0, 11 - ust))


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
	if x is Object and x.has_method("tyd_yazi"):
		return x.tyd_yazi()
	return str(x)


static func yazdir(degerler: Array) -> void:
	if durdu:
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
	if sayi_mi(a) and sayi_mi(b):
		return a == b
	if typeof(a) != typeof(b):
		return false
	return a == b


# ------------------------------------------------------------------ işlemler
static func kosul(v) -> bool:
	if durdu:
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
			var x := 1
			var y := int(_sayi(a[0], ad))
			if a.size() == 2:
				x = y
				y = int(_sayi(a[1], ad))
			return range(x, y + 1)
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
	hata("\"%s\" diye bir komut yok." % ad)
	return null


static func cagir(hedef, args: Array):
	if hedef is Callable:
		if hedef.get_method() == "yer_bagli":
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
	if durdu or nesne == null or silinmis_mi(nesne):
		return null
	if not nesne.has_method(yontem):
		hata("Godot'taki nesnede \"%s\" diye bir yöntem yok." % yontem)
		return null
	return nesne.callv(yontem, a)


static func godot_al(nesne, ad: String):
	if durdu or nesne == null or silinmis_mi(nesne):
		return null
	return nesne.get(ad)


static func godot_ata(nesne, ad: String, deger) -> void:
	if durdu or nesne == null or silinmis_mi(nesne):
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
	if durdu or silinmis_mi(nesne):
		return
	if nesne is Object and nesne.has_method("tyd_ata"):
		nesne.tyd_ata(ad, deger)
		return
	hata("Bu değere \"%s\" verilemez." % ad)


static func uye_cagir(nesne, ad: String, a: Array, n: Dictionary):
	if durdu or silinmis_mi(nesne):
		return null
	if nesne is Object and nesne.has_method("tyd_cagir"):
		return nesne.tyd_cagir(ad, a, n)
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
				nesne.sort_custom(func(x, y): return x < y if sayi_mi(x) and sayi_mi(y) else yazi(x) < yazi(y))
				return null
			"ters":
				nesne.reverse()
				return null
			"öğe":
				var s = a[0]
				if not s is int or s < 1 or s > nesne.size():
					hata("Listede %s. öğe yok, listede %d öğe var." % [yazi(s), nesne.size()])
					return null
				return nesne[s - 1]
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
			"böl":
				if a.is_empty():
					return Array(nesne.split(" ", false))
				return Array(nesne.split(yazi(a[0])))
		hata("yazı türünde \"%s\" diye bir şey yok." % ad)
		return null
	hata("\"%s\" diye bir şey bulamadım." % ad)
	return null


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
