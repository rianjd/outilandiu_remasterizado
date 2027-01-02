extends Node
class_name QuestSystem
# Anda pelas árvores de missão (QuestDB) com o estado em GameData.quests.
#
# Cada missão é um grafo de nós. Um nó tem objetivos (coletar, falar com um
# ator, chegar a um lugar, saber um fato, matar, esperar horas...) e saídas:
#   next  — avaliadas quando os objetivos do nó se cumprem (a 1ª que passar)
#   watch — avaliadas o tempo todo (atalhos, prazos, falhas)
# e as conversas (tópicos da própria missão) também mudam de nó com o efeito
# {"quest": {"goto": "nó"}}. Nó com "end" encerra: "success" ou "fail"; o id do
# nó final fica em `ending` (vários finais por missão).
# Formato completo: docs/prompts/ia_missoes.md

signal changed(qid: String)

const TICK := 0.4
const PICKUP_SCRIPT := preload("res://scenes/world/QuestPickup.gd")

# Horas de jogo desde o começo (contínuo; o "dia" do relógio é floor(h/24))
static var now_hours := 0.0

var world: Node
var player: Player
var npcs: NpcManager
var _t := 0.0
var _pickups: Dictionary = {}        # "qid:idx" -> nó
var _busy := false

func setup(w: Node, p: Player, m: NpcManager) -> void:
	world = w
	player = p
	npcs = m
	add_to_group("quest_system")
	_update_clock()
	QuestRules.confere_passos()
	if npcs == null or npcs.loaded:
		_retoma()

# As missões do save voltam ao mundo. Só depois de os moradores serem lidos (numa
# thread, ver NpcManager._finish_load): "work:curandeira" precisa saber quem é ela.
var _retomou := false

func _retoma() -> void:
	_retomou = true
	_esquece_retiradas()
	for qid in GameData.quests:
		if status(str(qid)) == "active":
			_sync_with_data(str(qid))
		_restore_pickups(str(qid))
		_keep_interacts(str(qid))

# Missão que saiu do jogo: a que o save tinha em andamento some; a terminada
# fica guardada, só como lembrança
func _esquece_retiradas() -> void:
	for qid in GameData.quests.keys():
		if status(str(qid)) == "active" and QuestDB.get_quest(str(qid)).is_empty():
			GameData.quests.erase(qid)
	for qid in GameData.quest_hints.keys():
		if QuestDB.get_quest(str(qid)).is_empty():
			GameData.quest_hints.erase(qid)

func _process(delta: float) -> void:
	_update_clock()
	_t += delta
	if _t < TICK or not _retomou:
		return
	_t = 0.0
	for qid in GameData.quests.keys():
		if status(qid) == "active":
			evaluate(qid)
			_keep_enemies(qid)
	check_triggers()
	_sched_cache.clear()
	_update_convos(TICK)
	_update_notices()
	# a hora vira e a flag muda sem aviso: quem está à vista se confere sozinho
	get_tree().call_group("pontos_de_missao", "ve")
	if world and is_instance_valid(world.interior):
		world.interior._add_quest_interacts()

func _update_clock() -> void:
	var dn = world.get("day_night") if world else null
	if dn and dn.has_method("day_number"):
		now_hours = float(dn.day_number()) * 24.0 + float(dn.hour)

# ─── Estado ──────────────────────────────────────────────────────────────────

func state(qid: String) -> Dictionary:
	return QuestRules.state(qid)

func status(qid: String) -> String:
	return QuestRules.status(qid)

func current_node(qid: String) -> Dictionary:
	return QuestDB.get_quest(qid).get("nodes", {}).get(QuestRules.node(qid), {})

func active_ids() -> Array:
	return GameData.quests.keys().filter(func(q): return status(q) == "active")

# Missões que ainda podem acontecer: ativas ou por começar
func pending_ids() -> Array:
	return QuestDB.all().keys().filter(func(q): return status(q) == "active" \
		or status(q) == "none" and not QuestDB.get_quest(q).has("chegada"))

# Missões oferecidas pelo mesmo líder formam uma sequência. A ordem das
# definições em QuestDB é a ordem narrativa usada pelas conversas.
func can_start_in_order(qid: String) -> bool:
	var target := QuestDB.get_quest(qid)
	var target_leader := str(target.get("actors", {}).get("leader", {}).get("npc", ""))
	if target_leader == "":
		return true
	for other_id in QuestDB.all():
		var other_qid := str(other_id)
		if other_qid == qid:
			return true
		var other := QuestDB.get_quest(other_qid)
		var other_leader := str(other.get("actors", {}).get("leader", {}).get("npc", ""))
		if other_leader == target_leader and status(other_qid) in ["none", "active"]:
			return false
	return true

func tracked() -> String:
	var t := str(GameData.quest_tracked)
	if status(t) == "active":
		return t
	var act := active_ids()
	return str(act[-1]) if not act.is_empty() else ""

# ─── Andar na árvore ─────────────────────────────────────────────────────────

func is_unknown(qid: String) -> bool:
	return bool(state(qid).get("unknown", false))

# Missão "anonymous": true fica "???" no diário (sem spoiler) enquanto está no
# nó inicial ou num nó com "anonymous": true; um nó com "reveal_title": true
# ou o efeito {"quest": {"reveal": true}} mostra o título de vez.
func is_anonymous(qid: String) -> bool:
	var q := QuestDB.get_quest(qid)
	var st := state(qid)
	if st.is_empty() or bool(st.get("titled", false)):
		return false
	var n := current_node(qid)
	if bool(n.get("anonymous", false)):
		return true
	return bool(q.get("anonymous", false)) and str(st.get("node", "")) == str(q.get("start_node", ""))

# Resumo do diário: missão anônima mostra só o texto do nó atual
func display_summary(qid: String) -> String:
	if is_anonymous(qid) or is_unknown(qid):
		return fill(qid, str(current_node(qid).get("text", "")))
	return fill(qid, str(QuestDB.get_quest(qid).get("summary", "")))

# ─── Em espera ───────────────────────────────────────────────────────────────
# Nó com "espera": {"ate": condição, "dica": por quê}: enquanto "ate" não passa
# (node_hours_min, flag_dias_min...) a missão fica parada. Devolve a dica; "" = anda.
func em_espera(qid: String) -> String:
	var e: Dictionary = current_node(qid).get("espera", {}) if status(qid) == "active" else {}
	return "" if e.is_empty() or DialogueRules.check(e.get("ate", {}), env_for(qid)) else fill(qid, str(e.get("dica", "")))

# ─── Pistas (GameData.quest_hints) ───────────────────────────────────────────
# Efeito {"quest": {"id": "x", "hint": "Procure Brida no posto..."}}: guarda a
# indicação mesmo com a missão ainda não iniciada; o diário mostra em "Pistas".
func hint_for(qid: String) -> String:
	return str(GameData.quest_hints.get(qid, ""))

func set_hint(qid: String, text: String) -> void:
	if text == "":
		GameData.quest_hints.erase(qid)
	else:
		if hint_for(qid) != text:
			_toast("Nova pista no diário")
		GameData.quest_hints[qid] = text
	changed.emit(qid)

# ─── Pensamentos ─────────────────────────────────────────────────────────────
# "pensamentos": [{"when", "text"}] num nó, objetivo ou anotação do Discovery
# (qid ""): vale o primeiro que passa; nenhum = "" (o diário não mostra o "+")
# "onde" (nó): de que lugar o pensamento fala, no formato do objetivo (target, place, actor); vira mancha no mapa
func pensamento(qid: String, fonte: Dictionary) -> String:
	var p := _pensa(qid, fonte)
	return fill(qid, str(p.text)) if not p.is_empty() else ""

