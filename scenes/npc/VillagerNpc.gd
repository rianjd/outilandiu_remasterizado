extends Node2D
class_name VillagerNpc
# NPC único da vila (sistema vivo, piloto): corpo do SpriteLibrary (mesmas
# folhas do jogador), rotina por hora (NpcRoutine + places do NpcDef), anda
# por caminho (NavService) e conversa (DialogueBox, via NpcManager).
#
# Sem física: anda pelo caminho do A* (que já desvia de casas e água) e não
# empurra ninguém. Para quando o jogador chega perto e olha para ele.

const SPEED := 34.0 * MoveConfig.SCALE
const TALK_RANGE := 30.0          # interação (tecla de interagir)
const ATTEND_RANGE := 72.0        # idem, com quem está atendendo: o balcão fica no meio
const NAME_RANGE := 80.0          # mostra o nome
const BARK_RANGE := 60.0          # fala solta ao passar
const BARK_COOLDOWN := 75.0
const BLOCK_CHECK := 0.2          # de quanto em quanto tempo (s) confere o bloco da rotina
const STOP_RANGE := 26.0          # jogador colado: para e olha
const AVOID_HOME_RANGE := 560.0   # tela lotada: até esta distância de casa, volta
const AVOID_FLEE_STEP := 160.0    # tela lotada: passo para longe da tela
# combate
const MAX_HP := 30.0
const GUARD_HP := 70.0
const GUARD_DAMAGE := 9.0
const GUARD_SPEED := 100.0 * MoveConfig.SCALE
const GUARD_SIGHT := 210.0        # guarda vê monstro a esta distância
const GUARD_LEASH := 420.0        # não persegue além disto do ponto onde estava
const GUARD_REACH := 24.0
const GUARD_COOLDOWN := 1.1
const FLEE_RANGE := 110.0         # civil foge de monstro a esta distância
const FLEE_SPEED := 64.0 * MoveConfig.SCALE

var def: NpcDef
var state: NpcState
var manager: NpcManager
var nav: NavService:              # grade global de caminhos (a mesma dos inimigos)
	set(v):
		nav = v
		if v:
			v.register(mover)            # entra na multidão junto com a grade
var element := "fogo"             # elemento da vila (corpo de dragão/fada/mago)
var body_id := ""                 # folha do corpo resolvida (dude, anao, mage_1, dragon_1_fogo...)
var _sentado := false             # visita sentada no chão (NpcDef.folha_assento)
var outfit := ""                  # roupa opcional (sorteada pelo id do NPC)

var sprite: AnimatedSprite2D
var work_prop: NpcWorkProp      # vara, feixe, peixe na mão (trabalho da rotina)
var _work_plot: FarmPlot        # canteiro que muda quando a animação de trabalho acabar
var _name_label: Label
var bubble: SpeechBubble
var _bark_left := 0.0

var direction := "down"
var facing_h := "right"
var block: Dictionary = {}
var _block_id := ""
var _block_left := 0.0            # até conferir de novo se a rotina mudou de bloco
# Como anda: o NavAgent (mesma regra de todos os corpos: caminho pela grade
# global, trechos que não se cruzam, passo que não entra em ninguém)
var mover := NavAgent.new()
var _path: PackedVector2Array:
	get: return mover.path
	set(v): mover.path = v
var _goal: Vector2:
	get: return mover.goal
	set(v): mover.goal = v
var _stepping_aside: bool:
	get: return mover.stepping_aside
	set(v): mover.stepping_aside = v
var _wait_left: float:
	get: return mover.wait_left
	set(v): mover.wait_left = v
var _act_left := 0.0              # segundos fazendo a ação no lugar
var _action := ""
var _point_i := 0
var inside := false               # em casa (dormindo): some do mapa
var last_line := ""             # última fala dele na conversa (DialogueBox)
var talking := false
var avoid_screen := false         # tela no teto: não entra, recua ou volta para casa
var _avoid_home := false
var _avoid_chosen := false

var fight_target: Node2D          # guarda: monstro ou jogador agressor
var escort_to := Vector2.INF      # guarda escoltando o jogador rendido até o líder
var _escort_wait := 0.0
var _fight_home := Vector2.ZERO
var _hit_cd := 0.0
var _scan_left := 0.0
var _flee_left := 0.0
var _hurt_left := 0.0
var estados := Estados.new(self)   # atordoado, sangrando... (Especial)
# Especial do povo dele, em briga (EspecialNpc)
var especie := "dude"
var no_especial := false          # no meio do golpe: não anda nem bate
var especial_prepara := false     # ainda no aviso: apanhar interrompe
var especial_vez := 0             # qual golpe é este (o anterior, cortado, não continua)
var especial_left := 0.0          # s até poder de novo
var guarda := {}                  # {ate (ms), mult, devolve}: apanha menos enquanto dura
var hurtbox: Area2D
var notice := 0.0                 # desconfiado: tempo vendo o jogador (NpcManager._update_wary)
var _blink_left := 0.0            # "onde está?": nome pisca

# saiu da cena (morreu, entrou em casa, longe): sai da lista do gerente na hora,
# para ninguém ler um NPC já liberado
func _exit_tree() -> void:
	if mover.nav:
		mover.nav.unregister(mover)
	if manager and is_instance_valid(manager):
		if manager.npcs.get(def.id) == self:
			manager.npcs.erase(def.id)
		if manager.focus == self:
			manager.focus = null

func _init() -> void:
	mover.goal = Vector2.ZERO
	mover.body = self

func _ready() -> void:
	mover.radius = NpcManager.NPC_RADIUS
	_make_hurtbox()
	_make_feet()
	add_to_group("interactables")
	add_to_group("npcs")
	_build_body()
	var altura := maxf(_body_height(), SpriteLibrary.load_character(body_id).body_height)   # nome e balão acima do chifre
	_name_label = _make_label(def.display_name, Color(1.0, 0.93, 0.72), 9)
	_name_label.position = Vector2(-60, -altura - 14)
	_name_label.visible = false
	bubble = SpeechBubble.new()
	bubble.head = altura
	add_child(bubble)
	_bark_left = randf_range(5.0, 20.0)

func _body_height() -> float:
	return 30.0

