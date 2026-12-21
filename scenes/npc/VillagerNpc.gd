extends Node2D
class_name VillagerNpc
# NPC único da vila (sistema vivo, piloto): corpo do SpriteLibrary (mesmas
# folhas do jogador), rotina por hora (NpcRoutine + places do NpcDef), anda
# por caminho (NpcNav) e conversa (DialogueBox, via NpcManager).
#
# Sem física: anda pelo caminho do A* (que já desvia de casas e água) e não
# empurra ninguém. Para quando o jogador chega perto e olha para ele.

const SPEED := 34.0 * MoveConfig.SCALE
const TALK_RANGE := 30.0          # interação (tecla de interagir)
const NAME_RANGE := 80.0          # mostra o nome
const BARK_RANGE := 60.0          # fala solta ao passar
const BARK_COOLDOWN := 75.0
const STOP_RANGE := 26.0          # jogador colado: para e olha
const AVOID_HOME_RANGE := 560.0   # tela lotada: até esta distância de casa, volta
const AVOID_FLEE_STEP := 160.0    # tela lotada: passo para longe da tela
const STUCK_TIME := 1.0           # parado no caminho por este tempo: contorna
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
var nav: NpcNav                   # grade de caminhos da vila do NPC
var element := "fogo"             # elemento da vila (corpo de dragão/fada/mago)
var body_id := ""                 # folha do corpo resolvida (dude, anao, mage_1, dragon_1_fogo...)
var outfit := ""                  # roupa opcional (sorteada pelo id do NPC)

var sprite: AnimatedSprite2D
var _name_label: Label
var bubble: SpeechBubble
var _bark_left := 0.0

var direction := "down"
var facing_h := "right"
var block: Dictionary = {}
var _block_id := ""
var _path := PackedVector2Array()
var _goal := Vector2.ZERO
var _act_left := 0.0              # segundos fazendo a ação no lugar
var _action := ""
var _point_i := 0
var inside := false               # em casa (dormindo): some do mapa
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
var _stuck_t := 0.0
var _last_pos := Vector2.ZERO
var hurtbox: Area2D
var notice := 0.0                 # desconfiado: tempo vendo o jogador (NpcManager._update_wary)
var _blink_left := 0.0            # "onde está?": nome pisca

# saiu da cena (morreu, entrou em casa, longe): sai da lista do gerente na hora,
# para ninguém ler um NPC já liberado
func _exit_tree() -> void:
	if manager and is_instance_valid(manager):
		if manager.npcs.get(def.id) == self:
			manager.npcs.erase(def.id)
		if manager.focus == self:
			manager.focus = null

func _ready() -> void:
	_make_hurtbox()
	_make_feet()
	add_to_group("interactables")
	add_to_group("npcs")
	_build_body()
	_name_label = _make_label(def.display_name, Color(1.0, 0.93, 0.72), 9)
	_name_label.position = Vector2(-60, -_body_height() - 14)
	_name_label.visible = false
	bubble = SpeechBubble.new()
	bubble.head = _body_height()
	add_child(bubble)
	_bark_left = randf_range(5.0, 20.0)

func _body_height() -> float:
	return 30.0

