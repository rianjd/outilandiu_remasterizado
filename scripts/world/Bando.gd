class_name Bando
extends RefCounted
# Animais que andam juntos (todo animal comum tem um, nem que seja sozinho): pastam em volta do
# mesmo ponto, mudam de lugar atrás do guia, se assustam e fogem juntos, e os que caçam, caçam.
# Os números de cada bicho estão em data/world/criaturas.json (bando, foge, caca); quem teme quem e
# quem ataca quem é só com Instinto.gd. Enemy.gd pergunta `destino` e anda; ninguém mais manda nele.

enum {PASTA, ALERTA, JUNTA, FOGE, RESPIRA, ESPREITA, PERSEGUE, COME}

const PENSA := 0.25              # s entre duas decisões do bando
const LONGE_DO_JOGADOR := 700.0  # daqui em diante decide PREGUICA vezes menos
const PREGUICA := 3
const NOITE := [19.0, 6.0]       # os de fazenda ficam no abrigo

var bichos: Array = []
var cfg := {}                    # do primeiro: é a espécie do bando
var casa := {}                   # de fazenda: a linha de fazendas.json, com `vila`
var estado := PASTA
var meio := Vector2.INF          # onde pastam agora
var de: Node2D                   # de quem fogem
var fuga := Vector2.INF
var presa: Enemy
var comida: Enemy                # a caça abatida, enquanto comem
var guia: Enemy
var vigia: Enemy

var _t := 0.0                    # quanto falta neste estado
var _muda := 0.0
var _fome := 0.0
var _pensa_left := 0.0
var _quadro := -1
var _recolhido := false

static var _cacas := []          # GameData.playtime de cada presa abatida

func _init(c: Dictionary, onde := {}) -> void:
	cfg = c
	casa = onde
	var f: Array = EnemyConfig.dados().cacada.fome
	_fome = randf_range(f[0], f[1])

func entra(b: Enemy) -> void:
	bichos.append(b)
	b.bando = self

func sai(b: Enemy) -> void:
	bichos.erase(b)

func vivos() -> Array:
	return bichos.filter(func(b): return is_instance_valid(b) and b.is_inside_tree() and not b.is_dead)

func jeito() -> Dictionary:
	return cfg.get("bando", {})

func _raio() -> float:
	return float(jeito().get("raio", 50.0))

# Distância entre dois do bando parados: o corpo inteiro de cada um aparece
static func folga(c: Dictionary) -> float:
	return float(c.footprint.x) * 1.6 + 8.0

func _centro(l: Array) -> Vector2:
	return l.reduce(func(s, b): return s + b.global_position, Vector2.ZERO) / maxf(1.0, l.size())

# ─── Decidir (uma vez por quadro, seja quem for que chame) ───────────────────

func pensa(delta: float) -> void:
	var q := Engine.get_physics_frames()
	if q == _quadro:
		return
	_quadro = q
	_t -= delta
	_muda -= delta
	_fome -= delta
	_pensa_left -= delta
	if _pensa_left > 0.0:
		return
	var l := vivos()
	if l.is_empty():
		return
	if not l.has(guia):
		guia = l[0]
	if not l.has(vigia):
		vigia = l[-1]
	if meio == Vector2.INF:
		_assenta(_centro(l), l)
	var ao_jogador := guia.global_position.distance_to(guia.player.global_position)
	_pensa_left = PENSA * (PREGUICA if ao_jogador > LONGE_DO_JOGADOR else 1)
	if ao_jogador < 190.0 and not PlayerLog.has_tag("viu_bicho:" + guia.enemy_type):
		PlayerLog.add("viu_bicho", {"id": guia.enemy_type})
	match estado:
		PASTA:
			_pasta(l)
		ALERTA:
			if _t <= 0.0 or _perigo(l) < 45.0:
				if str(cfg.get("foge", {}).get("jeito", "")) == "junta" and _perigo(l) > 80.0:
					estado = JUNTA
					meio = _centro(l)
					_t = 1.1
				else:
					_corre(l)
		JUNTA:
			if _t <= 0.0 or _perigo(l) < 60.0:
				_corre(l)
		FOGE:
			_fugindo(l)
		RESPIRA:
			if _t <= 0.0:
				estado = PASTA
				_assenta(casa_agora() if not casa.is_empty() else _centro(l), l)
		ESPREITA, PERSEGUE, COME:
			_cacando(l)

