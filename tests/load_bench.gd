extends Node
# Mede o carregamento de verdade: título -> Transition -> mundo -> primeiros segundos.
#   godot --path . res://tests/LoadBench.tscn -- --saves-dir=<pasta> [--slot=1] [--seconds=8]
# Imprime cada quadro acima de SLOW_MS, com o que a tela mostrava na hora.

const SLOW_MS := 40.0
var _t0 := 0
var _last := 0
var _phase := "titulo"
var _seconds := 8.0
var _worst := {}       # fase -> [pior ms, soma dos travamentos, quantos]

func _ready() -> void:
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(2)
		return
	process_mode = Node.PROCESS_MODE_ALWAYS
	print("LOAD motor até a 1ª cena %d ms" % Time.get_ticks_msec())
	_run.call_deferred()

func _process(_d: float) -> void:
	var now := Time.get_ticks_usec()
	if _last > 0:
		var ms := (now - _last) / 1000.0
		var w: Array = _worst.get_or_add(_phase, [0.0, 0.0, 0])
		w[0] = maxf(w[0], ms)
		if ms > SLOW_MS:
			w[1] += ms
			w[2] += 1
			print("LOAD  %6d ms  %-9s quadro de %6.0f ms  (tela preta %d%%)" % [(now - _t0) / 1000, _phase, ms, roundi(Transition._rect.modulate.a * 100)])
	_last = now

func _run() -> void:
	reparent(get_tree().root)
	get_tree().current_scene = null        # senão a troca de cena apaga o próprio teste
	_t0 = Time.get_ticks_usec()
	get_tree().change_scene_to_file("res://scenes/ui/TitleScreen.tscn")
	await get_tree().create_timer(3.0).timeout
	var slot := 1
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--slot="): slot = int(a.get_slice("=", 1))
		if a.begins_with("--seconds="): _seconds = float(a.get_slice("=", 1))
	if not SaveManager.load_game(slot):
		GameData.new_game(slot, "Teste", "dude")
	_phase = "carga"
	_t0 = Time.get_ticks_usec()
	await Transition.change_scene("res://scenes/world/World.tscn")
	print("LOAD clique até jogar: %d ms" % ((Time.get_ticks_usec() - _t0) / 1000))
	_phase = "jogo"
	await get_tree().create_timer(_seconds).timeout
	for p in _worst:
		print("LOAD resumo %-7s pior %5.0f ms, travado %5.0f ms em %d quadros" % [p, _worst[p][0], _worst[p][1], _worst[p][2]])
	get_tree().quit()
