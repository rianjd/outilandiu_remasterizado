extends Node
# "A casa no meio do campo" (casa_amanda) pelos dados, ligada só aqui: os três finais, quem pula a
# primeira metade, os visitantes onde o dado manda (e os que ficam depois do fim, também no save),
# recompensas com variação, a escama que ganha nome e o ovo pego ou deixado. Sai 1 se algo falhar.
#   godot --headless --path . res://tests/AmandaMissao.tscn -- --saves-dir=<pasta nova>

const Q := "casa_amanda"
const CINDRA := "pedrafria_healer_0052_cindra"
const FELD := "pedrafria_innkeeper_0103_feld"
const GEL := "pedrafria_fisher_0043_gel"
const KIRA := "pedrafria_villager_0129_kira"
const HELENA := "pedrafria_lider"
const TODOS := ["visit_amanda", "visit_amanda_porao", "visit_amanda_chamine", "visit_orla", "visit_orla_porao",
	"visit_orla_depois", "visit_teo", "visit_nive", "visit_velho"]
var world: Node
var player: Node2D
var ok := 0
var fail := 0
var legendas: Array = []

# escuta a legenda do rodapé (mesmo grupo do Caption)
class Ouvido extends Node:
	var onde: Array
	func push(texto: String, _voz = "", _src = null, _reach = 0.0) -> void:
		onde.append(texto)

func _ready() -> void:
	if not Array(OS.get_cmdline_user_args()).any(func(a): return a.begins_with("--saves-dir=")):
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(1)
		return
	QuestDB.reload_all(true)
	var o := Ouvido.new()
	o.onde = legendas
	o.add_to_group(Caption.GROUP)
	add_child(o)
	GameData.current_slot = 0
	await _mundo()
	var qual := OS.get_environment("QUAL")      # só estas partes (nomes das funções, com vírgula)
	for p in ["casa", "confianca", "antigo", "solto", "trato", "preso", "pula", "ovo"]:
		if qual == "" or p in qual.split(","):
			await call("_" + p)
	QuestDB.reload_all(false)
	print("AMANDA ", ok, " OK ", fail, " FAIL")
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

func no() -> String:
	return str(GameData.quests.get(Q, {}).get("node", ""))

func estado() -> String:
	return str(GameData.quests.get(Q, {}).get("status", "none"))

func fim() -> String:
	return str(GameData.quests.get(Q, {}).get("ending", ""))

func flag(f: String) -> bool:
	return bool(GameData.world_flags.get(f, false))

# os visitantes da missão que estão no mundo agora
func aqui() -> Array:
	var out := TODOS.filter(func(id): return GameData.world_actors.has(id) and world.npc_manager.def_of(id) != null)
	out.sort()
	return out

func _quem(nome: String, quero: Array) -> void:
	await _pausa(1.5)
	quero.sort()
	_check(nome, aqui() == quero, aqui())

func tem(item: String) -> int:
	return player.item_count(QuestDB.item_chave(item))

func zera() -> void:
	for n in get_tree().get_nodes_in_group("interactables"):
		if n is QuestInteract:
			n.free()
	world.quests._interacts.clear()
	world.larga_interior()
	GameData.player_tags.clear()
	GameData.quests.clear()
	GameData.knows.clear()
	GameData.world_flags.clear()
	for id in GameData.world_actors.keys():
		if GameData.world_actors[id].has("missao"):
			GameData.world_actors.erase(id)
			world.npc_manager.remove_world_actor(id)
	player.inventory.clear()
	for id in TODOS + [CINDRA, FELD, GEL, KIRA, HELENA]:      # o que já se perguntou a cada um não vale para o caso seguinte
		var st: NpcState = world.npc_manager.state(id)
		st.asked.clear()
		world.npc_manager.commit(st)
	legendas.clear()
	world.day_night.freeze_hour = 20.0
	world.day_night.set_hour(20.0)

func _ponto(id: String) -> QuestInteract:
	for n in get_tree().get_nodes_in_group("interactables"):
		if n is QuestInteract and n.qid == Q and str(n.spec.get("id", "")) == id and not n.is_queued_for_deletion():
			return n
	return null

