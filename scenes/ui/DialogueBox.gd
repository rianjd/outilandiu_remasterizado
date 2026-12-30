extends CanvasLayer
class_name DialogueBox
# Conversa com um NPC, sem pausar o jogo. As opções aparecem discretas ao lado
# do NPC (teclas 1–6 ou clique); o que o jogador diz sai num balão sobre ele e
# a resposta num balão sobre o NPC. As opções não são fixas: vêm de
# DialogueFlow: respostas ao que o NPC acabou de dizer ou, encerrado o assunto,
# o que o jogador tem motivo para puxar. Aqui só se mostra e se escolhe.
# Andar para longe encerra a conversa (tópico _walk_away).

const LEAVE_SLACK := 40.0         # px além do alcance da conversa: mais longe que isso encerra
const IDLE_TIMEOUT := 40.0        # sem escolher nada: encerra quieto
const MAX_KEYS := 6
static var pace := 1.0             # ritmo das esperas (testes: 0)

var manager: NpcManager
var npc: VillagerNpc

var _box: PanelContainer
var _list: VBoxContainer
var _buttons: Array[Button] = []
var _choices: Array = []          # tópicos (Dictionary) ou "bye"
var _last_npc_text := ""          # a última fala do NPC (para ordenar as respostas)
var _seq := 0                     # muda a cada abertura/fecho (cancela esperas antigas)
var _idle := 0.0
var _player_bubble: SpeechBubble
var _conversa := {}               # {"usados", "assuntos", "fala", "devolveu"} desta conversa (DialogueFlow.opcoes)
var _no_meio := false             # há respostas pendentes à última fala do NPC
var _side := -1                   # lado escolhido ao abrir as opções (não troca enquanto estão na tela)

func _ready() -> void:
	layer = 15
	add_to_group("dialogue_box")
	_build()

func _build() -> void:
	_box = PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.07, 0.06, 0.05, 0.62)
	sb.set_corner_radius_all(4)
	sb.content_margin_left = 6
	sb.content_margin_right = 8
	sb.content_margin_top = 4
	sb.content_margin_bottom = 4
	_box.add_theme_stylebox_override("panel", sb)
	_box.visible = false
	add_child(_box)
	_list = VBoxContainer.new()
	_list.add_theme_constant_override("separation", 0)
	_box.add_child(_list)

func is_open() -> bool:
	return npc != null

func options_visible() -> bool:
	return _box.visible

# O mouse está sobre as opções: o clique é para escolher, não para atacar
func mouse_over_options() -> bool:
	return _box.visible and _box.get_global_rect().has_point(_box.get_global_mouse_position())

func choices() -> Array:
	return _choices

# ─── Fluxo ───────────────────────────────────────────────────────────────────

func open(who: VillagerNpc) -> void:
	if npc:
		close()
	npc = who
	_seq += 1
	var seq := _seq
	_conversa = {"usados": {}, "assuntos": 0}
	_idle = 0.0
	npc.talking = true
	npc.face_at(manager.player.global_position)
	# abre antes de contar o dia: "primeiro encontro" ainda vê talk_days 0
	var r := manager.flow.abre(npc)
	manager.on_talked(npc)
	PlayerLog.add("talk", {"npc": npc.def.id})
	_conversa.fala = r
	_responde(r)
	await _wait(_reply_gap(r.text))
	if seq == _seq and _alive():
		_show_options(r.next)

func choose(i: int) -> void:
	if npc == null or i < 0 or i >= _choices.size() or not _box.visible:
		return
	var c = _choices[i]
	var seq := _seq
	# antes de tudo: gastar especial se pergunta; desistiu, a conversa fica como está
	var plano: Variant = {}
	if c is Dictionary:
		plano = await EscolhaItens.escolhe(manager.player, manager.vai_levar(npc, str(c.id)))
	if plano == null or seq != _seq or not _alive():
		return
	var said := _choice_label(c)
	_hide_options()
	_idle = 0.0
	PlayerLog.add("ask", {"npc": npc.def.id, "topic": said})
	if c is String:
		_player_says(said)
		await _wait(_spoken(said))
		if seq != _seq or not _alive():
			return
		_npc_says(manager.flow.despedida(npc))
		close()
		return
	var t: Dictionary = c
	said = manager.topic_say(npc, t)
	_conversa.usados[str(t.id)] = true
	if t.has("assunto") and not t.has("quest_id"):
		_conversa.assuntos += 1
	_player_says(said)
	await _wait(_spoken(said))
	if seq != _seq or not _alive():
		return
	var r: Dictionary = manager.player.entrega(plano, manager.run_topic.bind(npc, str(t.id)))
	manager.flow.segue(npc, _conversa, r)
	_responde(r)
	if r.end:
		close()
		return
	await _wait(_reply_gap(r.text))
	if seq == _seq and _alive():
		_show_options(r.next)

