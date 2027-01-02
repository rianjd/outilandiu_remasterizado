extends Node
# A corrente do sapo inteira no jogo de verdade, com quadros: ver, perguntar, ir à margem de dia
# e de noite, cada final, salvar e carregar no meio. Sai 1 se algo falhar.
#   godot --headless --path . res://tests/CuriosidadeProva.tscn -- --saves-dir=<pasta nova>

const Q := "agua_acesa"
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
	QuestDB.reload_all(true)      # agua_acesa fica desligada em _ativas.json: só este teste a liga
	await _mundo()
	await _corrente()
	await _finais()
	print("PROVA ", ok, " OK ", fail, " FAIL")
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
	await _pausa(1.6)

func _vai(p: Vector2) -> void:
	player.global_position = p
	await _pausa(2.0)

func margem() -> Vector2:
	var v: Dictionary = Discovery.dados().curiosidade.rio_visto.ver
	return Vector2(v.x, v.y)

func no() -> String:
	return str(GameData.quests.get(Q, {}).get("node", ""))

func estado() -> String:
	return str(GameData.quests.get(Q, {}).get("status", ""))

func duvidas() -> Array:
	return GameData.discoveries.curiosidade.keys()

func _morador(vila: String, serve: Callable) -> VillagerNpc:
	var mgr: NpcManager = world.npc_manager
	for d in mgr.living(vila):
		if serve.call(d):
			var n := mgr.force_spawn(d, player.global_position + Vector2(60, 0))
			n.state.trust = 20
			n.state.relation_to_player = 40
			return n
	return null

func _pergunta(n: VillagerNpc, id: String) -> bool:
	var mgr: NpcManager = world.npc_manager
	if not id in mgr.flow.menu(n).map(func(t): return str(t.id)):
		return false
	mgr.run_topic(n, id)
	return true

func _usa(id: String) -> bool:
	for n in get_tree().get_nodes_in_group("interactables"):
		if n is QuestInteract and str(n.spec.get("id", "")) == id and n.qid == Q:
			player.global_position = n.global_position + Vector2(0, 6)
			await _pausa(0.6)
			if not n.can_interact(player):
				return false
			n.interact(player)
			await _pausa(3.0)
			return true
	return false

func _corrente() -> void:
	await _hora(10.0)
	var casa: Vector2 = player.global_position
	var sapo: Enemy = world.enemy_spawner.spawn_at("sapo", casa + Vector2(60, 0))
	sapo.global_position = casa + Vector2(60, 0)
	sapo.process_mode = Node.PROCESS_MODE_DISABLED
	sapo.health = 1.0e9      # a praça já vem com guarda, que mataria o bicho de mostra
	var muro := StaticBody2D.new()
	var forma := CollisionShape2D.new()
	forma.shape = RectangleShape2D.new()
	forma.shape.size = Vector2(8, 400)
	muro.add_child(forma)
	world.add_child(muro)
	muro.global_position = casa + Vector2(30, 0)
	await _pausa(2.0)
	_check("com parede no meio não se vê", duvidas().is_empty(), duvidas())
	muro.free()
	await _pausa(2.0)
	_check("ver o sapo anota", duvidas() == ["sapo_brejo"], duvidas())
	var legenda := get_tree().get_first_node_in_group(Caption.GROUP) as Caption
	_check("o aviso sai na legenda", legenda.text == "Descobriu: Sapo do brejo" or PlayerLog.count("curiosidade") == 1.0, legenda.text)
	sapo.free()
	var velho := _morador("azhara", func(d): return d.age_group() == "old" and d.role != "leader")
	_check("ouvir a lenda perguntando do sapo", _pergunta(velho, "f:sapo_brejo:0") and GameData.knows.has("rio_que_brilha"))
	var cura := _morador("azhara", func(d): return d.role == "healer" and d.species == "sibilantes")
	_check("perguntar do rio dá a direção", _pergunta(cura, "f:rio_ouvido:0") and GameData.knows.has("rio_onde"))
	_check("as três anotações", duvidas() == ["sapo_brejo", "rio_ouvido", "rio_onde"], duvidas())
	await _vai(margem() + Vector2(0, -30))
	_check("de dia a margem começa a missão", estado() == "active" and no() == "margem", [estado(), no()])
	_check("de dia: o pote está lá e nada de água acesa", get_tree().get_nodes_in_group("interactables").any(func(n): return n is QuestInteract and n.spec.get("id") == "pote_margem") and not "rio_visto" in duvidas(), duvidas())
	var luz := world.get_node_or_null("DayNightCycle/NightLights")
	_check("de dia a luz da água está apagada", luz != null and luz.factor < 0.05, luz.factor if luz else "sem NightLights")
	# salvar e carregar no meio (nó "margem", três anotações)
	SaveManager.save_game(player)
	var antes := Discovery.em_ordem("curiosidade")
	world.free()
	GameData.quests.clear()
	GameData.discoveries = Discovery.VAZIO.duplicate(true)
	_check("carregou o save", SaveManager.load_game(0))
	await _mundo()
	_check("carregado: missão e anotações de volta", estado() == "active" and no() == "margem" and Discovery.em_ordem("curiosidade") == antes, [estado(), no(), Discovery.em_ordem("curiosidade")])
	await _hora(22.0)
	await _vai(margem() + Vector2(0, -30))
	_check("de noite a água acende", no() == "acesa", no())
	_check("de noite: a anotação do lugar", "rio_visto" in duvidas(), duvidas())
	luz = world.get_node("DayNightCycle/NightLights")
	_check("de noite a luz da água acende", luz.factor > 0.5 and luz._active.any(func(a): return a.src.kind == "agua"), [luz.factor, luz._active.size()])
	SaveManager.save_game(player)

func _de_volta() -> void:
	# volta ao save feito com a água acesa
	world.free()
	SaveManager.load_game(0)
	await _mundo()
	await _hora(22.0)
	await _vai(margem() + Vector2(0, -30))

func _finais() -> void:
	await _usa("beber_agua")
	_check("final beber", estado() == "done" and no() == "bebeu" and GameData.world_flags.get("agua_acesa_bebida", false), [estado(), no()])
	await _de_volta()
	_check("carregado na água acesa", estado() == "active" and no() == "acesa", [estado(), no()])
	await _usa("esperar_pote")
	_check("sentar e esperar", no() == "vigia", no())
	world.day_night.freeze_hour = -1.0      # o relógio anda para a manhã seguinte
	world.day_night.advance_to_hour(7.0)
	await _hora(7.0)
	await _vai(margem() + Vector2(0, -30))
	_check("final amanheceu: pote seco", estado() == "done" and no() == "amanheceu", [estado(), no()])
	await _de_volta()
	await _usa("encher_agua")
	_check("encher o cantil", no() == "com_agua", no())
	SaveManager.save_game(player)
	await _usa("devolver_agua")
	_check("final devolver", estado() == "done" and no() == "devolveu", [estado(), no()])
	for caso in [["q_agua_vesha", "entregou_vesha", func(d): return d.id == "azhara_healer_03_vesha", "azhara"],
			["q_agua_curandeiro", "entregou_outro", func(d): return d.role == "healer", "brasa"]]:
		await _de_volta()
		var cura := _morador(caso[3], caso[2])
		var dinheiro: int = player.money
		_check("final %s: a opção aparece" % caso[1], cura != null and _pergunta(cura, caso[0]), cura.def.id if cura else "sem curandeiro")
		await _pausa(1.0)
		_check("final %s" % caso[1], estado() == "done" and no() == caso[1] and GameData.world_flags.get("agua_acesa_entregue", false), [estado(), no(), player.money - dinheiro])
