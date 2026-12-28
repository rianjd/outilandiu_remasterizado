extends Node
# A mochila no jogo de verdade: abre e fecha (I, Esc, pausa), veste, tira, come, bebe,
# vazia, cheia rolando, e não abre sobre conversa ou outro menu.
# Com --fotos=<pasta> (e janela), fotografa a tela com itens e vazia.
#   godot --headless --path . res://tests/MochilaRegras.tscn -- --saves-dir=<pasta nova>

var world: Node
var player: Player
var menu: CanvasLayer
var tela: EquipmentPanel
var ok := 0
var fail := 0

func _ready() -> void:
	var args := Array(OS.get_cmdline_user_args())
	if not args.any(func(a): return a.begins_with("--saves-dir=")):
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(1)
		return
	process_mode = Node.PROCESS_MODE_ALWAYS    # a mochila pausa o jogo
	GameData.current_slot = 0
	GameData.player_species = "dude"
	GameData.player_name = "Teste"
	world = load("res://scenes/world/World.tscn").instantiate()
	world.process_mode = Node.PROCESS_MODE_PAUSABLE
	get_tree().root.add_child.call_deferred(world)
	await get_tree().process_frame
	while not world.npc_manager.loaded:
		await get_tree().process_frame
	player = world.get_node("Player")
	menu = world.get_node("PauseMenu")
	player.species = "dude"
	tela = menu.equipment
	world.enemy_spawner.spawn_timer.stop()
	player.take_damage_filter = func(_d): return false
	await _pausa(1.0)
	var fotos := args.filter(func(a): return a.begins_with("--fotos="))
	if fotos.is_empty():
		await _regras()
	else:
		await _fotos(str(fotos[0]).trim_prefix("--fotos="))
	print("MOCHILA ", ok, " OK ", fail, " FAIL")
	get_tree().quit(1 if fail else 0)

func _pausa(s: float) -> void:
	await get_tree().create_timer(s).timeout

func _check(nome: String, cond: bool, extra = "") -> void:
	if cond:
		ok += 1
		print("[OK]   ", nome)
	else:
		fail += 1
		print("[FAIL] ", nome, " ", str(extra).replace("\n", " | ").left(300))

func _aperta(tecla: Key) -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.physical_keycode = tecla
		e.keycode = tecla
		e.pressed = down
		Input.parse_input_event(e)
	Input.flush_buffered_events()
	await get_tree().process_frame

func _clica(chave: String) -> void:
	tela._botoes[chave].pressed.emit()
	await get_tree().process_frame

func _textos(no: Node) -> String:
	var out := ""
	for l in no.find_children("*", "Label", true, false):
		out += (l as Label).text + "\n"
	return out

func _esvazia() -> void:
	for slot in player.equip.keys():
		player.unequip(slot)
	player.inventory.clear()
	player.health_potions = 0

func _da(ids: Array, n := 1) -> void:
	for id in ids:
		player._set_inventory_count(id, n)
	player.health_potions = player.item_count(ItemConfig.ID.HEALTH_POTION)

