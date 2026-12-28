extends "res://tests/efeitos_regras.gd"
# Especial de cada povo (tecla E), estados e teclas. Rodar: res://tests/EspecialRegras.tscn -- --saves-dir=<pasta nova>

# env SO=povos|estados|guardas: só aquela parte (as três podem rodar ao mesmo tempo)
func _run() -> void:
	var so := OS.get_environment("SO")
	await _abre()
	if so in ["", "povos"]:
		_saves()
		_teclas()
		_icones()
		_elementos()
		_dano()
		for sp in Especial.dados().povos:
			await _povo(sp)
	if so in ["", "estados"]:
		await _estados()
		await _estados_novos()
		var campo := player.global_position
		await _npc()
		player.global_position = campo                # longe da vila: os guardas de lá batem no alvo do teste
		world.streamer.update_now()
	if so in ["", "guardas"]:
		await _guardas()
	print("ESPECIAL " + ("tudo certo" if falhas == 0 else "%d falhas" % falhas))
	get_tree().quit(int(falhas > 0))

func _saves() -> void:
	var antes: Array = GameData.player_spells
	GameData.player_spells = ["bola_fogo", "sopro"]
	var d: Dictionary = GameData.to_dict()
	_check("save guarda um feitiço só", d.has("spell") and not d.has("spell_slots"), d.get("spell", "?"))
	for c in [[["sopro", "bola_fogo"], "sopro"], [["", "sopro"], "sopro"], [["", ""], ""], [["nao_sei", "sopro"], "sopro"]]:
		var velho := d.duplicate(true)
		velho.erase("spell")
		velho.spell_slots = c[0]
		GameData.apply_dict(velho)
		_check("save de dois botões %s: fica %s" % [c[0], c[1]], GameData.player_spell == c[1] and "sopro" in GameData.player_spells, GameData.player_spell)
	GameData.player_spells = antes

func _icones() -> void:
	var vistos := {}
	var ruins := []
	for sp in Especial.dados().povos:
		var arq: String = Especial.ICONE % sp
		var marca := FileAccess.get_md5(arq) if FileAccess.file_exists(arq) else ""
		if marca == "" or vistos.has(marca) or (load(arq) as Texture2D).get_size() != Vector2(20, 20):
			ruins.append(sp)
		vistos[marca] = sp
	_check("cada povo tem o ícone do seu golpe, sem repetir", ruins.is_empty(), ruins)
	var hud = get_tree().get_first_node_in_group("hud")
	for sp in ["salino", "dragon"]:
		_vira(sp)
		_check("%s: a tecla E mostra o ícone dele" % sp, hud.especial_slot.icon.resource_path == Especial.ICONE % sp)

func _teclas() -> void:
	var t := func(a): return InputMap.action_get_events(a).filter(func(e): return e is InputEventKey).map(func(e): return e.physical_keycode)
	_check("X magia, C cura, E especial", KEY_X in t.call("fireball") and t.call("use_potion") == [KEY_C] and t.call("especial") == [KEY_E] and not InputMap.has_action("spell_2"))

func _elementos() -> void:
	var livres := ["dude", "mage", "fairy", "dragon"]
	for sp in livres:
		_check("%s escolhe o elemento, ou herda o do lugar" % sp, VillageConfig.nascimento(sp, "brasa", "ar").element == "ar"
			and VillageConfig.nascimento(sp, "brasa").element == VillageConfig.element_of("brasa"))
	for c in [["aurino", "luz"], ["salino", "agua"], ["ignari", "fogo"], ["musgari", "natureza"], ["pedrino", "terra"], ["vultari", "ar"]]:
		_check("%s é sempre de %s" % c, VillageConfig.nascimento(c[0], "brasa", "ar" if c[1] != "ar" else "terra").element == c[1])
	_check("anão não tem elemento para mostrar", VillageConfig.elemento_nome("anao", "fogo") == "" and VillageConfig.elemento_nome("mage", "fogo") != "")
	for x in ["luz", "natureza", "sombra"]:
		_check("%s: ninguém escolhe" % x, not x in ElementConfig.all() and VillageConfig.nascimento("mage", "brasa", x).element != x)
	var todos: Array = VillageConfig.dados().elementos.values().reduce(func(a, b): return a + b, [])
	_check("lista de elementos: só povos que existem, sem repetir", todos.all(func(s): return Especial.dados().povos.has(s) and todos.count(s) == 1), todos)

	# a fada de natureza tem corpo e asas próprios, mas na criação ninguém a escolhe (falta o feitiço básico)
	for st in range(1, SpeciesConfig.max_stage("fairy") + 1):
		var bid := SpeciesConfig.body_id("fairy", st, "natureza")
		var folha := SpriteLibrary.load_character(bid)
		_check("fada de natureza, estágio %d: carrega o corpo dela" % st, bid == "fairy_%d_natureza" % st
			and ["idle_down", "run_left", "attack_up", "death"].all(func(a): return folha.frames.has_animation(a)), bid)
		for t in Aparencia.tracos("fairy").keys().filter(func(k): return Aparencia.tracos("fairy")[k].has("peca")):
			for o in Aparencia.tracos("fairy")[t].opcoes:
				var asa := "equip/%s_%s_%s" % [t, bid, o[0]]
				_check("  asa %s" % o[0], asa in SpeciesConfig.layer_ids("fairy", st, "natureza", {}, "", {t: o[0]}), asa)

