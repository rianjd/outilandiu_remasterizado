extends RefCounted
class_name DialogueFlow
# O fio da conversa: o que o NPC diz ao abrir, o que o jogador pode dizer em
# cada momento e como os dois se despedem. Nada sai de um saco de frases:
#   abertura  = cumprimento curto + UMA matéria, a mais importante de agora
#   resposta  = as opções nascem da fala que acabou de ser dita
#   sem resposta pendente = menu curto do que o jogador tem motivo para puxar
# Dados (formato em docs/systems/NPC_DIALOGUE_SYSTEM.md):
#   conversa.json   cumprimentos, convites, despedidas
#   respostas.json  o que se responde a cada tipo de fala (DialogueReplies)
#   historias.json  a vida de cada um, em capítulos: um por dia, na ordem, e o
#                   de hoje depende do que o jogador respondeu nos anteriores
#   assuntos.json   o que se pode perguntar a partir do que o jogador sabe:
#                   quem conta, quem opina, em camadas. Dúvida anotada (`base` com
#                   `intriga`): quem sabe sempre oferece a pergunta; leigo, só `parte`
#                   da gente. `retoma` = o NPC puxa o assunto por conta própria
# Memória (NpcState, vai para o save): `asked` guarda toda escolha feita, pelo id
# do tópico; flags.historia {id: {cap, dia}}; flags.request = promessa em aberto;
# flags.cumpriu_<h> / faltou_<h> = como a promessa terminou.

const CONVERSA := "res://data/dialogue/conversa.json"
const HISTORIAS := "res://data/dialogue/historias.json"
const ASSUNTOS := "res://data/dialogue/assuntos.json"
const MENU_MAX := 3               # opções do menu, fora serviço e despedida
const PERGUNTAS_MAX := 2          # perguntas sobre o que ele sabe, de cada vez
const RETOMA_DIAS := 2             # entre um assunto puxado por acaso e outro
const OPCOES_MAX := 4              # respostas + assuntos, fora serviço e despedida
const NADA := {"text": "", "next": [], "tipo": "", "sobre": []}

var mgr: NpcManager
var textos: Dictionary = {}       # conversa.json
var historias: Dictionary = {}    # id -> história
var assuntos: Array = []          # na ordem do arquivo
var respostas: DialogueReplies
var fluxo: DialogueFlux            # o Fluxo: o que se descobre e se pergunta
var lacos: DialogueBonds           # a gente dele (casal, família, amigos)
var povos: DialoguePovos           # a relação entre os povos (presente, verdade, sinais...)
var recados: DialogueRecados     # levar notícia de um a outro
var heranca: DialogueHeranca     # quem o jogador foi, e as coisas dele
var de_missao := {}                # fatos de que alguma missão precisa: nunca bloqueados
var _sabidas: Array = []           # perguntas de dúvida do menu de agora que este NPC sabe responder

func _init(manager: NpcManager, topicos: DialogueTopics) -> void:
	mgr = manager
	textos = DialogueTopics._read(CONVERSA)
	for k in ["cumprimentos", "de_novo", "saidas", "despedidas", "largou", "largou_ontem", "cobra_de_novo"]:
		textos[k] = _variantes(textos[k])
	for h in DialogueTopics._read(HISTORIAS).historias:
		_carrega_historia(h, topicos)
	for a in DialogueTopics._read(ASSUNTOS).assuntos:
		assuntos.append(_carrega_assunto(a, topicos))
	respostas = DialogueReplies.new(self, topicos)
	lacos = DialogueBonds.new(self)
	fluxo = DialogueFlux.new(self, topicos)
	povos = DialoguePovos.new(self, topicos)
	recados = DialogueRecados.new(self)
	heranca = DialogueHeranca.new(self)
	_fatos_de(QuestDB.todas())

# Junta os fatos citados em condições e efeitos das missões
func _fatos_de(o, onde: Dictionary = de_missao) -> void:
	if o is Array:
		for x in o:
			_fatos_de(x, onde)
	elif o is Dictionary:
		for k in o:
			if k in ["knows", "not_knows", "fact"]:
				for f in (o[k] if o[k] is Array else [o[k]]):
					onde[str(f)] = true
			_fatos_de(o[k], onde)

# ─── Carga: o formato curto dos dados vira tópicos comuns ────────────────────

# Opção do jogador: {"fala", "r": resposta(s), "id": marca, "fx", "requer", "next"}
# extra = {"historia", "sobre", "extra": campos a mais do tópico}
func _opcoes(lista: Array, prefixo: String, extra: Dictionary, topicos: DialogueTopics, caminho := "") -> Array:
	var ids: Array = []
	for i in lista.size():
		var o: Dictionary = lista[i]
		var passo := "%s.%d" % [caminho, i]
		var id := "%s:%s" % [prefixo, str(o.get("id", passo.trim_prefix(".")))]
		var fx := {"trust": 1}
		fx.merge(o.get("fx", {}), true)
		if fx.has("promete"):
			fx.promete = extra.historia
		var seguinte := _opcoes(o.get("next", []), prefixo, extra, topicos, passo)
		var t := {"id": id, "label": _variantes(o.fala) if o.fala is Array else o.fala, "requires": _cond(o.get("requer", {}), extra),
			"sobre": extra.get("sobre", []), "replies": _respostas(o.r, seguinte, fx, prefixo, extra, topicos, passo)}
		for k in ["say", "guarda"]:
			if o.has(k):
				t[k] = o[k]
		topicos.add(t.merged(extra.get("extra", {})))
		ids.append(id)
	return ids

# Lista que mistura opção já carregada (id) com opção escrita ali
func _so_novas(lista: Array, prefixo: String, extra: Dictionary, topicos: DialogueTopics, caminho: String) -> Array:
	var out: Array = []
	for o in lista:
		out.append_array(_opcoes([o], prefixo, extra, topicos, "%s.%d" % [caminho, out.size()]) if o is Dictionary else [o])
	return out

