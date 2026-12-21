extends RefCounted
class_name NpcNav
# Caminhos dos NPCs numa região do mapa (AStarGrid2D por tile de 16 px).
# A grade sai de World.is_walkable (colisão dos chunks + água); tile fora dos
# chunks carregados conta como bloqueado. rebuild() quando chunks mudam.

const TILE := 16.0

var astar := AStarGrid2D.new()
var region: Rect2i              # em tiles
# área conectada de cada tile (0 = bloqueado); `main` = a maior. Pontos de
# rotina que caem num bolsão (atrás de casa, entre muro e telhado) vão para o
# tile mais perto da área principal, senão o NPC nunca chega nem sai de lá.
var comp := PackedInt32Array()
var main := 0

func _init(tiles: Rect2i) -> void:
	region = tiles
	astar.region = tiles
	astar.cell_size = Vector2(TILE, TILE)
	astar.offset = Vector2(TILE / 2.0, TILE / 2.0)
	astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	astar.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.update()

func rebuild(world: Node) -> void:
	for y in range(region.position.y, region.end.y):
		for x in range(region.position.x, region.end.x):
			var c := Vector2i(x, y)
			var p := Vector2(c) * TILE + Vector2(TILE / 2.0, TILE / 2.0)
			astar.set_point_solid(c, not world.is_walkable(p))
	_label_areas()

func _label_areas() -> void:
	var w := region.size.x
	var h := region.size.y
	comp.resize(w * h)
	comp.fill(0)
	var sizes := [0]
	var queue := PackedInt32Array()
	var label := 0
	for i in w * h:
		if comp[i] != 0:
			continue
		var c := Vector2i(i % w, i / w) + region.position
		if astar.is_point_solid(c):
			comp[i] = -1
			continue
		label += 1
		var count := 0
		queue.resize(0)
		queue.append(i)
		comp[i] = label
		var head := 0
		while head < queue.size():
			var k := queue[head]
			head += 1
			count += 1
			var x := k % w
			var y := k / w
			for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				var nx: int = x + d.x
				var ny: int = y + d.y
				if nx < 0 or ny < 0 or nx >= w or ny >= h:
					continue
				var j := ny * w + nx
				if comp[j] != 0:
					continue
				if astar.is_point_solid(Vector2i(nx, ny) + region.position):
					comp[j] = -1
					continue
				comp[j] = label
				queue.append(j)
		sizes.append(count)
	main = 0
	var best := 0
	for l in range(1, sizes.size()):
		if sizes[l] > best:
			best = sizes[l]
			main = l

func _in_main(c: Vector2i) -> bool:
	if not region.has_point(c):
		return false
	if comp.is_empty():
		return not astar.is_point_solid(c)
	var q := c - region.position
	return comp[q.y * region.size.x + q.x] == main

func cell_of(p: Vector2) -> Vector2i:
	return Vector2i((p / TILE).floor())

func walkable(p: Vector2) -> bool:
	var c := cell_of(p)
	return region.has_point(c) and not astar.is_point_solid(c)

# Tile livre mais perto (anel por anel), na área principal conectada
func nearest_free(p: Vector2) -> Vector2:
	var c := cell_of(p)
	if _in_main(c):
		return p
	for r in range(1, 16):
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) != r:
					continue
				var q := c + Vector2i(dx, dy)
				if _in_main(q):
					return Vector2(q) * TILE + Vector2(TILE / 2.0, TILE / 2.0)
	return p

# Caminho que evita células (o trecho à frente de outro NPC): {célula: custo}.
# Custo, não bloqueio: sem outra saída ele ainda passa por elas. Os pesos
# voltam a 1 logo depois (a grade é da vila toda).
func path_avoiding(from: Vector2, to: Vector2, costs: Dictionary) -> PackedVector2Array:
	var changed: Array[Vector2i] = []
	for c: Vector2i in costs:
		if region.has_point(c) and not astar.is_point_solid(c):
			astar.set_point_weight_scale(c, float(costs[c]))
			changed.append(c)
	var pts := path(from, to, costs)
	for c in changed:
		astar.set_point_weight_scale(c, 1.0)
	return pts

# Pontos do caminho (px do mundo), sem o ponto de partida; [] = sem caminho.
# Suavizado: a escada de tiles do A* (reto, diagonal, reto...) vira retas,
# senão o NPC troca de direção a cada degrau.
func path(from: Vector2, to: Vector2, avoid := {}) -> PackedVector2Array:
	var a := cell_of(nearest_free(from))
	var b := cell_of(nearest_free(to))
	if not region.has_point(a) or not region.has_point(b):
		return PackedVector2Array()
	var pts := astar.get_point_path(a, b)
	if pts.size() > 0:
		pts.remove_at(0)
		pts.append(to if walkable(to) else nearest_free(to))
	return _smooth(from, pts, avoid)

# Corta pontos do meio enquanto a reta até o ponto seguinte é livre
const CLEAR_HALF := 6.0     # folga de cada lado da reta (px)
func _smooth(from: Vector2, pts: PackedVector2Array, avoid: Dictionary) -> PackedVector2Array:
	if pts.size() < 2:
		return pts
	var out := PackedVector2Array()
	var cur := from
	var i := 0
	while i < pts.size():
		var j := i
		while j + 1 < pts.size() and _clear(cur, pts[j + 1], avoid):
			j += 1
		out.append(pts[j])
		cur = pts[j]
		i = j + 1
	return out

func _clear(a: Vector2, b: Vector2, avoid: Dictionary) -> bool:
	var d := b - a
	var n := int(ceil(d.length() / 4.0))
	var side := d.normalized().orthogonal() * CLEAR_HALF
	for k in range(1, n + 1):
		var p := a.lerp(b, float(k) / n)
		if not walkable(p) or not walkable(p + side) or not walkable(p - side):
			return false
		if avoid.has(cell_of(p)):
			return false
	return true