# como o jogador: chega no ponto, vê que pode, e o trabalho termina
func _faz(id: String) -> bool:
	await _vai_ate(id)
	var p := _ponto(id)
	if p == null:
		return false
	player.global_position = p.global_position + Vector2(0, 2)
	await _pausa(0.4)
	if not p.can_interact(player):
		return false
	p.work_done(player)
	await _pausa(1.0)
	await _parado()
	return true

func _passos(caso: String, ids: Array) -> void:
	for id in ids:
		_check("%s: %s" % [caso, id], await _faz(id), [estado(), no()])

# Conversa como no jogo: o tópico no menu e, nas respostas que abrem outras, a opção de `caminho`
func _fala(caso: String, quem: String, topico: String, caminho := []) -> void:
	await _fora()
	var mgr: NpcManager = world.npc_manager
	var d := mgr.def_of(quem)
	if d == null:
		_check("%s: %s está aqui para %s" % [caso, quem, topico], false, aqui())
		return
	var n := mgr.force_spawn(d, player.global_position + Vector2(40, 0))
	n.state.trust = 20
	n.state.relation_to_player = 40
	await _pausa(0.3)
	var menu: Array = mgr.flow.menu(n).map(func(t): return str(t.id))
	for i in 8:      # o menu mostra poucos por vez: pergunta os da frente até este aparecer
		if topico in menu or menu.is_empty():
			break
		n.state.mark_asked(menu[0], mgr.day_number())
		menu = mgr.flow.menu(n).map(func(t): return str(t.id))
	_check("%s: %s no menu de %s" % [caso, topico, d.display_name], topico in menu, [no(), menu])
	var r := mgr.run_topic(n, topico)
	var dono := str(mgr.topics().get_topic(topico).get("quest_id", ""))
	for i in caminho:
		if i >= r.next.size():
			_check("%s: %s tem a opção %d" % [caso, topico, i], false, r)
			return
		var resp: Dictionary = r.next[i].replies.filter(func(x): return DialogueRules.check(x.get("when", {}), world.quests.env_for(Q)))[0]
		var fx: Dictionary = resp.get("effects", {}).duplicate()
		fx["_quest"] = dono
		mgr.apply_effects(n, fx, resp)
		r = {"next": resp.get("next", [])}
	await _pausa(1.0)

# Da casa vazia até saber de quem é a escama (nó "voltar")
func _ate_voltar(caso: String) -> void:
	zera()
	await _pausa(1.5)
	await _quem(caso + ": sem a missão, ninguém dela no mundo", [])
	player.global_position = WorldPlaces.pontos("brisa")[0] + Vector2(1430, -4454)
	await _pausa(2.0)
	_check(caso + ": chegar na casa começa a missão", estado() == "active" and no() == "casa", [estado(), no()])
	await _passos(caso, ["marca_queimada", "escamas_chao"])
	_check(caso + ": três escamas pretas na mochila", tem("ESCAMA_PRETA") == 3 and ItemConfig.item_name(ItemConfig.ID.ESCAMA_PRETA) == "Escama preta", [tem("ESCAMA_PRETA"), ItemConfig.item_name(ItemConfig.ID.ESCAMA_PRETA)])
	await _fala(caso, CINDRA, "q_casa_escama")
	_check(caso + ": descoberta, vira escama de dragão", no() == "voltar" and ItemConfig.item_name(ItemConfig.ID.ESCAMA_PRETA) == "Escama de dragão", [no(), ItemConfig.item_name(ItemConfig.ID.ESCAMA_PRETA)])
	await _quem(caso + ": Amanda no campo e Teo em Pedrafria", ["visit_amanda", "visit_teo"])

