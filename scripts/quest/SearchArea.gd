class_name SearchArea

# Área de busca de uma missão no mapa: uma mancha que contém o alvo sem dizer qual
# é. Em vila, junta o alvo e as casas mais perto (HOUSES ao todo); fora dela, um
# círculo deslocado do ponto. Sempre a mesma para o mesmo alvo.

const HOUSES := 3
const PAD := 48.0         # px do mundo em volta das portas
const MAX_SPREAD := 480.0 # casa mais longe que isso não entra na mancha
const OPEN_R := 200.0     # raio quando não há casas em volta

# doors: portas de todas as casas (vazio = alvo ao ar livre)
static func around(target: Vector2, doors: Array, open_r := OPEN_R) -> Dictionary:
	var near := doors.filter(func(d): return d.distance_to(target) <= MAX_SPREAD)
	near.sort_custom(func(a, b): return a.distance_squared_to(target) < b.distance_squared_to(target))
	near = near.slice(0, HOUSES)
	if near.size() < 2:
		var seed_v := hash(Vector2i(target))
		var off := Vector2.from_angle(float(seed_v % 628) / 100.0) * open_r * 0.45
		return {"world": target + off, "r": open_r}
	var mid := Vector2.ZERO
	for d in near:
		mid += d / near.size()
	var r := 0.0
	for d in near:
		r = maxf(r, mid.distance_to(d))
	return {"world": mid, "r": r + PAD}
