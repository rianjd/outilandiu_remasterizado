class_name EspecialBicho
# O especial das criaturas: `especial` de cada uma em data/world/criaturas.json. Primeiro a
# preparação do desenho (é o aviso), depois uma das formas daqui. Levar um golpe ou ser parado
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
	var dano := ataque * float(e.get("mult", 1.0))
	var empurra := float(e.get("empurra", 0.0))
	if alvo is Player:
		alvo.take_damage(dano, de)
		if empurra > 0.0:
			var v := (dir if dir != Vector2.ZERO else de.global_position.direction_to(alvo.global_position)) * empurra
			alvo.create_tween().set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT).tween_property(alvo, "global_position",
				NavService.empurrao(alvo, alvo.nav_body.nav, v, Vector2.ZERO, alvo.nav_body), 0.15)
	else:
		alvo.take_hit(dano, de, empurra)
	if e.has("estado"):
		alvo.estados.poe(str(e.estado.tipo), float(e.estado.s), de, ataque)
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
	var acerta := SpriteLibrary.hit_time(fr, anim)
	await _espera(b, acerta)
	if not _cortado(b):
		await {"golpe": _golpe, "fila": _fila, "projetil": _projetil, "corrida": _corrida}[e.forma].call(b, alvo, e, SpriteLibrary.duration(fr, anim) - acerta)
	if is_instance_valid(b):
		b.embalo = Vector2.ZERO
		b.is_attacking = false
		b._rest_left = float(b.cfg.get("attack_rest", 0.0))

static func _golpe(b: Enemy, _alvo: Node2D, e: Dictionary, resto: float) -> void:
	Perigo.nasce(b, b.global_position + _chao(b.direction, float(e.adiante)), e, str(e.desenho))
	await _espera(b, resto)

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
