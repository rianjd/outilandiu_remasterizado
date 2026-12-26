extends CharacterBody2D
class_name Enemy
# Classe base que substitui enemies.js
# A cena só define `enemy_type`; sprites, números e jeito de agir vêm do EnemyConfig (criaturas.json).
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
var raiva := {}                  # id de quem bateu nele -> até quando (Instinto)
var especial_left := 0.0
var embalo := Vector2.ZERO       # velocidade durante o golpe (a investida anda)
var folha: SpriteLibrary.CharacterData
var desenho := ""                # a folha sorteada: é ela que diz o que cai (Drops)
var golpe := ""                  # elemento do último dano ("fogo" assa a carne)
var body_height := 0.0            # do pé ao alto, parado
var killed_by_player := true     # guarda que mata não dá XP nem vira "feito" do jogador
var _scan_left := 0.0
const NPC_SIGHT := 0.75          # vê NPC a 75% do alcance com que vê o jogador

# Caminhos (NavService): corpo mais largo que um tile não passa em fresta de 1 tile
var nav_agent: NavAgent
var _nav: NavService
var _foot_off := Vector2.ZERO    # centro da pegada em relação à origem (pés)

signal died(position: Vector2, coisas: Array)

func _ready() -> void:
	motion_mode = CharacterBody2D.MOTION_MODE_FLOATING
	cfg             = EnemyConfig.for_type(enemy_type)
	var sprite_ids: Array = cfg.get("sprites", [enemy_type])
	desenho = str(sprite_ids.pick_random())
	folha = SpriteLibrary.load_character(desenho)
	max_health      = cfg.get("max_health", 25.0)
	health          = max_health
	attack_damage   = cfg.get("attack_damage", 10.0)
	move_speed      = cfg.get("move_speed", folha.extra.passada.get("walk", 20.0)) * MoveConfig.SCALE
	chase_speed     = cfg.get("chase_speed", folha.extra.passada.get("run", 50.0)) * MoveConfig.SCALE
	detection_range = cfg.get("detection_range", 200.0)
	attack_range    = cfg.get("attack_range", 28.0)
	especial_left   = float(cfg.get("especial", {}).get("espera", 0.0)) * randf_range(0.2, 0.5)   # não começa por ele
	if roar_sound.stream == null and cfg.has("roar_sound"):
		roar_sound.stream = load(cfg.roar_sound)
		roar_sound.pitch_scale = cfg.get("roar_tom", 1.0)

	var chr := folha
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
	if folha.extra.sombra.is_empty():
		GroundShadow.attach(self, sprite, rect.size.x * 0.8)
	else:
		GroundShadow.attach_folha(self, sprite, folha.extra.sombra)
	body_height = chr.body_height
	_make_hurtbox(chr.body_height, rect.size)
	if not folha.extra.sombra.is_empty():
		sprite.animation_changed.connect(_corpo_da_pose)
		_corpo_da_pose()
	var bar_w := health_bar.size.x
	health_bar.position = Vector2(-bar_w / 2.0, -chr.body_height - 12.0)

	health_bar.max_value = max_health
	health_bar.value     = health
	health_bar.visible   = false
	Efeitos.passos(self, sprite)
	if not folha.extra.eventos.is_empty():
		sprite.frame_changed.connect(_evento)
		sprite.animation_changed.connect(_evento)

# Hurtbox: o corpo inteiro (do pé à cabeça) pode ser atingido por golpes e
# projéteis; a colisão física continua só na pegada (pés).
const HURTBOX_LAYER := 1 << 5     # camada 6: só hurtboxes
var hurtbox: Area2D
const ALTO_MIN := 16.0            # bicho rasteiro: senão o golpe de cima passa por cima dele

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
	r.size = Vector2(maxf(foot.x + 6.0, body_h * 0.6), maxf(body_h, ALTO_MIN))
	cs.shape = r
	cs.position = Vector2(0, -r.size.y / 2.0)
	hurtbox.add_child(cs)
	add_child(hurtbox)

