extends Node
# Variação de item (ItemConfig.chave): contar, gastar, missão, vender, vestir, chão,
# herança e save. Com --fotos=<pasta> (e janela), fotografa a telinha de escolha.
# Se houver um slot_1.json (CÓPIA de um save antigo) na pasta, abre ele também.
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
	_precos()
	_save_de_verdade()
	GameData.current_slot = 0
	QuestDB.reload_all(true, ["res://tests/missoes/"])      # os dados de verdade e as missões só de teste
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
	var fotos := args.filter(func(a): return a.begins_with("--fotos="))
	if not fotos.is_empty():
		await _foto(str(fotos[0]).trim_prefix("--fotos="))
		get_tree().quit()
		return
	_gasto()
	await _mochila()
	_loja()
	await _tela()
	await _caminhos()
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

func _precos() -> void:
	var v := ShopConfig.VALUE[CHIFRE] as int
	for par in [["", 1], ["trabalhada", 6], ["eter", 10], ["perfeita", 25], ["caos", 8]]:
		var k = _k(CHIFRE, par[0])
		_check("preço %s: %dx a comum, compram pela metade" % [ItemConfig.item_name(k), par[1]],
			ShopConfig.buy_price(k, "brasa") == v * int(par[1]) and ShopConfig.sell_price(k, "brasa") == maxi(1, v * int(par[1]) / 2)
			and Heranca.valor(k) == v * int(par[1]), [ShopConfig.buy_price(k, "brasa"), Heranca.valor(k)])
	var fam: Dictionary = ItemConfig.dados_variacoes().familias
	_check("8 famílias, só Lã e Pena sem Caos", fam.size() == 8 and fam.keys().filter(func(f): return not fam[f].has("caos")) == ["LA", "PENA"]
		and ItemConfig.item_name(_k(ItemConfig.ID.PENA, "eter")) == "Pena que não assenta" and ItemConfig.item_name(_k(ItemConfig.ID.GOSMA, "caos")) == "Fel", fam.keys())
	var eter = _k(CHIFRE, "eter")
	var caos = _k(CHIFRE, "caos")
	var coada = _k(ItemConfig.ID.GOSMA, "trabalhada")
	var orvalho = _k(COURO, "eter")
	_check("mercador leva o especial pelo preço da comum", is_same(ShopConfig.como_ve("merchant", eter), CHIFRE)
		and is_same(ShopConfig.como_ve("merchant", caos), CHIFRE) and is_same(ShopConfig.como_ve("merchant", CHIFRE), CHIFRE))
	_check("loja de magia: Éter e Caos de qualquer família", is_same(ShopConfig.como_ve("magia", orvalho), orvalho)
		and is_same(ShopConfig.como_ve("magia", caos), caos) and ShopConfig.como_ve("magia", COURO) == null)
	_check("ferreiro conhece o couro dele e recusa o Caos", is_same(ShopConfig.como_ve("blacksmith", orvalho), orvalho)
		and ShopConfig.como_ve("blacksmith", _k(COURO, "caos")) == null and ShopConfig.como_ve("blacksmith", eter) == null)
	_check("curandeira quer a peçonha coada", is_same(ShopConfig.como_ve("healer", coada), coada)
		and ShopConfig.como_ve("healer", ItemConfig.ID.GOSMA) == null)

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
	var plano := {int(CHIFRE): {CHIFRE: 2, refinado: 1}}
	_check("entrega gasta o marcado, e só ele", player.entrega(plano, player.remove_item.bind(CHIFRE, 3)) \
		and player.item_count(CHIFRE) == 0 and player.item_count(refinado) == 1 and player.item_count(eter) == 1, player.inventory)
	_check("o registro guarda a variação entregue", PlayerLog.recent(9, "entregou").any(func(e): return str(e.d.get("variacao", "")) == "trabalhada"))
	_check("fora da entrega, especial não sai", not player.remove_item(CHIFRE, 1) and player.item_total(CHIFRE) == 2)

	_zera()
	player.collect_item(eter, 2)
	var obj := {"type": "collect", "item": "CHIFRES", "qty": 2}
	_check("objetivo de missão conta a especial", world.quests.objective_done("", obj, {}) \
		and world.quests.objective_progress("", obj) == [2, 2])
	_check("condição de missão conta a especial", DialogueRules.check({"player_has": {"CHIFRES": 2}}, {"_player": player}))
	world.quests.apply({"money": 0, "take": {"CHIFRES": 2}})
	_check("sem perguntar, missão não leva especial", player.item_total(CHIFRE) == 2, player.inventory)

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
	var preco := Relacoes.preco(mgr, npc.def, orvalho, false)
	var antes := player.money
	_check("vende a escolhida e só ela, pelo preço dela", mgr.shop_sell(npc, orvalho) and player.item_count(orvalho) == 0 and player.item_count(COURO) == 1
		and player.money - antes == preco, [preco, player.money - antes])
	npc.free()

