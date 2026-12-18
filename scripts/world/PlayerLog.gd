extends RefCounted
class_name PlayerLog
# Registro COMPLETO do que o jogador faz (diário de ações), separado da matriz
# (WorldMemory, que guarda só o que os NPCs podem saber). Tudo entra aqui:
# andar entre lugares, entrar em casas, conversar, cada pergunta, pegar e
# perder itens, dinheiro, equipar, feitiços, golpes, dano, mortes, missões,
# reputação, crimes, salvar...
# Ações repetidas em sequência (mesmo tipo e dados, mesmo lugar, dentro de
# MERGE_SECONDS) viram uma entrada com contador "x" para o log não estourar.
# GameData.player_counts guarda os totais de sempre (não somem com o limite).

const MAX_ENTRIES := 5000
const MERGE_SECONDS := 60.0

# Contexto atual (posto pelo ActivityLogger): dia, hora e lugar
static var day := 0
static var hour := 12.0
static var place := ""

# Registra uma ação. qty soma no contador (ex.: dano recebido, moedas).
static func add(type: String, data: Dictionary = {}, qty := 1.0) -> Dictionary:
	var pt := snappedf(GameData.playtime, 0.1)
	_count(type, data, qty)
	_tag(type, data)
	# toda ação pode cumprir objetivo de missão (QuestSystem.on_log)
	var tree := Engine.get_main_loop() as SceneTree
	if tree:
		tree.call_group("quest_system", "on_log", type, data, qty)
		if data.has("text"):
			tree.call_group("world_memory", "perceive", data)
	var log: Array = GameData.player_log
	if not log.is_empty():
		var last: Dictionary = log[log.size() - 1]
		if str(last.get("t", "")) == type and str(last.get("p", "")) == place \
				and last.get("d", {}) == data and pt - float(last.get("pt", 0.0)) < MERGE_SECONDS \
				and int(last.get("day", -1)) == day:
			last["x"] = int(last.get("x", 1)) + 1
			last["q"] = snappedf(float(last.get("q", 1.0)) + qty, 0.01)
			last["pt"] = pt
			return last
	var e := {"t": type, "d": data, "day": day, "h": snappedf(hour, 0.1), "p": place, "pt": pt}
	if qty != 1.0:
		e["q"] = snappedf(qty, 0.01)
	log.append(e)
	if log.size() > MAX_ENTRIES:
		GameData.player_log = log.slice(log.size() - MAX_ENTRIES)
	return e

static func _count(type: String, data: Dictionary, qty: float) -> void:
	var c: Dictionary = GameData.player_counts
	c[type] = float(c.get(type, 0.0)) + qty
	for k in ["enemy", "item", "npc", "spell", "action", "quest", "event"]:
		if data.has(k):
			var key := "%s:%s" % [type, str(data[k])]
			c[key] = float(c.get(key, 0.0)) + qty
			break
	_fame(type, data, qty)

# ─── Fama: índice leve para a matriz ─────────────────────────────────────────
# Cada ação com peso soma em GameData.player_fame[vila] (good/bad e por tipo).
# Consulta é O(vilas): renown("x") junta a fama da vila com a das aliadas
# (mesma região, ou world_flag "ally_a_b"), com peso menor — o rei de uma
# cidade sabe o que você fez na cidade aliada sem varrer o registro.
const FAME := {
	"kill": 1.0, "boss_kill": 6.0, "saved_npc": 4.0, "helped": 2.0, "request_paid": 2.0,
	"deal": 1.0, "harvest": 0.1, "fed_village": 3.0,
	"theft": -3.0, "npc_dead": -10.0, "crime_reported": -2.0, "escort_fled": -3.0,
	"npc_hurt_by_player": -1.0,
}
const ALLY_WEIGHT := 0.5
const FAR_WEIGHT := 0.1

static func _fame(type: String, data: Dictionary, qty: float) -> void:
	var w := float(FAME.get(type, 0.0))
	if type == "quest" and str(data.get("status", "")) in ["done", "completed"]:
		w = 5.0
	if w == 0.0:
		return
	var vid := str(data.get("village", place))
	if not _villages().has(vid):
		return
	var f: Dictionary = GameData.player_fame.get(vid, {})
	var amt := w * (qty if type == "harvest" else 1.0)
	var k := "good" if amt > 0 else "bad"
	f[k] = snappedf(float(f.get(k, 0.0)) + absf(amt), 0.01)
	f[type] = int(f.get(type, 0)) + 1
	GameData.player_fame[vid] = f

static func _villages() -> Dictionary:
	var v = GameData.world_manifest().get("villages", {})
	return v if v is Dictionary else {}

