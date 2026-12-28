extends Node
# Mina de Brasa no formato missão dúvida, no jogo de verdade, com quadros: as três anotações, a
# missão que só começa ao chegar à mina, a porta como saída sem a Brida, pular tudo, save no meio.
# Mais: as 14 descobertas de bicho (nascem ao ver, a pergunta tem quem sabe e quem não sabe).
# Sai 1 se algo falhar.
#   godot --headless --path . res://tests/MinaProva.tscn -- --saves-dir=<pasta nova>

const Q := "sombras_mina"
var world: Node
var player: Node2D
var ok := 0
var fail := 0

func _ready() -> void:
	if not Array(OS.get_cmdline_user_args()).any(func(a): return a.begins_with("--saves-dir=")):
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(1)
		return
	GameData.current_slot = 0
	await _mundo()
	_bichos()
	await _caminho_inteiro()
	await _pulando()
	await _brida_morta()
	await _saves()
	_save_antigo()
	await _criaturas()
	print("MINA ", ok, " OK ", fail, " FAIL")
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

func mina() -> Vector2:
	var r: Dictionary = QuestDB.get_quest(Q).triggers[0].reach
	return Vector2(r.x, r.y)

func no() -> String:
	return str(GameData.quests.get(Q, {}).get("node", ""))

func estado() -> String:
	return str(GameData.quests.get(Q, {}).get("status", "none"))

func duvidas() -> Array:
	return Discovery.em_ordem("curiosidade")

func zera() -> void:
	for n in get_tree().get_nodes_in_group("interactables"):
		if n is QuestInteract:
			n.free()
	GameData.quests.clear()
	GameData.knows.clear()
	GameData.player_tags.clear()
	GameData.discoveries = Discovery.VAZIO.duplicate(true)
	GameData.life = 1

func _morador(id: String) -> VillagerNpc:
	var mgr: NpcManager = world.npc_manager
	var d: NpcDef = mgr.def_of(id)
	var n := mgr.force_spawn(d, player.global_position + Vector2(60, 0))
	n.state.trust = 20
	n.state.relation_to_player = 40
	return n

func _porta() -> QuestInteract:
	for n in get_tree().get_nodes_in_group("interactables"):
		if n is QuestInteract and n.qid == Q and str(n.spec.get("id", "")) == "porta_entrada":
			return n
	return null

# examina a porta como o jogador: chega perto, vê que pode, e o trabalho termina
func _examina() -> bool:
	var porta := _porta()
	if porta == null:
		return false
	player.global_position = porta.global_position + Vector2(0, 6)
	await _pausa(0.4)
	if not porta.can_interact(player):
		return false
	porta.work_done(player)
	await _pausa(1.0)
	return true

func _caminho_inteiro() -> void:
	zera()
	await _hora(22.0)
	var mgr: NpcManager = world.npc_manager
	await _vai(mina() + Vector2(0, 600))
	var brida := _morador("brasa_brida")
	mgr.learn("luz_mina_velha")
	var ids: Array = mgr.flow.menu(brida).map(func(t): return str(t.id))
	_check("já ouviu o boato: Brida ainda fala da luz", "q_mina_ja_ouviu" in ids and not "q_mina_chamada" in ids, ids)
	zera()
	_check("brida oferece a luz", "q_mina_chamada" in mgr.flow.menu(brida).map(func(t): return str(t.id)))
	mgr.run_topic(brida, "q_mina_chamada")
	_check("q_mina_chamada ensina a luz e NÃO inicia a missão", GameData.knows.has("luz_mina_velha") and estado() == "none", [estado(), GameData.knows.keys()])
	_check("anotação 1: a luz do morro", duvidas() == ["luz_morro"], duvidas())
	mgr.learn("rio_brasa_estranho")
	_check("anotação 2: o rio escuro", duvidas() == ["luz_morro", "rio_escuro"], duvidas())
	mgr.learn("marcas_carroca")
	_check("anotação 3: a roda na lama", duvidas() == ["luz_morro", "rio_escuro", "roda_na_lama"], duvidas())
	_check("anotar não começa missão", estado() == "none", estado())
	await _vai(mina())
	_check("chegar à mina começa a missão em mina_encontrada", estado() == "active" and no() == "mina_encontrada", [estado(), no()])
	_check("a porta aparece em mina_encontrada", _porta() != null)
	_check("a missão começada não anota nada a mais", duvidas().size() == 3, duvidas())
	_check("examinar a porta leva a investigar_mina", await _examina() and no() == "investigar_mina", [estado(), no()])

func _pulando() -> void:
	zera()
	await _vai(mina() + Vector2(0, 600))
	await _vai(mina())
	_check("pulando: a missão abre sem anotação", estado() == "active" and no() == "mina_encontrada" and duvidas().is_empty(), [no(), duvidas()])
	var mgr: NpcManager = world.npc_manager
	mgr.learn("luz_mina_velha")
	mgr.learn("rio_brasa_estranho")
	mgr.learn("marcas_carroca")
	_check("pulando: o que ouve depois não vira anotação", duvidas().is_empty(), duvidas())
	var brida := _morador("brasa_brida")
	_check("missão começada: Brida não oferece q_mina_chamada", not "q_mina_chamada" in mgr.flow.menu(brida).map(func(t): return str(t.id)))
	_check("pulando: porta leva a investigar_mina", await _examina() and no() == "investigar_mina", no())