func close() -> void:
	_seq += 1
	_hide_options()
	SpeechBubble.focus = []
	# a última fala fica o tempo de ler; não some junto com a conversa
	if npc and is_instance_valid(npc):
		npc.bubble.linger(SpeechBubble.read_time(_last_npc_text))
	if npc and is_instance_valid(npc):
		npc.talking = false
		manager.commit(npc.state)
	npc = null

# saiu andando no meio da conversa
func _walk_away() -> void:
	_npc_says(manager.flow.largou(npc, _no_meio))
	close()

func _alive() -> bool:
	return npc != null and is_instance_valid(npc) and npc.visible and not npc.inside

func _wait(t: float) -> Signal:
	return get_tree().create_timer(t * pace, false).timeout

# O NPC só responde depois de a fala do jogador aparecer inteira, com um respiro
func _spoken(text: String) -> float:
	return text.length() / SpeechBubble.CHARS_PER_SEC + 0.6

func _reply_gap(text: String) -> float:
	return clampf(0.5 + text.length() / 40.0, 0.7, 2.2)

# Fala, ou o gesto de quem não fala: vai na legenda, que só aparece sem balão em foco
func _responde(r: Dictionary) -> void:
	_npc_says(r.text)
	if str(r.get("gesto", "")) != "":
		SpeechBubble.focus = []
		Caption.say(r.gesto)

func _npc_says(text: String) -> void:
	_last_npc_text = text
	if text != "" and npc and is_instance_valid(npc):
		npc.last_line = text
		# fica até o jogador escolher uma resposta (ou a conversa acabar)
		npc.say(text, SpeechBubble.HOLD)
		SpeechBubble.focus = [_player_bubble, npc.bubble]    # quem falou antes não sai do lugar
		PlayerLog.add("npc_said", {"npc": npc.def.id, "text": text})

func _player_says(text: String) -> void:
	var p: Node2D = manager.player
	if _player_bubble == null or not is_instance_valid(_player_bubble) or _player_bubble.get_parent() != p:
		_player_bubble = SpeechBubble.new()
		_player_bubble.bg = Color(0.06, 0.09, 0.13, 0.86)
		_player_bubble.border = Color(0.55, 0.75, 0.95, 0.55)
		p.add_child(_player_bubble)
	if npc and is_instance_valid(npc):
		npc.bubble.hide_now()
	SpeechBubble.focus = [_player_bubble, npc.bubble if npc and is_instance_valid(npc) else null]
	# fica o tempo de ler, mesmo com o NPC já respondendo ou a conversa encerrada
	_player_bubble.say(text, SpeechBubble.read_time(text))

# ─── Opções ──────────────────────────────────────────────────────────────────

func _show_options(next: Array) -> void:
	_no_meio = manager.flow.espera(npc, _conversa.fala)
	_fill(manager.options_for(npc, next, _conversa) + ["bye"])

func _choice_label(c) -> String:
	return manager.flow.saida(npc) if c is String else manager.topic_label(npc, c)

