extends CanvasLayer
class_name QuestJournal
# Missões na tela:
#  - rastreador na HUD (canto direito): missão acompanhada + objetivos do nó
#    atual com caixinha marcada/desmarcada e progresso (2/3)
#  - diário (tecla J, pausa o jogo), num caderno aberto (Folha): à esquerda a lista,
#    à direita o texto do nó atual, objetivos, o caminho já percorrido e o final
#  - pensamento do personagem: "+" ao lado da anotação que tem um, fechado por
#    padrão; no diário abre com o clique, nos dois com a tecla "pensamento"

const KEY := KEY_J
const TRACK_W := 230.0

var quests: QuestSystem
var _tracker: PanelContainer
var _tracker_box: VBoxContainer
var _journal: Control
var _tabs: Array[Button] = []
var _list: Control             # página esquerda
var _detail: Control           # página direita
var _selected := ""
var _dirty := true
var _mode := "quests"          # "quests" ou "log" (registro do jogador)
var _t := 0.0
var _abertos := {}             # chave -> pensamento aberto (mudou o texto: fecha)
var _no_canto: Array = []      # pensamentos com "+" no rastreador
var _no_diario: Array = []     # idem, na página do diário
var _mostrar := ""             # pensamento recém-aberto: a página rola até ele
var _rodape: Label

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

static var _BOX_ON: Texture2D = _make_box(true, Color(0.95, 0.9, 0.75), Color(0, 0, 0, 0.35), Color(0.55, 1.0, 0.55))
static var _BOX_OFF: Texture2D = _make_box(false, Color(0.95, 0.9, 0.75), Color(0, 0, 0, 0.35))
static var _INK_ON: Texture2D = _make_box(true, Folha.cor("tinta"), Color.TRANSPARENT, Folha.cor("destaque"), 2)
static var _INK_OFF: Texture2D = _make_box(false, Folha.cor("tinta"), Color.TRANSPARENT, Color.TRANSPARENT, 2)

static func _make_box(on: bool, edge: Color, fill: Color, tick := Color.WHITE, border_w := 1) -> Texture2D:
	var img := Image.create(12, 12, false, Image.FORMAT_RGBA8)
	for i in 12:
		for j in 12:
			var border := mini(mini(i, j), mini(11 - i, 11 - j)) < border_w
			img.set_pixel(i, j, edge if border else fill)
	if on:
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
	_refresh_tracker()
	if _journal.visible and _dirty:
		_refresh_journal()
	_dirty = false

# ─── Rastreador ──────────────────────────────────────────────────────────────

func _refresh_tracker() -> void:
	_no_canto.clear()
	for c in _tracker_box.get_children():
		c.queue_free()
	var qid := quests.tracked() if quests else ""
	_tracker.visible = qid != "" and not _journal.visible
	if qid == "":
		return
	var q := QuestDB.get_quest(qid)
	var heading := quests.display_title(qid) + _espera_de(qid)
	var n := quests.current_node(qid)
	var nota := _label(heading, 13, Color(1, 0.85, 0.45))
	if n.has("title") and quests.fill(qid, str(n.title)) != quests.display_title(qid):
		_tracker_box.add_child(nota)
		nota = _label(quests.fill(qid, str(n.title)), 11, Color(0.9, 0.9, 0.9, 0.85))
	_canto(_tracker_box, nota, _pensa_no(qid))
	var dica := quests.em_espera(qid)
	if dica != "":
		var l := _label(dica, 11, Color(0.9, 0.9, 0.9, 0.85))
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size.x = TRACK_W - 16
		_tracker_box.add_child(l)
	_objectives(_tracker_box, qid, n, 11)
	_tracker_box.add_child(_label("J: diário", 9, Color(1, 1, 1, 0.4)))

