extends ColorRect
class_name PointHints
# Guia discreto: perto de um ponto de interesse ainda não achado, uma mancha da
# cor dele aparece na borda da tela, na direção em que ele está. Fica mais forte
# de perto, some quando o ponto entra na tela e não volta depois de achado.
# Tipos ligados, cores, alcances e pontos: data/world/guia.json. Um interior com alcance -1
# guia desde a entrada (a mina).
#
# Registro: chegar no ponto grava "found_point" no PlayerLog (tag permanente
# "found_point:<id>" e "ponto:<tipo>"), que as falas podem consultar. Nada vai
# para a WorldMemory: ninguém viu o jogador achar.

const DATA := "res://data/world/guia.json"
const SHADER := preload("res://ui/shaders/point_hints.gdshader")
const MAX_SPOTS := 4          # igual ao shader
const REFRESH := 0.4          # segundos entre buscas de pontos por perto
const FADE := 1.6             # quanto a força muda por segundo
const RADIUS := Vector2(150, 230)   # raio da mancha em px: longe, perto
const FAR := 1600.0           # sem limite de alcance: distância em que a força é a mínima
const EDGE := 60.0            # px da borda em que a mancha some ao ponto entrar na tela

static var _cfg: Dictionary

var world: Node2D
var player: Player
var _near: Array = []         # pontos ativos, do mais perto para o mais longe
var _shown := {}              # id -> {"pos", "kind", "a"}
var _wait := 0.0

static func cfg() -> Dictionary:
	if _cfg.is_empty():
		_cfg = JSON.parse_string(FileAccess.get_file_as_string(DATA))
	return _cfg

static func found(id: String) -> bool:
	return PlayerLog.has_tag("found_point:" + id)

func setup(w: Node2D, p: Player) -> void:
	world = w
	player = p
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	material = ShaderMaterial.new()
	material.shader = SHADER

# Todos os pontos do lugar onde o jogador está: {"id", "kind", "pos"}
func points() -> Array:
	var out: Array = []
	var inside: Interior = world.interior
	if inside:
		for q in cfg().dentro.get(str(inside.building.get("id", "")), []):
			out.append({"id": q.id, "kind": q.kind, "pos": inside.spot_pos(q.spot)})
		return out
	for q in world.streamer.data.manifest.get("points", []):
		out.append({"id": q.id, "kind": q.kind, "pos": Vector2(q.x, q.y)})
	return out

func refresh() -> void:
	_near.clear()
	var at := player.global_position
	for q in points():
		var kind: Dictionary = cfg().tipos.get(q.kind, {})
		if kind.is_empty() or not cfg().ativos.has(q.kind) or found(q.id):
			continue
		var d := at.distance_to(q.pos)
		if d <= float(cfg().achou):
			PlayerLog.add("found_point", {"id": q.id, "kind": q.kind, "tags": ["ponto:" + str(q.kind)]})
			continue
		var reach := float(kind.alcance)
		if reach < 0.0 or d < reach:
			q["d"] = d
			q["reach"] = reach
			_near.append(q)
	_near.sort_custom(func(a, b): return a.d < b.d)
	_near.resize(mini(_near.size(), mini(int(cfg().max), MAX_SPOTS)))

# Força de 0,45 a 1: cresce de perto e zera quando o ponto entra na tela
func strength(q: Dictionary, on_screen: Vector2) -> float:
	var d := player.global_position.distance_to(q.pos)
	var near := lerpf(0.45, 1.0, clampf(1.0 - d / (q.reach if q.reach > 0.0 else FAR), 0.0, 1.0))
	var r := Rect2(Vector2.ZERO, size)
	var out := on_screen.distance_to(on_screen.clamp(r.position, r.end))
	return near * clampf(out / EDGE, 0.0, 1.0)

# Onde a reta do jogador até o ponto corta a borda da tela
func edge_point(from: Vector2, to: Vector2) -> Vector2:
	var dir := to - from
	var t := 1.0
	for axis in 2:
		if dir[axis] != 0.0:
			t = minf(t, ((size[axis] if dir[axis] > 0.0 else 0.0) - from[axis]) / dir[axis])
	return from + dir * maxf(t, 0.0)

func _process(delta: float) -> void:
	if world == null or not is_instance_valid(player):
		return
	_wait -= delta
	if _wait <= 0.0:
		_wait = REFRESH
		refresh()
	var view := get_viewport().get_canvas_transform()
	var from := view * player.global_position
	var goal := {}
	for q in _near:
		var s: Dictionary = _shown.get_or_add(q.id, {"a": 0.0, "kind": q.kind})
		s["pos"] = q.pos
		goal[q.id] = strength(q, view * (q.pos as Vector2))
	var spots := PackedVector4Array()
	var tints := PackedVector4Array()
	for id in _shown.keys():
		var s: Dictionary = _shown[id]
		s.a = move_toward(s.a, goal.get(id, 0.0), delta * FADE)
		if s.a <= 0.0 and not goal.has(id):
			_shown.erase(id)
			continue
		if spots.size() == MAX_SPOTS:
			continue
		var p := edge_point(from, view * (s.pos as Vector2))
		var c := Color(str(cfg().tipos[s.kind].cor))
		spots.append(Vector4(p.x, p.y, lerpf(RADIUS.x, RADIUS.y, s.a), s.a * float(cfg().forca)))
		tints.append(Vector4(c.r, c.g, c.b, 1.0))
	visible = not spots.is_empty()
	spots.resize(MAX_SPOTS)
	tints.resize(MAX_SPOTS)
	material.set_shader_parameter("spots", spots)
	material.set_shader_parameter("tints", tints)
	material.set_shader_parameter("screen", size)
