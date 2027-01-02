extends Node
# Conferência da capital murada (rodar com --saves-dir): lojas de todo tipo
# atendem e vendem, todo tipo de item tem loja, muralha segura e portão deixa
# passar (jogador e NPC), feira com gente atendendo.
#   godot --headless --path . res://tests/Capital.tscn -- --saves-dir=<pasta>
const V := "tharion"
var world: Node2D
var mgr: NpcManager
var player: Player
var c: Vector2

func _check(what: String, ok: bool, info = "") -> void:
	print("[OK]   " if ok else "[FAIL] ", what, "  ", info)

func at(x: float, y: float) -> Vector2:      # tile a partir do centro -> px do mundo
	return c + Vector2(x, y) * 16.0

func _go(p: Vector2) -> void:
	player.global_position = p
	world.streamer.update_now()
	for i in 20: await get_tree().process_frame
	for i in 600:                         # a grade de caminhos chega depois do salto
		if world.nav.ready_at(p): break
		await get_tree().process_frame

# anda em linha reta com a física do jogador
var barrou := []      # último corpo que segurou o _walk: [quem, onde (tiles), "vai para", fim do caminho, luta, passo]

func _walk(from: Vector2, dir: Vector2, frames: int) -> Vector2:
	await _go(from)
	barrou = []
	for i in frames:
		var hit := player.move_and_collide(dir * 3.0)
		if hit:
			var o := hit.get_collider() as Node
			var npc := o.get_parent() as VillagerNpc
			var fim: Variant = (npc.mover.path[-1] - c) / 16.0 if npc and not npc.mover.path.is_empty() else null
			barrou = [npc.def.id if npc else o.name, (hit.get_position() - c) / 16.0, "vai para", fim,
				"luta" if npc and npc.fight_target else "", i]
		await get_tree().physics_frame
	return player.global_position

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
	while not mgr.loaded: await get_tree().process_frame
	c = mgr.villages[V].center
	world.day_night.set_hour(10.0)
	if OS.get_environment("SO") == "":
		await _shops()
		await _walls()
	await _npc_gate()
	print("FIM DO TESTE")
	get_tree().quit()

func _shops() -> void:
	var keepers := {}
	for d in mgr.villages[V].npcs:
		if d.shop != "":
			keepers[d.shop] = keepers.get(d.shop, []) + [d]
	var kinds := {}
	for b in mgr.buildings.values():
		if b.village == V and b.shop != "":
			kinds[b.shop] = true
			var ds: Array = keepers.get(b.shop, []).filter(func(d): return d.work_building == b.id)
			_check("loja %s (%s) tem quem atenda dentro" % [b.shop, b.id], ds.size() == 1 and ds[0].id in mgr.building_inside(b.id))
	var sold := {}
	for k in ShopConfig.SHOPS:
		for id in ShopConfig.SHOPS[k].sells:
			_check("preço de " + ItemConfig.item_name(id), ShopConfig.value(id, V) > 0) if not ShopConfig.VALUE.has(id) else null
			if kinds.has(k):
				var it: Dictionary = ItemConfig.ITEMS[id]
				sold[str(it.get("type", it.get("kind", it.get("slot", ""))))] = true
	for id in ItemConfig.ITEMS:
		var it: Dictionary = ItemConfig.ITEMS[id]
		var cat := str(it.get("type", it.get("kind", it.get("slot", ""))))
		if not sold.has(cat):
			_check("categoria sem loja: " + cat, false)
	_check("toda categoria de item tem loja", true, sold.keys())
	for k in kinds:
		var n: VillagerNpc = mgr._make_spawn(keepers[k][0])
		var id: int = mgr.shop_stock(n).keys()[0]
		player.money = 1000
		var had: int = player.item_count(id)
		var price := Relacoes.preco(mgr, n.def, id, true)
		mgr.run_topic(n, "trade")
		await get_tree().process_frame
		var opened: bool = mgr.shop != null and mgr.shop.is_open()
		var title: String = mgr.shop._title.text if opened else ""
		if opened:
			mgr.shop._trade(id, true)
			mgr.shop.close()
		_check("comprar em '%s'" % k, opened and player.item_count(id) == had + 1 and player.money == 1000 - price,
			[title, ItemConfig.item_name(id), price])
		n.queue_free()
	# feira: cada barraca com o seu comerciante no posto, ao alcance da conversa pela frente
	for k in keepers:
		for d in keepers[k]:
			if not d.stall:
				continue
			await _go(d.places.market[0] + Vector2(0, 60))
			for i in 10: mgr.refresh_now()
			var n: VillagerNpc = mgr.npcs[d.id] if mgr.npcs.has(d.id) else mgr._make_spawn(d)      # o próprio, se já está lá
			n.place_for_hour(10.0)
			var stop := await _walk(d.places.market[0] + Vector2(0, 60), Vector2.UP, 40)
			_check("barraca '%s': fala por cima do balcão" % k, not n.inside and n.can_interact(player),
				[n.global_position - d.places.market[0], n.global_position.distance_to(stop)])
			if not mgr.npcs.has(d.id):
				n.queue_free()

