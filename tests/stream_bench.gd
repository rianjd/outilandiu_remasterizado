extends Node
# Benchmark do streaming de chunks: carrega o World, atravessa o mundo em
# diagonal numa velocidade fixa e mede memória, tempo de carga e tempo de quadro.
#
#   godot --headless --path . res://tests/StreamBench.tscn -- --saves-dir=<pasta>
#         [--world-dir=<pasta do mundo>] [--seconds=20] [--speed=600]
#   --legacy : mede o jeito antigo (cena do YATI com o mapa inteiro) para comparar

var _args := {}

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		_args[kv[0]] = kv[1] if kv.size() > 1 else "1"
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(2)
		return
	if _args.has("legacy"):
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
