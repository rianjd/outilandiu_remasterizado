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
var nivel := 0                  # 0 = o do lugar onde nasce
var nivel_algoz := 0            # nível de quem deu o último golpe (vai para o registro)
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
var acuado := {}                 # id de quem o encurralou -> até quando (Bando, Instinto)
var bando: Bando                 # animal comum: com quem anda
var vigor := 1.0                 # uns correm mais que os outros
var especial_left := 0.0
var embalo := Vector2.ZERO       # velocidade durante o golpe (a investida anda)
var folha: SpriteLibrary.CharacterData
var desenho := ""                # a folha sorteada: é ela que diz o que cai (Drops)
var golpe := ""                  # elemento do último dano ("fogo" assa a carne)
var body_height := 0.0            # do pé ao alto, parado
var cacador: Enemy                # o bicho que deu o último golpe
var killed_by_player := true     # guarda que mata não dá XP nem vira "feito" do jogador
var sem_apanhar := 0.0           # s desde o último golpe levado (cura)
var escondido := false           # quem `some`: não bate nem apanha
var _some_t := 0.0
var _susto := 0.0                # quem teme a luz: quanto ainda foge
var _scan_left := 0.0
var areas: Node                  # quem diz onde é área segura (EnemySpawner); null = entra em qualquer lugar (missão, fazenda)
var _fora := Vector2.INF         # o último lugar em que esteve fora delas
var _recua := 0.0                # quanto ainda foge da beira
var _giro := 0.0                 # recuando e deu numa parede: vai virando
const RECUA := 3.0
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
	if nivel <= 0:               # o de missão é o típico do lugar: não muda a cada vez que volta
		nivel = EnemyConfig.nivel_em(position, 0.5 if has_meta("quest_tag") or has_meta("quest_boss") else -1.0)
	folha = SpriteLibrary.load_character(desenho)
	max_health      = cfg.get("max_health", 25.0)
	health          = max_health
	attack_damage   = cfg.get("attack_damage", 10.0)
	move_speed      = cfg.get("move_speed", folha.extra.passada.get("walk", 20.0)) * MoveConfig.SCALE
	chase_speed     = cfg.get("chase_speed", folha.extra.passada.get("run", 50.0)) * MoveConfig.SCALE
	detection_range = cfg.get("detection_range", 200.0)
	attack_range    = cfg.get("attack_range", 28.0)
	especial_left   = float(cfg.get("especial", {}).get("espera", 0.0)) * randf_range(0.2, 0.5)   # não começa por ele
	if cfg.get("animal", false):
		vigor = 0.8 if randf() < 0.2 else randf_range(0.93, 1.0)
		if bando == null:
			Bando.new(cfg).entra(self)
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
	_poe_nivel()
	Efeitos.passos(self, sprite)
	if not folha.extra.eventos.is_empty():
		sprite.frame_changed.connect(_evento)
		sprite.animation_changed.connect(_evento)

# "Nv 15" sobre a barra de vida, sempre à vista: dá para ver o perigo antes de ele chegar
var nivel_label: Label

func _poe_nivel() -> void:
	nivel_label = Label.new()
	nivel_label.text = "Nv %d" % nivel
	nivel_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	nivel_label.size = Vector2(60, 0)
	nivel_label.position = health_bar.position + Vector2(health_bar.size.x / 2.0 - 30.0, -13.0)
	nivel_label.add_theme_font_size_override("font_size", 9)
	nivel_label.add_theme_color_override("font_outline_color", Color(0.08, 0.06, 0.05))
	nivel_label.add_theme_constant_override("outline_size", 4)
	nivel_label.z_index = 60
	add_child(nivel_label)
	pinta_nivel()

