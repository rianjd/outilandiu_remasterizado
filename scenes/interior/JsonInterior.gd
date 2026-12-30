extends Interior
class_name JsonInterior
# Interior desenhado por inteiro (um andar por json), tudo por dado:
# images/interior/<arte>.json (chão, peças, colisão, luzes e pontos em px) e
# data/world/interiores.json (portas, passagens entre andares e o que muda com a história).

const DATA := "res://data/world/interiores.json"
const DIR := "res://images/interior/"
const LUZES := {"fogo": Color(1.0, 0.74, 0.46), "brasa": Color(1.0, 0.5, 0.26), "frio": Color(0.55, 0.74, 1.0)}
const FATIA := 8.0          # a pegada redonda vira faixas na grade de andar

static var _dados: Dictionary

var spec: Dictionary        # a entrada dele em interiores.json
var arte: Dictionary        # o json da arte
var chega := ""             # ponto onde o jogador aparece
var estado := ""            # o que está desenhado agora (peças, teto e atores)
var _muda: Node2D           # o que troca com a história e fica na ordem dos pés
var _chao_muda: Node2D      # idem, abaixo de quem anda
var _variantes := {}        # id -> {rect, base} da folha de peças
var _relogio := 0.0

static func dados() -> Dictionary:
	if _dados.is_empty():
		var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DATA))
		d.erase("_nota")
		WorldPlaces.resolve(d)     # quem tem "at"+"off" ganha x e y
		_dados = d
	return _dados

# Condição das falas sobre o que vale agora nesta vida
static func vale(when: Dictionary) -> bool:
	return DialogueRules.check(when, {"knows": GameData.knows, "player_tags": GameData.player_tags, "world_flags": GameData.world_flags})

func _ready() -> void:
	spec = building.comodos
	arte = JSON.parse_string(FileAccess.get_file_as_string(DIR + str(spec.arte) + ".json"))
	for v in JSON.parse_string(FileAccess.get_file_as_string("res://" + str(arte.sheet).replace(".png", ".json"))).variants:
		_variantes[v.id] = v
	size = Vector2(arte.size[0], arte.size[1])
	_fundo(Color("0b090e"))
	var chao := Node2D.new()                # fora da ordenação: sempre embaixo de quem anda
	chao.z_index = -2
	add_child(chao)
	_blocos(chao, load(DIR + str(spec.arte) + ".png"))
	_chao_muda = Node2D.new()
	chao.add_child(_chao_muda)
	_muda = Node2D.new()
	_muda.y_sort_enabled = true
	add_child(_muda)
	_people_root = Node2D.new()             # visitas (NpcManager.guest_spots)
	_people_root.position = -position       # position dos NPCs = mundo, como lá fora
	_people_root.y_sort_enabled = true
	add_child(_people_root)
	_body = StaticBody2D.new()
	_body.collision_layer = 1
	add_child(_body)
	for r in arte.solid:
		_solid(Rect2(r[0], r[1], r[2], r[3]))
	for a in spec.get("atores", []):
		if a.has("pegada") and vale(a.get("when", {})):
			_pegada(_ponto(str(a.spot)), Vector2(a.pegada[0], a.pegada[1]))
	# a saída: a célula da boca (porta da rua ou escada)
	var cell := float(arte.cell)
	_saida(Rect2(Vector2(arte.mouth[0], arte.mouth[1]) * cell + Vector2(2, 12), Vector2(cell - 4, 8)))
	var aqui := chega if arte.spots.has(chega) else str(spec.chega)
	entry = position + _ponto(aqui)
	_door = entry
	_floor = Rect2(position, size)
	_build_nav()
	for id in arte.spots:
		add_spot(id, _ponto(id))
	add_spot("", entry - position)
	y_sort_enabled = true
	for id in spec.get("passagens", {}):
		var p: Dictionary = spec.passagens[id]
		var porta := BuildingDoor.new()
		porta.building_id = str(p.para)
		porta.chega = str(p.chega)
		porta.rotulo = str(p.rotulo)
		porta.quando = p.get("when", {})
		porta.world = manager.world if manager else null
		porta.position = _ponto(id)
		add_child(porta)
	for l in arte.lights:
		var luz := _light(Vector2(l[0], l[1]), LUZES[l[2]], l[3], l[4])
		add_child(luz)
	if spec.has("ambiente"):     # debaixo da terra: a mesma luz a qualquer hora
		ambient = Color(str(spec.ambiente))
		night = Color(0, 0, 0, 0)
	if arte.has("ar"):
		_laco(arte.ar, 1)
	_atualiza()
	if manager:
		_add_quest_interacts()

func _ponto(id: String) -> Vector2:
	var p: Array = arte.spots[id]
	return Vector2(p[0], p[1])

