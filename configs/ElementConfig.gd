extends RefCounted
class_name ElementConfig
# Elementos (por enquanto os quatro clássicos). O elemento vem da vila onde
# você nasceu; define a cor da magia e, nos seres místicos, a cor do corpo.

const DEFAULT := "fogo"

const INFO := {
	"fogo":  {"name": "Fogo",  "spell": "Bola de fogo",    "color": Color("ff9f3c"),
		"speed": 200.0, "damage": 1.0},
	"agua":  {"name": "Água",  "spell": "Bolha d'água",    "color": Color("5ab0f0"),
		"speed": 170.0, "damage": 0.9},
	"terra": {"name": "Terra", "spell": "Pedrada",         "color": Color("ba924e"),
		"speed": 150.0, "damage": 1.3},
	"ar":    {"name": "Ar",    "spell": "Lâmina de vento", "color": Color("c4e8f0"),
		"speed": 260.0, "damage": 0.8},
}

static func valid(element: String) -> String:
	return element if INFO.has(element) else DEFAULT

static func display_name(element: String) -> String:
	return INFO[valid(element)].name

static func spell_name(element: String) -> String:
	return INFO[valid(element)].spell

static func color(element: String) -> Color:
	return INFO[valid(element)].color

static func all() -> Array:
	return INFO.keys()
