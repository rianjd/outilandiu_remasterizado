extends "res://tests/efeitos_regras.gd"
# Quem cai (scripts/common/Queda.gd) e a árvore que tomba (ChoppableTree).
# Rodar: res://tests/QuedasRegras.tscn -- --saves-dir=<pasta nova>. env QUAL: uma parte só (nome da função).
# FOTOS=<pasta> (com janela): grava as capturas de cada um.

const PARTES := ["folhas", "gente", "lugares", "jogador", "bichos", "arvores", "volta", "save"]      # e "album", só pedido
const POVOS := ["dude", "anao", "mage", "fairy", "dragon", "ambaro", "aurino", "brennan", "cauri", "cinzento", "ferano", "ferrugem", "glaciani",
	"ignari", "lunari", "marechal", "musgari", "pedrino", "ribeirino", "salino", "sibilantes", "umbrali", "velados", "verdanos", "vultari"]
const CLAREIRA := Vector2(48690, 17422)
const VELHOS := ["ogre", "minotaur", "goblin_barbarian", "goblin_hunter", "goblin_king", "goblin_poison", "goblin_rogue", "goblin_warrior"]
const SO_UMA := ["skeleton_1", "skeleton_2", "skeleton_3", "skeleton_4"]      # desmontam: aprovados, servem a qualquer lado
const LOBO := ["wolf"]                                                         # o novo vem com o rework
var fotos := OS.get_environment("FOTOS")

func _init() -> void:
	limite = 600.0

func _run() -> void:
	seed(5)
	await _abre()
	world.day_night.freeze_hour = 11.0
	world.day_night.set_hour(11.0)
	var qual := OS.get_environment("QUAL")
	for p in (PARTES if qual == "" else Array(qual.split(","))):
		await call("_" + p)
	print("QUEDAS ", "tudo certo" if falhas == 0 else "%d FALHA(S)" % falhas)
	get_tree().quit(int(falhas > 0))

func _foto(nome: String) -> void:
	if fotos == "":
		return
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(fotos.path_join(nome + ".png"))

func _corpos() -> Array:
	return get_tree().get_nodes_in_group(Queda.GRUPO).filter(func(q): return not q.is_queued_for_deletion())

func _limpa() -> void:
	for n in _corpos() + get_tree().get_nodes_in_group("enemies"):
		n.free()

# Quem ainda não tem morte, por direção
func _folhas() -> void:
	var sem := []
	var tortas := []
	var n := 0
	for id in SpriteLibrary.all_ids().filter(func(i): return not "/" in i and not i.ends_with("_mao")):
		var propria := Queda.folha(id)
		var fr := SpriteLibrary.load_character(propria if propria != "" else id).frames
		var bicho: bool = id in VELHOS or propria == ""
		if id in SO_UMA + LOBO:
			continue
		n += 1
		for d in (SpriteLibrary.DIR_NAMES if not id in ["ogre", "minotaur"] else ["down", "up", "left", "right"]):
			for a in (["death"] if bicho else ["death", "desmaio", "respira"]):
				if not fr.has_animation("%s_%s" % [a, d]):
					sem.append("%s %s_%s" % [id, a, d])
	_check("todo corpo tem morte (e gente, desmaio) em todas as direções", sem.is_empty(), "%d corpos; sem: %s; só a de sempre: %s" % [n, sem.slice(0, 20), LOBO])
	for id in SpriteLibrary.all_ids("equip/").filter(func(i): return SpriteLibrary.load_character(i).frames.has_animation("idle_down")):
		if Queda.folha(id) == "":
			tortas.append(id)
	_check("toda peça de vestir tem a folha da queda", tortas.is_empty(), tortas.slice(0, 20))

func _gente_de(povo: String, onde: Vector2, equip := {}, i := 0) -> VillagerNpc:
	var mgr = world.npc_manager
	var d := NpcDef.new()
	d.id = "teste_%s_%d" % [povo, i]
	d.role = "farmer"
	d.village = mgr.villages.keys()[0]
	d.display_name = "Teste"
	d.sex = ["m", "f"][i % 2]
	d.look = {"body": povo, "equip": equip}
	var g := VillagerNpc.new()
	g.def = d
	g.state = NpcState.new()
	g.state.npc_id = d.id
	g.manager = mgr
	g.position = player.global_position + onde
	mgr._npc_root.add_child(g)
	g.set_process(false)
	return g

