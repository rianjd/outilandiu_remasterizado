extends Node
# Benchmark do streaming de chunks: carrega o World, atravessa o mundo em
# diagonal numa velocidade fixa e mede memória, tempo de carga e tempo de quadro.
#
#   godot --headless --path . res://tests/StreamBench.tscn -- --saves-dir=<pasta>
#         [--world-dir=<pasta do mundo>] [--seconds=20] [--speed=600]
#   --legacy : mede o jeito antigo (cena do YATI com o mapa inteiro) para comparar
#   --game   : jogo de verdade (new_game, NPCs, bichos, física, 60 fps) com o jogador andando/correndo
#              por input a partir da sede: [--hour=12] [--walk=15] [--run=15] [--seed=1]
#              imprime mediana, p95, p99, pior, quadros >16,7/33 ms e os piores quadros (momento e trabalho)

var _args := {}

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		_args[kv[0]] = kv[1] if kv.size() > 1 else "1"
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(2)
		return
	if _args.has("game"):
		_game.call_deferred()
	elif _args.has("legacy"):
		_legacy.call_deferred()
	else:
		_run.call_deferred()

static func _mem_mb() -> float:
	return Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0

func _legacy() -> void:
	var m0 := _mem_mb()
	var t0 := Time.get_ticks_usec()
	var map: Node2D = (load("res://images/TilesetGrass/map1.tmj") as PackedScene).instantiate()
	add_child(map)
	await get_tree().process_frame
	var dt := (Time.get_ticks_usec() - t0) / 1000.0
	print("BENCH legacy: carga %.0f ms, memória +%.1f MB (estática total %.1f MB), nós %d" % [
		dt, _mem_mb() - m0, _mem_mb(), Performance.get_monitor(Performance.OBJECT_NODE_COUNT)])
	get_tree().quit()

func _run() -> void:
	var m0 := _mem_mb()
	var t0 := Time.get_ticks_usec()
	var world: Node2D = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(world)
	var load_ms := (Time.get_ticks_usec() - t0) / 1000.0
	await get_tree().process_frame
	var streamer: ChunkStreamer = world.streamer
	var player: Node2D = world.player
	var size := Vector2(streamer.world_size_px())
	print("BENCH mundo %dx%d tiles (%d chunks), carga inicial %.0f ms, memória +%.1f MB, nós %d, %s" % [
		streamer.data.size_tiles.x, streamer.data.size_tiles.y,
		streamer.data.chunks.x * streamer.data.chunks.y, load_ms, _mem_mb() - m0,
		Performance.get_monitor(Performance.OBJECT_NODE_COUNT), streamer.stats()])

	# atravessa o mundo (sem física do player, só a posição)
	player.set_physics_process(false)
	var seconds := float(_args.get("seconds", "20"))
	var speed := float(_args.get("speed", "600"))
	var start := Vector2(600, 600)
	var dir := (size - start * 2.0).normalized()
	player.global_position = start
	await get_tree().process_frame
	var frames := PackedFloat32Array()
	var mem_max := 0.0
	var nodes_max := 0
	var chunks_max := 0
	var elapsed := 0.0
	var last := Time.get_ticks_usec()
	var loaded0 := streamer.stat_loaded_total
	while elapsed < seconds:
		var dt := 1.0 / 60.0                      # passo fixo: mesma distância em qualquer máquina
		player.global_position += dir * speed * dt
		await get_tree().process_frame
		var now := Time.get_ticks_usec()
		frames.append((now - last) / 1000.0)
		last = now
		elapsed += dt
		mem_max = maxf(mem_max, _mem_mb())
		nodes_max = maxi(nodes_max, int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)))
		chunks_max = maxi(chunks_max, streamer.stats().chunks)
	var sorted := frames.duplicate()
	sorted.sort()
	var avg := 0.0
	for f in frames:
		avg += f
	avg /= maxf(frames.size(), 1)
	var p99: float = sorted[int(sorted.size() * 0.99)] if sorted.size() > 0 else 0.0
	var st := streamer.stats()
	print("BENCH travessia %.0f px a %.0f px/s: %d quadros, quadro médio %.2f ms, p99 %.2f ms, máx %.2f ms" % [
		seconds * speed, speed, frames.size(), avg, p99, sorted[-1] if sorted.size() > 0 else 0.0])
	print("BENCH chunks carregados na travessia %d, simultâneos máx %d, aplicar chunk médio %.2f ms / máx %.2f ms" % [
		streamer.stat_loaded_total - loaded0, chunks_max, st.apply_ms_avg, st.apply_ms_max])
	print("BENCH memória estática máx %.1f MB (final %.1f MB), nós máx %d, pool camadas %d" % [
		mem_max, _mem_mb(), nodes_max, st.pool_layers])
	get_tree().quit()