func _vira(sp: String) -> void:
	player.species = sp
	player.stage = 1
	player._setup_sprite()
	player.equipment_changed.emit()
	player.especial_left = 0.0
	player.stamina_percentage = 100.0
	player.attack = 10.0

func _alvo(tipo: String, onde: Vector2) -> Enemy:
	var e: Enemy = world.enemy_spawner.spawn_at(tipo, player.global_position + onde, {"nivel": player.level})
	e.health = 500.0
	e.max_health = 500.0
	return e

func _povo(sp: String) -> void:
	_vira(sp)
	await _espera(0.3)
	var e := Especial.de(sp)
	var perto := _alvo("goblin", Vector2(22, 0))
	var tras := _alvo("goblin", Vector2(-22, 0))
	var longe := _alvo("goblin", Vector2(90, 0))
	if e.has("isca"):                        # deixa livre o caminho do salto
		tras.global_position += Vector2(8, -18)
	for g in [perto, tras, longe]:
		g.attack_range = 0.0
		g.chase_speed = 0.0
		g.move_speed = 0.0
	await _espera(0.1)
	var x := perto.global_position.x
	var chao := player.sprite.position.y
	_check("%s: tem desenho próprio" % sp, SpriteLibrary.resolve(player.sprite.sprite_frames, "especial", "right", "right").begins_with("especial"))
	player._especial(e, Vector2.RIGHT)
	_check("%s: gasta fôlego e espera, e não repete" % sp, player.stamina_percentage < 66.0 and player.especial_left > 4.0 and not player.pode_especial())
	var acerta := SpriteLibrary.hit_time(player.sprite.sprite_frames, player.sprite.animation)
	var antes := (acerta - float(e.get("bote", Player.ESPECIAL_BOTE)) if e.has("isca") else acerta) * 0.6
	await _espera(antes)
	_check("%s: prepara antes de acertar" % sp, perto.health == 500.0)
	await _espera(acerta - antes + (0.2 if e.has("tiro") else 0.12))
	_check("%s: acerta quem está na frente" % sp, perto.health < 500.0, 500.0 - perto.health)
	var foi := float(e.get("avanca", 0.0)) if not e.has("isca") else 0.0        # a volta conta de onde ele parou
	if absf(foi) < 20.0:
		_check("%s: atrás só pega se for em volta" % sp, (tras.health < 500.0) == (e.forma == "volta"))
	if not e.has("tiro"):
		_check("%s: não alcança longe" % sp, (longe.health < 500.0) == (float(e.alcance) + foi > 84.0))
	elif e.tiro.get("um", false):
		_check("%s: para no primeiro" % sp, longe.health == 500.0)
	if e.has("estado"):
		_check("%s: deixa %s" % [sp, e.estado.tipo], perto.estados.tem(e.estado.tipo))
	if e.has("guarda"):
		_check("%s: recebe menos dano" % sp, player._guarda_left > 0.0)
	if e.get("estado", {}).get("tipo", "") == "provoca":
		_check("%s: o alvo só enxerga ele" % sp, perto.target == player)
	if e.get("guarda", {}).has("devolve"):
		var v := perto.health
		perto.is_noc = false                 # quem ainda sente o golpe não machuca
		player.health = player.max_health
		var protegido: Callable = player.take_damage_filter
		player.take_damage_filter = Callable()
		player.take_damage(20.0, perto)
		player.take_damage_filter = protegido
		_check("%s: devolve parte do golpe" % sp, is_equal_approx(v - perto.health, 10.0 * perto.vale_o_golpe()), v - perto.health)
		_check("%s: quase não sente" % sp, player.max_health - player.health <= 3.1, player.max_health - player.health)
	if e.has("isca"):
		_check("%s: o véu fica e atrai" % sp, perto.target is EspecialIsca and tras.target is EspecialIsca)
		_check("%s: sai de perto" % sp, player.global_position.distance_to((perto.target as Node2D).global_position) > 20.0)
	if e.has("ligeiro"):
		_check("%s: fica leve" % sp, player._ligeiro_left > 1.5 and player._ligeiro_mult > 1.0)
	if e.has("surge"):
		_check("%s: aparece do outro lado" % sp, player.global_position.x > perto.global_position.x)
	if e.has("magia"):
		_check("%s: próximo feitiço custa metade" % sp, is_equal_approx(player.custo_magia(), Player.FIREBALL_COST * 0.5))
		player.stamina_percentage = 100.0
		player._paga_magia()
		_check("%s: e o seguinte volta ao preço" % sp, is_equal_approx(player.stamina_percentage, 75.0) or player.stamina_percentage < 76.5 and is_equal_approx(player.custo_magia(), Player.FIREBALL_COST), player.stamina_percentage)
	await _espera(0.25)
	if float(e.empurra) >= 5.0:
		_check("%s: empurra" % sp, absf(perto.global_position.x - x) > float(e.empurra) * 0.6, "%.1f px" % (perto.global_position.x - x))
	else:
		_check("%s: quase não empurra" % sp, absf(perto.global_position.x - x) < 6.0, "%.1f px" % (perto.global_position.x - x))
	var v2 := perto.health
	await _espera(float(e.get("gira", 0.0)) + float(e.get("segura", 0.0)) + 0.5)
	if e.get("tiro", {}).get("volta", false):
		_check("%s: acerta de novo na volta" % sp, longe.health < 500.0 and 500.0 - perto.health > 1.5 * 10.0 * float(e.mult), [500.0 - perto.health, 500.0 - v2])
	_check("%s: devolve o controle, virado para o golpe" % sp, player.direction == ("left" if e.has("surge") else "right") and not player.is_attacking and player._impulso == Vector2.ZERO)
	_check("%s: o corpo volta para o chão" % sp, is_equal_approx(player.sprite.position.y, chao), player.sprite.position.y)
	player._ligeiro_left = 0.0
	if e.has("cura"):
		await _cura(sp, e)
	for g in [perto, tras, longe]:
		g.queue_free()
	await _espera(0.1)

