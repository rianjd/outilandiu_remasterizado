extends Node
# Screenshots e custo dos efeitos de ambiente (AmbientFx). Rodar com saves isolados:
#   xvfb-run -a -s "-screen 0 900x700x24" godot --path . --rendering-driver opengl3 \
#     res://tests/Ambient.tscn -- --saves-dir=/tmp/x --out=/tmp/x/shots
# Opções: --spot=x,y (pixel do mundo)  --frames=N (quadros para medir)

var out := "/tmp/claude-1000/agents/ambient/shots/"
var spot := Vector2(860, 950)
var frames := 120

func _ready() -> void:
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(2)
		return
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out = a.substr(6).trim_suffix("/") + "/"
		elif a.begins_with("--spot="):
			var p := a.substr(7).split(",")
			spot = Vector2(float(p[0]), float(p[1]))
		elif a.begins_with("--frames="): frames = int(a.substr(9))
	DirAccess.make_dir_recursive_absolute(out)
	get_tree().create_timer(240.0).timeout.connect(func(): print("TIMEOUT"); get_tree().quit(1))
	_run.call_deferred()

func shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(out + name + ".png")
	print("shot ", name)

func measure(label: String) -> float:
	await get_tree().process_frame
	var t0 := Time.get_ticks_usec()
	for i in frames:
		await RenderingServer.frame_post_draw
	var ms := (Time.get_ticks_usec() - t0) / 1000.0 / frames
	print("FRAME %s: %.2f ms" % [label, ms])
	return ms

func _run() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var world: Node2D = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(world)
	for i in 10:
		await get_tree().process_frame
	var player: Node2D = world.get_node("Player")
	player.global_position = spot
	player.process_mode = Node.PROCESS_MODE_DISABLED
	world.get_node("EnemySpawner").process_mode = Node.PROCESS_MODE_DISABLED
	for e in get_tree().get_nodes_in_group("enemies"):
		e.queue_free()
	var dn = world.get_node("DayNightCycle")
	if dn.has_method("set_hour"):
		dn.set_hour(12.0)
	var cam: Camera2D = player.get_node("Camera2D")
	cam.position_smoothing_enabled = false
	cam.reset_smoothing()
	for i in 10:
		await get_tree().process_frame
	print("ambient enabled: ", AmbientFx.enabled)
	for i in 6:
		await shot("ambient_%d" % i)
		await get_tree().create_timer(0.35).timeout
	var on_ms := await measure("com efeitos")
	var leaves: Node = player.get_node_or_null("AmbientLeaves")
	if leaves:
		leaves.visible = false
		await measure("sem folhas")
		leaves.visible = true
	for t in get_tree().get_nodes_in_group("trees"):
		AmbientFx.remove_from_sprite(t.sprite)
	await measure("sem vento nas árvores cortáveis")
	AmbientFx.set_enabled(false)
	await get_tree().process_frame
	await shot("ambient_off")
	var off_ms := await measure("sem efeitos")
	AmbientFx.set_enabled(true)
	print("CUSTO: %.2f ms/quadro (%.2f com, %.2f sem)" % [on_ms - off_ms, on_ms, off_ms])
	print("FIM DO TESTE")
	get_tree().quit(0)
