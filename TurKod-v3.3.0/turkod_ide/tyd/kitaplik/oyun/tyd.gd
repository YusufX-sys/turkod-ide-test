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

# Kitaplıktan gelen deyimde satır dosyasını da taşır: dosya sırası * 1000000 + satır (satir_yeri.py).
static var satir := 0
static var dosyalar := []
static var durdu := false
static var kok: Node = null
static var dizin := ""
static var dene_derinligi := 0
static var bekleyen = null
const YOK = "\u0001tyd_yok"


# Hızlı yolda (gd_hizli.py) çalışan satır ve "durdu ya da bekleyen hata var" bilgisi main.gd'nin kendi
# değişkenlerindedir (_st, _dur): başka betiğin static değişkenine yazmak yaklaşık 10 kat yavaştır.
static func satir_al() -> int:
	var s = kok.get("_st") if is_instance_valid(kok) else null
	return satir if s == null else s


static func _dur_yaz(v: bool) -> void:
	if is_instance_valid(kok):
		kok.set("_dur", v)


static func hata(mesaj: String) -> void:
	if durdu:
		return
	if dene_derinligi > 0:
		if bekleyen == null:
			bekleyen = mesaj
			_dur_yaz(true)
		return
	durdu = true
	_dur_yaz(true)
	var satir := satir_al()
	@warning_ignore("integer_division")
	var no := satir / 1000000
	var dosya: String = dosyalar[no - 1] if no > 0 and no <= dosyalar.size() else ""
	if onizleme != null:
		if dosya != "":
			onizleme.oyun_bitti(0, "%s %d. satırında: %s" % [dosya, satir % 1000000, mesaj])
		else:
			onizleme.oyun_bitti(satir, mesaj)
		return
	printerr("Hata (%s%d. satır): %s" % [dosya + ", " if dosya != "" else "", satir % 1000000, mesaj])
	if kok != null and kok.is_inside_tree():
		_kapat(1)


# Oyun TürKod'un önizleme panelinde çalışıyorsa oradaki sahne (tyd_onizleme.gd); yoksa null.
static var onizleme = null


static func bitir() -> void:
	durdu = true
	_dur_yaz(true)
	if onizleme != null:
		onizleme.oyun_bitti(0, "")
	elif kok != null:
		_kapat(0)


static func _kapat(kod: int) -> void:
	if OS.has_feature("web"):
		# Sayfa (tyd_oyun_web.py) oyunun bittiğini buradan öğrenir. Ses önce susturulur: motor çalan
		# müzikle kapanırken tarayıcıda hata verip donuyordu.
		for c in kok.get_children():
			if c is AudioStreamPlayer:
				c.stop()
		Engine.get_singleton("JavaScriptBridge").eval("window.tydBitti && tydBitti(%d)" % kod)
	kok.get_tree().quit(kod)


# Önizlemede yeni oyun aynı motorda başlar: öncekinden kalan değerler silinir.
static func sifirla() -> void:
	satir = 0
	dosyalar = []
	durdu = false
	kok = null
	dene_derinligi = 0
	bekleyen = null
	derinlik = 0
	karakterler = []
	_temaslar = {}
	dokunma = null
	kopru_turleri = []
	_dokular = {}
	_ses_onbellek = {}


# Kendini çağıran komutların derinliği (Godot 2048. çağrıda sessizce yanlış sonuç verirdi).
static var derinlik := 0


static func cok_derin() -> bool:
	if derinlik >= 1900:
		hata("Komutlar birbirini iç içe çok fazla çağırdı. Duracağı bir yer yoksa ekle; varsa aynı işi döngüyle yap.")
		return true
	derinlik += 1
	return false


# main.gd kendini çağıran komutların derinliğini _der'de sayar; sınıra gelince bunu çağırır.
static func derin_hata() -> void:
	derinlik = 1900
	cok_derin()
	derinlik = 0


# Hatadan sonra dönen "yok" yerine beklenen türde bir değer (sonuç zaten kullanılmaz).
static func sayi_olsun(x):
	return x if x is float or x is int else 0


static func mantik_olsun(x) -> bool:
	return x if x is bool else false


static func yazi_olsun(x) -> String:
	return x if x is String else ""


# Değişkenin şu anki değeri (yanındaki çağrı onu değiştirmeden önce okunur).
static func deger(x):
	return x


# olmazsa: yakalanan hatanın iletisi; bekleyen hata temizlenir.
static func hata_al() -> String:
	var m: String = bekleyen
	bekleyen = null
	_dur_yaz(durdu)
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


# Silinmiş nesne "x is Object" ile sorulursa Godot hata verir: önce türüne bakılır.
static func silinmis(x) -> bool:
	return typeof(x) == TYPE_OBJECT and not is_instance_valid(x)


static func _canli(x) -> bool:
	return typeof(x) == TYPE_OBJECT and is_instance_valid(x)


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
	if x is Callable:
		return "komut"
	if _canli(x) and x.has_method("tyd_tur_adi"):
		return x.tyd_tur_adi()
	return "nesne"


static func kucuk(s: String) -> String:
	return s.replace("I", "ı").replace("İ", "i").to_lower()


static func buyuk(s: String) -> String:
	return s.replace("i", "İ").replace("ı", "I").to_upper()


