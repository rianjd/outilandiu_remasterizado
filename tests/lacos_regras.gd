extends "res://tests/memoria_regras.gd"
# Casais, famílias e amigos: valem dos dois lados, dividem a casa, falam um do
# outro pelo vínculo, contam a mesma lembrança cada um do seu jeito e um fica
# sabendo pelo outro. Chamado pelo smoke.

func regras() -> Array:
	return [casa, vinculo, duas_versoes, noticia, perda]

# O primeiro par deste tipo que não tem missão nem outro assunto na frente
func par(kind: String) -> Array:
	for l in DialogueTopics._read(NpcBonds.ARQUIVO).lacos:
		if l.kind == kind and mgr.def_of(l.a).village == mgr.def_of(l.b).village:
			var v := mgr.villages[mgr.def_of(l.a).village].center as Vector2
			var a := mgr.force_spawn(mgr.def_of(l.a), v)
			return [a, mgr.force_spawn(mgr.def_of(l.b), v), l]
	return []

func pergunta(n: VillagerNpc, q: String, id: String) -> Dictionary:
	return mgr.run_topic(n, "laco:%s:%s" % [q, id])

func casa() -> void:
	var soltos := []
	var longe := []
	for l in DialogueTopics._read(NpcBonds.ARQUIVO).lacos:
		var a := mgr.def_of(l.a)
		var b := mgr.def_of(l.b)
		if a == null or b == null or not a.bonds.has(b.id) or not b.bonds.has(a.id):
			soltos.append(l)
		elif bool(l.get("mora", false)) and a.building != b.building:
			longe.append(l)
	ck.call("laços: valem dos dois lados, com gente que existe", soltos.is_empty(), soltos.slice(0, 3))
	ck.call("laços: quem mora junto tem a mesma casa", longe.is_empty(), longe.slice(0, 3))
	var cheias: Array = mgr.buildings.values().filter(func(b): return b.use in NpcManager.HOME_USES and b.residents.size() > b.cap)
	ck.call("laços: ninguém sem casa, nenhuma casa além das vagas", cheias.is_empty(), cheias.map(func(b): return b.id))
	var c: Array = par("casal")
	var h := func(n): return mgr.block_for(n.def, 21.0)
	var volta: Array = c[0].def.places.village
	ck.call("laços: o casal passeia junto, a mesma volta", volta == c[1].def.places.village and volta.size() > 1
		and c[0].def.ponto(volta.size()) == c[1].def.ponto(volta.size()), h.call(c[0]))
	# numa cidade grande, quem mora longe não larga a rua às 10h para um almoço ao meio-dia
	var cedo: Array = mgr.living("tharion").filter(func(d): return d.role == "villager" and mgr.block_for(d, 10.0).location == "home")
	ck.call("rotina: às 10h a capital está na rua", cedo.size() <= 3, cedo.map(func(d): return d.id))

# Fala pelo vínculo; o nome só depois que o jogador sabe quem é
func vinculo() -> void:
	var c := par("casal")
	var n: VillagerNpc = c[0]
	var outro: NpcDef = c[1].def
	n.state.flags["historia"] = {"x": {"cap": 1, "dia": -1}}
	var m := mgr.flow.lacos.materia(n, mgr.context(n))
	var dele := "minha mulher" if outro.sex == "f" else "meu marido"
	ck.call("laços: cita pelo vínculo, sem o nome", str(m.text).to_lower().contains(dele) and not str(m.text).contains(outro.display_name), m.text)
	ck.call("laços: dá para perguntar quem é", m.next.size() == 1 and str(m.next[0]).begins_with("laco:quem"), m.next)
	var ops: Array = mgr.options_for(n, m.next, {"usados": {}, "assuntos": 1, "fala": m})
	ck.call("laços: além da pergunta, dá para responder à fala", ops.size() >= 3 and str(ops[1].id).begins_with("t:"), ops.map(func(t): return t.id))
	var r := pergunta(n, "quem", outro.id)
	ck.call("laços: ele diz o nome e o ofício", str(r.text).contains(outro.display_name) and mgr.knows_name(outro.id), r.text)
	ck.call("laços: dali em diante, o nome basta", mgr.flow.lacos.texto(n, outro, "{Outro}") == outro.article().to_upper() + " " + outro.display_name)
	ck.call("laços: quem é não se pergunta de novo", not str(r.next[0]).begins_with("laco:quem"), r.next)
	r = mgr.flow.lacos.responde(n, mgr.context(n), "laco:onde:" + outro.id)
	ck.call("laços: sabe dizer onde a pessoa está", str(r.text).contains(outro.display_name), r.text)

