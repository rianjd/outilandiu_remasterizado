extends Node
# Medidor da memória do mundo: segue fatos de ponta a ponta e imprime só totais.
# Não muda o jogo. Rodar: rodar.sh cena res://tests/Memoria.tscn (linhas "MEM ...").

var world: Node2D
var mgr: NpcManager
var dir: WorldDirector
var player: Node2D
var home := "brasa"

func _ready() -> void:
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(2)
		return
	get_tree().create_timer(280.0).timeout.connect(func(): print("MEM TIMEOUT"); get_tree().quit(1))
	_run.call_deferred()

func p(label: String, v = "") -> void:
	print("MEM ", label, "  ", v)

# Mundo sem passado: cada cena começa daqui
func limpa() -> void:
	for f in ["npc_states", "known_people", "world_flags", "player_counts", "player_tags",
			"village_sim", "village_rep", "village_grave", "knows"]:
		(GameData.get(f) as Dictionary).clear()
	for id in GameData.world_actors.keys():
		GameData.world_actors.erase(id)
		mgr.remove_world_actor(str(id))
	GameData.world_log.clear()
	GameData.player_log.clear()
	GameData.world_log_seq = 0
	mgr.states.clear()
	mgr.link_people()
	mgr.crimes.clear()
	mgr._hostile_until = 0
	for id in mgr.npcs.keys():
		if is_instance_valid(mgr.npcs[id]):
			mgr.npcs[id].free()
	mgr.npcs.clear()

func dia(n: int) -> void:      # vai para o dia n, 10 h
	var dn = world.day_night
	GameData.clock_offset += (n - mgr.day_number()) * 24.0
	dn.set_hour(10.0)

func gente(vid := "") -> Array:
	var out := []
	for v in mgr.villages:
		if vid == "" or v == vid:
			out.append_array(mgr.villages[v].npcs)
	return out

# {vila: quantos sabem} de um evento, e quantos "sabem" pelo índice
func quem_sabe(ev: Dictionary, today: int) -> String:
	var por := {"casa": 0, "aliadas": 0, "resto": 0}
	var idx := {"casa": 0, "aliadas": 0, "resto": 0}
	for d in gente():
		var k: String = "casa" if d.village == home else ("aliadas" if WorldMemory.allied(home, d.village) else "resto")
		if WorldMemory.knows(d, ev, today * 24.0 + 10.0): por[k] += 1
		if int(WorldMemory.known_counts(d, today * 24.0 + 10.0).get(ev.type, 0)) > 0: idx[k] += 1
	return "log %s | indice %s" % [por.values(), idx.values()]

func segue(nome: String, tipo: String, dias := [0, 1, 2, 3, 30, 100]) -> void:
	var evs := GameData.world_log.filter(func(e): return e.type == tipo)
	if evs.is_empty():
		p(nome, "NADA gravado do tipo " + tipo)
		return
	var ev: Dictionary = evs[0]
	p(nome, "%s lugar=%s viram=%d" % [tipo, ev.place, ev.w.size()])
	for d in dias:
		p("   dia +%d" % d, quem_sabe(ev, int(ev.day) + d))

func poe(lista: Array, centro: Vector2) -> Array:
	var out := []
	for i in lista.size():
		var n: VillagerNpc = mgr.force_spawn(lista[i], centro + Vector2(26 * (i % 4), 26 * (i / 4)))
		n.set_process(false)
		n.set_physics_process(false)
		out.append(n)
	return out

func _run() -> void:
	world = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(world)
	mgr = world.npc_manager
	player = world.get_node("Player")
	while not mgr.loaded or not mgr.ready_for_game:
		await get_tree().process_frame
	for i in 30:
		await get_tree().process_frame
	dir = world.get_node("WorldDirector")
	for n in [mgr, dir, world.get_node("EnemySpawner"), player]:
		n.process_mode = Node.PROCESS_MODE_DISABLED
	for e in get_tree().get_nodes_in_group("enemies"):
		e.queue_free()
	await get_tree().process_frame
	p("mundo", "%d npcs, %d vilas" % [gente().size(), mgr.villages.size()])
	fatos()
	silencio_e_lugar()
	comentarios()
	mortos()
	mundo_vivo()
	custo()
	await get_tree().process_frame
	get_tree().quit(0)

func centro() -> Vector2:
	return mgr.villages[home].center