# %.12g'de atılan kısım yarımsa ya da yarıma çok yakınsa Godot yanlış yöne yuvarlayabiliyor: tam
# yarım yukarı, azıcık altı aşağı gider (öteki hedeflerdeki gibi).
static func _yarim_yukari(x: float, basamak: int) -> float:
	var kat := pow(10.0, basamak)
	var k := absf(x) * kat
	var t := floorf(k)
	if k - t != 0.5:
		return x
	# k tam mı, yoksa çarpma mı yuvarladı? (iki sayının çarpımının artığı)
	var c := 134217729.0 * absf(x)
	var xu := c - (c - absf(x))
	var xa := absf(x) - xu
	c = 134217729.0 * kat
	var ku := c - (c - kat)
	var ka := kat - ku
	if ((xu * ku - k) + xu * ka + xa * ku) + xa * ka >= 0.0:
		t += 1.0
	return t / kat if x > 0.0 else -t / kat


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
		if ust == -4:                      # 0.0000999999999999989
			return "-0.0001" if x < 0.0 else "0.0001"
		return "%se%s%02d" % [m, "-" if ust < 0 else "+", absi(ust)]
	var s := String.num(_yarim_yukari(x, maxi(0, 11 - ust)), maxi(0, 11 - ust))
	if s.contains("."):                    # 110.00000000000001 → "110.0" → "110"
		s = s.rstrip("0").rstrip(".")
	if absf(s.to_float()) >= 1e12:          # 999999999999.96 yuvarlanınca bir basamak büyür
		return "-1e+12" if x < 0.0 else "1e+12"
	return s


# Ondalık sayının tam sayı gibi yazıldığı sınır (2 üzeri 53: bundan sonrası kesin değildir).
const TAM_SINIR := 9007199254740992.0


# ------------------------------------------------------------------ sayılar
# Beş hedefte (Python calisma.py, Dart, JavaScript, burası) aynı kurallar geçerlidir:
# * Tam sayılar tam kalır; 2 üzeri 53'ten küçük tam değerli ondalık sayı da (2.0) tam sayıdır.
#   Godot'ta tam sayı 64 bittir: sığmayan sonuç yanlış sayı yerine satırıyla hata verir.
# * Ondalık sayılarda 12. basamaktan sonraki artık fark sayılmaz: 0.1 + 0.2 = 0.3. Çıkarmada
#   geriye yalnızca artık kalıyorsa sonuç 0'dır (0.3 - 0.1 - 0.2).
const ARTIK := 5e-13               # |a - b| <= ARTIK * |a + b| (ve 0.001'den küçük): aynı sayı
const SIGMADI := "Bu hesabın sonucu oyunda tutulamayacak kadar büyük; oyunda tam sayılar en çok 9223372036854775807 olabilir."


static func yakin(a, b) -> bool:
	var f = a - b
	return f < 0.001 and f > -0.001 and absf(f) <= ARTIK * absf(a + b)


static func tam_mi(x) -> bool:
	return x is int or (absf(x) < TAM_SINIR and x == floor(x))


# 64 bite sığmayan sonuç işaretini değiştirir; ondalık karşılığıyla karşılaştırılıp yakalanır.
static func _sigdi_mi(tam: int, ondalik: float) -> bool:
	if absf(ondalik) < 9.2e18 or (absf(ondalik) < 9.3e18 and (tam > 0) == (ondalik > 0.0)):
		return true
	hata(SIGMADI)
	return false


# Sıra, adet ve aşağı/yukarı yuvarlama için: 7.999999999999999 → 8, 2.0 → 2.
static func tamla(x):
	if x is float and absf(x) < TAM_SINIR:
		var t := floorf(x + 0.5)
		if t == x or yakin(x, t):
			return int(t)
	return x


# Tam bölünmeyen çok büyük son bölüm [sonuç, aşağı yuvarlanmışı]: aşağı_yuvarla(a / b) bundan bulur.
static var son_bolum := [null, 0]


static func _tam_bol(a: int, b: int):
	if b == -1:
		return -a
	var kalan_: int = a % b
	@warning_ignore("integer_division")
	var q: int = a / b
	if kalan_ == 0:
		return q
	var r := float(q) + float(kalan_) / float(b)
	if absf(r) >= TAM_SINIR:
		son_bolum = [r, q - 1 if (kalan_ < 0) != (b < 0) else q]
	return sade(r)


# Tam sayının tam üssü; sığmıyorsa hata.
static func tam_us(x: int, u: int):
	var r := pow(float(x), float(u))
	if absf(r) < 1125899906842624.0:           # 2 üzeri 50: ondalık hesabın payı yarımdan az
		return int(roundf(r))
	if not absf(r) < 9.3e18:
		hata(SIGMADI)
		return 0
	var t := 1
	for _i in u:
		t *= x
	return t if _sigdi_mi(t, r) else 0


# Tam değerli ondalık sayı (2.0) tam sayı olur: sıra ve adet olarak kullanılabilsin.
static func sade(x):
	return int(x) if x is float and x == floor(x) and absf(x) < TAM_SINIR else x


# Yazılar Türk alfabesiyle sıralanır (a b c ç d ... ı i ...): Python, Dart ve JS ile aynı.
const ALFABE := "aâbcçdefgğhıiîjklmnoöpqrsştuüûvwxyz"
static var _harf_siralari := {}


# Her harf, sırasını veren başka bir harfe çevrilir: Godot'un kendi (hızlı) < karşılaştırması yeter.
static func _sira_anahtari(s: String) -> String:
	var sonuc := ""
	for h in kucuk(s):
		var y = _harf_siralari.get(h)
		if y == null:
			var i := ALFABE.find(h)
			var k := h.unicode_at(0)
			y = String.chr(1000 + i) if i >= 0 else (h if k < 128 else String.chr(mini(0x20000 + k, 0x10ffff)))
			_harf_siralari[h] = y
		sonuc += y
	return sonuc


static func yazi_karsilastir(a: String, b: String) -> int:
	var x := _sira_anahtari(a)
	var y := _sira_anahtari(b)
	if x != y:
		return -1 if x < y else 1
	return -1 if a < b else (1 if a > b else 0)


