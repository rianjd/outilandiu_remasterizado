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
