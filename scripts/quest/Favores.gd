extends RefCounted
class_name Favores
# Favores e checklists que chegam até o jogador (data/world/favores.json; docs/systems/FAVORES.md).
# Favor é uma missão comum (data/quests) com o bloco "chegada": aqui só se decide quando ele
# aparece e como; aceitar, contar e pagar é do QuestSystem. Um por vez, um por dia de jogo.
# world_flags.favores {dia: do último que chegou, feitos: {qid: {vezes, dia, fim, npc}}}
# O pedido aberto não vai no save: carregar o jogo desfaz a chegada, como na carga.

const ARQUIVO := "res://data/world/favores.json"

static var _d := {}
static var aberto := ""            # o favor que está chamando agora
var mgr: NpcManager
var fase := ""                     # "" | vem | espera | papo | carga
var _c := {}                       # a chegada em uso
var _dono := ""
var _presos: Array = []            # quem parou a rotina por causa do pedido
var _t := 0.0                      # paciência que resta
var _fala_em := 0.0
var _linha := 0
var _chamou := false
var _levando := ""                 # favor cuja carga está nas mãos
var _livre := 0.0                  # tempo livre na vila antes da primeira chegada da vida
var _primeira := -1.0              # quanto ele tem de juntar

static func dados() -> Dictionary:
	if _d.is_empty():
		_d = JSON.parse_string(FileAccess.get_file_as_string(ARQUIVO))
	return _d

func _init(m: NpcManager) -> void:
	mgr = m
	aberto = ""

# ─── O que ficou guardado ────────────────────────────────────────────────────

static func guardado() -> Dictionary:
	return GameData.world_flags.get("favores", {})

static func feito(qid: String) -> Dictionary:
	return guardado().get("feitos", {}).get(qid, {})

static func vez(qid: String) -> int:
	return int(feito(qid).get("vezes", 0))

static func _anota(qid: String) -> Dictionary:
	var g: Dictionary = GameData.world_flags.get_or_add("favores", {})
	return g.get_or_add("feitos", {}).get_or_add(qid, {})

static func lista() -> Array:
	return QuestDB.all().keys().filter(func(q): return QuestDB.get_quest(q).has("chegada"))

# A chegada desta vez: a da missão sobre o padrão; da segunda em diante, a variante ("volta")
static func chegada_de(qid: String, n: int) -> Dictionary:
	var q := QuestDB.get_quest(qid)
	var seu: Dictionary = q.get("chegada", {})
	var c: Dictionary = dados().chegada.merged(dados().get("jeito", {}).get(str(seu.get("como", "")), {}), true).merged(seu, true)
	return c.merged(q.get("volta", {}).get("chegada", {}), true) if n > 1 else c

# Nó em que o favor começa desta vez
static func no_inicial(qid: String) -> String:
	var q := QuestDB.get_quest(qid)
	var v: Dictionary = q.get("volta", {}) if vez(qid) > 1 else {}
	return str(v.get("start_node", q.get("start_node", "")))

# ─── Quando ──────────────────────────────────────────────────────────────────

# Há favor por vir? O que dura: um por vez e por dia, carga na rua, cena de missão por perto
func pode() -> bool:
	var p: Vector2 = mgr.player.global_position
	var r: Dictionary = dados().ritmo
	if aberto != "" or mgr.quests == null or not mgr.carga.fase in ["", "fim"] or int(guardado().get("dia", -1)) == mgr.day_number():
		return false
	var ativos: Array = mgr.quests.active_ids()
	if ativos.filter(func(q): return QuestDB.get_quest(q).has("chegada")).size() >= int(r.ativos):
		return false
	for qid in ativos:           # cena de missão por perto
		var st: Dictionary = mgr.quests.state(qid)
		for e in st.get("interacts", []) + st.get("enemies", []):
			if not bool(e.get("done", false)) and int(e.get("left", 1)) > 0 and e.has("x") \
					and p.distance_to(Vector2(e.x, e.y)) < float(r.cena_px):
				return false
	return true

# Dá para começar um pedido agora: vivo, na rua, sem luta
func _solto() -> bool:
	return not (mgr.player.is_dead or mgr.world.is_in_interior() or mgr.world.get_node("ActivityLogger").em_luta())

# O momento de alguém vir: também sem conversa, cena, balão ou legenda no meio
func momento() -> bool:
	if not pode() or not _solto() or mgr.get_tree().paused or Transition._busy or not SpeechBubble.focus.is_empty() \
			or mgr.dialogue.is_open():
		return false
	var legenda := mgr.get_tree().get_first_node_in_group(Caption.GROUP) as Caption
	return legenda == null or not legenda.showing()

