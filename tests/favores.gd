extends Node
# Favores e checklists (docs/systems/FAVORES.md): as três chegadas, o ritmo, aceitar, recusar e ignorar,
# contagem só depois de aceito e no save, entre vilas, dono morto, carga largada e o que ensina.
# Usa só os quatro favores de teste (tests/missoes/favores/). Sai 1 se algo falhar.
#   godot --headless --path . res://tests/Favores.tscn -- --saves-dir=<pasta nova>

const CORRE := "t_favor_corre"
const PAPO := "t_favor_conversa"
const CARGA := "t_favor_carga"
const VALE := "t_favor_vale"
const LONGE := "vale_lua_healer_0002_luzia"
var world: Node
var player: Node2D
var mgr: NpcManager
var q: QuestSystem
var fav: Favores
var ok := 0
var fail := 0
var _dia := 20

func _ready() -> void:
	if not Array(OS.get_cmdline_user_args()).any(func(a): return a.begins_with("--saves-dir=")):
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(1)
		return
	QuestDB.reload_all(true, ["res://tests/missoes/favores/"])
	GameData.current_slot = 0
	Favores.dados().ritmo.media_s = 1.0e12     # aqui quem chama é o teste
	Favores.dados().ritmo.primeira_s = [1.0e12, 1.0e12]
	Carga.dados().media_s = 1.0e12
	world = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child.call_deferred(world)
	await get_tree().process_frame
	while not world.npc_manager.loaded:
		await get_tree().process_frame
	player = world.get_node("Player")
	mgr = world.npc_manager
	q = world.quests
	fav = mgr.favores
	world.enemy_spawner.spawn_timer.stop()
	player.take_damage_filter = func(_d): return false
	await _pausa(1.0)
	await _ritmo()
	await _corre()
	await _plantar_e_colher()
	await _papo()
	await _carga()
	await _entre_vilas()
	print("FAVORES ", ok, " OK ", fail, " FAIL")
	get_tree().quit(1 if fail else 0)

func _check(nome: String, cond: bool, extra = "") -> void:
	if cond:
		ok += 1
		print("[OK]   ", nome)
	else:
		fail += 1
		print("[FAIL] ", nome, " ", str(extra).left(300))

func _pausa(s: float) -> void:
	await get_tree().create_timer(s).timeout

# espera até valer, com teto em tempo de jogo
func _ate(cond: Callable, teto := 20.0) -> bool:
	while teto > 0.0 and not cond.call():
		await _pausa(0.25)
		teto -= 0.25
	return cond.call()

func dia(d: int, h := 10.0) -> void:
	GameData.clock_offset += (d - mgr.day_number()) * 24.0
	world.day_night.freeze_hour = h
	world.day_night.set_hour(h)

func centro() -> Vector2:
	return mgr.villages["brasa"].center

func npc(id: String, at: Vector2) -> VillagerNpc:
	var n := mgr.force_spawn(mgr.def_of(id), at)
	n.stop_escort()
	return n

# do zero: sem missão, sem marca, sem pedido aberto, jogador na praça num dia novo
func _zera() -> void:
	fav.fechar("")
	if mgr.carga.fase != "":
		mgr.carga._acaba("")
		mgr.carga._some()
	GameData.quests.clear()
	GameData.world_flags.clear()
	GameData.village_rep = {}
	get_tree().call_group("enemies", "queue_free")
	_dia += 10
	dia(_dia)
	player.global_position = centro()
	_cala()
	await _pausa(0.6)

func _dono(qid: String, longe := 120.0) -> VillagerNpc:
	var id := str(QuestDB.get_quest(qid).actors.dono.npc)
	return npc(id, player.global_position + Vector2(longe, 0))

# sem legenda nem balão na frente (o momento de um pedido)
func _cala() -> void:
	var legenda := get_tree().get_first_node_in_group(Caption.GROUP) as Caption
	legenda._queue.clear()
	legenda._now = {}
	SpeechBubble.focus.clear()

# chega por esta porta: as mesmas condições do sorteio
func _chama(qid: String) -> bool:
	_cala()
	var quem := fav.serve(qid) if fav.momento() else []
	return not quem.is_empty() and fav.oferece(qid, quem)

