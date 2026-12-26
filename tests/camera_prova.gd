extends Node
# A mesma corrida sempre (reto, 8 direções, meia-volta, parada, dash), para medir e gravar a câmera
# e o vento: python tests/camera_prova.py. O roteiro anda no passo da física: não depende dos
# quadros por segundo. Cada quadro da tela escreve uma linha "Q" no log.
# env OPCAO: troca camera.usa de efeitos.json só nesta rodada.

const CLAREIRA := Vector2(48690, 17466)
const D := {"r": ["move_right"], "dr": ["move_right", "move_down"], "d": ["move_down"], "dl": ["move_left", "move_down"], "l": ["move_left"],
	"ul": ["move_left", "move_up"], "u": ["move_up"], "ur": ["move_right", "move_up"], "": []}
# [nome da parte, direção, passos da física, dash na entrada]
const ROTEIRO := [["parado", "", 30, false], ["reto", "r", 110, false],
	["viradas", "dr", 20, false], ["viradas", "d", 20, false], ["viradas", "dl", 20, false], ["viradas", "l", 20, false],
	["viradas", "ul", 20, false], ["viradas", "u", 20, false], ["viradas", "ur", 20, false], ["viradas", "r", 36, false],
	["meia-volta", "l", 55, false], ["meia-volta", "r", 55, false], ["parada", "", 70, false],
	["dash parado", "", 80, true], ["dash correndo", "l", 16, false], ["dash correndo", "l", 70, true], ["parada", "", 70, false]]

class Fim extends Node:            # por último no quadro: vê o que vai para a tela
	var dono: Node
	func _process(_dt: float) -> void: dono.anota()

var player: Player
var _tick := -1
var _antes: Vector2
var _agora: Vector2
var _t := 0.0
var _parte := ""
var _rumo := "r"

func _ready() -> void:
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		get_tree().quit(2)
		return
	process_physics_priority = -100
	set_physics_process(false)
	_run.call_deferred()

func _run() -> void:
	seed(7)
	var op := OS.get_environment("OPCAO")
	if op != "":
		Efeitos.dados().camera["usa"] = op
	var root := get_tree().root
	root.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_EXPAND
	root.content_scale_size = Vector2i(900, 506)
	var capa := CanvasLayer.new()
	capa.layer = 1024
	var cor := ColorRect.new()
	cor.color = Color(1, 0, 1)
	cor.set_anchors_preset(Control.PRESET_FULL_RECT)
	capa.add_child(cor)
	add_child(capa)
	var world: Node2D = load("res://scenes/world/World.tscn").instantiate()
	root.add_child(world)
	player = world.get_node("Player")
	while not world.npc_manager.loaded:
		await get_tree().process_frame
	world.enemy_spawner.spawn_timer.stop()
	world.day_night.freeze_hour = 11.0
	world.day_night.set_hour(11.0)
	player.global_position = CLAREIRA
	world.streamer.update_now()
	await get_tree().create_timer(9.0).timeout       # o "bem-vindo" some
	player.stamina_percentage = 100.0
	player.get_node("Camera2D").corta()
	await get_tree().create_timer(0.5).timeout
	var f := Fim.new()
	f.dono = self
	f.process_priority = 100000
	cor.visible = false
	_agora = player.global_position
	set_physics_process(true)
	add_child(f)
	while _tick < ROTEIRO.reduce(func(a, x): return a + x[2], 0):
		await get_tree().process_frame
	cor.visible = true
	f.queue_free()
	for i in 10: await get_tree().process_frame
	get_tree().quit()

func _physics_process(_dt: float) -> void:
	_tick += 1
	_antes = _agora
	_agora = player.global_position
	var i := _tick
	for p in ROTEIRO:
		if i < p[2]:
			_parte = p[0]
			if p[1] != "":
				_rumo = p[1]
				player.run_toggled = true
			for a in D.r + D.l + D.u + D.d:
				if a in D[p[1]]: Input.action_press(a)
				else: Input.action_release(a)
			if p[3] and i == 0:
				player.can_dodge = true
				player.stamina_percentage = 100.0
				player._dodge(Vector2.RIGHT if _rumo == "r" else Vector2.LEFT)
			return
		i -= p[2]

# tempo, passo da física, parte, corpo na tela (px da tela) e canto do mundo na tela
func anota() -> void:
	_t += get_process_delta_time()
	var ct := get_viewport().get_canvas_transform()
	var p := player.global_position
	if get_tree().physics_interpolation:
		p = _ult_antes().lerp(p, Engine.get_physics_interpolation_fraction())
	var na_tela := ct * p
	print("Q %.5f %d %s %.3f %.3f %.3f %.3f %.2f %.2f" % [_t, _tick, _parte.replace(" ", "_"), na_tela.x, na_tela.y, ct.origin.x, ct.origin.y, p.x, p.y])

# `_agora` é de antes de o jogador andar neste passo: a posição anterior dele
func _ult_antes() -> Vector2:
	return _agora
