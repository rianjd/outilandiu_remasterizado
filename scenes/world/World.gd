extends Node2D
# Substitui world.js. Cada sistema é um nó filho; aqui só liga as peças
# e prepara as colisões do mapa importado do Tiled.

const TILE_SIZE := 16
# Mundo em chunks: continente de tools/world/gen_continent.py (GameData.WORLD_DIR).
# Teste/benchmark com outro mundo: -- --world-dir=<pasta>

@onready var player: Player       = $Player
@onready var hud: CanvasLayer     = $HUD
@onready var enemy_spawner: Node  = $EnemySpawner
@onready var npc_manager: Node    = $NpcManager
var quests: QuestSystem
@onready var day_night: Node      = $DayNightCycle
var tilemap_root: Node2D          # = streamer (nó "TileMap")
var streamer: ChunkStreamer
var nav: NavService               # caminhos (scripts/world/NavService.gd)
var tile_set: TileSet             # TileSet único de todos os chunks
var work_spots: Node2D
var _spot_nodes := {}             # chunk -> [ChoppableTree/FarmPlot]
var _spot_state := {}             # posição -> msec da derrubada / grow do canteiro
var _open_air: Node2D
var _loading_complete := false

signal loading_complete

func _ready() -> void:
	add_to_group("world")
	y_sort_enabled = true          # jogador, inimigos e objetos do mapa por profundidade
	_setup_tilemap()
	_open_air = Node2D.new()      # folhas soltas ao vento: seguem o jogador, só ao ar livre
	player.add_child(_open_air)
	AmbientFx.add_leaves(_open_air)
	if GameData.is_loaded:
		_setup()
	else:
		GameData.stats_loaded.connect(_setup, CONNECT_ONE_SHOT)

const AUTOSAVE_INTERVAL := 120.0

func _setup() -> void:
	GameData.in_game = true
	hud.connect_to_player(player)
	hud.connect_to_day_night(day_night)
	$PauseMenu.setup(player)
	enemy_spawner.setup(player, null)
	Transition.set_loading_message("Preparando moradores e caminhos...")
	npc_manager.setup(player)
	quests = QuestSystem.new()
	quests.name = "Quests"
	add_child(quests)
	quests.setup(self, player, npc_manager)
	npc_manager.quests = quests
	if _world_dir().contains("continent"):
		for def in MineSite.lista():
			var mine := MineSite.new()
			mine.name = "MineSite" if def.no == "mina" else "MineSite_%s" % def.no
			add_child(mine)
			move_child(mine, work_spots.get_index())       # chão da mina abaixo de quem anda
			mine.setup(str(def.id), work_spots, streamer.ground_material, quests, day_night.lights)
			var door := mine.make_door(self)
			if door:
				extra_buildings[door.building_id] = {"id": door.building_id, "door": door.position, "use": "mine"}
				add_child(door)
		_faz_interiores()
	var cenario := Cenario.new()
	cenario.name = "Cenario"
	add_child(cenario)
	cenario.setup(self, quests)
	var hints := PointHints.new()
	hints.name = "PointHints"
	hud.add_child(hints)
	hud.move_child(hints, 0)       # atrás das barras e dos botões
	hints.setup(self, player)
	Rebirth.poe_covas(self)
	Fenomeno.poe(self)
	var caption := Caption.new()
	caption.name = "Caption"
	hud.add_child(caption)
	caption.setup(player)
	var journal := QuestJournal.new()
	add_child(journal)
	journal.setup(quests)
	var director := WorldDirector.new()
	director.name = "WorldDirector"
	add_child(director)
	director.setup(self, npc_manager, player)
	var wmap := WorldMap.new()
	wmap.name = "WorldMap"
	add_child(wmap)
	wmap.setup(player, quests)
	var justice := Justice.new()
	justice.name = "Justice"
	add_child(justice)
	justice.setup(self, npc_manager, player)
	var portao := Portao.new()
	portao.name = "Portao"
	add_child(portao)
	portao.setup(self, npc_manager, player)
	var logger := ActivityLogger.new()
	logger.name = "ActivityLogger"
	add_child(logger)
	logger.setup(self, player, npc_manager, quests)
	var teclas := preload("res://scenes/ui/AvisoTeclas.gd").new()
	teclas.name = "AvisoTeclas"
	add_child(teclas)             # depois das telas: ouve a tecla antes delas
	teclas.setup(self, player)
	_luzes_das_duvidas()
	if npc_manager.ready_for_game:
		_finish_loading()
	else:
		npc_manager.assets_ready.connect(_finish_loading, CONNECT_ONE_SHOT)
	if DebugMenu.enabled():       # F1: menu de debug (só em build de debug)
		var dbg := DebugMenu.new()
		add_child(dbg)
		dbg.setup(self, player)

	SaveManager.saved.connect(func(_slot): hud.show_toast("Jogo salvo"))
	var autosave := Timer.new()
	autosave.wait_time = AUTOSAVE_INTERVAL
	autosave.timeout.connect(_autosave)
	add_child(autosave)
	autosave.start()

	if GameData.playtime < 1.0:
		hud.show_message("Bem-vindo, %s" % GameData.player_name, 2.5)
	Rebirth.chegada(player)

