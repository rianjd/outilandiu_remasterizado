extends RefCounted
class_name DialogueRules
# Condições de conversa (mesmo vocabulário em topics.json `requires`/`when` e em
# `conditions` das falas dos bancos). `env` é o contexto montado pelo NpcManager
# (NpcManager.env): tags de sempre + estado do NPC (trust, talk_days, asked,
# flags...) + do jogador (knows, world_flags). Formato: docs/systems/NPC_DIALOGUE_SYSTEM.md

const RELATION_ORDER := ["stranger", "acquaintance", "friend", "close"]

static func check(cond, env: Dictionary) -> bool:
	if not cond is Dictionary:
		return true
	for k in cond:
		if not _one(str(k), cond[k], env):
			return false
	return true

# Ouviu nesta vida: o que se lembra de outra não fecha a conversa que ensina de novo
static func _ouviu(fato) -> bool:
	return fato != null and (not fato is Dictionary or int(fato.get("vida", 1)) == GameData.life)

static func _rank(label: String) -> int:
	return RELATION_ORDER.find(label)

static func _one(key: String, want, env: Dictionary) -> bool:
	match key:
		"relation_min":
			var r := _rank(str(env.get("relation", "stranger")))
			return r >= 0 and r >= _rank(str(want))
		"not_npc_id":
			return not str(env.get("npc_id", "")) in want
		"relation_max":
			var r := _rank(str(env.get("relation", "stranger")))
			return r >= 0 and r <= _rank(str(want))
		"trust_min":
			return int(env.get("trust", 0)) >= int(want)
		"trust_max":
			return int(env.get("trust", 0)) <= int(want)
		"talk_days_min":
			return int(env.get("talk_days", 0)) >= int(want)
		"talk_days_max":
			return int(env.get("talk_days", 0)) <= int(want)
		"asked":
			return _all(want, func(t): return int(_asked(env, t).get("n", 0)) > 0)
		"not_asked":
			return _all(want, func(t): return int(_asked(env, t).get("n", 0)) == 0)
		"asked_today":
			return _all(want, func(t): return int(_asked(env, t).get("day", -1)) == int(env.get("today", 0)))
		"not_asked_today":
			return _all(want, func(t): return int(_asked(env, t).get("day", -1)) != int(env.get("today", 0)))
		"knows":
			var kn: Dictionary = env.get("knows", {})
			return _all(want, func(f): return kn.has(str(f)))
		"not_knows":
			var kn: Dictionary = env.get("knows", {})
			return _all(want, func(f): return not _ouviu(kn.get(str(f))))
		"descobriu", "entende", "ligou", "intriga":      # registros do Discovery: tem todos
			var rg: Dictionary = env.get(key, {})
			return _all(want, func(x): return rg.has(str(x)))
		"flag":
			return _flags_match(want, env.get("flags", {}))
		"not_flag":
			return not want is Dictionary or (want as Dictionary).is_empty() or not _flags_any(want, env.get("flags", {}))
		"tag":            # o jogador já fez algo marcado com essa tag (PlayerLog.has_tag)
			var tg: Dictionary = env.get("player_tags", {})
			return _all(want, func(t): return tg.has(str(t)))
		"not_tag":
			var tg: Dictionary = env.get("player_tags", {})
			return _all(want, func(t): return not tg.has(str(t)))
		"world_flag":
			return _flags_match(want, env.get("world_flags", {}))
		"not_world_flag":
			return not want is Dictionary or (want as Dictionary).is_empty() or not _flags_any(want, env.get("world_flags", {}))
		"flag_dias_min":   # {"marca": n}: ligada há n dias de jogo ou mais (sem dia anotado, é antiga)
			var wf: Dictionary = env.get("world_flags", {})
			for f in want:
				if not wf.has(f) or int(env.get("today", 0)) - int(wf.get("dias", {}).get(f, -9999)) < int(want[f]):
					return false
			return true
		"chance":
			return randf() < float(want)
		"player_hp_below":
			return float(env.get("player_hp_pct", 1.0)) < float(want)
		"player_has":
			# {"WOOD": 3} (nome de ItemConfig.ID) ou {"105": 1}
			var pl = env.get("_player")
			if pl == null or not want is Dictionary:
				return false
			for k in want:
				var id := int(k) if str(k).is_valid_int() else int(ItemConfig.ID.get(str(k).to_upper(), -1))
				if id < 0 or int(pl.call("item_total", id)) < int(want[k]):
					return false
			return true
		"village_rep_min":
			return int(env.get("village_rep", 0)) >= int(want)
		"village_rep_max":
			return int(env.get("village_rep", 0)) <= int(want)
		"knows_event_min":   # {"npc_dead": 1}: o NPC sabe (matriz) de ao menos n eventos do tipo
			var kc: Dictionary = env.get("known_counts", {})
			for t in want:
				if int(kc.get(str(t), 0)) < int(want[t]):
					return false
			return true
		"knows_event_max":
			var kc2: Dictionary = env.get("known_counts", {})
			for t in want:
				if int(kc2.get(str(t), 0)) > int(want[t]):
					return false
			return true
		"fame_min":      # fama (boa - má) vista desta vila, contando as aliadas
			return float(env.get("fame", 0)) >= float(want)
		"fame_max":
			return float(env.get("fame", 0)) <= float(want)
		"fame_good_min":
			return float(env.get("fame_good", 0)) >= float(want)
		"fame_bad_min":
			return float(env.get("fame_bad", 0)) >= float(want)
		"fame_from_other":   # a fama veio de outra vila (aliada)
			return (str(env.get("fame_from", "")) not in ["", str(env.get("village", ""))]) == bool(want)
		"fame_deed":
			return str(env.get("fame_deed", "")) in (want if want is Array else [want])
		"player_money_min":
			return int(env.get("player_money", 0)) >= int(want)
		"days_since_talk_min":
			return int(env.get("days_since_talk", 0)) >= int(want)
	# missões (QuestRules): quest, quest_node, quest_var_min, var_min...
	var qr = QuestRules.check_key(key, want, env)
	if qr != null:
		return bool(qr)
	# not_<condição>: o contrário dela
	if key.begins_with("not_"):
		return not _one(key.trim_prefix("not_"), want, env)
	# <valor>_min e <valor>_max: qualquer número do contexto
	for lim in ["_min", "_max"]:
		if key.ends_with(lim) and env.has(key.trim_suffix(lim)):
			var v := float(env[key.trim_suffix(lim)])
			return v >= float(want) if lim == "_min" else v <= float(want)
	# genérico: valor do contexto igual (ou dentro da lista)
	if not env.has(key):
		return false
	var got = env[key]
	# o NPC tem uma lista (knowledge, values, bonds...): basta um em comum
	if got is Array:
		for w in (want if want is Array else [want]):
			for g in got:
				if _same(g, w):
					return true
		return false
	if want is Array:
		for w in want:
			if _same(got, w):
				return true
		return false
	return _same(got, want)

static func _same(a, b) -> bool:
	if typeof(a) == TYPE_BOOL or typeof(b) == TYPE_BOOL:
		return bool(a) == bool(b)
	# JSON lê número como float (1.0); o contexto pode ter int (1)
	if typeof(a) in [TYPE_INT, TYPE_FLOAT] and typeof(b) in [TYPE_INT, TYPE_FLOAT]:
		return is_equal_approx(float(a), float(b))
	return str(a) == str(b)

static func _all(want, f: Callable) -> bool:
	var arr: Array = want if want is Array else [want]
	for x in arr:
		if not f.call(str(x)):
			return false
	return true

static func _asked(env: Dictionary, topic: String) -> Dictionary:
	var a: Dictionary = env.get("asked", {})
	var v = a.get(topic, {})
	return v if v is Dictionary else {}

static func _flags_match(want, flags) -> bool:
	if not want is Dictionary:
		return true
	var f: Dictionary = flags if flags is Dictionary else {}
	for k in want:
		if not _same(f.get(k, false), want[k]):
			return false
	return true

static func _flags_any(want: Dictionary, flags) -> bool:
	var f: Dictionary = flags if flags is Dictionary else {}
	for k in want:
		if _same(f.get(k, false), want[k]):
			return true
	return false
