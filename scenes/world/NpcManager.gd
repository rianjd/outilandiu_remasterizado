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
#   - caminhos: a grade global do mundo (NavService), a mesma dos inimigos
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
var _job := {}                   # lista de candidatos em andamento (_gather_begin)
const GATHER_BUDGET_MS := 1.5     # por quadro
var _skip_until := {}            # id -> msec: candidato que não coube, tenta depois
const ANCHOR_RANGE := 380.0       # quem a rotina põe a esta distância sempre aparece
const ROLE_CAP := 4               # máximo de cada profissão ativa ao mesmo tempo
const TICK := 0.25
const SPATIAL_CELL := 256.0       # índice de NPCs por região do mapa
const ESSENTIAL_HP := 9999999.0

var player: Node2D
var world: Node2D
var _npc_root: Node2D
var villages := {}                # id -> {id, center, bbox: Rect2, npcs: Array[NpcDef], element}
var states := {}                  # id -> NpcState
var npcs := {}                    # id -> VillagerNpc (nós ativos)
var bank: DialogueBank
var dialogue: DialogueBox
var marcas: Marcas
var quests: QuestSystem            # posto pelo World depois do setup
var batida := Batida.new()         # o ritmo no metal
var carga := Carga.new()           # carregar junto
var estrada := Estrada.new(self)    # o viajante com sede entre duas vilas
var carroca := Carroca.new()         # a das 18h (data/world/carroca.json)
var favores := Favores.new(self)    # quem vem pedir um favor
var rua := Forasteiros.new(self)   # guarda e forasteiro, o que se vê na rua, encontros
var paradeiro := Paradeiro.new(self)  # onde está quem não tem nó
var _pos_ant := Vector2.INF          # posição do jogador no quadro anterior (teleporte = tela nova)
var _visto_em := 0.0                 # última hora de jogo simulada lá fora
var total_defs := 0
var loaded := false               # identidades já lidas (a leitura roda numa thread)
var ready_for_game := false       # recursos visuais e caminhos iniciais preparados
var _load_task := -1
var _check_left := 0.0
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
		player.died.connect(func(): record_event("player_down", {"nivel": player.level}.merged(player.algoz), player.global_position))
	_npc_root = Node2D.new()
	_npc_root.name = "Npcs"
	_npc_root.y_sort_enabled = true
	world.add_child(_npc_root)
	p.action_used.connect(func(a: String):
		if a in Tumulo.dados().respeito.acoes:
			Tumulo.barulho(self))
	var agua := WaterSpot.new()
	agua.mgr = self
	world.add_child.call_deferred(agua)
	world.add_child.call_deferred(FireSpot.new())
	batida.mgr = self
	world.add_child.call_deferred(batida)
	marcas = Marcas.new(self)
	world.add_child.call_deferred(marcas)
	carga.mgr = self
	world.add_child.call_deferred(carga)
	carroca.mgr = self
	world.add_child.call_deferred(carroca)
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
	var placed: Dictionary = GameData.world_manifest().get("villages", {})
	for fn in docs:
		var d: Dictionary = docs[fn]
		for n in d.npcs:
			var def := NpcDef.from_dict(n)
			if def.id == "" or not placed.has(def.village):
				push_warning("%s: morador sem id ou de cidade que não existe: %s" % [fn, def.id])
				continue
			_village(def.village).npcs.append(def)
			total_defs += 1
		if d.has("element"):
			_village(str(d.village_id)).element = str(d.element)
	_ensure_leaders()
	var todos := {}
	for vid in villages:
		for d in villages[vid].npcs:
			todos[d.id] = d
	NpcBonds.aplica(todos)
	_assign_homes()
	_assign_places(todos)
	for id in GameData.world_actors:
		add_world_actor(str(id), GameData.world_actors[id])
	_bank()      # os bancos de fala são lidos aqui, na thread: a primeira fala do jogo não o para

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
		if d.role == "leader" and is_alive(d.id):
			return d
	return null

# O líder morreu: assume o morador mais velho que não faz falta no ofício (loja,
# forja, cura) nem na guarda. Quem assumiu fica em world_flags["leader_<vila>"].
const HEIR_KEEP := ["merchant", "healer", "blacksmith", "innkeeper", "guard", "leader"]
func crown(vid: String) -> NpcDef:
	var c := living(vid).filter(func(d): return d.age >= 25 and not GameData.world_actors.has(d.id))
	if c.is_empty():
		return null
	c.sort_custom(func(a, b):
		var ka: bool = a.role in HEIR_KEEP
		var kb: bool = b.role in HEIR_KEEP
		return a.age > b.age if ka == kb else kb)
	GameData.world_flags["leader_" + vid] = c[0].id
	_enthrone(vid, c[0])
	return c[0]

func _enthrone(vid: String, d: NpcDef) -> void:
	for old in villages[vid].npcs:
		if old != d and old.role == "leader":
			for loc in ["hall", "village"]:
				if old.places.has(loc):
					d.places[loc] = old.places[loc]
			old.role = "villager"      # só o cargo passa; quem morreu continua morto
	d.role = "leader"
	d.role_label = leader_title(vid, d.sex)

func _ensure_leaders() -> void:
	for vid in villages:
		var v: Dictionary = villages[vid]
		var heir := def_of(str(GameData.world_flags.get("leader_" + vid, "")))
		if heir:
			_enthrone(vid, heir)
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
		var def := NpcDef.from_dict({
			"id": vid + "_lider", "display_name": names[h % names.size()], "species": sp, "sex": sex,
			"age": 50 + h % 20, "role": "leader", "role_label": leader_title(vid, sex), "village": vid,
			"personality": {"honesty": 0.6, "patience": 0.6, "courage": 0.6},
			"values": ["ordem", "a vila"], "knowledge": ["village_affairs"],
		})
		v.npcs.append(def)
		total_defs += 1

# ─── Construções (casas) ─────────────────────────────────────────────────────
# Cidades com construções (gen_continent.py, "build") listam as casas no
# world.json: {id, v, kind, cap, base, door}. Cada família (NpcBonds) mora na casa
# que os dados dizem ("casa"); sem dizer, ou se no mapa de agora ela não serve,
# na vazia mais perto do trabalho, ou na que tiver vaga para todos. O "home"
# dele é a PORTA: a rotina leva até ela e ele entra (some); sai por ela.
# Interiores (cena própria) virão depois e lerão building_residents/inside.
var buildings := {}        # id -> {id, village, kind, cap, base, door, residents: [def ids]}

func _assign_homes() -> void:
	buildings.clear()
	_fica.clear()
	var placed: Dictionary = GameData.world_manifest().get("villages", {})
	for vid in placed:
		var bs: Array = placed[vid].get("buildings", [])
		if bs.is_empty():
			continue
		var list: Array = []
		for b in bs:
			var e := {"id": str(b.id), "village": vid, "kind": str(b.get("kind", "cottage")), "cap": int(b.get("cap", 4)),
				"base": Vector2(float(b.base[0]), float(b.base[1])), "door": Vector2(float(b.door[0]), float(b.door[1])),
				"use": str(b.get("use", "house")), "shop": str(b.get("shop", "")), "residents": [], "workers": []}
			buildings[e.id] = e
			if e.use in HOME_USES:
				list.append(e)
		if not villages.has(vid):      # cidade que ainda não tem moradores escritos: só as casas
			continue
		if list.is_empty():
			for e in buildings.values():
				if e.village == vid:
					list.append(e)
		var defs: Array = villages[vid].npcs.duplicate()
		defs.sort_custom(func(a, b): return a.id < b.id)
		var familias := NpcBonds.casas(defs)
		var marcadas := familias.filter(func(f): return f.any(func(d): return buildings.has(d.casa)))
		for familia in marcadas + familias.filter(func(f): return not f in marcadas):
			var casa := _casa_para(vid, familia, list)
			for d in familia:
				casa.residents.append(d.id)
				d.building = casa.id
				d.places["home"] = [casa.door]
		_assign_work(vid, defs)

# A casa de uma família: a escrita nos dados; senão uma vazia, senão a que ainda couber
# todos; das que servem, a mais perto (lotou tudo: a mais perto mesmo). Lavrador mora na
# roça se houver vaga; o líder, na sede.
func _casa_para(vid: String, familia: Array, list: Array) -> Dictionary:
	var from: Vector2 = (WorldPlaces.pontos(familia[0].trabalho) + [villages[vid].center])[0]
	var marcada: Array = familia.map(func(o): return o.casa).filter(func(c): return buildings.has(c))
	var roca := familia.any(func(o): return o.role == "farmer")
	var best := {}
	var nota := []
	for e in list:
		var cabe: bool = e.residents.size() + familia.size() <= e.cap
		var n := [not cabe, not e.id in marcada, not (cabe and roca and e.use == "farmhouse"), not e.residents.is_empty(), from.distance_squared_to(e.door)]
		if best.is_empty() or n < nota:
			best = e
			nota = n
	for o in familia:
		if o.role != "leader":
			continue
		var sede: Dictionary = buildings.get(hq_of(vid), {})
		if sede.get("use", "") == "hall":    # sede própria (casa do rei): mora nela
			best = sede
	return best

# categorias de construção (world.json buildings[].use, gen_continent.py)
const HOME_USES := ["house", "farmhouse"]
const WORK_USE := {"merchant": "shop", "innkeeper": "inn", "healer": "clinic", "blacksmith": "forge"}
const WORK_LOC := {"merchant": "market", "innkeeper": "inn", "healer": "clinic", "blacksmith": "forge"}

# Quem trabalha em loja/serviço ganha a construção que os dados dizem ("trabalho") ou,
# sem ela, a da categoria com menos gente e mais perto de casa; o lugar da rotina vira a
# porta dela. Quem tem posto (barraca da feira, portão) fica nele.
func _assign_work(vid: String, defs: Array) -> void:
	for d in defs:
		d.work_building = ""
		d.work_loc = ""
		var posto: Dictionary = WorldPlaces.posto(d.trabalho)
		if not posto.is_empty():
			d.places[posto.loc] = posto.pts
			d.shop = posto.shop
			d.stall = posto.shop != ""
			d.work_loc = posto.loc if d.stall else ""
			continue
		var use: String = WORK_USE.get(d.role, "")
		if use == "":
			continue
		var best := {}
		var nota := []
		for e in buildings.values():
			if e.village == vid and e.use == use:
				var n := [e.id != d.trabalho, e.workers.size(), d.places.home[0].distance_squared_to(e.door)]
				if best.is_empty() or n < nota:
					best = e
					nota = n
		if best.is_empty():
			continue
		best.workers.append(d.id)
		d.work_building = best.id
		d.work_loc = WORK_LOC[d.role]
		d.shop = best.shop
		d.places[d.work_loc] = [best.door]

# O resto da rotina de cada um: os lugares da cidade pelo nome (WorldPlaces). Quem passeia
# com alguém faz a volta dele.
func _assign_places(todos: Dictionary) -> void:
	for vid in villages:
		var v: Dictionary = villages[vid]
		for d in v.npcs:
			d.places.get_or_add("home", [v.center])       # cidade ainda sem casas
			for loc in ["village"] + NpcRoutine.blocks(d.role).map(func(b): return b.location):
				if not d.places.has(loc):
					d.places[loc] = WorldPlaces.de(d, loc)
		for d in v.npcs:
			if d.anda_com != "":
				d.places["village"] = todos[d.anda_com].places.village.duplicate()
			_index_def(v, d)

# Pescador: o "river" da rotina vira a beira d'água de verdade mais perto de casa
# (chão firme com água a até FISH_SHORE px). Procura uma vez por vila, numa grade
# de um tile em volta do centro; sem água por perto, fica o lugar do arquivo.
const FISH_SCAN := 56            # tiles de raio em volta do centro da vila
const FISH_SHORE := 20.0
const FISH_SPOTS := 3            # pontos por pescador
const FISH_SPACING := 40.0
const FISH_WET_MAX := 24         # amostras de água (as mais perto) onde procura a margem

func _assign_fishing_spots() -> void:
	var streamer = world.get("streamer") if world else null
	if streamer == null or streamer.data == null:
		return
	var data: WorldData = streamer.data
	var shores := {}
	for vid in villages:
		for d in villages[vid].npcs:
			if d.role != "fisher":
				continue
			if not shores.has(vid):
				shores[vid] = _shore_points(data, villages[vid].center)
			var cand: Array = shores[vid]
			if cand.is_empty():
				continue
			var home: Array = d.places.get("home", [])
			var from: Vector2 = home[0] if not home.is_empty() else villages[vid].center
			var by_dist := cand.duplicate()
			by_dist.sort_custom(func(a, b): return a.distance_squared_to(from) < b.distance_squared_to(from))
			var pick: Array = []
			for p in by_dist:
				if pick.all(func(q): return q.distance_to(p) >= FISH_SPACING):
					pick.append(p)
					if pick.size() >= FISH_SPOTS:
						break
			d.places["river"] = pick
			_index_def(villages[vid], d)

func _shore_points(data: WorldData, center: Vector2) -> Array:
	var ts := float(data.tile_size)
	var c := (center / ts).floor()
	# 1) amostra grossa (a cada 2 tiles): onde há água em volta da vila
	var wet: Array = []
	for ty in range(-FISH_SCAN, FISH_SCAN + 1, 2):
		for tx in range(-FISH_SCAN, FISH_SCAN + 1, 2):
			var p := (c + Vector2(tx, ty)) * ts + Vector2(ts, ts) * 0.5
			if data.water_depth(p) < 0.0:
				wet.append(p)
	wet.sort_custom(func(a, b): return a.distance_squared_to(center) < b.distance_squared_to(center))
	# 2) nas águas mais perto, o chão firme colado nelas
	var out: Array = []
	var seen := {}
	var nav := _nav_for("")
	for w in wet.slice(0, FISH_WET_MAX):
		for oy in range(-2, 3):
			for ox in range(-2, 3):
				var p: Vector2 = w + Vector2(ox, oy) * ts
				var key := Vector2i(p / ts)
				if seen.has(key):
					continue
				seen[key] = true
				if data.water_depth(p) < 0.5:
					continue
				for i in 8:
					if data.water_depth(p + Vector2.RIGHT.rotated(i * PI / 4.0) * FISH_SHORE) < 0.0:
						out.append(nav.nearest_free(p) if nav else p)
						break
	return out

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
var guest_spots := {}      # id -> {em: bid, spot, off}: convidado com lugar marcado (visitas)

