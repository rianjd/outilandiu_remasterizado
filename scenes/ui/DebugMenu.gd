extends CanvasLayer
class_name DebugMenu
# Menu de debug ("mod menu"): só existe em build de debug (rodando pelo editor
# ou export de debug). F1 abre/fecha. Alt + clique teleporta para o cursor.
# Dá acesso a raça/estágio/elemento, nível, itens, status, teleporte, mundo.

const TOGGLE_KEY := KEY_F1

# Teleportes: vilas, cidades e regiões do continente (world.json)
static func places() -> Dictionary:
	var out := {"Vila inicial (spawn)": GameData.start_position()}
	var m := GameData.world_manifest()
	var vs: Dictionary = m.get("villages", {})
	for id in vs:
		out["%s (%s)" % [vs[id].name, "cidade" if vs[id].kind == "city" else "vila"]] = Vector2(vs[id].center[0], vs[id].center[1])
	for r in m.get("regions", []):
		out["Região: " + str(r.name)] = Vector2(r.at[0], r.at[1])
	return out

# Lugares das missões ligadas ("places" de cada uma, fora os centros de vila)
static func lugares_de_missao() -> Dictionary:
	var out := {}
	for q in QuestDB.all().values():
		var l: Dictionary = q.get("places", {})
		for id in l:
			if l[id].has("off"):
				out["%s: %s" % [q.title, str(id).capitalize()]] = Vector2(l[id].x, l[id].y)
	return out

var world: Node2D
var player: Player
var panel: PanelContainer
var tabs: TabContainer
var info: Label
var god_mode := false
var noclip := false
var speed_mult := 1.0

var _species: OptionButton
var _stage: SpinBox
var _element: OptionButton
var _level: SpinBox
var _hour: HSlider
var _tp_x: SpinBox
var _tp_y: SpinBox
var _base_speed := 0.0

static func enabled() -> bool:
	return OS.is_debug_build()

func setup(w: Node2D, p: Player) -> void:
	world = w
	player = p
	_base_speed = p.speed
	layer = 50
	process_mode = Node.PROCESS_MODE_ALWAYS
	get_tree().debug_collisions_hint = false     # padrão: colisões escondidas
	_show_collisions.call_deferred(false)
	_build()
	panel.visible = false
	player.take_damage_filter = func(_dmg): return not god_mode

# ─── Interface ────────────────────────────────────────────────────────────────

func _build() -> void:
	panel = PanelContainer.new()
	panel.position = Vector2(12, 60)
	panel.custom_minimum_size = Vector2(460, 540)
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.06, 0.07, 0.1, 0.92)
	sb.border_color = Color(0.9, 0.55, 0.2)
	sb.set_border_width_all(1)
	sb.set_content_margin_all(8)
	panel.add_theme_stylebox_override("panel", sb)
	add_child(panel)

	var v := VBoxContainer.new()
	panel.add_child(v)
	var title := Label.new()
	title.text = "DEBUG  (F1 fecha · Alt+clique teleporta)"
	title.add_theme_color_override("font_color", Color(1, 0.7, 0.3))
	v.add_child(title)
	info = Label.new()
	info.add_theme_font_size_override("font_size", 11)
	v.add_child(info)

	tabs = TabContainer.new()
	tabs.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(tabs)
	_tab_character()
	_tab_items()
	_tab_status()
	_tab_teleport()
	_tab_world()

func _page(name: String) -> VBoxContainer:
	var scroll := ScrollContainer.new()
	scroll.name = name
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	tabs.add_child(scroll)
	var box := VBoxContainer.new()
	box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(box)
	return box

