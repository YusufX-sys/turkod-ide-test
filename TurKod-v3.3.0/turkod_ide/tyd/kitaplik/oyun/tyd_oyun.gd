# TYD oyun alanı (Godot 4): `kullan oyun` ile gelen API ve oyun nesneleri.
#
# Türkçe adlar burada tablolarla eşlenir (GDScript adları ASCII'dir). Bir nesnenin
# özellikleri tyd_uye / tyd_ata, yöntemleri tyd_cagir ile kullanılır; T (tyd.gd) bunları
# çağırır. Denetçinin bildiği adlar: turkod_ide/tyd/alanlar.py (ALANLAR["oyun"], TURLER["nesne"]).
#
# Fizik: `fizik: "dinamik" | "sabit" | "karakter"` verilen nesne bir Godot fizik gövdesinin
# (RigidBody2D / StaticBody2D / CharacterBody2D) içine konur; görünüm (Nesne) gövdenin
# çocuğudur, konum ve hız gövdeden okunur. Karakterler her fizik adımında T.fizik_adimi ile
# yerçekimi alıp kayarak hareket eder.
extends RefCounted

const T = preload("res://tyd.gd")


# ------------------------------------------------------------------ matematik
# kullan matematik: oyunda uzaklık, açı, karekök ... Açılar DERECE cinsindendir (nesne.açı
# gibi). Python (kitaplik/standart.py), Dart (yorumlayici.dart TydMatematik) ve JavaScript
# (tyd_calisma.js) karşılıklarıyla aynıdır: tam değerler tam sayı olur; açı hesapları 12
# basamağa yuvarlanır (sin(30) = 0.5, cos(90) = 0).
class Matematik:
	extends RefCounted

	func tyd_tur_adi() -> String:
		return "matematik kitaplığı"

	func tyd_yazi() -> String:
		return "matematik kitaplığı"

	func tyd_uye(ad: String):
		if ad == "pi":
			return PI
		T.hata("matematik kitaplığında \"%s\" diye bir şey yok." % ad)
		return null

	func tyd_ata(ad: String, _v) -> void:
		T.hata("Bu değere \"%s\" verilemez." % ad)

	static func _sade(x: float):
		if is_nan(x) or is_inf(x):
			T.hata("Sonuç çok büyük; hesaplanamıyor.")
			return null
		return int(x) if x == floor(x) and absf(x) < 9007199254740992.0 else x

	static func _yuv12(x: float) -> float:
		var k: float = floor(absf(x) * 1e12 + 0.5) / 1e12
		return -k if x < 0 else k

	static func _radyan(a: float) -> float:
		return a * PI / 180.0

	func tyd_cagir(ad: String, a: Array, _n: Dictionary):
		var x := []
		for e in a:
			x.append(T._sayi(e, ad))
		if T.durdu or T.bekleyen != null:
			return null
		match ad:
			"karekök":
				if x[0] < 0:
					T.hata("Eksi bir sayının karekökü alınamaz.")
					return null
				return _sade(sqrt(x[0]))
			"üs":
				if T.tam_mi(a[0]) and T.tam_mi(a[1]) and a[1] >= 0:
					return T.tam_us(int(a[0]), int(a[1]))
				if x[0] == 0 and x[1] < 0:
					T.hata("Sıfıra bölünemez.")
					return null
				if x[0] < 0 and x[1] != floor(x[1]):
					T.hata("Eksi bir sayının kesirli üssü alınamaz.")
					return null
				return _sade(pow(x[0], x[1]))
			"sin":
				return _sade(_yuv12(sin(_radyan(x[0]))))
			"cos":
				return _sade(_yuv12(cos(_radyan(x[0]))))
			"tan":
				var r := _radyan(x[0])
				if _yuv12(cos(r)) == 0.0:
					T.hata("%s derecenin tanjantı yok (tanımsız)." % T.yazi(a[0]))
					return null
				return _sade(_yuv12(tan(r)))
			"aşağı_yuvarla":
				var t = T.tamla(a[0])          # 7.999999999999999 sekizdir
				if t is float and T.son_bolum[0] == t:
					return T.son_bolum[1]
				return t if t is int else _sade(floor(t))
			"yukarı_yuvarla":
				var t = T.tamla(a[0])
				if t is float and T.son_bolum[0] == t:
					return T.son_bolum[1] + 1
				return t if t is int else _sade(ceil(t))
			"rastgele_ondalık":
				return randf()
			"uzaklık":
				var dx: float = x[2] - x[0]
				var dy: float = x[3] - x[1]
				return _sade(sqrt(dx * dx + dy * dy))
			"açı":
				if x[2] == x[0] and x[3] == x[1]:
					T.hata("İki nokta aynı yerde; aradaki açı bulunamaz.")
					return null
				return _sade(_yuv12(atan2(x[3] - x[1], x[2] - x[0]) * 180.0 / PI))
		T.hata("matematik kitaplığında \"%s\" diye bir şey yok." % ad)
		return null


# ------------------------------------------------------------------ hızlı yol (gd_hizli.py)
# main.gd, girdileri kesin sayı / oyun nesnesi olan çağrıları bunlarla yapar; sonuçları ve iletileri
# tyd_cagir'daki karşılıklarıyla aynıdır (testler ikisini karşılaştırır).
static func _sonlu(x: float) -> float:
	if is_nan(x) or is_inf(x):
		T.hata("Sonuç çok büyük; hesaplanamıyor.")
		return 0.0
	return x


