extends QuestInteract

# Bicho de missão: um ponto cuja "peca" é uma folha animada (<peca>.png e .json: "cell", "anchor",
# "anims" {row, frames, loop, ms}) e que vive em "pousos"; vale o 1º cujo "when" passa.
#   {"when": {...}, "em": lugar, "sobe": [x, y], "pose": "parado_geada"}   parado num lugar da missão
#   {"when": {...}, "ombro": ator ou "player"}      no ombro de alguém ("ombro" da folha: [x, y, atrás, espelho])
# Nunca some nem surge à vista: sai voando para "rumo", de lá chega, e de um pouso a outro vai voando.
# A fala do ponto pede a pose (QuestInteract.work_done) e uma conversa, pelo efeito
# "bicho": {"id", "pose", "segundos"}; "vai" é ir embora até o pouso mudar.

const VOO := 130.0       # px por segundo
var _folha: Dictionary = {}
var _pouso := -1         # o de agora; -1 = nenhum
var _foi := -1           # pouso que ele deixou ("vai")
var _pose := ""          # pedida pela fala em curso
var voando := false
var anim := ""
var _t := 0.0
var _topos: Dictionary = {}

func _refresh() -> void:
	if _spr == null or not _folha.is_empty():
		return
	_folha = JSON.parse_string(FileAccess.get_file_as_string(PECAS + peca() + ".json"))
	_spr.texture = load(PECAS + peca() + ".png")
	_spr.centered = false
	_spr.region_enabled = true
	_spr.visible = false
	add_to_group("bicho_" + peca())
	_quadro("parado", 0.0)

func ve() -> void:     # quem decide se está à vista é o voo
	pass

func aparece() -> bool:
	return _spr.visible

func posa(pose: String, segundos := 0.0) -> void:
	if segundos > 0.0:     # de passagem: volta ao que fazia
		get_tree().create_timer(segundos).timeout.connect(posa.bind(""))
	if pose == "vai":
		_foi = _pouso
		voando = _spr.visible
		_pose = ""
		return
	_pose = pose
	if pose != "":
		_foi = -1     # chamado de volta: chega voando

func _physics_process(delta: float) -> void:
	var pousos: Array = spec.pousos
	var i := -1
	if qs._dura(qid, spec):
		var env: Dictionary = qs.env_for(qid)
		for k in pousos.size():
			if DialogueRules.check(pousos[k].get("when", {}), env):
				i = k
				break
	var alvo := _lugar(pousos[i]) if i >= 0 and i != _foi else {}
	if i != _pouso:
		_pouso = i
		_foi = -1
		voando = _spr.visible or (not alvo.is_empty() and _na_vista(alvo.pe + alvo.sobe))
	elif not _spr.visible and not alvo.is_empty() and pousos[i].has("em") and _na_vista(alvo.pe + alvo.sobe):
		voando = true
	if voando:
		_voa(alvo, delta)
	elif alvo.is_empty():     # quem o leva entrou em casa ou saiu de perto: foi junto
		_spr.visible = false
	else:
		_pousa_em(alvo)
	var qual := _pose if _pose != "" else str(pousos[maxi(_pouso, 0)].get("pose", "parado"))
	if voando:
		qual = "voa" if anim == "voa" or (anim == "decola" and _t >= _dura_anim("decola")) else "decola"
	_quadro(qual, delta)

func _pousa_em(alvo: Dictionary) -> void:
	var salto: bool = not _spr.visible or position.distance_to(alvo.pe) > 24.0
	position = alvo.pe
	_spr.position = alvo.sobe
	_vira(alvo.esq)
	z_index = 0
	_spr.visible = true
	if salto:
		reset_physics_interpolation()

