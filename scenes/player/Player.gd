extends CharacterBody2D
class_name Player
# Substitui player.js
#
# - Visual padronizado via SpriteLibrary (images/sprites/<espécie>): a origem
#   do nó é o PÉ do personagem; ações: idle/walk/attack/cast/hurt/death
# - Signals notificam a HUD — player.gd não toca em HTML nem DOM
# - Input via Input Map (Project Settings > Input Map)

const DASH_SPEED_MULT := 4.0
const RUN_SPEED_MULT := 1.2   # correndo (Ctrl liga/desliga)
const WALK_SPEED_MULT := 0.4 # andar um pouco mais devagar que a velocidade base
const TURN_STEP := 0.06       # s por direção intermediária ao virar (S -> SE -> L)
const DASH_TIME := 0.15        # s em que nada o acerta
const DASH_CHEIO := 0.1        # s na velocidade toda; daí em diante ele freia
const FREIA_TIME := 0.26       # s até parar
const DASH_COOLDOWN := 3.0
const STAMINA_REGEN := 10.0   # por segundo
const FIREBALL_COST := 50.0
const SWORD_COST := 10.0

# Golpe de cada tipo de arma (o corpo tem uma animação para cada um):
#   reach = distância da hitbox, mult = fração do ataque, delay = quadro do impacto
const STRIKES := {
	"":       {"reach": 9.0, "mult": 0.6, "delay": 0.17, "cost": 8.0},    # soco
	"sword":  {"reach": 15.0, "mult": 1.0, "delay": 0.17, "cost": 10.0},
	"axe":    {"reach": 15.0, "mult": 1.0, "delay": 0.17, "cost": 10.0},
	"dagger": {"reach": 12.0, "mult": 0.85, "delay": 0.07, "cost": 6.0},
	"staff":  {"reach": 17.0, "mult": 1.1, "delay": 0.2, "cost": 12.0},
	"bow":    {"reach": 0.0, "mult": 1.0, "delay": 0.2, "cost": 10.0},     # atira uma flecha
	"claw":   {"reach": 15.0, "mult": 1.0, "delay": 0.09, "cost": 10.0},   # dragão
	"magic":  {"reach": 12.0, "mult": 0.9, "delay": 0.17, "cost": 8.0},    # fada
}
const ARROW_SPEED := Vector2(620.0, 900.0)   # flecha: velocidade de saída, sem carga -> puxada cheia
const ARROW_END_SPEED := 0.3                  # chega ao fim do alcance com 30% da velocidade
const ARROW_RANGE := Vector2(110.0, 320.0)
const ARROW_POWER := Vector2(0.7, 1.6)
const ARROW_SIZE := 0.6                       # arte menor que a de antes
const BOW_CHARGE_TIME := 0.9
const BOW_RELEASE_FRAME := 2                  # a flecha sai; a folha pode dizer outro ("hit")
const BOW_ARROW_LINE := 2.0                   # a flecha passa isto acima da mão que segura a madeira

@onready var sprite: AnimatedSprite2D     = $AnimatedSprite2D
@onready var hunger_timer: Timer          = $HungerTimer
@onready var collision: CollisionShape2D  = $CollisionShape2D
@onready var sword: SwordAttack           = $SwordAttack

var max_health: float
var health: float
var attack: float
var defense: float
var power: float
var speed: float
var attack_speed: float

var direction: String = "down"
var _turn_target := ""      # direção pedida; o sprite passa pelas do meio até ela
var _turn_left := 0.0
var facing_h: String = "right"   # última direção horizontal (anims de luta só têm esquerda/direita)
var is_attacking: bool = false
var is_noc: bool = false
var is_dodging: bool = false
var is_dead: bool = false
var is_moving: bool = false
var run_toggled: bool = false
var can_dodge: bool = true
var dash_cooldown_left: float = 0.0
var dash_dir := Vector2.ZERO
var _dash_t := -1.0           # s desde a arrancada, até parar de deslizar; -1 = fora dela
var estados := Estados.new(self)   # queimando, lento, caído... (golpe de criatura); não vai para o save
var spawn_position := Vector2.ZERO
var body_height: float = 32.0
var _chr: SpriteLibrary.CharacterData

# Água (Water.gd): profundidade sob os pés, nadando (humanoides no fundo), corte do
# corpo na linha d'água (shaders/personagem.gdshader) e anel de ondinhas
var water_depth: float = 1.0
var _shadow := GroundShadow.new()
var _caido: Queda                  # o corpo no chão, enquanto morto
var _step_dist := 0.0          # distância andada desde a última pegada
var _step_side := 1.0
var _run_blend := 0.0          # 0 = andando, 1 = correndo (a troca é gradual)
const RUN_BLEND_TIME := 0.25
var swimming: bool = false
var _water_mat: ShaderMaterial
var _ripple_back: WaterRipple
var _ripple_front: WaterRipple

var hungry_percentage: float = 100.0
var stamina_percentage: float = 100.0
var hunger_decay_rate: float = 1.0
var health_potions: int = 0
var money: int = 0
var inventory: Dictionary = {}
var equip: Dictionary = {}       # espaço -> chave do item (ver ItemConfig.SLOTS e ItemConfig.chave)
var species: String = "dude"
var stage: int = 1
var element: String = "fogo"
var level: int = 1
var nivel: int:                   # o mesmo nome que bicho e gente usam na conta da luta
	get: return level
var algoz := {}                   # quem o derrubou por último (vai para o registro)
var xp: int = 0

signal health_changed(current: float, maximum: float)
signal hunger_changed(value: float)
signal stamina_changed(value: float)
signal item_collected(item_id: Variant, quantity: int)   # chave do item (ItemConfig)
signal potions_changed(count: int)
signal died
signal action_used(action: String)   # para a HUD animar a barra de ações
signal equipment_changed
signal xp_changed(xp: int, needed: int, level: int)
signal evolved(stage: int)
signal interact_target_changed(label: String)   # "" = nada por perto

const INTERACT_ACTION := &"interact"
const CHOP_IMPACT := 0.2      # instante do acerto na animação de cortar ("hit" da folha)
const CHOP_TIME := 0.45
const PLANT_TIME := 0.6
var interact_target: Node2D
var _sfx: Dictionary = {}
var _interact_label := ""

func _ready() -> void:
	max_health   = GameData.player_max_health
	health       = GameData.player_health
	attack       = GameData.player_attack
	defense      = GameData.player_defense
	power        = GameData.player_power
	speed        = GameData.player_speed
	hungry_percentage = GameData.player_hunger
	attack_speed = GameData.player_attack_speed
	money        = GameData.player_money
	inventory    = GameData.player_inventory
	equip        = GameData.player_equip.duplicate()
	species      = GameData.player_species
	element      = GameData.player_element
	level        = GameData.player_level
	xp           = GameData.player_xp
	stage        = GameData.stage()
	health_potions = _inventory_count(ItemConfig.ID.HEALTH_POTION)
	position     = Vector2(GameData.player_x, GameData.player_y)
	spawn_position = position

	_setup_water()       # antes do corpo: as cores dele vão no mesmo material
	_setup_sprite()
	add_to_group("player")
	_ensure_interact_action()

	hunger_timer.wait_time = 10.0
	hunger_timer.timeout.connect(_on_hunger_tick)
	hunger_timer.start()

	# A física dá 60 passos por segundo e a tela pode ser mais rápida: o corpo desliza de um passo ao
	# outro, junto com a câmera, e leva o que pende dele (sprite, sombra, ferramenta)
	RenderingServer.canvas_item_set_interpolated(get_canvas_item(), true)
	set_notify_transform(true)

# Mudou de lugar fora do passo da física (teletransporte, porta): já aparece lá, sem deslizar
func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSFORM_CHANGED and not Engine.is_in_physics_frame():
		RenderingServer.canvas_item_reset_physics_interpolation(get_canvas_item())

# Corpo (espécie/estágio/elemento) + uma camada por peça equipada
func _setup_sprite() -> void:
	var current := sprite.animation
	var frame := sprite.frame
	var progress := sprite.frame_progress
	_chr = SpriteLibrary.load_character(SpeciesConfig.body_id(species, stage, element, GameData.player_folha(), equip))
	sprite.sprite_frames = _chr.frames
	sprite.offset = _chr.offset
	sprite.scale = _chr.scale
	body_height = _chr.body_height
	if current != &"" and _chr.frames.has_animation(current):
		sprite.play(current)
		sprite.set_frame_and_progress(frame, progress)
	else:
		_play_anim(_anim("idle"))
	SpriteLibrary.set_layers(sprite, SpeciesConfig.layer_ids(species, stage, element, equip, GameData.player_folha(), GameData.player_look))
	Aparencia.pinta(sprite, species, GameData.player_look)

	# Sombra no chão (a fada já traz a dela desenhada no sprite)
	if _shadow.get_parent() == null:
		add_child(_shadow)
		move_child(_shadow, 0)
	_shadow.setup(SpeciesConfig.footprint(species).x)
	_shadow.visible = not flies()

	# Colisão só na pegada (pés): passa atrás de árvores/paredes de forma natural
	var rect := RectangleShape2D.new()
	rect.size = SpeciesConfig.footprint(species)
	collision.shape = rect
	collision.position = Vector2(0, -rect.size.y / 2.0)
	sword.center = Vector2(0, -body_height / 2.0)

