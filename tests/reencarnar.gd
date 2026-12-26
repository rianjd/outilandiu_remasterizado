extends Node
# Morrer e renascer no jogo de verdade (docs/systems/REENCARNACAO.md): a queda, a tela, a roleta, fechar no
# meio e continuar pelo título, o túmulo, o Arcade e o save antigo. As regras: tests/reencarnacao_regras.gd
#   godot --headless --path . res://tests/Reencarnar.tscn -- --saves-dir=<pasta>
# FOTOS=<pasta>: com janela, grava as fotos de cada passo.
# FILME=1 (com --write-movie): só a passagem inteira, no tempo de quem joga. QUEM=<espécie> HORA=<hora> mudam quem cai e quando.

const TITULO := "res://scenes/ui/TitleScreen.tscn"
const MUNDO := "res://scenes/world/World.tscn"
var fotos := OS.get_environment("FOTOS")

func _check(label: String, ok, extra = "") -> void:
	print(("[OK]   " if bool(ok) else "[FAIL] ") + label + ("  " + str(extra) if str(extra) != "" else ""))

func _ready() -> void:
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(2)
		return
	process_mode = Node.PROCESS_MODE_ALWAYS
	QuestDB.reload_all(true)
	_run.call_deferred()

func espera(s: float) -> void:
	await get_tree().create_timer(s).timeout

func ate(f: Callable, s := 60.0) -> bool:
	var fim := Time.get_ticks_msec() + s * 1000.0
	while not f.call():
		if Time.get_ticks_msec() > fim:
			return false
		await get_tree().process_frame
	return true

func foto(nome: String) -> void:
	if fotos == "":
		return
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(fotos.path_join(nome + ".png"))

func cena(caminho := "") -> Node:
	if caminho != "":
		Transition.change_scene(caminho)
	await get_tree().process_frame
	await ate(func(): return not Transition._busy)
	return get_tree().current_scene

func tela() -> DeathScreen:
	return get_tree().get_first_node_in_group("death_screen")

func no_disco(slot: int) -> Dictionary:
	return SaveManager.read_slot(slot)

func _run() -> void:
	get_tree().current_scene = null      # as trocas de cena não levam o teste junto
	if OS.get_environment("FILME") != "":
		await filme()
		get_tree().quit()
		return
	await misterio()
	await volta(1, "Arcade", func(): GameData.new_game(1, "Bento", "dude", "brasa", "", {}, "arcade"))
	# o mesmo personagem, gravado antes de existir modo e reencarnação
	var velho := no_disco(1)
	for k in ["mode", "death_rule", "between_lives"]:
		velho.erase(k)
	SaveManager.write_slot(2, velho)
	await volta(2, "save antigo", func(): SaveManager.load_game(2))
	print("REENCARNAR FIM")
	get_tree().quit()

# ─── No ??? ──────────────────────────────────────────────────────────────────

