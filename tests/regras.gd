extends Node
# Roda sozinho um arquivo de regras (padrão: povos_vida), sem o resto do smoke. Menos de 1 minuto.
#   ARQ=povos_regras SO=pechinchar godot ... res://tests/Regras.tscn -- --saves-dir=<pasta>

func _enter_tree() -> void:
	QuestDB.reload_all(true)

func _ready() -> void:
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(2)
		return
	_run.call_deferred()

func _check(label: String, ok, extra = "") -> void:
	print(("[OK]   " if bool(ok) else "[FAIL] ") + label + ("  " + str(extra) if str(extra) != "" else ""))

func _run() -> void:
	var world: Node2D = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(world)
	var mgr: NpcManager = world.npc_manager
	while not mgr.loaded or not mgr.ready_for_game:
		await get_tree().process_frame
	for n in [mgr, world.get_node("WorldDirector"), world.get_node("EnemySpawner")]:
		n.process_mode = Node.PROCESS_MODE_DISABLED
	var arq := OS.get_environment("ARQ")
	load("res://tests/%s.gd" % (arq if arq != "" else "povos_vida")).new(_check, mgr).roda()
	print("REGRAS FIM")
	get_tree().quit()