# A cor diz o quanto ele está acima do jogador
func pinta_nivel() -> void:
	var r: Dictionary = EnemyConfig.regra_nivel().tela
	var d := nivel - GameData.player_level
	var cor: String = r.cor_perigo if d >= int(r.perigo) else (r.cor_alerta if d >= int(r.alerta) else r.cor)
	nivel_label.add_theme_color_override("font_color", Color(cor))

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
	_cura(delta)
	_barra()
	if estados.passa(delta) or is_noc or is_dead:
		return
	if bando:
		bando.pensa(delta)
		# longe da vista decide menos vezes; no meio tempo só segue andando
		_pulou = (_pulou + 1) % (Bando.PREGUICA if global_position.distance_to(player.global_position) > Bando.LONGE_DO_JOGADOR else 1)
		_acumula += delta
		if _pulou != 0:
			if velocity != Vector2.ZERO:
				move_and_slide()
			return
		delta = _acumula
		_acumula = 0.0

	_scan_left -= delta
	_rest_left -= delta
	especial_left -= delta
	if not is_instance_valid(target):
		target = null
	elif _abrigado(target):
		_recua = RECUA                # o alvo entrou na área: desiste na beira e volta
		target = null
	if _scan_left <= 0.0 or not _target_ok(target):
		_scan_left = 0.4
		target = _pick_target()

	nav_agent.solid = bando == null or target != null      # bicho pastando não tranca o caminho de ninguém
	_vai_e_volta(delta)

	if is_attacking:
		velocity = embalo
	elif _foge_da_luz(delta) or _afasta(delta):
		pass
	elif target:
		if not has_roared:
			_roar()
		_chase(global_position.distance_to(target.global_position))
	else:
		_wander(delta)

	if estados.marca("vaga") and not is_attacking:      # sem rumo: anda para onde calhar
		velocity = Vector2.from_angle(sin(Time.get_ticks_msec() * 0.004 + get_instance_id() % 97) * TAU) * move_speed
	var solto := velocity
	velocity = Water.limit_velocity(self, velocity * estados.passo(), delta, _on_land)   # só quem nada entra na água
	move_and_slide()
	if estados.passo() < 1.0 and get_slide_collision_count() == 0:
		velocity = solto                  # o passeio guarda a velocidade: não encolhe a cada quadro
	_play_move_anim()

# ─── Jeito de cada um (criaturas.json: cura, some, luz) ──────────────────────

# Sem apanhar por um tempo, a vida volta aos poucos
func _cura(delta: float) -> void:
	sem_apanhar += delta
	var c: Dictionary = cfg.get("cura", {})
	if c.is_empty() or sem_apanhar < float(c.apos) or health >= max_health:
		return
	health = minf(max_health, health + max_health * float(c.por) * delta)
	health_bar.value = health

# Brigando, some de tempo em tempo e volta
func _vai_e_volta(delta: float) -> void:
	var s: Dictionary = cfg.get("some", {})
	if s.is_empty():
		return
	if target == null:
		_esconde(false)
		return
	_some_t += delta      # o tempo de briga conta mesmo no meio do golpe; some depois dele
	if is_attacking:
		return
	if _some_t >= float(s.por if escondido else s.cada):
		_esconde(not escondido)

func _esconde(sim: bool) -> void:
	if sim == escondido:
		return
	escondido = sim
	_some_t = 0.0
	if hurtbox:
		hurtbox.set_deferred("monitorable", not sim)
	health_bar.visible = not sim and health < max_health
	nivel_label.visible = not sim
	var fumo := str(cfg.some.get("efeito", ""))
	if fumo != "":
		Efeitos.toca(self, fumo, {"em": global_position, "dir": direction, "forca": 1.4})
	create_tween().tween_property(self, "modulate:a", 0.08 if sim else 1.0, 0.35)

# Tocha, lampião, fogueira: foge e fica pálido. De dia desaparece, sem deixar nada
func _foge_da_luz(delta: float) -> bool:
	var l: Dictionary = cfg.get("luz", {})
	if l.is_empty():
		return false
	if l.get("dia", false) and not Especial.noite():
		velocity = Vector2.ZERO
		set_physics_process(false)
		vai_embora()
		return true
	var fonte := _luz_perto(float(l.alcance))
	var antes := _susto
	_susto = float(l.get("susto", 0.8)) if fonte != Vector2.INF else _susto - delta
	if _susto <= 0.0:
		if antes > 0.0:
			modulate.a = 1.0
		return false
	_esconde(false)
	modulate.a = 0.5
	velocity = fonte.direction_to(global_position) * chase_speed if fonte != Vector2.INF else Vector2.ZERO
	if velocity != Vector2.ZERO:
		direction = velocity.normalized()
	return true

