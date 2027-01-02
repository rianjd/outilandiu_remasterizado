extends Node
# "Pedra em branco" refeita (cova de Ravendell), primeira parte: visitas por fase, o acampamento e a
# pedra pelo que está salvo, as três pedras exclusivas, o nome só depois de conhecido, espiar o fogo e
# Tadeu que apanha e não morre. A missão só é ligada aqui dentro. Sai 1 se algo falhar.
#   godot --headless --path . res://tests/CovaMissao.tscn -- --saves-dir=<pasta nova> [--foto=<pasta> [--mesa]]

const Q := "pedra_em_branco_nova"
const TADEU := "visit_tadeu"
const TADEU_COVA := "visit_tadeu_cova"
const ROSA := "visit_rosa"
const ACAMPAMENTO := ["fogueira_chaleira", "caneca_tadeu", "caneca_filho", "manta", "mochila_bone", "toco", "pedra_darkwood0"]
const SOBRA := ["caneca_filho", "bone_menino", "toco", "pedra_darkwood0"]
const PECAS := ["fogueira_chaleira", "caneca_tadeu", "caneca_filho", "manta", "mochila_bone", "bone_menino", "toco", "pedra_darkwood0"]
const PEDRAS := ["pedra_branco", "pedra_branco_riscada", "pedra_partida", "pedra_dois_nomes", "pedra_no_corda", "pedra_letra"]
const ESCOLHAS := ["gravar_nome", "gravar_outro", "deixar_lisa"]
var world: Node
var player: Node2D
var ok := 0
var fail := 0
var foto := ""

func _ready() -> void:
	var args := Array(OS.get_cmdline_user_args())
	if not args.any(func(a): return a.begins_with("--saves-dir=")):
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(1)
		return
	for a in args:
		if a.begins_with("--foto="):
			foto = a.substr(7)
	QuestDB.reload_all(true)
	GameData.current_slot = 0
	await _mundo()
	if foto != "":
		if "--mesa" in args:
			await _foto_mesa()
		else:
			await _foto()
		get_tree().quit()
		return
	if "--freq" in args:
		await _frequencia()
		get_tree().quit()
		return
	await _visitas()
	await _espiar()
	await _pedras()
	await _pecas_por_flag()
	await _apanha()
	await _quarto()
	await _ferido()
	await _dinheiro()
	await _prazos()
	await _chao()
	await _save_antigo()
	await _carroceiro()
	await _dicas()
	await _depois_do_fim()
	await _dia_seguinte()
	await _hora_vira()
	await _conversas()
	await _descobertas()
	print("COVA ", ok, " OK ", fail, " FAIL")
	get_tree().quit(1 if fail else 0)

func _check(nome: String, cond: bool, extra = "") -> void:
	if cond:
		ok += 1
		print("[OK]   ", nome)
	else:
		fail += 1
		print("[FAIL] ", nome, " ", str(extra).left(400))

func _mundo(meio_dia := true) -> void:
	world = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child.call_deferred(world)
	await get_tree().process_frame
	while not world.npc_manager.loaded:
		await get_tree().process_frame
	player = world.get_node("Player")
	world.enemy_spawner.spawn_timer.stop()
	player.take_damage_filter = func(_d): return false
	if meio_dia:     # ao carregar um save, o relógio é o dele
		world.day_night.freeze_hour = 12.0
		world.day_night.set_hour(12.0)
	await _pausa(1.0)

func _pausa(s: float) -> void:
	await get_tree().create_timer(s).timeout

func _vai(p: Vector2, s := 1.5) -> void:
	player.global_position = p
	world.npc_manager.monta_cena()      # salto de teste = tela nova (à vista, eles chegariam andando)
	await _pausa(s)

func ravendell(x: float, y: float) -> Vector2:
	return WorldPlaces.pontos("ravendell")[0] + Vector2(x, y)

func campo() -> Vector2:
	return ravendell(-1388, 600)

func no() -> String:
	return str(GameData.quests.get(Q, {}).get("node", ""))

func cen() -> Cenario:
	return world.get_node("Cenario")

# só as peças daqui: a roda do Forte Rubro também tem toco
func _aqui(id: String) -> bool:
	for i in cen()._postas:
		var n = cen()._postas[i].get("no")
		if cen()._postas[i].estado == id and n != null and n.position.distance_to(ravendell(-1200, 200)) < 900.0:
			return true
	return false

func pecas(quais: Array) -> Array:
	var out := quais.filter(_aqui)
	out.sort()
	return out

func _ordena(a: Array) -> Array:
	a.sort()
	return a

func igual(a: Array, b: Array) -> bool:
	var x := b.duplicate()
	x.sort()
	return a == x

func presentes() -> Array:
	return [TADEU, TADEU_COVA, ROSA].filter(func(id): return GameData.world_actors.has(id) and world.npc_manager.def_of(id) != null)

func _flag(f: String, on := true) -> void:
	if on:
		GameData.world_flags[f] = true
	else:
		GameData.world_flags.erase(f)
	world.quests.changed.emit(Q)

# cada caso: missão do zero, no nó "cova"
func _comeca() -> void:
	world.day_night.freeze_hour = 12.0
	for n in get_tree().get_nodes_in_group("interactables"):
		if n is QuestInteract:
			n.free()
	world.quests._interacts.clear()
	world.quests._convo_run.clear()
	GameData.quests.clear()
	GameData.knows.clear()
	GameData.world_flags.clear()
	for id in GameData.world_actors.keys():
		if GameData.world_actors[id].has("missao"):
			GameData.world_actors.erase(id)
			world.npc_manager.remove_world_actor(id)
	for id in [TADEU, TADEU_COVA, ROSA]:
		GameData.npc_states.erase(id)
	world.npc_manager.crimes.clear()
	world.quests.start(Q)
	world.quests.changed.emit(Q)
	await _pausa(1.5)

func _goto(n: String) -> void:
	world.quests.goto(Q, n)
	await _pausa(1.5)

func _ponto(id: String) -> QuestInteract:
	for n in get_tree().get_nodes_in_group("interactables"):
		if n is QuestInteract and n.qid == Q and str(n.spec.get("id", "")) == id and not n.is_queued_for_deletion():
			return n
	return null

func _pode(id: String) -> bool:
	var p := _ponto(id)
	if p == null:
		return false
	player.global_position = p.global_position + Vector2(0, 2)
	return p.can_interact(player)

func _faz(id: String) -> void:
	if _pode(id):
		_ponto(id).work_done(player)
	await _pausa(0.5)

func _npc(id: String) -> VillagerNpc:
	var mgr: NpcManager = world.npc_manager
	var n = mgr.npcs.get(id)
	return n if is_instance_valid(n) else mgr.force_spawn(mgr.def_of(id), mgr.def_of(id).assento)

