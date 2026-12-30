extends Node
# Marcas "?" e "!" (data/ui/marcas.json) e o favor que se pede pela fala.
# Usa os favores de Brasa e duas missões de teste (tests/missoes/marcas/). Sai 1 se algo falhar.
#   godot --headless --path . res://tests/Marcas.tscn -- --saves-dir=<pasta nova> [--medir]
# --medir: jogo novo em Brasa, várias sementes: quando chega o primeiro favor e quantos se oferecem no dia.

const TOME := "brasa_tome"
var world: Node
var player: Node2D
var mgr: NpcManager
var q: QuestSystem
var fav: Favores
var ok := 0
var fail := 0
var _dia := 20

func _ready() -> void:
	var args := Array(OS.get_cmdline_user_args())
	if not args.any(func(a): return a.begins_with("--saves-dir=")):
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(1)
		return
	var medir := "--medir" in args
	var foto := ""
	for a in args:
		if a.begins_with("--foto="):
			foto = a.trim_prefix("--foto=")
	if not medir:
		QuestDB.reload_all(true, ["res://tests/missoes/marcas/"])
		Favores.dados().ritmo.media_s = 1.0e12     # aqui quem chama é o teste
		Favores.dados().ritmo.primeira_s = [1.0e12, 1.0e12]
		Carga.dados().media_s = 1.0e12
	GameData.current_slot = 0
	Settings.marcas = true
	world = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child.call_deferred(world)
	await get_tree().process_frame
	while not world.npc_manager.loaded:
		await get_tree().process_frame
	player = world.get_node("Player")
	mgr = world.npc_manager
	q = world.quests
	fav = mgr.favores
	world.enemy_spawner.spawn_timer.stop()
	player.take_damage_filter = func(_d): return false
	await _pausa(1.0)
	if medir:
		await _medir()
		get_tree().quit()
		return
	if foto != "":
		await _foto(foto)
		foto_falas = foto.replace(".png", "_falas.png")
		await _nas_falas()
		get_tree().quit()
		return
	await _favor()
	await _quem_marca()
	await _quando_some()
	await _primeira()
	await _nas_falas()
	_check("todas as regras rodaram", ok + fail >= 35, ok + fail)     # erro de script corta a função sem falhar
	print("MARCAS ", ok, " OK ", fail, " FAIL")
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

func dia(d: int, h := 10.0) -> void:
	GameData.clock_offset += (d - mgr.day_number()) * 24.0
	world.day_night.freeze_hour = h
	world.day_night.set_hour(h)

func centro() -> Vector2:
	return mgr.villages["brasa"].center

func npc(id: String, longe := Vector2(120, 0)) -> VillagerNpc:
	var n := mgr.force_spawn(mgr.def_of(id), player.global_position + longe)
	n.stop_escort()
	n.position = player.global_position + longe
	n.visible = true
	n.inside = false
	n._lids.visible = false
	n.talking = false
	return n

func _marca(id: String) -> String:
	mgr.world.get_node("Marcas").atualiza()
	return mgr.world.get_node("Marcas").marca_de(id)

func _zera() -> void:
	mgr.dialogue.close()
	fav.fechar("")
	if mgr.carga.fase != "":
		mgr.carga._acaba("")
		mgr.carga._some()
	GameData.quests.clear()
	GameData.world_flags.clear()
	GameData.village_rep = {}
	get_tree().call_group("enemies", "queue_free")
	_dia += 10
	dia(_dia)
	player.global_position = centro()
	var legenda := get_tree().get_first_node_in_group(Caption.GROUP) as Caption
	legenda._queue.clear()
	legenda._now = {}
	SpeechBubble.focus.clear()
	await _pausa(0.6)

# ─── O favor pela fala ───────────────────────────────────────────────────────

