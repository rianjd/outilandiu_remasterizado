extends Node
# Prancha do ambiente: uma cena montada por bioma com o shader do jogo (chão, estrada,
# rio, margem) e as peças de images/pack. Roda pela cena de prints: PRANCHA=<saída.png>.
const T := 16
const CELLS := Vector2i(40, 24)
const LONG := Vector2i(80, 20)
const PAD := Vector2i(80, 62)            # mundo em volta da transição: o mapa de cores borra em blocos de 48 tiles
const BIOMES := ["grass", "forest", "meadow", "darkwood", "cursed", "hills", "redland", "desert", "ash", "lava", "rock", "snow", "swamp", "peak"]
const SHOW := ["forest", "meadow", "darkwood", "cursed", "hills", "redland", "desert", "ash", "rock", "snow", "swamp", "grass"]
const NAMES := {"forest": "Floresta", "meadow": "Campo", "darkwood": "Mata sombria", "cursed": "Terra amaldiçoada", "hills": "Colinas", "redland": "Terra vermelha",
	"desert": "Deserto", "ash": "Cinzas", "rock": "Rocha", "snow": "Neve", "swamp": "Pântano", "grass": "Grama (como está)"}
const BORDERS := [["forest", "snow"], ["grass", "desert"], ["meadow", "darkwood"], ["rock", "ash"], ["redland", "snow"], ["cursed", "swamp"]]
const HOUSES := {"forest": "eterna", "cursed": "mare", "desert": "areal", "swamp": "raiz"}
# [tipo, índice, x, y] em px: posições iguais em todas as cenas
const PIECES := [
	["tree", 0, 50, 356], ["tree", 1, 330, 130], ["tree", 2, 250, 352], ["tree", 3, 600, 150], ["tree", 0, 632, 340], ["tree", 1, 20, 110],
	["bush", 0, 300, 215], ["bush", 1, 215, 150], ["bush", 2, 130, 350], ["bush", 3, 372, 262], ["bush", 0, 560, 130], ["bush", 1, 630, 240], ["bush", 0, 60, 215],
	["rock", 0, 345, 330], ["rock", 1, 268, 95], ["rock", 2, 612, 262], ["rock", 3, 184, 372], ["rock", 4, 318, 262], ["rock", 5, 226, 230], ["rock", 5, 606, 372], ["rock", 4, 20, 250],
]
var _json := {}

func run(out: String) -> void:
	var cols := 2
	var gap := 8
	var cell := CELLS * T
	var rows := ceili(SHOW.size() / float(cols))
	var board := Image.create(cell.x * cols + gap, rows * (cell.y + gap) + LONG.y * T, false, Image.FORMAT_RGBA8)
	board.fill(Color("d6d2c8"))
	for i in SHOW.size():
		var img := await _scene(CELLS, func(_c): return BIOMES.find(SHOW[i]), _river, _road, SHOW[i], Vector2i.ZERO)
		board.blit_rect(img, Rect2i(Vector2i.ZERO, cell), Vector2i((i % cols) * (cell.x + gap), (i / cols) * (cell.y + gap)))
	var two := func(c: Vector2): return BIOMES.find("forest" if c.x + sin(c.y * 0.7) * 1.5 < LONG.x * 0.5 else "snow")
	var long_img := await _scene(LONG, two, func(c: Vector2): return absf(c.y - 10.5 - sin(c.x * 0.13) * 3.5) - 3.6, func(_c): return 99.0, "", PAD)
	board.blit_rect(long_img, Rect2i(Vector2i.ZERO, LONG * T), Vector2i(gap / 2, rows * (cell.y + gap)))
	board.save_png(out)
	print("shot prancha ", out, " ", board.get_size())

