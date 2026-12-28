class_name NightLights
extends Node2D
# Luzes da noite: tochas, janelas e lampiões achados nos tiles do mapa, postes e
# casas do pack (vidros acesos desenhados + um brilho no chão da porta), e a luz
# do jogador quando ele carrega algo que ilumina.
#
# Escala para um mundo enorme: as fontes de luz ficam só como dados (posição +
# tipo) num grid de baldes; a cada REFRESH segundos as POOL_SIZE fontes mais
# perto da câmera recebem uma das PointLight2D do pool. Nada é criado por fonte
# além de um sprite barato (chama animada / brilho da janela) filho da própria
# camada — some junto com ela quando o chunk é descarregado.
#
# API para o streaming de chunks:
#   register_layer(layer)   -> procura tiles de luz na camada e registra
#   unregister_layer(layer) -> remove (também é feito sozinho se a camada for liberada)

const POOL_SIZE := 24
const ACTIVE_RADIUS := 760.0     # px a partir do centro da câmera (tela 900x700, zoom 1)
const BUCKET := 512.0
const REFRESH := 0.2
const TILE := 16

# Se false, usa sprites aditivos no lugar de PointLight2D (fallback barato).
# Medido no llvmpipe: 9 PointLight2D ~ -27% FPS, aditivos ~ -4%. Celular na Web usa o fallback.
static var use_point_lights := not (OS.has_feature("web_android") or OS.has_feature("web_ios"))

# Tiles que emitem luz, por arquivo de textura do atlas (o restyle mantém o layout).
# offset: do centro do tile até o centro da luz, em px.
const TILE_LIGHTS := {
	"dungeontileset.png": {
		Vector2i(8, 22): {"kind": "torch", "offset": Vector2(0, -2), "flame": 0},
		Vector2i(9, 22): {"kind": "torch", "offset": Vector2(0, -2), "flame": 1},
		Vector2i(8, 21): {"kind": "fire", "offset": Vector2(0, 0)},
		Vector2i(8, 25): {"kind": "candle", "offset": Vector2(0, 0)},
	},
	"house.png": {
		Vector2i(10, 42): {"kind": "window", "offset": Vector2(8, 8)},
		Vector2i(30, 44): {"kind": "window", "offset": Vector2(8, 8)},
		Vector2i(9, 38): {"kind": "window", "offset": Vector2(8, 5)},
		Vector2i(59, 56): {"kind": "window_wide", "offset": Vector2(-2, -4)},
	},
	"snow_houses.png": {
		Vector2i(37, 38): {"kind": "window", "offset": Vector2(8, 8)},
		Vector2i(51, 38): {"kind": "window", "offset": Vector2(8, 5)},
		Vector2i(59, 38): {"kind": "window", "offset": Vector2(8, 8)},
		Vector2i(52, 42): {"kind": "window", "offset": Vector2(8, 8)},
		Vector2i(52, 44): {"kind": "window", "offset": Vector2(8, 8)},
	},
	"magecity.png": {
		Vector2i(10, 82): {"kind": "lamp", "offset": Vector2(8, 7)},
	},
}

# Animação da tocha no dungeontileset: 8 quadros na mesma linha
const TORCH_FRAMES := 8
const TORCH_FPS := 6.0

# radius: alcance da luz (px). glow: raio do brilho emissivo sobre o tile (0 = sem)
const KINDS := {
	"torch":       {"color": Color(1.0, 0.60, 0.28), "radius": 84.0, "energy": 0.95, "flicker": 0.16, "speed": 9.0, "glow": 7.0},
	"fire":        {"color": Color(1.0, 0.55, 0.22), "radius": 110.0, "energy": 1.05, "flicker": 0.22, "speed": 8.0, "glow": 10.0},
	"candle":      {"color": Color(1.0, 0.72, 0.40), "radius": 48.0, "energy": 0.9, "flicker": 0.10, "speed": 11.0, "glow": 4.0},
	"lamp":        {"color": Color(1.0, 0.80, 0.50), "radius": 68.0, "energy": 0.8, "flicker": 0.05, "speed": 4.0, "glow": 7.0},
	"window":      {"color": Color(1.0, 0.74, 0.40), "radius": 46.0, "energy": 0.6, "flicker": 0.04, "speed": 1.5, "glow": 10.0},
	"door":        {"color": Color(1.0, 0.74, 0.42), "radius": 58.0, "energy": 0.45, "flicker": 0.04, "speed": 1.5, "glow": 0.0},
	"agua":        {"color": Color(0.45, 0.85, 1.0), "radius": 72.0, "energy": 0.85, "flicker": 0.12, "speed": 1.6, "glow": 16.0},
	"window_wide": {"color": Color(1.0, 0.74, 0.40), "radius": 54.0, "energy": 0.6, "flicker": 0.04, "speed": 1.5, "glow": 14.0},
}

