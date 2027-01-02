extends Node
# Continuidade dos moradores (docs/systems/CONTINUIDADE.md): ninguém surge nem
# some na tela, medido a cada quadro em Brasa, e os quatro casos do usuário.
#   godot --headless --path . res://tests/Continuidade.tscn -- --saves-dir=<pasta nova> [--medir]
# --medir: só a caminhada e o tempo por quadro em Tharion (serve no código antigo).

const V := "brasa"
const PASSO := 120.0       # px/s do jogador na caminhada
var world: Node
var player: Node2D
var mgr: NpcManager
var ok := 0
var fail := 0
var _antes := {}           # instância -> [na tela, na porta, quem, onde, desenhado]
var _escuro := false
var _medindo := false
var nascimentos := []
var sumicos := []
var quadros := 0

func _ready() -> void:
	var args := Array(OS.get_cmdline_user_args())
	if not args.any(func(a): return a.begins_with("--saves-dir=")):
		push_error("Rode com -- --saves-dir=<pasta>")
		get_tree().quit(1)
		return
	seed(7)
	GameData.current_slot = 0
	world = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child.call_deferred(world)
	await get_tree().process_frame
	while not world.npc_manager.ready_for_game:
		await get_tree().process_frame
	player = world.get_node("Player")
	mgr = world.npc_manager
	world.enemy_spawner.spawn_timer.stop()
	player.take_damage_filter = func(_d): return false
	await _pausa(1.0)
	print("caminhada")
	await _caminhada()
	if not "--medir" in args:
		await _saiu_da_casa()
		await _voltou_depois()
		await _morreu()
		_save()
		_check("todas as regras rodaram", ok + fail >= 9, ok + fail)     # erro de script corta a função sem falhar
	await _tempo_por_quadro()
	print("CONTINUIDADE ", ok, " OK ", fail, " FAIL")
	get_tree().quit(1 if fail else 0)

func _check(nome: String, cond: bool, extra = "") -> void:
	if cond:
		ok += 1
		print("[OK]   ", nome)
	else:
		fail += 1
		print("[FAIL] ", nome, " ", str(extra).left(400))

func _pausa(s: float) -> void:
	await get_tree().create_timer(s).timeout

# ─── Medida por quadro ───────────────────────────────────────────────────────

func _process(_delta: float) -> void:
	if not _medindo:
		return
	quadros += 1
	var escuro: bool = Transition._rect.modulate.a > 0.9
	var tapado := escuro or _escuro      # o quadro em que clareia ainda é da tela escura
	_escuro = escuro
	var tela := mgr.screen_rect()
	var agora := {}
	for n in get_tree().get_nodes_in_group("npcs"):
		var mostra: bool = n.is_visible_in_tree() and n.modulate.a > 0.05 and tela.intersects(Rect2(n.global_position - Vector2(12, 40), Vector2(24, 40)))
		# [aparece, na porta, quem, onde na tela, corpo desenhado]
		agora[n.get_instance_id()] = [mostra, n._door_busy or n.room != null, n.def.id, n.global_position - tela.get_center(), n.is_visible_in_tree() and n.modulate.a > 0.05]
	if not tapado and world.interior == null and not _antes.is_empty():     # o 1º quadro só registra
		# a câmera andar até quem já existia parado fora dela não é nascer: compara o mesmo corpo
		for k in agora:
			var a: Array = agora[k]
			if a[0] and not a[1] and (not _antes.has(k) or not _antes[k][4]):
				nascimentos.append([a[2], a[3].round()])
		for k in _antes:
			var a: Array = _antes[k]
			if a[0] and not a[1] and (not agora.has(k) or not agora[k][4]):
				sumicos.append([a[2], a[3].round()])
	_antes = agora

func _anda(alvo: Vector2) -> void:
	var p := player.global_position      # o passo é contado aqui: parede não prende a medida
	while p.distance_to(alvo) > 4.0:
		p = p.move_toward(alvo, PASSO * get_process_delta_time())
		player.global_position = p
		await get_tree().process_frame

