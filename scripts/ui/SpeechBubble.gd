extends Node2D
class_name SpeechBubble
# Balão de fala acima da cabeça (NPC ou jogador): fundo escuro, rabinho
# apontando para quem fala, texto digitado. Desenhado em espaço de TELA
# (CanvasLayer) para a fonte ficar nítida e legível em qualquer zoom; segue
# o dono a cada quadro e se empilha para não cobrir outros balões.

const MAX_W := 260.0
const FONT_SIZE := 15
const CHARS_PER_SEC := 45.0
const GAP := 4.0

static var _active: Array = []   # balões visíveis, na ordem em que abriram
# balões da conversa aberta (NPC e jogador): os outros somem enquanto ela dura
static var focus: Array = []
const HOLD := 1.0e9               # "até alguém responder"

var head := 30.0                  # altura da cabeça acima da origem do dono
var bg := Color(0.09, 0.07, 0.06, 0.92)
var border := Color(0.85, 0.75, 0.55, 0.7)
var text_color := Color(1, 0.97, 0.9)

var _layer: CanvasLayer
var _panel: PanelContainer
var _label: Label
var _tail: Polygon2D
var _left := 0.0
var _tween: Tween
var _shown := false

func _ready() -> void:
	_build()

func _exit_tree() -> void:
	_active.erase(self)

func _build() -> void:
	if _panel:
		return
	_layer = CanvasLayer.new()
	_layer.layer = 5
	add_child(_layer)
	_panel = PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(5)
	sb.content_margin_left = 8
	sb.content_margin_right = 8
	sb.content_margin_top = 4
	sb.content_margin_bottom = 5
	_panel.add_theme_stylebox_override("panel", sb)
	_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_layer.add_child(_panel)
	_label = Label.new()
	_label.add_theme_font_size_override("font_size", FONT_SIZE)
	_label.add_theme_color_override("font_color", text_color)
	_label.add_theme_constant_override("outline_size", 3)
	_label.add_theme_color_override("font_outline_color", Color(0.03, 0.02, 0.02, 0.9))
	_label.add_theme_constant_override("line_spacing", 1)
	_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_panel.add_child(_label)
	_tail = Polygon2D.new()
	_tail.color = border
	_tail.polygon = PackedVector2Array([Vector2(-6, 0), Vector2(6, 0), Vector2(0, 7)])
	_layer.add_child(_tail)
	_set_shown(false)

func _set_shown(on: bool) -> void:
	_shown = on
	_layer.visible = on
	if on:
		if not _active.has(self):
			_active.append(self)
	else:
		_active.erase(self)

func say(text: String, seconds: float) -> void:
	if text == "":
		return
	_build()
	_label.text = text
	var font := _label.get_theme_font("font")
	var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE).x
	var lw := minf(w + 2.0, MAX_W)
	_label.custom_minimum_size = Vector2(lw, 0)
	_panel.reset_size()
	_label.visible_ratio = 0.0
	if _tween:
		_tween.kill()
	_tween = create_tween()
	_tween.tween_property(_label, "visible_ratio", 1.0, maxf(text.length() / CHARS_PER_SEC, 0.05))
	_left = seconds
	_active.erase(self)   # reabriu: vai para o fim da pilha
	_set_shown(true)
	_place()

# posição na tela: acima da cabeça, presa à tela, acima de balões abertos antes
func _place() -> void:
	var tr := get_viewport().get_canvas_transform()
	var vr := get_viewport().get_visible_rect().size
	var sz := _panel.get_combined_minimum_size()
	_panel.size = sz
	var anchor := tr * (global_position + Vector2(0, -head - 4.0))
	var pos := Vector2(anchor.x - sz.x * 0.5, anchor.y - 8.0 - sz.y)
	pos.x = clampf(pos.x, 6.0, maxf(6.0, vr.x - sz.x - 6.0))
	var mine := focus.has(self)
	var order: Array = focus.filter(func(b): return is_instance_valid(b)) if mine else _active
	for other in order:
		if other == self:
			break
		if not is_instance_valid(other) or not other._shown or not other._layer.visible:
			continue
		var r: Rect2 = other.screen_rect().grow(GAP)
		if r.intersects(Rect2(pos, sz)):
			# sem espaço em cima, fica embaixo
			pos.y = r.position.y - sz.y if r.position.y - sz.y >= 6.0 else r.end.y
	pos.y = clampf(pos.y, 6.0, maxf(6.0, vr.y - sz.y - 6.0))
	_panel.position = pos.round()
	var tx := clampf(anchor.x, pos.x + 8.0, pos.x + sz.x - 8.0)
	_tail.position = Vector2(tx, pos.y + sz.y - 1.0).round()
	# rabinho só quando o balão está logo acima do dono
	_tail.visible = absf(pos.y + sz.y + 8.0 - anchor.y) < 4.0

# deixa o balão aberto sumir sozinho depois de `seconds`
func linger(seconds: float) -> void:
	if _shown:
		_left = seconds

# esconde todos os balões fora de `keep` (o mundo lá fora foi escondido)
static func hide_all_outside(keep: Node) -> void:
	for b in _active.duplicate():
		if is_instance_valid(b) and not (keep and keep.is_ancestor_of(b)):
			b.hide_now()

func hide_now() -> void:
	_left = 0.0
	if _panel:
		_set_shown(false)

func showing() -> bool:
	return _shown

func screen_rect() -> Rect2:
	if not _shown or _panel == null:
		return Rect2()
	return Rect2(_panel.position, _panel.size)

func finish_typing() -> void:
	if _tween:
		_tween.kill()
	if _label:
		_label.visible_ratio = 1.0

# tempo de leitura sugerido para um texto
static func read_time(text: String) -> float:
	return clampf(1.6 + text.length() / 14.0, 2.2, 7.0)

func _process(delta: float) -> void:
	if not _shown:
		return
	if _left > 0.0:
		_left -= delta
		if _left <= 0.0:
			_set_shown(false)
			return
	var others_hidden := not focus.is_empty() and not focus.has(self)
	_layer.visible = is_visible_in_tree() and not others_hidden
	if _layer.visible:
		_place()
