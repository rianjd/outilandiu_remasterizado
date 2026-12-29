extends RefCounted
# Colisão e ordem de desenho de cada peça, medidas do DESENHO e comparadas com o
# que o jogo faz (física de verdade, y-sort de verdade). Quem usa:
# tests/colisoes.gd (todas as peças do mundo) e tests/smoke.gd (as de perto).
#
# Contato: em cada faixa de PASSO px a peça toca o chão no último pixel cheio
# (sombra não conta). Muito acima da faixa mais baixa é beiral, copa ou placa:
# dá para passar embaixo. A mesma medida de tools/world/pegada.py, refeita aqui
# de propósito: um lado confere o outro.
#
# Erros (cada um com um ponto do mundo):
#   atravessa  o corpo do jogador cabe em cima do que está desenhado
#   parede     o jogador para longe do desenho
#   coberto    está na frente da peça e a peça o cobre
#   por_cima   está atrás da peça e aparece por cima
#   chao       pisa numa peça de chão e ela o cobre
#   caminho    a grade dos NPCs passa por dentro da peça
#   preso      encostou e não sai mais para lado nenhum
#   some       (só com SOME=1; ruínas e muralha ainda falham) está na frente do pé, da soleira ou da saia da peça e ela cobre os pés dele

const PASSO := 4
const CHEIO := 200
const RASO := 8            # sobra menos que isto acima do pé: é chão, pisa-se em cima
const NO_AR := 32
const GENTE := 30.0        # vão mais baixo que uma pessoa, dentro do pé declarado, barra
const PORTA := 14.0        # meia largura do vão da porta
const FINO := 6.0          # profundidade mínima
const GRADE := 4           # px entre os pontos testados
const LONGE := 6.0         # folga até o desenho antes de virar parede invisível
const CORPO := Vector2(12, 6)
const SOLEIRA := 16.0       # do pé da parte para cima: é soleira ou pé; acima, arco e beiral, que podem cobrir
const PES := Vector2i(12, 8)  # caixa dos pés do jogador no desenho
const MINIMO := 2          # pontos com o mesmo erro para valer
const ERROS := ["atravessa", "parede", "coberto", "por_cima", "chao", "caminho", "preso", "some"]
# faixa: [x, largura, topo do contato, fundo do contato, y-sort, topo do desenho, chão?]
enum { X, W, TOPO, FUNDO, LINHA, ALTO, CHAO }

static var _imgs := {}
static var _cortes := {}

static func _img(path: String) -> Image:
	if not _imgs.has(path):
		var im: Image = (load(path) as Texture2D).get_image()
		if im.is_compressed():
			im.decompress()
		im.convert(Image.FORMAT_RGBA8)
		_imgs[path] = im
	return _imgs[path]

# [x, largura, fundo, altura cheia] de cada faixa, a partir do canto do recorte
static func contorno(path: String, rect: Array) -> Array:
	var key := "%s%s" % [path, rect]
	if _cortes.has(key):
		return _cortes[key]
	var im := _img(path)
	var bytes := im.get_data()
	var iw := im.get_width()
	var x0 := int(rect[0])
	var y0 := int(rect[1])
	var h := int(rect[3])
	var out := []
	for x in range(0, int(rect[2]), PASSO):
		var n := mini(PASSO, int(rect[2]) - x)
		var achou := [-1, -1]            # último e primeiro pixel cheio da faixa
		for lado in 2:
			for i in h:
				var y := h - 1 - i if lado == 0 else i
				var c := 0
				for k in n:
					c += int(bytes[((y0 + y) * iw + x0 + x + k) * 4 + 3] >= CHEIO)
				if c * 2 >= n:
					achou[lado] = y
					break
			if achou[0] < 0:
				break
		var lo: int = achou[0]
		var hi: int = achou[1]
		if lo >= 0:
			out.append([x, n, lo + 1, lo - hi + 1])
	_cortes[key] = out
	return out

