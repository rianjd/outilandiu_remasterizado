extends "res://tests/povos_regras.gd"
# As oito mecânicas dos povos e as falas por espécie (docs/systems/RELACOES_NO_JOGO.md): caminho bom, caminho ruim, o que
# ficou gravado, quem reagiu, e o mesmo depois de salvar e carregar. Chamado pelo smoke; sozinho:
#   SO=pechinchar godot ... res://tests/Regras.tscn -- --saves-dir=<pasta>

func regras() -> Array:
	return [pechinchar, recado, agua, calendario, tumulo, batida, carga, frasco, vozes, opinioes, cenas, segredos, rodas].filter(func(f): return OS.get_environment("SO") in ["", str(f.get_method())])

# O que foi para o save volta igual (o JSON troca chave e número por texto e vírgula)
func recarrega() -> void:
	for n in mgr.npcs.values():
		mgr.commit(n.state)
	for id in mgr.states:
		mgr.commit(mgr.states[id])
	for k in CAMPOS:
		var v = GameData.get(k)
		if v is Dictionary or v is Array:
			GameData.set(k, JSON.parse_string(JSON.stringify(v)))
	mgr.states = {}
	for n in mgr.npcs.values():
		n.state = mgr.state(n.def.id)

func ultimo(tipo: String) -> Dictionary:
	var l := PlayerLog.recent(1, tipo)
	return {} if l.is_empty() else l[0].d

# 19. o desconto sai da relação, do jeito e do ofício; uma tentativa por item por dia
func pechinchar() -> void:
	sou("dude", "brasa")
	dia(10)
	var espada := ItemConfig.ID.IRON_SWORD
	var anao := um("nerath", "blacksmith")
	var cheio := Relacoes.preco(mgr, anao.def, espada, true)
	var fala: String = mgr.flow.povos.pechincha(anao, espada)
	var caro := Relacoes.preco(mgr, anao.def, espada, true)
	ck.call("pechincha: mestre anão se ofende, o preço sobe e ele conta as moedas", ultimo("pechinchou").como == "ofende" and caro > cheio
		and fala.contains("%d moedas" % caro) and anao.state.relation_to_player == -2, [cheio, caro, fala, anao.state.relation_to_player])
	mgr.player.money = 1000
	mgr.shop_buy(anao, espada)
	ck.call("pechincha: a banca cobra o preço combinado", mgr.player.money == 1000 - caro, mgr.player.money)
	recarrega()
	ck.call("pechincha: vale até o fim do dia, também depois de carregar", Relacoes.pechinchado(mgr, anao.def, espada).como == "ofende"
		and Relacoes.preco(mgr, anao.def, espada, true) == caro)
	ck.call("pechincha: outro item ainda se pode pedir", Relacoes.pechinchado(mgr, anao.def, ItemConfig.ID.AXE).is_empty())
	dia(11)
	ck.call("pechincha: no outro dia o preço volta", Relacoes.preco(mgr, anao.def, espada, true) == cheio, Relacoes.preco(mgr, anao.def, espada, true))
	var outro := um("mare", "blacksmith")
	mgr.flow.povos.pechincha(outro, espada)
	ck.call("pechincha: quem não é anão se ofende menos, ou só recusa", outro.state.relation_to_player >= -1, outro.state.relation_to_player)
	# âmbaro negocia; e a mesma pessoa cede mais quando gosta do jogador
	var amb := um("limoeiro", "merchant")
	var pocao := ItemConfig.ID.HEALTH_POTION
	mgr.flow.povos.pechincha(amb, pocao)
	ck.call("pechincha: mercador âmbaro cede", ultimo("pechinchou").como in ["aceita", "contra"]
		and Relacoes.preco(mgr, amb.def, pocao, true) < ShopConfig.buy_price(pocao, "limoeiro"), ultimo("pechinchou"))
	outro = um("mare", "merchant")
	var ordem := ["ofende", "recusa", "contra", "aceita"]
	var antes := -1
	var sobe := true
	var visto := {}
	for r in range(-25, 31):
		outro.state.relation_to_player = r
		var i := ordem.find(str(Relacoes.pechincha(mgr, outro.def).r.id))
		sobe = sobe and i >= antes
		antes = i
		visto[i] = true
	ck.call("pechincha: quanto mais ele gosta, melhor a resposta, e as quatro existem", sobe and visto.size() == 4, [visto, af(outro), outro.def.species])
	var gesto: String = mgr.flow.povos.pechincha(um("forjapreta", "blacksmith"), espada)
	ck.call("pechincha: povo de gestos responde por gesto", mgr.context(mgr.npcs[ultimo("pechinchou").npc]).fechado and gesto != "" and not gesto.contains("{"), gesto)
	# toda resposta tem fala para todo motivo
	var falta := []
	for como in ordem:
		for motivo in ["oficio", "jeito", "afeicao"]:
			var t: String = mgr.flow.povos._fala(amb, mgr.flow.povos.textos.pechincha[como], {"como": como, "motivo": motivo})
			if t == "":
				falta.append([como, motivo])
	ck.call("pechincha: há fala para cada resposta e motivo", falta.is_empty(), falta)
	mgr.player.money = 0

# 38 e 95. um recado entre dois que se conhecem: inteiro, pela metade, trocado, ou nunca
func recado() -> void:
	sou("dude", "brasa")
	dia(10)
	var rec: DialogueRecados = mgr.flow.recados
	var par := _par_de_recado("boreal")
	var a: VillagerNpc = par[0]
	var b: VillagerNpc = par[1]
	ck.call("recado: quem mal conhece o jogador não pede", rec.pede(a, mgr.context(a)).is_empty())
	a.state.talk_days = 3
	a.state.relation_to_player = 25
	var m: Dictionary = rec.pede(a, mgr.context(a))
	ck.call("recado: o morador pede para levar a quem é dele", str(m.get("text", "")) != "" and m.next.size() == 2 and not m.text.contains("{"), m)
	mgr.run_topic(a, m.next[1])
	ck.call("recado: dizer não não custa nada", DialogueRecados.abertos().is_empty() and a.state.relation_to_player == 25)
	var r := mgr.run_topic(a, m.next[0])
	ck.call("recado: aceito, ele diz as duas partes e onde a pessoa mora", r.text.contains(b.def.display_name) and DialogueRecados.abertos().has(a.def.id), r.text)
	ck.call("recado: vira anotação, não missão", ultimo("recado_pego").other == b.def.id and mgr.quests.active_ids().is_empty(), PlayerLog.describe(PlayerLog.recent(1, "recado_pego")[0]))
	recarrega()
	b.state.relation_to_player = -40
	var ops := mgr.options_for(b, [], {}).map(func(t): return t.id)
	ck.call("recado: dá para entregar até a quem não gosta do jogador, também depois de carregar", "recado:trago:" + a.def.id in ops, ops)
	b.state.relation_to_player = 0
	r = mgr.run_topic(b, "recado:trago:" + a.def.id)
	ck.call("recado: na entrega há quatro caminhos", r.next.size() == 4 and mgr.topics().follow(mgr.context(b), r.next).size() == 4, r)
	var guarda: Dictionary = GameData.world_flags.duplicate(true)
	var conf := []
	for como in ["tudo", "boa", "outra"]:
		GameData.world_flags = guarda.duplicate(true)
		for n in [a, b]:
			n.state.relation_to_player = 10
			n.state.trust = 40
			n.state.flags.clear()
			n.state.asked.clear()
		dia(10)
		var t := mgr.run_topic(b, "recado:%s:%s" % [como, a.def.id])
		var hora: int = b.state.relation_to_player
		var longe := int(a.def.village != b.def.village)
		dia(10 + int(DialogueRecados.regras().descobre[longe]) - 1)
		rec.confere(mgr.day_number())
		var cedo: bool = a.state.flags.has("recado")
		dia(mgr.day_number() + 1)
		rec.confere(mgr.day_number())
		conf.append([como, t.text, hora, cedo, b.state.trust, a.state.trust, str(rec.cobra(a, {}).get("text", "")), str(rec.cobra(b, {}).get("text", ""))])
	ck.call("recado: quem recebe reage na hora, e gosta mais da verdade", conf.all(func(c): return c[1] != "" and not c[1].contains("{")) and conf[0][2] > conf[1][2] and conf[2][2] >= 11, conf.map(func(c): return [c[1], c[2]]))
	ck.call("recado: os dois só se falam dias depois", not conf.any(func(c): return c[3]))
	ck.call("recado: inteiro, quem mandou agradece e ninguém cobra", conf[0][4] > 40 and conf[0][6] != "" and conf[0][7] == "", conf[0])
	ck.call("recado: torto, a confiança dos dois cai e os dois cobram; inventar custa mais que esconder",
		conf[2][4] < conf[1][4] and conf[1][4] < 40 and conf[1][5] < 40 and conf[1][6] != "" and conf[1][7] != "", [conf[1], conf[2]])
	var ev := fato("recado_torto")
	ck.call("recado: a casa e o trabalho deles ficam sabendo, a vila não", not ev.is_empty() and WorldMemory.knows(a.def, ev, mgr.abs_hour()) and sabem(ev, 24.0 * 8, b.def.village) < 0.8,
		sabem(ev, 24.0 * 8, b.def.village) if not ev.is_empty() else "sem fato")
	# nunca entregue
	GameData.world_flags = guarda.duplicate(true)
	dia(10 + int(DialogueRecados.regras().prazo))
	rec.confere(mgr.day_number())
	ck.call("recado: nunca entregue também aparece, sem missão falhada", rec.abertos().is_empty() and a.state.flags.recado.como == "sumiu", a.state.flags.get("recado"))
	# o vultari vale mais: entregar inteiro
	if Relacoes.canon(b.def.species) == "vultari":
		b.state.relation_to_player = 0
		b.state.flags.clear()
		GameData.world_flags = guarda.duplicate(true)
		mgr.run_topic(b, "recado:tudo:" + a.def.id)
		ck.call("recado: inteiro, o vultari guarda mais (ponto 38)", b.state.relation_to_player == int(DialogueRecados.regras().tudo.relation) + 5, b.state.relation_to_player)
	# o anão e a ribeirina (ponto 95): cada um com o seu recado
	for id in [["nerath_villager_16_dunni", "peixe_cheia"], ["mare_casa_0031_velia", "moeda_rio"]]:
		var d := mgr.def_of(id[0])
		var n := mgr.force_spawn(d, centro(d.village))
		n.state.talk_days = 3
		var x: Dictionary = rec.tem(n, mgr.context(n))
		ck.call("recado: %s manda o seu (ponto 95)" % Relacoes.canon(d.species), x.get("t", {}).get("id", "") == id[1], x.get("t", {}).get("id", ""))
	# toda gente com laço de verdade cabe em algum recado, e nenhum texto sai com buraco
	var buraco := []
	for t in rec.textos.textos:
		for k in ["diz", "tudo", "boa", "outra", "r_tudo", "r_boa", "r_outra"]:
			var s: String = mgr.flow.lacos.texto(a, b.def, t[k])
			if s.contains("{") or s.length() > 95:
				buraco.append(s)
	ck.call("recado: texto inteiro e curto", buraco.is_empty(), buraco)

