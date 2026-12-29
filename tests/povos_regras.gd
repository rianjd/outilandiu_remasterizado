extends "res://tests/memoria_regras.gd"
# Relação entre povos no jogo (docs/systems/RELACOES_NO_JOGO.md): um teste por regra,
# cada um num mundo sem passado. Chamado pelo smoke.

const POCAO := ItemConfig.ID.HEALTH_POTION

func regras() -> Array:
	return [valores, melhora, faixas, fechada, reacoes, noticia, barra, escolta, passe, missao, verdades, outra_vida, encontros]

func roda() -> void:
	var era := [GameData.player_species, GameData.player_village]
	var onde: Vector2 = mgr.player.global_position
	var bolsa: Dictionary = {}
	for it in [ItemConfig.ID.PEIXE_ASSADO, ItemConfig.ID.ERVA_LUAR]:
		bolsa[it] = mgr.player.item_count(it)
	super()
	GameData.player_species = era[0]
	GameData.player_village = era[1]
	mgr.player.global_position = onde
	for it in bolsa:
		mgr.player.remove_item(it, mgr.player.item_count(it) - bolsa[it])
	mgr.rua = Forasteiros.new(mgr)

func sou(especie: String, vila := "") -> void:
	GameData.player_species = especie
	GameData.player_village = vila

# Alguém deste ofício ("" = que não seja porta-voz), na praça da vila, com o jogador ao lado
func um(vid: String, oficio := "farmer", i := 0) -> VillagerNpc:
	var l: Array = mgr.living(vid).filter(func(d): return d.role == oficio and d.age >= 18)
	mgr.player.global_position = centro(vid) + Vector2(30, 0)
	var n := mgr.force_spawn(l[i], centro(vid) + Vector2(i * 24, 0))
	n.direction = "right"
	return n

func af(n: VillagerNpc) -> float:
	return Relacoes.afeicao(mgr, n.def)

func perto_de(a: float, b: float) -> bool:
	return absf(a - b) < 0.01

# 1. de onde cada par parte: o escrito, o temperamento, a mesma espécie
func valores() -> void:
	sou("dude", "brasa")
	var d := Relacoes.dados()
	var errados := []
	for de in d.povos:
		for para in d.povos:
			var p: Array = d.pares.filter(func(x): return x.de == de and x.para == para)
			var quer: float = d.regras.mesma_especie if de == para else (p[0].valor if not p.is_empty() else d.temperamentos[d.povos[de].temperamento].valor)
			if not perto_de(Relacoes.inicial(de, para), quer):
				errados.append([de, para])
	ck.call("povos: valor de partida dos %d pares" % (d.povos.size() ** 2), errados.is_empty(), errados.slice(0, 5))
	ck.call("povos: apelido de espécie vale pelo povo (dude, anao)", Relacoes.inicial("dude", "anao") == Relacoes.inicial("human", "dwarf"))
	ck.call("povos: mesma espécie não é forasteiro", af(um("brasa")) >= 25.0 and not Relacoes.forasteiro(um("brasa").def))
	ck.call("povos: draco recebe humano mal, sem ele ter feito nada", perto_de(af(um("drakthar")), -40.0), af(um("drakthar")))
	sou("vultari", "boreal")
	ck.call("povos: outra espécie, outro valor de partida", perto_de(af(um("brasa")), -40.0), af(um("brasa")))

