class_name EspecialBicho
# O especial das criaturas: `especial` de cada uma em data/world/criaturas.json. Primeiro a
# preparação do desenho (é o aviso; `quadro` diz onde ela acaba, sem ele o quadro `hit`), depois uma das formas daqui. Levar um golpe ou ser parado
# por um estado corta o especial no meio.

const PE := 5.0                  # px que o corpo de uma pessoa ocupa além do ponto do pé

# ─── Quem é pego ─────────────────────────────────────────────────────────────

# Pessoas com o pé a `raio` px deste ponto do chão (o chão é visto achatado)
static func pessoas(de: Node, onde: Vector2, raio: float) -> Array:
	return (de.get_tree().get_nodes_in_group("player") + de.get_tree().get_nodes_in_group("npcs")).filter(func(p):
		var d: Vector2 = p.global_position - onde
		return Vector2(d.x, d.y * 1.5).length() < raio + PE and (not p.is_dead if p is Player else p.has_method("can_be_hit") and p.can_be_hit()))

# Um acerto: dano, empurrão e estado. false = escapou (dash)
static func atinge(alvo: Node2D, ataque: float, e: Dictionary, de: Node2D, dir := Vector2.ZERO) -> bool:
	if alvo is Player and alvo.is_dodging:
		return false
	if alvo is Player and is_instance_valid(de) and de is Enemy:      # vale para o dano e para o estado
		ataque *= de.peso_no_jogador()
	var dano := ataque * float(e.get("mult", 1.0))
	var empurra := float(e.get("empurra", 0.0))
	if alvo is Player:
		alvo.take_damage(dano, de, 0.0)
		alvo.tranco(de, empurra, dir)      # joga mesmo com o dano barrado
	else:
		alvo.take_hit(dano, de, empurra)
	if e.has("estado") and alvo.get("estados"):      # a isca é só um pano: não fica presa nem tonta
		alvo.estados.poe(str(e.estado.tipo), float(e.estado.s), de, ataque, bool(e.estado.get("desenho", true)))
	return true

# ─── Usar ────────────────────────────────────────────────────────────────────

static func pronto(b: Enemy, alvo: Node2D) -> bool:
	var e: Dictionary = b.cfg.get("especial", {})
	if e.is_empty() or b.especial_left > 0.0:
		return false
	var d := b.global_position.distance_to(alvo.global_position)
	var mgr = b.get_tree().get_first_node_in_group("world_memory")
	return d >= float(e.de) and d <= float(e.ate) and (mgr == null or mgr.line_clear(b.global_position, alvo.global_position))

static func _cortado(b) -> bool:
	return not is_instance_valid(b) or b.is_dead or b.is_noc or b.estados.parado() or not String(b.sprite.animation).begins_with("special")

static func _espera(b: Enemy, s: float) -> void:
	await b.get_tree().create_timer(s).timeout

static func usa(b: Enemy, alvo: Node2D) -> void:
	var e: Dictionary = b.cfg.especial
	b.is_attacking = true
	b.especial_left = float(e.espera)
	b.direction = b.global_position.direction_to(alvo.global_position)
	b._anda(Vector2.ZERO)
	b._play(b._anim("special"), true)
	var fr := b.sprite.sprite_frames
	var anim := b.sprite.animation
	var acerta := SpriteLibrary.time_until(fr, anim, int(e.quadro)) if e.has("quadro") else SpriteLibrary.hit_time(fr, anim)
	await _espera(b, acerta)
	if not _cortado(b):
		if not is_instance_valid(alvo):      # sumiu no preparo: o gesto sai no vazio
			alvo = null
		await {"golpe": _golpe, "fila": _fila, "projetil": _projetil, "corrida": _corrida, "fio": _fio, "travessia": _travessia,
			"cerco": _cerco, "leque": _leque}[e.forma].call(b, alvo, e, SpriteLibrary.duration(fr, anim) - acerta)
	if is_instance_valid(b):
		b.embalo = Vector2.ZERO
		b.is_attacking = false
		b._rest_left = float(b.cfg.get("attack_rest", 0.0))

static func _golpe(b: Enemy, _alvo: Node2D, e: Dictionary, resto: float) -> void:
	var onde := b.global_position + _chao(b.direction, float(e.adiante))
	Perigo.nasce(b, onde - Vector2(0, float(e.get("atras", 0.0))), e, str(e.desenho))
	_efeito(b, e, onde, b.direction)
	await _espera(b, resto)

static func _efeito(b: Enemy, e: Dictionary, onde: Vector2, dir: Vector2, forca := 1.0) -> void:
	if e.has("efeito"):
		Efeitos.toca(b, str(e.efeito), {"em": onde, "dir": dir, "forca": forca})

