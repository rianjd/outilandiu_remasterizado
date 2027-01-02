extends Node
# Os começos (data/quests/comeco_*.json), pelo de Brasa: só quem nasceu ali, os dois finais, a cobrança
# dos dias 3 a 8 e a volta no 9, quem vai direto, uma vez por vida, a água na hora certa, o cesto na
# parada da carroça e o chão dos pontos. Sai 1 se algo falhar.
#   godot --headless --path . res://tests/Comeco.tscn -- --saves-dir=<pasta nova>

var Q := "comeco_brasa"
const NICO := "brasa_fisher_nico"
const MAURO := "tharion_merchant_0026_mauro"
var world: Node
var player: Player
var mgr: NpcManager
var q: Node
var ok := 0
var fail := 0

func _ready() -> void:
	if not Array(OS.get_cmdline_user_args()).any(func(a): return a.begins_with("--saves-dir=")):
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(1)
		return
	GameData.current_slot = 0
	await _mundo()
	await _so_quem_nasceu()
	await _chao()
	await _verdade()
	await _jura()
	await _outra_vida()
	for c in CASOS:
		Q = c.q
		_mundo_limpo()
		await _comum(c)
		for final in c.finais:
			await call("_joga_" + str(c.cidade), final)
			_voltas(c.cidade, final)
	await _porta()
	print("COMECO ", ok, " OK ", fail, " FAIL")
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
	mgr = world.npc_manager
	q = mgr.quests
	player = world.get_node("Player")
	world.enemy_spawner.spawn_timer.stop()
	player.take_damage_filter = func(_d): return false
	_hora(12.0)
	await _pausa(1.0)

func _pausa(s: float) -> void:
	await get_tree().create_timer(s).timeout

func _hora(h: float) -> void:
	world.day_night.freeze_hour = h
	world.day_night.set_hour(h)

func _vai(p: Vector2, s := 1.5) -> void:
	player.global_position = p
	await _pausa(s)

func _lugar(nome: String) -> Vector2:
	return q.place_pos(Q, QuestDB.get_quest(Q).places[nome])

func _novo(especie: String, cidade: String) -> void:
	await _vai(GameData.start_position("ravendell"), 0.2)
	GameData.new_game(0, "Teste", especie, cidade)
	mgr.states.clear()
	# jogo novo: nenhum corpo nem paradeiro da partida anterior
	for n in mgr.npcs.values().filter(is_instance_valid):
		n.free()
	mgr.npcs.clear()
	mgr.paradeiro.vistos.clear()
	for p in get_tree().get_nodes_in_group("pontos_de_missao"):
		p.free()
	q._interacts.clear()

func _npc(id: String) -> VillagerNpc:
	var d := mgr.def_of(id)
	return mgr.npcs[id] if is_instance_valid(mgr.npcs.get(id)) else mgr.force_spawn(d, d.assento if d.assento != Vector2.INF else player.global_position)

func _vale(quem: String, tid: String) -> bool:
	var t: Dictionary = QuestDB.get_quest(Q).topics.filter(func(x): return x.id == tid)[0]
	return DialogueRules.check(t.requires, mgr.context(_npc(quem)))

# Diz, se o jogo deixa dizer agora
func _diz(quem: String, tid: String) -> bool:
	var t: Dictionary = mgr.topics().get_topic(tid)
	var vale := not t.is_empty() and DialogueRules.check(t.get("requires", {}), mgr.context(_npc(quem)))
	if not vale:
		for x in QuestDB.get_quest(Q).topics:      # resposta escrita dentro do tópico
			for r in x.get("replies", []):
				vale = vale or (str(r.get("id", "")) == tid)
	if vale:
		mgr.run_topic(_npc(quem), tid)
	return vale

func _ponto(id: String) -> QuestInteract:
	for p in get_tree().get_nodes_in_group("pontos_de_missao"):
		if str(p.spec.get("id", "")) == id and not p.is_queued_for_deletion():
			return p
	return null

func _usa(id: String) -> bool:
	var p := _ponto(id)
	if p == null or not p._serve() or (p.done() and bool(p.spec.get("once", true))):
		return false
	p.work_done(player)
	return true

func _comeca() -> void:
	await _vai(_lugar("corrego"), 2.0)

func _so_quem_nasceu() -> void:
	for caso in [["human", "brasa", true], ["ferano", "brasa", true], ["human", "ravendell", false], ["dude", "ravendell", false]]:
		await _novo(caso[0], caso[1])
		await _comeca()
		_check("%s nascido em %s: %s" % [caso[0], caso[1], "começa" if caso[2] else "não começa"], (q.status(Q) != "none") == caso[2], q.status(Q))
		await _vai(GameData.start_position("brasa"), 0.3)
		_check("%s de %s: a chamada %s" % [caso[0], caso[1], "é dele" if caso[2] else "não é dele"],
			DialogueRules.check(QuestDB.get_quest(Q).chamada.quando, q.env_for(Q)) == caso[2])

