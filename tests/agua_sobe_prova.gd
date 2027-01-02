extends Node
# A água que sobe, no lugar de verdade (só fotos; nada disto está ligado no jogo):
# PROVA=agua_sobe_prova PRANCHA=<pasta/> xvfb-run -a godot --fixed-fps 24 --path . --rendering-driver opengl3
#   res://tests/_Shots.tscn -- --saves-dir=<pasta nova>

const DIR := "res://images/world/agua_sobe/"
const REGA := 1.0         # s até ele regar
const FIO := 1.5          # s até o fio começar
const TOTAL := 11.0

class Alvo extends Node2D:
	func work_done(_p: Node2D) -> void:
		pass

var w: Node2D
var p: Player
var d: Dictionary
var centro: Vector2
var out := ""
var fio: Sprite2D
var chao := Node2D.new()     # o mundo ordena por y; aqui vale a ordem de entrada: a leira embaixo do fio
var agua: ShaderMaterial
var anda := 4000.0

func _quadros(n: int) -> void:
	for i in n:
		await get_tree().process_frame

func _peca(nome: String) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = load(DIR + d[nome].file)
	s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	s.centered = false
	s.position = centro + Vector2(d[nome].off[0], d[nome].off[1])
	chao.add_child(s)
	return s

func _camera(alvo: Vector2, zoom: float) -> void:
	var cam: Camera2D = p.get_node("Camera2D")
	cam.zoom = Vector2.ONE * zoom
	cam.set_physics_process(false)      # parada aqui, sem seguir o jogador
	cam.global_position = alvo
	cam.reset_physics_interpolation()

func _foto(nome: String) -> void:
	for cl in get_tree().root.find_children("*", "CanvasLayer", true, false):
		cl.visible = false
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(out + nome + ".png")

# px por segundo do córrego, t = s desde que o fio entrou nele: desce, para, vira
func _passo(t: float) -> float:
	var desce: float = d.corrente.desce
	if t < 0.9:
		return desce * (1.0 - smoothstep(0.0, 0.5, t))
	return float(d.corrente.sobe) * smoothstep(0.9, 2.4, t)

func run(pasta: String) -> void:
	out = pasta
	DirAccess.make_dir_recursive_absolute(out)
	await get_tree().process_frame
	GameData.current_slot = 0
	w = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(w)
	await _quadros(5)
	while not w.npc_manager.loaded:
		await get_tree().process_frame
	p = w.get_node("Player")
	w.enemy_spawner.spawn_timer.stop()
	p.take_damage_filter = func(_d): return false
	d = JSON.parse_string(FileAccess.get_file_as_string(DIR + "agua_sobe.json"))
	var c: Array = GameData.world_manifest().villages.brasa.center
	centro = Vector2(c[0], c[1])
	w.day_night.freeze_hour = 18.0
	w.day_night.set_hour(18.0)

	chao.z_index = -1
	w.add_child(chao)
	var corrente := _peca("corrente")
	agua = ShaderMaterial.new()
	agua.shader = load(d.corrente.shader)
	corrente.material = agua
	_peca("limo_agua")
	_peca("limo")
	_peca("leira")
	fio = _peca("fio")
	fio.hframes = d.fio.colunas
	fio.vframes = ceili(float(d.fio.quadros) / d.fio.colunas)
	fio.visible = false
	_peca("estrada")

	var alvo := Alvo.new()
	alvo.position = centro + Vector2(-610, -492)
	w.add_child(alvo)
	p.global_position = centro + Vector2(-566, -488)
	await get_tree().create_timer(4.0).timeout
	_camera(centro + Vector2(-650, -565), 1.6)
	await _quadros(10)
	var entra: float = FIO + float(d.fio.quadro_entra) / d.fio.fps
	var regou := false
	for i in int(TOTAL * 24):
		var t := i / 24.0
		if t >= REGA and not regou:
			regou = true
			p.perform(alvo, "plant", 1.2)
		var q := int((t - FIO) * d.fio.fps)
		fio.visible = t >= FIO and q < int(d.fio.quadros)
		if fio.visible:
			fio.frame = q
		anda += _passo(maxf(0.0, t - entra)) / 24.0
		agua.set_shader_parameter("anda", fposmod(anda, d.corrente.volta))
		if i % 2 == 0:
			await _foto("q%03d" % (i / 2))
		await get_tree().process_frame
	_camera(centro + Vector2(-664, -568), 4.0)
	await _quadros(4)
	await _foto("limo")
	w.day_night.freeze_hour = 21.0
	w.day_night.set_hour(21.0)
	_camera(centro + Vector2(-650, -565), 1.6)
	await _quadros(12)
	await _foto("noite")
	w.day_night.freeze_hour = 18.0
	w.day_night.set_hour(18.0)
	p.global_position = centro + Vector2(18, 1440)
	await get_tree().create_timer(3.0).timeout
	_camera(centro + Vector2(18, 1430), 1.6)
	await _quadros(12)
	await _foto("estrada")
	print("prova pronta")
