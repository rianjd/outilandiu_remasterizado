extends CanvasLayer
class_name Justice
# Rendição e julgamento.
#  - Guardas te perseguindo + ESPAÇO: você se rende. Ninguém ataca; até 2
#    guardas te escoltam até o líder da vila (NpcManager.leader_of). Você tem
#    que seguir: ficar longe deles por FLEE_SECONDS = fuga (reputação cai e a
#    caçada volta).
#  - Vila com sede (construção "hall"/"barracks"): os guardas levam até a
#    porta e ficam de guarda dos lados; o jogador entra e o líder está lá
#    dentro esperando (NpcManager.room_guests). Durante a escolta as outras
#    portas ficam trancadas e, dentro da sede, não conta como fuga.
#    Vila sem sede: o líder aparece no meio da vila, como antes.
#  - Ao chegar, você fala com o líder via ESPAÇO; só então aparecem as opções
#    de multa, perdão, cela ou recusa. A conversa não pausa o mundo.
# Log/matriz: "surrender", "escort_fled" e "judged" (outcome) entram na matriz
# (testemunhas = quem estava perto; o julgamento corre a vila) e, pelo
# espelho do PlayerLog, no registro do jogador.

const FLEE_DIST := 230.0
const FLEE_SECONDS := 3.0
const ARRIVE_DIST := 96.0
const SURRENDER_RANGE := 260.0
const CELL_WAKE_HOUR := 7.0
const ESCORT_SLOTS := [Vector2(-34, 26), Vector2(34, 26)]   # guardas ao lado do líder, não em cima
const HQ_SLOTS := [Vector2(-30, 16), Vector2(30, 16)]       # guardas dos lados da porta da sede

var mgr: NpcManager
var player: Node2D
var world: Node

var _escorts: Array = []      # VillagerNpc
var _vid := ""
var _dest := Vector2.INF
var _far_t := 0.0
var _leader: VillagerNpc
var _court_open := false
var _leader_prompted := false
var _door_prompted := false
var _hq := ""                 # sede da vila (id da construção); "" = julgamento lá fora
var _leader_id := ""
var _t := 0.0

var _panel: PanelContainer
var _text: Label
var _buttons: VBoxContainer

func setup(w: Node, m: NpcManager, p: Node2D) -> void:
	world = w
	mgr = m
	player = p
	m.justice = self
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_to_group("justice")
	_build_ui()

func escorting() -> bool:
	return not _escorts.is_empty() or _court_open

# Sede para onde a escolta leva ("" = sem sede ou sem escolta); a porta dela
# é a única que abre enquanto o jogador está rendido
func hq_id() -> String:
	return _hq if escorting() else ""

func leader_interaction_target() -> VillagerNpc:
	if _court_open or _leader == null or not is_instance_valid(_leader):
		return null
	if player.global_position.distance_to(_leader.global_position) > _leader.talk_range():
		return null
	return _leader

func interact_with_leader() -> bool:
	if leader_interaction_target() == null:
		return false
	_open_court()
	return true

# ─── Rendição ────────────────────────────────────────────────────────────────

# Guardas que estão atrás do jogador agora
func _chasers() -> Array:
	var out: Array = []
	for id in mgr.npcs:
		var n: VillagerNpc = mgr.npcs[id]
		if is_instance_valid(n) and n.def.role == "guard" and n.fight_target == player \
				and n.global_position.distance_to(player.global_position) < SURRENDER_RANGE:
			out.append(n)
	return out

func can_surrender() -> bool:
	return not escorting() and not bool(player.get("is_dead")) and not _chasers().is_empty()

