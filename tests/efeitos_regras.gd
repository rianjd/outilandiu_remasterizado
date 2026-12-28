extends Node
# Efeitos.gd: o que não pode quebrar. Rodar: res://tests/EfeitosRegras.tscn -- --saves-dir=<pasta nova>

var world: Node2D
var player: Player
var falhas := 0
var limite := 120.0     # s até desistir

func _ready() -> void:
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		get_tree().quit(2)
		return
	_run.call_deferred()
	get_tree().create_timer(limite).timeout.connect(func(): print("TIMEOUT"); get_tree().quit(1))

func _check(nome: String, ok: bool, extra = "") -> void:
	falhas += int(not ok)
	print(("[OK]   " if ok else "[FAIL] ") + nome + ("  " + str(extra) if str(extra) != "" else ""))

func _abre() -> void:
	world = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(world)
	player = world.get_node("Player")
	while not world.npc_manager.loaded:
		await get_tree().process_frame
	world.enemy_spawner.spawn_timer.stop()
	player.take_damage_filter = func(_d): return false
	player.global_position = Vector2(48690, 17422)
	world.streamer.update_now()
	await _espera(0.5)

func _espera(s: float) -> void:
	await get_tree().create_timer(s).timeout

func _cam() -> Camera2D:
	return player.get_node("Camera2D")

func _bicho(tipo: String) -> Enemy:
	var e: Enemy = world.enemy_spawner.spawn_at(tipo, player.global_position + Vector2(24, 0))
	e.set_physics_process(false)
	return e

func _run() -> void:
	Settings.tremida = 1.0
	Settings.claroes = 1.0
	await _abre()
	_dados()
	await _pausa()
	await _camera()
	await _segue()
	await _borrao()
	await _opcoes()
	await _dash()
	await _nos()
	await _troca_de_cena()
	print("EFEITOS ", "tudo certo" if falhas == 0 else "%d FALHA(S)" % falhas)
	get_tree().quit(int(falhas > 0))

# Todo nome chamado no código existe no dado, e todo efeito do dado toca
func _dados() -> void:
	var ef: Dictionary = Efeitos.dados().efeitos
	var chamados := {}
	var re := RegEx.create_from_string("Efeitos\\.toca\\([^,]+, (.*)")
	var nome := RegEx.create_from_string("\"([a-z_]+)\"(?! *:)")
	for f in ["player/Player", "player/SwordAttack", "enemies/Enemy", "world/ChoppableTree", "world/World", "effects/ItemDrop"]:
		for m in re.search_all(FileAccess.get_file_as_string("res://scenes/%s.gd" % f)):
			for n in nome.search_all(m.get_string(1).get_slice("{", 0)):
				if n.get_string(1) != "dir":
					chamados[n.get_string(1)] = f
	for g in ["acerto", "passo", "pancada", "explode"]:
		for v in Efeitos.dados()[g].values():
			if v is String:
				chamados[v] = g
	for c in EnemyConfig.ENEMIES:           # o que a folha da criatura chama em cada quadro
		for a in SpriteLibrary.load_character(EnemyConfig.ENEMIES[c].get("sprites", [c])[0]).extra.eventos.values():
			for v in a.values():
				# o que não é efeito é o próprio especial: um desenho de Perigo, ou a forma dele (o fio)
				if not SpriteLibrary.load_character(Perigo.FOLHA).frames.has_animation(v[0]) and EnemyConfig.ENEMIES[c].get("especial", {}).get("forma") != v[0]:
					chamados[v[0]] = c
	for id in SpriteLibrary.all_ids().filter(func(i): return i.begins_with(Queda.PASTA)):      # o que se solta de quem cai
		for a in SpriteLibrary.load_character(id).extra.eventos.values():
			for v in a.values():
				for x in v:
					chamados[x[0]] = id
	for n in ef:
		if ef[n].has("na_agua"):
			chamados[ef[n].na_agua] = n
	for g in ["povos", "estados"]:
		for v in Especial.dados()[g].values():
			if v.has("efeito"):
				chamados[v.efeito] = "especiais.json"
			if v.has("tiro") and v.tiro.bate != "":
				chamados[v.tiro.bate] = "especiais.json"
	chamados["explosao"] = "Fireball"
	chamados["esp_aviso"] = "EspecialNpc"
	_check("todo efeito chamado existe no dado", chamados.keys().all(func(n): return ef.has(n)), chamados.keys().filter(func(n): return not ef.has(n)))
	_check("todo efeito do dado é chamado", ef.keys().all(func(n): return chamados.has(n)), ef.keys().filter(func(n): return not chamados.has(n)))
	var sons := ef.values().filter(func(e): return e.has("som")).map(func(e): return "res://audio/" + e.som.arq)
	_check("todo som existe", sons.all(func(s): return ResourceLoader.exists(s)), sons)
	for n in ef:
		Efeitos.toca(player, n, {"dir": Vector2.RIGHT, "cor": Color.ORANGE})

