extends CanvasLayer
class_name NoteView
# Painel de leitura de notas (cartas, diários, horários). Pausa o jogo;
# fecha com interagir, Esc ou clique. Texto em parágrafos separados por \n\n.

const W := 420.0

var _title := ""
var _text := ""
var _opened_ms := 0

static func open(tree: SceneTree, title: String, text: String) -> void:
	if tree.root.get_node_or_null("NoteView"):
		return
	var v := NoteView.new()
	v.name = "NoteView"
	v._title = title
	v._text = text
	tree.root.add_child(v)

func _ready() -> void:
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS
	_opened_ms = Time.get_ticks_msec()
	var dim := ColorRect.new()
	dim.color = Color(0, 0, 0, 0.45)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(dim)
	var panel := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.86, 0.79, 0.62)
	sb.border_color = Color(0.45, 0.33, 0.2)
	sb.set_border_width_all(3)
	sb.set_corner_radius_all(4)
	sb.set_content_margin_all(18)
	panel.add_theme_stylebox_override("panel", sb)
	panel.custom_minimum_size = Vector2(W, 0)
	panel.set_anchors_preset(Control.PRESET_CENTER)
	add_child(panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 10)
	panel.add_child(box)
	if _title != "":
		box.add_child(_label(_title, 19, Color(0.28, 0.17, 0.08)))
	box.add_child(_label(_text, 15, Color(0.18, 0.12, 0.07)))
	var hint := _label("[interagir] fechar", 12, Color(0.4, 0.3, 0.2))
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	box.add_child(hint)
	await get_tree().process_frame
	panel.position = (get_viewport().get_visible_rect().size - panel.size) / 2.0
	get_tree().paused = true

func _label(t: String, size: int, c: Color) -> Label:
	var l := Label.new()
	l.text = t
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size = Vector2(W - 40, 0)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", c)
	return l

func _input(e: InputEvent) -> void:
	if Time.get_ticks_msec() - _opened_ms < 250:
		return
	var close := e.is_action_pressed("ui_cancel") or (e.has_method("is_action_pressed") and InputMap.has_action("interact") and e.is_action_pressed("interact"))
	if e is InputEventMouseButton and e.pressed:
		close = true
	if close:
		get_viewport().set_input_as_handled()
		get_tree().paused = false
		queue_free()
