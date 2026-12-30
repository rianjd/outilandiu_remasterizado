extends Node
# Mina do lago (mina_do_lago) no jogo de verdade: o mapa (boca, córrego), os visitantes
# vestidos, o interior próprio, a volta grande e os 4 finais pelo caminho do jogador, sem
# goto, com save no fim de cada um. Brasa não é mexida. Sai 1 se algo falhar.
#   godot --headless --path . res://tests/MinaLago.tscn -- --saves-dir=<pasta nova>

const Q := "mina_do_lago"
const M := "mina_lago"
const MARCAS := ["lago_portao_aberto", "lago_tocha_pega", "lago_selo_visto", "lago_fim", "lago_mina_fechada",
	"lago_principe_caiu", "lago_vendido", "lago_culpa_vultari", "lago_baltar_sumiu", "lago_principe_deve", "lago_rainha_piora"]

var world: Node
var player: Node2D
var tharion: Vector2
var ok := 0
var fail := 0

func _ready() -> void:
	if not Array(OS.get_cmdline_user_args()).any(func(a): return a.begins_with("--saves-dir=")):
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(1)
		return
	GameData.current_slot = 0
	await _mundo()
	await _mapa()
	_gente()
	await _fechado()
	await _praca()
	await _vendido()
	await _tarde()
	print("MINA-LAGO ", ok, " OK ", fail, " FAIL")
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
	var r: Dictionary = QuestDB.get_quest(Q).triggers[0].reach
	tharion = Vector2(r.x, r.y) - Vector2(4330, -500)
	await _pausa(1.0)

func _pausa(s: float) -> void:
	await get_tree().create_timer(s).timeout

func _vai(p: Vector2) -> void:
	player.global_position = p
	await _pausa(1.5)

func em(x: float, y: float) -> Vector2:
	return tharion + Vector2(x, y)

func no() -> String:
	return str(GameData.quests.get(Q, {}).get("node", ""))

func estado() -> String:
	return str(GameData.quests.get(Q, {}).get("status", "none"))

func _flag(f: String) -> bool:
	return bool(GameData.world_flags.get(f, false))

func _barra(p: Vector2) -> bool:
	var q := PhysicsShapeQueryParameters2D.new()
	var forma := RectangleShape2D.new()
	forma.size = Vector2(8, 5)
	q.shape = forma
	q.collision_mask = 1
	q.transform = Transform2D(0.0, p)
	return not player.get_world_2d().direct_space_state.intersect_shape(q, 1).is_empty()

func _zera() -> void:
	if world.interior:
		await world.exit_building()
	for n in get_tree().get_nodes_in_group("interactables"):
		if n is QuestInteract:
			n.free()
	for n in get_tree().get_nodes_in_group("enemies"):
		n.free()
	GameData.quests.clear()
	GameData.knows.clear()
	GameData.player_tags.clear()
	GameData.discoveries = Discovery.VAZIO.duplicate(true)
	GameData.life = 1
	for f in MARCAS:
		GameData.world_flags.erase(f)

func _acha(id: String) -> QuestInteract:
	for n in get_tree().get_nodes_in_group("interactables"):
		if n is QuestInteract and n.qid == Q and str(n.spec.get("id", "")) == id and not n.is_queued_for_deletion():
			return n
	return null

# mexe no ponto como o jogador: chega perto, vê que pode e age
func _usa(id: String, espera := 2.0) -> bool:
	var it := _acha(id)
	if it == null:
		return false
	player.global_position = it.global_position + Vector2(0, 6)
	await _pausa(0.4)
	if not it.can_interact(player):
		return false
	it.interact(player)
	await _pausa(espera)
	var nota := get_tree().root.get_node_or_null("NoteView")
	if nota:
		nota.free()
	get_tree().paused = false
	return true

func _morador(id: String) -> VillagerNpc:
	var mgr: NpcManager = world.npc_manager
	var n := mgr.force_spawn(mgr.def_of(id), player.global_position + Vector2(60, 0))
	n.state.trust = 20
	n.state.relation_to_player = 40
	return n

# fala com o morador o assunto, só se o jogo o oferece: o primeiro está no menu,
# cada um dos seguintes é uma resposta que o anterior abre
func _fala(id: String, topicos: Array) -> void:
	var mgr: NpcManager = world.npc_manager
	var n := _morador(id)
	var ids: Array = mgr.flow.menu(n).map(func(t): return str(t.id))
	_check("assunto %s oferecido" % topicos[0], topicos[0] in ids, ids)
	for i in topicos.size():
		if i > 0:
			var abre: Array = []
			for t in QuestDB.get_quest(Q).topics:
				if str(t.id) == topicos[i - 1]:
					for r in t.replies:
						abre.append_array(r.get("next", []))
			_check("resposta %s aberta" % topicos[i], topicos[i] in abre, abre)
		mgr.run_topic(n, topicos[i])
		await _pausa(0.8)

