class_name Footprint
extends Node2D
# Pegada bem de leve que some rápido (fica no chão, atrás de quem pisou).

const COLOR := Color(0.10, 0.07, 0.12, 0.16)
const LIFE := 0.7

func _ready() -> void:
	var t := create_tween()
	t.tween_interval(LIFE * 0.3)
	t.tween_property(self, "modulate:a", 0.0, LIFE * 0.7)
	t.tween_callback(queue_free)

func _draw() -> void:
	draw_rect(Rect2(-1, 0, 2, 1), COLOR)
