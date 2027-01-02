extends CanvasLayer
class_name Portao
# Portões de cidade (docs/systems/PORTOES.md, data/world/portoes.json): guardas em turnos dos
# dois lados de cada entrada, barreira só para o jogador, armas guardadas na entrada e
# devolvidas em qualquer saída. Log: PlayerLog "portao"; os guardas lembram no NpcState.

const FILE := "res://data/world/portoes.json"
const TILE := 16.0
const MARGEM := 6.0             # quanto a barreira sobra para fora da boca do vão
const LONGE := 56.0             # afastou isto da barreira: o guarda pode chamar de novo

static var _dados := {}
static var _geo := {}           # vila -> {cidade: PackedVector2Array, entradas: [{bloco, boca, s, postos, guardas}]}

var mgr: NpcManager
var player: Player
var world: Node

var _dentro := {}               # vila -> estava dentro no quadro anterior
var _livre := {}                # vila -> tem permissão para esta passagem
var _chamou := Vector2.INF      # onde foi barrado (não repete a conversa encostado)
var _vid := ""                  # conversa aberta: vila e guarda
var _guarda: VillagerNpc
var _posto := ""                # entrada da conversa: o posto dos guardas dela
var _panel: PanelContainer
var _text: Label
var _botao: Button

static func dados() -> Dictionary:
	if _dados.is_empty():
		_dados = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	return _dados

# ─── Geometria ───────────────────────────────────────────────────────────────

# As entradas de cada cidade, em px do mundo: o vão é a passagem do mapa mais perto de "porta"
static func geo(vid: String) -> Dictionary:
	if _geo.has(vid):
		return _geo[vid]
	var m := GameData.world_manifest()
	var v: Dictionary = dados().vilas[vid]
	var c := Vector2(m.villages[vid].center[0], m.villages[vid].center[1])
	var cidade := PackedVector2Array(v.cidade.map(func(p): return c + Vector2(p[0], p[1]) * TILE))
	var vaos: Array[Rect2] = []
	for q in m.passagens:
		var r := Rect2(q[0], q[1], q[2], q[3])
		for o in vaos.filter(func(a): return a.grow(1.0).intersects(r)):      # o vão vem em pedaços
			vaos.erase(o)
			r = r.merge(o)
		vaos.append(r)
	var entradas := []
	for e in v.entradas:
		var alvo := c + Vector2(e.porta[0], e.porta[1]) * TILE
		var r: Rect2 = vaos[0]
		for o in vaos:
			if o.get_center().distance_squared_to(alvo) < r.get_center().distance_squared_to(alvo):
				r = o
		var meio := r.get_center().x
		# lado de fora: a ponta do vão que não está na cidade (1 = embaixo)
		var s := -1.0 if Geometry2D.is_point_in_polygon(Vector2(meio, r.end.y + TILE), cidade) else 1.0
		var boca := r.end.y if s > 0 else r.position.y
		var bloco := r.merge(Rect2(r.position.x, boca + minf(0.0, s * MARGEM), r.size.x, MARGEM))
		var lado: float = dados().vao_guarda
		entradas.append({"bloco": bloco, "boca": boca, "s": s, "guardas": str(e.guardas),
			"postos": [Vector2(r.position.x - lado, boca + s * 10.0), Vector2(r.end.x + lado, boca + s * 10.0)]})
	_geo[vid] = {"cidade": cidade, "entradas": entradas}
	return _geo[vid]

static func dentro(vid: String, p: Vector2) -> bool:
	var g := geo(vid)
	return Geometry2D.is_point_in_polygon(p, g.cidade) or g.entradas.any(func(e): return e.bloco.has_point(p))

# ─── Turnos ──────────────────────────────────────────────────────────────────

# Os guardas vivos deste posto
static func elenco(m: NpcManager, vid: String, posto: String) -> Array:
	var out: Array = m.villages[vid].npcs.filter(func(d): return d.trabalho == posto and m.is_alive(d.id))
	out.sort_custom(func(a, b): return a.id < b.id)
	return out

static func turno(h: float) -> int:
	var t: Array = dados().turnos
	for i in range(t.size() - 1, -1, -1):
		if h >= float(t[i]):
			return i
	return t.size() - 1          # de madrugada vale o último, que começou ontem

# Lado (0 esquerda, 1 direita) de cada guarda de serviço no turno: {id: lado}
static func escala(m: NpcManager, vid: String, posto: String, t: int) -> Dictionary:
	var g := elenco(m, vid, posto)
	var out := {}
	for lado in mini(2, g.size()):
		out[g[(2 * t + lado) % g.size()].id] = lado
	return out

