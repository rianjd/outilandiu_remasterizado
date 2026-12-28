extends Node
# Fotos dos momentos do Éter na mina: PRANCHA=<pasta/> PROVA=mina_eter_prova em tests/_Shots.tscn

var _out := ""
var _w: Node2D
var _p: Player

func run(out: String) -> void:
	_out = out
	DirAccess.make_dir_recursive_absolute(out)
	await get_tree().process_frame
	var especie := OS.get_environment("ESPECIE")     # só o clarão, noutra espécie
	if especie != "":
		GameData.player_species = especie
	_w = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(_w)
	for i in 5: await get_tree().process_frame
	_p = _w.get_node("Player")
	while not _w.npc_manager.loaded:
		await get_tree().process_frame
	_w.enemy_spawner.spawn_timer.stop()
	_p.take_damage_filter = func(_d): return false
	var m := MineSite.meta()
	var hole := Vector2(m.hole[0], m.hole[1])
	_w.get_node("DayNightCycle").set_hour(12.0)
	GameData.world_flags["mina_portao_aberto"] = true
	_p._set_inventory_count(ItemConfig.ID.TORCH, 1)
	_p.equip_item(ItemConfig.ID.TORCH)
	await _w.enter_building(MineInterior.BID)
	var mi: MineInterior = _w.interior
	_w.quests.start("sombras_mina", null, "fechar_doran")
	_p.global_position = mi.spot_pos("laje") + Vector2(-120, 40)
	_camera()
	await _espera(1.0)
	await _foto("1_laje_aberta")
	_p.global_position = mi.spot_pos("laje") + Vector2(-20, 12)
	_camera()
	var t := 0.0
	if especie != "":
		GameData.player_tags["viu:mina_morcego"] = {}
		_p.global_position = mi.spot_pos("laje")
		_camera()
		await _espera(1.0)
		for n in get_tree().get_nodes_in_group("interactables"):
			if n is QuestInteract and str(n.spec.get("id", "")) == "fechar_laje":
				n.interact(_p)
		await _espera(0.75)
		print("especie no jogo: ", _p.species)
		await _foto("5_clarao_" + especie)
		return
	for s in [0.3, 1.3, 2.1, 3.0, 3.4, 3.8]:
		await _espera(s - t)
		t = s
		await _foto("2_morcego_%02d" % int(s * 10))
	await _espera(3.0)
	_p.global_position = mi.spot_pos("laje")
	_camera()
	var it: QuestInteract
	for n in get_tree().get_nodes_in_group("interactables"):
		if n is QuestInteract and str(n.spec.get("id", "")) == "fechar_laje":
			it = n
	it.interact(_p)
	t = 0.0
	for s in [0.5, 0.95, 1.5, 3.5]:
		await _espera(s - t)
		t = s
		await _foto("3_clarao_%02d" % int(s * 10))
	await _w.exit_building()
	for f in ["mina_velha_selada", "mina_laje_fechada", "verdade_mina_revelada"]:
		GameData.world_flags.erase(f)
	var site: MineSite = _w.get_node("MineSite")
	site._build_pieces("aberta")
	GameData.quests.clear()
	_w.quests.start("sombras_mina", null, "selar_mina")
	_p.global_position = hole + Vector2(4, 40)
	_w.streamer.update_now()
	_camera()
	await _espera(2.0)
	for n in get_tree().get_nodes_in_group("interactables"):
		if n is QuestInteract and str(n.spec.get("id", "")) == "selar_portao":
			it = n
	_p.global_position = it.global_position + Vector2(8, 4)
	_camera()
	await _espera(0.5)
	it.interact(_p)
	t = 0.0
	for s in [0.5, 1.6, 2.3, 3.6]:
		await _espera(s - t)
		t = s
		await _foto("4_porta_%02d" % int(s * 10))

func _camera() -> void:
	var c: Camera2D = _p.get_node("Camera2D")
	c.corta()

func _espera(s: float) -> void:
	await get_tree().create_timer(s).timeout

func _foto(nome: String) -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	var meio: Vector2 = _p.get_global_transform_with_canvas().origin
	var r := Rect2i(Vector2i(meio) - Vector2i(230, 190), Vector2i(460, 300)).intersection(Rect2i(Vector2i.ZERO, img.get_size()))
	img.get_region(r).save_png(_out + nome + ".png")