# Folhas que desenham o NPC: {body, body_id, outfit, layers, look}. "body" do json é a
# espécie do SpriteLibrary (dude, anao, mage, fairy, dragon); quem tem estágio ou
# elemento usa a folha do 1º estágio no elemento da vila.
static func look_of(d: NpcDef, elem: String) -> Dictionary:
	var body := str(d.look.get("body", "dude"))
	var app := SpeciesConfig.npc_appearance(body, d.sex, d.look, d.id, d.mora_com, d.parentes)   # fixo por NPC
	var equip := ItemConfig.cabe(d.look.get("equip", {}), body)
	var bid := SpeciesConfig.body_id(body, 1, elem, app.outfit, equip)
	if not SpriteLibrary.exists(bid):
		bid = body
	if not SpriteLibrary.exists(bid):
		bid = SpriteLibrary.FALLBACK_ID
		body = SpriteLibrary.FALLBACK_ID
	# NPC não conjura nem corta árvore: sem brilho de magia nem machado de lenhador
	var layers := SpeciesConfig.layer_ids(body, 1, elem, equip, app.outfit, app.look).filter(
		func(l): return not str(l).begins_with("fx/") and not str(l).begins_with("equip/machado_lenhador"))
	# "pecas": roupa só dele, que não é item (images/sprites/equip/<peça>_<corpo>)
	for p in d.look.get("pecas", []):
		if SpriteLibrary.exists("equip/%s_%s" % [p, body]):
			layers.append("equip/%s_%s" % [p, body])
	return {"body": body, "body_id": bid, "outfit": app.outfit, "layers": layers, "look": app.look}

func _build_body() -> void:
	sprite = AnimatedSprite2D.new()
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	add_child(sprite)
	var look := look_of(def, element)
	var body: String = look.body
	especie = body
	outfit = look.outfit
	body_id = look.body_id      # em pé: é o corpo que cai
	_sentado = def.folha_assento != "" and SpriteLibrary.exists(def.folha_assento)
	var chr := SpriteLibrary.load_character(def.folha_assento if _sentado else body_id)
	sprite.sprite_frames = chr.frames
	sprite.offset = chr.offset
	sprite.scale = chr.scale
	if body != "fairy":       # a fada já traz a sombra desenhada
		GroundShadow.attach(self, sprite, SpeciesConfig.footprint(body).x)
	var cores := []
	if not _sentado:
		SpriteLibrary.set_layers(sprite, look.layers)
		Aparencia.pinta(sprite, body, look.look)
		cores = Aparencia.tabela(body, look.look)
	# olho fechado de quem dorme, por cima do corpo e por baixo do cabelo
	_lids = Node2D.new()
	_lids.visible = false
	_lids.draw.connect(func():
		for p in chr.lids:
			_lids.draw_rect(Rect2(p[0], p[1], 1, 1), Aparencia.troca(Color(p[2]), cores)))
	sprite.add_child(_lids)
	sprite.move_child(_lids, 0)
	work_prop = NpcWorkProp.new()
	work_prop.name = "WorkProp"
	work_prop.body = sprite
	work_prop.hands = chr.hands
	work_prop.res = chr.res
	work_prop.play = _play
	add_child(work_prop)
	sprite.animation_finished.connect(_on_work_anim_done)
	_play("idle")

func _make_label(text: String, color: Color, size: int) -> Label:
	var l := Label.new()
	l.text = text
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.size = Vector2(120, 0)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_outline_color", Color(0.08, 0.06, 0.05))
	l.add_theme_constant_override("outline_size", 4)
	l.z_index = 60
	add_child(l)
	return l

# ─── Rotina ──────────────────────────────────────────────────────────────────

# Põe o NPC direto onde ele estaria agora (ao entrar na área, depois de carregar)
func place_for_hour(hour: float) -> void:
	mover.stop()                     # larga a viagem de antes: ela saía daqui andando pelo caminho velho
	block = manager.block_for(def, hour)
	_block_id = _block_key(block)
	inside = NpcRoutine.inside_for(def, block)
	var pts := _points(block)
	_point_i = def.ponto(pts.size()) if pts.size() > 0 else 0   # = NpcManager.virtual_pos
	if pts.size() > 0:
		position = nav.landing(pts[_point_i], mover) if nav and not _no_balcao() else pts[_point_i]
	_arrive()
	_apply_inside()


# Nasce fora da tela e entra andando até o ponto da rotina (sem pop na tela)
func approach_from(from: Vector2, target: Vector2) -> bool:
	if nav == null:
		return false
	var path := nav.path(from, target)
	if path.is_empty():
		return false
	position = from
	_goal = target
	_path = path
	_act_left = 0.0
	_crowd_tries = 0
	_play("walk")
	return true

func _block_key(b: Dictionary) -> String:
	return "%s@%s" % [b.get("id", ""), b.get("from", "")]

func _points(b: Dictionary) -> Array:
	if b.has("points"):
		return b.points
	var loc := str(b.get("location", "village"))
	var pts: Array = def.places.get(loc, [])
	if pts.is_empty():
		pts = def.places.get("village", def.places.get("home", []))
	if exact_place(def, loc):
		return pts
	# cada NPC fica num canto próprio em volta do ponto (vários dividem a praça)
	var j := _jitter()
	return pts.map(func(p): return p + j)

# lugares com pontos calculados (porta de casa, canteiro, beira d'água): sem desvio
const EXACT_LOCS := ["home", "farm", "river"]

static func exact_place(d: NpcDef, loc: String) -> bool:
	return loc in EXACT_LOCS or loc == d.work_loc

func _jitter() -> Vector2:
	return jitter_of(def.id)

static func jitter_of(id: String) -> Vector2:
	var h := absi(hash(id))
	return Vector2(float(h % 129) - 64.0, float((h / 129) % 81) - 40.0)

# lavrador no canteiro: planta na terra arada, colhe o trigo maduro. O canteiro
# muda no FIM da animação (_on_work_anim_done), como o do jogador.
func _tend_plot() -> void:
	_work_plot = null
	var best: Node2D = null
	var bd := 24.0
	for p in get_tree().get_nodes_in_group("farm_tiles"):
		var d: float = p.global_position.distance_to(global_position)
		if d < bd:
			bd = d
			best = p
	if best == null:
		return
	if best.grow == 0 and _action != "farm_harvest":
		_action = "farm_plant"
		_work_plot = best
	elif best.grow == 2:
		_action = "farm_harvest"
		_work_plot = best

