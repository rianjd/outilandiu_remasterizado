extends Node2D
class_name Interior
# Interior de uma construção. Fica dentro do próprio World, num canto fora do
# mapa (ORIGIN): o World esconde e pausa o mundo enquanto o jogador está aqui,
# então o Player continua o mesmo nó (vida, inventário, equipamento).
#
# A sala sai do DADO da construção (world.json: "use" e "kind"), a mais
# específica que existir: room_<use>_<kind> → room_<use> → room_common.
# images/interior/room_*.json (tools/world/pack_interior.py), em px da sala:
#   size, side, wall, bottom, door [x, largura]
#   pieces [[peça, x, y], ...]        móveis fixos, pela base
#   vagas  {"cama" | "banco" | "oficio": [[x, y, final do nome?], ...]}  lugar dos
#          móveis que dependem de quem mora aqui (_moveis_dos_moradores), na ordem
#          ("_n" / "_s": o banco de cada lado da mesa)
#   spots  {nome: [[x, y, lado, x e y deitado?], ...]}  pontos no chão livre:
#          counter, work, anvil, fire, patient, desk, seat, bed, leader, cell...
#          (quem usa qual: NpcRoutine.spots_for); "" é o ponto padrão das missões
#   muros  [[x, y, w, h, face], ...]  divisória com vão: a face de frente tem `face` px
#   comodos [[x, y, w, h], ...]       cada cômodo; só se vê aquele em que o jogador está
#   casca  paredes e chão de images/interior/cascas.json; sem ela, os da vila
# O móvel (images/pack/furniture.json) traz a própria colisão ("solid") e os
# próprios pontos ("spots"), medidos a partir da base dele.

signal exit_requested
signal comodo_changed           # o jogador passou para outro cômodo (a câmera acompanha)

const ORIGIN := Vector2(-40000, -40000)
const ROOM := "res://images/interior/room_%s"
const SHELLS := "res://images/interior/cascas"
const FURNITURE := "furniture"      # folha em images/pack/ (PackSprite)
const SHADE := Color(0.24, 0.16, 0.17, 0.35)
const NIGHT := Color(0.46, 0.38, 0.40)   # à noite, longe das chamas

var building: Dictionary = {}       # NpcManager.buildings[id]
var size := Vector2.ZERO
var entry := Vector2.ZERO           # onde o jogador aparece (dentro, na frente da porta)
var _armed := false                 # só sai depois de se afastar do tapete
var manager: NpcManager
var nav: NavService                 # grade da sala: os NPCs andam nela como na rua
var _floor := Rect2()               # piso andável (coordenadas do mundo)
var _door := Vector2.ZERO           # meio da soleira (mundo)
var _people := {}                   # id -> VillagerNpc da sala
var _people_root: Node2D
var _ground: Node2D                 # casca: fora do y-sort, na ordem em que é montada
var _body: StaticBody2D
var _solids: Array[Rect2] = []      # móveis (coordenadas do mundo), para a grade
var _check := 0.0
var ambient := Color(0, 0, 0, 0)    # alpha > 0: luz ambiente própria (o mundo aplica)
var night := NIGHT                  # cor da sala à noite; as chamas dela acendem junto

func _init(b: Dictionary = {}, m: NpcManager = null) -> void:
	building = b
	manager = m
	name = "Interior"
	position = ORIGIN

# Sala desta construção: a mais específica que existir
static func room_of(b: Dictionary) -> String:
	var use := str(b.get("use", ""))
	for id in ["%s_%s" % [use, b.get("kind", "")], use]:
		if ResourceLoader.exists(ROOM % id + ".json"):
			return id
	return "common"