# Quem pede pode parar o que está fazendo: acordado, na rua, sem briga, agenda nem missão
func _gente(id: String) -> VillagerNpc:
	var n = mgr.npcs.get(id)
	if not is_instance_valid(n) or not n.visible or n.inside or n.talking or not mgr.is_awake(n) or n.fight_target != null \
			or n._flee_left > 0.0 or n.escort_to != Vector2.INF or not mgr._quest_block(n.def, mgr.hour()).is_empty():
		return null
	for qid in mgr.quests.active_ids():
		if QuestDB.get_quest(qid).get("actors", {}).keys().any(func(a): return mgr.quests.actor_id(qid, a) == id):
			return null
	return n

func _ator(qid: String, ator: String) -> String:
	return str(QuestDB.get_quest(qid).get("actors", {}).get(ator, {}).get("npc", ""))

# Este favor pode chegar agora? [dono] ou [dono, outro]; [] = não
# pela_fala: o jogador é que vai até a pessoa, então a distância não conta
func serve(qid: String, pela_fala := false) -> Array:
	var r: Dictionary = dados().ritmo
	var q := QuestDB.get_quest(qid)
	var f := feito(qid)
	var n := int(f.get("vezes", 0))
	if n >= (int(r.vezes) if q.has("volta") else 1) or mgr.quests.status(qid) == "active":
		return []
	if n == 0 and mgr.quests.status(qid) != "none":
		return []
	if n > 0 and mgr.day_number() - int(f.dia) < int(q.volta.get("dias", r.volta_dias)):
		return []
	var c := chegada_de(qid, n + 1)
	if str(c.como) == "carga" and mgr.carga.fase != "":   # a peça anterior ainda está no chão
		return []
	var p: Vector2 = mgr.player.global_position
	var h := mgr.hour()
	var vila := str(c.get("vila", ""))
	if h < float(c.horas[0]) or h > float(c.horas[1]) or (vila != "" and mgr.village_at(p) != vila):
		return []
	var lugar: Dictionary = c.get("lugar", {})
	if not pela_fala and not lugar.is_empty() and p.distance_to(Vector2(lugar.x, lugar.y)) > float(lugar.get("radius", 200)):
		return []
	if not DialogueRules.check(c.get("when", {}), mgr.quests.env_for(qid)):
		return []
	var dono := _gente(_ator(qid, str(c.get("quem", "dono"))))
	if dono == null or mgr.village_mood(dono.def.village) != "" or dono.state.relation_to_player < int(r.relacao_min):
		return []
	var d := dono.global_position.distance_to(p)
	if not pela_fala and (d < float(c.px[0]) or d > float(c.px[1])):
		return []
	if str(c.como) != "conversa":
		return [dono]
	var outro := _gente(_ator(qid, str(c.get("com", "outro"))))
	if outro == null or outro == dono or outro.global_position.distance_to(dono.global_position) > float(c.junto):
		return []
	return [dono, outro]

func aparece() -> bool:
	if not momento():
		return false
	var l := lista()
	l.shuffle()
	for qid in l:
		var quem := serve(qid)
		if not quem.is_empty():
			return oferece(qid, quem)
	return false

# ─── Quem tem o que pedir (marca "?") ────────────────────────────────────────

# {npc id: favor}: o pedido aberto, ou todos os que só esperam o jogador falar
func quem_chama() -> Dictionary:
	if aberto != "":
		return {_dono: aberto}
	var out := {}
	if pode():
		for qid in lista():
			var quem := serve(qid, true)
			if not quem.is_empty():
				out.get_or_add(quem[0].def.id, qid)
	return out

# O jogador puxou conversa: quem tem favor pede na hora. false = o pedido já é a resposta (carga)
func puxa(n: VillagerNpc) -> bool:
	if aberto != "" or not _solto():
		return true
	var qid := str(quem_chama().get(n.def.id, ""))
	if qid == "" or not oferece(qid, serve(qid, true), true):
		return true
	return str(_c.como) != "carga"

# A fala com que ele abre a conversa enquanto o pedido está aberto
func materia(n: VillagerNpc) -> Dictionary:
	var l: Array = _c.get("chama", []) if aberto != "" and n.def.id == _dono else []
	if l.is_empty():
		return {}
	return {"text": mgr.quests.fill(aberto, str(l.pick_random())), "next": [], "tipo": "pedido", "sobre": [aberto]}

# ─── Como chega ──────────────────────────────────────────────────────────────

