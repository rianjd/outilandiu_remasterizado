extends PanelContainer
class_name EquipmentPanel
# Tela de equipamento (menu de pausa): arma, armadura, capacete e escudo.
# Só humano, anão e mago equipam; o visual muda na hora (camadas no corpo).
# Com mais de um item para o mesmo espaço, o botão troca entre eles.

signal closed

const PREVIEW_DIRS := ["down", "down_left", "left", "up_left", "up", "up_right", "right", "down_right"]
const STATS := [["attack", "Ataque"], ["defense", "Defesa"], ["power", "Magia"]]

var player: Player

var _preview: AnimatedSprite2D
var _preview_box: Control
var _stat_labels := {}
var _rows := {}          # slot -> {icon, name, bonus, button}
var _turn := 0.0
var _back: Button

func _ready() -> void:
	custom_minimum_size = Vector2(560, 0)
	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 12)
	add_child(vbox)

	var title := Label.new()
	title.text = "Equipamento"
	title.theme_type_variation = &"HeaderLabel"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vbox.add_child(title)
	vbox.add_child(HSeparator.new())

	var body := HBoxContainer.new()
	body.add_theme_constant_override("separation", 18)
	vbox.add_child(body)

	# ── esquerda: personagem + atributos
	var left := VBoxContainer.new()
	left.add_theme_constant_override("separation", 8)
	body.add_child(left)
	var frame := PanelContainer.new()
	frame.theme_type_variation = &"InsetPanel"
	frame.custom_minimum_size = Vector2(180, 170)
	frame.clip_contents = true
	left.add_child(frame)
	_preview_box = Control.new()
	frame.add_child(_preview_box)
	_preview = AnimatedSprite2D.new()
	_preview.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_preview_box.add_child(_preview)

	var stats := GridContainer.new()
	stats.columns = 2
	stats.add_theme_constant_override("h_separation", 16)
	left.add_child(stats)
	for pair in STATS:
		var name_l := Label.new()
		name_l.text = pair[1]
		name_l.theme_type_variation = &"MutedLabel"
		stats.add_child(name_l)
		var value_l := Label.new()
		stats.add_child(value_l)
		_stat_labels[pair[0]] = value_l

	# ── direita: um espaço por linha
	var slots := VBoxContainer.new()
	slots.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	slots.add_theme_constant_override("separation", 10)
	body.add_child(slots)
	for slot in ItemConfig.SLOTS:
		slots.add_child(_make_row(slot))

	vbox.add_child(HSeparator.new())
	_build_magic(vbox)
	vbox.add_child(HSeparator.new())
	_back = Button.new()
	_back.text = "Voltar"
	_back.theme_type_variation = &"BigButton"
	_back.pressed.connect(func(): closed.emit())
	vbox.add_child(_back)

	visibility_changed.connect(func():
		if visible:
			refresh()
			_back.grab_focus.call_deferred())

func _make_row(slot: String) -> Control:
	var row := PanelContainer.new()
	row.theme_type_variation = &"InsetPanel"
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 10)
	row.add_child(h)

	var icon := TextureRect.new()
	icon.custom_minimum_size = Vector2(40, 40)
	icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	icon.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	h.add_child(icon)

	var text := VBoxContainer.new()
	text.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	text.add_theme_constant_override("separation", 0)
	h.add_child(text)
	var slot_l := Label.new()
	slot_l.text = ItemConfig.SLOT_NAMES[slot]
	slot_l.theme_type_variation = &"MutedLabel"
	text.add_child(slot_l)
	var name_l := Label.new()
	text.add_child(name_l)
	var bonus_l := Label.new()
	bonus_l.theme_type_variation = &"MutedLabel"
	text.add_child(bonus_l)

	var button := Button.new()
	button.custom_minimum_size = Vector2(96, 0)
	button.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	button.pressed.connect(_toggle.bind(slot))
	h.add_child(button)
	var off := Button.new()          # desequipar direto
	off.text = "Desequipar"
	off.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	off.pressed.connect(func():
		player.unequip(slot)
		refresh())
	h.add_child(off)

	_rows[slot] = {"icon": icon, "name": name_l, "bonus": bonus_l, "button": button, "slot_label": slot_l, "off": off}
	return row

