extends Node
# "Pedra em branco" (Ravendell) no jogo de verdade, com quadros: o cemitério desenhado pelo que está
# salvo, os três finais, sem ouvir ninguém, quem já ouviu os boatos, Gris morto, save no meio e no
# fim, e o carroceiro de fora. Sai 1 se algo falhar.
#   godot --headless --path . res://tests/PedraMissao.tscn -- --saves-dir=<pasta nova>

const Q := "pedra_em_branco"
const GRIS := "ravendell_villager_03_gris"
const MURK := "ravendell_innkeeper_05_murk"
const FINAIS := {
	"gravar_nome": ["com_nome", "pedra_nome_verdadeiro", "pedra_branco_riscada"],
	"gravar_outro": ["outro_nome", "pedra_nome_inventado", "pedra_branco_riscada"],
	"deixar_lisa": ["lisa", "pedra_em_branco", "pedra_branco"],
}
var world: Node
var player: Node2D
var ok := 0
var fail := 0

func _ready() -> void:
	if not Array(OS.get_cmdline_user_args()).any(func(a): return a.begins_with("--saves-dir=")):
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(1)
		return
	QuestDB.reload_all(true)
	QuestDB.all().erase("pedra_em_branco_nova")     # a refeita usa a mesma cova: aqui só a antiga (saves que a começaram)
	GameData.current_slot = 0
	await _mundo()
	await _cemiterio()
	for i in FINAIS:
		await _final(i)
	await _pelo_gris("q_pedra_gris_nome", "gravar_nome", {GRIS: "q_pedra_mem_gris_nome", MURK: "q_pedra_mem_murk_nome"})
	await _pelo_gris("q_pedra_gris_outro", "gravar_outro", {GRIS: "q_pedra_mem_gris_outro", "ravendell_merchant_09_sable": "q_pedra_mem_sable_outro"})
	await _pelo_gris("q_pedra_gris_lisa", "deixar_lisa", {"ravendell_lider": "q_pedra_mem_velia_lisa", "ravendell_healer_07_ashel": "q_pedra_mem_ashel_lisa"})
	await _boatos()
	await _gris_morto()
	await _saves()
	_carroceiro()
	print("PEDRA ", ok, " OK ", fail, " FAIL")
	get_tree().quit(1 if fail else 0)

func _check(nome: String, cond: bool, extra = "") -> void:
	if cond:
		ok += 1
		print("[OK]   ", nome)
	else:
		fail += 1
		print("[FAIL] ", nome, " ", str(extra).left(400))

func _mundo() -> void:
	world = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child.call_deferred(world)
	await get_tree().process_frame
	while not world.npc_manager.loaded:
		await get_tree().process_frame
	player = world.get_node("Player")
	world.enemy_spawner.spawn_timer.stop()
	player.take_damage_filter = func(_d): return false
	await _pausa(1.0)

func _pausa(s: float) -> void:
	await get_tree().create_timer(s).timeout

func _hora(h: float) -> void:
	world.day_night.freeze_hour = h
	world.day_night.set_hour(h)
	await _pausa(1.0)

func _vai(p: Vector2) -> void:
	player.global_position = p
	await _pausa(2.0)

func cova() -> Vector2:
	var r: Dictionary = QuestDB.get_quest(Q).triggers[0].reach
	return Vector2(r.x, r.y)

func no() -> String:
	return str(GameData.quests.get(Q, {}).get("node", ""))

func estado() -> String:
	return str(GameData.quests.get(Q, {}).get("status", "none"))

func cen() -> Cenario:
	return world.get_node("Cenario")

func pecas() -> Array:
	return ["cova_aberta", "cova_fechada", "pedra_branco", "pedra_branco_riscada", "trouxa_morto", "pa"].filter(func(id): return cen().no(id) != null)

func solida(id: String) -> bool:
	var s := cen().no(id)
	return s != null and s.get_children().any(func(c): return c is StaticBody2D)

const ABERTO := ["cova_aberta", "pedra_branco", "trouxa_morto", "pa"]

func zera() -> void:
	for n in get_tree().get_nodes_in_group("interactables"):
		if n is QuestInteract:
			n.free()
	world.quests._interacts.clear()
	GameData.quests.clear()
	GameData.knows.clear()
	GameData.player_tags.clear()
	GameData.world_flags.clear()
	GameData.discoveries = Discovery.VAZIO.duplicate(true)
	GameData.life = 1
	cen().atualiza()

