extends CanvasLayer
class_name WorldMap
# Mapa do continente (tecla M). É um ITEM: sem o Mapa na mochila, não abre.
# Folha velha: a prévia do continente (world_data/.../preview.png) passa por
# shaders (papel + tinta sépia), nada de textura grande salva em cena.
# Mostra o jogador, as vilas, as regiões já vistas, os lugares das missões
# ativas, os fatos com "map" (?), os "?" e "!" dos moradores (Marcas.no_mapa), as
# marcas do jogador e o destino.
#
# Controles (com o mapa aberto):
#   roda do mouse / + -  zoom        arrastar / setas / WASD  mover
#   clique               ver o lugar  botão direito           pôr/tirar marca
#   Enter / clique duplo destino        Del                     apagar a marca escolhida
#   C ou Espaço          centralizar  M ou Esc                fechar
#
# Regiões vistas: grade de células (SEEN_CELL px do mundo) revelada em volta do
# jogador; o que não foi visto fica só esboçado. Com destino marcado, uma seta
# em volta do jogador aponta para ele até chegar.
#
# Log/matriz (PlayerLog): "map_open", "map_mark" / "map_unmark" {x, y},
# "map_dest" / "map_dest_clear" {x, y}, "map_arrive" {x, y}.
# Save (GameData): map_marks, map_dest, map_seen. NPCs não reagem a isso.

const KEY := KEY_M
const ZOOM_MIN := 1.0
const TILE := 16.0             # px do mundo
const TILE_MAX := 5.0          # px de tela por tile no zoom máximo (vale para qualquer tamanho de mundo)
const HOUSES_BIG := 3.2        # px de tela por tile: ícone de casa em tamanho cheio
const HOUSES_FROM := 1.4       # px de tela por tile: daí em diante desenha as casas
const AREA_NAMED := 40.0       # px de tela: daí em diante a mancha ganha legenda
const AREA_MIN := 8.0          # px de tela: a mancha nunca fica menor que isso
const SINAL_JUNTO := 20.0      # px de tela: sinais mais perto que isto viram um grupo
const ZOOM_STEP := 1.25
const PAN_SPEED := 700.0       # px de tela por segundo (setas/WASD)
const DRAG_START := 4.0        # px até o clique virar arrasto
const PICK_RADIUS := 12.0      # px de tela para escolher um ponto
const SEEN_CELL := 256.0       # px do mundo por célula de região vista
const SEEN_RADIUS := 2.5       # células reveladas em volta do jogador
const SEEN_EVERY := 0.4        # s entre revelações
const MAX_MARKS := 64          # passou disso, a marca mais velha some
const ARRIVE_DIST := 48.0      # px do mundo: chegou ao destino
const ARROW_MIN_DIST := 200.0  # px do mundo: perto assim a seta some
const VILLAGE_NAMES_ZOOM := 2.0
const INK := Color(0.27, 0.18, 0.10)
const INK_FADED := Color(0.36, 0.26, 0.16, 0.6)
const RED_INK := Color(0.52, 0.17, 0.10)
const BLUE_INK := Color(0.24, 0.29, 0.36)
const PAPER := Color(0.84, 0.77, 0.62)
const SYMBOLS := "res://images/ui/mapa_simbolos"
const SYMBOL_GAP := 25.0       # px de tela entre símbolos de paisagem
const ROADS_UNTIL := 2.0      # px de tela por tile
const ROAD_STEP := 6.0         # px de tela entre pontos do traço

var player: Node2D
var quests: QuestSystem
var _root: Control
var _paper: ColorRect
var _view: Control
var _terrain: Control
var _under: Control                  # estradas de longe
var _art: Control                    # árvores, montanhas e casas, embaixo da névoa
var _art_top: Control                # casas das manchas de busca, por cima da névoa
var _fog: Control                    # o que ainda não foi explorado: opaco
var _marks: Control
var _info: Label
var _compass: Control
var _tex: Texture2D
var _tex_size := Vector2(1024, 800)
var _world_size := Vector2.ONE
var _open := false
var _zoom := 3.0
var _center := Vector2.ZERO          # ponto da prévia (px) no meio da vista
var _drag_from := Vector2.INF
var _dragged := false
var _sel: Dictionary = {}            # ponto escolhido: {kind, world, name, index}
var _sinais: Array = []              # "?" e "!" (Marcas.no_mapa), refeitos ao abrir e quando a missão muda
var _seen_img: Image
var _seen_tex: ImageTexture
var _seen_t := 0.0
var _biome: Image                    # bioma por tile (índice + 1)
var _roads: Array = []                # {pts, main, box}: estradas do mundo, em px
var _ways: Image                     # estradas e ruas, 0 a 1 por tile

func setup(p: Node2D, qs: QuestSystem) -> void:
	player = p
	quests = qs
	layer = 30
	process_mode = Node.PROCESS_MODE_ALWAYS
	var m: Dictionary = GameData.world_manifest()
	var ts := float(m.get("tile_size", 16))
	_world_size = Vector2(float(m.get("width", 2048)) * ts, float(m.get("height", 1600)) * ts)
	var path := GameData.world_dir().path_join("preview.png")
	if ResourceLoader.exists(path):
		_tex = load(path)
		_tex_size = _tex.get_size()
	for r in m.get("roads", []):
		var pts := PackedVector2Array(Array(r.pts).map(func(q): return Vector2(float(q[0]), float(q[1]))))
		var box := Rect2(pts[0], Vector2.ZERO)
		for q in pts:
			box = box.expand(q)
		_roads.append({"pts": pts, "main": bool(r.get("main", false)), "box": box})
	_load_seen()
	if _sym.is_empty():
		_sym = JSON.parse_string(FileAccess.get_file_as_string(SYMBOLS + ".json"))
		_sym_tex = load(SYMBOLS + ".png")
		_flora = JSON.parse_string(FileAccess.get_file_as_string("res://data/ui/mapa.json")).biomas
	_build()
	reveal(_player_pos())
	if quests:
		quests.changed.connect(func(_q):
			if _open:
				_marca_gente()
				_refresh())