# o efeito da fala, se ela apareceria para este morador
func _diz(qid: String, tid: String, n: VillagerNpc) -> bool:
	var t: Dictionary = QuestDB.get_quest(qid).topics.filter(func(x): return x.id == tid)[0]
	if not DialogueRules.check(t.requires, mgr.context(n)):
		return false
	q.apply(t.replies[0].effects.quest, n, qid)
	return true

func _log(como: String, qid: String) -> bool:
	return PlayerLog.recent(40, "favor").any(func(e): return e.d.ref == qid and e.d.como == como)

func _recarrega() -> void:
	for k in ["quests", "world_flags"]:
		GameData.set(k, JSON.parse_string(JSON.stringify(GameData.get(k))))

# ─── Quando não vem ──────────────────────────────────────────────────────────

func _ritmo() -> void:
	await _zera()
	var n := _dono(CORRE)
	_check("o momento serve e o dono pode pedir", fav.momento() and fav.serve(CORRE).size() == 1, [fav.momento(), fav.serve(CORRE)])
	_check("favor por começar não conta como missão pendente (o dono pode morrer)", not CORRE in q.pending_ids())
	world.day_night.set_hour(22.0)
	_check("fora de hora não vem", fav.serve(CORRE).is_empty())
	world.day_night.set_hour(10.0)
	player.global_position = centro() + Vector2(5000, 0)
	_check("fora da vila não vem", fav.serve(CORRE).is_empty())
	player.global_position = centro()
	GameData.village_rep = {"brasa": -100}
	_check("com reputação ruim na vila não pedem", mgr.village_mood("brasa") != "" and fav.serve(CORRE).is_empty(), mgr.village_mood("brasa"))
	GameData.village_rep = {}
	n.state.relation_to_player = -30
	_check("quem não gosta do jogador não pede", fav.serve(CORRE).is_empty())
	n.state.relation_to_player = 0
	n.state.alive = false
	_check("dono morto leva o favor junto", fav.serve(CORRE).is_empty())
	n.state.alive = true
	var apanhou: float = world.get_node("ActivityLogger")._apanhou
	world.get_node("ActivityLogger")._apanhou = GameData.playtime
	_check("em luta não vem", not fav.momento())
	world.get_node("ActivityLogger")._apanhou = apanhou
	mgr.dialogue.open(n)
	_check("no meio de conversa não vem", not fav.momento())
	mgr.dialogue.close()
	n.talking = false
	GameData.quests["outra"] = {"status": "active", "enemies": [{"left": 2, "x": centro().x + 100, "y": centro().y}]}
	_check("cena de outra missão por perto segura o favor", not fav.momento())
	GameData.quests.erase("outra")

# ─── Quem vem correndo ───────────────────────────────────────────────────────