# Corpo inteiro e montado: tudo o que ele vestia caiu junto, quadro a quadro
func _inteiro(q: Queda) -> bool:
	var s := q.sprite
	return s.get_children().filter(func(c): return c.has_meta(SpriteLibrary.LAYER_META)).all(func(c):
		return c.visible and c.animation == s.animation and c.sprite_frames.get_frame_count(c.animation) == s.sprite_frames.get_frame_count(s.animation))

func _gente() -> void:
	var lento := 0.0
	for povo in POVOS:
		_limpa()
		var ruim := []
		for k in 16:
			var desmaia := k >= 8
			var n := _gente_de(povo, Vector2(-120 + 34 * (k % 8), -50 + 60 * int(desmaia)), {"weapon": [101, 102, 103][k % 3], "shield": 112 if k % 2 else 0}, k)
			n.direction = SpriteLibrary.DIR_NAMES[k % 8]
			n.state.health = 0.0
			var pecas := SpriteLibrary.layer_ids_of(n.sprite).size()
			var t := Time.get_ticks_usec()
			n._fall(not desmaia)
			lento = maxf(lento, (Time.get_ticks_usec() - t) / 1000.0)
			var q: Queda = _corpos()[-1] if _corpos().size() == k + 1 else null
			var quer := "%s_%s" % ["desmaio" if desmaia else "death", SpriteLibrary.DIR_NAMES[k % 8]]
			if q == null or n.sprite.visible or q.sprite.animation != quer or not _inteiro(q) or q.position != n.position \
					or SpriteLibrary.layer_ids_of(q.sprite).size() != SpriteLibrary.layer_ids_of(n.sprite).filter(func(l): return not l.begins_with("held/") and not l.ends_with("_mao")).size():
				ruim.append([k, q.sprite.animation if q else "sem corpo", pecas, SpriteLibrary.layer_ids_of(q.sprite) if q else []])
			n.remove_from_group("npcs")
		await _espera(2.6)
		await _foto("gente_" + povo)
		var qs := _corpos()
		_check("%s: cai morto e desmaia nas 8 direções, com o que vestia" % povo, ruim.is_empty() and qs.size() == mini(16, Queda.MAX), [ruim.slice(0, 3), qs.size()])
		_check("%s: o desmaiado fica respirando e o morto, parado" % povo, qs.all(func(q): return String(q.sprite.animation).begins_with("respira") == q.sprite.is_playing()))
		var donos: Array = world.npc_manager._npc_root.get_children().filter(func(x): return x is VillagerNpc and x.def.id.begins_with("teste_"))
		_check("%s: o morto saiu do mundo, o desmaiado foi para casa e volta com o corpo dele" % povo,
			donos.size() == 8 and donos.all(func(x): return x.inside and not x.visible and x.sprite.visible), donos.size())
		for d in donos:
			d.free()
	_check("cair não engasga", lento < 60.0, "%.1f ms no pior" % lento)

# Porta, água, ponte e dentro de casa: o corpo fica, sem erro
func _lugares() -> void:
	_limpa()
	var antes := player.global_position
	var mgr: NpcManager = world.npc_manager
	var casa: Dictionary = mgr.buildings.values().filter(func(b): return str(b.get("use", "")) == "inn")[0]
	var pontos := {"porta": Vector2(casa.door)}
	player.global_position = pontos.porta + Vector2(0, 30)
	world.streamer.update_now()
	await _espera(0.4)
	await _cai_ali("porta", pontos.porta)
	var agua := _acha(func(p): return Water.depth_at(player, p) < -1.0)
	if agua != Vector2.INF:
		player.global_position = agua
		world.streamer.update_now()
		await _espera(0.4)
		await _cai_ali("agua", agua)
	_check("achou água para testar", agua != Vector2.INF)
	player.global_position = antes
	world.streamer.update_now()
	await world.enter_building(casa.id)
	await _espera(1.5)
	_check("entrou na casa", world.interior != null)
	var n := _gente_de("dude", Vector2(18, 0))
	n.reparent(player.get_parent())
	n.global_position = player.global_position + Vector2(18, 0)
	n._fall(true)
	await _espera(1.6)
	await _foto("lugar_casa")
	_check("dentro de casa: o corpo fica onde ele caiu", _corpos().size() == 1 and _corpos()[0].is_visible_in_tree())
	await world.exit_building()
	await _espera(1.5)
	_check("saiu da casa: não sobra corpo flutuando", _corpos().all(func(q): return q.global_position.distance_to(player.global_position) <= Queda.LONGE), _corpos().size())
	player.global_position = antes
	world.streamer.update_now()
	await _espera(0.3)
	_check("longe do jogador, o corpo some", _corpos().is_empty(), _corpos().size())