# 2. a pessoa muda antes do povo; o temperamento multiplica; o teto segura
func melhora() -> void:
	sou("vultari", "boreal")
	var a := um("brasa")
	var b := um("brasa", "farmer", 1)
	var antes := [af(a), af(b)]
	a.state.relation_to_player = 8
	ck.call("povos: a pessoa melhora e o vizinho não", perto_de(af(a), antes[0] + 16.0) and perto_de(af(b), antes[1]), [af(a), af(b)])
	GameData.village_rep["brasa"] = 10
	ck.call("povos: a cidade pesa menos que a pessoa", perto_de(af(b), antes[1] + 3.0), af(b))
	var provas: Array = Relacoes.dados().provas.filter(func(p): return p.melhora == "vultari" and "human" in p.aos_olhos_de)
	b.state.flags["provas"] = [provas[0].id]
	ck.call("povos: a verdade ouvida muda aquela pessoa", perto_de(af(b), antes[1] + 3.0 + provas[0].valor), af(b))
	b.state.relation_to_player = -5
	ck.call("povos: o que o jogador perde pesa pela perda do temperamento", af(b) < antes[1] + provas[0].valor + 3.0 - 7.0, af(b))
	GameData.village_rep.clear()
	sou("dragon", "drakthar")
	var g := um("pedrafria")
	g.state.relation_to_player = 100
	ck.call("povos: glaciani e draco não passam do teto (30)", perto_de(af(g), 30.0), af(g))
	sou("mage", "velmora")
	var dr := um("drakthar")
	dr.state.relation_to_player = 100
	ck.call("povos: par com teto 14 nunca sai do neutro", perto_de(af(dr), 14.0) and Relacoes.faixa(af(dr)).id == "neutro", af(dr))

# 3. a faixa muda preço, atendimento, assuntos e cumprimento; o porta-voz atende sempre
func faixas() -> void:
	sou("dude", "brasa")
	var n := um("drakthar")
	n.state.relation_to_player = -9
	mgr.player.money = 1000
	var ctx := mgr.context(n)
	var base := ShopConfig.buy_price(ItemConfig.ID.NABO, "drakthar")
	ck.call("povos: odiado paga mais e não é atendido", ctx.faixa == "odiado" and not ctx.serve
		and Relacoes.preco(mgr, n.def, ItemConfig.ID.NABO, true) == roundi(base * 1.5), [ctx.faixa, base])
	var r := mgr.run_topic(n, "trade")
	ck.call("povos: quem recusa diz que não, e a banca não abre", str(r.text) != "" and (mgr.shop == null or not mgr.shop.is_open()), r.text)
	var loja := um("drakthar", "merchant")
	loja.state.relation_to_player = -20
	ck.call("povos: o porta-voz atende até quem é odiado", mgr.context(loja).serve and mgr.context(loja).faixa == "odiado")
	ck.call("povos: cumprimento hostil", mgr.flow.escolhe(mgr.flow.textos.cumprimentos, ctx, n).v.when.has("cumprimento"))
	n.state.relation_to_player = 0
	ctx = mgr.context(n)
	ck.call("povos: malvisto só ouve o que é da rua", Relacoes.pode(ctx, "aviso") and not Relacoes.pode(ctx, "oficio") and not Relacoes.pode(ctx, "vida")
		and mgr.flow.capitulo(n, ctx).is_empty(), ctx.assuntos)
	n.state.relation_to_player = 50
	ctx = mgr.context(n)
	ck.call("povos: benquisto ouve tudo e paga menos", Relacoes.pode(ctx, "vida") and Relacoes.preco(mgr, n.def, ItemConfig.ID.IRON_SWORD, true) < ShopConfig.buy_price(ItemConfig.ID.IRON_SWORD, "drakthar"), ctx.faixa)
	mgr.player.money = 0

