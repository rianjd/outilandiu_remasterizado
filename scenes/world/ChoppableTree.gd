extends Node2D
class_name ChoppableTree
# Árvore do pack (images/pack/trees.png, tools/world/pack_trees.py) que o
# jogador corta. Todas as árvores do mapa são destas: build_world.py planta a
# floresta (tools/world/forest.py) e o World cria uma por objeto "tree".
# Três machadadas derrubam; cai o que a árvore tinha (data/world/drops.json), fica o toco e ela volta a crescer.
#
# A arte do pack é desenhada 1:1 no mundo (mesma densidade dos personagens; o
# "res" do json permite outra), com a base do tronco na origem do nó (y-sort).
# Balanço e rebrota são tweens. O corte é no próprio desenho (tools/world/queda_grava.py): o talho que
# cresce a cada machadada, o toco e a faixa da queda são da mesma árvore, para os dois lados. A faixa
# (images/pack/queda/<variante>) abre em segundo plano na 1ª machadada e é solta quando a árvore some.

const HITS := 3
const REGROW_TIME := 90.0
const REACH := 22.0                  # distância da base do tronco
const SHEET := "res://images/pack/trees.png"
const META := "res://images/pack/trees.json"
const DEFAULT_VARIANT := "green_tree2"
const CORTE := "res://images/pack/trees_corte"
const QUEDA := "res://images/pack/queda/"
const SOMBRA_DEITADA := Color(0.1, 0.07, 0.14, 0.31)

static var _variants := {}           # id -> dados do json
static var _cortes := {}             # id -> toco, talhos, lado para onde sempre cai (0 = longe do machado)
static var _res := 2.0
static var _shadow_tex: Texture2D

var variant := DEFAULT_VARIANT       # definido pelo World antes de entrar na árvore
var hits_left := HITS
var felled_msec := -1                # quando caiu (o streaming guarda ao descarregar o chunk)
var sprite: Sprite2D
var _stump: Sprite2D
var _talho: Sprite2D
var _tomba: Sprite2D                 # a árvore caindo, e a sombra dela no chão
var _tomba_sombra: Sprite2D
var _pedida := false                 # a faixa da queda já está sendo aberta
var _madeira := []                   # o que ainda vai cair dela: [[item, quantidade]]
var _lado := 1                       # para onde ela cai
var _shadow: Sprite2D
var _body: StaticBody2D
var _tween: Tween

func _ready() -> void:
	add_to_group("interactables")
	add_to_group("trees")
	_load_meta()
	if not _variants.has(variant):
		variant = DEFAULT_VARIANT
	var v: Dictionary = _variants[variant]
	var k := 1.0 / _res

	_shadow = Sprite2D.new()
	_shadow.texture = _shadow_texture()
	var sw: float = float(v.rect[2]) * k * 0.62
	_shadow.scale = Vector2(sw / 64.0, sw * 0.32 / 24.0)
	_shadow.z_index = -1               # acima do chão, abaixo de tudo que anda
	add_child(_shadow)

	_stump = _peca()
	_tomba_sombra = _peca()
	_tomba_sombra.z_index = -1
	_tomba = _peca()
	_lado = int(_cortes[variant].cai) if int(_cortes[variant].cai) != 0 else 1
	_mostra(_stump, _cortes[variant].toco[str(_lado)])
	_stump.visible = false

	sprite = Sprite2D.new()
	sprite.centered = false
	sprite.texture = SheetCut.of(SHEET, v.rect)
	sprite.offset = -Vector2(float(v.base[0]), float(v.base[1]))
	sprite.scale = Vector2.ONE * k
	add_child(sprite)
	AmbientFx.apply_to_sprite(sprite, float(v.canopy_y))
	_talho = _peca()
	_talho.reparent(sprite, false)
	_talho.scale = Vector2.ONE

	# tronco sólido: só onde ele toca o chão, para passar por trás da copa
	_body = StaticBody2D.new()
	for r in _pegada():
		_body.shape_owner_add_shape(_body.create_shape_owner(_body), ChunkStreamer.rect_shape(r.size))
		_body.shape_owner_set_transform(_body.get_shape_owners()[-1], Transform2D(0.0, r.get_center()))
	add_child(_body)
	_set_solid(true)