func _pasta(l: Array) -> void:
	if not casa.is_empty() and _recolhido != _de_noite():
		_recolhido = _de_noite()
		_assenta(casa_agora(), l)
	elif _muda <= 0.0:
		_muda_de_lugar(l)
	if cfg.has("caca") and _fome <= 0.0 and _pode_cacar():
		_procura(l)

func _de_noite() -> bool:
	var h: float = guia.get_parent().day_night.hour
	return h >= NOITE[0] or h < NOITE[1]

func casa_agora() -> Vector2:
	var p: Array = casa.abrigo if _recolhido else casa.em
	return Vector2(p[0], p[1])

# ─── Pastar e mudar de lugar ─────────────────────────────────────────────────

# Passam a pastar em volta de `onde`: cada um com o seu canto, sem um em cima do outro
func _assenta(onde: Vector2, l: Array) -> void:
	meio = onde
	var m: Array = jeito().get("muda", [14.0, 30.0])
	_muda = randf_range(m[0], m[1])
	vigia = l.pick_random()
	var r := _raio() * (0.6 if _recolhido else 1.0)
	var postos := []
	var f := folga(cfg)
	for i in l.size():
		var b: Enemy = l[i]
		b.posto = Vector2.from_angle(i * 2.4) * sqrt(i) * f * 0.7      # sem canto livre: em roda, colados
		for tenta in 12:
			var p := Vector2.from_angle(randf() * TAU) * sqrt(randf()) * r
			if postos.all(func(o): return o.distance_to(p) > f * (1.0 - tenta * 0.06)) and pisa(b, onde + p):
				b.posto = p
				break
		postos.append(b.posto)
		b._espera = 0.0 if b == guia else randf_range(0.3, 2.2)
		b._indo_t = 0.0

func _muda_de_lugar(l: Array) -> void:
	var c := Vector2(casa.em[0], casa.em[1]) if not casa.is_empty() else Vector2.INF
	for tenta in 10:
		var p: Vector2 = guia.global_position + Vector2.from_angle(randf() * TAU) * randf_range(60.0, 160.0)
		if not casa.is_empty():
			if _recolhido:
				break
			p = c + Vector2.from_angle(randf() * TAU) * randf() * maxf(8.0, float(casa.raio) - _raio() * 0.5)
		if pisa(guia, p) and _serve(p) and livre(guia, p):
			_assenta(p, l)
			return
	_assenta(meio, l)

# Um lugar em que o bando pode ficar: fora de vila (os selvagens), de estrada, e no que é do bicho
func _serve(p: Vector2) -> bool:
	var sp: Node = guia.get_parent().get("enemy_spawner")
	return not casa.is_empty() or sp == null or not sp.is_safe(p) and sp.serve(cfg, p)

# Chão (ou água rasa, para quem nada) em que o bicho pode pisar
static func pisa(b: Enemy, p: Vector2) -> bool:
	var s := Water.streamer(b)
	if s == null or not s.data:
		return true
	var d := s.water_depth(p)
	if d < b.fundo() or d > float(b.cfg.get("margem", INF)):
		return false
	if d < 0.0:
		return s.cell_info(p) > 0 and not s.cell_info(p) & WorldData.INFO_SOLID
	var nav := b._nav_service()
	return nav.walkable(p, b.nav_agent.large) or b.fundo() < 0.0 and s.is_walkable(p) if nav and nav.ready_at(p) else s.is_walkable(p)

