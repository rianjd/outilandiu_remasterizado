extends RefCounted
class_name ShopConfig
# Lojas: cada profissão que vende tem uma banca (o tipo é o papel do NPC). Na
# capital o NPC diz o tipo ("shop" no data/npcs) e a casa leva a mesma palavra em
# world.json (tools/world/shops.py KINDS: placa e quem atende). Regra única:
#  - "sells": item → estoque cheio do dia (o NPC repõe a cada novo dia de jogo)
#  - "buys":  itens que o NPC aceita comprar do jogador
#  - o preço vem só de base() (VALUE da comum x a variação): o NPC vende pelo valor e compra pela metade
#  - que variação cada banca leva e conhece: "bancas" de data/world/variacoes.json (como_ve)
#  - comida (FOOD) vale o dobro na fome da vila e metade na fartura
#  - roubo na vila (WorldDirector.no_stock) zera a banca até repor
# Registro: PlayerLog "buy"/"sell" {village, npc, item} com qty; cada dia com
# compra deixa o vendedor um pouco mais amigo (relation +1, uma vez por dia).

const VALUE := {
	ItemConfig.ID.WOOD: 4, ItemConfig.ID.LEATHER: 8, ItemConfig.ID.WHEAT: 4, ItemConfig.ID.NABO: 4,
	ItemConfig.ID.PEIXE: 5, ItemConfig.ID.PEIXE_ASSADO: 9, ItemConfig.ID.CANECA: 5,
	ItemConfig.ID.BONE: 3, ItemConfig.ID.GOBLIN_EAR: 6, ItemConfig.ID.HEALTH_POTION: 12,
	ItemConfig.ID.ERVA_LUAR: 6, ItemConfig.ID.COGUMELO_AZUL: 6, ItemConfig.ID.FLOR_BRASA: 8, ItemConfig.ID.MANDRAGORA: 14,
	ItemConfig.ID.SEED_TRIGO: 3, ItemConfig.ID.SEED_NABO: 3, ItemConfig.ID.SEED_ERVA: 6, ItemConfig.ID.SEED_BRASA: 8,
	ItemConfig.ID.SEED_MANDRA: 16, ItemConfig.ID.MAPA: 20,
	ItemConfig.ID.IRON_DAGGER: 30, ItemConfig.ID.IRON_SWORD: 45, ItemConfig.ID.AXE: 35, ItemConfig.ID.SHORT_BOW: 40,
	ItemConfig.ID.WOOD_SHIELD: 25, ItemConfig.ID.LEATHER_VEST: 30, ItemConfig.ID.IRON_HELMET: 35, ItemConfig.ID.TORCH: 6,
	ItemConfig.ID.OAK_STAFF: 40,
	ItemConfig.ID.EMBER_SWORD: 110, ItemConfig.ID.VENOM_DAGGER: 80, ItemConfig.ID.ELVEN_BOW: 100, ItemConfig.ID.CRYSTAL_STAFF: 120,
	ItemConfig.ID.IRON_ARMOR: 90, ItemConfig.ID.HORNED_HELMET: 50, ItemConfig.ID.KNIGHT_HELMET: 60, ItemConfig.ID.WIZARD_HAT: 50,
	ItemConfig.ID.IRON_SHIELD: 55, ItemConfig.ID.GRIMORIO_AGUA: 200, ItemConfig.ID.GRIMORIO_TERRA: 200, ItemConfig.ID.GRIMORIO_AR: 200,
	# drops
	ItemConfig.ID.CARNE: 5, ItemConfig.ID.CARNE_ASSADA: 9, ItemConfig.ID.AVE: 5, ItemConfig.ID.AVE_ASSADA: 9, ItemConfig.ID.OVO: 3,
	ItemConfig.ID.LEITE: 4, ItemConfig.ID.LA: 6, ItemConfig.ID.PENA: 2, ItemConfig.ID.CHIFRES: 10, ItemConfig.ID.GOSMA: 4,
	ItemConfig.ID.PEDRA: 2, ItemConfig.ID.MINERIO_FERRO: 6, ItemConfig.ID.CARVAO: 3, ItemConfig.ID.PINHA: 2, ItemConfig.ID.BOLOTA: 2,
	ItemConfig.ID.MACA: 3, ItemConfig.ID.GRAVETO: 1, ItemConfig.ID.RUBI: 60, ItemConfig.ID.ESPINHO: 25, ItemConfig.ID.VIDRO: 25,
	ItemConfig.ID.FOGO_FATUO: 25, ItemConfig.ID.BRASA_VIVA: 25, ItemConfig.ID.CRISTAL_URSO: 25, ItemConfig.ID.FIO_LUZ: 25, ItemConfig.ID.ASA_FUMACA: 25,
	ItemConfig.ID.RUNA_RUINA: 25, ItemConfig.ID.RAIZ_VIVA: 25, ItemConfig.ID.PLACA_BESOURO: 25, ItemConfig.ID.PRESA_VERME: 25, ItemConfig.ID.PENA_RAIO: 25,
	ItemConfig.ID.RUNA_TROLL: 25, ItemConfig.ID.VEU: 25, ItemConfig.ID.ISCA_LUZ: 25,
}

