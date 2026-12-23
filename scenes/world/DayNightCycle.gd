extends Node
# Ciclo de dia e noite (substitui toggleDayNight(), fadeIn(), fadeOut() de world.js).
#
# O relógio é contínuo: a hora sai do tempo de jogo salvo (GameData.playtime),
# então um save carregado volta na mesma hora. O CanvasModulate passa por um
# gradiente madrugada → amanhecer → dia → pôr do sol → crepúsculo → noite;
# `light_factor` (0 de dia, 1 à noite) acende as luzes (NightLights) e a
# vinheta noturna. Áudio: ambiente/música de dia, grilos à noite.

signal phase_changed(phase: String)

@onready var canvas_modulate: CanvasModulate = $"../CanvasModulate"
@onready var ambient_player: AudioStreamPlayer = $AmbientPlayer
@onready var night_player: AudioStreamPlayer   = $NightPlayer
@onready var music_player: AudioStreamPlayer   = $MusicPlayer

@export var day_length := 480.0   # segundos reais por dia completo (24 h de jogo)
const START_HOUR := 7.0           # jogo novo começa de manhã

# Gradiente de cor (hora, cor do CanvasModulate). Interpolado com suavização.
const GRADE := [
	[0.0,  Color(0.21, 0.25, 0.44)],
	[4.2,  Color(0.23, 0.26, 0.46)],
	[5.2,  Color(0.42, 0.36, 0.56)],   # antes do sol: violeta
	[6.0,  Color(0.86, 0.60, 0.58)],   # aurora rosada
	[6.8,  Color(1.00, 0.86, 0.72)],   # nascer do sol quente
	[8.0,  Color(1.00, 1.00, 1.00)],
	[16.0, Color(1.00, 0.98, 0.94)],
	[17.4, Color(1.00, 0.85, 0.66)],   # hora dourada
	[18.4, Color(0.92, 0.60, 0.50)],   # pôr do sol
	[19.2, Color(0.55, 0.42, 0.60)],   # crepúsculo roxo
	[20.2, Color(0.27, 0.29, 0.50)],
	[24.0, Color(0.21, 0.25, 0.44)],
]
const PHASES := [[5.0, "Madrugada"], [7.0, "Amanhecer"], [17.0, "Dia"], [19.5, "Entardecer"], [24.0, "Noite"]]
const DAY_START := 5.5     # is_day (áudio, HUD)
const DAY_END := 19.0
const NIGHT_VIGNETTE := 0.55

var hour := START_HOUR
var is_day: bool = true
var light_factor := 0.0
var phase := ""
var lights: Node2D        # NightLights.gd (preload: não depende do cache de class_name)

var freeze_hour := -1.0   # >= 0: relógio parado nesta hora (debug "sempre dia")
var _base_volume := {}     # volume definido na cena para cada player de áudio
var _vignette: ColorRect
var _audio_tween: Tween

func _ready() -> void:
	for p in [ambient_player, night_player, music_player]:
		_base_volume[p] = p.volume_db
	lights = preload("res://scenes/world/NightLights.gd").new()
	lights.name = "NightLights"
	add_child(lights)
	_setup_vignette()
	_update(true)
	if is_day:
		ambient_player.play()
		music_player.play()
	else:
		night_player.play()

func _setup_vignette() -> void:
	var layer := CanvasLayer.new()
	layer.name = "NightVignette"
	layer.layer = 1   # acima do mundo; mesmo layer do HUD, mas criado antes (fica embaixo)
	add_child(layer)
	_vignette = ColorRect.new()
	_vignette.set_anchors_preset(Control.PRESET_FULL_RECT)
	_vignette.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://ui/shaders/vignette.gdshader")
	mat.set_shader_parameter("tint", Color(0.02, 0.03, 0.09))
	mat.set_shader_parameter("inner", 0.42)
	mat.set_shader_parameter("outer", 1.2)
	mat.set_shader_parameter("intensity", 0.0)
	_vignette.material = mat
	_vignette.visible = false
	layer.add_child(_vignette)

# ─── Relógio ──────────────────────────────────────────────────────────────────

func _clock_hours() -> float:
	return START_HOUR + GameData.playtime * 24.0 / day_length

# Força uma hora do dia (debug, testes). O relógio continua andando dali.
func set_hour(h: float) -> void:
	var total := _clock_hours() + GameData.clock_offset
	GameData.clock_offset += floor(total / 24.0) * 24.0 + h - total   # mesmo dia: o dia nunca volta
	if freeze_hour >= 0.0:
		freeze_hour = fposmod(h, 24.0)
	_update(false)