# Dá para ir reto daqui até p
static func livre(b: Enemy, p: Vector2) -> bool:
	var pe := b.global_position + b._foot_off
	var nav := b._nav_service()
	if b.fundo() < 0.0 or nav == null or not nav.covers(pe) or not nav.covers(p):      # quem nada, ou fora da grade de caminhos
		var n := int(pe.distance_to(p) / 10.0) + 1
		for i in range(1, n + 1):
			if not pisa(b, pe.lerp(p, float(i) / n)):
				return false
		return true
	return nav.clear_line(pe, p + b._foot_off, b.nav_agent.large, b.nav_agent.meio) and _seco(b, pe, p)

# Nenhuma água funda demais para ele no caminho (a grade de caminhos deixa passar braço de rio estreito)
static func _seco(b: Enemy, a: Vector2, p: Vector2) -> bool:
	var n := int(a.distance_to(p) / 12.0) + 1
	for i in range(1, n + 1):
		if Water.depth_at(b, a.lerp(p, float(i) / n)) < b.fundo():
			return false
	return true

# Para onde vai este bicho agora (INF = fica onde está). Deixa em b._corre se é correndo e em
# b._faz o que ele faz parado.
func destino(b: Enemy, delta: float) -> Vector2:
	b._corre = false
	b._espera -= delta
	match estado:
		ALERTA, RESPIRA:
			if is_instance_valid(de):
				b.direction = b.global_position.direction_to(de.global_position)
			b._faz = "vigia"
			return Vector2.INF
		JUNTA:
			b._corre = true
			b._faz = "vigia"
			var p := meio + b.posto * 0.45
			return p if b.global_position.distance_to(p) > 12.0 else Vector2.INF
		FOGE:
			b._faz = "vigia"
			b._corre = b._espera <= 0.0
			return _na_fuga(b, delta) if b._corre else Vector2.INF
		ESPREITA:
			b._faz = ""
			return _cerca(b)
		COME:
			return _na_caca(b)
	return _pastando(b, delta)

func _pastando(b: Enemy, delta: float) -> Vector2:
	b._licenca -= delta
	if b._licenca <= 0.0 and not b._indo:
		b._licenca = 0.35
		_da_licenca(b)
	var alvo := meio + b.posto
	var i := bichos.find(b)
	var na_fila: bool = jeito().has("fila") and i > 0 and is_instance_valid(bichos[i - 1]) and not bichos[i - 1].is_dead
	if na_fila:                      # atrás de quem vai na frente
		var f: Enemy = bichos[i - 1]
		alvo = f.global_position + f.global_position.direction_to(b.global_position) * float(jeito().fila)
	var d := b.global_position.distance_to(alvo)
	if b._indo:
		b._indo_t += delta
		if d < 5.0 or b._indo_t > 14.0:
			b._indo = false
			if d >= 5.0 and not na_fila:      # não dá para chegar: fica por aqui
				b.posto = b.global_position - meio if b.global_position.distance_to(meio) < _raio() * 1.5 else Vector2.ZERO
	elif d > (8.0 if na_fila else 14.0) and b._espera <= 0.0:
		b._indo = true
		b._indo_t = 0.0
		b._volta = Vector2.INF
	if b._indo:
		b._faz = ""
		b._corre = d > _raio() + 90.0 or b._corria and d > _raio()      # ficou para trás
		b._corria = b._corre
		b._preso_t -= delta
		if b._preso_t <= 0.0:            # andando sem sair do lugar: dá a volta no que o segura
			var preso := b._preso_t > -0.4 and b.global_position.distance_to(b._preso_de) < 4.0
			b._volta = _contorna(b) if preso else (b._volta if b.global_position.distance_to(b._volta) > 8.0 else Vector2.INF)
			b._preso_t = 0.9
			b._preso_de = b.global_position
		return b._volta if b._volta != Vector2.INF else alvo
	b._faz_left -= delta
	if b._faz_left <= 0.0:
		_escolhe(b)
	return Vector2.INF

# Alguém vem andando por cima dele: dá uns passos para o lado
func _da_licenca(b: Enemy) -> void:
	var nav := b._nav_service()
	for a: NavAgent in nav.near(b.global_position, 8.0, b.nav_agent) if nav else []:
		var p := b.global_position + a.pos().direction_to(b.global_position) * (float(cfg.footprint.x) + 14.0)
		if not a.standing() and pisa(b, p):
			b.posto = p - meio
			b._espera = 0.0
			return