# Dois desta vila com laço de verdade, que não moram juntos
func _par_de_recado(vid: String) -> Array:
	for d in mgr.living(vid).filter(func(x): return x.role != "leader"):
		for id in d.bonds:
			var o := mgr.def_of(id)
			if o and o.village == vid and d.bonds[id] is Dictionary and d.bonds[id].has("mem") and o.building != d.building and mgr.is_alive(id) \
					and Relacoes.canon(o.species) == "vultari" and d.bonds[id].kind == "amigo":
				mgr.player.global_position = centro(vid)
				return [mgr.force_spawn(d, centro(vid)), mgr.force_spawn(o, centro(vid) + Vector2(24, 0))]
	return []

# 44. encher a caneca, e quem ficou com sede na beira da rua
func agua() -> void:
	sou("dude", "brasa")
	dia(10)
	var pl = mgr.player
	var e: Estrada = Estrada.new(mgr)
	mgr.estrada = e
	var ponto: WaterSpot = mgr.world.find_children("*", "WaterSpot", true, false)[0]
	for it in [ItemConfig.ID.CANECA, ItemConfig.ID.CANECA_AGUA]:
		pl.remove_item(it, pl.item_count(it))
	# poço ou rio de cada vila serve; e o mar não
	pl.collect_item(ItemConfig.ID.CANECA, 1)
	var peca := Node2D.new()
	mgr.world.add_child(peca)
	peca.global_position = centro()
	peca.add_to_group(WaterSpot.GRUPO)
	pl.global_position = centro() + Vector2(20, 10)
	ck.call("água: perto de um poço dá para encher a caneca", ponto.can_interact(pl))
	ponto.work_done(pl)
	ck.call("água: a caneca vazia vira cheia", pl.item_count(ItemConfig.ID.CANECA) == 0 and pl.item_count(ItemConfig.ID.CANECA_AGUA) == 1 and not ponto.can_interact(pl))
	peca.free()
	var rio := 0
	var mar := 0
	for vid in mgr.villages:
		var c := centro(vid)
		for x in range(-1600, 1601, 64):
			for y in range(-1600, 1601, 64):
				if Water.depth_at(mgr, c + Vector2(x, y)) < 0.0:
					if ponto._doce(c + Vector2(x, y)):
						rio += 1
					else:
						mar += 1
	ck.call("água: rio serve, mar aberto não", rio > 0 and mar > 0, [rio, mar])
	# na rua, longe das vilas
	var rua: Dictionary = GameData.world_manifest().roads[0]
	var meio: Array = rua.pts[rua.pts.size() / 2]
	pl.global_position = Vector2(meio[0], meio[1])
	mgr.world.streamer.update_now()
	ck.call("água: na vila não aparece ninguém", (func(): 
		var la: Vector2 = pl.global_position
		pl.global_position = centro()
		var r := e.aparece()
		pl.global_position = la
		return not r).call())
	var pos := []
	var ruins := []
	for i in 30:
		GameData.world_flags.erase("estrada")
		if not e.aparece():
			ruins.append("não apareceu")
			continue
		var a := e.agora()
		var at := Vector2(a.x, a.y)
		pos.append(at)
		if mgr.is_on_screen(at, 40.0) or mgr.village_at(at) != "" or Water.depth_at(mgr, at) <= 0.0 or not mgr.def_of(a.id).village in [rua.a, rua.b] or mgr.is_quest_essential(a.id):
			ruins.append(a)
	ck.call("água: aparece na beira da rua, fora da tela, longe de vila e da água", ruins.is_empty() and pos.size() == 30, ruins.slice(0, 2))
	dia(10, 23.0)
	GameData.world_flags.erase("estrada")
	ck.call("água: de noite não há viajante", not e.aparece())
	dia(11)
	e.aparece()
	var a := e.agora()
	var n := mgr.force_spawn(mgr.def_of(a.id), Vector2(a.x, a.y))
	ck.call("água: a agenda dele é a estrada, e a vila fica sem ele", mgr.virtual_pos(n.def, 11.0) == Vector2(a.x, a.y) and n.def.id in e.na_rua(), mgr.virtual_pos(n.def, 11.0))
	pl.global_position = n.global_position + Vector2(24, 0)
	var guarda := a.duplicate(true)
	var m: Dictionary = mgr.flow._materia(n, mgr.context(n))
	ck.call("água: ele pede, e quem tem pode dar", m.tipo == "pergunta_agua" and m.next == ["povo:agua:da"], m)
	recarrega()
	e = Estrada.new(mgr)
	mgr.estrada = e
	ck.call("água: depois de carregar ele continua lá", e.com_sede(n) and mgr.virtual_pos(n.def, 11.0) == Vector2(a.x, a.y))
	var r := mgr.run_topic(n, "povo:agua:da")
	ck.call("água: dar água muda a relação e devolve a caneca vazia", r.text != "" and n.state.relation_to_player >= 5 and pl.item_count(ItemConfig.ID.CANECA) == 1
		and pl.item_count(ItemConfig.ID.CANECA_AGUA) == 0 and not e.com_sede(n), [r.text, n.state.relation_to_player])
	ck.call("água: ninguém sabe antes de ele chegar", fato("agua").is_empty() and e.agora().chega > mgr.abs_hour(), [e.agora().chega, mgr.abs_hour()])
	pl.global_position = centro()
	e._espera(e.agora())
	ck.call("água: some fora da vista, e não está em casa ainda", e.agora().foi and not mgr.npcs.has(a.id) and mgr.virtual_pos(mgr.def_of(a.id), 11.0) == null)
	dia(13)
	e._espera(e.agora())
	var ev := fato("agua")
	var vid: String = mgr.def_of(a.id).village
	ck.call("água: em casa ele conta, e o povo dele gosta", not ev.is_empty() and sabem(ev, 24.0 * 6, vid) > 0.5 and not e.agora().has("como"), sabem(ev, 24.0 * 6, vid) if ev else "sem fato")
	dia(19)
	var viz: NpcDef = mgr.living(vid).filter(func(d): return d.id != a.id and Relacoes.canon(d.species) == ev.data.povo and WorldMemory.knows(d, ev, mgr.abs_hour()))[0]
	ck.call("água: quem é do povo dele fica melhor com o jogador", Relacoes.noticia(mgr, viz) > 0.0, Relacoes.noticia(mgr, viz))
	# passar direto: só conta se ele viu e o jogador tinha água
	for tinha in [false, true]:
		GameData.world_log.clear()
		GameData.world_flags["estrada"] = guarda.duplicate(true)
		GameData.world_flags.estrada.ate = 1e9
		var q := mgr.force_spawn(mgr.def_of(a.id), Vector2(a.x, a.y))
		q.state.relation_to_player = 0
		e = Estrada.new(mgr)
		mgr.estrada = e
		if tinha:
			pl.collect_item(ItemConfig.ID.CANECA_AGUA, 1)
		pl.global_position = q.global_position + Vector2(90, 0)
		q.direction = "right"
		e._espera(e.agora())
		var chamou: bool = q.bubble.showing()
		pl.global_position = q.global_position + Vector2(600, 0)
		e._espera(e.agora())
		if tinha:
			e.agora().chega = 0.0
			e._espera(e.agora())
			ck.call("água: ele viu a caneca cheia passar, e a notícia começa pela casa dele", chamou and not fato("passou").is_empty() and q.state.relation_to_player == -2
				and sabem(fato("passou"), 2.0, vid) < 0.1, [chamou, q.state.relation_to_player, sabem(fato("passou"), 2.0, vid) if not fato("passou").is_empty() else -1])
		else:
			ck.call("água: quem não tinha água não ofende", chamou and e.com_sede(q))
	# o cauri guarda mais (ponto 44)
	var cauri: NpcDef = mgr.living("areal").filter(func(d): return Relacoes.canon(d.species) == "cauri" and d.role == "farmer")[0]
	GameData.world_flags["estrada"] = guarda.merged({"id": cauri.id}, true)
	var cn := mgr.force_spawn(cauri, Vector2(a.x, a.y))
	e.conversou(cn, true)
	ck.call("água: o cauri guarda mais (ponto 44)", cn.state.relation_to_player == 9, cn.state.relation_to_player)
	for it in [ItemConfig.ID.CANECA, ItemConfig.ID.CANECA_AGUA]:
		pl.remove_item(it, pl.item_count(it))

