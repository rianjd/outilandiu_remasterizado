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
#  ● Interior (setup_room): grade fixa do piso da sala menos os móveis; caminho
#    e multidão são os mesmos, sem chunks.
#  ● debug = true desenha tiles bloqueados na tela e o caminho de cada nó do
#    grupo "nav_agents" (propriedade nav_agent: NavAgent). Menu F1 › Mundo.

const T := 16.0
const WINDOW_R := 4               # janela de 9x9 chunks (288x288 tiles)
const RECENTER := 2               # chunks do centro até montar a grade nova
const BUILD_BUDGET_MS := 2.0
const LABEL_STEP := 2048          # tiles percorridos entre duas conferências do relógio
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

# O serviço de quem está em p: o da sala (interior aberto) ou o do mundo
static func em(tree: SceneTree, p: Vector2) -> NavService:
	for n: NavService in tree.get_nodes_in_group(GROUP_ROOM):
		if n.covers(p):
			return n
	return find(tree)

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

# Sala de um interior (Interior.gd): tile livre = o corpo cabe no centro dele sem
# encostar em móvel. `room` e `solids` em px do mundo. find() continua no do mundo.
const ROOM_CHUNK := 32            # 3x3 "chunks" deste lado no mínimo; sala grande (mina): metade dela
const GROUP_ROOM := "nav_rooms"

func setup_room(room: Rect2, solids: Array[Rect2]) -> void:
	remove_from_group(GROUP)
	add_to_group(GROUP_ROOM)
	var tiles := Rect2i(cell_of(room.position), Vector2i.ZERO).expand(cell_of(room.end - Vector2.ONE) + Vector2i.ONE)
	var lado := maxi(ROOM_CHUNK, ceili(maxi(tiles.size.x, tiles.size.y) / 2.0))
	_grid = Grid.new(Vector2i((Vector2(tiles.position) / lado).floor()) + Vector2i.ONE, lado, 1)
	_mark_room(tiles, 0)
	for r in solids:
		var g := r.grow(RADIUS_SMALL)       # tiles com o centro dentro dele
		var de := Vector2i((g.position / T - Vector2(0.5, 0.5)).ceil())
		_mark_room(Rect2i(de, Vector2i((g.end / T - Vector2(0.5, 0.5)).ceil()) - de).intersection(tiles), 1)
	_apply_rect(_grid, tiles)
	_grid.label_step(1 << 62)
	generation += 1

