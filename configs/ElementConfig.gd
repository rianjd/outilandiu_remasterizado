extends RefCounted
class_name ElementConfig
# Elementos que um personagem pode ter. Os quatro clássicos vêm da vila onde
# você nasceu ou são escolhidos; luz e natureza são só de quem nasce com elas (nascimentos.json); define a cor da magia e, nos seres místicos, a cor do corpo.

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
	"luz":   {"name": "Luz",   "spell": "Feixe de luz",    "color": Color("fff4c8"),
		"speed": 200.0, "damage": 0.9, "exclusivo": true},
	"natureza": {"name": "Natureza", "spell": "", "color": Color("7fb04a"),
		"speed": 170.0, "damage": 0.9, "exclusivo": true},      # ainda sem feitiço básico (TAREFA_MAGIAS)
}

static func valid(element: String) -> String:
	return element if INFO.has(element) else DEFAULT

static func display_name(element: String) -> String:
	return INFO[valid(element)].name

static func spell_name(element: String) -> String:
	return INFO[valid(element)].spell

static func color(element: String) -> Color:
	return INFO[valid(element)].color

# Os que qualquer povo de elemento livre pode ter
static func all() -> Array:
	return INFO.keys().filter(func(e): return not INFO[e].get("exclusivo", false))