# Bicho comprido: de lado a cabeça passa longe dos pés; de frente o corpo passa para baixo e para
# cima deles. O que leva golpe segue a sombra da pose (meio x, meio y, raio maior, menor, giro).
func _corpo_da_pose() -> void:
	var linha: Array = folha.extra.sombra.get(String(sprite.animation), [])
	if linha.is_empty():
		return
	var s: Array = linha[0]
	var meio := Vector2(float(s[2]) * cos(float(s[4])), float(s[3]) * sin(float(s[4]))).length()
	var fundo := Vector2(float(s[2]) * sin(float(s[4])), float(s[3]) * cos(float(s[4]))).length()
	var alto := maxf(maxf(folha.body_height, ALTO_MIN), fundo + folha.body_height * 0.6)
	var baixo := maxf(0.0, fundo - 2.0)
	var cs: CollisionShape2D = hurtbox.get_child(0)
	(cs.shape as RectangleShape2D).size = Vector2(maxf(meio * 2.0 + 6.0, folha.body_height * 0.6), alto + baixo)
	cs.position = Vector2(float(s[0]), (baixo - alto) / 2.0)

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
	especial_left -= delta
	if not is_instance_valid(target):
		target = null
	if _scan_left <= 0.0 or not _target_ok(target):
		_scan_left = 0.4
		target = _pick_target()

	if is_attacking:
		velocity = embalo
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
	if Instinto.reacao(self, t) != "ataca":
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
	Instinto.irrita(self, target)     # começou a briga: não larga porque ele deu um passo atrás
	if _no_ar():
		_anda(_salto)
		return
	if EspecialBicho.pronto(self, target) and _rest_left <= 0.0:
		EspecialBicho.usa(self, target)
		return
	if dist < attack_range:
		direction = global_position.direction_to(target.global_position)
		_anda(Vector2.ZERO)
		if _rest_left <= 0.0:
			_attack()
		return
	# desvia de casa, árvore, pedra e água pelo NavService (alvo à vista: vai reto)
	# o mesmo andar de todos (NavAgent): caminho pela grade, cede/contorna o
	# trecho dos outros, não entra em ninguém; o alvo pode ser alcançado
	nav_agent.priority = 1
	nav_agent.ignore = target
	_segue(target.global_position)

func _segue(onde: Vector2) -> void:
	var v := nav_agent.chase(_nav_service(), onde + _foot_off, get_physics_process_delta_time(), chase_speed)
	if v != Vector2.ZERO:
		direction = v.normalized()
	_anda(v)

func _wander(delta: float) -> void:
	if _no_ar():
		_anda(_salto)
		return
	if _reage(delta):
		return
	if nav_agent.goal != Vector2.INF:
		nav_agent.reset()             # perdeu o alvo: esquece o caminho
		nav_agent.priority = 0
		nav_agent.ignore = null
	_wander_left -= delta
	if _wander_left <= 0.0:
		_wander_left = randf_range(1.5, 4.0)
		# Às vezes fica parado, às vezes anda numa direção aleatória (livre)
		_passeio = Vector2.ZERO
		if randf() >= 0.35:
			var nav := _nav_service()
			var foot := global_position + _foot_off
			for _try in 4:
				var d := Vector2.from_angle(randf() * TAU)
				if nav == null or not nav.covers(foot) \
						or nav.clear_line(foot, foot + d * 48.0, nav_agent.large, nav_agent.meio):
					direction = d
					_passeio = direction * move_speed
					break
	if get_slide_collision_count() > 0:
		_wander_left = 0.0
	_anda(_passeio)

var _passeio := Vector2.ZERO
var _salto := Vector2.ZERO       # quem anda aos pulos: o rumo que tomou no chão

