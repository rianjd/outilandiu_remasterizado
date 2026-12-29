extends Node
# Mina de Brasa no formato missão dúvida, no jogo de verdade, com quadros: as três anotações, a
# missão que só começa ao chegar à mina, a porta como saída sem a Brida, pular tudo, save no meio.
# Mais: as 14 descobertas de bicho (nascem ao ver, a pergunta tem quem sabe e quem não sabe).
# Sai 1 se algo falhar.
#   godot --headless --path . res://tests/MinaProva.tscn -- --saves-dir=<pasta nova>

const Q := "sombras_mina"
var world: Node
var player: Node2D
var ok := 0
var fail := 0

func _ready() -> void:
	if not Array(OS.get_cmdline_user_args()).any(func(a): return a.begins_with("--saves-dir=")):
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(1)
		return
	GameData.current_slot = 0
	await _mundo()
	_bichos()
	await _caminho_inteiro()
	await _pulando()
	await _brida_morta()
	await _saves()
	_save_antigo()
	await _mapa()
	await _manchas()
	await _final_doran(false)
	await _final_doran(true)
	await _porta_desce()
	await _criaturas()
	await _pensamentos()
	await _nivel_la_dentro()
	await _outra_vida()
	await _pes_descobertos()
	print("MINA ", ok, " OK ", fail, " FAIL")
	get_tree().quit(1 if fail else 0)

func _check(nome: String, cond: bool, extra = "") -> void:
	if cond:
		ok += 1
		print("[OK]   ", nome)
	else:
		fail += 1
		print("[FAIL] ", nome, " ", str(extra).left(400))

func _mundo() -> void:
	world = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child.call_deferred(world)
	await get_tree().process_frame
	while not world.npc_manager.loaded:
		await get_tree().process_frame
	player = world.get_node("Player")
	world.enemy_spawner.spawn_timer.stop()
	player.take_damage_filter = func(_d): return false
	await _pausa(1.0)

func _pausa(s: float) -> void:
	await get_tree().create_timer(s).timeout

func _hora(h: float) -> void:
	world.day_night.freeze_hour = h
	world.day_night.set_hour(h)
	await _pausa(1.0)

func _vai(p: Vector2) -> void:
	player.global_position = p
	await _pausa(2.0)

func mina() -> Vector2:
	var r: Dictionary = QuestDB.get_quest(Q).triggers[0].reach
	return Vector2(r.x, r.y)

func no() -> String:
	return str(GameData.quests.get(Q, {}).get("node", ""))

func estado() -> String:
	return str(GameData.quests.get(Q, {}).get("status", "none"))

func duvidas() -> Array:
	return Discovery.em_ordem("curiosidade")

func zera() -> void:
	for n in get_tree().get_nodes_in_group("interactables"):
		if n is QuestInteract:
			n.free()
	GameData.quests.clear()
	GameData.knows.clear()
	GameData.player_tags.clear()
	GameData.discoveries = Discovery.VAZIO.duplicate(true)
	GameData.life = 1

func _morador(id: String) -> VillagerNpc:
	var mgr: NpcManager = world.npc_manager
	var d: NpcDef = mgr.def_of(id)
	var n := mgr.force_spawn(d, player.global_position + Vector2(60, 0))
	n.state.trust = 20
	n.state.relation_to_player = 40
	return n

func _porta() -> QuestInteract:
	for n in get_tree().get_nodes_in_group("interactables"):
		if n is QuestInteract and n.qid == Q and str(n.spec.get("id", "")) == "porta_entrada":
			return n
	return null

# examina a porta como o jogador: chega perto, vê que pode, e o trabalho termina
func _examina() -> bool:
	var porta := _porta()
	if porta == null:
		return false
	player.global_position = porta.global_position + Vector2(0, 6)
	await _pausa(0.4)
	if not porta.can_interact(player):
		return false
	porta.work_done(player)
	await _pausa(1.0)
	return true