# ─── Equipamento ──────────────────────────────────────────────────────────────

func equipped(slot: String) -> int:
	return ItemConfig.tipo(equip.get(slot, 0))

# Com a variação (0 = nada)
func equipped_key(slot: String) -> Variant:
	return equip.get(slot, 0)

# Carrega algo que ilumina (tocha...): NightLights só acende a luz do jogador assim
func has_light() -> bool:
	for slot in equip:
		if ItemConfig.gives_light(ItemConfig.tipo(equip[slot])):
			return true
	# quem não equipa nada (espécies místicas) acende só por carregar
	if not SpeciesConfig.can_equip(species) and _inventory_count(ItemConfig.ID.TORCH) > 0:
		return true
	return false

func has_weapon() -> bool:
	return equipped("weapon") != 0

func equip_item(item_id: Variant) -> bool:
	var tipo := ItemConfig.tipo(item_id)
	if not ItemConfig.can_equip(tipo, species) or _inventory_count(item_id) <= 0 or estados.parado():
		return false
	for clash in ItemConfig.conflict(tipo, equip):
		var off = equip[clash]
		equip.erase(clash)
		get_tree().call_group("hud", "show_toast", "Mão ocupada: guardei %s" % ItemConfig.item_name(off))
	equip[ItemConfig.slot_of(tipo)] = item_id
	_on_equipment_changed()
	return true

func unequip(slot: String) -> void:
	if not estados.parado() and equip.erase(slot):
		_on_equipment_changed()

func _on_equipment_changed() -> void:
	GameData.player_equip = equip.duplicate()
	_setup_sprite()
	equipment_changed.emit()

# Atributo base + bônus de tudo que está equipado
func stat_total(stat: String) -> float:
	var base: float = {"attack": attack, "defense": defense, "power": power}.get(stat, 0.0)
	base += float(SpeciesConfig.STAGE_BONUS.get(stat, 0.0)) * (stage - 1)
	for slot in equip:
		base += float(ItemConfig.bonus(ItemConfig.tipo(equip[slot])).get(stat, 0.0))
	if stat == "attack":          # arma nenhuma sustenta até o 50: o braço cresce um pouco por nível
		base *= 1.0 + float(EnemyConfig.regra_nivel().ataque_por_nivel) * (level - 1)
	return base

# Centro do corpo em coordenadas do mundo (para efeitos e projéteis)
func body_center() -> Vector2:
	return global_position + Vector2(0, -body_height / 2.0)

func _process(delta: float) -> void:
	especial_left = maxf(0.0, especial_left - delta)
	_guarda_left -= delta
	_ligeiro_left -= delta
	if dash_cooldown_left > 0.0:
		dash_cooldown_left = maxf(0.0, dash_cooldown_left - delta)
	if stamina_percentage < 100.0:
		stamina_percentage = minf(100.0, stamina_percentage + STAMINA_REGEN * delta)
		stamina_changed.emit(stamina_percentage)

# Ctrl liga/desliga a corrida; ela fica ligada enquanto anda e desliga ao parar
func _unhandled_input(event: InputEvent) -> void:
	# T: troca a semente quando está diante de um canteiro vazio
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_T \
			and interact_target is FarmPlot and interact_target.grow == 0:
		FarmPlot.cycle_seed(self)
		_interact_label = ""
		return
	if event is InputEventKey and event.pressed and not event.echo and event.is_action("run") and _has_action("run"):
		run_toggled = not run_toggled
		get_tree().call_group("hud", "show_toast", "Correr: ligado" if run_toggled else "Correr: desligado")

# Corpo na multidão (NavService): NPCs e inimigos desviam dele como de qualquer corpo
var nav_body := NavAgent.new()

func _join_crowd() -> void:
	var ns := NavService.find(get_tree())
	if ns == null:
		return
	nav_body.body = self
	nav_body.id = "player"
	nav_body.radius = NpcManager.NPC_RADIUS
	nav_body.yields = false
	nav_body.guiado = true
	ns.register(nav_body)

func _physics_process(delta: float) -> void:
	if nav_body.nav == null:
		_join_crowd()
	if is_dead:
		return
	if estados.passa(delta) or is_dead:
		_larga()
		return
	_step_turn(delta)
	_update_water()
	_update_shadow(delta)

	if is_charging:
		_update_charge(delta)
	if _desliza(delta):
		return
	if is_attacking or is_noc:
		velocity = _limit_water(_impulso, delta) if is_attacking and _impulso != Vector2.ZERO else Vector2.ZERO
		hunger_decay_rate = 1.0
		move_and_slide()
		return

	var input_dir := Input.get_vector("move_left", "move_right", "move_up", "move_down")

	if input_dir != Vector2.ZERO and estados.passo() > 0.0:
		hunger_decay_rate = 3.0
		is_moving = true
		var want_run := not swimming and run_toggled and _has_action("run")
		_run_blend = move_toward(_run_blend, 1.0 if want_run else 0.0, delta / RUN_BLEND_TIME)
		var running := _run_blend >= 0.5
		var mult := lerpf(WALK_SPEED_MULT, RUN_SPEED_MULT, _run_blend) * passo_carga * estados.passo() * (_ligeiro_mult if _ligeiro_left > 0.0 else 1.0)
		velocity = _limit_water(input_dir * speed * mult * MoveConfig.SCALE * _water_speed(), delta)
		_update_direction(input_dir)
		_play_anim(_anim("swim" if swimming else ("run" if running else "walk")))
	else:
		hunger_decay_rate = 1.0
		is_moving = false
		_run_blend = 0.0
		run_toggled = false
		velocity = Vector2.ZERO
		_play_anim(_anim("swim_idle" if swimming else "idle"))

	move_and_slide()
	_leave_footprints(delta)
	_update_interact_target()
	_handle_actions(input_dir)

var passo_carga := 1.0             # mais devagar enquanto leva uma carga (Carga)

func correndo() -> bool:
	return is_moving and _run_blend >= 0.5

func _handle_actions(input_dir: Vector2) -> void:
	if Input.is_action_just_pressed("comer"):
		come()
	if swimming:                 # nadando: só poção e interação
		if Input.is_action_just_pressed("use_potion"):
			cure("max")
		elif Input.is_action_just_pressed(INTERACT_ACTION) and interact_target:
			interact_target.interact(self)
		return
	var on_ui := _mouse_on_dialogue()
	var justice := get_tree().get_first_node_in_group("justice")
	if Input.is_action_just_pressed(INTERACT_ACTION) and justice and justice.interact_with_leader():
		return
	if justice and justice.escorting():   # rendido: sem golpes nem feitiços
		if Input.is_action_just_pressed("use_potion"):
			cure("max")
		elif Input.is_action_just_pressed(INTERACT_ACTION) and interact_target is BuildingDoor:
			interact_target.interact(self)   # porta da sede (as outras ficam trancadas)
		return
	if Input.is_action_just_pressed(INTERACT_ACTION) and justice and justice.can_surrender():
		justice.surrender()               # guardas atrás + ESPAÇO: se rende
		return
	if Input.is_action_just_pressed("fireball") and not on_ui:
		_try_cast()
	elif Input.is_action_just_pressed(ESPECIAL_ACTION) and not on_ui:
		_try_especial()
	elif on_ui and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) \
			and (Input.is_action_just_pressed("sword_attack") or Input.is_action_just_pressed("fireball")):
		pass                              # clique num menu/opção: não ataca (Z/Q no teclado atacam)
	elif Input.is_action_just_pressed("sword_attack") and stamina_percentage >= _strike().cost \
			and strike_kind() == "bow":
		_start_bow_charge()               # segura o clique: puxa a corda (mais longe)
	elif Input.is_action_just_pressed("sword_attack") and stamina_percentage >= _strike().cost:
		_face_now(_mouse_vec())          # olha para o mouse e golpeia para lá
		_sword_attack(_mouse_vec())
	elif Input.is_action_just_pressed("use_potion"):
		cure("max")
	elif Input.is_action_just_pressed("dodge") and can_dodge and water_depth > -0.6 and estados.passo() > 0.0:
		_dodge(input_dir)
	elif Input.is_action_just_pressed(INTERACT_ACTION) and interact_target:
		interact_target.interact(self)

