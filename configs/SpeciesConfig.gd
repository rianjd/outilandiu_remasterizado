extends RefCounted
class_name SpeciesConfig
# Espécies jogáveis e suas regras. A arte vem de tools/sprites/chibi.py em
# camadas ("peças de lego"): um corpo por espécie/estágio/elemento e uma folha
# por peça (cabelo, itens, brilho da magia), todas com a mesma célula.
#
# Lore: ninguém escolhe onde reencarna. Você nasce bebê de uma espécie, com o
# elemento da sua vila (ver VillageConfig).

const DEFAULT_FOOTPRINT := Vector2(12, 6)   # sprites a 75% (~30 px de altura)

const FOOTPRINT := {
	"dragon": Vector2(17, 8),
}

# (quem é jogável em cada modo: data/world/nascimentos.json, VillageConfig.especies)

# (equipamento, cabelo, roupa e traços do indivíduo: data/world/especies.json, Aparencia.gd)
# magic:  "learn" aprende magias · "element" só a do seu elemento · "" nenhuma
# stages: estágios de evolução (1 = não evolui)
# body_by_element: o corpo muda de cor com o elemento (seres místicos)
const RULES := {
	"dude":   {"magic": "learn",   "stages": 1, "body_by_element": false},
	"anao":   {"magic": "",        "stages": 1, "body_by_element": false},
	"mage":   {"magic": "learn",   "stages": 3, "body_by_element": false},
	"ribeirino": {"magic": "learn", "stages": 1, "body_by_element": false},
	"salino": {"magic": "learn", "stages": 1, "body_by_element": false},
	"cauri": {"magic": "learn", "stages": 1, "body_by_element": false},
	"verdanos": {"magic": "learn", "stages": 1, "body_by_element": false},
	"ambaro": {"magic": "learn", "stages": 1, "body_by_element": false},
	"cinzento": {"magic": "learn", "stages": 1, "body_by_element": false},
	"glaciani": {"magic": "learn", "stages": 1, "body_by_element": false},
	"ferano": {"magic": "", "stages": 1, "body_by_element": false},
	"lunari": {"magic": "learn", "stages": 1, "body_by_element": false},
	"fairy":  {"magic": "element", "stages": 3, "body_by_element": true},
	"dragon": {"magic": "element", "stages": 3, "body_by_element": true},
}

const STAGE_NAMES := {
	"mage":   ["Aprendiz", "Mago", "Arquimago"],
	"fairy":  ["Fada", "Fada luminosa", "Fada radiante"],
	"dragon": ["Draco", "Draco desperto", "Draco pleno"],
}

# O que cada estágio pede (especies.json "evolucao": "estagios"; "antes" = a regra dos saves antigos)
static var _evolucao := {}
static func evolucao() -> Dictionary:
	if _evolucao.is_empty():
		_evolucao = JSON.parse_string(FileAccess.get_file_as_string("res://data/world/especies.json")).evolucao
	return _evolucao

