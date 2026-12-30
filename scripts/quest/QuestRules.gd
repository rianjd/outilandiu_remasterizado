extends RefCounted
class_name QuestRules
# Condições sobre missões, no mesmo `when`/`requires` das conversas
# (DialogueRules chama check_key para chaves que começam com "quest").
# Dentro da própria missão (next/watch/objetivos "cond") valem também as
# chaves curtas var_min, var_max, obj_done, node_hours_min/max: o env traz _qid.

# null = não é chave de missão
static func check_key(key: String, want, env: Dictionary):
	match key:
		"quest":          # {"pocao": ["none", "active", "done", "failed"]}
			return _each(want, func(qid, v): return _in(status(qid), v))
		"quest_node":     # {"pocao": ["buscar"]} (só missão ativa)
			return _each(want, func(qid, v): return status(qid) == "active" and _in(node(qid), v))
		"quest_not_node":
			return _each(want, func(qid, v): return not (status(qid) == "active" and _in(node(qid), v)))
		"quest_ending":   # {"pocao": ["aprendiz"]}: o nó final por onde terminou
			return _each(want, func(qid, v): return _in(str(state(qid).get("ending", "")), v))
		"quest_visited":  # {"pocao": ["regatear"]}: passou por esse nó
			return _each(want, func(qid, v): return _all_in(v, state(qid).get("path", [])))
		"quest_not_visited":
			return _each(want, func(qid, v): return not _any_in(v, state(qid).get("path", [])))
		"quest_var_min":  # {"pocao.preco": 10}
			return _each(want, func(k, v): return _var(k) >= float(v))
		"quest_var_max":
			return _each(want, func(k, v): return _var(k) <= float(v))
		"quest_obj":      # {"pocao": ["erva"]}: objetivos cumpridos no nó atual
			return _each(want, func(qid, v): return _all_in(v, _done_objs(qid)))
		"quest_not_obj":
			return _each(want, func(qid, v): return not _any_in(v, _done_objs(qid)))
		"quest_actor":    # {"pocao": "curandeiro"}: este NPC é (ou pode ser) esse papel
			return _each(want, func(qid, v): return is_actor(qid, str(v), env))
		"quest_node_hours_min":
			return _each(want, func(qid, v): return node_hours(qid) >= float(v))
		"quest_node_hours_max":
			return _each(want, func(qid, v): return node_hours(qid) <= float(v))
		"quest_aberto":   # "id": o favor que está chamando agora (Favores)
			return _in(Favores.aberto, want)
		"quest_vez":      # {"favor": 2}: quantas vezes o favor já chegou
			return _each(want, func(qid, v): return Favores.vez(qid) == int(v))
		"quest_favor":    # {"favor": ["recusou", "ignorou"]}: como acabou o último pedido
			return _each(want, func(qid, v): return _in(str(Favores.feito(qid).get("fim", "")), v))
		# formas curtas, dentro da própria missão
		"var_min":
			return _each(want, func(k, v): return _var(str(env.get("_qid", "")) + "." + str(k)) >= float(v))
		"var_max":
			return _each(want, func(k, v): return _var(str(env.get("_qid", "")) + "." + str(k)) <= float(v))
		"obj_done":
			return _all_in(want, _done_objs(str(env.get("_qid", ""))))
		"obj_not_done":
			return not _any_in(want, _done_objs(str(env.get("_qid", ""))))
		"node_hours_min":
			return node_hours(str(env.get("_qid", ""))) >= float(want)
		"node_hours_max":
			return node_hours(str(env.get("_qid", ""))) <= float(want)
	return null

# "passos" da missão: {"flag": "nó"}. O que ela marca no mundo no meio do caminho só vale se esta
# tentativa passou pelo nó, ou se a missão terminou: o de outra vida se apaga.
static func confere_passos() -> void:
	for qid in QuestDB.all():
		if not status(str(qid)) in ["none", "active"]:
			continue
		var passos: Dictionary = QuestDB.get_quest(str(qid)).get("passos", {})
		for flag in passos:
			if not passos[flag] in state(str(qid)).get("path", []):
				GameData.world_flags.erase(flag)

static func state(qid: String) -> Dictionary:
	var s = GameData.quests.get(qid, {})
	return s if s is Dictionary else {}

static func status(qid: String) -> String:
	return str(state(qid).get("status", "none"))

static func node(qid: String) -> String:
	return str(state(qid).get("node", ""))

# Marca do mundo com o dia em que ligou (world_flags "dias"), para "flag_dias_min"
static func marca(flags: Dictionary) -> void:
	var dias: Dictionary = GameData.world_flags.get("dias", {})
	for f in flags:      # só a primeira vez que liga conta
		if not GameData.world_flags.has(f):
			dias[f] = int(QuestSystem.now_hours / 24.0)
	GameData.world_flags.merge(flags, true)
	GameData.world_flags["dias"] = dias

static func node_hours(qid: String) -> float:
	var st := state(qid)
	return QuestSystem.now_hours - float(st.get("node_since", QuestSystem.now_hours)) if not st.is_empty() else 0.0

# O NPC da conversa ocupa esse papel? Já ligado: só aquele NPC. Ainda livre:
# qualquer um que bata com o molde do ator (npc, role, village, species)
static func is_actor(qid: String, actor: String, env: Dictionary) -> bool:
	var bound = state(qid).get("actors", {}).get(actor)
	if bound != null:
		return str(bound) == str(env.get("npc_id", ""))
	var spec = QuestDB.get_quest(qid).get("actors", {}).get(actor)
	if not spec is Dictionary:
		return false
	return matches_actor(spec, env)

static func matches_actor(spec: Dictionary, env: Dictionary) -> bool:
	if spec.has("npc") and str(spec.npc) != str(env.get("npc_id", "")):
		return false
	for k in ["role", "village", "species"]:
		if spec.has(k) and not _in(str(env.get(k, "")), spec[k]):
			return false
	return true

static func _var(key: String) -> float:
	var parts := key.split(".", true, 1)
	if parts.size() < 2:
		return 0.0
	return float(state(parts[0]).get("vars", {}).get(parts[1], 0.0))

static func _done_objs(qid: String) -> Array:
	return state(qid).get("obj", {}).keys()

static func _each(want, f: Callable) -> bool:
	if not want is Dictionary:
		return false
	for k in want:
		if not f.call(str(k), want[k]):
			return false
	return true

static func _in(v: String, want) -> bool:
	return v in (want if want is Array else [want]).map(func(x): return str(x))

static func _all_in(want, have: Array) -> bool:
	for w in (want if want is Array else [want]):
		if not str(w) in have:
			return false
	return true

static func _any_in(want, have: Array) -> bool:
	for w in (want if want is Array else [want]):
		if str(w) in have:
			return true
	return false
