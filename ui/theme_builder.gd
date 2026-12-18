extends SceneTree
# Gera res://ui/theme.tres — o tema "ferro e ouro" do jogo.
# Rodar de novo após mudar cores:
#   godot --headless --path . -s res://ui/theme_builder.gd
# Também gera res://default_bus_layout.tres (canais Music e SFX).
#
# Paleta tirada das molduras de images/gui/ (ferro escuro com detalhes dourados).

const INK         := Color("120f17")   # fundo mais escuro
const PANEL       := Color("1d1823")
const PANEL_LIGHT := Color("2a2331")
const PANEL_HOVER := Color("352c3d")
const IRON        := Color("4a4050")   # bordas neutras
const IRON_DARK   := Color("0b090e")
const GOLD_DIM    := Color("7a6233")
const GOLD        := Color("c9a24a")
const GOLD_HI     := Color("f0d38a")
const TEXT        := Color("efe4cc")   # pergaminho
const MUTED       := Color("9b8f84")
const DISABLED    := Color("5c5560")
const RED         := Color("c8433a")

func _initialize() -> void:
	var theme := build()
	var err := ResourceSaver.save(theme, "res://ui/theme.tres")
	print("theme.tres salvo: ", error_string(err))

	# Canais de áudio usados pelo menu de opções (Música / Efeitos -> Master)
	for bus_name in ["Music", "SFX"]:
		if AudioServer.get_bus_index(bus_name) < 0:
			AudioServer.add_bus()
			var idx := AudioServer.bus_count - 1
			AudioServer.set_bus_name(idx, bus_name)
			AudioServer.set_bus_send(idx, "Master")
	err = ResourceSaver.save(AudioServer.generate_bus_layout(), "res://default_bus_layout.tres")
	print("default_bus_layout.tres salvo: ", error_string(err))
	quit()

static func box(bg: Color, border: Color = Color.TRANSPARENT, width := 0, margin_h := 12.0, margin_v := 8.0) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(width)
	sb.set_corner_radius_all(0)          # cantos retos: combina com pixel art
	sb.anti_aliasing = false
	sb.content_margin_left = margin_h
	sb.content_margin_right = margin_h
	sb.content_margin_top = margin_v
	sb.content_margin_bottom = margin_v
	return sb

static func solid_texture(size: Vector2i, fill: Color, border: Color) -> ImageTexture:
	var img := Image.create(size.x, size.y, false, Image.FORMAT_RGBA8)
	img.fill(border)
	img.fill_rect(Rect2i(Vector2i(2, 2), size - Vector2i(4, 4)), fill)
	return ImageTexture.create_from_image(img)

