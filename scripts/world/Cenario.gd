class_name Cenario
extends Node
# Peças do pack postas no mapa por dado (data/world/cenario.json). O desenho de cada uma sai do que
# já está salvo (world_flags, fatos sabidos, missões): vale o 1º "estado" cujo "when" passa; nenhum = não há nada ali.
# "at"+"off": lugar (WorldPlaces). "folha" no estado troca a da peça. "chao": deitada no chão, sempre abaixo de quem anda.
# "missao": peça só dela; com a missão desligada (_ativas.json) não aparece.
# "solido" (no estado): barra o passo no "foot" da peça.

const PATH := "res://data/world/cenario.json"

var mundo: Node
var pecas: Array = []
var _postas := {}      # índice -> {"estado", "no"}

func setup(w: Node, quests: QuestSystem) -> void:
	mundo = w
	pecas = JSON.parse_string(FileAccess.get_file_as_string(PATH)).pecas
	WorldPlaces.resolve(pecas)
	quests.changed.connect(func(_qid): atualiza())
	atualiza()

func atualiza() -> void:
	for i in pecas.size():
		var p: Dictionary = pecas[i]
		var e := _estado(p)
		var id := str(e.get("peca", ""))
		var velha: Dictionary = _postas.get(i, {})
		if str(velha.get("estado", "")) == id:
			continue
		if velha.has("no"):
			_tira(velha.no)
		_postas[i] = {"estado": id}
		if id != "":
			_postas[i]["no"] = _poe(p, e)

func _estado(p: Dictionary) -> Dictionary:
	if p.has("missao") and not QuestDB.all().has(str(p.missao)):
		return {}
	for e in p.estados:
		if DialogueRules.check(e.get("when", {}), {"world_flags": GameData.world_flags, "knows": GameData.knows}):
			return e
	return {}

# A peça no mapa agora (null se não há): testes e quem precisar saber onde está
func no(id: String) -> PackSprite:
	for i in _postas:
		if _postas[i].estado == id:
			return _postas[i].no
	return null

func _poe(p: Dictionary, e: Dictionary) -> PackSprite:
	var s := PackSprite.new()
	s.sheet_id = str(e.get("folha", p.folha))
	s.variant = str(e.peca)
	s.position = Vector2(float(p.x), float(p.y))
	if bool(p.get("chao", false)):
		s.z_index = -1
	mundo.work_spots.add_child(s)
	mundo.day_night.lights.register_node(s, s.lights())
	if bool(e.get("solido", false)):
		var f: Array = PackSprite.piece(s.sheet_id, s.variant).foot
		var area := Rect2(-float(f[0]) / 2.0, -float(f[1]), float(f[0]), float(f[1]))
		var corpo := StaticBody2D.new()
		if s.z_index < 0:
			corpo.add_to_group("rasteiro")      # buraco no chão: barra o pé, não a vista
		var cs := CollisionShape2D.new()
		cs.shape = ChunkStreamer.rect_shape(area.size)
		cs.position = area.get_center()
		corpo.add_child(cs)
		s.add_child(corpo)
		var celulas: Array = mundo.nav.cells_of(Rect2(s.position + area.position, area.size))
		for c in celulas:
			mundo.nav.set_obstacle(c, true)
		s.set_meta("celulas", celulas)
	return s

func _tira(s: PackSprite) -> void:
	for c in s.get_meta("celulas", []):
		mundo.nav.set_obstacle(c, false)
	s.get_parent().remove_child(s)
	s.queue_free()