func _ready() -> void:
	var path := ROOM % room_of(building)
	var meta: Dictionary = (load(path + ".json") as JSON).data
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
	_ground = Node2D.new()
	_ground.z_index = -2
	add_child(_ground)
	if ResourceLoader.exists(path + ".png"):
		_tile(path + ".png", Rect2(Vector2.ZERO, size), Rect2(Vector2.ZERO, size))      # sala desenhada inteira
	else:
		_shell(str(meta.get("casca", building.get("village", ""))), side, wall, bottom, door_x, door_w, meta.get("muros", []))
	y_sort_enabled = true
	_comodos(meta.get("comodos", []))
	# paredes: fundo (o pé chega perto do rodapé), laterais, frente com a porta
	var body := StaticBody2D.new()
	body.collision_layer = 1
	add_child(body)
	_body = body
	_box(body, Rect2(0, 0, size.x, wall - 4))
	_box(body, Rect2(0, 0, side, size.y + 40))
	_box(body, Rect2(size.x - side, 0, side, size.y + 40))
	_box(body, Rect2(0, size.y - bottom, door_x, bottom + 40))
	_box(body, Rect2(door_x + door_w, size.y - bottom, size.x - door_x - door_w, bottom + 40))
	_box(body, Rect2(door_x, size.y + 24, door_w, 16))      # não passa da soleira
	for m in meta.get("muros", []):
		_solid(Rect2(m[0], m[1], m[2], m[3]))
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
	_floor = Rect2(position + Vector2(side, wall), Vector2(size.x - side * 2, size.y - wall - bottom))
	for id in meta.spots:
		for s in meta.spots[id]:
			add_spot(id, Vector2(s[0], s[1]), str(s[2]), Vector2(s[3], s[4]) if s.size() > 4 else Vector2.INF)
	for p in meta.get("pieces", []):
		_add_piece(str(p[0]), Vector2(p[1], p[2]))
	var deles := _moveis_dos_moradores()
	for vaga in meta.get("vagas", {}):
		var lugares: Array = meta.vagas[vaga]
		for i in mini(lugares.size(), deles[vaga].size()):
			_add_piece(deles[vaga][i][0] + "".join(lugares[i].slice(2)), Vector2(lugares[i][0], lugares[i][1]), deles[vaga][i][1])
	_build_nav()
	_people_root = Node2D.new()
	_people_root.name = "People"
	_people_root.position = -position     # position dos NPCs = mundo, como lá fora
	_people_root.y_sort_enabled = true
	add_child(_people_root)
	if manager:
		for id in manager.building_inside(str(building.get("id", ""))):
			_spawn(id, false)
		_add_quest_interacts()

# Repete o recorte `cut` da folha até encher r (coordenadas da sala), embaixo de tudo
func _tile(sheet: String, cut: Rect2, r: Rect2) -> void:
	for y in range(0, int(r.size.y), int(cut.size.y)):
		for x in range(0, int(r.size.x), int(cut.size.x)):
			var part := cut.size.min(r.size - Vector2(x, y))
			var s := Sprite2D.new()
			s.texture = SheetCut.of(sheet, [cut.position.x, cut.position.y, part.x, part.y])
			s.centered = false
			s.position = r.position + Vector2(x, y)
			_ground.add_child(s)

# Casca composta na hora com os materiais da vila: a mesma sala serve a todas
# (images/interior/cascas.json: vila → recorte de cada parte em cascas.png)
func _shell(style: String, side: float, wall: float, bottom: float, door_x: float, door_w: float, muros: Array) -> void:
	var table: Dictionary = (load(SHELLS + ".json") as JSON).data
	var mats: Dictionary = table.get(style, table[""])
	var y := size.y - bottom
	for m in [["chao", Rect2(side, wall, size.x - side * 2, y - wall)], ["parede", Rect2(side, 0, size.x - side * 2, wall)],
			["lado_e", Rect2(0, 0, side, size.y)], ["lado_d", Rect2(size.x - side, 0, side, size.y)],
			["frente", Rect2(side, y, door_x - side, bottom)], ["frente", Rect2(door_x + door_w, y, size.x - side - door_x - door_w, bottom)],
			["soleira", Rect2(door_x, y, door_w, bottom)]]:
		_tile(SHELLS + ".png", _cut(mats[m[0]]), m[1])
	for r in [Rect2(side, wall, size.x - side * 2, 5), Rect2(side, wall + 5, 5, y - wall - 5)]:   # sombra das paredes no chão
		var shade := ColorRect.new()
		shade.color = SHADE
		shade.position = r.position
		shade.size = r.size
		shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_ground.add_child(shade)

	for w in muros:
		var m := Rect2(w[0], w[1], w[2], float(w[3]) - float(w[4]))
		_tile(SHELLS + ".png", _cut(mats.lado_e), m)
		if w[4] > 0:                          # o fim do muro visto de frente, até o rodapé
			var c := _cut(mats.parede)
			_tile(SHELLS + ".png", Rect2(c.position.x, c.end.y - w[4], c.size.x, w[4]), Rect2(m.position.x, m.end.y, m.size.x, w[4]))

