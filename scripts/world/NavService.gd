extends Node2D
class_name NavService
# Caminhos de todo mundo (inimigos, chefes e, depois, NPCs) numa grade única que
# acompanha os chunks do ChunkStreamer. Um nó por mundo: NavService.find(tree).
#
#  ● Grade: AStarGrid2D por tile (16 px) numa janela de (2*WINDOW_R+1)² chunks
#    centrada no jogador. Tile de chunk nunca visto = bloqueado. O terreno é
#    fixo, então a info de cada chunk fica guardada (até CACHE_MAX chunks) e a
#    janela continua certa mesmo depois de o streamer descarregar o chunk.
#  ● Duas classes de tamanho: pequeno (passa em fresta de 1 tile) e grande
#    (corpo maior que um tile: não passa em corredor de 1 tile). Tile colado
#    em parede custa WALL_COST: o caminho não raspa nas quinas.
#  ● Quando o jogador se afasta RECENTER chunks do centro, uma grade nova é
#    montada aos poucos (BUILD_BUDGET_MS por quadro) enquanto a antiga continua
#    respondendo; troca quando fica pronta. Chunk que chega é reescrito sozinho.
#  ● find_path suaviza o caminho (linha de visão com a largura do corpo): anda
#    reto entre as quinas, não em escada de tile em tile.
#  ● Consultas têm orçamento por quadro (QUERY_BUDGET_MS): quem pede caminho
#    olha budget_left() antes e, sem orçamento, tenta no próximo quadro.
#  ● Fixo vem só da info dos chunks (a mesma da colisão do mapa): o que
#    bloqueia para sempre entra no gerador (gen_continent.py), não aqui.
#  ● O que muda em jogo (árvore em pé / cortada) avisa set_obstacle(tile):
#    entra na hora nas duas grades e vale também para chunks montados depois.
#  ● debug = true desenha tiles bloqueados na tela e o caminho de cada nó do
#    grupo "nav_agents" (propriedade nav_agent: NavAgent). Menu F1 › Mundo.

const T := 16.0
const WINDOW_R := 4               # janela de 9x9 chunks (288x288 tiles)
const RECENTER := 2               # chunks do centro até montar a grade nova
const BUILD_BUDGET_MS := 2.0
const QUERY_BUDGET_MS := 2.0
const WALL_COST := 3.0
const CACHE_MAX := 400            # chunks de info guardados (1 KB cada)
const MAX_SKIP := 40              # tiles no máximo entre dois pontos suavizados
const RADIUS_SMALL := 5.0         # meia largura usada na linha de visão (px)
const RADIUS_LARGE := 8.0
const NONE := Vector2i(1 << 30, 1 << 30)
const GROUP := "nav_service"

var streamer: ChunkStreamer
var target: Node2D
var debug := false:
	set(v):
		debug = v
		queue_redraw()

var _grid: Grid                   # a que responde
var _pending: Grid                # sendo montada (jogador mudou de região)
var _cache := {}                  # Vector2i chunk -> PackedByteArray info
var _dyn := {}                    # Vector2i chunk -> {Vector2i tile: contagem} (set_obstacle)
var _cs := 32
var _spent_usec := 0
var generation := 0               # sobe a cada troca de grade

# métricas (testes)
var stat_build_usec := 0          # tempo de montar a última grade inteira
var stat_queries := 0

static func find(tree: SceneTree) -> NavService:
	return tree.get_first_node_in_group(GROUP) as NavService if tree else null

func _enter_tree() -> void:
	add_to_group(GROUP)       # já achável antes do setup (árvores dos 1ºs chunks)

func setup(s: ChunkStreamer, follow: Node2D) -> void:
	streamer = s
	target = follow
	_cs = s.data.chunk_size if s.data else 32
	z_index = 100
	for k in s.loaded_chunks():
		_cache[k] = s.chunk_info(k)
	s.chunk_loaded.connect(_on_chunk_loaded)

# ─── Grade ────────────────────────────────────────────────────────────────────