# Sıralanmış yerler: [2, 0, 1] → önce 3., sonra 1., sonra 2. öğe (eşitler yerini korur).
static func _sirala(anahtarlar: Array) -> Array:
	var yazilar := true
	var tamlar := true
	var ondaliklar := true
	for x in anahtarlar:
		yazilar = yazilar and x is String
		tamlar = tamlar and x is int
		ondaliklar = ondaliklar and x is float
	var ciftler := []
	for i in anahtarlar.size():
		var x = anahtarlar[i]
		ciftler.append([_sira_anahtari(x), x, i] if yazilar else [x, i])
	if yazilar or tamlar or ondaliklar:
		ciftler.sort()                  # Godot dizileri öğe öğe kendisi karşılaştırır (hızlı)
	else:
		ciftler.sort_custom(func(p, q):
			var c := sira_karsilastir(p[0], q[0])
			return c < 0 or (c == 0 and p[1] < q[1]))
	return ciftler.map(func(c): return c[-1])


# Tarihler (tyd_hazir.gd) zaman sırasına göre karşılaştırılır.
static func _sirali_mi(a, b) -> bool:
	return _canli(a) and _canli(b) and a.has_method("tyd_sira") and b.has_method("tyd_sira")


# sırala() için sıra (bütün hedeflerde aynı): sayılar sayı, yazılar alfabe, yanlış doğru'dan
# önce, listeler öğe öğe, tarihler zaman sırasıyla; türleri ayrı olanlar yazılışlarıyla.
static func sira_karsilastir(a, b) -> int:
	if (sayi_mi(a) and sayi_mi(b)) or (a is bool and b is bool):
		return int(a > b) - int(a < b)
	if a is String and b is String:
		return yazi_karsilastir(a, b)
	if a is Array and b is Array:
		for i in mini(a.size(), b.size()):
			var c := sira_karsilastir(a[i], b[i])
			if c != 0:
				return c
		return a.size() - b.size()
	if _sirali_mi(a, b):
		return int(a.tyd_sira() > b.tyd_sira()) - int(a.tyd_sira() < b.tyd_sira())
	return yazi_karsilastir(yazi(a), yazi(b))


static func yazi(x) -> String:
	if x is String:                       # en sık görülen iki tür önce
		return x
	if x is int:
		return str(x)
	if x is bool:
		return "doğru" if x else "yanlış"
	if silinmis(x):
		return "silinmiş nesne"
	if x == null:
		return "yok"
	if x is Callable:
		return "komut"
	if x is float:
		if is_nan(x) or is_inf(x):
			return "tanımsız"
		if x == floor(x) and absf(x) < TAM_SINIR:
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
	if _canli(x) and x.has_method("tyd_yazi"):
		return x.tyd_yazi()
	return _nesne_yazisi(x) if x is Object else str(x)


# Köprüden gelen Godot nesnesi: <Node2D#2583...> yerine Node2D(name: "Top"); kendi betiği varsa değerleriyle.
static var _yazilan := []
static func _nesne_yazisi(x: Object) -> String:
	var ham := str(x)
	if not (ham.begins_with("<") or ham.contains(":<")) or not ham.ends_with(">"):
		return ham          # _to_string yazılmış: kendi yazısı
	if x in _yazilan:
		return "..."
	_yazilan.append(x)
	var p := PackedStringArray()
	if x is Node and x.name != &"":
		p.append("name: " + ic_yazi(str(x.name)))
	for d in x.get_property_list():
		if d.usage & PROPERTY_USAGE_SCRIPT_VARIABLE and not str(d.name).begins_with("_"):
			p.append(str(d.name) + ": " + ic_yazi(x.get(d.name)))
	_yazilan.pop_back()
	return _motor_adi(x) + "(" + ", ".join(p) + ")"


# Godot nesnesinin adı: betiğindeki, köprüdeki (Türkçe) ya da Godot'taki adı.
static func _motor_adi(x: Object) -> String:
	var betik = x.get_script()
	var ad: String = betik.get_global_name() if betik is Script else ""
	if ad != "":
		return ad
	for t in kopru_turleri:
		if x.is_class(t[0]):
			return t[1]
	return x.get_class()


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
	if onizleme != null:
		onizleme.yazdir(" ".join(p))
	else:
		print(" ".join(p))


static func esit(a, b) -> bool:
	if sayi_mi(a) and sayi_mi(b):
		return a == b or ((a is float or b is float) and yakin(a, b))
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
	if _canli(a) and _canli(b) and a.has_method("tyd_esit"):
		return a.tyd_esit(b)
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
	return maxi(0, int(tamla(n)))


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
	hata("Buradaki değer yok (boş); içinde gezilemez. Liste ya da yazı olmalı." if x == null else "Bir %s içinde gezilemez; liste ya da yazı olmalı." % tur_adi(x))
	return []