func surrender() -> bool:
	if not can_surrender():
		return false
	var ch := _chasers()
	ch.sort_custom(func(a, b): return a.global_position.distance_to(player.global_position) < b.global_position.distance_to(player.global_position))
	_vid = ch[0].def.village
	var ld := mgr.leader_of(_vid)
	_leader_id = ld.id if ld else ""
	_hq = mgr.hq_of(_vid) if ld else ""
	_dest = mgr.door_of(_hq) + Vector2(0, 20) if _hq != "" else _leader_point(ld)
	mgr.end_hostility()
	# todos param de bater; os 2 mais perto escoltam
	for g in ch:
		g.fight_target = null
	player.estados.limpa()               # rendido não morre sangrando
	_escorts = ch.slice(0, 2)
	if _hq != "":
		# o líder espera dentro da sede; os guardas ficam dos lados da porta
		mgr.set_room_guest(_hq, _leader_id, true)
		for i in _escorts.size():
			_escorts[i].start_escort(mgr.door_of(_hq) + HQ_SLOTS[i], i)
	else:
		# cada guarda tem seu lugar ao lado do líder (o líder fica em _dest)
		for i in _escorts.size():
			_escorts[i].start_escort(_dest + ESCORT_SLOTS[i], i)
	_escorts[0].say(mgr._line_or(_escorts[0], "guard_surrender_accept",
		["Sábia escolha. Mãos para cima e siga-me.", "Rendido? Então anda. O %s vai decidir." % (ld.role_label.to_lower() if ld else "líder")]), 3.0)
	_far_t = 0.0
	_leader_prompted = false
	_door_prompted = false
	mgr.record_event("surrender", {"village": _vid, "leader": ld.id if ld else "", "papeis": mgr.papeis_de(_escorts, "escolta")},
		player.global_position, _escorts.map(func(g): return g.def.id))
	get_tree().call_group("hud", "show_message", "Você se rendeu. Siga os guardas%s." % \
		(" até o quartel" if _hq != "" else ""), 3.0)
	return true

func _leader_point(ld: NpcDef) -> Vector2:
	if ld:
		var pts: Array = ld.places.get("hall", ld.places.get("village", []))
		if not pts.is_empty():
			return pts[0]
	var v: Dictionary = mgr.villages.get(_vid, {})
	return v.get("center", player.global_position)

func _process(delta: float) -> void:
	if _escorts.is_empty() or _court_open:
		return
	_t += delta
	if _t < 0.2:
		return
	var dt := _t
	_t = 0.0
	if _hq != "" and _inside_hq():
		# dentro da sede: o mundo (e os guardas) está pausado; não é fuga
		_far_t = 0.0
		_leader = _room_leader()
		if _leader and not _leader_prompted:
			_leader_prompted = true
			_leader.talking = true          # fica parado esperando
			_leader.direction = "down"
			get_tree().call_group("hud", "show_message", "Fale com o %s usando Espaço." % \
				_leader.def.role_label.to_lower(), 3.0)
		return
	if _hq != "":
		_leader = null                      # o nó da sala some quando o jogador sai
		_leader_prompted = false
	_escorts = _escorts.filter(func(g): return is_instance_valid(g) and g.state.alive and g.state.health > 0.0)
	if _escorts.is_empty():
		_end_escort()
		return
	var near := INF
	for g in _escorts:
		near = minf(near, g.global_position.distance_to(player.global_position))
	if near > FLEE_DIST:
		_far_t += dt
		if _far_t >= FLEE_SECONDS:
			_fled()
		return
	_far_t = 0.0
	var lead: VillagerNpc = _escorts[0]
	if _hq != "":
		# chegou à porta da sede: o jogador entra sozinho
		if (lead.escort_arrived() or lead._path.is_empty()) and player.global_position.distance_to(_dest) < ARRIVE_DIST \
				and not _door_prompted:
			_door_prompted = true
			var ld := mgr.leader_of(_vid)
			lead.say(mgr._line_or(lead, "guard_escort_enter", ["Entre. O %s está te esperando." % \
				(ld.role_label.to_lower() if ld else "líder")]), 3.0)
			get_tree().call_group("hud", "show_message", "Entre no quartel.", 3.0)
		return
	# perto do destino: o líder aparece; o julgamento só começa quando o
	# jogador falar com ele via Espaço.
	if lead.global_position.distance_to(_dest) < ARRIVE_DIST * 2.0 and _leader == null:
		var ld := mgr.leader_of(_vid)
		if ld:
			_leader = mgr.force_spawn(ld, _dest)
			_leader.talking = true
	if (lead.escort_arrived() or lead._path.is_empty()) and player.global_position.distance_to(_dest) < ARRIVE_DIST:
		if not _leader_prompted:
			_leader_prompted = true
			get_tree().call_group("hud", "show_message", "Fale com o %s usando Espaço." % \
				(_leader.def.role_label.to_lower() if _leader else "prefeito"), 3.0)

