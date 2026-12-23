extends CanvasLayer
class_name NoteView
# Leitura de notas: papel solto ou caderno (data/ui/folhas.json). Pausa o jogo;
# interagir ou clique vira a página e, na última, fecha; Esc fecha.
# Parágrafos separados por \n\n.

const NOTA_W := 440.0
const MARGEM := Vector2(40, 30)

var _title := ""
var _text := ""
var _book := false
var _pages: Array = []      # cada par de páginas do caderno: [esquerda, direita]
var _spread := 0
var _sheet: Folha
var _hint: Control
var _opened_ms := 0

static func open(tree: SceneTree, title: String, text: String, book := false) -> void:
	if tree.root.get_node_or_null("NoteView"):
		return
	var v := NoteView.new()
	v.name = "NoteView"
	v._title = title
	v._text = text
	v._book = book
	tree.root.add_child(v)

func _ready() -> void:
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS
	_opened_ms = Time.get_ticks_msec()
	var dim := ColorRect.new()
	dim.color = Color(0, 0, 0, 0.45)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(dim)
	if _book:
		_paginate()
	_show_spread()
	get_tree().paused = true

# o título ocupa as duas primeiras fileiras da primeira página
func _paginate() -> void:
	var lines := Folha.linhas(_text, Folha.PAGINA_W)
	var page := PackedStringArray()
	var room := Folha.FILEIRAS - (2 if _title != "" else 0)
	var pages: Array = []
	for l in lines:
		if page.is_empty() and l == "":
			continue            # página não começa com fileira em branco
		page.append(l)
		if page.size() == room:
			pages.append(page)
			page = PackedStringArray()
			room = Folha.FILEIRAS
	pages.append(page)
	for i in range(0, pages.size(), 2):
		_pages.append(pages.slice(i, i + 2))

func _show_spread() -> void:
	if _sheet:
		_sheet.queue_free()
		_hint.queue_free()
	var ink := Folha.cor("tinta")
	var sz := Folha.CADERNO
	if _book:
		_sheet = Folha.nova(true, sz)
		var first := 0
		if _spread == 0 and _title != "":
			Folha.escreve(_sheet_in(sz), _title, Folha.PAGINA_X[0], Folha.fileira(0), Folha.PAGINA_W, ink, Folha.TITULO)
			first = 2
		else:
			_sheet_in(sz)
		for i in _pages[_spread].size():
			Folha.escreve(_sheet, "\n".join(_pages[_spread][i]), Folha.PAGINA_X[i],
				Folha.fileira(first if i == 0 else 0), Folha.PAGINA_W, ink)
	else:
		var w := NOTA_W - MARGEM.x * 2.0
		sz = Vector2(NOTA_W, MARGEM.y * 2.0 + Folha.PAUTA * Folha.linhas(_text, w).size() + (Folha.PAUTA + 12.0 if _title != "" else 0.0))
		_sheet = Folha.nova(false, sz)
		_sheet_in(sz)
		var y := MARGEM.y
		if _title != "":
			y = Folha.escreve(_sheet, _title, MARGEM.x, y, w, ink, Folha.TITULO) + 12.0
		Folha.escreve(_sheet, _text, MARGEM.x, y, w, ink)
	_hint = Control.new()
	Folha.centrar(_hint, sz)
	add_child(_hint)
	Folha.escreve(_hint, "Espaço: virar a página" if _has_next() else "Espaço: fechar", 0, sz.y + 8.0, sz.x,
		Color(1, 1, 1, 0.75), 14, HORIZONTAL_ALIGNMENT_CENTER)

func _sheet_in(sz: Vector2) -> Folha:
	Folha.centrar(_sheet, sz)
	add_child(_sheet)
	return _sheet

func _has_next() -> bool:
	return _spread + 1 < _pages.size()

func _input(e: InputEvent) -> void:
	if Time.get_ticks_msec() - _opened_ms < 250:
		return
	var leave := e.is_action_pressed("ui_cancel")
	var next: bool = e.is_action_pressed("interact") or (e is InputEventMouseButton and e.pressed)
	if not leave and not next:
		return
	get_viewport().set_input_as_handled()
	if next and _has_next():
		_spread += 1
		_opened_ms = Time.get_ticks_msec()
		_show_spread()
		return
	get_tree().paused = false
	queue_free()
