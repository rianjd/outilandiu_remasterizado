extends Node
# Custo do piso das cidades na placa de vídeo: praça cheia, com e sem o piso (PROVA=piso)
func run(_places: String) -> void:
	await get_tree().process_frame
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var world: Node2D = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(world)
	while not world.is_loading_complete():
		await get_tree().process_frame
	var vp := get_tree().root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(vp, true)
	var mat: ShaderMaterial = world.streamer.ground_material
	for id in ["areal", "limoeiro", "mare", "tharion"]:
		var c: Array = world.streamer.data.manifest.villages[id].center
		world.get_node("Player").global_position = Vector2(c[0], c[1] + 60)
		world.streamer.update_now()
		for i in 200: await get_tree().process_frame
		var mode: int = mat.get_shader_parameter("town_mode")
		var out := {}
		for m in [mode, 0, mode, 0]:
			mat.set_shader_parameter("town_mode", m)
			for i in 30: await get_tree().process_frame
			var sum := 0.0
			for i in 200:
				await get_tree().process_frame
				sum += RenderingServer.viewport_get_measured_render_time_gpu(vp)
			out[m] = out.get(m, 0.0) + sum / 400.0
		mat.set_shader_parameter("town_mode", mode)
		print("piso ", id, " gpu ms com ", snappedf(out[mode], 0.01), " sem ", snappedf(out[0], 0.01), " carregada ", world.streamer.town_floor.current)
