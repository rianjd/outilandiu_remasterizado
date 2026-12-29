extends Node
# Chamada das missões iniciais (REGRA: toda missão tem quem a comente antes de começar): quem nasceu
# na cidade ouve até a 2ª conversa, seja quem for o morador; diário e mapa mudam; chegar ao lugar
# começa a missão; quem visita não é forçado; com a cova aberta ninguém fala da xícara do morto.
# Sai 1 se algo falhar.
#   godot --headless --path . res://tests/ChamadaRegras.tscn -- --saves-dir=<pasta nova>

const SEMENTES := 10
var world: Node
var player: Node2D
var mgr: NpcManager
var ok := 0
var fail := 0

func _ready() -> void:
	if not Array(OS.get_cmdline_user_args()).any(func(a): return a.begins_with("--saves-dir=")):
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(1)
		return
	GameData.current_slot = 0
	await _mundo()
	await _cidade("ravendell", "pedra_em_branco_nova", "cova_falada")
	await _cidade("brasa", "sombras_mina", "luz_morro")
	print("CHAMADA ", ok, " OK ", fail, " FAIL")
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
	mgr = world.npc_manager
	player = world.get_node("Player")
	world.enemy_spawner.spawn_timer.stop()
	player.take_damage_filter = func(_d): return false
	world.day_night.freeze_hour = 12.0
	world.day_night.set_hour(12.0)
	await _pausa(1.0)

func _pausa(s: float) -> void:
	await get_tree().create_timer(s).timeout

func _vai(p: Vector2, s := 1.5) -> void:
	player.global_position = p
	await _pausa(s)

# Jogo novo sem recarregar o mundo
func _novo(cidade: String) -> void:
	GameData.new_game(0, "Teste", "human", cidade)
	mgr.states.clear()
	for n in mgr.npcs.values().filter(is_instance_valid):
		n.state = mgr.state(n.def.id)

# Todos os que moram lá, na rua ou não
func _moradores(cidade: String) -> Array:
	var defs: Array = mgr.villages[cidade].npcs.filter(func(d): return not str(d.id).begins_with("visit_"))
	defs.sort_custom(func(x, y): return x.id < y.id)
	return defs.map(func(d): return mgr.npcs[d.id] if is_instance_valid(mgr.npcs.get(d.id)) else mgr.force_spawn(d, d.assento))

# Uma conversa como a do jogo: abre e conta como conversada. true = já ouviu o fato
func _conversa(n: VillagerNpc, fato: String) -> bool:
	mgr.flow.abre(n)
	mgr.on_talked(n)
	return Discovery.sabe_nesta_vida(fato)

