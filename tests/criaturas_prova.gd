extends Node
# Filma as criaturas no jogo de verdade (tests/criaturas_prova.py monta o GIF). env QUAIS: tomadas
# separadas por vírgula; SAIDA: pasta dos quadros.

const REC := Vector2i(560, 350)
const TOMADAS := {
	"javali": ["grass", 9.0], "escorpiao": ["desert", 7.5], "sapo": ["swamp", 8.0],
	"salamandra": ["ash", 8.0], "urso": ["forest", 9.2], "animais": ["meadow", 6.5], "caca": ["sangue", 5.5],
	"aranha": ["darkwood", 7.8], "morcego": ["cursed", 8.0], "caranguejo": ["desert", 9.0], "jacare": ["swamp", 8.6], "besouro": ["ash", 8.4],
	"animais2": ["swamp", 9.0],
	"rebanho": ["fazenda", 7.0], "cabras": ["hills", 13.0], "galinhas": ["fazenda", 7.5], "margem": ["margem", 10.0], "matilha": ["forest", 14.0]}

var world: Node2D
var player: Player
var n := 0
var _passou := 0.0
var _b: Array = []

func _ready() -> void:
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		get_tree().quit(2)
		return
	_run.call_deferred()

func _run() -> void:
	seed(5)
	world = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(world)
	get_tree().root.set_disable_input(true)      # quem estiver digitando na máquina não mexe na cena
	player = world.get_node("Player")
	while not world.npc_manager.loaded:
		await get_tree().process_frame
	world.enemy_spawner.spawn_timer.stop()
	world.day_night.freeze_hour = 11.0
	world.day_night.set_hour(11.0)
	await get_tree().create_timer(9.0).timeout       # o "bem-vindo" some
	var quais := OS.get_environment("QUAIS").split(",", false)
	for nome in (quais if not quais.is_empty() else PackedStringArray(TOMADAS.keys())):
		await _filma(nome)
	get_tree().quit()

# Campo aberto deste bioma, o mais perto do ponto da região
func _campo(bioma: String) -> Vector2:
	var melhor := Vector2.INF
	var menos := INF
	for r in GameData.world_manifest().regions:
		if r.biome != bioma:
			continue
		for longe in [0, 1200, 2400, 3600]:
			for a in (1 if longe == 0 else 8):
				var m: Vector2 = Vector2(r.at[0], r.at[1]) + Vector2.from_angle(a * TAU / 8.0) * longe
				player.global_position = m
				world.streamer.update_now()
				for i in 3: await get_tree().process_frame
				for y0 in range(-480, 481, 48):
					for x0 in range(-600, 601, 48):
						var c: Vector2 = m + Vector2(x0, y0)
						if not world.enemy_spawner.is_safe(c) and world.biome_at(c) == bioma and _livre(c):
							var t := _tampa(c)
							if t < 1.0:
								return c
							if t < menos:
								menos = t
								melhor = c
	print("campo ", bioma, " tampado ", int(menos))
	return melhor

# Quanto as copas de quem fica na frente cobrem o meio da cena (px²)
func _tampa(c: Vector2) -> float:
	var meio := Rect2(c - Vector2(190, 75), Vector2(380, 130))
	var soma := 0.0
	for t in get_tree().get_nodes_in_group("trees"):
		if t.global_position.y > c.y - 60.0 and absf(t.global_position.x - c.x) < 400.0:
			soma += (t.sprite.global_transform * t.sprite.get_rect()).intersection(meio).get_area()
	return soma

func _livre(c: Vector2) -> bool:
	for y in range(-72, 73, 16):
		for x in range(-168, 169, 16):
			if not world.is_walkable(c + Vector2(x, y)):
				return false
	return true

func _vai(p: Vector2) -> void:
	player.global_position = p
	world.streamer.update_now()
	for i in 40:
		world.npc_manager.refresh_now()
		await get_tree().process_frame
	player.get_node("Camera2D").corta()

