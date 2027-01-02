extends "res://tests/efeitos_regras.gd"
# Criaturas de data/world/criaturas.json: onde nascem, como agem, especial, caça e animais.
# Rodar: res://tests/CriaturasRegras.tscn -- --saves-dir=<pasta nova>. env QUAL: uma parte só (nome da função).

const PARTES := ["dados", "nascem", "golpes", "especiais", "somem", "animais", "bandos", "medos", "fugas", "cacadas", "fazendas", "caca", "jogador", "tempo", "area"]
const CLAREIRA := Vector2(48690, 17422)
const LOTE2 := ["aranha", "morcego", "caranguejo", "jacare", "besouro", "jacare_comum", "caranguejo_comum"]

func _init() -> void:
	limite = 2400.0

func _run() -> void:
	seed(3)
	await _abre()
	var qual := OS.get_environment("QUAL")
	for p in PARTES:
		if qual == "" or qual == p:
			await call("_" + p)
	print("CRIATURAS " + ("tudo certo" if falhas == 0 else "%d falhas" % falhas))
	get_tree().quit(int(falhas > 0))

func _limpa() -> void:
	for e in get_tree().get_nodes_in_group("enemies"):
		e.free()
	for p in world.get_children():
		if p is Perigo:
			p.free()
	player.estados.limpa()
	player.health = player.max_health
	player.is_noc = false

func _solta(tipo: String, onde: Vector2) -> Enemy:
	var e: Enemy = world.enemy_spawner.spawn_at(tipo, player.global_position + onde, {"nivel": player.level})   # sem sorte no dano
	e.especial_left = 99.0
	return e

func _novas() -> Array:
	return EnemyConfig.ENEMIES.keys().filter(func(t): return SpriteLibrary.load_character(EnemyConfig.ENEMIES[t].get("sprites", [t])[0]).extra.sombra.size() > 0)

# ─── Dado ────────────────────────────────────────────────────────────────────

func _dados() -> void:
	var d := EnemyConfig.dados()
	var ruins := []
	for b in d.biomas.values() + d.lugares.values().map(func(x): return x.linhas):
		for l in b:
			if not EnemyConfig.ENEMIES.has(l.tipo) or float(l.peso) <= 0.0:
				ruins.append(l)
	_check("biomas só citam criatura que existe", ruins.is_empty(), ruins)
	ruins = []
	for t in EnemyConfig.ENEMIES:
		var c := EnemyConfig.for_type(t)
		if not d.temperamentos.has(c.get("temperamento", "hostil")) or not (d.biomas.values() + EnemyConfig.fazendas().values()).any(func(ls): return ls.any(func(l): return l.tipo == t)) and t != "minotaur":
			ruins.append(t)
		var e: Dictionary = c.get("especial", {})
		for x in [e, e.get("solta", {})]:
			for k in [x.get("estado"), x.get("bate")]:
				if k and not Especial.dados().estados.has(k.tipo):
					ruins.append([t, k])
			var desenhos := [x.get("acaba"), x.get("caminho"), x.get("segura"), x.get("amarra")]
			desenhos.append_array(x.get("desenho") if x.get("desenho") is Array else [x.get("desenho")])
			for a in desenhos:
				if a and Perigo.folha_de(a) == "":
					ruins.append([t, a])
	_check("toda criatura nasce em algum bioma, com temperamento, estado e desenho que existem", ruins.is_empty(), ruins)
	_check("hora que vira a noite", EnemyConfig.do_bioma("grass", 23.0, true).is_empty() and EnemyConfig.do_bioma("grass", 12.0, true).size() == 1)
	var tipos := func(ls: Array) -> Array: return ls.map(func(l): return l.tipo)
	_check("jacaré e caranguejo do mato só na beira d'água", not tipos.call(EnemyConfig.do_bioma("grass", 12.0, false, 4.0)).has("jacare")
		and tipos.call(EnemyConfig.do_bioma("grass", 12.0, false, 1.0)).has("jacare") and tipos.call(EnemyConfig.do_bioma("grass", 12.0, false, 1.0)).has("caranguejo"))
	_check("morcego na mata só de noite", tipos.call(EnemyConfig.do_bioma("forest", 22.0, false)).has("morcego") and not tipos.call(EnemyConfig.do_bioma("forest", 12.0, false)).has("morcego"))
	var pontos: Array = GameData.world_manifest().points
	var mina: Dictionary = pontos.filter(func(q): return q.kind == "mina")[0]
	var ruina: Dictionary = pontos.filter(func(q): return q.kind == "ruina" and q.biome == "grass")[0]
	var na_mina: Array = tipos.call(EnemyConfig.do_bioma("grass", 12.0, false, 4.0, Vector2(mina.x + 200, mina.y)))
	var na_ruina: Array = tipos.call(EnemyConfig.do_bioma("grass", 12.0, false, 4.0, Vector2(ruina.x, ruina.y)))
	_check("aranha e morcego na mina, morcego na ruína, a qualquer hora", na_mina.has("aranha") and na_mina.has("morcego") and na_ruina.has("morcego") and not na_ruina.has("aranha"), [na_mina, na_ruina])

# ─── Nascer ──────────────────────────────────────────────────────────────────

func _nascem() -> void:
	var sp: Node = world.enemy_spawner
	var fora := []
	var visto := {}
	var vez := 0
	var partidos := []
	var pontos: Array = GameData.world_manifest().points.filter(func(q): return q.kind in ["mina", "ruina"]).slice(0, 4)
	var beiras: Array = _beiras()
	for r in GameData.world_manifest().regions + beiras + beiras + pontos.map(func(q): return {"at": [q.x, q.y]}):
		vez += 1
		world.day_night.freeze_hour = [12.0, 22.0, 7.0, 18.0][vez % 4]
		world.day_night.set_hour(world.day_night.freeze_hour)
		player.global_position = Vector2(r.at[0], r.at[1])
		world.streamer.update_now()
		await get_tree().process_frame
		_limpa()
		var tela: Rect2 = sp._view_rect()
		for i in 40:
			_limpa()
			sp._check_and_spawn()
			for e in get_tree().get_nodes_in_group("enemies").filter(func(x): return x.bando == null or x.bando.casa.is_empty()):      # os de fazenda: _fazendas
				var b: String = world.biome_at(e.position)
				var na_lista: bool = EnemyConfig.do_bioma(b, world.day_night.hour, EnemyConfig.animal(e.enemy_type),
						world.streamer.water_depth(e.position), e.position).any(func(l): return l.tipo == e.enemy_type)
				visto[e.enemy_type] = visto.get(e.enemy_type, 0) + 1
				# o grupo se espalha 60 px do primeiro: só o primeiro tem de cumprir água e lugar
				if not na_lista and not EnemyConfig.dados().biomas.get(b, []).any(func(l): return l.tipo == e.enemy_type) \
						and not [Vector2.ZERO, Vector2(64, 0), Vector2(-64, 0), Vector2(0, 64), Vector2(0, -64)].any(func(v): return EnemyConfig.dos_lugares(e.position + v).any(func(l): return l.tipo == e.enemy_type)) or sp.is_safe(e.position) or tela.has_point(e.position) or not (world.is_walkable(e.position) or e.cfg.get("nada", false) and world.streamer.water_depth(e.position) >= Water.DEEP) \
						or e.bando and (sp.na_estrada(e.position) or not Bando.pisa(e, e.position)):
					fora.append([e.enemy_type, b, e.position])
				if e.bando and e == e.bando.bichos[0]:
					if not sp.serve(e.cfg, e.position):
						fora.append([e.enemy_type, "lugar errado", e.position])
					var minimo: int = EnemyConfig.dados().biomas[b].filter(func(l): return l.tipo == e.enemy_type).reduce(func(m, l): return mini(m, int(l.get("grupo", [1])[0])), 9)
					if e.bando.bichos.size() < minimo:
						partidos.append([e.enemy_type, e.bando.bichos.size()])
	_check("nascem no bioma delas, em chão livre, nunca em vila nem à vista", fora.is_empty(), fora.slice(0, 4))
	_check("animal nasce no lugar dele e com o bando inteiro", partidos.is_empty(), partidos.slice(0, 4))
	world.day_night.freeze_hour = 12.0
	world.day_night.set_hour(12.0)
	var faltou := _novas().filter(func(t): return not visto.has(t) and EnemyConfig.dados().biomas.values().any(func(ls): return ls.any(func(l): return l.tipo == t)))
	_check("todas as novas apareceram", faltou.is_empty(), [faltou, visto])
	_limpa()
	player.global_position = CLAREIRA
	world.streamer.update_now()
	await _espera(0.3)
	for i in 40:
		sp._check_and_spawn()
	var vivos := get_tree().get_nodes_in_group("enemies")
	var animais := vivos.filter(func(e): return e.bando and e.bando.casa.is_empty()).size()
	var grupos := {}
	for e in vivos:
		if e.bando:
			grupos[e.bando] = true
	_check("limite de bandos", grupos.size() <= int(EnemyConfig.dados().limites.bandos), grupos.size())
	_check("limite de vivos", vivos.size() - animais <= int(EnemyConfig.dados().limites.criatura) and animais <= int(EnemyConfig.dados().limites.animal), [vivos.size() - animais, animais])
	_limpa()

