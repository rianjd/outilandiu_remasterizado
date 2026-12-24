extends RefCounted
class_name DialogueRecados
# Levar um recado entre duas pessoas que se conhecem (docs/systems/RELACOES_NO_JOGO.md). Todo recado
# tem uma parte ruim; na entrega o jogador conta tudo, só a parte boa, ou outra coisa. Textos em
# data/dialogue/lacos.json ("recados"), números em data/world/boatos.json ("recado").
# world_flags.recados {quem mandou: {para, id, dia, como}}: como = "" no caminho, tudo, boa, outra;
# dia = quando foi pego, e depois quando foi entregue. NpcState.flags.recado_dia: não pede toda hora;
# flags.recado {com, como}: o que esta pessoa ainda tem a dizer ao jogador sobre isso.

var fluxo                          # DialogueFlow (sem tipo: um usa o outro)
var mgr: NpcManager
var textos: Dictionary

func _init(fl) -> void:
	fluxo = fl
	mgr = fl.mgr
	textos = fl.lacos.dados.recados

static func regras() -> Dictionary:
	return WorldMemory.rules().recado

static func abertos() -> Dictionary:
	if not GameData.world_flags.has("recados"):
		GameData.world_flags["recados"] = {}
	return GameData.world_flags.recados

func _texto(id: String) -> Dictionary:
	return textos.textos.filter(func(t): return t.id == id)[0]

# Depois do pedido, os dois já disseram o nome da pessoa
func _fala(npc: VillagerNpc, outro: NpcDef, lista, nome := true) -> String:
	var e: Dictionary = fluxo.escolhe(DialogueFlow._variantes(lista if lista is Array else [lista]), mgr.context(npc), npc)
	return fluxo.lacos.texto(npc, outro, str(e.text), {}, nome)

func _topico(npc: VillagerNpc, outro: NpcDef, q: String, fala: String) -> Dictionary:
	var id := "recado:%s:%s" % [q, outro.id]
	return mgr.topics().add({"id": id, "fio": id, "label": fluxo.lacos.texto(npc, outro, fala, {}, true), "repeatable": true, "sobre": [outro.id]})

func _da(npc: VillagerNpc, fx: Dictionary) -> void:
	npc.state.relation_to_player += int(fx.relation)
	npc.state.trust = clampi(npc.state.trust + int(fx.trust), 0, 100)
	mgr.commit(npc.state)

# ─── Quem manda ──────────────────────────────────────────────────────────────

