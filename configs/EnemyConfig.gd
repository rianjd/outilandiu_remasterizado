extends RefCounted
class_name EnemyConfig
# As criaturas do mundo, monstros e animais. Tudo está em data/world/criaturas.json.

const DADOS := "res://data/world/criaturas.json"
const CENA := "res://scenes/enemies/Criatura.tscn"      # quem não tem cena própria

static var _d := {}
static var ENEMIES := _criaturas()       # tipo -> números

# Força do golpe comum de quem bate (px num corpo de peso 1)
static func forca(de: Node) -> float:
	return de.forca() if de is Enemy else float(dados().combate.tranco.golpe)

# ─── Nível (criaturas.json: combate.nivel) ───────────────────────────────────
# Cada um tem o seu (`nivel`), nunca o do jogador

static var _sorteio := RandomNumberGenerator.new()   # à parte: o nível não mexe no resto do acaso

static func regra_nivel() -> Dictionary:
	return dados().combate.nivel

static var _centros := PackedVector2Array()   # cidades onde se nasce (nascimentos.json) e as "mansos" do dado (a capital, onde os começos se juntam)
static var _estrada := PackedVector2Array()   # pontos das estradas principais

static func _marcos() -> void:
	var m := GameData.world_manifest()
	var vilas := {}
	for modo in VillageConfig.modos().values():
		for l in modo.get("nascimentos", []):
			vilas[l.lugar] = true
	for v in regra_nivel().lugar.get("mansos", []):
		vilas[v] = true
	for v in vilas:
		if m.get("villages", {}).has(v):
			var c: Array = m.villages[v].center
			_centros.append(Vector2(c[0], c[1]))
	for r in m.get("roads", []):
		if r.get("main", false):
			for i in range(0, r.pts.size(), 8):
				_estrada.append(Vector2(r.pts[i][0], r.pts[i][1]))

# O quanto o lugar é ermo: px até onde se nasce; a estrada entre cidades segura um pouco
static func ermo(p: Vector2) -> float:
	if _centros.is_empty():
		_marcos()
	var d := INF
	for c in _centros:
		d = minf(d, p.distance_to(c))
	var folga := float(regra_nivel().lugar.estrada)
	if d > folga:
		var e := INF
		for q in _estrada:
			e = minf(e, p.distance_squared_to(q))
		d = minf(d, sqrt(e) + folga)
	return d if d < INF else 0.0

# {de, ate, peso} do lugar: entre um marco de distância e o outro, muda aos poucos
static func lugar_em(p: Vector2) -> Dictionary:
	var f: Array = regra_nivel().lugar.faixas
	var d := ermo(p)
	var a: Dictionary = f[0]
	var b: Dictionary = f[0]
	for m in f:
		a = b
		b = m
		if d <= float(m.dist):
			break
	var t := clampf(inverse_lerp(float(a.dist), float(b.dist), d), 0.0, 1.0) if b.dist > a.dist else 1.0
	return {"de": roundi(lerpf(a.niveis[0], b.niveis[0], t)), "ate": roundi(lerpf(a.niveis[1], b.niveis[1], t)),
		"peso": lerpf(a.peso, b.peso, t)}

# [de, até] dos níveis deste lugar
static func faixa_em(p: Vector2) -> Array:
	var l := lugar_em(p)
	return [l.de, l.ate]

# O nível de quem nasce aqui, com peso nos baixos. `sorte` 0.5 = o típico do lugar
static func nivel_em(p: Vector2, sorte := -1.0) -> int:
	var l := lugar_em(p)
	var r := _sorteio.randf() if sorte < 0.0 else sorte
	return mini(int(l.de) + int(pow(r, float(l.peso)) * (int(l.ate) - int(l.de) + 1)), int(l.ate))

# ─── Experiência (criaturas.json: combate.experiencia) ───────────────────────

# O que vale um bicho de `base` xp: cresce com o nível dele; muito abaixo de quem matou, quase nada
static func xp_de(base: float, nivel: int, quem: int) -> int:
	var r: Dictionary = dados().combate.experiencia
	var d := nivel - quem
	var fator := minf(float(r.teto), 1.0 + d * float(r.acima)) if d > 0 else maxf(float(r.minimo), 1.0 + d * float(r.abaixo))
	return maxi(1, roundi(base * (1.0 + float(r.cresce) * (nivel - 1)) * fator))

# Lutas do mesmo nível para sair dele
static func lutas_no_nivel(nivel: int) -> float:
	var t: Array = dados().combate.experiencia.lutas
	for i in range(1, t.size()):
		if nivel <= t[i][0]:
			return lerpf(t[i - 1][1], t[i][1], clampf(inverse_lerp(t[i - 1][0], t[i][0], nivel), 0.0, 1.0))
	return t[-1][1]

static func xp_para_subir(nivel: int) -> int:
	var r: Dictionary = dados().combate.experiencia
	return roundi(float(r.ref) * (1.0 + float(r.cresce) * (nivel - 1)) * lutas_no_nivel(nivel))

# Companheiro de bando: perto do nível de quem puxa
static func nivel_junto(base: int, p: Vector2) -> int:
	var f := faixa_em(p)
	var d := int(regra_nivel().lugar.bando)
	return clampi(base + _sorteio.randi_range(-d, d), int(f[0]), int(f[1]))

