extends RefCounted
class_name DialogueHeranca
# O que se diz de quem o jogador foi, e as coisas que eram dele (docs/systems/REENCARNACAO.md).
# Falas em data/dialogue/outra_vida.json, na voz de cada povo; números em data/world/morte.json;
# com quem está cada coisa, em Heranca. O NPC só responde o que WorldMemory diz que ele sabe.
#   flags.conheceu {vida: {rel, dias}}   quem o morto foi para ele (Rebirth)
#   flags.luto = vida                    já falou desse morto nesta vida

const ARQUIVO := "res://data/dialogue/outra_vida.json"
static var _d := {}

var fluxo                          # DialogueFlow (sem tipo: um usa o outro)
var mgr: NpcManager

func _init(fl) -> void:
	fluxo = fl
	mgr = fl.mgr

static func textos() -> Dictionary:
	if _d.is_empty():
		_d = DialogueTopics._read(ARQUIVO)
	return _d

func _diz(npc: VillagerNpc, lista, mais: Dictionary) -> String:
	var v: Dictionary = fluxo.escolhe(DialogueFlow._variantes(lista if lista is Array else [lista]), mgr.context(npc), npc)
	return str(v.get("text", "")).format(mais)

func _voz(npc: VillagerNpc) -> Dictionary:
	return textos().povos[Relacoes.canon(npc.def.species)]

# Os fatos desta vida passada que o NPC sabe
func _sabe(npc: VillagerNpc, tipo: String, vida: int) -> Array:
	return WorldMemory.known(npc.def, mgr.abs_hour(), tipo).filter(func(ev): return int(ev.data.vida) == vida)

# ─── Falar do morto ──────────────────────────────────────────────────────────

