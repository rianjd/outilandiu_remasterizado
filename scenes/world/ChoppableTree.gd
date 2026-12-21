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
static var _textures := {}           # "id" / "id:stump" -> ImageTexture recortada
static var _res := 2.0
static var _shadow_tex: Texture2D
static var _leaf_colors := {}        # id -> cor média da copa

var variant := DEFAULT_VARIANT       # definido pelo World antes de entrar na árvore
var hits_left := HITS
var felled_msec := -1                # quando caiu (o streaming guarda ao descarregar o chunk)
var sprite: Sprite2D
var _stump: Sprite2D
var _shadow: Sprite2D
var _body: StaticBody2D
var _tween: Tween
var _leaf_color := Color("5f8a55")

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
		_stump.texture = _texture(variant + ":stump", v.stump.rect)
		_stump.offset = -Vector2(float(v.stump.base[0]), float(v.stump.base[1]))
	_stump.visible = false
	add_child(_stump)

	sprite = Sprite2D.new()
	sprite.centered = false
	sprite.texture = _texture(variant, v.rect)
	sprite.offset = -Vector2(float(v.base[0]), float(v.base[1]))
	sprite.scale = Vector2.ONE * k
	add_child(sprite)
	_leaf_color = _canopy_color(v)
	AmbientFx.apply_to_sprite(sprite, float(v.canopy_y))

	# tronco sólido: só a base, para passar por trás da copa
	_body = StaticBody2D.new()
	var shape := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = Vector2(12, 6)
	shape.shape = rect
	shape.position = Vector2(0, -3)
	_body.add_child(shape)
	add_child(_body)
	_set_solid(true)

# Tronco em pé bloqueia (física e caminhos do NavService); toco não
var _nav_cell := Vector2i(1 << 30, 0)

func _set_solid(on: bool) -> void:
	_body.process_mode = Node.PROCESS_MODE_INHERIT if on else Node.PROCESS_MODE_DISABLED
	var nav := NavService.find(get_tree())
	if nav == null:
		return
	var cell := nav.cell_of(global_position + Vector2(0, -3))
	if on and _nav_cell != cell:
		nav.set_obstacle(cell, true)
		_nav_cell = cell
	elif not on and _nav_cell.x != 1 << 30:
		nav.set_obstacle(_nav_cell, false)
		_nav_cell = Vector2i(1 << 30, 0)

func _exit_tree() -> void:
	if _nav_cell.x != 1 << 30:
		var nav := NavService.find(get_tree())
		if nav:
			nav.set_obstacle(_nav_cell, false)
		_nav_cell = Vector2i(1 << 30, 0)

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

static func _texture(key: String, r: Array) -> Texture2D:
	if _textures.has(key):
		return _textures[key]
	# textura própria por variante: o shader de vento mede em px da textura
	var sheet: Image = (load(SHEET) as Texture2D).get_image()
	if sheet.is_compressed():
		sheet.decompress()
	var img := sheet.get_region(Rect2i(int(r[0]), int(r[1]), int(r[2]), int(r[3])))
	var tex := ImageTexture.create_from_image(img)
	_textures[key] = tex
	return tex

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

# Cor média da copa (folhas que caem nas machadadas)
func _canopy_color(v: Dictionary) -> Color:
	if _leaf_colors.has(variant):
		return _leaf_colors[variant]
	var img := sprite.texture.get_image()
	var sum := Color(0, 0, 0, 0)
	var n := 0
	var cy := int(v.canopy_y)
	for y in range(0, cy, 4):
		for x in range(0, img.get_width(), 4):
			var c := img.get_pixel(x, y)
			if c.a > 0.5:
				sum += c
				n += 1
	var c := Color(sum.r / n, sum.g / n, sum.b / n) if n > 0 else _leaf_color
	_leaf_colors[variant] = c
	return c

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
	if hits_left > 0:
		# balança para longe do machado e volta
		var t := _new_tween()
		t.tween_property(sprite, "rotation", 0.07 * side, 0.07)
		t.tween_property(sprite, "rotation", -0.04 * side, 0.12)
		t.tween_property(sprite, "rotation", 0.015 * side, 0.1)
		t.tween_property(sprite, "rotation", 0.0, 0.1)
		return
	_fall(side)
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

# Folhas caindo da copa
func _leaves(amount: int) -> void:
	if not is_inside_tree():
		return
	var v: Dictionary = _variants[variant]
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
	p.color = _leaf_color
	p.position = Vector2(0, -(float(v.base[1]) - float(v.canopy_y) * 0.6) / _res)
	p.z_index = 3
	add_child(p)
	get_tree().create_timer(1.3).timeout.connect(p.queue_free)

# ─── Profundidade ─────────────────────────────────────────────────────────────
# O World usa y-sort: a posição do nó é a base do tronco, então a copa cobre o
# jogador quando ele está atrás e fica atrás dele quando ele está na frente.
