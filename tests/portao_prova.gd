extends Node
# Foto de uma entrada de Tharion, de dia, com os guardas e a conversa.
#   PROVA=portao_prova PRANCHA=<pasta/> ... res://tests/_Shots.tscn -- --saves-dir=<pasta>
func run(out: String) -> void:
	var w: Node2D = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child.call_deferred(w)
	while not w.is_node_ready():
		await get_tree().process_frame
	var p: Player = w.get_node("Player")
	while not w.npc_manager.loaded:
		await get_tree().process_frame
	var e: Dictionary = Portao.geo("tharion").entradas[0]
	var meio := Vector2(e.bloco.get_center().x, e.boca)
	p.global_position = meio + Vector2(0, 90)
	w.streamer.update_now()
	w.day_night.set_hour(11.0)
	for i in 30: await get_tree().process_frame
	w.npc_manager.monta_cena()
	for i in 90: await get_tree().process_frame
	for i in 60:
		p.global_position = p.global_position.move_toward(meio, 3.0)
		await get_tree().physics_frame
	p.get_node("Camera2D").corta()
	for i in 20: await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(out + "portao_sul.png")
