extends Node
# "Visita come primeiro" (Forte Rubro) no jogo de verdade, com quadros: o velho garantido na roda,
# as peças pelo que está salvo, os dois finais por interação e por conversa, sem ouvir o boato,
# Ossel morto pelo jogador, Torak morto, save antigo, save no meio, virar o dia e várias visitas
# ao mesmo tempo. Sai 1 se algo falhar.
#   godot --headless --path . res://tests/RubroMissao.tscn -- --saves-dir=<pasta nova>

const Q := "visita_come_primeiro"
const OSSEL := "sangue_visita_ossel"
const TORAK := "sangue_lider"
const ASHEN := "sangue_innkeeper_07_ashen"
const SAFA := "sangue_villager_04_safa"
const LOBATO := "sangue_guard_16_lobato"
const PORQUE := ["abrir_couro", SAFA + ":q_rubro_safa_tira"]
const CEIA := ["contar_nos", OSSEL + ":q_rubro_ossel_no"]
# Os dez finais, do nó "nome" em diante. passo: id = ponto no mundo; "quem:tópico" = conversa;
# número = dias dormidos. ganha: confiança por quem; lembra: quem tem o que dizer depois
var FINAIS := {
	"duas_rodas": {"passos": ["dizer_na_roda", 4], "flag": "rubro_duas_rodas",
		"lembra": {TORAK: "q_rubro_mem_torak_nome"}},      # acaba na virada do dia: o velho já saiu
	"prato_do_filho": {"passos": ["dizer_na_roda", "prato_lobato"], "flag": "rubro_prato_do_filho",
		"ganha": {LOBATO: 10}, "lembra": {LOBATO: "q_rubro_mem_prato_lobato", SAFA: "q_rubro_mem_prato_safa"}},
	"roda_emendada": {"passos": PORQUE + ["dizer_na_roda", LOBATO + ":q_rubro_lobato_motivo"], "flag": "rubro_roda_junta",
		"ganha": {LOBATO: 10}, "lembra": {TORAK: "q_rubro_mem_junta_torak", LOBATO: "q_rubro_mem_junta_lobato"}},
	"culpa_de_pena": {"passos": ["queimar_recado", 3, "prato_noivo"], "flag": "rubro_noivado_feito",
		"lembra": {TORAK: "q_rubro_mem_torak_fogo", LOBATO: "q_rubro_mem_noivado_lobato"}},
	"segredo_guardado": {"passos": PORQUE + ["queimar_recado", SAFA + ":q_rubro_safa_queimei"], "flag": "rubro_segredo_guardado",
		"ganha": {SAFA: 15}, "lembra": {SAFA: "q_rubro_mem_guardado_safa", LOBATO: "q_rubro_mem_guardado_lobato"}},
	"o_preco": {"passos": PORQUE + ["dizer_porque", 4], "flag": "rubro_lanca_lobato",
		"lembra": {TORAK: "q_rubro_mem_preco_torak", SAFA: "q_rubro_mem_preco_safa"}},
	"tigela_de_hurko": {"passos": PORQUE + ["dizer_porque", "tigela_hurko"], "flag": "rubro_tigela_hurko",
		"ganha": {SAFA: 10, LOBATO: 10}, "lembra": {"sangue_villager_08_mika": "q_rubro_mem_tigela_mika"}},
	"visita_fala_antes": {"passos": PORQUE + CEIA + ["dizer_tudo", 2], "flag": "rubro_fala_antes",
		"lembra": {TORAK: "q_rubro_mem_fala_torak"}},      # idem: dormindo, o velho vai no dia em que acaba
	"filho_sabe": {"passos": [LOBATO + ":q_rubro_lobato_papel", SAFA + ":q_rubro_safa_filho"], "flag": "rubro_filho_sabe",
		"ganha": {LOBATO: 15, SAFA: 10}, "lembra": {LOBATO: "q_rubro_mem_sabe_lobato", SAFA: "q_rubro_mem_sabe_safa"}},
	"filho_so": {"passos": [LOBATO + ":q_rubro_lobato_papel", 3], "flag": "rubro_filho_so",
		"lembra": {LOBATO: "q_rubro_mem_so_lobato", SAFA: "q_rubro_mem_so_safa"}},
}
const PECAS := ["roda_fogo", "roda_partida", "tronco_pele", "toco", "toco_tombado", "pele_chao", "tigela_virada", "lanca_hurko", "suporte_vazio", "lanca_aberta", "tigela_cheia", "canto_pele", "canto_toco"]
const INTEIRA := ["lanca_hurko", "pele_chao", "roda_fogo", "toco", "tronco_pele"]
var world: Node
var player: Node2D
var ok := 0
var fail := 0
var sem_mapa := {}      # nó (e fatos sabidos) em que o mapa ficaria vazio