# Pontos à beira d'água em cada bioma que tem rio ou lago
func _beiras() -> Array:
	var out := []
	var st: ChunkStreamer = world.streamer
	for r in GameData.world_manifest().regions:
		for tenta in 400:
			var p := Vector2(r.at[0], r.at[1]) + Vector2.from_angle(randf() * TAU) * randf_range(500.0, 6000.0)
			var d := st.water_depth(p)
			if d > 0.5 and d < 2.0 and not world.enemy_spawner.is_safe(p):
				out.append({"at": [p.x, p.y]})
				break
	return out

# ─── Golpe, perseguição, morte ───────────────────────────────────────────────

# De onde o bicho para e bate, o soco (o golpe mais curto) também alcança ele, dos quatro lados
func _espada_alcanca() -> void:
	player.take_damage_filter = func(_d): return false
	for t in _novas():
		var errou := []
		for d in [Vector2.LEFT, Vector2.RIGHT, Vector2.UP, Vector2.DOWN]:
			_limpa()
			player.global_position = CLAREIRA
			await _espera(0.05)
			var e := _solta(t, d * (float(EnemyConfig.for_type(t).get("attack_range", 14.0)) - 1.0))
			e.set_physics_process(false)
			await get_tree().process_frame      # o NavService pousa quem é largo; o que se mede é o alcance
			e.global_position = player.global_position + d * (float(EnemyConfig.for_type(t).get("attack_range", 14.0)) - 1.0)
			e.direction = -d
			e._play(e._anim("idle"))
			var vida := e.health
			await player.sword.golpe(player.sword.global_position.direction_to(e.global_position + Vector2(0, -e.folha.body_height * 0.4)), 1.0, Player.STRIKES[""].reach, 0.05)
			if e.health >= vida:
				errou.append([d, e.global_position - player.global_position, Especial.caixa(e), player.sword.global_position - player.global_position])
		_check("%s: o soco alcança de onde ele bate" % t, errou.is_empty(), errou)

func _golpes() -> void:
	await _espada_alcanca()
	for t in _novas().filter(func(x): return not EnemyConfig.animal(x)):
		_limpa()
		_hora_de(t)
		player.global_position = CLAREIRA
		await _espera(0.2)
		var e := _solta(t, Vector2(130, 10))
		var apanhou := [0]
		var quadro := [-1, -1]
		player.take_damage_filter = func(_d):
			if apanhou[0] == 0:
				quadro[0] = e.sprite.frame
				quadro[1] = int(e.sprite.sprite_frames.get_meta(SpriteLibrary.HITS_META, {}).get(String(e.sprite.animation), -1))
			apanhou[0] += 1
			return false
		var d0: float = e.global_position.distance_to(player.global_position)
		var foi := 0.0
		var correu := false
		while apanhou[0] == 0 and foi < 7.0:
			await get_tree().physics_frame
			foi += 1.0 / 60.0
			correu = correu or String(e.sprite.animation).begins_with("run")
		_check("%s: persegue correndo e acerta" % t, apanhou[0] > 0 and correu and e.global_position.distance_to(player.global_position) < d0, "%.1f s, %.0f px" % [foi, e.global_position.distance_to(player.global_position)])
		_check("%s: o dano sai no quadro do golpe" % t, quadro[1] >= 0 and absi(quadro[0] - quadro[1]) <= 1, quadro)
		var caiu := [Vector2.INF, []]
		e.died.connect(func(p, i): caiu[0] = p; caiu[1] = i)
		e.take_damage(9999.0, player)
		await _espera(0.1)
		_morreu(t, e, caiu[1])
	for t in _novas().filter(func(x): return EnemyConfig.animal(x)):
		_limpa()
		var e := _solta(t, Vector2(130, 10))
		var caiu := [[]]
		e.died.connect(func(_p, i): caiu[0] = i)
		e.take_damage(9999.0, player)
		await _espera(0.1)
		_morreu(t, e, caiu[0])
	player.take_damage_filter = func(_d): return false
	_limpa()
	_hora_de("")
	await _jeitos()

# Quem teme o dia só aparece de noite
func _hora_de(t: String) -> void:
	var h := 22.0 if t != "" and EnemyConfig.for_type(t).get("luz", {}).get("dia", false) else 12.0
	world.day_night.freeze_hour = h
	world.day_night.set_hour(h)
	PlayerLog.hour = h

# cura, some e luz (criaturas.json)
func _jeitos() -> void:
	_limpa()
	player.global_position = CLAREIRA
	await _espera(0.2)
	var tr := _solta("troll", Vector2(150, 0))
	tr.set_physics_process(false)
	tr.health = tr.max_health * 0.5
	tr.sem_apanhar = 0.0
	for k in 60:
		tr._cura(0.05)
	_check("troll: apanhou há pouco, não se cura", is_equal_approx(tr.health, tr.max_health * 0.5), tr.health)
	for k in 100:
		tr._cura(0.05)
	var curou := tr.health - tr.max_health * 0.5
	_check("troll: sem apanhar, a vida volta", curou > 0.0 and tr.health <= tr.max_health, curou)
	tr.take_damage(1.0, player)
	var vida := tr.health
	tr._cura(1.0)
	_check("troll: um golpe corta a cura", is_equal_approx(tr.health, vida), [vida, tr.health])

	_limpa()
	_hora_de("espectro")
	player.take_damage_filter = func(_d): return false
	var es := _solta("espectro", Vector2(90, 0))
	es.target = player
	var sumiu := 0.0
	var voltou := false
	for k in 60 * 12:
		await get_tree().physics_frame
		if es.escondido:
			sumiu += 1.0 / 60.0
			if es.can_be_hit():
				sumiu = -100.0
		elif sumiu > 0.0:
			voltou = true
			break
	_check("espectro: some, não apanha sumido e volta", sumiu > 1.0 and voltou and es.can_be_hit(), [sumiu, voltou])
	var tocha: int = ItemConfig.ID.TORCH
	var antes := player.equip.duplicate()
	player.equip["shield"] = tocha
	es.global_position = player.global_position + Vector2(50, 0)
	var d0 := es.global_position.distance_to(player.global_position)
	for k in 180:      # termina o golpe que já tinha começado e foge
		await get_tree().physics_frame
		if es.global_position.distance_to(player.global_position) > d0 + 20.0:
			break
	_check("espectro: foge de quem leva luz", player.has_light() and es.global_position.distance_to(player.global_position) > d0 + 20.0 and not es.is_attacking,
		[player.has_light(), d0, es.global_position.distance_to(player.global_position)])
	player.equip = antes
	var chao := _no_chao()
	_hora_de("")
	await _espera(2.0)
	_check("espectro: de dia desaparece sem deixar nada", not is_instance_valid(es) and _no_chao() == chao)
	_limpa()

# Caiu o que é certo (100% e com ícone) e nada que não seja dele
func _morreu(t: String, e: Enemy, coisas: Array) -> void:
	var linhas: Array = Drops.dono(e.desenho).cai
	var ids := coisas.map(func(c): return c[0])
	var certo := linhas.filter(func(l): return float(l[1]) >= 100.0 and l.size() < 5 and ItemConfig.ITEMS[ItemConfig.id_of(l[0])].get("icon", "") != "").slice(0, 3)
	_check("%s: morre e deixa o item" % t, e.is_dead and String(e.sprite.animation).begins_with("death") and not Drops.dono(e.desenho).has("falta")
		and certo.all(func(l): return ids.has(ItemConfig.id_of(l[0]))) and ids.all(func(i): return linhas.any(func(l): return ItemConfig.id_of(l[0]) == i)), [ids, certo])

# ─── Especial ────────────────────────────────────────────────────────────────

