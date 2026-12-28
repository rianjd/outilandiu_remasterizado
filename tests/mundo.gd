extends Node
# Conferência do mundo gerado, com a física do jogador (rodar com --saves-dir):
#   ruinas   entra e anda até o meio de uma ruína de cada planta, e a parede segura
#   casas    empurra o jogador contra uma casa de cada modelo, pelos quatro lados
#   divisas  atravessa duas divisas de bioma pela estrada
#   ruas     moradores andam nas ruas de cada cidade sem ficar presos em nada
#   mapa     o mapa grande abre, desenha e fecha
#   mina     a missão sombras_mina do começo ao fim
#   QUAL=casas godot --headless --path . res://tests/Mundo.tscn -- --saves-dir=<pasta>
const STEP := 3.0
var world: Node2D
var mgr: NpcManager
var player: Player
var nav: NavService
var man: Dictionary

func _check(what: String, ok: bool, info = "") -> void:
	print("[OK]   " if ok else "[FAIL] ", what, "  ", info)

func _ready() -> void:
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		get_tree().quit(2); return
	_run.call_deferred()

func _run() -> void:
	world = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(world)
	for i in 5: await get_tree().process_frame
	mgr = world.npc_manager
	player = world.get_node("Player")
	player.take_damage_filter = func(_d): return false      # aqui se prova o mundo, não a luta: parado, ele morreria na mina
	nav = world.nav
	while not mgr.loaded: await get_tree().process_frame
	man = GameData.world_manifest()
	world.day_night.set_hour(10.0)
	var only := OS.get_environment("QUAL")
	for t in ["ruinas", "casas", "divisas", "ruas", "mapa", "mina"]:
		if only == "" or t in only.split(","):
			print("== ", t)
			await call("_" + t)
	print("FIM DO TESTE")
	get_tree().quit()

func _go(p: Vector2) -> void:
	player.global_position = p
	player.health = player.max_health
	world.streamer.update_now()
	nav._grid = null            # grade inteira de uma vez, como na entrada do jogo
	for i in 3:
		await get_tree().process_frame
		await get_tree().physics_frame

# em linha reta até encostar; devolve onde parou
func _push(dir: Vector2, steps: int) -> Vector2:
	for i in steps:
		if player.move_and_collide(dir * STEP):
			break
	return player.global_position

# pelo caminho do NavService, com o corpo do jogador
func _follow(to: Vector2) -> bool:
	var path := nav.path(player.global_position, to)
	if path.is_empty():
		return false
	for p in path:
		for i in 400:
			var d := p - player.global_position
			if d.length() < STEP * 1.5:
				break
			var hit := player.move_and_collide(d.limit_length(STEP))
			if hit:
				player.move_and_collide(hit.get_remainder().slide(hit.get_normal()))
	return player.global_position.distance_to(to) < 24.0

# O corpo do jogador liga o meio da ruína ao lado de fora? (enche de 4 em 4 px a partir do meio)
func _sai_andando(meio: Vector2, raio: float) -> bool:
	var visto := {Vector2i.ZERO: true}
	var fila: Array[Vector2i] = [Vector2i.ZERO]
	while not fila.is_empty():
		var k: Vector2i = fila.pop_back()
		if Vector2(k).length() * 4.0 > raio:
			return true
		for d: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			if not visto.has(k + d) and not player.test_move(Transform2D(0.0, meio + Vector2(k) * 4.0), Vector2(d) * 4.0):
				visto[k + d] = true
				fila.append(k + d)
	return false

func _ruinas() -> void:
	var seen := {}
	for poi in man.points:
		if poi.kind != "ruina" or seen.get(poi.planta, 0) >= 3:
			continue
		seen[poi.planta] = seen.get(poi.planta, 0) + 1
		var c := Vector2(poi.x, poi.y)
		await _go(c)
		var mid := nav.nearest_free(c)
		var solid: Array = PackSprite._meta("ruinas/" + poi.id).variants[poi.id].pegada
		var base := Vector2(man.amostra["ruinas/%s:%s" % [poi.id, poi.id]][0][0], man.amostra["ruinas/%s:%s" % [poi.id, poi.id]][0][1])
		var entra := _sai_andando(mid, float(poi.r))
		# contra as peças sólidas: não se entra em nenhuma
		var pass_through := 0
		var tried := 0
		for q in solid:
			var r := Rect2(base.x + q[0], base.y + q[1], q[2], q[3])
			for d: Vector2 in [Vector2.DOWN, Vector2.UP, Vector2.LEFT, Vector2.RIGHT]:
				var from: Vector2 = r.get_center() + Vector2(0, 3) + d * (r.size / 2.0 + Vector2(14, 11))
				player.global_position = from
				if not nav.walkable(from) or player.test_move(player.global_transform, Vector2.ZERO):
					continue
				tried += 1
				_push(-d, 12)
				pass_through += int(r.grow(-0.5).intersects(Rect2(player.global_position - Vector2(6, 6), Vector2(12, 6))))
		_check("ruína %s (%s): entra até o meio e a parede segura" % [poi.id, poi.planta], entra and pass_through == 0 and tried > 0,
			{"entra": entra, "atravessou": pass_through, "empurrões": tried, "sólidos": solid.size()})