# 4. povo que não fala: gesto na legenda; abre com presente, sinais ou intérprete
func fechada() -> void:
	sou("dude", "brasa")
	var f := um("eterna")
	mgr.player.global_position = centro("eterna") + Vector2(20, 0)
	var ab: Dictionary = mgr.flow.abre(f)
	ck.call("povos: fada não responde a forasteiro, só um gesto", mgr.context(f).fechado and ab.text == "" and ab.gesto != "", ab)
	ck.call("povos: e não solta fala na rua", mgr.bark_line(f) == "")
	mgr.dialogue.open(f)
	var leg: Caption = mgr.get_tree().get_first_node_in_group(Caption.GROUP)
	var na_legenda: Array = (leg._queue + [leg._now]).map(func(e): return str(e.get("text", "")))
	ck.call("povos: o gesto sai na legenda, sem balão", SpeechBubble.focus.is_empty() and not f.bubble.showing()
		and na_legenda.any(func(t): return t != "" and DialogueFlow._variantes(mgr.flow.textos.povos.gestos.silencio.oi).any(func(g): return g.text.begins_with(t))), na_legenda)
	mgr.dialogue.close()
	var lider := mgr.force_spawn(mgr.leader_of("eterna"), centro("eterna") + Vector2(60, 0))
	ck.call("povos: o porta-voz fala com qualquer um", not mgr.context(lider).fechado and mgr.flow.abre(lider).text != "")
	mgr.player.collect_item(ItemConfig.ID.ERVA_LUAR, 1)
	var ops: Array = mgr.options_for(f, [], {})
	ck.call("povos: dá para oferecer o presente que ela aceita", ops.any(func(t): return t.id == "povo:presente"), ops.map(func(t): return t.id))
	var tinha: int = mgr.player.item_count(ItemConfig.ID.ERVA_LUAR)
	var era: int = f.state.relation_to_player
	var r := mgr.run_topic(f, "povo:presente")
	ck.call("povos: o presente sai da bolsa e abre a conversa naquele dia", mgr.player.item_count(ItemConfig.ID.ERVA_LUAR) == tinha - 1
		and r.gesto != "" and f.state.relation_to_player == era + 8 and not mgr.context(f).fechado, [r, f.state.relation_to_player])
	mgr.player.collect_item(ItemConfig.ID.ERVA_LUAR, 1)
	ck.call("povos: um presente por dia por pessoa", mgr.flow.povos.menu(f, mgr.context(f)).is_empty())
	var fe := um("forjapreta")
	ck.call("povos: ferrugem atende por gesto", mgr.context(fe).fechado and mgr.context(fe).serve)
	var ferr := um("forjapreta", "blacksmith")
	mgr.player.money = 1000
	mgr.shop_buy(ferr, mgr.shop_stock(ferr).keys()[0])
	mgr.player.money = 0
	ck.call("povos: uma troca honesta abre a conversa", not mgr.context(ferr).fechado, af(ferr))
	PlayerLog.add("sinais", {"id": "ferrugem"})
	ck.call("povos: quem sabe os sinais é entendido por todos", not mgr.context(fe).fechado)
	GameData.player_tags.clear()
	var an: NpcDef = mgr.living("nerath").filter(func(d): return d.role == "farmer")[0]
	var interprete := mgr.force_spawn(an, fe.global_position + Vector2(40, 0))
	ck.call("povos: anão que não gosta do jogador não traduz", mgr.context(fe).fechado)
	interprete.state.relation_to_player = 30
	ck.call("povos: intérprete amigo por perto abre a conversa", not mgr.context(fe).fechado)
	var puxa: Array = mgr.flow.povos.menu(interprete, mgr.context(interprete)).map(func(t): return t.id)
	ck.call("povos: e ensina os sinais", puxa.any(func(id): return str(id).begins_with("povo:sinais:")), [puxa, af(interprete), interprete.def.species])

# 5. ofensa e conquista: toda reação dos dados funciona com o gatilho dela e com quem é do povo
func reacoes() -> void:
	var quebradas := []
	var cegas := []
	for r in Relacoes.dados().reacoes:
		if r.has("chave"):
			continue
		sou("dude" if r.povo != "human" else "vultari", "")
		for id in mgr.npcs.keys():
			mgr.npcs[id].free()
		mgr.npcs = {}
		mgr.states = {}
		GameData.npc_states = {}
		GameData.world_log.clear()
		var vid := str(Relacoes.povo(r.povo).cidade)
		var alvo: NpcDef = mgr.living(vid if vid != "" else "tharion").filter(func(d): return Relacoes.canon(d.species) == r.povo and d.role == r.quando.get("role", d.role))[0]
		var em := centro(alvo.village)
		mgr.player.global_position = em + Vector2(30, 0)
		var n := mgr.force_spawn(alvo, em)
		n.direction = "right"
		var data := {"npc": alvo.id} if r.gatilho in ["talk", "helped", "asked_flux", "largou", "buy", "theft", "promise_broken", "ask", "noticia", "mostrou", "recuou"] else {}
		for k in r.quando:
			data[str(k).trim_suffix("_min").trim_suffix("_max")] = r.quando[k][0] if r.quando[k] is Array else r.quando[k]
		var antes := n.state.relation_to_player
		mgr.on_act(r.gatilho, data)
		var chaves := 0
		for c in Relacoes.reacoes(r.gatilho):
			if c.has("chave") and c.chave in Relacoes.temperamento(alvo.species).destrava:
				chaves += int(c.valor)
		var mudou := n.state.relation_to_player - antes - chaves
		mgr.on_act(r.gatilho, data)
		var noticia_ok: bool = r.vale == "pessoa" or GameData.world_log.any(func(ev): return ev.type in ["agradou", "ofendeu"] and ev.data.povo == r.povo and int(ev.data.valor) == int(r.valor))
		if mudou != int(r.valor) or n.state.relation_to_player != antes + chaves + int(r.valor) or not noticia_ok:
			quebradas.append([r.ponto, mudou, n.state.relation_to_player, noticia_ok])
		# a mesma coisa feita a um do mesmo povo que o jogador não é ofensa nem conquista
		sou(r.povo)
		var fica := n.state.relation_to_player
		n.state.flags.erase("reacoes")
		mgr.on_act(r.gatilho, data)
		if n.state.relation_to_player != fica:
			cegas.append(r.ponto)
	ck.call("povos: as %d ofensas e conquistas mudam a relação, uma vez por dia" % Relacoes.dados().reacoes.size(), quebradas.is_empty(), quebradas)
	ck.call("povos: entre iguais nada disso conta", cegas.is_empty(), cegas)