func oferece(qid: String, quem: Array, pela_fala := false) -> bool:
	var c := chegada_de(qid, vez(qid) + 1)
	var dono: VillagerNpc = quem[0]
	if str(c.como) == "carga":
		var ate := _destino(qid, c.get("ate", {}))
		if ate == Vector2.INF:
			return false
		mgr.carga.poe(dono, ate, c)
	var f := _anota(qid)
	f.merge({"vezes": int(f.get("vezes", 0)) + 1, "dia": mgr.day_number(), "fim": "", "npc": dono.def.id}, true)
	GameData.world_flags.favores["dia"] = mgr.day_number()
	aberto = qid
	_c = c
	_dono = dono.def.id
	_presos = []
	_t = float(c.espera_s)
	_fala_em = 0.0
	_linha = 0
	_chamou = false
	PlayerLog.add("favor", {"ref": qid, "npc": _dono, "village": dono.def.village, "como": "chegou"})
	match str(c.como):
		"corre":
			_presos = [dono]
			if pela_fala:          # ele já está ali: não corre nem grita
				fase = "espera"
				dono.start_escort(dono.global_position, 0, {"longe": INF})
			else:
				fase = "vem"
				_corre(dono)
				_diz(dono, "chama")
		"conversa":
			fase = "papo"
			_presos = quem
			var lado := Vector2(22, 0) if quem[1].global_position.x > dono.global_position.x else Vector2(-22, 0)
			dono.start_escort(dono.global_position, 0, {"longe": INF})
			quem[1].start_escort(dono.global_position + lado, 1, {"longe": INF})
			_chamou = pela_fala
		"carga":
			fase = "carga"
	return true

func _corre(dono: VillagerNpc) -> void:
	dono.start_escort(mgr.player.global_position, 0, {"longe": INF, "vel": float(_c.vel)})

# Onde a carga vai: um ponto {at, off} ou a porta de um ator
func _destino(qid: String, ate: Dictionary) -> Vector2:
	if ate.has("x"):
		return Vector2(ate.x, ate.y)
	var d: NpcDef = mgr.def_of(_ator(qid, str(ate.get("ator", ""))))
	if d == null:
		return Vector2.INF
	var porta := mgr.door_of(d.work_building if d.work_building != "" else d.building)
	return porta + Vector2(0, 22) if porta != Vector2.INF else Vector2.INF

# Fala da chegada: lista sorteada; o balão é o dos moradores
func _diz(n: VillagerNpc, chave: String) -> void:
	var l: Array = _c.get(chave, [])
	if not l.is_empty():
		n.say(mgr.fala(n, mgr.quests.fill(aberto, str(l.pick_random()))), 3.0)

# ─── Enquanto espera ─────────────────────────────────────────────────────────

func tick(dt: float) -> void:
	if mgr.quests == null:
		return
	_confere_ativos()
	if aberto != "":
		_espera(dt)
	elif not guardado().has("dia"):
		_primeira_vez(dt)
	elif randf() < dt / float(dados().ritmo.media_s):
		aparece()

# A primeira chegada da vida não é sorteio: vem com um pouco de tempo livre na vila
func _primeira_vez(dt: float) -> void:
	if _primeira < 0.0:
		var s: Array = dados().ritmo.primeira_s
		_primeira = randf_range(float(s[0]), float(s[1]))
	if momento() and mgr.village_at(mgr.player.global_position) != "":
		_livre += dt
		if _livre >= _primeira and aparece():
			_livre = 0.0
			_primeira = -1.0

func _espera(dt: float) -> void:
	var qid := aberto
	if mgr.quests.status(qid) == "active":
		fechar("aceitou")
		return
	if not mgr.is_alive(_dono):
		fechar("perdeu")
		return
	var dono = mgr.npcs.get(_dono)
	if not is_instance_valid(dono) or not mgr.is_awake(dono) or dono.inside or dono.fight_target != null or dono._flee_left > 0.0 \
			or mgr.village_mood(dono.def.village) != "":
		fechar("")
		return
	var p: Vector2 = mgr.player.global_position
	if fase == "carga":
		if mgr.carga.fase == "leva":       # pegou do outro lado: aceitou
			mgr.quests.start(qid, dono)
			mgr.quests.state(qid)["carga"] = QuestRules.node(qid)
			_levando = qid
			fechar("aceitou")
		elif mgr.carga.fase != "espera":
			fechar("ignorou")
		return
	if dono.talking:
		return
	var d: float = dono.global_position.distance_to(p)
	_t -= dt
	if _t <= 0.0 or d > float(_c.esquece):
		fechar("ignorou")
		return
	match fase:
		"vem":
			if d <= float(_c.perto) or d <= float(_c.perto) * 2.0 and dono._path.is_empty():   # não dá para chegar mais
				fase = "espera"
				dono.start_escort(dono.global_position, 0, {"longe": INF})
				dono.face_at(p)
				_diz(dono, "chama")
			elif dono.escort_to.distance_to(p) > 24.0:
				_corre(dono)
		"papo":
			_conversa(qid, dono, p, dt)

