extends Node
# Quem mora e trabalha onde (para tools/gen_familias.py; dois destes arquivos mostram o que mudou) e quanto custa a gente do mundo:
# tempo de carga e de quadro na capital ao meio-dia.
#   ARQ=<arquivo json> ... res://tests/Gente.tscn -- --saves-dir=<pasta>

const QUADROS := 900

func _ready() -> void:
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(2)
		return
	_run.call_deferred()

func _run() -> void:
	seed(1)
	var world: Node2D = load("res://scenes/world/World.tscn").instantiate()
	var t0 := Time.get_ticks_msec()
	get_tree().root.add_child.call_deferred(world)
	await get_tree().process_frame
	await get_tree().process_frame
	var mgr: NpcManager = world.npc_manager
	while not mgr.loaded:
		await get_tree().process_frame
	var carga := Time.get_ticks_msec() - t0
	var gente := []
	for vid in mgr.villages:
		for d in mgr.villages[vid].npcs:
			gente.append({"id": d.id, "nome": d.display_name, "vila": vid, "casa": d.building, "vagas": int(mgr.buildings.get(d.building, {}).get("cap", 0)),
				"especie": d.species, "sexo": d.sex, "idade": d.age, "oficio": d.role, "lacos": d.bonds,
				"trabalho": d.work_building, "pontos": d.places})
	var f := FileAccess.open(OS.get_environment("ARQ"), FileAccess.WRITE)
	f.store_string(JSON.stringify(gente))
	f.close()
	var player: Player = world.get_node("Player")
	player.max_health = 1e6
	player.health = 1e6
	world.day_night.set_hour(12.5)
	player.global_position = mgr.villages.tharion.center
	for i in 240:
		await get_tree().process_frame
	var soma := 0.0
	var pior := 0.0
	for i in QUADROS:
		await get_tree().process_frame
		var ms := (Performance.get_monitor(Performance.TIME_PROCESS) + Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)) * 1000.0
		soma += ms
		pior = maxf(pior, ms)
	print("GENTE %d NPCs, carga %d ms, capital: %d NPCs vivos na cena, quadro %.2f ms (pior %.1f)" % [gente.size(), carga, mgr.npcs.size(), soma / QUADROS, pior])
	get_tree().quit(0)