# A rendição pode interromper o fluxo normal de ações (por exemplo, enquanto
# uma animação de ataque ou carga ainda está terminando). O julgamento encerra
# esse controle especial e precisa devolver o jogador a um estado jogável.
func resume_after_justice() -> void:
	_larga()
	estados.limpa()
	is_noc = false
	_play_anim(_anim("idle"), true)

# Para tudo o que estava fazendo: golpe, magia sendo puxada, dash
func _larga() -> void:
	velocity = Vector2.ZERO
	is_moving = false
	is_attacking = false
	is_charging = false
	_bow_charge = false
	is_dodging = false
	_dash_t = -1.0
	_impulso = Vector2.ZERO
	dash_dir = Vector2.ZERO
	_charge_glow(false)
	if _aim:
		_aim.visible = false

func _mouse_on_dialogue() -> bool:
	# mouse em cima de qualquer menu/botão (debug, equipamento...): não ataca
	var hov := get_viewport().gui_get_hovered_control()
	if hov and hov.is_visible_in_tree() and hov.mouse_filter != Control.MOUSE_FILTER_IGNORE:
		return true
	for d in get_tree().get_nodes_in_group("dialogue_box"):
		if d.mouse_over_options():
			return true
	return false

# ─── Água ─────────────────────────────────────────────────────────────────────
# raso: anda mais devagar, a água sobe do pé à cintura; fundo: humanoides nadam
# (só cabeça e ombros de fora, sem atacar); alto mar: ninguém entra. A fada voa
# por cima da água (não molha); dragão só entra no raso.

func can_swim() -> bool:
	return SpeciesConfig.can_equip(species)

func flies() -> bool:
	return species == "fairy"

func _water_allowed(d: float) -> bool:
	if collision.disabled:       # noclip do menu de debug
		return true
	if d < Water.SEA:
		return false
	return d >= Water.DEEP or can_swim() or flies()

func _limit_water(vel: Vector2, delta: float) -> Vector2:
	return Water.limit_velocity(self, vel, delta, _water_allowed)

func _water_speed() -> float:
	if flies() or water_depth >= 0.0:
		return 1.0
	if swimming:
		return 0.6
	return lerpf(0.9, 0.7, clampf(water_depth / Water.DEEP, 0.0, 1.0))

func _setup_water() -> void:
	_water_mat = ShaderMaterial.new()
	_water_mat.shader = Aparencia.SHADER
	sprite.material = _water_mat
	_ripple_back = WaterRipple.new()
	_ripple_back.name = "RippleBack"
	_ripple_back.front = false
	add_child(_ripple_back)
	move_child(_ripple_back, sprite.get_index())     # atrás do corpo
	_ripple_front = WaterRipple.new()
	_ripple_front.name = "RippleFront"
	add_child(_ripple_front)
	move_child(_ripple_front, sprite.get_index() + 1)

func _update_water() -> void:
	var antes := water_depth
	var nadava := swimming
	water_depth = Water.depth_at(self, global_position)
	swimming = water_depth < Water.DEEP and can_swim() and not flies()
	if swimming and not nadava:
		Efeitos.toca(self, "mergulha")
	elif water_depth <= 0.0 and antes > 0.0 and not flies():
		Efeitos.toca(self, "cai_agua")
	var line: float = 0.0 if flies() else Water.water_line(water_depth, body_height, swimming)
	_water_mat.set_shader_parameter("water_line", line * (_chr.res if _chr else 1.0))   # px da textura
	_water_mat.set_shader_parameter("under_alpha", 0.12 if swimming else 0.22)
	var half: float = SpeciesConfig.footprint(species).x * 0.5 + (4.0 if swimming else 2.0)
	for r in [_ripple_back, _ripple_front]:
		r.line = line if line >= 2.0 else 0.0
		r.half_width = half
		r.moving = is_moving

func _update_direction(input_dir: Vector2) -> void:
	var want := SpriteLibrary.dir_name(input_dir)   # 8 direções
	if want != direction and want != _turn_target:
		_turn_target = want
		if _turn_left <= 0.0:
			_step_turn(0.0)
	if absf(input_dir.x) > 0.01:
		facing_h = "right" if input_dir.x > 0 else "left"

# ─── Sombra e pegadas ─────────────────────────────────────────────────────────

func _update_shadow(delta: float) -> void:
	var action := _action_of(String(sprite.animation))
	var n := maxi(1, sprite.sprite_frames.get_frame_count(sprite.animation)) if sprite.sprite_frames else 1
	var phase := (float(sprite.frame) + sprite.frame_progress) / float(n)
	var lift := 0.0
	var stretch := Vector2.ONE
	var stride := 0.0
	var amp := 0.0
	match action:
		"walk":
			lift = 0.6 * absf(sin(TAU * phase))
			amp = 0.8
		"run":
			lift = absf(sin(TAU * phase))
			amp = 1.2
		"idle": lift = -0.25 if sprite.frame == 1 else 0.0
		"dash":
			stretch = Vector2(1.25, 0.85)
			amp = 1.0
			stride = 1.0
		"freia":
			stretch = Vector2(1.15, 0.95)
			amp = 1.0
			stride = 1.0
	if amp > 0.0 and stride == 0.0:
		stride = cos(TAU * phase) * amp      # mesma curva das pernas (pose_walk6/pose_run6)
	var s := sin(TAU * phase)
	var air_a := maxf(0.0, -s) if action in ["walk", "run"] else 0.0
	var air_b := maxf(0.0, s) if action in ["walk", "run"] else 0.0
	var alpha := 0.0 if swimming else (0.5 if water_depth <= 0.0 else 1.0)
	var dir := dash_dir if _dash_t >= 0.0 else SpriteLibrary.dir_vector(direction)
	_shadow.tick(delta, lift, stretch, alpha, dir, stride, air_a, air_b)

func _leave_footprints(delta: float) -> void:
	if not is_moving or swimming or water_depth <= 0.0 or flies():
		_step_dist = 0.0
		return
	_step_dist += velocity.length() * delta
	var running := _action_of(String(sprite.animation)) == "run"
	if _step_dist < (12.0 if running else 8.0):
		return
	_step_dist = 0.0
	_step_side = -_step_side
	var fwd := velocity.normalized()
	var p := Footprint.new()
	p.position = (global_position + Vector2(-fwd.y, fwd.x) * 2.0 * _step_side + Vector2(0, -1)).round()
	get_parent().add_child(p)
	if running:
		Efeitos.toca(self, "corre", {"em": p.position, "dir": fwd})

# Arrancada e freada. Freando, já aceita golpe e magia (que cortam o deslize), e quem segue
# andando sai dela quando o deslize fica mais lento que o passo. false = não está deslizando
func _desliza(delta: float) -> bool:
	if _dash_t < 0.0:
		return false
	var antes := _dash_t
	_dash_t += delta
	var input_dir := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	var v := speed * DASH_SPEED_MULT * dash_embalo(_dash_t)
	var passo := speed * (RUN_SPEED_MULT if run_toggled else WALK_SPEED_MULT) * MoveConfig.SCALE
	if not is_dodging and (is_attacking or is_noc or _dash_t >= DASH_CHEIO + FREIA_TIME or (input_dir != Vector2.ZERO and v < passo)):
		_dash_t = -1.0
		return false
	var freia := _dash_t >= DASH_CHEIO
	if freia and antes < DASH_CHEIO:
		_trail_t = 0.0
		Efeitos.toca(self, "dash_para", {"dir": dash_dir, "no_ar": flies()})
	velocity = _limit_water(dash_dir * v, delta)
	_dash_trail(delta, freia)
	if not swimming:
		_play_anim(_anim("freia" if freia else "dash"))
	move_and_slide()
	if not is_dodging:
		_update_interact_target()
		_handle_actions(input_dir)
	return true

# Fração da velocidade do dash, t segundos depois da saída: cheia, e cai depressa até zero
static func dash_embalo(t: float) -> float:
	return pow(clampf(1.0 - (t - DASH_CHEIO) / FREIA_TIME, 0.0, 1.0), 3.0)

# Rastro do dash: poeira, riscos e silhueta (Efeitos escolhe pelo chão)
var _trail_t := 0.0
var _trail_n := 0
func _dash_trail(delta: float, freia := false) -> void:
	_trail_t -= delta
	if _trail_t > 0.0:
		return
	_trail_t = 0.022
	if freia:
		if dash_embalo(_dash_t) > 0.04:        # quase parado já não levanta poeira
			Efeitos.toca(self, "freia_trilha", {"dir": dash_dir, "no_ar": flies()})
		return
	_trail_n += 1
	Efeitos.toca(self, "dash_trilha", {"dir": dash_dir, "no_ar": flies()})
	if _trail_n % 2:                      # vultos mais espaçados que a poeira, para se ver cada um
		Efeitos.toca(self, "dash_vulto")

