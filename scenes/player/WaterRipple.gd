class_name WaterRipple
extends Node2D
# Anel d'água em volta do corpo na linha d'água (Player). Duas metades: a de trás
# fica antes do sprite na árvore (atrás do corpo), a da frente depois. Pixel a pixel,
# com um segundo anel que abre e some (mais rápido andando/nadando).

const COLOR := Color(0.88, 0.97, 0.95, 0.75)

var line := 0.0          # px acima do pé (0 = fora d'água: não desenha)
var half_width := 8.0
var front := true
var moving := false
var _t := 0.0

func _process(delta: float) -> void:
	if line <= 0.0:
		if visible:
			visible = false
		return
	visible = true
	_t += delta * (1.3 if moving else 0.55)
	queue_redraw()

func _draw() -> void:
	if line <= 0.0:
		return
	var rx := half_width
	var ry := maxf(1.5, rx * 0.3)
	_half_ellipse(rx, ry, COLOR)
	var k := fmod(_t, 1.0)
	_half_ellipse(rx + 6.0 * k, ry + 2.0 * k, Color(COLOR, 0.5 * (1.0 - k)))

func _half_ellipse(rx: float, ry: float, c: Color) -> void:
	var a0 := 0.0 if front else PI
	var n := int(rx * 3.0) + 8
	var last := Vector2(INF, INF)
	for i in n:
		var a := a0 + PI * float(i) / float(n - 1)
		var p := Vector2(roundf(cos(a) * rx), roundf(sin(a) * ry - line))
		if p != last:
			draw_rect(Rect2(p, Vector2.ONE), c)
			last = p
