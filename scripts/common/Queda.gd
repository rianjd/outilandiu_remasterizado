class_name Queda
extends Node2D
# O corpo de quem caiu: morto (morador, jogador, criatura antiga) ou desmaiado. É um nó à parte,
# posto no lugar do dono: o dono some de vista e segue a vida dele (saque, túmulo, memória e save
# não passam por aqui), e o corpo fica no chão até o jogador se afastar ou o tempo acabar.
#   Queda.cai(dono, folha, direção)          -> o corpo, ou null se a folha não tem morte própria
#   Queda.cai(dono, folha, direção, true)    desmaio: cai e fica respirando
# As folhas (images/sprites/morte/, tools/sprites/mortes_grava.py) só abrem quando alguém cai:
# death_*, desmaio_* e respira_*, uma para o corpo e uma para cada peça que ele veste.

const PASTA := "morte/"
const GRUPO := &"corpos"
const FICA := {false: 60.0, true: 12.0}      # s no chão, morto e desmaiado
const LONGE := 520.0                         # px: fora da tela, já pode sumir
const MAX := 16                              # corpos ao mesmo tempo: o mais antigo dá lugar
const SOME := 1.2
const BOIA := 3.0                            # na água, quanto do corpo fica abaixo dela
const VERMELHO := Color(1.8, 0.5, 0.5)

var sprite := AnimatedSprite2D.new()
var dura := 0.0                              # s até o corpo assentar (o último quadro)
var _eventos := {}
var _tempo := 0.0
var _limite := 60.0

# A folha da queda: a mesma para qualquer coisa que ele tenha na mão
static func folha(id: String) -> String:
	var nome := id.trim_prefix("equip/")
	for n in [nome, nome.trim_suffix("_tocha"), nome.trim_suffix("_cajado")]:
		if SpriteLibrary.exists(PASTA + n):
			return PASTA + n
	return ""

# O que ele veste parado: o brilho da magia e o machado de lenhador só existem no gesto deles
static func _pecas(de: AnimatedSprite2D) -> Array:
	return de.get_children().filter(func(c): return c.has_meta(SpriteLibrary.LAYER_META) and c.sprite_frames.has_animation("idle_down")) \
		.map(func(c): return folha(c.get_meta(SpriteLibrary.LAYER_META))).filter(func(n): return n != "")

# Apanhou: as folhas da queda já vêm abrindo em segundo plano
static func pede(dono: Node2D, id: String) -> void:
	if folha(id) != "":
		SpriteLibrary.request([folha(id)] + _pecas(dono.sprite))

static func cai(dono: Node2D, id: String, direcao: String, desmaio := false) -> Queda:
	if folha(id) == "" or not dono.is_inside_tree() or not dono.sprite.visible:
		return null
	var q := Queda.new()
	q.position = dono.position
	q._monta(dono.sprite, folha(id))
	q._limite = FICA[desmaio]
	dono.add_sibling(q)
	dono.sprite.visible = false
	for c in dono.get_children().filter(func(n): return n is GroundShadow):
		c.visible = false
	q._comeca("desmaio" if desmaio else "death", direcao)
	return q

func _monta(de: AnimatedSprite2D, id: String) -> void:
	var chr := SpriteLibrary.load_character(id)
	sprite.sprite_frames = chr.frames
	sprite.offset = chr.offset
	sprite.scale = chr.scale
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	add_child(sprite)
	var pecas := _pecas(de)
	SpriteLibrary.set_layers(sprite, pecas)
	var m: ShaderMaterial = de.material.duplicate() if de.material else ShaderMaterial.new()
	m.shader = Aparencia.SHADER
	sprite.material = m
	Aparencia.soma_tons(m, ([id] + pecas).map(func(n): return SpriteLibrary.load_character(n).extra.tons))
	_eventos = chr.extra.eventos
	move_child(GroundShadow.attach_folha(self, sprite, chr.extra.sombra), 0)

func _comeca(acao: String, direcao: String) -> void:
	add_to_group(GRUPO)
	var todos := get_tree().get_nodes_in_group(GRUPO).filter(func(q): return not q.is_queued_for_deletion())
	if todos.size() > MAX:
		todos[0].queue_free()
	var na_agua := Water.depth_at(self, global_position) <= 0.0
	sprite.material.set_shader_parameter("water_line", BOIA if na_agua else 0.0)
	get_child(0).visible = not na_agua
	var lado := "left" if "left" in direcao else "right"
	var anim := SpriteLibrary.resolve(sprite.sprite_frames, acao, direcao, lado)
	dura = SpriteLibrary.time_until(sprite.sprite_frames, anim, sprite.sprite_frames.get_frame_count(anim) - 1)
	sprite.frame_changed.connect(_evento)
	sprite.play(anim)
	var segue := anim.replace("desmaio", "respira")
	if segue != anim:
		sprite.animation_finished.connect(func(): sprite.play(segue))
	var tw := create_tween().set_parallel()
	tw.tween_property(sprite, "modulate", Color.WHITE, 0.25).from(VERMELHO)
	tw.tween_method(func(v): sprite.material.set_shader_parameter("clarao", v), 0.8, 0.0, 0.18)

# Joelho e corpo batendo no chão, o que se solta dele
func _evento() -> void:
	for e in _eventos.get(String(sprite.animation), {}).get(str(sprite.frame), []):
		Efeitos.toca(self, e[0], {"forca": e[1], "em": global_position + Vector2(e[2], e[3]), "alt": e[4]})

func _process(delta: float) -> void:
	_tempo += delta
	var p := get_tree().get_first_node_in_group("player") as Node2D
	if p and p.global_position.distance_to(global_position) > LONGE:
		queue_free()
	elif _tempo > _limite:
		set_process(false)
		var tw := create_tween()
		tw.tween_property(self, "modulate:a", 0.0, SOME)
		tw.tween_callback(queue_free)