# Vira o sprite uma direção por vez (quadros de transição entre as 8 direções)
func _step_turn(delta: float) -> void:
	if _turn_target == "":
		return
	_turn_left -= delta
	if _turn_left > 0.0:
		return
	var names := SpriteLibrary.DIR_NAMES
	var i := names.find(direction)
	var diff := wrapi(names.find(_turn_target) - i, 0, 8)
	if i < 0 or diff == 0:
		direction = _turn_target
	else:
		direction = names[wrapi(i + (1 if diff <= 4 else -1), 0, 8)]
	if direction == _turn_target:
		_turn_target = ""
		_turn_left = 0.0
	else:
		_turn_left = TURN_STEP

# Direção para onde o golpe/feitiço vai: a pedida, mesmo no meio da virada
func _aim_dir() -> String:
	return _turn_target if _turn_target != "" else direction

# ─── Combate ──────────────────────────────────────────────────────────────────

var take_damage_filter: Callable      # menu de debug (modo deus): devolve false para ignorar

# empurra = força do golpe (-1 = golpe comum de quem bateu; 0 = não empurra)
func take_damage(damage: float, from_enemy: Node, empurra := -1.0, dir := Vector2.ZERO) -> void:
	if is_dead or is_dodging or (from_enemy and from_enemy.get("is_noc")):
		return
	if take_damage_filter.is_valid() and not take_damage_filter.call(damage):
		return
	damage = estados.apanha(damage)
	if not from_enemy is Enemy:      # o bicho já manda o golpe com o nível (peso_no_jogador)
		damage *= EnemyConfig.fator_nivel(from_enemy, self)
	if _guarda_left > 0.0:
		if _guarda_devolve > 0.0 and from_enemy and from_enemy.has_method("sofre"):
			from_enemy.sofre(damage * _guarda_devolve, self)
		damage *= _guarda_mult
	health -= EnemyConfig.teto(maxf(0.0, damage - stat_total("defense") / 10.0), health, max_health, from_enemy)
	health = maxf(0.0, health)
	health_changed.emit(health, max_health)
	$HitSound.play()
	Queda.pede(self, _chr.id)
	var golpe := {"alt": body_height * 0.55, "forca": Efeitos.peso(from_enemy)}
	if from_enemy is Node2D:
		golpe.dir = (from_enemy as Node2D).global_position.direction_to(global_position)

	Efeitos.toca(self, "morre" if health <= 0.0 else ("dano" if golpe.has("dir") else "dano_leve"), golpe)
	if health <= 0.0:
		algoz = {"algoz": from_enemy.enemy_type, "nivel_quem": from_enemy.nivel} if from_enemy is Enemy else {}
		die()
		return

	if from_enemy is Node2D:
		tranco(from_enemy, empurra, dir)

	is_noc = true
	if not estados.parado():
		_play_anim(_anim("hurt"), true)
	_flash()
	get_tree().call_group("hud", "show_damage_flash")

	await get_tree().create_timer(0.2).timeout
	is_noc = false

# O empurrão de um golpe (NavService.tranco) com o peso da espécie
func tranco(de: Node2D, empurra := -1.0, dir := Vector2.ZERO) -> void:
	NavService.tranco(self, nav_body.nav, dir if dir != Vector2.ZERO else de.global_position.direction_to(global_position),
		empurra if empurra >= 0.0 else EnemyConfig.forca(de), float(Aparencia.regras(species).get("peso", 1.0)), Vector2.ZERO, nav_body)

# Perde vida sem o tranco do golpe (queimando, sangrando)
func sofre(damage: float, _de: Node, _elemento := "") -> void:
	if is_dead or (take_damage_filter.is_valid() and not take_damage_filter.call(damage)):
		return
	health = maxf(0.0, health - damage)
	health_changed.emit(health, max_health)
	if health <= 0.0:
		Efeitos.toca(self, "morre", {"alt": body_height * 0.55})
		die()

func take_stamina(amount: float) -> void:
	stamina_percentage = maxf(0.0, stamina_percentage - amount)
	stamina_changed.emit(stamina_percentage)

func cure(amount) -> void:
	if health_potions <= 0 or health >= max_health:
		$ErrorSound.play()
		return

	health_potions -= 1
	_set_inventory_count(ItemConfig.ID.HEALTH_POTION, health_potions)
	potions_changed.emit(health_potions)
	action_used.emit("potion")
	is_noc = true
	$HealthSound.play()

	_play_anim(_anim("idle"))
	var effect = preload("res://scenes/effects/HealingEffect.tscn").instantiate()
	effect.position = body_center()
	get_parent().add_child(effect)

	await get_tree().create_timer(0.7).timeout
	is_noc = false
	health = max_health if amount is String and amount == "max" else minf(max_health, health + float(amount))
	health_changed.emit(health, max_health)

func die() -> void:
	is_dead = true
	estados.limpa()
	_dash_t = -1.0
	velocity = Vector2.ZERO
	_play_death()
	died.emit()
	if Rebirth.definitiva():      # no ??? ninguém volta: outra vida, no mesmo mundo
		DeathScreen.caiu(get_tree(), _caido)
		return
	get_tree().call_group("hud", "show_message", "Você morreu...", 2.5)

	await get_tree().create_timer(3.0).timeout
	if get_parent().has_method("larga_interior"):
		get_parent().larga_interior()
	position = spawn_position
	if is_instance_valid(_caido):
		_caido.queue_free()
	sprite.visible = true
	_shadow.visible = not flies()
	sprite.modulate = Color.WHITE
	sprite.rotation = 0.0
	_play_anim(_anim("idle"), true)
	health = max_health
	hungry_percentage = 100.0
	health_changed.emit(health, max_health)
	hunger_changed.emit(hungry_percentage)
	is_noc = false
	is_dead = false

# ─── Dash ─────────────────────────────────────────────────────────────────────

func _dodge(dir: Vector2) -> void:
	if dir == Vector2.ZERO or not can_dodge:
		return

	can_dodge = false
	is_dodging = true
	dash_dir = dir.normalized()
	_dash_t = 0.0
	_trail_t = 0.0
	_trail_n = 0
	Efeitos.toca(self, "dash_sai", {"dir": dash_dir, "no_ar": flies()})

	action_used.emit("dash")
	await get_tree().create_timer(DASH_TIME).timeout
	is_dodging = false
	dash_cooldown_left = DASH_COOLDOWN

	await get_tree().create_timer(DASH_COOLDOWN).timeout
	can_dodge = true

# ─── Fome ─────────────────────────────────────────────────────────────────────

func _on_hunger_tick() -> void:
	hungry_percentage = maxf(0.0, hungry_percentage - hunger_decay_rate)
	hunger_changed.emit(hungry_percentage)
	if hungry_percentage <= 0.0 and not is_dead:
		take_damage(5.0, null)

# Come a melhor comida que leva (ItemConfig "fome"); a crua só quando não há outra
func comida() -> int:
	var melhor := 0
	for id in ItemConfig.ITEMS:
		if ItemConfig.fome(id) > ItemConfig.fome(melhor) and _inventory_count(id) > 0:
			melhor = id
	return melhor

func come(escolhida: Variant = 0) -> void:   # 0 = a melhor comum; na mochila se escolhe qual
	var id: Variant = escolhida if ItemConfig.tipo(escolhida) != 0 else comida()
	if ItemConfig.tipo(id) == 0 or hungry_percentage >= 100.0 or is_dead:
		$ErrorSound.play()
		return
	remove_item(id, 1)
	hungry_percentage = minf(100.0, hungry_percentage + ItemConfig.fome(ItemConfig.tipo(id)))
	hunger_changed.emit(hungry_percentage)
	action_used.emit("food")
	PlayerLog.add("comeu", ItemConfig.registro(id))
	_play_sfx("collect", "res://audio/world/collectable_item.wav")
	get_tree().call_group("hud", "show_toast", "Comeu %s" % ItemConfig.item_name(id))

# ─── Ataques ──────────────────────────────────────────────────────────────────

# Magia: anão não usa; dragão e fada só o feitiço básico do elemento (botão X);
# os outros usam o feitiço escolhido na Mochila, do grimório
func can_cast() -> bool:
	return active_spell() != ""

func active_spell() -> String:
	match SpeciesConfig.magic(species):
		"": return ""
		"element": return SpellConfig.basic_for(element)
	return GameData.player_spell if SpellConfig.exists(GameData.player_spell) else ""

func _try_cast() -> void:
	if not can_cast():
		$ErrorSound.play()
		var msg := "%s não usa magia" % SpeciesConfig.display_name(species) if SpeciesConfig.magic(species) == "" \
			else "Nenhum feitiço escolhido (escolha na Mochila)"
		get_tree().call_group("hud", "show_toast", msg)
		return
	if stamina_percentage >= custo_magia():
		_start_charge()