func _morador(id: String) -> VillagerNpc:
	var mgr: NpcManager = world.npc_manager
	var n := mgr.force_spawn(mgr.def_of(id), player.global_position + Vector2(60, 0))
	n.state.trust = 20
	n.state.relation_to_player = 40
	return n

func _menu(n: VillagerNpc) -> Array:
	return world.npc_manager.flow.menu(n).map(func(t): return str(t.id))

func _ponto(id: String) -> QuestInteract:
	for n in get_tree().get_nodes_in_group("interactables"):
		if n is QuestInteract and n.qid == Q and str(n.spec.get("id", "")) == id and not n.is_queued_for_deletion():
			return n
	return null

# como o jogador: chega no ponto, vê que pode, e o trabalho termina
func _faz(id: String) -> bool:
	var p := _ponto(id)
	if p == null:
		return false
	player.global_position = p.global_position + Vector2(0, 2)
	await _pausa(0.4)
	if not p.can_interact(player):
		return false
	p.work_done(player)
	await _pausa(1.0)
	return true

func _chega() -> void:
	await _vai(cova() + Vector2(0, 600))
	await _vai(cova() + Vector2(0, 30))

func _cemiterio() -> void:
	zera()
	await _vai(cova() + Vector2(0, 110))
	_check("antes da missão: cova aberta, pedra lisa, trouxa e pá", pecas() == ABERTO, pecas())
	_check("a cova aberta barra o passo e fica abaixo de quem anda", solida("cova_aberta") and cen().no("cova_aberta").z_index < 0)
	await _pausa(2.0)
	_check("ver a cova anota a dúvida sem começar a missão", "cova_aberta" in Discovery.em_ordem("curiosidade") and estado() == "none", [Discovery.em_ordem("curiosidade"), estado()])
	# chão livre em volta e caminho a pé desde a praça
	var centro: Vector2 = WorldPlaces.pontos("ravendell")[0]
	var presos := []
	for dx in range(-48, 49, 16):
		for dy in range(-64, 33, 16):
			if not world.is_walkable(cova() + Vector2(dx, dy)):
				presos.append(Vector2(dx, dy))
	_check("o chão do cemitério é livre (sem casa, água ou árvore)", presos.is_empty(), presos)
	var alvo := Vector2i(((cova() + Vector2(-48, 24)) / 16.0).floor())
	var fila := [Vector2i((centro / 16.0).floor())]
	var visto := {fila[0]: true}
	while not fila.is_empty() and not visto.has(alvo):
		var a: Vector2i = fila.pop_front()
		for d in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			var b: Vector2i = a + d
			if not visto.has(b) and visto.size() < 40000 and world.is_walkable(Vector2(b) * 16.0 + Vector2(8, 8)):
				visto[b] = true
				fila.append(b)
	_check("dá para chegar a pé desde a praça", visto.has(alvo), [visto.size(), centro, cova()])

func _final(como: String) -> void:
	var f: Array = FINAIS[como]
	zera()
	await _chega()
	_check(como + ": chegar começa a missão, sem ter ouvido ninguém", estado() == "active" and no() == "cova", [estado(), no()])
	_check(como + ": trouxa leva ao nome", await _faz("pertences_morto") and no() == "nome", no())
	_check(como + ": os três pontos aparecem", FINAIS.keys().all(func(i): return _ponto(i) != null))
	_check(como + ": o ponto termina a missão", await _faz(como) and estado() == "done" and str(GameData.quests[Q].ending) == f[0], [estado(), no()])
	_check(como + ": world_flag " + f[1], bool(GameData.world_flags.get(f[1], false)), GameData.world_flags.keys())
	_check(como + ": cova fechada, pedra certa, sem trouxa e pá", pecas() == ["cova_fechada", f[2]], pecas())
	_check(como + ": a cova fechada não barra", not solida("cova_fechada"))
	var sobra := (FINAIS.keys() + ["pertences_morto", "pedra_lisa"]).filter(func(i): return _ponto(i) != null and _ponto(i).can_interact(player))
	_check(como + ": nenhum outro ponto sobra para usar", sobra.is_empty(), sobra)

