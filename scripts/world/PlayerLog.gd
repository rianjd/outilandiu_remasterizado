extends RefCounted
class_name PlayerLog
# Registro COMPLETO do que o jogador faz (diário de ações), separado da matriz
# (WorldMemory, que guarda só o que os NPCs podem saber). Tudo entra aqui:
# andar entre lugares, entrar em casas, conversar, cada pergunta, pegar e
# perder itens, dinheiro, equipar, feitiços, golpes, dano, mortes, missões,
# reputação, crimes, salvar...
# Ações repetidas em sequência (mesmo tipo e dados, mesmo lugar, dentro de
# MERGE_SECONDS) viram uma entrada com contador "x" para o log não estourar.
# GameData.player_counts guarda os totais de sempre (não somem com o limite).

const MAX_ENTRIES := 5000
const MERGE_SECONDS := 60.0

# Contexto atual (posto pelo ActivityLogger): dia, hora e lugar
static var day := 0
static var hour := 12.0
static var place := ""

# Registra uma ação. qty soma no contador (ex.: dano recebido, moedas).
static func add(type: String, data: Dictionary = {}, qty := 1.0) -> Dictionary:
	var pt := snappedf(GameData.playtime, 0.1)
	_count(type, data, qty)
	_tag(type, data)
	# toda ação pode cumprir objetivo de missão (QuestSystem.on_log)
	var tree := Engine.get_main_loop() as SceneTree
	if tree:
		tree.call_group("quest_system", "on_log", type, data, qty)
		if data.has("text"):
			tree.call_group("world_memory", "perceive", data)
		tree.call_group("world_memory", "on_act", type, data)
	var log: Array = GameData.player_log
	if not log.is_empty():
		var last: Dictionary = log[log.size() - 1]
		if str(last.get("t", "")) == type and str(last.get("p", "")) == place \
				and last.get("d", {}) == data and pt - float(last.get("pt", 0.0)) < MERGE_SECONDS \
				and int(last.get("day", -1)) == day:
			last["x"] = int(last.get("x", 1)) + 1
			last["q"] = snappedf(float(last.get("q", 1.0)) + qty, 0.01)
			last["pt"] = pt
			return last
	var e := {"t": type, "d": data, "day": day, "h": snappedf(hour, 0.1), "p": place, "pt": pt}
	if qty != 1.0:
		e["q"] = snappedf(qty, 0.01)
	log.append(e)
	if log.size() > MAX_ENTRIES:
		GameData.player_log = log.slice(log.size() - MAX_ENTRIES)
	return e

static func _count(type: String, data: Dictionary, qty: float) -> void:
	var c: Dictionary = GameData.player_counts
	c[type] = float(c.get(type, 0.0)) + qty
	for k in ["enemy", "item", "npc", "spell", "action", "quest", "event"]:
		if data.has(k):
			var key := "%s:%s" % [type, str(data[k])]
			c[key] = float(c.get(key, 0.0)) + qty
			break

# ─── Tags: memória permanente de ações especiais ─────────────────────────────
# Toda entrada marca "tipo:id" (e "tipo:ref") e as "tags" que o JSON deu
# (["monolito", "fluxo"]). Cada tag guarda vezes, 1º e último dia e o lugar.
# Não some com o limite do registro; consulta direta: has_tag / tag_info.
static func _tag(type: String, data: Dictionary) -> void:
	var list: Array = (data.get("tags", []) as Array).duplicate() if data.get("tags") is Array else []
	for k in ["id", "ref"]:
		if data.has(k):
			list.append("%s:%s" % [type, str(data[k])])
	var nova := false             # primeira vez nesta vida
	for t in list:
		var r: Dictionary = GameData.player_tags.get(str(t), {"n": 0, "first": day})
		nova = nova or int(r.get("vida", 0)) != GameData.life
		r["vida"] = GameData.life
		r["n"] = int(r.n) + 1
		r["last"] = day
		r["place"] = place
		GameData.player_tags[str(t)] = r
	if nova:
		Discovery.confere()