# O que faz parado: pasta, olha em volta, ou dá uns passos para o lado
func _escolhe(b: Enemy) -> void:
	b._faz = ""
	b._faz_left = randf_range(1.5, 4.0)
	if _recolhido:
		return
	var come := b.sabe("come") and not b.na_agua()
	var r := randf()
	if b == vigia and jeito().get("vigia", false) and bichos.size() > 1:
		b._faz = "vigia" if r < 0.8 else ""
		b._faz_left = randf_range(3.0, 6.0)
	elif come and r < 0.6:
		b._faz = "come"
		b._faz_left = randf_range(3.0, 8.0)
		_vira_para_agua(b)
	elif r < 0.72:
		b._faz = "gesto"
		b._faz_left = 3.0
	elif r < (0.9 if come else 0.98):
		var p: Vector2 = b.posto + Vector2.from_angle(randf() * TAU) * randf_range(12.0, 26.0)
		if p.length() < _raio() and vivos().all(func(o): return o == b or o.global_position.distance_to(meio + p) > folga(cfg)) and pisa(b, meio + p):
			b.posto = p
		b._faz_left = 1.0

# Na margem, bebe: vira para o lado da água
func _vira_para_agua(b: Enemy) -> void:
	var s := Water.streamer(b)
	if s == null or s.water_depth(b.global_position) > 2.2:
		return
	var menos := INF
	for i in 8:
		var v := Vector2.from_angle(i * TAU / 8.0)
		var d := s.water_depth(b.global_position + v * 20.0)
		if d < menos:
			menos = d
			b.direction = v

# ─── Medo ────────────────────────────────────────────────────────────────────

# Um deles sentiu o perigo: o bando inteiro sabe
func assusta(b: Enemy, quem: Node2D) -> void:
	if estado in [ALERTA, JUNTA, FOGE]:
		if quem != de and (not is_instance_valid(de) or b.global_position.distance_to(quem.global_position) < b.global_position.distance_to(de.global_position) * 0.8):
			de = quem
			fuga = Vector2.INF
		return
	_larga()
	de = quem
	estado = ALERTA
	_t = float(cfg.get("foge", {}).get("pausa", 0.35))
	if Instinto.com_raiva(b, quem) or b.global_position.distance_to(quem.global_position) < 55.0:
		_t = 0.0
	_pensa_left = minf(_pensa_left, _t)

# Bateram num deles: os outros também não esquecem
func apanhou(b: Enemy, quem: Node) -> void:
	if not quem is Node2D or not is_instance_valid(quem):
		return
	for o: Enemy in vivos():
		if o.global_position.distance_to(b.global_position) < 220.0:
			Instinto.irrita(o, quem)

# A que distância está o perigo de quem está mais perto dele (INF = passou)
func _perigo(l: Array) -> float:
	if not is_instance_valid(de) or de.get("is_dead"):
		return INF
	return l.reduce(func(m, b): return minf(m, b.global_position.distance_to(de.global_position)), INF)

func _corre(l: Array) -> void:
	if not is_instance_valid(de):
		estado = RESPIRA
		_t = 1.0
		return
	estado = FOGE
	_t = 9.0
	fuga = Vector2.INF
	for b: Enemy in l:
		b._espera = randf_range(0.0, 0.3)
		b.fuga = Vector2.INF
	_fugindo(l)

func _fugindo(l: Array) -> void:
	var d := _perigo(l)
	if d > float(cfg.get("foge", {}).get("longe", 220.0)) or _t <= 0.0 and d > 150.0:
		estado = RESPIRA
		_t = randf_range(1.8, 3.5)
		return
	if str(cfg.get("foge", {}).get("jeito", "")) == "espalha":
		for b: Enemy in l:
			if b.fuga == Vector2.INF or b.global_position.distance_to(b.fuga) < 24.0:
				b.fuga = _planeja(b, randf_range(-1.1, 1.1))
	elif fuga == Vector2.INF or guia.global_position.distance_to(fuga) < 55.0 \
			or Geometry2D.get_closest_point_to_segment(de.global_position, guia.global_position, fuga).distance_to(de.global_position) < minf(40.0, d * 0.6):
		fuga = _planeja(guia)

