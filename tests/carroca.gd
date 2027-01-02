extends Node
# Carroça das 18h (docs/systems/CARROCA.md): rotas, espera, carroceiro, preço, embarcar, voltar,
# seguir a pé, partida sozinha, save no meio, save antigo e favor que fica na vila. Sai 1 se algo falhar.
#   godot --headless --path . res://tests/Carroca.tscn -- --saves-dir=<pasta nova>

var world: Node
var player: Node2D
var mgr: NpcManager
var cart: Carroca
var x: Dictionary
var ok := 0
var fail := 0
var _dia := 20

func _ready() -> void:
	if not Array(OS.get_cmdline_user_args()).any(func(a): return a.begins_with("--saves-dir=")):
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(1)
		return
	GameData.current_slot = 0
	Favores.dados().ritmo.media_s = 1.0e12
	Carga.dados().media_s = 1.0e12
	Estrada.dados().viajante.media_s = 1.0e12
	world = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child.call_deferred(world)
	await get_tree().process_frame
	while not world.npc_manager.loaded:
		await get_tree().process_frame
	player = world.get_node("Player")
	mgr = world.npc_manager
	cart = mgr.carroca
	x = Carroca.dados()
	world.enemy_spawner.spawn_timer.stop()
	player.take_damage_filter = func(_d): return false
	await _pausa(1.0)
	_rotas()
	await _desenho()
	await _espera()
	await _embarca()
	await _volta()
	await _pela_carroca()
	await _a_pe()
	await _sozinha()
	_favor()
	print("CARROCA ", ok, " OK ", fail, " FAIL")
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

func _ate(cond: Callable, teto := 20.0) -> bool:
	while teto > 0.0 and not cond.call():
		await _pausa(0.25)
		teto -= 0.25
	return cond.call()

func _hora(d: int, h: float) -> void:
	GameData.clock_offset += (d - mgr.day_number()) * 24.0
	world.day_night.freeze_hour = h
	world.day_night.set_hour(h)

func _vai(p: Vector2) -> void:
	player.global_position = p
	player.velocity = Vector2.ZERO
	world.streamer.update_now()

# dia novo, sem carroça nem criatura, jogador na vila às 17h12
func _zera(vid: String) -> void:
	cart._acaba()
	GameData.world_flags.erase("carroca")
	GameData.world_flags.erase("carroca_viajou")
	get_tree().call_group("enemies", "queue_free")
	_dia += 3
	_hora(_dia, 12.0)
	_vai(Carroca.parada(vid) + Vector2(-60, 20))
	_hora(_dia, 17.2)
	await _ate(func(): return cart.fase == "espera" and cart.vila == vid)

func _carroceiro() -> VillagerNpc:
	return mgr.npcs.get(Carroca.guardado().get("quem", {}).get("id", ""))

func _diz(tid: String) -> String:
	var n := _carroceiro()
	return "" if n == null else str(mgr.run_topic(n, tid).text)

func _log(como: String) -> bool:
	return PlayerLog.recent(40, "carroca").any(func(e): return e.d.como == como)

func _recarrega() -> void:
	GameData.world_flags = JSON.parse_string(JSON.stringify(GameData.world_flags))

func _rotas() -> void:
	var falta := []
	var fora := []
	for v in x.vilas:
		for par in [[v, x.capital], [x.capital, v]]:
			if Carroca.rota(par[0], par[1]).size() < 10:
				falta.append(par)
		if not world.enemy_spawner.is_safe(Carroca.parada(v)):
			fora.append(v)
	_check("há rota de ida e volta para as 12 vilas", falta.is_empty(), falta)
	_check("toda parada fica na área segura", fora.is_empty() and world.enemy_spawner.is_safe(Carroca.parada(x.capital)), fora)
	_check("o preço cresce com a distância", Carroca.preco("mare", x.capital) > Carroca.preco("brasa", x.capital),
		[Carroca.preco("mare", x.capital), Carroca.preco("brasa", x.capital)])