const FOOD := [ItemConfig.ID.WHEAT, ItemConfig.ID.NABO, ItemConfig.ID.PEIXE, ItemConfig.ID.PEIXE_ASSADO,
	ItemConfig.ID.CARNE, ItemConfig.ID.CARNE_ASSADA, ItemConfig.ID.AVE, ItemConfig.ID.AVE_ASSADA, ItemConfig.ID.OVO, ItemConfig.ID.LEITE, ItemConfig.ID.MACA]

const SHOPS := {
	"merchant": {"title": "Mercador",
		"sells": {ItemConfig.ID.HEALTH_POTION: 3, ItemConfig.ID.TORCH: 2, ItemConfig.ID.MAPA: 1, ItemConfig.ID.CANECA: 1, ItemConfig.ID.SEED_TRIGO: 5},
		"buys": [ItemConfig.ID.WOOD, ItemConfig.ID.LEATHER, ItemConfig.ID.WHEAT, ItemConfig.ID.NABO, ItemConfig.ID.BONE,
			ItemConfig.ID.GOBLIN_EAR, ItemConfig.ID.MANDRAGORA,
			ItemConfig.ID.LA, ItemConfig.ID.PENA, ItemConfig.ID.CHIFRES, ItemConfig.ID.GOSMA, ItemConfig.ID.PEDRA, ItemConfig.ID.PINHA, ItemConfig.ID.BOLOTA, ItemConfig.ID.GRAVETO, ItemConfig.ID.RUBI, ItemConfig.ID.ESPINHO, ItemConfig.ID.VIDRO, ItemConfig.ID.FOGO_FATUO, ItemConfig.ID.BRASA_VIVA, ItemConfig.ID.CRISTAL_URSO, ItemConfig.ID.FIO_LUZ, ItemConfig.ID.ASA_FUMACA, ItemConfig.ID.RUNA_RUINA, ItemConfig.ID.RAIZ_VIVA, ItemConfig.ID.PLACA_BESOURO, ItemConfig.ID.PRESA_VERME, ItemConfig.ID.PENA_RAIO, ItemConfig.ID.RUNA_TROLL, ItemConfig.ID.VEU, ItemConfig.ID.ISCA_LUZ]},
	"farmer": {"title": "Fazendeiro",
		"sells": {ItemConfig.ID.WHEAT: 6, ItemConfig.ID.NABO: 6, ItemConfig.ID.SEED_TRIGO: 5, ItemConfig.ID.SEED_NABO: 5},
		"buys": [ItemConfig.ID.SEED_ERVA, ItemConfig.ID.SEED_BRASA, ItemConfig.ID.SEED_MANDRA]},
	"fisher": {"title": "Pescador",
		"sells": {ItemConfig.ID.PEIXE: 6},
		"buys": [ItemConfig.ID.WOOD]},
	"blacksmith": {"title": "Ferreiro",
		"sells": {ItemConfig.ID.IRON_DAGGER: 1, ItemConfig.ID.IRON_SWORD: 1, ItemConfig.ID.AXE: 1, ItemConfig.ID.WOOD_SHIELD: 1,
			ItemConfig.ID.IRON_HELMET: 1, ItemConfig.ID.LEATHER_VEST: 1},
		"buys": [ItemConfig.ID.WOOD, ItemConfig.ID.LEATHER, ItemConfig.ID.BONE,
			ItemConfig.ID.MINERIO_FERRO, ItemConfig.ID.CARVAO]},
	"healer": {"title": "Curandeira",
		"sells": {ItemConfig.ID.HEALTH_POTION: 4, ItemConfig.ID.ERVA_LUAR: 2, ItemConfig.ID.SEED_ERVA: 2},
		"buys": [ItemConfig.ID.ERVA_LUAR, ItemConfig.ID.COGUMELO_AZUL, ItemConfig.ID.FLOR_BRASA, ItemConfig.ID.MANDRAGORA]},
	"innkeeper": {"title": "Taverneiro",
		"sells": {ItemConfig.ID.HEALTH_POTION: 1, ItemConfig.ID.NABO: 3, ItemConfig.ID.PEIXE_ASSADO: 3, ItemConfig.ID.CANECA: 2},
		"buys": [ItemConfig.ID.WHEAT, ItemConfig.ID.NABO, ItemConfig.ID.PEIXE,
			ItemConfig.ID.CARNE, ItemConfig.ID.CARNE_ASSADA, ItemConfig.ID.AVE, ItemConfig.ID.AVE_ASSADA, ItemConfig.ID.OVO, ItemConfig.ID.LEITE, ItemConfig.ID.MACA]},
	# tipos só da capital
	"armas": {"title": "Loja de armas",
		"sells": {ItemConfig.ID.IRON_SWORD: 2, ItemConfig.ID.IRON_DAGGER: 2, ItemConfig.ID.EMBER_SWORD: 1, ItemConfig.ID.VENOM_DAGGER: 1},
		"buys": [ItemConfig.ID.IRON_SWORD, ItemConfig.ID.IRON_DAGGER, ItemConfig.ID.EMBER_SWORD, ItemConfig.ID.VENOM_DAGGER, ItemConfig.ID.AXE]},
	"armaduras": {"title": "Armaduras e escudos",
		"sells": {ItemConfig.ID.IRON_ARMOR: 1, ItemConfig.ID.LEATHER_VEST: 2, ItemConfig.ID.IRON_HELMET: 2, ItemConfig.ID.HORNED_HELMET: 1, ItemConfig.ID.KNIGHT_HELMET: 1, ItemConfig.ID.WOOD_SHIELD: 2, ItemConfig.ID.IRON_SHIELD: 1},
		"buys": [ItemConfig.ID.IRON_ARMOR, ItemConfig.ID.LEATHER_VEST, ItemConfig.ID.IRON_HELMET, ItemConfig.ID.HORNED_HELMET, ItemConfig.ID.KNIGHT_HELMET, ItemConfig.ID.WOOD_SHIELD, ItemConfig.ID.IRON_SHIELD]},
	"arcos": {"title": "Arcos",
		"sells": {ItemConfig.ID.SHORT_BOW: 2, ItemConfig.ID.ELVEN_BOW: 1},
		"buys": [ItemConfig.ID.SHORT_BOW, ItemConfig.ID.ELVEN_BOW, ItemConfig.ID.WOOD]},
	"magia": {"title": "Cajados e grimórios",
		"sells": {ItemConfig.ID.OAK_STAFF: 2, ItemConfig.ID.CRYSTAL_STAFF: 1, ItemConfig.ID.WIZARD_HAT: 1, ItemConfig.ID.GRIMORIO_AGUA: 1, ItemConfig.ID.GRIMORIO_TERRA: 1, ItemConfig.ID.GRIMORIO_AR: 1},
		"buys": [ItemConfig.ID.OAK_STAFF, ItemConfig.ID.CRYSTAL_STAFF, ItemConfig.ID.WIZARD_HAT, ItemConfig.ID.MANDRAGORA,
			ItemConfig.ID.RUBI, ItemConfig.ID.ESPINHO, ItemConfig.ID.VIDRO, ItemConfig.ID.FOGO_FATUO, ItemConfig.ID.BRASA_VIVA, ItemConfig.ID.CRISTAL_URSO, ItemConfig.ID.FIO_LUZ, ItemConfig.ID.ASA_FUMACA, ItemConfig.ID.RUNA_RUINA, ItemConfig.ID.RAIZ_VIVA, ItemConfig.ID.PLACA_BESOURO, ItemConfig.ID.PRESA_VERME, ItemConfig.ID.PENA_RAIO, ItemConfig.ID.RUNA_TROLL, ItemConfig.ID.VEU, ItemConfig.ID.ISCA_LUZ]},
	"roupas": {"title": "Alfaiate",
		"sells": {ItemConfig.ID.LEATHER_VEST: 2, ItemConfig.ID.WIZARD_HAT: 1},
		"buys": [ItemConfig.ID.LEATHER, ItemConfig.ID.LEATHER_VEST, ItemConfig.ID.WIZARD_HAT,
			ItemConfig.ID.LA, ItemConfig.ID.PENA]},
	"ferramentas": {"title": "Ferramentas",
		"sells": {ItemConfig.ID.AXE: 2, ItemConfig.ID.TORCH: 5, ItemConfig.ID.MAPA: 2, ItemConfig.ID.CANECA: 3},
		"buys": [ItemConfig.ID.AXE, ItemConfig.ID.WOOD, ItemConfig.ID.TORCH]},
	"pocoes": {"title": "Poções",
		"sells": {ItemConfig.ID.HEALTH_POTION: 6},
		"buys": [ItemConfig.ID.HEALTH_POTION, ItemConfig.ID.ERVA_LUAR, ItemConfig.ID.COGUMELO_AZUL, ItemConfig.ID.FLOR_BRASA, ItemConfig.ID.MANDRAGORA]},
	"peixaria": {"title": "Peixaria",
		"sells": {ItemConfig.ID.PEIXE: 6, ItemConfig.ID.PEIXE_ASSADO: 4},
		"buys": [ItemConfig.ID.PEIXE]},
	"verduras": {"title": "Verduras e grãos",
		"sells": {ItemConfig.ID.NABO: 8, ItemConfig.ID.WHEAT: 8},
		"buys": [ItemConfig.ID.NABO, ItemConfig.ID.WHEAT]},
	"sementes": {"title": "Sementes",
		"sells": {ItemConfig.ID.SEED_TRIGO: 8, ItemConfig.ID.SEED_NABO: 8, ItemConfig.ID.SEED_ERVA: 3, ItemConfig.ID.SEED_BRASA: 2, ItemConfig.ID.SEED_MANDRA: 1},
		"buys": [ItemConfig.ID.SEED_ERVA, ItemConfig.ID.SEED_BRASA, ItemConfig.ID.SEED_MANDRA]},
	"ervas": {"title": "Ervas",
		"sells": {ItemConfig.ID.ERVA_LUAR: 4, ItemConfig.ID.COGUMELO_AZUL: 4, ItemConfig.ID.FLOR_BRASA: 2, ItemConfig.ID.MANDRAGORA: 1},
		"buys": [ItemConfig.ID.ERVA_LUAR, ItemConfig.ID.COGUMELO_AZUL, ItemConfig.ID.FLOR_BRASA, ItemConfig.ID.MANDRAGORA]},
	"couros": {"title": "Couros e lenha",
		"sells": {ItemConfig.ID.LEATHER: 4, ItemConfig.ID.WOOD: 8, ItemConfig.ID.BONE: 4},
		"buys": [ItemConfig.ID.LEATHER, ItemConfig.ID.WOOD, ItemConfig.ID.BONE]},
}

