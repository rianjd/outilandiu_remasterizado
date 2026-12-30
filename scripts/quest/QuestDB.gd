extends RefCounted
class_name QuestDB
# Definições de missões (data/quests/*.json), lidas uma vez. Cada missão é uma
# árvore (grafo) de nós; o estado de cada partida fica em GameData.quests e quem
# anda pela árvore é o QuestSystem. Formato: docs/prompts/ia_missoes.md
# Quem confere a estrutura (nó, item, ator inexistente...) é tools/check_dados.py.

const DIR := "res://data/quests/"

static var _quests := {}
static var _loaded := false
# data/quests/_ativas.json {"only": ["id", ...]}: liga só essas missões no jogo;
# a desligada que o save já tem continua existindo até o fim. Os testes ligam todas (include_all = true).
static var include_all := false
static var extras: Array = []  # pastas de missões só de teste (tests/missoes/)
static var _fora := {}        # desligadas pelo _ativas
static var _do_save := []     # desligadas que voltaram porque o save tem

static func all() -> Dictionary:
	_load()
	_segue_o_save()
	return _quests

# com as desligadas: para quem só lê o texto delas
static func todas() -> Array:
	_load()
	return _quests.values() + _fora.values().filter(func(q): return not _quests.has(q.id))

static func _segue_o_save() -> void:
	for i in range(_do_save.size() - 1, -1, -1):
		if not GameData.quests.has(_do_save[i]):
			_quests.erase(_do_save[i])
			_do_save.remove_at(i)
	for id in GameData.quests:
		if not _quests.has(id) and _fora.has(id):
			_quests[id] = _fora[id]
			_do_save.append(id)

static func get_quest(id: String) -> Dictionary:
	_load()
	_segue_o_save()
	return _quests.get(id, {})

static func reload_all(on: bool, pastas: Array = []) -> void:
	include_all = on
	extras = pastas
	reload()

static func reload() -> void:
	_loaded = false
	_quests.clear()
	_fora.clear()
	_do_save.clear()
	_load()

static func _load() -> void:
	if _loaded:
		return
	_loaded = true
	var only: Array = []
	if not include_all and FileAccess.file_exists(DIR + "_ativas.json"):
		var cfg = JSON.parse_string(FileAccess.get_file_as_string(DIR + "_ativas.json"))
		if cfg is Dictionary and cfg.get("only") is Array:
			only = cfg.only
	for pasta in [DIR] + extras:
		_le(pasta, only)

static func _le(pasta: String, only: Array) -> void:
	var dir := DirAccess.open(pasta)
	if dir == null:
		return
	for f in dir.get_files():
		if not f.ends_with(".json") or f.begins_with("_"):
			continue
		var txt := FileAccess.get_file_as_string(pasta + f)
		var data = JSON.parse_string(txt)
		if data == null:
			push_warning("QuestDB: JSON inválido em " + f)
			continue
		WorldPlaces.resolve(data)
		var list: Array = data.get("quests", [data]) if data is Dictionary else []
		for q in list:
			if q is Dictionary and q.has("id") and q.get("nodes") is Dictionary:
				_prepare(q)
				(_quests if only.is_empty() or str(q.id) in only else _fora)[str(q.id)] = q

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
	var nome := str(v).get_slice(":", 0)
	if v is int or v is float or nome.is_valid_int():
		return int(nome.to_float())
	return int(ItemConfig.ID.get(nome.to_upper(), -1))

# A chave do que se dá ou se tira: "LEATHER:perfeita" leva a variação (sem ":" é a comum)
static func item_chave(v) -> Variant:
	return ItemConfig.chave(item_id(v), str(v).get_slice(":", 1) if ":" in str(v) else "")

# Tópicos de conversa de todas as missões (o DialogueTopics junta aos outros)
static func topics() -> Array:
	var out: Array = []
	for q in all().values():
		for t in q.get("topics", []):
			if t is Dictionary and t.has("id"):
				out.append(t)
	return out
