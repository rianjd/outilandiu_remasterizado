class_name SpellAim
extends Node2D
## Mira discreta do feitiço carregado: tracejado da mão até onde ele explode,
## com o círculo da explosão. Cresce com a carga (Player._update_charge).

var dir := Vector2.RIGHT
var length := 80.0
var radius := 12.0
var color := Color.WHITE

func set_aim(d: Vector2, l: float, r: float) -> void:
	dir = d.normalized()
	length = l
	radius = r
	queue_redraw()

func _draw() -> void:
	var line := Color(color, 0.32)
	var end := dir * length
	var stop := length - radius - 2.0
	var t := 10.0
	while t + 3.0 < stop:                 # tracejado fino
		draw_line(dir * t, dir * (t + 3.0), line, 1.0)
		t += 7.0
	var side := dir.orthogonal()          # pontinha de seta antes do círculo
	var tip := dir * stop
	draw_line(tip, tip - dir * 4.0 + side * 3.0, line, 1.0)
	draw_line(tip, tip - dir * 4.0 - side * 3.0, line, 1.0)
	draw_circle(end, radius, Color(color, 0.08))
	draw_arc(end, radius, 0.0, TAU, 32, Color(color, 0.4), 1.0)