static func allied(a: String, b: String) -> bool:
	return WorldMemory.allied(a, b)

# Fama vista de uma vila: {"good", "bad", "score", "from": vila que mais pesou, "deed": ato mais comum}
static func renown(vid: String) -> Dictionary:
	var good := 0.0
	var bad := 0.0
	var top := ""
	var top_v := 0.0
	var deeds := {}
	for other in GameData.player_fame:
		var w := 1.0 if other == vid else (ALLY_WEIGHT if allied(vid, str(other)) else FAR_WEIGHT)
		var f: Dictionary = GameData.player_fame[other]
		var g := float(f.get("good", 0.0)) * w
		var b := float(f.get("bad", 0.0)) * w
		good += g
		bad += b
		if g + b > top_v:
			top_v = g + b
			top = str(other)
		for t in f:
			if t != "good" and t != "bad":
				deeds[t] = float(deeds.get(t, 0.0)) + float(f[t]) * w
	var deed := ""
	var dv := 0.0
	for t in deeds:
		if deeds[t] > dv:
			dv = deeds[t]
			deed = str(t)
	return {"good": snappedf(good, 0.1), "bad": snappedf(bad, 0.1), "score": snappedf(good - bad, 0.1), "from": top, "deed": deed}

# ─── Tags: memória permanente de ações especiais ─────────────────────────────
# Toda entrada marca "tipo:id" (e "tipo:ref") e as "tags" que o JSON deu
# (["monolito", "fluxo"]). Cada tag guarda vezes, 1º e último dia e o lugar.
# Não some com o limite do registro; consulta direta: has_tag / tag_info.
static func _tag(type: String, data: Dictionary) -> void:
	var list: Array = (data.get("tags", []) as Array).duplicate() if data.get("tags") is Array else []
	for k in ["id", "ref"]:
		if data.has(k):
			list.append("%s:%s" % [type, str(data[k])])
	for t in list:
		var r: Dictionary = GameData.player_tags.get(str(t), {"n": 0, "first": day})
		r["n"] = int(r.n) + 1
		r["last"] = day
		r["place"] = place
		GameData.player_tags[str(t)] = r

static func has_tag(t: String) -> bool:
	return GameData.player_tags.has(t)

static func tag_info(t: String) -> Dictionary:
	return GameData.player_tags.get(t, {})

static func count(key: String) -> float:
	return float(GameData.player_counts.get(key, 0.0))

# Últimas n entradas, da mais nova para a mais velha
static func recent(n := 50, type := "") -> Array:
	var out: Array = []
	var log: Array = GameData.player_log
	for i in range(log.size() - 1, -1, -1):
		if type == "" or str(log[i].get("t", "")) == type:
			out.append(log[i])
			if out.size() >= n:
				break
	return out

# Espelha da matriz o que é feito do jogador (mortes de inimigo, crimes...)
static func from_world(ev: Dictionary) -> void:
	var t := str(ev.get("type", ""))
	var d: Dictionary = ev.get("data", {})
	if t in ["npc_hurt", "world_event"] or str(d.get("by", "")) == "guard":
		return
	if t == "visit":
		return      # o ActivityLogger já registra a chegada ("enter_place")
	add(t, d)

# ─── Texto ───────────────────────────────────────────────────────────────────

static func _npc(id) -> String:
	var mgr = Engine.get_main_loop().root.get_tree().get_first_node_in_group("world_memory") if Engine.get_main_loop() else null
	if mgr and mgr.has_method("def_of"):
		var d = mgr.def_of(str(id))
		if d:
			return d.display_name
	return str(id)

