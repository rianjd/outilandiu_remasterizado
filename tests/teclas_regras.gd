extends Node
# Avisos de tecla no jogo de verdade: fila de um por vez, some ao usar, volta uma só vez,
# save antigo e opção desligada. Com --fotos=<pasta> (e janela), fotografa três avisos.
#   godot --headless --path . res://tests/TeclasRegras.tscn -- --saves-dir=<pasta nova>

var world: Node
var player: Node2D
var av: CanvasLayer
var ok := 0
var fail := 0

func _ready() -> void:
	var args := Array(OS.get_cmdline_user_args())
	if not args.any(func(a): return a.begins_with("--saves-dir=")):
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(1)
		return
	GameData.current_slot = 0
	Settings.avisos_tecla = true
	world = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child.call_deferred(world)
	await get_tree().process_frame
	while not world.npc_manager.loaded:
		await get_tree().process_frame
	player = world.get_node("Player")
	av = world.get_node("AvisoTeclas")
	world.enemy_spawner.spawn_timer.stop()
	player.take_damage_filter = func(_d): return false
	await _pausa(1.0)
	var fotos := args.filter(func(a): return a.begins_with("--fotos="))
	if fotos.is_empty():
		_regras()
	else:
		await _fotos(str(fotos[0]).trim_prefix("--fotos="))
	print("TECLAS ", ok, " OK ", fail, " FAIL")
	get_tree().quit(1 if fail else 0)

func _pausa(s: float) -> void:
	await get_tree().create_timer(s).timeout

func _check(nome: String, cond: bool, extra = "") -> void:
	if cond:
		ok += 1
		print("[OK]   ", nome)
	else:
		fail += 1
		print("[FAIL] ", nome, " ", str(extra).left(300))

func _zera() -> void:
	GameData.player_tags.clear()
	GameData.player_counts.clear()
	GameData.player_level = 1
	av.atual = {}
	av._feitos.clear()
	Caption.hush(null)
	var legenda := get_tree().get_first_node_in_group(Caption.GROUP) as Caption
	legenda._queue.clear()
	legenda._now = {}

func _aperta(tecla: Key) -> void:
	var e := InputEventKey.new()
	e.physical_keycode = tecla
	e.pressed = true
	av._input(e)

func _passa(s: float) -> void:
	av._process(s)

func _regras() -> void:
	av.set_process(false)      # o tempo do aviso é o que o teste dá
	_zera()
	for a in av.dados.avisos:
		_check("tabela: %s tem gatilho e tecla" % a.id, av._gatilhos.has(a.gatilho) and not av.teclas(a).is_empty(), av.teclas(a))
	var t := {}
	for a in av.dados.avisos:
		t[a.id] = av.teclas(a)
	_check("teclas vêm do jogo", t.atacar == ["Clique", "Q"] and t.esquivar == ["Shift"] and t.diario == ["J"] and t.falar == ["Espaço"] and t.andar == ["W", "A", "S", "D"], t)

	PlayerLog.add("curiosidade", {"ref": Discovery.dados().curiosidade.keys()[0]})
	_passa(0.1)
	_check("fila: o primeiro é andar", av.atual.get("id") == "andar", av.atual)
	_passa(1.0)
	_check("um por vez: o diário espera", av.atual.get("id") == "andar", av.atual)
	_aperta(KEY_W)
	_passa(0.1)
	_check("usou, sumiu e veio o próximo", av.atual.get("id") != "andar" and PlayerLog.has_tag("ensinou:andar"), av.atual)

	_zera()
	PlayerLog.add("curiosidade", {"ref": Discovery.dados().curiosidade.keys()[0]})
	_aperta(KEY_J)
	_aperta(KEY_W)
	_passa(0.1)
	_check("usou antes de aparecer: nunca aparece", not av.atual.get("id", "") in ["andar", "diario"], av.atual)

	_zera()
	_passa(0.1)
	_passa(13.0)
	_check("some depois de 12 s", av.atual.is_empty(), av.atual)
	_passa(0.1)
	_check("não volta na mesma ocasião", av.atual.get("id", "") != "andar", av.atual)
	av._feitos.clear()         # outra ocasião (jogo recarregado)
	av.atual = {}
	_passa(0.1)
	_check("sem uso, volta uma vez", av.atual.get("id") == "andar", av.atual)
	_passa(13.0)
	av._feitos.clear()
	_passa(0.1)
	_check("e nunca a terceira", av.atual.get("id", "") != "andar", av.atual)

	_zera()
	get_tree().paused = true
	_passa(0.1)
	_check("menu aberto: não aparece", av.atual.is_empty() and not av._caixa.visible)
	get_tree().paused = false

	_zera()
	GameData.player_level = 12
	PlayerLog.add("curiosidade", {"ref": Discovery.dados().curiosidade.keys()[0]})
	_passa(0.1)
	_check("save antigo pelo nível: nada", av.atual.is_empty(), av.atual)
	_zera()
	PlayerLog.add("travel", {}, 100.0)
	PlayerLog.add("quest_done", {"quest": "sombras_mina"})
	PlayerLog.add("curiosidade", {"ref": Discovery.dados().curiosidade.keys()[0]})
	_passa(0.1)
	_check("save antigo pelo registro: pula o que já fez", not av.atual.get("id", "") in ["andar", "diario"], av.atual)

	_zera()
	Settings.avisos_tecla = false
	_passa(0.1)
	_check("opção desligada: nada", av.atual.is_empty() and not av._caixa.visible, av.atual)
	Settings.avisos_tecla = true
	av.set_process(true)

func _fotos(pasta: String) -> void:
	_zera()
	await _foto(pasta, "andar")
	_zera()
	for id in ["andar", "falar", "equipar"]:
		PlayerLog.add("ensinou", {"ref": id})
	PlayerLog.add("curiosidade", {"ref": Discovery.dados().curiosidade.keys()[0]})
	await _foto(pasta, "diario")
	_zera()
	for id in ["andar", "falar", "equipar", "diario"]:
		PlayerLog.add("ensinou", {"ref": id})
	world.enemy_spawner.spawn_timer.stop()
	var inimigo: Enemy = world.enemy_spawner.spawn_at("goblin", player.position + Vector2(48, 0))
	await _pausa(0.3)
	inimigo.target = player
	await _foto(pasta, "atacar")

func _foto(pasta: String, id: String) -> void:
	for i in 100:
		if av.atual.get("id", "") == id and av._caixa.visible:
			break
		await _pausa(0.2)
	await _pausa(0.3)
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [pasta, id])
	_check("foto " + id, av.atual.get("id", "") == id and av._caixa.visible, av.atual)