func _cidade(cidade: String, qid: String, anotacao: String) -> void:
	var c: Dictionary = QuestDB.get_quest(qid).chamada
	var fato := str(c.fato)
	_novo(cidade)
	await _vai(GameData.start_position(cidade), 3.0)
	var gente := _moradores(cidade)
	_check("%s: há moradores para falar" % cidade, gente.size() >= 6, gente.size())

	# 10 sementes: dois moradores quaisquer
	var em := {1: 0, 2: 0}
	var sem_mapa: Array = []
	for s in SEMENTES:
		_novo(cidade)
		var sorte := RandomNumberGenerator.new()
		sorte.seed = s + 1
		var a: VillagerNpc = gente[sorte.randi() % gente.size()]
		var b: VillagerNpc = a
		while b == a:
			b = gente[sorte.randi() % gente.size()]
		var antes: int = mgr.quests.manchas_de_chamada().size()
		var vez := 1 if _conversa(a, fato) else (2 if _conversa(b, fato) else 0)
		if vez:
			em[vez] += 1
		if antes != 0 or mgr.quests.manchas_de_chamada().is_empty() or not GameData.discoveries.curiosidade.has(anotacao):
			sem_mapa.append([s, antes, mgr.quests.manchas_de_chamada().size(), GameData.discoveries.curiosidade.keys()])
	print("SEMENTES %s: 1ª conversa %d, 2ª %d, de %d" % [cidade, em[1], em[2], SEMENTES])
	_check("%s: a chamada sai até a 2ª conversa nas %d sementes" % [cidade, SEMENTES], em[1] + em[2] == SEMENTES, em)
	_check("%s: diário anota a dúvida e o mapa ganha a mancha" % cidade, sem_mapa.is_empty(), sem_mapa)

	# seja quem for o morador na 2ª conversa (e a mesma pessoa duas vezes)
	var calados: Array = []
	for n in gente:
		_novo(cidade)
		var outro: VillagerNpc = gente[1] if n == gente[0] else gente[0]
		for primeiro in [outro, n]:
			_novo(cidade)
			if not (_conversa(primeiro, fato) or _conversa(n, fato)):
				calados.append([primeiro.def.id, n.def.id])
	_check("%s: qualquer um dos %d moradores, na 2ª conversa" % [cidade, gente.size()], calados.is_empty(), calados)

	# todas as falas existem, com quem as diz
	var mudas: Array = []
	for f in c.falas:
		_novo(cidade)
		var quem: Array = gente.filter(func(n): return DialogueRules.check(f.get("quem", {}), mgr.context(n)) \
			and c.falas.filter(func(g): return DialogueRules.check(g.get("quem", {}), mgr.context(n)))[0] == f)
		if quem.is_empty():
			mudas.append(["sem ninguém", f.get("quem", {})])
			continue
		GameData.world_flags["chamada"] = {qid: {"vida": GameData.life, "n": 1}}
		var m: Dictionary = mgr.flow._m_chamada(quem[0], mgr.context(quem[0]))
		var texto := mgr.fill(quem[0], str(m.get("text", "")))       # "abre" passa a fala por aqui
		if texto == "" or "{" in texto or not Discovery.sabe_nesta_vida(fato):
			mudas.append([quem[0].def.id, texto])
		elif f.has("puxa") and texto != mgr.fill(quem[0], str(f.puxa)):
			mudas.append([quem[0].def.id, texto, f.puxa])
	_check("%s: cada fala da lista sai da boca certa e ensina o fato" % cidade, mudas.is_empty(), mudas)

	# depois de ouvida ninguém é obrigado a repetir: quem não está na lista se cala
	_novo(cidade)
	mgr.learn(fato)
	var repetem: Array = gente.filter(func(n): return not mgr.flow._m_chamada(n, mgr.context(n)).is_empty())
	_check("%s: depois de ouvida, não há mais chamada garantida" % cidade, repetem.is_empty(), repetem.map(func(n): return n.def.id))
	var acaso: int = gente.filter(func(n): return not mgr.flow._m_chamada(n, mgr.context(n), true).is_empty()).size()
	_check("%s: e as outras viram acaso (só parte da gente)" % cidade, acaso < gente.size() / 2, [acaso, gente.size()])

	# visitante: não é forçado
	_novo("brasa" if cidade == "ravendell" else "ravendell")
	var forcados: Array = gente.filter(func(n): return not mgr.flow._m_chamada(n, mgr.context(n)).is_empty())
	var comuns: Array = gente.filter(func(n): return not c.falas.any(func(f): return f.has("quem") and DialogueRules.check(f.quem, mgr.context(n))) \
		and not mgr.flow._m_chamada(n, mgr.context(n), true).is_empty())
	_check("%s: visitante não é forçado, e morador comum não lhe diz a chamada" % cidade, forcados.is_empty() and comuns.is_empty(), [forcados.size(), comuns.size()])

	if cidade == "ravendell":
		_xicara(gente, qid)
		_novo(cidade)
		PlayerLog.add("viu", {"ref": "cova_aberta"})
		_check("cova: já achou o lugar, não se diz mais", not qid in mgr.quests.chamadas() and not _conversa(gente[0], fato), GameData.player_tags.keys())

	# andar até a mancha começa a missão
	_novo(cidade)
	mgr.learn(fato)
	var manchas: Array = mgr.quests.manchas_de_chamada()
	var lugar: Vector2 = mgr.quests.place_pos(qid, c.onde[0])
	_check("%s: a mancha cobre o lugar" % cidade, manchas.size() == 1 and manchas[0].world.distance_to(lugar) <= manchas[0].r, [manchas, lugar])
	await _vai(lugar, 2.0)
	_check("%s: chegar ao lugar começa a missão e a mancha da chamada some" % cidade,
		mgr.quests.status(qid) != "none" and mgr.quests.manchas_de_chamada().is_empty(), mgr.quests.status(qid))

# Sem nenhuma das três pedras, ninguém conta a xícara do morto
func _xicara(gente: Array, qid: String) -> void:
	var erradas: Array = []
	for no in ["", "cova", "nome"]:
		_novo("ravendell")
		if no != "":
			mgr.quests.start(qid, null, no, {"silent": true})
		for n in gente:
			var t := str(mgr.run_topic(n, "f:xicara_do_viajante:0", false).text)
			if t == "":
				erradas.append([no, n.def.id, "sem fala"])
			if "vazia" in t or "morna" in t:
				erradas.append([no, n.def.id, t])
	_check("cova aberta: nenhuma fala da xícara conta o que ainda não houve", erradas.is_empty(), erradas)