# 6. o que se fez a um povo chega aos outros e pesa em quem é dele ou irmão dele
func noticia() -> void:
	sou("dude", "brasa")
	dia(10)
	var viu := um("raiz")
	var longe := um("raiz", "farmer", 1)
	mgr.player.global_position = centro("raiz") + Vector2(30, 0)
	longe.visible = false                      # não estava lá
	var antes := af(longe)
	PlayerLog.add("arvore")
	ck.call("povos: árvore no chão ofende quem ouviu, e só quem ouviu", viu.state.relation_to_player < 0 and longe.state.relation_to_player == 0
		and perto_de(af(longe), antes), [viu.state.relation_to_player, af(longe), antes])
	dia(13)
	ck.call("povos: dias depois a notícia chegou, e quem não viu também esfria", af(longe) < antes, [antes, af(longe)])
	var irmao: String = Relacoes.dados().pares.filter(func(p): return p.para == "musgari" and p.valor >= Relacoes.dados().regras.pesos.irmao)[0].de
	ck.call("povos: povo irmão pesa metade, os outros nada", Relacoes._parentesco(irmao, "musgari") == 0.5 and Relacoes._parentesco("ignari", "musgari") == 0.0)
	var casa: Array = mgr.living("raiz").filter(func(d): return d.building != "" and mgr.living("raiz").any(func(o): return o != d and o.building == d.building))
	var mora: Array = mgr.living("raiz").filter(func(o): return o.building == casa[0].building)
	antes = Relacoes.afeicao(mgr, mora[1])
	mgr.state(mora[0].id).relation_to_player = 20
	ck.call("povos: amigo apresenta o amigo em casa", Relacoes.afeicao(mgr, mora[1]) > antes, [antes, Relacoes.afeicao(mgr, mora[1])])

func guardas(vid: String) -> Array:
	var l: Array = mgr.living(vid).filter(func(d): return d.role == "guard").slice(0, 3)
	var out := []
	for i in l.size():
		out.append(mgr.force_spawn(l[i], mgr.player.global_position + Vector2(40, i * 30)))
	return out

func passa(s: float) -> void:
	for i in int(s / NpcManager.TICK):
		mgr.rua.tick(NpcManager.TICK)