# Os pontos do chão: livres e com caminho da vila até eles
func _chao() -> void:
	await _novo("human", "brasa")
	for nome in ["capim", "rastro", "pedras", "parada"]:
		var p := _lugar(nome)
		await _vai(p + Vector2(0, 48), 2.0)
		var caminho: PackedVector2Array = world.nav.path(GameData.start_position("brasa"), p)
		_check("%s em chão livre %s" % [nome, p], world.is_walkable(p), _perto(p))
		_check("%s alcançável da vila" % nome, not caminho.is_empty() and caminho[-1].distance_to(p) <= QuestInteract.REACH,
			[caminho.size(), caminho[-1] if not caminho.is_empty() else null])
	var carro := mgr.carroca.lugar("brasa")
	var cesto := _lugar("parada")
	var d: Array = Carroca.virada("brasa")
	var caixa := Carroca.caixa(d[0], d[1])
	print("CARROCA parada=", Carroca.parada("brasa"), " real=", carro, " dir=", d, " cesto=", cesto)
	_check("cesto ao lado da carroça, fora do corpo dela", cesto.distance_to(carro) <= 64.0 and not Rect2(carro + caixa.position, caixa.size).intersects(Rect2(cesto - Vector2(12, 9), Vector2(24, 9))), [carro, cesto])

# o ponto livre mais perto, para acertar o dado quando o teste falha
func _perto(p: Vector2) -> Vector2:
	for r in range(1, 12):
		for i in r * 8:
			var at := p + Vector2.from_angle(TAU * i / (r * 8)) * r * 8.0
			if world.is_walkable(at):
				return at - p
	return Vector2.INF

func _verdade() -> void:
	await _novo("human", "brasa")
	_hora(18.0)
	await _comeca()
	_check("começa no córrego", q.status(Q) == "active" and QuestRules.node(Q) == "rego", QuestRules.node(Q))
	mgr.learn("agua_sobe")
	_check("Nico conta da água", _diz(NICO, "q_agua_nico_vai"))
	_check("rega de tardinha", _usa("rego_tarde"))
	await _pausa(1.0)
	_check("viu a água: conta", QuestRules.node(Q) == "conta", QuestRules.node(Q))
	_check("conta ao Nico", _diz(NICO, "q_agua_nico_conta"))
	await _pausa(1.0)
	await _vai(_lugar("parada") + Vector2(40, 30), 2.0)
	var c := _ponto("cesto_chega")
	_check("cesto à vista às 18h", c != null and c.aparece() and c._spr.texture != null and c._spr.visible)
	_hora(12.0)
	await _pausa(1.0)
	_check("sem cesto ao meio-dia, e nada barra o passo", c != null and not c._spr.visible and c._body.get_child(0).disabled)
	_hora(18.0)
	await _pausa(1.0)
	_check("olha o cesto", _usa("cesto_chega"))
	await _pausa(1.0)
	_check("cesto visto: pedido", QuestRules.node(Q) == "pedido", QuestRules.node(Q))
	_check("Nico pede", _diz(NICO, "q_peixe_nico_pede") and _diz(NICO, "q_peixe_nico_levo"))
	await _pausa(1.0)
	_check("pedido feito: carroça", QuestRules.node(Q) == "carroca", QuestRules.node(Q))
	await _vai(_lugar("capital"), 3.0)
	_check("chegou a Tharion", QuestRules.node(Q) == "na_capital", QuestRules.node(Q))
	_check("conta a verdade a Mauro", _diz(MAURO, "q_peixe_mauro_verdade"))
	await _pausa(1.0)
	_check("final verdade: feita e marcada", q.status(Q) == "done" and GameData.world_flags.has("comeco_brasa_verdade") and GameData.world_flags.has("comeco_feito"),
		[q.status(Q), QuestRules.node(Q)])
	_check("Nico comenta a verdade", _vale(NICO, "q_peixe_v_nico"))
	await _comeca()
	_check("concluída não se oferece de novo", q.status(Q) == "done" and not _vale(MAURO, "q_peixe_mauro_direto"))
	var agua := _agua()
	_check("água: nada ao meio-dia", agua.forca(12.0) == 0.0 and agua.forca(16.99) == 0.0 and agua.forca(22.0) == 0.0)
	_check("água: entra e sai aos poucos", agua.forca(17.05) < 0.1 and agua.forca(21.95) < 0.1 and agua.forca(18.5) == 1.0)
	_check("água: desce, vira e sobe", agua.passo(17.0) < 0.0 and agua.passo(19.0) > 0.0)
	await _vai(_lugar("corrego"), 1.0)
	_check("água à vista no córrego depois da missão", agua.visible and agua._corrente.visible)
	await _vai(GameData.start_position("ravendell"), 1.0)
	_check("longe da tela a água não é desenhada", not agua.visible)

