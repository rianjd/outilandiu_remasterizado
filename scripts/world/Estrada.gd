extends RefCounted
class_name Estrada
# Quem ficou no caminho (docs/systems/RELACOES_NO_JOGO.md; números em data/world/estrada.json): às
# vezes um morador de uma das duas vilas está parado na beira da rua, com sede. Um por dia, longe das
# vilas, fora da câmera. É gente de verdade: enquanto viaja, a agenda dele (NpcManager._quest_block)
# aponta para cá, e o que o jogador fez só é contado quando ele chega em casa.
# world_flags.estrada {id, x, y, vx, vy: para onde segue, dia, ate: hora em que desiste,
#   como: "" | deu_agua | passou | seguiu, foi: já saiu da vista, chega: hora em que está em casa}

const ARQUIVO := "res://data/world/estrada.json"
const OLHA := 1.0                  # s entre duas procuras

static var _d := {}
var mgr: NpcManager
var _ruas: Array = []              # [{pts: PackedVector2Array, area: Rect2, a, b}]
var _t := 0.0
var _viu := false                  # ele viu o jogador chegar
var _tinha := false                # e viu a caneca cheia
var _antes := Vector2.INF
var _rumo := Vector2.ZERO          # para onde o jogador anda

static func dados() -> Dictionary:
	if _d.is_empty():
		_d = JSON.parse_string(FileAccess.get_file_as_string(ARQUIVO))
	return _d

func _init(m: NpcManager) -> void:
	mgr = m

func agora() -> Dictionary:
	return GameData.world_flags.get("estrada", {})

# ─── A agenda dele ───────────────────────────────────────────────────────────

func na_rua() -> Array:
	var e := agora()
	return [e.id] if e.has("como") and not e.get("foi", false) else []

func bloco(id: String) -> Dictionary:
	var e := agora()
	if e.get("id", "") != id or not e.has("como"):
		return {}
	if e.get("foi", false):
		return {"id": "estrada:foi", "from": 0, "to": 24, "away": true, "location": "away"}
	return {"id": "estrada:" + ("" if e.como == "" else "volta"), "from": 0, "to": 24, "location": "quest", "actions": ["look_around"],
		"points": [Vector2(e.x, e.y) if e.como == "" else Vector2(e.vx, e.vy)]}

func com_sede(npc: VillagerNpc) -> bool:
	return agora().get("id", "") == npc.def.id and agora().get("como", "x") == ""

# ─── O tempo passa ───────────────────────────────────────────────────────────

func tick(dt: float) -> void:
	_t += dt
	if _t < OLHA:
		return
	var passou := _t
	_t = 0.0
	_rumo = mgr.player.global_position - _antes if _antes != Vector2.INF else Vector2.ZERO
	_antes = mgr.player.global_position
	var e := agora()
	if e.has("como"):
		_espera(e)
	elif int(e.get("dia", -1)) != mgr.day_number() and randf() < passou / float(dados().viajante.media_s):
		aparece()

func _espera(e: Dictionary) -> void:
	var r: Dictionary = dados().viajante
	var n = mgr.npcs.get(e.id)
	var p: Vector2 = mgr.player.global_position
	if e.como != "":
		if not e.foi and (not is_instance_valid(n) or not n.talking and not mgr.is_on_screen(n.global_position, 40.0)):
			e.foi = true
			if is_instance_valid(n):
				n.queue_free()
				mgr.npcs.erase(e.id)
		if mgr.abs_hour() >= float(e.chega):
			_chegou(e)
		return
	if not mgr.is_alive(e.id):
		GameData.world_flags["estrada"] = {"dia": e.dia}
	elif mgr.abs_hour() > float(e.ate):
		_segue(e, "seguiu")
	elif is_instance_valid(n) and not n.talking:
		var tem: bool = mgr.player.item_count(ItemConfig.ID.CANECA_AGUA) > 0
		if not _viu and mgr.sees(n, p, float(r.ve)):
			_viu = true
			n.face_at(p)
			n.say(mgr.fala(n, mgr.flow.povos._fala(n, mgr.flow.povos.textos.sede.chama)), 3.0)
		_tinha = _tinha or _viu and tem
		if _viu and n.global_position.distance_to(p) > float(r.passou):
			_viu = false
			if _tinha:           # viu a água passar; quem não tinha não ofende
				_segue(e, "passou")

# O jogador falou com ele: deu a água, ou disse que não tem
func conversou(npc: VillagerNpc, deu: bool) -> void:
	_tinha = false
	if not deu:
		return
	mgr.player.remove_item(ItemConfig.ID.CANECA_AGUA, 1)
	mgr.player.collect_item(ItemConfig.ID.CANECA, 1)
	_da(npc.state, "deu_agua")
	PlayerLog.add("deu_agua", {"npc": npc.def.id, "village": npc.def.village})
	_segue(agora(), "deu_agua")

func _da(s: NpcState, como: String) -> void:
	var fx: Dictionary = dados().valor[como]
	s.relation_to_player += int(fx.relation)
	s.trust = clampi(s.trust + int(fx.trust), 0, 100)
	mgr.commit(s)