# chão livre e caminho a pé desde a praça
func _chega_a_pe(p: Vector2) -> bool:
	var antes: Vector2 = player.global_position
	await _vai(ravendell(-870, -240))       # com o chão em volta carregado
	var alvo := Vector2i((p / 16.0).floor())
	var fila := [Vector2i((ravendell(0, 0) / 16.0).floor())]
	var visto := {fila[0]: true}
	var i := 0
	while i < fila.size() and not visto.has(alvo) and visto.size() < 120000:
		var a: Vector2i = fila[i]
		i += 1
		for dv in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			var b: Vector2i = a + dv
			if not visto.has(b) and world.is_walkable(Vector2(b) * 16.0 + Vector2(8, 8)):
				visto[b] = true
				fila.append(b)
	player.global_position = antes
	return visto.has(alvo)

func _visitas() -> void:
	await _vai(campo() + Vector2(90, 40))
	_check("antes da missão: ninguém e nenhum acampamento", presentes() == [] and pecas(PECAS) == [], [presentes(), pecas(PECAS)])
	await _comeca()
	_check("na cova: só o Tadeu, no acampamento", presentes() == [TADEU], presentes())
	_check("acampamento montado", igual(pecas(PECAS), ACAMPAMENTO), pecas(PECAS))
	var d: NpcDef = world.npc_manager.def_of(TADEU)
	_check("Tadeu é humano de 44 anos, com a flag", d != null and d.species == "human" and d.age == 44 and bool(world.npc_manager.state(TADEU).flags.get("perseguidor_ivo", false)))
	_check("Tadeu no lugar dele, em chão livre", d != null and d.assento == campo() and world.is_walkable(d.assento), [d.assento if d else null, campo()])
	_check("dá para chegar ao acampamento a pé", await _chega_a_pe(campo()))
	for n in ["nome", "espera_nome", "espera_inventado", "espera_lisa"]:
		await _goto(n)
		_check(n + ": Tadeu no acampamento", presentes() == [TADEU], presentes())
	for caso in [["chega_nome", [TADEU_COVA]], ["chega_inventado", [ROSA]], ["chega_lisa", [TADEU_COVA, ROSA]]]:
		await _comeca()
		await _goto(caso[0])
		_check("%s: %s" % caso, presentes() == caso[1], presentes())
		for id in caso[1]:
			var x: NpcDef = world.npc_manager.def_of(id)
			_check("%s: %s em chão livre com caminho a pé" % [caso[0], id], x != null and world.is_walkable(x.assento) and await _chega_a_pe(x.assento), x.assento if x else null)
		_check(caso[0] + ": no acampamento fica o que sobrou", igual(pecas(PECAS), SOBRA), pecas(PECAS))
	var r: NpcDef = world.npc_manager.def_of(ROSA)
	_check("Rosa: humana de 19 anos", r != null and r.species == "human" and r.sex == "f" and r.age == 19)
	await _comeca()
	_flag("tadeu_enganado")
	await _pausa(1.5)
	_check("enganado: Tadeu vai embora", presentes() == [], presentes())

func _espiar() -> void:
	var escondido := campo() + Vector2(66, -20)
	await _comeca()
	await _vai(campo() + Vector2(34, 0), 6.0)
	var r: Dictionary = world.quests._convo_run.get(Q + ":fogo_tadeu", {})
	_check("perto demais: ele percebe e não ensaia", int(r.get("i", -1)) == 0 and not GameData.knows.has("tadeu_menino"), r)
	_check("o esconderijo é chão livre", world.is_walkable(escondido), escondido)
	player.global_position = escondido
	var t := 0.0
	while not GameData.knows.has("tadeu_menino") and t < 30.0:
		await _pausa(1.0)
		t += 1.0
	_check("atrás da pedra o jogador ouve e aprende", GameData.knows.has("tadeu_menino") and "fogo_tadeu" in GameData.quests[Q].get("heard", []), GameData.quests[Q])
	_check("fica no registro", GameData.player_log.any(func(e): return e.t == "overheard" and str(e.d.get("ref", "")) == "fogo_tadeu"))

func _pedras() -> void:
	await _comeca()
	await _goto("nome")
	_check("sem saber o nome, não há o que riscar do forro", not _pode("gravar_nome") and not _ponto("gravar_nome")._spr.visible)
	_check("os outros dois jeitos valem desde o começo", _pode("gravar_outro") and _pode("deixar_lisa"))
	var flags := {"gravar_nome": "pedra_nome_verdadeiro", "gravar_outro": "pedra_nome_inventado", "deixar_lisa": "pedra_em_branco"}
	var vai := {"gravar_nome": "espera_nome", "gravar_outro": "espera_inventado", "deixar_lisa": "espera_lisa"}
	for escolha in ESCOLHAS:
		await _comeca()
		await _faz("pertences_morto")
		_check(escolha + ": a trouxa ensina o nome e os três aparecem", no() == "nome" and ESCOLHAS.all(_pode), [no(), ESCOLHAS.map(_pode)])
		await _faz(escolha)
		_check(escolha + ": grava e segue", bool(GameData.world_flags.get(flags[escolha], false)) and no() == vai[escolha], [no(), GameData.world_flags])
		var resto := ESCOLHAS.filter(func(e): return e != escolha)
		_check(escolha + ": os outros dois somem", not resto.any(_pode), resto.map(_pode))

func _pecas_por_flag() -> void:
	await _comeca()
	for caso in [[[], "pedra_branco"], [["pedra_em_branco"], "pedra_branco"], [["pedra_nome_verdadeiro"], "pedra_branco_riscada"],
			[["pedra_nome_inventado"], "pedra_branco_riscada"], [["pedra_nome_verdadeiro", "pedra_ivo_quebrada"], "pedra_partida"],
			[["pedra_nome_inventado", "pedra_dois_nomes"], "pedra_dois_nomes"], [["pedra_nome_verdadeiro", "pedra_no_de_corda"], "pedra_no_corda"],
			[["pedra_em_branco", "pedra_letra"], "pedra_letra"]]:
		GameData.world_flags.clear()
		for f in caso[0]:
			GameData.world_flags[f] = true
		cen().atualiza()
		_check("pedra com %s: %s" % caso, pecas(PEDRAS) == [caso[1]], pecas(PEDRAS))

func _rep() -> int:
	return int(GameData.village_rep.get("ravendell", 0))