func _build_body() -> void:
	sprite = AnimatedSprite2D.new()
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	add_child(sprite)
	# "body" do json é a espécie do SpriteLibrary (dude, anao, mage, fairy, dragon);
	# quem tem estágio/elemento usa a folha do 1º estágio no elemento da vila
	var body := str(def.look.get("body", "dude"))
	var app := SpeciesConfig.npc_appearance(body, def.sex, def.look, def.id)   # roupa e cabelo fixos por NPC
	outfit = app.outfit
	body_id = SpeciesConfig.body_id(body, 1, element, outfit)
	if not SpriteLibrary.exists(body_id):
		body_id = body
	if not SpriteLibrary.exists(body_id):
		body_id = "dude"
		body = "dude"
	var chr := SpriteLibrary.load_character(body_id)
	sprite.sprite_frames = chr.frames
	sprite.offset = chr.offset
	sprite.scale = chr.scale
	if body != "fairy":       # a fada já traz a sombra desenhada
		GroundShadow.attach(self, sprite, SpeciesConfig.footprint(body).x)
	var equip := {}
	var eq: Dictionary = def.look.get("equip", {})
	for slot in eq:
		equip[str(slot)] = int(eq[slot])
	var layers := SpeciesConfig.layer_ids(body, 1, element, equip, outfit, app.hair_style, def.sex)
	# NPC não conjura nem corta árvore: sem brilho de magia nem machado de lenhador
	layers = layers.filter(func(l): return not str(l).begins_with("fx/") and not str(l).begins_with("equip/machado_lenhador"))
	SpriteLibrary.set_layers(sprite, layers)
	var hair = def.look.get("hair")
	if hair is Array and hair.size() >= 3:
		for c in sprite.get_children():
			if str(c.get_meta(SpriteLibrary.LAYER_META, "")).begins_with("equip/hair_"):
				c.modulate = Color(float(hair[0]), float(hair[1]), float(hair[2])) * 1.6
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
	block = manager.block_for(def, hour)
	_block_id = _block_key(block)
	inside = NpcRoutine.inside_for(def, block)
	var pts := _points(block)
	_point_i = absi(hash(def.id)) % pts.size() if pts.size() > 0 else 0   # = NpcManager.virtual_pos
	if pts.size() > 0:
		position = nav.nearest_free(pts[_point_i]) if nav else pts[_point_i]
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
	if loc == "home" or loc == "farm" or loc == def.work_loc:
		return pts
	# cada NPC fica num canto próprio em volta do ponto (vários dividem a praça)
	var j := _jitter()
	return pts.map(func(p): return p + j)

func _jitter() -> Vector2:
	return jitter_of(def.id)

static func jitter_of(id: String) -> Vector2:
	var h := absi(hash(id))
	return Vector2(float(h % 129) - 64.0, float((h / 129) % 81) - 40.0)

# lavrador no canteiro: planta na terra arada, colhe o trigo maduro
func _tend_plot() -> void:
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
		best.grow = 1
	elif best.grow == 2:
		_action = "farm_harvest"
		best.grow = 0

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
	if room:
		_room_process(delta)
		return
	var hour: float = manager.hour()
	var b: Dictionary = manager.block_for(def, hour)
	if _block_key(b) != _block_id:
		_change_block(b)
	_update_player_proximity(delta)
	if escort_to != Vector2.INF and not inside and state.alive:
		_escort_step(delta)
		return
	if inside or not state.alive:
		return
	_unstack(delta)
	_hit_cd -= delta
	_make_way_cd -= delta
	_hurt_left -= delta
	if _hurt_left > 0.0:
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
	if pts.size() <= 1:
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
	if _path.is_empty() and block.has("quest"):
		_path = PackedVector2Array([target])   # agenda fora da grade da vila: vai reto
	if _path.is_empty():
		# sem caminho (área ainda carregando): fica onde está fazendo a ação
		_goal = position
		_arrive()

func _walk(delta: float) -> void:
	if not _stepping_aside and _yield_scan(delta):
		return   # esperando o outro passar
	var next := _path[0]
	var v := next - position
	var step := SPEED * delta
	var r: float = NpcManager.NPC_RADIUS
	# o destino final já tem alguém parado e estou perto: chegou (ao lado)
	if _path.size() == 1 and position.distance_to(next) < r * 2.5:
		var o = manager.npc_at(self, next, r)
		if o and o._path.is_empty():
			_path = PackedVector2Array()
			_arrive()
			return
	if v.length() <= step:
		position = next if _stepping_aside else manager.free_step(self, next, v.length())
		if position.distance_to(next) < 0.5:
			_path.remove_at(0)
			_reset_progress()
			if _path.is_empty():
				_arrive()
		return
	var before := position
	# desgrudando: o ponto já é livre e ele ainda está colado no outro: vai reto
	position = position.move_toward(next, step) if _stepping_aside else manager.free_step(self, next, step)
	_face_motion(position - before, v, delta)
	if position.distance_to(before) >= step * 0.3:
		_stall = 0.0
		_play("walk")
	else:
		_stall += delta
		if _stall >= STALL_IDLE:
			_play("idle")
		# quem está parado no meu caminho abre passagem
		var o = manager.npc_at(self, position + v.normalized() * r, r)
		if o and o._path.is_empty() and not o.talking and o.fight_target == null:
			o.make_way(v.normalized())
	_check_progress(delta, next)