func is_loading_complete() -> bool:
	return _loading_complete

func _finish_loading() -> void:
	if _loading_complete:
		return
	_loading_complete = true
	loading_complete.emit()

func _autosave() -> void:
	if not player.is_dead:
		SaveManager.save_game(player)

func _exit_tree() -> void:
	GameData.in_game = false

# ─── Construções: portas e interior ──────────────────────────────────────────
# Cada construção (NpcManager.buildings) ganha uma BuildingDoor. Entrar: o
# jogador sobe para a porta sumindo, fade, e aparece no Interior (fora do
# mapa); o mundo fica escondido e pausado até sair pela soleira.

const DOOR_ANIM := 0.35
var interior: Interior
var _doors_made := false
var _door_return := Vector2.INF       # onde o jogador volta ao sair
var _paused_nodes: Array = []
var _cam_limits := []
var _entering := false
var extra_buildings := {}             # portas fora do NpcManager (boca da mina)

func _process(_delta: float) -> void:
	if not _doors_made and npc_manager.get("loaded") and not npc_manager.buildings.is_empty():
		_make_doors()

func _make_doors() -> void:
	_doors_made = true
	for b in npc_manager.buildings.values():
		var d := BuildingDoor.new()
		d.building_id = b.id
		d.use = str(b.get("use", "house"))
		d.shop = str(b.get("shop", ""))
		d.world = self
		d.position = b.door
		d.name = "Door_" + str(b.id)
		# rendido: só a porta da sede (onde o líder espera) abre
		var bid := str(b.id)
		d.lock = func() -> String:
			var j = get_tree().get_first_node_in_group("justice")
			if j and j.escorting() and j.hq_id() != bid:
				return "Os guardas não me deixam entrar aí."
			return ""
		add_child(d)

# Abre a porta da construção (sprite da casa carregada no chunk) por um tempo
func open_door(bid: String, seconds := 1.0) -> void:
	var b: Dictionary = npc_manager.buildings.get(bid, {})
	if b.is_empty():
		return
	var house := house_node(b.base)
	if house:
		house.open_door(seconds)

func house_node(base: Vector2) -> PackSprite:
	for c in work_spots.get_children():
		if c is PackSprite and c.has_door() and c.position.distance_to(base) < 2.0:
			return c
	return null

# posição "lá fora" (para o save): a porta, se estiver dentro
func outside_position() -> Vector2:
	return _door_return if interior and _door_return != Vector2.INF else player.global_position

# ─── Dormir ───────────────────────────────────────────────────────────────────
# Regra única (menu F1, cela, cama no futuro): não dorme com inimigo por perto;
# escurece, pula até a hora de acordar, recupera a vida e registra no PlayerLog
# ("sleep" com lugar e tag "dormiu"): o que aconteceu no mundo enquanto ele
# dormia continua valendo pelo dia (WorldMemory.knows conta dias). `at`: onde
# acorda (INF = onde estava).
const SLEEP_WAKE_HOUR := 6.0
const SLEEP_ENEMY_RANGE := 420.0
var _sleeping := false