func _casas() -> void:
	var seen := {}
	var bad := []
	var pushed := 0
	for vid in man.villages:
		for b in man.villages[vid].buildings:
			var key := str(b.v)
			if seen.has(vid + key):
				continue
			seen[vid + key] = true
			var base := Vector2(b.base[0], b.base[1])
			await _go(Vector2(b.door[0], b.door[1]) + Vector2(0, 14))
			var own: Array = world.streamer.chunk_objects(world.streamer.chunk_of(base)).filter(func(o):
				return o.kind == "house" and o.position.distance_to(base) < 1.0)
			if own.is_empty():
				bad.append([vid, b.id, "sem desenho"]); continue
			# a pegada medida (tools/world/pegada.py): empurra contra o contorno inteiro
			var partes: Array = PackSprite.pegada("%s:%s" % [own[0].s, own[0].v]).r.map(func(q): return Rect2(base.x + q[0], base.y + q[1], q[2], q[3]))
			var tudo: Rect2 = partes.reduce(func(a, q): return a.merge(q), partes[0])
			for r: Rect2 in [tudo]:
				for d in [Vector2.UP, Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT]:
					for k in [0.2, 0.5, 0.8]:
						var edge: Vector2 = r.position + r.size * (Vector2(k, 0.5) if d.x == 0 else Vector2(0.5, k)) - d * (r.size * 0.5 + Vector2(26, 26))
						if d.y == 0: edge.y = r.position.y + r.size.y * k
						else: edge.x = r.position.x + r.size.x * k
						if not nav.walkable(edge):
							continue
						player.global_position = edge
						pushed += 1
						var p := _push(d, int(maxf(r.size.x, r.size.y) / STEP) + 20)
						var corpo := Rect2(p - Vector2(6, 6), Vector2(12, 6))
						if partes.any(func(q): return q.grow(-0.5).intersects(corpo)):
							bad.append([vid, b.v, d, (p - base).round()])
	_check("casas: nenhuma se atravessa (%d modelos, %d empurrões)" % [seen.size(), pushed], bad.is_empty(), bad.slice(0, 12))

func _divisas() -> void:
	var done := 0
	for r in man.roads:
		if done == 2 or not r.main:
			continue
		for i in range(20, r.pts.size() - 20):
			var a := Vector2(r.pts[i][0], r.pts[i][1])
			var b := Vector2(r.pts[i + 1][0], r.pts[i + 1][1])
			if _region(a) == _region(b):
				continue
			var from := Vector2(r.pts[maxi(0, i - 12)][0], r.pts[maxi(0, i - 12)][1])
			var to := Vector2(r.pts[mini(r.pts.size() - 1, i + 12)][0], r.pts[mini(r.pts.size() - 1, i + 12)][1])
			await _go(nav.nearest_free(from) if nav.covers(from) else from)
			var seen := []
			var slow := 0.0
			var ok := true
			for k in range(maxi(0, i - 11), mini(r.pts.size(), i + 13)):
				var p := Vector2(r.pts[k][0], r.pts[k][1])
				for s in 900:
					var d := p - player.global_position
					if d.length() < 10.0:
						break
					var hit := player.move_and_collide(d.limit_length(STEP))
					if hit:
						player.move_and_collide(hit.get_remainder().slide(hit.get_normal()) + hit.get_normal().orthogonal() * 2.0)
					if s % 4 == 0:
						var t := Time.get_ticks_usec()
						await get_tree().process_frame
						slow = maxf(slow, (Time.get_ticks_usec() - t) / 1000.0)
				var bi: String = world.biome_at(player.global_position)
				if seen.is_empty() or seen[-1] != bi:
					seen.append(bi)
			ok = player.global_position.distance_to(to) < 40.0
			_check("divisa pela estrada %s-%s" % [r.a, r.b], ok and seen.size() >= 2, {"biomas": seen, "pior quadro ms": snappedf(slow, 0.1), "faltou px": player.global_position.distance_to(to)})
			done += 1
			break
	_check("divisas: duas atravessadas", done == 2, done)

func _region(p: Vector2) -> String:
	return str(WorldMemory.region_at(p).get("biome", ""))

