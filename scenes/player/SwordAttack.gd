extends Area2D
class_name SwordAttack
# Substitui equip.js: golpe corpo a corpo com hitbox temporária na frente do player.

const EFFECT_TEXTURE := preload("res://images/effect_sword.png")

const HIT_DELAY := 0.17    # instante do acerto na animação ("hit" e "times" da folha)
const REACH := 18.0        # distância do centro do player até a hitbox
const PUNCH_REACH := 11.0  # soco (sem arma)

var center := Vector2.ZERO   # centro do corpo relativo ao pé do player
var show_effect := false     # efeito antigo (azul) — o rastro já está na animação
var _effect: AnimatedSprite2D
var _shape: CollisionShape2D

const WIDTH := 20.0         # largura da área do golpe (perpendicular à direção)

func _ready() -> void:
	monitoring = false
	z_index = 1
	collision_layer = 0
	collision_mask = Enemy.HURTBOX_LAYER   # só a hurtbox (corpo inteiro) dos inimigos

	_shape = CollisionShape2D.new()
	_shape.shape = RectangleShape2D.new()
	add_child(_shape)

	_effect = AnimatedSprite2D.new()
	_effect.sprite_frames = SpriteSheet.build(EFFECT_TEXTURE, Vector2i(128, 256), {
		"slash": [0, 9, 18, false],
	})
	_effect.scale = Vector2(0.25, 0.25)
	_effect.visible = false
	_effect.animation_finished.connect(func(): _effect.visible = false)
	add_child(_effect)

# Retorna depois que o dano foi aplicado
# O rastro do golpe já vem desenhado na animação do personagem (sprites
# padronizados); _effect fica só como opção para quem não tiver.
func golpe(direction, damage: float, reach: float = REACH, delay: float = HIT_DELAY) -> void:
	# direção: nome (8 direções) ou vetor livre (mira do mouse)
	var dir: Vector2 = (direction as Vector2).normalized() if direction is Vector2 \
		else SpriteLibrary.dir_vector(direction).normalized()
	# faixa que sai do peito do player até a ponta da arma
	var length := reach + 6.0
	(_shape.shape as RectangleShape2D).size = Vector2(length, WIDTH)
	position = center
	_shape.position = dir * (length / 2.0 + 2.0)
	_shape.rotation = dir.angle()
	# a arte do corte aponta para a esquerda
	_effect.rotation = dir.angle() - PI

	await get_tree().create_timer(delay).timeout
	if show_effect:
		_effect.visible = true
		_effect.play("slash")

	monitoring = true
	# Espera a física atualizar as sobreposições antes de consultar
	await get_tree().physics_frame
	await get_tree().physics_frame
	var hit := {}
	for area in get_overlapping_areas():
		var e := Enemy.from_hurtbox(area)
		if e and not hit.has(e):
			hit[e] = true
			e.take_damage(damage)
		var n := VillagerNpc.from_hurtbox(area)
		if n and not hit.has(n):
			hit[n] = true
			n.take_hit(damage, get_parent())
	Efeitos.toca(get_parent(), "golpe_vazio" if hit.is_empty() else "golpe_meu", {"dir": dir, "alt": -center.y})
	monitoring = false