func _desenho() -> void:
	_check("na diagonal a direção não treme", Carroca.direcao(Vector2(10, 12), "lado") == "lado" and Carroca.direcao(Vector2(12, 10), "baixo") == "baixo" \
		and Carroca.direcao(Vector2(1, 10), "lado") == "baixo" and Carroca.direcao(Vector2(1, -10), "lado") == "cima" and Carroca.direcao(Vector2(-10, 1), "cima") == "lado")
	var apertada := []
	var no_boi := []
	for v in x.vilas + [x.capital]:
		_vai(Carroca.parada(v))           # chão só se confere com o pedaço carregado
		await get_tree().process_frame
		await get_tree().process_frame
		var d: Array = Carroca.virada(v)
		var r := Carroca.caixa(d[0], d[1])
		if not cart.cabe(cart.lugar(v), d[0], d[1]):
			apertada.append(v)
		elif cart.lugar(v) != Carroca.parada(v):
			print("[info] parada de ", v, " acertada em ", cart.lugar(v) - Carroca.parada(v))
		if r.grow(5).has_point(cart._ao_lado(v) - cart.lugar(v)):
			no_boi.append(v)
	_check("toda parada tem chão livre para a carroça inteira", apertada.is_empty(), apertada)
	_check("o carroceiro em pé fica fora do boi", no_boi.is_empty(), no_boi)

func _espera() -> void:
	await _zera("brasa")
	_check("às 17h a carroça está na saída da vila", cart.visible and cart.global_position == Carroca.parada("brasa"))
	var quadros := {}
	for i in 8:
		quadros[cart._folha.frame_coords] = true
		await _pausa(0.2)
	_check("parada, o boi respira e o assento fica vazio", quadros.size() > 3 and cart._folha.frame_coords.y == int(Carroca.folha().anims["parada_" + cart.dir].row) \
		and not cart._quem.visible, quadros.keys())
	var meio := cart.global_position + Carroca.caixa(cart.dir, cart._lado).get_center()
	var fisica := PhysicsPointQueryParameters2D.new()
	fisica.position = meio
	await get_tree().physics_frame
	_check("a carroça e o boi são sólidos", cart.get_world_2d().direct_space_state.intersect_point(fisica).any(func(h): return h.collider == cart._pe.get_parent()))
	var id := str(Carroca.guardado().get("quem", {}).get("id", ""))
	_check("um morador vira o carroceiro e a agenda aponta para ela", id != "" and mgr._quest_block(mgr.def_of(id), 17.3).get("id", "") == "carroca", id)
	_check("fora do sorteio ninguém mais tem tópico de carroça", cart.e_carroceiro(id) and not cart.e_carroceiro("ninguem"))
	var n := _carroceiro()
	n.state.flags["largou"] = {"day": mgr.day_number()}
	var r := mgr.flow.abre(n)
	var ids := mgr.options_for(n, r.next, {"fala": r, "usados": {}, "assuntos": 0}).map(func(t): return str(t.id))
	_check("a conversa abre na viagem, com subir e seguir no 1º menu", r.text.contains("Tharion") and r.text.contains("primeira") \
		and ids == ["carroca_embarca", "carroca_ape"], [r.text, ids])
	ids = mgr.options_for(n, []).map(func(t): return str(t.id))
	_check("de carroceiro não há papo comum", not ids.is_empty() and ids.all(func(i): return i.begins_with("carroca")), ids)
	_check("ele diz para onde vai", _diz("carroca_onde").contains("Tharion"))
	_check("e que a primeira é de graça", _diz("carroca_preco").contains("primeira"))
	_recarrega()
	cart._some()
	await _ate(func(): return cart.fase == "espera")
	_check("save no meio da espera: mesma carroça e mesmo carroceiro", Carroca.guardado().quem.id == id and cart.visible)