func _on_work_anim_done() -> void:
	if _work_plot == null or not is_instance_valid(_work_plot):
		return
	var plot: FarmPlot = _work_plot
	_work_plot = null
	if plot.npc_work(self, _action):
		work_prop.carry(NpcWorkProp.carry_texture(CARRY_OF.get(_action, "")))

# o que o NPC leva na mão depois do trabalho (até mudar de bloco da rotina)
const CARRY_OF := {"farm_harvest": "feixe_trigo"}

# Água mais perto em volta (pescador no rio): 8 direções, do perto para o longe;
# devolve o ponto da boia (global) ou INF se não há água ao alcance
const FISH_REACH := [12.0, 20.0, 28.0, 36.0, 44.0]
func _water_near() -> Vector2:
	for r: float in FISH_REACH:
		for i in 8:
			var p: Vector2 = global_position + Vector2.RIGHT.rotated(i * PI / 4.0) * r
			if Water.depth_at(self, p) < 0.0:
				return p + Vector2.RIGHT.rotated(i * PI / 4.0) * 4.0
	return Vector2.INF

var _in_building := ""   # construção onde entrou (sai pela porta dela)

func _apply_inside() -> void:
	visible = not inside
	# dentro de uma construção: o estado guarda qual (a cena do interior lerá)
	if state:
		if inside:
			_in_building = NpcRoutine.building_for(def, block)
		state.location = ("building:" + _in_building) if inside and _in_building != "" else ""
	if inside:
		_path = PackedVector2Array()

func _process(delta: float) -> void:
	if def == null or manager == null or _door_busy:
		return
	mover.id = def.id
	mover.solid = not inside
	mover.yields = not talking and fight_target == null and not _no_balcao()
	mover.ignore = fight_target if is_instance_valid(fight_target) else null
	if room:
		_room_process(delta)
		return
	var escoltando := escort_to != Vector2.INF and not inside and state.alive
	_block_left -= delta
	if _block_left <= 0.0 and not escoltando:      # a rotina espera: trocaria o caminho da escolta
		_block_left = BLOCK_CHECK + float(def.id.hash() % 8) * 0.0125      # cada um num quadro: block_for é cara
		var b: Dictionary = manager.block_for(def, manager.hour())
		if _block_key(b) != _block_id:
			_change_block(b)
	_update_player_proximity(delta)
	if escoltando:
		_escort_step(delta)
		return
	if inside or not state.alive:
		return
	_unstack(delta)
	_hit_cd -= delta
	_hurt_left -= delta
	especial_left -= delta
	if estados.passa(delta):
		para_especial()
		return
	if no_especial or _hurt_left > 0.0:
		return
	if _combat_step(delta):
		return
	if talking:
		return
	if avoid_screen:
		_avoid_step(delta)
		return
	# jogador colado: quem está parado olha para ele; quem anda desvia e segue
	if _player_close() and _path.is_empty():
		_face(manager.player.global_position)
		_play("idle")
		return
	if not _path.is_empty():
		_walk(delta)
		return
	if _goal != Vector2.ZERO and position.distance_to(_goal) > 6.0:
		_go_to(_goal)
		return
	_act_left -= delta
	if _act_left <= 0.0:
		_next_point()

func _change_block(b: Dictionary) -> void:
	var was_inside := inside
	if work_prop:
		work_prop.carry(null)    # entregou o que carregava (feixe, peixe)
	block = b
	_block_id = _block_key(b)
	var goes_inside := NpcRoutine.inside_for(def, b)
	# sai se o bloco novo é fora, ou dentro de OUTRA construção (casa → loja)
	if was_inside and (not goes_inside or NpcRoutine.building_for(def, b) != _in_building):
		# sai pela porta da construção onde estava (casa ou loja)
		inside = false
		var door := manager.door_of(_in_building) if _in_building != "" else Vector2.INF
		if door == Vector2.INF:
			var home: Array = def.places.get("home", [])
			door = home[0] if not home.is_empty() else position
		position = nav.nearest_free(door) if nav else door
		_apply_inside()
		_come_out()
	_point_i = 0
	var pts := _points(b)
	if pts.size() > 0:
		_go_to(pts[0])

func _next_point() -> void:
	var pts := _points(block)
	if NpcRoutine.inside_for(def, block):
		_go_inside()
		return
	if pts.size() > 1:
		_point_i = (_point_i + 1) % pts.size()
	var target: Vector2 = pts[_point_i] if pts.size() > 0 else position
	if pts.size() <= 1 and not def.stall and not bool(block.get("parado", false)):      # na barraca, fica atrás do balcão
		# um ponto só: dá uma volta curta em volta dele
		target += Vector2(randf_range(-20, 20), randf_range(-12, 12))
	_go_to(target)

func _go_to(target: Vector2) -> void:
	_stepping_aside = false
	_wait_left = 0.0
	_heading = Vector2.ZERO   # viagem nova: vira para ela na hora
	_turn_left = 0.0
	_stall = 0.0
	_goal = target
	_path = nav.path(position, target) if nav else PackedVector2Array([target])
	if _path.is_empty():
		# sem caminho (a grade ainda montando): fica onde está fazendo a ação
		_goal = position
		_arrive()

func _walk(delta: float) -> void:
	var st := _walk_status(delta, SPEED, "walk")
	if st == NavAgent.ARRIVED or st == NavAgent.GAVE_UP:
		_arrive()

# Um quadro pelo caminho (rotina, escolta, fuga, perseguição: o mesmo passo)
func _walk_status(delta: float, speed: float, anim: String) -> int:
	if _path.is_empty():
		return NavAgent.ARRIVED
	if estados.passo() <= 0.0:
		_play("idle")
		return NavAgent.WAITING
	var before := position
	var v := _path[0] - position
	var st := mover.follow(delta, speed * estados.passo())
	if st == NavAgent.WAITING:
		_play("idle")
		return st
	if st == NavAgent.MOVED or st == NavAgent.BLOCKED:
		_face_motion(position - before, v, delta)
	if st == NavAgent.MOVED:
		_stall = 0.0
		_play(anim)
	elif st == NavAgent.BLOCKED:
		_stall += delta
		if _stall >= STALL_IDLE:
			_play("idle")
	return st

# ─── Andar em grupo: NavAgent (regra única de todos os corpos) ────────────────

func is_standing() -> bool:
	return mover.standing()

func ahead_points(dist := NavAgent.PLAN_AHEAD) -> PackedVector2Array:
	return mover.ahead_points(dist)

func make_way(from_dir: Vector2) -> void:
	mover.make_way(from_dir)