# ─── Caminhos que não se cruzam ──────────────────────────────────────────────
# Cada NPC andando conhece o trecho à frente dos outros (ahead_points). A cada
# YIELD_SCAN s: se o meu trecho e o de alguém perto se encostam no MESMO
# instante (os dois andam na mesma velocidade, então ponto i contra ponto i±2;
# quem vai atrás de outro na mesma direção não conta), o de id menor refaz o
# caminho UMA vez em volta do trecho do outro (NpcNav.path_avoiding) e segue
# reto por ele; o outro não muda nada. Sem volta livre: espera parado até o
# outro passar. NPC parado no meu caminho: desvio dele, qualquer id.
const PLAN_AHEAD := 64.0      # px do trecho comparado (≈ 2 s andando)
const PLAN_SAMPLE := 8.0      # px entre pontos do trecho
const YIELD_SCAN := 0.2
const YIELD_WAIT := 1.5       # espera no máximo isto (depois o _check_progress contorna)
const AVOID_CELL := 40.0      # custo da célula do trecho do outro
const AVOID_SIDE := 8.0       # custo das vizinhas (raio do NPC > meio tile)
var _scan_t := 0.0
var _wait_left := 0.0

func is_standing() -> bool:
	return _path.is_empty() or _wait_left > 0.0

# Pontos a cada PLAN_SAMPLE px pelo caminho (o 1º é onde está); parado: só ele
func ahead_points(dist := PLAN_AHEAD) -> PackedVector2Array:
	var out := PackedVector2Array([position])
	if is_standing():
		return out   # parado: ocupa só o lugar dele
	var prev := position
	var walked := 0.0
	var next_at := PLAN_SAMPLE
	for p in _path:
		var seg := prev.distance_to(p)
		while next_at <= walked + seg and next_at <= dist:
			out.append(prev.move_toward(p, next_at - walked))
			next_at += PLAN_SAMPLE
		walked += seg
		if next_at > dist:
			break
		prev = p
	return out

func _collides(mine: PackedVector2Array, theirs: PackedVector2Array) -> bool:
	var r: float = NpcManager.NPC_RADIUS
	var still := theirs.size() == 1   # parado: o lugar dele vale para sempre
	for i in mine.size():
		if still:
			if mine[i].distance_to(theirs[0]) < r:
				return true
			continue
		for j in range(maxi(0, i - 2), mini(theirs.size(), i + 3)):
			if mine[i].distance_to(theirs[j]) < r:
				return true
	return false

func _conflict() -> VillagerNpc:
	var mine := ahead_points()
	var r: float = NpcManager.NPC_RADIUS
	for id in manager.npcs:
		var o = manager.npcs[id]
		if o == self or not is_instance_valid(o) or not o.visible or o.inside:
			continue
		if o.position.distance_to(position) > PLAN_AHEAD * 2.0 + r:
			continue
		var standing: bool = o.is_standing()
		# parado no meu destino: a chegada já trata (para ao lado)
		if standing and o.position.distance_to(_goal) < r * 2.5:
			continue
		# parado e já colado em mim: o _unstack separa
		if standing and o.position.distance_to(position) < r:
			continue
		if _collides(mine, o.ahead_points()):
			return o
	return null

# true = esperando (não anda neste quadro)
func _yield_scan(delta: float) -> bool:
	if _wait_left > 0.0:
		_wait_left -= delta
	_scan_t -= delta
	if _scan_t > 0.0:
		return _wait_left > 0.0
	_scan_t = YIELD_SCAN
	var o := _conflict()
	if o == null:
		if _wait_left > 0.0:
			_wait_left = 0.0
			_reset_progress()
		return false
	var standing: bool = o.is_standing()
	if not standing and def.id > o.def.id:
		return _wait_left > 0.0   # o outro cede
	if _wait_left > 0.0:
		return true               # já esperando: continua até o outro passar
	if nav and _replan_around(o):
		return false
	if standing:
		return false              # sem volta: chega perto e ele abre passagem (make_way)
	_wait_left = YIELD_WAIT
	_play("idle")
	return true