static func build() -> Theme:
	var t := Theme.new()

	var font: FontFile = load("res://ui/fonts/PixelifySans.ttf")
	var title_font: FontFile = load("res://ui/fonts/Jersey10-Regular.ttf")
	var bold := FontVariation.new()
	bold.base_font = font
	bold.variation_opentype = { "wght": 650 }

	t.default_font = font
	t.default_font_size = 18

	# ── Label ──────────────────────────────────────────────────────────────
	t.set_color("font_color", "Label", TEXT)
	t.set_color("font_shadow_color", "Label", Color(0, 0, 0, 0.75))
	t.set_constant("shadow_offset_x", "Label", 2)
	t.set_constant("shadow_offset_y", "Label", 2)

	_variation(t, "TitleLabel", "Label")
	t.set_font("font", "TitleLabel", title_font)
	t.set_font_size("font_size", "TitleLabel", 136)
	t.set_color("font_color", "TitleLabel", GOLD_HI)
	t.set_color("font_outline_color", "TitleLabel", IRON_DARK)
	t.set_constant("outline_size", "TitleLabel", 18)
	t.set_constant("shadow_offset_x", "TitleLabel", 0)
	t.set_constant("shadow_offset_y", "TitleLabel", 6)

	_variation(t, "HeaderLabel", "Label")
	t.set_font("font", "HeaderLabel", bold)
	t.set_font_size("font_size", "HeaderLabel", 26)
	t.set_color("font_color", "HeaderLabel", GOLD_HI)

	_variation(t, "MutedLabel", "Label")
	t.set_font_size("font_size", "MutedLabel", 14)
	t.set_color("font_color", "MutedLabel", MUTED)

	_variation(t, "HudLabel", "Label")
	t.set_font("font", "HudLabel", bold)
	t.set_font_size("font_size", "HudLabel", 16)
	t.set_color("font_outline_color", "HudLabel", IRON_DARK)
	t.set_constant("outline_size", "HudLabel", 4)

	# ── Button ─────────────────────────────────────────────────────────────
	var normal := box(PANEL_LIGHT, IRON, 2, 16, 8)
	normal.border_width_bottom = 4
	normal.border_color = IRON
	var hover := box(PANEL_HOVER, GOLD, 2, 16, 8)
	hover.border_width_bottom = 4
	var pressed := box(INK, GOLD_HI, 2, 16, 8)
	pressed.border_width_top = 4      # "afunda" o botão
	var disabled := box(Color("19161d"), Color("2b2630"), 2, 16, 8)
	disabled.border_width_bottom = 4
	var focus := box(Color.TRANSPARENT, GOLD_HI, 2)
	focus.draw_center = false
	focus.set_expand_margin_all(3)

	t.set_stylebox("normal", "Button", normal)
	t.set_stylebox("hover", "Button", hover)
	t.set_stylebox("pressed", "Button", pressed)
	t.set_stylebox("hover_pressed", "Button", pressed)
	t.set_stylebox("disabled", "Button", disabled)
	t.set_stylebox("focus", "Button", focus)
	t.set_color("font_color", "Button", TEXT)
	t.set_color("font_hover_color", "Button", GOLD_HI)
	t.set_color("font_focus_color", "Button", GOLD_HI)
	t.set_color("font_pressed_color", "Button", GOLD)
	t.set_color("font_hover_pressed_color", "Button", GOLD)
	t.set_color("font_disabled_color", "Button", DISABLED)
	t.set_color("icon_normal_color", "Button", TEXT)
	t.set_constant("h_separation", "Button", 10)

	# Botões grandes do menu principal
	_variation(t, "BigButton", "Button")
	t.set_font("font", "BigButton", bold)
	t.set_font_size("font_size", "BigButton", 22)

	# Botão de ação perigosa (apagar save)
	_variation(t, "DangerButton", "Button")
	var danger := normal.duplicate()
	danger.border_color = Color(RED, 0.6)
	var danger_hover := hover.duplicate()
	danger_hover.border_color = RED
	danger_hover.bg_color = Color("3a1f22")
	t.set_stylebox("normal", "DangerButton", danger)
	t.set_stylebox("hover", "DangerButton", danger_hover)
	t.set_color("font_hover_color", "DangerButton", Color("ff9a8a"))
	t.set_color("font_focus_color", "DangerButton", Color("ff9a8a"))

	# Botão "fantasma" (sem fundo) para setas e ações secundárias
	_variation(t, "FlatButton", "Button")
	var flat := box(Color.TRANSPARENT, Color.TRANSPARENT, 0, 8, 4)
	t.set_stylebox("normal", "FlatButton", flat)
	t.set_stylebox("hover", "FlatButton", box(Color(GOLD, 0.12), Color.TRANSPARENT, 0, 8, 4))
	t.set_stylebox("pressed", "FlatButton", box(Color(GOLD, 0.2), Color.TRANSPARENT, 0, 8, 4))
	t.set_stylebox("disabled", "FlatButton", flat)

	# ── Painéis ────────────────────────────────────────────────────────────
	var panel := box(Color(PANEL, 0.96), GOLD_DIM, 2, 24, 20)
	panel.shadow_color = Color(0, 0, 0, 0.55)
	panel.shadow_size = 12
	panel.shadow_offset = Vector2(0, 6)
	t.set_stylebox("panel", "PanelContainer", panel)
	t.set_stylebox("panel", "Panel", panel)

	_variation(t, "CardPanel", "PanelContainer")
	t.set_stylebox("panel", "CardPanel", box(PANEL_LIGHT, IRON, 2, 14, 10))

	_variation(t, "HudPanel", "PanelContainer")
	t.set_stylebox("panel", "HudPanel", box(Color(INK, 0.72), Color(GOLD_DIM, 0.8), 2, 10, 6))

	_variation(t, "InsetPanel", "PanelContainer")
	t.set_stylebox("panel", "InsetPanel", box(INK, IRON_DARK, 2, 12, 10))

	# ── LineEdit ───────────────────────────────────────────────────────────
	t.set_stylebox("normal", "LineEdit", box(INK, IRON, 2, 12, 8))
	t.set_stylebox("focus", "LineEdit", box(Color.TRANSPARENT, GOLD, 2))
	t.set_color("font_color", "LineEdit", TEXT)
	t.set_color("font_placeholder_color", "LineEdit", DISABLED)
	t.set_color("caret_color", "LineEdit", GOLD_HI)
	t.set_color("selection_color", "LineEdit", Color(GOLD, 0.35))
	t.set_font_size("font_size", "LineEdit", 20)

	# ── Slider ─────────────────────────────────────────────────────────────
	var track := box(INK, IRON, 2, 0, 4)
	t.set_stylebox("slider", "HSlider", track)
	t.set_stylebox("grabber_area", "HSlider", box(GOLD_DIM, GOLD_DIM, 0, 0, 4))
	t.set_stylebox("grabber_area_highlight", "HSlider", box(GOLD, GOLD, 0, 0, 4))
	t.set_icon("grabber", "HSlider", solid_texture(Vector2i(12, 20), GOLD, IRON_DARK))
	t.set_icon("grabber_highlight", "HSlider", solid_texture(Vector2i(12, 20), GOLD_HI, IRON_DARK))

	# ── CheckBox ───────────────────────────────────────────────────────────
	t.set_icon("unchecked", "CheckBox", solid_texture(Vector2i(20, 20), INK, IRON))
	t.set_icon("checked", "CheckBox", _check_texture())
	t.set_stylebox("normal", "CheckBox", box(Color.TRANSPARENT))
	t.set_stylebox("hover", "CheckBox", box(Color(GOLD, 0.08)))
	t.set_stylebox("pressed", "CheckBox", box(Color.TRANSPARENT))
	t.set_stylebox("focus", "CheckBox", focus)
	t.set_color("font_hover_color", "CheckBox", GOLD_HI)

	# ── ProgressBar ────────────────────────────────────────────────────────
	t.set_stylebox("background", "ProgressBar", box(Color(INK, 0.85), IRON_DARK, 2, 0, 0))
	t.set_stylebox("fill", "ProgressBar", box(GOLD, Color.TRANSPARENT, 0, 0, 0))

	# ── Separador ──────────────────────────────────────────────────────────
	var sep := StyleBoxLine.new()
	sep.color = Color(GOLD_DIM, 0.7)
	sep.thickness = 2
	t.set_stylebox("separator", "HSeparator", sep)
	t.set_constant("separation", "HSeparator", 12)

	# ── Tooltip ────────────────────────────────────────────────────────────
	t.set_stylebox("panel", "TooltipPanel", box(INK, GOLD_DIM, 2, 8, 6))
	t.set_color("font_color", "TooltipLabel", TEXT)

	return t

static func _variation(t: Theme, name: String, base: String) -> void:
	t.add_type(name)
	t.set_type_variation(name, base)

static func _check_texture() -> ImageTexture:
	var img := Image.create(20, 20, false, Image.FORMAT_RGBA8)
	img.fill(IRON)
	img.fill_rect(Rect2i(2, 2, 16, 16), INK)
	img.fill_rect(Rect2i(5, 5, 10, 10), GOLD)
	return ImageTexture.create_from_image(img)