# Atendendo na barraca: quem passa é que desvia, ele não larga o balcão
func _no_balcao() -> bool:
	return def.stall and str(block.get("location", "")) == def.work_loc

var _crowd_tries := 0

func _arrive() -> void:
	if _stepping_aside:
		_stepping_aside = false
		_goal = position
		_play("idle")
		return
	if room:
		_room_arrive()
		return
	if avoid_screen:
		if _avoid_home:
			_enter_home()
		else:
			_goal = position
			_avoid_chosen = false
		return
	# alguém já está parado aqui: procura um lugar livre ao lado
	if _crowd_tries < 4 and not _no_balcao() and manager and mover.nav and not mover.nav.near(position, 0.0, mover).is_empty() and not NpcRoutine.inside_for(def, block):
		_crowd_tries += 1
		var t := position + Vector2(randf_range(-28, 28), randf_range(-18, 18))
		_go_to(nav.nearest_free(t) if nav else t)
		if not _path.is_empty():
			return
	_crowd_tries = 0
	mover._detours = 0
	_goal = position
	var acts: Array = block.get("actions", [])
	_action = str(acts[randi() % acts.size()]) if acts.size() > 0 else ""
	_act_left = randf_range(5.0, 11.0)
	if NpcRoutine.inside_for(def, block):
		_act_left = 0.4
	# trabalho no campo: vira para o canteiro (de cima)
	if NpcRoutine.anim_for(_action) != "idle":
		direction = "up"
	if str(block.get("location", "")) == "farm":
		_tend_plot()
	var anim := NpcRoutine.anim_for(_action)
	if anim == "fish":
		var w := _water_near()
		if w != Vector2.INF:
			_face(w)
			work_prop.start_fishing(w - global_position)
			_act_left = randf_range(FISH_TIME.x, FISH_TIME.y)
			return
		anim = "idle"      # sem água ao alcance: fica olhando
	_play(anim)

const FISH_TIME := Vector2(40.0, 90.0)   # pescar fica mais tempo no mesmo lugar


# ─── Tela lotada: não andar para a tela (recua ou volta para casa) ───────────

func set_avoid_screen(on: bool) -> void:
	if on == avoid_screen:
		return
	avoid_screen = on
	_avoid_chosen = false
	_avoid_home = false
	_path = PackedVector2Array()
	_goal = position
	if not on:
		_act_left = 0.0
		_crowd_tries = 0

func _avoid_step(delta: float) -> void:
	if NpcRoutine.inside_for(def, block):
		_enter_home()
		return
	if not _avoid_chosen:
		_avoid_chosen = true
		_avoid_home = false
		var home := _home_point()
		var near_home: bool = home != Vector2.INF and position.distance_to(home) <= AVOID_HOME_RANGE
		var off_screen_home: bool = near_home and not manager.is_on_screen(home, 20.0)
		if off_screen_home and global_position.distance_to(manager.player.global_position) > AVOID_FLEE_STEP:
			_avoid_home = true
			_set_avoid_path(home)
			if _path.is_empty():
				_avoid_home = false
		if not _avoid_home:
			_set_avoid_flee()
	if not _path.is_empty():
		_walk(delta)
		return
	if _avoid_home:
		_enter_home()
	else:
		_set_avoid_flee()

# O caminho atual vai dar dentro da tela? (usado para contar quem está vindo)
func heading_into(rect: Rect2) -> bool:
	if inside or talking or avoid_screen or _goal == Vector2.ZERO:
		return false
	return rect.has_point(_goal)

func _home_point() -> Vector2:
	var home: Array = def.places.get("home", [])
	return home[0] if not home.is_empty() else Vector2.INF

func _set_avoid_path(target: Vector2) -> void:
	_goal = target
	_path = nav.path(position, target) if nav else PackedVector2Array([target])
	if _path.is_empty():
		if target == position or target == _home_point():
			_goal = position
		else:
			_path = PackedVector2Array([target])

func _set_avoid_flee() -> void:
	var center: Vector2 = manager.player.global_position
	var away := position - center
	if away.length() < 1.0:
		away = Vector2.from_angle(randf() * TAU)
	away = away.normalized().rotated(randf_range(-0.35, 0.35))
	var t := position + away * AVOID_FLEE_STEP
	var target := nav.nearest_free(t) if nav else t
	_set_avoid_path(target)
	if _path.is_empty() and target != position:
		_path = PackedVector2Array([t])
		_goal = t

func _enter_home() -> void:
	_goal = position
	_path = PackedVector2Array()
	_avoid_home = false
	_go_inside()

# ─── Porta: entra subindo e sumindo; sai descendo e aparecendo ───────────────
const DOOR_STEP := 10.0
const DOOR_TIME := 0.35
var _door_busy := false

func _go_inside() -> void:
	if _door_busy or inside:
		return
	_door_busy = true
	_path = PackedVector2Array()
	direction = "up"
	_play("walk")
	_open_door(NpcRoutine.building_for(def, block))
	var start := position
	var tw := create_tween().set_parallel(true)
	tw.tween_property(self, "position", start - Vector2(0, DOOR_STEP), DOOR_TIME)
	tw.tween_property(self, "modulate:a", 0.0, DOOR_TIME)
	await tw.finished
	position = start
	modulate.a = 1.0
	_door_busy = false
	if not is_instance_valid(self) or not state.alive:
		return
	inside = true
	_goal = position
	_apply_inside()

func _open_door(bid: String) -> void:
	var w = manager.world if manager else null
	if w and bid != "" and visible and w.has_method("open_door"):
		w.open_door(bid, DOOR_TIME + 0.5)

# Saiu de uma construção sem nó aqui fora (o jogador estava dentro, ou longe):
# começa na porta e já anda `elapsed` segundos do caminho até a rotina. Saída
# de agora há pouco ainda mostra a porta abrindo.
func come_out_from(bid: String, door: Vector2, elapsed: float) -> void:
	inside = false
	_in_building = bid
	position = nav.nearest_free(door) if nav else door
	_apply_inside()
	var pts := _points(block)
	if pts.size() > 0:
		_go_to(pts[_point_i % pts.size()])
	if elapsed < 1.5:
		_come_out()
		return
	var walk := (elapsed - DOOR_TIME) * SPEED
	while walk > 0.0 and not _path.is_empty():
		var seg := position.distance_to(_path[0])
		if seg <= walk:
			position = _path[0]
			_path.remove_at(0)
			walk -= seg
		else:
			position += position.direction_to(_path[0]) * walk
			walk = 0.0
	if _path.is_empty():
		_arrive()
	else:
		_play("walk")

