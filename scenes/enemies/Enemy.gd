extends CharacterBody2D
class_name Enemy
# Classe base que substitui enemies.js
# Ogre.tscn e Wolf.tscn só definem `enemy_type`; sprites e números vêm do EnemyConfig.
# A barra de vida é um filho da cena (ProgressBar), não um sprite separado.
# Visual padronizado via SpriteLibrary (images/sprites/<tipo>): origem no pé.

@export var enemy_type: String = "ogre"

@onready var sprite: AnimatedSprite2D        = $AnimatedSprite2D
@onready var health_bar: ProgressBar         = $HealthBar
@onready var roar_sound: AudioStreamPlayer2D = $RoarSound
@onready var body_shape: CollisionShape2D    = $CollisionShape2D

var cfg: Dictionary

var max_health: float
var health: float
var attack_damage: float
var move_speed: float
var chase_speed: float
var detection_range: float
var attack_range: float

var is_noc: bool = false
var is_dead: bool = false
var is_attacking: bool = false
var has_roared: bool = false
var direction: Vector2 = Vector2.DOWN
var _wander_left: float = 0.0
var _rest_left := 0.0            # pausa depois do golpe (attack_rest), até poder dar outro

var player: Player
var target: Node2D               # quem ele persegue: o jogador ou um NPC
var estados := Estados.new(self) # atordoado, sangrando... (Especial)
var killed_by_player := true     # guarda que mata não dá XP nem vira "feito" do jogador
var _scan_left := 0.0
const NPC_SIGHT := 0.75          # vê NPC a 75% do alcance com que vê o jogador

# Caminhos (NavService): corpo mais largo que um tile não passa em fresta de 1 tile
var nav_agent: NavAgent
var _nav: NavService
var _foot_off := Vector2.ZERO    # centro da pegada em relação à origem (pés)

signal died(drop_position: Vector2, item_id: int)

func _ready() -> void:
	motion_mode = CharacterBody2D.MOTION_MODE_FLOATING
	cfg             = EnemyConfig.for_type(enemy_type)
	max_health      = cfg.get("max_health", 25.0)
	health          = max_health
	attack_damage   = cfg.get("attack_damage", 10.0)
	move_speed      = cfg.get("move_speed", 20.0) * MoveConfig.SCALE
	chase_speed     = cfg.get("chase_speed", 50.0) * MoveConfig.SCALE
	detection_range = cfg.get("detection_range", 200.0)
	attack_range    = cfg.get("attack_range", 28.0)

	var sprite_ids: Array = cfg.get("sprites", [enemy_type])
	var chr := SpriteLibrary.load_character(str(sprite_ids.pick_random()))
	sprite.sprite_frames = chr.frames
	sprite.offset = chr.offset
	sprite.scale = chr.scale
	Aparencia.pinta(sprite, chr.id, Aparencia.completa(chr.id, {}, str(Vector2i(global_position))))   # cada um com as suas cores
	sprite.play(_anim("idle"))

	# Colisão na pegada (pés); barra de vida logo acima da cabeça
	var rect := RectangleShape2D.new()
	rect.size = cfg.get("footprint", Vector2(20, 10))
	body_shape.shape = rect
	body_shape.position = Vector2(0, -rect.size.y / 2.0)
	_foot_off = body_shape.position
	nav_agent = NavAgent.com_pegada(rect.size)
	add_to_group("nav_agents")
	_nav_service.call_deferred()    # entra na multidão (NavService.register)
	GroundShadow.attach(self, sprite, rect.size.x * 0.8)
	_make_hurtbox(chr.body_height, rect.size)
	var bar_w := health_bar.size.x
	health_bar.position = Vector2(-bar_w / 2.0, -chr.body_height - 12.0)

	health_bar.max_value = max_health
	health_bar.value     = health
	health_bar.visible   = false
	Efeitos.passos(self, sprite)