# Tronco em pé bloqueia (física e caminhos do NavService); toco não
var _nav_cells := {}

func _set_solid(on: bool) -> void:
	_body.process_mode = Node.PROCESS_MODE_INHERIT if on else Node.PROCESS_MODE_DISABLED
	_set_nav(on)

func _set_nav(on: bool) -> void:
	var nav := NavService.find(get_tree())
	if nav == null or on == not _nav_cells.is_empty():
		return
	if on:
		for r in _pegada():
			for c in nav.cells_of(Rect2(global_position + r.position, r.size)):
				_nav_cells[c] = true
	for c in _nav_cells:
		nav.set_obstacle(c, on)
	if not on:
		_nav_cells.clear()

func _pegada() -> Array:
	return PackSprite.pegada("tree:" + variant).r.map(func(r): return Rect2(r[0], r[1], r[2], r[3]))

func _exit_tree() -> void:
	_set_nav(false)
	_entrega()                 # saiu de perto no meio da queda: a madeira cai do mesmo jeito
	if _pedida:
		_faixa()

# ─── Arte ─────────────────────────────────────────────────────────────────────

static func _load_meta() -> void:
	if not _variants.is_empty():
		return
	var j = (load(META) as JSON).data
	_res = float(j.get("res", 2))
	for v in j.variants:
		_variants[str(v.id)] = v
	_cortes = (load(CORTE + ".json") as JSON).data

func _peca() -> Sprite2D:
	var s := Sprite2D.new()
	s.centered = false
	s.region_enabled = true
	s.texture = load(CORTE + ".png")
	s.scale = Vector2.ONE / _res
	s.visible = false
	add_child(s)
	return s

# p: [x, y, largura, altura, pé x, pé y] na folha
func _mostra(s: Sprite2D, p: Array) -> void:
	s.region_rect = Rect2(p[0], p[1], p[2], p[3])
	s.offset = -Vector2(p[4], p[5])
	s.visible = true

static func variant_ids() -> Array:
	_load_meta()
	return _variants.keys()

static func _shadow_texture() -> Texture2D:
	if _shadow_tex:
		return _shadow_tex
	var img := Image.create(64, 24, false, Image.FORMAT_RGBA8)
	for y in 24:
		for x in 64:
			var d := Vector2((x - 31.5) / 32.0, (y - 11.5) / 12.0).length()
			var a := clampf((1.0 - d) * 2.2, 0.0, 1.0) * 0.32
			img.set_pixel(x, y, Color(0.12, 0.2, 0.12, a))
	_shadow_tex = ImageTexture.create_from_image(img)
	return _shadow_tex

# ─── Estado ───────────────────────────────────────────────────────────────────

func is_standing() -> bool:
	return hits_left > 0

func _new_tween() -> Tween:
	if _tween and _tween.is_valid():
		_tween.kill()
	_tween = create_tween()
	return _tween

func _show_standing() -> void:
	sprite.visible = true
	sprite.rotation = 0.0
	sprite.modulate.a = 1.0
	sprite.scale = Vector2.ONE / _res
	_shadow.visible = true
	_stump.visible = false
	_talho.visible = false
	AmbientFx.apply_to_sprite(sprite, float(_variants[variant].canopy_y))

func _show_stump() -> void:
	sprite.visible = false
	_shadow.visible = false
	_stump.visible = true
	AmbientFx.remove_from_sprite(sprite)
	for p in [_tomba, _tomba_sombra]:
		p.visible = false
		p.texture = null               # solta a faixa

# ─── Interação ────────────────────────────────────────────────────────────────

func interact_label() -> String:
	return "Cortar"

func can_interact(player: Node2D) -> bool:
	return is_standing() and player.position.distance_to(position) <= REACH

