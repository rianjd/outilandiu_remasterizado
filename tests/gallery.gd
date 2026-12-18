extends Node
# Galeria de sprites padronizados: personagem x ação, renderizada pelo próprio
# Godot (mesmo SpriteLibrary do jogo). Salva PNG no caminho passado em --out=.
# Mostra o pé (linha) para conferir o alinhamento.

# [espécie, estágio, elemento, equipamento] — corpo + camadas, como no jogo
const I := ItemConfig.ID
var ROWS := [
	["dude", 1, "fogo", {"weapon": I.IRON_SWORD, "armor": I.IRON_ARMOR, "helmet": I.KNIGHT_HELMET, "shield": I.IRON_SHIELD}],
	["dude", 1, "ar", {"weapon": I.ELVEN_BOW, "armor": I.LEATHER_VEST}],
	["anao", 1, "terra", {"weapon": I.AXE, "helmet": I.HORNED_HELMET, "shield": I.WOOD_SHIELD}],
	["anao", 1, "terra", {"weapon": I.VENOM_DAGGER, "armor": I.IRON_ARMOR}],
	["mage", 1, "agua", {"weapon": I.OAK_STAFF, "helmet": I.WIZARD_HAT}],
	["mage", 3, "fogo", {"weapon": I.CRYSTAL_STAFF, "armor": I.LEATHER_VEST}],
	["fairy", 1, "agua", {}], ["fairy", 3, "fogo", {}],
	["dragon", 1, "fogo", {}], ["dragon", 2, "terra", {}], ["dragon", 3, "ar", {}],
	["ogre"], ["wolf"],
]
const COLS := [["idle", "down", 0.0], ["walk", "down_left", 0.4], ["walk", "up_right", 0.4],
	["attack", "down_left", 0.5], ["attack", "right", 0.7], ["cast", "right", 0.6], ["hurt", "left", 0.0],
	["death", "down", 0.35]]
const CELL := Vector2(150, 108)
const SCALE := 2.0

func _ready() -> void:
	var out := "user://gallery.png"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			out = arg.substr(6)

	var vp := SubViewport.new()
	vp.size = Vector2i(int(110 + CELL.x * COLS.size()), int(40 + CELL.y * ROWS.size()))
	vp.transparent_bg = false
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	add_child(vp)
	var bg := ColorRect.new()
	bg.color = Color("3d5a3a")
	bg.size = Vector2(vp.size)
	vp.add_child(bg)

	for c in COLS.size():
		var l := Label.new()
		l.text = "%s_%s" % [COLS[c][0], COLS[c][1]] if COLS[c][0] != "death" else "death"
		l.position = Vector2(110 + c * CELL.x + 10, 8)
		vp.add_child(l)
	for r in ROWS.size():
		var row: Array = ROWS[r]
		var id: String = row[0] if row.size() == 1 else SpeciesConfig.body_id(row[0], row[1], row[2])
		var layers: Array = [] if row.size() == 1 else SpeciesConfig.layer_ids(row[0], row[1], row[2], row[3])
		var weapon_anim := "attack"
		if row.size() > 1:
			var kind := ItemConfig.weapon_kind(int(row[3].get("weapon", 0)))
			if ItemConfig.WEAPON_KINDS.has(kind):
				weapon_anim = ItemConfig.WEAPON_KINDS[kind].anim
		var chr := SpriteLibrary.load_character(id)
		var l := Label.new()
		l.text = id
		l.position = Vector2(10, 40 + r * CELL.y + CELL.y / 2 - 10)
		vp.add_child(l)
		for c in COLS.size():
			var foot := Vector2(110 + c * CELL.x + CELL.x / 2, 40 + (r + 1) * CELL.y - 10)
			var line := ColorRect.new()
			line.color = Color(1, 1, 1, 0.25)
			line.size = Vector2(CELL.x - 20, 1)
			line.position = foot + Vector2(-CELL.x / 2 + 10, 0)
			vp.add_child(line)
			var t: Array = COLS[c]
			var action: String = weapon_anim if t[0] == "attack" else t[0]
			var anim := SpriteLibrary.resolve(chr.frames, action, t[1], t[1])
			var sp := AnimatedSprite2D.new()
			sp.sprite_frames = chr.frames
			sp.offset = chr.offset
			sp.scale = Vector2.ONE * SCALE
			sp.position = foot
			sp.animation = anim
			var n := chr.frames.get_frame_count(anim)
			sp.frame = clampi(int(round(t[2] * (n - 1))), 0, n - 1)
			vp.add_child(sp)
			SpriteLibrary.set_layers(sp, layers)
			SpriteLibrary.sync_layers(sp)
			if anim != ("%s_%s" % [action, t[1]]) and anim != action:
				var fl := Label.new()
				fl.text = "→ " + anim
				fl.add_theme_font_size_override("font_size", 11)
				fl.modulate = Color(1, 0.85, 0.5)
				fl.position = foot + Vector2(-CELL.x / 2 + 12, -CELL.y + 22)
				vp.add_child(fl)

	for i in 4:
		await RenderingServer.frame_post_draw
	vp.get_texture().get_image().save_png(out)
	print("galeria salva em ", out)
	get_tree().quit()