func _caminho_inteiro() -> void:
	zera()
	await _hora(22.0)
	var mgr: NpcManager = world.npc_manager
	await _vai(mina() + Vector2(0, 600))
	var brida := _morador("brasa_brida")
	mgr.learn("luz_mina_velha")
	var ids: Array = mgr.flow.menu(brida).map(func(t): return str(t.id))
	_check("já ouviu o boato: Brida ainda fala da luz", "q_mina_ja_ouviu" in ids and not "q_mina_chamada" in ids, ids)
	zera()
	_check("brida oferece a luz", "q_mina_chamada" in mgr.flow.menu(brida).map(func(t): return str(t.id)))
	mgr.run_topic(brida, "q_mina_chamada")
	_check("q_mina_chamada ensina a luz e NÃO inicia a missão", GameData.knows.has("luz_mina_velha") and estado() == "none", [estado(), GameData.knows.keys()])
	_check("anotação 1: a luz do morro", duvidas() == ["luz_morro"], duvidas())
	mgr.learn("rio_brasa_estranho")
	_check("anotação 2: o rio escuro", duvidas() == ["luz_morro", "rio_escuro"], duvidas())
	mgr.learn("marcas_carroca")
	_check("anotação 3: a roda na lama", duvidas() == ["luz_morro", "rio_escuro", "roda_na_lama"], duvidas())
	_check("anotar não começa missão", estado() == "none", estado())
	await _vai(mina())
	_check("chegar à mina começa a missão em mina_encontrada", estado() == "active" and no() == "mina_encontrada", [estado(), no()])
	_check("a porta aparece em mina_encontrada", _porta() != null)
	_check("a missão começada não anota nada a mais", duvidas().size() == 3, duvidas())
	_check("examinar a porta leva a investigar_mina", await _examina() and no() == "investigar_mina", [estado(), no()])

func _pulando() -> void:
	zera()
	await _vai(mina() + Vector2(0, 600))
	await _vai(mina())
	_check("pulando: a missão abre sem anotação", estado() == "active" and no() == "mina_encontrada" and duvidas().is_empty(), [no(), duvidas()])
	var mgr: NpcManager = world.npc_manager
	mgr.learn("luz_mina_velha")
	mgr.learn("rio_brasa_estranho")
	mgr.learn("marcas_carroca")
	_check("pulando: o que ouve depois não vira anotação", duvidas().is_empty(), duvidas())
	var brida := _morador("brasa_brida")
	_check("missão começada: Brida não oferece q_mina_chamada", not "q_mina_chamada" in mgr.flow.menu(brida).map(func(t): return str(t.id)))
	_check("pulando: porta leva a investigar_mina", await _examina() and no() == "investigar_mina", no())

func _brida_morta() -> void:
	zera()
	world.npc_manager.die("brasa_brida", "teste")
	await _vai(mina() + Vector2(0, 600))
	await _vai(mina())
	_check("Brida morta: a missão abre", estado() == "active" and no() == "mina_encontrada", [estado(), no()])
	_check("Brida morta: a porta destrava a missão", await _examina() and no() == "investigar_mina", no())

func _recarrega() -> void:
	SaveManager.save_game(player)
	world.free()
	GameData.quests.clear()
	GameData.discoveries = Discovery.VAZIO.duplicate(true)
	_check("carregou o save", SaveManager.load_game(0))
	await _mundo()

func _saves() -> void:
	zera()
	await _vai(mina() + Vector2(0, 600))
	world.npc_manager.learn("luz_mina_velha")
	world.quests.start(Q)
	await _pausa(0.5)
	_check("save: começa em ouvir_brida", no() == "ouvir_brida", no())
	var antes := duvidas()
	await _recarrega()
	_check("save em ouvir_brida abre igual", estado() == "active" and no() == "ouvir_brida" and duvidas() == antes, [estado(), no(), duvidas()])
	await _vai(mina())
	_check("depois de carregar, chegar à mina leva a investigar_mina", no() == "investigar_mina", no())
	await _recarrega()
	_check("save em investigar_mina abre igual", estado() == "active" and no() == "investigar_mina", [estado(), no()])
	zera()
	world.quests.start(Q, null, "mina_encontrada")
	await _pausa(0.5)
	await _recarrega()
	_check("save em mina_encontrada: a porta volta e leva adiante", _porta() != null and await _examina() and no() == "investigar_mina", [no(), _porta() != null])