# 1. roubo visto, roubo sem testemunha, ajuda, morte, promessa quebrada
func fatos() -> void:
	var ds := gente(home).filter(func(d): return d.role not in ["guard", "leader"])
	limpa(); dia(10)
	var v: VillagerNpc = poe([ds[0]], centro())[0]
	mgr.try_steal(v, 0.99)
	mgr.crimes[0].until = 0
	mgr._update_crimes()
	p("ROUBO PEGO", "rep=%d fama=%s" % [NpcManager.rep_of(home), WorldMemory.fame(gente(home).filter(func(d): return not WorldMemory.is_seer(d))[3], mgr.abs_hour()).score])
	segue("roubo pego", "theft")
	for d in [0, 1, 7, 8, 100]:
		dia(10 + d)
		var ctx := mgr.context(v)
		p("   vítima +%d" % d, "relacao=%s rep=%s lembra=%s comenta='%s' na rua='%s'" % [ctx.relation, ctx.rep, ctx.remembers,
			mgr.memory_remark(v), mgr.deed_line(v)])
	# roubo sem ninguém ver: a vítima à noite, sozinha
	limpa(); dia(10)
	v = poe([ds[0]], centro())[0]
	mgr.try_steal(v, 0.0)
	p("ROUBO SEM TESTEMUNHA", "viu=%s fama aqui=%s" % [GameData.world_log.map(func(e): return [e.type, e.w]), WorldMemory.fame(gente(home).filter(func(d): return not WorldMemory.is_seer(d))[3], mgr.abs_hour())])
	segue("sem testemunha", "crime_unseen")
	dia(11)
	p("   vítima comenta", "'%s' evento da vila='%s'" % [mgr.memory_remark(v), mgr._village_event(v)])
	# ajuda
	limpa(); dia(10)
	v = poe([ds[0]], centro())[0]
	v.state.flags["request"] = {"item": 1, "qty": 0}
	player.collect_item(1)
	v.state.flags["request"] = {"item": 1, "qty": 1}
	p("AJUDA", "moedas=%d rep=%d memoria do npc=%s" % [mgr.complete_request(v), NpcManager.rep_of(home), v.state.memory])
	segue("ajuda", "helped")
	for i in 20:
		mgr.on_talked(v)
	p("   20 conversas depois", "ajuda ainda na memória do npc: %s; tipos=%s" % [v.state.memory.any(func(m): return m.type == "player_helped"), v.state.memory.size()])
	# morte de morador pelo jogador, sem ninguém ver
	limpa(); dia(10)
	v = poe([ds[0]], centro())[0]
	v.state.health = 0.0
	v.state.alive = false
	mgr.on_npc_down(v, true)
	p("MORTE SEM TESTEMUNHA", "tipos=%s crimes pendentes=%d rep=%d fama=%s" % [GameData.world_log.map(func(e): return [e.type, e.w.size()]), mgr.crimes.size(), NpcManager.rep_of(home), WorldMemory.fame(gente(home).filter(func(d): return not WorldMemory.is_seer(d))[3], mgr.abs_hour())])
	segue("morte sem testemunha", "npc_dead")
	mgr.npcs.erase(ds[0].id)
	var o: VillagerNpc = poe([ds[1]], centro() + Vector2(900, 0))[0]
	p("   vizinho, mesma hora", mgr._person_where_entry(o, ds[0].id, mgr.context(o)).text)
	for d in [0, 1, 30, 100]:
		dia(10 + d)
		var c2 := mgr.context(o)
		p("   vizinho +%d" % d, "rua='%s' conversa='%s' sobre a vila='%s'" % [mgr.deed_line(o), mgr.memory_remark(o), mgr.event_line(o, c2)])
	# promessa quebrada: pedido aceito e largado; missão abandonada
	limpa(); dia(10)
	v = poe([ds[0]], centro())[0]
	mgr.apply_effects(v, {"promete": "cerca"})
	var antes: Dictionary = v.state.to_dict()
	dia(40)
	p("PROMESSA", "30 dias depois o pedido segue igual: %s" % [v.state.flags.get("request")])
	mgr.apply_effects(v, {"cancel_request": true})
	p("   largou o pedido", "relacao %d->%d confianca %d->%d eventos=%d registro=%d" % [antes.relation_to_player, v.state.relation_to_player,
		antes.trust, v.state.trust, GameData.world_log.size(), GameData.player_log.size()])
	var q: Node = mgr.quests
	QuestDB.reload_all(true)
	for qid in QuestDB.all():
		var l0 := GameData.player_log.size()
		var m0 := GameData.world_log.size()
		var r0: Dictionary = GameData.village_rep.duplicate()
		q.start(qid)
		var ini := str(q.status(qid))
		q.abandon(qid)
		p("   missão %s" % qid, "%s -> %s | matriz +%d, registro +%d, reputação mudou=%s" % [ini, q.status(qid), GameData.world_log.size() - m0, GameData.player_log.size() - l0, r0 != GameData.village_rep])
	QuestDB.reload_all(false)
	GameData.quests.clear()

