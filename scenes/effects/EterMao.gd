class_name EterMao
extends Node2D
# Clarão de quem canaliza o Éter (images/sprites/fx/eter_mao, tools/sprites/eter_fx.py): o chão
# atrás do corpo, a luz na mão na frente, e o corpo faz o "cast" pelos quadros de "corpo".
# No quadro "sai" a luz deixa a palma: é quando o que ela mexe começa.

signal sai
signal fim

const DIR := "res://images/sprites/fx/"
const POSE := 5            # quadro do cast em que a mão está estendida

var _d: Dictionary
var _body: AnimatedSprite2D
var _anim := ""
var _chao: Sprite2D
var _mao: Sprite2D
var _linha := 0
var _t := 0.0
var _saiu := false
var _ocultas: Array[Node] = []

# `anim`: o "cast_<direção>" que o corpo já resolveu
func comeca(body: AnimatedSprite2D, anim: String) -> void:
	_d = JSON.parse_string(FileAccess.get_file_as_string(DIR + "eter_mao.json"))
	_body = body
	_anim = anim
	var dir := anim.trim_prefix("cast_")
	var mao := str(_d.mao.get(dir, "main"))
	_linha = int(_d.anims.get("mao_" + dir, _d.anims.mao_down).row)
	var h := SpriteLibrary.hand_at(body.sprite_frames, mao, anim, POSE)
	if h.is_empty():       # folha sem a mão no cast (anão): a do parado
		h = SpriteLibrary.hand_at(body.sprite_frames, mao, "idle_" + dir, 0)
	for c in body.get_children():      # a carga do elemento é de feitiço; isto não é um
		if str(c.get_meta(SpriteLibrary.LAYER_META, "")).begins_with("fx/cast_"):
			c.hide()
			_ocultas.append(c)
	body.play(anim)
	body.pause()
	body.add_child(self)
	_chao = _folha(Vector2(_d.anchor_chao[0], _d.anchor_chao[1]), Vector2.ZERO)
	_chao.show_behind_parent = true
	_mao = _folha(Vector2(_d.anchor[0], _d.anchor[1]), Vector2(h[0], h[1]) if not h.is_empty() else Vector2.ZERO)
	_mostra(0)

func _folha(anchor: Vector2, pos: Vector2) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = load(DIR + "eter_mao.png")
	s.centered = false
	s.offset = -anchor
	s.position = pos
	s.scale = Vector2.ONE / _body.scale
	s.region_enabled = true
	var m := CanvasItemMaterial.new()
	m.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	s.material = m
	add_child(s)
	return s

func _mostra(q: int) -> void:
	var cell := Vector2(_d.cell[0], _d.cell[1])
	_chao.region_rect = Rect2(Vector2(q * cell.x, int(_d.anims.chao.row) * cell.y), cell)
	_mao.region_rect = Rect2(Vector2(q * cell.x, _linha * cell.y), cell)
	if _body.animation == _anim:
		_body.frame = mini(int(_d.corpo[q]), _body.sprite_frames.get_frame_count(_anim) - 1)

func _process(delta: float) -> void:
	_t += delta
	var q := int(_t * float(_d.anims.chao.fps))
	var total := int(_d.anims.chao.frames)
	_mostra(mini(q, total - 1))
	if not _saiu and q >= int(_d.sai):
		_saiu = true
		sai.emit()
	if q >= total:
		for c in _ocultas:
			if is_instance_valid(c):
				c.show()
		set_process(false)
		fim.emit()
		queue_free()