static func m_karek_uf6_k(x: float) -> float:
	if x < 0:
		T.hata("Eksi bir sayının karekökü alınamaz.")
		return 0.0
	return _sonlu(sqrt(x))


static func m_sin(x: float) -> float:
	return _sonlu(Matematik._yuv12(sin(Matematik._radyan(x))))


static func m_cos(x: float) -> float:
	return _sonlu(Matematik._yuv12(cos(Matematik._radyan(x))))


static func m_uzakl_u131_k(x1: float, y1: float, x2: float, y2: float) -> float:
	var dx := x2 - x1
	var dy := y2 - y1
	return _sonlu(sqrt(dx * dx + dy * dy))


# a.çarpıştı_mı(b). Birbirinden uzak iki daire / kare hiç kutu kurulmadan elenir.
static func carpisti(a, b) -> bool:
	if is_instance_valid(a) and is_instance_valid(b) and b is Nesne:
		var r: Vector2 = a.yari + b.yari
		var p: Vector2 = a.tasiyan.position
		var fark: Vector2 = p - b.tasiyan.position
		# Pay: 32 bitlik konumların yuvarlaması (uzaktaki nesnelerde büyür) yanlış eleme yapmasın.
		if absf(fark.x) * 0.9999 > r.x * 1.001 + absf(p.x) * 1e-5 + 1.0 \
				or absf(fark.y) * 0.9999 > r.y * 1.001 + absf(p.y) * 1e-5 + 1.0:
			return false
		return a._carpisti(b)
	return T.mantik_olsun(T.uye_cagir(a, "çarpıştı_mı", [b], {}))


