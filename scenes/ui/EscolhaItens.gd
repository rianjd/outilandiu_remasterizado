extends CanvasLayer
class_name EscolhaItens
# A única porta para gastar item especial numa entrega (missão, presente, pedido,
# túmulo, troca de herança): o jogo pergunta antes. No caderno da Mochila: à esquerda
# o que se tem, à direita o que vai, as comuns já marcadas. Textos: data/ui/escolha.json.
#   var plano = await EscolhaItens.escolhe(player, {tipo: quantos})
#   null = desistiu (nada muda); senão a entrega é feita dentro de player.entrega(plano, ...)

signal respondeu(plano: Variant)

const DADOS := "res://data/ui/escolha.json"
const ICONE := 20.0

var player: Player
var precisa: Dictionary                # tipo -> quantos; só o que as comuns não cobrem
var marcado := {}                      # chave -> quantos vão
var _textos: Dictionary
var _paginas: Array[Control] = []
var _botoes := {}                      # "tem:4:eter", "vai:4", "entregar", "desistir" -> Button
var _apontado := ""
var _pausado := false

# O que as comuns não cobrem, havendo especial que cubra ({} = não há o que perguntar)
static func faltam(p: Node, pedido: Dictionary) -> Dictionary:
	var out := {}
	for t in pedido:
		var n := int(pedido[t])
		if p.item_total(t) < n:       # não tem nem somando: quem pediu recusa como sempre
			return {}
		if p.item_count(t) < n:
			out[t] = n
	return out

static func escolhe(p: Node, pedido: Dictionary) -> Variant:
	var falta := faltam(p, pedido)
	if falta.is_empty():
		return {}
	if aberta(p.get_tree()) != null:
		return null
	var tela := EscolhaItens.new()
	tela.player = p
	tela.precisa = falta
	p.get_tree().root.add_child(tela)
	var plano = await tela.respondeu
	return plano

static func aberta(arvore: SceneTree) -> EscolhaItens:
	return arvore.get_first_node_in_group("escolha_itens")

func _ready() -> void:
	layer = 30
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_to_group("escolha_itens")
	_textos = JSON.parse_string(FileAccess.get_file_as_string(DADOS))
	_pausado = get_tree().paused
	get_tree().paused = true       # o jogo não anda por baixo, como na Mochila
	var fundo := ColorRect.new()
	fundo.color = Color(0.04, 0.03, 0.05, 0.6)
	fundo.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(fundo)
	var livro := Control.new()
	fundo.add_child(livro)
	Folha.centrar(livro, Folha.CADERNO)
	livro.add_child(Folha.nova(true, Folha.CADERNO))
	for i in 2:
		var pagina := Control.new()
		pagina.position = Vector2(Folha.PAGINA_X[i], Folha.fileira(0))
		livro.add_child(pagina)
		_paginas.append(pagina)
	var rodape := Control.new()
	rodape.position.y = Folha.CADERNO.y + 8.0
	livro.add_child(rodape)
	Folha.escreve(rodape, str(_textos.rodape), 0, 0, Folha.CADERNO.x, Color(1, 1, 1, 0.75), 14, HORIZONTAL_ALIGNMENT_CENTER)
	# as comuns já vêm marcadas
	for t in precisa:
		var n := mini(int(precisa[t]), player.item_count(t))
		if n > 0:
			marcado[t] = n
	_apontado = "tem:%s" % _livres()[0]
	_desenha()

func _exit_tree() -> void:
	get_tree().paused = _pausado

func _marcados(t: Variant) -> int:
	return ItemConfig.chaves(t).reduce(func(n, k): return n + int(marcado.get(k, 0)), 0)

func completo() -> bool:
	return precisa.keys().all(func(t): return _marcados(t) == int(precisa[t]))

# As chaves que ele tem dos itens pedidos, a mais comum primeiro
func _chaves() -> Array:
	var out := []
	for t in precisa:
		out.append_array(ItemConfig.chaves(t).filter(func(k): return player.item_count(k) > 0))
	return out

func _livres() -> Array:
	var l := _chaves().filter(func(k): return player.item_count(k) > int(marcado.get(k, 0)))
	return l if not l.is_empty() else _chaves()

func poe(k: Variant) -> void:
	var t := ItemConfig.tipo(k)
	if _marcados(t) < int(precisa[t]) and int(marcado.get(k, 0)) < player.item_count(k):
		marcado[k] = int(marcado.get(k, 0)) + 1
	_desenha()

func tira(k: Variant) -> void:
	if int(marcado.get(k, 0)) > 0:
		marcado[k] = int(marcado[k]) - 1
		if marcado[k] == 0:
			marcado.erase(k)
	_desenha()