func _favor() -> void:
	await _zera()
	var n := npc(TOME, Vector2(30, 0))
	_check("favor que serve agora: ? no dono", _marca(TOME) == "?", [fav.pode(), fav.serve("favor_canteiro", true), fav.quem_chama()])
	mgr.talk(n)
	_check("falar abre o pedido na hora", Favores.aberto == "favor_canteiro" and fav.fase == "espera" and mgr.dialogue.is_open(), [Favores.aberto, fav.fase])
	_check("a conversa traz a opção de aceitar", mgr.options_for(n).any(func(o): return str(o).contains("favor_canteiro_sim")), mgr.options_for(n))
	_check("na conversa as marcas somem", _marca(TOME) == "")
	_check("o pedido pela fala fica no log", PlayerLog.recent(20, "favor").any(func(e): return e.d.ref == "favor_canteiro" and e.d.como == "chegou"))
	mgr.dialogue.close()
	n.talking = false
	fav.fechar("recusou")
	await _pausa(0.4)
	n = npc(TOME)
	_check("um por dia: depois do pedido ninguém mais mostra ?", fav.quem_chama().is_empty() and _marca(TOME) == "", fav.quem_chama())
	await _zera()
	n = npc("brasa_bruno", Vector2(40, 0))
	npc("brasa_osvaldo", Vector2(80, 0))
	_check("favor de carga: ? no dono", _marca("brasa_bruno") == "?", fav.quem_chama())
	mgr.talk(n)
	_check("falar com ele põe o barril no chão, sem telinha", Favores.aberto == "favor_barril" and mgr.carga.fase == "espera" and not mgr.dialogue.is_open(), [Favores.aberto, mgr.carga.fase])

# ─── Quem marca ──────────────────────────────────────────────────────────────

func _quem_marca() -> void:
	await _zera()
	GameData.world_flags["favores"] = {"dia": mgr.day_number()}
	var nico := npc("brasa_fisher_nico")
	var bruno := npc("brasa_bruno", Vector2(-120, 0))
	_check("capítulo que abre em conversa: ? em quem começa", _marca(nico.def.id) == "?")
	_check("descoberta com a mesma conversa: nada", _marca(bruno.def.id) == "")
	var achadas := []
	for qid in ["sombras_mina", "casa_amanda"]:
		for a in QuestDB.get_quest(qid).actors.values():
			if mgr.def_of(str(a.npc)) != null:
				npc(str(a.npc), Vector2(0, 100))
				if _marca(str(a.npc)) == "?" and str(a.npc) != nico.def.id:
					achadas.append(a.npc)
	_check("mina e Amanda por começar: ? em ninguém", achadas.is_empty(), achadas)
	q.start("t_marcas_capitulo", nico, "", {"silent": true})
	_check("começada, o passo é falar com ele: !", _marca(nico.def.id) == "!")
	GameData.quests.clear()
	q.start("sombras_mina", null, "mina_encontrada", {"silent": true, "unknown": true})
	var brida := npc("brasa_brida", Vector2(60, 0))
	var tome := npc(TOME, Vector2(-60, 0))
	_check("mina achada: ! em quem ouve (Brida), e só nela", _marca(brida.def.id) == "!" and _marca(tome.def.id) == "", [_marca(brida.def.id), _marca(tome.def.id)])
	q.goto("sombras_mina", "ouvir_brida")
	_check("objetivo de conversa: ! em Tomé", _marca(TOME) == "!")
	GameData.quests.clear()
	q.start("casa_amanda", null, "voltar", {"silent": true})
	await _pausa(1.5)                  # a visita chega com a missão ativa
	var amanda := npc("visit_amanda", Vector2(50, 0))
	_check("entrega/volta por tópico (Amanda): !", _marca(amanda.def.id) == "!")
	q.goto("casa_amanda", "perguntar")
	_check("pergunta que qualquer um ouve não marca ninguém", _marca(amanda.def.id) == "" and _marca(TOME) == "", [_marca(amanda.def.id), _marca(TOME)])
	await _zera()
	q.start("favor_lobo", null, "avisar")
	var lia := npc("brasa_villager_lia")
	_check("voltar para quem pediu: !", _marca(lia.def.id) == "!")
	GameData.quests.clear()
	nico = npc("brasa_fisher_nico")
	var outra: Dictionary = QuestDB.get_quest("t_marcas_descoberta").actors.dono
	outra.npc = nico.def.id
	q.start("t_marcas_descoberta", nico, "", {"silent": true})
	_check("! vale mais que ?", mgr.quests.status("t_marcas_capitulo") == "none" and _marca(nico.def.id) == "!", _marca(nico.def.id))
	outra.npc = "brasa_bruno"

# ─── Quando some ─────────────────────────────────────────────────────────────

