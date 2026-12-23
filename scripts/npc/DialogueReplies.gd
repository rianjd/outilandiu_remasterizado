extends RefCounted
class_name DialogueReplies
# A ligação entre uma fala e a próxima. Toda fala do NPC tem `tipo` (parabéns,
# queixa, pergunta de nome...) e `sobre` (pessoas, lugares, temas): dado da fala,
# nunca adivinhado pelo texto. Em respostas.json:
#   tipos     o que o jogador pode responder a cada tipo; `sobre` numa resposta =
#             só serve se a fala é sobre aquilo; `guarda` = o NPC se lembra depois
#   devolve   a pergunta que o NPC faz de volta quando o assunto esfria
#   pontes    como se troca de assunto: mesma pessoa, tema ligado ou nada a ver

const ARQUIVO := "res://data/dialogue/respostas.json"

var fluxo                          # DialogueFlow (sem tipo: um usa o outro)
var dados: Dictionary = {}
var _sobre := {}                   # id da resposta -> a que ela se limita
var _par := {}                     # id -> [lugar, quantos] entre os jeitos de dizer a mesma coisa (um_de)

func _init(fl, topicos: DialogueTopics) -> void:
	fluxo = fl
	dados = DialogueTopics._read(ARQUIVO)
	for tipo in dados.tipos:
		var l: Array = []
		var par: Array = []
		for x in dados.tipos[tipo]:
			var jeitos: Array = x.get("um_de", [x])
			l += jeitos
			par += range(jeitos.size()).map(func(i): return [i, jeitos.size()])
		var ids: Array = fluxo._opcoes(l, "t:" + str(tipo), {"extra": {"repeatable": true}}, topicos)
		for i in l.size():
			_sobre[ids[i]] = l[i].get("sobre", [])
			_par[ids[i]] = par[i]
		dados.tipos[tipo] = ids
	for d in dados.devolve:
		d.text = DialogueFlow._variantes(d.text)

static func liga(a: Array, b: Array) -> Array:
	return a.filter(func(x): return x in b)

# Respostas a esta fala: a mais comum, as que tocam no assunto dela, as outras.
# O que o jogador já disse a este NPC fica para o fim.
func de(fala: Dictionary, npc: VillagerNpc, ctx: Dictionary, usados: Dictionary) -> Array:
	var gerais: Array = []
	var certas: Array = []
	# resposta que serve para tudo ("faz sentido") cabe uma vez por conversa
	var cansou: bool = fala.tipo in dados.uma_vez and usados.keys().any(func(id): return str(id).begins_with("t:%s:" % fala.tipo) and _sobre[id].is_empty())
	var lista: Array = dados.tipos.get(fala.tipo, []) + (dados.tipos.assunto if fala.tipo in dados.com_assunto else [])
	var sorte := absi(hash(npc.def.id + str(ctx.today)))
	for t in fluxo.mgr.topics().follow(ctx, lista):
		var so: Array = _sobre[t.id]
		if sorte % int(_par[t.id][1]) == int(_par[t.id][0]) and not usados.has(t.id) and not (cansou and so.is_empty()) and (so.is_empty() or not liga(so, fala.sobre).is_empty()):
			(gerais if so.is_empty() else certas).append(t)
	var gira := sorte % maxi(1, certas.size())      # cada um puxa por um lado do mesmo assunto
	certas = certas.slice(gira) + certas.slice(0, gira)
	var todas := gerais.slice(0, 1) + certas + gerais.slice(1)
	return todas.filter(func(t): return not npc.state.asked.has(t.id)) + todas.filter(func(t): return npc.state.asked.has(t.id))

# O assunto esfriou: ele pergunta alguma coisa de volta. Uma por conversa, cada
# pergunta uma vez na vida; entre as que cabem, a que o jogador menos ouviu por aí.
func devolve(fala: Dictionary, npc: VillagerNpc, ctx: Dictionary) -> Dictionary:
	var feitas: Array = npc.state.flags.get("perguntou", [])
	var cabem: Array = []
	for d in dados.devolve:
		var quando: Array = d.get("depois_de", dados.esfriam)
		var cabe: bool = fala.tipo in quando or not liga(d.get("sobre", []), fala.sobre).is_empty() and fala.tipo in dados.esfriam
		if cabe and not d.id in feitas and DialogueRules.check(d.get("requer", {}), ctx):
			cabem.append(d)
	if cabem.is_empty():
		return {}
	var d: Dictionary = fluxo.menos_ouvida(cabem, func(x): return x.id)
	npc.state.flags["perguntou"] = feitas + [d.id]
	return {"text": fluxo._texto(d.text, ctx, npc), "tipo": d.tipo, "mesmo_assunto": d.get("mesmo_assunto", false)}

# Como o jogador passa da última fala para este assunto. Só há passagem entre dois
# assuntos: fala que já fechou o seu, ou tópico sem assunto (serviço, nome), não pede.
func ponte(fala: Dictionary, sobre: Array, n: int) -> Dictionary:
	var comum := liga(fala.sobre, sobre)
	for id in comum:
		var d: NpcDef = fluxo.mgr.def_of(str(id))
		if d and fluxo.mgr.knows_name(d.id):
			return {"tipo": "pessoa", "text": _um("pessoa", n).format({"em": "na" if d.sex == "f" else "no", "de": "da" if d.sex == "f" else "do", "quem": d.display_name})}
	if comum.is_empty() and (fala.sobre.is_empty() or sobre.is_empty() or fala.tipo == "fecha"):
		return {}
	var tipo := "solto" if comum.is_empty() else "ligado"
	return {"tipo": tipo, "text": _um(tipo, n)}

func _um(tipo: String, n: int) -> String:
	return str(dados.pontes[tipo][n % dados.pontes[tipo].size()])