func _pensa(qid: String, fonte: Dictionary) -> Dictionary:
	for p in fonte.get("pensamentos", []):
		if DialogueRules.check(p.get("when", {}), env_for(qid)):
			return p
	return {}

# Título mostrado: enquanto a missão é só uma descoberta sem explicação,
# usa o título do nó atual em vez do título da missão.
func display_title(qid: String) -> String:
	var q := QuestDB.get_quest(qid)
	if is_anonymous(qid):
		return "???"
	if is_unknown(qid):
		var n := current_node(qid)
		return str(n.get("title", q.get("title", qid)))
	return str(q.get("title", qid))

# Missões que começam pelo mundo (lugar, fato, flag) em vez de conversa.
# Roda só para missões ainda não iniciadas; uma spec em "triggers" da missão:
#   {"node": "nó", "reach": {"x":..,"y":..,"radius":..}, "when": {...},
#    "silent": true, "unknown": true}
func check_triggers() -> void:
	if player == null:
		return
	for qid in QuestDB.all():
		var q := QuestDB.get_quest(str(qid))
		var trigs = q.get("triggers", [])
		if not (trigs is Array) or trigs.is_empty():
			continue
		if status(str(qid)) != "none":
			continue
		for tr in trigs:
			if not tr is Dictionary:
				continue
			if not DialogueRules.check(tr.get("when", {}), env_for(str(qid))):
				continue
			if tr.has("reach") and not _in_reach(tr.reach):
				continue
			var node := str(tr.get("node", q.get("start_node", "")))
			start(str(qid), null, node, {
				"silent": bool(tr.get("silent", false)),
				"unknown": bool(tr.get("unknown", false)),
			})
			break

func _in_reach(spec) -> bool:
	if not spec is Dictionary or not spec.has("x") or not spec.has("y"):
		return false
	var p := Vector2(float(spec.x), float(spec.y))
	return player.global_position.distance_to(p) <= float(spec.get("radius", 160))

func start(qid: String, npc: VillagerNpc = null, node := "", opts: Dictionary = {}) -> bool:
	var q := QuestDB.get_quest(qid)
	if q.is_empty() or status(qid) == "active":
		return false
	if npc != null and not can_start_in_order(qid):
		return false
	if status(qid) != "none" and not bool(q.get("repeatable", false)) and Favores.aberto != qid:
		return false
	_clear_pickups(qid)
	var start_node := node if node != "" else Favores.no_inicial(qid)
	GameData.quests[qid] = {"status": "active", "node": "", "vars": (q.get("vars", {}) as Dictionary).duplicate(true),
		"actors": {}, "started": now_hours, "path": [], "obj": {}, "count": {}, "spawns": [], "places": {},
		"unknown": bool(opts.get("unknown", false)), "enemies": [], "giver": npc.def.id if npc else ""}
	QuestRules.confere_passos()
	GameData.quest_tracked = qid
	if not bool(opts.get("silent", false)):
		var title := str(q.get("title", qid))
		if bool(q.get("anonymous", false)):
			title = "???"
		elif bool(opts.get("unknown", false)):
			var nn: Dictionary = q.get("nodes", {}).get(start_node, {})
			title = str(nn.get("title", title))
		_toast("Nova missão: " + title)
	goto(qid, start_node, npc)
	return true

func goto(qid: String, node_id: String, npc: VillagerNpc = null) -> void:
	var q := QuestDB.get_quest(qid)
	var st := state(qid)
	if st.is_empty() or not q.nodes.has(node_id):
		push_warning("Quest %s: nó '%s' não existe" % [qid, node_id])
		return
	var n: Dictionary = q.nodes[node_id]
	if st.has("node") and str(st.node) != "" and str(st.node) != node_id and bool(q.get("anonymous", false)) \
			and not bool(n.get("anonymous", false)):
		st["titled"] = true     # saiu do nó inicial: a missão ganha nome
	if bool(n.get("reveal_title", false)):
		st["titled"] = true
	st.node = node_id
	st.node_since = now_hours
	st.obj = {}
	st.count = {}
	st.path.append(node_id)
	_resolve_places(qid, n)
	_add_interacts(qid, q.get("interacts", []))     # os do alto da missão valem em todo nó
	apply(n.get("on_enter", {}), npc, qid)
	if n.has("end"):
		_finish(qid, node_id, str(n.end), npc)
		return
	changed.emit(qid)
	evaluate(qid)

func _finish(qid: String, node_id: String, how: String, npc: VillagerNpc) -> void:
	var st := state(qid)
	var q := QuestDB.get_quest(qid)
	apply(q.nodes[node_id].get("rewards", {}), npc, qid)
	st.status = "failed" if how == "fail" else "done"
	st.ending = node_id
	st.finished = now_hours
	_clear_pickups(qid)
	st.spawns = []
	st["enemies"] = []
	st["titled"] = true
	var title := str(q.get("title", qid))
	_toast(("Missão falhou: " if how == "fail" else "Missão concluída: ") + title)
	if how != "fail":
		get_tree().call_group("world_memory", "on_task_complete", npc, qid)
	changed.emit(qid)

func fail(qid: String) -> void:
	if status(qid) != "active":
		return
	var q := QuestDB.get_quest(qid)
	var to := str(q.get("fail_node", ""))
	if to != "" and q.nodes.has(to):
		goto(qid, to)
	else:
		_finish_plain(qid, "failed")

func abandon(qid: String) -> void:
	if status(qid) == "active" and bool(QuestDB.get_quest(qid).get("can_abandon", true)):
		_finish_plain(qid, "failed")
		state(qid)["ending"] = "abandonada"
		var giver := str(state(qid).get("giver", ""))
		if giver != "":      # largou quem contava com ele
			get_tree().call_group("world_memory", "break_promise", giver, {"quest": qid})

func _finish_plain(qid: String, how: String) -> void:
	var st := state(qid)
	st.status = how
	_clear_pickups(qid)
	st.spawns = []
	changed.emit(qid)

# Confere objetivos e saídas do nó atual
func evaluate(qid: String) -> void:
	if _busy or status(qid) != "active":
		return
	_busy = true
	var q := QuestDB.get_quest(qid)
	var st := state(qid)
	var n := current_node(qid)
	var env := env_for(qid)
	# watch: vale a qualquer momento (prazo, atalho, falha)
	for b in n.get("watch", []):
		if DialogueRules.check(b.get("when", {}), env):
			_busy = false
			if b.has("effects"):
				apply(b.effects, null, qid)
			goto(qid, str(b.to))
			return
	# parada: só o watch acima anda até a hora ou o dia chegar
	var parada := em_espera(qid) != ""
	if parada != bool(st.get("esperando", false)):
		st["esperando"] = parada
		changed.emit(qid)
	if parada:
		_busy = false
		return
	var changed_obj := false
	var objs: Array = n.get("objectives", [])
	_conta_mortos(st, objs)
	for o in objs:
		var oid := str(o.get("id", ""))
		var done := objective_done(qid, o, env)
		if done and not st.obj.has(oid):
			st.obj[oid] = true
			changed_obj = true
			if not bool(o.get("silent", false)):
				_toast("✓ " + fill(qid, str(o.get("text", oid))))
			apply(o.get("on_done", {}), null, qid)
		elif not done and st.obj.has(oid) and bool(o.get("can_undo", o.get("type") == "collect")):
			st.obj.erase(oid)
			changed_obj = true
	if changed_obj:
		changed.emit(qid)
	_busy = false
	if node_complete(qid, n) and n.has("next"):
		env = env_for(qid)
		for b in n.next:
			if DialogueRules.check(b.get("when", {}), env):
				apply(n.get("on_complete", {}), null, qid)
				if b.has("effects"):
					apply(b.effects, null, qid)
				goto(qid, str(b.to))
				return

