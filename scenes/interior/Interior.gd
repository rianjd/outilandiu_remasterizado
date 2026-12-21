extends Node2D
class_name Interior
# Interior de uma construção. Fica dentro do próprio World, num canto fora do
# mapa (ORIGIN): o World esconde e pausa o mundo enquanto o jogador está aqui,
# então o Player continua o mesmo nó (vida, inventário, equipamento).
# Por enquanto toda construção abre a mesma sala comum vazia
# (images/interior/room_common.png, tools/world/pack_interior.py).
# O estado da construção (quem está dentro, NpcManager.building_inside) vai
# povoar a sala depois.

signal exit_requested

const ORIGIN := Vector2(-40000, -40000)
const ROOM := "common"

var building: Dictionary = {}       # NpcManager.buildings[id]
var size := Vector2.ZERO
var entry := Vector2.ZERO           # onde o jogador aparece (dentro, na frente da porta)
var _armed := false                 # só sai depois de se afastar do tapete
var manager: NpcManager
var _floor := Rect2()               # piso andável (coordenadas do mundo)
var _door := Vector2.ZERO           # meio da soleira (mundo)
var _people := {}                   # id -> VillagerNpc da sala
var _check := 0.0
var ambient := Color(0, 0, 0, 0)    # alpha > 0: luz ambiente própria (o mundo aplica)

func _init(b: Dictionary = {}, m: NpcManager = null) -> void:
	building = b
	manager = m
	name = "Interior"
	position = ORIGIN

func _ready() -> void:
	var meta: Dictionary = (load("res://images/interior/room_%s.json" % ROOM) as JSON).data
	size = Vector2(float(meta.size[0]), float(meta.size[1]))
	var side := float(meta.side)
	var wall := float(meta.wall)
	var bottom := float(meta.bottom)
	var door_x := float(meta.door[0])
	var door_w := float(meta.door[1])
	# fundo preto em volta da sala
	var bg := ColorRect.new()
	bg.color = Color("0b090e")
	bg.position = Vector2(-2000, -2000)
	bg.size = size + Vector2(4000, 4000)
	bg.z_index = -3
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)
	var room := Sprite2D.new()
	room.texture = load("res://images/interior/room_%s.png" % ROOM)
	room.centered = false
	room.z_index = -2
	add_child(room)
	# paredes: fundo (o pé chega perto do rodapé), laterais, frente com a porta
	var body := StaticBody2D.new()
	body.collision_layer = 1
	add_child(body)
	_box(body, Rect2(0, 0, size.x, wall - 4))
	_box(body, Rect2(0, 0, side, size.y + 40))
	_box(body, Rect2(size.x - side, 0, side, size.y + 40))
	_box(body, Rect2(0, size.y - bottom, door_x, bottom + 40))
	_box(body, Rect2(door_x + door_w, size.y - bottom, size.x - door_x - door_w, bottom + 40))
	_box(body, Rect2(door_x, size.y + 24, door_w, 16))      # não passa da soleira
	# saída: pisar na soleira
	var exit := Area2D.new()
	exit.collision_layer = 0
	exit.collision_mask = 2 | 1
	var cs := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = Vector2(door_w - 4, 10)
	cs.shape = rect
	cs.position = Vector2(door_x + door_w / 2.0, size.y - 2)
	exit.add_child(cs)
	add_child(exit)
	exit.body_entered.connect(_on_exit_body)
	entry = position + Vector2(door_x + door_w / 2.0, size.y - bottom - 22)
	_door = position + Vector2(door_x + door_w / 2.0, size.y - bottom + 4)
	_floor = Rect2(position + Vector2(side + 10, wall + 6), Vector2(size.x - side * 2 - 20, size.y - wall - bottom - 26))
	spots[""] = Vector2(_floor.get_center().x, _floor.position.y + 10) - position   # parede do fundo
	y_sort_enabled = true
	if manager:
		for id in manager.building_inside(str(building.get("id", ""))):
			_spawn(id, false)
		_add_quest_interacts()

# Objetos de missão desta construção: cada um no seu "spot" (sem spot, o
# ponto padrão ""); vários no mesmo ponto ficam lado a lado. Roda ao entrar e
# sempre que a missão põe/tira objetos (QuestSystem._keep_interacts), então o
# que aparece com o jogador já aqui dentro surge na hora.
var _qi := {}     # "qid:índice" -> QuestInteract

