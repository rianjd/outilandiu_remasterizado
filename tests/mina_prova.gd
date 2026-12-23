extends Node
# Fotos e caminhada da mina velha: PRANCHA=<pasta/> PROVA=mina_prova em tests/_Shots.tscn
# Entra pela porta, anda com a física do jogo da boca até a pedra, toca nela e volta.

const PASSO := 4
var _out := ""
var _w: Node2D
var _p: Player

func run(out: String) -> void:
	_out = out
	await get_tree().process_frame
	_w = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(_w)
	for i in 5: await get_tree().process_frame
	_p = _w.get_node("Player")
	while not _w.npc_manager.loaded:
		await get_tree().process_frame
	var m := MineSite.meta()
	var hole := Vector2(m.hole[0], m.hole[1])
	for h in [12.0, 23.0]:
		_w.get_node("DayNightCycle").set_hour(h)
		_p.global_position = hole + Vector2(20, 70)
		_w.streamer.update_now()
		await _photo("fora_%d" % int(h), 90)
	# do sul da trilha até a porta
	_p.global_position = hole + Vector2(60, 130)
	await _walk([hole + Vector2(30, 70), hole + Vector2(0, 32)], "trilha")
	GameData.world_flags["mina_portao_aberto"] = true
	GameData.player_tags.erase(MineInterior.TOUCH_TAG)
	await _w.enter_building(MineInterior.BID)
	var mi: MineInterior = _w.interior
	_p.set_physics_process(true)
	await _photo("entrada_sem_tocha", 40)
	_p._set_inventory_count(ItemConfig.ID.TORCH, 1)
	_p.equip_item(ItemConfig.ID.TORCH)
	await _photo("entrada", 30)
	var grid := _grid(mi)
	for id in ["curva", "caixas", "poco_oeste", "galeria", "canto_no", "topo", "ponte", "poco_leste", "descida", "corredor", "fundo"]:
		var goal: Vector2 = mi.spots[id] + (Vector2(6, 24) if id == "fundo" else Vector2.ZERO)
		var way := grid.get_point_path(_cell(_p.global_position - mi.position), _cell(goal), true)
		print(id, ": falta caminho " if way[-1].distance_to(goal) > 12.0 else ": caminho inteiro ", snappedf(way[-1].distance_to(goal), 0.1))
		await _walk(Array(way).map(func(q): return mi.position + q), id)
		if id in ["curva", "caixas", "ponte", "descida", "corredor", "fundo"]:
			await _photo("sala_" + id, 20)
	print("dormindo: brilho tocado ", mi._awake[0].modulate.a)
	PlayerLog.add("interact", {"id": "monolito_fluxo", "quest": "sombras_mina", "tags": ["monolito", "fluxo"]})
	await get_tree().create_timer(3.0).timeout
	await _photo("sala_fundo_tocado", 5)
	print("tocado na hora: ", mi._awake[0].modulate.a)
	var it := QuestInteract.new()          # a pedra da missão por cima da fixa
	it.spec = {"id": "monolito_fluxo", "solid": true, "w": 26, "sprite": "res://images/world/mina/monolito.png", "once": false}
	it.position = mi.spots["fundo"]
	mi.add_child(it)
	await _photo("sala_fundo_missao", 60)
	print("dá para tocar daqui: ", it.can_interact(_p))
	_p.global_position = it.global_position + Vector2(0, -16)
	await _photo("atras_da_pedra", 5)
	await _w.exit_building()
	await _w.enter_building(MineInterior.BID)
	print("tocado ao voltar: ", _w.interior._awake[0].modulate.a)

func _cell(v: Vector2) -> Vector2i:
	return Vector2i(v / PASSO)

func _grid(mi: MineInterior) -> AStarGrid2D:
	var g := AStarGrid2D.new()
	g.region = Rect2i(0, 0, int(mi.size.x) / PASSO, int(mi.size.y) / PASSO)
	g.cell_size = Vector2(PASSO, PASSO)
	g.offset = Vector2(PASSO, PASSO) / 2.0
	g.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	g.update()
	for r in mi._meta.solid:
		var a := Rect2(r[0], r[1], r[2], r[3]).grow_individual(12, 8, 12, 8)
		g.fill_solid_region(Rect2i(_cell(a.position), _cell(a.end - Vector2.ONE) - _cell(a.position) + Vector2i.ONE).intersection(g.region))
	return g

func _walk(way: Array, nome: String) -> void:
	var travou := 0
	for q: Vector2 in way:
		var n := 0
		while _p.global_position.distance_to(q) > 3.0 and n < 60:
			_p.move_and_collide((q - _p.global_position).limit_length(8.0))
			n += 1
			if n % 4 == 0:
				await get_tree().physics_frame
		travou += int(n >= 60)
	print("andar até %s: %d passos, travou %d, faltam %.0f px" % [nome, way.size(), travou, _p.global_position.distance_to(way[-1]) if not way.is_empty() else -1.0])

func _photo(nome: String, frames: int) -> void:
	_p.get_node("Camera2D").reset_smoothing()
	for i in frames: await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(_out + nome + ".png")