func node_complete(qid: String, n: Dictionary) -> bool:
	var objs: Array = n.get("objectives", [])
	var need: Array = objs.filter(func(o): return not bool(o.get("optional", false)))
	if need.is_empty():
		return objs.is_empty() or str(n.get("complete", "all")) == "any" and state(qid).obj.size() > 0
	var done: Dictionary = state(qid).obj
	if str(n.get("complete", "all")) == "any":
		return need.any(func(o): return done.has(str(o.get("id", ""))))
	return need.all(func(o): return done.has(str(o.get("id", ""))))

func objective_done(qid: String, o: Dictionary, env: Dictionary) -> bool:
	var st := state(qid)
	var oid := str(o.get("id", ""))
	match str(o.get("type", "")):
		"collect":
			return player != null and player.item_total(QuestDB.item_id(o.item)) >= int(o.get("qty", 1))
		"know":
			return _all(o.get("fact", []), func(f): return GameData.knows.has(str(f)))
		"flag":
			return DialogueRules.check({"world_flag": o.get("flag", {})}, env)
		"var":
			var v := float(st.vars.get(str(o.get("var", "")), 0.0))
			return v >= float(o.get("min", 1)) and v <= float(o.get("max", INF))
		"wait":
			return QuestRules.node_hours(qid) >= float(o.get("hours", 1))
		"reach":
			var p := place_pos(qid, o)
			return player != null and p != Vector2.INF and player.global_position.distance_to(p) <= float(o.get("radius", 48))
		"cond":
			return DialogueRules.check(o.get("when", {}), env)
		"plant", "harvest", "kill", "talk", "boss", "pick", "steal", "kill_npc", "event", "enter", "use_item", "equip", "spell", \
				"learn_spell", "level", "surrender", "judged", "deal", "save_npc", "help", "say", "interact":
			return int(st.count.get(oid, 0)) >= int(o.get("qty", 1))
		"manual":
			return st.obj.has(oid)
	return false

# implícito: escondido ou opcional só aparece para o jogador depois de feito
func objective_visible(qid: String, o: Dictionary) -> bool:
	return state(qid).get("obj", {}).has(str(o.get("id", ""))) \
		or not (bool(o.get("hidden", false)) or (bool(o.get("optional", false)) and not bool(o.get("show", false))))

# a missão já falou desta pessoa ao jogador (texto dos nós por onde ele passou)
func _cited(qid: String, actor: String) -> bool:
	var d: NpcDef = npcs.def_of(actor_id(qid, actor)) if npcs and actor != "" else null
	if d == null:
		return false
	var nodes: Dictionary = QuestDB.get_quest(qid).get("nodes", {})
	return state(qid).get("path", []).any(func(nid):
		var text := str(nodes.get(str(nid), {}).get("text", ""))
		return ("{actor:%s}" % actor) in text or d.display_name.get_slice(" ", 0) in text)

# Missões que ainda se comentam: não começaram e o lugar não foi achado ("chamada.quando")
func chamadas() -> Array:
	return QuestDB.all().keys().filter(func(qid):
		var c: Dictionary = QuestDB.get_quest(qid).get("chamada", {})
		return not c.is_empty() and status(qid) == "none" and DialogueRules.check(c.get("quando", {}), env_for(qid)))

# A mancha do que ele ouviu falar e ainda não achou (mapa): [{world, r, what}], what = o nome do fato
func manchas_de_chamada() -> Array:
	var out: Array = []
	for qid in chamadas():
		var c: Dictionary = QuestDB.get_quest(qid).chamada
		if Discovery.sabe_nesta_vida(str(c.fato)):
			for o in c.onde:
				for a in _areas_of(qid, o):
					a.what = npcs.topics().fact_title(str(c.fato))
					out.append(a)
	return out

# Onde procurar agora (mapa): [{world, r, what}], uma mancha por lugar possível.
# Vale para o que o diário mostra e para quem a missão já citou.
func search_areas(qid: String) -> Array:
	var out: Array = []
	var st := state(qid)
	for o in current_node(qid).get("objectives", []):
		if not st.get("obj", {}).has(str(o.get("id", ""))) and (objective_visible(qid, o) or _cited(qid, str(o.get("actor", "")))):
			for a in _areas_of(qid, o):
				if not out.any(func(b): return b.world == a.world and b.what == a.what):
					out.append(a)
	for o in _pensa(qid, current_node(qid)).get("onde", []):
		for a in _areas_of(qid, o):
			if not out.any(func(b): return b.world.distance_to(a.world) < 1.0):
				out.append(a)
	if out.is_empty():
		for name in st.get("places", {}):
			out.append_array(_areas_of(qid, {"place": name}))
	return out

func _areas_of(qid: String, o: Dictionary) -> Array:
	var st := state(qid)
	var out: Array = []
	o = o.get("where", o) if not o.has("actor") else o
	if o.has("actor"):
		var d: NpcDef = npcs.def_of(actor_id(qid, str(o.actor))) if npcs else null
		if d:
			for e in [[d.building, "casa"], [d.work_building, "trabalho"]]:
				if e[0] != "" and not (e[1] == "trabalho" and e[0] == d.building):
					out.append(_area_at({"bid": e[0]}, "%s de %s" % [e[1], actor_name(qid, str(o.actor))]))
	elif o.has("place") or o.has("x"):
		var p := place_pos(qid, o)
		out.append(_area_at({"x": p.x, "y": p.y}, "", maxf(float(o.get("radius", 0)), SearchArea.OPEN_R)))
	else:
		var ref := str(o.get("target", o.get("ref", "")))
		for e in st.get("interacts", []):
			if ref != "" and str(e.get("id", "")) == ref and not bool(e.get("done", false)):
				out.append(_area_at(e))
		for e in st.get("enemies", []):
			if o.has("tag") and str(e.get("tag", "")) == str(o.tag) and int(e.get("left", 0)) > 0:
				out.append(_area_at(e))
		for e in st.get("spawns", []):
			if str(o.get("type", "")) == "pick" and not bool(e.get("taken", false)):
				out.append(_area_at(e))
	return out.filter(func(a): return a.world.is_finite())

func _area_at(e: Dictionary, what := "", open_r := SearchArea.OPEN_R) -> Dictionary:
	var bid := str(e.get("bid", ""))
	var at := Vector2(float(e.get("x", INF)), float(e.get("y", INF)))
	var doors: Array = []
	if bid != "":
		at = npcs.door_of(bid)
		if at == Vector2.INF:
			at = world.extra_buildings.get(bid, {}).get("door", Vector2.INF)
		doors = npcs.buildings.values().map(func(b): return b.door)
	if not at.is_finite():
		return {"world": Vector2.INF, "r": 0.0, "what": what}
	var a := SearchArea.around(at, doors, open_r)
	a["what"] = what
	return a

# [tem, precisa] para mostrar "2/3"
func objective_progress(qid: String, o: Dictionary) -> Array:
	var st := state(qid)
	match str(o.get("type", "")):
		"collect":
			var need := int(o.get("qty", 1))
			return [mini(player.item_total(QuestDB.item_id(o.item)) if player else 0, need), need]
		"plant", "harvest", "kill", "boss", "pick", "steal", "kill_npc", "event", "enter", "use_item", "equip", "spell", "learn_spell", "level", "surrender", "judged", "deal", "save_npc", "help", "say", "interact":
			var need := int(o.get("qty", 1))
			if need <= 1 and str(o.get("type", "")) != "kill":
				return []
			return [mini(int(st.count.get(str(o.get("id", "")), 0)), need), need]
		"wait":
			var need := float(o.get("hours", 1))
			return [int(minf(QuestRules.node_hours(qid), need)), int(need)]
	return []