# save de antes das dúvidas, com a missão em andamento: nada é anotado nem avisado
func _save_antigo() -> void:
	zera()
	var log: ActivityLogger = world.get_node("ActivityLogger")
	log._avisos.clear()
	for f in ["luz_mina_velha", "rio_brasa_estranho", "marcas_carroca"]:
		GameData.knows[f] = {"day": 1, "from": "", "vida": 1}
	GameData.quests[Q] = {"status": "active", "node": "investigar_mina"}
	Discovery.calado()
	_check("save antigo com a missão andando: nenhuma anotação nasce", duvidas().is_empty() and log._avisos.is_empty(), [duvidas(), log._avisos])
	GameData.quests.clear()
	Discovery.calado()
	_check("save antigo sem a missão: entra calado, sem aviso", not duvidas().is_empty() and log._avisos.is_empty(), [duvidas(), log._avisos])
	zera()

# O "+" do diário: o pensamento segue o progresso, fechado por padrão, sem vazar opcional
func _tecla_h() -> void:
	var e := InputEventKey.new()
	e.physical_keycode = KEY_H
	e.pressed = true
	Input.parse_input_event(e)
	await _pausa(0.2)

func _textos(n: Node) -> Array:
	var r: Array = []
	for c in n.get_children():
		if c.is_queued_for_deletion():
			continue
		if c is Label:
			r.append(c.text)
		r.append_array(_textos(c))
	return r

func _aberturas() -> int:
	return int(PlayerLog.count("pensamento"))

