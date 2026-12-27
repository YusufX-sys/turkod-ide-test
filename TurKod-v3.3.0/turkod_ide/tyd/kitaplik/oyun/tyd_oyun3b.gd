# TYD 3D oyun alanı (Godot 4): `kullan oyun3b` ile gelen API ve 3D nesneler.
#
# Oyun3B, 2D oyunun Oyun sınıfından türer: pencere (Godot izi yok, Türkçe başlık,
# TürKod simgesi), ekran, tuş, yazı, ses, müzik ve bitir oradan gelir. Burada 3D dünya
# (gökyüzü, ışık, kamera) ve küp / küre / zemin nesneleri vardır. Denetçinin bildiği
# adlar: turkod_ide/tyd/alanlar.py (ALANLAR["oyun3b"], TURLER["nesne3b"]).
extends RefCounted

const T = preload("res://tyd.gd")


class Oyun3B:
	extends "res://tyd_oyun.gd".Oyun
	var dunya3: Node3D
	var kamera3: Camera3D
	var izlenen: Nesne3B = null
	var izleme_uzakligi := 8.0
	var izleme_yuksekligi := 4.0

	func _init(k: Node2D) -> void:
		super(k)
		dunya3 = Node3D.new()
		kok.add_child(dunya3)
		var ortam := WorldEnvironment.new()
		var env := Environment.new()
		env.background_mode = Environment.BG_SKY
		var gok := Sky.new()
		gok.sky_material = ProceduralSkyMaterial.new()
		env.sky = gok
		env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
		env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
		ortam.environment = env
		dunya3.add_child(ortam)
		var isik := DirectionalLight3D.new()
		isik.rotation_degrees = Vector3(-50, -35, 0)
		isik.shadow_enabled = true
		dunya3.add_child(isik)
		kamera3 = Camera3D.new()
		dunya3.add_child(kamera3)
		kamera3.look_at_from_position(Vector3(0, 5, 10), Vector3.ZERO)
		kamera3.current = true
		kok.get_tree().process_frame.connect(_kamerayi_izlet)

	func tyd_yazi() -> String:
		return "oyun3b"

	# Ekranın bu yerinde görünen en yakın nesne: önce yazılar ve ekran tuşları, sonra 3D nesneler
	# (kameradan o noktaya bakan ışın).
	func nesne_bul(p: Vector2):
		var o = super.nesne_bul(p)
		if o != null:
			return o
		var bas := kamera3.project_ray_origin(p)
		var yon := kamera3.project_ray_normal(p)
		var en_yakin := INF
		for c in dunya3.get_children():
			if c is Nesne3B and c.basilabilir():
				var u: float = c.isin_uzakligi(bas, yon)
				if u < en_yakin:
					en_yakin = u
					o = c
		return o

	func _vektor(a: Array, bas: int, ad: String) -> Vector3:
		for i in 3:
			if not T.sayi_mi(a[bas + i]):
				T.hata("%s için x, y, z sayı olmalı." % ad)
				return Vector3.ZERO
		return Vector3(float(a[bas]), float(a[bas + 1]), float(a[bas + 2]))

	func tyd_cagir(ad: String, a: Array, n: Dictionary):
		match ad:
			"küp":
				var o := Nesne3B.new("küp")
				o.boyut = maxf(0.01, float(T.ayar(n, "boyut", 1)))
				return _ekle3(o, _vektor(a, 0, "küp"), n)
			"küre":
				var o := Nesne3B.new("küre")
				o.boyut = maxf(0.01, float(T.ayar(n, "yarıçap", 0.5))) * 2.0
				return _ekle3(o, _vektor(a, 0, "küre"), n)
			"zemin":
				var o := Nesne3B.new("zemin")
				o.boyut = maxf(1.0, float(T.ayar(n, "genişlik", 20)))
				if not n.has("renk"):
					n = n.duplicate()
					n["renk"] = "yeşil"
				return _ekle3(o, Vector3.ZERO, n)
			"kamera":
				var yer := _vektor(a, 0, "kamera")
				var bak := Vector3.ZERO
				var hedef = T.ayar(n, "bak", null)
				if hedef is Nesne3B and is_instance_valid(hedef):
					bak = hedef.position
				izlenen = null
				if yer.is_equal_approx(bak):
					bak = yer + Vector3.FORWARD
				kamera3.look_at_from_position(yer, bak)
				return null
			"kamera_izle":
				if T.silinmis_mi(a[0]):
					return null
				if not a[0] is Nesne3B:
					T.hata("kamera_izle bir 3D nesne bekliyor: oyun.kamera_izle(oyuncu).")
					return null
				izlenen = a[0]
				izleme_uzakligi = float(T.ayar(n, "uzaklık", 8))
				izleme_yuksekligi = float(T.ayar(n, "yükseklik", 4))
				_kamerayi_izlet()
				return null
		return super.tyd_cagir(ad, a, n)

	func _kamerayi_izlet() -> void:
		if izlenen == null or not is_instance_valid(izlenen):
			return
		var p := izlenen.position
		var hedef := p + Vector3(0, izleme_yuksekligi, izleme_uzakligi)
		kamera3.position = kamera3.position.lerp(hedef, 0.15)
		kamera3.look_at(p, Vector3.UP)

	func _ekle3(o: Nesne3B, yer: Vector3, n: Dictionary) -> Nesne3B:
		o.renk_adi = T.ayar(n, "renk", "beyaz")
		o.kur()
		o.position = yer
		dunya3.add_child(o)
		return o


