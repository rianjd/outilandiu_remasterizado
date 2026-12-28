extends RefCounted
class_name Forasteiros
# A relação entre os povos na rua (docs/systems/RELACOES_NO_JOGO.md):
#   - o guarda que repara num forasteiro: olha, segue de longe ou barra. Barrar é avisar
#     ("avisos" do temperamento), depois levar até o portão; só vira caçada se o jogador fugir;
#   - o que se vê do jogador na rua, uma vez por segundo: gatilho "visto" das reações;
#   - dois NPCs de povos diferentes que se cruzam: quem gosta mais fala primeiro;
#   - o lugar de deixar presente (povos.deixa).
# world_flags.avisos {vila: {dia, n: avisos de hoje, fora: já saiu escoltado, passe: dia do passe livre}}

const TILE := 16.0
const PERTO := 84.0                # quem segue fica a esta distância
const FALA_PERTO := 120.0          # o aviso é dado de perto
const VER := 1.0                   # s entre duas olhadas
const ENCONTRO := 6.0              # s entre dois encontros
const DESCANSO_MS := 60000         # o mesmo NPC não volta a puxar conversa antes disto

var mgr: NpcManager
var vila := ""
var guarda: VillagerNpc            # quem repara no jogador agora
var modo := ""                     # "", olha, segue, barra
var avisou := ""                   # id de quem deu o último aviso
var escolta: Array = []
var _portao := Vector2.INF
var _espera := 0.0                 # s até o próximo aviso
var _longe := 0.0
var _parado := 0.0                 # escolta: s com os guardas parados à espera dele
var _ver := 0.0
var _encontro := 0.0
var _quieto := 0.0                 # s que o jogador está parado
var _onde := Vector2.INF
var _chegou := 0.0                 # hora em que entrou na vila
var _saudou := {}                  # id -> msec
var _deixas := {}                  # povo -> GiftSpot

func _init(m: NpcManager) -> void:
	mgr = m

func tick(dt: float) -> void:
	var p := mgr.player
	var agora := mgr.village_at(p.global_position)
	if agora != vila:
		_saiu()
		vila = agora
		_chegou = mgr.abs_hour()
		_poe_deixa()
	_ver += dt
	if _ver >= VER:
		_olha_jogador(_ver)
		_ver = 0.0
	_encontro += dt
	if _encontro >= ENCONTRO:
		_encontro = 0.0
		_encontros()
	if escolta.is_empty():
		_repara(dt)
	else:
		_leva(dt)

func registro(vid: String) -> Dictionary:
	var todos: Dictionary = GameData.world_flags.get("avisos", {})
	var r: Dictionary = todos.get(vid, {})
	if int(r.get("dia", -1)) != mgr.day_number():
		r = {"dia": mgr.day_number(), "n": 0, "fora": false, "passe": int(r.get("passe", -1))}
	todos[vid] = r
	GameData.world_flags["avisos"] = todos
	return r

# Presente dado ou bolsa aberta: hoje ninguém o incomoda nesta vila
func passe(vid: String) -> void:
	registro(vid)["passe"] = mgr.day_number()
	_larga()

func tem_passe(vid: String) -> bool:
	return int(registro(vid).passe) == mgr.day_number()

func seguindo() -> VillagerNpc:
	return guarda if modo == "segue" else null

# ─── Guarda ──────────────────────────────────────────────────────────────────

# Nesta vila o jogador é de fora e não tem motivo para ser deixado em paz
func _incomoda() -> bool:
	var dono := Relacoes.povo_da(vila)
	if dono in ["", Relacoes.jogador()] or GameData.player_village == vila or bool(mgr.player.get("is_dead")):
		return false
	return not tem_passe(vila) and mgr.hostile_village() == "" and not (mgr.justice and mgr.justice.escorting()) \
		and not mgr.quest_in(vila)

# O que este guarda faz com ele: cada jeito vale até certa afeição
func jeito(d: NpcDef) -> String:
	var g := str(Relacoes.temperamento(d.species).guarda)
	var regras: Dictionary = Relacoes.dados().regras.guardas
	var v := Relacoes.afeicao(mgr, d)
	while regras.has(g) and v >= regras[g].ate:
		g = str(regras[g].get("depois", ""))
	return g if regras.has(g) else ""

func _repara(dt: float) -> void:
	var p := mgr.player.global_position
	if not _incomoda():
		_larga()
		return
	if not _serve(guarda) or guarda.global_position.distance_to(p) > VillagerNpc.GUARD_LEASH:
		_larga()
		for n in _guardas():
			if mgr.sees(n, p, Relacoes.temperamento(n.def.species).percebe * TILE):
				guarda = n
				break
	if guarda == null:
		return
	var novo := jeito(guarda.def)
	if novo != modo and novo == "segue":
		_diz(guarda, "segue")
	modo = novo
	match modo:
		"": _larga()
		"olha":
			if guarda._path.is_empty():
				guarda.face_at(p)
		"segue": _acompanha(PERTO)
		"barra":
			_acompanha(FALA_PERTO * 0.5)
			_barra(dt)