func _quando_some() -> void:
	await _zera()
	var n := npc(TOME)
	_check("de perto aparece", _marca(TOME) == "?")
	n = npc(TOME, Vector2(300, 0))
	_check("além de 260 px não", _marca(TOME) == "")
	n = npc(TOME)
	n._lids.visible = true
	_check("dormindo não", _marca(TOME) == "")
	n._lids.visible = false
	n.inside = true
	_check("dentro de casa não", _marca(TOME) == "")
	n.inside = false
	var luta: float = world.get_node("ActivityLogger")._apanhou
	world.get_node("ActivityLogger")._apanhou = GameData.playtime
	_check("em luta não", _marca(TOME) == "")
	world.get_node("ActivityLogger")._apanhou = luta
	Settings.marcas = false
	_check("desligada nas opções não", _marca(TOME) == "")
	Settings.marcas = true
	_check("e volta", _marca(TOME) == "?")
	var s: Node2D = n.get_node("Marca")
	await _pausa(0.2)
	_check("fica acima da cabeça", s.position.y <= -n.bubble.head - 3.0, [s.position.y, n.bubble.head])
	n.say("teste", 2.0)
	await _pausa(0.3)
	_check("não cobre o balão de fala", s.modulate.a == 0.0 or not s.visible, s.modulate.a)

# ─── O "!" na frente das falas ───────────────────────────────────────────────

const LUZIA := "vale_lua_healer_0002_luzia"

func _anda(n: VillagerNpc) -> Array:       # ids das opções com sinal
	var ctx := mgr.context(n)
	return mgr.options_for(n).filter(func(t): return mgr.marcas.anda(n, t, ctx)).map(func(t): return str(t.id))

func _nas_falas() -> void:
	await _zera()
	GameData.known_people.erase(LUZIA)
	player.global_position = mgr.villages.vale_lua.center
	await _pausa(0.6)
	var outro: NpcDef = mgr.villages.vale_lua.npcs.filter(func(d): return d.id != LUZIA and mgr.is_alive(d.id))[0]
	var n := npc(outro.id, Vector2(30, 0))
	var pergunta := "ask_about:" + LUZIA
	_check("sem missão ninguém pergunta por Luzia", not pergunta in mgr.options_for(n).map(func(t): return str(t.id)))
	q.start("favor_frasco", null, "levar", {"silent": true})
	mgr._person_met(LUZIA)
	_check("favor em outra vila: dá para perguntar por Luzia, com sinal", pergunta in _anda(n), [_anda(n), mgr.options_for(n).map(func(t): return str(t.id))])
	_check("o que não é da missão fica sem sinal", _anda(n) == [pergunta], _anda(n))
	var l := npc(LUZIA, Vector2(-40, 0))
	_check("Luzia com ! na cabeça", _marca(LUZIA) == "!")
	player.collect_item(ItemConfig.ID.CANECA_AGUA, 1)
	_check("a fala que entrega a água tem sinal", "favor_frasco_luzia" in _anda(l), [_anda(l), mgr.options_for(l).map(func(t): return str(t.id))])
	mgr.talk(l)
	await _pausa(4.0)
	var b: Array = mgr.dialogue._buttons
	_check("na telinha: sinal só em quem anda, mesmo recuo nas outras", b.size() > 1 and b[0].icon == Marcas.icone(true) and b[-1].icon == Marcas.icone(false), b.map(func(x): return x.text))
	if foto_falas != "":
		get_viewport().get_texture().get_image().save_png(foto_falas)
	Settings.marcas = false
	_check("desligada nas opções, sem sinal nas falas", _anda(l).is_empty())
	Settings.marcas = true
	await _zera()

var foto_falas := ""

# ─── A primeira da vida ──────────────────────────────────────────────────────

func _primeira() -> void:
	await _zera()
	Favores.dados().ritmo.primeira_s = [3.0, 3.0]
	fav._primeira = -1.0
	fav._livre = 0.0
	npc(TOME, Vector2(500, 0))
	var t := 0.0
	while Favores.aberto == "" and t < 15.0:
		npc(TOME, Vector2(500, 0))
		await _pausa(0.5)
		t += 0.5
	_check("a primeira da vida não espera o sorteio, e quem corre vem de longe", Favores.aberto != "" and t >= 2.5, [Favores.aberto, t])
	fav.fechar("")
	Favores.dados().ritmo.primeira_s = [1.0e12, 1.0e12]

# ─── Foto (com janela) ───────────────────────────────────────────────────────

