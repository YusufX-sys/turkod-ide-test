# TYD oyun önizlemesi (Godot 4): TürKod'un önizleme panelindeki oyunu çalıştıran sahne.
#
# Motor bir kez, görünmeden açılır (turkod_ide/tyd_oyun_onizleme.py) ve panele 127.0.0.1
# üzerinden bağlanır. Kod değişince yeni oyun (main.gd'nin metni) çalışan motora gönderilir:
# motoru yeniden açmak birkaç saniye, oyunu değiştirmek bir an sürer. Oyun kendi
# SubViewport'unda çalışır; ondan kalan hiçbir şey sonraki oyuna karışmaz.
#
# Motordan panele: [tür: 1 bayt][uzunluk: 4 bayt, küçük uçlu][veri]; tür "K" JPEG kare,
# "J" JSON ({"durum": ...} ya da {"yazdır": [...]}). Panelden motora: satır satır JSON.
# Karşı taraf: turkod_flutter/lib/tyd_oyun_onizleme.dart.
extends Node

const T = preload("res://tyd.gd")
const KARE_ARALIGI := 1.0 / 31.0
const BAGLANMA_SURESI := 15.0
const TAKILMA := 30                    # bekçinin bu kadar bakışında (6 sn) kare yoksa döngü bitmiyordur
const EN_BUYUK := 4096

var hat := StreamPeerTCP.new()
var gelen := PackedByteArray()
var bagli := false
var acik := 0.0

var alan: SubViewport = null           # oyunun çizildiği yer
var no := 0                            # panelin gönderdiği oyunun numarası
var bitti := false                     # oyun bitti ya da hatayla durdu: bir daha yürütülmez
var yazilar: Array = []

var gecen := 1.0
var bekliyor := false                  # panel son kareyi daha almadı
var olcu := Vector2i.ZERO              # panelin piksel ölçüsü (büyük oyun küçültülüp gönderilir)
var isinma := 0                        # yeni oyunun ilk karesi çizilmeden görüntü yollanmaz
var isci := -1
var sonuc := PackedByteArray()
var son_kare := PackedByteArray()
var basili := {}

var nabiz := 0
var bekci := Thread.new()
var kapaniyor := false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Engine.max_fps = 60
	AudioServer.set_bus_mute(0, true)
	T.onizleme = self
	hat.connect_to_host("127.0.0.1", int(OS.get_environment("TYD_ONIZLEME").get_slice(":", 0)))
	bekci.start(_bekle)


func _exit_tree() -> void:
	kapaniyor = true
	bekci.wait_to_finish()
	if isci != -1:
		WorkerThreadPool.wait_for_task_completion(isci)


func _process(delta: float) -> void:
	nabiz += 1
	gecen += delta
	acik += delta
	hat.poll()
	if hat.get_status() != StreamPeerTCP.STATUS_CONNECTED:
		# Panel kapandı ya da hiç bağlanılamadı: motor da kapanır.
		if bagli or acik > BAGLANMA_SURESI or hat.get_status() == StreamPeerTCP.STATUS_ERROR:
			get_tree().quit()
		return
	if not bagli:
		bagli = true
		hat.set_no_delay(true)
		_bildir({"durum": "hazır", "anahtar": OS.get_environment("TYD_ONIZLEME").get_slice(":", 1)})
	_oku()
	if not yazilar.is_empty():
		_bildir({"yazdır": yazilar})
		yazilar = []
	Engine.max_fps = 15 if get_tree().paused else 60      # beklerken bilgisayarı yormaz
	_kare_gonder()


func _oku() -> void:
	var n := hat.get_available_bytes()
	if n > 0:
		gelen.append_array(hat.get_data(n)[1])
	while true:
		var i := gelen.find(10)
		if i < 0:
			return
		var m = JSON.parse_string(gelen.slice(0, i).get_string_from_utf8())
		gelen = gelen.slice(i + 1)
		if m is Dictionary:
			_ileti(m)
			if m.has("oyun"):
				return                 # yeni oyun tuşları ancak sonraki karede alabilir