func _mark_room(tiles: Rect2i, v: int) -> void:
	for y in range(tiles.position.y, tiles.end.y):
		for x in range(tiles.position.x, tiles.end.x):
			_grid.solid[(y - _grid.region.position.y) * _grid.w + x - _grid.region.position.x] = v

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
	# Áreas conectadas (grade pequena): tile livre fora da área principal (a
	# maior) é bolsão — atrás de casa, entre muro e telhado. free_near só devolve
	# tile da área principal, então ninguém nasce nem para onde não sai.
	var area := PackedInt32Array()    # pronta: rótulo por tile (0 = bloqueado)
	var main := 0
	var areas_dirty := true
	var _lab := PackedInt32Array()    # rótulos sendo feitos aos poucos
	var _lab_i := 0
	var _lab_n := 0
	var _lab_sizes := PackedInt32Array()
	var _lab_q := PackedInt32Array()
	var _lab_head := 0                # próximo da fila de _lab_q
	var _lab_busy := false            # no meio de uma área

	func in_main(x: int, y: int) -> bool:
		if area.is_empty():
			return true                  # rótulos ainda não feitos: qualquer livre serve
		var lx := x - region.position.x
		var ly := y - region.position.y
		return area[ly * w + lx] == main

	# Rotula as áreas até `deadline` (usec); true = terminou e trocou
	func label_step(deadline: int) -> bool:
		if _lab.is_empty():
			_lab.resize(w * h)
			_lab.fill(0)
			_lab_i = 0
			_lab_n = 0
			_lab_sizes = PackedInt32Array([0])
		var total := w * h
		while _lab_i < total or _lab_busy:
			if Time.get_ticks_usec() > deadline:
				return false
			if not _lab_busy:
				var i := _lab_i
				_lab_i += 1
				if _lab[i] != 0 or solid[i] != 0:
					continue
				_lab_n += 1
				_lab_q.resize(0)
				_lab_q.append(i)
				_lab[i] = _lab_n
				_lab_head = 0
				_lab_busy = true
			# a área é percorrida em passos, para um oceano de tiles livres não parar o quadro
			var steps := 0
			while _lab_head < _lab_q.size() and steps < LABEL_STEP:
				var k := _lab_q[_lab_head]
				_lab_head += 1
				steps += 1
				var x := k % w
				if x > 0 and _lab[k - 1] == 0 and solid[k - 1] == 0:
					_lab[k - 1] = _lab_n
					_lab_q.append(k - 1)
				if x < w - 1 and _lab[k + 1] == 0 and solid[k + 1] == 0:
					_lab[k + 1] = _lab_n
					_lab_q.append(k + 1)
				if k >= w and _lab[k - w] == 0 and solid[k - w] == 0:
					_lab[k - w] = _lab_n
					_lab_q.append(k - w)
				if k + w < total and _lab[k + w] == 0 and solid[k + w] == 0:
					_lab[k + w] = _lab_n
					_lab_q.append(k + w)
			if _lab_head >= _lab_q.size():
				_lab_sizes.append(_lab_q.size())
				_lab_busy = false
		main = 0
		var best := 0
		for l in range(1, _lab_sizes.size()):
			if _lab_sizes[l] > best:
				best = _lab_sizes[l]
				main = l
		area = _lab
		_lab = PackedInt32Array()
		areas_dirty = false
		return true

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
		if not blocked(c.x, c.y, big) and in_main(c.x, c.y):
			return c
		for r in range(1, max_r + 1):
			var best := NavService.NONE
			var best_d := INF
			for dy in range(-r, r + 1):
				for dx in range(-r, r + 1):
					if maxi(absi(dx), absi(dy)) != r:
						continue
					if not blocked(c.x + dx, c.y + dy, big) and in_main(c.x + dx, c.y + dy):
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
		_grid.label_step(1 << 62)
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
		if _pending.queue.is_empty() and (not _pending.areas_dirty or _pending.label_step(t0 + budget)):
			stat_build_usec = _pending.build_usec
			_grid = _pending
			_pending = null
			generation += 1
			_trim_cache(pc)
	if _grid.queue.is_empty() and _grid.areas_dirty:
		_grid.label_step(t0 + budget)
	_build_fields()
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
# Tiles em que um corpo parado no meio encosta em r (px): a mesma conta de
# gen_continent.py (_sem_passo) para as peças que não mudam.
func cells_of(r: Rect2) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for y in range(floori((r.position.y - 11.0) / T) + 1, ceili((r.end.y - 2.0) / T)):
		for x in range(floori((r.position.x - 14.0) / T) + 1, ceili((r.end.x - 2.0) / T)):
			out.append(Vector2i(x, y))
	return out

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
	g.areas_dirty = true              # tile mudou: as áreas conectadas são refeitas aos poucos
	g._lab = PackedInt32Array()
	g._lab_busy = false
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

# ─── Corpos que andam (multidão: NavAgent) ────────────────────────────────────

var bodies: Array[NavAgent] = []

func register(a: NavAgent) -> void:
	a.nav = self
	if not bodies.has(a):
		bodies.append(a)

func unregister(a: NavAgent) -> void:
	bodies.erase(a)

# Corpos ativos até r de p (sem `except`)
func near(p: Vector2, r: float, except: NavAgent = null) -> Array[NavAgent]:
	var out: Array[NavAgent] = []
	for a in bodies:
		if a != except and a.active() and a.pos().distance_to(p) < r + a.radius:
			out.append(a)
	return out

# Corpo que ocupa o ponto (distância < r), ou null
func body_at(p: Vector2, r: float, except: NavAgent = null) -> NavAgent:
	for a in bodies:
		if a != except and a.active() and a.body != (except.ignore if except else null) \
				and a.pos().distance_to(p) < r:
			return a
	return null

# Onde um corpo pode nascer: p, ou o ponto mais perto sem parede e sem outro corpo
# em cima (anéis de um raio, até 4). Regra única de quem aparece no mundo.
func landing(p: Vector2, who: NavAgent) -> Vector2:
	var at := nearest_free(p)
	for ring in range(0, 5):
		for k in maxi(1, ring * 8):
			var q := at + Vector2.from_angle(k * TAU / maxf(1.0, ring * 8.0)) * who.radius * ring
			if walkable(q, who.large) and body_at(q, who.radius, who) == null:
				return q
	return at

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