# ------------------------------------------------------------------ oyun
class Oyun:
	extends RefCounted
	var kok: Node2D
	var muzik_calar: AudioStreamPlayer = null
	var kamera: Camera2D = null
	var dunya := Vector2.ZERO               # oyun.dünya(g, y): kamera sınırları ve duvarlar
	var arayuz: CanvasLayer = null          # ekrana_sabit nesneler (kamera onları taşımaz)
	var sahne_adi := ""
	var baslik := ""
	var karo_tanimlari := {"#": {"renk": "kahverengi", "fizik": "sabit"}}
	var karo_nesneleri := {}

	func _init(k: Node2D) -> void:
		kok = k
		if T.dokunma == null or not is_instance_valid(T.dokunma):
			T.dokunma = Dokunma.new()
			kok.add_child(T.dokunma)
		T.dokunma.oyunlar.append(self)
		T.yercekimi_ayarla(kok, 980.0)
		if T.onizleme != null:
			return                       # önizlemede pencere yok: başlık, simge ve öne gelme de yok
		# Pencere simgesi: Windows .ico'yu project.godot'tan alır; diğerlerine PNG verilir.
		if OS.get_name() != "Windows" and FileAccess.file_exists("res://simge.dat"):
			var img := Image.new()
			if img.load_png_from_buffer(FileAccess.get_file_as_bytes("res://simge.dat")) == OK:
				DisplayServer.set_icon(img)
		# Başlık doğrudan pencereye yazılır: Godot'un Window.title'ı geliştirme sürümünde
		# sona " (DEBUG)" ekler; Godot açılışta başlığı yeniden yazdığından ilk karelerde de yazılır.
		baslik = str(ProjectSettings.get_setting("application/config/name"))
		_basligi_yaz()
		kok.get_tree().process_frame.connect(_ilk_kareler)
		kok.get_tree().create_timer(0.5).timeout.connect(_basligi_yaz)

	var _kare := 0
	var gorundu := false

	func _ilk_kareler() -> void:
		# Pencere küçültülmüş açılır (project.godot); simgesi ve başlığı yerine oturunca
		# (ikinci karede) açılıp ortaya gelir: Godot'un açılış görüntüsü hiç görünmez.
		_kare += 1
		_basligi_yaz()
		if _kare == 2 and not gorundu:
			gorundu = true
			var w := kok.get_window()
			w.mode = Window.MODE_WINDOWED   # Godot pencereyi zaten ortalamıştır
			w.grab_focus()
		if _kare >= 10:
			kok.get_tree().process_frame.disconnect(_ilk_kareler)

	func _onizleme_ekrani(n: Dictionary) -> void:
		var b: Vector2i = T.onizleme.boyut_al()
		T.onizleme.boyut_ver(Vector2i(int(T.ayar(n, "genişlik", b.x)), int(T.ayar(n, "yükseklik", b.y))))
		if n.has("arka"):
			RenderingServer.set_default_clear_color(T.renk(n["arka"]))
		if n.has("simge") and T.resim_oku(T.dosya_yolu(n["simge"])) == null:
			T.hata("\"%s\" simgesini açamadım; simge bir .png resmi olmalı." % T.yazi(n["simge"]))

	func _basligi_yaz() -> void:
		if baslik != "":
			DisplayServer.window_set_title(baslik)

	func tyd_yazi() -> String:
		return "oyun"

	func tyd_uye(ad: String):
		match ad:
			"fare_x": return Nesne.sade2(dunya_yeri(T.dokunma.fare_yeri()).x)
			"fare_y": return Nesne.sade2(dunya_yeri(T.dokunma.fare_yeri()).y)
		T.hata("\"%s\" bir komut; parantezle çağrılır: oyun.%s(...)." % [ad, ad])
		return null

	# Ekrandaki yer → nesnelerin x, y'si (kamera görünen yeri kaydırıp büyütebilir).
	func dunya_yeri(p: Vector2) -> Vector2:
		return kok.get_viewport().get_canvas_transform().affine_inverse() * p

	# Ekranın bu yerinde görünen en üstteki nesne ya da null.
	func nesne_bul(p: Vector2):
		if arayuz != null and is_instance_valid(arayuz):
			var o = _en_ustteki(arayuz, p)
			if o != null:
				return o
		return _en_ustteki(kok, dunya_yeri(p))

	func _en_ustteki(ust: Node, p: Vector2):
		var cocuklar := ust.get_children()
		cocuklar.reverse()                   # sonra eklenen üstte çizilir
		for c in cocuklar:
			var o = c if c is Nesne else (c.get_meta("tyd_nesne") if c.has_meta("tyd_nesne") else null)
			if o != null and o.basilabilir() and o.icinde(p):
				return o
		return null

	func tyd_cagir(ad: String, a: Array, n: Dictionary):
		match ad:
			"ekran":
				if T.onizleme != null:
					_onizleme_ekrani(n)
					return null
				var p := kok.get_window()
				if a.size() > 0:
					baslik = T.yazi(a[0])
					_basligi_yaz()
				var simdiki := p.content_scale_size if p.content_scale_mode != Window.CONTENT_SCALE_MODE_DISABLED else p.size
				var g := int(T.ayar(n, "genişlik", simdiki.x))
				var y := int(T.ayar(n, "yükseklik", simdiki.y))
				if p.content_scale_mode != Window.CONTENT_SCALE_MODE_DISABLED:
					p.content_scale_size = Vector2i(g, y)      # web sayfası: görüntü pencereye sığdırılır
				else:
					p.size = Vector2i(g, y)
				if gorundu:
					p.move_to_center()
				if n.has("arka"):
					RenderingServer.set_default_clear_color(T.renk(n["arka"]))
				if n.has("simge"):
					var img := T.resim_oku(T.dosya_yolu(n["simge"]))
					if img == null:
						T.hata("\"%s\" simgesini açamadım; simge bir .png resmi olmalı." % T.yazi(n["simge"]))
					else:
						DisplayServer.set_icon(img)
				return null
			"kare":
				var o := Nesne.new("kare")
				o.boyut = Vector2(float(T.ayar(n, "genişlik", 50)), float(T.ayar(n, "yükseklik", 50)))
				o.renk_adi = T.ayar(n, "renk", "beyaz")
				return _ekle(o, a, n)
			"daire":
				var o := Nesne.new("daire")
				o.yaricap = float(T.ayar(n, "yarıçap", 25))
				o.renk_adi = T.ayar(n, "renk", "beyaz")
				return _ekle(o, a, n)
			"resim":
				var o := Nesne.new("resim")
				var doku := T.doku(a[0])
				if doku == null:
					return null
				var s := Sprite2D.new()
				s.texture = doku
				s.scale = Vector2.ONE * float(T.ayar(n, "ölçek", 1))
				o.sprite = s
				o.add_child(s)
				return _ekle(o, a.slice(1), n)
			"yazı":
				var o := Nesne.new("yazı")
				var l := Label.new()
				l.text = T.yazi(a[0])
				l.add_theme_font_size_override("font_size", int(T.ayar(n, "boyut", 24)))
				o.label = l
				o.add_child(l)
				o.renk_adi = T.ayar(n, "renk", "beyaz")
				return _ekle(o, a.slice(1), n)
			"tuş":
				return T.dokunma.tus_basili(T.yazi(a[0])) \
					or Input.is_key_pressed(T.tus_kodu(T.yazi(a[0]))) \
					or Input.is_key_label_pressed(T.tus_kodu(T.yazi(a[0])))
			"basılı":
				return not T.dokunma.sira.is_empty()
			"ekran_tuşu":
				var tus := T.yazi(a[0])
				if T.tus_kodu(tus) == 0:
					return null
				var o := Nesne.new("ekran_tuşu")
				o.tus = tus
				o.yaricap = maxf(8.0, float(T.ayar(n, "boyut", 72)) / 2.0)
				o.renk_adi = T.ayar(n, "renk", "beyaz")
				var ustu := T.yazi(T.ayar(n, "yazı", "" if Nesne.OKLAR.has(tus) else T.buyuk(tus)))
				if ustu != "":
					var l := Label.new()
					l.text = ustu
					l.add_theme_font_size_override("font_size", int(o.yaricap * (0.9 if ustu.length() < 3 else 0.45)))
					l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
					l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
					l.position = -Vector2.ONE * o.yaricap
					l.size = Vector2.ONE * o.yaricap * 2
					o.label = l
					o.add_child(l)
				T.dokunma.tuslar.append(o)
				return _ekle(o, a.slice(1), {"ekrana_sabit": true})
			"genişlik":
				return kok.get_viewport_rect().size.x
			"yükseklik":
				return kok.get_viewport_rect().size.y
			"bitir":
				T.bitir()
				return null
			"yerçekimi":
				if not T.sayi_mi(a[0]):
					T.hata("yerçekimi bir sayı bekliyor (ör. 980; 0 yerçekimsiz).")
					return null
				T.yercekimi_ayarla(kok, float(a[0]))
				return null
			"duvarlar":
				_duvarlar()
				return null
			"ses":
				var akis := T.ses_akisi(T.yazi(a[0]))
				if akis != null:
					var c := AudioStreamPlayer.new()
					c.stream = akis
					c.volume_db = linear_to_db(clampf(float(T.ayar(n, "düzey", 1.0)), 0.0, 1.0))
					kok.add_child(c)
					c.finished.connect(c.queue_free)
					c.play()
				return null
			"müzik":
				var akis := T.ses_akisi(T.yazi(a[0]))
				if akis == null:
					return null
				if muzik_calar == null:
					muzik_calar = AudioStreamPlayer.new()
					kok.add_child(muzik_calar)
				if akis is AudioStreamWAV:
					akis.loop_mode = AudioStreamWAV.LOOP_FORWARD
					akis.loop_end = akis.data.size() / 2
				elif "loop" in akis:
					akis.loop = true
				muzik_calar.stream = akis
				muzik_calar.volume_db = linear_to_db(clampf(float(T.ayar(n, "düzey", 0.6)), 0.0, 1.0))
				muzik_calar.play()
				return null
			"müzik_durdur":
				if muzik_calar != null:
					muzik_calar.stop()
				return null
			"kamera":
				if a.size() == 0 or a[0] == null:
					if kamera != null and is_instance_valid(kamera):
						kamera.queue_free()
					kamera = null
					return null
				if not a[0] is Nesne or not is_instance_valid(a[0]):
					T.hata("kamera bir oyun nesnesini izler: oyun.kamera(oyuncu).")
					return null
				if kamera == null or not is_instance_valid(kamera):
					kamera = Camera2D.new()
					kamera.position_smoothing_enabled = true
					kamera.position_smoothing_speed = 6.0
				if kamera.get_parent() != null:
					kamera.get_parent().remove_child(kamera)
				a[0].dugum().add_child(kamera)
				var z := maxf(0.1, float(T.ayar(n, "yakınlık", 1.0)))
				kamera.zoom = Vector2(z, z)
				_sinirlar()
				kamera.make_current()
				kamera.reset_smoothing()
				return null
			"dünya":
				if not (T.sayi_mi(a[0]) and T.sayi_mi(a[1])):
					T.hata("dünya genişlik ve yükseklik bekliyor (ör. oyun.dünya(3000, 600)).")
					return null
				dunya = Vector2(float(a[0]), float(a[1]))
				_sinirlar()
				return null
			"sahne":
				var sahne := T.yazi(a[0])
				if not kok.has_method("tyd_sahne"):
					T.hata("\"%s\" sahnesi için önce bir komut yaz: komut %s():" % [sahne, sahne])
					return null
				if T.ayar(n, "geçiş", "kararma") == "yok":
					_sahne_kur.call_deferred(sahne)
					return null
				_kararma(sahne)
				return null
			"sahne_adı":
				return sahne_adi
			"karo":
				var k := T.yazi(a[0])
				if k.length() != 1 or k == " " or k == ".":
					T.hata("Karo tek bir harf ya da işarettir (boşluk ve nokta boş yer demektir).")
					return null
				var t := {"fizik": T.ayar(n, "fizik", "sabit")}
				if n.has("resim"):
					t["resim"] = n["resim"]
				else:
					t["renk"] = T.ayar(n, "renk", "beyaz")
				karo_tanimlari[k] = t
				return null
			"harita":
				_harita(a[0], float(T.ayar(n, "boyut", 40)))
				return null
			"karolar":
				var sonuc := []
				for o in karo_nesneleri.get(T.yazi(a[0]), []):
					if is_instance_valid(o) and not o.is_queued_for_deletion():
						sonuc.append(o)
				return sonuc
		T.hata("oyun türünde \"%s\" diye bir şey yok." % ad)
		return null

	func _sinirlar() -> void:
		# Kamera dünyanın dışını göstermesin.
		if kamera == null or not is_instance_valid(kamera) or dunya == Vector2.ZERO:
			return
		kamera.limit_left = 0
		kamera.limit_top = 0
		kamera.limit_right = int(dunya.x)
		kamera.limit_bottom = int(dunya.y)

	func _kararma(ad: String) -> void:
		var katman := CanvasLayer.new()
		katman.layer = 100
		var perde := ColorRect.new()
		perde.color = Color(0, 0, 0, 0)
		perde.set_anchors_preset(Control.PRESET_FULL_RECT)
		perde.mouse_filter = Control.MOUSE_FILTER_IGNORE
		katman.add_child(perde)
		kok.add_child(katman)
		var tw := kok.create_tween()
		tw.tween_property(perde, "color:a", 1.0, 0.25)
		tw.tween_callback(_sahne_kur.bind(ad))
		tw.tween_property(perde, "color:a", 0.0, 0.25)
		tw.tween_callback(katman.queue_free)

	func _sahne_kur(ad: String) -> void:
		if T.durdu:
			return
		# Nesneler, duvarlar, kamera ve ekrana sabit olanlar silinir; müzik sürer.
		for c in kok.get_children():
			if c is Nesne or c is PhysicsBody2D or c == arayuz:
				c.queue_free()
		arayuz = null
		if kamera != null and is_instance_valid(kamera):
			kamera.queue_free()
		kamera = null
		dunya = Vector2.ZERO
		karo_nesneleri = {}
		T.karakterler.clear()
		T._temaslar = {}
		sahne_adi = ad
		if not kok.call("tyd_sahne", ad):
			T.hata("\"%s\" diye bir sahne komutu yok; şöyle yaz: komut %s():" % [ad, ad])

	func _harita(satirlar, boyut: float) -> void:
		if not satirlar is Array:
			T.hata("harita yazılardan oluşan bir liste bekliyor: liste(\"....\", \"####\").")
			return
		var en := 0
		for y in satirlar.size():
			var satir := T.yazi(satirlar[y])
			en = maxi(en, satir.length())
			for x in satir.length():
				var k := satir[x]
				if k == " " or k == ".":
					continue
				if not karo_tanimlari.has(k):
					T.hata("\"%s\" karosu tanımlı değil; önce oyun.karo(\"%s\", renk: ...) yaz." % [k, k])
					return
				var t: Dictionary = karo_tanimlari[k]
				var o: Nesne
				if t.has("resim"):
					var doku := T.doku(t["resim"])
					if doku == null:
						return
					o = Nesne.new("resim")
					var s := Sprite2D.new()
					s.texture = doku
					s.scale = Vector2(boyut, boyut) / doku.get_size()
					o.sprite = s
					o.add_child(s)
				else:
					o = Nesne.new("kare")
					o.boyut = Vector2(boyut, boyut)
					o.renk_adi = t["renk"]
				var fizik = t["fizik"]
				var ayar := {} if fizik == "yok" else {"fizik": fizik}
				_ekle(o, [(x + 0.5) * boyut, (y + 0.5) * boyut], ayar)
				if not karo_nesneleri.has(k):
					karo_nesneleri[k] = []
				karo_nesneleri[k].append(o)
		if dunya == Vector2.ZERO:
			dunya = Vector2(en * boyut, satirlar.size() * boyut)
			_sinirlar()

	func _duvarlar() -> void:
		# Ekranın (ya da dünyanın) dört kenarına görünmez sabit duvarlar (kalınlık 100, dışarıda).
		var b := dunya if dunya != Vector2.ZERO else kok.get_viewport_rect().size
		var k := 100.0
		for r in [Rect2(-k, -k, b.x + 2 * k, k), Rect2(-k, b.y, b.x + 2 * k, k),
				Rect2(-k, 0, k, b.y), Rect2(b.x, 0, k, b.y)]:
			var g := StaticBody2D.new()
			var s := CollisionShape2D.new()
			var sekil := RectangleShape2D.new()
			sekil.size = r.size
			s.shape = sekil
			g.add_child(s)
			g.position = r.get_center()
			kok.add_child(g)

	func _ekle(o: Nesne, konum: Array, n: Dictionary) -> Nesne:
		var yer := Vector2(float(konum[0]), float(konum[1]))
		o.renk_uygula()
		var fizik = T.ayar(n, "fizik", "")
		if T.kosul(T.ayar(n, "ekrana_sabit", false)):
			if fizik != "":
				T.hata("Ekrana sabit bir nesne fizik alamaz.")
			if arayuz == null or not is_instance_valid(arayuz):
				arayuz = CanvasLayer.new()
				kok.add_child(arayuz)
			o.position = yer
			arayuz.add_child(o)
			return o
		if fizik == "":
			o.position = yer
			kok.add_child(o)
			return o
		if o.tur == "yazı":
			T.hata("Yazı nesnesi fizik alamaz; kare, daire ya da resim kullanın.")
			return o
		var govde: PhysicsBody2D
		match fizik:
			"dinamik":
				var r := RigidBody2D.new()
				r.mass = maxf(0.01, float(T.ayar(n, "kütle", 1.0)))
				r.contact_monitor = true
				r.max_contacts_reported = 8
				r.body_entered.connect(func(diger): T.carpisma_bildir(r, diger))
				govde = r
			"sabit":
				govde = StaticBody2D.new()
			"karakter":
				govde = CharacterBody2D.new()
				T.karakterler.append(govde)
			_:
				T.hata("\"%s\" diye bir fizik yok; dinamik, sabit ya da karakter olabilir." % T.yazi(fizik))
				return o
		if fizik != "karakter":
			var m := PhysicsMaterial.new()
			m.bounce = clampf(float(T.ayar(n, "sekme", 0.0)), 0.0, 1.0)
			m.friction = clampf(float(T.ayar(n, "sürtünme", 1.0)), 0.0, 1.0)
			govde.physics_material_override = m
		var s := CollisionShape2D.new()
		s.shape = o.sekil()
		govde.add_child(s)
		govde.add_child(o)
		govde.position = yer
		govde.set_meta("tyd_nesne", o)
		o.govde = govde
		o.tasiyan = govde
		kok.add_child(govde)
		return o


