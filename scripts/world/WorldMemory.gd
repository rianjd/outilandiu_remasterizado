extends RefCounted
class_name WorldMemory
# A "matriz": registro global apenas do que pode virar notícia no mundo (o
# jogador matou um ogro, morreu, foi denunciado, concluiu uma missão...).
# Ações comuns, como dash, caminhada, visita e conversa, não entram aqui.
# Nenhum NPC guarda cópia: a matriz diz o que cada um sabe, e a notícia sai de
# QUEM VIU, nunca do lugar:
#   - testemunha: estava perto, com visão livre, na hora ("w" do fato);
#   - dela passa para a casa, o trabalho e os laços (bonds do NPC, valem nos
#     dois sentidos), depois para a praça da vila e para as vilas ligadas;
#   - quem morre antes de contar não conta;
#   - crime fora da vila dele é só notícia: poucos sabem e não espalham ("crime_fora");
#   - vidente (mago, oráculo... ou knowledge "all_seeing"): sabe tudo do jogador.
# Tempos, alcance e quanto cada fato dura: data/world/boatos.json.
# O log fica em GameData.world_log (vai no save); a hora em que cada pessoa
# soube sai da rede quando alguém pergunta e não é salva.

const MAX_EVENTS := 600
const WITNESS_RANGE := 260.0       # px: quem estava perto viu
const SEER_ROLES := ["mage", "seer", "oracle", "witch", "sage", "priest"]
const SEER_TAGS := ["all_seeing", "player_deeds"]
const MATRIX_TYPES := [
	"kill", "boss_kill", "npc_dead", "crime_unseen", "crime_reported", "theft",
	"saved_npc", "helped", "deal", "surrender", "escort_fled", "judged",
	"quest_done", "world_event", "player_down", "hated", "introduced", "fed_village", "spied", "promise_broken",
	"asked_flux", "perguntou", "estranhou", "agradou", "ofendeu", "presente", "avisado", "expulso", "verdade", "recado_torto", "agua", "passou", "tumulo_pegou", "tumulo_deixou", "nome_certo", "defendeu",
	"vida_acabou", "herdou", "recuperou", "cacou", "perdeu_bicho", "favor", "carroca"
]
const RULES := "res://data/world/boatos.json"

static var _rules := {}
static func rules() -> Dictionary:
	if _rules.is_empty():
		_rules = JSON.parse_string(FileAccess.get_file_as_string(RULES))
		for k in _rules.fatos:
			_rules.fatos[k] = _rules.padrao.merged(_rules.fatos[k], true)
	return _rules

# Regra do fato: "tipo:motivo", senão "tipo", senão a padrão
static func rule(ev: Dictionary) -> Dictionary:
	var f: Dictionary = rules().fatos
	var t := str(ev.get("type", ""))
	var d: Dictionary = ev.get("data", {})
	return f.get("%s:%s" % [t, str(d.get("reason", d.get("event", "")))], f.get(t, rules().padrao))

static func hour_of(ev: Dictionary) -> float:
	return float(ev.get("day", 0)) * 24.0 + float(ev.get("hour", 0.0))

static func is_significant(type: String, _data: Dictionary = {}) -> bool:
	return type in MATRIX_TYPES

# Tipos que contam algo que aconteceu na vila, não um feito do jogador
const NOT_PLAYER := ["world_event", "hated"]

# O feito é do jogador? ("by" = outro autor: guarda, desconhecido)
static func by_player(ev: Dictionary) -> bool:
	return not str(ev.get("type", "")) in NOT_PLAYER and str(ev.get("data", {}).get("by", "")) in ["", "player"]

# Interessa a quem fala com o jogador: feito dele, ou algo de que desconfiam dele
static func about_player(ev: Dictionary) -> bool:
	return by_player(ev) or str(ev.data.get("suspect", "")) == "player"