func _ate_porao(caso: String) -> void:
	await _ate_voltar(caso)
	world.quests.goto(Q, "oferta")      # a conversa de ganhar a confiança dela não é o que se prova aqui
	await _fala(caso, "visit_amanda", "q_casa_oferta", [0])
	_check(caso + ": primeiro tem de ganhar confiança", no() == "confianca" and not flag("amanda_infiltra"), [no(), GameData.world_flags.keys()])
	await _favor(caso, FELD, "q_conf_basal", {"WOOD": 8})
	_check(caso + ": um favor não basta", no() == "confianca", [no(), GameData.quests[Q].vars])
	await _favor(caso, GEL, "q_conf_gel", {"PEIXE": 3})
	_check(caso + ": o segundo conta do lugar quente", no() == "infiltrar" and flag("amanda_infiltra") and "casa_morna_dita" in GameData.knows and "abriu_gel" in GameData.knows, [no(), GameData.knows])
	await _quem(caso + ": em Pedrafria, Orla, Teo, Nive e o velho", ["visit_amanda", "visit_orla", "visit_teo", "visit_nive", "visit_velho"])
	QuestRules.confere_passos()
	_check(caso + ": passos guarda a marca de quem passou", flag("amanda_infiltra"))
	await _passos(caso, ["porta_santuario"])
	_check(caso + ": entrar e fechar a porta conta um sinal", float(GameData.quests[Q].vars.get("sinais", 0)) == 2.0, GameData.quests[Q].vars)
	await _passos(caso, ["esteira_noite"])
	await _pausa(1.5)
	_check(caso + ": com a noite na esteira, os três sinais abrem o alçapão", no() == "descer", [no(), GameData.quests[Q].vars])
	await _pausa(1.0)
	await _passos(caso, ["alcapao_porao"])
	await _quem(caso + ": no porão, Orla desce", ["visit_amanda", "visit_orla_porao", "visit_teo", "visit_nive", "visit_velho"])

func _favor(caso: String, quem: String, topico: String, leva := {}) -> void:
	if not leva.is_empty():
		world.quests.apply({"give": leva}, null, Q)
	await _fala(caso, quem, topico, [0])

# Os outros três favores, cada um com o que se faz no mundo, e a porta sem convite
func _confianca() -> void:
	await _ate_voltar("confiança")
	world.quests.goto(Q, "oferta")
	await _fala("confiança", "visit_amanda", "q_casa_oferta", [0])
	await _passos("confiança", ["porta_sem_convite"])
	_check("confiança: sem convite ninguém fala", no() == "confianca" and "casa_calada" in GameData.knows, [no()])
	await _fala("confiança", GEL, "q_conf_gel_direto")
	player.global_position = WorldPlaces.pontos("pedrafria")[0] + Vector2(-60, 60)
	await _pausa(2.0)
	var chao := []
	for id in ["cesto_bater", "velar_kira"]:
		for e in GameData.quests[Q].interacts:
			if str(e.id) == id and not world.nav.walkable(WorldPlaces.pontos("pedrafria")[0] + Vector2(e.off[0], e.off[1])):
				chao.append(id)
	_check("confiança: os pontos dos favores estão em chão livre", chao.is_empty(), chao)
	await _fala("confiança", KIRA, "q_conf_mae")
	await _passos("confiança", ["velar_kira"])
	await _favor("confiança", KIRA, "q_conf_mae")
	_check("confiança: ficar de companhia conta", float(GameData.quests[Q].vars.get("confiou", 0)) == 1.0, GameData.quests[Q].vars)
	await _fala("confiança", CINDRA, "q_conf_ingo")
	await _passos("confiança", ["cesto_bater"])
	await _favor("confiança", CINDRA, "q_conf_ingo")
	_check("confiança: os cobertores bastam como segundo", no() == "infiltrar" and "abriu_ingo" in GameData.knows, [no(), GameData.quests[Q].vars])
	await _ate_voltar("troll")
	world.quests.goto(Q, "confianca")
	player.global_position = WorldPlaces.pontos("pedrafria")[0] + Vector2(360, -230)
	await _fala("troll", HELENA, "q_conf_helena")
	await _pausa(4.0)
	await _pausa(1.0)
	var troll: Node = null
	for e in get_tree().get_nodes_in_group("enemies"):
		if str(e.get_meta("quest_tag", "")) == "amanda_troll":
			troll = e
	_check("troll: veio ao depósito", troll != null)
	if troll:
		troll.take_hit(100000.0, player)
	await _pausa(2.0)
	await _favor("troll", HELENA, "q_conf_helena")
	_check("troll: a líder conta como um", float(GameData.quests[Q].vars.get("confiou", 0)) == 1.0, GameData.quests[Q].vars)

