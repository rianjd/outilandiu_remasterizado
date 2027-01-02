extends Node
# Fotos do mapa com "?" e "!".
# PROVA=mapa_marcas_prova PRANCHA=<pasta/> xvfb-run -a godot --path . --rendering-driver opengl3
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
	var mgr: NpcManager = w.npc_manager
	var q: QuestSystem = mgr.quests
	w.enemy_spawner.spawn_timer.stop()
	p.take_damage_filter = func(_d): return false
	w.day_night.freeze_hour = 10.0
	w.day_night.set_hour(10.0)
	p.collect_item(ItemConfig.ID.MAPA, 1)
	var mapa: WorldMap = get_tree().root.find_children("*", "CanvasLayer", true, false).filter(func(c): return c is WorldMap)[0]
	var c: Vector2 = mgr.villages["brasa"].center
	p.global_position = c
	await get_tree().create_timer(4.0).timeout
	for x in range(-2, 3):
		for y in range(-2, 3):
			mapa.reveal(c + Vector2(x, y) * 500.0)
	GameData.quests.clear()
	GameData.world_flags.erase("favores")
	Favores.dados().ritmo.ativos = 9      # a foto quer o favor aberto junto com os outros
	Favores.dados().ritmo.media_s = 1.0e12
	Favores.dados().ritmo.primeira_s = [1.0e12, 1.0e12]
	q.start("sombras_mina", null, "ouvir_brida", {"silent": true})     # ! em quem foi visto
	q.start("favor_lobo", null, "avisar", {"silent": true})
	q.state("favor_lobo").actors["dono"] = "brasa_villager_lia"
	# quem a segunda missão procura não foi visto: ! no círculo
	var longe := str(q.actor_id("favor_lobo", "dono"))
	await get_tree().create_timer(1.0).timeout
	var n = mgr.npcs.get(longe)
	if is_instance_valid(n):
		mgr.npcs.erase(longe)
		n.queue_free()
	await get_tree().process_frame
	mgr.paradeiro.vistos.erase(longe)
	# Tomé à vista (! certo) e Bruno com o favor (? certo), cada um no seu canto
	for e in [["brasa_tome", Vector2(-330, 60)], ["brasa_bruno", Vector2(330, -40)]]:
		var g := mgr.force_spawn(mgr.def_of(e[0]), c + e[1])
		g.stop_escort()
		g.position = c + e[1]
		g.visible = true
		g.inside = false
		g.talking = false
		g._lids.visible = false
	var t := Time.get_ticks_msec()
	mapa.toggle()
	print("abrir o mapa: ", Time.get_ticks_msec() - t, " ms; chamam: ", mgr.favores.quem_chama(), " sinais: ", mapa._sinais.map(func(s): return [s.m, s.qid, int(s.r), s.name]))
	var cheio := WorldMap.TILE_MAX / mapa._px(16.0) * mapa._zoom      # zoom máximo
	for foto in [["perto", cheio / 2.2], ["longe", cheio / 8.0]]:
		mapa._zoom = maxf(float(foto[1]), 1.0)
		mapa.center_on(c)
		for i in 20:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(out + str(foto[0]) + ".png")
	print("prova pronta")