# 99. o dia, a lua, a véspera e a noite em que Tharion fica no escuro
func calendario() -> void:
	sou("dude", "brasa")
	var luzes = mgr.world.day_night.lights
	# save antigo: o relógio já andou, e o calendário começa no dia 1 quando ele abre
	dia(37)
	Calendario.abre(mgr.day_number())
	ck.call("calendário: save antigo começa no dia 1", Calendario.dia(mgr.day_number()) == 1 and Calendario.nome(36) == "Antes", Calendario.nome(37))
	dia(40)
	recarrega()
	Calendario.abre(mgr.day_number())
	ck.call("calendário: o dia continua depois de carregar", Calendario.dia(mgr.day_number()) == 4, Calendario.nome(40))
	GameData.world_flags["calendario"] = {"inicio": 0}
	var cheias := range(0, 40).filter(func(d): return Calendario.lua_cheia(d)).map(func(d): return Calendario.dia(d))
	ck.call("calendário: lua cheia a cada 8 dias", cheias == [8, 16, 24, 32, 40], cheias)
	var x: Dictionary = Calendario.dados().datas[0]
	var ruins := []
	for q in Calendario.dados().datas:
		if not (int(q.dia) in range(1, int(Calendario.dados().ano) + 1) and mgr.villages.has(q.vila) and Relacoes.dados().acontecimentos.has(q.acontecimento) and q.mortos.has(q.certo)
				and q.mortos.keys().all(func(p): return Relacoes.dados().povos.has(p))):
			ruins.append(q.id)
	ck.call("calendário: datas citam vila, povo e acontecimento que existem", ruins.is_empty() and Calendario.dados().lua.fases.size() == int(Calendario.dados().lua.ciclo), ruins)
	# véspera: avisam, e a praça ainda está acesa
	var hoje := int(x.dia) - 1        # dia do relógio da data
	dia(hoje - 1, 20.0)
	var gente: Array = mgr.living("tharion").filter(func(d): return d.role == "villager" and d.age >= 18).slice(0, 12).map(func(d): return mgr.force_spawn(d, centro("tharion")))
	var na := func(q: String) -> Array:
		var out := []
		for n in gente:
			n.state.flags.erase("data_dita")
			var m: Dictionary = mgr.flow.povos.data(n, mgr.context(n))
			if not m.is_empty():
				out.append(m.text)
		return out
	mgr.player.global_position = centro("tharion")
	Calendario.tick(mgr)
	var antes: Array = na.call("vespera")
	ck.call("calendário: na véspera a gente de Tharion avisa", antes.size() in range(1, gente.size()) and luzes.apagadas.is_empty(), antes.slice(0, 2))
	var longe: Array = mgr.living("areal").filter(func(d): return Relacoes.canon(d.species) == "cauri").slice(0, 6).map(func(d): return mgr.force_spawn(d, centro("areal")))
	ck.call("calendário: quem não tem parte nisso não comenta", longe.all(func(n): return mgr.flow.povos.data(n, mgr.context(n)).is_empty()))
	# a noite
	dia(hoje, 10.0)
	Calendario.tick(mgr)
	ck.call("calendário: de manhã a praça ainda não apagou", luzes.apagadas.is_empty() and mgr.context(gente[0]).data == x.id)
	# saudação que fala de luz acesa tem a marca no dado, e hoje se cala
	var ola: Array = mgr.flow.textos.cumprimentos.filter(func(v): return "luz" in v.text)
	var serve := func(d: int) -> int:
		dia(d, 18.0)
		return ola.filter(func(v): return DialogueRules.check(v.when, mgr.context(gente[0]).merged({"talk_days": 0, "phase": "dusk"}, true))).size()
	ck.call("calendário: no escuro ninguém cumprimenta falando de luz", serve.call(hoje) == 0 and serve.call(hoje + 1) == ola.size() and not ola.is_empty(), ola.size())
	dia(hoje, 10.0)
	dia(hoje, 21.0)
	Calendario.tick(mgr)
	ck.call("calendário: à noite as luzes da praça se apagam, e só as dela", luzes._acesa(centro("tharion")) == 0.0 and luzes._acesa(centro("tharion") + Vector2(1500, 0)) == 1.0
		and luzes._acesa(centro("brasa")) == 1.0, luzes.apagadas)
	Calendario.tick(mgr)
	ck.call("calendário: quem esteve na praça fica com a anotação, uma vez", PlayerLog.count("data") == 1.0, PlayerLog.describe(PlayerLog.recent(1, "data")[0]))
	var contas := {}
	for p in x.mortos:
		var d: Array = mgr.living("tharion").filter(func(q): return Relacoes.canon(q.species) == p and q.age >= 18)
		if d.is_empty():
			continue
		var n := mgr.force_spawn(d[0], centro("tharion"))
		PlayerLog.add("sinais", {"id": p})
		ck.call("calendário: dá para perguntar a conta a %s" % p, mgr.flow.povos.menu(n, mgr.context(n)).any(func(t): return t.id == "povo:numero:noite_agua"))
		contas[mgr.run_topic(n, "povo:numero:noite_agua").text] = n
	ck.call("calendário: cada povo diz um número", contas.size() >= 5 and PlayerLog.count("numero") == contas.size(), contas.keys())
	var humana: VillagerNpc = contas[x.mortos.human]
	ck.call("calendário: e daí se puxa o lado de quem respondeu", mgr.run_topic(humana, "povo:numero:noite_agua").next == ["povo:lado:noite_agua"]
		and mgr.run_topic(humana, "povo:lado:noite_agua").text != "")
	var cinza: Array = mgr.living("tharion").filter(func(q): return Relacoes.canon(q.species) == "cinzento")
	var humano: Array = mgr.living("tharion").filter(func(q): return Relacoes.canon(q.species) == "human")
	var papo := Calendario.conversa(x, cinza[0], humano[0])
	ck.call("calendário: com o cinzento ninguém discute", papo.size() == 3 and papo[-1].text in x.cala and papo[1].text == x.mortos.cinzento, papo)
	dia(hoje + 1, 3.0)
	Calendario.tick(mgr)
	var madruga: bool = not luzes.apagadas.is_empty()
	dia(hoje + 1, 20.0)
	Calendario.tick(mgr)
	ck.call("calendário: escuro até a manhã, e na outra noite acende", madruga and luzes.apagadas.is_empty())
	GameData.life = 2
	var inicio: int = GameData.world_flags.calendario.inicio
	Rebirth.renasce(mgr)
	ck.call("calendário: renascer não volta o tempo", GameData.world_flags.calendario.inicio == inicio)