func poe_na_sala(id: String, onde: Dictionary) -> void:
	var antes: Dictionary = guest_spots.get(id, {})
	if antes.get("em", "") != onde.get("em", ""):
		if not antes.is_empty():
			set_room_guest(str(antes.em), id, false)
		if not onde.is_empty():
			set_room_guest(str(onde.em), id, true)
	if onde.is_empty():
		guest_spots.erase(id)
	else:
		guest_spots[id] = onde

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
		recolhe(id)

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
				and not d.id in out and bool(paradeiro.onde(d).get("chegou", true)):
			out.append(d.id)
	return out

# A rede por onde as notícias andam (WorldMemory) e quem já morreu
func link_people() -> void:
	WorldMemory.clear_people()
	WorldMemory.reset()
	for vid in villages:
		for d in villages[vid].npcs:
			WorldMemory.add_person(d)
			if not is_alive(d.id):
				WorldMemory.person_died(d.id, float(state(d.id).flags.get("died_at", 0.0)))
	for ev in GameData.world_log:      # na tela de carregamento, para não pesar no jogo
		WorldMemory.heard(ev)

func _finish_load() -> void:
	if ready_for_game:
		return
	loaded = true
	if quests:
		quests._retoma()
	link_people()
	_assign_fishing_spots()
	_first = _gather(player.global_position, hour()).map(func(c): return c[1])

# A tela de carregamento sai quando quem está em volta do jogador já tem folha
func _check_ready() -> void:
	_first = _first.filter(func(d): return not _look_ready(d))
	if _first.is_empty():
		ready_for_game = true
		monta_cena()
		assets_ready.emit()

# Folhas de um NPC prontas para criar o nó sem travar? Se não, já ficam pedidas
# às threads. As folhas do mundo todo passam de 2 GB na placa: só entram as de
# quem está por perto.
var _wait_looks := false              # refresh_now: carrega na hora

func _look_ready(d: NpcDef) -> bool:
	if not _looks.has(d.id):
		var look := VillagerNpc.look_of(d, village_element(d.village))
		_looks[d.id] = [look.body_id] + look.layers
	return SpriteLibrary.request(_looks[d.id], _wait_looks)

var _looks := {}                      # id do NPC -> folhas
var _first := []                      # quem está em volta ao entrar no mundo

func _village(vid: String) -> Dictionary:
	if not villages.has(vid):
		var c: Vector2 = (WorldPlaces.pontos(vid) + [Vector2.ZERO])[0]
		villages[vid] = {"id": vid, "center": c, "bbox": Rect2(c, Vector2.ZERO), "npcs": [],
			"element": "fogo", "spatial": {}}
	return villages[vid]

# Põe a pessoa em cada pedaço do mapa por onde ela passa (e estica a área da cidade)
func _index_def(v: Dictionary, def: NpcDef) -> void:
	for loc in def.places:
		for p in def.places[loc]:
			var cell := Vector2i((p / SPATIAL_CELL).floor())
			var defs: Array = v.spatial.get_or_add(cell, [])
			if not def in defs:
				defs.append(def)
			v.bbox = (v.bbox as Rect2).expand(p)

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
	if def.species == tpl.species and not def.look.has("body"):      # outra raça fica com o corpo dela (NpcDef.from_dict)
		def.look = def.look.merged({"body": str(tpl.look.get("body", "dude"))}, true)     # cabelo e roupa vêm do "look" dele
	def.places = tpl.places.duplicate(true)
	if e.has("x"):      # veio para um lugar certo: é nele que fica, não na rotina do molde
		def.assento = Vector2(float(e.x), float(e.y))
		for loc in def.places:
			def.places[loc] = [def.assento]
	var v := _village(vid)
	v.npcs.append(def)
	_index_def(v, def)
	WorldMemory.add_person(def)
	return def

func remove_world_actor(id: String) -> void:
	poe_na_sala(id, {})
	var d := def_of(id)
	if d:
		var v := _village(d.village)
		v.npcs.erase(d)
		WorldMemory.remove_person(id)
		for cell in v.spatial:
			(v.spatial[cell] as Array).erase(d)
	recolhe(id)
	paradeiro.vistos.erase(id)      # quem foi embora e volta começa do lugar novo

# Morrer: a única marca é state.alive (com quando e de quê). Tudo o mais pergunta
# is_alive/living. Quem precisa saber fica sabendo pela matriz.
func die(id: String, cause: String) -> void:
	var s := state(id)
	s.alive = false
	s.health = 0.0
	s.flags["died_at"] = abs_hour()
	s.flags["dead_cause"] = cause
	commit(s)
	WorldMemory.person_died(id, abs_hour())
	var d := def_of(id)
	if d and d.role == "leader":
		var heir := crown(d.village)
		if heir:
			WorldMemory.record("world_event", {"event": "new_leader", "tag": "new_leader", "actor": heir.id, "actor_name": heir.display_name},
				_village(d.village).center, day_number(), hour())

# Morte fora do combate (WorldDirector): some do mundo
func kill_by_world(id: String, cause: String) -> void:
	die(id, cause)
	recolhe(id)

func is_alive(id: String) -> bool:
	return bool(state(id).alive)

# Moradores vivos da vila
func living(vid: String) -> Array:
	return _village(vid).npcs.filter(func(d): return is_alive(d.id))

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
	for qid in quests.pending_ids():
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

# Ele é ator desta missão: pelo id (do dado ou o já escolhido); ator por molde, só enquanto
# é com ele que o passo de agora manda falar
func ator_de(d: NpcDef, qid: String) -> bool:
	if d == null:
		return false
	var q: Dictionary = QuestDB.get_quest(qid)
	var st: Dictionary = GameData.quests.get(qid, {})
	var actors: Dictionary = q.get("actors", {})
	var objetivos: Array = q.get("nodes", {}).get(str(st.get("node", "")), {}).get("objectives", [])
	return actors.keys().any(func(a):
		var spec: Dictionary = actors[a]
		if str(st.get("actors", {}).get(a, "")) == d.id or str(spec.get("npc", "")) == d.id:
			return true
		return not spec.has("npc") and _actor_matches_def(spec, d) \
			and objetivos.any(func(o): return str(o.get("type", "")) == "talk" and str(o.get("actor", "")) == str(a)))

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

# Onde está agora o NPC essencial; INF = não é essencial, morreu, não está no mundo ou está recolhido
func onde_essencial(id: String) -> Vector2:
	var d := def_of(id)
	if d == null or not is_alive(id) or not is_quest_essential(id):
		return Vector2.INF
	var n: VillagerNpc = npcs.get(id)
	if is_instance_valid(n):
		return Vector2.INF if n.inside else n.global_position
	return Vector2.INF if NpcRoutine.inside_for(d, block_for(d, hour())) else spawn_target(d, hour())

func ensure_essential_state(id: String) -> void:
	var s := state(id)
	var essential := s.alive and is_quest_essential(id)      # morto não volta
	var changed := false
	if essential:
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

# Hora de jogo desde o começo (dia * 24 + hora)
func abs_hour() -> float:
	return day_number() * 24.0 + hour()

func day_number() -> int:
	var dn = world.get("day_night")
	return dn.day_number() if dn else 0

# Onde o NPC estaria agora pela rotina; null = em casa (dormindo)
func virtual_pos(d: NpcDef, h: float, blocks := {}):
	var b := block_for(d, h, blocks)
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
	return pts[d.ponto(pts.size())]

# Bloco da hora: agenda de missão (QuestSystem "schedules") vence a rotina, e a viagem (Estrada) também.
# Saída a tempo (regra de toda a agenda): o próximo bloco já vale quando a
# caminhada de onde ele está até o lugar dele leva mais do que falta para o
# bloco começar; o bloco devolvido tem "from" = hora da saída.
const TRAVEL_MARGIN := 1.3      # desvios do caminho e paradas
const LEAD_STEP := 0.25         # horas de jogo
const LEAD_MAX := 12.0

func block_for(d: NpcDef, h: float, blocks := {}) -> Dictionary:
	var cur := _block_now(d, h, blocks)
	if cur.get("posto", false):      # de serviço não larga o posto antes da hora
		return cur
	var k := LEAD_STEP
	while k <= LEAD_MAX:
		var nb := _block_now(d, fposmod(h + k, 24.0))
		if str(nb.get("id", "")) != str(cur.get("id", "")):
			if nb.is_empty() or not nb.has("from"):
				return cur
			var t := travel_hours(_block_point(d, cur), _block_point(d, nb))
			var left := fposmod(float(nb.from) - h, 24.0)
			if t < left:
				return cur
			var early := nb.duplicate()
			early["from"] = fposmod(float(nb.from) - t, 24.0)
			return early
		k += LEAD_STEP
	return cur

func _block_now(d: NpcDef, h: float, blocks := {}) -> Dictionary:
	var qb := _quest_block(d, h)
	if not qb.is_empty():
		return qb
	var pb := Portao.bloco(self, d, h)       # guarda de portão: o turno dele (data/world/portoes.json)
	if not pb.is_empty():
		return pb
	if d.assento != Vector2.INF:
		return {"id": "assento", "from": 0.0, "location": "village", "points": [d.assento], "actions": ["sit_down"], "parado": true}
	var b: Dictionary = blocks[d.role] if blocks.has(d.role) else NpcRoutine.block_at(d.role, h)
	return _nao_compensa(d).get(str(b.get("id", "")), b)

# Ninguém atravessa a cidade para uma pausa menor que a caminhada: fica onde está.
# {id do bloco: o bloco anterior, que continua valendo}, por pessoa
var _fica := {}
func _nao_compensa(d: NpcDef) -> Dictionary:
	if _fica.has(d.id):
		return _fica[d.id]
	var out := {}
	var bs := NpcRoutine.blocks(d.role)
	for i in bs.size():
		var antes: Dictionary = bs[i - 1]
		var dura := 0.0
		for k in bs.size():       # blocos seguidos no mesmo lugar são uma estada só
			var b: Dictionary = bs[(i + k) % bs.size()]
			if str(b.location) != str(bs[i].location):
				break
			dura += fposmod(float(b.to) - float(b.from), 24.0)
		if str(antes.location) != str(bs[i].location) and travel_hours(_block_point(d, antes), _block_point(d, bs[i])) > dura:
			out[str(bs[i].id)] = antes
	_fica[d.id] = out
	return out

# Ponto do bloco no mundo: a porta da construção (dentro) ou o lugar da rotina
func _block_point(d: NpcDef, b: Dictionary) -> Vector2:
	if bool(b.get("away", false)):
		return Vector2.INF
	if NpcRoutine.inside_for(d, b):
		var bid := NpcRoutine.building_for(d, b)
		return door_of(bid) if bid != "" else Vector2.INF
	if b.has("points"):
		return b.points[0] if not b.points.is_empty() else Vector2.INF
	var pts: Array = d.places.get(str(b.get("location", "village")), [])
	if pts.is_empty():
		pts = d.places.get("village", d.places.get("home", []))
	return pts[d.ponto(pts.size())] if not pts.is_empty() else Vector2.INF

# Horas de jogo para andar de a até b (linha reta × margem, na velocidade do NPC)
func travel_hours(a: Vector2, b: Vector2) -> float:
	if a == Vector2.INF or b == Vector2.INF:
		return 0.0
	return a.distance_to(b) * TRAVEL_MARGIN / VillagerNpc.SPEED / secs_per_hour()

func secs_per_hour() -> float:
	var dn = world.get("day_night")
	return float(dn.day_length) / 24.0 if dn and "day_length" in dn else 20.0

# Caminho a pé de um lugar a outro (sem grade ali: linha reta)
func rota(d: NpcDef, de: Vector2, para: Vector2) -> PackedVector2Array:
	var nav := _nav_for(d.village)
	var out: PackedVector2Array = nav.path(de, para) if nav else PackedVector2Array()
	return out if not out.is_empty() else PackedVector2Array([para])

func _quest_block(d: NpcDef, h: float) -> Dictionary:
	if d == null:
		return {}
	var b: Dictionary = quests.schedule_block(d.id, h) if quests else {}
	if b.is_empty():
		b = estrada.bloco(d.id)
	return b if not b.is_empty() else carroca.bloco(d.id, h)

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
	if not ready_for_game:
		_check_ready()
	if Transition.escuro() and _pos_ant != Vector2.INF and player.global_position.distance_to(_pos_ant) > float(Paradeiro.dados().corte_px):
		monta_cena()
	_pos_ant = player.global_position
	_visto_em = abs_hour()
	_bark_gate -= delta
	_update_focus()
	if not _job.is_empty() and _gather_step(int(GATHER_BUDGET_MS * 1000.0)):
		_cands = _mix_roles(_job.cands)
		_job = {}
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

# Andar em grupo (passo, desvio, quem cede, desgrudar): NavAgent + NavService,
# a mesma regra para NPCs, guardas, inimigos e o jogador.

# Uma vez por dia de jogo: o que o tempo muda nas pessoas
var _day := -1
func new_day(today: int) -> void:
	heal_rep(today)
	check_promises(today)
	flow.recados.confere(today)
	Heranca.confere(self)
	forget()

# A má fama passa com o tempo; a parte que veio de assassinato, bem mais devagar
func heal_rep(today: int) -> void:
	var r: Dictionary = WorldMemory.rules().reputacao
	var from := GameData.rep_day if GameData.rep_day >= 0 else today
	GameData.rep_day = today
	for d in range(from + 1, today + 1):
		for vid in GameData.village_rep:
			var v := int(GameData.village_rep[vid])
			if v >= 0:
				GameData.village_grave.erase(vid)
				continue
			var grave := mini(int(GameData.village_grave.get(vid, 0)), -v)
			if -v > grave:
				if d % int(r.dias_por_ponto) == 0:
					v += 1
			elif d % int(r.dias_por_ponto_grave) == 0:
				v += 1
				grave -= 1
			GameData.village_rep[vid] = v
			GameData.village_grave[vid] = grave

