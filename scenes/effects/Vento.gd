class_name Vento
extends Node2D
# Fios de vento em volta de quem corre ou arranca (Efeitos.gd): poucos e finos. Cada um nasce num
# ponto do mundo com o rumo daquela hora, corre para trás, estica, afina e some. Virar não mexe
# nos que já estão no ar: só os próximos saem no rumo novo.
# Quantos e como, por opção: camera.<opção>.vento em data/world/efeitos.json.

class Fio:
	var pos: Vector2
	var dir: Vector2
	var vel: float
	var tam: float
	var vida: float
	var a: float
	var t := 0.0

const COR := Color(0.96, 0.95, 0.89)
const PONTOS := 7

var fios: Array[Fio] = []
var _deve := 0.0                 # fração do próximo fio

func _init() -> void:
	z_index = 3

# g: por_s, lado e adiante (px a partir do corpo), tam, vel, vida, a
func sopra(g: Dictionary, delta: float, onde: Vector2, rumo: Vector2, forca: float, rng: RandomNumberGenerator) -> void:
	_deve = _deve + delta * float(g.por_s) if not g.is_empty() and forca > 0.0 else 0.0
	while _deve >= 1.0:
		_deve -= 1.0
		var f := Fio.new()
		var acaso := func(v: Array) -> float: return rng.randf_range(v[0], v[1])
		f.dir = -rumo
		f.pos = onde + rumo * acaso.call(g.adiante) + rumo.orthogonal() * acaso.call(g.lado) * (1.0 if rng.randf() < 0.5 else -1.0)
		f.vel = acaso.call(g.vel)
		f.tam = acaso.call(g.tam)
		f.vida = acaso.call(g.vida)
		f.a = float(g.a) * forca
		fios.append(f)

func _process(delta: float) -> void:
	if fios.is_empty():
		return
	for f in fios:
		f.t += delta
	fios = fios.filter(func(f: Fio): return f.t < f.vida)
	queue_redraw()

func _draw() -> void:
	for f in fios:
		var k := f.t / f.vida
		var ponta := f.pos + f.dir * f.vel * f.t
		var tam := f.tam * smoothstep(0.0, 0.4, k) * (1.0 - 0.6 * smoothstep(0.5, 1.0, k))
		var a := f.a * smoothstep(0.0, 0.25, k) * (1.0 - smoothstep(0.45, 1.0, k))
		_fio(ponta, f.dir * tam, a * 0.7, 0.3)
		_fio(ponta - f.dir * tam * 0.2, f.dir * tam * 0.5, a * 0.6, 0.8)      # miolo: mais grosso no meio

# Some nas duas pontas. Borda macia, na resolução da tela: em pixel do mundo, andaria aos pulinhos
func _fio(ponta: Vector2, d: Vector2, a: float, grosso: float) -> void:
	if a < 0.004 or d.length() < 1.0:
		return
	var p := PackedVector2Array()
	var c := PackedColorArray()
	for i in PONTOS:
		var s := float(i) / (PONTOS - 1)
		p.append(ponta - d * s)
		c.append(Color(COR, a * sin(PI * pow(s, 0.7))))
	draw_polyline_colors(p, c, grosso, true)
