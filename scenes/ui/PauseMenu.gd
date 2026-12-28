extends CanvasLayer
# Menu de pausa (Esc). Pausa a árvore inteira; este nó roda com PROCESS_MODE_ALWAYS.

const TITLE_SCENE := "res://scenes/ui/TitleScreen.tscn"

@onready var menu: PanelContainer      = %Menu
@onready var options: PanelContainer   = %Options
@onready var info_label: Label         = %InfoLabel
@onready var status_label: Label       = %StatusLabel
@onready var resume_button: Button     = %ResumeButton
@onready var save_button: Button       = %SaveButton

var player: Player
var equipment: EquipmentPanel   # a mochila
var _direta := false             # aberta pela tecla I: fechar volta ao jogo

func _ready() -> void:
	visible = false
	resume_button.pressed.connect(close)
	save_button.pressed.connect(_on_save)
	%OptionsButton.pressed.connect(_show_options)
	%QuitButton.pressed.connect(_on_quit)
	options.closed.connect(_show_menu)
	equipment = EquipmentPanel.new()
	equipment.visible = false
	options.get_parent().add_child(equipment)
	equipment.closed.connect(_fecha_mochila)
	%EquipButton.pressed.connect(_show_equipment)

func setup(p: Player) -> void:
	player = p
	equipment.player = p
	p.health_changed.connect(func(_v, _m):   # a poção cura um instante depois do clique
		if equipment.visible:
			equipment.refresh())

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == EquipmentPanel.KEY:
		if equipment.visible:
			get_viewport().set_input_as_handled()
			_fecha_mochila()
		elif _pode_abrir_mochila():
			get_viewport().set_input_as_handled()
			abre_mochila()
		return
	if not event.is_action_pressed("pause"):
		return
	if Transition._busy:
		return
	get_viewport().set_input_as_handled()
	if not visible:
		open()
	elif equipment.visible:
		_fecha_mochila()
	elif options.visible:
		_show_menu()
	else:
		close()

func open() -> void:
	if player and player.is_dead:
		return
	get_tree().paused = true
	visible = true
	status_label.text = ""
	save_button.disabled = GameData.current_slot < 0
	save_button.tooltip_text = "Sem slot de save (cena aberta direto pelo editor)" if save_button.disabled else ""
	info_label.text = "%s  ·  %s de jogo" % [GameData.player_name, SaveManager.format_playtime(GameData.playtime)]
	_show_menu()

# outro menu (diário, mapa, loja, pausa) pausa a árvore; a conversa não
func _pode_abrir_mochila() -> bool:
	return player != null and not player.is_dead and not get_tree().paused and not Transition._busy \
		and SpeechBubble.focus.is_empty() \
		and not get_tree().get_nodes_in_group("dialogue_box").any(func(d): return d.is_open())

func abre_mochila() -> void:
	_direta = true
	get_tree().paused = true
	visible = true
	_show_equipment()

func _fecha_mochila() -> void:
	if _direta:
		close()
	else:
		_show_menu()

func close() -> void:
	_direta = false
	equipment.visible = false
	visible = false
	get_tree().paused = false

func _show_menu() -> void:
	options.visible = false
	equipment.visible = false
	menu.visible = true
	resume_button.grab_focus()

func _show_equipment() -> void:
	menu.visible = false
	equipment.visible = true

func _show_options() -> void:
	menu.visible = false
	options.visible = true

func _on_save() -> void:
	if SaveManager.save_game(player):
		status_label.text = "Jogo salvo"
		status_label.modulate = Color("9fdc86")
	else:
		status_label.text = "Não foi possível salvar"
		status_label.modulate = Color("ff8a7a")

func _on_quit() -> void:
	var can_save := GameData.current_slot >= 0
	var msg := "Salvar e voltar ao menu principal?" if can_save else "Voltar ao menu principal? O progresso não será salvo."
	var ok: bool = await ConfirmDialog.ask(self, msg, "Salvar e sair" if can_save else "Sair")
	if not ok:
		resume_button.grab_focus()
		return
	if can_save:
		SaveManager.save_game(player)
	GameData.in_game = false
	Transition.change_scene(TITLE_SCENE)