func _cura(sp: String, e: Dictionary) -> void:
	var volta := []
	for hora in [12.0, 22.0]:
		PlayerLog.hour = hora
		player.health = 10.0
		player._pegou(e, Vector2.RIGHT, 1)
		volta.append(player.health - 10.0)
	_check("%s: cura ao acertar, o dobro de noite" % sp, volta[0] > 0.0 and is_equal_approx(volta[1], volta[0] * 2.0), volta)
	player.health = player.max_health

# Nenhum especial vale mais que o dobro do mais fraco
func _dano() -> void:
	var t := {}
	for sp in Especial.dados().povos:
		t[sp] = snappedf(Especial.dano_total(Especial.de(sp)), 0.01)
	_check("dano parelho entre os povos", t.values().max() <= 2.0 * t.values().min(), t)
	player.health = player.max_health
	var i := Especial.de("ignari")
	var cheio := Especial.mult(player, i)
	player.health = player.max_health * 0.2
	_check("ignari ferido bate mais", Especial.mult(player, i) > cheio * 1.4, [cheio, Especial.mult(player, i)])
	player.health = player.max_health

# Pixels que ele anda em 12 quadros de física
func _anda_quanto(g: Enemy) -> float:
	var de := g.global_position
	for i in 12:
		await get_tree().physics_frame
	return de.distance_to(g.global_position)