const INFO: Dictionary = {
	"dude": {
		"name": "Humano",
		"description": "Equilibrado. Usa qualquer arma e pode aprender magias.",
		"stats": {"max_health": 100.0, "attack": 10.0, "defense": 5.0, "power": 5.0, "speed": 100.0},
	},
	"anao": {
		"name": "Anão",
		"description": "Resistente e forte no corpo a corpo. Usa armas, mas nenhuma magia.",
		"stats": {"max_health": 130.0, "attack": 12.0, "defense": 9.0, "power": 0.0, "speed": 85.0},
	},
	"mage": {
		"name": "Mago",
		"description": "Frágil, mas aprende magias, usa equipamento e evolui até arquimago.",
		"stats": {"max_health": 80.0, "attack": 7.0, "defense": 3.0, "power": 12.0, "speed": 95.0},
	},
	"ribeirino": {
		"name": "Ribeirino",
		"description": "Povo dos rios e do mangue. Ágil, aprende magias e nada como ninguém; dispensa elmo e ferro.",
		"stats": {"max_health": 95.0, "attack": 9.0, "defense": 4.0, "power": 7.0, "speed": 110.0},
	},
	"salino": {
		"name": "Salino",
		"description": "Povo da maré. Bom de lâmina e de magia; não usa elmo, machado nem ferro.",
		"stats": {"max_health": 100.0, "attack": 11.0, "defense": 5.0, "power": 6.0, "speed": 100.0},
	},
	"cauri": {
		"name": "Cauri",
		"description": "Carapaça do deserto. A própria casca é a armadura: aguenta muito e anda devagar.",
		"stats": {"max_health": 130.0, "attack": 11.0, "defense": 9.0, "power": 2.0, "speed": 85.0},
	},
	"verdanos": {
		"name": "Verdanos",
		"description": "Povo da galhada. Ligado à floresta, forte em magia; não usa elmo, ferro nem machado.",
		"stats": {"max_health": 90.0, "attack": 8.0, "defense": 4.0, "power": 9.0, "speed": 105.0},
	},
	"ambaro": {
		"name": "Âmbaro",
		"description": "Filho da seiva. A resina fecha feridas: muita vida e boa magia, mas nada se veste por cima dela.",
		"stats": {"max_health": 120.0, "attack": 8.0, "defense": 6.0, "power": 8.0, "speed": 90.0},
	},
	"cinzento": {
		"name": "Cinzento",
		"description": "Povo da penumbra. Rápido e silencioso, de lâmina ou arco; frágil, sem escudo nem elmo.",
		"stats": {"max_health": 80.0, "attack": 11.0, "defense": 3.0, "power": 6.0, "speed": 120.0},
	},
	"glaciani": {
		"name": "Glaciani",
		"description": "Povo do gelo. Firme e resistente, usa armadura pesada; a crista não cabe em elmo.",
		"stats": {"max_health": 115.0, "attack": 10.0, "defense": 7.0, "power": 6.0, "speed": 90.0},
	},
	"ferano": {
		"name": "Ferano",
		"description": "Povo fera. Luta com garras e dentes, sem armas; veloz e forte, não aprende magia.",
		"stats": {"max_health": 110.0, "attack": 13.0, "defense": 5.0, "power": 0.0, "speed": 115.0},
	},
	"lunari": {
		"name": "Lunari",
		"description": "Povo da lua. Corpo leve e muita magia; usa adaga, arco ou cajado.",
		"stats": {"max_health": 75.0, "attack": 7.0, "defense": 3.0, "power": 12.0, "speed": 105.0},
	},
	"fairy": {
		"name": "Fada",
		"description": "Veloz. Não usa equipamento: só a magia do seu elemento; a evolução é de poder e muda o visual.",
		"stats": {"max_health": 75.0, "attack": 8.0, "defense": 3.0, "power": 9.0, "speed": 125.0},
	},
	"dragon": {
		"name": "Draco",
		"description": "Descendente mutado de elfos escuros. Seu poder cresce em estágios, mudando o corpo; garras, sopro elemental e grande resistência.",
		"stats": {"max_health": 150.0, "attack": 14.0, "defense": 7.0, "power": 9.0, "speed": 80.0},
	},
}

# Bônus a cada estágio de evolução (somado aos atributos)
const STAGE_BONUS := {"max_health": 25.0, "attack": 3.0, "defense": 2.0, "power": 3.0}

const STAT_MAX := {"max_health": 150.0, "attack": 14.0, "defense": 9.0, "power": 12.0, "speed": 125.0}

static func footprint(species: String) -> Vector2:
	return FOOTPRINT.get(species, DEFAULT_FOOTPRINT)

static func rules(species: String) -> Dictionary:
	return RULES.get(species, RULES["dude"])

# Todas as espécies com regra e atributos
static func todas() -> Array:
	return INFO.keys()

