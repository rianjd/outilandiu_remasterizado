extends Node
# As aberturas escuras da muralha: por onde se passa (portões) o corpo atravessa inteiro nos
# dois sentidos; porta que é só desenho (no alto da passarela) barra embaixo.
#   godot --headless --path . res://tests/Portoes.tscn -- --saves-dir=<pasta>
const LARGO := Vector2(24, 12)
var world: Node2D
var player: Player
var corpo: CharacterBody2D       # o mesmo teste com um corpo largo
var fails := 0

func _ready() -> void:
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		get_tree().quit(2); return
	_run.call_deferred()

func _check(nome: String, ok: bool, info = "") -> void:
	fails += int(not ok)
	print("[OK]   " if ok else "[FAIL] ", nome, "  ", info)

func _run() -> void:
	world = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(world)
	player = world.get_node("Player")
	for i in 5: await get_tree().process_frame
	player.set_physics_process(false)
	world.npc_manager.process_mode = Node.PROCESS_MODE_DISABLED
	var largo := CharacterBody2D.new()
	largo.collision_mask = 1
	largo.collision_layer = 0
	largo.shape_owner_add_shape(largo.create_shape_owner(largo), ChunkStreamer.rect_shape(LARGO))
	world.add_child(largo)
	largo.add_collision_exception_with(player)
	player.add_collision_exception_with(largo)
	var m := GameData.world_manifest()
	var i := 0
	var portoes := vaos()
	for r: Rect2 in portoes:
		i += 1
		var meio := r.get_center()
		await _vai(meio)
		for q in [["jogador", player, SpeciesConfig.footprint(player.species).x], ["corpo largo", largo, LARGO.x]]:
			var passa := 0
			var livre := []
			var passos := range(-40, 41, 2)
			for dx in passos:
				var ida := _anda(q[1], meio + Vector2(dx, -r.size.y / 2.0 - 30), Vector2.DOWN, r.size.y + 60)
				var volta := _anda(q[1], meio + Vector2(dx, r.size.y / 2.0 + 30), Vector2.UP, r.size.y + 60)
				if ida != volta:
					_check("portão %d: ida e volta iguais em %+d" % [i, dx], false, [ida, volta])
				if ida and volta: livre.append(dx)
				passa += int(ida and volta and absi(dx) <= 26 - q[2] / 2.0)
			var cabe: int = passos.filter(func(d): return absi(d) <= 26 - q[2] / 2.0).size()
			_check("portão %d, %s: passa nos dois sentidos em todo o arco" % [i, q[0]], passa == cabe,
				"folga %d px, do meio %+d a %+d" % [livre.size() * 2, livre.min() if livre else 0, livre.max() if livre else 0])
	i = 0
	for q in m.portas_pintadas:
		i += 1
		var pe := Vector2(q[0], q[1])
		await _vai(pe)
		for b in [["jogador", player], ["corpo largo", largo]]:
			var frente := _para(b[1], pe + Vector2(0, 60), Vector2.UP, 200)
			var tras := _para(b[1], pe + Vector2(0, -190), Vector2.DOWN, 200)
			_check("porta pintada %d, %s: barra dos dois lados" % [i, b[0]], frente >= pe.y - 4 and tras <= pe.y - 40,
				"pela frente para a %d px do pé, por trás a %d px" % [frente - pe.y, pe.y - tras])
	print("aberturas: %d portões, %d portas pintadas; falhas %d" % [portoes.size(), m.portas_pintadas.size(), fails])
	print("FIM DO TESTE")
	get_tree().quit()

# Um retângulo por portão (o gerador dá o vão em pedaços que se encostam)
static func vaos() -> Array:
	var out: Array[Rect2] = []
	for q in GameData.world_manifest().passagens:
		var r := Rect2(q[0], q[1], q[2], q[3])
		for o in out.filter(func(v): return v.grow(1.0).intersects(r)):
			out.erase(o)
			r = r.merge(o)
		out.append(r)
	return out

func _vai(p: Vector2) -> void:
	player.global_position = p
	world.streamer.update_now()
	for i in 6: await get_tree().physics_frame

# Anda `px` em linha reta: chegou?
func _anda(b: CharacterBody2D, de: Vector2, dir: Vector2, px: float) -> bool:
	b.global_position = de
	return not b.test_move(b.global_transform, dir * px)

# Até onde vai antes de barrar (y do pé)
func _para(b: CharacterBody2D, de: Vector2, dir: Vector2, px: float) -> float:
	b.global_position = de
	b.move_and_collide(dir * px)
	return b.global_position.y
