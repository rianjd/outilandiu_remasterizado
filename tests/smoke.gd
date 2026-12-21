extends Node
# Teste de fumaça: carrega o World e verifica os sistemas principais.

# antes do World: o jogo liga só as missões de _ativas.json, o teste liga todas
func _enter_tree() -> void:
	QuestDB.reload_all(true)

func _ready() -> void:
	# O World tem autosave: nunca rodar contra os saves reais
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(2)
		return
	_run.call_deferred()
	get_tree().create_timer(40.0).timeout.connect(func(): print("TIMEOUT"); get_tree().quit(1))

func _check(label: String, ok, extra = "") -> void:
	print(("[OK]   " if bool(ok) else "[FAIL] ") + label + ("  " + str(extra) if str(extra) != "" else ""))

# Todo corpo (espécie × estágio × elemento) existe e resolve todas as ações
func _check_sprites() -> void:
	var ids: Array = []
	for t in EnemyConfig.ENEMIES:      # inimigo com vários visuais: "sprites"
		for sid in EnemyConfig.ENEMIES[t].get("sprites", [t]):
			ids.append(sid)
	for sp in SpeciesConfig.PLAYABLE:
		var els: Array = ElementConfig.all() if SpeciesConfig.rules(sp).body_by_element else ["fogo"]
		for st in range(1, SpeciesConfig.max_stage(sp) + 1):
			for el in els:
				for of in SpeciesConfig.outfits(sp):
					var bid := SpeciesConfig.body_id(sp, st, el, of)
					_check("roupa tem folha: %s %s" % [sp, of], of == "" or bid.ends_with("_" + of), bid)
					if not bid in ids:
						ids.append(bid)
	for id in ids:
		_check("sprite padronizado: " + id, SpriteLibrary.exists(id))
		var chr := SpriteLibrary.load_character(id)
		var missing := []
		for action in ["idle", "walk", "attack", "hurt"]:
			for dir in SpriteLibrary.DIR_NAMES:
				var a := SpriteLibrary.resolve(chr.frames, action, dir, "left" if dir == "left" else "right")
				if not chr.frames.has_animation(a) or (action in ["idle", "walk"] and not a.begins_with(action)):
					missing.append("%s_%s" % [action, dir])
		_check("  animações resolvem (%s)" % id, missing.is_empty(), missing)

# Peças: toda arte de item existe para quem pode usá-lo, e equipar muda camadas e atributos
func _check_gear(player: Player) -> void:
	var missing := []
	for id in ItemConfig.ITEMS:
		if not ItemConfig.is_equipment(id):
			continue
		if ItemConfig.is_held(id):           # tocha: sem folha no corpo
			if not ResourceLoader.exists(ItemConfig.get_icon(id)):
				missing.append("ícone " + ItemConfig.item_name(id))
			continue
		if not ResourceLoader.exists(ItemConfig.get_icon(id)):
			missing.append("ícone " + ItemConfig.art(id))
		for sp in ItemConfig.EQUIPPERS:
			if ItemConfig.can_equip(id, sp) and not SpriteLibrary.exists("equip/%s_%s" % [ItemConfig.art(id), sp]):
				missing.append("%s_%s" % [ItemConfig.art(id), sp])
	_check("folhas e ícones de todos os itens", missing.is_empty(), missing)
	for sp in SpeciesConfig.PLAYABLE:
		var layers := SpeciesConfig.layer_ids(sp, 1, "agua", SpeciesConfig.starter_equip(sp))
		_check("camadas iniciais existem: " + sp, layers.all(func(l): return SpriteLibrary.exists(l)), layers)
	var gorro := SpeciesConfig.layer_ids("mage", 1, "agua", SpeciesConfig.starter_equip("mage"), "gorro")
	var hat := "equip/" + ItemConfig.art(ItemConfig.ID.WIZARD_HAT)
	_check("gorro: sem cabelo e sem chapéu", not gorro.any(func(l): return l.begins_with("equip/hair_") or l.begins_with(hat)), gorro)
	_check("místicos não equipam", not ItemConfig.can_equip(ItemConfig.ID.IRON_SWORD, "dragon")
		and not ItemConfig.can_equip(ItemConfig.ID.IRON_ARMOR, "fairy"))
	_check("anão não usa magia", SpeciesConfig.magic("anao") == "")
	_check("draco evolui em 3 estágios", SpeciesConfig.stage_for_level("dragon", 1) == 1
		and SpeciesConfig.stage_for_level("dragon", 5) == 2 and SpeciesConfig.stage_for_level("dragon", 12) == 3)
	_check("humano e anão não evoluem", SpeciesConfig.stage_for_level("dude", 20) == 1
		and SpeciesConfig.stage_for_level("anao", 20) == 1)

	var def0 := player.stat_total("defense")
	player.collect_item(ItemConfig.ID.IRON_SHIELD)
	_check("escudo coletado é equipado", player.equipped("shield") == ItemConfig.ID.IRON_SHIELD)
	_check("escudo dá defesa", player.stat_total("defense") > def0, "%s -> %s" % [def0, player.stat_total("defense")])
	var layers := SpriteLibrary.layer_ids_of(player.sprite)
	_check("camada do escudo", "equip/escudo_ferro_dude" in layers, layers)
	player.collect_item(ItemConfig.ID.SHORT_BOW)
	player.equip_item(ItemConfig.ID.SHORT_BOW)
	_check("arco tira o escudo (duas mãos)", player.equipped("shield") == 0 and player.strike_kind() == "bow")
	player.collect_item(ItemConfig.ID.IRON_DAGGER)
	player.equip_item(ItemConfig.ID.IRON_DAGGER)
	_check("golpe segue a arma", player.strike_kind() == "dagger")
	player.collect_item(ItemConfig.ID.IRON_HELMET)
	layers = SpriteLibrary.layer_ids_of(player.sprite)
	_check("elmo esconde o cabelo", not layers.any(func(l): return str(l).begins_with("equip/hair_")), layers)
	player.unequip("helmet")
	layers = SpriteLibrary.layer_ids_of(player.sprite)
	_check("sem elmo, cabelo volta", layers.any(func(l): return str(l).begins_with("equip/hair_")), layers)
	player._play_anim(player._anim("attack_dagger"), true)
	var synced := true
	for c in player.sprite.get_children():
		if c.has_meta(SpriteLibrary.LAYER_META) and c.visible and c.animation != player.sprite.animation:
			synced = false
	_check("camadas seguem a animação do corpo", synced, player.sprite.animation)
	var lvl := player.level
	player.gain_xp(1000)
	_check("XP sobe de nível", player.level > lvl, player.level)

# NavService: grade única dos caminhos. Pares aleatórios perto do jogador:
# todo trecho do caminho suavizado passa só por tiles livres, e um agente
# simulado (NavAgent) chega ao destino contornando o que há no meio.
func _check_nav(world: Node, player: Player) -> void:
	var nav: NavService = world.nav
	_check("NavService existe", nav != null and NavService.find(get_tree()) == nav)
	if nav == null:
		return
	_check("NavService montou a grade", nav.has_grid(), "%.1f ms" % (nav.stat_build_usec / 1000.0))
	if not nav.has_grid():
		return
	while not nav._grid.queue.is_empty():     # chunks que chegaram nestes quadros
		nav._write_chunk(nav._grid, nav._grid.queue.pop_front())
	_check("spawn do player na grade", nav.covers(player.global_position) and nav.walkable(nav.nearest_free(player.global_position)))
	var rng := RandomNumberGenerator.new()
	rng.seed = 1234
	var base := player.global_position
	var tried := 0
	var blocked_pairs := 0
	var bad_seg := 0
	var no_path := 0
	var worst_ms := 0.0
	var sims := 0
	var sim_ok := 0
	var sim_wall := 0
	for i in 400:
		if tried >= 40:
			break
		var a := base + Vector2(rng.randf_range(-600, 600), rng.randf_range(-600, 600))
		var b := base + Vector2(rng.randf_range(-600, 600), rng.randf_range(-600, 600))
		if not nav.walkable(a) or not nav.walkable(b) or a.distance_to(b) < 200.0:
			continue
		nav._spent_usec = 0
		if nav.clear_line(a, b):
			continue                  # só interessa quem tem obstáculo no meio
		tried += 1
		var t0 := Time.get_ticks_usec()
		var pts := nav.find_path(a, b)
		worst_ms = maxf(worst_ms, (Time.get_ticks_usec() - t0) / 1000.0)
		if pts.is_empty() or pts[pts.size() - 1].distance_to(b) > 24.0:
			no_path += 1              # destino num bolsão fechado: aceitável
			continue
		blocked_pairs += 1
		var prev := a
		for p in pts:
			if not nav._grid.ray_free(prev, p, false):
				bad_seg += 1
			prev = p
		# agente simulado a 60 px/s, 60 quadros/s
		if sims < 12:
			sims += 1
			var ag := NavAgent.new()
			var pos := a
			for step in 4000:
				nav._spent_usec = 0
				var dir := ag.steer(nav, pos, b, 1.0 / 60.0)
				if dir == Vector2.ZERO:
					break
				pos += dir
				if not nav.walkable(pos):
					sim_wall += 1
			if pos.distance_to(b) <= 8.0:
				sim_ok += 1
	_check("caminhos com obstáculo no meio testados", blocked_pairs >= 5, "%d de %d pares (sem saída: %d)" % [blocked_pairs, tried, no_path])
	_check("caminho suavizado só por tiles livres", bad_seg == 0, bad_seg)
	_check("find_path rápido (pior < 25 ms)", worst_ms < 25.0, "%.2f ms" % worst_ms)
	_check("agente contorna e chega", sims > 0 and sim_ok == sims, "%d/%d" % [sim_ok, sims])
	_check("agente não entra em tile bloqueado", sim_wall == 0, sim_wall)
	# grande (ogro/chefe): rota pela grade grande também só por tiles livres dela
	var big_bad := 0
	var big_n := 0
	var big_strict := 0
	for i in 200:
		if big_n >= 10:
			break
		var a := base + Vector2(rng.randf_range(-500, 500), rng.randf_range(-500, 500))
		var b := base + Vector2(rng.randf_range(-500, 500), rng.randf_range(-500, 500))
		if not nav.walkable(a, true) or not nav.walkable(b, true):
			continue
		nav._spent_usec = 0
		var pts := nav.find_path(a, b, true)
		if pts.is_empty():
			continue
		big_n += 1
		# pela grade grande; sem passagem larga cai para a pequena (vale nela)
		var prev := a
		var ok_big := true
		for p in pts:
			ok_big = ok_big and nav._grid.ray_free(prev, p, true)
			if not nav._grid.ray_free(prev, p, false):
				big_bad += 1
			prev = p
		if ok_big:
			big_strict += 1
	_check("caminho de corpo grande válido", big_n > 0 and big_bad == 0 and big_strict > 0,
		"%d rotas (%d só por passagem larga), %d trechos ruins" % [big_n, big_strict, big_bad])
	# árvore em pé bloqueia o tile do tronco nos caminhos; cortada, libera
	var tree: ChoppableTree = null
	for t in get_tree().get_nodes_in_group("trees"):
		var tp: Vector2 = t.global_position + Vector2(0, -3)
		if t.is_standing() and nav.covers(tp) and world.is_walkable(tp):
			tree = t
			break
	if tree:
		var tp := tree.global_position + Vector2(0, -3)
		var blocked_up := not nav.walkable(tp)
		tree._set_solid(false)
		var free_down := nav.walkable(tp)
		tree._set_solid(true)
		_check("árvore em pé bloqueia o caminho e cortada libera", blocked_up and free_down and not nav.walkable(tp), tp)
	else:
		_check("árvore em pé bloqueia o caminho e cortada libera", false, "nenhuma árvore perto")

