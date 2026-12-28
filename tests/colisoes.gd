extends Node
# Todas as peças do mundo, com a física e o y-sort do jogo: colisão x desenho e
# quem cobre quem (regras em tests/colisao_regras.gd). Imprime totais e erros.
#   godot --headless --path . res://tests/Colisoes.tscn -- --saves-dir=<pasta>
#   SO=rua_,tharion:wall_3   só estas folhas ou peças       LISTA=<arquivo>  grava os erros em json
const Regras := preload("res://tests/colisao_regras.gd")
var world: Node2D

func _ready() -> void:
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		get_tree().quit(2); return
	_run.call_deferred()

func _run() -> void:
	Engine.physics_ticks_per_second = 240
	world = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(world)
	for i in 3: await get_tree().process_frame
	var player: Player = world.get_node("Player")
	player.set_physics_process(false)
	player.set_process(false)
	world.npc_manager.process_mode = Node.PROCESS_MODE_DISABLED
	var so := OS.get_environment("SO").split(",", false)
	var amostra: Dictionary = GameData.world_manifest().amostra
	var tipos := {}             # folha -> [peças, conferidas, com erro]
	var total := {}
	var lista := []
	var mato := 0
	for key: String in amostra:
		var folha := key.get_slice(":", 0)
		if not so.is_empty() and not Array(so).any(func(s): return key.begins_with(s)):
			continue
		var tipo := folha.get_slice("/", 0) + ("/" + folha.get_file().get_slice("_", 0) if "/" in folha else "")
		var t: Array = tipos.get_or_add(tipo, [0, 0, 0])
		t[0] += 1
		var ruim := {}
		var visto := 0
		for q in amostra[key]:
			var p := Vector2(q[0], q[1])
			player.global_position = p
			world.streamer.update_now()
			await get_tree().physics_frame
			await get_tree().physics_frame
			var no: Node2D = Regras.peca_em(world, p, key.get_slice(":", 1))
			if no == null:
				ruim["sumiu"] = [p, 1]
				continue
			if Regras.faixas(no).is_empty():
				continue
			visto += 1
			var e: Dictionary = Regras.confere(world, no)
			var preso: Vector2 = Regras.anda(player, no)
			if preso != Vector2.INF:
				e["preso"] = [preso, 1]
			for k in e:
				if not ruim.has(k):
					ruim[k] = e[k]
		mato += int(visto == 0 and ruim.is_empty())
		t[1] += int(visto > 0)
		t[2] += int(not ruim.is_empty())
		for k in ruim:
			total[k] = total.get(k, 0) + 1
			lista.append([k, key, ruim[k][0].round(), ruim[k][1]])
	var soma := [0, 0, 0]
	for t in tipos:
		print("TIPO %-22s peças %3d  conferidas %3d  com erro %3d" % ([t] + tipos[t]))
		for i in 3:
			soma[i] += tipos[t][i]
	print("TOTAL peças %d, conferidas %d, mato/sem pé %d, com erro %d; por erro: %s" % [soma[0], soma[1], mato, soma[2], total])
	lista.sort_custom(func(a, b): return [a[0], a[1]] < [b[0], b[1]])
	if OS.get_environment("LISTA") != "":
		FileAccess.open(OS.get_environment("LISTA"), FileAccess.WRITE).store_string(JSON.stringify(lista.map(func(l): return [l[0], l[1], l[2].x, l[2].y, l[3]])))
	for l in lista.slice(0, 40):
		print("ERRO %s %s %s (%d pontos)" % l)
	print("[OK]   " if lista.is_empty() else "[FAIL] ", "colisão e ordem de todas as peças  ", total)
	print("FIM DO TESTE")
	get_tree().quit()
