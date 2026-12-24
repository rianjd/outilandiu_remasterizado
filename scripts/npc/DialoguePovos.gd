extends RefCounted
class_name DialoguePovos
# O que se conversa por causa da relação entre os povos: presente, sinais, a verdade que muda
# uma opinião, o lado de cada povo, notícia de longe, mostrar a bolsa. As falas estão em
# conversa.json ("povos"); quem gosta do quê e quem sabe o quê, em data/world/relacoes.json.
# Cada escolha é um gatilho (PlayerLog) que as reações escutam: NpcManager.on_act.

var fluxo                          # DialogueFlow (sem tipo: um usa o outro)
var mgr: NpcManager
var textos: Dictionary

func _init(fl) -> void:
	fluxo = fl
	mgr = fl.mgr
	textos = fl.textos.povos

func _fala(npc: VillagerNpc, lista: Array, mais := {}) -> String:
	return str(fluxo.escolhe(DialogueFlow._variantes(lista), mgr.context(npc).merged(mais, true), npc).get("text", ""))

# Quem não fala responde com um gesto, na legenda ("" = fala normalmente)
func gesto(npc: VillagerNpc, ctx: Dictionary, qual: String, mais := {}) -> String:
	return _fala(npc, textos.gestos[Relacoes.temperamento(npc.def.species).fala][qual], mais) if ctx.fechado else ""

# Pediu desconto na banca: a resposta vale para este item até o fim do dia
func pechincha(npc: VillagerNpc, item: int) -> String:
	var x := Relacoes.pechincha(mgr, npc.def)
	var ctx := mgr.context(npc)
	var de := {"como": x.r.id, "motivo": x.motivo}
	var fl: Dictionary = npc.state.flags
	if int(fl.get("pechincha", {}).get("dia", -1)) != int(ctx.today):
		fl["pechincha"] = {"dia": int(ctx.today), "itens": {}}
	var preco := maxi(1, roundi(Relacoes.preco(mgr, npc.def, item, true) * float(x.r.preco)))
	fl.pechincha.itens[str(item)] = {"como": x.r.id, "preco": preco}
	var t := gesto(npc, ctx, "pechincha", de)
	t = (t if t != "" else mgr.fala(npc, _fala(npc, textos.pechincha[x.r.id], de))).format({"preco": "%d moeda%s" % [preco, "" if preco == 1 else "s"]})
	npc.state.relation_to_player += int(x.r.relacao)
	npc.reage(str(x.r.get("gesto", "")), mgr.player.global_position)
	mgr.commit(npc.state)
	PlayerLog.add("pechinchou", {"npc": npc.def.id, "village": npc.def.village, "item": item, "como": x.r.id, "mestre": x.mestre})
	return t[0].to_upper() + t.substr(1)

# ─── O que o jogador pode puxar ──────────────────────────────────────────────

func _topico(id: String, fala: String, mais := {}) -> Dictionary:
	return mgr.topics().add({"id": "povo:" + id, "fio": "povo:" + id, "label": fala, "repeatable": true, "sobre": ["povos"]}.merged(mais))

# Um de cada vez, o mais útil primeiro
func menu(npc: VillagerNpc, ctx: Dictionary) -> Array:
	for f in [_agua, _numero, _presente, _bolsa, _muda, _verdade, _sinais, _noticia]:
		var t: Dictionary = f.call(npc, ctx)
		if not t.is_empty() and npc.state.asked_today_n(str(t.id), int(ctx.today)) == 0:
			return [t]
	return []