func _run() -> void:
	var world: Node2D = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child.call_deferred(world)
	for i in 5:
		await get_tree().process_frame

	var player: Player = world.get_node("Player")
	_check_sprites()
	_check_gear(player)
	# Mundo em chunks (ChunkStreamer): só a vizinhança do player fica carregada
	var streamer: ChunkStreamer = world.streamer
	var st := streamer.stats()
	_check("chunks carregados em volta do player", st.chunks > 0 and st.chunks <= 49, st)
	_check("chunk do player carregado", world.is_area_loaded(player.global_position))
	_check("colisão dos chunks (retângulos mesclados)", st.collision_rects > 0, st.collision_rects)
	_check("bioma no spawn do player", world.biome_at(player.global_position) != "", world.biome_at(player.global_position))
	_check("spawn do player andável", world.is_walkable(player.global_position))
	_check("animações do player", player.sprite.sprite_frames.get_animation_names().size(), str(player.sprite.sprite_frames.get_animation_names()))

	# Colisão do mapa: acha uma célula sólida (pico, lava, pedra) nos chunks
	# carregados e anda contra ela
	var blocked := 0
	var wall := Vector2.INF
	var r0 := Rect2(player.global_position - Vector2(700, 700), Vector2(1400, 1400))
	for yy in range(int(r0.position.y), int(r0.end.y), 16):
		for xx in range(int(r0.position.x), int(r0.end.x), 16):
			var ci := streamer.cell_info(Vector2(xx, yy))
			if ci > 0 and ci & WorldData.INFO_SOLID and streamer.cell_info(Vector2(xx - 48, yy)) & WorldData.INFO_SOLID == 0:
				wall = Vector2(xx, yy)
				break
		if wall != Vector2.INF:
			break
	if wall != Vector2.INF:
		var t := Transform2D(0.0, wall - Vector2(40, 0))
		if player.test_move(t, Vector2.RIGHT * 60.0):
			blocked = 1
	_check("player colide com o mapa (célula sólida)", blocked > 0, wall)

	# Objetos do Tiled são só marcadores: o único corpo do mapa é a colisão dos chunks
	var bad := 0
	for b in world.get_node("TileMap").find_children("*", "StaticBody2D", true, false):
		if not b.has_meta("chunk_collision"): bad += 1
	_check("objetos do Tiled sem colisão", bad == 0, bad)
	var objs := 0
	for c in streamer.loaded_chunks():
		objs += streamer.chunk_objects(c).size()
	_check("objetos do Tiled nos chunks carregados", objs > 0, objs)
	_check_nav(world, player)

	# Força um spawn e testa o combate
	var spawner = world.get_node("EnemySpawner")
	for i in 10:
		spawner._spawn_enemy()
	await get_tree().physics_frame
	var enemies := get_tree().get_nodes_in_group("enemies")
	_check("inimigos spawnados", enemies.size() > 0, enemies.size())
	for en in enemies:
		var p: Vector2 = en.global_position
		print("  inimigo ", p, " bioma=", world.biome_at(p), " info=", streamer.cell_info(p), " walk=", world.is_walkable(p))

	if enemies.size() > 0:
		var e: Enemy = enemies[0]
		# conta drops na hora em que nascem: inimigo fraco pode morrer antes e o player recolher
		var drops_seen := [0]
		world.child_entered_tree.connect(func(n): if n is Area2D and "item_id" in n and n.has_method("_on_body_entered"): drops_seen[0] += 1)
		_check("inimigo com animações", e.sprite.sprite_frames.has_animation("walk_left"))
		_check("inimigo em tile andável", world.is_walkable(e.global_position), e.global_position)
		# Coloca o inimigo ao lado do player e ataca com a espada
		e.global_position = player.global_position + Vector2(0, 18)
		player.direction = "down"
		var hp_before := e.health
		await player.sword.golpe("down", 10.0)
		_check("espada causa dano", e.health < hp_before, "%s -> %s" % [hp_before, e.health])
		_check("inimigo tem hurtbox do corpo", e.hurtbox != null)
		# golpe para cima acerta quem está logo acima; longe demais não acerta
		await get_tree().create_timer(0.6).timeout
		e.global_position = player.global_position + Vector2(0, -16)
		await get_tree().physics_frame
		var hp_up := e.health
		await player.sword.golpe("up", 10.0, 15.0, 0.0)
		_check("golpe para cima acerta inimigo acima", e.health < hp_up, "%s -> %s" % [hp_up, e.health])
		await get_tree().create_timer(0.6).timeout
		e.global_position = player.global_position + Vector2(60, 0)
		await get_tree().physics_frame
		var hp_far := e.health
		await player.sword.golpe("right", 10.0, 15.0, 0.0)
		_check("golpe não acerta inimigo longe", e.health == hp_far, "%s -> %s" % [hp_far, e.health])

		# Bola de fogo (espera o knockback da espada terminar)
		await get_tree().create_timer(0.6).timeout
		e.global_position = player.global_position + Vector2(60, 0)
		player.direction = "right"
		player._cast_fireball()
		await get_tree().process_frame
		for fb in world.find_children("*", "Fireball", false, false):
			print("  fireball em ", fb.global_position, " inimigo em ", e.global_position, " player ", player.global_position)
			fb.body_entered.connect(func(b): print("  fireball tocou: ", b.name, " (", b.get_class(), ") em ", fb.global_position, " vel=", fb._velocity))
		var hp2 := e.health
		for i in 90:
			await get_tree().physics_frame
		_check("bola de fogo causa dano ou mata", not is_instance_valid(e) or e.is_dead or e.health < hp2, "morto" if not is_instance_valid(e) else e.health)

		# Cajado: feitiço nível 2 saindo da ponta
		player.collect_item(ItemConfig.ID.OAK_STAFF)
		player.equip_item(ItemConfig.ID.OAK_STAFF)
		player.is_attacking = false
		player.stamina_percentage = 100.0
		player._cast_fireball()
		await get_tree().process_frame
		_check("cajado conjura pela ponta", str(player.sprite.animation).begins_with("cast_staff"), player.sprite.animation)
		var t2 := world.find_children("*", "Fireball", false, false).filter(func(f): return str(f.art).ends_with("_2"))
		_check("cajado: feitiço nível 2", t2.size() > 0, t2.size())
		await get_tree().create_timer(0.8).timeout

		# Arco: o golpe vira uma flecha
		player.equip_item(ItemConfig.ID.SHORT_BOW)
		player.is_attacking = false
		player._sword_attack()
		await get_tree().create_timer(0.3).timeout
		var arrows := world.find_children("*", "Fireball", false, false).filter(func(f): return f.art == "flecha")
		_check("arco atira flecha", arrows.size() > 0, arrows.size())
		await get_tree().create_timer(0.3).timeout

		if is_instance_valid(e) and not e.is_dead:
			e.take_damage(999)
		for i in 10:
			await get_tree().physics_frame
		var drops := world.find_children("*", "Area2D", false, false).filter(func(n): return n.has_method("_on_body_entered") and "item_id" in n)
		_check("drop criado ao morrer", drops.size() > 0 or drops_seen[0] > 0, "%d (vistos %d)" % [drops.size(), drops_seen[0]])

	# Água: profundidade (water.bin), níveis, nado só de humanoides, alto mar fechado
	var lm: Dictionary = streamer.data.manifest.get("landmarks", {})   # lago mais perto do spawn
	var shore_land := Vector2(lm.shore[0], lm.shore[1])
	var shore_deep := Vector2(lm.deep_water[0], lm.deep_water[1])
	_check("água: terra perto da costa", streamer.water_depth(shore_land) > 0.0, streamer.water_depth(shore_land))
	_check("água: ponto fundo", Water.level(streamer.water_depth(shore_deep)) == Water.DEEP_WATER, streamer.water_depth(shore_deep))
	_check("água não é andável para inimigos", not world.is_walkable(shore_deep))
	var dude_frames := SpriteLibrary.load_character("dude").frames
	_check("animação de nadar (humanoide)", dude_frames.has_animation("swim_down") and dude_frames.has_animation("swim_idle_left"))
	_check("draco não nada", not SpriteLibrary.load_character(SpeciesConfig.body_id("dragon", 1, "fogo")).frames.has_animation("swim_down"))
	_check("linha d'água sobe com a profundidade",
		Water.water_line(-0.2, 30, false) < Water.water_line(-1.5, 30, false) and Water.water_line(-1.5, 30, false) < Water.water_line(-3.0, 30, true))
	var pos_before: Vector2 = player.global_position
	player.global_position = shore_deep
	for i in 3:
		await get_tree().physics_frame
	_check("player nada no fundo", player.swimming, player.water_depth)
	_check("nada: só cabeça e ombros (linha alta)", player._water_mat.get_shader_parameter("water_line") > player.body_height * 0.35)
	_check("alto mar bloqueado", not player._water_allowed(Water.SEA - 0.5) and player._water_allowed(Water.DEEP - 0.5))
	player.global_position = pos_before
	for i in 3:
		await get_tree().physics_frame
	_check("fora d'água sem corte", not player.swimming and float(player._water_mat.get_shader_parameter("water_line")) == 0.0)

	# Trabalho: árvores e canteiros do mapa
	# só os dos chunks carregados existem como nós
	var trees := get_tree().get_nodes_in_group("trees")
	_check("árvores cortáveis no mapa", streamer.data.totals.tree > 1000 and trees.size() > 0,
		"%d no mapa, %d carregadas" % [streamer.data.totals.tree, trees.size()])
	var plots := get_tree().get_nodes_in_group("farm_tiles")
	_check("canteiros no mapa", streamer.data.totals.farm >= 12 and plots.size() > 0,
		"%d no mapa, %d carregados" % [streamer.data.totals.farm, plots.size()])
	for sp in ["dude", "anao", "mage"]:
		var f := SpriteLibrary.load_character(sp).frames
		_check("animações de trabalho: " + sp, f.has_animation("chop_down") and f.has_animation("plant_up_left"))
	_check("camada do machado de lenhador", "equip/machado_lenhador_dude" in SpriteLibrary.layer_ids_of(player.sprite))
	if trees.size() > 0:
		var tree: ChoppableTree = trees[0]
		player.global_position = tree.global_position + Vector2(0, 14)
		player.is_attacking = false
		for i in 3:
			await get_tree().physics_frame
		_check("árvore vira alvo de interação", player.interact_target == tree, player.interact_target)
		for i in ChoppableTree.HITS:
			player.is_attacking = false
			player.chop(tree)
			await get_tree().process_frame
			if i == 0:
				_check("anima cortando", str(player.sprite.animation).begins_with("chop"), player.sprite.animation)
				var axe_on := false
				for c in player.sprite.get_children():
					if c.has_meta(SpriteLibrary.LAYER_META) and c.visible and "machado_lenhador" in str(c.get_meta(SpriteLibrary.LAYER_META)):
						axe_on = true
				_check("machado aparece ao cortar", axe_on)
			await get_tree().create_timer(0.5).timeout
		_check("árvore derrubada", not tree.is_standing())
		for i in 3:
			await get_tree().physics_frame
		# a madeira cai no chão (ou já foi pega, se caiu em cima do jogador)
		var wood := world.find_children("*", "Area2D", false, false).filter(func(n): return "item_id" in n and n.item_id == ItemConfig.ID.WOOD)
		_check("árvore solta madeira", wood.size() + player._inventory_count(ItemConfig.ID.WOOD) > 0, "%d no chão, %d na mochila" % [wood.size(), player._inventory_count(ItemConfig.ID.WOOD)])
	if plots.size() > 0:
		var plot: FarmPlot = plots[0]
		player.global_position = plot.global_position + Vector2(0, 8)
		player.is_attacking = false
		player.collect_item(ItemConfig.ID.SEED_TRIGO, 1)
		player.plant(plot)
		await get_tree().process_frame
		_check("anima plantando", str(player.sprite.animation).begins_with("plant"), player.sprite.animation)
		await get_tree().create_timer(0.8).timeout
		_check("canteiro plantado", plot.grow == 1, plot.grow)
		plot.grow = 2
		var wheat := player._inventory_count(ItemConfig.ID.WHEAT)
		player.plant(plot)
		await get_tree().create_timer(0.8).timeout
		_check("colheita dá trigo", player._inventory_count(ItemConfig.ID.WHEAT) > wheat and plot.grow == 0)

	# NPCs da vila (sistema vivo): identidades lidas numa thread, nós só perto do jogador
	await _check_npcs(world, player)

	# Streaming: vai para o outro lado do mapa e volta; a árvore derrubada continua toco
	var home := player.global_position
	var felled_pos := Vector2.INF
	for t in get_tree().get_nodes_in_group("trees"):
		if not t.is_standing():
			felled_pos = t.global_position
	player.global_position = Vector2(7700, 1800)
	for i in 3:
		await get_tree().process_frame
	# (o chão ali não tem "type" no Tiled, então o bioma é "" — basta a grade estar carregada)
	_check("teleporte carrega o chunk de destino", world.is_area_loaded(player.global_position) and streamer.cell_info(player.global_position) >= 0, streamer.cell_info(player.global_position))
	_check("chunks antigos descarregados", not world.is_area_loaded(home) and streamer.stats().chunks <= 49, streamer.stats())
	player.global_position = felled_pos if felled_pos != Vector2.INF else home   # volta para perto do toco
	for i in 3:
		await get_tree().process_frame
	if felled_pos != Vector2.INF:
		var back := get_tree().get_nodes_in_group("trees").filter(func(t): return t.global_position == felled_pos and not t.is_queued_for_deletion())
		_check("árvore derrubada continua toco ao voltar", back.size() == 1 and not back[0].is_standing(), back.size())
	player.global_position = home
	for i in 3:
		await get_tree().process_frame

	# Dano e morte do player
	player.take_damage(5, null)
	_check("player toma dano", player.health < player.max_health, player.health)
	player.cure("max")
	await get_tree().create_timer(0.8).timeout
	_check("poção cura", player.health == player.max_health, "%s, poções=%d" % [player.health, player.health_potions])

	await _check_sleep(world, player)
	print("FIM DO TESTE")
	get_tree().quit()