# Hurtbox: o corpo inteiro (do pé à cabeça) pode ser atingido por golpes e
# projéteis; a colisão física continua só na pegada (pés).
const HURTBOX_LAYER := 1 << 5     # camada 6: só hurtboxes
var hurtbox: Area2D

func _make_hurtbox(body_h: float, foot: Vector2) -> void:
	if hurtbox:
		hurtbox.queue_free()
	hurtbox = Area2D.new()
	hurtbox.name = "Hurtbox"
	hurtbox.collision_layer = HURTBOX_LAYER
	hurtbox.collision_mask = 0
	hurtbox.monitoring = false
	hurtbox.set_meta("owner_enemy", self)
	var cs := CollisionShape2D.new()
	var r := RectangleShape2D.new()
	r.size = Vector2(maxf(foot.x + 6.0, body_h * 0.6), body_h)
	cs.shape = r
	cs.position = Vector2(0, -body_h / 2.0)
	hurtbox.add_child(cs)
	add_child(hurtbox)

static func from_hurtbox(area: Area2D) -> Enemy:
	if area == null or not area.has_meta("owner_enemy"):
		return null
	var e = area.get_meta("owner_enemy")
	return e if is_instance_valid(e) and not e.is_dead else null

func _physics_process(delta: float) -> void:
	if is_dead or not is_instance_valid(player):
		return
	if estados.passa(delta) or is_noc or is_dead:
		return

	_scan_left -= delta
	_rest_left -= delta
	if not is_instance_valid(target):
		target = null
	if _scan_left <= 0.0 or not _target_ok(target):
		_scan_left = 0.4
		target = _pick_target()

	if is_attacking:
		velocity = Vector2.ZERO
	elif target:
		if not has_roared:
			_roar()
		_chase(global_position.distance_to(target.global_position))
	else:
		_wander(delta)

	if estados.marca("vaga") and not is_attacking:      # sem rumo: anda para onde calhar
		velocity = Vector2.from_angle(sin(Time.get_ticks_msec() * 0.004 + get_instance_id() % 97) * TAU) * move_speed
	var solto := velocity
	velocity = Water.limit_velocity(self, velocity * estados.passo(), delta, _on_land)   # inimigos não entram na água
	move_and_slide()
	if estados.passo() < 1.0 and get_slide_collision_count() == 0:
		velocity = solto                  # o passeio guarda a velocidade: não encolhe a cada quadro
	_play_move_anim()

# ─── Movimento ────────────────────────────────────────────────────────────────

func _on_land(d: float) -> bool:
	return d >= 0.0

# Jogador primeiro (se estiver no alcance); senão o NPC mais perto à vista.
func _pick_target() -> Node2D:
	if _target_ok(player) and global_position.distance_to(player.global_position) < detection_range:
		if target and target != player and _target_ok(target) \
				and global_position.distance_to(target.global_position) < global_position.distance_to(player.global_position):
			return target   # já brigando com um guarda/NPC mais perto: continua
		return player
	if estados.marca("cego") or estados.marca("vaga"):
		return null
	var best: Node2D = null
	var best_d := detection_range * NPC_SIGHT
	for n in get_tree().get_nodes_in_group("npcs"):
		if not _target_ok(n):
			continue
		var d := global_position.distance_to(n.global_position)
		if d < best_d:
			best_d = d
			best = n
	return best

func _target_ok(t) -> bool:
	if t == null or not is_instance_valid(t) or estados.marca("cego") or estados.marca("vaga"):
		return false
	if t == player:
		return not player.is_dead and global_position.distance_to(player.global_position) < detection_range * 1.5
	return t.has_method("can_be_hit") and t.can_be_hit() \
		and global_position.distance_to(t.global_position) < detection_range * 1.5

func _exit_tree() -> void:
	if is_instance_valid(_nav):
		_nav.unregister(nav_agent)

