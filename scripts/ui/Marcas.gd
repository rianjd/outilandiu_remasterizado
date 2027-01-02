extends Node
class_name Marcas
# Marcas sobre os moradores (data/ui/marcas.json): "!" = é com ele o passo de uma missão em
# andamento; "?" = falar com ele começa uma. Missão que começa no mundo (descoberta) não dá "?".
# O mapa pergunta aqui também (no_mapa): uma regra só para a cabeça e para o papel.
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
	# dentro de uma construção, quem está na sala
	for n in (mgr.world.interior.people() if mgr.world.is_in_interior() else mgr.npcs.values()):
		if not is_instance_valid(n):
			continue
		var m := ""
		if not some and n.is_visible_in_tree() and not n.inside and (n.room != null or not n.talking) and mgr.is_awake(n) \
				and not n._lids.visible and n.fight_target == null and p.distance_to(n.global_position) <= alcance:
			m = de(n, chamam)
		_poe(n, m)

# Que marca este morador tem agora ("" = nenhuma); "!" vale mais que "?"
func de(n: VillagerNpc, chamam: Dictionary) -> String:
	return _de(n.def, n, chamam)[0]

# [marca, missões]. Sem corpo no mundo (n = null), o contexto sai de um boneco.
# todas: o mapa quer cada missão que passa por ele; a cabeça para na primeira
func _de(d: NpcDef, n: VillagerNpc, chamam: Dictionary, todas := false) -> Array:
	var env := {"npc_id": d.id, "role": d.role, "village": d.village, "species": d.species}
	var ctx := {}                # o contexto inteiro só se algum tópico pedir
	var quais: Array = []
	for qid in mgr.quests.active_ids():
		if _passo(qid, env) or _algum(_indice(_anda, qid, ["goto", "complete_obj"]), qid, d, n, env, ctx, ["goto", "complete_obj"]):
			quais.append(qid)
			if not todas:
				break
	if not quais.is_empty():
		return ["!", quais]
	if chamam.has(d.id):
		return ["?", [str(chamam[d.id])]]
	for qid in QuestDB.all():
		var q := QuestDB.get_quest(qid)
		if q.has("chegada") or not str(q.get("tipo", "")) in dados().abrem or mgr.quests.status(qid) == "active" \
				or mgr.quests.status(qid) != "none" and not bool(q.get("repeatable", false)):
			continue
		if _algum(_indice(_comeca, qid, ["start"]), qid, d, n, env, ctx, ["start"]) and mgr.quests.can_start_in_order(qid):
			return ["?", [qid]]
	return ["", []]

# O passo de agora da missão é conversar com esta pessoa?
func _passo(qid: String, env: Dictionary) -> bool:
	var feitos: Dictionary = mgr.quests.state(qid).get("obj", {})
	return mgr.quests.current_node(qid).get("objectives", []).any(func(o):
		return str(o.get("type", "")) in ["talk", "manual"] and o.has("actor") and not feitos.has(str(o.get("id", ""))) \
			and QuestRules.is_actor(qid, str(o.actor), env) and DialogueRules.check(o.get("when", {}), mgr.quests.env_for(qid)))

# ─── No mapa ────────────────────────────────────────────────────────────────

# [{m, world, r, qid, name, anel}]: r = 0 é o ponto certo; anel = o mapa ainda não
# desenha círculo ali. visto: o mapa já revelou o ponto? Chamado só ao abrir o mapa.
func no_mapa(visto: Callable) -> Array:
	var out: Array = []
	var qs := mgr.quests
	if not Settings.marcas or qs == null or mgr.player == null or mgr.player.is_dead or not mgr.loaded:
		return out
	var chamam: Dictionary = mgr.favores.quem_chama()
	var gente := {}              # qid com "!" -> [[def, onde]]
	for vid in mgr.villages:
		for d in mgr.villages[vid].npcs:
			if not mgr.is_alive(d.id):
				continue
			var n = mgr.npcs.get(d.id)
			var achado := _de(d, n if is_instance_valid(n) else null, chamam, true)
			if achado[0] == "":
				continue
			var onde := _onde(d, visto)
			if achado[0] == "!":
				for qid in achado[1]:
					gente.get_or_add(qid, []).append([d, onde])
			elif not onde.is_empty():
				out.append(_sinal("?", onde, achado[1][0], mgr.knows_name(d.id), d.display_name))
	for qid in qs.active_ids():
		if qs.is_unknown(qid):
			continue
		var titulo := qs.display_title(qid)
		var certos: Array = []
		for e in gente.get(qid, []):
			if not e[1].is_empty() and float(e[1].r) == 0.0:
				certos.append(_sinal("!", e[1], qid, true, titulo))
		# lugar fixo que a missão já contou e o mapa já mostra
		var st := qs.state(qid)
		for o in qs.current_node(qid).get("objectives", []):
			if st.get("places", {}).has(str(o.get("place", ""))) and not st.get("obj", {}).has(str(o.get("id", ""))):
				var p := qs.place_pos(qid, o)
				if p.is_finite() and visto.call(p):
					certos.append(_sinal("!", {"world": p, "r": 0.0}, qid, true, titulo))
		if certos.is_empty():
			for a in qs.search_areas(qid):       # no meio do círculo que o mapa já faz
				certos.append(_sinal("!", a, qid, true, titulo))
		if certos.is_empty():
			for e in gente.get(qid, []):
				if not e[1].is_empty():
					certos.append(_sinal("!", e[1], qid, true, titulo))
					certos[-1].anel = true
		out.append_array(certos)
	return out