func _come_out() -> void:
	_door_busy = true
	_open_door(_in_building)
	var door := position
	position = door - Vector2(0, DOOR_STEP)
	modulate.a = 0.0
	direction = "down"
	_play("walk")
	var tw := create_tween().set_parallel(true)
	tw.tween_property(self, "position", door, DOOR_TIME)
	tw.tween_property(self, "modulate:a", 1.0, DOOR_TIME)
	await tw.finished
	_door_busy = false

# ─── Corpo ───────────────────────────────────────────────────────────────────

func _set_dir(v: Vector2) -> void:
	if v.length() < 0.01:
		return
	# histerese: só troca se a direção nova se afastou bem da atual
	var cur := SpriteLibrary.dir_vector(direction).normalized()
	if cur == Vector2.ZERO or cur.dot(v.normalized()) < 0.8:
		direction = SpriteLibrary.dir_name(v)
	if v.x > 0.1:
		facing_h = "right"
	elif v.x < -0.1:
		facing_h = "left"

# Vira para onde de fato anda: desviando de outro NPC ele olha para o lado em
# que vai, não anda de lado (caranguejo). Sem tremer quando dois se encontram
# (o desvio muda de ângulo quadro a quadro):
#  - segue uma MÉDIA do movimento (HEADING_RATE por segundo), não o passo do quadro;
#  - depois de virar, segura a direção por TURN_HOLD s;
#  - quadro sem andar não vira para o destino (mantém a média).
const TURN_HOLD := 0.35
const HEADING_RATE := 5.0
var _heading := Vector2.ZERO
var _turn_left := 0.0
func _face_motion(moved: Vector2, fallback: Vector2, delta: float) -> void:
	_turn_left -= delta
	if moved.length() > 0.05:
		var m := moved.normalized()
		if _heading == Vector2.ZERO or _heading.dot(m) < 0.0:
			_heading = m          # meia-volta de verdade (não o tremido do desvio): vira já
			_turn_left = 0.0
		else:
			_heading = _heading.lerp(m, clampf(delta * HEADING_RATE, 0.0, 1.0))
	elif _heading == Vector2.ZERO:
		_heading = fallback.normalized()
	if _turn_left > 0.0 or _heading.length() < 0.2:
		return
	var d0 := direction
	var h0 := facing_h
	_set_dir(_heading)
	if direction != d0 or facing_h != h0:
		_turn_left = TURN_HOLD

# Andando/parado com folga: um quadro bloqueado no meio do desvio não troca a
# animação (só depois de STALL_IDLE s sem sair do lugar)
const STALL_IDLE := 0.25
var _stall := 0.0

func _face(target: Vector2) -> void:
	var v := target - position
	if v.length() > 1.0:
		_set_dir(v)

func face_at(target: Vector2) -> void:
	_face(target)

func _play(action: String) -> void:
	if sprite == null or sprite.sprite_frames == null:
		return
	var anim := SpriteLibrary.resolve(sprite.sprite_frames, "sit" if _sentado else action, direction, facing_h)
	if sprite.animation != anim or not sprite.is_playing():
		sprite.play(anim)

# ─── Jogador por perto: nome, fala solta, interação ─────────────────────────

func _player_close() -> bool:
	var p = manager.player
	return p != null and is_instance_valid(p) and global_position.distance_to(p.global_position) < STOP_RANGE

func _update_player_proximity(delta: float) -> void:
	var p = manager.player
	var d := INF
	if p != null and is_instance_valid(p):
		d = global_position.distance_to(p.global_position)
	# nome só depois de ele se apresentar; antes, a profissão
	_name_label.visible = visible and d < NAME_RANGE and not talking and manager.focus == self and not bubble.showing()
	if _name_label.visible:
		_name_label.text = def.display_name if bool(state.flags.get("introduced", false)) else def.role_label
	if _blink_left > 0.0:
		_blink_left -= delta
		_name_label.text = def.display_name
		_name_label.visible = visible and fmod(_blink_left, 0.5) > 0.2
		_name_label.modulate = Color(1, 0.9, 0.4)
	else:
		_name_label.modulate = Color.WHITE
	_bark_left -= delta
	if bubble.showing():
		pass
	elif visible and not talking and d < BARK_RANGE and _bark_left <= 0.0 and manager.can_bark():
		_bark_left = BARK_COOLDOWN
		say(manager.bark_line(self), 3.5)

func blink_name(secs := 3.5) -> void:
	_blink_left = secs

func say(text: String, seconds: float) -> void:
	if text == "":
		return
	bubble.say(text, seconds)
	_name_label.visible = false

# ação da rotina que ele está fazendo agora ("" = andando/parado)
func current_action() -> String:
	return _action if _path.is_empty() else "walking"

func interact_label() -> String:
	return "Falar com " + (def.display_name if bool(state.flags.get("introduced", false)) else def.role_label.to_lower())

# No posto de trabalho (barraca na rua, balcão ou bancada da sala) ele atende de longe
func attending() -> bool:
	return _no_balcao() or (room != null and def.work_building == str(room.building.get("id", "")))

func talk_range() -> float:
	return ATTEND_RANGE if attending() else TALK_RANGE

func can_interact(player: Node2D) -> bool:
	return visible and not inside and not talking and not manager.dialogue.is_open() and global_position.distance_to(player.global_position) < talk_range()

func interact(player: Node2D) -> void:
	_face(player.global_position)
	_play("idle")
	bubble.hide_now()
	manager.talk(self)

# Pés sólidos: o jogador e os monstros esbarram no NPC em vez de atravessar
func _make_feet() -> void:
	var body := StaticBody2D.new()
	body.name = "Feet"
	body.collision_layer = 1
	body.collision_mask = 0
	var cs := CollisionShape2D.new()
	var r := RectangleShape2D.new()
	r.size = Vector2(12, 6)
	cs.shape = r
	cs.position = Vector2(0, -3)
	body.add_child(cs)
	add_child(body)

# Colado em outro NPC ou no jogador: dá uns passos para longe ANDANDO (com a
# animação de andar e virado para onde vai), nunca empurrado parado.
func _unstack(_delta: float) -> void:
	if not _path.is_empty() or fight_target != null or _flee_left > 0.0:
		return   # andando: quem desvia é o caminho (NavAgent.yield_scan)
	if not _no_balcao():
		mover.unstack()