func _ready() -> void:
	if not Array(OS.get_cmdline_user_args()).any(func(a): return a.begins_with("--saves-dir=")):
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(1)
		return
	QuestDB.reload_all(true)      # desligada em _ativas.json: o teste liga
	GameData.current_slot = 0
	await _mundo()
	var qual := OS.get_environment("QUAL")      # só estas partes (nomes das funções, com vírgula)
	for p in ["roda_e_visita", "finais", "outros_caminhos", "safa_e_o_velho", "bate_no_velho", "dicas", "ossel_morto", "torak_morto", "saves", "virar_dia", "duas_visitas"]:
		if qual == "" or p in qual.split(","):
			await call("_" + p)
	_check("em todo passo o mapa mostra aonde ir", sem_mapa.is_empty(), sem_mapa.keys())
	print("RUBRO ", ok, " OK ", fail, " FAIL")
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
	world.npc_manager.monta_cena()      # salto de teste = tela nova (à vista, eles chegariam andando)
	await _pausa(2.0)

func roda() -> Vector2:
	return WorldPlaces.pontos("sangue")[0] + Vector2(-24, 104)

func no() -> String:
	return str(GameData.quests.get(Q, {}).get("node", ""))

func estado() -> String:
	return str(GameData.quests.get(Q, {}).get("status", "none"))

func cen() -> Cenario:
	return world.get_node("Cenario")

func dir() -> WorldDirector:
	return world.get_node("WorldDirector")

func pecas() -> Array:
	var out := PECAS.filter(func(id): return cen().no(id) != null)
	out.sort()
	return out

func presente(id := OSSEL) -> bool:
	return GameData.world_actors.has(id) and world.npc_manager.def_of(id) != null and world.npc_manager.is_alive(id)

func na_roda() -> bool:
	return bool(GameData.world_flags.get("velho_na_roda", false))

func zera() -> void:
	for n in get_tree().get_nodes_in_group("interactables"):
		if n is QuestInteract:
			n.free()
	world.quests._interacts.clear()
	GameData.quests.clear()
	GameData.knows.clear()
	GameData.player_tags.clear()
	GameData.world_flags.clear()
	GameData.discoveries = Discovery.VAZIO.duplicate(true)
	GameData.life = 1
	for id in GameData.world_actors.keys():
		if GameData.world_actors[id].has("missao"):
			GameData.world_actors.erase(id)
			world.npc_manager.remove_world_actor(id)
	# cada caso começa com todos vivos
	for id in [OSSEL, TORAK, ASHEN, SAFA, LOBATO]:
		var st: NpcState = world.npc_manager.state(id)
		st.alive = true
		st.health = 1.0
		st.flags.clear()
		world.npc_manager.commit(st)
	cen().atualiza()

func _morador(id: String) -> VillagerNpc:
	var mgr: NpcManager = world.npc_manager
	var n := mgr.force_spawn(mgr.def_of(id), player.global_position + Vector2(60, 0))
	n.state.trust = 20
	n.state.relation_to_player = 40
	return n

func _menu(n: VillagerNpc) -> Array:
	return world.npc_manager.flow.menu(n).map(func(t): return str(t.id))

func _ponto(id: String) -> QuestInteract:
	for n in get_tree().get_nodes_in_group("interactables"):
		if n is QuestInteract and n.qid == Q and str(n.spec.get("id", "")) == id and not n.is_queued_for_deletion():
			return n
	return null

