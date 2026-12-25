class_name Efeitos
extends Node2D
# A sensação das ações: poeira, faísca, silhueta, tremida, pausa de impacto, clarão e som.
# O jogo só diz O QUE aconteceu, pelo nome: Efeitos.toca(nó, "dash_sai", {"dir": d}). O que
# aparece, com que força e por quanto tempo está em data/world/efeitos.json (efeito novo = linha lá).
#
# - Só imagem e som: não mexe em dano, posição, velocidade nem save, e tem sorteio próprio.
# - A pausa de impacto para só o DESENHO de quem bateu e de quem apanhou, e a animação corre um
#   pouco depois para acabar na mesma hora. Engine.time_scale, timers e comandos não são tocados.
# - Tremida: vale a mais forte do momento (não soma) e sempre morre. Tudo que mexe na câmera é
#   multiplicado por Settings.tremida; clarões, por Settings.claroes.
# - Rajadas e silhuetas são reaproveitadas, com teto de nós vivos.
# Nasce sozinho no mundo na primeira ação; sem mundo (tela inicial), não faz nada.

const DADOS := "res://data/world/efeitos.json"
const GRUPO := &"efeitos"
const MAX_RAJADAS := 56
const MAX_SILHUETAS := 8
const MAX_NUVENS := 14
const MAX_TUFOS := 90            # numa nuvem só
const MAX_VOZES := 6
const RECUPERA := 1.6            # velocidade da animação depois da pausa, até recuperar o atraso
const CLARAO_ESPERA := 0.4       # s entre dois clarões de tela: nunca pisca em sequência

static var _d: Dictionary
static var _vivo: WeakRef

static func dados() -> Dictionary:
	if _d.is_empty():
		_d = JSON.parse_string(FileAccess.get_file_as_string(DADOS))
	return _d

static func em(de: Node) -> Efeitos:
	var e: Efeitos = _vivo.get_ref() if _vivo else null
	if e and e.is_inside_tree() and not e.is_queued_for_deletion():
		return e
	var mundo := de.get_tree().get_first_node_in_group("world") if de.is_inside_tree() else null
	if mundo == null or not mundo.is_node_ready():
		return null
	e = Efeitos.new()
	e.name = "Efeitos"
	mundo.add_child(e)
	_vivo = weakref(e)
	return e

# Toca o efeito `nome`. o: em (chão, no mundo), alt (px acima dele), dir, forca (1 = normal),
# alvo e quem (nós com `sprite`), cor (a do feitiço, para "tema"). Devolve a pausa, em s.
static func toca(de: Node, nome: String, o := {}) -> float:
	var e := em(de)
	return e._toca(nome, de, o) if e else 0.0

# Um golpe que acertou: leve, forte ou o que matou, pelo pedaço da vida que levou
static func acerto(alvo: Node2D, de: Node, fracao: float, matou: bool) -> float:
	var g: Dictionary = dados().acerto
	var nome: String = g.mata if matou else (g.forte if fracao >= float(g.forte_de) else g.leve)
	if not (alvo is Player or de is Player or de == null):
		nome = g.alheio                          # briga dos outros: faísca, sem mexer na câmera
	var de_onde: Vector2 = (de as Node2D).global_position if de is Node2D else alvo.global_position
	return toca(alvo, nome, {"alvo": alvo, "dir": de_onde.direction_to(alvo.global_position), "alt": altura(alvo) * 0.55,
		"forca": peso(alvo)})

# Quanto o corpo pesa nos efeitos (criatura grande bate e cai mais forte)
static func peso(n: Node) -> float:
	return float(dados().peso.get(_tipo(n), 1.0))

static func _tipo(n: Node) -> String:
	return str(n.get(&"enemy_type")) if n and is_instance_valid(n) else ""

static func altura(n: Node) -> float:
	var h = n.get(&"body_height")
	if h == null and n.get(&"hurtbox"):
		h = (n.hurtbox.get_child(0) as CollisionShape2D).shape.size.y
	return float(h) if h != null else 30.0

# O golpe da criatura desceu, acertando ou não: as pesadas batem no chão
static func pancada(n: Node2D, dir: Vector2, adiante: float) -> void:
	var nome := str(dados().pancada.get(_tipo(n), ""))
	if nome != "":
		toca(n, nome, {"em": n.global_position + dir * adiante, "dir": dir, "forca": peso(n)})