func _painel() -> EscolhaItens:
	await get_tree().process_frame
	return EscolhaItens.aberta(get_tree())

func _tela() -> void:
	var couro := int(COURO)
	var orvalho = _k(COURO, "eter")
	var curtido = _k(COURO, "trabalhada")
	_zera()
	player.collect_item(COURO, 3)
	player.collect_item(orvalho, 2)
	var plano = await EscolhaItens.escolhe(player, {couro: 3})
	_check("comuns bastam: não abre nada", plano == {} and EscolhaItens.aberta(get_tree()) == null and not get_tree().paused)
	_check("sem o bastante nem somando: não abre", await EscolhaItens.escolhe(player, {couro: 6}) == {})

	_zera()
	player.collect_item(COURO, 1)
	player.collect_item(curtido, 1)
	player.collect_item(orvalho, 2)
	var saiu := []
	var pede := func(): saiu.append(await EscolhaItens.escolhe(player, {couro: 3}))
	pede.call()
	var tela := await _painel()
	_check("faltam comuns: abre, com o jogo parado", tela != null and get_tree().paused)
	_check("as comuns já vêm marcadas", tela.marcado == {COURO: 1} and not tela.completo(), tela.marcado)
	var nomes := ""
	for n in tela.find_children("*", "Label", true, false):
		nomes += n.text + "|"
	_check("mostra as variações que ele tem", "Couro curtido" in nomes and "Couro de orvalho" in nomes and "Couro: 1 de 3" in nomes, nomes)
	tela.confirma()
	_check("incompleta não confirma", EscolhaItens.aberta(get_tree()) == tela and tela._botoes.entregar.disabled)
	tela._botoes["tem:%s" % orvalho].pressed.emit()
	tela._botoes["tem:%s" % orvalho].pressed.emit()
	tela._botoes["tem:%s" % curtido].pressed.emit()
	_check("não passa do que foi pedido", tela.completo() and tela.marcado == {COURO: 1, orvalho: 2}, tela.marcado)
	tela._botoes["vai:%s" % orvalho].pressed.emit()
	tela._botoes["tem:%s" % curtido].pressed.emit()
	_check("tira e põe outra", tela.marcado == {COURO: 1, orvalho: 1, curtido: 1}, tela.marcado)
	tela._botoes.desistir.pressed.emit()
	await get_tree().process_frame
	_check("desistir não gasta", saiu == [null] and player.item_total(COURO) == 4 and not get_tree().paused, saiu)

	saiu.clear()
	pede.call()
	tela = await _painel()
	var esc := InputEventAction.new()
	esc.action = "ui_cancel"
	esc.pressed = true
	Input.parse_input_event(esc)
	await get_tree().process_frame
	await get_tree().process_frame
	_check("Esc (e o B do controle) desiste, sem abrir o menu", saiu == [null] and not world.get_node("PauseMenu").visible, saiu)

	saiu.clear()
	pede.call()
	tela = await _painel()
	tela.poe(curtido)
	tela.poe(orvalho)
	tela.confirma()
	await get_tree().process_frame
	_check("confirmar devolve o escolhido", saiu == [{couro: {COURO: 1, curtido: 1, orvalho: 1}}], saiu)
	player.entrega(saiu[0], player.remove_item.bind(couro, 3))
	_check("e gasta só o escolhido", player.item_count(orvalho) == 1 and player.item_total(COURO) == 1, player.inventory)

# A telinha com os nomes mais compridos
func _foto(pasta: String) -> void:
	DirAccess.make_dir_recursive_absolute(pasta)
	_zera()
	var pena := int(ItemConfig.ID.PENA)
	player.collect_item(pena, 1)
	for par in [["trabalhada", 2], ["eter", 3], ["perfeita", 1]]:
		player.collect_item(_k(pena, par[0]), par[1])
	var pede := func(): await EscolhaItens.escolhe(player, {pena: 4})
	pede.call()
	var tela := await _painel()
	tela.poe(_k(pena, "eter"))
	await _pausa(0.5)
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(pasta.path_join("escolha.png"))
	tela.desiste()

# Responde à telinha que o caminho abriu (false = desiste). Devolve se ela abriu
func _responde(confirma: bool) -> bool:
	var tela := await _painel()
	if tela == null:
		return false
	if confirma:
		for k in tela._chaves():
			for i in player.item_count(k):
				tela.poe(k)
		tela.confirma()
	else:
		tela.desiste()
	await _pausa(0.3)
	return true