# 7. guarda: três avisos claros antes da escolta; ninguém ataca quem só entrou
func barra() -> void:
	sou("dude", "brasa")
	mgr.rua = Forasteiros.new(mgr)
	mgr.player.global_position = centro("drakthar")
	var gs := guardas("drakthar")
	var r := mgr.rua
	passa(1.0)
	ck.call("povos: em Drakthar o guarda barra e avisa na hora", r.modo == "barra" and int(r.registro("drakthar").n) == 1 and r.escolta.is_empty(), [r.modo, r.registro("drakthar")])
	passa(Relacoes.dados().regras.aviso_espera - 2.0)
	ck.call("povos: espera entre um aviso e outro", int(r.registro("drakthar").n) == 1)
	passa(Relacoes.dados().regras.aviso_espera * 1.5 + 2.0)
	ck.call("povos: são três avisos", int(r.registro("drakthar").n) == 3 and r.escolta.is_empty() and PlayerLog.recent(20, "avisado").size() > 0, r.registro("drakthar"))
	ck.call("povos: nenhum guarda ataca quem só entrou", gs.all(func(g): return g.fight_target == null and not mgr.player_hostile_to(g)))
	# recuar a tempo é conquista
	mgr.player.global_position = centro("drakthar") + Vector2(5000, 0)
	passa(0.5)
	ck.call("povos: sair depois do aviso fica anotado como recuo", PlayerLog.recent(5, "recuou").size() == 1 and r.modo == "")
	# quem é da casa: nem olhado
	for caso in [["dragon", ""], ["dude", "drakthar"]]:
		sou(caso[0], caso[1])
		mgr.rua = Forasteiros.new(mgr)
		mgr.player.global_position = centro("drakthar")
		guardas("drakthar")
		passa(90.0)
		ck.call("povos: quem é da cidade ou do povo dela nunca é barrado (%s)" % caso[0], mgr.rua.modo == "" and mgr.rua.escolta.is_empty())
	sou("dude", "brasa")
	mgr.rua = Forasteiros.new(mgr)
	mgr.player.global_position = centro("brisa")
	guardas("brisa")
	passa(120.0)
	var vigia := mgr.rua.seguindo()
	ck.call("povos: verdano segue, e nunca expulsa", mgr.rua.modo == "segue" and mgr.rua.escolta.is_empty() and GameData.world_log.all(func(e): return e.type != "expulso"), mgr.rua.modo)
	mgr.run_topic(vigia, mgr.flow.povos.menu(vigia, mgr.context(vigia))[0].id)
	passa(2.0)
	ck.call("povos: abrir a bolsa antes que peçam: ele deixa de andar atrás", mgr.rua.modo == "" and vigia.state.relation_to_player == 3, [mgr.rua.modo, vigia.state.relation_to_player])
	mgr.player.global_position = centro("tharion")
	guardas("tharion")
	passa(60.0)
	ck.call("povos: na capital ninguém é forasteiro para a guarda", mgr.rua.modo == "")

# 8. passados os avisos: dois guardas até o portão; ir junto é sair em paz, fugir é caçada
func escolta() -> void:
	sou("dude", "brasa")
	var r := mgr.rua
	for foge in [false, true]:
		GameData.world_flags.clear()
		mgr.rua = Forasteiros.new(mgr)
		r = mgr.rua
		mgr.player.global_position = centro("drakthar")
		var gs := guardas("drakthar")
		passa(1.0)
		r.registro("drakthar").n = 3
		passa(25.0)
		var portao: Vector2 = r._portao
		ck.call("povos: depois do terceiro aviso, dois guardas levam ao portão", r.escolta.size() == 2 and r.escolta.all(func(g): return g.escort_to.distance_to(portao) < 60.0)
			and portao in WorldPlaces.pontos("drakthar.gate") and mgr.hostile_village() == "", [r.escolta.size(), portao])
		for i in 10:
			for g in r.escolta:
				g._process(0.1)
		ck.call("povos: a rotina não tira a escolta do caminho do portão", r.escolta.all(func(g): return not g._path.is_empty() and g._path[-1].distance_to(portao) < 90.0),
			r.escolta.map(func(g): return g._path))
		passa(30.0)
		ck.call("povos: quem está ao lado dos guardas não foge, por mais volta que o caminho dê", r.escolta.size() == 2 and mgr.hostile_village() == "")
		if foge:
			mgr.player.global_position += Vector2(0, 500)
			passa(2.0)
			ck.call("povos: três segundos longe da escolta ainda não é fuga", mgr.hostile_village() == "")
			passa(2.0)
			ck.call("povos: fugir da escolta traz a caçada", mgr.hostile_village() == "drakthar" and r.escolta.is_empty() and NpcManager.rep_of("drakthar") < 0)
		else:
			mgr.player.global_position = portao
			passa(0.5)
			ck.call("povos: chegar ao portão encerra, sem briga e sem perder reputação", r.escolta.is_empty() and gs.all(func(g): return g.escort_to == Vector2.INF)
				and mgr.hostile_village() == "" and NpcManager.rep_of("drakthar") == 0 and r.registro("drakthar").fora)
			ck.call("povos: quem voltar hoje tem um aviso só", int(r.registro("drakthar").n) == 2)
	mgr.end_hostility()
	# parado: os guardas esperam, e a espera tem fim
	GameData.world_flags.clear()
	mgr.rua = Forasteiros.new(mgr)
	r = mgr.rua
	mgr.player.global_position = centro("drakthar")
	guardas("drakthar")
	passa(1.0)
	r.registro("drakthar").n = 3
	passa(25.0)
	for g in r.escolta:
		g.global_position = mgr.player.global_position + Vector2(VillagerNpc.ESCORT_WAIT_DIST + 10.0, 0)
	passa(Relacoes.dados().regras.aviso_espera - 2.0)
	ck.call("povos: os guardas esperam quem ficou parado", mgr.hostile_village() == "" and r.escolta.size() == 2)
	passa(3.0)
	ck.call("povos: não acompanhar a escolta também é fugir", mgr.hostile_village() == "drakthar")
	mgr.end_hostility()

