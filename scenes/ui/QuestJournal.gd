extends CanvasLayer
class_name QuestJournal
# Missões na tela:
#  - rastreador na HUD (canto direito): missão acompanhada + objetivos do nó
#    atual com caixinha marcada/desmarcada e progresso (2/3)
#  - diário (tecla J, pausa o jogo): ativas e encerradas; detalhe com o texto
#    do nó atual, objetivos, o caminho já percorrido na árvore e o final

const KEY := KEY_J
const TRACK_W := 230.0

var quests: QuestSystem
var _tracker: PanelContainer
var _tracker_box: VBoxContainer
var _journal: PanelContainer
var _list: VBoxContainer
var _detail: VBoxContainer
var _selected := ""
var _dirty := true
var _mode := "quests"          # "quests" ou "log" (registro do jogador)
var _t := 0.0

# Caixinha marcada/desmarcada (desenhada; sem foco nem clique)
static func _box(checked: bool, optional := false) -> Control:
	var c := TextureRect.new()
	c.texture = _BOX_ON if checked else _BOX_OFF
	c.custom_minimum_size = Vector2(12, 12)
	c.stretch_mode = TextureRect.STRETCH_KEEP_CENTERED
	c.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	c.modulate.a = 0.55 if optional and not checked else 1.0
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return c

static var _BOX_ON: Texture2D = _make_box(true)
static var _BOX_OFF: Texture2D = _make_box(false)

static func _make_box(on: bool) -> Texture2D:
	var img := Image.create(12, 12, false, Image.FORMAT_RGBA8)
	var edge := Color(0.95, 0.9, 0.75)
	for i in 12:
		for j in 12:
			var border := i == 0 or j == 0 or i == 11 or j == 11
			img.set_pixel(i, j, edge if border else Color(0, 0, 0, 0.35))
	if on:
		var tick := Color(0.55, 1.0, 0.55)
		for p in [Vector2i(2, 6), Vector2i(3, 7), Vector2i(4, 8), Vector2i(5, 7), Vector2i(6, 6), Vector2i(7, 5), Vector2i(8, 4), Vector2i(9, 3),
				Vector2i(2, 5), Vector2i(3, 6), Vector2i(4, 7), Vector2i(5, 6), Vector2i(6, 5), Vector2i(7, 4), Vector2i(8, 3), Vector2i(9, 2)]:
			img.set_pixelv(p, tick)
	return ImageTexture.create_from_image(img)

func setup(qs: QuestSystem) -> void:
	quests = qs
	quests.changed.connect(func(qid):
		_dirty = true
		if quests.status(str(qid)) == "active" and str(qid) == quests.tracked():
			_selected = str(qid)
	)

func _ready() -> void:
	layer = 12
	process_mode = Node.PROCESS_MODE_ALWAYS
	_tracker = PanelContainer.new()
	_tracker.theme_type_variation = &"HudPanel"
	_tracker.anchor_left = 1.0
	_tracker.anchor_right = 1.0
	_tracker.offset_left = -TRACK_W - 10
	_tracker.offset_right = -10
	_tracker.offset_top = 150
	_tracker.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_tracker.modulate.a = 0.9
	_tracker_box = VBoxContainer.new()
	_tracker_box.add_theme_constant_override("separation", 2)
	_tracker.add_child(_tracker_box)
	add_child(_tracker)
	_build_journal()

func _process(delta: float) -> void:
	_t += delta
	if _t < 0.5 and not _dirty:
		return
	_t = 0.0
	_dirty = false
	_refresh_tracker()
	if _journal.visible:
		_refresh_journal()

# ─── Rastreador ──────────────────────────────────────────────────────────────