func _filma(nome: String) -> void:
	var t: Array = TOMADAS[nome]
	seed(hash(nome))      # cada tomada sai igual sozinha ou no meio das outras
	var onde: Vector2 = world.npc_manager.villages.sangue.center + Vector2(0, 150) if t[0] == "sangue" else (_pasto(nome) if t[0] == "fazenda" else (await _beira() if t[0] == "margem" else await _campo(t[0])))
	if onde == Vector2.INF:
		print("sem campo para ", nome)
		return
	await _vai(onde + (Vector2(0, 330) if nome in DE_FORA else Vector2.ZERO))
	if nome in DE_FORA:              # o jogador fica fora do quadro: a câmera é da cena
		_foco = Camera2D.new()
		_foco.zoom = Vector2(2, 2)
		_foco.position = onde
		world.add_child(_foco)
		_foco.make_current()
		await get_tree().process_frame
	player.health = player.max_health
	player.can_dodge = true
	player.stamina_percentage = 100.0
	call("_" + nome, onde)
	var foi := 0.0
	var prox := 0.0
	print("TOMADA ", nome, " ", n)
	while foi < float(t[1]):
		await get_tree().process_frame
		foi += get_process_delta_time()
		if _foco and _segue and not _segue.vivos().is_empty():
			var olha := _segue._centro(_segue.vivos())
			if is_instance_valid(_segue.presa):      # a caçada: entre a matilha e a presa
				olha = olha.lerp(_segue.presa.global_position, 0.6)
			_foco.position = _foco.position.lerp(olha, get_process_delta_time() * 2.2)
		if foi >= prox:
			prox += 0.05
			await RenderingServer.frame_post_draw
			var im := get_viewport().get_texture().get_image()
			im.get_region(Rect2i((im.get_size() - REC) / 2 - Vector2i(0, 10), REC)).save_png("%s/q_%05d.png" % [OS.get_environment("SAIDA"), n])
			n += 1
	if _foco:
		player.get_node("Camera2D").make_current()
		_foco.queue_free()
		_foco = null
		_segue = null
	for e in _b:
		if is_instance_valid(e):
			e.queue_free()
	_b.clear()
	player.estados.limpa()
	for a in ["move_left", "move_right", "move_up", "move_down"]:
		Input.action_release(a)

func _cria(tipo: String, onde: Vector2, espera := 0.6) -> Enemy:
	var e: Enemy = world.enemy_spawner.spawn_at(tipo, onde)
	e.especial_left = espera
	_b.append(e)
	return e

func _em(s: float, f: Callable) -> void:
	get_tree().create_timer(s).timeout.connect(f)

func _tecla(a: String, s: float) -> void:
	Input.action_press(a)
	_em(s, func(): Input.action_release(a))

func _bate(e, v := 0) -> void:
	if is_instance_valid(e) and not e.is_dead and not player.estados.parado():
		var d: Vector2 = player.global_position.direction_to(e.global_position)
		player._face_now(d)
		player._sword_attack(d)

func _mata(e: Enemy, de: float, ate: float) -> void:
	var s := de
	while s < ate:
		_em(s, func(): _bate(e))
		s += 0.55

# A primeira investida passa ao lado; a segunda pega
func _javali(c: Vector2) -> void:
	var e := _cria("javali", c + Vector2(-150, 0), 0.4)
	_em(1.6, func(): _tecla("move_down", 0.75))
	_em(3.4, func(): e.especial_left = 0.0)
	_mata(e, 6.2, 9.0)

func _escorpiao(c: Vector2) -> void:
	var e := _cria("escorpiao", c + Vector2(120, 10), 3.2)
	_mata(e, 5.4, 7.5)

func _sapo(c: Vector2) -> void:
	var e := _cria("sapo", c + Vector2(150, -20), 0.9)
	_em(3.2, func(): _tecla("move_left", 1.2))
	_mata(e, 5.4, 8.0)

func _salamandra(c: Vector2) -> void:
	var e := _cria("salamandra", c + Vector2(140, 20), 0.7)
	_mata(e, 5.2, 8.0)