func _cut(c: Array) -> Rect2:
	return Rect2(c[0], c[1], c[2], c[3])

# Cômodo sem o jogador fica no escuro; do vão se veem os dois
var _view := Rect2()    # último rect() anunciado
var _covers := []       # [[Rect2 (mundo), ColorRect], ...]

func _comodos(rects: Array) -> void:
	for c in rects:
		var r := _cut(c)
		var cover := ColorRect.new()
		cover.color = Color("0b090e")
		cover.position = r.position
		cover.size = r.size
		cover.z_index = 50
		cover.light_mask = 0          # a vela do outro cômodo não vaza
		cover.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(cover)
		_covers.append([Rect2(position + r.position, r.size), cover])

func _show_comodo(delta: float) -> void:
	var at := manager.player.global_position
	var no_vao := not _covers.any(func(c): return c[0].has_point(at))
	for c in _covers:
		var goal := 0.0 if no_vao or c[0].has_point(at) else 1.0
		c[1].modulate.a = move_toward(c[1].modulate.a, goal, delta * 4.0)
	var now := rect()
	if now != _view:
		_view = now
		comodo_changed.emit()

# Móveis de quem mora aqui: vaga → [[peça, donos], ...]. Uma cama por morador (o
# casal divide a grande), um lugar à mesa para cada um e o canto de cada ofício.
func _moveis_dos_moradores() -> Dictionary:
	var out := {"cama": [], "banco": [], "oficio": []}
	var deitados := {}
	for id in building.get("residents", []) if manager else []:
		out.banco.append(["banco", []])
		var d := manager.def_of(id)
		var canto := ["oficio_" + d.role, []]
		if not canto in out.oficio and PackSprite.has_piece(FURNITURE, canto[0]):
			out.oficio.append(canto)
		if deitados.has(id):
			continue
		var par: Array = building.residents.filter(func(o): return d.bonds.get(o, {}).get("kind", "") == "casal")
		out.cama.append(["cama_casal", [id, par[0]]] if par else ["cama", [id]])
		for o in out.cama[-1][1]:
			deitados[o] = true
	return out

func _add_piece(id: String, at: Vector2, donos := []) -> void:
	var info := PackSprite.piece(FURNITURE, id)
	for r in info.get("solid", []):
		_solid(Rect2(at + Vector2(r[0], r[1]), Vector2(r[2], r[3])))
	for spot in info.get("spots", {}):
		for i in info.spots[spot].size():
			var s: Array = info.spots[spot][i]
			add_spot(spot, at + Vector2(s[0], s[1]), str(s[2]), at + Vector2(s[3], s[4]) if s.size() > 4 else Vector2.INF,
				donos[i] if i < donos.size() else "")
	var p := _desenha(id, at)
	_moveis.append({"id": id, "no": p})
	if manager and not p.lights().is_empty():
		manager.world.day_night.lights.register_node(p, p.lights())   # velas e fogo

var _moveis := []     # [{id, no}] cada móvel posto na sala

func _desenha(id: String, at: Vector2) -> PackSprite:
	var p := PackSprite.new()
	p.sheet_id = FURNITURE
	p.variant = id
	p.position = at
	add_child(p)
	return p

# Grade da sala; o corpo do jogador entra nela
func _build_nav() -> void:
	nav = NavService.new()
	nav.name = "RoomNav"
	add_child(nav)
	nav.setup_room(_floor, _solids)
	if manager:
		nav.register(manager.player.nav_body)

# o corpo do jogador volta para a multidão lá de fora
func _exit_tree() -> void:
	if nav and manager and is_instance_valid(manager.player):
		manager.world.nav.register(manager.player.nav_body)

# Objetos de missão desta construção: cada um no seu "spot" (sem spot, o
# ponto padrão ""); os que aparecem juntos no mesmo ponto ficam lado a lado.
# Roda ao entrar, quando a missão põe objetos e a cada tique dela
# (QuestSystem._process): o que entra, sai ou troca com a hora muda na hora.
var _qi := {}     # "qid:índice" -> QuestInteract

