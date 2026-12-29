extends CanvasLayer
# HUD do jogo. Lê o estado do Player a cada frame (é barato e evita
# dessincronizar) e usa signals só para eventos: itens, mensagens, dano.

const ITEM_LOG_TIME := 3.5

@onready var portrait: TextureRect   = %PortraitTex
@onready var name_label: Label       = %NameLabel
@onready var level_label: Label      = %LevelLabel
@onready var health_bar: OrnateBar   = %HealthBar
@onready var hunger_bar: OrnateBar   = %HungerBar
@onready var stamina_bar: OrnateBar  = %StaminaBar
@onready var money_label: Label      = %MoneyLabel
@onready var time_label: Label       = %TimeLabel
@onready var sword_slot: ActionSlot  = %SwordSlot
@onready var fire_slot: ActionSlot   = %FireSlot
@onready var dash_slot: ActionSlot   = %DashSlot
@onready var potion_slot: ActionSlot = %PotionSlot
@onready var item_log: VBoxContainer = %ItemLog
@onready var message_area: VBoxContainer = %MessageArea
@onready var interact_hint: Label    = %InteractHint
@onready var vignette: ColorRect     = %Vignette

var player: Player
var day_night: Node

var _hurt := 0.0          # intensidade do flash de dano (decai)
var _time := 0.0
var _item_rows: Dictionary = {}   # item_id -> {row, label, quantity, timer}

const SLOT_SCALE := 0.72   # barra de ações discreta, na lateral

var especial_slot: ActionSlot        # especial do povo (E)
var food_slot: ActionSlot            # comida (F)

func connect_to_player(p: Player) -> void:
	player = p
	dash_slot.key_text = "Shift"
	sword_slot.key_text = "Q"
	if especial_slot == null:
		especial_slot = fire_slot.duplicate() as ActionSlot
		especial_slot.key_text = "E"
		fire_slot.add_sibling(especial_slot)
	if food_slot == null:
		food_slot = potion_slot.duplicate() as ActionSlot
		food_slot.key_text = "F"
		food_slot.tooltip_text = "Comer"
		potion_slot.add_sibling(food_slot)
	for slot in [sword_slot, fire_slot, especial_slot, dash_slot, potion_slot, food_slot]:
		slot.display_scale = SLOT_SCALE
	name_label.text = GameData.player_name
	level_label.text = "Nv %d" % GameData.player_level
	_refresh_equipment()
	player.equipment_changed.connect(_refresh_equipment)
	player.xp_changed.connect(func(_xp, _need, lvl): level_label.text = "Nv %d" % lvl)
	hunger_bar.text_suffix = "%"
	hunger_bar.max_value = 100.0
	stamina_bar.max_value = 100.0
	stamina_bar.show_text = false

	player.item_collected.connect(_on_item_collected)
	player.action_used.connect(_on_action_used)
	player.interact_target_changed.connect(_on_interact_target)
	_make_rep_panel()
	_update_stats(true)

# Retrato e ícone do golpe acompanham o equipamento (arma ou punho)
func _refresh_equipment() -> void:
	portrait.texture = SpeciesConfig.portrait(player.species, player.stage, player.element, player.equip, GameData.player_folha(), GameData.player_look)
	var weapon := player.equipped("weapon")
	var icon_path := ItemConfig.get_icon(weapon) if weapon != 0 else ItemConfig.FIST_ICON
	if ResourceLoader.exists(icon_path):
		sword_slot.icon = load(icon_path)
	var names := {"claw": "Garras", "magic": "Rajada mágica", "": "Soco"}
	sword_slot.tooltip_text = ItemConfig.item_name(weapon) if weapon != 0 else names.get(player.strike_kind(), "Soco")
	# magia (X) e especial (E): some o que ele não tem
	var tier := player.spell_tier(player.strike_kind() == "staff")
	var spell := player.active_spell()
	fire_slot.visible = spell != ""
	if spell != "":
		fire_slot.icon = spell_icon(spell, tier)
		fire_slot.tooltip_text = SpellConfig.spell_name(spell) + ("" if tier == 1 else " (nível %d, pelo cajado)" % tier)
	var e := Especial.de(player.species)
	especial_slot.visible = not e.is_empty()
	if not e.is_empty():
		especial_slot.icon = load(Especial.ICONE % player.species)
		especial_slot.tooltip_text = str(e.nome)

