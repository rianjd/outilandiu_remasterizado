class_name Nuvem
extends CanvasGroup
# Fumaça e poeira (Efeitos.gd, tipo "nuvem"): os tufos de uma ação se juntam numa massa só.
# Cada tufo cresce depressa, segura e some ENCOLHENDO, então a nuvem se abre em pedaços menores.
# Um tom por vez para todos os tufos (a sombra de um nunca cai sobre a luz do outro) e tudo
# opaco; a leve transparência é do conjunto (CanvasGroup), sem mancha onde se sobrepõem.

const JUNTA := 72.0              # px: tufo mais longe que isto da origem começa outra nuvem
const DISCOS := 13               # raio máximo de um disco
const CELA := DISCOS * 2 + 1
const VEU := 0.9
# por tom: [raio, desvio para a luz] em fração do tufo; o brilho só nos tufos de cima
const CAMADAS := [[1.0, 0.0], [0.93, 0.13], [0.7, 0.3], [0.42, 0.5]]
const LUZ := Vector2(-0.5, -0.86)
const LOBOS := [[0.0, 0.0, 1.0], [0.0, 0.72, 0.66], [2.2, 0.66, 0.6], [4.1, 0.7, 0.55]]   # ângulo, distância, raio

class T:
	var pos: Vector2
	var vel: Vector2
	var t := 0.0
	var vida := 0.5
	var raio := 5.0
	var freio := 4.0
	var sobe := 8.0              # px/s que ela continua subindo depois de frear
	var ang := 0.0
	var gira := 0.0
	var brilha := false

var tufos: Array[T] = []
var tons: Array[Color] = []
var livre := true
var frente := false
var _tela := Node2D.new()
static var _tex: Texture2D

func _init() -> void:
	add_child(_tela)
	_tela.draw.connect(_desenha)
	self_modulate.a = VEU
	fit_margin = 4.0

func aceita(onde: Vector2, t: Array[Color], na_frente: bool) -> bool:
	return not livre and frente == na_frente and tons == t and position.distance_to(onde) < JUNTA

func comeca(onde: Vector2, t: Array[Color], na_frente: bool) -> void:
	tufos.clear()
	frente = na_frente
	position = onde.round() + Vector2(0, 1 if frente else -1)     # à frente ou atrás de quem levantou a poeira
	tons = t
	livre = false
	visible = true
	set_process(true)

# claro e escuro do chão -> os quatro tons
static func quatro(claro: Color, escuro: Color) -> Array[Color]:
	return [escuro.darkened(0.1), escuro.lerp(claro, 0.35), claro.lerp(escuro, 0.12), claro.lerp(Color(1.0, 0.99, 0.95), 0.45)]

func _process(delta: float) -> void:
	var vivos := false
	for p in tufos:
		p.t += delta
		if p.t < 0.0 or p.t >= p.vida:
			vivos = vivos or p.t < 0.0
			continue
		vivos = true
		p.vel *= exp(-p.freio * delta)
		p.pos += (p.vel + Vector2(0, -p.sobe)) * delta
		p.ang += p.gira * delta
	if vivos:
		_tela.queue_redraw()
	else:
		solta()

func solta() -> void:
	tufos.clear()
	livre = true
	visible = false
	set_process(false)

# 0 -> 1 depressa, segura, e volta a 0 cada vez mais rápido
static func tamanho(k: float) -> float:
	if k < 0.16:
		return lerpf(0.45, 1.0, sin(k / 0.16 * PI * 0.5))
	return 1.0 - pow(clampf((k - 0.3) / 0.7, 0.0, 1.0), 1.6)

func _desenha() -> void:
	var tex := _discos()
	# discos deste quadro: x, y, raio, e se o tufo pega o brilho
	var ds: Array[Vector4] = []
	for p in tufos:
		if p.t < 0.0 or p.t >= p.vida:
			continue
		var k := p.t / p.vida
		var r := p.raio * tamanho(k)
		var abre := 1.0 + 0.5 * k               # os lobos se afastam enquanto encolhem
		for l in LOBOS:
			var c: Vector2 = p.pos + Vector2.from_angle(p.ang + l[0]) * Vector2(1.25, 0.8) * r * l[1] * abre
			ds.append(Vector4(c.x, c.y, r * l[2], 1.0 if p.brilha else 0.0))
	for i in CAMADAS.size():
		var m: Array = CAMADAS[i]
		for d in ds:
			if i == 3 and d.w == 0.0:
				continue
			var r := clampi(roundi(d.z * m[0]), 0, DISCOS)
			if r == 0:
				if i > 0 or d.z < 0.35:
					continue
			var c: Vector2 = (Vector2(d.x, d.y) + LUZ * d.z * m[1]).round()
			_tela.draw_texture_rect_region(tex, Rect2(c - Vector2.ONE * DISCOS, Vector2.ONE * CELA),
				Rect2(r * CELA, 0, CELA, CELA), tons[i])

static func _discos() -> Texture2D:
	if _tex == null:
		var img := Image.create(CELA * (DISCOS + 1), CELA, false, Image.FORMAT_RGBA8)
		for r in DISCOS + 1:
			for y in CELA:
				for x in CELA:
					if Vector2(x - DISCOS, y - DISCOS).length() <= r + 0.35:
						img.set_pixel(r * CELA + x, y, Color.WHITE)
		_tex = ImageTexture.create_from_image(img)
	return _tex