# O que ninguém mais lembra sai da matriz, e das listas do que cada um já disse
func forget() -> void:
	WorldMemory.prune(abs_hour())
	var alive := {}
	for ev in GameData.world_log:
		alive[str(int(ev.n))] = true
	for id in GameData.npc_states:
		var said = GameData.npc_states[id].get("flags", {}).get("remarked")
		if said is Dictionary and said.keys().any(func(k): return not alive.has(k)):
			var s := state(id)
			for k in s.flags.remarked.keys():
				if not alive.has(k):
					s.flags.remarked.erase(k)
			commit(s)

func _tick() -> void:
	var p := player.global_position
	_update_crimes()
	if day_number() != _day:
		_day = day_number()
		new_day(_day)
	_update_wary()
	Calendario.tick(self)
	rua.tick(TICK)
	estrada.tick(TICK)
	favores.tick(TICK)
	if player.correndo():
		Tumulo.barulho(self)
	_update_ambient_chat()
	_track_place(p)
	# remove: longe, ou entrou em casa
	for id in npcs.keys():
		var n: VillagerNpc = npcs[id]
		if not is_instance_valid(n):
			npcs.erase(id)
		elif (n.inside or n.global_position.distance_to(p) > DESPAWN_RANGE or n.indo and fora_da_vista(n.global_position)) \
				and not n.talking and n.escort_to == Vector2.INF:     # guarda da escolta fica até o fim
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
		_gather_begin(p, h)
	var cands := _cands
	if cands.is_empty():
		return
	_cria(cands, Transition.escuro(), limited)

# Cria quem falta, onde o Paradeiro diz. Com a tela à vista (`cena` falso), um por
# vez e ninguém surge nela; com a tela escura, todos de uma vez, até nela.
func _cria(cands: Array, cena: bool, limited: bool) -> void:
	var p := player.global_position
	var now := Time.get_ticks_msec()
	var h := hour()
	var made := 0
	var tried := 0
	var na_tela := 0
	var taken: Array = [p]
	var role_count := {}
	for id in npcs:
		taken.append(npcs[id].global_position)
		var r: String = npcs[id].def.role
		role_count[r] = role_count.get(r, 0) + 1
	var vis := screen_rect()
	if cena:       # a câmera pode ainda não ter chegado: a tela é em volta do jogador
		vis = Rect2(p - vis.size / 2.0, vis.size)
	for c in cands:
		if cena:
			if Time.get_ticks_msec() - now > float(Paradeiro.dados().cena_ms):
				break
		elif made >= SPAWNS_PER_TICK or tried >= MAX_TRIES_PER_TICK:
			break
		var d: NpcDef = c[1]
		if npcs.has(d.id) or not cena and int(_skip_until.get(d.id, 0)) > now or is_room_guest(d.id):
			continue
		var anchored := float(c[0]) < ANCHOR_RANGE
		if not anchored and (limited or npcs.size() >= MAX_ACTIVE):
			continue
		if anchored and npcs.size() >= MAX_ACTIVE and (cena or not _evict_far(p)):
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
		if not _look_ready(d) or def_of(d.id) != d:      # foi embora com a lista já pronta
			continue
		tried += 1
		# confere o lugar ANTES de criar o nó (criar e descartar custa ~1 ms cada)
		var o := paradeiro.onde(d)
		if o.is_empty() or o.chegou and o.bid != "":      # fora do mapa ou já lá dentro
			_skip_until[d.id] = now + 2000
			continue
		var target: Vector2 = o.pos
		if anchored and o.chegou and not o.get("lembrado", false) and d.assento == Vector2.INF and taken.any(func(tk): return tk.distance_to(target) < MIN_SPACING):
			# posto ocupado: fica ao lado em vez de não aparecer
			for k in 8:
				var alt := target + Vector2.from_angle(k * TAU / 8.0) * MIN_SPACING
				if not taken.any(func(tk): return tk.distance_to(alt) < MIN_SPACING * 0.8):
					var nav2 := _nav_for(d.village)
					target = nav2.nearest_free(alt) if nav2 else alt
					o.dest = target
					break
		if not cena and d.assento == Vector2.INF and taken.any(func(tk): return tk.distance_to(target) < MIN_SPACING * (0.75 if anchored else 1.0)):
			_skip_until[d.id] = now + 2000
			continue
		# à vista do jogador ninguém surge: vem de fora, sai por uma porta ou espera
		var porta := ""
		if not cena and not fora_da_vista(target):
			var from := _atras(d, o)
			if from == Vector2.INF and o.porta != "":
				porta = o.porta
				from = door_of(porta)
			elif from == Vector2.INF:
				from = _approach_start(d, vis, o.dest, taken)
			if from == Vector2.INF:
				_skip_until[d.id] = now + 6000
				made += 1      # procurar de onde vir custa caminhos: um por verificação
				continue
			target = from
		elif cena and vis.has_point(target):
			if na_tela >= MAX_ON_SCREEN:
				continue
			na_tela += 1
		var n := _make_spawn(d)
		n.poe(target, o.dest, porta)
		taken.append(target)
		npcs[d.id] = n
		role_count[d.role] = role_count.get(d.role, 0) + 1
		made += 1

# O ponto do próprio caminho dele, já andado, logo antes de entrar na tela
func _atras(d: NpcDef, o: Dictionary) -> Vector2:
	var pts := PackedVector2Array([o.de])
	if o.de.distance_to(o.pos) > 1.0:
		pts.append_array(rota(d, o.de, o.pos))
	for i in range(pts.size() - 1, 0, -1):
		var passos := int(pts[i].distance_to(pts[i - 1]) / 16.0) + 1
		for k in passos + 1:
			var q := pts[i].lerp(pts[i - 1], float(k) / passos)
			if fora_da_vista(q):
				return q
	return Vector2.INF

# Tela nova (entrar no mundo, sair de construção, dormir, teleporte): cada um vai
# para onde o Paradeiro diz, inclusive na tela. Chamar antes de clarear.
func monta_cena() -> void:
	if not loaded or player == null:
		return
	_pos_ant = player.global_position
	world.streamer.update_now()      # o mapa em volta antes de pôr gente nele
	world.enemy_spawner._fazendas(true)      # e os bichos no pasto
	var presos := func(n): return n.talking or n.escort_to != Vector2.INF or is_instance_valid(n.fight_target)
	for id in npcs:
		if is_instance_valid(npcs[id]) and not presos.call(npcs[id]):
			paradeiro.anota(npcs[id], _visto_em)
	for id in npcs.keys():
		var n: VillagerNpc = npcs[id]
		if not is_instance_valid(n):
			npcs.erase(id)
			continue
		if presos.call(n):
			continue
		var o := paradeiro.onde(n.def)
		if o.is_empty() or is_room_guest(id) or o.chegou and o.bid != "" or o.pos.distance_to(player.global_position) > DESPAWN_RANGE:
			npcs.erase(id)
			n.queue_free()
		elif o.pos.distance_to(n.position) > Paradeiro.PARADO:
			n.poe(o.pos, o.dest)
	_visto_em = abs_hour()
	_wait_looks = true
	_job = {}      # a lista que vinha sendo feita é de antes do corte
	_cands = _mix_roles(_gather(player.global_position, hour()))
	_job = {}
	_cand_key = ""
	_cria(_cands, true, false)
	_wait_looks = false

func guarda_paradeiro() -> void:
	for id in npcs:
		if is_instance_valid(npcs[id]):
			paradeiro.anota(npcs[id], _visto_em)
	paradeiro.grava()

# Tira um morador da rua sem sumir na frente do jogador: se está à vista, ele sai andando
func recolhe(id: String) -> void:
	var n = npcs.get(id)
	if not is_instance_valid(n):
		npcs.erase(id)
	elif Transition.escuro() or n.inside or fora_da_vista(n.global_position):
		npcs.erase(id)
		n.queue_free()
	else:
		n.indo = true
		n.set_avoid_screen(true)

# abre vaga tirando o NPC mais longe (fora da tela, sem conversa)
func _evict_far(p: Vector2) -> bool:
	var far_id := ""
	var fd := ANCHOR_RANGE
	for id in npcs:
		var n: VillagerNpc = npcs[id]
		if not is_instance_valid(n) or n.talking or n.escort_to != Vector2.INF or not fora_da_vista(n.global_position):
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
	_gather_begin(p, h)
	_gather_step(1 << 62)
	var out: Array = _job.cands
	_job = {}
	return out

# A lista de candidatos é feita aos poucos (GATHER_BUDGET_MS por quadro): numa vila cheia
# são centenas de rotinas a conferir, e de uma vez só ela parava o jogo.
func _gather_begin(p: Vector2, h: float) -> void:
	var blocks := {}
	for r in ["farmer", "guard", "merchant", "innkeeper", "healer", "blacksmith", "fisher", "villager", "leader"]:
		blocks[r] = NpcRoutine.block_at(r, h)
	var defs := []
	for vid in villages:
		var v: Dictionary = villages[vid]
		if (v.bbox as Rect2).grow(SPAWN_RANGE).has_point(p):
			defs.append_array(_nearby_defs(v, p))
	_job = {"p": p, "h": h, "blocks": blocks, "defs": defs, "i": 0, "cands": [], "sched": false}

# Trabalha até o orçamento (usec); true = a lista ficou pronta em _job.cands
func _gather_step(budget: int) -> bool:
	var t0 := Time.get_ticks_usec()
	var p: Vector2 = _job.p
	var h: float = _job.h
	var cands: Array = _job.cands
	var defs: Array = _job.defs
	while _job.i < defs.size():
		if Time.get_ticks_usec() - t0 >= budget:
			return false
		var d: NpcDef = defs[_job.i]
		_job.i += 1
		var o := paradeiro.onde(d, false, _job.blocks)
		if o.is_empty() or o.chegou and o.bid != "":
			continue
		var dist := p.distance_to(o.pos)
		if dist < SPAWN_RANGE:
			cands.append([dist, d, o.pos])
	if not _job.sched:
		_job.sched = true
		# agenda de missão ou viagem leva o NPC para fora da vila (mina, estrada...)
		for id in (quests.scheduled_ids(h) if quests else []) + estrada.na_rua() + carroca.na_rua():
			var d := def_of(str(id))
			if d == null or cands.any(func(c): return c[1] == d):
				continue
			var o := paradeiro.onde(d, false, _job.blocks)
			if not o.is_empty() and not (o.chegou and o.bid != "") and p.distance_to(o.pos) < SPAWN_RANGE:
				cands.append([p.distance_to(o.pos), d, o.pos])
	return true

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

# Ponto exato do bloco (o mesmo de VillagerNpc.place_for_hour), sem criar o nó
func spawn_target(d: NpcDef, h: float) -> Vector2:
	return lugar_do_bloco(d, block_for(d, h))

func lugar_do_bloco(d: NpcDef, b: Dictionary) -> Vector2:
	if b.has("points"):
		return b.points[0] if not b.points.is_empty() else Vector2.INF
	var loc := str(b.get("location", "village"))
	var pts: Array = d.places.get(loc, [])
	if pts.is_empty():
		pts = d.places.get("village", d.places.get("home", []))
	if pts.is_empty():
		return Vector2.INF
	var pt: Vector2 = pts[d.ponto(pts.size())]
	if not VillagerNpc.exact_place(d, loc):
		pt += VillagerNpc.jitter_of(d.id)
	var nav := _nav_for(d.village)
	return nav.nearest_free(pt) if nav else pt

# Escolhe um ponto fora da tela (em volta dela) de onde o NPC entra andando
# até o lugar da rotina: o primeiro sem volta grande (muralha no meio), senão o
# de caminho mais curto; INF = nenhum com caminho
const DETOUR := 1.5             # caminho até tantas vezes a linha reta não é volta

func _approach_start(d: NpcDef, vis: Rect2, target: Vector2, taken: Array) -> Vector2:
	var nav := _nav_for(d.village)
	if nav == null:
		return Vector2.INF
	var try_i := 0
	var best := Vector2.INF
	var best_len := INF
	for off in [0.0, 0.45, -0.45, 0.9, -0.9, 1.4, -1.4, 2.0, -2.0, PI]:
		try_i += 1
		var from := _offscreen_point(vis, target, off, absi(hash(d.id)) + try_i)
		if from == Vector2.INF:
			continue
		from = nav.nearest_free(from)
		if not fora_da_vista(from):
			continue
		if taken.any(func(t): return t.distance_to(from) < MIN_SPACING):
			continue
		var path := nav.path(from, target)
		if path.is_empty():
			continue
		var length := from.distance_to(path[0])
		for i in range(1, path.size()):
			length += path[i - 1].distance_to(path[i])
		if length <= from.distance_to(target) * DETOUR:
			return from
		if length < best_len:
			best_len = length
			best = from
	return best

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

# Nem os pés nem o corpo aparecem (com folga): só aí alguém pode surgir ou sumir
func fora_da_vista(pos: Vector2) -> bool:
	return not screen_rect().grow(SCREEN_SPAWN_PAD).grow_side(SIDE_BOTTOM, float(Paradeiro.dados().corpo_px)).has_point(pos)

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
		var away := n.indo or _crowded and not n.talking and not n.inside and not r.has_point(n.global_position)
		n.set_avoid_screen(away)

func _make_spawn(d: NpcDef) -> VillagerNpc:
	var n := VillagerNpc.new()
	n.def = d
	n.state = state(d.id)
	ensure_essential_state(d.id)
	n.state = state(d.id)
	if n.state.health < 1.0 and int(n.state.flags.get("down_day", -999)) != day_number() \
			and abs_hour() >= float(n.state.flags.get("ferido_ate", 0.0)):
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
	_wait_looks = true
	_process(0.0)
	_wait_looks = false

# ─── Caminhos (grade global: NavService) ───────────────────────────────────────────