func _pausa() -> void:
	await _espera(1.5)
	_check("depois de tocar tudo, o jogador anda no ritmo normal", player.sprite.speed_scale == 1.0)
	var e := _bicho("goblin")
	e.health = 1000.0
	e.max_health = 1000.0
	await get_tree().process_frame
	e.take_damage(10.0)
	_check("golpe: o desenho de quem apanhou para", e.sprite.speed_scale == 0.0)
	_check("golpe: o relógio do jogo não para", Engine.time_scale == 1.0)
	await _espera(0.6)
	_check("golpe: volta ao normal", e.sprite.speed_scale == 1.0 and not e.is_noc)
	_check("golpe: o clarão apaga", e.sprite.material.get_shader_parameter("clarao") == 0.0)
	_check("golpe: o corpo volta ao tamanho", e.sprite.scale == SpriteLibrary.load_character(e.cfg.sprites[0]).scale, e.sprite.scale)
	# comando no meio da pausa
	Efeitos.toca(player, "golpe_meu", {"dir": Vector2.RIGHT})
	var x := player.global_position.x
	Input.action_press("move_right")
	await get_tree().physics_frame
	await get_tree().physics_frame
	await get_tree().physics_frame
	var andou := player.global_position.x - x
	var parado := player.sprite.speed_scale == 0.0
	Input.action_release("move_right")
	_check("pausa: o comando de andar vale na hora", andou > 0.0, "%.2f px, desenho parado: %s" % [andou, parado])
	# matou na pausa, e o nó some no meio dela
	e.take_damage(5000.0)
	_check("morte: pausa no golpe final", e.is_dead and e.sprite.speed_scale == 0.0)
	await _espera(0.5)
	_check("morte: a animação segue até o fim", not is_instance_valid(e) or e.sprite.speed_scale == 1.0)
	var e2 := _bicho("ogre")
	await get_tree().process_frame
	e2.take_damage(1.0)
	e2.queue_free()
	await _espera(0.3)
	var ef := Efeitos.em(player)
	_check("inimigo que some na pausa não deixa resto", ef._pausas.is_empty() and ef._estica.is_empty(), [ef._pausas, ef._estica])
	# menu de pausa no meio
	Efeitos.toca(player, "dano", {"dir": Vector2.RIGHT})
	get_tree().paused = true
	await get_tree().create_timer(0.3, true).timeout
	get_tree().paused = false
	await _espera(0.5)
	_check("jogo pausado no meio: volta ao normal", player.sprite.speed_scale == 1.0 and Engine.time_scale == 1.0)
	# o jogador morre
	player.take_damage_filter = Callable()
	player.take_damage(99999.0, null)
	_check("morte do jogador: a pausa entra", player.is_dead and player.sprite.speed_scale == 0.0)
	await _espera(3.4)
	_check("morte do jogador: volta ao normal", not player.is_dead and player.sprite.speed_scale == 1.0 and Engine.time_scale == 1.0)
	player.take_damage_filter = func(_d): return false

func _camera() -> void:
	await _espera(1.0)
	var maior := 0.0
	for i in 60:
		Efeitos.toca(player, "acerto_forte", {"dir": Vector2.RIGHT, "forca": 3.0})
		await get_tree().process_frame
		maior = maxf(maior, _cam().offset.length())
	var d := Efeitos.dados()
	_check("60 golpes seguidos: a tremida não se acumula", maior > 1.0 and maior <= d.treme_max * 1.1 + d.coice_max * 2.0, "%.2f px" % maior)
	await _espera(2.0)
	_check("a tremida zera e a câmera volta ao lugar", _cam().offset.length() < 0.05, _cam().offset)

# Onde o meio da tela está, no mundo
func _meio() -> Vector2:
	return get_viewport().get_canvas_transform().affine_inverse() * (get_viewport().get_visible_rect().size * 0.5)

