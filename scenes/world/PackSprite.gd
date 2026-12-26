extends Node2D
class_name PackSprite
# Objeto parado desenhado com arte do pack: casas (images/pack/houses.json,
# tools/world/pack_houses.py) e props (images/pack/props.json: estátuas,
# obeliscos, pedras recortadas de Props.png). build_world.py troca as peças
# antigas do mapa por objetos "house"/"prop" (tools/world/houses.py e props.py)
# e já marca as células sob eles como sólidas: a colisão vem do chunk, este nó
# só desenha. A base fica na origem do nó; a linha do y-sort é a da pegada
# (images/pack/pegadas.json, medida do desenho por tools/world/pegada.py).

var sheet_id := "houses"            # nome do json em images/pack/
var variant := ""
var up := 0.0                       # px que o desenho sobe sem mudar o y-sort (placa pendurada na parede)

static var _metas := {}              # sheet_id -> {"res", "tex", "variants"}
var sprite: Sprite2D

var night: Node2D                   # vidros acesos (houses_night.png); NightLights controla

func _ready() -> void:
	var m := _meta(sheet_id)
	var vs: Dictionary = m.variants
	if not vs.has(variant):
		variant = vs.keys()[0]
	var v: Dictionary = vs[variant]
	if variant in Drops.dados().assa_em:
		add_to_group(FireSpot.GRUPO)
	var night_tex = m.get("night")
	night = Node2D.new() if night_tex else null
	if night:
		night.name = "NightWindows"
		night.visible = false
	if v.has("parts"):
		# casa composta: cada parte no y-sort pela própria base (y-sort aninhado
		# junta as partes com os irmãos do nó, ex. o jogador)
		y_sort_enabled = true
		for i in v.parts.size():
			var part: Dictionary = v.parts[i]
			var holder := Node2D.new()
			holder.position = Vector2(float(part.sort[0]), float(part.sort[1]))
			add_child(holder)
			var off := Vector2(float(part.origin[0]), float(part.origin[1])) - holder.position
			var s := _sprite(SheetCut.of(m.sheet, part.rect), off, m.res)
			holder.add_child(s)
			if sprite == null:
				sprite = s
			if night:
				var ns := _sprite(SheetCut.of(night_tex, part.rect), off, m.res)
				ns.material = _unshaded()
				var nh := Node2D.new()
				nh.visible = false
				nh.add_child(ns)
				holder.add_child(nh)
				night.set_meta("parts", night.get_meta("parts", []) + [nh])
		if night:
			add_child(night)
		return
	var linha := Node2D.new()
	linha.position.y = float(pegada(sheet_id + ":" + variant).get("s", 0))
	y_sort_enabled = true
	add_child(linha)
	var off1 := -Vector2(float(v.base[0]), float(v.base[1]) + up) - linha.position
	sprite = _sprite(SheetCut.of(m.sheet, v.rect), off1, m.res)
	linha.add_child(sprite)
	if v.has("anim"):
		var chama := _flame(m, v.anim)
		chama.position = -linha.position
		linha.add_child(chama)
	if night:
		var ns := _sprite(SheetCut.of(night_tex, v.rect), off1, m.res)
		ns.material = _unshaded()
		night.add_child(ns)
		linha.add_child(night)

func _sprite(tex: Texture2D, off: Vector2, res: float) -> Sprite2D:
	var s := Sprite2D.new()
	s.centered = false
	s.texture = tex
	s.offset = off
	s.scale = Vector2.ONE / res
	return s

# Chama (lareira, forja, vela): "anim" = {rect do 1º quadro, n quadros lado a
# lado na folha, fps, at: canto de cima/esquerda em relação à base}
func _flame(m: Dictionary, a: Dictionary) -> AnimatedSprite2D:
	var sf := SpriteFrames.new()
	sf.set_animation_speed("default", float(a.fps))
	for i in int(a.n):
		sf.add_frame("default", SheetCut.of(m.sheet, [a.rect[0] + i * a.rect[2], a.rect[1], a.rect[2], a.rect[3]]))
	var s := AnimatedSprite2D.new()
	s.sprite_frames = sf
	s.centered = false
	s.offset = Vector2(float(a.at[0]), float(a.at[1]))
	s.scale = Vector2.ONE / float(m.res)
	s.play("default")
	s.frame = randi() % int(a.n)
	return s