func _pensamentos() -> void:
	zera()
	await _vai(mina() + Vector2(0, 600))
	var qs: QuestSystem = world.quests
	var j: QuestJournal = world.find_children("*", "QuestJournal", true, false)[0]
	qs.start(Q)
	await _pausa(0.6)
	var n := qs.current_node(Q)
	var ela := "Ela falou do Osvaldo"
	var tome := "Quem viu a luz foi o Tomé"
	# o "+" do passo da mina fica de fora aqui: primeiro só o do nó
	var passo_mina: Dictionary = n.objectives.filter(func(o): return o.id == "mina")[0]
	var da_mina: Array = passo_mina.pensamentos
	passo_mina.erase("pensamentos")
	await _pausa(0.6)
	_check("pensamento antes de falar com Osvaldo", qs.pensamento(Q, n).begins_with(ela), qs.pensamento(Q, n))
	_check("canto: '+ H', fechado", "+ H" in _textos(j._tracker) and not _textos(j._tracker).any(func(t): return t.begins_with(ela)), _textos(j._tracker))
	var antes := _aberturas()
	await _tecla_h()
	_check("H abre no canto e vira '-'", "- H" in _textos(j._tracker) and _textos(j._tracker).any(func(t): return t.begins_with(ela)), _textos(j._tracker))
	var log: Dictionary = GameData.player_log[-1]
	_check("abrir grava no PlayerLog (missão, nó)", _aberturas() == antes + 1 and log.t == "pensamento" and log.d == {"quest": Q, "node": "ouvir_brida"}, log)
	await _tecla_h()
	_check("H fecha sem gravar de novo", "+ H" in _textos(j._tracker) and _aberturas() == antes + 1, _aberturas())
	await _tecla_h()
	GameData.quests[Q].obj["osvaldo"] = true
	await _pausa(0.8)
	_check("falou com Osvaldo: muda para o Tomé", qs.pensamento(Q, n).begins_with(tome), qs.pensamento(Q, n))
	_check("o passo mudou: começa fechado", "+ H" in _textos(j._tracker) and not _textos(j._tracker).any(func(t): return t.begins_with(tome)), _textos(j._tracker))
	GameData.quests[Q].obj["tome"] = true
	await _pausa(0.8)
	_check("falou com os dois: aponta a mina", qs.pensamento(Q, n).begins_with("Já ouvi os dois") and "+ H" in _textos(j._tracker), _textos(j._tracker))
	# opcional escondido com pensamento não aparece; o mostrado (show) ganha o "+"
	GameData.quests[Q].obj.clear()
	var objs: Array = n.objectives
	var de := func(id): return objs.filter(func(o): return o.id == id)[0]
	de.call("tome")["pensamentos"] = [{"text": "SEGREDO"}]
	j.open()
	await _tecla_h()
	_check("opcional escondido não vaza no diário", not "SEGREDO" in _textos(j._journal), _textos(j._journal))
	j.close()
	await _pausa(0.8)
	await _tecla_h()
	_check("opcional escondido não vaza no canto", not "SEGREDO" in _textos(j._tracker), _textos(j._tracker))
	de.call("tome").erase("pensamentos")
	de.call("mina")["pensamentos"] = [{"text": "PASSO"}]
	j._abertos.clear()
	j.open()
	var mais := _textos(j._journal).count("+")
	_check("diário: '+' no nó e no objetivo visível, fechados", mais == 2 and not "PASSO" in _textos(j._journal), mais)
	var botoes := j._detail.get_children().filter(func(c): return c is Button and c.get_index() > 0 and j._detail.get_child(c.get_index() - 1).text == "+")
	botoes[0].pressed.emit()
	_check("diário: clique abre e vira '-'", "-" in _textos(j._journal) and _textos(j._journal).any(func(t): return t.begins_with(ela)), _textos(j._journal))
	await _tecla_h()
	var sc := j._detail.get_parent() as ScrollContainer
	var frase: Label = j._detail.get_children().filter(func(c): return c is Label and c.text == "PASSO")[0]
	_check("diário: a página rola até o pensamento aberto", frase.position.y + frase.size.y <= sc.scroll_vertical + sc.size.y + 1.0, [frase.position.y, sc.scroll_vertical, sc.size.y])
	_check("diário: o rodapé mostra a tecla", "H: pensamento" in j._rodape.text, j._rodape.text)
	_check("diário: H abre os que faltam", "PASSO" in _textos(j._journal) and not "+" in _textos(j._journal), _textos(j._journal))
	j.close()
	passo_mina["pensamentos"] = da_mina
	GameData.quests.clear()
	qs.start(Q, null, "investigar_mina")
	await _pausa(0.6)
	_check("investigar_mina tem o seu", qs.pensamento(Q, qs.current_node(Q)).begins_with("As marcas são de ontem"))
	GameData.quests.clear()
	qs.start(Q, null, "mina_encontrada")
	await _pausa(0.6)
	_check("mina_encontrada: porta ou Brida", qs.pensamento(Q, qs.current_node(Q)).contains("Brida") and "+ H" in _textos(j._tracker), _textos(j._tracker))
	var achada := qs.current_node(Q)
	var dela: Array = achada.pensamentos
	achada.erase("pensamentos")
	await _pausa(0.8)
	_check("nó sem texto: sem '+'", not "+ H" in _textos(j._tracker), _textos(j._tracker))
	achada["pensamentos"] = dela
	# anotação em dúvida usa a mesma função
	zera()
	world.npc_manager.learn("luz_mina_velha")
	var d: Dictionary = Discovery.dados().curiosidade.luz_morro
	d["pensamentos"] = [{"text": "DUVIDA"}]
	j._mode = "achados"
	j.open()
	await _tecla_h()
	_check("anotação em dúvida: abre e grava", "DUVIDA" in _textos(j._journal) and GameData.player_log[-1].d == {"ref": "luz_morro"}, GameData.player_log[-1])
	j.close()
	j._mode = "quests"
	d.erase("pensamentos")
	zera()

# Tomé e Brida entregam o mapa a quem não tem; quem já tem não ganha outro
func _mapa() -> void:
	for caso in [["brasa_tome", "q_mina_rumor", ""], ["brasa_brida", "q_mina_brida_mapa", "ouvir_brida"]]:
		for tem in [0, 1]:
			zera()
			player._set_inventory_count(ItemConfig.ID.MAPA, tem)
			if caso[2] != "":
				world.quests.start(Q, null, caso[2])
			world.npc_manager.run_topic(_morador(caso[0]), caso[1])
			await _pausa(0.3)
			_check("mapa: %s, tinha %d, fica com 1" % [caso[0], tem], player.item_count(ItemConfig.ID.MAPA) == 1, player.item_count(ItemConfig.ID.MAPA))
	zera()

func _manchas() -> void:
	for node in ["ouvir_brida", "investigar_mina", "selar_mina", "fechar_doran"]:
		zera()
		world.quests.start(Q, null, node)
		await _pausa(0.3)
		var areas: Array = world.quests.search_areas(Q)
		_check("mancha no mapa em %s cobre a mina" % node, areas.any(func(a): return a.world.distance_to(mina()) <= float(a.r)), areas)
	zera()