# Luz em volta do jogador: só com um item que ilumina equipado (ex.: tocha;
# ItemConfig "light": true, Player.has_light())
const PLAYER_LIGHT := {"color": Color(1.0, 0.78, 0.50), "radius": 104.0, "energy": 0.6}

var factor := 0.0          # 0 = dia (luzes apagadas), 1 = noite plena
var apagadas: Array = []   # [[centro, raio]]: aqui ninguém acende hoje (Calendario)

var _buckets := {}         # Vector2i -> Array[Dictionary]
var _layers := {}          # instance_id da camada -> {layer, sources, glow, erased}
var _pool: Array[Node2D] = []
var _active: Array = []    # [{node, src}]
var _player_light: Node2D
var _player: Node2D
var _refresh_left := 0.0
var _time := 0.0
var _light_tex: Texture2D
var _glow_tex: Texture2D
var _add_mat: CanvasItemMaterial
var _flame_frames := {}    # textura -> SpriteFrames

func _ready() -> void:
	add_to_group("night_lights")
	_light_tex = make_light_texture(64)
	_glow_tex = make_light_texture(32)
	_add_mat = CanvasItemMaterial.new()
	_add_mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_add_mat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	for i in POOL_SIZE:
		var l := _make_light()
		add_child(l)
		_pool.append(l)
	_player_light = _make_light()
	_player_light.name = "PlayerLight"
	add_child(_player_light)
	_set_light(_player_light, PLAYER_LIGHT.color, PLAYER_LIGHT.radius, 0.0)

# Gradiente radial em degraus (combina com pixel art); branco, alpha 1
static func make_light_texture(size: int) -> GradientTexture2D:
	var g := Gradient.new()
	g.interpolation_mode = Gradient.GRADIENT_INTERPOLATE_CONSTANT
	var stops := [[0.0, 1.0], [0.18, 0.74], [0.36, 0.50], [0.54, 0.31], [0.72, 0.17], [0.88, 0.07], [0.98, 0.0]]
	g.offsets = PackedFloat32Array(stops.map(func(s): return s[0]))
	g.colors = PackedColorArray(stops.map(func(s): return Color(s[1], s[1], s[1], 1.0)))
	var t := GradientTexture2D.new()
	t.gradient = g
	t.width = size
	t.height = size
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(0.5, 0.0)
	return t

func _make_light() -> Node2D:
	if use_point_lights:
		var l := PointLight2D.new()
		l.texture = _light_tex
		l.blend_mode = Light2D.BLEND_MODE_ADD
		l.shadow_enabled = false
		l.visible = false
		return l
	var s := Sprite2D.new()
	s.texture = _light_tex
	s.material = _add_mat
	s.z_index = 50
	s.visible = false
	return s

func _set_light(l: Node2D, color: Color, radius: float, energy: float) -> void:
	var scale_f := radius * 2.0 / float(_light_tex.get_width())
	if l is PointLight2D:
		(l as PointLight2D).color = color
		(l as PointLight2D).texture_scale = scale_f
		(l as PointLight2D).energy = energy
	else:
		l.scale = Vector2.ONE * scale_f
		l.modulate = Color(color.r, color.g, color.b, clampf(energy * 0.35, 0.0, 1.0))
	l.visible = energy > 0.01

# ─── Registro por camada (chunk) ─────────────────────────────────────────────