# como o jogador: chega no ponto, vê que pode, e o trabalho termina
func _faz(id: String) -> bool:
	var p := _ponto(id)
	if p == null:
		return false
	player.global_position = p.global_position + Vector2(0, 2)
	await _pausa(0.4)
	if not p.can_interact(player):
		return false
	p.work_done(player)
	await _pausa(1.0)
	return true

func _comeca() -> void:
	zera()
	await _vai(roda() + Vector2(0, 500))
	await _pausa(1.5)
	await _vai(roda() + Vector2(-60, 48))
	await _pausa(1.5)

func _ate_nome() -> void:
	await _comeca()
	await _faz("servir_prato")
	player.collect_item(QuestDB.item_id("CARNE_ASSADA"), 1)
	await _faz("por_carne")
	await _faz("abrir_recado")
	_olha_mapa()

func _roda_e_visita() -> void:
	await _vai(roda() + Vector2(0, 250))
	await _pausa(2.0)
	_check("sem ouvir nada, o velho já está na roda", presente() and na_roda(), [GameData.world_actors.keys(), GameData.world_flags.keys()])
	var d: NpcDef = world.npc_manager.def_of(OSSEL)
	_check("é Ossel, vultari de 72 anos", d != null and d.display_name == "Ossel" and d.species == "vultari" and d.age == 72, d.display_name if d else "")
	_check("tem corpo de vultari, não o do morador que serve de molde", d != null and str(d.look.body) == str(NpcDef.from_dict({"species": "vultari"}).look.body), d.look if d else "")
	_check("tem a flag velho_da_roda", bool(world.npc_manager.state(OSSEL).flags.get("velho_da_roda", false)))
	var lugar: Vector2 = d.assento
	await _vai(lugar + Vector2(-60, 0))
	await _pausa(12.0)
	var n = world.npc_manager.npcs.get(OSSEL)
	_check("fica parado no lugar dele", is_instance_valid(n) and n.position.distance_to(lugar) < 6.0, [n.position if is_instance_valid(n) else null, lugar])
	for h in [3.0, 13.0, 23.0]:
		_check("às %d h o lugar é o mesmo" % h, world.npc_manager.virtual_pos(d, h) == lugar)
	_check("evento do mundo não o mata", dir()._protected(d))
	_check("o boato sai com ele na roda", DialogueRules.check({"world_flag": {"velho_na_roda": true}}, {"world_flags": GameData.world_flags}))
	_check("antes: roda inteira, assentos, pele e lança; sem tigela", pecas() == INTEIRA, pecas())
	# chão livre, fora de rua, e caminho a pé desde a praça
	var presos := []
	for dy in range(-76, 61, 8):
		for dx in range(-86, 109, 8):
			var p := roda() + Vector2(dx, dy)
			if str(world.biome_at(p)) != "redland" or not world.is_walkable(p):
				presos.append([dx, dy, world.biome_at(p)])
	_check("o chão da roda é terra, sem rua nem casa", presos.is_empty(), presos)
	var sv: Vector2 = WorldPlaces.pontos("sangue")[0]
	var ocupados := [Vector2(-112, 150), Vector2(-78, 158), Vector2(-112, 138), Vector2(-24, 148), Vector2(92, 92), Vector2(72, 142)].filter(func(q): return not world.is_walkable(sv + q) or str(world.biome_at(sv + q)) != "redland")
	_check("o canto e os pontos novos são chão livre", ocupados.is_empty(), ocupados)
	var alvo := Vector2i(((roda() + Vector2(-60, 40)) / 16.0).floor())
	var fila := [Vector2i((WorldPlaces.pontos("sangue")[0] / 16.0).floor())]
	var visto := {fila[0]: true}
	var i := 0
	while i < fila.size() and not visto.has(alvo) and visto.size() < 40000:
		var a: Vector2i = fila[i]
		i += 1
		for dv in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			var b: Vector2i = a + dv
			if not visto.has(b) and world.is_walkable(Vector2(b) * 16.0 + Vector2(8, 8)):
				visto[b] = true
				fila.append(b)
	_check("dá para chegar a pé desde a praça", visto.has(alvo), visto.size())

func _dias(n: int) -> void:
	for i in n:
		world.day_night.advance_to_hour(8.0)
		await _pausa(1.5)