# Itens que o jogador tem e pode usar neste espaço
func _owned_items(slot: String) -> Array:
	var out := []
	for id in ItemConfig.ITEMS:
		if ItemConfig.slot_of(id) == slot and ItemConfig.can_equip(id, player.species) \
				and player._inventory_count(id) > 0:
			out.append(id)
	return out

func _owned_item(slot: String) -> int:
	var owned := _owned_items(slot)
	return owned[0] if not owned.is_empty() else 0

# Primeiro item -> segundo -> ... (desequipar é o botão ao lado)
func _toggle(slot: String) -> void:
	var cycle := _owned_items(slot)
	if cycle.is_empty():
		return
	var next: int = cycle[(cycle.find(player.equipped(slot)) + 1) % cycle.size()]
	if next == 0:
		player.unequip(slot)
	else:
		player.equip_item(next)
	refresh()

func refresh() -> void:
	if player == null:
		return
	for slot in ItemConfig.SLOTS:
		var r: Dictionary = _rows[slot]
		var on := player.equipped(slot)
		var owned := _owned_item(slot)
		var id := on if on != 0 else owned
		var icon_path := ItemConfig.get_icon(id) if id != 0 else (ItemConfig.FIST_ICON if slot == "weapon" else "")
		r.icon.texture = load(icon_path) if icon_path != "" and ResourceLoader.exists(icon_path) else null
		r.icon.modulate = Color.WHITE if on != 0 else Color(1, 1, 1, 0.45)
		if Aparencia.usa(player.species, slot).is_empty() and id == 0:
			r.icon.texture = null
			r.name.text = "—"
			r.bonus.text = Aparencia.porque(player.species)
			r.button.text = "—"
			r.button.disabled = true
		elif id == 0:
			r.name.text = "Punhos" if slot == "weapon" else "Nada"
			r.bonus.text = "Encontre pelo mundo" if slot != "weapon" else ""
			r.button.text = "—"
			r.button.disabled = true
		else:
			r.name.text = ItemConfig.item_name(id)
			r.bonus.text = ItemConfig.describe_bonus(id)
			var owned_n := _owned_items(slot).size()
			r.button.text = "Equipar" if on == 0 else "Trocar"
			r.button.disabled = on != 0 and owned_n <= 1
		r.off.visible = on != 0 and SpeciesConfig.can_equip(player.species)
	for pair in STATS:
		var base: float = {"attack": player.attack, "defense": player.defense, "power": player.power}[pair[0]]
		var total := player.stat_total(pair[0])
		var extra := total - base
		_stat_labels[pair[0]].text = "%d" % int(total) + ("  (+%d)" % int(extra) if extra > 0.0 else "")

	_refresh_magic()

	var chr := SpriteLibrary.load_character(SpeciesConfig.body_id(player.species, player.stage, player.element, GameData.player_folha(), player.equip))
	var anim := _preview.animation
	_preview.sprite_frames = chr.frames
	_preview.offset = chr.offset
	_preview.scale = Vector2.ONE * (2.0 if chr.cell.x * 2 <= 200 else 1.5) / chr.res * (1.5 if chr.res > 1.0 else 1.0)
	if chr.frames.has_animation(anim):
		_preview.play(anim)
	else:
		_preview.play(SpriteLibrary.resolve(chr.frames, "idle", "down"))
	SpriteLibrary.set_layers(_preview, SpeciesConfig.layer_ids(player.species, player.stage, player.element, player.equip, GameData.player_folha(), GameData.player_look))
	Aparencia.pinta(_preview, player.species, GameData.player_look)