func can_sleep() -> String:
	if _sleeping or _entering or player.is_dead:
		return "Agora não dá."
	for e in get_tree().get_nodes_in_group("enemies"):
		if is_instance_valid(e) and e.ameaca() and e.global_position.distance_to(player.global_position) < SLEEP_ENEMY_RANGE:
			return "Não dá pra dormir com inimigos por perto."
	return ""

func sleep(wake := SLEEP_WAKE_HOUR, msg := "Você dormiu até o amanhecer.", why := "rest", at := Vector2.INF) -> bool:
	var no := can_sleep()
	if no != "":
		get_tree().call_group("hud", "show_toast", no)
		return false
	_sleeping = true
	var from_day: int = day_night.day_number()
	var from_hour: float = day_night.hour
	await Transition.fade_out()
	day_night.advance_to_hour(wake)
	if at != Vector2.INF:
		player.global_position = at
	npc_manager.monta_cena()
	player.set("health", player.get("max_health"))
	PlayerLog.add("sleep", {"why": why, "from_day": from_day, "from_hour": from_hour,
		"hours": float(day_night.day_number() - from_day) * 24.0 + day_night.hour - from_hour,
		"tags": ["dormiu"]})
	await Transition.fade_in()
	get_tree().call_group("hud", "show_message", msg, 3.0)
	_sleeping = false
	return true

# Coisas vistas que brilham por si (data/world/descobertas.json: `luz` = tipo do NightLights,
# no ponto do `ver`). Só de noite, como toda luz do mapa.
func _luzes_das_duvidas() -> void:
	for c in Discovery.dados().curiosidade.values():
		if c.has("luz"):
			var n := Node2D.new()
			n.position = Vector2(c.ver.x, c.ver.y)
			add_child(n)
			day_night.lights.register_node(n, [[str(c.luz), Vector2.ZERO]])

# Interiores desenhados (data/world/interiores.json): portas lá fora e o que fica na rua.
# Só com a missão deles no jogo.
func _faz_interiores() -> void:
	var todos := JsonInterior.dados()
	for id in todos:
		var spec: Dictionary = todos[id]
		if not QuestDB.all().has(str(spec.missao)):
			continue
		var porta: Dictionary = spec.get("porta", todos.get(str(spec.get("acima", "")), {}).get("porta", {}))
		extra_buildings[id] = {"id": id, "door": Vector2(porta.x, porta.y), "use": spec.use, "village": spec.village, "comodos": spec}
		for e in ([spec.porta] if spec.has("porta") else []) + spec.get("entradas", []):
			var d := BuildingDoor.new()
			d.building_id = id
			d.world = self
			d.rotulo = str(e.rotulo)
			d.chega = str(e.get("chega", ""))
			d.quando = e.get("when", {})
			d.position = Vector2(e.x, e.y)
			d.name = "Door_%s_%s" % [id, d.chega]
			add_child(d)
		for f in spec.get("fora", []):
			_poe_fora(str(spec.arte), str(f.peca), Vector2(f.x, f.y))

# Peça de interior que fica na rua (o trenó), ordenada pela base, com colisão da base
func _poe_fora(arte: String, peca: String, at: Vector2) -> void:
	var sheet := str(JSON.parse_string(FileAccess.get_file_as_string(JsonInterior.DIR + arte + ".json")).sheet)
	for v in JSON.parse_string(FileAccess.get_file_as_string("res://" + sheet.replace(".png", ".json"))).variants:
		if v.id != peca:
			continue
		var s := Sprite2D.new()
		s.name = peca
		s.texture = load("res://" + sheet)
		s.centered = false
		s.region_enabled = true
		s.region_rect = Rect2(v.rect[0], v.rect[1], v.rect[2], v.rect[3])
		s.offset = -Vector2(v.base[0], v.base[1])
		s.position = at
		var body := StaticBody2D.new()
		var cs := CollisionShape2D.new()
		var sh := RectangleShape2D.new()
		sh.size = Vector2(v.foot[0], v.foot[1])
		cs.shape = sh
		cs.position.y = -sh.size.y / 2.0
		body.add_child(cs)
		s.add_child(body)
		work_spots.add_child(s)

func is_in_interior() -> bool:
	return interior != null

