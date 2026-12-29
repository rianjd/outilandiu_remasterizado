extends Node
# Variação de item (ItemConfig.chave): contar, gastar, missão, vender, vestir, chão,
# herança e save. Se houver um slot_1.json (CÓPIA de um save antigo) na pasta, abre ele também.
#   godot --headless --path . res://tests/ItensRegras.tscn -- --saves-dir=<pasta nova>

const COURO := ItemConfig.ID.LEATHER
const CHIFRE := ItemConfig.ID.CHIFRES
const ESPADA := ItemConfig.ID.IRON_SWORD

var world: Node
var player: Player
var ok := 0
var fail := 0

func _ready() -> void:
	var args := Array(OS.get_cmdline_user_args())
	if not args.any(func(a): return a.begins_with("--saves-dir=")):
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(1)
		return
	_chaves()
	_save_de_verdade()
	GameData.current_slot = 0
	GameData.new_game(0, "Teste", "dude")
	world = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child.call_deferred(world)
	await get_tree().process_frame
	while not world.npc_manager.loaded:
		await get_tree().process_frame
	player = world.get_node("Player")
	world.enemy_spawner.spawn_timer.stop()
	player.take_damage_filter = func(_d): return false
	await _pausa(1.0)
	_gasto()
	await _mochila()
	_loja()
	await _chao()
	_heranca()
	_save()
	print("ITENS ", ok, " OK ", fail, " FAIL")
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

func _k(t: int, v := "") -> Variant:
	return ItemConfig.chave(t, v)

func _zera() -> void:
	player.equip.clear()
	player.inventory.clear()

func _chaves() -> void:
	var eter = _k(CHIFRE, "eter")
	_check("só o número é a comum", is_same(_k(CHIFRE), CHIFRE) and is_same(_k(CHIFRE, "comum"), CHIFRE) \
		and is_same(ItemConfig.chave(float(CHIFRE)), CHIFRE) and is_same(ItemConfig.chave(str(CHIFRE)), CHIFRE))
	_check("tipo e variação", eter == "%d:eter" % CHIFRE and ItemConfig.tipo(eter) == CHIFRE and ItemConfig.variacao_de(eter) == "eter" \
		and ItemConfig.variacao_de(CHIFRE) == "" and ItemConfig.chave(ItemConfig.no_id(eter)) == eter, eter)
	_check("nomes do desenho", ItemConfig.item_name(eter) == "Chifre do Éter" and ItemConfig.item_name(_k(COURO, "trabalhada")) == "Couro curtido" \
		and ItemConfig.item_name(CHIFRE) == "Chifres" and ItemConfig.item_name(_k(ESPADA, "eter")) == ItemConfig.item_name(ESPADA))
	var b := ItemConfig.bolsa_de({str(CHIFRE): 3.0, eter: 1.0})
	_check("mochila de save: chaves e inteiros", b.size() == 2 and is_same(b.get(CHIFRE), 3) and is_same(b.get(eter), 1), b)
	_check("registro guarda o número e a variação", ItemConfig.registro(CHIFRE) == {"item": CHIFRE} \
		and ItemConfig.registro(eter) == {"item": CHIFRE, "variacao": "eter"})

# Só em cópia: o teste lê, nunca grava por cima deste arquivo
func _save_de_verdade() -> void:
	var cru := SaveManager.read_slot(1)
	if cru.is_empty():
		print("(sem slot_1.json copiado: save de verdade não testado nesta rodada)")
		return
	SaveManager.load_game(1)
	var inv: Dictionary = cru.get("inventory", {})
	var errados := inv.keys().filter(func(k): return int(GameData.player_inventory.get(int(k), 0)) != int(inv[k]) and int(inv[k]) > 0)
	_check("save de verdade: mochila igual, tudo comum (%d itens)" % inv.size(), not inv.is_empty() and errados.is_empty() \
		and GameData.player_inventory.keys().all(func(k): return k is int), [errados, GameData.player_inventory])
	var eq: Dictionary = cru.get("equip", {})
	_check("save de verdade: equipado igual", eq.keys().all(func(s): return is_same(GameData.player_equip.get(s), int(eq[s]))),
		[eq, GameData.player_equip])