# Ícone do feitiço: o projétil (spells/<arte>) ou, para sopro/raio/feixe, um
# círculo na cor do feitiço até ter arte própria
static func spell_icon(spell: String, tier: int = 1) -> Texture2D:
	var info := SpellConfig.info(spell)
	if info.kind == "projectile":
		var chr := SpriteLibrary.load_character("spells/" + str(info.art) + ("" if tier == 1 else "_%d" % tier))
		return chr.frames.get_frame_texture("fly", 0)
	var img := Image.create(16, 16, false, Image.FORMAT_RGBA8)
	var col: Color = info.color
	for y in 16:
		for x in 16:
			var d := Vector2(x - 7.5, y - 7.5).length()
			if d < 6.5:
				img.set_pixel(x, y, Color.WHITE.lerp(col, clampf(d / 4.0, 0.0, 1.0)))
	return ImageTexture.create_from_image(img)

func connect_to_day_night(node: Node) -> void:
	day_night = node

func _process(delta: float) -> void:
	_time += delta
	if player:
		_update_stats(false)
		_rep_t -= delta
		if _rep_t <= 0.0:
			_rep_t = 0.4
			_update_rep()
	_update_vignette(delta)

func _update_stats(_instant: bool) -> void:
	health_bar.max_value = player.max_health
	health_bar.value = player.health
	hunger_bar.value = player.hungry_percentage
	stamina_bar.value = player.stamina_percentage
	money_label.text = str(player.money)

	var alive := not player.is_dead
	sword_slot.available = alive and player.stamina_percentage >= Player.SWORD_COST
	fire_slot.available = alive and player.stamina_percentage >= player.custo_magia()
	especial_slot.available = alive and player.stamina_percentage >= float(Especial.dados().regra.custo)
	especial_slot.cooldown = clampf(player.especial_left / float(Especial.dados().regra.espera), 0.0, 1.0)
	dash_slot.cooldown = clampf(player.dash_cooldown_left / Player.DASH_COOLDOWN, 0.0, 1.0)
	dash_slot.available = alive
	potion_slot.count = player.health_potions
	potion_slot.visible = player.health_potions > 0
	potion_slot.available = alive and player.health_potions > 0
	var comida := player.comida()
	food_slot.visible = comida != 0
	if comida != 0:
		food_slot.icon = load(ItemConfig.get_icon(comida))
		food_slot.count = player.item_count(comida)
	food_slot.available = alive and comida != 0

	if day_night:
		time_label.text = "%s  %s" % [day_night.phase, day_night.clock_text()]
		time_label.add_theme_color_override("font_color",
			Color("f0d38a") if day_night.is_day else Color("9fb4e8"))

func _update_vignette(delta: float) -> void:
	_hurt = maxf(0.0, _hurt - delta * 2.5)
	var low := 0.0
	if player and player.max_health > 0.0:
		var ratio := player.health / player.max_health
		if ratio < 0.3 and not player.is_dead:
			# pulsa mais forte quanto menos vida
			low = (0.3 - ratio) / 0.3 * 0.35 + 0.35 + sin(_time * 5.0) * 0.1
	vignette.material.set_shader_parameter("intensity", clampf(maxf(low, smoothstep(0.0, 1.0, _hurt) * Settings.claroes), 0.0, 1.0))

# ─── Chamados pelo jogo (grupo "hud") ────────────────────────────────────────

func show_damage_flash() -> void:
	_hurt = 0.75