func _apanha() -> void:
	await _comeca()
	await _vai(campo() + Vector2(24, 4))
	var rep := _rep()
	var n := _npc(TADEU)
	var gritos := range(60).map(func(_i): return world.npc_manager._line_or(n, "witness_flee", []))
	_check("longe da vila ninguém grita por guardas", not gritos.any(func(t): return "guarda" in t.to_lower()) and gritos.any(func(t): return t != ""), gritos.slice(0, 5))
	n.take_hit(100000.0, player)
	_check("golpe enorme não mata o Tadeu", world.npc_manager.is_alive(TADEU))
	await _pausa(2.0)
	_check("o golpe entra no registro e marca tadeu_ferido", bool(GameData.world_flags.get("tadeu_ferido", false)) and GameData.player_log.any(func(e): return e.t == "hit_npc" and e.d.npc == TADEU), GameData.world_flags)
	_check("ele cai e vai embora", not TADEU in presentes() and get_tree().get_nodes_in_group(Queda.GRUPO).size() > 0, [presentes(), get_tree().get_nodes_in_group(Queda.GRUPO).size()])
	var em_pe := world.find_children("*", "VillagerNpc", true, false).filter(func(x): return x.def and x.def.display_name == "Tadeu Farias")
	_check("caiu: não sobra outro dele em pé", em_pe.is_empty(), em_pe.map(func(x): return [x.def.id, x.position, x.visible, x.is_queued_for_deletion(), x.name]))
	_check("fica o que sobrou", igual(pecas(PECAS), SOBRA), pecas(PECAS))
	_check("sem outra testemunha, a briga não vira fama", world.npc_manager.crimes.is_empty() and _rep() == rep, [world.npc_manager.crimes, rep, _rep()])
	await _goto("chega_nome")
	_check("ferido, não chega à cova", presentes() == [], presentes())
	await _comeca()
	await _goto("chega_nome")
	await _vai(ravendell(-850, -240))
	_npc(TADEU_COVA).take_hit(100000.0, player)
	await _pausa(2.0)
	_check("na cova também não morre, e a missão termina na pancada", world.npc_manager.is_alive(TADEU_COVA) and str(GameData.quests[Q].get("ending", "")) == "fim_corrido", [no(), GameData.quests[Q].status])

func _quarto() -> void:
	await _comeca()
	var murk: NpcDef = world.npc_manager.def_of("ravendell_innkeeper_05_murk")
	var bid := murk.work_building
	var carta: Array = world.quests.interacts_in(bid)
	_check("a carta está dentro da estalagem do Murk", bid != "" and carta.any(func(c): return world.quests.state(c[0]).interacts[c[1]].id == "carta_ivo") and _ponto("carta_ivo") == null, [bid, carta])
	await world.enter_building(bid)
	await _pausa(1.5)
	var p := _ponto("carta_ivo")
	var sala = world.interior
	_check("lá dentro, na tábua, longe da porta", p != null and sala != null and sala.spots.has("tabua") and p.global_position == sala.spot_pos("tabua") and p.global_position.distance_to(sala.entry) > 60.0,
		[Interior.room_of(sala.building) if sala else "", p.global_position if p else null])
	if p == null:
		return
	var dinheiro: int = player.money
	player.global_position = p.global_position + Vector2(0, 14)
	await _pausa(0.6)
	_check("dá para alcançar a tábua", p.can_interact(player) and player.global_position.distance_to(p.global_position) <= 40.0, player.global_position.distance_to(p.global_position))
	_check("por ler, a carta é a tábua solta", _peca(p) == "tabua_solta_ravendell" and p._spr.scale == Vector2.ONE, _peca(p))
	_check("a peça fica por baixo de quem pisa", p.y_sort_enabled and p._spr.global_position.y <= p.global_position.y - p._spr.texture.get_height(), p._spr.position)
	_check("o brilho pisca com o jogador perto", p.pisca(), player.global_position.distance_to(p.global_position))
	player.global_position = p.global_position + Vector2(0, 130)
	_check("e não pisca de longe", not p.pisca())
	var soltos := [p, _ponto("riscos_murk"), _ponto("vela_ivo")]
	_check("mesa e vela têm lugar próprio no quarto", not null in soltos and soltos[1].global_position.distance_to(soltos[2].global_position) > 24.0
		and soltos[1].global_position.distance_to(p.global_position) > 24.0 and soltos[2].global_position.distance_to(p.global_position) > 24.0,
		soltos.map(func(n): return n.global_position if n else null))
	for n in [soltos[1], soltos[2]]:
		n.work_done(player)
	_check("olhar a mesa e a vela ensina o que se viu", GameData.knows.has("ivo_riscos") and GameData.knows.has("ivo_vela"), GameData.knows.keys())
	world.npc_manager.learn("ivo_marcas")
	_check("terra e riscos juntos viram anotação sozinhos", Discovery.tem("curiosidade", "ivo_dois_esperam"))
	player.global_position = p.global_position + Vector2(0, 14)
	p.interact(player)
	await _pausa(0.6)
	_check("lida, a tábua abaixa e não brilha mais", _peca(p) == "tabua_baixada_ravendell" and p._brilho == null and not p.pisca(), _peca(p))
	_check("a carta ensina e dá as 30 moedas", GameData.knows.has("ivo_carta") and player.money == dinheiro + 30, [player.money, dinheiro])
	get_tree().paused = false
	for n in get_tree().root.find_children("*", "NoteView", true, false):
		n.queue_free()
	await _pausa(0.5)
	await world.exit_building()
	await _pausa(1.0)
	SaveManager.save_game(player)
	await _recarrega()
	for c in [["carta_ivo", bid], ["corpo_ivo", world.quests.building_of_spec(Q, {"building": "work:curandeira"})]]:
		_check("carregado, %s continua dentro da casa, não na rua" % c[0], c[1] != "" and _ponto(c[0]) == null
			and world.quests.interacts_in(c[1]).any(func(i): return str(world.quests.state(i[0]).interacts[i[1]].id) == c[0]), c)
	await world.enter_building(bid)
	await _pausa(1.5)
	p = _ponto("carta_ivo")
	_check("salvo e carregado, a tábua continua baixada", p != null and _peca(p) == "tabua_baixada_ravendell" and p._brilho == null, _peca(p) if p else null)
	await world.exit_building()
	await _pausa(1.0)

func _peca(p: QuestInteract) -> String:
	return p._spr.texture.resource_path.get_file().get_basename() if p._spr.texture else ""

