extends Node
# Pranchas de colisão: o jogador para de verdade contra cada peça (norte, sul, oeste,
# leste, quina) e a foto sai com a colisão do jogo (vermelho) e o contato medido do
# desenho (verde). Borda da foto: verde = OK, vermelha = erro de tests/colisao_regras.gd.
#   PROVA=colisoes_prancha PRANCHA=<saída.png> PECAS="fm:pedra_forest0;tree:…" … tests/_Shots.tscn
const Regras := preload("res://tests/colisao_regras.gd")
#   LADO="600,450" troca o tamanho da foto; PONTOS=1 marca em amarelo todo ponto com erro
var CASA := Vector2i(200, 170)
var world: Node2D
var marcas := []          # [Rect2, cor, cheio]

func run(saida: String) -> void:
	await get_tree().process_frame
	world = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(world)
	for i in 5: await get_tree().process_frame
	world.get_node("DayNightCycle").set_hour(12.0)
	world.npc_manager.process_mode = Node.PROCESS_MODE_DISABLED
	var player: Player = world.get_node("Player")
	player.set_physics_process(false)
	for cl in world.find_children("*", "CanvasLayer", true, false):
		cl.visible = false
	var cam := Camera2D.new()
	world.add_child(cam)
	cam.make_current()
	var risco := Node2D.new()
	risco.z_index = 200
	world.add_child(risco)
	risco.draw.connect(func():
		for m in marcas:
			risco.draw_rect(m[0], m[1], m[2], -1.0 if m[2] else 1.0))
	if OS.get_environment("LADO") != "":
		CASA = Vector2i(int(OS.get_environment("LADO").get_slice(",", 0)), int(OS.get_environment("LADO").get_slice(",", 1)))
	var quadros := 1 if OS.get_environment("PONTOS") != "" else 5
	var pecas := OS.get_environment("PECAS").split(";", false)
	var folha := Image.create(CASA.x * quadros, CASA.y * pecas.size(), false, Image.FORMAT_RGB8)
	var am: Dictionary = GameData.world_manifest().amostra
	for j in pecas.size():
		var q: Array = am[pecas[j]][int(OS.get_environment("VEZ"))  % am[pecas[j]].size()]
		var p := Vector2(q[0], q[1])
		player.global_position = p
		world.streamer.update_now()
		for i in 3: await get_tree().physics_frame
		var no: Node2D = Regras.peca_em(world, p, pecas[j].get_slice(":", 1))
		var fs := Regras.faixas(no)
		if fs.is_empty():       # mato e chão sem pé: o próprio lugar
			fs = [[p.x - 8, 16, p.y - 8, p.y, p.y, p.y - 20, false]]
		var r := Rect2(fs[0][0], fs[0][2], 0, 0)
		for f in fs:
			r = r.expand(Vector2(f[0], f[2])).expand(Vector2(f[0] + f[1], f[3]))
		var pontos := []
		var erros := Regras.confere(world, no, pontos)
		print("PECA ", pecas[j], " ", p, " ", erros)
		var c := r.get_center()
		cam.global_position = (Vector2(c.x, r.end.y - 45) if quadros > 1 else c).round()
		cam.reset_smoothing()
		marcas = []
		for f in fs:
			marcas.append([Rect2(f[0], f[3] - 1, f[1], 1), Color.GREEN, true])
		for n in world.streamer._bodies_root.get_children() + Regras.perto(world, r.grow(150)).filter(func(n): return n is ChoppableTree).map(func(n): return n._body):
			for o in n.get_shape_owners():
				var s: RectangleShape2D = n.shape_owner_get_shape(o, 0) if n.shape_owner_get_shape_count(o) else n.shape_owner_get_owner(o).shape
				var rr := Rect2(n.global_position + n.shape_owner_get_transform(o).origin - s.size / 2.0, s.size)
				if rr.intersects(r.grow(maxf(120, CASA.x / 2.0))):
					marcas.append([rr, Color(1, 0, 0, 0.9), false])
		for e in pontos if quadros == 1 else []:
			marcas.append([Rect2(e - Vector2.ONE, Vector2(2, 2)), Color.YELLOW, true])
		risco.queue_redraw()
		var i := 0
		for d in [Vector2.UP, Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT, Vector2(1, 1)].slice(0, quadros):
			player.global_position = c + d * (r.size / 2.0 + Vector2(26, 26))
			for k in int(r.size.length() / 2.0) + 40:
				if player.move_and_collide(-d.normalized() * 1.0) or player.global_position.distance_to(c) < 1.5:
					break
			player.direction = "down"
			for k in 3: await get_tree().process_frame
			await RenderingServer.frame_post_draw
			var im := get_viewport().get_texture().get_image()
			im.convert(Image.FORMAT_RGB8)
			var ruim := {}
			for viz in [fs.map(func(f): return [f, true])]:
				for t in viz.size():
					Regras._olha(ruim, [viz[t]], player.global_position)
			var cor := Color.RED if not ruim.is_empty() else (Color.ORANGE if not erros.is_empty() else Color.LIME_GREEN)
			var canto := Vector2i(i * CASA.x, j * CASA.y)
			folha.fill_rect(Rect2i(canto, CASA), cor)
			folha.blit_rect(im, Rect2i((im.get_size() - CASA) / 2 + Vector2i(3, 3), CASA - Vector2i(6, 6)), canto + Vector2i(3, 3))
			i += 1
	folha.save_png(saida)