# Sopro em leque: o desenho dele é o efeito que a folha chama neste quadro
static func _leque(b: Enemy, _alvo: Node2D, e: Dictionary, resto: float) -> void:
	for p in pessoas(b, b.global_position, float(e.alcance)):
		var d: Vector2 = p.global_position - b.global_position
		if absf(b.direction.angle_to(d)) <= deg_to_rad(float(e.abre)) * 0.5:
			atinge(p, b.attack_damage, e, b, b.direction)
	await _espera(b, resto)

# Raízes correm pelo chão até o alvo, rompem onde ele estava e pegam quem ainda está lá no quadro hit
static func _cerco(b: Enemy, alvo: Node2D, e: Dictionary, resto: float) -> void:
	var onde := alvo.global_position if is_instance_valid(alvo) else b.global_position + _chao(b.direction, float(e.de))
	var rumo := b.global_position.direction_to(onde)
	var comeco := b.global_position + rumo * 30.0
	var fim := onde - rumo * 12.0
	var n := int(e.n)
	var falta := SpriteLibrary.hit_time(b.sprite.sprite_frames, b.sprite.animation) - SpriteLibrary.time_until(b.sprite.sprite_frames, b.sprite.animation, int(e.quadro))
	_efeito(b, e, onde + rumo * 16.0, -rumo, 0.7)
	for k in n:
		Perigo.nasce(b, comeco.lerp(fim, float(k) / maxf(n - 1, 1)) + Vector2(0, 3 if k % 2 else -3), {}, str(e.caminho))
		await _espera(b, float(e.demora) / n)
		if not is_instance_valid(b):
			return
	for k in e.desenho.size():
		Perigo.nasce(b, onde + Vector2(0, k * 2 - 1), {"dura": e.estado.s}, str(e.desenho[k]))
	await _espera(b, falta - float(e.demora))
	if _cortado(b):
		return
	for p in pessoas(b, onde, float(e.raio)):
		atinge(p, b.attack_damage, e, b)
	await _espera(b, resto - falta)

# Some em fumaça, passa pelo alvo, vira para as costas dele e bate
static func _travessia(b: Enemy, alvo: Node2D, e: Dictionary, resto: float) -> void:
	await _espera(b, resto)
	if _cortado(b) or not is_instance_valid(alvo):
		return
	var tree := b.get_tree()
	var vel := float(b.folha.extra.passada.special_vai)
	var corpo := alvo as PhysicsBody2D      # só corpo tem colisão para furar
	var meta := alvo.global_position + b.global_position.direction_to(alvo.global_position) * float(e.alem)
	var dir := b.global_position.direction_to(meta)
	var longe := b.global_position.distance_to(meta)
	var andou := 0.0
	var preso := 0
	var pegos := []
	if corpo:
		b.add_collision_exception_with(corpo)
	while not _cortado(b) and andou < longe and preso <= 8:
		b.direction = dir
		b.embalo = dir * vel
		b._play(b._anim("special_vai"))
		var antes := b.global_position
		await tree.physics_frame
		if not is_instance_valid(b):
			return
		var passo := b.global_position.distance_to(antes)
		andou += passo
		if e.get("cruza", false):
			for p in pessoas(b, b.global_position, float(e.raio)):
				if not pegos.has(p) and atinge(p, b.attack_damage, e, b, dir):
					pegos.append(p)
		preso = preso + 1 if passo < 0.5 else 0
	b.embalo = Vector2.ZERO
	if is_instance_valid(corpo):
		b.remove_collision_exception_with(corpo)
	if _cortado(b) or not is_instance_valid(alvo):
		return
	b.direction = b.global_position.direction_to(alvo.global_position)
	b._play(b._anim("special_fim"), true)
	var fr := b.sprite.sprite_frames
	var anim := b.sprite.animation
	if e.get("cruza", false):      # já feriu na passagem: só assenta
		await _espera(b, SpriteLibrary.duration(fr, anim))
		return
	var acerta := SpriteLibrary.hit_time(fr, anim)
	await _espera(b, acerta)
	if _cortado(b):
		return
	for p in pessoas(b, b.global_position + _chao(b.direction, float(e.adiante)), float(e.raio)):
		atinge(p, b.attack_damage, e, b, b.direction)
	await _espera(b, SpriteLibrary.duration(fr, anim) - acerta)

