extends RefCounted
class_name DialogueBonds
# Como um NPC fala de quem é ligado a ele (NpcDef.bonds). Textos e lembranças em
# data/dialogue/lacos.json; quem é ligado a quem, em data/world/lacos.json.
# O que fica gravado, no NPC que falou (NpcState.flags):
#   laco[outro] = {"mem": [lembranças que já contou], "sabe": já disse quem é}
# e no diário do jogador (PlayerLog): "laco" quando fica sabendo quem é de quem,
# "lembranca" a cada versão ouvida. É daí que nascem as perguntas.

const ORDEM := ["casal", "filho", "pai", "irmão", "ex", "amigo", "sócio", "rival"]
const PRIMEIRO := ["quem", "tempo", "como", "onde", "saudade"]      # o que se pergunta, nesta ordem

var fluxo                          # DialogueFlow (sem tipo: um usa o outro)
var mgr: NpcManager
var dados: Dictionary = {}

func _init(fl) -> void:
	fluxo = fl
	mgr = fl.mgr
	dados = DialogueTopics._read(NpcBonds.TEXTOS)
	for k in dados.tipos:
		for q in ["tempo", "como"]:
			if dados.tipos[k].has(q):
				dados.tipos[k][q].r = DialogueFlow._variantes(dados.tipos[k][q].r)
	for q in dados.geral:
		if dados.geral[q] is Array:
			dados.geral[q] = DialogueFlow._variantes(dados.geral[q])
			continue
		for campo in ["r", "aqui", "fora"]:
			if dados.geral[q].has(campo):
				dados.geral[q][campo] = DialogueFlow._variantes(dados.geral[q][campo])

# O laço deste NPC com `id`, se for dos que têm texto ({} = nenhum)
func laco(npc: VillagerNpc, id: String) -> Dictionary:
	var b = npc.def.bonds.get(id, {})
	return b if b is Dictionary and b.has("mem") else {}

# Como ele chama a outra pessoa sem dizer o nome: "minha mulher"
func chama(quem: NpcDef, outro: NpcDef) -> String:
	var b = quem.bonds.get(outro.id, "")
	var kind := str(b.get("kind", "")) if b is Dictionary else str(b)
	return str(dados.tipos[kind].chama[int(outro.sex == "f")]) if dados.tipos.has(kind) else ""

func contou(npc: VillagerNpc, id: String) -> Dictionary:
	return npc.state.flags.get("laco", {}).get(id, {"mem": [], "sabe": false})

func _anota(npc: VillagerNpc, id: String, mem: String, sabe := false) -> void:
	var c := contou(npc, id)
	if mem != "":
		c.mem.append(mem)
		PlayerLog.add("lembranca", {"npc": npc.def.id, "other": id, "mem": mem})
	if sabe:
		c.sabe = true
		PlayerLog.add("laco", {"npc": npc.def.id, "other": id, "kind": laco(npc, id).kind})
	var todos: Dictionary = npc.state.flags.get("laco", {})
	todos[id] = c
	npc.state.flags["laco"] = todos

# O jogador sabe que estes dois são ligados: um dos dois já disse quem o outro é
func _sabe(npc: VillagerNpc, id: String) -> bool:
	return bool(contou(npc, id).sabe) or bool(mgr.state(id).flags.get("laco", {}).get(npc.def.id, {}).get("sabe", false))

# Pelo vínculo; pelo nome, só quando o jogador já sabe de quem se trata (ou acabou de dizer: `dito`)
func texto(npc: VillagerNpc, d: NpcDef, s: String, mais := {}, dito := false) -> String:
	var a := d.article()
	var nome := dito or mgr.knows_name(d.id) and _sabe(npc, d.id)
	var dele := chama(npc.def, d)
	var com := a + " " + (d.display_name if nome else dele)
	if not nome and dele.begins_with("um"):
		com = dele
	var teu := a + " " + (d.display_name if nome else str(dados.tipos[laco(npc, d.id).kind].get("chama_teu", [dele, dele])[int(a == "a")]).replace("meu ", "seu ").replace("minha ", "sua "))
	var do := "d" + com if com.begins_with(a + " ") else "de " + com
	var ao := ("ao" + com.substr(1) if a == "o" else "à" + com.substr(1)) if com.begins_with(a + " ") else "a " + com
	var ele := "ela" if a == "a" else "ele"
	return s.format({"outro": com, "Outro": com[0].to_upper() + com.substr(1), "do_outro": do, "ao_outro": ao,
		"teu": teu, "Teu": teu[0].to_upper() + teu.substr(1), "ele": ele, "Ele": ele.capitalize(), "dele": "d" + ele, "x": a,
		"anos": laco(npc, d.id).get("desde", 0), "nome": d.display_name, "oficio": a + " " + d.role_label.to_lower(),
		"lugar": VillageConfig.display_name(d.village)}.merged(mais))

