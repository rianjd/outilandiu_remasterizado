extends RefCounted
class_name NavAgent
# Quem anda pelo NavService: NPC, guarda, inimigo, chefe (e o jogador, só como
# corpo que os outros evitam). Uma instância por corpo.
# steer() devolve para onde ir agora (perseguição com física):
#  ● alvo à vista (linha livre com a largura do corpo): vai reto, sem caminho;
#  ● senão segue o caminho do NavService, refeito quando o alvo anda
#    GOAL_MOVED px ou a cada REPATH s, e na hora se o corpo empacar;
#  ● fora da grade (ou sem orçamento e sem caminho): vai reto, como antes.

const REPATH := 0.6
const GOAL_MOVED := 24.0
const REACH := 6.0
const LOS_EVERY := 0.2
const STUCK_TIME := 0.8
const STUCK_DIST := 3.0

var large := false
var meio := Vector2.ZERO        # metade da pegada (corpo maior que um tile); ZERO = a da classe
var path := PackedVector2Array()
var goal := Vector2.INF
var direct := false

var _repath_left := 0.0
var _los_left := 0.0
var _stuck_left := STUCK_TIME
var _stuck_from := Vector2.INF

func _init(is_large := false) -> void:
	large = is_large

# Corpo com esta pegada: mais largo que um tile não entra em vão de 1 tile e passa pelo meio do de 2
static func com_pegada(size: Vector2) -> NavAgent:
	var a := NavAgent.new(size.x > NavService.T)
	if a.large:
		a.meio = size / 2.0
	a.radius = maxf(size.x, 12.0)   # distância mínima até outro corpo
	return a

func reset() -> void:
	path = PackedVector2Array()
	goal = Vector2.INF
	direct = false
	_repath_left = 0.0
	_los_left = 0.0
	_stuck_from = Vector2.INF

# Direção normalizada de pos até target; ZERO = chegou
func steer(nav: NavService, pos: Vector2, target: Vector2, delta: float) -> Vector2:
	if pos.distance_to(target) <= REACH:
		path = PackedVector2Array()
		return Vector2.ZERO
	if nav == null or not nav.covers(pos) or not nav.covers(target):
		direct = true
		goal = target
		return pos.direction_to(target)
	_repath_left -= delta
	_los_left -= delta
	var stuck := _check_stuck(pos, delta)
	if _los_left <= 0.0 or stuck:
		_los_left = LOS_EVERY
		direct = not stuck and nav.budget_left() and nav.clear_line(pos, target, large, meio)
		if direct:
			path = PackedVector2Array()
			goal = target
	if direct:
		goal = target
		return pos.direction_to(target)
	var moved := goal == Vector2.INF or goal.distance_to(target) > GOAL_MOVED
	if path.is_empty() or stuck or (moved and _repath_left <= 0.0) \
			or (_repath_left <= 0.0 and goal.distance_to(target) > 2.0):
		if nav.budget_left():
			path = nav.find_path(pos, target, large, {}, meio)
			goal = target
			_repath_left = REPATH + randf() * 0.2   # espalha os pedidos pelos quadros
			if stuck and path.size() > 1 and pos.distance_to(path[0]) < REACH * 3.0:
				path.remove_at(0)
		elif path.is_empty():
			return pos.direction_to(target)
	while not path.is_empty() and pos.distance_to(path[0]) <= REACH:
		path.remove_at(0)
	if path.is_empty():
		return pos.direction_to(target)
	return pos.direction_to(path[0])

func _check_stuck(pos: Vector2, delta: float) -> bool:
	if _stuck_from == Vector2.INF:
		_stuck_from = pos
		_stuck_left = STUCK_TIME
		return false
	_stuck_left -= delta
	if _stuck_left > 0.0:
		return false
	var stuck := pos.distance_to(_stuck_from) < STUCK_DIST
	_stuck_from = pos
	_stuck_left = STUCK_TIME
	return stuck