# Notícias do mundo: conversa ("talk"), inimigo morto ("kill")
func on_event(kind: String, data: Dictionary) -> void:
	if kind == "kill" and str(data.get("tag", "")) != "":
		for q in active_ids():
			_enemy_down(q, str(data.tag))
	for qid in active_ids():
		var st := state(qid)
		for o in current_node(qid).get("objectives", []):
			var otype := str(o.get("type", ""))
			if otype != kind and not (kind == "kill" and otype == "boss"):
				continue
			var oid := str(o.get("id", ""))
			var ok := false
			if kind == "talk":
				ok = QuestRules.is_actor(qid, str(o.get("actor", "")), data.get("env", {})) \
					and (not o.has("topic") or str(o.topic) == str(data.get("topic", "")))
				if ok and data.get("npc") is VillagerNpc:
					_bind(qid, str(o.actor), data.npc)
			elif kind == "kill":
				ok = str(o.get("enemy", "any")) in ["any", str(data.get("type", ""))] \
					and _kill_matches(qid, o, data)
			if ok:
				st.count[oid] = int(st.count.get(oid, 0)) + 1
		evaluate(qid)

func _bind(qid: String, actor: String, npc: VillagerNpc) -> void:
	if npc and not state(qid).actors.has(actor):
		state(qid).actors[actor] = npc.def.id

# ─── Efeitos ─────────────────────────────────────────────────────────────────
# {"id": missão (padrão: a do tópico), "start": true|"nó", "goto": "nó",
#  "bind": "ator" (o NPC da conversa vira esse ator), "set": {var: v},
#  "add": {var: n}, "take"/"give": {ITEM: n}, "money": n, "xp": n,
#  "learn": [fatos], "world_flag": {...}, "relation": {ator: n}, "trust": {ator: n},
#  "spawn": [{"item", "qty", "place", "spread"}], "complete_obj": "id",
#  "fail": true, "abandon": true, "track": true, "toast": "texto",
#  "reveal": true (tira o estado "unknown" de missão descoberta no mundo)}
# Retorna texto extra para a fala (ex.: "(-3 Erva-luar)")
func apply(fx, npc: VillagerNpc = null, default_qid := "") -> String:
	var extra := ""
	for one in (fx if fx is Array else [fx]):
		if not one is Dictionary or one.is_empty():
			continue
		var qid := str(one.get("id", default_qid))
		if one.has("when") and not DialogueRules.check(one.when, env_for(qid)):
			continue
		if one.has("start"):
			start(qid, npc, str(one.start) if one.start is String else "")
		if one.has("hint"):
			set_hint(qid, str(one.hint))
		if bool(one.get("recusa", false)) and npcs:
			npcs.favores.recusa(qid)
		if status(qid) != "active" and not one.has("start"):
			if not (one.has("money") or one.has("give") or one.has("xp") or one.has("learn") or one.has("ensina")):
				continue
		var st := state(qid)
		if one.has("bind") and npc:
			_bind(qid, str(one.bind), npc)
		if bool(one.get("reveal", false)) and not st.is_empty():
			st.unknown = false
			st["titled"] = true
		if one.get("set") is Dictionary and not st.is_empty():
			st.vars.merge(one.set, true)
		if one.get("add") is Dictionary and not st.is_empty():
			for k in one.add:
				st.vars[k] = float(st.vars.get(k, 0)) + float(one.add[k])
		if one.get("take") is Dictionary and player:
			for k in one.take:
				var id = QuestDB.item_chave(k)
				if player.remove_item(id, int(one.take[k])):
					extra += " (-%d %s)" % [int(one.take[k]), ItemConfig.item_name(id)]
		if one.get("give") is Dictionary and player:
			for k in one.give:
				player.collect_item(QuestDB.item_chave(k), int(one.give[k]))
		if one.has("money") and player:
			# número ou "var:preco" (valor combinado na conversa)
			var m := int(st.get("vars", {}).get(str(one.money).substr(4), 0)) if str(one.money).begins_with("var:") else int(one.money)
			m = maxi(m, -player.money)      # quem paga sem ter, paga o que tem: nunca fica devendo
			if m != 0:
				player.money += m
				_toast("%+d moedas" % m)
		if one.has("xp") and player and player.has_method("gain_xp"):
			player.gain_xp(int(one.xp))
		if one.has("learn") and npcs:
			for f in (one.learn if one.learn is Array else [one.learn]):
				npcs.learn(str(f), npc)
		if one.get("world_flag") is Dictionary:
			QuestRules.marca(one.world_flag)
		for key in ["relation", "trust"]:
			if one.get(key) is Dictionary and npcs and not st.is_empty():
				for actor in one[key]:
					_actor_delta(qid, str(actor), key, int(one[key][actor]))
		# "wound": {ator: {"health": 0..1, "hours": h}}: fica ferido de verdade
		if one.get("wound") is Dictionary and npcs and not st.is_empty():
			for actor in one.wound:
				var w: Dictionary = one.wound[actor]
				npcs.wound(actor_id(qid, str(actor)), float(w.get("health", 0.5)), float(w.get("hours", 24)))
		# "crime": {"reason", "witness": ator, "victim": ator}: o que o jogador fez chega à vila da testemunha
		if one.get("crime") is Dictionary and npcs and not st.is_empty():
			var cr: Dictionary = one.crime
			npcs.denuncia(str(cr.get("reason", "hit_npc")), actor_id(qid, str(cr.get("witness", ""))), actor_id(qid, str(cr.get("victim", ""))))
		if one.get("spawn") is Array and not st.is_empty():
			_spawn(qid, one.spawn)
		if one.get("spawn_enemy") is Array and not st.is_empty():
			_spawn_enemies(qid, one.spawn_enemy)
		if one.get("bicho") is Dictionary:      # o bicho reage à conversa (QuestBicho)
			get_tree().call_group("bicho_" + str(one.bicho.id), "posa", str(one.bicho.pose), float(one.bicho.get("segundos", 0)))
		if one.get("interact") is Array and not st.is_empty():
			_add_interacts(qid, one.interact)
		if one.has("complete_obj") and not st.is_empty():
			for oid in (one.complete_obj if one.complete_obj is Array else [one.complete_obj]):
				st.obj[str(oid)] = true
		if bool(one.get("track", false)):
			GameData.quest_tracked = qid
		if one.has("ensina"):     # o aviso de tecla do que a recompensa pede (teclas.json)
			get_tree().call_group("aviso_teclas", "premio", str(one.ensina))
		if one.has("toast"):
			Caption.say(fill(qid, str(one.toast)))
		if bool(one.get("fail", false)):
			fail(qid)
		if bool(one.get("abandon", false)):
			abandon(qid)
		if one.has("goto") and status(qid) == "active":
			goto(qid, str(one.goto), npc)
		elif not st.is_empty():
			changed.emit(qid)
	return extra.strip_edges()

# O que estes efeitos vão tirar da mochila ({tipo: quantos}), com o nó a que levam:
# é o que a telinha precisa saber antes de a conversa andar
func vai_levar(fx: Variant, default_qid := "", out := {}) -> Dictionary:
	for one in (fx if fx is Array else [fx]):
		if not one is Dictionary:
			continue
		var take: Dictionary = one.get("take", {})
		for k in take:
			var id = QuestDB.item_chave(k)
			out[id] = maxi(int(out.get(id, 0)), int(take[k]))
		if one.has("goto"):
			var qid := str(one.get("id", default_qid))
			var no: Dictionary = QuestDB.get_quest(qid).get("nodes", {}).get(str(one.goto), {})
			vai_levar([no.get("on_enter", {}), no.get("rewards", {})], qid, out)
	return out