static func can_equip(species: String) -> bool:
	return not Aparencia.regras(species).usa.is_empty()

static func magic(species: String) -> String:
	return rules(species).magic

# Quem nasce sabendo magia: seres místicos (a do elemento) e o mago.
# O humano "aprende" (ainda não implementado: ver TODO.md); o anão nunca.
static func starting_spells(species: String, element: String) -> Array:
	var m := magic(species)
	if m == "element" or (m == "learn" and species == "mage"):
		return [SpellConfig.basic_for(element)]
	return []

static func max_stage(species: String) -> int:
	return rules(species).stages

static func display_name(species: String, stage: int = 1) -> String:
	if STAGE_NAMES.has(species):
		return STAGE_NAMES[species][clampi(stage, 1, 3) - 1]
	return INFO.get(species, {}).get("name", species.capitalize())

static func stats_for(species: String) -> Dictionary:
	return INFO.get(species, INFO["dude"]).stats

# Estágio que corresponde a um nível
static func stage_for_level(species: String, level: int, regra := "estagios") -> int:
	var pede: Array = evolucao()[regra]
	var st := 1
	for i in range(max_stage(species)):
		if _cumpre(pede[i], level):
			st = i + 1
	return st

# Cada condição é um campo do estágio; as futuras entram aqui
static func _cumpre(pede: Dictionary, level: int) -> bool:
	return level >= int(pede.get("nivel", 1))

# Quem já evoluiu não volta atrás
static func estagio(species: String, level: int, alcancado: int) -> int:
	return clampi(maxi(alcancado, stage_for_level(species, level)), 1, max_stage(species))

# ─── Camadas do sprite ────────────────────────────────────────────────────────

# Roupas opcionais: folhas do corpo com sufixo (ver docs/ROUPAS_PASSOS.md). "" = roupa
# padrão. "gorro" cobre a cabeça: sem cabelo e sem capacete.
static func outfits(species: String, sexo := "m") -> Array:
	return Aparencia.roupas(species, sexo)

# Sexo, traço de corpo inteiro e roupa -> sufixo da folha do corpo: humano mulher +
# "vestido" -> "f_vestido"
static func outfit_key(species: String, sex: String, outfit: String, look: Dictionary = {}) -> String:
	var partes := ["f"] if sex == "f" and Aparencia.regras(species).get("corpo_f", false) else []
	partes.append_array(Aparencia.corpos(species, look))
	partes.append(outfit)
	return "_".join(partes.filter(func(p): return p != ""))

# Aparência de um NPC: usa o que o json pede (look.outfit, look.hair_style, look.pele...)
# se for válido; senão sorteia fixo pela semente. Quem mora junto (familia) puxa o tom
# da mesma pele; parentes = ele e os de sangue (NpcDef.parentes). Devolve {"outfit": chave da folha, "look": ver Aparencia}.
static func npc_appearance(species: String, sex: String, look: Dictionary, seed_text: String, familia := "", parentes := []) -> Dictionary:
	var of := Aparencia._escolhe(outfits(species, sex), look.get("outfit"), seed_text)
	var pedido := look.duplicate()
	pedido.merge({"sexo": sex, "estilo": look.get("hair_style"), "rgb": look.get("hair")}, true)
	if not pedido.has("pele"):
		pedido["pele"] = Aparencia.completa(species, {}, familia if familia != "" else seed_text).get("pele")
	pedido.merge(Aparencia.de_familia(species, parentes if not parentes.is_empty() else [seed_text]))
	var visto := Aparencia.completa(species, pedido, seed_text)
	return {"outfit": outfit_key(species, sex, of, visto), "look": visto}

# Pose de quem segura o que está equipado (ItemConfig.hold_pose); "" = braços soltos
static func hold_pose(equip: Dictionary) -> String:
	for slot in ItemConfig.SLOTS:
		var pose := ItemConfig.hold_pose(ItemConfig.tipo(equip.get(slot, 0)))
		if pose != "":
			return pose
	return ""

