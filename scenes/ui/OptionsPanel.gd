extends PanelContainer
# Painel de opções (volumes, tela cheia, tremida e clarões). Usado na tela inicial e na pausa.

signal closed

@onready var master_slider: HSlider = %MasterSlider
@onready var music_slider: HSlider  = %MusicSlider
@onready var sfx_slider: HSlider    = %SfxSlider
@onready var fullscreen_check: CheckBox = %FullscreenCheck
@onready var back_button: Button    = %BackButton

func _ready() -> void:
	_bind(master_slider, "master", %MasterValue)
	_bind(music_slider, "music", %MusicValue)
	_bind(sfx_slider, "sfx", %SfxValue)

	_liga(%TremidaSlider, %TremidaValue, Settings.tremida, func(v: float): Settings.tremida = v)
	_liga(%ClaroesSlider, %ClaroesValue, Settings.claroes, func(v: float): Settings.claroes = v)

	fullscreen_check.button_pressed = Settings.fullscreen
	fullscreen_check.toggled.connect(Settings.set_fullscreen)
	%AmbientCheck.button_pressed = Settings.ambient_fx
	%AmbientCheck.toggled.connect(Settings.set_ambient_fx)
	%AvisosCheck.button_pressed = Settings.avisos_tecla
	%AvisosCheck.toggled.connect(func(on): Settings.avisos_tecla = on)
	%MarcasCheck.button_pressed = Settings.marcas
	%MarcasCheck.toggled.connect(func(on): Settings.marcas = on)
	back_button.pressed.connect(close)
	visibility_changed.connect(func(): if visible: master_slider.grab_focus.call_deferred())

func _bind(slider: HSlider, key: String, value_label: Label) -> void:
	_liga(slider, value_label, Settings.volumes[key], func(v: float): Settings.set_volume(key, v))

func _liga(slider: HSlider, value_label: Label, valor: float, muda: Callable) -> void:
	slider.value = valor
	value_label.text = "%d%%" % roundi(slider.value * 100)
	slider.value_changed.connect(func(v: float):
		muda.call(v)
		value_label.text = "%d%%" % roundi(v * 100))

func close() -> void:
	Settings.save()
	closed.emit()

func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		close()
