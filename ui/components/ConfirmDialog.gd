extends Control
class_name ConfirmDialog
# Diálogo de confirmação modal. Uso:
#   var ok: bool = await ConfirmDialog.ask(self, "Apagar este save?", "Apagar", true)

signal answered(yes: bool)

static func ask(parent: Node, message: String, yes_text := "Sim", danger := false, no_text := "Cancelar") -> bool:
	var d := ConfirmDialog.new()
	d._build(message, yes_text, no_text, danger)
	parent.add_child(d)
	var result: bool = await d.answered
	d.queue_free()
	return result

func _build(message: String, yes_text: String, no_text: String, danger: bool) -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	process_mode = Node.PROCESS_MODE_ALWAYS

	var dim := ColorRect.new()
	dim.color = Color(0.04, 0.03, 0.05, 0.6)
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(dim)

	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(center)

	var panel := PanelContainer.new()
	panel.custom_minimum_size = Vector2(360, 0)
	center.add_child(panel)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 18)
	panel.add_child(vbox)

	var lbl := Label.new()
	lbl.text = message
	lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	lbl.custom_minimum_size = Vector2(320, 0)
	vbox.add_child(lbl)

	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 12)
	vbox.add_child(row)

	var no_btn := Button.new()
	no_btn.text = no_text
	no_btn.custom_minimum_size = Vector2(130, 0)
	no_btn.pressed.connect(func(): answered.emit(false))
	row.add_child(no_btn)

	var yes_btn := Button.new()
	yes_btn.text = yes_text
	yes_btn.custom_minimum_size = Vector2(130, 0)
	if danger:
		yes_btn.theme_type_variation = &"DangerButton"
	yes_btn.pressed.connect(func(): answered.emit(true))
	row.add_child(yes_btn)

	# Foco começa no "Cancelar": evita confirmar algo destrutivo sem querer
	no_btn.grab_focus.call_deferred()

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		answered.emit(false)
