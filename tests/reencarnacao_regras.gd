extends "res://tests/povos_regras.gd"
# Morrer e renascer no ??? (docs/systems/REENCARNACAO.md): o que fica gravado, com quem ficam as
# coisas, quem sabe e como responde. Chamado pelo smoke; sozinho:
#   ARQ=reencarnacao_regras SO=heranca godot ... res://tests/Regras.tscn -- --saves-dir=<pasta>
# A tela, a roleta e fechar no meio: tests/Reencarnar.tscn

const ESPADA := ItemConfig.ID.IRON_SWORD
const LIVRO := ItemConfig.ID.GRIMORIO_AGUA
const FLOR := ItemConfig.ID.FLOR_BRASA
const MADEIRA := ItemConfig.ID.WOOD

func regras() -> Array:
	return [regra, morte, tres_vidas, missoes, conversa, devolver, herdeiro_morto, vozes, covas].filter(func(f): return OS.get_environment("SO") in ["", str(f.get_method())])

func roda() -> void:
	var d := GameData.to_dict().duplicate(true)
	var pl: Player = mgr.player
	var era := [pl.inventory, pl.equip, pl.money, GameData.current_slot]
	GameData.current_slot = -1
	pl.inventory = {}
	pl.equip = {}
	super()
	pl.inventory = era[0]
	pl.equip = era[1]
	pl.money = era[2]
	GameData.current_slot = era[3]
	for k in ["name", "outfit", "look", "level", "xp", "element"]:
		GameData.set("player_" + k, d[k])
	GameData.death_rule = d.death_rule
	GameData.between_lives = d.between_lives

# Cai aqui com esta bolsa; devolve a vida que acabou
func cai(bolsa: Dictionary, onde: Vector2, nome := "Tobias") -> Dictionary:
	mgr.player.inventory = bolsa.duplicate()
	mgr.player.global_position = onde
	GameData.player_name = nome
	GameData.death_rule = "renasce"
	Rebirth.morre(mgr)
	GameData.between_lives = {}
	return Rebirth.vidas()[-1]

func volta_do_save() -> void:
	for id in mgr.states:
		mgr.commit(mgr.states[id])
	for k in CAMPOS:
		var v = GameData.get(k)
		if v is Dictionary or v is Array:
			GameData.set(k, JSON.parse_string(JSON.stringify(v)))
	mgr.states = {}
	for n in mgr.npcs.values():
		n.state = mgr.state(n.def.id)

func coisa(item: int) -> Dictionary:
	var l := Heranca.todas().filter(func(e): return int(e.item) == item)
	return {} if l.is_empty() else l[-1]

# O modo decide, e o save guarda; quem já existia não morre de vez
func regra() -> void:
	ck.call("morrer: o ??? renasce e o Arcade volta, por dado", VillageConfig.morte("misterio") == "renasce" and VillageConfig.morte("arcade") == "volta")
	var antes := GameData.to_dict().duplicate(true)
	for caso in [["save sem modo", {}, false], ["save antigo carimbado como ???", {"mode": "misterio"}, false],
			["Arcade", {"mode": "arcade", "death_rule": "volta"}, false], ["??? novo", {"mode": "misterio", "death_rule": "renasce"}, true]]:
		var d: Dictionary = JSON.parse_string(JSON.stringify(antes))
		for k in ["mode", "death_rule", "between_lives"]:
			d.erase(k)
		GameData.apply_dict(d.merged(caso[1]))
		ck.call("morrer: %s %s" % [caso[0], "é de vez" if caso[2] else "volta como hoje"], Rebirth.definitiva() == caso[2] and GameData.between_lives.is_empty())
	GameData.apply_dict(JSON.parse_string(JSON.stringify(antes)))

