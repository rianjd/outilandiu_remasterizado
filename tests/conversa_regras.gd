extends "res://tests/memoria_regras.gd"
# Regras da conversa: nomes, perguntas que nascem do que o jogador sabe, missão no
# topo, história que continua, promessa. E a missão da mina do começo ao fim, só
# pelas opções que o menu mostra. Chamado pelo smoke.

func regras() -> Array:
	return [nomes, nomes_contidos, tempo_de_ler, perguntas, historia, promessa, ligacao, exemplos, missao_mina]

func npc_de(id: String) -> VillagerNpc:
	return mgr.npcs.get(id) if mgr.npcs.has(id) else mgr.force_spawn(mgr.def_of(id), centro())

func ids(opts: Array) -> Array:
	return opts.map(func(t): return str(t.get("id", "")))

# 1. nome só depois de ouvido; quem cita um desconhecido diz quem é
func nomes() -> void:
	var osv := npc_de("brasa_osvaldo")
	ck.call("nomes: o jogador fala do que vê enquanto não sabe o nome",
		mgr.dita(osv, "E a Brida, sabe disso?") == "E a guarda, sabe disso?", mgr.dita(osv, "E a Brida, sabe disso?"))
	ck.call("nomes: não pergunta por quem nunca ouviu falar", mgr.person_ask_options(osv).is_empty())
	var a := mgr.fala(osv, "Isso é coisa da Brida.")
	ck.call("nomes: quem cita um desconhecido diz quem é", a == "Isso é coisa da Brida, a guarda.", a)
	PlayerLog.add("npc_said", {"npc": "brasa_osvaldo", "text": a})
	ck.call("nomes: na segunda vez o nome basta, dos dois lados",
		mgr.fala(osv, "Fala com a Brida.") == "Fala com a Brida." and mgr.dita(osv, "E a Brida?") == "E a Brida?")
	ck.call("nomes: ouvido o nome, pode perguntar por ela", "ask_about:brasa_brida" in ids(mgr.person_ask_options(osv)))

# 1b. nome dentro de outro nome ("Sal" em "Brak do Sal") não cita quem tem o menor, em vila nenhuma
func nomes_contidos() -> void:
	var pares := 0
	var erros := []
	for vid in mgr.villages:
		for d in mgr.villages[vid].npcs:
			if not mgr._cita("Fala com %s." % d.display_name, d):
				erros.append(d.display_name)
			for o in mgr.villages[vid].npcs:
				if o.display_name != d.display_name and o.display_name.contains(d.display_name):
					pares += 1
					if mgr._cita("Fala com %s." % o.display_name, d):
						erros.append("%s em %s" % [d.display_name, o.display_name])
	ck.call("nomes: o nome menor não é citado dentro do maior", pares > 0 and erros.is_empty(), "%d pares, erros %s" % [pares, erros.slice(0, 5)])

# 1c. a fala do jogador fica o tempo de ler: nem a resposta do NPC nem o fim da conversa a apagam
func tempo_de_ler() -> void:
	var dlg := mgr.dialogue
	var osv := npc_de("brasa_osvaldo")
	var onde := osv.global_position
	osv.global_position = mgr.player.global_position + Vector2(40, 0)
	dlg.npc = osv
	var dito := "Eu vi uma luz estranha perto da mina velha ontem à noite."
	dlg._player_says(dito)
	var meu := dlg._player_bubble
	dlg._npc_says("Luz? Naquele buraco ninguém entra faz anos.")
	dlg.npc.bubble._place()
	ck.call("balão: a resposta não apaga nem cobre a fala do jogador", meu.showing() and dlg.npc.bubble.showing()
		and not meu.screen_rect().intersects(dlg.npc.bubble.screen_rect()), [meu.screen_rect(), dlg.npc.bubble.screen_rect()])
	var dele := dlg.npc.bubble
	dlg.close()
	ck.call("balão: a conversa acaba e a fala do jogador fica o tempo de ler",
		meu.showing() and is_equal_approx(meu._left, SpeechBubble.read_time(dito)), meu._left)
	meu.hide_now()
	dele.hide_now()
	osv.global_position = onde

