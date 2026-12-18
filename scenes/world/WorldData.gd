extends RefCounted
class_name WorldData
# Leitura dos dados de mundo gerados por tools/world/build_world.py
# (world.json + index.bin + chunks.bin; formato descrito no script).
# Não cria nós: read_chunk() pode rodar numa thread do WorkerThreadPool.

const INDEX_HEADER := 20          # "OWIX" + versão + chunks_x + chunks_y + chunk_size
const INFO_SOLID := 0x80
const INFO_WATER := 0x40          # água nadável (a profundidade vem de water.bin)
const INFO_BIOME := 0x3F

var dir: String
var manifest: Dictionary
var tile_size := 16
var tex_scale := 1          # px de textura por unidade do mundo nos atlas (tools/tiles/hd.py: 2)
var chunk_size := 32
var chunks := Vector2i.ZERO       # chunks por lado
var size_tiles := Vector2i.ZERO
var layers: Array = []            # [{name, offset, visible, collision, ...}] na ordem do Tiled
var biomes: PackedStringArray
var totals: Dictionary
# Distância com sinal até a costa (tiles; terra +, água -), 1 byte por célula do mapa
# de origem (Water.gd explica os níveis). Vazio = mundo sem água.
var water_bytes: PackedByteArray
var water_size := Vector2i.ZERO
var water_min := -8.0
var water_max := 4.0
var _water_tex: ImageTexture
var path_bytes: PackedByteArray      # 255 = caminho (lajes desenhadas pelo shader do chão)
var _path_tex: ImageTexture
var snow_bytes: PackedByteArray      # 0..255 fração de chão de neve em volta (snow.bin)
var _snow_tex: ImageTexture
var biome_bytes: PackedByteArray     # bioma por célula, índice+1 (biome.bin, continente)
var height_bytes: PackedByteArray    # altitude 0..255 (height.bin)
var trail_bytes: PackedByteArray     # 255 = estrada de terra batida (trail.bin)
var _trail_tex: ImageTexture
var _biome_tex: ImageTexture
var _height_tex: ImageTexture

static func open(path: String) -> WorldData:
	var text := FileAccess.get_file_as_string(path.path_join("world.json"))
	if text.is_empty():
		push_error("Mundo não encontrado em %s (rode tools/world/build_world.py)" % path)
		return null
	var m = JSON.parse_string(text)
	if not m is Dictionary or int(m.get("version", 0)) != 1:
		push_error("world.json inválido em %s" % path)
		return null
	var w := WorldData.new()
	w.dir = path
	w.manifest = m
	w.tile_size = int(m.tile_size)
	w.tex_scale = int(m.get("tex_scale", 1))
	w.chunk_size = int(m.chunk_size)
	w.chunks = Vector2i(int(m.chunks_x), int(m.chunks_y))
	w.size_tiles = Vector2i(int(m.width), int(m.height))
	w.layers = m.layers
	w.biomes = PackedStringArray(m.biomes)
	w.totals = m.get("totals", {})
	var wm: Dictionary = m.get("water", {})
	if not wm.is_empty():
		w.water_bytes = FileAccess.get_file_as_bytes(path.path_join(str(wm.file)))
		w.water_size = Vector2i(int(wm.width), int(wm.height))
		w.water_min = float(wm.min)
		w.water_max = float(wm.max)
		if w.water_bytes.size() != w.water_size.x * w.water_size.y:
			push_error("water.bin com tamanho errado em %s" % path)
			w.water_bytes = PackedByteArray()
		if wm.has("snow"):
			w.snow_bytes = FileAccess.get_file_as_bytes(path.path_join(str(wm.snow)))
			if w.snow_bytes.size() != w.water_size.x * w.water_size.y:
				w.snow_bytes = PackedByteArray()
		for key in ["biome", "height_map", "trail"]:
			if wm.has(key):
				var b := FileAccess.get_file_as_bytes(path.path_join(str(wm[key])))
				if b.size() == w.water_size.x * w.water_size.y:
					match key:
						"biome": w.biome_bytes = b
						"height_map": w.height_bytes = b
						"trail": w.trail_bytes = b
		if wm.has("path"):
			w.path_bytes = FileAccess.get_file_as_bytes(path.path_join(str(wm.path)))
			if w.path_bytes.size() != w.water_size.x * w.water_size.y:
				w.path_bytes = PackedByteArray()
	return w