# "[Espaço] Cortar" perto de árvore; canteiro mostra plantar/colher
func _on_interact_target(label: String) -> void:
	interact_hint.text = "[Espaço]  %s" % label if label != "" else ""
	interact_hint.visible = label != ""

# Todo painel pausa o jogo: enquanto um estiver aberto, a dica não aparece por trás dele
func _notification(what: int) -> void:
	if what in [NOTIFICATION_PAUSED, NOTIFICATION_UNPAUSED] and interact_hint:
		interact_hint.visible = what == NOTIFICATION_UNPAUSED and interact_hint.text != ""

func show_message(text: String, duration: float = 2.0) -> void:
	var lbl := Label.new()
	lbl.text = text
	lbl.theme_type_variation = &"HeaderLabel"
	lbl.add_theme_font_size_override("font_size", 34)
	lbl.add_theme_color_override("font_outline_color", Color("0b090e"))
	lbl.add_theme_constant_override("outline_size", 8)
	lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_pop_in(lbl, duration)

# Aviso pequeno e discreto (ex.: "Jogo salvo")
func show_toast(text: String) -> void:
	var panel := PanelContainer.new()
	panel.theme_type_variation = &"HudPanel"
	panel.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var lbl := Label.new()
	lbl.text = text
	lbl.theme_type_variation = &"HudLabel"
	lbl.add_theme_font_size_override("font_size", 14)
	panel.add_child(lbl)
	_pop_in(panel, 1.6)

func _pop_in(node: Control, duration: float) -> void:
	node.modulate.a = 0.0
	node.mouse_filter = Control.MOUSE_FILTER_IGNORE
	message_area.add_child(node)
	var tw := create_tween()
	tw.tween_property(node, "modulate:a", 1.0, 0.2)
	tw.tween_interval(duration)
	tw.tween_property(node, "modulate:a", 0.0, 0.5)
	tw.tween_callback(node.queue_free)

# ─── Barra de ações ──────────────────────────────────────────────────────────

func _on_action_used(action: String) -> void:
	match action:
		"sword":    sword_slot.pulse()
		"fireball": fire_slot.pulse()
		"especial": especial_slot.pulse()
		"dash":     dash_slot.pulse()
		"potion":   potion_slot.pulse()
		"food":     food_slot.pulse()

# ─── Itens coletados ─────────────────────────────────────────────────────────

func _on_item_collected(item_id: Variant, quantity: int) -> void:
	if item_id in _item_rows:
		var entry: Dictionary = _item_rows[item_id]
		entry.quantity += quantity
		entry.label.text = "+%d  %s" % [entry.quantity, ItemConfig.item_name(item_id)]
		entry.timer.start(ITEM_LOG_TIME)
		return

	var panel := PanelContainer.new()
	panel.theme_type_variation = &"HudPanel"
	panel.size_flags_horizontal = Control.SIZE_SHRINK_END
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	panel.add_child(row)

	var icon := TextureRect.new()
	icon.custom_minimum_size = Vector2(24, 24)
	icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	icon.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var icon_path := ItemConfig.get_icon(item_id)
	if icon_path != "" and ResourceLoader.exists(icon_path):
		icon.texture = load(icon_path)
	row.add_child(icon)

	var lbl := Label.new()
	lbl.theme_type_variation = &"HudLabel"
	lbl.add_theme_font_size_override("font_size", 14)
	lbl.text = "+%d  %s" % [quantity, ItemConfig.item_name(item_id)]
	row.add_child(lbl)

	item_log.add_child(panel)
	panel.modulate.a = 0.0
	create_tween().tween_property(panel, "modulate:a", 1.0, 0.2)

	var timer := Timer.new()
	timer.one_shot = true
	panel.add_child(timer)
	timer.timeout.connect(_remove_item_row.bind(item_id, panel))
	timer.start(ITEM_LOG_TIME)
	_item_rows[item_id] = {row = panel, label = lbl, quantity = quantity, timer = timer}

