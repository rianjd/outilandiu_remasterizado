extends Node
class_name ActivityLogger
# Alimenta o PlayerLog: liga nos sinais do jogador, NPCs, missões e save, e
# compara o estado do GameData a cada POLL segundos para pegar o resto
# (itens, dinheiro, equipamento, feitiços, lugar, construção, dia, caminhada).
# É também o olhar (o que ele vê de perto vira "viu" no PlayerLog) e quem guarda
# os avisos de descoberta até não haver luta.

const POLL := 0.5
const VER_RAIO := 140.0     # px: perto o bastante para reparar
const OLHADAS := 2          # olhadas seguidas até reparar ("por um instante")
const APANHOU := 6.0        # s depois de um golpe em que ainda é luta

var world: Node
var player: Node
var npcs: Node        # NpcManager
var quests: Node      # QuestSystem

var _t := 0.0
var _inv := {}
var _money := 0
var _equip := {}
var _spells: Array = []
var _spell := ""
var _hp := -1.0
var _level := -1
var _place := ""
var _place_since := 0.0
var _inside := false
var _day := -1
var _last_pos := Vector2.INF
var _walked := 0.0
var _olhou := {}             # dúvida -> olhadas seguidas em que estava à vista
var _avisos: Array = []      # avisos que esperam a vez
var _apanhou := -APANHOU

func setup(w: Node, p: Node, mgr: Node, qs: Node) -> void:
	world = w
	player = p
	npcs = mgr
	quests = qs
	add_to_group("avisos")
	_update_ctx()
	_snapshot()
	_day = PlayerLog.day
	p.action_used.connect(func(a: String): PlayerLog.add("action", {"action": a}))
	p.evolved.connect(func(st: int): PlayerLog.add("evolved", {"stage": st}))
	p.died.connect(func(): _update_ctx())
	if mgr.has_signal("reputation_changed"):
		mgr.reputation_changed.connect(func(v, _val, delta, reason): PlayerLog.add("rep", {"village": v, "reason": reason}, float(delta)))
	if mgr.has_signal("learned"):
		mgr.learned.connect(func(fid, title): PlayerLog.add("learned_fact", {"fact": fid, "title": title}))
	if mgr.has_signal("request_paid"):
		mgr.request_paid.connect(func(nid, coins): PlayerLog.add("request_paid", {"npc": nid, "coins": coins}))
	if qs and qs.has_signal("changed"):
		qs.changed.connect(_on_quest)
	SaveManager.saved.connect(func(_s): PlayerLog.add("saved"))

func _snapshot() -> void:
	_inv = (player.inventory as Dictionary).duplicate()
	_equip = (player.equip as Dictionary).duplicate()
	_spells = GameData.player_spells.duplicate()
	_spell = GameData.player_spell
	_level = int(player.level)
	_hp = float(player.get("health")) if player.get("health") != null else -1.0
	_money = int(player.get("money")) if player.get("money") != null else GameData.player_money

func _update_ctx() -> void:
	if npcs:
		PlayerLog.day = npcs.day_number()
		PlayerLog.hour = npcs.hour()

var _quest_seen := {}
func _on_quest(qid: String) -> void:
	var st := str(quests.status(qid)) if quests.has_method("status") else ""
	var node := ""
	var s = GameData.quests.get(qid, {})
	if s is Dictionary:
		node = str(s.get("node", ""))
	var key := st + "/" + node
	if _quest_seen.get(qid, "") == key:
		return
	_quest_seen[qid] = key
	# o texto do nó é o que o jogador lê no diário: entra na matriz como qualquer texto
	var n: Dictionary = QuestDB.get_quest(qid).get("nodes", {}).get(node, {})
	var lines: Array = [str(n.get("text", ""))]
	for o in n.get("objectives", []):
		lines.append(str(o.get("text", "")))
	PlayerLog.add("quest", {"quest": qid, "title": quests.display_title(qid), "status": st, "node": node, "text": "\n".join(lines)})

func _process(delta: float) -> void:
	if player == null or not is_instance_valid(player):
		return
	# caminhada (soma a distância; vira uma entrada "travel" ao mudar de lugar)
	var pos: Vector2 = player.global_position
	if _last_pos != Vector2.INF and not _inside:
		var dd := pos.distance_to(_last_pos)
		if dd < 64.0:      # teleporte (porta, carregar) não conta
			_walked += dd
	_last_pos = pos
	_t += delta
	if _t < POLL:
		return
	_t = 0.0
	_update_ctx()
	_poll_day()
	_poll_place(pos)
	_poll_inventory()
	_poll_money()
	_poll_equip()
	_poll_spells()
	_poll_health()
	_olha()
	_poll_avisos()

func avisa(texto: String) -> void:
	_avisos.append(texto)

func em_luta() -> bool:
	return GameData.playtime - _apanhou < APANHOU \
		or get_tree().get_nodes_in_group("enemies").any(func(e): return not e.is_dead and e.target == player) \
		or get_tree().get_nodes_in_group("npcs").any(func(n): return n is VillagerNpc and n.fight_target == player)

# Um por vez: o próximo só sai com a legenda livre
func _poll_avisos() -> void:
	var legenda := get_tree().get_first_node_in_group(Caption.GROUP) as Caption
	if not _avisos.is_empty() and not em_luta() and (legenda == null or not legenda.showing()):
		Caption.say(_avisos.pop_front())