func _segue() -> void:
	var cfg: Dictionary = Efeitos.dados().camera
	var usa: String = cfg.usa
	for op in cfg.keys().filter(func(k): return k != "usa"):
		cfg.usa = op
		_cam().corta()
		await _espera(0.1)
		var de := player.global_position
		var passo := 0.0                 # o maior avanço da câmera num passo da física
		var antes := _cam().global_position
		for a in ["move_right", "move_left", ""]:
			for x in ["move_right", "move_left"]:
				Input.action_release(x)
			if a != "":
				Input.action_press(a)
			for i in 40:
				player.run_toggled = true
				await get_tree().physics_frame
				passo = maxf(passo, _cam().global_position.distance_to(antes))
				antes = _cam().global_position
		await _espera(1.2)
		_check("câmera %s: segue sem passar de 1,5x a corrida e para no jogador" % op,
			passo > 1.0 and passo < player.speed * Player.RUN_SPEED_MULT / 60.0 * 1.5 and _meio().distance_to(player.global_position) < 0.5,
			"%.2f px por passo, para a %.2f px" % [passo, _meio().distance_to(player.global_position)])
		player.global_position = de
	cfg.usa = usa
	player.global_position += Vector2(3000, 0)
	_cam().corta()
	await get_tree().process_frame
	await get_tree().process_frame
	_check("câmera cortada já aparece no jogador", _meio().distance_to(player.global_position) < 0.5, _meio().distance_to(player.global_position))
	player.global_position -= Vector2(3000, 0)
	await _espera(0.1)
	_check("teletransporte: a câmera não atravessa o mapa correndo", _meio().distance_to(player.global_position) < 0.5, _meio().distance_to(player.global_position))
	await _espera(0.3)

# O borrão da borda: nada parado nem andando, pouco na corrida, claro no dash, sem salto
func _borrao() -> void:
	var ef := Efeitos.em(player)
	var tam := func() -> float: return (ef._borrao.material.get_shader_parameter("rastro") as Vector2).length() / ef._px_tela() if ef._borrao.visible else 0.0
	_check("parado: o borrão está desligado", not ef._borrao.visible)
	var pico := {}
	var salto := 0.0
	for como in ["anda", "corre", "dash"]:
		pico[como] = 0.0
		if como == "dash":
			player.stamina_percentage = 100.0
			player.can_dodge = true
			player._dodge(Vector2.LEFT)
		else:
			Input.action_press("move_right")
		var antes: float = tam.call()
		for i in 45:
			player.run_toggled = como == "corre"
			await get_tree().physics_frame
			await get_tree().process_frame
			var t: float = tam.call()
			pico[como] = maxf(pico[como], t)
			salto = maxf(salto, absf(t - antes))
			antes = t
		Input.action_release("move_right")
		await _espera(0.8)
	_check("borrão: nada andando, pouco na corrida, claro no dash", pico.anda == 0.0 and pico.corre > 0.0 and pico.corre < pico.dash * 0.35, pico)
	_check("borrão: entra e sai sem salto", salto < pico.dash * 0.5, "%.2f px de um quadro ao outro" % salto)
	_check("parou: o borrão desliga", not ef._borrao.visible)

func _opcoes() -> void:
	Settings.tremida = 0.0
	Settings.claroes = 0.0
	var ef := Efeitos.em(player)
	var maior := 0.0
	var tela := false
	var borrou := false
	var branco := 0.0
	await _espera(0.5)
	player.can_dodge = true
	player._dodge(Vector2.RIGHT)
	for i in 40:
		Efeitos.toca(player, "explosao", {"dir": Vector2.RIGHT})
		Efeitos.toca(player, "dano", {"dir": Vector2.RIGHT})
		await get_tree().process_frame
		maior = maxf(maior, _cam().offset.length())
		tela = tela or ef._tela.visible
		borrou = borrou or ef._borrao.visible
		branco = maxf(branco, player.sprite.material.get_shader_parameter("clarao"))
	_check("tremida em 0%: a câmera não sai do lugar", maior == 0.0, maior)
	_check("tremida em 0%: a borda da tela não borra", not borrou)
	_check("clarões em 0%: nem tela, nem corpo branco", not tela and branco == 0.0, [tela, branco])
	var painel: Control = load("res://scenes/ui/OptionsPanel.tscn").instantiate()
	add_child(painel)
	painel.get_node("%TremidaSlider").value = 0.5
	painel.get_node("%ClaroesSlider").value = 0.25
	_check("a tela de opções muda os dois", Settings.tremida == 0.5 and Settings.claroes == 0.25, [Settings.tremida, Settings.claroes])
	painel.queue_free()
	Settings.tremida = 1.0
	Settings.claroes = 1.0