# 9. presente, bolsa aberta e afeição desarmam o guarda
func passe() -> void:
	sou("dude", "brasa")
	mgr.rua = Forasteiros.new(mgr)
	mgr.player.global_position = centro("drakthar")
	var gs := guardas("drakthar")
	passa(1.0)
	mgr.player.collect_item(ItemConfig.ID.PEIXE_ASSADO, 1)
	var lugares: Array = mgr.rua._deixas.get("dragon", [])
	ck.call("povos: há onde deixar presente em cada portão", lugares.size() == WorldPlaces.pontos("drakthar.gate").size())
	mgr.player.global_position = lugares[0].global_position
	ck.call("povos: o lugar oferece a ação a quem tem o que deixar", lugares[0].can_interact(mgr.player))
	lugares[0].work_done(mgr.player)
	mgr.player.global_position = centro("drakthar")
	passa(120.0)
	ck.call("povos: presente no portão é passe livre naquele dia", mgr.rua.modo == "" and mgr.rua.escolta.is_empty() and not lugares[0].can_interact(mgr.player))
	dia(mgr.day_number() + 1)
	passa(1.0)
	ck.call("povos: no outro dia o guarda volta a avisar", mgr.rua.modo == "barra")
	for g in gs:
		g.state.relation_to_player = 25
	passa(1.0)
	ck.call("povos: guarda que aceita o jogador para de barrar e só segue", mgr.rua.modo == "segue", af(gs[0]))
	for g in gs:
		g.state.relation_to_player = 50
	passa(1.0)
	ck.call("povos: e quem gosta dele o deixa em paz", mgr.rua.modo == "", af(gs[0]))
	for l in lugares:
		l.free()

func _gente_de_missao() -> Array:
	var out := {}
	for q in QuestDB.all().values():
		for a in q.get("actors", {}).values():
			var quem: Array = [mgr.def_of(str(a.get("npc", "")))]
			if not a.has("npc") and str(a.get("role", "")) == "healer":      # papel: os curandeiros de toda vila
				for vid in mgr.villages:
					quem.append_array(mgr.living(vid).filter(func(x): return x.role == "healer"))
			for d in quem:
				if d and mgr.is_alive(d.id):
					out[d.id] = true
	return out.keys()