# peças de chão: nota que não é papel fica sem desenho; item caído parado, 1 px de arte = 1 px do mundo
func _chao() -> void:
	await _comeca()
	var vistas := {}
	for caso in [{"id": "corredor", "kind": "note", "icon": ""}, {"id": "sem_desenho", "kind": "note"}]:
		var n := QuestInteract.new()
		n.spec = caso
		world.add_child(n)
		vistas[caso.id] = _peca(n)
		n.queue_free()
	_check("nota que não é papel não mostra papel; a sem desenho mostra a folha", vistas == {"corredor": "", "sem_desenho": "folha"}, vistas)
	var onde := campo() + Vector2(200, 0)
	Drops.no_chao(world, onde, [[ItemConfig.ID.WOOD, 1], [ItemConfig.ID.IRON_SWORD, 1], [ItemConfig.ID.FLOR_BRASA, 1]])
	await _pausa(0.3)
	var caidos := world.get_children().filter(func(c): return "item_id" in c and "qtd" in c)
	var desenhos := func(): return caidos.map(func(d):
		var sp: Sprite2D = d.find_children("*", "Sprite2D", false, false)[0]
		return [sp.texture.resource_path.get_base_dir().get_file(), sp.position, sp.offset, sp.scale])
	var antes: Array = desenhos.call()
	await _pausa(0.9)
	_check("item caído usa a peça de chão, parado e em escala 1", caidos.size() == 3 and antes == desenhos.call() and antes.all(func(x): return x[0] == "itens" and x[3] == Vector2.ONE), antes)
	for d in caidos:
		d.queue_free()

func _dias(horas: float) -> void:
	var dn = world.day_night       # o relógio anda dali, sem pulo: o prazo é em horas
	if dn.freeze_hour >= 0.0:
		dn.set_hour(dn.freeze_hour)
		dn.freeze_hour = -1.0
	GameData.clock_offset += horas
	await _pausa(1.5)

func _ferido() -> void:
	var gris := "ravendell_villager_03_gris"
	await _comeca()
	GameData.npc_states.erase(gris)
	world.npc_manager.states.erase(gris)
	await _goto("espera_nome")
	_check("antes da hora o Gris está inteiro", world.npc_manager.state(gris).health == 1.0)
	await _goto("chega_nome")
	var st: NpcState = world.npc_manager.state(gris)
	_check("Tadeu chega: o Gris fica ferido de verdade", st.health < 0.5 and st.alive and bool(GameData.world_flags.get("gris_ferido", false)), st.health)
	await _dias(24.0)
	var n: VillagerNpc = world.npc_manager._make_spawn(world.npc_manager.def_of(gris))
	_check("dormir não sara no dia seguinte", n.state.health < 0.5, n.state.health)
	n.free()
	await _dias(96.0)
	n = world.npc_manager._make_spawn(world.npc_manager.def_of(gris))
	_check("passados os dias, sara", n.state.health == 1.0, n.state.health)
	n.free()

func _dinheiro() -> void:
	await _comeca()
	await _goto("chega_inventado")
	player.money = 10
	world.quests.apply({"money": -30}, null, Q)
	_check("devolver as 30 sem ter: paga o que tem, sem dever", player.money == 0, player.money)
	player.money = 45
	for t in QuestDB.get_quest(Q).topics:
		if t.id == "q_pnova_rosa_carta":
			var fx: Dictionary = t.replies[0].effects.duplicate(true)
			fx["_quest"] = Q
			world.npc_manager.apply_effects(_npc(ROSA), fx)
	await _pausa(0.5)
	_check("a carta para a Rosa leva as 30 e termina", player.money == 15 and str(GameData.quests[Q].get("ending", "")) == "fim_irma_sabe", [player.money, GameData.quests[Q]])

# O prazo do dado: horas no nó para ir a `para`
func _horas(de: String, para: String) -> float:
	var w: Array = QuestDB.get_quest(Q).nodes[de].watch.filter(func(x): return x.to == para)
	return float(w[-1].when.node_hours_min)

func _prazos() -> void:
	await _comeca()
	await _vai(campo() + Vector2(24, 4))
	await _goto("chega_lisa")
	_npc(TADEU_COVA).take_hit(100000.0, player)
	await _pausa(2.0)
	_check("chega_lisa: bater no Tadeu marca tadeu_ferido", bool(GameData.world_flags.get("tadeu_ferido", false)), GameData.world_flags)

	await _comeca()
	await _goto("espera_lisa")
	var prazo := _horas("espera_lisa", "chega_lisa")
	await _dias(prazo - 2.0)
	_check("antes do prazo: ainda espera", no() == "espera_lisa", no())
	await _vai(ravendell(-870, -240))
	var antes: float = world.npc_manager.abs_hour()
	world.day_night.freeze_hour = -1.0
	for e in get_tree().get_nodes_in_group("enemies"):
		e.queue_free()
	await get_tree().process_frame
	var dormiu: bool = await world.sleep()
	await _pausa(1.5)
	_check("dormindo passa do prazo", dormiu and world.npc_manager.abs_hour() > antes and no() == "chega_lisa", [dormiu, no()])

	# salvar no meio do prazo, fechar o mundo e carregar
	await _dias(48.0)
	var desde := QuestRules.node_hours(Q)
	_check("salvou no meio", SaveManager.save_game(player), GameData.current_slot)
	await _recarrega()
	_check("carregado: o prazo continua de onde estava", no() == "chega_lisa" and absf(QuestRules.node_hours(Q) - desde) < 2.0, [no(), desde, QuestRules.node_hours(Q)])
	await _dias(30.0)
	_check("e vence no tempo certo", str(GameData.quests[Q].get("ending", "")) == "fim_lisa_ninguem", GameData.quests[Q])

	for caso in [["espera_inventado", "chega_inventado"], ["chega_inventado", "fim_irma_segue"], ["espera_nome", "chega_nome"], ["chega_nome", "fim_quebrada"]].map(func(c): return [c[0], _horas(c[0], c[1]), c[1]]):
		await _comeca()
		await _goto(caso[0])
		await _dias(caso[1] - 2.0)
		var cedo := no()
		await _dias(3.0)
		_check("%s vence em %d h" % [caso[0], caso[1]], cedo == caso[0] and no() == caso[2], [cedo, no()])

	# pancada em cima do túmulo: Ravendell sabe, uma vez só; fora não pesa
	await _comeca()
	world.npc_manager._denunciado.clear()
	await _goto("chega_nome")
	await _vai(ravendell(-850, -240))
	var rep := GameData.village_rep.duplicate()
	var fatos: int = GameData.world_log.size()
	_npc(TADEU_COVA).take_hit(100000.0, player)
	await _pausa(3.0)
	var denuncias := GameData.world_log.slice(fatos).filter(func(e): return e.type == "crime_reported")
	var perdeu := _rep() - int(rep.get("ravendell", 0))
	_check("Ravendell fica sabendo, uma denúncia só, com o coveiro", denuncias.size() == 1 and "ravendell_villager_03_gris" in denuncias[0].data.witnesses and str(denuncias[0].data.village) == "ravendell", denuncias)
	_check("a fama cai uma vez, só em Ravendell", perdeu == int(NpcManager.REP.hit_npc) and GameData.village_rep.keys().all(func(v): return v == "ravendell" or GameData.village_rep[v] == rep.get(v, 0)), [perdeu, GameData.village_rep])
	world.npc_manager.end_hostility()

func _recarrega() -> void:
	var slot := GameData.current_slot
	world.free()
	await get_tree().process_frame
	SaveManager.load_game(slot)
	await _mundo(false)