# As faixas de uma peça do mundo, em px do mundo; [] = mato (atravessa de propósito)
static func faixas(no: Node2D) -> Array:
	var out := []
	var o := no.global_position
	if no is ChoppableTree:
		var v: Dictionary = ChoppableTree._variants[no.variant]
		return _faixas(contorno(ChoppableTree.SHEET, v.rect), o - Vector2(v.base[0], v.base[1]), v.get("foot", [12, 6]), float(v.base[0]), o.y, 8.0, 0.0)
	var m := PackSprite._meta(no.sheet_id)
	var v: Dictionary = m.variants[no.variant]
	if v.has("parts"):
		for p in v.parts:
			if float(p.sort[1]) < -4000.0:
				continue                 # chão da obra
			var c0 := o + Vector2(p.origin[0], p.origin[1])
			for c in contorno(m.sheet, p.rect):
				var b: float = c0.y + c[2]
				if c[3] >= 12 and not _vao(Vector2(c0.x + c[0], b - 4.0)) and b - o.y - float(p.sort[1]) <= 16.0 and b - o.y - float(p.sort[1]) >= -16.0:
					out.append([c0.x + c[0], c[1], b - 9.0, b, o.y + float(p.sort[1]), b - c[3], false])
		return _em_pe(out, v.pegada, o) if v.has("pegada") else out
	var foot: Array = v.foot
	if float(foot[0]) == 0.0:
		return []
	var canto: Vector2 = o - Vector2(float(v.base[0]), float(v.base[1]) + no.up)
	var linha: float = no.sprite.get_parent().global_position.y if no.sprite else o.y
	out = _faixas(contorno(m.sheet, v.rect), canto, foot, float(v.base[0]), linha, NO_AR, GENTE, _porta(no.sheet_id, v))
	if float(v.rect[3]) < GENTE and float(v.rect[3]) - float(foot[1]) < RASO:
		for f in out:
			f[CHAO] = true
	return out

# Pé da porta de uma casa, no recorte: o degrau dela é chão
static func _porta(folha: String, v: Dictionary) -> Vector2:
	return Vector2(float(v.base[0]) + float(v.door[0]), v.base[1]) if folha.begins_with("houses") and v.has("door") else Vector2.INF

static func _faixas(cs: Array, canto: Vector2, foot: Array, meio: float, linha: float, no_ar: float, vao: float, porta := Vector2.INF) -> Array:
	var prof := float(foot[1])
	var baixo := -INF
	for c in cs:
		baixo = maxf(baixo, c[2])
	var out := []
	for c in cs:
		var b: float = c[2]
		if baixo - b > minf(maxf(prof, 8.0), no_ar):
			if absf(c[0] + c[1] / 2.0 - meio) > float(foot[0]) / 2.0 or baixo - b > vao:
				continue
			b = baixo
		if absf(c[0] + c[1] / 2.0 - porta.x) < PORTA:
			b = minf(b, porta.y)
		out.append([canto.x + c[0], c[1], canto.y + minf(maxf(2.0 * baixo - prof - b, c[2] - c[3]), b - FINO), canto.y + b, linha, canto.y + c[2] - c[3], false])
	return out

# Embaixo do arco de um portão ou torre da muralha (o gerador diz onde)
static func _vao(p: Vector2) -> bool:
	return GameData.world_manifest().passagens.any(func(r): return Rect2(r[0], r[1], r[2], r[3]).has_point(p))

# Ruína e ponto de interesse têm duna, lavoura e tufo de passar por cima: o desenho não
# diz o que está de pé, a planta diz ("pegada"). A ordem vem da parte que acaba ali.
static func _em_pe(partes: Array, pegada: Array, o: Vector2) -> Array:
	var out := []
	for r in pegada:
		for x in range(int(r[0]), int(r[0] + r[2]), PASSO):
			var fundo: float = o.y + r[1] + r[3]
			var f := [o.x + x, PASSO, o.y + r[1], fundo, -INF, o.y + r[1], false]
			for p in partes:
				if p[X] < f[X] + PASSO and p[X] + p[W] > f[X] and absf(p[FUNDO] - fundo) <= 6.0:
					f[LINHA] = maxf(f[LINHA], p[LINHA])
					f[ALTO] = minf(f[ALTO], p[ALTO])
			if f[LINHA] == -INF:
				f[LINHA] = fundo         # outra parte passa na frente: a ordem é a dela
			out.append(f)
	return out

# Peças do mundo carregadas perto de r
static func perto(world: Node2D, r: Rect2) -> Array:
	return world.work_spots.get_children().filter(func(n):
		return (n is PackSprite or n is ChoppableTree and n.is_standing()) and not n.is_queued_for_deletion() \
			and (r if n is ChoppableTree or not PackSprite._meta(n.sheet_id).variants[n.variant].has("parts") else r.grow(1000.0)).has_point(n.global_position))

# A peça `id` com a base em p; null = não está no mundo
static func peca_em(world: Node2D, p: Vector2, id: String) -> Node2D:
	for n in perto(world, Rect2(p, Vector2.ZERO).grow(1.0)):
		if n.variant == id and n.global_position.distance_to(p) < 1.5:
			return n
	return null