func _ileti(m: Dictionary) -> void:
	if m.has("al"):
		bekliyor = false
	if m.has("ölçü"):
		olcu = Vector2i(int(m["ölçü"][0]), int(m["ölçü"][1]))
	if m.has("ses"):
		AudioServer.set_bus_mute(0, not m["ses"])
	if m.has("duraklat"):
		get_tree().paused = m["duraklat"] or bitti
		if get_tree().paused:
			_parmaklari_birak()        # duraklatılmışken kaldırılan parmak basılı kalmasın
	if m.has("tuş"):
		_tus(str(m["tuş"]), m.get("bas", false))
	if m.has("fare"):
		_fare(Vector2(m["fare"][0], m["fare"][1]), m.get("bas"), int(m.get("parmak", -1)))
	if m.has("bırak"):
		_tuslari_birak()
	if m.has("oyun"):
		_kur(str(m["oyun"]), int(m.get("no", 0)), Vector2i(int(m["genişlik"]), int(m["yükseklik"])))


# ------------------------------------------------------------------ oyunu değiştirme
func _kur(kod: String, yeni_no: int, boyut: Vector2i) -> void:
	_tuslari_birak()
	if alan != null:
		remove_child(alan)
		alan.free()
		alan = null
	T.sifirla()
	yazilar = []
	no = yeni_no
	bitti = false
	get_tree().paused = false
	RenderingServer.set_default_clear_color(Color(0.3, 0.3, 0.3))
	son_kare = PackedByteArray()
	var betik := GDScript.new()
	betik.source_code = kod
	if betik.reload() != OK:
		_bildir({"durum": "hata", "satır": 0,
			"mesaj": "Oyun önizleme için hazırlanamadı. Çalıştır (F5) ile dene."})
		return
	alan = SubViewport.new()
	alan.process_mode = Node.PROCESS_MODE_PAUSABLE
	alan.own_world_3d = true
	alan.world_2d = World2D.new()
	alan.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	alan.audio_listener_enable_2d = true
	boyut_ver(boyut)
	add_child(alan)
	_bildir({"durum": "başladı"})
	var oyun := Node2D.new()
	oyun.name = "Oyun"
	oyun.set_script(betik)
	isinma = 3
	alan.add_child(oyun)               # programın en dış kodu burada çalışır


# ------------------------------------------------------------------ oyundan gelenler (T çağırır)
func boyut_ver(b: Vector2i) -> void:
	alan.size = Vector2i(clampi(b.x, 1, EN_BUYUK), clampi(b.y, 1, EN_BUYUK))


func boyut_al() -> Vector2i:
	return alan.size


func yazdir(s: String) -> void:
	if yazilar.size() < 200:
		yazilar.append(s)


func oyun_bitti(satir: int, mesaj: String) -> void:
	if not yazilar.is_empty():
		_bildir({"yazdır": yazilar})
		yazilar = []
	if mesaj == "":
		_bildir({"durum": "bitti"})
	else:
		_bildir({"durum": "hata", "satır": satir, "mesaj": mesaj})
	bitti = true
	get_tree().paused = true           # son görüntü kalır, müzik susar


func _bildir(m: Dictionary) -> void:
	m["no"] = no
	_yolla("J", JSON.stringify(m).to_utf8_buffer())


func _yolla(tur: String, veri: PackedByteArray) -> void:
	hat.put_u8(tur.unicode_at(0))
	hat.put_u32(veri.size())
	hat.put_data(veri)


# ------------------------------------------------------------------ tuşlar
func _tus(ad: String, bas: bool) -> void:
	if not T.TUSLAR.has(ad) and ad.length() != 1:
		return
	if bas == basili.has(ad):
		return
	if bas:
		basili[ad] = true
	else:
		basili.erase(ad)
	var o := InputEventKey.new()
	o.keycode = T.tus_kodu(ad)
	o.key_label = o.keycode
	o.physical_keycode = o.keycode
	o.pressed = bas
	Input.parse_input_event(o)         # oyun.tuş(...)
	Input.flush_buffered_events()
	if alan != null and not get_tree().paused:
		alan.push_input(o)             # komut tuşa_basılınca(tuş):