# Grade pronta em volta deste ponto (depois de um salto do alvo ela é remontada aos poucos)
func ready_at(p: Vector2) -> bool:
	return covers(p) and _pending == null and _grid.queue.is_empty()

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

# Meia largura do corpo atravessada ao rumo a→b. `meio` = metade da pegada (NavAgent.meio);
# ZERO = a da classe (pequeno ou grande)
static func _raio(a: Vector2, b: Vector2, big: bool, meio: Vector2) -> float:
	if meio == Vector2.ZERO:
		return RADIUS_LARGE if big else RADIUS_SMALL
	var n := (b - a).orthogonal().normalized().abs()
	return maxf(n.dot(meio) - 0.5, 0.0)

# Ponto do tile por onde passa o meio do corpo: o centro, afastado da parede do lado o que
# a pegada passa do tile. Num vão de 2 tiles, um corpo de 32 px vai pelo meio do vão.
func _ponto(g: Grid, c: Vector2i, meio: Vector2) -> Vector2:
	var sobra := (meio - Vector2(T, T) * 0.5).max(Vector2.ZERO)
	var p := center_of(c)
	if sobra.x > 0.0:
		p.x += sobra.x * (int(g.blocked(c.x - 1, c.y, false)) - int(g.blocked(c.x + 1, c.y, false)))
	if sobra.y > 0.0:
		p.y += sobra.y * (int(g.blocked(c.x, c.y - 1, false)) - int(g.blocked(c.x, c.y + 1, false)))
	return p

# Dá para ir reto de a até b com a largura do corpo
# Até onde um corpo empurrado vai: para antes de casa, pedra e água
static func empurrao(n: Node2D, nav: NavService, v: Vector2, pe: Vector2, a: NavAgent) -> Vector2:
	var de := n.global_position + pe
	if nav == null or not nav.covers(de):
		return n.global_position + v.limit_length(10.0)
	for i in range(8, 0, -1):
		if nav.clear_line(de, de + v * (i / 8.0), a.large, a.meio):
			return n.global_position + v * (i / 8.0)
	return n.global_position

# O tranco de um golpe, igual para todos: a força dele contra o peso de quem recebe
# (criaturas.json: combate.tranco). Golpe seguido dentro da janela vale menos.
static func tranco(n: Node2D, nav: NavService, dir: Vector2, forca: float, peso: float, pe: Vector2, a: NavAgent, antes := 0.0) -> void:
	if forca <= 0.0 or dir == Vector2.ZERO:
		return
	var c: Dictionary = EnemyConfig.dados().combate
	var t: Dictionary = c.tranco
	var janela: SceneTreeTimer = n.get_meta("tranco_janela") if n.has_meta("tranco_janela") else null
	var seguidos: int = int(n.get_meta("tranco_n")) + 1 if janela and janela.time_left > 0.0 else 0
	n.set_meta("tranco_n", seguidos)
	n.set_meta("tranco_janela", n.get_tree().create_timer(float(t.janela), false))
	var px := minf(forca / peso * float(c.empurrao) * pow(float(t.repete), seguidos), float(t.max))
	var velho: Tween = n.get_meta("tranco_tween") if n.has_meta("tranco_tween") else null
	if velho:
		velho.kill()      # dois ao mesmo tempo tremem
	var tw := n.create_tween().set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	n.set_meta("tranco_tween", tw)
	tw.tween_interval(antes)      # parado no impacto; depois é jogado para trás
	tw.tween_property(n, "global_position", empurrao(n, nav, dir * px, pe, a), float(t.tempo))

func clear_line(a: Vector2, b: Vector2, large := false, meio := Vector2.ZERO) -> bool:
	if _grid == null:
		return false
	var t0 := Time.get_ticks_usec()
	var ok := _grid.line_free(a, b, large, _raio(a, b, large, meio))
	_spent_usec += Time.get_ticks_usec() - t0
	return ok

func budget_left() -> bool:
	return _spent_usec < int(QUERY_BUDGET_MS * 1000.0)