# Velocidade deste quadro. Folha com `ritmo` (sapo): no chão está parado e escolhe o rumo; no ar
# vai mais depressa que a média, sempre em linha reta.
func _anda(v: Vector2) -> void:
	var r := _ritmo()
	if r < 0.0:
		velocity = v
		return
	if r == 0.0:
		_salto = v
	velocity = _salto * r

func _ritmo() -> float:
	if folha.extra.ritmo.is_empty():
		return -1.0
	var a: Array = folha.extra.ritmo.get(String(sprite.animation), [])
	return float(a[mini(sprite.frame, a.size() - 1)]) if not a.is_empty() else 0.0

func _no_ar() -> bool:
	return _ritmo() > 0.0

# ─── Medo e aviso (Instinto): só quem não está brigando com ninguém ───────────

const SENTE := 0.25
var _sente_left := randf() * SENTE
var _medo: Node2D                # de quem foge
var _encara: Node2D              # para quem avisa
var _fuga := Vector2.INF

# true = cuidou deste quadro
func _reage(delta: float) -> bool:
	_sente_left -= delta
	if _sente_left <= 0.0:
		_sente_left = SENTE
		var foge := Instinto.quem(self, "foge")
		if foge or not is_instance_valid(_medo) or global_position.distance_to(_medo.global_position) > detection_range * 1.3:
			_medo = foge             # só para de correr quando já está longe
		_encara = Instinto.quem(self, "avisa")
		if _medo:
			_escolhe_fuga()
	if is_instance_valid(_medo) and _fuga != Vector2.INF:
		if global_position.distance_to(_fuga) < 12.0:
			_escolhe_fuga()
		if _fuga != Vector2.INF:
			nav_agent.priority = 1
			_segue(_fuga)
			return true
	if is_instance_valid(_encara):
		if not has_roared:
			_roar()
		direction = global_position.direction_to(_encara.global_position)
		_passeio = Vector2.ZERO
		_anda(Vector2.ZERO)
		return true
	return false

# O ponto livre mais longe de quem assusta; encurralado não acha nenhum, e aí ele enfrenta
func _escolhe_fuga() -> void:
	if _fuga != Vector2.INF and global_position.distance_to(_fuga) > 40.0 \
			and _fuga.distance_to(_medo.global_position) > global_position.distance_to(_medo.global_position):
		return
	_fuga = Vector2.INF
	var nav := _nav_service()
	var pe := global_position + _foot_off
	var para := _medo.global_position.direction_to(global_position)
	for px in [150.0, 70.0]:
		for ang in [0.0, 0.5, -0.5, 1.0, -1.0, 1.6, -1.6]:
			var p: Vector2 = pe + para.rotated(ang + randf_range(-0.15, 0.15)) * px
			if nav == null or not nav.covers(pe) or nav.clear_line(pe, p, nav_agent.large, nav_agent.meio):
				_fuga = p - _foot_off
				return
	raiva[_medo.get_instance_id()] = Time.get_ticks_msec() + 4000

# Os outros têm medo dele? Animal comum só quando está atacando
func ameaca() -> bool:
	return not is_dead and (not cfg.get("animal", false) or is_instance_valid(target))

# Bateu em casa, árvore ou pedra no último passo
func parede() -> bool:
	for i in get_slide_collision_count():
		if not get_slide_collision(i).get_collider() is CharacterBody2D:
			return true
	return false

# Folha com sombra por quadro tem as 8 direções desenhadas
func _dir_name() -> String:
	if not folha.extra.sombra.is_empty():
		return SpriteLibrary.dir_name(direction)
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
	if is_attacking and (sprite.is_playing() or String(sprite.animation).begins_with("special")):
		_olhar = Vector2.ZERO
		return                        # golpe em curso; acabou o desenho, espera parado
	var parou := velocity == Vector2.ZERO and _salto == Vector2.ZERO and not _no_ar()
	# vinha correndo e parou: freia, se a folha tem o desenho
	var agora := String(sprite.animation)
	if parou and sprite.sprite_frames.has_animation("freia_down"):
		if agora.begins_with("run"):
			_play(_anim("freia"), true)
		if String(sprite.animation).begins_with("freia") and sprite.is_playing():
			return
	# perseguindo ou fugindo: corre (folha sem "run" cai no "walk")
	_mostra("idle" if parou else ("run" if target or is_instance_valid(_medo) else "walk"))