func _remove_item_row(item_id: Variant, panel: Control) -> void:
	_item_rows.erase(item_id)
	var tw := create_tween()
	tw.tween_property(panel, "modulate:a", 0.0, 0.4)
	tw.tween_callback(panel.queue_free)

# ─── Reputação da vila (ícone ao entrar; descrição ao passar o mouse) ─────────

const REP_INFO := {
	"hated": ["Odiado", "Diabo da vila. Guardas atacam ao te ver; ninguém te trata bem."],
	"distrusted": ["Desconfiado", "Te olham torto. Ninguém passa de estranho com você."],
	"neutral": ["Neutro", "Ninguém te conhece direito por aqui."],
	"liked": ["Querido", "Gostam de você. Ajudar e cumprir pedidos mantém assim."],
	"hero": ["Herói", "Herói da vila. Falam bem de você por toda parte."],
}
var _rep_t := 0.0
var _rep_panel: PanelContainer
var _rep_icon: TextureRect
var _rep_label: Label
var _rep_key := ""

func _make_rep_panel() -> void:
	_rep_panel = PanelContainer.new()
	_rep_panel.name = "RepPanel"
	_rep_panel.theme_type_variation = &"HudPanel"
	_rep_panel.size_flags_horizontal = Control.SIZE_SHRINK_END
	_rep_panel.mouse_filter = Control.MOUSE_FILTER_STOP
	_rep_panel.visible = false
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 6)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rep_icon = TextureRect.new()
	_rep_icon.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_rep_icon.custom_minimum_size = Vector2(24, 24)
	_rep_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_rep_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_rep_icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rep_label = Label.new()
	_rep_label.theme_type_variation = &"HudLabel"
	_rep_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(_rep_icon)
	row.add_child(_rep_label)
	_rep_panel.add_child(row)
	money_label.get_parent().get_parent().get_parent().add_child(_rep_panel)

# texto do tooltip para a vila (também usado nos testes)
static func rep_tooltip(vname: String, rep: int, mood := "") -> String:
	var info: Array = REP_INFO[NpcManager.rep_label(rep)]
	var t := "%s — %s (%+d)\n%s" % [vname, info[0], rep, info[1]]
	if mood == "alarm":
		t += "\nALARME: os guardas estão te caçando."
	return t

func _update_rep() -> void:
	if not _rep_panel:
		return
	var pl := WorldMemory.place_at(player.global_position)
	var vid := str(pl.get("id", "")) if str(pl.get("kind", "region")) not in ["region", "wild"] else ""
	if vid == "":
		_rep_panel.visible = false
		_rep_key = ""
		return
	var rep := NpcManager.rep_of(vid)
	var mgr := get_tree().get_first_node_in_group("npc_manager")
	var mood := str(mgr.call("village_mood", vid)) if mgr else ""
	var lbl := NpcManager.rep_label(rep)
	var key := "%s|%s|%d|%s" % [vid, lbl, rep, mood]
	if key == _rep_key:
		return
	var entering := not _rep_panel.visible or not _rep_key.begins_with(vid + "|")
	var changed := _rep_key != "" and _rep_key.split("|")[1] != lbl
	_rep_key = key
	_rep_icon.texture = load("res://images/gui/rep/%s.png" % lbl)
	_rep_label.text = str(pl.get("name", vid))
	_rep_label.add_theme_color_override("font_color", Color(1, 0.45, 0.4) if mood == "alarm" else Color(1, 1, 1))
	_rep_panel.tooltip_text = rep_tooltip(_rep_label.text, rep, mood)
	_rep_panel.visible = true
	if entering:
		show_toast("%s — %s" % [_rep_label.text, REP_INFO[lbl][0]])
	elif changed:
		show_toast("Reputação em %s: %s" % [_rep_label.text, REP_INFO[lbl][0]])
