extends Node2D
class_name Carroca
# Carroça das 18h (data/world/carroca.json; docs/systems/CARROCA.md). Um nó só: a da vila em que o
# jogador está, ou a que ele segue a pé. O carroceiro é um morador (a agenda dele aponta para ela).
# world_flags.carroca {viajou: já usou a grátis, quem: {id, vila, dia, foi}, saiu: {vila: dia},
#   seg: {de, para, i: ponto da rota já passado, x, y, ate: hora em que ela desiste}}
# world_flags.carroca_viajou: para as condições de conversa

const ARQUIVO := "res://data/world/carroca.json"
const OLHA := 0.5                  # s entre duas conferências

static var _d := {}
static var _rotas := {}
var _lugares := {}                  # vila -> onde ela cabe
var mgr: NpcManager
var fase := ""                     # "" | espera | parte (às 18h, sozinha) | segue (o jogador atrás)
var vila := ""                     # de onde é a que está no chão
var viajando := false
var andou := false                 # andou no último passo
var _fila := PackedVector2Array()  # pontos que faltam
var _para := ""                     # aonde vai quem partiu sozinha
var _t := 0.0
var dir := "lado"                  # lado | baixo | cima (pelo rumo)
var _lado := 1.0                   # de lado: 1 para a direita, -1 espelhada
var _tempo := 0.0                  # relógio da animação
var _sombra: Sprite2D
var _boi: Node2D                   # o que se ordena junto: folha, carroceiro, frente_
var _folha: Sprite2D
var _frente: Sprite2D
var _quem: AnimatedSprite2D        # o carroceiro no assento (o morador, com as folhas dele)
var _quem_id := ""
var _balao: SpeechBubble
var _pe: CollisionShape2D          # onde o jogador esbarra

static var _f := {}                # o json da folha (tools/sprites/carroca_boi.py)

static func folha() -> Dictionary:
	if _f.is_empty():
		_f = JSON.parse_string(FileAccess.get_file_as_string(str(dados().peca.folha)))
	return _f

static func dados() -> Dictionary:
	if _d.is_empty():
		_d = JSON.parse_string(FileAccess.get_file_as_string(ARQUIVO))
	return _d

static func guardado() -> Dictionary:
	return GameData.world_flags.get("carroca", {})

static func _grava() -> Dictionary:
	return GameData.world_flags.get_or_add("carroca", {})

func _ready() -> void:
	y_sort_enabled = true
	add_to_group("interactables")
	_monta()
	_mostra(false)

# ─── Desenho: sombra, folha, carroceiro, frente_ (mesma grade) ──────────────

func _monta() -> void:
	var f := folha()
	var pasta := str(dados().peca.folha).get_base_dir()
	var nova := func(arq: String, pai: Node) -> Sprite2D:
		var sp := Sprite2D.new()
		sp.texture = load(pasta.path_join(arq))
		sp.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		sp.centered = false
		sp.hframes = sp.texture.get_width() / int(f.cell[0])
		sp.vframes = sp.texture.get_height() / int(f.cell[1])
		pai.add_child(sp)
		return sp
	_sombra = nova.call(str(f.shadow), self)
	_boi = Node2D.new()
	add_child(_boi)
	_folha = nova.call(str(f.sheet), _boi)
	_quem = AnimatedSprite2D.new()
	_quem.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_quem.visible = false
	_boi.add_child(_quem)
	_frente = nova.call(str(f.sheet), _boi)
	_balao = SpeechBubble.new()
	_quem.add_child(_balao)
	var corpo := StaticBody2D.new()
	corpo.collision_layer = 1
	corpo.collision_mask = 0
	_pe = CollisionShape2D.new()
	_pe.shape = RectangleShape2D.new()
	corpo.add_child(_pe)
	add_child(corpo)
	_pinta()

# A caixa sólida desta direção, a partir da base
static func caixa(d: String, lado: float) -> Rect2:
	var c: Array = folha().pe[d]
	var r := Rect2(c[0], c[1], c[2], c[3])
	if d == "lado" and lado < 0.0:
		r.position.x = -r.end.x
	return r

# Para onde ela olha indo neste rumo; `antes` segura a direção na diagonal
static func direcao(v: Vector2, antes: String) -> String:
	var k := float(dados().peca.vira)
	var de_lado := absf(v.x) >= absf(v.y)
	if antes == "lado":
		de_lado = absf(v.y) <= absf(v.x) * k
	elif antes != "":
		de_lado = absf(v.x) > absf(v.y) * k
	return "lado" if de_lado else ("baixo" if v.y > 0.0 else "cima")