# O viajante parado na estrada (Estrada): pede, e o jogador dá ou diz que não tem
func sede(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	if not mgr.estrada.com_sede(npc) or bool(npc.state.flags.get("sede_dita", false)):
		return {}
	npc.state.flags["sede_dita"] = true
	return {"text": _fala(npc, textos.sede.pede), "next": [_agua(npc, ctx).id], "tipo": "pergunta_agua", "sobre": ["estrada"]}

func _agua(npc: VillagerNpc, _ctx: Dictionary) -> Dictionary:
	if not mgr.estrada.com_sede(npc):
		return {}
	return _topico("agua:da" if mgr.player.item_count(ItemConfig.ID.CANECA_AGUA) > 0 else "agua:nao",
		textos.sede["da" if mgr.player.item_count(ItemConfig.ID.CANECA_AGUA) > 0 else "nao"].fala)

# Uma data do calendário: metade das pessoas comenta na véspera, a outra metade no dia
func data(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	var hoje := Calendario.data(int(ctx.today))
	var amanha := Calendario.data(int(ctx.today) + 1)
	var x := amanha if hoje.is_empty() else hoje
	var quando := "vespera" if hoje.is_empty() else "hoje"
	var marca := "%s:%s:%d" % [x.get("id", ""), quando, int(ctx.today)]
	if not Calendario.guarda(x, npc.def) or bool(ctx.talked_today) or npc.state.flags.get("data_dita", "") == marca \
			or int(absi(hash(npc.def.id)) % 2 == 0) != int(hoje.is_empty()):
		return {}
	npc.state.flags["data_dita"] = marca
	return {"text": _fala(npc, x[quando]), "next": [] if hoje.is_empty() else [_numero(npc, ctx).id], "tipo": "luto", "sobre": [x.acontecimento]}

func _numero(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	var x := Calendario.data(int(ctx.today))
	return _topico("numero:" + x.id, x.pergunta) if Calendario.guarda(x, npc.def) and not ctx.fechado else {}

# Uma vez por dia por pessoa, só o que o povo dela gosta
func _presente(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	if int(npc.state.flags.get("presente_dia", -1)) == int(ctx.today) or not ctx.forasteiro:
		return {}
	var it := aceita(npc.def.species)
	return {} if it < 0 else _topico("presente", textos.presente.fala.format({"item": ItemConfig.item_name(it)}))

# O que o jogador tem na mochila que este povo aceita (-1 = nada)
func aceita(especie: String) -> int:
	for it in Relacoes.povo(especie).get("presente", []):
		if mgr.player.item_count(int(it)) > 0:
			return int(it)
	return -1

func _bolsa(npc: VillagerNpc, _ctx: Dictionary) -> Dictionary:
	return _topico("mostrou", textos.mostrou.fala) if mgr.rua.seguindo() == npc else {}

func _verdade(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	for p in Relacoes.dados().provas:
		if ctx.do_povo in p.aos_olhos_de and Relacoes.tem_prova(p.id) and not p.id in npc.state.flags.get("provas", []) and not ctx.fechado:
			return _topico("verdade:" + p.id, textos.verdade.fala.format({"povo": Relacoes.povo(p.melhora).nome}), {"say": p.texto})
	return {}

# Pedir a quem pode que a verdade entre no mundo (relacoes.json "mudancas")
func _muda(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	for m in Relacoes.dados().mudancas:
		if ctx.do_povo == m.povo and npc.def.village == m.vila and npc.def.role in m.oficios and not ctx.fechado and Relacoes.tem_prova(m.prova) and not Relacoes.mudou(m.id):
			return _topico("muda:" + m.id, textos.muda[m.id].fala)
	return {}

# O que falta para a pessoa aceitar: "confirma", "confianca" ou "" (aceita)
func falta_para(npc: VillagerNpc, m: Dictionary) -> String:
	var p: Dictionary = Relacoes.dados().provas.filter(func(x): return x.id == m.prova)[0]
	var vozes: int = p.quem_sabe.filter(func(k): return k != m.povo and PlayerLog.has_tag("ouviu_lado:%s.%s" % [m.evento, k])).size()
	return "confirma" if vozes < int(m.confirma) else ("confianca" if npc.state.trust < int(m.confianca) else "")

# Ensina os sinais de um povo que fala por gestos
func _sinais(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	if ctx.afeicao < Relacoes.dados().regras.interprete.min:
		return {}
	for k in Relacoes.dados().povos:
		if ctx.do_povo in Relacoes.povo(k).get("interpretes", []) and "sinais" in Relacoes.temperamento(k).destrava \
				and k != Relacoes.jogador() and not PlayerLog.has_tag("sinais:" + k):
			return _topico("sinais:" + k, textos.sinais.fala.format({"povo": Relacoes.povo(k).nome}))
	return {}

# Só para o povo que gosta de notícia, e só a que ele ainda não ouviu
func _noticia(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	if not Relacoes.reacoes("noticia").any(func(r): return r.povo == ctx.do_povo):
		return {}
	for i in range(GameData.world_log.size() - 1, -1, -1):
		var ev: Dictionary = GameData.world_log[i]
		var de := WorldMemory.town_of(ev)
		if de != "" and de != npc.def.village and WorldMemory.by_player(ev) and not WorldMemory.knows(npc.def, ev, mgr.abs_hour()):
			return _topico("noticia:" + de, textos.noticia.fala.format({"lugar": WorldMemory.place_name(de)}))
	return {}

# O que o povo dele guarda: o acontecimento que o jogador ainda não ouviu deste povo
func lado(npc: VillagerNpc, ctx: Dictionary) -> Array:
	var ev: Dictionary = Relacoes.dados().acontecimentos
	var tem: Array = ev.keys().filter(func(e): return ev[e].lados.has(ctx.do_povo))
	var falta := tem.filter(func(e): return not PlayerLog.has_tag("ouviu_lado:%s.%s" % [e, ctx.do_povo]))
	if falta.is_empty() or not Relacoes.pode(ctx, "povos"):
		return []
	return [_topico("lado:" + falta[0], textos.lado.fala if falta.size() == tem.size() else textos.lado.outro)]

# ─── A resposta ──────────────────────────────────────────────────────────────

func responde(npc: VillagerNpc, ctx: Dictionary, fio: String) -> Dictionary:
	var p := fio.split(":")
	var id := p[2] if p.size() > 2 else ""
	var out := {"text": "", "next": [], "tipo": "fecha", "sobre": ["povos"], "gesto": ""}
	match p[1]:
		"presente":
			var it := aceita(npc.def.species)
			out.gesto = gesto(npc, ctx, "presente")
			out.text = _fala(npc, textos.presente.r) if out.gesto == "" else ""
			out.tipo = "agradece"
			mgr.player.remove_item(it, 1)
			npc.state.flags["presente_dia"] = int(ctx.today)
			mgr.da_presente({"npc": npc.def.id, "item": it, "povo": ctx.do_povo, "village": npc.def.village}, npc.global_position)
		"agua":
			out.text = _fala(npc, textos.sede[id].r)
			mgr.estrada.conversou(npc, id == "da")
			out.tipo = "agradece" if id == "da" else "fecha"
		"numero":
			var x := Calendario.data(int(ctx.today))
			out.text = Calendario.numero(x, npc.def)
			out.tipo = "luto"
			if Relacoes.dados().acontecimentos[x.acontecimento].lados.has(ctx.do_povo) and not PlayerLog.has_tag("ouviu_lado:%s.%s" % [x.acontecimento, ctx.do_povo]):
				out.next = [_topico("lado:" + x.acontecimento, x.depois).id]
			PlayerLog.add("numero", {"id": "%s.%s" % [id, ctx.do_povo], "npc": npc.def.id, "data": id})
		"verdade":
			# quem odeia não ouve: antes, é preciso ter feito algo por ela
			if npc.state.relation_to_player < int(Relacoes.dados().regras.prova_min):
				out.text = _fala(npc, textos.verdade.recusa)
				return out
			out.text = _fala(npc, textos.verdade.r)
			npc.state.flags["provas"] = npc.state.flags.get("provas", []) + [id]
			mgr.record_event("verdade", {"npc": npc.def.id, "prova": id}, npc.global_position, [npc.def.id])
		"muda":
			var m := Relacoes.mudanca(id)
			var falta := falta_para(npc, m)
			out.text = _fala(npc, textos.muda[id][falta if falta != "" else "sim"])
			if falta == "":
				out.tipo = "agradece"
				GameData.world_flags["mudancas"] = GameData.world_flags.get("mudancas", {}).merged({id: {"dia": int(ctx.today), "npc": npc.def.id, "vida": GameData.life}})
				Caption.say(m.legenda)
				mgr.record_event(id, {"npc": npc.def.id, "village": npc.def.village, "povo": m.agrada.povo, "valor": int(m.agrada.valor)}, npc.global_position, [npc.def.id])
		"prova":
			out.text = Relacoes.dados().provas.filter(func(x): return x.id == id)[0].texto
			PlayerLog.add("prova", {"id": id, "npc": npc.def.id})
		"lado":
			out.text = Relacoes.dados().acontecimentos[id].lados[ctx.do_povo]
			PlayerLog.add("ouviu_lado", {"id": "%s.%s" % [id, ctx.do_povo], "npc": npc.def.id})
			for x in Relacoes.dados().provas:
				if x.evento == id and ctx.do_povo in x.quem_sabe and not Relacoes.tem_prova(x.id):
					out.next = [_topico("prova:" + x.id, textos.prova.fala).id]
		"sinais":
			out.text = _fala(npc, textos.sinais.r)
			PlayerLog.add("sinais", {"id": id, "npc": npc.def.id})
		_:
			out.text = _fala(npc, textos[p[1]].r).format({"lugar": WorldMemory.place_name(id)})
			PlayerLog.add(p[1], {"npc": npc.def.id, "de": id})
			if p[1] == "mostrou":
				mgr.rua.passe(npc.def.village)
	return out
