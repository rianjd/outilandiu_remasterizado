extends RefCounted
class_name WorldMemory
# A "matriz": registro global apenas do que pode virar notícia no mundo (o
# jogador matou um ogro, morreu, foi denunciado, concluiu uma missão...).
# Ações comuns, como dash, caminhada, visita e conversa, não entram aqui.
# Nenhum NPC guarda
# cópia; cada um consulta a matriz e ela decide o que ele sabe:
#   - testemunha: estava perto quando aconteceu (sabe na hora);
#   - mesma vila: a fofoca corre e no dia seguinte a vila inteira sabe;
#   - feito grande (spread "world"): depois de alguns dias o continente sabe;
#   - vidente (mago, oráculo... ou knowledge "all_seeing"): sabe tudo do jogador.
# O log fica em GameData.world_log (vai no save).

const MAX_EVENTS := 600
const WITNESS_RANGE := 260.0       # px: quem estava perto viu
const VILLAGE_SPREAD_DAYS := 1     # fofoca da vila: no dia seguinte
const WORLD_SPREAD_DAYS := 3       # feito grande: chega longe em 3 dias
const ALLY_SPREAD_DAYS := 2        # vila aliada (mesma região ou "ally_a_b"): em 2 dias
const SEVERE := ["npc_dead", "boss_kill", "escort_fled", "judged", "quest_done", "hated"]  # viajam até aliadas
const SEER_ROLES := ["mage", "seer", "oracle", "witch", "sage", "priest"]
const SEER_TAGS := ["all_seeing", "player_deeds"]
const MATRIX_TYPES := [
	"kill", "boss_kill", "npc_dead", "crime_unseen", "crime_reported", "theft",
	"saved_npc", "helped", "deal", "surrender", "escort_fled", "judged",
	"quest_done", "world_event", "player_down", "hated", "introduced", "fed_village", "spied"
]

static func is_significant(type: String, _data: Dictionary = {}) -> bool:
	return type in MATRIX_TYPES

# Registra um evento. witnesses = ids de NPCs que viram. place = vila (id) ou
# região do continente onde aconteceu.
static func record(type: String, data: Dictionary, pos: Vector2, day: int, hour: float,
		witnesses: Array = [], spread := "") -> Dictionary:
	if not is_significant(type, data):
		return {}
	var place := place_at(pos)
	var ev := {
		"n": int(GameData.world_log_seq),
		"type": type,
		"day": day,
		"hour": snappedf(hour, 0.1),
		"place": place.id,
		"place_kind": place.kind,
		"pos": [roundi(pos.x), roundi(pos.y)],
		"data": data,
		"w": witnesses,
	}
	if spread != "":
		ev["spread"] = spread
	GameData.world_log_seq += 1
	GameData.world_log.append(ev)
	tally_add(ev)
	if GameData.world_log.size() > MAX_EVENTS:
		GameData.world_log = GameData.world_log.slice(GameData.world_log.size() - MAX_EVENTS)
	PlayerLog.from_world(ev)
	return ev

# Este NPC sabe deste evento?
static func knows(def: NpcDef, ev: Dictionary, today: int) -> bool:
	if not is_significant(str(ev.get("type", "")), ev.get("data", {})):
		return false
	if def.id in ev.get("w", []):
		return true
	if is_seer(def):
		return true
	var age := today - int(ev.get("day", today))
	if str(ev.get("place", "")) == def.village and age >= VILLAGE_SPREAD_DAYS:
		return true
	if str(ev.get("spread", "")) == "world" and age >= WORLD_SPREAD_DAYS:
		return true
	if age >= ALLY_SPREAD_DAYS and str(ev.get("type", "")) in SEVERE and allied(def.village, str(ev.get("place", ""))):
		return true
	return false

static func is_seer(def: NpcDef) -> bool:
	if def.role in SEER_ROLES:
		return true
	for t in SEER_TAGS:
		if t in def.knowledge:
			return true
	return false

# Eventos que o NPC sabe, do mais novo ao mais velho. type "" = todos;
# max_age < 0 = sem limite de idade.
static func known(def: NpcDef, today: int, type := "", max_age := -1, limit := 20) -> Array:
	var out: Array = []
	var log: Array = GameData.world_log
	for i in range(log.size() - 1, -1, -1):
		var ev: Dictionary = log[i]
		if not is_significant(str(ev.get("type", "")), ev.get("data", {})):
			continue
		if type != "" and str(ev.get("type", "")) != type:
			continue
		if max_age >= 0 and today - int(ev.get("day", today)) > max_age:
			break
		if knows(def, ev, today):
			out.append(ev)
			if out.size() >= limit:
				break
	return out

# Onde fica uma posição: dentro da elipse de uma vila/cidade, ou a região mais
# perto do manifesto do continente.
# ─── Índice da matriz (consulta em microssegundos) ─────────────────────────────
# GameData.world_tally[lugar][tipo] = {"n", "first", "last", "w" (spread world),
# "days": {dia: n} só dos últimos dias}. Nunca é truncado (o world_log é).
# known_counts(def) diz quantos eventos de cada tipo aquele NPC sabe, pela
# mesma regra de knows() (vila, aliadas, mundo, vidente), sem varrer o log.
const TALLY_DAYS := 4