func _gasto() -> void:
	_zera()
	var eter = _k(CHIFRE, "eter")
	var refinado = _k(CHIFRE, "trabalhada")
	player.collect_item(CHIFRE, 2)
	player.collect_item(eter)
	player.collect_item(refinado, 2)
	_check("ganha e conta por chave", player.item_count(CHIFRE) == 2 and player.item_count(eter) == 1 \
		and player.item_count(refinado) == 2 and player.item_total(CHIFRE) == 5, player.inventory)
	_check("sem escolher não gasta especial", not player.remove_item(CHIFRE, 3) and player.item_total(CHIFRE) == 5)
	_check("escolhida sai", player.remove_item(eter, 1) and player.item_count(eter) == 0 and player.item_count(CHIFRE) == 2)
	player.collect_item(eter)
	_check("missão gasta a mais comum primeiro", player.remove_item(CHIFRE, 3, true) and player.item_count(CHIFRE) == 0 \
		and player.item_count(refinado) == 1 and player.item_count(eter) == 1, player.inventory)
	_check("missão com só especial aceita", player.remove_item(CHIFRE, 2, true) and player.item_total(CHIFRE) == 0, player.inventory)
	_check("missão sem o bastante não gasta", not player.remove_item(CHIFRE, 1, true))

	player.collect_item(eter, 2)
	var obj := {"type": "collect", "item": "CHIFRES", "qty": 2}
	_check("objetivo de missão conta a especial", world.quests.objective_done("", obj, {}) \
		and world.quests.objective_progress("", obj) == [2, 2])
	_check("condição de missão conta a especial", DialogueRules.check({"player_has": {"CHIFRES": 2}}, {"_player": player}))
	world.quests.apply({"money": 0, "take": {"CHIFRES": 2}})
	_check("missão entrega pela chave", player.item_total(CHIFRE) == 0, player.inventory)

func _mochila() -> void:
	_zera()
	var menu = world.get_node("PauseMenu")
	var tela: EquipmentPanel = menu.equipment
	var curtido = _k(COURO, "trabalhada")
	var orvalho = _k(COURO, "eter")
	player.collect_item(orvalho)
	player.collect_item(CHIFRE)
	player.collect_item(curtido)
	player.collect_item(COURO, 4)
	menu.abre_mochila()
	await get_tree().process_frame
	var l := tela.itens()
	var couros := l.filter(func(k): return ItemConfig.tipo(k) == COURO)
	_check("linhas separadas, juntas, a comum primeiro", couros == [COURO, curtido, orvalho] \
		and l.find(orvalho) - l.find(COURO) == 2 and l.size() == 4, l)
	var nomes := ""
	for n in tela._itens.find_children("*", "Label", true, false):
		nomes += n.text + "|"
	_check("linha com o nome da variação", "Couro curtido" in nomes and "Couro de orvalho" in nomes, nomes)
	tela._aponta("item:%s" % orvalho)
	var det := ""
	for n in tela._detalhe.find_children("*", "Label", true, false):
		det += n.text + "|"
	_check("detalhe da especial", "Couro de orvalho" in det, det)
	menu._fecha_mochila()

	# vestir e tirar com variação
	var espada = _k(ESPADA, "eter")
	_zera()
	player.collect_item(espada)
	_check("ganhar veste a chave", is_same(player.equipped_key("weapon"), espada) and player.equipped("weapon") == ESPADA, player.equip)
	player.unequip("weapon")
	_check("tirar", player.equipped("weapon") == 0 and player.item_count(espada) == 1)
	_check("a comum não está na mochila", not player.equip_item(ESPADA) and player.equip_item(espada), player.equip)
	menu.abre_mochila()
	await get_tree().process_frame
	tela._botoes["item:%s" % espada].pressed.emit()
	await get_tree().process_frame
	_check("clique na linha da variação tira", player.equipped("weapon") == 0, player.equip)
	menu._fecha_mochila()
	_zera()
	var assada := int(ItemConfig.ID.CARNE_ASSADA)
	var carne = _k(assada, "eter")
	player.collect_item(carne)
	player.hungry_percentage = 10.0
	player.come()
	_check("F não come a especial", player.item_count(carne) == 1)
	player.come(carne)
	_check("come a escolhida", player.item_count(carne) == 0 and player.hungry_percentage > 10.0)