# Os cinco caminhos: desistir não gasta nada; confirmar gasta o escolhido
func _caminhos() -> void:
	var mgr = world.npc_manager
	var npc: VillagerNpc = null
	for n in mgr.npcs.values():
		if is_instance_valid(n) and mgr.is_awake(n) and not n.inside:
			npc = n
			break
	DialogueBox.pace = 0.0
	var t: DialogueTopics = mgr.topics()
	var levaram: Dictionary = mgr.vai_levar(npc, "q_pocao_so_pagamento")
	_check("dado de verdade: o tópico, pelo nó a que leva, diz o que vai tirar", levaram == {int(ItemConfig.ID.ERVA_LUAR): 2}, levaram)
	QuestDB.reload_all(false)

	var couro := int(COURO)
	var orvalho = _k(COURO, "eter")
	t.topics["_t_missao"] = {"id": "_t_missao", "label": "Toma.", "repeatable": true, "replies": [{"text": "Certo.", "effects": {"quest": {"money": 0, "take": {"LEATHER": 2}}}}]}
	t.topics["_t_pedido"] = {"id": "_t_pedido", "label": "Trouxe.", "repeatable": true, "fio": "entrega"}

	# 1. missão na conversa; 2. pedido de morador
	for caso in [["missão na conversa", "_t_missao"], ["pedido de morador", "_t_pedido"]]:
		for vai in [false, true]:
			_zera()
			player.collect_item(orvalho, 2)
			npc.state.flags["request"] = {"item": couro, "qty": 2, "day": mgr.day_number()}
			player.global_position = npc.global_position + Vector2(20, 0)
			mgr.dialogue.open(npc)
			await _pausa(0.3)
			mgr.dialogue._fill([t.topics[caso[1]]])
			mgr.dialogue.choose(0)
			var abriu := await _responde(vai)
			if vai:
				_check("%s: confirmar gasta o escolhido" % caso[0], abriu and player.item_total(COURO) == 0, player.inventory)
			else:
				_check("%s: desistir não gasta e as opções ficam" % caso[0], abriu and player.item_count(orvalho) == 2
					and mgr.dialogue.options_visible() and npc.state.flags.request.qty == 2, player.inventory)
			mgr.dialogue.close()

	# 3. missão: objeto do chão
	for vai in [false, true]:
		_zera()
		player.collect_item(orvalho, 2)
		var obj := QuestInteract.new()
		obj.spec = {"id": "teste", "needs": {"LEATHER": 2}, "consume": true}
		world.add_child(obj)
		obj.work_done(player)
		var abriu := await _responde(vai)
		_check("objeto do chão: " + ("confirmar gasta" if vai else "desistir deixa como estava"),
			abriu and player.item_total(COURO) == (0 if vai else 2) and bool(obj.spec.get("done", false)) == vai, [obj.spec, player.inventory])
		obj.queue_free()

	# 4. presente
	for vai in [false, true]:
		_zera()
		player.collect_item(orvalho, 1)
		var lugar := GiftSpot.new()
		lugar.mgr = mgr
		lugar.povo = "ferrugem"
		lugar.vila = npc.def.village
		world.add_child(lugar)
		lugar.work_done(player)
		var abriu := await _responde(vai)
		_check("presente: " + ("confirmar gasta" if vai else "desistir não gasta"), abriu and player.item_total(COURO) == (0 if vai else 1), player.inventory)
		lugar.queue_free()

	# 5. túmulo (nenhuma oferta tem nome de variação hoje; a regra é a mesma)
	var flor = _k(int(Tumulo.dados().ofertas[0]), "eter")
	for vai in [false, true]:
		_zera()
		player.collect_item(flor, 1)
		var cova := Tumulo.new()
		cova.mgr = mgr
		cova.global_position = player.global_position + Vector2(400, 0)
		world.add_child(cova)
		cova._muda(0)
		cova._lido = mgr.day_number()
		cova.work_done(player)
		var abriu := await _responde(vai)
		_check("túmulo: " + ("confirmar deixa" if vai else "desistir não gasta"), abriu and player.item_total(flor) == (0 if vai else 1)
			and (cova.oferta() != 0) == vai, [player.inventory, cova.oferta()])
		cova.queue_free()

	# 6. troca de herança
	for vai in [false, true]:
		_zera()
		player.collect_item(orvalho, 1)
		var graveto := int(ItemConfig.ID.GRAVETO)
		var e := {"item": graveto, "qtd": 1, "vida": 1, "nome": "Antes", "vila": npc.def.village, "dono": npc.def.id, "missao": true, "sei": ""}
		Heranca.todas().append(e)
		var oferta: int = mgr.flow.heranca._oferta(e)
		var fio := "heranca:trocar:1:%d:%d" % [graveto, oferta]
		t.topics["_t_troca"] = {"id": "_t_troca", "label": "Troco.", "repeatable": true, "fio": fio}
		player.global_position = npc.global_position + Vector2(20, 0)
		mgr.dialogue.open(npc)
		await _pausa(0.3)
		mgr.dialogue._fill([t.topics["_t_troca"]])
		mgr.dialogue.choose(0)
		var abriu := await _responde(vai)
		_check("herança: " + ("confirmar troca" if vai else "desistir não gasta"), oferta == couro and abriu
			and player.item_count(orvalho) == (0 if vai else 1) and player.item_count(graveto) == (1 if vai else 0), [oferta, player.inventory])
		mgr.dialogue.close()
		Heranca.todas().erase(e)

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
