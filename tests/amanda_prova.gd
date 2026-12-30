extends Node
# Fotos da casa da Amanda no jogo: PROVA=amanda_prova PRANCHA=<pasta/> … tests/_Shots.tscn
func run(out: String) -> void:
	await get_tree().process_frame
	if SaveManager.has_save(0):          # save copiado para a pasta: a Amanda aparece se a missão estiver nela
		SaveManager.load_game(0)
	var w: Node2D = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(w)
	for i in 5: await get_tree().process_frame
	var p: Player = w.get_node("Player")
	while not w.npc_manager.loaded:
		await get_tree().process_frame
	var c := Vector2(26590, 20750)
	p.global_position = c + Vector2(70, 34)
	var cam: Camera2D = p.get_node("Camera2D")
	if w.npc_manager.def_of("visit_amanda") != null:
		w.day_night.set_hour(12.0)
		p.global_position = c + Vector2(110, 176)
		cam.corta()
		for i in 240: await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(out + "ela.png")
	for h in [12.0, 22.0]:
		w.day_night.set_hour(h)
		cam.zoom = Vector2(0.86, 0.86)
		cam.corta()
		for i in 90: await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(out + "casa_%d.png" % h)
	for q in [Vector2(0, -20), Vector2(262, 0), Vector2(-100, 80), Vector2(146, 45), Vector2(-24, 14), Vector2(10, 262), Vector2(350, 120)]:
		print("pisa ", q, " ", w.is_walkable(c + q))
