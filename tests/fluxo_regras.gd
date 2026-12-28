extends "res://tests/memoria_regras.gd"
# Descoberta progressiva do Fluxo: da ignorância à rede, só com o que o jogador
# faz e pergunta; quem ouve responde pelo que é; e o que sobra depois da morte.
# Chamado pelo smoke.

func regras() -> Array:
	return [antes, so_a_voz, toque, qualquer_um, npc_puxa, trilha, diario, outra_vida]

var _gente: Array = []      # NPCs criados pelo teste: soltos no próximo do_zero (senão a memória só cresce)

func solta() -> void:
	for n in _gente:
		if is_instance_valid(n):
			n.free()
	_gente.clear()

func do_zero(tocou := false) -> void:
	solta()
	GameData.discoveries = Discovery.VAZIO.duplicate(true)
	GameData.life = 1
	dia(5)
	if tocou:
		PlayerLog.add("interact", {"id": "monolito_fluxo", "tags": ["monolito", "fluxo"]})

func todos() -> Array:
	var out := []
	for vid in mgr.villages:
		out += mgr.living(vid)
	return out

# Alguém com esta visão (e nesta vila, se importa)
func quem(visao: String, vila := "") -> VillagerNpc:
	var d: NpcDef = todos().filter(func(x): return mgr.flow.fluxo.visao(x) == visao and vila in ["", x.village] and not mgr.npcs.has(x.id))[0]
	var n := mgr.force_spawn(d, centro(d.village))
	_gente.append(n)
	return n

func puxa(n: VillagerNpc) -> String:
	var t: Array = mgr.flow.fluxo.pergunta(n, mgr.context(n))
	return "" if t.is_empty() else str(t[0].id)

# Pergunta de verdade: só o que o menu oferece
func pergunta(n: VillagerNpc, id: String) -> Dictionary:
	var ids: Array = mgr.flow.menu(n).map(func(t): return str(t.id))
	return mgr.run_topic(n, id) if id in ids else {"text": "", "next": [], "falta": ids}

func antes() -> void:
	do_zero()
	var gente_toda := todos()
	mgr.learn("pedrafria_pedra_que_canta")
	ck.call("fluxo: ouvir falar de uma pedra não é descoberta sem ter visto nenhuma", Discovery.progresso().is_empty() and GameData.discoveries.descoberta.is_empty())
	var perguntas := []
	var respostas := []
	var falou := 0
	for i in range(0, gente_toda.size(), 6):
		var d: NpcDef = gente_toda[i]
		solta()
		var n := mgr.force_spawn(d, centro(d.village))
		_gente.append(n)
		if puxa(n) != "":
			perguntas.append(d.id)
		GameData.world_flags.erase("lendas")
		var l: Dictionary = mgr.flow.fluxo.lenda(n, mgr.context(n))
		if not l.is_empty():
			falou += 1
			respostas += mgr.options_for(n, l.next, {"usados": {}, "assuntos": 1, "fala": l}).filter(func(t): return str(t.id).begins_with("lenda:") and JSON.stringify([t.label, t.replies]).contains("Éter"))
	ck.call("fluxo: antes de tocar na pedra ninguém pode ser perguntado", perguntas.is_empty(), perguntas)
	ck.call("fluxo: antes, o NPC pode citar uma luz, mas ninguém pergunta nem responde sobre o Fluxo", falou > 10 and respostas.is_empty(), [falou, respostas.size()])

# Morreu e ouviu a voz antes de ver a pedra: ninguém ganha pergunta sem texto
func so_a_voz() -> void:
	do_zero()
	GameData.life = 2
	PlayerLog.add("voz", {"ref": "voz_escuro"})
	ck.call("voz: abre o Éter no diário", Discovery.progresso() == ["fluxo_descoberto"], Discovery.progresso())
	var ruins := []
	for v in ["magia", "sente", "pedra", "nada"]:
		var n := quem(v)
		for t in mgr.flow.fluxo.pergunta(n, mgr.context(n)):
			ruins.append([n.def.id, t.id, mgr.flow.rotulo(n, t)])
		ruins += mgr.flow.menu(n).filter(func(t): return mgr.flow.rotulo(n, t) == "").map(func(t): return [n.def.id, t.id])
	ck.call("voz: sem ter visto a pedra, ninguém é perguntado sobre ela", ruins.is_empty(), ruins)
	GameData.life = 1

