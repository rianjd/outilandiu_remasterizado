extends Node
class_name NpcManager
# NPCs do mundo (sistema vivo). Ver .claude/TODO_NPC_SISTEMA.md e
# docs/systems/NPC_DIALOGUE_SYSTEM.md.
#
#   - identidades: todo data/npcs/*.json com "npcs" (arquivos de vila e race_*.json);
#     cada NPC pertence a uma vila (campo "village", ou o village_id do arquivo)
#   - estado salvo em GameData.npc_states (NpcState.to_dict por id), criado sob demanda
#   - escala para milhares: as identidades ficam só como dados; cada NPC tem uma
#     posição "virtual" dada pela rotina (lugar do bloco da hora). Só viram nós os
#     mais perto do jogador (até MAX_ACTIVE, num raio um pouco fora da tela); quem
#     está dormindo em casa nem é criado. Ninguém nasce visível: quem a rotina quer
#     dentro da tela entra andando de fora dela (ou já está em casa, invisível).
#   - teto na tela (MAX_ON_SCREEN): com a tela cheia, quem está em volta não
#     entra; recua para longe ou volta para casa até vagar a tela.
#   - caminhos: uma grade (NpcNav) por vila, criada quando alguém dela aparece
#   - conversa: DialogueBox (opções discretas, balões, sem pausa) + DialogueTopics
#     (o que dá pra dizer, topics.json) + DialogueBank (a fala, pelo contexto)

const NPC_DIR := "res://data/npcs/"
const SPAWN_RANGE := 620.0        # cria NPCs a esta distância do jogador (tela: ~280 x 220)
const DESPAWN_RANGE := 900.0      # remove além disto (histerese)
const MAX_ON_SCREEN := 20         # máximo de NPCs visíveis na câmera
const MAX_ACTIVE := 28            # tela + NPCs em volta (que recuam se lotar)
const CROWD_RESUME := 2           # histerese: destrava com 2 a menos na tela
const SCREEN_SPAWN_PAD := 28.0    # folga fora da borda da tela para nascer
const SPAWNS_PER_TICK := 1        # cria um por vez para não travar o primeiro quadro
const MAX_TRIES_PER_TICK := 24    # candidatos examinados por verificação
var _cands: Array = []
var _cand_key := ""
var _cand_until := 0
var _skip_until := {}            # id -> msec: candidato que não coube, tenta depois
const ANCHOR_RANGE := 380.0       # quem a rotina põe a esta distância sempre aparece
const ROLE_CAP := 4               # máximo de cada profissão ativa ao mesmo tempo
const TICK := 0.25
const SPATIAL_CELL := 256.0       # índice de NPCs por região do mapa
const NAV_MARGIN := 8             # tiles em volta dos lugares da vila
const NAV_MAX := 192              # lado máximo da grade de caminhos (tiles)
const NAV_REBUILD_EVERY := 2.0
const ESSENTIAL_HP := 9999999.0

var player: Node2D
var world: Node2D
var _npc_root: Node2D
var villages := {}                # id -> {id, center, bbox: Rect2, npcs: Array[NpcDef], element, nav, nav_dirty}
var states := {}                  # id -> NpcState
var npcs := {}                    # id -> VillagerNpc (nós ativos)
var bank: DialogueBank
var dialogue: DialogueBox
var quests: QuestSystem            # posto pelo World depois do setup
var total_defs := 0
var loaded := false               # identidades já lidas (a leitura roda numa thread)
var ready_for_game := false       # recursos visuais e caminhos iniciais preparados
var _load_task := -1
var _check_left := 0.0
var _nav_left := 0.0
var focus: VillagerNpc            # o NPC mais perto do jogador (só ele mostra o nome)
var _bark_gate := 0.0             # uma fala solta por vez na vila
var _crowded := false             # tela no teto: quem está em volta recua
const BARK_GAP := 4.0
const MIN_SPACING := 40.0         # px entre NPCs ao aparecer
const NPC_RADIUS := 18.0          # distância mínima entre corpos

signal assets_ready

func setup(p: CharacterBody2D) -> void:
	player = p
	world = get_parent()
	add_to_group("world_memory")
	add_to_group("npc_manager")
	if player.has_signal("died"):
		player.died.connect(func(): record_event("player_down", {}, player.global_position))
	_npc_root = Node2D.new()
	_npc_root.name = "Npcs"
	_npc_root.y_sort_enabled = true
	world.add_child(_npc_root)
	# ler ~7 mil identidades leva meio segundo: vai numa thread e os NPCs aparecem
	# quando terminar (sem travar a entrada no mundo)
	if OS.has_feature("threads"):
		_load_task = WorkerThreadPool.add_task(_load_all, false, "npc_defs")
	else:
		_load_all()
		_finish_load()
	dialogue = DialogueBox.new()
	dialogue.manager = self
	world.add_child.call_deferred(dialogue)
	var streamer = world.get("streamer")
	if streamer:
		streamer.chunk_loaded.connect(_on_chunk_loaded)

# ─── Dados ───────────────────────────────────────────────────────────────────

func _load_all() -> void:
	var dir := DirAccess.open(NPC_DIR)
	if dir == null:
		return
	var files := Array(dir.get_files()).filter(func(f): return f.ends_with(".json") and f != "index.json")
	files.sort()
	var docs := {}
	for fn in files:
		var f := FileAccess.open(NPC_DIR + fn, FileAccess.READ)
		if f == null:
			continue
		var d = JSON.parse_string(f.get_as_text())
		if d is Dictionary and d.get("npcs") is Array:
			docs[fn] = d
	_compute_relocation(docs)
	for fn in docs:
		var d: Dictionary = docs[fn]
		var file_village := str(d.get("village_id", fn.get_basename() if not fn.begins_with("race_") else ""))
		var file_center = d.get("village_center")
		for n in d.npcs:
			if not n is Dictionary:
				continue
			var def := NpcDef.from_dict(n)
			if def.id == "" or def.places.is_empty():
				continue
			_relocate(def)
			var vid := str(n.get("village", file_village))
			if vid == "":
				vid = "brasa"
			def.village = vid
			var v := _village(vid)
			if file_center is Array and str(d.get("village_id", fn.get_basename())) == vid:
				v.center = Vector2(float(file_center[0]), float(file_center[1])) + _shift.get(vid, Vector2.ZERO)
			if d.has("element"):
				v.element = str(d.element)
			v.npcs.append(def)
			for loc in def.places:
				for pt in def.places[loc]:
					_index_spatial(v, pt, def)
					if v.has_box:
						v.bbox = (v.bbox as Rect2).expand(pt)
					else:
						v.bbox = Rect2(pt, Vector2.ZERO)
						v.has_box = true
			total_defs += 1
	# vilas sem arquivo próprio (só citadas nos race_*.json, às vezes com outro id,
	# ex. "vale" x "vale_lua") juntam-se à vila de arquivo que fica no mesmo lugar
	for vid in villages.keys():
		var v: Dictionary = villages[vid]
		if v.center != Vector2.ZERO:
			continue
		var c := (v.bbox as Rect2).get_center()
		var best := ""
		var best_d := 600.0
		for other in villages:
			var o: Dictionary = villages[other]
			if other != vid and o.center != Vector2.ZERO and o.center.distance_to(c) < best_d:
				best_d = o.center.distance_to(c)
				best = other
		if best == "":
			v.center = c
			continue
		var o: Dictionary = villages[best]
		for d in v.npcs:
			d.village = best
			o.npcs.append(d)
			for loc in d.places:
				for pt in d.places[loc]:
					_index_spatial(o, pt, d)
		o.bbox = (o.bbox as Rect2).merge(v.bbox)
		villages.erase(vid)
	_ensure_leaders()
	_assign_homes()
	for id in GameData.world_actors:
		add_world_actor(str(id), GameData.world_actors[id])

# ─── Líder da vila (prefeito / chefe / rei) ─────────────────────────────────
# Cada vila tem um NPC de papel "leader". Se a IA de falas ainda não escreveu
# um no JSON da vila, nasce um provisório aqui (id "<vila>_lider"). O título
# depende da vila: aldeia = chefe, cidade = prefeito, capital de região = rei.
# Ele fica de dia em frente ao quartel/sede ("hall"); é quem julga quem se
# rende aos guardas (Justice) e quem fala de acordos, paz e perdão.
const LEADER_NAMES_M := ["Aldric", "Bertoldo", "Cassiano", "Doran", "Edmar", "Fausto", "Gerino", "Horácio", "Ivo", "Lauro"]
const LEADER_NAMES_F := ["Adélia", "Bernarda", "Celina", "Dalva", "Edite", "Firmina", "Glória", "Helena", "Iracema", "Lúcia"]

static func leader_title(vid: String, sex: String) -> String:
	var m: Dictionary = GameData.world_manifest().get("villages", {}).get(vid, {})
	var f := sex == "f"
	if str(m.get("region", "")) == vid:
		return "Rainha" if f else "Rei"
	if str(m.get("kind", "village")) == "city":
		return "Prefeita" if f else "Prefeito"
	return "Chefe da aldeia"

func leader_of(vid: String) -> NpcDef:
	for d in villages.get(vid, {}).get("npcs", []):
		if d.role == "leader":
			return d
	return null

func _ensure_leaders() -> void:
	for vid in villages:
		var v: Dictionary = villages[vid]
		if leader_of(vid) != null or v.npcs.is_empty():
			continue
		var count := {}
		for d in v.npcs:
			count[d.species] = int(count.get(d.species, 0)) + 1
		var sp := "human"
		for k in count:
			if int(count[k]) > int(count.get(sp, 0)):
				sp = k
		var h := absi(hash(vid))
		var sex := "f" if h % 2 == 0 else "m"
		var names: Array = LEADER_NAMES_F if sex == "f" else LEADER_NAMES_M
		var c: Vector2 = v.center if v.center != Vector2.ZERO else (v.bbox as Rect2).get_center()
		var def := NpcDef.from_dict({
			"id": vid + "_lider", "display_name": names[h % names.size()], "species": sp, "sex": sex,
			"age": 50 + h % 20, "role": "leader", "role_label": leader_title(vid, sex), "village": vid,
			"personality": {"honesty": 0.6, "patience": 0.6, "courage": 0.6},
			"values": ["ordem", "a vila"], "knowledge": ["village_affairs"],
		})
		def.places = {"hall": [c], "village": [c], "home": [c]}
		v.npcs.append(def)
		_index_spatial(v, c, def)
		total_defs += 1

# ─── Construções (casas) ─────────────────────────────────────────────────────
# Cidades com construções (gen_continent.py, "build") listam as casas no
# world.json: {id, v, kind, cap, base, door}. Cada NPC mora na casa mais perto
# do seu "home" que ainda tiver vaga (lotou: a mais perto mesmo). O "home"
# dele vira a PORTA: a rotina leva até ela e ele entra (some); sai por ela.
# Interiores (cena própria) virão depois e lerão building_residents/inside.
var buildings := {}        # id -> {id, village, kind, cap, base, door, residents: [def ids]}

func _assign_homes() -> void:
	buildings.clear()
	var placed: Dictionary = GameData.world_manifest().get("villages", {})
	for vid in villages:
		var bs: Array = placed.get(vid, {}).get("buildings", [])
		if bs.is_empty():
			continue
		var list: Array = []
		for b in bs:
			var e := {"id": str(b.id), "village": vid, "kind": str(b.get("kind", "cottage")), "cap": int(b.get("cap", 4)),
				"base": Vector2(float(b.base[0]), float(b.base[1])), "door": Vector2(float(b.door[0]), float(b.door[1])),
				"use": str(b.get("use", "house")), "residents": [], "workers": []}
			buildings[e.id] = e
			if e.use in HOME_USES:
				list.append(e)
		if list.is_empty():
			for e in buildings.values():
				if e.village == vid:
					list.append(e)
		var defs: Array = villages[vid].npcs.duplicate()
		defs.sort_custom(func(a, b): return a.id < b.id)
		_assign_work(vid, defs, placed.get(vid, {}))
		for d in defs:
			var home: Array = d.places.get("home", [])
			var from: Vector2 = home[0] if not home.is_empty() else villages[vid].center
			var best = null
			var best_any = null
			var bd := INF
			var bda := INF
			for e in list:
				var dd: float = from.distance_squared_to(e.door)
				if dd < bda:
					bda = dd
					best_any = e
				if e.residents.size() < e.cap and dd < bd:
					bd = dd
					best = e
			if best == null:
				best = best_any
			# lavrador mora na casa da roça, se houver vaga
			if d.role == "farmer":
				for e in list:
					if e.use == "farmhouse" and e.residents.size() < e.cap:
						best = e
						break
			if d.role == "leader":
				# de dia fica em frente à sede (quartel), no meio da vila se não houver
				for e in buildings.values():
					if e.village == vid and e.use in ["hall", "barracks"]:
						d.places["hall"] = [e.door + Vector2(0, 30)]
						_index_spatial(villages[vid], e.door + Vector2(0, 30), d)
						break
			best.residents.append(d.id)
			d.building = best.id
			d.places["home"] = [best.door]
			_index_spatial(villages[vid], best.door, d)
			villages[vid].bbox = (villages[vid].bbox as Rect2).expand(best.door)

# categorias de construção (world.json buildings[].use, gen_continent.py)
const HOME_USES := ["house", "farmhouse"]
const WORK_USE := {"merchant": "shop", "innkeeper": "inn", "healer": "clinic", "blacksmith": "forge"}
const WORK_LOC := {"merchant": "market", "innkeeper": "inn", "healer": "clinic", "blacksmith": "forge"}

# Quem trabalha em loja/serviço ganha a construção da categoria (a mais perto
# do ponto dele no arquivo) e o lugar da rotina vira a porta dela. Lavradores
# trabalham nos canteiros da fazenda gerada.
func _assign_work(vid: String, defs: Array, placed: Dictionary) -> void:
	var farm = placed.get("farm")
	var plots: Array = []
	if farm is Dictionary:
		for p in farm.get("plots", []):
			plots.append(Vector2(float(p[0]), float(p[1])))
	for d in defs:
		d.work_building = ""
		d.work_loc = ""
		if d.role == "farmer" and not plots.is_empty():
			d.places["farm"] = plots
			continue
		var use: String = WORK_USE.get(d.role, "")
		if use == "":
			continue
		var loc: String = WORK_LOC[d.role]
		var pts: Array = d.places.get(loc, d.places.get("village", []))
		var from: Vector2 = pts[0] if not pts.is_empty() else villages[vid].center
		var best = null
		var bd := INF
		for e in buildings.values():
			if e.village == vid and e.use == use:
				var dd: float = from.distance_squared_to(e.door)
				if dd < bd:
					bd = dd
					best = e
		if best == null:
			continue
		best.workers.append(d.id)
		d.work_building = best.id
		d.work_loc = loc
		d.places[loc] = [best.door]

func door_of(bid: String) -> Vector2:
	var b = buildings.get(bid)
	return b.door if b else Vector2.INF

func building_of(def: NpcDef) -> Dictionary:
	return buildings.get(def.building, {})

# Sede da vila (julgamento lá dentro): "hall" ou "barracks"; "" = não tem
func hq_of(vid: String) -> String:
	for e in buildings.values():
		if e.village == vid and e.use in ["hall", "barracks"]:
			return e.id
	return ""

# Quem fica dentro de uma construção fora da rotina (o líder esperando o
# jogador rendido na sede). Some lá de fora enquanto for convidado.
var room_guests := {}      # bid -> [ids]

func set_room_guest(bid: String, id: String, on: bool) -> void:
	var list: Array = room_guests.get(bid, [])
	if on and not id in list:
		list.append(id)
	elif not on:
		list.erase(id)
	if list.is_empty():
		room_guests.erase(bid)
	else:
		room_guests[bid] = list
	if on and npcs.has(id):
		if is_instance_valid(npcs[id]):
			npcs[id].queue_free()
		npcs.erase(id)

func is_room_guest(id: String, bid := "") -> bool:
	if bid != "":
		return id in room_guests.get(bid, [])
	for l in room_guests.values():
		if id in l:
			return true
	return false

# quem está dentro agora (pela rotina): para a cena do interior
func building_inside(bid: String) -> Array:
	var b: Dictionary = buildings.get(bid, {})
	var out: Array = []
	for id in room_guests.get(bid, []):
		if state(id).alive:
			out.append(id)
	var h := hour()
	for d in villages.get(b.get("village", ""), {}).get("npcs", []):
		var bl := block_for(d, h)
		if NpcRoutine.inside_for(d, bl) and NpcRoutine.building_for(d, bl) == bid and state(d.id).alive \
				and not d.id in out:
			out.append(d.id)
	return out

# ─── Vilas no continente ─────────────────────────────────────────────────────
# Os dados dos NPCs (data/npcs) foram escritos com posições do mapa antigo.
# O mundo (world.json "villages") diz onde cada vila fica agora: todos os
# pontos de um NPC andam junto com a vila mais perto do seu primeiro ponto.
var _old_centers := {}     # vid -> centro antigo (village_center do arquivo)
var _shift := {}           # vid -> deslocamento antigo -> novo

func _compute_relocation(docs: Dictionary) -> void:
	_old_centers.clear()
	_shift.clear()
	var placed: Dictionary = GameData.world_manifest().get("villages", {})
	for fn in docs:
		var d: Dictionary = docs[fn]
		var c = d.get("village_center")
		if not c is Array or str(fn).begins_with("race_"):
			continue
		var vid := str(d.get("village_id", str(fn).get_basename()))
		_old_centers[vid] = Vector2(float(c[0]), float(c[1]))
		if placed.has(vid):
			var nc: Array = placed[vid].center
			_shift[vid] = Vector2(float(nc[0]), float(nc[1])) - _old_centers[vid]

func _relocate(def: NpcDef) -> void:
	if _shift.is_empty():
		return
	var first := Vector2.INF
	for loc in def.places:
		if not (def.places[loc] as Array).is_empty():
			first = def.places[loc][0]
			if loc == "home":
				break
	if first == Vector2.INF:
		return
	var best := ""
	var best_d := INF
	for vid in _old_centers:
		var dd: float = (_old_centers[vid] as Vector2).distance_squared_to(first)
		if dd < best_d:
			best_d = dd
			best = vid
	var off: Vector2 = _shift.get(best, Vector2.ZERO)
	if off == Vector2.ZERO:
		return
	for loc in def.places:
		var pts: Array = def.places[loc]
		for i in pts.size():
			pts[i] = pts[i] + off

func _finish_load() -> void:
	if ready_for_game:
		return
	loaded = true
	_prewarm_visuals()
	_prepare_nearby_navs()
	ready_for_game = true
	assets_ready.emit()

