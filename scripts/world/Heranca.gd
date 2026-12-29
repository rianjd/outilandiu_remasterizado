extends RefCounted
class_name Heranca
# O que era do morto e com quem ficou (docs/systems/REENCARNACAO.md; números em data/world/morte.json).
# world_flags.heranca [{item, qtd, vida, nome, vila, dono, missao, sei}]
#   dono = id de quem está com ele ("" = sumiu para sempre); missao = uma missão ainda precisa dele
#   sei = o que o jogador já ouviu: id de quem está com ele, "?" que sumiu, "" nada

const ARQUIVO := "res://data/world/morte.json"
static var _d := {}

static func dados() -> Dictionary:
	if _d.is_empty():
		_d = JSON.parse_string(FileAccess.get_file_as_string(ARQUIVO))
	return _d

static func todas() -> Array:
	if not GameData.world_flags.has("heranca"):
		GameData.world_flags["heranca"] = []
	return GameData.world_flags.heranca

static func valor(item: Variant) -> int:
	return int(ShopConfig.VALUE.get(ItemConfig.tipo(item), dados().valor_sem_preco))

static func _tipo(chave: Variant) -> String:
	var item := ItemConfig.tipo(chave)
	return "equipamento" if ItemConfig.is_equipment(item) else ("grimorio" if ItemConfig.is_grimoire(item) else "comum")

# Itens de que alguma missão ainda aberta (por fazer ou em andamento) precisa
static func de_missao() -> Dictionary:
	var out := {}
	for qid in QuestDB.all():
		if QuestRules.status(str(qid)) in ["none", "active"]:
			_itens_em(QuestDB.get_quest(str(qid)), out)
	return out

static func _itens_em(o, out: Dictionary) -> void:
	if o is Array:
		for x in o:
			_itens_em(x, out)
	elif o is Dictionary:
		for k in o:
			if k in ["player_has", "take", "give"] and o[k] is Dictionary:
				for i in o[k]:
					out[QuestDB.item_id(i)] = true
			elif k == "item":
				out[QuestDB.item_id(o[k])] = true
			_itens_em(o[k], out)

# Tudo o que ele levava: a bolsa, e o que estava no corpo sem estar nela
static func bolsa(player: Node) -> Dictionary:
	var out := {}
	for id in player.inventory:
		if int(player.inventory[id]) > 0:
			out[ItemConfig.chave(id)] = int(player.inventory[id])
	for id in player.equip.values() + GameData.player_runes + [GameData.player_grimoire]:
		if ItemConfig.tipo(id) > 0 and not out.has(ItemConfig.chave(id)):
			out[ItemConfig.chave(id)] = 1
	return out

# Quem fica com as coisas: quem viu, depois os da vila mais perto de onde ele caiu, e o resto do mundo se
# ali não sobrou ninguém
static func herdeiros(mgr: NpcManager, vila: String, onde: Vector2, viu: Array) -> Array:
	var cabe := func(d: NpcDef) -> bool: return d != null and d.age >= int(dados().idade) and mgr.is_alive(d.id)
	var out := viu.map(mgr.def_of).filter(cabe)
	var h := mgr.hour()
	var longe := {}
	for d in mgr.living(vila).filter(cabe):
		var p = mgr.virtual_pos(d, h)
		longe[d] = onde.distance_squared_to(p if p is Vector2 else d.places.home[0])
	var perto := longe.keys()
	perto.sort_custom(func(a, b): return longe[a] < longe[b])
	if perto.is_empty():
		for vid in mgr.villages:
			perto += mgr.living(vid).filter(cabe)
	out += perto.filter(func(d): return not d in out)
	return out.slice(0, int(dados().pessoas))

# Divide a bolsa. Devolve {"donos": {id: [itens]}, "faltou": [itens]}
static func reparte(mgr: NpcManager, vila: String, onde: Vector2, viu: Array) -> Dictionary:
	var gente := herdeiros(mgr, vila, onde, viu)
	var missao := de_missao()
	var coisas := bolsa(mgr.player)
	var ids := coisas.keys()
	var peso := func(k) -> Array: return [missao.has(ItemConfig.tipo(k)), valor(k), ItemConfig.tipo(k), ItemConfig.variacao_de(k)]
	ids.sort_custom(func(a, b): return peso.call(a) > peso.call(b))
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([GameData.player_name, GameData.life, mgr.abs_hour()])
	var out := {"donos": {}, "faltou": []}
	var i := 0
	for id in ids:
		var some: bool = not missao.has(ItemConfig.tipo(id)) and rng.randf() < float(dados().some[_tipo(id)]) or gente.is_empty()
		var dono := "" if some else str(gente[i % gente.size()].id)
		todas().append({"item": id, "qtd": coisas[id], "vida": GameData.life, "nome": GameData.player_name, "vila": vila,
			"dono": dono, "missao": missao.has(ItemConfig.tipo(id)), "sei": ""})
		if some:
			out.faltou.append(id)
			continue
		i += 1
		out.donos[dono] = out.donos.get(dono, []) + [id]
	return out

# Uma vez por dia: quem guardava morreu, e as coisas passam para alguém da gente dele
static func confere(mgr: NpcManager) -> void:
	var velha := GameData.life - int(dados().esquece_vidas)
	GameData.world_flags["heranca"] = todas().filter(func(e): return str(e.dono) != "" or int(e.vida) > velha)
	var passou := {}
	for e in todas():
		if str(e.dono) == "" or mgr.is_alive(str(e.dono)):
			continue
		var antes := str(e.dono)
		if not passou.has(antes):
			var d := mgr.def_of(antes)
			var gente: Array = WorldMemory.proximos(antes).map(mgr.def_of) + mgr.living(d.village if d else str(e.vila)) + mgr.living(str(e.vila))
			gente = gente.filter(func(x): return x != null and x.age >= int(dados().idade) and mgr.is_alive(x.id))
			if gente.is_empty():
				continue
			passou[antes] = {"d": gente[0], "itens": [], "vida": int(e.vida)}
		e.dono = passou[antes].d.id
		e.sei = ""
		passou[antes].itens.append(ItemConfig.chave(e.item))
	for p in passou.values():
		anuncia(mgr, p.d, p.itens, p.vida, [])

# A notícia de com quem ficou: sabe quem herdou, quem viu, e depois a vila
static func anuncia(mgr: NpcManager, d: NpcDef, itens: Array, vida: int, viu: Array, achado := false) -> void:
	mgr.record_event("herdou", {"npc": d.id, "itens": itens, "vida": vida, "village": d.village, "by": "outra_vida"}.merged({"reason": "achado"} if achado else {}),
		mgr._village(d.village).center, [d.id] + viu.filter(func(id): return id != d.id), true)

# O jogador tem de volta
static func devolve(mgr: NpcManager, e: Dictionary, npc: VillagerNpc, como: String) -> void:
	todas().erase(e)
	mgr.player.collect_item(ItemConfig.chave(e.item), int(e.qtd))
	var dado := ItemConfig.registro(e.item).merged({"npc": npc.def.id, "como": como})
	mgr.record_event("recuperou", dado, npc.global_position, [npc.def.id])
