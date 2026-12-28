extends Node
# Grava as ações do jogo (a câmera e o HUD são os de verdade) para ver os efeitos: python
# tests/efeitos_prova.py. Roda igual em qualquer versão do código, para comparar antes e depois.
# env QUAIS: tomadas separadas por vírgula. MEDE=1: combate com vários inimigos e tempo de quadro;
# MEDE=borrao: a mesma cena parada com e sem o borrão da borda.

const CLAREIRA := Vector2(48690, 17422)
const TOMADAS := {"dash": 150, "corre": 170, "vazio": 80, "acerta": 150, "morte": 120, "magia": 150, "dano": 130,
	"arvore": 190, "ogro": 190, "agua": 170, "nivel": 90, "freia": 330, "borrao": 330,
	"esp_dude": 120, "esp_anao": 130, "esp_mage": 120, "esp_salino": 170, "esp_cauri": 130, "guarda_dude": 150, "guarda_anao": 150, "guarda_dragon": 160, "guarda_mage": 150,
	"esp_ribeirino": 130, "esp_verdanos": 130, "esp_ambaro": 130, "esp_cinzento": 130, "esp_glaciani": 150, "esp_ferano": 130, "esp_lunari": 130, "esp_musgari": 130, "esp_marechal": 130, "esp_ignari": 130, "esp_ferrugem": 130, "esp_umbrali": 130, "esp_pedrino": 190, "esp_aurino": 130, "esp_brennan": 130, "esp_velados": 190, "esp_sibilantes": 130, "esp_vultari": 130, "esp_fairy": 160, "esp_dragon": 130}
# Onde ficam os goblins de quem não bate de perto; em volta = três deles
const ESP_LONGE := {"ribeirino": 44, "ambaro": 80, "cinzento": 76, "glaciani": 40, "ferano": 62, "lunari": 60, "ferrugem": 36, "umbrali": 64, "brennan": 84, "velados": 24, "sibilantes": 40, "vultari": 62, "dragon": 44}

var world: Node2D
var player: Player
var _capa: ColorRect
var _bichos: Array[Enemy] = []
var _onde := CLAREIRA

func _ready() -> void:
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		get_tree().quit(2)
		return
	_run.call_deferred()

func _run() -> void:
	seed(7)
	var root := get_tree().root
	root.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_EXPAND
	root.content_scale_size = Vector2i(900, 506)
	var capa := CanvasLayer.new()
	capa.layer = 1024
	_capa = ColorRect.new()
	_capa.color = Color(1, 0, 1)
	_capa.set_anchors_preset(Control.PRESET_FULL_RECT)
	capa.add_child(_capa)
	add_child(capa)
	world = load("res://scenes/world/World.tscn").instantiate()
	root.add_child(world)
	player = world.get_node("Player")
	while not world.npc_manager.loaded:
		await get_tree().process_frame
	world.enemy_spawner.spawn_timer.stop()
	world.day_night.freeze_hour = 11.0
	world.day_night.set_hour(11.0)
	for som in [world.day_night.ambient_player, world.day_night.night_player, world.day_night.music_player]:
		som.stream = null
	if OS.get_environment("MEDE") != "":
		await call("_mede_borrao" if OS.get_environment("MEDE") == "borrao" else "_mede")
		get_tree().quit()
		return
	var quais := OS.get_environment("QUAIS").split(",", false)
	await get_tree().create_timer(9.0).timeout       # o "bem-vindo" some
	for nome in (quais if not quais.is_empty() else PackedStringArray(TOMADAS.keys())):
		await _grava(nome)
	get_tree().quit()

func _vai(p: Vector2) -> void:
	_onde = p
	player.global_position = p
	world.streamer.update_now()
	for i in 30:
		world.npc_manager.refresh_now()
		await get_tree().process_frame

func _veste(quem: String, usa: Array, nivel := 1) -> void:
	GameData.player_species = quem
	GameData.player_look = Aparencia.natural(quem)
	var est := Aparencia.estilos(quem, "m")
	GameData.player_look.estilo = est[0] if not est.is_empty() else ""
	player.species = quem
	player.level = nivel
	player.stage = SpeciesConfig.stage_for_level(quem, nivel)
	player.equip = {}
	for id in usa:
		player.inventory[id] = 1
		player.equip[ItemConfig.slot_of(id)] = id
	player.sprite.animation = &"idle_down"
	player._setup_sprite()

