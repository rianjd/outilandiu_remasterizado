extends RefCounted
class_name Relacoes
# Como cada povo trata os outros: a conta única (data/world/relacoes.json; o que muda no jogo
# em docs/systems/RELACOES_NO_JOGO.md). Nada é guardado: a afeição sai do que o save já tem
# (relação, reputação, o que a pessoa sabe), e por isso save antigo e outra vida valem na hora.

const DADOS := "res://data/world/relacoes.json"

static var _d := {}
static var _pares := {}        # "de>para" -> par
static var _reacoes := {}      # gatilho -> [reação]
static var _cidades := {}      # vila -> povo dono dela

static func dados() -> Dictionary:
	if _d.is_empty():
		_d = JSON.parse_string(FileAccess.get_file_as_string(DADOS))
		for p in _d.pares:
			_pares["%s>%s" % [p.de, p.para]] = p
		for k in _d.povos:
			if _d.povos[k].cidade != "":
				_cidades[_d.povos[k].cidade] = k
		for r in _d.reacoes:
			_escuta(r.gatilho, r)
		# chave é uma conquista de quem tem o temperamento certo ("destrava")
		for k in _d.chaves:
			for g in _d.chaves[k].get("gatilhos", []):
				_escuta(g, _d.chaves[k].merged({"chave": k, "tipo": "conquista", "cada": "dia", "quando": {}}))
	return _d

static func _escuta(gatilho: String, r: Dictionary) -> void:
	r["marca"] = str(r.get("chave", "p%d" % int(r.get("ponto", 0))))
	_reacoes[gatilho] = _reacoes.get(gatilho, []) + [r]

static func reacoes(gatilho: String) -> Array:
	dados()
	return _reacoes.get(gatilho, [])

static func canon(especie: String) -> String:
	return str(dados().regras.aliases.get(especie, especie))

static func povo(especie: String) -> Dictionary:
	return dados().povos.get(canon(especie), {})

static func temperamento(especie: String) -> Dictionary:
	return dados().temperamentos[povo(especie).get("temperamento", "indiferente")]

# Povo dono da vila ("" = de todos, como a capital)
static func povo_da(vila: String) -> String:
	dados()
	return str(_cidades.get(vila, ""))

static func jogador() -> String:
	return canon(GameData.player_species)

static func par(de: String, para: String) -> Dictionary:
	dados()
	return _pares.get("%s>%s" % [canon(de), canon(para)], {})

# De onde a relação parte; `provas` = verdades que esta pessoa já ouviu
static func inicial(de: String, para: String, provas := []) -> float:
	var r: Dictionary = dados().regras
	if canon(de) == canon(para):
		return float(r.mesma_especie)
	var v := float(par(de, para).get("valor", temperamento(de).valor))
	for p in _d.provas:
		if p.id in provas and p.melhora == canon(para):
			v += float(p.valor)
	for m in _d.mudancas:
		if mudou(m.id):
			for x in m.pares:
				if x.de == canon(de) and x.para == canon(para):
					v += float(x.valor)
	return minf(v, teto(de, para))

# Uma verdade que o jogador pôs no mundo: world_flags.mudancas {id: {dia, npc, vida}}
static func mudou(id: String) -> bool:
	return GameData.world_flags.get("mudancas", {}).has(id)

static func mudanca(id: String) -> Dictionary:
	return dados().mudancas.filter(func(m): return m.id == id)[0]

# Quem não gostou da mudança: sempre as mesmas pessoas; só pesa contra quem a fez
static func contra(d: NpcDef) -> float:
	var v := 0.0
	for m in dados().mudancas:
		if mudou(m.id) and int(GameData.world_flags.mudancas[m.id].vida) == GameData.life and canon(d.species) == m.contra.povo \
				and absi(hash(d.id + m.id)) % 100 < float(m.contra.parte) * 100.0:
			v += float(m.contra.valor)
	return v

# O que está escrito no item hoje ("" = nada)
static func rotulo(item: int) -> String:
	for m in dados().mudancas:
		if ItemConfig.ID[m.item] == item:
			return m.rotulo[int(mudou(m.id))]
	return ""

static func teto(de: String, para: String) -> float:
	return float(par(de, para).get("teto", dados().regras.maximo))

# Aqui é forasteiro: não nasceu nesta vila nem é do povo dela
static func forasteiro(d: NpcDef) -> bool:
	return GameData.player_village != d.village and canon(d.species) != jogador()

# ─── Afeição de agora ────────────────────────────────────────────────────────