# Criatura que faz o chão tremer: cada pé no chão (quadros 0 e metade do ciclo) toca o seu passo
static func passos(n: Node2D, s: AnimatedSprite2D) -> void:
	var nome := str(dados().passo.get(_tipo(n), ""))
	if nome == "":
		return
	s.frame_changed.connect(func():
		var a := String(s.animation)
		if (a.begins_with("walk") or a.begins_with("run")) and s.frame % maxi(1, s.sprite_frames.get_frame_count(a) / 2) == 0:
			toca(n, nome, {"dir": n.get(&"direction"), "forca": peso(n) * (1.0 if a.begins_with("run") else 0.6)}))

# ─── Estado ──────────────────────────────────────────────────────────────────

var _rng := RandomNumberGenerator.new()
var _rajadas: Array[Rajada] = []
var _silhuetas: Array[Silhueta] = []
var _nuvens: Array[Nuvem] = []
var _vozes: Array[AudioStreamPlayer] = []
var _pausas := {}                 # AnimatedSprite2D -> [falta parar, atraso a recuperar]
var _estica := {}                 # Node2D -> {base, posto, de, t, s}
var _brancos := {}                # ShaderMaterial -> [força, t, s]
var _treme := {"px": 0.0, "t": 0.0, "s": 1.0, "dir": Vector2.RIGHT, "hz": 14.0}
var _coice := Vector2.ZERO        # empurrão da câmera, volta por mola
var _coice_v := Vector2.ZERO
var _frente := Vector2.ZERO       # quanto a câmera olha adiante
var _frente_v := Vector2.ZERO
var _vento := 0.0
var _vento_corre := 0.0
var _desde_clarao := 9.0
var _brilho := [0.0, 1.0, 0.0]    # clarão da tela: força, duração, t
var _camada: CanvasLayer
var _tela: ColorRect
var _riscos: ColorRect

func _init() -> void:
	add_to_group(GRUPO)
	y_sort_enabled = true
	process_priority = -10         # antes da Camera2D: mudar o offset depois dela a faria dar dois passos no quadro
	_rng.randomize()
	_camada = CanvasLayer.new()      # mesma camada do HUD, mas embaixo dele (índice menor na árvore)
	_camada.layer = 1
	add_child(_camada)
	_riscos = _cobre()
	var m := ShaderMaterial.new()
	m.shader = preload("res://scenes/effects/vento.gdshader")
	_riscos.material = m
	_tela = _cobre()

func _cobre() -> ColorRect:
	var r := ColorRect.new()
	r.set_anchors_preset(Control.PRESET_FULL_RECT)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	r.visible = false
	_camada.add_child(r)
	return r

# Saiu de cena (troca de mapa, volta ao título): devolve tudo o que emprestou
func _exit_tree() -> void:
	for s in _pausas:
		if is_instance_valid(s):
			s.speed_scale = 1.0
	for n in _estica:
		if is_instance_valid(n) and n.scale == _estica[n].posto:
			n.scale = _estica[n].base
	for m in _brancos:
		m.set_shader_parameter("clarao", 0.0)
	_pausas.clear()
	_estica.clear()
	_brancos.clear()
	var cam := _camera()
	if cam:
		cam.offset = Vector2.ZERO

func _process(delta: float) -> void:
	_passa_pausas(delta)
	_passa_estica(delta)
	_passa_brancos(delta)
	_passa_tela(delta)
	_passa_camera(delta)

# ─── Tocar ───────────────────────────────────────────────────────────────────