func _actor_delta(qid: String, actor: String, key: String, d: int) -> void:
	var id := actor_id(qid, actor)     # o ligado na conversa ou o fixo ("npc") da missão
	if id == "":
		return
	var s: NpcState = npcs.state(id)
	if key == "relation":
		s.relation_to_player += d
	else:
		s.trust = clampi(s.trust + d, 0, 100)
	npcs.commit(s)

# ─── Lugares e itens no chão ─────────────────────────────────────────────────
# places do nó: {"mata": {"type": "trees", "from": "player", "min": 250, "max": 900}}
# ou {"x": 100, "y": 200}. Resolvidos ao entrar no nó e guardados no save.
func _resolve_places(qid: String, n: Dictionary) -> void:
	var st := state(qid)
	var places: Dictionary = n.get("places", {})
	for name in places:
		if st.places.has(name):
			continue
		var spec: Dictionary = places[name]
		var p := Vector2.INF
		if spec.has("x"):
			p = Vector2(float(spec.x), float(spec.y))
		else:
			p = _find_spot(spec)
		if p != Vector2.INF:
			st.places[name] = [p.x, p.y]

func _find_spot(spec: Dictionary) -> Vector2:
	var from := player.global_position if player else Vector2.ZERO
	var lo := float(spec.get("min", 200))
	var hi := float(spec.get("max", 800))
	var streamer = world.get("streamer") if world else null
	var cands: Array = []
	if str(spec.get("type", "trees")) == "trees" and streamer:
		for c in streamer.loaded_chunks():
			for o in streamer.chunk_objects(c):
				if str(o.get("kind", "")) == "tree":
					var d := from.distance_to(o.position)
					if d >= lo and d <= hi:
						cands.append(o.position)
	# prefere árvores com outras árvores perto (mata, não árvore solta)
	cands.shuffle()
	var best := Vector2.INF
	var best_n := -1
	for c in cands.slice(0, 40):
		var nb := cands.filter(func(o): return o.distance_to(c) < 120).size()
		if nb > best_n:
			best_n = nb
			best = c
	if best == Vector2.INF and world and world.has_method("is_walkable"):
		for i in 40:
			var p := from + Vector2.from_angle(randf() * TAU) * randf_range(lo, hi)
			if world.is_walkable(p):
				return p
	return best

func place_pos(qid: String, o: Dictionary) -> Vector2:
	if o.has("x"):
		return Vector2(float(o.x), float(o.y))
	var name := str(o.get("place", ""))
	var p = state(qid).get("places", {}).get(name)
	if p is Array:
		return Vector2(p[0], p[1])
	# lugar fixo de qualquer nó da missão (agenda/notas podem citar antes de chegar lá)
	var q := QuestDB.get_quest(qid)
	var top = q.get("places", {}).get(name)
	if top is Dictionary and top.has("x"):
		return Vector2(float(top.x), float(top.y))
	for nid in q.get("nodes", {}):
		var sp = q.nodes[nid].get("places", {}).get(name) if q.nodes[nid] is Dictionary else null
		if sp is Dictionary and sp.has("x"):
			return Vector2(float(sp.x), float(sp.y))
	return Vector2.INF

func _spawn(qid: String, list: Array) -> void:
	var st := state(qid)
	for s in list:
		var center := place_pos(qid, s)
		if center == Vector2.INF and player:
			center = player.global_position
		var spread := float(s.get("spread", 80))
		for i in int(s.get("qty", 1)):
			var p := center
			for _try in 12:
				p = center + Vector2.from_angle(randf() * TAU) * randf_range(16, spread)
				if not world.has_method("is_walkable") or world.is_walkable(p):
					break
			st.spawns.append({"item": QuestDB.item_id(s.item), "x": p.x, "y": p.y})
	_restore_pickups(qid)

func _restore_pickups(qid: String) -> void:
	if world == null:
		return
	var spawns: Array = state(qid).get("spawns", [])
	for i in spawns.size():
		var key := "%s:%d" % [qid, i]
		var s: Dictionary = spawns[i]
		if bool(s.get("taken", false)) or (_pickups.has(key) and is_instance_valid(_pickups[key])):
			continue
		var pk: Area2D = PICKUP_SCRIPT.new()
		pk.item_id = int(s.item)
		pk.position = Vector2(float(s.x), float(s.y))
		pk.picked.connect(func(): _on_picked(qid, i, key))
		_pickups[key] = pk
		_add_pickup.call_deferred(pk)

func _add_pickup(pk) -> void:
	if is_instance_valid(pk) and not pk.is_inside_tree() and not pk.is_queued_for_deletion():
		world.add_child(pk)

func _on_picked(qid: String, i: int, key: String) -> void:
	_pickups.erase(key)
	var spawns: Array = state(qid).get("spawns", [])
	if i < spawns.size():
		spawns[i]["taken"] = true
	evaluate(qid)

func _clear_pickups(qid: String) -> void:
	for key in _pickups.keys():
		if str(key).begins_with(qid + ":"):
			var pk = _pickups[key]
			if is_instance_valid(pk):
				if pk.is_inside_tree():
					pk.queue_free()
				else:
					pk.free()
			_pickups.erase(key)

# ─── Texto ───────────────────────────────────────────────────────────────────
# {var:x}, {dir:lugar} ("a nordeste, perto"), {actor:nome} (nome do NPC ligado)
static var _dir_tag := RegEx.create_from_string("\\{dir:([^}]+)\\}")

func fill(qid: String, text: String) -> String:
	if not "{" in text:
		return text
	var st := state(qid)
	for k in st.get("vars", {}):
		text = text.replace("{var:%s}" % k, str(st.vars[k]).trim_suffix(".0"))
	for m in _dir_tag.search_all(text):
		text = text.replace(m.get_string(), direction_text(place_pos(qid, {"place": m.get_string(1)})))
	for a in QuestDB.get_quest(qid).get("actors", {}):
		if text.contains("{actor:%s}" % a):
			text = text.replace("{actor:%s}" % a, actor_name(qid, str(a)))
	text = text.replace("{player}", GameData.player_name)
	# "{actor:x}" no começo da frase: "o curandeiro..." vira "O curandeiro..."
	if text.length() > 0 and text[0] != text[0].to_upper():
		text = text[0].to_upper() + text.substr(1)
	return text

func actor_name(qid: String, actor: String) -> String:
	var id = state(qid).get("actors", {}).get(actor)
	if id != null and npcs:
		var d: NpcDef = npcs.def_of(str(id))
		if d:
			return d.display_name if npcs.knows_name(d.id) else d.role_label
		var g = GameData.quests.get(qid, {}).get("actor_names", {}).get(actor)
		if g != null:
			return str(g)
	var spec = QuestDB.get_quest(qid).get("actors", {}).get(actor, {})
	return str(spec.get("label", actor)) if spec is Dictionary else actor

const DIRS := ["leste", "sudeste", "sul", "sudoeste", "oeste", "noroeste", "norte", "nordeste"]

func direction_text(p: Vector2) -> String:
	if p == Vector2.INF or player == null:
		return "por perto"
	var d := p - player.global_position
	var dist := d.length()
	if dist < 64:
		return "aqui perto"
	var i := int(round(d.angle() / (TAU / 8.0))) % 8
	var far := "perto" if dist < 400 else ("a uma caminhada" if dist < 1200 else "longe")
	return "a %s, %s" % [DIRS[(i + 8) % 8], far]

