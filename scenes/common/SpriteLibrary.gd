extends RefCounted
class_name SpriteLibrary
# Carrega os personagens padronizados por tools/sprites/build_sprites.py:
#   res://images/sprites/<id>.png  — uma animação por linha, células iguais
#   res://images/sprites/<id>.json — célula, âncora (pé) e animações
#
# A origem do nó fica no PÉ do personagem (sprite.offset), então trocar de
# animação nunca faz o boneco "pular", e o y-sort funciona naturalmente.
#
# Nomes padrão: idle_*, walk_*, attack_*, cast_*, hurt_*, death
# (* = down/left/right/up e, nos personagens jogáveis, as diagonais
# down_left/down_right/up_left/up_right). Use resolve() para obter um nome
# que exista: numa diagonal, um boneco de 4 direções usa a vista lateral.

const DIR := "res://images/sprites/"
const FALLBACK_ID := "dude"
const LAVA := preload("res://scenes/player/lava.gdshader")

# Se uma ação não existir, tenta a próxima da lista
const ACTION_FALLBACK := {
	"attack_sword": "attack",
	"attack_dagger": "attack",
	"attack_bow": "attack",
	"attack_staff": "attack",
	"cast_staff": "cast",
	"swim": "walk",
	"run": "walk",         # sem folha de correr: anda
	"swim_idle": "idle",
	"cast": "attack",
	"attack": "idle",
	"hurt": "idle",
	"walk": "idle",
}

static var _cache := {}

class CharacterData:
	var id: String
	var frames: SpriteFrames
	var offset: Vector2       # aplicar em AnimatedSprite2D.offset
	var cell: Vector2i
	var body_height: int      # altura do corpo parado, em pixels do mundo
	var anchor: Vector2i      # pé, dentro da célula
	var res := 1.0            # pixels da textura por pixel do mundo (arte HD = 2)
	var scale := Vector2.ONE  # aplicar em AnimatedSprite2D.scale (= 1/res)
	var hand_frames: SpriteFrames   # corpo com tocha: só a mão que segura o cabo (vai por cima da tocha)
	var hands: Dictionary     # "main"|"off" -> linha -> [[x, y, frente], ...]: cada mão a partir do pé (tools/sprites/hand_anchors.py)

static func exists(id: String) -> bool:
	return ResourceLoader.exists(DIR + id + ".json")

static func load_character(id: String) -> CharacterData:
	if not exists(id):
		push_warning("Sprite '%s' não padronizado; usando '%s'" % [id, FALLBACK_ID])
		id = FALLBACK_ID
	if id in _cache:
		return _cache[id]

	var manifest: Dictionary = (load(DIR + id + ".json") as JSON).data
	var texture: Texture2D = load(DIR + id + ".png")
	var cw: int = manifest.cell[0]
	var ch: int = manifest.cell[1]

	var frames := _frames(manifest, texture)

	var data := CharacterData.new()
	data.id = id
	data.frames = frames
	data.cell = Vector2i(cw, ch)
	# Com o sprite centralizado, desloca para que a âncora (pé) caia na origem
	data.offset = Vector2(cw / 2.0 - float(manifest.anchor[0]), ch / 2.0 - float(manifest.anchor[1]))
	data.res = float(manifest.get("res", 1))
	data.scale = Vector2.ONE / data.res
	data.body_height = int(round(float(manifest.get("body_height", ch)) / data.res))
	data.anchor = Vector2i(int(manifest.anchor[0]), int(manifest.anchor[1]))
	data.hands = manifest.get("hands", {})
	if manifest.has("torch_hand"):   # corpo com tocha: a mão por cima do cabo, mesma grade
		data.hand_frames = _frames(manifest, load(DIR + str(manifest.torch_hand)))
	_cache[id] = data
	return data

# Uma animação por linha do manifesto, recortada da folha (mesma grade para camadas)
static func _frames(manifest: Dictionary, texture: Texture2D) -> SpriteFrames:
	var cw: int = manifest.cell[0]
	var ch: int = manifest.cell[1]
	var frames := SpriteFrames.new()
	frames.remove_animation("default")
	for anim_name in manifest.anims:
		var a: Dictionary = manifest.anims[anim_name]
		frames.add_animation(anim_name)
		frames.set_animation_speed(anim_name, a.fps)
		frames.set_animation_loop(anim_name, a.loop)
		for i in int(a.frames):
			var atlas := AtlasTexture.new()
			atlas.atlas = texture
			atlas.region = Rect2(i * cw, int(a.row) * ch, cw, ch)
			frames.add_frame(anim_name, atlas)
	return frames

# Devolve o nome de animação mais adequado que exista.
#   action: "idle", "walk", "attack", "cast", "hurt", "death"
#   dir:    "down", "left", "right", "up"
#   facing_h: último lado horizontal ("left"/"right"), usado quando não há
#             arte para cima/baixo (ex.: battlers laterais)
static func resolve(frames: SpriteFrames, action: String, dir: String, facing_h: String = "right") -> String:
	var parts := dir.split("_")          # "down_left" -> ["down", "left"]
	var horizontal: String = parts[parts.size() - 1]
	var vertical: String = parts[0]
	var current := action
	while current != "":
		for candidate in [
			"%s_%s" % [current, dir],
			"%s_%s" % [current, horizontal],
			"%s_%s" % [current, vertical],
			"%s_%s" % [current, facing_h],
			current,
			"%s_down" % current,
		]:
			if frames.has_animation(candidate):
				return candidate
		current = ACTION_FALLBACK.get(current, "")
	return "idle_down"

