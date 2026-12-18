extends Npc
# Substitui npc/farmer.js
# As animações são configuradas no SpriteFrames do Farmer.tscn, sem código

func _ready() -> void:
	npc_type = "farmer"
	super._ready()
	_find_closest_farm()

func _find_closest_farm() -> void:
	var farms := get_tree().get_nodes_in_group("farm_tiles")
	var closest_dist := INF
	for farm in farms:
		if farm.timeout > 0 or farm.grow == 1:
			continue
		var d := position.distance_to(farm.position)
		if d < closest_dist:
			closest_dist = d
			closest_work_target = farm

func on_reach_target() -> void:
	is_working = true
	sprite.play("farmer_farm")
	var farm = closest_work_target

	farm.timeout = 1
	_grow_farm(farm)

	await get_tree().create_timer(180.0).timeout
	farm.timeout = 0

	await get_tree().create_timer(5.0).timeout
	is_working = false
	_find_closest_farm()

func _grow_farm(farm: Node2D) -> void:
	if farm.grow >= 2:
		return
	var delay := randf_range(80.0, 90.0)
	await get_tree().create_timer(delay).timeout
	farm.grow += 1
	farm.texture = _farm_texture(farm)
	_grow_farm(farm)

func _farm_texture(farm: Node2D) -> Texture2D:
	match farm.grow:
		0: return load("res://images/farm/farm-tile%d.png" % farm.index)
		1: return load("res://images/farm/grow-tile%d.png" % farm.index)
		2: return load("res://images/farm/last-tile%d.png" % farm.index)
	return null