static func islem(op: String, a, b):
	match op:
		"=":
			return esit(a, b)
		"<>":
			return not esit(a, b)
		"<", ">", "<=", ">=":
			if a is String and b is String:
				a = yazi_karsilastir(a, b)
				b = 0
			elif _sirali_mi(a, b):
				a = a.tyd_sira()
				b = b.tyd_sira()
			elif not (sayi_mi(a) and sayi_mi(b)):
				hata("%s ile %s karşılaştırılamaz." % [tur_adi(a), tur_adi(b)])
				return false
			elif (a is float or b is float) and a != b and yakin(a, b):
				return op == "<=" or op == ">="       # 0.1 + 0.2 <= 0.3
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
				if a is float or b is float:
					var r: float = a + b
					if not ((absf(r) >= TAM_SINIR or absf(a) >= TAM_SINIR or absf(b) >= TAM_SINIR) and tam_mi(a) and tam_mi(b)):
						return 0 if absf(r) < 0.001 and absf(r) <= ARTIK * absf(a - b) else r
				var t := int(a) + int(b)
				return t if _sigdi_mi(t, float(a) + float(b)) else 0
			hata("%s ile %s arasında toplama yapamam." % [tur_adi(a), tur_adi(b)])
			return 0
	if not (sayi_mi(a) and sayi_mi(b)):
		var adlar := {"-": "çıkarma", "*": "çarpma", "/": "bölme", "%": "kalan"}
		hata("%s ile %s arasında %s yapamam." % [tur_adi(a), tur_adi(b), adlar.get(op, op)])
		return 0
	match op:
		"-":
			if a is float or b is float:
				var r: float = a - b
				if not ((absf(r) >= TAM_SINIR or absf(a) >= TAM_SINIR or absf(b) >= TAM_SINIR) and tam_mi(a) and tam_mi(b)):
					return 0 if absf(r) < 0.001 and absf(r) <= ARTIK * absf(a + b) else r
			var t := int(a) - int(b)
			return t if _sigdi_mi(t, float(a) - float(b)) else 0
		"*":
			if a is float or b is float:
				var r: float = a * b
				if not (absf(r) >= TAM_SINIR and tam_mi(a) and tam_mi(b)):
					return r
			var t := int(a) * int(b)
			return t if _sigdi_mi(t, float(a) * float(b)) else 0
		"/":
			if b == 0:
				hata("Sıfıra bölünemez.")
				return 0
			if tam_mi(a) and tam_mi(b) and (absf(a) >= TAM_SINIR or absf(b) >= TAM_SINIR):
				return _tam_bol(int(a), int(b))
			var r := float(a) / float(b)
			return sade(r)
		"%":
			if b == 0:
				hata("Sıfıra bölünemez.")
				return 0
			if tam_mi(a) and tam_mi(b):
				return posmod(int(a), int(b))
			var k := fposmod(a, b)
			var pay := minf(1e-12 * absf(a), 0.001)   # 0.3 % 0.1 = 0 (0.09999999999999998 değil)
			return 0 if absf(k) < pay or absf(b - k) < pay else k
	hata("Bilinmeyen işlem: " + op)
	return null


# main.gd işlemleri bunlarla yapar: iki sayı doğrudan hesaplanır, gerisi (yazı, liste, yanlış tür,
# 64 bite sığmayabilen sayı, sıfıra bölme) islem()'e kalır. Karşılaştırmalar kosul() gibi durmuş
# oyunda yanlış verir; koşulda ayrıca kosul() gerekmez.
const _KISA_TOPLAM := 1 << 61
const _KISA_CARPIM := 1 << 30
const _BOLME := 1 << 53


static func topla(a, b):
	if a is float:
		if b is float or (b is int and b < _BOLME and b > -_BOLME):
			var r: float = a + b
			if r >= 0.001:
				if r < TAM_SINIR:
					return r
			elif r <= -0.001 and r > -TAM_SINIR:
				return r
	elif a is int:
		if b is int:
			if a < _KISA_TOPLAM and a > -_KISA_TOPLAM and b < _KISA_TOPLAM and b > -_KISA_TOPLAM:
				return a + b
		elif b is float and a < _BOLME and a > -_BOLME:
			var r: float = a + b
			if (r >= 0.001 or r <= -0.001) and r < TAM_SINIR and r > -TAM_SINIR:
				return r
	return islem("+", a, b)


static func cikar(a, b):
	if a is float:
		if b is float or (b is int and b < _BOLME and b > -_BOLME):
			var r: float = a - b
			if r >= 0.001:
				if r < TAM_SINIR:
					return r
			elif r <= -0.001 and r > -TAM_SINIR:
				return r
	elif a is int:
		if b is int:
			if a < _KISA_TOPLAM and a > -_KISA_TOPLAM and b < _KISA_TOPLAM and b > -_KISA_TOPLAM:
				return a - b
		elif b is float and a < _BOLME and a > -_BOLME:
			var r: float = a - b
			if (r >= 0.001 or r <= -0.001) and r < TAM_SINIR and r > -TAM_SINIR:
				return r
	return islem("-", a, b)


static func carp(a, b):
	if a is float:
		if b is float or b is int:
			var r: float = a * b
			if r < TAM_SINIR and r > -TAM_SINIR:
				return r
	elif a is int:
		if b is int:
			if a < _KISA_CARPIM and a > -_KISA_CARPIM and b < _KISA_CARPIM and b > -_KISA_CARPIM:
				return a * b
		elif b is float:
			var r: float = a * b
			if r < TAM_SINIR and r > -TAM_SINIR:
				return r
	return islem("*", a, b)


static func bol(a, b):
	if (a is float or a is int) and (b is float or b is int) and b != 0:
		var r := float(a) / float(b)
		if (a is float or (a < _BOLME and a > -_BOLME)) and (b is float or (b < _BOLME and b > -_BOLME)):
			return int(r) if r == floor(r) and r < TAM_SINIR and r > -TAM_SINIR else r
	return islem("/", a, b)


static func kalan(a, b):
	if a is int and b is int and b != 0:
		return posmod(a, b)
	return islem("%", a, b)


static func az(a, b) -> bool:
	if durdu or bekleyen != null:
		return false
	if a is int and b is int:
		return a < b
	if (a is float or a is int) and (b is float or b is int):
		var f: float = a - b
		return f <= -0.001 or (f < 0.0 and -f > ARTIK * absf(a + b))
	return islem("<", a, b)


static func cok(a, b) -> bool:
	if durdu or bekleyen != null:
		return false
	if a is int and b is int:
		return a > b
	if (a is float or a is int) and (b is float or b is int):
		var f: float = a - b
		return f >= 0.001 or (f > 0.0 and f > ARTIK * absf(a + b))
	return islem(">", a, b)


static func en_cok(a, b) -> bool:
	if durdu or bekleyen != null:
		return false
	if a is int and b is int:
		return a <= b
	if (a is float or a is int) and (b is float or b is int):
		var f: float = a - b
		return f <= 0.0 or f < 0.001 and f <= ARTIK * absf(a + b)
	return islem("<=", a, b)