# Registra um evento. witnesses = ids de NPCs que viram.
static func record(type: String, data: Dictionary, pos: Vector2, day: int, hour: float, witnesses: Array = []) -> Dictionary:
	if not is_significant(type, data):
		return {}
	var place := place_at(pos)
	var ev := {
		"n": int(GameData.world_log_seq),
		"type": type,
		"day": day,
		"hour": floorf(hour * 10.0) / 10.0,      # para baixo: ninguém sabe do que ainda não aconteceu
		"place": place.id,
		"place_kind": place.kind,
		"pos": [roundi(pos.x), roundi(pos.y)],
		"data": data,
		"w": witnesses,
	}
	GameData.world_log_seq += 1
	GameData.world_log.append(ev)
	_heard.erase(int(ev.n))
	_views.clear()
	if GameData.world_log.size() > MAX_EVENTS:
		prune(hour_of(ev))
	PlayerLog.from_world(ev)
	return ev

# ─── Rede de pessoas: por onde a notícia anda ────────────────────────────────
static var _people := {}     # id -> {d: NpcDef, v: vila, g: [[grupo, horas]], l: {id: horas}, conta, ouve}
static var _groups := {}     # casa, trabalho ou vila -> [ids]
static var _died := {}       # id -> hora (absoluta) em que morreu
static var _heard := {}      # n do fato -> {"t": {id: hora}, "last": última hora}
static var _views := {}      # consultas prontas (known)

# Jogo novo ou save carregado: nada do que foi calculado vale mais
# As consultas prontas não valem mais (o registro foi mexido por fora)
static func forget_views() -> void:
	_views.clear()

static func reset() -> void:
	_heard.clear()
	_views.clear()
	_died.clear()

static func add_person(d: NpcDef) -> void:
	var r: Dictionary = rules().rede
	var soc := clampf(float(d.personality.get("sociability", 0.5)), 0.0, 1.0)
	var p := {"d": d, "v": d.village, "g": [], "l": _people.get(d.id, {}).get("l", {}),
		"conta": lerpf(r.praca_conta[1], r.praca_conta[0], soc), "ouve": lerpf(r.praca_ouve[1], r.praca_ouve[0], soc)}
	# mora junto; trabalha no mesmo lugar ou tem o mesmo ofício na vila
	var work := d.work_building if d.work_building != "" else ("%s:%s" % [d.village, d.role] if d.role != "villager" else "")
	for g in [["casa:" + d.building, d.building, r.casa], ["trabalho:" + work, work, r.trabalho], ["vila:" + d.village, d.village, p.ouve]]:
		if str(g[1]) == "":
			continue
		if not _groups.has(g[0]):
			_groups[g[0]] = []
		if not d.id in _groups[g[0]]:
			_groups[g[0]].append(d.id)
		if not str(g[0]).begins_with("vila:"):
			p.g.append([g[0], float(g[2])])
	_people[d.id] = p
	for other in d.bonds:
		p.l[other] = float(r.lacos.get(d.bonds[other].kind, r.lacos.padrao))
		if not _people.has(other):
			_people[other] = {"v": "", "g": [], "l": {}, "conta": 0.0, "ouve": 0.0}
		_people[other].l[d.id] = p.l[other]      # laço vale nos dois sentidos

# Quem mora com ele e quem tem laço com ele
static func proximos(id: String) -> Array:
	var p: Dictionary = _people.get(id, {})
	var out: Array = p.get("l", {}).keys()
	for g in p.get("g", []):
		if str(g[0]).begins_with("casa:"):
			out += _groups[g[0]]
	return out

static func bound(a: String, b: String) -> bool:
	return _people.get(a, {}).get("l", {}).has(b)

static func remove_person(id: String) -> void:
	_people.erase(id)
	for g in _groups:
		_groups[g].erase(id)

static func clear_people() -> void:
	_people.clear()
	_groups.clear()

# Morreu: o que ainda não tinha contado morre junto
static func person_died(id: String, at: float) -> void:
	_died[id] = at
	_views.clear()
	for n in _heard.keys():
		if float(_heard[n].last) > at:
			_heard.erase(n)