# Rumo da estrada: o ponto `olha_px` adiante (degraus curtos não fazem a carroça virar)
static func _rumo(de: Vector2, fila: PackedVector2Array) -> Vector2:
	var falta := float(dados().peca.olha_px)
	var p := de
	for q in fila:
		var d := p.distance_to(q)
		if d >= falta:
			return p.move_toward(q, falta) - de
		falta -= d
		p = q
	return p - de

# Como ela fica esperando na vila: virada para a saída
static func virada(vid: String) -> Array:
	var x := dados()
	var v := _rumo(parada(vid), rota(vid, x.capital_saida if vid == x.capital else x.capital).slice(1))
	return [direcao(v, ""), -1.0 if v.x < 0.0 else 1.0]

func _vira(v: Vector2, antes: String) -> void:
	if v.length() < 1.0:
		return
	dir = direcao(v, antes)
	if dir == "lado" and absf(v.x) > 1.0:
		_lado = signf(v.x) * float(folha().olha)

func _mostra(sim: bool) -> void:
	visible = sim
	_pe.set_deferred("disabled", not sim)
	if not sim:
		_quem.visible = false
		_balao.hide_now()

func _pinta() -> void:
	var f := folha()
	var nome := ("andando_" if andou else "parada_") + dir
	var a: Dictionary = f.anims[nome]
	var ritmo := float(dados().vel_a_pe) / float(f.passada) if andou else 1.0   # a pata no ritmo do chão
	var k := int(_tempo * float(a.fps) * ritmo) % int(a.frames)
	var y := float(f.ordem[dir])
	var ancora := Vector2(f.anchor[0], f.anchor[1])
	var espelho := _lado if dir == "lado" else 1.0
	_boi.position = Vector2(0, y)
	_sombra.position = Vector2(0, caixa(dir, _lado).position.y)       # no chão, por baixo de quem passa
	for sp in [_sombra, _folha, _frente]:
		sp.scale.x = espelho
		sp.offset = -ancora - Vector2(0, sp.position.y if sp == _sombra else y)
	_sombra.frame_coords = Vector2i(k, int(a.row))
	_folha.frame_coords = Vector2i(k, int(a.row))
	_frente.frame_coords = Vector2i(k, int(f.anims["frente_" + nome].row))
	var at: Array = f.assento[dir]
	var sobe := 1.0 if andou and f.assento_sobe.any(func(q): return int(q) == k) else 0.0
	_quem.position = Vector2(float(at[0]) * espelho, float(at[1]) - y - sobe)
	var caixa_pe := caixa(dir, _lado)
	(_pe.shape as RectangleShape2D).size = caixa_pe.size
	_pe.position = caixa_pe.get_center()
	if _quem.visible:
		var olha: String = {"lado": "right" if _lado > 0.0 else "left", "baixo": "down", "cima": "up"}[dir]
		var anim := SpriteLibrary.resolve(_quem.sprite_frames, "idle", olha, olha if dir == "lado" else "right")
		if _quem.animation != anim or not _quem.is_playing():
			_quem.play(anim)

# Senta no assento o carroceiro desta viagem (sem viagem, o assento fica vazio)
func _senta() -> void:
	var id := str(guardado().get("quem", {}).get("id", ""))
	var d := mgr.def_of(id) if id != "" and (fase == "parte" or fase == "segue") else null
	_quem.visible = d != null and mgr.is_alive(id)
	if not _quem.visible or id == _quem_id:
		return
	_quem_id = id
	var look := VillagerNpc.look_of(d, mgr.village_element(d.village))
	var chr := SpriteLibrary.load_character(look.body_id)
	_quem.sprite_frames = chr.frames
	_quem.offset = chr.offset
	_quem.scale = chr.scale
	SpriteLibrary.set_layers(_quem, look.layers)
	Aparencia.pinta(_quem, look.body, look.look)
	_balao.head = maxf(30.0, chr.body_height)

# O que ele diz do assento
func _grita(chave: String, para: String) -> void:
	if _quem.visible:
		var t := _texto(chave, para)
		_balao.say(t, SpeechBubble.read_time(t))

# ─── Rotas (as ruas que ligam as vilas, world.json "roads") ──────────────────

static func _centro(vid: String) -> Vector2:
	var c: Array = GameData.world_manifest().villages[vid].center
	return Vector2(c[0], c[1])