func _replan_around(o: VillagerNpc) -> bool:
	var costs := {}
	for p in o.ahead_points(PLAN_AHEAD * 1.5):
		var c := nav.cell_of(p)
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				var q := c + Vector2i(dx, dy)
				costs[q] = maxf(float(costs.get(q, 0.0)), AVOID_CELL if q == c else AVOID_SIDE)
	costs.erase(nav.cell_of(position))   # de onde saio não pesa
	var np := nav.path_avoiding(position, _goal, costs)
	if np.is_empty():
		return false
	var old := _path
	_path = np
	if _collides(ahead_points(), o.ahead_points()):
		_path = old
		return false
	_reset_progress()
	return true

# Progresso real até o próximo ponto (não só "se mexeu": andar em volta de
# outro NPC se mexe e não chega). Sem chegar 4 px mais perto em 1 s: contorna
# por um lado; depois de 3 contornos, desiste e faz a ação onde está.
var _detours := 0
var _prog_d := INF
var _prog_t := 0.0
func _reset_progress() -> void:
	_prog_d = INF
	_prog_t = 0.0

func _check_progress(delta: float, next: Vector2) -> void:
	var d := position.distance_to(next)
	if d < _prog_d - 4.0:
		_prog_d = d
		_prog_t = 0.0
		return
	_prog_t += delta
	if _prog_t < 1.0:
		return
	_reset_progress()
	_detours += 1
	if _detours > 3:
		_detours = 0
		_path = PackedVector2Array()
		_goal = position
		_arrive()
		return
	var dir := (next - position).normalized()
	var r: float = NpcManager.NPC_RADIUS
	# lado fixo por NPC (os dois de um encontro de frente vão para lados opostos)
	var first := PI * 0.5 if absi(hash(def.id)) % 2 == 0 else -PI * 0.5
	for side in [first, -first]:
		var detour: Vector2 = position + dir.rotated(side) * r * 1.6 + dir * r
		if (nav == null or nav.walkable(detour)) and not manager._blocked_by_npc(self, detour):
			_path.insert(0, detour)
			return

# Parado no caminho de alguém: dá um passo para o lado (perpendicular a quem
# vem), sem largar a ação.
var _make_way_cd := 0.0
func make_way(from_dir: Vector2) -> void:
	if _make_way_cd > 0.0:
		return
	_make_way_cd = 1.5
	var r: float = NpcManager.NPC_RADIUS
	var first := PI * 0.5 if absi(hash(def.id)) % 2 == 0 else -PI * 0.5
	for side in [first, -first]:
		var t: Vector2 = position + from_dir.rotated(side) * r * 1.4
		if (nav == null or nav.walkable(t)) and not manager._blocked_by_npc(self, t):
			_path = PackedVector2Array([t])
			_goal = t
			return

var _crowd_tries := 0

func _arrive() -> void:
	if _stepping_aside:
		_stepping_aside = false
		_goal = position
		_play("idle")
		return
	if avoid_screen:
		if _avoid_home:
			_enter_home()
		else:
			_goal = position
			_avoid_chosen = false
		return
	# alguém já está parado aqui: procura um lugar livre ao lado
	if _crowd_tries < 4 and manager and manager.crowded(self) and not NpcRoutine.inside_for(def, block):
		_crowd_tries += 1
		var t := position + Vector2(randf_range(-28, 28), randf_range(-18, 18))
		_go_to(nav.nearest_free(t) if nav else t)
		if not _path.is_empty():
			return
	_crowd_tries = 0
	_detours = 0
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
	_play(NpcRoutine.anim_for(_action))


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
	if _path.is_empty() and block.has("quest"):
		_path = PackedVector2Array([target])   # agenda fora da grade da vila: vai reto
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
	var anim := SpriteLibrary.resolve(sprite.sprite_frames, action, direction, facing_h)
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