# ─── --game: quadro a quadro no jogo inteiro ─────────────────────────────────

func _game() -> void:
	seed(int(_args.get("seed", "1")))
	Engine.max_fps = 60
	GameData.new_game(1, "Bench", "dude")
	var world: Node2D = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(world)
	var player: Player = world.player
	await world.loading_complete
	world.day_night.set_hour(float(_args.get("hour", "12")))
	for i in 30:
		await get_tree().process_frame
	if _args.has("census"):
		_census(world)
	var walk := float(_args.get("walk", "15"))
	var run := float(_args.get("run", "15"))
	var frames := PackedFloat32Array()
	var work := PackedFloat32Array()
	var worst: Array = []            # [ms, t, trabalho ms, ignorado]
	var heading := Vector2.RIGHT
	var elapsed := 0.0
	var last := Time.get_ticks_usec()
	var probe := player.global_position
	var probe_t := 0.0
	var travelled := 0.0
	while elapsed < walk + run:
		_press(heading)
		if elapsed >= walk and not player.run_toggled and elapsed < walk + 0.1:
			player.run_toggled = true
		await get_tree().process_frame
		var now := Time.get_ticks_usec()
		var ms := (now - last) / 1000.0
		last = now
		elapsed += ms / 1000.0
		probe_t += ms / 1000.0
		var w := (Performance.get_monitor(Performance.TIME_PROCESS) + Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)) * 1000.0
		frames.append(ms)
		work.append(w)
		var p := ""
		if worst.size() < 12 or ms > worst[-1][0]:
			worst.append([ms, elapsed, w, p])
			worst.sort_custom(func(a, b): return a[0] > b[0])
			worst.resize(mini(worst.size(), 12))
		if probe_t >= 1.0:                       # parou numa parede/árvore: vira 60 graus
			var moved := player.global_position.distance_to(probe)
			travelled += moved
			if moved < 20.0:
				heading = heading.rotated(deg_to_rad(60.0))
			probe = player.global_position
			probe_t = 0.0
	_press(Vector2.ZERO)
	var s := frames.duplicate()
	s.sort()
	var n := s.size()
	var over16 := 0
	var over33 := 0
	for f in frames:
		if f > 16.7 + 1.0: over16 += 1       # 1 ms de folga: o 60 Hz do sono oscila
		if f > 33.4: over33 += 1
	var ws := work.duplicate()
	ws.sort()
	print("GAME hora %s, %d quadros, andou %.0f px | quadro mediana %.2f p95 %.2f p99 %.2f pior %.2f ms | >16,7: %d  >33: %d | trabalho mediana %.2f p99 %.2f pior %.2f" % [
		_args.get("hour", "12"), n, travelled, s[n / 2], s[int(n * 0.95)], s[int(n * 0.99)], s[-1], over16, over33,
		ws[n / 2], ws[int(n * 0.99)], ws[-1]])
	for w in worst:
		print("GAME   pior %6.1f ms em %5.1f s (trabalho %5.1f)  %s" % [w[0], w[1], w[2], w[3]])
	var ts := Time.get_ticks_usec()
	SaveManager.save_game(player)
	print("GAME gravar o save: %.1f ms" % ((Time.get_ticks_usec() - ts) / 1000.0))
	get_tree().quit()

static func _press(dir: Vector2) -> void:
	for a in [["move_right", dir.x > 0.3], ["move_left", dir.x < -0.3], ["move_down", dir.y > 0.3], ["move_up", dir.y < -0.3]]:
		if a[1]:
			Input.action_press(a[0])
		else:
			Input.action_release(a[0])

# Quem processa a cada quadro: nós por script
func _census(root: Node) -> void:
	var c := {}
	var stack := [root]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		stack.append_array(n.get_children())
		var sc = n.get_script()
		var key: String = (sc.resource_path.get_file() if sc else n.get_class())
		var e: Array = c.get_or_add(key, [0, 0, 0])
		e[0] += 1
		if n.is_processing(): e[1] += 1
		if n.is_physics_processing(): e[2] += 1
	var rows := []
	for k in c:
		if c[k][1] + c[k][2] > 0:
			rows.append([k, c[k]])
	rows.sort_custom(func(a, b): return a[1][1] + a[1][2] > b[1][1] + b[1][2])
	for r in rows.slice(0, 25):
		print("CENSO %-28s nós %4d  process %4d  physics %4d" % [r[0], r[1][0], r[1][1], r[1][2]])
