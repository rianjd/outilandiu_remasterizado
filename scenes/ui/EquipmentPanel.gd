extends Control
class_name EquipmentPanel
# A Mochila (tecla I e menu de pausa), num caderno aberto (Folha): à esquerda o que se
# carrega e o ouro, à direita o personagem com o que veste, os atributos e a magia.
# Apontar mostra para que serve e o que muda; clicar veste, tira, come ou bebe.
# Quem abre e fecha é o PauseMenu. Textos: data/ui/mochila.json.

signal closed

const KEY := KEY_I
const DADOS := "res://data/ui/mochila.json"
const PREVIEW_DIRS := ["down", "down_left", "left", "up_left", "up", "up_right", "right", "down_right"]
const STATS := [["attack", "Ataque"], ["defense", "Defesa"], ["power", "Magia"]]
const FILEIRAS_LISTA := 7      # o resto rola
const PEQUENA := 14
const ICONE := 20.0

var player: Player
var textos: Dictionary

var _lista: ScrollContainer
var _itens: Control            # fileiras da mochila
var _direita: Control
var _detalhe: Control
var _ouro: Label
var _rodape: Label
var _preview: AnimatedSprite2D
var _preview_box: Control
var _botoes := {}              # chave ("item:5", "slot:armor"...) -> Button
var _apontado := ""
var _turn := 0.0

func _ready() -> void:
	textos = JSON.parse_string(FileAccess.get_file_as_string(DADOS))
	custom_minimum_size = Folha.CADERNO + Vector2(0, 2.0 * Folha.PAUTA)   # o rodapé fica fora do caderno
	var book := Control.new()
	book.size = Folha.CADERNO
	book.position.y = Folha.PAUTA
	add_child(book)
	book.add_child(Folha.nova(true, Folha.CADERNO))
	var w := Folha.PAGINA_W

	var esquerda := _pagina(book, 0)
	Folha.escreve(esquerda, str(textos.titulo), 0, 0, w, Folha.cor("destaque"), Folha.TITULO)
	_ouro = _texto(esquerda, "", w - 120.0, 0, 120.0, Folha.cor("tinta"), PEQUENA, HORIZONTAL_ALIGNMENT_RIGHT)
	_lista = ScrollContainer.new()
	_lista.position.y = Folha.PAUTA
	_lista.size = Vector2(w + 12.0, Folha.PAUTA * FILEIRAS_LISTA)
	_lista.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_lista.follow_focus = true
	_lista.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_SHOW_NEVER
	var barra := _lista.get_v_scroll_bar()
	barra.step = Folha.PAUTA
	barra.custom_step = Folha.PAUTA
	esquerda.add_child(_lista)
	_itens = Control.new()
	_lista.add_child(_itens)
	_detalhe = Control.new()
	_detalhe.position.y = Folha.PAUTA * (FILEIRAS_LISTA + 1)
	esquerda.add_child(_detalhe)

	_preview_box = Control.new()
	_preview_box.position = Vector2(Folha.PAGINA_X[1], Folha.fileira(1))
	_preview_box.size = Vector2(120, Folha.PAUTA * 6)
	book.add_child(_preview_box)
	_preview = AnimatedSprite2D.new()
	_preview.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_preview_box.add_child(_preview)
	_direita = _pagina(book, 1)

	_rodape = _texto(self, "", 0, Folha.CADERNO.y + Folha.PAUTA + 8.0, Folha.CADERNO.x,
		Color(1, 1, 1, 0.75), PEQUENA, HORIZONTAL_ALIGNMENT_CENTER)
	visibility_changed.connect(func():
		if visible:
			_apontado = ""
			_lista.scroll_vertical = 0
			refresh())

func _pagina(book: Control, i: int) -> Control:
	var c := Control.new()
	c.position = Vector2(Folha.PAGINA_X[i], Folha.fileira(0))
	book.add_child(c)
	return c