func _embarca() -> void:
	await _zera("brasa")
	var bicho: Node2D = world.enemy_spawner.spawn_at("wolf", player.global_position + Vector2(100, 0), {})
	_diz("carroca_embarca")
	_check("com criatura perto não embarca", not cart.viajando and Carroca.gratis())
	bicho.queue_free()
	await _pausa(0.5)
	player.money = 0
	player.hungry_percentage = 90.0
	var antes := mgr.abs_hour()
	var fala := _diz("carroca_embarca")
	_check("a primeira embarca sem moeda", fala.contains("Sobe"), fala)
	await _ate(func(): return not cart.viajando and Carroca.guardado().get("viajou", false))
	await _pausa(1.0)
	var h := mgr.abs_hour() - antes
	_check("desce na capital", mgr.village_at(player.global_position) == x.capital, player.global_position)
	_check("em chão livre e seguro", world.is_walkable(player.global_position) and world.enemy_spawner.is_safe(player.global_position))
	_check("o relógio andou a espera e a estrada", is_equal_approx(snappedf(h, 0.01), snappedf(0.8 + Carroca.horas("brasa", x.capital), 0.01)), h)
	_check("a fome andou junto", player.hungry_percentage < 90.0, player.hungry_percentage)
	_check("embarcou e chegou no registro", _log("embarcou") and _log("chegou"))
	_check("e na matriz", GameData.world_log.any(func(e): return e.type == "carroca" and e.data.como == "embarcou"))

func _volta() -> void:
	_dia += 3
	_vai(Carroca.parada(x.capital) + Vector2(-60, 20))
	_hora(_dia, 17.2)
	_check("na capital, na mesma hora, há carroça", await _ate(func(): return cart.fase == "espera" and cart.vila == x.capital))
	var n := _carroceiro()
	var op := mgr.topics().follow(mgr.context(n), mgr.run_topic(n, "carroca_onde_cap").next)
	_check("oferece as 12 vilas", op.size() == 12, op.size())
	player.money = 0
	var fala := _diz("carroca_embarca:nerath")
	_check("a segunda viagem cobra", fala.contains(str(Carroca.preco(x.capital, "nerath"))) and not cart.viajando, fala)
	player.money = 500
	var p := Carroca.preco(x.capital, "nerath")
	_diz("carroca_embarca:nerath")
	await _ate(func(): return not cart.viajando and mgr.village_at(player.global_position) == "nerath")
	_check("volta para a vila escolhida e paga", mgr.village_at(player.global_position) == "nerath" and player.money == 500 - p, [player.global_position, player.money])
	await _pausa(1.0)

func _tela() -> Node:
	return get_tree().get_first_node_in_group("tela_carroca")

func _encosta() -> void:
	var r := Carroca.caixa(cart.dir, cart._lado)
	_vai(cart.global_position + Vector2(r.get_center().x, r.end.y + 10.0))

func _limpa() -> void:
	get_tree().call_group("enemies", "queue_free")
	await get_tree().process_frame
	await get_tree().process_frame

func _pela_carroca() -> void:
	await _zera("brasa")
	_encosta()
	await _limpa()
	_check("perto da carroça aparece Subir", cart.can_interact(player) and cart.interact_label() == "Subir (de graça)", cart.interact_label())
	player.money = 0
	GameData.world_flags.carroca["viajou"] = true
	cart.interact(player)
	_check("sem dinheiro a tela diz o motivo e não sobe", _tela() != null and _tela().botoes.keys() == [""] and str(cart.oferta(x.capital)[1]).contains("moedas"), cart.oferta(x.capital))
	_tela().escolhe("")
	player.money = 500
	await _limpa()
	cart.interact(player)
	_check("a tela para o jogo e oferece subir", get_tree().paused and _tela().botoes.has(x.capital))
	_tela().escolhe(x.capital)
	await _ate(func(): return not cart.viajando and mgr.village_at(player.global_position) == x.capital)
	_check("subiu pela carroça parada", mgr.village_at(player.global_position) == x.capital and not get_tree().paused)
	await _pausa(1.0)
	await _zera("brasa")
	_diz("carroca_ape")
	await _ate(func(): return cart.fase == "segue")
	_encosta()
	await _pausa(1.5)
	_encosta()
	_check("andando pela estrada também dá para subir", cart.can_interact(player), [cart.global_position, player.global_position])
	var antes := mgr.abs_hour()
	await _limpa()
	_encosta()
	cart.interact(player)
	var parada_em := cart.global_position
	await get_tree().create_timer(0.5, true).timeout
	_check("com a tela aberta ela para", cart.global_position == parada_em)
	_tela().escolhe(x.capital)
	await _ate(func(): return not cart.viajando and mgr.village_at(player.global_position) == x.capital)
	var h := mgr.abs_hour() - antes
	_check("subiu na estrada: chega e o relógio anda só o que falta", mgr.village_at(player.global_position) == x.capital \
		and not Carroca.guardado().has("seg") and h < Carroca.horas("brasa", x.capital) + 0.2, h)
	await _pausa(1.0)