func enter_building(bid: String, chega := "") -> void:
	if interior or _entering or player.is_dead:
		return
	var b: Dictionary = npc_manager.buildings.get(bid, extra_buildings.get(bid, {}))
	if b.is_empty():
		return
	_entering = true
	_door_return = b.door
	open_door(bid, DOOR_ANIM + 0.6)
	Efeitos.toca(self, "porta", {"em": b.door, "dir": Vector2.DOWN})
	await get_tree().create_timer(0.15).timeout
	await _player_door_anim(Vector2(0, -12), false)
	await Transition.fade_out()
	var cam := player.get_node_or_null("Camera2D") as CameraJogador
	if cam:
		_cam_limits = [cam.limit_left, cam.limit_top, cam.limit_right, cam.limit_bottom]
	await _abre(b, chega)

# Leva o jogador a um ponto de um interior: da rua, pela porta; de outro interior, direto
func vai(bid: String, chega := "") -> void:
	if interior == null:
		await enter_building(bid, chega)
		return
	var b: Dictionary = extra_buildings.get(bid, {})
	if b.is_empty() or _entering or player.is_dead:
		return
	_entering = true
	await _player_door_anim(Vector2(0, -12), false)
	await Transition.fade_out()
	_door_return = b.door
	remove_child(interior)     # já: ao sair ele devolve o corpo do jogador à grade, antes de o outro pegá-lo
	interior.queue_free()
	await _abre(b, chega)

# Monta o interior (tela já escura) e põe o jogador nele
func _abre(b: Dictionary, chega: String) -> void:
	if b.has("comodos"):
		interior = JsonInterior.new(b, npc_manager)
		interior.chega = chega
	else:
		interior = MineInterior.new(b, npc_manager) if str(b.get("use", "")) == "mine" else Interior.new(b, npc_manager)
	add_child(interior)
	day_night.ambient_override = interior.ambient
	day_night.indoor_night = interior.night
	if streamer.is_in_group(ChunkStreamer.GROUP):
		_set_world_active(false)
	player.global_position = interior.entry + Vector2(0, 12)
	_frame_room()
	interior.comodo_changed.connect(_frame_room)
	var cam := player.get_node_or_null("Camera2D") as CameraJogador
	if cam:
		cam.corta()
	interior.exit_requested.connect(_sai, CONNECT_ONE_SHOT)
	Transition.fade_in()
	await _player_door_anim(Vector2(0, -12), true)
	interior.arm()
	_entering = false

# Pisou na saída: para o andar que o dado manda, senão para a rua
func _sai() -> void:
	var boca: Dictionary = interior.building.get("comodos", {}).get("boca", {})
	if boca.is_empty():
		exit_building()
	else:
		vai(str(boca.para), str(boca.chega))

# A câmera fica no cômodo do jogador: o que cabe na tela aparece inteiro e centralizado
func _frame_room() -> void:
	var cam := player.get_node_or_null("Camera2D") as CameraJogador
	if cam == null:
		return
	var room := interior.rect()
	var spare := ((cam.get_viewport_rect().size / cam.zoom - room.size) / 2.0).max(Vector2.ZERO)
	room = room.grow_individual(spare.x, spare.y, spare.x, spare.y)
	cam.limit_left = floori(room.position.x)
	cam.limit_top = floori(room.position.y)
	cam.limit_right = ceili(room.end.x)
	cam.limit_bottom = ceili(room.end.y)

func exit_building() -> void:
	if interior == null or _entering:
		return
	_entering = true
	await _player_door_anim(Vector2(0, 10), false)
	await Transition.fade_out()
	var interior_bid := str(interior.building.get("id", ""))
	larga_interior()
	var cam := player.get_node_or_null("Camera2D") as CameraJogador
	if cam and _cam_limits.size() == 4:
		cam.limit_left = _cam_limits[0]
		cam.limit_top = _cam_limits[1]
		cam.limit_right = _cam_limits[2]
		cam.limit_bottom = _cam_limits[3]
	player.global_position = _door_return - Vector2(0, 12)
	streamer.update_now()
	open_door(interior_bid, DOOR_ANIM + 0.6)
	_door_return = Vector2.INF
	if cam:
		cam.corta()
	npc_manager.monta_cena()      # a cena pronta antes de clarear
	Transition.fade_in()
	await _player_door_anim(Vector2(0, 12), true)
	_entering = false

