extends Node
# Substitui spawnEnemy()/checkEnemies() de world.js. O que nasce em cada bioma, a que horas, em que
# grupo e quantos vivem por perto: data/world/criaturas.json (EnemyConfig)

const DESPAWN_DISTANCE := 2000.0
const SPAWN_MIN_DISTANCE := 350.0
const VIEW_MARGIN := 96.0            # px além da borda da tela: nada nasce à vista
const SPAWN_MAX_DISTANCE := 1200.0
const SPAWN_INTERVAL := 5.0
const SAFE_MARGIN := 200.0           # px além do raio de cada vila/cidade do mapa

# vilas e cidades do mundo (world.json "villages"): sem monstros dentro
var _safe: Array = []     # [[centro, raio x, raio y]]

func _safe_zones() -> Array:
	if _safe.is_empty():
		var vs = GameData.world_manifest().get("villages", {})
		for id in vs:
			var v: Dictionary = vs[id]
			_safe.append([Vector2(v.center[0], v.center[1]), float(v.radius[0]) + SAFE_MARGIN, float(v.radius[1]) + SAFE_MARGIN])
		if _safe.is_empty():
			_safe.append([GameData.start_position(), 800.0, 700.0])
	return _safe

func is_safe(p: Vector2) -> bool:
	for z in _safe_zones():
		var d: Vector2 = (p - z[0]) / Vector2(z[1], z[2])
		if d.length_squared() < 1.0:
			return true
	return false

var player: Player
var world: Node2D
var spawn_timer: Timer

func setup(p: Player, _ground: TileMapLayer) -> void:
	player = p
	world  = get_parent()

	spawn_timer = Timer.new()
	spawn_timer.wait_time = SPAWN_INTERVAL
	spawn_timer.timeout.connect(_check_and_spawn)
	add_child(spawn_timer)
	spawn_timer.start()

func _check_and_spawn() -> void:
	var enemies := get_tree().get_nodes_in_group("enemies")

	for enemy in enemies:
		# longe demais ou num chunk já descarregado (lá não há colisão)
		if player.global_position.distance_to(enemy.global_position) > DESPAWN_DISTANCE \
				or (world.has_method("is_area_loaded") and not world.is_area_loaded(enemy.global_position)):
			enemy.queue_free()

	for qual in ["criatura", "animal"]:
		var vivos := enemies.filter(func(e): return bool(e.cfg.get("animal", false)) == (qual == "animal")).size()
		var cabe := int(EnemyConfig.dados().limites[qual]) - vivos
		if cabe > 0:
			_spawn_enemy(qual == "animal", cabe)

# Retângulo do mundo que a câmera mostra, com margem
func _view_rect() -> Rect2:
	var vp := get_viewport()
	var r := vp.get_canvas_transform().affine_inverse() * vp.get_visible_rect()
	return r.grow(VIEW_MARGIN)

func _spawn_enemy(animal := false, cabe := 1) -> void:
	var view := _view_rect()
	for _attempt in range(30):
		var offset := Vector2.from_angle(randf() * TAU) * randf_range(SPAWN_MIN_DISTANCE, SPAWN_MAX_DISTANCE)
		var world_pos := _no_tile(player.global_position + offset)

		var biome: String = world.biome_at(world_pos)
		if view.has_point(world_pos):
			continue                     # nunca nasce à vista do jogador
		if is_safe(world_pos):
			continue                     # não nascem monstros dentro das vilas
		var linhas := EnemyConfig.do_bioma(biome, world.day_night.hour, animal)
		if linhas.is_empty() or not world.is_walkable(world_pos):
			continue
		var l := EnemyConfig.sorteia(linhas)
		var g: Array = l.get("grupo", [1, 1])
		var onde := world_pos
		for i in mini(randi_range(int(g[0]), int(g[1])), cabe):
			if world.is_walkable(onde) and not view.has_point(onde) and not is_safe(onde):
				_poe(EnemyConfig.nova(l.tipo), onde)
			onde = _no_tile(world_pos + Vector2.from_angle(randf() * TAU) * randf_range(28.0, 60.0))
		return

