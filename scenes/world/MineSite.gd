class_name MineSite
extends Node2D
# Uma mina do mundo (data/world/minas.json; arte e colisão de fora: tools/world/mina_fora.py e
# mina_lago.py; lugar, filete e mancha: tools/world/mina_site.py).
#
#   chão      trilha antiga, pedras longe e sombra grande, abaixo de quem anda
#   filete    mancha escura da boca até o rio (some junto com a do rio; nem toda mina tem)
#   monte     camadas de pedra + entrada, ordenado pela base (work_spots)
#   rio       a mancha na água é do shader do chão (stain_mask/stain_amount): o chão tem uma só,
#             então vale a da mina mais perto da câmera
#
# A mancha fica enquanto a mina não for fechada: some quando o mundo marca a flag "selada"
# dela (quem marca é a missão, no JSON). O código não conhece a missão.
#
# Colisão e área sem árvores NÃO são daqui: tools/world/gen_continent.py lê o mina.json de
# cada uma e grava o monte como tiles sólidos nos chunks (e não põe árvore em cima).
# Mudou a arte: rodar o script dela e depois gen_continent.py.

const LISTA := "res://data/world/minas.json"
const FADE_TIME := 8.0
const DOOR_TIME := 2.0       # a porta descendo, sob o Éter

static var _lista: Array
static var _metas := {}
static var _dona: MineSite    # de quem é a mancha que o shader do chão está mostrando

var def: Dictionary

var _pieces: Node2D          # pedaços da montanha (tools/world/mina_fora.py), cada um pela própria base
var _origin := Vector2.ZERO
var _state := ""
var _trickle: Sprite2D
var _ground_mat: ShaderMaterial
var _quests: QuestSystem
var _lights: NightLights
var _amount := 1.0

static func lista() -> Array:
	if _lista.is_empty():
		_lista = JSON.parse_string(FileAccess.get_file_as_string(LISTA)).minas
	return _lista

# a mina "id"; sem id, a primeira da lista
static func dados(id := "") -> Dictionary:
	for d in lista():
		if id == "" or str(d.id) == id:
			return d
	return {}

static func meta(id := "") -> Dictionary:
	var d := dados(id)
	if not _metas.has(d.id):
		var f := FileAccess.open(str(d.mundo) + "mina.json", FileAccess.READ)
		if f == null:
			return {}
		_metas[d.id] = JSON.parse_string(f.get_as_text())
	return _metas[d.id]

static func _marca(flag: String) -> bool:
	return bool(GameData.world_flags.get(flag, false))

static func is_sealed(id := "") -> bool:
	return _marca(str(dados(id).selada))

func setup(id: String, work_spots: Node2D, ground_mat: ShaderMaterial, quests: QuestSystem, lights: NightLights = null) -> void:
	def = dados(id)
	var m := meta(id)
	if m.is_empty():
		return
	var origin := Vector2(m.origin[0], m.origin[1])
	position = Vector2.ZERO
	z_index = -1                      # chão e filete: acima do chão, abaixo de quem anda
	var ground := Sprite2D.new()
	ground.texture = load(str(def.mundo) + "mina_chao.png")
	ground.centered = false
	ground.position = origin
	add_child(ground)
	_trickle = Sprite2D.new()
	_trickle.texture = load(str(def.mundo) + str(def.filete)) if def.has("filete") else null
	_trickle.centered = false
	_trickle.position = origin
	add_child(_trickle)

	_lights = lights
	_origin = origin
	_pieces = Node2D.new()
	_pieces.y_sort_enabled = true
	work_spots.add_child(_pieces)

	_ground_mat = ground_mat
	_quests = quests
	if _quests:
		_quests.changed.connect(_on_quest_changed)
	_amount = 0.0 if is_sealed(id) else 1.0
	if not is_instance_valid(_dona) or _dona.is_queued_for_deletion():
		_toma_mancha()
	_apply()
	add_to_group("eter_porta")
	add_to_group("minas")

func _toma_mancha() -> void:
	_dona = self
	if _ground_mat == null:
		return
	var m := meta(str(def.id))
	var sr: Array = m.stain_rect
	var tex := str(def.mundo) + str(def.mancha)
	_ground_mat.set_shader_parameter("stain_mask", load(tex) if ResourceLoader.exists(tex) else null)
	_ground_mat.set_shader_parameter("stain_rect", Vector4(sr[0], sr[1], sr[2], sr[3]))
	_ground_mat.set_shader_parameter("stain_cinza", float(def.cinza))
	_ground_mat.set_shader_parameter("stain_amount", _amount)

func _process(_delta: float) -> void:
	var cam := get_viewport().get_camera_2d()
	if cam == null or _dona == self:
		return
	var c := cam.get_screen_center_position()
	var perto := get_tree().get_nodes_in_group("minas").all(func(o): return o == self \
			or c.distance_squared_to(eter_ponto()) < c.distance_squared_to(o.eter_ponto()))
	if perto:
		_toma_mancha()