# Ouviu de um, puxa com o outro: a mesma lembrança, outra versão
func duas_versoes() -> void:
	var c := par("casal")
	var a: VillagerNpc = c[0]
	var b: VillagerNpc = c[1]
	var l: Array = c[2].mem.filter(func(m): return not mgr.flow.lacos._lembranca("casal", m).has("segredo"))
	ck.call("laços: sem ter ouvido, não há o que puxar", mgr.flow.lacos.menu(b, mgr.context(b)).is_empty())
	mgr.flow.lacos._anota(a, b.def.id, l[0])
	ck.call("laços: sem saber de quem se fala, também não", mgr.flow.lacos.menu(b, mgr.context(b)).is_empty())
	pergunta(a, "quem", b.def.id)
	var t: Array = mgr.flow.lacos.menu(b, mgr.context(b))
	ck.call("laços: ouviu de um, pode puxar com o outro", t.size() == 1 and str(t[0].id).begins_with("laco:contou"), t)
	var x: Dictionary = mgr.flow.lacos._lembranca("casal", l[0])
	var r := mgr.run_topic(b, str(t[0].id))
	ck.call("laços: ele conta a versão dele", str(r.text).contains(mgr.fala(b, mgr.flow.lacos.texto(b, a.def, x.b))), r.text)
	ck.call("laços: contado, não volta como novo", not mgr.flow.lacos.menu(b, mgr.context(b)).any(func(o): return str(o.id).ends_with(":" + l[0])))
	t = mgr.flow.lacos.menu(a, mgr.context(a))
	ck.call("laços: com as duas versões, dá para cutucar o primeiro", t.size() == 1 and str(t[0].id).begins_with("laco:teima"), t)

# Um conta ao outro o que o jogador fez, e isso leva tempo
func noticia() -> void:
	var c := par("casal")
	var a: VillagerNpc = c[0]
	var b: VillagerNpc = c[1]
	dia(10, 9.0)
	WorldMemory.record("helped", {"npc": a.def.id}, a.global_position, 10, 9.0, [a.def.id])
	ck.call("laços: na hora, o outro ainda não sabe", mgr.memory_remark(b) == "")
	dia(10, 14.0)
	var t := mgr.memory_remark(b)
	var dele := "minha mulher" if a.def.sex == "f" else "meu marido"
	ck.call("laços: horas depois agradece pela gente dele", t.to_lower().contains(dele) and mgr.dito.tipo == "agradece", t)
	dia(11, 9.0)
	WorldMemory.record("kill", {"enemy": "ogre"}, a.global_position, 11, 9.0, [a.def.id])
	dia(11, 14.0)
	t = mgr.memory_remark(b)
	ck.call("laços: conta que foi o outro que viu", t.to_lower().contains(dele) and mgr.dito.tipo == "parabens", t)

func perda() -> void:
	var c := par("casal")
	var a: VillagerNpc = c[0]
	var b: VillagerNpc = c[1]
	dia(10, 9.0)
	a.state.alive = false
	a.state.flags["died_at"] = mgr.abs_hour()
	WorldMemory.record("npc_dead", {"npc": a.def.id}, a.global_position, 10, 9.0, [b.def.id])
	dia(10, 20.0)
	var dele := "minha mulher" if a.def.sex == "f" else "meu marido"
	var t := mgr.personal_remark(b)
	ck.call("laços: perdeu alguém, o luto é por aquela pessoa", mgr.dito.get("tipo", "") == "luto" and (t.to_lower().contains(dele) or t.contains("dois pratos")), t)
	ck.call("laços: de quem morreu ninguém conta caso como se estivesse vivo", mgr.flow.lacos.materia(b, mgr.context(b)).get("sobre", []).all(func(s): return s != a.def.id))