# ------------------------------------------------------------------ 3D nesne
class Nesne3B:
	extends Node3D
	var tur := ""
	var boyut := 1.0
	var renk_adi = "beyaz"
	var malzeme := StandardMaterial3D.new()

	func _init(t: String) -> void:
		tur = t

	func kur() -> void:
		var m := MeshInstance3D.new()
		match tur:
			"küp":
				var b := BoxMesh.new()
				b.size = Vector3.ONE * boyut
				m.mesh = b
			"küre":
				var s := SphereMesh.new()
				s.radius = boyut / 2.0
				s.height = boyut
				m.mesh = s
			"zemin":
				var pz := PlaneMesh.new()
				pz.size = Vector2(boyut, boyut)
				m.mesh = pz
		malzeme.albedo_color = T.renk(renk_adi)
		malzeme.roughness = 0.7
		m.material_override = malzeme
		add_child(m)

	func tyd_yazi() -> String:
		return "%s(%s, %s, %s)" % [tur, T.yazi(_sade(position.x)), T.yazi(_sade(position.y)),
			T.yazi(_sade(position.z))]

	func _sade(x: float):
		x = snappedf(x, 0.01)
		return int(x) if x == floor(x) and absf(x) < 9007199254740992.0 else x

	func _sayi(v, ad: String) -> float:
		if not T.sayi_mi(v):
			T.hata("\"%s\" bir sayı olmalı; burada %s var." % [ad, T.tur_adi(v)])
			return 0.0
		return float(v)

	func tyd_uye(ad: String):
		match ad:
			"x": return _sade(position.x)
			"y": return _sade(position.y)
			"z": return _sade(position.z)
			"dönüş_x": return _sade(rotation_degrees.x)
			"dönüş_y": return _sade(rotation_degrees.y)
			"dönüş_z": return _sade(rotation_degrees.z)
			"görünür": return visible
			"renk": return renk_adi
		T.hata("nesne3b türünde \"%s\" diye bir özellik yok." % ad)
		return null

	func tyd_ata(ad: String, v) -> void:
		match ad:
			"x": position.x = _sayi(v, ad)
			"y": position.y = _sayi(v, ad)
			"z": position.z = _sayi(v, ad)
			"dönüş_x": rotation_degrees.x = _sayi(v, ad)
			"dönüş_y": rotation_degrees.y = _sayi(v, ad)
			"dönüş_z": rotation_degrees.z = _sayi(v, ad)
			"görünür": visible = T.kosul(v)
			"renk":
				renk_adi = v
				malzeme.albedo_color = T.renk(v)
			_:
				T.hata("nesne3b türünde \"%s\" diye bir özellik yok." % ad)

	func basilabilir() -> bool:
		return is_visible_in_tree() and not is_queued_for_deletion()

	# Kameradan gelen ışın nesneye değiyorsa uzaklığı, değmiyorsa sonsuz.
	func isin_uzakligi(bas: Vector3, yon: Vector3) -> float:
		if tur == "küre":
			var m := bas - global_position
			var b := m.dot(yon)
			var d := b * b - m.length_squared() + _yaricap() * _yaricap()
			return -b - sqrt(d) if d >= 0.0 and -b - sqrt(d) >= 0.0 else INF
		var ters := global_transform.affine_inverse()      # dönmüş küp kendi yönünde bir kutudur
		var kalinlik := 0.001 if tur == "zemin" else boyut
		var kutu := AABB(Vector3(-boyut, -kalinlik, -boyut) / 2.0, Vector3(boyut, kalinlik, boyut))
		var nokta = kutu.intersects_ray(ters * bas, ters.basis * yon)
		return INF if nokta == null else bas.distance_to(global_transform * nokta)

	func _yaricap() -> float:
		return boyut / 2.0

	func tyd_cagir(ad: String, a: Array, _n: Dictionary):
		match ad:
			"git":
				position = Vector3(_sayi(a[0], "x"), _sayi(a[1], "y"), _sayi(a[2], "z"))
				return null
			"hareket_et":
				position += Vector3(_sayi(a[0], "dx"), _sayi(a[1], "dy"), _sayi(a[2], "dz"))
				return null
			"döndür":
				rotation_degrees += Vector3(_sayi(a[0], "x"), _sayi(a[1], "y"), _sayi(a[2], "z"))
				return null
			"çarpıştı_mı":
				if T.silinmis(a[0]):
					return false          # silinen nesneye çarpılmaz
				if not a[0] is Nesne3B:
					T.hata("çarpıştı_mı bir 3D nesne bekliyor.")
					return false
				if not is_instance_valid(a[0]) or a[0].is_queued_for_deletion():
					return false
				if tur == "zemin" or a[0].tur == "zemin":
					var z: Nesne3B = self if tur == "zemin" else a[0]
					var d: Nesne3B = a[0] if tur == "zemin" else self
					return d.position.y - d._yaricap() <= z.position.y + 0.01 \
						and absf(d.position.x - z.position.x) <= z.boyut / 2.0 \
						and absf(d.position.z - z.position.z) <= z.boyut / 2.0
				return position.distance_to(a[0].position) < _yaricap() + a[0]._yaricap()
			"sil":
				queue_free()
				return null
		T.hata("nesne3b türünde \"%s\" diye bir şey yok." % ad)
		return null