func env_for(qid: String) -> Dictionary:
	return {"_qid": qid, "_player": player, "knows": GameData.knows, "player_tags": GameData.player_tags, "world_flags": GameData.world_flags,
		"player_species": GameData.player_species, "player_village": GameData.player_village,
		"player_hp_pct": (player.health / player.max_health) if player else 1.0,
		"hour": fmod(now_hours, 24.0), "today": int(now_hours / 24.0)}

func _toast(text: String) -> void:
	get_tree().call_group("hud", "show_toast", text)

static func _all(v, f: Callable) -> bool:
	for x in (v if v is Array else [v]):
		if not f.call(x):
			return false
	return true


# ─── Objetivos por qualquer ação do jogo (PlayerLog) ─────────────────────────
# Toda ação registrada no PlayerLog passa por aqui. Tipos de objetivo:
#   pick (item, qty)              pegou itens (do chão, colheita, loot...)
#   plant (crop, qty)             canteiros semeados   harvest (crop, qty)  unidades colhidas
#   steal (actor|npc|role)        roubou de alguém
#   kill_npc (actor|npc|role)     matou um morador
#   enter (place: vila/região, ou building: uso "inn"/"shop"...)
#   use_item (item)  equip (item, slot)  spell (action: "fireball"/"sword")
#   learn_spell (spell)  level (min)  surrender  judged (outcome)  deal
#   save_npc (actor|npc)  help (actor|npc)  say (actor|npc, topic)
#   event (event: tipo do PlayerLog, match: {campo: valor})  -> qualquer outra
# Campos extra em todos: "where": {"place": "lugar da missão", "radius": 200}
# ou "village": "brasa" (onde a ação tem que acontecer).
const LOG_TYPES := {
	"pick": "got_item", "steal": "theft", "kill_npc": "npc_dead", "use_item": "lost_item",
	"equip": "equip", "spell": "action", "learn_spell": "spell_learned", "level": "level_up",
	"surrender": "surrender", "judged": "judged", "deal": "deal", "save_npc": "saved_npc",
	"plant": "plant", "harvest": "harvest",
	"help": "helped", "say": "ask", "interact": "interact",
	"overhear": "overheard", "read": "read_note", "notice": "noticed", "spotted": "spotted",
}

func on_log(type: String, data: Dictionary, qty: float) -> void:
	for qid in active_ids():
		var st := state(qid)
		var hit := false
		for o in current_node(qid).get("objectives", []):
			var ot := str(o.get("type", ""))
			var want := ""
			if ot == "event":
				want = str(o.get("event", ""))
			elif ot == "enter":
				want = "enter_building" if o.has("building") else "enter_place"
			else:
				want = str(LOG_TYPES.get(ot, ""))
			if want == "" or want != type or not _log_matches(qid, o, data):
				continue
			var oid := str(o.get("id", ""))
			var add := int(maxf(qty, 1.0)) if ot in ["pick", "use_item", "harvest"] else 1
			st.count[oid] = int(st.count.get(oid, 0)) + add
			hit = true
		if hit:
			evaluate(qid)

func _log_matches(qid: String, o: Dictionary, d: Dictionary) -> bool:
	if o.has("item") and int(d.get("item", -1)) != QuestDB.item_id(o.item):
		return false
	for k in ["npc", "slot", "action", "spell", "outcome", "topic", "crop", "village"]:
		if o.has(k) and k != "village" and str(d.get(k, "")) != str(o[k]):
			return false
	if o.has("actor"):
		var id = state(qid).actors.get(str(o.actor))
		var who := str(d.get("npc", ""))
		if id != null:
			if who != str(id):
				return false
		elif npcs:
			var def: NpcDef = npcs.def_of(who)
			if def == null or not QuestRules.is_actor(qid, str(o.actor), {"npc_id": def.id, "role": def.role, "village": def.village, "species": def.species}):
				return false
	if o.has("role") and npcs:
		var def2: NpcDef = npcs.def_of(str(d.get("npc", "")))
		if def2 == null or not def2.role in (o.role if o.role is Array else [o.role]):
			return false
	if o.has("place") and str(o.get("type", "")) == "enter" and str(d.get("place", "")) != str(o.place):
		return false
	if o.has("building") and str(d.get("use", "")) != str(o.building):
		return false
	if o.has("min") and int(d.get("level", 0)) < int(o.min):
		return false
	if o.has("village") and PlayerLog.place != str(o.village):
		return false
	if o.get("where") is Dictionary and player:
		var p := place_pos(qid, o.where)
		if p == Vector2.INF or player.global_position.distance_to(p) > float(o.where.get("radius", 200)):
			return false
	if o.has("target") and str(d.get("id", "")) != str(o.target):
		return false
	if o.has("ref") and str(d.get("ref", "")) != str(o.ref):
		return false
	if o.get("match") is Dictionary:
		for k in o.match:
			if str(d.get(k, "")) != str(o.match[k]):
				return false
	return true

# kill/boss: tag (inimigo criado pela missão), chefe, lugar
func _kill_matches(qid: String, o: Dictionary, d: Dictionary) -> bool:
	if str(o.get("type", "")) == "boss" and not bool(d.get("boss", false)):
		return false
	# o bicho que a própria missão pôs vale onde cair e por mão de quem for: ele não volta a nascer
	if o.has("tag"):
		return str(d.get("tag", "")) == str(o.tag) and (not o.get("by_player", false) or bool(d.get("by_player", true)))
	if bool(o.get("by_player", true)) and d.has("by_player") and not bool(d.by_player):
		return false
	if o.get("where") is Dictionary and d.get("pos") is Vector2:
		var p := place_pos(qid, o.where)
		if p == Vector2.INF or (d.pos as Vector2).distance_to(p) > float(o.where.get("radius", 300)):
			return false
	return true

# ─── Inimigos da missão (emboscada, chefe) ───────────────────────────────────
# {"spawn_enemy": [{"enemy": "ogre", "qty": 3, "place": "mina", "spread": 60,
#   "tag": "guardas_mina", "boss": true, "hp_mult": 4, "dmg_mult": 1.5, "scale": 1.4}]}
# Ficam no save: se o jogador se afastar e voltar, os que faltam reaparecem.
const ENEMY_NEAR := 900.0

func _spawn_enemies(qid: String, list: Array) -> void:
	_put(qid, "enemies", list)
	_keep_enemies(qid)

func _keep_enemies(qid: String) -> void:
	var st := state(qid)
	var list: Array = st.get("enemies", [])
	if list.is_empty() or player == null or world == null:
		return
	var sp = world.get("enemy_spawner")
	if sp == null or not sp.has_method("spawn_at"):
		return
	var inside = world.get("interior")
	for e in list:
		var left := int(e.get("left", 0))
		if left <= 0:
			continue
		# a área onde o inimigo vive: o mundo aberto, ou a construção indicada
		var area: Node = world
		var c := Vector2(float(e.get("x", 0)), float(e.get("y", 0)))
		if str(e.get("bid", "")) != "":
			area = inside if inside and str(inside.building.get("id", "")) == str(e.bid) else null
			if area:
				c = area.spot_pos(str(e.get("spot", "")))
		var live: Array = []
		for en in get_tree().get_nodes_in_group("enemies"):
			if is_instance_valid(en) and str(en.get_meta("quest_tag", "")) == str(e.tag) and not bool(en.get("is_dead")):
				live.append(en)
		if area == null or player.global_position.distance_to(c) > ENEMY_NEAR:
			if area == null:
				for en in live:          # fora da construção eles não existem
					en.queue_free()
			continue
		for i in range(live.size(), left):
			var p := c
			for _try in 10:
				p = c + Vector2.from_angle(randf() * TAU) * randf_range(0.0, float(e.get("spread", 60)))
				if area.is_walkable(p):
					break
			sp.spawn_at(str(e.get("enemy", "ogre")), p, e)

