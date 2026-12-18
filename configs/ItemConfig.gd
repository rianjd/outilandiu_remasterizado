extends RefCounted
class_name ItemConfig

enum ID {
	WOOD    = 1,
	LEATHER = 4,
	WHEAT   = 5,
	BONE    = 6,     # cai dos esqueletos
	GOBLIN_EAR = 7,  # cai dos goblins
	HEALTH_POTION = 15,
	# Ingredientes (missões e coleta na mata)
	ERVA_LUAR     = 30,
	COGUMELO_AZUL = 31,
	FLOR_BRASA    = 32,
	MAPA          = 40,    # abre o mapa (tecla M)
	# Plantação (CropConfig): sementes e colheitas
	SEED_TRIGO  = 50,
	SEED_NABO   = 51,
	SEED_ERVA   = 52,
	SEED_BRASA  = 53,
	SEED_MANDRA = 54,
	NABO        = 60,
	MANDRAGORA  = 61,
	# Equipamento: arte em images/sprites/equip/<art>_<espécie> (tools/sprites/chibi.py)
	IRON_SWORD   = 101,
	AXE          = 102,
	OAK_STAFF    = 103,
	EMBER_SWORD  = 106,
	IRON_DAGGER  = 107,
	VENOM_DAGGER = 108,
	SHORT_BOW    = 109,
	IRON_ARMOR   = 110,
	IRON_HELMET  = 111,
	IRON_SHIELD  = 112,
	ELVEN_BOW    = 113,
	CRYSTAL_STAFF = 114,
	LEATHER_VEST = 115,
	HORNED_HELMET = 116,
	KNIGHT_HELMET = 117,
	WIZARD_HAT   = 118,
	WOOD_SHIELD  = 119,
	TORCH        = 120,   # mão livre (espaço do escudo); ilumina
}

# Espaços de equipamento, na ordem da tela de equipamento.
# Só humano, anão e mago equipam (seres místicos não usam nada).
const SLOTS := ["weapon", "armor", "helmet", "shield"]
const SLOT_NAMES := {"weapon": "Arma", "armor": "Armadura", "helmet": "Capacete", "shield": "Escudo"}
# Ícones de itens comuns: images/items/icons/ (tools/ui/pack_icons.py) — 84 prontos para usar
const EQUIP_ICONS := "res://images/items/equip/"
const EQUIPPERS := ["dude", "anao", "mage"]

# Tipos de arma: cada um tem a sua animação de ataque no corpo
const WEAPON_KINDS := {
	"sword":  {"name": "Espada", "anim": "attack_sword"},
	"dagger": {"name": "Adaga",  "anim": "attack_dagger"},
	"bow":    {"name": "Arco",   "anim": "attack_bow"},
	"staff":  {"name": "Bastão", "anim": "attack_staff"},
}

