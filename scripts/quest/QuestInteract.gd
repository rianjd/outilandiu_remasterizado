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
const NOTE_ICON := "papel"
const LISTEN := 120.0   # quem se afasta mais que isso deixa de ouvir: a legenda para
var _spr: Sprite2D
var _body: StaticBody2D

func _ready() -> void:
	add_to_group("interactables")
	_spr = Sprite2D.new()
	_spr.offset = Vector2(0, -8)
	add_child(_spr)
	_refresh()
	if qs and spec.has("when"):
		qs.changed.connect(func(_q): _refresh())

# "when" no ponto: as condições das falas; enquanto não passa, ele não está ali
func _vale() -> bool:
	return qs == null or DialogueRules.check(spec.get("when", {}), qs.env_for(qid))

func done() -> bool:
	return bool(spec.get("done", false))

func _refresh() -> void:
	if _spr == null:
		return
	# depois de usado: "after" se houver, senão continua como estava
	var path := str(spec.get("after", spec.get("sprite", "")) if done() else spec.get("sprite", ""))
	var icon := path == ""
	if icon:
		# sem desenho próprio: bilhete/caderno usa o ícone do inventário (como item
		# no chão, 16 px); "icon" no JSON escolhe outro, "" deixa invisível
		var name := str(spec.get("icon", NOTE_ICON if is_note() else ""))
		path = "res://images/items/icons/%s.png" % name if name != "" else ""
	_spr.texture = load(path) if path != "" and ResourceLoader.exists(path) else null
	_spr.scale = Vector2.ONE * (16.0 / _spr.texture.get_width()) if icon and _spr.texture else Vector2.ONE
	if _spr.texture:
		_spr.offset = Vector2(0, 4.0 - _spr.texture.get_height() / 2.0)   # base do desenho no ponto
	_spr.visible = done() or _vale()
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

func interact_label() -> String:
	return str(spec.get("label", "Interagir"))

func can_interact(player: Node2D) -> bool:
	if done() and bool(spec.get("once", not is_note())):
		return false
	if not _vale():
		return false
	if qs and str(spec.get("while", "active")) == "active" and qs.status(qid) != "active":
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
		if player.item_count(QuestDB.item_id(k)) < int(need[k]):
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
	spec["done"] = true
	if bool(spec.get("consume", false)):
		var need: Dictionary = spec.get("needs", {})
		for k in need:
			_player.remove_item(QuestDB.item_id(k), int(need[k]))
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
	if spec.has("fact") and qs and qs.npcs:
		qs.npcs.learn(str(spec.fact))
	if spec.has("think") and player.has_method("think"):
		Caption.after(player.think.bind(str(spec.think)))
	if qs and spec.has("effects"):
		qs.apply(spec.effects, null, qid)
