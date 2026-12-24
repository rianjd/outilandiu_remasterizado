class_name Silhueta
extends CanvasGroup
# O vulto que fica para trás no dash: o corpo e as camadas do quadro atual numa cor só,
# sumindo devagar. CanvasGroup: onde duas peças se cobrem a transparência não soma.

const COR := preload("res://scenes/effects/silhueta.gdshader")
static var _mat: ShaderMaterial

var livre := true
var _t := 0.0
var _vida := 0.3
var _forca := 0.5
var _peca := Node2D.new()
var _poses: Array = []           # [textura, transform, canto]

func _init() -> void:
	if _mat == null:
		_mat = ShaderMaterial.new()
		_mat.shader = COR
	_peca.material = _mat
	_peca.draw.connect(_desenha)
	add_child(_peca)

func mostra(corpo: AnimatedSprite2D, cor: Color, vida: float) -> void:
	livre = false
	visible = true
	set_process(true)
	global_position = corpo.global_position - Vector2(0, 0.5)     # empate no y-sort: atrás do corpo
	_poses.clear()
	for s in [corpo] + corpo.get_children():
		var a := s as AnimatedSprite2D
		if a == null or not a.visible or a.modulate.a < 0.1 or a.sprite_frames == null or not a.sprite_frames.has_animation(a.animation):
			continue
		var tex := a.sprite_frames.get_frame_texture(a.animation, a.frame)
		if tex:
			var m := corpo.get_global_transform().affine_inverse() * a.get_global_transform()
			_poses.append([tex, Transform2D(0.0, corpo.scale, 0.0, Vector2.ZERO) * m, a.offset - (tex.get_size() * 0.5 if a.centered else Vector2.ZERO)])
	_peca.self_modulate = Color(cor, 1.0)
	_forca = cor.a
	_vida = vida
	_t = 0.0
	self_modulate.a = _forca
	_peca.queue_redraw()

func _process(delta: float) -> void:
	_t += delta
	var k := _t / _vida
	self_modulate.a = _forca * (1.0 - k) * (1.0 - k)
	if k >= 1.0:
		solta()

func solta() -> void:
	livre = true
	visible = false
	set_process(false)

func _desenha() -> void:
	for p in _poses:
		_peca.draw_set_transform_matrix(p[1])
		_peca.draw_texture(p[0], p[2])
