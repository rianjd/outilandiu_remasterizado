extends Node
# "Visita come primeiro" (Forte Rubro) no jogo de verdade, com quadros: o velho garantido na roda,
# as peças pelo que está salvo, os dois finais por interação e por conversa, sem ouvir o boato,
# Ossel morto pelo jogador, Torak morto, save antigo, save no meio, virar o dia e várias visitas
# ao mesmo tempo. Sai 1 se algo falhar.
#   godot --headless --path . res://tests/RubroMissao.tscn -- --saves-dir=<pasta nova>

const Q := "visita_come_primeiro"
const OSSEL := "sangue_visita_ossel"
const TORAK := "sangue_lider"
const ASHEN := "sangue_innkeeper_07_ashen"
const FINAIS := {
	"dizer_na_roda": ["nome_dito", "rubro_nome_dito"],
	"queimar_recado": ["queimado", "rubro_recado_queimado"],
}
const PECAS := ["roda_fogo", "roda_partida", "tronco_pele", "toco", "toco_tombado", "pele_chao", "tigela_virada", "lanca_hurko", "suporte_vazio"]
const INTEIRA := ["lanca_hurko", "pele_chao", "roda_fogo", "toco", "tronco_pele"]
var world: Node
var player: Node2D
var ok := 0
var fail := 0

func _ready() -> void:
	if not Array(OS.get_cmdline_user_args()).any(func(a): return a.begins_with("--saves-dir=")):
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(1)
		return
	QuestDB.reload_all(true, ["res://tests/missoes/"])
	GameData.current_slot = 0
	await _mundo()
	await _roda_e_visita()
	for i in FINAIS:
		await _final(i)
	await _conversa("q_rubro_torak_dizer", TORAK, "dizer_na_roda", {TORAK: "q_rubro_mem_torak_nome", OSSEL: "q_rubro_mem_ossel_nome"})
	await _conversa("q_rubro_ossel_queimar", OSSEL, "queimar_recado", {TORAK: "q_rubro_mem_torak_fogo", OSSEL: "q_rubro_mem_ossel_fogo"})
	await _conversa("q_rubro_ashen_queimar", ASHEN, "queimar_recado", {ASHEN: "q_rubro_mem_ashen_fogo"})
	await _ossel_morto()
	await _torak_morto()
	await _saves()
	await _virar_dia()
	await _duas_visitas()
	print("RUBRO ", ok, " OK ", fail, " FAIL")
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

func roda() -> Vector2:
	return WorldPlaces.pontos("sangue")[0] + Vector2(-24, 104)

func no() -> String:
	return str(GameData.quests.get(Q, {}).get("node", ""))

func estado() -> String:
	return str(GameData.quests.get(Q, {}).get("status", "none"))

func cen() -> Cenario:
	return world.get_node("Cenario")

func dir() -> WorldDirector:
	return world.get_node("WorldDirector")

func pecas() -> Array:
	var out := PECAS.filter(func(id): return cen().no(id) != null)
	out.sort()
	return out

func presente(id := OSSEL) -> bool:
	return GameData.world_actors.has(id) and world.npc_manager.def_of(id) != null and world.npc_manager.is_alive(id)

func na_roda() -> bool:
	return bool(GameData.world_flags.get("velho_na_roda", false))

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
	for id in GameData.world_actors.keys():
		if GameData.world_actors[id].has("missao"):
			GameData.world_actors.erase(id)
			world.npc_manager.remove_world_actor(id)
	# cada caso começa com todos vivos
	for id in [OSSEL, TORAK, ASHEN]:
		var st: NpcState = world.npc_manager.state(id)
		st.alive = true
		st.health = 1.0
		st.flags.clear()
		world.npc_manager.commit(st)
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

func _comeca() -> void:
	zera()
	await _vai(roda() + Vector2(0, 500))
	await _pausa(1.5)
	await _vai(roda() + Vector2(-60, 48))
	await _pausa(1.5)

func _ate_nome() -> void:
	await _comeca()
	await _faz("servir_prato")
	player.collect_item(QuestDB.item_id("CARNE_ASSADA"), 1)
	await _faz("por_carne")
	await _faz("abrir_recado")