func _especiais() -> void:
	for t in _novas():
		var e: Dictionary = EnemyConfig.for_type(t).get("especial", {})
		if e.is_empty():
			continue
		_limpa()
		_hora_de(t)
		player.global_position = CLAREIRA
		await _espera(0.2)
		var longe := clampf(70.0, float(e.de), float(e.ate) - 14.0)
		var b := _solta(t, Vector2(-longe, 0))
		b.target = player
		b.set_physics_process(true)
		var golpes := []
		player.take_damage_filter = func(d): golpes.append(d); return false
		await get_tree().physics_frame
		b.especial_left = 0.0
		_check("%s: especial pronto na distância certa" % t, EspecialBicho.pronto(b, player), [b.global_position.distance_to(player.global_position), b.is_attacking, b.especial_left])
		b.is_attacking = false
		EspecialBicho.usa(b, player)
		var aviso := SpriteLibrary.hit_time(b.sprite.sprite_frames, b.sprite.animation)
		await _espera(aviso * 0.8)
		_check("%s: avisa antes (%.2f s) sem machucar" % [t, aviso], golpes.is_empty() and aviso >= 0.4 and String(b.sprite.animation).begins_with("special"), b.sprite.animation)
		var estado := ""
		var foi := 0.0
		var longe_dele := 0.0
		while foi < 4.0 and (b.is_attacking or (estado == "" and e.has("estado"))):
			longe_dele = maxf(longe_dele, player.global_position.distance_to(b.global_position))
			await get_tree().physics_frame
			foi += 1.0 / 60.0
			if estado == "" and not player.estados.ativos.is_empty():
				estado = str(player.estados.ativos.keys()[0])
		var quer: String = e.get("estado", {}).get("tipo", "")
		_check("%s: acerta e deixa %s" % [t, quer if quer != "" else "empurrado"], not golpes.is_empty() and estado == quer, [golpes.slice(0, 3), estado, "%.2f s" % foi])
		if e.forma == "fio":
			_check("%s: o fio puxa o alvo para perto e solta as raízes de lado" % t, player.global_position.distance_to(b.global_position) < longe - 15.0
				and player.estados._desenhos.is_empty(), [longe, player.global_position.distance_to(b.global_position)])
		if e.forma == "travessia":
			_check("%s: passa para o outro lado e se vira" % t, b.global_position.x > player.global_position.x and b.direction.x < -0.7, [b.global_position - player.global_position, b.direction])
		if float(e.get("empurra", 0.0)) > 20.0 and quer == "":
			_check("%s: joga o alvo para longe" % t, longe_dele > longe + 15.0, [longe, longe_dele])
		_check("%s: termina e volta a agir" % t, not b.is_attacking and b.embalo == Vector2.ZERO and b.especial_left > 0.0)
	# quem sai da frente do fio e das raízes escapa
	for t in ["aranha", "jacare"]:
		_limpa()
		player.global_position = CLAREIRA
		await _espera(0.2)
		var b := _solta(t, Vector2(-80, 0))
		var levou := [0]
		player.take_damage_filter = func(_d): levou[0] += 1; return false
		await get_tree().physics_frame
		EspecialBicho.usa(b, player)
		await _espera(SpriteLibrary.time_until(b.sprite.sprite_frames, b.sprite.animation, 4) + 0.02 if t == "jacare" else 0.2)
		player.global_position += Vector2(0, 80)
		await _espera(2.0)
		_check("%s: dá para sair da frente do especial" % t, levou[0] == 0 and player.estados.ativos.is_empty(), [levou[0], player.estados.ativos.keys()])
	# aranha ferida no meio do arrasto solta o alvo
	_limpa()
	player.global_position = CLAREIRA
	await _espera(0.2)
	var ar := _solta("aranha", Vector2(-110, 0))
	player.take_damage_filter = func(_d): return false
	await get_tree().physics_frame
	EspecialBicho.usa(ar, player)
	await _espera(SpriteLibrary.time_until(ar.sprite.sprite_frames, ar.sprite.animation, 6))
	ar.take_damage(1.0, player)
	await _espera(0.2)
	_check("aranha: apanhar solta o fio e o casulo", not ar.get_children().any(func(n): return n is EspecialBicho.Fio and not n.is_queued_for_deletion())
		and not world.get_children().any(func(n): return n is Perigo) and not ar.is_attacking)
	# quem sai da frente não é pego
	_limpa()
	player.global_position = CLAREIRA
	await _espera(0.2)
	var j := _solta("javali", Vector2(-110, 0))
	var bateu := [0]
	player.take_damage_filter = func(_d): bateu[0] += 1; return false
	await get_tree().physics_frame
	EspecialBicho.usa(j, player)
	await _espera(0.9)
	player.global_position += Vector2(0, 60)
	await _espera(1.6)
	_check("javali: dá para sair da frente da investida", bateu[0] == 0 and j.global_position.x > CLAREIRA.x + 20.0, [bateu[0], j.global_position - CLAREIRA])
	# parede: fica tonto
	_limpa()
	var muro := StaticBody2D.new()
	var cs := CollisionShape2D.new()
	cs.shape = RectangleShape2D.new()
	cs.shape.size = Vector2(16, 90)
	muro.add_child(cs)
	muro.position = CLAREIRA + Vector2(60, 0)
	world.add_child(muro)
	player.global_position = CLAREIRA
	j = _solta("javali", Vector2(-60, 0))
	await get_tree().physics_frame
	EspecialBicho.usa(j, player)
	await _espera(0.9)
	player.global_position += Vector2(0, 70)
	var tonto := false
	for i in 120:
		await get_tree().physics_frame
		tonto = tonto or j.estados.tem("atordoa")
	_check("javali: bate na parede e fica tonto", tonto, j.global_position - CLAREIRA)
	muro.free()
	# apanhar no preparo corta
	_limpa()
	player.global_position = CLAREIRA
	var u := _solta("urso", Vector2(-70, 0))
	await get_tree().physics_frame
	EspecialBicho.usa(u, player)
	await _espera(0.3)
	u.take_damage(1.0, player)
	await _espera(1.2)
	_check("urso: apanhar no preparo corta o especial", not world.get_children().any(func(n): return n is Perigo) and not u.is_attacking)
	player.take_damage_filter = func(_d): return false
	_limpa()

# ─── Quem some no meio ───────────────────────────────────────────────────────

# Todo erro do motor ou de script que sair enquanto a parte roda
class Erros extends Logger:
	var lista := []
	func _log_error(_f: String, file: String, line: int, code: String, why: String, _n: bool, tipo: int, _b: Array) -> void:
		if tipo != ERROR_TYPE_WARNING:
			lista.append("%s:%d %s" % [file.get_file(), line, why if why != "" else code])

# Um morador para ser o alvo (ou o guarda), sem rotina
func _morador(onde: Vector2, povo := "") -> VillagerNpc:
	var mgr: NpcManager = world.npc_manager
	var d: NpcDef = mgr.living("sangue").filter(func(x): return not mgr.npcs.has(x.id) and (povo == "" or x.species == povo))[0]
	return mgr.force_spawn(d, onde)

func _tira(n: Node) -> void:
	if n is VillagerNpc:
		world.npc_manager.npcs.erase(n.def.id)
	n.free()

# Todas as criaturas com especial de uma vez; some `quem` (alvo ou bicho) `depois` s do quadro que solta
# a forma (negativo: ainda no preparo). "isca": o alvo é o pano do velado, parado ali até o fim
func _rodada(quem: String, depois: float) -> Array:
	_limpa()
	var casos := []
	var i := 0
	for t in EnemyConfig.ENEMIES:
		var e: Dictionary = EnemyConfig.for_type(t).get("especial", {})
		if e.is_empty():
			continue
		var onde := CLAREIRA + Vector2((i % 4) * 170, (i / 4) * 120)
		i += 1
		var alvo: Node2D = _morador(onde)
		if quem == "isca":
			var dono := alvo
			alvo = EspecialIsca.deixa(dono, 99.0)
			_tira(dono)
		var b := _solta(t, onde - player.global_position - Vector2(clampf(70.0, float(e.de), float(e.ate) - 14.0), 0))
		b.target = alvo
		casos.append({"t": t, "b": b, "alvo": alvo, "solto": false})
	await get_tree().physics_frame
	for c in casos:
		EspecialBicho.usa(c.b, c.alvo)
		var s: AnimatedSprite2D = c.b.sprite
		var e: Dictionary = c.b.cfg.especial
		var acerta := SpriteLibrary.time_until(s.sprite_frames, s.animation, int(e.quadro)) if e.has("quadro") else SpriteLibrary.hit_time(s.sprite_frames, s.animation)
		c.quando = acerta * 0.5 if depois < 0.0 else acerta + depois
	var foi := 0.0
	while foi < 7.0 and casos.any(func(c): return not c.solto):
		for c in casos:
			if quem in ["alvo", "bicho"] and not c.has("sumiu") and foi >= c.quando:
				c.sumiu = true
				if quem == "alvo":
					_tira(c.alvo)
				else:
					c.b.free()
					c.solto = true
			if not c.solto and not c.b.is_attacking:
				c.solto = true
		await get_tree().physics_frame
		foi += 1.0 / 60.0
	await _espera(1.5)       # o que ficou voando, grudado ou no chão
	var presos := casos.filter(func(c): return not c.solto).map(func(c): return c.t)
	for c in casos:
		if is_instance_valid(c.alvo):
			_tira(c.alvo)
	_limpa()
	return presos