# Confere uma peça no mundo carregado: {erro: [ponto, quantos]}; em `pontos`, todos eles
static func confere(world: Node2D, no: Node2D, pontos := []) -> Dictionary:
	var minhas := faixas(no)
	if minhas.is_empty():
		return {}
	var a := Vector2(INF, INF)
	var z := -a
	for f in minhas:
		a = Vector2(minf(a.x, f[X]), minf(a.y, f[TOPO]))
		z = Vector2(maxf(z.x, f[X] + f[W]), maxf(z.y, f[FUNDO]))
	var r := Rect2(a, z - a).grow(28.0)
	r.position = (r.position / GRADE).floor() * GRADE
	# de todas as peças em volta, por coluna da grade: quem barra pode ser a vizinha
	var colunas := {}
	for n in perto(world, r.grow(600.0)):
		for f in faixas(n):
			if f[X] > r.end.x + 8 or f[X] + f[W] < r.position.x - 8 or f[FUNDO] < r.position.y - 8 or f[ALTO] > r.end.y + 8:
				continue
			for k in range(floori((f[X] - 12.0) / GRADE), ceili((f[X] + f[W] + 12.0) / GRADE) + 1):
				if not colunas.has(k):
					colunas[k] = []
				colunas[k].append([f, n == no])
	var space: PhysicsDirectSpaceState2D = world.get_world_2d().direct_space_state
	var q := PhysicsShapeQueryParameters2D.new()
	var forma := RectangleShape2D.new()
	forma.size = CORPO - Vector2(0.4, 0.4)      # encostar não é entrar
	q.shape = forma
	q.collision_mask = 1
	var gw := int(r.size.x / GRADE) + 1
	var gh := int(r.size.y / GRADE) + 1
	var livre := PackedByteArray()
	livre.resize(gw * gh)
	for j in gh:
		for i in gw:
			livre[j * gw + i] = int(not _barra(space, q, r.position + Vector2(i, j) * GRADE))
	# só conta ordem onde se chega andando, vindo de fora
	var fila := []
	for i in gw * gh:
		var x := i % gw
		if livre[i] and (x == 0 or x == gw - 1 or i < gw or i >= gw * (gh - 1)):
			livre[i] = 2
			fila.append(i)
	while not fila.is_empty():
		var i: int = fila.pop_back()
		for d in [1, -1, gw, -gw]:
			var k: int = i + d
			if k >= 0 and k < livre.size() and livre[k] == 1 and (absi(d) > 1 or k / gw == i / gw):
				livre[k] = 2
				fila.append(k)
	var erros := {}
	var desenho := desenhos(no)
	for j in gh:
		for i in gw:
			var p := r.position + Vector2(i, j) * GRADE
			var viz: Array = colunas.get(floori(p.x / GRADE), [])
			if livre[j * gw + i] == 0:
				if not _toca(viz, p) and _de_peca(world, p):
					_anota(erros, "parede", p)
					pontos.append(p)
			elif livre[j * gw + i] == 2:
				if _olha(erros, viz, p):
					pontos.append(p)
				if OS.get_environment("SOME") != "" and some(space, desenho, p):
					_anota(erros, "some", p)
					pontos.append(p)
	# NPC anda pela grade de tiles, sem física: tile livre em que o corpo não cabe = passa por dentro
	for ty in range(floori(a.y / 16.0) - 1, floori(z.y / 16.0) + 2):
		for tx in range(floori(a.x / 16.0) - 1, floori(z.x / 16.0) + 2):
			var p := Vector2(tx, ty) * 16.0 + Vector2(8, 8)
			if world.streamer.is_walkable(p) and not world.nav._dyn.get(world.streamer.chunk_of(p), {}).has(Vector2i(tx, ty)) and _barra(space, q, p):
				_anota(erros, "caminho", p)
				_anota(erros, "caminho", p)
	for e in erros.keys():
		if erros[e][1] < MINIMO:
			erros.erase(e)
	return erros

# Os desenhos de um nó, para `some`: [imagem, canto no mundo, linha do y-sort]
static func desenhos(no: Node) -> Array:
	var out := []
	for s: Sprite2D in no.find_children("*", "Sprite2D", true, false):
		if s.texture == null or not s.is_visible_in_tree() or s.scale != Vector2.ONE:
			continue
		var key := "t%d" % s.texture.get_instance_id()
		if not _imgs.has(key):
			var im := s.texture.get_image()
			if im.is_compressed():
				im.decompress()
			_imgs[key] = im
		out.append([_imgs[key], s.global_position + s.offset, (s.get_parent() as Node2D).global_position.y if s.position == Vector2.ZERO else s.global_position.y])
	return out

