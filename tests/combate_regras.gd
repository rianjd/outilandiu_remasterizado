extends "res://tests/efeitos_regras.gd"
# Vida e dano das lutas (data/world/criaturas.json: combate). Mede golpes, segundos e vida perdida
# de cada criatura nos níveis 1, 5 e 10 e confere as faixas de cada tipo.
# Rodar: res://tests/CombateRegras.tscn -- --saves-dir=<pasta nova>. TABELA=<arquivo>: grava a tabela.

# tipo -> [golpes para matar (de, até), golpes para matar o jogador (de, até)]
const FAIXAS := {"bando": [3, 4, 9, 11], "comum": [5, 7, 6, 8], "pesado": [9, 12, 4, 5], "chefe": [25, 999, 4, 5]}
const NIVEIS := {
	1: [],
	5: [ItemConfig.ID.IRON_SWORD, ItemConfig.ID.LEATHER_VEST],
	10: [ItemConfig.ID.EMBER_SWORD, ItemConfig.ID.IRON_ARMOR, ItemConfig.ID.IRON_HELMET],
}

func _run() -> void:
	seed(5)
	await _abre()
	var tabela := PackedStringArray(["nivel\tcriatura\ttipo\tmatar\tmorrer\ts\tperde%\tdesviando%"])
	var ruins := {}
	for nivel in NIVEIS:
		_veste(nivel)
		var lista := EnemyConfig.ENEMIES.keys().filter(func(t): return EnemyConfig.ENEMIES[t].has("attack_damage"))
		for t in lista + ["chefe:goblin_chief"]:
			var m := await _mede(t)
			tabela.append("%d\t%s\t%s\t%d\t%d\t%.1f\t%d\t%d" % [nivel, t, m.luta, m.matar, m.morrer, m.s, m.perde, m.perde / 2])
			if not FAIXAS.has(m.luta):
				continue
			var f: Array = FAIXAS[m.luta]
			var erro := []
			if m.matar < f[0] or m.matar > f[1]:
				erro.append("matar %d" % m.matar)
			if m.morrer < f[2] or m.morrer > f[3]:
				erro.append("morrer %d" % m.morrer)
			if m.maior >= player.max_health:
				erro.append("mata de um golpe")
			if nivel == 1 and m.luta in ["bando", "comum"] and m.perde / 2 > 60:
				erro.append("nível 1 cruel: %d%%" % (m.perde / 2))
			if not erro.is_empty():
				ruins.get_or_add(m.luta, []).append([nivel, t, erro])
	for tipo in FAIXAS:
		_check("faixas do tipo %s nos níveis 1, 5 e 10" % tipo, not ruins.has(tipo), ruins.get(tipo, ""))
	_veste(5)
	var j: Enemy = _bicho("javali_comum")
	_check("animal de caça não muda", is_equal_approx(_tira(j, 10.0, player), 10.0) and _golpeia(j, 1.0) == j.attack_damage)
	var o: Enemy = _bicho("ogre")
	_check("quem não é o jogador bate no monstro como antes", is_equal_approx(_tira(o, 10.0, j), 10.0))
	var cru := _tira(o, 10.0, player)
	o.health = 1000.0
	o.sofre(10.0, player)
	_check("golpe e sangramento do jogador valem o mesmo", is_equal_approx(1000.0 - o.health, cru), [1000.0 - o.health, cru])
	j.free()
	o.free()
	await _empurrao()
	var saida := OS.get_environment("TABELA")
	if saida != "":
		FileAccess.open(saida, FileAccess.WRITE).store_string("\n".join(tabela) + "\n")
	print("COMBATE ", "tudo certo" if falhas == 0 else "%d FALHA(S)" % falhas)
	get_tree().quit(int(falhas > 0))

