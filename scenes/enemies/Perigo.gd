class_name Perigo
extends Node2D
# O que o especial de uma criatura põe no mundo e machuca quem encosta: brasa no chão, cristal que
# nasce, fogo-fátuo quicando. O desenho é uma linha de images/sprites/fx/bichos.
# o (criaturas.json): desenho, raio, mult, estado, empurra; dura = s aceso; tique = s entre dois
# acertos na mesma pessoa (sem ele, uma vez só); quica, alto, corre e acaba, se anda;
# espalha = px de desvio do ponto, para uma trilha não sair em fila.
# Sem `raio` é só desenho (casulo, raízes); segue = quem ele acompanha.

const FOLHAS := ["fx/bichos", "fx/bichos_lote3"]   # cada uma com a sua célula
const ARMA := 0.12               # s até machucar: dá para ver nascer

var o: Dictionary
var de: Enemy
var ataque := 0.0
var vel := Vector2.ZERO
var segue: Node2D
var _fora := Vector2.ZERO        # onde fica em relação a quem segue
var pegos := {}                  # id de quem já apanhou -> quando (os da mesma fila ou trilha dividem este)
var _folha: String = FOLHAS[0]
var _t := 0.0
var _andou := 0.0
var _acabou := false
var _s := AnimatedSprite2D.new()

static func nasce(quem: Enemy, onde: Vector2, dados: Dictionary, desenho: String, mais := {}) -> Perigo:
	var p := Perigo.new()
	p.o = dados
	p.de = quem
	p.ataque = quem.attack_damage
	p.position = onde - Vector2(0, float(dados.get("rente", 0.0)))
	p._folha = folha_de(desenho)
	for k in mais:
		p.set(k, mais[k])
	quem.get_parent().add_child(p)
	if is_instance_valid(p.segue):
		p._fora = onde - p.segue.global_position
	p._toca(desenho)
	return p

# A folha que tem este desenho ("" = nenhuma)
static func folha_de(desenho: String) -> String:
	for f in FOLHAS:
		if SpriteLibrary.load_character(f).frames.has_animation(desenho):
			return f
	return ""

func _ready() -> void:
	var chr := SpriteLibrary.load_character(_folha)
	_s.sprite_frames = chr.frames
	_s.offset = chr.offset + Vector2(0, float(o.get("rente", 0.0)))
	_s.animation_finished.connect(queue_free)
	_s.frame_changed.connect(_laco)
	add_child(_s)
	if vel != Vector2.ZERO:
		var sombra := GroundShadow.new()
		add_child(sombra)
		move_child(sombra, 0)
		sombra.setup(8.0)

func _toca(desenho: String) -> void:
	_s.play(desenho)
	if o.has("espalha"):
		_s.flip_h = randf() < 0.5
		_s.speed_scale = randf_range(0.8, 1.25)
		position += (Vector2.from_angle(randf() * TAU) * randf() * float(o.espalha)).round()

static func _agora() -> float:
	return Engine.get_physics_frames() / float(Engine.physics_ticks_per_second)

# Desenho com `volta`: repete o trecho do meio enquanto dura
func _laco() -> void:
	var v: Array = SpriteLibrary.load_character(_folha).extra.volta.get(String(_s.animation), [])
	if not v.is_empty() and _t < float(o.get("dura", 0.0)) and _s.frame > int(v[1]):
		_s.frame = int(v[0])

func _physics_process(delta: float) -> void:
	_t += delta
	if is_instance_valid(segue):
		global_position = segue.global_position + _fora
	if not o.has("raio"):
		return
	if _acabou or (_t < ARMA and vel == Vector2.ZERO):
		return
	if vel != Vector2.ZERO and _voa(delta):
		return
	var aceso: float = o.get("dura", 0.45)
	if vel == Vector2.ZERO and _t > aceso:
		_acabou = true
		return
	for alvo in EspecialBicho.pessoas(self, global_position + Vector2(0, float(o.get("rente", 0.0))), float(o.raio)):
		var id: int = alvo.get_instance_id()
		if pegos.has(id) and (not o.has("tique") or _agora() - float(pegos[id]) < float(o.tique)):
			continue
		if EspecialBicho.atinge(alvo, ataque, o, de if is_instance_valid(de) else self, vel.normalized()):
			pegos[id] = _agora()
			if vel != Vector2.ZERO:
				_estoura()
				return

# Anda quicando. true = acabou (parede ou fim do alcance)
func _voa(delta: float) -> bool:
	var antes := global_position
	position += vel * delta
	_andou += vel.length() * delta
	var pulo := float(o.corre) / float(o.quica)
	var k := fmod(_andou, pulo) / pulo
	_s.position.y = -sin(k * PI) * float(o.alto) * (1.0 - 0.6 * _andou / float(o.corre))
	if int(_andou / pulo) > int((_andou - vel.length() * delta) / pulo):
		Efeitos.toca(self, "corre", {"dir": vel.normalized()})
	var mgr = get_tree().get_first_node_in_group("world_memory")
	if _andou < float(o.corre) and (mgr == null or mgr.line_clear(antes, global_position)):
		return false
	_estoura()
	return true

func _estoura() -> void:
	_acabou = true
	_toca(str(o.acaba))