# Tudo o que a queda grava
func morte() -> void:
	sou("dude", "brasa")
	dia(10)
	var viu := um("brasa")
	viu.state.relation_to_player = 20
	viu.state.talk_days = 4
	viu.state.trust = 40
	for i in 3:
		PlayerLog.add("helped", {"npc": viu.def.id})
	GameData.knows["luz_mina_velha"] = {"day": 9, "from": viu.def.id, "vida": 1}
	GameData.world_flags["pardoned_brasa"] = true
	var v := cai({ESPADA: 1, LIVRO: 1, MADEIRA: 5, 15: 2}, viu.global_position + Vector2(20, 0))
	ck.call("morrer: o perdão que ele teve não é do próximo", not GameData.world_flags.has("pardoned_brasa"))
	ck.call("morrer: a vida fica escrita", v.nome == "Tobias" and v.dias == 11 and v.vila == "brasa" and v.marcos[0].contains("3 promessas") and v.feito != "", v)
	ck.call("morrer: é outra vida, e ninguém o reconhece", GameData.life == 2 and viu.state.relation_to_player == 0 and viu.state.trust == 0 and viu.state.talk_days == 0)
	ck.call("morrer: mas a pessoa guarda quem ele foi", int(viu.state.flags.conheceu["1"].rel) == 20, viu.state.flags.conheceu)
	ck.call("morrer: o que ele sabe fica", GameData.knows.has("luz_mina_velha"))
	var ev := fato("vida_acabou")
	ck.call("morrer: a notícia sai de quem viu, e não é feito de ninguém", viu.def.id in ev.w and not WorldMemory.about_player(ev) and str(ev.data.get("reason", "")) == "", ev)
	var l := Heranca.todas()
	ck.call("morrer: cada coisa tem dono ou sumiu", l.size() == 4 and l.all(func(e): return e.dono == "" or mgr.is_alive(e.dono)), l)
	var com := l.filter(func(e): return e.dono != "")
	ck.call("morrer: a testemunha é a primeira a ficar com algo", com.is_empty() or com[0].dono == viu.def.id, com)
	var herdou := GameData.world_log.filter(func(e): return e.type == "herdou")
	ck.call("morrer: um aviso por herdeiro, e nada disso no diário", herdou.size() == com.map(func(e): return e.dono).reduce(func(a, x): return a if x in a else a + [x], []).size()
		and PlayerLog.count("herdou") == 0.0 and PlayerLog.count("vida_acabou") == 1.0)
	# longe de todos: acham depois, e quem herda é da vila mais perto
	mgr.npcs = {}
	dia(11)
	var mato := centro("brasa") + Vector2(0, -5200)
	v = cai({ESPADA: 1}, mato, "Rosa")
	ev = fato("vida_acabou")
	var chefe: NpcDef = mgr.living(v.vila).filter(func(d): return not d.id in ev.w and not WorldMemory.is_seer(d))[0]
	ck.call("morrer no mato: dão com ele horas depois, na vila mais perto", ev.data.get("reason") == "achado" and v.vila == WorldMemory.nearest_village(mato)
		and not WorldMemory.knows(chefe, ev, mgr.abs_hour() + 1.0) and WorldMemory.knows(chefe, ev, mgr.abs_hour() + 60.0), [v.vila, ev.data])
	ck.call("morrer: vida curta também tem o que dizer", v.dias == 12 and v.marcos.size() > 0, [v.dias, v.marcos])

func fato(tipo: String) -> Dictionary:
	var l := GameData.world_log.filter(func(e): return e.type == tipo)
	return {} if l.is_empty() else l[-1]

