extends Node
class_name WorldDirector
# Pilar 5: o mundo anda sozinho. Lê data/world/events.json (escrito pela IA de
# falas) e sorteia acontecimentos por vila, com seed (slot + dia + vila).
#   - Tick em jogo: quando vira o dia com o jogador numa vila, ela simula o
#     dia que passou (até max_events_per_day eventos).
#   - Simulação "offline": as outras vilas ficam paradas enquanto o jogador
#     está longe. Ao chegar, a vila simula os dias que passaram desde a última
#     vez (GameData.village_sim[vila].last_day), até offline_sim.max_total
#     eventos, e o jogo mostra "Enquanto você estava fora...".
# Cada acontecimento entra na matriz (WorldMemory, tipo "world_event") e os
# NPCs reagem pela fala world_reaction (NpcManager._village_event).
# Efeitos (data/world/events.json):
#   npc_died / remove_actor: só morre com CAUSA (monstro atacou a vila no mesmo
#     dia, ou já estava ferido há até 3 dias) e se não for protegido (líder,
#     protected_roles, NPC de missão ativa). Sem causa: vira ferimento grave.
#   spawn_visitor: forasteiro de verdade na vila por VISIT_DAYS dias.
#   add_actor: nasce um bebê (registro + flag "newborn" no pai/mãe).
#   item_lost: mercador fica sem estoque por 2 dias; outro morador só lamenta.
#   food_delta: comida da vila (-6..6) volta 1 por dia para 0. Fome (<= -3)
#     paga o dobro por comida; fartura (>= 3) paga metade.
# Tudo entra na matriz como "world_event" (data.dead/visitor/baby/stolen).

const PATH := "res://data/world/events.json"
const POLL := 1.0
const VISIT_DAYS := 3
const FOOD_MAX := 6
const VISITOR_NAMES_M := ["Anselmo", "Bento", "Caio", "Davi", "Elias", "Feliciano", "Gaspar", "Hugo"]
const VISITOR_NAMES_F := ["Aurora", "Benta", "Clara", "Dora", "Eva", "Flora", "Graça", "Inês"]
const BABY_NAMES := ["Tito", "Lia", "Nino", "Mel", "Rui", "Bia", "Téo", "Nina"]

var world: Node
var npcs: Node        # NpcManager
var player: Node
var events: Array = []
var visitantes: Array = []   # gente certa que uma vila recebe (events.json)
var cfg := {"max_events_per_day": 2, "max_total": 12}
var _t := 0.0
var _here := ""       # vila onde o jogador está ("" = fora de vila)

func setup(w: Node, mgr: Node, p: Node) -> void:
	world = w
	npcs = mgr
	player = p
	var f := FileAccess.open(PATH, FileAccess.READ)
	if f == null:
		push_warning("WorldDirector: sem %s" % PATH)
		return
	var d = JSON.parse_string(f.get_as_text())
	if d is Dictionary:
		events = d.get("events", [])
		visitantes = d.get("visitantes", [])
		WorldPlaces.resolve(visitantes)     # quem tem "at"+"off" ganha x e y
		for c in visitantes:                # quem já veio, num save antigo, fica com o visual de agora
			if c.has("missao") and GameData.world_actors.has(str(c.id)):
				GameData.world_actors[str(c.id)].def.look = c.get("look", {})
		var o = d.get("offline_sim", {})
		if o is Dictionary:
			cfg.merge(o, true)

func _process(delta: float) -> void:
	_t += delta
	if _t < POLL or events.is_empty() or npcs == null or not npcs.loaded:
		return
	_t = 0.0
	_garantidos()
	var inside: bool = world.has_method("is_in_interior") and world.is_in_interior()
	var vid := _here if inside else str(npcs.village_at(player.global_position))
	var arrived := vid != _here
	_here = vid
	if vid == "" or not npcs.villages.has(vid):
		return
	var today: int = npcs.day_number()
	var vs := sim_state(vid, today)
	var days := today - int(vs.last_day)
	if days <= 0:
		return
	var got := simulate(vid, int(vs.last_day) + 1, today, arrived)
	if got.is_empty():
		return
	if arrived:
		_away_notice(vid, got)
	else:
		get_tree().call_group("hud", "show_toast", "Notícia em %s: %s" % [WorldMemory.place_name(vid), event_text(got[got.size() - 1])])

