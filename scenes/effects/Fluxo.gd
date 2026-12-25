class_name Fluxo
extends Node2D
# O Fluxo que se vê: gotas de luz que sobem, serpenteiam e se apagam, e o corpo que vira Fluxo ou
# nasce dele (docs/systems/REENCARNACAO.md). Uma cor só, a da pedra da mina.
#   Fluxo.desfaz(sprite)      no mundo: espera ele cair, e o corpo se desfaz em gotas
#   Fluxo.forma(sprite, cel)  na roleta: tudo o que o sprite mostrar é Fluxo, até toma_forma()

const TONS := [Color("2c4a70"), Color("3e6c92"), Color("6098b4"), Color("76b2ce"), Color("bee6ee")]
const CORPO := preload("res://shaders/fluxo_corpo.gdshader")
const LADO := 96                   # a ordem em que os pontos vão, em volta do pé
const CAIDO := 0.45                # s inteiro no chão, antes de começar
const DESFAZ := 1.9                # s
const TOMA := 1.5
const ANTES := -0.26               # t em que nada acendeu ainda

class Gota:
	var pos: Vector2
	var vel: Vector2
	var puxa := Vector2.INF        # gira em volta daqui e cai para dentro
	var t := 0.0
	var vida := 1.2
	var fase := 0.0
	var rastro: Array[Vector2] = []

static var _ordem: Image
static var _tex: ImageTexture

var _gotas: Array[Gota] = []
var _mat: ShaderMaterial
var _sprite: AnimatedSprite2D
var _espera := 0.0
var _anda := false                 # t está correndo
var _solta := []                   # pontos do corpo na ordem em que se vão: [ordem, posição]
var _vira := false
var _resto := 0.0
var _tempo := 0.0
var _rng := RandomNumberGenerator.new()

func _init() -> void:
	var m := CanvasItemMaterial.new()
	m.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED      # brilha também de noite
	material = m

# A vez de cada ponto: manchas que crescem, todas as vezes igualmente cheias
static func ordem() -> Image:
	if _ordem == null:
		var r := FastNoiseLite.new()
		r.seed = 11
		r.frequency = 0.11
		var l := range(LADO * LADO)
		var v := l.map(func(i): return r.get_noise_2d(i % LADO, i / LADO) + absf(hash(i) % 100) * 0.0022)
		l.sort_custom(func(a, b): return v[a] < v[b])
		_ordem = Image.create(LADO, LADO, false, Image.FORMAT_R8)
		for i in l.size():
			_ordem.set_pixel(l[i] % LADO, l[i] / LADO, Color(float(i) / l.size(), 0, 0))
		_tex = ImageTexture.create_from_image(_ordem)
	return _ordem

# Põe o corpo (com roupa, cabelo e o que ele segura) dentro de um grupo, que se pinta de uma vez
static func _veste(sprite: AnimatedSprite2D, vira: bool) -> Fluxo:
	ordem()
	var f := Fluxo.new()
	f._sprite = sprite
	f._vira = vira
	f._mat = ShaderMaterial.new()
	f._mat.shader = CORPO
	f._mat.set_shader_parameter("ordem", _tex)
	f._mat.set_shader_parameter("vira", vira)
	f._mat.set_shader_parameter("t", ANTES)
	var g := CanvasGroup.new()
	g.material = f._mat
	var pai := sprite.get_parent()
	pai.add_child(g)
	pai.move_child(g, sprite.get_index())
	sprite.reparent(g)
	pai.add_child(f)
	return f

# ─── O corpo que acaba ───────────────────────────────────────────────────────

static func desfaz(sprite: AnimatedSprite2D) -> Fluxo:
	var f := _veste(sprite, false)
	f.position = sprite.position
	f._mat.set_shader_parameter("pe", sprite.position)
	f._espera = CAIDO
	return f

# Os pontos do corpo no chão, na vez de cada um
func _pontos() -> void:
	var q := _sprite.sprite_frames.get_frame_texture(_sprite.animation, _sprite.frame)
	var im := q.get_image() if q else null
	if im == null:                  # sem janela não há desenho
		return
	if im.is_compressed():
		im.decompress()
	for y in im.get_height():
		for x in im.get_width():
			if im.get_pixel(x, y).a > 0.5 and _rng.randf() < 0.24:
				var p := (Vector2(x, y) - Vector2(im.get_size()) / 2.0 + _sprite.offset) * _sprite.scale
				_solta.append([_ordem.get_pixelv(Vector2i(p.floor()) + Vector2i(LADO, LADO) / 2).r, p])
	_solta.sort_custom(func(a, b): return a[0] > b[0])