func _fill(list: Array) -> void:
	_choices = list
	for b in _buttons:
		b.queue_free()
	_buttons.clear()
	var ctx := manager.context(npc)
	var andam: Array = _choices.map(func(c): return c is Dictionary and manager.marcas.anda(npc, c, ctx))
	for i in _choices.size():
		var c = _choices[i]
		var label := _choice_label(c)
		var b := Button.new()
		b.flat = true
		b.focus_mode = Control.FOCUS_NONE
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.text = ("%d  %s" % [i + 1, label]) if i < MAX_KEYS else label
		if true in andam:            # as sem sinal ganham o mesmo recuo
			b.icon = Marcas.icone(andam[i])
			b.expand_icon = false
		b.add_theme_font_size_override("font_size", 13)
		b.add_theme_color_override("font_color", Color(0.93, 0.88, 0.78, 0.92))
		b.add_theme_color_override("font_hover_color", Color(1.0, 0.86, 0.5))
		b.add_theme_color_override("font_pressed_color", Color(1.0, 0.8, 0.4))
		b.add_theme_constant_override("outline_size", 3)
		b.add_theme_color_override("font_outline_color", Color(0.05, 0.04, 0.03, 0.9))
		for st in ["normal", "hover", "pressed", "focus"]:
			b.add_theme_stylebox_override(st, StyleBoxEmpty.new())
		b.pressed.connect(choose.bind(i))
		_list.add_child(b)
		_buttons.append(b)
	_box.reset_size()
	_box.visible = true
	_side = -1                    # escolhe o lado uma vez; depois só acompanha o NPC
	_place_box()

func _hide_options() -> void:
	_box.visible = false

# ao lado do NPC, na tela (direita; esquerda se não couber)
func _place_box() -> void:
	if npc == null or not is_instance_valid(npc):
		return
	var sp: Vector2 = npc.get_viewport().get_canvas_transform() * npc.global_position
	var vs := get_viewport().get_visible_rect().size
	var sz := _box.get_combined_minimum_size()
	_box.size = sz
	var blockers := []
	if npc.bubble and npc.bubble.showing():
		blockers.append(npc.bubble.screen_rect())
	if _player_bubble and is_instance_valid(_player_bubble) and _player_bubble.showing():
		blockers.append(_player_bubble.screen_rect())
	var candidates := [
		Vector2(sp.x + 30, sp.y - sz.y * 0.5 - 20),
		Vector2(sp.x - 30 - sz.x, sp.y - sz.y * 0.5 - 20),
		Vector2(sp.x - sz.x * 0.5, sp.y + 30),
		Vector2(sp.x - sz.x * 0.5, sp.y - sz.y - 30),
	]
	if _side >= 0:                # já escolhido: segue o NPC sem pular de lado
		var c: Vector2 = candidates[_side]
		_box.position = Vector2(clampf(c.x, 8, vs.x - sz.x - 8), clampf(c.y, 8, vs.y - sz.y - 8)).round()
		return
	var best: Vector2 = candidates[0]
	var best_overlap := INF
	for ci in candidates.size():
		var candidate: Vector2 = candidates[ci]
		var pos := Vector2(clampf(candidate.x, 8, vs.x - sz.x - 8),
			clampf(candidate.y, 8, vs.y - sz.y - 8))
		var overlap := 0.0
		var rect := Rect2(pos, sz)
		for blocker in blockers:
			if rect.intersects(blocker):
				var area := rect.intersection(blocker)
				overlap += area.size.x * area.size.y
		if overlap < best_overlap:
			best_overlap = overlap
			best = pos
			_side = ci
	_box.position = best.round()

func _process(delta: float) -> void:
	if npc == null:
		return
	if not _alive():
		close()
		return
	var p: Node2D = manager.player
	if npc.global_position.distance_to(p.global_position) > npc.talk_range() + LEAVE_SLACK:
		_walk_away()
		return
	npc.face_at(p.global_position)
	if _box.visible:
		_place_box()
		_idle += delta
		if _idle > IDLE_TIMEOUT:
			manager.flow.largou(npc, _no_meio, "calou")
			close()

func _input(event: InputEvent) -> void:
	if npc == null:
		return
	if event.is_action_pressed("pause"):
		# Esc encerra a conversa (sem abrir o menu de pausa)
		get_viewport().set_input_as_handled()
		close()
		return
	if _box.visible and event is InputEventKey and event.pressed and not event.echo:
		var i: int = (event as InputEventKey).keycode - KEY_1
		if i >= 0 and i < mini(_choices.size(), MAX_KEYS):
			get_viewport().set_input_as_handled()
			choose(i)