func _somem() -> void:
	var erros := Erros.new()
	OS.add_logger(erros)
	var mgr: NpcManager = world.npc_manager
	player.global_position = CLAREIRA + Vector2(250, 420)
	world.streamer.update_now()
	mgr.process_mode = Node.PROCESS_MODE_DISABLED
	await _espera(0.3)
	for r in [["alvo", -1.0], ["alvo", 0.03], ["alvo", 0.35], ["bicho", -1.0], ["bicho", 0.03], ["bicho", 0.35], ["isca", 0.0]]:
		var antes := erros.lista.size()
		var presos: Array = await _rodada(r[0], r[1])
		var quando: String = "com o alvo sendo a isca" if r[0] == "isca" else "%s some %s" % [r[0], "no preparo" if r[1] < 0.0 else "%.2f s dentro da forma" % r[1]]
		_check("especial: %s, sem erro e a criatura volta a agir" % quando, presos.is_empty() and erros.lista.size() == antes, [presos, erros.lista.slice(antes, antes + 4)])
	await _somem_moradores(erros)
	OS.remove_logger(erros)
	mgr.process_mode = Node.PROCESS_MODE_INHERIT
	player.global_position = CLAREIRA
	world.streamer.update_now()

# O mesmo do lado dos moradores: o guarda no meio do especial, o golpe dele no ar
func _somem_moradores(erros: Erros) -> void:
	var mgr: NpcManager = world.npc_manager
	var povo: String = mgr.living("sangue").map(func(x): return x.species).filter(func(s): return not Especial.de(s).is_empty())[0]
	for s in [0.05, 0.7]:
		var antes := erros.lista.size()
		var g := _morador(CLAREIRA, povo)
		var alvo := _solta("sapo", CLAREIRA + Vector2(30, 0) - player.global_position)      # guarda briga com criatura
		alvo.set_physics_process(false)
		g.fight_target = alvo
		EspecialNpc.usa(g, alvo)
		await _espera(s)
		_tira(g)
		await _espera(2.0)
		_check("guarda some %.2f s depois de começar o especial" % s, erros.lista.size() == antes, erros.lista.slice(antes, antes + 4))
		alvo.free()
	var antes := erros.lista.size()
	var g := _morador(CLAREIRA)
	var com_tiro: Dictionary = Especial.dados().povos.values().filter(func(e): return e.has("tiro"))[0]
	EspecialTiro.solta(g, com_tiro, Vector2.RIGHT, 5.0, 14.0)
	await get_tree().physics_frame
	_tira(g)
	await _espera(1.0)
	_check("quem atirou some com o golpe no ar", erros.lista.size() == antes, erros.lista.slice(antes, antes + 4))

# ─── Animais ─────────────────────────────────────────────────────────────────

func _animais() -> void:
	_limpa()
	player.global_position = CLAREIRA
	await _espera(0.2)
	var j := _solta("javali_comum", Vector2(90, 0))
	_check("javali comum: gente longe não importa, perto foge, colado ataca", Instinto.reacao(j, player) == "foge")
	_check("animal quieto não assusta ninguém", not j.ameaca())
	await _espera(2.5)
	_check("javali comum: fugiu", j.global_position.distance_to(player.global_position) > 130.0 and j.target == null, j.global_position.distance_to(player.global_position))
	var u := _solta("urso_comum", Vector2(-110, 0))
	await _espera(1.0)
	_check("urso comum: avisa e encara, sem atacar", Instinto.reacao(u, player) == "avisa" and u.target == null and u.direction.x > 0.5 and u.velocity == Vector2.ZERO, [u.direction, u.velocity])
	u.take_damage(1.0, player)
	await _espera(1.0)
	_check("urso comum: apanhou, ataca", u.target == player and u.ameaca())
	u.health = u.max_health * 0.2
	var perto := u.global_position.distance_to(player.global_position)
	await _espera(1.5)
	_check("urso comum: ferido, foge", u.target == null and u.global_position.distance_to(player.global_position) > perto + 40.0, [perto, u.global_position.distance_to(player.global_position)])
	_limpa()
	for x in [["jacare_comum", 110.0, 40.0]]:
		player.global_position = CLAREIRA
		await _espera(0.2)
		var a := _solta(x[0], Vector2(-x[1], 0))
		await _espera(1.0)
		_check("%s: avisa e encara antes de atacar" % x[0], Instinto.reacao(a, player) == "avisa" and a.target == null and a.velocity == Vector2.ZERO and a.direction.x > 0.5, [a.direction, a.velocity])
		a.global_position = player.global_position - Vector2(x[2] - 4.0, 0)
		await _espera(0.8)
		_check("%s: chegou perto demais, ataca" % x[0], a.target == player and a.ameaca())
		_limpa()
	player.global_position = CLAREIRA
	await _espera(0.2)
	var foge := _solta("caranguejo_comum", Vector2(-50, 0))
	_check("caranguejo comum: foge de gente", Instinto.reacao(foge, player) == "foge")
	foge.global_position = player.global_position - Vector2(14, 0)
	_check("caranguejo comum: pisou nele, belisca", Instinto.reacao(foge, player) == "ataca")
	_limpa()
	# o caranguejo anda de lado: vira pela diagonal ao sair
	player.global_position = CLAREIRA
	var c := _solta("caranguejo", Vector2(150, 0))
	c.set_physics_process(false)
	var vistas := []
	c.direction = Vector2.LEFT
	for i in 20:
		c._mostra("idle" if i < 2 else "walk")
		if vistas.is_empty() or vistas[-1] != String(c.sprite.animation):
			vistas.append(String(c.sprite.animation))
		await get_tree().physics_frame
	_check("caranguejo: vira pela diagonal antes de andar de lado", vistas == ["idle_left", "idle_down_left", "walk_left"], vistas)
	_limpa()

# ─── Bandos ──────────────────────────────────────────────────────────────────

func _bando(tipo: String, onde: Vector2, n: int) -> Bando:
	var b := Bando.new(EnemyConfig.for_type(tipo))
	for i in n:
		var e := EnemyConfig.nova(tipo)
		b.entra(e)
		world.enemy_spawner._poe(e, onde + Vector2.from_angle(i * 2.4) * 9.0 * sqrt(i) * (1.0 + e.scale.x * EnemyConfig.for_type(tipo).footprint.x / 24.0))
	return b

# Deixa o jogo andar s segundos, depressa
func _anda(s: float, vezes := 6.0) -> void:
	Engine.time_scale = vezes
	Engine.max_physics_steps_per_frame = 40
	await get_tree().create_timer(s).timeout
	Engine.time_scale = 1.0
	Engine.max_physics_steps_per_frame = 8

func _largura(b: Bando) -> float:
	var l := b.vivos()
	return l.reduce(func(m, e): return maxf(m, e.global_position.distance_to(b._centro(l))), 0.0)

func _longe_do_jogador(px := 420.0) -> void:
	_limpa()
	world.npc_manager.process_mode = Node.PROCESS_MODE_DISABLED
	player.global_position = CLAREIRA + Vector2(0, px)
	world.streamer.update_now()
	await _espera(0.3)

func _bandos() -> void:
	for x in [["ovelha", 7], ["vaca", 4], ["porco", 3], ["galinha", 5], ["cabra", 4], ["veado", 4], ["coelho", 3], ["javali_comum", 3], ["wolf", 4]]:
		await _longe_do_jogador()
		var b := _bando(x[0], CLAREIRA, x[1])
		b._fome = 9999.0
		var antes: Array = b.vivos().map(func(e): return e.global_position)
		var andou := 0.0
		var pior := 0.0
		var juntos := 0
		var ruins := []
		for i in 16:
			await _anda(4.0)
			var l := b.vivos()
			pior = maxf(pior, _largura(b))
			for k in l.size():
				andou = maxf(andou, l[k].global_position.distance_to(antes[k]))
				if not range(8).any(func(i): return world.is_walkable(l[k].global_position + Vector2.from_angle(i * TAU / 8.0) * 7.0)):      # em cima de tronco, casa ou água, e não só encostado
					ruins.append(l[k].global_position)
				for j in k:
					juntos += int(l[k].global_position.distance_to(l[j].global_position) < 5.0)
		_check("%s: um minuto depois o bando está junto, mudou de lugar e ninguém se empilhou" % x[0], b.vivos().size() == x[1] and pior < b._raio() + 130.0 and _largura(b) < b._raio() + 90.0 and andou > 25.0 and juntos == 0 and ruins.is_empty(),
			["mais espalhado", int(pior), "fim", int(_largura(b)), "andou", int(andou), "empilhados", juntos, ruins.slice(0, 2)])
	await _patos()
	world.npc_manager.process_mode = Node.PROCESS_MODE_INHERIT
	_limpa()