func can_interact(player: Node2D) -> bool:
	return visible and not inside and not talking and global_position.distance_to(player.global_position) < TALK_RANGE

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
		return   # andando: quem desvia é o caminho (_yield_scan)
	var push := Vector2.ZERO
	var r: float = NpcManager.NPC_RADIUS - 3.0   # folga: não briga com o desvio
	for id in manager.npcs:
		var o = manager.npcs[id]
		if o == self or not is_instance_valid(o) or not o.visible or o.inside:
			continue
		var v: Vector2 = position - o.position
		var d := v.length()
		if d < r:
			push += (v / d if d > 0.01 else Vector2.from_angle(float(absi(hash(def.id)) % 360) * PI / 180.0)) * (r - d)
	var p = manager.player
	if p and is_instance_valid(p):
		var v: Vector2 = global_position - p.global_position
		var d := v.length()
		if d < r and fight_target != p:
			push += (v / d if d > 0.01 else Vector2.DOWN) * (r - d)
	if push == Vector2.ZERO:
		return
	if push.length() < 1.0:
		return
	var away := push.normalized()
	for ang in [0.0, 0.6, -0.6, 1.2, -1.2]:
		var t: Vector2 = position + away.rotated(ang) * NpcManager.NPC_RADIUS
		if (nav == null or nav.walkable(t)) and not manager._blocked_by_npc(self, t):
			_path = PackedVector2Array([t])
			_goal = t   # o lugar novo vira o lugar dele (não volta para o antigo)
			_stepping_aside = true
			return

# Passo para o lado (desgrudar): ao chegar só para, sem a lógica de chegada
# (lotação, ação nova), senão o passo vira um vai-e-volta
var _stepping_aside := false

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

# Golpe do jogador (from = jogador), de um monstro ou de outro guarda
func take_hit(damage: float, from: Node) -> void:
	if not can_be_hit():
		return
	var by_player: bool = from == null or from == manager.player
	var essential := manager != null and manager.is_quest_essential(def.id)
	if essential:
		state.alive = true
		state.health = maxf(state.health, NpcManager.ESSENTIAL_HP)
		state.health = maxf(0.0, state.health - damage)
		manager.commit(state)
	else:
		state.health = maxf(0.0, state.health - damage / _max_hp())
	_hurt_left = 0.35
	_path = PackedVector2Array()
	if talking:
		manager.end_talk_if(self)
	var src: Node2D = from if from is Node2D and is_instance_valid(from) else null
	if src:
		var tw := create_tween()
		tw.tween_property(self, "position", position + src.global_position.direction_to(global_position) * 8.0, 0.15)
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

func _fall(by_player: bool) -> void:
	_play("idle")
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
			_apply_inside())

# ─── Escolta (jogador rendido) ───────────────────────────────────────────────
# Anda até o líder; espera se o jogador fica para trás e manda ele andar.
const ESCORT_WAIT_DIST := 180.0
const ESCORT_REPATH_TIME := 0.5
const ESCORT_STUCK_TIME := 0.7
var _escort_repath_left := 0.0
var _escort_stuck_left := 0.0

var escort_slot := 0   # 0 = guarda da frente; 1 = o de trás (cede passagem)

# Travado: passo para o lado num ponto livre (nunca atravessa outro NPC).
func _escort_sidestep(dir: Vector2) -> void:
	var r: float = NpcManager.NPC_RADIUS
	var first := PI * 0.5 if escort_slot == 0 else -PI * 0.5
	for k in [1.0, 1.6]:
		for side in [first, -first, first * 0.5, -first * 0.5]:
			var t: Vector2 = position + dir.rotated(side) * r * k
			if (nav == null or nav.walkable(t)) and not manager._blocked_by_npc(self, t):
				_path.insert(0, t)
				return

func start_escort(target: Vector2, slot: int = 0) -> void:
	escort_slot = slot
	fight_target = null
	_flee_left = 0.0
	_escort_wait = 0.0
	_escort_repath_left = 0.0
	_escort_stuck_left = 0.0
	escort_to = target
	_goal = target
	_path = nav.path(position, nav.nearest_free(target)) if nav else PackedVector2Array([target])