func interact(player: Node2D) -> void:
	player.chop(self)

# Uma machadada (chamada pelo jogador no quadro do impacto)
func chop_hit(player: Node2D) -> void:
	if not is_standing():
		return
	hits_left -= 1
	if not _pedida and hits_left > 0:
		_pedida = ResourceLoader.load_threaded_request(QUEDA + variant + ".png") == OK
	_chips()
	_leaves(6)
	var side := signf(position.x - player.position.x)
	if side == 0.0:
		side = 1.0
	Efeitos.toca(self, "machadada", {"dir": Vector2(side, 0), "alt": 8.0, "alvo": player})
	if hits_left > 0:
		_lado = int(_cortes[variant].cai) if int(_cortes[variant].cai) != 0 else int(side)
		_mostra(_talho, _cortes[variant].talho[str(_lado)][HITS - 1 - hits_left])
		# balança para longe do machado e volta
		var t := _new_tween()
		t.tween_property(sprite, "rotation", 0.035 * side, 0.07)
		t.tween_property(sprite, "rotation", -0.02 * side, 0.12)
		t.tween_property(sprite, "rotation", 0.008 * side, 0.1)
		t.tween_property(sprite, "rotation", 0.0, 0.1)
		return
	_madeira = Drops.cai(variant)
	_lado = int(_cortes[variant].cai) if int(_cortes[variant].cai) != 0 else int(side)
	_fall()
	PlayerLog.add("arvore")
	felled_msec = Time.get_ticks_msec()
	_set_solid(false)
	get_tree().create_timer(REGROW_TIME).timeout.connect(_regrow)

# Estala no talho, tomba longe do machado, bate, fica um instante no chão e se desfaz em madeira
func _fall() -> void:
	AmbientFx.remove_from_sprite(sprite)
	var quadros: Array = (load(QUEDA + variant + ".json") as JSON).data[str(_lado)]
	_tomba.texture = _faixa()
	_tomba_sombra.texture = _tomba.texture
	sprite.visible = false
	_mostra(_stump, _cortes[variant].toco[str(_lado)])
	move_child(_stump, _tomba.get_index())
	var t := _new_tween()
	for q in quadros:
		t.tween_callback(_quadro.bind(q))
		t.tween_interval(q[0])
	t.tween_callback(_show_stump)

func _faixa() -> Texture2D:
	var f := QUEDA + variant + ".png"
	var tex: Texture2D = ResourceLoader.load_threaded_get(f) if _pedida else load(f)
	_pedida = false
	return tex

# q: [segundos, marca, quanto já deitou, pedaço da faixa]
func _quadro(q: Array) -> void:
	var p: Array = q[3]
	var deitou := float(q[2])
	_mostra(_tomba, p)
	_mostra(_tomba_sombra, p)
	_tomba_sombra.scale.y = (0.25 + 0.75 * deitou) / _res
	_tomba_sombra.position.y = 4.0
	_tomba_sombra.modulate = Color(SOMBRA_DEITADA, SOMBRA_DEITADA.a * deitou)
	_shadow.modulate.a = 1.0 - deitou
	_shadow.position.x = (float(p[2]) * 0.5 - float(p[4])) / _res
	if deitou > 0.0:
		move_child(_stump, -1)         # deitada, a boca do tronco encosta atrás do toco
	var folha := str(_variants[variant].leaf)
	var meio := global_position + Vector2(_shadow.position.x, 1.0)
	match str(q[1]):
		"estala":
			Efeitos.toca(self, "arvore_estala", {"dir": Vector2(_lado, 0), "alt": float(_cortes[variant].alto) / _res})
			_leaves(8)
		"bate":
			Efeitos.toca(self, "arvore_cai", {"em": meio + Vector2(0, maxf(4.0, (float(p[3]) - float(p[5])) * 0.55) / _res), "dir": Vector2.DOWN})      # na beira da copa
			_folhas(folha, meio, 1.0)
			if variant.begins_with("snow"):
				Efeitos.toca(self, "neve_solta", {"em": meio})
		"some":
			_folhas(folha, meio, 0.5)
			_entrega()

