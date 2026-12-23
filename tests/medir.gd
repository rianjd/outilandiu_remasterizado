extends Node
# Mede o custo do mundo: tempo de carga, memória (processo, nós, vídeo) e quadro
# parado e correndo. Roda pelo _shots: PRANCHA="nome,x,y;..." PRANCHA_GD=res://tests/medir.gd
func _rss() -> float:         # /proc tem tamanho 0 para o FileAccess: lê pelo cat
	var out := []
	OS.execute("cat", ["/proc/%d/status" % OS.get_process_id()], out)
	for l in str(out[0]).split("\n"):
		if l.begins_with("VmRSS"):
			return float(l.get_slice(":", 1).strip_edges().get_slice(" ", 0)) / 1024.0
	return 0.0

func _counts(world) -> Dictionary:
	var st: Dictionary = world.streamer.stats()
	return {"chunks": st.loaded_total, "aplicar_ms": snappedf(st.apply_ms_max, 0.1), "fila": st.queued, "folhas": SpriteLibrary._cache.size(),
		"npcs": world.npc_manager.npcs.size(), "inimigos": get_tree().get_nodes_in_group("enemies").size(), "nos": get_tree().get_node_count(),
		"texturas": Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0}

func run(places: String) -> void:
	await get_tree().process_frame
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var r0 := _rss()
	var t0 := Time.get_ticks_msec()
	var d := WorldData.open(GameData.world_dir())
	print("medir dados do mundo ms ", Time.get_ticks_msec() - t0, " MB ", snappedf(_rss() - r0, 1))
	d = null
	t0 = Time.get_ticks_msec()
	var world: Node2D = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(world)
	while not world.is_loading_complete():
		await get_tree().process_frame
	print("medir carga ms ", Time.get_ticks_msec() - t0)
	var player: Player = world.get_node("Player")
	var spots := {"nascimento": player.global_position}
	for s in places.split(";", false):
		var p := s.split(",")
		spots[p[0]] = Vector2(float(p[1]), float(p[2]))
	for n in spots:
		player.global_position = spots[n]
		world.streamer.update_now()
		for i in 180: await get_tree().process_frame
		for run in [false, true]:
			var worst := 0.0
			var t := Time.get_ticks_usec()
			var last := t
			var was := _counts(world)
			for i in 400:
				if run:
					player.global_position += Vector2(120.0, 0) * get_process_delta_time()
				await get_tree().process_frame
				var now := Time.get_ticks_usec()
				var ms := (now - last) / 1000.0
				worst = maxf(worst, ms)
				if ms > 40.0:          # travou: o que nasceu ou carregou neste quadro
					print("medir travou ", snappedf(ms, 1), " ms, quadro ", i, " | antes ", was, " | agora ", _counts(world))
				was = _counts(world)
				last = now
			print("medir ", n, " correndo " if run else " parado ", "quadro ms ", snappedf((last - t) / 400000.0, 0.01), " pior ", snappedf(worst, 0.1))
	print("medir memória MB processo ", snappedf(_rss(), 1), " godot ", snappedf(OS.get_static_memory_usage() / 1048576.0, 1),
		" vídeo ", snappedf(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0, 1),
		" texturas ", snappedf(Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0, 1))
