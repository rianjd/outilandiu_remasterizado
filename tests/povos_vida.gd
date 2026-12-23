extends "res://tests/povos_regras.gd"
# As oito mecânicas dos povos (docs/systems/RELACOES_NO_JOGO.md): caminho bom, caminho ruim, o que
# ficou gravado, quem reagiu, e o mesmo depois de salvar e carregar. Chamado pelo smoke; sozinho:
#   SO=pechinchar godot ... res://tests/Regras.tscn -- --saves-dir=<pasta>

func regras() -> Array:
	return [pechinchar].filter(func(f): return OS.get_environment("SO") in ["", str(f.get_method())])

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
