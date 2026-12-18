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
var equipment: EquipmentPanel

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
	equipment.closed.connect(_show_menu)
	%EquipButton.pressed.connect(_show_equipment)

func setup(p: Player) -> void:
	player = p
	equipment.player = p

func _unhandled_input(event: InputEvent) -> void:
	if not event.is_action_pressed("pause"):
		return
	if Transition._busy:
		return
	get_viewport().set_input_as_handled()
	if not visible:
		open()
	elif options.visible or equipment.visible:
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

func close() -> void:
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
