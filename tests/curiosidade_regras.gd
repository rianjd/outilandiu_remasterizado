extends "res://tests/fluxo_regras.gd"
# Missões dúvida: ver, anotar, perguntar, ir atrás. O olhar, a conversa (quem sabe e quem
# não sabe), o assunto que o NPC puxa, os avisos e o que sobra num save antigo.
# Chamado pelo smoke.

var olhar: ActivityLogger
var _bichos: Array = []

func regras() -> Array:
	return [ver, nao_ver, corrente, pulando, parte, vaga, retoma, avisos_um_por_vez, save_e_outra_vida]

func roda() -> void:
	olhar = mgr.world.get_node("ActivityLogger")
	var p: Node2D = mgr.world.get_node("Player")
	var onde := p.global_position
	super.roda()
	p.global_position = onde
	_camera()
	olhar._avisos.clear()
	olhar._olhou.clear()
	olhar._apanhou = -ActivityLogger.APANHOU

func jogador() -> Node2D:
	return mgr.world.get_node("Player")

func _camera() -> void:
	var c := jogador().get_viewport().get_camera_2d()
	if c:
		c.reset_smoothing()
		c.force_update_scroll()
		# sem quadro passado a tela ainda é a do lugar de antes: põe a câmera onde o jogador está
		var vp := c.get_viewport()
		vp.canvas_transform = Transform2D(0.0, c.zoom, 0.0, vp.get_visible_rect().size / 2.0 - jogador().global_position * c.zoom)

func leva(p: Vector2) -> void:
	jogador().global_position = p
	_camera()

func limpa() -> void:
	do_zero()
	GameData.knows.clear()
	olhar._avisos.clear()
	olhar._olhou.clear()
	olhar._apanhou = -ActivityLogger.APANHOU
	for b in _bichos:
		if is_instance_valid(b):
			b.free()
	_bichos.clear()
	_camera()                 # os testes andam com o jogador sem passar quadro

func sapo(p: Vector2) -> Node2D:
	var e: Enemy = mgr.world.enemy_spawner.spawn_at("sapo", p)
	e.global_position = p
	_bichos.append(e)
	return e

func duvidas() -> Array:
	return GameData.discoveries.curiosidade.keys()

func olha(vezes := 2) -> void:
	for i in vezes:
		olhar._olha()

func margem() -> Vector2:
	var v: Dictionary = Discovery.dados().curiosidade.rio_visto.ver
	return Vector2(v.x, v.y)

# Alguém de uma vila que passe na condição, com confiança para falar da terra
func gente_de(vila: String, serve: Callable) -> VillagerNpc:
	for d in mgr.living(vila):
		if serve.call(d):
			var n := mgr.force_spawn(d, centro(vila))
			_gente.append(n)
			n.state.trust = 20
			n.state.relation_to_player = 40
			return n
	return null

func ids_do_menu(n: VillagerNpc) -> Array:
	return mgr.flow.menu(n).map(func(t): return str(t.id))

func ver() -> void:
	limpa()
	var bicho := sapo(jogador().global_position + Vector2(40, 0))
	olha(1)
	ck.call("dúvida: uma olhada só não basta", duvidas().is_empty(), duvidas())
	olha(3)
	ck.call("dúvida: sapo à vista vira uma anotação e um aviso só", duvidas() == ["sapo_brejo"] and olhar._avisos == ["Descobriu: Sapo do brejo"], [duvidas(), olhar._avisos])
	ck.call("dúvida: o PlayerLog guarda o que viu e a anotação", PlayerLog.count("viu") == 1.0 and PlayerLog.count("curiosidade") == 1.0 and PlayerLog.has_tag("viu:sapo_brejo"))
	ck.call("dúvida: ver o sapo não mexe na trilha do Fluxo", Discovery.progresso().is_empty() and GameData.discoveries.descoberta.is_empty())
	bicho.free()