static func en_az(a, b) -> bool:
	if durdu or bekleyen != null:
		return false
	if a is int and b is int:
		return a >= b
	if (a is float or a is int) and (b is float or b is int):
		var f: float = a - b
		return f >= 0.0 or f > -0.001 and -f <= ARTIK * absf(a + b)
	return islem(">=", a, b)


static func ayni(a, b) -> bool:
	if durdu or bekleyen != null:
		return false
	if (a is int and b is int) or (a is String and b is String):
		return a == b
	return esit(a, b)


static func baska(a, b) -> bool:
	if durdu or bekleyen != null:
		return false
	if (a is int and b is int) or (a is String and b is String):
		return a != b
	return not esit(a, b)


# ------------------------------------------------------------------ yerleşikler
static func yer(ad: String) -> Callable:
	return Callable(load("res://tyd.gd"), "yer_bagli").bind(ad)


# aralık(a, b, adım: n): b dahil; adım eksi olabilir, 0 olamaz.
static func aralik_adim(a: Array, adim) -> Array:
	var x = 1
	var y = _tam_sayi(a[0], "aralık")
	if a.size() == 2:
		x = y
		y = _tam_sayi(a[1], "aralık")
	var s = _tam_sayi(adim, "aralık")
	if s == 0:
		hata("aralık'ın adımı 0 olamaz.")
		return []
	if x is float or y is float or s is float:
		# aralık(0, 1, adım: 0.25): 0, 0.25, 0.5, 0.75, 1 (küçük yuvarlama artıkları temizlenir)
		var l := []
		var n: float = (y - x) / float(s)
		if n >= 0.0:
			for i in int(n + 1e-9) + 1:
				l.append(sade(String.num(x + i * s, 10).to_float()))
		return l
	if absi(y) > (1 << 62):
		hata(SIGMADI)
		return []
	return range(x, y + (1 if s > 0 else -1), s)


# Komut değer olarak verilince (süz, dönüştür, bul, sırala(göre:)): tek girdiyle çağrılır.
static func _f(f, x):
	return cagir(f, [x])


# parça(baş, son): 1'den sayılır, iki uç dahil; taşan uçlar kırpılır. [i, j)
static func _parca_araligi(n: int, bas, son) -> Array:
	var i: int = max(int(_tam_sayi(bas, "parça")), 1) - 1
	var j: int = max(min(int(_tam_sayi(son, "parça")), n), 0)
	return [i, max(i, j)]


static func yer_bagli(args: Array, ad: String):
	return yer_cagir(ad, args)


static func _sayi(x, ad: String) -> float:
	if not sayi_mi(x):
		hata("\"%s\" bir sayı bekliyor; burada %s var." % [ad, tur_adi(x)])
		return 0.0
	return float(x)


# Sayı girdisi olduğu gibi (tam sayı ondalığa çevrilmez): 2.0 ve 1.9999999999999998 iki olur.
static func _tam_sayi(x, ad: String):
	_sayi(x, ad)
	return tamla(x) if sayi_mi(x) else 0


# Python'un round()'u gibi (tyd_hazir.gd: tarih hesapları).
static func _yarim_cift(x: float) -> float:
	var t: float = floor(x)
	var f: float = x - t
	if f > 0.5:
		return t + 1
	if f < 0.5:
		return t
	return t if fmod(t, 2.0) == 0.0 else t + 1


# Okuldaki gibi yuvarlar: yarım yukarı gider (2.5 → 3, 2.675 → 2.68, -2.5 → -3).
static func _yuvarla(x, basamak: int):
	if (x is int and basamak >= 0) or (x is float and (is_nan(x) or is_inf(x))):
		return x
	if x is int and absf(x) >= TAM_SINIR:       # yuvarla(9007199254740993, -2)
		if basamak < -18:
			return 0
		var on := 1
		for _i in -basamak:
			on *= 10
		var kalan_: int = absi(x) % on
		var y: int = absi(x) - kalan_
		if kalan_ >= on - kalan_:
			y += on
			if y < 0:
				hata(SIGMADI)
				return 0
		return y if x > 0 else -y
	var kat := pow(10.0, basamak)
	var k: float = absf(x) * kat
	if k >= TAM_SINIR / 2.0 or (basamak >= 0 and x == floor(x)):
		return sade(x)                  # yuvarlanacak basamağı kalmamış
	# 2.675 * 100 = 267.49999999999994 aslında 267.5'tir: 15. basamaktaki artık yarıma sayılır.
	# 14 basamaktan uzunsa artığa yer yoktur: olduğu gibi yuvarlanır.
	var b := floorf(k)
	var artik_payi := 0.0 if k >= 1e14 else 0.5 * pow(10.0, floorf(log(maxf(k, 1.0)) / log(10.0)) - 14.0)
	if k - b >= 0.5 - artik_payi:
		b += 1.0
	return 0 if b == 0.0 else sade(-(b / kat) if x < 0 else b / kat)