func _roda_e_visita() -> void:
	await _vai(roda() + Vector2(0, 250))
	await _pausa(2.0)
	_check("sem ouvir nada, o velho já está na roda", presente() and na_roda(), [GameData.world_actors.keys(), GameData.world_flags.keys()])
	var d: NpcDef = world.npc_manager.def_of(OSSEL)
	_check("é Ossel, vultari de 72 anos", d != null and d.display_name == "Ossel" and d.species == "vultari" and d.age == 72, d.display_name if d else "")
	_check("tem corpo de vultari, não o do morador que serve de molde", d != null and str(d.look.body) == str(NpcDef.from_dict({"species": "vultari"}).look.body), d.look if d else "")
	_check("tem a flag velho_da_roda", bool(world.npc_manager.state(OSSEL).flags.get("velho_da_roda", false)))
	var lugar: Vector2 = d.assento
	await _vai(lugar + Vector2(-60, 0))
	await _pausa(12.0)
	var n = world.npc_manager.npcs.get(OSSEL)
	_check("fica parado no lugar dele", is_instance_valid(n) and n.position.distance_to(lugar) < 6.0, [n.position if is_instance_valid(n) else null, lugar])
	for h in [3.0, 13.0, 23.0]:
		_check("às %d h o lugar é o mesmo" % h, world.npc_manager.virtual_pos(d, h) == lugar)
	_check("evento do mundo não o mata", dir()._protected(d))
	_check("o boato sai com ele na roda", DialogueRules.check({"world_flag": {"velho_na_roda": true}}, {"world_flags": GameData.world_flags}))
	_check("antes: roda inteira, assentos, pele e lança; sem tigela", pecas() == INTEIRA, pecas())
	# chão livre, fora de rua, e caminho a pé desde a praça
	var presos := []
	for dy in range(-76, 61, 8):
		for dx in range(-86, 109, 8):
			var p := roda() + Vector2(dx, dy)
			if str(world.biome_at(p)) != "redland" or not world.is_walkable(p):
				presos.append([dx, dy, world.biome_at(p)])
	_check("o chão da roda é terra, sem rua nem casa", presos.is_empty(), presos)
	var alvo := Vector2i(((roda() + Vector2(-60, 40)) / 16.0).floor())
	var fila := [Vector2i((WorldPlaces.pontos("sangue")[0] / 16.0).floor())]
	var visto := {fila[0]: true}
	var i := 0
	while i < fila.size() and not visto.has(alvo) and visto.size() < 40000:
		var a: Vector2i = fila[i]
		i += 1
		for dv in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			var b: Vector2i = a + dv
			if not visto.has(b) and world.is_walkable(Vector2(b) * 16.0 + Vector2(8, 8)):
				visto[b] = true
				fila.append(b)
	_check("dá para chegar a pé desde a praça", visto.has(alvo), visto.size())

func _final(como: String) -> void:
	var f: Array = FINAIS[como]
	await _comeca()
	_check(como + ": chegar começa a missão, sem ter ouvido o boato", estado() == "active" and no() == "panela", [estado(), no()])
	_check(como + ": o prato", await _faz("servir_prato") and no() == "fome", no())
	_check(como + ": sem carne nada anda", _ponto("por_carne") != null and no() == "fome")
	player.collect_item(QuestDB.item_id("CARNE_ASSADA"), 1)
	_check(como + ": a carne leva à tigela", await _faz("por_carne") and no() == "tigela", no())
	_check(como + ": tigela virada aparece", "tigela_virada" in pecas(), pecas())
	_check(como + ": o recado leva ao nome", await _faz("abrir_recado") and no() == "nome", no())
	_check(como + ": o ponto termina a missão", await _faz(como) and estado() == "done" and str(GameData.quests[Q].ending) == f[0], [estado(), no()])
	_check(como + ": world_flag " + f[1], bool(GameData.world_flags.get(f[1], false)), GameData.world_flags.keys())
	_confere_pecas(como, como)
	_check(como + ": no mesmo dia Ossel continua ali", presente())

func _confere_pecas(caso: String, como: String) -> void:
	var p := pecas()
	if como == "dizer_na_roda":
		_check(caso + ": roda partida e suporte vazio", "roda_partida" in p and "suporte_vazio" in p and not "roda_fogo" in p and not "lanca_hurko" in p, p)
	else:
		_check(caso + ": roda inteira e lança no lugar", "roda_fogo" in p and "lanca_hurko" in p and not "roda_partida" in p, p)
	_check(caso + ": a tigela fica", "tigela_virada" in p, p)

# Terminar falando com alguém, e a cidade lembrar
func _conversa(topico: String, quem: String, como: String, lembra: Dictionary) -> void:
	var f: Array = FINAIS[como]
	var mgr: NpcManager = world.npc_manager
	await _ate_nome()
	var n := _morador(quem)
	_check(topico + ": o tópico aparece", topico in _menu(n), _menu(n))
	mgr.run_topic(n, topico)
	await _pausa(1.0)
	_check(topico + ": a conversa termina a missão", estado() == "done" and str(GameData.quests[Q].ending) == f[0], [estado(), no()])
	_confere_pecas(topico, como)
	for id in lembra:
		var m := _menu(_morador(id))
		_check("%s: %s lembra" % [topico, id], lembra[id] in m, m)

