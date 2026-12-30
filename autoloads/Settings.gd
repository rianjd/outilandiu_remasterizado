extends Node
# Autoload "Settings": volumes, tela cheia, efeitos de ambiente, avisos de tecla e marcas, salvos em user://settings.cfg

const PATH := "user://settings.cfg"
const BUSES := {"master": "Master", "music": "Music", "sfx": "SFX"}

var volumes := {"master": 0.8, "music": 0.6, "sfx": 0.8}   # 0..1 linear
var fullscreen := false
var tremida := 1.0        # 0..1: tremida e movimento extra da câmera (Efeitos.gd)
var claroes := 1.0        # 0..1: clarões, vinheta de dano e riscos de velocidade
var ambient_fx := true    # água/vento animados (AmbientFx); desligar em PCs fracos
var avisos_tecla := true  # avisos de tecla no rodapé (AvisoTeclas)
var marcas := true        # "?" e "!" sobre os moradores (Marcas.gd)

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	# desliza entre dois passos da física só quem pede (o corpo do jogador e a câmera dele); o resto anda no quadro da tela
	get_tree().root.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_ensure_buses()
	_load()
	apply()

func set_volume(key: String, value: float) -> void:
	volumes[key] = clampf(value, 0.0, 1.0)
	_apply_volume(key)

func set_fullscreen(on: bool) -> void:
	fullscreen = on
	DisplayServer.window_set_mode(
		DisplayServer.WINDOW_MODE_FULLSCREEN if on else DisplayServer.WINDOW_MODE_WINDOWED)

func set_ambient_fx(on: bool) -> void:
	ambient_fx = on
	AmbientFx.set_enabled(on)

func apply() -> void:
	for key in volumes:
		_apply_volume(key)
	if fullscreen:
		set_fullscreen(true)
	AmbientFx.set_enabled(ambient_fx)

func save() -> void:
	var cfg := ConfigFile.new()
	for key in volumes:
		cfg.set_value("audio", key, volumes[key])
	cfg.set_value("video", "fullscreen", fullscreen)
	cfg.set_value("video", "ambient_fx", ambient_fx)
	cfg.set_value("video", "tremida", tremida)
	cfg.set_value("video", "claroes", claroes)
	cfg.set_value("jogo", "avisos_tecla", avisos_tecla)
	cfg.set_value("jogo", "marcas", marcas)
	cfg.save(PATH)

func _load() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(PATH) != OK:
		return
	for key in volumes:
		volumes[key] = cfg.get_value("audio", key, volumes[key])
	fullscreen = cfg.get_value("video", "fullscreen", false)
	ambient_fx = cfg.get_value("video", "ambient_fx", true)
	tremida = cfg.get_value("video", "tremida", 1.0)
	claroes = cfg.get_value("video", "claroes", 1.0)
	avisos_tecla = cfg.get_value("jogo", "avisos_tecla", true)
	marcas = cfg.get_value("jogo", "marcas", true)

func _apply_volume(key: String) -> void:
	var idx := AudioServer.get_bus_index(BUSES[key])
	if idx < 0:
		return
	var v: float = volumes[key]
	AudioServer.set_bus_mute(idx, v <= 0.001)
	AudioServer.set_bus_volume_db(idx, linear_to_db(maxf(v, 0.001)))

# Garante os canais mesmo se o default_bus_layout.tres não for carregado
func _ensure_buses() -> void:
	for bus_name in ["Music", "SFX"]:
		if AudioServer.get_bus_index(bus_name) < 0:
			AudioServer.add_bus()
			var idx := AudioServer.bus_count - 1
			AudioServer.set_bus_name(idx, bus_name)
			AudioServer.set_bus_send(idx, "Master")