# Desfaz o interior e acorda o mundo (saindo pela porta, ou quem morreu lá dentro)
func larga_interior() -> void:
	if interior == null:
		return
	remove_child(interior)      # já: quem está na sala é anotado agora, antes de a rua ser montada
	interior.queue_free()
	interior = null
	day_night.ambient_override = Color(0, 0, 0, 0)
	day_night.indoor_night = Color(0, 0, 0, 0)
	_set_world_active(true)

# Anda `move` em DOOR_ANIM segundos, sumindo (appear=false) ou aparecendo.
# O jogador fica sem controle durante a animação.
func _player_door_anim(move: Vector2, appear: bool) -> void:
	player.set_physics_process(false)
	player.velocity = Vector2.ZERO
	if player.has_method("_update_direction"):
		player._update_direction(move.normalized())
	if player.has_method("_play_anim") and player.has_method("_anim"):
		player._play_anim(player._anim("walk"))
	player.modulate.a = 0.0 if appear else 1.0
	player.z_index = 1     # entrando ou saindo, fica na frente da fachada, da moldura e da soleira
	var tw := create_tween().set_parallel(true)
	tw.tween_property(player, "global_position", player.global_position + move, DOOR_ANIM)
	tw.tween_property(player, "modulate:a", 1.0 if appear else 0.0, DOOR_ANIM)
	await tw.finished
	player.z_index = 0
	if appear:
		player.set_physics_process(true)

# Esconde e pausa o mundo lá fora (mapa, objetos, NPCs, inimigos, spawner)
func _set_world_active(on: bool) -> void:
	if not on:
		_paused_nodes = [streamer, work_spots, npc_manager, enemy_spawner, _open_air]
		var root = npc_manager.get("_npc_root")
		if root:
			_paused_nodes.append(root)
		for e in get_tree().get_nodes_in_group("enemies"):
			_paused_nodes.append(e)
		for c in get_children():
			if c is BuildingDoor:
				_paused_nodes.append(c)
		if npc_manager.dialogue and npc_manager.dialogue.is_open():
			npc_manager.dialogue.close()
		# balões são CanvasLayer: não somem com o mundo escondido
		SpeechBubble.hide_all_outside(interior)
	for n in _paused_nodes:
		if not is_instance_valid(n):
			continue
		n.process_mode = Node.PROCESS_MODE_INHERIT if on else Node.PROCESS_MODE_DISABLED
		if n is CanvasItem:
			n.visible = on
		if n is BuildingDoor:
			if on:
				n.add_to_group("interactables")
			else:
				n.remove_from_group("interactables")
	# sem o streamer no grupo, a água não "existe" lá dentro (Water.depth_at = terra)
	if on:
		streamer.add_to_group(ChunkStreamer.GROUP)
	else:
		streamer.remove_from_group(ChunkStreamer.GROUP)
	Water._cached = null
	if on:
		_paused_nodes = []

# ─── Mapa (streaming em chunks) ───────────────────────────────────────────────
# O mapa não é mais instanciado inteiro: tools/world/build_world.py fatia o
# .tmj em chunks de 32x32 tiles e o ChunkStreamer mantém só os que estão em
# volta do jogador. Árvores e canteiros nascem/somem junto com o chunk; o
# estado deles (derrubada, plantado) fica guardado aqui enquanto o chunk está fora.

func _world_dir() -> String:
	return GameData.world_dir()

func _setup_tilemap() -> void:
	work_spots = Node2D.new()
	work_spots.name = "WorkSpots"
	work_spots.y_sort_enabled = true
	streamer = ChunkStreamer.new()
	streamer.name = "TileMap"
	tilemap_root = streamer
	add_child(streamer)
	move_child(streamer, $CanvasModulate.get_index() + 1)  # abaixo do player
	add_child(work_spots)
	move_child(work_spots, streamer.get_index() + 1)
	# caminhos (grade única que segue os chunks): existe antes do 1º chunk,
	# porque as árvores do chunk avisam o NavService ao nascer
	nav = NavService.new()
	nav.name = "Nav"
	add_child(nav)
	streamer.chunk_loaded.connect(_on_chunk_loaded)
	streamer.chunk_unloaded.connect(_on_chunk_unloaded)
	if not streamer.setup(_world_dir(), player):
		return
	tile_set = streamer.tile_set
	player.position = streamer.open_spot(player.position)      # o mapa pode ter mudado desde o save
	nav.setup(streamer, player)
	# câmera presa ao tamanho do mundo (que agora pode ter dezenas de milhares de tiles)
	var cam := player.get_node_or_null("Camera2D") as CameraJogador
	if cam:
		cam.limit_right = streamer.world_size_px().x
		cam.limit_bottom = streamer.world_size_px().y