func _estados_novos() -> void:
	player.global_position += Vector2(0, 1)
	var g := _alvo("goblin", Vector2(60, 0))
	await _espera(0.3)
	_check("goblin vê o jogador", g.target == player)
	for c in [["lento", 0.5], ["gruda", 0.35], ["prende", 0.0]]:
		g.global_position = player.global_position + Vector2(90, 0)
		g.estados.limpa()
		await _espera(0.2)
		var livre := await _anda_quanto(g)
		g.estados.poe(c[0], 0.6, player, 10.0)
		var preso := await _anda_quanto(g)
		_check("%s: anda a %d%%" % [c[0], c[1] * 100], livre > 5.0 and absf(preso / livre - c[1]) < 0.12, [livre, preso])
		await _espera(0.6)
		_check("%s: passa e a cor volta" % c[0], not g.estados.tem(c[0]) and g.sprite.self_modulate == Color.WHITE)
	for t in ["queima", "veneno"]:
		var v := g.health
		g.estados.poe(t, 1.8, player, 10.0)
		await _espera(2.0)
		_check("%s: tira vida aos poucos" % t, v - g.health > 2.0 and v - g.health < 5.0, v - g.health)
	g.estados.poe("congela", 0.5, player)
	await _espera(0.1)
	var q := g.sprite.frame
	await _espera(0.25)
	_check("congela: nada mexe", g.sprite.frame == q and not g.sprite.is_playing() and g.velocity == Vector2.ZERO)
	await _espera(0.4)
	_check("congela: descongela", g.sprite.is_playing())
	g.estados.poe("dorme", 3.0, player)
	await _espera(0.2)
	_check("dorme: parado", g.estados.parado())
	g.take_damage(5.0, player, 0.0)
	_check("dorme: acorda se apanhar", not g.estados.tem("dorme"))
	await _espera(0.5)                       # passa a dor do golpe
	g.estados.poe("cego", 0.8, player)
	await _espera(0.3)
	_check("cego: perde o alvo", g.target == null, g.target)
	g.estados.limpa()
	g.estados.poe("sem_rumo", 1.0, player)
	await _espera(0.3)
	_check("sem rumo: anda sem alvo", g.target == null and g.velocity.length() > 1.0, g.velocity)
	g.estados.limpa()
	var h := g.health
	g.estados.poe("exposto", 1.0, player)
	g.take_damage(10.0, player, 0.0)
	_check("exposto: recebe mais", is_equal_approx(h - g.health, 13.0 * g.vale_o_golpe()), h - g.health)
	g.queue_free()
	await _espera(0.1)

func _estados() -> void:
	var g := _alvo("goblin", Vector2(60, 0))
	g.estados.poe("atordoa", 0.5, player, 10.0)
	await _espera(0.2)
	_check("atordoado: não anda", g.velocity == Vector2.ZERO and g.estados.parado())
	await _espera(0.5)
	_check("atordoado: passa", not g.estados.parado())
	g.estados.poe("derruba", 1.0, player, 10.0)
	await _espera(0.4)
	_check("derrubado: cai", g.sprite.animation == &"death" and g.sprite.frame == 2, g.sprite.frame)
	_check("derrubado: cai para longe de quem bateu", g.sprite.flip_h)
	await _espera(0.9)
	_check("derrubado: levanta e segue vivo", g.sprite.animation != &"death" and not g.is_dead and not g.sprite.flip_h)
	var v := g.health
	g.estados.poe("sangra", 1.5, player, 10.0)
	await _espera(1.7)
	_check("sangra: perde vida aos poucos e para", g.health < v and g.health > v - 6.0 and not g.estados.tem("sangra"), v - g.health)
	g.health = 0.5
	g.estados.poe("sangra", 1.5, player, 10.0)
	await _espera(0.8)
	_check("sangra: pode matar, uma vez só", g.is_dead and g.estados.ativos.is_empty())
	var c: Enemy = world.enemy_spawner.spawn_at("ogre", player.global_position + Vector2(70, 0), {"boss": true})
	c.estados.poe("atordoa", 1.0, player)
	_check("chefe resiste", c.estados.ativos.atordoa.s < 0.5)
	c.queue_free()