# Os arquivos de personagem são grandes. Carrega cada variante uma vez enquanto
# a tela de carregamento cobre o jogo; os NPCs reutilizam o cache depois.
func _prewarm_visuals() -> void:
	var ids := {}
	for vid in villages:
		var v: Dictionary = villages[vid]
		for d in v.npcs:
			var def := d as NpcDef
			var body := str(def.look.get("body", "dude"))
			var element := village_element(vid)
			var app := SpeciesConfig.npc_appearance(body, def.sex, def.look, def.id)
			var outfit: String = app.outfit
			var body_id := SpeciesConfig.body_id(body, 1, element, outfit)
			if not SpriteLibrary.exists(body_id):
				body_id = body
			if not SpriteLibrary.exists(body_id):
				body_id = SpriteLibrary.FALLBACK_ID
			ids[body_id] = true
			var equip := {}
			var eq: Dictionary = def.look.get("equip", {})
			for slot in eq:
				equip[str(slot)] = int(eq[slot])
			var layers := SpeciesConfig.layer_ids(body, 1, element, equip, outfit, app.hair_style, def.sex)
			for layer_id in layers:
				ids[str(layer_id)] = true
	for id in ids:
		SpriteLibrary.load_character(str(id))

func _prepare_nearby_navs() -> void:
	if player == null or not is_instance_valid(player):
		return
	var p := player.global_position
	for vid in villages:
		var v: Dictionary = villages[vid]
		if (v.bbox as Rect2).grow(SPAWN_RANGE).has_point(p):
			_nav_for(vid)

func _village(vid: String) -> Dictionary:
	if not villages.has(vid):
		villages[vid] = {"id": vid, "center": Vector2.ZERO, "bbox": Rect2(), "has_box": false, "npcs": [],
			"element": "fogo", "nav": null, "nav_dirty": false, "spatial": {}}
	return villages[vid]

func _index_spatial(v: Dictionary, point: Vector2, def: NpcDef) -> void:
	var cell := Vector2i((point / SPATIAL_CELL).floor())
	var defs: Array = v.spatial.get(cell, [])
	defs.append(def)
	v.spatial[cell] = defs

func _nearby_defs(v: Dictionary, p: Vector2) -> Array:
	var center := Vector2i((p / SPATIAL_CELL).floor())
	var radius := ceili(SPAWN_RANGE / SPATIAL_CELL)
	var seen := {}
	var out: Array = []
	for dy in range(-radius, radius + 1):
		for dx in range(-radius, radius + 1):
			var defs: Array = v.spatial.get(center + Vector2i(dx, dy), [])
			for d in defs:
				var def := d as NpcDef
				if seen.has(def.id):
					continue
				seen[def.id] = true
				out.append(def)
	return out

func village_element(vid: String) -> String:
	return ElementConfig.valid(str(villages.get(vid, {}).get("element", "fogo")))

# ─── Gente nova do mundo (WorldDirector) ─────────────────────────────────────
# Visitante (spawn_visitor): NPC de verdade por alguns dias, com a rotina de
# um morador ("template"). Bebê (add_actor kind baby): só existe no registro
# e na família (flag "newborn" do pai/mãe), não anda.
func add_world_actor(id: String, e: Dictionary) -> NpcDef:
	var vid := str(e.get("village", ""))
	if str(e.get("kind", "")) != "visitor" or not villages.has(vid) or def_of(id) != null:
		return null
	var tpl := def_of(str(e.get("template", "")))
	if tpl == null or tpl.places.is_empty():
		return null
	var dd: Dictionary = (e.get("def", {}) as Dictionary).duplicate(true)
	dd["id"] = id
	dd["village"] = vid
	var def := NpcDef.from_dict(dd)
	def.look = {"body": str(tpl.look.get("body", "dude"))}
	def.places = tpl.places.duplicate(true)
	var v := _village(vid)
	v.npcs.append(def)
	for loc in def.places:
		for pt in def.places[loc]:
			_index_spatial(v, pt, def)
	return def

func remove_world_actor(id: String) -> void:
	var d := def_of(id)
	if d:
		var v := _village(d.village)
		v.npcs.erase(d)
		for cell in v.spatial:
			(v.spatial[cell] as Array).erase(d)
	var n = npcs.get(id)
	if is_instance_valid(n):
		n.queue_free()
	npcs.erase(id)

# Morte fora do combate (WorldDirector): some do mundo e do save
func kill_by_world(id: String, cause: String) -> void:
	var s := state(id)
	s.alive = false
	s.health = 0.0
	s.flags["dead"] = true
	s.flags["dead_cause"] = cause
	s.flags["dead_day"] = day_number()
	commit(s)
	if GameData.known_people.has(id):
		_mark_person_dead(id, cause)
	var n = npcs.get(id)
	if is_instance_valid(n):
		n.queue_free()
	npcs.erase(id)

func def_of(id: String) -> NpcDef:
	for vid in villages:
		for d in villages[vid].npcs:
			if d.id == id:
				return d
	return null

# NPCs ligados a uma missão ativa não podem bloquear o progresso por morte.
# Atores com id explícito são únicos; atores por molde (papel/vila) só ficam
# protegidos enquanto são o objetivo de conversa do nó atual.
func is_quest_essential(id: String) -> bool:
	if id == "" or quests == null:
		return false
	var d := def_of(id)
	if d == null:
		return false
	for qid in quests.active_ids():
		var q: Dictionary = QuestDB.get_quest(str(qid))
		var st: Dictionary = GameData.quests.get(str(qid), {})
		var actors: Dictionary = q.get("actors", {})
		var bound: Dictionary = st.get("actors", {})
		for actor in actors:
			var spec: Dictionary = actors.get(actor, {})
			var bound_id := str(bound.get(actor, ""))
			if bound_id == id:
				return true
			if spec.has("npc") and str(spec.get("npc", "")) == id and spec.get("essential", true):
				return true
			if not _actor_matches_def(spec, d):
				continue
			if bool(spec.get("essential", false)):
				return true
			var node: Dictionary = q.get("nodes", {}).get(str(st.get("node", "")), {})
			for objective in node.get("objectives", []):
				if str(objective.get("type", "")) == "talk" and str(objective.get("actor", "")) == str(actor):
					return true
	return false

static func _actor_matches_def(spec: Dictionary, d: NpcDef) -> bool:
	if spec.has("npc") and str(spec.get("npc", "")) != d.id:
		return false
	for key in ["role", "village", "species"]:
		if not spec.has(key):
			continue
		var want = spec.get(key)
		var values: Array = want if want is Array else [want]
		if not str(d.get(key)) in values.map(func(v): return str(v)):
			return false
	return true

func ensure_essential_state(id: String) -> void:
	var s := state(id)
	var essential := is_quest_essential(id)
	var changed := false
	if essential:
		if not s.alive:
			s.alive = true
			changed = true
		if s.health < ESSENTIAL_HP:
			s.health = ESSENTIAL_HP
			changed = true
		if not bool(s.flags.get("essential_hp", false)):
			s.flags["essential_hp"] = true
			changed = true
	elif bool(s.flags.get("essential_hp", false)):
		# Ao terminar a missão, devolve a escala normal de vida do NPC.
		s.flags.erase("essential_hp")
		s.health = 1.0
		changed = true
	if changed:
		commit(s)

# Estado salvo do NPC (criado na primeira vez que precisa)
func state(id: String) -> NpcState:
	if states.has(id):
		return states[id]
	var saved = GameData.npc_states.get(id)
	var s := NpcState.from_dict(saved) if saved is Dictionary else NpcState.new()
	s.npc_id = id
	states[id] = s
	return s

func commit(s: NpcState) -> void:
	GameData.npc_states[s.npc_id] = s.to_dict()

func hour() -> float:
	var dn = world.get("day_night")
	return float(dn.hour) if dn else 12.0

func day_number() -> int:
	var dn = world.get("day_night")
	return dn.day_number() if dn else 0

# Onde o NPC estaria agora pela rotina; null = em casa (dormindo)
func virtual_pos(d: NpcDef, h: float, blocks := {}):
	var qb := _quest_block(d, h)
	var b: Dictionary = qb if not qb.is_empty() else (blocks[d.role] if blocks.has(d.role) else NpcRoutine.block_at(d.role, h))
	if NpcRoutine.inside_for(d, b):
		return null
	if b.has("points"):
		return b.points[0] if not b.points.is_empty() else null
	var loc := str(b.get("location", "village"))
	var pts: Array = d.places.get(loc, [])
	if pts.is_empty():
		pts = d.places.get("village", d.places.get("home", []))
	if pts.is_empty():
		return null
	return pts[absi(hash(d.id)) % pts.size()]

# Bloco da hora: agenda de missão (QuestSystem "schedules") vence a rotina
func block_for(d: NpcDef, h: float) -> Dictionary:
	var qb := _quest_block(d, h)
	return qb if not qb.is_empty() else NpcRoutine.block_at(d.role, h)

func _quest_block(d: NpcDef, h: float) -> Dictionary:
	if quests == null or d == null:
		return {}
	return quests.schedule_block(d.id, h)

# ─── Ciclo: cria os NPCs perto do jogador, remove os longe ───────────────────

func _process(delta: float) -> void:
	if player == null or not is_instance_valid(player):
		return
	if not loaded:
		if _load_task < 0 or not WorkerThreadPool.is_task_completed(_load_task):
			return
		WorkerThreadPool.wait_for_task_completion(_load_task)
		_load_task = -1
		_finish_load()
	_bark_gate -= delta
	_update_focus()
	_nav_left -= delta
	if _nav_left <= 0.0:
		_nav_left = NAV_REBUILD_EVERY
		_rebuild_dirty_navs()
	_check_left -= delta
	if _check_left > 0.0:
		return
	_check_left = TICK
	_tick()

func _update_focus() -> void:
	var p := player.global_position
	var best: VillagerNpc = null
	var best_d := INF
	for id in npcs:
		var n: VillagerNpc = npcs[id]
		if is_instance_valid(n) and n.visible:
			var d := n.global_position.distance_squared_to(p)
			if d < best_d:
				best_d = d
				best = n
	focus = best

func can_bark() -> bool:
	if _bark_gate > 0.0:
		return false
	_bark_gate = BARK_GAP
	return true

# Outro NPC parado (ou quase) perto demais deste
func crowded(npc: VillagerNpc) -> bool:
	for id in npcs:
		var n: VillagerNpc = npcs[id]
		if n != npc and is_instance_valid(n) and n.visible and n.global_position.distance_to(npc.global_position) < NPC_RADIUS:
			return true
	return false

# Passo reto até o alvo (NPC andando na rotina). Quem desvia é o caminho
# (VillagerNpc._yield_scan); aqui só não entra em outro NPC nem no jogador:
# se entraria, fica parado. Já colado em alguém: só aceita passo que afasta.
func free_step(npc: VillagerNpc, target: Vector2, step: float) -> Vector2:
	var origin := npc.global_position
	var cand := origin.move_toward(target, step)
	for id in npcs:
		var o: VillagerNpc = npcs[id]
		if o == npc or not is_instance_valid(o) or not o.visible or o.inside:
			continue
		var d := cand.distance_to(o.global_position)
		if d < NPC_RADIUS and d < origin.distance_to(o.global_position):
			return origin
	if player and is_instance_valid(player):
		var pp := player.global_position
		var d := cand.distance_to(pp)
		if d < NPC_RADIUS and d < origin.distance_to(pp):
			return origin
	if npc.nav and not npc.nav.walkable(cand) and npc.nav.walkable(origin):
		return origin
	return cand

# Evita que dois NPCs atravessem um ao outro sem criar corpos físicos para todos.
# (escolta, fuga e guarda; a rotina usa free_step + caminhos que não se cruzam)
func separated_step(npc: VillagerNpc, target: Vector2, step: float) -> Vector2:
	var origin := npc.global_position
	var direction := (target - origin).normalized()
	if direction == Vector2.ZERO:
		return origin
	direction = _steer(npc, origin, direction, origin.distance_to(target))
	# reto; senão desvia pela direita, depois esquerda. Só ângulos que AVANÇAM
	# (até 60°): desviar a 90° anda em volta do outro e vira círculo.
	var candidates := [
		origin + direction * step,
		origin + direction.rotated(PI / 6.0) * step,
		origin + direction.rotated(-PI / 6.0) * step,
		origin + direction.rotated(PI / 3.0) * step,
		origin + direction.rotated(-PI / 3.0) * step,
	]
	var best := origin
	var pp: Vector2 = player.global_position if player and is_instance_valid(player) else Vector2.INF
	for candidate in candidates:
		if _blocked_by_npc(npc, candidate):
			continue
		# desvia do jogador (sem ficar preso se já estiver colado nele)
		if candidate.distance_to(pp) < NPC_RADIUS and candidate.distance_to(pp) < origin.distance_to(pp):
			continue
		if npc.nav and not npc.nav.walkable(candidate):
			continue
		best = candidate   # 1º livre ganha (a ordem é a preferência)
		break
	# só foge em direção sorteada se já está DENTRO de outro (sobreposto);
	# bloqueado sem sobrepor: fica parado (o NPC contorna pelo _check_stuck)
	if best == origin and _blocked_by_npc(npc, origin):
		var escape := Vector2.from_angle(float(absi(hash(npc.def.id)) % 360) * PI / 180.0)
		for distance in [NPC_RADIUS, NPC_RADIUS * 2.0, NPC_RADIUS * 3.0]:
			for i in 16:
				var candidate: Vector2 = origin + escape.rotated(float(i) * TAU / 16.0) * distance
				if not _blocked_by_npc(npc, candidate) and (npc.nav == null or npc.nav.walkable(candidate)):
					return origin + (candidate - origin).normalized() * step   # sai andando, sem teleporte
	return best

# Desvio antecipado: alguém à frente (até LOOK_AHEAD) no meu corredor ->
# já vou abrindo para o lado. Regra de trânsito: mantém a direita (dois de
# frente vão para lados opostos e passam); se o outro já está à minha
# direita, abro pela esquerda.
const LOOK_AHEAD := 52.0
func _steer(npc: VillagerNpc, origin: Vector2, dir: Vector2, dist_left: float) -> Vector2:
	var right := dir.rotated(PI * 0.5)
	var best_t := INF
	var lateral := 0.0
	for id in npcs:
		var o: VillagerNpc = npcs[id]
		if o == npc or not is_instance_valid(o) or not o.visible or o.inside:
			continue
		var rel := o.global_position - origin
		var t := rel.dot(dir)                     # distância à frente
		if t <= 0.0 or t > minf(LOOK_AHEAD, dist_left + NPC_RADIUS):
			continue
		var lat := rel.dot(right)                 # + = à minha direita
		if absf(lat) >= NPC_RADIUS * 1.15:
			continue
		if t < best_t:
			best_t = t
			lateral = lat
	if best_t == INF:
		return dir
	# quanto mais perto, mais abre (até 60°)
	var k := clampf(1.0 - best_t / LOOK_AHEAD, 0.25, 1.0)
	var side := -1.0 if lateral > 2.0 else 1.0    # outro à direita: vou pela esquerda
	return dir.rotated(side * k * PI / 3.0).normalized()

# NPC (visível, fora de casa) que ocupa este ponto, ou null
func npc_at(npc: VillagerNpc, point: Vector2, r := NPC_RADIUS) -> VillagerNpc:
	for id in npcs:
		var other: VillagerNpc = npcs[id]
		if other == npc or not is_instance_valid(other) or not other.visible or other.inside:
			continue
		if point.distance_to(other.global_position) < r:
			return other
	return null

func _blocked_by_npc(npc: VillagerNpc, point: Vector2) -> bool:
	for id in npcs:
		var other: VillagerNpc = npcs[id]
		if other == npc or not is_instance_valid(other) or not other.visible or other.inside:
			continue
		if point.distance_to(other.global_position) < NPC_RADIUS:
			return true
	return false

func _tick() -> void:
	var p := player.global_position
	_update_crimes()
	_update_wary()
	_update_ambient_chat()
	_track_place(p)
	# remove: longe, ou entrou em casa
	for id in npcs.keys():
		var n: VillagerNpc = npcs[id]
		if not is_instance_valid(n):
			npcs.erase(id)
		elif (n.inside or n.global_position.distance_to(p) > DESPAWN_RANGE) and not n.talking \
				and n.escort_to == Vector2.INF:     # guarda da escolta fica até o fim
			n.queue_free()
			npcs.erase(id)
	_update_crowd()
	# limites (lotação, profissão) valem só para quem está longe: quem a rotina
	# põe perto do jogador (ANCHOR_RANGE) sempre aparece, senão o NPC "some"
	var limited := _crowded or npcs.size() >= MAX_ACTIVE
	# candidatos: vilas perto, NPCs fora de casa perto do jogador (lista guardada
	# enquanto o jogador não andar muito e a hora não mudar de bloco)
	var h := hour()
	var key := "%s|%d" % [Vector2i((p / 96.0).floor()), int(h * 2.0)]
	var now := Time.get_ticks_msec()
	if key != _cand_key or now > _cand_until:
		_cand_key = key
		_cand_until = now + 3000
		_cands = _mix_roles(_gather(p, h))
	var cands := _cands
	if cands.is_empty():
		return
	var made := 0
	var tried := 0
	var taken: Array = [p]
	var role_count := {}
	for id in npcs:
		taken.append(npcs[id].global_position)
		var r: String = npcs[id].def.role
		role_count[r] = role_count.get(r, 0) + 1
	var vis := screen_rect()
	for c in cands:
		if made >= SPAWNS_PER_TICK or tried >= MAX_TRIES_PER_TICK:
			break
		var d: NpcDef = c[1]
		if npcs.has(d.id) or int(_skip_until.get(d.id, 0)) > now or is_room_guest(d.id):
			continue
		var anchored := float(c[0]) < ANCHOR_RANGE
		if not anchored and (limited or npcs.size() >= MAX_ACTIVE):
			continue
		if anchored and npcs.size() >= MAX_ACTIVE and not _evict_far(p):
			continue
		# variedade: no máximo ROLE_CAP de cada profissão ao mesmo tempo
		if not anchored and int(role_count.get(d.role, 0)) >= ROLE_CAP:
			continue
		if world.has_method("is_area_loaded") and not world.is_area_loaded(c[2]):
			continue
		var st := state(d.id)
		ensure_essential_state(d.id)
		if not st.alive or int(st.flags.get("down_day", -999)) == day_number():
			continue
		tried += 1
		# saiu há pouco de casa/loja: nasce na porta, já andando o que andou
		var ex := recent_exit(d, h)
		if not ex.is_empty() and (not world.has_method("is_area_loaded") or world.is_area_loaded(ex.door)):
			var ne := _make_spawn(d)
			ne.come_out_from(str(ex.building), ex.door, float(ex.elapsed))
			taken.append(ne.global_position)
			npcs[d.id] = ne
			role_count[d.role] = role_count.get(d.role, 0) + 1
			made += 1
			continue
		# confere o lugar ANTES de criar o nó (criar e descartar custa ~1 ms cada)
		var target := spawn_target(d, h)
		var moved := false
		if anchored and target != Vector2.INF and taken.any(func(tk): return tk.distance_to(target) < MIN_SPACING):
			# posto ocupado: fica ao lado em vez de não aparecer
			for k in 8:
				var alt := target + Vector2.from_angle(k * TAU / 8.0) * MIN_SPACING
				if not taken.any(func(tk): return tk.distance_to(alt) < MIN_SPACING * 0.8):
					var nav2 := _nav_for(d.village)
					target = nav2.nearest_free(alt) if nav2 else alt
					moved = true
					break
		if target == Vector2.INF or taken.any(func(tk): return tk.distance_to(target) < MIN_SPACING * (0.75 if anchored else 1.0)):
			_skip_until[d.id] = now + 2000
			continue
		# se a rotina quer o NPC na tela, ele nasce fora dela e entra andando
		var from := Vector2.INF
		if vis.grow(SCREEN_SPAWN_PAD).has_point(target):
			from = _approach_start(d, vis, target, taken)
			if from == Vector2.INF:
				_skip_until[d.id] = now + 6000
				continue
		var n := _make_spawn(d)
		if moved and from == Vector2.INF and not n.inside:
			n.global_position = target
		if from != Vector2.INF:
			n.approach_from(from, target)
			taken.append(from)
		taken.append(target)
		npcs[d.id] = n
		role_count[d.role] = role_count.get(d.role, 0) + 1
		made += 1