func sim_state(vid: String, today: int) -> Dictionary:
	if not GameData.village_sim.has(vid):
		# primeira vez: começa hoje, sem atraso inventado
		GameData.village_sim[vid] = {"last_day": today, "last_playtime": GameData.playtime, "food": 0}
	return GameData.village_sim[vid]

# Simula os dias [from_day, to_day] da vila. Devolve os eventos registrados.
func simulate(vid: String, from_day: int, to_day: int, offline := false) -> Array:
	var vs: Dictionary = GameData.village_sim[vid]
	var per_day := int(cfg.get("max_events_per_day", 2))
	var max_total := int(cfg.get("max_total", 12))
	var out: Array = []
	var v: Dictionary = npcs.villages[vid]
	var center: Vector2 = v.get("center", Vector2.ZERO)
	var biome := _biome(center)
	# muitos dias fora: simula só os últimos (o resto já "passou")
	# (no máximo 3 dias: o que é mais velho a vila já nem comenta)
	var first := maxi(from_day, to_day - 2) if offline else from_day
	for day in range(first, to_day + 1):
		var rng := RandomNumberGenerator.new()
		rng.seed = hash([GameData.current_slot, day, vid])
		# a comida volta devagar ao normal; visitantes vão embora
		var f := int(vs.get("food", 0))
		vs.food = f - signi(f)
		_prune_actors(vid, day)
		var n := rng.randi_range(0, per_day)
		var attacked := false
		for i in n:
			if out.size() >= max_total:
				break
			var ev := _pick(rng, biome, v)
			if ev.is_empty():
				continue
			var rec := _apply(vid, ev, day, rng, center, attacked)
			if not rec.is_empty():
				out.append(rec)
				if str(ev.id) == "monster_attack":
					attacked = true
	vs.last_day = to_day
	vs.last_playtime = GameData.playtime
	GameData.last_sim_playtime = GameData.playtime
	return out

func _biome(center: Vector2) -> String:
	var b := str(world.biome_at(center)) if world.has_method("biome_at") else "grass"
	return "grass" if b in ["", "rock", "forest"] else b

func _pick(rng: RandomNumberGenerator, biome: String, v: Dictionary) -> Dictionary:
	var roles := {}
	for d in v.get("npcs", []):
		roles[d.role] = true
	var pool: Array = []
	var total := 0.0
	for e in events:
		var bs: Array = e.get("biomes", [])
		if not bs.is_empty() and not biome in bs and not "grass" in bs:
			continue
		var ok := false
		for r in e.get("roles", []):
			if roles.has(r):
				ok = true
				break
		if not ok:
			continue
		pool.append(e)
		total += float(e.get("weight", 1))
	if pool.is_empty():
		return {}
	var x := rng.randf() * total
	for e in pool:
		x -= float(e.get("weight", 1))
		if x <= 0.0:
			return e
	return pool[pool.size() - 1]