# ─── Montagem ────────────────────────────────────────────────────────────────

func _build() -> void:
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.visible = false
	add_child(_root)
	var dim := ColorRect.new()
	dim.color = Color(0.05, 0.03, 0.02, 0.7)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.add_child(dim)
	_paper = ColorRect.new()
	_paper.set_anchors_preset(Control.PRESET_FULL_RECT)
	_set_margins(_paper, 18, 14, -18, -14)
	_paper.material = _shader("res://scenes/ui/map_paper.gdshader")
	_root.add_child(_paper)
	_view = Control.new()
	_view.set_anchors_preset(Control.PRESET_FULL_RECT)
	_set_margins(_view, 32, 28, -32, -28)      # a moldura queimada cobre a beira
	_view.clip_contents = true
	_view.mouse_filter = Control.MOUSE_FILTER_STOP
	_view.gui_input.connect(_on_view_input)
	_root.add_child(_view)
	_terrain = _layer(_draw_terrain, _shader("res://scenes/ui/map_ink.gdshader"))
	var data: WorldData = quests.world.streamer.data
	_ink_set("agua", data.grid_texture("water"))
	_ink_set("agua_faixa", Vector2(data.water_min, data.water_max))
	_biome = data.grid_image("biome")
	_ways = _all_ways(data)
	_ink_set("trilha", ImageTexture.create_from_image(_ways))
	_ink_set("bioma", ImageTexture.create_from_image(_biome))
	_ink_set("aguada", PackedColorArray(Array(data.biomes).map(func(b): return Color(str(_flora.get(b, {}).get("aguada", "#998866"))))))
	_art = _layer(func(): _draw_symbols(); _draw_houses(_art))
	_under = _layer(_draw_roads)
	_fog = _layer(func(): _fog.draw_texture_rect(_seen_tex, _map_rect(), false), _shader("res://scenes/ui/map_fog.gdshader"))
	_art_top = _layer(func(): _draw_houses(_art_top, features().filter(func(f): return f.kind == "quest")))
	_marks = _layer(_draw_marks)
	_view.resized.connect(_refresh)
	var frame := ColorRect.new()
	frame.set_anchors_preset(Control.PRESET_FULL_RECT)
	_set_margins(frame, 18, 14, -18, -14)
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	frame.material = _shader("res://scenes/ui/map_paper.gdshader")
	(frame.material as ShaderMaterial).set_shader_parameter("so_moldura", true)
	_bake_sheet([_paper.material, frame.material, _fog.material])
	_root.add_child(frame)
	_place_text(_ink_label("Mapa do Continente", 24, HORIZONTAL_ALIGNMENT_CENTER), Control.PRESET_CENTER_TOP, 30)
	_info = _ink_label("", 16, HORIZONTAL_ALIGNMENT_CENTER)
	_place_text(_info, Control.PRESET_CENTER_BOTTOM, -50)
	var hint := _ink_label("Roda: zoom  ·  Arrastar: mover  ·  Clique: ver  ·  Direito: marca  ·  Enter: destino  ·  C: centro  ·  M: fechar", 12, HORIZONTAL_ALIGNMENT_CENTER)
	hint.modulate.a = 0.7
	_place_text(hint, Control.PRESET_CENTER_BOTTOM, -32)
	# seta do destino: fica fora do mapa (aparece com o mapa fechado)
	_compass = Control.new()
	_compass.set_anchors_preset(Control.PRESET_FULL_RECT)
	_compass.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_compass.draw.connect(_draw_compass)
	add_child(_compass)

# Estradas do mundo com as ruas de cada cidade (TownFloor) por cima, na mesma grade de tiles
func _all_ways(data: WorldData) -> Image:
	var out := data.grid_image("trail")
	for v in data.manifest.get("villages", {}).values():
		var m: Dictionary = v.get("ruas", {})
		if m.is_empty():
			continue
		var raw := FileAccess.get_file_as_bytes(data.dir.path_join(m.file)).decompress(int(m.w) * int(m.h) * 4, FileAccess.COMPRESSION_DEFLATE)
		var town := Image.create_from_data(int(m.w), int(m.h), false, Image.FORMAT_RGBA8, raw)
		town.convert(Image.FORMAT_R8)
		var tiles := Vector2i(int(m.w), int(m.h)) * int(m.cell) / data.tile_size
		town.resize(tiles.x, tiles.y, Image.INTERPOLATE_BILINEAR)
		town = Image.create_from_data(tiles.x, tiles.y, false, Image.FORMAT_L8, town.get_data())
		out.blit_rect(town, Rect2i(Vector2i.ZERO, tiles), Vector2i(int(m.x), int(m.y)) / data.tile_size)
	return out

