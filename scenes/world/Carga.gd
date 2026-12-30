extends Node2D
class_name Carga
# Carregar junto (data/world/carga.json; docs/systems/RELACOES_NO_JOGO.md). Um nó só: a carga que
# está no chão ou entre os dois. Quem carrega anda como quem escolta (VillagerNpc.start_escort):
# mesmo caminho da NavAgent, e para quando o jogador fica para trás. O jogador anda por conta
# dele, mais devagar. Nada fica no meio no save: carregar o jogo no caminho desfaz a carga.
# NpcState.flags.carga_dia: um pedido por pessoa por dia.

const ARQUIVO := "res://data/world/carga.json"

static var _d := {}
var mgr: NpcManager
var quem: VillagerNpc
var fase := ""                     # "" | espera | leva | fim (no chão, até sair da vista)
var destino := Vector2.INF
var _de := Vector2.INF             # onde a carga começou
var _t := 0.0
var _olha := 0.0
var _papo := false
var _peca: PackSprite
var _falas := {}                   # falas e peça de um favor (chegada), por cima das de sempre

static func dados() -> Dictionary:
	if _d.is_empty():
		_d = JSON.parse_string(FileAccess.get_file_as_string(ARQUIVO))
	return _d

func _ready() -> void:
	add_to_group("interactables")
	y_sort_enabled = true

func levando() -> bool:
	return fase == "leva"

func _process(delta: float) -> void:
	passa(delta)

func passa(delta: float) -> void:
	match fase:
		"":
			_olha -= delta
			if _olha <= 0.0:
				_olha = 2.0
				if Favores.aberto == "" and randf() < 2.0 / float(dados().media_s):
					aparece()
		"espera":
			_t -= delta
			if not _firme() or quem.global_position.distance_to(mgr.player.global_position) > float(dados().esquece):
				_acaba("")
			elif _t <= 0.0 and not quem.talking:
				_acaba("desiste")
		"leva":
			_leva()
		"fim":
			if not mgr.is_on_screen(global_position, 60.0):
				_some()

# Quem carrega ainda pode carregar
func _firme() -> bool:
	return is_instance_valid(quem) and mgr.is_awake(quem) and quem.fight_target == null and quem._flee_left <= 0.0 and not quem.inside

# ─── Aparecer ────────────────────────────────────────────────────────────────

func aparece() -> bool:
	var p: Vector2 = mgr.player.global_position
	var x := dados()
	var vid := mgr.village_at(p)
	if vid == "" or mgr.hour() < x.horas[0] or mgr.hour() > x.horas[1]:
		return false
	var l := mgr.npcs.values().filter(func(n): return is_instance_valid(n) and n.visible and not n.inside and not n.talking and mgr.is_awake(n) \
		and n.def.role in x.oficios and n.def.age >= x.idade[0] and n.def.age <= x.idade[1] and n.escort_to == Vector2.INF and n.fight_target == null \
		and int(n.state.flags.get("carga_dia", -1)) != mgr.day_number() and not mgr.is_quest_essential(n.def.id) and mgr._quest_block(n.def, mgr.hour()).is_empty() \
		and not n.attending() and Relacoes.temperamento(n.def.species).fala in ["livre", "curta"] \
		and n.global_position.distance_to(p) >= x.px[0] and n.global_position.distance_to(p) <= x.px[1])
	l.shuffle()
	for n in l:
		var ate := _para_onde(n)
		if ate != Vector2.INF:
			poe(n, ate)
			return true
	return false

# Um lugar da vida dele, a uma distância boa a pé: a casa, o trabalho, a praça
func _para_onde(n: VillagerNpc) -> Vector2:
	var c: Array = dados().caminho
	var l := []
	for k in n.def.places:
		for q in n.def.places[k]:
			var d: float = n.global_position.distance_to(q)
			if d >= c[0] and d <= c[1]:
				l.append(q)
	return Vector2.INF if l.is_empty() else l.pick_random()