func _serve(n) -> bool:
	return is_instance_valid(n) and n.def.village == vila and not n.inside and n.fight_target == null and mgr.is_awake(n)

func _guardas() -> Array:
	var p := mgr.player.global_position
	var l := mgr.npcs.values().filter(func(n): return _serve(n) and n.def.role == "guard")
	l.sort_custom(func(a, b): return a.global_position.distance_squared_to(p) < b.global_position.distance_squared_to(p))
	return l

func _acompanha(a: float) -> void:
	var p := mgr.player.global_position
	if guarda.talking or guarda.global_position.distance_to(p) <= a:
		return
	if guarda._path.is_empty() or guarda._goal.distance_to(p) > a:
		guarda._go_to(p + (guarda.global_position - p).normalized() * a * 0.7)

func _larga() -> void:
	if is_instance_valid(guarda) and modo in ["segue", "barra"]:
		guarda._block_id = ""       # volta para a rotina
	guarda = null
	modo = ""

func _barra(dt: float) -> void:
	_espera -= dt
	# conversando não corre o tempo; e o aviso é na cara, nunca de longe
	if mgr.dialogue.is_open() or _espera > 0.0 or guarda.global_position.distance_to(mgr.player.global_position) > FALA_PERTO:
		return
	avisa()

func _diz(n: VillagerNpc, qual: String, i := 0) -> void:
	var l: Array = mgr.flow.textos.povos[qual]
	var t := str(l[mini(i, l.size() - 1)]) if qual == "avisos" else mgr.fresh_text(n, l)
	n.say(mgr.fala(n, t), SpeechBubble.read_time(t))

# Mais um aviso; passados todos, a escolta
func avisa() -> void:
	var r := registro(vila)
	var total := int(Relacoes.temperamento(guarda.def.species).avisos)
	if int(r.n) >= total:
		_escolta()
		return
	_diz(guarda, "avisos", int(r.n))
	avisou = guarda.def.id
	r.n = int(r.n) + 1
	_espera = float(Relacoes.dados().regras.aviso_espera)
	mgr.record_event("avisado", {"village": vila, "n": r.n}, mgr.player.global_position, [guarda.def.id])

# Ofensa que conta como aviso (correr perto do ninho)
func gasta_aviso() -> void:
	if modo == "barra" and _espera > 0.0:
		_espera = 0.0

func _escolta() -> void:
	var quem := _guardas().filter(func(n): return jeito(n.def) == "barra").slice(0, 2)
	var p := mgr.player.global_position
	for g in WorldPlaces.pontos(vila + ".gate"):
		if _portao == Vector2.INF or p.distance_to(g) < p.distance_to(_portao):
			_portao = g
	_larga()
	escolta = quem
	_longe = 0.0
	_parado = 0.0
	for i in escolta.size():
		escolta[i].start_escort(_portao + Justice.ESCORT_SLOTS[i], i)
	_diz(escolta[0], "escolta")
	mgr.get_tree().call_group("hud", "show_message", "Acompanhe os guardas até o portão.", 3.0)

func _leva(dt: float) -> void:
	_de_pe()
	var p := mgr.player.global_position
	if escolta.is_empty() or not _incomoda():      # conseguiu passe, missão ou caiu no caminho
		_fim()
		return
	if p.distance_to(_portao) < Justice.ARRIVE_DIST:
		_expulso()
		return
	var perto: float = escolta.map(func(n): return n.global_position.distance_to(p)).min()
	_longe = _longe + dt if perto > Justice.FLEE_DIST else 0.0
	_parado = _parado + dt if perto > VillagerNpc.ESCORT_WAIT_DIST and not mgr.dialogue.is_open() else 0.0
	if _longe >= Justice.FLEE_SECONDS or _parado >= float(Relacoes.dados().regras.aviso_espera):
		var quem := escolta.duplicate()
		_fim()
		mgr.escort_fled(vila, quem)

func _de_pe() -> void:
	escolta = escolta.filter(func(n): return is_instance_valid(n) and mgr.is_awake(n))

func _expulso() -> void:
	_de_pe()
	var r := registro(vila)
	r.fora = true
	r.n = int(r.n) - 1      # voltou hoje: um aviso só
	if not escolta.is_empty():
		_diz(escolta[0], "fora")
	mgr.record_event("expulso", {"village": vila, "papeis": mgr.papeis_de(escolta, "escolta")}, mgr.player.global_position,
		escolta.map(func(n): return n.def.id))
	_espera = float(Relacoes.dados().regras.aviso_espera)
	_fim()

func _fim() -> void:
	for n in escolta:
		if is_instance_valid(n):
			n.stop_escort()
	escolta = []
	_portao = Vector2.INF

# Passou do limite da vila: com a escolta, é sair; antes dela, é ter ouvido o aviso
func _saiu() -> void:
	if not escolta.is_empty():
		_expulso()
	elif modo == "barra" and int(registro(vila).n) > 0 and not registro(vila).fora:
		PlayerLog.add("recuou", {"village": vila, "avisos": int(registro(vila).n), "npc": avisou})
	_larga()
	_espera = 0.0