static func tally_add(ev: Dictionary) -> void:
	var place := str(ev.get("place", ""))
	var type := str(ev.get("type", ""))
	var day := int(ev.get("day", 0))
	var byp: Dictionary = GameData.world_tally.get(place, {})
	var t: Dictionary = byp.get(type, {"n": 0, "first": day, "last": day, "w": 0, "days": {}})
	t.n = int(t.n) + 1
	t.last = maxi(int(t.last), day)
	if str(ev.get("spread", "")) == "world":
		t.w = int(t.w) + 1
	var days: Dictionary = t.days
	var k := str(day)
	days[k] = int(days.get(k, 0)) + 1
	for dk in days.keys():
		if int(dk) < day - TALLY_DAYS:
			days.erase(dk)
	byp[type] = t
	GameData.world_tally[place] = byp
	_cache.clear()

static var _cache := {}

# eventos do tipo naquele lugar com idade >= delay (dias)
static func _old_enough(t: Dictionary, today: int, delay: int) -> int:
	var n := int(t.n)
	for dk in t.days:
		if today - int(dk) < delay:
			n -= int(t.days[dk])
	return maxi(n, 0)

static func known_counts(def: NpcDef, today: int) -> Dictionary:
	var seer := is_seer(def)
	var key := "%s|%d|%s" % ["*" if seer else def.village, today, str(GameData.world_log_seq)]
	if _cache.has(key):
		return _cache[key]
	var out := {}
	for place in GameData.world_tally:
		var byp: Dictionary = GameData.world_tally[place]
		var same := str(place) == def.village
		var ally := not same and allied(def.village, str(place))
		for type in byp:
			var t: Dictionary = byp[type]
			var n := 0
			if seer:
				n = int(t.n)
			elif same:
				n = _old_enough(t, today, VILLAGE_SPREAD_DAYS)
			elif ally and str(type) in SEVERE:
				n = _old_enough(t, today, ALLY_SPREAD_DAYS)
			if n == 0 and int(t.w) > 0 and today - int(t.first) >= WORLD_SPREAD_DAYS:
				n = mini(int(t.w), _old_enough(t, today, WORLD_SPREAD_DAYS))
			if n > 0:
				out[type] = int(out.get(type, 0)) + n
				if not same:
					out["far:" + str(type)] = int(out.get("far:" + str(type), 0)) + n
	if _cache.size() > 64:
		_cache.clear()
	_cache[key] = out
	return out

# Vilas aliadas: mesma região do continente, ou world_flag "ally_a_b"; "war_a_b" desfaz.
static func allied(a: String, b: String) -> bool:
	if a == "" or b == "":
		return false
	if a == b:
		return true
	var f: Dictionary = GameData.world_flags
	if f.get("war_%s_%s" % [a, b], false) or f.get("war_%s_%s" % [b, a], false):
		return false
	if f.get("ally_%s_%s" % [a, b], false) or f.get("ally_%s_%s" % [b, a], false):
		return true
	var vs = GameData.world_manifest().get("villages", {})
	return vs is Dictionary and vs.has(a) and vs.has(b) and str(vs[a].get("region", "")) == str(vs[b].get("region", "?"))

# A vila mais perto de um ponto (dono de um lugar fora dela: mina, ruína...)
static func nearest_village(pos: Vector2) -> String:
	var best := ""
	var bd := INF
	var vs = GameData.world_manifest().get("villages", {})
	for id in (vs if vs is Dictionary else {}):
		var c = vs[id].get("center", [0, 0])
		var d := pos.distance_squared_to(Vector2(float(c[0]), float(c[1])))
		if str(vs[id].get("kind", "village")) == "village" and d < bd:
			bd = d
			best = str(id)
	return best

static func place_at(pos: Vector2) -> Dictionary:
	var m: Dictionary = GameData.world_manifest()
	var vs = m.get("villages", {})
	if vs is Dictionary:
		for id in vs:
			var v: Dictionary = vs[id]
			var c = v.get("center", [0, 0])
			var r = v.get("radius", [0, 0])
			var rx := float(r[0]) if r is Array else float(r)
			var ry := float(r[1]) if r is Array else float(r)
			var d := (pos - Vector2(float(c[0]), float(c[1])))
			if rx > 0 and ry > 0 and (d.x * d.x) / (rx * rx) + (d.y * d.y) / (ry * ry) <= 1.0:
				return {"id": str(id), "kind": str(v.get("kind", "village")), "name": place_name(str(id))}
	var best := {"id": "", "kind": "wild", "name": ""}
	var bd := INF
	for g in m.get("regions", []):
		var at = g.get("at", [0, 0])
		var dd := pos.distance_squared_to(Vector2(float(at[0]), float(at[1])))
		if dd < bd:
			bd = dd
			best = {"id": str(g.get("id", "")), "kind": "region", "name": str(g.get("name", ""))}
	return best

static func place_name(id: String) -> String:
	if id == "":
		return ""
	var m: Dictionary = GameData.world_manifest()
	var vs = m.get("villages", {})
	if vs is Dictionary and vs.has(id):
		var nm := str(vs[id].get("name", id))
		# vilas antigas guardam só o id: o nome bonito vem do VillageConfig
		return VillageConfig.display_name(id) if nm == id else nm
	for g in m.get("regions", []):
		if str(g.get("id", "")) == id:
			return str(g.get("name", id))
	return id

static func when_text(day: int, today: int) -> String:
	var a := today - day
	if a <= 0:
		return "hoje"
	if a == 1:
		return "ontem"
	return "há %d dias" % a