# abre vaga tirando o NPC mais longe (fora da tela, sem conversa)
func _evict_far(p: Vector2) -> bool:
	var vis := screen_rect()
	var far_id := ""
	var fd := ANCHOR_RANGE
	for id in npcs:
		var n: VillagerNpc = npcs[id]
		if not is_instance_valid(n) or n.talking or n.escort_to != Vector2.INF or vis.has_point(n.global_position):
			continue
		var dd := n.global_position.distance_to(p)
		if dd > fd:
			fd = dd
			far_id = id
	if far_id == "":
		return false
	npcs[far_id].queue_free()
	npcs.erase(far_id)
	return true

func _gather(p: Vector2, h: float) -> Array:
	var blocks := {}
	for r in ["farmer", "guard", "merchant", "innkeeper", "healer", "blacksmith", "fisher", "villager", "leader"]:
		blocks[r] = NpcRoutine.block_at(r, h)
	var cands := []
	for vid in villages:
		var v: Dictionary = villages[vid]
		if not (v.bbox as Rect2).grow(SPAWN_RANGE).has_point(p):
			continue
		for d in _nearby_defs(v, p):
			var vp = virtual_pos(d, h, blocks)
			if vp == null:
				continue
			# acabou de sair de uma construção: conta a porta, que é onde ele está
			var ex := recent_exit(d, h)
			if not ex.is_empty() and p.distance_to(ex.door) < p.distance_to(vp):
				vp = ex.door
			var dist := p.distance_to(vp)
			if dist < SPAWN_RANGE:
				cands.append([dist, d, vp])
	# agenda de missão leva o NPC para fora da vila (mina, estrada...)
	if quests:
		for id in quests.scheduled_ids(h):
			var d := def_of(str(id))
			if d == null or cands.any(func(c): return c[1] == d):
				continue
			var vp = virtual_pos(d, h, blocks)
			if vp != null and p.distance_to(vp) < SPAWN_RANGE:
				cands.append([p.distance_to(vp), d, vp])
	return cands

# Ordem de criação: intercala as profissões (a mais perto de cada uma primeiro),
# senão quem tem o posto na praça (guardas) enche a tela
static func _mix_roles(cands: Array) -> Array:
	cands.sort_custom(func(a, b): return a[0] < b[0])
	var by_role := {}
	var roles: Array = []
	for c in cands:
		var r: String = c[1].role
		if not by_role.has(r):
			by_role[r] = []
			roles.append(r)
		by_role[r].append(c)
	var out: Array = []
	var i := 0
	while out.size() < cands.size():
		for r in roles:
			if i < by_role[r].size():
				out.append(by_role[r][i])
		i += 1
	return out

# Saída recente de uma construção: a rotina passou de "dentro" para "fora" há
# até EXIT_RECENT_S segundos reais. Quem está dentro não tem nó lá fora, então
# sem isto o NPC que o jogador viu sair (da sala, ou da rua) aparecia direto no
# destino da rotina. {door, building, elapsed (s)} ou {}.
const EXIT_RECENT_S := 30.0

func recent_exit(d: NpcDef, h: float) -> Dictionary:
	var b := block_for(d, h)
	if b.is_empty() or not b.has("from") or NpcRoutine.inside_for(d, b):
		return {}
	var start := float(b.from)
	var dn = world.get("day_night")
	var secs_per_hour: float = float(dn.day_length) / 24.0 if dn and "day_length" in dn else 20.0
	var elapsed := fposmod(h - start, 24.0) * secs_per_hour
	if elapsed > EXIT_RECENT_S:
		return {}
	var prev := block_for(d, fposmod(start - 0.01, 24.0))
	if prev.is_empty() or not NpcRoutine.inside_for(d, prev) or bool(prev.get("away", false)):
		return {}
	var bid := NpcRoutine.building_for(d, prev)
	var door := door_of(bid) if bid != "" else Vector2.INF
	if door == Vector2.INF:
		return {}
	return {"door": door, "building": bid, "elapsed": elapsed}

# Onde o NPC aparece (mesmo cálculo de VillagerNpc.place_for_hour, sem criar o nó)
func spawn_target(d: NpcDef, h: float) -> Vector2:
	var b := block_for(d, h)
	if b.has("points"):
		return b.points[0] if not b.points.is_empty() else Vector2.INF
	var loc := str(b.get("location", "village"))
	var pts: Array = d.places.get(loc, [])
	if pts.is_empty():
		pts = d.places.get("village", d.places.get("home", []))
	if pts.is_empty():
		return Vector2.INF
	var pt: Vector2 = pts[absi(hash(d.id)) % pts.size()]
	if loc != "home" and loc != "farm":
		pt += VillagerNpc.jitter_of(d.id)
	var nav := _nav_for(d.village)
	return nav.nearest_free(pt) if nav else pt

# Escolhe um ponto fora da tela (em volta dela) de onde o NPC entra andando
# até o lugar da rotina; INF = nenhum com caminho
func _approach_start(d: NpcDef, vis: Rect2, target: Vector2, taken: Array) -> Vector2:
	var nav := _nav_for(d.village)
	if nav == null:
		return Vector2.INF
	var try_i := 0
	for off in [0.0, 0.45, -0.45, 0.9, -0.9, 1.4, -1.4, 2.0, -2.0, PI]:
		try_i += 1
		var from := _offscreen_point(vis, target, off, absi(hash(d.id)) + try_i)
		if from == Vector2.INF:
			continue
		from = nav.nearest_free(from)
		if vis.grow(SCREEN_SPAWN_PAD).has_point(from):
			continue
		if taken.any(func(t): return t.distance_to(from) < MIN_SPACING):
			continue
		if nav.path(from, target).is_empty():
			continue
		return from
	return Vector2.INF

func _offscreen_point(vis: Rect2, target: Vector2, off: float, salt: int) -> Vector2:
	var center := vis.get_center()
	var base := target - center
	if base.length() < 4.0:
		base = Vector2.from_angle(float(salt % 360) * PI / 180.0)
	var jitter := (float(salt % 97) / 96.0 - 0.5) * 0.5
	var dir := base.normalized().rotated(off + jitter)
	var half := vis.size * 0.5
	var edge := minf(half.x / maxf(absf(dir.x), 0.001), half.y / maxf(absf(dir.y), 0.001))
	var p := center + dir * (edge + SCREEN_SPAWN_PAD)
	if vis.grow(SCREEN_SPAWN_PAD * 0.5).has_point(p):
		return Vector2.INF
	return p

# Retângulo do mundo visível na câmera agora
func screen_rect() -> Rect2:
	if player == null or not is_instance_valid(player):
		return Rect2()
	var vp := player.get_viewport()
	var visible := vp.get_visible_rect()
	var xf := vp.get_canvas_transform()
	var a := xf.affine_inverse() * visible.position
	var b := xf.affine_inverse() * (visible.position + visible.size)
	var r := Rect2(a, b - a).abs()
	if r.size.x <= 1.0 or r.size.y <= 1.0:
		var half := visible.size * 0.5 / 1.6
		r = Rect2(player.global_position - half, half * 2.0)
	return r

func is_on_screen(pos: Vector2, pad := 0.0) -> bool:
	return screen_rect().grow(pad).has_point(pos)

func on_screen_count() -> int:
	var r := screen_rect()
	var total := 0
	for id in npcs:
		var n: VillagerNpc = npcs[id]
		if is_instance_valid(n) and n.visible and not n.inside and r.has_point(n.global_position):
			total += 1
	return total

# Tela no teto: NPCs fora dela param de vir para a tela (recuam/voltam para casa)
func _update_crowd() -> void:
	var r := screen_rect()
	var shown := 0
	var pressure := 0
	for id in npcs:
		var n: VillagerNpc = npcs[id]
		if not is_instance_valid(n) or not n.visible or n.inside:
			continue
		if r.has_point(n.global_position):
			shown += 1
			pressure += 1
		elif n.heading_into(r):
			pressure += 1
	if pressure >= MAX_ON_SCREEN:
		_crowded = true
	elif shown <= MAX_ON_SCREEN - CROWD_RESUME and pressure <= MAX_ON_SCREEN - CROWD_RESUME:
		_crowded = false
	for id in npcs:
		var n: VillagerNpc = npcs[id]
		if not is_instance_valid(n):
			continue
		var away := _crowded and not n.talking and not n.inside and not r.has_point(n.global_position)
		n.set_avoid_screen(away)

func _make_spawn(d: NpcDef) -> VillagerNpc:
	var n := VillagerNpc.new()
	n.def = d
	n.state = state(d.id)
	ensure_essential_state(d.id)
	n.state = state(d.id)
	if n.state.health < 1.0 and int(n.state.flags.get("down_day", -999)) != day_number():
		n.state.health = 1.0   # dormiu, sarou
	n.manager = self
	n.nav = _nav_for(d.village)
	n.element = village_element(d.village)
	n.name = "Npc_" + d.id
	_npc_root.add_child(n)
	n.place_for_hour(hour())
	return n

func _despawn_all() -> void:
	for id in npcs:
		if is_instance_valid(npcs[id]):
			npcs[id].queue_free()
	npcs.clear()

# Força uma verificação agora (testes, teleporte)
func refresh_now() -> void:
	_check_left = 0.0
	_process(0.0)

# ─── Caminhos (uma grade por vila) ───────────────────────────────────────────

func _nav_for(vid: String) -> NpcNav:
	var v := _village(vid)
	if v.nav == null:
		var b: Rect2 = v.bbox
		var r := Rect2i(Vector2i((b.position / 16.0).floor()) - Vector2i(NAV_MARGIN, NAV_MARGIN),
			Vector2i((b.size / 16.0).ceil()) + Vector2i(NAV_MARGIN * 2, NAV_MARGIN * 2))
		if r.size.x > NAV_MAX or r.size.y > NAV_MAX:
			var c := Vector2i((v.center / 16.0).floor())
			r = Rect2i(c - Vector2i(NAV_MAX / 2, NAV_MAX / 2), Vector2i(NAV_MAX, NAV_MAX)).intersection(r)
		v.nav = NpcNav.new(r)
		v.nav.rebuild(world)
	return v.nav

func _on_chunk_loaded(coord: Vector2i, _layers) -> void:
	var streamer = world.get("streamer")
	var cs: int = streamer.data.chunk_size if streamer and streamer.data else 32
	var chunk := Rect2i(coord * cs, Vector2i(cs, cs))
	for vid in villages:
		var v: Dictionary = villages[vid]
		if v.nav and (v.nav as NpcNav).region.intersects(chunk):
			v.nav_dirty = true

func _rebuild_dirty_navs() -> void:
	for vid in villages:
		var v: Dictionary = villages[vid]
		if v.nav and v.nav_dirty:
			v.nav_dirty = false
			(v.nav as NpcNav).rebuild(world)

# ─── Fala ────────────────────────────────────────────────────────────────────

func _bank() -> DialogueBank:
	if bank == null:
		bank = DialogueBank.new()
	return bank

static func phase_tag(h: float) -> String:
	if h >= 5.0 and h < 7.5:
		return "dawn"
	if h >= 7.5 and h < 17.5:
		return "day"
	if h >= 17.5 and h < 20.0:
		return "dusk"
	return "night"

# Contexto para o banco de falas (tags dos bancos em data/dialogue/)
func context(npc: VillagerNpc) -> Dictionary:
	var d := npc.def
	var s := npc.state
	var biome := str(world.biome_at(npc.global_position)) if world.has_method("biome_at") else "grass"
	if biome == "" or biome == "rock":
		biome = "grass"
	var h := hour()
	var mood := s.mood
	if mood == "neutral" and (h >= 21.0 or h < 6.0):
		mood = "tired"
	var ctx := {
		"species": d.species,
		"sex": d.sex,
		"role": d.role,
		"village": d.village,
		"npc_id": d.id,
		"biome": biome,
		"phase": phase_tag(h),
		"weather": "snow" if biome == "snow" else "clear",
		"relation": _relation_in_village(s, d.village),
		"mood": _mood_in_village(mood, d),
		"village_mood": village_mood(d.village),
		"personality": d.dominant_trait(),
		"player_hp_pct": float(player.health) / maxf(float(player.max_health), 1.0),
		"threat_nearby": _threat_near(npc.global_position),
	}
	var today := day_number()
	if s.flags.get("helped_day", -1) == today:
		ctx["player_recent"] = "helped_npc"
	# estado para as condições de conversa (DialogueRules)
	var req = s.flags.get("request")
	ctx["trust"] = s.trust
	ctx["talk_days"] = s.talk_days
	ctx["asked"] = s.asked
	ctx["today"] = today
	ctx["flags"] = s.flags
	ctx["introduced"] = bool(s.flags.get("introduced", false))
	ctx["knows"] = GameData.knows
	ctx["player_tags"] = GameData.player_tags
	ctx["heard_people"] = GameData.known_people.keys()
	ctx["world_flags"] = GameData.world_flags
	ctx["has_request"] = req is Dictionary
	ctx["request_ready"] = req is Dictionary and player.has_method("item_count") \
		and int(player.call("item_count", int(req.item))) >= int(req.qty)
	ctx["request_done_today"] = int(s.flags.get("request_done_day", -1)) == today
	ctx["helped_today"] = int(s.flags.get("helped_day", -1)) == today
	# quem é o NPC (história dele, dos dados)
	ctx["knowledge"] = Array(d.knowledge)
	ctx["values"] = Array(d.values)
	ctx["bond_kinds"] = d.bonds.values().map(func(b): return str(b.get("kind", b)) if b is Dictionary else str(b))
	ctx["bonds"] = d.bonds.keys()
	ctx["age_group"] = "young" if d.age < 20 else ("old" if d.age >= 60 else "adult")
	# o que ele está fazendo agora (rotina)
	ctx["activity"] = npc.current_action()
	ctx["location"] = str(npc.block.get("location", ""))
	# o jogador
	ctx["player_species"] = GameData.player_species
	ctx["player_village"] = GameData.player_village
	ctx["player_is_local"] = GameData.player_village == d.village
	ctx["_player"] = player
	var hp := float(ctx.player_hp_pct)
	ctx["player_hp"] = "low" if hp < 0.35 else ("mid" if hp < 0.75 else "high")
	if player.has_method("equipped"):
		ctx["player_weapon"] = ItemConfig.item_name(int(player.call("equipped", "weapon"))) if int(player.call("equipped", "weapon")) > 0 else "none"
	# memória das conversas anteriores
	ctx["talked_today"] = int(s.flags.get("talked_day", -1)) == today
	ctx["days_since_talk"] = today - int(s.flags.get("talked_day", today))
	ctx["last_topic"] = str(s.flags.get("last_topic", ""))
	_memory_ctx(npc, ctx)
	ctx["village_rep"] = rep_of(d.village)
	ctx["player_money"] = int(player.money)
	ctx["known_counts"] = WorldMemory.known_counts(d, day_number())
	var fame := PlayerLog.renown(d.village)
	ctx["fame"] = fame.score
	ctx["fame_good"] = fame.good
	ctx["fame_bad"] = fame.bad
	ctx["fame_from"] = fame["from"]
	ctx["fame_from_name"] = WorldMemory.place_name(str(fame["from"]))
	ctx["fame_deed"] = fame.deed
	ctx["pardoned_here"] = bool(GameData.world_flags.get("pardoned_" + d.village, false))
	ctx["rep"] = rep_label(rep_of(d.village))
	ctx["village_food"] = WorldDirector.food_state(d.village)
	ctx["spied_on_me"] = d.id != "" and npc.state.flags.has("spied_day")
	ctx["river_stained"] = MineSite.river_stained() and d.village == WorldMemory.nearest_village(MineSite.center())   # rio sujo da mina velha
	ctx["visitor"] = GameData.world_actors.has(d.id)
	var nb = s.flags.get("newborn")
	ctx["has_newborn"] = nb is Dictionary and today - int(nb.get("day", -99)) <= 7
	if d.role == "merchant":
		ctx["no_stock"] = WorldDirector.no_stock(d.village, today)
		ctx["can_buy"] = player.money >= TRADE_BUY_PRICE and not ctx.no_stock
		ctx["can_sell"] = not _sellable().is_empty()
	return ctx

func _threat_near(p: Vector2) -> bool:
	for e in get_tree().get_nodes_in_group("enemies"):
		if is_instance_valid(e) and e.global_position.distance_to(p) < 260.0:
			return true
	return false

# Uma fala do banco (intent) para este NPC
func line(npc: VillagerNpc, intent: String, extra := {}) -> Dictionary:
	var ctx := context(npc)
	ctx.merge(extra, true)
	var picks := _bank().pick_many(intent, ctx, 5, randi() % 100000)
	for e in picks:
		if _fits(e, ctx):
			return e
	return picks[0] if not picks.is_empty() else {}

# Fala de recusa/grosseria ("Não.", ação refuse) só para quem é rival
static func _fits(e: Dictionary, ctx: Dictionary) -> bool:
	var text := str(e.get("text", ""))
	var known_name := bool(ctx.get("player_name_known", false))
	if not known_name and text.find("{player}") >= 0 and str(e.get("intent", "")) != "introduce_player_reply":
		return false
	if known_name and asks_name(text):
		return false
	var acts: Array = e.get("actions", [])
	if "refuse" in acts or "cross_arms" in acts:
		return str(ctx.get("relation", "")) == "rival"
	return true

