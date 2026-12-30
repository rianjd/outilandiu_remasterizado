extends Node
# Fotos da mina do lago no jogo (entrada, interior com a volta grande e a rainha vestida):
# PROVA=mina_lago_prova PRANCHA=<pasta/> xvfb-run godot --path . res://tests/_Shots.tscn -- --saves-dir=<pasta nova>

var w: Node2D
var p: Player
var out := ""

func _quadros(n: int) -> void:
	for i in n:
		await get_tree().process_frame

func _foto(nome: String, zoom: float, desvio := Vector2.ZERO) -> void:
	var cam: Camera2D = p.get_node("Camera2D")
	cam.zoom = Vector2.ONE * zoom
	cam.offset = desvio
	cam.corta()
	await _quadros(20)
	for cl in get_tree().root.find_children("*", "CanvasLayer", true, false):
		cl.visible = false
	await _quadros(3)
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(out + nome + ".png")
	print("foto ", nome, " ", p.global_position)

func run(pasta: String) -> void:
	out = pasta
	await get_tree().process_frame
	GameData.current_slot = 0
	w = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(w)
	await _quadros(5)
	while not w.npc_manager.loaded:
		await get_tree().process_frame
	p = w.get_node("Player")
	w.enemy_spawner.spawn_timer.stop()
	p.take_damage_filter = func(_d): return false
	var hole: Array = MineSite.meta("mina_lago").hole
	var tharion := Vector2(hole[0], hole[1]) - Vector2(4330, -540)
	w.day_night.freeze_hour = 12.0
	w.day_night.set_hour(12.0)
	p.global_position = tharion + Vector2(4330, -495)
	await get_tree().create_timer(3.0).timeout
	await _foto("entrada", 1.3, Vector2(-40, -50))

	# interior: a volta grande com a luz acesa (só para a foto)
	GameData.world_flags["lago_portao_aberto"] = true
	p.global_position = tharion + Vector2(4330, -500)
	await get_tree().create_timer(1.0).timeout
	w.quests.goto("mina_do_lago", "combate_lago")
	await w.enter_building("mina_lago")
	await get_tree().create_timer(2.0).timeout
	var dentro: MineInterior = w.interior
	w.day_night.ambient_override = Color(0.75, 0.75, 0.8)
	p.global_position = dentro.spot_pos("volta") + Vector2(150, 10)
	await get_tree().create_timer(2.0).timeout
	for e in get_tree().get_nodes_in_group("enemies"):
		e.set_physics_process(false)
	await _foto("volta", 1.8, Vector2(-110, 0))
	await w.exit_building()

	# a rainha no jardim, depois do fim
	GameData.quests["mina_do_lago"] = {"status": "done", "node": "lago_fechado", "ending": "lago_fechado", "path": ["lago_fechado"]}
	GameData.world_flags["lago_fim"] = true
	p.global_position = tharion + Vector2(20, -260)
	await get_tree().create_timer(5.0).timeout
	var r: Node2D = w.npc_manager.npcs.get("visit_isaura")
	if r:
		p.global_position = r.global_position + Vector2(34, 2)
		await get_tree().create_timer(0.5).timeout
	await _foto("rainha", 3.0, Vector2(-17, -8))
	await _foto("jardim", 1.0)