func _acha(id: String) -> QuestInteract:
	for n in get_tree().get_nodes_in_group("interactables"):
		if n is QuestInteract and str(n.spec.get("id", "")) == id:
			return n
	return null

func _bichos_vivos() -> int:
	return get_tree().get_nodes_in_group("enemies").size()

func _laje() -> MineLaje:
	return get_tree().get_first_node_in_group("eter_laje")

func _limpa_mina() -> void:
	for f in ["mina_velha_selada", "mina_portao_aberto", "mina_laje_fechada", "verdade_mina_revelada", "prova_entregue_lider"]:
		GameData.world_flags.erase(f)

# Prefeito manda fechar (com ou sem a Brida viva): morcego, clarão, laje fechada e save
func _final_doran(sem_brida: bool) -> void:
	var tag := "Doran sem a Brida: " if sem_brida else "Doran: "
	zera()
	_limpa_mina()
	var mgr: NpcManager = world.npc_manager
	if sem_brida:
		mgr.die("brasa_brida", "teste")
	await _vai(mina() + Vector2(0, 600))
	world.quests.start(Q, null, "decidir_mina")
	world.quests.apply({"id": Q, "add": {"prova": 1}})
	var doran := _morador("brasa_lider")
	for t in ["q_mina_entregar_lider", "q_mina_doran_livro", "q_mina_doran_rio"]:
		mgr.run_topic(doran, t)
		await _pausa(0.2)
	_check(tag + "a conversa leva a fechar_doran", no() == "fechar_doran" and estado() == "active", [estado(), no()])
	GameData.world_flags["mina_portao_aberto"] = true
	player._set_inventory_count(ItemConfig.ID.TORCH, 1)
	player.equip_item(ItemConfig.ID.TORCH)
	await world.enter_building("mina_velha")
	await _pausa(0.5)
	var laje := _laje()
	_check(tag + "laje aberta, com luz", laje != null and not laje.fechada and laje._luz.energy > 0.0)
	var ponto: Vector2 = world.interior.spot_pos("laje")
	_check(tag + "ponto da laje em (2127, 1211)", ponto.distance_to(world.interior.position + Vector2(2127, 1211)) < 1.0, ponto - world.interior.position)
	var antes := _bichos_vivos()
	if not sem_brida:
		_check("morcego: longe da laje não há cena", laje.morcego == null and not PlayerLog.has_tag("viu:mina_morcego"))
	player.global_position = ponto + Vector2(-30, 14)
	await _pausa(0.3)
	_check(tag + "chegar perto toca o morcego e grava", laje.morcego != null and PlayerLog.has_tag("viu:mina_morcego"))
	await _pausa(9.0)
	_check(tag + "o morcego some e não vira inimigo", laje.morcego == null and _bichos_vivos() == antes, [laje.morcego, _bichos_vivos(), antes])
	player.global_position = ponto + Vector2(-400, 0)
	await _pausa(0.3)
	player.global_position = ponto
	await _pausa(0.3)
	_check(tag + "voltar não repete a cena", laje.morcego == null)
	var sabia: Array = GameData.player_spells.duplicate()
	var it := _acha("fechar_laje")
	_check(tag + "a mão na laje está no ponto novo", it != null and it.global_position.distance_to(ponto) < 1.0 and it.can_interact(player))
	it.interact(player)
	await _pausa(0.4)
	_check(tag + "antes do quadro 'sai' a laje não mexe", not laje.fechada and player.sprite.find_children("*", "EterMao", false, false).size() == 1)
	_check(tag + "olha para a laje", player.direction == "up_right", player.direction)
	await _pausa(0.7)
	_check(tag + "no quadro 'sai' a laje começa a fechar", laje.fechada and laje._anim == "fecha", laje._anim)
	await _pausa(4.0)
	_check(tag + "laje fechada, luz apagada", laje._anim == "fechada" and not laje._luz.visible and bool(GameData.world_flags.get("mina_laje_fechada", false)), [laje._anim, laje._luz.visible, laje._luz.energy, GameData.world_flags.get("mina_laje_fechada"), it.done() if is_instance_valid(it) else "livre"])
	_check(tag + "a missão termina em mina_provada", no() == "mina_provada" and estado() == "done", [estado(), no()])
	_check(tag + "PlayerLog: canalizou na mina", GameData.player_log.any(func(e): return e.t == "canalizou" and e.d == {"ref": "fechar_laje", "quest": Q, "place": "mina_velha"}))
	_check(tag + "não ensina feitiço", GameData.player_spells == sabia, [sabia, GameData.player_spells])
	await world.exit_building()
	if not sem_brida:
		await _recarrega()
		_check("save: laje continua fechada e a cena vista", MineLaje.esta_fechada(MineLaje.dados()) and PlayerLog.has_tag("viu:mina_morcego") and MineSite.is_sealed())
		GameData.world_flags.erase("mina_laje_fechada")       # save de antes da flag da laje
		_check("save antigo com a mina resolvida: laje fechada", MineLaje.esta_fechada(MineLaje.dados()))
	_limpa_mina()