func _refresh_tracker() -> void:
	for c in _tracker_box.get_children():
		c.queue_free()
	var qid := quests.tracked() if quests else ""
	_tracker.visible = qid != "" and not _journal.visible
	if qid == "":
		return
	var q := QuestDB.get_quest(qid)
	var heading := quests.display_title(qid)
	_tracker_box.add_child(_label(heading, 13, Color(1, 0.85, 0.45)))
	var n := quests.current_node(qid)
	if n.has("title") and quests.fill(qid, str(n.title)) != heading:
		_tracker_box.add_child(_label(quests.fill(qid, str(n.title)), 11, Color(0.9, 0.9, 0.9, 0.85)))
	_objectives(_tracker_box, qid, n, 11)
	_tracker_box.add_child(_label("J: diário", 9, Color(1, 1, 1, 0.4)))

func _objectives(box: VBoxContainer, qid: String, n: Dictionary, fs: int) -> void:
	var st := quests.state(qid)
	for o in n.get("objectives", []):
		var done: bool = st.get("obj", {}).has(str(o.get("id", "")))
		# implícito: opcional só aparece depois de feito (registro do que descobri)
		var opt := bool(o.get("optional", false))
		if (bool(o.get("hidden", false)) or (opt and not bool(o.get("show", false)))) and not done:
			continue
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 5)
		row.add_child(_box(done, bool(o.get("optional", false))))
		var txt := quests.fill(qid, str(o.get("text", o.get("id", ""))))
		var pr := quests.objective_progress(qid, o)
		if not pr.is_empty() and str(o.get("type")) != "wait":
			txt += "  %d/%d" % [pr[0], pr[1]]
		if opt and not done and not "(opcional)" in txt:
			txt += " (opcional)"
		if opt and done:
			txt = txt.replace(" (opcional)", "")
		var l := _label(txt, fs, Color(0.6, 0.75, 0.6) if done else Color(1, 1, 1))
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size.x = TRACK_W - 30
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(l)
		box.add_child(row)

# ─── Diário ──────────────────────────────────────────────────────────────────

func _build_journal() -> void:
	_journal = PanelContainer.new()
	_journal.theme_type_variation = &"HudPanel"
	_journal.set_anchors_preset(Control.PRESET_CENTER)
	_journal.custom_minimum_size = Vector2(640, 440)
	_journal.offset_left = -320
	_journal.offset_right = 320
	_journal.offset_top = -220
	_journal.offset_bottom = 220
	_journal.visible = false
	var root := VBoxContainer.new()
	root.add_theme_constant_override("separation", 6)
	var head := HBoxContainer.new()
	head.add_theme_constant_override("separation", 8)
	for m in [["quests", "Missões"], ["log", "Registro"]]:
		var b := Button.new()
		b.text = m[1]
		b.add_theme_font_size_override("font_size", 15)
		b.pressed.connect(func(): _mode = m[0]; _refresh_journal())
		head.add_child(b)
	root.add_child(head)
	var cols := HBoxContainer.new()
	cols.size_flags_vertical = Control.SIZE_EXPAND_FILL
	cols.add_theme_constant_override("separation", 12)
	var ls := ScrollContainer.new()
	ls.custom_minimum_size = Vector2(200, 0)
	_list = VBoxContainer.new()
	_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ls.add_child(_list)
	cols.add_child(ls)
	cols.add_child(VSeparator.new())
	var ds := ScrollContainer.new()
	ds.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ds.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_detail = VBoxContainer.new()
	_detail.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_detail.add_theme_constant_override("separation", 4)
	ds.add_child(_detail)
	cols.add_child(ds)
	root.add_child(cols)
	root.add_child(_label("J ou Esc: fechar", 11, Color(1, 1, 1, 0.5)))
	_journal.add_child(root)
	add_child(_journal)

func is_open() -> bool:
	return _journal.visible

func toggle() -> void:
	if _journal.visible:
		close()
	else:
		open()

func open() -> void:
	if get_tree().paused:
		return      # outro menu (pausa) aberto
	_journal.visible = true
	get_tree().paused = true
	if _selected == "" or quests.status(_selected) == "none":
		_selected = quests.tracked()
	_refresh_journal()
	_refresh_tracker()