# 2. sem o fato não há pergunta; com ele há, e o que já foi respondido não volta como novo
func perguntas() -> void:
	var fl := mgr.flow
	var soltas := []
	var voltou := []
	var sem_porta := []
	for a in fl.assuntos:
		if a.camadas.is_empty() or a.base.has("quest_node"):
			continue
		var id: String = a.camadas[0].id
		var achou := false
		var pede: Dictionary = a.get("requer", {}).get("world_flag", {})      # o que tem de estar valendo na vila
		GameData.world_flags.merge(pede, true)
		for d in mgr.living(str(a.get("vila", "brasa"))):
			var n := npc_de(d.id)
			n.state.trust = 20
			n.state.relation_to_player = 40      # do que é da terra só se fala com quem é aceito (Relacoes)
			GameData.knows.clear()
			GameData.discoveries.curiosidade.clear()
			if id in ids(fl._perguntas(n, mgr.context(n))):
				soltas.append([a.id, d.id])
			# o que dá origem: o fato, ou a dúvida anotada
			if a.base.has("intriga"):
				for i in a.base.intriga:
					GameData.discoveries.curiosidade[i] = {"day": 1, "from": "outro", "vida": GameData.life}
			else:
				for f in a.base.get("knows", [a.id]):
					GameData.knows[f] = {"day": 1, "from": "outro"}
			if not id in ids(fl._perguntas(n, mgr.context(n))):
				continue
			achou = true
			mgr.run_topic(n, id)
			if id in ids(fl._perguntas(n, mgr.context(n))):
				voltou.append([a.id, d.id])
			break
		for f in pede:
			GameData.world_flags.erase(f)
		if not achou:
			sem_porta.append(a.id)
	ck.call("perguntas: nenhuma sem o fato que lhe dá origem", soltas.is_empty(), soltas)
	ck.call("perguntas: descobrir o fato abre a pergunta com alguém", sem_porta.is_empty(), sem_porta)
	ck.call("perguntas: respondida, não volta como nova", voltou.is_empty(), voltou)

# 3. a história dele continua no outro dia, conforme o que o jogador disse
func historia() -> void:
	var n: VillagerNpc = gente(12).filter(func(o): return mgr.flow.missoes(o, mgr.context(o)).is_empty())[0]
	dia(10)
	var x := mgr.flow.capitulo(n, mgr.context(n))
	var a := mgr.flow.abre(n)
	ck.call("história: o primeiro encontro já traz assunto e respostas possíveis", a.text != "" and a.next.size() >= 2, a)
	mgr.run_topic(n, str(mgr.options_for(n, a.next)[-1].id))
	mgr.on_talked(n)
	ck.call("história: um capítulo por dia", mgr.flow.capitulo(n, mgr.context(n)).is_empty())
	n.state.flags.erase("request")
	dia(11)
	var y := mgr.flow.capitulo(n, mgr.context(n))
	ck.call("história: amanhã ele segue de onde parou", not y.is_empty() and y.h.id == x.h.id and int(y.n) == int(x.n) + 1, [x.get("n"), y.get("n")])
	n.state.relation_to_player = -80
	ck.call("história: com quem o detesta não há papo", mgr.flow._convite(n, mgr.context(n)).is_empty()
		or ids(mgr.flow.menu(n, {})).all(func(i): return not i.begins_with("c:")))

