extends CanvasLayer
class_name DialogueBox
# Conversa com um NPC, sem pausar o jogo. As opções aparecem discretas ao lado
# do NPC (teclas 1–6 ou clique); o que o jogador diz sai num balão sobre ele e
# a resposta num balão sobre o NPC. As opções não são fixas: vêm de
# DialogueTopics (topics.json) pelo estado do NPC (amizade, confiança, conversas
# anteriores, o que o jogador sabe...), e uma resposta pode abrir continuações
# ("Precisa de algo?" → "Como assim?" → "Só quero ajudar." / "Deixa pra lá.").
# Andar para longe encerra a conversa (tópico _walk_away).

const LEAVE_RANGE := 70.0         # px do NPC: mais longe que isso encerra
const IDLE_TIMEOUT := 40.0        # sem escolher nada: encerra quieto
const MAX_KEYS := 6
const ROOT_SHOWN := 3              # assuntos novos oferecidos de cada vez

var manager: NpcManager
var npc: VillagerNpc

var _box: PanelContainer
var _list: VBoxContainer
var _buttons: Array[Button] = []
var _choices: Array = []          # tópicos (Dictionary), "more" ou "bye"
var _talked := false              # já tratou de algum assunto nesta conversa
var _last_npc_text := ""          # a última fala do NPC (para ordenar as respostas)
var _seq := 0                     # muda a cada abertura/fecho (cancela esperas antigas)
var _idle := 0.0
var _player_bubble: SpeechBubble
# memória da conversa atual: assuntos já encerrados não voltam ao menu, e o
# assunto em andamento não aparece de novo no meio dele
var _done := {}
var _thread := ""                 # tópico da raiz que abriu o assunto atual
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
	_done = {}
	_thread = ""
	_talked = false
	_idle = 0.0
	npc.talking = true
	npc.face_at(manager.player.global_position)
	# _open antes de contar o dia: "primeiro encontro" ainda vê talk_days 0
	var r := manager.run_topic(npc, "_open")
	# o que ele ficou sabendo pela matriz (matou um ogro ontem, passou em tal vila...)
	# + o que ele tem a dizer: ferimento, o que soube pela matriz, pedido de ajuda
	var remark := manager.opening_remark(npc)
	if str(remark.text) != "":
		r.text = (str(r.text) + " " + str(remark.text)).strip_edges()
	if not (remark.next as Array).is_empty():
		r.next = remark.next
	manager.on_talked(npc)
	PlayerLog.add("talk", {"npc": npc.def.id})
	_npc_says(r.text)
	await _wait(_reply_gap(r.text))
	if seq == _seq and _alive():
		_show_options(r.next, r.keep_menu)

func choose(i: int) -> void:
	if npc == null or i < 0 or i >= _choices.size() or not _box.visible:
		return
	var c = _choices[i]
	_hide_options()
	_idle = 0.0
	var seq := _seq
	PlayerLog.add("ask", {"npc": npc.def.id, "topic": _choice_label(c)})
	if c is String and c == "more":
		# "Outro assunto…": só então oferece assuntos novos
		_show_root()
		return
	if c is String:
		_player_says("Tchau.")
		await _wait(0.5)
		if seq != _seq or not _alive():
			return
		_npc_says(manager.run_topic(npc, "_close").text)
		close()
		return
	var t: Dictionary = c
	_talked = true
	if not bool(t.get("follow_only", false)):
		_thread = str(t.id)
	var said := manager.topic_say(npc, t)
	if said != "":
		_player_says(said)
		await _wait(0.7)
		if seq != _seq or not _alive():
			return
	var r := manager.run_topic(npc, str(t.id))
	_npc_says(r.text)
	# sem continuação: o assunto acabou
	if (r.next as Array).is_empty() and _thread != "":
		if not bool(manager.topics().get_topic(_thread).get("repeatable", false)):
			_done[_thread] = true
		_thread = ""
	if r.end:
		close()
		return
	await _wait(_reply_gap(r.text))
	if seq == _seq and _alive():
		_show_options(r.next, r.keep_menu)

