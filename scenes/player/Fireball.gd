extends Area2D
class_name Fireball
# Projétil do player: a magia do elemento (bola de fogo, bolha d'água, pedrada,
# lâmina de vento) ou a flecha do arco. É instanciado no mundo (não como filho
# do player), para não se mover junto com ele depois de lançado.
# Arte: res://images/sprites/spells/<id> (tools/sprites/chibi.py), apontando
# para a direita; aqui gira para a direção do lançamento.

const SOUND_FIRE := preload("res://audio/fight/fireball_sound.mp3")
const SOUND_EXPLODE := preload("res://audio/fight/fireball_explosion.mp3")

const LIFETIME := 1.0

const LAVA := preload("res://scenes/player/lava.gdshader")
var art: String = "fogo"          # elemento, ou "flecha"
var direction: String = "down"
var damage: float = 10.0
var speed: float = 200.0
var launch_delay: float = 0.3     # tempo da animação de conjurar antes de sair voando
var caster: Node2D
var height: float = 16.0   # o nó anda no chão (como as colisões); o sprite voa nessa altura
var dir_vec := Vector2.ZERO  # direção livre (mira do mouse); vazio = usa `direction`
var max_dist := 0.0          # explode ao chegar aqui (0 = só quando bate ou acaba o tempo)
var blast := 0.0             # raio da explosão: acerta todos os inimigos dentro
var size := 1.0              # tamanho da arte (carga do feitiço)
var end_speed := 1.0         # fração da velocidade ao chegar em max_dist (flecha: 0.3, sai rápido e freia)
var _decel := 0.0
var arc_k := 0.14            # parábola: altura extra no meio = arc_k * alcance; cai no chão no fim (flecha: 0)
var exit_from := Vector2.ZERO   # de onde a arte sai, em relação ao ponto de tiro (a flecha: da madeira do arco)
const EXIT_TIME := 0.08         # em quanto tempo ela entra na linha do tiro (a colisão já nasce nela)
var _shadow: Polygon2D
var _dir := Vector2.RIGHT
var _traveled := 0.0
var _hit := {}

var _velocity := Vector2.ZERO
var _exploded := false
var _sprite: AnimatedSprite2D
var _sfx: AudioStreamPlayer2D
var _base_scale := Vector2.ONE

func _ready() -> void:
	z_index = 2
	_sprite = AnimatedSprite2D.new()
	var chr := SpriteLibrary.load_character("spells/" + art)
	_sprite.sprite_frames = chr.frames
	_sprite.offset = chr.offset
	_sprite.scale = chr.scale
	_base_scale = chr.scale * size
	_sprite.scale = _base_scale
	_sprite.position = Vector2(0, -height)
	add_child(_sprite)
	if art != "flecha" and not art.begins_with("terra"):   # fogo/água/ar: miolo escorrendo como lava
		var m := ShaderMaterial.new()
		m.shader = LAVA
		_sprite.material = m

	# Duas áreas: a do projétil, na altura em que ele voa (acerta a hurtbox
	# do corpo inteiro dos inimigos), e uma sonda pequena no chão, que bate
	# nas paredes/árvores (as colisões do mapa ficam no chão).
	collision_mask = 1 | Enemy.HURTBOX_LAYER
	var shape := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = Vector2(12, 4) if art == "flecha" else (Vector2(14, 11) if art.ends_with("_2") else Vector2(10, 8))
	shape.shape = rect
	shape.position = Vector2(0, -height)
	add_child(shape)
	var probe := CollisionShape2D.new()
	var pr := RectangleShape2D.new()
	pr.size = Vector2(6, 4)
	probe.shape = pr
	probe.position = Vector2(0, -2)
	add_child(probe)

	_sfx = AudioStreamPlayer2D.new()
	_sfx.bus = &"SFX"
	add_child(_sfx)

	# gira para qualquer uma das 8 direções (indo para a esquerda, espelha na
	# vertical para a arte não ficar de ponta-cabeça)
	var dir := _dir_vector()
	_dir = dir
	if max_dist > 0.0 and arc_k > 0.0:    # sombra no chão: mostra a altura da parábola
		_shadow = Polygon2D.new()
		var pts := PackedVector2Array()
		for k in 10:
			pts.append(Vector2(cos(k * TAU / 10) * 3.0, sin(k * TAU / 10) * 1.2))
		_shadow.polygon = pts
		_shadow.color = Color(0, 0, 0, 0.22)
		_shadow.show_behind_parent = true
		add_child(_shadow)
	_sprite.rotation = dir.angle()
	_sprite.flip_v = dir.x < -0.01
	shape.rotation = dir.angle()
	probe.rotation = dir.angle()

	# Enquanto o personagem carrega a magia (a esfera está na mão dele, na
	# animação de conjurar), o projétil fica escondido; aparece no quadro em
	# que a mão empurra, crescendo de um ponto, com um clarão.
	if launch_delay > 0.0:
		_sprite.visible = false
		await get_tree().create_timer(launch_delay).timeout
	if _exploded or not is_inside_tree():
		return
	_sprite.visible = true
	_sprite.play("fly")
	if exit_from != Vector2.ZERO:
		_sprite.position += exit_from
		create_tween().tween_property(_sprite, "position", Vector2(0, -height), EXIT_TIME)
	if art != "flecha":
		_embers()
	if art != "flecha":
		_play_sound(SOUND_FIRE, -4.0)
		_sprite.scale = _base_scale * 0.35
		create_tween().tween_property(_sprite, "scale", _base_scale, 0.09).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		_muzzle_flash()
	_velocity = dir * speed
	if max_dist > 0.0 and end_speed < 1.0:   # freia por igual até chegar ao fim do alcance
		_decel = speed * speed * (1.0 - end_speed * end_speed) / (2.0 * max_dist)

	await get_tree().create_timer(LIFETIME).timeout
	if not _exploded:
		_explode()