# save com uma missão que saiu do jogo (a cova antiga): a em andamento some, a terminada fica
# guardada, e a nova só começa se a pedra ainda estiver por resolver
func _save_antigo() -> void:
	const VELHA := "pedra_em_branco"
	QuestDB.reload_all(true)
	for caso in [["active", false], ["done", false], ["done", true]]:
		await _comeca()
		GameData.quests.clear()
		GameData.world_flags.clear()
		if caso[1]:
			GameData.world_flags["pedra_nome_verdadeiro"] = true
		GameData.quests[VELHA] = {"status": caso[0], "node": "cova", "vars": {}, "actors": {}, "started": 0.0, "node_since": 0.0,
			"path": ["cova"], "obj": {}, "count": {}, "spawns": [], "places": {}, "enemies": [], "giver": ""}
		GameData.quest_tracked = VELHA
		GameData.quest_hints[VELHA] = "pista velha"
		SaveManager.save_game(player)
		await _recarrega()
		var nome := "retirada %s%s" % [caso[0], ", pedra resolvida" if caso[1] else ""]
		_check(nome + ": o save abre e só a terminada fica guardada", GameData.quests.has(VELHA) == (caso[0] == "done") \
			and not VELHA in world.quests.active_ids() and world.quests.tracked() != VELHA and not GameData.quest_hints.has(VELHA), GameData.quests.keys())
		var diario: QuestJournal = world.get_children().filter(func(c): return c is QuestJournal)[0]
		diario.open()
		var textos := str(diario._list.get_children().filter(func(c): return c is Label or c is Button).map(func(c): return c.text))
		diario.close()
		_check(nome + ": o diário não a mostra", not VELHA in textos and not "pista velha" in textos, textos)
		await _vai(ravendell(0, 0))
		await _vai(ravendell(-900, -240), 2.5)
		_check(nome + ": a nova " + ("não começa" if caso[1] else "começa na cova"), world.quests.status(Q) == ("none" if caso[1] else "active"), GameData.quests.keys())

# o carroceiro de fora (events.json "visitantes"): vem uma vez, com o boato do passageiro
func _boato_de(n: VillagerNpc) -> bool:
	var mgr: NpcManager = world.npc_manager
	var a: Dictionary = mgr.flow.assuntos.filter(func(x): return str(x.id) == "passageiro_sumido")[0]
	return DialogueRules.check(a.boato, mgr.context(n))

func _morador(id: String) -> VillagerNpc:
	var mgr: NpcManager = world.npc_manager
	var n := mgr.force_spawn(mgr.def_of(id), player.global_position + Vector2(60, 0))
	n.state.trust = 20
	n.state.relation_to_player = 40
	return n

func _carroceiro() -> void:
	await _comeca()
	GameData.knows.erase("passageiro_sumido")
	var mgr: NpcManager = world.npc_manager
	var dir: WorldDirector = world.get_node("WorldDirector")
	for id in GameData.world_actors.keys():      # forasteiro que já passou por Ravendell
		var e: Dictionary = GameData.world_actors[id]
		if str(e.get("village", "")) == "ravendell" and not e.has("missao"):
			GameData.world_actors.erase(id)
			mgr.remove_world_actor(id)
	var rng := RandomNumberGenerator.new()
	rng.seed = 3
	var um: String = dir._add_visitor("ravendell", 1, rng).visitor
	_check("o forasteiro de Ravendell é um brennan", mgr.def_of(um).species == "brennan", mgr.def_of(um).species)
	_check("o boato do passageiro sai com ele", _boato_de(_morador(um)))
	var dois: String = dir._add_visitor("ravendell", 2, rng).visitor
	_check("com ele na vila, o próximo é qualquer um e não conta", mgr.def_of(dois).species != "brennan" and not _boato_de(_morador(dois)), mgr.def_of(dois).species)
	_check("outro morador não conta", not _boato_de(_morador(GRIS)))
	for id in [um, dois]:
		GameData.world_actors.erase(id)
		mgr.remove_world_actor(id)
	mgr.learn("passageiro_sumido")
	var tres: String = dir._add_visitor("ravendell", 3, rng).visitor
	_check("já sabendo do passageiro, o carroceiro não vem", mgr.def_of(tres).species != "brennan", mgr.def_of(tres).species)

# imagens do jogo na pasta `foto`: a queda do Tadeu, a Rosa, o acampamento de noite e a carta no quarto
func _foto() -> void:
	DirAccess.make_dir_recursive_absolute(foto)
	await _comeca()
	await _vai(campo() + Vector2(30, 6), 6.0)
	await _clique("queda_0")
	_npc(TADEU).take_hit(100000.0, player)
	for i in [1, 2, 3, 4]:
		await _pausa([0.12, 0.25, 0.45, 1.2][i - 1])
		await _clique("queda_%d" % i)
	await _comeca()
	await _goto("chega_inventado")
	await _vai(ravendell(-850, -240), 1.0)
	var r: NpcDef = world.npc_manager.def_of(ROSA)
	await _vai(r.assento + Vector2(34, 8), 6.0)
	await _clique("rosa")
	await _comeca()
	world.day_night.freeze_hour = 22.0
	world.day_night.set_hour(22.0)
	await _vai(campo() + Vector2(84, -18), 7.0)
	await _clique("acampamento_noite")
	await _comeca()
	var bid: String = world.npc_manager.def_of("ravendell_innkeeper_05_murk").work_building
	await world.enter_building(bid)
	await _pausa(1.5)
	player.global_position = _ponto("carta_ivo").global_position + Vector2(0, 26)
	await _pausa(2.0)
	await _clique("quarto")

# a mesa do morto em cada estado, nas duas estalagens (-- --foto=<pasta> --mesa)
func _foto_mesa() -> void:
	DirAccess.make_dir_recursive_absolute(foto)
	for tipo in ["", "cottage"]:
		for caso in [["sem", "espera_inventado", 15.0], ["noite", "espera_inventado", 21.0], ["vazia", "espera_nome", 9.0],
				["cheia", "espera_inventado", 9.0], ["porta", "espera_lisa", 9.0], ["paz", "espera_nome", 9.0]]:
			await _comeca()
			await _goto(caso[1])
			if caso[1] == "espera_nome":
				GameData.world_flags["pedra_nome_verdadeiro"] = true
			await _relogio(caso[2])
			if caso[0] == "paz":
				QuestRules.marca({"tadeu_paz": true})
				await _dorme_um_dia()
			world.npc_manager.buildings[_estalagem()]["kind"] = tipo
			await world.enter_building(_estalagem())
			player.global_position = world.interior.spot_pos("xicara") + Vector2(-26, 4)
			await _pausa(2.0)
			await _clique("mesa_%s%s" % [caso[0], tipo])
			if caso[0] == "sem":
				player.global_position = world.interior.spot_pos("vela") + Vector2(-2, 12)
				await _pausa(2.0)
				await _clique("mesa_quarto" + tipo)
			await world.exit_building()
			await _pausa(1.0)