static func has_tag(t: String) -> bool:
	return GameData.player_tags.has(t)

static func tag_info(t: String) -> Dictionary:
	return GameData.player_tags.get(t, {})

static func count(key: String) -> float:
	return float(GameData.player_counts.get(key, 0.0))

# Últimas n entradas, da mais nova para a mais velha
static func recent(n := 50, type := "") -> Array:
	var out: Array = []
	var log: Array = GameData.player_log
	for i in range(log.size() - 1, -1, -1):
		if type == "" or str(log[i].get("t", "")) == type:
			out.append(log[i])
			if out.size() >= n:
				break
	return out

# Espelha da matriz o que é feito do jogador (mortes de inimigo, crimes...)
static func from_world(ev: Dictionary) -> void:
	var t := str(ev.get("type", ""))
	var d: Dictionary = ev.get("data", {})
	if t in ["npc_hurt", "world_event"] or str(d.get("by", "")) in ["guard", "outra_vida", "bicho"]:
		return
	if t in ["visit", "favor", "carroca"]:
		return      # já registrados por quem fez: ActivityLogger ("enter_place"), Favores e Carroca
	add(t, d)

# ─── Texto ───────────────────────────────────────────────────────────────────

static func _npc(id) -> String:
	var mgr = Engine.get_main_loop().root.get_tree().get_first_node_in_group("world_memory") if Engine.get_main_loop() else null
	if mgr and mgr.has_method("def_of"):
		var d = mgr.def_of(str(id))
		if d:
			return d.display_name
	return str(id)

const QUEST_PT := {"active": "Anotou no diário", "done": "Concluiu", "failed": "Falhou"}

static func _quest(d: Dictionary) -> String:
	var id := str(d.get("quest", ""))
	return str(d.get("title", QuestDB.get_quest(id).get("title", id)))

static func _prova(id: String) -> String:
	return "".join(Relacoes.dados().provas.filter(func(p): return p.id == id).map(func(p): return p.titulo))

static func _data(id: String) -> String:
	return "".join(Calendario.dados().datas.filter(func(x): return x.id == id).map(func(x): return x.nome))