func _sinal(m: String, onde: Dictionary, qid: String, sabe: bool, nome: String) -> Dictionary:
	return {"m": m, "world": onde.world, "r": float(onde.r), "anel": m == "?" and float(onde.r) > 0.0,
		"qid": qid, "name": nome if sabe else "alguém"}

# Onde o papel põe esta pessoa: o ponto, se foi vista há pouco; senão um círculo
# na casa (ou onde foi vista). {} = o jogador não conhece nem ela nem o lugar
func _onde(d: NpcDef, visto: Callable) -> Dictionary:
	var ult := Vector2.INF
	var ha := INF
	var n = mgr.npcs.get(d.id)
	var r: Dictionary = mgr.paradeiro.vistos.get(d.id, {})
	if is_instance_valid(n):
		ult = mgr.door_of(str(n.room.building.get("id", ""))) if n.room else n.global_position
		ha = 0.0
	elif not r.is_empty():
		ult = r.pos
		ha = mgr.abs_hour() - float(r.t)
	if ult.is_finite() and not visto.call(ult):
		ult = Vector2.INF
	if ult.is_finite() and ha <= float(dados().mapa.visto_h):
		return {"world": ult, "r": 0.0}
	if bool(mgr.block_for(d, mgr.hour()).get("away", false)):
		return {}
	var casa := mgr.door_of(d.building) if d.building != "" else Vector2.INF
	if casa.is_finite() and visto.call(casa):
		return mgr.quests._area_at({"bid": d.building})
	return mgr.quests._area_at({"x": ult.x, "y": ult.y}) if ult.is_finite() else {}

# Tópicos da missão que o jogador puxa e que chegam a um destes efeitos
func _indice(cache: Dictionary, qid: String, chaves: Array) -> Array:
	if not cache.has(qid):
		cache[qid] = QuestDB.get_quest(qid).get("topics", []).filter(func(t):
			return not bool(t.get("follow_only", false)) and _chega(t, qid, chaves, {}, 0))
	return cache[qid]

func _algum(lista: Array, qid: String, d: NpcDef, n: VillagerNpc, env: Dictionary, ctx: Dictionary, chaves: Array) -> bool:
	for t in lista:
		# só vale o que é com uma pessoa: pergunta que qualquer um ouve não marca a vila toda
		var r: Dictionary = t.get("requires", {})
		if not (r.get("quest_actor", {}).has(qid) or r.has("npc_id") or r.has("flag")):
			continue
		# quem não é a pessoa pedida cai sem montar o contexto
		if ["quest_actor", "npc_id"].any(func(k): return r.has(k) and not DialogueRules.check({k: r[k]}, env)):
			continue
		if ctx.is_empty():
			ctx.merge(mgr.context(n) if n else _contexto_de_longe(d))
		if _chega(t, qid, chaves, ctx, 0):
			return true
	return false

func _contexto_de_longe(d: NpcDef) -> Dictionary:
	var b := VillagerNpc.new()
	b.def = d
	b.state = mgr.state(d.id)
	b.position = mgr.door_of(d.building) if d.building != "" else mgr.villages[d.village].center
	var c := mgr.context(b)
	b.free()
	return c

