extends "res://tests/efeitos_regras.gd"
# Drops (data/world/drops.json), comer, assar e saquear.
# Rodar: res://tests/DropsRegras.tscn -- --saves-dir=<pasta nova>. env QUAL: uma parte só (nome da função).

const PARTES := ["dados", "tabela", "origem", "bichos", "arvore", "fome", "assar", "gente", "save"]
const CLAREIRA := Vector2(48690, 17422)
const RODADAS := 4000
# os números que já estavam em save antes dos drops
const NUMEROS := {"WOOD": 1, "LEATHER": 4, "WHEAT": 5, "BONE": 6, "GOBLIN_EAR": 7, "HEALTH_POTION": 15, "ERVA_LUAR": 30, "COGUMELO_AZUL": 31,
	"FLOR_BRASA": 32, "MAPA": 40, "SEED_TRIGO": 50, "NABO": 60, "MANDRAGORA": 61, "PEIXE": 62, "PEIXE_ASSADO": 63, "CANECA": 64, "CANECA_AGUA": 65,
	"IRON_SWORD": 101, "AXE": 102, "OAK_STAFF": 103, "IRON_SHIELD": 112, "TORCH": 120, "GRIMORIO_SOMBRA": 134}

func _run() -> void:
	seed(7)
	await _abre()
	var qual := OS.get_environment("QUAL")
	for p in PARTES:
		if qual == "" or qual == p:
			await call("_" + p)
	print("DROPS " + ("tudo certo" if falhas == 0 else "%d falhas" % falhas))
	get_tree().quit(int(falhas > 0))

func _no_chao() -> Array:
	return world.get_children().filter(func(n): return n is Area2D and "qtd" in n and not n.is_queued_for_deletion())

func _limpa() -> void:
	for n in _no_chao() + get_tree().get_nodes_in_group("enemies"):
		n.free()
	player.inventory.clear()

func _vivos() -> Array:
	return Drops.dados().donos.keys().filter(func(i): return not Drops.dados().donos[i].get("falta", false))

func _desenhos(o: String) -> Array:
	return Drops.dados().donos[o].get("desenhos", [o])

func _dados() -> void:
	var ruins := NUMEROS.keys().filter(func(k): return ItemConfig.id_of(k) != NUMEROS[k])
	_check("número de item antigo não mudou", ruins.is_empty(), ruins)
	var vistos := {}
	for id in ItemConfig.ID.values():
		vistos[id] = true
	_check("nenhum número repetido", vistos.size() == ItemConfig.ID.size())
	ruins = []
	var novos := 0
	for id in ItemConfig.ITEMS:
		if id < 70 or id > 99 and id < 150 or ItemConfig.ITEMS[id].get("de_missao", false):      # de missão: ninguém compra
			continue
		novos += 1
		if not ShopConfig.VALUE.has(id) or not ShopConfig.SHOPS.values().any(func(s): return id in s.buys) or ItemConfig.item_name(id) == "Desconhecido":
			ruins.append(ItemConfig.item_name(id))
		var icone := str(ItemConfig.ITEMS[id].icon)
		if icone != "" and not ResourceLoader.exists(icone):
			ruins.append(icone)
	_check("item novo tem nome, preço, comprador e o ícone que diz ter", ruins.is_empty() and novos == 33, [novos, ruins])
	var sem := ItemConfig.ITEMS.keys().filter(func(i): return ItemConfig.ITEMS[i].has("icon") and ItemConfig.ITEMS[i].icon == "")
	_check("item sem desenho nunca cai", _vivos().all(func(o): return range(200).all(func(_i): return Drops.sorteia(_desenhos(o)[0]).all(func(c): return not c[0] in sem))),
		"%d sem desenho" % sem.size())
	var falta := []
	for t in EnemyConfig.ENEMIES:
		falta += EnemyConfig.ENEMIES[t].get("sprites", [t]).filter(func(s): return Drops.dono(s).is_empty())
	falta += ChoppableTree.variant_ids().filter(func(v): return Drops.dono(v).is_empty())
	falta += NpcRoutine_papeis().filter(func(r): return Drops.dono(r).is_empty())
	_check("toda criatura, árvore e ofício tem dono na tabela", falta.is_empty(), falta)