func stop_escort() -> void:
	escort_to = Vector2.INF
	_path = PackedVector2Array()
	_goal = Vector2.ZERO
	_escort_wait = 0.0
	_escort_repath_left = 0.0
	_escort_stuck_left = 0.0
	_block_id = ""        # volta para a rotina no próximo quadro

func escort_arrived() -> bool:
	return escort_to != Vector2.INF and position.distance_to(escort_to) < 28.0

func _escort_step(delta: float) -> void:
	var pp: Vector2 = manager.player.global_position
	if position.distance_to(pp) > ESCORT_WAIT_DIST:
		_face(pp)
		_play("idle")
		_escort_wait -= delta
		if _escort_wait <= 0.0:
			_escort_wait = 4.0
			say(manager._line_or(self, "guard_escort_wait", ["Anda! Por aqui.", "Não fique para trás.", "Siga-me. Sem gracinha."]), 2.0)
		return
	_escort_wait = 0.0
	if escort_arrived() or _path.is_empty():
		if escort_arrived():
			_face(pp)
			_play("idle")
			return
		# A rota pode desaparecer quando o chunk/nav é reconstruído ou quando
		# os dois guardas se bloqueiam. Recalcula periodicamente e usa um avanço
		# curto como último recurso para não deixar a escolta congelada.
		_escort_repath_left -= delta
		if _escort_repath_left <= 0.0:
			_escort_repath_left = ESCORT_REPATH_TIME
			var target := nav.nearest_free(escort_to) if nav else escort_to
			_path = nav.path(position, target) if nav else PackedVector2Array([target])
		if _path.is_empty():
			var fallback := escort_to - position
			if fallback.length() > 1.0:
				var step := SPEED * 1.2 * delta
				position = position.move_toward(escort_to, step)
				_set_dir(fallback)
				_play("walk")
			else:
				_play("idle")
			return
		_face(pp)
		_play("idle")
		return
	var next := _path[0]
	var v := next - position
	var step := SPEED * 1.2 * delta
	if v.length() <= step:
		position = next
		_path.remove_at(0)
	else:
		var before := position
		position = manager.separated_step(self, next, step)
		if position.distance_to(before) < 0.1:
			# quem está no caminho abre passagem (a escolta tem prioridade);
			# o 2º guarda espera o 1º passar em vez de empurrar
			var r: float = NpcManager.NPC_RADIUS
			var o = manager.npc_at(self, position + v.normalized() * r, r)
			if o and o.escort_to != Vector2.INF:
				if escort_slot < o.escort_slot:
					o._make_way_cd = 0.0
					o.make_way(v.normalized())
			elif o and not o.talking:
				o._make_way_cd = 0.0
				o.make_way(v.normalized())
			_escort_stuck_left += delta
			if _escort_stuck_left >= ESCORT_STUCK_TIME:
				_escort_stuck_left = 0.0
				_escort_sidestep(v.normalized())
		else:
			_escort_stuck_left = 0.0
		_face_motion(position - before, v, delta)
	_play("walk")

func _engage(t: Node2D) -> void:
	if fight_target == null:
		_fight_home = position
	fight_target = t
	_path = PackedVector2Array()

func _flee_from(from: Vector2) -> void:
	_flee_left = 2.5
	var away := (position - from).normalized()
	if away == Vector2.ZERO:
		away = Vector2.from_angle(randf() * TAU)
	var t := position + away * 90.0
	_goal = t
	_path = nav.path(position, nav.nearest_free(t)) if nav else PackedVector2Array([t])

