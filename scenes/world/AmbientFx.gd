class_name AmbientFx
extends RefCounted
# Movimento natural do mapa: vento nas plantas e copas (shader por tile,
# TileData.material) e folhas soltas. A água (costa, praias, profundidade, ondas)
# é desenhada pelo shader do chão (shaders/ground.gdshader, posto pelo
# ChunkStreamer); daqui só liga/desliga a animação dela (register_ground).
#
# Uso (também pelo streaming de chunks):
#   AmbientFx.apply_to_layer(layer)   # para cada TileMapLayer novo
#   AmbientFx.forget_layer(layer)     # opcional, ao descarregar um chunk
#   AmbientFx.register_ground(mat)    # material do chão: animação da água segue set_enabled
#   AmbientFx.apply_to_sprite(sprite, anchor_y)  # sprites avulsos (ChoppableTree)
#   AmbientFx.add_leaves(player)      # folhas soltas no ar perto do jogador
#   AmbientFx.set_enabled(false)      # qualidade: desliga tudo (Settings.ambient_fx)
#
# Quais tiles são água/planta vem de AmbientClasses.gd (+ tools/tiles/ambient_classes.json),
# gerados por tools/tiles/build_ambient_classes.py (chaveado pelo nome do PNG do atlas).

const CLASSES := preload("res://scenes/world/AmbientClasses.gd")
const WIND_SHADER := preload("res://shaders/ambient_wind.gdshader")
const TILE := 16
# quanto cada nível de copa balança (fração da amplitude de 2 px)
const CANOPY_WEIGHTS := {"canopy1": 0.22, "canopy2": 0.55, "canopy3": 1.0}

static var enabled := true
static var _classes: Dictionary = {}
static var _materials: Dictionary = {}          # classe -> ShaderMaterial
static var _tilesets: Dictionary = {}           # TileSet -> [[TileData, classe], ...]
static var _sprites: Array = []                 # WeakRef de CanvasItems com vento
static var _sprite_mats: Dictionary = {}        # textura -> ShaderMaterial do vento
static var _leaves: Array = []                  # WeakRef das partículas de folhas
static var _ground: Array = []                 # WeakRef dos materiais do chão

# ─── API ──────────────────────────────────────────────────────────────────────

static func apply_to_layer(layer: TileMapLayer) -> void:
	if layer == null or layer.tile_set == null:
		return
	_load_classes()
	var ts := layer.tile_set
	_tex_tile = ts.tile_size.x
	if not _tilesets.has(ts):
		_tilesets[ts] = _collect(ts)
		if enabled:
			_set_tileset_materials(ts, true)

static func forget_layer(_layer: TileMapLayer) -> void:
	pass

static func register_ground(mat: ShaderMaterial) -> void:
	_ground.append(weakref(mat))
	mat.set_shader_parameter("animate", enabled)

static func apply_to_sprite(item: CanvasItem, anchor_y: float) -> void:
	if not item.has_meta("ambient_material"):
		item.set_meta("ambient_material", _sprite_material(item.texture, anchor_y))
		_sprites.append(weakref(item))
	item.set_meta("ambient_active", true)
	item.material = item.get_meta("ambient_material") if enabled else null

# Um material por desenho: todas as árvores da mesma variante dividem o mesmo
static func _sprite_material(tex: Texture2D, anchor_y: float) -> ShaderMaterial:
	var mat: ShaderMaterial = _sprite_mats.get(tex)
	if mat == null:
		var r := SheetCut.region_of(tex)
		mat = ShaderMaterial.new()
		mat.shader = WIND_SHADER
		mat.set_shader_parameter("mode", 2)
		mat.set_shader_parameter("anchor_y", anchor_y)
		mat.set_shader_parameter("amplitude", 2.0)
		mat.set_shader_parameter("region", Vector4(r.position.x, r.position.y, r.end.x, r.end.y))
		_sprite_mats[tex] = mat
	return mat

static func remove_from_sprite(item: CanvasItem) -> void:
	if item.has_meta("ambient_material"):
		item.set_meta("ambient_active", false)
		item.material = null

