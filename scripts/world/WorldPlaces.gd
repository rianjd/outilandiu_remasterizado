class_name WorldPlaces
# Nome de lugar -> pontos no mapa (px do mundo). A única tradução: os dados (NPCs e
# missões) só dizem o nome, e quem sabe onde fica é o world.json (tools/world/lugares.py).
#   "brasa"            centro da cidade            "mina_velha"      ponto do mapa ("points")
#   "brasa_b01"        porta da construção         "tharion_barraca_2"   posto (barraca, portão)
#   "brasa.village"    praça; também passeio, market (feira), gate (portões), farm (canteiros)
#   "brasa.hall"       em frente à sede; sem sede, o centro
# Lugar que não existe = [].

static var _nomes := {}        # nome -> [pontos]
static var _postos := {}       # id do posto -> {loc, pts, shop}

static func pontos(nome: String) -> Array:
	_le()
	if not _nomes.has(nome) and nome.ends_with(".parada"):      # onde a carroça espera na vila
		_nomes[nome] = [Carroca.parada(nome.get_slice(".", 0))]
	return _nomes.get(nome, [])

static func posto(id: String) -> Dictionary:
	_le()
	return _postos.get(id, {})

# Os pontos deste morador num lugar da cidade dele. A praça é grande: cada um usa alguns,
# espalhados e sempre os mesmos; onde há "passeio", as duas voltas mais perto de casa vêm antes.
const QUANTOS := {"village": 3, "market": 2, "gate": 4}
static func de(d: NpcDef, loc: String) -> Array:
	var todos := pontos(d.village + "." + loc)
	var quer := mini(int(QUANTOS.get(loc, todos.size())), todos.size())
	var out := []
	var passeio := pontos(d.village + ".passeio") if loc == "village" else []
	if not passeio.is_empty():
		var casa: Vector2 = d.places.home[0]
		var perto := passeio.duplicate()
		perto.sort_custom(func(a, b): return casa.distance_squared_to(a) < casa.distance_squared_to(b))
		out = perto.slice(0, 2)
		quer = 1
	var de_onde := absi(hash(d.id)) % maxi(todos.size(), 1) if quer < todos.size() else 0
	for i in quer:
		out.append(todos[(de_onde + i * todos.size() / quer) % todos.size()])
	return out

# Troca, dentro de o, todo {"at": lugar, "off": [dx, dy]} pela posição: ganha x e y
static func resolve(o) -> void:
	if o is Array:
		for e in o:
			resolve(e)
	elif o is Dictionary:
		if o.get("at") is String:
			var p := pontos(o.at)
			if p.is_empty():
				push_warning("lugar que não existe: " + o.at)
			else:
				var off: Array = o.get("off", [0, 0])
				o.x = p[0].x + float(off[0])
				o.y = p[0].y + float(off[1])
		for v in o.values():
			resolve(v)

static func _le() -> void:
	if not _nomes.is_empty():
		return
	var m := GameData.world_manifest()
	var nomes := {}
	var postos := {}
	for p in m.get("points", []):
		nomes[str(p.id)] = [Vector2(p.x, p.y)]
	for vid in m.get("villages", {}):
		var v: Dictionary = m.villages[vid]
		var l: Dictionary = v.get("lugares", {})
		nomes[vid] = _v([v.center])
		nomes[vid + ".hall"] = nomes[vid]
		for k in l:
			if k != "postos":
				nomes["%s.%s" % [vid, k]] = _v(l[k])
		for id in l.get("postos", {}):
			postos[id] = {"loc": l.postos[id].loc, "pts": _v(l.postos[id].pts), "shop": str(l.postos[id].get("shop", ""))}
			nomes[id] = postos[id].pts
		if v.get("farm") is Dictionary:
			nomes[vid + ".farm"] = _v(v.farm.plots)
		for i in range(v.buildings.size() - 1, -1, -1):
			var b: Dictionary = v.buildings[i]
			nomes[str(b.id)] = _v([b.door])
			if str(b.get("use", "")) in ["hall", "barracks"]:      # vale a primeira da lista
				nomes[vid + ".hall"] = [nomes[str(b.id)][0] + Vector2(0, 30)]
	_postos = postos
	_nomes = nomes

static func _v(l: Array) -> Array:
	return l.map(func(p): return Vector2(float(p[0]), float(p[1])))
