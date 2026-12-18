extends RefCounted
class_name DialogueTopics
# O que o jogador pode dizer a um NPC (topics.json) e o que dá pra descobrir
# (facts.json). Os dados são da IA de falas (data/dialogue/); enquanto ela não
# escreve topics.json, vale o conjunto mínimo de configs/dialogue_topics_default.json.
# Formato: docs/prompts/ia_falas_conversas.md

const TOPICS_FILE := "res://data/dialogue/topics.json"
const DEFAULT_TOPICS := "res://configs/dialogue_topics_default.json"
const FACTS_FILE := "res://data/dialogue/facts.json"
const MAX_OPTIONS := 5             # sem contar o "Tchau"

var topics: Dictionary = {}        # id -> tópico
var facts: Dictionary = {}         # id -> fato
var _order: Array = []             # ids na ordem do arquivo

func _init() -> void:
	var data = _read(TOPICS_FILE)
	if not data is Dictionary or not data.has("topics"):
		data = _read(DEFAULT_TOPICS)
	if data is Dictionary:
		for t in data.get("topics", []):
			if t is Dictionary and t.has("id"):
				topics[str(t.id)] = t
				_order.append(str(t.id))
	# conversas das missões (data/quests): prioridade alta, para não sumirem
	# atrás das conversas comuns no limite de opções
	for t in QuestDB.topics():
		var id := str(t.id)
		if not t.has("priority"):
			t["priority"] = 95
		topics[id] = t
		if not id in _order:
			_order.append(id)
	var fd = _read(FACTS_FILE)
	if fd is Dictionary:
		for f in fd.get("facts", []):
			if f is Dictionary and f.has("id"):
				facts[str(f.id)] = f
	for q in QuestDB.all().values():
		for f in q.get("facts", []):
			if f is Dictionary and f.has("id") and not facts.has(str(f.id)):
				facts[str(f.id)] = f

static func _read(path: String):
	if not FileAccess.file_exists(path):
		return null
	var f := FileAccess.open(path, FileAccess.READ)
	return JSON.parse_string(f.get_as_text()) if f else null

func get_topic(id: String) -> Dictionary:
	return topics.get(id, _inline.get(id, {}))

# Continuação escrita dentro da própria fala/resposta ({"label", "replies"...}
# no lugar de um id): ganha um id de sessão
var _inline := {}

func register_inline(t: Dictionary) -> String:
	var id := str(t.get("id", ""))
	if id == "":
		id = "~" + str(hash(JSON.stringify(t)))
	if not topics.has(id):
		var c := t.duplicate()
		c["id"] = id
		c["follow_only"] = true
		_inline[id] = c
	return id

func fact_title(id: String) -> String:
	var f: Dictionary = facts.get(id, {})
	return str(f.get("title", f.get("text", id)))

# Opções para mostrar: continuações (next) primeiro, depois as da raiz que
# passam nos requires, por prioridade. keep_menu=false com next = só as continuações.
func options(env: Dictionary, follow: Array, keep_menu: bool, exclude := {}, root := true) -> Array:
	var out: Array = []
	for item in follow:
		var id: String = register_inline(item) if item is Dictionary else str(item)
		var t := get_topic(id)
		if not t.is_empty() and DialogueRules.check(t.get("requires", {}), env):
			out.append(t)
	# keep_menu não mistura mais o menu inteiro com as continuações: a conversa
	# só oferece respostas imediatas; a raiz só entra se não houver continuação
	if root and out.is_empty():
		var roots: Array = []
		for id in _order:
			var t: Dictionary = topics[id]
			if str(id).begins_with("_") or bool(t.get("follow_only", false)) or bool(t.get("opens", false)) \
					or t in out or exclude.has(id):
				continue
			if DialogueRules.check(t.get("requires", {}), env):
				roots.append(t)
		roots.sort_custom(func(a, b): return int(a.get("priority", 0)) > int(b.get("priority", 0)))
		out.append_array(roots)
	return out.slice(0, MAX_OPTIONS)

# Tópicos "opens": quem fala é o NPC, ao abrir a conversa ("say" = fala dele,
# "next" = respostas do jogador). Nunca entram no menu do jogador.
func openers(env: Dictionary, exclude := {}) -> Array:
	var out: Array = []
	for id in _order:
		var t: Dictionary = topics[id]
		if bool(t.get("opens", false)) and not exclude.has(id) and DialogueRules.check(t.get("requires", {}), env):
			out.append(t)
	out.sort_custom(func(a, b): return int(a.get("priority", 0)) > int(b.get("priority", 0)))
	return out

# Respostas do tópico que passam no `when`, em ordem (o NpcManager usa a
# primeira que tiver fala)
func replies(topic: Dictionary, env: Dictionary) -> Array:
	var out: Array = []
	for r in topic.get("replies", []):
		if r is Dictionary and DialogueRules.check(r.get("when", {}), env):
			out.append(r)
	return out
