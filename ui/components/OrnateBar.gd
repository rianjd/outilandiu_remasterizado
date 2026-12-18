@tool
extends Control
class_name OrnateBar
# Barra com a moldura de ferro/ouro de images/gui/lifeBarFramelg.png.
# O preenchimento é desenhado por baixo do "vidro" semitransparente da moldura.
# Ao perder valor, uma trilha clara fica para trás e some aos poucos.

const FRAME := preload("res://images/gui/lifeBarFramelg.png")
const FILL_RECT := Rect2(20, 7, 154, 10)    # área interna da moldura (192x24)

@export var fill_color: Color = Color("c8433a"):
	set(v): fill_color = v; queue_redraw()
@export var max_value: float = 100.0:
	set(v): max_value = maxf(v, 0.001); queue_redraw()
@export var value: float = 100.0:
	set(v):
		var old := value
		value = clampf(v, 0.0, max_value)
		if not Engine.is_editor_hint() and value < old:
			_trail_delay = 0.4        # segura a trilha antes de descer
		queue_redraw()
@export var show_text: bool = true
@export var text_suffix: String = ""

var _shown: float = 100.0     # valor exibido (anima até `value`)
var _trail: float = 100.0     # trilha de dano
var _trail_delay: float = 0.0

func _ready() -> void:
	custom_minimum_size = Vector2(192, 24)
	_shown = value
	_trail = value

func _process(delta: float) -> void:
	if Engine.is_editor_hint():
		_shown = value
		_trail = value
		return
	var changed := false
	if not is_equal_approx(_shown, value):
		_shown = move_toward(_shown, value, max_value * 2.5 * delta)
		changed = true
	if _trail_delay > 0.0:
		_trail_delay -= delta
	elif _trail > _shown:
		_trail = move_toward(_trail, _shown, max_value * 0.8 * delta)
		changed = true
	if _trail < _shown:
		_trail = _shown
	if changed:
		queue_redraw()

func _draw() -> void:
	var r := FILL_RECT
	var trail_w := r.size.x * clampf(_trail / max_value, 0.0, 1.0)
	var fill_w := r.size.x * clampf(_shown / max_value, 0.0, 1.0)

	draw_rect(r, Color(0.04, 0.03, 0.05, 0.9))
	if trail_w > 0.0:
		draw_rect(Rect2(r.position, Vector2(trail_w, r.size.y)), Color(1, 0.92, 0.8, 0.85))
	if fill_w > 0.0:
		draw_rect(Rect2(r.position, Vector2(fill_w, r.size.y)), fill_color)
		# brilho no topo e sombra embaixo dão volume ao preenchimento
		draw_rect(Rect2(r.position, Vector2(fill_w, 2)), fill_color.lightened(0.35))
		draw_rect(Rect2(r.position + Vector2(0, r.size.y - 2), Vector2(fill_w, 2)), fill_color.darkened(0.35))

	draw_texture(FRAME, Vector2.ZERO)

	if show_text:
		var font := get_theme_font("font", "HudLabel")
		var fsize := 12
		var text := "%d / %d%s" % [roundi(value), roundi(max_value), text_suffix]
		var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize).x
		var pos := Vector2((192 - w) / 2.0, 16)
		draw_string_outline(font, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize, 4, Color(0, 0, 0, 0.9))
		draw_string(font, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize, Color("efe4cc"))