func _bicho(tipo: String, d: Vector2, vida := 1.0, solto := false) -> Enemy:
	var e: Enemy = world.enemy_spawner.spawn_at(tipo, _onde + d, {"hp_mult": vida})
	e.global_position = _onde + d
	e.died.disconnect(world._on_enemy_died)
	e.direction = Vector2.LEFT
	e.sprite.play(e._anim("idle"))
	e.set_physics_process(solto)
	_bichos.append(e)
	return e

func _grava(nome: String) -> void:
	seed(7)
	await _vai(CLAREIRA)
	_veste("dude", [106, 112, 110])
	player.health = player.max_health
	player.stamina_percentage = 100.0
	player.can_dodge = true
	player.direction = "right"
	player.facing_h = "right"
	if nome.begins_with("esp_"):
		_veste(nome.trim_prefix("esp_"), [])
		var sp := nome.trim_prefix("esp_")
		var x: float = ESP_LONGE.get(sp, 34)
		var volta: bool = Especial.de(sp).forma == "volta" and not sp in ["velados", "vultari"]
		for d in ([Vector2(x, 0), Vector2(-30, 8), Vector2(6, -30)] if volta else [Vector2(x, 0), Vector2(x + 14, 12)] if sp in ["ribeirino", "glaciani", "lunari", "ferrugem", "umbrali", "dragon", "vultari"] else [Vector2(x, 0)]):
			_bicho("goblin", d - Vector2(0, 2), 8.0)
	elif nome.begins_with("guarda_"):
		_poe_guarda(nome.trim_prefix("guarda_"))
	elif has_method("_arma_" + nome):
		await call("_arma_" + nome)
	player.get_node("Camera2D").corta()
	for i in 20: await get_tree().process_frame
	print("TOMADA ", nome, " ", TOMADAS[nome])
	for i in TOMADAS[nome]:
		if nome.begins_with("esp_"):
			_esp(i)
		elif nome.begins_with("guarda_"):
			_guarda(nome.trim_prefix("guarda_"), i)
		else:
			call("_" + nome, i)
		SpeechBubble.hide_all_outside(null)
		_capa.visible = false
		await get_tree().process_frame
		if OS.get_environment("LOGA") != "":          # onde a câmera está, quadro a quadro
			var o := get_viewport().get_canvas_transform().origin
			print("CAM %s %d %.2f %.2f %.2f %.2f" % [nome, i, o.x, o.y, player.position.x, player.position.y])
	_capa.visible = true
	for a in ["move_left", "move_right", "move_up", "move_down"]:
		Input.action_release(a)
	for b in _bichos:
		if is_instance_valid(b):
			b.queue_free()
	_bichos.clear()
	await get_tree().create_timer(0.6).timeout

func _anda(a: String) -> void:
	for x in ["move_left", "move_right", "move_up", "move_down"]:
		Input.action_release(x)
	if a != "":
		Input.action_press(a)

# O especial do povo: os goblins só começam a agir depois do golpe
func _esp(i: int) -> void:
	if i == 25:
		player.especial_left = 0.0
		player._especial(Especial.de(player.species), Vector2.RIGHT)
	elif i == 26:
		for b in _bichos:
			b.set_physics_process(true)

# Guarda usando o golpe do povo dele: humano e mago no jogador parado, anão no jogador que sai com o
# dash, draco em dois goblins
var _g: VillagerNpc
func _poe_guarda(povo: String) -> void:
	var mgr = world.npc_manager
	var d := NpcDef.new()
	d.id = "prova_guarda"
	d.role = "guard"
	d.village = mgr.villages.keys()[0]
	d.display_name = "Guarda"
	d.look = {"body": povo}
	_g = VillagerNpc.new()
	_g.def = d
	_g.state = NpcState.new()
	_g.state.npc_id = d.id
	_g.manager = mgr
	_g.position = _onde + (Vector2(-34, 10) if povo == "dragon" else Vector2(38, 0))
	mgr._npc_root.add_child(_g)
	if povo == "dragon":
		_bicho("goblin", Vector2(14, 8), 8.0)
		_bicho("goblin", Vector2(28, 20), 8.0)
	else:
		mgr._hostile_village = d.village
		mgr._hostile_until = Time.get_ticks_msec() + 999999
	_g.set_process(false)
	_g._face(_g.position + (Vector2.RIGHT if povo == "dragon" else Vector2.LEFT) * 40.0)
	_g._play("idle")

