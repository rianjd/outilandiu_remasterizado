extends RefCounted
class_name Discovery
# O que o jogador já juntou sobre o Fluxo. Três registros separados, em
# GameData.discoveries, cada um {id: {"day", "place", "from", "vida"}}:
#   descoberta    achou uma referência (tocou numa pedra, ouviu falar de uma)
#   conhecimento  entendeu um fato (alguém explicou); "versoes": quem conta como
#   conexao       relacionou duas ou mais descobertas
# E um quarto, de fora do Fluxo (não conta nos marcos):
#   curiosidade   dúvida que ele anotou (missões dúvida): `ver` = o olhar do
#                 ActivityLogger; `depois_nao` = pulou a etapa, não anota
#                 (id de outra anotação, ou "missao:<id>" se a missão já começou)
# Os marcos (fluxo_descoberto, fluxo_investigacao...) saem da conta dos registros:
# ninguém os liga à mão. Dados: data/world/descobertas.json.
# Cada entrada nova vai para o PlayerLog com o nome do registro, então missão pode
# esperar por ela como por qualquer outra ação.

const ARQUIVO := "res://data/world/descobertas.json"
const VAZIO := {"descoberta": {}, "conhecimento": {}, "conexao": {}, "curiosidade": {}}

static var _dados := {}

static func dados() -> Dictionary:
	if _dados.is_empty():
		_dados = DialogueTopics._read(ARQUIVO)
		WorldPlaces.resolve(_dados)
	return _dados

static func tem(registro: String, id: String) -> bool:
	return GameData.discoveries[registro].has(id)

# Anota: {} se o jogador já tinha isso nesta vida
static func anota(registro: String, id: String, de := "") -> Dictionary:
	var r: Dictionary = GameData.discoveries[registro]
	var antes: Dictionary = r.get(id, {})
	if int(antes.get("vida", 0)) == GameData.life:
		return {}
	r[id] = antes.merged({"day": PlayerLog.day, "place": PlayerLog.place, "from": de, "vida": GameData.life, "n": antes.get("n", r.size())}, true)
	if not antes.is_empty():
		return {}                # reencontrou o que já lembrava: não é novidade
	PlayerLog.add(registro, {"ref": id} if de == "" else {"ref": id, "npc": de})
	var aviso := str(dados()[registro][id].aviso)
	if aviso != "":          # um por vez e nunca no meio da luta: o ActivityLogger guarda
		Engine.get_main_loop().call_group("avisos", "avisa", aviso)
	return r[id]

# O que ele viu ou ouviu (tag do PlayerLog, fato aprendido) é uma referência? Só
# uma `primeira` abre a trilha; as outras, antes dela, são só histórias da vila.
static func confere() -> void:
	var lista: Dictionary = dados().descoberta
	for primeira in [true, false]:
		for id in lista:
			var d: Dictionary = lista[id]
			if bool(d.get("primeira", false)) == primeira and (primeira or not GameData.discoveries.descoberta.is_empty()) \
					and _vista(d.vem):
				anota("descoberta", id)
	for id in dados().curiosidade:
		if _cabe_anotar(id):
			anota("curiosidade", id, _de_quem(id))

static func _cabe_anotar(id: String) -> bool:
	var c: Dictionary = dados().curiosidade[id]
	return _vista(c.vem) and not c.get("depois_nao", []).any(_ficou_para_tras)

# "id" = outra anotação já feita; "missao:id" = essa missão já começou (qualquer uma, por dado)
static func _ficou_para_tras(x: String) -> bool:
	if x.begins_with("missao:"):
		return QuestRules.status(x.substr(7)) != "none"
	return tem("curiosidade", x)

# Quem contou o fato que gerou a dúvida (não se pergunta de volta a ele)
static func _de_quem(id: String) -> String:
	for f in dados().curiosidade[id].vem.get("knows", []):
		return str(GameData.knows.get(f, {}).get("from", ""))
	return ""

# Save de antes das dúvidas: o que ele já sabia entra anotado, sem aviso nenhum
static func calado() -> void:
	for id in dados().curiosidade:
		if not tem("curiosidade", id) and _cabe_anotar(id):
			GameData.discoveries.curiosidade[id] = {"day": PlayerLog.day, "place": "", "from": _de_quem(id), "vida": GameData.life, "n": GameData.discoveries.curiosidade.size()}

# As dúvidas que ainda se resolvem olhando, nesta vida
static func por_olhar() -> Array:
	var c: Dictionary = dados().curiosidade
	return c.keys().filter(func(id): return c[id].has("ver") and not _desta_vida(GameData.discoveries.curiosidade, id))

# Teve nesta vida tudo o que a entrada pede
static func _vista(vem: Dictionary) -> bool:
	return vem.get("tag", []).all(func(t): return _desta_vida(GameData.player_tags, t)) and vem.get("knows", []).all(func(f): return _desta_vida(GameData.knows, f))

# Save antigo não diz a vida: é a primeira
static func _desta_vida(onde: Dictionary, id: String) -> bool:
	return onde.has(id) and int(onde[id].get("vida", 1)) == GameData.life

# Aprendeu este fato na vida de agora
static func sabe_nesta_vida(id: String) -> bool:
	return _desta_vida(GameData.knows, id)

# Ele só sabe disto (fato ou descoberta) porque lembra de outra vida
static func de_outra_vida(id: String) -> bool:
	var onde := GameData.knows
	for registro in ["descoberta", "curiosidade"]:
		if tem(registro, id):
			onde = GameData.discoveries[registro]
	return onde.has(id) and not _desta_vida(onde, id)

# Uma versão a mais do mesmo fato: cada povo conta a sua
static func ouviu_versao(id: String, versao: String, de := "") -> void:
	anota("conhecimento", id, de)
	var r: Dictionary = GameData.discoveries.conhecimento[id]
	var v: Array = r.get("versoes", [])
	if not versao in v:
		r["versoes"] = v + [versao]

static func versoes(id: String) -> Array:
	return GameData.discoveries.conhecimento.get(id, {}).get("versoes", [])

# Lugares ligados pelas conexões (duas pedras do mesmo lugar não dizem nada do mundo)
static func lugares() -> Array:
	var out := {}
	for c in GameData.discoveries.conexao:
		for id in dados().conexao[c].de:
			out[str(dados().descoberta[id].lugar)] = true
	return out.keys()

# Os marcos a que o jogador já chegou, na ordem
static func progresso() -> Array:
	var r: Dictionary = GameData.discoveries
	return dados().progresso.filter(func(p): return r.descoberta.size() >= int(p.get("descobertas", 0)) \
		and r.conhecimento.size() >= int(p.get("conhecimentos", 0)) and r.conexao.size() >= int(p.get("conexoes", 0)) \
		and lugares().size() >= int(p.get("lugares", 0)) \
		and p.get("entende", []).all(func(k): return r.conhecimento.has(k))).map(func(p): return str(p.id))

# Os ids de um registro na ordem em que anotou (o save devolve as chaves em ordem alfabética)
static func em_ordem(registro: String) -> Array:
	var r: Dictionary = GameData.discoveries[registro]
	var ids := r.keys()
	ids.sort_custom(func(a, b): return int(r[a].get("n", 0)) < int(r[b].get("n", 0)))
	return ids

# Para o DialogueRules: o que ele já tem, em listas
static func contexto(ctx: Dictionary) -> void:
	var r: Dictionary = GameData.discoveries
	ctx["descobriu"] = r.descoberta
	ctx["entende"] = r.conhecimento
	ctx["ligou"] = r.conexao
	ctx["intriga"] = r.curiosidade
	ctx["fluxo"] = progresso()