func _agua() -> Fenomeno:
	return get_tree().get_first_node_in_group("fenomenos")

func _dia(n: int) -> void:     # a jura fica n dias para trás
	GameData.world_flags.dias["comeco_brasa_jura"] = int(q.now_hours / 24.0) - n

func _jura() -> void:
	await _novo("human", "brasa")
	_hora(12.0)
	await _vai(_lugar("capital"), 3.0)
	_check("vai direto sem começar: Mauro abre", _diz(MAURO, "q_peixe_mauro_direto") and QuestRules.node(Q) == "na_capital", [q.status(Q), QuestRules.node(Q)])
	await _novo("human", "brasa")
	await _comeca()
	await _vai(_lugar("capital"), 3.0)
	_check("começou e vai direto: chega", QuestRules.node(Q) == "na_capital", QuestRules.node(Q))
	_check("jura que não sabe de nada", _diz(MAURO, "q_peixe_mauro_jura"))
	await _pausa(1.0)
	_check("final jura: feita e marcada", q.status(Q) == "done" and GameData.world_flags.has("comeco_brasa_jura") and GameData.world_flags.get("dias", {}).has("comeco_brasa_jura"),
		[q.status(Q), QuestRules.node(Q)])
	_check("antes do dia 3, a vila só repete a jura", _vale(NICO, "q_peixe_j_nico") and not _vale(NICO, "q_peixe_x_nico"))
	for n in [2, 3, 5, 8, 9, 12]:
		_dia(n)
		var cobra: bool = n >= 3 and n <= 8
		_check("dia %d: cobrança %s" % [n, "sim" if cobra else "não"], _vale(NICO, "q_peixe_x_nico") == cobra and _vale(MAURO, "q_peixe_x_mauro_abre") == cobra)
		_check("dia %d: volta a comprar %s" % [n, "sim" if n >= 9 else "não"], _vale(NICO, "q_peixe_x_nico_volta") == (n >= 9))

func _outra_vida() -> void:
	# feita com a jura (do bloco anterior), no meio da cobrança
	_dia(5)
	_morre("brasa")
	_check("outra vida: sem marcas nem missão do começo", not GameData.quests.has(Q) and not GameData.world_flags.keys().any(func(k): return str(k).begins_with("comeco_")),
		[GameData.quests.get(Q), GameData.world_flags.keys()])
	_check("outra vida: ninguém cobra a jura", not _vale(NICO, "q_peixe_x_nico") and not _vale(NICO, "q_peixe_x_nico_volta") and not _vale(MAURO, "q_peixe_x_mauro_abre"))
	await _comeca()
	_check("renascido em Brasa: começa de novo", q.status(Q) == "active" and QuestRules.node(Q) == "rego", [q.status(Q), QuestRules.node(Q)])
	# no meio da missão
	_morre("ravendell")
	_check("morreu no meio: nada fica", not GameData.quests.has(Q), GameData.quests.get(Q))
	await _comeca()
	_check("renascido em outro lugar: não começa", q.status(Q) == "none", q.status(Q))

func _morre(onde: String) -> void:
	for p in get_tree().get_nodes_in_group("pontos_de_missao"):
		p.free()
	q._interacts.clear()
	Rebirth.morre(mgr)
	GameData.between_lives.nasce = {"species": "human", "village": onde}
	Rebirth.nasce("Outro", {})
	mgr.states.clear()
	for n in mgr.npcs.values().filter(is_instance_valid):
		n.state = mgr.state(n.def.id)

# ─── Maré e Brisa ────────────────────────────────────────────────────────────
const CASOS := [
	{"q": "comeco_mare", "cidade": "mare", "povo": "ribeirino", "inicio": "remos", "no": "remos",
		"direto": ["tharion_merchant_0013_kira", "q_mare_kira_direto"], "finais": ["breu", "xarope"]},
	{"q": "comeco_brisa", "cidade": "brisa", "povo": "verdanos", "inicio": "mudas", "no": "mudas",
		"direto": ["tharion_merchant_0007_flora", "q_brisa_flora"], "finais": ["encosta", "beira"]},
	{"q": "comeco_ravendell", "cidade": "ravendell", "povo": "cinzento", "inicio": "arvore", "no": "janela",
		"direto": [FOSCO, "q_rav_irmao_direto"], "no_direto": "capital", "finais": ["traz", "deixa"]}]