func _cadeira() -> String:
	for m in world.interior._moveis:
		if m.id == "cadeira_mesa":
			return m.no.variant
	return ""

# ─── O que a cova deixa no mundo ─────────────────────────────────────────────
const GRIS := "ravendell_villager_03_gris"
const XICARAS := ["xicara_ivo_noite", "xicara_ivo", "xicara_ivo_pedra", "xicara_ivo_paz"]

func _estalagem() -> String:
	return world.npc_manager.def_of("ravendell_innkeeper_05_murk").work_building

func _relogio(h: float) -> void:
	world.day_night.freeze_hour = h
	world.day_night.set_hour(h)
	await _pausa(1.2)

func _dorme_um_dia(h := 8.0) -> void:
	GameData.clock_offset += 24.0
	await _relogio(h)

# os pontos da estalagem que estão desenhados, pelo id
func _na_sala() -> Array:
	var out: Array = []
	for n in get_tree().get_nodes_in_group("interactables"):
		if n is QuestInteract and n.qid == Q and world.interior != null and n.get_parent() == world.interior \
				and not n.is_queued_for_deletion() and n._spr.visible:
			out.append(str(n.spec.id))
	out.sort()
	return out

func _xicara() -> Array:
	return _na_sala().filter(func(id): return id in XICARAS)

func _guardados(bid: String) -> Array:
	return world.quests.interacts_in(bid).map(func(c): return str(world.quests.state(c[0]).interacts[c[1]].id))

# [perto da cova às 2 h, dentro de casa às 7 h]
func _gris() -> Array:
	var de_noite: Dictionary = world.quests.schedule_block(GRIS, 2.0)
	var de_manha: Dictionary = world.quests.schedule_block(GRIS, 7.0)
	var casa: Vector2 = world.npc_manager.door_of(world.npc_manager.def_of(GRIS).building) + Vector2(0, 22)
	return [not de_noite.is_empty() and de_noite.points[0].distance_to(ravendell(-864, -246)) < 2.0,
		not de_manha.is_empty() and de_manha.points[0].distance_to(casa) < 2.0]

func _depois_do_fim() -> void:
	for caso in [["espera_nome", "gravar_nome", "fim_paz"], ["espera_lisa", "deixar_lisa", "fim_lisa_ninguem"]]:
		await _comeca()
		GameData.world_flags["pedra_nome_verdadeiro" if caso[1] == "gravar_nome" else "pedra_em_branco"] = true
		await _goto(caso[0])
		if caso[2] == "fim_paz":
			QuestRules.marca({"tadeu_paz": true})
		await _goto(caso[2])
		var bid := _estalagem()
		var fica := _guardados(bid)
		var dorme: bool = caso[2] == "fim_paz"
		_check(caso[2] + ": a missão terminou", world.quests.status(Q) == "done", world.quests.status(Q))
		_check(caso[2] + ": na estalagem só fica o que é para sempre", fica == ["xicara_ivo_paz"] if dorme else fica.all(func(id): return id == "xicara_ivo_paz"), fica)
		_check(caso[2] + ": a flor continua e a pedra lisa some", _pode("flor_cova") and not _pode("pedra_lisa") and not _pode("pertences_morto"), [_pode("flor_cova"), _pode("pedra_lisa")])
		_check(caso[2] + ": o coveiro " + ("dorme de manhã" if dorme else "não dorme"), _gris() == [not dorme, dorme], _gris())
		_check(caso[2] + ": a agenda sem a marca acaba", world.quests.schedule_block("ravendell_villager_04_bruma", 10.0).is_empty())
		SaveManager.save_game(player)
		await _recarrega()
		_check(caso[2] + ": salvo e carregado, o coveiro continua igual", _gris() == [not dorme, dorme], _gris())
		_check(caso[2] + ": salvo e carregado, o que era para sempre está lá", _guardados(bid) == fica and _pode("flor_cova"), [_guardados(bid), _pode("flor_cova")])
		if dorme:
			await _dorme_um_dia()
			await world.enter_building(bid)
			await _pausa(1.5)
			_check("fim_paz: no dia seguinte, a xícara fria continua na mesa", _na_sala() == ["xicara_ivo_paz"], _na_sala())
			_check("fim_paz: dá para olhar", _pode("xicara_ivo_paz"))
			await world.exit_building()
			await _pausa(1.0)

func _dia_seguinte() -> void:
	_check("marca sem dia anotado (save antigo) já vale", DialogueRules.check({"flag_dias_min": {"x": 1}}, {"world_flags": {"x": true}, "today": 3}))
	_check("marca que não ligou não vale", not DialogueRules.check({"flag_dias_min": {"x": 1}}, {"world_flags": {}, "today": 3}))
	await _comeca()
	GameData.world_flags["pedra_nome_verdadeiro"] = true
	await _goto("espera_nome")
	await world.enter_building(_estalagem())
	await _relogio(9.0)
	QuestRules.marca({"tadeu_paz": true})
	await _pausa(1.2)
	_check("no dia da paz a xícara é a de sempre", _xicara() == ["xicara_ivo"], _xicara())
	QuestRules.marca({"tadeu_paz": true})
	await _dorme_um_dia()
	_check("no dia seguinte é o chá frio de ontem", _xicara() == ["xicara_ivo_paz"], _xicara())
	await world.exit_building()
	await _pausa(1.0)