# De onde vem a luz que o alcança (INF = no escuro); parte = do raio dela
func _luz_perto(parte: float) -> Vector2:
	if player.has_light() and global_position.distance_to(player.global_position) < float(NightLights.PLAYER_LIGHT.radius) * parte:
		return player.global_position
	var luzes := get_tree().get_first_node_in_group("night_lights") as NightLights
	return luzes.fonte(global_position, parte) if luzes else Vector2.INF

# Vai embora sem morrer: nem item, nem XP, nem registro
func vai_embora() -> void:
	is_dead = true
	health_bar.visible = false
	nivel_label.visible = false
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 0.0, 1.2)
	tw.tween_callback(queue_free)

# ─── Área segura ──────────────────────────────────────────────────────────────

func _abrigado(t: Node2D) -> bool:
	return areas != null and areas.is_safe(t.global_position)

# Atravessou a beira (andando, no golpe em corrida, jogado por um tranco): volta para onde estava.
# Se o lugar de antes também já é área, foi ela que veio: não puxa, sai andando (_afasta)
func _barra() -> void:
	if areas == null:
		return
	if not areas.is_safe(global_position):
		_fora = global_position
	elif _fora != Vector2.INF and not areas.is_safe(_fora):
		global_position = _fora
		velocity = Vector2.ZERO
		embalo = Vector2.ZERO
		nav_agent.reset()
		_recua = RECUA

# true = cuidou deste quadro: está dentro de uma área, ou ainda indo embora da beira
func _afasta(delta: float) -> bool:
	if areas == null:
		return false
	_recua = maxf(0.0, _recua - delta)
	var dentro: bool = areas.is_safe(global_position)
	if not dentro and _recua <= 0.0:
		_giro = 0.0
		return false
	if parede():
		_giro += delta * 3.0
	direction = areas.centro_seguro(global_position).direction_to(global_position).rotated(_giro)
	if direction == Vector2.ZERO:
		direction = Vector2.DOWN
	_anda(direction * (chase_speed if _recua > 0.0 else move_speed))
	return true

# ─── Movimento ────────────────────────────────────────────────────────────────

func _on_land(d: float) -> bool:
	return d >= fundo()

# Até que profundidade entra na água (tiles; 0 = fica na terra)
func fundo() -> float:
	return Water.DEEP * 0.9 if cfg.get("nada", false) else 0.0

func na_agua() -> bool:
	return cfg.get("nada", false) and Water.depth_at(self, global_position) < -0.1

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
		var d := global_position.distance_to(n.global_position)
		if d < best_d and _target_ok(n):      # a distância primeiro: a conta do instinto é cara
			best_d = d
			best = n
	if best == null and bando and _target_ok(bando.presa):
		return bando.presa
	return best

func _target_ok(t) -> bool:
	if t == null or not is_instance_valid(t) or estados.marca("cego") or estados.marca("vaga") or _abrigado(t):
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
	if bando:
		bando.sai(self)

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
	if not escondido and EspecialBicho.pronto(self, target) and _rest_left <= 0.0:
		EspecialBicho.usa(self, target)
		return
	if dist < attack_range:
		direction = global_position.direction_to(target.global_position)
		_anda(Vector2.ZERO)
		if _rest_left <= 0.0 and not escondido:
			_attack()
		return
	# desvia de casa, árvore, pedra e água pelo NavService (alvo à vista: vai reto)
	# o mesmo andar de todos (NavAgent): caminho pela grade, cede/contorna o
	# trecho dos outros, não entra em ninguém; o alvo pode ser alcançado
	nav_agent.priority = 1
	nav_agent.ignore = target
	if target is Enemy:                # a caça foge: vai no arranque, sem ceder a vez
		_com_o_bando(target.global_position, chase_speed * float(cfg.caca.arranque), get_physics_process_delta_time())
		return
	var v := nav_agent.chase(_nav_service(), target.global_position + _foot_off, get_physics_process_delta_time(), chase_speed)
	if v != Vector2.ZERO:
		direction = v.normalized()
	_anda(v)

