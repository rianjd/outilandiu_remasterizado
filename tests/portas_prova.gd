extends Node
# prova, no jogo, das casas de tools/world/pack_modelos.py: põe cada modelo no lugar
# de uma casa da vila, abre a porta, entra, sai e acende a noite. Rodar pelo _Shots
# com PRANCHA=<png> e PROVA=portas_prova; CIDADES="nerath boreal" escolhe as cidades
# e SO="_barro" só as casas com isso no nome; ZOOM=0.6 para prédio que não cabe na tela.
const BOX := Vector2i(320, 320)
const COLS := 6

var world: Node2D
var bad: Array[String] = []

func run(out: String) -> void:
	await get_tree().process_frame
	world = load("res://scenes/world/World.tscn").instantiate()
	get_tree().root.add_child(world)
	while not world.npc_manager.loaded or not world._doors_made:
		await get_tree().process_frame
	var player: Player = world.player
	var b := _nearest(player.global_position)
	player.global_position = b.door
	world.streamer.update_now()
	var zoom := OS.get_environment("ZOOM")
	player.get_node("Camera2D").zoom = Vector2.ONE * (zoom.to_float() if zoom else 1.0)
	await _frames(20)
	for cl in world.find_children("*", "CanvasLayer", true, false):
		if cl != Transition:
			cl.visible = false
	var old: PackSprite = world.house_node(b.base)
	var shots: Array[Image] = []
	for city in OS.get_environment("CIDADES").split(" ", false):
		for id in PackSprite._meta("houses_" + city).variants:
			if OS.get_environment("SO") != "" and not id.contains(OS.get_environment("SO")):
				continue
			var h := PackSprite.new()
			h.sheet_id = "houses_" + city
			h.variant = id
			h.position = old.position
			old.get_parent().add_child(h)
			world.day_night.lights.register_node(h, h.lights())
			old.free()
			old = h
			world.day_night.set_hour(12.0)
			await _enter_and_leave(b, h)
			shots.append(await _shot(b))
			await get_tree().create_timer(1.3).timeout
			_ok(not h.door_open(), id + ": a porta não fechou")
			world.day_night.set_hour(23.0)
			await _frames(40)
			_ok(h.night.visible, id + ": janelas apagadas à noite")
			shots.append(await _shot(b))
	var sheet := Image.create(BOX.x * COLS, BOX.y * ceili(shots.size() / float(COLS)), false, Image.FORMAT_RGBA8)
	for i in shots.size():
		sheet.blit_rect(shots[i], Rect2i(Vector2i.ZERO, BOX), Vector2i(i % COLS, i / COLS) * BOX)
	sheet.save_png(out)
	print("shot portas ", shots.size() / 2, " casas; falhas: ", bad)

func _enter_and_leave(b: Dictionary, h: PackSprite) -> void:
	_ok(h.has_door(), h.variant + ": sem porta")
	world.enter_building.call_deferred(b.id)
	await _frames(6)
	_ok(h.door_open(), h.variant + ": não abriu")
	await _until(true)
	_ok(world.is_in_interior(), h.variant + ": não entrou")
	world.exit_building.call_deferred()
	await _until(false)
	_ok(not world.is_in_interior() and h.door_open(), h.variant + ": não saiu com a porta aberta")

func _until(inside: bool) -> void:
	for i in 600:
		await get_tree().process_frame
		if world.is_in_interior() == inside and not world._entering:
			return

func _shot(b: Dictionary) -> Image:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.convert(Image.FORMAT_RGBA8)
	var p: Vector2 = get_viewport().get_canvas_transform() * Vector2(b.base)
	return img.get_region(Rect2i(Vector2i(p) - Vector2i(BOX.x / 2, BOX.y - 24), BOX))

func _nearest(p: Vector2) -> Dictionary:
	var all: Array = world.npc_manager.buildings.values()
	all.sort_custom(func(a, c): return a.door.distance_squared_to(p) < c.door.distance_squared_to(p))
	return all[0]

func _frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame

func _ok(cond: bool, what: String) -> void:
	if not cond:
		bad.append(what)