func _tuslari_birak() -> void:
	for ad in basili.keys():
		_tus(ad, false)
	Input.flush_buffered_events()
	_parmaklari_birak()


# ------------------------------------------------------------------ fare ve dokunma
# Yer panelden oyun resminin oranı olarak gelir (sol üst 0, 0; sağ alt 1, 1): panel resmi
# küçültülmüş de olsa oyunun kendi ölçüsüne çevrilir. parmak: dokunan parmağın numarası; -1: fare.
# bas: true bastı, false bıraktı, null kımıldadı.
func _fare(oran: Vector2, bas, parmak: int) -> void:
	if alan == null or get_tree().paused:
		return
	var o: InputEvent
	if parmak >= 0:
		o = InputEventScreenDrag.new() if bas == null else InputEventScreenTouch.new()
		o.index = parmak
		if bas != null:
			o.pressed = bas
	else:
		o = InputEventMouseMotion.new() if bas == null else InputEventMouseButton.new()
		if bas != null:
			o.button_index = MOUSE_BUTTON_LEFT
			o.pressed = bas
	o.position = oran * Vector2(alan.size)
	alan.push_input(o, true)           # oyun.fare_x, komut ekrana_basılınca(x, y): ...


func _parmaklari_birak() -> void:
	if T.dokunma != null and is_instance_valid(T.dokunma):
		T.dokunma.birak_hepsi()


# ------------------------------------------------------------------ görüntü
func _kare_gonder() -> void:
	if isci != -1:
		if not WorkerThreadPool.is_task_completed(isci):
			return
		WorkerThreadPool.wait_for_task_completion(isci)
		isci = -1
		if not sonuc.is_empty() and sonuc != son_kare:
			son_kare = sonuc
			bekliyor = true
			_yolla("K", sonuc)
	if isinma > 0:
		isinma -= 1
		if not DisplayServer.window_can_draw():
			RenderingServer.force_draw(false)
		return
	if alan == null or bekliyor or gecen < (0.5 if get_tree().paused else KARE_ARALIGI):
		return
	gecen = 0.0
	# Görünmeyen (küçültülmüş) pencerede Godot kendiliğinden çizmez.
	if not DisplayServer.window_can_draw():
		RenderingServer.force_draw(false)
	var resim := alan.get_texture().get_image()
	if resim == null or resim.is_empty():
		return
	isci = WorkerThreadPool.add_task(_sikistir.bind(resim, olcu))


func _sikistir(resim: Image, hedef: Vector2i) -> void:
	if hedef.x > 0 and hedef.y > 0:
		var oran := minf(float(hedef.x) / resim.get_width(), float(hedef.y) / resim.get_height())
		if oran < 0.8:
			resim.resize(maxi(1, int(resim.get_width() * oran)), maxi(1, int(resim.get_height() * oran)),
				Image.INTERPOLATE_BILINEAR)
	sonuc = resim.save_jpg_to_buffer(0.9)


# ------------------------------------------------------------------ bitmeyen döngü
func _bekle() -> void:
	# Oyunun kodu bitmeyen bir döngüye girerse motor hiçbir şey yapamaz; bunu ayrı bir iş
	# parçacığı fark eder, son çalışan satırı bildirip motoru kapatır.
	# (Süre değil bakış sayılır: bilgisayar uykudan uyanınca oyun takılmış sanılmaz.)
	var gorulen := -1
	var ayni := 0
	while not kapaniyor:
		OS.delay_msec(200)
		ayni = ayni + 1 if nabiz == gorulen else 0
		gorulen = nabiz
		# İlk kareler (3D ışık ve gölge hazırlığı, büyük resimler) yavaş bilgisayarda uzun sürebilir.
		if bagli and ayni >= (TAKILMA * 2 if isinma > 0 else TAKILMA):
			_bildir({"durum": "takıldı", "satır": T.satir_al()})
			OS.delay_msec(200)
			OS.kill(OS.get_process_id())
			return