# testemunha corre até o guarda para denunciar
func run_to(target: Vector2) -> void:
	_flee_left = 6.0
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
		if not _path.is_empty():
			var next := _path[0]
			var v := next - position
			if v.length() <= FLEE_SPEED * delta:
				position = next
				_path.remove_at(0)
			else:
				var before := position
				position = manager.separated_step(self, next, FLEE_SPEED * delta)
				_face_motion(position - before, v, delta)
			_play("walk")
		else:
			_flee_left = 0.0
		if _flee_left <= 0.0:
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
		if not is_instance_valid(e) or bool(e.get("is_dead")):
			continue
		var d := global_position.distance_to(e.global_position)
		if d < r:
			r = d
			best = e
	return best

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
		_go_to(_fight_home)
		return false
	var tp: Vector2 = t.global_position
	var d := position.distance_to(tp)
	_face(tp)
	if d > GUARD_REACH:
		position = manager.separated_step(self, tp, GUARD_SPEED * delta)
		_play("run")   # perseguindo: corre (sem folha de correr, anda)
		return true
	if _hit_cd <= 0.0:
		_hit_cd = GUARD_COOLDOWN
		_play("attack")
		t.call("take_damage", GUARD_DAMAGE, self)   # Player e Enemy: (dano, quem)
	elif _hit_cd < GUARD_COOLDOWN - 0.45:
		_play("idle")
	return true


# ─── Dentro de um interior (Interior.gd) ─────────────────────────────────────
# Cópia do NPC que aparece na sala enquanto a rotina diz que ele está nesta
# construção: fica parado ou dá uns passos, conversa normalmente e, quando a
# rotina manda sair, vai até o tapete e some pela porta.
var room = null                     # Interior
var _room_goal := Vector2.INF
var _room_wait := 0.0
var _room_check := 1.0
var _room_leaving := false

func enter_room(r, from_door: bool) -> void:
	room = r
	inside = false
	visible = true
	_path = PackedVector2Array()
	if from_door:
		# acabou de entrar: aparece na soleira subindo
		global_position = r.door_point()
		_door_busy = true
		modulate.a = 0.0
		direction = "up"
		_play("walk")
		var tw := create_tween().set_parallel(true)
		tw.tween_property(self, "position", r.door_point() - Vector2(0, 26), DOOR_TIME * 2.0)
		tw.tween_property(self, "modulate:a", 1.0, DOOR_TIME)
		await tw.finished
		_door_busy = false
		_room_wait = randf_range(0.5, 2.0)
	else:
		global_position = r.free_spot(self)
		direction = ["down", "left", "right"][randi() % 3]
		_play("idle")
		_room_wait = randf_range(1.0, 6.0)

func _room_process(delta: float) -> void:
	_update_player_proximity(delta)
	_hit_cd -= delta
	_hurt_left -= delta
	if talking or _hurt_left > 0.0 or not state.alive:
		return
	_room_check -= delta
	if _room_check <= 0.0 and not _room_leaving and not manager.is_room_guest(def.id, str(room.building.get("id", ""))):
		_room_check = 1.0
		var b: Dictionary = manager.block_for(def, manager.hour())
		if not NpcRoutine.inside_for(def, b) or NpcRoutine.building_for(def, b) != room.building.get("id", ""):
			_room_leaving = true
			_room_goal = room.door_point() - Vector2(0, 14)
	if _room_goal == Vector2.INF:
		_room_wait -= delta
		if _room_wait <= 0.0:
			_room_goal = room.free_spot(self)
		return
	var v := _room_goal - global_position
	var step := SPEED * delta
	if v.length() <= step:
		global_position = _room_goal
		_room_goal = Vector2.INF
		_play("idle")
		_room_wait = randf_range(3.0, 9.0)
		if _room_leaving:
			_leave_room()
		return
	var nxt := global_position + v.normalized() * step
	if room.blocked(self, nxt) and not _room_leaving:
		_room_goal = Vector2.INF   # alguém no caminho: fica e tenta outro lugar depois
		_play("idle")
		_room_wait = randf_range(1.0, 3.0)
		return
	global_position = nxt
	_set_dir(v)
	_play("walk")

func _leave_room() -> void:
	_door_busy = true
	direction = "down"
	_play("walk")
	var tw := create_tween().set_parallel(true)
	tw.tween_property(self, "position", room.door_point() + Vector2(0, 8), DOOR_TIME * 1.5)
	tw.tween_property(self, "modulate:a", 0.0, DOOR_TIME * 1.5)
	await tw.finished
	queue_free()