class Grid:
	var center: Vector2i          # chunk
	var region: Rect2i            # tiles
	var w: int
	var h: int
	var small := AStarGrid2D.new()
	var large := AStarGrid2D.new()
	var solid := PackedByteArray()    # 1 = bloqueado (pequeno)
	var lsolid := PackedByteArray()   # 1 = bloqueado (grande)
	var queue: Array[Vector2i] = []   # chunks a (re)escrever
	var build_usec := 0

	func _init(c: Vector2i, cs: int, r: int) -> void:
		center = c
		region = Rect2i((c - Vector2i(r, r)) * cs, Vector2i(2 * r + 1, 2 * r + 1) * cs)
		w = region.size.x
		h = region.size.y
		for a: AStarGrid2D in [small, large]:
			a.region = region
			a.cell_size = Vector2(16, 16)
			a.offset = Vector2(8, 8)
			a.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
			a.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
			a.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
			a.update()
			a.fill_solid_region(region, true)
		solid.resize(w * h)
		solid.fill(1)
		lsolid.resize(w * h)
		lsolid.fill(1)

	func has_chunk(k: Vector2i, cs: int) -> bool:
		return region.encloses(Rect2i(k * cs, Vector2i(cs, cs)))

	func blocked(x: int, y: int, big: bool) -> bool:
		var lx := x - region.position.x
		var ly := y - region.position.y
		if lx < 0 or ly < 0 or lx >= w or ly >= h:
			return true
		return (lsolid if big else solid)[ly * w + lx] != 0

	# Tile livre mais perto de c (anel por anel); NONE se não houver
	func free_near(c: Vector2i, big: bool, max_r := 8) -> Vector2i:
		if not blocked(c.x, c.y, big):
			return c
		for r in range(1, max_r + 1):
			var best := NavService.NONE
			var best_d := INF
			for dy in range(-r, r + 1):
				for dx in range(-r, r + 1):
					if maxi(absi(dx), absi(dy)) != r:
						continue
					if not blocked(c.x + dx, c.y + dy, big):
						var d := float(dx * dx + dy * dy)
						if d < best_d:
							best_d = d
							best = c + Vector2i(dx, dy)
			if best != NavService.NONE:
				return best
		return NavService.NONE

	# Segmento a→b (px) só por tiles livres (percorre cada tile tocado; na quina
	# exata confere os dois lados)
	func ray_free(a: Vector2, b: Vector2, big: bool) -> bool:
		var p0 := a / 16.0
		var p1 := b / 16.0
		var x := floori(p0.x)
		var y := floori(p0.y)
		var ex := floori(p1.x)
		var ey := floori(p1.y)
		var d := p1 - p0
		var sx := 1 if d.x > 0.0 else -1
		var sy := 1 if d.y > 0.0 else -1
		var tdx := absf(1.0 / d.x) if d.x != 0.0 else INF
		var tdy := absf(1.0 / d.y) if d.y != 0.0 else INF
		var tmx := ((x + 1 - p0.x) if d.x > 0.0 else (p0.x - x)) * tdx if d.x != 0.0 else INF
		var tmy := ((y + 1 - p0.y) if d.y > 0.0 else (p0.y - y)) * tdy if d.y != 0.0 else INF
		var left := absi(ex - x) + absi(ey - y) + 2
		while true:
			if blocked(x, y, big):
				return false
			if (x == ex and y == ey) or left <= 0:
				return true
			left -= 1
			if absf(tmx - tmy) < 1e-6:
				if blocked(x + sx, y, big) or blocked(x, y + sy, big):
					return false
				x += sx
				y += sy
				tmx += tdx
				tmy += tdy
				left -= 1
			elif tmx < tmy:
				x += sx
				tmx += tdx
			else:
				y += sy
				tmy += tdy
		return true

	# Faixa com a largura do corpo: o eixo e as duas bordas
	func line_free(a: Vector2, b: Vector2, big: bool, radius: float) -> bool:
		if not ray_free(a, b, big):
			return false
		var n := (b - a).orthogonal().normalized() * radius
		if n == Vector2.ZERO:
			return true
		return ray_free(a + n, b + n, big) and ray_free(a - n, b - n, big)

# ─── Montagem ─────────────────────────────────────────────────────────────────