# Nível do feitiço. Hoje: 1, ou 2 quando conjurado pelo cajado.
# TODO (TODO.md): todos os feitiços vão evoluir por nível próprio.
const SPELL_TIER_DAMAGE := {1: 1.0, 2: 1.5}

func spell_tier(with_staff: bool) -> int:
	return 2 if with_staff else 1

# ─── Mira com o mouse e feitiço carregado ─────────────────────────────────────
# Clique: ataque comum para onde o mouse está. Segurar a tecla do feitiço:
# carrega (a energia fica na mão, quadro CHARGE_HOLD_FRAME da conjuração);
# quanto mais carrega, mais forte, maior e mais longe. Soltar: a mão empurra
# (quadro CAST_RELEASE_FRAME) e o feitiço sai da mão na direção do mouse,
# explodindo no fim do alcance. Uma seta discreta mostra direção e explosão.
const CHARGE_TIME := 1.2                    # s até a carga cheia
const CHARGE_HOLD_FRAME := 5
const CAST_RELEASE_FRAME := 6
const CAST_FPS := 12.0
const SPELL_RANGE := Vector2(70.0, 230.0)   # alcance: sem carga -> carga cheia
const SPELL_BLAST := Vector2(10.0, 28.0)    # raio da explosão
const SPELL_POWER := Vector2(0.7, 1.8)      # multiplicador de dano
const SPELL_SIZE := Vector2(0.85, 1.45)     # tamanho da arte

var is_charging := false
var charge := 0.0
var _cast_action := "cast"
var _aim: SpellAim
var _bow_charge := false

func _show_aim(col: Color) -> void:
	if _aim == null:
		_aim = SpellAim.new()
		_aim.z_index = 1
		add_child(_aim)
	_aim.color = col
	_aim.visible = true
	_update_aim()

# Arco: mesma mecânica do feitiço, segurando o botão de ataque
func _start_bow_charge() -> void:
	is_attacking = true
	is_charging = true
	_bow_charge = true
	charge = 0.0
	take_stamina(_strike().cost)
	_cast_action = ItemConfig.WEAPON_KINDS["bow"].anim
	_face_now(_mouse_vec())
	_play_anim(_anim(_cast_action), true)
	_show_aim(Color(1.0, 0.95, 0.85))

func _mouse_vec() -> Vector2:
	var v := get_global_mouse_position() - (global_position - Vector2(0, body_height * 0.5))
	return v if v.length() > 2.0 else SpriteLibrary.dir_vector(direction)

# Vira na hora (sem os quadros de transição): ataque e mira
func _face_now(v: Vector2) -> void:
	direction = SpriteLibrary.dir_name(v)
	_turn_target = ""
	_turn_left = 0.0
	if absf(v.x) > 0.01:
		facing_h = "right" if v.x > 0 else "left"

func _spell_reach(k: float) -> float:
	var r = SpellConfig.info(active_spell()).get("reach", SPELL_RANGE)
	return lerpf(r.x, r.y, k)

func _start_charge() -> void:
	is_attacking = true
	is_charging = true
	charge = 0.0
	_paga_magia()
	_cast_action = "cast_staff" if strike_kind() == "staff" else "cast"
	_face_now(_mouse_vec())
	_play_anim(_anim(_cast_action), true)
	_show_aim(SpellConfig.info(active_spell()).color)
	_charge_glow(true)

func _update_aim() -> void:
	if _bow_charge:                       # flecha: sem explosão, só um alvo pequeno
		_aim.set_aim(_mouse_vec(), lerpf(ARROW_RANGE.x, ARROW_RANGE.y, charge), 4.0)
	else:
		var kind := str(SpellConfig.info(active_spell()).kind)
		_aim.set_aim(_mouse_vec(), _spell_reach(charge), lerpf(SPELL_BLAST.x, SPELL_BLAST.y, charge) if kind == "projectile" else 3.0)

func _update_charge(delta: float) -> void:
	charge = minf(1.0, charge + delta / (BOW_CHARGE_TIME if _bow_charge else CHARGE_TIME))
	var v := _mouse_vec()
	_face_now(v)
	var name := _anim(_cast_action)
	if String(sprite.animation) != name:      # virou: mesma conjuração na nova direção
		var f := sprite.frame
		sprite.play(name)
		sprite.frame = f
	_place_charge_glow()
	var hold := _bow_release_frame() - 1 if _bow_charge else CHARGE_HOLD_FRAME
	if sprite.frame >= hold:                  # segura a energia na mão / a corda puxada
		sprite.pause()
		sprite.frame = hold
	_update_aim()
	if _bow_charge:
		if not Input.is_action_pressed("sword_attack"):
			_release_arrow(v, charge)
	elif not Input.is_action_pressed("fireball"):
		_release_spell(v, charge)

# Sopro, raio e feixe: a carga é desenhada em código (cor do feitiço, sempre
# girando) no lugar do brilho do elemento do personagem (fx/cast_*)
var _charge_fx: SpellFx

func _charge_glow(on: bool) -> void:
	var info := SpellConfig.info(active_spell())
	var custom: bool = on and info.kind != "projectile"
	for c in sprite.get_children():
		if str(c.get_meta(SpriteLibrary.LAYER_META, "")).begins_with("fx/cast_"):
			c.modulate.a = 0.0 if custom else 1.0
	if _charge_fx:
		_charge_fx.queue_free()
		_charge_fx = null
	if custom:
		_charge_fx = SpellFx.new()
		_charge_fx.kind = "charge"
		_charge_fx.color = info.color
		add_child(_charge_fx)
		_place_charge_glow()

func _place_charge_glow() -> void:
	if _charge_fx == null:
		return
	var staff := strike_kind() == "staff"
	_charge_fx.position = _mouse_vec().normalized() * (13.0 if staff else 7.0)
	_charge_fx.height = body_height * 0.8 if staff else _chr.cast_height
	_charge_fx.strength = charge

func _release_spell(dir: Vector2, k: float) -> void:
	is_charging = false
	_charge_glow(false)
	if _aim:
		_aim.visible = false
	_cast_fireball(dir, k, false)

func _release_arrow(dir: Vector2, k: float) -> void:
	is_charging = false
	_bow_charge = false
	if _aim:
		_aim.visible = false
	_shoot_arrow(dir, k)

# Quadro em que a flecha sai (o anterior é a corda puxada)
func _bow_release_frame() -> int:
	return int(sprite.sprite_frames.get_meta(SpriteLibrary.HITS_META, {}).get(str(sprite.animation), BOW_RELEASE_FRAME))

# Atira a flecha já (sem puxar: k baixo); usado ao soltar o clique e pelos testes
func _shoot_arrow(dir: Vector2 = Vector2.ZERO, k: float = 0.3) -> void:
	is_attacking = true
	action_used.emit("sword")
	dir = (dir if dir != Vector2.ZERO else _dir_vector()).normalized()
	_face_now(dir)
	_play_anim(_anim(ItemConfig.WEAPON_KINDS["bow"].anim), true)
	sprite.frame = _bow_release_frame()
	var arrow := Fireball.new()
	arrow.art = "flecha"
	arrow.direction = SpriteLibrary.dir_name(dir)
	arrow.dir_vec = dir
	arrow.damage = stat_total("attack") * float(STRIKES["bow"].mult) * lerpf(ARROW_POWER.x, ARROW_POWER.y, k)
	arrow.speed = lerpf(ARROW_SPEED.x, ARROW_SPEED.y, k)
	arrow.max_dist = lerpf(ARROW_RANGE.x, ARROW_RANGE.y, k)
	arrow.size = ARROW_SIZE
	arrow.end_speed = ARROW_END_SPEED
	arrow.arc_k = 0.0
	arrow.launch_delay = 0.0
	arrow.caster = self
	arrow.position = position + dir * 10.0
	arrow.height = body_height * 0.55
	var hand := SpriteLibrary.hand_at(sprite.sprite_frames, "off", str(sprite.animation), sprite.frame)
	if not hand.is_empty():               # a arte sai da madeira do arco e entra na linha do tiro
		arrow.exit_from = Vector2(hand[0], hand[1] - BOW_ARROW_LINE) - dir * 10.0 + Vector2(0, arrow.height)
	get_parent().add_child(arrow)
	$SwordSound.pitch_scale = 2.0
	$SwordSound.play()
	Efeitos.toca(self, "atira_flecha", {"dir": dir, "alt": arrow.height})
	await get_tree().create_timer(0.25).timeout
	$SwordSound.pitch_scale = 1.0
	is_attacking = false