func _inside_hq() -> bool:
	var it = world.get("interior")
	return it != null and is_instance_valid(it) and str(it.building.get("id", "")) == _hq

func _room_leader() -> VillagerNpc:
	var it = world.get("interior")
	if it == null or not is_instance_valid(it):
		return null
	for n in it.people():
		if n.def.id == _leader_id:
			return n
	return null

func _fled() -> void:
	var guardas := _escorts.duplicate()
	_end_escort()
	mgr.escort_fled(_vid, guardas)

func _end_escort() -> void:
	for g in _escorts:
		if is_instance_valid(g):
			g.stop_escort()
	_escorts.clear()
	if is_instance_valid(player) and player.has_method("resume_after_justice"):
		player.resume_after_justice()
	if _leader and is_instance_valid(_leader):
		_leader.talking = false
	_leader = null
	_leader_prompted = false
	_door_prompted = false
	if _hq != "":
		mgr.set_room_guest(_hq, _leader_id, false)
	_hq = ""
	_leader_id = ""

# ─── Julgamento ──────────────────────────────────────────────────────────────

func fine_amount() -> int:
	return clampi(int(-NpcManager.rep_of(_vid) * 3), 30, 400)

func _pardoned_before() -> bool:
	return bool(GameData.world_flags.get("pardoned_" + _vid, false))

func _killed_here() -> bool:
	for i in range(GameData.world_log.size() - 1, -1, -1):
		var ev: Dictionary = GameData.world_log[i]
		if ev.get("type") == "crime_reported" and ev.get("place") == _vid and str(ev.data.get("reason", "")) == "kill_npc":
			return true
	return false

func _open_court() -> void:
	_court_open = true
	var who := _leader.def if _leader else mgr.leader_of(_vid)
	var title := who.role_label if who else "Líder"
	var name := who.display_name if who else ""
	var intro := mgr._line_or(_leader, "leader_judgment", [
		"Então é você que anda causando problema em %s. Eu sou %s, %s daqui. O que tem a dizer?" % [WorldMemory.place_name(_vid), name, title.to_lower()]]) \
		if _leader else "Os guardas te trouxeram para ser julgado."
	_show(intro, [
		["Pagar a multa (%d moedas)" % fine_amount(), "fine", int(player.get("money")) >= fine_amount()],
		["Pedir perdão", "pardon", true],
		["Passar a noite na cela", "cell", true],
		["Recusar (fugir)", "refuse", true],
	])

func _choose(kind: String) -> void:
	var rep := NpcManager.rep_of(_vid)
	var text := ""
	var outcome := kind
	match kind:
		"fine":
			player.set("money", int(player.get("money")) - fine_amount())
			_set_rep(maxi(rep, -10))
			text = _say("leader_fine_paid", "Pago. Está livre, mas estou de olho em você.")
		"pardon":
			if _pardoned_before() or _killed_here() or rep <= -80:
				outcome = "pardon_denied"
				text = _say("leader_pardon_denied", "Perdão? Não desta vez. Pague ou vá para a cela.")
				_show(text, [
					["Pagar a multa (%d moedas)" % fine_amount(), "fine", int(player.get("money")) >= fine_amount()],
					["Passar a noite na cela", "cell", true],
					["Recusar (fugir)", "refuse", true],
				])
				_record(outcome)
				return
			GameData.world_flags["pardoned_" + _vid] = true
			_set_rep(maxi(rep, -20))
			text = _say("leader_pardon_granted", "Vou te dar uma chance. Só uma. Não me faça me arrepender.")
		"cell":
			_set_rep(maxi(rep, -10))
			text = _say("leader_sentence_cell", "Uma noite na cela vai te ensinar. Guardas, levem.")
		"refuse":
			text = _say("leader_refused", "Então que os guardas resolvam. Prendam!")
	_record(outcome)
	_show(text, [["Continuar", "_close_" + outcome, true]])

