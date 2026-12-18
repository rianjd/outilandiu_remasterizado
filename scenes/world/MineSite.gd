class_name MineSite
extends Node2D
# Mina velha da missão sombras_mina (arte e máscara: tools/world/mina_site.py).
#
#   chão      trilha antiga, pedras longe e sombra grande, abaixo de quem anda
#   filete    mancha escura da boca até o rio (some junto com a do rio)
#   monte     camadas de pedra + entrada, ordenado pela base (work_spots)
#   rio       a mancha na água é do shader do chão (stain_mask/stain_amount)
#
# A mancha fica enquanto a mina não for fechada: some quando o mundo marca
# SEALED_FLAG (quem marca é a missão, no JSON). O código não conhece a missão.

const DIR := "res://images/world/mina/"
const SEALED_FLAG := "mina_velha_selada"
const OPEN_FLAG := "mina_portao_aberto"
const FADE_TIME := 8.0

static var _meta: Dictionary
static var _clear := Rect2()

var _pieces: Node2D          # pedaços da montanha (tools/world/mina_pecas.py), cada um pela própria base
var _origin := Vector2.ZERO
var _state := ""
var _trickle: Sprite2D
var _ground_mat: ShaderMaterial
var _quests: QuestSystem
var _amount := 1.0

static func meta() -> Dictionary:
	if _meta.is_empty():
		var f := FileAccess.open(DIR + "mina.json", FileAccess.READ)
		if f:
			_meta = JSON.parse_string(f.get_as_text())
			var c: Array = _meta.clear
			_clear = Rect2(c[0], c[1], c[2], c[3])
	return _meta

# Árvores do mapa que cairiam em cima do monte não nascem.
static func blocks_tree(pos: Vector2) -> bool:
	return not meta().is_empty() and _clear.has_point(pos)

static func is_sealed() -> bool:
	return bool(GameData.world_flags.get(SEALED_FLAG, false))

func setup(work_spots: Node2D, ground_mat: ShaderMaterial, quests: QuestSystem) -> void:
	var m := meta()
	if m.is_empty():
		return
	var origin := Vector2(m.origin[0], m.origin[1])
	position = Vector2.ZERO
	z_index = -1                      # chão e filete: acima do chão, abaixo de quem anda
	var ground := Sprite2D.new()
	ground.texture = load(DIR + "mina_chao.png")
	ground.centered = false
	ground.position = origin
	add_child(ground)
	_trickle = Sprite2D.new()
	_trickle.texture = load(DIR + "mina_mancha.png")
	_trickle.centered = false
	_trickle.position = origin
	add_child(_trickle)

	_origin = origin
	_pieces = Node2D.new()
	_pieces.y_sort_enabled = true
	work_spots.add_child(_pieces)
	var body := StaticBody2D.new()
	body.position = origin
	for r in m.solid:
		var shape := RectangleShape2D.new()
		shape.size = Vector2(r[2], r[3])
		var cs := CollisionShape2D.new()
		cs.shape = shape
		cs.position = Vector2(r[0], r[1]) + shape.size / 2.0
		body.add_child(cs)
	add_child(body)

	_ground_mat = ground_mat
	if _ground_mat:
		var sr: Array = m.stain_rect
		_ground_mat.set_shader_parameter("stain_mask", load(DIR + "mancha_rio.png"))
		_ground_mat.set_shader_parameter("stain_rect", Vector4(sr[0], sr[1], sr[2], sr[3]))
	_quests = quests
	if _quests:
		_quests.changed.connect(_on_quest_changed)
	_amount = 0.0 if is_sealed() else 1.0
	_apply()

func _on_quest_changed(_qid: String) -> void:
	if not is_sealed() or _amount <= 0.0:
		return
	var tw := create_tween()
	tw.tween_method(func(v: float): _amount = v; _apply(), _amount, 0.0, FADE_TIME)

func _apply() -> void:
	_build_pieces("selada" if is_sealed() else "aberta")
	_trickle.modulate.a = _amount
	if _ground_mat:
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
	var list = JSON.parse_string(FileAccess.get_file_as_string(DIR + "pecas_%s.json" % state))
	for p in list if list is Array else []:
		var s := Sprite2D.new()
		s.texture = load(DIR + "pecas_%s/%s" % [state, p.file])
		s.centered = false
		s.position = _origin + Vector2(float(p.x), float(p.base))
		s.offset = Vector2(0, float(p.y) - float(p.base))
		_pieces.add_child(s)

# Porta da boca (entra no MineInterior): só abre depois de forçada na missão
# e enquanto não for fechada.
func make_door(world: Node) -> BuildingDoor:
	var m := meta()
	if m.is_empty():
		return null
	var d := BuildingDoor.new()
	d.building_id = MineInterior.BID
	d.use = "mine"
	d.world = world
	d.name = "Door_mina"
	d.position = Vector2(m.hole[0], m.hole[1] + 30)
	d.lock = func() -> String: return "" if can_enter() else "Melhor não entrar aqui ainda."
	return d

static func can_enter() -> bool:
	return bool(GameData.world_flags.get(OPEN_FLAG, false)) and not is_sealed()

# Para falas e eventos: o rio ainda está manchado? (vale para a vila onde a mina fica)
static func river_stained() -> bool:
	return not meta().is_empty() and not is_sealed()

static func center() -> Vector2:
	var m := meta()
	return Vector2(m.origin[0] + m.size[0] / 2.0, m.origin[1] + m.base_y) if not m.is_empty() else Vector2.INF