# Solta o feitiço já (sem carregar): usado ao soltar a tecla e pelos testes
func _cast_fireball(dir: Vector2 = Vector2.ZERO, k: float = 0.35, pay: bool = true) -> void:
	is_attacking = true
	if pay:
		_paga_magia()
	action_used.emit("fireball")
	if dir == Vector2.ZERO:
		dir = _dir_vector()
	dir = dir.normalized()
	_face_now(dir)
	# Com cajado, a magia sai da ponta dele e um nível acima
	var staff := strike_kind() == "staff"
	var tier := spell_tier(staff)
	_cast_action = "cast_staff" if staff else "cast"
	_play_anim(_anim(_cast_action), true)
	sprite.frame = CAST_RELEASE_FRAME          # a mão empurra: o feitiço sai daqui

	var spell := active_spell()
	var info: Dictionary = SpellConfig.info(spell)
	var dmg: float = (stat_total("attack") + stat_total("power")) * float(info.damage) * SPELL_TIER_DAMAGE[tier] \
		* lerpf(SPELL_POWER.x, SPELL_POWER.y, k)
	Efeitos.toca(self, "lanca_magia", {"em": global_position + dir * (15.0 if staff else 8.0), "dir": dir, "cor": info.color,
		"alt": body_height * (0.8 if staff else 0.5), "forca": lerpf(0.8, 1.5, k)})
	if info.kind != "projectile":         # sopro, descarga, feixe: efeito desenhado em código
		var fx := SpellFx.new()
		fx.kind = info.kind
		fx.color = info.color
		fx.caster = self
		fx.dir = dir
		fx.reach = _spell_reach(k)
		fx.damage = dmg
		fx.push = float(info.get("push", 0.0))
		fx.position = position + dir * (15.0 if staff else 8.0)
		fx.height = body_height * 0.8 if staff else _chr.cast_height
		get_parent().add_child(fx)
		await get_tree().create_timer((8 - CAST_RELEASE_FRAME) / CAST_FPS + 0.05).timeout
		is_attacking = false
		return
	var fb := Fireball.new()
	fb.art = str(info.art) + ("" if tier == 1 else "_%d" % tier)
	fb.dir_vec = dir
	fb.direction = SpriteLibrary.dir_name(dir)
	fb.damage = dmg
	fb.speed = float(info.speed) * (1.0 + 0.12 * (tier - 1)) * lerpf(1.0, 1.25, k)
	fb.max_dist = _spell_reach(k)
	fb.blast = lerpf(SPELL_BLAST.x, SPELL_BLAST.y, k)
	fb.size = lerpf(SPELL_SIZE.x, SPELL_SIZE.y, k)
	fb.caster = self
	fb.launch_delay = 0.0
	if staff:
		fb.position = position + dir * 15.0
		fb.height = body_height * 0.8
	else:
		fb.position = position + dir * 10.0
		fb.height = _chr.cast_height
	get_parent().add_child(fb)

	# termina os quadros da conjuração (empurrar e voltar)
	await get_tree().create_timer((8 - CAST_RELEASE_FRAME) / CAST_FPS + 0.05).timeout
	is_attacking = false

# Tipo de golpe: o da arma equipada; sem arma, soco (ou garras/magia nos místicos)
func strike_kind() -> String:
	var kind := ItemConfig.weapon_kind(equipped("weapon"))
	return kind if kind != "" else str(Aparencia.regras(species).get("golpe", ""))

func _strike() -> Dictionary:
	return STRIKES[strike_kind()]

# ─── Especial do povo (E) ─────────────────────────────────────────────────────
# O que cada um faz está em data/world/especiais.json (Especial)
const ESPECIAL_ACTION := "especial"
const ESPECIAL_BOTE := 0.08        # s em que o corpo avança, logo antes de acertar
var especial_left := 0.0           # s até poder usar de novo
var _impulso := Vector2.ZERO       # o corpo avança durante o golpe
var _guarda_left := 0.0            # recebe só _guarda_mult do dano
var _guarda_mult := 1.0
var _guarda_devolve := 0.0         # parte do golpe que volta em quem bateu
var _ligeiro_left := 0.0           # anda mais rápido por um tempo
var _ligeiro_mult := 1.0
var _magia_mult := 1.0             # preço do próximo feitiço

func custo_magia() -> float:
	return FIREBALL_COST * _magia_mult

func _paga_magia() -> void:
	take_stamina(custo_magia())
	_magia_mult = 1.0

func pode_especial() -> bool:
	return especial_left <= 0.0 and stamina_percentage >= float(Especial.dados().regra.custo)

func _try_especial() -> void:
	var e := Especial.de(species)
	if e.is_empty() or not pode_especial():
		$ErrorSound.play()
		if e.is_empty():
			get_tree().call_group("hud", "show_toast", "%s ainda não tem especial" % SpeciesConfig.display_name(species))
		return
	_especial(e, _mouse_vec().normalized())

func _especial(e: Dictionary, dir: Vector2) -> void:
	var regra: Dictionary = Especial.dados().regra
	is_attacking = true
	especial_left = float(regra.espera)
	take_stamina(float(regra.custo))
	action_used.emit("especial")
	_face_now(dir)
	var anim := _anim("especial")
	var bote := float(e.get("bote", ESPECIAL_BOTE))
	var ate_acertar := SpriteLibrary.hit_time(sprite.sprite_frames, anim)
	var resto := SpriteLibrary.duration(sprite.sprite_frames, anim) - ate_acertar
	_play_anim(anim, true)
	$SwordSound.pitch_scale = 0.9
	$SwordSound.play()
	if e.has("guarda"):
		_guarda_left = float(e.guarda.s)
		_guarda_mult = float(e.guarda.mult)
		_guarda_devolve = float(e.guarda.get("devolve", 0.0))
	await get_tree().create_timer(maxf(0.0, ate_acertar - bote)).timeout
	if _livre_no_golpe():
		if e.has("surge"):
			dir = _surge(e, dir)
		if e.has("isca"):
			EspecialIsca.deixa(self, float(e.isca))
			Efeitos.toca(self, str(e.efeito), _golpe(e, dir))
			_pegou(e, dir, Especial.bate(self, e, dir, stat_total("attack")))      # acerta ao sair, não onde cai
		_impulso = dir * float(e.get("avanca", 0.0)) / bote
		if e.has("salta"):
			_salta(float(e.salta), bote)
		if e.has("gira"):
			_gira(float(e.gira))
			resto = maxf(resto, float(e.gira))
	await get_tree().create_timer(bote).timeout
	_impulso = Vector2.ZERO
	if _livre_no_golpe():                        # preso ou morto no meio: não acerta
		if not e.has("isca"):
			Efeitos.toca(self, str(e.efeito), _golpe(e, dir))
			if e.has("tiro"):
				EspecialTiro.solta(self, e, dir, stat_total("attack"), body_height * 0.5, _pegou.bind(e, dir, 1))
			else:
				_pegou(e, dir, Especial.bate(self, e, dir, stat_total("attack")))
		if e.has("ligeiro"):
			_ligeiro_left = float(e.ligeiro.s) + resto
			_ligeiro_mult = float(e.ligeiro.mult)
		if e.has("segura"):
			await _segura(float(e.segura))
	await get_tree().create_timer(resto).timeout
	$SwordSound.pitch_scale = 1.0
	is_attacking = false

func _livre_no_golpe() -> bool:
	return not is_dead and is_attacking

func _golpe(e: Dictionary, dir: Vector2) -> Dictionary:
	var o := {"dir": dir, "alt": body_height * 0.5}
	if e.has("cor"):
		o.cor = ElementConfig.color(element) if e.cor == "elemento" else Color(e.cor)
	return o

# O golpe pegou n: o impacto de crítico e o que ele devolve a quem bateu
func _pegou(e: Dictionary, dir: Vector2, n: int) -> void:
	if n <= 0 or is_dead:
		return
	Efeitos.toca(self, "golpe_critico", {"dir": dir})
	_magia_mult = float(e.get("magia", _magia_mult))
	if e.has("cura"):
		var volta := stat_total("attack") * Especial.mult(self, e) * float(e.cura) * (float(e.noite) if Especial.noite() else 1.0)
		health = minf(max_health, health + volta)
		health_changed.emit(health, max_health)
		Efeitos.toca(self, "esp_cura", {"alt": body_height * 0.5})