# Falar como o jogador: o tópico tem de estar no menu
func _fala(quem: String, topico: String) -> bool:
	var n := _morador(quem)
	await _pausa(0.3)
	if not topico in _menu(n):
		return false
	world.npc_manager.run_topic(n, topico)
	await _pausa(1.0)
	return true

func _passos(caso: String, lista: Array) -> void:
	for p in lista:
		if p is int:
			for i in p:      # acabada a missão, mais um dia manda o velho embora
				if estado() == "active":
					await _dias(1)
			continue
		var par := str(p).split(":")
		var foi: bool = await _faz(par[0]) if par.size() == 1 else await _fala(par[0], par[1])
		_check("%s: %s" % [caso, p], foi, [estado(), no()])
		_olha_mapa()

func _olha_mapa() -> void:
	if estado() == "active" and world.quests.search_areas(Q).is_empty():
		sem_mapa[no() + " " + str(GameData.knows.keys())] = true

func _final(como: String) -> void:
	var f: Dictionary = FINAIS[como]
	await _ate_nome()
	var antes := {}
	for id in f.get("ganha", {}):
		var st: NpcState = world.npc_manager.state(id)
		st.trust = 20
		world.npc_manager.commit(st)
		antes[id] = 20
	for p in f.passos:
		await _passos(como, [p])
		# _morador dá confiança para a conversa acontecer: a conta começa dali
		if p is String and ":" in p and estado() == "active":
			for id in antes:
				antes[id] = world.npc_manager.state(id).trust
	_check(como + ": termina neste final", estado() == "done" and str(GameData.quests[Q].get("ending", "")) == como, [estado(), no()])
	_check(como + ": world_flag " + f.flag, bool(GameData.world_flags.get(f.flag, false)), GameData.world_flags.keys())
	for id in antes:
		var t: int = world.npc_manager.state(id).trust
		_check("%s: %s confia mais" % [como, id], t >= mini(100, int(antes[id]) + int(f.ganha[id])), [antes[id], t])
	_confere_pecas(como)
	for id in f.lembra:
		var m := _menu(_morador(id))
		_check("%s: %s lembra" % [como, id], f.lembra[id] in m, m)

func _confere_pecas(caso: String) -> void:
	var fl: Dictionary = GameData.world_flags
	var p := pecas()
	var partida := fl.has("rubro_nome_dito") and not fl.has("rubro_roda_junta")
	_check(caso + ": roda " + ("partida" if partida else "inteira"), ("roda_partida" if partida else "roda_fogo") in p and not ("roda_fogo" if partida else "roda_partida") in p, p)
	var levou := fl.has("rubro_nome_dito") or fl.has("rubro_lanca_lobato")
	_check(caso + ": a lança " + ("saiu" if levou else "fica"), ("suporte_vazio" in p) == levou and (levou or "lanca_hurko" in p or "lanca_aberta" in p), p)
	var canto := partida and not fl.has("rubro_prato_do_filho")
	_check(caso + ": o canto do Lobato", ("canto_pele" in p) == canto and ("canto_toco" in p) == canto, p)
	_check(caso + ": a tigela a mais", ("tigela_cheia" in p) == fl.has("rubro_tigela_hurko"), p)
	_check(caso + ": a tigela virada fica", "tigela_virada" in p, p)

func _finais() -> void:
	for i in FINAIS:
		await _final(i)