# 4. promessa: ele cobra; cumprida ou esquecida, ele se lembra
func promessa() -> void:
	var l: Array = mgr.living("brasa").filter(func(d): return d.role == "farmer" and d.id != "brasa_tome")
	var n: VillagerNpc = mgr.force_spawn(l[0], centro())
	dia(10)
	mgr.apply_effects(n, {"promete": "cerca"})
	mgr.on_talked(n)
	dia(11)
	var a := mgr.flow.abre(n)
	ck.call("promessa: no outro dia ele cobra", a.text.contains(str(mgr.flow.historias.cerca.pedido.cobra)) and "ainda_nao" in a.next, a)
	var r: Dictionary = WorldMemory.rules().promessa
	dia(11 + int(r.prazo) + int(r.tolerancia))
	mgr.check_promises(mgr.day_number())
	a = mgr.flow.abre(n)
	ck.call("promessa: esquecida, ele desiste e guarda", a.text.contains(str(mgr.flow.historias.cerca.pedido.desiste))
		and n.state.flags.has("faltou_cerca") and not n.state.flags.has("request"), [a, n.state.flags.keys()])

# 5. toda fala tem tipo, todo tipo tem resposta, e assunto novo vem com a ponte certa
func ligacao() -> void:
	var fl := mgr.flow
	var tipos: Dictionary = fl.respostas.dados.tipos
	var orfas := []
	for t in mgr.topics().topics.values():
		for r in t.get("replies", []):
			if r.has("tipo") and not tipos.has(r.tipo) and not r.tipo in ["fecha", "servico"] and r.get("next", []).is_empty():
				orfas.append([t.id, r.tipo])
	for h in fl.historias.values():
		orfas += h.capitulos.filter(func(c): return not tipos.has(c.tipo)).map(func(c): return [h.id, c.tipo])
	orfas += fl.assuntos.filter(func(a): return not tipos.has(a.tipo) or a.sobre.is_empty()).map(func(a): return a.id)
	for b in ["lembranca", "deed_remark", "rep_remark", "heard_of_player", "player_low_health", "react_player_combat", "world_reaction"]:
		orfas += mgr._bank()._entries_by_intent[b].filter(func(e): return not tipos.has(e.get("tipo", ""))).map(func(e): return e.id)
	ck.call("ligação: toda fala diz o que é, e todo tipo tem resposta", orfas.is_empty(), orfas.slice(0, 5))
	PlayerLog.add("npc_said", {"npc": "brasa_brida", "text": "Fala com o Osvaldo."})
	var fala := {"tipo": "conta", "sobre": ["brasa_osvaldo", "comercio"]}
	ck.call("ligação: a ponte diz a verdade sobre a ligação", fl.respostas.ponte(fala, ["brasa_osvaldo"], 0).text.contains("Falando no Osvaldo")
		and fl.respostas.ponte(fala, ["comercio"], 0).tipo == "ligado" and fl.respostas.ponte(fala, ["pesca"], 0).tipo == "solto")
	var n: VillagerNpc = gente(1)[0]
	var ctx := mgr.context(n)
	var usou: Dictionary = {str(fl.respostas.de(fala, n, ctx, {})[0].id): true}
	ck.call("ligação: resposta que serve para tudo cabe uma vez por conversa", fl.respostas.de(fala, n, ctx, usou).all(func(t): return not fl.respostas._sobre[t.id].is_empty()), usou)
	var jeitos := 0
	for h in fl.historias.values():
		for c in h.capitulos:
			jeitos += c.abre.filter(func(v): return v.next.is_empty() or v.next.any(func(o): return mgr.topics().get_topic(str(o)).is_empty())).size()
	ck.call("ligação: cada jeito de contar tem opções que existem", jeitos == 0, jeitos)