func _toca(nome: String, de: Node, o: Dictionary) -> float:
	var d := dados()
	var no := de as Node2D
	var onde: Vector2 = o.get("em", no.global_position if no else Vector2.ZERO)
	var fundo := Water.depth_at(self, onde)
	var molhado: bool = fundo <= 0.0 and not o.get("no_ar", false)
	var e: Dictionary = d.efeitos.get(nome, {})
	if molhado and e.has("na_agua"):
		e = d.efeitos[e.na_agua]
	if e.is_empty():
		push_warning("efeito '%s' não existe em %s" % [nome, DADOS])
		return 0.0
	if e.has("junta"):
		var rumo: Vector2 = o.get("dir", Vector2.RIGHT)
		for j in e.junta:
			_toca(j.efeito, de, o.merged({"dir": rumo.rotated(deg_to_rad(float(j.get("gira", 0.0)))), "forca": j.get("forca", 1.0), "alt": j.get("alto", 0.0)}, true))
		return 0.0
	var forca := float(o.get("forca", 1.0))
	var dir: Vector2 = (o.get("dir", Vector2.ZERO) as Vector2).normalized()
	var perto := _perto(onde)
	if perto <= 0.0:
		return 0.0                    # fora da tela: nem partícula, nem som
	if e.has("particulas"):
		var linha := Water.water_line(fundo, altura(no), fundo < Water.DEEP) if molhado and no else 0.0      # na água, sai da superfície
		_solta(e.particulas, onde, maxf(linha, float(o.get("alt", 0.0))), dir, forca, o, molhado)
	if e.has("treme"):
		_tremer(float(e.treme.px) * forca * perto, float(e.treme.s), dir, float(e.treme.get("hz", 14.0)))
	if e.has("coice"):
		# 27: com esta mola, o pico dá `coice` px; quanto mais longe já está, menos empurra
		var teto := float(d.coice_max)
		_coice_v = (_coice_v + dir * float(e.coice) * perto * 27.0 * maxf(0.0, 1.0 - _coice.length() / teto)).limit_length(teto * 27.0)
	if e.has("tela"):
		_clarear(Color(e.tela.cor), float(e.tela.a) * minf(forca, 1.5) * perto, float(e.tela.s))
	if e.has("som"):
		_soa(e.som, perto)
	var alvo: Node = o.get("alvo", de)
	var s: AnimatedSprite2D = alvo.get(&"sprite") as AnimatedSprite2D if alvo and is_instance_valid(alvo) else null
	if s == null:
		return 0.0
	if e.has("branco"):
		_branquear(s, float(e.branco[0]), float(e.branco[1]))
	if e.has("estica"):
		_esticar(s, e.estica, dir)
	if e.has("silhueta"):
		_vulto(s, Color(e.silhueta.cor, float(e.silhueta.a)), float(e.silhueta.s))
	if e.has("pausa"):
		return _parar(s, minf(float(e.pausa) * sqrt(forca), float(d.pausa_max)))
	return 0.0

# 1 perto do meio da tela, 0 longe dela
func _perto(p: Vector2) -> float:
	var cam := get_viewport().get_camera_2d()
	if cam == null:
		return 1.0
	var meia := get_viewport_rect().size / cam.zoom * 0.5
	return 1.0 - smoothstep(0.75, 1.35, cam.get_screen_center_position().distance_to(p) / meia.length())

func _entre(v) -> float:
	return _rng.randf_range(float(v[0]), float(v[1])) if v is Array else float(v)

func _solta(lista: Array, onde: Vector2, alt: float, dir: Vector2, forca: float, o: Dictionary, molhado: bool) -> void:
	var r: Rajada = null
	for g in lista:
		var cores := _cores(g, onde, o, molhado)
		if cores.is_empty():
			continue
		if g.tipo == "nuvem":
			_enche(g, cores, onde, alt, dir, forca)
			continue
		if r == null:
			r = _rajada()
			r.position = onde.round()
			r.z_index = 0
		if g.get("frente", false):
			r.z_index = 2
		var base := dir if dir != Vector2.ZERO else Vector2.UP
		var larg: Array = g.get("larg", [0, 0])
		for i in roundi(float(g.get("n", 1)) * (1.0 if g.get("fixo", false) else lerpf(1.0, forca, 0.7))):
			var p := Rajada.P.new()
			p.tipo = Rajada.TIPOS[g.tipo]
			var leque := deg_to_rad(float(g.get("leque", 0.0))) * 0.5
			p.vel = base.rotated(deg_to_rad(float(g.get("rumo", 0.0))) + _rng.randf_range(-leque, leque)) * _entre(g.get("vel", 0.0))
			p.vel.y *= float(g.get("achata", 1.0))
			p.vel.y -= _entre(g.get("sobe", 0.0))
			p.pos = Vector2(_rng.randf_range(-1, 1) * float(larg[0]), _rng.randf_range(-1, 1) * float(larg[1]) - alt * float(g.get("alt", 1.0)))
			p.pos += base * _entre(g.get("adiante", 0.0))
			if g.has("corpo"):        # espalha pela altura do corpo, da cabeça ao pé
				p.pos.y -= _rng.randf() * float(g.corpo)
			p.vida = _entre(g.get("vida", 0.3))
			p.t = -_entre(g.get("espera", 0.0))
			p.freio = float(g.get("freio", 0.0))
			p.grosso = roundf(_entre(g.get("grosso", 1.0)))
			p.grav = float(g.get("grav", 0.0))
			p.chao = _rng.randf_range(-1.0, 3.0) if p.tipo == Rajada.LASCA and p.grav > 0.0 else INF
			p.tam = Vector2(_entre(g.tam), 0.0)
			p.cor = cores[_rng.randi() % cores.size()]
			p.cor.a = float(g.get("a", 1.0))
			if p.tipo == Rajada.FOGO:
				p.tons = cores.duplicate()
				p.tons.sort_custom(func(a: Color, b: Color): return a.get_luminance() < b.get_luminance())
			if p.tipo == Rajada.ANEL:
				p.tam = Vector2(float(g.tam[0]), float(g.tam[1]) * forca)
				p.grav = float(g.get("oval", 0.5))
			r.parts.append(p)