static func _comprimento(pts: PackedVector2Array) -> float:
	var t := 0.0
	for i in range(1, pts.size()):
		t += pts[i - 1].distance_to(pts[i])
	return t

# A rua entre duas vilas vizinhas, no sentido de `a` para `b`
static func _rua(a: String, b: String) -> PackedVector2Array:
	for r in GameData.world_manifest().roads:
		if (r.a == a and r.b == b) or (r.a == b and r.b == a):
			var pts := PackedVector2Array(r.pts.map(func(p): return Vector2(p[0], p[1])))
			if pts[0].distance_squared_to(_centro(a)) > pts[pts.size() - 1].distance_squared_to(_centro(a)):
				pts.reverse()
			return pts
	return PackedVector2Array()

# Vilas do caminho mais curto de `de` a `para`
static func _caminho(de: String, para: String) -> Array:
	var dist := {de: 0.0}
	var veio := {}
	var abertas := [de]
	while not abertas.is_empty():
		abertas.sort_custom(func(a, b): return dist[a] < dist[b])
		var v: String = abertas.pop_front()
		if v == para:
			break
		for r in GameData.world_manifest().roads:
			var o: String = r.b if r.a == v else (r.a if r.b == v else "")
			if o == "":
				continue
			var d: float = dist[v] + _comprimento(_rua(v, o))
			if d < float(dist.get(o, INF)):
				dist[o] = d
				veio[o] = v
				abertas.append(o)
	var out := [para]
	while out[0] != de:
		if not veio.has(out[0]):
			return []
		out.push_front(veio[out[0]])
	return out

static func _ligada(de: String, para: String) -> PackedVector2Array:
	var vs := _caminho(de, para)
	var out := PackedVector2Array()
	for i in range(1, vs.size()):
		out.append_array(_rua(vs[i - 1], vs[i]))
	return out

# Último ponto da rua ainda dentro da vila: a saída dela (área segura)
static func _saida(pts: PackedVector2Array, vid: String) -> int:
	var v: Dictionary = GameData.world_manifest().villages[vid]
	var r := Vector2(v.radius[0], v.radius[1])
	var out := 0
	for i in pts.size():
		if ((pts[i] - _centro(vid)) / r).length_squared() <= 0.8:
			out = i
		elif out > 0:
			break
	return out

# Onde a carroça espera na vila `vid`
static func parada(vid: String) -> Vector2:
	var x := dados()
	var outra: String = x.capital_saida if vid == x.capital else x.capital
	var pts := _ligada(vid, outra)
	return pts[_saida(pts, vid)]

# O corpo dela, ali, está todo em chão livre
func cabe(at: Vector2, d: String, lado: float) -> bool:
	var r := caixa(d, lado)
	for i in ceili(r.size.x / 8.0) + 1:
		for j in ceili(r.size.y / 8.0) + 1:
			if not mgr.world.is_walkable(at + r.position + Vector2(minf(i * 8.0, r.size.x), minf(j * 8.0, r.size.y))):
				return false
	return true

# A parada acertada ao chão: o ponto mais perto dela em que carroça e boi cabem. Só se sabe
# com o pedaço do mapa carregado; antes disso vale a própria parada
func lugar(vid: String) -> Vector2:
	var at := parada(vid)
	if _lugares.has(vid):
		return _lugares[vid]
	if not mgr.world.is_area_loaded(at):
		return at
	var v := virada(vid)
	for passo in int(dados().ajuste_px) / 8 + 1:
		for i in range(-passo, passo + 1):
			for j in range(-passo, passo + 1):
				if maxi(absi(i), absi(j)) == passo and cabe(at + Vector2(i, j) * 8.0, v[0], v[1]):
					_lugares[vid] = at + Vector2(i, j) * 8.0
					return _lugares[vid]
	return at

# Da parada de `de` até dentro de `para`
static func rota(de: String, para: String) -> PackedVector2Array:
	var k := de + ">" + para
	if not _rotas.has(k):
		var x := dados()
		var pts := _ligada(de, para)
		var i := _saida(pts, de)
		if de == x.capital and _caminho(de, para)[1] != x.capital_saida:
			# na capital ela sai de um lugar só: volta ao meio e pega a rua certa
			var ate_o_meio := _ligada(de, x.capital_saida).slice(0, _saida(_ligada(de, x.capital_saida), de) + 1)
			ate_o_meio.reverse()
			ate_o_meio.append_array(pts)
			pts = ate_o_meio
			i = 0
		_rotas[k] = pts.slice(i)
	return _rotas[k]