# a folha velha é cara de calcular: desenha uma vez numa textura e refaz só se a tela mudar
func _bake_sheet(mats: Array) -> void:
	var vp := SubViewport.new()
	vp.disable_3d = true
	var rect := ColorRect.new()
	rect.material = _shader("res://scenes/ui/map_folha.gdshader")
	vp.add_child(rect)
	add_child(vp)
	for m in mats:
		m.set_shader_parameter("folha", vp.get_texture())
	var redo := func():
		if _paper.size.x < 1.0 or _paper.size.y < 1.0:
			return
		vp.size = Vector2i(_paper.size)
		rect.size = _paper.size
		rect.material.set_shader_parameter("size", _paper.size)
		vp.render_target_update_mode = SubViewport.UPDATE_ONCE
		for m in mats:
			m.set_shader_parameter("folha_size" if m == _fog.material else "size", _paper.size)
	_paper.resized.connect(redo)
	redo.call()

func _layer(draw_fn: Callable, mat: Material = null) -> Control:
	var c := Control.new()
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	c.material = mat
	c.draw.connect(draw_fn)
	_view.add_child(c)
	return c

func _ink_set(k: String, v) -> void:
	(_terrain.material as ShaderMaterial).set_shader_parameter(k, v)

# texto a tinta direto na folha
func _place_text(l: Label, where: Control.LayoutPreset, y: float) -> void:
	l.set_anchors_preset(where)
	l.grow_horizontal = Control.GROW_DIRECTION_BOTH
	l.grow_vertical = Control.GROW_DIRECTION_BEGIN if y < 0.0 else Control.GROW_DIRECTION_END
	l.offset_top = y
	l.offset_bottom = y
	_root.add_child(l)

func _shader(path: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load(path)
	return m

func _set_margins(c: Control, l: float, t: float, r: float, b: float) -> void:
	c.offset_left = l
	c.offset_top = t
	c.offset_right = r
	c.offset_bottom = b

func _ink_label(text: String, size: int, align: HorizontalAlignment) -> Label:
	var l := Label.new()
	l.text = text
	l.horizontal_alignment = align
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", INK)
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0))
	l.add_theme_constant_override("outline_size", 0)
	return l

# ─── Abrir / fechar ──────────────────────────────────────────────────────────

func has_map() -> bool:
	return player != null and player.has_method("item_count") and int(player.item_count(ItemConfig.ID.MAPA)) > 0

func is_open() -> bool:
	return _open

func toggle() -> void:
	if _open:
		close()
		return
	if get_tree().paused:
		return
	if not has_map():
		get_tree().call_group("hud", "show_toast", "Você não tem um mapa.")
		return
	_open = true
	_root.visible = true
	_compass.queue_redraw()
	get_tree().paused = true
	PlayerLog.add("map_open")
	reveal(_player_pos())
	_sel = {}
	_info.text = ""
	_marca_gente()
	center_on(_player_pos())

func _marca_gente() -> void:
	_sinais = quests.npcs.marcas.no_mapa(is_seen) if quests and quests.npcs else []

func close() -> void:
	_open = false
	_root.visible = false
	_drag_from = Vector2.INF
	get_tree().paused = false

# ─── Vista: zoom e deslocamento ──────────────────────────────────────────────

func zoom_level() -> float:
	return _zoom

func _scale() -> float:
	return minf(_view.size.x / _tex_size.x, _view.size.y / _tex_size.y) * _zoom

func to_view(world_p: Vector2) -> Vector2:
	return _view.size * 0.5 + (world_p / _world_size * _tex_size - _center) * _scale()

func to_world(view_p: Vector2) -> Vector2:
	return ((view_p - _view.size * 0.5) / _scale() + _center) / _tex_size * _world_size

func center_on(world_p: Vector2) -> void:
	_center = world_p / _world_size * _tex_size
	_refresh()

# Zoom mantendo o ponto view_p (px da vista) parado na tela
func zoom_at(view_p: Vector2, factor: float) -> void:
	var tex_p := to_world(view_p) / _world_size * _tex_size
	_zoom = clampf(_zoom * factor, ZOOM_MIN, maxf(ZOOM_MIN, _zoom * TILE_MAX / _px(TILE)))
	_center = tex_p - (view_p - _view.size * 0.5) / _scale()
	_refresh()

func pan(screen_delta: Vector2) -> void:
	_center -= screen_delta / _scale()
	_refresh()

# Mantém a folha dentro da vista; no eixo em que o mapa todo cabe, centraliza
func _clamp_center() -> void:
	var half := _view.size * 0.5 / _scale()
	for ax in 2:
		if half[ax] * 2.0 >= _tex_size[ax]:
			_center[ax] = _tex_size[ax] * 0.5
		else:
			_center[ax] = clampf(_center[ax], half[ax], _tex_size[ax] - half[ax])

func _refresh() -> void:
	if _view == null or _view.size.x <= 0.0:
		return
	_clamp_center()
	_ink_set("tile_px", _px(TILE))
	for c in [_terrain, _under, _art, _fog, _art_top]:
		c.queue_redraw()
	_marks.queue_redraw()

# ─── Entrada ─────────────────────────────────────────────────────────────────

func _input(event: InputEvent) -> void:
	if not event is InputEventKey or not event.pressed or event.echo:
		return
	var k: int = event.physical_keycode
	if k == KEY:
		toggle()
	elif not _open:
		return
	elif event.is_action_pressed("pause"):
		close()
	elif k in [KEY_EQUAL, KEY_PLUS, KEY_KP_ADD]:
		zoom_at(_view.size * 0.5, ZOOM_STEP)
	elif k in [KEY_MINUS, KEY_KP_SUBTRACT]:
		zoom_at(_view.size * 0.5, 1.0 / ZOOM_STEP)
	elif k in [KEY_C, KEY_SPACE]:
		center_on(_player_pos())
	elif k in [KEY_ENTER, KEY_KP_ENTER]:
		if _sel.has("world"):
			set_dest(_sel.world)
	elif k in [KEY_DELETE, KEY_BACKSPACE]:
		if str(_sel.get("kind", "")) == "mark":
			remove_mark(int(_sel.index))
	elif k in [KEY_LEFT, KEY_RIGHT, KEY_UP, KEY_DOWN, KEY_W, KEY_A, KEY_S, KEY_D]:
		pass   # deslocamento contínuo em _process
	else:
		return
	get_viewport().set_input_as_handled()

