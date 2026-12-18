extends RefCounted
class_name SpellConfig
# Feitiços (grimório). "Bola de fogo" é só um dos feitiços: cada elemento tem o
# seu básico e outros virão para aprender. Os elementos aqui são os da magia
# (raio, luz e sombra ainda não são elementos de personagem/vila).
#   kind: projectile = projétil do elemento (Fireball, arte spells/<art>)
#         cone       = sopro curto em leque que empurra
#         zap        = descarga elétrica instantânea até o alvo
#         beam       = feixe reto que atravessa tudo na linha
# Os efeitos de cone/zap/beam são desenhados em código (SpellFx), sempre em
# movimento; a arte final vem depois (refs do usuário).

const SPELLS := {
	"bola_fogo":    {"name": "Bola de fogo",    "element": "fogo",   "kind": "projectile", "art": "fogo",
		"color": Color("ff9f3c"), "speed": 200.0, "damage": 1.0},
	"bola_agua":    {"name": "Bola d'água",     "element": "agua",   "kind": "projectile", "art": "agua",
		"color": Color("5ab0f0"), "speed": 170.0, "damage": 0.9},
	"pedra":        {"name": "Pedrada",         "element": "terra",  "kind": "projectile", "art": "terra",
		"color": Color("ba924e"), "speed": 150.0, "damage": 1.3},
	"sopro":        {"name": "Sopro",           "element": "ar",     "kind": "cone",
		"color": Color("c4e8f0"), "damage": 0.7, "reach": Vector2(40.0, 80.0), "push": 90.0},
	"descarga":     {"name": "Descarga elétrica", "element": "raio", "kind": "zap",
		"color": Color("fff07a"), "damage": 1.1, "reach": Vector2(70.0, 170.0)},
	"feixe_luz":    {"name": "Feixe de luz",    "element": "luz",    "kind": "beam",
		"color": Color("fff4c8"), "damage": 0.9, "reach": Vector2(80.0, 190.0)},
	"feixe_sombra": {"name": "Feixe de sombra", "element": "sombra", "kind": "beam",
		"color": Color("8a5cc8"), "damage": 0.9, "reach": Vector2(80.0, 190.0)},
}

# O básico de cada elemento
const BASIC := {"fogo": "bola_fogo", "agua": "bola_agua", "terra": "pedra", "ar": "sopro",
	"raio": "descarga", "luz": "feixe_luz", "sombra": "feixe_sombra"}

const BUTTONS := 2          # botões de feitiço (X e C), cada um com um feitiço escolhido
const RUNE_SLOTS := 3

static func exists(id: String) -> bool:
	return SPELLS.has(id)

static func info(id: String) -> Dictionary:
	return SPELLS.get(id, SPELLS["bola_fogo"])

static func spell_name(id: String) -> String:
	return str(info(id).name) if exists(id) else "—"

static func basic_for(element: String) -> String:
	return BASIC.get(element, "")

# Saves antigos guardavam elementos ("fogo"); hoje são ids de feitiço
static func migrate(list: Array) -> Array:
	var out := []
	for s in list:
		var id := str(s)
		if not exists(id):
			id = basic_for(id)
		if id != "" and not out.has(id):
			out.append(id)
	return out