# objetivos que o jogador pode ver no nó: [{done, optional, text}]
func _objective_rows(qid: String, n: Dictionary) -> Array:
	var rows: Array = []
	var st := quests.state(qid)
	for o in n.get("objectives", []):
		var done: bool = st.get("obj", {}).has(str(o.get("id", "")))
		var opt := bool(o.get("optional", false))
		if not quests.objective_visible(qid, o):
			continue
		var txt := quests.fill(qid, str(o.get("text", o.get("id", ""))))
		var pr := quests.objective_progress(qid, o)
		if not pr.is_empty() and str(o.get("type")) != "wait":
			txt += "  %d/%d" % [pr[0], pr[1]]
		if opt and not done and not "(opcional)" in txt:
			txt += " (opcional)"
		if opt and done:
			txt = txt.replace(" (opcional)", "")
		var nid := QuestRules.node(qid)
		var oid := str(o.get("id", ""))
		var p := {} if done else _pensa("%s/%s/%s" % [qid, nid, oid], qid, o, {"quest": qid, "node": nid, "obj": oid})
		rows.append({"done": done, "optional": opt, "text": txt, "pensa": p})
	return rows

func _objectives(box: VBoxContainer, qid: String, n: Dictionary, fs: int) -> void:
	for e in _objective_rows(qid, n):
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 5)
		row.add_child(_box(e.done, e.optional))
		var l := _label(e.text, fs, Color(0.6, 0.75, 0.6) if e.done else Color(1, 1, 1))
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size.x = TRACK_W - 30
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(l)
		_canto(box, row, e.pensa)

# ─── Pensamentos ─────────────────────────────────────────────────────────────

const ACAO := "pensamento"

# {} = nada a pensar sobre isto (sem "+")
func _pensa(chave: String, qid: String, fonte: Dictionary, log: Dictionary) -> Dictionary:
	var t := quests.pensamento(qid, fonte)
	return {} if t == "" else {"chave": chave, "texto": t, "log": log}

func _pensa_no(qid: String) -> Dictionary:
	var nid := QuestRules.node(qid)
	return _pensa(qid + "/" + nid, qid, quests.current_node(qid), {"quest": qid, "node": nid})

func _aberto(p: Dictionary) -> bool:
	return _abertos.get(p.chave) == p.texto

# abre ou fecha; só abrir vai para o PlayerLog (não é notícia)
func _abre(lista: Array, abrir: bool) -> void:
	for p in lista:
		if abrir and not _aberto(p):
			_abertos[p.chave] = p.texto
			_mostrar = p.chave
			PlayerLog.add(ACAO, p.log)
		elif not abrir:
			_abertos.erase(p.chave)

static func _tecla() -> String:
	return (InputMap.action_get_events(ACAO)[0] as InputEventKey).as_text_physical_keycode()

# linha do rastreador com "+ H" ao lado; aberto, o pensamento embaixo
func _canto(box: VBoxContainer, linha: Control, p: Dictionary) -> void:
	if p.is_empty():
		box.add_child(linha)
		return
	_no_canto.append(p)
	var row := HBoxContainer.new()
	linha.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(linha)
	var mais := _label("%s %s" % ["-" if _aberto(p) else "+", _tecla()], 11, Color(0.75, 0.85, 1.0))
	mais.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	row.add_child(mais)
	box.add_child(row)
	if _aberto(p):
		var l := _label(p.texto, 11, Color(0.75, 0.85, 1.0))
		l.add_theme_font_override("font", Folha.italico())
		l.add_theme_font_size_override("font_size", 12)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size.x = TRACK_W - 16
		box.add_child(l)

# texto do diário com "+" à direita da primeira linha; aberto, o pensamento embaixo
func _anotado(pagina: Control, texto: String, x: float, y: float, w: float, cor: Color, p: Dictionary) -> float:
	if p.is_empty():
		return Folha.escreve(pagina, texto, x, y, w, cor)
	_no_diario.append(p)
	var aberto := _aberto(p)
	Folha.link(pagina, "-" if aberto else "+", x + w - 14.0, y, 14.0, Folha.cor("destaque"),
		func(): _abre([p], not aberto); _refresh_journal())
	var fim := Folha.escreve(pagina, texto, x, y, w - 20.0, cor)
	if aberto:
		fim = Folha.escreve(pagina, p.texto, x + 12.0, fim, w - 12.0, Folha.cor("pensamento"))
		(pagina.get_child(-1) as Label).add_theme_font_override("font", Folha.italico())
		if p.chave == _mostrar:
			_rola_ate(pagina, fim)
	return fim