func line_text(npc: VillagerNpc, intent: String, extra := {}) -> String:
	return fill(npc, str(line(npc, intent, extra).get("text", "")))

const ROLE_PT := {"farmer": "fazendeiro", "guard": "guarda", "merchant": "mercador", "blacksmith": "ferreiro",
	"innkeeper": "estalajadeiro", "healer": "curandeiro", "fisher": "pescador", "villager": "viajante"}

# Rumor/fofoca: se a linha for só a abertura ("Ei, psiu.", "Te conto uma
# coisa..."), junta com uma que tenha conteúdo
func news_text(npc: VillagerNpc, intent: String) -> String:
	return str(news_entry(npc, intent).get("text", ""))

# Fala de novidade com os efeitos da parte que tem conteúdo (ex.: learn)
func news_entry(npc: VillagerNpc, intent: String) -> Dictionary:
	var ctx := context(npc)
	if intent == "gossip":
		var others: Array = _village(npc.def.village).npcs
		if others.size() > 1:
			var o: NpcDef = others[randi() % others.size()]
			ctx["about_role"] = o.role
			ctx["about_role_pt"] = ROLE_PT.get(o.role, "viajante")
	var teaser := ""
	var content := {}
	var avoid := _avoid(npc)
	for which in [intent, "rumor"]:
		content = _bank().pick_fresh(which, ctx, avoid, func(x): return _fits(x, ctx) and not _is_teaser(str(x.get("text", ""))))
		if not content.is_empty():
			if randf() < 0.4:
				teaser = str(_bank().pick_fresh(which, ctx, avoid, func(x): return _is_teaser(str(x.get("text", "")))).get("text", ""))
			_said(npc, str(content.get("id", "")))
			break
	if content.is_empty():
		return {"text": teaser} if teaser != "" else {}
	var out: Dictionary = content.duplicate()
	if teaser != "":
		out.text = teaser + " " + str(content.text)
	return out

static func _is_teaser(t: String) -> bool:
	return t.ends_with("...") or t.to_lower().contains("psiu")

# Fala solta ao passar perto (balão): tópico _idle, se houver
func bark_line(npc: VillagerNpc) -> String:
	var sit := situation_line(npc)
	if sit != "":
		return sit
	if topics().topics.has("_idle"):
		return str(run_topic(npc, "_idle", false).get("text", ""))
	var intents := ["greeting", "time_flavor", "mood_line"]
	if _threat_near(npc.global_position):
		intents = ["danger_warning"]
	elif phase_tag(hour()) == "night":
		intents = ["night_warning", "greeting"]
	return line_text(npc, intents[randi() % intents.size()])

# ─── Combate: jogador agride NPC, guardas respondem ─────────────────────────

const HOSTILE_MS := 30000          # guardas perseguem por este tempo depois do último golpe
const HOSTILE_KILL_MS := 120000
const HOSTILE_RANGE := 320.0       # guarda a esta distância do jogador entra na briga
const HURT_FALLBACK := ["Ai! Ficou louco?", "Guardas! Socorro!", "Para com isso!", "Ei! O que é isso?"]
const GUARD_FALLBACK := ["Alto! Largue a arma!", "Você vai pagar por isso!", "Em nome da vila, pare!"]
var _hostile_until := 0
var _hostile_village := ""

# ─── Reputação por vila ──────────────────────────────────────────────────────
# Cada vila tem a sua (GameData.village_rep). Muda com o que o jogador faz lá;
# NPCs leem pela ctx "rep" (hated/distrusted/neutral/liked/hero) e "village_rep".

const REP := {
	"hit_npc": -5, "kill_npc": -40, "steal_caught": -15, "steal_seen": -10,
	"kill_monster": 3, "quest_done": 8, "helped": 4, "saved_npc": 6,
	"fled_escort": -10,
}
const REP_HOSTILE := -60           # guardas atacam ao ver o jogador
const STEAL_KEY := KEY_R
const STEAL_RANGE := 28.0
const STEAL_SEE := 130.0           # testemunha a esta distância pode ver o roubo

signal reputation_changed(village: String, value: int, delta: int, reason: String)

static func rep_of(village: String) -> int:
	return int(GameData.village_rep.get(village, 0))

static func rep_label(v: int) -> String:
	if v <= -50:
		return "hated"
	if v <= -15:
		return "distrusted"
	if v < 15:
		return "neutral"
	if v < 50:
		return "liked"
	return "hero"

func add_rep(village: String, reason: String, mult := 1.0) -> void:
	if village == "" or not REP.has(reason):
		return
	var old := rep_of(village)
	var dlt := int(round(float(REP[reason]) * mult))
	var v := clampi(old + dlt, -100, 100)
	GameData.village_rep[village] = v
	reputation_changed.emit(village, v, dlt, reason)
	if rep_label(old) != "hated" and rep_label(v) == "hated":
		var at: Vector2 = Vector2.ZERO
		if player and is_instance_valid(player):
			at = player.global_position
		else:
			var center: Variant = _village(village).get("center", Vector2.ZERO)
			if center is Vector2:
				at = center
		record_event("hated", {"village": village, "rep": v, "reason": reason}, at, "")

# vila onde fica este ponto ("" = fora de vila)
func village_at(pos: Vector2) -> String:
	var pl := WorldMemory.place_at(pos)
	return str(pl.id) if str(pl.get("kind", "region")) != "region" else ""

# ─── Roubo (tecla R perto de um NPC) ─────────────────────────────────────────

func _unhandled_input(ev: InputEvent) -> void:
	if ev is InputEventKey and ev.pressed and not ev.echo and ev.physical_keycode == STEAL_KEY:
		if dialogue and dialogue.is_open():
			return
		var best: VillagerNpc = null
		var bd := STEAL_RANGE
		for id in npcs:
			var n: VillagerNpc = npcs[id]
			if is_instance_valid(n) and n.can_be_hit() and not n.talking:
				var d := n.global_position.distance_to(player.global_position)
				if d < bd:
					bd = d
					best = n
		if best:
			try_steal(best)

# Chance maior pelas costas e à noite; guarda percebe mais. Um roubo por NPC por dia.
# Devolve "ok", "caught" ou "" (nada a roubar).
func try_steal(npc: VillagerNpc, roll := -1.0) -> String:
	var s := npc.state
	var today := day_number()
	if int(s.flags.get("robbed_day", -1)) == today:
		npc.say(_line_or(npc, "steal_empty", ["Já levaram tudo de mim hoje..."]), 2.0)
		return ""
	s.flags["robbed_day"] = today
	var chance := 0.45
	var facing := SpriteLibrary.dir_vector(npc.direction).normalized()
	if facing.dot(npc.global_position.direction_to(player.global_position)) < 0.0:
		chance += 0.25   # de costas para o jogador
	if str(context(npc).get("phase", "")) == "night":
		chance += 0.15
	if npc.def.role == "guard":
		chance -= 0.3
	if roll < 0.0:
		roll = randf()
	if roll > chance:
		s.relation_to_player -= 20
		s.trust = maxi(0, s.trust - 25)
		commit(s)
		record_event("theft", {"npc": npc.def.id, "caught": true}, npc.global_position, "", [npc.def.id])
		npc.say(_line_or(npc, "steal_caught", ["Ladrão! Guardas!", "Tira a mão daí!"]), 2.5)
		commit_crime(npc, "steal_caught", npc.global_position)
		return "caught"
	var coins := 3 + absi(hash(npc.def.id + str(today))) % 10
	player.money += coins
	if player.has_signal("money_changed"):
		player.emit_signal("money_changed", player.money)
	# alguém em volta pode ter visto (sem ser a vítima)
	for id in npcs:
		var w: VillagerNpc = npcs[id]
		if is_instance_valid(w) and w != npc and w.visible and not w.inside \
				and w.global_position.distance_to(npc.global_position) < STEAL_SEE and randf() < 0.5:
			record_event("theft", {"npc": npc.def.id, "caught": false, "seen_by": w.def.id}, npc.global_position, "", [w.def.id])
			w.say(_line_or(w, "steal_seen", ["Eu vi isso!", "Ei! Vi o que você fez."]), 2.5)
			commit_crime(npc, "steal_seen", npc.global_position, [w])
			return "ok"
	record_event("crime_unseen", {"reason": "steal", "npc": npc.def.id, "by": "unknown"}, npc.global_position, "", [])
	return "ok"

func on_saved_npc(npc) -> void:
	if not npc is VillagerNpc or not is_instance_valid(npc):
		return
	npc.state.relation_to_player += 10
	npc.state.trust = mini(100, npc.state.trust + 10)
	commit(npc.state)
	add_rep(npc.def.village, "saved_npc")
	record_event("saved_npc", {"npc": npc.def.id}, npc.global_position, "", [npc.def.id])
	npc.say(_line_or(npc, "saved_thanks", ["Você me salvou! Obrigado!", "Ufa... devo minha vida a você."]), 3.0)

func _call_guards(victim: VillagerNpc) -> void:
	for id in npcs:
		var g: VillagerNpc = npcs[id]
		if is_instance_valid(g) and g != victim and g.can_be_hit() and g.def.role == "guard" and g.fight_target == null and player_hostile_to(g):
			g._engage(player)
			g.say(_line_or(g, "guard_arrest", GUARD_FALLBACK), 2.5)

func player_hostile_to(npc: VillagerNpc) -> bool:
	if justice and justice.escorting():
		return false   # rendido: ninguém ataca durante a escolta
	if npc.def.role == "guard" and rep_of(npc.def.village) <= REP_HOSTILE and player and not bool(player.get("is_dead")) \
			and npc.global_position.distance_to(player.global_position) < HOSTILE_RANGE:
		return true   # vila que odeia o jogador: guarda ataca ao ver
	if Time.get_ticks_msec() > _hostile_until or player == null or bool(player.get("is_dead")):
		return false
	return npc.def.village == _hostile_village \
		and npc.global_position.distance_to(player.global_position) < HOSTILE_RANGE

func on_npc_hit_by_player(npc: VillagerNpc) -> void:
	var s := npc.state
	s.relation_to_player -= 8
	s.trust = maxi(0, s.trust - 10)
	commit(s)
	if not bool(s.flags.get("hit_said", false)) or randf() < 0.4:
		s.flags["hit_said"] = true
		npc.say(_line_or(npc, "npc_hurt", HURT_FALLBACK), 2.5)
	if npc.state.health > 0.0:
		commit_crime(npc, "hit_npc", npc.global_position)

func on_npc_down(npc: VillagerNpc, by_player: bool) -> void:
	if by_player:
		_mark_person_dead(npc.def.id, "player")
		record_event("npc_dead", {"npc": npc.def.id, "by": "player"}, npc.global_position, "")
		commit_crime(npc, "kill_npc", npc.global_position)
	else:
		npc.state.flags["down_day"] = day_number()
		record_event("npc_hurt", {"npc": npc.def.id, "by": "monster"}, npc.global_position)
	commit(npc.state)

# ─── Crime e denúncia (estilo GTA) ───────────────────────────────────────────
# Crime sem testemunha não existe para a vila. Quem viu corre até um guarda
# (ou denuncia depois de REPORT_MS, se não houver guarda por perto). Só na
# denúncia a reputação cai e os guardas ficam hostis. Guarda que vê: na hora.
# Calar a testemunha antes (ou fugir dela) evita a denúncia.

const WITNESS_SIGHT := 150.0       # vê o crime a esta distância (de dia)
const WITNESS_SIGHT_NIGHT := 80.0
const REPORT_MS := 25000           # sem guarda ativo: denuncia depois disto
const REPORT_REACH := 40.0         # chegou perto do guarda: denunciou
var crimes: Array = []             # pendentes: {village, reasons, witnesses, until, pos}

# Quem vê o ponto agora: perto, com linha de visão livre (casa/árvore/muro
# bloqueiam; gente e monstro não). Pelas costas vê só metade da distância.
func witnesses_of(pos: Vector2, victim: VillagerNpc = null, r := -1.0) -> Array:
	if r < 0.0:
		r = WITNESS_SIGHT_NIGHT if phase_tag(hour()) == "night" else WITNESS_SIGHT
	var out: Array = []
	for id in npcs:
		var n: VillagerNpc = npcs[id]
		if not is_instance_valid(n) or not n.can_be_hit() or n.state.health <= 0.0 or (n.talking and n != victim):
			continue
		if n == victim or sees(n, pos, r):
			out.append(n)
	return out

const EYE := Vector2(0, -14)       # altura dos olhos / do que é visto

func sees(n: VillagerNpc, pos: Vector2, r: float) -> bool:
	var from := n.global_position
	var d := from.distance_to(pos)
	if d > r:
		return false
	var facing := SpriteLibrary.dir_vector(n.direction).normalized()
	if d > r * 0.5 and facing != Vector2.ZERO and facing.dot((pos - from).normalized()) < -0.2:
		return false   # de costas: só percebe de perto
	return line_clear(from + EYE, pos + EYE)

# Raio do mundo (camada 1) ignorando corpos de gente: NPC, jogador, monstro
func line_clear(a: Vector2, b: Vector2) -> bool:
	var space := get_viewport().world_2d.direct_space_state if is_inside_tree() else null
	if space == null:
		return true
	var q := PhysicsRayQueryParameters2D.create(a, b, 1)
	var ex: Array[RID] = []
	for i in 8:
		q.exclude = ex
		var hit := space.intersect_ray(q)
		if hit.is_empty():
			return true
		var c = hit.get("collider")
		if c is CharacterBody2D or (c is Node and c.get_parent() is VillagerNpc):
			ex.append(hit.rid)
			continue
		return false
	return true

# ─── Ser notado (global): NPC desconfiado (agenda "secret" de missão) que vê o
# jogador com linha de visão livre por NOTICE_TIME. Primeiro "?", depois "!".
# Grava WorldMemory "spied" e PlayerLog "spotted"; roda "on_spotted" da agenda.
const WARY_SIGHT := 230.0
const WARY_SIGHT_NIGHT := 140.0
const NOTICE_TIME := 1.4
const SPOTTED_FALLBACK := ["Quem está aí?!", "Tem alguém aí... apareça!", "Você estava me seguindo?"]

func _update_wary() -> void:
	var pp := player.global_position
	var r := WARY_SIGHT_NIGHT if phase_tag(hour()) == "night" else WARY_SIGHT
	for id in npcs:
		var n: VillagerNpc = npcs[id]
		if not is_instance_valid(n) or n.inside or not n.state.alive or n.talking:
			continue
		if not bool(n.block.get("secret", false)) or spotted_in_block(n):
			n.notice = 0.0
			continue
		if sees(n, pp, r):
			var k := 2.0 if n.global_position.distance_to(pp) < r * 0.4 else 1.0
			var before := n.notice
			n.notice += TICK * k
			if before < NOTICE_TIME * 0.4 and n.notice >= NOTICE_TIME * 0.4:
				n.say("?", 1.4)
			if n.notice >= NOTICE_TIME:
				spotted(n)
		else:
			n.notice = maxf(0.0, n.notice - TICK * 0.5)

func spotted_in_block(n: VillagerNpc) -> bool:
	return str(n.state.flags.get("spotted_block", "")) == str(n.block.get("id", "")) + "@" + str(day_number())

func spotted(n: VillagerNpc) -> void:
	n.notice = 0.0
	n.state.flags["spotted_block"] = str(n.block.get("id", "")) + "@" + str(day_number())
	n.state.flags["spied_day"] = day_number()
	commit(n.state)
	n.face_at(player.global_position)
	n.say(_line_or(n, "spotted_spy", SPOTTED_FALLBACK), 3.0)
	var qid := str(n.block.get("quest", ""))
	var actor := ""
	var fx = null
	if qid != "" and quests:
		var list: Array = QuestDB.get_quest(qid).get("schedules", [])
		var i := int(n.block.get("sched", -1))
		if i >= 0 and i < list.size():
			actor = str(list[i].get("actor", ""))
			fx = list[i].get("on_spotted")
	record_event("spied", {"npc": n.def.id, "quest": qid}, player.global_position, "village", [n.def.id])
	PlayerLog.add("spotted", {"npc": n.def.id, "ref": actor, "quest": qid})
	if fx != null:
		quests.apply(fx, n, qid)

# ─── Conversa solta entre NPCs (balões), com o jogador por perto ─────────────
const CHAT_HEAR := 220.0
const CHAT_PAIR := 56.0
var _chat_t := 0.0
var _chat_cd := {}

# Conversa solta entre NPCs (banco npc_chat): desligada. Só falam entre si as
# conversas marcadas na missão (convos do QuestSystem).
const AMBIENT_CHAT := false

func _update_ambient_chat() -> void:
	if not AMBIENT_CHAT:
		return
	_chat_t -= TICK
	if _chat_t > 0.0:
		return
	_chat_t = 5.0
	var pp := player.global_position
	var now := Time.get_ticks_msec()
	var free := func(n) -> bool:
		return is_instance_valid(n) and n.visible and not n.inside and not n.talking and n.state.alive \
			and n._path.is_empty() and not n.bubble.showing() and not n.block.has("quest") \
			and n.fight_target == null and int(_chat_cd.get(n.def.id, 0)) < now
	for id in npcs:
		var a: VillagerNpc = npcs[id]
		if not free.call(a) or a.global_position.distance_to(pp) > CHAT_HEAR:
			continue
		for id2 in npcs:
			var b: VillagerNpc = npcs[id2]
			if b == a or not free.call(b) or a.global_position.distance_to(b.global_position) > CHAT_PAIR:
				continue
			_chat_cd[a.def.id] = now + 40000
			_chat_cd[b.def.id] = now + 40000
			_chat_pair(a, b)
			return

func _chat_pair(a: VillagerNpc, b: VillagerNpc) -> void:
	var lines := chat_lines(a, b)
	if lines.is_empty():
		return
	a.face_at(b.global_position)
	b.face_at(a.global_position)
	for ln in lines:
		var who: VillagerNpc = a if str(ln.get("who", "a")) == "a" else b
		var other: VillagerNpc = b if who == a else a
		if not is_instance_valid(who) or not is_instance_valid(other) or who.talking or other.talking \
				or who.global_position.distance_to(other.global_position) > CHAT_PAIR * 1.5:
			return
		var text := str(ln.get("text", "")).replace("{other}", other.def.display_name).replace("{me}", who.def.display_name)
		text = fill(who, text)
		if text == "":
			continue
		who.say(text, SpeechBubble.read_time(text))
		await get_tree().create_timer(SpeechBubble.read_time(text) + 0.3).timeout