# Fumaça: entra na nuvem que já estiver ali (mesmo chão), para tudo virar uma massa só
func _enche(g: Dictionary, cores: Array, onde: Vector2, alt: float, dir: Vector2, forca: float) -> void:
	var tons := Nuvem.quatro(cores[0], cores[1])
	var nv: Nuvem = null
	for x in _nuvens:
		if x.aceita(onde, tons, g.get("frente", false)) and x.tufos.size() < MAX_TUFOS:
			nv = x
	if nv == null:
		nv = _pega(_nuvens, MAX_NUVENS, func(): return Nuvem.new())
		nv.comeca(onde, tons, g.get("frente", false))
	var base := dir if dir != Vector2.ZERO else Vector2.UP
	var larg: Array = g.get("larg", [0, 0])
	var leque := deg_to_rad(float(g.get("leque", 0.0))) * 0.5
	for i in roundi(float(g.get("n", 1)) * lerpf(1.0, forca, 0.7)):
		var p := Nuvem.T.new()
		p.vel = base.rotated(deg_to_rad(float(g.get("rumo", 0.0))) + _rng.randf_range(-leque, leque)) * _entre(g.get("vel", 0.0))
		p.vel.y *= float(g.get("achata", 0.6))
		p.sobe = _entre(g.get("sobe", 8.0))
		p.raio = _entre(g.tam) * lerpf(1.0, forca, 0.4)
		p.pos = onde - nv.position + base * Vector2(1, float(g.get("achata", 1.0))) * _entre(g.get("adiante", 0.0)) \
			+ Vector2(_rng.randf_range(-1, 1) * float(larg[0]), _rng.randf_range(-1, 1) * float(larg[1]) - alt * float(g.get("alt", 1.0)) - p.raio * 0.5)
		p.vida = _entre(g.get("vida", 0.5)) * (0.7 + 0.3 * p.raio / float(g.tam[1]))   # o pequeno some antes
		p.t = -_entre(g.get("espera", 0.0))
		p.freio = float(g.get("freio", 4.0))
		p.ang = _rng.randf() * TAU
		p.gira = _rng.randf_range(-2.2, 2.2)
		p.brilha = _rng.randf() < 0.55
		nv.tufos.append(p)

# Cor por nome: chão do lugar, água, carne/osso do alvo, tema (feitiço); ou uma lista de cores
func _cores(g: Dictionary, onde: Vector2, o: Dictionary, molhado: bool) -> Array:
	var c = g.cor
	if c is Array:
		return c.map(func(x): return Color(x))
	match str(c):
		"chao":
			if molhado or o.get("no_ar", false):
				return []              # na água e voando não há poeira
			var st := Water.streamer(self)
			var chaos: Dictionary = dados().chao
			return chaos.get(st.biome_at(onde) if st else "", chaos[""]).map(func(x): return Color(x))
		"materia":
			var m: Dictionary = dados().materia
			return m[m.de.get(_tipo(o.get("alvo")), "carne")].map(func(x): return Color(x))
	var tema: Color = o.get("cor", Color.WHITE)
	return [tema, tema.lerp(Color(1.0, 0.95, 0.8), 0.55), tema.darkened(0.2)]

# ─── Nós reaproveitados ──────────────────────────────────────────────────────

# Um nó livre da lista; no teto, o mais antigo dá lugar
func _pega(lista: Array, teto: int, novo: Callable) -> Node:
	for x in lista:
		if x.livre:
			return x
	var n: Node = null
	if lista.size() < teto:
		n = novo.call()
		add_child(n)
	else:
		n = lista.pop_front()
	lista.append(n)
	return n

func _rajada() -> Rajada:
	var r: Rajada = _pega(_rajadas, MAX_RAJADAS, func(): return Rajada.new())
	r.parts.clear()
	r.livre = false
	r.visible = true
	r.set_process(true)
	return r