const VESNA := "ravendell_villager_16_vesna"
const FOSCO := "tharion_guard_0041_gris"
const ELIO := "mare_fisher_0074_darian"
const BAEL := "tharion_villager_0074_bael"

func _mundo_limpo() -> void:
	_hora(12.0)

func _comum(c: Dictionary) -> void:
	for caso in [[c.povo, c.cidade, true], [c.povo, "mare" if c.cidade == "ravendell" else "ravendell", false], ["human", c.cidade, false]]:
		await _novo(caso[0], caso[1])
		await _vai(_lugar(c.inicio), 2.0)
		_check("%s: %s de %s %s" % [Q, caso[0], caso[1], "começa" if caso[2] else "não começa"],
			(q.status(Q) != "none") == caso[2] and DialogueRules.check(QuestDB.get_quest(Q).chamada.quando, q.env_for(Q)) == caso[2], q.status(Q))
	await _novo(c.povo, c.cidade)
	var casa := GameData.start_position(c.cidade)
	for nome in QuestDB.get_quest(Q).places:
		if nome == "capital":
			continue
		var p := _lugar(nome)
		await _vai(p + Vector2(0, 48), 1.5)
		var caminho: PackedVector2Array = world.nav.path(casa, p)
		_check("%s: %s em chão livre e alcançável" % [Q, nome], world.is_walkable(p) and not world.enemy_spawner.na_estrada(p)
			and not caminho.is_empty() and caminho[-1].distance_to(p) <= QuestInteract.REACH, [p, _perto(p), caminho[-1] if not caminho.is_empty() else null])
	await _descoberto()
	# quem vai direto a Tharion
	await _novo(c.povo, c.cidade)
	await _vai(_lugar("capital"), 2.0)
	_check("%s: direto a Tharion, sem arma" % Q, not player.has_weapon() and _diz(c.direto[0], c.direto[1]) and QuestRules.node(Q) == str(c.get("no_direto", "longe")), [q.status(Q), QuestRules.node(Q)])
	# renascer
	await _vai(_lugar(c.inicio), 1.0)
	_morre(c.cidade)
	_check("%s: outra vida não herda" % Q, not GameData.quests.has(Q) and not GameData.world_flags.keys().any(func(k): return str(k).begins_with(Q)), [GameData.quests.get(Q), GameData.world_flags.keys()])
	await _vai(_lugar(c.inicio), 2.0)
	_check("%s: renascido no mesmo lugar começa de novo" % Q, (q.status(Q) == "active") == (GameData.player_species == c.povo), [GameData.player_species, q.status(Q)])

# Nada do mapa desenhado por cima (árvore, casa, enfeite com a base mais abaixo): de toda
# peça posta no chão, e de cada lugar, onde fica a pessoa e o jogador que interage
func _descoberto() -> void:
	for p in get_tree().get_nodes_in_group("pontos_de_missao"):
		if p.qid != Q or p.spec.has("pousos") or QuestInteract.medida(p.peca()).is_empty():     # o bicho anda: é visto no _joga
			continue
		await _vai(p.global_position + Vector2(0, 48), 1.0)
		var ruins := []
		for c in [p] + p._copias:
			ruins.append_array(_por_cima(_desenho(c._spr), c.global_position.y))
		_check("%s: nada em cima da peça %s" % [Q, p.spec.id], ruins.is_empty(), ruins)
	for nome in QuestDB.get_quest(Q).places:
		if nome == "capital":
			continue
		var at := _lugar(nome)
		await _vai(at + Vector2(0, 48), 1.0)
		var ruins := _por_cima(Rect2(at + Vector2(-12, -30), Vector2(24, 54)), at.y)
		_check("%s: %s descoberto para quem está ali" % [Q, nome], ruins.is_empty(), ruins)

# o retângulo do que a figura de fato pinta
func _desenho(s: Sprite2D) -> Rect2:
	var r := s.get_rect()
	var img := s.texture.get_image()
	if img and not s.region_enabled and s.vframes == 1:
		var quadro := img.get_region(Rect2i(Vector2i(s.frame * int(r.size.x), 0), Vector2i(r.size)))
		var u := Rect2(quadro.get_used_rect())
		r = Rect2(r.position + u.position, u.size)
	return s.get_global_transform() * r

