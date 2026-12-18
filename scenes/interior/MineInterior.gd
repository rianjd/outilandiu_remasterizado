extends Interior
class_name MineInterior
# Interior da mina velha (sombras_mina): corredores longos, escuro e molhado.
# Grade, colisão e pontos vêm de images/interior/mina_interior.json
# (tools/world/mina_interior.py). Escuro = CanvasModulate; o jogador leva uma
# luz; no fundo, a luz azul da laje rachada.

const BID := "mina_velha"
const DATA := "res://images/interior/mina_interior.json"
const ART := "res://images/interior/mina_interior.png"

var _meta: Dictionary
var _lamp: PointLight2D

func _ready() -> void:
	_meta = JSON.parse_string(FileAccess.get_file_as_string(DATA))
	var cell := float(_meta.cell)
	size = Vector2(_meta.size[0], _meta.size[1])
	var grid: Array = _meta.grid
	var bg := ColorRect.new()
	bg.color = Color("0b090e")
	bg.position = Vector2(-2000, -2000)
	bg.size = size + Vector2(4000, 4000)
	bg.z_index = -3
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)
	var room := Sprite2D.new()
	room.centered = false
	room.z_index = -2
	if ResourceLoader.exists(ART):
		room.texture = load(ART)
	else:                                   # sem arte ainda: chão liso por célula
		var img := Image.create(grid[0].length(), grid.size(), false, Image.FORMAT_RGB8)
		for y in grid.size():
			for x in str(grid[y]).length():
				img.set_pixel(x, y, Color("3e3546") if str(grid[y])[x] == "1" else Color("1a1518"))
		room.texture = ImageTexture.create_from_image(img)
		room.scale = Vector2(cell, cell)
	add_child(room)
	var body := StaticBody2D.new()
	body.collision_layer = 1
	add_child(body)
	for r in _meta.solid:
		_box(body, Rect2(r[0], r[1], r[2], r[3]))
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
	for id in _meta.spots:
		var c: Array = _meta.spots[id]
		spots[id] = Vector2((float(c[0]) + 1.0) * cell, (float(c[1]) + 1.0) * cell)
	spots[""] = entry - position
	y_sort_enabled = true
	_darken()
	if manager:
		_add_quest_interacts()

func _darken() -> void:
	ambient = Color(0.0, 0.0, 0.0)          # escuro total: só a tocha ilumina
	var tex := NightLights.make_light_texture(64)   # mesmo degradê em degraus das luzes do mapa
	if manager and manager.player:
		_lamp = PointLight2D.new()
		_lamp.texture = tex
		_lamp.texture_scale = 3.6
		_lamp.energy = 1.15
		_lamp.color = Color(1.0, 0.66, 0.36)
		_lamp.position = Vector2(0, -10)
		_lamp.visible = false
		manager.player.add_child(_lamp)
	var blue := PointLight2D.new()
	blue.texture = tex
	blue.texture_scale = 4.0
	blue.energy = 1.4
	blue.color = Color(0.35, 0.55, 1.0)
	blue.position = spot_pos("fundo") - position
	add_child(blue)

func _exit_tree() -> void:
	if _lamp and is_instance_valid(_lamp):
		_lamp.queue_free()

func is_walkable(world_pos: Vector2) -> bool:
	var g := (world_pos - position) / float(_meta.cell)
	var grid: Array = _meta.grid
	if g.y < 0 or g.x < 0 or int(g.y) >= grid.size() or int(g.x) >= str(grid[0]).length():
		return false
	return str(grid[int(g.y)])[int(g.x)] == "1"

var _t := 0.0

func _process(delta: float) -> void:
	if manager == null:
		return
	manager.focus = null
	# luz só com a tocha equipada; tremula como as tochas do mapa
	if _lamp and is_instance_valid(_lamp):
		_t += delta
		_lamp.visible = manager.player.has_light()
		_lamp.energy = 1.15 + sin(_t * 9.0) * 0.08 + sin(_t * 23.0) * 0.05