# ─── Combate: vida, guardas, fuga ──────────────────────────────────────────

func _max_hp() -> float:
	return GUARD_HP if def.role == "guard" else MAX_HP

func can_be_hit() -> bool:
	return visible and not inside and state != null and state.alive and _hurt_left < 0.6

func _make_hurtbox() -> void:
	hurtbox = Area2D.new()
	hurtbox.name = "Hurtbox"
	hurtbox.collision_layer = Enemy.HURTBOX_LAYER
	hurtbox.collision_mask = 0
	hurtbox.monitoring = false
	hurtbox.set_meta("owner_npc", self)
	var cs := CollisionShape2D.new()
	var r := RectangleShape2D.new()
	r.size = Vector2(16, _body_height())
	cs.shape = r
	cs.position = Vector2(0, -_body_height() / 2.0)
	hurtbox.add_child(cs)
	add_child(hurtbox)

static func from_hurtbox(area: Area2D) -> VillagerNpc:
	if area == null or not area.has_meta("owner_npc"):
		return null
	var n = area.get_meta("owner_npc")
	return n if is_instance_valid(n) and n.can_be_hit() else null

var nivel: int:
	get: return EnemyConfig.nivel_morador(def.role, position)

# Golpe do jogador (from = jogador), de um monstro ou de outro guarda
func take_hit(damage: float, from: Node, empurra := -1.0) -> void:
	if not can_be_hit():
		return
	var by_player: bool = from == null or from == manager.player
	damage = estados.apanha(damage) * EnemyConfig.fator_nivel(from if from else manager.player, self)
	if Time.get_ticks_msec() < int(guarda.get("ate", 0)):
		if guarda.devolve > 0.0 and from is Enemy:
			from.sofre(damage * guarda.devolve, self)
		elif guarda.devolve > 0.0 and by_player and manager.player.global_position.distance_to(global_position) < GUARD_REACH * 2.0:
			manager.player.take_damage(damage * guarda.devolve, self)
		damage *= guarda.mult
	elif especial_prepara:
		para_especial()
	var essential := _perde(damage)
	Queda.pede(self, body_id)
	_hurt_left = 0.35
	Efeitos.acerto(self, from, damage / maxf(_max_hp(), 1.0), state.health <= 0.0)
	_path = PackedVector2Array()
	if talking:
		manager.end_talk_if(self)
	var src: Node2D = from if from is Node2D and is_instance_valid(from) else null
	if src:
		NavService.tranco(self, nav, src.global_position.direction_to(global_position),
			empurra if empurra >= 0.0 else EnemyConfig.forca(src), float(Aparencia.regras(especie).get("peso", 1.0)), Vector2.ZERO, mover)
		_face(src.global_position)
	if sprite:
		sprite.modulate = Color(1.8, 0.5, 0.5)
		create_tween().tween_property(sprite, "modulate", Color.WHITE, 0.25)
	if by_player:
		manager.on_npc_hit_by_player(self)
	if state.health <= 0.0 and not essential:
		_fall(by_player)
		return
	if def.role == "guard":
		if src and (by_player or src.is_in_group("enemies")):
			_engage(src)
	elif src:
		_flee_from(src.global_position)

# Tira a vida. true = alguém de quem uma missão precisa, que nunca morre
func _perde(damage: float) -> bool:
	if manager != null and manager.is_quest_essential(def.id):
		state.alive = true
		state.health = maxf(state.health, NpcManager.ESSENTIAL_HP)
		state.health = maxf(0.0, state.health - damage)
		manager.commit(state)
		return true
	state.health = maxf(0.0, state.health - damage / _max_hp())
	return false

# Perde vida sem o tranco do golpe (sangrando)
func sofre(damage: float, de: Node, _elemento := "") -> void:
	damage *= EnemyConfig.fator_nivel(de, self)
	if state.alive and state.health > 0.0 and not _perde(damage) and state.health <= 0.0:
		_fall(de == manager.player)

func _fall(by_player: bool) -> void:
	para_especial()
	estados.limpa()
	_play("idle")
	if visible and Queda.cai(self, body_id, direction, not by_player):
		work_prop.visible = false
	fight_target = null
	if by_player:
		state.alive = false     # antes do commit: morto fica morto no save
	manager.on_npc_down(self, by_player)
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 0.0, 0.8)
	if by_player:
		tw.tween_callback(queue_free)
	else:
		# desmaiou: volta para casa e se recupera no outro dia
		tw.tween_callback(func():
			inside = true
			modulate.a = 1.0
			_mostra_corpo()
			_apply_inside())

# O corpo caído (Queda) é outro nó: quem só desmaiou volta a ser visto quando sair de casa
func _mostra_corpo() -> void:
	for n in get_children().filter(func(c): return c is GroundShadow or c == sprite or c == work_prop):
		n.visible = true

# ─── Escolta (jogador rendido) ───────────────────────────────────────────────
# Anda até o líder; espera se o jogador fica para trás e manda ele andar.
const ESCORT_WAIT_DIST := 180.0
const ESCORT_REPATH_TIME := 0.5
var _escort_repath_left := 0.0

var escort_slot := 0   # 0 = guarda da frente; 1 = o de trás (cede passagem)

# Travado: passo para o lado num ponto livre (nunca atravessa outro NPC).
# jeito: {longe: px em que para e espera, vel: vezes o passo dele, chama: o que diz esperando}
const ESCOLTA := {"longe": ESCORT_WAIT_DIST, "vel": 1.2, "chama": ["Anda! Por aqui.", "Não fique para trás.", "Siga-me. Sem gracinha."]}
var escort_jeito := ESCOLTA
func start_escort(target: Vector2, slot: int = 0, jeito := {}) -> void:
	escort_slot = slot
	escort_jeito = ESCOLTA.merged(jeito, true)
	mover.priority = 3 - slot        # escolta passa; o 1º guarda antes do 2º
	fight_target = null
	para_especial()
	_flee_left = 0.0
	_escort_wait = 0.0
	_escort_repath_left = 0.0
	escort_to = target
	_goal = target
	_path = nav.path(position, nav.nearest_free(target)) if nav else PackedVector2Array([target])