# ─── Direções ────────────────────────────────────────────────────────────────

const DIR_NAMES := ["right", "down_right", "down", "down_left", "left", "up_left", "up", "up_right"]

# Vetor (pode ser diagonal) -> nome da direção em 8 setores
static func dir_name(v: Vector2) -> String:
	var sector := wrapi(roundi(v.angle() / (PI / 4.0)), 0, 8)
	return DIR_NAMES[sector]

static func dir_vector(name: String) -> Vector2:
	var v := Vector2.ZERO
	if "left" in name: v.x -= 1.0
	if "right" in name: v.x += 1.0
	if "up" in name: v.y -= 1.0
	if "down" in name: v.y += 1.0
	return v.normalized() if v != Vector2.ZERO else Vector2.DOWN

static func duration(frames: SpriteFrames, anim: String) -> float:
	if not frames.has_animation(anim):
		return 0.0
	var fps := frames.get_animation_speed(anim)
	return frames.get_frame_count(anim) / fps if fps > 0.0 else 0.0

# ─── Camadas (peças de lego) ─────────────────────────────────────────────────
# Personagens jogáveis: corpo + folhas por cima (cabelo, itens, brilho da magia),
# todas com a mesma célula e os mesmos nomes de animação. As camadas são filhas
# do sprite do corpo e só copiam a animação e o quadro dele (herdam posição,
# escala e cor — o piscar de dano vale para tudo).

const LAYER_META := &"sprite_layer"

static func set_layers(body: AnimatedSprite2D, ids: Array) -> void:
	for c in body.get_children():
		if c.has_meta(LAYER_META):
			body.remove_child(c)
			c.queue_free()
	for id in ids:
		if not exists(id):
			push_warning("Camada '%s' não existe" % id)
			continue
		var chr := load_character(id)
		var layer := AnimatedSprite2D.new()
		layer.set_meta(LAYER_META, id)
		layer.sprite_frames = chr.frames
		layer.offset = chr.offset
		layer.texture_filter = body.texture_filter
		layer.use_parent_material = true    # corte na linha d'água etc. vale para as peças
		if id.begins_with("fx/cast_") and not id.begins_with("fx/cast_terra"):
			var m := ShaderMaterial.new()      # carga da magia viva desde a criação (mãos ou cajado)
			m.shader = LAVA
			layer.material = m
			layer.use_parent_material = false
		body.add_child(layer)
	if not body.has_meta(&"layers_synced"):
		body.set_meta(&"layers_synced", true)
		body.frame_changed.connect(func(): sync_layers(body))
		body.animation_changed.connect(func(): sync_layers(body))
	sync_layers(body)

static func sync_layers(body: AnimatedSprite2D) -> void:
	for c in body.get_children():
		if not c.has_meta(LAYER_META):
			continue
		var layer := c as AnimatedSprite2D
		var has := layer.sprite_frames.has_animation(body.animation)
		layer.visible = has
		if has:
			if layer.animation != body.animation:
				layer.animation = body.animation
			layer.frame = mini(body.frame, layer.sprite_frames.get_frame_count(body.animation) - 1)

static func layer_ids_of(body: AnimatedSprite2D) -> Array:
	var out := []
	for c in body.get_children():
		if c.has_meta(LAYER_META):
			out.append(c.get_meta(LAYER_META))
	return out

# ─── Retrato ─────────────────────────────────────────────────────────────────

static var _portraits := {}

# Quadro de idle_down (corpo + camadas) recortado num quadrado — retrato da UI
static func portrait(id: String, layers: Array = []) -> Texture2D:
	var key := id + "|" + ",".join(layers)
	if key in _portraits:
		return _portraits[key]
	var data := load_character(id)
	var anim := resolve(data.frames, "idle", "down")
	var side := float(data.body_height + 6) * data.res
	var local := Rect2(data.anchor.x - side / 2.0, data.anchor.y + 2 * data.res - side, side, side)
	local = Rect2i(local.intersection(Rect2(Vector2.ZERO, Vector2(data.cell))))
	var img := _frame_image(data, anim, local)
	for layer_id in layers:
		if not exists(layer_id):
			continue
		var l := load_character(layer_id)
		if l.frames.has_animation(anim):
			var part := _frame_image(l, anim, local)
			img.blend_rect(part, Rect2i(Vector2i.ZERO, part.get_size()), Vector2i.ZERO)
	var tex := ImageTexture.create_from_image(img)
	_portraits[key] = tex
	return tex

static func _frame_image(data: CharacterData, anim: String, local: Rect2i) -> Image:
	var frame: AtlasTexture = data.frames.get_frame_texture(anim, 0)
	var sheet := frame.atlas.get_image()
	if sheet.is_compressed():
		sheet.decompress()
	sheet.convert(Image.FORMAT_RGBA8)
	return sheet.get_region(Rect2i(Vector2i(frame.region.position) + local.position, local.size))