# Save de antes do nó novo: quem já estava em "infiltrar" segue pelos três sinais
func _antigo() -> void:
	await _ate_voltar("antigo")
	world.quests.goto(Q, "infiltrar")
	await _passos("antigo", ["porta_santuario", "esteira_noite"])
	await _pausa(1.5)
	_check("antigo: a porta e a noite abrem o alçapão", no() == "descer", [no(), GameData.quests[Q].vars])

func _soltar(caso: String) -> void:
	await _passos(caso, ["elo_olhar", "elo_um", "elo_dois", "elo_tres"])
	_check(caso + ": solta, ela sobe", no() == "volta_solto" and flag("margot_solto"), [no()])
	await _quem(caso + ": Amanda no campo, Orla em cima", ["visit_amanda", "visit_orla_depois"])
	await _fala(caso, "visit_amanda", "q_casa_amanda_voltou", [0])
	_check(caso + ": fim_solto", estado() == "done" and fim() == "fim_solto", [estado(), no(), fim()])

func _premio(caso: String) -> void:
	_check(caso + ": couro, ferro, chifre e madeira com variação",
		tem("LEATHER:perfeita") == 5 and tem("MINERIO_FERRO:eter") == 5 and tem("CHIFRES:perfeita") == 2 and tem("WOOD:eter") == 3
		and tem("LEATHER") == 0 and tem("WOOD") == 0, player.inventory)

func _recarrega() -> void:
	SaveManager.save_game(player)
	world.free()
	GameData.quests.clear()
	GameData.world_flags.clear()
	GameData.world_actors.clear()
	_check("carregou o save", SaveManager.load_game(0))
	await _mundo()

# Acabada a missão: quem fica está lá depois de virar o dia, do save e de o registro se perder
func _ficam(caso: String, quem: Array) -> void:
	await _quem(caso + ": depois do fim ficam " + str(quem), quem.duplicate())
	world.day_night.freeze_hour = -1.0
	for i in 2:
		world.day_night.advance_to_hour(8.0)
		await _pausa(1.5)
	await _quem(caso + ": dois dias depois continuam", quem.duplicate())
	await _recarrega()
	await _quem(caso + ": depois de carregar o save também", quem.duplicate())
	for id in quem:
		GameData.world_actors.erase(id)
		world.npc_manager.remove_world_actor(id)
	await _quem(caso + ": sem o registro, o dado os traz de volta", quem.duplicate())
	_check(caso + ": um de cada", quem.all(func(id): return world.npc_manager.villages[world.npc_manager.def_of(id).village].npcs.filter(func(x): return x.id == id).size() == 1))

# A conversa toca dentro da sala: um balão de cada um dos dois
func _ouve_dentro(cid: String, quem: Array) -> void:
	var falou := {}
	for i in 60:
		for id in quem:
			var n: VillagerNpc = world.interior.pessoa(id)
			if n and n.bubble.showing():
				falou[id] = true
		if falou.size() == quem.size():
			break
		await _pausa(0.25)
	_check("casa: a conversa " + cid + " toca lá dentro", falou.size() == quem.size(), [falou.keys(), world.quests._convo_run.get(Q + ":" + cid)])

func conversa_viva(cid: String) -> bool:
	var c: Dictionary = QuestDB.get_quest(Q).convos[cid]
	return world.quests._sched_live(Q, c, float(c.from)) and DialogueRules.check(c.get("when", {}), world.quests.env_for(Q))

func _solto() -> void:
	await _ate_porao("solto")
	await _soltar("solto")
	_premio("solto")
	_check("solto: a conversa da casa fria toca depois do fim", conversa_viva("casa_fria"))
	await _ficam("solto", ["visit_amanda"])