static func afeicao(mgr: NpcManager, d: NpcDef) -> float:
	var r: Dictionary = dados().regras
	var p: Dictionary = r.pesos
	var s := _estado(mgr, d.id)
	var t := temperamento(d.species)
	var mudou: float = s.relacao * p.pessoa + NpcManager.rep_of(d.village) * p.cidade + noticia(mgr, d) + contra(d) \
		+ (p.amigo if _apresentado(mgr, d) else 0.0) + (p.sinais if PlayerLog.has_tag("sinais:" + canon(d.species)) else 0.0)
	if canon(d.species) != jogador():
		mudou *= float(t.ganho if mudou > 0.0 else t.perda)
	return clampf(minf(inicial(d.species, jogador(), s.provas) + mudou, teto(d.species, jogador())), r.minimo, r.maximo)

# Lê sem criar estado de quem o jogador nunca encontrou
static func _estado(mgr: NpcManager, id: String) -> Dictionary:
	var s: NpcState = mgr.states.get(id)
	var g: Dictionary = GameData.npc_states.get(id, {})
	var f: Dictionary = s.flags if s else g.get("flags", {})
	return {"relacao": float(s.relation_to_player if s else g.get("relation_to_player", 0)), "provas": f.get("provas", []),
		"pechincha": f.get("pechincha", {}), "fregues": int(f.get("fregues", {}).get("dias", 0))}

# Alguém da casa ou dos laços dele é amigo do jogador
static func _apresentado(mgr: NpcManager, d: NpcDef) -> bool:
	return WorldMemory.proximos(d.id).any(func(id): return id != d.id and _estado(mgr, id).relacao >= dados().regras.pesos.amigo_min)

# O que ele SABE que o jogador fez ao povo dele ou a um povo irmão. O que ele viu já mudou a
# relação, e o que foi na vila dele já mudou a reputação: aqui entra só o resto.
static func noticia(mgr: NpcManager, d: NpcDef) -> float:
	var p: Dictionary = dados().regras.pesos
	var soma := 0.0
	for ev in WorldMemory.known(d, mgr.abs_hour()):
		if not WorldMemory.by_player(ev) or d.id in ev.get("w", []) or str(ev.data.get("npc", "")) == d.id:
			continue
		var valor := float(ev.data.get("valor", 0))
		if valor == 0.0 and WorldMemory.town_of(ev) != d.village:
			valor = float(WorldMemory.rule(ev).get("fama", 0)) * p.fama
		if WorldMemory.foreign_crime(d, ev):
			valor *= float(WorldMemory.rules().crime_fora.afeicao)
		if valor != 0.0:
			soma += valor * _parentesco(canon(d.species), _de_quem(mgr, ev)) * WorldMemory.freshness(ev, mgr.abs_hour())
	return clampf(soma, -p.noticia_max, p.noticia_max)

static func _parentesco(de: String, para: String) -> float:
	if de == para:
		return 1.0
	return float(dados().regras.pesos.irmao_peso) if float(par(de, para).get("valor", 0)) >= dados().regras.pesos.irmao else 0.0

# Povo a quem o jogador fez isto: o dito no fato, o da pessoa, ou o dono da vila
static func _de_quem(mgr: NpcManager, ev: Dictionary) -> String:
	if ev.data.has("povo"):
		return str(ev.data.povo)
	var d := mgr.def_of(str(ev.data.get("npc", "")))
	return canon(d.species) if d else povo_da(WorldMemory.town_of(ev))

# Um NPC a respeito de outro: laço escrito vale mais que o povo
static func entre(mgr: NpcManager, a: NpcDef, b: NpcDef) -> float:
	if a.bonds.has(b.id):
		return float(dados().regras.laco)
	return inicial(a.species, b.species, _estado(mgr, a.id).provas)

# ─── O que a afeição muda ────────────────────────────────────────────────────

static func faixa(valor: float) -> Dictionary:
	return dados().faixas.filter(func(f): return valor >= f.de)[-1]