# O jogador daquele nível, com a arma e a armadura que teria
func _veste(nivel: int) -> void:
	player.level = nivel
	GameData.player_level = nivel
	player.stage = SpeciesConfig.stage_for_level(player.species, nivel)
	player.max_health = float(SpeciesConfig.stats_for(player.species).max_health) + 5.0 * (nivel - 1) \
		+ float(SpeciesConfig.STAGE_BONUS.max_health) * (player.stage - 1)
	player.health = player.max_health
	player.equip = {}
	for id in NIVEIS[nivel]:
		player.equip[ItemConfig.slot_of(id)] = id

# Vida que um golpe de `dano` tira do bicho
func _tira(e: Enemy, dano: float, de: Node) -> float:
	e.health = 1000.0
	e.take_damage(dano, de, 0.0)
	return 1000.0 - e.health

# O que chega ao jogador num golpe (antes da defesa); ele não se fere
func _golpeia(e: Enemy, mult: float) -> float:
	e.is_noc = false                   # quem ainda sente o golpe não machuca
	var visto := [0.0]
	player.take_damage_filter = func(d): visto[0] = d; return false
	EspecialBicho.atinge(player, e.attack_damage, {"mult": mult}, e)
	return visto[0]

func _mede(t: String) -> Dictionary:
	var chefe := t.begins_with("chefe:")
	var tipo := t.trim_prefix("chefe:")
	var e: Enemy = world.enemy_spawner.spawn_at(tipo, player.global_position + Vector2(24, 0),
		{"boss": true, "hp_mult": 4, "dmg_mult": 1.5} if chefe else {})
	e.set_physics_process(false)
	var soco: Dictionary = Player.STRIKES[player.strike_kind()]
	var def := player.stat_total("defense") / 10.0
	var matar := ceili(e.max_health / _tira(e, player.stat_total("attack") * float(soco.mult), player) - 0.001)
	var dano := _golpeia(e, 1.0) - def
	var morrer := ceili(player.max_health / dano - 0.001)
	var s := matar * (float(soco.delay) + 0.2)
	var fr := e.sprite.sprite_frames
	var anim := SpriteLibrary.resolve(fr, "attack", "left", "left")
	var ciclo := SpriteLibrary.duration(fr, anim) + float(e.cfg.get("attack_rest", 0.0))
	var mult: float = maxf(1.0, float(e.cfg.get("especial", {}).get("mult", 1.0)))
	var out := {"luta": "chefe" if chefe else str(e.cfg.get("luta", "caça")), "matar": matar, "morrer": morrer, "s": s,
		"perde": roundi(100.0 * ceilf(s / ciclo) * dano / player.max_health), "maior": _golpeia(e, mult) - def}
	e.free()
	await get_tree().process_frame
	return out

# ─── Empurrão (criaturas.json: combate.tranco) ───────────────────────────────

# Um tranco para `dir` num chão limpo: quantos px o jogador andou
func _joga(forca: float, peso: float, dir: Vector2, de: Vector2, seguido := false) -> float:
	if not seguido:
		player.remove_meta("tranco_janela")
	player.global_position = de
	NavService.tranco(player, player.nav_body.nav, dir, forca, peso, Vector2.ZERO, player.nav_body)
	await _espera(0.3)
	return player.global_position.distance_to(de)

# O ponto mais perto, saindo de `de` para `dir`, em que `bate` vale
func _procura(de: Vector2, dir: Vector2, bate: Callable) -> Vector2:
	for i in 2000:
		if bate.call(de + dir * i):
			return de + dir * i
	return Vector2.INF

# Jogado de 20 px antes do obstáculo, para cima dele: anda e para sem entrar
func _para_em(nome: String, borda: Vector2, dir: Vector2, livre: Callable) -> void:
	var de := borda - dir * 20.0
	player.global_position = de
	world.streamer.update_now()
	await _espera(0.3)
	var andou: float = await _joga(48.0, 0.6, dir, de)
	_check("empurrão para na " + nome, andou < 21.0 and livre.call(player.global_position), andou)

