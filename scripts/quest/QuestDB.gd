extends RefCounted
class_name QuestDB
# Definições de missões (data/quests/*.json), lidas uma vez. Cada missão é uma
# árvore (grafo) de nós; o estado de cada partida fica em GameData.quests e quem
# anda pela árvore é o QuestSystem. Formato: docs/prompts/ia_missoes.md

const DIR := "res://data/quests/"
const OBJECTIVE_TYPES := ["collect", "talk", "reach", "know", "flag", "var", "kill", "wait", "cond", "manual",
	"boss", "pick", "steal", "kill_npc", "enter", "use_item", "equip", "spell", "learn_spell", "level",
	"surrender", "judged", "deal", "save_npc", "help", "say", "event", "interact"]
static var ENEMY_TYPES: Array = ["any"] + EnemyConfig.SCENES.keys()   # uma lista só (EnemyConfig)

static var _quests := {}
static var _loaded := false
# data/quests/_ativas.json {"only": ["id", ...]}: liga só essas missões no jogo.
# Os testes ligam todas (include_all = true).
static var include_all := false

static func all() -> Dictionary:
	_load()
	return _quests

static func get_quest(id: String) -> Dictionary:
	_load()
	return _quests.get(id, {})

static func reload_all(on: bool) -> void:
	include_all = on
	reload()

static func reload() -> void:
	_loaded = false
	_quests.clear()
	_load()

static func _load() -> void:
	if _loaded:
		return
	_loaded = true
	var dir := DirAccess.open(DIR)
	if dir == null:
		return
	var only: Array = []
	if not include_all and FileAccess.file_exists(DIR + "_ativas.json"):
		var cfg = JSON.parse_string(FileAccess.get_file_as_string(DIR + "_ativas.json"))
		if cfg is Dictionary and cfg.get("only") is Array:
			only = cfg.only
	for f in dir.get_files():
		if not f.ends_with(".json") or f.begins_with("_"):
			continue
		var txt := FileAccess.get_file_as_string(DIR + f)
		var data = JSON.parse_string(txt)
		if data == null:
			push_warning("QuestDB: JSON inválido em " + f)
			continue
		var list: Array = data.get("quests", [data]) if data is Dictionary else []
		for q in list:
			if q is Dictionary and q.has("id") and q.get("nodes") is Dictionary:
				if not only.is_empty() and not str(q.id) in only:
					continue
				_prepare(q)
				_quests[str(q.id)] = q

# Marca os tópicos (e as continuações escritas dentro deles) com o id da missão:
# assim um efeito {"quest": {"goto": ...}} sem "id" sabe de qual missão é
static func _prepare(q: Dictionary) -> void:
	if not q.has("start_node"):
		q["start_node"] = q.nodes.keys()[0]
	for t in q.get("topics", []):
		if t is Dictionary:
			_tag(t, str(q.id))

static func _tag(t: Dictionary, qid: String) -> void:
	if not t.has("quest_id"):
		t["quest_id"] = qid
	for r in t.get("replies", []):
		if r is Dictionary:
			for nx in r.get("next", []):
				if nx is Dictionary:
					_tag(nx, qid)

# "ERVA_LUAR" (nome de ItemConfig.ID) ou 30
static func item_id(v) -> int:
	if v is int or v is float or str(v).is_valid_int():
		return int(v)
	return int(ItemConfig.ID.get(str(v).to_upper(), -1))

# Tópicos de conversa de todas as missões (o DialogueTopics junta aos outros)
static func topics() -> Array:
	var out: Array = []
	for q in all().values():
		for t in q.get("topics", []):
			if t is Dictionary and t.has("id"):
				out.append(t)
	return out