func _ruas() -> void:
	for vid in mgr.villages:
		var c: Vector2 = mgr.villages[vid].center
		world.day_night.set_hour(10.0)
		await _go(nav.nearest_free(c) if nav.covers(c) else c)
		for i in 30:
			mgr.refresh_now()
			await get_tree().process_frame
		for g in get_tree().get_nodes_in_group("interactables").filter(func(x): return x is GiftSpot and x.vila == vid and nav.covers(x.position)):
			_check("lugar de presente de %s: dá para chegar" % vid, nav.nearest_free(g.position).distance_to(g.position) < GiftSpot.ALCANCE - 4.0, [g.nome, nav.nearest_free(g.position) - g.position])
		var was := {}
		for id in mgr.npcs:
			was[id] = mgr.npcs[id].global_position
		Engine.time_scale = 4.0
		var walked := {}
		var in_wall := {}
		for i in 420:
			await get_tree().process_frame
			for id in mgr.npcs:
				var n = mgr.npcs[id]
				if was.has(id) and not n.inside:
					walked[id] = walked.get(id, 0.0) + n.global_position.distance_to(was[id])
					was[id] = n.global_position
					if not world.is_walkable(n.global_position):
						in_wall[id] = in_wall.get(id, 0) + 1
		Engine.time_scale = 1.0
		var moved := walked.values().filter(func(d): return d > 32.0).size()
		_check("ruas de %s: moradores andam e ninguém fica na parede" % vid, moved > 0 and in_wall.values().all(func(k): return k < 60),
			{"na rua": walked.size(), "andaram": moved, "em parede": in_wall})

func _mapa() -> void:
	var m: WorldMap = world.find_children("*", "WorldMap", true, false)[0]
	if not m.has_map():
		player._set_inventory_count(ItemConfig.ID.MAPA, 1)
	var t := Time.get_ticks_msec()
	m.toggle()
	for i in 10: await get_tree().process_frame
	_check("mapa grande abre", m._open and m._tex != null, {"ms": Time.get_ticks_msec() - t, "prévia": m._tex_size, "mundo": m._world_size})
	m.toggle()
	await get_tree().process_frame
	_check("mapa grande fecha", not m._open)

# ─── missão da mina ──────────────────────────────────────────────────────────
const Q := "sombras_mina"
var qs: QuestSystem

func _node() -> String:
	return QuestRules.node(Q)

func _wait(cond: Callable, secs := 8.0) -> bool:
	var end := Time.get_ticks_msec() + int(secs * 1000.0)
	while not cond.call() and Time.get_ticks_msec() < end:
		await get_tree().process_frame
	return cond.call()

func _use(id: String) -> bool:
	var has := func(): return _find(id) != null
	if not await _wait(has, 3.0):
		return false
	var o: QuestInteract = _find(id)
	player.global_position = o.global_position + Vector2(0, 14)
	await get_tree().physics_frame
	if not o.can_interact(player):
		return false
	o.interact(player)
	if o.is_note():
		await get_tree().process_frame
		for v in get_tree().root.find_children("*", "NoteView", true, false):
			v.queue_free()
		get_tree().paused = false
	return await _wait(func(): return not is_instance_valid(o) or o.done(), 6.0)

func _find(id: String) -> QuestInteract:
	for o in get_tree().get_nodes_in_group("interactables"):
		if o is QuestInteract and str(o.spec.get("id", "")) == id:
			return o
	return null

func _talk(npc: String, topics: Array) -> void:
	var n: VillagerNpc = mgr.npcs[npc] if mgr.npcs.has(npc) else mgr.force_spawn(mgr.def_of(npc), player.global_position + Vector2(24, 0))
	for t in topics:
		mgr.run_topic(n, t)
		await get_tree().process_frame

func _enter(bid: String) -> bool:
	world.enter_building.call_deferred(bid)
	return await _wait(func(): return world.interior != null and not world._entering)

func _leave() -> void:
	world.exit_building.call_deferred()
	await _wait(func(): return world.interior == null and not world._entering)

# ponto fora de qualquer corpo parado (vale também dentro da mina)
func _free(p: Vector2) -> bool:
	var q := PhysicsPointQueryParameters2D.new()
	q.position = p
	q.collision_mask = ChunkStreamer.COLLISION_LAYER
	return player.get_world_2d().direct_space_state.intersect_point(q).filter(func(h): return h.collider is StaticBody2D).is_empty()