func _cor() -> Color:
	var el := art.get_slice("_", 0)
	return ElementConfig.color(el) if el in ElementConfig.INFO else Color.WHITE

# Faíscas soltando da bola durante o voo (ficam para trás no mundo)
var _trail: CPUParticles2D
func _embers() -> void:
	var el := art.get_slice("_", 0)
	var col := _cor()
	_trail = CPUParticles2D.new()
	_trail.amount = 22
	_trail.lifetime = 0.45
	_trail.local_coords = false
	_trail.emission_shape = CPUParticles2D.EMISSION_SHAPE_SPHERE
	_trail.emission_sphere_radius = 3.0 * size
	_trail.direction = Vector2(0, -1)
	_trail.spread = 70.0
	_trail.initial_velocity_min = 8.0
	_trail.initial_velocity_max = 28.0
	_trail.gravity = Vector2(0, -30.0) if el == "fogo" else Vector2.ZERO
	_trail.damping_min = 10.0
	_trail.damping_max = 30.0
	_trail.scale_amount_min = 1.0
	_trail.scale_amount_max = 2.0
	var g := Gradient.new()
	g.set_color(0, Color(1.0, 0.95, 0.7).lerp(col, 0.2))
	g.set_color(1, Color(col, 0.0))
	g.add_point(0.4, col)
	_trail.color_ramp = g
	_trail.show_behind_parent = true
	_sprite.add_child(_trail)
	_trail.emitting = true

func _muzzle_flash() -> void:
	var p := CPUParticles2D.new()
	p.one_shot = true
	p.amount = 10
	p.lifetime = 0.25
	p.explosiveness = 1.0
	p.spread = 180.0
	p.initial_velocity_min = 25.0
	p.initial_velocity_max = 55.0
	p.gravity = Vector2.ZERO
	p.scale_amount_min = 1.0
	p.scale_amount_max = 2.0
	p.color = _cor()
	p.position = Vector2(0, -height)
	add_child(p)
	p.emitting = true

func _physics_process(delta: float) -> void:
	if _exploded or _velocity == Vector2.ZERO:
		return
	if _decel > 0.0:
		var v := _velocity.length()
		_velocity = _velocity / v * maxf(v - _decel * delta, speed * end_speed * 0.5)
	position += _velocity * delta
	_traveled += _velocity.length() * delta
	_update_arc()
	if max_dist > 0.0 and _traveled >= max_dist:
		_explode()
		return
	# Consulta as sobreposições a cada frame (e não só o sinal body_entered):
	# um inimigo que encostou durante a conjuração também precisa ser atingido.
	for area in get_overlapping_areas():
		var e := Enemy.from_hurtbox(area)
		if e:
			_hit[e] = true
			e.take_damage(damage, caster if is_instance_valid(caster) else null, 10.0, art)
			_explode()
			return
		var n := VillagerNpc.from_hurtbox(area)
		if n:
			n.take_hit(damage, caster)
			_explode()
			return
	for body in get_overlapping_bodies():
		if body == caster or (body is Enemy and body.is_dead):
			continue
		if body is Enemy:
			_hit[body] = true
			body.take_damage(damage, caster if is_instance_valid(caster) else null, 10.0, art)
		_explode()
		return

# Parábola: sai da altura da mão, sobe arc_k * alcance no meio e chega ao chão
# no fim do alcance; a arte inclina seguindo a curva.
func _update_arc() -> void:
	if max_dist <= 0.0 or arc_k <= 0.0:
		return
	var p := clampf(_traveled / max_dist, 0.0, 1.0)
	var peak := arc_k * max_dist
	var h := height * (1.0 - p) + peak * 4.0 * p * (1.0 - p)
	_sprite.position.y = -h
	var dh := -height + peak * 4.0 * (1.0 - 2.0 * p)     # dh/dp
	var screen := _dir * max_dist + Vector2(0, -dh)
	_sprite.rotation = screen.angle()
	if _shadow:
		_shadow.scale = Vector2.ONE * lerpf(1.0, 0.6, clampf(h / 40.0, 0.0, 1.0))

func _explode() -> void:
	_exploded = true
	_velocity = Vector2.ZERO
	Efeitos.toca(self, Efeitos.dados().explode.get(art, "explosao"), {"dir": _dir, "alt": -_sprite.position.y, "forca": size, "cor": _cor()})
	set_deferred("monitoring", false)
	if blast > 0.0:                 # explosão em área (feitiço carregado)
		for n in get_tree().get_nodes_in_group("enemies"):
			var en := n as Enemy
			if en and not en.is_dead and not _hit.has(en) and en.global_position.distance_to(global_position) <= blast:
				_hit[en] = true
				en.take_damage(damage * 0.6, caster if is_instance_valid(caster) else null, 10.0, art)
	if art != "flecha":
		_play_sound(SOUND_EXPLODE, -10.0)
	if _trail:                      # as faíscas que já saíram terminam sozinhas
		_trail.emitting = false
	_sprite.rotation = 0.0
	_sprite.flip_v = false
	if _shadow:
		_shadow.queue_free()
		_shadow = null
	_sprite.play("hit")
	await _sprite.animation_finished
	queue_free()

func _play_sound(stream: AudioStream, volume_db: float) -> void:
	_sfx.stream = stream
	_sfx.volume_db = volume_db
	_sfx.play()

func _dir_vector() -> Vector2:
	if dir_vec != Vector2.ZERO:
		return dir_vec.normalized()
	return SpriteLibrary.dir_vector(direction).normalized()
