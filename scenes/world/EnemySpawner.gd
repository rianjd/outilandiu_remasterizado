extends Node
# Substitui spawnEnemy()/checkEnemies() de world.js. O que nasce em cada bioma, a que horas, em que
# grupo e quantos vivem por perto: data/world/criaturas.json (EnemyConfig). Animal nasce e some em
# bando (scripts/world/Bando.gd); os de fazenda têm lugar e dono: data/world/fazendas.json

const DESPAWN_DISTANCE := 2000.0
const SPAWN_MIN_DISTANCE := 350.0
const VIEW_MARGIN := 96.0            # px além da borda da tela: nada nasce à vista
const SPAWN_MAX_DISTANCE := 1200.0
const SPAWN_INTERVAL := 5.0
const SAFE_MARGIN := 200.0           # px além do raio de cada vila/cidade do mapa
const RAIO_MISSAO := 200.0           # px em volta do NPC essencial fora da vila, e do lugar da missão onde ele está
const REVE_ZONAS := 1.0              # s entre duas conferências de onde eles estão

# Áreas seguras: nada solto do mundo nasce nem entra (Enemy.areas). Vilas e cidades (world.json
# "villages") e, por cima, os lugares de missão onde há NPC essencial agora.
var _safe: Array = []     # [[centro, raio x, raio y]]
var _missao: Array = []   # o mesmo, refeito por refaz_zonas

func _vilas() -> Array:
	if _safe.is_empty():
		var vs = GameData.world_manifest().get("villages", {})
		for id in vs:
			var v: Dictionary = vs[id]
			_safe.append([Vector2(v.center[0], v.center[1]), float(v.radius[0]) + SAFE_MARGIN, float(v.radius[1]) + SAFE_MARGIN])
		if _safe.is_empty():
			_safe.append([GameData.start_position(), 800.0, 700.0])
	return _safe

# Quanto p está dentro da área: menos de 1 = dentro
static func _quanto(p: Vector2, z: Array) -> float:
	return ((p - z[0]) / Vector2(z[1], z[2])).length_squared()

static func _em(p: Vector2, zonas: Array) -> bool:
	for z in zonas:
		if _quanto(p, z) < 1.0:
			return true
	return false

func is_safe(p: Vector2) -> bool:
	return _em(p, _missao) or _em(p, _vilas())

# px (aproximado) da beira da área até p; negativo = dentro
static func _ate_beira(p: Vector2, z: Array) -> float:
	return (sqrt(_quanto(p, z)) - 1.0) * minf(z[1], z[2])

# O meio da área de beira mais perto (ou em que p está mais fundo): é dali que a criatura se afasta
func centro_seguro(p: Vector2) -> Vector2:
	var zonas := _vilas() + _missao
	var melhor: Array = zonas[0]
	for z in zonas:
		if _ate_beira(p, z) < _ate_beira(p, melhor):
			melhor = z
	return melhor[0]

# Sai tudo do dado das missões ligadas e de onde o NPC está de fato: chegou, mudou ou foi embora.
# Um ator por quadro (achar 800 moradores custa): a lista velha vale até a nova ficar pronta
var _fila: Array = []     # [[missão, ator]] por olhar
var _nova: Array = []

func _pede_zonas() -> void:
	_fila = []
	_nova = []
	if world.quests != null and world.npc_manager.loaded:
		for qid in world.quests.pending_ids():
			for actor in QuestDB.get_quest(qid).get("actors", {}):
				_fila.append([qid, actor])
	if _fila.is_empty():
		_missao = []

