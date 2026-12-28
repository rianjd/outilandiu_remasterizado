extends Node2D
class_name ChunkStreamer
# Streaming do mundo em chunks (mundo do tamanho do Project Zomboid sem pesar).
#
# Os dados vêm de tools/world/build_world.py (world_data/<mapa>/). Só os
# chunks em volta do alvo (jogador ou câmera) existem como nós; memória e CPU
# ficam constantes, seja o mundo de 500x500 ou de 20000x20000 tiles.
#
#   ● chunk = 32x32 tiles (512 px). Carregados: raio LOAD_RADIUS (5x5 chunks);
#     descarregados só além de KEEP_RADIUS (histerese: andar na borda não
#     fica carregando/descarregando).
#   ● o 3x3 em volta do alvo é garantido na hora (carga síncrona, ex. depois
#     de um teleporte); o resto chega aos poucos, dentro de FRAME_BUDGET_MS por
#     quadro. Com threads (desktop) a leitura+descompressão roda no
#     WorkerThreadPool; no Web (sem threads) roda no quadro, no mesmo orçamento.
#   ● cada camada do Tiled vira um nó-raiz (layer_root(nome)); cada chunk põe
#     nele um TileMapLayer (reaproveitado de um pool) já com tile_map_data
#     pronto do disco. A colisão é um StaticBody2D por chunk, com os retângulos
#     em px que o gerador mediu do desenho de cada peça (tools/world/pegada.py).
#
# Ganchos para outros sistemas:
#   signal chunk_loaded(coord: Vector2i, layers: Dictionary)
#       layers = {nome da camada do Tiled: TileMapLayer} só com as camadas que
#       têm tiles neste chunk. Emitido depois de os nós entrarem na árvore.
#       Objetos do chunk (árvores, canteiros, Spawn, Boss...): chunk_objects(coord)
#   signal chunk_unloaded(coord: Vector2i, layers: Dictionary)
#       Emitido ANTES de liberar os nós (dá para salvar estado e soltar refs).
#       Os TileMapLayers voltam para o pool: filhos que alguém pôs neles são
#       liberados e o material é zerado.
#   layer_root(nome) -> Node2D
#       Pai de todos os TileMapLayers daquela camada. Os TileMapLayers usam
#       use_parent_material = true: um material/shader posto no layer_root
#       (ex. água ou vento) vale para todos os chunks, presentes e futuros.
#   biome_at(pos), is_walkable(pos), is_loaded(pos), cell_info(pos)
#       Consultas O(1) na grade compacta do chunk (não tocam nos TileMapLayers).

signal chunk_loaded(coord: Vector2i, layers: Dictionary)
signal chunk_unloaded(coord: Vector2i, layers: Dictionary)

const LOAD_RADIUS := 2
const KEEP_RADIUS := 3
const SYNC_RADIUS := 1
const FRAME_BUDGET_MS := 3.0
const COLLISION_LAYER := 1

var collision := true             # o fundo da tela de título não precisa de física
var use_threads := OS.has_feature("threads")
var target: Node2D
var data: WorldData
var tile_set: TileSet
var ground_material: ShaderMaterial   # chão: grama contínua, costa, praias, água (shaders/ground.gdshader)
var town_floor: TownFloor             # piso das ruas da cidade por perto

var _roots: Array[Node2D] = []
var _bodies_root: Node2D
var _chunks := {}                 # Vector2i -> {layers, body, info, objects}
var _wanted := {}                 # Vector2i -> true (dentro de LOAD_RADIUS)
var _queue: Array[Vector2i] = []  # pedidos ainda não lidos, do mais perto ao mais longe
var _tasks := {}                  # Vector2i -> id da tarefa no WorkerThreadPool
var _done := {}                   # Vector2i -> chunk decodificado (vindo das threads)
var _mutex := Mutex.new()
var _files: Array[FileAccess] = []
var _center := Vector2i(-99999, -99999)
var _pool_layers: Array[TileMapLayer] = []
var _pool_bodies: Array[StaticBody2D] = []
static var _rect_shapes := {}     # Vector2i(w, h) px -> RectangleShape2D compartilhado
var _empty := {}                  # Vector2i -> true: chunk sem nada (fora do mapa / vazio)