func _trato() -> void:
	await _ate_porao("trato")
	for f in ["porta_orla", "porta_amanda"]:
		world.npc_manager.learn(f)
	await _fala("trato", "visit_orla_porao", "q_casa_orla_ouvir", [0])
	_check("trato: Orla aceita ouvir", no() == "trato", [no()])
	await _quem("trato: Amanda desce para o porão", ["visit_amanda_porao", "visit_orla_porao", "visit_teo", "visit_nive", "visit_velho"])
	await _fala("trato", "visit_amanda_porao", "q_casa_trato_amanda", [0])
	_check("trato: o pátio", no() == "volta_trato" and flag("margot_trato"), [no()])
	await _quem("trato: Amanda volta ao campo", ["visit_amanda", "visit_orla_depois"])
	await _fala("trato", "visit_amanda", "q_casa_amanda_trato")
	_check("trato: fim_trato", estado() == "done" and fim() == "fim_trato", [estado(), no(), fim()])
	_premio("trato")
	_check("trato: a conversa do pátio toca depois do fim", conversa_viva("patio"))
	await _ficam("trato", ["visit_amanda", "visit_orla_depois", "visit_teo"])

func _preso() -> void:
	await _ate_porao("preso")
	await _fala("preso", "visit_orla_porao", "q_casa_orla_jurar", [0])
	_check("preso: jurou", no() == "jurado", [no()])
	await _quem("preso: Amanda na chaminé", ["visit_amanda_chamine", "visit_orla_porao", "visit_nive", "visit_velho"])
	await _fala("preso", "visit_amanda_chamine", "q_casa_chamine_amanda", [0])
	_check("preso: a noite de vigília", no() == "vigilia", [no()])
	player.global_position = WorldPlaces.pontos("pedrafria")[0] + Vector2(-1936, -640)
	var troll: Node = null
	for i in 20:
		await _pausa(0.5)
		for e in get_tree().get_nodes_in_group("enemies"):
			if str(e.get_meta("quest_tag", "")) == "vigilia_troll":
				troll = e
		if troll:
			break
	_check("preso: o troll vem", troll != null)
	if troll:
		troll.take_hit(100000.0, player)
	await _pausa(2.0)
	_check("preso: fim_preso", estado() == "done" and fim() == "fim_preso" and flag("margot_preso"), [estado(), no(), fim()])
	_check("preso: couro sem furo na recompensa", tem("LEATHER:perfeita") == 5 and tem("LEATHER") == 0, player.inventory)
	_check("preso: a conversa do silêncio toca depois do fim", conversa_viva("silencio_vila"))
	await _ficam("preso", ["visit_teo"])

# Sem se infiltrar: conta os turnos e desce pela chaminé
func _pula() -> void:
	await _ate_voltar("pula")
	for f in ["panela_teo", "turnos_vigia"]:
		world.npc_manager.learn(f)
	world.quests.goto(Q, "espera_um")
	world.day_night.freeze_hour = 20.0
	world.day_night.set_hour(20.0)
	await _passos("pula", ["chamine_gelo"])
	_check("pula: cai direto no porão, sem a marca da infiltração", no() == "porao" and not "infiltrar" in GameData.quests[Q].path and not flag("amanda_infiltra"), [no(), GameData.quests[Q].path])
	await _soltar("pula")
	await _ficam("pula", ["visit_amanda"])

func _ovo() -> void:
	await _ate_porao("ovo pego")
	await _passos("ovo pego", ["barril_pedra", "ovo_pegar"])
	await _soltar("ovo pego")
	_check("ovo pego: fica na mochila depois do fim", tem("OVO_MORNO") == 1, player.inventory)
	_check("ovo pego: sem a linha de sumiço", not legendas.any(func(t): return "barril não estava" in t), legendas)
	var ovo: int = ItemConfig.ID.OVO_MORNO
	_check("ovo: não se come nem se vende", ItemConfig.fome(ovo) == 0.0 and ShopConfig.SHOPS.keys().all(func(b): return ShopConfig.como_ve(b, ovo) == null))
	await _ate_porao("ovo deixado")
	await _passos("ovo deixado", ["barril_pedra"])
	await _soltar("ovo deixado")
	_check("ovo deixado: some, com a linha", tem("OVO_MORNO") == 0 and not await _faz("ovo_pegar") and legendas.any(func(t): return "barril não estava" in t), legendas)