func _olha_um() -> void:
	var um: Array = _fila.pop_back()
	var qs: QuestSystem = world.quests
	var onde: Vector2 = world.npc_manager.onde_essencial(qs.actor_id(um[0], um[1]))
	if onde != Vector2.INF and not _em(onde, _vilas()):
		_nova.append([onde, RAIO_MISSAO, RAIO_MISSAO])
		var lugares: Array = QuestDB.get_quest(um[0]).get("places", {}).keys() + GameData.quests.get(um[0], {}).get("places", {}).keys()
		for nome in lugares:
			var p := qs.place_pos(um[0], {"place": nome})
			if p != Vector2.INF and p.distance_to(onde) < RAIO_MISSAO:
				_nova.append([p, RAIO_MISSAO, RAIO_MISSAO])
	if _fila.is_empty():
		_missao = _nova

func refaz_zonas() -> void:      # tudo de uma vez
	_pede_zonas()
	while not _fila.is_empty():
		_olha_um()

func _process(_delta: float) -> void:
	if not _fila.is_empty():
		_olha_um()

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
	var reve := Timer.new()
	reve.wait_time = REVE_ZONAS
	reve.timeout.connect(func():      # com muitas missões a volta passa de 1 s: não recomeça no meio
		if _fila.is_empty():
			_pede_zonas())
	add_child(reve)
	reve.start()
	world.streamer.chunk_loaded.connect(func(_c, _l): _fazendas.call_deferred())
	world.streamer.chunk_unloaded.connect(func(_c, _l): _some_bandos.call_deferred())
	_fazendas.call_deferred()

# Os bandos que ficaram longe demais, ou em chão descarregado, somem inteiros. Devolve os que ficam
func _some_bandos() -> Array:
	var bandos := {}
	for e in get_tree().get_nodes_in_group("enemies"):
		if e.bando and not e.is_queued_for_deletion():
			bandos[e.bando] = true
	return bandos.keys().filter(func(b: Bando):
		if not b.vivos().any(func(e): return player.global_position.distance_to(e.global_position) > DESPAWN_DISTANCE or not world.is_area_loaded(e.global_position)):
			return true
		for e in b.bichos:
			e.queue_free()
		return false)

func _check_and_spawn() -> void:
	var enemies := get_tree().get_nodes_in_group("enemies")

	for enemy in enemies:
		# longe demais ou num chunk já descarregado (lá não há colisão)
		if enemy.bando == null and (player.global_position.distance_to(enemy.global_position) > DESPAWN_DISTANCE \
				or world.has_method("is_area_loaded") and not world.is_area_loaded(enemy.global_position)):
			enemy.queue_free()

	var lim: Dictionary = EnemyConfig.dados().limites
	var soltos := enemies.filter(func(e): return e.bando == null).size()
	if soltos < int(lim.criatura):
		_spawn_enemy(false, int(lim.criatura) - soltos)
	var selvagens := _some_bandos().filter(func(b): return b.casa.is_empty())
	var animais: int = selvagens.reduce(func(s, b): return s + b.vivos().size(), 0)
	if selvagens.size() < int(lim.bandos) and animais < int(lim.animal) and randf() < float(lim.chance):
		_spawn_enemy(true, int(lim.animal) - animais)
	_fazendas()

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
		var linhas := EnemyConfig.do_bioma(biome, world.day_night.hour, animal, world.streamer.water_depth(world_pos), world_pos)
		if linhas.is_empty():
			continue
		var l := EnemyConfig.sorteia(linhas)
		var g: Array = l.get("grupo", [1, 1])
		if animal:
			var n := mini(randi_range(int(g[0]), int(g[1])), cabe)
			if n >= int(g[0]) and serve(EnemyConfig.for_type(l.tipo), world_pos) and nasce_bando(l.tipo, world_pos, n, view, int(g[0])):
				return
			continue
		if not world.is_walkable(world_pos):
			continue
		var onde := world_pos
		var base := EnemyConfig.nivel_em(world_pos)
		for i in mini(randi_range(int(g[0]), int(g[1])), cabe):
			if world.is_walkable(onde) and not view.has_point(onde) and not is_safe(onde):
				var um := EnemyConfig.nova(l.tipo)
				um.nivel = EnemyConfig.nivel_junto(base, world_pos)
				um.areas = self
				_poe(um, onde)
			onde = _no_tile(world_pos + Vector2.from_angle(randf() * TAU) * randf_range(28.0, 60.0))
		return