# uma fileira só, sem quebrar
func _texto(onde: Control, t: String, x: float, y: float, w: float, cor: Color,
		fs := Folha.FONTE, alinha := HORIZONTAL_ALIGNMENT_LEFT) -> Label:
	Folha.escreve(onde, "", x, y, w, cor, fs, alinha)
	var l: Label = onde.get_child(-1)
	l.autowrap_mode = TextServer.AUTOWRAP_OFF
	l.clip_text = true
	l.text = t
	return l

func _icone(onde: Control, caminho: String, x: float, y: float) -> TextureRect:
	var i := TextureRect.new()
	i.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	i.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	i.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	i.mouse_filter = Control.MOUSE_FILTER_IGNORE
	i.position = Vector2(x, y + 2.0)
	i.size = Vector2(ICONE, ICONE)
	if caminho != "" and ResourceLoader.exists(caminho):
		i.texture = load(caminho)
	onde.add_child(i)
	return i

# fileira que se aponta e se clica
func _botao(onde: Control, chave: String, x: float, y: float, w: float, acao: Callable) -> Button:
	var b := Button.new()
	var marca := StyleBoxFlat.new()
	marca.bg_color = Color(Folha.cor("destaque"), 0.15)
	for s in ["normal", "pressed", "disabled"]:
		b.add_theme_stylebox_override(s, StyleBoxEmpty.new())
	for s in ["hover", "focus"]:
		b.add_theme_stylebox_override(s, marca)
	b.position = Vector2(x, y)
	b.size = Vector2(w, Folha.PAUTA)
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.mouse_entered.connect(_aponta.bind(chave))
	b.focus_entered.connect(_aponta.bind(chave))
	b.pressed.connect(func():
		_apontado = chave
		acao.call()
		refresh())
	onde.add_child(b)
	_botoes[chave] = b
	return b

# ─── O que há ────────────────────────────────────────────────────────

# Itens na mochila, na ordem do ItemConfig
func itens() -> Array:
	return ItemConfig.ITEMS.keys().filter(func(id): return player.item_count(id) > 0)

# Lugar da variação (chifre refinado, do Éter...): ainda não existe (ITENS_E_FORJA.md)
func variacao(_id: int) -> String:
	return ""

func _vestido(id: int) -> bool:
	return ItemConfig.is_equipment(id) and player.equipped(ItemConfig.slot_of(id)) == id

# O que o clique faz com o item: {texto, faz}; sem "faz" é só o motivo (ou nada)
func _uso(id: int) -> Dictionary:
	if ItemConfig.is_equipment(id):
		var slot := ItemConfig.slot_of(id)
		if _vestido(id):
			return {"texto": textos.tirar, "faz": player.unequip.bind(slot)}
		if ItemConfig.can_equip(id, player.species):
			return {"texto": textos.vestir, "faz": player.equip_item.bind(id)}
		return {"texto": str(textos.nao_serve) % SpeciesConfig.display_name(player.species)}
	if ItemConfig.fome(id) > 0.0:
		if player.hungry_percentage >= 100.0:
			return {"texto": textos.sem_fome}
		return {"texto": textos.comer, "faz": player.come.bind(id)}
	if str(ItemConfig.ITEMS[id].get("type", "")) == "Consumable":
		if player.health >= player.max_health:
			return {"texto": textos.vida_cheia}
		return {"texto": textos.beber, "faz": player.cure.bind("max")}
	return {"texto": ""}

func _usa(id: int) -> void:
	var uso := _uso(id)
	if uso.has("faz"):
		uso.faz.call()

# ─── Desenho ─────────────────────────────────────────────────────────