const ITEMS: Dictionary = {
	ID.WOOD: {"name": "Madeira", "type": "Material", "icon": "res://images/items/icons/tora.png"},
	ID.LEATHER: {"name": "Couro", "type": "Material", "icon": "res://images/items/icons/couro.png"},
	ID.WHEAT: {"name": "Trigo", "type": "Material", "icon": "res://images/items/icons/trigo.png"},
	ID.BONE: {"name": "Osso", "type": "Material", "icon": "res://images/items/icons/osso.png"},
	ID.GOBLIN_EAR: {"name": "Bugiganga goblin", "type": "Material", "icon": "res://images/items/icons/trouxa.png"},
	ID.HEALTH_POTION: {"name": "Poção de Vida", "type": "Consumable", "icon": "res://images/gui/life_potion.png"},
	ID.ERVA_LUAR: {"name": "Erva-luar", "type": "Ingrediente", "icon": "res://images/items/icons/erva.png"},
	ID.COGUMELO_AZUL: {"name": "Cogumelo-azul", "type": "Ingrediente", "icon": "res://images/items/icons/cogumelo_azul.png"},
	ID.SEED_TRIGO: {"name": "Sementes de trigo", "type": "Semente", "icon": "res://images/items/icons/algibeira.png"},
	ID.SEED_NABO: {"name": "Sementes de nabo", "type": "Semente", "icon": "res://images/items/icons/algibeira.png"},
	ID.SEED_ERVA: {"name": "Sementes de erva-luar", "type": "Semente", "icon": "res://images/items/icons/algibeira.png"},
	ID.SEED_BRASA: {"name": "Sementes de flor-de-brasa", "type": "Semente", "icon": "res://images/items/icons/algibeira.png"},
	ID.SEED_MANDRA: {"name": "Semente de mandrágora", "type": "Semente", "icon": "res://images/items/icons/algibeira.png"},
	ID.NABO: {"name": "Nabo", "type": "Comida", "icon": "res://images/items/icons/nabo.png"},
	ID.MANDRAGORA: {"name": "Mandrágora", "type": "Ingrediente", "icon": "res://images/items/icons/mandragora.png"},
	ID.MAPA: {"name": "Mapa", "type": "Ferramenta", "icon": "res://images/items/icons/mapa.png"},
	ID.FLOR_BRASA: {"name": "Flor-de-brasa", "type": "Ingrediente", "icon": "res://images/items/quest/flor_brasa.png"},

	# armas
	ID.IRON_SWORD:    {"name": "Espada de ferro", "slot": "weapon", "kind": "sword", "art": "espada_ferro",
		"bonus": {"attack": 6.0}},
	ID.EMBER_SWORD:   {"name": "Espada de brasa", "slot": "weapon", "kind": "sword", "art": "espada_brasa",
		"bonus": {"attack": 8.0, "power": 2.0}},
	ID.AXE:           {"name": "Machado", "slot": "weapon", "kind": "sword", "art": "machado",
		"bonus": {"attack": 7.0}},
	ID.IRON_DAGGER:   {"name": "Adaga de ferro", "slot": "weapon", "kind": "dagger", "art": "adaga_ferro",
		"bonus": {"attack": 4.0}},
	ID.VENOM_DAGGER:  {"name": "Adaga venenosa", "slot": "weapon", "kind": "dagger", "art": "adaga_veneno",
		"bonus": {"attack": 6.0}},
	ID.SHORT_BOW:     {"name": "Arco curto", "slot": "weapon", "kind": "bow", "art": "arco_curto",
		"bonus": {"attack": 4.0}},
	ID.ELVEN_BOW:     {"name": "Arco élfico", "slot": "weapon", "kind": "bow", "art": "arco_elfico",
		"bonus": {"attack": 6.0}},
	ID.OAK_STAFF:     {"name": "Cajado de carvalho", "slot": "weapon", "kind": "staff", "art": "cajado_carvalho",
		"bonus": {"attack": 3.0, "power": 4.0}},
	ID.CRYSTAL_STAFF: {"name": "Cajado de cristal", "slot": "weapon", "kind": "staff", "art": "cajado_cristal",
		"bonus": {"attack": 4.0, "power": 7.0}},
	# armaduras
	ID.IRON_ARMOR:    {"name": "Armadura de ferro", "slot": "armor", "art": "armadura_ferro",
		"bonus": {"defense": 6.0}},
	ID.LEATHER_VEST:  {"name": "Gibão de couro", "slot": "armor", "art": "gibao_couro",
		"bonus": {"defense": 3.0}},
	# capacetes
	ID.IRON_HELMET:   {"name": "Elmo de ferro", "slot": "helmet", "art": "elmo_ferro",
		"bonus": {"defense": 3.0}},
	ID.HORNED_HELMET: {"name": "Elmo de chifres", "slot": "helmet", "art": "elmo_chifres",
		"bonus": {"defense": 3.0, "attack": 1.0}},
	ID.KNIGHT_HELMET: {"name": "Elmo de cavaleiro", "slot": "helmet", "art": "elmo_cavaleiro",
		"bonus": {"defense": 4.0}},
	ID.WIZARD_HAT:    {"name": "Chapéu de mago", "slot": "helmet", "art": "chapeu_mago", "keeps_hair": true,
		"species": ["dude", "mage"], "bonus": {"power": 3.0}},
	# escudos
	ID.WOOD_SHIELD:   {"name": "Escudo de madeira", "slot": "shield", "art": "escudo_madeira",
		"bonus": {"defense": 3.0}},
	ID.IRON_SHIELD:   {"name": "Escudo de ferro", "slot": "shield", "art": "escudo_ferro",
		"bonus": {"defense": 5.0}},
	# na mão: sem folha no corpo, o Player desenha a tocha animada do dungeontileset
	ID.TORCH:         {"name": "Tocha", "slot": "shield", "icon": "res://images/items/icons/tocha.png",
		"light": true, "held": true},
}