# ─── Magia: grimório, runas e o feitiço de cada botão ────────────────────────
var _grimoire_l: Label
var _rune_l: Array = []
var _spell_rows: Array = []      # [{label, button}] por botão (X, C)
var _magic_box: Control

func _build_magic(parent: Control) -> void:
	_magic_box = VBoxContainer.new()
	_magic_box.add_theme_constant_override("separation", 6)
	parent.add_child(_magic_box)
	var title := Label.new()
	title.text = "Magia"
	title.theme_type_variation = &"HeaderLabel"
	_magic_box.add_child(title)
	var cols := HBoxContainer.new()
	cols.add_theme_constant_override("separation", 18)
	_magic_box.add_child(cols)

	# esquerda: grimório + runas
	var left := VBoxContainer.new()
	left.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	cols.add_child(left)
	_grimoire_l = _slot_line(left, "Grimório")
	var runes := HBoxContainer.new()
	runes.add_theme_constant_override("separation", 6)
	left.add_child(runes)
	for i in SpellConfig.RUNE_SLOTS:
		var box := PanelContainer.new()
		box.theme_type_variation = &"InsetPanel"
		box.custom_minimum_size = Vector2(70, 40)
		var l := Label.new()
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		box.add_child(l)
		runes.add_child(box)
		_rune_l.append(l)

	# direita: feitiço escolhido para cada botão
	var right := VBoxContainer.new()
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	cols.add_child(right)
	for b in SpellConfig.BUTTONS:
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 8)
		right.add_child(h)
		var key := Label.new()
		key.text = ["X", "C"][b]
		key.theme_type_variation = &"MutedLabel"
		h.add_child(key)
		var l := Label.new()
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(l)
		var btn := Button.new()
		btn.text = "Trocar"
		btn.pressed.connect(_cycle_spell.bind(b))
		h.add_child(btn)
		_spell_rows.append({"label": l, "button": btn})

func _slot_line(parent: Control, title: String) -> Label:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 8)
	parent.add_child(h)
	var t := Label.new()
	t.text = title
	t.theme_type_variation = &"MutedLabel"
	h.add_child(t)
	var l := Label.new()
	h.add_child(l)
	return l

# Botão X/C: passa pelos feitiços conhecidos (e vazio)
func _cycle_spell(b: int) -> void:
	var cycle := [""] + GameData.player_spells
	var cur := str(GameData.player_spell_slots[b])
	GameData.player_spell_slots[b] = cycle[(cycle.find(cur) + 1) % cycle.size()]
	player.equipment_changed.emit()
	refresh()

func _refresh_magic() -> void:
	var g := GameData.player_grimoire
	_grimoire_l.text = ItemConfig.item_name(g) if g != 0 else "Nenhum (encontre pelo mundo)"
	for i in _rune_l.size():
		var id := int(GameData.player_runes[i])
		_rune_l[i].text = ItemConfig.item_name(id) if id != 0 else "Runa %d\nvazia" % (i + 1)
	var fixed := SpeciesConfig.magic(player.species) == "element"   # fada/dragão: só o básico
	var learns := SpeciesConfig.magic(player.species) != ""
	for b in _spell_rows.size():
		var r: Dictionary = _spell_rows[b]
		var sid := player.spell_for_button(b)
		if not learns:
			r.label.text = "%s não usa magia" % SpeciesConfig.display_name(player.species)
		else:
			r.label.text = SpellConfig.spell_name(sid) if sid != "" else "—"
		r.button.disabled = fixed or not learns or GameData.player_spells.is_empty()

func _process(delta: float) -> void:
	if not visible or _preview.sprite_frames == null:
		return
	_preview.position = Vector2(_preview_box.size.x / 2.0, _preview_box.size.y - 18.0)
	_turn += delta
	var dir: String = PREVIEW_DIRS[int(_turn / 0.9) % PREVIEW_DIRS.size()]
	var anim := SpriteLibrary.resolve(_preview.sprite_frames, "idle", dir, dir)
	if _preview.animation != anim:
		_preview.play(anim)

func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		closed.emit()
