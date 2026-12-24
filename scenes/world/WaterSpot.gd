extends Node2D
class_name WaterSpot
# A água mais perto do jogador, para encher a caneca: poço, fonte, bica (data/world/estrada.json
# "fontes") ou a beira de um rio. Um nó só, que anda com ele. Água do mar não serve: rio tem
# outra margem.

const GRUPO := "agua_doce"
const PECA := 46.0                 # alcance até uma peça (o pé dela)
const BEIRA := [14.0, 22.0, 30.0]
const MARGEM := 720.0              # a outra margem de um rio está mais perto do que isto

var mgr: NpcManager
var _de := Vector2.INF             # onde o jogador estava na última procura
var _tem := false

func _ready() -> void:
	add_to_group("interactables")

func interact_label() -> String:
	return "Encher a caneca"

func can_interact(player: Node2D) -> bool:
	if player.item_count(ItemConfig.ID.CANECA) <= 0:
		return false
	if player.global_position.distance_to(_de) > 5.0:
		_de = player.global_position
		_tem = _procura(_de)
	return _tem

func _procura(p: Vector2) -> bool:
	for n in get_tree().get_nodes_in_group(GRUPO):
		if n.global_position.distance_to(p) <= PECA:
			global_position = n.global_position
			return true
	for r in BEIRA:
		for i in 8:
			var a: Vector2 = p + Vector2.from_angle(i * TAU / 8.0) * r
			if Water.depth_at(self, a) < 0.0 and _doce(a):
				global_position = a
				return true
	return false

# Terra dos dois lados, em alguma direção
func _doce(p: Vector2) -> bool:
	for i in 4:
		var v := Vector2.from_angle(i * TAU / 8.0)
		if _terra(p, v) and _terra(p, -v):
			return true
	return false

func _terra(p: Vector2, v: Vector2) -> bool:
	var d := 32.0
	while d < MARGEM:
		if Water.depth_at(self, p + v * d) >= 0.0:
			return true
		d += 32.0
	return false

func interact(player: Node2D) -> void:
	player.perform(self, "idle", 0.8)

func work_done(player: Node2D) -> void:
	if player.remove_item(ItemConfig.ID.CANECA, 1):
		player.collect_item(ItemConfig.ID.CANECA_AGUA, 1)
		PlayerLog.add("encheu")