func NpcRoutine_papeis() -> Array:
	var out := {}
	for f in DirAccess.get_files_at("res://data/npcs"):
		if f.ends_with(".json"):
			for n in JSON.parse_string(FileAccess.get_file_as_string("res://data/npcs/" + f)).get("npcs", []):
				out[str(n.role)] = true
	return out.keys()

# Cada dono solta só o que está na linha dele; a chance e a quantidade batem em muitas rodadas
func _tabela() -> void:
	var fora := []
	var torto := []
	var muito := []
	var linhas := 0
	var vestido := ItemConfig.ITEMS.keys().filter(func(i): return ItemConfig.is_equipment(i))
	for o in _vivos():
		var d: Dictionary = Drops.dados().donos[o]
		var vezes := {}
		var pode := {}
		for l in d.cai:
			var id := ItemConfig.id_of(l[0])
			if l.size() == 4 and ItemConfig.get_icon(id) != "":
				pode[id] = l
		for i in RODADAS:
			for c in Drops.sorteia(_desenhos(o)[0], false, vestido):
				vezes[c[0]] = vezes.get(c[0], 0) + 1
				if not pode.has(c[0]):
					fora.append([o, c])
				elif c[1] < int(pode[c[0]][2]) or c[1] > int(pode[c[0]][3]):
					torto.append([o, c])
		for id in pode:
			linhas += 1
			var medida: float = vezes.get(id, 0) * 100.0 / RODADAS
			if absf(medida - float(pode[id][1])) > 3.0:
				torto.append([o, ItemConfig.item_name(id), medida, pode[id][1]])
		var teto := 2 if d.get("gente", false) else 3
		for i in 300:
			if Drops.cai(_desenhos(o)[0], false, vestido).size() > teto:
				muito.append(o)
	_check("cada dono solta só o que está na tabela", fora.is_empty(), fora.slice(0, 5))
	_check("chance (±3 pontos) e quantidade batem em %d rodadas" % RODADAS, torto.is_empty(), [linhas, torto.slice(0, 5)])
	_check("no chão: no máximo 3 coisas (gente, 2)", muito.is_empty(), muito.slice(0, 3))
	var javali: Array = []
	for i in 400:
		javali += Drops.sorteia("javali", true)
	_check("queimado: carne assada e sem couro", javali.any(func(c): return c[0] == ItemConfig.ID.CARNE_ASSADA)
		and javali.all(func(c): return c[0] != ItemConfig.ID.CARNE and c[0] != ItemConfig.ID.LEATHER))
	var so_vestido := true
	for i in 500:
		so_vestido = so_vestido and Drops.sorteia("guard", false, [ItemConfig.ID.LEATHER_VEST]).is_empty()
	_check("gente só larga arma e roupa que vestia", so_vestido)

# Nada pedido por missão, morador, plantio ou loja ficou sem de onde vir
func _origem() -> void:
	var de := {}
	for o in _vivos():
		for l in Drops.dados().donos[o].cai:
			if l.size() == 4 and ItemConfig.get_icon(ItemConfig.id_of(l[0])) != "":
				de[ItemConfig.id_of(l[0])] = true
	for c in CropConfig.CROPS.values():
		de[c.product] = true
		de[c.seed] = true
	for s in ShopConfig.SHOPS.values():
		for i in s.sells:
			de[i] = true
	for o in Tumulo.dados().ofertas:
		de[ItemConfig.id_of(o) if o is String else int(o)] = true
	var pedidos := {}
	var re := RegEx.create_from_string("\"item\":\\s*\"(\\w+)\"")
	for f in DirAccess.get_files_at("res://data/quests"):
		for m in re.search_all(FileAccess.get_file_as_string("res://data/quests/" + f)):
			pedidos[ItemConfig.id_of(m.get_string(1))] = "missão"
	for i in NpcManager.REQUEST_COINS:
		pedidos[i] = "pedido"
	for c in CropConfig.CROPS.values():
		pedidos[c.seed] = "plantio"
	var sem := pedidos.keys().filter(func(i): return i != 0 and not de.has(i)).map(func(i): return ItemConfig.item_name(i))
	_check("pedido de missão, morador e plantio tem origem", sem.is_empty(), [pedidos.size(), sem])
	# a loja compra também o que só vai existir com o bicho ou o desenho que faltam
	var linha := {}
	for d in Drops.dados().donos.values():
		for l in d.cai:
			linha[ItemConfig.id_of(l[0])] = true
	sem = []
	for s in ShopConfig.SHOPS.values():
		sem += s.buys.filter(func(i): return not de.has(i) and not linha.has(i) and ItemConfig.assado(i) == 0 and not _assada(i))
	var equip := sem.filter(func(i): return ItemConfig.is_equipment(i))
	_check("o que a loja compra tem origem", sem.size() == equip.size() and equip.is_empty(), sem.map(func(i): return ItemConfig.item_name(i)))