func _on_view_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed:
		match event.button_index:
			MOUSE_BUTTON_WHEEL_UP:
				zoom_at(event.position, ZOOM_STEP)
			MOUSE_BUTTON_WHEEL_DOWN:
				zoom_at(event.position, 1.0 / ZOOM_STEP)
			MOUSE_BUTTON_RIGHT:
				mark_at(event.position)
			MOUSE_BUTTON_LEFT:
				_drag_from = event.position
				_dragged = false
				if event.double_click:
					click_at(event.position)
					set_dest(_sel.world)
					_drag_from = Vector2.INF
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if _drag_from != Vector2.INF and not _dragged:
			click_at(event.position)
		_drag_from = Vector2.INF
	elif event is InputEventMouseMotion and _drag_from != Vector2.INF:
		if _dragged or event.position.distance_to(_drag_from) > DRAG_START:
			_dragged = true
			pan(event.relative)

func _process(delta: float) -> void:
	if _open:
		var dir := Vector2(
			float(_key(KEY_RIGHT) or _key(KEY_D)) - float(_key(KEY_LEFT) or _key(KEY_A)),
			float(_key(KEY_DOWN) or _key(KEY_S)) - float(_key(KEY_UP) or _key(KEY_W)))
		if dir != Vector2.ZERO:
			pan(-dir * PAN_SPEED * delta)
		return
	if get_tree().paused:
		return
	_seen_t += delta
	if _seen_t >= SEEN_EVERY:
		_seen_t = 0.0
		reveal(_player_pos())
	if not GameData.map_dest.is_empty():
		_check_arrival()
		_compass.queue_redraw()

func _key(k: Key) -> bool:
	return Input.is_physical_key_pressed(k)

# ─── Pontos do mapa: escolher, marcar, destino ───────────────────────────────

# Tudo que se pode clicar, em coordenadas do mundo (a ordem é a de desenho)
func features() -> Array:
	var out: Array = []
	var vs = GameData.world_manifest().get("villages", {})
	if vs is Dictionary:
		for id in vs:
			var c = vs[id].get("center", [0, 0])
			if not is_seen(Vector2(float(c[0]), float(c[1]))):
				continue          # não explorei: o mapa não sabe que há vila ali
			var city := str(vs[id].get("kind", "")) == "city"
			out.append({"kind": "city" if city else "village", "world": Vector2(float(c[0]), float(c[1])), "name": WorldMemory.place_name(str(id))})
	for fid in GameData.knows:
		var f: Dictionary = _fact(str(fid))
		var mp = f.get("map")
		if mp is Dictionary and mp.has("x"):
			out.append({"kind": "fact", "world": Vector2(float(mp.x), float(mp.y)), "name": str(f.get("title", "Pista"))})
	if quests:
		for qid in quests.active_ids():
			var title := quests.display_title(qid)
			for a in quests.search_areas(qid):
				out.append({"kind": "quest", "world": a.world, "r": a.r, "main": qid == quests.tracked(), "what": a.what,
					"name": title + (" · " + a.what if a.what != "" else "")})
		for a in quests.manchas_de_chamada():       # ouviu falar: a mancha, sem missão
			out.append({"kind": "quest", "world": a.world, "r": a.r, "main": quests.tracked() == "", "what": a.what, "name": a.what})
	for s in _sinais:
		out.append({"kind": "sinal", "world": s.world, "r": s.r, "m": s.m, "anel": s.anel, "name": s.name, "qid": s.qid})
	for i in GameData.map_marks.size():
		var mk = GameData.map_marks[i]
		out.append({"kind": "mark", "world": Vector2(float(mk[0]), float(mk[1])), "name": "Sua marca", "index": i})
	if not GameData.map_dest.is_empty():
		out.append({"kind": "dest", "world": _dest(), "name": "Destino marcado"})
	if player:
		out.append({"kind": "player", "world": _player_pos(), "name": "Você está aqui"})
	return out

# O ponto mais perto de view_p (px da vista), dando preferência ao de cima;
# kinds limita os tipos aceitos (vazio = todos)
func pick(view_p: Vector2, kinds: Array = []) -> Dictionary:
	var best: Dictionary = {}
	var best_d := PICK_RADIUS
	var list := features()
	for i in range(list.size() - 1, -1, -1):
		if not kinds.is_empty() and not list[i].kind in kinds:
			continue
		var d := to_view(list[i].world).distance_to(view_p)
		if d < _px(float(list[i].get("r", 0.0))):
			d = minf(d, PICK_RADIUS - 0.01)     # dentro da mancha vale, mas um ponto em cima ganha
		if d < best_d:
			best_d = d
			best = list[i]
	return best

func click_at(view_p: Vector2) -> Dictionary:
	_sel = pick(view_p)
	if _sel.is_empty():
		_sel = {"kind": "spot", "world": to_world(view_p), "name": ""}
	_info.text = _describe(_sel)
	_marks.queue_redraw()
	return _sel