func stop_escort() -> void:
	escort_to = Vector2.INF
	mover.priority = 0
	_path = PackedVector2Array()
	_goal = Vector2.ZERO
	_escort_wait = 0.0
	_escort_repath_left = 0.0
	_block_id = ""        # volta para a rotina no próximo quadro
	_block_left = 0.0

func escort_arrived() -> bool:
	return escort_to != Vector2.INF and position.distance_to(escort_to) < 28.0

func _escort_step(delta: float) -> void:
	var pp: Vector2 = manager.player.global_position
	if position.distance_to(pp) > float(escort_jeito.longe):
		_face(pp)
		_play("idle")
		_escort_wait -= delta
		if _escort_wait <= 0.0:
			_escort_wait = 4.0
			say(manager._line_or(self, "guard_escort_wait", ESCOLTA.chama) if escort_jeito.chama == ESCOLTA.chama else manager.fala(self, escort_jeito.chama.pick_random()), 2.0)
		return
	_escort_wait = 0.0
	if escort_arrived():
		_face(pp)
		_play("idle")
		return
	if _path.is_empty():
		# rota sumiu (grade trocou, desistiu de um contorno): refaz de tempos em tempos
		_escort_repath_left -= delta
		if _escort_repath_left <= 0.0:
			_escort_repath_left = ESCORT_REPATH_TIME
			_path = nav.path(position, nav.nearest_free(escort_to)) if nav else PackedVector2Array([escort_to])
		_face(pp)
		_play("idle")
		return
	_walk_status(delta, SPEED * float(escort_jeito.vel), "walk")

func _engage(t: Node2D) -> void:
	if fight_target == null:
		_fight_home = position
		var espera: Array = Especial.dados().regra.npc.primeiro      # nunca abre a briga com ele
		especial_left = maxf(especial_left, randf_range(espera[0], espera[1]))
	fight_target = t
	_path = PackedVector2Array()

func _flee_from(from: Vector2) -> void:
	_flee_left = 2.5
	mover.priority = 1
	var away := (position - from).normalized()
	if away == Vector2.ZERO:
		away = Vector2.from_angle(randf() * TAU)
	var t := position + away * 90.0
	_goal = t
	_path = nav.path(position, nav.nearest_free(t)) if nav else PackedVector2Array([t])

# Dá uns passos para longe, sem correr (quem não quer aquela companhia)
func afasta(de: Vector2) -> void:
	_go_to(nav.nearest_free(position + (position - de).normalized() * 60.0) if nav else position)

# Gesto de quem viu o jogador fazer alguma coisa (relacoes.json: reacoes.gesto)
func reage(gesto: String, onde: Vector2) -> void:
	if gesto == "" or talking or inside or fight_target != null or escort_to != Vector2.INF:
		return
	if gesto == "afasta":
		afasta(onde)
		return
	if gesto == "para":
		_path = PackedVector2Array()
		_goal = Vector2.ZERO
		_act_left = 4.0
	face_at(onde)

# testemunha corre até o guarda para denunciar
func run_to(target: Vector2) -> void:
	_flee_left = 6.0
	mover.priority = 1
	_goal = target
	_path = nav.path(position, nav.nearest_free(target)) if nav else PackedVector2Array([target])

# true = o combate/fuga cuidou deste quadro
func _combat_step(delta: float) -> bool:
	_scan_left -= delta
	if _scan_left <= 0.0:
		_scan_left = 0.35
		_scan_threats()
	if def.role == "guard" and fight_target != null:
		return _guard_step(delta)
	if _flee_left > 0.0:
		_flee_left -= delta
		if _walk_status(delta, FLEE_SPEED, "walk") == NavAgent.ARRIVED:
			_flee_left = 0.0
		if _flee_left <= 0.0:
			mover.priority = 0
			_go_to(_goal if _goal != Vector2.ZERO else position)
		return true
	return false

func _scan_threats() -> void:
	if talking and def.role != "guard":
		return
	if def.role == "guard":
		if fight_target != null or escort_to != Vector2.INF:
			return
		if manager.player_hostile_to(self):
			_engage(manager.player)
			return
		var e := _nearest_enemy(GUARD_SIGHT)
		if e:
			_engage(e)
		return
	if _flee_left <= 0.0:
		var e := _nearest_enemy(FLEE_RANGE)
		if e:
			_flee_from(e.global_position)
		elif manager.village_mood(def.village) == "alarm" and manager.player \
				and global_position.distance_to(manager.player.global_position) < FLEE_RANGE:
			_flee_from(manager.player.global_position)   # vila em alarme: foge do jogador

func _nearest_enemy(r: float) -> Node2D:
	var best: Node2D = null
	for e in get_tree().get_nodes_in_group("enemies"):
		if not is_instance_valid(e) or not e.ameaca():
			continue
		var d := global_position.distance_to(e.global_position)
		if d < r:
			r = d
			best = e
	return best

func comeca_especial(espera: float) -> void:
	no_especial = true
	especial_prepara = true
	especial_vez += 1
	especial_left = espera
	_path = PackedVector2Array()

func para_especial() -> void:
	if no_especial:
		no_especial = false
		especial_prepara = false
		if sprite:
			sprite.play()

# A pose do golpe, virado para dir. do_zero: do começo; senão no quadro em que estava
func toca_especial(dir: Vector2, do_zero := true) -> void:
	_face(global_position + dir * 50.0)
	var q := sprite.frame
	sprite.play(SpriteLibrary.resolve(sprite.sprite_frames, "especial", direction, facing_h))
	sprite.frame = 0 if do_zero else q

# Uma volta completa, passando pelas 8 direções
func gira_especial(s: float) -> void:
	var i := SpriteLibrary.DIR_NAMES.find(direction)
	create_tween().tween_method(func(k: float):
		var d: String = SpriteLibrary.DIR_NAMES[(i + int(k)) % 8]
		if no_especial and d != direction:
			direction = d
			var q := sprite.frame
			sprite.play(SpriteLibrary.resolve(sprite.sprite_frames, "especial", d, facing_h))
			sprite.frame = q, 0.0, 8.0, s)

func _target_alive(t) -> bool:
	if t == null or not is_instance_valid(t):
		return false
	if t == manager.player:
		return not bool(t.get("is_dead")) and manager.player_hostile_to(self)
	return not bool(t.get("is_dead"))