# rola de fileira em fileira até o pensamento caber na página
func _rola_ate(pagina: Control, fim: float) -> void:
	var sc := pagina.get_parent() as ScrollContainer
	for i in 2:
		await get_tree().process_frame     # a página ainda vai medir a altura nova
	var falta := fim - sc.scroll_vertical - sc.size.y
	if falta > 0.0:
		sc.scroll_vertical += int(ceilf(falta / Folha.PAUTA) * Folha.PAUTA)

# ─── Diário ──────────────────────────────────────────────────────────────────

# nomes dos tipos de missão (na ordem em que aparecem) e do "Em espera"
static var _nomes := {}

static func nomes() -> Dictionary:
	if _nomes.is_empty():
		_nomes = JSON.parse_string(FileAccess.get_file_as_string("res://data/ui/diario.json"))
	return _nomes

static func _tipo(qid: String) -> String:
	return str(QuestDB.get_quest(qid).get("tipo", ""))

func _espera_de(qid: String) -> String:
	return "" if quests.em_espera(qid) == "" else " · " + str(nomes().em_espera)

const TABS := [["quests", "Missões"], ["log", "Registro"], ["achados", "Achados"]]
const TAB_SIZE := Vector2(104, 50)

func _build_journal() -> void:
	_journal = Control.new()
	_journal.set_anchors_preset(Control.PRESET_FULL_RECT)
	_journal.visible = false
	add_child(_journal)
	var dim := ColorRect.new()
	dim.color = Color(0, 0, 0, 0.45)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	_journal.add_child(dim)
	var book := Control.new()
	Folha.centrar(book, Folha.CADERNO)
	_journal.add_child(book)
	for i in TABS.size():
		var b := Button.new()
		b.text = TABS[i][1]
		b.size = TAB_SIZE
		b.position.x = 36.0 + i * (TAB_SIZE.x + 8.0)
		b.alignment = HORIZONTAL_ALIGNMENT_CENTER
		var sb := StyleBoxFlat.new()
		sb.bg_color = Color(str(Folha.cfg().abas[i]))
		sb.border_color = sb.bg_color.darkened(0.3)
		sb.set_border_width_all(2)
		sb.content_margin_bottom = 22      # o texto fica na parte que sai do caderno
		for st in ["normal", "hover", "pressed", "focus"]:
			b.add_theme_stylebox_override(st, sb)
		b.add_theme_font_size_override("font_size", Folha.FONTE)
		b.pressed.connect(func(): _mode = TABS[i][0]; _refresh_journal(true))
		book.add_child(b)
		_tabs.append(b)
	book.add_child(Folha.nova(true, Folha.CADERNO))
	_list = _page(book, 0)
	_detail = _page(book, 1)
	Folha.escreve(book, "", 0, Folha.CADERNO.y + 8.0, Folha.CADERNO.x,
		Color(1, 1, 1, 0.75), 14, HORIZONTAL_ALIGNMENT_CENTER)
	_rodape = book.get_child(-1)

# página com rolagem de fileira em fileira: o texto nunca sai de cima das linhas
func _page(book: Control, i: int) -> Control:
	var sc := ScrollContainer.new()
	sc.position = Vector2(Folha.PAGINA_X[i], Folha.fileira(0) - PAGE_TOP)
	sc.size = Vector2(Folha.PAGINA_W + 16.0, PAGE_TOP + Folha.PAUTA * Folha.FILEIRAS)
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	sc.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_SHOW_NEVER
	var bar := sc.get_v_scroll_bar()
	bar.step = Folha.PAUTA
	bar.custom_step = Folha.PAUTA
	book.add_child(sc)
	var page := Control.new()
	page.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.add_child(page)
	return page

const PAGE_TOP := 4.0      # folga para o alto das letras do título