# ─── O que se vê do jogador ──────────────────────────────────────────────────

func _olha_jogador(dt: float) -> void:
	var p := mgr.player
	var andando: bool = _onde.distance_to(p.global_position) > 4.0
	_quieto = 0.0 if andando else _quieto + dt
	_onde = p.global_position
	for n in mgr.npcs.values():      # povo que o jogador já viu: é memória, passa de uma vida a outra
		if is_instance_valid(n) and n.visible and mgr.is_on_screen(n.global_position):
			var k := Relacoes.canon(n.def.species)
			if not PlayerLog.has_tag("povo_visto:" + k):
				PlayerLog.add("povo_visto", {"id": k})
	mgr.on_act("visto", {"arma": p.has_weapon(), "luz": p.has_light(), "correndo": andando and p.run_toggled,
		"parado": _quieto, "madeira": p.item_count(ItemConfig.ID.WOOD), "horas_aqui": mgr.abs_hour() - _chegou if vila != "" else 0.0})

# ─── Dois povos que se cruzam ────────────────────────────────────────────────

func _encontros() -> void:
	var p := mgr.player.global_position
	var livres := mgr.npcs.values().filter(func(n): return is_instance_valid(n) and n.visible and mgr.is_awake(n) and mgr.livre_para_falar(n) \
		and n.global_position.distance_to(p) < NpcManager.CHAT_HEAR and int(_saudou.get(n.def.id, 0)) < Time.get_ticks_msec())
	for i in livres.size():
		for j in range(i + 1, livres.size()):
			var a: VillagerNpc = livres[i]
			var b: VillagerNpc = livres[j]
			if Relacoes.canon(a.def.species) != Relacoes.canon(b.def.species) and a.global_position.distance_to(b.global_position) < NpcManager.CHAT_PAIR:
				encontra(a, b)
				return

# Quem gosta mais fala primeiro. Quem não gosta (faixa sem fala) se afasta calado, e quem não
# fala com palavras só se vira.
func encontra(a: VillagerNpc, b: VillagerNpc) -> void:
	for n in [a, b]:
		_saudou[n.def.id] = Time.get_ticks_msec() + DESCANSO_MS
	if Relacoes.entre(mgr, a.def, b.def) < Relacoes.entre(mgr, b.def, a.def):
		var x := a
		a = b
		b = x
	var escrita := mgr.flow.povos.encontro(a, b)
	if not escrita.is_empty():
		await _conversa(escrita)
		return
	for par in [[a, b], [b, a]]:
		if not par.all(func(x): return is_instance_valid(x)) or par[0].talking:      # foi embora no meio
			return
		var n: VillagerNpc = par[0]
		var outro: VillagerNpc = par[1]
		var falas: Array = Relacoes.faixa(Relacoes.entre(mgr, n.def, outro.def)).encontro
		if falas.is_empty():
			n.afasta(outro.global_position)
			return
		n.face_at(outro.global_position)
		if Relacoes.temperamento(n.def.species).fala in ["gesto", "silencio"]:
			continue
		var t := mgr.fala(n, mgr.fresh_text(n, falas))
		n.say(t, SpeechBubble.read_time(t))
		await mgr.get_tree().create_timer(SpeechBubble.read_time(t) * DialogueBox.pace + 0.05).timeout

# Conversa escrita para os dois povos (especies.json "encontros"), e no fim a legenda
func _conversa(x: Dictionary) -> void:
	for f in x.falas:
		if not x.gente.values().all(func(n): return is_instance_valid(n) and not n.talking):
			return
		var n: VillagerNpc = x.gente[f[0]]
		for outro in x.gente.values():
			if outro != n:
				n.face_at(outro.global_position)
		n.say(f[1], SpeechBubble.read_time(f[1]))
		await mgr.get_tree().create_timer(SpeechBubble.read_time(f[1]) * DialogueBox.pace + 0.05).timeout
	Caption.say(x.legenda)

# ─── Lugar de deixar presente ────────────────────────────────────────────────

func _poe_deixa() -> void:
	var povo := Relacoes.povo_da(vila)
	var spec: Dictionary = Relacoes.povo(povo).get("deixa", {})
	if spec.is_empty() or _deixas.has(povo):
		return
	var pontos: Array = _margem() if spec.get("margem", false) else WorldPlaces.pontos(spec.lugar)
	for ponto in pontos:
		var g := GiftSpot.new()
		g.mgr = mgr
		g.povo = povo
		g.vila = vila
		g.nome = spec.nome
		g.position = ponto
		mgr.world.add_child(g)
		_deixas[povo] = _deixas.get(povo, []) + [g]

# Onde os pescadores da vila chegam à água
func _margem() -> Array:
	for d in mgr.villages[vila].npcs:
		if d.role == "fisher" and not d.places.get("river", []).is_empty():
			return d.places.river
	return []