func _ossel_morto() -> void:
	await _comeca()
	await _faz("servir_prato")
	var n := _morador(OSSEL)
	n.sofre(100000.0, player)
	await _pausa(2.0)
	_check("o jogador consegue matar Ossel", not world.npc_manager.is_alive(OSSEL))
	_check("Ossel morto: a missão segue para a tigela", no() == "tigela", [estado(), no()])
	_check("Ossel morto: sai a flag velho_na_roda", not na_roda())
	world.day_night.advance_to_hour(8.0)
	await _pausa(2.5)
	_check("Ossel morto: não volta no dia seguinte", not presente() and not na_roda() and not GameData.world_actors.has(OSSEL))
	_check("Ossel morto: dá para terminar", await _faz("abrir_recado") and await _faz("queimar_recado") and estado() == "done", [estado(), no()])
	zera()
	world.npc_manager.die(OSSEL, "teste")
	await _vai(roda() + Vector2(0, 30))
	_check("morto antes de tudo: nem ele, nem boato, nem missão", not presente() and not na_roda() and estado() == "none", [estado()])

func _torak_morto() -> void:
	zera()
	world.npc_manager.die(TORAK, "teste")
	await _vai(roda() + Vector2(0, 500))
	await _vai(roda() + Vector2(-60, 48))
	await _pausa(1.5)
	_check("Torak morto: a missão abre", estado() == "active", estado())
	await _faz("servir_prato")
	player.collect_item(QuestDB.item_id("CARNE_ASSADA"), 1)
	await _faz("por_carne")
	await _faz("abrir_recado")
	_check("Torak morto: termina dizendo na roda", await _faz("dizer_na_roda") and estado() == "done", [estado(), no()])

func _recarrega(antigo := false) -> void:
	SaveManager.save_game(player)
	world.free()
	GameData.quests.clear()
	GameData.world_flags.clear()
	GameData.world_actors.clear()
	_check("carregou o save", SaveManager.load_game(0))
	if antigo:      # save de antes desta missão: nada dela lá dentro
		GameData.world_actors.clear()
		GameData.world_flags.clear()
		GameData.npc_states.erase(OSSEL)
		GameData.quests.erase(Q)
	await _mundo()

func _saves() -> void:
	await _ate_nome()
	await _recarrega()
	await _pausa(2.0)
	_check("save no meio: nó, pontos, tigela e Ossel voltam", estado() == "active" and no() == "nome" and _ponto("dizer_na_roda") != null and "tigela_virada" in pecas() and presente() and na_roda(), [estado(), no(), pecas()])
	_check("depois de carregar há um Ossel só", world.npc_manager.villages.sangue.npcs.filter(func(x): return x.id == OSSEL).size() == 1)
	_check("save no meio: termina depois de carregar", await _faz("dizer_na_roda") and estado() == "done", [estado(), no()])
	await _recarrega()
	_check("save depois do fim: roda partida", estado() == "done" and "roda_partida" in pecas(), [estado(), pecas()])
	await _recarrega(true)
	await _vai(roda() + Vector2(0, 200))
	_check("save antigo: Ossel chega sozinho", presente() and na_roda() and pecas() == INTEIRA, [presente(), na_roda(), pecas()])

func _virar_dia() -> void:
	await _comeca()
	for i in 4:
		world.day_night.advance_to_hour(8.0)
		await _pausa(1.5)
	_check("quatro dias depois, sem final, Ossel continua", presente() and na_roda() and int(GameData.world_actors[OSSEL].until) == world.npc_manager.day_number())
	await _faz("servir_prato")
	player.collect_item(QuestDB.item_id("CARNE_ASSADA"), 1)
	await _faz("por_carne")
	await _faz("abrir_recado")
	await _faz("queimar_recado")
	world.day_night.advance_to_hour(8.0)
	await _pausa(2.5)
	_check("acabada a missão, no dia seguinte ele foi embora", not GameData.world_actors.has(OSSEL) and world.npc_manager.def_of(OSSEL) == null and not na_roda())

# O mesmo mecanismo com duas pessoas e "when" (é o que outra missão vai usar)
func _duas_visitas() -> void:
	zera()
	var antes: Array = dir().visitantes.duplicate()
	for k in ["um", "dois"]:
		var c: Dictionary = antes.filter(func(x): return x.get("id") == OSSEL)[0].duplicate(true)
		c.merge({"id": "teste_" + k, "nome": k, "age": 30, "liga": ["flag_" + k], "x": c.x + (20.0 if k == "um" else -20.0),
			"when": {"not_world_flag": {"saiu_" + k: true}}}, true)
		dir().visitantes.append(c)
	await _pausa(2.0)
	_check("três visitas de missão ao mesmo tempo", presente("teste_um") and presente("teste_dois") and presente())
	GameData.world_flags["saiu_um"] = true
	await _pausa(2.0)
	_check("quem o when não aceita mais sai na hora, o outro fica", not GameData.world_actors.has("teste_um") and presente("teste_dois") and not GameData.world_flags.has("flag_um") and GameData.world_flags.has("flag_dois"))
	dir().visitantes = antes
	for id in ["teste_dois"]:
		GameData.world_actors.erase(id)
		world.npc_manager.remove_world_actor(id)