# Folhas/pólen soltos ao vento perto do jogador (poucos, 1-2 px). Fica no mundo
# (local_coords desligado): as folhas não andam junto com o jogador.
static func add_leaves(follow: Node2D) -> CPUParticles2D:
	var p := CPUParticles2D.new()
	p.name = "AmbientLeaves"
	p.amount = 14
	p.lifetime = 7.0
	p.preprocess = 7.0
	p.local_coords = false
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(520, 380)
	p.position = Vector2(-60, -20)       # vento sopra para a direita
	p.direction = Vector2(1, 0.15)
	p.spread = 25.0
	p.gravity = Vector2(0, 4)
	p.initial_velocity_min = 10.0
	p.initial_velocity_max = 24.0
	p.angular_velocity_min = 0.0
	p.angular_velocity_max = 0.0
	p.orbit_velocity_min = 0.0
	p.orbit_velocity_max = 0.0
	p.tangential_accel_min = -6.0      # zigue-zague leve
	p.tangential_accel_max = 6.0
	p.scale_amount_min = 1.0
	p.scale_amount_max = 2.0
	var img := Image.create(1, 1, false, Image.FORMAT_RGBA8)
	img.fill(Color.WHITE)
	p.texture = ImageTexture.create_from_image(img)
	var grad := Gradient.new()
	grad.set_color(0, Color(0.55, 0.72, 0.30, 0.0))
	grad.set_color(1, Color(0.55, 0.72, 0.30, 0.0))
	grad.add_point(0.12, Color(0.62, 0.78, 0.33, 0.9))
	grad.add_point(0.85, Color(0.80, 0.70, 0.30, 0.9))
	p.color_ramp = grad
	var hue := Gradient.new()
	hue.set_color(0, Color(1, 1, 1))
	hue.set_color(1, Color(1.25, 1.1, 0.8))
	p.color_initial_ramp = hue
	p.z_index = 4
	p.emitting = enabled
	p.visible = enabled
	follow.add_child(p)
	_leaves.append(weakref(p))
	return p

static func set_enabled(on: bool) -> void:
	if on == enabled:
		return
	enabled = on
	for ref in _leaves.duplicate():
		var lp: CPUParticles2D = ref.get_ref()
		if lp == null:
			_leaves.erase(ref)
		else:
			lp.emitting = on
			lp.visible = on
	for ts in _tilesets:
		_set_tileset_materials(ts, on)
	for ref in _ground.duplicate():
		var m: ShaderMaterial = ref.get_ref()
		if m == null:
			_ground.erase(ref)
		else:
			m.set_shader_parameter("animate", on)
	for ref in _sprites.duplicate():
		var item: CanvasItem = ref.get_ref()
		if item == null:
			_sprites.erase(ref)
		elif item.get_meta("ambient_active", false):   # a árvore cortada fica sem vento
			item.material = item.get_meta("ambient_material") if on else null

# ─── Classificação ────────────────────────────────────────────────────────────

static func _load_classes() -> void:
	if _classes.is_empty():
		_classes = CLASSES.BY_TEXTURE

static func _collect(ts: TileSet) -> Array:
	var out := []
	for i in ts.get_source_count():
		var sid := ts.get_source_id(i)
		var src := ts.get_source(sid) as TileSetAtlasSource
		if src == null or src.texture == null:
			continue
		var cl: Dictionary = _classes.get(src.texture.resource_path.get_file(), {})
		for cname in cl:
			if str(cname).begins_with("water"):
				continue                # a água é do shader do chão
			for xy in cl[cname]:
				var coords := Vector2i(int(xy[0]), int(xy[1]))
				if src.has_meta("fold"):    # atlas de 32 px dobrado (tools/tiles/hd.py)
					var f: Dictionary = src.get_meta("fold")
					coords = Vector2i(coords.x + int(f.cols) * (coords.y / int(f.rows)), coords.y % int(f.rows))
				if not src.has_tile(coords):
					continue
				for a in src.get_alternative_tiles_count(coords):
					var data := src.get_tile_data(coords, src.get_alternative_tile_id(coords, a))
					if data:
						out.append([data, cname, sid, coords])
	return out

static func _set_tileset_materials(ts: TileSet, on: bool) -> void:
	for entry in _tilesets[ts]:
		(entry[0] as TileData).material = _material(entry[1]) if on else null

static var _tex_tile := TILE      # px da textura por tile nos atlas (32 com tools/tiles/hd.py)

static func _material(cname: String) -> ShaderMaterial:
	if _materials.has(cname):
		return _materials[cname]
	var k := float(_tex_tile) / TILE
	var mat := ShaderMaterial.new()
	mat.shader = WIND_SHADER
	mat.set_shader_parameter("tile_size", float(_tex_tile))
	mat.set_shader_parameter("mode", 1 if cname == "plant" else 0)
	mat.set_shader_parameter("weight", CANOPY_WEIGHTS.get(cname, 1.0))
	mat.set_shader_parameter("amplitude", 2.0 * k)
	_materials[cname] = mat
	return mat