func _apply(vid: String, ev: Dictionary, day: int, rng: RandomNumberGenerator, center: Vector2, attacked: bool) -> Dictionary:
	var v: Dictionary = npcs.villages[vid]
	var roles: Array = ev.get("roles", [])
	var cands: Array = []
	for d in v.get("npcs", []):
		if d.role in roles and npcs.is_alive(d.id) and not GameData.world_actors.has(d.id):
			cands.append(d)
	var id := str(ev.id)
	var fx: Dictionary = ev.get("effects", {})
	var actor: NpcDef = null
	if id == "npc_died" or fx.get("remove_actor", false):
		# quem morre: de preferência quem já estava ferido
		var hurt := cands.filter(func(d): return _injured_recently(d.id, day))
		if not hurt.is_empty():
			cands = hurt
	if not cands.is_empty():
		actor = cands[rng.randi() % cands.size()]
	var tags: Dictionary = ev.get("tags", {})
	var data := {"event": id, "tag": str(tags.get("event", id)), "tone": str(tags.get("tone", "")),
		"actor": actor.id if actor else "", "actor_name": actor.display_name if actor else ""}
	vs_food(vid, int(fx.get("food_delta", 0)))
	var injure := bool(fx.get("actor_injured", false)) \
		or (fx.has("injury_chance") and rng.randf() < float(fx.injury_chance))
	if id == "npc_died" or fx.get("remove_actor", false):
		if actor == null:
			return {}
		var cause := "monster" if attacked else ("wounds" if _injured_recently(actor.id, day) else "")
		if cause == "" or _protected(actor):
			if not attacked:
				return {}
			injure = true          # sem causa ou protegido: só ferimento grave
			data["severe"] = true
			data["tag"] = "monster_attack"   # ninguém morreu: a vila não fala em morte
		else:
			npcs.kill_by_world(actor.id, cause)
			data["dead"] = true
			data["cause"] = cause
			injure = false
	if injure and actor:
		var s: NpcState = npcs.state(actor.id)
		s.flags["injured_day"] = day
		npcs.commit(s)
		data["injured"] = true
	if fx.get("spawn_visitor", false):
		data.merge(_add_visitor(vid, day, rng), true)
	if fx.get("add_actor", false) and actor:
		data.merge(_add_baby(vid, day, rng, actor), true)
	if fx.get("item_lost", false) and actor:
		data["stolen"] = true
		if actor.role == "merchant":
			GameData.village_sim[vid]["no_stock_until"] = day + 2
	var hour := rng.randf_range(6.0, 21.0)
	return WorldMemory.record("world_event", data, center, day, hour)

func _injured_recently(id: String, day: int) -> bool:
	var s = GameData.npc_states.get(id)
	return s is Dictionary and day - int(s.get("flags", {}).get("injured_day", -999)) <= 3

func _protected(d: NpcDef) -> bool:
	var prot: Array = cfg.get("protected_roles", [])
	return d.role == "leader" or d.role in prot or npcs.is_quest_essential(d.id) \
		or GameData.world_actors.get(d.id, {}).has("missao")      # visita de missão: evento não mata

func _add_visitor(vid: String, day: int, rng: RandomNumberGenerator) -> Dictionary:
	var v: Dictionary = npcs.villages[vid]
	var tpls := _moldes(vid)
	if tpls.is_empty():
		return {}
	var tpl: NpcDef = tpls[rng.randi() % tpls.size()]
	var sex := "f" if rng.randf() < 0.5 else "m"
	var names: Array = VISITOR_NAMES_F if sex == "f" else VISITOR_NAMES_M
	var nm: String = names[rng.randi() % names.size()]
	var id := "visit_%s_%d_%d" % [vid, day, rng.randi() % 1000]
	var certo := _quem_vem(vid)
	var e := {"kind": "visitor", "village": vid, "day": day, "until": day + VISIT_DAYS, "template": tpl.id,
		"def": {"display_name": nm, "species": str(certo.get("species", tpl.species)), "sex": sex, "age": rng.randi_range(20, 55),
			"role": "villager", "role_label": "Forasteira" if sex == "f" else "Forasteiro",
			"values": ["a estrada"], "knowledge": ["travel_news"]}}
	_entra(id, e, certo.get("flags", []))
	return {"visitor": id, "visitor_name": nm}

func _entra(id: String, e: Dictionary, flags: Array) -> void:
	GameData.world_actors[id] = e
	npcs.add_world_actor(id, e)
	if not flags.is_empty():
		var st: NpcState = npcs.state(id)
		for f in flags:
			st.flags[str(f)] = true
		npcs.commit(st)