# Os outros jeitos de chegar aos mesmos finais, e a fila de quem não decide
func _outros_caminhos() -> void:
	await _ate_nome()
	await _passos("queimou e esperou", ["queimar_recado", 5])
	_check("queimou e esperou: culpa de pena", str(GameData.quests[Q].get("ending", "")) == "culpa_de_pena", [estado(), no()])
	await _ate_nome()
	await _passos("papel com o filho", PORQUE + [LOBATO + ":q_rubro_lobato_papel", LOBATO + ":q_rubro_lobato_com_papel"])
	_check("papel e porquê pela sua boca: o filho diz", str(GameData.quests[Q].get("ending", "")) == "filho_sabe", [estado(), no()])
	await _ate_nome()
	await _passos("calou", [6])
	_check("cinco dias com o papel: o velho diz o nome", no() == "nome_dito", [estado(), no()])
	await _ate_nome()
	await _passos("ashen", [ASHEN + ":q_rubro_ashen_queimar"])
	_check("queimar no fogo da Ashen", no() == "queimado", [estado(), no()])
	await _ate_nome()
	await _passos("torak", [TORAK + ":q_rubro_torak_dizer"])
	_check("dizer ao Torak", no() == "nome_dito", [estado(), no()])
	var mv := _menu(_morador(OSSEL))
	_check("com a roda partida o velho ainda responde", "q_rubro_mem_ossel_nome" in mv, mv)
	# de meio-dia, o filho come no canto dele (vem andando de fora da tela: o caminho pode ficar fechado por uns segundos)
	await _hora(12.0)
	await _vai(roda() + Vector2(-60, 140))
	var canto: Vector2 = WorldPlaces.pontos("sangue")[0] + Vector2(-112, 150)
	var mgr: NpcManager = world.npc_manager
	var chegou := func(): return is_instance_valid(mgr.npcs.get(LOBATO)) and mgr.npcs[LOBATO].global_position.distance_to(canto) < 24.0
	for s in 45:
		if chegou.call():
			break
		await _pausa(1.0)
	_check("o Lobato come no canto", chegou.call(), [canto, mgr.npcs.size(), mgr.state(LOBATO).flags, mgr.spawn_target(mgr.def_of(LOBATO), 12.0)])
	world.day_night.freeze_hour = -1.0

func _safa_e_o_velho() -> void:
	await _ate_nome()
	await _hora(12.0)
	await _vai(roda() + Vector2(240, 30))      # atrás dela, além de onde nota de costas (115)
	var mgr: NpcManager = world.npc_manager
	var bloco: Dictionary = world.quests.schedule_block(SAFA, 12.0)
	_check("ao meio-dia a agenda leva a Safa ao velho", bloco.has("points") and bloco.points[0].distance_to(mgr.def_of(OSSEL).assento) <= 90.0, [bloco, mgr.def_of(OSSEL).assento])
	var s := mgr.force_spawn(mgr.def_of(SAFA), bloco.points[0])      # já chegada
	await _pausa(2.0)
	for t in 20:      # a cena pode já tê-la na rua, a caminho: o jogador só se esconde depois de ela parar
		if s._path.is_empty() and s.global_position.distance_to(bloco.points[0]) < 16.0:
			break
		await _pausa(0.5)
	var o = mgr.npcs.get(OSSEL)
	_check("o velho está sentado no chão, na folha dele", o.sprite.animation.begins_with("sit_") and o.def.folha_assento == "ossel_sentado" and o.sprite.sprite_frames == SpriteLibrary.load_character("ossel_sentado").frames, o.sprite.animation)
	# ela vigia (look_around, como as outras conversas escondidas): aqui o jogador não é notado
	s.state.flags.erase("spotted_block")
	player.global_position = s.global_position + Vector2(135, 0)
	var baloes := {}
	for i in 240:
		s.notice = 0.0
		# os dois mudam de passo enquanto falam: o jogador fica à mesma distância do meio, dentro do alcance de ouvir (150)
		player.global_position = (s.global_position + o.global_position) / 2.0 + Vector2(120, 0)
		if is_instance_valid(s) and s.bubble.visible:
			baloes[SAFA] = true
		if o.bubble.visible:
			baloes[OSSEL] = true
		if GameData.knows.has("rubro_preco_do_menino"):
			break
		await _pausa(0.5)
	_check("de longe, balão nos dois", baloes.size() == 2, baloes.keys())
	_check("a conversa ouvida ensina o porquê", GameData.knows.has("rubro_preco_do_menino") and "safa_e_o_velho" in GameData.quests[Q].get("heard", []), [GameData.knows.keys(), GameData.quests[Q].get("heard"), world.quests._convo_run, s.talking, o.talking, s._path.size(), o._path.size(), s.global_position.distance_to(o.global_position), world.npc_manager.spotted_in_block(s), world.npc_manager.spotted_in_block(o), world.day_night.hour, player.global_position.distance_to(o.global_position), s.inside])
	_check("sentado também falando e olhando", o.sprite.animation.begins_with("sit_"), o.sprite.animation)
	# de perto ela percebe, avisa e cala pelo resto do horário
	player.global_position = o.global_position + Vector2(0, 20)
	await _pausa(20.0)
	_check("chegando perto, ela percebe", mgr.spotted_in_block(s), s.direction)
	_check("e a conversa para", int(world.quests._convo_run.get(Q + ":safa_e_o_velho", {}).get("i", 0)) == 0)
	world.day_night.freeze_hour = -1.0

