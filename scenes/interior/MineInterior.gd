extends Interior
class_name MineInterior
# Interior da mina velha (sombras_mina), escuro. Tudo vem de images/interior/mina_*
# (tools/world/mina_dentro.py): chão, peças ordenadas pela base, luzes, colisão e pontos.
#
# O que brilha sozinho no escuro tem dois estados, "brilho" (dormindo) e "tocado": o
# monolito acorda quando o jogador o examina (TOUCH_TAG, já gravada no PlayerLog) e
# continua acordado nas próximas visitas.

const BID := "mina_velha"
const DIR := "res://images/interior/"
const DATA := DIR + "mina_interior.json"
const TOUCH_TAG := "interact:monolito_fluxo"
const WAKE_TIME := 2.5
const BLOCK := 256          # o chão vai em blocos: cada desenho aceita no máximo 15 luzes
const LIGHTS := {"fogo": Color(1.0, 0.74, 0.46), "fluxo": Color(0.42, 0.68, 1.0)}
const STONE := {"energy": Vector2(0.55, 0.95), "radius": Vector2(190, 260)}   # luz do salão: dormindo, tocado

var _meta: Dictionary
var _lamp: PointLight2D
var _chao: Node2D
var _stone: PointLight2D
var _asleep: Array[Sprite2D] = []
var _awake: Array[Sprite2D] = []
var _touched := false
var _unshaded := CanvasItemMaterial.new()

func _ready() -> void:
	_meta = JSON.parse_string(FileAccess.get_file_as_string(DATA))
	_unshaded.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	var cell := float(_meta.cell)
	size = Vector2(_meta.size[0], _meta.size[1])
	var bg := ColorRect.new()
	bg.color = Color("0b090e")
	bg.position = Vector2(-2000, -2000)
	bg.size = size + Vector2(4000, 4000)
	bg.z_index = -3
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)
	_build_floor()
	for p in _meta.pieces:
		_build_piece(p)
	var body := StaticBody2D.new()
	body.collision_layer = 1
	add_child(body)
	for r in _meta.solid:
		_box(body, Rect2(r[0], r[1], r[2], r[3]))
		_solids.append(Rect2(position + Vector2(r[0], r[1]), Vector2(r[2], r[3])))
	# a laje rachada do corredor (peça própria: fecha sob o Éter)
	var laje := MineLaje.new()
	laje.setup(_chao, manager.player if manager else null, _light(Vector2.ZERO, LIGHTS.fluxo, MineLaje.dados().luz.raio, 0.0))
	add_child(laje)
	var ls: Array = laje.meta.solid
	_box(body, Rect2(ls[0], ls[1], ls[2], ls[3]))
	_solids.append(Rect2(position + Vector2(ls[0], ls[1]), Vector2(ls[2], ls[3])))
	# boca: pisar na última linha de baixo sai
	var mx := float(_meta.mouth[0]) * cell
	var mw := cell * 3.0                      # boca: 3 células de largura
	_box(body, Rect2(mx, size.y + 24, mw, 16))
	var exit := Area2D.new()
	exit.collision_layer = 0
	exit.collision_mask = 2 | 1
	var cs := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = Vector2(mw - 4, 10)
	cs.shape = rect
	cs.position = Vector2(mx + mw / 2.0, size.y - 2)
	exit.add_child(cs)
	add_child(exit)
	exit.body_entered.connect(_on_exit_body)
	entry = position + Vector2(mx + mw / 2.0, size.y - 40)
	_door = position + Vector2(mx + mw / 2.0, size.y - 4)
	# tocha acesa na parede logo depois da entrada: sem ela não se vê nada
	var torch := WallTorch.new()
	torch.flag = "mina_tocha_pega"
	torch.position = Vector2(mx + 10, size.y - 110)
	add_child(torch)
	_floor = Rect2(position, size)
	_build_nav()
	for id in _meta.spots:
		var c: Array = _meta.spots[id]
		add_spot(id, Vector2((float(c[0]) + 1.0) * cell, (float(c[1]) + 1.0) * cell))
	add_spot("", entry - position)
	y_sort_enabled = true
	_darken()
	_touched = PlayerLog.has_tag(TOUCH_TAG)
	_wake(1.0 if _touched else 0.0)
	if manager:
		_add_quest_interacts()