# Problemas de estrutura (nó inexistente, item desconhecido...): o smoke test usa
static func validate(q: Dictionary) -> Array:
	var errs: Array = []
	var nodes: Dictionary = q.get("nodes", {})
	var qid := str(q.get("id", "?"))
	if not nodes.has(str(q.get("start_node", ""))):
		errs.append("%s: start_node inexistente" % qid)
	var refs: Array = []
	for nid in nodes:
		var n: Dictionary = nodes[nid]
		for key in ["next", "watch"]:
			for b in n.get(key, []):
				refs.append([str(nid), str(b.get("to", ""))])
		for o in n.get("objectives", []):
			var t := str(o.get("type", ""))
			if t not in OBJECTIVE_TYPES:
				errs.append("%s.%s: objetivo de tipo desconhecido '%s'" % [qid, nid, t])
			if t in ["collect", "pick", "use_item"] and o.has("item") and item_id(o.get("item", "")) < 0:
				errs.append("%s.%s: item desconhecido %s" % [qid, nid, o.get("item")])
			if t == "collect" and not o.has("item"):
				errs.append("%s.%s: collect sem item" % [qid, nid])
			if t in ["kill", "boss"] and not str(o.get("enemy", "any")) in ENEMY_TYPES:
				errs.append("%s.%s: inimigo desconhecido %s" % [qid, nid, o.get("enemy")])
			if t == "event" and str(o.get("event", "")) == "":
				errs.append("%s.%s: objetivo event sem 'event'" % [qid, nid])
			if t in ["steal", "kill_npc", "save_npc", "help", "say"] and o.has("actor") and not q.get("actors", {}).has(str(o.actor)):
				errs.append("%s.%s: ator desconhecido %s" % [qid, nid, o.get("actor")])
			if t == "talk" and not q.get("actors", {}).has(str(o.get("actor", ""))):
				errs.append("%s.%s: ator desconhecido %s" % [qid, nid, o.get("actor")])
		for fxkey in ["on_enter", "on_complete", "rewards"]:
			_check_fx(q, n.get(fxkey, {}), "%s.%s.%s" % [qid, nid, fxkey], errs, refs)
	for tr in q.get("triggers", []):
		if not tr is Dictionary:
			errs.append("%s: gatilho não é objeto" % qid)
			continue
		var tnode := str(tr.get("node", q.get("start_node", "")))
		if tnode != "" and not nodes.has(tnode):
			errs.append("%s: gatilho aponta para nó inexistente '%s'" % [qid, tnode])
		if tr.has("reach"):
			var r = tr.reach
			if not (r is Dictionary and r.has("x") and r.has("y")):
				errs.append("%s: gatilho reach precisa de x e y" % qid)
	for t in q.get("topics", []):
		_check_topic(q, t, errs, refs)
	for r in refs:
		if r[1] != "" and not nodes.has(r[1]):
			errs.append("%s: '%s' aponta para nó inexistente '%s'" % [qid, r[0], r[1]])
	return errs

static func _check_topic(q: Dictionary, t: Dictionary, errs: Array, refs: Array) -> void:
	for r in t.get("replies", []):
		var fx = r.get("effects", {})
		if fx is Dictionary:
			_check_fx(q, fx.get("quest", {}), "%s/%s" % [q.id, t.get("id", "~")], errs, refs)
		for nx in r.get("next", []):
			if nx is Dictionary:
				_check_topic(q, nx, errs, refs)

static func _check_fx(q: Dictionary, fx, where: String, errs: Array, refs: Array) -> void:
	for one in (fx if fx is Array else [fx]):
		if not one is Dictionary:
			continue
		if str(one.get("id", q.id)) != str(q.id):
			continue
		for k in ["goto", "start"]:
			if one.get(k) is String:
				refs.append([where, str(one[k])])
		for e in one.get("spawn_enemy", []):
			if not str(e.get("enemy", "ogre")) in ENEMY_TYPES:
				errs.append("%s: spawn_enemy com inimigo desconhecido %s" % [where, e.get("enemy")])
		for k in ["take", "give"]:
			if one.get(k) is Dictionary:
				for item in one[k]:
					if item_id(item) < 0:
						errs.append("%s: item desconhecido %s" % [where, item])