static func preco(de: String, para: String) -> int:
	var p: Dictionary = dados().preco
	return int(p.base) + int(ceil(_comprimento(rota(de, para)) / 1000.0 * float(p.por_mil_px)))

static func horas(de: String, para: String) -> float:
	return _comprimento(rota(de, para)) / float(dados().px_por_hora)

static func gratis() -> bool:
	return not guardado().get("viajou", false)

static func nome(vid: String) -> String:
	return dados().nomes.get(vid, vid)

# ─── A agenda do carroceiro ──────────────────────────────────────────────────

func e_carroceiro(id: String) -> bool:
	var q: Dictionary = guardado().get("quem", {})
	return fase == "espera" and q.get("id", "") == id

func na_rua() -> Array:
	var q: Dictionary = guardado().get("quem", {})
	return [q.id] if fase == "espera" and q.has("id") else []

func bloco(id: String, h: float) -> Dictionary:
	var q: Dictionary = guardado().get("quem", {})
	if q.get("id", "") != id:
		return {}
	var fora := {"id": "carroca:foi", "from": 0, "to": 24, "away": true, "location": "away"}
	if guardado().has("seg"):    # está no assento, na estrada
		return fora
	if int(q.get("dia", -1)) != mgr.day_number():
		return {}
	var x := dados()
	if q.get("foi", false):      # foi com a carroça
		return fora if mgr.hour() < float(x.volta_horas) else {}
	if h < float(x.espera_de) or h >= float(x.hora):
		return {}
	return {"id": "carroca", "from": float(x.espera_de), "to": float(x.hora), "location": "quest", "actions": ["look_around"],
		"points": [_ao_lado(str(q.vila))]}

# Em pé ao lado dela, fora do boi (data: um lugar por direção; de lado, espelha junto)
func _ao_lado(vid: String) -> Vector2:
	var v := virada(vid)
	var l: Array = dados().carroceiro.lado[v[0]]
	return lugar(vid) + Vector2(float(l[0]) * (float(v[1]) if v[0] == "lado" else 1.0), l[1])

# ─── Aparecer e partir ───────────────────────────────────────────────────────

func _process(delta: float) -> void:
	passa(delta)

func passa(delta: float) -> void:
	if viajando or mgr == null or not mgr.loaded:
		return
	andou = false
	_t -= delta
	if _t <= 0.0:
		_t = OLHA
		_confere()
	if fase == "parte" or fase == "segue":
		_anda(delta)
	if visible:
		_tempo += delta
		_pinta()

func _confere() -> void:
	var seg: Dictionary = guardado().get("seg", {})
	if not seg.is_empty():
		if fase != "segue":
			_retoma(seg)
		elif mgr.abs_hour() > float(seg.ate) and not mgr.is_on_screen(global_position, 80.0):
			_acaba()
		return
	if fase == "segue":          # o save carregado não tem a viagem
		_some()
	var x := dados()
	var h := mgr.hour()
	var vid := mgr.village_at(mgr.player.global_position)
	var hoje := int(guardado().get("saiu", {}).get(vid, -1)) == mgr.day_number()
	match fase:
		"":
			if (vid in x.vilas or vid == x.capital) and h >= float(x.espera_de) and h < float(x.hora) and not hoje:
				_chega(vid)
		"espera":
			if h >= float(x.hora) or h < float(x.espera_de):
				_parte()
			elif vid != vila:
				_some()
			elif not _serve(mgr.def_of(str(guardado().get("quem", {}).get("id", ""))), vila):
				_escolhe()

func _chega(vid: String) -> void:
	vila = vid
	fase = "espera"
	global_position = lugar(vid)
	var v := virada(vid)
	dir = v[0]
	_lado = v[1]
	andou = false
	_senta()
	_pinta()
	_mostra(true)
	_escolhe()

func _serve(d: NpcDef, vid: String) -> bool:
	var c: Dictionary = dados().carroceiro
	return d != null and mgr.is_alive(d.id) and d.village == vid and d.role in c.oficios and d.age >= c.idade[0] and d.age <= c.idade[1] \
		and Relacoes.temperamento(d.species).fala in ["livre", "curta"] and not mgr.is_room_guest(d.id) and not mgr.is_quest_essential(d.id) \
		and not GameData.world_actors.has(d.id) and mgr.estrada.bloco(d.id).is_empty() and (mgr.quests == null or mgr.quests.schedule_block(d.id, mgr.hour()).is_empty())