# Caminho de from até to (px do mundo), sem o ponto de partida e já suavizado.
# Sem caminho completo, vai até o tile alcançável mais perto do destino.
# [] = sem grade, ou partida/destino fora dela.
#  avoid: {tile: custo} (o trecho à frente de outro NPC): custo, não bloqueio;
#  sem outra saída ainda passa por eles. Os pesos voltam logo depois.
func find_path(from: Vector2, to: Vector2, large := false, avoid := {}, meio := Vector2.ZERO) -> PackedVector2Array:
	var out := PackedVector2Array()
	var g := _grid
	if g == null:
		return out
	var old := {}
	for c: Vector2i in avoid:
		if g.region.has_point(c) and not g.blocked(c.x, c.y, false):
			old[c] = [g.small.get_point_weight_scale(c), g.large.get_point_weight_scale(c)]
			g.small.set_point_weight_scale(c, old[c][0] * float(avoid[c]))
			g.large.set_point_weight_scale(c, old[c][1] * float(avoid[c]))
	out = _find(g, from, to, large, avoid, meio)
	for c: Vector2i in old:
		g.small.set_point_weight_scale(c, old[c][0])
		g.large.set_point_weight_scale(c, old[c][1])
	return out

# Quem anda pela vila (NPC): mesma grade; fora dela vai reto até o destino
func path(from: Vector2, to: Vector2, avoid := {}, large := false, meio := Vector2.ZERO) -> PackedVector2Array:
	if not covers(from) or not covers(to):
		return PackedVector2Array([to])
	return find_path(from, to, large, avoid, meio)

func path_avoiding(from: Vector2, to: Vector2, costs: Dictionary, large := false, meio := Vector2.ZERO) -> PackedVector2Array:
	return path(from, to, costs, large, meio)

func _find(g: Grid, from: Vector2, to: Vector2, large: bool, avoid: Dictionary, meio: Vector2) -> PackedVector2Array:
	var out := PackedVector2Array()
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
		out = _smooth(g, from, ids, big, avoid, meio)
		if reached and not out.is_empty() and g.line_free(out[out.size() - 1], to, big, 0.0) \
				and walkable(to, big):
			out[out.size() - 1] = to
	_spent_usec += Time.get_ticks_usec() - t0
	return out

# A reta a→b passa por algum tile de `avoid` (o atalho não corta o trecho do outro)
func _crosses(a: Vector2, b: Vector2, avoid: Dictionary) -> bool:
	if avoid.is_empty():
		return false
	var n := int(ceil(a.distance_to(b) / 4.0))
	for k in range(1, n + 1):
		if avoid.has(cell_of(a.lerp(b, float(k) / n))):
			return true
	return false

# Linha de visão gulosa: de cada ponto, pula até o tile mais longe que se vê
func _smooth(g: Grid, from: Vector2, ids: Array[Vector2i], big: bool, avoid := {}, meio := Vector2.ZERO) -> PackedVector2Array:
	var pts := PackedVector2Array()
	var n := ids.size()
	if n <= 1:
		if n == 1 and from.distance_to(_ponto(g, ids[0], meio)) > T * 0.5:
			pts.append(_ponto(g, ids[0], meio))
		return pts
	var anchor := from
	var anchor_i := 0
	var last_ok := 0
	var k := 1
	while k < n:
		var p := _ponto(g, ids[k], meio)
		if k - anchor_i <= MAX_SKIP and g.line_free(anchor, p, big, _raio(anchor, p, big, meio)) and not _crosses(anchor, p, avoid):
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
		var q := _ponto(g, ids[last_ok], meio)
		pts.append(q)
		anchor = q
		anchor_i = last_ok
	var end := _ponto(g, ids[n - 1], meio)
	if pts.is_empty() or pts[pts.size() - 1] != end:
		pts.append(end)
	return pts

# ─── Flow field (perseguição em grupo) ────────────────────────────────────────
#
# Um mapa de distâncias por alvo (e por classe de corpo): todos os monstros que
# perseguem o mesmo alvo leem o mesmo mapa, em vez de cada um pedir um A*.
#  ● Dijkstra a partir do tile do alvo numa caixa de FIELD_R tiles em volta
#    dele, custo 10 reto / 14 diagonal, x3 colado em parede (como no A*).
#  ● Montado aos poucos (FIELD_BUDGET_MS por quadro, todos os mapas juntos)
#    com filas por custo (Dial): sem heap, cada passo é O(1).
#  ● O alvo andou FIELD_MOVED tiles, a grade trocou ou um obstáculo mudou na
#    caixa: monta outro; o antigo responde até o novo ficar pronto.
#  ● Mapa que ninguém lê há FIELD_TTL s é apagado.
#  ● flow_waypoint desce o mapa (vizinho de menor distância) por até FIELD_LOOK
#    tiles e devolve o ponto mais longe dessa descida que se vê com a largura
#    do corpo: anda reto entre as quinas, como o caminho suavizado.

