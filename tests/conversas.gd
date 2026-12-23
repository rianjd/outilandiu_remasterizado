extends Node
# Joga centenas de conversas de verdade (DialogueBox) com sementes diferentes e grava
# tudo em JSON, uma por linha, para tools/check_dialogos.py apontar defeitos.
#   QTD=<conversas> SEED=<semente> ARQ=<arquivo> ... res://tests/Conversas.tscn -- --saves-dir=<pasta>
#   QUEM=<id,id+id> DIAS=4: em vez disso, quatro conversas seguidas com cada um, em dias seguidos
#   FLUXO=1: em todas elas o jogador já tocou na pedra da mina (sem isso, em um terço)
#   VIDA=1: todas na mesma vida, cada uma com alguém novo, uma cidade por dia (o que um jogador ouve de verdade)
#   (id+id: os dois na mesma vida, um dia cada); PUXA=<começo do id>: prefere esta opção quando há

const VILAS := ["brasa", "brasa", "pedrafria", "vale_lua", "raiz", "brisa", "mare", "limoeiro", "areal", "forjapreta", "porto_sal", "tharion",
	"azhara", "boreal", "cinzas", "drakthar", "eterna", "kragdor", "nerath", "ravendell", "sangue", "velmora"]
const HORAS := [6.0, 10.0, 15.0, 18.5, 22.5]
const TURNOS := 7
# [relação, confiança, dias de conversa, já se apresentou, sabe o nome do jogador]
const LACOS := [[0, 0, 0, false, false], [0, 0, 0, false, false], [1, 5, 1, false, true], [5, 12, 2, true, true],
	[15, 25, 4, true, true], [35, 60, 8, true, true], [-15, 0, 2, true, true]]
# nó da missão da mina -> o que o jogador já sabe quando está nele
const MINA := [["", []], ["", []], ["mina_encontrada", []], ["ouvir_brida", ["luz_mina_velha"]], ["investigar_mina", ["luz_mina_velha", "viu_luz_mina"]],
	["decidir_mina", ["luz_mina_velha", "viu_luz_mina", "viu_livro_caixa", "mina_sombra"]]]

var world: Node2D
var mgr: NpcManager
var player: Player
var out: FileAccess

func _ready() -> void:
	if SaveManager.SAVE_DIR == SaveManager.DEFAULT_SAVE_DIR:
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(2)
		return
	_run.call_deferred()
	get_tree().create_timer(280.0).timeout.connect(func(): print("TIMEOUT"); get_tree().quit(1))

func _env(k: String, d: String) -> String:
	return OS.get_environment(k) if OS.has_environment(k) else d

func _run() -> void:
	world = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child.call_deferred(world)
	for i in 5:
		await get_tree().process_frame
	player = world.get_node("Player")
	mgr = world.npc_manager
	while not mgr.loaded:
		await get_tree().process_frame
	player.max_health = 1e6
	player.health = 1e6
	DialogueBox.pace = 0.0
	var total := int(_env("QTD", "240"))
	var base := int(_env("SEED", "1"))
	out = FileAccess.open(_env("ARQ", "/tmp/conversas.jsonl"), FileAccess.WRITE)
	if _env("QUEM", "") != "":
		for id in _env("QUEM", "").split(","):
			await _dias(id.split("+"), int(_env("DIAS", "4")), base)
		out.close()
		get_tree().quit(0)
		return
	var feitas := 0
	_vida_nova()
	for vi in VILAS.size():
		var vid: String = VILAS[vi]
		if _env("VIDA", "") != "":
			world.day_night.advance_to_hour(5.0)
		player.global_position = mgr.villages[vid].center
		for i in 90:
			await get_tree().process_frame
		for i in total * (vi + 1) / VILAS.size() - total * vi / VILAS.size():
			feitas += 1
			await _conversa(vid, base * 100000 + vi * 1000 + i)
	out.close()
	print("CONVERSAS ", feitas)
	get_tree().quit(0)

