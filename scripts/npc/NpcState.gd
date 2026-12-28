extends RefCounted
class_name NpcState

var npc_id: String = ""
var mood: String = "neutral"
var relation_to_player: int = 0
var trust: int = 0                 # confiança 0..100 (começa desconfiado)
var talk_days: int = 0             # dias diferentes em que conversou com o jogador
var asked: Dictionary = {}         # tópico -> {"n": vezes, "day": último dia}
var health: float = 1.0
var alive: bool = true
var location: String = ""
var current_routine: String = ""
var flags: Dictionary = {}
var memory: Array[Dictionary] = []
var last_seen_playtime: float = 0.0

func to_dict() -> Dictionary:
	return {
		"npc_id": npc_id,
		"mood": mood,
		"relation_to_player": relation_to_player,
		"trust": trust,
		"talk_days": talk_days,
		"asked": asked.duplicate(true),
		"health": health,
		"alive": alive,
		"location": location,
		"current_routine": current_routine,
		"flags": flags.duplicate(true),
		"memory": memory.duplicate(true),
		"last_seen_playtime": last_seen_playtime,
	}

static func from_dict(d: Dictionary) -> NpcState:
	var s := NpcState.new()
	s.npc_id = str(d.get("npc_id", ""))
	s.mood = str(d.get("mood", "neutral"))
	s.relation_to_player = int(d.get("relation_to_player", 0))
	s.trust = int(d.get("trust", 0))
	s.talk_days = int(d.get("talk_days", 0))
	var ak = d.get("asked", {})
	s.asked = ak.duplicate(true) if ak is Dictionary else {}
	s.health = float(d.get("health", 1.0))
	s.alive = bool(d.get("alive", true))
	s.location = str(d.get("location", ""))
	s.current_routine = str(d.get("current_routine", ""))
	s.flags = d.get("flags", {}).duplicate(true)
	var mem = d.get("memory", [])
	s.memory = []
	for m in (mem if mem is Array else []):
		if m is Dictionary:
			s.memory.append(m.duplicate(true))
	s.last_seen_playtime = float(d.get("last_seen_playtime", 0.0))
	return s

# O que este NPC viveu com o jogador: {"type", "day", "x": vezes, "said": dia em
# que retomou o assunto, ...}. Repetiu no mesmo dia: soma. Lista cheia: sai a
# lembrança mais leve e mais velha (peso em data/world/boatos.json).
func remember(event: Dictionary, max_items: int = 20) -> void:
	for m in memory:
		if m.get("type") == event.get("type") and int(m.get("day", -1)) == int(event.get("day", -2)):
			m.merge(event, true)
			m["x"] = int(m.get("x", 1)) + 1
			return
	memory.append(event)
	if memory.size() > max_items:
		var out := 0
		for i in memory.size():
			if mem_weight(memory[i]) < mem_weight(memory[out]):
				out = i
		memory.remove_at(out)

static func mem_weight(m: Dictionary) -> float:
	return float(WorldMemory.rule({"type": m.get("type", ""), "data": m}).peso)

# A lembrança que pesa mais entre as que ainda não retomou. A de hoje só se for
# grave e já tiver acabado (ele não está lutando nem escoltando)
func unspoken(today: int, acabou := true) -> Dictionary:
	var best := {}
	var grave := float(WorldMemory.rules().mesmo_dia)
	for m in memory:
		if not m.has("said") and m.has("day") and (int(m.day) < today or acabou and int(m.day) == today and mem_weight(m) >= grave) \
				and (best.is_empty() or mem_weight(m) >= mem_weight(best)):
			best = m
	return best

func relation_label() -> String:
	if relation_to_player >= 30:
		return "close"
	if relation_to_player >= 12:
		return "friend"
	if relation_to_player >= 3:
		return "acquaintance"
	if relation_to_player <= -10:
		return "rival"
	return "stranger"

func mark_asked(topic: String, day: int) -> void:
	var a: Dictionary = asked.get(topic, {})
	var today := int(a.get("today", 0)) + 1 if int(a.get("day", -1)) == day else 1
	asked[topic] = {"n": int(a.get("n", 0)) + 1, "day": day, "today": today}

# Quantas vezes o jogador já perguntou isso hoje
func asked_today_n(topic: String, day: int) -> int:
	var a: Dictionary = asked.get(topic, {})
	return int(a.get("today", 1 if a.has("n") else 0)) if int(a.get("day", -1)) == day else 0