func _hora_vira() -> void:
	await _comeca()
	await _goto("espera_inventado")
	await world.enter_building(_estalagem())
	await _relogio(15.0)
	var sala = world.interior
	_check("à tarde não há xícara", _xicara() == [], _xicara())
	await _relogio(20.0)
	_check("vira a noite com o jogador dentro: a mesa posta aparece", world.interior == sala and _xicara() == ["xicara_ivo_noite"], _xicara())
	await _dorme_um_dia()
	_check("amanhece com ele dentro: troca pela da manhã", world.interior == sala and _xicara() == ["xicara_ivo"], _xicara())
	var p := _ponto("xicara_ivo")
	var tabua := _ponto("carta_ivo")
	_check("a xícara tem lugar próprio, o mesmo de noite e de manhã", sala.spots.has("xicara") and p.global_position == sala.spot_pos("xicara")
		and _ponto("xicara_ivo_noite").global_position == p.global_position and p.global_position.distance_to(tabua.global_position) > 24.0, [p.global_position, sala.spot_pos("xicara")])
	var mesa: Dictionary = sala._moveis.filter(func(m): return m.id == "mesinha")[0]
	var pe: float = p._spr.global_position.y + p._spr.offset.y + p._spr.texture.get_height()
	_check("a xícara está em cima da mesa, à frente dela", pe < mesa.no.global_position.y - 10.0 and pe > mesa.no.global_position.y - 32.0
		and p._spr.global_position.y > mesa.no.global_position.y, [pe, mesa.no.global_position.y])
	_check("a mesa e a cadeira barram o passo", not sala.is_walkable(mesa.no.global_position + Vector2(0, -10)) and not sala.is_walkable(mesa.no.global_position + Vector2(27, -6)))
	_check("a cadeira está virada para a mesa", _cadeira() == "cadeira_mesa", _cadeira())
	_check("o lugar é chão livre, longe da porta", sala.is_walkable(p.global_position) and p.global_position.distance_to(sala.entry) > 40.0, p.global_position)
	await _alcanca(p, "Olhar a xícara do morto")
	await world.exit_building()
	await _pausa(1.0)
	await _comeca()
	await _goto("espera_lisa")
	await world.enter_building(_estalagem())
	await _relogio(21.0)
	_check("pedra lisa: de noite a cadeira ainda olha a mesa", _cadeira() == "cadeira_mesa", _cadeira())
	await _dorme_um_dia()
	_check("pedra lisa: amanhece virada para a porta", _cadeira() == "cadeira_porta", _cadeira())
	await _relogio(15.0)
	_check("à tarde volta ao lugar", _cadeira() == "cadeira_mesa", _cadeira())
	await world.exit_building()
	await _pausa(1.0)

# o jogador chega perto e o rótulo aparece
func _alcanca(p: QuestInteract, rotulo: String) -> void:
	player.global_position = p.global_position + Vector2(0, 14)
	await _pausa(0.6)
	_check("%s: o rótulo aparece" % p.spec.id, player.interact_target == p and p.interact_label() == rotulo,
		[player.global_position.distance_to(p.global_position), player.interact_target.interact_label() if player.interact_target else ""])

# ─── Conversas entre moradores ───────────────────────────────────────────────
# id: [nó, hora, quem fala, saber que ela exige]
const CONVERSAS := {
	"cova_na_mesa": ["cova", 10.0, ["villager_02_noct", "villager_04_bruma"], ""],
	"trouxa_mexida": ["nome", 10.0, ["villager_04_bruma"], "ivo_passagem"],
	"nome_portao": ["espera_nome", 9.0, ["guard_10_morna", "guard_11_riven"], ""],
	"nome_tabua": ["espera_nome", 13.0, ["healer_07_ashel", "villager_02_noct"], ""],
	"nome_nariz": ["espera_nome", 17.0, ["villager_04_bruma", "villager_12_nula"], ""],
	"amaro_mae": ["espera_inventado", 9.0, ["guard_10_morna", "guard_11_riven"], ""],
	"amaro_burro": ["espera_inventado", 13.0, ["villager_15_eron", "villager_02_noct"], ""],
	"amaro_choro": ["espera_inventado", 17.0, ["villager_04_bruma", "healer_07_ashel"], ""],
	"lisa_caminho": ["espera_lisa", 9.0, ["farmer_26_torvin", "farmer_27_ilda"], ""],
	"lisa_preguica": ["espera_lisa", 13.0, ["villager_02_noct", "healer_07_ashel"], ""],
	"lisa_fim": ["espera_lisa", 17.0, ["villager_15_eron", "villager_12_nula"], ""],
}

# cada um no ponto da agenda dele; devolve quem falou em uma passada das conversas
func _roda(cid: String, ids: Array, h: float, pontos: Array) -> Array:
	var qs: QuestSystem = world.quests
	for i in ids.size():
		var n := _npc(ids[i])
		n.inside = false
		n.talking = false
		n._path.clear()
		n.global_position = pontos[i]
		n.state.flags.erase("spotted_block")
	player.global_position = pontos[0] + Vector2(0, 60)
	qs.now_hours = floorf(qs.now_hours / 24.0) * 24.0 + h
	qs._convo_run.clear()
	var antes := GameData.player_log.size()
	for i in 20:
		qs._update_convos(30.0)
		if qs._convo_run.get(Q + ":" + cid, {}).get("i", 0) >= 3:
			break
	var quem: Array = []
	var falas: Array = QuestDB.get_quest(Q).convos[cid].lines.map(func(l): return qs.fill(Q, str(l.text)))
	for e in GameData.player_log.slice(antes):
		if e.t == "npc_said" and str(e.d.get("text", "")) in falas and not e.d.npc in quem:
			quem.append(e.d.npc)
	return quem

func _conversas() -> void:
	var todas: Array = QuestDB.get_quest(Q).convos.keys()
	todas.erase("fogo_tadeu")
	_check("as 11 conversas entre moradores estão no teste", igual(_ordena(todas), CONVERSAS.keys()), todas)
	for cid in CONVERSAS:
		var c: Array = CONVERSAS[cid]
		await _comeca()
		await _goto(c[0])
		await _relogio(c[1])
		var ids: Array = c[2].map(func(x): return "ravendell_" + x)
		if c[3] != "":
			world.npc_manager.learn(c[3])
		# onde a agenda põe cada um nessa hora (sem agenda, junto do primeiro)
		var pontos: Array = []
		for id in ids:
			var b: Dictionary = world.quests.schedule_block(id, c[1])
			pontos.append(b.points[0] if not b.is_empty() else Vector2.INF)
		_check(cid + ": a agenda leva quem fala, e ficam juntos", not Vector2.INF in pontos and pontos[0].distance_to(pontos[-1]) <= 90.0, pontos)
		if Vector2.INF in pontos:
			continue
		GameData.world_flags.erase("ouviu_" + cid)
		var quem := _roda(cid, ids, c[1], pontos)
		_check(cid + ": abre com as pessoas certas", igual(_ordena(quem), ids), quem)
		_check(cid + ": fora da hora não abre", _roda(cid, ids, fposmod(c[1] + 12.0, 24.0), pontos) == [])
		GameData.world_flags["ouviu_" + cid] = true
		_check(cid + ": já ouvida não repete", _roda(cid, ids, c[1], pontos) == [])
		GameData.world_flags.erase("ouviu_" + cid)
		if cid == "cova_na_mesa":
			world.npc_manager.learn("ivo_passagem")
			_check(cid + ": sabendo da passagem, não abre", _roda(cid, ids, c[1], pontos) == [])
			GameData.knows.erase("ivo_passagem")
		if c[3] != "":
			GameData.knows.erase(c[3])
			_check(cid + ": sem saber " + c[3] + ", não abre", _roda(cid, ids, c[1], pontos) == [])
		var outro: String = "espera_lisa" if c[0] != "espera_lisa" else "espera_nome"
		world.quests.state(Q)["node"] = outro
		_check(cid + ": em outra fase não abre", _roda(cid, ids, c[1], pontos) == [])