func toque() -> void:
	do_zero()
	mgr.learn("pedrafria_pedra_que_canta")
	PlayerLog.add("interact", {"id": "monolito_fluxo", "tags": ["monolito", "fluxo"]})
	var r := GameData.discoveries
	ck.call("fluxo: tocar na pedra é a descoberta, e só isso", r.descoberta.has("pedra_mina") and r.conhecimento.is_empty() and r.conexao.is_empty()
		and Discovery.progresso() == ["fluxo_descoberto"], Discovery.progresso())
	ck.call("fluxo: o que ele já tinha ouvido passa a ser pista", r.descoberta.has("pedra_canta"))
	var antes_dia: Dictionary = r.descoberta.pedra_mina.duplicate()
	PlayerLog.add("interact", {"id": "monolito_fluxo"})
	ck.call("fluxo: tocar de novo não descobre de novo", GameData.discoveries.descoberta.pedra_mina == antes_dia and PlayerLog.count("descoberta") == 2.0, PlayerLog.count("descoberta"))

# (b) o jogador puxa com qualquer um; a resposta é de quem ouve
func qualquer_um() -> void:
	do_zero(true)
	var calados := []
	var voltou := []
	var falas := {}
	var visoes := {}
	var gente_toda := todos()
	for i in range(0, gente_toda.size(), 4):
		var d: NpcDef = gente_toda[i]
		solta()
		var n := mgr.force_spawn(d, centro(d.village))
		_gente.append(n)
		GameData.discoveries = Discovery.VAZIO.duplicate(true)
		GameData.world_log = []
		Discovery.anota("descoberta", "pedra_mina")
		if puxa(n) != "f:fluxo:0":
			calados.append(d.id)
			continue
		var x := mgr.run_topic(n, "f:fluxo:0")
		falas[x.text] = true
		visoes[mgr.flow.fluxo.visao(d)] = int(visoes.get(mgr.flow.fluxo.visao(d), 0)) + 1
		if puxa(n) == "f:fluxo:0" or x.text == "":
			voltou.append(d.id)
	var total: int = visoes.values().reduce(func(a, b): return a + b)
	ck.call("fluxo: depois, dá para puxar o assunto com qualquer um", calados.is_empty(), calados)
	ck.call("fluxo: cada um responde pelo que é", visoes.size() >= 9 and falas.size() >= 15, [visoes, falas.size()])
	ck.call("fluxo: a maioria não sabe do Fluxo", int(visoes.get("magia", 0)) + int(visoes.get("sente", 0)) < total * 0.3 and int(visoes.nada) > total * 0.2, visoes)
	ck.call("fluxo: respondida, não volta como nova", voltou.is_empty(), voltou)

# (a) o NPC toca no assunto e o jogador pergunta sobre o que acabou de ouvir
func npc_puxa() -> void:
	do_zero(true)
	var mudas := []
	for l in mgr.flow.fluxo.dados.lendas:
		var n: VillagerNpc = null
		for d in todos():
			if str(l.id) in ["perguntou", "estranho"]:
				break
			n = mgr.force_spawn(d, centro(d.village))
			if DialogueRules.check(l.quem, mgr.context(n)):
				break
			mgr.npcs.erase(d.id)
			n.free()
			n = null
		if n == null:
			continue
		GameData.world_flags["lendas"] = {}
		for o in mgr.flow.fluxo.dados.lendas:
			if o.id != l.id:
				GameData.world_flags.lendas["depois:" + str(o.id)] = 1
		var m: Dictionary = mgr.flow.fluxo.lenda(n, mgr.context(n))
		var ops: Array = mgr.options_for(n, m.get("next", []), {"usados": {}, "assuntos": 1, "fala": m})
		if m.is_empty() or not str(ops[0].id).begins_with("lenda:%s:" % l.id) or ops.size() < 3 or ops.any(func(t): return t.id == "f:fluxo:0"):
			mudas.append([l.id, n.def.id, ops.map(func(t): return t.id)])
			continue
		mgr.run_topic(n, str(ops[0].id))
		if puxa(n) == "f:fluxo:0":
			mudas.append([l.id, "pergunta geral depois de já ter falado disso"])
	ck.call("fluxo: do que o NPC solta nasce a pergunta do jogador", mudas.is_empty(), mudas)
	var a := quem("nada", "raiz")
	GameData.world_flags["lendas"] = {}
	GameData.world_log = []
	mgr.run_topic(a, "f:fluxo:0")
	var vizinho: NpcDef = todos().filter(func(d): return d.id != a.def.id and d.building == a.def.building)[0]
	dia(7)
	var m2: Dictionary = mgr.flow.fluxo.lenda(mgr.force_spawn(vizinho, centro("raiz")), mgr.context(mgr.npcs[vizinho.id]))
	ck.call("fluxo: quem mora com ele fica sabendo que o jogador perguntou", str(m2.get("text", "")).contains("perguntando"), m2.get("text", ""))
	var outro := quem("nada", "raiz")
	ck.call("fluxo: no mesmo dia ninguém mais toca no assunto", mgr.flow.fluxo.lenda(outro, mgr.context(outro)).is_empty())

