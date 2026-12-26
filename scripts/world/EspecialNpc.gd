class_name EspecialNpc
# O especial na mão de um morador em briga (guarda). Mesmo dado e mesma conta do jogador; a
# diferença é o aviso: ele para na pose de preparo, e quem sai da frente ou o acerta escapa.

# Pode usar agora em `alvo`? (perto o bastante, contando o bote, e sem parede no meio)
static func alcanca(n: VillagerNpc, alvo: Node2D) -> bool:
	var e := Especial.de(n.especie)
	if e.is_empty() or not n.sprite.sprite_frames.has_animation(SpriteLibrary.resolve(n.sprite.sprite_frames, "especial", n.direction, n.facing_h)):
		return false
	var ate := maxf(float(e.get("surge", 0.0)), (float(e.alcance) + maxf(0.0, float(e.get("avanca", 0.0)))) * 0.85)
	return n.global_position.distance_to(alvo.global_position) <= ate \
		and (n.nav == null or not n.nav.covers(n.global_position) or n.nav.clear_line(n.global_position, alvo.global_position))

# Ainda vale continuar o golpe?
static func _segue(n, vez: int) -> bool:      # sem tipo: ele pode ter sumido na espera
	return is_instance_valid(n) and n.is_inside_tree() and n.especial_vez == vez and n.no_especial and n.state.alive and n.state.health > 0.0

static func usa(n: VillagerNpc, alvo: Node2D) -> void:
	var regra: Dictionary = Especial.dados().regra.npc
	var e := Especial.de(n.especie)
	n.comeca_especial(randf_range(regra.espera[0], regra.espera[1]))
	var vez := n.especial_vez
	var arvore := n.get_tree()
	var dir := n.global_position.direction_to(alvo.global_position)
	var alto := Efeitos.altura(n)
	n.toca_especial(dir)
	var s := n.sprite
	var anim := String(s.animation)
	var bote := float(e.get("bote", Player.ESPECIAL_BOTE))
	var ate_acertar := SpriteLibrary.hit_time(s.sprite_frames, anim)
	var resto := SpriteLibrary.duration(s.sprite_frames, anim) - ate_acertar

	# o aviso: segura o quadro de preparo
	var preparo := maxf(0.0, ate_acertar - bote) * 0.5
	Efeitos.toca(n, "esp_aviso", {"alt": alto * 0.5, "cor": Color(e.cor) if e.has("cor") and e.cor != "elemento" else Color("ffd870")})
	await arvore.create_timer(preparo).timeout
	if not _segue(n, vez):
		return
	s.pause()
	await arvore.create_timer(float(regra.aviso)).timeout
	if not _segue(n, vez):
		return
	s.play()
	await arvore.create_timer(maxf(0.0, ate_acertar - bote - preparo)).timeout
	if not _segue(n, vez):
		return
	n.especial_prepara = false          # daqui em diante não se interrompe mais
	if not is_instance_valid(alvo) or n.fight_target != alvo or not n._target_alive(alvo):
		n.no_especial = false            # rendeu-se, morreu: ele baixa o golpe
		return

	if e.has("guarda"):
		n.guarda = {"ate": Time.get_ticks_msec() + int(float(e.guarda.s) * 1000.0), "mult": float(e.guarda.mult), "devolve": float(e.guarda.get("devolve", 0.0))}
	if e.has("surge"):
		dir = _surge(n, alvo, dir)
	if e.has("isca"):
		EspecialIsca.deixa(n, float(e.isca))
		_bate(n, e, dir)
	if e.has("salta"):
		var base := s.position.y
		n.create_tween().tween_method(func(k: float): s.position.y = base - roundf(sin(k * PI) * float(e.salta)), 0.0, 1.0, bote)
	if e.has("gira"):
		resto = maxf(resto, float(e.gira))
		n.gira_especial(float(e.gira))
	if float(e.get("avanca", 0.0)) != 0.0:
		var ate := NavService.empurrao(n, n.nav, dir * float(e.avanca), Vector2.ZERO, n.mover) - n.global_position + n.position
		n.create_tween().tween_property(n, "position", ate, bote)
	await arvore.create_timer(bote).timeout
	if not _segue(n, vez):
		return
	if e.has("tiro"):
		Efeitos.toca(n, str(e.efeito), _golpe(n, e, dir))
		EspecialTiro.solta(n, e, dir, VillagerNpc.GUARD_DAMAGE, alto * 0.5, _pegou.bind(n, e, dir, 1))
	elif not e.has("isca"):
		_bate(n, e, dir)
	if e.has("segura"):
		s.pause()
		await arvore.create_timer(float(e.segura)).timeout
		if not _segue(n, vez):
			return
		s.play()
		Efeitos.toca(n, "rocha_solta", {"alt": alto * 0.5})
	await arvore.create_timer(resto).timeout
	if _segue(n, vez):
		n.no_especial = false

static func _golpe(n: VillagerNpc, e: Dictionary, dir: Vector2) -> Dictionary:
	var o := {"dir": dir, "alt": Efeitos.altura(n) * 0.5}
	if e.has("cor"):
		o.cor = ElementConfig.color(n.element) if e.cor == "elemento" else Color(e.cor)
	return o

static func _bate(n: VillagerNpc, e: Dictionary, dir: Vector2) -> void:
	Efeitos.toca(n, str(e.efeito), _golpe(n, e, dir))
	_pegou(n, e, dir, Especial.bate(n, e, dir, VillagerNpc.GUARD_DAMAGE))

static func _pegou(n: VillagerNpc, e: Dictionary, dir: Vector2, quantos: int) -> void:
	if quantos <= 0 or not is_instance_valid(n):
		return
	Efeitos.toca(n, "golpe_critico", {"dir": dir})
	if e.has("cura"):
		var volta := VillagerNpc.GUARD_DAMAGE * float(e.mult) * float(e.cura) * (float(e.noite) if Especial.noite() else 1.0)
		n.state.health = minf(1.0, n.state.health + volta / VillagerNpc.GUARD_HP)
		Efeitos.toca(n, "esp_cura", {"alt": Efeitos.altura(n) * 0.5})

# Aparece do outro lado do alvo, se houver chão livre
static func _surge(n: VillagerNpc, alvo: Node2D, dir: Vector2) -> Vector2:
	var p := alvo.global_position + dir * 20.0
	if n.nav and not n.nav.clear_line(alvo.global_position, p):
		return dir
	Efeitos.toca(n, "sombra_some", {"alt": Efeitos.altura(n) * 0.5})
	n.global_position = p
	Efeitos.toca(n, "sombra_some", {"alt": Efeitos.altura(n) * 0.2, "forca": 0.35})
	n.toca_especial(-dir, false)
	return -dir