# Os bichos da missão que já caíram contam (save em que um caiu longe e não valeu)
func _conta_mortos(st: Dictionary, objs: Array) -> void:
	for o in objs:
		if not str(o.get("type", "")) in ["kill", "boss"] or not o.has("tag") or o.get("by_player", false):
			continue
		for e in st.get("enemies", []):
			if str(e.get("tag", "")) == str(o.tag) and e.has("left"):
				var id := str(o.get("id", ""))
				st.count[id] = maxi(int(st.count.get(id, 0)), int(e.get("qty", 1)) - int(e.left))

func _enemy_down(qid: String, tag: String) -> void:
	for e in state(qid).get("enemies", []):
		if str(e.get("tag", "")) == tag:
			e["left"] = maxi(0, int(e.get("left", 0)) - 1)

# ─── Pontos de interação da missão ───────────────────────────────────────────
# {"interact": [{"id": "portao", "place": "mina", "label": "Fechar", "anim": "plant",
#   "time": 1.2, "sprite": "res://...png", "after": "res://...png", "solid": false,
#   "solid_after": true, "needs": {"WOOD": 3}, "consume": true, "once": true,
#   "effects": {...}, "toast": "..."}]}
# Objetivo: {"type": "interact", "target": "portao"}. O estado (feito ou não) vai no save.
var _interacts := {}
const BICHO := preload("res://scripts/quest/QuestBicho.gd")

func _add_interacts(qid: String, list: Array) -> void:
	_put(qid, "interacts", list)
	_keep_interacts(qid)

# ─── O que a missão põe no mundo: inimigos e objetos ─────────────────────────
# Uma regra só para os dois. O save guarda o progresso (PROGRESS); o resto
# (onde fica, o que é, o que faz) vem sempre do JSON: mudar o JSON muda o jogo
# também em quem já passou daquele ponto. Chave: "tag"/"id", ou a posição na lista.
const PROGRESS := {"enemies": ["left"], "interacts": ["done"]}
const KEY := {"enemies": "tag", "interacts": "id"}

func _put(qid: String, kind: String, list: Array) -> void:
	var st := state(qid)
	if not st.has(kind):
		st[kind] = []
	for i in list.size():
		var e: Dictionary = (list[i] as Dictionary).duplicate(true)
		var key := str(e.get(KEY[kind], "%s_%s_%d" % [qid, str(st.get("node", "")), i]))
		e[KEY[kind]] = key
		var old: Dictionary = {}
		for s in st[kind]:
			if str(s.get(KEY[kind], "")) == key:
				old = s
		var fresh := old.is_empty()
		e["left"] = int(e.get("qty", 1))
		for k in PROGRESS[kind]:
			if old.has(k):
				e[k] = old[k]
		_place(qid, e, old)
		if fresh:
			st[kind].append(e)
		else:
			old.clear()
			old.merge(e)

# Onde fica: dentro de uma construção (o interior resolve o "spot") ou num
# lugar do mapa; sem lugar, perto do jogador na 1ª vez e depois onde ficou.
func _place(qid: String, e: Dictionary, old: Dictionary) -> void:
	var c := place_pos(qid, e)
	if c == Vector2.INF:
		c = Vector2(float(old.get("x", INF)), float(old.get("y", INF)))
	if c.x == INF and player:
		c = player.global_position + Vector2.from_angle(randf() * TAU) * 60.0
	e["bid"] = building_of_spec(qid, e)
	e["x"] = c.x
	e["y"] = c.y

# Ao carregar: refaz a partir do JSON tudo o que os nós já visitados puseram.
func _sync_with_data(qid: String) -> void:
	var st := state(qid)
	var q := QuestDB.get_quest(qid)
	var keep_node := str(st.get("node", ""))
	for node_id in st.get("path", []):
		var fx = q.get("nodes", {}).get(node_id, {}).get("on_enter", {})
		st["node"] = node_id
		for one in (fx if fx is Array else [fx]):
			_put(qid, "enemies", one.get("spawn_enemy", []))
			_put(qid, "interacts", one.get("interact", []))
	_put(qid, "interacts", q.get("interacts", []))
	st["node"] = keep_node

func _keep_interacts(qid: String) -> void:
	if world == null:
		return
	if is_instance_valid(world.interior):      # objetos de dentro: o interior aberto põe os novos
		world.interior._add_quest_interacts()
	var list: Array = state(qid).get("interacts", [])
	for i in list.size():
		var key := "%s:%d" % [qid, i]
		# o que é de dentro de uma construção nunca aparece na rua, mesmo sem achar a casa
		if (_interacts.has(key) and is_instance_valid(_interacts[key])) or list[i].has("building"):
			continue
		var n: QuestInteract = (BICHO if list[i].has("pousos") else QuestInteract).new()
		n.qs = self
		n.qid = qid
		n.spec = list[i]
		n.position = Vector2(float(list[i].x), float(list[i].y))
		_interacts[key] = n
		_add_pickup.call_deferred(n)

# ─── Agenda de NPC, conversas entre NPCs, pensamentos (formato v3) ───────────
# docs/prompts/ia_formato_v3.md. "schedules" troca a rotina do NPC enquanto a
# missão está ativa; "convos" tocam em balões quando os dois se encontram;
# "notices" mostram um pensamento do jogador ao chegar perto de um lugar.

var _sched_cache := {}       # "npc|hora" -> bloco (limpo a cada TICK)
var _convo_run := {}         # "qid:convo" -> {i, t, heard, pause}

func actor_id(qid: String, actor: String) -> String:
	var id = state(qid).get("actors", {}).get(actor)
	if id != null:
		return str(id)
	var spec = QuestDB.get_quest(qid).get("actors", {}).get(actor, {})
	return str(spec.get("npc", "")) if spec is Dictionary else ""

static func _in_hours(e: Dictionary, h: float) -> bool:
	if not e.has("from") and not e.has("to"):
		return true
	var a := float(e.get("from", 0))
	var z := float(e.get("to", 24))
	return (a <= z and h >= a and h < z) or (a > z and (h >= a or h < z))

# O que a missão deixa no mundo (objeto, agenda, conversa, aviso): só com ela
# ativa; com "while": "sempre", também depois do fim
func _dura(qid: String, e: Dictionary) -> bool:
	return status(qid) == "active" or status(qid) != "none" and str(e.get("while", "active")) == "sempre"

# Todas as começadas, as ativas na frente: a agenda delas vale antes
func _comecadas() -> Array:
	return active_ids() + GameData.quests.keys().filter(func(q): return status(q) != "active")

func _sched_live(qid: String, e: Dictionary, h: float) -> bool:
	if not _dura(qid, e):
		return false
	if e.has("nodes") and not str(state(qid).get("node", "")) in e.nodes:
		return false
	return _in_hours(e, h)

# Bloco de rotina vindo da agenda (vazio = segue a rotina normal)
func schedule_block(npc_id: String, h: float) -> Dictionary:
	var key := "%s|%.2f" % [npc_id, h]
	if _sched_cache.has(key):
		return _sched_cache[key]
	var out := {}
	for qid in _comecadas():
		for i in QuestDB.get_quest(qid).get("schedules", []).size():
			var e: Dictionary = QuestDB.get_quest(qid).schedules[i]
			if actor_id(qid, str(e.get("actor", ""))) != npc_id or not _sched_live(qid, e, h):
				continue
			out = _make_block(qid, i, e, npc_id)
			break
		if not out.is_empty():
			break
	_sched_cache[key] = out
	return out