# Profundidade (tiles) num ponto do mundo, interpolada entre os centros das células
# (o mesmo filtro bilinear que o shader usa: a costa do jogo bate com a desenhada).
func water_depth(world_pos: Vector2) -> float:
	if water_bytes.is_empty():
		return water_max
	var c := world_pos / float(tile_size) - Vector2(0.5, 0.5)
	var x0 := floori(c.x)
	var y0 := floori(c.y)
	var fx := c.x - x0
	var fy := c.y - y0
	var a := _water_cell(x0, y0)
	var b := _water_cell(x0 + 1, y0)
	var d := _water_cell(x0, y0 + 1)
	var e := _water_cell(x0 + 1, y0 + 1)
	return lerpf(lerpf(a, b, fx), lerpf(d, e, fx), fy)

func _water_cell(x: int, y: int) -> float:
	x = posmod(x, water_size.x) if int(manifest.get("repeat", 1)) > 1 else clampi(x, 0, water_size.x - 1)
	y = posmod(y, water_size.y) if int(manifest.get("repeat", 1)) > 1 else clampi(y, 0, water_size.y - 1)
	return water_min + water_bytes[y * water_size.x + x] * (water_max - water_min) / 255.0

func snow_texture() -> ImageTexture:
	if _snow_tex == null and not snow_bytes.is_empty():
		var img := Image.create_from_data(water_size.x, water_size.y, false, Image.FORMAT_L8, snow_bytes)
		_snow_tex = ImageTexture.create_from_image(img)
	return _snow_tex

func path_texture() -> ImageTexture:
	if _path_tex == null and not path_bytes.is_empty():
		var img := Image.create_from_data(water_size.x, water_size.y, false, Image.FORMAT_L8, path_bytes)
		_path_tex = ImageTexture.create_from_image(img)
	return _path_tex

func biome_texture() -> ImageTexture:
	if _biome_tex == null and not biome_bytes.is_empty():
		var img := Image.create_from_data(water_size.x, water_size.y, false, Image.FORMAT_L8, biome_bytes)
		_biome_tex = ImageTexture.create_from_image(img)
	return _biome_tex

func trail_texture() -> ImageTexture:
	if _trail_tex == null and not trail_bytes.is_empty():
		var img := Image.create_from_data(water_size.x, water_size.y, false, Image.FORMAT_L8, trail_bytes)
		_trail_tex = ImageTexture.create_from_image(img)
	return _trail_tex

func height_texture() -> ImageTexture:
	if _height_tex == null and not height_bytes.is_empty():
		var img := Image.create_from_data(water_size.x, water_size.y, false, Image.FORMAT_L8, height_bytes)
		_height_tex = ImageTexture.create_from_image(img)
	return _height_tex

func biome_index(name: String) -> int:
	return biomes.find(name) + 1

func water_texture() -> ImageTexture:
	if _water_tex == null and not water_bytes.is_empty():
		var img := Image.create_from_data(water_size.x, water_size.y, false, Image.FORMAT_L8, water_bytes)
		_water_tex = ImageTexture.create_from_image(img)
	return _water_tex

func chunk_px() -> int:
	return chunk_size * tile_size

func size_px() -> Vector2i:
	return size_tiles * tile_size

func has_chunk(c: Vector2i) -> bool:
	return c.x >= 0 and c.y >= 0 and c.x < chunks.x and c.y < chunks.y

func open_files() -> Array[FileAccess]:
	return [FileAccess.open(dir.path_join("index.bin"), FileAccess.READ),
			FileAccess.open(dir.path_join("chunks.bin"), FileAccess.READ)]