func _assada(id: int) -> bool:
	return ItemConfig.ITEMS.keys().any(func(i): return ItemConfig.assado(i) == id)

# Mata de verdade: o que vai para o chão é da folha sorteada
func _bichos() -> void:
	var fora := []
	var folhas := {}
	var caidos := 0
	for t in EnemyConfig.ENEMIES:
		for i in (16 if EnemyConfig.ENEMIES[t].get("sprites", []).size() > 1 else 3):
			_limpa()
			var e: Enemy = world.enemy_spawner.spawn_at(t, player.global_position + Vector2(90, 0))
			e.set_physics_process(false)
			folhas[e.desenho] = true
			e.take_damage(9999.0, player)
			await get_tree().process_frame
			await get_tree().process_frame
			var itens: Array = Drops.dono(e.desenho).cai.map(func(l): return ItemConfig.id_of(l[0]))
			caidos += _no_chao().size()
			if _no_chao().size() > 3 or not _no_chao().all(func(n): return n.item_id in itens):
				fora.append([e.desenho, _no_chao().map(func(n): return n.item_id)])
	_check("morto de verdade larga só o que o desenho tem", fora.is_empty() and caidos > 0, [folhas.size(), "desenhos", caidos, "coisas", fora.slice(0, 4)])
	# fogo: o golpe final (bola de fogo de verdade, e a queimadura)
	_limpa()
	player.global_position = CLAREIRA
	var e: Enemy = world.enemy_spawner.spawn_at("javali_comum", CLAREIRA + Vector2(60, 0))
	e.set_physics_process(false)
	e.health = 1.0
	player.element = "fogo"
	GameData.player_spell = ""
	player._release_spell(Vector2.RIGHT, 0.0)
	await _espera(1.5)
	var no := _no_chao().map(func(n): return n.item_id)
	_check("bola de fogo mata: cai carne assada, sem couro", e == null or not is_instance_valid(e) or e.is_dead,
		no.map(func(i): return ItemConfig.item_name(i)))
	_check("  e só assada", ItemConfig.ID.CARNE_ASSADA in no and not ItemConfig.ID.CARNE in no and not ItemConfig.ID.LEATHER in no, no)
	_limpa()
	e = world.enemy_spawner.spawn_at("javali_comum", CLAREIRA + Vector2(90, 0))
	e.set_physics_process(false)
	e.health = 0.1
	e.estados.poe("queima", 3.0, player, 20.0)
	for i in 90:
		e.estados.passa(0.05)
		if e.is_dead:
			break
	await _espera(0.2)
	no = _no_chao().map(func(n): return n.item_id)
	_check("morre queimando: assada", e.is_dead and ItemConfig.ID.CARNE_ASSADA in no and not ItemConfig.ID.LEATHER in no, no)

func _arvore() -> void:
	_limpa()
	var a := ChoppableTree.new()
	a.variant = "green_tree0"
	a.position = CLAREIRA + Vector2(120, 0)
	world.work_spots.add_child(a)
	for i in ChoppableTree.HITS:
		a.chop_hit(player)
	while not a._madeira.is_empty():      # cai quando a árvore, já no chão, se desfaz
		await get_tree().process_frame
	await get_tree().process_frame
	await get_tree().process_frame
	var madeira := _no_chao().filter(func(n): return n.item_id == ItemConfig.ID.WOOD)
	_check("árvore grande: 3 madeiras num monte só", madeira.size() == 1 and madeira[0].qtd == 3 and _no_chao().size() <= 3,
		_no_chao().map(func(n): return [n.item_id, n.qtd]))
	madeira[0]._on_body_entered(player)
	_check("pegar o monte dá as 3", player.item_count(ItemConfig.ID.WOOD) == 3)
	a.queue_free()