# Em qualquer etapa, saiba o que souber (a ordem das conversas não importa), o diário tem a
# dica e o mapa tem aonde ir
func _dicas() -> void:
	await _ate_nome()
	var fatos := ["rubro_tira_no_punho", "rubro_preco_do_menino", "rubro_nos_do_velho", "rubro_ceia_do_recado"]
	var vazias := []
	var q := QuestDB.get_quest(Q)
	for nid in q.nodes:
		if q.nodes[nid].has("end"):
			continue
		GameData.quests[Q].interacts = []      # como quem chega à etapa: nada usado ainda
		world.quests.goto(Q, nid)
		for mascara in 16:
			GameData.knows.clear()
			for i in 4:
				if mascara & (1 << i):
					GameData.knows[fatos[i]] = {"day": 1, "from": "", "vida": GameData.life}
			if world.quests.pensamento(Q, q.nodes[nid]) == "" or world.quests.search_areas(Q).is_empty():
				vazias.append([nid, mascara])
	_check("toda etapa, em qualquer ordem, tem dica e lugar", vazias.is_empty(), vazias)

func _bate_no_velho() -> void:
	await _ate_nome()
	var o := _morador(OSSEL)
	o.take_hit(1.0, player)
	await _pausa(2.5)
	_check("bater no velho: ele sai, vivo", bool(GameData.world_flags.get("rubro_velho_apanhou", false)) and not presente() and world.npc_manager.is_alive(OSSEL) and not na_roda(), GameData.world_flags.keys())
	var m := _menu(_morador(TORAK))
	_check("bater no velho: o Torak cobra", "q_rubro_mem_apanhou_torak" in m, m)
	_check("bater no velho: ainda dá para terminar", await _faz("queimar_recado") and no() == "queimado", [estado(), no()])

func _ossel_morto() -> void:
	await _comeca()
	await _faz("servir_prato")
	var n := _morador(OSSEL)
	n.sofre(100000.0, player)
	await _pausa(2.0)
	_check("o jogador consegue matar Ossel", not world.npc_manager.is_alive(OSSEL))
	_check("Ossel morto: a missão segue para a tigela", no() == "tigela", [estado(), no()])
	_check("Ossel morto: sai a flag velho_na_roda", not na_roda())
	world.day_night.advance_to_hour(8.0)
	await _pausa(2.5)
	_check("Ossel morto: não volta no dia seguinte", not presente() and not na_roda() and not GameData.world_actors.has(OSSEL))
	_check("Ossel morto: dá para terminar", await _faz("abrir_recado") and await _faz("queimar_recado") and no() == "queimado", [estado(), no()])
	await _dias(5)
	_check("Ossel morto: acaba", estado() == "done", [estado(), no()])
	zera()
	world.npc_manager.die(OSSEL, "teste")
	await _vai(roda() + Vector2(0, 30))
	_check("morto antes de tudo: nem ele, nem boato, nem missão", not presente() and not na_roda() and estado() == "none", [estado()])

func _torak_morto() -> void:
	zera()
	world.npc_manager.die(TORAK, "teste")
	await _vai(roda() + Vector2(0, 500))
	await _vai(roda() + Vector2(-60, 48))
	await _pausa(1.5)
	_check("Torak morto: a missão abre", estado() == "active", estado())
	await _faz("servir_prato")
	player.collect_item(QuestDB.item_id("CARNE_ASSADA"), 1)
	await _faz("por_carne")
	await _faz("abrir_recado")
	_check("Torak morto: dá para dizer na roda", await _faz("dizer_na_roda") and await _faz("prato_lobato") and estado() == "done", [estado(), no()])