func _por_cima(r: Rect2, base: float) -> Array:
	var out := []
	for n in world.work_spots.get_children():
		if not (n is ChoppableTree or n is PackSprite) or n.position.y <= base or n.position.distance_to(r.get_center()) > 300.0:
			continue
		for s in n.find_children("*", "Sprite2D", true, false):
			if s.is_visible_in_tree() and s.texture and _desenho(s).intersects(r):
				out.append([n.position - GameData.start_position(str(QuestDB.get_quest(Q).places.values()[0].at)), n.get("variant")])
				break
	return out

# as falas das voltas: cada uma vale no dia dela (só as que não pedem mais nada)
func _voltas(cidade: String, final: String) -> void:
	var flag := "%s_%s" % [Q, final]
	var so := ["npc_id", "player_species", "player_village", "quest", "world_flag", "flag_dias_min", "not_flag_dias_min"]
	var hoje := int(q.now_hours / 24.0)
	var n := 0
	var ruins := []
	for t in QuestDB.get_quest(Q).topics:
		var r: Dictionary = t.requires
		if not r.get("world_flag", {}).has(flag) or not r.keys().all(func(k): return k in so):
			continue
		var dia := int(r.get("flag_dias_min", {}).get(flag, 0))
		GameData.world_flags.dias[flag] = hoje - dia
		n += 1
		if not _vale(str(r.npc_id[0]), str(t.id)):
			ruins.append(t.id)
		if dia > 0:
			GameData.world_flags.dias[flag] = hoje - dia + 1
			if _vale(str(r.npc_id[0]), str(t.id)):
				ruins.append("cedo " + str(t.id))
	_check("%s %s: %d falas de volta, cada uma no seu dia" % [cidade, final, n], n > 0 and ruins.is_empty(), ruins)

func _passa(horas: float, h: float) -> void:     # o nó fica "horas" para trás e o relógio vai a h
	q.state(Q)["node_since"] = float(q.state(Q).node_since) - horas
	_hora(h)
	await _pausa(1.5)

func _a_vista(id: String) -> bool:
	var p := _ponto(id)
	return p != null and p._spr.visible and p._spr.texture != null

func _corpo(id: String) -> VillagerNpc:     # o corpo que o jogo pôs, sem forçar
	var n = mgr.npcs.get(id)
	return n if is_instance_valid(n) else null

func _fora_da_rua(id: String) -> bool:
	return bool(mgr.block_for(mgr.def_of(id), mgr.hour()).get("away", false))

func _joga_mare(final: String) -> void:
	await _novo("ribeirino", "mare")
	_hora(12.0)
	await _vai(_lugar("remos"), 2.0)
	await _vai(_lugar("barco") + Vector2(0, 40), 2.0)
	_check("barco no costão ao meio-dia, e barra o passo", _a_vista("barco_dia") and not _a_vista("barco_manha") and not _ponto("barco_dia")._body.get_child(0).disabled)
	_check("remos no chão e remo encostado", _a_vista("remos_chao") and _a_vista("remo_parede") and not _ponto("remo_parede").can_interact(player))
	_hora(2.0)
	await _pausa(1.5)
	_check("barco continua de noite", _a_vista("barco_noite"))
	_hora(8.0)
	await _pausa(1.5)
	_check("de manhã o casco está molhado", _a_vista("barco_manha") and not _a_vista("barco_dia") and _usa("barco_manha"))
	_hora(12.0)
	_check("Elio dá as moedas", _diz(ELIO, "q_mare_elio_peco"))
	await _pausa(1.5)
	_check("dilema em Tharion", QuestRules.node(Q) == "capital", QuestRules.node(Q))
	await _vai(_lugar("capital"), 2.0)
	var loja: Array = ["tharion_merchant_0013_kira", "q_mare_kira_leva"] if final == "breu" else ["tharion_healer_0018_koa", "q_mare_koa_leva"]
	_check("compra o " + final, _diz(loja[0], loja[1]))
	await _pausa(1.5)
	_check("leva o " + final, QuestRules.node(Q) == "leva_" + final, QuestRules.node(Q))
	await _vai(_lugar("barco") + Vector2(0, 60), 2.0)
	_check("entrega ao Elio", _diz(ELIO, "q_mare_ent_breu_vai" if final == "breu" else "q_mare_ent_xar_vivo"))
	await _pausa(1.5)
	if final == "breu":
		_hora(20.0)
		await _pausa(1.5)
		_check("noite do breu: um barco só, o casco preto", QuestRules.node(Q) == "noite_breu" and _a_vista("casco_preto") and not _a_vista("barco_dia"), QuestRules.node(Q))
		await _vai(_lugar("barco") + Vector2(0, 60), 3.0)
		var antes := _corpo(ELIO) != null
		await _passa(12.0, 4.5)
		_check("sai antes do sol", QuestRules.node(Q) == "foi_breu" and _fora_da_rua(ELIO), QuestRules.node(Q))
		_check("Elio não some na tela", not antes or _corpo(ELIO) != null, "sumiu de uma vez")
		_check("o barco some com ele", not _a_vista("casco_preto") and not _a_vista("barco_dia") and not _a_vista("barco_manha") and not _a_vista("barco_noite") and not _a_vista("remos_chao"))
		_hora(12.0)
		await _passa(40.0, 12.0)
		_check("40 h: ainda fora", QuestRules.node(Q) == "foi_breu", QuestRules.node(Q))
		await _passa(9.0, 12.0)
	_check("final %s: feita e marcada" % final, q.status(Q) == "done" and GameData.world_flags.has("comeco_mare_" + final) and GameData.world_flags.has("comeco_feito"), [q.status(Q), QuestRules.node(Q)])
	await _pausa(1.0)
	_check("depois do fim o barco e o Elio estão na vila", _a_vista("barco_dia") and not _fora_da_rua(ELIO))