func close() -> void:
	_journal.visible = false
	get_tree().paused = false
	_dirty = true

func _input(event: InputEvent) -> void:
	if not event is InputEventKey or not event.pressed or event.echo:
		return
	if event.physical_keycode == KEY:
		toggle()
		get_viewport().set_input_as_handled()
	elif _journal.visible and event.is_action_pressed("pause"):
		close()
		get_viewport().set_input_as_handled()

func _refresh_journal() -> void:
	for c in _list.get_children():
		c.queue_free()
	if _mode == "log":
		_show_log()
		return
	var active: Array = []
	var ended: Array = []
	for qid in GameData.quests:
		(active if quests.status(qid) == "active" else ended).append(str(qid))
	if active.is_empty() and ended.is_empty():
		_list.add_child(_label("Nenhuma missão ainda.\nConverse com as pessoas.", 12, Color(1, 1, 1, 0.6)))
	var hinted: Array = []
	for qid in GameData.quest_hints:
		if quests.status(str(qid)) == "none":
			hinted.append(str(qid))
	for group in [["Em andamento", active], ["Pistas", hinted], ["Encerradas", ended]]:
		if group[1].is_empty():
			continue
		_list.add_child(_label(group[0], 11, Color(1, 1, 1, 0.5)))
		for qid in group[1]:
			var b := Button.new()
			var q := QuestDB.get_quest(qid)
			var mark := "▸ " if qid == quests.tracked() else ""
			b.text = mark + (str(q.get("hint_title", "???")) if quests.status(qid) == "none" else quests.display_title(qid))
			b.alignment = HORIZONTAL_ALIGNMENT_LEFT
			b.flat = qid != _selected
			b.add_theme_font_size_override("font_size", 12)
			b.pressed.connect(func(): _selected = qid; _refresh_journal())
			_list.add_child(b)
	if _selected == "" and not active.is_empty():
		_selected = active[0]
	_show_detail(_selected)

func _show_detail(qid: String) -> void:
	for c in _detail.get_children():
		c.queue_free()
	if qid == "":
		return
	if quests.status(qid) == "none":
		# só uma pista: missão ainda não começou
		if quests.hint_for(qid) != "":
			_detail.add_child(_label(str(QuestDB.get_quest(qid).get("hint_title", "???")), 16, Color(1, 0.85, 0.45)))
			_detail.add_child(_label("Pista", 10, Color(1, 1, 1, 0.5)))
			_detail.add_child(_wrap(quests.fill(qid, quests.hint_for(qid)), 13, Color(0.9, 0.9, 0.85)))
		return
	var q := QuestDB.get_quest(qid)
	var st := quests.state(qid)
	var unknown: bool = quests.is_unknown(qid)
	var kinds := {"main": "Missão principal", "side": "Missão secundária"}
	_detail.add_child(_label(quests.display_title(qid), 16, Color(1, 0.85, 0.45)))
	_detail.add_child(_label("Descoberta" if unknown else str(kinds.get(str(q.get("kind", "side")), "Missão")), 10, Color(1, 1, 1, 0.5)))
	if q.has("summary") and not unknown and not quests.is_anonymous(qid):
		_detail.add_child(_wrap(quests.fill(qid, str(q.summary)), 12, Color(0.9, 0.9, 0.85)))
	_detail.add_child(HSeparator.new())
	var status := quests.status(qid)
	if status == "active":
		var n := quests.current_node(qid)
		_detail.add_child(_label(quests.fill(qid, str(n.get("title", "Agora"))), 13, Color(1, 1, 1)))
		if n.has("text"):
			_detail.add_child(_wrap(quests.fill(qid, str(n.text)), 12, Color(0.85, 0.85, 0.8)))
		if quests.hint_for(qid) != "":
			_detail.add_child(_wrap("Pista: " + quests.fill(qid, quests.hint_for(qid)), 12, Color(1, 0.9, 0.6)))
		_objectives(_detail, qid, n, 12)
		var row := HBoxContainer.new()
		if qid != quests.tracked():
			var tb := Button.new()
			tb.text = "Acompanhar"
			tb.pressed.connect(func(): GameData.quest_tracked = qid; _refresh_journal())
			row.add_child(tb)
		if bool(q.get("can_abandon", true)):
			var ab := Button.new()
			ab.text = "Abandonar"
			ab.pressed.connect(func(): quests.abandon(qid); _refresh_journal())
			row.add_child(ab)
		_detail.add_child(row)
	else:
		var end_id := str(st.get("ending", ""))
		var end_node: Dictionary = q.get("nodes", {}).get(end_id, {})
		var col := Color(0.55, 1, 0.55) if status == "done" else Color(1, 0.5, 0.45)
		_detail.add_child(_label(("Concluída" if status == "done" else "Falhou") + (": " + str(end_node.get("title", "")) if end_node.has("title") else ""), 13, col))
		if end_node.has("text"):
			_detail.add_child(_wrap(quests.fill(qid, str(end_node.text)), 12, Color(0.85, 0.85, 0.8)))
	# caminho na árvore: os nós por onde já passou
	var path: Array = st.get("path", [])
	if path.size() > 1:
		_detail.add_child(HSeparator.new())
		_detail.add_child(_label("O que aconteceu", 11, Color(1, 1, 1, 0.5)))
		for i in path.size() - (1 if status == "active" else 0):
			var pn: Dictionary = q.get("nodes", {}).get(str(path[i]), {})
			if pn.has("end"):
				continue
			var row := HBoxContainer.new()
			row.add_theme_constant_override("separation", 5)
			row.add_child(_box(true))
			row.add_child(_label(quests.fill(qid, str(pn.get("done_text", pn.get("title", path[i])))), 11, Color(0.7, 0.75, 0.7)))
			_detail.add_child(row)