# Uma grade só para todo mundo (NavService do World): NPCs, inimigos, chefes.
func _nav_for(_vid: String) -> NavService:
	return world.nav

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
	var lost := grief(npc)
	if lost:
		mood = "sad"
	var ctx := {
		"species": d.species,
		"sex": d.sex,
		"role": d.role,
		"village": d.village,
		"npc_id": d.id,
		"na_vila": village_at(npc.global_position) != "",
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
	Relacoes.contexto(self, npc, ctx)
	ctx["trust"] = s.trust
	ctx["grieving"] = lost != null
	ctx["carroceiro"] = carroca.e_carroceiro(d.id)
	ctx["na_capital"] = carroca.vila == str(Carroca.dados().capital)
	ctx["talk_days"] = s.talk_days
	ctx["asked"] = s.asked
	ctx["today"] = today
	Calendario.contexto(ctx)
	ctx["flags"] = s.flags
	ctx["introduced"] = bool(s.flags.get("introduced", false))
	ctx["knows"] = GameData.knows
	ctx["player_tags"] = GameData.player_tags
	Discovery.contexto(ctx)
	flow.fluxo.contexto(d, ctx)
	ctx["heard_people"] = GameData.known_people.keys().filter(knows_name)
	ctx["jeito"] = d.jeito()
	ctx["world_flags"] = GameData.world_flags
	ctx["has_request"] = req is Dictionary
	ctx["request_ready"] = req is Dictionary and player.has_method("item_total") \
		and int(player.call("item_total", int(req.item))) >= int(req.qty)
	ctx["request_done_today"] = int(s.flags.get("request_done_day", -1)) == today
	ctx["helped_today"] = int(s.flags.get("helped_day", -1)) == today
	# quem é o NPC (história dele, dos dados)
	ctx["knowledge"] = Array(d.knowledge)
	ctx["values"] = Array(d.values)
	ctx["bond_kinds"] = d.bonds.values().map(func(b): return b.kind)
	ctx["bonds"] = d.bonds.keys()
	ctx["age_group"] = d.age_group()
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
	ctx["known_counts"] = WorldMemory.known_counts(d, abs_hour())
	var fame := WorldMemory.fame(d, abs_hour())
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
	ctx["no_stock"] = WorldDirector.no_stock(d.village, today)
	return ctx

func _threat_near(p: Vector2) -> bool:
	for e in get_tree().get_nodes_in_group("enemies"):
		if is_instance_valid(e) and e.ameaca() and e.global_position.distance_to(p) < 260.0:
			return true
	return false

# Fala de recusa/grosseria ("Não.", ação refuse) só para quem é rival
static func _fits(e: Dictionary, ctx: Dictionary) -> bool:
	var text := str(e.get("text", ""))
	var known_name := bool(ctx.get("player_name_known", false))
	if not known_name and text.find("{player}") >= 0:
		return false
	if known_name and asks_name(text):
		return false
	var acts: Array = e.get("actions", [])
	if "refuse" in acts or "cross_arms" in acts:
		return str(ctx.get("relation", "")) == "rival"
	return true

# Fala solta ao passar perto (balão): tópico _idle, se houver
func bark_line(npc: VillagerNpc) -> String:
	if context(npc).fechado:      # não fala com quem é de fora
		return ""
	var sit := situation_line(npc)
	return fala(npc, sit) if sit != "" else str(run_topic(npc, "_idle", false).get("text", ""))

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
	"fled_escort": -10, "promise_broken": -3,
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
	if reason in WorldMemory.rules().reputacao.graves:
		GameData.village_grave[village] = int(GameData.village_grave.get(village, 0)) - dlt
	reputation_changed.emit(village, v, dlt, reason)
	if rep_label(old) != "hated" and rep_label(v) == "hated":
		var at: Vector2 = Vector2.ZERO
		if player and is_instance_valid(player):
			at = player.global_position
		else:
			var center: Variant = _village(village).get("center", Vector2.ZERO)
			if center is Vector2:
				at = center
		record_event("hated", {"village": village, "rep": v, "reason": reason}, at)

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
		var tumulos := get_tree().get_nodes_in_group(Tumulo.GRUPO).filter(func(t): return t.oferta() != 0 and t.global_position.distance_to(player.global_position) < bd)
		if not tumulos.is_empty():
			tumulos[0].pega(player)
		elif best:
			try_steal(best)

# Quem vê este ponto agora, do mais perto ao mais longe: acordado, na rua, com visão livre
func viram(pos: Vector2) -> Array:
	var l := npcs.values().filter(func(n): return is_instance_valid(n) and n.visible and not n.inside and is_awake(n) and sees(n, pos, WorldMemory.WITNESS_RANGE))
	l.sort_custom(func(a, b): return a.global_position.distance_squared_to(pos) < b.global_position.distance_squared_to(pos))
	return l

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
		record_event("theft", {"npc": npc.def.id, "caught": true}, npc.global_position, [npc.def.id])
		npc.say(_line_or(npc, "steal_caught", ["Ladrão! Guardas!", "Tira a mão daí!"]), 2.5)
		commit_crime(npc, "steal_caught", npc.global_position)
		return "caught"
	var coins := 3 + absi(hash(npc.def.id + str(today))) % 10
	player.money += coins
	if player.has_signal("money_changed"):
		player.emit_signal("money_changed", player.money)
	_testemunha_roubo(npc.def.id, npc, npc.global_position, [npc.def.id])
	return "ok"

# Alguém em volta pode ter visto (sem ser a vítima); senão o crime fica sem testemunha
func _testemunha_roubo(id: String, vitima: VillagerNpc, pos: Vector2, sabem: Array) -> void:
	for outro in npcs:
		var w: VillagerNpc = npcs[outro]
		if is_instance_valid(w) and outro != id and w.visible and not w.inside \
				and is_awake(w) and sees(w, pos, STEAL_SEE) and randf() < 0.5:
			record_event("theft", {"npc": id, "caught": false, "seen_by": w.def.id}, pos, [w.def.id], true)
			w.say(_line_or(w, "steal_seen", ["Eu vi isso!", "Ei! Vi o que você fez."]), 2.5)
			commit_crime(vitima, "steal_seen", pos, [w])
			return
	record_event("crime_unseen", {"reason": "steal", "npc": id, "by": "unknown"}, pos, sabem, true)

# Mataram um bicho da fazenda. Jogador: é roubo contra o dono, se alguém viu (o dono conta). Outro
# bicho: só o dono fica sabendo, e se está por ali comenta.
func perdeu_bicho(vila: String, dono: String, tipo: String, do_jogador: bool, pos: Vector2) -> void:
	if not is_alive(dono):
		var outros := living(vila).filter(func(d): return d.role == "farmer")
		if outros.is_empty():
			return
		dono = outros[0].id
	var n: VillagerNpc = npcs.get(dono)
	if not do_jogador:
		record_event("perdeu_bicho", {"npc": dono, "enemy": tipo, "by": "bicho"}, pos, [dono], true)
		if is_instance_valid(n) and n.visible and not n.inside and is_awake(n) and n.global_position.distance_to(pos) < WITNESS_SIGHT * 2.0:
			n.say(_line_or(n, "perdeu_bicho", ["O bicho do mato levou mais um dos meus.", "Lá se foi mais um. Preciso de uma cerca melhor."]), 3.5)
		return
	var viram := witnesses_of(pos, null, STEAL_SEE)
	if viram.is_empty():
		record_event("crime_unseen", {"reason": "steal", "npc": dono, "enemy": tipo, "by": "unknown"}, pos, [dono], true)
		return
	var w: VillagerNpc = n if n in viram else viram[0]
	record_event("theft", {"npc": dono, "enemy": tipo, "caught": w == n, "seen_by": w.def.id}, pos, viram.map(func(x): return x.def.id), true)
	w.say(_line_or(w, "steal_seen", ["Eu vi isso!", "Ei! Vi o que você fez."]), 2.5)
	commit_crime(null, "steal_seen", pos, viram)

# Pegou o que um morador morto deixou: é o roubo de hoje, contado uma vez por morto
func saque(id: String, pos: Vector2) -> void:
	var s := state(id)
	if s.flags.get("saqueado", false):
		return
	s.flags["saqueado"] = true
	commit(s)
	_testemunha_roubo(id, null, pos, [])

func on_saved_npc(npc) -> void:
	if not npc is VillagerNpc or not is_instance_valid(npc):
		return
	npc.state.relation_to_player += 10
	npc.state.trust = mini(100, npc.state.trust + 10)
	commit(npc.state)
	add_rep(npc.def.village, "saved_npc")
	record_event("saved_npc", {"npc": npc.def.id}, npc.global_position, [npc.def.id])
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
	s.remember({"type": "hit", "day": day_number()})
	commit(s)
	PlayerLog.add("hit_npc", {"npc": npc.def.id})     # cumpre objetivo de missão, com ou sem testemunha
	if not bool(s.flags.get("hit_said", false)) or randf() < 0.4:
		s.flags["hit_said"] = true
		npc.say(_line_or(npc, "npc_hurt", HURT_FALLBACK), 2.5)
	if npc.state.health > 0.0:
		commit_crime(npc, "hit_npc", npc.global_position)

func on_npc_down(npc: VillagerNpc, by_player: bool) -> void:
	if by_player:
		# o que ele vestia e o do ofício (antes de die: o líder perde o cargo)
		Drops.no_chao(world, npc.global_position, Drops.cai(npc.def.role, false,
			ItemConfig.cabe(npc.def.look.get("equip", {}), npc.especie).values()), npc.def.id)
		die(npc.def.id, "player")
		record_event("npc_dead", {"npc": npc.def.id, "by": "player", "nivel": npc.nivel, "nivel_quem": player.level}, npc.global_position,
			witnesses_of(npc.global_position).map(func(w): return w.def.id), true)
		# o corpo é achado horas depois por quem é próximo, sem culpado; se o
		# jogador foi visto por perto, a notícia corre com a desconfiança
		var body := {"reason": "kill_npc", "npc": npc.def.id, "by": "unknown"}
		if seen_near():
			body["suspect"] = "player"
		record_event("crime_unseen", body, npc.global_position, finders(npc.def), true)
		commit_crime(npc, "kill_npc", npc.global_position)
	else:
		npc.state.flags["down_day"] = day_number()
		record_event("npc_hurt", {"npc": npc.def.id, "by": "monster"}, npc.global_position)
	commit(npc.state)

# Ferido por outro que não o jogador: fica assim `horas` de jogo (dormir não sara)
func wound(id: String, health: float, horas: float) -> void:
	var s := state(id)
	if def_of(id) == null or not s.alive:
		return
	s.health = minf(s.health, health)
	s.flags["ferido_ate"] = abs_hour() + horas
	commit(s)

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
var _denunciado := {}             # vila -> hora de jogo da última denúncia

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

const PES := Vector2(0, 2)
const EYE := Vector2(0, -14)       # altura dos olhos / do que é visto

func sees(n: VillagerNpc, pos: Vector2, r: float) -> bool:
	var from := n.global_position
	var d := from.distance_to(pos)
	if d > r:
		return false
	var facing := SpriteLibrary.dir_vector(n.direction).normalized()
	if d > r * 0.5 and facing != Vector2.ZERO and facing.dot((pos - from).normalized()) < -0.2:
		return false   # de costas: só percebe de perto
	# peça baixa (túmulo, barril) não esconde ninguém: basta ver a cabeça ou os pés
	return line_clear(from + EYE, pos + EYE) or line_clear(from + PES, pos + PES)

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
		if c is CharacterBody2D or (c is Node and (c.get_parent() is VillagerNpc or c.is_in_group("rasteiro"))):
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
	record_event("spied", {"npc": n.def.id, "quest": qid}, player.global_position, [n.def.id])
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

func livre_para_falar(n: VillagerNpc) -> bool:
	return n.visible and not n.inside and not n.talking and n.state.alive and not n.bubble.showing() \
		and not n.block.has("quest") and n.fight_target == null and n.escort_to == Vector2.INF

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
		return is_instance_valid(n) and livre_para_falar(n) and n._path.is_empty() and int(_chat_cd.get(n.def.id, 0)) < now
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
	var contas := Calendario.conversa(Calendario.noite(day_number(), hour()), a.def, b.def)
	if not contas.is_empty():
		return contas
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
				if not a.def.bonds.get(b.def.id, {}).get("kind", "") in (w[k] if w[k] is Array else [w[k]]):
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
		return "unseen"
	var crime: Dictionary = {}
	for c in crimes:
		if c.village == vid:
			crime = c
	if crime.is_empty():
		crime = {"village": vid, "reasons": [], "witnesses": [], "papeis": {}, "until": Time.get_ticks_msec() + REPORT_MS, "pos": pos}
		crimes.append(crime)
	if victim:
		crime.papeis[victim.def.id] = "vitima"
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

# Alguém viu o jogador por aqui há pouco (de longe, ou conversou com ele)?
const NEAR_SIGHT := 2.2         # vezes a distância de ver um crime
const NEAR_HOURS := 3.0
func seen_near() -> bool:
	var r := WITNESS_SIGHT_NIGHT if phase_tag(hour()) == "night" else WITNESS_SIGHT
	return npcs.values().any(func(n): return is_instance_valid(n) and n.visible and not n.inside and is_awake(n) \
		and (sees(n, player.global_position, r * NEAR_SIGHT) or abs_hour() - float(n.state.flags.get("talked_at", -INF)) < NEAR_HOURS))

# Quem dá falta de alguém primeiro: quem mora com ele, os laços, um vizinho
func finders(d: NpcDef) -> Array:
	var near := living(d.village).filter(func(o): return o != d)
	for test in [func(o): return d.building != "" and o.building == d.building,
			func(o): return d.bonds.has(o.id) or o.bonds.has(d.id), func(_o): return true]:
		var found := near.filter(test)
		if not found.is_empty():
			return [found[absi(hash(d.id)) % found.size()].id]
	return []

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
			if st.alive and st.health > 0.0 and def_of(wid) != null:     # quem foi embora levou o que viu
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
	_denunciado[vid] = abs_hour()
	for r in c.reasons:
		add_rep(vid, str(r))
	var worst := "kill_npc" if "kill_npc" in c.reasons else str(c.reasons[0])
	record_event("crime_reported", {"reason": worst, "witnesses": c.witnesses, "village": vid, "papeis": c.papeis}, c.pos,
		c.witnesses + ([guard.def.id] if guard else []), true)
	_hostile_village = vid
	_hostile_until = maxi(_hostile_until, Time.get_ticks_msec() + (HOSTILE_KILL_MS if worst == "kill_npc" else HOSTILE_MS))
	if guard:
		guard.say(_line_or(guard, "guard_arrest", GUARD_FALLBACK), 2.5)
	_call_guards(null)

# O morador `witness` leva à vila dele o que o jogador fez, tendo visto ou não. Se a
# pancada já está para ser denunciada, ele entra nela; se acabou de ser, não conta duas vezes.
func denuncia(reason: String, witness: String, victim := "") -> void:
	var d := def_of(witness)
	if d == null or not state(witness).alive or abs_hour() - float(_denunciado.get(d.village, -INF)) < 1.0:
		return
	var crime: Dictionary = {"village": d.village, "reasons": [], "witnesses": [], "papeis": {}, "pos": player.global_position}
	for c in crimes:
		if c.village == d.village:
			crime = c
	if victim != "":
		crime.papeis[victim] = "vitima"
	if not reason in crime.reasons:
		crime.reasons.append(reason)
	if not witness in crime.witnesses:
		crime.witnesses.append(witness)
	_report(crime, null)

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

# Fugiu dos guardas que o levavam (rendido ou posto para fora): cai a reputação e volta a caçada
func escort_fled(vid: String, guardas: Array) -> void:
	for g in guardas:
		g.say(_line_or(g, "guard_escort_fled", ["Fugiu! Peguem!", "Volte aqui!"]), 2.5)
	record_event("escort_fled", {"village": vid, "papeis": papeis_de(guardas, "escolta")}, player.global_position,
		guardas.map(func(g): return g.def.id))
	add_rep(vid, "fled_escort")
	resume_hostility(vid, HOSTILE_KILL_MS)
	get_tree().call_group("hud", "show_message", "Você fugiu da escolta! Os guardas estão atrás de você.", 3.0)

# Cria (ou traz) um NPC num ponto agora, fora da rotina de spawn
func force_spawn(d: NpcDef, at: Vector2) -> VillagerNpc:
	var n: VillagerNpc = npcs.get(d.id)
	if n == null or not is_instance_valid(n):
		n = _make_spawn(d)
		npcs[d.id] = n
	if n.inside:
		n.inside = false
		n._apply_inside()
	n.position = n.nav.landing(at, n.mover) if n.nav else at
	return n

# Saiu de cena agora (foi embora): a lista de quem criar é refeita, senão ele voltaria dela
func tira_de_cena(id: String) -> void:
	var n = npcs.get(id)
	if is_instance_valid(n):
		end_talk_if(n)
		n.queue_free()
	npcs.erase(id)
	_cands = []
	_job = {}
	_cand_key = ""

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
	if dialogue and not dialogue.is_open() and (carroca.e_carroceiro(npc.def.id) or favores.puxa(npc)):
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
	s.flags["talked_at"] = abs_hour()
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

func _person_dead(id: String) -> bool:
	return def_of(id) != null and not is_alive(id)

# O jogador sabe que ele morreu: foi ele que matou, ou alguém contou
func player_knows_death(id: String) -> bool:
	return _person_dead(id) and (str(state(id).flags.get("dead_cause", "")) == "player"
		or bool(GameData.known_people.get(id, {}).get("death_heard", false)))

# Este NPC já soube que ele morreu? (depois de muitos dias, a vila toda deu falta)
const MISSED_DAYS := 10
func knows_death(npc: VillagerNpc, d: NpcDef) -> bool:
	if is_alive(d.id):
		return false
	if npc.def.village == d.village and abs_hour() - float(state(d.id).flags.get("died_at", 0.0)) > MISSED_DAYS * 24.0:
		return true
	return WorldMemory.known(npc.def, abs_hour()).any(func(ev): return WorldMemory.who_died(ev) == d.id)

func _person_alive(id: String) -> bool:
	return not _person_dead(id)

func _person_met(id: String) -> bool:
	var s: NpcState = state(id)
	return bool(s.flags.get("met_player", false))

# ─── Tópicos (topics.json) ───────────────────────────────────────────────────

# coisa pedida -> moedas por unidade
const REQUEST_COINS := {
	ItemConfig.ID.WOOD: 4, ItemConfig.ID.LEATHER: 7, ItemConfig.ID.WHEAT: 4, ItemConfig.ID.HEALTH_POTION: 12,
}

signal learned(fact_id: String, title: String)
signal request_paid(npc_id: String, coins: int)

var _topics: DialogueTopics

func topics() -> DialogueTopics:
	if _topics == null:
		_topics = DialogueTopics.new()
		_add_code_topics(_topics)
		_flow = DialogueFlow.new(self, _topics)
	return _topics

var _flow: DialogueFlow
var flow: DialogueFlow:            # a ordem da conversa; nasce com os tópicos
	get:
		topics()
		return _flow

# Opções que o jogador vê agora (DialogueFlow.opcoes)
func options_for(npc: VillagerNpc, follow: Array = [], conversa := {}) -> Array:
	return flow.opcoes(npc, follow, conversa)

func quest_topic_in_order(topic: Dictionary) -> bool:
	if quests == null or not topic.has("quest_id"):
		return true
	var qid := str(topic.get("quest_id", ""))
	return quests.status(qid) != "none" or quests.can_start_in_order(qid)

# Gente da vila por quem o jogador tem motivo para procurar: quem a missão pede ou
# de quem ouviu falar há pouco, e com quem ainda não conversou. Uma de cada vez,
# uma vez por dia com cada NPC.
const LOOK_FOR_DAYS := 3

func person_ask_options(npc: VillagerNpc) -> Array:
	var today := day_number()
	var wanted := _quest_talk_people(npc.def.village)
	var cands: Array = []
	for id in GameData.known_people:
		var d := def_of(id)
		var info: Dictionary = GameData.known_people[id]
		if d == null or d == npc.def or d.village != npc.def.village or not knows_name(id) \
				or npc.state.asked_today_n("ask_about:" + id, today) > 0:
			continue
		var gone := player_knows_death(id)
		if gone and not bool(info.get("death_heard", false)) \
				or not gone and (id in wanted or not _person_met(id) and today - int(info.get("day", 0)) <= LOOK_FOR_DAYS):
			cands.append(d)
	var ordem := func(d): return wanted.find(d.id) if d.id in wanted else wanted.size()
	cands.sort_custom(func(a, b): return [ordem.call(a), a.id] < [ordem.call(b), b.id])
	return cands.slice(0, 1).map(_make_ask_topic)

func _ask_label(d: NpcDef) -> String:
	return ("O que aconteceu com %s?" if player_knows_death(d.id) else "Sabe onde está %s?") % d.display_name

func _make_ask_topic(d: NpcDef) -> Dictionary:
	return topics().add({
		"id": "ask_about:" + d.id,
		"label": _ask_label(d),
		"replies": [{"intent": "person_where", "target": d.id}],
	})

# O jogador tem missão com alguém desta vila (ou perguntando por ela)
func quest_in(vid: String) -> bool:
	if quests == null:
		return false
	for qid in quests.active_ids():
		var de: Array = QuestDB.get_quest(str(qid)).get("actors", {}).values().map(func(a): return str(a.get("npc", "")))
		for id in de + GameData.quests[qid].get("actors", {}).values():
			var d := def_of(str(id))
			if d and d.village == vid:
				return true
	return false

# Com quem o passo de agora de cada missão manda falar ou tratar, a seguida primeiro
func _quest_talk_people(vid: String) -> Array:
	var out: Array = []
	if quests == null:
		return out
	var qids: Array = quests.active_ids()
	var tracked := quests.tracked()
	if tracked in qids:
		qids.erase(tracked)
		qids.push_front(tracked)
	for qid in qids:
		var q: Dictionary = QuestDB.get_quest(str(qid))
		var st: Dictionary = GameData.quests.get(str(qid), {})
		var node_id := str(st.get("node", ""))
		var node: Dictionary = q.get("nodes", {}).get(node_id, {})
		var actors: Dictionary = q.get("actors", {})
		var bound: Dictionary = st.get("actors", {})
		for o in node.get("objectives", []):
			var actor := str(o.get("actor", ""))
			if not str(o.get("type", "")) in ["talk", "manual"] or actor == "" or st.get("obj", {}).has(str(o.get("id", ""))):
				continue
			perceive({"quest": qid, "text": quests.fill(qid, str(node.get("text", "")))})   # o diário já disse o nome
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
	for vid in _text_villages(data):
		if not villages.has(vid):
			continue
		for d in villages[vid].npcs:
			if d.id != source and not knows_name(d.id) and _cita(text, d):
				var e: Dictionary = GameData.known_people.get(d.id, {"day": day_number(), "from": source})
				e["name"] = true
				GameData.known_people[d.id] = e

# O jogador sabe o nome desta pessoa? Ela se apresentou ou alguém a citou na
# frente dele. Ter conversado com ela não basta. (save antigo: sem "name", vale a origem)
func knows_name(id: String) -> bool:
	var e: Dictionary = GameData.known_people.get(id, {})
	return bool(state(id).flags.get("introduced", false)) or bool(e.get("name", str(e.get("from", "met")) != "met"))

# Como o jogador chama esta pessoa: pelo nome, se sabe; senão pelo que se vê ("o ferreiro")
func name_of(id: String) -> String:
	var d := def_of(id)
	return "" if d == null else (d.display_name if knows_name(id) else d.article() + " " + d.role_label.to_lower())

# ─── A frase pronta ──────────────────────────────────────────────────────────
# Toda fala passa por um destes dois lugares antes de aparecer, e só aqui se
# decide como uma pessoa é chamada.

const NOME_ACABA := "(?!\\p{L})(?! d[oa] \\p{Lu})"      # "Platina" não é "Platina do Carvalho"

# O nome de d num texto, fora do nome maior de um vizinho: em "Brak do Sal" ninguém citou Sal
func _nome(d: NpcDef) -> String:
	var re := "(?<!\\p{L})"
	for o in _village(d.village).npcs:
		var i: int = o.display_name.find(d.display_name)
		if i >= 0 and o.display_name != d.display_name:
			re += "(?<!%s(?=%s))" % [o.display_name.left(i), o.display_name.substr(i)]
	return re + d.display_name + NOME_ACABA

# Fala do NPC: na primeira vez que cita alguém, diz quem é ("Osvaldo, o mercador,").
# Ouvido o nome, perceive() guarda, e daí em diante ele basta.
func fala(npc: VillagerNpc, text: String) -> String:
	text = fill(npc, text)
	for d in _village(npc.def.village).npcs:
		if d == npc.def or knows_name(d.id) or not text.contains(d.display_name):
			continue
		var quem := _quem_e(npc.def, d)
		var re := RegEx.create_from_string(_nome(d) + "(?!, (o|a|meu|minha) )(?<!" + d.role_label + " " + d.display_name + ")([.,;:!?…]|$)?")
		var m := re.search(text)
		if m:
			var fim := m.get_string(2)
			text = text.substr(0, m.get_start()) + d.display_name + ", " + quem + (fim if fim != "" else ",") + text.substr(m.get_end())
	return text

# "minha mulher", "meu amigo de infância" quando há laço que o diga; senão o ofício
func _quem_e(who: NpcDef, d: NpcDef) -> String:
	var laco: String = flow.lacos.chama(who, d)
	return laco if laco != "" else d.article() + " " + d.role_label.to_lower()

# Frase do jogador: nome que ele não sabe vira o que ele vê ("a guarda")
func dita(npc: VillagerNpc, text: String) -> String:
	text = fill(npc, text)
	for d in _village(npc.def.village).npcs:
		if text.contains(d.display_name) and not knows_name(d.id):
			text = RegEx.create_from_string("(?<!\\p{L})(?:(d|n|a|pel)?[oa] )?" + _nome(d)).sub(text, "$1" + name_of(d.id), true)
	return text

# Lugar deste NPC entre os da vila com o mesmo ofício (para não repetir histórias)
func roster_index(d: NpcDef) -> int:
	return _village(d.village).npcs.filter(func(o): return o.role == d.role).find(d)

# Um texto (ou um da lista) que este NPC não disse há pouco
func fresh_text(npc: VillagerNpc, tx) -> String:
	var opts: Array = tx if tx is Array else [tx]
	var avoid := _avoid(npc)
	var fresh := opts.filter(func(x): return not avoid.has("txt:" + str(x)))
	var pool: Array = fresh if not fresh.is_empty() else opts
	var t := str(pool[randi() % pool.size()])
	_said(npc, "txt:" + t if t != "" else "")
	return t

func dita_ha_pouco(npc: VillagerNpc, tx) -> bool:
	var avoid := _avoid(npc)
	return tx != null and (tx if tx is Array else [tx]).all(func(x): return avoid.has("txt:" + str(x)))

# Um texto cita gente da vila a que pertence: a de quem fala; sem quem fale,
# as dos personagens da missão (podem ser várias); sem missão, o lugar onde o jogador está.
func _text_villages(data: Dictionary) -> Array:
	var who := def_of(str(data.get("npc", "")))
	if who:
		return [who.village]
	var out: Array = []
	var q: Dictionary = QuestDB.get_quest(str(data.get("quest", "")))
	for role in q.get("actors", {}):
		var d := def_of(str(q.actors[role].get("npc", "")))
		if d and not d.village in out:
			out.append(d.village)
	return out if not out.is_empty() else [PlayerLog.place]

func _cita(text: String, d: NpcDef) -> bool:
	return text.contains(d.display_name) and RegEx.create_from_string(_nome(d)).search(text) != null

# ─── Onde as pessoas estão ───────────────────────────────────────────────────
# A resposta sai da rotina de agora + lugar + direção a partir do centro da vila.
func _person_where_entry(npc: VillagerNpc, target_id: String, ctx: Dictionary) -> Dictionary:
	var d := def_of(target_id)
	if d == null:
		return {"text": "Não sei de quem você está falando.", "tipo": "fecha"}
	if knows_death(npc, d):
		var info = GameData.known_people.get(target_id, {})
		if not info is Dictionary:
			info = {}
		var first_notice := not bool(info.get("death_heard", false))
		info["death_heard"] = true
		GameData.known_people[target_id] = info
		var day_text := ""
		if state(target_id).flags.has("died_at"):
			day_text = " Foi %s." % WorldMemory.when_text(int(float(state(target_id).flags.died_at) / 24.0), day_number())
		var opts := ["%s morreu.%s Ainda custa dizer isso.", "Você não soube? %s se foi.%s", "Não adianta procurar. %s morreu.%s"] if first_notice \
			else ["%s morreu. Eu já tinha te contado.%s"]
		return {"text": opts[absi(hash(npc.def.id + target_id)) % opts.size()] % [d.display_name, day_text], "tipo": "luto", "sobre": [target_id]}
	var t: VillagerNpc = npcs.get(target_id)
	if is_instance_valid(t) and t != npc and t.visible and not t.inside \
			and t.global_position.distance_to(npc.global_position) < PERCEIVE_R \
			and line_clear(npc.global_position + EYE, t.global_position + EYE):
		t.blink_name()
		var dir := direction_word(t.global_position - npc.global_position)
		return {"text": "%s? Está ali, ó%s." % [d.display_name, ", para o " + dir if dir != "" else ""], "tipo": "indicacao", "sobre": [target_id]}
	if _person_knows_where(npc, d, str(ctx.get("relation", "stranger"))):
		var w := whereabout_text(d)
		if w != "":
			return {"text": w, "tipo": "indicacao", "sobre": [target_id]}
	var pool := [
		"Não sei onde %s está agora. Pergunta a outra pessoa da vila." % d.display_name,
		"Não vi %s hoje. Tenta perguntar por aí." % d.display_name,
		"Sei não. %s vive mudando de lugar." % d.display_name,
	]
	var i := absi(hash(npc.def.id + ":dunno:" + target_id + ":" + str(day_number()))) % pool.size()
	return {"text": str(pool[i]), "tipo": "fecha", "sobre": [target_id]}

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
			"hall": place = "na casa do rei"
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
				p = pts[d.ponto(pts.size())]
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

# O que aparece na opção: com a ponte quando ela mostra a ligação com o que foi dito
func topic_label(npc: VillagerNpc, t: Dictionary) -> String:
	var p: Dictionary = t.get("ponte", {})
	return (str(p.text) + " " if p.get("tipo", "solto") != "solto" else "") + dita(npc, flow.rotulo(npc, t))

# O que o jogador diz: a mudança de assunto sempre tem ponte
func topic_say(npc: VillagerNpc, t: Dictionary) -> String:
	var said := dita(npc, str(t.say) if t.has("say") else flow.rotulo(npc, t))
	if bool(t.get("guarda", false)):
		npc.state.remember({"type": "answer", "day": day_number(), "to": str(t.id), "text": said})
	return (str(t.get("ponte", {}).get("text", "")) + " " + said).strip_edges()

# O que este tópico vai tirar da mochila ({tipo: quantos}), antes de rodar
func vai_levar(npc: VillagerNpc, topic_id: String) -> Dictionary:
	var t: Dictionary = topics().get_topic(topic_id)
	if t.is_empty():
		return {}
	var out: Dictionary = flow.vai_levar(npc, t.fio) if t.has("fio") else {}
	for r in topics().replies(t, context(npc)):
		var fx: Dictionary = r.get("effects", {})
		if fx.has("quest") and quests:
			quests.vai_levar(fx.quest, str(t.get("quest_id", "")), out)
	return out

# Roda um tópico: a 1ª resposta com fala; aplica efeitos e devolve
# {text, next, end, tipo, sobre}. apply=false só escolhe a fala (balão solto).
func run_topic(npc: VillagerNpc, topic_id: String, apply := true) -> Dictionary:
	var t: Dictionary = topics().get_topic(topic_id)
	var ctx := context(npc)
	var out: Dictionary = {"text": "", "next": [], "end": false, "tipo": "", "sobre": []}
	if t.is_empty():
		return out
	out.sobre = flow.sobre_de(t)
	if apply and bool(t.get("service", false)) and not ctx.serve:      # não atende gente assim
		out.merge(flow.povos.recusa(npc, ctx), true)
		return out
	var estranha: Dictionary = flow.fluxo.estranha(npc, ctx, t) if apply else {}
	if not estranha.is_empty():      # a pergunta continua por responder
		estranha.text = fala(npc, estranha.text)
		commit(npc.state)
		return out.merged(estranha, true)
	if t.has("fio"):
		out.merge(flow.responde(npc, ctx, t.fio), true)
		out.text = fala(npc, out.text)
	for r in flow.vez(npc, topics().replies(t, ctx)):
		var entry: Dictionary = _reply_line(npc, r, ctx)
		if entry.is_empty():
			continue
		out.text = fala(npc, str(entry.text))      # antes dos efeitos: o diário de missão também ensina nomes
		out.next = entry.get("next", r.get("next", []))
		out.tipo = entry.get("tipo", r.get("tipo", flow.respostas.dados.padrao["missao" if t.has("quest_id") else "servico" if t.get("service", false) else "resposta"]))
		out.sobre += entry.get("sobre", [])
		if apply:
			var fx: Dictionary = r.get("effects", {}).duplicate()
			fx.merge(entry.get("effects", {}))
			if t.has("quest_id"):
				fx["_quest"] = t.quest_id
			out.end = bool(fx.get("end", false))
			out.text = (out.text + " " + apply_effects(npc, fx, entry)).strip_edges()
			if bool(t.get("service", false)) and ctx.fechado:      # atende sem uma palavra
				out.gesto = flow.povos.gesto(npc, ctx, "servico")
				out.text = ""
		break
	# já tinha perguntado isso: ele nota
	if apply and npc.state.asked.has(topic_id) and not bool(t.get("repeatable", false)) and not topic_id.begins_with("ask_about:"):
		out.text = flow.de_novo(npc, ctx) + " " + out.text
	if apply and not topic_id.begins_with("_"):
		if quests:
			quests.on_event("talk", {"npc": npc, "topic": topic_id, "env": ctx})
		npc.state.mark_asked(topic_id, day_number())
		commit(npc.state)
		on_act("ask", {"npc": npc.def.id, "morto": out.sobre.any(func(x): return _person_dead(str(x))) \
			or topic_id.begins_with("ask_about:") and _person_dead(topic_id.trim_prefix("ask_about:"))})
	return out

# A fala de uma resposta: do banco (intent) ou, se ele não tiver nenhuma que
# sirva, o "text" da resposta
func _reply_line(npc: VillagerNpc, r: Dictionary, ctx: Dictionary) -> Dictionary:
	if str(r.get("intent", "")) == "person_where":
		return _person_where_entry(npc, str(r.target), ctx)
	var intents: Array = r.intent.duplicate() if r.get("intent") is Array else [str(r.get("intent", ""))]
	intents.shuffle()
	for intent in intents:
		var e := _line_ctx(str(intent), ctx, npc)
		if str(e.get("text", "")) != "":
			return e
	return {"text": fresh_text(npc, r.text)} if r.has("text") else {}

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
			record_event("introduced", {"npc": npc.def.id}, player.global_position, [npc.def.id])
		s.flags.merge(fx.flag, true)
	if fx.get("world_flag") is Dictionary:
		QuestRules.marca(fx.world_flag)
	# moedas que a resposta dá ou leva (negativo), pela mesma regra das missões
	if fx.has("money") and quests:
		quests.apply({"money": fx.money}, npc, str(fx.get("_quest", "")))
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
			"line": str(entry.get("id", ""))}, player.global_position, [npc.def.id])
	if bool(fx.get("introduce", false)):
		s.flags["introduced"] = true
	if fx.has("learn"):
		for f in (fx.learn if fx.learn is Array else [fx.learn]):
			learn(str(f), npc)
	# o que o jogador entendeu ou ligou a partir desta resposta (Discovery)
	for k in [["entende", "conhecimento"], ["liga", "conexao"]]:
		if fx.has(k[0]):
			Discovery.anota(k[1], str(fx[k[0]]), npc.def.id)
	if fx.has("perguntou"):     # [dúvida, ele sabe]
		flow.perguntou(npc, fx.perguntou)
	if fx.has("vale_por"):      # esta resposta já cobre outra pergunta
		s.mark_asked(str(fx.vale_por), day_number())
	if fx.has("evento"):
		record_event(str(fx.evento), {"npc": npc.def.id}, npc.global_position, [npc.def.id])
	if fx.has("gatilho"):       # uma fala que ofende ou conquista (reacoes em relacoes.json)
		PlayerLog.add(str(fx.gatilho), {"npc": npc.def.id})
	if fx.has("falou"):         # o que o jogador disse numa cena do povo (especies.json)
		PlayerLog.add("falou", {"npc": npc.def.id, "id": str(fx.falou)})
	if fx.has("versao"):
		Discovery.ouviu_versao(str(fx.versao[0]), str(fx.versao[1]), npc.def.id)
	# promessa de levar o que ele pediu numa história ({"promete": id da história})
	if fx.has("promete"):
		var p: Dictionary = flow.historias[fx.promete].pedido
		var it := int(ItemConfig.ID[p.item])
		s.flags["request"] = {"item": it, "qty": int(p.qty), "historia": str(fx.promete), "day": day_number()}
		extra = "(%d× %s, em até %d dias)" % [int(p.qty), ItemConfig.item_name(it), int(WorldMemory.rules().promessa.prazo)]
		PlayerLog.add("promise_made", {"npc": npc.def.id, "item": it, "qty": int(p.qty)})
	if bool(fx.get("cancel_request", false)) and s.flags.get("request") is Dictionary:
		# recusar na hora não é promessa; desistir dias depois custa, mas avisar custa menos
		var rq: Dictionary = s.flags.request
		s.flags["faltou_" + str(rq.get("historia", ""))] = true
		if int(rq.day) < day_number():
			s.trust = clampi(s.trust + int(WorldMemory.rules().promessa.avisou.trust), 0, 100)
			s.remember({"type": "promise_dropped", "day": day_number(), "item": int(rq.item)})
			PlayerLog.add("promise_dropped", {"npc": npc.def.id, "item": int(rq.item)})
		s.flags.erase("request")
	if fx.has("quest") and quests:
		var qx := quests.apply(fx.quest, npc, str(fx.get("_quest", "")))
		if qx != "":
			extra = (extra + " " + qx).strip_edges()
	if fx.get("carroca") is Dictionary:
		extra = (extra + " " + carroca.conversa(npc, fx.carroca)).strip_edges()
	if fx.has("trade"):
		_open_shop.call_deferred(npc)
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