func nao_ver() -> void:
	limpa()
	var aqui := jogador().global_position
	var bicho := sapo(aqui + Vector2(300, 0))
	olha()
	ck.call("dúvida: longe não se vê", duvidas().is_empty())
	bicho.global_position = aqui + Vector2(60, 0)        # com parede no meio: curiosidade_prova.gd (precisa de física)
	var p = jogador()
	var tinha: Dictionary = p.equip.duplicate()
	var inv: Dictionary = p.inventory.duplicate()
	p.equip.clear()
	p.inventory.clear()
	var antes = mgr.world.interior
	var sala := Interior.new()
	sala.ambient = Color(0, 0, 0, 1)
	mgr.world.interior = sala
	olha()
	ck.call("dúvida: no escuro sem tocha não se vê", duvidas().is_empty())
	mgr.world.interior = antes
	sala.free()
	p.equip.merge(tinha, true)
	p.inventory.merge(inv, true)
	leva(margem() + Vector2(0, -40))
	mgr.world.day_night.set_hour(12.0)
	PlayerLog.hour = 12.0
	olha()
	ck.call("dúvida: de dia o rio é só rio", duvidas().is_empty())
	leva(aqui)

# ver o sapo, perguntar, ouvir a lenda, perguntar, ir à margem de noite
func corrente() -> void:
	limpa()
	PlayerLog.hour = 10.0
	var aqui := jogador().global_position
	var bicho := sapo(aqui + Vector2(40, 0))
	olha()
	bicho.free()
	var velho := gente_de("azhara", func(d): return d.age_group() == "old" and d.role != "leader")
	ck.call("dúvida: o velho de Azhara oferece a pergunta do sapo", velho != null and "f:sapo_brejo:0" in ids_do_menu(velho), ids_do_menu(velho))
	mgr.run_topic(velho, "f:sapo_brejo:0")
	ck.call("dúvida: a resposta certa abre a ponta nova, sem aviso de anotação", GameData.knows.has("rio_que_brilha") and "rio_ouvido" in duvidas()
		and olhar._avisos.size() == 1, [duvidas(), olhar._avisos])
	ck.call("dúvida: perguntar fica na matriz e no diário", GameData.world_log.any(func(e): return e.type == "perguntou" and e.data.about == "sapo_brejo")
		and PlayerLog.count("perguntou") == 1.0)
	ck.call("dúvida: a quem contou não se pergunta de volta", not "f:rio_ouvido:0" in ids_do_menu(velho), ids_do_menu(velho))
	var cura := gente_de("azhara", func(d): return d.role == "healer" and d.species == "sibilantes")
	ck.call("dúvida: a curandeira oferece a do rio", cura != null and "f:rio_ouvido:0" in ids_do_menu(cura), ids_do_menu(cura))
	mgr.run_topic(cura, "f:rio_ouvido:0")
	ck.call("dúvida: e dá a direção", GameData.knows.has("rio_onde") and "rio_onde" in duvidas(), duvidas())
	leva(margem() + Vector2(0, -40))
	mgr.world.day_night.set_hour(22.0)
	PlayerLog.hour = 22.0
	olha()
	ck.call("dúvida: de noite, na margem, ele vê a água acesa", "rio_visto" in duvidas() and "Descobriu: a água que brilha" in olhar._avisos, duvidas())
	ck.call("dúvida: três anotações e a do lugar", duvidas() == ["sapo_brejo", "rio_ouvido", "rio_onde", "rio_visto"], duvidas())
	leva(aqui)

func pulando() -> void:
	limpa()
	var aqui := jogador().global_position
	leva(margem() + Vector2(0, -40))
	PlayerLog.hour = 23.0
	olha()
	mgr.learn("rio_que_brilha")
	mgr.learn("rio_onde")
	ck.call("dúvida: quem chegou direto não anota o que pulou", duvidas() == ["rio_visto"], duvidas())
	leva(aqui)