func _urso(c: Vector2) -> void:
	var e := _cria("urso", c + Vector2(-130, 0), 0.6)
	e.health = 30.0
	_mata(e, 5.0, 8.0)

func _animais(c: Vector2) -> void:
	for d in [Vector2(120, -30), Vector2(150, 10), Vector2(135, 45)]:
		_cria("javali_comum", c + d)
	_cria("urso_comum", c + Vector2(-125, -20))
	_em(1.0, func(): _tecla("move_right", 1.3))

func _caca(c: Vector2) -> void:
	var mgr: NpcManager = world.npc_manager
	var d: NpcDef = mgr.living("sangue").filter(func(x): return x.species == "ferano" and x.role == "villager" and not mgr.npcs.has(x.id))[0]
	var v := mgr.force_spawn(d, c + Vector2(-60, 10))
	v.direction = "right"
	var e := _cria("javali_comum", c + Vector2(24, 4))
	e.health = 1.0
	e.set_physics_process(false)          # não viu ninguém ainda
	_em(0.5, func(): _bate(e))

# Lote 2: chega andando, usa o especial no tempo pedido, bate e cai aos `morre` segundos
func _lote2(tipo: String, onde: Vector2, especial_em: float, morre: float) -> void:
	var e := _cria(tipo, onde, 99.0)
	_em(especial_em, func(): e.especial_left = 0.0)
	_em(morre - 1.2, func(): _bate(e))
	_em(morre, func():
		_bate(e)
		e.take_damage(9999.0, player))

func _aranha(c: Vector2) -> void:
	_lote2("aranha", c + Vector2(150, -10), 0.5, 6.4)

func _morcego(c: Vector2) -> void:
	_lote2("morcego", c + Vector2(-190, -20), 2.6, 6.0)

func _caranguejo(c: Vector2) -> void:
	_lote2("caranguejo", c + Vector2(180, 0), 4.2, 7.3)

func _jacare(c: Vector2) -> void:
	_lote2("jacare", c + Vector2(-190, 0), 1.6, 7.2)

func _besouro(c: Vector2) -> void:
	_lote2("besouro", c + Vector2(170, 15), 3.0, 6.8)

# Os comuns avisam antes: o jogador chega perto do jacaré e do caranguejo
func _animais2(c: Vector2) -> void:
	var j := _cria("jacare_comum", c + Vector2(-110, -5))
	_em(1.6, func(): _chega(j, 52.0))
	_mata(j, 3.6, 4.4)
	_em(4.5, func(): if is_instance_valid(j): j.take_damage(9999.0, player))
	# o caranguejo aparece ao lado: avisa, e só belisca quando ele chega em cima
	_em(5.0, func():
		var k := _cria("caranguejo_comum", player.global_position + Vector2(52, 14))
		_em(1.2, func(): _chega(k, 20.0))
		_mata(k, 2.8, 3.2)
		_em(3.3, func(): if is_instance_valid(k): k.take_damage(9999.0, player)))

# Anda até ficar a `perto` px do bicho
func _chega(e, perto: float) -> void:
	var teclas := {"move_left": Vector2.LEFT, "move_right": Vector2.RIGHT, "move_up": Vector2.UP, "move_down": Vector2.DOWN}
	var foi := 0.0
	while foi < 2.0 and is_instance_valid(e) and player.global_position.distance_to(e.global_position) > perto:
		var d: Vector2 = player.global_position.direction_to(e.global_position)
		for a in teclas:
			if d.dot(teclas[a]) > 0.4:
				Input.action_press(a)
			else:
				Input.action_release(a)
		await get_tree().process_frame
		foi += get_process_delta_time()
	for a in teclas:
		Input.action_release(a)

# ─── Bandos ──────────────────────────────────────────────────────────────────

const DE_FORA := ["cabras", "margem", "matilha", "rebanho", "galinhas"]
const VILA := "brisa"
var _foco: Camera2D
var _segue: Bando