# métricas (bench e testes)
var stat_loaded_total := 0
var stat_apply_usec_max := 0
var stat_apply_usec_sum := 0

func setup(world_dir: String, follow: Node2D) -> bool:
	data = WorldData.open(world_dir)
	if data == null:
		return false
	target = follow
	add_to_group(GROUP)
	tile_set = data.build_tile_set()
	_files = data.open_files()
	# Ordem de desenho: o chão (e o que é plano) fica embaixo de tudo; as
	# camadas de objetos entram no y-sort junto com jogador, inimigos e árvores
	# (o World tem y_sort_enabled), cada tile pela linha do chão do seu objeto.
	y_sort_enabled = true
	for l in data.layers:
		var root := Node2D.new()
		root.name = str(l.name)
		var flat := FLAT_LAYERS.has(str(root.name)) or str(root.name) == str(data.manifest.get("ground_layer", ""))
		root.y_sort_enabled = not flat
		root.z_index = -2 if flat else 0
		root.set_meta("flat", flat)
		root.visible = bool(l.visible)
		root.modulate.a = float(l.get("opacity", 1.0))
		root.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		if str(root.name) == str(data.manifest.get("ground_layer", "")):
			# manchas suaves na grama, em coordenadas de mundo (os chunks herdam)
			ground_material = ShaderMaterial.new()
			ground_material.shader = GROUND_SHADER
			ground_material.set_shader_parameter("grass_tex", GRASS_TEX)
			ground_material.set_shader_parameter("beach_decor", BEACH_DECOR)
			ground_material.set_shader_parameter("water_fm", WATER_FM)
			ground_material.set_shader_parameter("has_water_fm", true)
			if data.has_grid("water"):
				ground_material.set_shader_parameter("water_cells", Vector2(data.water_size))
				ground_material.set_shader_parameter("water_range", Vector2(data.water_min, data.water_max))
			ground_material.set_shader_parameter("snow_tex", SNOW_TEX)
			ground_material.set_shader_parameter("road_fringe", ROAD_FRINGE)
			ground_material.set_shader_parameter("biome_atlas", BIOME_ATLAS)
			for b in ["grass", "snow", "lava", "peak", "ash"]:
				ground_material.set_shader_parameter("b_" + b, data.biome_index(b))
			for grid in GRID_PARAMS:
				if data.has_grid(grid):
					ground_material.set_shader_parameter(GRID_PARAMS[grid][0], data.grid_texture(grid))
					ground_material.set_shader_parameter(GRID_PARAMS[grid][1], true)
			BiomeAmbience.apply(ground_material, data.biomes, data.grid_image("biome") if data.has_grid("biome") else null)
			AmbientFx.register_ground(ground_material)
			town_floor = TownFloor.new(data, ground_material)
			root.material = ground_material
		add_child(root)
		_roots.append(root)
	_bodies_root = Node2D.new()
	_bodies_root.name = "Collision"
	add_child(_bodies_root)
	update_now()
	return true

func _exit_tree() -> void:
	for id in _tasks.values():
		WorkerThreadPool.wait_for_task_completion(id)
	_tasks.clear()
	if town_floor:
		town_floor.finish()

func _notification(what: int) -> void:
	# nós do pool ficam fora da árvore: liberar junto com o streamer
	if what == NOTIFICATION_PREDELETE:
		for l in _pool_layers:
			l.free()
		for b in _pool_bodies:
			b.free()
		_pool_layers.clear()
		_pool_bodies.clear()

# ─── Consultas ────────────────────────────────────────────────────────────────

func chunk_of(world_pos: Vector2) -> Vector2i:
	var px := data.chunk_px()
	return Vector2i(floori(world_pos.x / px), floori(world_pos.y / px))

func is_loaded(world_pos: Vector2) -> bool:
	return _chunks.has(chunk_of(world_pos))

func is_chunk_loaded(c: Vector2i) -> bool:
	return _chunks.has(c)

