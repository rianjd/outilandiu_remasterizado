extends Node2D
# Tela inicial: o próprio mapa do jogo ao fundo, com a câmera passeando.
# Menu → Continuar / Novo jogo / Carregar / Opções / Sair

const WORLD_SCENE := "res://scenes/world/World.tscn"
# Pontos por onde a câmera passeia (em volta da vila inicial do continente)
const CAMERA_OFFSETS := [Vector2(-14, -74), Vector2(286, -224), Vector2(236, 176), Vector2(-264, 126)]
const CAMERA_LEG_TIME := 22.0

enum SlotMode { NEW, LOAD }

@onready var camera: Camera2D        = $Camera2D
@onready var music: AudioStreamPlayer = $Music
@onready var title_box: Control      = %TitleBox
@onready var main_menu: VBoxContainer = %MainMenu
@onready var continue_button: Button = %ContinueButton
@onready var continue_info: Label    = %ContinueInfo
@onready var slots_panel: PanelContainer = %SlotsPanel
@onready var slots_title: Label      = %SlotsTitle
@onready var slot_list: VBoxContainer = %SlotList
@onready var creator: PanelContainer = %Creator
@onready var options: PanelContainer = %Options
@onready var click_sound: AudioStreamPlayer = $ClickSound

var _slot_mode := SlotMode.NEW
var _new_game_slot := -1
var _starting := false

func _ready() -> void:
	GameData.in_game = false
	_load_backdrop()
	_start_camera_drift()

	%NewButton.pressed.connect(func(): _open_slots(SlotMode.NEW))
	%LoadButton.pressed.connect(func(): _open_slots(SlotMode.LOAD))
	%OptionsButton.pressed.connect(_open_options)
	%QuitButton.pressed.connect(func(): get_tree().quit())
	%QuitButton.visible = not OS.has_feature("web")   # no navegador "Sair" não faz sentido
	%SlotsBackButton.pressed.connect(_show_main)
	continue_button.pressed.connect(_on_continue)
	creator.confirmed.connect(_on_character_created)
	creator.cancelled.connect(func(): _open_slots(SlotMode.NEW))
	options.closed.connect(_show_main)

	for b in main_menu.get_children():
		if b is Button:
			b.pressed.connect(_click)

	_refresh_continue()
	_show_main()
	_intro_animation()
	Transition.prepare(WORLD_SCENE)

	music.volume_db = -40.0
	music.play()
	create_tween().tween_property(music, "volume_db", -8.0, 3.0)

# ─── Fundo ────────────────────────────────────────────────────────────────────

# Mesmo streaming de chunks do jogo, seguindo a câmera (só a vila em volta
# fica carregada, em vez do mapa inteiro)
func _load_backdrop() -> void:
	var map := ChunkStreamer.new()
	map.collision = false   # o fundo não precisa de física
	$MapHolder.add_child(map)
	map.setup(GameData.world_dir(), camera)

func _start_camera_drift() -> void:
	var start := GameData.start_position()
	var camera_path := CAMERA_OFFSETS.map(func(o): return start + o)
	camera.position = camera_path[0]
	var tw := create_tween().set_loops()
	for i in camera_path.size():
		var next: Vector2 = camera_path[(i + 1) % camera_path.size()]
		tw.tween_property(camera, "position", next, CAMERA_LEG_TIME) \
			.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)

func _intro_animation() -> void:
	# Título desce suavemente e depois "flutua"
	title_box.modulate.a = 0.0
	var start_y := title_box.position.y
	title_box.position.y = start_y - 24
	var tw := create_tween().set_parallel()
	tw.tween_property(title_box, "modulate:a", 1.0, 1.2)
	tw.tween_property(title_box, "position:y", start_y, 1.4).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tw.chain().tween_callback(func():
		var bob := create_tween().set_loops()
		bob.tween_property(title_box, "position:y", start_y + 5, 2.6).set_trans(Tween.TRANS_SINE)
		bob.tween_property(title_box, "position:y", start_y, 2.6).set_trans(Tween.TRANS_SINE))

	# Botões aparecem em sequência
	var delay := 0.5
	for b in main_menu.get_children():
		if not b.visible:
			continue
		b.modulate.a = 0.0
		var t := create_tween()
		t.tween_interval(delay)
		t.tween_property(b, "modulate:a", 1.0, 0.35)
		delay += 0.08