func _hora(h: float) -> void:
	world.day_night.freeze_hour = h
	world.day_night.set_hour(h)

func _pasto(nome: String) -> Vector2:
	_hora(10.0)
	var tipo := "galinha" if nome == "galinhas" else "ovelha"
	var f: Dictionary = EnemyConfig.fazendas()[VILA].filter(func(x): return x.tipo == tipo)[0]
	return Vector2(f.em[0], f.em[1])

func _da_fazenda(tipo: String) -> Bando:
	world.enemy_spawner._fazendas()
	return world.enemy_spawner._de_fazenda.values().filter(func(b): return b.casa.tipo == tipo and b.casa.vila == VILA and not b.vivos().is_empty())[0]

# Margem aberta de rio ou lago, com terra livre de um lado
func _beira() -> Vector2:
	_hora(7.5)
	var melhor := Vector2.INF
	var menos := INF
	for r in GameData.world_manifest().regions:
		if not r.biome in ["meadow", "forest", "grass"]:
			continue
		for tenta in 700:
			var c: Vector2 = Vector2(r.at[0], r.at[1]) + Vector2.from_angle(randf() * TAU) * randf_range(300.0, 5000.0)
			var d: float = world.streamer.water_depth(c)
			if d < 1.0 or d > 2.0 or world.enemy_spawner.is_safe(c) or world.enemy_spawner.na_estrada(c):
				continue
			player.global_position = c + Vector2(0, 330)
			world.streamer.update_now()
			for i in 3: await get_tree().process_frame
			var livres := 0
			var molhados := 0
			for y in range(-96, 97, 24):
				for x in range(-168, 169, 24):
					livres += int(world.is_walkable(c + Vector2(x, y)))
					molhados += int(world.streamer.water_depth(c + Vector2(x, y)) < 0.0)
			var copa := _tampa(c) + _tampa(c + Vector2(190, -130)) + _tampa(c + Vector2(0, -220))      # aqui e para onde fogem
			if livres > 65 and molhados > 20 and copa < menos:
				melhor = c
				menos = copa
				if menos < 6000.0:
					return c
	return melhor

func _junta(tipo: String, c: Vector2, n: int) -> Bando:
	var b: Bando = world.enemy_spawner.nasce_bando(tipo, c, n)
	_b.append_array(b.bichos)
	b._fome = 999.0
	return b

func _rebanho(_c: Vector2) -> void:
	_segue = _da_fazenda("ovelha")
	_segue._muda = 2.0

func _cabras(c: Vector2) -> void:
	_hora(9.0)
	_segue = _junta("cabra", c, 6)
	_segue._muda = 1.2
	_em(7.5, func(): _segue._muda = 0.0)

func _galinhas(c: Vector2) -> void:
	var b := _da_fazenda("galinha")
	b._muda = 3.0
	player.global_position = c + Vector2(130, 45)
	_em(3.0, func():
		for e in b.vivos():
			await _chega(e, 8.0))

func _margem(c: Vector2) -> void:
	var bando := _junta("veado", c, 4)
	_em(1.1, func(): _segue = bando)
	for e in bando.vivos():
		e._faz = "come"
		e._faz_left = 5.0
	for raio in [165.0, 150.0, 180.0, 135.0]:      # o jacaré vem pela beira
		for i in 24:
			var p: Vector2 = c + Vector2.from_angle((i + 2) * TAU / 24.0) * raio
			var d: float = world.streamer.water_depth(p)
			if d > 0.3 and d < 2.0 and world.is_walkable(p):
				var j := _junta("jacare_comum", p, 1)
				j._fome = 0.6
				_foco.position = c.lerp(p, 0.5)      # começa com os dois no quadro
				return

func _matilha(c: Vector2) -> void:
	_hora(6.6)
	_segue = _junta("veado", c, 4)
	_segue.vivos()[1].vigor = 0.72
	var l := _junta("wolf", c + Vector2(-290, 20), 4)
	l._fome = 1.0
	_segue = l