# Equipamento que pode cair de inimigos
const GEAR_DROPS := [ID.IRON_SWORD, ID.EMBER_SWORD, ID.AXE, ID.IRON_DAGGER, ID.VENOM_DAGGER,
	ID.SHORT_BOW, ID.ELVEN_BOW, ID.OAK_STAFF, ID.CRYSTAL_STAFF, ID.IRON_ARMOR, ID.LEATHER_VEST,
	ID.IRON_HELMET, ID.HORNED_HELMET, ID.KNIGHT_HELMET, ID.WIZARD_HAT, ID.WOOD_SHIELD, ID.IRON_SHIELD]
const FIST_ICON := EQUIP_ICONS + "punho.png"

static func item_name(id: int) -> String:
	return ITEMS.get(id, {}).get("name", "Desconhecido")

static func get_icon(id: int) -> String:
	var it: Dictionary = ITEMS.get(id, {})
	if it.has("art"):
		return EQUIP_ICONS + it.art + ".png"
	return it.get("icon", "")

static func slot_of(id: int) -> String:
	return ITEMS.get(id, {}).get("slot", "")

static func is_equipment(id: int) -> bool:
	return slot_of(id) != ""

static func art(id: int) -> String:
	return ITEMS.get(id, {}).get("art", "")

# Tipo da arma ("sword", "dagger", "bow", "staff") ou "" se não for arma
static func weapon_kind(id: int) -> String:
	return ITEMS.get(id, {}).get("kind", "")

static func hides_hair(id: int) -> bool:
	return slot_of(id) == "helmet" and not ITEMS.get(id, {}).get("keeps_hair", false)

# Item que ilumina em volta de quem carrega (ex.: tocha): "light": true
static func gives_light(id: int) -> bool:
	return bool(ITEMS.get(id, {}).get("light", false))

static func bonus(id: int) -> Dictionary:
	return ITEMS.get(id, {}).get("bonus", {})

# Carregado na mão (tocha): qualquer espécie usa, sem arte de corpo
static func is_held(id: int) -> bool:
	return bool(ITEMS.get(id, {}).get("held", false))

static func can_equip(id: int, species: String) -> bool:
	var it: Dictionary = ITEMS.get(id, {})
	if is_held(id):
		return true
	if not it.has("slot") or not SpeciesConfig.can_equip(species):
		return false
	return species in it.get("species", EQUIPPERS)

# Mãos: cada item ocupa mãos ("main" = a da arma, "off" = a outra). O espaço
# dá o padrão, arma de duas mãos ocupa as duas, e o item pode dizer as suas
# ("hands" no ITEMS sobrepõe o slot; a tocha usa o do escudo = mão "off"). Equipar algo guarda tudo
# que divide mão com ele.
const SLOT_HANDS := {"weapon": ["main"], "shield": ["off"]}
const TWO_HANDED := ["bow", "staff"]

static func hands_of(id: int) -> Array:
	if ITEMS.get(id, {}).has("hands"):
		return ITEMS[id].hands
	if weapon_kind(id) in TWO_HANDED:
		return ["main", "off"]
	return SLOT_HANDS.get(slot_of(id), [])

# Espaços que precisam ser esvaziados para equipar o item
static func conflict(id: int, equip: Dictionary) -> Array:
	var out := []
	var mine := hands_of(id)
	for slot in equip:
		var other := int(equip[slot])
		if slot == slot_of(id) or other == 0:
			continue
		for h in hands_of(other):
			if h in mine:
				out.append(slot)
				break
	return out

static func describe_bonus(id: int) -> String:
	var names := {"attack": "ataque", "defense": "defesa", "power": "magia"}
	var parts := []
	var b := bonus(id)
	for k in b:
		parts.append("+%d %s" % [int(b[k]), names.get(k, k)])
	var kind := weapon_kind(id)
	if kind != "":
		parts.push_front(WEAPON_KINDS[kind].name)
	return ", ".join(parts)