# Lê e decodifica um chunk. files = open_files() (um par por thread).
# Retorna {} para chunk vazio (fora do mapa ou sem nada).
func read_chunk(c: Vector2i, files: Array[FileAccess]) -> Dictionary:
	if not has_chunk(c):
		return {}
	var fi := files[0]
	var fc := files[1]
	fi.seek(INDEX_HEADER + 8 * (c.y * chunks.x + c.x))
	var offset := fi.get_32()
	var length := fi.get_32()
	if length == 0:
		return {}
	fc.seek(offset)
	var raw_size := fc.get_32()
	var p := fc.get_buffer(length - 4).decompress(raw_size, FileAccess.COMPRESSION_DEFLATE)
	if p.size() != raw_size or p[0] != 1:
		push_error("Chunk %s corrompido" % c)
		return {}

	var origin := Vector2(c * chunk_px())
	var at := 2
	var tile_layers := []                       # [[índice da camada, tile_map_data]]
	for i in p[1]:
		var li := p[at]
		var n := p.decode_u32(at + 1)
		tile_layers.append([li, p.slice(at + 5, at + 5 + n)])
		at += 5 + n
	var cells := chunk_size * chunk_size
	var info := p.slice(at, at + cells)
	at += cells
	var nrects := p.decode_u16(at)
	var rects := p.slice(at + 2, at + 2 + nrects * 4)
	at += 2 + nrects * 4
	var nj := p.decode_u32(at)
	var objects: Array = []
	if nj > 0:
		var parsed = JSON.parse_string(p.slice(at + 4, at + 4 + nj).get_string_from_utf8())
		if parsed is Array:
			objects = parsed
	# posições locais -> mundo
	for o in objects:
		o.position = origin + Vector2(float(o.x), float(o.y))
		if o.has("cell"):
			o.cell = c * chunk_size + Vector2i(int(o.cell[0]), int(o.cell[1]))
	return {"coord": c, "layers": tile_layers, "info": info, "rects": rects, "objects": objects}

# ─── TileSet ──────────────────────────────────────────────────────────────────
# Montado a partir do manifesto, só com os tiles que o mundo usa. Mantém a
# convenção do YATI (source = ordem do tileset no Tiled, alternativo =
# 1 flip_h + 2 flip_v + 4 transpose) e as propriedades do Tiled como metadata
# do tile (collides, type, npc...). Não há camada de física: a colisão vem dos
# retângulos já mesclados de cada chunk (ChunkStreamer).
func build_tile_set() -> TileSet:
	var ts := TileSet.new()
	ts.tile_size = Vector2i(tile_size, tile_size) * tex_scale   # o TileMapLayer usa escala 1/tex_scale
	for d in manifest.tilesets:
		var tex: Texture2D = load(d.texture)
		if tex == null:
			push_error("Textura do tileset não encontrada: %s" % d.texture)
			continue
		var src := TileSetAtlasSource.new()
		src.texture = tex
		src.texture_region_size = Vector2i(int(d.tile_size[0]), int(d.tile_size[1]))
		src.margins = Vector2i(int(d.margin), int(d.margin))
		src.separation = Vector2i(int(d.spacing), int(d.spacing))
		ts.add_source(src, int(d.id))
		if d.get("fold") is Dictionary:
			src.set_meta("fold", d.fold)   # atlas alto dobrado em colunas (tools/tiles/hd.py)
		var grid := src.get_atlas_grid_size()
		var pending := []
		# animados primeiro: os quadros ocupam as células vizinhas no atlas
		for t in d.tiles:
			if t.has("anim"):
				pending.push_front(t)
			else:
				pending.append(t)
		for t in pending:
			var a := Vector2i(int(t.a[0]), int(t.a[1]))
			if a.x >= grid.x or a.y >= grid.y or src.has_tile(a):
				continue
			var anim: Dictionary = t.get("anim", {})
			var frames: int = anim.get("durations", []).size()
			if frames > 1 and src.has_room_for_tile(a, Vector2i.ONE, int(anim.columns), Vector2i.ZERO, frames):
				src.create_tile(a)
				src.set_tile_animation_columns(a, int(anim.columns))
				src.set_tile_animation_frames_count(a, frames)
				for f in frames:
					src.set_tile_animation_frame_duration(a, f, float(anim.durations[f]))
			elif src.has_room_for_tile(a, Vector2i.ONE, 0, Vector2i.ZERO, 1):
				src.create_tile(a)
			else:
				continue
			var props: Dictionary = t.get("p", {})
			for alt in t.alt:
				alt = int(alt)
				if alt != 0:
					src.create_alternative_tile(a, alt)
				var td := src.get_tile_data(a, alt)
				td.flip_h = (alt & 1) != 0
				td.flip_v = (alt & 2) != 0
				td.transpose = (alt & 4) != 0
				td.y_sort_origin = int(t.get("ys", 0))   # linha do chão do objeto (build_world.py)
				for k in props:
					td.set_meta(k, props[k])
			if not 0 in t.alt:
				for k in props:
					src.get_tile_data(a, 0).set_meta(k, props[k])
	return ts