func tres_vidas() -> void:
	sou("dude", "brasa")
	dia(3)
	var amigo := um("brasa")
	var nomes := ["Tobias", "Rosa", "Davi"]
	for i in 3:
		amigo.state.relation_to_player = 15 + i
		amigo.state.talk_days = 3
		cai({ESPADA: 1, LIVRO: 1, MADEIRA: 2}, amigo.global_position + Vector2(20, 0), nomes[i])
		GameData.between_lives = {"nasce": VillageConfig.nascimento("salino", "porto_sal")}
		Rebirth.nasce(["Rosa", "Davi", "Lia"][i], {})
		volta_do_save()
		amigo.state = mgr.state(amigo.def.id)
		dia(6 + i * 3)
	var vs := Rebirth.vidas()
	ck.call("três vidas: três nomes, três covas diferentes", vs.map(func(v): return v.nome) == nomes and GameData.life == 4
		and vs.all(func(v): return v.has("cova")) and str(vs[0].cova) != str(vs[1].cova) and str(vs[1].cova) != str(vs[2].cova), vs.map(func(v): return v.get("cova")))
	ck.call("três vidas: os dias são só os de cada uma", vs.map(func(v): return int(v.dias)) == [4, 4, 4], vs.map(func(v): return v.dias))
	ck.call("três vidas: a mesma pessoa conheceu as três", amigo.state.flags.conheceu.size() == 3 and int(amigo.state.flags.conheceu["2"].rel) == 16, amigo.state.flags.conheceu)
	ck.call("três vidas: o corpo é o sorteado, no nível 1, na cidade dele", GameData.player_species == "salino" and GameData.player_village == "porto_sal" and GameData.player_level == 1
		and GameData.player_inventory == {15: 3} and WorldMemory.place_at(Vector2(GameData.player_x, GameData.player_y)).id == "porto_sal")
	var t := Tumulo.new()
	t.mgr = mgr
	t.cruz = true
	t.position = Vector2(vs[1].cova[0], vs[1].cova[1])
	mgr.world.work_spots.add_child(t)
	ck.call("três vidas: cada cruz com o nome certo, também depois de carregar", t.inscricao().contains("Rosa"), t.inscricao())
	t.free()
	var falou := mgr.flow.heranca.materia(amigo, mgr.context(amigo))
	ck.call("três vidas: o amigo fala da última", falou.text.contains("Davi") and falou.tipo == "luto", falou)
	ck.call("três vidas: e uma vez só", mgr.flow.heranca.materia(amigo, mgr.context(amigo)).is_empty())

# Nenhuma missão fica presa a quem morreu, em nó nenhum; o que ela pede nunca some
func missoes() -> void:
	sou("dude", "brasa")
	var presas := []
	for qid in QuestDB.all():
		for no in QuestDB.get_quest(qid).nodes:
			GameData.quests = {qid: {"status": "active", "node": no, "actors": {}, "vars": {}}}
			Rebirth._missoes()
			if QuestRules.status(qid) != ("failed" if qid in Heranca.dados().missoes_fecham else "none"):
				presas.append([qid, no])
	ck.call("missão: em nenhum nó ela fica presa a quem morreu", presas.is_empty(), presas.slice(0, 4))
	GameData.quests = {"rio_brasa": {"status": "done", "node": "x", "actors": {}}}
	Rebirth._missoes()
	ck.call("missão: concluída continua concluída", QuestRules.status("rio_brasa") == "done")
	GameData.quests = {}
	# conversa que ensina: o que outra vida ouviu não a fecha
	GameData.knows["passagem_mina_rio"] = {"day": 1, "from": "", "vida": 1}
	GameData.life = 1
	var env := {"knows": GameData.knows}
	var antes := DialogueRules.check({"not_knows": ["passagem_mina_rio"]}, env)
	GameData.life = 2
	ck.call("missão: conversa que ensina abre de novo em outra vida, e o que ele sabe continua valendo",
		not antes and DialogueRules.check({"not_knows": ["passagem_mina_rio"]}, env) and DialogueRules.check({"knows": ["passagem_mina_rio"]}, env))
	GameData.life = 1
	var pede: Array = Heranca.de_missao().keys()
	var sumiu := []
	for i in 40:
		GameData.life = i + 1
		GameData.world_flags["heranca"] = []
		mgr.player.inventory = {pede[0]: 1, ESPADA: 1, MADEIRA: 3, 15: 2}
		Heranca.reparte(mgr, "brasa", centro(), [])
		sumiu.append_array(Heranca.todas().filter(func(e): return e.missao and e.dono == ""))
	ck.call("missão: o item dela nunca some (%d itens de missão, 40 mortes)" % pede.size(), pede.size() > 0 and sumiu.is_empty(), sumiu.slice(0, 2))
	# a vila inteira morta: ainda assim ele não some
	for d in mgr.living("areal"):
		mgr.state(d.id).alive = false
	GameData.world_flags["heranca"] = []
	mgr.player.inventory = {pede[0]: 1}
	Heranca.reparte(mgr, "areal", centro("areal"), [])
	ck.call("missão: o item dela não some nem com a vila toda morta", mgr.living("areal").is_empty() and mgr.is_alive(str(Heranca.todas()[0].dono)), Heranca.todas())
	var some := 0
	var comum: int = ShopConfig.VALUE.keys().filter(func(i): return not i in pede and Heranca._tipo(i) == "comum")[0]
	for i in 200:
		GameData.life = i + 1
		GameData.world_flags["heranca"] = []
		mgr.player.inventory = {comum: 1}
		Heranca.reparte(mgr, "brasa", centro(), [])
		some += int(Heranca.todas()[0].dono == "")
	ck.call("coisa comum: parte some para sempre", some > 80 and some < 160, some)