# Bloco de rotina do guarda de portão ({} = não é um deles): no posto, ou de folga em casa
static func bloco(m: NpcManager, d: NpcDef, h: float) -> Dictionary:
	if d.trabalho == "" or not dados().vilas.has(d.village):
		return {}
	var entradas: Array = dados().vilas[d.village].entradas
	for i in entradas.size():
		if str(entradas[i].guardas) != d.trabalho:
			continue
		var t := turno(h)
		var lado: int = escala(m, d.village, d.trabalho, t).get(d.id, -1)
		var desde := float(dados().turnos[t])
		if lado < 0:
			return {"id": "folga", "from": desde, "location": "home", "actions": ["lie_down"]}
		return {"id": "portao%d_%d" % [i, lado], "from": desde, "location": "portao", "posto": true,
			"points": [geo(d.village).entradas[i].postos[lado]], "actions": ["guard_patrol", "look_around"]}
	return {}

# ─── O jogador ───────────────────────────────────────────────────────────────

func setup(w: Node, m: NpcManager, p: Player) -> void:
	world = w
	mgr = m
	player = p
	layer = 20
	process_physics_priority = 10      # depois do jogador andar
	add_to_group("portao")
	_monta_tela()
	p.died.connect(_morreu)

func _physics_process(_delta: float) -> void:
	if not mgr.loaded or world.is_in_interior() or player.is_dead:
		return
	var p := player.global_position
	if _panel.visible and (p.distance_to(_chamou) > LONGE):
		_fecha()
	if _chamou != Vector2.INF and p.distance_to(_chamou) > LONGE:
		_chamou = Vector2.INF
	for vid in dados().vilas:
		var estava: bool = _dentro.get(vid, dentro(vid, p))      # save e cena nova: onde está, está
		if not estava and not mgr.carroca.viajando:
			_barra(vid)
		p = player.global_position
		var esta := dentro(vid, p)
		if esta and not estava:
			_entrou(vid, p)
		elif estava and not esta:
			_saiu(vid)
		_dentro[vid] = esta
		if not esta and not guardado(vid).is_empty():
			devolve(vid)

# Pode passar armado ou com permissão
func licenca() -> bool:
	return bool(GameData.world_flags.get(str(dados().licenca), false))

func _barra(vid: String) -> void:
	if licenca() or _livre.get(vid, false) or (mgr.justice and mgr.justice.escorting()):
		return
	for e in geo(vid).entradas:
		if not e.bloco.has_point(player.global_position) or elenco(mgr, vid, e.guardas).is_empty():
			continue
		player.global_position.y = (e.bloco.end.y + 0.5) if e.s > 0 else (e.bloco.position.y - 0.5)
		player.velocity.y = 0.0
		if _chamou == Vector2.INF:
			_chamou = player.global_position
			_log(vid, "barrado")
			_chama(vid, e)
		return

# O guarda de serviço mais perto (null = nenhum à vista: fala só o painel)
func guarda_de(vid: String, e: Dictionary) -> VillagerNpc:
	var achado: VillagerNpc = null
	for d in elenco(mgr, vid, e.guardas):
		var n: VillagerNpc = mgr.npcs.get(d.id)
		if n and is_instance_valid(n) and n.visible and not n.inside and n.global_position.distance_to(player.global_position) < 200.0 \
				and (achado == null or n.global_position.distance_to(player.global_position) < achado.global_position.distance_to(player.global_position)):
			achado = n
	return achado

func _diz(n: VillagerNpc, qual: String, fica := 0.0) -> void:
	if n == null:
		return
	var f = dados().falas[qual]
	var t := str(f.pick_random() if f is Array else f)
	n.face_at(player.global_position)
	n.say(t, fica if fica > 0.0 else SpeechBubble.read_time(t))

func _chama(vid: String, e: Dictionary) -> void:
	_vid = vid
	_posto = e.guardas
	_guarda = guarda_de(vid, e)
	_diz(_guarda, "chama")
	if mgr.village_mood(vid) == "alarm":      # ninguém conversa com quem é caçado
		return
	var de_novo := elenco(mgr, vid, _posto).any(func(d): return mgr.state(d.id).memory.any(func(x): return x.get("type", "") == "portao"))
	var fala := str(dados().falas["conversa_de_novo" if de_novo else "conversa"])
	_diz(_guarda, "chama")
	_text.text = fala
	_botao.text = "1. %s" % dados().falas.opcao
	_panel.visible = true

func conversando() -> bool:
	return _panel.visible

# A opção da conversa: pede para entrar
func pede() -> void:
	if not _panel.visible:
		return
	_fecha()
	_livre[_vid] = true
	_log(_vid, "pediu")
	_diz(_guarda, "passa")
	for d in elenco(mgr, _vid, _posto):      # os do posto contam uns aos outros quem passou
		var s := mgr.state(d.id)
		s.remember({"type": "portao", "day": mgr.day_number()})
		mgr.commit(s)

