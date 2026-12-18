extends RefCounted
class_name DialogueBank

const BANK_DIR := "res://data/dialogue/"
const INDEX_FILE := "res://data/dialogue/index.json"
const ACTIONS_FILE := "res://data/dialogue/actions.json"

var _entries_by_intent: Dictionary = {}
var _actions: Dictionary = {} # id -> action def
var _index: Dictionary = {}
var _rng := RandomNumberGenerator.new()

func _init() -> void:
	_rng.randomize()
	_load()

func _load() -> void:
	var f := FileAccess.open(INDEX_FILE, FileAccess.READ)
	if f:
		var idx = JSON.parse_string(f.get_as_text())
		_index = idx if idx is Dictionary else {}
	# arquivos do índice + qualquer bank_<intent>.json novo que ainda não esteja nele
	var files: Array = []
	for fname in _index.get("files", []):
		files.append(str(fname))
	for fname in DirAccess.get_files_at(BANK_DIR):
		if fname.begins_with("bank_") and fname.ends_with(".json") and fname != "bank_all.json" and not fname in files:
			files.append(fname)
	for fname in files:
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

func pick(intent: String, ctx: Dictionary = {}, seed: int = -1) -> Dictionary:
	var pool: Array = _entries_by_intent.get(intent, [])
	if pool.is_empty():
		return {}
	var rng := _rng
	if seed >= 0:
		rng = RandomNumberGenerator.new()
		rng.seed = seed
	var best_score := -999999.0
	var candidates: Array = []
	for e in pool:
		var s := _score(e, ctx)
		if s < -1000:
			continue
		if s > best_score:
			best_score = s
			candidates = [e]
		elif s == best_score:
			candidates.append(e)
	if candidates.is_empty():
		return {}
	var total_w := 0.0
	for e in candidates:
		total_w += maxf(float(e.get("weight", 1)), 0.01)
	var roll := rng.randf() * total_w
	var acc := 0.0
	for e in candidates:
		acc += maxf(float(e.get("weight", 1)), 0.01)
		if roll <= acc:
			return e
	return candidates[candidates.size() - 1]

func pick_many(intent: String, ctx: Dictionary = {}, n: int = 3, seed: int = -1) -> Array:
	var out: Array = []
	var used := {}
	var base_seed := seed
	for i in range(n):
		var s := base_seed + i * 1013 if base_seed >= 0 else -1
		var e := _pick_excluding(intent, ctx, used, s)
		if e.is_empty():
			break
		out.append(e)
		used[e.get("id", str(i))] = true
	return out

func _pick_excluding(intent: String, ctx: Dictionary, used: Dictionary, seed: int) -> Dictionary:
	var pool: Array = _entries_by_intent.get(intent, [])
	if pool.is_empty():
		return {}
	var rng := _rng
	if seed >= 0:
		rng = RandomNumberGenerator.new()
		rng.seed = seed
	var best_score := -999999.0
	var candidates: Array = []
	for e in pool:
		if used.has(e.get("id", "")):
			continue
		var s := _score(e, ctx)
		if s < -1000:
			continue
		if s > best_score:
			best_score = s
			candidates = [e]
		elif s == best_score:
			candidates.append(e)
	if candidates.is_empty():
		return {}
	var total_w := 0.0
	for e in candidates:
		total_w += maxf(float(e.get("weight", 1)), 0.01)
	var roll := rng.randf() * total_w
	var acc := 0.0
	for e in candidates:
		acc += maxf(float(e.get("weight", 1)), 0.01)
		if roll <= acc:
			return e
	return candidates[candidates.size() - 1]

func _score(entry: Dictionary, ctx: Dictionary) -> float:
	if not DialogueRules.check(entry.get("conditions", {}), ctx):
		return -999999.0
	var tags: Dictionary = entry.get("tags", {})
	var score := 0.0
	for k in tags:
		if not ctx.has(k):
			continue
		var want = tags[k]
		var got = ctx[k]
		if typeof(want) == TYPE_ARRAY:
			if got in want:
				score += 2.0
			else:
				score -= 1.5
		else:
			if str(got) == str(want):
				score += 2.0
			else:
				score -= 1.5
	return score

# Fala variada: sorteia (por peso) entre as que pontuam perto da melhor, evitando
# as ditas há pouco (`avoid`: id -> true). Se todas foram ditas, ignora `avoid`.
const SCORE_WINDOW := 2.0

func pick_fresh(intent: String, ctx: Dictionary, avoid: Dictionary, accept: Callable = Callable()) -> Dictionary:
	var pool: Array = _entries_by_intent.get(intent, [])
	if pool.is_empty():
		return {}
	var scored: Array = []
	var best := -999999.0
	for e in pool:
		if accept.is_valid() and not accept.call(e):
			continue
		var s := _score(e, ctx)
		if s < -1000:
			continue
		scored.append([s, e])
		best = maxf(best, s)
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
