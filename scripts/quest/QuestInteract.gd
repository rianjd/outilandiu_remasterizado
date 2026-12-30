extends Node2D
class_name QuestInteract

# Ponto de interação criado por uma missão (efeito "interact").
# No código é sempre "interagir"; no jogo o rótulo vem do JSON ("Fechar",
# "Subir", "Cavar"...), a animação do jogador também (padrão "idle" = examinar; "plant", "chop"...).
# Ao terminar: grava "interact" no PlayerLog (objetivo type "interact"),
# aplica "effects" e troca o visual ("sprite" -> "after"), que fica no save.

const REACH := 40.0

var qs: Node
var qid := ""
var spec: Dictionary = {}
const NOTE_ICON := "folha"    # nota sem desenho; "icon" no JSON escolhe outra peça, "" é o que não é papel
const LISTEN := 120.0   # quem se afasta mais que isso deixa de ouvir: a legenda para
const BRILHO_PERTO := 120.0
const BRILHO_QUADROS := 5
const QUADRO := 0.18         # tempo de cada quadro da peça que se mexe
var _spr: Sprite2D
var _body: StaticBody2D
var _brilho: Sprite2D      # o "olhe aqui" raro de peça de chão ainda não usada

const PE_DO_MOVEL := 8.0   # o ponto fica 9 px à frente do móvel; a peça em cima dele se ordena 1 px à frente
var _em_cima := Vector2.INF   # do ponto até onde a peça pousa; INF = no chão, no próprio ponto

func _ready() -> void:
	add_to_group("interactables")
	add_to_group("pontos_de_missao")
	_spr = Sprite2D.new()
	_spr.offset = Vector2(0, -8)
	add_child(_spr)
	_refresh()
	if spec.has("quadros"):
		_anima()
	if qs and spec.has("when"):
		qs.changed.connect(func(_q): _refresh())

# "when" no ponto: as condições das falas; enquanto não passa, ele não está ali
func _vale() -> bool:
	return qs == null or DialogueRules.check(spec.get("when", {}), qs.env_for(qid))

# desenhado agora: já usado, ou a condição dele passa
func aparece() -> bool:
	return done() or _vale()

func ve() -> void:
	_spr.visible = aparece()

func done() -> bool:
	return bool(spec.get("done", false))

func _refresh() -> void:
	if _spr == null:
		return
	# depois de usado: "after" se houver, senão continua como estava
	var path := str(spec.get("after", spec.get("sprite", "")) if done() else spec.get("sprite", ""))
	if path == "":
		# sem desenho próprio: peça de chão, pelo nome; se não houver, a do item com esse ícone
		var name := str(spec.get("icon", NOTE_ICON if is_note() else ""))
		if name != "":
			path = ItemConfig.CHAO + name + ".png"
			if not ResourceLoader.exists(path):
				path = ItemConfig.chao_do_item(name + ".png")
	_spr.texture = load(path) if path != "" and ResourceLoader.exists(path) else null
	if _spr.texture:     # base do desenho no ponto, em pixel inteiro
		_spr.centered = false
		_spr.hframes = int(spec.get("quadros", 1))
		_spr.offset = Vector2(-int(_largura() / 2.0), 4 - _spr.texture.get_height())
		if _em_cima.is_finite():
			y_sort_enabled = true
			_spr.position.y = -PE_DO_MOVEL
			_spr.offset += _em_cima + Vector2(0, PE_DO_MOVEL)
		else:
			Drops.deita(self, _spr, path.begins_with(ItemConfig.CHAO))
	ve()
	_liga_brilho(not done() and path.begins_with(ItemConfig.CHAO) and _spr.texture != null)
	var solid := bool(spec.get("solid_after", spec.get("solid", false)) if done() else spec.get("solid", false))
	if solid and _body == null:
		_body = StaticBody2D.new()
		var cs := CollisionShape2D.new()
		var sh := RectangleShape2D.new()
		sh.size = Vector2(float(spec.get("w", 28)), 12)
		cs.shape = sh
		_body.add_child(cs)
		add_child(_body)
	elif not solid and _body:
		_body.queue_free()
		_body = null

# Brilho: só um Timer até a hora de piscar; longe do jogador nada roda por quadro
func _liga_brilho(on: bool) -> void:
	if not on:
		if _brilho:
			_brilho.queue_free()
			_brilho = null
		return
	if _brilho == null:
		_brilho = Sprite2D.new()
		_brilho.texture = load(ItemConfig.CHAO + "brilho.png")
		_brilho.hframes = BRILHO_QUADROS
		_brilho.visible = false
		var hora := Timer.new()
		hora.one_shot = true
		hora.autostart = true
		hora.wait_time = _espera()
		hora.timeout.connect(func():
			pisca()
			hora.start(_espera()))
		_brilho.add_child(hora)
		add_child(_brilho)
	# no canto de cima da peça
	_brilho.position = _spr.position + _spr.offset + Vector2(_largura() - 4, 1)

# "quadros": a peça é uma tira que se repete (o vapor)
func _largura() -> int:
	return _spr.texture.get_width() / _spr.hframes