func _btn(parent: Control, text: String, cb: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE
	b.pressed.connect(cb)
	parent.add_child(b)
	return b

func _row(parent: Control, label: String) -> HBoxContainer:
	var h := HBoxContainer.new()
	var l := Label.new()
	l.text = label
	l.custom_minimum_size.x = 90
	h.add_child(l)
	parent.add_child(h)
	return h

func _spin(parent: Control, lo: float, hi: float, val: float, step := 1.0) -> SpinBox:
	var s := SpinBox.new()
	s.min_value = lo
	s.max_value = hi
	s.step = step
	s.value = val
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	parent.add_child(s)
	return s

func _tab_character() -> void:
	var p := _page("Personagem")
	_species = OptionButton.new()
	for sp in SpeciesConfig.todas():
		_species.add_item(SpeciesConfig.display_name(sp))
		_species.set_item_metadata(_species.item_count - 1, sp)
	_row(p, "Raça").add_child(_species)
	_stage = _spin(_row(p, "Estágio"), 1, 3, player.stage)
	_element = OptionButton.new()
	for el in ElementConfig.all():
		_element.add_item(ElementConfig.display_name(el))
		_element.set_item_metadata(_element.item_count - 1, el)
	_row(p, "Elemento").add_child(_element)
	_btn(p, "Aplicar raça / estágio / elemento", _apply_species)
	p.add_child(HSeparator.new())
	_level = _spin(_row(p, "Nível"), 1, int(EnemyConfig.regra_nivel().max), player.level)
	_btn(p, "Definir nível (evolui se a raça evoluir)", _apply_level)
	_btn(p, "+1 nível", func(): player.gain_xp(player.xp_needed() - player.xp))
	_btn(p, "+100 XP", func(): player.gain_xp(100))
	_btn(p, "Aprender a magia do elemento", func():
		if SpeciesConfig.magic(player.species) == "":
			get_tree().call_group("hud", "show_toast", "%s não usa magia" % SpeciesConfig.display_name(player.species))
		else:
			GameData.learn_spell(SpellConfig.basic_for(player.element))
			player.equipment_changed.emit())
	_btn(p, "Ganhar mapa (tecla M)", func(): player.collect_item(ItemConfig.ID.MAPA, 1))
	_btn(p, "Ganhar sementes (todas, x5)", func():
		for c in CropConfig.ORDER:
			player.collect_item(int(CropConfig.CROPS[c].seed), 5))
	_btn(p, "Aprender todos os feitiços", func():
		for id in SpellConfig.SPELLS:
			GameData.learn_spell(id)
		player.equipment_changed.emit())
	_sync_character()

func _tab_items() -> void:
	var p := _page("Itens")
	_btn(p, "Dar todos os equipamentos", func():
		for id in ItemConfig.ITEMS:
			if ItemConfig.is_equipment(id) and player._inventory_count(id) <= 0:
				player.collect_item(id, 1))
	_btn(p, "+10 de cada material", func():
		for id in ItemConfig.ITEMS:
			if not ItemConfig.is_equipment(id):
				player.collect_item(id, 10))
	_btn(p, "+1000 moedas", func(): player.money += 1000)
	_btn(p, "Desequipar tudo", func():
		for slot in player.equip.keys():
			player.unequip(slot))
	p.add_child(HSeparator.new())
	var ids := ItemConfig.ITEMS.keys()
	ids.sort()
	for id in ids:
		var h := HBoxContainer.new()
		var icon := TextureRect.new()
		icon.custom_minimum_size = Vector2(20, 20)
		icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		icon.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		var path := ItemConfig.get_icon(id)
		if path != "" and ResourceLoader.exists(path):
			icon.texture = load(path)
		h.add_child(icon)
		var l := Label.new()
		l.text = "%s  #%d" % [ItemConfig.item_name(id), id]
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(l)
		_btn(h, "Dar", func(): player.collect_item(id, 1))
		if ItemConfig.is_equipment(id):
			_btn(h, "Equipar", func():
				if player._inventory_count(id) <= 0:
					player.collect_item(id, 1)
				if not player.equip_item(id):
					get_tree().call_group("hud", "show_toast", "%s não pode usar isso" % SpeciesConfig.display_name(player.species)))
		p.add_child(h)

func _tab_status() -> void:
	var p := _page("Status")
	_btn(p, "Curar tudo (vida, fome, stamina)", func():
		player.health = player.max_health
		player.health_changed.emit(player.health, player.max_health)
		player.hungry_percentage = 100.0
		player.hunger_changed.emit(100.0)
		player.stamina_percentage = 100.0
		player.stamina_changed.emit(100.0))
	var god := CheckBox.new()
	god.text = "Modo deus (não toma dano)"
	god.toggled.connect(func(on): god_mode = on)
	p.add_child(god)
	var nc := CheckBox.new()
	nc.text = "Atravessar paredes (noclip)"
	nc.toggled.connect(func(on):
		noclip = on
		player.collision.disabled = on)
	p.add_child(nc)
	var col := CheckBox.new()
	col.text = "Mostrar colisões (debug)"
	col.button_pressed = get_tree().debug_collisions_hint
	col.toggled.connect(_show_collisions)
	p.add_child(col)
	var sp := _row(p, "Velocidade")
	for m in [1.0, 2.0, 4.0, 8.0]:
		_btn(sp, "x%d" % int(m), func():
			speed_mult = m
			player.speed = _base_speed * m)
	_btn(p, "Ataque +50", func(): player.attack += 50.0)
	_btn(p, "Morrer (testar morte)", func():
		_close()
		player.take_damage(99999, null))

func _tab_teleport() -> void:
	var p := _page("Teleporte")
	var pl := lugares_de_missao()
	pl.merge(places())
	for name in pl:
		_btn(p, name, func(): _teleport(pl[name]))
	p.add_child(HSeparator.new())
	var h := _row(p, "x, y (px)")
	_tp_x = _spin(h, -100000, 100000, player.position.x)
	_tp_y = _spin(h, -100000, 100000, player.position.y)
	_btn(p, "Ir para as coordenadas", func(): _teleport(Vector2(_tp_x.value, _tp_y.value)))
	_btn(p, "Ir para o tile (x/16, y/16)", func(): _teleport(Vector2(_tp_x.value, _tp_y.value) * 16.0 + Vector2(8, 8)))
	var tip := Label.new()
	tip.text = "Dica: com o menu fechado, Alt + clique leva até o cursor."
	tip.autowrap_mode = TextServer.AUTOWRAP_WORD
	p.add_child(tip)

func _tab_world() -> void:
	var p := _page("Mundo")
	var day: Node = world.get_node_or_null("DayNightCycle")
	if day and day.has_method("set_hour"):
		var h := _row(p, "Hora")
		_hour = HSlider.new()
		_hour.min_value = 0
		_hour.max_value = 24
		_hour.step = 0.25
		_hour.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_hour.value_changed.connect(func(v): day.set_hour(v))
		h.add_child(_hour)
		var hh := HBoxContainer.new()
		for pair in [["Amanhecer", 6.0], ["Meio-dia", 12.0], ["Pôr do sol", 18.3], ["Noite", 22.0]]:
			_btn(hh, pair[0], func(): day.set_hour(pair[1]))
		p.add_child(hh)
		if "freeze_hour" in day:
			var always := CheckBox.new()
			always.text = "Sempre dia"
			always.button_pressed = day.freeze_hour >= 0.0
			always.toggled.connect(func(on):
				if on:
					day.freeze_hour = 12.0
				else:
					day.set_hour(day.freeze_hour)
					day.freeze_hour = -1.0)
			p.add_child(always)
	if world.has_method("sleep"):
		_btn(p, "Dormir até o amanhecer", func():
			_close()
			world.sleep())
	_btn(p, "Carroça agora", func():
		_close()
		world.npc_manager.carroca.agora())
	p.add_child(HSeparator.new())
	var hb := _row(p, "Criatura")
	var qual := OptionButton.new()
	for t in EnemyConfig.ENEMIES:
		qual.add_item(EnemyConfig.display_name(t))
		qual.set_item_metadata(qual.item_count - 1, t)
	qual.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hb.add_child(qual)
	_btn(p, "Criar aqui perto", func(): _spawn(qual.get_item_metadata(qual.selected)))
	_btn(p, "Criaturas perto usam o especial", func():
		for e in get_tree().get_nodes_in_group("enemies"):
			if e.cfg.has("especial") and not e.is_dead and not e.is_attacking and e.global_position.distance_to(player.global_position) < 300.0:
				e.target = player
				EspecialBicho.usa(e, player))
	_btn(p, "Matar todos os inimigos", func():
		for e in get_tree().get_nodes_in_group("enemies"):
			if is_instance_valid(e) and not e.is_dead:
				e.take_damage(999999))
	var nav := NavService.find(get_tree())
	if nav:
		var nd := CheckBox.new()
		nd.text = "Mostrar caminhos (bloqueios e rotas)"
		nd.button_pressed = nav.debug
		nd.toggled.connect(func(on): nav.debug = on)
		p.add_child(nd)
	var sp: Node = world.get_node_or_null("EnemySpawner")
	if sp:
		var cb := CheckBox.new()
		cb.text = "Inimigos nascem sozinhos"
		cb.button_pressed = true
		cb.toggled.connect(func(on): sp.process_mode = Node.PROCESS_MODE_INHERIT if on else Node.PROCESS_MODE_DISABLED)
		p.add_child(cb)
	p.add_child(HSeparator.new())
	_btn(p, "Árvores voltam a crescer", func():
		for t in get_tree().get_nodes_in_group("trees"):
			if not t.is_standing():
				t._regrow())
	_btn(p, "Canteiros prontos para colher", func():
		for f in get_tree().get_nodes_in_group("farm_tiles"):
			f.grow = 2)
	var s: Node = get_node_or_null("/root/Settings")
	if s:
		if s.has_method("set_ambient_fx"):
			var fx := CheckBox.new()
			fx.text = "Animar água e vento"
			fx.button_pressed = bool(s.get("ambient_fx"))
			fx.toggled.connect(func(on): s.set_ambient_fx(on))
			p.add_child(fx)
	_btn(p, "Salvar agora", func(): SaveManager.save_game(player))

# ─── Ações ────────────────────────────────────────────────────────────────────

func _sync_character() -> void:
	for i in _species.item_count:
		if _species.get_item_metadata(i) == player.species:
			_species.select(i)
	for i in _element.item_count:
		if _element.get_item_metadata(i) == player.element:
			_element.select(i)
	_stage.value = player.stage
	_level.value = player.level

func _apply_species() -> void:
	var sp: String = _species.get_item_metadata(_species.selected)
	var el: String = _element.get_item_metadata(_element.selected)
	var st := clampi(int(_stage.value), 1, SpeciesConfig.max_stage(sp))
	player.species = sp
	player.element = el
	player.stage = st
	GameData.player_species = sp
	GameData.player_look = Aparencia.completa(sp, GameData.player_look, sp)
	if not GameData.player_outfit in SpeciesConfig.outfits(sp, GameData.player_look.sexo):
		GameData.player_outfit = ""
	GameData.player_element = el
	player.equip = ItemConfig.cabe(player.equip, sp)
	GameData.player_spells = SpeciesConfig.starting_spells(sp, el)
	GameData.player_spell = GameData.first_spell(GameData.player_spells)
	player._setup_sprite()
	player.equipment_changed.emit()
	_stage.value = st
	get_tree().call_group("hud", "show_toast", "Agora: %s de %s" % [SpeciesConfig.display_name(sp, st), ElementConfig.display_name(el)])

func _apply_level() -> void:
	player.level = int(_level.value)
	player.xp = 0
	GameData.player_level = player.level
	player.xp_changed.emit(0, player.xp_needed(), player.level)
	var st := SpeciesConfig.stage_for_level(player.species, player.level)
	if st != player.stage:
		player.evolve(st)
	_sync_character()

func _teleport(pos: Vector2) -> void:
	player.global_position = pos
	player.velocity = Vector2.ZERO
	var streamer = world.get("streamer")
	if streamer and streamer.has_method("update_now"):
		streamer.update_now()
	# destino dentro de algo sólido (casa, poste...): vai para o tile livre mais perto
	if world.has_method("is_walkable") and not world.is_walkable(pos):
		pos = _nearest_walkable(pos)
		player.global_position = pos
	get_tree().call_group("hud", "show_toast", "Teleporte: %d, %d" % [int(pos.x), int(pos.y)])

func _nearest_walkable(pos: Vector2) -> Vector2:
	var c := (pos / 16.0).floor()
	for r in range(1, 40):
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) != r:
					continue
				var p := (c + Vector2(dx, dy)) * 16.0 + Vector2(8, 8)
				if world.is_walkable(p):
					return p
	return pos