func _dash() -> void:
	await _espera(1.0)
	player.can_dodge = true
	var x := player.global_position
	var passos := 0
	var intocavel := 0
	var anims := {}
	var vs: Array[float] = []
	player._dodge(Vector2.RIGHT)
	while player._dash_t >= 0.0 and passos < 60:
		await get_tree().physics_frame
		passos += 1
		intocavel += int(player.is_dodging)
		anims[String(player.sprite.animation).get_slice("_", 0)] = true
		vs.append(player.velocity.length())
	var d := player.global_position.distance_to(x)
	var certo: float = player.speed * Player.DASH_SPEED_MULT * Player.DASH_TIME
	_check("dash: 0,15 s sem ser atingido e anda o mesmo de antes", absf(d - certo) < 14.0 and absi(intocavel - 9) <= 2, "%.1f px de %.1f, %d passos" % [d, certo, intocavel])
	var cai := true
	for k in range(2, vs.size()):      # o 1º é lido antes de o corpo andar
		cai = cai and vs[k] <= vs[k - 1] + 0.1
	_check("dash: freia até parar, sem tranco", cai and absi(passos - 22) <= 3 and anims.has("freia"), [passos, anims.keys()])
	player.can_dodge = true
	player._dodge(Vector2.RIGHT)
	while player.is_dodging:
		await get_tree().physics_frame
	player._sword_attack(Vector2.RIGHT)
	for k in 3: await get_tree().physics_frame
	_check("dash: o golpe corta a freada", player.is_attacking and player._dash_t < 0.0 and player.velocity == Vector2.ZERO, [player.is_attacking, player._dash_t])
	await _espera(0.8)

func _nos() -> void:
	await _espera(2.0)
	var ef := Efeitos.em(player)
	for i in 400:
		Efeitos.toca(player, ["morte", "dash_sai", "dash_vulto", "arvore_cai", "explosao"][i % 5], {"dir": Vector2.from_angle(i), "em": player.global_position + Vector2(i % 90, i % 37)})
	var teto := Efeitos.MAX_RAJADAS + Efeitos.MAX_SILHUETAS + Efeitos.MAX_NUVENS + Efeitos.MAX_VOZES + 1      # a camada da tela
	_check("400 efeitos de uma vez: nós dentro do teto", ef.get_child_count() <= teto, "%d de %d" % [ef.get_child_count(), teto])
	_check("nenhuma nuvem passa do teto de tufos", ef._nuvens.all(func(n): return n.tufos.size() <= Efeitos.MAX_TUFOS + 30))
	var n := ef.get_child_count()
	await _espera(2.0)
	for i in 180:                      # bicho solto por perto também cisca: espera a hora em que nada toca
		if ef.vivos() == 0:
			break
		await get_tree().physics_frame
	_check("todos terminam e ficam livres", ef.vivos() == 0, ef.vivos())
	for i in 30:
		Efeitos.toca(player, "dash_sai", {"dir": Vector2.RIGHT})
	_check("os nós são reaproveitados", ef.get_child_count() == n, "%d de %d" % [ef.get_child_count(), n])

func _troca_de_cena() -> void:
	var e := _bicho("minotaur")
	await get_tree().process_frame
	e.take_damage(1.0)
	var velho := Efeitos.em(player)
	world.queue_free()
	await get_tree().process_frame
	await get_tree().process_frame
	_check("troca de cena no meio da pausa: some com o mundo", not is_instance_valid(velho) and Engine.time_scale == 1.0)
	_check("sem mundo, tocar não faz nada", Efeitos.toca(self, "acerto") == 0.0)
	await _abre()
	Efeitos.toca(player, "acerto", {"dir": Vector2.RIGHT})
	var novo := Efeitos.em(player)
	_check("no mundo novo os efeitos voltam", novo != null and novo.is_inside_tree() and player.sprite.speed_scale == 0.0)
	await _espera(1.5)
	_check("e a câmera nova termina no lugar", _cam().offset.length() < 0.05 and player.sprite.speed_scale == 1.0, _cam().offset)