# ─── Promessas ───────────────────────────────────────────────────────────────
# Pedido aceito e deixado em aberto é promessa: passou do prazo, o NPC cobra;
# passou da tolerância, está quebrada. Missão abandonada também (QuestSystem).
func check_promises(today: int) -> void:
	var r: Dictionary = WorldMemory.rules().promessa
	for id in GameData.npc_states.keys():
		var saved = GameData.npc_states[id].get("flags", {}).get("request")
		if not saved is Dictionary or not is_alive(id):
			continue
		var s := state(id)
		var rq: Dictionary = s.flags.request
		if not rq.has("day"):      # save antigo: o prazo começa agora
			rq["day"] = today
		var late := today - int(rq.day) - int(r.prazo)
		if late > int(r.tolerancia):
			s.flags.erase("request")
			s.flags["faltou_" + str(rq.get("historia", ""))] = true
			s.flags["desistiu"] = rq
			break_promise(id, {"item": int(rq.item)})
		elif late > 0 and not rq.has("late"):
			rq["late"] = today
			s.remember({"type": "promise_late", "day": today - 1, "item": int(rq.item)})
		commit(s)

# data: {"item"} (pedido) ou {"quest"}. Só quem esperava sabe; o resto é boato.
func break_promise(id: String, data: Dictionary) -> void:
	var d := def_of(id)
	if d == null or not is_alive(id):
		return
	var fx: Dictionary = WorldMemory.rules().promessa.quebrou
	var s := state(id)
	s.relation_to_player += int(fx.relation)
	s.trust = clampi(s.trust + int(fx.trust), 0, 100)
	record_event("promise_broken", data.merged({"npc": id, "village": d.village}), _village(d.village).center, [id], true)
	add_rep(d.village, "promise_broken")
	commit(s)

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
	var coins: int = int(REQUEST_COINS[item]) * qty
	player.money += coins
	s.flags["cumpriu_" + str(req.get("historia", ""))] = true
	s.flags.erase("request")
	s.flags["request_done_day"] = day_number()
	s.flags["helped_day"] = day_number()
	s.relation_to_player += 5
	s.mood = "happy"
	record_event("helped", {"npc": npc.def.id, "item": item, "qty": qty, "cobrou": bool(req.get("cobrou", false))}, player.global_position, [npc.def.id])
	add_rep(npc.def.village, "helped")
	commit(s)
	request_paid.emit(npc.def.id, coins)
	return coins