func _folhas(folha: String, onde: Vector2, forca: float) -> void:
	if folha != "":
		Efeitos.toca(self, "folhas_voam", {"em": onde, "cor": Color(folha), "forca": forca, "alt": 6.0})

# A madeira cai ao longo do tronco; onde não dá para pisar, no pé da árvore
func _entrega() -> void:
	var world := get_tree().get_first_node_in_group("world")
	for c in _madeira:
		var onde := position + Vector2(_lado * randf_range(12, 26), randf_range(3, 9))
		if world and world.has_method("spawn_drop"):
			world.spawn_drop(onde if world.is_walkable(onde) else position + Vector2(randf_range(-12, 12), randf_range(4, 10)), c[0], c[1])
	_madeira = []

# Chunk recarregado: a árvore volta como toco e rebrota no tempo que faltava
func restore_felled(elapsed: float) -> void:
	if elapsed >= REGROW_TIME:
		return
	hits_left = 0
	felled_msec = Time.get_ticks_msec() - int(elapsed * 1000.0)
	_set_solid(false)
	_show_stump()
	get_tree().create_timer(REGROW_TIME - elapsed).timeout.connect(_regrow)

func _regrow() -> void:
	if not is_inside_tree() or is_standing():
		return
	_talho.visible = false
	_shadow.position.x = 0.0
	_shadow.modulate.a = 1.0
	sprite.visible = true
	sprite.rotation = 0.0
	sprite.modulate.a = 1.0
	sprite.scale = Vector2.ONE / _res * 0.15
	var t := _new_tween()
	t.tween_property(sprite, "scale", Vector2.ONE / _res, 1.4).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	t.tween_callback(func():
		hits_left = HITS
		_set_solid(true)
		_show_standing())

# ─── Partículas ───────────────────────────────────────────────────────────────

# Lascas de madeira saltando do tronco
func _chips() -> void:
	var p := CPUParticles2D.new()
	p.one_shot = true
	p.emitting = true
	p.amount = 8
	p.lifetime = 0.45
	p.explosiveness = 1.0
	p.direction = Vector2(0, -1)
	p.spread = 70.0
	p.initial_velocity_min = 40.0
	p.initial_velocity_max = 70.0
	p.gravity = Vector2(0, 220)
	p.scale_amount_min = 1.0
	p.scale_amount_max = 1.5
	p.color = Color("c8a06a")
	p.position = Vector2(0, -8)
	p.z_index = 3
	add_child(p)
	get_tree().create_timer(0.6).timeout.connect(p.queue_free)

# Folhas caindo da copa, na cor do json ("leaf"); vazia = árvore seca, não solta folha
func _leaves(amount: int) -> void:
	var v: Dictionary = _variants[variant]
	if not is_inside_tree() or v.leaf.is_empty():
		return
	var p := CPUParticles2D.new()
	p.one_shot = true
	p.emitting = true
	p.amount = amount
	p.lifetime = 1.1
	p.explosiveness = 0.85
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(float(v.rect[2]) / _res * 0.35, 8)
	p.direction = Vector2(0, 1)
	p.spread = 40.0
	p.initial_velocity_min = 8.0
	p.initial_velocity_max = 20.0
	p.gravity = Vector2(0, 30)
	p.angular_velocity_min = -180.0
	p.angular_velocity_max = 180.0
	p.scale_amount_min = 1.0
	p.scale_amount_max = 1.5
	p.color = Color(v.leaf)
	p.position = Vector2(0, -(float(v.base[1]) - float(v.canopy_y) * 0.6) / _res)
	p.z_index = 3
	add_child(p)
	get_tree().create_timer(1.3).timeout.connect(p.queue_free)

# ─── Profundidade ─────────────────────────────────────────────────────────────
# O World usa y-sort: a posição do nó é a base do tronco, então a copa cobre o
# jogador quando ele está atrás e fica atrás dele quando ele está na frente.
