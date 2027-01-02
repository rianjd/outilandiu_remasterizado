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

var no_mundo := {}

func _ready() -> void:
	if not Array(OS.get_cmdline_user_args()).any(func(a): return a.begins_with("--saves-dir=")):
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(1)
		return
	QuestDB.reload_all(true)      # desligada em _ativas.json: o teste liga
	GameData.current_slot = 0
	await _mundo()
	await _cidade("ravendell", "pedra_em_branco_nova", "cova_falada")
	await _cidade("brasa", "comeco_brasa", "agua_morro")
	await _em_missao("ravendell", "pedra_em_branco_nova", ["cova", "nome", "espera_lisa"])
	await _em_missao("brasa", "sombras_mina", ["ouvir_brida", "investigar_mina"])
	no_mundo = {"velho_na_roda": true}     # o que o WorldDirector liga sozinho com o velho na roda
	await _cidade("sangue", "visita_come_primeiro", "visita_de_pena")
	await _em_missao("sangue", "visita_come_primeiro", ["nome", "nome_dito"])
	await _agendas()
	_desligada()
	print("CHAMADA ", ok, " OK ", fail, " FAIL")
	get_tree().quit(1 if fail else 0)

# Missão desligada não deixa peça dela no mapa
func _desligada() -> void:
	GameData.quests.clear()
	GameData.world_flags.erase("pedra_nome_verdadeiro")
	for on in [true, false]:
		QuestDB.reload_all(on)
		world.get_node("Cenario").atualiza()
		_check("cova %s no mapa com a missão %s" % ["aparece" if on else "some", "ligada" if on else "desligada"], (world.get_node("Cenario").no("trouxa_morto") != null) == on)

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
	GameData.world_flags.merge(no_mundo)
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
	_novo("brasa" if cidade != "brasa" else "ravendell")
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

# ─── Em missão a conversa fica na missão ─────────────────────────────────────

# Três trocas como as do jogo, com gente já conhecida (que teria de tudo para contar).
# Volta {"abre": tipo da 1ª fala, "ops": tudo o que apareceu, "fora": o que não é da missão}
func _prosa(n: VillagerNpc, qid: String) -> Dictionary:
	n.state.talk_days = 6
	n.state.relation_to_player = 8
	var r: Dictionary = mgr.flow.abre(n)
	mgr.on_talked(n)
	var conversa := {"fala": r, "usados": {}, "assuntos": 1}
	var out := {"abre": str(r.tipo), "ops": [], "fora": []}
	for volta in 3:
		var ops: Array = mgr.options_for(n, r.next, conversa)
		for t in ops:
			out.ops.append(str(t.id))
			if not _da_vez(n, t, qid, r, conversa.fala):
				out.fora.append(str(t.id))
		var novas := ops.filter(func(t): return not bool(t.get("service", false)) and not conversa.usados.has(str(t.id)))
		if novas.is_empty():
			break
		conversa.usados[str(novas[0].id)] = true
		r = mgr.run_topic(n, str(novas[0].id))
		mgr.flow.segue(n, conversa, r)
		if conversa.has("devolveu"):
			out.fora.append("devolveu: " + str(r.text))
		if bool(r.get("end", false)):
			break
	return out

# O que a regra deixa: missão, o que se deve, o nome, o serviço, a lei da vila, o que a fala
# pede em resposta, quem a missão procura e a dúvida que é dela
func _da_vez(n: VillagerNpc, t: Dictionary, qid: String, r: Dictionary, fala: Dictionary) -> bool:
	var id := str(t.id)
	if t.has("quest_id") or bool(t.get("service", false)) or id in ["my_name", "entregar", "comprar_mapa", "rival_apology"] \
			or id.begins_with("leader_") or id.begins_with("recado") \
			or mgr.topics().follow(mgr.context(n), r.next).any(func(x): return x.id == id) \
			or (id.begins_with("t:") and str(fala.tipo).begins_with("pergunta")):
		return true
	if id.begins_with("ask_about:"):
		return mgr.ator_de(mgr.def_of(id.get_slice(":", 1)), qid)
	return mgr.flow.assuntos.any(func(a): return id.begins_with("f:%s:" % a.id) \
		and mgr.flow._da_missao(a, [qid]))