# Ver é descobrir: bicho ou lugar de uma dúvida, perto, na tela, sem parede no meio, com luz
# onde é escuro. Só olha o que ainda não foi visto nesta vida.
func _olha() -> void:
	if not SpeechBubble.focus.is_empty():
		return
	var agora := {}
	for id in Discovery.por_olhar():
		if _a_vista(Discovery.dados().curiosidade[id].ver):
			agora[id] = int(_olhou.get(id, 0)) + 1
			if agora[id] == OLHADAS:
				PlayerLog.add("viu", {"ref": id})
	_olhou = agora

func _a_vista(ver: Dictionary) -> bool:
	if ver.has("hora"):
		var h := PlayerLog.hour
		var de := float(ver.hora[0])
		var ate := float(ver.hora[1])
		if not (h >= de and h < ate if de <= ate else h >= de or h < ate):
			return false
	var sala = world.get("interior")
	if sala and sala.ambient.a > 0.0 and not player.has_light():
		return false
	var olho: Vector2 = player.global_position
	var alvos: Array = []
	if ver.has("bicho"):
		alvos = get_tree().get_nodes_in_group("enemies").filter(func(e): return e.enemy_type == ver.bicho and not e.is_dead) \
			.map(func(e): return e.global_position)
	elif not sala:
		alvos = [Vector2(ver.x, ver.y)]
	var tela := get_viewport().get_canvas_transform()
	var quadro := get_viewport().get_visible_rect()
	return alvos.any(func(p): return olho.distance_to(p) <= float(ver.get("raio", VER_RAIO)) and quadro.has_point(tela * p) \
		and npcs.line_clear(olho + NpcManager.EYE, p + NpcManager.EYE))

func _poll_day() -> void:
	if PlayerLog.day != _day:
		_day = PlayerLog.day
		PlayerLog.add("new_day", {"day": _day})

func _poll_place(pos: Vector2) -> void:
	var inside: bool = world.has_method("is_in_interior") and world.is_in_interior()
	if inside != _inside:
		_inside = inside
		if inside:
			var use := ""
			var it = world.get("interior")
			if it and it.get("building") is Dictionary:
				use = str(it.building.get("use", ""))      # categoria (objetivo "enter" com "building")
			PlayerLog.add("enter_building", {"use": use})
		else:
			PlayerLog.add("exit_building")
	if inside:
		return
	var pl := WorldMemory.place_at(pos)
	var id := str(pl.get("id", ""))
	if id == _place:
		return
	if _place != "":
		_flush_walk()
		PlayerLog.place = _place
		PlayerLog.add("leave_place", {"place": _place, "secs": int(GameData.playtime - _place_since)})
	_place = id
	_place_since = GameData.playtime
	PlayerLog.place = id
	if id != "":
		PlayerLog.add("enter_place", {"place": id, "kind": str(pl.get("kind", ""))})

func _flush_walk() -> void:
	if _walked >= 16.0:
		PlayerLog.add("travel", {}, roundf(_walked))
	_walked = 0.0

func _poll_inventory() -> void:
	var inv: Dictionary = player.inventory
	if inv == _inv:
		return
	var ids := {}
	for k in inv: ids[k] = true
	for k in _inv: ids[k] = true
	for k in ids:
		var diff := int(inv.get(k, 0)) - int(_inv.get(k, 0))
		if diff > 0:
			PlayerLog.add("got_item", ItemConfig.registro(k), float(diff))
		elif diff < 0:
			PlayerLog.add("lost_item", ItemConfig.registro(k), float(-diff))
	_inv = inv.duplicate()

func _poll_money() -> void:
	var m := int(player.get("money")) if player.get("money") != null else GameData.player_money
	if m != _money:
		PlayerLog.add("money", {}, float(m - _money))
		_money = m

func _poll_equip() -> void:
	var eq: Dictionary = player.equip
	if eq == _equip:
		return
	var slots := {}
	for k in eq: slots[k] = true
	for k in _equip: slots[k] = true
	for s in slots:
		var a = _equip.get(s, 0)
		var b = eq.get(s, 0)
		if is_same(a, b):
			continue
		if ItemConfig.tipo(a) > 0:
			PlayerLog.add("unequip", ItemConfig.registro(a).merged({"slot": str(s)}))
		if ItemConfig.tipo(b) > 0:
			PlayerLog.add("equip", ItemConfig.registro(b).merged({"slot": str(s)}))
	_equip = eq.duplicate()

func _poll_spells() -> void:
	for sp in GameData.player_spells:
		if not sp in _spells:
			PlayerLog.add("spell_learned", {"spell": str(sp)})
	_spells = GameData.player_spells.duplicate()
	if GameData.player_spell != _spell and GameData.player_spell != "":
		PlayerLog.add("spell_slot", {"spell": GameData.player_spell, "button": "X"})
	_spell = GameData.player_spell
	var lvl := int(player.level)
	if lvl > _level:
		for lv in range(_level + 1, lvl + 1):
			PlayerLog.add("level_up", {"level": lv})
	_level = lvl

func _poll_health() -> void:
	var h = player.get("health")
	if h == null:
		return
	var hp := float(h)
	if _hp >= 0.0 and absf(hp - _hp) >= 0.5:
		if hp < _hp:
			_apanhou = GameData.playtime
			PlayerLog.add("hurt", {}, roundf(_hp - hp))
		else:
			PlayerLog.add("healed", {}, roundf(hp - _hp))
	_hp = hp