# ─── Multidão: um só jeito de andar em grupo (NPC, guarda, inimigo, jogador) ──
# Todo corpo que anda se registra no NavService (NavService.register) e os
# outros enxergam o trecho à frente dele (ahead_points). As regras valem igual
# para todos:
#  ● trechos que se encostam no MESMO instante (ponto i contra ponto i±2):
#    quem vem depois na precedência (prioridade menor; empate: id menor) refaz o
#    caminho UMA vez em volta do trecho do outro (custo na grade, não bloqueio)
#    e segue; sem volta, espera parado até o outro passar (YIELD_WAIT);
#  ● o passo nunca entra em outro corpo (step_toward); já colado, só aceita
#    passo que afasta;
#  ● sem chegar 4 px mais perto do próximo ponto em 1 s: contorna por um lado
#    fixo do corpo; depois de 3 contornos desiste (GAVE_UP: faz a ação onde está);
#  ● parado no caminho de alguém: dá um passo para o lado (make_way);
#  ● parado e sobreposto a outro: sai andando até um ponto livre (unstack);
#  ● corpo guiado por gente (o jogador) não abre passagem: quem anda é que contorna,
#    a ENCOSTO px dele; sem espaço ao lado, recua até sair do rumo dele, espera ele
#    passar e segue (_recua). Nunca o atravessa nem o empurra.
# Prioridade: escolta > fuga/perseguição > rotina (quem tem mais, passa).

const PLAN_AHEAD := 64.0      # px do trecho comparado (≈ 2 s andando)
const PLAN_SAMPLE := 8.0      # px entre pontos do trecho
const YIELD_SCAN := 0.2
const YIELD_WAIT := 1.5       # espera no máximo isto (depois o contorno resolve)
const APERTO := 2.0           # dois contornos sem achar passagem: passa entre quem está de viagem
const ENCOSTO := 14.0         # px entre quem anda e um corpo guiado (corpos de 12x6: não se tocam)
const RECUO := 12             # tiles que se recua, no máximo, para sair da frente dele
const AVOID_CELL := 40.0      # custo da célula do trecho do outro
const AVOID_SIDE := 8.0       # custo das vizinhas (raio do corpo > meio tile)
enum { MOVED, BLOCKED, WAITING, ARRIVED, GAVE_UP }

var body: Node2D              # quem anda
var foot := Vector2.ZERO      # dos pés até a posição do corpo (inimigo: pé abaixo da origem)
var nav: NavService
var id := ""                  # desempate estável de quem cede
var priority := 0
var radius := 18.0            # distância mínima entre corpos
var solid := true             # conta como corpo para os outros (dentro de casa: não)
var yields := true            # parado, abre passagem quando alguém pede
var guiado := false           # quem manda nele é o jogador: não cede, os outros cedem
var rumo := Vector2.ZERO      # guiado: para onde andou por último
var _visto := Vector2.INF
var _refugio := Vector2.INF   # para onde recuou por último
var ignore: Node2D            # pode encostar neste (alvo da briga)
var stepping_aside := false   # desgrudando: o ponto já é livre, vai reto
var wait_left := 0.0
var make_way_cd := 0.0
var _scan_t := 0.0
var _detours := 0
var _aperto := 0.0            # segundos passando espremido por quem também está de viagem (vão de uma pessoa só)
var _prog_d := INF
var _prog_t := 0.0

func pos() -> Vector2:
	return body.global_position + foot

func _set_pos(p: Vector2) -> void:
	body.global_position = p - foot

func active() -> bool:
	return solid and is_instance_valid(body) and body.is_visible_in_tree()

func standing() -> bool:
	return (path.is_empty() and not direct) or wait_left > 0.0

# Rumo novo: caminho pela grade até target (fora dela, reto)
func go(target: Vector2) -> void:
	stepping_aside = false
	wait_left = 0.0
	goal = target
	path = nav.path(pos(), target) if nav else PackedVector2Array([target])
	_reset_progress()

func stop() -> void:
	path = PackedVector2Array()
	wait_left = 0.0
	stepping_aside = false

# Pontos a cada PLAN_SAMPLE px pelo caminho (o 1º é onde está); parado: só ele
# (`esperando`: o trecho que ele andaria se não estivesse à espera)
func ahead_points(dist := PLAN_AHEAD, esperando := false) -> PackedVector2Array:
	var p := pos()
	var out := PackedVector2Array([p])
	if standing() and not (esperando and not path.is_empty()):
		return out
	var prev := p
	var walked := 0.0
	var next_at := PLAN_SAMPLE
	# indo reto ao alvo (perseguição à vista): o trecho é a reta até ele
	for q in (PackedVector2Array([goal]) if direct and path.is_empty() else path):
		var seg := prev.distance_to(q)
		while next_at <= walked + seg and next_at <= dist:
			out.append(prev.move_toward(q, next_at - walked))
			next_at += PLAN_SAMPLE
		walked += seg
		if next_at > dist:
			break
		prev = q
	return out