func _nav_service() -> NavService:
	if not is_instance_valid(_nav):
		_nav = NavService.em(get_tree(), global_position)
		if _nav:                      # corpo na multidão: NPCs desviam dele
			nav_agent.body = self
			nav_agent.foot = _foot_off
			nav_agent.id = str(get_instance_id())
			_nav.register(nav_agent)
			global_position = _nav.landing(nav_agent.pos(), nav_agent) - _foot_off
	return _nav

func _chase(dist: float) -> void:
	if dist < attack_range:
		direction = global_position.direction_to(target.global_position)
		velocity = Vector2.ZERO
		if _rest_left <= 0.0:
			_attack()
		return
	# desvia de casa, árvore, pedra e água pelo NavService (alvo à vista: vai reto)
	# o mesmo andar de todos (NavAgent): caminho pela grade, cede/contorna o
	# trecho dos outros, não entra em ninguém; o alvo pode ser alcançado
	nav_agent.priority = 1
	nav_agent.ignore = target
	velocity = nav_agent.chase(_nav_service(), target.global_position + _foot_off,
		get_physics_process_delta_time(), chase_speed)
	if velocity != Vector2.ZERO:
		direction = velocity.normalized()

func _wander(delta: float) -> void:
	if nav_agent.goal != Vector2.INF:
		nav_agent.reset()             # perdeu o alvo: esquece o caminho
		nav_agent.priority = 0
		nav_agent.ignore = null
	_wander_left -= delta
	if _wander_left <= 0.0:
		_wander_left = randf_range(1.5, 4.0)
		# Às vezes fica parado, às vezes anda numa direção aleatória (livre)
		velocity = Vector2.ZERO
		if randf() >= 0.35:
			var nav := _nav_service()
			var foot := global_position + _foot_off
			for _try in 4:
				var d := Vector2.from_angle(randf() * TAU)
				if nav == null or not nav.covers(foot) \
						or nav.clear_line(foot, foot + d * 48.0, nav_agent.large, nav_agent.meio):
					direction = d
					velocity = direction * move_speed
					break
	if get_slide_collision_count() > 0:
		_wander_left = 0.0

func _dir_name() -> String:
	if absf(direction.x) >= absf(direction.y):
		return "left" if direction.x < 0 else "right"
	return "up" if direction.y < 0 else "down"

func _anim(action: String) -> String:
	var facing := "left" if direction.x < 0 else "right"
	return SpriteLibrary.resolve(sprite.sprite_frames, action, _dir_name(), facing)

func _play(anim: String, restart: bool = false) -> void:
	if restart or sprite.animation != anim or not sprite.is_playing():
		sprite.play(anim)
		if restart:
			sprite.frame = 0

func _play_move_anim() -> void:
	if is_attacking and sprite.is_playing():
		return                        # golpe em curso; acabou o desenho, espera parado
	# perseguindo: corre (folha sem "run" cai no "walk")
	_play(_anim("idle" if velocity == Vector2.ZERO else ("run" if target else "walk")))

# ─── Combate ──────────────────────────────────────────────────────────────────

# A duração do golpe e o quadro em que ele acerta são os da animação ("fps", "times" e
# "hit" da folha); entre um golpe e outro, a pausa "attack_rest" do EnemyConfig.
func _attack() -> void:
	is_attacking = true
	if randf() < 0.2:
		_bark("attack")
	_play(_anim("attack"), true)
	var hit := SpriteLibrary.hit_time(sprite.sprite_frames, sprite.animation)
	var total := SpriteLibrary.duration(sprite.sprite_frames, sprite.animation)

	await get_tree().create_timer(hit).timeout
	if not is_dead and not estados.parado():
		Efeitos.pancada(self, direction, attack_range * 0.7)
	var t = target
	if not is_dead and not estados.parado() and _target_ok(t) \
			and global_position.distance_to(t.global_position) < attack_range * 1.2:
		if t == player:
			player.take_damage(attack_damage, self)
		else:
			t.call("take_hit", attack_damage, self)

	await get_tree().create_timer(total - hit).timeout
	is_attacking = false
	_rest_left = cfg.get("attack_rest", 0.0)

