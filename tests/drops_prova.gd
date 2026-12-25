extends "res://tests/criaturas_prova.gd"
# Filma caçar, cortar, assar e comer no jogo de verdade (tests/drops_prova.py monta o GIF).
# Tudo por tecla: o roteiro só leva o jogador ao lugar e aperta os botões do jogo.

func _run() -> void:
	seed(11)
	world = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(world)
	player = world.get_node("Player")
	while not world.npc_manager.loaded:
		await get_tree().process_frame
	world.enemy_spawner.spawn_timer.stop()
	world.day_night.freeze_hour = 11.0
	world.day_night.set_hour(11.0)
	player.take_damage_filter = func(_d): return false
	player.inventory.clear()
	player.hungry_percentage = 30.0
	await _pausa(9.0)
	var campo: Vector2 = await _campo("meadow")
	await _vai(campo)
	await _cena_caca(campo)
	await _cena_arvore()
	await _cena_fogo()
	get_tree().quit()

func _pausa(s: float) -> void:
	await get_tree().create_timer(s).timeout

# Filma enquanto o roteiro (f) anda
func _grava(nome: String, f: Callable) -> void:
	print("TOMADA ", nome, " ", n)
	var fim := [false]
	var roda := func():
		await f.call()
		fim[0] = true
	roda.call()
	var prox := 0.0
	var foi := 0.0
	while not fim[0] and foi < 20.0:
		await get_tree().process_frame
		foi += get_process_delta_time()
		if foi >= prox:
			prox += 0.08
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/q_%05d.png" % [OS.get_environment("SAIDA"), n])
			n += 1

# Anda (setas) até perto do ponto
func _anda(p: Vector2, perto := 6.0) -> void:
	var t := 0.0
	while player.global_position.distance_to(p) > perto and t < 4.0:
		var d := p - player.global_position
		for a in [["move_right", d.x > 3], ["move_left", d.x < -3], ["move_down", d.y > 3], ["move_up", d.y < -3]]:
			if a[1]:
				Input.action_press(a[0])
			else:
				Input.action_release(a[0])
		await get_tree().physics_frame
		t += 1.0 / 60.0
	for a in ["move_right", "move_left", "move_down", "move_up"]:
		Input.action_release(a)
	await _pausa(0.2)

func _toca(acao: String) -> void:
	Input.action_press(acao)
	await get_tree().process_frame
	await get_tree().process_frame
	Input.action_release(acao)

func _no_chao() -> Array:
	return world.get_children().filter(func(x): return x is Area2D and "qtd" in x and not x.is_queued_for_deletion())

func _pega_tudo() -> void:
	await _pausa(0.9)
	for i in 8:
		var l := _no_chao()
		if l.is_empty():
			break
		await _anda(l[0].global_position, 4.0)
	await _pausa(0.8)

func _cena_caca(c: Vector2) -> void:
	await _grava("caca", func():
		var e := _cria("javali_comum", c + Vector2(44, 0))
		e.health = 8.0
		e.set_physics_process(false)
		for i in 6:
			if not is_instance_valid(e) or e.is_dead:
				break
			await _anda(e.global_position + Vector2(-16, 0), 3.0)      # o golpe empurra: chega de novo
			_bate(e)
			await _pausa(0.6)
		await _pega_tudo())

# A árvore de verdade do mapa mais perto, com chão livre do lado
func _cena_arvore() -> void:
	var arvore: ChoppableTree = null
	var menos := INF
	for t in get_tree().get_nodes_in_group("trees"):
		var d: float = t.global_position.distance_to(player.global_position)
		if d < menos and world.is_walkable(t.global_position + Vector2(-18, 4)) and Drops.dono(t.variant).cai.size() > 1:
			menos = d
			arvore = t
	await _vai(arvore.global_position + Vector2(-44, 6))
	await _grava("arvore", func():
		await _anda(arvore.global_position + Vector2(-17, 3), 3.0)
		for i in 3:
			await _toca("interact")
			await _pausa(0.9)
		await _pausa(0.6)
		await _pega_tudo())

func _cena_fogo() -> void:
	var casa := ""
	for b in world.npc_manager.buildings.values():
		if str(b.get("use", "")) == "inn":
			casa = b.id
			break
	world.enter_building(casa)
	await _pausa(1.8)
	var fogo: Node2D = get_tree().get_nodes_in_group(FireSpot.GRUPO).filter(func(x): return x.is_visible_in_tree())[0]
	player.global_position = fogo.global_position + Vector2(-36, 26)
	player.get_node("Camera2D").reset_smoothing()
	await _grava("fogo", func():
		await _pausa(0.5)
		await _anda(fogo.global_position + Vector2(0, 16), 4.0)
		for i in 2:
			await _toca("interact")
			await _pausa(1.5)
		for i in 2:
			await _toca("comer")
			await _pausa(1.3))
	print("fim: fome ", player.hungry_percentage, " mochila ", player.inventory)