func _regras() -> void:
	# fechar um painel não pode acender dica de interagir sem nada por perto
	var dica: Label = get_tree().get_first_node_in_group("hud").interact_hint
	await _aperta(KEY_I)
	await _aperta(KEY_I)
	await _pausa(0.2)
	_check("fechou: dica só com algo ao alcance", dica.visible == (player._interact_label != "") and not "Pressione" in dica.text, [dica.visible, dica.text, player._interact_label])
	_esvazia()
	await _aperta(KEY_I)
	_check("I abre e pausa", tela.is_visible_in_tree() and get_tree().paused)
	_check("vazia avisa", "Nada na mochila." in _textos(tela._itens), _textos(tela._itens))
	_check("vazia: punhos", "Punhos" in _textos(tela._direita))
	await _aperta(KEY_I)
	_check("I fecha e despausa", not menu.visible and not get_tree().paused)
	await _aperta(KEY_I)
	await _aperta(KEY_ESCAPE)
	_check("Esc fecha e volta ao jogo", not menu.visible and not get_tree().paused)

	_da([ItemConfig.ID.IRON_SWORD, ItemConfig.ID.SHORT_BOW, ItemConfig.ID.WOOD_SHIELD, ItemConfig.ID.CARNE, ItemConfig.ID.CARNE_ASSADA])
	_da([ItemConfig.ID.HEALTH_POTION], 3)
	await _aperta(KEY_I)
	var espada := "item:%d" % ItemConfig.ID.IRON_SWORD
	await _clica("item:%d" % ItemConfig.ID.WOOD_SHIELD)
	await _clica(espada)
	_check("clique veste", player.equipped("weapon") == ItemConfig.ID.IRON_SWORD and player.equipped("shield") == ItemConfig.ID.WOOD_SHIELD, player.equip)
	_check("marca o que está na mão", "na mão" in _textos(tela._itens))
	tela._aponta("item:%d" % ItemConfig.ID.SHORT_BOW)
	var det := _textos(tela._detalhe)
	_check("apontado: nome, bônus, mudança e o que guarda", "Arco curto" in det and "+4 ataque" in det \
		and "Defesa" in det and "Guarda: Escudo de madeira" in det, det)
	await _clica(espada)
	_check("clique no vestido tira", player.equipped("weapon") == 0, player.equip)
	await _clica("slot:shield")
	_check("clique no espaço tira", player.equipped("shield") == 0, player.equip)

	player.hungry_percentage = 40.0
	await _clica("item:%d" % ItemConfig.ID.CARNE)
	_check("come o item escolhido", player.item_count(ItemConfig.ID.CARNE) == 0 \
		and player.item_count(ItemConfig.ID.CARNE_ASSADA) == 1 and player.hungry_percentage == 50.0, player.hungry_percentage)

	player.health = player.max_health
	await _clica("item:%d" % ItemConfig.ID.HEALTH_POTION)
	_check("vida cheia não gasta poção", player.item_count(ItemConfig.ID.HEALTH_POTION) == 3)
	player.health = 1.0
	await _clica("item:%d" % ItemConfig.ID.HEALTH_POTION)
	await _pausa(1.0)
	_check("clique bebe a poção", player.item_count(ItemConfig.ID.HEALTH_POTION) == 2 and player.health == player.max_health, player.health)

	_da(ItemConfig.ITEMS.keys(), 99)
	tela.refresh()
	await get_tree().process_frame
	_check("cheia: uma fileira por item", tela.itens().size() == ItemConfig.ITEMS.size())
	tela._botoes["item:%d" % tela.itens()[-1]].grab_focus()
	await get_tree().process_frame
	await get_tree().process_frame
	_check("cheia: rola até o último", tela._lista.scroll_vertical >= int(tela._itens.custom_minimum_size.y - tela._lista.size.y) - 1 \
		and tela._lista.scroll_vertical > 0, tela._lista.scroll_vertical)
	await _aperta(KEY_J)
	_check("J não abre o diário por cima", tela.is_visible_in_tree() and not world.get_children().any(func(n): return n is QuestJournal and n.is_open()))
	await _aperta(KEY_I)

	var balao := Node.new()
	SpeechBubble.focus.append(balao)
	await _aperta(KEY_I)
	_check("não abre sobre conversa", not menu.visible and not get_tree().paused)
	SpeechBubble.focus.erase(balao)
	balao.free()
	await _aperta(KEY_J)
	await _aperta(KEY_I)
	_check("não abre sobre o diário", not menu.visible)
	await _aperta(KEY_J)
	await _aperta(KEY_ESCAPE)
	await _aperta(KEY_I)
	_check("não abre sobre a pausa", menu.menu.visible and not tela.visible)
	menu.get_node("%EquipButton").pressed.emit()
	await get_tree().process_frame
	_check("pausa abre a mesma tela", tela.is_visible_in_tree())
	await _aperta(KEY_ESCAPE)
	_check("Esc volta ao menu de pausa", menu.menu.visible and not tela.visible and get_tree().paused)
	await _aperta(KEY_ESCAPE)
	_check("e depois ao jogo", not menu.visible and not get_tree().paused)

func _foto(caminho: String) -> void:
	await _pausa(1.0)
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(caminho)

func _fotos(pasta: String) -> void:
	DirAccess.make_dir_recursive_absolute(pasta)
	_esvazia()
	player.money = 137
	_da([ItemConfig.ID.IRON_SWORD, ItemConfig.ID.LEATHER_VEST, ItemConfig.ID.WOOD_SHIELD, ItemConfig.ID.IRON_ARMOR,
		ItemConfig.ID.SHORT_BOW, ItemConfig.ID.MAPA])
	_da([ItemConfig.ID.HEALTH_POTION, ItemConfig.ID.CARNE_ASSADA], 3)
	_da([ItemConfig.ID.WOOD, ItemConfig.ID.SEED_MANDRA], 12)
	for id in [ItemConfig.ID.IRON_SWORD, ItemConfig.ID.LEATHER_VEST, ItemConfig.ID.WOOD_SHIELD]:
		player.equip_item(id)
	await _aperta(KEY_I)
	tela._botoes["item:%d" % ItemConfig.ID.SHORT_BOW].grab_focus()
	await _foto(pasta + "/1_mochila.png")
	await _aperta(KEY_I)
	_esvazia()
	player.money = 0
	await _aperta(KEY_I)
	await _foto(pasta + "/2_vazia.png")