func _guard_step(delta: float) -> bool:
	var t = fight_target
	if not _target_alive(t) or position.distance_to(_fight_home) > GUARD_LEASH:
		fight_target = null
		mover.priority = 0
		_go_to(_fight_home)
		return false
	if estados.marca("cego") or estados.marca("vaga"):   # não acha quem procura
		_play("idle")
		return true
	var tp: Vector2 = t.global_position
	var d := position.distance_to(tp)
	_face(tp)
	if especial_left <= 0.0 and EspecialNpc.alcanca(self, t):
		EspecialNpc.usa(self, t)
		return true
	if d > GUARD_REACH:
		# perseguindo: o mesmo passo de todos; refaz o caminho quando o alvo anda
		if _path.is_empty() or _goal.distance_to(tp) > NavAgent.GOAL_MOVED:
			mover.go(tp)
		mover.priority = 1
		_walk_status(delta, GUARD_SPEED, "run")   # corre (sem folha de correr, anda)
		_face(tp)
		return true
	if _hit_cd <= 0.0:
		_hit_cd = GUARD_COOLDOWN
		_play(ItemConfig.attack_anim(int(def.look.get("equip", {}).get("weapon", 0))))
		t.call("take_damage", GUARD_DAMAGE, self)   # Player e Enemy: (dano, quem)
	elif _hit_cd < GUARD_COOLDOWN - 0.45:
		_play("idle")
	return true


# ─── Dentro de um interior (Interior.gd) ─────────────────────────────────────
# Cópia do NPC que aparece na sala enquanto a rotina diz que ele está nesta
# construção. Cada ação do bloco tem um ponto na sala (NpcRoutine.spots_for →
# Interior.claim: balcão, bigorna, cama...): ele anda até lá pela grade da sala,
# faz a ação virado para onde o ponto manda e só sai quando a ação seguinte pede
# outro ponto (deitado: quando o bloco acaba). Conversa normalmente. Quando a
# rotina manda sair, vai até o tapete e some pela porta.
const ROOM_ACT_TIME := Vector2(8.0, 20.0)
var room = null                     # Interior
var _room_spot := {}                # ponto dele (Interior.claim)
var _room_check := 1.0
var _room_leaving := false
var _lying := false
var _lids: Node2D

func enter_room(r, from_door: bool) -> void:
	room = r
	nav = r.nav
	inside = false
	visible = true
	_act_left = 0.0
	if not from_door:
		_choose_room_spot()         # já estava lá
		position = _room_spot.pos
		_room_arrive()
		return
	# acabou de entrar: aparece na soleira subindo
	position = r.door_point()
	_door_busy = true
	modulate.a = 0.0
	direction = "up"
	_play("walk")
	var tw := create_tween().set_parallel(true)
	tw.tween_property(self, "position", r.door_point() - Vector2(0, 26), DOOR_TIME * 2.0)
	tw.tween_property(self, "modulate:a", 1.0, DOOR_TIME)
	await tw.finished
	_door_busy = false

func _choose_room_spot() -> void:
	block = manager.block_for(def, manager.hour())
	_block_id = _block_key(block)
	var acts: Array = block.get("actions", [])
	_action = str(acts.pick_random()) if not acts.is_empty() else ""
	var bid := str(room.building.get("id", ""))
	var guest := manager.is_room_guest(def.id, bid)
	talking = talking or guest      # convidado espera parado quem vem falar com ele
	_room_spot = room.claim(self, ["@" + str(def.id)] + NpcRoutine.spots_for(_action, def.work_building == bid, guest))

func _room_process(delta: float) -> void:
	_update_player_proximity(delta)
	_hit_cd -= delta
	_hurt_left -= delta
	_lids.visible = _lying and not talking
	if talking or _hurt_left > 0.0 or not state.alive:
		return
	_room_check -= delta
	if _room_check <= 0.0 and not _room_leaving:
		_room_check = 1.0
		var b: Dictionary = manager.block_for(def, manager.hour())
		var bid := str(room.building.get("id", ""))
		if not manager.is_room_guest(def.id, bid) and (not NpcRoutine.inside_for(def, b) or NpcRoutine.building_for(def, b) != bid):
			_room_leaving = true
			room.release(self)
			_room_go(room.door_point() - Vector2(0, 14))
		elif _block_key(b) != _block_id:
			_act_left = 0.0
	if not _path.is_empty():
		_walk(delta)
		return
	_act_left -= delta
	if _act_left <= 0.0:
		_choose_room_spot()
		if position.is_equal_approx(_pillow() if _lying else _room_spot.pos):
			_room_arrive()          # mesmo posto: continua nele
		else:
			_room_go(_room_spot.pos)
	elif _player_close() and not _lying:
		_face(manager.player.global_position)
		_play("idle")
	else:
		_room_pose()

# Pela grade da sala até o ponto exato (o último trecho sai do centro do tile)
func _room_go(target: Vector2) -> void:
	if _lying:
		_lying = false
		_lids.visible = false
		position = nav.nearest_free(position)     # levanta ao lado da cama
	mover.go(target)
	if mover.path.is_empty() or mover.path[-1] != target:
		mover.path.append(target)

func _room_arrive() -> void:
	if _room_leaving:
		_leave_room()
		return
	# cedeu passagem ou desistiu no caminho: tenta de novo daqui a pouco
	_act_left = 1.0
	if _lying or position.distance_to(_room_spot.pos) < 8.0:
		_act_left = randf_range(ROOM_ACT_TIME.x, ROOM_ACT_TIME.y)
		if _room_spot.lie != Vector2.INF:
			_lying = true                         # a coberta é desenhada por cima
			position = _pillow()
			_act_left = INF
	_room_pose()

# Virado como o ponto manda; quem dorme fica parado no 1º quadro, de olho fechado
func _room_pose() -> void:
	direction = _room_spot.dir
	_play(NpcRoutine.anim_for(_action))
	_lids.visible = _lying
	if _lying:
		sprite.pause()
		sprite.frame = 0

# Pés de quem deita: quem é baixo sobe na cama, para o rosto ficar no travesseiro
func _pillow() -> Vector2:
	return _room_spot.lie + Vector2(0, minf(0.0, SpriteLibrary.load_character(body_id).body_height - _body_height()))

func _leave_room() -> void:
	_door_busy = true
	direction = "down"
	_play("walk")
	var tw := create_tween().set_parallel(true)
	tw.tween_property(self, "position", room.door_point() + Vector2(0, 8), DOOR_TIME * 1.5)
	tw.tween_property(self, "modulate:a", 0.0, DOOR_TIME * 1.5)
	await tw.finished
	queue_free()