# 2. testemunha calada; feito fora do limite da vila
func silencio_e_lugar() -> void:
	limpa(); dia(10)
	var ds := gente(home).filter(func(d): return d.role not in ["guard", "leader"])
	var l := poe([ds[0], ds[1]], centro())
	for i in 40:      # até a testemunha ver
		l[0].state.flags.erase("robbed_day")
		mgr.try_steal(l[0], 0.0)
		if not mgr.crimes.is_empty():
			break
	GameData.world_log = GameData.world_log.filter(func(e): return e.type == "theft")
	for w in l:
		w.state.health = 0.0
		w.state.alive = false
	mgr._update_crimes()
	p("TESTEMUNHA CALADA", "denúncia pendente=%d rep=%d" % [mgr.crimes.size(), NpcManager.rep_of(home)])
	segue("testemunha calada", "theft", [1])
	limpa(); dia(10)
	var r: Vector2 = Vector2(centro())
	while WorldMemory.place_at(r).id == home:
		r.x += 8.0
	WorldMemory.record("saved_npc", {"npc": ds[0].id}, r + Vector2(16, 0), 10, 10.0, [ds[0].id, ds[1].id])
	p("SALVOU 2 PASSOS FORA DA VILA", "raio=%d px" % int(r.x - centro().x))
	segue("fora da vila", "saved_npc", [1, 3, 30])
	limpa(); dia(10)
	for i in 3:
		mgr.record_event("kill", {"enemy": "ogre", "by": "guard"}, centro())
	dia(11)
	var n: VillagerNpc = poe([ds[0]], centro())[0]
	p("GUARDA MATOU 3 OGROS", "npc diz ao jogador: '%s'" % mgr.deed_line(n))
	var alheia := gente().filter(func(d): return d.village != home and not WorldMemory.allied(home, d.village))
	limpa(); dia(10)
	WorldMemory.record("theft", {"npc": ds[0].id}, centro(), 10, 10.0, [ds[0].id])
	var f := WorldMemory.fame(alheia[0], mgr.abs_hour())
	p("FAMA NA HORA, VILA SEM LIGAÇÃO", "%s: %s; sabe do fato pela matriz: %s" % [alheia[0].village, f, WorldMemory.knows(alheia[0], GameData.world_log[0], 250.0)])