# "?" no Nico e "!" em Brida pelos dados; um anão e um ogro só para ver a altura
func _foto(arq: String) -> void:
	await _zera()
	q.start("sombras_mina", null, "mina_encontrada", {"silent": true, "unknown": true})
	var gente := ["brasa_fisher_nico", "brasa_brida"]
	var todos := []
	for v in mgr.villages.values():
		todos.append_array(v.npcs)
	for especie in ["anao", "ogro"]:
		for d in todos:
			if str(d.look.get("body", "")) == especie and mgr.is_alive(d.id):
				gente.append(d.id)
				break
	var nos := []
	for i in gente.size():
		var n := npc(gente[i], Vector2(-66 + 44 * i, 44))
		n.start_escort(n.global_position, 0, {"longe": INF})
		n.face_at(n.global_position + Vector2(0, 40))
		nos.append(n)
	for n in mgr.npcs.values():          # só eles no quadro
		if not n in nos:
			n.visible = false
	await _pausa(1.5)
	var marcas: Marcas = world.get_node("Marcas")
	marcas.set_process(false)
	marcas.atualiza()
	for i in range(2, nos.size()):
		marcas._poe(nos[i], "?" if i == 2 else "!")
	for n in nos:
		n._name_label.visible = false
		SpeechBubble.focus.clear()
		n.bubble.hide_now()
	await _pausa(0.5)
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	var tr := get_viewport().get_canvas_transform()
	var esc := get_viewport().get_screen_transform()
	var a: Vector2 = esc * (tr * (player.global_position + Vector2(-100, -20)))
	var b: Vector2 = esc * (tr * (player.global_position + Vector2(100, 66)))
	var corte := img.get_region(Rect2i(Vector2i(a), Vector2i(b - a)))
	corte.resize(corte.get_width() * 3, corte.get_height() * 3, Image.INTERPOLATE_NEAREST)
	corte.save_png(arq)
	print("FOTO ", marcas.marca_de("brasa_fisher_nico"), " ", marcas.marca_de("brasa_brida"), " ", gente, " ", corte.get_size())

# ─── Medida ──────────────────────────────────────────────────────────────────

func _medir() -> void:
	var lista := Favores.lista()
	lista.sort()
	var inicio := mgr.hour()
	var praca := player.global_position
	Engine.time_scale = 6.0
	print("MEDIDA hora do jogo novo ", snappedf(inicio, 0.1), " nascimento ", praca, " vila ", mgr.village_at(praca), " praça ", centro())
	for semente in [1, 2, 3, 4, 5]:
		seed(semente)
		fav.fechar("")
		if mgr.carga.fase != "":
			mgr.carga._acaba("")
			mgr.carga._some()
		GameData.quests.erase("favor_canteiro")
		GameData.world_flags.erase("favores")
		fav._primeira = -1.0
		fav._livre = 0.0
		_dia += 1
		GameData.clock_offset += (_dia - mgr.day_number()) * 24.0
		world.day_night.freeze_hour = -1.0
		world.day_night.set_hour(inicio)
		for id in mgr.npcs:
			if is_instance_valid(mgr.npcs[id]):
				mgr.npcs[id].place_for_hour(inicio)
		player.global_position = centro()
		var t := 0.0
		var chegou := -1.0
		var qual := ""
		var vistos := {}
		praca = centro()
		while mgr.hour() < 18.0 and mgr.hour() >= inicio - 0.1 and t < 600.0:
			await _pausa(1.0)
			t += 1.0
			if Favores.aberto != "" and chegou < 0.0:
				chegou = t
				qual = Favores.aberto
			if chegou < 0.0 and int(t) % 30 == 0:       # ainda nada: por quê
				print("MEDIDA   sem pedido em ", t, " s: pode=", fav.pode(), " momento=", fav.momento(), " livre=", fav._livre, " carga=", mgr.carga.fase, " focus=", SpeechBubble.focus.size(), " serve=", lista.filter(func(x): return not fav.serve(x).is_empty()))
			# depois do primeiro (ou de um minuto), ele vai até cada um: o que se ofereceria, sem o limite de um por dia
			if (chegou >= 0.0 or t > 60.0) and int(t) % 12 == 0:
				for qid in lista:
					if vistos.has(qid):
						continue
					var d := mgr.def_of(str(QuestDB.get_quest(qid).actors.dono.npc))
					var onde = mgr.virtual_pos(d, mgr.hour())
					if onde == null:
						continue
					player.global_position = onde + Vector2(40, 0)
					await _pausa(1.5)
					t += 1.5
					if not fav.serve(qid, true).is_empty():
						vistos[qid] = snappedf(mgr.hour(), 0.1)
				player.global_position = praca
		print("MEDIDA semente ", semente, ": primeiro em ", chegou, " s (", qual, "); no 1º dia ", vistos.size(), "/", lista.size(), " ", vistos, " duracao ", t, " s")