# Troca entre dois NPCs: banco "npc_chat" (contexto de A; "with" filtra B).
# Sem entrada que sirva: uma fala solta de cada um (small_talk).
func chat_lines(a: VillagerNpc, b: VillagerNpc) -> Array:
	var ctx := context(a)
	var bctx := context(b)
	var fits_b := func(e: Dictionary) -> bool:
		var w: Dictionary = e.get("with", {})
		for k in w:
			if k == "same_village":
				if bool(w[k]) != (a.def.village == b.def.village):
					return false
				continue
			if k == "bond":
				var bd = a.def.bonds.get(b.def.id, "")
				var rel := str(bd.get("kind", "")) if bd is Dictionary else str(bd)
				if not rel in (w[k] if w[k] is Array else [w[k]]):
					return false
				continue
			var got = bctx.get(k)
			if got == null or not ((got in w[k]) if w[k] is Array else str(got) == str(w[k])):
				return false
		# só conversa de missão: a fala precisa depender de uma missão
		var cond: Dictionary = e.get("conditions", {})
		if not (cond.has("quest") or cond.has("quest_node")):
			return false
		return e.get("lines") is Array and not (e.lines as Array).is_empty()
	var e := pick_line("npc_chat", ctx, [], a, fits_b)
	return e.lines if not e.is_empty() else []

func commit_crime(victim: VillagerNpc, reason: String, pos: Vector2, seen: Array = []) -> String:
	var vid := victim.def.village if victim else village_at(pos)
	var ws: Array = seen if not seen.is_empty() else witnesses_of(pos, victim if victim and victim.state.health > 0.0 else null)
	if ws.is_empty():
		# ninguém viu: só um corpo/um sumiço, sem culpado
		record_event("crime_unseen", {"reason": reason, "npc": victim.def.id if victim else "", "by": "unknown"}, pos, "", [])
		return "unseen"
	var crime: Dictionary = {}
	for c in crimes:
		if c.village == vid:
			crime = c
	if crime.is_empty():
		crime = {"village": vid, "reasons": [], "witnesses": [], "until": Time.get_ticks_msec() + REPORT_MS, "pos": pos}
		crimes.append(crime)
	if not reason in crime.reasons:
		crime.reasons.append(reason)
	for w in ws:
		if not w.def.id in crime.witnesses:
			crime.witnesses.append(w.def.id)
	for w in ws:
		if w.def.role == "guard":
			_report(crime, w)
			return "reported"
	# uma testemunha corre atrás de um guarda: de preferência quem só viu
	# (a vítima foge), a que estiver mais perto de um guarda
	var order := ws.filter(func(x): return x != victim)
	order.sort_custom(func(x, y):
		var gx := _nearest_guard(x)
		var gy := _nearest_guard(y)
		return (x.global_position.distance_to(gx.global_position) if gx else INF) < (y.global_position.distance_to(gy.global_position) if gy else INF))
	if victim and victim in ws and reason != "kill_npc":
		order.append(victim)
	for w in order:
		var g := _nearest_guard(w)
		if g:
			w.run_to(g.global_position)
		if not bool(w.state.flags.get("crime_said", false)) or randf() < 0.5:
			w.state.flags["crime_said"] = true
			w.say(_line_or(w, "witness_flee", ["Vou chamar os guardas!", "Socorro! Guardas!"]), 2.5)
		break
	return "pending"

func _nearest_guard(n: VillagerNpc) -> VillagerNpc:
	var best: VillagerNpc = null
	var bd := INF
	for id in npcs:
		var g: VillagerNpc = npcs[id]
		if is_instance_valid(g) and g != n and g.def.role == "guard" and g.can_be_hit() and g.def.village == n.def.village:
			var d := g.global_position.distance_to(n.global_position)
			if d < bd:
				bd = d
				best = g
	return best

# a cada tick: testemunha chegou ao guarda? morreu/desmaiou (crime some)? prazo?
func _update_crimes() -> void:
	var now := Time.get_ticks_msec()
	for c in crimes.duplicate():
		var alive: Array = []
		for wid in c.witnesses:
			var st := state(wid)
			if st.alive and st.health > 0.0:
				alive.append(wid)
		c.witnesses = alive
		if alive.is_empty():
			crimes.erase(c)   # calou todo mundo: ninguém para contar
			continue
		for wid in alive:
			var w: VillagerNpc = npcs.get(wid)
			if w and is_instance_valid(w):
				var g := _nearest_guard(w)
				if g and g.global_position.distance_to(w.global_position) < REPORT_REACH:
					_report(c, g)
					break
				if g and w._flee_left <= 0.0:
					w.run_to(g.global_position)
		if crimes.has(c) and now > int(c.until):
			_report(c, null)

func _report(c: Dictionary, guard: VillagerNpc) -> void:
	crimes.erase(c)
	var vid := str(c.village)
	for r in c.reasons:
		add_rep(vid, str(r))
	var worst := "kill_npc" if "kill_npc" in c.reasons else str(c.reasons[0])
	record_event("crime_reported", {"reason": worst, "witnesses": c.witnesses}, c.pos, "", c.witnesses)
	_hostile_village = vid
	_hostile_until = maxi(_hostile_until, Time.get_ticks_msec() + (HOSTILE_KILL_MS if worst == "kill_npc" else HOSTILE_MS))
	if guard:
		guard.say(_line_or(guard, "guard_arrest", GUARD_FALLBACK), 2.5)
	_call_guards(null)

# ─── Para a Justiça (rendição/escolta) ───────────────────────────────────────
var justice: Justice

func hostile_village() -> String:
	return _hostile_village if Time.get_ticks_msec() <= _hostile_until else ""

func end_hostility() -> void:
	_hostile_until = 0
	crimes.clear()

func resume_hostility(vid: String, ms := HOSTILE_MS) -> void:
	_hostile_village = vid
	_hostile_until = Time.get_ticks_msec() + ms
	_call_guards(null)

# Cria (ou traz) um NPC num ponto agora, fora da rotina de spawn
func force_spawn(d: NpcDef, at: Vector2) -> VillagerNpc:
	var n: VillagerNpc = npcs.get(d.id)
	if n == null or not is_instance_valid(n):
		n = _make_spawn(d)
		npcs[d.id] = n
	if n.inside:
		n.inside = false
		n._apply_inside()
	n.position = n.nav.nearest_free(at) if n.nav else at
	return n

func end_talk_if(npc: VillagerNpc) -> void:
	if dialogue and dialogue.is_open() and dialogue.get("npc") == npc:
		dialogue.close()

func _line_or(npc: VillagerNpc, intent: String, fallback: Array) -> String:
	if intent in _bank().intents():
		var t := fill(npc, str(pick_line(intent, context(npc), [], npc).get("text", "")))
		if t != "":
			return t
	return str(fallback[randi() % fallback.size()])

func _relation_in_village(s: NpcState, vid: String) -> String:
	var rel := s.relation_label()
	match village_mood(vid):
		"alarm", "hostile":
			return "rival"
		"wary":
			if rel == "acquaintance":
				return "stranger"
	return rel

func _mood_in_village(mood: String, d: NpcDef) -> String:
	match village_mood(d.village):
		"alarm":
			return "angry" if d.role == "guard" else "scared"
		"hostile":
			return "angry"
	return mood

# Humor da vila com o jogador (todos os moradores herdam):
#  "alarm"   = denúncia ativa (guardas caçando): ninguém conversa, civis fogem
#  "hostile" = reputação odiada: todos tratam como rival
#  "wary"    = reputação desconfiada: ninguém passa de "estranho"
#  ""        = normal
func village_mood(vid: String) -> String:
	if vid == _hostile_village and Time.get_ticks_msec() <= _hostile_until and player and not bool(player.get("is_dead")):
		return "alarm"
	var r := rep_label(rep_of(vid))
	if r == "hated":
		return "hostile"
	if r == "distrusted":
		return "wary"
	return ""

const ALARM_REFUSE := ["Fique longe de mim!", "Guardas! Ele está aqui!", "Não me machuque!", "Saia daqui!"]

func talk(npc: VillagerNpc) -> void:
	# em combate com o jogador, ou vila em alarme: não há conversa
	if npc.fight_target == player or village_mood(npc.def.village) == "alarm":
		var intent := "guard_arrest" if npc.def.role == "guard" else "refuse"
		npc.say(_line_or(npc, intent, GUARD_FALLBACK if npc.def.role == "guard" else ALARM_REFUSE), 2.0)
		return
	if dialogue and not dialogue.is_open():
		dialogue.open(npc)

# Conversa começou: +1 de relação e +1 dia de conversa na primeira de cada dia
func on_talked(npc: VillagerNpc) -> void:
	var s := npc.state
	var day := day_number()
	if int(s.flags.get("talked_day", -1)) != day:
		s.flags["talked_day"] = day
		s.relation_to_player += 1
		s.talk_days += 1
	# Isso pertence ao estado deste NPC, não à matriz global. Cada pessoa
	# lembra individualmente que já conversou com o jogador.
	s.flags["met_player"] = true
	s.remember({"type": "talked", "day": day})
	s.last_seen_playtime = GameData.playtime
	_remember_met(npc.def.id)
	commit(s)

# Conversar com alguém já conta como conhecer: some o "Sabe onde está X?"
# daquele NPC e o encontro fica no save (known_people).
func _remember_met(id: String) -> void:
	if id == "":
		return
	var e = GameData.known_people.get(id, {})
	if not e is Dictionary:
		e = {}
	var day := day_number()
	if not e.has("day"):
		e["day"] = day
	if not e.has("from"):
		e["from"] = "met"
	if not bool(e.get("met", false)):
		e["met_day"] = day
	e["met"] = true
	GameData.known_people[id] = e

func _mark_person_dead(id: String, cause := "unknown") -> void:
	if id == "":
		return
	var e = GameData.known_people.get(id, {})
	if not e is Dictionary:
		e = {}
	e["dead"] = true
	e["dead_day"] = day_number()
	e["death_cause"] = cause
	if not e.has("death_heard"):
		e["death_heard"] = false
	GameData.known_people[id] = e

func _person_dead(id: String) -> bool:
	var d := def_of(id)
	if d == null:
		return false
	if not bool(state(id).alive):
		return true
	var e = GameData.known_people.get(id, {})
	return e is Dictionary and bool(e.get("dead", false))

func _person_alive(id: String) -> bool:
	return not _person_dead(id)

func _person_met(id: String) -> bool:
	var s: NpcState = state(id)
	return bool(s.flags.get("met_player", false))

# ─── Tópicos (topics.json) ───────────────────────────────────────────────────

# item pedido -> quantidade e moedas por unidade
const REQUESTS := {
	ItemConfig.ID.WOOD: {"qty": 3, "coins": 4},
	ItemConfig.ID.LEATHER: {"qty": 2, "coins": 7},
	ItemConfig.ID.WHEAT: {"qty": 3, "coins": 4},
	ItemConfig.ID.HEALTH_POTION: {"qty": 1, "coins": 12},
}

signal learned(fact_id: String, title: String)
signal request_paid(npc_id: String, coins: int)

var _topics: DialogueTopics

func topics() -> DialogueTopics:
	if _topics == null:
		_topics = DialogueTopics.new()
		_add_code_topics(_topics)
	return _topics

# Opções que o jogador vê agora (continuações + raiz)
func options_for(npc: VillagerNpc, follow: Array = [], keep_menu := false, exclude := {}, root := true) -> Array:
	# assunto já repetido demais hoje some do menu (o NPC cansou dele)
	var ex := exclude.duplicate()
	for id in npc.state.asked:
		if npc.state.asked_today_n(str(id), day_number()) >= 3 and not REPEAT_OK.has(str(id)) \
				and not bool(topics().get_topic(str(id)).get("repeatable", false)):
			ex[str(id)] = true
	# rótulo vazio = variantes já usadas hoje com este NPC
	var out: Array = topics().options(context(npc), follow, keep_menu, ex, root).filter(
		func(t): return _topic_person_alive(t) and topic_label(npc, t) != "" and _quest_topic_in_order(t))
	# Uma ação de missão ativa é urgente: ela precisa aparecer antes de
	# fofocas e assuntos comuns, especialmente ao voltar ao prefeito.
	var mission := _active_quest_options(npc, ex)
	var mids := {}
	for t in mission:
		mids[str(t.get("id", ""))] = true
	if not mission.is_empty():
		out = mission + out.filter(func(t): return not mids.has(str(t.get("id", ""))))
	if root and follow.is_empty():
		var ask := _person_ask_options(npc, ex)
		if not ask.is_empty():
			var aids := {}
			for t in ask:
				aids[str(t.get("id", ""))] = true
			out = out.filter(func(t): return not aids.has(str(t.get("id", ""))))
			out = mission + ask + out.filter(func(t): return not mids.has(str(t.get("id", "")))) if not mission.is_empty() else ask + out
			out = out.slice(0, DialogueTopics.MAX_OPTIONS)
	return out

# Assuntos que não devem ficar escondidos atrás de "Outro assunto…": de missão
# (ativa ou que pode começar), com prioridade >= 90 ou marcados "important".
func urgent_options(npc: VillagerNpc, exclude := {}) -> Array:
	return options_for(npc, [], false, exclude).filter(func(t):
		return t.has("quest_id") or bool(t.get("important", false)) or float(t.get("priority", 0)) >= 90.0)

func _quest_topic_in_order(topic: Dictionary) -> bool:
	if quests == null or not topic.has("quest_id"):
		return true
	var qid := str(topic.get("quest_id", ""))
	return quests.status(qid) != "none" or quests.can_start_in_order(qid)

func _active_quest_options(npc: VillagerNpc, exclude: Dictionary) -> Array:
	if quests == null:
		return []
	var ctx := context(npc)
	var out: Array = []
	for id in topics()._order:
		var t: Dictionary = topics().topics.get(str(id), {})
		if t.is_empty() or not t.has("quest_id") or bool(t.get("follow_only", false)):
			continue
		if exclude.has(str(id)) or quests.status(str(t.quest_id)) != "active":
			continue
		if not DialogueRules.check(t.get("requires", {}), ctx) or not _topic_person_alive(t):
			continue
		if topic_label(npc, t) != "":
			out.append(t)
	out.sort_custom(func(a, b): return int(a.get("priority", 0)) > int(b.get("priority", 0)))
	return out

func _topic_person_alive(topic: Dictionary) -> bool:
	if not str(topic.get("id", "")).begins_with("ask_about:"):
		return true
	var id := str(topic.get("target", ""))
	if _person_alive(id):
		return true
	var info = GameData.known_people.get(id, {})
	if not _person_dead(id) or not info is Dictionary or bool(info.get("death_heard", false)):
		return false
	var d := def_of(id)
	if d:
		var question := "O que aconteceu com %s?" % d.display_name
		topic["label"] = question
		topic["say"] = question
	return true

# Pessoas da vila sobre quem o jogador já ouviu falar (ou que são atores de
# objetivo de conversa de uma missão ativa). "Perguntar sobre X" só aparece na
# raiz da conversa; se o NPC já foi perguntado hoje, sai do menu até amanhã.
func _person_ask_options(npc: VillagerNpc, exclude: Dictionary) -> Array:
	var ids := {}
	for id in GameData.known_people:
		ids[str(id)] = true
	# só pergunta por quem o jogador conhece (viu ou ouviu falar): a missão só
	# muda a ordem, nunca põe na boca dele um nome que ele não ouviu
	var active := _quest_talk_people(npc.def.village)
	var cands: Array = []
	for id in ids:
		if id == npc.def.id:
			continue
		var d := def_of(id)
		if d == null or d.village != npc.def.village:
			continue
		var dead := _person_dead(str(id))
		var info = GameData.known_people.get(str(id), {})
		if dead:
			if info is Dictionary and bool(info.get("death_heard", false)):
				continue
		elif _person_met(id):
			continue
		if int(npc.state.asked_today_n("ask_about:" + id, day_number())) > 0:
			continue
		cands.append(d)
	if cands.is_empty():
		return []
	cands.sort_custom(func(a, b):
		var aa := 1 if a.id in active else 0
		var bb := 1 if b.id in active else 0
		if aa != bb:
			return aa > bb
		var af := 1 if a.rumor_fact != "" else 0
		var bf := 1 if b.rumor_fact != "" else 0
		if af != bf:
			return af > bf
		return a.id < b.id)
	var d: NpcDef = cands[0]
	var t := _make_ask_topic(d)
	var tid := str(t.id)
	if exclude.has(tid):
		return []
	topics().register_inline(t)
	return [t]

func _make_ask_topic(d: NpcDef) -> Dictionary:
	var label := "O que aconteceu com %s?" % d.display_name if _person_dead(d.id) else "Sabe onde está %s?" % d.display_name
	return {
		"id": "ask_about:" + d.id,
		"label": label,
		"say": label,
		"follow_only": true,
		"repeat_ok": true,
		"target": d.id,
		"replies": [{"intent": "person_where", "target": d.id}],
	}

func _quest_talk_people(vid: String) -> Array:
	var out: Array = []
	if quests == null:
		return out
	var qids: Array = []
	var tracked := quests.tracked()
	if tracked != "":
		qids.append(tracked)
	else:
		qids = quests.active_ids()
	for qid in qids:
		var q: Dictionary = QuestDB.get_quest(str(qid))
		var st: Dictionary = GameData.quests.get(str(qid), {})
		var node_id := str(st.get("node", ""))
		var node: Dictionary = q.get("nodes", {}).get(node_id, {})
		var actors: Dictionary = q.get("actors", {})
		var bound: Dictionary = st.get("actors", {})
		for o in node.get("objectives", []):
			if str(o.get("type", "")) != "talk":
				continue
			var actor := str(o.get("actor", ""))
			_add_quest_actor_person(out, vid, actors, bound, actor)
	return out

func _add_quest_actor_person(out: Array, vid: String, actors: Dictionary, bound: Dictionary, actor: String) -> void:
	var spec: Dictionary = actors.get(actor, {})
	var nid := str(bound.get(actor, spec.get("npc", "")))
	if nid == "":
		return
	var d := def_of(nid)
	# Ser alvo técnico de uma missão não significa que o jogador saiba quem é:
	# só entra se a matriz já conhece a pessoa (perceive).
	if d and d.village == vid and _person_alive(nid) and GameData.known_people.has(nid) and not nid in out:
		out.append(nid)

# ─── Matriz de pessoas: o jogador só conhece quem um texto que ele viu citou ──
# Regra única e global: PlayerLog.add repassa todo registro que tem "text"
# (fala ouvida, fala entreouvida, bilhete lido, pensamento, nó de missão no
# diário). Cada morador vivo citado pelo nome passa a ser conhecido, com a
# fonte gravada. Nada revela pessoa por fora desse caminho.
func perceive(data: Dictionary) -> void:
	var text := str(data.get("text", ""))
	var source := str(data.get("npc", data.get("ref", data.get("quest", ""))))
	var vid := _text_village(data)
	if not villages.has(vid):
		return
	for d in villages[vid].npcs:
		if GameData.known_people.has(d.id) or d.id == source or not _person_alive(d.id):
			continue
		if _names_in(text, d.display_name):
			GameData.known_people[d.id] = {"day": day_number(), "from": source}