# ------------------------------------------------------------------ fare ve dokunma
# Farenin sol düğmesi ile dokunan parmak aynı şeydir: "ekrana basmak". Yeni basılan her parmak
# ekrana_basılınca (ve altında nesne varsa nesneye_basılınca) komutunu çağırır; oyun.fare_x /
# fare_y en son basan parmağı izler, o kalkınca hâlâ basılı olana döner. Ekran tuşlarına basan
# parmak bunlara karışmaz: bir elle yürürken öbür elle ateş edilebilir.
class Dokunma:
	extends Node
	const FARE := -1
	const YOK_YER := Vector2(-1e9, -1e9)
	var oyunlar := []
	var tuslar := []                     # oyun.ekran_tuşu ile konan tuşlar
	var parmaklar := {}                  # basan parmak → {"yer": ekrandaki yeri, "tuş": tuşu ya da ""}
	var sira := []                       # tuşlara değil oyuna basan parmaklar; en son basan sonda
	var yer := YOK_YER

	func fare_yeri() -> Vector2:
		# Fare daha hiç kımıldamadıysa ekranın ortası sayılır.
		return yer if yer != YOK_YER else oyunlar[0].kok.get_viewport_rect().size / 2.0

	func tus_basili(ad: String) -> bool:
		for no in parmaklar:
			if parmaklar[no]["tuş"] == ad and ad != "":
				return true
		return false

	func _notification(ne: int) -> void:
		if (ne == NOTIFICATION_WM_WINDOW_FOCUS_OUT or ne == NOTIFICATION_APPLICATION_FOCUS_OUT) \
				and T.onizleme == null:
			birak_hepsi()

	func _input(olay: InputEvent) -> void:
		if T.durdu:
			return
		if olay is InputEventScreenTouch:
			if olay.pressed:
				bas(olay.index, olay.position)
			else:
				birak(olay.index)
		elif olay is InputEventScreenDrag:
			tasi(olay.index, olay.position)
		elif olay is InputEventMouse and olay.device != -1:   # -1: Godot'un dokunmadan türettiği fare
			if olay is InputEventMouseButton and olay.button_index == MOUSE_BUTTON_LEFT:
				if olay.pressed:
					bas(FARE, olay.position)
				else:
					birak(FARE)
			else:
				if sira.is_empty():
					yer = olay.position
				tasi(FARE, olay.position)

	func bas(no: int, p: Vector2) -> void:
		if parmaklar.has(no):
			birak(no)
		var tus := _tus_bul(p)
		parmaklar[no] = {"yer": p, "tuş": ""}
		if tus != "":
			_tusa_gec(no, tus)
			return
		sira.append(no)
		yer = p
		var o = null
		for i in range(oyunlar.size() - 1, -1, -1):
			if o == null:
				o = oyunlar[i].nesne_bul(p)
		var kok: Node = oyunlar[-1].kok
		if kok.has_method("tyd_ekrana_basildi"):
			var d: Vector2 = oyunlar[-1].dunya_yeri(p)
			kok.call("tyd_ekrana_basildi", Nesne.sade2(d.x), Nesne.sade2(d.y))
		if o != null and is_instance_valid(o) and o.basilabilir() and kok.has_method("tyd_nesneye_basildi"):
			kok.call("tyd_nesneye_basildi", o)

	func tasi(no: int, p: Vector2) -> void:
		if not parmaklar.has(no):
			return
		parmaklar[no]["yer"] = p
		if no in sira:
			if sira[-1] == no:
				yer = p
			return
		var tus := _tus_bul(p)               # parmak kaldırılmadan sol'dan sağ'a kayabilir
		if tus != parmaklar[no]["tuş"]:
			_tusa_gec(no, tus)

	func birak(no: int) -> void:
		if not parmaklar.has(no):
			return
		parmaklar.erase(no)
		sira.erase(no)
		if not sira.is_empty():
			yer = parmaklar[sira[-1]]["yer"]
		_tuslari_ciz()

	func birak_hepsi() -> void:
		parmaklar.clear()
		sira.clear()
		_tuslari_ciz()

	func _tus_bul(p: Vector2) -> String:
		tuslar = tuslar.filter(func(t): return is_instance_valid(t))
		for i in range(tuslar.size() - 1, -1, -1):
			var t = tuslar[i]
			if t.is_visible_in_tree() and not t.is_queued_for_deletion() and t.icinde(p):
				return t.tus
		return ""

	func _tusa_gec(no: int, tus: String) -> void:
		var yeni := tus != "" and not tus_basili(tus)
		parmaklar[no]["tuş"] = tus
		_tuslari_ciz()
		if yeni and oyunlar[-1].kok.has_method("tyd_tusa_basildi"):
			oyunlar[-1].kok.call("tyd_tusa_basildi", tus)

	func _tuslari_ciz() -> void:
		for t in tuslar:
			if is_instance_valid(t):
				t.queue_redraw()


