extends Node2D
class_name Batida
# Bater no metal (data/world/batida.json; docs/systems/RELACOES_NO_JOGO.md). Um nó só, posto no
# metal mais perto do jogador. Alguém dali bate um ritmo; o jogador responde na tecla de
# interagir: toque = fraco, segurar = forte. O ritmo aparece no balão e na legenda, para quem
# joga sem som; o que o jogador já bateu aparece na dica. Acertar cumprimenta; errar é graça.
# NpcState.flags.batida_dia: uma conversa dessas por pessoa por dia.

const ARQUIVO := "res://data/world/batida.json"
const GRUPO := "metal"
const SOM := "res://audio/fight/sword_handle.wav"

static var _d := {}
var mgr: NpcManager
var quem: VillagerNpc              # quem bateu e espera resposta
var ritmo: Array = []
var resposta: Array = []
var _toca := 0                     # quantas batidas dele já soaram
var _t := 0.0                      # até a próxima batida dele, ou o fim da vez do jogador
var _segura := -1.0                # s com a tecla apertada (-1 = solta)
var _faltam := 0
var _olha := 0.0
var _som: AudioStreamPlayer2D

static func dados() -> Dictionary:
	if _d.is_empty():
		_d = JSON.parse_string(FileAccess.get_file_as_string(ARQUIVO))
	return _d

static func escreve(r: Array) -> String:
	return ", ".join(r.map(func(f): return "TOC" if f else "toc"))

func _ready() -> void:
	add_to_group("interactables")
	_som = AudioStreamPlayer2D.new()
	_som.stream = load(SOM)
	_som.bus = &"SFX" if AudioServer.get_bus_index(&"SFX") >= 0 else &"Master"
	add_child(_som)

func _soa(forte: bool, onde: Vector2) -> void:
	_som.global_position = onde
	_som.pitch_scale = 0.75 if forte else 1.35
	_som.volume_db = 0.0 if forte else -9.0
	_som.play()

func _process(delta: float) -> void:
	if quem == null:
		_olha -= delta
		if _olha <= 0.0:
			_olha = 1.0
			if _acha() and randf() < 1.0 / float(dados().media_s):
				comeca(_alguem())
	else:
		passa(delta, Input.is_action_pressed("interact"))

# ─── Ele bate ────────────────────────────────────────────────────────────────

# Vai para o metal mais perto do jogador; false = não há nenhum
func _acha() -> bool:
	var p: Vector2 = mgr.player.global_position
	var perto := get_tree().get_nodes_in_group(GRUPO).filter(func(n): return n.global_position.distance_to(p) <= float(dados().alcance))
	perto.sort_custom(func(a, b): return a.global_position.distance_squared_to(p) < b.global_position.distance_squared_to(p))
	if not perto.is_empty():
		global_position = perto[0].global_position
	return not perto.is_empty()

func _alguem() -> VillagerNpc:
	var q: Dictionary = dados().quem
	var l := mgr.npcs.values().filter(func(n): return is_instance_valid(n) and n.visible and not n.inside and mgr.is_awake(n) and not n.talking \
		and n.escort_to == Vector2.INF and n.fight_target == null and (Relacoes.canon(n.def.species) in q.povos or n.def.role in q.oficios) \
		and _metal_de(n) != null and int(n.state.flags.get("batida_dia", -1)) != mgr.day_number() and n.global_position.distance_to(mgr.player.global_position) <= float(dados().ouve))
	return null if l.is_empty() else l.pick_random()

# A peça de metal ao alcance da mão dele
func _metal_de(n: VillagerNpc) -> Node2D:
	for m in get_tree().get_nodes_in_group(GRUPO):
		if m.global_position.distance_to(n.global_position) <= float(dados().alcance):
			return m
	return null

func comeca(n: VillagerNpc, qual: Array = []) -> void:
	if n == null:
		return
	quem = n
	ritmo = (qual if not qual.is_empty() else dados().padroes.pick_random()).map(func(f): return bool(f))
	_faltam = int(dados().tentativas)
	n.state.flags["batida_dia"] = mgr.day_number()
	mgr.commit(n.state)
	n.start_escort(n.global_position, 0, {"longe": INF})      # fica ali até a conversa acabar
	_bate()

func _solta() -> void:
	if is_instance_valid(quem):
		quem.stop_escort()
	quem = null

func _nome(n: VillagerNpc) -> String:
	var s := mgr.name_of(n.def.id)
	return s[0].to_upper() + s.substr(1)

func _bate() -> void:
	_toca = 0
	_t = 0.0
	resposta = []
	_segura = -1.0

# Um pedaço do tempo: primeiro ele bate; depois é a vez do jogador
func passa(delta: float, apertada: bool) -> void:
	if not is_instance_valid(quem) or not mgr.is_awake(quem) or quem.talking or quem.fight_target != null or quem.global_position.distance_to(mgr.player.global_position) > float(dados().ouve) * 1.5:
		_solta()
		return
	_t -= delta
	if _toca < ritmo.size():
		if _t <= 0.0:
			_soa(ritmo[_toca], quem.global_position)
			quem.say("TOC" if ritmo[_toca] else "toc", float(dados().passo_s) * 0.8)
			_toca += 1
			_t = float(dados().passo_s)
			if _toca == ritmo.size():
				_t = float(dados().vez_s)
				Caption.say(str(dados().legenda if PlayerLog.has_tag("batida:certa") else dados().ensina).format({"nome": _nome(quem), "ritmo": escreve(ritmo)}))
		return
	if _segura >= 0.0:
		_segura += delta
		if _segura >= float(dados().forte_s) or not apertada:
			_responde(_segura >= float(dados().forte_s))
			_segura = -1.0
		return
	if resposta.size() >= ritmo.size() or _t <= 0.0:
		_confere()

# ─── O jogador responde ──────────────────────────────────────────────────────

func can_interact(_player: Node2D) -> bool:
	return quem != null and _toca >= ritmo.size() and _acha()

func interact_label() -> String:
	return "Responder no metal" + ("" if resposta.is_empty() else ":  " + escreve(resposta))

func interact(_player: Node2D) -> void:
	if _segura < 0.0 and resposta.size() < ritmo.size():
		_segura = 0.0

func _responde(forte: bool) -> void:
	_soa(forte, global_position)
	resposta.append(forte)
	_t = float(dados().espera_s) if resposta.size() < ritmo.size() else 0.4

func _confere() -> void:
	var n := quem
	if resposta.is_empty():            # ninguém respondeu: ele volta ao que fazia
		_solta()
		return
	if resposta == ritmo:
		_solta()
		n.state.relation_to_player += int(dados().valor)
		mgr.commit(n.state)
		n.reage("olha", mgr.player.global_position)
		n.say(mgr.fala(n, dados().certo.pick_random()), 3.0)
		PlayerLog.add("batida", {"npc": n.def.id, "village": n.def.village, "ref": "certa", "certo": true})
		return
	_faltam -= 1
	if _faltam > 0:
		n.say(mgr.fala(n, dados().errado.pick_random()), 3.0)
		_bate()
		_t = 3.2                         # dá tempo de rir antes de bater de novo
		return
	_solta()
	n.say(mgr.fala(n, dados().fim.pick_random()), 3.0)
	PlayerLog.add("batida", {"npc": n.def.id, "village": n.def.village, "ref": "torta", "certo": false})
