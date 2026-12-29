extends CanvasLayer
class_name ShopPanel
# Banca de qualquer vendedor (ShopConfig): painel pequeno no pé da tela.
# Esquerda: o que o NPC vende (estoque do dia). Direita: o que ele compra da
# mochila. Clique = 1 unidade; Shift+clique = tudo; "desconto?" pede uma vez por item por
# dia (DialoguePovos.pechincha). Esc/E/× fecha. Pausa o jogo.

const W := 420.0

var mgr: NpcManager
var npc: VillagerNpc
var _panel: PanelContainer
var _title: Label
var _money: Label
var _buy: VBoxContainer
var _sell: VBoxContainer
var _diz: Label                    # o que quem vende respondeu

func _ready() -> void:
	layer = 13
	process_mode = Node.PROCESS_MODE_ALWAYS
	_panel = PanelContainer.new()
	_panel.theme_type_variation = &"HudPanel"
	_panel.anchor_left = 0.5
	_panel.anchor_right = 0.5
	_panel.anchor_top = 1.0
	_panel.anchor_bottom = 1.0
	_panel.offset_left = -W / 2
	_panel.offset_right = W / 2
	_panel.offset_bottom = -16
	_panel.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_panel.modulate.a = 0.94
	_panel.visible = false
	var root := VBoxContainer.new()
	root.add_theme_constant_override("separation", 4)
	var head := HBoxContainer.new()
	_title = _label("", 13, Color(0.95, 0.88, 0.7))
	_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(_title)
	_money = _label("", 12, Color(1.0, 0.85, 0.4))
	head.add_child(_money)
	var x := Button.new()
	x.text = "×"
	x.flat = true
	x.focus_mode = Control.FOCUS_NONE
	x.pressed.connect(close)
	head.add_child(x)
	root.add_child(head)
	var cols := HBoxContainer.new()
	cols.add_theme_constant_override("separation", 12)
	_buy = _column(cols, "Comprar")
	_sell = _column(cols, "Vender")
	root.add_child(cols)
	_diz = _label("", 12, Color(0.93, 0.93, 0.86))
	_diz.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_diz.custom_minimum_size.x = W - 24.0
	root.add_child(_diz)
	root.add_child(_label("clique: 1   ·   shift+clique: tudo", 9, Color(0.6, 0.6, 0.55)))
	_panel.add_child(root)
	add_child(_panel)

func _column(parent: Control, title: String) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.add_theme_constant_override("separation", 1)
	v.add_child(_label(title, 11, Color(0.75, 0.75, 0.68)))
	var list := VBoxContainer.new()
	list.add_theme_constant_override("separation", 1)
	v.add_child(list)
	parent.add_child(v)
	return list

func is_open() -> bool:
	return _panel.visible

func open(m: NpcManager, who: VillagerNpc) -> void:
	if get_tree().paused:
		return
	mgr = m
	npc = who
	_panel.visible = true
	_fala("")
	get_tree().paused = true
	refresh()

func close() -> void:
	if not _panel.visible:
		return
	_panel.visible = false
	get_tree().paused = false
	npc = null

func refresh() -> void:
	_title.text = ShopConfig.of(npc.def).get("title", "Banca")
	_money.text = "%d moedas" % mgr.player.money
	_fill(_buy, mgr.shop_stock(npc), true)
	_fill(_sell, mgr.shop_wants(npc), false)

func _fill(list: VBoxContainer, items: Dictionary, buying: bool) -> void:
	for c in list.get_children():
		c.queue_free()
	for id in items:
		var n := int(items[id])
		var price := Relacoes.preco(mgr, npc.def, ItemConfig.tipo(id), buying)
		var b := Button.new()
		b.flat = true
		b.focus_mode = Control.FOCUS_NONE
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.add_theme_font_size_override("font_size", 11)
		var ip := ItemConfig.get_icon(id)
		if ip != "":
			b.icon = load(ip)
		b.expand_icon = false
		b.add_theme_constant_override("icon_max_width", 16)
		b.text = "%s ×%d   %d$" % [ItemConfig.item_name(id), n, price]
		if Relacoes.rotulo(ItemConfig.tipo(id)) != "":        # o que está escrito no frasco
			b.text += "\n" + Relacoes.rotulo(ItemConfig.tipo(id))
		b.disabled = buying and mgr.player.money < price
		b.pressed.connect(_trade.bind(id, buying))
		if not buying:
			list.add_child(b)
			continue
		var linha := HBoxContainer.new()
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		linha.add_child(b)
		linha.add_child(_desconto(id))
		list.add_child(linha)
	if items.is_empty():
		list.add_child(_label("—", 11, Color(0.5, 0.5, 0.5)))

# O pedido, ou o que já deu: o preço de agora perto do que era
func _desconto(id: int) -> Button:
	var como := str(Relacoes.pechinchado(mgr, npc.def, id).get("como", ""))
	var b := Button.new()
	b.flat = true
	b.focus_mode = Control.FOCUS_NONE
	b.disabled = como != ""
	b.add_theme_font_size_override("font_size", 10)
	b.add_theme_color_override("font_disabled_color", Color(0.95, 0.55, 0.45) if como == "ofende" else Color(0.8, 0.85, 0.65))
	b.text = "desconto?" if como == "" else {"aceita": "baixou", "contra": "baixou um pouco", "recusa": "não baixa", "ofende": "subiu"}[como]
	b.pressed.connect(func():
		_fala(mgr.flow.povos.pechincha(npc, id))
		refresh())
	return b

func _fala(texto: String) -> void:
	_diz.text = texto
	_diz.visible = texto != ""

func _trade(id: Variant, buying: bool) -> void:
	var all := Input.is_key_pressed(KEY_SHIFT)
	var done := true
	while done:
		done = mgr.shop_buy(npc, id) if buying else mgr.shop_sell(npc, id)
		if not all:
			break
	refresh()

func _input(event: InputEvent) -> void:
	if not _panel.visible or not event is InputEventKey or not event.pressed or event.echo:
		return
	if event.physical_keycode in [KEY_ESCAPE, KEY_E]:
		close()
		get_viewport().set_input_as_handled()

func _label(text: String, fs: int, col: Color) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", fs)
	l.add_theme_color_override("font_color", col)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	l.add_theme_constant_override("outline_size", 3)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l