# O morador que mora ou trabalha mais perto da parada; fora da tela, já aparece ao lado dela
func _escolhe() -> void:
	var at := parada(vila)
	var melhor: NpcDef = null
	var dist := INF
	for d in mgr.living(vila):
		if not _serve(d, vila):
			continue
		var p = mgr.npcs[d.id].global_position if mgr.npcs.has(d.id) else mgr.virtual_pos(d, mgr.hour())
		if p == null:
			p = mgr.door_of(d.building)
		var q: float = at.distance_squared_to(p)
		if q < dist:
			dist = q
			melhor = d
	if melhor == null:
		return
	_grava()["quem"] = {"id": melhor.id, "vila": vila, "dia": mgr.day_number(), "foi": false}
	var lado := _ao_lado(vila)
	var n = mgr.npcs.get(melhor.id)
	if is_instance_valid(n) and mgr.is_on_screen(n.global_position, 40.0):
		return
	if not mgr.is_on_screen(lado, 40.0) or not is_instance_valid(n):
		n = mgr.force_spawn(melhor, lado)
	n.say(mgr.fala(n, _texto("chama_capital" if vila == dados().capital else "chama", str(dados().capital))), 4.0)

# Às 18h: vai embora pela rua, com o carroceiro
func _parte() -> void:
	var x := dados()
	_marca_saida()
	var para: String = x.capital_saida if vila == x.capital else x.capital
	_fila = rota(vila, para).slice(1)
	_para = para
	fase = "parte"
	_senta()
	_grita("parte", para)

func _marca_saida() -> void:
	_grava().get_or_add("saiu", {})[vila] = mgr.day_number()
	var q: Dictionary = guardado().get("quem", {})
	if q.get("vila", "") != vila:
		return
	q["foi"] = true
	mgr.tira_de_cena(q.id)      # sobe: o nó da rua vira o do assento (_senta), nunca os dois

func _some() -> void:
	fase = ""
	_mostra(false)
	_fila = PackedVector2Array()

func _acaba() -> void:
	_grava().erase("seg")
	_some()

# Menu F1: a carroça da vila em que ele está, já
func agora() -> void:
	var vid := mgr.village_at(mgr.player.global_position)
	if vid not in dados().vilas and vid != dados().capital:
		return
	guardado().get("saiu", {}).erase(vid)
	mgr.world.day_night.set_hour(float(dados().espera_de))
	_acaba()
	_confere()

# ─── Andar ───────────────────────────────────────────────────────────────────

# Há criatura na frente dela
func _bicho_na_frente(rumo: Vector2) -> bool:
	return mgr.get_tree().get_nodes_in_group("enemies").any(func(e): return not e.is_dead \
		and e.global_position.distance_to(global_position) <= float(dados().bicho_px) and rumo.dot(e.global_position - global_position) > 0.0)

# O jogador está onde ela ia pôr o corpo: ela espera
func _na_frente(novo: Vector2) -> bool:
	var p: Vector2 = mgr.player.global_position
	var r := caixa(dir, _lado).grow(float(dados().peca.folga_px))
	r.position += novo
	return r.has_point(p) and (novo - global_position).dot(p - global_position) > 0.0

# Índice do ponto da fila perto do jogador, adiante (-1 = ele não está na frente)
func _jogador_adiante() -> int:
	var p: Vector2 = mgr.player.global_position
	for i in range(_fila.size() - 1, 0, -1):
		if _fila[i].distance_to(p) < float(dados().espera_px):
			return i
	return -1

