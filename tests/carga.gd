extends Node
# LoadBench com janela, pela fila: PRANCHA=x PRANCHA_GD=res://tests/carga.gd (abre o slot 1 da pasta de teste)
func run(_places: String) -> void:
	var b = load("res://tests/LoadBench.tscn").instantiate()
	add_child(b)
	await b.tree_exited
	while true:
		await get_tree().process_frame     # o LoadBench fecha o jogo
