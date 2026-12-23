extends Node
class_name ActivityLogger
# Alimenta o PlayerLog: liga nos sinais do jogador, NPCs, missões e save, e
# compara o estado do GameData a cada POLL segundos para pegar o resto
# (itens, dinheiro, equipamento, feitiços, lugar, construção, dia, caminhada).

const POLL := 0.5

var world: Node
var player: Node
var npcs: Node        # NpcManager
var quests: Node      # QuestSystem

var _t := 0.0
var _inv := {}
var _money := 0
var _equip := {}
var _spells: Array = []
var _slots: Array = []
var _hp := -1.0
var _level := -1
var _place := ""
var _place_since := 0.0
var _inside := false
var _day := -1
var _last_pos := Vector2.INF
var _walked := 0.0

func setup(w: Node, p: Node, mgr: Node, qs: Node) -> void:
	world = w
	player = p
	npcs = mgr
	quests = qs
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
	_slots = GameData.player_spell_slots.duplicate()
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
			PlayerLog.add("got_item", {"item": int(k)}, float(diff))
		elif diff < 0:
			PlayerLog.add("lost_item", {"item": int(k)}, float(-diff))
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
		var a := int(_equip.get(s, 0))
		var b := int(eq.get(s, 0))
		if a == b:
			continue
		if a > 0:
			PlayerLog.add("unequip", {"item": a, "slot": str(s)})
		if b > 0:
			PlayerLog.add("equip", {"item": b, "slot": str(s)})
	_equip = eq.duplicate()

func _poll_spells() -> void:
	for sp in GameData.player_spells:
		if not sp in _spells:
			PlayerLog.add("spell_learned", {"spell": str(sp)})
	_spells = GameData.player_spells.duplicate()
	var slots: Array = GameData.player_spell_slots
	for i in slots.size():
		var old := str(_slots[i]) if i < _slots.size() else ""
		if str(slots[i]) != old and str(slots[i]) != "":
			PlayerLog.add("spell_slot", {"spell": str(slots[i]), "button": ["X", "C"][i] if i < 2 else str(i)})
	_slots = slots.duplicate()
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
			PlayerLog.add("hurt", {}, roundf(_hp - hp))
		else:
			PlayerLog.add("healed", {}, roundf(hp - _hp))
	_hp = hp