func _on_chunk_loaded(coord: Vector2i, layers: Dictionary) -> void:
	for layer in layers.values():
		day_night.register_light_sources_from_layer(layer)  # tochas/janelas acendem à noite
		AmbientFx.apply_to_layer(layer)                      # água e vento
	var nodes := []
	for o in streamer.chunk_objects(coord):
		var key := Vector2i(o.position.round())
		if o.kind == "tree":
			var tree := ChoppableTree.new()
			tree.variant = str(o.get("v", ChoppableTree.DEFAULT_VARIANT))
			tree.position = o.position
			work_spots.add_child(tree)
			var felled = _spot_state.get(key)
			if felled != null:
				tree.restore_felled((Time.get_ticks_msec() - int(felled)) / 1000.0)
			nodes.append(tree)
		elif o.kind == "house" or o.kind == "prop":
			var house := PackSprite.new()
			house.sheet_id = str(o.get("s", "houses" if o.kind == "house" else "props"))
			house.variant = str(o.get("v", ""))
			house.up = float(o.get("up", 0))
			house.position = o.position
			work_spots.add_child(house)
			if house.variant in Estrada.dados().fontes:
				house.add_to_group(WaterSpot.GRUPO)
			if house.variant in Batida.dados().pecas:
				house.add_to_group(Batida.GRUPO)
			if Tumulo.e_tumulo(house.variant):
				var t := Tumulo.new()
				t.mgr = npc_manager
				t.cruz = house.variant in Tumulo.dados().cruzes
				house.add_child(t)
			if day_night.lights and not house.lights().is_empty():
				day_night.lights.register_node(house, house.lights())   # janelas e postes à noite
			nodes.append(house)
		elif o.get("layer", "") == "Trabalho" and str(o.name).begins_with("farm") and o.props.has("index"):
			var plot := FarmPlot.new()
			plot.index = int(str(o.props.index))
			plot.position = o.position
			work_spots.add_child(plot)    # o estado vem do save (GameData.farm_plots)
			nodes.append(plot)
	if not nodes.is_empty():
		_spot_nodes[coord] = nodes

func _on_chunk_unloaded(coord: Vector2i, layers: Dictionary) -> void:
	for layer in layers.values():
		day_night.unregister_light_sources_from_layer(layer)
		AmbientFx.forget_layer(layer)
	for n in _spot_nodes.get(coord, []):
		if not is_instance_valid(n):
			continue
		var key := Vector2i(n.position.round())
		_spot_state.erase(key)
		if n is ChoppableTree and not n.is_standing():
			_spot_state[key] = n.felled_msec
		n.queue_free()
	_spot_nodes.erase(coord)

func biome_at(world_pos: Vector2) -> String:
	return streamer.biome_at(world_pos) if streamer and streamer.data else ""

func is_walkable(world_pos: Vector2) -> bool:
	return streamer != null and streamer.data != null and streamer.is_walkable(world_pos)

# Fora dos chunks carregados não há colisão: inimigos lá devem sumir
func is_area_loaded(world_pos: Vector2) -> bool:
	return streamer != null and streamer.data != null and streamer.is_loaded(world_pos)

# ─── Drops ────────────────────────────────────────────────────────────────────

# coisas: [[item, quantidade]] (Drops.cai)
func _on_enemy_died(drop_position: Vector2, coisas: Array) -> void:
	Drops.no_chao(self, drop_position, coisas)

func spawn_drop(pos: Vector2, item_id: Variant, qtd := 1) -> void:
	Drops.no_chao(self, pos, [[item_id, qtd]])