func misterio() -> void:
	GameData.new_game(0, "Tobias", "dude", "brasa", "", {"sexo": "m"}, "misterio")
	SaveManager.save_game()
	var w: Node2D = await cena(MUNDO)
	var mgr: NpcManager = w.npc_manager
	await ate(func(): return mgr.loaded and mgr.ready_for_game)
	GameData.clock_offset += 6 * 24.0      # uma semana de vida
	w.day_night.set_hour(16.0)
	var p: Player = w.player
	for it in [ItemConfig.ID.IRON_HELMET, ItemConfig.ID.LEATHER_VEST]:
		p.collect_item(it, 1)
	p.collect_item(ItemConfig.ID.WOOD, 5)
	for i in 3:
		PlayerLog.add("helped", {})
	PlayerLog.add("saved_npc", {})
	await vai(w, p, p.global_position + Vector2(52, 34))
	var viu: VillagerNpc = perto(mgr, "brasa")
	viu.state.relation_to_player = 25
	viu.state.talk_days = 4
	await espera(1.0 if fotos == "" else 6.0)      # na foto, sem os avisos no meio da tela
	await foto("1_antes")
	viu.face_at(p.global_position)      # ele vê
	var tinha: Dictionary = p.inventory.duplicate()
	p.take_damage(99999.0, null)
	var disco := no_disco(0)
	_check("queda: no mesmo quadro o save já é o de quem morreu", int(disco.life) == 2 and not disco.between_lives.is_empty() and disco.world_flags.vidas.size() == 1)
	var nasce: Dictionary = disco.between_lives.nasce
	_check("queda: tudo o que ele levava tem destino", tinha.keys().all(func(i): return Heranca.todas().any(func(e): return int(e.item) == int(i))), tinha)
	await espera(0.2)
	await foto("2_queda")
	for i in 9:
		await espera(0.4)
		await foto("2_fluxo_%d" % i)
	_check("queda: o corpo vira Fluxo", p._caido.sprite.get_parent() is CanvasGroup and not p.sprite.visible)
	SaveManager.save_game(p)      # salvar por outro caminho com o corpo no chão
	_check("queda: salvar de novo não ressuscita ninguém", no_disco(0).between_lives.nasce == nasce)
	w._autosave()
	await ate(func(): return tela() != null and tela()._seguir != null, 12.0)
	_check("resumo: o mundo para", get_tree().paused)
	await ate(func(): return not tela()._tw.is_running(), 15.0)
	await foto("3_resumo")
	var textos := tela()._resumo.get_children().filter(func(c): return c is Label).map(func(c): return c.text)
	_check("resumo: nome, dias e o que fez", "Tobias" in textos and "7 dias de vida" in textos and "Cumpriu 3 promessas." in textos, textos)
	await fecha_e_continua(nasce, "resumo")
	_check("resumo: quem fechou antes da voz passa por ela", tela()._seguir != null and not GameData.between_lives.has("ouviu"))
	# a voz
	tela()._seguir.pressed.emit()
	var ditas := []
	for i in 4:
		await ate(func(): return tela()._linha_voz == i, 10.0)
		await espera(1.1)
		ditas.append(tela()._fala.text)
		await foto("4_voz_%d" % (i + 1))
		if i == 1:
			_check("voz: antes do fim ainda não é descoberta", not Discovery.tem("descoberta", "voz_escuro") and GameData.discoveries.descoberta.is_empty())
			await fecha_e_continua(nasce, "voz")
			tela()._seguir.pressed.emit()
			await ate(func(): return tela()._linha_voz == 0)
			for _k in 2:      # adianta com o teclado
				tecla()
				await get_tree().process_frame
			_check("voz: uma tecla passa à linha seguinte", tela()._linha_voz == 2, tela()._linha_voz)
	await ate(func(): return tela()._botoes != null, 10.0)
	ditas.append(tela()._fala.text)
	_check("voz: as cinco linhas, na ordem, sem pular nenhuma", ditas == DialogueHeranca.textos().voz.primeira and "O Fluxo não se desfaz. Ele se transforma." in ditas, ditas)
	var bs: Array = tela()._botoes.get_children()
	tecla()
	_check("escolha: quem vinha adiantando não escolhe sem querer", bs[0].disabled and tela().creator == null)
	await ate(func(): return not bs[0].disabled, 5.0)
	_check("escolha: Reviver ou Ainda não", bs.map(func(b): return b.text) == ["Reviver", "Ainda não"] and bs[0].has_focus())
	await foto("5_escolha")
	_check("voz: é o primeiro contato com o Fluxo, só isso", Discovery.tem("descoberta", "voz_escuro") and Discovery.progresso() == ["fluxo_descoberto"]
		and int(GameData.discoveries.descoberta.voz_escuro.vida) == 2 and no_disco(0).discoveries.descoberta.has("voz_escuro") and PlayerLog.count("voz") == 1.0, GameData.discoveries)
	_check("voz: ninguém mais ouviu", GameData.world_log.all(func(e): return not "voz" in str(e.type)))
	# Ainda não: o escuro espera, e Continuar abre na escolha
	bs[1].pressed.emit()
	await espera(1.0)
	_check("ainda não: O escuro espera", tela()._fala.text == "O escuro espera.")
	await ate(func(): return Transition._busy, 6.0)
	await cena()
	_check("ainda não: volta ao título, com o mundo solto", get_tree().current_scene.scene_file_path == TITULO and not get_tree().paused)
	await continua(nasce, "ainda não")
	await fecha_e_continua(nasce, "escolha")
	_check("escolha: quem já ouviu abre direto nela, e não descobre de novo", tela()._resumo == null and tela()._fala.text == "Quer ser de novo?" and PlayerLog.count("voz") == 1.0)
	tela()._botoes.get_child(0).pressed.emit()
	await get_tree().process_frame
	var c = tela().creator
	_check("roleta: gira sozinha, e não se escolhe o modo de novo", c._rolling and c._botoes.values().all(func(b): return not b.visible) and c._modo == "misterio")
	await espera(0.7)
	await foto("6_roleta")
	await fecha_e_continua(nasce, "roleta")      # fecha com ela girando
	tela()._botoes.get_child(0).pressed.emit()
	await get_tree().process_frame
	c = tela().creator
	await ate(func(): return not c._rolling, 15.0)
	await espera(0.7)
	await foto("6b_toma_forma")
	await espera(1.4)
	_check("roleta: para sempre em quem a morte sorteou", c._result.species == nasce.species and c._result.village == nasce.village and c._result.element == nasce.element, c._result)
	await foto("7_sorteado")
	_check("roleta: até o nome, o save ainda é o de ninguém", not no_disco(0).between_lives.is_empty())
	c.cancelled.emit()      # Voltar: a escolha outra vez, com o mesmo destino
	await ate(func(): return tela()._botoes != null and not tela()._botoes.get_child(0).disabled, 6.0)
	_check("voltar: leva à escolha", tela().creator == null and tela()._fala.text == "Quer ser de novo?" and GameData.between_lives.nasce == nasce)
	tela()._botoes.get_child(0).pressed.emit()
	await get_tree().process_frame
	c = tela().creator
	await ate(func(): return not c._rolling, 15.0)
	c.name_edit.text = "Davi"
	c._on_start()
	c._on_start()      # dois toques no botão nascem uma vez só
	w = await cena()
	await ate(func(): return w is Node2D and w.is_loading_complete())
	mgr = w.npc_manager
	p = w.player
	await ate(func(): return mgr.ready_for_game)
	_check("vida nova: o mundo abre com o corpo sorteado, na cidade dele", GameData.player_name == "Davi" and p.species == nasce.species
		and WorldMemory.place_at(p.global_position).id == nasce.village and p.global_position.distance_to(GameData.start_position(nasce.village)) < 200.0, [p.species, p.global_position])
	_check("vida nova: de pé, com vida cheia e só a bolsa de quem nasce", not p.is_dead and p.health == p.max_health and not p.inventory.has(ItemConfig.ID.WOOD), p.inventory)
	_check("vida nova: o save tem dono", no_disco(0).between_lives.is_empty() and no_disco(0).name == "Davi" and int(no_disco(0).life) == 2)
	_check("vida nova: é o mesmo mundo, no mesmo dia", mgr.day_number() == int(Rebirth.vidas()[0].fim) and mgr.state(viu_id).flags.conheceu.has("1"))
	_check("vida nova: nasceu uma vez só", PlayerLog.count("nasceu") == 1.0)
	# ele pensa em voz alta, e já anda
	for i in 3:
		await ate(func(): return PlayerLog.recent(20, "thought").size() > i, 12.0)
		await espera(0.6 if fotos == "" else 1.8)
		await foto("8_pensa_%d" % (i + 1))
	var pensou: Array = GameData.player_log.filter(func(e): return e.t == "thought").map(func(e): return e.d.text)
	_check("vida nova: ele diz as três coisas, com o nome de quem foi", pensou == ["Estas mãos... não são as minhas.", "Eu era Tobias. Caí em Vila Brasa. Eu lembro de tudo.", "Por que eu lembro?"], pensou)
	_check("vida nova: pensar não trava o controle", not p.is_noc and not p.is_attacking and not get_tree().paused)
	await ate(func(): return not GameData.world_flags.vida.has("chega"), 10.0)
	_check("vida nova: e não repete", not GameData.world_flags.vida.has("chega"))
	# a cruz, no mapa de verdade
	var cova := Vector2(Rebirth.vidas()[0].cova[0], Rebirth.vidas()[0].cova[1])
	_check("túmulo: na cidade onde ele morreu", mgr.village_at(cova) == "brasa" or cova.distance_to(mgr.villages.brasa.center) < 1500.0, cova)
	await vai(w, p, cova + Vector2(22, 12))
	var cruzes := get_tree().get_nodes_in_group(Tumulo.GRUPO).filter(func(t): return t.global_position.distance_to(cova) < 2.0)
	_check("túmulo: a cruz está lá, com o nome dele, e dá para ler", cruzes.size() == 1 and cruzes[0].inscricao().contains("Tobias") and cruzes[0].can_interact(p), cova)
	_check("túmulo: chega-se a ele andando", w.nav.path(mgr.villages.brasa.center, w.nav.nearest_free(cova + Vector2(0, 20))).size() > 1)
	await espera(0.3)
	cruzes[0].work_done(p)
	await espera(0.9)
	await foto("9_tumulo")
	# o amigo, dias depois
	GameData.clock_offset += 24.0
	w.day_night.set_hour(11.0)
	await vai(w, p, mgr.villages.brasa.center + Vector2(0, 40))
	var amigo := mgr.force_spawn(mgr.def_of(viu_id), w.nav.nearest_free(p.global_position + Vector2(30, 0)))
	await espera(0.3)
	mgr.talk(amigo)
	await espera(0.2)
	_check("o amigo fala do morto a quem ele não reconhece", int(amigo.state.flags.get("luto", 0)) == 1, amigo.state.flags)
	await espera(3.5)
	await foto("7_amigo")
	# e diz onde foi parar uma coisa dele
	var q: Array = mgr.dialogue.choices()
	var i := q.find_custom(func(o): return o is Dictionary and str(o.id).begins_with("heranca:onde"))
	_check("e dá para perguntar por uma coisa que era dele", i >= 0, q)
	mgr.dialogue.choose(maxi(i, 0))
	await espera(5.5)
	await foto("7b_paradeiro")
	mgr.dialogue.close()
	await espera(0.3)
	# e morre de novo
	p.take_damage(99999.0, null)
	await ate(func(): return tela() != null and tela()._seguir != null, 10.0)
	_check("segunda morte: a voz é curta e outra", Rebirth.voz() == DialogueHeranca.textos().voz.depois[0] and Rebirth._falas("pensa").size() == 3, Rebirth.voz())
	_check("segunda morte: outra vida escrita, e a primeira continua", Rebirth.vidas().map(func(v): return v.nome) == ["Tobias", "Davi"] and int(no_disco(0).life) == 3, Rebirth.vidas().size())
	await cena(TITULO)

