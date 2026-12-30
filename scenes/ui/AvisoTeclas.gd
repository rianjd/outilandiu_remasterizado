extends CanvasLayer
# Avisos de tecla: um por vez, no rodapé, na hora do primeiro uso (data/ui/teclas.json).
# Some ao usar ou depois de "dura" s; sem uso, volta só mais uma vez.
# Grava no PlayerLog "aviso_tecla" (mostrou) e "ensinou" (usou). Não é notícia.

const DADOS := "res://data/ui/teclas.json"
const CONSTANTES := {"diario": QuestJournal.KEY, "mapa": WorldMap.KEY, "mochila": EquipmentPanel.KEY, "semente": KEY_T}

var dados: Dictionary
var atual: Dictionary = {}     # aviso na fila da tela ({} = nenhum)
var _resta := 0.0
var _feitos := {}              # id -> já saiu nesta sessão e o gatilho ainda não deixou de valer
var _world: Node
var _player: Player
var _caixa: PanelContainer
var _linha: HBoxContainer

# quando cada gatilho vale
var _gatilhos := {
	"sempre": func(): return true,
	"andando": func(): return _player.is_moving and _player._has_action("run"),
	"alvo": func(): return _player.interact_target != null,
	"anotacao": func(): return PlayerLog.count("quest") + PlayerLog.count("curiosidade") > 0,
	"pensamento": func(): return _world.get_children().any(func(n): return n is QuestJournal and not n._no_canto.is_empty()),
	"mapa": func(): return _world.get_node("WorldMap").has_map(),
	"equipavel": func(): return SpeciesConfig.can_equip(_player.species) and _player.inventory.keys().any(
		func(i): return ItemConfig.slot_of(ItemConfig.tipo(i)) != "" and ItemConfig.can_equip(ItemConfig.tipo(i), _player.species) \
			and _player.item_count(ItemConfig.chave(i)) > 0 and not ItemConfig.chave(i) in _player.equip.values()),
	"premio": func(): return false,       # só quando uma recompensa pede
	"inimigo": func(): return _inimigo(),
	"ferida_pocao": func(): return _player.health < _player.max_health and _player.health_potions > 0,
	"ferida_comida": func(): return _player.health < _player.max_health and _player.comida() != 0 and _player.hungry_percentage < 100.0,
	"magia": func(): return _player.can_cast(),
	"especial": func(): return _inimigo() and not Especial.de(_player.species).is_empty() and _player.pode_especial(),
}

func setup(world: Node, player: Player) -> void:
	_world = world
	_player = player
	add_to_group("aviso_teclas")
	process_mode = Node.PROCESS_MODE_ALWAYS    # o diário pausa o jogo e a tecla tem de contar
	dados = JSON.parse_string(FileAccess.get_file_as_string(DADOS))
	dados.avisos.sort_custom(func(a, b): return a.ordem < b.ordem)
	_caixa = PanelContainer.new()
	_caixa.theme_type_variation = &"HudPanel"
	_caixa.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_caixa.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	_caixa.offset_bottom = -16.0
	_caixa.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_caixa.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_caixa.visible = false
	_linha = HBoxContainer.new()
	_linha.add_theme_constant_override("separation", 6)
	_caixa.add_child(_linha)
	add_child(_caixa)

func ensinado(a: Dictionary) -> bool:
	return PlayerLog.has_tag("ensinou:" + a.id) or GameData.player_level >= int(dados.nivel_veterano) \
		or a.ja_fez.any(func(k): return PlayerLog.count(k) > 0)

# Recompensa que ensina: o aviso entra na frente, uma vez só, mesmo sem o gatilho dele
func premio(id: String) -> void:
	var fila: Array = GameData.world_flags.get_or_add("premios", [])
	if not id in fila and not PlayerLog.has_tag("aviso_tecla:premio_" + id):
		fila.append(id)

func _premio() -> bool:
	var fila: Array = GameData.world_flags.get("premios", [])
	while not fila.is_empty():
		var id := str(fila.pop_front())
		var l: Array = dados.avisos.filter(func(a): return a.id == id)
		if not l.is_empty() and not ensinado(l[0]):
			PlayerLog.add("aviso_tecla", {"ref": "premio_" + id})
			_mostra(l[0])
			return true
	return false

