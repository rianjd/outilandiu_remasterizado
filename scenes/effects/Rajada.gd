class_name Rajada
extends Node2D
# Uma leva de partículas de um efeito (Efeitos.gd): lascas, riscos e anéis, tudo em pixel
# inteiro (a fumaça é a Nuvem.gd). Os nós são reaproveitados (Efeitos guarda os livres). A origem é o chão.

enum {LASCA, RISCO, ANEL}
const TIPOS := {"lasca": LASCA, "risco": RISCO, "anel": ANEL}

class P:
	var tipo: int
	var pos: Vector2
	var vel: Vector2
	var t := 0.0
	var vida := 0.3
	var tam := Vector2.ONE       # lasca: lado; risco: comprimento; anel: raio de -> até
	var cor: Color
	var grav := 0.0
	var freio := 0.0
	var grosso := 1.0            # risco: px de espessura (afina para 1 no fim)
	var chao := INF              # y em que a lasca quica

var parts: Array[P] = []
var livre := true

func _process(delta: float) -> void:
	var vivas := false
	for p in parts:
		p.t += delta
		if p.t >= p.vida:
			continue
		vivas = true
		if p.t < 0.0:
			continue
		p.vel *= exp(-p.freio * delta)
		p.vel.y += p.grav * delta
		p.pos += p.vel * delta
		if p.pos.y > p.chao:
			p.pos.y = p.chao
			p.vel = Vector2(p.vel.x * 0.5, -p.vel.y * 0.35)
	if vivas:
		queue_redraw()
	else:
		solta()

func solta() -> void:
	parts.clear()
	livre = true
	visible = false
	set_process(false)

func _draw() -> void:
	for p in parts:
		if p.t < 0.0 or p.t >= p.vida:
			continue
		var k := p.t / p.vida
		match p.tipo:
			LASCA:
				draw_rect(Rect2(p.pos.round(), Vector2.ONE * maxf(1.0, roundf(p.tam.x))), Color(p.cor, p.cor.a * minf(1.0, (1.0 - k) * 3.0)))
			RISCO:       # encurta pela cauda enquanto some
				var d := p.vel.normalized() * p.tam.x * (1.0 - k * k)
				_linha(p.pos, p.pos - d, Color(p.cor, p.cor.a * (1.0 - k * k)), 0.0 if k > 0.55 else p.grosso - 1.0)
			ANEL:
				var e := 1.0 - (1.0 - k) * (1.0 - k)
				_elipse(p.pos, lerpf(p.tam.x, p.tam.y, e), p.grav, Color(p.cor, p.cor.a * (1.0 - k)))

# Reta em pixels inteiros (nada de borda na resolução da tela)
func _linha(a: Vector2, b: Vector2, c: Color, gordo := 0.0) -> void:
	var d := b - a
	var n := int(maxf(absf(d.x), absf(d.y)))
	var deitada := absf(d.x) >= absf(d.y)
	var ini := a.round()
	var ult := ini
	for i in range(1, n + 1):
		var q := (a + d * float(i) / float(n)).round()
		if (q.y != ini.y) if deitada else (q.x != ini.x):
			draw_rect(Rect2(ini, Vector2.ZERO).expand(ult).grow_individual(0, 0, 1 + gordo, 1 + gordo), c)
			ini = q
		ult = q
	draw_rect(Rect2(ini, Vector2.ZERO).expand(ult).grow_individual(0, 0, 1 + gordo, 1 + gordo), c)

func _elipse(o: Vector2, r: float, achata: float, c: Color) -> void:
	var n := int(r * 6.0) + 8
	var visto := {}
	for i in n:
		var a := TAU * i / n
		var q := (o + Vector2(cos(a) * r, sin(a) * r * achata)).round()
		if not visto.has(q):
			visto[q] = true
			draw_rect(Rect2(q, Vector2.ONE), c)