static var _unshaded_mat: CanvasItemMaterial
static func _unshaded() -> CanvasItemMaterial:
	if _unshaded_mat == null:
		_unshaded_mat = CanvasItemMaterial.new()
		_unshaded_mat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	return _unshaded_mat

# Liga/desliga os vidros acesos (0 = dia, 1 = noite plena)
func set_night(f: float) -> void:
	if night == null:
		return
	var on := f > 0.01
	night.visible = on
	night.modulate.a = f
	for nh in night.get_meta("parts", []):
		nh.visible = on
		nh.modulate.a = f

# {"r": [[x, y, w, h]] que barram o passo, "s": linha do y-sort}, px a partir da base
static var _pegadas := {}
static func pegada(peca: String) -> Dictionary:
	if _pegadas.is_empty():
		_pegadas = (load("res://images/pack/pegadas.json") as JSON).data
	return _pegadas.get(peca, {})

static func _meta(id: String) -> Dictionary:
	if _metas.has(id):
		return _metas[id]
	var j = (load("res://images/pack/%s.json" % id) as JSON).data
	var m := {"res": float(j.get("res", 1)), "sheet": "res://images/pack/" + str(j.get("sheet", id + ".png")),
			"night": ("res://images/pack/" + str(j.night)) if j.has("night") else null, "variants": {}}
	for v in j.variants:
		m.variants[str(v.id)] = v
	_metas[id] = m
	return m

# Dados de uma peça da folha (colisão, pontos...)
static func piece(id: String, name: String) -> Dictionary:
	return _meta(id).variants[name]

static func has_piece(id: String, name: String) -> bool:
	return ResourceLoader.exists("res://images/pack/%s.json" % id) and _meta(id).variants.has(name)

# Luzes da variante (json "lights": [[kind, [x, y]]], relativo à base) para o NightLights
func lights() -> Array:
	var v: Dictionary = _meta(sheet_id).variants.get(variant, {})
	var out := []
	for l in v.get("lights", []):
		out.append([str(l[0]), Vector2(float(l[1][0]), float(l[1][1]))])
	return out


# ─── Porta aberta (casas; images/pack/doors.png, tools/world/pack_doors.py) ──
static var _doors_meta = null
var _door_sprite: Sprite2D
var _door_left := 0.0

# Tem porta quem tem variante em doors.json (casas de qualquer folha)
func has_door() -> bool:
	if _doors_meta == null:
		_doors_meta = (load("res://images/pack/doors.json") as JSON).data
	return _doors_meta.has(variant)

# Abre a porta por `seconds` (quem entra ou sai). Casa sem porta no mapa: nada.
func open_door(seconds := 1.0) -> void:
	if not has_door():
		return
	var d = _doors_meta.get(variant)
	if d == null:
		return
	if _door_sprite == null:
		_door_sprite = Sprite2D.new()
		_door_sprite.texture = SheetCut.of("res://images/pack/doors.png", d.rect)
		_door_sprite.centered = false
		_door_sprite.offset = Vector2(float(d.off[0]), float(d.off[1]))
		_door_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		add_child(_door_sprite)
	_door_sprite.visible = true
	_door_left = maxf(_door_left, seconds)
	set_process(true)

func door_open() -> bool:
	return _door_sprite != null and _door_sprite.visible

func _process(delta: float) -> void:
	if _door_left <= 0.0:
		set_process(false)
		return
	_door_left -= delta
	if _door_left <= 0.0 and _door_sprite:
		_door_sprite.visible = false