const FIELD_R := 32               # caixa de 65x65 tiles em volta do alvo
const FIELD_MOVED := 2
const FIELD_TTL := 2.0
const FIELD_BUDGET_MS := 1.5
const FIELD_LOOK := 10
const FIELD_INF := 1 << 30
const _BUCKETS := 64              # > maior passo (14 * WALL_COST = 42)
const _DIRS := [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1),
	Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1)]

class Field:
	var large := false
	var grid: Grid                # grade usada na montagem
	var gen := 0                  # generation da grade naquele momento
	var src: Vector2i             # tile do alvo
	var rect: Rect2i              # tiles cobertos
	var w := 0
	var dist := PackedInt32Array()
	var buckets: Array = []       # Array[PackedInt32Array], índice = custo % _BUCKETS
	var cur := 0
	var left := 0                 # itens nas filas
	var done := false
	var usec := 0

	func _init(g: Grid, gen_: int, s: Vector2i, big: bool) -> void:
		grid = g
		gen = gen_
		src = s
		large = big
		rect = Rect2i(s - Vector2i(NavService.FIELD_R, NavService.FIELD_R),
			Vector2i.ONE * (2 * NavService.FIELD_R + 1))
		w = rect.size.x
		dist.resize(w * rect.size.y)
		dist.fill(NavService.FIELD_INF)
		for i in NavService._BUCKETS:
			buckets.append(PackedInt32Array())
		var i0 := _idx(s)
		dist[i0] = 0
		buckets[0].append(i0)
		left = 1

	func _idx(c: Vector2i) -> int:
		return (c.y - rect.position.y) * w + (c.x - rect.position.x)

	func value(c: Vector2i) -> int:
		if not rect.has_point(c):
			return NavService.FIELD_INF
		return dist[_idx(c)]

	# Avança a montagem até `deadline` (usec); true = terminou
	func step(deadline: int) -> bool:
		var g := grid
		var big := large
		var rx := rect.position.x
		var ry := rect.position.y
		var h := rect.size.y
		var n := 0
		while left > 0:
			n += 1
			if (n & 63) == 0 and Time.get_ticks_usec() >= deadline:
				return false
			var b: PackedInt32Array = buckets[cur % NavService._BUCKETS]
			if b.is_empty():
				cur += 1
				continue
			var i := b[b.size() - 1]
			b.resize(b.size() - 1)
			buckets[cur % NavService._BUCKETS] = b
			left -= 1
			if dist[i] != cur:
				continue              # já saiu da fila com custo menor
			var lx := i % w
			var ly := i / w
			var x := lx + rx
			var y := ly + ry
			for k in 8:
				var d: Vector2i = NavService._DIRS[k]
				var nlx := lx + d.x
				var nly := ly + d.y
				if nlx < 0 or nly < 0 or nlx >= w or nly >= h:
					continue
				var nx := x + d.x
				var ny := y + d.y
				if g.blocked(nx, ny, big):
					continue
				var step_cost := 10
				if k >= 4:
					if g.blocked(x + d.x, y, big) or g.blocked(x, y + d.y, big):
						continue      # diagonal só sem quina no meio
					step_cost = 14
				if g.blocked(nx - 1, ny, false) or g.blocked(nx + 1, ny, false) \
						or g.blocked(nx, ny - 1, false) or g.blocked(nx, ny + 1, false):
					step_cost = int(step_cost * NavService.WALL_COST)
				var nd := cur + step_cost
				var j := nly * w + nlx
				if nd < dist[j]:
					dist[j] = nd
					var q: PackedInt32Array = buckets[nd % NavService._BUCKETS]
					q.append(j)
					buckets[nd % NavService._BUCKETS] = q
					left += 1
		done = true
		buckets.clear()
		return true

class FieldSlot:
	var ready: Field              # o que responde
	var building: Field           # sendo montado
	var want: Vector2i            # tile atual do alvo
	var dirty := false            # obstáculo mudou na caixa
	var used_msec := 0

var _fields := {}                 # [key, large] -> FieldSlot
var stat_field_builds := 0
var stat_field_usec := 0          # tempo da última montagem inteira