# O ponto para onde correr: longe do perigo, em chão livre, sem passar por ele
func _planeja(b: Enemy, desvio := 0.0) -> Vector2:
	var p0 := b.global_position
	var dele := de.global_position
	var para := dele.direction_to(p0).rotated(desvio)
	var agora := p0.distance_to(dele)
	var sobe := str(cfg.get("foge", {}).get("jeito", "")) == "sobe"
	var melhor := Vector2.INF
	var nota := -INF
	var passa := Vector2.INF         # sem saída: o rumo mais comprido, mesmo passando ao lado dele
	for px: float in [220.0, 140.0, 80.0]:
		for i in 12:
			var dir := para.rotated(i * TAU / 12.0)
			var p := p0 + dir * px
			if not pisa(b, p) or not livre(b, p):
				continue
			if passa == Vector2.INF:
				passa = p
			var fim := p.distance_to(dele)
			if fim < agora + 15.0 or Geometry2D.get_closest_point_to_segment(dele, p0, p).distance_to(dele) < agora * 0.75:
				continue
			var n := fim + dir.dot(para) * 60.0
			if sobe:
				n += (altura(p) - altura(p0)) * 900.0
			if b.fundo() < 0.0 and Water.depth_at(b, p) < 0.0:
				n += 70.0                    # quem nada procura a água
			if n > nota:
				nota = n
				melhor = p
		if melhor != Vector2.INF:
			return melhor
	var volta := _da_a_volta(b)
	if volta != Vector2.INF:
		return volta
	if Instinto.temperamento(b).get("encurralado", "") == "ataca":
		for o: Enemy in vivos():
			o.acuado[de.get_instance_id()] = Time.get_ticks_msec() + 4000
	return passa if passa != Vector2.INF else p0

# Esbarrou em algo que a grade de caminhos não vê (raiz, ponta de tronco): anda de lado, rente a ele
func _contorna(b: Enemy) -> Vector2:
	var bateu := b.get_last_slide_collision()
	var com_medo := estado == FOGE and is_instance_valid(de)
	if bateu == null:
		return _planeja(b, randf_range(-1.6, 1.6)) if com_medo else Vector2.INF
	var n := bateu.get_normal()
	var lado := n.orthogonal() * (1.0 if randf() < 0.5 else -1.0)
	if com_medo and lado.dot(de.global_position.direction_to(b.global_position)) < 0.0:
		lado = -lado
	for v: Vector2 in [lado, -lado, n]:
		var p := b.global_position + v * 46.0 + n * 12.0
		if pisa(b, p) and livre(b, p):
			return p
	return _planeja(b, randf_range(-1.6, 1.6)) if com_medo else Vector2.INF

# Não há reta livre: um caminho em volta da casa ou da cerca, que não passe pelo perigo
func _da_a_volta(b: Enemy) -> Vector2:
	var nav := b._nav_service()
	var pe := b.global_position + b._foot_off
	if nav == null or not nav.covers(pe) or b.fundo() < 0.0:
		return Vector2.INF
	var dele := de.global_position
	var melhor := Vector2.INF
	var longe := pe.distance_to(dele) + 30.0
	for i in 8:
		var p := nav.nearest_free(pe + Vector2.from_angle(i * TAU / 8.0) * 190.0, b.nav_agent.large)
		if p.distance_to(dele) < longe or not pisa(b, p):
			continue
		var anda := 0.0
		var perto := INF
		var antes := pe
		for q in nav.find_path(pe, p, b.nav_agent.large, {}, b.nav_agent.meio):
			anda += antes.distance_to(q)
			perto = minf(perto, Geometry2D.get_closest_point_to_segment(dele, antes, q).distance_to(dele)) if _seco(b, antes, q) else 0.0
			antes = q
		if antes.distance_to(p) < 20.0 and anda < 520.0 and perto > 34.0:
			melhor = p - b._foot_off
			longe = p.distance_to(dele)
	return melhor