func confirma() -> void:
	if not completo():
		return
	var plano := {}
	for t in precisa:
		plano[t] = {}
		for k in ItemConfig.chaves(t).filter(func(k): return marcado.has(k)):
			plano[t][k] = marcado[k]
	_fecha(plano)

func desiste() -> void:
	_fecha(null)

func _fecha(plano: Variant) -> void:
	remove_from_group("escolha_itens")
	get_parent().remove_child(self)     # devolve a pausa antes de a entrega correr
	queue_free()
	respondeu.emit(plano)

func _desenha() -> void:
	_botoes.clear()
	for p in _paginas:
		for c in p.get_children():
			p.remove_child(c)
			c.queue_free()
	var w := Folha.PAGINA_W
	var esquerda := _paginas[0]
	var direita := _paginas[1]
	Folha.escreve(esquerda, str(_textos.titulo), 0, 0, w, Folha.cor("destaque"), Folha.TITULO)
	Folha.escreve(esquerda, str(_textos.tem), 0, Folha.PAUTA, w, Folha.cor("fraca"))
	Folha.escreve(direita, str(_textos.vai), 0, Folha.PAUTA, w, Folha.cor("fraca"))
	var y := Folha.PAUTA * 2
	for k in _chaves():
		_linha(esquerda, "tem", k, y, player.item_count(k) - int(marcado.get(k, 0)), poe.bind(k))
		y += Folha.PAUTA
	y = Folha.PAUTA * 2
	for t in precisa:
		var cheio := _marcados(t) == int(precisa[t])
		y = Folha.escreve(direita, str(_textos.conta) % [ItemConfig.item_name(t), _marcados(t), int(precisa[t])],
			0, y, w, Folha.cor("tinta" if cheio else "destaque"))
		for k in ItemConfig.chaves(t).filter(func(k): return marcado.has(k)):
			_linha(direita, "vai", k, y, int(marcado[k]), tira.bind(k))
			y += Folha.PAUTA
	var fim := Folha.PAUTA * (Folha.FILEIRAS - 2)
	_opcao(direita, "entregar", 0, fim, completo(), confirma)
	_opcao(direita, "desistir", w / 2.0, fim, true, desiste)
	if not _botoes.has(_apontado) or _botoes[_apontado].disabled:
		_apontado = "entregar" if completo() else "desistir"
	_foca.call_deferred()

# a tela se redesenha a cada clique: o foco vai para o botão que vale agora
func _foca() -> void:
	if is_inside_tree() and _botoes.has(_apontado):
		_botoes[_apontado].grab_focus()

# fileira da Mochila: ícone, nome e quantos
func _linha(pagina: Control, lado: String, k: Variant, y: float, n: int, acao: Callable) -> void:
	var w := Folha.PAGINA_W
	var cor := Folha.cor("tinta" if n > 0 else "fraca")
	_botao(pagina, "%s:%s" % [lado, k], 0, y, w, acao)
	var i := TextureRect.new()
	i.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	i.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	i.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	i.mouse_filter = Control.MOUSE_FILTER_IGNORE
	i.position = Vector2(0, y + 2.0)
	i.size = Vector2(ICONE, ICONE)
	var caminho := ItemConfig.get_icon(k)
	if caminho != "" and ResourceLoader.exists(caminho):
		i.texture = load(caminho)
	pagina.add_child(i)
	Folha.escreve(pagina, ItemConfig.item_name(k), ICONE + 6.0, y, w - ICONE - 42.0, cor)
	Folha.escreve(pagina, "x%d" % n, w - 36.0, y, 36.0, cor, 14, HORIZONTAL_ALIGNMENT_RIGHT)

func _opcao(pagina: Control, nome: String, x: float, y: float, vale: bool, acao: Callable) -> void:
	var w := Folha.PAGINA_W / 2.0
	var b := _botao(pagina, nome, x, y, w, acao)
	b.disabled = not vale
	b.focus_mode = Control.FOCUS_ALL if vale else Control.FOCUS_NONE
	Folha.escreve(pagina, str(_textos[nome]), x, y, w, Folha.cor("destaque" if vale else "fraca"),
		Folha.FONTE, HORIZONTAL_ALIGNMENT_CENTER)

func _botao(pagina: Control, nome: String, x: float, y: float, w: float, acao: Callable) -> Button:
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
	b.focus_entered.connect(func(): _apontado = nome)
	b.pressed.connect(func():
		_apontado = nome
		acao.call())
	pagina.add_child(b)
	_botoes[nome] = b
	return b

# antes de todos: Esc aqui é desistir, e o Esc e o I não abrem outro menu por baixo
func _input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") or event.is_action_pressed("pause"):
		get_viewport().set_input_as_handled()
		desiste()