func _say(intent: String, fallback: String) -> String:
	return mgr._line_or(_leader, intent, [fallback]) if _leader else fallback

func _set_rep(v: int) -> void:
	var old := NpcManager.rep_of(_vid)
	if v != old:
		GameData.village_rep[_vid] = v
		mgr.reputation_changed.emit(_vid, v, v - old, "judged")

func _record(outcome: String) -> void:
	var escolta := _escorts.filter(func(g): return is_instance_valid(g))
	var papeis := mgr.papeis_de(escolta, "escolta")
	var w: Array = papeis.keys()
	if _leader:
		papeis[_leader.def.id] = "juiz"
		w.append(_leader.def.id)
	mgr.record_event("judged", {"village": _vid, "outcome": outcome, "fine": fine_amount() if outcome == "fine" else 0,
		"leader": _leader.def.id if _leader else "", "papeis": papeis}, player.global_position, w)

func _finish(outcome: String) -> void:
	_panel.visible = false
	get_tree().paused = false
	_court_open = false
	var vid := _vid
	_end_escort()
	match outcome:
		"cell":
			_cell_night()
		"refuse":
			mgr.resume_hostility(vid, NpcManager.HOSTILE_KILL_MS)

# Julgado dentro da sede: acorda na cela dela (ponto "cell" da sala)
func _cell_night() -> void:
	var it = world.get("interior")
	var cell: Vector2 = it.spot_pos("cell") if it and it.spots.has("cell") else Vector2.INF
	await world.sleep(CELL_WAKE_HOUR, "Você passou a noite na cela. Está livre.", "cell", cell)

# ─── Tela do julgamento ──────────────────────────────────────────────────────

func _build_ui() -> void:
	_panel = PanelContainer.new()
	_panel.theme_type_variation = &"HudPanel"
	_panel.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_panel.custom_minimum_size = Vector2(560, 0)
	_panel.offset_left = -280
	_panel.offset_right = 280
	_panel.offset_top = -250
	_panel.offset_bottom = -30
	_panel.visible = false
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	var head := Label.new()
	head.text = "Julgamento"
	head.add_theme_font_size_override("font_size", 18)
	head.add_theme_color_override("font_color", Color(1, 0.85, 0.45))
	box.add_child(head)
	_text = Label.new()
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text.add_theme_font_size_override("font_size", 16)
	_text.add_theme_color_override("font_color", Color(1, 0.97, 0.9))
	_text.add_theme_constant_override("outline_size", 3)
	_text.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	box.add_child(_text)
	_buttons = VBoxContainer.new()
	box.add_child(_buttons)
	_panel.add_child(box)
	add_child(_panel)

func _show(text: String, opts: Array) -> void:
	_text.text = text
	for c in _buttons.get_children():
		c.queue_free()
	for i in opts.size():
		var o: Array = opts[i]
		var b := Button.new()
		b.text = "%d. %s" % [i + 1, o[0]]
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.add_theme_font_size_override("font_size", 15)
		b.disabled = not bool(o[2])
		var k := str(o[1])
		b.pressed.connect(func(): _pick(k))
		_buttons.add_child(b)
	_panel.visible = true

func _pick(k: String) -> void:
	if k.begins_with("_close_"):
		_finish(k.substr(7))
	else:
		_choose(k)

func _unhandled_input(ev: InputEvent) -> void:
	if not _panel.visible or not ev is InputEventKey or not ev.pressed or ev.echo:
		return
	var i := int(ev.keycode) - KEY_1
	var bs := _buttons.get_children()
	if i >= 0 and i < bs.size() and not bs[i].disabled:
		bs[i].emit_signal("pressed")
		get_viewport().set_input_as_handled()