# A folha (corpo ou peça) na pose do que está nas mãos; se não foi feita, a comum
static func posed(sheet: String, equip: Dictionary) -> String:
	var held := sheet + "_" + hold_pose(equip)
	return held if SpriteLibrary.exists(held) else sheet

# Id da folha do corpo: dude, mage_2, dragon_1_fogo, mage_1_capuz, dude_cajado...
static func body_id(species: String, stage: int, element: String, outfit: String = "", equip: Dictionary = {}) -> String:
	var id := species
	if max_stage(species) > 1:
		id += "_%d" % clampi(stage, 1, max_stage(species))
	if rules(species).body_by_element:
		id += "_" + ElementConfig.valid(element)
	if outfit != "" and SpriteLibrary.exists(id + "_" + outfit):
		id += "_" + outfit
	return posed(id, equip)

# Folhas que vão por cima do corpo, de trás para a frente: peça da espécie, cabelo, armadura,
# capacete, escudo, arma, o brilho da magia e o que vai preso à mão (tocha), com
# a mão fechada por cima do cabo. Só entra o que tem folha: seres místicos, sem
# peças desenhadas para eles, ficam só com o que vai preso à mão.
static func layer_ids(species: String, stage: int, element: String, equip: Dictionary, outfit: String = "",
		look: Dictionary = {}) -> Array[String]:
	var want: Array[String] = []
	var hair_style := str(look.get("estilo", ""))
	want.append_array(Aparencia.pecas(species, body_id(species, stage, element, outfit), look).map(func(p): return posed(p, equip)))
	var helmet := ItemConfig.tipo(equip.get("helmet", 0))
	var hair := "equip/hair_" + body_id(species, stage, element, outfit)
	if hair_style != "":      # estilo escolhido: hair_<corpo>_<estilo> (rabo/coque de mulher: _f)
		for cand in ([hair + "_" + hair_style + "_f"] if look.get("sexo") == "f" else []) + [hair + "_" + hair_style]:
			if SpriteLibrary.exists(cand):
				hair = cand
				break
	if hair_style != "careca" and (helmet == 0 or not ItemConfig.hides_hair(helmet)):
		want.append(hair)
	for slot in ["armor", "helmet", "shield", "weapon"]:
		if slot == "helmet" and outfit == "gorro":
			continue          # o gorro já cobre a cabeça
		want.append(posed("equip/%s_%s" % [ItemConfig.art(ItemConfig.tipo(equip.get(slot, 0))), species], equip))
	# ferramenta de trabalho: só aparece na animação de cortar
	want.append("equip/machado_lenhador_" + species)
	want.append(posed("fx/cast_%s_%s" % [ElementConfig.valid(element), species], equip))
	for slot in ItemConfig.SLOTS:
		var id := ItemConfig.tipo(equip.get(slot, 0))
		if ItemConfig.is_held(id):
			want.append(ItemConfig.held_sheet(id))
			want.append(body_id(species, stage, element, outfit, equip) + "_mao")
	var out: Array[String] = []
	for sheet in want:
		if SpriteLibrary.exists(sheet):
			out.append(sheet)
	return out

# Retrato da UI: corpo + peças, parado de frente
static func portrait(species: String, stage: int, element: String, equip = null, outfit: String = "", look: Dictionary = {}) -> Texture2D:
	if not equip is Dictionary:
		equip = starter_equip(species)
	return SpriteLibrary.portrait(body_id(species, stage, element, outfit, equip), layer_ids(species, stage, element, equip, outfit, look),
		Aparencia.tabela(species, look))

# Ninguém nasce equipado: o jogador começa sem arma, sem armadura e sem roupa
# especial; tudo vem do mundo (achar, comprar, ganhar)
static func starter_equip(_species: String) -> Dictionary:
	return {}
