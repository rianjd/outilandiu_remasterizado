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
	await _niveis()
	_veste(5)
	var j: Enemy = _bicho("javali_comum")
	j.nivel = 5
	_check("animal de caça não muda", is_equal_approx(_tira(j, 10.0, player), 10.0) and _golpeia(j, 1.0) == j.attack_damage)
	var o: Enemy = _bicho("ogre")
	o.nivel = 5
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
		{"boss": true, "hp_mult": 4, "dmg_mult": 1.5, "nivel": player.level} if chefe else {"nivel": player.level})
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

# ─── Nível (criaturas.json: combate.nivel) ───────────────────────────────────

func _niveis() -> void:
	var r := EnemyConfig.regra_nivel()
	var teto := float(r.teto)
	var soco: Dictionary
	# entre iguais, os mesmos golpes em qualquer nível; com diferença, o fator
	var tab := PackedStringArray()
	var iguais := {}
	var ruins := []
	for nivel in [1, 5, 15, 30, 50]:
		_veste_nivel(nivel)
		soco = Player.STRIKES[player.strike_kind()]
		for t in ["goblin", "skeleton", "ogre"]:
			for d in [-10, 0, 5, 10, 20]:
				var m: int = nivel + d
				if m < 1 or m > int(r.max):
					continue
				var e: Enemy = _bicho(t)
				e.nivel = m
				e.health = e.max_health
				var cheio := e.max_health
				# vida folgada: conta o golpe sem o teto
				e.max_health = 1e9
				e.health = 1000.0
				e.take_damage(player.stat_total("attack") * float(soco.mult), player, 0.0)
				var matar := ceili(cheio / (1000.0 - e.health) - 0.001)
				var dano := _golpeia(e, 1.0) - player.stat_total("defense") / 10.0
				var morrer := ceili(player.max_health / minf(dano, player.max_health * teto) - 0.001)
				tab.append("jogador %d  %s %+d: matar %d morrer %d" % [nivel, t, d, maxi(matar, ceili(1.0 / teto)), morrer])
				var k := "%s %d" % [t, d]
				if not iguais.has(k):
					iguais[k] = []
				iguais[k].append([matar, morrer])
				e.free()
	if OS.get_environment("TABELA") != "":
		FileAccess.open(OS.get_environment("TABELA") + ".niveis", FileAccess.WRITE).store_string("\n".join(tab) + "\n")
	for t in ["goblin", "skeleton", "ogre"]:
		var v: Array = iguais[t + " 0"]
		var ms := v.map(func(a): return a[0])
		var ds := v.map(func(a): return a[1])
		if ms.max() - ms.min() > 1 or ds.max() - ds.min() > 2:
			ruins.append([t, v])
		for d in [-10, 5, 10, 20]:
			var x: Array = iguais["%s %d" % [t, d]]
			if signi(x[0][0] - v[0][0]) == -signi(d):
				ruins.append([t, d, x[0], v[0]])
	_check("iguais: mesma faixa nos níveis 1, 5, 15, 30 e 50; a diferença pesa para o lado certo", ruins.is_empty(), ruins)

	_veste_nivel(1)
	var forte: Enemy = _bicho("ogre")
	forte.nivel = 50
	_check("nível 50 contra 1: um golpe leva no máximo o teto",
		_chega(forte, 1e5) <= player.max_health * teto + 0.01 and player.health > 0.0, player.health)
	var fraco: Enemy = _bicho("goblin")
	fraco.nivel = 1
	fraco.health = fraco.max_health
	_veste_nivel(50)
	fraco.take_damage(player.stat_total("attack") * float(soco.mult), player, 0.0)
	_check("o teto é só do jogador: nível 50 mata o goblin 1 cheio de um golpe", fraco.is_dead, fraco.health)
	var registro: Dictionary = GameData.world_log.filter(func(ev): return ev.type == "kill").back().data
	_check("o registro leva o nível de quem morreu e de quem matou", registro.nivel == 1 and registro.nivel_quem == 50, registro)
	forte.free()

	# quem nasce: nível próprio, na faixa do lugar, baixos mais comuns
	var centro: Array = GameData.world_manifest().villages.brasa.center
	var perto := Vector2(centro[0], centro[1])
	var borda := _onde([1, 15])
	var vistos := {}
	for k in 2000:
		var n := EnemyConfig.nivel_em(borda)
		vistos[n] = int(vistos.get(n, 0)) + 1
	_check("nasce de 1 a 15, com o 15 raro", vistos.keys().min() == 1 and vistos.keys().max() <= 15
		and vistos.get(1, 0) > vistos.get(15, 0) * 10, vistos)
	var fora := []
	for modo in VillageConfig.modos().values():
		for l in modo.get("nascimentos", []):
			var c: Array = GameData.world_manifest().villages[l.lugar].center
			if EnemyConfig.faixa_em(Vector2(c[0], c[1])) != [1, 8]:
				fora.append(l.lugar)
	_check("toda cidade onde se nasce começa em 1 a 8", fora.is_empty(), fora)
	_check("existe meio (8 a 25) e ermo (25 a 50) no mapa", _onde([8, 25]) != Vector2.INF and _onde([25, 50]) != Vector2.INF)
	var salto := 0
	var antes := EnemyConfig.faixa_em(perto)
	for k in range(1, 300):
		var f := EnemyConfig.faixa_em(perto + Vector2(0, -100.0 * k))
		salto = maxi(salto, absi(f[1] - antes[1]))
		antes = f
	_check("a faixa muda aos poucos, sem degrau", salto <= 2, salto)
	var b: Bando = world.enemy_spawner.nasce_bando("wolf", player.global_position + Vector2(200, 0), 4)
	var ns: Array = b.bichos.map(func(e): return e.nivel) if b else []
	_check("bando com níveis próximos", not ns.is_empty() and ns.max() - ns.min() <= 2 * int(r.lugar.bando), ns)
	for e in (b.bichos.duplicate() if b else []):
		e.free()

	_experiencia()
	_evolucao()

	# o guarda não perde para bicho comum da região dele
	var perde := []
	for t in EnemyConfig.ENEMIES:
		var c: Dictionary = EnemyConfig.ENEMIES[t]
		if not c.get("luta", "") in ["bando", "comum"]:
			continue
		# pior caso: o bicho no teto da região, o mesmo nível do guarda (fator 1)
		var guarda_mata := ceili(float(c.max_health) / VillagerNpc.GUARD_DAMAGE) * VillagerNpc.GUARD_COOLDOWN
		var e: Enemy = _bicho(t)
		var fr := e.sprite.sprite_frames
		var ciclo := SpriteLibrary.duration(fr, SpriteLibrary.resolve(fr, "attack", "left", "left")) + float(c.get("attack_rest", 0.0))
		var bicho_mata := ceili(VillagerNpc.GUARD_HP / float(c.attack_damage)) * ciclo
		e.free()
		if guarda_mata >= bicho_mata:
			perde.append([t, guarda_mata, bicho_mata])
	_check("guarda vence bicho comum do teto da região", perde.is_empty(), perde)

	# nível 50 para de subir; salvar e abrir
	_veste_nivel(49)
	player.xp = 0
	player.gain_xp(1000000)
	_check("para no 50", player.level == 50 and GameData.player_level == 50, player.level)
	var d: Dictionary = JSON.parse_string(JSON.stringify(GameData.to_dict()))
	d.level = 50
	d.xp = 7
	GameData.player_level = 1
	GameData.apply_dict(d)
	_check("salvar e abrir mantém o 50 e a experiência", GameData.player_level == 50 and GameData.player_xp == 7, [GameData.player_level, GameData.player_xp])
	d.level = 70
	GameData.apply_dict(d)
	_check("save antigo acima de 50 abre em 50", GameData.player_level == 50, GameData.player_level)