func _build_floor() -> void:
	_chao = Node2D.new()                    # fora da ordenação: sempre embaixo de quem anda
	var ground := _chao
	ground.z_index = -2
	add_child(ground)
	var tex: Texture2D = load(DIR + "mina_interior.png")
	for y in range(0, int(size.y), BLOCK):
		for x in range(0, int(size.x), BLOCK):
			var s := _sprite(tex, Rect2(x, y, BLOCK, BLOCK))
			s.position = Vector2(x, y)
			ground.add_child(s)
	_glow(ground, "mina_brilho.png", _asleep, Rect2(Vector2.ZERO, size))
	_glow(ground, "mina_brilho_tocado.png", _awake, Rect2(Vector2.ZERO, size))

func _build_piece(p: Dictionary) -> void:
	var r := Rect2(p.rect[0], p.rect[1], p.rect[2], p.rect[3])
	var s := _sprite(load(DIR + "mina_pecas.png"), r)
	s.position = Vector2(p.pos[0], p.pos[1])
	s.offset = Vector2(p.offset[0], p.offset[1])
	add_child(s)
	_glow(s, "mina_pecas_brilho.png", _asleep, r).offset = s.offset
	_glow(s, "mina_pecas_tocado.png", _awake, r).offset = s.offset

func _sprite(tex: Texture2D, region: Rect2) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = tex
	s.centered = false
	s.region_enabled = true
	s.region_rect = region
	return s

# Camada que aparece sem luz nenhuma em cima
func _glow(parent: Node2D, file: String, list: Array[Sprite2D], region: Rect2) -> Sprite2D:
	var s := _sprite(load(DIR + file), region)
	s.material = _unshaded
	parent.add_child(s)
	list.append(s)
	return s

func _light(pos: Vector2, color: Color, radius: float, energy: float) -> PointLight2D:
	var l := PointLight2D.new()
	l.texture = NightLights.make_light_texture(64)   # mesmo degradê em degraus das luzes do mapa
	l.texture_scale = radius / 32.0
	l.energy = energy
	l.color = color
	l.position = pos
	return l

func _darken() -> void:
	ambient = Color(0.0, 0.0, 0.0)          # escuro total: só a tocha ilumina
	if manager and manager.player:
		_lamp = _light(Vector2(0, -10), Color(1.0, 0.66, 0.36), 115.0, 1.15)
		_lamp.visible = false
		manager.player.add_child(_lamp)
	for l in _meta.lights:
		add_child(_light(Vector2(l[0], l[1]), LIGHTS[l[2]], l[3], l[4]))
	_stone = _light(spot_pos("fundo") - position + Vector2(0, -40), LIGHTS.fluxo, STONE.radius.x, STONE.energy.x)
	add_child(_stone)

# amount: 0 = dormindo, 1 = tocado
func _wake(amount: float) -> void:
	for s in _asleep:
		s.modulate.a = 1.0 - amount
	for s in _awake:
		s.modulate.a = amount
	_stone.energy = lerpf(STONE.energy.x, STONE.energy.y, amount)
	_stone.texture_scale = lerpf(STONE.radius.x, STONE.radius.y, amount) / 32.0

func _exit_tree() -> void:
	super()
	if _lamp and is_instance_valid(_lamp):
		_lamp.queue_free()

var _t := 0.0

func _process(delta: float) -> void:
	if not _touched and PlayerLog.has_tag(TOUCH_TAG):
		_touched = true
		create_tween().tween_method(_wake, 0.0, 1.0, WAKE_TIME)
	if manager == null:
		return
	manager.focus = null
	# luz só com a tocha equipada; tremula como as tochas do mapa
	if _lamp and is_instance_valid(_lamp):
		_t += delta
		_lamp.visible = manager.player.has_light()
		_lamp.energy = 1.15 + sin(_t * 9.0) * 0.08 + sin(_t * 23.0) * 0.05
