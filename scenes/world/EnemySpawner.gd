extends Node
# Substitui spawnEnemy()/checkEnemies() de world.js

const MAX_ENEMIES := 6
const DESPAWN_DISTANCE := 2000.0
const SPAWN_MIN_DISTANCE := 350.0
const VIEW_MARGIN := 96.0            # px além da borda da tela: nada nasce à vista
const SPAWN_MAX_DISTANCE := 1200.0
const SPAWN_INTERVAL := 5.0
const SAFE_MARGIN := 200.0           # px além do raio de cada vila/cidade do mapa

const OGRE := preload("res://scenes/enemies/Ogre.tscn")
const WOLF := preload("res://scenes/enemies/Wolf.tscn")
const SKELETON := preload("res://scenes/enemies/Skeleton.tscn")
const GOBLIN := preload("res://scenes/enemies/Goblin.tscn")
const GOBLIN_CHIEF := preload("res://scenes/enemies/GoblinChief.tscn")
# bioma -> inimigos possíveis (sorteia um)
const ENEMY_SCENES := {
	"grass": [OGRE, GOBLIN], "forest": [GOBLIN, GOBLIN, OGRE], "meadow": [OGRE, GOBLIN], "darkwood": [OGRE, SKELETON, GOBLIN], "cursed": [SKELETON, SKELETON, OGRE],
	"hills": [GOBLIN, GOBLIN, GOBLIN_CHIEF, OGRE], "redland": [OGRE, GOBLIN, GOBLIN_CHIEF], "desert": [OGRE, SKELETON], "ash": [SKELETON, OGRE], "rock": [OGRE], "swamp": [OGRE, SKELETON],
	"snow": [WOLF],
}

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

	if enemies.size() < MAX_ENEMIES:
		_spawn_enemy()

# Retângulo do mundo que a câmera mostra, com margem
func _view_rect() -> Rect2:
	var vp := get_viewport()
	var r := vp.get_canvas_transform().affine_inverse() * vp.get_visible_rect()
	return r.grow(VIEW_MARGIN)

func _spawn_enemy() -> void:
	var view := _view_rect()
	for _attempt in range(30):
		var offset := Vector2.from_angle(randf() * TAU) * randf_range(SPAWN_MIN_DISTANCE, SPAWN_MAX_DISTANCE)
		var world_pos := player.global_position + offset

		var biome: String = world.biome_at(world_pos)
		if view.has_point(world_pos):
			continue                     # nunca nasce à vista do jogador
		if is_safe(world_pos):
			continue                     # não nascem monstros dentro das vilas
		if biome not in ENEMY_SCENES or not world.is_walkable(world_pos):
			continue

		var enemy: Enemy = (ENEMY_SCENES[biome] as Array).pick_random().instantiate()
		# Centraliza no tile
		enemy.position = (world_pos / 16.0).floor() * 16.0 + Vector2(8, 8)
		_wire(enemy)
		world.add_child(enemy)
		return

# Liga um inimigo novo ao mundo: drop, missões (kill com tipo/tag/posição) e matriz
func _wire(enemy: Enemy) -> void:
	enemy.player   = player
	enemy.add_to_group("enemies")
	enemy.died.connect(world._on_enemy_died)
	var kind := enemy.enemy_type
	enemy.died.connect(func(p, _i):
		var qd := {"type": kind, "tag": str(enemy.get_meta("quest_tag", "")), "pos": p,
			"boss": bool(enemy.cfg.get("boss", false)) or enemy.has_meta("quest_boss"), "by_player": enemy.killed_by_player}
		get_tree().call_group("quest_system", "on_event", "kill", qd))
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



# Missões: cria um inimigo num ponto (chefe, emboscada). opts: tag, boss,
# hp_mult, dmg_mult, name. Fica de fora do limite de MAX_ENEMIES.
func spawn_at(kind: String, pos: Vector2, opts: Dictionary = {}) -> Enemy:
	var sc: PackedScene = load(EnemyConfig.SCENES.get(kind, EnemyConfig.SCENES.ogre))
	var enemy: Enemy = sc.instantiate()
	enemy.position = pos
	if opts.has("tag"):
		enemy.set_meta("quest_tag", str(opts.tag))
	if bool(opts.get("boss", false)):
		enemy.set_meta("quest_boss", true)
	_wire(enemy)
	world.add_child(enemy)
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