func poe(n: VillagerNpc, ate: Vector2, favor := {}) -> void:
	if _peca:
		_some()
	_falas = favor.get("falas", {})
	quem = n
	destino = n.nav.nearest_free(ate) if n.nav else ate
	fase = "espera"
	_t = float(dados().espera_s)
	_papo = false
	n.state.flags["carga_dia"] = mgr.day_number()
	mgr.commit(n.state)
	var frente := Vector2(16, 2) if mgr.player.global_position.x > n.global_position.x else Vector2(-16, 2)
	global_position = n.global_position + (frente if mgr.world.is_walkable(n.global_position + frente) else -frente)
	_de = global_position
	_desenha(n.def.village, favor.get("peca", []))
	n.start_escort(n.global_position, 0, {"longe": INF})      # fica ao lado dela
	n.face_at(mgr.player.global_position)
	n.say(_fala("pede"), 4.0)

func _desenha(vid: String, peca: Array = []) -> void:
	_peca = PackSprite.new()
	_peca.sheet_id = "rua_" + vid
	var tem: Array = PackSprite._meta(_peca.sheet_id).variants.keys() if ResourceLoader.exists("res://images/pack/rua_%s.png" % vid) else []
	var serve: Array = dados().pecas.filter(func(k): return k in tem)
	if serve.is_empty():
		_peca.sheet_id = dados().padrao[0]
	_peca.variant = serve[0] if not serve.is_empty() else dados().padrao[1]
	if not peca.is_empty():
		_peca.sheet_id = peca[0]
		_peca.variant = peca[1]
	add_child(_peca)

func _fala(q: String) -> String:
	return mgr.fala(quem, _falas.get(q, dados().falas[q]).pick_random())

# ─── Levar ───────────────────────────────────────────────────────────────────

func can_interact(player: Node2D) -> bool:
	return fase == "leva" or fase == "espera" and player.global_position.distance_to(global_position) <= float(dados().alcance)

func interact_label() -> String:
	return "Largar" if fase == "leva" else "Pegar do outro lado"

func interact(player: Node2D) -> void:
	if fase == "leva":
		_acaba("largou")
		return
	fase = "leva"
	player.passo_carga = float(dados().passo)
	quem.start_escort(destino, 0, {"longe": float(dados().longe), "vel": 0.8, "chama": _falas.get("chama", dados().falas.chama)})
	quem.say(_fala("vamos"), 2.5)

func _leva() -> void:
	var p: Vector2 = mgr.player.global_position
	if not _firme():                   # ele caiu ou fugiu: ninguém tem culpa
		_acaba("")
		return
	var q := quem.global_position
	if q.distance_to(p) > float(dados().solta) or mgr.player.is_attacking:
		_acaba("abandonou")
		return
	global_position = (q + p) / 2.0
	_peca.position.y = -7.0            # no ar, entre as mãos dos dois
	if not _papo and q.distance_to(destino) < _de.distance_to(destino) / 2.0:
		_papo = true
		quem.say(_fala("papo"), 4.0)
	if quem.escort_arrived():
		_acaba("chegou")

func _acaba(como: String) -> void:
	if is_instance_valid(quem):
		quem.stop_escort()
		if como != "":
			quem.say(_fala(como), 3.5)
		if dados().valor.has(como):
			var fx: Dictionary = dados().valor[como]
			quem.state.relation_to_player += int(fx.relation)
			quem.state.trust = clampi(quem.state.trust + int(fx.trust), 0, 100)
			mgr.commit(quem.state)
			PlayerLog.add("carregou", {"npc": quem.def.id, "village": quem.def.village, "como": como})
	mgr.player.passo_carga = 1.0
	quem = null
	fase = "fim"
	_peca.position.y = 0.0

func _some() -> void:
	_peca.queue_free()
	_peca = null
	fase = ""