func _spawn(tipo: String) -> void:
	world.enemy_spawner.spawn_at(tipo, player.global_position + Vector2.from_angle(randf() * TAU) * 90.0)

func _open() -> void:
	_sync_character()
	_tp_x.value = player.global_position.x
	_tp_y.value = player.global_position.y
	panel.visible = true

func _close() -> void:
	panel.visible = false

# ─── Entrada e informação ─────────────────────────────────────────────────────

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == TOGGLE_KEY:
		if panel.visible: _close()
		else: _open()
		get_viewport().set_input_as_handled()
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT and event.alt_pressed:
		_teleport(player.get_global_mouse_position())
		get_viewport().set_input_as_handled()

func _process(_delta: float) -> void:
	if not panel.visible:
		return
	var p := player.global_position
	info.text = "pos %d, %d  · tile %d, %d  · %s  · FPS %d  · inimigos %d" % [
		p.x, p.y, int(p.x / 16), int(p.y / 16), world.biome_at(p) if world.has_method("biome_at") else "?",
		Engine.get_frames_per_second(), get_tree().get_nodes_in_group("enemies").size()]

# Liga/desliga o desenho das formas de colisão (o mesmo do "Visible Collision
# Shapes" do editor) sem reiniciar: redesenha as formas e os tilemaps já criados.
func _show_collisions(on: bool) -> void:
	get_tree().debug_collisions_hint = on
	var stack: Array[Node] = [get_tree().root]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		if n is TileMapLayer:
			n.collision_visibility_mode = TileMapLayer.DEBUG_VISIBILITY_MODE_DEFAULT if on \
					else TileMapLayer.DEBUG_VISIBILITY_MODE_FORCE_HIDE
		elif n is CollisionShape2D or n is CollisionPolygon2D or n is RayCast2D or n is ShapeCast2D:
			n.queue_redraw()
		stack.append_array(n.get_children())