# Byte de info da célula (bioma + sólido) ou -1 se o chunk não está carregado
func cell_info(world_pos: Vector2) -> int:
	var c := chunk_of(world_pos)
	var ch = _chunks.get(c)
	if ch == null:
		return -1
	var t := Vector2i((world_pos / data.tile_size).floor()) - c * data.chunk_size
	return ch.info[t.y * data.chunk_size + t.x]

# O próprio ponto ou o meio do tile mais perto sem casa, muro ou pedra (água vale: dá para nadar)
func open_spot(world_pos: Vector2, reach := 16) -> Vector2:
	var ts := float(data.tile_size)
	var best := world_pos
	var best_d := INF if cell_info(world_pos) & WorldData.INFO_SOLID else 0.0
	for y in range(-reach, reach + 1):
		for x in range(-reach, reach + 1):
			var p := ((world_pos / ts).floor() + Vector2(x + 0.5, y + 0.5)) * ts
			var info := cell_info(p)
			if world_pos.distance_squared_to(p) < best_d and info >= 0 and not info & WorldData.INFO_SOLID:
				best_d = world_pos.distance_squared_to(p)
				best = p
	return best

func biome_at(world_pos: Vector2) -> String:
	var i := cell_info(world_pos)
	if i <= 0:
		return ""
	var b := i & WorldData.INFO_BIOME
	return data.biomes[b - 1] if b > 0 else ""

func is_walkable(world_pos: Vector2) -> bool:
	var i := cell_info(world_pos)
	return i > 0 and (i & (WorldData.INFO_SOLID | WorldData.INFO_WATER)) == 0 and (i & WorldData.INFO_BIOME) > 0

# Profundidade da água em tiles (terra +, água -); Water.gd define os níveis
func water_depth(world_pos: Vector2) -> float:
	return data.water_depth(world_pos) if data else 1.0

func layer_root(layer_name: String) -> Node2D:
	for r in _roots:
		if r.name == layer_name:
			return r
	return null

func loaded_chunks() -> Array:
	return _chunks.keys()

# Bytes de info do chunk (chunk_size² células, linha a linha) ou vazio se não carregado
func chunk_info(c: Vector2i) -> PackedByteArray:
	var ch = _chunks.get(c)
	return ch.info if ch else PackedByteArray()

func chunk_objects(c: Vector2i) -> Array:
	var ch = _chunks.get(c)
	return ch.objects if ch else []

# Há árvore (de pé ou caída) a menos de r px de p? Só olha os chunks em volta, não o mundo todo
func tree_near(p: Vector2, r: float) -> bool:
	var lo := chunk_of(p - Vector2(r, r))
	var hi := chunk_of(p + Vector2(r, r))
	for cy in range(lo.y, hi.y + 1):
		for cx in range(lo.x, hi.x + 1):
			for o in chunk_objects(Vector2i(cx, cy)):
				if o.kind == "tree" and absf(o.position.x - p.x) < r and o.position.distance_to(p) < r:
					return true
	return false

func world_size_px() -> Vector2i:
	return data.size_px()

func stats() -> Dictionary:
	var layers := 0
	var rects := 0
	for ch in _chunks.values():
		layers += ch.layers.size()
		if ch.body:
			rects += ch.body.get_shape_owners().size()
	return {"chunks": _chunks.size(), "layers": layers, "collision_rects": rects,
			"queued": _queue.size() + _tasks.size() + _done.size(),
			"pool_layers": _pool_layers.size(), "pool_bodies": _pool_bodies.size(),
			"loaded_total": stat_loaded_total,
			"apply_ms_max": stat_apply_usec_max / 1000.0,
			"apply_ms_avg": stat_apply_usec_sum / 1000.0 / maxi(stat_loaded_total, 1)}

# ─── Streaming ────────────────────────────────────────────────────────────────

func _process(_delta: float) -> void:
	if data == null or not is_instance_valid(target):
		return
	update_now(false)