# 61 e 62. ler o nome, deixar algo, levar o que era do morto, fazer barulho ali
func tumulo() -> void:
	sou("dude", "brasa")
	dia(10)
	var pl = mgr.player
	var c := centro("ravendell")
	pl.global_position = c
	mgr.world.streamer.update_now()
	var todos: Array = mgr.get_tree().get_nodes_in_group(Tumulo.GRUPO)
	var pedras: Array = todos.filter(func(t): return not t.cruz)
	var cruzes: Array = todos.filter(func(t): return t.cruz)
	ck.call("túmulo: as lápides e cruzes do mapa são túmulos", pedras.size() >= 5 and cruzes.size() >= 5, [pedras.size(), cruzes.size()])
	if pedras.is_empty() or cruzes.is_empty():
		return
	GameData.world_flags.erase("tumulos")
	var nomes := {}
	for t in pedras:
		nomes[t.inscricao()] = true
	ck.call("túmulo: cada pedra tem o seu morto", nomes.size() == mini(pedras.size(), Tumulo.dados().mortos.size()), nomes.keys().slice(0, 2))
	ck.call("túmulo: há ofertas em algumas, não em todas", pedras.any(func(t): return t.oferta() != 0) and pedras.any(func(t): return t.oferta() == 0))
	var x: Tumulo = cruzes[0]
	ck.call("túmulo: cruz sem morto não tem nome", x.inscricao() == Tumulo.dados().textos.sem_nome)
	GameData.world_flags["vidas"] = [{"vida": 1, "nome": "Tobias", "especie": "dude", "look": {}}]
	ck.call("túmulo: a vida passada do jogador ganha uma cruz, e uma só", x.inscricao().contains("Tobias") and cruzes[1].inscricao() == Tumulo.dados().textos.sem_nome, x.inscricao())
	var morto: NpcDef = mgr.living("brasa").filter(func(d): return d.role == "farmer")[0]
	mgr.state(morto.id).alive = false
	mgr.commit(mgr.state(morto.id))
	ck.call("túmulo: quem morreu no mundo também", cruzes[1].inscricao().contains(morto.display_name), cruzes[1].inscricao())
	recarrega()
	ck.call("túmulo: depois de carregar são os mesmos", x.inscricao().contains("Tobias") and pedras.all(func(t): return nomes.has(t.inscricao())))
	# duas pessoas olhando: uma do povo que guarda os mortos, outra não
	var livre := func(q: Tumulo) -> bool:      # chão aberto na frente
		return range(-32, 33, 8).all(func(dx): return mgr.world.is_walkable(q.global_position + Vector2(dx, 18)))
	var t: Tumulo = (pedras.filter(livre) + pedras)[0]
	pl.global_position = t.global_position + Vector2(0, 18)
	var viu := func(povo: bool) -> VillagerNpc:
		var d: NpcDef = mgr.living("ravendell" if povo else "brasa").filter(func(q): return (Relacoes.canon(q.species) == "cinzento") == povo and q.role == "farmer" and q.id != morto.id)[0]
		var n := mgr.force_spawn(d, t.global_position)
		n.global_position = pl.global_position + Vector2(24 if povo else -24, 4)
		return n
	var cinza: VillagerNpc = viu.call(true)
	var outro: VillagerNpc = viu.call(false)
	var zera := func() -> void:
		for n in [cinza, outro]:
			n.state.relation_to_player = 0
			n.state.flags.erase("reacoes")
		GameData.world_log.clear()
	var it: int = Tumulo.dados().ofertas[0]
	var bolsa := {}
	for k in Tumulo.dados().ofertas:
		bolsa[k] = pl.item_count(k)
		pl.remove_item(k, pl.item_count(k))
	t._muda(0)
	zera.call()
	ck.call("túmulo: primeiro se lê", t.can_interact(pl) and t.interact_label() == "Ler o nome")
	t.work_done(pl)
	ck.call("túmulo: ler agrada quem viu, e o cinzento mais", outro.state.relation_to_player == 1 and cinza.state.relation_to_player == 4 and fato("tumulo_leu").is_empty() and PlayerLog.count("tumulo_leu") == 1.0,
		[outro.state.relation_to_player, cinza.state.relation_to_player])
	ck.call("túmulo: de mãos vazias não há mais o que fazer", not t.can_interact(pl))
	pl.collect_item(it, 1)
	zera.call()
	ck.call("túmulo: lido, dá para deixar algo", t.can_interact(pl) and t.interact_label().begins_with("Deixar"), t.interact_label())
	t.work_done(pl)
	var ev := fato("tumulo_deixou")
	ck.call("túmulo: o que foi deixado fica ali, e a vila sabe", t.oferta() == it and pl.item_count(it) == 0 and cinza.state.relation_to_player == 6 and not ev.is_empty()
		and sabem(ev, 24.0 * 6, "ravendell") > 0.3, [cinza.state.relation_to_player, sabem(ev, 24.0 * 6, "ravendell") if ev else -1])
	recarrega()
	ck.call("túmulo: a oferta fica no save", t.oferta() == it)
	zera.call()
	t.pega(pl)
	ck.call("túmulo: levar pesa com quem viu, e muito com o cinzento (ponto 61)", pl.item_count(it) == 1 and t.oferta() == 0 and outro.state.relation_to_player == -5 and cinza.state.relation_to_player == -17
		and not fato("ofendeu").is_empty(), [outro.state.relation_to_player, cinza.state.relation_to_player])
	var lembra := mgr.pick_line("lembranca", mgr.context(cinza).merged({"mem": "self", "deed": "tumulo_pegou"}, true), ["!mem", "!deed"], cinza)
	ck.call("túmulo: e quem viu fala disso depois", "morto" in str(lembra.get("text", "")), lembra.get("text", ""))
	dia(10 + int(Tumulo.dados().repoe))
	ck.call("túmulo: dias depois alguém repõe", t.oferta() != 0)
	# barulho: a primeira vez é um olhar; insistir ofende; sem ninguém olhando, nada
	zera.call()
	pl.global_position = t.global_position + Vector2(0, 18)
	var a := Tumulo.barulho(mgr)
	var b := Tumulo.barulho(mgr)
	GameData.world_flags.respeito.ate = 0.0
	ck.call("túmulo: correr ali ganha um aviso, e só depois ofende", a == "olhar" and b == "" and Tumulo.barulho(mgr) == "desrespeito" and Tumulo.barulho(mgr) == ""
		and outro.state.relation_to_player == -2 and cinza.state.relation_to_player == -6, [a, b, outro.state.relation_to_player, cinza.state.relation_to_player])
	dia(20)
	for n in mgr.npcs.values():
		n.visible = false
	var so := Tumulo.barulho(mgr)
	t.pega(pl)
	ck.call("túmulo: sem ninguém olhando, só o jogador sabe", so == "" and fato("tumulo_pegou").is_empty() and PlayerLog.count("tumulo_pegou") == 2.0, [so, PlayerLog.count("tumulo_pegou")])
	for n in mgr.npcs.values():
		n.visible = true
	for k in bolsa:
		pl.remove_item(k, pl.item_count(k))
		if bolsa[k] > 0:
			pl.collect_item(k, bolsa[k])