# Quem morreu neste fato ("" = ninguém)
static func who_died(ev: Dictionary) -> String:
	var d: Dictionary = ev.data
	if str(ev.type) == "npc_dead" or str(ev.type) == "crime_unseen" and str(d.get("reason", "")) == "kill_npc":
		return str(d.get("npc", ""))
	return str(d.get("actor", "")) if bool(d.get("dead", false)) else ""

# Vila de onde o fato é: a dita nele, ou a do lugar ("" = no mato)
static func town_of(ev: Dictionary) -> String:
	return str(ev.data.get("village", "" if str(ev.get("place_kind", "")) in ["region", "wild"] else ev.get("place", "")))

# Vila do crime do jogador ("" = não é crime, ou não há vila): a do fato; no mato, a da vítima
static func crime_town(ev: Dictionary) -> String:
	if not bool(rule(ev).get("crime", false)) or not str(ev.data.get("by", "")) in ["", "player"]:
		return ""
	var town := town_of(ev)
	return town if _groups.has("vila:" + town) else str(_people.get(str(ev.data.get("npc", "")), {}).get("v", ""))

# Para este NPC é crime de outro lugar, e o morto não era da gente dele
static func foreign_crime(def: NpcDef, ev: Dictionary) -> bool:
	var home := crime_town(ev)
	return home != "" and def.village != home and not bound(def.id, who_died(ev))

# Ofício que recebe notícia de crime de outra vila: 1 em cada N do ofício na vila
# (para cima), sempre os mesmos
static func _official(id: String) -> bool:
	var d: NpcDef = _people.get(id, {}).get("d")
	var n := int(rules().crime_fora.oficios.get(d.role if d else "", 0))
	if n <= 0:
		return false
	var colegas: Array = _groups.get("vila:" + d.village, []).filter(func(x): return _people[x].d.role == d.role)
	colegas.sort_custom(func(a, b): return str(a).hash() < str(b).hash())
	return colegas.find(id) < (colegas.size() + n - 1) / n

# Papel deste NPC no fato ("" = não participou; save antigo não tem papéis)
static func papel(ev: Dictionary, id: String) -> String:
	return str(ev.data.get("papeis", {}).get(id, ""))

