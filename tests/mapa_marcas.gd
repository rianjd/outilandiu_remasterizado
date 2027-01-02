extends Node
# "?" e "!" no mapa (Marcas.no_mapa + WorldMap). Usa as missões de teste de tests/missoes/marcas/. Sai 1 se algo falhar.
#   godot --headless --path . res://tests/MapaMarcas.tscn -- --saves-dir=<pasta nova>

const NICO := "brasa_fisher_nico"
const CAP := "t_marcas_capitulo"        # abre em conversa: ? em Nico
const DESC := "t_marcas_descoberta"     # descoberta: nunca ?
var world: Node
var player: Node2D
var mgr: NpcManager
var q: QuestSystem
var mapa: WorldMap
var ok := 0
var fail := 0

func _ready() -> void:
	if not Array(OS.get_cmdline_user_args()).any(func(a): return a.begins_with("--saves-dir=")):
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(1)
		return
	QuestDB.reload_all(true, ["res://tests/missoes/marcas/"])
	Favores.dados().ritmo.media_s = 1.0e12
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
	mapa = get_tree().root.find_children("*", "CanvasLayer", true, false).filter(func(c): return c is WorldMap)[0]
	world.enemy_spawner.spawn_timer.stop()
	player.take_damage_filter = func(_d): return false
	world.day_night.freeze_hour = 10.0
	world.day_night.set_hour(10.0)
	GameData.quests.clear()
	GameData.world_flags["favores"] = {"dia": mgr.day_number()}     # um por dia: os favores de Brasa não entram
	await _pausa(1.0)
	await _perto()
	await _longe()
	await _missoes()
	_check("todas as regras rodaram", ok + fail >= 17, ok + fail)
	print("MAPA-MARCAS ", ok, " OK ", fail, " FAIL")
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

# o mapa como ele abre: os sinais da missão / da pessoa
func _sinais(m: String, qid: String) -> Array:
	mapa._marca_gente()
	return mapa._sinais.filter(func(s): return s.m == m and s.qid == qid)

func _revela(tudo: bool) -> void:
	mapa._seen_img.fill(Color.WHITE if tudo else Color.BLACK)

func _casa() -> Vector2:
	return mgr.door_of(mgr.def_of(NICO).building)

func _perto() -> void:
	_revela(true)
	player.global_position = mgr.villages["brasa"].center
	await _pausa(0.6)
	var n := mgr.force_spawn(mgr.def_of(NICO), player.global_position + Vector2(40, 0))
	n.position = player.global_position + Vector2(40, 0)
	var s := _sinais("?", CAP)
	_check("pessoa à vista: ? no ponto exato", s.size() == 1 and s[0].r == 0.0 and s[0].world.distance_to(n.global_position) < 1.0 and not s[0].anel, s)
	_check("o mapa mostra como ponto que se pode clicar", mapa.features().any(func(f): return f.kind == "sinal" and f.qid == CAP))
	_check("quem o jogador não conhece fica sem nome", not s.is_empty() and (s[0].name == "alguém") == (not mgr.knows_name(NICO)), s)
	_check("descoberta não ganha ?", _sinais("?", DESC).is_empty())
	Settings.marcas = false
	mapa._marca_gente()
	_check("opção desligada: nenhum sinal", mapa._sinais.is_empty(), mapa._sinais)
	Settings.marcas = true

func _longe() -> void:
	player.global_position = mgr.villages["brasa"].center + Vector2(6000, 0)
	await _pausa(1.5)
	_check("longe, o corpo saiu do mundo", not is_instance_valid(mgr.npcs.get(NICO)))
	var ponto := _casa() + Vector2(50, 30)
	var reg := {"t": mgr.abs_hour() - 1.0, "bloco": "", "pos": ponto, "alvo": Vector2.INF, "anda": false, "dentro": "", "porta": ""}
	mgr.paradeiro.vistos[NICO] = reg
	var t := Time.get_ticks_msec()
	var s := _sinais("?", CAP)
	print("       no_mapa: ", Time.get_ticks_msec() - t, " ms")
	_check("visto há pouco: ponto exato onde foi visto", s.size() == 1 and s[0].r == 0.0 and s[0].world == ponto, s)
	reg.t = mgr.abs_hour() - 30.0
	s = _sinais("?", CAP)
	_check("visto há muito: círculo na casa", s.size() == 1 and s[0].r > 0.0 and s[0].anel and s[0].world.distance_to(_casa()) <= s[0].r, [s, _casa()])
	mgr.paradeiro.vistos.erase(NICO)
	s = _sinais("?", CAP)
	_check("nunca visto, casa em lugar revelado: círculo", s.size() == 1 and s[0].r > 0.0, s)
	_revela(false)
	mapa._marca_gente()
	_check("lugar não visto: nada", mapa._sinais.is_empty(), mapa._sinais)
	mgr.paradeiro.vistos[NICO] = reg
	reg.t = mgr.abs_hour()
	_check("nem quem foi visto, se o papel não mostra o lugar", _sinais("?", CAP).is_empty())
	_revela(true)

func _missoes() -> void:
	q.start(CAP, null, "", {"silent": true, "unknown": true})
	_check("missão ainda desconhecida: sem marca", _sinais("!", CAP).is_empty() and _sinais("?", CAP).is_empty(), mapa._sinais)
	q.state(CAP).unknown = false
	var s := _sinais("!", CAP)
	_check("missão ativa, visto há pouco: ! no ponto exato", s.size() == 1 and s[0].r == 0.0, s)
	mgr.paradeiro.vistos.erase(NICO)
	s = _sinais("!", CAP)
	var areas := q.search_areas(CAP)
	_check("sem ponto: ! no meio dos círculos que o mapa já faz, sem círculo novo", not areas.is_empty() and s.size() == areas.size() \
		and s.all(func(x): return not x.anel and x.r > 0.0 and areas.any(func(a): return a.world == x.world)), [s, areas])
	var ator: Dictionary = QuestDB.get_quest(DESC).actors.dono
	var antes: String = ator.npc
	ator.npc = NICO
	q.start(DESC, null, "", {"silent": true})
	mgr.paradeiro.vistos[NICO] = {"t": mgr.abs_hour(), "bloco": "", "pos": _casa(), "alvo": Vector2.INF, "anda": false, "dentro": "", "porta": ""}
	_check("duas missões na mesma pessoa: cada uma tem o seu !", _sinais("!", CAP).size() == 1 and _sinais("!", DESC).size() == 1, mapa._sinais)
	mapa._sinais.append({"m": "?", "world": _casa(), "r": 0.0, "anel": false, "qid": "x", "name": "x"})
	mapa.center_on(_casa())
	var g := mapa.grupos_de_sinais(mapa.features())
	var aqui := g.filter(func(x): return x.at.distance_to(mapa.to_view(_casa())) < 1.0)
	_check("no mesmo lugar viram um grupo: um ! e um ? lado a lado", aqui.size() == 1 and aqui[0].sinais == ["!", "?"], g)
	GameData.quests.clear()
	_check("acabada a missão, o ! sai", _sinais("!", CAP).is_empty() and _sinais("!", DESC).is_empty(), mapa._sinais)
	ator.npc = antes