# Perde vida sem o tranco do golpe (sangrando)
func sofre(damage: float, de: Node) -> void:
	if is_dead:
		return
	killed_by_player = de == player
	health -= damage
	health_bar.value = health
	if health <= 0.0:
		_die()

# Só enxerga quem o provocou, por s segundos
func provocado(de: Node2D, s: float) -> void:
	target = de
	_scan_left = s

func take_damage(damage: float, from: Node = null, empurra := 10.0) -> void:
	if is_dead:
		return
	killed_by_player = from == null or from == player
	# apanhou de um NPC (guarda): briga com ele
	if from and from != player and is_instance_valid(from) and from.has_method("can_be_hit"):
		target = from

	damage = estados.apanha(damage)
	health -= damage
	health_bar.value = health
	health_bar.visible = true
	var src: Node2D = from if from is Node2D and is_instance_valid(from) else player
	var pausa := Efeitos.acerto(self, src, damage / max_health, health <= 0.0)

	if health <= 0.0:
		_die()
		return
	var frac := health / maxf(float(cfg.get("max_health", health)), 1.0)
	if bool(cfg.get("boss", false)) and frac < 0.6 and not has_meta("p2"):
		set_meta("p2", true)
		_bark("phase2" if frac >= 0.3 else "phase3")
	elif bool(cfg.get("boss", false)) and frac < 0.3 and not has_meta("p3"):
		set_meta("p3", true)
		_bark("phase3")
	elif frac < 0.3 and not has_meta("low_said"):
		set_meta("low_said", true)
		_bark("low_hp")
	elif randf() < 0.25:
		_bark("hurt")

	is_noc = true
	# Empurrãozinho para trás, como o knockback do original
	if is_instance_valid(src):
		var tw := create_tween().set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		tw.tween_interval(pausa)      # parado no impacto; depois é jogado para trás
		tw.tween_property(self, "global_position",
			NavService.empurrao(self, _nav_service(), src.global_position.direction_to(global_position) * empurra, _foot_off, nav_agent), 0.15)
	_play(_anim("hurt"), true)
	sprite.modulate = Color(1.8, 0.5, 0.5)
	create_tween().tween_property(sprite, "modulate", Color.WHITE, 0.25)
	await get_tree().create_timer(0.4).timeout
	is_noc = false

func _die() -> void:
	is_dead = true
	estados.limpa()
	velocity = Vector2.ZERO
	health_bar.visible = false
	body_shape.set_deferred("disabled", true)
	if hurtbox:
		hurtbox.set_deferred("monitorable", false)
	_bark("die")
	# salvou um NPC que o monstro estava atacando
	if killed_by_player and is_instance_valid(target) and target != player:
		get_tree().call_group("world_memory", "on_saved_npc", target)
	died.emit(global_position, cfg.get("drop_item_id", 4))
	if killed_by_player and is_instance_valid(player) and player.has_method("gain_xp"):
		player.gain_xp(int(cfg.get("xp", 10)))

	if sprite.sprite_frames.has_animation("death"):
		_play("death", true)
		await sprite.animation_finished
	else:
		_play(_anim("hurt"), true)
		await get_tree().create_timer(0.4).timeout
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 0.0, 0.8)
	await tw.finished
	queue_free()

# ─── Som ──────────────────────────────────────────────────────────────────────

func _roar() -> void:
	has_roared = true
	_bark("spot")
	roar_sound.play()
	await get_tree().create_timer(10.0).timeout
	has_roared = false

# fala do monstro (banco combat_bark / boss_line, escolhida pelo NpcManager)
func _bark(kind: String) -> void:
	get_tree().call_group("world_memory", "enemy_bark", self, kind)