# "r" é um texto, ou lista de textos e {"when", "text", "fx", "next"}: vale a primeira que servir
func _respostas(r, seguinte: Array, fx: Dictionary, prefixo: String, extra: Dictionary, topicos: DialogueTopics, passo: String) -> Array:
	var out: Array = []
	for v in (r if r is Array else [r]):
		var d: Dictionary = v if v is Dictionary else {"text": v}
		var efeitos := fx.duplicate()
		efeitos.merge(d.get("fx", {}), true)
		out.append({"when": _cond(d.get("when", {}), extra), "text": d.text, "tipo": d.get("tipo", "fecha"), "effects": efeitos,
			"next": _opcoes(d.next, prefixo, extra, topicos, "%s.r%d" % [passo, out.size()]) if d.has("next") else seguinte,
			"leigo": bool(d.get("leigo", false))})
	return out

# Atalhos das histórias: disse/nao_disse (escolha já feita nesta história) e
# cumpriu/faltou (como terminou a promessa)
static func _cond(c: Dictionary, extra: Dictionary) -> Dictionary:
	var h := str(extra.get("historia", ""))
	var out := {}
	var flags := {}
	for k in c:
		match k:
			"disse": out["asked"] = ["h:%s:%s" % [h, c[k]]]
			"nao_disse": out["not_asked"] = ["h:%s:%s" % [h, c[k]]]
			"cumpriu", "faltou": flags["%s_%s" % [k, h]] = c[k]
			_: out[k] = c[k]
	if not flags.is_empty():
		out["flag"] = flags
	return out

# Cada texto é uma variante: {"when", "text": [a, b]} vira duas com a mesma condição
static func _variantes(lista: Array, extra := {}) -> Array:
	var out: Array = []
	for x in lista:
		var v: Dictionary = x if x is Dictionary else {"text": x}
		for t in (v.text if v.text is Array else [v.text]):
			out.append(v.merged({"when": _cond(v.get("when", {}), extra), "text": t}, true))
	return out

func _carrega_historia(h: Dictionary, topicos: DialogueTopics) -> void:
	var extra := {"historia": str(h.id), "sobre": h.sobre}
	for i in h.capitulos.size():
		var c: Dictionary = h.capitulos[i]
		c.abre = _variantes(c.abre, extra)
		c.requer = _cond(c.get("requer", {}), extra)
		c.next = _opcoes(c.get("next", []), "h:" + str(h.id), extra, topicos, str(i))
		for j in c.abre.size():   # cada jeito de contar tem as suas respostas: número = opção do capítulo
			c.abre[j].next = c.abre[j].next.map(func(o): return o if o is Dictionary else c.next[int(o)]) if c.abre[j].has("next") else c.next
			c.abre[j].next = _so_novas(c.abre[j].next, "h:" + str(h.id), extra, topicos, "%d.v%d" % [i, j])
	h.depois = _variantes(h.get("depois", []), extra)
	historias[str(h.id)] = h

# Assunto: `base` é o que o jogador precisa ter (saber o fato, por padrão); sem
# isso a pergunta não existe. Cada camada só aparece depois da anterior.
func _carrega_assunto(a: Dictionary, topicos: DialogueTopics) -> Dictionary:
	var id := "f:" + str(a.id)
	a.base = a.get("base", {"knows": [a.id]})
	a.puxa = _variantes(a.get("puxa", []))
	var extra := {"sobre": a.sobre}
	a.reage = _opcoes(a.get("reage", []), id + ":p", extra, topicos)
	if a.has("retoma"):
		a.retoma.puxa = _variantes(a.retoma.puxa)
		a.retoma.reage = _opcoes(a.retoma.reage, "retoma:" + str(a.id), extra, topicos)
	for i in a.camadas.size():
		var c: Dictionary = a.camadas[i]
		c.id = "%s:%d" % [id, i]
		var rotulos = _variantes(c.pergunta) if c.pergunta is Array else c.pergunta
		var falas := _respostas(c.r, _opcoes(c.get("next", []), c.id, extra, topicos), {"trust": 1}.merged(a.get("fx", {})), c.id, extra, topicos, "")
		if a.base.has("intriga"):     # perguntar de uma dúvida fica na matriz (NpcManager.apply_effects)
			for f in falas:
				f.effects["perguntou"] = [str(a.id), _sabe(f)]
		topicos.add({"id": c.id, "label": rotulos, "base": a.base, "follow_only": true, "requires": c.get("requer", {}), "sobre": a.sobre,
			"replies": falas})
	return a

# ─── Escolha de texto ────────────────────────────────────────────────────────

# Fala do NPC: entre as que servem agora, as mais específicas (mais condições);
# entre essas, a que o jogador menos ouviu nesta vida, de qualquer boca.
func escolhe(lista: Array, ctx: Dictionary, npc: VillagerNpc) -> Dictionary:
	var melhor := _servem(lista, ctx, npc)
	if melhor.is_empty():
		return {}
	var v: Dictionary = menos_ouvida(melhor, func(x): return x.text)
	return {"text": mgr.fresh_text(npc, v.text), "v": v}

# Fala do jogador: a mesma no botão e na boca, uma por NPC e dia
func fixo(lista: Array, ctx: Dictionary, npc: VillagerNpc) -> Dictionary:
	return (_servem(lista, ctx, npc) + [{}])[0]

# As mais específicas, começando de um lugar diferente para cada NPC e dia
func _servem(lista: Array, ctx: Dictionary, npc: VillagerNpc) -> Array:
	var melhor: Array = []
	var peso := -1
	for v in lista:
		var w: Dictionary = v.get("when", {})
		var p := w.size() + int(v.get("peso", 0))
		if p < peso or not DialogueRules.check(w, ctx):
			continue
		if p > peso:
			melhor = []
			peso = p
		melhor.append(v)
	var i := absi(hash(npc.def.id + str(ctx.today))) % maxi(1, melhor.size())
	return melhor.slice(i) + melhor.slice(0, i)