# 3. quanto do que o NPC sabe chega à boca dele
func comentarios() -> void:
	var ds := gente(home)
	for com_mundo in [false, true]:
		limpa(); dia(100)
		seed(1)
		var rng := RandomNumberGenerator.new()
		rng.seed = 5
		dir.sim_state(home, 99)
		var l := poe(ds, centro())
		var sabia := 0
		var falou := 0
		var frases := {}
		var textos := {}
		var rua := 0
		var trocou := 0
		var exemplo := ''
		for d in 30:
			var today := 100 + d
			dia(today)
			if com_mundo:
				dir.simulate(home, today, today)
			if d % 2 == 0:       # o jogador faz algo que vira assunto dia sim, dia não
				WorldMemory.record(["kill", "saved_npc", "quest_done", "crime_reported"][(d / 2) % 4],
					{"enemy": "ogre", "npc": ds[0].id}, centro(), today, 9.0, [ds[1].id])
			for n in l:
				# conversa com cada um a cada ~5 dias, como quem joga
				if not n.state.alive or rng.randf() > 0.2: continue
				var novos := mgr._deeds(n, true)
				if novos.is_empty(): continue
				sabia += 1
				var lt: Array = WorldMemory.known(n.def, mgr.abs_hour())
				var ult: Dictionary = {}
				var disse := mgr.memory_remark(n)
				if disse != "": falou += 1
				if str(ult.get("type", "")) == "world_event" and disse != "":
					trocou += 1
					exemplo = "%s -> '%s'" % [WorldDirector.event_text(ult), disse]
				var ctx := mgr.context(n)
				var sd := mgr.street_deed(n)
				if not sd.is_empty():
					rua += 1
					frases[sd.type] = int(frases.get(sd.type, 0)) + 1
					var tx := mgr.deed_line(n)
					textos[tx] = int(textos.get(tx, 0)) + 1
		p("COMENTA O JOGADOR, acontecimentos da vila=%s" % com_mundo, "tinha assunto novo %d vezes, falou %d (%d%%)" % [sabia, falou, 100 * falou / maxi(sabia, 1)])
		p("   acontecimento da vila comentado como feito do jogador", "%d vezes; ex.: %s" % [trocou, exemplo])
		p("   fala de rua", "%d vezes, frases diferentes=%d, por tipo=%s" % [rua, textos.size(), frases])
	# cada tipo sozinho: vira fala na conversa? na rua?
	var tab := {}
	for t in WorldMemory.MATRIX_TYPES:
		limpa(); dia(10)
		var data := {"enemy": "ogre", "npc": "x", "village": home}
		if t == "npc_dead": data["by"] = "player"
		if t == "crime_unseen": data["by"] = "unknown"
		if t == "crime_unseen": data.merge({"reason": "kill_npc", "suspect": "player"})
		data["npc"] = ds[9].id
		WorldMemory.record(t, data, centro(), 10, 9.0, [ds[8].id])
		dia(13)
		var conv := 0
		var tipo_rua := ""
		for n in poe(ds.slice(0, 8), centro()):
			if mgr.memory_remark(n) != "": conv += 1
			tipo_rua = str(mgr.street_deed(n).get("type", ""))
		tab[t] = "%d/%d%s" % [conv, mini(8, ds.size()), " +rua" if tipo_rua != "" else ""]
	p("POR TIPO: conversa (+rua)", tab)
	# salvar e carregar: repete o comentário?
	limpa(); dia(10)
	WorldMemory.record("kill", {"enemy": "ogre"}, centro(), 10, 9.0, [ds[0].id])
	dia(11)
	var n0: VillagerNpc = poe([ds[0]], centro())[0]
	var a := mgr.memory_remark(n0)
	var b := mgr.memory_remark(n0)
	mgr.commit(n0.state)
	var j = JSON.parse_string(JSON.stringify(GameData.npc_states))
	GameData.npc_states.clear()
	GameData.npc_states.merge(j)
	mgr.states.clear()
	n0.state = mgr.state(ds[0].id)
	p("REPETE DEPOIS DE CARREGAR", "1a='%s' 2a='%s' depois de carregar='%s'" % [a, b, mgr.memory_remark(n0)])