# Quem anda de lado (`de_lado`): indo para um lado, o corpo olha para outro (tools/sprites/
# monstros_anim.py: CAMINHO). Entre parado e andando ele vira passando pela diagonal.
const OLHA := {"left": "down", "right": "down", "down": "left", "up": "left", "down_left": "down_right",
	"up_right": "down_right", "up_left": "down_left", "down_right": "down_left"}
const VIRA := 0.12
var _olhar := Vector2.ZERO
var _virando := 0.0

func _mostra(acao: String) -> void:
	if cfg.get("de_lado", false):
		_virando -= get_physics_process_delta_time()
		if _virando > 0.0:
			return
		var d := _dir_name()
		var olha := SpriteLibrary.dir_vector(d if acao == "idle" else str(OLHA[d]))
		if _olhar != Vector2.ZERO and absf(_olhar.angle_to(olha)) > PI * 0.4:
			_olhar = (_olhar + olha).normalized() if (_olhar + olha).length() > 0.1 else _olhar.orthogonal()
			_virando = VIRA
			_play(SpriteLibrary.resolve(sprite.sprite_frames, "idle", SpriteLibrary.dir_name(_olhar)))
			return
		_olhar = olha
	_play(_anim(acao))

# O que acontece em cada quadro da folha (poeira do passo, freada, queda): `eventos`
var _ultimo := []
func _evento() -> void:
	var agora := [sprite.animation, sprite.frame]
	if agora == _ultimo:
		return
	_ultimo = agora
	var a := String(sprite.animation)
	for d in SpriteLibrary.DIR_NAMES:
		a = a.trim_suffix("_" + d) if a.ends_with("_" + d) and folha.extra.eventos.has(a.trim_suffix("_" + d)) else a
	var ev: Array = folha.extra.eventos.get(a, {}).get(str(sprite.frame), [])
	if not ev.is_empty() and Efeitos.dados().efeitos.has(ev[0]):      # os outros são o próprio especial
		Efeitos.toca(self, ev[0], {"dir": direction, "forca": ev[1], "em": global_position + direction * float(ev[2]),
			"alt": ev[3] if ev.size() > 3 else 0.0})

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
func sofre(damage: float, de: Node, elemento := "") -> void:
	if is_dead:
		return
	golpe = elemento
	killed_by_player = de == player
	health -= damage
	health_bar.value = health
	if health <= 0.0:
		_die()

# Só enxerga quem o provocou, por s segundos
func provocado(de: Node2D, s: float) -> void:
	target = de
	_scan_left = s

func take_damage(damage: float, from: Node = null, empurra := 10.0, elemento := "") -> void:
	if is_dead:
		return
	golpe = elemento
	killed_by_player = from == null or from == player
	Instinto.irrita(self, from if from else player)
	# apanhou de um NPC (guarda): briga com ele
	if from and from != player and is_instance_valid(from) and from.has_method("can_be_hit"):
		target = from

	damage = estados.apanha(damage)
	health -= damage
	health_bar.value = health
	health_bar.visible = true
	Queda.pede(self, folha.id)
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
	died.emit(global_position, Drops.cai(desenho, golpe == "fogo"))
	if killed_by_player and is_instance_valid(player) and player.has_method("gain_xp"):
		player.gain_xp(int(cfg.get("xp", 10)))

	Queda.cai(self, folha.id, _dir_name())      # quem tem morte própria à parte deixa o corpo no chão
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