func register_layer(layer: TileMapLayer) -> int:
	if layer == null or layer.tile_set == null:
		return 0
	unregister_layer(layer)
	if layer.is_inside_tree() and not layer.is_visible_in_tree():
		return 0   # camada escondida (ex.: "Npc Things")
	var ts := layer.tile_set
	var entry := {"layer": weakref(layer), "sources": [], "glow": null, "erased": []}
	for s in ts.get_source_count():
		var sid := ts.get_source_id(s)
		var src := ts.get_source(sid) as TileSetAtlasSource
		if src == null or src.texture == null:
			continue
		var defs: Dictionary = TILE_LIGHTS.get(src.texture.resource_path.get_file(), {})
		for coords in defs:
			if not src.has_tile(coords):
				continue
			var def: Dictionary = defs[coords]
			for cell in layer.get_used_cells_by_id(sid, coords):
				_add_source(entry, layer, cell, def)
				if def.has("flame"):
					_add_flame(entry, layer, cell, src, coords, def.flame)
					entry.erased.append([cell, sid, coords, layer.get_cell_alternative_tile(cell)])
					layer.erase_cell(cell)
	if entry.sources.is_empty():
		return 0
	_layers[layer.get_instance_id()] = entry
	_refresh_left = 0.0
	return entry.sources.size()

# Luzes de um nó do mundo (poste, janelas de casa do pack: PackSprite): cada
# item é [kind, offset local]. Some sozinho quando o nó sai da árvore.
func register_node(node: Node2D, points: Array) -> void:
	if node == null or points.is_empty():
		return
	var id := node.get_instance_id()
	_drop_entry(id)
	var entry := {"layer": weakref(node), "sources": [], "glow": null, "erased": []}
	for pt in points:
		var kind: Dictionary = KINDS[pt[0]]
		var local: Vector2 = pt[1]
		var pos := node.to_global(local)
		var b := Vector2i(floori(pos.x / BUCKET), floori(pos.y / BUCKET))
		var src := {"pos": pos, "kind": pt[0], "phase": randf() * TAU, "bucket": b,
			"layer": entry.layer, "cell": Vector2i.ZERO, "occluded": false}
		entry.sources.append(src)
		if not _buckets.has(b):
			_buckets[b] = []
		_buckets[b].append(src)
		if kind.glow > 0.0:
			if entry.glow == null:
				var holder := Node2D.new()
				holder.name = "NightGlow"
				holder.visible = false
				holder.z_index = 1
				node.add_child(holder)
				entry.glow = holder
			var s := Sprite2D.new()
			s.texture = _glow_tex
			s.material = _add_mat
			s.position = local
			s.scale = Vector2.ONE * (kind.glow * 2.0 / _glow_tex.get_width())
			s.modulate = Color(kind.color.r, kind.color.g * 0.95, kind.color.b * 0.8, 0.85)
			entry.glow.add_child(s)
	if node.has_method("set_night"):
		entry["night_node"] = weakref(node)   # vidros acesos da casa (PackSprite)
	_layers[id] = entry
	node.tree_exiting.connect(_drop_entry.bind(id), CONNECT_ONE_SHOT)
	_refresh_left = 0.0

func unregister_layer(layer: TileMapLayer) -> void:
	if layer == null:
		return
	_drop_entry(layer.get_instance_id())

func _drop_entry(id: int) -> void:
	var entry = _layers.get(id)
	if entry == null:
		return
	_layers.erase(id)
	for src in entry.sources:
		var list: Array = _buckets.get(src.bucket, [])
		list.erase(src)
		if list.is_empty():
			_buckets.erase(src.bucket)
	var layer = entry.layer.get_ref()       # TileMapLayer ou nó de register_node
	if layer != null:
		# devolve os tiles de tocha trocados pela chama animada
		for e in entry.erased:
			layer.set_cell(e[0], e[1], e[2], e[3])
		if entry.glow and is_instance_valid(entry.glow):
			entry.glow.queue_free()
		for f in layer.get_children():
			if f.has_meta("night_light_flame"):
				f.queue_free()
	_refresh_left = 0.0

func source_count() -> int:
	var n := 0
	for id in _layers:
		n += _layers[id].sources.size()
	return n