# Lança o fio, prende, arrasta para perto a cada mão que troca e amarra o alvo ali
static func _fio(b: Enemy, alvo: Node2D, e: Dictionary, resto: float) -> void:
	if not is_instance_valid(alvo) or absf(b.direction.angle_to(alvo.global_position - b.global_position)) > deg_to_rad(float(e.abre)) \
			or b.global_position.distance_to(alvo.global_position) > float(e.ate) + 20.0 or (alvo is Player and alvo.is_dodging):
		await _espera(b, resto)
		return
	var tree := b.get_tree()
	var fio := Fio.new()
	fio.de = b
	fio.alvo = alvo
	var voa := float(e.voa)      # o fio é filho do bicho: some junto com ele
	fio.voa = voa
	b.add_child(fio)
	await _espera(b, voa)
	resto -= voa
	if _cortado(b) or not is_instance_valid(alvo) or not atinge(alvo, b.attack_damage, e, b) or not alvo.get("estados"):
		if is_instance_valid(fio):
			fio.queue_free()
		if is_instance_valid(b):
			await _espera(b, maxf(resto, 0.0))
		return
	var casulo := Perigo.nasce(b, alvo.global_position + Vector2(0, 1), {"dura": float(e.estado.s) + 0.4}, str(e.segura), {"segue": alvo})
	var fr := b.sprite.sprite_frames
	var anim := b.sprite.animation
	var de := int(e.puxa[0])
	var ate := int(e.puxa[1])
	var inicio := alvo.global_position
	var fim := b.global_position + b.global_position.direction_to(inicio) * float(e.ate_px)
	if b.global_position.distance_to(inicio) < float(e.ate_px):
		fim = inicio
	while not _cortado(b) and is_instance_valid(alvo) and b.sprite.animation == anim and b.sprite.frame <= ate and b.sprite.is_playing():
		var k := b.sprite.frame
		if k >= de:
			var u := minf(1.0, b.sprite.frame_progress + 0.15)
			var parte := (k - de + 1.0 - (1.0 - u) * (1.0 - u)) / (ate - de + 1.0)
			_arrasta(alvo, inicio.lerp(fim, parte))
		await tree.physics_frame
	var solto := not _cortado(b) and is_instance_valid(alvo)
	if is_instance_valid(fio):
		fio.queue_free()
	if not is_instance_valid(b):
		return
	if not solto:
		if is_instance_valid(casulo):
			casulo.queue_free()
		return
	Perigo.nasce(b, alvo.global_position + Vector2(0, 1), {"dura": float(e.estado.s)}, str(e.amarra), {"segue": alvo})
	await _espera(b, maxf(SpriteLibrary.duration(fr, anim) - SpriteLibrary.time_until(fr, anim, ate + 1), 0.0))

# Puxado à força, sem atravessar parede
static func _arrasta(alvo: Node2D, para: Vector2) -> void:
	var corpo: NavAgent = alvo.nav_body if alvo is Player else alvo.mover
	var nav: NavService = alvo.nav_body.nav if alvo is Player else alvo.nav
	alvo.global_position = NavService.empurrao(alvo, nav, para - alvo.global_position, Vector2.ZERO, corpo)

# O fio esticado da fiandeira até o alvo: 1 px com halo e contas de luz que correm para a aranha
# (o mesmo desenho de fio() em tools/sprites/monstros_fx.py)
class Fio extends Node2D:
	const CLARO := Color8(244, 250, 200)
	const MEIO := Color8(186, 216, 122)
	const HALO := Color8(120, 160, 84, 105)

	var de: Enemy
	var alvo: Node2D
	var voa := 0.08
	var _t := 0.0

	func _physics_process(delta: float) -> void:
		_t += delta
		if not is_instance_valid(alvo) or not is_instance_valid(de) or de.is_dead:
			queue_free()
			return
		show_behind_parent = String(de.sprite.animation).contains("_up")      # de costas o fio sai por trás dela
		queue_redraw()

	func _draw() -> void:
		var pontas: Array = de.folha.extra.fio.get(String(de.sprite.animation), [])
		if pontas.is_empty() or not is_instance_valid(alvo):
			return
		var p: Array = pontas[mini(de.sprite.frame, pontas.size() - 1)]
		var a := Vector2(p[0], p[1])
		var c := alvo.global_position - de.global_position
		c += Vector2(-signf(c.x) * 5.0, -10.0)
		c = a.lerp(c, minf(1.0, _t / voa))
		var folga := maxf(0.0, 5.0 * (1.0 - _t / 0.2))
		var n := int(maxf(maxf(absf(c.x - a.x), absf(c.y - a.y)), 1.0))
		var nucleo := {}
		var halo := {}
		for i in n + 1:
			var u := float(i) / n
			var q := Vector2i(a.lerp(c, u) + Vector2(0, folga * 4.0 * u * (1.0 - u)))
			nucleo[q] = CLARO if fposmod(i + _t * 150.0, 17.0) < 4.0 else MEIO
			for v in [Vector2i.DOWN, Vector2i.UP, Vector2i.RIGHT, Vector2i.LEFT]:
				halo[q + v] = true
		for q in halo:
			if not nucleo.has(q):
				draw_rect(Rect2(q, Vector2.ONE), HALO)
		for q in nucleo:
			draw_rect(Rect2(q, Vector2.ONE), nucleo[q])