# Recalcula o conjunto desejado e garante o 3x3 do alvo. Com full = true
# carrega tudo o que falta de uma vez (ex.: ao entrar no mundo).
func update_now(full := true) -> void:
	var c := chunk_of(target.global_position)
	if c != _center:
		_center = c
		_refresh_wanted()
	for dy in range(-SYNC_RADIUS, SYNC_RADIUS + 1):
		for dx in range(-SYNC_RADIUS, SYNC_RADIUS + 1):
			_ensure_now(c + Vector2i(dx, dy))
	if full:
		while not _queue.is_empty():
			_ensure_now(_queue.pop_front())
		for k in _tasks.keys():
			_ensure_now(k)
	else:
		_pump()
	if town_floor:
		town_floor.follow(target.global_position, use_threads, full)

func _refresh_wanted() -> void:
	_wanted.clear()
	for dy in range(-LOAD_RADIUS, LOAD_RADIUS + 1):
		for dx in range(-LOAD_RADIUS, LOAD_RADIUS + 1):
			var k := _center + Vector2i(dx, dy)
			if data.has_chunk(k):
				_wanted[k] = true
	# descarrega o que saiu do raio de permanência
	for k in _chunks.keys():
		if maxi(absi(k.x - _center.x), absi(k.y - _center.y)) > KEEP_RADIUS:
			_unload(k)
	for k in _empty.keys():
		if maxi(absi(k.x - _center.x), absi(k.y - _center.y)) > KEEP_RADIUS:
			_empty.erase(k)
	# fila: o que falta, do mais perto ao mais longe
	_queue = _queue.filter(func(k): return _wanted.has(k))
	for k in _wanted:
		if not _chunks.has(k) and not _empty.has(k) and not _tasks.has(k) and not k in _queue:
			_queue.append(k)
	var ctr := _center
	_queue.sort_custom(func(a, b): return (a - ctr).length_squared() < (b - ctr).length_squared())

func _pump() -> void:
	var t0 := Time.get_ticks_usec()
	var budget := int(FRAME_BUDGET_MS * 1000.0)
	if use_threads:
		# dispara leituras (poucas por vez) e aplica as que já voltaram
		while not _queue.is_empty() and _tasks.size() < 4:
			var k: Vector2i = _queue.pop_front()
			_tasks[k] = WorkerThreadPool.add_task(_read_task.bind(k), false, "chunk")
		var ready := []
		_mutex.lock()
		ready = _done.keys()
		_mutex.unlock()
		for k in ready:
			if Time.get_ticks_usec() - t0 > budget:
				break
			_ensure_now(k)
	else:
		while not _queue.is_empty() and Time.get_ticks_usec() - t0 < budget:
			_ensure_now(_queue.pop_front())

func _read_task(k: Vector2i) -> void:
	var d := data.read_chunk(k, data.open_files())
	_mutex.lock()
	_done[k] = d
	_mutex.unlock()

# Garante o chunk carregado agora (espera a thread, se já estiver lendo)
func _ensure_now(k: Vector2i) -> void:
	if _chunks.has(k) or _empty.has(k) or not data.has_chunk(k):
		_queue.erase(k)
		return
	var d: Dictionary
	if _tasks.has(k):
		WorkerThreadPool.wait_for_task_completion(_tasks[k])
		_tasks.erase(k)
		_mutex.lock()
		d = _done.get(k, {})
		_done.erase(k)
		_mutex.unlock()
	else:
		_queue.erase(k)
		d = data.read_chunk(k, _files)
	# saiu do raio enquanto era lido: descarta
	if maxi(absi(k.x - _center.x), absi(k.y - _center.y)) > KEEP_RADIUS:
		return
	if d.is_empty():
		_empty[k] = true
		return
	_apply(d)

