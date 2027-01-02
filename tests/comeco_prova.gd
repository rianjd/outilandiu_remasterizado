extends Node
# Fotos dos começos no jogo: água e cesto (Brasa), barco (Maré), mudas e laço (Brisa),
# o corvo na janela e no ombro (Ravendell).
# PROVA=comeco_prova PRANCHA=<pasta/> xvfb-run -a godot --path . --rendering-driver opengl3
#   res://tests/_Shots.tscn -- --saves-dir=<pasta nova>

func run(out: String) -> void:
	DirAccess.make_dir_recursive_absolute(out)
	await get_tree().process_frame
	GameData.new_game(0, "Teste", "human", "brasa")
	var w: Node2D = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(w)
	while not w.npc_manager.loaded:
		await get_tree().process_frame
	var p: Player = w.get_node("Player")
	w.enemy_spawner.spawn_timer.stop()
	p.take_damage_filter = func(_d): return false
	w.day_night.freeze_hour = 19.0
	w.day_night.set_hour(19.0)
	var q: Node = w.npc_manager.quests
	var lugar := func(n): return q.place_pos("comeco_brasa", QuestDB.get_quest("comeco_brasa").places[n])
	var cam: Camera2D = p.get_node("Camera2D")
	for foto in [["agua", lugar.call("corrego") + Vector2(50, 20), lugar.call("corrego") + Vector2(40, -50), 2.0],
			["cesto", lugar.call("parada") + Vector2(60, 20), lugar.call("parada"), 2.5]]:
		p.global_position = foto[1]
		await get_tree().create_timer(5.0).timeout
		if foto[0] == "agua":
			get_tree().call_group("fenomenos", "toca", "rego_tarde")
			await get_tree().create_timer(3.5).timeout
		else:       # a carroça parada ali, como na hora dela
			await get_tree().create_timer(2.0).timeout
		cam.zoom = Vector2.ONE * float(foto[3])
		cam.set_physics_process(false)
		cam.global_position = foto[2]
		cam.reset_physics_interpolation()
		for i in 10:
			await get_tree().process_frame
		for cl in get_tree().root.find_children("*", "CanvasLayer", true, false):
			cl.visible = false
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(out + foto[0] + ".png")
	# Maré e Brisa: a missão começa ali mesmo, ao chegar
	for foto in [["mare_barco", "comeco_mare", "ribeirino", "mare", "remos", "barco", Vector2(36, -6), 2.5],
			["mare_remo", "comeco_mare", "ribeirino", "mare", "remos", "parede", Vector2(0, -20), 3.0],
			["brisa_mudas", "comeco_brisa", "verdanos", "brisa", "mudas", "mudas", Vector2(70, -30), 2.0],
			["brisa_laco", "comeco_brisa", "verdanos", "brisa", "mudas", "laco_vazio", Vector2(-40, -55), 2.5],
			["brisa_encosta", "comeco_brisa", "verdanos", "brisa", "mudas", "encosta", Vector2(0, -10), 2.5]]:
		if GameData.player_village != foto[3]:
			GameData.new_game(0, "Teste", foto[2], foto[3])
			for x in get_tree().get_nodes_in_group("pontos_de_missao"):
				x.free()
			q._interacts.clear()
		w.day_night.freeze_hour = 12.0
		w.day_night.set_hour(12.0)
		var em := func(n): return q.place_pos(foto[1], QuestDB.get_quest(foto[1]).places[n])
		p.global_position = em.call(foto[4])
		await get_tree().create_timer(3.0).timeout
		p.global_position = em.call(foto[5]) + Vector2(50, 40)
		await get_tree().create_timer(5.0).timeout
		cam.zoom = Vector2.ONE * float(foto[7])
		cam.set_physics_process(false)
		cam.global_position = em.call(foto[5]) + foto[6]
		cam.reset_physics_interpolation()
		for i in 10:
			await get_tree().process_frame
		for cl in get_tree().root.find_children("*", "CanvasLayer", true, false):
			cl.visible = false
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(out + foto[0] + ".png")
	# Ravendell: o corvo na janela de noite e no ombro do Fosco de dia
	GameData.new_game(0, "Teste", "cinzento", "ravendell")
	for x in get_tree().get_nodes_in_group("pontos_de_missao"):
		x.free()
	q._interacts.clear()
	var em := func(n): return q.place_pos("comeco_ravendell", QuestDB.get_quest("comeco_ravendell").places[n])
	w.day_night.freeze_hour = 12.0
	w.day_night.set_hour(12.0)
	p.global_position = em.call("praca")
	await get_tree().create_timer(3.0).timeout
	for foto in [["ravendell_janela", 21.0, "janela", Vector2(36, 24), Vector2(-4, -50), 3.0],
			["ravendell_ombro", 12.0, "capital", Vector2(-10, 40), Vector2.ZERO, 4.0]]:
		w.day_night.freeze_hour = foto[1]
		w.day_night.set_hour(foto[1])
		cam.set_physics_process(true)
		p.global_position = em.call(foto[2]) + foto[3]
		await get_tree().create_timer(12.0).timeout
		var onde: Vector2 = em.call(foto[2]) + foto[4]
		var fosco = w.npc_manager.npcs.get("tharion_guard_0041_gris")
		if foto[0] == "ravendell_ombro" and is_instance_valid(fosco):
			onde = fosco.global_position + Vector2(0, -14)
		cam.zoom = Vector2.ONE * float(foto[5])
		cam.set_physics_process(false)
		cam.global_position = onde
		cam.reset_physics_interpolation()
		for i in 10:
			await get_tree().process_frame
		for cl in get_tree().root.find_children("*", "CanvasLayer", true, false):
			cl.visible = false
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(out + foto[0] + ".png")
	print("prova pronta")
