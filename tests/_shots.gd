extends Node
# temporário: prints do mundo em pontos fixos (rodar com --saves-dir)
const OUT := "/tmp/claude-1000/s/294480001595/scratchpad/shots/"
func _ready() -> void:
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		get_tree().quit(2); return
	DirAccess.make_dir_recursive_absolute(OUT)
	_run.call_deferred()
func _run() -> void:
	var world: Node2D = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(world)
	for i in 5: await get_tree().process_frame
	world.get_node("DayNightCycle").set_hour(float(OS.get_environment("HOUR")) if OS.get_environment("HOUR") != "" else 12.0)
	var player: Player = world.get_node("Player")
	while not world.npc_manager.loaded:
		await get_tree().process_frame
	var spots := {"spawn": player.global_position}
	var extra := OS.get_environment("SHOTS")
	for s in extra.split(";", false):
		var p := s.split(",")
		spots[p[0]] = Vector2(float(p[1]), float(p[2]))
	for n in spots:
		player.global_position = spots[n]
		world.streamer.update_now()
		var cam: Camera2D = player.get_node("Camera2D")
		if OS.get_environment("ZOOM") != "":
			cam.zoom = Vector2.ONE * float(OS.get_environment("ZOOM"))
		cam.reset_smoothing()
		for i in 12:
			world.npc_manager.refresh_now()
			await get_tree().process_frame
		for i in 60: await get_tree().process_frame
		if OS.get_environment("CLEAR") != "":
			var c := OS.get_environment("CLEAR").split(",")
			var r := Rect2(float(c[0]), float(c[1]), float(c[2]) - float(c[0]), float(c[3]) - float(c[1]))
			for n2 in world.find_children("*", "Node2D", true, false):
				if (n2 is ChoppableTree or n2 is PackSprite or n2 is Sprite2D) and r.has_point(n2.global_position):
					n2.visible = false
		if OS.get_environment("NOHUD") != "":
			for cl in world.find_children("*", "CanvasLayer", true, false):
				cl.visible = false
			for cl in get_tree().root.find_children("*", "CanvasLayer", true, false):
				cl.visible = false
			player.visible = false
			await RenderingServer.frame_post_draw
		if OS.get_environment("DIALOGUE") != "" and not world.npc_manager.npcs.is_empty():
			var ids: Array = world.npc_manager.npcs.keys()
			var speaker: VillagerNpc = world.npc_manager.npcs[ids[0]]
			world.npc_manager.dialogue.open(speaker)
			# Dá tempo para o balão do NPC e as opções terminarem a abertura.
			for i in 90: await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(OUT + n + ".png")
		print("shot ", n, " ", spots[n])
	if OS.get_environment("INTERIOR") != "":
		for i in 30: await get_tree().process_frame
		var d = world.get_children().filter(func(c): return c is BuildingDoor and c.use == "shop")
		if not d.is_empty():
			player.global_position = d[0].global_position
			await world.enter_building(d[0].building_id)
			for i in 30: await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png(OUT + "interior.png")
			print("shot interior")
	get_tree().quit()
