extends Node2D
class_name ChoppableTree
# Árvore do pack (images/pack/trees.png, tools/world/pack_trees.py) que o
# jogador corta. Todas as árvores do mapa são destas: build_world.py planta a
# floresta (tools/world/forest.py) e o World cria uma por objeto "tree".
# Três machadadas derrubam; cai madeira, fica o toco e ela volta a crescer.
#
# A arte do pack é desenhada 1:1 no mundo (mesma densidade dos personagens; o
# "res" do json permite outra), com a base do tronco na origem do nó (y-sort).
# Sem folhas de animação: balanço, queda e rebrota são tweens.

const HITS := 3
const REGROW_TIME := 90.0
const REACH := 22.0                  # distância da base do tronco
const WOOD_DROPS := 2
const SHEET := "res://images/pack/trees.png"
const META := "res://images/pack/trees.json"
const DEFAULT_VARIANT := "green_tree2"

static var _variants := {}           # id -> dados do json
static var _res := 2.0
static var _shadow_tex: Texture2D

var variant := DEFAULT_VARIANT       # definido pelo World antes de entrar na árvore
var hits_left := HITS
var felled_msec := -1                # quando caiu (o streaming guarda ao descarregar o chunk)
var sprite: Sprite2D
var _stump: Sprite2D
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

	_stump = Sprite2D.new()
	_stump.centered = false
	_stump.scale = Vector2.ONE * k
	if v.has("stump"):
		_stump.texture = SheetCut.of(SHEET, v.stump.rect)
		_stump.offset = -Vector2(float(v.stump.base[0]), float(v.stump.base[1]))
	_stump.visible = false
	add_child(_stump)

	sprite = Sprite2D.new()
	sprite.centered = false
	sprite.texture = SheetCut.of(SHEET, v.rect)
	sprite.offset = -Vector2(float(v.base[0]), float(v.base[1]))
	sprite.scale = Vector2.ONE * k
	add_child(sprite)
	AmbientFx.apply_to_sprite(sprite, float(v.canopy_y))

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

# ─── Arte ─────────────────────────────────────────────────────────────────────

static func _load_meta() -> void:
	if not _variants.is_empty():
		return
	var j = (load(META) as JSON).data
	_res = float(j.get("res", 2))
	for v in j.variants:
		_variants[str(v.id)] = v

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
	AmbientFx.apply_to_sprite(sprite, float(_variants[variant].canopy_y))

func _show_stump() -> void:
	sprite.visible = false
	_shadow.visible = false
	_stump.visible = true
	AmbientFx.remove_from_sprite(sprite)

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
	_chips()
	_leaves(6)
	var side := signf(position.x - player.position.x)
	if side == 0.0:
		side = 1.0
	Efeitos.toca(self, "machadada", {"dir": Vector2(side, 0), "alt": 8.0, "alvo": player})
	if hits_left > 0:
		# balança para longe do machado e volta
		var t := _new_tween()
		t.tween_property(sprite, "rotation", 0.07 * side, 0.07)
		t.tween_property(sprite, "rotation", -0.04 * side, 0.12)
		t.tween_property(sprite, "rotation", 0.015 * side, 0.1)
		t.tween_property(sprite, "rotation", 0.0, 0.1)
		return
	_fall(side)
	PlayerLog.add("arvore")
	felled_msec = Time.get_ticks_msec()
	_set_solid(false)
	var world := get_tree().get_first_node_in_group("world")
	for i in WOOD_DROPS:
		var off := Vector2(randf_range(-12, 12), randf_range(4, 10))
		if world and world.has_method("spawn_drop"):
			world.spawn_drop(position + off, ItemConfig.ID.WOOD)
		elif player.has_method("collect_item"):
			player.collect_item(ItemConfig.ID.WOOD, 1)
	get_tree().create_timer(REGROW_TIME).timeout.connect(_regrow)

# Tomba para o lado oposto ao jogador, some e deixa o toco
func _fall(side: float) -> void:
	AmbientFx.remove_from_sprite(sprite)
	_stump.visible = true
	_shadow.visible = false
	var t := _new_tween()
	t.tween_property(sprite, "rotation", side * PI * 0.5, 0.85).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	t.tween_callback(_leaves.bind(14))
	var meio := float(_variants[variant].base[1]) / _res * 0.5      # metade da altura: o meio da árvore deitada
	t.tween_callback(func(): Efeitos.toca(self, "arvore_cai", {"em": global_position + Vector2(side * meio, 1), "dir": Vector2.DOWN}))
	t.tween_property(sprite, "modulate:a", 0.0, 0.35)
	t.tween_callback(_show_stump)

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