# Pede (ou renova) o mapa do alvo `key` (ex.: instance_id do nó) em `pos`
func _slot(key: int, pos: Vector2, large: bool) -> FieldSlot:
	var id := [key, large]
	var s: FieldSlot = _fields.get(id)
	if s == null:
		s = FieldSlot.new()
		_fields[id] = s
	s.want = cell_of(pos)
	s.used_msec = Time.get_ticks_msec()
	return s

func _build_fields() -> void:
	if _fields.is_empty() or _grid == null:
		return
	var now := Time.get_ticks_msec()
	var deadline := Time.get_ticks_usec() + int(FIELD_BUDGET_MS * 1000.0)
	for id in _fields.keys():
		var s: FieldSlot = _fields[id]
		if now - s.used_msec > int(FIELD_TTL * 1000.0):
			_fields.erase(id)
			continue
		var r := s.ready
		var stale := r == null or r.gen != generation or s.dirty \
			or _cheb(s.want - r.src) >= FIELD_MOVED
		if stale and s.building == null:
			var big: bool = id[1]
			var c := _grid.free_near(s.want, big)
			if big and c == NONE:
				c = _grid.free_near(s.want, false)
			if c == NONE:
				continue
			s.building = Field.new(_grid, generation, c, big)
			s.dirty = false
		if s.building and Time.get_ticks_usec() < deadline:
			var t0 := Time.get_ticks_usec()
			var f := s.building
			var fin := f.step(deadline)
			f.usec += Time.get_ticks_usec() - t0
			if fin:
				if f.gen == generation:
					s.ready = f
					stat_field_builds += 1
					stat_field_usec = f.usec
				s.building = null

# Monta o mapa inteiro na hora (testes)
func build_field_now(key: int, pos: Vector2, large := false) -> void:
	var s := _slot(key, pos, large)
	s.ready = null
	s.building = null
	s.dirty = true
	while true:
		_build_fields()
		if s.ready and s.building == null and _cheb(s.want - s.ready.src) < FIELD_MOVED:
			return
		if _grid == null:
			return

func _fields_touch(cell: Vector2i) -> void:
	for id in _fields:
		var s: FieldSlot = _fields[id]
		if s.ready and s.ready.rect.has_point(cell):
			s.dirty = true

# Próximo ponto para ir até o alvo `key` em target_pos pelo mapa dele.
# INF = ainda sem mapa, fora da caixa ou sem saída (quem pede usa o A*).
func flow_waypoint(key: int, pos: Vector2, target_pos: Vector2, large := false) -> Vector2:
	var s := _slot(key, target_pos, large)
	var f := s.ready
	if f == null or _grid == null or f.gen != generation:
		return Vector2.INF
	var t0 := Time.get_ticks_usec()
	var big := f.large
	var c := cell_of(pos)
	if f.value(c) >= FIELD_INF:
		c = _grid.free_near(c, big, 2)
		if c == NONE or f.value(c) >= FIELD_INF:
			_spent_usec += Time.get_ticks_usec() - t0
			return Vector2.INF
	# descida: vizinho de menor distância, sem cortar quina
	var chain: Array[Vector2i] = []
	var cur := c
	var cv := f.value(c)
	for _i in FIELD_LOOK:
		if cv == 0:
			break
		var best := cur
		var best_v := cv
		for k in 8:
			var d: Vector2i = _DIRS[k]
			var q := cur + d
			if k >= 4 and (_grid.blocked(cur.x + d.x, cur.y, big) or _grid.blocked(cur.x, cur.y + d.y, big)):
				continue
			var v := f.value(q)
			if v < best_v:
				best_v = v
				best = q
		if best == cur:
			break
		chain.append(best)
		cur = best
		cv = best_v
	var out := Vector2.INF
	if cv == 0 and _grid.line_free(pos, target_pos, big, RADIUS_LARGE if big else RADIUS_SMALL):
		out = target_pos
	else:
		var radius := RADIUS_LARGE if big else RADIUS_SMALL
		for i in range(chain.size() - 1, -1, -1):
			var p := center_of(chain[i])
			if i == 0 or _grid.line_free(pos, p, big, radius):
				out = p
				break
	_spent_usec += Time.get_ticks_usec() - t0
	return out

func field_count() -> int:
	return _fields.size()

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
