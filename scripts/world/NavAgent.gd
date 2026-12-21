extends RefCounted
class_name NavAgent
# Quem anda pelo NavService (inimigo, chefe; depois NPC). Uma instância por
# corpo. steer() devolve para onde ir agora:
#  ● alvo à vista (linha livre com a largura do corpo): vai reto, sem caminho;
#  ● senão segue o caminho do NavService, refeito quando o alvo anda
#    GOAL_MOVED px ou a cada REPATH s, e na hora se o corpo empacar;
#  ● fora da grade (ou sem orçamento e sem caminho): vai reto, como antes.

const REPATH := 0.6
const GOAL_MOVED := 24.0
const REACH := 6.0
const LOS_EVERY := 0.2
const STUCK_TIME := 0.8
const STUCK_DIST := 3.0

var large := false
var path := PackedVector2Array()
var goal := Vector2.INF
var direct := false

var _repath_left := 0.0
var _los_left := 0.0
var _stuck_left := STUCK_TIME
var _stuck_from := Vector2.INF

func _init(is_large := false) -> void:
	large = is_large

func reset() -> void:
	path = PackedVector2Array()
	goal = Vector2.INF
	direct = false
	_repath_left = 0.0
	_los_left = 0.0
	_stuck_from = Vector2.INF

# Direção normalizada de pos até target; ZERO = chegou
func steer(nav: NavService, pos: Vector2, target: Vector2, delta: float) -> Vector2:
	if pos.distance_to(target) <= REACH:
		path = PackedVector2Array()
		return Vector2.ZERO
	if nav == null or not nav.covers(pos) or not nav.covers(target):
		direct = true
		goal = target
		return pos.direction_to(target)
	_repath_left -= delta
	_los_left -= delta
	var stuck := _check_stuck(pos, delta)
	if _los_left <= 0.0 or stuck:
		_los_left = LOS_EVERY
		direct = not stuck and nav.budget_left() and nav.clear_line(pos, target, large)
		if direct:
			path = PackedVector2Array()
			goal = target
	if direct:
		goal = target
		return pos.direction_to(target)
	var moved := goal == Vector2.INF or goal.distance_to(target) > GOAL_MOVED
	if path.is_empty() or stuck or (moved and _repath_left <= 0.0) \
			or (_repath_left <= 0.0 and goal.distance_to(target) > 2.0):
		if nav.budget_left():
			path = nav.find_path(pos, target, large)
			goal = target
			_repath_left = REPATH + randf() * 0.2   # espalha os pedidos pelos quadros
			if stuck and path.size() > 1 and pos.distance_to(path[0]) < REACH * 3.0:
				path.remove_at(0)
		elif path.is_empty():
			return pos.direction_to(target)
	while not path.is_empty() and pos.distance_to(path[0]) <= REACH:
		path.remove_at(0)
	if path.is_empty():
		return pos.direction_to(target)
	return pos.direction_to(path[0])

func _check_stuck(pos: Vector2, delta: float) -> bool:
	if _stuck_from == Vector2.INF:
		_stuck_from = pos
		_stuck_left = STUCK_TIME
		return false
	_stuck_left -= delta
	if _stuck_left > 0.0:
		return false
	var stuck := pos.distance_to(_stuck_from) < STUCK_DIST
	_stuck_from = pos
	_stuck_left = STUCK_TIME
	return stuck