func _na_fuga(b: Enemy, delta: float) -> Vector2:
	b._preso_t -= delta
	if b._preso_t <= 0.0:                # correndo sem sair do lugar: contorna o que o segura
		if b._preso_t > -0.3 and b.global_position.distance_to(b._preso_de) < 14.0 and is_instance_valid(de):
			b._preso_n += 1
			b.fuga = _contorna(b)
		elif b._preso_de != Vector2.INF:
			b._preso_n = 0
		b._preso_t = 0.5
		if b._preso_n > 2:               # não há saída: para e encara, em vez de correr no lugar
			b._preso_n = 2
			b._preso_t = 1.6
			b.fuga = b.global_position
		b._preso_de = b.global_position
	elif b._preso_t < 0.5 and b.fuga != Vector2.INF and fuga != Vector2.INF and b.global_position.distance_to(b.fuga) < 12.0:
		b.fuga = Vector2.INF             # saiu do aperto: volta para junto do guia
	var f := b.fuga if b.fuga != Vector2.INF else fuga
	if f == Vector2.INF:
		return Vector2.INF
	if f == fuga and b != guia:
		var p: Vector2 = f + b.posto * 0.7
		f = p if pisa(b, p) else f
	if str(cfg.get("foge", {}).get("jeito", "")) == "ziguezague":
		b._zig_left -= delta
		if b._zig_left <= 0.0:
			b._zig_left = randf_range(0.24, 0.42)
			b._zig = -b._zig
		var z: Vector2 = b.global_position + b.global_position.direction_to(f).rotated(b._zig * 0.75) * 44.0
		if b.global_position.distance_to(f) > 50.0 and pisa(b, z) and livre(b, z):
			return z
	if b.global_position.distance_to(f) > 9.0:
		return f
	b._preso_de = Vector2.INF            # parou porque chegou, não porque está preso
	return Vector2.INF

static var _altura := {}

# Altitude do mapa neste ponto, de 0 a 1 (a grade só é lida na primeira cabra que foge)
func altura(p: Vector2) -> float:
	var s := Water.streamer(guia)
	if s == null or s.data == null or not s.data.has_grid("height"):
		return 0.0
	if _altura.get("dir") != s.data.dir:
		_altura = {"dir": s.data.dir, "im": s.data.grid_image("height")}
	var im: Image = _altura.im
	var c := Vector2i(p / Vector2(s.data.size_px()) * Vector2(im.get_size()))
	return im.get_pixelv(c.clamp(Vector2i.ZERO, im.get_size() - Vector2i.ONE)).r

# ─── Caçar ───────────────────────────────────────────────────────────────────

# Não esvazia o mapa: um tanto de presas por tempo de jogo, somando todos os bandos
func _pode_cacar() -> bool:
	var c: Dictionary = EnemyConfig.dados().cacada
	_cacas = _cacas.filter(func(t): return t <= GameData.playtime and GameData.playtime - t < float(c.por))
	return _cacas.size() < int(c.max)

# A presa mais fraca ou mais afastada das outras
func _procura(l: Array) -> void:
	var c: Dictionary = cfg.caca
	var nota := -INF
	for e: Enemy in guia.get_tree().get_nodes_in_group("enemies"):
		if not e.enemy_type in c.presas or e.is_dead or e.bando == null:
			continue
		var d := guia.global_position.distance_to(e.global_position)
		if d > float(c.faro) or Water.depth_at(guia, e.global_position) > float(cfg.get("margem", INF)) or e.na_agua() and guia.fundo() >= 0.0:
			continue
		var n: float = (1.0 - e.health / e.max_health) * 120.0 + (1.0 - e.vigor) * 260.0 + e.global_position.distance_to(e.bando._centro(e.bando.vivos())) - d * 0.35
		if n > nota:
			nota = n
			presa = e
	if presa:
		estado = ESPREITA
		_t = 26.0
		for b: Enemy in l:
			b._indo = false

