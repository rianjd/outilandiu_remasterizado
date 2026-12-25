extends "res://tests/efeitos_regras.gd"
# Especial de cada povo (tecla E), estados e teclas. Rodar: res://tests/EspecialRegras.tscn -- --saves-dir=<pasta nova>

func _run() -> void:
	_saves()
	await _abre()
	_teclas()
	for sp in Especial.dados().povos:
		await _povo(sp)
	await _estados()
	await _npc()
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

func _teclas() -> void:
	var t := func(a): return InputMap.action_get_events(a).filter(func(e): return e is InputEventKey).map(func(e): return e.physical_keycode)
	_check("X magia, C cura, E especial", KEY_X in t.call("fireball") and t.call("use_potion") == [KEY_C] and t.call("especial") == [KEY_E] and not InputMap.has_action("spell_2"))

func _vira(sp: String) -> void:
	player.species = sp
	player.stage = 1
	player._setup_sprite()
	player.equipment_changed.emit()
	player.especial_left = 0.0
	player.stamina_percentage = 100.0
	player.attack = 10.0

func _alvo(tipo: String, onde: Vector2) -> Enemy:
	var e: Enemy = world.enemy_spawner.spawn_at(tipo, player.global_position + onde)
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
	for g in [perto, tras, longe]:
		g.attack_range = 0.0
		g.chase_speed = 0.0
		g.move_speed = 0.0
	await _espera(0.1)
	var x := perto.global_position.x
	_check("%s: tem desenho próprio" % sp, SpriteLibrary.resolve(player.sprite.sprite_frames, "especial", "right", "right").begins_with("especial"))
	player._especial(e, Vector2.RIGHT)
	_check("%s: gasta fôlego e espera, e não repete" % sp, player.stamina_percentage < 66.0 and player.especial_left > 4.0 and not player.pode_especial())
	var acerta := SpriteLibrary.hit_time(player.sprite.sprite_frames, player.sprite.animation)
	await _espera(acerta * 0.6)
	_check("%s: prepara antes de acertar" % sp, perto.health == 500.0)
	await _espera(acerta * 0.4 + 0.12)
	_check("%s: acerta quem está na frente" % sp, perto.health < 500.0, 500.0 - perto.health)
	_check("%s: atrás só pega se for em volta" % sp, (tras.health < 500.0) == (e.forma == "volta"))
	_check("%s: não alcança longe" % sp, longe.health == 500.0)
	if e.has("estado"):
		_check("%s: deixa %s" % [sp, e.estado.tipo], perto.estados.tem(e.estado.tipo))
	if e.has("guarda"):
		_check("%s: recebe menos dano enquanto provoca" % sp, player._guarda_left > 0.0 and perto.target == player)
	if e.has("magia"):
		_check("%s: próximo feitiço custa metade" % sp, is_equal_approx(player.custo_magia(), Player.FIREBALL_COST * 0.5))
		player.stamina_percentage = 100.0
		player._paga_magia()
		_check("%s: e o seguinte volta ao preço" % sp, is_equal_approx(player.stamina_percentage, 75.0) or player.stamina_percentage < 76.5 and is_equal_approx(player.custo_magia(), Player.FIREBALL_COST), player.stamina_percentage)
	await _espera(0.25)
	_check("%s: empurra" % sp, perto.global_position.x - x > float(e.empurra) * 0.6, "%.1f px" % (perto.global_position.x - x))
	await _espera(float(e.get("gira", 0.0)) + 0.5)
	_check("%s: devolve o controle, virado para o golpe" % sp, player.direction == "right" and not player.is_attacking and player._impulso == Vector2.ZERO)
	for g in [perto, tras, longe]:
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