# Pato: na margem e na água rasa, nunca na funda
func _patos() -> void:
	_limpa()
	var sp: Node = world.enemy_spawner
	var c := EnemyConfig.for_type("pato")
	for r in _beiras():
		var p := Vector2(r.at[0], r.at[1])
		player.global_position = p + Vector2(0, 260)
		world.streamer.update_now()
		await _espera(0.2)
		if not sp.serve(c, p):
			continue
		var b: Bando = sp.nasce_bando("pato", p, 4)
		if b == null or b.bichos.size() < 4:
			_limpa()
			continue
		var fora := []
		var nadou := false
		var desenho := true
		for i in 60:
			await _anda(1.0)
			for e in b.vivos():
				var d: float = world.streamer.water_depth(e.global_position)
				if d < Water.DEEP or d > 4.0:
					fora.append(d)
				if e.na_agua():
					nadou = true
					desenho = desenho and (String(e.sprite.animation).get_slice("_", 0) in ["boia", "nada"] or e.is_noc)
		_check("pato: nada na água rasa, com o desenho de nadar, e não vai para a funda", fora.is_empty() and nadou and desenho and _largura(b) < 130.0, [fora.slice(0, 3), nadou, desenho, int(_largura(b))])
		_limpa()
		return
	_check("pato: achou margem para o teste", false)

# ─── Quem foge de quem ───────────────────────────────────────────────────────

const TEME := {"galinha": ["wolf"], "porco": ["wolf", "urso_comum"], "ovelha": ["wolf"], "vaca": ["wolf", "urso_comum"], "cabra": ["wolf"],
	"pato": ["jacare_comum", "wolf"], "coelho": ["wolf", "urso_comum", "jacare_comum", "javali_comum"], "veado": ["wolf", "urso_comum", "jacare_comum"],
	"javali_comum": ["urso_comum"], "urso_comum": [], "jacare_comum": [], "caranguejo_comum": ["wolf", "urso_comum", "jacare_comum", "javali_comum"], "wolf": ["urso_comum"]}

func _medos() -> void:
	await _longe_do_jogador()
	var errados := []
	for a in TEME:
		var b := _bando(a, CLAREIRA, 3)
		for o in ["wolf", "urso_comum", "jacare_comum", "javali_comum", "sapo", "goblin"]:
			if o == a:
				continue
			var p: Enemy = world.enemy_spawner.spawn_at(o, CLAREIRA + Vector2(30, 0))
			p.set_physics_process(false)
			var e: Enemy = b.bichos[0]
			e.global_position = CLAREIRA
			p.global_position = CLAREIRA + Vector2(40, 0)
			var deve: bool = o in TEME[a] or o in ["sapo", "goblin"]
			if (Instinto.reacao(e, p) == "foge") != deve:
				errados.append([a, o, Instinto.reacao(e, p)])
			p.free()
		for e in b.bichos.duplicate():
			e.free()
	_check("cada par da tabela: foge de quem deve, e só dele", errados.is_empty(), errados)
	var so := _bando("javali_comum", CLAREIRA, 1)
	var lobo: Enemy = world.enemy_spawner.spawn_at("wolf", CLAREIRA + Vector2(40, 0))
	_check("javali sozinho foge do lobo", Instinto.reacao(so.bichos[0], lobo) == "foge")
	_check("lobo sozinho evita gente; na matilha, encara", Instinto.temperamento(lobo).has("encurralado") and not Instinto.temperamento(_bando("wolf", CLAREIRA + Vector2(0, 90), 3).bichos[0]).has("encurralado"))
	world.npc_manager.process_mode = Node.PROCESS_MODE_INHERIT
	_limpa()

func _fugas() -> void:
	for x in [["ovelha", 6, "wolf"], ["vaca", 4, "urso_comum"], ["veado", 4, "jacare_comum"], ["cabra", 4, "wolf"], ["coelho", 3, "wolf"], ["galinha", 5, "wolf"], ["porco", 3, "sapo"]]:
		await _longe_do_jogador()
		var b := _bando(x[0], CLAREIRA, x[1])
		await _espera(0.3)
		var p: Enemy = world.enemy_spawner.spawn_at(x[2], CLAREIRA + Vector2(-85, 0))
		p.set_physics_process(false)
		p.global_position = b._centro(b.vivos()) + Vector2(-85, 0)
		var antes: Array = b.vivos().map(func(e): return e.global_position)
		var parou := false
		for i in 50:
			await _espera(0.1)
			if b.estado == Bando.FOGE:
				break
		_check("%s: um vê o %s e o bando inteiro foge" % [x[0], x[2]], b.estado == Bando.FOGE)
		var ruins := []
		for i in 24:
			await _espera(0.25)
			for e in b.vivos():
				if not Bando.pisa(e, e.global_position):
					ruins.append(e.global_position)
			parou = parou or b.estado in [Bando.RESPIRA, Bando.PASTA]
		var l := b.vivos()
		var perto: float = l.reduce(func(m, e): return minf(m, e.global_position.distance_to(p.global_position)), INF)
		var passos: Array = range(l.size()).map(func(k): return l[k].global_position - antes[k])
		var media: Vector2 = passos.reduce(func(s, v): return s + v, Vector2.ZERO).normalized()
		var espalha: bool = b.cfg.foge.get("jeito", "") == "espalha"
		_check("%s: todos longe, no mesmo rumo, sem atravessar nada, e depois param" % x[0], perto > 125.0 and (espalha or passos.all(func(v): return v.normalized().dot(media) > 0.4)) and ruins.is_empty() and parou,
			["mais perto", int(perto), "parou", parou, ruins.slice(0, 2), b.estado])
	await _canto()
	await _na_mata()
	world.npc_manager.process_mode = Node.PROCESS_MODE_INHERIT
	_limpa()

# Encostado na cerca da roça e o lobo vindo pelo lado livre: sai pela volta ou enfrenta, não treme no lugar
func _canto() -> void:
	var r: Array = GameData.world_manifest().villages.brisa.farm.rect
	for x in [["ovelha", 4], ["cabra", 3]]:
		_limpa()
		var cerca := Vector2(r[0] + r[2] / 2.0, r[1] - 14.0)
		player.global_position = cerca + Vector2(0, -330)
		world.streamer.update_now()
		await _espera(1.0)
		_limpa()
		var b := _bando(x[0], cerca, x[1])
		var lobos := _bando("wolf", cerca + Vector2(0, -90), 3)
		lobos._fome = 9999.0
		var antes: Array = b.vivos().map(func(e): return e.global_position)
		var parados := 0
		for i in 40:
			await _espera(0.1)
			for w in lobos.vivos():
				w.global_position = w.global_position.move_toward(b._centro(b.vivos()), 3.0) if i < 20 else w.global_position
			if i > 14 and b.estado == Bando.FOGE:
				parados += b.vivos().filter(func(e): return e.velocity.length() < 5.0 and e.target == null and not e.is_noc and not e.is_attacking).size()
		var l := b.vivos()
		var presos := range(l.size()).filter(func(k): return l[k].global_position.distance_to(antes[k]) < 45.0 and l[k].target == null)
		_check("%s contra a cerca: ninguém fica preso nem tremendo" % x[0], presos.is_empty() and l.all(func(e): return Bando.pisa(e, e.global_position)), [presos, parados, range(l.size()).map(func(k): return int(l[k].global_position.distance_to(antes[k])))])

const PENINSULA := Vector2(43470, 29225)      # terra estreita entre dois braços de rio

# Fugindo entre árvores e na ponta de uma península: ninguém corre sem sair do lugar
func _na_mata() -> void:
	var presos := []
	var semlugar := []
	var vezes := 0
	for r in [{"at": PENINSULA}] + GameData.world_manifest().regions.filter(func(x): return x.biome == "forest"):
		for i in 12:
			var p: Vector2 = Vector2(r.at[0], r.at[1]) + Vector2.from_angle(i * 2.4) * (300.0 + 220.0 * i) if r.has("biome") else PENINSULA + Vector2(i * 9, 0)
			if vezes >= 14 or i > 2 and not r.has("biome"):
				break
			_limpa()
			player.global_position = p + Vector2(0, 430)
			world.streamer.update_now()
			await _espera(0.6)
			_limpa()
			var b: Bando = world.enemy_spawner.nasce_bando("veado", p, 4)
			if b == null or b.vivos().size() < 3:
				semlugar.append([p.round(), world.biome_at(p), world.is_walkable(p), world.enemy_spawner.is_safe(p)])
				continue
			vezes += 1
			b._fome = 999.0
			var lobo: Enemy = world.enemy_spawner.spawn_at("wolf", p + Vector2(-70 if r.has("biome") else 70, 0))
			lobo.bando._fome = 9999.0
			var de := {}
			for k in 50:
				await _espera(0.1)
				if is_instance_valid(lobo) and k < 30:
					lobo.global_position = lobo.global_position.move_toward(b._centro(b.vivos()), 6.0)
				for e in b.vivos():
					var d: Array = de.get_or_add(e, [e.global_position, 0])
					if e.global_position.distance_to(d[0]) > 14.0 or not String(e.sprite.animation).begins_with("run"):
						de[e] = [e.global_position, 0]
					else:
						d[1] += 1
						if d[1] == 22:
							presos.append([e.global_position.round(), b.estado, e == b.guia, e.fuga, b.fuga])
	_check("na mata e na beira do rio: ninguém corre sem sair do lugar por mais de 2 s", presos.is_empty() and vezes >= 6, [vezes, presos, semlugar.slice(0, 6)])
	_limpa()