func _bichos(tipo: String) -> int:
	return get_tree().get_nodes_in_group("enemies").filter(func(e): return str(e.enemy_type) == tipo).size()

func _mapa() -> void:
	await _vai(em(4330, -500))
	var site: MineSite = world.get_node_or_null("MineSite_mina_lago")
	_check("mapa: a mina do lago está no mundo, na margem leste", site != null and MineSite.meta(M).hole[0] == em(4330, -540).x
			and site._pieces.get_child_count() > 100, [MineSite.meta(M).hole, em(4330, -540)])
	await get_tree().physics_frame
	_check("mapa: dá para parar na boca", not _barra(em(4330, -510)) and not _barra(em(4330, -490)))
	var fundura := Water.depth_at(player, em(3888, -411))
	_check("mapa: o córrego é água rasa (molha e atrasa) e a margem sul é terra", fundura < 0.0 and fundura >= Water.DEEP
			and Water.depth_at(player, em(3928, -331)) > 0.0, [fundura, Water.depth_at(player, em(3928, -331))])
	_check("mapa: o bilhete e o ponto do lago em chão livre", not _barra(em(4270, -500)) and not _barra(em(2760, 140)))
	_check("mapa: a mancha do lago vale aqui", MineSite._dona == site and float(site._ground_mat.get_shader_parameter("stain_cinza")) == 1.0)
	var porta: BuildingDoor = world.get_node("Door_mina_lago")
	_check("porta: trancada antes da missão", not MineSite.can_enter(M) and porta.lock.call() != "")
	_check("Brasa não muda: porta, rio e marcas próprios", world.has_node("MineSite") and world.has_node("Door_mina")
			and MineSite.river_stained() and not MineSite.river_stained(M))

func _gente() -> void:
	var mgr: NpcManager = world.npc_manager
	_veste("visit_rapaz_capa", ["equip/capa_simples_dude"])
	var b: NpcDef = mgr.def_of("visit_baltar")
	var vest: Array = VillagerNpc.look_of(b, "agua").layers if b else []
	_check("roupa: Baltar de gibão", vest.any(func(l): return "gibao" in str(l) or "couro" in str(l)), vest)

func _veste(id: String, pecas: Array) -> void:
	var d: NpcDef = world.npc_manager.def_of(id)
	var camadas: Array = VillagerNpc.look_of(d, "agua").layers if d else []
	_check("roupa: %s veste %s" % [id, pecas], pecas.all(func(p): return p in camadas), camadas)

# do morro até a escolha, pelo caminho do jogador
func _ate_decidir(tag: String, ver := false) -> void:
	await _zera()
	await _vai(em(4330, 200))
	await _vai(em(4330, -500))
	_check(tag + "chegar à mina começa a missão", estado() == "active" and no() == "lago_achado", [estado(), no()])
	await _usa("porta_entrada_lago")
	_check(tag + "a porta leva a investigar", no() == "investigar_lago", no())
	await _usa("portao_trancado_lago")
	await _usa("bilhete_lago")
	await _usa("pao_trilha")
	await world.enter_building("tharion_b01")
	await _pausa(1.0)
	_check(tag + "o caderno de Baltar está no paço", await _usa("agenda_baltar"))
	await world.exit_building()
	await _pausa(1.0)
	_check(tag + "com as pistas, o nó do combate", no() == "combate_lago", [no(), GameData.quests[Q].get("vars")])
	await _vai(em(4330, -500))
	await _usa("portao_lago", 3.0)
	_check(tag + "a porta forçada abre", _flag("lago_portao_aberto") and MineSite.can_enter(M))
	if ver:
		player._set_inventory_count(ItemConfig.ID.TORCH, 0)
	await world.enter_building(M)
	await _pausa(1.5)
	var dentro: MineInterior = world.interior as MineInterior
	_check(tag + "entra na mina do lago", dentro != null and dentro.size == Vector2(2560, 1664), dentro)
	if ver:
		var tochas := dentro.get_children().filter(func(c): return c is WallTorch)
		_check("dentro: tocha na parede com a marca própria", tochas.size() == 1 and tochas[0].flag == "lago_tocha_pega")
		tochas[0].interact(player)
		_check("dentro: pegar a tocha grava só a do lago", _flag("lago_tocha_pega"))
		for s in ["caixas", "curva", "poco_leste", "volta", "galeria", "topo", "poco_oeste", "ponte", "descida", "canto_no", "corredor", "laje"]:     # no "fundo" está o totem
			if dentro._solids.any(func(r): return r.has_point(dentro.spot_pos(s))):
				_check("dentro: ponto %s livre" % s, false, dentro.spot_pos(s) - dentro.position)
		player.global_position = dentro.spot_pos("volta") + Vector2(120, 0)
		await _pausa(2.0)
		var niveis: Array = get_tree().get_nodes_in_group("enemies").map(func(e): return e.nivel)
		_check("lá dentro o nível é de quem está começando", niveis.all(func(n): return n >= 1 and n <= 5), niveis)
		_check("volta grande: os sapos, antes do baú", _bichos("sapo") == 2 and _bichos("goblin_chief") == 1, [_bichos("sapo"), get_tree().get_nodes_in_group("enemies").map(func(e): return str(e.enemy_type))])
		_check("volta grande: o jarro do velho rei", await _usa("jarro_rei_lago") and GameData.knows.has("lago_rei_bebeu"), GameData.knows.keys())
		_check("dentro: o totem está no fundo", _acha("totem_lago") != null)
	_check(tag + "o livro-caixa leva à laje", await _usa("livro_caixa_lago") and no() == "passagem_lago" and _flag("lago_selo_visto"), no())
	if ver:
		var laje: MineLaje = get_tree().get_nodes_in_group("eter_laje")[0]
		_check("laje: aberta, a do lago", not laje.fechada and laje.meta.morcego.tag == "viu:mina_lago_morcego")
		player.global_position = dentro.spot_pos("laje") + Vector2(-30, 14)
		await _pausa(0.4)
		_check("laje: o morcego toca e grava só o do lago", PlayerLog.has_tag("viu:mina_lago_morcego") and not PlayerLog.has_tag("viu:mina_morcego"))
	_check(tag + "o corredor leva à escolha", await _usa("corredor_lago") and no() == "decidir_lago", no())
	await world.exit_building()
	await _pausa(1.0)