func _guarda(povo: String, i: int) -> void:
	var alvo: Node2D = _bichos[0] if povo == "dragon" else player
	if i == 25:
		_g._engage(alvo)
		EspecialNpc.usa(_g, alvo)
	elif i == 48 and povo == "anao":
		player._dodge(Vector2(-0.3, 1).normalized())
	elif i == TOMADAS["guarda_" + povo] - 1:
		world.npc_manager._hostile_until = 0
		_g.queue_free()

func _dash(i: int) -> void:
	match i:
		10: _anda("move_right")
		40: player._dodge(Vector2.RIGHT)
		50: _anda("")
		90:
			player.can_dodge = true
			player._dodge(Vector2(-1, 0.6))

# A freada em seis direções, soltando a tecla; a última segue correndo
func _freia(i: int) -> void:
	var ds := [["right"], ["left"], ["down"], ["up"], ["right", "down"], ["right"]]
	var k := i / 55
	match i % 55:
		0:
			_anda("move_" + ds[k][0])
			if ds[k].size() > 1:
				Input.action_press("move_" + ds[k][1])
		18:
			player.can_dodge = true
			player.run_toggled = k == 5
			player._dodge(Input.get_vector("move_left", "move_right", "move_up", "move_down"))
		22:
			if k < 5: _anda("")

func _corre(i: int) -> void:
	match i:
		5: _anda("move_right"); player.run_toggled = true
		85: _anda("move_down"); player.run_toggled = true
		125: _anda("move_left"); player.run_toggled = true
		160: _anda("")

# Corrida, duas viradas, parada e dois dashes: o borrão da borda da tela
func _borrao(i: int) -> void:
	match i:
		5: _anda("move_right"); player.run_toggled = true
		70: _anda("move_down"); player.run_toggled = true
		115: _anda("move_left"); player.run_toggled = true
		165: _anda("")
		215:
			player.can_dodge = true
			player._dodge(Vector2.RIGHT)
		270:
			player.can_dodge = true
			player._dodge(Vector2(-1, 0.6))

func _golpe(v := Vector2.RIGHT) -> void:
	player._face_now(v)
	player._sword_attack(v)

func _vazio(i: int) -> void:
	if i in [10, 45]:
		_golpe()

func _arma_acerta() -> void:
	_bicho("goblin", Vector2(22, 2), 6.0)

func _acerta(i: int) -> void:
	if i in [15, 60, 105]:
		_bichos[0].global_position = player.global_position + Vector2(22, 2)
		_golpe()

func _arma_morte() -> void:
	_bicho("skeleton", Vector2(22, 2), 0.1)

func _morte(i: int) -> void:
	if i == 15:
		_golpe()

func _arma_magia() -> void:
	_veste("mage", [114], 5)
	_bicho("ogre", Vector2(72, 0), 6.0)

func _magia(i: int) -> void:
	if i in [15, 80]:
		player._cast_fireball(Vector2.RIGHT, 0.4 if i == 15 else 1.0, false)

func _arma_dano() -> void:
	_bicho("goblin", Vector2(20, 2), 6.0)
	_bicho("ogre", Vector2(-24, 1), 6.0)

func _dano(i: int) -> void:
	if i == 5 or i == 60:
		var e := _bichos[0 if i == 5 else 1]
		player.health = player.max_health
		e.direction = e.global_position.direction_to(player.global_position)
		e.target = player
		e._attack()

func _arma_arvore() -> void:
	await _vai(Vector2(27630, 26367))
	_veste("dude", [102])
	var t: ChoppableTree = null
	var todas := get_tree().get_nodes_in_group("trees")
	for x in todas:
		var so: bool = todas.all(func(o): return o == x or Rect2(-70, -80, 200, 130).has_point(o.position - x.position) == false)
		if so and x.is_standing() and (t == null or x.position.distance_to(_onde) < t.position.distance_to(_onde)):
			t = x
	player.global_position = t.global_position + Vector2(-16, 3)
	player.interact_target = t
	set_meta("t", t)