func _vila_gente() -> Array:
	return mgr.villages[V].npcs.filter(func(d): return mgr.is_alive(d.id))

func _caminhada() -> void:
	var c: Vector2 = mgr.villages[V].center
	player.global_position = c + Vector2(0, 72)
	await _pausa(1.0)
	Engine.time_scale = 4.0
	var portas: Array = mgr.buildings.values().filter(func(b): return str(b.get("village", "")) == V)
	portas.sort_custom(func(a, b): return a.door.distance_squared_to(c) < b.door.distance_squared_to(c))
	var rota := [Vector2(300, 0), Vector2(300, 260), Vector2(-320, 200), Vector2(-320, -220), Vector2(260, -220), Vector2(700, 0), Vector2.ZERO]
	_medindo = true
	var i := 0
	for hora in [5.9, 7.9, 11.9, 17.9, 21.9]:      # trocas de rotina
		print("hora ", hora, " quadros=", quadros, " nos=", mgr.npcs.size(), " t=", Time.get_ticks_msec() / 1000)
		world.day_night.set_hour(hora)
		await _pausa(2.0)
		for p in rota:
			await _anda(c + p)
			await _pausa(1.5)
		if not portas.is_empty():
			var b: Dictionary = portas[i % mini(portas.size(), 6)]
			i += 1
			await _anda(b.door + Vector2(0, 14))
			print("porta ", b.id)
			await world.enter_building(str(b.id))
			await _pausa(3.0)
			await world.exit_building()
			await _pausa(3.0)
	_medindo = false
	Engine.time_scale = 1.0
	print("CAMINHADA quadros=", quadros, " nascimentos_na_tela=", nascimentos.size(), " sumicos_na_tela=", sumicos.size())
	if not "--medir" in OS.get_cmdline_user_args():
		_check("mediu vários minutos de jogo", quadros > 1500, quadros)
		_check("ninguém nasce na tela", nascimentos.is_empty(), nascimentos.slice(0, 8))
		_check("ninguém some na tela", sumicos.is_empty(), sumicos.slice(0, 8))

# o teleporte do jogo acontece de tela escura (carroça): monta a cena ali
func _teleporta(p: Vector2) -> void:
	player.global_position = p
	mgr.monta_cena()

# (a) vê alguém sair da casa, sai atrás: está perto da porta
func _saiu_da_casa() -> void:
	var caso := []
	for d in _vila_gente():
		for b in NpcRoutine.blocks(d.role):
			var from := float(b.from)
			var a := mgr.block_for(d, fposmod(from - 0.3, 24.0))
			var z := mgr.block_for(d, fposmod(from + 0.05, 24.0))
			if NpcRoutine.inside_for(d, a) and not NpcRoutine.inside_for(d, z) and not bool(z.get("away", false)) \
					and mgr.buildings.has(NpcRoutine.building_for(d, a)) and caso.is_empty() \
					and mgr._block_point(d, z).distance_to(mgr.door_of(NpcRoutine.building_for(d, a))) > 200.0:
				caso = [d, NpcRoutine.building_for(d, a), float(z.from)]
		if not caso.is_empty():
			break
	var d: NpcDef = caso[0]
	var porta := mgr.door_of(caso[1])
	player.global_position = porta + Vector2(0, 20)
	world.day_night.set_hour(fposmod(float(caso[2]) - 0.3, 24.0))
	await _pausa(1.0)
	await world.enter_building(caso[1])
	var la: bool = world.interior.people().any(func(n): return n.def.id == d.id)
	var secs := 0.0
	while secs < 40.0 and world.interior.people().any(func(n): return n.def.id == d.id):
		await _pausa(0.5)
		secs += 0.5
	await world.exit_building()
	await _pausa(0.3)
	var n: VillagerNpc = mgr.npcs.get(d.id)
	var dist: float = n.position.distance_to(porta) if is_instance_valid(n) else -1.0
	_check("(a) estava na casa e saiu pela porta", la and secs < 40.0, [d.id, la, secs])
	_check("(a) sai atrás: a pessoa está na rua perto da porta, andando", dist >= 0.0 and dist < 130.0 and n.visible and not n._path.is_empty(), [d.id, dist])