func _process(_delta: float) -> void:
	_spent_usec = 0
	if streamer == null or streamer.data == null or not is_instance_valid(target):
		return
	var pc := streamer.chunk_of(target.global_position)
	if _grid == null:
		# primeira grade: inteira e na hora (ainda na tela de carregamento)
		_grid = _new_grid(pc)
		var t0 := Time.get_ticks_usec()
		while not _grid.queue.is_empty():
			_write_chunk(_grid, _grid.queue.pop_front())
		stat_build_usec = Time.get_ticks_usec() - t0
		generation += 1
	elif _pending == null and _cheb(pc - _grid.center) >= RECENTER:
		_pending = _new_grid(pc)
	var t0 := Time.get_ticks_usec()
	var budget := int(BUILD_BUDGET_MS * 1000.0)
	while not _grid.queue.is_empty() and Time.get_ticks_usec() - t0 < budget:
		_write_chunk(_grid, _grid.queue.pop_front())
	if _pending:
		var t1 := Time.get_ticks_usec()
		while not _pending.queue.is_empty() and Time.get_ticks_usec() - t0 < budget:
			_write_chunk(_pending, _pending.queue.pop_front())
		_pending.build_usec += Time.get_ticks_usec() - t1
		if _pending.queue.is_empty():
			stat_build_usec = _pending.build_usec
			_grid = _pending
			_pending = null
			generation += 1
			_trim_cache(pc)
	if debug:
		queue_redraw()

func _cheb(v: Vector2i) -> int:
	return maxi(absi(v.x), absi(v.y))

func _new_grid(pc: Vector2i) -> Grid:
	var g := Grid.new(pc, _cs, WINDOW_R)
	for dy in range(-WINDOW_R, WINDOW_R + 1):
		for dx in range(-WINDOW_R, WINDOW_R + 1):
			var k := pc + Vector2i(dx, dy)
			if _cache.has(k) or streamer.is_chunk_loaded(k):
				g.queue.append(k)
	g.queue.sort_custom(func(a, b): return (a - pc).length_squared() < (b - pc).length_squared())
	return g

func _info_of(k: Vector2i) -> PackedByteArray:
	var info := streamer.chunk_info(k)
	return info if not info.is_empty() else _cache.get(k, PackedByteArray())

func _on_chunk_loaded(k: Vector2i, _layers) -> void:
	_cache[k] = streamer.chunk_info(k)
	for g in [_grid, _pending]:
		if g and g.has_chunk(k, _cs) and not k in g.queue:
			g.queue.push_front(k)

func _trim_cache(pc: Vector2i) -> void:
	if _cache.size() <= CACHE_MAX:
		return
	for k in _cache.keys():
		if _cheb(k - pc) > WINDOW_R + 3:
			_cache.erase(k)

# Copia a info do chunk para a grade e refaz as duas classes no chunk e numa
# borda de 1 tile (os vizinhos dependem destas células)
func _write_chunk(g: Grid, k: Vector2i) -> void:
	if not g.has_chunk(k, _cs):
		return
	var info := _info_of(k)
	var cs := _cs
	var ox := k.x * cs - g.region.position.x
	var oy := k.y * cs - g.region.position.y
	var bad := WorldData.INFO_SOLID | WorldData.INFO_WATER
	var has := info.size() >= cs * cs
	for ty in cs:
		var row := (oy + ty) * g.w + ox
		var irow := ty * cs
		for tx in cs:
			var i := info[irow + tx] if has else 0
			g.solid[row + tx] = 0 if (i > 0 and (i & bad) == 0 and (i & WorldData.INFO_BIOME) > 0) else 1
	for c: Vector2i in _dyn.get(k, {}):
		g.solid[(c.y - g.region.position.y) * g.w + (c.x - g.region.position.x)] = 1
	var crect := Rect2i(k * cs, Vector2i(cs, cs))
	_apply_rect(g, crect.grow(1).intersection(g.region))

# ─── Obstáculos que mudam em jogo ─────────────────────────────────────────────