# Quem sabe diz, quem não sabe diz que não sabe
func conversa() -> void:
	sou("dude", "brasa")
	dia(10)
	var viu := um("brasa")
	var longe := um("mare")
	cai({ESPADA: 1}, viu.global_position + Vector2(20, 0))
	sou("dude", "brasa")
	var e := coisa(ESPADA)
	e.dono = viu.def.id
	GameData.world_log = GameData.world_log.filter(func(x): return x.type != "herdou")
	Heranca.anuncia(mgr, viu.def, [ESPADA], 1, [])
	var viz := um("brasa", "farmer", 1)
	var h: DialogueHeranca = mgr.flow.heranca
	var pergunta := func(n: VillagerNpc) -> Array: return h.menu(n, mgr.context(n), {}, true)
	ck.call("paradeiro: dá para perguntar na cidade onde ele morreu, e em outra não", pergunta.call(viz).size() == 1 and pergunta.call(longe).is_empty())
	var r := mgr.run_topic(viz, pergunta.call(viz)[0].id)
	ck.call("paradeiro: o vizinho que ainda não soube diz que não sabe", r.text == str(h._voz(viz).nao_sabe), r.text)
	ck.call("paradeiro: e hoje não se pergunta a ele de novo", pergunta.call(viz).is_empty())
	dia(16)
	r = mgr.run_topic(viz, pergunta.call(viz)[0].id)
	ck.call("paradeiro: dias depois a notícia chegou, e ele diz o nome", r.text.contains(viu.def.display_name) and e.sei == viu.def.id, r.text)
	PlayerLog.add("npc_said", {"npc": viz.def.id, "text": r.text})
	ck.call("paradeiro: o nome abre a pergunta de sempre, onde ela está", mgr.knows_name(viu.def.id))
	ck.call("paradeiro: com os outros o assunto acabou", pergunta.call(um("brasa", "farmer", 2)).is_empty())
	var q: Array = pergunta.call(viu)
	ck.call("paradeiro: com quem está com ele, não", q.size() == 1 and q[0].label.contains("espada de ferro"), q)
	r = mgr.run_topic(viu, q[0].id)
	ck.call("paradeiro: ele confirma, e há o que responder", r.text.contains("spada de ferro") and mgr.options_for(viu, r.next, {}).size() >= 2, r)
	# o que sumiu, quem achou o corpo sabe
	e.dono = ""
	e.sei = ""
	fato("vida_acabou").data.faltou = [ESPADA]
	WorldMemory.forget_views()
	r = mgr.run_topic(viu, "heranca:onde:1:%d" % ESPADA)
	ck.call("paradeiro: o que sumiu, sumiu, e ele não procura mais", e.sei == "?" and pergunta.call(viu).is_empty(), r.text)