# Quem gostava dele puxa o assunto, uma vez; dos outros, só alguns; quem não gostava se cala
func materia(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	if Rebirth.vidas().is_empty() or bool(ctx.talked_today):
		return {}
	var v: Dictionary = Rebirth.vidas()[-1]
	var vida := int(v.vida)
	if int(npc.state.flags.get("luto", 0)) == vida or not v.has("fim") or _sabe(npc, "vida_acabou", vida).is_empty():
		return {}
	var r: Dictionary = Heranca.dados()
	var rel := int(npc.state.flags.get("conheceu", {}).get(str(vida), {}).get("rel", 0))
	var amigo := rel >= int(r.amigo)
	if not amigo and (rel < 0 or int(ctx.today) - int(v.fim) > int(r.comenta_dias) or absi(hash(npc.def.id + str(vida))) % 100 >= float(r.comenta) * 100.0):
		return {}
	npc.state.flags["luto"] = vida
	var voz := _voz(npc)
	var lista: Array = voz.amigo if amigo else voz.ouviu + ([voz.feito] if str(v.feito) != "" else [])
	return {"text": _diz(npc, lista, {"nome": v.nome, "feito": v.feito}), "next": [], "tipo": "luto" if amigo else "fecha", "sobre": ["vida:%d" % vida]}

# ─── Perguntar pelas coisas dele ─────────────────────────────────────────────

func _acha(vida: int, item: Variant) -> Dictionary:
	for e in Heranca.todas():
		if int(e.vida) == vida and is_same(ItemConfig.chave(e.item), item):
			return e
	return {}

func _campos(e: Dictionary) -> Dictionary:
	var item := ItemConfig.item_name(e.item)
	return {"nome": e.nome, "item": item.to_lower(), "Item": item}

func _topico(npc: VillagerNpc, e: Dictionary, q: String, fala, mais := {}, fim := "") -> Dictionary:
	var id := "heranca:%s:%d:%s%s" % [q, int(e.vida), ItemConfig.no_id(ItemConfig.chave(e.item)), fim]
	var rotulo := str((fala[absi(hash(id + npc.def.id)) % fala.size()]) if fala is Array else fala)
	return mgr.topics().add({"id": id, "fio": id, "label": rotulo.format(_campos(e).merged(mais)), "repeatable": true, "sobre": ["vida:%d" % int(e.vida)]})

# Uma pergunta de cada vez, a do que mais importa. `livre` = ele ainda aguenta assunto; item de
# missão se pergunta sempre
func menu(npc: VillagerNpc, ctx: Dictionary, usados: Dictionary, livre: bool) -> Array:
	var cabe := func(e: Dictionary) -> bool:
		var id := "heranca:onde:%d:%s" % [int(e.vida), ItemConfig.no_id(ItemConfig.chave(e.item))]
		if not (livre or bool(e.missao)) or usados.has(id):
			return false
		if str(e.sei) != "":            # já sabe onde está: só interessa quem está com ele
			return str(e.sei) == npc.def.id
		return npc.state.asked_today_n(id, int(ctx.today)) == 0 and (npc.def.village == str(e.vila) or str(e.dono) == npc.def.id or not _sabe(npc, "vida_acabou", int(e.vida)).is_empty())
	var l := Heranca.todas().filter(cabe)
	l = l.filter(func(e): return bool(e.missao)) + l.filter(func(e): return not bool(e.missao))
	return l.slice(0, 1).map(func(e): return _topico(npc, e, "onde", textos().jogador["onde" if str(e.sei) == "" else "volta"]))

# O que o jogador pode oferecer a quem está com o item
func _pedidos(npc: VillagerNpc, e: Dictionary, ctx: Dictionary, sem: Array) -> Array:
	var j: Dictionary = textos().jogador
	var out := [] if "pedir" in sem else [_topico(npc, e, "pedir", j.pedir)]
	if ctx.serve or bool(e.missao):
		out.append(_topico(npc, e, "comprar", j.comprar, {"preco": _preco(npc, e)}))
		var o := _oferta(e)
		if o != 0:
			out.append(_topico(npc, e, "trocar", j.trocar, {"oferta": ItemConfig.item_name(o).to_lower()}, ":%d" % o))
	if not "provar" in sem and _conheceu(npc, e).get("dias", 0) >= 2:
		out.append(_topico(npc, e, "provar", j.provar))
	out.append(_topico(npc, e, "deixa", j.deixa))
	return out.map(func(t): return t.id)

func _conheceu(npc: VillagerNpc, e: Dictionary) -> Dictionary:
	return npc.state.flags.get("conheceu", {}).get(str(int(e.vida)), {})

func _preco(npc: VillagerNpc, e: Dictionary) -> int:
	return maxi(1, roundi(Heranca.valor(ItemConfig.chave(e.item)) * int(e.qtd) * float(Relacoes.faixa(Relacoes.afeicao(mgr, npc.def)).preco)))

# O mais barato da bolsa que valha o mesmo, o que há na comum antes (0 = nada).
# É o tipo: se só há especial, a telinha pergunta qual
func _oferta(e: Dictionary) -> int:
	var preso := Heranca.de_missao()
	var vestido: Array = mgr.player.equip.values().map(ItemConfig.tipo)
	var vale := Heranca.valor(ItemConfig.chave(e.item)) * int(e.qtd)
	var l: Array = Heranca.bolsa(mgr.player).keys().map(ItemConfig.tipo).filter(func(t): return not is_same(t, ItemConfig.chave(e.item)) \
		and mgr.player.item_total(t) > 0 and not preso.has(t) and not t in vestido and Heranca.valor(t) >= vale)
	l.sort_custom(func(a, b):
		var falta_a: bool = mgr.player.item_count(a) == 0
		var falta_b: bool = mgr.player.item_count(b) == 0
		return Heranca.valor(a) < Heranca.valor(b) if falta_a == falta_b else falta_b)
	return 0 if l.is_empty() else l[0]

func vai_levar(fio: String) -> Dictionary:
	var p := fio.split(":")
	return {int(p[4]): 1} if p[1] == "trocar" else {}

func responde(npc: VillagerNpc, ctx: Dictionary, fio: String) -> Dictionary:
	var p := fio.split(":")
	var e := _acha(int(p[2]), ItemConfig.chave(p[3]))
	var voz := _voz(npc)
	var out := {"text": "", "next": [], "tipo": "fecha", "sobre": ["vida:" + p[2]]}
	if e.is_empty():      # já voltou para o jogador
		out.text = _diz(npc, voz.nao_sabe, {})
		return out
	var c := _campos(e)
	match p[1]:
		"onde":
			_onde(npc, ctx, e, voz, c, out)
		"deixa":
			out.gesto = str(textos().gestos.deixa).format(c)
		"pedir":
			_fecha(npc, ctx, e, "pediu", bool(e.missao) or float(ctx.afeicao) >= float(Heranca.dados().pede), voz.da, ["pedir"], c, out)
		"comprar":
			var falta := _preco(npc, e) - int(mgr.player.money)
			if falta > 0:
				out.gesto = str(textos().gestos.faltam).format({"n": falta})
				return out
			mgr.player.money -= _preco(npc, e)
			_fecha(npc, ctx, e, "comprou", true, voz.da, [], c, out)
		"trocar":
			_fecha(npc, ctx, e, "trocou", mgr.player.remove_item(int(p[4]), 1), voz.da, [], c, out)
		"provar":      # ninguém entende como o jogador sabe; a cidade fica sabendo que ele sabia
			var amigo: bool = int(_conheceu(npc, e).get("rel", 0)) >= int(Heranca.dados().amigo)
			mgr.record_event("estranhou", {"npc": npc.def.id}, npc.global_position, [npc.def.id])
			_fecha(npc, ctx, e, "provou", amigo, voz.prova, ["pedir", "provar"], c, out)
	return out

func _onde(npc: VillagerNpc, ctx: Dictionary, e: Dictionary, voz: Dictionary, c: Dictionary, out: Dictionary) -> void:
	var tem := func(l: Array) -> bool: return l.any(func(i): return is_same(ItemConfig.chave(i), ItemConfig.chave(e.item)))
	var dono := mgr.def_of(str(e.dono)) if str(e.dono) != "" else null
	if dono == npc.def:
		out.text = _diz(npc, voz.tem, c)
		out.next = _pedidos(npc, e, ctx, [])
		_soube(npc, e, npc.def.id)
	elif dono and _sabe(npc, "herdou", int(e.vida)).any(func(ev): return str(ev.data.npc) == dono.id and tem.call(ev.data.itens)):
		var longe: bool = dono.village != npc.def.village
		out.text = _diz(npc, voz.sabe, c.merged({"dono": dono.display_name + (", de " + VillageConfig.display_name(dono.village) if longe else "")}))
		if longe:      # de quem é da vila, o nome já fica pela fala (NpcManager.perceive)
			GameData.known_people[dono.id] = {"day": int(ctx.today), "from": npc.def.id}.merged(GameData.known_people.get(dono.id, {})).merged({"name": true}, true)
		_soube(npc, e, dono.id)
	elif dono == null and _sabe(npc, "vida_acabou", int(e.vida)).any(func(ev): return tem.call(ev.data.faltou)):
		out.text = _diz(npc, voz.sumiu, c)
		_soube(npc, e, "?")
	else:
		out.text = _diz(npc, voz.nao_sabe, c)

func _soube(npc: VillagerNpc, e: Dictionary, de_quem: String) -> void:
	if str(e.sei) != de_quem:
		e.sei = de_quem
		PlayerLog.add("paradeiro", ItemConfig.registro(e.item).merged({"npc": npc.def.id, "dono": de_quem}))

func _fecha(npc: VillagerNpc, ctx: Dictionary, e: Dictionary, como: String, deu: bool, fala, sem: Array, c: Dictionary, out: Dictionary) -> void:
	out.text = _diz(npc, fala if deu else _voz(npc).nao, c)
	if deu:
		out.tipo = "combinado" if como == "trocou" else "fecha"
		Heranca.devolve(mgr, e, npc, como)
	else:
		out.next = _pedidos(npc, e, ctx, sem)