# A memória de quem ouve: quantas vezes o jogador já ouviu cada fala que tem mais
# de um jeito de ser dita. Vale entre pessoas e cidades, e vai no save.
func menos_ouvida(lista: Array, chave: Callable) -> Dictionary:
	if lista.size() < 2:
		return lista[0]
	var ouvidas: Dictionary = GameData.world_flags.get("ouvidas", {})
	var vezes := lista.map(func(x): return int(ouvidas.get(str(hash(str(chave.call(x)))), 0)))
	var i := vezes.find(vezes.min())
	ouvidas[str(hash(str(chave.call(lista[i]))))] = vezes[i] + 1
	GameData.world_flags["ouvidas"] = ouvidas
	return lista[i]

func _texto(lista: Array, ctx: Dictionary, npc: VillagerNpc) -> String:
	return str(escolhe(lista, ctx, npc).get("text", ""))

# ─── Abertura ────────────────────────────────────────────────────────────────

# ─── Em missão ───────────────────────────────────────────────────────────────

# As missões em andamento em que ele tem papel agora (é ator, ou há o que lhe perguntar delas).
# Com alguma, a conversa é só a missão, o que se deve entregar, apresentar-se e o serviço:
# quem monta a abertura, o menu e a devolução pergunta aqui.
func missoes_dele(npc: VillagerNpc, ctx: Dictionary) -> Array:
	if mgr.quests == null:
		return []
	var com_fala: Array = mgr.topics().roots(ctx).map(func(t): return str(t.get("quest_id", "")))
	return mgr.quests.active_ids().filter(func(qid): return qid in com_fala or mgr.ator_de(npc.def, qid))

# O assunto é de uma dessas missões: pelo "sobre" ou por ser fato de que ela precisa
func _da_missao(a: Dictionary, qids: Array) -> bool:
	return qids.any(func(qid):
		var q: Dictionary = QuestDB.get_quest(qid)
		var fatos := {}
		_fatos_de(q, fatos)
		return fatos.has(str(a.id)) or not DialogueReplies.liga(a.get("sobre", []), q.get("sobre", []) + [qid]).is_empty())

func abre(npc: VillagerNpc) -> Dictionary:
	var ctx := mgr.context(npc)
	if bool(ctx.carroceiro):     # de carroceiro, a conversa é só a viagem
		return NADA.merged(mgr.carroca.abertura(npc), true)
	var m := _materia(npc, ctx)
	# com assunto, só um cumprimento: pergunta dele não pode ficar no ar
	var mudo := povos.gesto(npc, ctx, "oi") if m.text == "" else ""
	if mudo != "":              # não fala com quem é de fora: um gesto, na legenda
		return m.merged({"gesto": mudo})
	var lista: Array = textos.cumprimentos.filter(func(v): return m.text == "" or v.tipo == "cumprimento")
	# apanhou ou foi roubado hoje: nada de cumprimento de amigo, seja qual for a relação
	if str(ctx.relation) != "rival" and npc.state.memory.any(func(x): return int(x.get("day", -1)) == int(ctx.today) \
			and bool(WorldMemory.rule({"type": x.type, "data": x}).get("magoa", false))):
		if ctx.cumprimento != "hostil":
			ctx["cumprimento"] = "frio"
		lista = lista.filter(func(v): return v.get("when", {}).has("cumprimento"))
	# em missão o cumprimento não vira pergunta do nada
	if not missoes_dele(npc, ctx).is_empty():
		var so := lista.filter(func(v): return v.tipo == "cumprimento")
		lista = lista if so.is_empty() else so
	var oi := escolhe(lista, ctx, npc)
	if m.text == "":
		m = {"text": "", "next": m.next, "tipo": oi.v.tipo, "sobre": oi.v.get("sobre", [])}
	npc.state.flags.erase("largou")
	return m.merged({"text": mgr.fala(npc, (str(oi.text) + " " + str(m.text)).strip_edges())}, true)