# Tile bloqueado por algo que aparece/some (tronco de árvore). Contagem: dois
# objetos no mesmo tile só liberam quando os dois saírem.
func set_obstacle(cell: Vector2i, on: bool) -> void:
	var k := Vector2i(floori(float(cell.x) / _cs), floori(float(cell.y) / _cs))
	var per: Dictionary = _dyn.get(k, {})
	var n: int = per.get(cell, 0) + (1 if on else -1)
	if n > 0:
		per[cell] = n
	else:
		per.erase(cell)
	if per.is_empty():
		_dyn.erase(k)
	else:
		_dyn[k] = per
	var blocked_now := n > 0
	for g: Grid in [_grid, _pending]:
		if g == null or not g.region.has_point(cell):
			continue
		var i := (cell.y - g.region.position.y) * g.w + (cell.x - g.region.position.x)
		if blocked_now:
			g.solid[i] = 1
		else:
			# volta ao que a info do chunk diz
			var info := _info_of(k)
			var t := cell - k * _cs
			var b := info[t.y * _cs + t.x] if info.size() >= _cs * _cs else 0
			var bad := WorldData.INFO_SOLID | WorldData.INFO_WATER
			g.solid[i] = 0 if (b > 0 and (b & bad) == 0 and (b & WorldData.INFO_BIOME) > 0) else 1
		_apply_rect(g, Rect2i(cell - Vector2i.ONE, Vector2i(3, 3)).intersection(g.region))

func _apply_rect(g: Grid, r: Rect2i) -> void:
	var w := g.w
	var h := g.h
	var s := g.solid
	for y in range(r.position.y, r.end.y):
		var ly := y - g.region.position.y
		for x in range(r.position.x, r.end.x):
			var lx := x - g.region.position.x
			var i := ly * w + lx
			var c := Vector2i(x, y)
			if s[i] != 0:
				g.lsolid[i] = 1
				g.small.set_point_solid(c, true)
				g.large.set_point_solid(c, true)
				continue
			var l := lx == 0 or s[i - 1] != 0
			var rr := lx == w - 1 or s[i + 1] != 0
			var u := ly == 0 or s[i - w] != 0
			var d := ly == h - 1 or s[i + w] != 0
			var cost := WALL_COST if (l or rr or u or d) else 1.0
			g.small.set_point_solid(c, false)
			g.small.set_point_weight_scale(c, cost)
			var lb := (l and rr) or (u and d)
			g.lsolid[i] = 1 if lb else 0
			g.large.set_point_solid(c, lb)
			if not lb:
				g.large.set_point_weight_scale(c, cost)

# ─── Consultas ────────────────────────────────────────────────────────────────

func has_grid() -> bool:
	return _grid != null

func cell_of(p: Vector2) -> Vector2i:
	return Vector2i((p / T).floor())

func center_of(c: Vector2i) -> Vector2:
	return Vector2(c) * T + Vector2(T / 2.0, T / 2.0)

# A grade cobre este ponto (fora dela, quem anda vai reto)
func covers(p: Vector2) -> bool:
	return _grid != null and _grid.region.has_point(cell_of(p))

func walkable(p: Vector2, large := false) -> bool:
	if _grid == null:
		return false
	var c := cell_of(p)
	return not _grid.blocked(c.x, c.y, large)

func nearest_free(p: Vector2, large := false) -> Vector2:
	if _grid == null:
		return p
	if walkable(p, large):
		return p
	var c := _grid.free_near(cell_of(p), large)
	return p if c == NONE else center_of(c)

# Dá para ir reto de a até b com a largura do corpo
func clear_line(a: Vector2, b: Vector2, large := false) -> bool:
	if _grid == null:
		return false
	var t0 := Time.get_ticks_usec()
	var ok := _grid.line_free(a, b, large, RADIUS_LARGE if large else RADIUS_SMALL)
	_spent_usec += Time.get_ticks_usec() - t0
	return ok

func budget_left() -> bool:
	return _spent_usec < int(QUERY_BUDGET_MS * 1000.0)