# 80. ele bate um ritmo no metal, o jogador responde igual
func batida() -> void:
	sou("dude", "brasa")
	dia(10)
	var pl = mgr.player
	var b: Batida = mgr.batida
	b.set_process(false)
	pl.global_position = centro("forjapreta")
	mgr.world.streamer.update_now()
	var metais: Array = mgr.get_tree().get_nodes_in_group(Batida.GRUPO)
	ck.call("batida: há metal em Forjapreta", metais.size() >= 8, metais.size())
	var m: Node2D = metais[0]
	pl.global_position = m.global_position + Vector2(0, 20)
	var ferr: NpcDef = mgr.living("forjapreta").filter(func(d): return Relacoes.canon(d.species) == "ferrugem" and d.role == "farmer")[0]
	var n := mgr.force_spawn(ferr, pl.global_position + Vector2(200, 0))
	n.global_position = m.global_position + Vector2(130, 60)
	var longe := b._metal_de(n)
	n.global_position = m.global_position + Vector2(24, 24)
	ck.call("batida: o povo do ferro puxa conversa assim", b._acha() and b._alguem() == n, b._alguem())
	ck.call("batida: só quem está com a mão no metal", longe == null or longe != m, longe)
	var toca := func(r: Array) -> void:     # toque curto = fraco; segurar = forte
		for f in r:
			b.interact(pl)
			b.passa(0.1, true)
			b.passa(0.3 if f else 0.01, bool(f))
		b.passa(2.0, false)
	var ouve := func() -> void:
		for i in 200:
			if b._toca >= b.ritmo.size():
				return
			b.passa(0.1, false)
	b.comeca(n, [1, 0, 1])
	ck.call("batida: enquanto ele bate, o jogador espera", not b.can_interact(pl))
	ouve.call()
	ck.call("batida: ele fica ali até acabar", n.escort_to != Vector2.INF)
	ck.call("batida: depois é a vez do jogador, no metal mais perto", b.can_interact(pl) and b.interact_label() == "Responder no metal", b.interact_label())
	toca.call([1, 0, 1])
	ck.call("batida: igual, cumprimenta, e o ferrugem guarda (ponto 80)", b.quem == null and n.escort_to == Vector2.INF and n.state.relation_to_player == 6 and ultimo("batida").certo and n.bubble.showing(), n.state.relation_to_player)
	ck.call("batida: uma vez por dia por pessoa", b._alguem() != n)
	dia(11)
	n.state.relation_to_player = 0
	b.comeca(n, [1, 0])
	ouve.call()
	toca.call([0, 0])
	ck.call("batida: errou, ele ri e bate de novo", b.quem == n and b._toca == 0 and n.state.relation_to_player == 0)
	ouve.call()
	toca.call([0, 1])
	ck.call("batida: errar nunca custa nada", b.quem == null and n.state.relation_to_player == 0 and not ultimo("batida").certo)
	dia(12)
	b.comeca(n, [1, 0])
	ouve.call()
	b.passa(20.0, false)
	ck.call("batida: sem resposta, ele volta ao que fazia, sem registro", b.quem == null and PlayerLog.count("batida") == 2.0, PlayerLog.count("batida"))
	recarrega()
	ck.call("batida: o dia fica no save", int(n.state.flags.get("batida_dia", -1)) == 12)
	var fr := mgr.force_spawn(mgr.living("brasa").filter(func(d): return d.role == "blacksmith")[0], pl.global_position + Vector2(-40, 0))
	fr.state.relation_to_player = 0
	b.comeca(fr, [0, 1])
	ouve.call()
	toca.call([0, 1])
	ck.call("batida: ferreiro de outro povo também responde, com menos peso", fr.state.relation_to_player == 1, fr.state.relation_to_player)
	b.set_process(true)

# 86. a carga pesada entre dois lugares do trabalho de alguém
func carga() -> void:
	sou("dude", "brasa")
	dia(10)
	var pl = mgr.player
	var g: Carga = mgr.carga
	g.set_process(false)
	pl.global_position = centro("kragdor")
	mgr.world.streamer.update_now()
	var ds: Array = mgr.living("kragdor").filter(func(d): return Relacoes.canon(d.species) == "marechal" and d.role in Carga.dados().oficios and d.age >= 16 and d.age <= 65)
	var gente := ds.slice(0, 8).map(func(d): return mgr.force_spawn(d, centro("kragdor") + Vector2(120, 0)))
	var ok := false
	for i in 20:
		ok = ok or g.aparece()
	ck.call("carga: aparece alguém com algo pesado, perto do trabalho dele", ok and g.fase == "espera" and g.quem.bubble.showing(), [g.fase, gente.size()])
	if not ok:
		return
	var n: VillagerNpc = g.quem
	ck.call("carga: a peça é da cidade ou do pack", g._peca != null and g._peca.variant in Carga.dados().pecas, [g._peca.sheet_id, g._peca.variant])
	ck.call("carga: de longe não dá para pegar", not g.can_interact(pl))
	var leva := func(segue: bool) -> float:       # anda até acabar; devolve o maior passo de uma vez
		var salto := 0.0
		for i in 3000:
			if g.fase != "leva":
				break
			var de: Vector2 = n.position
			n._process(0.05)
			salto = maxf(salto, n.position.distance_to(de))
			if segue:
				pl.global_position = n.global_position + (pl.global_position - n.global_position).limit_length(24.0)
			g.passa(0.05)
		return salto
	pl.global_position = g.global_position + Vector2(8, 4)
	ck.call("carga: do lado dela, dá", g.can_interact(pl) and g.interact_label() == "Pegar do outro lado")
	var destino := g.destino
	g.interact(pl)
	ck.call("carga: o jogador anda mais devagar com ela", pl.passo_carga < 1.0 and g.levando())
	pl.global_position = n.global_position + Vector2(60, 0)
	var parado: Vector2 = n.position
	for i in 20:
		n._process(0.05)
	ck.call("carga: o outro espera quem ficou para trás", n.position.distance_to(parado) < 1.0 and g.fase == "leva", n.position.distance_to(parado))
	pl.global_position = n.global_position + Vector2(20, 0)
	var salto: float = leva.call(true)
	ck.call("carga: chegam juntos, sem atravessar nada", g.fase == "fim" and n.global_position.distance_to(destino) < 40.0 and salto < 6.0 and ultimo("carregou").como == "chegou",
		[g.fase, n.global_position.distance_to(destino), salto])
	ck.call("carga: ele agradece, e o marechal mais (ponto 86)", n.state.relation_to_player == 8 and pl.passo_carga == 1.0 and n.escort_to == Vector2.INF, n.state.relation_to_player)
	g._some()
	# largar no meio pode; ir embora com ele segurando é notado
	for como in ["largou", "abandonou"]:
		dia(mgr.day_number() + 1)
		n.state.relation_to_player = 0
		n.state.flags.erase("reacoes")
		pl.global_position = n.global_position + Vector2(20, 0)
		g.poe(n, n.global_position + Vector2(200, 0))
		g.interact(pl)
		if como == "largou":
			g.interact(pl)
		else:
			pl.global_position = n.global_position + Vector2(300, 0)
			g.passa(0.1)
		ck.call("carga: %s" % como, g.fase == "fim" and ultimo("carregou").como == como and n.state.relation_to_player == (4 if como == "largou" else -2), n.state.relation_to_player)
		g._some()
	dia(mgr.day_number() + 1)
	pl.global_position = n.global_position + Vector2(20, 0)
	g.poe(n, n.global_position + Vector2(200, 0))
	g.passa(100.0)
	ck.call("carga: quem não ajuda não ofende", g.fase == "fim" and n.state.relation_to_player == -2 and n.escort_to == Vector2.INF)
	g._some()
	g.poe(n, n.global_position + Vector2(200, 0))
	pl.global_position = n.global_position + Vector2(900, 0)
	g.passa(0.1)
	ck.call("carga: o jogador foi embora, o morador volta à rotina", g.fase == "fim" and n.escort_to == Vector2.INF)
	ck.call("carga: nada disso fica pela metade no save", not GameData.world_flags.has("carga") and int(n.state.flags.carga_dia) == mgr.day_number())
	g._some()
	g.set_process(true)