# Os dois falam alto, em voltas; chegando perto, o dono se vira e pede
func _conversa(qid: String, dono: VillagerNpc, p: Vector2, dt: float) -> void:
	if not _chamou and dono.global_position.distance_to(p) <= float(_c.abre):
		_chamou = true
		dono.face_at(p)
		_diz(dono, "chama")
		_fala_em = 3.0 + float(_c.pausa)
		return
	_fala_em -= dt
	var linhas: Array = _c.get("conversa", [])
	if _fala_em > 0.0 or linhas.is_empty() or _presos.size() < 2 or not is_instance_valid(_presos[1]):
		return
	var ln: Dictionary = linhas[_linha % linhas.size()]
	var quem: VillagerNpc = _presos[1] if _ator(qid, str(ln.get("quem", "dono"))) == _presos[1].def.id else dono
	var texto: String = mgr.quests.fill(qid, str(ln.text))
	quem.face_at((_presos[1] if quem == dono else dono).global_position)
	quem.say(texto, SpeechBubble.read_time(texto))
	PlayerLog.add("npc_said", {"npc": quem.def.id, "text": texto, "overheard": true})
	_linha += 1
	_fala_em = SpeechBubble.read_time(texto) + float(_c.pausa)

# O jogador disse não (efeito {"quest": {"recusa": true}})
func recusa(qid: String) -> void:
	if aberto == qid:
		fechar("recusou")

# como: aceitou | recusou | ignorou | perdeu | "" (o mundo interrompeu)
func fechar(como: String) -> void:
	if aberto == "":
		return
	var qid := aberto
	var dono = mgr.npcs.get(_dono)
	var vivo := is_instance_valid(dono)
	aberto = ""
	fase = ""
	for n in _presos:
		if is_instance_valid(n):
			n.stop_escort()
	_presos = []
	if str(_c.como) == "carga" and como != "aceitou" and mgr.carga.fase == "espera":
		mgr.carga._acaba("")
	if como == "":
		return
	_anota(qid)["fim"] = como
	if como == "ignorou" and vivo:
		var l: Array = _c.get("desiste", [])
		if not l.is_empty():
			dono.say(mgr.fala(dono, str(l.pick_random())), 3.0)
	_registra(qid, _dono, como)

func _registra(qid: String, id: String, como: String) -> void:
	var d: NpcDef = mgr.def_of(id)
	PlayerLog.add("favor", {"ref": qid, "npc": id, "village": d.village if d else "", "como": como})
	if not como in dados().noticia:
		return
	mgr.record_event("favor", {"quest": qid, "npc": id, "como": como}, mgr.player.global_position, [id])
	var fx: Dictionary = dados().valor.get(como, {})
	var s := mgr.state(id)
	s.relation_to_player += int(fx.get("relation", 0))
	s.trust = clampi(s.trust + int(fx.get("trust", 0)), 0, 100)
	mgr.commit(s)

# Favor aceito: morto o dono, vai junto; carga largada acaba com ele
func _confere_ativos() -> void:
	for qid in mgr.quests.active_ids():
		if not QuestDB.get_quest(qid).has("chegada"):
			continue
		var st: Dictionary = mgr.quests.state(qid)
		var id := str(feito(qid).get("npc", st.get("giver", "")))
		if id != "" and not mgr.is_alive(id):
			_encerra(qid, id, "perdeu")
		elif st.get("carga") == QuestRules.node(qid) and mgr.carga.quem == null:
			if _levando == qid:
				_encerra(qid, id, "largou")
			else:                      # o jogo foi carregado no caminho: como se não tivesse vindo
				GameData.quests.erase(qid)
				_anota(qid)["vezes"] = vez(qid) - 1
				GameData.world_flags.favores.erase("dia")

func _encerra(qid: String, id: String, como: String) -> void:
	mgr.quests._finish_plain(qid, "failed")
	mgr.quests.state(qid)["ending"] = como
	_anota(qid)["fim"] = como
	_registra(qid, id, como)