# Gente: o guarda aguenta o mais forte do lugar; morador comum tem o dele
static func nivel_morador(oficio: String, p: Vector2) -> int:
	return maxi(int(faixa_em(p)[1]), int(regra_nivel().lugar.guarda)) if oficio == "guard" else int(regra_nivel().morador)

# Quanto a diferença de nível pesa no golpe de `de` em `para`. Sem nível de um lado, nada
static func fator_nivel(de: Variant, para: Variant) -> float:
	if not is_instance_valid(de) or not is_instance_valid(para) or de.get("nivel") == null or para.get("nivel") == null:
		return 1.0
	return pow(float(regra_nivel().fator), int(de.nivel) - int(para.nivel))

# Só o jogador: um golpe só nunca o mata com a vida cheia (bicho e gente não têm teto).
# Dano sem autor (queda, debug) também não
static func teto(dano: float, vida: float, cheia: float, de: Variant) -> float:
	if not is_instance_valid(de) or vida < cheia - 0.01:
		return dano
	return minf(dano, cheia * float(regra_nivel().teto))

static func dados() -> Dictionary:
	if _d.is_empty():
		_d = JSON.parse_string(FileAccess.get_file_as_string(DADOS))
	return _d

# vila -> os pastos dela: [{tipo, n, em, raio, abrigo, dono}]
static var _fazendas := {}
static func fazendas() -> Dictionary:
	if _fazendas.is_empty():
		_fazendas = JSON.parse_string(FileAccess.get_file_as_string("res://data/world/fazendas.json")).vilas
	return _fazendas

static func _criaturas() -> Dictionary:
	var out := {}
	var todas: Dictionary = dados().criaturas
	for t in todas:
		var c: Dictionary = todas.get(todas[t].get("base", ""), {}).merged(todas[t], true)
		c.footprint = Vector2(c.footprint[0], c.footprint[1])
		out[t] = c
	return out

# O ataque ("dano") ou a vida ("vida") do jogador de referência neste nível
static func referencia(chave: String, nivel: int) -> float:
	var r: Dictionary = dados().combate.referencia
	var n: Array = r.nivel
	for i in range(1, n.size()):
		if nivel <= n[i]:
			return lerpf(r[chave][i - 1], r[chave][i], clampf(inverse_lerp(n[i - 1], n[i], nivel), 0.0, 1.0))
	return r[chave][-1]

static func for_type(enemy_type: String) -> Dictionary:
	return ENEMIES.get(enemy_type, {})

static func display_name(enemy_type: String) -> String:
	return str(for_type(enemy_type).get("nome", enemy_type))

static func animal(enemy_type: String) -> bool:
	return for_type(enemy_type).get("animal", false)

# Tipo desconhecido (missão antiga) vira ogro
static func nova(enemy_type: String) -> Enemy:
	var t := enemy_type if ENEMIES.has(enemy_type) else "ogre"
	var e: Enemy = (load(ENEMIES[t].get("cena", CENA)) as PackedScene).instantiate()
	e.enemy_type = t
	return e

# O que pode nascer neste bioma a esta hora. `fundo` = tiles até a água (linhas com `agua` só
# nascem perto dela); `p` = o ponto do mundo, para as linhas dos lugares (mina, ruína)
static func do_bioma(bioma: String, hora: float, animais: bool, fundo := INF, p := Vector2.INF) -> Array:
	var linhas: Array = dados().biomas.get(bioma, [])
	if linhas.is_empty():                # fora dos biomas de caça, lugar nenhum vale
		return []
	return (linhas + dos_lugares(p)).filter(func(l):
		var h: Array = l.get("hora", [0, 24])
		var agora: bool = hora >= h[0] and hora < h[1] if h[0] < h[1] else hora >= h[0] or hora < h[1]
		return agora and animal(l.tipo) == animais and fundo <= float(l.get("agua", INF)))

# As linhas a mais dos lugares que alcançam este ponto
static func dos_lugares(p: Vector2) -> Array:
	var out := []
	var lugares: Dictionary = dados().lugares
	for q in GameData.world_manifest().get("points", []):
		var l: Dictionary = lugares.get(q.kind, {})
		if not l.is_empty() and p.distance_to(Vector2(q.x, q.y)) < float(l.raio):
			out.append_array(l.linhas)
	return out

# Uma linha da lista, pelo peso ({} = lista vazia)
static func sorteia(linhas: Array) -> Dictionary:
	var falta: float = randf() * linhas.reduce(func(s, l): return s + float(l.peso), 0.0)
	for l in linhas:
		falta -= float(l.peso)
		if falta <= 0.0:
			return l
	return {} if linhas.is_empty() else linhas[-1]

# Povo que não gosta de ver animal caçado neste lugar ("" = ninguém liga)
static func terra_de_caca(p: Vector2) -> String:
	var vilas: Dictionary = GameData.world_manifest().get("villages", {})
	for t in dados().caca.terras:
		if vilas.has(t.vila) and p.distance_to(Vector2(vilas[t.vila].center[0], vilas[t.vila].center[1])) < float(t.raio):
			return str(t.povo)
	return ""