func _loja() -> void:
	_zera()
	var mgr = world.npc_manager
	var npc := VillagerNpc.new()
	for vid in mgr.villages:
		for d in mgr.living(vid):
			if npc.def == null and COURO in ShopConfig.of(d).get("buys", []):
				npc.def = d
				npc.state = mgr.state(d.id)
	if npc.def == null:
		_check("há quem compre couro", false)
		return
	var orvalho = _k(COURO, "eter")
	player.collect_item(COURO, 1)
	player.collect_item(orvalho, 1)
	var quer: Dictionary = mgr.shop_wants(npc)
	_check("loja lista cada variação", quer.get(COURO) == 1 and quer.get(orvalho) == 1, quer)
	_check("vende a escolhida e só ela", mgr.shop_sell(npc, orvalho) and player.item_count(orvalho) == 0 and player.item_count(COURO) == 1)
	npc.free()

func _chao() -> void:
	_zera()
	var orvalho = _k(COURO, "eter")
	world.spawn_drop(player.global_position, orvalho, 2)
	await _pausa(1.0)
	_check("cai no chão e é pego com a variação", player.item_count(orvalho) == 2 and player.item_count(COURO) == 0, player.inventory)

func _heranca() -> void:
	_zera()
	var orvalho = _k(COURO, "eter")
	player.collect_item(orvalho, 2)
	player.collect_item(COURO, 1)
	var bolsa := Heranca.bolsa(player)
	_check("herança leva as duas", bolsa.get(orvalho) == 2 and bolsa.get(COURO) == 1, bolsa)
	# como volta do save: a chave é texto e a comum vira número quebrado
	for k in [orvalho, float(COURO)]:
		var e := {"item": k, "qtd": 2, "vida": 1, "nome": "Antes", "vila": "brasa", "dono": "", "missao": false, "sei": ""}
		Heranca.todas().append(e)
		_zera()
		var npc := VillagerNpc.new()
		npc.def = world.npc_manager.living("brasa")[0]
		Heranca.devolve(world.npc_manager, e, npc, "pediu")
		_check("herança devolve %s" % ItemConfig.item_name(k), player.item_count(ItemConfig.chave(k)) == 2, player.inventory)
		npc.free()

func _save() -> void:
	_zera()
	var orvalho = _k(COURO, "eter")
	var espada = _k(ESPADA, "perfeita")
	player.collect_item(orvalho, 2)
	player.collect_item(COURO, 7)
	player.collect_item(espada)
	var antes: Dictionary = player.inventory.duplicate()
	_check("salva", SaveManager.save_game(player))
	GameData.player_inventory = {}
	GameData.player_equip = {}
	SaveManager.load_game(0)
	_check("save novo lê de volta sem perder", GameData.player_inventory == antes and is_same(GameData.player_equip.get("weapon"), espada),
		[GameData.player_inventory, GameData.player_equip])
	# save antigo: chaves texto e números quebrados, sem variação
	var d := SaveManager.read_slot(0)
	d.inventory = {str(COURO): 5.0, str(ESPADA): 1.0}
	d.equip = {"weapon": float(ESPADA)}
	SaveManager.write_slot(2, d)
	SaveManager.load_game(2)
	_check("save antigo vira comum", GameData.player_inventory == {int(COURO): 5, int(ESPADA): 1} \
		and is_same(GameData.player_equip.get("weapon"), int(ESPADA)), [GameData.player_inventory, GameData.player_equip])
