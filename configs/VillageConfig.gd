extends RefCounted
class_name VillageConfig
# Onde se nasce, em cada modo de jogo. Tudo vem de data/world/nascimentos.json: as
# chances do "???", quem é jogável no Arcade, e o nome e o elemento de cada lugar
# (o povo de elemento livre herda o do lugar; ver "elementos" no arquivo).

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

# "livre", um elemento fixo do corpo, ou "" (povo sem elemento)
static func elemento_do_povo(species: String) -> String:
	for e in dados().elementos:
		if species in dados().elementos[e]:
			return e
	return ""

# O nome do elemento para mostrar; "" em quem não tem
static func elemento_nome(species: String, element: String) -> String:
	return "" if elemento_do_povo(species) == "" else ElementConfig.display_name(element)

# elemento: o escolhido, só vale para povo de elemento livre
static func nascimento(species: String, village: String, elemento := "") -> Dictionary:
	var e := elemento_do_povo(species)
	if e in ["livre", ""]:
		e = elemento if e == "livre" and elemento in ElementConfig.all() else element_of(village)
	return {"species": species, "village": village, "element": e}

# "???": ninguém escolhe onde reencarna; sorteia uma linha da tabela pelas chances
static func reincarnate(rng: RandomNumberGenerator = null) -> Dictionary:
	if rng == null:
		rng = RandomNumberGenerator.new()
		rng.randomize()
	var tabela: Array = modo(MODO_PADRAO).nascimentos
	var n: Dictionary = tabela[rng.rand_weighted(PackedFloat32Array(tabela.map(func(l): return l.chance)))]
	return nascimento(n.especie, n.lugar)