func marca(nome: String) -> void:
	print("QUADRO %s %d" % [nome, Engine.get_process_frames()])

func filme() -> void:
	GameData.new_game(0, "Tobias", OS.get_environment("QUEM") if OS.has_environment("QUEM") else "dude", "brasa", "", {"sexo": "m"}, "misterio")
	SaveManager.save_game()
	var w: Node2D = await cena(MUNDO)
	var mgr: NpcManager = w.npc_manager
	await ate(func(): return mgr.loaded and mgr.ready_for_game)
	GameData.clock_offset += 6 * 24.0
	w.day_night.set_hour(float(OS.get_environment("HORA")) if OS.has_environment("HORA") else 16.0)
	for i in 3:
		PlayerLog.add("helped", {})
	PlayerLog.add("saved_npc", {})
	await vai(w, w.player, w.player.global_position + Vector2(52, 34))
	await espera(6.0)
	marca("comeca")
	await espera(0.8)
	w.player.take_damage(99999.0, null)
	marca("queda")
	await ate(func(): return tela() != null and tela()._seguir != null, 12.0)
	marca("resumo")
	await ate(func(): return not tela()._tw.is_running(), 15.0)
	await espera(1.2)
	tela()._seguir.pressed.emit()
	marca("voz")
	for i in 4:
		await ate(func(): return tela()._linha_voz == i, 10.0)
		marca("LINHA voz")
	await ate(func(): return tela()._botoes != null and not tela()._botoes.get_child(0).disabled, 40.0)
	marca("escolha")
	await espera(1.6)
	tela()._botoes.get_child(0).pressed.emit()
	marca("roleta")
	await get_tree().process_frame
	var c = tela().creator
	await ate(func(): return not c._rolling, 15.0)
	marca("forma")
	await espera(1.8)
	for i in 4:
		c.name_edit.text = "Davi".left(i + 1)
		await espera(0.15)
	await espera(0.6)
	c._on_start()
	marca("nasce")
	w = await cena()
	marca("mundo")
	for i in 3:
		await ate(func(): return PlayerLog.recent(9, "thought").size() > i, 30.0)
		marca("LINHA pensa")
	await espera(4.0)
	marca("fim")