func _arvore(i: int) -> void:
	if i in [10, 45, 80]:
		player.chop(get_meta("t"))

func _arma_ogro() -> void:
	_bicho("minotaur", Vector2(150, 10), 6.0, true)

func _ogro(_i: int) -> void:
	player.health = player.max_health

func _arma_agua() -> void:           # da margem mais perto do lago, andando para dentro
	await _vai(Vector2(40925, 26176))
	var d := Vector2.ZERO
	for r in range(1, 60):
		for v in [Vector2.LEFT, Vector2.RIGHT]:
			if d == Vector2.ZERO and Water.depth_at(player, _onde + v * r * 16.0) > 0.6:
				d = v * r * 16.0
	set_meta("mar", "move_right" if d.x < 0 else "move_left")
	await _vai(_onde + d)
	player.stamina_percentage = 100.0

func _agua(i: int) -> void:
	match i:
		10: _anda(get_meta("mar"))
		40, 110:
			player.can_dodge = true
			player._dodge(Vector2.RIGHT if get_meta("mar") == "move_right" else Vector2.LEFT)
		140: _anda("")

func _nivel(i: int) -> void:
	if i == 10:
		player.gain_xp(player.xp_needed())

# ─── Tempo de quadro ─────────────────────────────────────────────────────────

# Reveza com e sem, para a carga do PC pesar igual nos dois
func _mede_borrao() -> void:
	_capa.visible = false
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	await _vai(CLAREIRA)
	player.get_node("Camera2D").corta()
	var ef := Efeitos.em(player)
	ef.set_process(false)
	ef._borrao.material.set_shader_parameter("rastro", Vector2(20, 0))
	var q := {false: [], true: []}
	for volta in 12:
		for liga in q:
			ef._borrao.visible = liga
			for i in 45:
				var ini := Time.get_ticks_usec()
				await get_tree().process_frame
				if i >= 5:
					q[liga].append((Time.get_ticks_usec() - ini) / 1000.0)
	for liga in q:
		q[liga].sort()
		print("MEDE borrao %s mediana %.2f ms p95 %.2f, %d quadros, %s" % ["com" if liga else "sem", q[liga][q[liga].size() / 2], q[liga][int(q[liga].size() * 0.95)], q[liga].size(), get_window().size])

func _mede() -> void:
	_capa.visible = false
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	await _vai(CLAREIRA)
	_veste("dude", [106, 112, 110])
	player.get_node("Camera2D").corta()
	for i in 10:
		var e := _bicho(["goblin", "ogre", "skeleton"][i % 3], Vector2.from_angle(TAU * i / 10.0) * 60.0, 60.0, true)
		e.attack_damage = 0.2
	for i in 60: await get_tree().process_frame
	var q: PackedFloat64Array = []
	var ini := Time.get_ticks_usec()
	var ult := ini
	var prox := 0.0
	var k := 0
	while Time.get_ticks_usec() - ini < 15_000_000:
		await get_tree().process_frame
		var agora := Time.get_ticks_usec()
		q.append((agora - ult) / 1000.0)
		ult = agora
		player.health = player.max_health
		player.stamina_percentage = 100.0
		if agora / 1e6 > prox and not player.is_attacking and not player.is_noc:
			prox = agora / 1e6 + 0.45
			k += 1
			if k % 5 == 0:
				player.can_dodge = true
				player._dodge(Vector2.from_angle(k))
			elif k % 5 == 2:
				player._cast_fireball(Vector2.from_angle(k * 1.3), 0.6, false)
			else:
				_golpe(Vector2.from_angle(k * 0.9))
	q.sort()
	var soma := 0.0
	for x in q: soma += x
	var trancos := Array(q).filter(func(x): return x > 30.0)
	print("MEDE quadros %d mediana %.2f ms p95 %.2f p99 %.2f | sem trancos: media %.2f | trancos>30ms %d (%.0f ms) | nós %d" % [q.size(),
		q[q.size() / 2], q[int(q.size() * 0.95)], q[int(q.size() * 0.99)],
		(soma - trancos.reduce(func(a, b): return a + b, 0.0)) / (q.size() - trancos.size()), trancos.size(),
		trancos.reduce(func(a, b): return a + b, 0.0), Performance.get_monitor(Performance.OBJECT_NODE_COUNT)])