# De vez em quando, quem já conversou com o jogador pede: {d: a quem, t: o recado} ou {}
func tem(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	var r := regras()
	var hoje := int(ctx.today)
	if ctx.talk_days < r.conversas or bool(ctx.talked_today) or abertos().has(npc.def.id) or abertos().values().filter(func(x): return x.como == "").size() >= int(r.ao_todo) \
			or hoje - int(npc.state.flags.get("recado_dia", -99)) < int(r.espera):
		return {}
	var out := []
	for id in npc.def.bonds:
		var l: Dictionary = fluxo.lacos.laco(npc, id)
		var d := mgr.def_of(id)
		if l.is_empty() or d == null or not mgr.is_alive(id) or d.building != "" and d.building == npc.def.building:
			continue
		var par := [Relacoes.canon(npc.def.species), Relacoes.canon(d.species)]
		var cabe: Array = textos.textos.filter(func(t): return l.kind in t.laco and t.get("so", par) == par and (d.village != npc.def.village or not t.get("fora", false)))
		var proprios := cabe.filter(func(t): return t.has("so"))      # o que é só destes dois vem antes
		for t in (proprios if not proprios.is_empty() else cabe):
			out.append({"d": d, "t": t})
	return {} if out.is_empty() else out[absi(hash(npc.def.id + str(hoje))) % out.size()]

func pede(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	var x := tem(npc, ctx)
	if x.is_empty():
		return {}
	npc.state.flags["recado_dia"] = int(ctx.today)
	return {"text": _fala(npc, x.d, textos.pede, false), "tipo": "pergunta_recado", "sobre": [x.d.id],
		"next": [_topico(npc, x.d, "levo:" + x.t.id, textos.levo.fala).id, _topico(npc, x.d, "nao:", textos.nao.fala).id]}

# O que ficou por dizer: obrigado, ou a cobrança de quem descobriu
func cobra(npc: VillagerNpc, _ctx: Dictionary) -> Dictionary:
	var c: Dictionary = npc.state.flags.get("recado", {})
	npc.state.flags.erase("recado")
	var d := mgr.def_of(str(c.get("com", "")))
	if d == null:
		return {}
	if c.como == "tudo":
		_da(npc, regras().agradece)
		return {"text": _fala(npc, d, textos.soube), "next": [], "tipo": "agradece", "sobre": [d.id]}
	return {"text": _fala(npc, d, textos["cobra_" + str(c.papel)][c.como]), "next": [], "tipo": "acusacao", "sobre": [d.id]}

# ─── Quem recebe ─────────────────────────────────────────────────────────────

# Entregar nunca é negado: nem a pressa dele nem a má vontade com quem é de fora
func menu(npc: VillagerNpc) -> Array:
	var de: Array = abertos().keys().filter(func(id): return abertos()[id].para == npc.def.id and abertos()[id].como == "" and mgr.def_of(id) != null)
	return de.slice(0, 1).map(func(id): return _topico(npc, mgr.def_of(id), "trago", textos.trago.fala))

func responde(npc: VillagerNpc, ctx: Dictionary, fio: String) -> Dictionary:
	var p := fio.split(":")
	var d := mgr.def_of(p[-1])
	var out := {"text": "", "next": [], "tipo": "fecha", "sobre": [d.id]}
	match p[1]:
		"levo":
			abertos()[npc.def.id] = {"para": d.id, "id": p[2], "dia": int(ctx.today), "como": ""}
			out.text = _fala(npc, d, _texto(p[2]).diz, false) + " " + _fala(npc, d, textos.levo.r)
			GameData.known_people[d.id] = {"day": int(ctx.today), "from": npc.def.id}.merged(GameData.known_people.get(d.id, {})).merged({"name": true}, true)
			GameData.known_people[npc.def.id] = {"day": int(ctx.today), "from": "met"}.merged(GameData.known_people.get(npc.def.id, {})).merged({"name": true}, true)
			out.tipo = "combinado"
			PlayerLog.add("recado_pego", {"npc": npc.def.id, "other": d.id})
		"trago":
			var t := _texto(abertos()[d.id].id)
			out.text = _fala(npc, d, textos.trago.r)
			out.tipo = "pergunta_recado"
			out.next = ["tudo", "boa", "outra"].map(func(q): return _topico(npc, d, q, t[q]).id) + [_topico(npc, d, "cala", textos.cala.fala).id]
		"nao", "cala":
			out.text = _fala(npc, d, textos[p[1]].r, p[1] == "cala")
		_:
			var r: Dictionary = abertos()[d.id]
			r.como = p[1]
			r.dia = int(ctx.today)
			out.text = _fala(npc, d, _texto(r.id)["r_" + p[1]])
			out.tipo = "agradece"
			_da(npc, regras()[p[1]])
			PlayerLog.add("recado", {"npc": npc.def.id, "de": d.id, "como": p[1]})
	return out

# ─── Os dois se falam ────────────────────────────────────────────────────────

# Uma vez por dia: o recado inteiro volta como obrigado; o torto, e o que nunca chegou, aparecem
func confere(hoje: int) -> void:
	for de in abertos().keys():
		var r: Dictionary = abertos()[de]
		var a := mgr.def_of(de)
		var b := mgr.def_of(str(r.para))
		if a == null or b == null or not mgr.is_alive(de) or not mgr.is_alive(b.id):
			abertos().erase(de)
			continue
		var passou := hoje - int(r.dia)
		if passou < int(regras().prazo if r.como == "" else regras().descobre[int(a.village != b.village)]):
			continue
		abertos().erase(de)
		var como: String = r.como if r.como != "" else "sumiu"
		_deve(a, b, como, "mandou")
		if como != "tudo":
			_deve(b, a, como, "recebeu")
			mgr.record_event("recado_torto", {"npc": b.id, "de": a.id, "como": como, "village": b.village}, mgr._village(b.village).center, [a.id, b.id], true)

func _deve(d: NpcDef, com: NpcDef, como: String, papel: String) -> void:
	var s := mgr.state(d.id)
	s.flags["recado"] = {"com": com.id, "como": como, "papel": papel}
	var fx: Dictionary = regras().torto.get(como, {"relation": 0, "trust": 0})
	s.relation_to_player += int(fx.relation)
	s.trust = clampi(s.trust + int(fx.trust), 0, 100)
	mgr.commit(s)
