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
	# Pesca (pescadores no rio)
	PEIXE        = 62,
	PEIXE_ASSADO = 63,
	CANECA       = 64,
	CANECA_AGUA  = 65,
	# Drops (data/world/drops.json): carne, o que sai do corpo, das árvores e das pedras
	CARNE = 70,
	CARNE_ASSADA = 71,
	AVE = 72,
	AVE_ASSADA = 73,
	OVO = 74,
	LEITE = 75,
	LA = 76,
	PENA = 77,
	CHIFRES = 78,
	GOSMA = 79,
	PEDRA = 80,
	MINERIO_FERRO = 81,
	CARVAO = 82,
	PINHA = 83,
	BOLOTA = 84,
	MACA = 85,
	GRAVETO = 86,
	RUBI = 87,
	# Partes marcadas pelo Fluxo: material para armas e armaduras (tarefa futura)
	ESPINHO = 150,
	VIDRO = 151,
	FOGO_FATUO = 152,
	BRASA_VIVA = 153,
	CRISTAL_URSO = 154,
	FIO_LUZ = 155,
	ASA_FUMACA = 156,
	RUNA_RUINA = 157,
	RAIZ_VIVA = 158,
	PLACA_BESOURO = 159,
	PRESA_VERME = 160,
	PENA_RAIO = 161,
	RUNA_TROLL = 162,
	VEU = 163,
	ISCA_LUZ = 164,
	# De missão: não se comem, não se vendem, nada os gasta
	ESCAMA_PRETA = 170,
	OVO_MORNO = 171,
	# Grimórios: um por elemento de magia (SpellConfig), equipado em GameData.player_grimoire
	GRIMORIO_FOGO   = 130,
	GRIMORIO_AGUA   = 131,
	GRIMORIO_TERRA  = 132,
	GRIMORIO_AR     = 133,
	GRIMORIO_SOMBRA = 134,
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
const CHAO := "res://images/world/chao/"      # peças soltas no chão (tools/world/objetos_chao.py)

