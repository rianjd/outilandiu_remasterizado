extends Node
# Save de uma versão antiga do mapa abre no mesmo lugar da mesma cidade.
# Copie os saves para a pasta de teste antes: cada slot_N.json dela é aberto aqui.
#   godot --headless --path . res://tests/SaveAntigo.tscn -- --saves-dir=<pasta>

func _check(what: String, ok: bool, info = "") -> void:
	print("[OK]   " if ok else "[FAIL] ", what, "  ", info)

func _ready() -> void:
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		get_tree().quit(2); return
	_run.call_deferred()

func _run() -> void:
	var tried := 0
	for slot in 10:
		var raw: Dictionary = SaveManager.read_slot(slot)
		if raw.is_empty() or int(raw.get("map_version", 1)) == WorldMove.version():
			continue
		tried += 1
		await _open(slot, raw)
	_check("achou saves antigos para abrir", tried > 0, tried)
	print("FIM DO TESTE")
	get_tree().quit()

func _open(slot: int, raw: Dictionary) -> void:
	var from := int(raw.get("map_version", 1))
	var old := Vector2(raw.position.x, raw.position.y)
	var places: Dictionary = GameData.world_manifest().moved[str(from)].places
	var near := ""
	for id in places:
		if near == "" or old.distance_to(Vector2(places[id][0], places[id][1])) < old.distance_to(Vector2(places[near][0], places[near][1])):
			near = id
	var m: Array = places[near]
	SaveManager.load_game(slot)
	var world: Node2D = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(world)
	while not world.is_loading_complete():
		await get_tree().process_frame
	var player: Player = world.get_node("Player")
	var was := old - Vector2(m[0], m[1])
	var now := player.global_position - Vector2(m[2], m[3])
	_check("slot %d: mesmo ponto de %s" % [slot, near], was.distance_to(now) < 17 * 16.0, "antes %s agora %s (andou %.0f px até chão livre)" % [was.round(), now.round(), was.distance_to(now)])
	_check("slot %d: chão livre" % slot, world.is_walkable(player.global_position), player.global_position)
	var here := WorldMemory.place_at(player.global_position)
	_check("slot %d: o jogo diz que o lugar é o mesmo" % slot, here.id == near or was.length() > 1200.0, here)
	_check("slot %d: roças plantadas" % slot, GameData.farm_plots.size() == raw.get("farm_plots", {}).size(), [raw.get("farm_plots", {}).size(), GameData.farm_plots.size()])
	var plots := FarmPlot._plot_set()
	_check("slot %d: cada roça num canteiro que existe" % slot, GameData.farm_plots.keys().all(func(k): return plots.has(Vector2i(int(k.get_slice(",", 0)), int(k.get_slice(",", 1))))))
	var inside := func(p) -> bool: return Rect2(Vector2.ZERO, world.streamer.world_size_px()).has_point(p)
	var logs: Array = GameData.world_log.filter(func(e): return e.get("pos") is Array)
	var dry := func(p) -> bool: return world.streamer.data.water_depth(p) > -16.0
	# o que aconteceu dentro de construção (fora do mapa, coordenada negativa) não anda
	var valid := func(e) -> bool: return e.pos[0] < 0 or (inside.call(Vector2(e.pos[0], e.pos[1])) and dry.call(Vector2(e.pos[0], e.pos[1])))
	var rooms := func(l: Array) -> Array: return l.filter(func(e): return e.get("pos") is Array and e.pos[0] < 0).map(func(e): return Vector2(e.pos[0], e.pos[1]))
	_check("slot %d: memória de dentro das construções não anda" % slot, rooms.call(logs) == rooms.call(raw.world_log), rooms.call(logs).size())
	_check("slot %d: memória do mundo convertida" % slot, logs.all(valid), logs.size())
	_check("slot %d: missões e nível intactos" % slot, GameData.quests.size() == raw.get("quests", {}).size() and GameData.player_level == int(raw.level), [GameData.quests.keys(), GameData.player_level])
	SaveManager.save_game(player)
	var again: Dictionary = SaveManager.read_slot(slot)
	_check("slot %d: salva de novo já na versão nova" % slot, int(again.map_version) == WorldMove.version()
		and Vector2(again.position.x, again.position.y).distance_to(player.global_position) < 2.0)
	SaveManager.write_slot(slot, raw)
	get_tree().paused = false
	world.queue_free()
	for i in 5: await get_tree().process_frame