func _joga_brisa(final: String) -> void:
	await _novo("verdanos", "brisa")
	_hora(12.0)
	# chega pela vila, como na estrada: o laço ainda está fora da tela quando a missão começa
	await _vai(_lugar("mudas") + Vector2(-60, 400), 4.0)
	for i in 40:     # a lista de quem criar se refaz de tempos em tempos
		if _corpo(BAEL) != null:
			break
		await _pausa(0.5)
	_check("Bael já nasce no laço, fora da tela, sem caminhada", _corpo(BAEL) != null and _corpo(BAEL).global_position.distance_to(_lugar("laco")) < 64.0
		and mgr.fora_da_vista(_lugar("laco")), [_corpo(BAEL).global_position if _corpo(BAEL) else null, _lugar("laco")])
	await _vai(_lugar("mudas") + Vector2(0, 40), 2.0)
	var fileira := [_ponto("muda_torta"), _ponto("mudas_retas")]
	var tortas: int = 1 + fileira[0]._copias.size()
	var retas: int = 1 + fileira[1]._copias.size()
	_check("de 6 a 9 mudas desenhadas, quase todas tortas", tortas + retas >= 6 and tortas + retas <= 9 and retas in [1, 2]
		and fileira.all(func(p): return p._copias.all(func(c): return c._spr.visible and c._spr.texture != null and not c.can_interact(player))), [tortas, retas])
	_check("muda torta e laço à vista", _a_vista("muda_torta") and _a_vista("laco_vazio") and _usa("muda_torta"))
	var o: Dictionary = mgr.paradeiro.onde(mgr.def_of(BAEL))
	_check("quem não foi visto já está no laço, sem caminhada", o.chegou and o.pos.distance_to(_lugar("laco")) < 1.0, o)
	await _vai(_lugar("laco") + Vector2(-60, 60), 4.0)
	var b := _corpo(BAEL)
	_check("Bael está no laço", b != null and b.global_position.distance_to(_lugar("laco")) < 64.0, [b.global_position if b else null, _lugar("laco"), mgr.block_for(mgr.def_of(BAEL), mgr.hour())])
	_check("solta o Bael", _diz(BAEL, "q_brisa_bael_abro"))
	var antes: Vector2 = b.global_position if b else Vector2.ZERO
	await _pausa(1.5)
	_check("Bael não pula para o galpão", b == null or (is_instance_valid(b) and b.global_position.distance_to(antes) < 120.0), [antes, b.global_position if is_instance_valid(b) else null])
	_check("pedido do Bael", QuestRules.node(Q) == "galpao" and _diz(BAEL, "q_brisa_bael_vou"), QuestRules.node(Q))
	await _pausa(1.5)
	await _vai(_lugar("capital"), 2.0)
	_check("Flora entrega o saco", QuestRules.node(Q) == "capital" and _diz("tharion_merchant_0007_flora", "q_brisa_flora_" + final), QuestRules.node(Q))
	await _pausa(1.5)
	await _vai(_lugar(final) + Vector2(0, 40), 2.0)
	_check("antes de plantar não há muda", QuestRules.node(Q) == "leva_" + final and not _a_vista("planta_" + final), QuestRules.node(Q))
	_check("planta", _usa("planta_" + final))
	await _pausa(1.5)
	_check("muda em pé, Bael ainda na vila", QuestRules.node(Q) == "fica_" + final and _a_vista("planta_" + final) and not _a_vista("torta_" + final) and not _fora_da_rua(BAEL), QuestRules.node(Q))
	if final == "encosta":
		await _javali()
	await _passa(36.0, 4.5)
	if final == "encosta":      # o que sobrou vivo não some com o fim da missão; só longe da tela, como bicho de missão
		var vivos := _javalis()
		_check("javali que sobrou continua ali no fim", q.status(Q) == "done" and vivos.size() == 1, vivos.size())
		await _vai(GameData.start_position("ravendell"), 1.5)
		world.enemy_spawner._check_and_spawn()
		await _pausa(0.5)
		_check("longe dali, o javali sai do mundo", _javalis().is_empty(), _javalis().size())
		await _vai(_lugar(final) + Vector2(0, 40), 2.0)
		_check("e não volta", _javalis().is_empty(), _javalis().size())
	_check("final %s: feita e marcada" % final, q.status(Q) == "done" and GameData.world_flags.has("comeco_brisa_" + final) and GameData.world_flags.has("comeco_feito"), [q.status(Q), QuestRules.node(Q)])
	_hora(12.0)
	await _pausa(1.5)
	_check("amanhecem tortas", _a_vista("torta_" + final) and not _a_vista("planta_" + final))
	var d := mgr.def_of(BAEL)
	_check("Bael volta a Tharion", not mgr.block_for(d, mgr.hour()).has("quest"), mgr.block_for(d, mgr.hour()))