func _conversa(vid: String, s: int) -> void:
	seed(s)
	mgr._bank()._rng.seed = s
	var rng := RandomNumberGenerator.new()
	rng.seed = s
	player.global_position = mgr.villages[vid].center
	world.day_night.set_hour(HORAS[rng.randi() % HORAS.size()])
	if _env("VIDA", "") != "":
		var novos: Array = mgr.villages[vid].npcs.filter(func(x): return not mgr.states.has(x.id) or int(mgr.state(x.id).talk_days) == 0)
		var alguem: NpcDef = novos[rng.randi() % novos.size()]
		var n := mgr.force_spawn(alguem, player.global_position + Vector2(24, 0))
		n.state = mgr.state(alguem.id)
		await _joga(n, rng, {"seed": s, "apresentado": false, "sabe_jogador": false, "missao": ""})
		mgr.npcs.erase(alguem.id)
		n.queue_free()
		return
	_vida_nova()
	var mina: Array = MINA[rng.randi() % MINA.size()] if vid == "brasa" else MINA[0]
	for f in mgr.topics().facts:
		if rng.randf() < 0.12 and not str(f) in ["mina_sombra"]:
			GameData.knows[f] = {"day": 0, "from": ""}
	for f in mina[1]:
		GameData.knows[f] = {"day": 0, "from": ""}
	if mina[0] != "":
		GameData.quests["sombras_mina"] = {"status": "active", "node": mina[0], "actors": {}, "obj": {}, "node_since": 0.0, "places": {}, "count": {}, "path": [],
			"vars": {"prova": 1 if mina[0] == "decidir_mina" else 0}}
		PlayerLog.add("quest", {"quest": "sombras_mina", "node": mina[0], "text": str(QuestDB.get_quest("sombras_mina").nodes[mina[0]].text)})
	if _env("FLUXO", "") != "" or rng.randf() < 0.33:
		PlayerLog.add("interact", {"id": "monolito_fluxo", "tags": ["monolito", "fluxo"]})
	var gente: Array = mgr.villages[vid].npcs
	var d: NpcDef = gente[rng.randi() % gente.size()]
	# metade das conversas em Brasa com quem tem assunto de missão
	if vid == "brasa" and rng.randf() < 0.5:
		d = mgr.def_of(["brasa_tome", "brasa_brida", "brasa_osvaldo", "brasa_lider"][rng.randi() % 4])
	var laco: Array = LACOS[rng.randi() % LACOS.size()]
	mgr.states.erase(d.id)
	GameData.npc_states.erase(d.id)
	var npc := mgr.force_spawn(d, player.global_position + Vector2(24, 0))
	npc.state = mgr.state(d.id)
	npc.state.relation_to_player = laco[0]
	npc.state.trust = laco[1]
	npc.state.talk_days = laco[2]
	npc.state.flags = {"introduced": laco[3], "knows_player_name": laco[4], "met_player": laco[2] > 0}
	if laco[3]:
		PlayerLog.add("npc_said", {"npc": d.id, "text": "Sou %s." % d.display_name})
	await _joga(npc, rng, {"seed": s, "apresentado": laco[3], "sabe_jogador": laco[4], "missao": mina[0]})
	mgr.npcs.erase(d.id)
	npc.queue_free()

# Quatro dias seguidos com a mesma pessoa: a conversa de hoje lembra a de ontem?
func _dias(quem: PackedStringArray, dias: int, s: int) -> void:
	seed(s)
	mgr._bank()._rng.seed = s
	var rng := RandomNumberGenerator.new()
	rng.seed = s + hash(quem[0])
	_vida_nova()
	if _env("FLUXO", "") != "":
		PlayerLog.add("interact", {"id": "monolito_fluxo", "tags": ["monolito", "fluxo"]})
	for dia in dias:
		var id := quem[dia % quem.size()]
		var d := mgr.def_of(id)
		player.global_position = mgr.villages[d.village].center
		for i in 90 if dia < quem.size() else 5:
			await get_tree().process_frame
		world.day_night.set_hour(HORAS[1 + dia % 3])
		var npc := mgr.force_spawn(d, player.global_position + Vector2(24, 0))
		npc.state = mgr.state(id)
		await _joga(npc, rng, {"seed": s, "dia": dia + 1, "apresentado": false, "sabe_jogador": false, "missao": ""})
		mgr.npcs.erase(id)
		npc.queue_free()
		world.day_night.advance_to_hour(5.0)      # dorme até o dia seguinte

