extends ColorRect
class_name Folha

# Papel do jogo: nota solta ou caderno aberto. Usado pelas notas (NoteView) e pelo
# diário (QuestJournal). A tinta escreve em fileiras de PAUTA px, em cima das linhas.
# Cores e o tipo de folha de cada nota: data/ui/folhas.json.

const DATA := "res://data/ui/folhas.json"
const PAUTA := 24.0
const FONTE := 16
const TITULO := 20
const CADERNO := Vector2(640, 440)
const LINHA_1 := 62.0          # primeira linha riscada do caderno
const PAGINA_X: Array[float] = [38.0, 348.0]
const PAGINA_W := 254.0
const FILEIRAS := 15           # por página, contando a do título

static var _cfg: Dictionary = {}

static func cfg() -> Dictionary:
	if _cfg.is_empty():
		_cfg = JSON.parse_string(FileAccess.get_file_as_string(DATA))
	return _cfg

static func cor(nome: String) -> Color:
	return Color(str(cfg()[nome]))

static func tipo_da_nota(id: String) -> String:
	return str(cfg().notas.get(id, cfg().padrao))

static func nova(caderno: bool, tamanho: Vector2) -> Folha:
	var f := Folha.new()
	f.custom_minimum_size = tamanho
	f.size = tamanho
	var m := ShaderMaterial.new()
	m.shader = load("res://ui/shaders/folha.gdshader")
	m.set_shader_parameter("size", tamanho)
	m.set_shader_parameter("tipo", int(caderno))
	m.set_shader_parameter("pauta", PAUTA)
	m.set_shader_parameter("topo", LINHA_1)
	for k in ["papel", "couro"]:
		m.set_shader_parameter(k, PackedColorArray(cfg()[k].map(func(c): return Color(str(c)))))
	f.material = m
	return f

static func centrar(c: Control, tamanho: Vector2) -> void:
	c.set_anchors_preset(Control.PRESET_CENTER)
	c.offset_left = -tamanho.x / 2.0
	c.offset_right = tamanho.x / 2.0
	c.offset_top = -tamanho.y / 2.0
	c.offset_bottom = tamanho.y / 2.0

# a letra do jogo, inclinada (o pensamento do personagem)
static func italico() -> Font:
	var v := FontVariation.new()
	v.base_font = ThemeDB.get_project_theme().default_font
	v.variation_transform = Transform2D(Vector2(1, 0.2), Vector2(0, 1), Vector2.ZERO)
	return v

# topo da fileira n (0 = título) dentro do caderno
static func fileira(n: int) -> float:
	return LINHA_1 - PAUTA + 1.0 + PAUTA * n

static func _limpa(c: Control, cor_txt: Color) -> void:
	c.add_theme_color_override("font_color", cor_txt)
	c.add_theme_constant_override("outline_size", 0)
	c.add_theme_color_override("font_shadow_color", Color.TRANSPARENT)

# escreve em `onde`, com a base das letras na linha; devolve o y da próxima fileira
static func escreve(onde: Control, texto: String, x: float, y: float, w: float, cor_txt: Color,
		fs := FONTE, alinha := HORIZONTAL_ALIGNMENT_LEFT) -> float:
	var l := Label.new()
	l.text = texto
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.horizontal_alignment = alinha
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.add_theme_font_size_override("font_size", fs)
	_limpa(l, cor_txt)
	l.custom_minimum_size.x = w
	onde.add_child(l)
	var fonte := l.get_theme_font("font")
	l.add_theme_constant_override("line_spacing", int(PAUTA - fonte.get_height(fs)))
	l.position = Vector2(x, y + roundf(fonte.get_ascent(FONTE) - fonte.get_ascent(fs)))
	l.size = Vector2(w, 0)
	return y + PAUTA * maxi(1, l.get_line_count())

# o mesmo, mas clicável
static func link(onde: Control, texto: String, x: float, y: float, w: float, cor_txt: Color, acao: Callable) -> float:
	var fim := escreve(onde, texto, x, y, w, cor_txt)
	var l: Label = onde.get_child(-1)
	var b := Button.new()
	for s in ["normal", "hover", "pressed", "focus", "disabled"]:
		b.add_theme_stylebox_override(s, StyleBoxEmpty.new())
	b.position = Vector2(x, y)
	b.size = Vector2(w, fim - y)
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	var acende := func(on: bool): l.add_theme_color_override("font_color", cor("destaque") if on else cor_txt)
	b.mouse_entered.connect(acende.bind(true))
	b.mouse_exited.connect(acende.bind(false))
	b.focus_entered.connect(acende.bind(true))
	b.focus_exited.connect(acende.bind(false))
	b.pressed.connect(acao)
	onde.add_child(b)
	return fim

# quebra o texto nas fileiras que cabem na largura
static func linhas(texto: String, w: float) -> PackedStringArray:
	var saida := PackedStringArray()
	var fonte := ThemeDB.get_project_theme().default_font
	for par in texto.split("\n"):
		var tp := TextParagraph.new()
		tp.width = w
		tp.add_string(par, fonte, FONTE)
		for i in tp.get_line_count():
			var r := tp.get_line_range(i)
			saida.append(par.substr(r.x, r.y - r.x).strip_edges())
	return saida