static func _uc(args: Array, buyuk_mu: bool):
	var l: Array = args[0] if args.size() == 1 and args[0] is Array else args
	if l.is_empty():
		hata("Boş listede en büyük/en küçük yok.")
		return null
	var en = l[0]
	for x in l.slice(1):
		if not ((sayi_mi(x) and sayi_mi(en)) or (x is String and en is String) or _sirali_mi(x, en)):
			hata("%s ile %s karşılaştırılamaz." % [tur_adi(x), tur_adi(en)])
			return null
		if islem(">" if buyuk_mu else "<", x, en):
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
				var r := m.lstrip("+-").lstrip("0")
				if r.length() > 19 or (r.length() == 19 and r > "9223372036854775807"):
					hata(SIGMADI)
					return 0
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
			var p := int(_tam_sayi(a[0], ad))
			var q := int(_tam_sayi(a[1], ad))
			var n := absi(q - p) + 1
			if n < (1 << 31) and n > 0:                     # randi_range 32 bitliktir
				return mini(p, q) + int(randi() % n)         # rastgele(6, 1) de olur
			if n <= 0 or n > (1 << 61):
				hata(SIGMADI)
				return 0
			return mini(p, q) + ((randi() << 30) ^ randi()) % n
		"aralık":
			return aralik_adim(a, 1)
		"yuvarla":
			var b := int(_tam_sayi(a[1], ad)) if a.size() > 1 else 0
			_sayi(a[0], ad)
			return _yuvarla(a[0], b) if sayi_mi(a[0]) else 0
		"mutlak":
			_sayi(a[0], ad)
			return absf(a[0]) if a[0] is float else absi(a[0]) if a[0] is int else 0
		"en_büyük":
			return _uc(a, true)
		"en_küçük":
			return _uc(a, false)
		"toplam":
			if not a[0] is Array:
				hata("toplam bir liste bekliyor.")
				return 0
			var t = 0
			for x in a[0]:
				_sayi(x, ad)
				t = islem("+", t, x if sayi_mi(x) else 0)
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
# "benim.gd": kullanıcının kendi Godot betiği; oyuna eklenen kopyası (betik) ya da, TürKod'da
# denenirken, köprünün yanındaki dosyanın kendisi (asil) yüklenir.
static func godot_betigi(betik: String, asil: String = ""):
	var yol := betik if ResourceLoader.exists(betik) else asil
	var s = ResourceLoader.load(yol, "", ResourceLoader.CACHE_MODE_IGNORE) if yol != "" else null
	if not s is GDScript or not s.can_instantiate():
		hata("\"%s\" betiği açılamadı; içinde bir yazım yanlışı olabilir." % (asil if asil != "" else betik).get_file())
		return null
	var n = s.new()
	if n is Node and kok != null:
		kok.add_child(n)
	return n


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
	var turler = _yontem_turleri(nesne, yontem)
	var verilen = []
	for i in a.size():
		verilen.append(_motora(a[i], turler[i], "%s komutunun %d. girdisi" % [yontem, i + 1]) if i < turler.size() else a[i])
	if bekleyen != null:
		return null
	return _motordan(nesne.callv(yontem, verilen))


# Köprülerin tür blokları: [[Godot sınıfı, TYD'deki adı, {üye: [Godot'taki adı, çeşidi, girdi adları]}]].
# Motorun döndürdüğü nesnenin üyeleri buradan bulunur; nesne listeden ya da sözlükten de gelebilir.
static var kopru_turleri := []


static func _kopru_uyesi(nesne, ad: String):
	var bulunan = null
	var sinif := ""
	for t in kopru_turleri:
		if t[2].has(ad) and (nesne.is_class(t[0]) or not ClassDB.class_exists(t[0])):
			# Birden çok tür uyuyorsa nesneye en yakın sınıfınki.
			if bulunan == null or ClassDB.class_exists(t[0]) and ClassDB.is_parent_class(t[0], sinif):
				bulunan = t[2][ad]
				sinif = t[0]
	return bulunan


static func _motor_nesnesi(x) -> bool:
	return _canli(x) and not x.has_method("tyd_yazi")


static func _motor_cagir(nesne, ad: String, a: Array, n: Dictionary):
	var u = _kopru_uyesi(nesne, ad)
	if u == null:
		if n.is_empty() and nesne.has_method(ad):
			return godot_cagir(nesne, ad, a)         # köprüde türü yazılmamış nesnenin kendi komutu
		hata("%s nesnesi içinde \"%s\" diye bir komut yok." % [_motor_adi(nesne), ad])
		return null
	var girdiler := a.duplicate()
	for i in range(a.size(), u[2].size()):
		if not n.has(u[2][i]):
			break
		girdiler.append(n[u[2][i]])
	if girdiler.size() != a.size() + n.size():
		hata("\"%s\" komutunun girdilerini sırayla, adlarını yazmadan ver." % ad)
		return null
	return godot_cagir(nesne, u[0], girdiler)


# Yöntemin girdilerinin Godot türleri (sınıf başına bir kez bakılır).
static var _yontem_bilgisi := {}


static func _yontem_turleri(nesne, yontem: String) -> Array:
	var anahtar = "%s.%s" % [nesne.get_class(), yontem]
	if not _yontem_bilgisi.has(anahtar):
		var turler = []
		for m in nesne.get_method_list():
			if m.name == yontem:
				turler = m.args.map(func(g): return g.type)
				break
		_yontem_bilgisi[anahtar] = turler
	return _yontem_bilgisi[anahtar]