# ─── As cinco descobertas ────────────────────────────────────────────────────
func _descobertas() -> void:
	await _comeca()
	await _faz("pertences_morto")
	for id in ["marcas_cova", "pao_ivo", "flor_cova"]:
		if id == "flor_cova":
			await _faz("gravar_nome")
		var p := _ponto(id)
		_check(id + ": existe", p != null)
		if p == null:
			continue
		var onde := p.global_position
		await _vai(onde + Vector2(0, 14), 0.8)
		_check(id + ": fora de parede, casa e água", world.is_walkable(onde) and world.streamer.water_depth(onde) > 0.0, [onde, world.streamer.water_depth(onde)])
		_check(id + ": dá para chegar a pé", await _chega_a_pe(onde), onde)
		await _alcanca(p, str(p.spec.label))
	await world.enter_building(_estalagem())
	await _pausa(1.5)
	for id in ["riscos_murk", "vela_ivo"]:
		var p := _ponto(id)
		_check(id + ": existe lá dentro", p != null and world.interior != null)
		if p == null:
			continue
		await _alcanca(p, str(p.spec.label))
	await world.exit_building()
	await _pausa(1.0)

# ─── Medida: falas soltas da cova em cumprimentos (-- --freq) ────────────────
func _frequencia() -> void:
	var textos := {}
	for banco in ["greeting", "time_flavor"]:
		var d = JSON.parse_string(FileAccess.get_file_as_string("res://data/dialogue/bank_%s.json" % banco))
		for e in d.entries:
			if str(e.id).begins_with("cova"):
				textos[str(e.text)] = str(e.id)
	for pedra in ["pedra_nome_verdadeiro", "pedra_nome_inventado", "pedra_em_branco"]:
		var no_: String = {"pedra_nome_verdadeiro": "espera_nome", "pedra_nome_inventado": "espera_inventado", "pedra_em_branco": "espera_lisa"}[pedra]
		for caso in ["logo depois", "dias depois", "costume"]:
			await _comeca()
			GameData.world_flags[pedra] = true
			await _goto(no_)
			if caso == "costume":
				await _goto("fim_lisa_ninguem" if no_ == "espera_lisa" else "fim_paz")
			world.quests.state(Q)["node_since"] = QuestSystem.now_hours - (2.0 if caso == "logo depois" else 60.0)
			var mgr: NpcManager = world.npc_manager
			var gente: Array = mgr.living("ravendell").map(func(d): return _npc(d.id))
			var total := 0
			var da_cova := 0
			var seguidas := 0
			var mesma := 0
			var ultima := ""
			var do_npc := {}
			seed(7)
			mgr._bank()._rng.seed = 7
			for rodada in 20:
				gente.shuffle()
				for i in 100:
					var n: VillagerNpc = gente[i % gente.size()]
					var t: String = mgr.bark_line(n)
					total += 1
					var achou := ""
					for x in textos:
						if x in t:
							achou = x
					if achou != "":
						da_cova += 1
						seguidas += int(ultima != "")
						mesma += int(do_npc.get(n.def.id, "") == achou)
					ultima = achou
					do_npc[n.def.id] = achou
			print("FREQ %s | %s | moradores %d | cova em 100: %.1f | cova logo após cova: %.1f | mesmo morador repete: %.1f" \
				% [pedra, caso, gente.size(), da_cova * 100.0 / total, seguidas * 100.0 / total, mesma * 100.0 / total])

# a dica do diário acompanha o que ele já descobriu, também depois de fechar a cova
func _dica() -> String:
	return world.quests.pensamento(Q, world.quests.current_node(Q))

func _corpo_vale() -> bool:
	for e in world.quests.state(Q).get("interacts", []):
		if e.id == "corpo_ivo":
			return DialogueRules.check(e.get("when", {}), world.quests.env_for(Q))
	return false

func _dicas() -> void:
	for escolha in ["nome", "espera_nome", "espera_inventado", "espera_lisa"]:
		await _comeca()
		if escolha == "nome":
			_check("dica: trouxa fechada", _dica().begins_with("A trouxa"), _dica())
			_check("mapa: trouxa fechada", world.quests.search_areas(Q).size() == 1, world.quests.search_areas(Q))
			_check("corpo na curandeira com a cova aberta", _corpo_vale())
			_flag("pedra_em_branco")
			_check("cova fechada: o corpo não está mais na mesa", not _corpo_vale())
		await _goto(escolha)
		for passo in [["ivo_nome", "Tenho o nome", 2], ["ivo_palmas", "Mãos queimadas", 1], ["ivo_carta", "Ele olhava", 1], ["tadeu_menino", "Já sei quem", 1]]:
			world.npc_manager.learn(passo[0])
			_check("dica %s: %s" % [escolha, passo[0]], _dica().begins_with(passo[1]), _dica())
			_check("mapa %s: %s tem %d mancha(s)" % [escolha, passo[0], passo[2]], world.quests.search_areas(Q).size() == passo[2], world.quests.search_areas(Q))
		_flag("tadeu_enganado")
		if escolha != "nome":
			_check("dica %s: sobra a da xícara" % escolha, _dica().begins_with("Puseram uma cadeira"), _dica())
			world.npc_manager.learn("xicara_ivo_vista")
		_check("dica %s: sem mais o que achar, sobra a cova" % escolha, _dica() != "" and world.quests.search_areas(Q).size() == 1, _dica())
		# em qualquer ordem: enquanto falta a curandeira ou o quarto, a dica e o mapa levam até lá
		for ordem in [["ivo_carta", "tadeu_menino"], ["tadeu_menino"], ["ivo_palmas", "tadeu_menino"], ["ivo_carta"]]:
			for resposta in ["", "tadeu_sabe", "tadeu_enganado", "tadeu_ferido"]:
				await _comeca()
				await _goto(escolha)
				for fato in ["ivo_nome"] + ordem:
					world.npc_manager.learn(fato)
				if resposta != "":
					_flag(resposta)
				var falta := (["curandeira"] if not "ivo_palmas" in ordem else []) + (["quarto"] if not "ivo_carta" in ordem else [])
				_check("dica %s, %s, %s: aponta %s" % [escolha, ordem, resposta, falta], falta.all(func(x): return x in _dica()) \
					and world.quests.search_areas(Q).size() >= falta.size(), [_dica(), world.quests.search_areas(Q).size()])
	for n in ["chega_nome", "chega_inventado", "chega_lisa"]:
		await _comeca()
		await _goto(n)
		_check("dica: " + n, _dica() != "")
		var m: Array = world.quests.search_areas(Q)
		_check("mapa: %s aponta a cova" % n, m.size() == 1 and m[0].world.distance_to(ravendell(-900, -240)) <= m[0].r, m)

func _clique(nome: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(foto.path_join(nome + ".png"))
