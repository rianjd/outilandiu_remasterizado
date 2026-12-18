extends CanvasLayer
class_name WorldMap
# Mapa do continente (tecla M). É um ITEM: sem o Mapa na mochila, não abre.
# Mostra a imagem do continente (world_data/.../preview.png), o jogador, as
# vilas, os lugares das missões ativas (!) e os fatos com "map" ("?").
# Log/matriz: abrir o mapa entra no registro ("map_open").

const KEY := KEY_M

var player: Node2D
var quests: QuestSystem
var _root: Control
var _img: TextureRect
var _marks: Control
var _world_size := Vector2.ONE
var _open := false

func setup(p: Node2D, qs: QuestSystem) -> void:
	player = p
	quests = qs
	layer = 30
	process_mode = Node.PROCESS_MODE_ALWAYS
	var m: Dictionary = GameData.world_manifest()
	var ts := float(m.get("tile_size", 16))
	_world_size = Vector2(float(m.get("width", 2048)) * ts, float(m.get("height", 1600)) * ts)
	_build()

func _build() -> void:
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.visible = false
	var dim := ColorRect.new()
	dim.color = Color(0, 0, 0, 0.75)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.add_child(dim)
	_img = TextureRect.new()
	var path := GameData.world_dir().path_join("preview.png")
	if ResourceLoader.exists(path):
		_img.texture = load(path)
	_img.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_img.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_img.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_img.set_anchors_preset(Control.PRESET_FULL_RECT)
	_img.offset_left = 40
	_img.offset_top = 40
	_img.offset_right = -40
	_img.offset_bottom = -60
	_root.add_child(_img)
	_marks = Control.new()
	_marks.set_anchors_preset(Control.PRESET_FULL_RECT)
	_marks.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_marks.draw.connect(_draw_marks)
	_root.add_child(_marks)
	var hint := Label.new()
	hint.text = "Mapa  ·  M ou Esc: fechar   (@ você   ! missão   ? pista)"
	hint.add_theme_font_size_override("font_size", 14)
	hint.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	hint.offset_top = -40
	hint.offset_left = -260
	hint.offset_right = 260
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_root.add_child(hint)
	add_child(_root)

func has_map() -> bool:
	return player != null and player.has_method("item_count") and int(player.item_count(ItemConfig.ID.MAPA)) > 0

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
	get_tree().paused = true
	PlayerLog.add("map_open")
	_marks.queue_redraw()

func close() -> void:
	_open = false
	_root.visible = false
	get_tree().paused = false

func _input(event: InputEvent) -> void:
	if not event is InputEventKey or not event.pressed or event.echo:
		return
	if event.physical_keycode == KEY:
		toggle()
		get_viewport().set_input_as_handled()
	elif _open and event.is_action_pressed("pause"):
		close()
		get_viewport().set_input_as_handled()

# área onde a imagem foi desenhada (mantendo a proporção)
func _img_rect() -> Rect2:
	var r := _img.get_global_rect()
	if _img.texture == null:
		return r
	var ts := _img.texture.get_size()
	var k := minf(r.size.x / ts.x, r.size.y / ts.y)
	var sz := ts * k
	return Rect2(r.position + (r.size - sz) * 0.5, sz)

func _to_map(p: Vector2) -> Vector2:
	var r := _img_rect()
	return r.position + Vector2(p.x / _world_size.x, p.y / _world_size.y) * r.size

func _draw_marks() -> void:
	var font := ThemeDB.fallback_font
	var m: Dictionary = GameData.world_manifest()
	var vs = m.get("villages", {})
	if vs is Dictionary:
		for id in vs:
			var c = vs[id].get("center", [0, 0])
			var at := _to_map(Vector2(float(c[0]), float(c[1])))
			var city := str(vs[id].get("kind", "")) == "city"
			_marks.draw_circle(at, 4.0 if city else 3.0, Color(0.95, 0.85, 0.5))
			_marks.draw_string(font, at + Vector2(6, 4), WorldMemory.place_name(str(id)), HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color(1, 0.97, 0.9))
	# fatos com lugar: "?"
	for fid in GameData.knows:
		var f: Dictionary = _fact(str(fid))
		var mp = f.get("map")
		if mp is Dictionary and mp.has("x"):
			var at2 := _to_map(Vector2(float(mp.x), float(mp.y)))
			_marks.draw_string(font, at2 + Vector2(-4, 6), "?", HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Color(0.6, 0.85, 1))
	# missões ativas: lugares do nó e objetivos "reach"
	if quests:
		for qid in quests.active_ids():
			var st: Dictionary = quests.state(qid)
			for name in st.get("places", {}):
				var p = st.places[name]
				_quest_mark(Vector2(float(p[0]), float(p[1])), font)
			for o in quests.current_node(qid).get("objectives", []):
				if str(o.get("type", "")) == "reach" and o.has("x"):
					_quest_mark(Vector2(float(o.x), float(o.y)), font)
			for e in st.get("enemies", []):
				if int(e.get("left", 0)) > 0:
					_quest_mark(Vector2(float(e.x), float(e.y)), font)
	# jogador
	if player:
		var w := get_tree().get_first_node_in_group("world")
		var pp: Vector2 = w.call("outside_position") if w and w.has_method("outside_position") else player.global_position
		var at3 := _to_map(pp)
		_marks.draw_circle(at3, 5.0, Color(0.1, 0.1, 0.1))
		_marks.draw_circle(at3, 3.5, Color(1, 0.3, 0.25))

func _quest_mark(p: Vector2, font: Font) -> void:
	var at := _to_map(p)
	_marks.draw_string(font, at + Vector2(-3, 7), "!", HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color(1, 0.8, 0.2))

func _fact(id: String) -> Dictionary:
	var mgr = get_tree().get_first_node_in_group("world_memory")
	if mgr and mgr.has_method("topics"):
		var t = mgr.topics()
		if t:
			return t.facts.get(id, {})
	return {}
