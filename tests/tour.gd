extends Node
# Percorre as telas e salva screenshots. Rodar SEMPRE com saves isolados:
#   xvfb-run -a -s "-screen 0 900x700x24" godot --path . --rendering-driver opengl3 \
#     res://tests/Tour.tscn -- --saves-dir=/tmp/test_saves

const OUT := "/tmp/claude-1000/s/294480001595/scratchpad/shots/"

func _ready() -> void:
	# Trava de segurança: este teste cria e sobrescreve saves
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		push_error("Rode com -- --saves-dir=<pasta>: o teste não pode tocar nos saves reais")
		get_tree().quit(2)
		return
	DirAccess.make_dir_recursive_absolute(OUT)
	get_tree().create_timer(90.0).timeout.connect(func(): print("TIMEOUT"); get_tree().quit(1))
	_run.call_deferred()

func shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(OUT + name + ".png")
	print("shot ", name)

func wait(t: float) -> void:
	await get_tree().create_timer(t).timeout

func _run() -> void:
	# Sai da posição de "cena atual" para não ser destruído nas trocas de cena
	var dummy := Node.new()
	get_tree().root.add_child(dummy)
	get_tree().current_scene = dummy
	get_tree().change_scene_to_file("res://scenes/ui/TitleScreen.tscn")
	await wait(3.0)
	var title = get_tree().current_scene
	await shot("01_title")

	title._open_slots(0)
	await wait(0.5)
	await shot("02_slots_new")

	title._on_slot_chosen(0, true)
	await wait(0.4)
	title.creator.name_edit.text = "Rian"
	await wait(0.8)
	await shot("03_creator")
	title.creator._on_start()          # renascer: sorteia espécie e vila
	await wait(2.8)
	await shot("04_reborn")

	title._on_character_created("Rian", "mage", "mare")
	await wait(5.0)
	var world = get_tree().current_scene
	print("cena: ", world.name)
	await shot("05_world")

	var p = world.get_node("Player")
	p.take_stamina(60)
	p.take_damage(60, null)
	p.collect_item(4, 2)
	# equipamento: coletar equipa sozinho; o capacete fica guardado para o painel
	p.collect_item(ItemConfig.ID.IRON_ARMOR)
	p.collect_item(ItemConfig.ID.IRON_SHIELD)
	p.collect_item(ItemConfig.ID.HORNED_HELMET)
	p.unequip("helmet")
	await wait(0.5)
	await shot("06_low_hp")

	world.get_node("PauseMenu").open()
	await wait(0.5)
	await shot("07_pause")
	world.get_node("PauseMenu")._on_save()
	await wait(0.2)
	await shot("08_pause_saved")
	world.get_node("PauseMenu")._show_options()
	await wait(0.4)
	await shot("09_options")
	world.get_node("PauseMenu")._show_equipment()
	await wait(0.6)
	await shot("09b_equipment")
	world.get_node("PauseMenu").close()

	GameData.in_game = false
	Transition.change_scene("res://scenes/ui/TitleScreen.tscn")
	await wait(4.0)
	title = get_tree().current_scene
	await shot("10_title_continue")
	title._open_slots(1)
	await wait(0.5)
	await shot("11_slots_load")

	print("FIM")
	get_tree().quit()