func refresh() -> void:
	if player == null:
		return
	_botoes.clear()
	for onde in [_itens, _direita]:
		for c in onde.get_children():
			onde.remove_child(c)
			c.queue_free()
	_ouro.text = str(textos.moedas) % player.money
	_desenha_itens()
	_desenha_corpo()
	_desenha_espacos()
	_desenha_magia()
	_desenha_boneco()
	var tecla := OS.get_keycode_string(KEY)
	_rodape.text = str(textos.rodape) % tecla \
		+ ("   ·   " + str(textos.mais) if itens().size() > FILEIRAS_LISTA else "")
	# o foco volta para onde estava (teclado e controle seguem dali)
	if not _botoes.has(_apontado):
		_apontado = _botoes.keys()[0] if not _botoes.is_empty() else ""
	if _apontado != "" and is_visible_in_tree():
		_botoes[_apontado].grab_focus()
	_aponta(_apontado)

func _desenha_itens() -> void:
	var w := Folha.PAGINA_W
	var todos := itens()
	var y := 0.0
	for id in todos:
		var cor := Folha.cor("destaque" if _vestido(id) else "tinta")
		_botao(_itens, "item:%d" % id, 0, y, w, _usa.bind(id))
		_icone(_itens, ItemConfig.get_icon(id), 0, y)
		var uso: String = textos.uso.get(ItemConfig.slot_of(id), "") if _vestido(id) else ""
		var resto := 36.0 + (60.0 if uso != "" else 0.0)
		var nome := ItemConfig.item_name(id)
		_texto(_itens, nome, ICONE + 6.0, y, w - ICONE - 6.0 - resto, cor)
		var v := variacao(id)
		if v != "":
			var fim := ICONE + 12.0 + ThemeDB.get_project_theme().default_font.get_string_size(
				nome, HORIZONTAL_ALIGNMENT_LEFT, -1, Folha.FONTE).x
			_texto(_itens, v, fim, y, maxf(0.0, w - resto - fim), Folha.cor("fraca"), PEQUENA)
		if uso != "":
			_texto(_itens, uso, w - 96.0, y, 60.0, Folha.cor("fraca"), PEQUENA, HORIZONTAL_ALIGNMENT_RIGHT)
		_texto(_itens, "x%d" % player.item_count(id), w - 36.0, y, 36.0, cor, PEQUENA, HORIZONTAL_ALIGNMENT_RIGHT)
		y += Folha.PAUTA
	if todos.is_empty():
		_texto(_itens, str(textos.vazia), 0, 0, w, Folha.cor("fraca"))
	_itens.custom_minimum_size = Vector2(w, y)

func _desenha_corpo() -> void:
	var w := Folha.PAGINA_W
	Folha.escreve(_direita, GameData.player_name, 0, 0, w, Folha.cor("destaque"), Folha.TITULO)
	var y := Folha.PAUTA * 2
	for par in STATS:
		var base: float = {"attack": player.attack, "defense": player.defense, "power": player.power}[par[0]]
		var total := player.stat_total(par[0])
		_texto(_direita, par[1], 132, y, 60, Folha.cor("fraca"))
		_texto(_direita, "%d" % int(total) + ("  (+%d)" % int(total - base) if total > base else ""),
			192, y, w - 192, Folha.cor("tinta"))
		y += Folha.PAUTA

# Um espaço por fileira; clicar no que está vestido tira
func _desenha_espacos() -> void:
	var w := Folha.PAGINA_W
	var y := Folha.PAUTA * 7
	for slot in ItemConfig.SLOTS:
		var id := player.equipped(slot)
		_botao(_direita, "slot:" + slot, 0, y, w, player.unequip.bind(slot))
		_texto(_direita, ItemConfig.SLOT_NAMES[slot], 0, y, 80, Folha.cor("fraca"), PEQUENA)
		if id != 0:
			_icone(_direita, ItemConfig.get_icon(id), 82, y)
		elif slot == "weapon":
			_icone(_direita, ItemConfig.FIST_ICON, 82, y).modulate.a = 0.5
		_texto(_direita, _nome_no_espaco(slot), 108, y, w - 108, Folha.cor("tinta" if id != 0 else "fraca"))
		y += Folha.PAUTA