# 4. mortos
func mortos() -> void:
	limpa(); dia(100)
	var ds := gente(home)
	# metade dos moradores morta pelo jogador; o mundo ainda escolhe os mortos?
	var mortos_ids := {}
	for i in range(0, ds.size(), 2):
		if ds[i].role == "leader": continue
		mgr.die(ds[i].id, "player")
		mortos_ids[ds[i].id] = true
	dir.sim_state(home, 100)
	var tot := 0
	var morto := 0
	var tipos := {}
	for d in 100:
		for ev in dir.simulate(home, 101 + d, 101 + d):
			if str(ev.data.actor) == "": continue
			tot += 1
			if mortos_ids.has(ev.data.actor):
				morto += 1
				tipos[ev.data.event] = int(tipos.get(ev.data.event, 0)) + 1
	p("MORTO QUE AGE", "%d de %d acontecimentos com alguém morto pelo jogador (%d de %d mortos): %s" % [morto, tot, mortos_ids.size(), ds.size(), tipos])
	# {about_name} cita morto?
	var vivo: NpcDef = ds.filter(func(d): return not mortos_ids.has(d.id))[0]
	var n: VillagerNpc = poe([vivo], centro())[0]
	var nomes := {}
	for id in mortos_ids: nomes[mgr.def_of(id).display_name] = true
	var c := 0
	for i in 200:
		if nomes.has(mgr.fill(n, "{about_name}")): c += 1
	p("   fofoca com nome sorteado", "%d de 200 citam morto como vivo" % c)
	# morte pelo mundo de quem dá missão, antes da missão; depois ressuscita?
	limpa(); dia(10)
	GameData.quests.clear()
	var alvo := ""
	for spec in QuestDB.get_quest("sombras_mina").get("actors", {}).values():
		if spec is Dictionary and spec.has("npc") and mgr.def_of(str(spec.npc)):
			alvo = str(spec.npc)
			break
	var prot := mgr.is_quest_essential(alvo)
	mgr.kill_by_world(alvo, "wounds")
	mgr.quests.start("sombras_mina")
	mgr.ensure_essential_state(alvo)
	p("RESSUSCITA", "%s protegido antes da missão=%s; morto dia 10, missão começa: vivo=%s, flags.dead=%s, person_dead=%s" % [alvo, prot, mgr.state(alvo).alive, mgr.state(alvo).flags.get("dead"), mgr._person_dead(alvo)])
	GameData.quests.clear()
	# morte pelo mundo: o que a vila sabe
	limpa(); dia(10)
	var x: NpcDef = ds.filter(func(d): return d.role == "villager")[0]
	mgr.kill_by_world(x.id, "monster")
	WorldMemory.record("world_event", {"event": "npc_died", "tag": "npc_died", "actor": x.id, "actor_name": x.display_name, "dead": true}, centro(), 10, 9.0)
	dia(11)
	var com_nome := 0
	var pedidas := 0
	var falas := {}
	var l := poe(ds.filter(func(d): return d.id != x.id), centro())
	for i in 60:
		for m in l:
			var tx := mgr.event_line(m, mgr.context(m))
			if tx == "": continue
			pedidas += 1
			falas[tx] = 1
			if tx.contains(x.display_name): com_nome += 1
	p("LUTO", "%d falas pedidas, %d dizem quem morreu; frases distintas=%d" % [pedidas, com_nome, falas.size()])
	var gente_viva := {}
	for m in ds: gente_viva[m.display_name] = true
	var re := RegEx.create_from_string("\\b(?:o|a|do|da|O|A) (\\p{Lu}\\p{L}+)")
	var nomeiam := []
	for tx in falas:
		var r := re.search(tx)
		if r and r.get_string(1) != x.display_name:
			nomeiam.append(tx + (" [VIVO]" if gente_viva.has(r.get_string(1)) else " [NAO EXISTE NA VILA]"))
	p("   morto=%s; frases que dão outro nome=%d" % [x.display_name, nomeiam.size()], nomeiam.slice(0, 8))
	# parente em vila sem ligação: soube da morte?
	var longe := gente().filter(func(d): return d.village != home and not WorldMemory.allied(home, d.village) and not WorldMemory.is_seer(d))[0] as NpcDef
	longe.bonds = {x.id: {"kind": "irmão"}}
	mgr.link_people()
	WorldMemory.record("npc_dead", {"npc": x.id, "by": "player"}, centro(), 10, 9.0, [l[1].def.id])
	var soube: Dictionary = WorldMemory.heard(GameData.world_log[-1])
	var outros := gente(longe.village).filter(func(d): return d != longe and soube.has(d.id))
	var sabe_irmao := [float(soube.get(longe.id, INF)) - 249.0, "%.0f" % (float(outros.map(func(d): return soube[d.id]).min()) - 249.0) if outros else "nunca"]
	p("PARENTE EM OUTRA VILA", "horas até o irmão saber=%.0f; até alguém sem laço na vila dele=%s" % sabe_irmao)
	longe.bonds = {}
	var lider := mgr.leader_of(home)
	if lider:
		mgr.die(lider.id, "player")
		p("LÍDER MORTO", "leader_of ainda devolve ele: %s" % (mgr.leader_of(home) == lider))