func _npc() -> void:
	player.global_position = world.npc_manager.villages.brasa.center
	world.streamer.update_now()
	world.day_night.set_hour(11.0)
	for i in 40:
		world.npc_manager.refresh_now()
		await get_tree().process_frame
	var n: VillagerNpc
	for x in world.npc_manager.npcs.values():
		if is_instance_valid(x) and x.can_be_hit():
			n = x
			break
	if n == null:
		_check("há morador à vista para o teste", false)
		return
	_vira("salino")
	player.global_position = n.global_position + Vector2(-16, 0)
	await _espera(0.05)
	_check("giro não pega morador em paz", not n in Especial.alvos(player, Especial.de("salino"), Vector2.RIGHT))
	n.fight_target = player
	_check("mas pega quem está brigando com ele", n in Especial.alvos(player, Especial.de("salino"), Vector2.RIGHT))
	n.fight_target = null
	_check("soco pega quem está na frente", n in Especial.alvos(player, Especial.de("dude"), Vector2.RIGHT))

# O guarda de cada povo usa o golpe dele: avisa, acerta se ninguém sair, e só em quem briga com ele
func _guarda(povo: String, onde: Vector2) -> VillagerNpc:
	var mgr = world.npc_manager
	var d := NpcDef.new()
	d.id = "teste_" + povo
	d.role = "guard"
	d.village = mgr.villages.keys()[0]
	d.display_name = "Guarda"
	d.look = {"body": povo}
	var g: VillagerNpc = VillagerNpc.new()
	g.def = d
	g.state = NpcState.new()
	g.state.npc_id = d.id
	g.manager = mgr
	g.nav = world.npc_manager.nav if "nav" in world.npc_manager else null
	g.position = player.global_position + onde
	mgr._npc_root.add_child(g)
	g.set_process(false)
	return g

func _guardas() -> void:
	var regra: Dictionary = Especial.dados().regra.npc
	var calado := []
	var errou := []
	var preso := []
	for sp in Especial.dados().povos:
		var e := Especial.de(sp)
		var g := _guarda(sp, Vector2(-120, 0))
		var b := _alvo("goblin", Vector2(-120 + 22, 0))
		b.set_physics_process(false)
		await _espera(0.1)
		g._engage(b)
		g.especial_left = 0.0
		if not EspecialNpc.alcanca(g, b):
			calado.append(sp)
		EspecialNpc.usa(g, b)
		var acerta := SpriteLibrary.hit_time(g.sprite.sprite_frames, g.sprite.animation)
		await _espera(float(regra.aviso))
		if b.health < 500.0:
			errou.append(sp + " sem aviso")
		await _espera(acerta + 0.35)
		if b.health >= 500.0:
			errou.append(sp)
		for i in 60:
			if not g.no_especial:
				break
			await _espera(0.1)
		if g.no_especial or g.especial_left < 4.0 or absf(g.sprite.position.y) > 0.01:
			preso.append(sp)
		g.queue_free()
		b.queue_free()
		await _espera(0.05)
	_check("guarda: todo povo sabe usar o golpe dele", calado.is_empty(), calado)
	_check("guarda: avisa antes e acerta quem ficou", errou.is_empty(), errou)
	_check("guarda: volta ao normal e espera para repetir", preso.is_empty(), preso)

	var h := _guarda("dude", Vector2(-24, 0))
	await _espera(0.1)
	var livre: Callable = player.take_damage_filter
	player.take_damage_filter = Callable()
	player.health = player.max_health
	_check("guarda em paz: o jogador não é alvo", not player in Especial.vivos(h))
	h._engage(player)
	world.npc_manager._hostile_village = h.def.village
	world.npc_manager._hostile_until = Time.get_ticks_msec() + 999999
	_check("guarda hostil: o jogador é alvo, outro morador nunca", player in Especial.vivos(h) and not Especial.vivos(h).any(func(x): return x is VillagerNpc), world.npc_manager.player_hostile_to(h))
	EspecialNpc.usa(h, player)
	await _espera(1.2)
	_check("guarda hostil: acerta o jogador, e fica anotado", player.health < player.max_health and PlayerLog.count("especial_sofrido") > 0, player.max_health - player.health)
	await _espera(1.0)
	player.health = player.max_health
	EspecialNpc.usa(h, player)
	await _espera(0.35)
	h.take_hit(1.0, player)
	await _espera(1.0)
	_check("bater durante o aviso corta o golpe", player.health == player.max_health and not h.no_especial, player.health)
	EspecialNpc.usa(h, player)
	await _espera(0.35)
	world.npc_manager._hostile_until = 0
	await _espera(1.0)
	_check("rendeu-se no meio: o golpe não sai", player.health == player.max_health, player.health)
	player.take_damage_filter = livre
	h.queue_free()