func _clear(page: Control, to_top: bool) -> void:
	for c in page.get_children():
		page.remove_child(c)
		c.queue_free()
	if to_top:
		(page.get_parent() as ScrollContainer).scroll_vertical = 0

func _close_page(page: Control, y: float) -> void:
	page.custom_minimum_size.y = y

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
	_refresh_journal(true)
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
	elif event.is_action_pressed(ACAO) and (_journal.visible or (_tracker.visible and not get_tree().paused)):
		# a tecla abre todos os que estão na tela; com todos abertos, fecha
		var lista := _no_diario if _journal.visible else _no_canto
		if lista.is_empty():
			return
		_abre(lista.duplicate(), not lista.all(_aberto))
		if _journal.visible:
			_refresh_journal()
		else:
			_refresh_tracker()
		get_viewport().set_input_as_handled()
	elif _journal.visible and event.is_action_pressed("pause"):
		close()
		get_viewport().set_input_as_handled()

func _refresh_journal(to_top := false) -> void:
	_desenha_diario(to_top)
	_mostrar = ""
	_rodape.text = "J ou Esc: fechar" + ("" if _no_diario.is_empty() else "   ·   %s: pensamento" % _tecla())

func _desenha_diario(to_top: bool) -> void:
	for i in _tabs.size():
		_tabs[i].visible = TABS[i][0] != "achados" or not GameData.discoveries.descoberta.is_empty() or not GameData.discoveries.curiosidade.is_empty() or not _versoes().is_empty()
		_tabs[i].position.y = -30.0 if TABS[i][0] == _mode else -24.0
	_clear(_list, to_top)
	_clear(_detail, to_top)
	_no_diario.clear()
	if _mode == "log":
		_show_log()
		return
	if _mode == "achados":
		_show_achados()
		return
	var ink := Folha.cor("tinta")
	var faint := Folha.cor("fraca")
	var w := Folha.PAGINA_W
	var y := PAGE_TOP
	var active: Array = []
	var ended: Array = []
	for qid in GameData.quests:
		if QuestDB.get_quest(str(qid)).is_empty():
			continue          # saiu do jogo: fica só no save
		(active if quests.status(qid) == "active" else ended).append(str(qid))
	var hinted: Array = []
	for qid in GameData.quest_hints:
		if quests.status(str(qid)) == "none":
			hinted.append(str(qid))
	if active.is_empty() and ended.is_empty() and hinted.is_empty():
		y = Folha.escreve(_list, "Nada anotado ainda.", 0, y, w, faint)
	if _selected != "" and QuestDB.get_quest(_selected).is_empty():
		_selected = ""
	var tipos := {}
	for qid in active + hinted + ended:
		tipos[_tipo(qid)] = true
	if _selected == "" and not active.is_empty():
		_selected = active[0]
	for group in [["Em andamento", active, ink], ["Pistas", hinted, ink], ["Encerradas", ended, faint]]:
		if group[1].is_empty():
			continue
		y = Folha.escreve(_list, group[0], 0, y, w, faint, 14)
		for tipo in nomes().tipos:
			var do_tipo: Array = group[1].filter(func(q): return _tipo(q) == tipo)
			if tipos.size() > 1 and not do_tipo.is_empty():
				y = Folha.escreve(_list, str(nomes().tipos[tipo]), 8, y, w - 8.0, faint, 14)
			for qid in do_tipo:
				var mark := "▸ " if qid == quests.tracked() else ""
				y = Folha.link(_list, mark + _title_of(qid), 0, y, w, Folha.cor("destaque") if qid == _selected else group[2],
					func(): _selected = qid; _refresh_journal(true))
		y += Folha.PAUTA
	_close_page(_list, y)
	if _selected != "":
		_close_page(_detail, _show_detail(_selected))

func _title_of(qid: String) -> String:
	return str(QuestDB.get_quest(qid).get("hint_title", "???")) if quests.status(qid) == "none" else quests.display_title(qid) + _espera_de(qid)