static func _projetil(b: Enemy, alvo: Node2D, e: Dictionary, resto: float) -> void:
	var sai := b.global_position + _chao(b.direction, float(e.adiante))
	var para := sai.direction_to(alvo.global_position) if is_instance_valid(alvo) else b.direction
	Perigo.nasce(b, sai, e, str(e.desenho), {"vel": para * float(e.vel)})
	await _espera(b, resto)

static func _fila(b: Enemy, _alvo: Node2D, e: Dictionary, resto: float) -> void:
	var pegos := {}
	var dir := b.direction
	var antes := b.global_position
	for i in int(e.n):
		var p := b.global_position + _chao(dir, float(e.adiante) + i * float(e.passo))
		var mgr = b.get_tree().get_first_node_in_group("world_memory")
		if mgr and not mgr.line_clear(antes, p):
			break
		antes = p
		Perigo.nasce(b, p, e, str(e.desenho[i % e.desenho.size()]), {"pegos": pegos})
		await _espera(b, float(e.cada))
		resto -= float(e.cada)
		if _cortado(b):
			return
	await _espera(b, maxf(resto, 0.0))

# Ponto adiante no chão: para cima e para baixo a distância encolhe, como na arte
static func _chao(dir: Vector2, px: float) -> Vector2:
	return Vector2(dir.x, dir.y * 0.8) * px

static func _corrida(b: Enemy, alvo: Node2D, e: Dictionary, resto: float) -> void:
	await _espera(b, resto)
	if _cortado(b):
		return
	var tree := b.get_tree()
	var vel := float(b.folha.extra.passada.special_vai)
	var dir := b.direction
	var lado := dir.orthogonal() * float(e.get("ao_lado", 0.0)) * (1.0 if randf() < 0.5 else -1.0)
	var solta: Dictionary = e.get("solta", {})
	var pegos := {}
	var trilha := {}                  # brasas da mesma corrida: pisar em duas não dói em dobro
	var andou := 0.0
	var soltou := 0.0
	var preso := 0
	while not _cortado(b) and andou < float(e.corre):
		if is_instance_valid(alvo) and andou < float(e.corre) * 0.6:
			var quer := b.global_position.direction_to(alvo.global_position + lado)
			var t := deg_to_rad(float(e.vira)) * b.get_physics_process_delta_time()
			dir = dir.rotated(clampf(dir.angle_to(quer), -t, t))
		b.direction = dir
		b.embalo = dir * vel
		b._play(b._anim("special_vai"))
		var antes := b.global_position
		await tree.physics_frame
		if _cortado(b):
			break
		var passo := b.global_position.distance_to(antes)
		andou += passo
		preso = preso + 1 if passo < 0.5 else 0
		if preso > 8:                 # água ou beira do mapa: não passa dali
			break
		if not solta.is_empty() and andou - soltou >= float(solta.cada):
			soltou = andou
			Perigo.nasce(b, b.global_position - dir * 8.0, solta, str(solta.desenho), {"pegos": trilha})
		var trombou := false
		for p in pessoas(b, b.global_position + _chao(dir, 8.0), float(e.raio)):
			if not pegos.has(p) and atinge(p, b.attack_damage, e, b, dir):
				pegos[p] = true
				trombou = not e.has("ao_lado")
		if trombou:
			break
		if b.parede():
			if e.has("bate"):
				Efeitos.toca(b, "pancada", {"em": b.global_position + dir * 12.0, "dir": dir, "forca": Efeitos.peso(b)})
				b.estados.poe(str(e.bate.tipo), float(e.bate.s), b)
			break
	if _cortado(b):
		return
	# freia: desliza até parar
	b._play(b._anim("special_fim"), true)
	var dura := SpriteLibrary.duration(b.sprite.sprite_frames, b.sprite.animation)
	var foi := 0.0
	while foi < dura and not _cortado(b):
		foi += b.get_physics_process_delta_time()
		b.embalo = dir * vel * pow(maxf(0.0, 1.0 - foi / (dura * 0.7)), 2.0)
		await tree.physics_frame