func mark_at(view_p: Vector2) -> void:
	var p := pick(view_p, ["mark"])
	if not p.is_empty():
		remove_mark(int(p.index))
		return
	var w := to_world(view_p)
	if GameData.map_marks.size() >= MAX_MARKS:
		GameData.map_marks.pop_front()
	GameData.map_marks.append([roundf(w.x), roundf(w.y)])
	PlayerLog.add("map_mark", {"x": roundf(w.x), "y": roundf(w.y)})
	_sel = {"kind": "mark", "world": w, "name": "Sua marca", "index": GameData.map_marks.size() - 1}
	_info.text = _describe(_sel)
	_marks.queue_redraw()

func remove_mark(i: int) -> void:
	if i < 0 or i >= GameData.map_marks.size():
		return
	var mk = GameData.map_marks[i]
	GameData.map_marks.remove_at(i)
	PlayerLog.add("map_unmark", {"x": float(mk[0]), "y": float(mk[1])})
	_sel = {}
	_info.text = ""
	_marks.queue_redraw()

# Marca o destino; marcar de novo o mesmo ponto tira o destino
func set_dest(world_p: Vector2) -> void:
	var same := not GameData.map_dest.is_empty() and _dest().distance_to(world_p) < PICK_RADIUS / _scale() * _world_size.x / _tex_size.x
	if same:
		GameData.map_dest = []
		PlayerLog.add("map_dest_clear", {"x": roundf(world_p.x), "y": roundf(world_p.y)})
		_info.text = "Destino desmarcado."
	else:
		GameData.map_dest = [roundf(world_p.x), roundf(world_p.y)]
		PlayerLog.add("map_dest", {"x": roundf(world_p.x), "y": roundf(world_p.y)})
		_info.text = "Destino marcado: " + _place_of(world_p)
	_marks.queue_redraw()
	_compass.queue_redraw()

func _dest() -> Vector2:
	return Vector2(float(GameData.map_dest[0]), float(GameData.map_dest[1]))

func _check_arrival() -> void:
	var d := _dest()
	if _player_pos().distance_to(d) > ARRIVE_DIST:
		return
	GameData.map_dest = []
	PlayerLog.add("map_arrive", {"x": d.x, "y": d.y})
	get_tree().call_group("hud", "show_toast", "Você chegou ao destino marcado.")

func _describe(f: Dictionary) -> String:
	var w: Vector2 = f.world
	var kind := str(f.kind)
	var dist := "a %d passos daqui" % int(_player_pos().distance_to(w) / 16.0)
	var lines := {
		"city": "%s, cidade" % f.name,
		"village": "%s, vila" % f.name,
		"fact": "Pista: %s" % f.name,
		"quest": "Procure por aqui: %s" % f.name,
		"mark": "Sua marca · %s" % _place_of(w),
		"sinal": ("Missão: %s" if f.get("m") == "!" else "Tem algo a pedir: %s") % f.name,
		"dest": "Destino · %s" % _place_of(w),
		"player": "Você está aqui · %s" % _place_of(w),
		"spot": _place_of(w),
	}
	var text := str(lines.get(kind, f.name))
	if kind != "player":
		text += "  ·  " + dist + "  ·  Enter: destino"
	if kind == "mark":
		text += "  ·  Del: apagar"
	return text

# Nome do lugar: a região do ponto, se o jogador já viu ali
func _place_of(w: Vector2) -> String:
	if not is_seen(w):
		return "terras ainda não vistas"
	return str(WorldMemory.region_at(w).get("name", ""))

# ─── Regiões vistas ──────────────────────────────────────────────────────────

static func seen_dims(world_size: Vector2) -> Vector2i:
	return Vector2i((world_size / SEEN_CELL).ceil())

func _seen_dims() -> Vector2i:
	return seen_dims(_world_size)

func _load_seen() -> void:
	var dims := _seen_dims()
	var n := dims.x * dims.y
	var raw := PackedByteArray()
	if GameData.map_seen != "":
		raw = Marshalls.base64_to_raw(GameData.map_seen).decompress(n, FileAccess.COMPRESSION_DEFLATE)
	if raw.size() == n:
		_seen_img = Image.create_from_data(dims.x, dims.y, false, Image.FORMAT_L8, raw)
	else:
		_seen_img = Image.create(dims.x, dims.y, false, Image.FORMAT_L8)
	_seen_tex = ImageTexture.create_from_image(_seen_img)

func is_seen(w: Vector2) -> bool:
	var c := Vector2i((w / SEEN_CELL).floor())
	var dims := _seen_dims()
	return c.x >= 0 and c.y >= 0 and c.x < dims.x and c.y < dims.y and _seen_img.get_pixelv(c).r > 0.5

func reveal(w: Vector2) -> void:
	var c := w / SEEN_CELL
	var dims := _seen_dims()
	var r := ceili(SEEN_RADIUS)
	var changed := false
	for y in range(floori(c.y) - r, floori(c.y) + r + 1):
		for x in range(floori(c.x) - r, floori(c.x) + r + 1):
			if x < 0 or y < 0 or x >= dims.x or y >= dims.y:
				continue
			if Vector2(x + 0.5, y + 0.5).distance_to(c) > SEEN_RADIUS or _seen_img.get_pixel(x, y).r > 0.5:
				continue
			_seen_img.set_pixel(x, y, Color.WHITE)
			changed = true
	if not changed:
		return
	_seen_tex.update(_seen_img)
	GameData.map_seen = Marshalls.raw_to_base64(_seen_img.get_data().compress(FileAccess.COMPRESSION_DEFLATE))