# 98. pôr o nome certo no frasco: quem confirma, confiança, e o que muda no mundo
func frasco() -> void:
	sou("dude", "brasa")
	dia(10)
	var m := Relacoes.mudanca("nome_certo")
	var n := um("limoeiro", "merchant")
	var pocao: int = ItemConfig.ID[m.item]
	var tem := func() -> bool: return not mgr.flow.povos._muda(n, mgr.context(n)).is_empty()
	ck.call("frasco: quem não sabe a verdade não tem o que pedir", not tem.call() and Relacoes.rotulo(pocao) == m.rotulo[0])
	PlayerLog.add("prova", {"id": m.prova})
	n.state.trust = 100
	ck.call("frasco: sabendo, dá para pedir a quem faz os rótulos, e só a ele", tem.call() and mgr.flow.povos._muda(um("brasa", "merchant"), mgr.context(um("brasa", "merchant"))).is_empty())
	n = um("limoeiro", "merchant")
	n.state.trust = 100
	tem.call()
	var r := mgr.run_topic(n, "povo:muda:nome_certo")
	ck.call("frasco: uma voz só não muda rótulo", r.text in m_textos("confirma") and not Relacoes.mudou(m.id), r.text)
	PlayerLog.add("ouviu_lado", {"id": "%s.%s" % [m.evento, m.povo]})
	ck.call("frasco: a voz do próprio âmbaro não confirma", mgr.flow.povos.falta_para(n, m) == "confirma")
	PlayerLog.add("ouviu_lado", {"id": m.evento + ".cinzento"})
	n.state.trust = 0
	r = mgr.run_topic(n, "povo:muda:nome_certo")
	ck.call("frasco: e a pessoa tem de confiar", r.text in m_textos("confianca") and not Relacoes.mudou(m.id), r.text)
	n.state.trust = int(m.confianca)
	var sib: NpcDef = mgr.living("azhara").filter(func(d): return Relacoes.canon(d.species) == "sibilantes" and d.role == "farmer")[0]
	var ambs: Array = mgr.living("limoeiro").filter(func(d): return Relacoes.canon(d.species) == "ambaro" and d.id != n.def.id)
	var era := {}
	for d in ambs + [sib]:
		era[d.id] = Relacoes.afeicao(mgr, d)
	var antes := Relacoes.inicial("sibilantes", "ambaro")
	r = mgr.run_topic(n, "povo:muda:nome_certo")
	ck.call("frasco: confirmado e com confiança, os dois nomes entram", r.text in m_textos("sim") and Relacoes.mudou(m.id) and Relacoes.rotulo(pocao) == m.rotulo[1], r.text)
	ck.call("frasco: não é missão, é acontecimento", mgr.quests.active_ids().is_empty() and PlayerLog.count("nome_certo") == 1.0 and not tem.call())
	ck.call("frasco: o sibilante calado passa a cumprimentar o âmbaro, até o teto", Relacoes.faixa(antes).id == "malvisto" and Relacoes.faixa(Relacoes.inicial("sibilantes", "ambaro")).id == "neutro"
		and Relacoes.inicial("sibilantes", "ambaro") <= Relacoes.teto("sibilantes", "ambaro"), [antes, Relacoes.inicial("sibilantes", "ambaro")])
	ck.call("frasco: o âmbaro continua achando o que achava", Relacoes.inicial("ambaro", "sibilantes") == -10.0)
	var bravos := ambs.filter(func(d): return Relacoes.contra(d) < 0.0)
	ck.call("frasco: uma parte dos âmbaros não gosta", bravos.size() > ambs.size() * 0.15 and bravos.size() < ambs.size() * 0.6 and Relacoes.afeicao(mgr, bravos[0]) < era[bravos[0].id], [bravos.size(), ambs.size()])
	dia(24)
	var ev := fato("nome_certo")
	ck.call("frasco: a notícia corre o mundo, e o sibilante gosta de quem fez", sabem(ev, 24.0 * 14, "azhara") > 0.5 and Relacoes.noticia(mgr, sib) > 0.0, [sabem(ev, 24.0 * 14, "azhara"), Relacoes.noticia(mgr, sib)])
	recarrega()
	ck.call("frasco: fica no save", Relacoes.mudou(m.id) and Relacoes.rotulo(pocao) == m.rotulo[1])
	GameData.life = 2
	Rebirth.renasce(mgr)
	GameData.life = 2
	ck.call("frasco: em outra vida o frasco continua certo, e ninguém culpa quem não era", Relacoes.mudou(m.id) and Relacoes.contra(bravos[0]) == 0.0, GameData.world_flags.mudancas)

func m_textos(q: String) -> Array:
	return mgr.flow.textos.povos.muda.nome_certo[q].map(func(t): return mgr.fala(um("limoeiro", "merchant"), t))

# ─── As falas por espécie (especies.json) ────────────────────────────────────

func povo_em(vid: String, especie: String, i := 0) -> VillagerNpc:
	var l: Array = mgr.living(vid).filter(func(d): return Relacoes.canon(d.species) == especie and d.age >= 18 and d.role != "leader")
	mgr.player.global_position = centro(vid) + Vector2(30, 0)
	return mgr.force_spawn(l[i], centro(vid) + Vector2(i * 24, 0))

func limpa(vid: String) -> void:
	for n in mgr.npcs.values():
		if is_instance_valid(n) and n.def.village == vid:
			n.visible = false

# Cumprimento, despedida e recusa por povo de quem fala e de quem ouve; quem não fala, gesto
func vozes() -> void:
	var esp: Dictionary = mgr.flow.povos.especies.povos
	sou("dude", "ilha_que_nao_existe")
	dia(10)
	var falta := []
	for k in esp:
		var cidade := str(Relacoes.povo(k).cidade)
		var n := povo_em(cidade if cidade != "" else "tharion", k)
		n.state.flags["presente_dia"] = 10       # quem não fala, hoje fala
		var base := mgr.context(n).merged({"forasteiro": true, "mesmo_povo": false, "talked_today": false, "jeito": [], "phase": "day", "relation": "stranger", "talk_days": 0, "player_name_known": false}, true)
		var diz := func(mais: Dictionary, lista: Array, tipo: String) -> bool:
			var ouviu := {}
			GameData.world_flags.erase("ouvidas")
			for i in 12:
				ouviu[str(mgr.flow.escolhe(lista, base.merged(mais, true), n).get("text", ""))] = true
			return ouviu.keys().any(func(t): return t in esp[k].oi.get(tipo, esp[k].get(tipo, [])))
		var c: Array = mgr.flow.textos.cumprimentos
		for x in [["estranho", {"cumprimento": "comum"}], ["conhecido", {"cumprimento": "comum", "talk_days": 1}], ["conhecido", {"cumprimento": "bom", "talk_days": 3, "relation": "friend"}],
				["igual", {"cumprimento": "bom", "mesmo_povo": true, "forasteiro": false, "player_is_local": false, "talk_days": 1}], ["malquisto", {"cumprimento": "frio"}], ["malquisto", {"cumprimento": "hostil"}]]:
			if not diz.call(x[1], c, x[0]):
				falta.append([k, x])
		if not diz.call({"cumprimento": "comum"}, mgr.flow.textos.despedidas, "tchau"):
			falta.append([k, "tchau"])
		if not mgr.flow.povos._fala(n, mgr.flow.povos.textos.recusa) in esp[k].recusa:
			falta.append([k, "recusa"])
		if not diz.call({"cumprimento": "comum", "talk_days": 1, "forasteiro": true}, c.filter(func(v): return v.tipo == "lugar"), "lugar"):
			falta.append([k, "lugar"])
	ck.call("vozes: os 25 povos falam do seu jeito em cada caso", esp.size() == 25 and falta.is_empty(), falta.slice(0, 6))
	# quem ouve também conta: o apelido é da espécie de agora (ponto 14)
	var h := um("brasa")
	var apelido: Array = mgr.flow.povos.especies.apelidos.filter(func(a): return a.de == "human" and a.para == "vultari")[0].oi
	var ouve := func() -> bool:
		var ctx := mgr.context(h)
		return range(12).any(func(_i): return mgr.flow.escolhe(mgr.flow.textos.cumprimentos, ctx, h).text in apelido)
	sou("cauri", "areal")
	var cauri: bool = ouve.call()
	sou("vultari", "boreal")
	ck.call("vozes: renascer vultari é ouvir o apelido que o humano dá a eles (ponto 14)", ouve.call() and not cauri)
	# gesto na legenda, nunca balão
	sou("dude", "brasa")
	var mudos := []
	for par in [["eterna", "fairy"], ["raiz", "musgari"], ["forjapreta", "ferrugem"], ["tharion", "pedrino"]]:
		var n := povo_em(par[0], par[1])
		n.state.flags.clear()
		var ctx := mgr.context(n)
		if not ctx.fechado:
			mudos.append([par[1], "abre"])
		for g in ["oi", "nada", "recusa", "tchau"]:
			if not mgr.flow.povos.gesto(n, ctx, g) in esp[par[1]].gestos[g]:
				mudos.append([par[1], g])
		if mgr.flow.despedida(n) != "" or str(mgr.flow.abre(n).get("text", "")) != "":
			mudos.append([par[1], "falou"])
	ck.call("vozes: quem não fala tem gesto do seu povo, na legenda", mudos.is_empty(), mudos)