# Teclas e botões do aviso, como o jogo os usa agora
func teclas(a: Dictionary) -> Array:
	var out: Array = []
	if a.has("tecla"):
		out.append(_nome(OS.get_keycode_string(CONSTANTES[a.tecla])))
	for acao in a.get("acoes", []):
		var eventos := InputMap.action_get_events(acao)
		var mouse := eventos.filter(func(e): return e is InputEventMouseButton)
		var tecla := eventos.filter(func(e): return e is InputEventKey)
		if not mouse.is_empty():
			out.append(_nome("mouse%d" % mouse[0].button_index))
		if not tecla.is_empty():
			var k: InputEventKey = tecla[0]
			out.append(_nome(OS.get_keycode_string(k.physical_keycode if k.physical_keycode else k.keycode)))
	return out

func _nome(n: String) -> String:
	return str(dados.nomes.get(n, n))

func _inimigo() -> bool:
	return get_tree().get_nodes_in_group("enemies").any(func(e): return not e.is_dead and e.target == _player)

# conversa, menu, cena ou legenda no rodapé: o aviso espera
func _ocupado() -> bool:
	var legenda := get_tree().get_first_node_in_group(Caption.GROUP) as Caption
	return get_tree().paused or Transition._busy or not SpeechBubble.focus.is_empty() or _player.is_dead \
		or (legenda != null and legenda.showing()) \
		or get_tree().get_nodes_in_group("dialogue_box").any(func(d): return d.is_open())

func _input(event: InputEvent) -> void:
	if not event.is_pressed() or event.is_echo() or (event is InputEventMouseButton and _ocupado()):
		return
	for a in dados.avisos:
		if a.get("so_mostra", false) or ensinado(a):
			continue
		var usou: bool = a.get("acoes", []).any(func(acao): return event.is_action(acao))
		if a.has("tecla"):
			usou = event is InputEventKey and event.physical_keycode == CONSTANTES[a.tecla]
		if usou:
			PlayerLog.add("ensinou", {"ref": a.id})

func _process(delta: float) -> void:
	if not atual.is_empty() and ensinado(atual):
		atual = {}
	var ligado: bool = Settings.avisos_tecla and not _ocupado()
	var luta: bool = ligado and _world.get_node("ActivityLogger").em_luta()
	if ligado and atual.is_empty():
		_proximo(luta)
	_caixa.visible = ligado and not atual.is_empty() and (not luta or atual.get("luta", false))
	if not _caixa.visible:
		return
	_resta -= delta
	if _resta <= 0.0:
		atual = {}

func _proximo(luta: bool) -> void:
	if not luta and _premio():
		return
	for a in dados.avisos:
		if not _gatilhos[a.gatilho].call():
			_feitos.erase(a.id)      # deixou de valer: a próxima vez é outra ocasião
			continue
		if _feitos.has(a.id) or ensinado(a) or (luta and not a.get("luta", false)) \
				or int(PlayerLog.tag_info("aviso_tecla:" + a.id).get("n", 0)) >= int(dados.vezes):
			continue
		_mostra(a)
		return

func _mostra(a: Dictionary) -> void:
	atual = a
	_resta = float(dados.dura)
	_feitos[a.id] = true
	PlayerLog.add("aviso_tecla", {"ref": a.id})
	for c in _linha.get_children():
		c.free()
	for t in teclas(a):
		var cap := PanelContainer.new()
		var s := StyleBoxFlat.new()
		s.bg_color = Color("e9d9a8")
		s.border_color = Color("8a7748")
		s.set_border_width_all(1)
		s.border_width_bottom = 3
		s.set_corner_radius_all(3)
		s.content_margin_left = 6
		s.content_margin_right = 6
		cap.add_theme_stylebox_override("panel", s)
		cap.add_child(_texto(t, Color("2a2118")))
		_linha.add_child(cap)
	_linha.add_child(_texto(a.texto, Color("f1ede2")))
	_caixa.reset_size()

func _texto(t: String, cor: Color) -> Label:
	var l := Label.new()
	l.text = t
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.custom_minimum_size.x = 14
	l.add_theme_font_size_override("font_size", 14)
	l.add_theme_color_override("font_color", cor)
	return l