# 5. mundo sem o jogador: 100 dias parado numa vila, e volta às outras
func mundo_vivo() -> void:
	limpa(); dia(100)
	var tipos := {}
	var fx := {"mortos": 0, "nasceram": 0, "feridos": 0, "visitas": 0, "roubos": 0}
	var vilas := mgr.villages.keys()
	for vid in vilas:
		dir.sim_state(vid, 100)
	var n := 0
	for d in 100:
		for vid in vilas:
			for ev in dir.simulate(vid, 101 + d, 101 + d):
				n += 1
				tipos[ev.data.event] = int(tipos.get(ev.data.event, 0)) + 1
				if ev.data.get("dead", false): fx.mortos += 1
				if ev.data.has("baby"): fx.nasceram += 1
				if ev.data.get("injured", false): fx.feridos += 1
				if ev.data.has("visitor"): fx.visitas += 1
				if ev.data.get("stolen", false): fx.roubos += 1
	p("MUNDO VIVO se o jogador vivesse 100 dias em CADA vila", "%d acontecimentos em %d vilas = %.2f por vila/dia; %s" % [n, vilas.size(), n / 100.0 / vilas.size(), fx])
	p("   tipos", tipos)
	p("   com 2 pessoas envolvidas", GameData.world_log.filter(func(e): return e.data.has("actor2") or e.data.has("other")).size())
	p("   log depois disso", "%d eventos guardados; dia mais velho=%d (hoje 200)" % [GameData.world_log.size(), int(GameData.world_log[0].day)])
	# jogo de verdade: fica 100 dias em casa, visita as outras no fim
	limpa(); dia(100)
	for vid in vilas:
		dir.sim_state(vid, 100)
	var em_casa := 0
	for d in 100:
		em_casa += dir.simulate(home, 101 + d, 101 + d).size()
	var fora := {}
	for vid in vilas:
		if vid != home:
			fora[vid] = dir.simulate(vid, 101, 200, true).size()
	p("   100 dias em %s" % home, "%d lá; nas outras, ao chegar: %s" % [em_casa, fora])
	# casas: quantos moradores cabem e quantos há
	var caps := {}
	var res := {}
	for b in mgr.buildings.values():
		if b.use in NpcManager.HOME_USES:
			caps[b.cap] = int(caps.get(b.cap, 0)) + 1
			res[b.residents.size()] = int(res.get(b.residents.size(), 0)) + 1
	p("CASAS", "por vagas=%s por moradores=%s" % [caps, res])
	# crime grave some da memória da justiça?
	limpa(); dia(10)
	var ds := gente(home)
	WorldMemory.record("crime_reported", {"reason": "kill_npc", "witnesses": []}, centro(), 10, 9.0, [ds[0].id])
	for i in 599:
		WorldMemory.record("kill", {"enemy": "ogre", "by": "guard"}, centro() + Vector2(4000, 0), 11, 9.0)
	var j: Justice = mgr.justice
	j._vid = home
	var antes := j._killed_here()
	WorldMemory.record("kill", {"enemy": "ogre", "by": "guard"}, centro() + Vector2(4000, 0), 11, 9.0)
	p("LIMITE DE 600", "assassinato visto pelo juiz com 600 eventos=%s, com 601=%s; a vila ainda sabe=%s" % [antes, j._killed_here(), WorldMemory.known_counts(ds[0], 480.0).has("crime_reported")])

# 6. custo: tempo de consulta e tamanho do save
func kb(o) -> float:
	return JSON.stringify(o).length() / 1024.0

func ms(vezes: int, f: Callable) -> float:
	var t := Time.get_ticks_usec()
	for i in vezes: f.call()
	return (Time.get_ticks_usec() - t) / 1000.0 / vezes