# Um texto cita gente da vila a que pertence: a de quem fala; sem quem fale,
# a dos personagens da missão; sem missão, o lugar onde o jogador está.
func _text_village(data: Dictionary) -> String:
	var who := def_of(str(data.get("npc", "")))
	if who:
		return who.village
	var q: Dictionary = QuestDB.get_quest(str(data.get("quest", "")))
	for role in q.get("actors", {}):
		var d := def_of(str(q.actors[role].get("npc", "")))
		if d:
			return d.village
	return PlayerLog.place

static func _names_in(text: String, name: String) -> bool:
	var re := RegEx.new()
	re.compile("(?<!\\p{L})" + name + "(?!\\p{L})")
	return name != "" and re.search(text) != null

# ─── Fofoca sobre pessoas e onde estão ──────────────────────────────────────
# "Você soube de alguém?" entra no papo (chat) como intent person_gossip.
# Quem ouve fica sabendo da pessoa (GameData.known_people) e pode perguntar
# "Sabe onde está X?" aos moradores da mesma vila. A localização sai da
# rotina atual + construção/nome do lugar + direção a partir do centro da vila.
func _person_gossip_entry(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	var rel := str(ctx.get("relation", "stranger"))
	if rel == "rival":
		return {}
	var active := _quest_talk_people(npc.def.village)
	var cands: Array = []
	for d in _village(npc.def.village).npcs:
		if d.id == npc.def.id or not bool(state(d.id).alive):
			continue
		if GameData.known_people.has(d.id) or _naming_rumors(d).is_empty():
			continue
		cands.append(d)
	if cands.is_empty():
		return {}
	cands.sort_custom(func(a, b):
		var aa := 2 if a.id in active else (1 if a.rumor_fact != "" else 0)
		var bb := 2 if b.id in active else (1 if b.rumor_fact != "" else 0)
		if aa != bb:
			return aa > bb
		return a.id < b.id)
	var best := 2 if str(cands[0].id) in active else (1 if cands[0].rumor_fact != "" else 0)
	var top: Array = []
	for d in cands:
		var sc := 2 if str(d.id) in active else (1 if d.rumor_fact != "" else 0)
		if sc == best:
			top.append(d)
	var d: NpcDef = top[randi() % top.size()]
	if not _will_gossip_about(npc, d, rel):
		return {}
	var line := _gossip_line(npc, d)
	if line == "":
		return {}
	return {"text": line, "next": [_make_ask_topic(d)]}

func _will_gossip_about(npc: VillagerNpc, target: NpcDef, rel: String) -> bool:
	var k := npc.def
	var chance := 0.25 + 0.50 * float(k.personality.get("sociability", 0.5))
	if rel in ["friend", "close"]:
		chance += 0.10
	elif rel == "stranger":
		chance -= 0.10
	if k.bonds.has(target.id):
		chance += 0.20
	if target.rumor_fact != "":
		chance += 0.10
	for tag in ["boatos", "rumores", "vizinhos", "rotina"]:
		if tag in k.knowledge:
			chance += 0.10
			break
	chance = clampf(chance, 0.05, 0.95)
	return randf() < chance

func _gossip_line(npc: VillagerNpc, target: NpcDef) -> String:
	# Fofoca é conteúdo autorado: nada de frase genérica repetida por vários NPCs.
	var lines := _naming_rumors(target)
	if lines.is_empty():
		return ""
	return str(lines[randi() % lines.size()])

# Só vale como fofoca a fala que diz o nome da pessoa: é ela que, ouvida,
# ensina quem é (perceive). Sem o nome, o jogador não teria por quem perguntar.
func _naming_rumors(d: NpcDef) -> Array:
	return d.rumor_lines.filter(func(l): return _names_in(str(l), d.display_name))

func _person_where_entry(npc: VillagerNpc, target_id: String, ctx: Dictionary) -> Dictionary:
	var d := def_of(target_id)
	if d == null:
		return {"text": "Não sei de quem você está falando."}
	if _person_dead(target_id):
		var info = GameData.known_people.get(target_id, {})
		if not info is Dictionary:
			info = {}
		var first_notice := not bool(info.get("death_heard", false))
		info["death_heard"] = true
		GameData.known_people[target_id] = info
		var day_text := ""
		if info.has("dead_day"):
			day_text = " Isso aconteceu no dia %d." % int(info.dead_day)
		var prefix := "Soube do falecimento de %s." if first_notice else "%s já faleceu."
		return {"text": (prefix % d.display_name) + day_text + " Não há mais uma localização para encontrar."}
	var t: VillagerNpc = npcs.get(target_id)
	if is_instance_valid(t) and t != npc and t.visible and not t.inside \
			and t.global_position.distance_to(npc.global_position) < PERCEIVE_R \
			and line_clear(npc.global_position + EYE, t.global_position + EYE):
		t.blink_name()
		var dir := direction_word(t.global_position - npc.global_position)
		return {"text": "%s? Está ali, ó%s." % [d.display_name, ", pro " + dir if dir != "" else ""]}
	if _person_knows_where(npc, d, str(ctx.get("relation", "stranger"))):
		var w := whereabout_text(d)
		if w != "":
			return {"text": w}
	var pool := [
		"Não sei onde %s está agora. Pergunta pra outra pessoa da vila." % d.display_name,
		"Não vi %s hoje. Tenta perguntar por aí." % d.display_name,
		"Sei não. %s vive mudando de lugar." % d.display_name,
	]
	var i := absi(hash(npc.def.id + ":dunno:" + target_id + ":" + str(day_number()))) % pool.size()
	return {"text": str(pool[i])}

const PERCEIVE_R := 260.0        # raio de percepção global do NPC (vê quem está perto)

static func direction_word(v: Vector2) -> String:
	if v.length() < 40.0:
		return ""
	var dirs := ["leste", "sudeste", "sul", "sudoeste", "oeste", "noroeste", "norte", "nordeste"]
	return dirs[posmod(roundi(v.angle() / (PI / 4.0)), 8)]

func _person_knows_where(npc: VillagerNpc, target: NpcDef, rel: String) -> bool:
	if rel == "rival":
		return false
	var k := npc.def
	if WorldMemory.is_seer(k) or "all_seeing" in k.knowledge:
		return true
	var chance := 0.30 + 0.35 * float(k.personality.get("sociability", 0.5))
	if rel in ["friend", "close"]:
		chance += 0.10
	elif rel == "stranger":
		chance -= 0.08
	if k.bonds.has(target.id):
		chance += 0.25
	if k.role == target.role:
		chance += 0.15
	if target.role == "guard":
		chance += 0.15
	for tag in ["rotina", "vizinhos", "boatos", "rumores", "monstros", "caminhos"]:
		if tag in k.knowledge:
			chance += 0.05
	chance = clampf(chance, 0.08, 0.95)
	var roll := float(absi(hash(k.id + ":where:" + target.id + ":" + str(day_number()))) % 1000) / 1000.0
	return roll < chance

const ACTION_PHRASE := {
	"farm_work": "trabalhando", "farm_plant": "plantando", "farm_harvest": "colhendo",
	"guard_patrol": "em ronda", "look_around": "de olho na vila", "scan_horizon": "vigiando",
	"check_weapon": "conferindo a arma", "light_torch": "acendendo uma tocha",
	"show_goods": "atendendo", "trade_open": "atendendo clientes", "haggle": "negociando",
	"close_shop": "fechando a loja", "check_pockets": "conferindo o caixa",
	"cook": "cozinhando", "sweep": "varrendo", "serve_food": "almoçando",
	"small_talk": "conversando", "gossip_share": "trocando fofoca", "sit_down": "sentado",
	"lie_down": "dormindo", "read_book": "lendo", "tend_wound": "cuidando de feridos",
	"cast_heal": "curando", "pray_altar": "rezando", "hammer_work": "martelando ferro",
	"smith_cool": "esfriando o ferro", "fish_work": "pescando", "set_trap": "armando rede",
	"carry_goods": "carregando carga", "pet_animal": "cuidando dos bichos",
	"stretch": "se espreguiçando", "yawn": "bocejando", "sigh": "suspirando",
	"wipe_sweat": "limpando o suor",
}

func _action_phrase(block: Dictionary) -> String:
	for a in block.get("actions", []):
		var k := str(a)
		if ACTION_PHRASE.has(k):
			return str(ACTION_PHRASE[k])
	return ""

func whereabout_text(d: NpcDef) -> String:
	var h := hour()
	var bl := block_for(d, h)
	if bl.is_empty():
		return ""
	if bool(bl.get("away", false)):
		return d.display_name + "? Saiu da vila, não sei pra onde."
	if bl.has("quest"):
		return d.display_name + "? Saiu pra resolver alguma coisa " + _where_dir(d, bl, false, {}) + "."
	var inside := NpcRoutine.inside_for(d, bl)
	var loc := str(bl.get("location", "village"))
	var bid := NpcRoutine.building_for(d, bl)
	var b: Dictionary = buildings.get(bid, {})
	var use := str(b.get("use", ""))
	var place := ""
	if inside:
		match use:
			"shop": place = "na loja"
			"inn": place = "na estalagem"
			"clinic": place = "no curandeiro"
			"forge": place = "na forja"
			"barracks": place = "no quartel"
			"house", "farmhouse", "": place = "em casa"
			_: place = "em " + use
	else:
		match loc:
			"home": place = "em casa"
			"farm": place = "na roça"
			"gate": place = "no portão"
			"market": place = "no mercado"
			"river": place = "no rio"
			"clinic": place = "no curandeiro"
			"forge": place = "na forja"
			"inn": place = "na estalagem"
			_: place = "pela vila"
	var dir := _where_dir(d, bl, inside, b)
	var act := _action_phrase(bl)
	var out := d.display_name + "? Agora está " + place
	if dir != "":
		out += ", " + dir
	if act != "":
		out += ", " + act
	return out + "."

func _where_dir(d: NpcDef, block: Dictionary, inside: bool, b: Dictionary) -> String:
	var p := Vector2.INF
	if not inside:
		var vp = virtual_pos(d, hour())
		if vp != null:
			p = vp
	if p == Vector2.INF:
		if b.has("door"):
			p = b.door
		else:
			var loc := str(block.get("location", "village"))
			var pts: Array = d.places.get(loc, [])
			if pts.is_empty():
				pts = d.places.get("village", d.places.get("home", []))
			if not pts.is_empty():
				p = pts[absi(hash(d.id)) % pts.size()]
	if p == Vector2.INF:
		return ""
	var center: Vector2 = _village(d.village).get("center", Vector2.ZERO)
	if center == Vector2.ZERO:
		return ""
	var delta := p - center
	var dist := delta.length()
	if dist < 90.0:
		return ""
	var dx := delta.x
	var dy := delta.y
	var ns := "norte" if dy < 0.0 else "sul"
	var lo := "leste" if dx > 0.0 else "oeste"
	if absf(dx) < 70.0 or absf(dx) > absf(dy) * 1.8:
		return "ao " + lo + " da vila" if absf(dx) >= 70.0 else "ao " + ns + " da vila"
	if absf(dy) < 70.0 or absf(dy) > absf(dx) * 1.8:
		return "ao " + ns + " da vila"
	var diag := ""
	if ns == "norte":
		diag = "nordeste" if lo == "leste" else "noroeste"
	else:
		diag = "sudeste" if lo == "leste" else "sudoeste"
	return "ao " + diag + " da vila"

func topic_label(npc: VillagerNpc, t: Dictionary) -> String:
	return fill(npc, _variant(npc, t.get("label", t.get("id", "")), str(t.get("id", ""))))

func topic_say(npc: VillagerNpc, t: Dictionary) -> String:
	if not t.has("say"):
		return topic_label(npc, t)
	return fill(npc, _variant(npc, t.say, str(t.get("id", "")) + ":say", str(t.get("id", ""))))

# label/say pode ser lista: textos soltos ou {"when": {...}, "text": "..."}.
# Vale a primeira com `when` que passar; senão sorteia entre os textos soltos
# (fixo para este NPC neste dia, para a opção não mudar a cada olhada).
func _variant(npc: VillagerNpc, v, key: String, base := "") -> String:
	if not v is Array:
		return str(v)
	var i := _variant_pick(npc, v, base if base != "" else key)
	if i < 0:
		return ""
	var x = v[i]
	return str(x.get("text", "")) if x is Dictionary else str(x)

# Índice da variante: a 1ª com `when` que passa e ainda não foi usada hoje com
# este NPC; senão uma solta (fixa no dia). Todas usadas = -1 (o assunto some
# do menu até amanhã: "Você parece cansado." não volta em loop)
func _variant_pick(npc: VillagerNpc, v: Array, base: String) -> int:
	var ctx := context(npc)
	var used := _used_variants(npc, base)
	var plain: Array = []
	for i in v.size():
		var x = v[i]
		if used.has(i):
			continue
		if x is Dictionary and x.has("when"):
			if DialogueRules.check(x.when, ctx):
				return i
		else:
			plain.append(i)
	if plain.is_empty():
		return -1
	return plain[absi(hash(npc.def.id + base + str(day_number()))) % plain.size()]

func _used_variants(npc: VillagerNpc, base: String) -> Array:
	var all = npc.state.flags.get("used_var", {})
	var u = all.get(base, {}) if all is Dictionary else {}
	if not u is Dictionary or int(u.get("day", -1)) != day_number():
		return []
	return u.get("idx", [])

func _mark_variant(npc: VillagerNpc, base: String, i: int) -> void:
	var all = npc.state.flags.get("used_var", {})
	if not all is Dictionary:
		all = {}
	var idx := _used_variants(npc, base).duplicate()
	if not i in idx:
		idx.append(i)
	all[base] = {"day": day_number(), "idx": idx}
	npc.state.flags["used_var"] = all

# Roda um tópico: escolhe a 1ª resposta com fala, aplica efeitos e devolve
# {text, next, keep_menu, end}. apply=false só escolhe a fala (balão solto).
func run_topic(npc: VillagerNpc, topic_id: String, apply := true) -> Dictionary:
	# O conjunto mínimo usa ids curtos (`need`/`deliver`); o banco completo usa
	# ids descritivos. Mantemos os aliases para os dois formatos de dados.
	var aliases := {"need": "need_help", "deliver": "request_status"}
	var resolved_id := str(aliases.get(topic_id, topic_id)) if topics().get_topic(topic_id).is_empty() else topic_id
	var t: Dictionary = topics().get_topic(resolved_id)
	var ctx := context(npc)
	var out: Dictionary = {"text": "", "next": [], "keep_menu": false, "end": false}
	if t.is_empty():
		return out
	var rep := _repeat_line(npc, resolved_id, t, ctx) if apply else ""
	# assunto de missão repetido: o NPC lembra a pista em vez de só repetir
	var quest_hint := ""
	if apply and t.has("quest_id") and quests and npc.state.asked.has(resolved_id):
		quest_hint = quests.hint_for(str(t.quest_id))
	if rep == "!":
		# já perguntou demais: só a reação, sem a resposta de novo
		out.text = _repeat_text(npc, resolved_id, ctx, 2)
		npc.state.mark_asked(resolved_id, day_number())
		if npc.state.asked_today_n(resolved_id, day_number()) >= 3:
			npc.state.relation_to_player -= 1
		commit(npc.state)
		return out
	# a variante escolhida do rótulo pode ter respostas próprias: a pergunta
	# "Você parece cansado." recebe resposta sobre cansaço, não papo genérico
	var vi := -1
	var src := t
	if t.get("label") is Array:
		vi = _variant_pick(npc, t.label, resolved_id)
		if vi >= 0 and t.label[vi] is Dictionary and t.label[vi].has("replies"):
			src = t.label[vi]
	if apply and vi >= 0:
		_mark_variant(npc, resolved_id, vi)
	for r0 in topics().replies(src, ctx):
		var r: Dictionary = r0
		# "Precisa de algo?": nem todo NPC precisa. Quem tem missão secundária
		# para dar puxa a conversa da missão; quem não precisa diz que não.
		var rfx = r.get("effects", {})
		if rfx is Dictionary and bool(rfx.get("start_request", false)) and not npc.state.flags.get("request") is Dictionary:
			var need := npc_need(npc, ctx)
			if need.begins_with("quest:"):
				return run_topic(npc, need.substr(6), apply)
			if need == "":
				r = {"intent": "request_none"}
		if not r.has("intent") and _bank().count(resolved_id) > 0:
			r = r.duplicate()
			r["intent"] = resolved_id
		if bool(ctx.get("player_name_known", false)) and str(r.get("intent", "")) in NAME_ASK_INTENTS:
			continue
		var entry: Dictionary = _reply_line(npc, r, ctx)
		if entry.is_empty():
			continue
		out.text = fill(npc, str(entry.get("text", "")))
		# continuação: a da própria fala (o que o NPC acabou de dizer) vale mais
		# que a genérica da resposta
		var nx = entry.get("next", r.get("next", []))
		out.next = nx if nx is Array else []
		out.keep_menu = bool(entry.get("keep_menu", r.get("keep_menu", false)))
		if apply:
			var fx: Dictionary = {}
			var response_fx = r.get("effects", {})
			if response_fx is Dictionary:
				fx = response_fx.duplicate()
			var entry_fx = entry.get("effects", {})
			if entry_fx is Dictionary:
				fx.merge(entry_fx)
			out.end = bool(fx.get("end", false))
			if t.has("quest_id"):
				fx["_quest"] = t.quest_id
			var extra := apply_effects(npc, fx, entry)
			if extra != "":
				out.text = (out.text + " " + extra).strip_edges()
		if rep != "":
			out.text = rep + " " + out.text
		if quest_hint != "" and out.text.find(quest_hint) < 0:
			out.text = (out.text + " Já te disse: " + quests.fill(str(t.quest_id), quest_hint)).strip_edges()
		break
	if apply and quests and not resolved_id.begins_with("_"):
		quests.on_event("talk", {"npc": npc, "topic": resolved_id, "env": ctx})
	if apply and not resolved_id.begins_with("_"):
		npc.state.mark_asked(resolved_id, day_number())
		if not bool(t.get("follow_only", false)):
			npc.state.flags["last_topic"] = resolved_id
		commit(npc.state)
	return out

# Assuntos que o jogador pode puxar quantas vezes quiser
const REPEAT_OK := {"need_help": true, "request_status": true, "need": true, "deliver": true}

# Repetição no mesmo dia: "" = normal; texto = prefixo ("Como eu disse…");
# "!" = só a reação, o NPC não responde de novo
func _repeat_line(npc: VillagerNpc, id: String, t: Dictionary, ctx: Dictionary) -> String:
	if id.begins_with("_") or bool(t.get("follow_only", false)) or REPEAT_OK.has(id) or bool(t.get("repeat_ok", false)) or t.has("quest_id"):
		return ""
	var n := npc.state.asked_today_n(id, day_number())
	if bool(t.get("repeatable", false)):
		# papo livre (conversar): continua, mas o NPC nota a insistência
		return _repeat_text(npc, id, ctx, 1) if n >= 2 and randf() < 0.5 else ""
	if n == 0:
		return ""
	if n == 1:
		return _repeat_text(npc, id, ctx, 1)
	return "!"

# Banco: intent "repeat_<topico>" ou "repeat_question" (nível 1 = lembra,
# 2 = já cansou: ctx.repeat_level); senão frases fixas por relação
func _repeat_text(npc: VillagerNpc, id: String, ctx: Dictionary, level: int) -> String:
	var c := ctx.duplicate()
	c["repeat_level"] = level
	c["repeat_topic"] = id
	for intent in ["repeat_" + id, "repeat_question"]:
		var e: Dictionary = _line_ctx(intent, c, npc)
		if not e.is_empty() and str(e.get("text", "")) != "":
			return fill(npc, str(e.text))
	var close := npc.state.relation_to_player >= 20
	var pool: Array
	if level == 1:
		pool = ["Como eu disse…", "De novo isso? Bom…", "Já te falei, mas vá lá:", "Você já me perguntou isso hoje."] if not close else ["Ha, de novo? Tá bom:", "Esqueceu já? Então:", "Como eu te disse mais cedo:"]
	else:
		pool = ["Já respondi isso. Duas vezes.", "Você tá me testando?", "Pergunta outra coisa, vai.", "…", "Não mudou nada desde a última vez."] if not close else ["Você tá bem? Já falamos disso!", "Ha! De novo? Muda de assunto.", "Hoje você tá esquecido, hein."]
	return str(pool[randi() % pool.size()])

# A fala de uma resposta: do banco (intent, ou um de vários) e, se o banco não
# tiver nenhuma que sirva, o "text" da resposta
func _reply_line(npc: VillagerNpc, r: Dictionary, ctx: Dictionary) -> Dictionary:
	var intents: Array = []
	var raw_intent = r.get("intent")
	if raw_intent is Array:
		intents = raw_intent.duplicate()
	elif r.has("intent"):
		intents = [str(raw_intent)]
	intents = intents.duplicate()
	intents.shuffle()
	for intent in intents:
		var e: Dictionary = {}
		var intent_id := str(intent)
		if intent_id == "rumor" or intent_id == "gossip":
			e = news_entry(npc, intent_id)
		elif intent_id == "person_gossip":
			e = _person_gossip_entry(npc, ctx)
		elif intent_id == "person_where":
			e = _person_where_entry(npc, str(r.get("target", "")), ctx)
		else:
			e = _line_ctx(intent_id, ctx, npc)
		if not e.is_empty() and str(e.get("text", "")) != "":
			return e
	if r.has("text"):
		var tx = r.get("text")
		if tx is Array:
			var opts: Array = tx.duplicate()
			if bool(ctx.get("player_name_known", false)):
				var keep := opts.filter(func(x): return not asks_name(str(x)))
				if not keep.is_empty():
					opts = keep
			var avoid := _avoid(npc)
			var fresh := opts.filter(func(x): return not avoid.has("txt:" + str(x)))
			if not fresh.is_empty():
				opts = fresh
			tx = opts[randi() % opts.size()] if not opts.is_empty() else ""
			_said(npc, "txt:" + str(tx))
		return {"text": str(tx)}
	return {}

func _line_ctx(intent: String, ctx: Dictionary, npc: VillagerNpc = null) -> Dictionary:
	var e := _bank().pick_fresh(intent, ctx, _avoid(npc), func(x): return _fits(x, ctx))
	if not e.is_empty() and npc:
		_said(npc, str(e.get("id", "")))
	return e

# Falas ditas há pouco (por este NPC e por qualquer um), para não repetir
const RECENT_NPC := 12
const RECENT_ALL := 40
var _recent_all: Array = []

func _avoid(npc: VillagerNpc) -> Dictionary:
	var out := {}
	for id in _recent_all:
		out[id] = true
	if npc:
		for id in npc.state.flags.get("recent_lines", []):
			out[str(id)] = true
	return out

func _said(npc: VillagerNpc, id: String) -> void:
	if id == "":
		return
	_recent_all.append(id)
	if _recent_all.size() > RECENT_ALL:
		_recent_all.pop_front()
	var mine: Array = npc.state.flags.get("recent_lines", [])
	mine.append(id)
	if mine.size() > RECENT_NPC:
		mine = mine.slice(mine.size() - RECENT_NPC)
	npc.state.flags["recent_lines"] = mine

# Efeitos de uma resposta/fala; devolve texto extra (pagamento do pedido)
func apply_effects(npc: VillagerNpc, fx: Dictionary, entry: Dictionary = {}) -> String:
	var s := npc.state
	var extra := ""
	if fx.has("relation"):
		s.relation_to_player += int(fx.relation)
	if fx.has("trust"):
		s.trust = clampi(s.trust + int(fx.trust), 0, 100)
	if fx.has("mood"):
		s.mood = str(fx.mood)
	if fx.get("flag") is Dictionary:
		if bool(fx.flag.get("knows_player_name", false)) and not bool(s.flags.get("knows_player_name", false)) \
				and is_key_person(npc.def.id):
			record_event("introduced", {"npc": npc.def.id}, player.global_position, "", [npc.def.id])
		s.flags.merge(fx.flag, true)
	if fx.get("world_flag") is Dictionary:
		GameData.world_flags.merge(fx.world_flag, true)
	# acordos / paz / perdão (líder): pagar, mudar a reputação da vila dele
	if fx.has("pay") and int(player.money) >= int(fx.pay):
		player.money -= int(fx.pay)
	if fx.has("rep") or fx.has("rep_min"):
		var vid := npc.def.village
		var old := rep_of(vid)
		var v := old + int(fx.get("rep", 0))
		if fx.has("rep_min"):
			v = maxi(v, int(fx.rep_min))
		v = clampi(v, -100, 100)
		if v != old:
			GameData.village_rep[vid] = v
			reputation_changed.emit(vid, v, v - old, "deal")
		record_event("deal", {"npc": npc.def.id, "village": vid, "rep": v - old, "pay": int(fx.get("pay", 0)),
			"line": str(entry.get("id", ""))}, player.global_position, "", [npc.def.id])
	if bool(fx.get("introduce", false)):
		s.flags["introduced"] = true
	if fx.has("learn"):
		for f in (fx.learn if fx.learn is Array else [fx.learn]):
			learn(str(f), npc)
	if bool(fx.get("start_request", false)) and not s.flags.get("request") is Dictionary:
		var item := int(entry.get("effects", {}).get("request_item_id", fx.get("request_item_id", 0)))
		if not REQUESTS.has(item):
			item = REQUESTS.keys()[absi(hash(npc.def.id + str(day_number()))) % REQUESTS.size()]
		s.flags["request"] = {"item": item, "qty": REQUESTS[item].qty}
		extra = "(%d× %s)" % [REQUESTS[item].qty, ItemConfig.item_name(item)]
	if bool(fx.get("cancel_request", false)):
		s.flags.erase("request")
	if fx.has("quest") and quests:
		var qx := quests.apply(fx.quest, npc, str(fx.get("_quest", "")))
		if qx != "":
			extra = (extra + " " + qx).strip_edges()
	if fx.has("trade"):
		_trade_village = npc.def.village
		extra = _trade(str(fx.trade))
	if str(fx.get("action", "")) == "heal" and npc.def.role == "healer":
		player.health = player.max_health
		player.emit_signal("health_changed", player.health, player.max_health)
		extra = "(Vida restaurada.)"
	if bool(fx.get("complete_request", false)):
		var coins := complete_request(npc)
		if coins > 0:
			get_tree().call_group("hud", "show_toast", "+%d moedas" % coins)
	commit(s)
	return extra

# Entrega o pedido: tira os itens, paga, melhora a relação
func complete_request(npc: VillagerNpc) -> int:
	var s := npc.state
	var req = s.flags.get("request")
	if not req is Dictionary:
		return 0
	var item := int(req.item)
	var qty := int(req.qty)
	if not player.remove_item(item, qty):
		return 0
	var coins: int = int(REQUESTS.get(item, {"coins": 3}).coins) * qty
	player.money += coins
	s.flags.erase("request")
	s.flags["request_done_day"] = day_number()
	s.flags["helped_day"] = day_number()
	s.relation_to_player += 5
	s.mood = "happy"
	s.remember({"type": "player_helped", "item": item, "qty": qty, "time": GameData.playtime})
	record_event("helped", {"npc": npc.def.id, "item": item, "qty": qty}, player.global_position, "", [npc.def.id])
	add_rep(npc.def.village, "helped")
	commit(s)
	request_paid.emit(npc.def.id, coins)
	return coins

func learn(fact_id: String, npc: VillagerNpc = null) -> void:
	if fact_id == "" or GameData.knows.has(fact_id):
		return
	GameData.knows[fact_id] = {"day": day_number(), "from": npc.def.id if npc else ""}
	var title := topics().fact_title(fact_id)
	learned.emit(fact_id, title)
	get_tree().call_group("hud", "show_toast", "Você descobriu: " + title)

# Placeholders das falas
func fill(npc: VillagerNpc, text: String) -> String:
	if text.find("{") < 0:
		return text
	var req = npc.state.flags.get("request")
	var reps := {
		"{name}": npc.def.display_name,
		"{role_label}": npc.def.role_label,
		"{player}": GameData.player_name,
	}
	if req is Dictionary:
		reps["{item}"] = ItemConfig.item_name(int(req.item))
		reps["{qty}"] = str(int(req.qty))
	reps["{village}"] = VillageConfig.display_name(npc.def.village)
	if text.find("{healer_name}") >= 0:
		var hn := "o curandeiro"
		for o in _village(npc.def.village).get("npcs", []):
			if o.role == "healer":
				hn = o.display_name
				break
		reps["{healer_name}"] = hn
	if text.find("{mem_") >= 0:
		reps.merge(_mem_reps(npc))
	if text.find("{bond_") >= 0 and not npc.def.bonds.is_empty():
		var bid: String = npc.def.bonds.keys()[0]
		var bd := def_of(bid)
		reps["{bond_name}"] = bd.display_name if bd else bid.get_slice("_", bid.get_slice_count("_") - 1).capitalize()
		var b = npc.def.bonds[bid]
		reps["{bond_kind}"] = str(b.get("kind", b)) if b is Dictionary else str(b)
	if text.find("{about_") >= 0:
		var others: Array = _village(npc.def.village).npcs
		if others.size() > 1:
			var o: NpcDef = others[randi() % others.size()]
			reps["{about_name}"] = o.display_name
			reps["{about_role}"] = o.role_label
	for k in reps:
		text = text.replace(k, str(reps[k]))
	# {dir:lugar}, {actor:x}, {var:x} das missões ativas
	if quests and text.find("{") >= 0:
		for qid in quests.active_ids():
			text = quests.fill(str(qid), text)
	return text

# ─── Memória do mundo (a "matriz", WorldMemory) ──────────────────────────────
# Tudo que o jogador faz vai para um registro único; cada NPC só "sabe" o que a
# matriz entrega a ele (viu, a vila comentou, é vidente...). As falas usam:
#   condições: player_name_known, heard_player_name, remembers ["kill", ...],
#              mem_kills_min, seer, saw ["kill", ...]
#   textos:    {mem_enemy} {mem_place} {mem_when} (último feito que ele sabe)

const MEMORY_DAYS := 7
# quem já sabe quem é o jogador não desconfia "quem é você?" de volta
const NAME_ASK_INTENTS := ["first_meet", "who_suspicious"]
static var _name_re: RegEx

# a fala pede o nome / pergunta quem é o jogador?
static func asks_name(text: String) -> bool:
	if _name_re == null:
		_name_re = RegEx.create_from_string("(?i)(n(ã|a)o te conhe(ç|c)o|seu nome|teu nome|como (se|te) chama|como te chamam|quem (é|e) voc|quem (é|e) tu|e voc(ê|e), quem|nome\\?|nome, por favor|me di(z|ga) quem|primeiro,? seu nome|me diz seu nome)")
	return _name_re.search(text) != null

var _last_place := ""

# Registra um evento na matriz; testemunhas = NPCs ativos perto da posição.
func record_event(type: String, data: Dictionary, pos: Vector2, spread := "", extra_witness: Array = []) -> Dictionary:
	if not WorldMemory.is_significant(type, data):
		return {}
	if type == "introduced" and not is_key_person(str(data.get("npc", ""))):
		return {}
	var w: Array = extra_witness.duplicate()
	for id in npcs:
		var n: VillagerNpc = npcs[id]
		if is_instance_valid(n) and n.visible and not n.inside and not id in w \
				and sees(n, pos, WorldMemory.WITNESS_RANGE):
			w.append(id)
	if type in ["kill", "boss_kill"] and str(data.get("by", "")) == "":
		_praise(w, pos)
	return WorldMemory.record(type, data, pos, day_number(), hour(), w, spread)

func is_key_person(id: String) -> bool:
	var d := def_of(id)
	if d == null:
		return false
	if d.role == "leader":
		return true
	for q in QuestDB.all().values():
		for spec in q.get("actors", {}).values():
			if spec is Dictionary and str(spec.get("npc", "")) == id:
				return true
	return false

# Feito bom visto por alguém: a vila de quem viu fica sabendo (+rep uma vez
# por vila) e quem viu às vezes comenta na hora. Sem testemunha, não conta.
func _praise(witness_ids: Array, pos: Vector2) -> void:
	var vids := {}
	var speaker: VillagerNpc = null
	for id in witness_ids:
		var n = npcs.get(id)
		if n and is_instance_valid(n):
			vids[n.def.village] = true
			if speaker == null or n.global_position.distance_to(pos) < speaker.global_position.distance_to(pos):
				speaker = n
	for vid in vids:
		add_rep(str(vid), "kill_monster")
	if speaker and randf() < 0.5 and not speaker.bubble.showing():
		speaker.say(_line_or(speaker, "witness_praise", ["Que golpe!", "Viu só? Derrubou o bicho!", "Obrigado por isso."]), 2.5)

# jogador entrou numa vila/cidade: uma visita por lugar por dia
func _track_place(p: Vector2) -> void:
	var pl := WorldMemory.place_at(p)
	var id := str(pl.id) if pl.kind != "region" else ""
	if id == _last_place:
		return
	_last_place = id
	if id == "":
		return

func _memory_ctx(npc: VillagerNpc, ctx: Dictionary) -> void:
	var d := npc.def
	var today := int(ctx.get("today", day_number()))
	var evs := WorldMemory.known(d, today, "", MEMORY_DAYS)
	var types: Array = []
	var saw: Array = []
	var kills := 0
	var heard_name := false
	for ev in evs:
		var t := str(ev.type)
		if not t in types:
			types.append(t)
		if d.id in ev.get("w", []) and not t in saw:
			saw.append(t)
		if t in ["kill", "boss_kill"]:
			kills += 1
		if t == "introduced" and str(ev.data.get("npc", "")) != d.id:
			heard_name = true
	ctx["remembers"] = types
	ctx["saw"] = saw
	ctx["mem_kills"] = kills
	ctx["seer"] = WorldMemory.is_seer(d)
	ctx["knows_player_name"] = bool(npc.state.flags.get("knows_player_name", false))
	ctx["heard_player_name"] = heard_name and not ctx.knows_player_name
	# para não perguntar o nome: já sabe, ouviu falar, ou é vidente
	ctx["player_name_known"] = ctx.knows_player_name or heard_name or ctx.seer

# o feito mais recente que o NPC sabe (exceto falar o nome / passar na vila dele)
func _latest_deed(npc: VillagerNpc, skip_remarked := false) -> Dictionary:
	var today := day_number()
	var said: Array = npc.state.flags.get("remarked", [])
	for ev in WorldMemory.known(npc.def, today, "", MEMORY_DAYS):
		var t := str(ev.type)
		if t == "introduced" or t == "helped" and str(ev.data.get("npc", "")) == npc.def.id:
			continue
		if str(ev.data.get("by", "")) != "":   # feito de outro (guarda), não do jogador
			continue
		if skip_remarked and int(ev.n) in said:
			continue
		return ev
	return {}

func _mem_reps(npc: VillagerNpc) -> Dictionary:
	var ev := _latest_deed(npc)
	if ev.is_empty():
		return {"{mem_enemy}": "", "{mem_place}": "", "{mem_when}": ""}
	return {
		"{mem_enemy}": EnemyConfig.display_name(str(ev.data.get("enemy", ""))) if ev.data.has("enemy") else "",
		"{mem_place}": WorldMemory.place_name(str(ev.place)),
		"{mem_when}": WorldMemory.when_text(int(ev.day), day_number()),
	}

# Ao abrir a conversa: o NPC comenta algo que ficou sabendo (uma vez por fato).
# Usa o banco (intent "deed_remark", tags remembers/saw) se a IA de falas tiver
# escrito; senão, uma frase simples montada aqui.
func memory_remark(npc: VillagerNpc) -> String:
	var ctx := context(npc)
	if str(ctx.get("relation", "")) == "rival":
		return ""
	var ev := _latest_deed(npc, true)
	var text := ""
	if not ev.is_empty():
		var t := str(ev.type)
		var saw: bool = npc.def.id in ev.get("w", [])
		ctx["deed"] = t
		ctx["deed_seen"] = saw
		var e := _bank().pick_fresh("deed_remark", ctx, _avoid(npc), func(x): return _fits(x, ctx))
		if e.is_empty():
			# viu a luta / soube que anda explorando: bancos de reação
			var react := {"kill": "react_player_combat", "boss_kill": "react_player_combat"}
			if react.has(t) and saw and not bool(ctx.seer):
				e = pick_line(str(react[t]), ctx, [], npc)
		text = str(e.get("text", "")) if not e.is_empty() else _deed_fallback(t, saw, bool(ctx.seer))
		if text != "":
			var said: Array = npc.state.flags.get("remarked", [])
			said.append(int(ev.n))
			npc.state.flags["remarked"] = said.slice(maxi(0, said.size() - 30))
	elif bool(ctx.heard_player_name) and not bool(npc.state.flags.get("heard_name_said", false)):
		npc.state.flags["heard_name_said"] = true
		var e2 := _bank().pick_fresh("heard_of_player", ctx, _avoid(npc), func(x): return _fits(x, ctx))
		text = str(e2.get("text", "")) if not e2.is_empty() else "Você é {player}, não é? Já falaram de você por aqui."
	return fill(npc, text)

static func _deed_fallback(t: String, saw: bool, seer: bool) -> String:
	if seer and not saw:
		match t:
			"kill", "boss_kill": return "Eu vi, mesmo de longe: um {mem_enemy} caiu pela sua mão em {mem_place}, {mem_when}."
			"player_down": return "Você caiu em {mem_place} {mem_when}. Eu senti."
		return ""
	match t:
		"kill", "boss_kill":
			return "Vi você derrubar aquele {mem_enemy}. Belo golpe." if saw \
				else "Soube que você derrubou um {mem_enemy} em {mem_place}, {mem_when}."
		"player_down":
			return "Você caiu feio {mem_when}. Tá inteiro?" if saw \
				else "Ouvi que você caiu em {mem_place} {mem_when}. Tá inteiro?"
	return ""

# ─── Necessidades ────────────────────────────────────────────────────────────
# O que este NPC precisa agora: "quest:<tópico>" (missão secundária que ele pode
# dar), "item" (pedido simples) ou "" (nada; insistir não muda). Fixo por semana
# de jogo, para a resposta não mudar a cada pergunta.
const NEED_ITEM_PCT := 30
const NEED_WEEK := 7

func npc_need(npc: VillagerNpc, ctx: Dictionary = {}) -> String:
	if ctx.is_empty():
		ctx = context(npc)
	# missão: a conversa que COMEÇA uma missão (requires quest: none) que este
	# NPC pode abrir agora
	for id in topics()._order:
		var t: Dictionary = topics().topics[id]
		var rq = t.get("requires", {})
		if t.has("quest_id") and not bool(t.get("follow_only", false)) and rq is Dictionary \
				and str(rq.get("quest", {}).get(str(t.quest_id), "")).contains("none") \
				and DialogueRules.check(rq, ctx):
			return "quest:" + str(id)
	var week := day_number() / NEED_WEEK
	if int(npc.state.flags.get("request_done_day", -999)) / NEED_WEEK == week:
		return ""      # já ajudou esta semana
	if absi(hash(npc.def.id + ":need:" + str(week))) % 100 < NEED_ITEM_PCT:
		return "item"
	return ""

# ─── Falas de situação (bancos ligados pelo código) ──────────────────────────
# combat_bark/boss_line: monstros; panic_flee, suspicious_sound, confront,
# world_reaction, species_flavor: falas soltas na vila; player_low_health,
# react_player_combat/explore, ask_for_help: abertura da conversa;
# task_complete: missão concluída; merchant_buy/sell: troca com mercador.

# Fala do banco cujas tags em `strict` batem com o contexto (sem isso uma fala
# de "Tomas morreu" sairia num ataque de monstro). "!chave" = tag obrigatória.
func pick_line(intent: String, ctx: Dictionary, strict: Array = [], npc: VillagerNpc = null, extra: Callable = Callable()) -> Dictionary:
	var accept := func(e: Dictionary) -> bool:
		var tags: Dictionary = e.get("tags", {})
		for k0 in strict:
			# "!chave": a fala TEM que ter a tag (sem ela não vale)
			var k := str(k0).trim_prefix("!")
			if not tags.has(k):
				if str(k0).begins_with("!"):
					return false
				continue
			var want = tags[k]
			var got = ctx.get(k)
			var ok: bool = (got in want) if want is Array else (str(got) == str(want))
			if got == null or not ok:
				return false
		if extra.is_valid() and not extra.call(e):
			return false
		return _fits(e, ctx)
	var e := _bank().pick_fresh(intent, ctx, _avoid(npc), accept)
	if not e.is_empty() and npc:
		_said(npc, str(e.get("id", "")))
	return e

const ENEMY_BARK_GAP := 3500     # ms entre falas do mesmo monstro

func enemy_bark(enemy: Node2D, kind: String) -> void:
	if not is_instance_valid(enemy):
		return
	var now := Time.get_ticks_msec()
	if kind != "die" and now - int(enemy.get_meta("bark_t", -99999)) < ENEMY_BARK_GAP:
		return
	var cfg: Dictionary = enemy.get("cfg") if enemy.get("cfg") is Dictionary else {}
	var hp := float(enemy.get("health")) / maxf(float(cfg.get("max_health", 1.0)), 1.0)
	var ctx := {
		"speaker": str(enemy.get("enemy_type")),
		"bark": kind,
		"hp_state": "low" if hp < 0.3 else ("mid" if hp < 0.7 else "high"),
		"phase": phase_tag(hour()),
		"biome": str(world.biome_at(enemy.global_position)) if world.has_method("biome_at") else "",
	}
	var e: Dictionary
	if bool(cfg.get("boss", false)):
		var pk := str({"spot": "intro", "die": "defeat"}.get(kind, kind))
		e = pick_line("boss_line", {"speaker": "boss_generic", "phase_kind": pk}, ["phase_kind"])
	else:
		e = pick_line("combat_bark", ctx, ["speaker", "bark"])
	var text := str(e.get("text", ""))
	if text == "":
		return
	enemy.set_meta("bark_t", now)
	var b: SpeechBubble = enemy.get_meta("bubble") if enemy.has_meta("bubble") else null
	if b == null or not is_instance_valid(b):
		b = SpeechBubble.new()
		b.bg = Color(0.18, 0.05, 0.04, 0.86)
		b.border = Color(0.9, 0.4, 0.3, 0.6)
		enemy.add_child(b)
		enemy.set_meta("bubble", b)
	b.say(text, SpeechBubble.read_time(text))

# Fala solta conforme a situação (vazio = segue a fala comum)
func situation_line(npc: VillagerNpc) -> String:
	var ctx := context(npc)
	var p := npc.global_position
	var near_player := player.global_position.distance_to(p) < 90.0
	var e := {}
	if _threat_within(p, 110.0) and npc.def.role != "guard":
		e = pick_line("panic_flee", ctx, [], npc)
	elif near_player and (str(ctx.relation) == "rival" or (npc.def.role == "guard" and ctx.phase == "night" and randf() < 0.4)):
		e = pick_line("confront", ctx, [], npc)
	elif ctx.phase == "night" and randf() < 0.15:
		e = pick_line("suspicious_sound", ctx, [], npc)
	elif near_player and randf() < 0.5 and int(npc.state.flags.get("deed_day", -1)) != day_number() \
			and _deed_known(ctx) != "":
		return deed_line(npc, ctx)
	else:
		var ev := _village_event(npc)
		var rb := {} if ctx.rep == "neutral" or randf() > 0.25 else pick_line("rep_bark", ctx, ["!rep"], npc)
		if not rb.is_empty():
			e = rb
		elif ev != "" and randf() < 0.35:
			ctx["event"] = ev
			ctx["event_recent"] = ev
			# só fala de acontecimento que houve de verdade
			# e sem citar gente inventada ("feriu o Darian"): só fala com {placeholder}
			e = pick_line("world_reaction", ctx, ["!event"], npc, func(x): return not _names_someone(str(x.get("text", ""))))
		elif ctx.village_food != "normal" and randf() < 0.2:
			# fome/fartura: fala dos dados (intent food_mood, tag village_food) ou do código
			e = pick_line("food_mood", ctx, ["!village_food"], npc)
			if e.is_empty():
				var opts: Array = FOOD_PT[ctx.village_food]
				e = {"text": opts[randi() % opts.size()]}
		elif randf() < 0.2:
			e = pick_line("species_flavor", ctx, [], npc)
	return fill(npc, str(e.get("text", "")))

const FOOD_PT := {
	"hunger": ["Tá faltando comida na vila...", "Pão está pela hora da morte.", "Se tiver trigo, o mercador paga bem."],
	"plenty": ["Celeiro cheio este ano!", "Comida não falta, graças aos deuses.", "Trigo sobrando: ninguém paga caro."],
}

# ─── O NPC comenta o que sabe do jogador (pela matriz: known_counts) ─────────
# Uma vez por dia por NPC, ao passar perto. Dados: intent "player_deed" com
# ctx "deed" (tipo) e "deed_far" (soube de outra vila); senão a fala do código.
const DEED_ORDER := ["npc_dead", "boss_kill", "saved_npc", "fed_village", "theft", "crime_reported",
	"escort_fled", "judged", "quest_done", "helped", "kill"]
const DEED_MIN := {"kill": 3, "helped": 2}
const DEED_PT := {
	"npc_dead": ["Sei o que você fez. Todo mundo sabe.", "Fique longe de mim. Dizem que você matou gente."],
	"boss_kill": ["É você que derrubou aquela fera? Obrigado.", "Contam por aí da fera que você abateu."],
	"saved_npc": ["Você salvou um dos nossos. Não esqueço.", "Foi você que salvou aquela gente, não foi?"],
	"fed_village": ["Você trouxe comida quando faltou. Obrigado.", "Na fome, foi você que encheu a despensa."],
	"theft": ["Ouvi falar de você... vou cuidar do meu bolso.", "Dizem que você tem a mão leve."],
	"crime_reported": ["Os guardas falam de você. Cuidado.", "Seu nome anda na boca dos guardas."],
	"escort_fled": ["Você fugiu dos guardas, não foi?", "Fugitivo, hein? Não quero confusão."],
	"judged": ["Já esteve diante do líder, hein.", "Soube do seu julgamento."],
	"quest_done": ["Dizem que você resolve problemas.", "Ouvi que você cumpre o que promete."],
	"helped": ["Soube que você ajuda o povo.", "Falam bem de você por aqui."],
	"kill": ["Dizem que você caça monstros por aí.", "Você limpa a estrada dos monstros, né?"],
}

func _deed_known(ctx: Dictionary) -> String:
	var kc: Dictionary = ctx.get("known_counts", {})
	for t in DEED_ORDER:
		if int(kc.get(t, 0)) >= int(DEED_MIN.get(t, 1)):
			return t
	return ""

func deed_line(npc: VillagerNpc, ctx: Dictionary) -> String:
	var t := _deed_known(ctx)
	if t == "":
		return ""
	var kc: Dictionary = ctx.known_counts
	var far := int(kc.get("far:" + t, 0)) >= int(kc.get(t, 0))
	ctx["deed"] = t
	ctx["deed_far"] = far
	npc.state.flags["deed_day"] = day_number()
	commit(npc.state)
	var e := pick_line("player_deed", ctx, ["!deed"], npc)
	var text := str(e.get("text", ""))
	if text == "":
		var opts: Array = DEED_PT[t]
		text = str(opts[absi(hash(npc.def.id)) % opts.size()])
		if far:
			text = "Até aqui chegou a notícia. " + text
	return fill(npc, text)

func _threat_within(p: Vector2, r: float) -> bool:
	for en in get_tree().get_nodes_in_group("enemies"):
		if is_instance_valid(en) and not bool(en.get("is_dead")) and en.global_position.distance_to(p) < r:
			return true
	return false

# Acontecimento recente na vila deste NPC, pela matriz
func _village_event(npc: VillagerNpc) -> String:
	var today := day_number()
	var v := _village(npc.def.village)
	var center: Vector2 = v.get("center", npc.global_position)
	for ev in WorldMemory.known(npc.def, today, "", 3):
		var t := str(ev.type)
		var at := Vector2(float(ev.pos[0]), float(ev.pos[1]))
		if t == "world_event" and str(ev.place) == npc.def.village:
			return str(ev.data.get("tag", ev.data.get("event", "")))
		if t == "kill" and at.distance_to(center) < 1600.0:
			return "monster_attack"
		if t in ["crime_unseen", "crime_reported", "saved_npc"] and at.distance_to(center) < 1600.0:
			return t
	return ""

# Abertura da conversa: o que o NPC tem a dizer além do cumprimento.
# {text, next} — next não vazio substitui as opções (pedido de ajuda).
func opening_remark(npc: VillagerNpc) -> Dictionary:
	var out := {"text": "", "next": []}
	var ctx := context(npc)
	var s := npc.state
	var today := day_number()
	# o NPC puxa o assunto (tópico "opens"): uma vez por NPC, vem antes de tudo
	var asked := {}
	for id in s.asked:
		asked[str(id)] = true
	var op: Array = topics().openers(ctx, asked)
	if not op.is_empty():
		var t: Dictionary = op[0]
		s.mark_asked(str(t.id), today)
		commit(s)
		out.text = fill(npc, str(t.get("say", "")))
		out.next = t.get("next", []).duplicate()
		return out
	if str(ctx.relation) == "rival":
		return out
	# jogador ferido
	if ctx.player_hp == "low" and int(s.flags.get("hurt_said_day", -1)) != today:
		s.flags["hurt_said_day"] = today
		var e := pick_line("player_low_health", ctx, [], npc)
		if not e.is_empty():
			var fx = e.get("effects", {})
			var extra := apply_effects(npc, fx) if fx is Dictionary and not fx.is_empty() else ""
			out.text = (fill(npc, str(e.text)) + " " + extra).strip_edges()
			return out
	# reputação na vila (uma vez por dia, se não for neutra)
	if ctx.rep != "neutral" and int(s.flags.get("rep_said_day", -1)) != today:
		var er := pick_line("rep_remark", ctx, ["!rep"], npc)
		if not er.is_empty():
			s.flags["rep_said_day"] = today
			out.text = fill(npc, str(er.text))
			return out
	# o que soube pela matriz
	var m := memory_remark(npc)
	if m != "":
		out.text = m
		return out
	# pede ajuda por conta própria (só quem precisa de verdade)
	if not s.flags.get("request") is Dictionary and int(s.flags.get("asked_help_day", -1)) != today \
			and s.trust >= 10 and npc_need(npc, ctx) == "item":
		s.flags["asked_help_day"] = today
		var e2 := pick_line("ask_for_help", ctx, ["role"], npc)
		if not e2.is_empty() and not e2.get("effects", {}).has("offer_quest"):
			var fx2: Dictionary = (e2.get("effects", {}) as Dictionary).duplicate()
			fx2["start_request"] = true
			apply_effects(npc, fx2, e2)
			if s.flags.get("request") is Dictionary:
				out.text = fill(npc, str(e2.text))
				out.next = ["accept_request", "drop_request"]
	return out

# Missão concluída: o NPC da missão agradece; vira notícia que corre o mundo
func on_task_complete(npc: VillagerNpc, qid: String) -> void:
	record_event("quest_done", {"quest": qid, "npc": npc.def.id if npc else ""}, player.global_position, "world")
	if npc:
		add_rep(npc.def.village, "quest_done")
	if npc == null or not is_instance_valid(npc):
		return
	var e := pick_line("task_complete", context(npc), [], npc)
	if e.is_empty():
		return
	if int(e.get("effects", {}).get("relation_delta", 0)) != 0:
		npc.state.relation_to_player += int(e.effects.relation_delta)
		commit(npc.state)
	npc.say(fill(npc, str(e.text)), SpeechBubble.read_time(str(e.text)))

# ─── Comércio (mercador) ─────────────────────────────────────────────────────
const TRADE_BUY_ITEM := ItemConfig.ID.HEALTH_POTION
const TRADE_BUY_PRICE := 12
const TRADE_SELL := {ItemConfig.ID.WOOD: 2, ItemConfig.ID.LEATHER: 4, ItemConfig.ID.WHEAT: 2, ItemConfig.ID.NABO: 2}
const TRADE_FOOD := [ItemConfig.ID.WHEAT, ItemConfig.ID.NABO]
var _trade_village := ""   # vila do mercador da conversa atual (preço da comida)

# Comida vale o dobro na fome e metade na fartura (WorldDirector.food_state)
static func sell_price(item: int, vid: String) -> int:
	var p := int(TRADE_SELL.get(item, 0))
	if item in TRADE_FOOD:
		match WorldDirector.food_state(vid):
			"hunger": p *= 2
			"plenty": p = maxi(1, p / 2)
	return p

func _add_code_topics(t: DialogueTopics) -> void:
	var defs := [
		{"id": "trade_buy", "label": "Quero comprar.", "say": "Quero comprar.", "priority": 88, "repeatable": true,
			"requires": {"role": ["merchant"]},
			"replies": [
				{"when": {"no_stock": true}, "text": ["Me roubaram o estoque. Volta daqui a uns dias.", "Não tenho nada: levaram tudo da banca."]},
				{"when": {"can_buy": true}, "intent": "merchant_buy", "text": "Boa escolha.", "effects": {"trade": "buy"}},
				{"text": ["Poção é %d moedas. Volta quando tiver." % TRADE_BUY_PRICE]}]},
		{"id": "trade_sell", "label": "Quero vender.", "say": "Quero vender.", "priority": 87, "repeatable": true,
			"requires": {"role": ["merchant"]},
			"replies": [
				{"when": {"can_sell": true}, "intent": "merchant_sell", "text": "Compro.", "effects": {"trade": "sell"}},
				{"text": ["Você não tem nada que eu compre. Madeira, couro, trigo."]}]},
	]
	for d in defs:
		if not t.topics.has(d.id):
			t.topics[d.id] = d
			t._order.append(d.id)

func _sellable() -> Dictionary:
	var out := {}
	for id in TRADE_SELL:
		var n := int(player.call("item_count", id))
		if n > 0:
			out[id] = n
	return out

func _trade(kind: String) -> String:
	if kind == "buy":
		if player.money < TRADE_BUY_PRICE:
			return ""
		player.money -= TRADE_BUY_PRICE
		player.call("collect_item", TRADE_BUY_ITEM, 1)
		return "(-%d moedas, +1 %s)" % [TRADE_BUY_PRICE, ItemConfig.item_name(TRADE_BUY_ITEM)]
	var coins := 0
	var food := 0
	var vid := _trade_village
	var hungry := WorldDirector.food_state(vid) == "hunger"
	for id in _sellable():
		var n := int(player.call("item_count", id))
		if player.remove_item(id, n):
			coins += n * sell_price(id, vid)
			if id in TRADE_FOOD:
				food += n
	player.money += coins
	# comida vendida enche a despensa da vila (3 = +1); na fome conta como ajuda
	if food > 0 and vid != "" and GameData.village_sim.has(vid):
		var vs: Dictionary = GameData.village_sim[vid]
		vs.food = clampi(int(vs.get("food", 0)) + food / 3, -WorldDirector.FOOD_MAX, WorldDirector.FOOD_MAX)
		if hungry:
			PlayerLog.add("fed_village", {"village": vid}, food)
			record_event("fed_village", {"village": vid, "qty": food}, player.global_position)
	return "(+%d moedas)" % coins if coins > 0 else ""

static var _who_re: RegEx

# a fala cita uma pessoa pelo nome (Nome próprio fora do início da frase)?
static func _names_someone(text: String) -> bool:
	if _who_re == null:
		_who_re = RegEx.create_from_string("(?<![.!?]\\s)(?<!^)\\b(o|a|do|da|ao|à|de|com|pro|pra|e)\\s+[A-ZÁÉÍÓÚÂÊÔÃÕ][a-záéíóúâêôãõç]+")
	return _who_re.search(text) != null
