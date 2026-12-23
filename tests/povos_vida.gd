extends "res://tests/povos_regras.gd"
# As oito mecânicas dos povos (docs/systems/RELACOES_NO_JOGO.md): caminho bom, caminho ruim, o que
# ficou gravado, quem reagiu, e o mesmo depois de salvar e carregar. Chamado pelo smoke; sozinho:
#   SO=pechinchar godot ... res://tests/Regras.tscn -- --saves-dir=<pasta>

func regras() -> Array:
	return [pechinchar, recado].filter(func(f): return OS.get_environment("SO") in ["", str(f.get_method())])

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
		and fala.contains("%d moedas" % caro) and anao.state.relation_to_player == -3, [cheio, caro, fala, anao.state.relation_to_player])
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