# Elipse que barra o corpo (e a grade, em faixas)
func _pegada(meio: Vector2, raio: Vector2) -> void:
	var pts := PackedVector2Array()
	for i in 20:
		pts.append(meio + Vector2.from_angle(i * TAU / 20.0) * raio)
	var forma := CollisionPolygon2D.new()
	forma.polygon = pts
	_body.add_child(forma)
	var y := -raio.y
	while y < raio.y:
		var h := minf(FATIA, raio.y - y)
		var w := raio.x * sqrt(maxf(0.0, 1.0 - pow((y + h / 2.0) / raio.y, 2.0)))
		_solids.append(Rect2(position + meio + Vector2(-w, y), Vector2(w * 2.0, h)))
		y += FATIA

# O que a história pede agora: {pecas: [[id, pos, chao]], teto: nome, atores: [índices]}
func _agora() -> Dictionary:
	var pecas := []
	for p in arte.pieces:
		var id: String = p.id
		for troca in spec.get("pecas", {}).get(id, []):
			if vale(troca.when):
				id = str(troca.vira)
				break
		if id != "":
			pecas.append([id, Vector2(p.pos[0], p.pos[1]), bool(p.get("chao", false))])
	var teto := ""
	if arte.has("teto"):
		for nome in arte.teto.estados:
			if teto == "" or (spec.get("teto", {}).has(nome) and vale(spec.teto[nome])):
				teto = nome
		for c in arte.teto.pecas.get(teto, []):
			pecas.append([str(c[0]), Vector2(c[1], c[2]), true])
	var atores := []
	var lista: Array = spec.get("atores", [])
	for i in lista.size():
		if vale(lista[i].get("when", {})):
			atores.append(i)
	return {"pecas": pecas, "teto": teto, "atores": atores}

# Refaz só quando muda: as folhas grandes dos atores ficam na memória enquanto estão em cena
func _atualiza() -> void:
	var a := _agora()
	var chave := str(a)
	if chave == estado:
		return
	estado = chave
	for v in _muda.get_children() + _chao_muda.get_children():
		v.get_parent().remove_child(v)      # o novo pega o mesmo nome
		v.queue_free()                      # a folha fica até o fim do quadro: quem a usa de novo não recarrega
	if a.teto != "":
		var t: Dictionary = arte.teto
		var i: int = t.estados.find(a.teto)
		for f in [["amanda_teto", t.cell], ["amanda_teto_luz", t.luz]]:
			var s := _sprite(load(DIR + f[0] + ".png"), Rect2(i * f[1][0], 0, f[1][0], f[1][1]))
			s.position = Vector2(t.pos[0], t.pos[1])
			_chao_muda.add_child(s)
		if a.teto == t.estados[-1]:
			_laco(t.neve, 100, _muda)
	var folha: Texture2D = load("res://" + str(arte.sheet))
	for p in a.pecas:
		var v: Dictionary = _variantes[p[0]]
		var s := _sprite(folha, Rect2(v.rect[0], v.rect[1], v.rect[2], v.rect[3]))
		s.name = p[0]
		s.position = p[1]
		s.offset = -Vector2(v.base[0], v.base[1])
		(_chao_muda if p[2] else _muda).add_child(s)
	for i in a.atores:
		_ator(spec.atores[i])

# Tira de quadros em laço ({sheet, pos, cell, frames, fps})
func _laco(d: Dictionary, z: int, pai: Node = self) -> void:
	var tex: Texture2D = load(DIR + str(d.sheet) + ".png")
	var f := SpriteFrames.new()
	f.set_animation_speed("default", d.fps)
	for i in int(d.frames):
		f.add_frame("default", _recorte(tex, Rect2(i * d.cell[0], 0, d.cell[0], d.cell[1])))
	var s := AnimatedSprite2D.new()
	s.sprite_frames = f
	s.centered = false
	s.position = Vector2(d.pos[0], d.pos[1])
	s.z_index = z
	pai.add_child(s)
	s.play()

# Criatura parada em cena: folha de images/sprites (cells, times e âncora no json dela)
func _ator(d: Dictionary) -> void:
	var base := "res://images/sprites/" + str(d.folha)
	var m: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(base + ".json"))
	var tex: Texture2D = load(base + ".png")
	var an: Dictionary = m.anims[str(d.anim)]
	var f := SpriteFrames.new()
	f.set_animation_speed("default", an.fps)
	f.set_animation_loop("default", an.loop)
	var cols := int(m.cols)
	for i in an.cells.size():
		var c := int(an.cells[i])
		f.add_frame("default", _recorte(tex, Rect2((c % cols) * m.cell[0], (c / cols) * m.cell[1], m.cell[0], m.cell[1])), an.times[i])
	var s := AnimatedSprite2D.new()
	s.name = str(d.folha)
	s.sprite_frames = f
	s.centered = false
	s.offset = -Vector2(m.anchor[0], m.anchor[1])
	s.position = _ponto(str(d.spot))
	_muda.add_child(s, true)
	s.play()

func _recorte(tex: Texture2D, r: Rect2) -> AtlasTexture:
	var a := AtlasTexture.new()
	a.atlas = tex
	a.region = r
	return a

func _process(delta: float) -> void:
	super(delta)
	_relogio -= delta
	if _relogio <= 0.0:
		_relogio = 0.2
		_atualiza()