# A fonte acesa que alcança este ponto (parte do raio dela); INF = nenhuma
func fonte(pos: Vector2, parte: float) -> Vector2:
	var b := Vector2i(floori(pos.x / BUCKET), floori(pos.y / BUCKET))
	for by in range(b.y - 1, b.y + 2):
		for bx in range(b.x - 1, b.x + 2):
			for src in _buckets.get(Vector2i(bx, by), []):
				if pos.distance_to(src.pos) < float(KINDS[src.kind].radius) * parte and not _occluded(src):
					return src.pos
	return Vector2.INF

func active_count() -> int:
	return _active.size()

func _add_source(entry: Dictionary, layer: TileMapLayer, cell: Vector2i, def: Dictionary) -> void:
	var kind: Dictionary = KINDS[def.kind]
	# coordenadas locais da camada em px da textura (atlas de 32 px = 2x TILE)
	var k := float(layer.tile_set.tile_size.x) / TILE
	var local: Vector2 = layer.map_to_local(cell) + def.offset * k
	var pos: Vector2 = layer.to_global(local)
	var b := Vector2i(floori(pos.x / BUCKET), floori(pos.y / BUCKET))
	var src := {"pos": pos, "kind": def.kind, "phase": randf() * TAU, "bucket": b,
		"layer": entry.layer, "cell": cell}
	entry.sources.append(src)
	if not _buckets.has(b):
		_buckets[b] = []
	_buckets[b].append(src)
	# brilho emissivo (janela acesa, halo da chama): sprite aditivo filho da camada
	if kind.glow > 0.0:
		if entry.glow == null:
			var holder := Node2D.new()
			holder.name = "NightGlow"
			holder.visible = false
			layer.add_child(holder)
			entry.glow = holder
		var s := Sprite2D.new()
		s.texture = _glow_tex
		s.material = _add_mat
		s.position = local
		s.scale = Vector2.ONE * (kind.glow * 2.0 * k / _glow_tex.get_width())
		s.modulate = Color(kind.color.r, kind.color.g * 0.95, kind.color.b * 0.8, 0.85)
		entry.glow.add_child(s)

func _add_flame(entry: Dictionary, layer: TileMapLayer, cell: Vector2i, src: TileSetAtlasSource, coords: Vector2i, first: int) -> void:
	var tex := src.texture
	if not _flame_frames.has(tex):
		var frames := SpriteFrames.new()
		frames.set_animation_speed("default", TORCH_FPS)
		var size := src.texture_region_size
		var base := coords - Vector2i(first, 0)
		for i in TORCH_FRAMES:
			var at := AtlasTexture.new()
			at.atlas = tex
			var c := base + Vector2i(i, 0)
			at.region = Rect2(src.margins + c * (size + src.separation), size)
			frames.add_frame("default", at)
		_flame_frames[tex] = frames
	var a := AnimatedSprite2D.new()
	a.sprite_frames = _flame_frames[tex]
	# mesma linha do chão do tile trocado (build_world: a tocha herda a da parede),
	# senão a parede da camada de baixo é desenhada por cima da chama
	var ys := 0
	var td := src.get_tile_data(coords, layer.get_cell_alternative_tile(cell))
	if td:
		ys = td.y_sort_origin
	a.position = layer.map_to_local(cell) + Vector2(0, ys)
	a.offset = Vector2(0, -ys)
	a.set_meta("night_light_flame", true)
	layer.add_child(a)
	a.play("default")
	a.frame = (first + randi() % TORCH_FRAMES) % TORCH_FRAMES
	a.speed_scale = randf_range(0.85, 1.15)

# ─── Pool ─────────────────────────────────────────────────────────────────────

func _view_center() -> Vector2:
	var cam := get_viewport().get_camera_2d()
	if cam:
		return cam.get_screen_center_position()
	if _player:
		return _player.global_position
	return Vector2.ZERO

