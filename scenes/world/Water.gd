class_name Water
extends RefCounted
# Profundidade da água (dados de tools/world/build_world.py -> water.bin): distância
# com sinal até a costa, em tiles — terra positiva, água negativa. Três níveis:
#
#   raso      0 .. DEEP   anda (mais devagar); a água sobe do tornozelo à cintura
#   fundo  DEEP .. SEA    só humanoides entram: nadam (só cabeça e ombros de fora)
#   alto mar      < SEA   ninguém entra
#
# Inimigos não entram na água. O shader do chão (shaders/ground.gdshaderinc) usa os
# mesmos limites para as cores (raso claro, fundo, alto mar escuro).

const DEEP := -3.0
const SEA := -15.0
const LAND := 1
const SHALLOW := 2
const DEEP_WATER := 3
const OPEN_SEA := 4

static func level(d: float) -> int:
	if d >= 0.0:
		return LAND
	if d >= DEEP:
		return SHALLOW
	if d >= SEA:
		return DEEP_WATER
	return OPEN_SEA

# Altura da linha d'água no corpo (px acima do pé). Contínua: o corpo afunda aos
# poucos ao entrar (pé na transição areia/água, cintura no raso, ombros no fundo).
# Frações da altura do boneco chibi (cabeça grande: a cintura fica em ~30%).
const LINE_FEET := 0.10
const LINE_WAIST := 0.30
const LINE_SWIM := 0.42      # nadando: rosto e ombros de fora

static func water_line(d: float, body_h: float, swimming: bool) -> float:
	if d >= 0.0:
		return 0.0
	if swimming:
		return body_h * LINE_SWIM
	var t := clampf(d / DEEP, 0.0, 1.0)              # 0 na costa .. 1 no limite do fundo
	if t < 0.3:
		return lerpf(1.0, body_h * LINE_FEET, t / 0.3)          # pés
	return lerpf(body_h * LINE_FEET, body_h * LINE_WAIST, (t - 0.3) / 0.7)   # até a cintura

static var _cached: WeakRef

static func streamer(from: Node) -> ChunkStreamer:
	var s: ChunkStreamer = _cached.get_ref() if _cached else null
	if s == null or not s.is_inside_tree():
		s = from.get_tree().get_first_node_in_group(ChunkStreamer.GROUP) as ChunkStreamer
		_cached = weakref(s) if s else null
	return s

static func depth_at(from: Node, pos: Vector2) -> float:
	var s := streamer(from)
	return s.water_depth(pos) if s else 1.0

# Corta a parte da velocidade que levaria `node` para onde ele não pode ir
# (allowed: Callable(d: float) -> bool). Desliza ao longo da costa.
static func limit_velocity(node: Node2D, vel: Vector2, delta: float, allowed: Callable) -> Vector2:
	if vel == Vector2.ZERO:
		return vel
	var s := streamer(node)
	if s == null:
		return vel
	var p := node.global_position
	var step := vel * maxf(delta, 1.0 / 60.0) + vel.normalized() * 3.0
	if allowed.call(s.water_depth(p + step)):
		return vel
	var vx := Vector2(vel.x, 0.0)
	var vy := Vector2(0.0, vel.y)
	var ok_x: bool = vx != Vector2.ZERO and allowed.call(s.water_depth(p + Vector2(step.x, 0.0)))
	var ok_y: bool = vy != Vector2.ZERO and allowed.call(s.water_depth(p + Vector2(0.0, step.y)))
	if ok_x and not ok_y:
		return vx
	if ok_y and not ok_x:
		return vy
	if ok_x and ok_y:
		return vx if absf(vel.x) >= absf(vel.y) else vy
	# já está num lugar proibido (teleporte, mapa mudou): deixa andar rumo à costa
	var here := s.water_depth(p)
	if not allowed.call(here) and s.water_depth(p + step) > here:
		return vel
	return Vector2.ZERO