func _label(text: String, fs: int, col: Color) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", fs)
	l.add_theme_color_override("font_color", col)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	l.add_theme_constant_override("outline_size", 3)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l

func _wrap(text: String, fs: int, col: Color) -> Label:
	var l := _label(text, fs, col)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = 380
	return l

# ─── Registro do jogador (PlayerLog) ────────────────────────────────────────
const LOG_SHOW := 300
const COUNT_PT := {"kill": "Inimigos mortos", "talk": "Conversas", "ask": "Perguntas",
	"got_item": "Itens pegos", "lost_item": "Itens usados/perdidos", "action": "Golpes e feitiços",
	"hurt": "Dano recebido", "enter_place": "Lugares visitados", "enter_building": "Construções",
	"theft": "Roubos", "crime_reported": "Denúncias", "saved_npc": "Pessoas salvas",
	"helped": "Ajudas", "quest_done": "Missões concluídas", "player_down": "Quedas",
	"level_up": "Níveis", "travel": "Passos andados"}

func _show_log() -> void:
	for c in _detail.get_children():
		c.queue_free()
	_list.add_child(_label("Totais", 13, Color(1, 0.85, 0.45)))
	for k in COUNT_PT:
		var v := PlayerLog.count(k)
		if v <= 0.0:
			continue
		if k == "travel":
			v = roundf(v / 16.0)
		_list.add_child(_label("%s: %d" % [COUNT_PT[k], int(v)], 12, Color(0.93, 0.88, 0.78)))
	_detail.add_child(_label("O que você fez (mais recente primeiro)", 14, Color(1, 0.85, 0.45)))
	var day := -9999
	for e in PlayerLog.recent(LOG_SHOW):
		if int(e.get("day", 0)) != day:
			day = int(e.get("day", 0))
			_detail.add_child(_label("Dia %d" % day, 12, Color(1, 1, 1, 0.5)))
		var h := float(e.get("h", 0.0))
		var t := "%02d:%02d  %s" % [int(h), int(fmod(h, 1.0) * 60.0), PlayerLog.describe(e)]
		_detail.add_child(_wrap(t, 12, Color(0.93, 0.88, 0.78)))