func learn(fact_id: String, npc: VillagerNpc = null) -> void:
	var antes: Dictionary = GameData.knows.get(fact_id, {})
	if fact_id == "" or not antes.is_empty() and int(antes.get("vida", 1)) == GameData.life:
		return
	GameData.knows[fact_id] = {"day": day_number(), "from": npc.def.id if npc else "", "vida": GameData.life}
	Discovery.confere()
	if not antes.is_empty():      # já lembrava de outra vida: não é novidade
		return
	var title := topics().fact_title(fact_id)
	learned.emit(fact_id, title)
	get_tree().call_group("hud", "show_toast", "Você descobriu: " + title)

# Placeholders das falas
# about = de quem a fala trata (o morto, o ferido); sem isso, um vizinho vivo
func fill(npc: VillagerNpc, text: String, about: NpcDef = null) -> String:
	if text.find("{") < 0:
		return text
	var req = npc.state.flags.get("request")
	var reps := {
		"{name}": npc.def.display_name,
		"{role_label}": npc.def.role_label,
		"{player}": GameData.player_name,
		"{o}": "a" if npc.def.sex == "f" else "o",
	}
	if req is Dictionary:
		reps["{item}"] = ItemConfig.item_name(int(req.item))
		reps["{qty}"] = str(int(req.qty))
		reps["{pedido}"] = flow.pedido(req).nome
	reps["{village}"] = VillageConfig.display_name(npc.def.village)
	if text.find("{healer_name}") >= 0:
		var hn := "o curandeiro"
		for o in living(npc.def.village):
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
		reps["{bond_kind}"] = npc.def.bonds[bid].kind
	if text.find("{about_") >= 0:
		var others: Array = [about] if about else living(npc.def.village).filter(func(o): return o != npc.def)
		if not others.is_empty():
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

