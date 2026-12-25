extends RefCounted
class_name VillageConfig
# Onde se nasce, em cada modo de jogo. Tudo vem de data/world/nascimentos.json: as
# chances do "???", quem é jogável no Arcade, e o nome e o elemento de cada lugar
# (quem nasce lá herda esse elemento).

const FILE := "res://data/world/nascimentos.json"
const MODO_PADRAO := "misterio"

static var _dados := {}

static func dados() -> Dictionary:
	if _dados.is_empty():
		_dados = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	return _dados

static func modos() -> Dictionary:
	return dados().modos

static func modo(id: String) -> Dictionary:
	return modos().get(id, modos()[MODO_PADRAO])

# O que acontece com quem morre neste modo: "renasce" ou "volta"
static func morte(id: String) -> String:
	return str(modo(id).get("morte", "volta"))

# Quem pode ser jogado no modo: a lista dele, ou quem está no sorteio
static func especies(id_modo: String) -> Array:
	var m := modo(id_modo)
	return m.get("especies", m.get("nascimentos", []).map(func(n): return n.especie))

static func lugares() -> Array:
	return dados().lugares.keys()

static func element_of(village: String) -> String:
	return ElementConfig.valid(str(dados().lugares.get(village, {}).get("elemento", "")))

static func display_name(village: String) -> String:
	return dados().lugares.get(village, {}).get("nome", village.capitalize())

static func nascimento(species: String, village: String) -> Dictionary:
	return {"species": species, "village": village, "element": element_of(village)}

# "???": ninguém escolhe onde reencarna; sorteia uma linha da tabela pelas chances
static func reincarnate(rng: RandomNumberGenerator = null) -> Dictionary:
	if rng == null:
		rng = RandomNumberGenerator.new()
		rng.randomize()
	var tabela: Array = modo(MODO_PADRAO).nascimentos
	var n: Dictionary = tabela[rng.rand_weighted(PackedFloat32Array(tabela.map(func(l): return l.chance)))]
	return nascimento(n.especie, n.lugar)
