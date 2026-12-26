extends Node
# temporário: prints do mundo em pontos fixos (rodar com --saves-dir)
# pasta de saída: env SHOTS_OUT (terminada em "/")
var OUT := OS.get_environment("SHOTS_OUT") if OS.get_environment("SHOTS_OUT") != "" else "/tmp/claude-1000/s/294480001595/scratchpad/shots/"
func _ready() -> void:
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		get_tree().quit(2); return
	DirAccess.make_dir_recursive_absolute(OUT)
	if OS.get_environment("PRANCHA") != "":
		var board: Node = load("res://tests/%s.gd" % (OS.get_environment("PROVA") if OS.get_environment("PROVA") != "" else "ambiente_prancha")).new()
		add_child(board)
		await board.call(OS.get_environment("QUAL") if OS.get_environment("QUAL") != "" else "run", OS.get_environment("PRANCHA"))
		get_tree().quit()
		return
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
		player.get_node("Camera2D").corta()
		for i in 12:
			world.npc_manager.refresh_now()
			await get_tree().process_frame
		for i in 60: await get_tree().process_frame
		if OS.get_environment("WALK") != "":
			# anda em linha reta (física de verdade) e diz onde parou
			var w := OS.get_environment("WALK").split(",")
			var v := Vector2(float(w[0]), float(w[1]))
			var p0 := player.global_position
			for i in int(w[2]):
				player.move_and_collide(v / 60.0)
				await get_tree().physics_frame
			print("walk ", n, " ", p0, " -> ", player.global_position)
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
		if OS.get_environment("FPS") != "":
			var t0 := Time.get_ticks_usec()
			var worst := 0.0
			for i in 240:
				await get_tree().process_frame
				worst = maxf(worst, Performance.get_monitor(Performance.TIME_PROCESS))
			print("shot fps ", n, " ", snappedf(240e6 / (Time.get_ticks_usec() - t0), 0.1), " pior quadro ms ", snappedf(worst * 1000.0, 0.1), " npcs ", world.npc_manager.npcs.size(), " nós ", Performance.get_monitor(Performance.OBJECT_NODE_COUNT))
	# INTERIOR="shop@brasa,house_cottage@brasa,...": entra na construção mais cheia do tipo e fotografa
	for alvo in OS.get_environment("INTERIOR").split(",", false):
		var tipo := alvo.split("@")
		var bs: Array = world.npc_manager.buildings.values().filter(func(b): return tipo[0] in [b.use, "%s_%s" % [b.use, b.kind]] and (tipo.size() < 2 or b.village == tipo[1]))
		bs.sort_custom(func(x, y): return x.residents.size() + x.workers.size() > y.residents.size() + y.workers.size())
		player.global_position = bs[0].door + Vector2(0, 14)
		await world.enter_building(bs[0].id)
		if OS.get_environment("PONTO") != "":        # ao lado de um ponto da sala (ex.: bed)
			player.global_position = world.interior.spot_pos(OS.get_environment("PONTO")) + Vector2(0, 24)
		for i in 20: await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(OUT + "sala_%s_%s%s.png" % [alvo.replace("@", "_"), OS.get_environment("HOUR"), OS.get_environment("PONTO")])
		print("shot ", alvo, " ", bs[0].id)
		await world.exit_building()
	get_tree().quit()