static func describe(e: Dictionary) -> String:
	var d: Dictionary = e.get("d", {})
	var q := float(e.get("q", 1.0))
	var x := int(e.get("x", 1))
	var item := ItemConfig.item_name(ItemConfig.chave(d.get("item", 0), str(d.get("variacao", "")))) if d.has("item") else ""
	var s := ""
	match str(e.get("t", "")):
		"enter_place": s = "Chegou em %s" % WorldMemory.place_name(str(d.get("place", "")))
		"leave_place": s = "Saiu de %s (%d s lá)" % [WorldMemory.place_name(str(d.get("place", ""))), int(d.get("secs", 0))]
		"travel": s = "Andou %d passos" % int(q / 16.0)
		"enter_building": s = "Entrou numa construção (%s)" % str(d.get("use", "casa"))
		"exit_building": s = "Saiu da construção"
		"portao": s = "Portão de %s: %s" % [WorldMemory.place_name(str(d.get("village", ""))), {"pediu": "pediu para entrar", "barrado": "foi barrado", "entrou": "entrou", "guardou": "deixou as armas", "saiu": "saiu", "devolveu": "pegou as armas de volta"}.get(d.get("acao", ""), "")]
		"talk": s = "Conversou com %s" % _npc(d.get("npc", ""))
		"ask": s = "Perguntou a %s: \"%s\"" % [_npc(d.get("npc", "")), str(d.get("topic", ""))]
		"got_item": s = "Pegou %s x%d" % [item, int(q)]
		"lost_item": s = "Usou/perdeu %s x%d" % [item, int(q)]
		"money": s = ("Ganhou %d moedas" if q >= 0 else "Gastou %d moedas") % absi(int(q))
		"equip": s = "Equipou %s (%s)" % [item, str(d.get("slot", ""))]
		"unequip": s = "Desequipou %s (%s)" % [item, str(d.get("slot", ""))]
		"action": s = "Usou %s" % str(d.get("action", ""))
		"spell_learned": s = "Aprendeu o feitiço %s" % SpellConfig.spell_name(str(d.get("spell", "")))
		"spell_slot": s = "Pôs %s no botão %s" % [SpellConfig.spell_name(str(d.get("spell", ""))), str(d.get("button", ""))]
		"hurt": s = "Levou %d de dano" % int(q)
		"healed": s = "Recuperou %d de vida" % int(q)
		"death", "player_down": s = "Caiu em combate"
		"level_up": s = "Subiu para o nível %d" % int(d.get("level", 0))
		"evolved": s = "Evoluiu para o estágio %d" % int(d.get("stage", 0))
		"kill": s = "Matou %s" % EnemyConfig.display_name(str(d.get("enemy", "")))
		"boss_kill": s = "Derrotou o chefe %s" % EnemyConfig.display_name(str(d.get("enemy", "")))
		"cacou": s = "Caçou %s" % EnemyConfig.display_name(str(d.get("enemy", "")))
		"viu_bicho": s = "Viu pela primeira vez: %s" % EnemyConfig.display_name(str(d.get("id", "")))
		"plant": s = "Plantou trigo"
		"harvest": s = "Colheu trigo"
		"pensamento": s = "Parou para pensar"
		"aviso_tecla": s = "Reparou num comando"
		"ensinou": s = "Pegou o jeito de um comando"
		"sleep": s = "Dormiu %d h" % roundi(float(d.get("hours", 0.0)))
		"found_point": s = "Achou um lugar: %s" % str(d.get("kind", ""))
		"map_open": s = "Abriu o mapa"
		"npc_dead": s = "Matou %s" % _npc(d.get("npc", ""))
		"npc_said": s = "%s disse: \"%s\"" % [_npc(d.get("npc", "")), str(d.get("text", ""))]
		"hit_npc": s = "Bateu em %s" % _npc(d.get("npc", ""))
		"descoberta", "conhecimento", "conexao": s = Discovery.dados()[str(e.t)][str(d.ref)].nome
		"viu": s = "Viu: %s" % Discovery.dados().curiosidade[str(d.ref)].nome
		"curiosidade": s = "Anotou uma dúvida: %s" % Discovery.dados().curiosidade[str(d.ref)].nome
		"perguntou": s = "Perguntou a %s sobre: %s" % [_npc(d.get("npc", "")), Discovery.dados().curiosidade.get(str(d.about), {}).get("nome", d.about)]
		"asked_flux": s = "Perguntou do Éter a %s" % _npc(d.get("npc", ""))
		"estranhou": s = "%s estranhou uma pergunta sua" % _npc(d.get("npc", ""))
		"laco": s = "Soube que %s e %s são ligados (%s)" % [_npc(d.get("npc", "")), _npc(d.get("other", "")), str(d.get("kind", ""))]
		"lembranca": s = "Ouviu de %s uma lembrança de %s" % [_npc(d.get("npc", "")), _npc(d.get("other", ""))]
		"theft": s = "Roubou de %s%s" % [_npc(d.get("npc", "")), " (pego!)" if d.get("caught", false) else ""]
		"crime_unseen": s = "Crime sem testemunha (%s)" % str(d.get("reason", ""))
		"crime_reported": s = "Foi denunciado (%s)" % str(d.get("reason", ""))
		"saved_npc": s = "Salvou %s" % _npc(d.get("npc", ""))
		"introduced": s = "Disse o nome a %s" % _npc(d.get("npc", ""))
		"helped": s = "Ajudou %s" % _npc(d.get("npc", ""))
		"promise_made": s = "Prometeu %d %s a %s" % [int(d.get("qty", 1)), item, _npc(d.get("npc", ""))]
		"promise_broken": s = "Quebrou a promessa feita a %s" % _npc(d.get("npc", ""))
		"promise_dropped": s = "Avisou %s que não vai cumprir" % _npc(d.get("npc", ""))
		"fed_village": s = "Vendeu comida a %s na fome" % WorldMemory.place_name(str(d.get("village", "")))
		"quest": s = "%s: %s" % [QUEST_PT.get(str(d.get("status", "")), "Missão"), _quest(d)]
		"quest_done": s = "Concluiu a missão %s" % _quest(d)
		"learned_fact": s = "Descobriu: %s" % str(d.get("title", ""))
		"request_paid": s = "Recebeu %d moedas por um pedido" % int(d.get("coins", 0))
		"rep": s = "Reputação em %s: %+d (%s)" % [WorldMemory.place_name(str(d.get("village", ""))), int(q), str(d.get("reason", ""))]
		"interact": s = "%s (%s)" % [str(d.get("label", "Interagiu")), str(d.get("id", ""))]
		"surrender": s = "Rendeu-se aos guardas de %s" % WorldMemory.place_name(str(d.get("village", "")))
		"escort_fled": s = "Fugiu da escolta em %s" % WorldMemory.place_name(str(d.get("village", "")))
		"judged": s = "Julgado em %s: %s" % [WorldMemory.place_name(str(d.get("village", ""))),
			{"fine": "pagou multa de %d" % int(d.get("fine", 0)), "pardon": "perdoado", "pardon_denied": "perdão negado",
			"cell": "noite na cela", "refuse": "recusou e fugiu"}.get(str(d.get("outcome", "")), str(d.get("outcome", "")))]
		"deal": s = "Acordo com %s (reputação %+d%s)" % [_npc(d.get("npc", "")), int(d.get("rep", 0)), ", pagou %d" % int(d.pay) if int(d.get("pay", 0)) > 0 else ""]
		"arvore": s = "Derrubou uma árvore"
		"comeu": s = "Comeu %s" % item
		"assou": s = "Assou %s" % item
		"largou": s = "Deixou %s falando" % _npc(d.get("npc", ""))
		"presente": s = "Deu %s de presente" % item
		"sinais": s = "Aprendeu os sinais do povo %s" % str(Relacoes.povo(str(d.get("id", ""))).get("nome", ""))
		"ouviu_lado": s = "Ouviu de %s: %s" % [_npc(d.get("npc", "")), Relacoes.dados().acontecimentos[str(d.id).get_slice(".", 0)].nome]
		"prova", "verdade": s = "%s uma verdade: %s" % ["Ouviu" if str(e.t) == "prova" else "Contou", _prova(str(d.get("prova", d.get("id", ""))))]
		"povo_visto": s = "Viu pela primeira vez alguém do povo %s" % str(Relacoes.povo(str(d.id)).nome)
		"opiniao": s = "Perguntou a %s sobre o povo %s" % [_npc(d.get("npc", "")), str(Relacoes.povo(str(d.id).get_slice(".", 1)).nome)]
		"defendeu": s = "Defendeu o povo %s na frente de %s" % [str(Relacoes.povo(str(d.povo)).nome), _npc(d.get("npc", ""))]
		"segredo": s = "Ouviu de %s o que o povo %s não conta" % [_npc(d.get("npc", "")), str(Relacoes.povo(str(d.id)).nome)]
		"falou": s = "Disse a %s uma coisa que não se esquece" % _npc(d.get("npc", ""))
		"roda": s = "Dividiu uma roda com uma pergunta"
		"noticia": s = "Levou notícia a %s" % _npc(d.get("npc", ""))
		"pechinchou": s = "Pediu desconto a %s em %s: %s" % [_npc(d.get("npc", "")), item, {"aceita": "conseguiu", "contra": "conseguiu um pouco",
			"recusa": "não conseguiu", "ofende": "ofendeu, e o preço subiu"}[str(d.como)]]
		"recado_pego": s = "Ficou de levar a %s um recado de %s" % [_npc(d.get("other", "")), _npc(d.get("npc", ""))]
		"recado": s = "Levou a %s o recado de %s, %s" % [_npc(d.get("npc", "")), _npc(d.get("de", "")),
			{"tudo": "inteiro", "boa": "sem a parte ruim", "outra": "com outras palavras"}[str(d.como)]]
		"recado_torto": s = "%s soube que o recado de %s não chegou como devia" % [_npc(d.get("npc", "")), _npc(d.get("de", ""))]
		"encheu": s = "Encheu a caneca de água"
		"deu_agua": s = "Deu água a %s na estrada" % _npc(d.get("npc", ""))
		"agua": s = "%s chegou a %s e contou da água" % [_npc(d.get("npc", "")), WorldMemory.place_name(str(d.get("village", "")))]
		"passou": s = "%s contou em casa que você passou direto" % _npc(d.get("npc", ""))
		"data": s = "Passou a %s na praça" % _data(str(d.data))
		"numero": s = "Ouviu de %s a conta dos mortos da %s" % [_npc(d.get("npc", "")), _data(str(d.data))]
		"batida": s = "%s no metal a batida de %s" % ["Respondeu" if d.get("certo", false) else "Errou", _npc(d.get("npc", ""))]
		"carregou": s = {"chegou": "Carregou junto com %s até o fim", "largou": "Ajudou %s em parte do caminho", "abandonou": "Deixou %s com a carga na mão"}[str(d.como)] % _npc(d.get("npc", ""))
		"nome_certo": s = "O nome dos sibilantes entrou no frasco"
		"tumulo_leu": s = "Leu o nome num túmulo"
		"tumulo_deixou": s = "Deixou algo num túmulo"
		"tumulo_pegou": s = "Pegou o que estava num túmulo"
		"tumulo_desrespeito": s = "Fez barulho junto de um túmulo"
		"vida_acabou": s = "Morreu perto de %s. Chamava-se %s" % [WorldMemory.place_name(str(d.get("village", ""))), str(d.get("nome", ""))]
		"voz": s = "Ouviu uma voz no escuro"
		"nasceu": s = "Acordou em %s, em outro corpo" % WorldMemory.place_name(str(d.get("village", "")))
		"paradeiro": s = "Soube por %s que %s %s" % [_npc(d.get("npc", "")), item, "ficou com " + _npc(d.dono) if str(d.get("dono", "?")) != "?" else "sumiu"]
		"recuperou": s = "Teve de volta %s, das mãos de %s" % [item, _npc(d.get("npc", ""))]
		"mostrou": s = "Abriu a bolsa para %s" % _npc(d.get("npc", ""))
		"avisado": s = "Ouviu um aviso para sair de %s" % WorldMemory.place_name(str(d.get("village", "")))
		"recuou": s = "Ouviu o aviso e saiu de %s" % WorldMemory.place_name(str(d.get("village", "")))
		"expulso": s = "Foi levado até o portão de %s" % WorldMemory.place_name(str(d.get("village", "")))
		"agradou", "ofendeu": s = "%s o povo %s" % ["Agradou" if str(e.t) == "agradou" else "Ofendeu", str(Relacoes.povo(str(d.get("povo", ""))).get("nome", ""))]
		"new_day": s = "Começou: %s" % Calendario.nome(int(d.get("day", 0)))
		"saved": s = "Salvou o jogo"
		_: s = "%s %s" % [str(e.get("t", "")), JSON.stringify(d)]
	if x > 1 and not str(e.get("t", "")) in ["hurt", "healed", "money", "travel", "got_item", "lost_item", "rep"]:
		s += " (x%d)" % x
	return s