func _add_quest_interacts() -> void:
	var qs = manager.quests if manager else null
	if qs == null:
		return
	var used := {}
	for item in qs.interacts_in(str(building.get("id", ""))):
		var spec: Dictionary = qs.state(item[0]).interacts[item[1]]
		var spot := str(spec.get("spot", ""))
		var k: int = used.get(spot, 0)
		used[spot] = k + 1
		var key := "%s:%d" % [item[0], item[1]]
		if _qi.has(key) and is_instance_valid(_qi[key]):
			continue
		var n := QuestInteract.new()
		n.qs = qs
		n.qid = item[0]
		n.spec = spec
		add_child(n)
		n.global_position = spot_pos(spot) + Vector2(28.0 * k, 0)   # só depois de estar na árvore
		_qi[key] = n

func _process(delta: float) -> void:
	if manager == null:
		return
	# quem a rotina põe aqui enquanto o jogador está dentro entra pela porta
	_check -= delta
	if _check <= 0.0:
		_check = 1.0
		for id in manager.building_inside(str(building.get("id", ""))):
			if not _people.has(id) or not is_instance_valid(_people[id]):
				_spawn(id, true)
	# foco (nome em cima, quem fala) = o mais perto do jogador
	var best = null
	var bd := INF
	for id in _people:
		var n = _people[id]
		if is_instance_valid(n) and n.visible:
			var d: float = n.global_position.distance_squared_to(manager.player.global_position)
			if d < bd:
				bd = d
				best = n
	manager.focus = best

func _spawn(id: String, from_door: bool) -> void:
	var d := manager.def_of(id)
	if d == null:
		return
	var n := VillagerNpc.new()
	n.def = d
	n.state = manager.state(id)
	n.manager = manager
	n.element = manager.village_element(d.village)
	n.name = "Room_" + id
	add_child(n)
	_people[id] = n
	n.enter_room(self, from_door)
	# convidado (líder esperando o jogador rendido): no fundo da sala, de frente para a porta
	if manager.is_room_guest(id, str(building.get("id", ""))):
		n.global_position = spot_pos("") + Vector2(0, 18)
		n.direction = "down"
		n.talking = true
		n._play("idle")

func people() -> Array:
	return _people.values().filter(func(n): return is_instance_valid(n))

func door_point() -> Vector2:
	return _door

# ponto livre no piso (longe dos outros e da porta)
func free_spot(who: Node2D) -> Vector2:
	for i in 30:
		var p := Vector2(randf_range(_floor.position.x, _floor.end.x), randf_range(_floor.position.y, _floor.end.y))
		if p.distance_to(_door) > 40.0 and not blocked(who, p):
			return p
	return _floor.get_center()

# outro morador (ou o jogador) ocupa este ponto?
func blocked(who: Node2D, p: Vector2) -> bool:
	if not _floor.grow(12).has_point(p):
		return true
	for n in people():
		if n != who and n.global_position.distance_to(p) < NpcManager.NPC_RADIUS:
			return true
	return manager != null and manager.player.global_position.distance_to(p) < NpcManager.NPC_RADIUS

func _box(body: StaticBody2D, r: Rect2) -> void:
	var cs := CollisionShape2D.new()
	var shape := RectangleShape2D.new()
	shape.size = r.size
	cs.shape = shape
	cs.position = r.position + r.size / 2.0
	body.add_child(cs)

# chamado pelo World depois da animação de entrada
func arm() -> void:
	_armed = true

func _on_exit_body(b: Node) -> void:
	if _armed and b is Player:
		_armed = false
		exit_requested.emit()

# canto de cima/esquerda e tamanho, em coordenadas do mundo (câmera)
# Pontos nomeados e piso andável (MineInterior troca pelos do mapa dela).
# Usados por tudo que a missão põe dentro de uma construção ("building" + "spot").
var spots := {}     # nome -> posição relativa ao interior; "" é o padrão

func spot_pos(id: String) -> Vector2:
	return position + spots.get(id, spots.get("", entry - position))

func is_walkable(world_pos: Vector2) -> bool:
	return _floor.has_point(world_pos)

func rect() -> Rect2:
	return Rect2(position, size)