# Nível sem trocar a roupa: a arma da faixa dele
func _veste_nivel(nivel: int) -> void:
	_veste(10 if nivel >= 10 else (5 if nivel >= 5 else 1))
	player.level = nivel
	GameData.player_level = nivel
	player.stage = 1
	player.max_health = 100.0 + 5.0 * (nivel - 1)
	player.health = player.max_health

# Um ponto do mapa com essa faixa de nível
func _onde(faixa: Array) -> Vector2:
	for x in range(2000, 82000, 2000):
		for y in range(2000, 64000, 2000):
			if EnemyConfig.faixa_em(Vector2(x, y)) == faixa:
				return Vector2(x, y)
	return Vector2.INF

func _experiencia() -> void:
	var sobe := true
	for n in range(2, 50):
		sobe = sobe and EnemyConfig.xp_para_subir(n) > EnemyConfig.xp_para_subir(n - 1)
	_check("cada nível pede mais que o anterior", sobe)
	var lutas := func(n: int): return float(GameData.xp_to_next(n)) / EnemyConfig.xp_de(11.0, n, n)
	_check("lutas do mesmo nível: 8 a 10 no primeiro, 60 a 80 no último",
		lutas.call(1) >= 8.0 and lutas.call(1) <= 10.0 and lutas.call(49) >= 60.0 and lutas.call(49) <= 80.0,
		[lutas.call(1), lutas.call(49)])
	var igual := EnemyConfig.xp_de(12.0, 20, 20)
	_check("muito abaixo quase nada, acima rende mais", EnemyConfig.xp_de(12.0, 20, 40) * 20 <= igual
		and EnemyConfig.xp_de(12.0, 25, 20) > EnemyConfig.xp_de(12.0, 25, 25), [EnemyConfig.xp_de(12.0, 20, 40), igual])

func _evolucao() -> void:
	_check("evolui em 15 e 35", [1, 14, 15, 34, 35].map(func(n): return SpeciesConfig.stage_for_level("dragon", n)) == [1, 1, 2, 2, 3])
	var d: Dictionary = JSON.parse_string(JSON.stringify(GameData.to_dict()))
	d.species = "dragon"
	d.level = 6
	d.erase("stage")
	GameData.apply_dict(d)
	_check("save antigo que já evoluiu não volta", GameData.stage() == 2, GameData.stage())
	GameData.apply_dict(JSON.parse_string(JSON.stringify(GameData.to_dict())))
	_check("e continua assim depois de salvar", GameData.stage() == 2 and GameData.player_stage == 2, GameData.stage())

# O golpe de `e` com esse dano, pelo caminho de verdade (com defesa e teto)
func _chega(e: Enemy, dano: float) -> float:
	player.take_damage_filter = Callable()
	player.health = player.max_health
	player.is_dodging = false
	e.is_noc = false
	player.take_damage(dano, e, 0.0)
	return player.max_health - player.health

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