# escreve a missão na página direita; devolve onde parou
func _show_detail(qid: String) -> float:
	var ink := Folha.cor("tinta")
	var faint := Folha.cor("fraca")
	var red := Folha.cor("destaque")
	var w := Folha.PAGINA_W
	var gap := Folha.PAUTA
	var y := Folha.escreve(_detail, _title_of(qid), 0, PAGE_TOP, w, red, Folha.TITULO)
	var status := quests.status(qid)
	if status == "none":
		# só uma pista: missão ainda não começou
		return Folha.escreve(_detail, quests.fill(qid, quests.hint_for(qid)), 0, y + gap, w, ink)
	var q := QuestDB.get_quest(qid)
	var st := quests.state(qid)
	y += gap
	if q.has("summary") and not quests.is_unknown(qid) and not quests.is_anonymous(qid):
		y = Folha.escreve(_detail, quests.fill(qid, str(q.summary)), 0, y, w, ink) + gap
	if status == "active":
		var n := quests.current_node(qid)
		var p := _pensa_no(qid)
		if n.has("title") and quests.fill(qid, str(n.title)) != quests.display_title(qid):
			y = _anotado(_detail, quests.fill(qid, str(n.title)), 0, y, w, red, p)
			p = {}
		y = _anotado(_detail, quests.fill(qid, str(n.get("text", ""))), 0, y, w, ink, p)
		if quests.em_espera(qid) != "":
			y = Folha.escreve(_detail, quests.em_espera(qid), 0, y, w, red)
		if quests.hint_for(qid) != "":
			y = Folha.escreve(_detail, quests.fill(qid, quests.hint_for(qid)), 0, y, w, faint)
		y += gap
		for e in _objective_rows(qid, n):
			y = _tick(e.done, e.text, y, e.pensa)
	else:
		var end_node: Dictionary = q.get("nodes", {}).get(str(st.get("ending", "")), {})
		y = Folha.escreve(_detail, ("Concluída" if status == "done" else "Falhou")
			+ (": " + str(end_node.title) if end_node.has("title") else ""), 0, y, w, red)
		if end_node.has("text"):
			y = Folha.escreve(_detail, quests.fill(qid, str(end_node.text)), 0, y, w, ink)
	# caminho na árvore: os nós por onde já passou
	var path: Array = st.get("path", [])
	if path.size() > 1:
		y = Folha.escreve(_detail, "O que aconteceu", 0, y + gap, w, faint, 14)
		for i in path.size() - (1 if status == "active" else 0):
			var pn: Dictionary = q.get("nodes", {}).get(str(path[i]), {})
			if not pn.has("end"):
				y = _tick(true, quests.fill(qid, str(pn.get("done_text", pn.get("title", path[i])))), y)
	if status == "active":
		y += gap
		if qid != quests.tracked():
			y = Folha.link(_detail, "Acompanhar", 0, y, w, ink, func(): GameData.quest_tracked = qid; _refresh_journal())
		if bool(q.get("can_abandon", true)):
			y = Folha.link(_detail, "Abandonar", 0, y, w, faint, func(): quests.abandon(qid); _refresh_journal(true))
	return y

# caixinha a tinta com o texto ao lado
func _tick(done: bool, text: String, y: float, p := {}) -> float:
	var box := TextureRect.new()
	box.texture = _INK_ON if done else _INK_OFF
	box.position = Vector2(0, y + 4.0)
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_detail.add_child(box)
	return _anotado(_detail, text, 22, y, Folha.PAGINA_W - 22.0, Folha.cor("fraca" if done else "tinta"), p)

func _label(text: String, fs: int, col: Color) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", fs)
	l.add_theme_color_override("font_color", col)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	l.add_theme_constant_override("outline_size", 3)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l

# ─── Registro do jogador (PlayerLog) ────────────────────────────────────────
const LOG_SHOW := 300
const COUNT_PT := {"kill": "Inimigos mortos", "talk": "Conversas", "ask": "Perguntas",
	"got_item": "Itens pegos", "lost_item": "Itens usados/perdidos", "action": "Golpes e feitiços",
	"hurt": "Dano recebido", "enter_place": "Lugares visitados", "enter_building": "Construções",
	"theft": "Roubos", "crime_reported": "Denúncias", "saved_npc": "Pessoas salvas",
	"helped": "Ajudas", "quest_done": "Missões concluídas", "player_down": "Quedas",
	"level_up": "Níveis", "travel": "Passos andados"}