# Pedir, comprar, trocar e provar: a relação de agora decide
func devolver() -> void:
	sou("dude", "brasa")
	dia(10)
	var n := um("limoeiro")
	n.state.relation_to_player = 20
	n.state.talk_days = 3
	var h: DialogueHeranca = mgr.flow.heranca
	var faz := func(q: String) -> Dictionary:
		GameData.world_flags["heranca"] = [{"item": ESPADA, "qtd": 1, "vida": 1, "nome": "Tobias", "vila": "limoeiro", "dono": n.def.id, "missao": false, "sei": ""}]
		var r := mgr.run_topic(n, "heranca:onde:1:%d" % ESPADA) if q == "" else {}
		if q != "":
			h.responde(n, mgr.context(n), "heranca:onde:1:%d" % ESPADA)
			r = h.responde(n, mgr.context(n), "heranca:%s" % q)
		return r
	cai({}, n.global_position)
	sou("vultari", "boreal")
	mgr.player.inventory = {}
	mgr.player.money = 0
	h.menu(n, mgr.context(n), {}, true)
	n.state.relation_to_player = -5
	var r: Dictionary = faz.call("pedir:1:%d" % ESPADA)
	ck.call("devolver: a estranho ele não dá", mgr.player.item_count(ESPADA) == 0 and r.text != "" and not r.next.is_empty(), r)
	r = faz.call("comprar:1:%d" % ESPADA)
	ck.call("devolver: sem moeda, nada, e a legenda diz quanto falta", mgr.player.item_count(ESPADA) == 0 and r.gesto.contains("Faltam"), r)
	mgr.player.money = 500
	var preco := h._preco(n, coisa(ESPADA))
	faz.call("comprar:1:%d" % ESPADA)
	ck.call("devolver: comprar cobra o preço da relação", mgr.player.item_count(ESPADA) == 1 and mgr.player.money == 500 - preco and coisa(ESPADA).is_empty()
		and preco >= ShopConfig.VALUE[ESPADA], [preco, mgr.player.money])
	mgr.player.inventory = {LIVRO: 1, ItemConfig.ID.IRON_HELMET: 1, ItemConfig.ID.IRON_SHIELD: 1}
	faz.call("onde:1:%d" % ESPADA)
	ck.call("devolver: troca pelo mais barato que vale o mesmo", h._oferta(coisa(ESPADA)) == ItemConfig.ID.IRON_SHIELD, h._oferta(coisa(ESPADA)))
	r = faz.call("trocar:1:%d:%d" % [ESPADA, ItemConfig.ID.IRON_SHIELD])
	ck.call("devolver: trocar leva um e traz o outro", mgr.player.item_count(ESPADA) == 1 and mgr.player.item_count(ItemConfig.ID.IRON_SHIELD) == 0, mgr.player.inventory)
	mgr.player.inventory = {}
	r = faz.call("provar:1:%d" % ESPADA)
	ck.call("devolver: quem gostava do morto entrega a quem sabe o segredo, e estranha", mgr.player.item_count(ESPADA) == 1 and not fato("estranhou").is_empty(), r.text)
	mgr.player.inventory = {}
	n.state.flags.conheceu["1"].rel = 2
	r = faz.call("provar:1:%d" % ESPADA)
	ck.call("devolver: quem mal o conhecia, não", mgr.player.item_count(ESPADA) == 0)
	n.state.relation_to_player = 40
	faz.call("pedir:1:%d" % ESPADA)
	ck.call("devolver: a amigo ele dá", mgr.player.item_count(ESPADA) == 1 and not fato("recuperou").is_empty() and PlayerLog.count("recuperou") >= 1.0)
	# item de missão: até de quem não fala com forasteiro
	n = um("drakthar")
	n.state.relation_to_player = -30
	mgr.player.inventory = {}
	GameData.world_flags["heranca"] = [{"item": FLOR, "qtd": 2, "vida": 1, "nome": "Tobias", "vila": "drakthar", "dono": n.def.id, "missao": true, "sei": ""}]
	var q := h.menu(n, mgr.context(n), {}, false)
	h.responde(n, mgr.context(n), "heranca:pedir:1:%d" % FLOR)
	ck.call("devolver: o de missão, qualquer um dá, e tudo o que havia", q.size() == 1 and mgr.player.item_count(FLOR) == 2)
	# pela conversa inteira, em toda cidade e com o pior forasteiro: nenhum povo o deixa preso
	var presos := []
	for vid in GameData.world_manifest().villages:
		var d: NpcDef = Heranca.herdeiros(mgr, vid, centro(vid), [])[0]
		for quem in ["dude", "vultari", "dragon"]:
			sou(quem, "boreal")
			mgr.player.global_position = centro(vid) + Vector2(30, 0)
			n = mgr.force_spawn(d, centro(vid))
			n.state.relation_to_player = -30
			n.state.asked = {}
			mgr.player.inventory = {}
			GameData.world_flags["heranca"] = [{"item": FLOR, "qtd": 1, "vida": 1, "nome": "Tobias", "vila": vid, "dono": d.id, "missao": true, "sei": ""}]
			mgr.flow.abre(n)
			var op: Array = mgr.flow.menu(n).filter(func(t): return str(t.get("id", "")).begins_with("heranca:onde"))
			if not op.is_empty():
				r = mgr.run_topic(n, op[0].id)
				op = mgr.options_for(n, r.next, {}).filter(func(t): return t is Dictionary and str(t.get("id", "")).begins_with("heranca:pedir"))
				if not op.is_empty():
					mgr.run_topic(n, op[0].id)
			if mgr.player.item_count(FLOR) != 1:
				presos.append([vid, d.species, quem])
			n.free()
			mgr.npcs.erase(d.id)
	ck.call("devolver: o de missão volta pela conversa em toda cidade, mesmo a quem é malvisto", presos.is_empty(), presos)