# 10. nenhuma relação bloqueia missão, julgamento, socorro
func missao() -> void:
	sou("dude", "brasa")
	# o que um conterrâneo pode perguntar das missões, o forasteiro malquisto também pode
	var falta := []
	var vistos := 0
	for id in _gente_de_missao():
		var d := mgr.def_of(id)
		var n := mgr.force_spawn(d, centro(d.village))
		n.state.trust = maxi(int(n.state.trust), 1)      # a missão do curandeiro pede um pouco de confiança, de qualquer povo
		sou(Relacoes.canon(d.species), d.village)
		var quer: Array = mgr.flow.missoes(n, mgr.context(n)).map(func(x): return x.id)
		sou("vultari" if d.species == "human" or d.species == "dude" else "dude")
		n.state.relation_to_player = -9
		var tem: Array = mgr.flow.menu(n).map(func(x): return x.id)
		vistos += quer.size()
		falta += quer.slice(0, 3).filter(func(x): return not x in tem).map(func(x): return [id, x])
	sou("dude", "brasa")
	ck.call("povos: missão aparece no menu de quem é de qualquer povo", falta.is_empty() and vistos > 10, [vistos, falta.slice(0, 4)])
	sou("vultari", "boreal")
	var lider := mgr.force_spawn(mgr.leader_of("brasa"), centro("brasa"))      # missão de teste (tests/missoes/t_defesa)
	var ctx := mgr.context(lider)
	ck.call("povos: defesa da vila começa com um forasteiro", mgr.flow.missoes(lider, ctx).any(func(t): return str(t.quest_id) == "t_defesa"),
		mgr.flow.missoes(lider, ctx).map(func(t): return t.id))
	sou("dude", "brasa")
	var sem := []
	for vid in mgr.villages:
		for d in mgr.living(vid).filter(func(x): return x.role in ["leader", "healer"]):
			var s := mgr.state(d.id)
			s.relation_to_player = -9
			var n := mgr.force_spawn(d, centro(vid))
			var c := mgr.context(n)
			if d.role == "leader" and c.fechado or not c.serve or not Relacoes.pode(c, "socorro") or not Relacoes.pode(c, "missao"):
				sem.append(d.id)
	ck.call("povos: líder e curandeiro atendem em toda cidade", sem.is_empty(), sem.slice(0, 5))
	# missão na cidade: ninguém põe para fora
	mgr.rua = Forasteiros.new(mgr)
	mgr.player.global_position = centro("drakthar")
	var gs := guardas("drakthar")
	var qid: String = QuestDB.all().keys()[0]
	GameData.quests[qid] = {"status": "active", "node": "", "actors": {"x": gs[0].def.id}}
	passa(100.0)
	ck.call("povos: com missão na cidade não há barreira nem escolta", mgr.quest_in("drakthar") and mgr.rua.modo == "" and mgr.rua.escolta.is_empty())

# o lado de cada povo, a verdade que quase ninguém conta e o que ela muda em quem a ouve
func verdades() -> void:
	sou("vultari", "boreal")
	var rib := um("mare")
	rib.state.relation_to_player = 25
	var ouvidos := []
	for i in 8:
		var l: Array = mgr.flow.povos.lado(rib, mgr.context(rib))
		if l.is_empty():
			break
		var r := mgr.run_topic(rib, l[0].id)
		ouvidos.append(r.text)
		for id in r.next:
			mgr.run_topic(rib, id)
	ck.call("povos: quem gosta do jogador conta cada história do povo dele, uma vez", ouvidos.size() == Relacoes.dados().acontecimentos.values().filter(func(e): return e.lados.has("ribeirino")).size()
		and not "" in ouvidos, ouvidos.size())
	ck.call("povos: e a verdade que quase ninguém conta", Relacoes.tem_prova("bandeira_vermelha"))
	var h := um("brasa")
	var t: Array = mgr.flow.povos.menu(h, mgr.context(h))
	ck.call("povos: a verdade pode ser levada a quem só conhece um lado", not t.is_empty() and t[0].id == "povo:verdade:bandeira_vermelha", t)
	var antes := af(h)
	mgr.run_topic(h, "povo:verdade:bandeira_vermelha")
	ck.call("povos: quem não deve nada ao jogador não ouve", perto_de(af(h), antes) and h.state.flags.get("provas", []).is_empty())
	h.state.relation_to_player = 5
	antes = af(h)
	mgr.run_topic(h, "povo:verdade:bandeira_vermelha")
	ck.call("povos: depois de ajudado, ouve, e muda de opinião", perto_de(af(h), antes + 20.0), [antes, af(h)])
	var an := um("nerath")
	an.state.relation_to_player = 40
	var l2: Array = mgr.flow.povos.lado(an, mgr.context(an))
	while not l2.is_empty():
		mgr.run_topic(an, l2[0].id)
		l2 = mgr.flow.povos.lado(an, mgr.context(an))
	ck.call("povos: dois lados da mesma história vão para o diário", Relacoes.lados_ouvidos().get("noite_agua", []).size() >= 2, Relacoes.lados_ouvidos())
	var br: NpcDef = mgr.living("tharion").filter(func(d): return d.species == "brennan")[0]
	var viaja := mgr.force_spawn(br, centro("tharion"))
	WorldMemory.record("helped", {"npc": h.def.id}, centro("brasa"), mgr.day_number(), 9.0, [h.def.id])
	var n: Array = mgr.flow.povos.menu(viaja, mgr.context(viaja))
	ck.call("povos: brennan quer notícia de outra cidade", not n.is_empty() and n[0].id == "povo:noticia:brasa", n)
	antes = af(viaja)
	mgr.run_topic(viaja, "povo:noticia:brasa")
	ck.call("povos: e gosta de quem traz", af(viaja) > antes)