func _fim(tag: String, fim: String, marcas: Array) -> void:
	_check(tag + "termina em " + fim, no() == fim and estado() in ["done", "failed"], [estado(), no()])
	var erradas := marcas.filter(func(f): return not _flag(f))
	_check(tag + "marcas do final", erradas.is_empty() and _flag("lago_fim"), erradas)
	_check(tag + "a mina fica " + ("fechada" if "lago_mina_fechada" in marcas else "aberta"),
			MineSite.is_sealed(M) == ("lago_mina_fechada" in marcas) and not MineSite.is_sealed())
	SaveManager.save_game(player)
	world.free()
	GameData.quests.clear()
	_check(tag + "carrega o save", SaveManager.load_game(0))
	await _mundo()
	var site: MineSite = world.get_node("MineSite_mina_lago")
	_check(tag + "save: nó, marcas e a mina iguais", no() == fim and marcas.all(func(f): return _flag(f))
			and site._state == ("selada" if MineSite.is_sealed(M) else "aberta"), [no(), site._state])

func _fechado() -> void:
	await _ate_decidir("fechado: ", true)
	await _fala(str(QuestDB.get_quest(Q).actors.guarda.npc), ["q_lago_relato", "q_lago_rel_fazer", "q_lago_fechar"])
	_check("fechado: agora é fechar a porta", no() == "fechar_porta", no())
	await _vai(em(4330, -500))
	_check("fechado: a mão na porta", await _usa("selar_lago", 8.0))
	var site: MineSite = world.get_node("MineSite_mina_lago")
	_check("fechado: a porta desceu", site._state == "selada" and world.get_node("MineSite")._state == "aberta", [site._state, no()])
	await _fim("fechado: ", "lago_fechado", ["lago_mina_fechada", "lago_rainha_piora"])
	await world.enter_building(M)
	await _pausa(0.5)
	_check("fechado: a laje fica fechada", get_tree().get_nodes_in_group("eter_laje")[0].fechada)
	await world.exit_building()

func _praca() -> void:
	await _ate_decidir("praça: ")
	await _fala(str(QuestDB.get_quest(Q).actors.lider.npc), ["q_lago_praca_abrir", "q_lago_praca_selo"])
	_check("praça: agora é ler na praça", no() == "ir_praca", no())
	await _vai(em(0, 56))
	_check("praça: o caixote", await _usa("caixote_praca", 5.0))
	await _fim("praça: ", "lago_praca", ["lago_mina_fechada", "lago_principe_caiu", "lago_rainha_piora"])

func _vendido() -> void:
	await _ate_decidir("vendido: ")
	var moedas: int = player.money
	_veste("visit_teodoro", ["equip/capa_principe_dude"])
	await _fala("visit_teodoro", ["q_lago_teo_abre", "q_lago_teo_vender", "q_lago_teo_aceitar"])
	_check("vendido: 100 moedas", player.money == moedas + 100, [moedas, player.money])
	await _fim("vendido: ", "lago_vendido", ["lago_vendido", "lago_principe_deve"])
	await _vai(em(-80, -300))
	await _pausa(4.0)
	_veste("visit_isaura", ["equip/xale_rainha_dude", "equip/aro_rainha_dude"])

func _tarde() -> void:
	await _ate_decidir("tarde: ")
	GameData.quests[Q].node_since = float(GameData.quests[Q].node_since) - 241.0
	await _pausa(2.0)
	await _fim("tarde: ", "lago_tarde", ["lago_culpa_vultari", "lago_baltar_sumiu"])