# ─── O corpo que começa ──────────────────────────────────────────────────────

static func forma(sprite: AnimatedSprite2D) -> Fluxo:
	return _veste(sprite, true)

# Onde o sprite está agora no painel, e quanto mede um ponto do desenho
func acerta(cel: float) -> void:
	position = _sprite.position
	scale = Vector2.ONE * cel
	_mat.set_shader_parameter("pe", _sprite.position)
	_mat.set_shader_parameter("cel", cel)

func gira() -> void:                # volta a ser Fluxo
	_anda = false
	_mat.set_shader_parameter("t", ANTES)

func toma_forma() -> void:
	_anda = true

func _t() -> float:
	return float(_mat.get_shader_parameter("t"))

# ─── Quadro a quadro ─────────────────────────────────────────────────────────

func _process(delta: float) -> void:
	_tempo += delta
	_mat.set_shader_parameter("tempo", _tempo)
	if _espera > 0.0:
		# a segunda metade da queda é o corpo virando pó: em vez dela, o Fluxo
		var cai := _sprite.sprite_frames.get_frame_count(_sprite.animation) / 2 - 1
		if _sprite.animation == &"death" and _sprite.is_playing():
			if _sprite.frame < cai:
				return
			_sprite.pause()
			_sprite.frame = cai
		_espera -= delta
		if _espera <= 0.0:
			_pontos()
			_anda = true
	if _anda and _t() < 1.1:
		_mat.set_shader_parameter("t", _t() + delta * (1.1 - ANTES) / (TOMA if _vira else DESFAZ))
		while not _solta.is_empty() and _solta[-1][0] <= _t():
			_nova(_solta.pop_back()[1])
	if _vira and _t() < 0.6:        # o que ainda procura uma forma
		_resto += delta * 26.0
		while _resto > 1.0:
			_resto -= 1.0
			var meio := Vector2(0, -16)
			var g := _nova(meio + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(19.0, 25.0))
			g.puxa = meio
			g.vida = _rng.randf_range(0.7, 1.1)
	_move(delta)

func _nova(p: Vector2) -> Gota:
	var g := Gota.new()
	g.pos = p
	g.vel = Vector2(_rng.randf_range(-6, 6), _rng.randf_range(-22, -8))
	g.vida = _rng.randf_range(1.5, 3.0)
	g.fase = p.x * 0.1 + _rng.randf() * 0.5      # vizinhas andam juntas: um fio, não poeira
	_gotas.append(g)
	return g

func _move(delta: float) -> void:
	for g in _gotas:
		g.t += delta
		if g.puxa != Vector2.INF:
			var d := g.puxa - g.pos
			g.vel = d.orthogonal().normalized() * 34.0 + d * (0.6 + 2.6 * g.t / g.vida)
		else:
			g.vel.x = lerpf(g.vel.x, sin(g.t * 2.6 + g.fase) * 13.0, minf(1.0, delta * 3.0))
			g.vel.y = lerpf(g.vel.y, -44.0, minf(1.0, delta * 1.1))
		var antes := g.pos.floor()
		g.pos += g.vel * delta
		if g.pos.floor() != antes:
			g.rastro.push_front(antes)
			if g.rastro.size() > 7:
				g.rastro.pop_back()
	_gotas = _gotas.filter(func(g): return g.t < g.vida)
	queue_redraw()

func _draw() -> void:
	for g in _gotas:
		var idade := g.t / g.vida
		var cabeca := 4 - int(idade * idade * 3.0)       # acesa quase até o fim
		var fio := roundi(g.rastro.size() * minf(1.0, (1.0 - idade) * 2.5))      # some encolhendo
		for i in fio:
			draw_rect(Rect2(g.rastro[i], Vector2.ONE), TONS[maxi(1, cabeca - 1 - i * 3 / maxi(1, fio))])
		draw_rect(Rect2(g.pos.floor(), Vector2.ONE), TONS[cabeca])