func _nome_no_espaco(slot: String) -> String:
	var id := player.equipped(slot)
	if id != 0:
		return ItemConfig.item_name(id)
	if Aparencia.usa(player.species, slot).is_empty():
		return "—"
	return "Punhos" if slot == "weapon" else "Nada"

# ─── Magia: grimório, runas e o feitiço do X ────────────────────────

func _desenha_magia() -> void:
	var w := Folha.PAGINA_W
	var p := Folha.PAUTA
	_texto(_direita, "Magia", 0, p * 11, w, Folha.cor("destaque"))
	var g := GameData.player_grimoire
	_botao(_direita, "grimorio", 0, p * 12, w, func(): pass)
	_texto(_direita, "Grimório", 0, p * 12, 80, Folha.cor("fraca"), PEQUENA)
	_texto(_direita, ItemConfig.item_name(g) if g != 0 else "Nenhum", 82, p * 12, w - 82, Folha.cor("tinta"))
	_botao(_direita, "runas", 0, p * 13, w, func(): pass)
	_texto(_direita, "Runas", 0, p * 13, 80, Folha.cor("fraca"), PEQUENA)
	_texto(_direita, " · ".join(_runas()), 82, p * 13, w - 82, Folha.cor("tinta"))
	_botao(_direita, "feitico", 0, p * 14, w, _cycle_spell)
	_texto(_direita, "X", 0, p * 14, 80, Folha.cor("fraca"), PEQUENA)
	_texto(_direita, _feitico(), 82, p * 14, w - 82, Folha.cor("tinta"))

func _runas() -> Array:
	var out := []
	for i in SpellConfig.RUNE_SLOTS:
		var id := int(GameData.player_runes[i])
		out.append(ItemConfig.item_name(id) if id != 0 else "vazia")
	return out

func _feitico() -> String:
	if SpeciesConfig.magic(player.species) == "":
		return "%s não usa magia" % SpeciesConfig.display_name(player.species)
	return SpellConfig.spell_name(player.active_spell())

# fada e dragão têm só o básico do elemento
func _troca_feitico() -> bool:
	var tipo := SpeciesConfig.magic(player.species)
	return tipo != "" and tipo != "element" and not GameData.player_spells.is_empty()

# Passa pelos feitiços conhecidos (e vazio)
func _cycle_spell() -> void:
	if not _troca_feitico():
		return
	var cycle := [""] + GameData.player_spells
	GameData.player_spell = cycle[(cycle.find(GameData.player_spell) + 1) % cycle.size()]
	player.equipment_changed.emit()

# ─── O item apontado ─────────────────────────────────────────────────

func _aponta(chave: String) -> void:
	_apontado = chave
	for c in _detalhe.get_children():
		_detalhe.remove_child(c)
		c.queue_free()
	var partes := chave.split(":")
	match partes[0]:
		"item":
			_detalha_item(int(partes[1]))
		"slot":
			var id := player.equipped(partes[1])
			if id != 0:
				_detalha_item(id)
			else:
				_escreve_detalhe([[ItemConfig.SLOT_NAMES[partes[1]] + ": " + _nome_no_espaco(partes[1]), "destaque"],
					[Aparencia.porque(player.species) if Aparencia.usa(player.species, partes[1]).is_empty()
						else ("Encontre pelo mundo" if partes[1] != "weapon" else ""), "fraca"]])
		"grimorio":
			var g := GameData.player_grimoire
			_escreve_detalhe([["Grimório", "destaque"],
				[ItemConfig.item_name(g) if g != 0 else "Nenhum (encontre pelo mundo)", "tinta"]])
		"runas":
			_escreve_detalhe([["Runas", "destaque"], [" · ".join(_runas()), "tinta"]])
		"feitico":
			_escreve_detalhe([["X", "destaque"], [_feitico(), "tinta"],
				["Clique: trocar" if _troca_feitico() else "", "pensamento"]])