func _fome() -> void:
	_limpa()
	player.hungry_percentage = 20.0
	player.collect_item(ItemConfig.ID.CARNE, 2)
	player.come()
	_check("crua enche pouco", is_equal_approx(player.hungry_percentage, 30.0) and player.item_count(ItemConfig.ID.CARNE) == 1, player.hungry_percentage)
	player.collect_item(ItemConfig.ID.CARNE_ASSADA, 1)
	player.come()
	_check("come a melhor que leva: assada", is_equal_approx(player.hungry_percentage, 75.0) and player.item_count(ItemConfig.ID.CARNE_ASSADA) == 0, player.hungry_percentage)
	player.hungry_percentage = 100.0
	player.come()
	_check("de barriga cheia não come", player.item_count(ItemConfig.ID.CARNE) == 1)
	_check("comer fica no diário", PlayerLog.count("comeu") >= 2.0, PlayerLog.count("comeu"))

func _assa_ali(onde: String) -> void:
	_limpa()
	var fogo: FireSpot = world.get_children().filter(func(n): return n is FireSpot)[0]
	_check("%s: sem nada cru, sem fogão" % onde, not fogo.can_interact(player))
	player.collect_item(ItemConfig.ID.PEIXE, 1)
	player.collect_item(ItemConfig.ID.AVE, 1)
	var pode := fogo.can_interact(player)
	_check("%s: mostra Assar" % onde, pode)
	if not pode:
		return
	for i in 2:
		fogo.interact(player)
		await _espera(1.2)
	_check("%s: assa um de cada vez" % onde, player.item_count(ItemConfig.ID.PEIXE_ASSADO) == 1 and player.item_count(ItemConfig.ID.AVE_ASSADA) == 1
		and player.item_count(ItemConfig.ID.AVE) == 0, player.inventory)

func _assar() -> void:
	player.global_position = CLAREIRA
	var p := PackSprite.new()
	p.sheet_id = "vila"
	p.variant = "fogueira"
	p.position = CLAREIRA + Vector2(0, -20)
	world.work_spots.add_child(p)
	await _assa_ali("fogueira do mundo")
	p.free()
	var casa := ""
	for b in world.npc_manager.buildings.values():
		if str(b.get("use", "")) == "inn":
			casa = b.id
			break
	world.enter_building(casa)
	await _espera(1.5)
	var fogos := get_tree().get_nodes_in_group(FireSpot.GRUPO).filter(func(n): return n.is_visible_in_tree())
	_check("estalagem tem lareira que assa", not fogos.is_empty(), [casa, fogos.size()])
	if not fogos.is_empty():
		player.global_position = fogos[0].global_position + Vector2(0, 14)
		await _assa_ali("lareira")
	world.exit_building()
	await _espera(1.5)
	_check("assar fica no diário", PlayerLog.count("assou") >= 2.0, PlayerLog.count("assou"))

# Morador morto: larga até 2 coisas; pegar é o roubo de hoje
func _gente() -> void:
	var mgr: NpcManager = world.npc_manager
	var vila: Dictionary = GameData.world_manifest().villages.brasa
	player.global_position = Vector2(vila.center[0], vila.center[1])
	world.streamer.update_now()
	var guarda: VillagerNpc = null
	for i in 60:
		await _espera(0.25)
		for n in mgr.npcs.values():
			if is_instance_valid(n) and n.def.role == "guard" and n.can_be_hit() and not mgr.is_quest_essential(n.def.id):
				guarda = n
		if guarda:
			break
	_check("achou um guarda", guarda != null)
	if guarda == null:
		return
	var id := guarda.def.id
	var veste: Array = ItemConfig.cabe(guarda.def.look.get("equip", {}), guarda.especie).values()
	var max_antes := int(Drops.dados().max_gente)
	var linhas: Array = Drops.dados().donos.guard.cai
	var chances: Array = linhas.map(func(l): return l[1])
	for l in linhas:
		l[1] = 100                        # tudo passa: sobra o teto
	_limpa()
	guarda.take_hit(1.0e6, player)
	await get_tree().process_frame
	await get_tree().process_frame
	for i in linhas.size():
		linhas[i][1] = chances[i]
	var coisas := _no_chao()
	_check("guarda morto larga 2 coisas do que vestia", not mgr.is_alive(id) and coisas.size() == max_antes and coisas.all(func(n): return n.item_id in veste and n.de == id),
		[veste, coisas.map(func(n): return n.item_id)])
	await _saque(id, coisas)

