class_name EspecialTiro
extends Node2D
# Golpe especial que sai voando: o cuspe de resina, os cacos do umbrali, o fardo do brennan.
# Anda no chão, na altura do corpo; acerta quem tocar. Dados em `tiro`, data/world/especiais.json.

const RAIO := 9.0
const FORMAS := {      # pontos do desenho: [cor, x, y, l, a], virado para a direita
	"resina": [["b46824", -4, -3, 9, 6], ["e89e34", -3, -4, 7, 7], ["e89e34", -7, -1, 4, 3], ["ffe08c", -1, -3, 3, 2]],
	"fardo": [["6d4f3c", -8, -4, 16, 9], ["c8b88c", -7, -4, 14, 8], ["d8c89e", -7, -4, 14, 3], ["8a4a42", -5, -4, 2, 8], ["8a4a42", 3, -4, 2, 8], ["e8cf86", -8, -2, 2, 4], ["e8cf86", 6, -2, 2, 4]],
	"cacos": [["4e4074", -5, -1, 11, 3], ["4e4074", -3, -2, 7, 5], ["8a6cc4", -4, -1, 9, 2], ["8a6cc4", -2, -2, 5, 4], ["c8a8f8", -2, -1, 6, 1], ["f4e8ff", 1, -1, 2, 1]],
}

var quem: Node2D
var e: Dictionary
var dir := Vector2.RIGHT
var ataque := 0.0
var alt := 14.0
var acertou := Callable()          # a cada um que pega
var _andou := 0.0
var _voltando := false
var _pegos := {}
var _t := 0.0

static func solta(de: Node2D, esp: Dictionary, para: Vector2, atk: float, altura: float, ao_acertar := Callable()) -> EspecialTiro:
	var t := EspecialTiro.new()
	t.quem = de
	t.e = esp
	t.dir = para
	t.ataque = atk
	t.alt = altura
	t.acertou = ao_acertar
	t.position = de.position + para * 8.0
	de.get_parent().add_child(t)
	return t

func _physics_process(delta: float) -> void:
	if not is_instance_valid(quem):      # quem soltou sumiu: o golpe some junto
		queue_free()
		return
	_t += delta
	var passo := float(e.tiro.vel) * delta
	if _voltando:
		if global_position.distance_to(quem.global_position) < passo + 6.0:
			queue_free()
			return
		dir = global_position.direction_to(quem.global_position)
	elif _andou >= float(e.alcance) or _parede(passo):
		if not e.tiro.get("volta", false):
			_acaba()
			return
		_voltando = true
		_pegos.clear()
	position += dir * passo
	_andou += passo
	queue_redraw()
	for n in Especial.vivos(quem):
		if n in _pegos or not Especial.caixa(n).grow(RAIO).has_point(global_position - Vector2(0, alt)):
			continue
		_pegos[n] = true
		Especial.acerta(quem, n, e, ataque)
		if acertou.is_valid():
			acertou.call()
		if e.tiro.get("um", false):
			_acaba()
			return

# Casa, pedra e árvore param o golpe
func _parede(passo: float) -> bool:
	var q := PhysicsRayQueryParameters2D.create(global_position, global_position + dir * (passo + 4.0), 1)
	if quem is CollisionObject2D:
		q.exclude = [quem.get_rid()]
	var r := get_world_2d().direct_space_state.intersect_ray(q)
	return not r.is_empty() and not (r.collider is Enemy or r.collider is VillagerNpc or r.collider is Player)

func _acaba() -> void:
	if str(e.tiro.bate) != "":
		Efeitos.toca(self, str(e.tiro.bate), {"em": global_position, "alt": alt * 0.6, "dir": dir})
	queue_free()

func _draw() -> void:
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.45))
	draw_circle(Vector2.ZERO, 5.0, Color(0.1, 0.1, 0.14, 0.28))
	var arco := sin(clampf(_andou / float(e.alcance), 0.0, 1.0) * PI) * (10.0 if e.tiro.desenho == "fardo" else 3.0)
	if e.tiro.desenho == "cacos":           # cinco pedaços girando em leque
		for i in 5:
			var c := Vector2(0, -alt) + dir.orthogonal() * (i - 2) * 7.0 - dir * absf(i - 2.0) * 5.0 + dir * sin(_t * 18.0 + i * 1.7) * 2.0
			draw_set_transform(Vector2.ZERO)
			for r in 3:                                  # rastro
				draw_rect(Rect2((c - dir * (8.0 + r * 4.0)).round(), Vector2(3 - r, 1)), Color(0.66, 0.53, 0.88, 0.6 - r * 0.18))
			_forma(c, dir.angle())
		return
	_forma(Vector2(0, -alt - arco), snappedf(_t * 16.0, PI / 2.0) if e.tiro.desenho == "fardo" else dir.angle())

func _forma(onde: Vector2, giro: float) -> void:
	draw_set_transform(onde.round(), snappedf(giro, PI / 2.0))
	for p in FORMAS[e.tiro.desenho]:
		draw_rect(Rect2(p[1], p[2], p[3], p[4]), Color(p[0]))