static func describe(e: Dictionary) -> String:
	var d: Dictionary = e.get("d", {})
	var q := float(e.get("q", 1.0))
	var x := int(e.get("x", 1))
	var item := ItemConfig.item_name(int(d.get("item", 0))) if d.has("item") else ""
	var s := ""
	match str(e.get("t", "")):
		"enter_place": s = "Chegou em %s" % WorldMemory.place_name(str(d.get("place", "")))
		"leave_place": s = "Saiu de %s (%d s lá)" % [WorldMemory.place_name(str(d.get("place", ""))), int(d.get("secs", 0))]
		"travel": s = "Andou %d passos" % int(q / 16.0)
		"enter_building": s = "Entrou numa construção (%s)" % str(d.get("use", "casa"))
		"exit_building": s = "Saiu da construção"
		"talk": s = "Conversou com %s" % _npc(d.get("npc", ""))
		"ask": s = "Perguntou a %s: \"%s\"" % [_npc(d.get("npc", "")), str(d.get("topic", ""))]
		"got_item": s = "Pegou %s x%d" % [item, int(q)]
		"lost_item": s = "Usou/perdeu %s x%d" % [item, int(q)]
		"money": s = ("Ganhou %d moedas" if q >= 0 else "Gastou %d moedas") % absi(int(q))
		"equip": s = "Equipou %s (%s)" % [item, str(d.get("slot", ""))]
		"unequip": s = "Desequipou %s (%s)" % [item, str(d.get("slot", ""))]
		"action": s = "Usou %s" % str(d.get("action", ""))
		"spell_learned": s = "Aprendeu o feitiço %s" % SpellConfig.spell_name(str(d.get("spell", "")))
		"spell_slot": s = "Pôs %s no botão %s" % [SpellConfig.spell_name(str(d.get("spell", ""))), str(d.get("button", ""))]
		"hurt": s = "Levou %d de dano" % int(q)
		"healed": s = "Recuperou %d de vida" % int(q)
		"death", "player_down": s = "Caiu em combate"
		"level_up": s = "Subiu para o nível %d" % int(d.get("level", 0))
		"evolved": s = "Evoluiu para o estágio %d" % int(d.get("stage", 0))
		"kill": s = "Matou %s" % EnemyConfig.display_name(str(d.get("enemy", "")))
		"boss_kill": s = "Derrotou o chefe %s" % EnemyConfig.display_name(str(d.get("enemy", "")))
		"plant": s = "Plantou trigo"
		"harvest": s = "Colheu trigo"
		"sleep": s = "Dormiu %d h" % roundi(float(d.get("hours", 0.0)))
		"map_open": s = "Abriu o mapa"
		"npc_dead": s = "Matou %s" % _npc(d.get("npc", ""))
		"npc_said": s = "%s disse: \"%s\"" % [_npc(d.get("npc", "")), str(d.get("text", ""))]
		"theft": s = "Roubou de %s%s" % [_npc(d.get("npc", "")), " (pego!)" if d.get("caught", false) else ""]
		"crime_unseen": s = "Crime sem testemunha (%s)" % str(d.get("reason", ""))
		"crime_reported": s = "Foi denunciado (%s)" % str(d.get("reason", ""))
		"saved_npc": s = "Salvou %s" % _npc(d.get("npc", ""))
		"introduced": s = "Disse o nome a %s" % _npc(d.get("npc", ""))
		"helped": s = "Ajudou %s" % _npc(d.get("npc", ""))
		"fed_village": s = "Vendeu comida a %s na fome" % WorldMemory.place_name(str(d.get("village", "")))
		"quest": s = "Missão %s: %s" % [str(d.get("quest", "")), str(d.get("status", ""))]
		"quest_done": s = "Concluiu a missão %s" % str(d.get("quest", ""))
		"learned_fact": s = "Descobriu: %s" % str(d.get("title", ""))
		"request_paid": s = "Recebeu %d moedas por um pedido" % int(d.get("coins", 0))
		"rep": s = "Reputação em %s: %+d (%s)" % [WorldMemory.place_name(str(d.get("village", ""))), int(q), str(d.get("reason", ""))]
		"interact": s = "%s (%s)" % [str(d.get("label", "Interagiu")), str(d.get("id", ""))]
		"surrender": s = "Rendeu-se aos guardas de %s" % WorldMemory.place_name(str(d.get("village", "")))
		"escort_fled": s = "Fugiu da escolta em %s" % WorldMemory.place_name(str(d.get("village", "")))
		"judged": s = "Julgado em %s: %s" % [WorldMemory.place_name(str(d.get("village", ""))),
			{"fine": "pagou multa de %d" % int(d.get("fine", 0)), "pardon": "perdoado", "pardon_denied": "perdão negado",
			"cell": "noite na cela", "refuse": "recusou e fugiu"}.get(str(d.get("outcome", "")), str(d.get("outcome", "")))]
		"deal": s = "Acordo com %s (reputação %+d%s)" % [_npc(d.get("npc", "")), int(d.get("rep", 0)), ", pagou %d" % int(d.pay) if int(d.get("pay", 0)) > 0 else ""]
		"new_day": s = "Começou o dia %d" % int(d.get("day", 0))
		"saved": s = "Salvou o jogo"
		_: s = "%s %s" % [str(e.get("t", "")), JSON.stringify(d)]
	if x > 1 and not str(e.get("t", "")) in ["hurt", "healed", "money", "travel", "got_item", "lost_item", "rep"]:
		s += " (x%d)" % x
	return s