func _recarrega(antigo := false) -> void:
	SaveManager.save_game(player)
	world.free()
	GameData.quests.clear()
	GameData.world_flags.clear()
	GameData.world_actors.clear()
	_check("carregou o save", SaveManager.load_game(0))
	if antigo:      # save de antes desta missão: nada dela lá dentro
		GameData.world_actors.clear()
		GameData.world_flags.clear()
		GameData.npc_states.erase(OSSEL)
		GameData.knows.clear()
		GameData.quests.erase(Q)
	await _mundo()

func _saves() -> void:
	await _ate_nome()
	await _passos("save", ["abrir_couro"])
	await _recarrega()
	await _pausa(2.0)
	_check("save no meio: nó, pontos, tigela, punho aberto e Ossel voltam", estado() == "active" and no() == "nome" and _ponto("dizer_na_roda") != null and GameData.knows.has("rubro_tira_no_punho") and "tigela_virada" in pecas() and "lanca_aberta" in pecas() and presente() and na_roda(), [estado(), no(), pecas()])
	_check("depois de carregar há um Ossel só", world.npc_manager.villages.sangue.npcs.filter(func(x): return x.id == OSSEL).size() == 1)
	await _vai(roda() + Vector2(-60, 48))
	var o = world.npc_manager.npcs.get(OSSEL)
	_check("depois de carregar ele continua sentado", is_instance_valid(o) and o.sprite.animation.begins_with("sit_"), o.sprite.animation if is_instance_valid(o) else null)
	await _passos("save", [SAFA + ":q_rubro_safa_tira", "dizer_na_roda"])
	await _recarrega()
	await _pausa(2.0)
	_check("save na roda partida: nó e canto voltam", no() == "nome_dito" and _ponto("prato_lobato") != null and "canto_pele" in pecas(), [no(), pecas()])
	await _passos("save", [LOBATO + ":q_rubro_lobato_motivo"])
	await _recarrega()
	_check("save depois do fim: roda emendada", estado() == "done" and "roda_fogo" in pecas() and "suporte_vazio" in pecas(), [estado(), pecas()])
	await _recarrega(true)
	await _vai(roda() + Vector2(0, 200))
	_check("save antigo: Ossel chega sozinho", presente() and na_roda() and pecas() == INTEIRA, [presente(), na_roda(), pecas()])

func _virar_dia() -> void:
	await _comeca()
	for i in 4:
		world.day_night.advance_to_hour(8.0)
		await _pausa(1.5)
	_check("quatro dias depois, sem final, Ossel continua", presente() and na_roda() and int(GameData.world_actors[OSSEL].until) == world.npc_manager.day_number())
	await _faz("servir_prato")
	player.collect_item(QuestDB.item_id("CARNE_ASSADA"), 1)
	await _faz("por_carne")
	await _faz("abrir_recado")
	await _faz("queimar_recado")
	await _dias(6)
	_check("acabada a missão, no dia seguinte ele foi embora", not GameData.world_actors.has(OSSEL) and world.npc_manager.def_of(OSSEL) == null and not na_roda())

# O mesmo mecanismo com duas pessoas e "when" (é o que outra missão vai usar)
func _duas_visitas() -> void:
	zera()
	var antes: Array = dir().visitantes.duplicate()
	for k in ["um", "dois"]:
		var c: Dictionary = antes.filter(func(x): return x.get("id") == OSSEL)[0].duplicate(true)
		c.merge({"id": "teste_" + k, "nome": k, "age": 30, "liga": ["flag_" + k], "x": c.x + (20.0 if k == "um" else -20.0),
			"when": {"not_world_flag": {"saiu_" + k: true}}}, true)
		dir().visitantes.append(c)
	await _pausa(2.0)
	_check("três visitas de missão ao mesmo tempo", presente("teste_um") and presente("teste_dois") and presente())
	GameData.world_flags["saiu_um"] = true
	await _pausa(2.0)
	_check("quem o when não aceita mais sai na hora, o outro fica", not GameData.world_actors.has("teste_um") and presente("teste_dois") and not GameData.world_flags.has("flag_um") and GameData.world_flags.has("flag_dois"))
	dir().visitantes = antes
	for id in ["teste_dois"]:
		GameData.world_actors.erase(id)
		world.npc_manager.remove_world_actor(id)