# Terminar falando com o Gris, e a cidade lembrar
func _pelo_gris(topico: String, como: String, lembra: Dictionary) -> void:
	var f: Array = FINAIS[como]
	var mgr: NpcManager = world.npc_manager
	zera()
	await _chega()
	await _faz("pertences_morto")
	var gris := _morador(GRIS)
	_check(topico + ": Gris oferece", topico in _menu(gris), _menu(gris))
	mgr.run_topic(gris, topico)
	await _pausa(1.0)
	_check(topico + ": a conversa termina a missão", estado() == "done" and str(GameData.quests[Q].ending) == f[0], [estado(), no()])
	_check(topico + ": a cova muda igual", pecas() == ["cova_fechada", f[2]], pecas())
	for id in lembra:
		var m := _menu(_morador(id))
		_check("%s: %s lembra" % [topico, id], lembra[id] in m, m)

func _boatos() -> void:
	zera()
	var mgr: NpcManager = world.npc_manager
	mgr.learn("cova_sem_nome")
	mgr.learn("passageiro_sumido")
	await _chega()
	_check("já ouviu os boatos: a missão abre igual", estado() == "active" and no() == "cova", [estado(), no()])
	var ids := _menu(_morador(MURK))
	_check("já ouviu o passageiro: Murk usa a fala de quem ouviu", "q_pedra_murk_ouviu" in ids and not "q_pedra_murk" in ids, ids)
	_check("já ouviu: Gris fala do moço", "q_pedra_gris" in _menu(_morador(GRIS)))

func _gris_morto() -> void:
	zera()
	world.npc_manager.die(GRIS, "teste")
	await _chega()
	_check("Gris morto: missão abre e a trouxa leva ao nome", estado() == "active" and await _faz("pertences_morto") and no() == "nome", [estado(), no()])
	_check("Gris morto: dá para terminar na própria cova", await _faz("deixar_lisa") and estado() == "done", [estado(), no()])

func _recarrega() -> void:
	SaveManager.save_game(player)
	world.free()
	GameData.quests.clear()
	GameData.world_flags.clear()
	_check("carregou o save", SaveManager.load_game(0))
	await _mundo()

func _saves() -> void:
	zera()
	await _chega()
	await _faz("pertences_morto")
	await _recarrega()
	_check("save no meio: nó, pontos e cemitério voltam", estado() == "active" and no() == "nome" and _ponto("gravar_nome") != null and pecas() == ABERTO, [estado(), no(), pecas()])
	_check("save no meio: termina depois de carregar", await _faz("gravar_nome") and estado() == "done", [estado(), no()])
	await _recarrega()
	_check("save depois do fim: cova fechada e pedra riscada", estado() == "done" and pecas() == ["cova_fechada", "pedra_branco_riscada"], [estado(), pecas()])
	await _vai(cova() + Vector2(0, 30))
	var sobra := FINAIS.keys().filter(func(i): return _ponto(i) != null and _ponto(i).can_interact(player))
	_check("save depois do fim: nada volta a ser usável", sobra.is_empty(), sobra)

func _boato_de(n: VillagerNpc) -> bool:
	var mgr: NpcManager = world.npc_manager
	var a: Dictionary = mgr.flow.assuntos.filter(func(x): return str(x.id) == "passageiro_sumido")[0]
	return DialogueRules.check(a.boato, mgr.context(n))

func _carroceiro() -> void:
	zera()
	var mgr: NpcManager = world.npc_manager
	var dir: WorldDirector = world.get_node("WorldDirector")
	var rng := RandomNumberGenerator.new()
	rng.seed = 3
	var um: String = dir._add_visitor("ravendell", 1, rng).visitor
	_check("o forasteiro de Ravendell é um brennan", mgr.def_of(um).species == "brennan", mgr.def_of(um).species)
	_check("o boato do passageiro sai com ele", _boato_de(_morador(um)))
	var dois: String = dir._add_visitor("ravendell", 2, rng).visitor
	_check("com ele na vila, o próximo é qualquer um e não conta", mgr.def_of(dois).species != "brennan" and not _boato_de(_morador(dois)), mgr.def_of(dois).species)
	_check("outro morador não conta", not _boato_de(_morador(MURK)))
	for id in [um, dois]:
		GameData.world_actors.erase(id)
		mgr.remove_world_actor(id)
	mgr.learn("passageiro_sumido")
	var tres: String = dir._add_visitor("ravendell", 3, rng).visitor
	_check("já sabendo do passageiro, o carroceiro não vem", mgr.def_of(tres).species != "brennan", mgr.def_of(tres).species)