# quem já sabe quem é o jogador não desconfia "quem é você?" de volta
static var _name_re: RegEx

# a fala pede o nome / pergunta quem é o jogador?
static func asks_name(text: String) -> bool:
	if _name_re == null:
		_name_re = RegEx.create_from_string("(?i)(n(ã|a)o te conhe(ç|c)o|seu nome|teu nome|como (se|te) chama|como te chamam|quem (é|e) voc|quem (é|e) tu|e voc(ê|e), quem|nome\\?|nome, por favor|me di(z|ga) quem|primeiro,? seu nome|me diz seu nome)")
	return _name_re.search(text) != null

var _last_place := ""

# Registra um evento na matriz; testemunhas = quem estava perto, na rua, acordado
# e com visão livre. quiet = passou despercebido: só sabe quem está na lista.
# {id: papel} para o "papeis" de um fato
static func papeis_de(quem: Array, papel: String) -> Dictionary:
	var out := {}
	for n in quem:
		out[n.def.id] = papel
	return out

func record_event(type: String, data: Dictionary, pos: Vector2, extra_witness: Array = [], quiet := false) -> Dictionary:
	if not WorldMemory.is_significant(type, data):
		return {}
	if type == "introduced" and not is_key_person(str(data.get("npc", ""))):
		return {}
	var w: Array = extra_witness.duplicate()
	for id in npcs:
		var n: VillagerNpc = npcs[id]
		if not quiet and is_instance_valid(n) and n.visible and not n.inside and is_awake(n) and not id in w \
				and sees(n, pos, WorldMemory.WITNESS_RANGE):
			w.append(id)
	if type in ["kill", "boss_kill"] and str(data.get("by", "")) == "":
		_praise(w, pos)
	var ev := WorldMemory.record(type, data, pos, day_number(), hour(), w)
	# foi com ele e ele percebeu: vira lembrança dele, além de notícia
	var who := str(data.get("npc", ""))
	if who in w and WorldMemory.by_player(ev):
		var s := state(who)
		s.remember({"type": type, "day": day_number()}.merged(data))
		commit(s)
	# quem tomou parte guarda o que viveu, não a notícia
	var lembra: Array = WorldMemory.rule(ev).get("lembra", [])
	for id in data.get("papeis", {}):
		if data.papeis[id] in lembra:
			var s := state(id)
			var m := data.duplicate()
			m.erase("papeis")
			s.remember({"type": type, "day": day_number(), "papel": data.papeis[id]}.merged(m, true))
			commit(s)
	return ev

# ─── Ofensas e conquistas (reacoes e chaves em data/world/relacoes.json) ─────
# Uma regra para tudo o que o jogador faz: PlayerLog.add chama aqui. Quem sente é a pessoa com
# quem foi, ou quem é daquele povo e viu; a relação dela muda, e o que vale para o povo vira notícia.
func on_act(tipo: String, data: Dictionary) -> void:
	for r in Relacoes.reacoes(tipo):
		var sentiu: Array = []
		for id in _quem_sente(r, data):
			var s := state(id)
			var feitas: Dictionary = s.flags.get("reacoes", {})
			if feitas.has(r.marca) and (r.cada == "vida" or int(feitas[r.marca]) == day_number()) \
					or not DialogueRules.check(r.quando, data.merged(_ato(def_of(id), s, data))):
				continue
			feitas[r.marca] = day_number()
			s.flags["reacoes"] = feitas
			s.relation_to_player += int(r.valor)
			commit(s)
			sentiu.append(id)
			var n = npcs.get(id)
			if is_instance_valid(n):
				n.reage(str(r.get("gesto", "")), player.global_position)
		if sentiu.is_empty():
			continue
		if r.has("diz"):
			Caption.say(str(r.diz))
		if r.has("fala"):
			_alguem_diz(sentiu, r.fala)
		if r.get("aviso", false):
			rua.gasta_aviso()
		if r.vale == "povo":
			_noticia_do_povo(r, sentiu)

# Dos que sentiram, o mais perto diz
func _alguem_diz(ids: Array, falas: Array) -> void:
	var perto: VillagerNpc = null
	for id in ids:
		var n: VillagerNpc = npcs.get(id)
		if is_instance_valid(n) and (perto == null or n.global_position.distance_to(player.global_position) < perto.global_position.distance_to(player.global_position)):
			perto = n
	if perto:
		perto.say(fala(perto, falas.pick_random()), 4.0)

func _quem_sente(r: Dictionary, data: Dictionary) -> Array:
	var serve := func(d: NpcDef) -> bool:
		return d != null and Relacoes.forasteiro(d) and (r.povo == Relacoes.canon(d.species) if r.has("povo") else r.chave in Relacoes.temperamento(d.species).destrava)
	var out: Array = [str(data.npc)] if data.has("npc") and serve.call(def_of(str(data.npc))) else []
	if data.has("npc") and (r.vale == "pessoa" or out.is_empty()):
		return out
	var p: Vector2 = player.global_position
	for id in npcs:
		var n: VillagerNpc = npcs[id]
		if is_instance_valid(n) and not id in out and serve.call(def_of(id)) and n.visible and not n.inside and is_awake(n) \
				and (n.global_position.distance_to(p) < r.ouve if r.has("ouve") else sees(n, p, WorldMemory.WITNESS_RANGE)):
			out.append(id)
	return out

# O que as condições de uma reação podem olhar, além do que veio no gatilho
func _ato(d: NpcDef, s: NpcState, data: Dictionary) -> Dictionary:
	var p: Vector2 = player.global_position
	var n = npcs.get(d.id)
	var freg: Dictionary = s.flags.get("fregues", {})
	return {"talk_days": s.talk_days, "role": d.role, "phase": phase_tag(hour()), "threat_nearby": _threat_near(p),
		"em_vila": village_at(p) == d.village, "afeicao": Relacoes.afeicao(self, d), "perto": n.global_position.distance_to(p) if is_instance_valid(n) else 0.0,
		"comida": ItemConfig.tipo(data.get("item", 0)) in ShopConfig.FOOD, "fregues": int(freg.get("dias", 0)), "compras_hoje": int(freg.get("hoje", 0))}

# Uma notícia por dia de cada coisa, em cada vila
func _noticia_do_povo(r: Dictionary, sentiu: Array) -> void:
	var d := def_of(sentiu[0])
	var tipo := "agradou" if r.tipo == "conquista" else "ofendeu"
	var dados := {"povo": Relacoes.canon(d.species), "valor": int(r.valor), "marca": r.marca, "village": d.village}
	if not GameData.world_log.any(func(ev): return ev.type == tipo and int(ev.day) == day_number() and ev.data == dados):
		record_event(tipo, dados, player.global_position, sentiu)

# Presente aceito: conta para quem viu e vale passe livre na vila até o fim do dia
func da_presente(data: Dictionary, onde: Vector2) -> void:
	rua.passe(str(data.village))
	record_event("presente", data, onde, [data.npc] if data.has("npc") else [])

func is_awake(n: VillagerNpc) -> bool:
	return n.state.alive and n.state.health > 0.0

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
	var evs := WorldMemory.known(d, abs_hour())
	var types: Array = []
	var saw: Array = []
	var kills := 0
	var heard_name := false
	for ev in evs:
		var t := str(ev.type)
		if not WorldMemory.by_player(ev):      # acontecimento da vila: entra pelo nome dele ("harvest_good")
			t = str(ev.data.get("event", ""))
			if t == "" or WorldMemory.is_significant(t):
				continue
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

# Feitos do jogador que o NPC sabe, do mais novo ao mais velho, menos o nome dito
# e o que foi com ele mesmo (isso é lembrança dele: NpcState.memory)
func _deeds(npc: VillagerNpc, skip_remarked := false, with := "") -> Array:
	var said := _remarked(npc)
	var out: Array = []
	for ev in WorldMemory.known(npc.def, abs_hour()):
		var t := str(ev.type)
		if t == "introduced" or str(ev.data.get("npc", "")) == npc.def.id or WorldMemory.papel(ev, npc.def.id) != "":
			continue
		if not WorldMemory.about_player(ev) or with != "" and not ev.data.has(with):
			continue
		if skip_remarked and said.has(str(int(ev.n))):
			continue
		# só desconfia quem não sabe a verdade
		if ev.data.has("suspect") and WorldMemory.known(npc.def, abs_hour(), "npc_dead").any(func(e): return e.data.npc == ev.data.npc):
			continue
		out.append(ev)
	return out

# Fatos que este NPC já comentou: número do fato (texto) -> dia. Chave em texto
# porque o save devolve número com vírgula.
func _remarked(npc: VillagerNpc) -> Dictionary:
	var r = npc.state.flags.get("remarked", {})
	if r is Array:      # save antigo: só a lista dos números
		var d := {}
		for n in r:
			d[str(int(n))] = day_number()
		r = d
	npc.state.flags["remarked"] = r
	return r

func _mem_reps(npc: VillagerNpc, ev := {}) -> Dictionary:
	if ev.is_empty():
		var l := _deeds(npc, false, "enemy")
		if l.is_empty():
			return {"{mem_enemy}": "", "{mem_place}": "", "{mem_when}": ""}
		ev = l[0]
	var who := def_of(str(ev.data.get("npc", "")))
	return {
		"{mem_name}": who.display_name if who else "",
		"{mem_enemy}": EnemyConfig.display_name(str(ev.data.get("enemy", ""))) if ev.data.has("enemy") else "",
		"{mem_place}": WorldMemory.place_name(str(ev.place)),
		"{mem_when}": WorldMemory.when_text(int(ev.day), day_number()),
	}

# Ao abrir a conversa: o NPC comenta algo que ficou sabendo (uma vez por fato).
# Usa o banco (intent "deed_remark"), só com fala daquele tipo de fato; senão,
# uma frase simples montada aqui.
func memory_remark(npc: VillagerNpc) -> String:
	var ctx := context(npc)
	if str(ctx.get("relation", "")) == "rival":
		return ""
	var text := ""
	for ev in _deeds(npc, true):
		text = _deed_text(npc, ctx, ev)
		if text != "":
			_remarked(npc)[str(int(ev.n))] = day_number()
			break
	if text == "" and bool(ctx.heard_player_name) and not bool(npc.state.flags.get("heard_name_said", false)):
		npc.state.flags["heard_name_said"] = true
		var e2 := pick_line("heard_of_player", ctx, [], npc)
		text = str(e2.get("text", "")) if not e2.is_empty() else "Você é {player}, não é? Já falaram de você por aqui."
	return fill(npc, text)

# Crime de outra vila só se comenta com fala que diz de onde veio (tag deed_fora)
func _deed_must(ctx: Dictionary, must: Array) -> Array:
	return must + ["!deed_fora"] if ctx.deed_fora else must

# Como este NPC diz um feito ("" = não tem fala para ele)
func _deed_text(npc: VillagerNpc, ctx: Dictionary, ev: Dictionary) -> String:
	var t := str(ev.type)
	var saw: bool = npc.def.id in ev.get("w", []) and not ev.data.has("suspect")
	ctx["deed"] = t
	ctx["deed_seen"] = saw
	ctx["deed_meu_povo"] = str(ev.data.get("povo", "")) == ctx.do_povo
	ctx["deed_fora"] = WorldMemory.foreign_crime(npc.def, ev)
	ctx["mem"] = "other"
	var reps := _mem_reps(npc, ev)
	var whole := func(x: Dictionary) -> bool:      # nada de fala com buraco no lugar do nome
		return reps.keys().all(func(k): return reps[k] != "" or not str(x.get("text", "")).contains(k))
	var e: Dictionary = flow.lacos.feito(npc, ev, saw, reps)      # foi com a gente dele, ou ela que contou
	dito = e
	if e.is_empty():
		e = pick_line("deed_remark", ctx, _deed_must(ctx, ["!deed"]), npc, whole)
	if e.is_empty():
		e = pick_line("lembranca", ctx, _deed_must(ctx, ["!mem", "!deed"]), npc, whole)
	if e.is_empty() and t in ["kill", "boss_kill"] and saw and not bool(ctx.seer):
		e = pick_line("react_player_combat", ctx, [], npc)
	var text := str(e.get("text", ""))
	for k in reps:
		text = text.replace(k, str(reps[k]))
	return text

# De quem este NPC está de luto: alguém da casa ou com laço, e ele já soube
const GRIEF_DAYS := 15
func grief(npc: VillagerNpc) -> NpcDef:
	for ev in WorldMemory.known(npc.def, abs_hour()):
		var id := WorldMemory.who_died(ev)
		if id == "" or id == npc.def.id or abs_hour() - WorldMemory.hour_of(ev) > GRIEF_DAYS * 24.0:
			continue
		var d := def_of(id)
		if d and not is_alive(id) and (WorldMemory.bound(npc.def.id, id) or d.building != "" and d.building == npc.def.building):
			return d
	return null

# O NPC retoma algo que viveu com o jogador, uma vez cada: ajuda, roubo, golpe,
# promessa, o que o jogador respondeu. Vem antes do que ele só ouviu dizer.
func personal_remark(npc: VillagerNpc) -> String:
	var lost := grief(npc)
	if lost and str(npc.state.flags.get("mourned", "")) != lost.id:
		npc.state.flags["mourned"] = lost.id
		commit(npc.state)
		var perda: Dictionary = flow.lacos.perda(npc, lost)
		if not perda.is_empty():
			dito = perda
			return fill(npc, perda.text)
		return fill(npc, str(pick_line("lembranca", context(npc).merged({"mem": "loss"}, true), ["!mem"], npc).get("text", "")), lost)
	var m := lembranca_de(npc)
	if m.is_empty():
		return ""
	var ctx := context(npc)
	ctx["mem"] = "self"
	ctx["deed"] = str(m.type)
	ctx["papel"] = str(m.get("papel", ""))
	# o que mudou desde então; a fala mais precisa primeiro
	var mais: Array = []
	if _quitou(npc, m):
		ctx["acerto"] = true
		mais.append("!acerto")
		if npc.state.memory.any(func(x): return x.type == "surrender" and int(x.day) == int(m.day)) and str(m.type) != "surrender":
			ctx["escoltei"] = true
			mais.append("!escoltei")
	var e := {}
	while e.is_empty():
		e = pick_line("lembranca", ctx, ["!mem", "!deed"] + mais, npc, func(x): return m.has("item") or not str(x.text).contains("{mem_item}"))
		if mais.is_empty():
			break
		mais.pop_back()
	lembrada = [str(m.type)] + (["judged"] if ctx.has("acerto") else [])
	m["said"] = day_number()
	# o resto do mesmo episódio fica dito junto
	var caso := str(WorldMemory.rule({"type": m.type, "data": m}).get("caso", ""))
	for x in npc.state.memory:
		if caso != "" and int(x.day) == int(m.day) and str(WorldMemory.rule({"type": x.type, "data": x}).get("caso", "")) == caso:
			x["said"] = day_number()
	commit(npc.state)
	return fill(npc, str(e.get("text", "")).replace("{mem_when}", WorldMemory.when_text(int(m.day), day_number()))
		.replace("{mem_said}", str(m.get("text", ""))).replace("{mem_item}", ItemConfig.item_name(ItemConfig.chave(m.get("item", 0), str(m.get("variacao", "")))) if m.has("item") else ""))