# ─── Desenho ─────────────────────────────────────────────────────────────────

func _draw_terrain() -> void:
	if _tex:
		_terrain.draw_texture_rect(_tex, _map_rect(), false)

func _map_rect() -> Rect2:
	return Rect2(_view.size * 0.5 - _center * _scale(), _tex_size * _scale())

# estradas vistas de longe, em traço de pena: a principal cheia, as outras tracejadas
func _draw_roads() -> void:
	if _px(TILE) >= ROADS_UNTIL:
		return      # de perto o shader do terreno mostra o caminho exato
	var origin := _map_rect().position
	var seen := Rect2(Vector2.ZERO, _view.size).grow(ROAD_STEP * 2.0)
	for r in _roads:
		if not Rect2(to_view(r.box.position), to_view(r.box.end) - to_view(r.box.position)).grow(1.0).intersects(seen):
			continue
		var line := PackedVector2Array()
		for p in r.pts:
			var at := to_view(p)
			if line.is_empty() or at.distance_to(line[-1]) >= ROAD_STEP:
				line.append(at + _shake(at - origin, 1.6))
		for i in line.size() - 1:
			if not seen.has_point(line[i]):
				continue
			if r.main:
				_under.draw_line(line[i], line[i + 1], Color(INK, 0.88), 1.7 * (0.8 + 0.35 * sin(i * 0.9)), true)
			elif i % 2 == 0:
				_under.draw_line(line[i], line[i + 1], Color(INK, 0.8), 1.4, true)

# tremor da mão, preso ao mapa: o traço não dança ao arrastar
func _shake(p: Vector2, amp: float) -> Vector2:
	var q := p / 19.0
	return Vector2(sin(q.x * 1.7 + q.y * 2.3) + sin(q.y * 4.1), sin(q.y * 1.9 - q.x * 2.7) + sin(q.x * 3.7)) * 0.5 * amp

# traço de pena: a largura varia ao longo da linha
func _pen(on: Control, line: PackedVector2Array, c: Color, w: float) -> void:
	for i in line.size() - 1:
		on.draw_line(line[i], line[i + 1], Color(c, 0.88), w * (0.8 + 0.35 * sin(i * 0.9)), true)

# px do mundo -> px da vista
func _px(world_len: float) -> float:
	return world_len / _world_size.x * _tex_size.x * _scale()

# o nome da região sobe até não encostar no nome de uma vila
func _clear_of_towns(at: Vector2, feats: Array) -> Vector2:
	for f in feats:
		if f.kind in ["city", "village"]:
			var d: Vector2 = to_view(f.world) - at
			if absf(d.x + 30.0) < 95.0 and absf(d.y) < 20.0:
				at.y += d.y - 20.0
	return at

# texto com halo de papel, para ler em cima de qualquer desenho
func _write(font: Font, at: Vector2, text: String, fs: int, c: Color, centered := false) -> void:
	if centered:
		at.x -= font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x * 0.5
	_marks.draw_string_outline(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 6, Color(PAPER, 0.85))
	_marks.draw_string(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, c)

# "Procure por aqui": dois giros de pena vermelha que não fecham igual e riscos por dentro,
# mais fracos nas missões não acompanhadas
func _draw_area(at: Vector2, r: float, strength: float, seed_v: int) -> void:
	var ph := float(seed_v % 628) / 100.0
	var ring := func(a: float, turn: float) -> Vector2:
		var wob := 1.0 + 0.045 * sin(a * 3.0 + ph + turn) + 0.02 * sin(a * 7.0 + ph * 2.0) + turn * 0.045 * sin(a * 0.5)
		return at + Vector2.from_angle(a + ph) * r * wob
	var n := clampi(int(r), 18, 72)
	for turn in 2:
		var line := PackedVector2Array()
		for i in n + 1 + turn * n / 9:
			line.append(ring.call(TAU * i / n, float(turn)))
		_pen(_marks, line, Color(RED_INK, 0.9 * strength), 1.9 - 0.6 * turn)
	var gap := maxf(7.0, r / 9.0)
	var dir := Vector2(1, -1).normalized()
	var k := -r + gap
	while k < r - gap * 0.5:
		var half := sqrt(maxf(r * r * 0.8 - k * k, 0.0))
		var mid := at + Vector2(1, 1).normalized() * k
		if half > 3.0:
			_marks.draw_line(mid - dir * half * 0.94, mid + dir * half * (0.86 + 0.1 * sin(k)), Color(RED_INK, 0.22 * strength), 1.1, true)
		k += gap

# Um ícone por casa, quando o zoom deixa contar uma por uma. As de lugar não visto
# ficam embaixo da névoa; `areas` desenha por cima só as de dentro das manchas de busca.
func _draw_houses(on: Control, areas = null) -> void:
	var tile := _px(TILE)
	if quests == null or quests.npcs == null or tile < HOUSES_FROM:
		return
	var k := clampf(tile / HOUSES_BIG, 0.6, 1.25)
	for b in quests.npcs.buildings.values():
		if areas != null and not areas.any(func(a): return a.world.distance_to(b.door) <= a.r):
			continue
		_stamp(on, "casa", to_view(b.base), hash(b.id), k)

static var _sym := {}          # tipo -> [{rect, base}] em SYMBOLS (tools/ui/mapa_simbolos.py)
static var _sym_tex: Texture2D
static var _flora := {}        # bioma -> {densidade, simbolos, aguada} (data/ui/mapa.json)