# Visita de missão ("missao" em events.json "visitantes"): sem sorteio e várias ao mesmo tempo.
# Está na vila, sentada em at+off, enquanto a missão pode acontecer e o "when" passa; "liga" são as
# world_flags que valem com ela ali, viva. Acabada a missão, só continua com "fica": a condição
# que passa a valer no lugar do "when" (em que finais e até quando). Morta, fica até o dia virar.
# "cai": condição em que ela vai embora caindo (apanhou).
func _garantidos() -> void:
	for c in visitantes:
		if not c.has("missao") or not npcs.villages.has(str(c.vila)):
			continue
		var id := str(c.id)
		var qid := str(c.missao)
		var today: int = npcs.day_number()
		var vivo := bool(GameData.npc_states.get(id, {}).get("alive", true))
		var aberta := QuestRules.status(qid) in ["none", "active"]
		var vale: bool = QuestDB.all().has(qid) and (aberta or c.has("fica")) and DialogueRules.check(
			c.get("when", {}) if aberta else c.fica, {"world_flags": GameData.world_flags, "knows": GameData.knows})
		var e: Dictionary = GameData.world_actors.get(id, {})
		if vale and vivo:
			if e.is_empty():
				_chega(id, c, today)
			else:
				e.until = today
		elif not e.is_empty() and (today > int(e.until) or not vale):
			var n = npcs.npcs.get(id)
			if is_instance_valid(n):
				if n.talking:
					continue      # acaba de falar antes de ir
				# "cai": quem sai por isto apanhou; fica caído onde estava até o corpo sumir
				if n.visible and c.has("cai") and DialogueRules.check(c.cai, {"world_flags": GameData.world_flags}):
					Queda.cai(n, n.body_id, n.direction, true)
					npcs.tira_de_cena(id)      # o corpo caído toma o lugar dele: não sai andando
			GameData.world_actors.erase(id)
			npcs.remove_world_actor(id)
		_liga(qid, c.get("liga", []), vivo and GameData.world_actors.has(id))
		_senta(id, c)

# "sala": [{"em": interior, "spot", "off", "when"}]: a visita fica dentro (a 1ª que passa),
# menos na hora em que a agenda da missão a põe na rua
func _senta(id: String, c: Dictionary) -> void:
	var onde := {}
	var n = npcs.npcs.get(id)
	if GameData.world_actors.has(id) and (npcs.quests == null or npcs.quests.schedule_block(id, npcs.hour()).is_empty()):
		for s in c.get("sala", []):
			if world.extra_buildings.has(str(s.em)) and JsonInterior.vale(s.get("when", {})):
				onde = s
				break
	if not (is_instance_valid(n) and n.talking):
		npcs.poe_na_sala(id, onde)

func _chega(id: String, c: Dictionary, day: int) -> void:
	var tpls := _moldes(str(c.vila))
	if tpls.is_empty():
		return
	var sex := str(c.get("sex", "m"))
	_entra(id, {"kind": "visitor", "missao": str(c.missao), "village": str(c.vila), "day": day, "until": day,
		"template": tpls[0].id, "x": float(c.x), "y": float(c.y),
		"def": {"display_name": str(c.nome), "species": str(c.species), "sex": sex, "age": int(c.age),
			"role": str(c.get("role", "villager")), "role_label": str(c.get("role_label", "Forasteira" if sex == "f" else "Forasteiro")),
			"values": ["a estrada"], "knowledge": ["travel_news"], "look": c.get("look", {}),
			"folha_assento": str(c.get("folha_assento", ""))}}, c.get("flags", []))
	WorldMemory.record("world_event", {"event": "stranger_arrived", "tag": "stranger_arrived", "visitor": id, "visitor_name": str(c.nome)},
		npcs.villages[str(c.vila)].center, day, npcs.hour())

# De quem o visitante empresta corpo e rotina: um morador comum; na vila que não tem nenhum,
# qualquer um de casa (o líder só se for o único)
func _moldes(vid: String) -> Array:
	var gente: Array = npcs.villages[vid].npcs.filter(func(d): return not GameData.world_actors.has(d.id) and not d.places.is_empty())
	for serve in [func(d): return d.role == "villager", func(d): return d.role != "leader"]:
		var alguns := gente.filter(serve)
		if not alguns.is_empty():
			return alguns
	return gente

func _liga(qid: String, flags: Array, on: bool) -> void:
	var mudou := false
	for f in flags:
		if GameData.world_flags.has(str(f)) == on:
			continue
		mudou = true
		if on:
			QuestRules.marca({str(f): true})
		else:
			GameData.world_flags.erase(str(f))
	if mudou and npcs.quests:
		npcs.quests.changed.emit(qid)

# A entrada de "visitantes" desta vila cujo "when" passa; {} = forasteiro qualquer.
# Um de cada vez: com ele ainda na vila, o próximo é qualquer um.
func _quem_vem(vid: String) -> Dictionary:
	for c in visitantes:
		if c.has("missao"):
			continue
		var aqui := GameData.world_actors.values().any(func(a): return str(a.get("village", "")) == vid and a.get("def", {}).get("species") == c.species)
		if c.vila == vid and not aqui and DialogueRules.check(c.get("when", {}), {"knows": GameData.knows}):
			return c
	return {}