# A coisa mais importante que este NPC tem para dizer agora. A ordem é a regra:
# missão, o jogador ferido, a promessa em aberto, a conversa largada no meio, o
# que o jogador fez, o que ele viu com os próprios olhos, o que houve na vila, a
# gente dele e a vida dele (um dia cada), o que a vila comenta.
func _materia(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	var m: Dictionary = mgr.favores.materia(npc)
	if m.is_empty():
		m = _m_chamada(npc, ctx)
	if m.is_empty():
		m = _m_missao(npc, ctx)
	if m.is_empty() and str(ctx.relation) == "rival":
		m = _m_proprio(npc, ctx)
		return NADA if m.is_empty() else m
	if not m.is_empty():
		return m
	var puxa := [["socorro", povos.sede], ["socorro", _m_ferido], ["missao", _m_promessa], ["aviso", _m_largou], ["aviso", recados.cobra], ["aviso", _m_feito], ["missao", _m_testemunho], ["missao", _m_chamada.bind(true)], ["aviso", heranca.materia], ["aviso", _m_vila], ["aviso", povos.data], ["aviso", povos.cena],
			["oficio", recados.pede], ["lugar", fluxo.lenda], ["lugar", _m_retoma], ["vida", lacos.materia], ["oficio", _m_historia], ["missao", _m_boato], ["vida", _m_depois]]
	if not missoes_dele(npc, ctx).is_empty():    # só o socorro e o que o jogador lhe deve
		puxa = [["socorro", _m_ferido], ["missao", _m_promessa], ["aviso", recados.cobra]]
	for f in puxa:
		m = f[1].call(npc, ctx) if Relacoes.pode(ctx, f[0]) else {}
		if str(m.get("text", "")) != "":
			return m
	return NADA

# A chamada da missão que não começou ("chamada" na missão: quem a comenta, a primeira fala que
# serve). Quem nasceu na cidade ouve até a 2ª conversa que tiver ali: quem tem "quem" diz logo, o
# morador qualquer (e quem só conta perguntado, "topico") a partir da 2ª. Depois de ouvida, e para
# quem é de fora, é acaso: metade de quem tem "quem", uma vez cada.
func _m_chamada(npc: VillagerNpc, ctx: Dictionary, acaso := false) -> Dictionary:
	for qid in mgr.quests.chamadas() if mgr.quests else []:
		var c: Dictionary = QuestDB.get_quest(qid).chamada
		var devida := GameData.player_village == str(c.vila) and not Discovery.sabe_nesta_vida(str(c.fato))
		if str(c.vila) != npc.def.village or devida == acaso:
			continue
		var falas: Array = c.falas.filter(func(f): return DialogueRules.check(f.get("quem", {}), ctx))
		if falas.is_empty():
			continue
		var f: Dictionary = falas[0]
		var so_depois: bool = not f.has("quem") or f.has("topico")
		var ditas: Array = npc.state.flags.get("chamou", [])
		if devida:
			var conta: Dictionary = GameData.world_flags.get("chamada", {})
			var antes: Dictionary = conta.get(qid, {})
			var n := 1 + (int(antes.n) if int(antes.get("vida", 0)) == GameData.life else 0)
			conta[qid] = {"vida": GameData.life, "n": n}
			GameData.world_flags["chamada"] = conta
			if n < 2 and so_depois:
				continue
		elif so_depois or qid in ditas or hash(npc.def.id + str(qid)) % 2 != 0:
			continue
		npc.state.flags["chamou"] = ditas + [qid]
		var sobre: Array = c.get("sobre", [])
		# "topico": ele responde sem esperar a pergunta, com o que a resposta ensina e dá
		if f.has("topico"):
			return {"text": str(mgr.run_topic(npc, str(f.topico)).text), "next": [], "tipo": c.tipo, "sobre": sobre}
		var texto := _texto(_variantes([f.puxa]), ctx, npc)
		mgr.learn(str(c.fato), npc)
		return {"text": texto, "next": [], "tipo": c.tipo, "sobre": sobre}
	return {}

# "puxa" do tópico de missão: o que ele deixa escapar antes de o jogador perguntar
func _m_missao(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	var ja: Dictionary = npc.state.asked
	for t in mgr.topics().openers(ctx, ja):
		npc.state.mark_asked(str(t.id), int(ctx.today))
		return {"text": str(t.say), "next": t.get("next", []).duplicate(), "tipo": "pedido", "sobre": sobre_de(t)}
	# cada frase dessas uma vez só; a opção continua no topo do menu
	var ditas: Array = npc.state.flags.get("puxou", [])
	for t in missoes(npc, ctx):
		var puxa: Array = t.puxa if t.get("puxa") is Array else [t.get("puxa", "")]
		puxa = puxa.filter(func(x): return not x in ditas and not ja.has(str(t.id)))
		if not puxa.is_empty() and puxa[0] != "":
			npc.state.flags["puxou"] = ditas + [puxa[0]]
			return {"text": puxa[0], "next": [t.id], "tipo": "pedido", "sobre": sobre_de(t)}
		# já deu o recado e o jogador ainda não perguntou: não muda de assunto
		if not ja.has(str(t.id)):
			return NADA
	return {}

func _m_largou(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	return {"text": _texto(textos.largou_ontem, ctx, npc), "next": [], "tipo": "pergunta_largou", "sobre": []} if npc.state.flags.has("largou") else {}

# Aconteceu alguma coisa na vila: cada acontecimento uma vez
func _m_vila(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	var ev := mgr._village_event(npc)
	var chave := "%s:%s" % [ev.get("tag", ""), ev.get("about", "")]
	if ev.is_empty() or bool(ctx.talked_today) or npc.state.flags.get("vila_dita", "") == chave:
		return {}
	npc.state.flags["vila_dita"] = chave
	return do_banco(mgr.event_line(npc, ctx), [ev.tag, ev.about, npc.def.village])

# Fala que saiu de um banco (NpcManager.dito): o tipo vem com ela
func do_banco(texto: String, sobre: Array) -> Dictionary:
	return {"text": texto, "next": [], "tipo": mgr.dito.get("tipo", ""), "sobre": sobre}

func _m_ferido(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	if ctx.player_hp != "low" or not _hoje(npc, "hurt_said_day", ctx):
		return {}
	var e := mgr.pick_line("player_low_health", ctx, [], npc)
	var extra := mgr.apply_effects(npc, e.get("effects", {}))
	return do_banco((str(e.get("text", "")) + " " + extra).strip_edges(), [])

func _m_promessa(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	var fl: Dictionary = npc.state.flags
	if fl.has("desistiu"):       # passou da tolerância (NpcManager.check_promises)
		var p := pedido(fl.desistiu)
		fl.erase("desistiu")
		_ja_dito(npc, "promise_broken", int(ctx.today))
		return {"text": p.desiste, "next": [], "tipo": "cobranca", "sobre": []}
	if not fl.get("request") is Dictionary or bool(ctx.talked_today):
		return {}
	var p := pedido(fl.request)
	var texto := str(p.cobra)        # a primeira cobrança é a escrita na história
	if bool(fl.request.get("cobrou", false)):
		texto = _texto(textos.cobra_de_novo, ctx, npc).format({"pedido": p.nome})
	fl.request["cobrou"] = true
	return {"text": texto, "next": ["entregar", "ainda_nao", "desisto"], "tipo": "cobranca", "sobre": []}

# Lembrança que acabou de virar fala: não volta amanhã como novidade
func _ja_dito(npc: VillagerNpc, tipo: String, hoje: int) -> void:
	for m in npc.state.memory:
		if m.type == tipo:
			m["said"] = hoje

# As falas do que foi prometido (pedido de save antigo não tem história: textos.pedido)
func pedido(req: Dictionary) -> Dictionary:
	return historias.get(str(req.get("historia", "")), textos).pedido

# O que os dois viveram, depois o que ele soube do jogador: a memória escolhe o
# fato e a frase
func _m_feito(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	var m := _m_proprio(npc, ctx)
	if not m.is_empty():
		return m
	var t := ""
	var feitos := mgr._deeds(npc, true)
	t = mgr.memory_remark(npc)
	if t != "":
		return do_banco(t, [str(feitos[0].type), str(feitos[0].data.get("npc", "")), str(feitos[0].place)] if not feitos.is_empty() else [])
	if ctx.rep != "neutral" and _hoje(npc, "rep_said_day", ctx):
		return do_banco(str(mgr.pick_line("rep_remark", ctx, ["!rep"], npc).get("text", "")), [npc.def.village])
	return {}

# O que os dois viveram: dito até por quem é rival
func _m_proprio(npc: VillagerNpc, _ctx: Dictionary) -> Dictionary:
	mgr.lembrada = []
	var t := mgr.personal_remark(npc)
	return {} if t == "" else do_banco(t, mgr.lembrada)

func _hoje(npc: VillagerNpc, chave: String, ctx: Dictionary) -> bool:
	if int(npc.state.flags.get(chave, -1)) == int(ctx.today):
		return false
	npc.state.flags[chave] = int(ctx.today)
	return true

# Viu com os próprios olhos: conta antes da vida dele
func _m_testemunho(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	return _conta(npc, ctx, "fonte")

func _m_boato(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	return _conta(npc, ctx, "boato")

func _conta(npc: VillagerNpc, ctx: Dictionary, papel: String) -> Dictionary:
	var novos := _novos(npc, ctx, [papel]) if not bool(ctx.talked_today) else []
	return {} if novos.is_empty() else _conta_fato(npc, ctx, novos[0])

# O que o jogador ainda não sabe e este NPC contaria: por ter visto ("fonte") ou
# por gostar de comentar ("boato")
func _novos(npc: VillagerNpc, ctx: Dictionary, papeis: Array) -> Array:
	return assuntos.filter(func(a): return _cabe(a, npc, ctx) and not a.puxa.is_empty() and _conta_isso(a, ctx) \
		and (not DialogueRules.check(a.base, ctx) or Discovery.de_outra_vida(str(a.id))) \
		and papeis.any(func(p): return a.has(p) and DialogueRules.check(a[p], ctx)))

static func _cabe(a: Dictionary, npc: VillagerNpc, ctx: Dictionary) -> bool:
	return str(a.get("vila", npc.def.village)) == npc.def.village and DialogueRules.check(a.get("requer", {}), ctx)

# Do que é da terra só se fala com quem é aceito; fato de que uma missão precisa, com qualquer um
func _conta_isso(a: Dictionary, ctx: Dictionary) -> bool:
	return Relacoes.pode(ctx, "lugar") or de_missao.has(str(a.id))

func _conta_fato(npc: VillagerNpc, ctx: Dictionary, a: Dictionary) -> Dictionary:
	var texto := _texto(a.puxa, ctx, npc)
	mgr.learn(str(a.id), npc)
	return {"text": texto, "next": a.reage, "tipo": a.tipo, "sobre": a.sobre}

# Alguém puxa por acaso o que o jogador anotou: cada assunto uma vez por vida, com dias entre
# um e outro, e nunca na primeira conversa com a pessoa
func _m_retoma(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	var ditas: Dictionary = GameData.world_flags.get("retomas", {})
	var desta: Array = ditas.values().filter(func(v): return int(v.vida) == GameData.life).map(func(v): return int(v.day))
	if bool(ctx.talked_today) or npc.state.talk_days == 0 or (not desta.is_empty() and int(ctx.today) - int(desta.max()) < RETOMA_DIAS):
		return {}
	for a in assuntos:
		if a.has("retoma") and int(ditas.get(a.id, {}).get("vida", 0)) != GameData.life and _cabe(a, npc, ctx) and _conta_isso(a, ctx) \
				and DialogueRules.check(a.base, ctx) and DialogueRules.check(a.retoma.quem, ctx):
			ditas[a.id] = {"day": int(ctx.today), "vida": GameData.life}
			GameData.world_flags["retomas"] = ditas
			return {"text": _texto(a.retoma.puxa, ctx, npc), "next": a.retoma.reage, "tipo": a.tipo, "sobre": a.sobre}
	return {}

# ─── A vida dele ─────────────────────────────────────────────────────────────

# As histórias deste NPC, na ordem em que ele conta: primeiro o ofício, depois a
# de casa. Dentro da vila, colegas recebem histórias diferentes (roster_index).
func historias_de(npc: VillagerNpc) -> Array:
	var d := npc.def
	var env := {"npc_id": d.id, "role": d.role, "village": d.village, "species": d.species, "values": Array(d.values),
		"knowledge": Array(d.knowledge), "jeito": d.jeito(), "sex": d.sex, "age_group": d.age_group()}
	var out: Array = []
	for grupo in ["oficio", "casa"]:
		var lista: Array = historias.values().filter(func(h): return str(h.grupo) == grupo and DialogueRules.check(h.quem, env))
		if not lista.is_empty():
			out.append(lista[mgr.roster_index(d) % lista.size()])
	return out

# O capítulo de hoje: {} se já contou um hoje, se há promessa aberta ou se acabou
func capitulo(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	var onde: Dictionary = npc.state.flags.get("historia", {})
	if bool(ctx.has_request) or onde.values().any(func(p): return int(p.dia) == int(ctx.today)):
		return {}
	for h in historias_de(npc):
		var n := int(onde.get(h.id, {}).get("cap", 0))
		if n < h.capitulos.size() and Relacoes.pode(ctx, "oficio" if str(h.grupo) == "oficio" else "vida"):
			var c: Dictionary = h.capitulos[n]
			return {"h": h, "n": n, "c": c} if DialogueRules.check(c.requer, ctx) else {}
	return {}

func _m_historia(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	var x := capitulo(npc, ctx)
	return {} if x.is_empty() else _conta_capitulo(npc, ctx, x)

func _conta_capitulo(npc: VillagerNpc, ctx: Dictionary, x: Dictionary) -> Dictionary:
	var onde: Dictionary = npc.state.flags.get("historia", {})
	onde[x.h.id] = {"cap": int(x.n) + 1, "dia": int(ctx.today)}
	npc.state.flags["historia"] = onde
	var e := escolhe(x.c.abre, ctx, npc)
	return {"text": e.text, "next": e.v.next, "tipo": e.v.get("tipo", x.c.tipo), "sobre": x.h.sobre}

# História terminada: ele ainda se lembra de como acabou (cada frase uma vez)
func _m_depois(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	if bool(ctx.talked_today):
		return {}
	var ditas: Array = npc.state.flags.get("depois", [])
	for h in historias_de(npc):
		var t := escolhe(h.depois.filter(func(v): return not v.text in ditas), ctx, npc)
		if not t.is_empty():
			ditas.append(t.v.text)
			npc.state.flags["depois"] = ditas
			return {"text": t.text, "next": [], "tipo": h.tipo_depois, "sobre": h.sobre}
	return {}

# ─── O que o jogador pode dizer agora ────────────────────────────────────────

# Primeiro as respostas à última fala (escritas nela ou da tabela do tipo dela),
# depois outros assuntos, com a ponte que liga um ao outro. `conversa` = {"usados",
# "assuntos", "fala": última fala do NPC, "devolveu"}. Assunto leva "assunto": true.
func opcoes(npc: VillagerNpc, escritas: Array, conversa: Dictionary) -> Array:
	var ctx := mgr.context(npc)
	var out: Array = mgr.topics().follow(ctx, escritas)
	if out.size() >= 2 or bool(ctx.carroceiro):
		return out if not out.is_empty() else menu(npc, conversa)
	var fala: Dictionary = conversa.get("fala", NADA)
	var usados: Dictionary = conversa.get("usados", {})
	var livre: bool = out.is_empty() and (fala.tipo == "" or fala.tipo in respostas.dados.livres)
	var novos: Array = []
	# a mesma pergunta não aparece duas vezes, uma nascida da fala e outra geral
	var cobre := out.map(func(t): return str(t.get("replies", [{}])[0].get("effects", {}).get("vale_por", "")))
	for t in menu(npc, conversa).filter(func(x): return not x in out and not str(x.id) in cobre):
		var ponte := {} if livre else respostas.ponte(fala, sobre_de(t), absi(hash(npc.def.id)) + usados.size() + novos.size())
		novos.append(t.merged({"assunto": true, "ponte": ponte}))
	var servico := novos.filter(func(t): return bool(t.get("service", false)))
	novos = novos.slice(0, novos.size() - servico.size())
	if str(fala.tipo).begins_with("pergunta") and not livre:
		novos = []               # ele perguntou: primeiro se responde
	var cabem := mini(MENU_MAX, OPCOES_MAX - mini(novos.size(), 2)) - out.size()
	# em missão, resposta de tabela só quando ele perguntou
	if str(fala.tipo).begins_with("pergunta") or missoes_dele(npc, ctx).is_empty():
		out += respostas.de(fala, npc, ctx, usados).slice(0, cabem)
	if not out.is_empty():      # puxar conversa do nada é só para quando não há outra coisa a dizer
		novos = novos.filter(func(t): return not bool(t.get("so_vazio", false)))
	if livre:
		return (novos + out).slice(0, OPCOES_MAX) + servico
	return (out + novos).slice(0, OPCOES_MAX) + servico

# De que trata um tópico: o dado dele e o da missão a que pertence
static func sobre_de(t: Dictionary) -> Array:
	var qid := str(t.get("quest_id", ""))
	return t.get("sobre", []) + ([] if qid == "" else [qid] + QuestDB.get_quest(qid).get("sobre", []))

# A resposta do NPC entra na conversa: resposta curta continua no assunto em que
# estava, e se o assunto esfriou ele pode perguntar alguma coisa de volta
func segue(npc: VillagerNpc, conversa: Dictionary, r: Dictionary) -> void:
	if r.sobre.is_empty():
		r.sobre = conversa.get("fala", NADA).sobre
	var ctx := mgr.context(npc)
	if r.next.is_empty() and not bool(r.get("end", false)) and not conversa.has("devolveu") and not bool(ctx.carroceiro) and missoes_dele(npc, ctx).is_empty():
		var d := respostas.devolve(r, npc, ctx) if str(ctx.relation) != "rival" and not ctx.fechado else {}
		if not d.is_empty():
			conversa["devolveu"] = true
			r.text = (str(r.text) + " " + mgr.fala(npc, d.text)).strip_edges()
			r.tipo = d.tipo
			r.sobre = r.sobre if bool(d.mesmo_assunto) else []   # "falando nisso" vale para a última fala
	conversa["fala"] = r

# De várias respostas que servem igual (só muda o jeito de falar), a que o jogador
# menos ouviu; empate: a do jeito dele
func vez(npc: VillagerNpc, lista: Array) -> Array:
	if lista.size() < 2:
		return lista
	var caso := func(r): return r.get("when", {}).merged({"jeito": 0}, true)
	var iguais := lista.filter(func(r): return caso.call(r) == caso.call(lista[0]))
	iguais.shuffle()
	iguais = iguais.filter(func(r): return r.get("when", {}).has("jeito")) + iguais.filter(func(r): return not r.get("when", {}).has("jeito"))
	return [menos_ouvida(iguais, func(r): return r.get("text"))] + lista     # sem fala no banco, vale a próxima da lista

# O NPC espera uma resposta (sair agora é largar a conversa no meio)
func espera(npc: VillagerNpc, r: Dictionary) -> bool:
	var ctx := mgr.context(npc)
	return not bool(ctx.carroceiro) and (str(r.tipo).begins_with("pergunta") or not mgr.topics().follow(ctx, r.next).is_empty())

# ─── Menu: o que o jogador tem motivo para puxar ─────────────────────────────

# conversa = {"usados": {id: true}, "assuntos": n} da conversa atual
func menu(npc: VillagerNpc, conversa := {}) -> Array:
	var ctx := mgr.context(npc)
	var usados: Dictionary = conversa.get("usados", {})
	var n := int(conversa.get("assuntos", 0))
	var raiz: Array = mgr.topics().roots(ctx).filter(func(t): return not t.has("quest_id"))
	if bool(ctx.carroceiro):
		return raiz.filter(func(t): return t.get("requires", {}).has("carroceiro"))
	var out := missoes(npc, ctx)
	var de_missoes := out.size()
	_sabidas.clear()
	if bool(ctx.request_ready):
		out.append(mgr.topics().get_topic("entregar"))
	out.append_array(recados.menu(npc))
	var aguenta := paciencia(npc) - int(ctx.fala_curta)
	var dele := missoes_dele(npc, ctx)
	var solto := dele.is_empty()
	# quem uma missão em andamento procura: sempre se pode perguntar, sem gastar paciência
	var procura: Array = [] if str(ctx.relation) == "rival" else mgr.person_ask_options(npc)
	out.append_array(procura.filter(func(t): return mgr.marcas.procurado(t) and (solto or dele.any(func(qid): return mgr.ator_de(mgr.def_of(str(t.id).get_slice(":", 1)), qid)))))
	de_missoes = out.size()
	if solto:
		out.append_array(heranca.menu(npc, ctx, usados, n < aguenta and str(ctx.relation) != "rival" and not ctx.fechado))
	else:    # quem a missão procura, as dúvidas e o nome: sem gastar paciência
		if str(ctx.relation) != "rival":
			out.append_array(_perguntas(npc, ctx, dele))
		if not (bool(ctx.player_name_known) and bool(ctx.introduced)):
			out.append(mgr.topics().get_topic("my_name"))
	if solto and n < aguenta and str(ctx.relation) != "rival":
		out.append_array(povos.menu(npc, ctx))
		if Relacoes.pode(ctx, "vida"):
			out.append_array(lacos.menu(npc, ctx))
		out.append_array(_convite(npc, ctx))
		if not ctx.fechado:
			out.append_array(fluxo.pergunta(npc, ctx))
		out.append_array(_perguntas(npc, ctx))
		if not ctx.fechado:
			out.append_array(procura.filter(func(t): return not t in out))
		if n > 0 and not ctx.fechado and not (bool(ctx.player_name_known) and bool(ctx.introduced)):
			out.append(mgr.topics().get_topic("my_name"))
	out.append_array(raiz.filter(func(t): return not bool(t.get("service", false)) \
		and npc.state.asked_today_n(str(t.id), int(ctx.today)) == 0 and (bool(t.get("por_dia", false)) or not npc.state.asked.has(str(t.id)))))
	out = out.filter(func(t): return not usados.has(str(t.id)))
	# sem nada melhor para perguntar, puxa conversa sobre a vila (se ele tiver o que contar)
	if solto and out.is_empty() and not usados.has("novidade") and n < aguenta and str(ctx.relation) != "rival" and not _novos(npc, ctx, ["fonte", "boato"]).is_empty():
		out = [mgr.topics().get_topic("novidade")]
	elif solto and out.is_empty() and n < aguenta and str(ctx.relation) != "rival":
		out = povos.lado(npc, ctx)
	# sobrou lugar: o que ele acha dos outros povos, e o que o dele não conta
	if solto and out.size() < MENU_MAX and n < aguenta and str(ctx.relation) != "rival":
		out.append_array(povos.opina(npc, ctx).filter(func(t): return not usados.has(str(t.id))))
	# quem sabe responder uma dúvida sempre a mostra: tem vaga guardada antes do corte, logo
	# depois das missões (na segunda posição ela cabe também no meio da conversa)
	var sabida := out.filter(func(t): return str(t.id) in _sabidas)
	if not sabida.is_empty() and de_missoes < MENU_MAX:
		out.erase(sabida[0])
		out.insert(mini(maxi(de_missoes, 1), out.size()), sabida[0])
	return out.slice(0, MENU_MAX) \
		+ raiz.filter(func(t): return bool(t.get("service", false)))

# Missão ativa ou que este NPC pode começar: sempre no topo, sem gastar paciência;
# o que ainda não foi perguntado vem antes
func missoes(npc: VillagerNpc, ctx: Dictionary) -> Array:
	var ts: Array = mgr.topics().roots(ctx).filter(func(t): return t.has("quest_id") and mgr.quest_topic_in_order(t))
	var ja: Dictionary = npc.state.asked
	return ts.filter(func(t): return not ja.has(str(t.id))) + ts.filter(func(t): return ja.has(str(t.id)))

# Quantos assuntos ele aguenta numa conversa: vem do jeito dele
static func paciencia(npc: VillagerNpc) -> int:
	var j := npc.def.jeito()
	return 4 if "falante" in j else (2 if "calado" in j else 3)

# Hoje ele tem algo da vida dele e a conversa abriu com outra coisa
func _convite(npc: VillagerNpc, ctx: Dictionary) -> Array:
	var x := capitulo(npc, ctx)
	if x.is_empty():
		return []
	var casa: bool = str(x.h.grupo) == "casa"
	var fala: String = x.c.get("pergunta", textos.convites["casa" if casa else npc.def.role])
	return [mgr.topics().add({"id": "c:%s:%d" % [x.h.id, x.n], "label": fala, "sobre": x.h.sobre, "fio": "capitulo"})]

# Perguntas sobre o que o jogador sabe: primeiro as dúvidas que ele sabe responder, depois da
# descoberta mais nova para a mais velha (fato aprendido ou dúvida anotada)
# `das` = missões dele: aí só o que é delas
func _perguntas(npc: VillagerNpc, ctx: Dictionary, das: Array = []) -> Array:
	var out: Array = []
	_sabidas.clear()
	for a in assuntos:
		if _cabe(a, npc, ctx) and _conta_isso(a, ctx) and DialogueRules.check(a.base, ctx):
			var t := _camada(npc, ctx, a)
			if t.is_empty():
				continue
			var falas := mgr.topics().replies(t, ctx)
			var sabe: bool = a.base.has("intriga") and _sabe(falas[0])
			if not das.is_empty() and not _da_missao(a, das) or not sabe and not _leigo_pergunta(npc, ctx, a):
				continue
			if sabe:
				_sabidas.append(str(t.id))
			out.append([[int(sabe)] + _quando(str(a.id)), t])
	out.sort_custom(func(x, y): return x[0] > y[0])
	return out.slice(0, PERGUNTAS_MAX).map(func(x): return x[1])

static func _sabe(fala: Dictionary) -> bool:
	return not fala.when.is_empty() and not fala.leigo

# Quem não sabe: sempre as mesmas pessoas (`parte` da gente), e depois que um leigo respondeu
# o assunto, os outros não oferecem no mesmo dia. Sem `parte`, todos.
func _leigo_pergunta(npc: VillagerNpc, ctx: Dictionary, a: Dictionary) -> bool:
	return not a.has("parte") or (absi(hash(npc.def.id + str(a.id))) % 100 < float(a.parte) * 100.0 \
		and int(GameData.world_flags.get("leigos", {}).get(a.id, -1)) != int(ctx.today))

# [dia, ordem] em que ele anotou ou aprendeu
func _quando(id: String) -> Array:
	var curio: Dictionary = GameData.discoveries.curiosidade
	if curio.has(id):
		return [int(curio[id].day), 100000 + int(curio[id].get("n", 0))]
	return [int(GameData.knows.get(id, {}).get("day", -1)), GameData.knows.keys().find(id)]

# A pergunta sobre uma dúvida foi feita: a pessoa (e quem ouviu) lembra
func perguntou(npc: VillagerNpc, p: Array) -> void:
	mgr.record_event("perguntou", {"npc": npc.def.id, "about": p[0]}, npc.global_position, [npc.def.id])
	if not p[1]:
		var leigos: Dictionary = GameData.world_flags.get("leigos", {})
		leigos[p[0]] = mgr.day_number()
		GameData.world_flags["leigos"] = leigos

# A próxima camada que ele responderia; o que ele mesmo contou não se pergunta de volta
func _camada(npc: VillagerNpc, ctx: Dictionary, a: Dictionary) -> Dictionary:
	var dele: bool = str(GameData.knows.get(a.id, GameData.discoveries.curiosidade.get(a.id, {})).get("from", "")) == npc.def.id and not Discovery.de_outra_vida(str(a.id))
	for i in a.camadas.size():
		var id: String = a.camadas[i].id
		if npc.state.asked.has(id) or (i == 0 and dele):
			continue
		var t := mgr.topics().get_topic(id)
		var serve: bool = DialogueRules.check(t.requires, ctx) and not mgr.topics().replies(t, ctx).is_empty()
		return t if serve else {}
	return {}

# O que o fio vai tirar da mochila ({tipo: quantos}); sem prefixo próprio, é o pedido
func vai_levar(npc: VillagerNpc, fio: String) -> Dictionary:
	if fio.begins_with("povo:"):
		return povos.vai_levar(npc, fio)
	if fio.begins_with("heranca:"):
		return heranca.vai_levar(fio)
	var req = npc.state.flags.get("request")
	if fio in ["capitulo", "novidade"] or fio.begins_with("laco:") or fio.begins_with("recado:") or not req is Dictionary:
		return {}
	return {int(req.item): int(req.qty)}

# Tópicos cuja resposta é o próprio fio ("fio": capítulo de hoje, novidade da
# vila, entrega do que foi prometido)
func responde(npc: VillagerNpc, ctx: Dictionary, fio: String) -> Dictionary:
	if fio.begins_with("laco:"):
		return lacos.responde(npc, ctx, fio)
	if fio.begins_with("povo:"):
		return povos.responde(npc, ctx, fio)
	if fio.begins_with("recado:"):
		return recados.responde(npc, ctx, fio)
	if fio.begins_with("heranca:"):
		return heranca.responde(npc, ctx, fio)
	match fio:
		"capitulo": return _conta_capitulo(npc, ctx, capitulo(npc, ctx))
		"novidade": return _conta_fato(npc, ctx, _novos(npc, ctx, ["fonte", "boato"])[0])
	var p: Dictionary = pedido(npc.state.flags.request)
	mgr.complete_request(npc)
	mgr.apply_effects(npc, {"trust": 5})
	_ja_dito(npc, "helped", int(ctx.today))      # já agradeceu: amanhã quem lembra disso é a história
	return {"text": p.obrigado, "next": [], "tipo": "agradece", "sobre": ["helped"]}

# Rótulo do tópico: um texto, ou variantes com condição
func rotulo(npc: VillagerNpc, t: Dictionary) -> String:
	return str(fixo(t.label, mgr.context(npc), npc).get("text", "")) if t.label is Array else str(t.label)

# Perguntou de novo o que ele já tinha respondido
func de_novo(npc: VillagerNpc, ctx: Dictionary) -> String:
	return _texto(textos.de_novo, ctx, npc)

# ─── Despedida ───────────────────────────────────────────────────────────────

func saida(npc: VillagerNpc) -> String:
	return mgr.dita(npc, str(fixo(textos.saidas, mgr.context(npc), npc).get("text", "")))

func despedida(npc: VillagerNpc) -> String:
	var ctx := mgr.context(npc)
	if ctx.fechado:             # quem não fala se despede com um gesto, na legenda
		Caption.say(povos.gesto(npc, ctx, "tchau"))
		return ""
	return mgr.fala(npc, _texto(textos.despedidas, ctx, npc))

# O jogador saiu andando ("andou") ou ficou calado ("calou"); no meio de uma resposta, ele se
# lembra disso depois
func largou(npc: VillagerNpc, no_meio: bool, como := "andou") -> String:
	if no_meio:
		npc.state.flags["largou"] = true
	var ctx := mgr.context(npc)
	PlayerLog.add("largou", {"npc": npc.def.id, "como": como, "no_meio": no_meio})
	return "" if ctx.fechado or como == "calou" else mgr.fala(npc, _texto(textos.largou, ctx, npc))