func _vulto(s: AnimatedSprite2D, cor: Color, vida: float) -> void:
	(_pega(_silhuetas, MAX_SILHUETAS, func(): return Silhueta.new()) as Silhueta).mostra(s, cor, vida)

func vivos() -> int:
	return (_rajadas + _silhuetas + _nuvens).filter(func(n): return not n.livre).size()

func _soa(som: Dictionary, perto: float) -> void:
	var v: AudioStreamPlayer = null
	for x in _vozes:
		if not x.playing:
			v = x
			break
	if v == null and _vozes.size() < MAX_VOZES:
		v = AudioStreamPlayer.new()
		v.bus = &"SFX"
		add_child(v)
		_vozes.append(v)
	elif v == null:
		v = _vozes.pop_front()
		_vozes.append(v)
	v.stream = load("res://audio/" + str(som.arq))
	v.volume_db = float(som.get("db", -8.0)) + linear_to_db(maxf(perto, 0.05))
	v.pitch_scale = _entre(som.get("tom", 1.0))
	v.play(float(som.get("de", 0.0)))

# ─── No corpo: pausa, clarão e esticada ──────────────────────────────────────

func _parar(s: AnimatedSprite2D, seg: float) -> float:
	var p: Array = _pausas.get(s, [0.0, 0.0])
	p[0] = maxf(p[0], seg)
	s.speed_scale = 0.0
	_pausas[s] = p
	return seg

func _passa_pausas(delta: float) -> void:
	for s in _pausas.keys():
		if not is_instance_valid(s):
			_pausas.erase(s)
			continue
		var p: Array = _pausas[s]
		if p[0] > 0.0:
			p[1] = minf(p[1] + minf(delta, p[0]), 0.2)
			p[0] -= delta
		if p[0] <= 0.0:
			s.speed_scale = RECUPERA if p[1] > 0.0 else 1.0
			p[1] -= delta * (RECUPERA - 1.0)
			if p[1] <= 0.0:
				s.speed_scale = 1.0
				_pausas.erase(s)

func _branquear(s: AnimatedSprite2D, k: float, seg: float) -> void:
	var m := s.material as ShaderMaterial
	if m == null:
		m = ShaderMaterial.new()
		m.shader = Aparencia.SHADER
		s.material = m
	_brancos[m] = [k * Settings.claroes, 0.0, seg]
	m.set_shader_parameter("clarao", k * Settings.claroes)

func _passa_brancos(delta: float) -> void:
	for m in _brancos.keys():
		var b: Array = _brancos[m]
		b[1] += delta
		var k := clampf(b[1] / b[2], 0.0, 1.0)
		m.set_shader_parameter("clarao", b[0] * (1.0 - smoothstep(0.35, 1.0, k)))
		if k >= 1.0:
			_brancos.erase(m)

# estica = [ao longo da direção, na outra, s]: 1.15 estica, 0.88 achata; volta com um balanço
func _esticar(n: Node2D, e: Array, dir: Vector2) -> void:
	var ao := absf(dir.x) > absf(dir.y)
	var x: Dictionary = _estica.get(n, {"base": n.scale, "posto": n.scale})
	x.de = Vector2(e[0], e[1]) if ao else Vector2(e[1], e[0])
	x.t = 0.0
	x.s = float(e[2])
	_estica[n] = x

func _passa_estica(delta: float) -> void:
	for n in _estica.keys():
		if not is_instance_valid(n):
			_estica.erase(n)
			continue
		var x: Dictionary = _estica[n]
		if n.scale != x.posto:        # trocaram o corpo (evoluiu, vestiu): a escala nova é a certa
			x.base = n.scale
		x.t += delta
		var k := clampf(x.t / x.s, 0.0, 1.0)
		var volta := (1.0 - k) * (1.0 - k) * cos(k * PI * 1.5)
		n.scale = x.base * (Vector2.ONE + (x.de - Vector2.ONE) * volta) if k < 1.0 else x.base
		x.posto = n.scale
		if k >= 1.0:
			_estica.erase(n)

# ─── Tela ────────────────────────────────────────────────────────────────────

func _clarear(cor: Color, a: float, seg: float) -> void:
	if _desde_clarao < CLARAO_ESPERA or Settings.claroes <= 0.0:
		return
	_desde_clarao = 0.0
	_brilho = [a * Settings.claroes, seg, 0.0]
	_tela.color = Color(cor, 0.0)