func _check_npcs(world: Node, player: Player) -> void:
	var mgr: NpcManager = world.npc_manager
	for i in 600:
		if mgr.loaded:
			break
		await get_tree().process_frame
	_check("npcs: identidades lidas", mgr.loaded and mgr.total_defs > 0 and mgr.villages.size() > 0,
		"%d npcs, %d vilas" % [mgr.total_defs, mgr.villages.size()])
	# casas de Brasa: cada NPC mora numa, o "home" é a porta, a casa é sólida
	var with_house := 0
	var door_ok := true
	for d in mgr.villages.get("brasa", {}).get("npcs", []):
		if d.building != "":
			with_house += 1
			door_ok = door_ok and d.places.home[0] == mgr.buildings[d.building].door
	_check("casas: NPCs de Brasa moram numa casa (home = porta)", with_house > 0 and door_ok, [with_house, mgr.buildings.size()])
	if not mgr.buildings.is_empty():
		var b0: Dictionary = mgr.buildings.values()[0]
		_check("casas: corpo da casa é sólido e a porta é livre",
			not world.is_walkable(b0.base - Vector2(0, 24)) and world.is_walkable(b0.door), [b0.id, b0.base])
	# categorias: loja/serviços com placa; quem trabalha em loja entra nela
	var uses := {}
	for b in mgr.buildings.values():
		uses[b.use] = int(uses.get(b.use, 0)) + 1
	_check("construções: Brasa tem loja, estalagem e moradias", uses.has("shop") and uses.has("inn") and uses.has("house"), uses)
	var merchant: NpcDef = null
	for d in mgr.villages.get("brasa", {}).get("npcs", []):
		if d.role == "merchant":
			merchant = d
	if merchant:
		var shop: Dictionary = mgr.buildings.get(merchant.work_building, {})
		var bl := NpcRoutine.block_at("merchant", 10.0)
		_check("construções: mercador trabalha DENTRO da loja (entra pela porta)",
			shop.get("use", "") == "shop" and merchant.places.market[0] == shop.door and NpcRoutine.inside_for(merchant, bl)
			and merchant.id in mgr.building_inside(shop.id) and mgr.virtual_pos(merchant, 10.0) == null, [shop.get("id"), merchant.work_loc])
		_check("construções: mercador dorme em casa, não na loja", merchant.building != merchant.work_building
			and mgr.buildings[merchant.building].use in NpcManager.HOME_USES, merchant.building)
	var farm = GameData.world_manifest().get("villages", {}).get("brasa", {}).get("farm")
	_check("fazenda: campo cercado com porteira livre", farm is Dictionary and farm.plots.size() == 24
		and world.is_walkable(Vector2(farm.gate[0], farm.gate[1])) and world.is_walkable(Vector2(farm.gate[0], farm.gate[1] + 24))
		and not world.is_walkable(Vector2(farm.rect[0] + 8, farm.rect[1] + 8)), farm)
	for d in mgr.villages.get("brasa", {}).get("npcs", []):
		if d.role == "farmer":
			_check("fazenda: lavrador trabalha nos canteiros e mora na casa da roça",
				d.places.farm.size() == 24 and mgr.buildings[d.building].use in ["farmhouse", "house"], [d.places.farm.size(), mgr.buildings[d.building].use])
			break
	# portas e interior: entra pela porta, sala comum, sai pela soleira
	for i in 3:
		await get_tree().process_frame
	var doors := world.get_children().filter(func(c): return c is BuildingDoor and c.use != "mine")
	var mine_doors := world.get_children().filter(func(c): return c is BuildingDoor and c.use == "mine")
	# encontro noturno: alvo de conversa ou não, às 21h a agenda leva Osvaldo e Lia à mina
	var q_snap: Dictionary = GameData.quests.duplicate(true)
	GameData.quests["sombras_mina"] = {"status": "active", "node": "investigar_mina", "actors": {}}
	var mina_p := Vector2(16756, 8622)
	var osv_t: Vector2 = mgr.spawn_target(mgr.def_of("brasa_osvaldo"), 22.13)
	var lia_t: Vector2 = mgr.spawn_target(mgr.def_of("brasa_villager_lia"), 22.13)
	_check("mina: encontro das 21h põe Osvaldo e Lia na mina",
		osv_t.distance_to(mina_p) < 60.0 and lia_t.distance_to(mina_p) < 60.0, [osv_t, lia_t])
	GameData.quests = q_snap
	_check("mina: boca tem porta, fechada até forçar", mine_doors.size() == 1 and str(mine_doors[0].lock.call()) == "Melhor não entrar aqui ainda.", mine_doors.size())
	var pre_mine_pos := player.global_position
	if mine_doors.size() == 1:
		GameData.world_flags["mina_portao_aberto"] = true
		world.enter_building.call_deferred(MineInterior.BID)
		await get_tree().create_timer(0.1).timeout
		for i in 100:
			if world.interior and not world._entering:
				break
			await get_tree().create_timer(0.05).timeout
		var mi = world.interior
		_check("mina: interior escuro com corredores", mi is MineInterior and mi.size.x > 1000 and world.get_node("CanvasModulate").color.v < 0.05, mi)
		if mi:
			var wt = mi.get_children().filter(func(c): return c is WallTorch)
			var had_shield: int = player.equipped("shield")
			player.unequip("shield")
			var dark_before: bool = not player.has_light()
			if wt.size() == 1:
				wt[0].interact(player)
			await get_tree().create_timer(0.1).timeout
			_check("mina: tocha na entrada, pegar equipa e ilumina", wt.size() == 1 and dark_before and player.has_light() and mi._lamp.visible, [wt.size(), dark_before, player.has_light()])
			# duas mãos: tocha vai na do escudo, a arma fica; o corpo "com tocha" acha a mão "off"
			var sword_before := player.equipped("weapon")
			var swords := player._inventory_count(ItemConfig.ID.IRON_SWORD)
			player._set_inventory_count(ItemConfig.ID.IRON_SWORD, swords + 1)
			player.equip_item(ItemConfig.ID.IRON_SWORD)
			player.equip_item(ItemConfig.ID.TORCH)
			_check("mãos: tocha e espada juntas, tocha na mão off", player.equipped("weapon") == ItemConfig.ID.IRON_SWORD and player.held_item() == ItemConfig.ID.TORCH and player._chr.hands.has("off"), [player.equipped("weapon"), player.held_item(), player._chr.hands.keys()])
			player.unequip("weapon")
			player._set_inventory_count(ItemConfig.ID.IRON_SWORD, swords)
			if sword_before != 0:
				player.equip_item(sword_before)
			player.unequip("shield")
			player._set_inventory_count(ItemConfig.ID.TORCH, 0)
			if had_shield != 0:
				player.equip_item(had_shield)
			GameData.world_flags.erase("mina_tocha_pega")
			world.exit_building.call_deferred()
			await get_tree().create_timer(0.1).timeout
			for i in 100:
				if world.interior == null and not world._entering:
					break
				await get_tree().create_timer(0.05).timeout
		GameData.world_flags.erase("mina_portao_aberto")
		player.global_position = pre_mine_pos      # sair da mina deixa o jogador lá; o resto testa na vila
	_check("interior: toda construção tem porta", doors.size() == mgr.buildings.size() and doors.size() > 0, [doors.size(), mgr.buildings.size()])
	if not doors.is_empty():
		var door0: BuildingDoor = doors[0]
		for dd in doors:
			if dd.use == "shop":
				door0 = dd
		world.day_night.set_hour(10.0)
		var back_pos := player.global_position
		player.global_position = door0.global_position + Vector2(0, 4)
		player.global_position = door0.global_position + Vector2(0, 4)
		world.streamer.update_now()
		for i in 3:
			await get_tree().process_frame
		var house: PackSprite = world.house_node(mgr.buildings[door0.building_id].base)
		world.enter_building.call_deferred(door0.building_id)
		await get_tree().create_timer(0.1).timeout
		_check("interior: a porta abre quando alguém entra", house != null and house.door_open(), house)
		for i in 300:
			if world.is_in_interior() and not world._entering:
				break
			await get_tree().process_frame
		var inside_ok: bool = world.is_in_interior() and world.interior.rect().grow(4).has_point(player.global_position) \
			and not world.streamer.is_in_group(ChunkStreamer.GROUP) and world.outside_position() == door0.global_position \
			and not world.work_spots.visible and player.is_physics_processing()
		_check("interior: entra pela porta (sala comum, mundo pausado)", inside_ok, [player.global_position, world.outside_position()])
		var who: Array = world.interior.people().map(func(n): return n.def.role)
		var room_ok: bool = "merchant" in who
		for n in world.interior.people():
			room_ok = room_ok and n.visible and world.interior.rect().has_point(n.global_position)
		_check("interior: quem está na construção aparece dentro (mercador na loja)", room_ok, who)
		GameData.capture_from(player)
		_check("interior: save lá dentro guarda a porta", Vector2(GameData.player_x, GameData.player_y) == door0.global_position, [GameData.player_x, GameData.player_y])
		await world.exit_building()
		_check("interior: sai pela porta e o mundo volta", not world.is_in_interior() and player.global_position.distance_to(door0.global_position) < 8.0
			and world.streamer.is_in_group(ChunkStreamer.GROUP) and world.work_spots.visible and player.modulate.a > 0.99, player.global_position - door0.global_position)
		player.global_position = back_pos
	# continuidade: quem acabou de sair de casa/loja (sem nó aqui fora, ex.: o
	# jogador estava dentro) nasce na porta, não direto no destino da rotina
	var ex_ok := false
	var ex_info := []
	for vd in mgr.villages.get("brasa", {}).get("npcs", []):
		if vd.building == "" or ex_ok:
			continue
		var bl: Array = NpcRoutine.blocks(vd.role)
		for b in bl:
			var start := float(b.from)
			var prev := mgr.block_for(vd, fposmod(start - 0.01, 24.0))
			var cur := mgr.block_for(vd, fposmod(start + 0.05, 24.0))
			if not NpcRoutine.inside_for(vd, prev) or NpcRoutine.inside_for(vd, cur) or cur.get("from") != b.from:
				continue
			var hh := fposmod(start + 0.1, 24.0)          # 0,1 h = 2 s reais
			var exr: Dictionary = mgr.recent_exit(vd, hh)
			var exl: Dictionary = mgr.recent_exit(vd, fposmod(start + 3.0, 24.0))
			if exr.is_empty():
				ex_info = [vd.id, b.id, "sem saída"]
				break
			var ne: VillagerNpc = mgr._make_spawn(vd)
			ne.come_out_from(str(exr.building), exr.door, float(exr.elapsed))
			var dist: float = ne.position.distance_to(exr.door)
			ex_info = [vd.id, b.id, dist, exr.elapsed]
			ex_ok = exl.is_empty() and dist < 90.0 and not ne.inside and ne.visible
			ne.queue_free()
			break
	_check("continuidade: saiu de casa há pouco nasce perto da porta", ex_ok, ex_info)
	var dn = world.day_night
	dn.set_hour(10.0)
	# sem quadros no meio: mede onde eles aparecem (andando, dois podem se cruzar)
	for i in 12:
		mgr.refresh_now()
	var n := mgr.npcs.size()
	_check("npcs: aparecem perto do jogador (com teto)", n > 0 and n <= NpcManager.MAX_ACTIVE, n)
	var close := 0
	var keys := mgr.npcs.keys()
	for i in keys.size():
		for j in range(i + 1, keys.size()):
			if mgr.npcs[keys[i]].global_position.distance_to(mgr.npcs[keys[j]].global_position) < 8.0:
				close += 1
	_check("npcs: não nascem um em cima do outro", close == 0, close)
	if keys.size() >= 2:
		var a: VillagerNpc = mgr.npcs[keys[0]]
		var b: VillagerNpc = mgr.npcs[keys[1]]
		var old_a := a.global_position
		var old_b := b.global_position
		a.global_position = player.global_position
		b.global_position = player.global_position
		var moved := mgr.separated_step(a, player.global_position + Vector2(20, 0), 5.0)
		# colados: sai andando (um passo, sem teleporte) para longe do outro
		_check("npcs: separação desfaz sobreposição andando", moved.distance_to(b.global_position) > 0.5 and moved.distance_to(b.global_position) <= 5.5, moved - b.global_position)
		a.global_position = old_a
		b.global_position = old_b
		# dois parados no mesmo ponto: se separam e param (sem vai-e-volta)
		var pa := a.global_position
		var pb := b.global_position
		var spot := player.global_position + Vector2(0, 60)
		for x in [a, b]:
			x._path = PackedVector2Array()
			x._goal = spot
			x._act_left = 30.0
			x.talking = false
			x._scan_left = 999.0   # só a separação (sem fugir de monstro perto)
			x._flee_left = 0.0
		a.global_position = spot
		b.global_position = spot + Vector2(3, 0)
		var flips := 0
		var last_dx := 0.0
		var prev := a.global_position
		for f in 240:
			a._process(1.0 / 60.0)
			b._process(1.0 / 60.0)
			var dx := a.global_position.x - prev.x
			if dx * last_dx < 0.0:
				flips += 1
			if absf(dx) > 0.001:
				last_dx = dx
			prev = a.global_position
		var sep := a.global_position.distance_to(b.global_position)
		_check("npcs: parados no mesmo ponto se separam sem oscilar", sep >= NpcManager.NPC_RADIUS - 4.0 and flips <= 2, [sep, flips])
		# de frente um para o outro: os dois passam (sem andar em círculo).
		# Trecho reto e livre (sem casa/placa/outro NPC no meio)
		var lane := spot
		for tries in 400:
			var c := player.global_position + Vector2(randf_range(-400, 400), randf_range(-400, 400))
			var free := true
			for k in 15:
				var q := c + Vector2(-84 + k * 12, 0)
				for dy in [-24, 0, 24]:
					if not a.nav.walkable(q + Vector2(0, dy)):
						free = false
			for id in mgr.npcs:
				var o2 = mgr.npcs[id]
				if o2 != a and o2 != b and o2.global_position.distance_to(c) < 120:
					free = false
			if free:
				lane = c
				break
		spot = lane
		var l := spot + Vector2(-70, 0)
		var r := spot + Vector2(70, 0)
		a.global_position = l
		b.global_position = r
		a._path = PackedVector2Array([r]); a._goal = r
		b._path = PackedVector2Array([l]); b._goal = l
		a._detours = 0; b._detours = 0
		var walked := 0.0
		var pa0 := a.global_position
		# tremido: trocas de animação (direção ou andar/parado) por segundo
		var changes := {a: [], b: []}
		var seq := {a: [], b: []}
		var last_anim := {a: a.sprite.animation, b: b.sprite.animation}
		for f in 600:
			a._process(1.0 / 60.0)
			b._process(1.0 / 60.0)
			for x in [a, b]:
				if x.sprite.animation != last_anim[x]:
					last_anim[x] = x.sprite.animation
					changes[x].append(f)
					seq[x].append("%d:%s" % [f, x.sprite.animation])
			walked += a.global_position.distance_to(pa0)
			pa0 = a.global_position
			if a._path.is_empty() and b._path.is_empty():
				break
		_check("npcs: de frente passam um pelo outro (sem círculo)",
			a.global_position.distance_to(r) < 30.0 and b.global_position.distance_to(l) < 30.0 and walked < 140.0 * 1.8,
			[a.global_position.distance_to(r), b.global_position.distance_to(l), walked])
		var worst_flick := 0
		for x in [a, b]:
			var fr: Array = changes[x]
			for i in fr.size():
				var n_in := 0
				for j in range(i, fr.size()):
					if fr[j] - fr[i] < 60:
						n_in += 1
				worst_flick = maxi(worst_flick, n_in)
		_check("npcs: ao se cruzarem não tremem (≤ 2 trocas de animação por segundo)", worst_flick <= 2, [worst_flick, seq[a], seq[b]])
		# em cruz (um na horizontal, outro na vertical, chegam juntos ao meio):
		# um refaz o caminho em volta do outro; nunca se encostam nem tremem
		var cross_ok := false
		var cross := spot
		for tries in 400:
			var c := player.global_position + Vector2(randf_range(-400, 400), randf_range(-400, 400))
			var free := true
			for k in 13:
				for d in [Vector2(-72 + k * 12, 0), Vector2(0, -72 + k * 12)]:
					for s in [-24, 0, 24]:
						var q: Vector2 = c + d + (Vector2(0, s) if d.y == 0 else Vector2(s, 0))
						if not a.nav.walkable(q):
							free = false
			for id in mgr.npcs:
				var o2 = mgr.npcs[id]
				if o2 != a and o2 != b and o2.global_position.distance_to(c) < 140:
					free = false
			if free:
				cross = c
				cross_ok = true
				break
		if cross_ok:
			for x in [a, b]:
				x._wait_left = 0.0
				x._scan_t = 0.0
				x._detours = 0
				x._stepping_aside = false
				x._heading = Vector2.ZERO
			a.global_position = cross + Vector2(-64, 0)
			b.global_position = cross + Vector2(0, -64)
			a._path = PackedVector2Array([cross + Vector2(64, 0)]); a._goal = cross + Vector2(64, 0)
			b._path = PackedVector2Array([cross + Vector2(0, 64)]); b._goal = cross + Vector2(0, 64)
			var closest := INF
			var cch := {a: [], b: []}
			var cseq := []
			var clast := {a: a.sprite.animation, b: b.sprite.animation}
			for f in 600:
				a._process(1.0 / 60.0)
				b._process(1.0 / 60.0)
				closest = minf(closest, a.global_position.distance_to(b.global_position))
				for x in [a, b]:
					if x.sprite.animation != clast[x]:
						clast[x] = x.sprite.animation
						cch[x].append(f)
						cseq.append("%s%d:%s" % ["a" if x == a else "b", f, x.sprite.animation])
				if a._path.is_empty() and b._path.is_empty():
					break
			var cflick := 0
			for x in [a, b]:
				var fr: Array = cch[x]
				for i in fr.size():
					var n_in := 0
					for j in range(i, fr.size()):
						if fr[j] - fr[i] < 60:
							n_in += 1
					cflick = maxi(cflick, n_in)
			_check("npcs: em cruz chegam sem se encostar e sem tremer",
				a.global_position.distance_to(cross + Vector2(64, 0)) < 30.0 and b.global_position.distance_to(cross + Vector2(0, 64)) < 30.0
					and closest >= NpcManager.NPC_RADIUS - 2.0 and cflick <= 2,
				[a.global_position.distance_to(cross + Vector2(64, 0)), b.global_position.distance_to(cross + Vector2(0, 64)), closest, cflick, cseq])
		# porta: entra subindo e sumindo (animação), depois fica dentro
		var vis0 := a.visible
		a._go_inside()
		var mid_ok: bool = a._door_busy and a.visible and not a.inside
		await get_tree().create_timer(VillagerNpc.DOOR_TIME + 0.1).timeout
		_check("npcs: entram pela porta com animação", vis0 and mid_ok and a.inside and not a.visible and a.modulate.a > 0.99, [mid_ok, a.inside, a.visible])
		a.inside = false
		a._apply_inside()
		# parado no caminho: abre passagem para quem vem
		a.global_position = l
		b.global_position = spot
		b._path = PackedVector2Array(); b._goal = spot; b._act_left = 30.0; b._make_way_cd = 0.0
		a._path = PackedVector2Array([r]); a._goal = r
		for f in 600:
			a._process(1.0 / 60.0)
			b._process(1.0 / 60.0)
			if a._path.is_empty():
				break
		_check("npcs: quem está parado no caminho abre passagem", a.global_position.distance_to(r) < 30.0, a.global_position.distance_to(r))
		# colado em outro, parado: sai ANDANDO (caminho + animação), não é empurrado
		a._path = PackedVector2Array(); a._goal = spot; a.global_position = spot
		b._path = PackedVector2Array(); b._goal = spot + Vector2(3, 0); b.global_position = spot + Vector2(3, 0)
		var p_before := a.global_position
		a._unstack(1.0 / 60.0)
		var walks_off: bool = not a._path.is_empty() and a.global_position == p_before
		var max_gap := 0.0
		for f in 120:
			a._process(1.0 / 60.0)
			b._process(1.0 / 60.0)
			max_gap = maxf(max_gap, a.global_position.distance_to(b.global_position))
		_check("npcs: colado em outro sai andando, sem deslizar", walks_off and max_gap >= NpcManager.NPC_RADIUS * 0.75,
			[walks_off, max_gap])
		a.global_position = pa
		b.global_position = pb
		# combate: jogador bate num NPC -> ele perde vida, guardas ficam hostis
		var log0 := GameData.world_log.size()
		var hp0: float = a.state.health
		var rel0: int = a.state.relation_to_player
		a._hurt_left = 0.0
		a.take_hit(5.0, player)
		_check("combate: NPC toma dano do jogador", a.state.health < hp0 and a.state.relation_to_player < rel0, a.state.health)
		var g := VillagerNpc.new()
		var gd := NpcDef.new()
		gd.id = "test_guard"
		gd.role = "guard"
		gd.village = a.def.village
		gd.display_name = "Guarda"
		gd.role_label = "Guarda"
		g.def = gd
		g.state = NpcState.new()
		g.manager = mgr
		g.position = player.global_position + Vector2(40, 0)
		mgr._npc_root.add_child(g)
		for c in mgr.crimes:
			c.until = 0   # testemunha denunciou
		mgr._update_crimes()
		_check("combate: guarda fica hostil depois da denúncia", mgr.player_hostile_to(g), mgr._hostile_village)
		var php: float = player.health
		player.is_noc = false
		g._engage(player)
		g._fight_home = g.position
		g.position = player.global_position + Vector2(10, 0)
		g._hit_cd = 0.0
		g._guard_step(0.016)
		_check("combate: guarda bate no jogador", player.health < php, player.health)
		player.health = php
		mgr._hostile_until = 0
		# monstro vê NPC quando o jogador está longe
		var ens := get_tree().get_nodes_in_group("enemies").filter(func(x): return is_instance_valid(x) and not x.is_dead)
		if ens.size() > 0:
			var en: Enemy = ens[0]
			var ep := en.global_position
			var pp := player.global_position
			player.global_position = a.global_position + Vector2(5000, 0)
			en.global_position = a.global_position + Vector2(30, 0)
			var tg = en._pick_target()
			_check("combate: monstro mira NPC perto", tg is VillagerNpc and tg.global_position.distance_to(en.global_position) <= 31.0, tg)
			en.global_position = ep
			player.global_position = pp
		g.state.npc_id = "test_guard"
		g._hurt_left = 0.0
		g.take_hit(9999.0, player)
		_check("combate: NPC morto fica morto no save", not bool(GameData.npc_states.get("test_guard", {}).get("alive", true)), GameData.npc_states.get("test_guard", {}))
		GameData.npc_states.erase("test_guard")
		mgr.crimes.clear()
		mgr._hostile_until = 0
		g.queue_free()
		a.state.health = hp0
		a.state.relation_to_player = rel0
		# crime estilo GTA: só conta quando alguém denuncia
		var vid := a.def.village
		var role0 := a.def.role
		a.def.role = "farmer"   # testemunha civil
		GameData.village_rep[vid] = 0
		mgr.crimes.clear()
		mgr._hostile_until = 0
		_check("crime: sem testemunha não existe", mgr.commit_crime(null, "hit_npc", a.global_position + Vector2(9000, 0)) == "unseen" and NpcManager.rep_of(vid) == 0, "")
		mgr.crimes.clear()
		mgr.commit_crime(a, "hit_npc", a.global_position, [a])
		_check("crime: testemunha civil ainda não denunciou", NpcManager.rep_of(vid) == 0 and mgr.crimes.size() == 1, NpcManager.rep_of(vid))
		a.state.health = 0.0
		mgr._update_crimes()
		_check("crime: testemunha calada, sem denúncia", mgr.crimes.is_empty() and NpcManager.rep_of(vid) == 0, mgr.crimes.size())
		a.state.health = hp0
		mgr.commit_crime(a, "steal_caught", a.global_position, [a])
		mgr.crimes[0].until = 0
		mgr._update_crimes()
		_check("crime: denúncia baixa reputação e liga guardas", NpcManager.rep_of(vid) < 0 and mgr._hostile_until > 0, NpcManager.rep_of(vid))
		var r0 := NpcManager.rep_of(vid)
		mgr._hostile_until = 0
		mgr.commit_crime(a, "hit_npc", a.global_position, [g])
		_check("crime: guarda que vê denuncia na hora", NpcManager.rep_of(vid) < r0 and mgr.crimes.is_empty(), NpcManager.rep_of(vid))
		a.state.flags.erase("robbed_day")
		_check("roubo: pego em flagrante", mgr.try_steal(a, 0.99) == "caught", "")
		_check("roubo: um por dia", mgr.try_steal(a, 0.0) == "", "")
		mgr.crimes.clear()
		var r1 := NpcManager.rep_of(vid)
		mgr.on_saved_npc(a)
		_check("reputação: salvar NPC sobe", NpcManager.rep_of(vid) > r1, NpcManager.rep_of(vid))
		mgr._hostile_until = 0
		GameData.village_rep[vid] = -80
		_check("reputação: vila odiada, guarda ataca ao ver", mgr.player_hostile_to(g) if is_instance_valid(g) else true, NpcManager.rep_of(vid))
		_check("reputação: ctx tem rep", str(mgr.context(a).get("rep", "")) == "hated", mgr.context(a).get("rep", ""))
		# visão: parede no meio bloqueia; gente no meio não
		var eye_to := a.global_position + Vector2(90, 0)
		a.direction = "right"
		var wall := StaticBody2D.new()
		var wcs := CollisionShape2D.new()
		var wr := RectangleShape2D.new()
		wr.size = Vector2(16, 60)
		wcs.shape = wr
		wall.add_child(wcs)
		wall.global_position = a.global_position + Vector2(45, -14)
		world.add_child(wall)
		await get_tree().physics_frame
		await get_tree().physics_frame
		_check("visão: parede bloqueia testemunha", not mgr.sees(a, eye_to, 150.0), "")
		wall.queue_free()
		await get_tree().physics_frame
		await get_tree().physics_frame
		_check("visão: sem parede vê", mgr.sees(a, eye_to, 150.0) or not mgr.line_clear(a.global_position + NpcManager.EYE, eye_to + NpcManager.EYE), "")
		a.direction = "left"
		_check("visão: de costas não vê longe", not mgr.sees(a, eye_to, 150.0), "")
		# vila em alarme: todos herdam (rival, assustado) e ninguém conversa
		GameData.village_rep[vid] = 0
		mgr._hostile_village = vid
		mgr._hostile_until = Time.get_ticks_msec() + 60000
		var cx: Dictionary = mgr.context(a)
		_check("vila em alarme: morador herda hostilidade", mgr.village_mood(vid) == "alarm" and cx.relation == "rival" and cx.mood == "scared", [cx.relation, cx.mood])
		a.talking = false
		mgr.talk(a)
		_check("vila em alarme: não abre conversa", not mgr.dialogue.is_open(), "")
		mgr._hostile_until = 0
		GameData.village_rep[vid] = -30
		_check("reputação desconfiada: vila fica 'wary'", mgr.village_mood(vid) == "wary", mgr.village_mood(vid))
		var hud = get_tree().get_first_node_in_group("npc_manager").get_parent().get_node_or_null("HUD")
		if hud and hud.get("_rep_panel"):
			hud._rep_key = ""
			hud._update_rep()
			var rp: Control = hud._rep_panel
			var vin := WorldMemory.place_at(hud.player.global_position)
			_check("HUD: ícone de reputação na vila", (not rp.visible) if str(vin.kind) in ["region", "wild"] else (rp.visible and hud._rep_icon.texture != null and str(rp.tooltip_text).contains("(")), [vin.kind, rp.visible, rp.tooltip_text])
		_check("HUD: tooltip odiado", hud.rep_tooltip("Brasa", -70, "alarm").contains("Odiado") and hud.rep_tooltip("Brasa", -70, "alarm").contains("ALARME"), "")
		GameData.village_rep[vid] = 0
		a.def.role = role0
		GameData.world_log.resize(log0)   # não deixa crimes de teste na memória
		GameData.village_rep[vid] = 0
		a.state.flags.erase("robbed_day")
		a.state.health = hp0
		a.state.relation_to_player = rel0
		mgr._hostile_until = 0
	var farmer: NpcDef = null
	for vid in mgr.villages:
		for d in mgr.villages[vid].npcs:
			if d.role == "farmer":
				farmer = d
				break
		if farmer:
			break
	if farmer:
		# sem casa (vila sem construções) ele fica do lado de fora, nunca "em lugar nenhum"
		_check("npcs: rotina (lavrador dorme em casa às 23h)", (mgr.virtual_pos(farmer, 23.0) == null) == (farmer.building != "") and mgr.virtual_pos(farmer, 9.0) != null, farmer.building)
	if n == 0:
		return
	var npc: VillagerNpc = mgr.npcs[keys[0]]
	_check("npcs: corpo com animações", npc.sprite.sprite_frames != null and npc.sprite.sprite_frames.has_animation("idle_down"), npc.body_id)
	var npc_pos := npc.global_position
	npc.global_position = player.global_position + Vector2(0, -280)
	npc.bubble.say("Teste de balão perto da borda.", 3.0)
	var bubble_rect := npc.bubble.screen_rect()
	var viewport_rect := get_viewport().get_visible_rect()
	_check("balão: fica dentro da tela", viewport_rect.encloses(bubble_rect), bubble_rect)
	_check("balão: tamanho acompanha o texto",
		bubble_rect.size.x <= 260.0 and bubble_rect.size.y <= 100.0,
		bubble_rect.size)
	npc.bubble.hide_now()
	npc.global_position = npc_pos
	# Estado limpo para exercitar as regras sem depender de conteúdo de um save.
	npc.state.relation_to_player = 0
	npc.state.trust = 0
	npc.state.talk_days = 0
	npc.state.asked.clear()
	npc.state.flags.erase("request")
	GameData.knows.clear()
	GameData.world_flags.clear()
	var first_meet: Dictionary = mgr.run_topic(npc, "_open", false)
	_check("primeiro encontro abre sequência de apresentação",
		"my_name" in first_meet.next and "who_are_you" in first_meet.next,
		first_meet.next)
	var name_reply: Dictionary = mgr.run_topic(npc, "my_name", false)
	_check("primeiro nome ganha resposta personalizada",
		name_reply.text.contains(GameData.player_name) and "chat" in name_reply.next,
		name_reply)
	npc.state.flags.erase("knows_player_name")
	npc.state.trust = 0
	npc.state.talk_days = 1
	npc.state.flags["introduced"] = true
	var wary_name_reply: Dictionary = mgr.run_topic(npc, "my_name", false)
	_check("nome é lembrado mesmo com pouca confiança",
		wary_name_reply.text.contains(GameData.player_name) and "name_again" not in wary_name_reply.next,
		wary_name_reply)
	var chat_say := mgr.topic_say(npc, mgr.topics().get_topic("chat"))
	var chat_reply: Dictionary = mgr.run_topic(npc, "chat", false)
	_check("conversar começa uma pergunta e continua",
		chat_say != "" and chat_reply.text != "",
		{"say": chat_say, "text": chat_reply.text})
	var chat_options := mgr.options_for(npc, chat_reply.next, chat_reply.keep_menu)
	_check("conversar não reaparece no meio da sequência",
		chat_reply.next.is_empty() or not chat_options.any(func(t): return str(t.get("id", "")) == "chat"),
		chat_options)
	# repetir o mesmo assunto no dia: o NPC percebe
	npc.state.asked.clear()
	var w1: Dictionary = mgr.run_topic(npc, "weather")
	var w2: Dictionary = mgr.run_topic(npc, "weather")
	var w3: Dictionary = mgr.run_topic(npc, "weather")
	_check("repetir pergunta: NPC reconhece e depois cansa",
		w1.text != "" and w2.text != w1.text and w3.next.is_empty() and w3.text != "",
		[w1.text, w2.text, w3.text])
	npc.state.asked.clear()

	# variantes do "Conversar" não voltam em loop no mesmo dia
	npc.state.flags.erase("used_var")
	var seen_labels: Array = []
	for i in 8:
		var ct := mgr.topics().get_topic("chat")
		var lb := mgr.topic_label(npc, ct)
		if lb == "":
			break
		seen_labels.append(lb)
		mgr.run_topic(npc, "chat")
	var uniq := {}
	for lb in seen_labels:
		uniq[lb] = true
	_check("conversar: rótulo não repete no mesmo dia", uniq.size() == seen_labels.size() and not seen_labels.is_empty(), seen_labels)
	npc.state.flags.erase("used_var")
	npc.state.asked.clear()
	# ─── missões: árvore do curandeiro do começo ao fim ───
	for q in QuestDB.all().values():
		var errs := QuestDB.validate(q)
		_check("missão %s: estrutura válida" % q.id, errs.is_empty(), errs)
	var qs: QuestSystem = world.quests
	var report_leader_def: NpcDef = mgr.leader_of("brasa")
	if report_leader_def:
		var quests_before_report: Dictionary = GameData.quests.duplicate(true)
		GameData.quests["brasa_defesa"] = {"status": "active", "node": "concluir",
			"actors": {"leader": report_leader_def.id}, "obj": {}}
		var report_leader := mgr.force_spawn(report_leader_def, player.global_position + Vector2(24, 0))
		var report_ids: Array = mgr.options_for(report_leader).map(func(t): return str(t.id))
		_check("missão: fala de entrega aparece na primeira conversa",
			not report_ids.is_empty() and report_ids[0] == "q_brasa_defesa_report", report_ids)
		GameData.quests = quests_before_report
	var old_role: String = npc.def.role
	var saved_npc := npc.state.to_dict()
	var saved_knows := GameData.knows.duplicate(true)
	npc.def.role = "healer"
	npc.state.trust = 1
	GameData.quests.clear()
	var qopts := mgr.options_for(npc).map(func(t): return str(t.id))
	_check("missão: curandeiro oferece conversa da missão", "q_pocao_preocupado" in qopts, qopts)
	var q1: Dictionary = mgr.run_topic(npc, "q_pocao_preocupado")
	var q2: Dictionary = mgr.run_topic(npc, "q_pocao_ajudar")
	var qst := QuestRules.state("pocao_curandeiro")
	_check("missão: começa na conversa e liga o ator",
		qst.get("status") == "active" and qst.node == "buscar" and qst.actors.get("curandeiro") == npc.def.id
		and "q_pocao_onde" in q2.next and q1.text != "", [q1, q2, qst])
	_check("missão: ingredientes postos no mundo", qst.spawns.size() == 8, qst.spawns.size())
	var onde: Dictionary = mgr.run_topic(npc, "q_pocao_onde")
	_check("missão: fala usa a direção do lugar", not onde.text.contains("{"), onde.text)
	player.collect_item(ItemConfig.ID.ERVA_LUAR, 3)
	player.collect_item(ItemConfig.ID.COGUMELO_AZUL, 2)
	qs.evaluate("pocao_curandeiro")
	_check("missão: coleta incompleta não avança", QuestRules.node("pocao_curandeiro") == "buscar")
	player.collect_item(ItemConfig.ID.FLOR_BRASA, 1)
	qs.evaluate("pocao_curandeiro")
	_check("missão: coleta completa avança para entregar", QuestRules.node("pocao_curandeiro") == "entregar", qst)
	var ent: Dictionary = mgr.run_topic(npc, "q_pocao_entregar")
	_check("missão: entrega tira os itens e abre escolha",
		player.item_count(ItemConfig.ID.ERVA_LUAR) == 0 and "q_pocao_ajudo" in ent.next, ent)
	mgr.run_topic(npc, "q_pocao_ajudo")
	_check("missão: ramo 'ajudar a preparar'", QuestRules.node("pocao_curandeiro") == "preparar")
	var early := mgr.options_for(npc).map(func(t): return str(t.id))
	_check("missão: poção ainda não pronta", "q_pocao_ainda" in early and not "q_pocao_pronta" in early, early)
	qst.node_since = QuestSystem.now_hours - 4.0
	qs.evaluate("pocao_curandeiro")
	var potions := player.item_count(ItemConfig.ID.HEALTH_POTION)
	var money := player.money
	mgr.run_topic(npc, "q_pocao_pronta")
	_check("missão: final aprendiz com recompensas",
		qst.status == "done" and qst.ending == "aprendiz" and player.item_count(ItemConfig.ID.HEALTH_POTION) == potions + 2
		and player.money == money + 15 and GameData.knows.has("receita_febre"), qst)
	# outro ramo: atalho com a poção de vida
	GameData.quests.clear()
	mgr.run_topic(npc, "q_pocao_ajudar")
	mgr.run_topic(npc, "q_pocao_vida")
	_check("missão: ramo poção de vida termina em 'paliativo'", QuestRules.state("pocao_curandeiro").get("ending") == "paliativo")
	# prazo: 48 h sem voltar falha
	GameData.quests.clear()
	mgr.run_topic(npc, "q_pocao_ajudar")
	QuestRules.state("pocao_curandeiro").node_since = QuestSystem.now_hours - 49.0
	qs.evaluate("pocao_curandeiro")
	_check("missão: prazo vencido falha", QuestRules.status("pocao_curandeiro") == "failed")
	var jr: QuestJournal = world.get_children().filter(func(c): return c is QuestJournal)[0]
	GameData.quests.clear()
	mgr.run_topic(npc, "q_pocao_ajudar")
	jr.open()
	_check("missão: diário abre e pausa", jr.is_open() and get_tree().paused)
	jr.close()
	_check("missão: diário fecha", not jr.is_open() and not get_tree().paused)
	qs.abandon("pocao_curandeiro")
	GameData.quests.clear()
	# gatilhos de mundo: achar o lugar inicia a missão sem explicar o motivo
	var saved_knows2 := GameData.knows.duplicate(true)
	var saved_pos := player.global_position
	GameData.knows.clear()
	player.global_position = Vector2(16756, 8632)
	qs.check_triggers()
	var tst := QuestRules.state("sombras_mina")
	_check("gatilho: achar a mina inicia missão sem explicação",
		tst.get("status") == "active" and tst.get("node") == "mina_encontrada"
		and qs.is_unknown("sombras_mina") and qs.display_title("sombras_mina") == "A mina velha", tst)
	qs.check_triggers()
	_check("gatilho: não reinicia com a missão ativa", QuestRules.node("sombras_mina") == "mina_encontrada")
	# mina velha: monte no mapa, mancha no rio enquanto não for fechada
	var mine: MineSite = world.get_node_or_null("MineSite")
	var gm: ShaderMaterial = (world.get("streamer") as ChunkStreamer).ground_material
	_check("mina: local existe e mancha ativa", mine != null and MineSite.river_stained()
		and is_equal_approx(float(gm.get_shader_parameter("stain_amount")), 1.0)
		and gm.get_shader_parameter("stain_mask") != null)
	# o monte vem do gerador (gen_continent.py lê mina.json): tiles sólidos nos
	# chunks, sem árvore/objeto em cima, frente da boca livre; nenhum corpo à parte
	var mm := MineSite.meta()
	var wd: WorldData = (world.get("streamer") as ChunkStreamer).data
	var files := wd.open_files()
	var info_at := func(p: Vector2) -> int:
		var c := Vector2i((p / float(wd.chunk_px())).floor())
		var t := Vector2i((p / float(wd.tile_size)).floor()) - c * wd.chunk_size
		return int(wd.read_chunk(c, files).info[t.y * wd.chunk_size + t.x])
	var big: Array = mm.solid[0]
	for r in mm.solid:
		if r[2] * r[3] > big[2] * big[3]:
			big = r
	var mid := Vector2(mm.origin[0] + big[0] + big[2] / 2.0, mm.origin[1] + big[1] + big[3] / 2.0)
	var front := Vector2(mm.hole[0], mm.hole[1] + 32)
	var clear := Rect2(mm.clear[0], mm.clear[1], mm.clear[2], mm.clear[3])
	var on_top := 0
	for cy in range(int(clear.position.y) / wd.chunk_px(), int(clear.end.y) / wd.chunk_px() + 1):
		for cx in range(int(clear.position.x) / wd.chunk_px(), int(clear.end.x) / wd.chunk_px() + 1):
			for o in wd.read_chunk(Vector2i(cx, cy), files).objects:
				if o.kind in ["tree", "prop"] and clear.has_point(o.position):
					on_top += 1
	_check("mina: monte sólido nos chunks, sem árvore em cima, boca alcançável",
		info_at.call(mid) & WorldData.INFO_SOLID != 0 and info_at.call(front) & WorldData.INFO_SOLID == 0
		and on_top == 0 and mine.find_children("*", "StaticBody2D", true, false).is_empty(),
		[mid, front, on_top])
	var mq: Dictionary = GameData.quests["sombras_mina"].duplicate(true)
	var mflags: Dictionary = GameData.world_flags.duplicate()
	var mnodes: Dictionary = QuestDB.get_quest("sombras_mina").nodes
	GameData.world_flags.merge(mnodes.mina_vendida.rewards.world_flag, true)   # o que o JSON grava
	qs.changed.emit("sombras_mina")
	_check("mina: vendida a Osvaldo, mancha fica", MineSite.river_stained() and mine._amount == 1.0)
	GameData.world_flags.merge(mnodes.mina_selada.rewards.world_flag, true)
	qs.changed.emit("sombras_mina")
	mine._apply()
	_check("mina: fechada, mancha some e entrada tapada", not MineSite.river_stained()
		and mine._state == "selada" and mine._pieces.get_child(0).texture.resource_path.contains("pecas_selada"))
	GameData.quests["sombras_mina"] = mq
	GameData.world_flags = mflags
	mine._amount = 1.0
	mine._apply()
	# save antigo (goblins fora da mina, mortos) + JSON novo: o save guarda só o progresso
	var sy_bak: Dictionary = GameData.quests["sombras_mina"].duplicate(true)
	GameData.quests["sombras_mina"].merge({"status": "active", "node": "combate_mina",
		"path": ["combate_mina"], "interacts": [{"id": "livro_caixa", "done": true, "x": 1.0, "y": 1.0}],
		"enemies": [{"tag": "goblins_mina", "enemy": "goblin", "place": "mina", "left": 0, "x": 16756.0, "y": 8622.0}]}, true)
	qs._sync_with_data("sombras_mina")
	var sy: Dictionary = GameData.quests["sombras_mina"]
	var sy_g: Dictionary = sy.enemies.filter(func(e): return e.tag == "goblins_mina")[0]
	var sy_l: Dictionary = sy.interacts.filter(func(e): return e.id == "livro_caixa")[0]
	_check("missão: save antigo segue o JSON e guarda só o progresso",
		sy_g.bid == "mina_velha" and int(sy_g.left) == 0 and not sy_g.has("place")
		and sy_l.done and sy_l.bid == "mina_velha"
		and sy.enemies.any(func(e): return e.tag == "goblins_ponte" and int(e.left) == 3)
		and sy.interacts.any(func(e): return e.id == "caderno_mineiro"), sy.enemies)
	GameData.quests["sombras_mina"] = sy_bak
	# tags: ação especial fica na memória permanente, achável direto pela tag
	var tg_bak: Dictionary = GameData.player_tags.duplicate(true)
	PlayerLog.add("interact", {"id": "monolito_fluxo", "quest": "sombras_mina", "tags": ["monolito", "fluxo"]})
	for _i in PlayerLog.MAX_ENTRIES + 5:
		PlayerLog.add("walk", {"n": _i})
	_check("tags: monólito lembrado depois de o registro encher",
		PlayerLog.has_tag("monolito") and PlayerLog.has_tag("interact:monolito_fluxo")
		and int(PlayerLog.tag_info("fluxo").n) == 1
		and DialogueRules.check({"tag": ["monolito"]}, {"player_tags": GameData.player_tags})
		and not DialogueRules.check({"not_tag": ["monolito"]}, {"player_tags": GameData.player_tags}))
	GameData.player_tags = tg_bak
	# formato v3: agenda, desconfiado/notado, pensamento, "está ali"
	var sch_q: Dictionary = QuestDB._quests["sombras_mina"]
	var sch_qbak := sch_q.duplicate(true)
	var sch_sbak: Dictionary = GameData.quests["sombras_mina"].duplicate(true)
	sch_q["schedules"] = [{"actor": "mercador", "from": 21, "to": 24, "x": 16756, "y": 8584,
		"offset": [-10, 0], "secret": true, "on_spotted": {"set": {"flagrado": 1}}}]
	sch_q["notices"] = [{"id": "teste_luz", "x": player.global_position.x, "y": player.global_position.y,
		"radius": 50, "text": "Parece que tem uma luz vindo daqui...", "fact": "teste_viu_luz"}]
	qs._sched_cache.clear()
	var sch_b: Dictionary = mgr.block_for(mgr.def_of("brasa_osvaldo"), 22.0)
	_check("agenda: Osvaldo vai à mina à noite", sch_b.has("quest") and bool(sch_b.secret)
		and (sch_b.points[0] as Vector2).distance_to(Vector2(16746, 8584)) < 1.0, sch_b)
	_check("agenda: de dia segue a rotina", not mgr.block_for(mgr.def_of("brasa_osvaldo"), 10.0).has("quest"))
	var sch_npc: VillagerNpc = mgr._make_spawn(mgr.def_of("brasa_osvaldo"))
	var sch_snap := sch_npc.state.to_dict()
	sch_npc.block = sch_b
	mgr.spotted(sch_npc)
	_check("notado: grava, reage e roda on_spotted", mgr.spotted_in_block(sch_npc)
		and sch_npc.state.flags.has("spied_day") and str(PlayerLog.recent(1, "spotted")[0].get("d", {}).get("ref", "")) == "mercador"
		and int(QuestRules.state("sombras_mina").vars.get("flagrado", 0)) == 1)
	qs._update_notices()
	_check("pensamento: aparece ao chegar perto", "teste_luz" in QuestRules.state("sombras_mina").get("noticed", [])
		and player._think_bubble != null and player._think_bubble.showing())
	_check("onde está: direção", NpcManager.direction_word(Vector2(100, 0)) == "leste"
		and NpcManager.direction_word(Vector2(0, -100)) == "norte")
	var sch_clean := NpcState.from_dict(sch_snap)
	for k in sch_snap:
		sch_npc.state.set(k, sch_clean.get(k))
	mgr.commit(sch_npc.state)
	mgr.npcs.erase("brasa_osvaldo")
	sch_npc.queue_free()
	GameData.knows.erase("teste_viu_luz")
	QuestDB._quests["sombras_mina"] = sch_qbak
	GameData.quests["sombras_mina"] = sch_sbak
	qs._sched_cache.clear()
	var brida_def: NpcDef = mgr.def_of("brasa_brida")
	var brida: VillagerNpc = mgr.npcs.get("brasa_brida", null)
	var temp_brida := false
	if brida == null and brida_def:
		brida = mgr._make_spawn(brida_def)
		temp_brida = true
	if brida:
		var bsnap := brida.state.to_dict()
		var bopts := mgr.options_for(brida).map(func(t): return str(t.get("id", "")))
		var brep: Dictionary = mgr.run_topic(brida, "q_mina_encontrada")
		_check("gatilho: conversa explica o motivo e revela a missão",
			"q_mina_encontrada" in bopts and not qs.is_unknown("sombras_mina")
			and QuestRules.node("sombras_mina") in ["ouvir_brida", "investigar_mina"]
			and str(QuestRules.state("sombras_mina").get("actors", {}).get("guarda", "")) == "brasa_brida"
			and str(brep.get("text", "")) != "", [bopts, brep])
		var bclean := NpcState.from_dict(bsnap)
		for k in bsnap:
			brida.state.set(k, bclean.get(k))
		if temp_brida:
			brida.queue_free()
	else:
		_check("gatilho: guarda Brida disponível para explicar a mina", false, "brasa_brida")
	player.global_position = saved_pos
	GameData.knows = saved_knows2
	GameData.quests.clear()
	npc.def.role = old_role
	var restored := NpcState.from_dict(saved_npc)
	npc.state.relation_to_player = restored.relation_to_player
	npc.state.trust = restored.trust
	npc.state.asked = restored.asked
	npc.state.flags = restored.flags
	GameData.knows = saved_knows
	mgr.dialogue.open(npc)
	await get_tree().process_frame
	_check("conversa: abre sem pausar e mostra balão",
		mgr.dialogue.is_open() and npc.bubble.showing() and not get_tree().paused)
	var unknown_options: Array = mgr.options_for(npc)
	_check("conversa: desconhecido não vê novidades",
		not unknown_options.any(func(t): return str(t.get("id", "")) == "news"))
	npc.state.relation_to_player = 12
	npc.state.talk_days = 2
	npc.state.flags["introduced"] = true
	npc.state.flags["knows_player_name"] = true
	var known_options: Array = mgr.options_for(npc)
	_check("conversa: relação 12 e dois dias vê novidades",
		known_options.any(func(t): return str(t.get("id", "")) == "news"))
	npc.state.relation_to_player = 0
	npc.state.talk_days = 1
	npc.state.trust = 0
	npc.state.flags.erase("knows_player_name")
	npc.state.asked.erase("need")
	npc.state.asked.erase("need_help")
	var need_reply: Dictionary = mgr.run_topic(npc, "need")
	_check("conversa: pouca confiança abre cadeia de pedido",
		"need_explain" in need_reply.next, need_reply)
	mgr.apply_effects(npc, {"start_request": true})
	var req = npc.state.flags.get("request")
	_check("conversa: pedido de item", req is Dictionary and int(req.item) > 0, req)
	if req is Dictionary:
		player.collect_item(int(req.item), int(req.qty))
		var money0 := player.money
		var delivered: Dictionary = mgr.run_topic(npc, "deliver")
		_check("conversa: entregar aumenta dinheiro", player.money > money0, delivered)
	var inline_opts: Array = mgr.options_for(npc, [{"label": "Desde quando?", "replies": [{"text": "Faz uma semana."}]}])
	_check("conversa: continuação escrita na própria fala",
		inline_opts.size() == 1 and mgr.topic_label(npc, inline_opts[0]) == "Desde quando?"
		and mgr.run_topic(npc, str(inline_opts[0].id)).text == "Faz uma semana.", inline_opts)
	_check("conversa: assunto encerrado sai do menu",
		not mgr.options_for(npc, [], false, {"chat": true}).any(func(t): return str(t.get("id", "")) == "chat"))
	var said := {}
	for i in 8:
		said[mgr.run_topic(npc, "chat", false).text] = true
	_check("conversa: conversar não repete a mesma fala", said.size() >= 4, said.keys())
	GameData.knows.erase("x")
	mgr.apply_effects(npc, {"learn": "x"})
	_check("conversa: aprender fato", GameData.knows.has("x"), GameData.knows)
	# memória (matriz): quem sabe o nome não pergunta de novo
	var saved_flags: Dictionary = npc.state.flags.duplicate(true)
	var saved_days := npc.state.talk_days
	var saved_log: Array = GameData.world_log.duplicate(true)
	var saved_log_seq := GameData.world_log_seq
	npc.state.talk_days = 0
	npc.state.flags["knows_player_name"] = true
	var asked_again := []
	for i in 12:
		var o: Dictionary = mgr.run_topic(npc, "_open", false)
		if NpcManager.asks_name(o.text):
			asked_again.append(o.text)
	_check("memória: sabe o nome e não pergunta quem é", asked_again.is_empty(), asked_again)
	npc.state.trust = 0
	npc.state.flags["introduced"] = false
	var who: Dictionary = mgr.run_topic(npc, "who_are_you", false)
	_check("memória: 'quem é você?' não volta desconfiado para quem já sabe o nome",
		not NpcManager.asks_name(who.text) and who.text != "", who)
	_check("memória: detecta pergunta de nome",
		NpcManager.asks_name("Não te conheço. Nome?") and NpcManager.asks_name("E você, quem é?")
		and not NpcManager.asks_name("Bom dia. Tá cedo, hein."))
	# A matriz global não é um diário de ações: dash, visita, dano comum e
	# conversa normal ficam fora dela. A conversa continua registrada no estado
	# individual do NPC (talk_days/flags/memory).
	var matrix_before := GameData.world_log.size()
	for noisy_type in ["dash", "visit", "npc_hurt", "talk", "ask"]:
		mgr.record_event(noisy_type, {}, npc.global_position)
	_check("matriz: ignora ações e conversas comuns", GameData.world_log.size() == matrix_before,
		GameData.world_log.slice(matrix_before))
	var plain_def: NpcDef = null
	for candidate in mgr._village(npc.def.village).npcs:
		if candidate.id != npc.def.id and candidate.role != "leader" and not mgr.is_key_person(candidate.id):
			plain_def = candidate
			break
	if plain_def:
		mgr.record_event("introduced", {"npc": plain_def.id}, npc.global_position, "", [plain_def.id])
		_check("matriz: conversa com NPC comum não vira notícia", GameData.world_log.size() == matrix_before)
	var key_def: NpcDef = mgr.leader_of(npc.def.village)
	if key_def:
		mgr.record_event("introduced", {"npc": key_def.id}, npc.global_position, "", [key_def.id])
		_check("matriz: conversa com pessoa chave vira notícia",
			GameData.world_log.any(func(e): return e.type == "introduced" and e.data.get("npc", "") == key_def.id))
	var rep_before := NpcManager.rep_of(npc.def.village)
	GameData.village_rep[npc.def.village] = -49
	mgr.add_rep(npc.def.village, "hit_npc")
	_check("matriz: registra quando a vila passa a odiar", GameData.world_log.any(func(e): return e.type == "hated"), GameData.world_log)
	GameData.village_rep[npc.def.village] = rep_before
	GameData.world_log.resize(matrix_before)
	GameData.world_log_seq = saved_log_seq
	# pilar 5: registro do jogador + diretor do mundo
	GameData.player_log.clear()
	PlayerLog.add("action", {"action": "fireball"})
	PlayerLog.add("action", {"action": "fireball"})
	_check("registro: ações repetidas viram uma entrada com contador",
		GameData.player_log.size() == 1 and int(GameData.player_log[0].get("x", 1)) == 2
		and PlayerLog.count("action:fireball") >= 2.0, GameData.player_log)
	var dir_node = get_tree().get_first_node_in_group("world").get_node_or_null("WorldDirector")
	_check("diretor: events.json lido", dir_node != null and not dir_node.events.is_empty())
	if dir_node:
		var vid0 := npc.def.village
		var today0: int = mgr.day_number()
		GameData.village_sim.erase(vid0)
		dir_node.sim_state(vid0, today0 - 3)
		var got: Array = dir_node.simulate(vid0, today0 - 2, today0, true)
		var got2: Array = dir_node.simulate(vid0, today0 - 2, today0, true)
		_check("diretor: simulação offline registra eventos e é determinística (seed)",
			got.size() == got2.size() and got.size() <= int(dir_node.cfg.max_total)
			and int(GameData.village_sim[vid0].last_day) == today0
			and got.all(func(r): return r.type == "world_event" and r.place == vid0),
			got.map(func(r): return r.data.event))
		_check("registro: eventos do mundo não entram no registro do jogador",
			GameData.player_log.all(func(e): return e.t != "world_event"))
		# pilar 5: morte com causa, visitante, bebê, roubo, comida, comentário
		var rng := RandomNumberGenerator.new()
		rng.seed = 7
		var vdefs: Array = mgr._village(vid0).npcs
		var vill: NpcDef = null
		var merch: NpcDef = null
		for d in vdefs:
			if d.role == "villager" and vill == null and not mgr.is_quest_essential(d.id):
				vill = d
			if d.role == "merchant" and merch == null:
				merch = d
		var cen: Vector2 = mgr._village(vid0).center
		if vill:
			var only := {"id": "npc_died", "roles": ["villager"], "effects": {"remove_actor": true}}
			for d in vdefs:
				var st0: NpcState = mgr.state(d.id)
				st0.flags.erase("injured_day")
				mgr.commit(st0)
			var r0: Dictionary = dir_node._apply(vid0, only, today0, rng, cen, false)
			_check("morte: sem causa ninguém morre", r0.is_empty() and mgr.state(vill.id).alive)
			var sv: NpcState = mgr.state(vill.id)
			sv.flags["injured_day"] = today0 - 1
			mgr.commit(sv)
			var r1: Dictionary = dir_node._apply(vid0, only, today0, rng, cen, false)
			_check("morte: ferido sem cura morre e vai para a matriz",
				not r1.is_empty() and bool(r1.data.get("dead", false)) and r1.data.actor == vill.id
				and not mgr.state(vill.id).alive and mgr._person_dead(vill.id), r1)
			sv.alive = true
			sv.health = 1.0
			sv.flags.erase("dead")
			sv.flags.erase("injured_day")
			mgr.commit(sv)
			var ld0: NpcDef = mgr.leader_of(vid0)
			if ld0:
				var r2: Dictionary = dir_node._apply(vid0, {"id": "npc_died", "roles": ["leader"], "effects": {"remove_actor": true}}, today0, rng, cen, true)
				_check("morte: líder é protegido (vira ferimento)", mgr.state(ld0.id).alive and bool(r2.data.get("injured", false)))
			var r3: Dictionary = dir_node._apply(vid0, {"id": "stranger_arrived", "roles": ["villager"], "effects": {"spawn_visitor": true}}, today0, rng, cen, false)
			var vis_id := str(r3.data.get("visitor", ""))
			_check("visitante: chega com rotina de morador", vis_id != "" and mgr.def_of(vis_id) != null
				and GameData.world_actors.has(vis_id) and not mgr.def_of(vis_id).places.is_empty(), r3.data)
			dir_node._prune_actors(vid0, today0 + dir_node.VISIT_DAYS + 1)
			_check("visitante: vai embora depois de alguns dias", not GameData.world_actors.has(vis_id) and mgr.def_of(vis_id) == null)
			var r4: Dictionary = dir_node._apply(vid0, {"id": "birth", "roles": ["villager"], "effects": {"add_actor": true}}, today0, rng, cen, false)
			var par := str(r4.data.get("actor", ""))
			_check("nascimento: bebê no registro e na família", r4.data.has("baby")
				and mgr.state(par).flags.get("newborn") is Dictionary and "nasceu" in dir_node.event_text(r4), r4.data)
			GameData.world_actors.erase(str(r4.data.get("baby", "")))
		if merch:
			dir_node._apply(vid0, {"id": "theft", "roles": ["merchant"], "effects": {"item_lost": true}}, today0, rng, cen, false)
			_check("roubo: mercador fica sem estoque", WorldDirector.no_stock(vid0, today0))
			GameData.village_sim[vid0].erase("no_stock_until")
		GameData.village_sim[vid0]["food"] = -4
		var hungry_p := NpcManager.sell_price(ItemConfig.ID.WHEAT, vid0)
		GameData.village_sim[vid0]["food"] = 4
		var plenty_p := NpcManager.sell_price(ItemConfig.ID.WHEAT, vid0)
		GameData.village_sim[vid0]["food"] = 0
		_check("comida: fome paga o dobro, fartura metade", hungry_p == 4 and plenty_p == 1, [hungry_p, plenty_p])
		var dctx: Dictionary = mgr.context(npc)
		dctx["known_counts"] = {"boss_kill": 1, "far:boss_kill": 1}
		npc.state.flags.erase("deed_day")
		var dl: String = mgr.deed_line(npc, dctx)
		_check("matriz nas falas: NPC comenta o feito que sabe", dl != "" and dctx.deed == "boss_kill"
			and int(npc.state.flags.get("deed_day", -1)) == mgr.day_number(), dl)
	# missões: qualquer ação do jogo cumpre objetivo; chefe criado pela missão; pista; título anônimo
	var qs2 = mgr.quests
	if qs2:
		QuestDB.all()
		QuestDB._quests["_t_super"] = {"id": "_t_super", "title": "Segredo", "kind": "main", "anonymous": true,
			"start_node": "a", "actors": {}, "nodes": {
				"a": {"title": "Algo estranho", "text": "x", "objectives": [
					{"id": "pega", "type": "pick", "item": "WOOD", "qty": 2},
					{"id": "fala", "type": "event", "event": "map_open"}], "next": [{"to": "b"}]},
				"b": {"title": "Chefe", "places": {"toca": {"x": mgr.player.global_position.x + 200, "y": mgr.player.global_position.y}},
					"on_enter": {"spawn_enemy": [{"enemy": "ogre", "qty": 1, "place": "toca", "tag": "chefe_t", "boss": true, "hp_mult": 2}]},
					"objectives": [{"id": "mata", "type": "boss", "tag": "chefe_t"}], "next": [{"to": "fim"}]},
				"fim": {"end": "success", "title": "Fim", "text": "ok"}}}
		_check("missão: validador aceita os tipos novos", QuestDB.validate(QuestDB._quests["_t_super"]).is_empty(),
			QuestDB.validate(QuestDB._quests["_t_super"]))
		qs2.set_hint("_t_super", "Procure alguém no posto.")
		_check("missão: pista guardada antes de começar", qs2.hint_for("_t_super") != "" and GameData.quest_hints.has("_t_super"))
		qs2.start("_t_super")
		_check("missão anônima: título ??? no nó inicial", qs2.display_title("_t_super") == "???")
		PlayerLog.add("got_item", {"item": ItemConfig.ID.WOOD}, 2.0)
		PlayerLog.add("map_open")
		qs2.evaluate("_t_super")
		_check("missão: pegar item e evento genérico cumprem objetivos e avançam",
			qs2.state("_t_super").node == "b" and qs2.display_title("_t_super") == "Segredo", qs2.state("_t_super").node)
		var boss: Node = null
		for en in get_tree().get_nodes_in_group("enemies"):
			if str(en.get_meta("quest_tag", "")) == "chefe_t":
				boss = en
		_check("missão: spawn_enemy cria o chefe no lugar", boss != null)
		qs2.on_event("kill", {"type": "ogre", "tag": "chefe_t", "boss": true, "by_player": true})
		_check("missão: matar o chefe marcado conclui a missão", qs2.status("_t_super") == "done", qs2.status("_t_super"))
		if boss:
			boss.queue_free()
		# interagir (fechar/subir/cavar): ponto da missão, animação, objetivo e troca de visual
		var pp: Vector2 = mgr.player.global_position
		QuestDB._quests["_t_int"] = {"id": "_t_int", "title": "Portão", "start_node": "a", "actors": {}, "nodes": {
			"a": {"title": "Feche", "text": "x",
				"on_enter": {"interact": [{"id": "portao", "x": pp.x + 20, "y": pp.y, "label": "Fechar", "anim": "plant"}]},
				"objectives": [{"id": "fecha", "type": "interact", "target": "portao"}], "next": [{"to": "fim"}]},
			"fim": {"end": "success", "title": "Fim", "text": "ok"}}}
		_check("interagir: validador aceita", QuestDB.validate(QuestDB._quests["_t_int"]).is_empty(), QuestDB.validate(QuestDB._quests["_t_int"]))
		qs2.start("_t_int")
		var qi = qs2._interacts.get("_t_int:0")
		_check("interagir: ponto criado com rótulo do JSON", qi != null and qi.interact_label() == "Fechar")
		if qi:
			qi.work_done(mgr.player)
		qs2.evaluate("_t_int")
		_check("interagir: conclui objetivo e fica no save", qs2.status("_t_int") == "done" and bool(qs2.state("_t_int").interacts[0].get("done", false)), qs2.status("_t_int"))
		_check("interagir: entra no registro", PlayerLog.recent(5, "interact").size() > 0)
		if qi and is_instance_valid(qi):
			qi.queue_free()
		GameData.quests.erase("_t_int")
		QuestDB._quests.erase("_t_int")
		GameData.quests.erase("_t_super")
		GameData.quest_hints.erase("_t_super")
		QuestDB._quests.erase("_t_super")
	# matriz indexada: vidente de outra região e vila aliada sabem da morte, sem varrer o log
	var vs: Dictionary = GameData.world_manifest().get("villages", {})
	var va := ""
	var vb := ""
	var vfar := ""
	for a in vs:
		for b in vs:
			if a != b and str(vs[a].get("region", "")) == str(vs[b].get("region", "")) and va == "":
				va = a
				vb = b
	for c in vs:
		if va != "" and str(vs[c].get("region", "")) != str(vs[va].get("region", "")):
			vfar = c
	if va != "" and vfar != "":
		var keep_tally: Dictionary = GameData.world_tally.duplicate(true)
		var today: int = mgr.day_number()
		WorldMemory.tally_add({"type": "npc_dead", "place": va, "day": today - 5, "data": {}})
		var dA := NpcDef.new(); dA.village = vb; dA.role = "villager"
		var dF := NpcDef.new(); dF.village = vfar; dF.role = "villager"
		var dS := NpcDef.new(); dS.village = vfar; dS.role = "seer"
		var t0 := Time.get_ticks_usec()
		var ka: Dictionary = WorldMemory.known_counts(dA, today)
		var kf: Dictionary = WorldMemory.known_counts(dF, today)
		var ks: Dictionary = WorldMemory.known_counts(dS, today)
		var us := Time.get_ticks_usec() - t0
		_check("matriz: vila aliada sabe da morte de outra vila", int(ka.get("npc_dead", 0)) >= 1 and int(ka.get("far:npc_dead", 0)) >= 1, ka)
		_check("matriz: vila longe (não aliada) não sabe", int(kf.get("npc_dead", 0)) == int(keep_tally.get(vfar, {}).get("npc_dead", {}).get("n", 0)), kf)
		_check("matriz: vidente de outra região sabe", int(ks.get("npc_dead", 0)) >= 1, ks)
		_check("matriz: consulta em menos de 2 ms (%d us)" % us, us < 2000)
		GameData.world_tally = keep_tally
		WorldMemory._cache.clear()
	# plantação: semente escolhida, cresce, colhe produto e devolve sementes
	var plot: FarmPlot = null
	for f in get_tree().get_nodes_in_group("farm_tiles"):
		if f is FarmPlot and f.grow == 0:
			plot = f
			break
	if plot:
		var pl2: Player = mgr.player
		pl2.collect_item(ItemConfig.ID.SEED_NABO, 2)
		GameData.seed_choice = "nabo"
		var before := pl2.item_count(ItemConfig.ID.SEED_NABO)
		plot.work_done(pl2)
		var tufted := get_tree().get_nodes_in_group("farm_tiles").filter(func(f): return not f._tufts.is_empty()).size()
		_check("plantação: tufos de grama na borda do campo", tufted > 0, tufted)
		_check("plantação: planta a semente escolhida e gasta 1", plot.crop == "nabo" and plot.grow == 1 and pl2.item_count(ItemConfig.ID.SEED_NABO) == before - 1, plot.crop)
		_check("plantação: rótulo mostra a cultura", plot.interact_label().begins_with("Nabo"), plot.interact_label())
		var nab := pl2.item_count(ItemConfig.ID.NABO)
		plot.grow = 2
		plot.work_done(pl2)
		_check("plantação: colher dá o produto", pl2.item_count(ItemConfig.ID.NABO) > nab and plot.grow == 0)
		pl2.remove_item(ItemConfig.ID.NABO, pl2.item_count(ItemConfig.ID.NABO))
		pl2.remove_item(ItemConfig.ID.SEED_NABO, pl2.item_count(ItemConfig.ID.SEED_NABO))
		GameData.seed_choice = ""
	# rendição: guarda atrás do jogador + espaço -> escolta -> julgamento
	var jus = get_tree().get_first_node_in_group("justice")
	var ldr: NpcDef = mgr.leader_of(npc.def.village)
	_check("líder: toda vila com NPCs tem líder (prefeito/chefe/rei)",
		ldr != null and ldr.role == "leader" and ldr.role_label != "", ldr.role_label if ldr else "")
	var gdef: NpcDef = null
	for d in mgr._village(npc.def.village).npcs:
		if d.role == "guard":
			gdef = d
			break
	var gdefs: Array = []
	for d in mgr._village(npc.def.village).npcs:
		if d.role == "guard":
			gdefs.append(d)
	if gdefs.size() >= 2:
		# escolta: dois guardas saindo do mesmo lugar não se atravessam
		var pp0: Vector2 = mgr.player.global_position
		var ga: VillagerNpc = mgr.force_spawn(gdefs[0], pp0 + Vector2(20, 0))
		var gb: VillagerNpc = mgr.force_spawn(gdefs[1], pp0 + Vector2(26, 4))
		var dst: Vector2 = pp0 + Vector2(160, 0)
		ga.start_escort(dst + jus.ESCORT_SLOTS[0], 0)
		gb.start_escort(dst + jus.ESCORT_SLOTS[1], 1)
		var worst := INF
		for f in 240:
			ga._escort_step(1.0 / 60.0)
			gb._escort_step(1.0 / 60.0)
			mgr.player.global_position = (ga.position + gb.position) * 0.5 - Vector2(40, 0)
			if f > 60:
				worst = minf(worst, ga.position.distance_to(gb.position))
		_check("escolta: os dois guardas não se atravessam", worst >= NpcManager.NPC_RADIUS * 0.75
			and ga.escort_to != gb.escort_to, "%.1f" % worst)
		ga.stop_escort()
		gb.stop_escort()
		mgr.player.global_position = pp0
	if jus and gdef:
		var pl = mgr.player
		var g: VillagerNpc = mgr.force_spawn(gdef, pl.global_position + Vector2(30, 0))
		g.fight_target = pl
		var ok_s: bool = jus.surrender()
		_check("rendição: aceita, guarda escolta e ninguém ataca",
			ok_s and jus.escorting() and g.escort_to != Vector2.INF and g.fight_target == null
			and not mgr.player_hostile_to(g))
		var hq: String = mgr.hq_of(npc.def.village)
		if hq != "":
			var hq_door: Vector2 = mgr.door_of(hq)
			var locked_other := true
			var hq_open := false
			for dd in get_tree().get_nodes_in_group("interactables"):
				if dd is BuildingDoor and mgr.buildings.get(dd.building_id, {}).get("village", "") == npc.def.village:
					if dd.building_id == hq:
						hq_open = not dd.blocked()
					else:
						locked_other = locked_other and dd.blocked()
			_check("rendição: escolta vai até a porta do quartel e o líder espera lá dentro",
				jus.hq_id() == hq and g.escort_to.distance_to(hq_door) < 48.0
				and ldr.id in mgr.building_inside(hq) and not mgr.npcs.has(ldr.id), [hq, g.escort_to - hq_door])
			_check("rendição: só a porta do quartel abre", hq_open and locked_other)
			# entra no quartel: o líder está lá dentro, parado; não conta como fuga
			var back: Vector2 = pl.global_position
			var npc_def: NpcDef = npc.def
			world.enter_building.call_deferred(hq)
			for i in 300:
				if world.is_in_interior() and not world._entering:
					break
				await get_tree().process_frame
			await get_tree().create_timer(0.5).timeout
			var room_ldr = null
			if world.is_in_interior():
				for rn in world.interior.people():
					if rn.def.id == ldr.id:
						room_ldr = rn
			_check("quartel: o líder está lá dentro esperando",
				room_ldr != null and room_ldr.talking and jus._leader == room_ldr and jus.escorting() and jus._far_t == 0.0,
				[world.is_in_interior(), room_ldr])
			if world.is_in_interior():
				await world.exit_building()
			pl.global_position = back
			if not is_instance_valid(npc):          # o vaivém até o quartel pode tirar o NPC de teste
				npc = mgr.force_spawn(npc_def, back + Vector2(40, 0))
		var m0 := int(pl.money)
		pl.money = 1000
		var leader: VillagerNpc = mgr.force_spawn(ldr, pl.global_position + Vector2(10, 0))
		jus._leader = leader
		leader.talking = true
		_check("julgamento: espera a conversa com o líder sem pausar",
			not get_tree().paused and jus.leader_interaction_target() == leader)
		_check("julgamento: Espaço abre as opções sem pausar",
			jus.interact_with_leader() and jus._court_open and not get_tree().paused)
		jus._choose("fine")
		# O fim da escolta deve limpar qualquer estado transitório que possa
		# ter sobrevivido à rendição/julgamento.
		pl.is_attacking = true
		pl.is_charging = true
		pl.is_dodging = true
		pl.is_noc = true
		jus._finish("fine")
		_check("julgamento: multa paga, escolta encerrada, rep >= -10",
			not jus.escorting() and int(pl.money) < 1000 and NpcManager.rep_of(npc.def.village) >= -10
			and g.escort_to == Vector2.INF)
		_check("julgamento: líder deixa de ser convidado do quartel", not mgr.is_room_guest(ldr.id))
		_check("julgamento: ações do jogador são liberadas ao terminar",
			not get_tree().paused and not pl.is_attacking and not pl.is_charging
			and not pl.is_dodging and not pl.is_noc and pl.velocity == Vector2.ZERO)
		pl.money = m0
		var types := GameData.world_log.map(func(e): return e.type)
		_check("rendição: matriz e registro guardam rendição e julgamento",
			"surrender" in types and "judged" in types
			and not PlayerLog.recent(20, "surrender").is_empty() and not PlayerLog.recent(20, "judged").is_empty(), types)
	# evento visto por perto: a testemunha lembra; outro da vila só no dia seguinte
	GameData.world_log.clear()   # só o evento deste teste
	var ev: Dictionary = mgr.record_event("kill", {"enemy": "ogre"}, npc.global_position)
	var ctx_w: Dictionary = mgr.context(npc)
	_check("memória: testemunha lembra do ogro", "kill" in ctx_w.remembers and "kill" in ctx_w.saw, ctx_w.remembers)
	var other: NpcDef = null
	for d in mgr._village(npc.def.village).npcs:
		if d.id != npc.def.id and not d.id in ev.w:
			other = d
			break
	if other:
		var today := mgr.day_number()
		_check("memória: vila sabe no dia seguinte",
			not WorldMemory.knows(other, ev, today) and WorldMemory.knows(other, ev, today + 1))
	var far := NpcDef.new()
	far.id = "x_far"
	far.village = "nenhuma"
	far.role = "mage"
	_check("memória: vidente sabe de tudo", WorldMemory.knows(far, ev, mgr.day_number()))
	npc.state.flags.erase("remarked")
	var remark := mgr.memory_remark(npc)
	_check("memória: comenta o feito ao abrir conversa", remark != "", remark)
	var remark2 := mgr.memory_remark(npc)
	_check("memória: comenta só uma vez", remark2 == "", [remark2, mgr._latest_deed(npc, true)])
	npc.state.flags = saved_flags
	npc.state.talk_days = saved_days
	GameData.world_log = saved_log
	GameData.world_log_seq = saved_log_seq
	# nem todo NPC precisa de algo: sem necessidade, insistir não gera pedido
	var had_req = npc.state.flags.get("request")
	npc.state.flags.erase("request")
	var need := mgr.npc_need(npc)
	var ins: Dictionary = mgr.run_topic(npc, "need_push", false)
	if need == "":
		_check("necessidade: sem necessidade, insistir não gera pedido",
			not "accept_request" in ins.next and ins.text != "", [need, ins])
	else:
		_check("necessidade: com necessidade, pedido ou missão", ins.text != "", [need, ins])
	if had_req != null:
		npc.state.flags["request"] = had_req
	# bancos ligados: combate, acontecimento real, comércio
	var cb: Dictionary = mgr.pick_line("combat_bark", {"speaker": "wolf", "bark": "spot"}, ["speaker", "bark"])
	_check("falas: lobo avista o jogador", str(cb.get("tags", {}).get("bark", "")).contains("spot")
		and str(cb.get("tags", {}).get("speaker", "")).contains("wolf"), cb)
	var wr: Dictionary = mgr.pick_line("world_reaction", {"event": "monster_attack", "event_recent": "monster_attack"}, ["!event"])
	_check("falas: reação só ao acontecimento certo", str(wr.get("tags", {}).get("event", "")).contains("monster_attack"), wr)
	_check("falas: detecta nome inventado", NpcManager._names_someone("Um bicho entrou aqui e feriu o Darian.")
		and not NpcManager._names_someone("Um bicho rondou a cerca ontem."))
	var old_role2: String = npc.def.role
	var money0b: int = player.money
	npc.def.role = "merchant"
	player.money = 20
	var pots0: int = player.item_count(ItemConfig.ID.HEALTH_POTION)
	mgr.run_topic(npc, "trade_buy")
	_check("comércio: comprar poção", player.money == 20 - NpcManager.TRADE_BUY_PRICE
		and player.item_count(ItemConfig.ID.HEALTH_POTION) == pots0 + 1, player.money)
	player.collect_item(ItemConfig.ID.WOOD, 3)
	var m1: int = player.money
	mgr.run_topic(npc, "trade_sell")
	_check("comércio: vender madeira", player.money > m1 and player.item_count(ItemConfig.ID.WOOD) == 0, player.money - m1)
	npc.def.role = old_role2
	player.money = money0b
	_check("falas: 'E amanhã?' usa o banco novo", mgr.run_topic(npc, "weather_more", false).text != "")
	var nearby := player.global_position
	player.global_position = npc.global_position + Vector2(100, 0)
	await get_tree().process_frame
	_check("conversa: afastar fecha", not mgr.dialogue.is_open())
	player.global_position = nearby
	mgr.commit(npc.state)
	_check("npcs: estado vai para o save", GameData.to_dict().get("npcs", {}).has(npc.def.id))
	# descoberta de nomes: não oferece dizer o nome se já sabe; deixa perguntar o do NPC
	var saved_conv_flags: Dictionary = npc.state.flags.duplicate(true)
	var saved_conv_asked: Dictionary = npc.state.asked.duplicate(true)
	var saved_conv_rel := npc.state.relation_to_player
	var saved_conv_trust := npc.state.trust
	var saved_conv_days := npc.state.talk_days
	npc.state.flags = {"knows_player_name": true}
	npc.state.asked.clear()
	var name_ids: Array = mgr.options_for(npc).map(func(t): return str(t.get("id", "")))
	_check("conversa: sabendo o nome do jogador ainda pergunta o do NPC",
		"who_are_you" in name_ids and not "my_name" in name_ids, name_ids)
	_check("conversa: não usa {player} antes de conhecer o nome",
		not NpcManager._fits({"intent": "greeting", "text": "Oi, {player}."}, {"player_name_known": false})
		and NpcManager._fits({"intent": "introduce_player_reply", "text": "Prazer, {player}."}, {"player_name_known": false}))
	npc.state.flags = saved_conv_flags
	npc.state.asked = saved_conv_asked
	npc.state.relation_to_player = saved_conv_rel
	npc.state.trust = saved_conv_trust
	npc.state.talk_days = saved_conv_days
	# fofoca e localização de pessoas (Tomé, peça de missão)
	var saved_people: Dictionary = GameData.known_people.duplicate(true)
	var saved_knows3: Dictionary = GameData.knows.duplicate(true)
	var saved_quests3: Dictionary = GameData.quests.duplicate(true)
	var saved_log3: Array = GameData.world_log.duplicate(true)
	GameData.known_people.clear()
	GameData.knows.clear()
	GameData.quests.clear()
	GameData.world_log.clear()
	if mgr.quests:
		mgr.quests.start("sombras_mina", null, "mina_encontrada")
		_check("matriz: achar a mina sozinho não revela Brida nem Osvaldo",
			GameData.quests.has("sombras_mina") and not GameData.known_people.has("brasa_brida")
			and not GameData.known_people.has("brasa_osvaldo"), GameData.known_people)
		GameData.quests.clear()
		GameData.known_people.clear()
		GameData.world_log.clear()
	var tome_def: NpcDef = mgr.def_of("brasa_tome")
	var osv_def: NpcDef = mgr.def_of("brasa_osvaldo")
	var sera_def: NpcDef = mgr.def_of("brasa_seer_sera")
	var osv: VillagerNpc = mgr.npcs.get("brasa_osvaldo", null)
	var temp_osv := false
	if osv == null and osv_def:
		osv = mgr._make_spawn(osv_def)
		temp_osv = true
	if osv:
		var osv_snap := osv.state.to_dict()
		osv.state.relation_to_player = 60
		osv.state.flags = {}
		osv.state.asked.clear()
		var g_entry := {}
		for i in 60:
			g_entry = mgr._person_gossip_entry(osv, mgr.context(osv))
			if not g_entry.is_empty():
				break
		_check("fofoca: morador menciona Tomé sem entregar o fato",
			not g_entry.is_empty() and str(g_entry.get("text", "")).contains("Tomé")
			and not (g_entry.get("effects", {}) as Dictionary).has("learn")
			and str(g_entry.get("text", "")) in tome_def.rumor_lines, g_entry)
		var lia_def := mgr.def_of("brasa_villager_lia")
		_check("fofoca: sem rumor_lines não inventa frase genérica",
			lia_def != null and mgr._gossip_line(osv, lia_def) == "")
		if not g_entry.is_empty():
			mgr.apply_effects(osv, g_entry.get("effects", {}))
			PlayerLog.add("npc_said", {"npc": osv.def.id, "text": str(g_entry.text)})
		_check("fofoca: pessoa mencionada fica registrada, fato ainda não",
			GameData.known_people.has("brasa_tome") and not GameData.knows.has("luz_mina_velha"),
			GameData.known_people)
		_check("fofoca: oferta imediata para perguntar onde está",
			not (g_entry.get("next", []) as Array).is_empty()
			and str((g_entry.next[0] as Dictionary).get("id", "")) == "ask_about:brasa_tome", g_entry)
		# Se a pessoa de fofoca morrer, a matriz conserva o fato e transforma a
		# pergunta de localização em uma pergunta sobre o falecimento.
		var ask_opts: Array = mgr.options_for(osv)
		var ask_topic: Dictionary = {}
		for t in ask_opts:
			if str(t.get("id", "")) == "ask_about:brasa_tome":
				ask_topic = t
				break
		_check("conversa: oferece perguntar onde está Tomé",
			not ask_topic.is_empty() and mgr.topic_label(osv, ask_topic).contains("Tomé"),
			ask_opts.map(func(t): return str(t.get("id", ""))))
		var tome_npc: VillagerNpc = mgr.npcs.get("brasa_tome", null)
		var temp_tome := false
		if tome_npc == null and tome_def:
			tome_npc = mgr._make_spawn(tome_def)
			temp_tome = true
		if tome_npc:
			var tome_snap := tome_npc.state.to_dict()
			var tome_known_snap: Dictionary = (GameData.known_people.get("brasa_tome", {}) as Dictionary).duplicate(true)
			tome_npc.state.alive = false
			mgr.commit(tome_npc.state)
			mgr._mark_person_dead("brasa_tome")
			var dead_follow: Array = mgr.options_for(osv, g_entry.get("next", []), false, {}, false)
			var dead_root: Array = mgr.options_for(osv).map(func(t): return str(t.get("id", "")))
			var dead_topic: Dictionary = dead_follow[0] if not dead_follow.is_empty() else {}
			var dead_reply: Dictionary = mgr.run_topic(osv, "ask_about:brasa_tome")
			var after_dead_root: Array = mgr.options_for(osv).map(func(t): return str(t.get("id", "")))
			_check("fofoca: matriz reconhece falecimento ao perguntar",
				"ask_about:brasa_tome" in dead_root
				and str(dead_topic.get("label", "")).contains("O que aconteceu")
				and str(dead_reply.text).contains("falecimento")
				and not "ask_about:brasa_tome" in after_dead_root, [dead_follow, dead_root, dead_reply, after_dead_root])
			GameData.known_people["brasa_tome"] = tome_known_snap
			var tome_dead_clean := NpcState.from_dict(tome_snap)
			for k in tome_snap:
				tome_npc.state.set(k, tome_dead_clean.get(k))
			var lead: Dictionary = mgr.run_topic(tome_npc, "q_mina_rumor")
			_check("fofoca: ir ao Tomé revela o fato e aponta a Brida",
				lead.text.contains("Brida") and GameData.knows.has("luz_mina_velha"), lead)
			PlayerLog.add("npc_said", {"npc": "brasa_tome", "text": str(lead.text)})
			_check("matriz: Tomé citou Brida na fala, Brida fica conhecida por ele",
				str((GameData.known_people.get("brasa_brida", {}) as Dictionary).get("from", "")) == "brasa_tome",
				GameData.known_people.get("brasa_brida", {}))
			mgr.on_talked(tome_npc)
			_check("conversa: falar com a pessoa marca encontro no save",
				mgr._person_met("brasa_tome")
				and bool(((GameData.to_dict().get("known_people", {}) as Dictionary).get("brasa_tome", {}) as Dictionary).get("met", false)),
				GameData.known_people)
			var ask_ids_after: Array = mgr.options_for(osv).map(func(t): return str(t.get("id", "")))
			_check("conversa: depois de achar Tomé não pergunta mais onde ele está",
				not "ask_about:brasa_tome" in ask_ids_after, ask_ids_after)
			var quest_snap: Dictionary = GameData.quests.duplicate(true)
			GameData.quests["sombras_mina"] = {"status": "active", "node": "ouvir_brida", "actors": {}}
			GameData.known_people.erase("brasa_osvaldo")
			PlayerLog.add("quest", {"quest": "sombras_mina", "node": "ouvir_brida", "text": str(QuestDB.get_quest("sombras_mina").nodes.ouvir_brida.text)})
			var qask: Array = mgr.options_for(tome_npc).map(func(t): return str(t.get("id", "")))
			_check("conversa: missão ativa oferece perguntar sobre Osvaldo a Tomé",
				"ask_about:brasa_osvaldo" in qask, qask)
			var tracked_before := str(GameData.quest_tracked)
			GameData.quest_tracked = "sombras_mina"
			GameData.quests["sombras_mina"] = {"status": "active", "node": "ouvir_brida", "actors": {}}
			GameData.quests["brasa_defesa"] = {"status": "active", "node": "concluir",
				"actors": {"leader": "brasa_lider"}}
			var mission_people: Array = mgr._quest_talk_people("brasa")
			_check("missão: alvo rastreado aponta Osvaldo sem misturar o prefeito",
				"brasa_osvaldo" in mission_people and not "brasa_lider" in mission_people, mission_people)
			GameData.quest_tracked = tracked_before
			GameData.quests["sombras_mina"] = {"status": "active", "node": "ouvir_brida", "actors": {}}
			var essential_def: NpcDef = mgr.def_of("brasa_brida")
			if essential_def:
				var essential_npc: VillagerNpc = mgr.npcs.get(essential_def.id, null)
				var temp_essential := false
				if essential_npc == null:
					essential_npc = mgr._make_spawn(essential_def)
					temp_essential = true
				var essential_snap := essential_npc.state.to_dict()
				essential_npc.state.alive = true
				essential_npc.state.health = 0.01
				essential_npc._hurt_left = 0.0
				var hit_source := Node2D.new()
				essential_npc.take_hit(100.0, hit_source)
				hit_source.free()
				_check("missão: NPC essencial toma dano mas não morre",
					mgr.is_quest_essential(essential_def.id) and essential_npc.state.alive
					and essential_npc.state.health < NpcManager.ESSENTIAL_HP
					and essential_npc.state.health > 0.0, essential_npc.state.health)
				var essential_clean := NpcState.from_dict(essential_snap)
				for k in essential_snap:
					essential_npc.state.set(k, essential_clean.get(k))
				if temp_essential:
					essential_npc.queue_free()
			GameData.quests = quest_snap
			var tclean := NpcState.from_dict(tome_snap)
			for k in tome_snap:
				tome_npc.state.set(k, tclean.get(k))
			if temp_tome:
				tome_npc.queue_free()
		else:
			_check("conversa: Tomé disponível", false, "brasa_tome")
		var oclean := NpcState.from_dict(osv_snap)
		for k in osv_snap:
			osv.state.set(k, oclean.get(k))
		if temp_osv:
			osv.queue_free()
	else:
		_check("fofoca: Osvaldo disponível", false, "brasa_osvaldo")
	var sera: VillagerNpc = mgr.npcs.get("brasa_seer_sera", null)
	var temp_sera := false
	if sera == null and sera_def:
		sera = mgr._make_spawn(sera_def)
		temp_sera = true
	if sera and tome_def:
		var sera_snap := sera.state.to_dict()
		sera.state.flags = {}
		sera.state.asked.clear()
		var where := mgr.whereabout_text(tome_def)
		var where_reply: Dictionary = mgr.run_topic(sera, "ask_about:brasa_tome")
		_check("localização: vidente informa onde Tomé está",
			where.contains("Tomé?") and where.contains("Agora está")
			and where_reply.text.contains(where), [where, where_reply])
		var dunno: Dictionary = mgr._person_where_entry(sera, "brasa_tome", {"relation": "rival"})
		_check("localização: quem não sabe não inventa",
			str(dunno.get("text", "")).contains("Tomé")
			and not str(dunno.get("text", "")).contains("Agora está"), dunno)
		_check("conversa: pessoas conhecidas vão para o save",
			(GameData.to_dict().get("known_people", {}) as Dictionary).has("brasa_tome"))
		var sclean := NpcState.from_dict(sera_snap)
		for k in sera_snap:
			sera.state.set(k, sclean.get(k))
		if temp_sera:
			sera.queue_free()
	else:
		_check("localização: vidente Sera disponível", false, "brasa_seer_sera")
	GameData.known_people = saved_people
	GameData.knows = saved_knows3
	GameData.quests = saved_quests3
	GameData.world_log = saved_log3
	dn.set_hour(12.0)

# Dormir pula a noite (NPCs mudam de lugar): roda por último
func _check_sleep(world: Node, player: Player) -> void:
	# dormir: uma regra (World.sleep) — pula até 6h do dia seguinte, cura, registra e salva o relógio
	var sl_dn = world.day_night
	var sl_off := GameData.clock_offset
	var sl_freeze: float = sl_dn.freeze_hour
	sl_dn.freeze_hour = -1.0
	sl_dn.set_hour(22.0)
	var sl_day: int = sl_dn.day_number()
	for e in get_tree().get_nodes_in_group("enemies"):
		e.queue_free()
	await get_tree().process_frame
	player.health = 1
	var sl_ok: bool = await world.sleep()
	_check("dormir: acorda 6h do dia seguinte, curado e registrado",
		sl_ok and sl_dn.day_number() == sl_day + 1 and absf(sl_dn.hour - 6.0) < 0.05
		and player.health == player.max_health and PlayerLog.has_tag("dormiu")
		and GameData.to_dict().get("clock_offset", null) != null, [sl_dn.day_number(), sl_day, sl_dn.hour])
	GameData.clock_offset = sl_off
	sl_dn.freeze_hour = sl_freeze