# ─── Navegação entre painéis ──────────────────────────────────────────────────

func _hide_all() -> void:
	main_menu.visible = false
	slots_panel.visible = false
	creator.visible = false
	options.visible = false

func _show_main() -> void:
	_hide_all()
	_refresh_continue()
	main_menu.visible = true
	title_box.visible = true
	var first: Button = continue_button if continue_button.visible else %NewButton
	first.grab_focus.call_deferred()

func _open_options() -> void:
	_hide_all()
	options.visible = true

func _refresh_continue() -> void:
	var slot := SaveManager.most_recent_slot()
	continue_button.visible = slot >= 0
	continue_info.visible = slot >= 0
	%LoadButton.disabled = not SaveManager.has_any_save()
	if slot >= 0:
		var d := SaveManager.read_slot(slot)
		continue_info.text = "%s  ·  %s  ·  %s" % [
			d.get("name", "?"),
			SpeciesConfig.display_name(d.get("species", "dude")),
			SaveManager.format_playtime(d.get("playtime", 0.0)),
		] if d.get("between_lives", {}).is_empty() else DialogueHeranca.textos().tela.espera

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") and slots_panel.visible:
		get_viewport().set_input_as_handled()
		_show_main()

# ─── Slots ────────────────────────────────────────────────────────────────────

func _open_slots(mode: SlotMode) -> void:
	_slot_mode = mode
	_hide_all()
	title_box.visible = false
	slots_title.text = "Novo jogo: escolha um espaço" if mode == SlotMode.NEW else "Carregar jogo"
	_build_slot_list()
	slots_panel.visible = true

func _build_slot_list() -> void:
	for c in slot_list.get_children():
		c.queue_free()

	var first_focus: Control = null
	for i in SaveManager.SLOT_COUNT:
		var data := SaveManager.read_slot(i)
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 8)
		slot_list.add_child(row)

		var card := _make_slot_card(i, data)
		row.add_child(card)
		if first_focus == null and not card.disabled:
			first_focus = card

		if not data.is_empty():
			var del := Button.new()
			del.text = "Apagar"
			del.theme_type_variation = &"DangerButton"
			del.custom_minimum_size = Vector2(90, 0)
			del.pressed.connect(_on_delete_slot.bind(i))
			row.add_child(del)

	if first_focus:
		first_focus.grab_focus.call_deferred()
	else:
		%SlotsBackButton.grab_focus.call_deferred()

# O do save; save antigo não traz: o que a regra de antes já tinha dado
static func _estagio(data: Dictionary, sp: String, lvl: int) -> int:
	return SpeciesConfig.estagio(sp, lvl, int(data.get("stage", SpeciesConfig.stage_for_level(sp, lvl, "antes"))))