# Some e aparece atrás do primeiro que estiver na frente, virado para ele
func _surge(e: Dictionary, dir: Vector2) -> Vector2:
	var perto := Especial.alvos(self, e, dir, float(e.surge))
	if perto.is_empty():
		return dir
	perto.sort_custom(func(a, b): return global_position.distance_squared_to(a.global_position) < global_position.distance_squared_to(b.global_position))
	var alvo: Node2D = perto[0]
	var nav := NavService.em(get_tree(), global_position)
	for lado in [dir, dir.orthogonal(), -dir.orthogonal()]:
		var p: Vector2 = alvo.global_position + lado * 20.0
		if test_move(Transform2D(0.0, p), Vector2.ZERO) or not _water_allowed(Water.depth_at(self, p)) \
				or (nav and nav.covers(p) and not nav.clear_line(alvo.global_position, p)):
			continue
		Efeitos.toca(self, "sombra_some", {"alt": body_height * 0.5})
		global_position = p
		Efeitos.toca(self, "sombra_some", {"alt": body_height * 0.2, "forca": 0.35})
		var novo := p.direction_to(alvo.global_position)
		_face_now(novo)
		_play_anim(_anim("especial"))
		return novo
	return dir

# O corpo sobe e desce durante o bote (a sombra fica no chão)
func _salta(px: float, s: float) -> void:
	var base := sprite.position.y
	create_tween().tween_method(func(k: float): sprite.position.y = base - roundf(sin(k * PI) * px), 0.0, 1.0, s)

# Fica na pose do golpe por s segundos
func _segura(s: float) -> void:
	var q := sprite.frame
	var falta := s
	while falta > 0.0 and _livre_no_golpe():
		if not is_noc:
			sprite.pause()
			sprite.frame = q
		await get_tree().process_frame
		falta -= get_process_delta_time()
	if _livre_no_golpe():
		sprite.play()
		Efeitos.toca(self, "rocha_solta", {"alt": body_height * 0.5})

# Uma volta completa, passando pelas 8 direções
func _gira(s: float) -> void:
	var i := SpriteLibrary.DIR_NAMES.find(direction)
	create_tween().tween_method(func(k: float):
		var d: String = SpriteLibrary.DIR_NAMES[(i + int(k)) % 8]
		if is_attacking and not is_dead and d != direction:
			direction = d
			_play_anim(_anim("especial")), 0.0, 8.0, s)

func _sword_attack(aim: Vector2 = Vector2.ZERO) -> void:
	var aim_dir: Vector2 = aim.normalized() if aim != Vector2.ZERO else _dir_vector()
	var kind := strike_kind()
	var s: Dictionary = STRIKES[kind]
	is_attacking = true
	take_stamina(s.cost)
	action_used.emit("sword")
	_play_anim(_anim(ItemConfig.attack_anim(equipped("weapon"))), true)
	var dmg: float = stat_total("attack") * float(s.mult)
	if kind == "bow":                 # clique rápido (ou testes): flecha sem puxar
		await _shoot_arrow(aim_dir)
		return
	$SwordSound.pitch_scale = {"": 1.6, "dagger": 1.3, "staff": 0.8}.get(kind, 1.0)
	$SwordSound.play()
	await sword.golpe(aim_dir, dmg, s.reach, s.delay)
	await get_tree().create_timer(0.2).timeout
	$SwordSound.pitch_scale = 1.0
	is_attacking = false

# ─── Trabalho: cortar árvore e plantar (só humanoides) ────────────────────────

# Espaço = interagir (registrado aqui para não mexer no project.godot)
# Teclas do jogo (definidas aqui; o project.godot fica como está):
# correr = Ctrl (toggle), dash = Shift, golpe = clique / Z / Q, magia = X, cura = C, comer = F, especial = E, pensamento = H
static func _set_keys(action: String, keys: Array) -> void:
	if not InputMap.has_action(action):
		InputMap.add_action(action)
	for ev in InputMap.action_get_events(action):
		if ev is InputEventKey:
			InputMap.action_erase_event(action, ev)
	for k in keys:
		var e := InputEventKey.new()
		e.physical_keycode = k
		InputMap.action_add_event(action, e)

static func _ensure_interact_action() -> void:
	_set_keys("run", [KEY_CTRL])
	_set_keys("dodge", [KEY_SHIFT])
	_set_keys("sword_attack", [KEY_Q, KEY_Z])
	_set_keys("use_potion", [KEY_C])
	_set_keys("comer", [KEY_F])
	_set_keys(ESPECIAL_ACTION, [KEY_E])
	_set_keys("pensamento", [KEY_H])
	# clique esquerdo = ataque comum (mira do mouse)
	if InputMap.has_action("sword_attack"):
		var has_click := InputMap.action_get_events("sword_attack").any(
			func(ev): return ev is InputEventMouseButton and ev.button_index == MOUSE_BUTTON_LEFT)
		if not has_click:
			var click := InputEventMouseButton.new()
			click.button_index = MOUSE_BUTTON_LEFT
			InputMap.action_add_event("sword_attack", click)
	if InputMap.has_action(INTERACT_ACTION):
		return
	InputMap.add_action(INTERACT_ACTION)
	var key := InputEventKey.new()
	key.physical_keycode = KEY_SPACE
	InputMap.action_add_event(INTERACT_ACTION, key)

func can_work() -> bool:
	return SpeciesConfig.can_equip(species)

# A árvore/canteiro mais perto ao alcance; a HUD mostra a dica
func _update_interact_target() -> void:
	var best: Node2D = null
	var best_d := INF
	var justice := get_tree().get_first_node_in_group("justice")
	if justice and justice.has_method("leader_interaction_target"):
		var leader: Node2D = justice.leader_interaction_target()
		if leader:
			best = leader
			best_d = position.distance_squared_to(leader.position)
	# conversando, nada mais está ao alcance
	var conversa := get_tree().get_nodes_in_group("dialogue_box").any(func(d): return d.is_open())
	for n in [] if conversa else get_tree().get_nodes_in_group("interactables"):
		var node := n as Node2D
		if node == null or not node.can_interact(self):
			continue
		var d := global_position.distance_squared_to(node.global_position)
		if node.has_method("blocked") and node.blocked():
			d += 1e9                      # trancado só ganha se não houver outra ação
		if d < best_d:
			best_d = d
			best = node
	interact_target = best
	var label: String = best.interact_label() if best else ""
	if label != _interact_label:
		_interact_label = label
		interact_target_changed.emit(label)

func _face(target: Vector2) -> void:
	var v := target - position
	if v.length() > 1.0:
		_face_now(v)

func _refuse_work(what: String) -> bool:
	if can_work():
		return false
	$ErrorSound.play()
	get_tree().call_group("hud", "show_toast", "%s não sabe %s" % [SpeciesConfig.display_name(species, stage), what])
	return true

func chop(tree: Node2D) -> void:
	if is_attacking or is_dead or _refuse_work("cortar árvores"):
		return
	is_attacking = true
	_face(tree.position)
	_play_anim(_anim("chop"), true)
	await get_tree().create_timer(CHOP_IMPACT).timeout
	if is_instance_valid(tree):
		tree.chop_hit(self)
	await get_tree().create_timer(CHOP_TIME - CHOP_IMPACT).timeout
	is_attacking = false

func plant(plot: Node2D) -> void:
	if is_attacking or is_dead or _refuse_work("plantar"):
		return
	is_attacking = true
	_face(plot.position)
	var harvesting: bool = plot.grow == 2
	_play_anim(_anim("harvest" if harvesting else "plant"), true)
	await get_tree().create_timer(PLANT_TIME).timeout
	if is_instance_valid(plot):
		plot.work_done(self)
		Efeitos.toca(plot, "colhe" if harvesting else "planta")
		if harvesting:
			_play_sfx("collect", "res://audio/world/collectable_item.wav")
	is_attacking = false

# Pensamento em voz alta (balão do jogador): "Parece que tem uma luz vindo daqui"
var _think_bubble: SpeechBubble
func think(text: String) -> void:
	if text == "":
		return
	if _think_bubble == null or not is_instance_valid(_think_bubble):
		_think_bubble = SpeechBubble.new()
		_think_bubble.bg = Color(0.06, 0.09, 0.13, 0.86)
		_think_bubble.border = Color(0.55, 0.75, 0.95, 0.55)
		add_child(_think_bubble)
	_think_bubble.say(text, SpeechBubble.read_time(text))
	PlayerLog.add("thought", {"text": text})

# Ação genérica (interagir de missão: fechar, subir, cavar...): toca a animação
# pedida (fica parado se a folha não tiver; plantar é só em plant()) e chama target.work_done(self)
func perform(target: Node2D, anim: String, secs: float = 0.8) -> void:
	if is_attacking or is_dead:
		return
	is_attacking = true
	_face(target.position)
	var a := _anim(anim)
	if sprite.sprite_frames == null or not sprite.sprite_frames.has_animation(a):
		a = _anim("idle")
	_play_anim(a, true)
	await get_tree().create_timer(maxf(secs, 0.1)).timeout
	if is_instance_valid(target):
		target.work_done(self)
	is_attacking = false