func _passa_tela(delta: float) -> void:
	_desde_clarao += delta
	_brilho[2] += delta
	var k: float = clampf(_brilho[2] / _brilho[1], 0.0, 1.0)
	_tela.color.a = _brilho[0] * smoothstep(0.0, 0.12, k) * (1.0 - smoothstep(0.12, 1.0, k))
	_tela.visible = _tela.color.a > 0.002
	var c: Dictionary = dados().camera
	var j := _jogador()
	var quer := 0.0
	var rumo := Vector2.ZERO
	if j:
		rumo = j.dash_dir if j.is_dodging else j.velocity.normalized()
		quer = float(c.vento_dash) if j.is_dodging else (float(c.vento_corre) if j.correndo() else 0.0)
	_vento = lerpf(_vento, quer, 1.0 - exp(-delta * (22.0 if quer > _vento else 5.0)))
	_riscos.visible = _vento * Settings.claroes > 0.01
	if _riscos.visible:
		_vento_corre += delta * lerpf(240.0, 900.0, _vento)
		var m := _riscos.material as ShaderMaterial
		if rumo != Vector2.ZERO:
			m.set_shader_parameter("rumo", rumo)
		m.set_shader_parameter("forca", _vento * Settings.claroes)
		m.set_shader_parameter("corre", _vento_corre)
		m.set_shader_parameter("px", _px_tela())

# ─── Câmera ──────────────────────────────────────────────────────────────────

func _jogador() -> Player:
	return get_tree().get_first_node_in_group("player") as Player if is_inside_tree() else null

func _camera() -> Camera2D:
	var j := _jogador()
	return j.get_node_or_null("Camera2D") as Camera2D if j else null

# px da tela por px do mundo
func _px_tela() -> float:
	var cam := get_viewport().get_camera_2d()
	return maxf(0.5, (cam.zoom.x if cam else 1.0) * get_viewport().get_stretch_transform().x.x)

func _tremer(px: float, seg: float, dir: Vector2, hz: float) -> void:
	px = minf(px, float(dados().treme_max))
	if px <= _tremendo():
		return                        # já treme mais forte que isso
	_treme = {"px": px, "t": 0.0, "s": seg, "dir": dir if dir != Vector2.ZERO else Vector2.DOWN, "hz": hz}

func _tremendo() -> float:
	var k := clampf(_treme.t / _treme.s, 0.0, 1.0)
	return _treme.px * (1.0 - k) * (1.0 - k)

func _passa_camera(delta: float) -> void:
	var cam := _camera()
	if cam == null:
		return
	delta = minf(delta, 0.05)
	_treme.t += delta
	var f := _tremendo()
	var w: float = _treme.t * TAU * _treme.hz
	var treme: Vector2 = _treme.dir * f * cos(w) + _treme.dir.orthogonal() * f * 0.35 * sin(w * 1.37)
	# mola criticamente amortecida: vai e volta sem passar do ponto
	_coice_v += (-_coice * 100.0 - _coice_v * 20.0) * delta
	_coice = (_coice + _coice_v * delta).limit_length(float(dados().coice_max))
	var c: Dictionary = dados().camera
	var j := _jogador()
	var alvo := Vector2.ZERO
	if j.is_dodging:
		alvo = j.dash_dir * float(c.dash)
	elif j.correndo():
		alvo = j.velocity.normalized() * float(c.corre)
	var rapidez := float(c.rapidez_dash) if j.is_dodging else float(c.rapidez)
	_frente_v += ((alvo - _frente) * rapidez * rapidez - _frente_v * 2.0 * rapidez) * delta
	_frente += _frente_v * delta
	var px := _px_tela()
	# a tremida anda em pixel inteiro da tela (a arte não cintila); o olhar adiante é contínuo
	cam.offset = (((treme + _coice) * px).round() / px + _na_borda(cam, _frente)) * Settings.tremida

# A câmera olha adiante só até o limite do mapa (ou do cômodo)
func _na_borda(cam: Camera2D, v: Vector2) -> Vector2:
	var meia := get_viewport_rect().size / cam.zoom * 0.5
	var c := cam.get_screen_center_position() - cam.offset
	return Vector2(clampf(v.x, minf(0.0, cam.limit_left + meia.x - c.x), maxf(0.0, cam.limit_right - meia.x - c.x)),
		clampf(v.y, minf(0.0, cam.limit_top + meia.y - c.y), maxf(0.0, cam.limit_bottom - meia.y - c.y)))
