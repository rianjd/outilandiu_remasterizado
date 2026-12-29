extends RefCounted
class_name DialoguePovos
# O que se conversa por causa da relação entre os povos: presente, sinais, a verdade que muda
# uma opinião, o lado de cada povo, notícia de longe, mostrar a bolsa. As falas estão em
# conversa.json ("povos"); quem gosta do quê e quem sabe o quê, em data/world/relacoes.json.
# O jeito de falar de cada povo, o que ele acha dos outros, o que não conta e o que puxa com quem
# é de fora estão em especies.json.
# Cada escolha é um gatilho (PlayerLog) que as reações escutam: NpcManager.on_act.

var fluxo                          # DialogueFlow (sem tipo: um usa o outro)
var mgr: NpcManager
var textos: Dictionary
var especies: Dictionary           # especies.json
var _hoje := {}                    # encontro escrito -> dia em que aconteceu

const ESPECIES := "res://data/dialogue/especies.json"
const RODA := 110.0                # px: quem está perto o bastante para ouvir

func _init(fl, topicos: DialogueTopics) -> void:
	fluxo = fl
	mgr = fl.mgr
	textos = fl.textos.povos
	especies = DialogueTopics._read(ESPECIES)
	_junta(topicos)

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

# O que o jogador tem na mochila que este povo aceita, a comum antes (-1 = nada)
func aceita(especie: String) -> int:
	var it: int = mgr.player.primeiro_que_tem(Relacoes.povo(especie).get("presente", []))
	return it if it != 0 else -1

func vai_levar(npc: VillagerNpc, fio: String) -> Dictionary:
	var it := aceita(npc.def.species)
	return {it: 1} if fio.begins_with("povo:presente") and it > 0 else {}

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
	return [_lado(ctx, falta[0], textos.lado.fala if falta.size() == tem.size() else textos.lado.outro)]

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
			var cala: Dictionary = especies.povos[ctx.do_povo].get("cala", {})
			if cala.get("evento", "") == id and Calendario.data(int(ctx.today)).is_empty() and not perto(npc).is_empty():
				out.text = _fala(npc, cala.fala)      # na frente dos outros, não: a conversa morre ali
				out.end = true
				PlayerLog.add("falou", {"npc": npc.def.id, "id": id})
				return out
			out.text = Relacoes.dados().acontecimentos[id].lados[ctx.do_povo]
			PlayerLog.add("ouviu_lado", {"id": "%s.%s" % [id, ctx.do_povo], "npc": npc.def.id})
			for x in Relacoes.dados().provas:
				if x.evento == id and ctx.do_povo in x.quem_sabe and not Relacoes.tem_prova(x.id):
					out.next = [_topico("prova:" + x.id, textos.prova.fala).id]
		"acha":
			var o := opiniao(npc, ctx, id)
			out.text = _nomes(o.text, id)
			npc.state.flags["opinou"] = npc.state.flags.get("opinou", {}).merged({id: o.estado}, true)
			PlayerLog.add("opiniao", {"id": "%s.%s" % [ctx.do_povo, id], "npc": npc.def.id})
			if o.estado == "povo" and not o.par.is_empty():
				out.next = [_topico("porque:" + id, _um(npc, especies.opiniao.porque if o.par.evento != "" else especies.opiniao.porque.slice(0, 1))).id] + _defende(npc, id, o.mal)
		"porque":
			var par := Relacoes.par(npc.def.species, id)
			out.text = par.porque
			if Relacoes.dados().acontecimentos.get(par.evento, {}).get("lados", {}).has(ctx.do_povo) and not PlayerLog.has_tag("ouviu_lado:%s.%s" % [par.evento, ctx.do_povo]):
				out.next = [_lado(ctx, par.evento, _um(npc, especies.opiniao.origem)).id]
			out.next += _defende(npc, id, par.valor < 0)
		"defende":
			out.text = _fala(npc, especies.opiniao.defendido)
			npc.state.relation_to_player -= 1
			npc.state.flags["defendeu"] = npc.state.flags.get("defendeu", []) + [id]
			PlayerLog.add("defendeu", {"npc": npc.def.id, "povo": id})
			mgr.record_event("defendeu", {"npc": npc.def.id, "povo": id, "valor": int(Relacoes.dados().regras.defende), "village": npc.def.village}, npc.global_position, [npc.def.id])
		"segredo":
			var s: Dictionary = especies.povos[id].segredo
			if not conta_segredo(npc, ctx):
				out.text = _fala(npc, s.nega)
				return out
			out.text = s.conta
			out.tipo = "confissao"
			PlayerLog.add("segredo", {"id": id, "npc": npc.def.id})
			if s.has("prova") and not Relacoes.tem_prova(s.prova):
				PlayerLog.add("prova", {"id": s.prova, "npc": npc.def.id})
		"roda":
			var r: Dictionary = especies.rodas.filter(func(x): return x.id == id)[0]
			var meu := _de_que_lado(npc.def, r)
			out.text = _fala(npc, r.lados[meu].r)
			PlayerLog.add("roda", {"id": "%s.%s" % [id, meu], "npc": npc.def.id})
			for n in perto(npc):
				if _de_que_lado(n.def, r) != meu and not mgr.context(n).fechado:
					_retruca(n, npc, _fala(n, r.lados[meu].retruca), r.legenda)
					break
		"sinais":
			out.text = _fala(npc, textos.sinais.r)
			PlayerLog.add("sinais", {"id": id, "npc": npc.def.id})
		_:
			out.text = _fala(npc, textos[p[1]].r).format({"lugar": WorldMemory.place_name(id)})
			PlayerLog.add(p[1], {"npc": npc.def.id, "de": id})
			if p[1] == "mostrou":
				mgr.rua.passe(npc.def.village)
	return out