# Canalizar o Éter numa coisa (interação com "eter": nome): quem responde é o nó do grupo
# "eter_<nome>" (eter_ponto: para onde olhar; eter_fecha: o que acontece quando a luz sai)
func canaliza(target: Node2D, alvo: String, secs: float) -> void:
	if is_attacking or is_dead:
		return
	is_attacking = true
	var n: Node = null            # o mais perto do ponto (há mais de uma porta e de uma laje no mundo)
	for o in get_tree().get_nodes_in_group("eter_" + alvo):
		if n == null or o.eter_ponto().distance_squared_to(target.global_position) < n.eter_ponto().distance_squared_to(target.global_position):
			n = o
	_face_now((n.eter_ponto() if n else target.global_position) - global_position)
	var luz := EterMao.new()
	if n:
		luz.sai.connect(n.eter_fecha)
	var espera := get_tree().create_timer(maxf(secs, 0.1))
	luz.comeca(sprite, _anim("cast"))
	await luz.fim
	if espera.time_left > 0.0:
		await espera.timeout
	if is_instance_valid(target):
		target.work_done(self)
	is_attacking = false

func _play_sfx(key: String, path: String, pitch: float = 1.0) -> void:
	if not _sfx.has(key):
		if not ResourceLoader.exists(path):
			return
		var p := AudioStreamPlayer.new()
		p.stream = load(path)
		p.bus = &"SFX" if AudioServer.get_bus_index(&"SFX") >= 0 else &"Master"
		add_child(p)
		_sfx[key] = p
	_sfx[key].pitch_scale = pitch
	_sfx[key].play()

# ─── Nível e evolução ─────────────────────────────────────────────────────────

func xp_needed() -> int:
	return GameData.xp_to_next(level)

func gain_xp(amount: int) -> void:
	xp += amount
	while xp >= xp_needed() and level < int(EnemyConfig.regra_nivel().max):
		xp -= xp_needed()
		level += 1
		max_health += 5.0
		health = max_health
		health_changed.emit(health, max_health)
		get_tree().call_group("hud", "show_toast", "Nível %d!" % level)
		Efeitos.toca(self, "sobe_nivel")
		get_tree().call_group("enemies", "pinta_nivel")
	GameData.player_level = level
	GameData.player_xp = xp
	xp_changed.emit(xp, xp_needed(), level)
	var st := SpeciesConfig.estagio(species, level, stage)
	if st != stage:
		evolve(st)

func evolve(new_stage: int) -> void:
	estados.limpa()
	var gained := new_stage - stage
	stage = new_stage
	max_health += float(SpeciesConfig.STAGE_BONUS.max_health) * gained
	health = max_health
	health_changed.emit(health, max_health)
	_setup_sprite()
	_flash_color(Color(2.2, 2.2, 1.6))
	get_tree().call_group("hud", "show_message", "Você evoluiu: %s!" % SpeciesConfig.display_name(species, stage), 2.5)
	evolved.emit(stage)
	equipment_changed.emit()     # a HUD atualiza o retrato

# ─── Inventário ───────────────────────────────────────────────────────────────

# Só aquela chave: o número sozinho é a comum. É o que usam vender, comer e gastar
# sem pergunta: variação especial só sai se o jogador a escolher
func item_count(item_id: Variant) -> int:
	return _inventory_count(item_id)

# Qualquer variação do item (há o bastante para entregar?)
func item_total(item_id: Variant) -> int:
	return ItemConfig.chaves(item_id).reduce(func(n, k): return n + _inventory_count(k), 0)

# Destes, o primeiro que ele tem na comum; senão, o primeiro que tem em especial (0 = nenhum)
func primeiro_que_tem(ids: Array) -> int:
	for conta in [item_count, item_total]:
		for id in ids:
			if conta.call(int(id)) > 0:
				return int(id)
	return 0

var _escolhido := {}   # tipo -> {chave: quantos}: o marcado na telinha (EscolhaItens)

# Faz a entrega com o que o jogador escolheu: remove_item gasta essas chaves
func entrega(plano: Dictionary, faz: Callable) -> Variant:
	_escolhido = plano.duplicate()
	var res = faz.call()
	_escolhido = {}
	return res

# Entrega/consome itens da mochila (ex.: pedido de um NPC). false = não tem o bastante.
# Gasta a própria chave; especial no lugar da comum, só a marcada em entrega()
func remove_item(item_id: Variant, quantity: int = 1) -> bool:
	var escolhas: Dictionary = _escolhido.get(item_id, {})
	var de: Dictionary = escolhas if not escolhas.is_empty() else {item_id: quantity}
	for k in de:
		if _inventory_count(k) < int(de[k]):
			return false
	_escolhido.erase(item_id)
	for k in de:
		_set_inventory_count(k, _inventory_count(k) - int(de[k]))
		_conta_pocoes(k)
		if not escolhas.is_empty():
			PlayerLog.add("entregou", ItemConfig.registro(k), int(de[k]))
	return true

func collect_item(item_id: Variant, quantity: int = 1) -> void:
	_set_inventory_count(item_id, _inventory_count(item_id) + quantity)
	_conta_pocoes(item_id)
	item_collected.emit(item_id, quantity)
	# equipamento novo vai direto para o corpo se o espaço estiver livre
	var tipo := ItemConfig.tipo(item_id)
	if ItemConfig.can_equip(tipo, species) and equipped(ItemConfig.slot_of(tipo)) == 0:
		equip_item(item_id)
		get_tree().call_group("hud", "show_toast", "%s equipado (I: mochila)" % ItemConfig.item_name(item_id))

func _conta_pocoes(item_id: Variant) -> void:
	if is_same(item_id, int(ItemConfig.ID.HEALTH_POTION)):
		health_potions = _inventory_count(item_id)
		potions_changed.emit(health_potions)

# O inventário vem do servidor em JSON, então as chaves podem ser texto
func _inventory_count(item_id: Variant) -> int:
	return int(inventory.get(item_id, inventory.get(str(item_id), 0)))

func _set_inventory_count(item_id: Variant, count: int) -> void:
	inventory.erase(str(item_id))
	inventory[item_id] = count

# ─── Util ─────────────────────────────────────────────────────────────────────

func _dir_vector() -> Vector2:
	return SpriteLibrary.dir_vector(_aim_dir())

# Nome da animação para a ação na direção atual (com fallbacks da SpriteLibrary)
func _anim(action: String) -> String:
	return SpriteLibrary.resolve(sprite.sprite_frames, action, direction, facing_h)

# A folha tem essa ação? (só o humano tem correr/dash por enquanto)
func _has_action(action: String) -> bool:
	return sprite.sprite_frames != null and sprite.sprite_frames.has_animation(action + "_down")

func _play_anim(anim: String, restart: bool = false) -> void:
	if sprite.sprite_frames == null or not sprite.sprite_frames.has_animation(anim):
		return
	if restart or sprite.animation != anim or not sprite.is_playing():
		# mesma ação em outra direção (virando): continua do mesmo quadro
		var keep := not restart and sprite.is_playing() and _same_cycle(_action_of(sprite.animation), _action_of(anim)) \
				and sprite.sprite_frames.get_frame_count(sprite.animation) == sprite.sprite_frames.get_frame_count(anim)
		var f := sprite.frame
		var fp := sprite.frame_progress
		sprite.play(anim)
		if restart:
			sprite.frame = 0
		elif keep:
			sprite.set_frame_and_progress(f, fp)

# Andar e correr têm o mesmo ciclo de passos: trocar um pelo outro continua a passada
func _same_cycle(a: String, b: String) -> bool:
	return a == b or (a in ["walk", "run"] and b in ["walk", "run"])

func _action_of(anim: String) -> String:
	for d in ["down_right", "down_left", "up_right", "up_left", "right", "left", "down", "up"]:
		if anim.ends_with("_" + d):
			return anim.substr(0, anim.length() - d.length() - 1)
	return anim

# Pisca em vermelho — funciona mesmo sem animação de dano
func _flash() -> void:
	_flash_color(Color(1.8, 0.5, 0.5))

func _flash_color(c: Color) -> void:
	sprite.modulate = c
	create_tween().tween_property(sprite, "modulate", Color.WHITE, 0.25)

func _play_death() -> void:
	for r in [_ripple_back, _ripple_front]:
		r.line = 0.0
	_caido = Queda.cai(self, _chr.id, direction)
	if sprite.sprite_frames.has_animation("death"):
		sprite.play("death")
		return
	# Sem animação de morte: cai de lado e escurece
	_play_anim(_anim("hurt"), true)
	var tw := create_tween().set_parallel()
	tw.tween_property(sprite, "rotation", deg_to_rad(90.0 if facing_h == "left" else -90.0), 0.35)
	tw.tween_property(sprite, "modulate", Color(0.6, 0.4, 0.4, 0.8), 0.35)