# Anda até lá junto dos seus: desvia de casa, cerca e água, e não sobe em cima de ninguém do bando
func _com_o_bando(onde: Vector2, vel: float, delta: float) -> void:
	var pe := global_position + _foot_off
	var nav := _nav_service()
	var reto: bool = cfg.get("nada", false) and nav and not (nav.walkable(pe) and nav.walkable(onde + _foot_off))      # na água não há grade
	var v := global_position.direction_to(onde) if reto else nav_agent.steer(nav, pe, onde + _foot_off, delta)
	if v == Vector2.ZERO:
		v = global_position.direction_to(onde)
	var afasta := Vector2.ZERO
	var folga := Bando.folga(cfg) * (0.5 if bando.estado == Bando.COME else 0.75)      # comendo, ombro a ombro
	for o in bando.bichos:
		if o != self and is_instance_valid(o) and not o.is_dead:
			var d: Vector2 = global_position - o.global_position
			if d.length() < folga:
				afasta += d.normalized() * (1.0 - d.length() / folga)
	v = (v + afasta * 1.4).limit_length(1.0)
	if v.length() < 0.25:
		_anda(Vector2.ZERO)
		return
	# o rumo vira aos poucos: o empurrão de um vizinho não troca o desenho a cada quadro
	direction = direction.slerp(v.normalized(), minf(1.0, delta * 14.0)) if direction.length() > 0.5 and direction.dot(v) > -0.9 * v.length() else v.normalized()
	_anda(v.normalized() * vel)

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
		_salto = Vector2.ZERO
		velocity = v
		return
	if r == 0.0:
		_salto = v
	velocity = _salto * r

func _ritmo() -> float:
	if folha.extra.ritmo.is_empty():
		return -1.0
	var a: Array = folha.extra.ritmo.get(String(sprite.animation), [])
	if a.is_empty():                   # parado; ou correndo sem pulos marcados (coelho)
		return -1.0 if String(sprite.animation).begins_with("run") else 0.0
	return float(a[mini(sprite.frame, a.size() - 1)])

func _no_ar() -> bool:
	return _ritmo() > 0.0

# ─── Animal: medo, aviso e bando ──────────────────────────────────────────────
# Instinto diz quem assusta e a quem ele avisa; Bando diz para onde vão e o que fazem parados.

const SENTE := 0.25
var _sente_left := randf() * SENTE
var _encara: Node2D              # para quem avisa
var _pulou := 0
var _acumula := 0.0
var _corre := false              # o que o bando mandou neste quadro
var _corria := false
var _faz := ""                   # parado: come, gesto, vigia ou nada
var _faz_left := randf_range(0.5, 3.0)
var posto := Vector2.ZERO        # o seu canto em volta do meio do bando
var fuga := Vector2.INF          # quem foge espalhado tem o seu ponto
var comido := false
var _espera := 0.0
var _indo := false
var _indo_t := 0.0
var _chegou := false
var _licenca := 0.0
var _preso_t := -1.0             # correndo: olha de tempo em tempo se saiu do lugar (Bando)
var _preso_de := Vector2.ZERO
var _preso_n := 0
var _volta := Vector2.INF        # andando com o bando: o desvio de quem esbarrou
var _zig := 1.0
var _zig_left := 0.0

# true = cuidou deste quadro
func _reage(delta: float) -> bool:
	if bando == null:
		return false
	_sente_left -= delta
	if _sente_left <= 0.0:
		_sente_left = SENTE
		var susto := Instinto.quem(self, "foge")
		if susto:
			bando.assusta(self, susto)
		_encara = Instinto.quem(self, "avisa")
	var onde := bando.destino(self, delta)
	if is_instance_valid(_encara) and bando.estado in [Bando.PASTA, Bando.ESPREITA]:
		if not has_roared:
			_roar()
		direction = global_position.direction_to(_encara.global_position)
		_corre = false
		_faz = "vigia"
		_anda(Vector2.ZERO)
	elif onde == Vector2.INF or not _corre and _erguendo():
		_anda(Vector2.ZERO)
	else:
		var nada := na_agua()
		var p: Dictionary = folha.extra.passada
		_com_o_bando(onde, (float(p.nada_corre) if nada else chase_speed) * vigor if _corre else (float(p.nada) if nada else move_speed), delta)
	return true

func sabe(acao: String) -> bool:
	return sprite.sprite_frames.has_animation(acao + "_down")

# Estava de cabeça baixa: levanta antes de sair andando
func _erguendo() -> bool:
	var a := String(sprite.animation)
	if sabe("levanta") and (a.begins_with("come") or a.begins_with("baixa")):
		_play(_anim("levanta"), true)
		return true
	return a.begins_with("levanta") and sprite.is_playing()