var lembrada: Array = []         # do que foi a última lembrança dita (as respostas olham)

# O que ele tem para retomar agora (no meio da briga ou da escolta, só o de antes)
func lembranca_de(npc: VillagerNpc) -> Dictionary:
	return npc.state.unspoken(day_number(), npc.fight_target != player and npc.escort_to == Vector2.INF)

# O jogador já respondeu por isto: julgado na vila dele, desde aquele dia
func _quitou(npc: VillagerNpc, m: Dictionary) -> bool:
	var desfechos: Array = WorldMemory.rule({"type": "judged", "data": {}}).quita
	return GameData.world_log.any(func(ev): return ev.type == "judged" and ev.data.get("village", "") == npc.def.village \
		and int(ev.day) >= int(m.day) and ev.data.get("outcome", "") in desfechos)

# ─── Falas de situação (bancos ligados pelo código) ──────────────────────────
# combat_bark/boss_line: monstros; panic_flee, suspicious_sound, confront,
# world_reaction, species_flavor: falas soltas na vila; player_low_health,
# react_player_combat/explore, ask_for_help: abertura da conversa;
# task_complete: missão concluída; merchant_buy/sell: troca com mercador.

var dito := {}                   # a última fala tirada de um banco (o fio da conversa lê o tipo dela)

# Fala do banco que serve ao contexto. "!chave" = a fala TEM que ter essa tag.
func pick_line(intent: String, ctx: Dictionary, must: Array = [], npc: VillagerNpc = null, extra: Callable = Callable()) -> Dictionary:
	var accept := func(e: Dictionary) -> bool:
		return must.all(func(k): return e.get("tags", {}).has(str(k).trim_prefix("!"))) \
			and (not extra.is_valid() or extra.call(e)) and _fits(e, ctx)
	var e := _bank().pick_fresh(intent, ctx, _avoid(npc), accept)
	dito = e
	if not e.is_empty() and npc:
		_said(npc, str(e.get("id", "")))
	return e

const ENEMY_BARK_GAP := 3500     # ms entre falas do mesmo monstro

func enemy_bark(enemy: Node2D, kind: String) -> void:
	if not is_instance_valid(enemy):
		return
	var now := Time.get_ticks_msec()
	var voz: Object = enemy.bando if enemy.get("bando") else enemy      # um bando fala um de cada vez
	if kind != "die" and now - int(voz.get_meta("bark_t", -99999)) < ENEMY_BARK_GAP:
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
		e = pick_line("boss_line", {"speaker": "boss_generic", "phase_kind": pk}, [])
	else:
		e = pick_line("combat_bark", ctx, ["!speaker", "!bark"])
	var text := str(e.get("text", ""))
	if text == "":
		return
	voz.set_meta("bark_t", now)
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
			and not street_deed(npc).is_empty():
		return deed_line(npc)
	else:
		var ev := str(_village_event(npc).get("tag", ""))
		var rb := {} if ctx.rep == "neutral" or randf() > 0.25 else pick_line("rep_bark", ctx, ["!rep"], npc)
		if not rb.is_empty():
			e = rb
		elif ev != "" and randf() < 0.35:
			return event_line(npc, ctx)
		elif ctx.village_food != "normal" and randf() < 0.2:
			e = {"text": FOOD_PT[ctx.village_food].pick_random()}
	return fill(npc, str(e.get("text", "")))

const FOOD_PT := {
	"hunger": ["Tá faltando comida na vila...", "Pão está pela hora da morte.", "Se tiver trigo, o mercador paga bem."],
	"plenty": ["Celeiro cheio este ano!", "Comida não falta, graças aos deuses.", "Trigo sobrando: ninguém paga caro."],
}

# ─── O NPC comenta o que sabe do jogador, ao passar perto ────────────────────
# Uma vez por dia por NPC. Escolhe o que pesa mais e ainda está fresco; o que já
# disse (aqui ou na conversa) só volta depois de `volta` dias, se ainda lembrar.
func street_deed(npc: VillagerNpc) -> Dictionary:
	var said := _remarked(npc)
	var best := {}
	var top := 0.0
	for ev in _deeds(npc):
		if day_number() - int(said.get(str(int(ev.n)), -999)) < int(WorldMemory.rules().volta):
			continue
		var w := float(WorldMemory.rule(ev).peso) * WorldMemory.freshness(ev, abs_hour())
		if w > top:
			top = w
			best = ev
	return best

func deed_line(npc: VillagerNpc) -> String:
	var ev := street_deed(npc)
	if ev.is_empty():
		return ""
	var ctx := context(npc)
	ctx["mem"] = "street"
	ctx["deed"] = str(ev.type)
	ctx["deed_fora"] = WorldMemory.foreign_crime(npc.def, ev)
	var e: Dictionary = flow.lacos.feito(npc, ev, npc.def.id in ev.get("w", []), _mem_reps(npc, ev))
	if e.is_empty():
		e = pick_line("lembranca", ctx, _deed_must(ctx, ["!mem", "!deed"]), npc)
	var text := str(e.get("text", "")) if not e.is_empty() else _deed_text(npc, ctx, ev)
	if text == "":
		return ""
	if not ctx.deed_fora and not WorldMemory.town_of(ev) in ["", npc.def.village]:
		text = "Até aqui chegou a notícia. " + text
	_remarked(npc)[str(int(ev.n))] = day_number()
	npc.state.flags["deed_day"] = day_number()
	commit(npc.state)
	return fill(npc, text)

func _threat_within(p: Vector2, r: float) -> bool:
	for en in get_tree().get_nodes_in_group("enemies"):
		if is_instance_valid(en) and en.ameaca() and en.global_position.distance_to(p) < r:
			return true
	return false

# O NPC comenta o que houve na vila: só acontecimento de verdade, com o nome de
# quem estava nele
func event_line(npc: VillagerNpc, ctx: Dictionary) -> String:
	var ev := _village_event(npc)
	if ev.is_empty():
		return ""
	ctx["event"] = ev.tag
	ctx["event_recent"] = ev.tag
	var about: NpcDef = def_of(str(ev.about))
	var e := pick_line("world_reaction", ctx, ["!event"], npc, func(x):
		var t := str(x.get("text", ""))
		return about != null or not t.contains("{about_"))
	if e.is_empty():
		e = pick_line("lembranca", ctx.merged({"mem": "village", "deed": ev.tag}, true), ["!mem", "!deed"], npc)
	return fill(npc, str(e.get("text", "")), about)

# Acontecimento recente na vila deste NPC, pela matriz: {tag, about (id)} ou {}
func _village_event(npc: VillagerNpc) -> Dictionary:
	var today := day_number()
	var v := _village(npc.def.village)
	var center: Vector2 = v.get("center", npc.global_position)
	for ev in WorldMemory.known(npc.def, abs_hour()):
		var t := str(ev.type)
		var at := Vector2(float(ev.pos[0]), float(ev.pos[1]))
		if t == "world_event" and str(ev.place) == npc.def.village:
			return {"tag": str(ev.data.get("tag", ev.data.get("event", ""))), "about": ev.data.get("actor", "")}
		var dead := WorldMemory.who_died(ev)
		if dead != "" and WorldMemory.town_of(ev) == npc.def.village:
			return {"tag": "npc_died", "about": dead}
		if t == "kill" and at.distance_to(center) < 1600.0:
			return {"tag": "monster_attack", "about": ""}
		if t in ["crime_unseen", "crime_reported", "saved_npc"] and at.distance_to(center) < 1600.0 \
				and WorldMemory.papel(ev, npc.def.id) == "":
			return {"tag": t, "about": ev.data.get("npc", "")}
	return {}

# Missão concluída: o NPC da missão agradece; vira notícia que corre o mundo
func on_task_complete(npc: VillagerNpc, qid: String) -> void:
	# favor fica na vila de quem pediu; o resto corre o mundo
	var dono: NpcDef = def_of(str(Favores.feito(qid).get("npc", ""))) if QuestDB.get_quest(qid).has("chegada") else null
	if dono:
		record_event("quest_done", {"quest": qid, "npc": dono.id, "event": "favor"}, villages[dono.village].center, [dono.id], true)
		add_rep(dono.village, "quest_done")
	else:
		record_event("quest_done", {"quest": qid, "npc": npc.def.id if npc else ""}, player.global_position,
			[npc.def.id] if npc else [])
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

# ─── Comércio (toda profissão com banca: ShopConfig) ─────────────────────────
var shop: ShopPanel

# compatível com o teste da fome/fartura
static func sell_price(item: int, vid: String) -> int:
	return ShopConfig.sell_price(item, vid)

func _add_code_topics(t: DialogueTopics) -> void:
	var defs := [
		{"id": "trade", "label": "Vamos negociar.", "say": "Vamos negociar.", "priority": 88, "repeatable": true, "service": true,
			"requires": {"role": ShopConfig.SHOPS.keys()},
			"replies": [
				{"when": {"no_stock": true}, "text": ["Me roubaram o estoque. Volta daqui a uns dias.", "Não tenho nada: levaram tudo da banca."],
					"effects": {"trade": "open"}},
				{"text": ["Dá uma olhada.", "Vê o que te serve.", "Pode escolher."], "effects": {"trade": "open"}}]},
	]
	for d in defs:
		if not t.topics.has(d.id):
			t.topics[d.id] = d
			t._order.append(d.id)
	Carroca.topicos(t)

# estoque do dia do NPC: repõe ao virar o dia; roubo na vila zera
func shop_stock(npc: VillagerNpc) -> Dictionary:
	var s := npc.state
	var today := day_number()
	var cur = s.flags.get("shop")
	if not cur is Dictionary or int(cur.get("day", -1)) != today:
		cur = {"day": today, "stock": ShopConfig.of(npc.def).get("sells", {}).duplicate()}
		s.flags["shop"] = cur
	if WorldDirector.no_stock(npc.def.village, today):
		return {}
	var out := {}
	for id in cur.stock:
		if int(cur.stock[id]) > 0:
			out[int(id)] = int(cur.stock[id])
	return out

# o que da mochila o NPC compra
func shop_wants(npc: VillagerNpc) -> Dictionary:
	var out := {}
	var lista: Array = ShopConfig.of(npc.def).get("buys", [])
	var banca := ShopConfig.banca(npc.def)
	for id in lista + ItemConfig.ITEMS.keys().filter(func(i): return not i in lista):
		for k in ItemConfig.chaves(id):     # cada variação é uma linha: vender é escolher qual
			var n := int(player.call("item_count", k))
			if n > 0 and ShopConfig.como_ve(banca, k) != null:
				out[k] = n
	return out

func shop_buy(npc: VillagerNpc, id: int) -> bool:
	var vid: String = npc.def.village
	var price := Relacoes.preco(self, npc.def, id, true)
	if int(shop_stock(npc).get(id, 0)) <= 0 or player.money < price:
		return false
	player.money -= price
	var st: Dictionary = npc.state.flags.shop.stock
	st[id] = int(st.get(id, st.get(str(id), 0))) - 1
	player.call("collect_item", id, 1)
	_shop_customer(npc)
	PlayerLog.add("buy", {"village": vid, "npc": npc.def.id, "item": id}, 1)
	return true

func shop_sell(npc: VillagerNpc, chave: Variant) -> bool:
	var vid: String = npc.def.village
	var id := ItemConfig.tipo(chave)
	if ShopConfig.como_ve(ShopConfig.banca(npc.def), chave) == null or not player.remove_item(chave, 1):
		return false
	player.money += Relacoes.preco(self, npc.def, chave, false)
	PlayerLog.add("sell", ItemConfig.registro(chave).merged({"village": vid, "npc": npc.def.id}), 1)
	# comida vendida enche a despensa da vila (3 = +1); na fome conta como ajuda
	if id in ShopConfig.FOOD and GameData.village_sim.has(vid):
		var vs: Dictionary = GameData.village_sim[vid]
		vs["food_sold"] = int(vs.get("food_sold", 0)) + 1
		if int(vs.food_sold) % 3 == 0:
			vs.food = clampi(int(vs.get("food", 0)) + 1, -WorldDirector.FOOD_MAX, WorldDirector.FOOD_MAX)
		if WorldDirector.food_state(vid) == "hunger":
			PlayerLog.add("fed_village", {"village": vid}, 1)
			record_event("fed_village", {"village": vid, "qty": 1}, player.global_position)
	_shop_customer(npc)
	return true

# freguês: uma vez por dia, a relação sobe um pouco
func _shop_customer(npc: VillagerNpc) -> void:
	var today := day_number()
	var freg: Dictionary = npc.state.flags.get("fregues", {"dias": 0, "dia": -1, "hoje": 0})
	if int(freg.dia) != today:
		freg = {"dias": int(freg.dias) + 1, "dia": today, "hoje": 0}
	freg.hoje = int(freg.hoje) + 1
	npc.state.flags["fregues"] = freg
	if int(npc.state.flags.get("customer_day", -1)) != today:
		npc.state.flags["customer_day"] = today
		npc.state.relation_to_player += 1
	commit(npc.state)

func _open_shop(npc: VillagerNpc) -> void:
	if shop == null:
		shop = ShopPanel.new()
		world.add_child(shop)
	dialogue.close()
	shop.open(self, npc)