func _anima() -> void:
	var t := Timer.new()
	t.autostart = true
	t.wait_time = QUADRO
	t.timeout.connect(func(): _spr.frame = (_spr.frame + 1) % _spr.hframes)
	add_child(t)

# a sala diz onde a peça pousa (Interior, "lie" do ponto)
func pousa(onde: Vector2) -> void:
	_em_cima = onde
	_refresh()

func _espera() -> float:
	return randf_range(6.0, 9.0)

# uma piscada, se o jogador está perto e o ponto ainda serve; devolve se piscou
func pisca() -> bool:
	var p := get_tree().get_first_node_in_group("player") as Node2D
	if _brilho == null or p == null or not _serve() or p.global_position.distance_to(global_position) >= BRILHO_PERTO:
		return false
	var tw := _brilho.create_tween()
	_brilho.frame = 0
	_brilho.show()
	for f in range(1, BRILHO_QUADROS):
		tw.tween_callback(_brilho.set_frame.bind(f)).set_delay(0.08)
	tw.tween_callback(_brilho.hide).set_delay(0.08)
	return true

# está ali e a missão dele aceita mexer nele agora
func _serve() -> bool:
	if not _vale():
		return false
	return not (qs and str(spec.get("while", "active")) == "active" and qs.status(qid) != "active")

func interact_label() -> String:
	return str(spec.get("label", "Interagir"))

func can_interact(player: Node2D) -> bool:
	if done() and bool(spec.get("once", not is_note())):
		return false
	if not _serve():
		return false
	return player.global_position.distance_to(global_position) <= float(spec.get("reach", REACH))

func is_note() -> bool:
	return str(spec.get("kind", "")) == "note"

func interact(player: Node2D) -> void:
	if is_note():
		_read(player)
		return
	var need: Dictionary = spec.get("needs", {})
	for k in need:
		if player.item_total(QuestDB.item_id(k)) < int(need[k]):
			get_tree().call_group("hud", "show_toast", str(spec.get("needs_msg", "Falta %s." % ItemConfig.item_name(QuestDB.item_id(k)))))
			return
	var secs := float(spec.get("time", 0.8))
	if spec.has("eter"):                    # magia, não força: ver Player.canaliza
		player.canaliza(self, str(spec.eter), secs)
		return
	player.perform(self, str(spec.get("anim", "idle")), secs)   # examinar: de pé; "plant"/"chop" só quando o JSON pede

# Chamado pelo jogador ao fim da animação. "say": falas do próprio objeto (pedra
# antiga, estátua...), na legenda, uma depois da outra ("voice": a cor da voz).
func work_done(_player: Node2D) -> void:
	var leva := {}
	var need: Dictionary = spec.get("needs", {})
	if bool(spec.get("consume", false)):
		for k in need:
			leva[QuestDB.item_id(k)] = int(need[k])
	var plano = await EscolhaItens.escolhe(_player, leva)
	if plano == null:
		return
	_player.entrega(plano, func():
		for id in leva:
			_player.remove_item(id, leva[id]))
	spec["done"] = true
	_refresh()
	var lines: Array = spec.get("say", [])
	PlayerLog.add("interact", {"id": str(spec.get("id", "")), "quest": qid, "label": interact_label(),
		"text": " ".join([str(spec.get("think", ""))] + lines).strip_edges(), "tags": spec.get("tags", [])})
	if spec.has("eter"):                    # o registro de que canalizou (não ensina feitiço)
		PlayerLog.add("canalizou", {"ref": str(spec.get("id", "")), "quest": qid,
			"place": str(spec.get("building", spec.get("place", "")))})
	Caption.hush(self)
	for line in lines:
		Caption.say(str(line), str(spec.get("voice", "objeto")), self, LISTEN)
	if spec.has("toast"):
		Caption.say(str(spec.toast))
	if spec.has("think") and _player.has_method("think"):
		Caption.after(_player.think.bind(str(spec.think)))
	if qs and spec.has("effects"):
		qs.apply(spec.effects, null, qid)
	if qs and spec.has("vai"):          # o ponto leva a outro andar: {"para": interior, "chega": ponto}
		qs.world.vai.call_deferred(str(spec.vai.para), str(spec.vai.chega))

# Nota: papel ou caderno abre a folha; o que não é papel (risco na parede, inscrição)
# sai na legenda. A 1ª leitura grava, ensina e roda efeitos
func _read(player: Node2D) -> void:
	var sheet := Folha.tipo_da_nota(str(spec.get("id", "")))
	if sheet == "narracao":
		Caption.say(str(spec.get("text", "")))
	else:
		NoteView.open(get_tree(), str(spec.get("title", "")), str(spec.get("text", "")), sheet == "caderno")
	PlayerLog.add("read_note", {"ref": str(spec.get("id", "")), "quest": qid, "text": str(spec.get("text", "")),
		"tags": spec.get("tags", [])})
	if done():
		return
	spec["done"] = true
	_refresh()     # "after" e o fim do brilho valem para nota também
	if spec.has("fact") and qs and qs.npcs:
		qs.npcs.learn(str(spec.fact))
	if spec.has("think") and player.has_method("think"):
		Caption.after(player.think.bind(str(spec.think)))
	if qs and spec.has("effects"):
		qs.apply(spec.effects, null, qid)