# Hora em que cada pessoa (e cada praça, "vila:x") soube do fato. É um caminho
# mais curto pela rede a partir das testemunhas; ~1 ms por fato, uma vez só.
static func heard(ev: Dictionary) -> Dictionary:
	var n := int(ev.get("n", -1))
	if _heard.has(n):
		return _heard[n].t
	var ru := rule(ev)
	var r: Dictionary = rules().rede
	var t0 := hour_of(ev) + float(ru.get("descobre", 0))
	var limit := INF if int(ru.dias) == 0 else t0 + float(ru.dias) * 24.0
	var reach := ["perto", "vila", "ligadas", "mundo"].find(str(ru.alcance))
	var kin: Dictionary = _people.get(who_died(ev), {}).get("l", {})      # quem precisa saber desta morte
	var home := crime_town(ev)
	var w: Array = ev.get("w", [])
	# gente de fora da vila do crime (a praça de lá também): sabe pouca e não passa adiante
	var away := func(who: String) -> bool:
		if home == "":
			return false
		return who.substr(5) != home if who.begins_with("vila:") else _people.get(who, {}).get("v", home) != home
	var t := {}
	var done := {}
	var line := {}          # hora -> [quem soube]
	var last := t0
	var tell := func(who: String, at: float) -> void:
		if at > limit or float(t.get(who, INF)) <= at or float(_died.get(who, INF)) <= at:
			return
		if away.call(who) and (who.begins_with("vila:") or not (who in w or kin.has(who) or _official(who))):
			return
		t[who] = at
		var h := int(at)
		if not line.has(h):
			line[h] = []
		line[h].append(who)
	for id in w:
		tell.call(str(id), t0)
	if bool(ru.get("publico", false)):
		var actor := str(ev.data.get("actor", ""))
		if actor != "":
			tell.call(actor, t0)
		if town_of(ev) != "":
			tell.call("vila:" + town_of(ev), t0)
	while not line.is_empty():
		var h: int = line.keys().min()
		var now: Array = line[h]
		var i := 0
		while i < now.size():      # quem soube nesta hora pode contar a outro na mesma hora
			var who: String = now[i]
			i += 1
			if done.has(who):
				continue
			done[who] = true
			var at := float(t[who])
			last = maxf(last, at)
			if who.begins_with("vila:"):
				var vid := who.substr(5)
				for id in _groups.get(who, []):
					tell.call(id, at + float(_people[id].ouve))
				if reach >= 2:
					for g in _groups:
						if g != who and str(g).begins_with("vila:"):
							var linked := allied(vid, str(g).substr(5))
							if linked or reach == 3:
								tell.call(g, at + float(r.ligada if linked else r.mundo))
					if vid == home:      # às outras vilas só chega a quem manda e a parte da guarda
						for id in _people:
							var v := str(_people[id].v)
							if v != "" and v != home and _official(id) and (reach == 3 or allied(home, v)):
								tell.call(id, at + float(r.ligada if allied(home, v) else r.mundo))
				continue
			var p: Dictionary = _people.get(who, {})
			if p.is_empty():
				continue
			var dies := float(_died.get(who, INF))
			if away.call(who):      # só quem viu leva de volta à praça do crime
				if who in w and reach >= 1 and at + p.conta < dies:
					tell.call("vila:" + home, at + p.conta)
				continue
			for g in p.g:
				if not done.has(g[0]) and at + g[1] < dies:
					done[g[0]] = true
					for id in _groups[g[0]]:
						tell.call(id, at + g[1])
			for ties in [p.l, kin]:
				for id in ties:
					var d: float = ties[id] + (float(r.viagem) if _people[id].v != p.v else 0.0)
					if at + d < dies:
						tell.call(id, at + d)
			if reach >= 1 and p.v != "" and at + p.conta < dies:
				tell.call("vila:" + p.v, at + p.conta)
		line.erase(h)
	_heard[n] = {"t": t, "last": last}
	return t

# Este NPC sabe deste fato na hora `at` (dia * 24 + hora)?
static func knows(def: NpcDef, ev: Dictionary, at: float) -> bool:
	if not is_significant(str(ev.get("type", "")), ev.get("data", {})) or at < hour_of(ev):
		return false
	if def.id in ev.get("w", []) and at >= hour_of(ev) + float(rule(ev).get("descobre", 0)):
		return true
	if is_seer(def):
		return true
	var t := heard(ev)
	return at >= float(t.get(def.id, INF)) or not _people.has(def.id) \
		and at >= float(t.get("vila:" + def.village, INF)) + float(rules().rede.praca_ouve[1])

# 1 = acabou de acontecer, 0 = ninguém mais lembra; o que é para sempre só esfria
static func freshness(ev: Dictionary, at: float) -> float:
	var age := (at - hour_of(ev)) / 24.0
	var days := float(rule(ev).dias)
	return 1.0 / (1.0 + age / 20.0) if days == 0.0 else clampf(1.0 - age / days, 0.0, 1.0)

# Tira o que já foi esquecido; ainda cheio, sai o mais leve e mais velho
static func prune(at: float) -> void:
	var keep: Array = GameData.world_log.filter(func(ev): return remembered(ev, at))
	if keep.size() > MAX_EVENTS:
		var rank := keep.duplicate()
		rank.sort_custom(func(a, b):
			var wa := float(rule(a).peso)
			var wb := float(rule(b).peso)
			return hour_of(a) < hour_of(b) if wa == wb else wa < wb)
		var out := {}
		for ev in rank.slice(0, keep.size() - MAX_EVENTS * 9 / 10):      # folga: não corta a cada fato novo
			out[int(ev.n)] = true
		keep = keep.filter(func(ev): return not out.has(int(ev.n)))
	if keep.size() == GameData.world_log.size():
		return
	GameData.world_log = keep
	_views.clear()
	var ns := {}
	for ev in keep:
		ns[int(ev.n)] = true
	for n in _heard.keys():
		if not ns.has(n):
			_heard.erase(n)

