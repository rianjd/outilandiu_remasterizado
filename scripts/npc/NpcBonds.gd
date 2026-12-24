extends RefCounted
class_name NpcBonds
# Quem é ligado a quem (data/world/lacos.json, feito por tools/gen_familias.py).
# Um registro por laço; aqui ele entra no `bonds` dos dois:
#   bonds[outro] = {"kind": o que o outro é dele, "desde": anos, "mem": [lembranças], "lado": "a"|"b"}
# Os tipos "simples" (confia, aprendiz...) são só o nome: {"kind": ...}; volta "" = de um lado só.
# e quem mora junto ganha a mesma casa (NpcDef.mora_com, NpcManager._assign_homes).

const ARQUIVO := "res://data/world/lacos.json"
const TEXTOS := "res://data/dialogue/lacos.json"
const PASSEIAM := ["casal", "amigo", "irmão"]     # estes se encontram na praça

static func aplica(defs: Dictionary) -> void:
	var d: Dictionary = DialogueTopics._read(ARQUIVO)
	var tipos: Dictionary = DialogueTopics._read(TEXTOS).tipos
	var junto := {}
	for l in d.lacos:
		var a: NpcDef = defs.get(l.a)
		var b: NpcDef = defs.get(l.b)
		if a == null or b == null:
			continue
		_liga(a, b, l.kind, l, "a")
		_liga(b, a, d.simples[l.kind] if d.simples.has(l.kind) else tipos[l.kind].volta, l, "b")
		if bool(l.get("mora", false)):
			b.mora_com = a.id
		# um par por pessoa passeia junto: a mesma volta, começando do mesmo ponto
		if l.kind in PASSEIAM and a.village == b.village and not junto.has(a.id) and not junto.has(b.id):
			junto[a.id] = true
			junto[b.id] = true
			b.anda_com = a.id
	for id in defs:
		if defs[id].parentes.is_empty():
			_parentes(defs, id)
	for id in d.viuvos:
		if defs.has(id):
			defs[id].viuvo = true

# Pais, filhos e irmãos, e os deles: todos do grupo recebem a mesma lista
static func _parentes(defs: Dictionary, id: String) -> void:
	var grupo := [id]
	for quem in grupo:                 # cresce enquanto anda
		for outro in defs[quem].bonds:
			if defs[quem].bonds[outro].kind in Aparencia.sangue() and defs.has(outro) and not outro in grupo:
				grupo.append(outro)
	grupo.sort()
	for quem in grupo:
		defs[quem].parentes = grupo

static func _liga(de: NpcDef, com: NpcDef, kind: String, l: Dictionary, lado: String) -> void:
	if kind != "":
		de.bonds[com.id] = {"kind": kind}
		if l.has("mem"):
			de.bonds[com.id].merge({"desde": int(l.desde), "mem": l.mem, "lado": lado})

# Quem divide a casa, num grupo só, do maior para o menor
static func casas(defs: Array) -> Array:
	var de := {}
	for d in defs:
		de[d.id] = [d]
	for d in defs:
		if de.has(d.mora_com) and de[d.id] != de[d.mora_com]:
			var g: Array = de[d.mora_com]
			for o in de[d.id]:
				g.append(o)
				de[o.id] = g
	var out: Array = []
	for d in defs:
		if de[d.id][0] == d:
			out.append(de[d.id])
	out.sort_custom(func(a, b): return a.size() > b.size() if a.size() != b.size() else a[0].id < b[0].id)
	return out
