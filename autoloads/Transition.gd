extends CanvasLayer
# Autoload "Transition": fade preto entre cenas, com aviso de carregamento.
#   Transition.change_scene("res://scenes/world/World.tscn")

const FADE_TIME := 0.35

var _rect: ColorRect
var _label: Label
var _detail_label: Label
var _busy := false

func _ready() -> void:
	layer = 100
	process_mode = Node.PROCESS_MODE_ALWAYS

	_rect = ColorRect.new()
	_rect.color = Color("0b090e")
	_rect.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rect.modulate.a = 0.0
	add_child(_rect)

	_label = Label.new()
	_label.text = "Preparando o mundo"
	_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_label.add_theme_font_size_override("font_size", 28)
	_label.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_label.position = Vector2(-220, -34)
	_label.size = Vector2(440, 36)
	_label.modulate.a = 0.0
	_rect.add_child(_label)

	_detail_label = Label.new()
	_detail_label.text = "Carregando moradores e caminhos..."
	_detail_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_detail_label.theme_type_variation = &"MutedLabel"
	_detail_label.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_detail_label.position = Vector2(-220, 10)
	_detail_label.size = Vector2(440, 24)
	_detail_label.modulate.a = 0.0
	_rect.add_child(_detail_label)

func set_loading_message(message: String) -> void:
	_detail_label.text = message

# Lê a cena em segundo plano (a tela de título chama antes de o jogador clicar)
var _asked := {}

func prepare(path: String) -> void:
	if not _asked.has(path):
		_asked[path] = true
		ResourceLoader.load_threaded_request(path)

func change_scene(path: String) -> void:
	if _busy:
		return
	_busy = true
	_rect.mouse_filter = Control.MOUSE_FILTER_STOP   # bloqueia cliques durante o fade

	await _fade(1.0)
	_label.modulate.a = 1.0
	_detail_label.modulate.a = 1.0
	prepare(path)
	while ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
		await get_tree().process_frame
	# Dois frames para o "Carregando..." aparecer antes de a cena ser montada
	await get_tree().process_frame
	await get_tree().process_frame

	get_tree().paused = false
	_asked.erase(path)
	get_tree().change_scene_to_packed(ResourceLoader.load_threaded_get(path))
	await get_tree().process_frame
	await get_tree().process_frame
	var scene := get_tree().current_scene
	if scene and scene.has_method("is_loading_complete") and not scene.is_loading_complete():
		await scene.loading_complete

	_label.modulate.a = 0.0
	_detail_label.modulate.a = 0.0
	await _fade(0.0)
	_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_busy = false

# A tela está preta agora (dá para montar a cena sem o jogador ver)
func escuro() -> bool:
	return _rect.modulate.a > 0.98

# Fade curto sem trocar de cena (portas): escurece / clareia
func fade_out() -> void:
	_rect.mouse_filter = Control.MOUSE_FILTER_STOP
	await _fade(1.0)

func fade_in() -> void:
	await _fade(0.0)
	_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE

func _fade(target: float) -> void:
	var tw := create_tween()
	tw.tween_property(_rect, "modulate:a", target, FADE_TIME)
	await tw.finished