# Este lugar é o do bicho? Fora de estrada, na distância certa da água e do mato
func serve(c: Dictionary, p: Vector2) -> bool:
	var fundo: float = world.streamer.water_depth(p)
	var agua: Array = c.get("lugar", {}).get("agua", [0.0, INF])
	if fundo < float(agua[0]) or fundo > float(agua[1]) or fundo >= 0.0 and not world.is_walkable(p) or na_estrada(p):
		return false
	var mata := float(c.get("lugar", {}).get("mata", 0.0))
	return mata == 0.0 or world.streamer.tree_near(p, mata)

# Perto do meio de uma estrada do mapa (world.json roads)
const ESTRADA := 40.0
var _estradas := {}              # quadrado de 128 px -> [pontos]

func na_estrada(p: Vector2) -> bool:
	if _estradas.is_empty():
		_estradas[Vector2i.MAX] = []
		for r in GameData.world_manifest().get("roads", []):
			for q in r.pts:
				var v := Vector2(q[0], q[1])
				_estradas.get_or_add(Vector2i((v / 128.0).floor()), []).append(v)
	for y in [-ESTRADA, ESTRADA]:
		for x in [-ESTRADA, ESTRADA]:
			if _estradas.get(Vector2i(((p + Vector2(x, y)) / 128.0).floor()), []).any(func(v): return v.distance_to(p) < ESTRADA):
				return true
	return false

# n animais em volta de p; nascem ao menos `minimo` ou nenhum. null = não coube
func nasce_bando(tipo: String, p: Vector2, n: int, view := Rect2(), minimo := 1, casa := {}) -> Bando:
	var c := EnemyConfig.for_type(tipo)
	var raio := float(c.bando.raio)
	var folga := Bando.folga(c)
	var agua: Array = c.get("lugar", {}).get("agua", [0.0, INF])
	var postos := []
	for tenta in n * 14:
		var q := p if tenta == 0 else p + Vector2.from_angle(randf() * TAU) * sqrt(randf()) * raio
		var d: float = world.streamer.water_depth(q)
		if postos.size() < n and not view.has_point(q) and postos.all(func(o): return o.distance_to(q) > folga) and d >= float(agua[0]) \
				and (d < 0.0 or world.is_walkable(q)) and d <= float(c.get("margem", INF)) and (not casa.is_empty() or not is_safe(q) and not na_estrada(q) and world.biome_at(q) == world.biome_at(p)):
			postos.append(q)
	if postos.size() < minimo:
		return null
	var b := Bando.new(c, casa)
	var base := EnemyConfig.nivel_em(p)
	for q in postos:
		var e := EnemyConfig.nova(tipo)
		e.nivel = EnemyConfig.nivel_junto(base, p)
		e.areas = self if casa.is_empty() else null      # o de fazenda mora na vila
		b.entra(e)
		_poe(e, q)
	return b

# ─── Fazendas ────────────────────────────────────────────────────────────────
# Os bichos de cada vila vivem no pasto dela enquanto ele está carregado. Morto fica morto: um
# volta a cada RENOVA dias (GameData.fazendas).

const RENOVA := 3
var _de_fazenda := {}            # "vila:n" -> Bando

