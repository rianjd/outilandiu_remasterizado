extends RefCounted
class_name CropConfig
# Culturas da plantação. Cada uma: semente (item que se planta), produto,
# horas de jogo até amadurecer, quanto rende e quantas sementes devolve.
# Arte: images/farm/<id>_<fase>.png (fases: sprout, young, ripe). Enquanto não
# existir, usa a arte do trigo com a cor "tint" (FarmPlot._refresh).

const CROPS := {
	"trigo":      {"name": "Trigo",         "seed": ItemConfig.ID.SEED_TRIGO,  "product": ItemConfig.ID.WHEAT,
		"hours": 40.0, "yield": [1, 3], "seeds_back": [1, 2], "tint": Color(1, 1, 1)},
	"nabo":       {"name": "Nabo",          "seed": ItemConfig.ID.SEED_NABO,   "product": ItemConfig.ID.NABO,
		"hours": 30.0, "yield": [1, 2], "seeds_back": [1, 2], "tint": Color(0.75, 1.0, 0.7)},
	"erva_luar":  {"name": "Erva-luar",     "seed": ItemConfig.ID.SEED_ERVA,   "product": ItemConfig.ID.ERVA_LUAR,
		"hours": 56.0, "yield": [1, 2], "seeds_back": [0, 1], "tint": Color(0.7, 0.85, 1.15)},
	"flor_brasa": {"name": "Flor-de-brasa", "seed": ItemConfig.ID.SEED_BRASA,  "product": ItemConfig.ID.FLOR_BRASA,
		"hours": 72.0, "yield": [1, 1], "seeds_back": [0, 1], "tint": Color(1.2, 0.7, 0.55)},
	"mandragora": {"name": "Mandrágora",    "seed": ItemConfig.ID.SEED_MANDRA, "product": ItemConfig.ID.MANDRAGORA,
		"hours": 96.0, "yield": [1, 1], "seeds_back": [0, 1], "tint": Color(0.8, 0.7, 1.0)},
}
const ORDER := ["trigo", "nabo", "erva_luar", "flor_brasa", "mandragora"]

static func of(id: String) -> Dictionary:
	return CROPS.get(id, CROPS["trigo"])

static func by_seed(item: int) -> String:
	for id in CROPS:
		if int(CROPS[id].seed) == item:
			return id
	return ""

# Sementes que o jogador tem, na ordem de ORDER
static func seeds_owned(player: Node) -> Array:
	var out: Array = []
	for id in ORDER:
		if player.item_count(int(CROPS[id].seed)) > 0:
			out.append(id)
	return out