# O meio do tile deste ponto
func _no_tile(p: Vector2) -> Vector2:
	return (p / 16.0).floor() * 16.0 + Vector2(8, 8)

func _poe(enemy: Enemy, pos: Vector2) -> void:
	enemy.position = pos
	_wire(enemy)
	world.add_child(enemy)

# Liga um inimigo novo ao mundo: drop, missões (kill com tipo/tag/posição) e matriz
func _wire(enemy: Enemy) -> void:
	enemy.player   = player
	enemy.add_to_group("enemies")
	var kind := enemy.enemy_type
	var animal := EnemyConfig.animal(kind)
	enemy.died.connect(world.spawn_drop if animal else world._on_enemy_died)      # bicho não carrega equipamento
	enemy.died.connect(func(p, _i):
		var qd := {"type": kind, "tag": str(enemy.get_meta("quest_tag", "")), "pos": p,
			"boss": bool(enemy.cfg.get("boss", false)) or enemy.has_meta("quest_boss"), "by_player": enemy.killed_by_player}
		get_tree().call_group("quest_system", "on_event", "kill", qd))
	if animal:
		enemy.died.connect(func(p, _i):
			if enemy.killed_by_player:
				_cacou(kind, p))
		return
	enemy.died.connect(func(p, _i):
		var data := {"enemy": kind}
		if bool(enemy.cfg.get("boss", false)) or enemy.has_meta("quest_boss"):
			data["boss"] = true
		if enemy.has_meta("quest_tag"):
			data["tag"] = str(enemy.get_meta("quest_tag"))
		if not enemy.killed_by_player:
			data["by"] = "guard"
		var event_type := "boss_kill" if bool(data.get("boss", false)) and enemy.killed_by_player else "kill"
		get_tree().call_group("world_memory", "record_event", event_type, data, p))

# Caçar é do diário do jogador. Só vira notícia em terra de quem se importa (criaturas.json: caca),
# e só sabe quem viu: a reação é a de relacoes.json (gatilho cacou), e `vistas` = quantas vezes
# já o viram caçar ali nesta vida.
func _cacou(kind: String, p: Vector2) -> void:
	var povo := EnemyConfig.terra_de_caca(p)
	if povo == "":
		PlayerLog.add("cacou", {"enemy": kind})
		return
	var vistas := GameData.world_log.filter(func(ev): return ev.type == "cacou" and ev.data.terra == povo and not ev.w.is_empty()).size()
	get_tree().call_group("world_memory", "record_event", "cacou", {"enemy": kind, "terra": povo, "vistas": vistas}, p)

# Missões: cria um inimigo num ponto (chefe, emboscada). opts: tag, boss,
# hp_mult, dmg_mult, name. Fica de fora do limite de vivos.
func spawn_at(kind: String, pos: Vector2, opts: Dictionary = {}) -> Enemy:
	var enemy := EnemyConfig.nova(kind)
	if opts.has("tag"):
		enemy.set_meta("quest_tag", str(opts.tag))
	if bool(opts.get("boss", false)):
		enemy.set_meta("quest_boss", true)
	_poe(enemy, pos)
	var hm := float(opts.get("hp_mult", 1.0))
	if hm != 1.0:
		enemy.max_health *= hm
		enemy.health = enemy.max_health
		if enemy.get("health_bar"):
			enemy.health_bar.max_value = enemy.max_health
			enemy.health_bar.value = enemy.health
	var dm := float(opts.get("dmg_mult", 1.0))
	if dm != 1.0:
		enemy.attack_damage *= dm
	if opts.has("scale"):
		enemy.scale = Vector2.ONE * float(opts.scale)
	return enemy