func _javalis() -> Array:
	return get_tree().get_nodes_in_group("enemies").filter(func(e): return str(e.get_meta("quest_tag", "")) == "brisa_javali" and not e.is_dead and not e.is_queued_for_deletion())

func _javali() -> void:
	await _pausa(2.0)
	var v := _javalis()
	_check("dois javalis na encosta", v.size() == 2, v.size())
	if v.is_empty():
		return
	v[0].take_damage(9999.0)
	await _pausa(2.0)
	var left := int(q.state(Q).enemies[0].left)
	_check("javali morto conta", left == 1 and _javalis().size() == 1, [left, _javalis().size()])

# O portão de Tharion sem licença: desarmado ou armado, pedindo se preciso, ele entra e chega
func _porta() -> void:
	var portao: Node = world.get_node("Portao")
	var e: Dictionary = Portao.geo("tharion").entradas[0]
	var fora := Vector2(e.bloco.get_center().x, e.boca + e.s * 40.0)
	var dentro := Vector2(e.bloco.get_center().x, e.boca - e.s * (e.bloco.size.y + 60.0))
	for c in CASOS:
		await _novo(c.povo, c.cidade)
		_hora(12.0)
		await _vai(fora, 3.0)
		for i in 400:
			player.global_position = player.global_position.move_toward(dentro, 3.0)
			if portao.conversando():
				portao.pede()
			await get_tree().physics_frame
			if player.global_position.distance_to(dentro) < 4.0:
				break
		var d := mgr.def_of(c.direto[0])
		var alvo: Vector2 = mgr.door_of(d.work_building)
		if alvo == Vector2.INF:     # posto sem porta: onde a pessoa está
			alvo = mgr.paradeiro.onde(d).get("pos", alvo)
		var caminho: PackedVector2Array = world.nav.path(player.global_position, alvo)
		_check("%s: passa o portão e há caminho até quem procura" % c.cidade, player.global_position.distance_to(dentro) < 4.0 and not caminho.is_empty() and caminho[-1].distance_to(alvo) < 64.0,
			[player.global_position, dentro, caminho.size(), alvo])

# o corvo: nunca some nem surge onde o jogador está olhando (salvo com quem o leva, porta adentro)
var _corvo_antes := {}
var _do_nada: Array = []

func _vigia() -> void:
	var c := _ponto("corvo")
	if c == null:
		_corvo_antes = {}
		return
	var onde: Vector2 = c._spr.global_position
	var agora := {"v": c._spr.visible, "p": onde, "j": player.global_position}
	if not _corvo_antes.is_empty() and _corvo_antes.v != agora.v and _corvo_antes.j.distance_to(agora.j) < 32.0 \
			and not mgr.fora_da_vista(onde if agora.v else _corvo_antes.p) and c._pouso >= 0 and c.spec.pousos[c._pouso].has("em"):
		_do_nada.append([agora.v, onde, QuestRules.node(Q), c.anim])
	_corvo_antes = agora

func _ate(cond: Callable, s := 40.0) -> bool:
	for i in int(s * 4):
		if cond.call():
			return true
		await _pausa(0.25)
	return cond.call()

# pousado no ombro de alguém (jogador ou morador), à vista
func _no_ombro(quem: Node2D) -> bool:
	var c := _ponto("corvo")
	return c != null and quem != null and not c.voando and c._spr.visible and c._spr.global_position.distance_to(quem.global_position) < 24.0

