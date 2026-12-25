class_name EstadoDesenho
extends Node2D
# O que um estado põe em volta do corpo enquanto dura: as raízes de quem está preso.
# O campo `desenho` do estado (data/world/especiais.json) diz qual.

const CRESCE := 0.14
const TONS := [Color("4a3626"), Color("7a5a3c"), Color("9a7a4e"), Color("8fae5a")]
const RAIZES := [[-10, 11, 0.0, 1], [-6, 17, 1.3, 1], [0, 10, 2.4, -1], [5, 19, 0.6, -1], [10, 12, 3.0, -1]]      # x, altura, ondulação, para onde enrola

var saindo := false
var _k := 0.0

func _process(delta: float) -> void:
	_k = move_toward(_k, 0.0 if saindo else 1.0, delta / CRESCE)
	if saindo and _k <= 0.0:
		queue_free()
	queue_redraw()

func _draw() -> void:
	for r in RAIZES:
		var alto := int(r[1] * _k)
		for h in alto:
			var s: float = float(h) / float(r[1])
			var x := roundi(r[0] + r[3] * s * s * 7.0 + sin(h * 0.45 + r[2]) * 1.6)
			var gordo := 3 if s < 0.35 else (2 if s < 0.75 else 1)
			draw_rect(Rect2(x, 1 - h, gordo, 1), TONS[1])
			if gordo > 1:
				draw_rect(Rect2(x + gordo - 1, 1 - h, 1, 1), TONS[0])
			if gordo > 2:
				draw_rect(Rect2(x, 1 - h, 1, 1), TONS[2])
			if h == int(r[1] * 0.6):              # um broto
				draw_rect(Rect2(x - r[3] * 2, -h, 2, 1), TONS[3])