# Nome, para que serve, o que muda e o que o clique faz
func _detalha_item(id: int) -> void:
	var linhas := [[(ItemConfig.item_name(id) + " " + variacao(id)).strip_edges(), "destaque"]]
	var slot := ItemConfig.slot_of(id)
	var tipo := str(ItemConfig.ITEMS[id].get("type", ""))
	if slot != "":
		var bonus := ItemConfig.describe_bonus(id)
		linhas.append([ItemConfig.SLOT_NAMES[slot] + ("" if bonus == "" else ": " + bonus), "tinta"])
		var muda := _mudanca(id)
		if muda != "":
			linhas.append([muda, "tinta"])
		if not _vestido(id) and ItemConfig.can_equip(id, player.species):
			for outro in ItemConfig.conflict(id, player.equip):
				linhas.append([str(textos.guarda) % ItemConfig.item_name(player.equipped(outro)), "fraca"])
	else:
		linhas.append([textos.tipos.get(tipo, tipo), "tinta"])
		if ItemConfig.fome(id) > 0.0:
			linhas.append([str(textos.enche) % int(ItemConfig.fome(id)), "tinta"])
		elif tipo == "Consumable":
			linhas.append([textos.cura, "tinta"])
	linhas.append([_uso(id).texto, "pensamento"])
	_escreve_detalhe(linhas)

# "Ataque 10 para 14": os atributos se vestir (ou tirar) este item
func _mudanca(id: int) -> String:
	var saem := []
	var entra := {}
	if _vestido(id):
		saem = [id]
	elif ItemConfig.can_equip(id, player.species):
		entra = ItemConfig.bonus(id)
		for s in [ItemConfig.slot_of(id)] + ItemConfig.conflict(id, player.equip):
			saem.append(player.equipped(s))
	else:
		return ""
	var out := []
	for par in STATS:
		var antes := player.stat_total(par[0])
		var depois := antes + float(entra.get(par[0], 0.0))
		for outro in saem:
			depois -= float(ItemConfig.bonus(outro).get(par[0], 0.0))
		if int(depois) != int(antes):
			out.append("%s %d para %d" % [par[1], int(antes), int(depois)])
	return "\n".join(out)

func _escreve_detalhe(linhas: Array) -> void:
	var y := 0.0
	for l in linhas:
		if str(l[0]) != "":
			y = Folha.escreve(_detalhe, str(l[0]), 0, y, Folha.PAGINA_W, Folha.cor(l[1]))

# ─── O personagem ────────────────────────────────────────────────────

func _desenha_boneco() -> void:
	var chr := SpriteLibrary.load_character(SpeciesConfig.body_id(player.species, player.stage, player.element, GameData.player_folha(), player.equip))
	var anim := _preview.animation
	_preview.sprite_frames = chr.frames
	_preview.offset = chr.offset
	_preview.scale = Vector2.ONE * (2.0 if chr.cell.x * 2 <= 200 else 1.5) / chr.res * (1.5 if chr.res > 1.0 else 1.0)
	if chr.frames.has_animation(anim):
		_preview.play(anim)
	else:
		_preview.play(SpriteLibrary.resolve(chr.frames, "idle", "down"))
	SpriteLibrary.set_layers(_preview, SpeciesConfig.layer_ids(player.species, player.stage, player.element, player.equip, GameData.player_folha(), GameData.player_look))
	Aparencia.pinta(_preview, player.species, GameData.player_look)

func _process(delta: float) -> void:
	if not visible or _preview.sprite_frames == null:
		return
	_preview.position = Vector2(_preview_box.size.x / 2.0, _preview_box.size.y - 18.0)
	_turn += delta
	var dir: String = PREVIEW_DIRS[int(_turn / 0.9) % PREVIEW_DIRS.size()]
	var anim := SpriteLibrary.resolve(_preview.sprite_frames, "idle", dir, dir)
	if _preview.animation != anim:
		_preview.play(anim)

func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		closed.emit()