# "O que você acha dos <povo>?": 5, 10, 12 e 15
func opinioes() -> void:
	sou("dude", "brasa")
	dia(10)
	var P: DialoguePovos = mgr.flow.povos
	GameData.known_people = {}
	for t in GameData.player_tags.keys():
		if str(t).begins_with("povo_visto") or str(t).begins_with("ouviu_lado"):
			GameData.player_tags.erase(t)
	var lista: Array = mgr.living("brasa").filter(func(d): return d.age >= 18 and d.role != "leader" and Relacoes.canon(d.species) == "human")
	var comum: Array = lista.filter(func(d): return not P.discorda(d, "vultari") and not d.bonds.keys().any(func(id): return mgr.def_of(id) and mgr.def_of(id).species != "human"))
	mgr.player.global_position = centro("brasa") + Vector2(30, 0)
	var n: VillagerNpc = mgr.force_spawn(comum[0], centro("brasa"))
	ck.call("opinião: de povo que nunca viu nem ouviu falar, não se pergunta", P._acha(n, mgr.context(n)).is_empty(), P.conhecidos())
	PlayerLog.add("ouviu_lado", {"id": "noite_agua.dwarf", "npc": n.def.id})
	ck.call("opinião: quem ouviu a história já pode perguntar do povo dela", P._acha(n, mgr.context(n)).get("id", "") == "povo:acha:vultari", P.conhecidos())
	GameData.player_tags.erase("ouviu_lado:noite_agua.dwarf")
	GameData.known_people = {mgr.living("boreal").filter(func(x): return x.species == "vultari")[0].id: {"met": true}}
	ck.call("opinião: save antigo, sem a marca de ter visto: vale quem ele já conheceu", "vultari" in P.conhecidos(), P.conhecidos())
	GameData.known_people = {}
	PlayerLog.add("povo_visto", {"id": "vultari"})
	ck.call("opinião: quem viu também pode, e o convite entra no menu", mgr.flow.menu(n).any(func(t): return t.id == "povo:acha:vultari"), mgr.flow.menu(n).map(func(t): return t.id))
	var r := mgr.run_topic(n, "povo:acha:vultari")
	var tons: Array = P.especies.tons.desprezo.map(func(t): return DialoguePovos._nomes(t, "vultari")) + P.especies.apelidos[0].fala
	ck.call("opinião: humano fala de vultari com desprezo (ponto 5)", r.text in tons and r.next.size() == 2, r)
	r = mgr.run_topic(n, "povo:porque:vultari")
	ck.call("opinião: o porquê é o do par, e dali se chega à noite da feira", r.text == Relacoes.par("human", "vultari").porque and "povo:lado:noite_agua" in r.next, r)
	var antes: int = n.state.relation_to_player
	r = mgr.run_topic(n, "povo:defende:vultari")
	var ev := fato("defendeu")
	ck.call("opinião: defender irrita quem falou mal (ponto 10)", r.text != "" and n.state.relation_to_player == antes - 1 and not ev.is_empty())
	var v: NpcDef = mgr.living("boreal").filter(func(d): return d.role == "farmer" or d.role == "villager" or d.role == "guard")[0]
	var era := Relacoes.noticia(mgr, v)
	dia(18)
	ck.call("opinião: e chega a quem foi defendido, dias depois", era == 0.0 and WorldMemory.knows(v, ev, mgr.abs_hour()) and Relacoes.noticia(mgr, v) > 0.0, [era, Relacoes.noticia(mgr, v)])
	var vn := mgr.force_spawn(v, centro("boreal"))
	ck.call("opinião: o vultari comenta que soube", mgr._deed_text(vn, mgr.context(vn), ev) != "", mgr._deed_text(vn, mgr.context(vn), ev))
	ck.call("opinião: respondida, não volta igual", P._acha(n, mgr.context(n)).get("id", "") != "povo:acha:vultari")
	n.state.flags["provas"] = ["bandeira_vermelha"]
	ck.call("opinião: a verdade contada muda o que ele diz, e ele pode ser perguntado de novo", P._acha(n, mgr.context(n)).get("id", "") == "povo:acha:vultari"
		and P.opiniao(n, mgr.context(n), "vultari").text in P.especies.opiniao.provado.bandeira_vermelha)
	# o morador que discorda (ponto 15), em cada cidade, de cada opinião
	var sem := []
	for k in Relacoes.dados().povos:
		var cidade := str(Relacoes.povo(k).cidade)
		if cidade == "":
			continue
		var gente: Array = mgr.living(cidade)
		for p in Relacoes.dados().pares.filter(func(x): return x.de == k):
			var c := gente.filter(func(d): return P.discorda(d, p.para)).size()
			if c != 1:
				sem.append([k, p.para, c])
	ck.call("opinião: em cada cidade, um morador discorda de cada opinião (ponto 15)", sem.is_empty(), sem.slice(0, 5))
	var d: NpcDef = lista.filter(func(x): return P.discorda(x, "vultari"))[0]
	var dn := mgr.force_spawn(d, centro("brasa") + Vector2(40, 0))
	ck.call("opinião: e diz por quê", P.opiniao(dn, mgr.context(dn), "vultari").text == P.especies.povos.vultari.defende or P.opiniao(dn, mgr.context(dn), "vultari").estado == "amigo")
	# amigo daquele povo: Vera, humana, amiga da Ala, vultari
	var com := _com_amigo()
	ck.call("opinião: quem tem um amigo de lá fala dele pelo nome", com.size() == 2 and com[1].contains(com[0]), com)
	# toda dupla tem resposta, com nome e sem buraco
	var ruins := []
	for k in Relacoes.dados().povos:
		var cidade := str(Relacoes.povo(k).cidade)
		var q := povo_em(cidade if cidade != "" else "tharion", k)
		for para in Relacoes.dados().povos:
			if para != k:
				var t := DialoguePovos._nomes(P.opiniao(q, mgr.context(q), para).text, para)
				if t == "" or t.contains("{") or t.length() > 90:
					ruins.append([k, para, t])
	ck.call("opinião: os 600 pares têm o que dizer", ruins.is_empty(), ruins.slice(0, 5))

func _com_amigo() -> Array:
	for d in mgr.living("tharion"):
		for id in d.bonds:
			var o := mgr.def_of(id)
			if o and o.species != d.species and d.bonds[id].kind == "amigo" and mgr.is_alive(id):
				var n := mgr.force_spawn(d, centro("tharion"))
				var x := mgr.flow.povos.opiniao(n, mgr.context(n), Relacoes.canon(o.species))
				return [mgr.def_of(id).display_name, x.text] if x.text.contains(o.display_name) else [o.display_name, x.text]
	return []