func _corre() -> void:
	await _zera()
	var n := _dono(CORRE, 200.0)
	var antes := player.global_position
	_cala()      # o boato da vila pode estar na tela (legenda de descoberta), e o favor espera ela sair
	_check("o sorteio traz um favor", fav.aparece() and Favores.aberto != "", Favores.aberto)
	fav.fechar("")
	GameData.world_flags.clear()
	n = _dono(CORRE, 200.0)
	var relacao := n.state.relation_to_player
	_check("corre: chega", _chama(CORRE) and fav.fase == "vem" and _log("chegou", CORRE))
	var chegou: bool = await _ate(func(): return fav.fase == "espera")
	_check("corre: vem até perto e para", chegou and n.global_position.distance_to(player.global_position) <= 60.0, [fav.fase, n.global_position.distance_to(player.global_position)])
	_check("corre: não mexe no jogador", player.global_position == antes and not get_tree().paused and not mgr.dialogue.is_open())
	_check("um por vez: com um pedido aberto não vem outro", not fav.momento())
	_check("a fala do pedido só existe enquanto ele chama", DialogueRules.check({"quest_aberto": CORRE}, mgr.context(n))
		and not DialogueRules.check({"quest_aberto": PAPO}, mgr.context(n)))
	var quem := n.def
	var estado := n.state
	player.global_position += Vector2(1200, 0)
	var sumiu: bool = await _ate(func(): return Favores.aberto == "")
	_check("passar reto: some sozinho", sumiu and Favores.feito(CORRE).fim == "ignorou" and (not is_instance_valid(n) or n.escort_to == Vector2.INF) and q.status(CORRE) == "none", Favores.feito(CORRE))
	_check("ignorado: fica no diário do jogador e na memória de quem pediu", _log("ignorou", CORRE)
		and WorldMemory.known(quem, mgr.abs_hour() + 1.0).any(func(e): return e.type == "favor" and e.data.como == "ignorou"))
	_check("ignorar não custa nada ao jogador", estado.relation_to_player == relacao, estado.relation_to_player)
	_check("a vila pode comentar (quest_favor)", DialogueRules.check({"quest_favor": {CORRE: ["ignorou"]}}, q.env_for(CORRE)))
	player.global_position = centro()
	dia(_dia + 1)
	n = _dono(CORRE)
	_check("não volta antes dos dias marcados", fav.serve(CORRE).is_empty())
	dia(_dia + 3)
	await _pausa(0.6)
	n = _dono(CORRE)
	_check("volta três dias depois", _chama(CORRE) and Favores.vez(CORRE) == 2 and fav._c.chama[0] == "teste: de novo", Favores.feito(CORRE))
	_check("recusar: a fala aparece e fecha", _diz(CORRE, "q_t_favor_corre_nao", n) and Favores.aberto == ""
		and Favores.feito(CORRE).fim == "recusou" and q.status(CORRE) == "none" and _log("recusou", CORRE))
	dia(_dia + 30)
	n = _dono(CORRE)
	_check("no máximo mais uma vez", fav.serve(CORRE).is_empty())

# ─── Plantar e colher ────────────────────────────────────────────────────────

func _canteiro(at: Vector2) -> FarmPlot:
	var c := FarmPlot.new()
	c.index = 1
	c.position = at
	world.add_child(c)
	c.grow = 0
	return c

func _semeia(c: FarmPlot) -> void:
	c.grow = 0
	c.work_done(player)

func _plantar_e_colher() -> void:
	await _zera()
	var semente := int(CropConfig.of("trigo").seed)
	player.collect_item(semente, 10)
	GameData.seed_choice = "trigo"
	var n := _dono(CORRE)
	var onde := q.place_pos(CORRE, {"place": "canteiro"})
	var c := _canteiro(onde)
	var fora := _canteiro(onde + Vector2(400, 0))
	_check("plantar: chega", _chama(CORRE))
	player.global_position = onde
	_semeia(c)
	_check("aceitar: a missão começa e o pedido fecha", _diz(CORRE, "q_t_favor_corre_sim", n) and q.status(CORRE) == "active")
	await _pausa(0.6)
	_check("aceito fica registrado", Favores.aberto == "" and Favores.feito(CORRE).fim == "aceitou" and _log("aceitou", CORRE))
	_check("o que se plantou antes não conta", q.objective_progress(CORRE, q.current_node(CORRE).objectives[0]) == [0, 2])
	_check("a dica e o lugar no mapa", q.hint_for(CORRE) != "" and q.search_areas(CORRE).size() > 0, q.search_areas(CORRE))
	player.global_position = fora.position
	_semeia(fora)
	player.global_position = onde
	_semeia(c)
	_check("plantar: só no canteiro pedido, e mostra o que falta", q.objective_progress(CORRE, q.current_node(CORRE).objectives[0]) == [1, 2],
		q.objective_progress(CORRE, q.current_node(CORRE).objectives[0]))
	_recarrega()
	_check("a contagem fica no save", q.objective_progress(CORRE, q.current_node(CORRE).objectives[0]) == [1, 2])
	_semeia(c)
	_check("plantar: completo, pede a colheita", QuestRules.node(CORRE) == "colher", QuestRules.node(CORRE))
	var av: CanvasLayer = world.get_node("AvisoTeclas")
	av.set_process(false)      # outra dica na tela ou não, quem puxa o prêmio aqui é o teste
	var dinheiro: int = player.money
	for i in 4:
		if q.status(CORRE) != "active":
			break
		c.crop = "trigo"
		c.grow = 2
		c.work_done(player)
	await _pausa(0.6)
	_check("colher N: conta as unidades e paga", q.status(CORRE) == "done" and player.money == dinheiro + 7, [q.status(CORRE), player.money - dinheiro])
	_check("a recompensa pede o aviso da tecla", GameData.world_flags.get("premios", []) == ["semente"], GameData.world_flags.get("premios"))
	GameData.player_level = 1
	av.atual = {}
	_check("o aviso sai", av._premio() and av.atual.id == "semente" and av.teclas(av.atual) == ["T"], av.atual)
	av.premio("semente")
	_check("uma vez só", not av._premio())
	av.set_process(true)
	c.queue_free()
	fora.queue_free()

