extends Node2D
class_name SpellFx
# Feitiços que não são projétil (SpellConfig.kind): sopro (cone), descarga
# elétrica (zap) e feixe (beam), mais o brilho de carga na mão ("charge").
# Tudo desenhado em código e sempre em movimento; a arte definitiva vem depois.
# A origem do nó fica no chão sob a mão; `height` sobe o desenho até a mão.

var kind := "beam"
var color := Color.WHITE
var caster: Node2D
var dir := Vector2.RIGHT
var reach := 120.0
var damage := 10.0
var push := 0.0
var height := 12.0
var strength := 0.0          # carga (0..1), só no modo "charge"

const LIFE := {"cone": 0.45, "zap": 0.32, "beam": 0.5}
var _t := 0.0
var _hit_done := false
var _end := Vector2.ZERO     # ponta (relativa à mão) do raio/feixe
var _bolt: PackedVector2Array
var _bolt_t := 0.0
var _rng := RandomNumberGenerator.new()

func _ready() -> void:
	z_index = 2
	dir = dir.normalized() if dir != Vector2.ZERO else Vector2.RIGHT
	_end = dir * reach
	if kind == "zap":
		var tgt := _first_target_on_line()
		if tgt:
			_end = (tgt.global_position - Vector2(0, 10)) - (global_position - Vector2(0, height))
		_make_bolt()

func _process(delta: float) -> void:
	_t += delta
	if kind == "charge":
		queue_redraw()
		return
	if not _hit_done and _t >= 0.06:
		_hit_done = true
		_apply_hits()
	if kind == "zap":
		_bolt_t += delta
		if _bolt_t > 0.045:          # o raio treme: refaz o zigue-zague
			_bolt_t = 0.0
			_make_bolt()
	if _t >= LIFE.get(kind, 0.4):
		queue_free()
		return
	queue_redraw()

# ─── Acertos ─────────────────────────────────────────────────────────────────

func _hand() -> Vector2:
	return global_position - Vector2(0, height)

func _targets() -> Array:
	var out := []
	for n in get_tree().get_nodes_in_group("enemies"):
		if n is Enemy and not n.is_dead:
			out.append(n)
	for n in get_tree().get_nodes_in_group("npcs"):
		if n != caster and n.has_method("can_be_hit") and n.can_be_hit():
			out.append(n)
	return out

func _hit(n: Node2D, mult: float = 1.0) -> void:
	if n is Enemy:
		n.take_damage(damage * mult, caster)
	elif n.has_method("take_hit"):
		n.take_hit(damage * mult, caster)

func _center(n: Node2D) -> Vector2:
	return n.global_position - Vector2(0, 10)

func _dist_to_line(p: Vector2, a: Vector2, b: Vector2) -> float:
	return p.distance_to(Geometry2D.get_closest_point_to_segment(p, a, b))

func _first_target_on_line() -> Node2D:
	var best: Node2D = null
	var best_d := INF
	var a := _hand()
	for n in _targets():
		var c := _center(n)
		var along := (c - a).dot(dir)
		if along < 0.0 or along > reach:
			continue
		if _dist_to_line(c, a, a + dir * reach) < 16.0 and along < best_d:
			best_d = along
			best = n
	return best

func _apply_hits() -> void:
	var a := _hand()
	for n in _targets():
		var c := _center(n)
		match kind:
			"cone":
				var v := c - a
				if v.length() <= reach and absf(v.angle_to(dir)) <= deg_to_rad(38.0):
					_hit(n)
					if n is CharacterBody2D and push > 0.0:
						(n as CharacterBody2D).move_and_collide(v.normalized() * push * 0.25)
			"zap":
				if c.distance_to(a + _end) < 14.0:
					_hit(n)
					return                       # um alvo só (a corrente vem depois)
			"beam":
				if _dist_to_line(c, a, a + _end) < 11.0:
					_hit(n)