func _anda(delta: float) -> void:
	var x := dados()
	var p: Vector2 = mgr.player.global_position
	var vista := mgr.is_on_screen(global_position, 60.0)
	if _fila.is_empty():
		if fase == "parte":
			if not vista:
				_some()
		elif p.distance_to(global_position) <= float(x.chegada_px):
			_chegou()
		return
	if fase == "parte":
		if not vista:
			_some()
			return
	else:
		var k := _jogador_adiante()
		if not vista and k > 0:          # fora da vista, salta pela rota até ele
			global_position = _fila[k]
			_fila = _fila.slice(k + 1)
			_anota()
			return
		if mgr.village_at(p) == str(guardado().seg.para) and not vista:
			_chegou()
			return
		if p.distance_to(global_position) > float(x.espera_px) and k < 0:
			return
	var alvo := _fila[0]
	if _bicho_na_frente(alvo - global_position):
		return
	# trecho sem rua (atravessando uma vila): pelas ruas dela, como qualquer um
	if global_position.distance_to(alvo) > 96.0:
		var nav: NavService = NavService.find(get_tree())
		if nav and nav.covers(global_position) and nav.covers(alvo):
			var meio := nav.find_path(global_position, nav.nearest_free(alvo))
			if meio.size() > 1:
				meio.append_array(_fila)
				_fila = meio
				return
		elif not vista:
			global_position = alvo
			_fila.remove_at(0)
			return
	var passo := float(x.vel_a_pe) * delta
	_vira(_rumo(global_position, _fila), dir)
	var novo := alvo if global_position.distance_to(alvo) <= passo else global_position.move_toward(alvo, passo)
	if _na_frente(novo):
		return
	andou = true
	global_position = novo
	if novo == alvo:
		_fila.remove_at(0)
		if fase == "segue":
			_anota()

# Até onde foi, para o save: os pontos da rota que já passou
func _anota() -> void:
	var seg: Dictionary = guardado().seg
	var base := rota(str(seg.de), str(seg.para))
	var i := int(seg.i)
	for k in range(i + 1, base.size()):
		if base[k].distance_to(global_position) < 1.0:
			seg["i"] = k
			break
	seg["x"] = global_position.x
	seg["y"] = global_position.y

func _retoma(seg: Dictionary) -> void:
	vila = str(seg.de)
	fase = "segue"
	global_position = Vector2(seg.x, seg.y)
	_fila = rota(str(seg.de), str(seg.para)).slice(int(seg.i) + 1)
	_vira(_rumo(global_position, _fila), "")
	_senta()
	_pinta()
	_mostra(true)

func _chegou() -> void:
	var seg: Dictionary = guardado().seg
	_registra("chegou", str(seg.de), str(seg.para), "")
	_acaba()

# ─── O que o jogador escolhe ─────────────────────────────────────────────────

func _texto(chave: String, para: String, de := "") -> String:
	var t = dados().falas[chave]
	if t is Array:
		t = t.pick_random()
	var out := str(t).replace("{destino}", nome(para))
	return out.replace("{preco}", str(preco(de if de != "" else vila, para))) if out.contains("{preco}") else out

# ─── Subir direto pela carroça (parada ou na estrada) ───────────────────────

# Aonde ela vai; "" = ele escolhe (parada na capital)
func destino() -> String:
	var x := dados()
	match fase:
		"segue":
			return str(guardado().seg.para)
		"parte":
			return _para
	return "" if vila == str(x.capital) else str(x.capital)

func can_interact(player: Node2D) -> bool:
	if not visible or viajando or fase == "":
		return false
	var p := player.global_position - global_position
	var r := caixa(dir, _lado)
	return p.distance_to(p.clamp(r.position, r.end)) <= float(dados().subir_px)

func interact_label() -> String:
	var t: Dictionary = dados().tela
	if gratis():
		return str(t.dica_gratis)
	return str(t.dica_escolhe) if destino() == "" else str(t.dica).replace("{preco}", str(preco(vila, destino())))

func interact(_player: Node2D) -> void:
	if get_tree().get_first_node_in_group("tela_carroca") == null:
		get_tree().root.add_child(TelaCarroca.new(self))

# O que a tela mostra: [título, texto, [[botão, vila]]]; com impedimento, só o motivo
func oferta(para: String) -> Array:
	var x := dados()
	var t: Dictionary = x.tela
	if para == "":
		return [str(t.escolhe), str(t.gratis) if gratis() else "", x.vilas.map(func(v):
			return [nome(v) if gratis() else "%s (%d)" % [nome(v), preco(vila, v)], v])]
	var titulo := str(t.titulo).replace("{destino}", nome(para))
	var motivo := _impede(para)
	if motivo != "":
		return [titulo, _texto(motivo, para), []]
	return [titulo, _texto("preco_gratis" if gratis() else "preco", para), [[str(t.sobe), para]]]

# A conversa com o carroceiro abre já na viagem
func abertura(npc: VillagerNpc) -> Dictionary:
	var x := dados()
	if vila == str(x.capital):
		return {"text": mgr.fala(npc, (_texto("onde_capital", "") + " " + (str(x.tela.gratis) if gratis() else "")).strip_edges()),
			"next": x.vilas.map(func(v): return "carroca_ir:" + v)}
	var para := str(x.capital)
	return {"text": mgr.fala(npc, _texto("onde" if gratis() else "onde_de_novo", para) + " " + _texto("preco_gratis" if gratis() else "preco", para)),
		"next": ["carroca_embarca", "carroca_ape"]}