# ─── Conversa alta e matar ───────────────────────────────────────────────────

func _papo() -> void:
	await _zera()
	var a := npc("brasa_mira", centro() + Vector2(150, 0))
	var b := npc("brasa_bruno", centro() + Vector2(180, 0))
	var falas := PlayerLog.count("npc_said")
	_check("conversa: começa entre os dois", _chama(PAPO) and fav.fase == "papo", [fav.momento(), fav.serve(PAPO)])
	var ouviu: bool = await _ate(func(): return PlayerLog.count("npc_said") >= falas + 2)
	_check("conversa: fala alto e de passagem se ouve", ouviu and q.status(PAPO) == "none" and Favores.aberto == PAPO)
	player.global_position = a.global_position + Vector2(-40, 0)
	var pediu: bool = await _ate(func(): return fav._chamou)
	_check("conversa: chegar perto abre o pedido", pediu)
	q.on_event("kill", {"type": "wolf", "tag": "t_favor_lobos", "pos": centro(), "by_player": true})
	_check("conversa: aceita falando com um deles", _diz(PAPO, "q_t_favor_conversa_sim", a) and q.status(PAPO) == "active")
	await _pausa(0.6)
	_check("conversa: os dois voltam à vida", a.escort_to == Vector2.INF and b.escort_to == Vector2.INF)
	var obj: Dictionary = q.current_node(PAPO).objectives[0]
	_check("matar: antes de aceitar não conta", q.objective_progress(PAPO, obj) == [0, 3])
	var pasto := q.place_pos(PAPO, {"place": "pasto"})
	q.on_event("kill", {"type": "wolf", "tag": "t_favor_lobos", "pos": pasto, "by_player": true})
	_check("matar: conta no lugar pedido", q.objective_progress(PAPO, obj) == [1, 3])
	var dinheiro: int = player.money
	q.on_event("kill", {"type": "wolf", "tag": "t_favor_lobos", "pos": pasto + Vector2(2000, 0), "by_player": true})
	_check("matar: o bicho da missão que fugiu conta onde cair", q.objective_progress(PAPO, obj) == [2, 3])
	q.start("favor_lobo", null, "matar", {"silent": true})
	var lobo: Dictionary = q.state("favor_lobo")
	lobo.count["lobos"] = 1
	for e in lobo.enemies:
		e.left = 0
	await _pausa(1.0)
	_check("matar: save em que um caiu longe se acerta sozinho", str(lobo.node) == "avisar", lobo)
	GameData.quests.erase("favor_lobo")
	q.on_event("kill", {"type": "wolf", "tag": "t_favor_lobos", "pos": pasto, "by_player": true})
	_check("matar N: completa e paga", q.status(PAPO) == "done" and player.money == dinheiro + 9, q.status(PAPO))
	get_tree().call_group("enemies", "queue_free")

# ─── Carregar junto ──────────────────────────────────────────────────────────

func _pega() -> bool:
	if not _chama(CARGA):
		return false
	player.global_position = mgr.carga.global_position
	mgr.carga.interact(player)
	return await _ate(func(): return q.status(CARGA) == "active")