# Pés em p cobertos por pé, soleira ou saia que passa na frente dele sem nada sólido entre os dois
static func some(space: PhysicsDirectSpaceState2D, desenho: Array, p: Vector2) -> bool:
	var cobre := {}
	var canto := Vector2i(p.round()) - Vector2i(PES.x / 2, PES.y - 1)
	for d in desenho:
		var im: Image = d[0]
		var o := Vector2i((d[1] as Vector2).round())
		var linha: float = d[2]
		if linha <= p.y:
			continue
		var r := Rect2i(canto, PES).intersection(Rect2i(o, im.get_size()))
		for x in range(r.position.x, r.end.x):
			var livre := -1                       # -1: ainda não se olhou a coluna
			for y in range(maxi(r.position.y, int(linha - SOLEIRA)), r.end.y):
				if im.get_pixel(x - o.x, y - o.y).a8 < CHEIO:
					continue
				if livre < 0:
					livre = int(not _solido_entre(space, x + 0.5, p.y, linha))
				if livre == 1:
					cobre[Vector2i(x, y)] = true
	return cobre.size() * 5 >= PES.x * PES.y * 2

static func _solido_entre(space: PhysicsDirectSpaceState2D, x: float, de: float, ate: float) -> bool:
	var q := PhysicsPointQueryParameters2D.new()
	q.collision_mask = 1
	for y in range(int(de), int(ate) + 1, 3):
		q.position = Vector2(x, y)
		if space.intersect_point(q, 4).any(func(h): return h.collider.has_meta("chunk_collision")):
			return true
	return false

static func _anota(erros: Dictionary, e: String, p: Vector2) -> void:
	erros[e] = [erros[e][0] if erros.has(e) else p, (erros[e][1] if erros.has(e) else 0) + 1]

# Corpo do jogador com os pés em p encosta em algo do mapa (gente não conta)
static func _barra(space: PhysicsDirectSpaceState2D, q: PhysicsShapeQueryParameters2D, p: Vector2) -> bool:
	q.transform = Transform2D(0.0, p + Vector2(0, -CORPO.y / 2.0))
	return space.intersect_shape(q, 6).any(func(h): return h.collider.has_meta("chunk_collision") or h.collider.get_parent() is ChoppableTree)

# algum desenho (do contato para cima, onde ele esconde os pés) a menos de LONGE px do corpo
static func _toca(viz: Array, p: Vector2) -> bool:
	for v in viz:
		var f: Array = v[0]
		if not f[CHAO] and absf(f[X] + f[W] / 2.0 - p.x) <= (CORPO.x + f[W]) / 2.0 + LONGE and p.y - CORPO.y <= f[FUNDO] + LONGE and p.y >= minf(f[ALTO], f[TOPO]) - LONGE:
			return true
	return false

# montanha, lava e água não são peça; a mina tem a silhueta dela (mina.json)
static func _de_peca(world: Node2D, p: Vector2) -> bool:
	var mina := MineSite.meta()
	if Rect2(mina.origin[0], mina.origin[1], mina.size[0], mina.size[1]).has_point(p):
		return false
	for d in [Vector2(-8, -8), Vector2(8, -8), Vector2(-8, 2), Vector2(8, 2)]:
		if world.streamer.biome_at(p + d) in ["peak", "lava"]:
			return false
	return true

static func _olha(erros: Dictionary, viz: Array, p: Vector2) -> bool:
	var dentro := 0.0
	var ordem := {}
	for v in viz:
		var f: Array = v[0]
		var ox := minf(p.x + 6.0, f[X] + f[W]) - maxf(p.x - 6.0, f[X])
		if ox <= 0.0:
			continue
		if f[CHAO]:
			if v[1] and p.y <= f[FUNDO] and p.y >= f[ALTO] and p.y < f[LINHA]:
				ordem["chao"] = true
			continue
		dentro += ox * maxf(0.0, minf(p.y, f[FUNDO]) - maxf(p.y - 6.0, f[TOPO]))
		if v[1] and ox >= 2.0:
			if p.y >= f[FUNDO] + 3.0 and p.y <= f[LINHA]:
				ordem["coberto"] = true
			elif p.y <= f[TOPO] and p.y > f[ALTO] and p.y >= f[LINHA] + 2.0:
				ordem["por_cima"] = true
	if dentro >= CORPO.x * CORPO.y * 0.5:
		ordem["atravessa"] = true
	for e in ordem:
		_anota(erros, e, p)
	return not ordem.is_empty()