# Efeito de fala: {"faz": "onde"|"preco"|"embarca"|"ape", "para": vila ("" = capital)}
func conversa(npc: VillagerNpc, fx: Dictionary) -> String:
	if not e_carroceiro(npc.def.id):
		return ""
	var x := dados()
	var para: String = str(fx.get("para", ""))
	if para == "":
		para = x.capital
	var chave := ""
	match str(fx.faz):
		"onde":
			chave = "onde_capital" if vila == x.capital and fx.get("para", "") == "" else ("onde_de_novo" if not gratis() else "onde")
		"preco":
			chave = "preco_gratis" if gratis() else "preco"
		"embarca":
			chave = _impede(para)
			if chave == "":
				chave = "sobe"
				viaja.call_deferred(para)
		"ape":
			chave = "ja_saiu" if not guardado().get("seg", {}).is_empty() else "ape"
			if chave == "ape":
				segue.call_deferred(npc, para)
	return mgr.fala(npc, _texto(chave, para))

func _impede(para: String) -> String:
	var p: Vector2 = mgr.player.global_position
	if mgr.world.get_node("ActivityLogger").em_luta() or mgr.get_tree().get_nodes_in_group("enemies").any(func(e): return not e.is_dead \
			and e.global_position.distance_to(p) <= float(dados().perigo_px)):
		return "perigo"
	if mgr.carga.fase == "leva":
		return "ocupado"
	if not gratis() and mgr.player.money < preco(vila, para):
		return "sem_dinheiro"
	return ""

func segue(npc: VillagerNpc, para: String) -> void:
	mgr.end_talk_if(npc)
	var de := vila
	_grava()["seg"] = {"de": de, "para": para, "i": 0, "x": global_position.x, "y": global_position.y,
		"ate": mgr.abs_hour() + horas(de, para) * float(dados().desiste.vezes) + float(dados().desiste.mais_horas)}
	_registra("seguiu", de, para, npc.def.id)
	_marca_saida()
	_retoma(guardado().seg)
	_grita("ape", para)

# A viagem pula: escurece, o relógio anda, ele desce na parada de lá
func viaja(para: String) -> void:
	if viajando or fase == "" or _impede(para) != "":
		return
	viajando = true
	var id := str(guardado().get("quem", {}).get("id", ""))
	if mgr.npcs.has(id):
		mgr.end_talk_if(mgr.npcs[id])
	var de := vila
	var x := dados()
	if not gratis():
		mgr.player.money -= preco(de, para)
	_grava()["viajou"] = true
	GameData.world_flags["carroca_viajou"] = true
	_registra("embarcou", de, para, id)
	# parada, parte às 18h; na estrada, só o que falta dela
	var h := maxf(0.0, float(x.hora) - mgr.hour()) + horas(de, para) if fase == "espera" \
		else horas(de, para) * minf(1.0, _comprimento(PackedVector2Array([global_position]) + _fila) / _comprimento(rota(de, para)))
	await Transition.fade_out()
	_marca_saida()
	_acaba()
	_passa_tempo(h)
	var onde := parada(para) if para != x.capital else rota(para, x.capital_saida)[0]
	_poe_jogador(onde)
	for i in 30:
		await get_tree().process_frame
	_poe_jogador(onde)
	_registra("chegou", de, para, "")
	viajando = false
	await Transition.fade_in()

func _passa_tempo(h: float) -> void:
	var dn = mgr.world.day_night
	GameData.clock_offset += h
	if dn.freeze_hour >= 0.0:
		dn.freeze_hour = fposmod(dn.freeze_hour + h, 24.0)
	dn._update(false)
	# fome de quem andou esse tempo
	var batidas: float = h * float(dn.day_length) / 24.0 / mgr.player.hunger_timer.wait_time
	mgr.player.hungry_percentage = maxf(0.0, mgr.player.hungry_percentage - batidas * 3.0)
	mgr.player.hunger_changed.emit(mgr.player.hungry_percentage)

func _poe_jogador(at: Vector2) -> void:
	var p: Node2D = mgr.player
	p.global_position = at
	p.velocity = Vector2.ZERO
	mgr.world.streamer.update_now()
	var nav: NavService = NavService.find(get_tree())
	if nav:
		p.global_position = nav.nearest_free(at)