func _make_block(qid: String, i: int, e: Dictionary, npc_id: String) -> Dictionary:
	var b := {"id": "q:%s:%d" % [qid, i], "from": e.get("from", 0), "to": e.get("to", 24),
		"actions": e.get("actions", ["look_around"]), "quest": qid, "sched": i,
		"secret": bool(e.get("secret", false)), "ja_la": bool(e.get("ja_la", false))}
	if bool(e.get("away", false)):
		b["away"] = true
		b["location"] = "away"
		return b
	var p := Vector2.INF
	if e.has("building") and npcs:
		var d: NpcDef = npcs.def_of(npc_id)
		if d:
			var bid := d.work_building if str(e.building) == "work" else d.building
			p = npcs.door_of(bid) + Vector2(0, 22)
	else:
		p = place_pos(qid, e)
	if p == Vector2.INF:
		return {}
	var off: Array = e.get("offset", [0, 0])
	b["location"] = "quest"
	b["points"] = [p + Vector2(float(off[0]), float(off[1]))]
	return b

func scheduled_ids(h: float) -> Array:
	var out: Array = []
	for qid in _comecadas():
		for e in QuestDB.get_quest(qid).get("schedules", []):
			if bool(e.get("away", false)) or not _sched_live(qid, e, h):
				continue
			var id := actor_id(qid, str(e.get("actor", "")))
			if id != "" and not id in out:
				out.append(id)
	return out

# Conversa entre dois NPCs da agenda: falas em balão, uma por vez, em ciclo
const CONVO_PAUSE := 14.0
func _update_convos(dt: float) -> void:
	if npcs == null or player == null:
		return
	var h := fmod(now_hours, 24.0)
	for qid in _comecadas():
		var q := QuestDB.get_quest(qid)
		for e in q.get("schedules", []):
			var cid := str(e.get("convo", ""))
			if cid == "" or not q.get("convos", {}).has(cid) or not _sched_live(qid, e, h):
				continue
			_run_convo(qid, cid, q.convos[cid], e, dt)
		# conversa sem agenda (tem "actor"): onde ele já está; sem "with", fala sozinho
		var all: Dictionary = q.get("convos", {})
		for cid in all:
			var c: Dictionary = all[cid]
			if c.has("actor") and _sched_live(qid, c, h) and DialogueRules.check(c.get("when", {}), env_for(qid)):
				_run_convo(qid, str(cid), c, c, dt)

# O corpo de quem está onde o jogador está: na sala aberta ou na rua
func _na_cena(id: String) -> VillagerNpc:
	if world and is_instance_valid(world.interior):
		return world.interior.pessoa(id)
	var n = npcs.npcs.get(id)
	return n if is_instance_valid(n) else null

# Convidado da sala fica sempre com "talking" (parado no lugar): ali vale a conversa aberta
func _com_jogador(n: VillagerNpc) -> bool:
	return n.talking if n.room == null else npcs.dialogue != null and npcs.dialogue.npc == n

func _run_convo(qid: String, cid: String, c: Dictionary, e: Dictionary, dt: float) -> void:
	var key := qid + ":" + cid
	var a := _na_cena(actor_id(qid, str(e.get("actor", ""))))
	var b := _na_cena(actor_id(qid, str(e.get("with", e.get("actor", "")))))
	var r: Dictionary = _convo_run.get(key, {"i": 0, "t": 0.0, "heard": 0, "pause": 0.0})
	_convo_run[key] = r
	if not is_instance_valid(a) or not is_instance_valid(b) or a.inside or b.inside \
			or _com_jogador(a) or _com_jogador(b) or not a._path.is_empty() or not b._path.is_empty() \
			or a.global_position.distance_to(b.global_position) > 90.0 or npcs.spotted_in_block(a) or npcs.spotted_in_block(b):
		return
	# chegou perto demais: ele percebe, para de falar e a rodada não conta
	if player.global_position.distance_to(a.global_position) < float(c.get("visto", 0.0)):
		r.i = 0
		r.heard = 0
		r.t = 0.0
		return
	if r.pause > 0.0:
		r.pause -= dt
		return
	r.t -= dt
	if r.t > 0.0:
		return
	var lines: Array = c.get("lines", [])
	if r.i >= lines.size():
		# fim da rodada: ouviu a maior parte?
		if r.heard * 2 > lines.size() and not state(qid).get("heard", []).has(cid):
			_overheard(qid, cid, c)
		r.i = 0
		r.heard = 0
		r.pause = CONVO_PAUSE
		return
	var ln: Dictionary = lines[r.i]
	var who: VillagerNpc = a if actor_id(qid, str(ln.get("who", ""))) == a.def.id else b
	var other: VillagerNpc = b if who == a else a
	var text := fill(qid, str(ln.get("text", "")))
	if other != who:
		who.face_at(other.global_position)
		other.face_at(who.global_position)
	who.say(text, SpeechBubble.read_time(text))
	if player.global_position.distance_to(who.global_position) <= float(c.get("radius", 150)):
		r.heard += 1
		PlayerLog.add("npc_said", {"npc": who.def.id, "text": text, "overheard": true})
	r.t = SpeechBubble.read_time(text) + 0.5
	r.i += 1

func _overheard(qid: String, cid: String, c: Dictionary) -> void:
	var st := state(qid)
	if not st.has("heard"):
		st["heard"] = []
	st.heard.append(cid)
	if c.has("fact") and npcs:
		npcs.learn(str(c.fact))
	PlayerLog.add("overheard", {"ref": cid, "quest": qid})
	if c.has("think") and player.has_method("think"):
		Caption.after(player.think.bind(fill(qid, str(c.think))))
	if c.has("effects"):
		apply(c.effects, null, qid)

# Pensamento do jogador ao chegar perto de algo
func _update_notices() -> void:
	if player == null:
		return
	var h := fmod(now_hours, 24.0)
	for qid in _comecadas():
		var st := state(qid)
		var list: Array = QuestDB.get_quest(qid).get("notices", [])
		for i in list.size():
			var n: Dictionary = list[i]
			var nid := str(n.get("id", str(i)))
			if st.get("noticed", []).has(nid) or not _sched_live(qid, n, h):
				continue
			var p := place_pos(qid, n)
			if p == Vector2.INF or player.global_position.distance_to(p) > float(n.get("radius", 80)):
				continue
			if not st.has("noticed"):
				st["noticed"] = []
			st.noticed.append(nid)
			if player.has_method("think"):
				player.think(fill(qid, str(n.get("text", ""))))
			if n.has("fact") and npcs:
				npcs.learn(str(n.fact))
			PlayerLog.add("noticed", {"ref": nid, "quest": qid})
			if n.has("effects"):
				apply(n.effects, null, qid)

# Interagir de missão dentro de uma construção ("home:ator" / "work:ator")
func building_of_spec(qid: String, spec: Dictionary) -> String:
	var b := str(spec.get("building", ""))
	var parts := b.split(":")
	if parts.size() < 2:
		return b
	var d: NpcDef = npcs.def_of(actor_id(qid, parts[1])) if npcs else null
	if d == null:
		return ""
	return d.work_building if parts[0] == "work" else d.building

func interacts_in(bid: String) -> Array:
	var out: Array = []
	for qid in GameData.quests:
		var list: Array = state(qid).get("interacts", [])
		for i in list.size():
			if str(list[i].get("bid", "")) == bid and _dura(qid, list[i]):
				out.append([qid, i])
	return out
