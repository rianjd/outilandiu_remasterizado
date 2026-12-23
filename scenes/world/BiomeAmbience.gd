class_name BiomeAmbience
extends RefCounted
# Ambiente por bioma: lê data/world/ambiente.json e entrega ao shader do chão
# (shaders/ground.gdshaderinc) as cores de água e margem e o material das estradas.
#
# As cores viram um mapa pequeno do mundo (um ponto a cada STEP tiles, uma camada
# por cor), borrado e lido com filtro linear: um rio que atravessa dois biomas muda
# de cor aos poucos e o shader só paga uma leitura de textura por cor.

const TABLE := "res://data/world/ambiente.json"
const PATHS := preload("res://images/TilesetGrass/paths_world.png")   # tools/tiles/path_textures.py
const STEP := 16
const BLUR := 3                # reduz o mapa por isto e volta: largura da transição (x STEP tiles)
const NEAR: Array[Vector2i] = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1),
	Vector2i(2, 0), Vector2i(-2, 0), Vector2i(0, 2), Vector2i(0, -2), Vector2i(2, 1), Vector2i(-2, 1), Vector2i(1, 2), Vector2i(-1, 2), Vector2i(2, -1), Vector2i(-2, -1), Vector2i(1, -2), Vector2i(-1, -2)]
const NOISE := 128             # lado do mapa de sorteios
const FALLBACK := "grass"
# camada do tint_map -> [grupo, chave, índice] na tabela (ordem = constantes T_* do shader)
const LAYERS := [
	["agua", "raso"], ["agua", "fundo"], ["agua", "mar"], ["agua", "brilho"], ["agua", "espuma"],
	["margem", "areia", 0], ["margem", "areia", 1], ["margem", "areia", 2], ["margem", "areia", 3],
	["margem", "barranco", 0], ["margem", "barranco", 1], ["margem", "boia"],
]

static func table() -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(TABLE)).biomas

# biomes: nomes na ordem do mundo; mask: bioma por célula (índice+1), ou null
static func apply(mat: ShaderMaterial, biomes: PackedStringArray, mask: Image) -> void:
	var t := table()
	var rows := [t[FALLBACK]]                       # 0 = célula sem bioma
	for b in biomes:
		rows.append(t.get(b, t[FALLBACK]))
	mat.set_shader_parameter("path_blend", PackedFloat32Array(_fill(rows.map(func(r): return r.caminho.mescla), 0.0)))
	mat.set_shader_parameter("biome_spread", PackedFloat32Array(_fill(rows.map(func(r): return r.divisa), 0.0)))
	mat.set_shader_parameter("path_atlas", PATHS)
	mat.set_shader_parameter("edge_patch", _fill(rows.map(func(r): return Vector4(r.borda.mancha[0], r.borda.mancha[1], r.borda.mancha[2], r.borda.fiapo)), Vector4.ONE))
	mat.set_shader_parameter("edge_block", _fill(rows.map(func(r): return Vector4(r.borda.bloco[0], r.borda.bloco[1], r.borda.bloco[2], r.borda.bloco[3])), Vector4.ONE))
	mat.set_shader_parameter("edge_grain", _fill(rows.map(func(r): return Vector2(r.borda.grao[0], r.borda.grao[1])), Vector2.ONE))
	var small := Image.create(1, 1, false, Image.FORMAT_L8)
	if mask:
		small = mask.duplicate()
		small.resize(maxi(mask.get_width() / STEP, 1), maxi(mask.get_height() / STEP, 1), Image.INTERPOLATE_NEAREST)
		mat.set_shader_parameter("noise_map", noise_map())
		mat.set_shader_parameter("border_map", ImageTexture.create_from_image(border_map(small, mask)))
	mat.set_shader_parameter("tint_map", tint_map(rows, small))

# Sorteios que o shader lê em vez de calcular (sempre os mesmos)
static func noise_map() -> ImageTexture:
	var rng := RandomNumberGenerator.new()
	rng.seed = 22
	var px := PackedByteArray()
	for i in NOISE * NOISE * 4:
		px.append(rng.randi() & 255)
	return ImageTexture.create_from_image(Image.create_from_data(NOISE, NOISE, false, Image.FORMAT_RGBA8, px))

# completa a lista até o tamanho das do shader
static func _fill(values: Array, rest) -> Array:
	while values.size() < 15:
		values.append(rest)
	return values

# Quais dois biomas se encontram perto de cada bloco de STEP tiles (r, g; 0 = longe):
# só ali o shader mistura. Bloco misturado = a média do índice não bate com a amostra.
static func border_map(small: Image, mask: Image) -> Image:
	var mean: Image = mask.duplicate()
	mean.resize(small.get_width(), small.get_height(), Image.INTERPOLATE_LANCZOS)
	var ids := small.get_data()
	var avg := mean.get_data()
	var w := small.get_width()
	var h := small.get_height()
	var near := Image.create(w, h, false, Image.FORMAT_L8)
	for i in ids.size():
		var x := i % w
		var y := i / w
		if avg[i] != ids[i] or (x + 1 < w and ids[i + 1] != ids[i]) or (y + 1 < h and ids[i + w] != ids[i]):
			near.fill_rect(Rect2i(x - 1, y - 1, 4, 4).intersection(Rect2i(0, 0, w, h)), Color.WHITE)
	var flag := near.get_data()
	var out := PackedByteArray()
	out.resize(ids.size() * 2)
	for i in ids.size():
		if flag[i] == 0:
			continue
		out[i * 2] = ids[i]
		out[i * 2 + 1] = _other(ids, i % w, i / w, w, h)
	return Image.create_from_data(w, h, false, Image.FORMAT_RG8, out)

# o bioma diferente mais perto do bloco (o próprio, se não houver)
static func _other(ids: PackedByteArray, x: int, y: int, w: int, h: int) -> int:
	var own := ids[y * w + x]
	for d in NEAR:
		var a: int = x + d.x
		var b: int = y + d.y
		if a >= 0 and b >= 0 and a < w and b < h and ids[b * w + a] != own:
			return ids[b * w + a]
	return own

static func tint_map(rows: Array, small: Image) -> Texture2DArray:
	var ids := small.get_data()
	var size := small.get_size()
	var images: Array[Image] = []
	for path in LAYERS:
		var colors := PackedInt32Array()
		for r in rows:
			var v = r[path[0]][path[1]]
			colors.append(Color(v[path[2]] if path.size() > 2 else v).to_abgr32())
		var px := PackedInt32Array()
		px.resize(ids.size())
		for i in ids.size():
			px[i] = colors[ids[i]]
		var img := Image.create_from_data(size.x, size.y, false, Image.FORMAT_RGBA8, px.to_byte_array())
		img.resize(maxi(size.x / BLUR, 1), maxi(size.y / BLUR, 1), Image.INTERPOLATE_LANCZOS)
		img.resize(size.x, size.y, Image.INTERPOLATE_CUBIC)
		images.append(img)
	var tex := Texture2DArray.new()
	tex.create_from_images(images)
	return tex