func _aperta() -> void:
	Input.action_press(Player.INTERACT_ACTION)
	await get_tree().physics_frame
	await get_tree().physics_frame
	Input.action_release(Player.INTERACT_ACTION)
	await _espera(0.1)

func _crimes() -> Array:
	return [PlayerLog.count("theft"), PlayerLog.count("crime_unseen")]

# Coisa de morto só sai com "Pegar"; roubo uma vez por morto, visto ou não
func _saque(id: String, coisas: Array) -> void:
	var mgr: NpcManager = world.npc_manager
	for n in mgr.npcs.values():
		n.visible = false
	mgr.crimes.clear()
	var antes := _crimes()
	player.global_position = coisas[0].global_position
	await _espera(0.4)
	_check("passar por cima não pega nem grava roubo", _no_chao().size() == coisas.size() and player.inventory.is_empty() and _crimes() == antes
		and not mgr.state(id).flags.get("saqueado", false), [_no_chao().size(), player.inventory])
	_check("mostra Pegar", player.interact_target in coisas and player._interact_label == "Pegar", player._interact_label)
	await _aperta()
	_check("Espaço pega um monte de cada vez", _no_chao().size() == coisas.size() - 1 and not player.inventory.is_empty(), [_no_chao().size(), player.inventory])
	player.global_position = _no_chao()[0].global_position
	await _espera(0.2)
	await _aperta()
	_check("o outro monte sai à parte e o rótulo some", _no_chao().is_empty() and player._interact_label != "Pegar", player._interact_label)
	_check("sem testemunha: ninguém sabe, uma vez por morto", _crimes() == [antes[0], antes[1] + 1.0] and mgr.crimes.is_empty()
		and mgr.state(id).flags.get("saqueado", false), [antes, _crimes()])
	# de novo, agora com gente olhando
	mgr.state(id).flags.erase("saqueado")
	_limpa()
	var onde := player.global_position
	Drops.no_chao(world, onde, [[ItemConfig.ID.LEATHER, 1], [ItemConfig.ID.BONE, 1]], id)
	await _espera(0.2)
	var vendo := 0
	for n in mgr.npcs.values():
		if is_instance_valid(n) and n.def.id != id and mgr.is_awake(n) and vendo < 12:
			n.visible = true
			n.inside = false
			n.global_position = onde + Vector2(0, -12)
			vendo += 1
	antes = _crimes()
	for c in _no_chao():
		c.interact(player)          # direto: depois de visto, o Espaço pode virar "se render"
	_check("com testemunha: roubo uma vez por morto", vendo > 0 and _crimes() == [antes[0] + 1.0, antes[1]], [vendo, antes, _crimes()])
	mgr.crimes.clear()
	# item comum continua entrando ao encostar
	_limpa()
	Drops.no_chao(world, player.global_position, [[ItemConfig.ID.WOOD, 2]])
	await _espera(0.4)
	_check("item comum se pega ao encostar", _no_chao().is_empty() and player.item_count(ItemConfig.ID.WOOD) == 2, player.inventory)

# Save de antes dos drops abre e a mochila continua a mesma
func _save() -> void:
	var slot := 3
	GameData.player_inventory = {}
	SaveManager.write_slot(slot, {"position": {"x": CLAREIRA.x, "y": CLAREIRA.y}, "inventory": {"4": 3, "6": 1, "62": 2}, "map_version": WorldMove.version()})
	var abriu := SaveManager.load_game(slot)
	var inv: Dictionary = GameData.player_inventory
	player.inventory = inv
	_check("save antigo abre com a mochila de antes", abriu and player.item_count(ItemConfig.ID.LEATHER) == 3 and player.item_count(ItemConfig.ID.BONE) == 1
		and player.item_count(ItemConfig.ID.PEIXE) == 2 and player.comida() == ItemConfig.ID.PEIXE, [abriu, inv])