# Caminho de from até to (px do mundo), sem o ponto de partida e já suavizado.
# Sem caminho completo, vai até o tile alcançável mais perto do destino.
# [] = sem grade, ou partida/destino fora dela.
func find_path(from: Vector2, to: Vector2, large := false) -> PackedVector2Array:
	var out := PackedVector2Array()
	var g := _grid
	if g == null:
		return out
	var t0 := Time.get_ticks_usec()
	stat_queries += 1
	var big := large
	var a := g.free_near(cell_of(from), big)
	var b := g.free_near(cell_of(to), big)
	if big and (a == NONE or b == NONE):
		big = false
		a = g.free_near(cell_of(from), false)
		b = g.free_near(cell_of(to), false)
	if a == NONE or b == NONE:
		_spent_usec += Time.get_ticks_usec() - t0
		return out
	var ids := (g.large if big else g.small).get_id_path(a, b, true)
	if big and (ids.is_empty() or ids[ids.size() - 1] != b):
		# grande sem passagem: tenta a grade pequena (raspa, mas chega)
		var a2 := g.free_near(cell_of(from), false)
		var b2 := g.free_near(cell_of(to), false)
		var ids2 := g.small.get_id_path(a2, b2, true)
		if not ids2.is_empty() and ids2[ids2.size() - 1] == b2:
			ids = ids2
			b = b2
			big = false
	if not ids.is_empty():
		var reached := ids[ids.size() - 1] == b
		out = _smooth(g, from, ids, big)
		if reached and not out.is_empty() and g.line_free(out[out.size() - 1], to, big, 0.0) \
				and walkable(to, big):
			out[out.size() - 1] = to
	_spent_usec += Time.get_ticks_usec() - t0
	return out

# Linha de visão gulosa: de cada ponto, pula até o tile mais longe que se vê
func _smooth(g: Grid, from: Vector2, ids: Array[Vector2i], big: bool) -> PackedVector2Array:
	var pts := PackedVector2Array()
	var n := ids.size()
	if n <= 1:
		if n == 1 and from.distance_to(center_of(ids[0])) > T * 0.5:
			pts.append(center_of(ids[0]))
		return pts
	var radius := RADIUS_LARGE if big else RADIUS_SMALL
	var anchor := from
	var anchor_i := 0
	var last_ok := 0
	var k := 1
	while k < n:
		var p := center_of(ids[k])
		if k - anchor_i <= MAX_SKIP and g.line_free(anchor, p, big, radius):
			last_ok = k
			k += 1
			continue
		if last_ok == anchor_i:
			# nem o tile vizinho se vê com o corpo inteiro (raspa na quina): aceita
			pts.append(p)
			anchor = p
			anchor_i = k
			last_ok = k
			k += 1
			continue
		var q := center_of(ids[last_ok])
		pts.append(q)
		anchor = q
		anchor_i = last_ok
	var end := center_of(ids[n - 1])
	if pts.is_empty() or pts[pts.size() - 1] != end:
		pts.append(end)
	return pts

# ─── Debug ────────────────────────────────────────────────────────────────────

func _draw() -> void:
	if not debug or _grid == null:
		return
	var view := get_canvas_transform().affine_inverse() * get_viewport_rect()
	var c0 := cell_of(view.position)
	var c1 := cell_of(view.end)
	for y in range(c0.y, c1.y + 1):
		for x in range(c0.x, c1.x + 1):
			if _grid.blocked(x, y, false):
				draw_rect(Rect2(Vector2(x, y) * T, Vector2(T, T)), Color(1, 0.2, 0.2, 0.25))
			elif _grid.blocked(x, y, true):
				draw_rect(Rect2(Vector2(x, y) * T, Vector2(T, T)), Color(1, 0.6, 0.1, 0.15))
	for n in get_tree().get_nodes_in_group("nav_agents"):
		var ag = n.get("nav_agent")
		if ag == null or not n is Node2D:
			continue
		var start: Vector2 = (n as Node2D).global_position
		if ag.direct:
			draw_line(start, ag.goal, Color(0.3, 1, 0.3, 0.8), 1.0)
		elif not ag.path.is_empty():
			var pts := PackedVector2Array([start])
			pts.append_array(ag.path)
			draw_polyline(pts, Color(0.3, 0.8, 1, 0.9), 1.0)
			for p in ag.path:
				draw_circle(p, 2.0, Color(0.3, 0.8, 1, 0.9))