# seis divisas, com estrada cruzando e as árvores de cada lado
func run_borders(out: String) -> void:
	var cell := CELLS * T
	var board := Image.create(cell.x * 2 + 8, 3 * (cell.y + 8), false, Image.FORMAT_RGBA8)
	board.fill(Color("d6d2c8"))
	for i in BORDERS.size():
		var pair: Array = BORDERS[i]
		var side := func(c: Vector2): return BIOMES.find(pair[0] if c.x + c.y * 0.35 + sin(c.y * 0.5) * 1.5 < 24.0 else pair[1])
		var img := await _scene(CELLS, side, func(_c): return 4.0, _road, "", Vector2i.ZERO, func(root): _border_pieces(root, pair))
		board.blit_rect(img, Rect2i(Vector2i.ZERO, cell), Vector2i((i % 2) * (cell.x + 8), (i / 2) * (cell.y + 8)))
	board.save_png(out)
	print("shot divisas ", out)

func _border_pieces(root: Node2D, pair: Array) -> void:
	for i in 2:
		var flora: Dictionary = BiomeAmbience.table()[pair[i]].flora
		var trees := _trees(pair[i], flora)
		for p in [[0, 60, 150], [1, 90, 350], [2, 200, 120]]:
			_put(root, "trees", trees[p[0] % trees.size()], Vector2(p[1] + i * 380, p[2]), true)
	_tag(root, NAMES[pair[0]] + " e " + NAMES[pair[1]])

func _river(c: Vector2) -> float:
	return absf(c.x - 29.5 + sin(c.y * 0.28) * 2.2 - c.y * 0.1) - 3.4

func _road(c: Vector2) -> float:
	return absf(c.y - 14.6 + c.x * 0.16 + sin(c.x * 0.32) * 1.8) - 1.7

func _mask(size: Vector2i, pad: Vector2i, f: Callable) -> Image:
	var img := Image.create(size.x, size.y, false, Image.FORMAT_L8)
	for y in size.y:
		for x in size.x:
			img.set_pixel(x, y, _gray(f.call(Vector2(x + 0.5, y + 0.5) - Vector2(pad))))
	return img

func _gray(v: float) -> Color:
	var g := clampf(v, 0, 255) / 255.0
	return Color(g, g, g)

func _scene(size: Vector2i, biome: Callable, river: Callable, road: Callable, name_: String, pad: Vector2i, extra := Callable()) -> Image:
	var vp := SubViewport.new()
	vp.size = size * T
	vp.canvas_transform = Transform2D(0.0, Vector2(-pad * T))
	size += pad * 2
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	add_child(vp)
	_ground(vp, size, pad, biome, river, road)
	var ys := Node2D.new()
	ys.y_sort_enabled = true
	vp.add_child(ys)
	if name_ != "":
		_pieces(ys, name_)
		_tag(vp, NAMES[name_])
	if extra.is_valid():
		extra.call(ys)
	for i in 4:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var img := vp.get_texture().get_image()
	img.convert(Image.FORMAT_RGBA8)
	vp.queue_free()
	return img

func _tag(root: Node, text: String) -> void:
	var tag := Label.new()
	tag.text = " " + text + " "
	var box := StyleBoxFlat.new()
	box.bg_color = Color("1e1a22")
	tag.add_theme_stylebox_override("normal", box)
	var font := SystemFont.new()
	font.font_names = ["DejaVu Sans"]
	tag.add_theme_font_override("font", font)
	tag.add_theme_font_size_override("font_size", 12)
	tag.z_index = 5
	root.add_child(tag)