func _porta_desce() -> void:
	zera()
	_limpa_mina()
	GameData.world_flags["mina_portao_aberto"] = true
	var site: MineSite = world.get_node("MineSite")
	site._amount = 1.0
	site._apply()
	await _vai(mina() + Vector2(0, 600))
	world.quests.start(Q, null, "selar_mina")
	await _vai(mina())
	var it := _acha("selar_portao")
	_check("porta: o ponto existe", it != null, [no(), estado(), GameData.quests.get(Q, {}).get("interacts")])
	player.global_position = it.global_position + Vector2(0, 6)
	await _pausa(0.4)
	it.interact(player)
	await _pausa(0.4)
	_check("porta: antes do quadro 'sai' não mexe", site._pieces.find_children("Porta", "Sprite2D", true, false).is_empty() and site._state == "aberta")
	await _pausa(0.9)
	var folha: Array = site._pieces.find_children("Porta", "Sprite2D", true, false)
	_check("porta: descendo por trás do vão", folha.size() >= 1 and folha[0].position.y < 0.0 and folha[0].position.y > -folha[0].texture.get_height(), folha.map(func(f): return f.position.y))
	await _pausa(3.0)
	_check("porta: fechada e a mina selada", site._state == "selada" and MineSite.is_sealed() and no() == "mina_selada", [site._state, no()])
	_check("porta: PlayerLog canalizou", GameData.player_log.any(func(e): return e.t == "canalizou" and e.d.ref == "selar_portao" and e.d.place == "mina"))
	await _recarrega()
	_check("save: porta continua selada", world.get_node("MineSite")._state == "selada" and not MineSite.can_enter())
	_limpa_mina()

# O que a missão marcou no meio do caminho não passa para a vida seguinte
func _outra_vida() -> void:
	const MARCAS := ["mina_portao_aberto", "mina_tocha_pega"]
	var marca := func():
		for f in MARCAS:
			GameData.world_flags[f] = true
	var ficou := func() -> Array: return MARCAS.filter(func(f): return GameData.world_flags.has(f))
	zera()
	_limpa_mina()
	await _vai(mina() + Vector2(0, 600))
	marca.call()
	world.quests.start(Q, null, "investigar_mina")
	_check("outra vida: recomeçar fecha a porta e devolve a tocha", ficou.call().is_empty() and not MineSite.can_enter(), ficou.call())
	marca.call()
	await _recarrega()
	_check("outra vida: save antigo aberto antes da hora se conserta ao carregar", ficou.call().is_empty(), ficou.call())
	world.quests.goto(Q, "combate_mina")
	marca.call()
	await _recarrega()
	_check("outra vida: quem passou pelo nó nesta tentativa fica com a porta aberta", ficou.call() == MARCAS, ficou.call())
	Rebirth._missoes()
	_check("outra vida: renascer apaga a missão e o que ela marcou", estado() == "none" and ficou.call().is_empty(), [estado(), ficou.call()])
	for fim in ["mina_selada", "mina_provada", "mina_vendida"]:
		zera()
		GameData.quests[Q] = {"status": "done", "node": fim, "ending": fim, "path": [fim]}
		marca.call()
		Rebirth._missoes()
		QuestRules.confere_passos()
		_check("outra vida: terminada em %s, nada muda" % fim, ficou.call() == MARCAS, ficou.call())
	zera()
	_limpa_mina()