# TYD değeri → Godot'un beklediği tür: liste(5, 6) → Vector2. Uymayan değer Türkçe söylenir
# (Godot yalnızca İngilizce bir satır yazıp komutu yok sayıyordu).
static func _motora(v, tur: int, ne: String):
	var sayi = typeof(v) == TYPE_INT or typeof(v) == TYPE_FLOAT
	var adet = {TYPE_VECTOR2: 2, TYPE_VECTOR2I: 2, TYPE_VECTOR3: 3, TYPE_VECTOR3I: 3}.get(tur, 0)
	if adet > 0 and typeof(v) != tur:
		if v is Array and v.size() == adet and v.all(func(s): return typeof(s) == TYPE_INT or typeof(s) == TYPE_FLOAT):
			match tur:
				TYPE_VECTOR2: return Vector2(v[0], v[1])
				TYPE_VECTOR2I: return Vector2i(v[0], v[1])
				TYPE_VECTOR3: return Vector3(v[0], v[1], v[2])
				_: return Vector3i(v[0], v[1], v[2])
		hata("%s %s olmalı; %s verildi." % [ne, "liste(x, y)" if adet == 2 else "liste(x, y, z)", ic_yazi(v)])
	elif (tur == TYPE_PACKED_VECTOR2_ARRAY or tur == TYPE_PACKED_VECTOR3_ARRAY) and typeof(v) != tur:
		# Nokta listesi: liste(liste(1, 2), liste(3, 4)); Godot uymayanı sessizce (0, 0) yapıyordu.
		var boy = 2 if tur == TYPE_PACKED_VECTOR2_ARRAY else 3
		if v is Array and v.all(func(n): return n is Array and n.size() == boy and n.all(func(s): return typeof(s) == TYPE_INT or typeof(s) == TYPE_FLOAT)):
			if boy == 2:
				return PackedVector2Array(v.map(func(n): return Vector2(n[0], n[1])))
			return PackedVector3Array(v.map(func(n): return Vector3(n[0], n[1], n[2])))
		hata("%s liste(%s, ...) olmalı; %s verildi." % [ne, "liste(x, y)" if boy == 2 else "liste(x, y, z)", ic_yazi(v)])
	elif tur == TYPE_COLOR and typeof(v) != tur:
		# "kırmızı", "#E53935", "red" ya da liste(1, 0.5, 0): Godot uymayanı sessizce siyah yapıyordu.
		if v is String:
			if RENKLER.has(v):
				return RENKLER[v]
			var c = Color.from_string(v, Color(-1, 0, 0))
			if c.r >= 0:
				return c
		elif v is Array and (v.size() == 3 or v.size() == 4) and v.all(func(s): return (typeof(s) == TYPE_INT or typeof(s) == TYPE_FLOAT) and s >= 0 and s <= 1):
			return Color(v[0], v[1], v[2], v[3] if v.size() == 4 else 1.0)
		hata("%s renk olmalı (\"kırmızı\" ya da \"#E53935\" gibi); %s verildi." % [ne, ic_yazi(v)])
	elif (tur == TYPE_INT or tur == TYPE_FLOAT) and not sayi:
		hata("%s sayı olmalı; %s verildi." % [ne, ic_yazi(v)])
	elif tur == TYPE_STRING and typeof(v) != TYPE_STRING:
		hata("%s yazı olmalı; %s verildi." % [ne, ic_yazi(v)])
	elif tur == TYPE_BOOL and typeof(v) != TYPE_BOOL:
		hata("%s doğru ya da yanlış olmalı; %s verildi." % [ne, ic_yazi(v)])
	return v


# Godot'un verdiği konum ve benzeri değerler TYD'de listedir: konum.öğe(1) x'tir.
static func _motordan(v):
	match typeof(v):
		TYPE_VECTOR2, TYPE_VECTOR2I: return [v.x, v.y]
		TYPE_VECTOR3, TYPE_VECTOR3I: return [v.x, v.y, v.z]
		TYPE_COLOR: return "#" + v.to_html(v.a < 1).to_upper()
		TYPE_STRING_NAME, TYPE_NODE_PATH: return str(v)
		TYPE_PACKED_STRING_ARRAY, TYPE_PACKED_INT32_ARRAY, TYPE_PACKED_INT64_ARRAY, \
		TYPE_PACKED_FLOAT32_ARRAY, TYPE_PACKED_FLOAT64_ARRAY: return Array(v)
		TYPE_PACKED_VECTOR2_ARRAY, TYPE_PACKED_VECTOR3_ARRAY: return Array(v).map(_motordan)
		TYPE_OBJECT: return v if is_instance_valid(v) else null        # boş bırakılan doku: yok
	return v


static func godot_al(nesne, ad: String):
	if durdu or bekleyen != null or nesne == null or silinmis_mi(nesne):
		return null
	if not ad in nesne:
		hata("Godot'taki nesnede \"%s\" diye bir özellik yok." % ad)
		return null
	return _motordan(nesne.get(ad))


static func godot_ata(nesne, ad: String, deger) -> void:
	if durdu or bekleyen != null or nesne == null or silinmis_mi(nesne):
		return
	if not ad in nesne:
		hata("Godot'taki nesnede \"%s\" diye bir özellik yok." % ad)
		return
	var v = _motora(deger, typeof(nesne.get(ad)), "\"%s\" değeri" % ad)
	if bekleyen == null:
		nesne.set(ad, v)


# ------------------------------------------------------------------ üyeler
static func silinmis_mi(nesne) -> bool:
	if silinmis(nesne):
		hata("Bu nesne artık yok (silindi ya da sahne değişti).")
		return true
	return false


static func uye(nesne, ad: String):
	if typeof(nesne) == TYPE_OBJECT:
		if not is_instance_valid(nesne):
			silinmis_mi(nesne)
			return null
		if nesne.has_method("tyd_uye"):
			return nesne.tyd_uye(ad)
		if _motor_nesnesi(nesne):
			var u = _kopru_uyesi(nesne, ad)
			if u != null and u[1] == "komut":
				return Callable(nesne, u[0])
			return godot_al(nesne, u[0] if u != null else ad)
	if nesne is Array or nesne is String:
		_uye_yok("liste" if nesne is Array else "yazı", ad)
		return null
	hata(("sözlük türünde \"%s\" diye bir şey yok." if nesne is Dictionary else "\"%s\" diye bir şey bulamadım.") % ad)
	return null


# calisma.py'deki _LISTE ve _YAZI ile aynı adlar
const YONTEM_ADLARI := {
	"liste": ["ekle", "çıkar", "içerir", "sırala", "ters", "öğe", "süz", "dönüştür", "bul", "parça", "ilk", "son",
		"sıra", "birleştir", "ekle_başa", "boş_mu", "koy"],
	"yazı": ["büyük", "küçük", "böl", "içerir", "değiştir", "kırp", "başlıyor_mu", "bitiyor_mu", "parça", "tekrar",
		"harfler", "boş_mu"]}