static func contexto(mgr: NpcManager, npc: VillagerNpc, ctx: Dictionary) -> void:
	var d := npc.def
	var r: Dictionary = dados().regras
	var t := temperamento(d.species)
	var v := afeicao(mgr, d)
	var f := faixa(v)
	var voz: bool = d.role in t.porta_voz
	ctx["afeicao"] = v
	ctx["faixa"] = f.id
	ctx["cumprimento"] = f.cumprimento
	ctx["do_povo"] = canon(d.species)
	ctx["ouve"] = jogador()
	ctx["mesmo_povo"] = ctx.do_povo == ctx.ouve
	ctx["contra"] = contra(d) < 0.0
	ctx["forasteiro"] = forasteiro(d)
	ctx["fala_curta"] = t.fala == "curta" and v < r.guardas.olha.ate
	ctx["serve"] = f.serve or voz or d.role in r.socorro_oficios
	ctx["fechado"] = forasteiro(d) and v < t.fala_min and not voz and not PlayerLog.has_tag("sinais:" + canon(d.species)) \
		and int(npc.state.flags.get("presente_dia", -1)) != mgr.day_number() and _interprete(mgr, npc) == null
	ctx["assuntos"] = r.sempre + (r.fechado if ctx.fechado else f.assuntos)

# O que não depende de relação está em regras.sempre; "tudo" libera o resto
static func pode(ctx: Dictionary, assunto: String) -> bool:
	return assunto in ctx.assuntos or "tudo" in ctx.assuntos

# Alguém por perto que entende os dois e gosta do jogador
static func _interprete(mgr: NpcManager, npc: VillagerNpc) -> VillagerNpc:
	var r: Dictionary = dados().regras.interprete
	var de: Array = povo(npc.def.species).get("interpretes", [])
	for id in mgr.npcs:
		var n: VillagerNpc = mgr.npcs[id]
		if is_instance_valid(n) and n != npc and canon(n.def.species) in de and n.visible and not n.inside \
				and n.global_position.distance_to(npc.global_position) < r.px and afeicao(mgr, n.def) >= r.min:
			return n
	return null

# Preço na banca deste NPC: quem é benquisto paga menos e recebe mais
# `item` é a chave: na venda, vale como a banca a vê (ShopConfig.como_ve)
static func preco(mgr: NpcManager, d: NpcDef, item: Variant, comprando: bool) -> int:
	var dito := pechinchado(mgr, d, item) if comprando else {}
	if not dito.is_empty():      # preço combinado não muda no mesmo dia
		return int(dito.preco)
	var k := float(faixa(afeicao(mgr, d)).preco)
	return maxi(1, roundi(ShopConfig.buy_price(item, d.village) * k if comprando else ShopConfig.sell_price(ShopConfig.como_ve(ShopConfig.banca(d), item), d.village) / k))

# O que ele já respondeu hoje a quem pediu desconto neste item: {como, preco} ({} = ninguém pediu)
static func pechinchado(mgr: NpcManager, d: NpcDef, item: Variant) -> Dictionary:
	var p: Dictionary = _estado(mgr, d.id).pechincha
	return p.itens.get(str(item), {}) if int(p.get("dia", -1)) == mgr.day_number() else {}

# Pedir desconto, sem sorteio: a afeição, o jeito dele, o freguês e o ofício de quem vende o que fez.
# `motivo` é o que mais puxou para baixo: a fala nasce dele, e é a pista para a próxima vez.
static func pechincha(mgr: NpcManager, d: NpcDef) -> Dictionary:
	var r: Dictionary = dados().pechincha
	var af := afeicao(mgr, d)
	var mestre: bool = (d.shop if d.shop != "" else d.role) in r.mestres
	var pesa := {"oficio": float(r.oficio) if mestre else 0.0, "jeito": float(temperamento(d.species).pechincha), "afeicao": af - float(r.intimo)}
	var conta: float = af + pesa.jeito + pesa.oficio + minf(_estado(mgr, d.id).fregues * r.fregues, r.fregues_max)
	var como: Dictionary = r.respostas.filter(func(x): return conta >= x.de)[-1]
	return {"r": como, "motivo": pesa.find_key(pesa.values().min()), "mestre": mestre}

# ─── O que o jogador ouviu dos povos ─────────────────────────────────────────

# Acontecimento -> [povos que já deram o seu lado]. É memória: passa de uma vida a outra.
static func lados_ouvidos() -> Dictionary:
	var out := {}
	for e in dados().acontecimentos:
		var ouvidos: Array = _d.acontecimentos[e].lados.keys().filter(func(p): return PlayerLog.has_tag("ouviu_lado:%s.%s" % [e, p]))
		if not ouvidos.is_empty():
			out[e] = ouvidos
	return out

# Prova só serve na vida em que foi ouvida
static func tem_prova(id: String) -> bool:
	return int(PlayerLog.tag_info("prova:" + id).get("vida", -1)) == GameData.life