# voa em linha reta do que se vê até o pouso; sem pouso, segue para "rumo" até sair da vista
func _voa(alvo: Dictionary, delta: float) -> void:
	var rumo: Vector2 = qs.place_pos(qid, {"place": str(spec.get("rumo", ""))})
	var de := position + _spr.position
	var chega := not alvo.is_empty()
	var ate: Vector2 = alvo.pe + alvo.sobe if chega else Vector2.ZERO
	if not _spr.visible:
		if not chega:
			voando = false
			return
		var fora := ate.direction_to(rumo) if ate != rumo else Vector2.RIGHT
		de = ate
		for n in 60:     # até sair da tela
			if not _na_vista(de):
				break
			de += fora * 32.0
		_spr.visible = true
		position = de
		reset_physics_interpolation()
	elif not chega:
		ate = de + de.direction_to(rumo) * 64.0
		if not _na_vista(de):
			voando = false
			_spr.visible = false
			return
	var passo := de.move_toward(ate, VOO * delta)
	position = passo
	_spr.position = Vector2.ZERO
	z_index = 40     # no ar, por cima de casa e gente
	if absf(ate.x - de.x) > 1.0:
		_vira(ate.x < de.x)
	if chega and passo.distance_to(ate) < 1.0:
		voando = false
		_pousa_em(alvo)

# {pe: o chão que o ordena, sobe: do chão ao desenho, esq: virado para a esquerda}; {} = quem o leva não está
func _lugar(p: Dictionary) -> Dictionary:
	if p.has("em"):
		var s: Array = p.get("sobe", [0, 0])
		return {"pe": qs.place_pos(qid, {"place": str(p.em)}), "sobe": Vector2(s[0], s[1]), "esq": str(p.get("olha", "")) == "left"}
	var quem: Node2D = qs.player if str(p.ombro) == "player" else qs.npcs.npcs.get(qs.actor_id(qid, str(p.ombro)))
	if not is_instance_valid(quem) or not quem.is_visible_in_tree():
		return {}
	var o: Dictionary = _folha.ombro
	var lado := str(quem.direction) if o.has(quem.direction) else str(quem.facing_h)
	var v: Array = o[lado]
	var desce := Vector2(0, -0.5 if v[2] else 0.5)     # atrás ou na frente de quem carrega
	return {"pe": quem.global_position + desce, "sobe": Vector2(v[0], v[1] + _respiro(quem.sprite)) - desce, "esq": bool(v[3])}

# quanto o corpo subiu ou desceu no quadro de agora (respiração e passo)
func _respiro(s: AnimatedSprite2D) -> float:
	return (_topo(s.sprite_frames.get_frame_texture(s.animation, s.frame))
		- _topo(s.sprite_frames.get_frame_texture(s.animation, 0))) * s.scale.y

func _topo(t: Texture2D) -> int:
	if not _topos.has(t):
		_topos[t] = t.get_image().get_used_rect().position.y
	return _topos[t]

func _na_vista(p: Vector2) -> bool:
	return not qs.npcs.fora_da_vista(p)

func _vira(esq: bool) -> void:
	var x: float = _folha.anchor[0]
	_spr.flip_h = esq
	_spr.offset = -Vector2(_folha.cell[0] - x if esq else x, _folha.anchor[1])

func _dura_anim(nome: String) -> float:
	return (_folha.anims[nome].ms as Array).reduce(func(s, ms): return s + float(ms), 0.0) / 1000.0

func _quadro(nome: String, delta: float) -> void:
	if not _folha.anims.has(nome):
		nome = "parado"
	_t = 0.0 if nome != anim else _t + delta
	anim = nome
	var a: Dictionary = _folha.anims[nome]
	var resto := fposmod(_t, _dura_anim(nome)) if a.loop else _t
	var f := 0
	while f < int(a.frames) - 1 and resto >= float(a.ms[f]) / 1000.0:
		resto -= float(a.ms[f]) / 1000.0
		f += 1
	_spr.region_rect = Rect2(f * _folha.cell[0], int(a.row) * _folha.cell[1], _folha.cell[0], _folha.cell[1])