func _vida_nova() -> void:
	mgr.states.clear()
	GameData.npc_states = {}
	GameData.known_people = {}
	GameData.knows = {}
	GameData.quests = {}
	GameData.world_log = []
	WorldMemory.reset()
	GameData.player_tags = {}
	GameData.world_flags = {}
	GameData.discoveries = Discovery.VAZIO.duplicate(true)
	GameData.village_rep = {}
	mgr._recent_all = []

func _joga(npc: VillagerNpc, rng: RandomNumberGenerator, info: Dictionary) -> void:
	var d := npc.def
	GameData.player_log = []         # o registro tem teto; começa vazio para a leitura não perder falas
	_visto = 0
	var ctx := mgr.context(npc)
	var reg := {"npc": d.id, "nome": d.display_name, "papel": d.role, "rotulo": d.role_label, "especie": d.species, "sexo": d.sex, "vila": d.village,
		"fase": ctx.phase, "hora": mgr.hour(), "clima": ctx.weather, "bioma": ctx.biome, "relacao": ctx.relation,
		"sabe": GameData.knows.keys(), "falas": []}
	reg.merge(info)
	var dlg := mgr.dialogue
	dlg.open(npc)
	_npc(reg, dlg)
	for turno in TURNOS:
		for i in 30:
			if not dlg.is_open() or dlg.options_visible():
				break
			await get_tree().process_frame
		if not dlg.is_open():
			break
		_npc(reg, dlg)
		var ops: Array = []
		for c in dlg.choices():
			ops.append({"id": c if c is String else str(c.id), "texto": dlg._choice_label(c), "missao": c is Dictionary and c.has("quest_id"),
				"raiz": c is Dictionary and c.has("assunto"), "ponte": str(c.get("ponte", {}).get("tipo", "")) if c is Dictionary else "",
				"servico": c is Dictionary and c.has("service"), "sobre": DialogueFlow.sobre_de(c) if c is Dictionary else []})
		reg.falas.append({"quem": "opcoes", "ops": ops, "missoes": mgr.flow.missoes(npc, mgr.context(npc)).map(func(t): return str(t.id)),
			"conhece": _conhecidos(), "tipo": dlg._conversa.fala.tipo, "sobre": dlg._conversa.fala.sobre})
		# escolhe ao acaso; "Tchau" só quando não há mais nada
		var n := dlg.choices().size()
		var k := rng.randi() % maxi(1, n - 1)
		if turno == TURNOS - 1:
			k = n - 1
		var quer := ops.filter(func(o): return _env("PUXA", "") != "" and str(o.id).begins_with(_env("PUXA", "")))
		if not quer.is_empty():
			k = ops.find(quer[0])
		var c = dlg.choices()[k]
		var fala: String = mgr.topic_say(npc, c) if c is Dictionary else str(ops[k].texto)
		if fala != "":
			reg.falas.append({"quem": "jogador", "texto": fala, "id": ops[k].id, "conhece": _conhecidos()})
		dlg.choose(k)
		await get_tree().process_frame
		_npc(reg, dlg)
	_npc(reg, dlg)
	if dlg.is_open():
		dlg.close()
	if mgr.shop and mgr.shop.is_open():
		mgr.shop.close()
	await get_tree().process_frame
	out.store_line(JSON.stringify(reg))

func _conhecidos() -> Array:
	return GameData.known_people.keys()

# toda fala nova do NPC (o registro do jogador guarda todas, na ordem)
var _visto := 0
func _npc(reg: Dictionary, _dlg: DialogueBox) -> void:
	for e in GameData.player_log.slice(_visto):
		if str(e.t) == "npc_said" and str(e.d.npc) == reg.npc and not (str(e.d.text) == "Sou %s." % reg.nome):
			for i in int(e.get("x", 1)):
				reg.falas.append({"quem": "npc", "texto": str(e.d.text)})
	_visto = GameData.player_log.size()