# O tópico (ou o que vem depois dele) tem o efeito? Sem contexto, olha só o dado
func _chega(t: Dictionary, qid: String, chaves: Array, ctx: Dictionary, fundo: int) -> bool:
	if t.is_empty() or fundo > 5 or not ctx.is_empty() and not DialogueRules.check(t.get("requires", {}), ctx):
		return false
	for r in [t] + t.get("replies", []):
		if not ctx.is_empty() and not DialogueRules.check(r.get("when", {}), ctx):
			continue
		var e: Dictionary = r.get("effects", {}).get("quest", {})
		if str(e.get("id", qid)) == qid and chaves.any(func(k): return e.has(k) and not (k == "start" and bool(e.get("unknown", false)))):
			return true
		for prox in r.get("next", []):
			var filho: Dictionary = prox if prox is Dictionary else mgr.topics().get_topic(str(prox))
			if _chega(filho, qid, chaves, ctx, fundo + 1):
				return true
	return false

# ─── Na conversa: "!" na frente da fala que leva uma missão em andamento adiante ─

const PASSOS := ["goto", "complete_obj", "set", "add", "take", "give", "reveal"]

# "Sabe onde está X?" de quem uma missão em andamento manda procurar
func procurado(t: Dictionary) -> bool:
	var id := str(t.get("id", ""))
	if not id.begins_with("ask_about:"):
		return false
	var d := mgr.def_of(id.get_slice(":", 1))
	return d != null and d.id in mgr._quest_talk_people(d.village)

# Esta opção (ou o que vem depois dela) traz algo novo para uma missão em andamento?
func anda(n: VillagerNpc, t: Dictionary, ctx: Dictionary) -> bool:
	if not Settings.marcas or mgr.quests == null:
		return false
	if procurado(t):
		return true
	var ativas: Array = mgr.quests.active_ids()
	var fatos := {}
	for qid in ativas:
		if not _fatos.has(qid):
			_fatos[qid] = {}
			mgr.flow._fatos_de(QuestDB.get_quest(qid), _fatos[qid])
		fatos.merge(_fatos[qid])
	return _traz(t, ctx, ativas, fatos, n, 0)

var _fatos := {}                # qid -> fatos de que ela precisa

func _traz(t: Dictionary, ctx: Dictionary, ativas: Array, fatos: Dictionary, n: VillagerNpc, fundo: int) -> bool:
	if t.is_empty() or fundo > 5 or fundo > 0 and not DialogueRules.check(t.get("requires", {}), ctx):
		return false
	var dela: bool = str(t.get("quest_id", "")) in ativas
	var ja: bool = n.state.asked.has(str(t.get("id", "")))
	for r in [t] + t.get("replies", []):
		if not DialogueRules.check(r.get("when", {}), ctx):
			continue
		var fx: Dictionary = r.get("effects", {})
		var aprende = fx.get("learn", [])
		if (aprende if aprende is Array else [aprende]).any(func(f): return (dela or fatos.has(str(f))) and not GameData.knows.has(str(f))):
			return true
		var e: Dictionary = fx.get("quest", {})
		# o passo vale sempre; a conta e o presente, só na primeira vez
		if (dela or str(e.get("id", "")) in ativas) and (e.has("goto") or e.has("complete_obj") or not ja and PASSOS.any(func(k): return e.has(k))):
			return true
		for prox in r.get("next", []):
			if _traz(prox if prox is Dictionary else mgr.topics().get_topic(str(prox)), ctx, ativas, fatos, n, fundo + 1):
				return true
		if r != t:
			break                 # vale a primeira resposta que serve
	return false

static var _icones := {}

# O "!" pequeno das opções; sem = o mesmo espaço, vazio
static func icone(sim: bool) -> Texture2D:
	if not _icones.has(sim):
		var o: Dictionary = dados().opcao
		var k := int(o.escala)
		var w := str(o.desenho[0]).length()
		var im := Image.create_empty(w + 1, o.desenho.size() + 1, false, Image.FORMAT_RGBA8)
		for passo in ([[1, true], [0, false]] if sim else []):
			for y in o.desenho.size():
				for x in w:
					var c := str(o.desenho[y])[x]
					if c != ".":
						im.set_pixel(x + passo[0], y + passo[0], Color(str(dados().sombra if passo[1] else dados().marcas["!"]["luz" if c == "+" else "cor"])))
		im.resize(im.get_width() * k, im.get_height() * k, Image.INTERPOLATE_NEAREST)
		_icones[sim] = ImageTexture.create_from_image(im)
	return _icones[sim]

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