func _walls() -> void:
	# contra o muro: de dentro para fora, longe dos portões
	for t in [["sul", at(-30, 65), Vector2.DOWN, func(p): return p.y < at(0, 78).y + 16],
			["norte", at(-42, -80), Vector2.UP, func(p): return p.y > at(0, -99).y],
			["nordeste", at(80, -10), Vector2(1, -1).normalized(), func(p): return p.y > p.x - at(0, 0).x + at(0, -106).y],
			["miolo sul", at(20, 24), Vector2.DOWN, func(p): return p.y < at(0, 37).y],
			["miolo oeste, de fora", at(-84, -4), Vector2(1, 0), func(p): return p.x < at(-60, 0).x]]:
		var p := await _walk(t[1], t[2], 260)
		_check("muralha segura (%s)" % t[0], t[3].call(p), (p - c) / 16.0)
	for t in [["sul", at(-8.5, 60), 78], ["sudeste", at(39, 81), 100], ["oeste", at(-102, 24), 43], ["do rei", at(-8.5, 19), 35]]:
		var p := await _walk(t[1] + Vector2(8 if t[0] != "sul" and t[0] != "do rei" else 8, 0), Vector2.DOWN, 170)
		_check("portão atravessa (%s)" % t[0], p.y > at(0, t[2] + 1).y, [(p - c) / 16.0, barrou])
	# casas e prédios
	var hit := 0
	var n := 0
	for b in mgr.buildings.values():
		if b.village == V:
			n += 1
			var p := await _walk(b.door + Vector2(20, 6), Vector2.UP, 12)
			hit += int(p.y > b.base.y - 40)
	_check("casa não se atravessa pela frente", hit == n, [hit, n])

func _npc_gate() -> void:
	var d: NpcDef = mgr.villages[V].npcs.filter(func(x): return x.role == "villager")[0]
	for t in [["sul", at(-8, 58), at(-8, 83)], ["sudeste", at(39, 81), at(39, 105)], ["oeste", at(-102, 24), at(-102, 48)], ["do rei", at(-8, 20), at(-8, 41)]]:
		world.day_night.set_hour(8.0)     # longe da troca de turno, que muda o destino dele
		await _go(t[1] + Vector2(40, 0))
		var n: VillagerNpc = mgr._make_spawn(d)
		n.inside = false
		n.visible = true
		n.global_position = t[1]
		n.poe(t[1], t[2])
		var ok := not n._path.is_empty()
		var secs := 0.0
		var far := -INF              # o mais ao sul que chegou
		while ok and n.global_position.distance_to(t[2]) > 20.0 and secs < 90.0:
			await get_tree().process_frame
			secs += get_process_delta_time()
			far = maxf(far, (n.global_position.y - c.y) / 16.0)
			if n._goal != t[2]:          # a rotina trocou o destino no meio: o teste é o portão
				n.poe(n.global_position, t[2])
				ok = not n._path.is_empty()
		_check("NPC atravessa o portão %s" % t[0], ok and n.global_position.distance_to(t[2]) <= 20.0, [(n.global_position - c) / 16.0, secs, far, n.current_action(), n._goal,
			world.nav.near(n.global_position, 60.0).map(func(a): return [a.body.name, (a.pos() - n.global_position).round(), a.radius])])
		n.queue_free()