func _stamp(on: Control, kind: String, at: Vector2, pick_v: int, k := 1.0) -> void:
	var m: Dictionary = _sym[kind][pick_v % _sym[kind].size()]
	var to := Rect2((at - Vector2(m.base[0], m.base[1]) * k).round(), Vector2(m.rect[2], m.rect[3]) * k)
	if to.intersects(Rect2(Vector2.ZERO, _view.size)):
		on.draw_texture_rect_region(_sym_tex, to, Rect2(m.rect[0], m.rect[1], m.rect[2], m.rect[3]))

# Árvores e montanhas por bioma. A grade dobra de passo conforme o zoom (a distância na
# tela fica parecida) e o sorteio é por célula: arrastar o mapa não muda o desenho.
func _draw_symbols() -> void:
	var data: WorldData = quests.world.streamer.data
	var step := TILE
	while _px(step) < SYMBOL_GAP:
		step *= 2.0
	var from := (to_world(Vector2.ZERO) / step).floor() - Vector2.ONE
	var to := (to_world(_view.size) / step).ceil() + Vector2(1, 2)
	var towns: Array = GameData.world_manifest().get("villages", {}).values()
	var limit := Vector2(data.water_size) * TILE
	for y in range(int(from.y), int(to.y)):
		for x in range(int(from.x), int(to.x)):
			var h := hash(Vector3i(x, y, int(step)))
			var p := (Vector2(x, y) + Vector2(0.15 + 0.7 * float(h % 97) / 97.0, 0.15 + 0.7 * float((h / 97) % 89) / 89.0)) * step
			if p.x < 0.0 or p.y < 0.0 or p.x >= limit.x or p.y >= limit.y:
				continue
			var cell := Vector2i(p / TILE)
			var bi := roundi(_biome.get_pixelv(cell).r * 255.0) - 1
			var f: Dictionary = _flora.get(data.biomes[bi], {}) if bi >= 0 and bi < data.biomes.size() else {}
			if f.is_empty() or float((h / 8633) % 1000) / 1000.0 >= float(f.densidade) or data.water_depth(p) < 1.5:
				continue
			if _ways.get_pixelv(cell).r > 0.23 or _in_town(p, towns):
				continue
			var list: Array = f.simbolos
			_stamp(_art, str(list[(h / 31) % list.size()]), to_view(p), h / 401)

func _in_town(p: Vector2, towns: Array) -> bool:
	for v in towns:
		var d := (p - Vector2(v.center[0], v.center[1])) / Vector2(v.radius[0], v.radius[1])
		if d.length_squared() < 1.1:
			return true
	return false

func _draw_marks() -> void:
	var font := _marks.get_theme_default_font()
	if not GameData.map_dest.is_empty() and player:
		_marks.draw_dashed_line(to_view(_player_pos()), to_view(_dest()), Color(RED_INK, 0.6), 1.5, 6.0)
	var feats := features()
	for r in GameData.world_manifest().get("regions", []):
		var ra = r.get("at", [0, 0])
		var w := Vector2(float(ra[0]), float(ra[1]))
		if is_seen(w) and _px(TILE) < HOUSES_FROM:
			_write(font, _clear_of_towns(to_view(w), feats), str(r.get("name", "")).to_upper(), 16, INK_FADED, true)
	var legendas: Array = []         # das manchas: escritas por cima dos sinais
	for f in feats:
		var at: Vector2 = to_view(f.world)
		if not Rect2(Vector2.ZERO, _view.size).grow(60 + _px(float(f.get("r", 0.0)))).has_point(at):
			continue
		match str(f.kind):
			"city", "village":
				var big: bool = f.kind == "city"
				if _px(TILE) < HOUSES_FROM:      # de perto já se veem as casas
					_stamp(_marks, "cidade" if big else "vila", at + Vector2(0, 12), 0, 1.0 if big or _zoom >= VILLAGE_NAMES_ZOOM else 0.7)
				if big or _zoom >= VILLAGE_NAMES_ZOOM:
					_write(font, at + Vector2(0, 28), f.name, 15 if big else 13, INK, true)
			"fact":
				_marks.draw_string(font, at + Vector2(-4, 6), "?", HORIZONTAL_ALIGNMENT_LEFT, -1, 18, BLUE_INK)
			"quest":
				var ar := maxf(_px(f.r), AREA_MIN)
				_draw_area(at, ar, 1.0 if f.main else 0.6, hash(Vector2i(f.world)))
				if ar > AREA_NAMED:
					legendas.append([at + Vector2(0, ar + 16), f.what if f.what != "" else f.name])
			"mark":
				_marks.draw_line(at, at + Vector2(0, -12), INK, 1.5)
				_marks.draw_colored_polygon(PackedVector2Array([at + Vector2(0, -12), at + Vector2(8, -9), at + Vector2(0, -6)]), RED_INK)
				_marks.draw_circle(at, 1.5, INK)
			"dest":
				_marks.draw_arc(at, 7.0, 0, TAU, 24, RED_INK, 1.5)
				_marks.draw_arc(at, 3.5, 0, TAU, 16, RED_INK, 1.5)
			"sinal":
				if f.anel:              # círculo que o mapa ainda não tem
					_draw_area(at, maxf(_px(f.r), AREA_MIN), 0.7, hash(Vector2i(f.world)))
			"player":
				_marks.draw_circle(at, 5.0, PAPER)
				_marks.draw_circle(at, 3.5, RED_INK)
	_draw_sinais(feats)
	var grupos := grupos_de_sinais(feats)
	for l in legendas:               # legenda que cairia num sinal encosta ao lado dele
		var at: Vector2 = l[0]
		var largo: float = font.get_string_size(l[1], HORIZONTAL_ALIGNMENT_LEFT, -1, 14).x
		for g in grupos:
			var c: Vector2 = g.at + (Vector2(0, -15) if g.certo else Vector2.ZERO)
			if Rect2(at - Vector2(largo * 0.5, 12), Vector2(largo, 16)).grow(10).has_point(c):
				at.x = c.x + (largo * 0.5 + 13) * (1.0 if at.x > c.x else -1.0)
		_write(font, at, l[1], 14, RED_INK, true)
	if _sel.has("world"):
		_marks.draw_arc(to_view(_sel.world), 11.0, 0, TAU, 32, Color(INK, 0.8), 1.0)
	_draw_rose(Vector2(_view.size.x - 72, 92), 26.0)