# Da ignorância à rede, só com o que se faz e se pergunta
func trilha() -> void:
	do_zero(true)
	var mago := quem("magia")
	var r := pergunta(mago, "f:fluxo:0")
	ck.call("trilha: o mago explica o que corre por baixo", Discovery.tem("conhecimento", "fluxo_corre"), r)
	ck.call("trilha: uma resposta só não é investigação", Discovery.progresso() == ["fluxo_descoberto"])
	r = pergunta(quem("pedra"), "f:fluxo:0")
	ck.call("trilha: quem entende de pedra diz outra coisa, e vira investigação", Discovery.tem("conhecimento", "pedra_posta")
		and Discovery.progresso() == ["fluxo_descoberto", "fluxo_investigacao"], r)
	r = pergunta(quem("estrada", "brasa"), "f:fluxo:0")
	ck.call("trilha: quem ouve viajante aponta outro lugar", Discovery.tem("descoberta", "pedra_canta") and GameData.discoveries.conexao.is_empty(), r)
	var nada := quem("nada", "brisa")
	pergunta(nada, "f:liga_mina_canto:0")
	ck.call("trilha: dizer a quem não sabe não liga nada", GameData.discoveries.conexao.is_empty())
	var la := quem("nada", "pedrafria")
	r = pergunta(la, "f:liga_mina_canto:0")
	ck.call("trilha: em Pedrafria, quem convive com a pedra confirma", Discovery.tem("conexao", "mina_canto")
		and "estruturas_conectadas" in Discovery.progresso() and not "rede_fluxo_descoberta" in Discovery.progresso(), [r.text, Discovery.progresso()])
	ck.call("trilha: ligado, ninguém mais ouve essa pergunta", puxa(quem("magia")) != "f:liga_mina_canto:0")
	mgr.learn("mare_ruina_costa")
	r = pergunta(quem("agua", "mare"), "f:liga_canto_costao:0")
	ck.call("trilha: três lugares ligados mostram a rede", Discovery.progresso().size() == 4, [r.text, Discovery.progresso(), Discovery.lugares()])
	ck.call("trilha: e a rede abre pergunta nova com quem já tinha respondido", puxa(mago) == "f:rede:0", puxa(mago))
	var velho := quem("antigos")
	r = pergunta(velho, "f:rede:0")
	var deuses: NpcDef = todos().filter(func(d): return mgr.flow.fluxo.visao(d) == "antigos" and d.species == "human" and not mgr.npcs.has(d.id))[0]
	var h := mgr.force_spawn(deuses, centro(deuses.village))
	Discovery.ouviu_versao("ruptura", "cavaram")
	r = mgr.run_topic(h, "f:ruptura:0")
	ck.call("trilha: cada povo conta a Ruptura de um jeito, e dá para comparar", Discovery.versoes("ruptura") == ["cavaram", "deuses"]
		and mgr.topics().follow(mgr.context(h), r.next).size() == 1, [Discovery.versoes("ruptura"), r.text])
	var d := GameData.to_dict()
	var guardado: Dictionary = JSON.parse_string(JSON.stringify(d.discoveries))
	ck.call("trilha: vai para o save", guardado.conexao.size() == 2 and guardado.descoberta.size() == 3 and int(d.life) == 1)