# Banca do NPC: a do tipo dele, ou a do papel
static func banca(def: NpcDef) -> String:
	return def.shop if def.shop != "" else def.role

static func of(def: NpcDef) -> Dictionary:
	return SHOPS.get(banca(def), {})

static func has_shop(role: String) -> bool:
	return SHOPS.has(role)

# O valor de uma chave (4 ou "4:eter"), sem a vila: todo preço sai daqui
static func base(chave: Variant, sem_preco := 0) -> int:
	return int(VALUE.get(ItemConfig.tipo(chave), sem_preco)) * ItemConfig.vezes_o_preco(chave)

# Como a banca deste tipo vê o que lhe oferecem: a própria chave (conhece), o número
# da comum (paga mal) ou null (não leva)
static func como_ve(banca: String, chave: Variant) -> Variant:
	var item := ItemConfig.tipo(chave)
	var v := ItemConfig.variacao_de(chave)
	var na_lista: bool = item in SHOPS.get(banca, {}).get("buys", [])
	if v == "":
		return chave if na_lista else null
	var bancas: Dictionary = ItemConfig.dados_variacoes().bancas
	var regra: Dictionary = bancas.padrao.merged(bancas.get(banca, {}), true)
	var nome := str(ItemConfig.ID.find_key(item))
	if regra.get("procura", []).any(func(p): return p in [v, nome + ":" + v]) or (na_lista and v in regra.conhece):
		return chave
	return item if bool(regra.get("paga_mal", false)) else null

static func value(chave: Variant, vid: String) -> int:
	var item := ItemConfig.tipo(chave)
	var v := base(chave)
	if item in FOOD:
		match WorldDirector.food_state(vid):
			"hunger": v *= 2
			"plenty": v = maxi(1, v / 2)
	return v

# preço que o jogador paga
static func buy_price(chave: Variant, vid: String) -> int:
	return value(chave, vid)

# preço que o NPC paga
static func sell_price(chave: Variant, vid: String) -> int:
	return maxi(1, value(chave, vid) / 2)