# 11. renascer troca o olhar; save sem nada disso abre com a relação certa
func outra_vida() -> void:
	sou("vultari", "boreal")
	var n := um("brasa")
	n.state.relation_to_player = 20
	n.state.flags["provas"] = ["bandeira_vermelha"]
	PlayerLog.add("sinais", {"id": "pedrino"})
	PlayerLog.add("prova", {"id": "bandeira_vermelha"})
	mgr.rua.registro("brasa").passe = mgr.day_number()
	var antes := af(n)
	Rebirth.renasce(mgr)
	sou("human", "brasa")
	ck.call("povos: renascer muda o olhar na hora", antes < 25.0 and perto_de(af(n), 25.0) and not GameData.world_flags.has("avisos"), [antes, af(n)])
	ck.call("povos: os sinais ficam na memória, a prova não", PlayerLog.has_tag("sinais:pedrino") and not Relacoes.tem_prova("bandeira_vermelha"))
	# estado de save antigo: sem flags novas
	sou("dude", "brasa")
	mgr.states.clear()
	var velho := NpcState.new()
	velho.npc_id = n.def.id
	velho.relation_to_player = 7
	var d := velho.to_dict()
	d.flags = {"customer_day": 3}
	GameData.npc_states = {n.def.id: d}
	ck.call("povos: save antigo abre com a relação que tinha", perto_de(af(n), 39.0) and mgr.context(n).serve and not mgr.context(n).fechado, af(n))

# 12. dois NPCs: quem gosta mais fala primeiro, quem odeia se afasta calado, quem não fala só se vira
func encontros() -> void:
	sou("dude", "brasa")
	var em := centro("tharion")
	mgr.player.global_position = em
	var de := func(e): return mgr.living("tharion").filter(func(d): return Relacoes.canon(d.species) == e)[0]
	var poe := func(a: String, b: String) -> Array:
		var par := [mgr.force_spawn(de.call(a), em + Vector2(-20, 0)), mgr.force_spawn(de.call(b), em + Vector2(20, 0))]
		for n in par:
			n.bubble.hide_now()
			n._path = PackedVector2Array()
		mgr.rua._saudou.clear()
		mgr.rua.encontra(par[0], par[1])
		return par
	var p: Array = poe.call("human", "vultari")
	ck.call("povos: humano e vultari se cruzam, e o que gosta mais responde primeiro", p[1].bubble.showing() != p[0].bubble.showing(), [p[0].bubble.showing(), p[1].bubble.showing()])
	p = poe.call("pedrino", "human")
	ck.call("povos: pedrino não fala com palavras", not p[0].bubble.showing())
	var h: NpcDef = de.call("human")
	var v: NpcDef = de.call("vultari")
	var antes := Relacoes.entre(mgr, h, v)
	mgr.state(h.id).flags["provas"] = ["bandeira_vermelha"]
	ck.call("povos: a verdade contada muda como o humano trata o vultari", Relacoes.entre(mgr, h, v) == antes + 20.0, [antes, Relacoes.entre(mgr, h, v)])