func _add_quest_interacts() -> void:
	var qs = manager.quests if manager else null
	if qs == null:
		return
	var used := {}
	var ficam := {}
	var trocas := {}
	for item in qs.interacts_in(str(building.get("id", ""))):
		var spec: Dictionary = qs.state(item[0]).interacts[item[1]]
		var spot := str(spec.get("spot", ""))
		var key := "%s:%d" % [item[0], item[1]]
		ficam[key] = true
		var n = _qi.get(key)
		if not is_instance_valid(n):
			n = QuestInteract.new()
			n.qs = qs
			n.qid = item[0]
			n.spec = spec
			add_child(n)
			_qi[key] = n
			n.pousa(spots.get(spot, spots[""])[0].lie - spot_pos(spot))
		var k: int = used.get(spot, 0)
		n.global_position = spot_pos(spot) + Vector2(28.0 * k, 0)   # só depois de estar na árvore
		if n.aparece():
			used[spot] = k + 1
			trocas.merge(spec.get("moveis", {}))
	for key in _qi.keys():
		if not ficam.has(key):
			if is_instance_valid(_qi[key]):
				_qi[key].queue_free()
			_qi.erase(key)
	_troca_moveis(trocas)

# "moveis": {peça: outra} no ponto de missão: enquanto ele aparece, o móvel da sala é
# desenhado com a outra peça (a cadeira que amanhece virada). A colisão é a do móvel.
func _troca_moveis(trocas: Dictionary) -> void:
	for m in _moveis:
		var id: String = trocas.get(m.id, m.id)
		if m.no.variant != id:
			m.no.queue_free()
			m.no = _desenha(id, m.no.position)

func _process(delta: float) -> void:
	if manager == null:
		return
	_show_comodo(delta)
	# quem a rotina põe aqui enquanto o jogador está dentro entra pela porta
	_check -= delta
	if _check <= 0.0:
		_check = 1.0
		var bid := str(building.get("id", ""))
		for id in _convidados.keys():       # quem deixou de ser convidado daqui some
			var n = _people.get(id)
			if not manager.is_room_guest(id, bid) and not (manager.dialogue and manager.dialogue.is_open() and manager.dialogue.get("npc") == n):
				if is_instance_valid(n):
					n._leave_room()      # sai pela porta, não some no meio da sala
				_people.erase(id)
				_convidados.erase(id)
		for id in manager.building_inside(bid):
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
	_people_root.add_child(n)
	_people[id] = n
	var g: Dictionary = manager.guest_spots.get(id, {})
	if not g.is_empty():       # convidado com lugar marcado: o ponto é só dele
		_convidados[id] = true
		var off: Array = g.get("off", [0, 0])
		spots.erase("@" + id)
		add_spot("@" + id, spot_pos(str(g.spot)) - position + Vector2(off[0], off[1]), str(g.get("dir", "down")))
		from_door = false
	n.enter_room(self, from_door)

var _convidados := {}

func pessoa(id: String) -> VillagerNpc:
	var n = _people.get(id)
	return n if is_instance_valid(n) else null

func people() -> Array:
	return _people.values().filter(func(n): return is_instance_valid(n))

func door_point() -> Vector2:
	return _door

# ─── Pontos nomeados ─────────────────────────────────────────────────────────
# Usados pelos NPCs (claim) e por tudo que a missão põe dentro de uma
# construção ("building" + "spot"): com "lie", a peça fica ali (em cima do móvel) e quem mexe, em pos.
var spots := {}     # nome -> [{pos, dir, lie, dono, by}] (mundo); o 1º de "" é o padrão

func add_spot(id: String, at: Vector2, dir := "down", lie := Vector2.INF, dono := "") -> void:
	if not spots.has(id):
		spots[id] = []
	spots[id].append({"pos": position + at, "dir": dir, "lie": position + lie, "dono": dono, "by": null})

func spot_pos(id: String) -> Vector2:
	return spots.get(id, spots[""])[0].pos