func custo() -> void:
	for dias in [30, 100]:
		limpa()
		var todos := gente()
		var rng := RandomNumberGenerator.new()
		rng.seed = 3
		var texto := "Rapaz, a mina velha anda com luz de noite, e o Osvaldo jura que ouviu passos lá dentro."
		for d in dias:
			PlayerLog.day = d
			for i in 12:    # abates por dia
				WorldMemory.record("kill", {"enemy": "ogre"}, centro() + Vector2(rng.randf_range(-6000, 6000), 0), d, 9.0, [todos[rng.randi() % todos.size()].id])
			for i in 2:
				WorldMemory.record("world_event", {"event": "npc_injured", "tag": "monster_attack", "tone": "negative", "actor": "brasa_x", "actor_name": "Fulano", "injured": true}, centro(), d, 9.0)
			for i in 15:    # conversas por dia: 4 falas cada
				var de: NpcDef = todos[rng.randi() % todos.size()]
				var s := mgr.state(de.id)
				if s.asked.size() < 12: s.mark_asked("topico_%d" % (rng.randi() % 40), d)
				s.flags.merge({"talked_day": d, "met_player": true, "introduced": true, "remarked": range(20)}, true)
				s.remember({"type": "talked", "day": d})
				mgr.commit(s)
				for k in 4:
					GameData.playtime += 5.0
					PlayerLog.add("npc_said", {"npc": de.id, "text": texto + str(rng.randi())})
			for i in 60:    # resto: itens, dano, lugares, golpes
				GameData.playtime += 5.0
				PlayerLog.add("got_item", {"item": rng.randi() % 60, "k": rng.randi()})
		var partes := {}
		for f in ["world_log", "player_log", "player_counts", "player_tags", "npc_states"]:
			partes[f] = snappedf(kb(GameData.get(f)), 0.1)
		var tudo: Dictionary = GameData.to_dict()
		var txt := JSON.stringify(tudo, "\t")
		var t := Time.get_ticks_usec()
		JSON.stringify(GameData.to_dict(), "\t")
		p("SAVE %d dias" % dias, "%s KB; arquivo=%d KB; montar o texto=%.0f ms; npcs conhecidos=%d; registro=%d/%d; matriz=%d/%d (dia mais velho %d)" % [partes,
			txt.length() / 1024, (Time.get_ticks_usec() - t) / 1000.0, GameData.npc_states.size(), GameData.player_log.size(), PlayerLog.MAX_ENTRIES,
			GameData.world_log.size(), WorldMemory.MAX_EVENTS, int(GameData.world_log[0].day)])
	dia(100)
	var ds := gente(home)
	var n: VillagerNpc = poe([ds[0]], centro())[0]
	var ult: NpcDef = gente()[-1]
	# a rede: calcular do zero o caminho de cada fato; e o quadro, com tudo pronto
	var evs: Array = GameData.world_log
	var pior := 0.0
	WorldMemory.reset()
	var t0 := Time.get_ticks_usec()
	for ev in evs:
		var t1 := Time.get_ticks_usec()
		WorldMemory.heard(ev)
		pior = maxf(pior, (Time.get_ticks_usec() - t1) / 1000.0)
	p("REDE", "%d fatos: %.1f ms ao todo, uma vez, ao carregar; pior fato %.2f ms" % [evs.size(), (Time.get_ticks_usec() - t0) / 1000.0, pior])
	WorldMemory.reset()
	p("REDE morte", "%.2f ms" % ms(1, func(): WorldMemory.heard(evs[-1]); WorldMemory.person_died(ds[5].id, 100 * 24.0)))
	p("DIA NOVO ms", ms(3, func(): mgr.new_day(100)))
	for n2 in mgr.npcs.values(): n2.set_process(false)
	p("TICK ms (4 por segundo)", ms(40, func(): mgr._tick()))
	p("TEMPO ms", "known frio=%.3f pronto=%.4f context=%.3f def_of(ultimo)=%.4f abrir conversa=%.2f registrar fala=%.3f" % [
		ms(50, func(): WorldMemory._views.clear(); WorldMemory.known(ds[0], 2410.0)),
		ms(200, func(): WorldMemory.known(ds[0], 2410.0)),
		ms(30, func(): mgr.context(n)), ms(200, func(): mgr.def_of(ult.id)),
		ms(10, func(): mgr.flow.abre(n)),
		ms(30, func(): PlayerLog.add("npc_said", {"npc": ds[0].id, "text": "Uma fala qualquer sem nome " + str(randi())}))])
	# save de antes desta mudança: campos que faltam, campos que sumiram
	var velho: Dictionary = JSON.parse_string(JSON.stringify(GameData.to_dict()))
	for k in ["village_grave", "rep_day"]: velho.erase(k)
	velho["world_tally"] = {"brasa": {"kill": {"n": 2, "first": 1, "last": 2, "w": 0, "days": {}}}}
	velho["player_fame"] = {"brasa": {"good": 2.0}}
	velho["npcs"][ds[0].id] = {"npc_id": ds[0].id, "alive": true, "flags": {"remarked": [1.0, 2.0], "request": {"item": 15.0, "qty": 1.0}, "dead": false},
		"memory": [{"type": "talked", "day": 3.0}, {"type": "player_helped", "item": 1.0, "qty": 1.0, "time": 5.0}]}
	velho["npcs"][ds[1].id] = {"npc_id": ds[1].id, "alive": false, "flags": {"dead": true, "dead_day": 4.0}}
	GameData.apply_dict(velho)
	mgr.states.clear()
	mgr.link_people()
	mgr.new_day(mgr.day_number())
	n.state = mgr.state(ds[0].id)
	var fala: Dictionary = mgr.flow.abre(n)
	p("SAVE ANTIGO", "abre=%s morto continua morto=%s pedido ganhou data=%s abertura='%s'" % [GameData.world_log.size() > 0, not mgr.is_alive(ds[1].id),
		n.state.flags.request.has("day"), fala.text])