# Tipos de arma: cada um tem a sua animação de ataque no corpo e, se o braço muda
# para segurar, a sua pose ("hold", ver hold_pose)
const WEAPON_KINDS := {
	"sword":  {"name": "Espada", "anim": "attack_sword"},
	"axe":    {"name": "Machado", "anim": "attack_sword"},
	"dagger": {"name": "Adaga",  "anim": "attack_dagger"},
	"bow":    {"name": "Arco",   "anim": "attack_bow"},
	"staff":  {"name": "Bastão", "anim": "attack_staff", "hold": "cajado"},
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
	ID.NABO: {"name": "Nabo", "type": "Comida", "icon": "res://images/items/icons/nabo.png", "fome": 12},
	ID.MANDRAGORA: {"name": "Mandrágora", "type": "Ingrediente", "icon": "res://images/items/icons/mandragora.png"},
	ID.MAPA: {"name": "Mapa", "type": "Ferramenta", "icon": "res://images/items/icons/mapa.png"},
	ID.FLOR_BRASA: {"name": "Flor-de-brasa", "type": "Ingrediente", "icon": "res://images/items/quest/flor_brasa.png"},
	ID.PEIXE: {"name": "Peixe", "type": "Comida", "icon": "res://images/items/icons/peixe.png", "fome": 8, "assado": ID.PEIXE_ASSADO},
	ID.PEIXE_ASSADO: {"name": "Peixe assado", "type": "Comida", "icon": "res://images/items/icons/peixe_assado.png", "fome": 35},
	ID.CANECA: {"name": "Caneca vazia", "type": "Utensílio", "icon": "res://images/items/icons/caneca_madeira.png"},
	ID.CANECA_AGUA: {"name": "Caneca com água", "type": "Utensílio", "icon": "res://images/items/icons/caneca_cerveja.png"},
	# drops: "fome" = quanto enche, "assado" = o que vira no fogo; "icon": "" = falta o desenho, ainda não cai
	ID.CARNE: {"name": "Carne crua", "type": "Comida", "icon": "res://images/items/icons/carne_crua.png", "fome": 10, "assado": ID.CARNE_ASSADA},
	ID.CARNE_ASSADA: {"name": "Carne assada", "type": "Comida", "icon": "res://images/items/icons/carne_assada.png", "fome": 45},
	ID.AVE: {"name": "Ave crua", "type": "Comida", "icon": "res://images/items/icons/frango_cru.png", "fome": 8, "assado": ID.AVE_ASSADA},
	ID.AVE_ASSADA: {"name": "Ave assada", "type": "Comida", "icon": "res://images/items/icons/frango_assado.png", "fome": 35},
	ID.OVO: {"name": "Ovo", "type": "Comida", "icon": "res://images/items/icons/ovo.png", "fome": 15},
	ID.LEITE: {"name": "Leite", "type": "Comida", "icon": "", "fome": 15},
	ID.LA: {"name": "Lã", "type": "Material", "icon": "res://images/items/icons/la.png"},
	ID.PENA: {"name": "Pena", "type": "Material", "icon": "res://images/items/icons/pena.png"},
	ID.CHIFRES: {"name": "Chifres", "type": "Material", "icon": "res://images/items/icons/chifres.png"},
	ID.GOSMA: {"name": "Gosma", "type": "Material", "icon": "res://images/items/icons/gosma.png"},
	ID.PEDRA: {"name": "Pedra", "type": "Material", "icon": "res://images/items/icons/minerio_pedra.png"},
	ID.MINERIO_FERRO: {"name": "Minério de ferro", "type": "Material", "icon": "res://images/items/icons/minerio_ferro.png"},
	ID.CARVAO: {"name": "Carvão", "type": "Material", "icon": "res://images/items/icons/carvao.png"},
	ID.PINHA: {"name": "Pinha", "type": "Material", "icon": "res://images/items/icons/pinha.png"},
	ID.BOLOTA: {"name": "Bolota", "type": "Material", "icon": "res://images/items/icons/bolota.png"},
	ID.MACA: {"name": "Maçã", "type": "Comida", "icon": "res://images/items/icons/maca.png", "fome": 12},
	ID.GRAVETO: {"name": "Graveto", "type": "Material", "icon": "res://images/items/icons/graveto.png"},
	ID.ESCAMA_PRETA: {"name": "Escama preta", "type": "Material", "icon": "res://images/items/icons/carvao.png", "de_missao": true,
		"sabido": {"escama_dragao": "Escama de dragão"}},
	ID.OVO_MORNO: {"name": "Ovo morno", "type": "Material", "icon": "res://images/items/icons/ovo_morno.png", "de_missao": true},
	ID.RUBI: {"name": "Rubi", "type": "Material", "icon": "res://images/items/icons/rubi.png"},
	ID.ESPINHO: {"name": "Espinho do Éter", "type": "Material", "icon": ""},
	ID.VIDRO: {"name": "Vidro de escorpião", "type": "Material", "icon": ""},
	ID.FOGO_FATUO: {"name": "Fogo-fátuo", "type": "Material", "icon": ""},
	ID.BRASA_VIVA: {"name": "Brasa viva", "type": "Material", "icon": ""},
	ID.CRISTAL_URSO: {"name": "Cristal de urso", "type": "Material", "icon": "res://images/items/icons/cristal.png"},
	ID.FIO_LUZ: {"name": "Fio de luz", "type": "Material", "icon": ""},
	ID.ASA_FUMACA: {"name": "Asa de fumaça", "type": "Material", "icon": ""},
	ID.RUNA_RUINA: {"name": "Runa de ruína", "type": "Material", "icon": ""},
	ID.RAIZ_VIVA: {"name": "Raiz viva", "type": "Material", "icon": ""},
	ID.PLACA_BESOURO: {"name": "Placa de fornalha", "type": "Material", "icon": ""},
	ID.PRESA_VERME: {"name": "Dente de verme", "type": "Material", "icon": ""},
	ID.PENA_RAIO: {"name": "Pena de raio", "type": "Material", "icon": ""},
	ID.RUNA_TROLL: {"name": "Runa de troll", "type": "Material", "icon": ""},
	ID.VEU: {"name": "Véu de espectro", "type": "Material", "icon": ""},
	ID.ISCA_LUZ: {"name": "Isca de luz", "type": "Material", "icon": ""},
	# grimório: "element" = elemento de magia; arte do mundo (no chão/pedestal, limpo ou com vinhas)
	# em images/world/grimorios/<elemento>[_vinhas].png
	ID.GRIMORIO_FOGO:   {"name": "Grimório do fogo",   "type": "Grimório", "element": "fogo",   "icon": "res://images/items/icons/grimorio_fogo.png"},
	ID.GRIMORIO_AGUA:   {"name": "Grimório da água",   "type": "Grimório", "element": "agua",   "icon": "res://images/items/icons/grimorio_agua.png"},
	ID.GRIMORIO_TERRA:  {"name": "Grimório da terra",  "type": "Grimório", "element": "terra",  "icon": "res://images/items/icons/grimorio_terra.png"},
	ID.GRIMORIO_AR:     {"name": "Grimório do ar",     "type": "Grimório", "element": "ar",     "icon": "res://images/items/icons/grimorio_ar.png"},
	ID.GRIMORIO_SOMBRA: {"name": "Grimório da sombra", "type": "Grimório", "element": "sombra", "icon": "res://images/items/icons/grimorio_sombra.png"},

	# armas
	ID.IRON_SWORD:    {"name": "Espada de ferro", "slot": "weapon", "kind": "sword", "art": "espada_ferro",
		"bonus": {"attack": 6.0}},
	ID.EMBER_SWORD:   {"name": "Espada de brasa", "slot": "weapon", "kind": "sword", "art": "espada_brasa",
		"bonus": {"attack": 8.0, "power": 2.0}},
	ID.AXE:           {"name": "Machado", "slot": "weapon", "kind": "axe", "art": "machado",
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
	ID.IRON_ARMOR:    {"name": "Armadura de ferro", "slot": "armor", "art": "armadura_ferro", "peso": "pesada",
		"bonus": {"defense": 6.0}},
	ID.LEATHER_VEST:  {"name": "Gibão de couro", "slot": "armor", "art": "gibao_couro", "peso": "leve",
		"bonus": {"defense": 3.0}},
	# capacetes
	ID.IRON_HELMET:   {"name": "Elmo de ferro", "slot": "helmet", "art": "elmo_ferro", "peso": "pesada",
		"bonus": {"defense": 3.0}},
	ID.HORNED_HELMET: {"name": "Elmo de chifres", "slot": "helmet", "art": "elmo_chifres", "peso": "pesada",
		"bonus": {"defense": 3.0, "attack": 1.0}},
	ID.KNIGHT_HELMET: {"name": "Elmo de cavaleiro", "slot": "helmet", "art": "elmo_cavaleiro", "peso": "pesada",
		"bonus": {"defense": 4.0}},
	ID.WIZARD_HAT:    {"name": "Chapéu de mago", "slot": "helmet", "art": "chapeu_mago", "peso": "leve", "keeps_hair": true,
		"bonus": {"power": 3.0}},
	# escudos
	ID.WOOD_SHIELD:   {"name": "Escudo de madeira", "slot": "shield", "art": "escudo_madeira", "peso": "leve",
		"bonus": {"defense": 3.0}},
	ID.IRON_SHIELD:   {"name": "Escudo de ferro", "slot": "shield", "art": "escudo_ferro", "peso": "pesada",
		"bonus": {"defense": 5.0}},
	# presa à mão: folha própria e animada (images/sprites/held/<held>), não uma por espécie
	ID.TORCH:         {"name": "Tocha", "slot": "shield", "icon": "res://images/items/icons/tocha.png",
		"light": true, "held": "tocha", "hold": "tocha"},
}

const FIST_ICON := EQUIP_ICONS + "punho.png"

# ─── Chave do item (mochila, equipado, chão, herança e save) ─────────
# Comum = o número (4); variação = "4:eter". Só aqui se monta e se lê a chave.

const VARIACOES := "res://data/world/variacoes.json"
static var _var := {}

static func dados_variacoes() -> Dictionary:
	if _var.is_empty():
		_var = JSON.parse_string(FileAccess.get_file_as_string(VARIACOES))
	return _var

# Os tipos de variação, do mais comum ao mais especial
static func variacoes() -> Array:
	return dados_variacoes().tipos

# Quantas vezes o valor da comum vale esta chave
static func vezes_o_preco(k) -> int:
	for v in variacoes():
		if v.id == variacao_de(k):
			return int(v.preco)
	return 1

# Aceita o que vier do save ou de um id de tela (4, 4.0, "4", "4:eter", "4/eter")
static func chave(raw, v := "") -> Variant:
	var p := str(raw).replace("/", ":").split(":")
	var t := int(p[0].to_float())
	if v == "" and p.size() > 1:
		v = p[1]
	return t if v in ["", "comum"] else "%d:%s" % [t, v]

static func tipo(k) -> int:
	return int(str(k).get_slice(":", 0).to_float())

static func variacao_de(k) -> String:
	var s := str(k)
	return s.get_slice(":", 1) if ":" in s else ""

# Todas as chaves de um item, a mais comum primeiro
static func chaves(k) -> Array:
	var t := tipo(k)
	return [t] + variacoes().map(func(v): return chave(t, v.id))

# A chave dentro de um id de conversa, que já usa ":" para separar
static func no_id(k) -> String:
	return str(k).replace(":", "/")

# O que vai para o registro e os acontecimentos: "item" é sempre o número
static func registro(k) -> Dictionary:
	var v := variacao_de(k)
	return {"item": tipo(k)} if v == "" else {"item": tipo(k), "variacao": v}

# Mochila lida de um save: chaves na forma certa e quantidades inteiras
static func bolsa_de(raw: Dictionary) -> Dictionary:
	var out := {}
	for k in raw:
		var c = chave(k)
		out[c] = int(out.get(c, 0)) + int(raw[k])
	return out

static func item_name(k) -> String:
	var t := tipo(k)
	var nome: String = ITEMS.get(t, {}).get("name", "Desconhecido")
	var sabido: Dictionary = ITEMS.get(t, {}).get("sabido", {})     # {fato: o nome depois de descoberto}
	for f in sabido:
		if GameData.knows.has(f):
			nome = str(sabido[f])
	var familia: Dictionary = dados_variacoes().familias.get(str(ID.find_key(t)), {})
	return str(familia.get(variacao_de(k), nome))

# Item cuja arte ainda não entrou no jogo usa a trouxa genérica (nunca quebra o load)
const MISSING_ICON := "res://images/items/icons/trouxa.png"

static func get_icon(k) -> String:
	var it: Dictionary = ITEMS.get(tipo(k), {})
	if it.has("art"):
		return EQUIP_ICONS + it.art + ".png"
	var path := str(it.get("icon", ""))
	return path if path == "" or ResourceLoader.exists(path) else MISSING_ICON

# A peça de chão de um ícone: uma por item, com o mesmo nome do ícone
static func chao_do_item(icone: String) -> String:
	return CHAO + "itens/" + icone.get_file()

# Quanto a comida enche a barra de fome (0 = não se come) e o que vira assada (0 = não assa)
static func fome(id: int) -> float:
	return float(ITEMS.get(id, {}).get("fome", 0.0))

static func assado(id: int) -> int:
	return int(ITEMS.get(id, {}).get("assado", 0))

static func id_of(nome: String) -> int:
	return int(ID.get(nome, 0))

static func is_grimoire(id: int) -> bool:
	return ITEMS.get(id, {}).has("element") and str(ITEMS.get(id, {}).get("type", "")) == "Grimório"

static func grimoire_element(id: int) -> String:
	return str(ITEMS.get(id, {}).get("element", "")) if is_grimoire(id) else ""

# Grimório de um elemento de magia (0 = nenhum)
static func grimoire_of(element: String) -> int:
	for id in ITEMS:
		if grimoire_element(id) == element:
			return id
	return 0

static func slot_of(id: int) -> String:
	return ITEMS.get(id, {}).get("slot", "")

static func is_equipment(id: int) -> bool:
	return slot_of(id) != ""

static func art(id: int) -> String:
	return ITEMS.get(id, {}).get("art", "")

# Tipo da arma ("sword", "dagger", "bow", "staff") ou "" se não for arma
static func weapon_kind(id: int) -> String:
	return ITEMS.get(id, {}).get("kind", "")

# Animação do golpe com esta arma (sem arma: o soco)
static func attack_anim(id: int) -> String:
	return WEAPON_KINDS.get(weapon_kind(id), {}).get("anim", "attack")

static func hides_hair(id: int) -> bool:
	return slot_of(id) == "helmet" and not ITEMS.get(id, {}).get("keeps_hair", false)

# Item que ilumina em volta de quem carrega (ex.: tocha): "light": true
static func gives_light(id: int) -> bool:
	return bool(ITEMS.get(id, {}).get("light", false))

static func bonus(id: int) -> Dictionary:
	return ITEMS.get(id, {}).get("bonus", {})

# Preso à mão (tocha): a folha é do item, então qualquer espécie usa
static func is_held(id: int) -> bool:
	return ITEMS.get(id, {}).has("held")

static func held_sheet(id: int) -> String:
	return "held/%s" % ITEMS[id].held

# Como é segurado: a pose do braço de quem o leva (HOLDS de tools/sprites/hold_arm.py),
# que é o sufixo das folhas do corpo e da peça. O tipo da arma dá a sua e o item
# pode dizer outra; "" = braço solto, folha comum.
static func hold_pose(id: int) -> String:
	return str(ITEMS.get(id, {}).get("hold", WEAPON_KINDS.get(weapon_kind(id), {}).get("hold", "")))

static func can_equip(id: int, species: String) -> bool:
	var it: Dictionary = ITEMS.get(id, {})
	if is_held(id):
		return true
	var tipo := weapon_kind(id) if slot_of(id) == "weapon" else str(it.get("peso", ""))
	return it.has("slot") and tipo in Aparencia.usa(species, slot_of(id))

# O equipamento pedido, trocado pelo que a espécie pode usar na mesma vaga (o guarda
# mago veste couro no lugar do ferro); sem nada que caiba, a vaga fica vazia
static func cabe(equip: Dictionary, species: String) -> Dictionary:
	var out := {}
	for slot in equip:
		var opcoes := [equip[slot]] + ITEMS.keys().filter(func(i): return slot_of(i) == slot and not is_held(i))
		for id in opcoes:
			if can_equip(tipo(id), species):
				out[slot] = id
				break
	return out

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
		var other := tipo(equip[slot])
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