var viu_id := ""

func tecla() -> void:
	var e := InputEventKey.new()
	e.keycode = KEY_SPACE
	e.pressed = true
	Input.parse_input_event(e)
	Input.flush_buffered_events()

func perto(mgr: NpcManager, vid: String) -> VillagerNpc:
	for d in mgr.living(vid).filter(func(x): return x.role in ["farmer", "villager", "fisher"] and x.age >= 18):
		var n := mgr.force_spawn(d, mgr.world.nav.nearest_free(mgr.player.global_position + Vector2(34, 6)))
		if mgr.flow.missoes(n, mgr.context(n)).is_empty():      # quem traz missão fala dela primeiro
			viu_id = d.id
			return n
		n.free()
		mgr.npcs.erase(d.id)
	return null

func vai(w: Node2D, p: Player, onde: Vector2) -> void:
	p.global_position = onde
	w.streamer.update_now()
	for i in 30:
		w.npc_manager.refresh_now()
		await get_tree().process_frame
	p.global_position = w.nav.nearest_free(onde)
	p.get_node("Camera2D").corta()
	await espera(0.8)

# Fechar o jogo é perder tudo o que não está no disco
func fecha_e_continua(nasce: Dictionary, onde: String) -> void:
	GameData.new_game(-1, "Ninguém", "dude")
	await cena(TITULO)
	await continua(nasce, "fechar: " + onde)