# Os sinais por grupo de perto: um "!" e um "?" no máximo, lado a lado, nunca empilhados.
# [{at, sinais, certo}] em px da vista
func grupos_de_sinais(feats: Array) -> Array:
	var out: Array = []
	for f in feats:
		if f.kind != "sinal":
			continue
		var at := to_view(f.world)
		var perto := out.filter(func(g): return g.at.distance_to(at) < SINAL_JUNTO)
		if perto.is_empty():
			out.append({"at": at, "sinais": [f.m], "certo": f.r == 0.0})
		elif not f.m in perto[0].sinais:
			perto[0].sinais.append(f.m)
	for g in out:
		g.sinais.sort()          # "!" antes de "?"
	return out

# A pena: halo de papel, um laço em volta e o sinal grosso. O ponto certo leva um
# pingo no chão e o sinal acima dele; no círculo, o sinal fica no meio
func _draw_sinais(feats: Array) -> void:
	for g in grupos_de_sinais(feats):
		var n: int = g.sinais.size()
		var base: Vector2 = g.at + (Vector2(0, -15) if g.certo else Vector2.ZERO)
		if g.certo:
			_marks.draw_circle(g.at, 3.5, PAPER)
			_marks.draw_circle(g.at, 2.0, INK)
		for i in n:
			_draw_sinal(base + Vector2((i - (n - 1) * 0.5) * 18.0, 0), g.sinais[i])

func _draw_sinal(c: Vector2, m: String) -> void:
	var tinta := RED_INK if m == "!" else INK
	_marks.draw_circle(c, 9.5, Color(PAPER, 0.92))
	var laco := PackedVector2Array()
	for i in 22:
		var a := TAU * i / 19.0 - 2.0
		laco.append(c + Vector2.from_angle(a) * (9.5 + 0.7 * sin(a * 2.0 + i * 0.2)))
	_marks.draw_polyline(laco, Color(tinta, 0.8), 1.1, true)
	var traco := [Vector2(0.4, -6.0), Vector2(0.0, 1.5)] if m == "!" else [Vector2(-3.2, -3.2),
		Vector2(-2.0, -5.6), Vector2(0.6, -6.2), Vector2(2.9, -4.6), Vector2(2.7, -2.4), Vector2(0.4, -0.6), Vector2(0.2, 1.6)]
	_marks.draw_polyline(PackedVector2Array(traco.map(func(p): return c + p)), tinta, 2.4, true)
	_marks.draw_circle(c + Vector2(0.1, 5.2), 1.6, tinta)

# Rosa dos ventos no canto da vista
func _draw_rose(c: Vector2, r: float) -> void:
	for i in 8:
		var a := i * TAU / 8.0 - PI * 0.5
		var ln := r if i % 2 == 0 else r * 0.55
		var tip := c + Vector2.from_angle(a) * ln
		var side := Vector2.from_angle(a + PI * 0.5) * r * 0.12
		var col := INK if i % 2 == 0 else INK_FADED
		_marks.draw_colored_polygon(PackedVector2Array([c + side, tip, c]), col)
		_marks.draw_colored_polygon(PackedVector2Array([c - side, tip, c]), Color(col, col.a * 0.55))
	_marks.draw_arc(c, r * 0.7, 0, TAU, 32, INK_FADED, 1.0)
	var font := _marks.get_theme_default_font()
	_marks.draw_string(font, c + Vector2(-4, -r - 4), "N", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, INK)

# Seta em volta do jogador apontando para o destino (mapa fechado)
func _draw_compass() -> void:
	if _open or GameData.map_dest.is_empty() or player == null:
		return
	var to := _dest() - _player_pos()
	if to.length() < ARROW_MIN_DIST:
		return
	var dir := to.normalized()
	var at := player.get_global_transform_with_canvas().origin + dir * 44.0
	var side := dir.orthogonal() * 5.0
	_compass.draw_colored_polygon(PackedVector2Array([at + dir * 9.0, at + side, at - side]), Color(PAPER, 0.85))
	_compass.draw_colored_polygon(PackedVector2Array([at + dir * 7.0, at + side * 0.6, at - side * 0.6]), Color(RED_INK, 0.9))

# ─── Apoio ───────────────────────────────────────────────────────────────────

func _player_pos() -> Vector2:
	if player == null:
		return Vector2.ZERO
	var w := get_tree().get_first_node_in_group("world")
	return w.call("outside_position") if w and w.has_method("outside_position") else player.global_position

func _fact(id: String) -> Dictionary:
	var mgr = get_tree().get_first_node_in_group("world_memory")
	if mgr and mgr.has_method("topics"):
		var t = mgr.topics()
		if t:
			return t.facts.get(id, {})
	return {}