# 6. os exemplos do usuário: parabéns se agradece; perguntou o nome, digo e pergunto de volta
func exemplos() -> void:
	var n: VillagerNpc = gente(12).filter(func(o): return o.def.jeito().is_empty() and mgr.flow.missoes(o, mgr.context(o)).is_empty())[0]
	n.state.flags["knows_player_name"] = true
	dia(10)
	WorldMemory.record("kill", {"enemy": "ogre"}, centro(), 10, 9.0, [n.def.id])
	dia(12)
	var a := mgr.flow.abre(n)
	var falas := func(r): return mgr.options_for(n, r.next, {"usados": {}, "assuntos": 0, "fala": r}).map(func(t): return mgr.topic_label(n, t))
	var ops: Array = falas.call(a)
	ck.call("exemplo: deram os parabéns, a primeira opção agradece", a.tipo == "parabens" and (str(ops[0]).contains("Agradeço") or str(ops[0]).contains("Que bom ouvir")), [a.text, ops])
	n.state.flags.erase("knows_player_name")
	var r := {"text": "É isso.", "next": [], "tipo": "fecha", "sobre": []}
	var conversa := {"usados": {}, "assuntos": 1, "fala": {"tipo": "conta", "sobre": ["forja"], "next": []}}
	mgr.flow.segue(n, conversa, r)
	ck.call("exemplo: a pergunta de volta não carrega o assunto velho", r.sobre.is_empty(), r)
	ops = mgr.options_for(n, [], conversa)
	ck.call("exemplo: perguntou meu nome, digo e pergunto o dele", r.tipo == "pergunta_nome" and mgr.topic_label(n, ops[0]).contains(GameData.player_name)
		and mgr.topic_label(n, ops[0]).contains("?") and ops.size() >= 3 and ops.slice(0, 3).all(func(t): return not t.has("assunto")), [r.text, ids(ops)])
	var dele := mgr.run_topic(n, str(ops[0].id))
	ck.call("exemplo: ele responde com o nome dele e guarda o meu", dele.text.contains(n.def.display_name) and bool(n.state.flags.get("knows_player_name", false))
		and bool(n.state.flags.get("introduced", false)), dele.text)
	var c2 := {"usados": {}, "assuntos": 1}
	var r2 := {"text": "É isso.", "next": [], "tipo": "fecha", "sobre": []}
	mgr.flow.segue(n, c2, r2)
	ck.call("exemplo: não pergunta o nome outra vez", r2.tipo != "pergunta_nome", r2)

# 7. a mina: cada passo só vale se a opção estava na tela
var _na_tela: Array = []
var _faltou: Array = []

func chega(id: String) -> VillagerNpc:
	var n := npc_de(id)
	var a := mgr.flow.abre(n)
	PlayerLog.add("npc_said", {"npc": id, "text": a.text})
	_na_tela = ids(mgr.options_for(n, a.next) if not a.next.is_empty() else mgr.options_for(n))
	return n

func diz(n: VillagerNpc, id: String) -> Dictionary:
	if not id in _na_tela:
		_faltou.append([n.def.id, id, _na_tela])
	var r := mgr.run_topic(n, id)
	PlayerLog.add("npc_said", {"npc": n.def.id, "text": r.text})
	_na_tela = ids(mgr.options_for(n, r.next)) if not r.next.is_empty() else ids(mgr.options_for(n))
	return r

