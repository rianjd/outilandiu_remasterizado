class_name DustPuff
extends Node2D
# Fumacinha de poeira do chão (corrida e dash): alguns pixels que sobem,
# se espalham para trás e somem rápido.

const COLORS := [Color(0.62, 0.50, 0.41, 0.55), Color(0.52, 0.40, 0.33, 0.45), Color(0.74, 0.66, 0.54, 0.4)]

var back := Vector2.ZERO      # para onde a poeira vai (contrário do movimento)
var count := 4
var life := 0.45
var _parts: Array = []        # [pos, vel, cor, tamanho]
var _t := 0.0

func _ready() -> void:
	for i in count:
		var v := back * randf_range(8.0, 18.0) + Vector2(randf_range(-6.0, 6.0), randf_range(-10.0, -4.0))
		var pos := Vector2(randf_range(-2.0, 2.0), randf_range(-1.0, 0.0))
		_parts.append([pos, v, COLORS[randi() % COLORS.size()], 1.0 if randf() < 0.6 else 2.0])

func _process(delta: float) -> void:
	_t += delta
	if _t >= life:
		queue_free()
		return
	for p in _parts:
		p[0] += p[1] * delta
		p[1] *= 1.0 - 4.0 * delta          # o ar freia a poeira
	modulate.a = 1.0 - _t / life
	queue_redraw()

func _draw() -> void:
	for p in _parts:
		var s: float = p[3]
		draw_rect(Rect2(p[0].round(), Vector2(s, s)), p[2])