# ─── O jeito de cada povo (especies.json) ────────────────────────────────────

# As falas de cada povo entram nas listas comuns com do_povo na condição: dali em diante são
# falas como as outras, e vale a mais específica
func _junta(topicos: DialogueTopics) -> void:
	var c: Dictionary = fluxo.textos
	for k in especies.povos:
		var e: Dictionary = especies.povos[k]
		for caso in e.oi:
			c.cumprimentos.append_array(_do_povo(k, caso, e.oi[caso], "cumprimento"))
		for caso in e.tempo:
			c.cumprimentos.append_array(_do_povo(k, caso, e.tempo[caso], "tempo"))
		var cidade := str(Relacoes.povo(k).cidade)
		c.cumprimentos.append_array(_do_povo(k, "lugar", e.lugar, "lugar", {"village": [cidade if cidade != "" else "tharion"]}))
		for m in e.get("mais", []):
			c.cumprimentos.append_array(DialogueFlow._variantes([m.merged({"when": m.when.merged({"do_povo": [k]}), "tipo": "cumprimento"}, true)]))
		c.despedidas.append_array(_do_povo(k, "tchau", e.tchau, "fecha"))
		textos.recusa.append({"when": {"do_povo": [k]}, "text": e.recusa})
		for g in e.get("gestos", {}):
			textos.gestos[Relacoes.temperamento(k).fala][g].append({"when": {"do_povo": [k]}, "text": e.gestos[g]})
		for x in e.get("cenas", []):
			x.next = fluxo._opcoes(x.next, "e:%s:%s" % [k, x.id], {}, topicos)
	for a in especies.apelidos:
		c.cumprimentos.append_array(_do_povo(a.de, "apelido", a.oi, "cumprimento", {"ouve": [a.para]}))

func _do_povo(k: String, caso: String, lista: Array, tipo: String, mais := {}) -> Array:
	var out: Array = []
	for c in especies.casos[caso]:
		for v in DialogueFlow._variantes(lista):
			out.append({"when": c.when.merged({"do_povo": [k]}).merged(mais).merged(v.when), "peso": int(c.peso) - v.when.size(), "text": v.text, "tipo": tipo})
	return out