func _a_pe() -> void:
	await _zera("brasa")
	_diz("carroca_ape")
	await _ate(func(): return cart.fase == "segue")
	_check("seguir a pé: a carroça sai", cart.fase == "segue" and Carroca.guardado().has("seg") and _log("seguiu"))
	_check("o morador vai sentado no assento e some da rua", cart._quem.visible and cart._quem_id == str(Carroca.guardado().quem.id) \
		and not mgr.npcs.has(cart._quem_id) and cart._quem.sprite_frames != null, [cart._quem_id, cart._quem.visible, mgr.npcs.has(cart._quem_id), mgr._quest_block(mgr.def_of(cart._quem_id), mgr.hour())])
	_check("ele fala do assento, acima da cabeça", cart._balao.showing() and cart._balao.head >= 30.0 and cart._balao.global_position == cart._quem.global_position)
	_hora(_dia, 20.0)
	_check("de noite, ainda na estrada, ele não volta para a vila", mgr._quest_block(mgr.def_of(cart._quem_id), 20.0).get("away", false))
	_hora(_dia, 17.3)
	var de := cart.global_position
	var rumo := Carroca._rumo(de, cart._fila).normalized()
	cart._vira(rumo, cart.dir)
	_vai(de + rumo * (Carroca.caixa(cart.dir, cart._lado).size.length() * 0.5))
	await _pausa(1.0)
	_check("não passa por cima de quem está na frente", not Carroca.caixa(cart.dir, cart._lado).has_point(player.global_position - cart.global_position),
		[cart.global_position - de, player.global_position - cart.global_position])
	de = cart.global_position
	_vai(de + Vector2(0, -400))
	await _pausa(1.0)
	_check("espera quem ficou para trás", cart.global_position.distance_to(de) < 1.0, cart.global_position.distance_to(de))
	var parado := 0
	var andada := 0.0
	var ruim := []
	var nav := NavService.find(get_tree())
	var antes := cart.global_position
	for i in 40:
		var atras := Carroca._rumo(cart.global_position, cart._fila).normalized() if not cart._fila.is_empty() else Vector2.RIGHT
		_vai(cart.global_position - atras * 90.0)
		await _pausa(0.25)
		andada += cart.global_position.distance_to(antes)
		antes = cart.global_position
		if nav.covers(antes) and not world.is_walkable(antes):
			ruim.append(antes)
	_check("andando, a folha é a do passo na direção do rumo", cart._folha.frame_coords.y == int(Carroca.folha().anims[("andando_" if cart.andou else "parada_") + cart.dir].row))
	_check("anda a passo de boi", float(x.vel_a_pe) >= 60.0 and float(x.vel_a_pe) <= 70.0 and andada <= float(x.vel_a_pe) * 12.5, andada)
	_check("anda pela rua mais devagar que a corrida", andada > 500.0 and andada < 115.0 * 11.0, andada)
	_check("sem passar por casa, água ou muro", ruim.is_empty(), ruim.slice(0, 3))
	var bicho: Node2D = world.enemy_spawner.spawn_at("wolf", cart.global_position + (cart._fila[0] - cart.global_position).normalized() * 60.0, {})
	bicho.set_physics_process(false)
	antes = cart.global_position
	await _pausa(1.0)
	_check("para se há bicho na frente", cart.global_position.distance_to(antes) < 1.0, cart.global_position.distance_to(antes))
	bicho.queue_free()
	await _pausa(0.3)
	var onde := cart.global_position
	_recarrega()
	cart._some()
	await _ate(func(): return cart.fase == "segue", 3.0)
	_check("save no meio do caminho: continua de onde estava", cart.visible and cart.global_position.distance_to(onde) < 60.0,
		cart.global_position.distance_to(onde))
	var rota := Carroca.rota("brasa", x.capital)
	_vai(rota[rota.size() - 1] + Vector2(0, 30))
	await _ate(func(): return not Carroca.guardado().has("seg"), 20.0)
	# chegando às 17h, pode já haver outra esperando na capital
	_check("fora da vista salta até ele e some ao chegar", not Carroca.guardado().has("seg") and cart.fase != "segue" \
		and PlayerLog.recent(3, "carroca").any(func(e): return e.d.como == "chegou" and e.d.de == "brasa"),
		[cart.global_position, cart._fila.size(), player.global_position])