func _add_baby(vid: String, day: int, rng: RandomNumberGenerator, parent: NpcDef) -> Dictionary:
	var nm: String = BABY_NAMES[rng.randi() % BABY_NAMES.size()]
	var id := "baby_%s_%d" % [vid, day]
	GameData.world_actors[id] = {"kind": "baby", "village": vid, "day": day, "parent": parent.id, "name": nm}
	var s: NpcState = npcs.state(parent.id)
	s.flags["newborn"] = {"name": nm, "day": day, "id": id}
	npcs.commit(s)
	return {"baby": id, "baby_name": nm}

func _prune_actors(vid: String, day: int) -> void:
	for id in GameData.world_actors.keys():
		var e: Dictionary = GameData.world_actors[id]
		if str(e.get("village", "")) == vid and str(e.get("kind", "")) == "visitor" and int(e.get("until", 0)) < day and not e.has("missao"):
			GameData.world_actors.erase(id)
			npcs.remove_world_actor(str(id))

func vs_food(vid: String, delta: int) -> void:
	if delta != 0:
		var vs: Dictionary = GameData.village_sim[vid]
		vs.food = clampi(int(vs.get("food", 0)) + delta, -FOOD_MAX, FOOD_MAX)

# "hunger" / "plenty" / "normal" (para falas e preços)
static func food_state(vid: String) -> String:
	var f := int(GameData.village_sim.get(vid, {}).get("food", 0))
	return "hunger" if f <= -3 else ("plenty" if f >= 3 else "normal")

static func no_stock(vid: String, today: int) -> bool:
	return int(GameData.village_sim.get(vid, {}).get("no_stock_until", -1)) >= today

const EVENT_PT := {
	"harvest_good": "a colheita foi boa", "harvest_bad": "a colheita foi ruim",
	"animal_killed": "um animal da roça foi morto", "monster_attack": "um monstro atacou a vila",
	"npc_died": "alguém ficou gravemente ferido", "npc_died_dead": "alguém morreu", "npc_injured": "alguém se feriu",
	"stranger_arrived": "um forasteiro chegou", "theft": "houve um roubo",
	"birth": "nasceu uma criança", "festival": "teve festa na vila",
	"storm_damage": "uma tempestade causou estragos", "lost_child": "uma criança se perdeu",
	"merchant_deal": "um mercador fez um bom negócio", "rumor_spread": "um boato correu a vila",
	"beast_seen": "viram uma fera por perto", "well_poisoned": "o poço foi envenenado",
	"fire": "houve um incêndio", "hero_helped": "um herói ajudou a vila", "new_leader": "a vila tem novo líder",
}

static func event_text(rec: Dictionary) -> String:
	var d: Dictionary = rec.get("data", {})
	var key := str(d.get("event", ""))
	if bool(d.get("dead", false)):
		key = "npc_died_dead"
	var t := str(EVENT_PT.get(key, key))
	if d.has("visitor_name"):
		t += " (%s)" % str(d.visitor_name)
	if d.has("baby_name"):
		t = "nasceu %s, filho de %s" % [str(d.baby_name), str(d.get("actor_name", ""))]
		return t
	var who := str(d.get("actor_name", ""))
	if who != "" and (bool(d.get("injured", false)) or bool(d.get("dead", false)) or str(d.get("event", "")) in ["harvest_good", "harvest_bad", "merchant_deal", "theft", "new_leader"]):
		t += " (%s)" % who
	return t

func _away_notice(vid: String, got: Array) -> void:
	var lines: Array = []
	for r in got.slice(maxi(0, got.size() - 4)):
		lines.append("• " + event_text(r) + " — " + WorldMemory.when_text(int(r.day), npcs.day_number()))
	var msg := "Enquanto você estava fora de %s:\n%s" % [WorldMemory.place_name(vid), "\n".join(lines)]
	get_tree().call_group("hud", "show_message", msg, 6.0)
	PlayerLog.add("away_news", {"village": vid, "count": got.size()})
