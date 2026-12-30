extends Node
# Foto da carroça no jogo, quatro quadros (esperando em Brasa, de lado, para cima, para baixo):
# PROVA=carroca_prova PRANCHA=<pasta/> … tests/_Shots.tscn
func run(out: String) -> void:
	await get_tree().process_frame
	var w: Node2D = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(w)
	var mgr: NpcManager = w.npc_manager
	while not mgr.loaded:
		await get_tree().process_frame
	var p: Player = w.get_node("Player")
	w.enemy_spawner.spawn_timer.stop()
	var cam: Camera2D = p.get_node("Camera2D")
	var cart := mgr.carroca
	var at := Carroca.parada("brasa")
	w.day_night.freeze_hour = 12.0
	p.global_position = at + Vector2(-80, 30)
	w.streamer.update_now()
	cart.agora()                      # põe o relógio nas 17h
	w.day_night.freeze_hour = 17.2
	var fotos: Array[Image] = []
	var foto := func() -> void:
		cam.corta()
		for i in 12: await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var im := get_viewport().get_texture().get_image()
		# em volta da carroça, onde quer que a câmera esteja
		var no_ecra := get_viewport().get_canvas_transform() * (cart.global_position + Vector2(0, -32))
		var lado := im.get_width() / get_viewport().get_visible_rect().size.x
		var canto := Vector2i(no_ecra * lado) - Vector2i(230, 180)
		fotos.append(im.get_region(Rect2i(canto.clamp(Vector2i.ZERO, im.get_size() - Vector2i(460, 360)), Vector2i(460, 360))))
	cam.zoom = Vector2(2.6, 2.6)
	for i in 60: await get_tree().process_frame
	await foto.call()
	var n = mgr.npcs.get(Carroca.guardado().quem.id)
	if n:
		mgr.run_topic(n, "carroca_ape")
	for i in 30: await get_tree().process_frame
	# na estrada: uma foto por direção, num trecho reto de cada uma
	var rota := Carroca.rota("brasa", str(Carroca.dados().capital))
	for alvo in ["lado", "cima", "baixo"]:
		# o trecho mais reto naquele eixo; anda no sentido que der a direção pedida
		var onde := 12
		var melhor := -1.0
		var avante := true
		for i in range(12, rota.size() - 12):
			var v: Vector2 = rota[i + 10] - rota[i]
			var reto := (absf(v.x) - absf(v.y)) * (1.0 if alvo == "lado" else -1.0)
			if reto > melhor:
				melhor = reto
				onde = i
				avante = v.x > 0.0 if alvo == "lado" else (v.y < 0.0) == (alvo == "cima")
		cart.global_position = rota[onde if avante else onde + 10]
		cart._fila = rota.slice(onde + 1) if avante else rota.slice(0, onde + 10)
		if not avante:
			cart._fila.reverse()
		cart.dir = alvo
		p.global_position = cart.global_position + Vector2(-80, 30)
		w.streamer.update_now()
		for i in 40:
			p.global_position = cart.global_position + Vector2(-80, 30)
			await get_tree().process_frame
		if alvo != "lado":
			cart._balao.hide_now()
		print(alvo, " ", cart.dir, " andou ", cart.andou)
		await foto.call()
	var tam: Vector2i = fotos[0].get_size()
	var folha := Image.create(tam.x * 2, tam.y * 2, false, fotos[0].get_format())
	for i in fotos.size():
		folha.blit_rect(fotos[i], Rect2i(Vector2i.ZERO, tam), Vector2i(i % 2, i / 2) * tam)
	folha.save_png(out + "no_jogo.png")
	print("foto ", folha.get_size())
	cart.interact(p)                  # a telinha de subir
	for i in 6: await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(out + "tela.png")