# Parado: pasta, olha em volta ou fica à toa
func _parado() -> void:
	var a := String(sprite.animation)
	if a.begins_with("baixa") and sprite.is_playing():
		return
	if _faz == "come" and sabe("come") and not na_agua():
		if sabe("baixa") and not a.begins_with("come") and not a.begins_with("baixa"):
			_play(_anim("baixa"), true)
		else:
			_play(_anim("come"))
		return
	if _erguendo():
		return
	if _faz == "gesto":              # uma vez só
		if a.begins_with("gesto") and not sprite.is_playing() or na_agua() or not sabe("gesto"):
			_faz = ""
		else:
			_play(_anim("gesto"))
			return
	_mostra("vigia" if _faz == "vigia" and sabe("vigia") and not na_agua() else "idle")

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
	if parou and bando:
		_parado()
		return
	# perseguindo ou fugindo: corre (folha sem "run" cai no "walk")
	_mostra("idle" if parou else ("run" if target or _corre or _recua > 0.0 else "walk"))

# Quem anda de lado (`de_lado`): indo para um lado, o corpo olha para outro (tools/sprites/
# monstros_anim.py: CAMINHO). Entre parado e andando ele vira passando pela diagonal.
const OLHA := {"left": "down", "right": "down", "down": "left", "up": "left", "down_left": "down_right",
	"up_right": "down_right", "up_left": "down_left", "down_right": "down_left"}
const VIRA := 0.12
var _olhar := Vector2.ZERO
var _virando := 0.0

const NADANDO := {"idle": "boia", "walk": "nada", "run": "nada_corre"}

func _mostra(acao: String) -> void:
	if na_agua():
		acao = NADANDO.get(acao, "boia")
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
		Efeitos.toca(self, ev[0], {"dir": direction, "forca": ev[1], "alvo": self, "em": global_position + direction * float(ev[2]),
			"alt": ev[3] if ev.size() > 3 else 0.0})

# ─── Combate ──────────────────────────────────────────────────────────────────

# A duração do golpe e o quadro em que ele acerta são os da animação ("fps", "times" e
# "hit" da folha); entre um golpe e outro, a pausa "attack_rest" do EnemyConfig.
func _attack() -> void:
	is_attacking = true
	if randf() < 0.2:
		_bark("attack")
	_play(_anim("attack"), true)
	if target is Enemy:              # morde correndo: a caça não espera
		embalo = target.velocity.limit_length(chase_speed * 1.3)
	var hit := SpriteLibrary.hit_time(sprite.sprite_frames, sprite.animation)
	var total := SpriteLibrary.duration(sprite.sprite_frames, sprite.animation)

	await get_tree().create_timer(hit).timeout
	if not is_dead and not estados.parado():
		Efeitos.pancada(self, direction, attack_range * 0.7)
	var t = target
	if not is_dead and not estados.parado() and _target_ok(t) \
			and global_position.distance_to(t.global_position) < attack_range * 1.2:
		if t == player:
			player.take_damage(attack_damage * peso_no_jogador(), self)
		else:
			t.call("take_hit", attack_damage, self)

	embalo = Vector2.ZERO
	await get_tree().create_timer(total - hit).timeout
	is_attacking = false
	_rest_left = cfg.get("attack_rest", 0.0)

# A luta com o jogador é por tabela (criaturas.json: combate): o golpe de um vale no outro a parte
# que dá os golpes do tipo, no nível dele. Sem tipo (bicho de caça) e entre os outros, o número é o mesmo.
func _luta() -> Dictionary:
	var tipo := "chefe" if has_meta("quest_boss") else str(cfg.get("luta", ""))
	return EnemyConfig.dados().combate.tipos.get(tipo, {})

# Quanto vale em vida deste bicho 1 de dano do jogador
func vale_o_golpe() -> float:
	var t := _luta()
	var dif := EnemyConfig.fator_nivel(player, self)
	if t.is_empty():
		return dif
	var vida: float = max_health if has_meta("quest_boss") else float(cfg.get("max_health", 25.0))
	return vida / (float(t.golpes) * float(cfg.get("vida", 1.0)) * float(EnemyConfig.dados().combate.vida)
		* EnemyConfig.referencia("dano", GameData.player_level)) * dif