# Alguém ainda lembra?
static func remembered(ev: Dictionary, at: float) -> bool:
	var days := int(rule(ev).dias)
	return days == 0 or at - hour_of(ev) <= days * 24.0

static func is_seer(def: NpcDef) -> bool:
	if def.role in SEER_ROLES:
		return true
	for t in SEER_TAGS:
		if t in def.knowledge:
			return true
	return false

# O que o NPC sabe e ainda lembra, do mais novo ao mais velho. type "" = todos
static func known(def: NpcDef, at: float, type := "") -> Array:
	var key := "%s|%d" % [def.id if def.id != "" else str(def.get_instance_id()), int(at * 4.0)]
	if not _views.has(key):
		if _views.size() > 64:
			_views.clear()
		var all: Array = []
		var log: Array = GameData.world_log
		for i in range(log.size() - 1, -1, -1):
			if remembered(log[i], at) and knows(def, log[i], at):
				all.append(log[i])
		_views[key] = {"log": log.size(), "seq": GameData.world_log_seq, "evs": all}
	var v: Dictionary = _views[key]
	if v.log != GameData.world_log.size() or v.seq != GameData.world_log_seq:      # log trocado por fora
		_views.erase(key)
		return known(def, at, type)
	return v.evs if type == "" else v.evs.filter(func(e): return str(e.type) == type)

# Quantos feitos do jogador de cada tipo o NPC conhece; "far:tipo" = de outra vila
static func known_counts(def: NpcDef, at: float) -> Dictionary:
	var out := {}
	for ev in known(def, at):
		if by_player(ev):
			out[ev.type] = int(out.get(ev.type, 0)) + 1
			if town_of(ev) != "" and town_of(ev) != def.village:
				out["far:" + ev.type] = int(out.get("far:" + ev.type, 0)) + 1
	return out

# Fama do jogador aos olhos deste NPC, só pelo que ele sabe:
# {"good", "bad", "score", "from": vila que mais pesou, "deed": ato que mais pesou}
static func fame(def: NpcDef, at: float) -> Dictionary:
	var good := 0.0
	var bad := 0.0
	var places := {}
	var deeds := {}
	for ev in known(def, at):
		var f := float(rule(ev).get("fama", 0.0)) if by_player(ev) else 0.0
		if f == 0.0:
			continue
		good += maxf(f, 0.0)
		bad += maxf(-f, 0.0)
		places[town_of(ev)] = float(places.get(town_of(ev), 0.0)) + absf(f)
		deeds[ev.type] = float(deeds.get(ev.type, 0.0)) + absf(f)
	var top := func(d: Dictionary) -> String:
		return "" if d.is_empty() else str(d.keys().reduce(func(a, b): return b if d[b] > d[a] else a))
	return {"good": good, "bad": bad, "score": good - bad, "from": top.call(places), "deed": top.call(deeds)}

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
	var g := region_at(pos)
	return {"id": str(g.id), "kind": "region", "name": str(g.name)} if not g.is_empty() else {"id": "", "kind": "wild", "name": ""}

# Região do ponto ({id, name, biome, at}): mapa pequeno do manifesto, uma letra por célula
static func region_at(pos: Vector2) -> Dictionary:
	var m: Dictionary = GameData.world_manifest()
	var map: Dictionary = m.get("region_map", {})
	if map.is_empty():
		return {}
	var c := Vector2i((pos / float(map.step)).floor())
	var row := str(map.rows[clampi(c.y, 0, map.rows.size() - 1)])
	return m.regions[row.unicode_at(clampi(c.x, 0, row.length() - 1)) - 97]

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