# As cenas: cada opção que ofende ou conquista chega à reação do seu ponto, uma vez por dia
func cenas() -> void:
	sou("dude", "brasa")
	dia(10)
	var P: DialoguePovos = mgr.flow.povos
	var erros := []
	var vistos := {}
	for k in P.especies.povos:
		for x in P.especies.povos[k].get("cenas", []):
			var cidade := str(Relacoes.povo(k).cidade)
			var n := povo_em(cidade if cidade != "" else "tharion", k)
			var abre := func() -> Dictionary:
				n.state.flags.erase("cenas")
				n.state.flags.erase("talked_day")
				n.state.flags.erase("reacoes")
				n.state.asked.clear()
				n.state.talk_days = 1
				n.state.relation_to_player = 0
				GameData.world_flags.erase("cenas")
				return P.cena(n, mgr.context(n))
			var c: Dictionary = abre.call()
			if c.is_empty() or not c.text in x.abre or mgr.flow.opcoes(n, c.next, {"fala": c}).size() < 2:
				erros.append([k, x.id, "não abre"])
				continue
			if not P.cena(n, mgr.context(n)).is_empty():
				erros.append([k, x.id, "repete"])
			var fila: Array = x.next.duplicate()
			while not fila.is_empty():
				var id: String = fila.pop_front()
				abre.call()
				var r := mgr.run_topic(n, id)
				fila.append_array(r.next)
				var disse: String = mgr.topics().get_topic(id).replies[0].effects.get("falou", "")
				var quer: Array = Relacoes.reacoes("falou").filter(func(y): return y.povo == k and disse in (y.quando.id if y.quando.id is Array else [y.quando.id]))
				if r.text == "" or r.text.contains("{") or disse != "" and (quer.size() != 1 or n.state.relation_to_player != int(quer[0].valor)) or disse == "" and n.state.relation_to_player != 0:
					erros.append([k, id, n.state.relation_to_player])
				elif disse != "":
					vistos[int(quer[0].ponto)] = true
	ck.call("cenas: abrem uma vez, e cada resposta pesa o que o ponto diz", erros.is_empty(), erros.slice(0, 6))
	ck.call("cenas: os 15 pontos de conversa funcionam", vistos.size() == 15, vistos.keys())
	# depois do "poleiro", o vultari não avisa mais do tempo (ponto 37)
	var v := povo_em("boreal", "vultari")
	var tempo: Array = mgr.flow.textos.cumprimentos.filter(func(y): return y.when.get("do_povo", []) == ["vultari"] and y.when.has("phase") and y.when.phase.size() == 3)
	var avisa := func() -> Array: return tempo.filter(func(y): return DialogueRules.check({"flag": y.when.get("flag", {}), "not_flag": y.when.get("not_flag", {})}, mgr.context(v)))
	v.state.flags.erase("poleiro")
	var limpo: int = avisa.call().size()
	v.state.flags["poleiro"] = true
	ck.call("cenas: chamou de poleiro, ele para de avisar do tempo", limpo == 2 and avisa.call().size() == 1 and avisa.call()[0].text.contains("Olhe você"), [limpo, avisa.call()])
	# a Noite da Água na frente dos outros (ponto 16)
	limpa("brasa")
	var h := um("brasa")
	h.visible = true
	var so := P.responde(h, mgr.context(h), "povo:lado:noite_agua")
	ck.call("cenas: a sós, o humano conta o lado dele", so.text == Relacoes.dados().acontecimentos.noite_agua.lados.human, so)
	sou("cauri", "areal")
	var perto := um("brasa", "farmer", 1)
	perto.visible = true
	h.state.relation_to_player = 0
	h.state.flags.erase("reacoes")
	var r := mgr.run_topic(h, P._lado(mgr.context(h), "noite_agua", "").id)
	ck.call("cenas: com gente ouvindo, a conversa morre ali (ponto 16)", bool(r.end) and r.text in P.especies.povos.human.cala.fala and h.state.relation_to_player == -3, [r, h.state.relation_to_player])
	recarrega()
	ck.call("cenas: depois de carregar, a mesma pessoa não repete a cena", mgr.state(v.def.id).flags.get("poleiro", false) == true and mgr.state(h.def.id).flags.has("reacoes"))

# O que cada povo não conta: nega a quem mal conhece, conta a quem é de casa
func segredos() -> void:
	sou("dude", "ilha_que_nao_existe")
	dia(10)
	GameData.life = 2                    # o jogador já perdeu uma vida (ponto 63)
	var P: DialoguePovos = mgr.flow.povos
	var ruins := []
	for k in P.especies.povos:
		sou("cauri" if k == "human" else "dude", "ilha_que_nao_existe")
		var s: Dictionary = P.especies.povos[k].segredo
		var cidade := str(Relacoes.povo(k).cidade)
		var n := povo_em(cidade if cidade != "" else "tharion", k)
		n.state.talk_days = 2
		n.state.trust = 0
		n.state.flags["presente_dia"] = 10
		var id: String = "povo:segredo:" + k
		if P._segredo(n, mgr.context(n)).get("id", "") != id:
			ruins.append([k, "não pergunta"])
			continue
		if not s.get("facil", false):
			var r := mgr.run_topic(n, id)
			if not r.text in s.nega or PlayerLog.has_tag("segredo:" + k) or not P._segredo(n, mgr.context(n)).is_empty():
				ruins.append([k, "devia negar", r.text])
		n.state.asked.clear()
		n.state.trust = 40
		n.state.relation_to_player = 60
		if not P._segredo(n, mgr.context(n)).get("id", "") == id:
			ruins.append([k, "não volta", af(n)])
			continue
		var c := mgr.run_topic(n, id)
		if c.text != mgr.fala(n, s.conta) or not PlayerLog.has_tag("segredo:" + k) or s.has("prova") and not Relacoes.tem_prova(s.prova) or not P._segredo(n, mgr.context(n)).is_empty():
			ruins.append([k, "devia contar", c.text])
	ck.call("segredos: os 25 povos negam a um estranho e contam a quem é de casa", ruins.is_empty(), ruins.slice(0, 6))
	GameData.life = 1
	GameData.known_people = {}
	var cz := povo_em("ravendell", "cinzento")
	cz.state.trust = 40
	cz.state.relation_to_player = 60
	ck.call("segredos: a lista dos mortos é só para quem perdeu alguém (ponto 63)", not P.conta_segredo(cz, mgr.context(cz)))
	GameData.life = 3
	for t in GameData.player_tags.keys():
		if str(t).begins_with("segredo:"):
			GameData.player_tags[t].vida = 2
	cz.state.asked.clear()
	cz.state.talk_days = 2
	ck.call("segredos: noutra vida, é preciso ouvir de novo", not P._segredo(cz, mgr.context(cz)).is_empty())
	GameData.life = 1

# 92, 93 e 97: quando eles se encontram
func rodas() -> void:
	sou("dude", "brasa")
	dia(10)
	var P: DialoguePovos = mgr.flow.povos
	limpa("tharion")
	var h := povo_em("tharion", "human")
	h.visible = true
	PlayerLog.add("povo_visto", {"id": "dragon"})
	GameData.player_tags.erase("roda:cadeira_vazia.perigo")
	GameData.player_tags.erase("roda:cadeira_vazia.vergonha")
	ck.call("roda: na capital se pergunta da cadeira vazia (ponto 92)", P._roda(h, mgr.context(h)).get("id", "") == "povo:roda:cadeira_vazia")
	var r := mgr.run_topic(h, "povo:roda:cadeira_vazia")
	ck.call("roda: o humano acha perigo", r.text in P.especies.rodas[0].lados.perigo.r and PlayerLog.has_tag("roda:cadeira_vazia.perigo"), r.text)
	var lados := {}
	for d in mgr.living("tharion"):
		lados[P._de_que_lado(d, P.especies.rodas[0])] = true
	ck.call("roda: na capital há gente dos dois lados", lados.size() == 2, lados)
	var v := povo_em("tharion", "vultari")
	v.visible = true
	h.global_position = v.global_position + Vector2(20, 0)
	P._hoje.clear()
	h.state.flags.erase("provas")
	var x := P.encontro(h, v)
	ck.call("encontro: humano fala do vento, vultari olha a janela (ponto 93)", x.get("ponto", 0) == 93 and not x.quando.provou, x.get("legenda", ""))
	ck.call("encontro: a conversa escrita é uma por dia", P.encontro(h, v).is_empty())
	h.state.flags["provas"] = ["bandeira_vermelha"]
	P._hoje.clear()
	x = P.encontro(v, h)
	ck.call("encontro: contada a verdade, o humano puxa a cadeira", x.quando.provou and x.legenda.contains("cadeira"), x.legenda)
	v.visible = false
	h.visible = false
	var f := povo_em("tharion", "ferano")
	var m := povo_em("tharion", "marechal")
	for n in [f, m]:
		n.visible = true
	x = P.encontro(f, m)
	ck.call("encontro: ferano e marechal contam a guerra rindo (ponto 97)", x.get("ponto", 0) == 97 and x.quando.has("not_perto"), x.get("legenda", ""))
	v.visible = true
	v.global_position = f.global_position + Vector2(30, 0)
	P._hoje.clear()
	x = P.encontro(f, m)
	ck.call("encontro: entrou um vultari, os dois ficam sérios", x.quando.has("perto"), x.legenda)
