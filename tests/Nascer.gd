extends Node
# Foto da tela de criar personagem nos dois modos (rodar com janela)
func _ready() -> void:
	var t = load("res://scenes/ui/TitleScreen.tscn").instantiate()
	add_child(t)
	await get_tree().create_timer(2.0).timeout
	t._hide_all()
	t.creator.open()
	await _foto("misterio")
	t.creator._on_start()
	await get_tree().create_timer(3.0).timeout
	await _foto("sorteado")
	t.creator._botoes.arcade.button_pressed = true
	t.creator._botoes.arcade.pressed.emit()
	t.creator._troca_especie(-1)
	t.creator._troca_lugar("vale_lua")
	await get_tree().create_timer(0.6).timeout
	await _foto("arcade")
	get_tree().quit()

func _foto(nome: String) -> void:
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("/tmp/claude-1000/agents/interiores/nascer_%s.png" % nome)
