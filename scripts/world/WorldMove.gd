class_name WorldMove
# O mapa mudou de tamanho: traz posições de uma versão antiga para a de agora.
# world.json: "map_version" (a de agora) e "moved" = {versão antiga: {"size": [w, h] px,
# "places": {lugar: [x, y de antes, x, y de agora]}}}. Uma regra só, só para save
# (nos dados o lugar vem pelo nome: WorldPlaces.gd):
# o ponto anda junto com o lugar antigo mais perto dele. Fora do mapa antigo ficam os
# interiores, que não mudaram: esses pontos ficam como estão.

static func version() -> int:
	return int(GameData.world_manifest().get("map_version", 1))

static func point(p: Vector2, from: int) -> Vector2:
	var best := INF
	var out := p
	var size: Array = _moved(from).get("size", [0, 0])
	if not Rect2(0, 0, size[0], size[1]).has_point(p):
		return p
	var places: Dictionary = _moved(from).places
	for id in places:
		var m: Array = places[id]
		var old := Vector2(m[0], m[1])
		var d := p.distance_squared_to(old)
		if d < best:
			best = d
			out = p - old + Vector2(m[2], m[3])
	return out

static func _moved(from: int) -> Dictionary:
	return GameData.world_manifest().get("moved", {}).get(str(from), {})

# Converte no lugar tudo que é posição dentro de o: {x, y}, "pos": [x, y] e
# "places": {nome: [x, y]}. Objeto de dentro de construção ("bid") não anda.
static func tree(o, from: int) -> void:
	if o is Array:
		for e in o:
			tree(e, from)
	elif o is Dictionary:
		if _num(o.get("x")) and _num(o.get("y")) and str(o.get("bid", "")) == "":
			var p := point(Vector2(o.x, o.y), from)
			o.x = p.x
			o.y = p.y
		if o.has("pos"):
			o.pos = pair(o.pos, from)
		if o.get("places") is Dictionary:
			for k in o.places:
				o.places[k] = pair(o.places[k], from)
		for v in o.values():
			tree(v, from)

static func _num(v) -> bool:
	return v is float or v is int

# [x, y] convertido; qualquer outra coisa volta igual
static func pair(v, from: int):
	if not (v is Array and v.size() == 2 and _num(v[0]) and _num(v[1])):
		return v
	var p := point(Vector2(v[0], v[1]), from)
	return [p.x, p.y]

# Save de versão antiga -> cópia com as posições no mapa de agora
static func save(d: Dictionary) -> Dictionary:
	var from := int(d.get("map_version", 1))
	if from == version():
		return d
	var out := d.duplicate(true)
	for k in ["position", "quests", "world_log", "player_log", "world_actors"]:
		tree(out.get(k), from)
	out["map_dest"] = pair(out.get("map_dest", []), from)
	out["map_marks"] = out.get("map_marks", []).map(func(m): return pair(m, from))
	out["map_seen"] = _seen(str(out.get("map_seen", "")), from)
	out["farm_plots"] = _plots(out.get("farm_plots", {}), from)
	out["map_version"] = version()
	return out

# Canteiros plantados: cada um vai para o canteiro livre mais perto de onde ficaria
static func _plots(old: Dictionary, from: int) -> Dictionary:
	var free: Array = []
	var vs: Dictionary = GameData.world_manifest().get("villages", {})
	for vid in vs:
		var farm = vs[vid].get("farm")
		if farm is Dictionary:
			for p in farm.plots:
				free.append(Vector2(p[0], p[1]))
	var out := {}
	for key in old:
		var p := point(Vector2(float(str(key).get_slice(",", 0)), float(str(key).get_slice(",", 1))), from)
		if free.is_empty():
			break
		var best := 0
		for i in free.size():
			if p.distance_squared_to(free[i]) < p.distance_squared_to(free[best]):
				best = i
		var q: Vector2 = free.pop_at(best)
		out["%d,%d" % [q.x, q.y]] = old[key]
	return out

# Regiões vistas no mapa: cada célula vista anda como um ponto
static func _seen(packed: String, from: int) -> String:
	var size = _moved(from).get("size")
	if packed == "" or size == null:
		return ""
	var a := WorldMap.seen_dims(Vector2(size[0], size[1]))
	var m := GameData.world_manifest()
	var b := WorldMap.seen_dims(Vector2(m.width, m.height) * float(m.tile_size))
	var raw := Marshalls.base64_to_raw(packed).decompress(a.x * a.y, FileAccess.COMPRESSION_DEFLATE)
	var now := PackedByteArray()
	now.resize(b.x * b.y)
	for i in raw.size():
		if raw[i] > 127:
			var c := Vector2i((point((Vector2(i % a.x, i / a.x) + Vector2(0.5, 0.5)) * WorldMap.SEEN_CELL, from) / WorldMap.SEEN_CELL).floor())
			if Rect2i(Vector2i.ZERO, b).has_point(c):
				now[c.y * b.x + c.x] = 255
	return Marshalls.raw_to_base64(now.compress(FileAccess.COMPRESSION_DEFLATE))