static func _uye_yok(tur: String, ad: String) -> void:
	if ad in YONTEM_ADLARI[tur]:
		hata("\"%s\" bir komut; parantezle çağrılır: %s(...)." % [ad, ad])
	else:
		hata("%s türünde \"%s\" diye bir şey yok." % [tur, ad])


static func ata(nesne, ad: String, deger) -> void:
	if durdu or bekleyen != null:
		return
	if typeof(nesne) == TYPE_OBJECT:
		if not is_instance_valid(nesne):
			silinmis_mi(nesne)
			return
		if nesne.has_method("tyd_ata"):
			nesne.tyd_ata(ad, deger)
			return
		if _motor_nesnesi(nesne):
			var u = _kopru_uyesi(nesne, ad)
			godot_ata(nesne, u[0] if u != null else ad, deger)
			return
	hata("Bu değere \"%s\" verilemez." % ad)


static func uye_cagir(nesne, ad: String, a: Array, n: Dictionary):
	if durdu or bekleyen != null:
		return null
	if typeof(nesne) == TYPE_OBJECT:
		if not is_instance_valid(nesne):
			silinmis_mi(nesne)
			return null
		if nesne.has_method("tyd_cagir"):
			return nesne.tyd_cagir(ad, a, n)
		if _motor_nesnesi(nesne):
			return _motor_cagir(nesne, ad, a, n)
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
				var eski: Array = nesne.duplicate()
				var anahtar := []
				for e in eski:
					anahtar.append(_f(n["göre"], e) if n.has("göre") else e)
				if _sira_karisik(anahtar):
					return null
				var sira := _sirala(anahtar)
				for k in sira.size():
					nesne[k] = eski[sira[k]]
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
				var s = tamla(a[0])
				if not s is int or s < 1 or s > nesne.size():
					hata("Listede %s. öğe yok, listede %d öğe var." % [yazi(s), nesne.size()])
					return null
				return nesne[s - 1]
			"koy":
				var s = tamla(a[0])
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
				return yazi(a[0]).is_empty() or nesne.contains(yazi(a[0]))
			"değiştir":
				if yazi(a[0]) == "":            # Python gibi: her harfin arasına ve iki uca konur
					var ara := yazi(a[1])
					return ara + ara.join(nesne.split("")) + ara if nesne != "" else ara
				return nesne.replace(yazi(a[0]), yazi(a[1]))
			"başlıyor_mu":
				return nesne.begins_with(yazi(a[0]))
			"bitiyor_mu":
				return nesne.ends_with(yazi(a[0]))
			"parça":
				var r := _parca_araligi(nesne.length(), a[0], a[1])
				return nesne.substr(r[0], r[1] - r[0])
			"tekrar":
				return nesne.repeat(max(0, int(_tam_sayi(a[0], ad))))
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
				if yazi(a[0]) == "":
					return Array(nesne.split("")) if nesne != "" else []
				return Array(nesne.split(yazi(a[0])))
		hata("yazı türünde \"%s\" diye bir şey yok." % ad)
		return null
	hata("\"%s\" diye bir şey bulamadım." % ad)
	return null


# ------------------------------------------------------------------ sözlük
# Sözlüğün anahtarı yazı ya da sayıdır; tam değerli ondalık sayılar tam sayı olarak saklanır
# (Godot'ta 1 ile 1.0 ayrı anahtardır, TYD'de aynı sayı). 0.1 + 0.2 ile 0.3 de aynı anahtardır:
# ondalık anahtar 13 basamağa yuvarlanır.
static func _anahtar(k):
	if k is float and k == floor(k) and absf(k) < 9.2e18:
		return int(k)
	if k is float and is_finite(k) and k != floor(k):
		var m := absf(k)
		var kat := pow(10.0, mini(maxi(12 - int(floor(log(m) / log(10.0))), 3), 300))
		return sade((-1.0 if k < 0.0 else 1.0) * (floorf(m * kat + 0.5) / kat))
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
			girdiler.append(n.get(adlar[i], YOK))
		while girdiler.size() > a.size() + 1 and girdiler[-1] is String \
				and girdiler[-1] == YOK:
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
static var dokunma = null               # fare ve parmaklar (tyd_oyun.gd Dokunma)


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
	# Web sayfasında dosyalar oyun paketinin içindedir (turkod_ide/tyd_oyun_web.py).
	var yol := yazi(x)
	var paketteki := "res://veri/%s.dat" % yol.md5_text()
	if FileAccess.file_exists(paketteki):
		return paketteki
	if not yol.is_absolute_path():
		var kok_dizin := dizin if dizin != "" else OS.get_executable_path().get_base_dir()
		yol = kok_dizin.path_join(yol)
	return yol


# Resim dosyası ya da null. Paketteki dosyanın uzantısı yoktur: türü ilk baytlarından anlaşılır.
static func resim_oku(yol: String) -> Image:
	if not FileAccess.file_exists(yol):
		return null
	if not yol.begins_with("res://veri/"):
		return Image.load_from_file(yol)
	var b := FileAccess.get_file_as_bytes(yol)
	var img := Image.new()
	var bas := b.slice(0, 4).hex_encode()
	var sonuc := FAILED
	if bas == "89504e47":
		sonuc = img.load_png_from_buffer(b)
	elif bas.begins_with("ffd8"):
		sonuc = img.load_jpg_from_buffer(b)
	elif bas == "52494646":
		sonuc = img.load_webp_from_buffer(b)
	elif bas.begins_with("424d"):
		sonuc = img.load_bmp_from_buffer(b)
	else:
		sonuc = img.load_svg_from_buffer(b)
	return img if sonuc == OK else null


static var _dokular := {}


static func doku(x) -> Texture2D:
	# Resim dosyası → doku (aynı dosya bir kez yüklenir).
	var yol := dosya_yolu(x)
	if _dokular.has(yol):
		return _dokular[yol]
	var img := resim_oku(yol)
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
		match ad.get_extension().to_lower():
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