func _carga() -> void:
	await _zera()
	var n := _dono(CARGA, 100.0)
	_check("carga: chega com a peça no chão", _chama(CARGA) and mgr.carga.fase == "espera" and mgr.carga.quem == n, mgr.carga.fase)
	mgr.carga._t = 0.0
	var sumiu: bool = await _ate(func(): return Favores.aberto == "")
	_check("carga: ignorada, some sozinha", sumiu and Favores.feito(CARGA).fim == "ignorou" and q.status(CARGA) == "none")
	await _zera()
	n = _dono(CARGA, 100.0)
	_check("carga: pegar do outro lado é aceitar", await _pega())
	mgr.carga.interact(player)
	var largou: bool = await _ate(func(): return q.status(CARGA) != "active")
	_check("carga: largar acaba o favor, sem travar", largou and q.state(CARGA).ending == "largou", q.state(CARGA))
	await _zera()
	n = _dono(CARGA, 100.0)
	await _pega()
	_recarrega()
	fav._levando = ""
	mgr.carga._acaba("")
	var voltou: bool = await _ate(func(): return q.status(CARGA) == "none")
	_check("carga: save no meio do caminho desfaz e o favor pode voltar", voltou and Favores.vez(CARGA) == 0, Favores.feito(CARGA))
	await _zera()
	n = _dono(CARGA, 100.0)
	var dinheiro: int = player.money
	await _pega()
	n.position = mgr.carga.destino
	player.global_position = mgr.carga.destino + Vector2(20, 0)
	var chegou: bool = await _ate(func(): return q.status(CARGA) == "done")
	_check("carga: chegando, o favor termina e paga", chegou and player.money == dinheiro + 5, [q.status(CARGA), player.money - dinheiro])

# ─── Entre vilas ─────────────────────────────────────────────────────────────

func _aceita_vale() -> VillagerNpc:
	await _zera()
	var n := _dono(VALE)
	if _chama(VALE):
		_diz(VALE, "q_t_favor_vale_sim", n)
	await _pausa(0.6)
	return n

func _entre_vilas() -> void:
	var caneca := ItemConfig.ID.CANECA
	var nabo := ItemConfig.ID.NABO
	player.remove_item(caneca, player.item_count(caneca))
	player.remove_item(nabo, player.item_count(nabo))
	var n: VillagerNpc = await _aceita_vale()
	_check("vale: aceito, leva a caneca", q.status(VALE) == "active" and player.item_count(caneca) == 1)
	var obj: Dictionary = q.current_node(VALE).objectives[0]
	var areas := q.search_areas(VALE)
	_check("vale: o mapa marca a outra vila", areas.any(func(a): return (mgr.villages["vale_lua"].bbox as Rect2).grow(200).has_point(a.world)), areas)
	_check("vale: só quem recebe aceita a entrega", not _diz(VALE, "q_t_favor_vale_entrega", n))
	player.global_position = mgr.villages["vale_lua"].center
	var la := npc(LONGE, player.global_position + Vector2(30, 0))
	_check("vale: entrega na outra vila", _diz(VALE, "q_t_favor_vale_entrega", la) and player.item_count(caneca) == 0)
	await _ate(func(): return QuestRules.node(VALE) == "buscar")
	player.collect_item(nabo, 1)
	await _pausa(0.6)
	_check("vale: busca mostra 1 de 2", q.objective_progress(VALE, q.current_node(VALE).objectives[0]) == [1, 2])
	player.collect_item(nabo, 1)
	var trazer: bool = await _ate(func(): return QuestRules.node(VALE) == "trazer")
	var dinheiro: int = player.money
	player.global_position = centro()
	n = _dono(VALE)
	_check("vale: traz de volta e recebe", trazer and _diz(VALE, "q_t_favor_vale_volta", n) and await _ate(func(): return q.status(VALE) == "done")
		and player.money == dinheiro + 15, [q.status(VALE), player.money - dinheiro])
	n = await _aceita_vale()
	n.state.alive = false
	mgr.commit(n.state)
	var morto: bool = await _ate(func(): return q.status(VALE) != "active")
	_check("dono morto depois de aceito: o favor acaba", morto and q.state(VALE).ending == "perdeu" and _log("perdeu", VALE), q.state(VALE))
	n.state.alive = true
	mgr.commit(n.state)