# Distância que mantenho de o
func _folga(o: NavAgent) -> float:
	return ENCOSTO if o.guiado else radius

# Guiado: o rumo sai do que ele andou (um salto grande é teleporte: sem rumo)
func _olha_rumo() -> void:
	var d := pos() - _visto if _visto != Vector2.INF else Vector2.INF
	if d.length() > PLAN_AHEAD:
		rumo = Vector2.ZERO
	elif d.length() >= 4.0:
		rumo = d.normalized()
	else:
		return
	_visto = pos()

# Fora da faixa que o guiado o vai percorrer
func _fora_do_rumo(p: Vector2, o: NavAgent) -> bool:
	return Geometry2D.get_closest_point_to_segment(p, o.pos(), o.pos() + o.rumo * PLAN_AHEAD * 2.0).distance_to(p) >= ENCOSTO

# Sai da frente de o: anda até o tile livre mais perto fora do rumo dele, sem passar por
# ele, e de lá retoma o destino. false = já está fora (é só esperar) ou não há para onde.
func _recua(o: NavAgent) -> bool:
	if _fora_do_rumo(pos(), o):
		return false
	var ini := nav.cell_of(pos())
	var perto_dele := minf(ENCOSTO, pos().distance_to(o.pos()))
	var dele := o.pos().direction_to(pos())
	var para := signf(o.rumo.cross(dele)) * PI / 2.0        # o lado em que já estou; no meio, o meu lado fixo
	var lado := Vector2i(o.rumo.rotated(para if absf(o.rumo.cross(dele)) > 0.01 else _side()).round())
	var veio := {ini: ini}
	var fila: Array[Vector2i] = [ini]
	var i := 0
	while i < fila.size():
		var c := fila[i]
		i += 1
		if c != ini and _fora_do_rumo(nav.center_of(c), o):
			var volta := PackedVector2Array()
			while c != ini:
				volta.append(nav.center_of(c))
				c = veio[c]
			volta.reverse()
			var fim := volta[volta.size() - 1]
			if nav.clear_line(pos(), fim) and Geometry2D.get_closest_point_to_segment(o.pos(), pos(), fim).distance_to(o.pos()) >= perto_dele - 0.5:
				volta = PackedVector2Array([fim])
			elif nav.walkable(pos() + dele * ENCOSTO):      # colado: primeiro um passo para trás
				volta.insert(0, pos() + dele * ENCOSTO)
			volta.append_array(nav.path(fim, goal))
			path = volta
			direct = false
			wait_left = 0.0
			if fim != _refugio:       # preso indo para o mesmo lugar: _check_progress resolve
				_refugio = fim
				_reset_progress()
			return true
		for d: Vector2i in [lado, -lado, Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			var n := c + d
			var p := nav.center_of(n)
			if absi(d.x) + absi(d.y) == 1 and not veio.has(n) and maxi(absi(n.x - ini.x), absi(n.y - ini.y)) <= RECUO \
					and nav.walkable(p) and p.distance_to(o.pos()) >= perto_dele and nav.near(p, 0.0, self).all(func(x): return x == o):
				veio[n] = c
				fila.append(n)
	return false

func _collides(mine: PackedVector2Array, theirs: PackedVector2Array, r := radius) -> bool:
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

# Passo à frente deste corpo (quem passa primeiro)
func precedes(o: NavAgent) -> bool:
	return priority > o.priority or (priority == o.priority and id > o.id)

func conflict() -> NavAgent:
	if nav == null:
		return null
	var mine := ahead_points()
	var p := pos()
	for o: NavAgent in nav.near(p, PLAN_AHEAD * 2.0 + radius, self):
		if o.guiado:
			o._olha_rumo()
			if o.body != ignore and o.pos().distance_to(goal) >= radius and _collides(ahead_points(PLAN_AHEAD, true), o.ahead_points(), ENCOSTO):
				return o
			continue
		var standing_o := o.standing()
		if standing_o and o.pos().distance_to(goal) < radius * 2.5:
			continue          # parado no meu destino: a chegada já trata (para ao lado)
		if standing_o and o.pos().distance_to(p) < radius:
			continue          # parado e já colado em mim: o unstack separa
		if _collides(mine, o.ahead_points()):
			return o
	return null

# true = esperando (não anda neste quadro)
func yield_scan(delta: float) -> bool:
	if wait_left > 0.0:
		wait_left -= delta
	_scan_t -= delta
	if _scan_t > 0.0:
		return wait_left > 0.0
	_scan_t = YIELD_SCAN
	var o := conflict()
	if o == null:
		if wait_left > 0.0:
			wait_left = 0.0
			_reset_progress()
		return false
	if o.guiado:
		if _replan_around(o) or _recua(o):
			return false
		if wait_left <= 0.0:
			wait_left = YIELD_WAIT
			_detours += 1
		return true
	var standing_o := o.standing()
	if not standing_o and precedes(o):
		return wait_left > 0.0   # o outro cede
	if wait_left > 0.0:
		return true               # já esperando: continua até o outro passar
	if nav and _replan_around(o):
		return false
	if standing_o:
		return false              # sem volta: chega perto e ele abre passagem
	wait_left = YIELD_WAIT
	return true

func _replan_around(o: NavAgent) -> bool:
	var costs := {}
	for q in o.ahead_points(PLAN_AHEAD * 1.5):
		var c := nav.cell_of(q)
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				var k := c + Vector2i(dx, dy)
				var custo := AVOID_CELL if k == c else AVOID_SIDE
				if o.guiado:          # rente a ele se passa; um passo em diagonal chega mais perto (d / raiz de 2)
					var d := nav.center_of(k).distance_to(o.pos())
					custo = AVOID_CELL if d < ENCOSTO else 2.0 if d < ENCOSTO * sqrt(2.0) else 0.0
				costs[k] = maxf(float(costs.get(k, 0.0)), custo)
	costs.erase(nav.cell_of(pos()))   # de onde saio não pesa
	var np := nav.path_avoiding(pos(), goal, costs, large, meio)
	if np.is_empty():
		return false
	var old := path
	var was_direct := direct
	path = np
	direct = false
	if _collides(ahead_points(PLAN_AHEAD, true), o.ahead_points(), _folga(o)):
		path = old
		direct = was_direct
		return false
	_los_left = 1.0           # segue o contorno antes de voltar a ir reto
	wait_left = 0.0
	_reset_progress()
	return true

func _reset_progress() -> void:
	_prog_d = INF
	_prog_t = 0.0

# Lado fixo do corpo (dois de um encontro de frente vão para lados opostos)
func _side() -> float:
	return PI * 0.5 if absi(hash(id)) % 2 == 0 else -PI * 0.5

func free_at(p: Vector2) -> bool:
	return nav == null or (nav.walkable(p) and nav.body_at(p, radius, self) == null)

func _desiste() -> bool:
	if _detours <= 3:
		return false
	_detours = 0
	stop()
	goal = pos()
	return true

# true = desistiu (3 contornos sem chegar)
func _check_progress(delta: float, next: Vector2) -> bool:
	var d := pos().distance_to(next)
	if d < _prog_d - 4.0:
		_prog_d = d
		_prog_t = 0.0
		return false
	_prog_t += delta
	if _prog_t < 1.0:
		return false
	_reset_progress()
	_detours += 1
	if _detours == 2:
		_aperto = APERTO
	if _desiste():
		return true
	var dir := (next - pos()).normalized()
	for side in [_side(), -_side()]:
		var detour: Vector2 = pos() + dir.rotated(side) * radius * 1.6 + dir * radius
		if free_at(detour):
			path.insert(0, detour)
			return false
	return false

# Parado no caminho de quem vem de from_dir: um passo para o lado
func make_way(from_dir: Vector2) -> void:
	if make_way_cd > 0.0 or not yields:
		return
	make_way_cd = 1.5
	for side in [_side(), -_side()]:
		var t: Vector2 = pos() + from_dir.rotated(side) * radius * 1.4
		if free_at(t):
			path = PackedVector2Array([t])
			goal = t
			return

# Corpo em que o passo de origin a cand entraria (chegando mais perto), ou null
func _barra(origin: Vector2, cand: Vector2) -> NavAgent:
	for o: NavAgent in nav.near(origin, radius + origin.distance_to(cand) + 1.0, self):
		if o.body == ignore or _aperto > 0.0 and not o.path.is_empty():
			continue
		var d := cand.distance_to(o.pos())
		if d < _folga(o) and d < origin.distance_to(o.pos()):
			return o
	return null

# Passo reto até target que não entra em outro corpo; colado, só se afasta (ou dá a volta
# rente a ele, se é um guiado: ele não vai sair)
func step_toward(target: Vector2, step: float) -> Vector2:
	var origin := pos()
	var cand := origin.move_toward(target, step)
	if nav == null:
		return cand
	var o := _barra(origin, cand)
	if o:
		if not o.guiado:
			return origin
		var volta := o.pos().direction_to(origin).orthogonal()
		var para := volta.dot(target - origin)
		cand = origin + volta * step * (signf(para) if absf(para) > 0.5 else signf(_side()))
		if _barra(origin, cand):
			return origin
	if not nav.walkable(cand) and nav.walkable(origin):
		return origin
	return cand

# Anda pelo caminho um quadro. Quem chama cuida da animação e do que fazer ao
# chegar (ARRIVED) ou desistir (GAVE_UP).
func follow(delta: float, speed: float) -> int:
	make_way_cd -= delta
	_aperto -= delta
	if path.is_empty():
		return ARRIVED
	if not stepping_aside and _aperto <= 0.0 and yield_scan(delta):
		return GAVE_UP if _desiste() else WAITING
	var p := pos()
	var next := path[0]
	var v := next - p
	var step := speed * delta
	# o destino final já tem alguém parado e estou perto: chegou (ao lado)
	if nav and path.size() == 1 and p.distance_to(next) < radius * 2.5:
		var o := nav.body_at(next, radius, self)
		if o and o.path.is_empty():
			path = PackedVector2Array()
			return ARRIVED
	if v.length() <= step:
		_set_pos(next if stepping_aside else step_toward(next, v.length()))
		if pos().distance_to(next) < 0.5:
			path.remove_at(0)
			_reset_progress()
			if path.is_empty():
				return ARRIVED
		return MOVED
	_set_pos(p.move_toward(next, step) if stepping_aside else step_toward(next, step))
	var moved := pos().distance_to(p) >= step * 0.3
	if not moved and nav:
		# quem está parado no meu caminho abre passagem
		var o := nav.body_at(pos() + v.normalized() * radius, radius, self)
		if o and o.path.is_empty():
			o.make_way(v.normalized())
	if _check_progress(delta, next):
		return GAVE_UP
	return MOVED if moved else BLOCKED

# Parado e sobreposto a outro corpo: começa a sair andando para um ponto livre
func unstack() -> bool:
	if nav == null:
		return false
	var push := Vector2.ZERO
	var r := radius - 3.0   # folga: não briga com o desvio
	for o: NavAgent in nav.near(pos(), r, self):
		if o.body == ignore:
			continue
		var v := pos() - o.pos()
		var d := v.length()
		if d < r:
			push += (v / d if d > 0.01 else Vector2.from_angle(float(absi(hash(id)) % 360) * PI / 180.0)) * (r - d)
	if push.length() < 1.0:
		return false
	var away := push.normalized()
	# cercado de gente: o segundo anel (1 px a mais: à distância exata o arredondamento recusa)
	for longe in [radius + 1.0, radius * 2.0]:
		for ang in [0.0, 0.6, -0.6, 1.2, -1.2, 2.0, -2.0]:
			var t: Vector2 = pos() + away.rotated(ang) * longe
			if free_at(t):
				path = PackedVector2Array([t])
				goal = t     # o lugar novo vira o lugar dele (não volta para o antigo)
				stepping_aside = true
				return true
	return false

# Perseguição com física (inimigo): mesmas regras da multidão, devolve a
# velocidade. Caminho/linha de visão do steer(); antes de andar, cede ou
# contorna o trecho dos outros (yield_scan) e não entra em ninguém
# (step_toward); travado por alguém parado: pede passagem.
func chase(nav_s: NavService, target: Vector2, delta: float, speed: float) -> Vector2:
	make_way_cd -= delta
	var p := pos()
	var dir := steer(nav_s, p, target, delta)
	if dir == Vector2.ZERO:
		return Vector2.ZERO
	if yield_scan(delta):
		return Vector2.ZERO
	var step := speed * delta
	if step_toward(p + dir * maxf(step, 1.0) * 2.0, maxf(step, 1.0)) == p:
		var o := nav.body_at(p + dir * radius, radius, self) if nav else null
		if o and o.standing():
			o.make_way(dir)
		return Vector2.ZERO
	return dir * speed