func _refresh_pool() -> void:
	# camadas liberadas sem unregister (chunk descarregado)
	for id in _layers.keys():
		if _layers[id].layer.get_ref() == null:
			_drop_entry(id)
	var center := _view_center()
	var r := ACTIVE_RADIUS
	var b0 := Vector2i(floori((center.x - r) / BUCKET), floori((center.y - r) / BUCKET))
	var b1 := Vector2i(floori((center.x + r) / BUCKET), floori((center.y + r) / BUCKET))
	var near := []
	for by in range(b0.y, b1.y + 1):
		for bx in range(b0.x, b1.x + 1):
			for src in _buckets.get(Vector2i(bx, by), []):
				var d: float = center.distance_squared_to(src.pos)
				if d <= r * r and not _occluded(src):
					near.append([d, src])
	near.sort_custom(func(a, b): return a[0] < b[0])
	_active.clear()
	for i in POOL_SIZE:
		var l := _pool[i]
		if i < near.size():
			var src: Dictionary = near[i][1]
			var k: Dictionary = KINDS[src.kind]
			l.global_position = src.pos
			_set_light(l, k.color, k.radius, 0.0)
			_active.append({"node": l, "src": src})
		else:
			l.visible = false

# Fonte coberta por um tile de uma camada desenhada depois (ex.: telhado sobre a
# tocha): no Phaser ela também não aparecia, então não acende. Calculado uma vez.
func _occluded(src: Dictionary) -> bool:
	if src.has("occluded"):
		return src.occluded
	var occ := false
	var layer: TileMapLayer = src.layer.get_ref()
	if layer and layer.get_parent():
		for other in _layers_above(layer):
			if other.get_cell_source_id(other.local_to_map(other.to_local(src.pos))) != -1:
				occ = true
				break
	src.occluded = occ
	return occ

# Camadas desenhadas depois desta: irmãs seguintes (mapa inteiro) ou, no
# streaming (raiz por camada do Tiled, um TileMapLayer por chunk), os chunks
# das raízes seguintes.
func _layers_above(layer: TileMapLayer) -> Array:
	var out := []
	var parent := layer.get_parent()
	for i in range(layer.get_index() + 1, parent.get_child_count()):
		var n := parent.get_child(i)
		if n is TileMapLayer and n.is_visible_in_tree():
			out.append(n)
	var gp := parent.get_parent()
	if gp and not parent is TileMapLayer:
		for i in range(parent.get_index() + 1, gp.get_child_count()):
			var root := gp.get_child(i)
			if root is CanvasItem and not root.is_visible_in_tree():
				continue
			for n in root.get_children():
				if n is TileMapLayer:
					out.append(n)
	return out

func _acesa(pos: Vector2) -> float:
	for a in apagadas:
		if pos.distance_to(a[0]) < a[1]:
			return 0.0
	return 1.0

func _process(delta: float) -> void:
	_time += delta
	_refresh_left -= delta
	if _refresh_left <= 0.0:
		_refresh_left = REFRESH
		_refresh_pool()

	var on := factor > 0.01
	for id in _layers:
		var forca := factor * _acesa(_layers[id].sources[0].pos)
		var g = _layers[id].glow
		if g and is_instance_valid(g):
			g.visible = on and forca > 0.0
			g.modulate.a = forca
		var nn = _layers[id].get("night_node")
		if nn:
			var n = nn.get_ref()
			if n:
				n.set_night(forca)

	for a in _active:
		var src: Dictionary = a.src
		var k: Dictionary = KINDS[src.kind]
		var t: float = _time * k.speed + src.phase
		var n := sin(t) * 0.5 + sin(t * 2.31 + 1.3) * 0.3 + sin(t * 5.17 + 0.4) * 0.2
		var f: float = 1.0 + n * k.flicker
		_set_light(a.node, k.color, k.radius * (1.0 + n * k.flicker * 0.25), k.energy * factor * _acesa(src.pos) * f)

	if _player == null or not is_instance_valid(_player):
		_player = get_tree().get_first_node_in_group("player") as Node2D
	if _player:
		_player_light.global_position = _player.global_position + Vector2(0, -8)
	var lit: bool = _player != null and _player.has_method("has_light") and bool(_player.call("has_light"))
	_set_light(_player_light, PLAYER_LIGHT.color, PLAYER_LIGHT.radius, PLAYER_LIGHT.energy * factor if lit else 0.0)