func continua(nasce: Dictionary, onde: String) -> void:
	await espera(0.3)
	get_tree().current_scene._on_continue()
	var ja: bool = GameData.between_lives.get("ouviu", false)
	var abriu: bool = await ate(func(): return tela() != null and (tela()._botoes != null if ja else tela()._seguir != null), 10.0)
	_check("%s, continuar: abre %s, com o mesmo destino" % [onde, "na escolha" if ja else "no resumo dele"], abriu and Rebirth.vidas()[-1].nome == "Tobias" and GameData.between_lives.nasce == nasce and GameData.life == 2)
	await ate(func(): return not tela()._tw.is_running(), 15.0)

# ─── Onde morrer é como sempre foi ───────────────────────────────────────────

func volta(slot: int, nome: String, abre: Callable) -> void:
	abre.call()
	var w: Node2D = await cena(MUNDO)
	await ate(func(): return w.npc_manager.ready_for_game)
	var p: Player = w.player
	p.collect_item(ItemConfig.ID.WOOD, 5)
	SaveManager.save_game(p)
	var tinha: Dictionary = p.inventory.duplicate()
	var spawn: Vector2 = p.spawn_position
	p.global_position = spawn + Vector2(40, 30)
	p.take_damage(99999.0, null)
	await espera(1.0)
	_check("%s: morrer não abre a tela da outra vida" % nome, tela() == null and p.is_dead and not get_tree().paused)
	await espera(2.6)
	_check("%s: volta ao ponto de nascimento, o mesmo, com tudo" % nome, not p.is_dead and p.health == p.max_health and p.global_position.distance_to(spawn) < 40.0
		and p.inventory == tinha and GameData.player_name == "Bento" and GameData.life == 1 and Rebirth.vidas().is_empty(), [p.global_position, spawn])
	SaveManager.save_game(p)
	_check("%s: e o save continua o dele" % nome, no_disco(slot).between_lives.is_empty() and str(no_disco(slot).death_rule) == "volta")
