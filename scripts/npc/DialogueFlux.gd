extends RefCounted
class_name DialogueFlux
# O tema do Fluxo na conversa (data/dialogue/fluxo.json). Entra pelos dois lados:
#   lenda     o NPC toca no assunto por um motivo dele (viu, sentiu, ouviu falar)
#   pergunta  o jogador puxa, com frase que nasce do que ele descobriu (Discovery)
# Quem ouve responde pela `visao` dele, que sai da profissão, do povo, da idade e
# do jeito. Ninguém sabe tudo, e a maioria não sabe nada.
# Antes da primeira descoberta não existe pergunta nem resposta sobre o Fluxo.

const ARQUIVO := "res://data/dialogue/fluxo.json"

var fio                            # DialogueFlow (sem tipo: um usa o outro)
var dados: Dictionary = {}
var _visoes := {}                  # id do NPC -> visão

func _init(fl, topicos: DialogueTopics) -> void:
	fio = fl
	dados = DialogueTopics._read(ARQUIVO)
	for a in dados.assuntos:
		fio._carrega_assunto(a, topicos)
	for l in dados.lendas:
		l.puxa = DialogueFlow._variantes(l.puxa)
		l.reage = fio._opcoes(l.reage, "lenda:" + str(l.id), {"sobre": l.sobre}, topicos)
	dados.estranha.text = DialogueFlow._variantes(dados.estranha.text)
	dados.estranha.next = fio._opcoes(dados.estranha.next, "estranha", {}, topicos)

# De onde este NPC olha para o assunto: sempre a mesma para a mesma pessoa
func visao(d: NpcDef) -> String:
	if not _visoes.has(d.id):
		var env := {"role": d.role, "species": d.species, "knowledge": Array(d.knowledge), "age_group": d.age_group(), "jeito": d.jeito()}
		for v in dados.visoes:
			if absi(hash(d.id + str(v.id))) % 100 < float(v.get("parte", 1.0)) * 100.0 and v.quem.any(func(q): return DialogueRules.check(q, env)):
				_visoes[d.id] = str(v.id)
				break
	return _visoes[d.id]

func contexto(d: NpcDef, ctx: Dictionary) -> void:
	ctx["visao"] = visao(d)
	ctx["povo"] = str(dados.povos.keys().filter(func(p): return d.species in dados.povos[p]).pop_front())
	ctx["versoes"] = Discovery.versoes("ruptura")

# O que o jogador pode puxar com ele agora: uma pergunta de cada vez
func pergunta(npc: VillagerNpc, ctx: Dictionary) -> Array:
	for a in dados.assuntos:
		if fio._cabe(a, npc, ctx) and DialogueRules.check(a.base, ctx):
			var t: Dictionary = fio._camada(npc, ctx, a)
			if not t.is_empty():
				return [t]
	return []

# O que ele solta por conta própria. Cada lenda sai uma vez, na boca de um só, e
# há dias entre uma e outra; a que saiu antes da descoberta pode voltar depois.
func lenda(npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	var fase := "antes" if ctx.fluxo.is_empty() else "depois"
	var ditas: Dictionary = GameData.world_flags.get("lendas", {})
	var ultimo := 1 if ditas.is_empty() else int(ditas.values().max())
	if bool(ctx.talked_today) or int(ctx.today) - ultimo < int(dados.intervalo[fase]):
		return {}
	var cabem: Array = dados.lendas.filter(func(l): return not ditas.has("%s:%s" % [fase, l.id]) and DialogueRules.check(l.quem, ctx))
	if cabem.is_empty():
		return {}
	# o que é com o jogador vem primeiro; do resto, cada pessoa guarda a sua
	var l: Dictionary = cabem[0 if cabem[0].has("primeiro") else absi(hash(npc.def.id)) % cabem.size()]
	ditas["%s:%s" % [fase, l.id]] = int(ctx.today)
	GameData.world_flags["lendas"] = ditas
	return {"text": fio._texto(l.puxa, ctx, npc), "next": l.reage, "tipo": l.tipo, "sobre": l.sobre}

# O jogador lembra de outra vida; para o NPC, um estranho perguntou de uma coisa
# da vila dele que ninguém lhe contou. Ele estranha antes de responder, uma vez.
func estranha(npc: VillagerNpc, ctx: Dictionary, t: Dictionary) -> Dictionary:
	if GameData.life == 1 or not t.has("base"):
		return {}
	var conds := [t.base]
	if t.label is Array:
		conds.append(fio.fixo(t.label, ctx, npc).when)
	var ja: Array = npc.state.flags.get("estranhou", [])
	for c in conds:
		for id in c.get("knows", []) + c.get("descobriu", []) + c.get("intriga", []):
			if not id in ja and Discovery.de_outra_vida(id) and _lugar(id) == npc.def.village:
				npc.state.flags["estranhou"] = ja + [id]
				npc.state.trust = maxi(npc.state.trust - 3, 0)
				fio.mgr.record_event("estranhou", {"npc": npc.def.id, "about": id}, npc.global_position, [npc.def.id])
				var e: Dictionary = dados.estranha
				return {"text": fio._texto(e.text, ctx, npc), "next": e.next, "tipo": e.tipo, "sobre": t.get("sobre", [])}
	return {}

func _lugar(id: String) -> String:
	var duvida: Dictionary = Discovery.dados().curiosidade.get(id, {}).get("ver", {})
	return str(Discovery.dados().descoberta.get(id, {}).get("lugar", fio.mgr.topics().facts.get(id, {}).get("village", duvida.get("at", ""))))