func _fecha() -> void:
	_panel.visible = false

func _entrou(vid: String, p: Vector2) -> void:
	# pelo vão, andando; teleporte para o meio da cidade não toma nada
	var e: Array = geo(vid).entradas.filter(func(x): return x.bloco.has_point(p))
	if e.is_empty():
		return
	_fecha()
	_log(vid, "entrou")
	if licenca():
		_diz(guarda_de(vid, e[0]), "licenca")
	else:
		guarda(vid)

func _saiu(vid: String) -> void:
	_livre.erase(vid)
	_log(vid, "saiu")

func guardado(vid: String) -> Dictionary:
	return GameData.world_flags.get("portao", {}).get(vid, {})

# Tira as armas da mão e da mochila; a chave leva a qualidade
func guarda(vid: String) -> void:
	var armas := {}
	for k in player.inventory.keys():
		if ItemConfig.slot_of(ItemConfig.tipo(k)) == "weapon" and player.item_count(k) > 0:
			armas[str(k)] = player.item_count(k)
	if armas.is_empty():
		return
	var mao := str(player.equipped_key("weapon")) if player.has_weapon() else ""
	var antes := guardado(vid)
	for par in antes.get("armas", []):
		armas[par[0]] = int(armas.get(par[0], 0)) + int(par[1])
	var todos: Dictionary = GameData.world_flags.get_or_add("portao", {})
	todos[vid] = {"armas": armas.keys().map(func(k): return [k, armas[k]]), "mao": mao if mao != "" else str(antes.get("mao", ""))}
	for k in armas:
		player._set_inventory_count(ItemConfig.chave(k), 0)
		player.inventory.erase(ItemConfig.chave(k))
	if player.equip.erase("weapon"):
		player._on_equipment_changed()
	_avisa("guardou", todos[vid].armas)
	_log(vid, "guardou", armas.size())

# Devolve tudo: a mochila recebe de volta e a arma volta para a mão, se ela estiver livre
func devolve(vid: String, mudo := false) -> void:
	var g := guardado(vid)
	if g.is_empty():
		return
	GameData.world_flags.portao.erase(vid)
	for par in g.armas:
		var k: Variant = ItemConfig.chave(par[0])
		player._set_inventory_count(k, player.item_count(k) + int(par[1]))
	if str(g.get("mao", "")) != "" and not player.has_weapon():
		var k: Variant = ItemConfig.chave(g.mao)
		if ItemConfig.conflict(ItemConfig.tipo(k), player.equip).is_empty():
			player.equip["weapon"] = k
			player._on_equipment_changed()
	_log(vid, "devolveu", g.armas.size())
	if mudo:
		return
	_avisa("devolveu", g.armas)
	for e in geo(vid).entradas:
		var n := guarda_de(vid, e)
		if n:
			_diz(n, "saida")
			break

# Morto, as armas voltam antes de a herança contar o que ele tinha
func _morreu() -> void:
	_fecha()
	for vid in dados().vilas:
		devolve(vid, true)
	_dentro.clear()
	_livre.clear()

func _avisa(qual: String, armas: Array) -> void:
	var nomes := armas.map(func(par): return ItemConfig.item_name(ItemConfig.chave(par[0])) + (" x%d" % par[1] if int(par[1]) > 1 else ""))
	get_tree().call_group("hud", "show_toast", str(dados().falas[qual]).format({"itens": ", ".join(nomes)}))

func _log(vid: String, acao: String, n := 1) -> void:
	PlayerLog.add("portao", {"village": vid, "acao": acao}, n)

# ─── Tela ────────────────────────────────────────────────────────────────────

func _monta_tela() -> void:
	_panel = PanelContainer.new()
	_panel.theme_type_variation = &"HudPanel"
	_panel.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_panel.offset_left = -280
	_panel.offset_right = 280
	_panel.offset_top = -160
	_panel.offset_bottom = -30
	_panel.visible = false
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	_text = Label.new()
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text.add_theme_font_size_override("font_size", 16)
	box.add_child(_text)
	_botao = Button.new()
	_botao.alignment = HORIZONTAL_ALIGNMENT_LEFT
	_botao.focus_mode = Control.FOCUS_NONE      # espaço continua sendo o ataque
	_botao.pressed.connect(pede)
	box.add_child(_botao)
	_panel.add_child(box)
	add_child(_panel)

func _unhandled_input(ev: InputEvent) -> void:
	if not _panel.visible or not (ev is InputEventKey) or not ev.pressed or ev.echo:
		return
	if ev.keycode in [KEY_1, KEY_KP_1]:
		pede()
		get_viewport().set_input_as_handled()
	elif ev.keycode == KEY_ESCAPE:
		_fecha()
		get_viewport().set_input_as_handled()