func _acha(vale: Callable) -> Vector2:
	for r in range(100, 6000, 100):
		for a in 24:
			var p := player.global_position + Vector2.from_angle(TAU * a / 24.0) * r
			if vale.call(p):
				return p
	return Vector2.INF

func _cai_ali(nome: String, onde: Vector2) -> void:
	_limpa()
	var n := _gente_de("dude", Vector2.ZERO)
	n.global_position = onde
	n._fall(true)
	await _espera(1.8)
	await _foto("lugar_" + nome)
	_check("%s: o corpo fica" % nome, _corpos().size() == 1 and _corpos()[0].global_position == onde and _corpos()[0].is_visible_in_tree())

# Arcade: cai, o corpo fica, e ele volta inteiro. (??? : tests/Reencarnar.tscn)
func _jogador() -> void:
	_limpa()
	player.global_position = CLAREIRA
	player.spawn_position = CLAREIRA + Vector2(60, 0)
	var modo = GameData.game_mode if "game_mode" in GameData else null
	for sp in ["dude", "anao", "mage", "fairy", "dragon", "ambaro"]:
		player.species = sp
		player.equip = ItemConfig.cabe({"weapon": 101, "shield": 112, "armor": 0}, sp)
		player._setup_sprite()
		player.take_damage_filter = Callable()
		player.take_damage(1.0e6, null)
		_check("%s: o jogador cai" % sp, player.is_dead and _corpos().size() == 1 and not player.sprite.visible and _inteiro(_corpos()[0]))
		await _espera(2.0)
		await _foto("jogador_" + sp)
		await _espera(1.3)
		_check("%s: e volta inteiro, sem o corpo no chão" % sp, not player.is_dead and player.sprite.visible and _corpos().is_empty() and player.sprite.modulate == Color.WHITE,
			[player.is_dead, player.sprite.visible, _corpos().size()])
	player.take_damage_filter = func(_d): return false

func _bichos() -> void:
	player.global_position = CLAREIRA
	for t in ["ogre", "minotaur", "goblin", "goblin_chief"]:
		_limpa()
		for i in 6:
			var e: Enemy = world.enemy_spawner.spawn_at(t, player.global_position + Vector2(-125 + 50 * i, -20))
			e.set_physics_process(false)
			e.direction = SpriteLibrary.dir_vector(SpriteLibrary.DIR_NAMES[i])
			e.take_damage(1.0e6, player)
		_check("%s: cai de verdade" % t, _corpos().size() == 6 and _corpos().all(func(q): return String(q.sprite.animation).begins_with("death_")), _corpos().size())
		await _espera(3.2)
		await _foto("bicho_" + t)
		_check("%s: o bicho saiu do mundo e o corpo ficou" % t, get_tree().get_nodes_in_group("enemies").is_empty() and _corpos().size() == 6, [get_tree().get_nodes_in_group("enemies").size(), _corpos().size()])
	_limpa()

# ─── Árvores ─────────────────────────────────────────────────────────────────

func _arvore(v: String, onde: Vector2) -> ChoppableTree:
	var a := ChoppableTree.new()
	a.variant = v
	a.position = CLAREIRA + onde
	world.work_spots.add_child(a)
	return a

func _corta(a: ChoppableTree, lado: int) -> float:
	player.global_position = a.global_position + Vector2(-16 * lado, 4)
	var pior := 0.0
	for i in ChoppableTree.HITS:
		var t := Time.get_ticks_usec()
		a.chop_hit(player)
		pior = maxf(pior, (Time.get_ticks_usec() - t) / 1000.0)
	return pior

