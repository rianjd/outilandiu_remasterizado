extends Node
class_name Marcas
# Marcas sobre os moradores (data/ui/marcas.json): "!" = é com ele o passo de uma missão em
# andamento; "?" = falar com ele começa uma. Missão que começa no mundo (descoberta) não dá "?".
# Só mostra o que os dados já dizem: não grava nada (o favor aberto pela fala é do Favores).

const ARQUIVO := "res://data/ui/marcas.json"

static var _d := {}
var mgr: NpcManager
var _t := 0.0
var _ligado := false            # ao quests.changed
var _sinais := {}               # npc id -> Sinal
var _anda := {}                 # qid -> tópicos que podem andar a missão (com uma pessoa)
var _comeca := {}               # qid -> tópicos que a começam

static func dados() -> Dictionary:
	if _d.is_empty():
		_d = JSON.parse_string(FileAccess.get_file_as_string(ARQUIVO))
	return _d

func _init(m: NpcManager) -> void:
	mgr = m
	name = "Marcas"

func _process(dt: float) -> void:
	_t -= dt
	if _t <= 0.0:
		_t = float(dados().intervalo_s)
		atualiza()

func marca_de(id: String) -> String:
	var s = _sinais.get(id)
	return s.marca if is_instance_valid(s) and s.visible else ""

func atualiza() -> void:
	if mgr.quests == null or mgr.player == null or not mgr.loaded:
		return
	if not _ligado:
		_ligado = true
		mgr.quests.changed.connect(func(_q): _t = 0.0)
	var some: bool = not Settings.marcas or mgr.player.is_dead or (mgr.dialogue != null and mgr.dialogue.is_open()) \
		or mgr.world.get_node("ActivityLogger").em_luta()
	var chamam: Dictionary = {} if some else mgr.favores.quem_chama()
	var p: Vector2 = mgr.player.global_position
	var alcance := float(dados().alcance_px)
	for id in mgr.npcs:
		var n: VillagerNpc = mgr.npcs[id]
		if not is_instance_valid(n):
			continue
		var m := ""
		if not some and n.is_visible_in_tree() and not n.inside and not n.talking and mgr.is_awake(n) \
				and not n._lids.visible and n.fight_target == null and p.distance_to(n.global_position) <= alcance:
			m = de(n, chamam)
		_poe(n, m)

# Que marca este morador tem agora ("" = nenhuma); "!" vale mais que "?"
func de(n: VillagerNpc, chamam: Dictionary) -> String:
	var d := n.def
	var env := {"npc_id": d.id, "role": d.role, "village": d.village, "species": d.species}
	var ctx := {}                # o contexto inteiro só se algum tópico pedir
	for qid in mgr.quests.active_ids():
		var feitos: Dictionary = mgr.quests.state(qid).get("obj", {})
		for o in mgr.quests.current_node(qid).get("objectives", []):
			if str(o.get("type", "")) in ["talk", "manual"] and o.has("actor") and not feitos.has(str(o.get("id", ""))) \
					and QuestRules.is_actor(qid, str(o.actor), env) \
					and DialogueRules.check(o.get("when", {}), mgr.quests.env_for(qid)):
				return "!"
		if _algum(_indice(_anda, qid, ["goto", "complete_obj"]), qid, n, ctx, ["goto", "complete_obj"]):
			return "!"
	if chamam.has(d.id):
		return "?"
	for qid in QuestDB.all():
		var q := QuestDB.get_quest(qid)
		if q.has("chegada") or not str(q.get("tipo", "")) in dados().abrem or mgr.quests.status(qid) == "active" \
				or mgr.quests.status(qid) != "none" and not bool(q.get("repeatable", false)):
			continue
		if _algum(_indice(_comeca, qid, ["start"]), qid, n, ctx, ["start"]) and mgr.quests.can_start_in_order(qid):
			return "?"
	return ""

# Tópicos da missão que o jogador puxa e que chegam a um destes efeitos
func _indice(cache: Dictionary, qid: String, chaves: Array) -> Array:
	if not cache.has(qid):
		cache[qid] = QuestDB.get_quest(qid).get("topics", []).filter(func(t):
			return not bool(t.get("follow_only", false)) and _chega(t, qid, chaves, {}, 0))
	return cache[qid]

func _algum(lista: Array, qid: String, n: VillagerNpc, ctx: Dictionary, chaves: Array) -> bool:
	for t in lista:
		# só vale o que é com uma pessoa: pergunta que qualquer um ouve não marca a vila toda
		var r: Dictionary = t.get("requires", {})
		if not (r.get("quest_actor", {}).has(qid) or r.has("npc_id") or r.has("flag")):
			continue
		if ctx.is_empty():
			ctx.merge(mgr.context(n))
		if _chega(t, qid, chaves, ctx, 0):
			return true
	return false

# O tópico (ou o que vem depois dele) tem o efeito? Sem contexto, olha só o dado
func _chega(t: Dictionary, qid: String, chaves: Array, ctx: Dictionary, fundo: int) -> bool:
	if t.is_empty() or fundo > 5 or not ctx.is_empty() and not DialogueRules.check(t.get("requires", {}), ctx):
		return false
	for r in [t] + t.get("replies", []):
		if not ctx.is_empty() and not DialogueRules.check(r.get("when", {}), ctx):
			continue
		var e: Dictionary = r.get("effects", {}).get("quest", {})
		if str(e.get("id", qid)) == qid and chaves.any(func(k): return e.has(k)):
			return true
		for prox in r.get("next", []):
			var filho: Dictionary = prox if prox is Dictionary else mgr.topics().get_topic(str(prox))
			if _chega(filho, qid, chaves, ctx, fundo + 1):
				return true
	return false

func _poe(n: VillagerNpc, m: String) -> void:
	var s = _sinais.get(n.def.id)
	if not is_instance_valid(s) or s.get_parent() != n:
		if m == "":
			return
		s = Sinal.new()
		s.npc = n
		n.add_child(s)
		_sinais[n.def.id] = s
	s.visible = m != ""
	if s.marca != m:
		s.marca = m
		s.queue_redraw()

# O sinal de pixel em cima da cabeça
class Sinal extends Node2D:
	var npc: VillagerNpc
	var marca := ""
	var _t := 0.0

	func _init() -> void:
		name = "Marca"
		z_index = 61

	func _process(dt: float) -> void:
		if not visible:
			return
		_t += dt
		var d := Marcas.dados()
		var y := -npc.bubble.head - float(d.folga_px)
		if npc._name_label.visible:
			y -= float(d.nome_px)
		position = Vector2(0, roundf(y) - roundf(float(d.sobe_px) * (0.5 + 0.5 * sin(_t * TAU / float(d.periodo_s)))))
		modulate.a = 0.0 if npc.bubble._shown else 1.0      # nunca por cima da fala

	func _draw() -> void:
		var d := Marcas.dados()
		var m: Dictionary = d.marcas.get(marca, {})
		if m.is_empty():
			return
		var linhas: Array = m.desenho
		var canto := Vector2(-floorf(str(linhas[0]).length() / 2.0), -linhas.size())
		for passo in [[Vector2.ONE, true], [Vector2.ZERO, false]]:      # sombra, depois o sinal
			for y in linhas.size():
				for x in str(linhas[y]).length():
					var c := str(linhas[y])[x]
					if c != ".":
						draw_rect(Rect2(canto + Vector2(x, y) + passo[0], Vector2.ONE),
							Color(str(d.sombra)) if passo[1] else Color(str(m.luz if c == "+" else m.cor)))