func parte() -> void:
	limpa()
	GameData.discoveries.curiosidade["sapo_brejo"] = {"day": 5, "from": "", "vida": 1}
	var gente_toda := todos()
	var leigos := 0
	var oferecem := []
	for i in range(0, gente_toda.size(), 4):
		var d: NpcDef = gente_toda[i]
		var n := mgr.force_spawn(d, centro(d.village))
		_gente.append(n)
		n.state.relation_to_player = 40
		var ctx := mgr.context(n)
		var t: Array = mgr.flow._perguntas(n, ctx)
		if t.is_empty():
			leigos += 1
		elif mgr.flow._sabidas.is_empty():
			leigos += 1
			oferecem.append(n)
		else:
			_gente.erase(n)
			n.free()
	var fracao := float(oferecem.size()) / maxf(leigos, 1)
	ck.call("dúvida: só parte de quem não sabe oferece a pergunta", fracao > 0.12 and fracao < 0.4, [oferecem.size(), leigos])
	var um: VillagerNpc = oferecem[0]
	ck.call("dúvida: são sempre os mesmos", "f:sapo_brejo:0" in mgr.flow._perguntas(um, mgr.context(um)).map(func(t): return t.id))
	mgr.run_topic(um, "f:sapo_brejo:0")
	var outro: VillagerNpc = oferecem[1]
	ck.call("dúvida: depois de um leigo responder, os outros não oferecem no dia", mgr.flow._perguntas(outro, mgr.context(outro)).is_empty())
	dia(6)
	ck.call("dúvida: no outro dia voltam a oferecer", not mgr.flow._perguntas(outro, mgr.context(outro)).is_empty())

# 30 moradores de vilas diferentes: quem sabe responder mostra sempre a pergunta no menu
func vaga() -> void:
	limpa()
	for d in ["sapo_brejo", "rio_ouvido"]:
		GameData.discoveries.curiosidade[d] = {"day": 5, "from": "", "vida": 1}
	var vilas: Array = mgr.villages.keys()
	var vistos := 0
	var sabem := 0
	var mostram := 0
	var de_leigo := 0
	var outras := 0
	var i := 0
	while vistos < 30 and i < 400:
		var lista: Array = mgr.living(str(vilas[i % vilas.size()]))
		var passo := i / vilas.size()
		i += 1
		if passo >= lista.size():
			continue
		var d: NpcDef = lista[(passo * 7 + i) % lista.size()]
		var n := mgr.force_spawn(d, centro(d.village))
		_gente.append(n)
		n.state.relation_to_player = 40
		var ctx := mgr.context(n)
		vistos += 1
		var menu := ids_do_menu(n)
		var daqui := mgr.flow._sabidas.duplicate()
		var tem: bool = menu.any(func(x): return x.begins_with("f:sapo_brejo") or x.begins_with("f:rio_ouvido"))
		if daqui.is_empty():
			outras += 1
			de_leigo += int(tem)
		else:
			sabem += 1
			mostram += int(daqui[0] in menu)
	# os que sabem de certeza: velhos de Azhara e Maré, estalajadeiros, videntes e curandeiros
	for vila in ["azhara", "mare"]:
		for d in mgr.living(vila).filter(func(x): return x.age_group() == "old" or x.role in ["innkeeper", "healer"]):
			var n := mgr.force_spawn(d, centro(vila))
			n.state.trust = 20
			n.state.relation_to_player = 40
			var menu := ids_do_menu(n)
			if not mgr.flow._sabidas.is_empty():
				sabem += 1
				mostram += int(mgr.flow._sabidas[0] in menu)
	print("      pergunta no menu: %d/%d leigos (30 vilas), %d/%d de quem sabe" % [de_leigo, outras, mostram, sabem])
	ck.call("dúvida: quem sabe sempre mostra a pergunta no menu", sabem > 0 and mostram == sabem, [mostram, sabem])
	ck.call("dúvida: a maioria dos outros não pergunta", vistos == 30 and de_leigo < outras / 2, [de_leigo, outras, vistos])