# Não atende: diz do jeito do povo dele, ou com um gesto
func recusa(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	var g := gesto(npc, ctx, "recusa")
	return {"gesto": g, "text": ""} if g != "" else {"text": mgr.fala(npc, _fala(npc, textos.recusa))}

# "{Os_povos}", "{os_povos}", "{dos_povos}" -> "Os vultaris", "as fadas", "dos anões"
static func _nomes(t: String, k: String) -> String:
	var p := Relacoes.povo(k)
	var a := "as " if p.get("fem", false) else "os "
	return t.format({"Os_povos": a.capitalize() + " " + p.plural, "os_povos": a + p.plural, "dos_povos": "d" + a + p.plural})

# Um jeito de o jogador dizer a mesma coisa: fixo por pessoa e dia, para o botão não mudar
func _um(npc: VillagerNpc, lista: Array) -> String:
	return lista[absi(hash(npc.def.id + str(mgr.day_number()))) % lista.size()]

# Quem está perto o bastante para ouvir a conversa
func perto(npc: VillagerNpc) -> Array:
	return mgr.npcs.values().filter(func(n): return is_instance_valid(n) and n != npc and n.visible and not n.inside and mgr.is_awake(n) \
		and n.global_position.distance_to(npc.global_position) < RODA)

# ─── O que ele acha dos outros povos ─────────────────────────────────────────

# O que cabe no menu quando sobra lugar, um de cada
func opina(npc: VillagerNpc, ctx: Dictionary) -> Array:
	return [] if ctx.fechado else [_segredo(npc, ctx), _roda(npc, ctx), _acha(npc, ctx)].filter(func(t): return not t.is_empty())

# Povos de que o jogador pode falar: o dele, os que viu, os de quem conheceu alguém e os citados
# nas histórias que ouviu
func conhecidos() -> Array:
	var out := {Relacoes.jogador(): true}
	for k in Relacoes.dados().povos:
		if PlayerLog.has_tag("povo_visto:" + k):
			out[k] = true
	for id in GameData.known_people:
		var d := mgr.def_of(id)
		if d and bool(GameData.known_people[id].get("met", false)):
			out[Relacoes.canon(d.species)] = true
	for e in Relacoes.lados_ouvidos():
		for k in Relacoes.dados().acontecimentos[e].cita:
			out[k] = true
	return out.keys()

# Um povo de cada vez: o de que o jogador menos ouviu este povo falar, e o que mais mexe com ele.
# Já respondido só volta se a opinião mudou. Do povo do próprio jogador, só com quem já o conhece.
func _acha(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	if not Relacoes.pode(ctx, "opiniao_povo"):
		return {}
	var melhor := ""
	var nota := [INF, 0.0]
	for k in conhecidos():
		if k == ctx.do_povo or k == ctx.ouve and ctx.talk_days < 2 or npc.state.flags.get("opinou", {}).get(k, "") == opiniao(npc, ctx, k, false).estado \
				or npc.state.asked_today_n("povo:acha:" + k, int(ctx.today)) > 0:
			continue
		var n := [float(PlayerLog.tag_info("opiniao:%s.%s" % [ctx.do_povo, k]).get("n", 0)), -absf(Relacoes.inicial(npc.def.species, k))]
		if n < nota:
			melhor = k
			nota = n
	if melhor == "":
		return {}
	return _topico("acha:" + melhor, _nomes(_um(npc, especies.opiniao["pergunta_meu" if melhor == ctx.ouve else "pergunta"]), melhor))

# A opinião e de onde ela vem: a pessoa que ele conhece vale mais que a verdade ouvida, que vale
# mais que o jogador, que vale mais que o costume do povo. {estado, mal, par, text}
func opiniao(npc: VillagerNpc, ctx: Dictionary, k: String, diz := true) -> Dictionary:
	var d := npc.def
	var op: Dictionary = especies.opiniao
	var par := Relacoes.par(d.species, k)
	var mal := Relacoes.inicial(d.species, k) < 0.0
	var amigos: Array = d.bonds.keys().filter(func(id): return not d.bonds[id].kind in ["rival", "ex"] and mgr.def_of(id) != null \
		and Relacoes.canon(mgr.def_of(id).species) == k and mgr.is_alive(id))
	var provas: Array = Relacoes.dados().provas.filter(func(p): return p.melhora == k and p.id in npc.state.flags.get("provas", []))
	var estado := "povo"
	var falas: Array = []
	if not amigos.is_empty():
		estado = "amigo"
		falas = op.amigo
	elif not provas.is_empty():
		estado = "provado"
		falas = op.provado[provas[0].id]
	elif mal and k == ctx.ouve and ctx.afeicao >= Relacoes.dados().regras.segredo.afeicao:
		estado = "voce"
		falas = op.voce
	elif discorda(d, k):
		estado = "discorda"
		falas = [especies.povos[k]["defende" if mal else "critica"]]
	elif par.is_empty():
		falas = especies.povos[ctx.do_povo].geral
	else:
		falas = especies.tons[par.tom] + (op.na_cara if mal and k == ctx.ouve else [])
		for a in especies.apelidos:
			if a.de == ctx.do_povo and a.para == k:
				falas.append_array(a.fala)
	var t := _fala(npc, falas, {"mal": mal}) if diz else ""
	return {"estado": estado, "mal": mal, "par": par, "text": t if amigos.is_empty() else t.format({"nome": mgr.def_of(amigos[0]).display_name})}

# Em cada vila, de cada opinião que o povo tem, um morador discorda: sempre o mesmo
func discorda(d: NpcDef, k: String) -> bool:
	if Relacoes.par(d.species, k).is_empty():
		return false
	var l: Array = mgr.living(d.village).filter(func(o): return o.species == d.species and o.role != "leader" and o.age >= 18)
	var h := func(o): return absi(hash(o.id + k))
	return l.size() > 1 and d in l and l.all(func(o): return h.call(d) <= h.call(o))

# Defender quem é malvisto: uma vez por povo com cada pessoa
func _defende(npc: VillagerNpc, k: String, mal: bool) -> Array:
	return [_topico("defende:" + k, _um(npc, especies.opiniao.defende)).id] if mal and not k in npc.state.flags.get("defendeu", []) else []

# O lado do povo dele num acontecimento; se é o que ele cala, a pergunta diz de que se trata
func _lado(ctx: Dictionary, evento: String, fala: String) -> Dictionary:
	var cala: Dictionary = especies.povos[ctx.do_povo].get("cala", {})
	return _topico("lado:" + evento, cala.pergunta if cala.get("evento", "") == evento else fala)

# ─── O que o povo não conta ──────────────────────────────────────────────────

func conta_segredo(npc: VillagerNpc, ctx: Dictionary) -> bool:
	var s: Dictionary = especies.povos[ctx.do_povo].segredo
	var r: Dictionary = Relacoes.dados().regras.segredo
	return (bool(s.get("facil", false)) or ctx.afeicao >= r.afeicao and npc.state.trust >= r.trust) \
		and DialogueRules.check(s.get("quando", {}), ctx.merged({"perdeu": perdeu()}))

# O jogador já perdeu alguém: uma vida, ou uma pessoa que conhecia
func perdeu() -> bool:
	return GameData.life > 1 or GameData.known_people.keys().any(func(id): return bool(GameData.known_people[id].get("met", false)) and not mgr.is_alive(id))

# A pergunta aparece a partir do segundo dia; quem negou só a ouve de novo quando já contaria.
# Contado uma vez nesta vida, ninguém mais precisa contar.
func _segredo(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	var k: String = ctx.do_povo
	var id := "povo:segredo:" + k
	if ctx.talk_days < 2 or int(PlayerLog.tag_info("segredo:" + k).get("vida", -1)) == GameData.life \
			or npc.state.asked.has(id) and not conta_segredo(npc, ctx) or npc.state.asked_today_n(id, int(ctx.today)) > 0:
		return {}
	return _topico("segredo:" + k, especies.povos[k].segredo.pergunta)

# ─── O que ele puxa com quem é de fora ───────────────────────────────────────

# Cada cena uma vez por pessoa, e uma por dia no mundo: world_flags.cenas {id: dia}
func cena(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	if not ctx.forasteiro or ctx.fechado or ctx.talked_today or ctx.cumprimento == "hostil":
		return {}
	var dias: Dictionary = GameData.world_flags.get("cenas", {})
	var feitas: Array = npc.state.flags.get("cenas", [])
	for x in especies.povos[ctx.do_povo].get("cenas", []):
		if x.id in feitas or int(dias.get(x.id, -1)) == int(ctx.today) or not DialogueRules.check(x.get("quando", {}), ctx):
			continue
		npc.state.flags["cenas"] = feitas + [x.id]
		dias[x.id] = int(ctx.today)
		GameData.world_flags["cenas"] = dias
		return {"text": _fala(npc, x.abre), "next": x.next.duplicate(), "tipo": "conta", "sobre": ["povos"]}
	return {}

# ─── Quando os povos se encontram ────────────────────────────────────────────

# Pergunta que divide quem está perto: até o jogador ouvir os dois lados
func _roda(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	for r in especies.rodas:
		if r.vila == npc.def.village and ctx.do_povo != r.povo and not npc.state.asked.has("povo:roda:" + r.id) \
				and not r.lados.keys().all(func(l): return PlayerLog.has_tag("roda:%s.%s" % [r.id, l])):
			return _topico("roda:" + r.id, r.pergunta)
	return {}

# O primeiro lado é o de quem vê mal o povo da pergunta
func _de_que_lado(d: NpcDef, r: Dictionary) -> String:
	return r.lados.keys()[0 if Relacoes.inicial(d.species, r.povo) < 0.0 else 1]

# Alguém da roda responde no lugar do jogador
func _retruca(n: VillagerNpc, a_quem: VillagerNpc, texto: String, legenda: String) -> void:
	await mgr.get_tree().create_timer(2.5 * DialogueBox.pace).timeout
	if is_instance_valid(n) and is_instance_valid(a_quem) and not n.talking:
		n.face_at(a_quem.global_position)
		n.say(texto, SpeechBubble.read_time(texto))
		Caption.say(legenda)

# A conversa escrita para estes dois povos: uma por dia. {} = o encontro comum
func encontro(a: VillagerNpc, b: VillagerNpc) -> Dictionary:
	var gente := {Relacoes.canon(a.def.species): a, Relacoes.canon(b.def.species): b}
	var chave := str(gente.keys())
	if _hoje.get(chave, -1) == mgr.day_number():
		return {}
	for x in _embaralha(especies.encontros):
		if not gente.has_all(x.povos):
			continue
		var provas: Array = gente[x.povos[0]].state.flags.get("provas", [])
		var env := {"perto": perto(a).filter(func(n): return n != b).map(func(n): return Relacoes.canon(n.def.species)),
			"provou": Relacoes.dados().provas.any(func(p): return p.id in provas and p.melhora == x.povos[1])}
		if DialogueRules.check(x.quando, env):
			_hoje[chave] = mgr.day_number()
			return x.merged({"gente": gente})
	return {}

static func _embaralha(l: Array) -> Array:
	var out := l.duplicate()
	out.shuffle()
	return out