func _ground(vp: SubViewport, size: Vector2i, pad: Vector2i, biome: Callable, river: Callable, road: Callable) -> ColorRect:
	var mat := ShaderMaterial.new()
	mat.shader = ChunkStreamer.GROUND_SHADER
	var mask := _mask(size, pad, func(c): return biome.call(c) + 1)
	var params := {
		"grass_tex": ChunkStreamer.GRASS_TEX, "beach_decor": ChunkStreamer.BEACH_DECOR, "water_fm": ChunkStreamer.WATER_FM,
		"has_water_fm": true, "has_water": true, "water_cells": Vector2(size), "water_range": Vector2(-16, 4),
		"water_sdf": ImageTexture.create_from_image(_mask(size, pad, func(c): return (river.call(c) + 16.0) * 255.0 / 20.0)),
		"snow_tex": ChunkStreamer.SNOW_TEX, "biome_mask": ImageTexture.create_from_image(mask),
		"height_map": ImageTexture.create_from_image(_mask(size, pad, func(_c): return 100)), "biome_atlas": ChunkStreamer.BIOME_ATLAS,
		"trail_mask": ImageTexture.create_from_image(_mask(size, pad, func(c): return clampf(0.5 - road.call(c) * 0.6, 0, 1) * 255.0 if river.call(c) > 0.6 else 0.0)),
		"has_trail": true, "has_biome": true,
	}
	for b in ["grass", "snow", "lava", "peak", "ash"]:
		params["b_" + b] = BIOMES.find(b) + 1
	for k in params:
		mat.set_shader_parameter(k, params[k])
	BiomeAmbience.apply(mat, PackedStringArray(BIOMES), mask)
	var ground := ColorRect.new()
	ground.size = size * T
	ground.color = Color8(128, 157, 73)
	ground.material = mat
	vp.add_child(ground)
	return ground

func _variants(sheet: String) -> Array:
	if not _json.has(sheet):
		_json[sheet] = JSON.parse_string(FileAccess.get_file_as_string("res://images/pack/%s.json" % sheet)).variants
	return _json[sheet]

func _pieces(root: Node2D, b: String) -> void:
	var flora: Dictionary = BiomeAmbience.table()[b].flora
	var trees := _trees(b, flora)
	for p in PIECES:
		match p[0]:
			"tree":
				_put(root, "trees", trees[p[1] % trees.size()], Vector2(p[2], p[3]), true)
			"bush":
				_put(root, "fm", _find("fm", flora.arbustos + str(p[1])), Vector2(p[2], p[3]), false)
			"rock":
				_put(root, "fm", _find("fm", "pedra_%s%d" % [b, p[1]]), Vector2(p[2], p[3]), false)
	if HOUSES.has(b):
		var hs := _variants("houses_" + HOUSES[b]).duplicate()
		hs.sort_custom(func(x, y): return x.rect[2] * x.rect[3] < y.rect[2] * y.rect[3])
		_put(root, "houses_" + HOUSES[b], hs[0], Vector2(120, 168), false)
	var human := Sprite2D.new()
	human.texture = load("res://images/sprites/dude.png")
	human.region_enabled = true
	human.region_rect = Rect2(0, 0, 80, 79)
	human.position = Vector2(205, 200)
	human.offset.y = -20
	root.add_child(human)

func _trees(b: String, flora: Dictionary) -> Array:
	return _variants("trees").filter(func(v): return v.id.begins_with(flora.arvores + "_") and (b != "snow" or v.id.trim_prefix("snow_tree").trim_prefix("snow_pine").to_int() >= 10))

func _find(sheet: String, id: String) -> Dictionary:
	for v in _variants(sheet):
		if v.id == id:
			return v
	return {}

func _put(root: Node2D, sheet: String, v: Dictionary, at: Vector2, shadow: bool) -> void:
	if v.is_empty():
		return
	if shadow:
		var sh := Sprite2D.new()
		sh.texture = ChoppableTree._shadow_texture()
		sh.scale = Vector2.ONE * v.rect[2] * 0.62 / 64.0
		sh.position = at
		sh.z_index = -1
		root.add_child(sh)
	var s := Sprite2D.new()
	s.texture = load("res://images/pack/%s.png" % sheet)
	s.region_enabled = true
	s.region_rect = Rect2(v.rect[0], v.rect[1], v.rect[2], v.rect[3])
	s.centered = false
	s.offset = -Vector2(v.base[0], v.base[1])
	s.position = at
	root.add_child(s)