# (b) 2 h depois está onde deveria; (c) 10 s depois, no mesmo lugar
func _voltou_depois() -> void:
	var c: Vector2 = mgr.villages[V].center
	var longe := c + Vector2(3000, 0)
	world.day_night.set_hour(9.5)
	_teleporta(longe)
	await _pausa(0.5)
	_teleporta(c)
	await _pausa(1.5)
	var quem := mgr.npcs.values().filter(func(n): return not n.inside and n._path.is_empty())
	_check("há gente parada na vila para conferir", not quem.is_empty(), mgr.npcs.size())
	var n: VillagerNpc = quem[0]
	var id: String = n.def.id
	var antes := n.position
	_teleporta(longe)
	await _pausa(10.0)
	_teleporta(c)
	await _pausa(0.3)
	var m: VillagerNpc = mgr.npcs.get(id)
	var dist: float = m.position.distance_to(antes) if is_instance_valid(m) else -1.0
	_check("(c) volta depois de 10 s: no mesmo lugar", dist >= 0.0 and dist < 24.0, [id, dist])
	_teleporta(longe)
	await _pausa(0.5)
	world.day_night.set_hour(world.day_night.hour + 2.0)
	_teleporta(c)
	await _pausa(0.3)
	var erros := []
	for k in mgr.npcs:
		var v: VillagerNpc = mgr.npcs[k]
		if v.inside:
			continue
		var o := mgr.paradeiro.onde(v.def)
		if o.is_empty() or v.position.distance_to(o.pos) > 90.0:
			erros.append([k, v.position, o.get("pos")])
	_check("(b) volta 2 h depois: cada um onde a rotina e o caminho dizem", erros.is_empty() and not mgr.npcs.is_empty(), erros.slice(0, 5))

# (d) morreu no meio: não volta
func _morreu() -> void:
	var c: Vector2 = mgr.villages[V].center
	var n: VillagerNpc = mgr.npcs.values().filter(func(x): return not x.inside)[0]
	var id: String = n.def.id
	_teleporta(c + Vector2(3000, 0))
	await _pausa(0.5)
	mgr.kill_by_world(id, "teste")
	_teleporta(c)
	await _pausa(2.0)
	_check("(d) morreu enquanto o jogador estava fora: não volta", not mgr.npcs.has(id), id)

func _save() -> void:
	GameData.capture_from(player)
	var g: Dictionary = GameData.world_flags.get("paradeiro", {})
	var outro := Paradeiro.new(mgr)
	_check("os vistos há pouco vão no save (com limite)", not g.is_empty() and g.size() <= int(Paradeiro.dados().no_save)
		and outro.vistos.size() == g.size() and JSON.parse_string(JSON.stringify(g)) is Dictionary, g.size())

# Vila cheia: quanto custa um quadro
func _tempo_por_quadro() -> void:
	player.global_position = mgr.villages["tharion"].center
	world.day_night.set_hour(10.0)
	await _pausa(3.0)
	for volta in 2:
		var ms := []
		var t0 := Time.get_ticks_usec()
		var nos := 0
		for i in 600:
			player.global_position = mgr.villages["tharion"].center + Vector2.from_angle(i * 0.01) * 260.0
			await get_tree().process_frame
			var t1 := Time.get_ticks_usec()
			ms.append((t1 - t0) / 1000.0)
			t0 = t1
			nos += mgr.npcs.size()
		ms.sort()
		print("THARION volta=", volta, " mediana_ms=%.1f p95_ms=%.1f pior_ms=%.1f media_ms=%.1f nos_medio=%.1f" % [ms[300], ms[570], ms[599], ms.reduce(func(x, y): return x + y) / 600.0, nos / 600.0])
