extends RefCounted
class_name DialogueBank

const BANK_DIR := "res://data/dialogue/"
const ACTIONS_FILE := "res://data/dialogue/actions.json"

var _entries_by_intent: Dictionary = {}
var _actions: Dictionary = {} # id -> action def
var _rng := RandomNumberGenerator.new()

func _init() -> void:
	_rng.randomize()
	_load()

func _load() -> void:
	for fname in DirAccess.get_files_at(BANK_DIR):
		if not fname.begins_with("bank_") or not fname.ends_with(".json"):
			continue
		var pf := FileAccess.open(BANK_DIR + fname, FileAccess.READ)
		if pf == null:
			continue
		var data = JSON.parse_string(pf.get_as_text())
		if data is Dictionary:
			_entries_by_intent[data.get("intent", fname)] = data.get("entries", [])
	var af := FileAccess.open(ACTIONS_FILE, FileAccess.READ)
	if af:
		var ad = JSON.parse_string(af.get_as_text())
		if ad is Dictionary:
			for a in ad.get("actions", []):
				if a is Dictionary and a.has("id"):
					_actions[str(a.id)] = a

func intents() -> Array:
	return _entries_by_intent.keys()

func count(intent: String = "") -> int:
	if intent == "":
		var total := 0
		for k in _entries_by_intent:
			total += (_entries_by_intent[k] as Array).size()
		return total
	return (_entries_by_intent.get(intent, []) as Array).size()

func get_action(id: String) -> Dictionary:
	return _actions.get(id, {})

func actions_for_entry(e: Dictionary) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for id in e.get("actions", []):
		var a := get_action(str(id))
		if not a.is_empty():
			out.append(a)
		else:
			out.append({"id": str(id), "type": "unknown"})
	return out

# Tag da fala é exigência: a de noite, de guarda ou de uma espécie só sai com ela.
# Das que servem, vale mais a que diz mais sobre agora. -1 = não serve.
func _score(entry: Dictionary, ctx: Dictionary) -> int:
	var tags: Dictionary = entry.get("tags", {})
	return tags.size() if DialogueRules.check(tags, ctx) and DialogueRules.check(entry.get("conditions", {}), ctx) else -1

# Fala variada: sorteia (por peso) entre as que pontuam perto da melhor, evitando
# as ditas há pouco (`avoid`: id -> true). Se todas foram ditas, ignora `avoid`.
const SCORE_WINDOW := 1

func pick_fresh(intent: String, ctx: Dictionary, avoid: Dictionary, accept: Callable = Callable()) -> Dictionary:
	var pool: Array = _entries_by_intent.get(intent, [])
	if pool.is_empty():
		return {}
	var scored: Array = []
	var best := -1
	for e in pool:
		if accept.is_valid() and not accept.call(e):
			continue
		var s := _score(e, ctx)
		if s < 0:
			continue
		scored.append([s, e])
		best = maxi(best, s)
	if scored.is_empty():
		return {}
	var fresh: Array = []
	var any: Array = []
	for se in scored:
		if se[0] >= best - SCORE_WINDOW:
			any.append(se[1])
			if not avoid.has(str(se[1].get("id", ""))):
				fresh.append(se[1])
	var cands := fresh if not fresh.is_empty() else any
	var total := 0.0
	for e in cands:
		total += maxf(float(e.get("weight", 1)), 0.01)
	var roll := _rng.randf() * total
	for e in cands:
		roll -= maxf(float(e.get("weight", 1)), 0.01)
		if roll <= 0.0:
			return e
	return cands[cands.size() - 1]