# Avança o relógio até a próxima vez que der esta hora (World.sleep)
func advance_to_hour(h: float) -> void:
	var total := _clock_hours() + GameData.clock_offset
	var target: float = floor(total / 24.0) * 24.0 + h
	if target <= total:
		target += 24.0
	GameData.clock_offset += target - total
	if freeze_hour >= 0.0:
		freeze_hour = fposmod(h, 24.0)
	_update(false)

# Dia de jogo (conta a partir de 0 no jogo novo): "uma vez por dia" dos NPCs
func day_number() -> int:
	return int(floor((_clock_hours() + GameData.clock_offset) / 24.0))

func clock_text() -> String:
	var m := int(hour * 60.0) % (24 * 60)
	return "%02d:%02d" % [m / 60, m % 60]

func _process(_delta: float) -> void:
	_update(false)

# Luz ambiente de um interior (alpha > 0): substitui a cor do dia/noite e
# desliga as luzes do mapa enquanto o jogador está lá dentro. O relógio segue.
var ambient_override := Color(0, 0, 0, 0)
# Sala com velas e lareira (alpha > 0): lá dentro não há cor de céu, vai do
# claro do dia até esta cor à noite, com as luzes da sala acesas (NightLights).
var indoor_night := Color(0, 0, 0, 0)

func _update(initial: bool) -> void:
	hour = freeze_hour if freeze_hour >= 0.0 else fposmod(_clock_hours() + GameData.clock_offset, 24.0)
	if hour < 12.0:
		light_factor = 1.0 - smoothstep(5.2, 7.2, hour)
	else:
		light_factor = smoothstep(17.6, 20.0, hour)
	var inside := ambient_override.a > 0.0
	var sky := grade_at(hour) if indoor_night.a == 0.0 else Color.WHITE.lerp(indoor_night, light_factor)
	canvas_modulate.color = Color(ambient_override, 1.0) if inside else sky
	lights.visible = not inside
	lights.factor = light_factor
	_vignette.visible = light_factor > 0.01 and not inside
	_vignette.material.set_shader_parameter("intensity", light_factor * NIGHT_VIGNETTE)

	var p := phase_at(hour)
	if p != phase:
		phase = p
		phase_changed.emit(phase)

	var day := hour >= DAY_START and hour < DAY_END
	if day != is_day:
		is_day = day
		if not initial:
			_on_day_changed()

static func grade_at(h: float) -> Color:
	for i in range(1, GRADE.size()):
		if h <= GRADE[i][0]:
			var a: Array = GRADE[i - 1]
			var b: Array = GRADE[i]
			var t := smoothstep(0.0, 1.0, (h - a[0]) / (b[0] - a[0]))
			return (a[1] as Color).lerp(b[1], t)
	return GRADE[0][1]

static func phase_at(h: float) -> String:
	for p in PHASES:
		if h < p[0]:
			return p[1]
	return PHASES[-1][1]

# ─── Luzes (API para o mapa / streaming de chunks) ───────────────────────────

func register_light_sources_from_layer(layer: TileMapLayer) -> int:
	return lights.register_layer(layer)

func unregister_light_sources_from_layer(layer: TileMapLayer) -> void:
	lights.unregister_layer(layer)

# ─── Áudio ────────────────────────────────────────────────────────────────────

func _on_day_changed() -> void:
	if _audio_tween:
		_audio_tween.kill()
	_audio_tween = create_tween().set_parallel(true)
	if is_day:
		_crossfade(night_player, ambient_player, 20.0)
		_crossfade(null, music_player, 20.0)
	else:
		_crossfade(ambient_player, night_player, 20.0)
		_crossfade(music_player, null, 10.0)

func _crossfade(fade_out: AudioStreamPlayer, fade_in: AudioStreamPlayer, duration: float) -> void:
	var tw := _audio_tween
	if fade_out:
		tw.tween_property(fade_out, "volume_db", -80.0, duration * 0.3)
		tw.tween_callback(fade_out.stop).set_delay(duration * 0.3)
	if fade_in:
		if not fade_in.playing:
			fade_in.volume_db = -80.0
			fade_in.play()
		tw.tween_property(fade_in, "volume_db", _base_volume.get(fade_in, 0.0), duration)