func _em_missao(cidade: String, qid: String, nos: Array) -> void:
	_novo(cidade)
	await _vai(GameData.start_position(cidade), 3.0)
	var gente := _moradores(cidade)
	var atores: Array = QuestDB.get_quest(qid).actors.values().map(func(a): return str(a.get("npc", "")))
	var deles := gente.filter(func(n): return n.def.id in atores)
	var fora := {}
	var fechou: Array = []
	for no in nos:
		for n in deles:
			_novo(cidade)
			mgr.quests.start(qid, null, no, {"silent": true})
			for vez in 3:
				var p := _prosa(n, qid)
				if not p.fora.is_empty() or not p.abre in ["cumprimento", "pedido"]:
					fora["%s/%s/%d" % [no, n.def.id, vez]] = [p.abre, p.fora]
			if mgr.flow.missoes_dele(n, mgr.context(n)).is_empty():
				fechou.append(n.def.id)
	_check("%s: os %d atores são tidos por em missão" % [qid, deles.size()], deles.size() >= 3 and fechou.is_empty(), [deles.size(), fechou])
	_check("%s: ator em missão só oferece o que é da vez, em várias conversas" % qid, fora.is_empty(), fora)

	# morador sem papel e, acabada a missão, os próprios atores voltam a falar de tudo
	_novo(cidade)
	mgr.quests.start(qid, null, nos[0], {"silent": true})
	var comuns := gente.filter(func(n): return not n.def.id in atores and mgr.flow.missoes_dele(n, mgr.context(n)).is_empty())
	var livres: Array = comuns.filter(func(n): return not _prosa(n, qid).fora.is_empty())
	_check("%s: morador sem papel continua com assunto livre" % qid, livres.size() > comuns.size() / 2, [livres.size(), comuns.size()])
	mgr.quests._finish_plain(qid, "success")
	var soltos: Array = deles.filter(func(n): return not _prosa(n, qid).fora.is_empty())
	_check("%s: missão acabada, os atores voltam ao normal" % qid, soltos.size() > deles.size() / 2 \
		and deles.all(func(n): return mgr.flow.missoes_dele(n, mgr.context(n)).is_empty()), [soltos.size(), deles.size()])

	# antes e depois, para conferir a olho
	for no in ["", nos[0]]:
		_novo(cidade)
		if no != "":
			mgr.quests.start(qid, null, no, {"silent": true})
		var n: VillagerNpc = deles.filter(func(x): return x.def.role != "leader")[0]
		n.state.talk_days = 6
		n.state.relation_to_player = 8
		var r: Dictionary = mgr.flow.abre(n)
		print("EXEMPLO %s %s [%s] \"%s\" -> %s" % [qid, "sem missão" if no == "" else "em " + no, n.def.id, r.text,
			mgr.options_for(n, r.next, {"fala": r, "usados": {}, "assuntos": 1}).map(func(t): return mgr.topic_label(n, t))])

# ─── Agenda de missão: o ponto existe ────────────────────────────────────────

# Cada lugar aonde a agenda de uma missão ligada manda alguém é chão livre, e quem vai conversar
# com outro ("with") tem hora em comum com ele e fica perto
func _agendas() -> void:
	var presos := {}
	var longe := {}
	var n := 0
	for qid in QuestDB.todas().map(func(q): return str(q.id)):
		var ags: Array = QuestDB.get_quest(qid).get("schedules", [])
		var blocos: Array = range(ags.size()).map(func(i): return mgr.quests._make_block(qid, i, ags[i], mgr.quests.actor_id(qid, str(ags[i].actor))))
		for i in ags.size():
			var pts: Array = blocos[i].get("points", [])
			if pts.is_empty() or ags[i].has("building"):
				continue
			n += 1
			await _vai(pts[0] + Vector2(0, 200), 0.2)
			if not world.is_area_loaded(pts[0]):
				await _pausa(1.5)
			if not world.is_walkable(pts[0]):
				presos["%s:%d %s" % [qid, i, ags[i].actor]] = pts[0]
			if ags[i].has("convo") and ags[i].has("with"):
				var par: Array = range(ags.size()).filter(func(j): return str(ags[j].actor) == str(ags[i].with) and ags[j].get("nodes", []).any(func(x): return x in ags[i].get("nodes", [])) \
					and maxf(ags[j].get("from", 0), ags[i].get("from", 0)) < minf(ags[j].get("to", 24), ags[i].get("to", 24)))
				if not par.is_empty() and not par.any(func(j): return not blocos[j].get("points", []).is_empty() and blocos[j].points[0].distance_to(pts[0]) < 110.0):
					longe["%s:%d %s" % [qid, i, ags[i].actor]] = ags[i].with
	_check("agenda de missão: os %d pontos são chão livre" % n, n > 0 and presos.is_empty(), presos)
	_check("agenda de missão: quem conversa fica perto do par", longe.is_empty(), longe)