func _arvores() -> void:
	_limpa()
	player.global_position = CLAREIRA
	var ruim := []
	var pior := 0.0
	var ids := ChoppableTree.variant_ids()
	for b in range(0, ids.size(), 12):                      # doze ao mesmo tempo
		var l := []
		for i in range(b, mini(b + 12, ids.size())):
			for lado in [1, -1]:
				var a := _arvore(ids[i], Vector2(-300 + 100 * (i - b) % 600, -60 + 60 * lado))
				player.global_position = a.global_position + Vector2(-16 * lado, 4)
				a.chop_hit(player)
				var talho := a._talho.visible and a._talho.region_rect.size.x >= 1
				a.chop_hit(player)
				l.append([a, lado, talho])
		await _espera(0.5)
		for x in l:
			player.global_position = x[0].global_position + Vector2(-16 * x[1], 4)
			var t := Time.get_ticks_usec()
			x[0].chop_hit(player)
			pior = maxf(pior, (Time.get_ticks_usec() - t) / 1000.0)
		await _espera(0.9)
		for x in l:
			var a: ChoppableTree = x[0]
			if not (x[2] and a._tomba.visible and a._tomba.texture != null and a._stump.visible and not a.sprite.visible and a._nav_cells.is_empty() and a._madeira.size() > 0):
				ruim.append([a.variant, x[1], "caindo", x[2], a._tomba.visible, a._stump.visible, a.sprite.visible, a._nav_cells.size(), a._madeira])
		await _espera(2.6)
		for x in l:
			var a: ChoppableTree = x[0]
			if a._tomba.visible or a._tomba.texture != null or not a._stump.visible or not a._madeira.is_empty():
				ruim.append([a.variant, x[1], "no chão"])
			a.free()
		for n in world.get_children().filter(func(n): return n is Area2D and "qtd" in n):
			n.free()
	_check("as %d árvores, para os dois lados: talho, queda, toco e madeira" % ids.size(), ruim.is_empty(), ruim.slice(0, 10))
	_check("a machadada que derruba não engasga", pior < 40.0, "%.1f ms no pior" % pior)
	# uma floresta inteira de uma vez
	var muitas := ids.slice(0, 20).map(func(v): return _arvore(v, Vector2(randf_range(-260, 260), randf_range(-140, 140))))
	for a in muitas:
		_corta(a, 1)
	var fps := []
	var ate := Time.get_ticks_msec() + 2500
	while Time.get_ticks_msec() < ate:
		var t := Time.get_ticks_usec()
		await get_tree().process_frame
		fps.append((Time.get_ticks_usec() - t) / 1000.0)
	fps.sort()
	print("[medida] 20 árvores caindo juntas: quadro médio %.1f ms, 95%% em %.1f ms, pior %.1f ms" % [fps.reduce(func(a, b): return a + b) / fps.size(), fps[int(fps.size() * 0.95)], fps[-1]])
	# rebrota
	var r: ChoppableTree = muitas[0]
	r._regrow()
	await _espera(1.7)
	_check("rebrota inteira, sem talho nem toco", r.is_standing() and r.sprite.visible and not r._stump.visible and not r._talho.visible and r._shadow.modulate.a == 1.0 and not r._nav_cells.is_empty())
	for a in muitas:
		a.free()