# Quanto vale no jogador 1 de dano deste bicho
func peso_no_jogador() -> float:
	var t := _luta()
	var dif := EnemyConfig.fator_nivel(self, player)
	if t.is_empty():
		return dif
	var ataque: float = attack_damage if has_meta("quest_boss") else float(cfg.get("attack_damage", 10.0))
	return EnemyConfig.referencia("vida", GameData.player_level) / float(t.aguenta) \
		* float(cfg.get("dano", 1.0)) * float(EnemyConfig.dados().combate.dano) / ataque * dif

# Força do golpe comum dele: a do tipo de luta, ou a `empurra` da criatura
func forca() -> float:
	return float(cfg.get("empurra", _luta().get("empurra", EnemyConfig.dados().combate.tranco.golpe)))

# Perde vida sem o tranco do golpe (sangrando)
func sofre(damage: float, de: Node, elemento := "") -> void:
	if is_dead:
		return
	golpe = elemento
	killed_by_player = de == player
	damage *= vale_o_golpe() if killed_by_player else EnemyConfig.fator_nivel(de, self)
	_anota_algoz(de)
	health -= damage
	health_bar.value = health
	if health <= 0.0:
		_die()

func _anota_algoz(de: Variant) -> void:
	if is_instance_valid(de) and de.get("nivel") != null:
		nivel_algoz = int(de.nivel)

# O que quem morde espera de um alvo (gente tem os seus)
func can_be_hit() -> bool:
	return not is_dead and not escondido

func take_hit(damage: float, de: Node, empurra := -1.0) -> void:
	take_damage(damage, de, empurra)

# Só enxerga quem o provocou, por s segundos
func provocado(de: Node2D, s: float) -> void:
	target = de
	_scan_left = s

func take_damage(damage: float, from: Node = null, empurra := -1.0, elemento := "") -> void:
	if is_dead or escondido:
		return
	sem_apanhar = 0.0
	golpe = elemento
	killed_by_player = from == null or from == player
	cacador = from as Enemy
	# de dentro da área batem nela: foge, em vez de ficar na beira apanhando
	_recua = RECUA if _abrigado(from if from is Node2D else player) else 0.0
	Instinto.irrita(self, from if from else player)
	if bando:
		bando.apanhou(self, from if from else player)
	# apanhou de um NPC (guarda): briga com ele
	if from and from != player and is_instance_valid(from) and from.has_method("can_be_hit"):
		target = from

	damage = estados.apanha(damage)
	damage *= vale_o_golpe() if from == null or from == player else EnemyConfig.fator_nivel(from, self)
	_anota_algoz(from if from else player)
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
	if is_instance_valid(src):
		NavService.tranco(self, _nav_service(), src.global_position.direction_to(global_position),
			empurra if empurra >= 0.0 else EnemyConfig.forca(src), float(cfg.get("peso", 1.0)), _foot_off, nav_agent, pausa)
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
	nivel_label.visible = false
	body_shape.set_deferred("disabled", true)
	if hurtbox:
		hurtbox.set_deferred("monitorable", false)
	_bark("die")
	# salvou um NPC que o monstro estava atacando
	if killed_by_player and is_instance_valid(target) and target != player:
		get_tree().call_group("world_memory", "on_saved_npc", target)
	# morto por outro bicho: a carcaça é de quem caçou, e só sobra algo se ele a largar
	var de_quem: Enemy = cacador if is_instance_valid(cacador) and cacador.bando else null
	var caca := de_quem != null
	if caca:
		de_quem.bando.pegou(self)
	died.emit(global_position, [] if caca else Drops.cai(desenho, golpe == "fogo"))
	if killed_by_player and is_instance_valid(player) and player.has_method("gain_xp"):
		player.gain_xp(EnemyConfig.xp_de(float(cfg.get("xp", 10)), nivel, GameData.player_level))

	Queda.cai(self, folha.id, _dir_name())      # quem tem morte própria à parte deixa o corpo no chão
	if sprite.sprite_frames.has_animation("death"):
		_play(_anim("death"), true)
		await sprite.animation_finished
	else:
		_play(_anim("hurt"), true)
		await get_tree().create_timer(0.4).timeout
	while is_instance_valid(de_quem) and not de_quem.is_dead and de_quem.bando.comida == self:
		await get_tree().create_timer(0.4).timeout
	if caca and not comido:
		get_parent()._on_enemy_died(global_position, Drops.cai(desenho))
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