# ─── Desenho ─────────────────────────────────────────────────────────────────

func _make_bolt() -> void:
	_bolt = PackedVector2Array()
	var n := maxi(5, int(_end.length() / 10.0))
	var side := _end.orthogonal().normalized()
	for i in n + 1:
		var p := _end * (float(i) / n)
		if i > 0 and i < n:
			p += side * _rng.randf_range(-6.0, 6.0)
		_bolt.append(p)

func _draw() -> void:
	var o := Vector2(0, -height)
	var life: float = LIFE.get(kind, 0.4)
	var fade := clampf(1.0 - _t / life, 0.0, 1.0)
	match kind:
		"charge":
			_draw_charge(o)
		"cone":
			# lufadas: arcos que saem da mão e abrem em leque, com riscos de vento
			var ang := dir.angle()
			for i in 4:
				var p := fmod(_t / life * 1.6 + i * 0.25, 1.0)
				var r := 6.0 + p * reach
				var a := Color(color, (1.0 - p) * 0.75 * fade)
				draw_arc(o, r, ang - 0.6, ang + 0.6, 14, a, 2.0 - p)
			for i in 7:
				var s := float(i) / 6.0 - 0.5
				var p2 := fmod(_t / life * 2.2 + i * 0.37, 1.0)
				var d := Vector2.from_angle(ang + s * 1.1)
				var a2 := o + d * (8.0 + p2 * reach)
				draw_line(a2, a2 + d * 7.0, Color(Color.WHITE, (1.0 - p2) * 0.8 * fade), 1.0)
		"zap":
			var glow := Color(color, 0.35 * fade)
			var core := Color(Color.WHITE, fade)
			var pts := PackedVector2Array()
			for p in _bolt:
				pts.append(o + p)
			draw_polyline(pts, glow, 4.0)
			draw_polyline(pts, Color(color, fade), 2.0)
			draw_polyline(pts, core, 1.0)
			for i in range(1, pts.size() - 1, 2):     # galhos curtos
				var b := pts[i] + (pts[i] - pts[i - 1]).rotated(_rng.randf_range(-1.2, 1.2)) * 0.6
				draw_line(pts[i], b, Color(color, 0.8 * fade), 1.0)
			draw_circle(o + _end, 3.0 + 2.0 * sin(_t * 60.0), Color(color, 0.6 * fade))
		"beam":
			var grow := clampf(_t / 0.08, 0.0, 1.0)
			var end := o + _end * grow
			var w := 3.0 + 1.5 * sin(_t * 40.0)
			draw_line(o, end, Color(color, 0.35 * fade), w + 4.0)
			draw_line(o, end, Color(color, 0.9 * fade), w)
			draw_line(o, end, Color(Color.WHITE, fade), maxf(1.0, w - 2.5))
			for i in 6:                                # brilhos correndo pelo feixe
				var p := fmod(_t * 3.0 + i / 6.0, 1.0) * grow
				var q := o + _end * p + _end.orthogonal().normalized() * sin(_t * 30.0 + i) * 2.5
				draw_circle(q, 1.2, Color(Color.WHITE, 0.9 * fade))
			draw_circle(o, w * 0.9, Color(color, 0.8 * fade))

# Carga na mão: núcleo pulsando com faíscas girando, cresce com a carga
func _draw_charge(o: Vector2) -> void:
	var r := 2.5 + 3.5 * strength
	draw_circle(o, r + 2.0 + sin(_t * 18.0), Color(color, 0.3))
	draw_circle(o, r, Color(color, 0.85))
	draw_circle(o, r * 0.45, Color(Color.WHITE, 0.9))
	for i in 5:
		var a := _t * (6.0 + i) + i * TAU / 5.0
		var rr := r + 2.5 + 1.5 * sin(_t * 9.0 + i)
		draw_circle(o + Vector2.from_angle(a) * rr, 0.9, Color(Color.WHITE if i % 2 else color, 0.9))