# ─── Casa Morna e porão ──────────────────────────────────────────────────────

func onde() -> String:
	return "" if world.interior == null else str(world.interior.building.id)

func _parado() -> void:       # fim do fade e da animação de porta
	while world._entering:
		await get_tree().process_frame

func _fora() -> void:
	await _parado()
	if world.interior:
		world.exit_building()
		await _pausa(0.2)
		await _parado()

# Onde o ponto está: no andar dele, ou na rua
func _vai_ate(id: String) -> void:
	await _parado()
	for e in GameData.quests.get(Q, {}).get("interacts", []):
		if str(e.get("id", "")) != id:
			continue
		var bid := str(e.get("bid", ""))
		if bid == "":
			await _fora()
		elif bid != onde():
			await world.vai(bid)
			await _pausa(0.3)

func _peca(nome: String) -> bool:
	world.interior._atualiza()
	return world.interior._muda.has_node(nome) or world.interior._chao_muda.has_node(nome)

# caminha na grade da sala do ponto de chegada até cada ponto (e nenhum cai em parede)
func _alcanca(caso: String, ids: Array) -> void:
	var it: JsonInterior = world.interior
	var longe := []
	for id in ids:
		var alvo: Vector2 = it.spot_pos(id)
		var cam: Array = Array(it.nav.find_path(it.entry, alvo))
		var fim_cam: Vector2 = cam.back() if not cam.is_empty() else it.entry
		if fim_cam.distance_to(alvo) > QuestInteract.REACH:
			longe.append([id, fim_cam.distance_to(alvo)])
	_check(caso + ": anda até todos os pontos", longe.is_empty(), longe)

func _pisa_boca() -> void:
	var a: Dictionary = world.interior.arte
	player.global_position = world.interior.position + (Vector2(a.mouth[0], a.mouth[1]) + Vector2(0.5, 0.5)) * float(a.cell)
	await _pausa(0.6)
	await _parado()

func _passa(rotulo: String) -> bool:
	for d in world.interior.get_children() if world.interior else get_tree().get_nodes_in_group("interactables"):
		if d is BuildingDoor and d.rotulo == rotulo:
			player.global_position = d.global_position
			await _pausa(0.3)
			if not d.can_interact(player):
				return false
			d.interact(player)
			await _pausa(0.6)
			await _parado()
			return true
	return false