func _sozinha() -> void:
	await _zera("brasa")
	var id := str(Carroca.guardado().quem.id)
	_vai(cart.global_position + Vector2(-60, 20))
	var n: VillagerNpc = mgr.npcs.get(id)
	var visivel_antes: bool = is_instance_valid(n) and n.visible and mgr.is_on_screen(n.global_position, 40.0)
	_hora(_dia, 18.05)
	await _ate(func(): return cart.fase != "espera", 3.0)
	_check("às 18h parte sozinha", cart.fase == "parte" or cart.fase == "", cart.fase)
	_check("antes de partir o carroceiro está à vista", visivel_antes, [n, cart.global_position])
	_check("e passa da rua para o assento: não some nem fica dobrado", cart._quem.visible and cart._quem_id == id and not mgr.npcs.has(id), [cart._quem_id, cart._quem.visible, mgr.npcs.has(id)])
	_check("e leva o carroceiro", mgr._quest_block(mgr.def_of(id), 18.1).get("away", false))
	_vai(Carroca.parada("brasa") + Vector2(-900, 0))
	await _ate(func(): return cart.fase == "", 5.0)
	_hora(_dia, 17.5)
	await _pausa(1.0)
	_check("não volta no mesmo dia", cart.fase == "" and not cart.visible)
	_vai(Carroca.parada("brasa") + Vector2(-60, 20))
	cart.agora()
	_check("F1: carroça agora", cart.fase == "espera" and cart.visible)

func _favor() -> void:
	GameData.world_flags.erase("favores")
	var qid: String = Favores.lista()[0]
	var dono := str(QuestDB.get_quest(qid).actors.dono.npc)
	Favores._anota(qid)["npc"] = dono
	mgr.on_task_complete(null, qid)
	var ev: Dictionary = GameData.world_log.filter(func(e): return e.type == "quest_done").back()
	_check("favor concluído só é notícia na própria vila", WorldMemory.rule(ev).alcance == "vila" and ev.w == [dono], ev)
	# favor do frasco: Mira e Sera precisam estar juntas na rua em alguma hora, pela rotina
	var c := Favores.chegada_de("favor_frasco", 1)
	var juntas := []
	for i in 23:
		var h := 7.0 + i * 0.5
		var a = mgr.virtual_pos(mgr.def_of("brasa_mira"), h)
		var b = mgr.virtual_pos(mgr.def_of("brasa_seer_sera"), h)
		if a != null and b != null and a.distance_to(b) <= float(c.junto):
			juntas.append(h)
	print("[info] frasco: Mira e Sera a até %s px nas horas %s" % [c.junto, juntas])
	_check("a rotina junta Mira e Sera em alguma hora do favor", not juntas.is_empty())