# Só para olhar (QUAL=album, FOTOS): cada um num chão limpo, sem o saque por cima
func _album() -> void:
	var melhor := [0.0, CLAREIRA]
	for i in 40:                       # o chão mais vazio das redondezas
		player.global_position = CLAREIRA + Vector2(700 * (i % 8), 600 * (i / 8))
		world.streamer.update_now()
		await _espera(0.15)
		var pecas: Array = world.work_spots.get_children()
		for x in range(-300, 301, 60):
			for y in range(-300, 301, 60):
				var p := player.global_position + Vector2(x, y)
				var folga: float = pecas.map(func(n): return n.global_position.distance_to(p)).min() if Water.depth_at(player, p) > 0.5 and world.is_walkable(p) else 0.0
				if folga > melhor[0]:
					melhor = [folga, p]
	var limpo: Vector2 = melhor[1]
	print("chão limpo: ", melhor)
	player.global_position = limpo
	world.streamer.update_now()
	await _espera(1.0)
	for m in [["morador", "dude"], ["morador_fada", "fairy"], ["morador_draco", "dragon"], ["morador_velado", "velados"], ["ambaro", "ambaro"], ["brennan", "brennan"]]:
		for desmaia in [false, true]:
			_limpa()
			for k in 8:
				var n := _gente_de(m[1], Vector2(-105 + 70 * (k % 4), -40 + 78 * (k / 4)), {"weapon": 101 if m[1] != "fairy" else 0}, k)
				n.direction = SpriteLibrary.DIR_NAMES[k]
				n.state.health = 0.0
				n._fall(not desmaia)
				_varre()
			await _espera(0.75)
			await _foto("%s_%s_1" % [m[0], "desmaia" if desmaia else "morre"])
			await _espera(2.0)
			await _foto("%s_%s_2" % [m[0], "desmaia" if desmaia else "morre"])
	_limpa()
	for t in ["ogre", "minotaur", "goblin"]:
		_limpa()
		for k in 4:
			var e: Enemy = world.enemy_spawner.spawn_at(t, player.global_position + Vector2(-120 + 80 * k, -30 + 60 * (k % 2)))
			e.set_physics_process(false)
			e.direction = SpriteLibrary.dir_vector(["down", "left", "up", "right"][k])
			e.take_damage(1.0e6, player)
			_varre()
		await _espera(0.8)
		await _foto("bicho_%s_1" % t)
		await _espera(2.6)
		await _foto("bicho_%s_2" % t)
	_limpa()
	for v in ["green_tree0", "snow_pine10", "ash_tree0", "willow_tree0"]:
		await _album_arvore(v, limpo)

func _varre() -> void:
	await get_tree().process_frame
	await get_tree().process_frame
	for n in world.get_children().filter(func(n): return n is Area2D and "qtd" in n):
		n.free()

func _album_arvore(v: String, onde: Vector2) -> void:
	_varre()
	var a := _arvore(v, onde - CLAREIRA + Vector2(-40, 30))
	player.global_position = a.global_position + Vector2(-17, 3)
	player.direction = "right"
	for i in 3:
		player._play_anim("chop_right", true)
		await _espera(0.3)
		a.chop_hit(player)
		await _espera(0.2)
		await _foto("arvore_%s_%d" % [v, i + 1])
		await _espera(0.35)
	for i in 4:
		await _foto("arvore_%s_%d" % [v, i + 4])
		await _espera(0.3 if i < 3 else 1.2)
	await _foto("arvore_%s_9" % v)
	a.free()

# Chunk que descarrega no meio da queda, e o que volta como toco
func _volta() -> void:
	player.global_position = CLAREIRA
	var a := _arvore("green_tree0", Vector2(80, 0))
	_corta(a, 1)
	await _espera(0.3)
	a.queue_free()
	await _espera(0.2)
	_check("saiu do mapa no meio da queda: a madeira cai", world.get_children().any(func(n): return n is Area2D and "item_id" in n and n.item_id == ItemConfig.ID.WOOD))
	var b := _arvore("green_tree0", Vector2(80, 0))
	b.restore_felled(20.0)
	_check("chunk recarregado: volta como toco", not b.is_standing() and b._stump.visible and not b.sprite.visible and not b._tomba.visible and b._nav_cells.is_empty())
	b.free()

func _save() -> void:
	_limpa()
	player.global_position = CLAREIRA
	var n := _gente_de("dude", Vector2(30, 0))
	n._fall(true)
	var a := _arvore("green_tree0", Vector2(-60, 0))
	_corta(a, 1)
	await _espera(0.6)
	GameData.current_slot = 2
	_check("salva com corpo no chão e árvore caindo", SaveManager.save_game(player))
	_check("e carrega", SaveManager.load_game(2))
	await _espera(0.5)
	var volta = load("res://scenes/world/World.tscn").instantiate()
	world.free()
	await get_tree().process_frame
	_check("trocou de mundo: nenhum corpo sobra", _corpos().is_empty())
	get_tree().root.add_child(volta)
	world = volta
	player = world.get_node("Player")
	while not world.npc_manager.loaded:
		await get_tree().process_frame
	await _espera(1.0)
	_check("mundo de volta, jogador de pé e à vista", not player.is_dead and player.sprite.visible)