# O que ele juntou sobre o Fluxo (Discovery), nas palavras dele: o que viu, o que
# entendeu, o que combina com o quê. Sem tarefa nem contagem. A aba só existe
# depois da primeira descoberta.
func _show_achados() -> void:
	var y := _anotacoes(_list, "O que me intriga", "curiosidade", PAGE_TOP)
	y = _anotacoes(_list, "O que eu vi", "descoberta", y)
	var tinta := Folha.cor("tinta")
	for e in _versoes():
		var ev: Dictionary = Relacoes.dados().acontecimentos[e]
		y = Folha.escreve(_list, str(ev.nome), 0, y, Folha.PAGINA_W, Folha.cor("destaque"), Folha.TITULO)
		for p in _versoes()[e]:
			y = Folha.escreve(_list, "O povo %s: \"%s\"" % [Relacoes.povo(p).nome, ev.lados[p]], 0, y + Folha.PAUTA, Folha.PAGINA_W, tinta)
		y += Folha.PAUTA
	_close_page(_list, y)
	y = _anotacoes(_detail, "O que eu entendi", "conhecimento", PAGE_TOP)
	_close_page(_detail, _anotacoes(_detail, "O que combina", "conexao", y))

# A mesma história contada por mais de um povo: só aí vale anotar
func _versoes() -> Dictionary:
	var l := Relacoes.lados_ouvidos()
	for e in l.keys():
		if l[e].size() < 2:
			l.erase(e)
	return l

func _anotacoes(pagina: Control, titulo: String, registro: String, y: float) -> float:
	var ids := Discovery.em_ordem(registro)
	if ids.is_empty():
		return y
	y = Folha.escreve(pagina, titulo, 0, y, Folha.PAGINA_W, Folha.cor("destaque"), Folha.TITULO)
	for id in ids:
		var d: Dictionary = Discovery.dados()[registro][id]
		y = _anotado(pagina, str(d.texto), 0, y + Folha.PAUTA, Folha.PAGINA_W, Folha.cor("tinta"),
			_pensa("%s/%s" % [registro, id], "", d, {"ref": id}))
	return y + Folha.PAUTA

func _show_log() -> void:
	var ink := Folha.cor("tinta")
	var w := Folha.PAGINA_W
	var festa := str(Calendario.data(PlayerLog.day).get("nome", ""))
	var y := Folha.escreve(_list, Calendario.nome(PlayerLog.day) + ("" if festa == "" else ". " + festa), 0, PAGE_TOP, w, ink) + Folha.PAUTA
	y = Folha.escreve(_list, "Totais", 0, y, w, Folha.cor("destaque"), Folha.TITULO) + Folha.PAUTA
	for k in COUNT_PT:
		var v := PlayerLog.count(k)
		if v <= 0.0:
			continue
		if k == "travel":
			v = roundf(v / 16.0)
		y = Folha.escreve(_list, "%s: %d" % [COUNT_PT[k], int(v)], 0, y, w, ink)
	_close_page(_list, y)
	y = Folha.escreve(_detail, "O que você fez", 0, PAGE_TOP, w, Folha.cor("destaque"), Folha.TITULO)
	var day := -9999
	for e in PlayerLog.recent(LOG_SHOW):
		if int(e.get("day", 0)) != day:
			day = int(e.get("day", 0))
			y = Folha.escreve(_detail, Calendario.nome(day), 0, y + Folha.PAUTA, w, Folha.cor("fraca"), 14)
		var h := float(e.get("h", 0.0))
		y = Folha.escreve(_detail, "%02d:%02d  %s" % [int(h), int(fmod(h, 1.0) * 60.0), PlayerLog.describe(e)], 0, y, w, ink)
	_close_page(_detail, y)