func _apply(d: Dictionary) -> void:
	var t0 := Time.get_ticks_usec()
	var k: Vector2i = d.coord
	var origin := Vector2(k * data.chunk_px())
	var layers := {}
	for pair in d.layers:
		var li: int = pair[0]
		var l := _take_layer()
		l.tile_map_data = pair[1]
		l.y_sort_enabled = not bool(_roots[li].get_meta("flat", false))
		var off = data.layers[li].offset
		l.position = origin + Vector2(float(off[0]), float(off[1]))
		_roots[li].add_child(l)
		layers[str(data.layers[li].name)] = l
	var body: StaticBody2D = null
	var rects: PackedByteArray = d.rects
	if collision and rects.size() > 0:
		body = _take_body()
		body.position = origin
		for i in range(0, rects.size(), 8):      # x, y, w, h em px do chunk
			var size := Vector2(rects.decode_u16(i + 4), rects.decode_u16(i + 6))
			var owner_id := body.create_shape_owner(body)
			body.shape_owner_add_shape(owner_id, rect_shape(size))
			body.shape_owner_set_transform(owner_id,
				Transform2D(0.0, Vector2(rects.decode_u16(i), rects.decode_u16(i + 2)) + size / 2.0))
		_bodies_root.add_child(body)
	_chunks[k] = {"layers": layers, "body": body, "info": d.info, "objects": d.objects}
	var dt := Time.get_ticks_usec() - t0
	stat_loaded_total += 1
	stat_apply_usec_sum += dt
	stat_apply_usec_max = maxi(stat_apply_usec_max, dt)
	chunk_loaded.emit(k, layers)

func _unload(k: Vector2i) -> void:
	var ch = _chunks.get(k)
	if ch == null:
		return
	chunk_unloaded.emit(k, ch.layers)
	_chunks.erase(k)
	for l in ch.layers.values():
		l.get_parent().remove_child(l)
		for child in l.get_children():
			l.remove_child(child)
			child.queue_free()
		l.clear()
		l.material = null
		_pool_layers.append(l)
	if ch.body:
		var b: StaticBody2D = ch.body
		_bodies_root.remove_child(b)
		for o in b.get_shape_owners():
			b.remove_shape_owner(o)
		_pool_bodies.append(b)

const FLAT_LAYERS := ["Kachelebene 1", "Npc Things"]
const GROUND_SHADER := preload("res://shaders/ground.gdshader")
const WATER_FM := preload("res://images/TilesetGrass/water_fm.png")   # Forgotten Memories (assets_src/)
const BEACH_DECOR := preload("res://images/TilesetGrass/beach_decor.png")   # tools/tiles/beach_decor.py
const ROAD_FRINGE := preload("res://images/pack/road_fringe.png")   # tools/world/pack_epic.py
const GROUP := &"chunk_streamer"
const GRASS_TEX := preload("res://images/TilesetGrass/grass_world.png")
const SNOW_TEX := preload("res://images/TilesetGrass/snow_world.png")
# grade do mundo -> [textura, liga] no shader do chão
const GRID_PARAMS := {
	"water": ["water_sdf", "has_water"], "snow": ["snow_mask", "has_snow"],
	"biome": ["biome_mask", "has_biome"], "height": ["height_map", "has_biome"],
	"trail": ["trail_mask", "has_trail"],
}
const BIOME_ATLAS := preload("res://images/TilesetGrass/biomes_world.png")   # tools/tiles/biome_textures.py   # tools/tiles/grass_texture.py   # tools/tiles/grass_texture.py

func _take_layer() -> TileMapLayer:
	if not _pool_layers.is_empty():
		return _pool_layers.pop_back()
	var l := TileMapLayer.new()
	l.tile_set = tile_set
	l.collision_enabled = false
	l.navigation_enabled = false
	l.occlusion_enabled = false
	l.rendering_quadrant_size = data.chunk_size
	# atlas de 32 px numa grade de 16 unidades: a camada é desenhada em 1/2
	l.scale = Vector2.ONE / float(data.tex_scale)
	l.use_parent_material = true
	return l

func _take_body() -> StaticBody2D:
	if not _pool_bodies.is_empty():
		return _pool_bodies.pop_back()
	var b := StaticBody2D.new()
	b.collision_layer = COLLISION_LAYER
	b.collision_mask = 0
	b.set_meta("chunk_collision", true)
	return b

static func rect_shape(size: Vector2) -> RectangleShape2D:
	var key := Vector2i(size)
	var s: RectangleShape2D = _rect_shapes.get(key)
	if s == null:
		s = RectangleShape2D.new()
		s.size = size
		_rect_shapes[key] = s
	return s