func _joga_ravendell(final: String) -> void:
	await _novo("cinzento", "ravendell")
	_hora(12.0)
	_do_nada.clear()
	_corvo_antes = {}
	get_tree().physics_frame.connect(_vigia)
	await _vai(_lugar("arvore"), 2.0)
	_check("começa ao chegar, com o corvo da missão", q.status(Q) == "active" and QuestRules.node(Q) == "janela" and _ponto("corvo") != null, QuestRules.node(Q))
	var c := _ponto("corvo")
	await _vai(_lugar("arvore") + Vector2(0, 48), 2.0)
	_check("conta os corvos na árvore", _usa("arvore_dia"))
	await _vai(_lugar("janela") + Vector2(0, 30), 2.0)
	_check("de dia não há corvo na janela", not c._spr.visible)
	_hora(21.0)
	_check("de noite ele chega voando", await _ate(func(): return c.voando and c._spr.visible, 3.0))
	_check("pousa no parapeito, com geada", await _ate(func(): return not c.voando and c._spr.visible and c.anim == "parado_geada"), [c.anim, c.voando, c._spr.visible])
	_check("espera perto da janela", _usa("janela_noite"))
	_check("fala quando sai a fala dele", await _ate(func(): return c.anim == "fala_geada"), c.anim)
	_check("sai voando para a estrada", await _ate(func(): return c.voando and c.anim == "voa"), [c.anim, c.voando])
	_check("some só fora da vista, e não volta na mesma noite", await _ate(func(): return not c._spr.visible) and mgr.fora_da_vista(c._spr.global_position), c._spr.global_position)
	await _pausa(2.0)
	_check("viu: conta à Vesna", not c._spr.visible and QuestRules.node(Q) == "contar", QuestRules.node(Q))
	_hora(12.0)
	_check("a Vesna conta e pede", _diz(VESNA, "q_rav_vesna_vi") and _diz(VESNA, "q_rav_pedido") and _diz(VESNA, "q_rav_ped_olho"))
	await _pausa(1.5)
	_check("carroça", QuestRules.node(Q) == "carroca", QuestRules.node(Q))
	await _vai(_lugar("capital") + Vector2(0, 40), 3.0)
	_check("chega a Tharion", QuestRules.node(Q) == "capital", QuestRules.node(Q))
	await _ate(func(): return _corpo(FOSCO) != null, 10.0)
	var fosco := _corpo(FOSCO)
	if fosco:     # no posto ou a caminho da praça: vai até ele
		await _vai(fosco.global_position + Vector2(0, 40), 3.0)
	_check("Fosco achável de dia, com o corvo no ombro", fosco != null and str(mgr.block_for(fosco.def, mgr.hour()).get("quest", "")) == Q and await _ate(func(): return _no_ombro(fosco)),
		[fosco.global_position if fosco else null, _lugar("capital"), c._spr.global_position, c._spr.visible])
	_check("ouve o Fosco", _diz(FOSCO, "q_rav_irmao") and _diz(FOSCO, "q_rav_ir_decide") and _diz(FOSCO, "q_rav_ir_" + final))
	await _pausa(0.2)
	if final == "traz":
		_check("o corvo vem para o ombro do jogador", await _ate(func(): return QuestRules.node(Q) == "leva" and _no_ombro(player)), [QuestRules.node(Q), c._spr.global_position, player.global_position])
		await _vai(_lugar("janela") + Vector2(0, 40), 3.0)
		_check("e vai junto até a vila", await _ate(func(): return _no_ombro(player)))
		_check("entrega à Vesna", _diz(VESNA, "q_rav_entrega") and _diz(VESNA, "q_rav_ent_ele"))
		await _pausa(1.5)
	var dono := VESNA if final == "traz" else FOSCO
	_check("final %s: feita e marcada" % final, q.status(Q) == "done" and GameData.world_flags.has("comeco_ravendell_" + final) and GameData.world_flags.has("comeco_feito"), [q.status(Q), QuestRules.node(Q)])
	await _ate(func(): return _corpo(dono) != null, 10.0)
	var quem := _corpo(dono)
	var onde: Vector2 = quem.global_position if quem else mgr.paradeiro.onde(mgr.def_of(dono)).get("pos", player.global_position)
	await _vai(onde + Vector2(0, 40), 3.0)
	_check("depois do fim, no ombro de " + dono, await _ate(func(): return _no_ombro(_corpo(dono))), [c._spr.global_position, onde, c._spr.visible])
	_check("nunca surgiu nem sumiu da janela à vista", _do_nada.is_empty(), _do_nada)
	get_tree().physics_frame.disconnect(_vigia)