# ─── Predador ────────────────────────────────────────────────────────────────

func _no_chao() -> int:
	return world.get_children().filter(func(n): return n.get("item_id") != null).size()

func _cacadas() -> void:
	await _longe_do_jogador()
	Bando._cacas.clear()
	var no_chao := _no_chao()
	var k := [PlayerLog.count("kill"), PlayerLog.count("cacou"), GameData.world_log.size()]
	var presas := _bando("ovelha", CLAREIRA, 5)
	var lobos := _bando("wolf", CLAREIRA + Vector2(-210, 0), 4)
	lobos._fome = 0.0
	var viu := {}
	for i in 360:
		await _espera(0.1)
		viu[lobos.estado] = true
		if viu.has(Bando.COME) and lobos.estado == Bando.PASTA:
			break
	_check("matilha: espreita, corre atrás, pega uma e come", viu.has(Bando.ESPREITA) and viu.has(Bando.PERSEGUE) and viu.has(Bando.COME) and presas.vivos().size() == 4, [viu.keys(), presas.vivos().size()])
	_check("depois de comer fica calma", lobos._fome > 200.0 and lobos.vivos().all(func(e): return e.target == null), lobos._fome)
	await _espera(1.5)
	_check("não conta para o jogador, não larga item, não vira notícia", k == [PlayerLog.count("kill"), PlayerLog.count("cacou"), GameData.world_log.size()] and _no_chao() == no_chao)
	# enxotada no meio da refeição: a carcaça fica
	await _longe_do_jogador()
	presas = _bando("ovelha", CLAREIRA, 3)
	lobos = _bando("wolf", CLAREIRA + Vector2(-60, 0), 3)
	presas.bichos[0].take_damage(999.0, lobos.bichos[0])
	await _espera(2.0)
	_check("a matilha come a caça", lobos.estado == Bando.COME and is_instance_valid(lobos.comida))
	lobos._larga()
	await _espera(1.0)
	_check("largou a caça: sobra o que o bicho tem", _no_chao() > no_chao)
	# presa, caçador e guia que somem no meio
	var erros := Erros.new()
	OS.add_logger(erros)
	for caso in ["presa", "caçador", "guia", "comida", "dono da caça"]:
		await _longe_do_jogador()
		Bando._cacas.clear()
		presas = _bando("ovelha", CLAREIRA, 3)
		lobos = _bando("wolf", CLAREIRA + Vector2(-110, 0), 3)
		lobos._fome = 0.0
		var esperado := Bando.COME if caso in ["comida", "dono da caça"] else Bando.PERSEGUE
		for i in 200:
			await _espera(0.05)
			if lobos.estado == esperado:
				break
		await _espera(0.2)
		match caso:
			"presa": if is_instance_valid(lobos.presa): lobos.presa.free()
			"caçador": lobos.bichos[1].free()
			"guia":
				presas.guia.free()
				lobos.guia.free()
			"comida": if is_instance_valid(lobos.comida): lobos.comida.free()
			"dono da caça":
				for e in lobos.bichos.duplicate():
					e.free()
		await _espera(2.0)
	_check("presa, predador ou guia some no meio: sem erro", erros.lista.is_empty(), erros.lista.slice(0, 4))
	OS.remove_logger(erros)
	await _dez_minutos()
	world.npc_manager.process_mode = Node.PROCESS_MODE_INHERIT
	_limpa()

func _dez_minutos() -> void:
	await _longe_do_jogador()
	Bando._cacas.clear()
	var rebanhos := [_bando("ovelha", CLAREIRA + Vector2(120, 0), 8), _bando("veado", CLAREIRA + Vector2(0, -160), 5), _bando("coelho", CLAREIRA + Vector2(-120, 80), 3)]
	var lobos := _bando("wolf", CLAREIRA + Vector2(-230, -60), 5)
	var urso := _bando("urso_comum", CLAREIRA + Vector2(200, 200), 1)
	lobos._fome = 0.0
	urso._fome = 0.0
	await _anda(600.0, 12.0)
	var vivos: int = rebanhos.reduce(func(s, b): return s + b.vivos().size(), 0)
	_check("dez minutos com matilha e urso soltos: a área não esvazia", vivos >= 11 and rebanhos.all(func(b): return not b.vivos().is_empty()), [vivos, "de 16"])

# ─── Fazenda ─────────────────────────────────────────────────────────────────

func _fazendas() -> void:
	var sp: Node = world.enemy_spawner
	var mgr: NpcManager = world.npc_manager
	mgr.process_mode = Node.PROCESS_MODE_DISABLED
	var ruins := []
	var n := 0
	var data: WorldData = world.streamer.data
	for v in EnemyConfig.fazendas():
		_limpa()
		player.global_position = Vector2(EnemyConfig.fazendas()[v][0].em[0], EnemyConfig.fazendas()[v][0].em[1])
		world.streamer.update_now()
		sp._fazendas(true)      # salto de teste = tela nova (à vista, o pasto não enche)
		await get_tree().process_frame
		await get_tree().process_frame
		for i in EnemyConfig.fazendas()[v].size():
			var f: Dictionary = EnemyConfig.fazendas()[v][i]
			var b: Bando = sp._de_fazenda.get("%s:%d" % [v, i])
			n += 1
			if b == null or b.vivos().size() < int(f.n[0]) or mgr.def_of(f.dono) == null or mgr.def_of(f.dono).role != "farmer" \
					or b.vivos().any(func(e): return not Bando.pisa(e, e.global_position) or e.global_position.distance_to(Vector2(f.em[0], f.em[1])) > float(f.raio) + 30.0):
				ruins.append([v, f.tipo, b.vivos().size() if b else -1])
	_check("toda vila com roça tem os seus bichos no pasto, com dono", ruins.is_empty() and n >= 45, [n, ruins])
	_limpa()
	sp._de_fazenda.clear()
	world.day_night.freeze_hour = 12.0
	world.day_night.set_hour(12.0)
	var f: Dictionary = EnemyConfig.fazendas().brisa[0]
	var em := Vector2(f.em[0], f.em[1])
	player.global_position = em + Vector2(0, -350)
	world.streamer.update_now()
	await _espera(0.5)
	sp._fazendas(true)
	var b: Bando = sp._de_fazenda["brisa:0"]
	var cheio := b.vivos().size()
	var p: Enemy = sp.spawn_at("urso", b._centro(b.vivos()) + Vector2(-50, 0))
	p.set_physics_process(false)
	await _espera(3.0)
	var longe: float = b._centro(b.vivos()).distance_to(em)
	p.free()
	await _anda(40.0)
	_check("assustados, saem; depois voltam ao pasto", longe > 60.0 and b.vivos().all(func(e): return e.global_position.distance_to(em) < float(f.raio) + 40.0), [int(longe), b.vivos().map(func(e): return int(e.global_position.distance_to(em)))])
	world.day_night.freeze_hour = 22.0
	world.day_night.set_hour(22.0)
	await _anda(50.0)
	_check("de noite se recolhem", b.vivos().all(func(e): return e.global_position.distance_to(Vector2(f.abrigo[0], f.abrigo[1])) < 60.0 and e._faz == ""), b.vivos().map(func(e): return int(e.global_position.distance_to(Vector2(f.abrigo[0], f.abrigo[1])))))
	world.day_night.freeze_hour = 12.0
	world.day_night.set_hour(12.0)
	await _anda(20.0)
	await _roubo(b, f, cheio)
	mgr.process_mode = Node.PROCESS_MODE_INHERIT
	GameData.fazendas.clear()
	_limpa()