func _fazendas(cena := false) -> void:      # cena: tela nova, o pasto já vem cheio
	cena = cena or Transition.escuro()
	var vilas: Dictionary = EnemyConfig.fazendas()
	for v in vilas:
		for i in vilas[v].size():
			var f: Dictionary = vilas[v][i]
			var id := "%s:%d" % [v, i]
			if _de_fazenda.has(id) and not _de_fazenda[id].vivos().is_empty() or not world.is_area_loaded(Vector2(f.em[0], f.em[1])):
				continue
			_de_fazenda.erase(id)
			var n := quantos(id, f)
			if n > 0:
				var h: float = world.day_night.hour
				var p: Array = f.abrigo if h >= Bando.NOITE[0] or h < Bando.NOITE[1] else f.em
				var em := Vector2(p[0], p[1])
				var raio := float(EnemyConfig.for_type(f.tipo).bando.raio)
				if not cena and _view_rect().intersects(Rect2(em, Vector2.ZERO).grow(raio)):
					continue      # o rebanho nasce inteiro fora da vista, ou espera
				_de_fazenda[id] = nasce_bando(f.tipo, em, n, Rect2(), 1, f.merged({"id": id, "vila": v}))
				if _de_fazenda[id] == null:
					_de_fazenda.erase(id)

# Quantos vivem neste pasto hoje
func quantos(id: String, f: Dictionary) -> int:
	var cheio := int(f.n[0]) + absi(hash(id)) % (int(f.n[1]) - int(f.n[0]) + 1)
	var m: Dictionary = GameData.fazendas.get(id, {})
	return cheio - maxi(0, int(m.get("n", 0)) - (world.day_night.day_number() - int(m.get("dia", 0))) / RENOVA)

func _perdeu(e: Enemy, p: Vector2) -> void:
	var id: String = e.bando.casa.id
	var f := e.bando.casa
	var cheio := int(f.n[0]) + absi(hash(id)) % (int(f.n[1]) - int(f.n[0]) + 1)
	GameData.fazendas[id] = {"n": cheio - quantos(id, f) + 1, "dia": world.day_night.day_number()}
	get_tree().call_group("world_memory", "perdeu_bicho", str(f.vila), str(f.dono), e.enemy_type, e.killed_by_player, p)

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
	enemy.died.connect(world._on_enemy_died)
	enemy.died.connect(func(p, _i):
		var qd := {"type": kind, "tag": str(enemy.get_meta("quest_tag", "")), "pos": p,
			"boss": bool(enemy.cfg.get("boss", false)) or enemy.has_meta("quest_boss"), "by_player": enemy.killed_by_player}
		get_tree().call_group("quest_system", "on_event", "kill", qd))
	if animal:
		enemy.died.connect(func(p, _i):
			if enemy.bando and not enemy.bando.casa.is_empty():
				_perdeu(enemy, p)
			elif enemy.killed_by_player:
				_cacou(kind, p, {"nivel": enemy.nivel, "nivel_quem": enemy.nivel_algoz}))
		return
	enemy.died.connect(func(p, _i):
		var data := {"enemy": kind, "nivel": enemy.nivel, "nivel_quem": enemy.nivel_algoz}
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
func _cacou(kind: String, p: Vector2, niveis := {}) -> void:
	var povo := EnemyConfig.terra_de_caca(p)
	if povo == "":
		PlayerLog.add("cacou", {"enemy": kind}.merged(niveis))
		return
	var vistas := GameData.world_log.filter(func(ev): return ev.type == "cacou" and ev.data.terra == povo and not ev.w.is_empty()).size()
	get_tree().call_group("world_memory", "record_event", "cacou", {"enemy": kind, "terra": povo, "vistas": vistas}.merged(niveis), p)

# Missões: cria um inimigo num ponto (chefe, emboscada). opts: tag, boss,
# hp_mult, dmg_mult, name. Fica de fora do limite de vivos.
func spawn_at(kind: String, pos: Vector2, opts: Dictionary = {}) -> Enemy:
	var enemy := EnemyConfig.nova(kind)
	if opts.has("nivel"):           # o dado da missão; sem ele, o do lugar
		enemy.nivel = clampi(int(opts.nivel), 1, int(EnemyConfig.regra_nivel().max))
	elif world.is_in_interior():    # lá dentro vale o lugar da porta, não o canto do mapa onde o interior é montado
		enemy.nivel = EnemyConfig.nivel_em(world.outside_position(), 0.5)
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