func _casa() -> void:
	await _ate_voltar("casa")
	var porta: BuildingDoor = world.get_node_or_null("Door_casa_morna_")
	var cham: BuildingDoor = world.get_node_or_null("Door_porao_morno_chamine")
	_check("casa: porta e chaminé no mundo, trenó na rua", porta != null and cham != null and world.work_spots.has_node("treno_geada"))
	player.global_position = porta.position + Vector2(0, -12)
	await _pausa(2.0)
	var parede := []
	for d in [porta.position + Vector2(0, -12), porta.position, cham.position, world.work_spots.get_node("treno_geada").position + Vector2(0, 16)]:
		if not world.nav.walkable(d):
			parede.append(d)
	_check("casa: o lugar lá fora está livre", parede.is_empty(), parede)
	_check("casa: chaminé sem o ponto da missão e sem saber dela não desce", not cham.can_interact(player))
	porta.interact(player)
	await _pausa(0.6)
	await _parado()
	_check("casa: entra na Casa Morna", onde() == "casa_morna", onde())
	if onde() != "casa_morna":
		return
	_alcanca("casa", world.interior.arte.spots.keys())
	_check("casa: Teo lá dentro, no lugar dele", world.interior._people.has("visit_teo"), world.interior._people.keys())
	_check("casa: alçapão fechado, sem passagem", _peca("alcapao_fechado") and not await _passa("Descer pelo alçapão"))
	_check("casa: salva o lugar da porta", world.outside_position() == porta.position, world.outside_position())
	await _pisa_boca()
	_check("casa: sai pela porta para a rua", onde() == "" and player.global_position.distance_to(porta.position) < 40.0, [onde(), player.global_position])
	world.quests.goto(Q, "oferta")
	await _fala("casa", "visit_amanda", "q_casa_oferta", [0])
	world.quests.goto(Q, "descer")
	await world.vai("casa_morna")
	await _pausa(1.5)
	_check("casa: Orla, Nive e Sárvio dentro", ["visit_orla", "visit_nive", "visit_velho"].all(func(id): return world.interior._people.has(id)), world.interior._people.keys())
	await _ouve_dentro("casa_nomes", ["visit_velho", "visit_orla"])
	await _ouve_dentro("casa_olho", ["visit_nive", "visit_teo"])
	await _passos("casa", ["alcapao_porao"])
	_check("casa: o alçapão desce ao corredor", onde() == "porao_morno" and player.global_position.distance_to(world.interior.spot_pos("escada")) < 30.0, [onde(), no()])
	if onde() != "porao_morno":
		return
	await _pausa(1.5)
	_check("porão: quem está dentro é desenhado dentro da sala", world.interior._people.values().all(func(n): return world.interior.rect().has_point(n.global_position)),
		world.interior._people.values().map(func(n): return n.global_position))
	_alcanca("porão", ["nicho", "chamine", "vigia", "entrada_porao", "ovo", "barris", "elo_norte", "elo_leste", "elo_oeste", "flor", "orla", "teo"])
	_check("porão: Margot deitada, presa, com pegada", _peca("margot_triste") and _peca("margot_corrente") and _peca("argola_norte")
		and not world.interior.is_walkable(world.interior.spot_pos("margot")) and world.interior.arte.teto.estados[0] in world.interior.estado, world.interior.estado)
	_check("porão: Orla e Teo desceram", world.interior._people.has("visit_orla_porao") and world.interior._people.has("visit_teo"), world.interior._people.keys())
	await _pisa_boca()
	_check("porão: a escada sobe", onde() == "casa_morna", onde())
	_check("casa: alçapão aberto e a passagem desce", _peca("alcapao_aberto") and await _passa("Descer pelo alçapão") and onde() == "porao_morno", onde())
	var marca: Vector2 = porta.position
	SaveManager.save_game(player)
	world.free()
	GameData.quests.clear()
	_check("porão: o save de dentro abre", SaveManager.load_game(0))
	await _mundo()
	_check("porão: volta na porta da Casa Morna", onde() == "" and player.global_position.distance_to(marca) < 40.0, [player.global_position, marca])
	await _pausa(1.5)
	_check("casa: chaminé desce ao ponto dela", await _passa("Descer pela chaminé de gelo") and onde() == "porao_morno"
		and player.global_position.distance_to(world.interior.spot_pos("chamine")) < 30.0, onde())
	await _passos("estados", ["barril_pedra"])
	_check("ovo: a pedra está no barril", _peca("ovo_morno"))
	await _passos("estados", ["ovo_pegar"])
	_check("ovo: some ao pegar", not _peca("ovo_morno") and tem("OVO_MORNO") == 1)
	await _passos("estados", ["elo_olhar", "elo_um"])
	_check("estados: elo do norte partido, teto rachado", _peca("argola_norte_partida") and _peca("argola_leste")
		and "rachado" in world.interior.estado and _peca("margot_triste"), world.interior.estado)
	await _passos("estados", ["elo_dois", "elo_tres"])
	await _pausa(0.5)
	_check("estados: solta, teto aberto e sem ela", _peca("argola_leste_partida") and "aberto" in world.interior.estado
		and not _peca("margot_triste") and _peca("margot_corrente"), world.interior.estado)
	_check("estados: a folha dela sai da memória", not ResourceLoader.has_cached("res://images/sprites/margot_triste.png"))
	player.die()
	await _pausa(4.5)
	_check("morte lá dentro: o mundo volta", onde() == "" and world.streamer.visible and not player.is_dead, onde())