# O diário guarda as três coisas separadas, nas palavras do jogador
func diario() -> void:
	do_zero()
	var jr: QuestJournal = mgr.world.get_children().filter(func(c): return c is QuestJournal)[0]
	jr.open()
	var some: bool = not jr._tabs[2].visible
	PlayerLog.add("interact", {"id": "monolito_fluxo"})
	Discovery.anota("conhecimento", "fluxo_corre")
	jr._mode = "achados"
	jr._refresh_journal(true)
	var texto := func(p: Control) -> String: return " ".join(p.get_children().filter(func(c): return c is Label).map(func(c): return c.text))
	ck.call("fluxo: o diário só tem achados depois do primeiro", some and jr._tabs[2].visible)
	ck.call("fluxo: o que viu numa página, o que entendeu na outra", texto.call(jr._list).contains("acende azul") and texto.call(jr._detail).contains("por baixo da terra")
		and not texto.call(jr._detail).contains("O que combina"), texto.call(jr._detail))
	jr._mode = "quests"
	jr.close()

# Morreu no meio: ele lembra, o mundo não o reconhece
func outra_vida() -> void:
	do_zero(true)
	var la := quem("nada", "pedrafria")
	mgr.learn("pedrafria_pedra_que_canta", la)
	pergunta(quem("magia"), "f:fluxo:0")
	mgr.run_topic(la, "f:liga_mina_canto:0")
	la.state.trust = 40
	la.state.relation_to_player = 35
	la.state.flags["introduced"] = true
	GameData.village_rep = {"pedrafria": 30}
	WorldMemory.record("saved_npc", {"npc": la.def.id}, centro("pedrafria"), 5, 9.0, [la.def.id])
	var sabia := JSON.stringify([GameData.discoveries, Discovery.progresso()])
	dia(6)
	Rebirth.renasce(mgr)
	ck.call("renascer: o mundo guarda como era quem morreu", GameData.world_flags.get("vidas", []).size() == 1
		and GameData.world_flags.vidas[0].look == GameData.player_look, GameData.world_flags.get("vidas"))
	ck.call("outra vida: os três registros ficam", JSON.stringify([GameData.discoveries, Discovery.progresso()]) == sabia)
	ck.call("outra vida: relação, reputação e reconhecimento não", la.state.trust == 0 and la.state.relation_label() == "stranger" and la.state.asked.is_empty()
		and not la.state.flags.has("introduced") and GameData.village_rep.is_empty() and mgr._deeds(la).is_empty())
	var brasa := quem("nada", "brasa")
	ck.call("outra vida: dá para perguntar do que lembra", puxa(brasa) == "f:fluxo:0")
	brasa.state.trust = 10
	var r := mgr.run_topic(brasa, "f:fluxo:0")
	ck.call("outra vida: na vila da pedra, ele estranha", r.tipo == "pergunta_estranha" and brasa.state.trust == 7, r)
	ck.call("outra vida: e o jogador tem o que responder", mgr.options_for(brasa, r.next, {"usados": {"f:fluxo:0": true}, "assuntos": 1, "fala": r}).size() == 3)
	ck.call("outra vida: a notícia corre", WorldMemory.known(brasa.def, mgr.abs_hour(), "estranhou").size() == 1)
	r = mgr.run_topic(brasa, "f:fluxo:0")
	ck.call("outra vida: na segunda vez, responde", r.tipo != "pergunta_estranha" and r.text != "", r)
	var longe := quem("nada", "raiz")
	r = mgr.run_topic(longe, "f:fluxo:0")
	ck.call("outra vida: em outra vila, é só uma pergunta", r.tipo != "pergunta_estranha", r)
	PlayerLog.add("interact", {"id": "monolito_fluxo"})
	var outro := quem("desvia", "brasa")
	r = mgr.run_topic(outro, "f:fluxo:0")
	ck.call("outra vida: tocou na pedra de novo, já não é estranho saber dela", r.tipo != "pergunta_estranha", r)