func _cacando(l: Array) -> void:
	var c: Dictionary = cfg.caca
	if estado == COME:
		if l.any(func(b): return is_instance_valid(b.target) and b.target != comida and b._target_ok(b.target)):      # vieram tomar a caça
			_larga()
			estado = PASTA
		elif _t <= 0.0 or not is_instance_valid(comida):
			if is_instance_valid(comida):
				comida.comido = true
			comida = null
			estado = PASTA
			_fome = float(EnemyConfig.dados().cacada.farto)
			_assenta(_centro(l), l)
		return
	if not is_instance_valid(presa) or presa.is_dead or _t <= 0.0:
		_desiste(l)
		return
	var perto: float = l.reduce(func(m, b): return minf(m, b.global_position.distance_to(presa.global_position)), INF)
	if estado == ESPREITA:
		if perto < float(c.bote) or presa.bando and presa.bando.estado in [ALERTA, JUNTA, FOGE] and perto < float(c.bote) * 1.7:
			estado = PERSEGUE
			_t = float(c.folego)
			for b: Enemy in l:
				b._scan_left = 0.0
		elif perto > float(c.faro) * 1.3:
			_desiste(l)
	elif Water.depth_at(guia, presa.global_position) > float(cfg.get("margem", INF)) + 1.0:      # não sai de perto da água
		_desiste(l)

func _desiste(l: Array) -> void:
	presa = null
	var s: Array = EnemyConfig.dados().cacada.desiste
	_fome = randf_range(s[0], s[1])
	estado = PASTA
	_assenta(_centro(l), l)

# Larga a caçada ou a comida (o que sobrou fica para quem chegar)
func _larga() -> void:
	presa = null
	comida = null

# Abateram a presa (Enemy._die)
func pegou(e: Enemy) -> void:
	_cacas.append(GameData.playtime)
	presa = null
	comida = e
	estado = COME
	_t = float(cfg.caca.come)
	# cada um com o seu lado do corpo, na ordem em que já estão em volta dele
	var l := vivos()
	var de: Vector2 = e.global_position
	var lado := de.angle_to_point(_centro(l))
	l.sort_custom(func(a, b): return angle_difference(lado, de.angle_to_point(a.global_position)) < angle_difference(lado, de.angle_to_point(b.global_position)))
	for i in l.size():
		l[i]._chegou = false
		l[i].posto = Vector2.from_angle(lado + (i - (l.size() - 1) / 2.0) * TAU / l.size())

# Cercando: cada um por um lado, devagar
func _cerca(b: Enemy) -> Vector2:
	if not is_instance_valid(presa):
		return Vector2.INF
	var l := vivos()
	var lado := (l.find(b) - (l.size() - 1) / 2.0) * 0.45
	var p: Vector2 = presa.global_position + presa.global_position.direction_to(b.global_position).rotated(lado) * float(cfg.caca.bote) * 0.7
	return p if pisa(b, p) else presa.global_position

func _na_caca(b: Enemy) -> Vector2:
	if not is_instance_valid(comida):
		return Vector2.INF
	var volta := Vector2(float(cfg.footprint.x) + 15.0, float(cfg.footprint.x) + 4.0)
	var p := comida.global_position + b.posto * volta
	var come := float(cfg.caca.come)
	if _t > come - 0.6:                  # toma fôlego em volta do que caiu
		b._faz = "vigia"
		return Vector2.INF
	if b.global_position.distance_to(p) > 7.0 and pisa(b, p) and _t > come * 0.45 and not b._chegou:
		b._faz = ""
		var a := rotate_toward(((b.global_position - comida.global_position) / volta).angle(), b.posto.angle(), 0.8)
		return comida.global_position + Vector2.from_angle(a) * volta      # dá a volta, sem pisar no corpo
	b._chegou = true
	b.direction = b.global_position.direction_to(comida.global_position)
	b._faz = "come"
	return Vector2.INF