# ------------------------------------------------------------------ nesne
class Nesne:
	extends Node2D
	var tur := ""
	var boyut := Vector2(50, 50):
		set(v):
			boyut = v
			_yari_bul()
	var yaricap := 25.0:
		set(v):
			yaricap = v
			_yari_bul()
	var yari := Vector2.INF              # merkezden kenara en çok (hızlı çarpışma elemesi); INF: bilinmiyor
	var renk_adi = "beyaz"
	var renk_degeri := Color.WHITE
	var renk_gecerli := true
	var label: Label = null
	var sprite: Sprite2D = null
	var govde: PhysicsBody2D = null      # fizik verildiyse nesnenin taşıyıcısı
	var tasiyan: Node2D = self           # dugum() ile aynı (hızlı yol çağrısız okur)
	var animasyonlar := {}               # ad → {"kareler": [doku], "hız": kare/saniye}
	var oynayan := ""
	var anim_zaman := 0.0
	var anim_sira := 0
	var tus := ""                        # ekran_tuşu: hangi tuşun yerine geçer
	const OKLAR := {"sol": PI, "sağ": 0.0, "yukarı": -PI / 2, "aşağı": PI / 2}

	func _init(t: String) -> void:
		tur = t
		_yari_bul()

	func _yari_bul() -> void:
		yari = Vector2(yaricap, yaricap).abs() if tur == "daire" else (boyut / 2).abs() if tur == "kare" else Vector2.INF

	func _ready() -> void:
		set_process(oynayan != "")       # animasyonu olmayan nesne her karede uyandırılmaz

	func dugum() -> Node2D:
		return govde if govde != null else self

	func tyd_yazi() -> String:
		return "%s(%s, %s)" % [tur, T.yazi(_sade(dugum().position.x)), T.yazi(_sade(dugum().position.y))]

	func _process(delta: float) -> void:
		if oynayan == "" or T.durdu:
			return
		var a: Dictionary = animasyonlar[oynayan]
		anim_zaman += delta
		var adim: float = 1.0 / float(a["hız"])
		while anim_zaman >= adim:
			anim_zaman -= adim
			anim_sira = (anim_sira + 1) % a["kareler"].size()
			sprite.texture = a["kareler"][anim_sira]

	func _ters() -> bool:
		return sprite.flip_h if sprite != null else scale.x < 0

	func _ters_ver(v: bool) -> void:
		if sprite != null:
			sprite.flip_h = v
		else:
			scale.x = -absf(scale.x) if v else absf(scale.x)

	func renk_uygula() -> void:
		renk_degeri = T.renk(renk_adi)
		if label != null:
			label.add_theme_color_override("font_color", renk_degeri)
		queue_redraw()

	func _draw() -> void:
		if tur == "kare":
			draw_rect(Rect2(-boyut / 2, boyut), renk_degeri)
		elif tur == "daire":
			draw_circle(Vector2.ZERO, yaricap, renk_degeri)
		elif tur == "ekran_tuşu":
			var basik: bool = T.dokunma.tus_basili(tus)
			draw_circle(Vector2.ZERO, yaricap, Color(renk_degeri, 0.55 if basik else 0.25))
			draw_arc(Vector2.ZERO, yaricap - 1.0, 0, TAU, 48, Color(renk_degeri, 0.8), 2.0, true)
			if label == null and OKLAR.has(tus):
				var uc := PackedVector2Array()
				for n in [Vector2(0.5, 0), Vector2(-0.3, -0.45), Vector2(-0.3, 0.45)]:
					uc.append(n.rotated(OKLAR[tus]) * yaricap)
				draw_colored_polygon(uc, renk_degeri)

	# Basılabilir mi: görünüyor ve silinmemiş. (Ekran tuşu nesne değil tuş sayılır.)
	func basilabilir() -> bool:
		return tur != "ekran_tuşu" and is_visible_in_tree() and not is_queued_for_deletion() \
			and not dugum().is_queued_for_deletion()

	# Bu nokta nesnenin üstünde mi (dönmüş ve ters çevrilmiş hâliyle)?
	func icinde(nokta: Vector2) -> bool:
		var p := get_global_transform().affine_inverse() * nokta
		match tur:
			"daire", "ekran_tuşu":
				return p.length() <= yaricap
			"yazı":
				return Rect2(Vector2.ZERO, label.get_combined_minimum_size()).has_point(p)
			"resim":
				var b := sprite.texture.get_size() * sprite.scale
				return Rect2(-b / 2, b).has_point(p)
		return Rect2(-boyut / 2, boyut).has_point(p)

	func sekil() -> Shape2D:
		match tur:
			"daire":
				var c := CircleShape2D.new()
				c.radius = yaricap
				return c
			"resim":
				var r := RectangleShape2D.new()
				r.size = sprite.texture.get_size() * sprite.scale
				return r
		var k := RectangleShape2D.new()
		k.size = boyut
		return k

	func kutu() -> Rect2:
		var p := dugum().position
		match tur:
			"kare":
				return Rect2(p - boyut / 2, boyut)
			"daire", "ekran_tuşu":
				return Rect2(p - Vector2.ONE * yaricap, Vector2.ONE * yaricap * 2)
			"yazı":
				return Rect2(p, label.get_combined_minimum_size())
			"resim":
				var b := sprite.texture.get_size() * sprite.scale
				return Rect2(p - b / 2, b)
		return Rect2(p, Vector2.ZERO)

	func _carpisti(b) -> bool:
		if b.is_queued_for_deletion():
			return false
		if tur == "daire" and b.tur == "daire":
			return dugum().position.distance_to(b.dugum().position) < yaricap + b.yaricap
		return kutu().intersects(b.kutu())

	func _sayi(v, ad: String) -> float:
		if not T.sayi_mi(v):
			T.hata("\"%s\" bir sayı olmalı; burada %s var." % [ad, T.tur_adi(v)])
			return 0.0
		return float(v)

	static func sade2(x: float):
		# Godot'un konum/hız değerleri 32 bitliktir (163.333328247 gibi): 0.01'e yuvarlanır.
		x = snappedf(x, 0.01)
		return int(x) if x == floor(x) and absf(x) < 9007199254740992.0 else x

	func _sade(x: float):
		return sade2(x)

	func _hiz() -> Vector2:
		if govde is RigidBody2D:
			return govde.linear_velocity
		if govde is CharacterBody2D:
			return govde.velocity
		return Vector2.ZERO

	func _hiz_ver(v: Vector2) -> void:
		if govde is RigidBody2D:
			govde.linear_velocity = v
		elif govde is CharacterBody2D:
			govde.velocity = v
		else:
			T.hata("Hız yalnızca dinamik ya da karakter nesnelerde olur (fizik: \"dinamik\").")

	func _konum_ver(p: Vector2) -> void:
		if govde is RigidBody2D:
			# Fizik gövdesi ışınlanır: konum fizik motoruna doğrudan yazılır.
			PhysicsServer2D.body_set_state(govde.get_rid(), PhysicsServer2D.BODY_STATE_TRANSFORM,
				Transform2D(govde.rotation, p))
			govde.position = p
		else:
			dugum().position = p

	func tyd_uye(ad: String):
		match ad:
			"x": return _sade(dugum().position.x)
			"y": return _sade(dugum().position.y)
			"açı": return _sade(dugum().rotation_degrees)
			"görünür": return visible
			"renk": return renk_adi
			"metin": return label.text if label != null else ""
			"hız_x": return _sade(_hiz().x)
			"hız_y": return _sade(_hiz().y)
			"ters": return _ters()
		T.hata("nesne türünde \"%s\" diye bir özellik yok." % ad)
		return null

	func tyd_ata(ad: String, v) -> void:
		match ad:
			"x": _konum_ver(Vector2(_sayi(v, ad), dugum().position.y))
			"y": _konum_ver(Vector2(dugum().position.x, _sayi(v, ad)))
			"açı": dugum().rotation_degrees = _sayi(v, ad)
			"görünür": visible = T.kosul(v)
			"renk":
				# Aynı renk yeniden çizilmez; yanlış renk her verilişte yeniden hata verir.
				if not (renk_gecerli and v is String and renk_adi is String and v == renk_adi):
					renk_adi = v
					renk_uygula()
					renk_gecerli = T.bekleyen == null
			"metin":
				if label == null:
					T.hata("Yalnızca yazı nesnesinin metni olur.")
				else:
					label.text = T.yazi(v)
			"hız_x": _hiz_ver(Vector2(_sayi(v, ad), _hiz().y))
			"hız_y": _hiz_ver(Vector2(_hiz().x, _sayi(v, ad)))
			"ters": _ters_ver(T.kosul(v))
			_:
				T.hata("nesne türünde \"%s\" diye bir özellik yok." % ad)

	func tyd_cagir(ad: String, a: Array, _n: Dictionary):
		match ad:
			"git":
				_konum_ver(Vector2(_sayi(a[0], "x"), _sayi(a[1], "y")))
				if govde is RigidBody2D:
					govde.linear_velocity = Vector2.ZERO
				return null
			"hareket_et":
				_konum_ver(dugum().position + Vector2(_sayi(a[0], "dx"), _sayi(a[1], "dy")))
				return null
			"it":
				if not govde is RigidBody2D:
					T.hata("it yalnızca dinamik nesnelerde olur (fizik: \"dinamik\").")
					return null
				govde.apply_central_impulse(Vector2(_sayi(a[0], "x"), _sayi(a[1], "y")))
				return null
			"yerde_mi":
				if not govde is CharacterBody2D:
					T.hata("yerde_mi yalnızca karakter nesnelerde olur (fizik: \"karakter\").")
					return false
				return govde.is_on_floor()
			"çarpıştı_mı":
				if T.silinmis(a[0]):
					return false          # silinen nesneye çarpılmaz
				if not a[0] is Nesne:
					T.hata("çarpıştı_mı bir oyun nesnesi bekliyor.")
					return false
				if not is_instance_valid(a[0]) or a[0].is_queued_for_deletion():
					return false
				return _carpisti(a[0])
			"ekranda_mı":
				var ekran := get_viewport_rect()
				if not get_parent() is CanvasLayer:
					# Kamera varsa görünen alan kayar: ekranın dünyadaki yeri.
					ekran = get_viewport().get_canvas_transform().affine_inverse() * ekran
				return ekran.intersects(kutu())
			"animasyon_ekle":
				if sprite == null:
					T.hata("Animasyon yalnızca resim nesnelerinde olur: oyun.resim(...).")
					return null
				if not a[1] is Array or a[1].is_empty():
					T.hata("animasyon_ekle resim dosyalarının listesini bekliyor: liste(\"y1.png\", \"y2.png\").")
					return null
				var kareler := []
				for r in a[1]:
					var d := T.doku(r)
					if d == null:
						return null
					kareler.append(d)
				animasyonlar[T.yazi(a[0])] = {"kareler": kareler,
					"hız": maxf(0.5, float(T.ayar(_n, "hız", 8)))}
				return null
			"oynat":
				var anim := T.yazi(a[0])
				if not animasyonlar.has(anim):
					T.hata("\"%s\" diye bir animasyon yok; önce animasyon_ekle(\"%s\", ...) yaz." % [anim, anim])
					return null
				if oynayan != anim:
					oynayan = anim
					set_process(true)
					anim_sira = 0
					anim_zaman = 0.0
					sprite.texture = animasyonlar[anim]["kareler"][0]
				return null
			"durdur":
				oynayan = ""
				set_process(false)
				return null
			"sil":
				if govde != null:
					T.karakterler.erase(govde)
				dugum().queue_free()
				return null
		T.hata("nesne türünde \"%s\" diye bir şey yok." % ad)
		return null