func close() -> void:
	_seq += 1
	_hide_options()
	SpeechBubble.focus = []
	# a última fala fica o tempo de ler; não some junto com a conversa
	if npc and is_instance_valid(npc):
		npc.bubble.linger(SpeechBubble.read_time(_last_npc_text))
	if _player_bubble and is_instance_valid(_player_bubble):
		_player_bubble.hide_now()
	if npc and is_instance_valid(npc):
		npc.talking = false
		manager.commit(npc.state)
	npc = null

# saiu andando no meio da conversa
func _walk_away() -> void:
	_npc_says(manager.run_topic(npc, "_walk_away").text)
	close()

func _alive() -> bool:
	return npc != null and is_instance_valid(npc) and npc.visible and not npc.inside

func _wait(t: float) -> Signal:
	return get_tree().create_timer(t, false).timeout

func _reply_gap(text: String) -> float:
	return clampf(0.5 + text.length() / 40.0, 0.7, 2.2)

func _npc_says(text: String) -> void:
	_last_npc_text = text
	if text != "" and npc and is_instance_valid(npc):
		if _player_bubble and is_instance_valid(_player_bubble):
			_player_bubble.hide_now()
		# fica até o jogador escolher uma resposta (ou a conversa acabar)
		npc.say(text, SpeechBubble.HOLD)
		SpeechBubble.focus = [npc.bubble, _player_bubble]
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
	SpeechBubble.focus = [npc.bubble if npc and is_instance_valid(npc) else null, _player_bubble]
	_player_bubble.say(text, SpeechBubble.HOLD)

# ─── Opções ──────────────────────────────────────────────────────────────────

# Só respostas imediatas ao que o NPC acabou de dizer. Sem continuação: na
# abertura, poucos assuntos novos; depois de um assunto, "Outro assunto…".
func _show_options(follow: Array, _keep_menu := false) -> void:
	var f: Array = []
	if not follow.is_empty():
		f = manager.options_for(npc, follow, false, _exclude(), false)
	if not f.is_empty():
		# o NPC perguntou quem é o jogador: dizer o nome vem primeiro
		if NpcManager.asks_name(_last_npc_text):
			f.sort_custom(func(x, y): return str(x.get("id", "")) == "my_name" and str(y.get("id", "")) != "my_name")
		_fill(f + ["bye"])
	elif not _talked:
		_show_root()
	else:
		# assuntos de missão / importantes aparecem direto, sem "Outro assunto…"
		var urgent := manager.urgent_options(npc, _exclude()).slice(0, ROOT_SHOWN)
		_fill(urgent + ["more", "bye"])

func _show_root() -> void:
	var roots := manager.options_for(npc, [], false, _exclude()).slice(0, ROOT_SHOWN)
	_fill(roots + ["bye"])

func _exclude() -> Dictionary:
	var exclude := _done.duplicate()
	if _thread != "":
		exclude[_thread] = true
	return exclude

func _choice_label(c) -> String:
	if c is String:
		return "Outro assunto…" if c == "more" else "Tchau"
	return manager.topic_label(npc, c)

func _fill(list: Array) -> void:
	_choices = list
	for b in _buttons:
		b.queue_free()
	_buttons.clear()
	for i in _choices.size():
		var c = _choices[i]
		var label := _choice_label(c)
		var b := Button.new()
		b.flat = true
		b.focus_mode = Control.FOCUS_NONE
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.text = ("%d  %s" % [i + 1, label]) if i < MAX_KEYS else label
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
	if npc.global_position.distance_to(p.global_position) > LEAVE_RANGE:
		_walk_away()
		return
	npc.face_at(p.global_position)
	if _box.visible:
		_place_box()
		_idle += delta
		if _idle > IDLE_TIMEOUT:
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