# Soleira, saia do monte e pé de pedra: de onde se pisa, nada passa na frente dos pés
func _pes_descobertos() -> void:
	const Regras := preload("res://tests/colisao_regras.gd")
	var site: MineSite = world.get_node("MineSite")
	var o := Vector2(MineSite.meta().origin[0], MineSite.meta().origin[1])
	await _vai(o + Vector2(430, 340))
	await get_tree().physics_frame
	var desenho := Regras.desenhos(site._pieces)
	var space: PhysicsDirectSpaceState2D = player.get_world_2d().direct_space_state
	var q := PhysicsShapeQueryParameters2D.new()
	var forma := RectangleShape2D.new()
	forma.size = Regras.CORPO - Vector2(0.4, 0.4)
	q.shape = forma
	q.collision_mask = 1
	var cobertos := []
	for y in range(286, 450, 2):          # da boca para baixo: a frente do morro
		for x in range(60, 580, 4):
			player.global_position = o + Vector2(x, y)
			if not Regras._barra(space, q, player.global_position) and Regras.some(space, desenho, player.global_position):
				cobertos.append(Vector2i(x, y))
	_check("de onde se pisa, a mina não cobre os pés", desenho.size() > 73 and cobertos.is_empty(), [desenho.size(), cobertos.size(), cobertos.slice(0, 12)])

# As 14 descobertas de bicho: o dado de cada uma
var _lista: Array = []

func _bichos() -> void:
	var c: Dictionary = Discovery.dados().curiosidade
	_lista = c.keys().filter(func(id): return c[id].has("ver") and c[id].ver.has("bicho") and id != "sapo_brejo")

func _criaturas() -> void:
	_check("são 14 descobertas de bicho", _lista.size() == 14, _lista.size())
	var assuntos := {}
	for a in DialogueTopics._read("res://data/dialogue/assuntos.json").assuntos:
		assuntos[str(a.id)] = a
	var c: Dictionary = Discovery.dados().curiosidade
	var logger: ActivityLogger = world.get_node("ActivityLogger")
	await _hora(12.0)
	await _hora_certa()
	for id in _lista:
		var tipo: String = c[id].ver.bicho
		zera()
		logger._olhou.clear()
		logger._avisos.clear()
		var casa: Vector2 = player.global_position
		var b: Enemy = world.enemy_spawner.spawn_at(tipo, casa + Vector2(40, 0))
		if b == null:
			_check("%s: nasce o bicho %s" % [id, tipo], false)
			continue
		b.global_position = casa + Vector2(40, 0)
		b.process_mode = Node.PROCESS_MODE_DISABLED
		for i in 3:
			logger._olha()
		_check("%s: ver o bicho anota" % id, duvidas() == [id] and PlayerLog.has_tag("viu:" + id), duvidas())
		b.free()
		var a: Dictionary = assuntos.get(id, {})
		var rs: Array = a.get("camadas", [{}])[0].get("r", [])
		_check("%s: há assunto ligado à anotação" % id, a.get("base", {}).get("intriga", []) == [id], a.get("base", ""))
		_check("%s: resposta de quem sabe" % id, rs.any(func(r): return r.has("when") and not r.get("leigo", false)), rs.size())
		_check("%s: resposta de quem não sabe" % id, rs.any(func(r): return r.get("leigo", false) or not r.has("when")), rs.size())
	zera()

func _hora_certa() -> void:
	PlayerLog.hour = 12.0

# Bicho de missão lá dentro tem o nível da porta da mina, não o do canto do mapa do interior
func _nivel_la_dentro() -> void:
	await world.enter_building("mina_velha")
	await _pausa(0.5)
	var g: Enemy = world.enemy_spawner.spawn_at("goblin", player.global_position + Vector2(60, 0), {"tag": "teste_nivel"})
	var fora := EnemyConfig.nivel_em(world.outside_position(), 0.5)
	_check("dentro da mina o goblin tem o nível da porta", world.is_in_interior() and g.nivel == fora and fora <= 5, [g.nivel, fora])
	g.free()
	await world.exit_building()
