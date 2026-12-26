extends Node
# Teste visual do ciclo dia/noite: força horas do dia em dois lugares com luzes
# e salva screenshots; mede o custo das luzes. Rodar SEMPRE com saves isolados:
#   xvfb-run -a -s "-screen 0 900x700x24" godot --path . --rendering-driver opengl3 \
#     res://tests/DayNight.tscn -- --saves-dir=/tmp/test_saves [--out=/pasta/] [--quick]

var OUT := "/tmp/claude-1000/agents/daynight/shots/"

func _ready() -> void:
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		push_error("Rode com -- --saves-dir=<pasta>: o teste não pode tocar nos saves reais")
		get_tree().quit(2)
		return
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			OUT = a.substr(6)
	DirAccess.make_dir_recursive_absolute(OUT)
	get_tree().create_timer(200.0).timeout.connect(func(): print("TIMEOUT"); get_tree().quit(1))
	_run.call_deferred()

func shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(OUT + name + ".png")
	print("shot ", name)

func frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame

func _fps(seconds: float) -> float:
	var t0 := Time.get_ticks_usec()
	var f0 := Engine.get_frames_drawn()
	while Time.get_ticks_usec() - t0 < seconds * 1e6:
		await get_tree().process_frame
	return (Engine.get_frames_drawn() - f0) / ((Time.get_ticks_usec() - t0) / 1e6)

func _run() -> void:
	if "--additive" in OS.get_cmdline_user_args():
		preload("res://scenes/world/NightLights.gd").use_point_lights = false
		OUT += "add_"
	var world: Node2D = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(world)
	await frames(5)
	var player: Node2D = world.get_node("Player")
	var dn = world.get_node("DayNightCycle")
	var lights = dn.lights
	player.set_physics_process(false)
	player.set_process(false)
	for e in get_tree().get_nodes_in_group("enemies"):
		e.queue_free()
	print("fontes de luz: ", lights.source_count())

	var quick := "--quick" in OS.get_cmdline_user_args()
	var spots := {"vila": Vector2(13, 17) * 16, "neve": Vector2(484, 112) * 16}
	var hours := [12.0, 17.6, 18.5, 19.3, 22.0, 3.0, 5.6, 6.3] if not quick else [12.0, 22.0]
	for spot in spots:
		player.global_position = spots[spot]
		var cam := player.get_node("Camera2D") as Camera2D
		player.get_node("Camera2D").corta()
		await frames(3)
		for h in hours:
			dn.set_hour(h)
			await frames(4)
			await shot("%s_%05.2fh" % [spot, h])
		print(spot, " luzes ativas: ", lights.active_count())

	# custo: noite com luzes x noite sem luzes (fator 0 só nas luzes)
	player.global_position = spots["neve"]
	dn.set_hour(22.0)
	await frames(10)
	var with_l := await _fps(3.0)
	dn.set_process(false)
	lights.factor = 0.0
	await frames(5)
	var no_l := await _fps(3.0)
	dn.set_process(true)
	print("FPS noite com luzes (%d ativas): %.1f | sem luzes: %.1f" % [lights.active_count(), with_l, no_l])
	print("FIM DO TESTE")
	get_tree().quit(0)