# Lugar de `who` para o que ele vai fazer: o primeiro nome da lista que tenha
# ponto dele ou livre. Um corpo por ponto: ninguém se amontoa; o que tem dono
# (a cama de cada morador) é só do dono. Sala sem o ponto (ou todos ocupados): em pé num lugar livre do piso.
func claim(who: Node2D, names: Array) -> Dictionary:
	for id in names:
		var free := {}
		for s in spots.get(id, []):
			if is_same(s.by, who):
				return s
			if free.is_empty() and not is_instance_valid(s.by) and s.dono in ["", who.def.id]:
				free = s
		if not free.is_empty():
			release(who)
			free.by = who
			return free
	release(who)
	return {"pos": free_spot(who), "dir": "down", "lie": Vector2.INF}

func release(who: Node2D) -> void:
	for id in spots:
		for s in spots[id]:
			if is_same(s.by, who):
				s.by = null

# ponto livre no piso (longe dos outros e da porta)
func free_spot(who: Node2D) -> Vector2:
	for i in 30:
		var p := nav.nearest_free(Vector2(randf_range(_floor.position.x, _floor.end.x), randf_range(_floor.position.y, _floor.end.y)))
		if p.distance_to(_door) > 40.0 and nav.body_at(p, NpcManager.NPC_RADIUS * 1.5, who.mover) == null:
			return p
	return nav.nearest_free(_floor.get_center())

# Móvel ou divisória: barra o jogador e a grade dos NPCs
func _solid(r: Rect2) -> void:
	_box(_body, r)
	_solids.append(Rect2(position + r.position, r.size))

func _box(body: StaticBody2D, r: Rect2) -> void:
	var cs := CollisionShape2D.new()
	var shape := RectangleShape2D.new()
	shape.size = r.size
	cs.shape = shape
	cs.position = r.position + r.size / 2.0
	body.add_child(cs)

# Peças comuns dos interiores desenhados (mina, JsonInterior)
const BLOCK := 256          # o chão vai em blocos: cada desenho aceita no máximo 15 luzes

func _fundo(cor: Color) -> void:
	var bg := ColorRect.new()
	bg.color = cor
	bg.position = Vector2(-2000, -2000)
	bg.size = size + Vector2(4000, 4000)
	bg.z_index = -3
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)

func _blocos(pai: Node, tex: Texture2D) -> void:
	for y in range(0, int(size.y), BLOCK):
		for x in range(0, int(size.x), BLOCK):
			var s := _sprite(tex, Rect2(x, y, mini(BLOCK, int(size.x) - x), mini(BLOCK, int(size.y) - y)))
			s.position = Vector2(x, y)
			pai.add_child(s)

func _sprite(tex: Texture2D, region: Rect2) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = tex
	s.centered = false
	s.region_enabled = true
	s.region_rect = region
	return s

func _light(pos: Vector2, color: Color, radius: float, energy: float) -> PointLight2D:
	var l := PointLight2D.new()
	l.texture = NightLights.make_light_texture(64)   # mesmo degradê em degraus das luzes do mapa
	l.texture_scale = radius / 32.0
	l.energy = energy
	l.color = color
	l.position = pos
	return l

# Área que, pisada, pede a saída
func _saida(r: Rect2) -> void:
	var area := Area2D.new()
	area.collision_layer = 0
	area.collision_mask = 2 | 1
	var cs := CollisionShape2D.new()
	var shape := RectangleShape2D.new()
	shape.size = r.size
	cs.shape = shape
	cs.position = r.position + r.size / 2.0
	area.add_child(cs)
	add_child(area)
	area.body_entered.connect(_on_exit_body)

# chamado pelo World depois da animação de entrada
func arm() -> void:
	_armed = true

func _on_exit_body(b: Node) -> void:
	if _armed and b is Player:
		_armed = false
		exit_requested.emit()

func is_walkable(world_pos: Vector2) -> bool:
	return nav.walkable(world_pos)

# O que a câmera enquadra (mundo): o cômodo do jogador com as paredes dele (no
# vão, o último); sala de um cômodo só, ela toda
func rect() -> Rect2:
	for c in _covers:
		if manager and c[0].has_point(manager.player.global_position):
			return c[0].grow_individual(16, 0, 16, 0).intersection(Rect2(position, size))
	return _view if _view.has_area() else Rect2(position, size)