func _mina() -> void:
	qs = world.quests
	var mina := qs.place_pos(Q, {"place": "mina"})
	var mouth := Vector2(MineSite.meta().hole[0], MineSite.meta().hole[1])
	_check("mina: lugar da missão na boca da mina", mina.distance_to(mouth) < 120.0, [mina, mouth])
	await _go(mgr.villages.brasa.center)
	await _talk("brasa_brida", ["q_mina_chamada", "q_mina_brida_nada"])
	_check("mina 1: Brida ensina a luz e NÃO começa a missão", GameData.knows.has("luz_mina_velha") and qs.status(Q) == "none", [qs.status(Q), _node()])
	# a pé de Brasa até lá: pedaço a pedaço, pela grade em volta do jogador
	await _go(nav.nearest_free(mgr.villages.brasa.center))
	var got := false
	for k in 60:
		var d := mina - player.global_position
		if d.length() < 150.0:
			got = true; break
		var before := player.global_position
		var step := nav.nearest_free(player.global_position + d.limit_length(420.0))
		_follow(step)
		if player.global_position.distance_to(before) < 40.0:      # volta: tenta pelos lados
			for a in [0.8, -0.8, 1.5, -1.5]:
				if _follow(nav.nearest_free(player.global_position + d.rotated(a).limit_length(420.0))) and player.global_position.distance_to(before) > 40.0:
					break
		await _go(player.global_position)
	_check("mina: dá para ir a pé de Brasa", got, player.global_position.distance_to(mina))
	await _go(nav.nearest_free(mina + Vector2(0, 40)))
	_check("mina 2: chegar começa a missão em mina_encontrada", await _wait(func(): return _node() == "mina_encontrada"), _node())
	_check("mina 2b: examinar a porta leva a investigar_mina", await _use("porta_entrada") and await _wait(func(): return _node() == "investigar_mina"), _node())
	_check("mina 3: portão e bilhete", await _use("portao_trancado") and await _use("bilhete_mina"), QuestRules.state(Q).vars)
	await _go(mgr.villages.brasa.center)
	await _talk("brasa_tome", ["q_mina_tome", "q_mina_tome_ninguem", "q_mina_tome_passagem"])
	await _talk("brasa_osvaldo", ["q_mina_osvaldo", "q_mina_osvaldo_marcas", "q_mina_osvaldo_cargas"])
	_check("mina 4: conversas levam ao combate", await _wait(func(): return _node() == "combate_mina"), [_node(), QuestRules.state(Q).vars])
	await _go(nav.nearest_free(mina + Vector2(0, 40)))
	var opened := await _use("portao_mina")
	_check("mina 5: portão forçado", opened and MineSite.can_enter())
	_check("mina 6: entra na mina", await _enter(MineInterior.BID) and world.interior is MineInterior)
	await _wait(func(): return get_tree().get_nodes_in_group("enemies").size() > 0, 3.0)
	var foes := get_tree().get_nodes_in_group("enemies").size()
	# os guardas andam na planta: cada um chega perto do jogador, sem entrar na parede
	var from := {}
	for e in get_tree().get_nodes_in_group("enemies"):
		from[e] = e.global_position
	var near := {}
	var stuck := {}
	for spot: Vector2 in from.values():
		player.global_position = spot + Vector2(0, 60) if _free(spot + Vector2(0, 60)) else spot + Vector2(0, -60)
		player.health = player.max_health
		for i in 90:
			await get_tree().physics_frame
			for e in from:
				if is_instance_valid(e) and e.global_position.distance_to(from[e]) > 24.0:
					near[e] = true
				if is_instance_valid(e) and not _free(e.global_position):
					stuck[e] = stuck.get(e, 0) + 1
	_check("mina 6b: os guardas andam e não entram na parede", near.size() >= mini(5, from.size()) and stuck.values().all(func(k): return k < 30), {"guardas": from.size(), "andaram": near.size(), "na parede": stuck.values()})
	for t in 200:
		var es := get_tree().get_nodes_in_group("enemies").filter(func(e): return not e.is_queued_for_deletion() and e.health > 0)
		if es.is_empty(): break
		for e in es: e.take_damage(500.0, player)
		await get_tree().process_frame
	_check("mina 7: guardas da mina caem", foes >= 5, foes)
	_check("mina 8: livro-caixa", await _use("livro_caixa") and await _wait(func(): return _node() == "passagem_mina"), _node())
	_check("mina 9: corredor do fundo", await _use("corredor") and await _wait(func(): return _node() == "decidir_mina"), _node())
	await _leave()
	await _go(mgr.villages.brasa.center)
	await _talk("brasa_brida", ["q_mina_relato", "q_mina_relato_fazer", "q_mina_selar"])
	_check("mina 10: Brida manda fechar", _node() == "selar_mina", _node())
	await _go(nav.nearest_free(mina + Vector2(0, 40)))
	_check("mina 11: fecha a porta", await _use("selar_portao"))
	await _wait(func(): return qs.status(Q) == "done")
	_check("mina 12: missão termina e a mina fica fechada", qs.status(Q) == "done" and MineSite.is_sealed() and not MineSite.can_enter(), qs.status(Q))
