extends RefCounted
class_name VillageConfig
# Vilas onde se pode nascer. Cada uma tem o seu elemento: quem nasce lá
# herda esse elemento. Nomes provisórios até a lore das vilas fechar.

const VILLAGES := {
	"brasa": {"name": "Vila Brasa", "element": "fogo"},
	"mare":  {"name": "Vila Maré",  "element": "agua"},
	"raiz":  {"name": "Vila Raiz",  "element": "terra"},
	"brisa": {"name": "Vila Brisa", "element": "ar"},
}

static func element_of(village: String) -> String:
	return VILLAGES.get(village, VILLAGES["brasa"]).element

static func display_name(village: String) -> String:
	return VILLAGES.get(village, {}).get("name", village.capitalize())

# Ninguém escolhe onde reencarna: sorteia espécie e vila
static func reincarnate(rng: RandomNumberGenerator = null) -> Dictionary:
	if rng == null:
		rng = RandomNumberGenerator.new()
		rng.randomize()
	var species: String = SpeciesConfig.PLAYABLE[rng.randi_range(0, SpeciesConfig.PLAYABLE.size() - 1)]
	var keys := VILLAGES.keys()
	var village: String = keys[rng.randi_range(0, keys.size() - 1)]
	return {"species": species, "village": village, "element": element_of(village)}