func _roubo(b: Bando, f: Dictionary, cheio: int) -> void:
	var sp: Node = world.enemy_spawner
	var mgr: NpcManager = world.npc_manager
	mgr._despawn_all()
	var log0 := GameData.world_log.size()
	var caca := PlayerLog.count("cacou")
	b.vivos()[0].take_damage(999.0, player)
	await _espera(0.2)
	var ev: Dictionary = GameData.world_log[-1]
	_check("matar bicho de fazenda sem ninguém ver: o dono só dá falta", GameData.world_log.size() == log0 + 1 and ev.type == "crime_unseen" and ev.data.npc == f.dono and ev.w == [f.dono] and PlayerLog.count("cacou") == caca, ev)
	var alvo: Enemy = b.vivos()[0]
	alvo.set_physics_process(false)
	var rep := NpcManager.rep_of("brisa")
	var d: NpcDef = mgr.def_of(f.dono)
	var n := mgr.force_spawn(d, alvo.global_position + Vector2(40, 0))
	n.direction = "left"
	await _espera(0.2)
	alvo.take_damage(999.0, player)
	await _espera(0.2)
	ev = GameData.world_log.filter(func(x): return x.type == "theft")[-1] if GameData.world_log.any(func(x): return x.type == "theft") else {}
	_check("o dono viu: é roubo contra ele", ev.get("data", {}).get("npc", "") == f.dono and ev.data.caught and ev.data.enemy == f.tipo and not mgr.crimes.is_empty() or NpcManager.rep_of("brisa") < rep, [ev, mgr.crimes.size()])
	log0 = GameData.world_log.size()
	var lobo: Enemy = sp.spawn_at("wolf", b.vivos()[0].global_position + Vector2(-20, 0))
	b.vivos()[0].take_damage(999.0, lobo)
	await _espera(0.2)
	ev = GameData.world_log[-1]
	_check("o lobo levou uma: só o dono sabe, e comenta", GameData.world_log.size() == log0 + 1 and ev.type == "perdeu_bicho" and ev.w == [f.dono] and n.bubble.showing() and PlayerLog.recent(1)[0].t != "perdeu_bicho", ev)
	_check("morto fica morto: o pasto volta com três a menos", sp.quantos("brisa:0", f) == cheio - 3, [sp.quantos("brisa:0", f), cheio])
	var guardado: Dictionary = JSON.parse_string(JSON.stringify(GameData.to_dict()))
	_check("vai no save", int(guardado.fazendas["brisa:0"].n) == 3)
	n.free()
	mgr.npcs.erase(d.id)
	mgr.crimes.clear()

# ─── Caça ────────────────────────────────────────────────────────────────────

func _cacou() -> Array:
	return GameData.world_log.filter(func(ev): return ev.type == "cacou")

func _mata(p: Vector2) -> void:
	var j: Enemy = world.enemy_spawner.spawn_at("javali_comum", p)
	j.take_damage(9999.0, player)
	await _espera(0.1)

func _caca() -> void:
	_limpa()
	player.species = "dude"
	GameData.player_species = "dude"
	player.global_position = CLAREIRA
	await _espera(0.2)
	var n0 := PlayerLog.count("cacou")
	var mortes := PlayerLog.count("kill")      # as partes de antes já mataram monstro
	await _mata(CLAREIRA + Vector2(30, 0))
	_check("caçar longe dali: só o diário", PlayerLog.count("cacou") == n0 + 1 and _cacou().is_empty() and PlayerLog.recent(1, "cacou")[0].d.enemy == "javali_comum" and PlayerLog.recent(1, "cacou")[0].d.has("nivel"))
	_check("caçar não é matar monstro", PlayerLog.count("kill") == mortes, [mortes, PlayerLog.count("kill")])
	var mgr: NpcManager = world.npc_manager
	var c: Array = GameData.world_manifest().villages.sangue.center
	var onde: Vector2 = mgr.villages.sangue.center + Vector2(0, 60)
	_check("terra ferana é por raio", EnemyConfig.terra_de_caca(Vector2(c[0], c[1]) + Vector2(3000, 0)) == "ferano" and EnemyConfig.terra_de_caca(Vector2(c[0], c[1]) + Vector2(3400, 0)) == "")
	player.global_position = onde
	world.streamer.update_now()
	await _espera(0.3)
	mgr._despawn_all()
	mgr.process_mode = Node.PROCESS_MODE_DISABLED
	await _mata(onde + Vector2(20, 0))
	_check("caçar em terra ferana sem ninguém ver: ninguém sabe", _cacou().size() == 1 and _cacou()[0].w.is_empty())
	var d: NpcDef = mgr.living("sangue").filter(func(x): return x.species == "ferano" and x.role == "villager")[0]
	var n := mgr.force_spawn(d, onde + Vector2(50, 0))
	n.direction = "left"
	await _espera(0.2)
	var antes := n.state.relation_to_player
	await _mata(onde + Vector2(20, 0))
	_check("ferano vê: avisa em balão, de passagem, e nada muda ainda", _cacou()[-1].w == [d.id] and n.bubble.showing() and n.state.relation_to_player == antes, [_cacou()[-1].w, n.state.relation_to_player - antes])
	n.state.flags.reacoes = {}
	await _mata(onde + Vector2(20, 0))
	_check("repetiu: a confiança cai um pouco, sem briga", n.state.relation_to_player == antes - 3 and n.fight_target == null and GameData.world_log.any(func(ev): return ev.type == "ofendeu" and ev.data.povo == "ferano"), n.state.relation_to_player - antes)
	n.state.flags.reacoes = {}
	await _mata(onde + Vector2(20, 0))
	_check("e de novo, aos poucos", n.state.relation_to_player == antes - 6)
	GameData.player_species = "ferano"
	n.state.flags.reacoes = {}
	await _mata(onde + Vector2(20, 0))
	_check("jogador ferano pode caçar", n.state.relation_to_player == antes - 6)
	GameData.player_species = "dude"
	n.state.flags.reacoes = {}
	var s: Enemy = world.enemy_spawner.spawn_at("escorpiao", onde + Vector2(20, 0))
	var k := _cacou().size()
	s.take_damage(9999.0, player)
	await _espera(0.1)
	_check("criatura do Fluxo não é caça", _cacou().size() == k and n.state.relation_to_player == antes - 6)
	_check("diário conta em palavras", PlayerLog.describe({"t": "cacou", "d": {"enemy": "javali_comum"}}) == "Caçou javali")
	n.free()
	mgr.npcs.erase(d.id)
	mgr.process_mode = Node.PROCESS_MODE_INHERIT
	_limpa()

# ─── Estados no jogador ──────────────────────────────────────────────────────

# O especial de um guarda deixa no jogador o mesmo estado que deixaria numa criatura, e passa
func _guarda_no_jogador() -> void:
	var mgr: NpcManager = world.npc_manager
	var n := mgr.force_spawn(mgr.living("sangue").filter(func(x): return not mgr.npcs.has(x.id))[0], player.global_position + Vector2(-30, 0))
	mgr.process_mode = Node.PROCESS_MODE_DISABLED
	var ruins := []
	var visto := {}
	for povo in Especial.dados().povos:
		var e: Dictionary = Especial.de(povo)
		if not e.has("estado"):
			continue
		var tipo := str(e.estado.tipo)
		player.health = player.max_health
		Especial.acerta(n, player, e, 5.0)
		await _espera(0.12)
		if not player.estados.tem(tipo) or player.health >= player.max_health or player.is_dead or (player.estados.parado() and player.velocity != Vector2.ZERO):
			ruins.append([povo, tipo, player.estados.ativos.keys(), player.health])
		visto[tipo] = true
		player.resume_after_justice()
		await _espera(0.05)
		if not player.estados.ativos.is_empty() or player.sprite.self_modulate != Color.WHITE or player.sprite.flip_h or not String(player.sprite.animation).begins_with("idle"):
			ruins.append([povo, "não limpou", player.sprite.animation])
	_check("especial de guarda: o estado pega no jogador, e some quando o guarda o solta", ruins.is_empty() and visto.size() > 5, [ruins, visto.keys()])
	n.free()
	mgr.npcs.clear()
	mgr.process_mode = Node.PROCESS_MODE_INHERIT
	player.health = player.max_health

func _jogador() -> void:
	_limpa()
	player.global_position = CLAREIRA
	await _espera(0.3)
	var b := _solta("sapo", Vector2(-200, 0))   # atrás: o jogador anda para a direita
	b.set_physics_process(false)
	player.take_damage_filter = Callable()
	player.health = player.max_health
	player.estados.poe("queima", 1.4, b, 10.0)
	await _espera(1.6)
	_check("queima tira vida aos poucos e acaba", player.health < player.max_health and player.health > player.max_health - 6.0 * b.peso_no_jogador() and not player.estados.tem("queima"), player.max_health - player.health)
	Input.action_press("move_right")
	await _espera(0.3)
	var solto := player.velocity.x
	player.estados.poe("lento", 1.0, b)
	await _espera(0.1)
	_check("lento: anda pela metade", is_equal_approx(player.velocity.x, solto * 0.5), [solto, player.velocity.x])
	player.estados.limpa()
	player.estados.poe("prende", 0.5, b)
	await _espera(0.1)
	_check("preso: não anda, e não fica marchando", player.velocity == Vector2.ZERO and String(player.sprite.animation).begins_with("idle"))
	player.estados.limpa()
	player.estados.poe("derruba", 0.8, b)
	await _espera(0.4)
	var hp := player.health
	_check("derrubado: caído, vivo, sem andar nem golpear", player.sprite.animation == &"death" and not player.is_dead and player.velocity == Vector2.ZERO and not player.is_attacking)
	_check("derrubado: as peças do corpo viram junto", player.sprite.get_children().filter(func(l): return l is AnimatedSprite2D and l.visible and l.has_meta(SpriteLibrary.LAYER_META) and not l.has_meta(SpriteLibrary.HAND_META)).all(func(l): return l.flip_h == player.sprite.flip_h))
	await _espera(0.8)
	_check("levanta e volta a andar", player.velocity.x > 0.0 and String(player.sprite.animation).begins_with("walk") and not player.sprite.flip_h and player.health == hp, player.sprite.animation)
	Input.action_release("move_right")
	_check("estado não vai para o save", not JSON.stringify(GameData.to_dict()).contains("\"estados\""))
	await _guarda_no_jogador()
	player.estados.poe("queima", 5.0, b, 10.0)
	player.health = 1.0
	await _espera(0.9)
	_check("morre queimando, e o estado some", player.is_dead and player.estados.ativos.is_empty())
	await _espera(3.2)
	_check("volta de pé", not player.is_dead and player.health > 1.0, player.health)
	player.take_damage_filter = func(_d): return false
	_limpa()