func _brida_morta() -> void:
	zera()
	world.npc_manager.die("brasa_brida", "teste")
	await _vai(mina() + Vector2(0, 600))
	await _vai(mina())
	_check("Brida morta: a missão abre", estado() == "active" and no() == "mina_encontrada", [estado(), no()])
	_check("Brida morta: a porta destrava a missão", await _examina() and no() == "investigar_mina", no())

func _recarrega() -> void:
	SaveManager.save_game(player)
	world.free()
	GameData.quests.clear()
	GameData.discoveries = Discovery.VAZIO.duplicate(true)
	_check("carregou o save", SaveManager.load_game(0))
	await _mundo()

func _saves() -> void:
	zera()
	await _vai(mina() + Vector2(0, 600))
	world.npc_manager.learn("luz_mina_velha")
	world.quests.start(Q)
	await _pausa(0.5)
	_check("save: começa em ouvir_brida", no() == "ouvir_brida", no())
	var antes := duvidas()
	await _recarrega()
	_check("save em ouvir_brida abre igual", estado() == "active" and no() == "ouvir_brida" and duvidas() == antes, [estado(), no(), duvidas()])
	await _vai(mina())
	_check("depois de carregar, chegar à mina leva a investigar_mina", no() == "investigar_mina", no())
	await _recarrega()
	_check("save em investigar_mina abre igual", estado() == "active" and no() == "investigar_mina", [estado(), no()])
	zera()
	world.quests.start(Q, null, "mina_encontrada")
	await _pausa(0.5)
	await _recarrega()
	_check("save em mina_encontrada: a porta volta e leva adiante", _porta() != null and await _examina() and no() == "investigar_mina", [no(), _porta() != null])

# save de antes das dúvidas, com a missão em andamento: nada é anotado nem avisado
func _save_antigo() -> void:
	zera()
	var log: ActivityLogger = world.get_node("ActivityLogger")
	log._avisos.clear()
	for f in ["luz_mina_velha", "rio_brasa_estranho", "marcas_carroca"]:
		GameData.knows[f] = {"day": 1, "from": "", "vida": 1}
	GameData.quests[Q] = {"status": "active", "node": "investigar_mina"}
	Discovery.calado()
	_check("save antigo com a missão andando: nenhuma anotação nasce", duvidas().is_empty() and log._avisos.is_empty(), [duvidas(), log._avisos])
	GameData.quests.clear()
	Discovery.calado()
	_check("save antigo sem a missão: entra calado, sem aviso", not duvidas().is_empty() and log._avisos.is_empty(), [duvidas(), log._avisos])
	zera()

# As 14 descobertas de bicho: o dado de cada uma
var _lista: Array = []

func _bichos() -> void:
	var c: Dictionary = Discovery.dados().curiosidade
	_lista = c.keys().filter(func(id): return c[id].has("ver") and c[id].ver.has("bicho") and id != "sapo_brejo")

func _criaturas() -> void:
	_check("são 14 descobertas de bicho", _lista.size() == 14, _lista.size())
	var assuntos := {}
	for a in DialogueTopics._read("res://data/dialogue/assuntos.json").assuntos:
		assuntos[str(a.id)] = a
	var c: Dictionary = Discovery.dados().curiosidade
	var logger: ActivityLogger = world.get_node("ActivityLogger")
	await _hora(12.0)
	await _hora_certa()
	for id in _lista:
		var tipo: String = c[id].ver.bicho
		zera()
		logger._olhou.clear()
		logger._avisos.clear()
		var casa: Vector2 = player.global_position
		var b: Enemy = world.enemy_spawner.spawn_at(tipo, casa + Vector2(40, 0))
		if b == null:
			_check("%s: nasce o bicho %s" % [id, tipo], false)
			continue
		b.global_position = casa + Vector2(40, 0)
		b.process_mode = Node.PROCESS_MODE_DISABLED
		for i in 3:
			logger._olha()
		_check("%s: ver o bicho anota" % id, duvidas() == [id] and PlayerLog.has_tag("viu:" + id), duvidas())
		b.free()
		var a: Dictionary = assuntos.get(id, {})
		var rs: Array = a.get("camadas", [{}])[0].get("r", [])
		_check("%s: há assunto ligado à anotação" % id, a.get("base", {}).get("intriga", []) == [id], a.get("base", ""))
		_check("%s: resposta de quem sabe" % id, rs.any(func(r): return r.has("when") and not r.get("leigo", false)), rs.size())
		_check("%s: resposta de quem não sabe" % id, rs.any(func(r): return r.get("leigo", false) or not r.has("when")), rs.size())
	zera()

func _hora_certa() -> void:
	PlayerLog.hour = 12.0