# Quem guardava morre: vai para a gente dele, e isso também vira notícia
func herdeiro_morto() -> void:
	sou("dude", "brasa")
	dia(10)
	var n := um("brasa")
	cai({FLOR: 1}, n.global_position)
	var e := coisa(FLOR)
	e.dono = n.def.id
	mgr.die(n.def.id, "world")
	mgr.new_day(11)
	ck.call("herdeiro morto: passa para alguém vivo", e.dono != n.def.id and mgr.is_alive(e.dono) and str(fato("herdou").data.npc) == e.dono, e)
	volta_do_save()
	ck.call("herança: volta igual do save", coisa(FLOR).dono == e.dono)

# Toda fala de todo povo cabe, sem buraco
func vozes() -> void:
	var t := DialogueHeranca.textos()
	var ruins := []
	var vistas := {}
	var c := {"nome": "Tobias", "item": "machado de lenhador", "Item": "Machado de lenhador", "dono": "Osvaldo do Cais", "feito": "terminava o que começava"}
	for p in Relacoes.dados().povos:
		for k in ["amigo", "ouviu", "feito", "tem", "sabe", "sumiu", "nao_sabe", "da", "nao", "prova"]:
			var v = t.povos.get(p, {}).get(k, "")
			for s in (v if v is Array else [v]):
				var x: String = s.format(c)
				if x == "" or x.contains("{") or x.length() > 95 or vistas.has(s):
					ruins.append([p, k, x])
				vistas[s] = true
	ck.call("vozes: os 25 povos têm cada fala, curta e só sua (%d)" % vistas.size(), ruins.is_empty(), ruins)

# Uma cova possível em cada cidade: chão livre, fora da rua
func covas() -> void:
	var sem := []
	var t0 := Time.get_ticks_msec()
	for vid in GameData.world_manifest().villages:
		for lado in [Vector2.ZERO, Vector2(4000, -600)]:
			if not Rebirth.cova(mgr, vid, centro(vid) + lado).is_finite():
				sem.append([vid, lado])
	ck.call("cova: há lugar em toda cidade", sem.is_empty(), [sem, "%d ms cada" % ((Time.get_ticks_msec() - t0) / 42)])