func missao_mina() -> void:
	var qs: QuestSystem = mgr.world.quests
	var q := "sombras_mina"
	var no := func(): return QuestRules.node(q)
	var passos := []
	dia(10)
	var b := npc_de("brasa_brida")
	ck.call("mina: antes de achar a mina o jogador não fala dela", not mgr.options_for(b).any(func(o): return mgr.topic_label(b, o).contains("mina")))
	# ouviu o boato da luz antes de falar com quem viu: os dois ainda têm o que dizer
	var sabia: Dictionary = GameData.knows.duplicate(true)
	GameData.knows["luz_mina_velha"] = {"day": 10, "from": "brasa_vultari_innkeeper_00010_nessa", "vida": GameData.life}
	var lavrador := npc_de("brasa_tome")
	chega("brasa_tome")
	ck.call("mina: quem já ouviu da luz pode perguntar ao Tomé", "q_mina_ouvi" in _na_tela, _na_tela)
	var conta := diz(lavrador, "q_mina_ouvi")
	ck.call("mina: Tomé confirma, aponta a Brida e não repete", str(conta.text).contains("Brida") and not "q_mina_ouvi" in ids(mgr.options_for(lavrador)), conta)
	chega("brasa_brida")
	ck.call("mina: a Brida não repete a luz que ele já ouviu (q_mina_chamada só ensina)", not "q_mina_chamada" in _na_tela, _na_tela)
	GameData.knows = sabia
	qs.start(q, null, "mina_encontrada")
	chega("brasa_brida")
	ck.call("mina: missão é a primeira opção", _na_tela[0] == "q_mina_encontrada", _na_tela)
	diz(b, "q_mina_encontrada")
	diz(b, "q_mina_brida_por_osvaldo")
	passos.append(no.call())
	var osv := chega("brasa_osvaldo")
	ck.call("mina: sem ter ouvido Tomé, não dá para citar as marcas da carroça", "q_mina_osvaldo" in _na_tela, _na_tela)
	mgr.run_topic(osv, "q_mina_osvaldo", false)
	ck.call("mina: opção que depende do que não sei fica fora",
		not "q_mina_osvaldo_marcas" in ids(mgr.options_for(osv, ["q_mina_osvaldo_marcas", "q_mina_osvaldo_luz"])))
	var t := chega("brasa_tome")
	diz(t, "q_mina_tome")
	diz(t, "q_mina_tome_alguem")
	diz(t, "q_mina_tome_passagem")
	ck.call("mina: assunto de missão aparece mesmo com a paciência no fim",
		ids(mgr.flow.menu(osv, {"usados": {}, "assuntos": 99})) .has("q_mina_osvaldo"), ids(mgr.flow.menu(osv, {"usados": {}, "assuntos": 99})))
	chega("brasa_osvaldo")
	diz(osv, "q_mina_osvaldo")
	diz(osv, "q_mina_osvaldo_marcas")
	diz(osv, "q_mina_osvaldo_cargas")
	chega("brasa_brida")
	diz(b, "q_mina_brida_osvaldo")
	diz(b, "q_mina_brida_noite")
	ck.call("mina: o que Osvaldo respondeu não volta como pergunta nova", not "q_mina_osvaldo" in ids(mgr.options_for(osv)))
	var pl: Node2D = mgr.world.player
	var volta := pl.global_position
	pl.global_position = qs.place_pos(q, {"place": "mina"})
	qs.evaluate(q)
	pl.global_position = volta
	passos.append(no.call())
	PlayerLog.add("read_note", {"ref": "bilhete_mina", "quest": q, "text": "..."})
	PlayerLog.add("read_note", {"ref": "agenda_osvaldo", "quest": q, "text": "..."})
	qs.apply({"id": q, "add": {"suspeita": 2}})
	qs.evaluate(q)
	passos.append(no.call())
	PlayerLog.add("read_note", {"ref": "livro_caixa", "quest": q, "text": "..."})
	qs.apply({"id": q, "add": {"prova": 1}})
	passos.append(no.call())
	PlayerLog.add("read_note", {"ref": "corredor", "quest": q, "text": "..."})
	passos.append(no.call())
	chega("brasa_brida")
	diz(b, "q_mina_relato")
	diz(b, "q_mina_relato_rio")
	diz(b, "q_mina_relato_fazer")
	diz(b, "q_mina_selar")
	passos.append(no.call())
	PlayerLog.add("interact", {"id": "selar_portao", "quest": q, "tags": []})
	passos.append(no.call())
	ck.call("mina: a história anda inteira pelas conversas e pelo que se acha", passos == ["ouvir_brida", "investigar_mina",
		"combate_mina", "passagem_mina", "decidir_mina", "selar_mina", "mina_selada"], passos)
	dia(11)
	chega("brasa_brida")
	diz(b, "q_mina_depois")
	chega("brasa_tome")
	diz(t, "q_mina_depois_tome")
	ck.call("mina: toda fala usada estava no menu na hora", _faltou.is_empty(), _faltou)