func _segue(e: Dictionary, como: String) -> void:
	var d := mgr.def_of(e.id)
	e.como = como
	e.chega = mgr.abs_hour() + mgr.travel_hours(Vector2(e.x, e.y), mgr.villages[d.village].center)

# Em casa ele conta: a água para quem quiser ouvir, a desfeita só para os seus
func _chegou(e: Dictionary) -> void:
	GameData.world_flags["estrada"] = {"dia": e.dia}
	var d := mgr.def_of(e.id)
	if d == null or not mgr.is_alive(e.id):
		return
	mgr.state(e.id).flags.erase("sede_dita")
	mgr.commit(mgr.state(e.id))
	if e.como == "seguiu":
		return
	var dado := {"npc": d.id, "village": d.village, "povo": Relacoes.canon(d.species)}
	if e.como == "deu_agua":
		dado["valor"] = int(dados().valor.noticia)
	else:
		_da(mgr.state(e.id), "passou")
	mgr.record_event("agua" if e.como == "deu_agua" else "passou", dado, mgr.villages[d.village].center, [d.id], true)

# ─── Onde e quem ─────────────────────────────────────────────────────────────

func _carrega() -> void:
	for r in GameData.world_manifest().roads:
		var pts := PackedVector2Array(r.pts.map(func(p): return Vector2(p[0], p[1])))
		var area := Rect2(pts[0], Vector2.ZERO)
		for p in pts:
			area = area.expand(p)
		_ruas.append({"pts": pts, "area": area.grow(200.0), "a": r.a, "b": r.b})

# Põe alguém adiante na rua em que o jogador anda. false = aqui não cabe ninguém
func aparece() -> bool:
	var p: Vector2 = mgr.player.global_position
	var r: Dictionary = dados().viajante
	var h := mgr.hour()
	if h < r.horas[0] or h > r.horas[1] or mgr.village_at(p) != "":
		return false
	if _ruas.is_empty():
		_carrega()
	for rua in _ruas:
		if not rua.area.has_point(p):
			continue
		var aqui := _perto(rua.pts, p)
		if rua.pts[aqui].distance_to(p) > 200.0:
			continue
		for lado in ([1, -1] if _rumo.dot(rua.pts[mini(aqui + 3, rua.pts.size() - 1)] - rua.pts[aqui]) >= 0.0 else [-1, 1]):
			var i := aqui
			while i > 1 and i < rua.pts.size() - 2:
				i += lado
				var longe: float = rua.pts[i].distance_to(p)
				if longe > r.a_frente[1]:
					break
				var at := _beira(rua.pts, i, float(r.beira))
				if longe >= r.a_frente[0] and at != Vector2.INF:
					return _poe(rua, i, at)
	return false

func _perto(pts: PackedVector2Array, p: Vector2) -> int:
	var out := 0
	for i in pts.size():
		if pts[i].distance_squared_to(p) < pts[out].distance_squared_to(p):
			out = i
	return out

# Ao lado da rua, em chão livre, longe das vilas e fora da tela
func _beira(pts: PackedVector2Array, i: int, passo: float) -> Vector2:
	var r: Dictionary = dados().viajante
	if mgr.is_on_screen(pts[i], 80.0) or mgr.villages.values().any(func(v): return (v.bbox as Rect2).grow(float(r.longe_vila)).has_point(pts[i])):
		return Vector2.INF
	var reto := (pts[i + 1] - pts[i - 1]).normalized().orthogonal() * passo
	for at in [pts[i] + reto, pts[i] - reto]:
		if mgr.world.is_walkable(at) and Water.depth_at(mgr, at) > 0.0:
			return at
	return Vector2.INF

func _poe(rua: Dictionary, i: int, at: Vector2) -> bool:
	var r: Dictionary = dados().viajante
	var gente: Array = (mgr.living(rua.a) + mgr.living(rua.b)).filter(func(d): return d.role in r.oficios and d.age >= 18 \
		and Relacoes.temperamento(d.species).fala in ["livre", "curta"] and not mgr.npcs.has(d.id) and not mgr.is_room_guest(d.id) \
		and not mgr.is_quest_essential(d.id) and not GameData.world_actors.has(d.id))
	if gente.is_empty():
		return false
	var d: NpcDef = gente.pick_random()
	# para casa: a ponta da rua que é a vila dele
	var fim := 0 if d.village == rua.a else int(rua.pts.size()) - 1
	var k := i
	while k != fim and rua.pts[k].distance_to(at) < r.volta:
		k += signi(fim - i)
	_viu = false
	_tinha = false
	GameData.world_flags["estrada"] = {"id": d.id, "x": at.x, "y": at.y, "vx": rua.pts[k].x, "vy": rua.pts[k].y, "dia": mgr.day_number(),
		"ate": mgr.abs_hour() + float(r.fica_h), "como": "", "foi": false, "chega": 0.0}
	return true
