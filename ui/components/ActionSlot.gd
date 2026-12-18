@tool
extends Control
class_name ActionSlot
# Quadrado da barra de ações: ícone, tecla, contador e recarga.

const INK      := Color("120f17")
const IRON     := Color("4a4050")
const GOLD     := Color("c9a24a")
const GOLD_HI  := Color("f0d38a")
const TEXT     := Color("efe4cc")
const SLOT_SIZE := 52.0
const KEY_FONT := preload("res://ui/fonts/Jersey10-Regular.ttf")   # "Z" não vira "2"

@export var icon: Texture2D:
	set(v): icon = v; queue_redraw()
@export var key_text: String = "Z":
	set(v): key_text = v; queue_redraw()
@export var count: int = -1:          # -1 esconde o contador
	set(v): count = v; queue_redraw()
@export var available: bool = true:   # falso = sem stamina/itens
	set(v):
		if v and not available:
			_flash = 1.0                # brilha quando volta a ficar disponível
		available = v
		queue_redraw()
@export_range(0.0, 1.0) var cooldown: float = 0.0:   # fração restante
	set(v): cooldown = v; queue_redraw()

var _flash := 0.0
var _pulse := 0.0

@export var display_scale: float = 1.0:   # desenha o slot de 52 px nesta escala
	set(v):
		display_scale = v
		custom_minimum_size = Vector2(SLOT_SIZE, SLOT_SIZE) * v
		queue_redraw()

func _ready() -> void:
	custom_minimum_size = Vector2(SLOT_SIZE, SLOT_SIZE) * display_scale

func _process(delta: float) -> void:
	if _flash > 0.0:
		_flash = maxf(0.0, _flash - delta * 3.0)
		queue_redraw()
	if _pulse > 0.0:
		_pulse = maxf(0.0, _pulse - delta * 5.0)
		queue_redraw()

# Chamado quando a ação é usada: um "aperto" rápido no slot
func pulse() -> void:
	_pulse = 1.0

func _draw() -> void:
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE * display_scale)
	var s := SLOT_SIZE
	var ready_now := available and cooldown <= 0.0
	var inset := 3.0 * _pulse

	# Moldura
	draw_rect(Rect2(0, 0, s, s), Color("0b090e"))
	draw_rect(Rect2(2, 2, s - 4, s - 4), INK)
	var border := GOLD if ready_now else IRON
	draw_rect(Rect2(1, 1, s - 2, s - 2), border, false, 2.0)

	# Ícone
	if icon:
		var area := Rect2(8 + inset, 6 + inset, s - 16 - inset * 2, s - 16 - inset * 2)
		var tex_size := icon.get_size()
		var scale_f := minf(area.size.x / tex_size.x, area.size.y / tex_size.y)
		var draw_size := tex_size * scale_f
		var pos := area.position + (area.size - draw_size) / 2.0
		var tint := Color.WHITE if available else Color(0.35, 0.33, 0.38)
		draw_texture_rect(icon, Rect2(pos, draw_size), false, tint)

	# Recarga: cortina escura descendo de cima
	if cooldown > 0.0:
		draw_rect(Rect2(2, 2, s - 4, (s - 4) * cooldown), Color(0, 0, 0, 0.62))

	# Brilho ao ficar disponível
	if _flash > 0.0:
		draw_rect(Rect2(2, 2, s - 4, s - 4), Color(GOLD_HI, 0.45 * _flash))

	var font := get_theme_font("font", "HudLabel")
	# Tecla numa "mini-tecla" no canto superior esquerdo
	var kw := KEY_FONT.get_string_size(key_text, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x
	var cap := Rect2(-4, -6, kw + 8, 16)
	draw_rect(cap, Color("0b090e"))
	draw_rect(cap.grow(-1), Color("2a2331"))
	draw_rect(cap, GOLD if ready_now else IRON, false, 1.0)
	draw_string(KEY_FONT, Vector2(0, 7), key_text, HORIZONTAL_ALIGNMENT_LEFT, -1, 16,
		GOLD_HI if ready_now else Color("9b8f84"))
	# Contador (canto inferior direito)
	if count >= 0:
		var t := str(count)
		var w := font.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, 14).x
		_text(font, Vector2(s - w - 5, s - 4), t, 14, TEXT if count > 0 else Color("c8433a"))

func _text(font: Font, pos: Vector2, t: String, fsize: int, color: Color) -> void:
	draw_string_outline(font, pos, t, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize, 4, Color(0, 0, 0, 0.95))
	draw_string(font, pos, t, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize, color)
