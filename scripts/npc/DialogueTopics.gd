extends RefCounted
class_name DialogueTopics
# O que o jogador pode dizer a um NPC (topics.json) e o que dá pra descobrir
# (facts.json). Formato: docs/systems/NPC_DIALOGUE_SYSTEM.md

const TOPICS_FILE := "res://data/dialogue/topics.json"
const FACTS_FILE := "res://data/dialogue/facts.json"

var topics: Dictionary = {}        # id -> tópico
var facts: Dictionary = {}         # id -> fato
var _order: Array = []             # ids na ordem do arquivo

func _init() -> void:
	var data = _read(TOPICS_FILE)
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
	return topics.get(id, {})

# Tópico que só aparece quando alguém o oferece (resposta, camada de assunto,
# "Sabe onde está X?"). Sem id, ganha um pelo conteúdo.
func add(t: Dictionary) -> Dictionary:
	if not t.has("id"):
		t["id"] = "~" + str(hash(JSON.stringify(t)))
	t["follow_only"] = true
	topics[str(t.id)] = t
	return t

func fact_title(id: String) -> String:
	var f: Dictionary = facts.get(id, {})
	return str(f.get("title", f.get("text", id)))

# Respostas que o jogador pode dar ao que acabou de ouvir (ids ou tópicos escritos ali mesmo)
func follow(env: Dictionary, next: Array) -> Array:
	var out: Array = []
	for item in next:
		var t := add(item) if item is Dictionary else get_topic(str(item))
		if not t.is_empty() and DialogueRules.check(t.get("requires", {}), env):
			out.append(t)
	return out

# Assuntos que o jogador pode puxar do nada, por prioridade
func roots(env: Dictionary) -> Array:
	var out: Array = []
	for id in _order:
		var t: Dictionary = topics[id]
		if not (str(id).begins_with("_") or bool(t.get("follow_only", false)) or bool(t.get("opens", false))) \
				and DialogueRules.check(t.get("requires", {}), env):
			out.append(t)
	out.sort_custom(func(a, b): return int(a.get("priority", 0)) > int(b.get("priority", 0)))
	return out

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