func _registra(como: String, de: String, para: String, npc: String) -> void:
	PlayerLog.add("carroca", {"como": como, "de": de, "para": para, "npc": npc, "village": de})
	mgr.record_event("carroca", {"como": como, "de": de, "para": para, "npc": npc}, mgr.player.global_position,
		[npc] if npc != "" else [], true)

# ─── Conversa ────────────────────────────────────────────────────────────────

static func topicos(t: DialogueTopics) -> void:
	var x := dados()
	var novo := func(id: String, label: String, req: Dictionary, fx: Dictionary, next: Array, raiz: bool) -> void:
		t.topics[id] = {"id": id, "label": label, "say": label, "priority": 95, "repeatable": true, "follow_only": not raiz,
			"requires": {"carroceiro": true}.merged(req), "replies": [{"text": "", "effects": {"carroca": fx}, "next": next}]}
		t._order.append(id)
	var la := str(x.capital)
	novo.call("carroca_onde", "Para onde vai?", {"na_capital": false}, {"faz": "onde"}, ["carroca_preco", "carroca_embarca", "carroca_ape"], true)
	novo.call("carroca_preco", "Quanto custa?", {"na_capital": false}, {"faz": "preco"}, ["carroca_embarca", "carroca_ape"], true)
	novo.call("carroca_embarca", "Vou subir.", {"na_capital": false}, {"faz": "embarca"}, [], true)
	novo.call("carroca_ape", "Vou a pé, atrás.", {"na_capital": false}, {"faz": "ape"}, [], true)
	var destinos: Array = x.vilas.map(func(v): return "carroca_ir:" + v)
	novo.call("carroca_onde_cap", "Para onde vai?", {"na_capital": true}, {"faz": "onde"}, destinos, true)
	for v in x.vilas:
		novo.call("carroca_ir:" + v, nome(v), {}, {"faz": "preco", "para": v}, ["carroca_embarca:" + v, "carroca_ape:" + v], false)
		novo.call("carroca_embarca:" + v, "Vou subir.", {}, {"faz": "embarca", "para": v}, [], false)
		novo.call("carroca_ape:" + v, "Vou a pé, atrás.", {}, {"faz": "ape", "para": v}, [], false)

# A telinha de confirmar (folha de papel do jogo): o mundo para enquanto ela está aberta
class TelaCarroca extends CanvasLayer:
	const LARGURA := 460.0
	var cart: Carroca
	var botoes := {}                     # vila -> Button ("" = ficar)
	var _pausado := false

	func _init(c: Carroca) -> void:
		cart = c
		layer = 30
		process_mode = Node.PROCESS_MODE_ALWAYS

	func _ready() -> void:
		add_to_group("tela_carroca")
		_pausado = get_tree().paused
		get_tree().paused = true
		var o := cart.oferta(cart.destino())
		var opcoes: Array = o[2] + [[str(Carroca.dados().tela.fica), ""]]
		var tam := Vector2(LARGURA, Folha.PAUTA * (6 + ceili(opcoes.size() / 2.0)))
		var fundo := ColorRect.new()
		fundo.color = Color(0.04, 0.03, 0.05, 0.5)
		fundo.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		add_child(fundo)
		var papel := Control.new()
		fundo.add_child(papel)
		Folha.centrar(papel, tam)
		papel.add_child(Folha.nova(false, tam))
		var w := LARGURA - 60.0
		Folha.escreve(papel, o[0], 30, Folha.PAUTA, w, Folha.cor("destaque"), Folha.TITULO)
		var y := Folha.escreve(papel, o[1], 30, Folha.PAUTA * 2, w, Folha.cor("tinta")) + Folha.PAUTA
		for i in opcoes.size():
			var v: String = opcoes[i][1]
			Folha.link(papel, opcoes[i][0], 30 + (i % 2) * w / 2.0, y + (i / 2) * Folha.PAUTA, w / 2.0, Folha.cor("tinta"), escolhe.bind(v))
			botoes[v] = papel.get_child(-1)
		botoes[opcoes[0][1]].grab_focus.call_deferred()

	# "" = ficar
	func escolhe(para: String) -> void:
		remove_from_group("tela_carroca")
		get_tree().paused = _pausado
		queue_free()
		if para != "":
			cart.viaja(para)

	func _input(event: InputEvent) -> void:
		if event.is_action_pressed("ui_cancel") or event.is_action_pressed("pause"):
			get_viewport().set_input_as_handled()
			escolhe("")