# Anda de verdade contra a peça, dos 4 lados e das 4 quinas, escorregando nela.
# Devolve o ponto onde ficou preso, ou INF.
static func anda(player: CharacterBody2D, no: Node2D) -> Vector2:
	var fs := faixas(no)
	if fs.is_empty():
		return Vector2.INF
	var r := Rect2(fs[0][X], fs[0][TOPO], 0, 0)
	for f in fs:
		r = r.expand(Vector2(f[X], f[TOPO])).expand(Vector2(f[X] + f[W], f[FUNDO]))
	for i in 8:
		var d := Vector2.from_angle(i * PI / 4.0)
		var de := r.get_center() + d * (r.size / 2.0 + Vector2(24, 24)) / maxf(absf(d.x), absf(d.y))
		player.global_position = de
		if player.test_move(player.global_transform, Vector2.ZERO):
			continue                     # a vizinha ocupa o ponto de partida
		for passo in int(r.size.length() / 3.0) + 20:
			var c := player.move_and_collide(-d * 3.0)
			if c:
				player.move_and_collide(c.get_remainder().slide(c.get_normal()))
		var sai := false
		for k in 8:
			sai = sai or not player.test_move(player.global_transform, Vector2.from_angle(k * PI / 4.0))
		if not sai:
			return player.global_position
	return Vector2.INF

# ─── Rápido, sem andar: folhas x pegadas x mundo gravado (smoke) ─────────────

# Cada peça de images/pack contra pegadas.json: contato do desenho sem retângulo (ou o
# contrário) = folha mudou e tools/world/pegada.py não rodou, ou foot/base errados
static func folhas() -> Array:
	var out := []
	for f in DirAccess.get_files_at("res://images/pack"):
		var folha := f.get_basename()
		if f.get_extension() != "json" or not (load("res://images/pack/" + f) as JSON).data.has("variants"):
			continue
		var arvore := folha == "trees"
		var m := {"variants": ChoppableTree._variants, "sheet": ChoppableTree.SHEET} if arvore else PackSprite._meta(folha)
		for id in m.variants:
			var v: Dictionary = m.variants[id]
			if v.has("parts") or not arvore and not v.has("foot"):      # muro: por fatia; móvel: colisão da própria sala
				continue
			var foot: Array = v.get("foot", [12, 6])
			var chao: bool = v.get("chao", false) or float(foot[0]) == 0.0 or float(v.rect[3]) < GENTE and float(v.rect[3]) - float(foot[1]) < RASO
			var r: Array = PackSprite.pegada(("tree" if arvore else folha) + ":" + id).get("r", [])
			var fs := [] if chao else _faixas(contorno(m.sheet, v.rect), -Vector2(v.base[0], v.base[1]), foot, float(v.base[0]), 0.0, 8.0 if arvore else float(NO_AR), 0.0 if arvore else GENTE, _porta(folha, v))
			var fora := fs.filter(func(q): return not r.any(func(k): return k[0] <= q[X] and k[0] + k[2] >= q[X] + q[W] and absf(k[1] + k[3] - q[FUNDO]) <= 3.0))
			if not fora.is_empty() or fs.is_empty() != r.is_empty():
				out.append("%s:%s" % [folha, id])
			elif not fs.is_empty():
				# base longe do desenho: a peça flutua ou afunda no lugar em que foi posta
				var baixo: float = fs.map(func(q): return q[FUNDO]).max()
				if baixo < -FINO or baixo > NO_AR:
					out.append("%s:%s base a %d px do pé" % [folha, id, baixo])
	return out

# O mundo gravado tem os retângulos da pegada de hoje? (senão: rodar gen_continent.py)
static func mundo_velho(data: WorldData, amostra: Dictionary) -> Array:
	var out := []
	var files := data.open_files()
	var px := data.chunk_px()
	var lidos := {}
	for peca: String in amostra:
		var r: Array = PackSprite.pegada(peca).get("r", [])
		if r.is_empty() or peca.begins_with("tree:"):
			continue
		var p := Vector2i(int(amostra[peca][0][0]) + int(r[0][0]), int(amostra[peca][0][1]) + int(r[0][1]))
		var c := Vector2i(floori(float(p.x) / px), floori(float(p.y) / px))
		if not lidos.has(c):
			lidos[c] = data.read_chunk(c, files).rects
		var b: PackedByteArray = lidos[c]
		var tem := false
		for i in range(0, b.size(), 8):
			tem = tem or b.decode_u16(i) == p.x - c.x * px and b.decode_u16(i + 2) == p.y - c.y * px
		if not tem:
			out.append(peca)
	return out
