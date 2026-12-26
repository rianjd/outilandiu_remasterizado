class_name Rajada
extends Node2D
# Uma leva de partículas de um efeito (Efeitos.gd): lascas, riscos e anéis, tudo em pixel
# inteiro (a fumaça é a Nuvem.gd). Os nós são reaproveitados (Efeitos guarda os livres). A origem é o chão.

enum {LASCA, RISCO, ANEL, FOGO, FOLHA}
const TIPOS := {"lasca": LASCA, "risco": RISCO, "anel": ANEL, "fogo": FOGO, "folha": FOLHA}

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
	var tons: Array              # fogo: da borda (escura) ao miolo (claro)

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
	_fogo()
	for p in parts:
		if p.t < 0.0 or p.t >= p.vida:
			continue
		var k := p.t / p.vida
		match p.tipo:
			LASCA:
				draw_rect(Rect2(p.pos.round(), Vector2.ONE * maxf(1.0, roundf(p.tam.x))), Color(p.cor, p.cor.a * minf(1.0, (1.0 - k) * 3.0)))
			FOLHA:       # fiapo de capim: plana de um lado a outro e vira no ar
				var g := p.t * 9.0 + p.tam.x * 40.0
				var o := (p.pos + Vector2(sin(g) * 2.0 * minf(1.0, p.t * 5.0), 0.0)).round()
				var deitado := cos(g * 0.5) > 0.0
				draw_rect(Rect2(o, Vector2(2, 1) if deitado else Vector2(1, 2)), Color(p.cor, p.cor.a * minf(1.0, (1.0 - k) * 3.0)))
			RISCO:       # encurta pela cauda enquanto some
				var d := p.vel.normalized() * p.tam.x * (1.0 - k * k)
				_linha(p.pos, p.pos - d, Color(p.cor, p.cor.a * (1.0 - k * k)), 0.0 if k > 0.55 else p.grosso - 1.0)
			ANEL:
				var e := 1.0 - (1.0 - k) * (1.0 - k)
				_elipse(p.pos, lerpf(p.tam.x, p.tam.y, e), p.grav, Color(p.cor, p.cor.a * (1.0 - k)))

# Labareda: as bolas se juntam numa massa só; borda escura, miolo claro. Ao envelhecer, cada uma
# perde o miolo, depois o meio, e encolhe até sumir
const CAMADAS := [[1.0, 0.0], [0.74, 0.28], [0.46, 0.52]]      # parte do raio, calor que precisa
func _fogo() -> void:
	for c in CAMADAS.size():
		for p in parts:
			var calor := 1.0 - p.t / p.vida
			if p.tipo != FOGO or p.t < 0.0 or calor <= CAMADAS[c][1]:
				continue
			_chama(p.pos, p.tam.x * CAMADAS[c][0] * minf(1.0, 0.15 + calor * 1.15), calor, p.tons[mini(c, p.tons.size() - 1)])

# Gota de fogo: embaixo redonda, em cima uma ponta que torce; quanto mais fria, mais comprida e fina
func _chama(o: Vector2, r: float, calor: float, c: Color) -> void:
	if r < 0.8:
		draw_rect(Rect2(o.round(), Vector2.ONE), c)
		return
	var alto := r * lerpf(2.6, 1.3, calor)
	for y in range(-int(alto), int(r * 0.8) + 1):
		var l: float
		var torce := 0.0
		if y < 0:
			var s := -y / alto
			l = r * (1.0 - s) * (1.0 + s * 0.4)
			torce = sin(s * 3.0 + o.x * 0.7 + calor * 6.0) * s * r * 0.5
		else:
			l = sqrt(maxf(0.0, r * r - y * y * 1.5))
		draw_rect(Rect2((o + Vector2(torce - l, y)).round(), Vector2(roundf(l * 2.0) + 1.0, 1)), c)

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