func _empurrao() -> void:
	player.set_physics_process(false)
	var casa := player.global_position
	var nav: NavService = player.nav_body.nav
	var limpo := Vector2.ZERO
	for d in [Vector2.RIGHT, Vector2.LEFT, Vector2.UP, Vector2.DOWN]:
		if nav.clear_line(casa, casa + d * 90.0, player.nav_body.large, player.nav_body.meio):
			limpo = d
			break
	_check("há chão limpo para medir", limpo != Vector2.ZERO)
	var leve: float = await _joga(12.0, 0.6, limpo, casa)
	var medio: float = await _joga(12.0, 1.0, limpo, casa)
	var pesado: float = await _joga(12.0, 4.0, limpo, casa)
	_check("leve voa mais que pesado", leve > medio and medio > pesado and pesado < 4.0, [leve, medio, pesado])
	var um: float = await _joga(48.0, 1.0, limpo, casa)
	var dois: float = await _joga(48.0, 1.0, limpo, casa, true)
	_check("o segundo seguido vale menos", dois < um * 0.6 and dois > 0.0, [um, dois])
	await _espera(1.0)
	var outro: float = await _joga(48.0, 1.0, limpo, casa, true)
	_check("passada a janela volta a valer inteiro", absf(outro - um) < 1.0, outro)
	var longe: float = await _joga(999.0, 0.4, limpo, casa)
	_check("distância máxima", longe <= float(EnemyConfig.dados().combate.tranco.max) + 0.5, longe)
	for t in ["goblin", "javali", "ogre"]:
		print("forca ", t, " ", EnemyConfig.ENEMIES[t].get("empurra", EnemyConfig.dados().combate.tipos[EnemyConfig.ENEMIES[t].luta].empurra))
	var ogro: Enemy = _bicho("ogre")
	var goblin: Enemy = _bicho("goblin")
	_check("o golpe do ogro é o pesado", ogro.forca() > goblin.forca() * 3.0, [goblin.forca(), ogro.forca()])

	# o golpe comum do monstro empurra o jogador, e o dash não é interrompido
	player.remove_meta("tranco_janela")
	player.global_position = casa
	ogro.global_position = casa - limpo * 30.0
	ogro.is_noc = false
	player.take_damage_filter = Callable()
	player.health = player.max_health
	player.is_dodging = true
	player.take_damage(1.0, ogro)
	await _espera(0.3)
	_check("dash não é interrompido nem empurrado", player.global_position == casa and player.is_dodging and not player.is_noc)
	player.is_dodging = false
	player.take_damage(1.0, ogro)
	await _espera(0.3)
	var voou := player.global_position.distance_to(casa)
	_check("golpe comum do ogro joga o jogador longe e solta", voou > 30.0 and not player.is_noc, voou)
	ogro.free()
	goblin.free()

	var seco := func(p: Vector2) -> bool: return nav.walkable(p)
	var parede := Vector2.INF
	for y in range(-12, 13):
		var p := _procura(casa + Vector2(0, y * 32), Vector2.RIGHT, func(q): return not nav.walkable(q))
		if p != Vector2.INF and p.x - casa.x < 600.0 and world.streamer.water_depth(p) > 0.0 \
				and nav.clear_line(p - Vector2(40, 0), p - Vector2(2, 0), player.nav_body.large, player.nav_body.meio):
			parede = p
			break
	_check("achou parede", parede != Vector2.INF)
	await _para_em("parede", parede, Vector2.RIGHT, seco)
	var lm: Dictionary = world.streamer.data.manifest.landmarks
	var terra := Vector2(lm.shore[0], lm.shore[1])
	var fundo := Vector2(lm.deep_water[0], lm.deep_water[1])
	player.global_position = terra
	world.streamer.update_now()
	await _espera(0.5)
	var rumo := terra.direction_to(fundo)
	var margem := _procura(terra, rumo, func(q): return world.streamer.water_depth(q) <= 0.0)
	_check("achou água", margem != Vector2.INF)
	await _para_em("água", margem, rumo, func(q): return world.streamer.water_depth(q) > 0.0)
