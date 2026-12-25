extends Node2D
class_name FireSpot
# O fogo mais perto do jogador, para assar: lareira das casas e fogueiras do mundo
# (data/world/drops.json "assa_em"; o PackSprite entra no grupo sozinho). Um nó só, como o WaterSpot.

const GRUPO := "fogo"
const ALCANCE := 44.0              # até o pé da peça

func _ready() -> void:
	add_to_group("interactables")

func interact_label() -> String:
	return "Assar"

func can_interact(player: Node2D) -> bool:
	if _cru(player) == 0:
		return false
	for n in get_tree().get_nodes_in_group(GRUPO):
		if n.is_visible_in_tree() and n.global_position.distance_to(player.global_position) <= ALCANCE:
			global_position = n.global_position
			return true
	return false

static func _cru(player: Node2D) -> int:
	for id in ItemConfig.ITEMS:
		if ItemConfig.assado(id) != 0 and player.item_count(id) > 0:
			return id
	return 0

func interact(player: Node2D) -> void:
	player.perform(self, "plant", 0.8)

# Um de cada vez
func work_done(player: Node2D) -> void:
	var cru := _cru(player)
	if cru != 0 and player.remove_item(cru, 1):
		var pronto := ItemConfig.assado(cru)
		player.collect_item(pronto, 1)
		PlayerLog.add("assou", {"item": pronto})