func eter_ponto() -> Vector2:
	var m := meta(str(def.id))
	return Vector2(m.hole[0], m.hole[1])

# A porta desce: não há desenho do meio. O que a mina selada tem de diferente da aberta
# (cada peça contra a sua) escorrega de cima para o lugar, visível só dentro do próprio vão.
func eter_fecha() -> void:
	if _state == "selada":
		return
	var list: Array = JSON.parse_string(FileAccess.get_file_as_string(str(def.mundo) + "pecas_selada.json"))
	var tw := create_tween().set_parallel()
	for i in mini(list.size(), _pieces.get_child_count()):
		var porta := _diferenca(_pieces.get_child(i).texture, load(str(def.mundo) + "pecas_selada/%s" % list[i].file))
		if porta.is_empty():
			continue
		var tex := ImageTexture.create_from_image(porta.img)
		var vao := Sprite2D.new()
		vao.texture = tex
		vao.centered = false
		vao.position = _pieces.get_child(i).offset + Vector2(porta.pos)
		vao.clip_children = CanvasItem.CLIP_CHILDREN_ONLY
		_pieces.get_child(i).add_child(vao)
		var folha := Sprite2D.new()
		folha.name = "Porta"
		folha.texture = tex
		folha.centered = false
		folha.position.y = -tex.get_height()
		vao.add_child(folha)
		tw.tween_property(folha, "position:y", 0.0, DOOR_TIME).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.chain().tween_callback(_build_pieces.bind("selada"))

# {"img": os pixels de b que mudam em relação a a, recortados; "pos": o canto deles}
static func _diferenca(a: Texture2D, b: Texture2D) -> Dictionary:
	var x := a.get_image()
	var y := b.get_image()
	if x.get_size() != y.get_size():
		return {}
	x.convert(Image.FORMAT_RGBA8)
	y.convert(Image.FORMAT_RGBA8)
	if x.get_data() == y.get_data():
		return {}
	for py in y.get_height():
		for px in y.get_width():
			if x.get_pixel(px, py) == y.get_pixel(px, py):
				y.set_pixel(px, py, Color.TRANSPARENT)
	var r := y.get_used_rect()
	return {"img": y.get_region(r), "pos": r.position}

func _on_quest_changed(_qid: String) -> void:
	if not is_sealed(str(def.id)) or _amount <= 0.0:
		return
	var tw := create_tween()
	tw.tween_method(func(v: float): _amount = v; _apply(), _amount, 0.0, FADE_TIME)

func _apply() -> void:
	_build_pieces("selada" if is_sealed(str(def.id)) else "aberta")
	_trickle.modulate.a = _amount
	if _ground_mat and _dona == self:
		_ground_mat.set_shader_parameter("stain_amount", _amount)

# Cada pedra solta e o morro ordenam pela própria base: o jogador fica na
# frente do que está acima dos pés dele e atrás do que está abaixo
func _build_pieces(state: String) -> void:
	if state == _state:
		return
	_state = state
	for c in _pieces.get_children():
		_pieces.remove_child(c)
		c.queue_free()
	var list = JSON.parse_string(FileAccess.get_file_as_string(str(def.mundo) + "pecas_%s.json" % state))
	for p in list if list is Array else []:
		var s := Sprite2D.new()
		s.texture = load(str(def.mundo) + "pecas_%s/%s" % [state, p.file])
		s.centered = false
		s.position = _origin + Vector2(float(p.x), float(p.base))
		s.offset = Vector2(0, float(p.y) - float(p.base))
		_pieces.add_child(s)
		if _lights:                    # candeeiro: só as peças da mina aberta trazem luz
			_lights.register_node(s, p.lights.map(func(l): return [l[0], Vector2(l[1] - p.x, l[2] - p.base)]))

# Porta da boca (entra no MineInterior): só abre depois de forçada na missão
# e enquanto não for fechada.
func make_door(world: Node) -> BuildingDoor:
	var id := str(def.id)
	var m := meta(id)
	if m.is_empty():
		return null
	var d := BuildingDoor.new()
	d.building_id = id
	d.use = "mine"
	d.world = world
	d.name = "Door_" + str(def.no)
	d.position = Vector2(m.hole[0], m.hole[1] + 30)
	d.lock = func() -> String: return "" if can_enter(id) else "Melhor não entrar aqui ainda."
	return d

static func can_enter(id := "") -> bool:
	return _marca(str(dados(id).aberta)) and not is_sealed(id)

# Para falas e eventos: o rio ainda está manchado? (vale para a vila onde a mina fica)
static func river_stained(id := "") -> bool:
	return bool(dados(id).get("rio_sujo", false)) and not meta(id).is_empty() and not is_sealed(id)

static func center(id := "") -> Vector2:
	var m := meta(id)
	return Vector2(m.origin[0] + m.size[0] / 2.0, m.origin[1] + m.base_y) if not m.is_empty() else Vector2.INF