func retoma() -> void:
	limpa()
	GameData.discoveries.curiosidade["sapo_brejo"] = {"day": 5, "from": "", "vida": 1}
	var dele: Array = mgr.living("azhara").filter(func(d): return d.role in ["villager", "farmer", "fisher", "innkeeper"])
	var gente_la := dele.slice(0, 2).map(func(d):
		var n := mgr.force_spawn(d, centro("azhara"))
		n.state.relation_to_player = 40
		return n)
	var a: VillagerNpc = gente_la[0]
	var b: VillagerNpc = gente_la[1]
	a.state.talk_days = 0
	ck.call("retoma: nunca na primeira conversa", mgr.flow._m_retoma(a, mgr.context(a)).is_empty())
	a.state.talk_days = 1
	b.state.talk_days = 1
	var m: Dictionary = mgr.flow._m_retoma(a, mgr.context(a))
	ck.call("retoma: depois, a pessoa puxa o que ele anotou", str(m.get("text", "")) != "" and m.next.size() == 2, m)
	mgr.run_topic(a, str(m.next[0]))
	ck.call("retoma: a resposta ensina a lenda", GameData.knows.has("rio_que_brilha"))
	ck.call("retoma: o mesmo assunto não volta nesta vida", mgr.flow._m_retoma(b, mgr.context(b)).is_empty())
	dia(6)
	GameData.world_flags["retomas"] = {"outro": {"day": 5, "vida": 1}}
	ck.call("retoma: há dias entre um e outro", mgr.flow._m_retoma(b, mgr.context(b)).is_empty())
	dia(7)
	ck.call("retoma: passados os dias, outro puxa", not mgr.flow._m_retoma(b, mgr.context(b)).is_empty())

func avisos_um_por_vez() -> void:
	limpa()
	var legenda := jogador().get_tree().get_first_node_in_group(Caption.GROUP) as Caption
	legenda._now = {}
	legenda._queue.clear()
	olhar.avisa("um")
	olhar.avisa("dois")
	olhar._apanhou = GameData.playtime
	olhar._poll_avisos()
	ck.call("aviso: no meio da luta, guarda", olhar._avisos.size() == 2 and legenda._queue.is_empty())
	olhar._apanhou = -ActivityLogger.APANHOU
	var bicho := sapo(jogador().global_position + Vector2(40, 0))
	bicho.target = jogador()
	ck.call("aviso: inimigo atrás dele é luta", olhar.em_luta())
	bicho.free()
	olhar._poll_avisos()
	legenda._now = {"text": "um"}
	olhar._poll_avisos()
	ck.call("aviso: um por vez", olhar._avisos == ["dois"] and legenda._queue.size() == 1, [olhar._avisos, legenda._queue.size()])
	legenda._now = {}
	legenda._queue.clear()

func save_e_outra_vida() -> void:
	limpa()
	mgr.learn("rio_que_brilha")
	GameData.discoveries = Discovery.VAZIO.duplicate(true)     # save de antes: sabia o fato, sem dúvidas
	olhar._avisos.clear()
	Discovery.calado()
	ck.call("save antigo: o que já sabia entra anotado, sem aviso", duvidas() == ["rio_ouvido"] and olhar._avisos.is_empty(), [duvidas(), olhar._avisos])
	limpa()
	var bicho := sapo(jogador().global_position + Vector2(40, 0))
	olha()
	GameData.life = 2
	olhar._avisos.clear()
	olhar._olhou.clear()
	olha()
	ck.call("reencarnação: ver de novo atualiza a vida e não avisa", olhar._avisos.is_empty() and int(GameData.discoveries.curiosidade.sapo_brejo.vida) == 2,
		GameData.discoveries.curiosidade)
	bicho.free()