func _make_slot_card(slot: int, data: Dictionary) -> Button:
	var card := Button.new()
	card.custom_minimum_size = Vector2(440, 78)
	card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	card.pressed.connect(_on_slot_chosen.bind(slot, data.is_empty()))
	card.pressed.connect(_click)

	if data.is_empty():
		card.text = "Espaço %d  ·  vazio" % (slot + 1)
		card.disabled = _slot_mode == SlotMode.LOAD
		return card

	var row := HBoxContainer.new()
	row.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	row.offset_left = 12
	row.offset_right = -12
	row.add_theme_constant_override("separation", 14)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	card.add_child(row)

	var portrait := TextureRect.new()
	var sp: String = data.get("species", "dude")
	var lvl := int(data.get("level", 1))
	var el := ElementConfig.valid(str(data.get("element", VillageConfig.element_of(str(data.get("village", ""))))))
	portrait.texture = SpeciesConfig.portrait(sp, _estagio(data, sp, lvl), el,
		GameData.read_equip(data.get("equip"), sp),
		SpeciesConfig.outfit_key(sp, GameData.look_de(data).sexo, str(data.get("outfit", "")), GameData.look_de(data)), GameData.look_de(data))
	portrait.custom_minimum_size = Vector2(56, 56)
	portrait.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	portrait.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	portrait.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	portrait.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	portrait.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(portrait)

	var info := VBoxContainer.new()
	info.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	info.add_theme_constant_override("separation", 0)
	info.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(info)

	var name_lbl := Label.new()
	name_lbl.text = data.get("name", "?")
	name_lbl.theme_type_variation = &"HeaderLabel"
	name_lbl.add_theme_font_size_override("font_size", 20)
	info.add_child(name_lbl)

	var sub := Label.new()
	var elemento := VillageConfig.elemento_nome(sp, el)
	sub.text = "%s%s  ·  Nível %d" % [SpeciesConfig.display_name(sp, _estagio(data, sp, lvl)),
		" de " + elemento if elemento != "" else "", lvl] if data.get("between_lives", {}).is_empty() else DialogueHeranca.textos().tela.espera
	sub.add_theme_font_size_override("font_size", 15)
	info.add_child(sub)

	var meta := Label.new()
	meta.text = "%s de jogo  ·  %s" % [
		SaveManager.format_playtime(data.get("playtime", 0.0)),
		SaveManager.format_date(data.get("saved_at", 0.0)),
	]
	meta.theme_type_variation = &"MutedLabel"
	meta.add_theme_font_size_override("font_size", 13)
	info.add_child(meta)

	var slot_num := Label.new()
	slot_num.text = str(slot + 1)
	slot_num.theme_type_variation = &"MutedLabel"
	slot_num.add_theme_font_size_override("font_size", 28)
	slot_num.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	slot_num.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	slot_num.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(slot_num)
	return card

func _on_slot_chosen(slot: int, empty: bool) -> void:
	if _slot_mode == SlotMode.LOAD:
		if SaveManager.load_game(slot):
			_start_game()
		return

	if not empty:
		var ok: bool = await ConfirmDialog.ask($UI, "Já existe um jogo neste espaço. Começar um novo vai apagá-lo.", "Sobrescrever", true)
		if not ok:
			_build_slot_list()
			return
	_new_game_slot = slot
	_hide_all()
	creator.open()

func _on_delete_slot(slot: int) -> void:
	var d := SaveManager.read_slot(slot)
	var ok: bool = await ConfirmDialog.ask($UI, "Apagar o jogo de %s? Isso não pode ser desfeito." % d.get("name", "?"), "Apagar", true)
	if ok:
		SaveManager.delete_slot(slot)
		if not SaveManager.has_any_save() and _slot_mode == SlotMode.LOAD:
			_show_main()
			return
	_build_slot_list()

# ─── Começar ──────────────────────────────────────────────────────────────────

func _on_continue() -> void:
	var slot := SaveManager.most_recent_slot()
	if slot >= 0 and SaveManager.load_game(slot):
		_start_game()

func _on_character_created(hero_name: String, species: String, village: String, outfit: String, look: Dictionary, modo: String, elemento: String) -> void:
	GameData.new_game(_new_game_slot, hero_name, species, village, outfit, look, modo, elemento)
	SaveManager.save_game()      # cria o save já no início
	_start_game()

func _start_game() -> void:
	if _starting:
		return
	_starting = true
	if not GameData.between_lives.is_empty():      # parou entre uma vida e outra
		$UI.visible = false
		DeathScreen.continua(get_tree())
		return
	create_tween().tween_property(music, "volume_db", -40.0, 0.4)
	GameData.in_game = true
	Transition.change_scene(WORLD_SCENE)

func _click() -> void:
	click_sound.play()