func _lembranca(kind: String, id: String) -> Dictionary:
	for k in [kind, "filho"]:      # pai e filho dividem as mesmas lembranças
		for m in dados.lembrancas.get(k, []):
			if m.id == id:
				return m
	return {}

# ─── Ele puxa o assunto ──────────────────────────────────────────────────────

# Um dia a vida dele, outro dia a gente dele: fala de alguém quando já contou mais
# da própria história do que dos outros (ou quando a história acabou)
func materia(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	var fl: Dictionary = npc.state.flags
	if bool(ctx.talked_today):
		return {}
	var ditas: int = fl.get("viuvo", []).size()
	for id in fl.get("laco", {}):
		ditas += fl.laco[id].mem.size()
	var capitulos := 0
	for h in fl.get("historia", {}).values():
		capitulos += int(h.cap)
	if ditas >= capitulos and not fluxo.capitulo(npc, ctx).is_empty():
		return {}
	var best := {}
	for id in npc.def.bonds:
		var l := laco(npc, id)
		var d := mgr.def_of(id)
		if l.is_empty() or d == null:
			continue
		if not mgr.is_alive(id):
			var s := _falta(npc, d, ctx)
			if not s.is_empty():
				return s
			continue
		var c: Array = contou(npc, id).mem
		var resta: Array = l.mem.filter(func(m): return not m in c)
		var nota := [c.size(), ORDEM.find(l.kind)]
		if not resta.is_empty() and (best.is_empty() or nota < best.nota):
			best = {"nota": nota, "d": d, "m": _lembranca(l.kind, resta[0]), "l": l}
	if npc.def.viuvo and (best.is_empty() or best.nota[0] > fl.get("viuvo", []).size()):
		var v: Dictionary = fluxo.escolhe(dados.geral.viuvo.filter(func(x): return not x.text in fl.get("viuvo", [])), ctx, npc)
		if not v.is_empty():
			fl["viuvo"] = fl.get("viuvo", []) + [v.text]
			return {"text": v.text, "next": [], "tipo": v.v.tipo, "sobre": ["familia"]}
	if best.is_empty():
		return {}
	var t := texto(npc, best.d, best.m[best.l.lado])
	_anota(npc, best.d.id, best.m.id)
	return {"text": t, "next": _pergunta(npc, best.d), "tipo": best.m.tipo, "sobre": _sobre(best.d, best.l)}

func _sobre(d: NpcDef, l: Dictionary) -> Array:
	return [d.id] + (["familia"] if l.kind in ["casal", "filho", "pai", "irmão"] else [])

# Passado o luto, a falta aparece uma vez
func _falta(npc: VillagerNpc, d: NpcDef, ctx: Dictionary) -> Dictionary:
	if npc.state.flags.get("falta", "") == d.id or not mgr.knows_death(npc, d) or mgr.grief(npc) != null:
		return {}
	npc.state.flags["falta"] = d.id
	var e: Dictionary = fluxo.escolhe(dados.geral.falta, ctx, npc)
	return {"text": texto(npc, d, e.text), "next": [], "tipo": e.v.tipo, "sobre": [d.id]}

# ─── O jogador pergunta ──────────────────────────────────────────────────────

func _topico(npc: VillagerNpc, d: NpcDef, q: String, fala: String, mem := "", mais := {}) -> Dictionary:
	var id := "laco:%s:%s" % [q, d.id] + (":" + mem if mem != "" else "")
	return mgr.topics().add({"id": id, "fio": id, "label": texto(npc, d, fala, mais), "sobre": [d.id]})

# A próxima coisa a perguntar sobre quem ele acabou de citar
func _pergunta(npc: VillagerNpc, d: NpcDef, menos := "") -> Array:
	var l := laco(npc, d.id)
	for q in PRIMEIRO:
		if q == menos or npc.state.asked.has("laco:%s:%s" % [q, d.id]) or q == "quem" and _sabe(npc, d.id) \
				or q == "onde" and d.village != npc.def.village or q == "saudade" and d.village == npc.def.village:
			continue
		var fonte: Dictionary = dados.tipos[l.kind] if q in ["tempo", "como"] else dados.geral
		return [_topico(npc, d, q, fonte[q].fala).id]
	return []

# O que o jogador pode puxar por já ter ouvido o outro lado (um assunto por vez)
func menu(npc: VillagerNpc, ctx: Dictionary) -> Array:
	var perguntou: bool = npc.def.bonds.keys().any(func(id): return npc.state.asked_today_n("laco:vai:" + str(id), int(ctx.today)) > 0)
	for id in npc.def.bonds:
		var l := laco(npc, id)
		var d := mgr.def_of(id)
		if l.is_empty() or d == null or not mgr.is_alive(id) or not _sabe(npc, id):
			continue
		var de_la: Array = mgr.state(id).flags.get("laco", {}).get(npc.def.id, {}).get("mem", [])
		for m in l.mem:
			var x := _lembranca(l.kind, m)
			if x.has("segredo") or not m in de_la:
				continue
			var q := "teima" if m in contou(npc, id).mem else "contou"
			if not npc.state.asked.has("laco:%s:%s:%s" % [q, id, m]) and not npc.state.asked.has("laco:contou:%s:%s" % [id, m]):
				return [_topico(npc, d, q, dados.geral[q].fala, m, {"assunto": x.nome})]
		if not perguntou and not contou(npc, id).mem.is_empty():
			return [mgr.topics().add(_topico(npc, d, "vai", dados.geral.vai.fala).merged({"so_vazio": true, "repeatable": true}))]
	return []

func responde(npc: VillagerNpc, ctx: Dictionary, fio: String) -> Dictionary:
	var p := fio.split(":")
	var q := p[1]
	var d := mgr.def_of(p[2])
	var l := laco(npc, d.id)
	var out := {"text": "", "next": [], "tipo": "fecha", "sobre": _sobre(d, l)}
	if q == "onde":
		var onde := mgr._person_where_entry(npc, d.id, ctx)
		out.text = str(onde.text) if mgr.knows_name(d.id) else str(onde.text).replace(d.display_name, texto(npc, d, "{Outro}"))
		out.tipo = onde.tipo
		npc.state.mark_asked("ask_about:" + d.id, int(ctx.today))
		return out
	var fonte: Dictionary = dados.tipos[l.kind] if q in ["tempo", "como"] else dados.geral
	var lista: Array = fonte[q].get("r", fonte[q].get("aqui" if d.village == npc.def.village else "fora"))
	var velho := "eu" if npc.def.age >= d.age else "outro"
	lista = lista.filter(func(v): return int(l.desde) >= int(v.get("anos_min", 0)) and str(v.get("velho", velho)) == velho)
	var e: Dictionary = fluxo.escolhe(lista, ctx, npc)
	var fala := str(e.text)
	out.tipo = e.v.get("tipo", "fecha")
	if q == "contou":
		var m := _lembranca(l.kind, p[3])
		fala += " " + str(m[l.lado])
		out.tipo = m.tipo
		_anota(npc, d.id, p[3])
	out.text = texto(npc, d, fala)
	if q == "quem":
		_anota(npc, d.id, "", true)
		GameData.known_people[d.id] = {"day": mgr.day_number(), "from": npc.def.id, "name": true}.merged(GameData.known_people.get(d.id, {}))
		GameData.known_people[d.id]["name"] = true
	if q in PRIMEIRO or q == "vai":
		out.next = _pergunta(npc, d, q)
	return out

# ─── O que o jogador fez, visto por quem é ligado à outra pessoa ─────────────

# Aconteceu com a gente dele, ou foi a gente dele que viu e veio contar ({} = nenhum dos dois)
func feito(npc: VillagerNpc, ev: Dictionary, viu: bool, reps: Dictionary) -> Dictionary:
	var alvo := str(ev.data.get("npc", ""))
	var tipo := str(ev.type)
	var achou := {}
	var d: NpcDef = null
	if not laco(npc, alvo).is_empty():
		d = mgr.def_of(alvo)
		achou["r"] = dados.feitos.aconteceu.get(tipo, dados.feitos.aconteceu.get("%s:%s" % [tipo, ev.data.get("reason", "")]))
	elif not viu:
		for id in npc.def.bonds:
			if id in ev.get("w", []) and not laco(npc, id).is_empty() and mgr.is_alive(id):
				d = mgr.def_of(id)
				achou["r"] = dados.feitos.contou.get(tipo)
				break
	if d == null or achou.r == null:
		return {}
	var t := texto(npc, d, mgr.fresh_text(npc, achou.r[0]))
	return {} if reps.keys().any(func(k): return reps[k] == "" and t.contains(k)) else {"text": t, "tipo": achou.r[1]}

func perda(npc: VillagerNpc, d: NpcDef) -> Dictionary:
	var l := laco(npc, d.id)
	return {} if l.is_empty() else {"text": texto(npc, d, mgr.fresh_text(npc, dados.perdas[l.kind])), "tipo": "luto"}