# ─── Tempo de quadro ─────────────────────────────────────────────────────────

func _tempo() -> void:
	_limpa()
	player.global_position = CLAREIRA
	await _espera(0.5)
	var custo := {"ninguém": _media(await _mede())}
	for grupo in [["ogre"], LOTE2, ["ogre"], ["goblin"], ["wolf"], ["javali"], ["escorpiao"], ["sapo"], ["salamandra"], ["urso"], ["javali_comum", "urso_comum"], _novas()]:
		_limpa()
		await _espera(0.3)
		for i in 10:
			var e := _solta(grupo[i % grupo.size()], Vector2.from_angle(i * TAU / 10.0) * 120.0)
			e.especial_left = randf()
		if custo.has(grupo[0]):
			print("primeira vez: ", custo[grupo[0]])
		custo["lote2" if grupo == LOTE2 else ("todas" if grupo.size() > 2 else grupo[0])] = _media(await _mede())
	_limpa()
	for x in [["vaca", 5], ["ovelha", 8], ["galinha", 6], ["veado", 5], ["coelho", 3], ["cabra", 4]]:      # fazenda cheia e três bandos do mato
		_bando(x[0], CLAREIRA + Vector2.from_angle(randf() * TAU) * randf_range(60.0, 260.0), x[1])
	custo["animais"] = _media(await _mede())
	var pasta := await _conta()
	for i in 6:
		_solta("javali", Vector2.from_angle(i * TAU / 6.0) * 150.0)
	await _espera(1.0)
	custo["cheio"] = _media(await _mede())
	var fogem := await _conta()
	print(custo)
	_check("31 animais pastando, ou fugindo de 6 criaturas: menos de 5 ms de conta por quadro", pasta < 5.0 and fogem < 5.0, [pasta, fogem])
	_check("10 vivas do lote 2 cabem no quadro", custo.lote2 < custo["ninguém"] * 1.5 + 8.0, custo)
	_check("10 vivas das novas cabem no quadro", custo.todas < custo["ninguém"] * 1.5 + 8.0, custo)      # só o que foge muito: a medida oscila
	_limpa()

func _mede() -> Array:
	var out := []
	for i in 180:
		await get_tree().process_frame
		out.append(Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0 + Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0)
	return out

# ms por quadro só da conta de todos os bichos (não depende do que mais roda na máquina)
func _conta() -> float:
	var soma := 0
	for i in 120:
		await get_tree().physics_frame
		var antes := Time.get_ticks_usec()
		for e in get_tree().get_nodes_in_group("enemies"):
			e._physics_process(1.0 / 60.0)
		soma += Time.get_ticks_usec() - antes
	return soma / 120000.0

func _media(a: Array) -> float:
	return a.reduce(func(s, x): return s + x, 0.0) / a.size()

# ─── Área segura: vilas e lugares de missão com NPC essencial ────────────────

const COVA := "pedra_em_branco_nova"

# Um goblin nascido solto do mundo (`solto`) ou posto por missão
func _lobo(p: Vector2, solto := true) -> Enemy:
	var e: Enemy = world.enemy_spawner.spawn_at("goblin", p, {"nivel": player.level})
	e.especial_left = 999.0
	if solto:
		e.areas = world.enemy_spawner
	return e

# Os quadros de s segundos, com o menor valor de `dist` visto neles
func _mais_perto(e: Enemy, c: Vector2, s: float) -> float:
	var menor := e.global_position.distance_to(c)
	for i in int(s * 60):
		await get_tree().physics_frame
		menor = minf(menor, e.global_position.distance_to(c))
	return menor

func _area() -> void:
	_limpa()
	var sp: Node = world.enemy_spawner
	var mgr: NpcManager = world.npc_manager
	var R: float = sp.RAIO_MISSAO
	world.day_night.freeze_hour = 12.0
	GameData.quests.clear()
	GameData.world_flags.clear()
	world.quests.start(COVA)
	world.quests.changed.emit(COVA)
	await _espera(1.5)
	var d: NpcDef = mgr.def_of("visit_tadeu")
	_check("o homem da fogueira chegou", d != null)
	if d == null:
		return
	var c := d.assento
	player.global_position = c + Vector2(0, R + 200)
	world.streamer.update_now()
	await _espera(1.5)
	sp.refaz_zonas()
	_check("em volta dele é seguro, fora da vila", sp.is_safe(c) and sp.is_safe(c + Vector2(R - 10, 0)) and not sp._em(c, sp._vilas()))
	_check("não nasce bando ali", sp.nasce_bando("wolf", c, 3) == null)

	# um lado de chão livre em que a beira é a do círculo dele (o do lugar da missão não passa dela)
	var rumo := Vector2.ZERO
	for i in 16:
		var v := Vector2.from_angle(i * TAU / 16.0)
		if range(2, 28).all(func(k): return world.is_walkable(c + v * k * 16.0)) and not sp.is_safe(c + v * (R + 8)):
			rumo = v
			break
	_check("há um lado livre para o teste", rumo != Vector2.ZERO)

	_limpa()
	player.global_position = c + rumo * (R + 20)
	var e := _lobo(c + rumo * (R + 90))
	await _espera(0.4)
	_check("fora da área, ele persegue", e.target == player, e.target)
	player.global_position = c + rumo * (R - 80)
	var menor := await _mais_perto(e, c, 2.0)
	_check("perseguindo, não entra", menor >= R - 1.0, menor)
	_check("desiste na beira e volta", e.target == null and e.global_position.distance_to(c) > R + 30, e.global_position.distance_to(c))

	_limpa()
	player.global_position = c + rumo * (R - 20)
	e = _lobo(c + rumo * (R + 12))
	e.health = 9999.0
	e.max_health = 9999.0
	await _espera(0.1)
	var antes := e.global_position.distance_to(c)
	e.take_damage(1.0, player)
	menor = await _mais_perto(e, c, 2.0)
	_check("apanhou de dentro: afasta-se", menor >= R - 1.0 and e.global_position.distance_to(c) > antes + 30, [menor, antes, e.global_position.distance_to(c)])

	_limpa()
	player.global_position = c + Vector2(0, R + 400)
	e = _lobo(c + rumo * (R + 6))
	await _espera(0.1)
	e.global_position = c + rumo * (R - 40)      # golpe em corrida ou tranco que atravessa
	await _espera(0.1)
	_check("jogado para dentro, volta para fora", e.global_position.distance_to(c) >= R - 1.0, e.global_position.distance_to(c))

	_limpa()
	e = _lobo(c + rumo * (R - 60))              # a área nasceu em volta dele
	await get_tree().physics_frame
	var ali := e.global_position
	await _espera(0.2)
	_check("quem já estava dentro não some nem salta", is_instance_valid(e) and e.global_position.distance_to(ali) < 40.0, e.global_position.distance_to(ali))
	await _espera(4.0)
	_check("e sai andando", e.global_position.distance_to(c) >= R, e.global_position.distance_to(c))

	_limpa()
	player.global_position = c + rumo * (R - 70)
	e = _lobo(c + rumo * (R + 20), false)
	menor = await _mais_perto(e, c, 2.0)
	_check("inimigo de missão entra", menor < R - 30, menor)

	_limpa()
	GameData.world_flags["tadeu_enganado"] = true
	world.quests.changed.emit(COVA)
	await _espera(1.5)
	sp.refaz_zonas()
	_check("ele foi embora: a área some", mgr.def_of("visit_tadeu") == null and not sp.is_safe(c))
	GameData.quests.clear()
	GameData.world_flags.clear()
	world.quests.changed.emit(COVA)
	_limpa()
