extends RefCounted
class_name Calendario
# Que dia é: conta desde o primeiro dia do jogo (num save antigo, desde que ele foi aberto), dá a fase
# da lua e as datas do ano (data/world/calendario.json). Os dias daqui começam em 1; os do relógio
# (DayNightCycle.day_number) continuam como eram, e `hoje` é sempre um deles.
# world_flags.calendario {inicio: dia do relógio que é o dia 1}

const ARQUIVO := "res://data/world/calendario.json"
const TARDE := 17.0                # a noite de uma data vai daqui à manhã seguinte
const MANHA := 6.0

static var _d := {}

static func dados() -> Dictionary:
	if _d.is_empty():
		_d = JSON.parse_string(FileAccess.get_file_as_string(ARQUIVO))
	return _d

# Chamado todo tique: na primeira vez, hoje é o dia 1
static func abre(hoje: int) -> void:
	if not GameData.world_flags.has("calendario"):
		GameData.world_flags["calendario"] = {"inicio": hoje}

static func dia(hoje: int) -> int:
	return hoje - int(GameData.world_flags.get("calendario", {}).get("inicio", hoje)) + 1

static func dia_do_ano(hoje: int) -> int:
	return posmod(dia(hoje) - 1, int(dados().ano)) + 1

# 0 = lua cheia
static func fase(hoje: int) -> int:
	return posmod(dia(hoje), int(dados().lua.ciclo))

static func lua_cheia(hoje: int) -> bool:
	return fase(hoje) == 0

# "Dia 12, lua nova"; o que o save guardou de antes do calendário não tem número
static func nome(hoje: int) -> String:
	return "Dia %d, %s" % [dia(hoje), dados().lua.fases[fase(hoje)]] if dia(hoje) >= 1 else "Antes"

static func data(hoje: int) -> Dictionary:
	for x in dados().datas:
		if int(x.dia) == dia_do_ano(hoje):
			return x
	return {}

# A data que se guarda esta noite: da tarde do dia à manhã do outro
static func noite(hoje: int, hora: float) -> Dictionary:
	return data(hoje) if hora >= TARDE else (data(hoje - 1) if hora < MANHA else {})

# O que as condições de fala podem olhar
static func contexto(ctx: Dictionary) -> void:
	var hoje := int(ctx.today)
	ctx["lua"] = fase(hoje)
	ctx["data"] = str(data(hoje).get("id", ""))
	ctx["vespera"] = str(data(hoje + 1).get("id", ""))
	ctx["escuro"] = data(hoje).has("apaga")          # hoje as luzes se apagam: quem fala de luz acesa se cala

# Quem guarda esta data: a vila dela, e em qualquer lugar os povos que contam o que houve
static func guarda(x: Dictionary, d: NpcDef) -> bool:
	return not x.is_empty() and (d.village == x.vila or Relacoes.dados().acontecimentos[x.acontecimento].lados.has(Relacoes.canon(d.species)))

static func numero(x: Dictionary, d: NpcDef) -> String:
	return str(x.mortos.get(Relacoes.canon(d.species), x.padrao[absi(hash(d.id)) % x.padrao.size()]))

# Dois que se encontram nesse dia dizem as suas contas; com quem tem a lista ninguém discute
static func conversa(x: Dictionary, a: NpcDef, b: NpcDef) -> Array:
	if not guarda(x, a) or not guarda(x, b):
		return []
	var certos := [a, b].filter(func(d): return Relacoes.canon(d.species) == x.certo)
	if certos.is_empty() or certos.size() == 2:
		return [{"who": "a", "text": numero(x, a)}, {"who": "b", "text": numero(x, b)}]
	var quem := "a" if certos[0] == a else "b"
	return [{"who": "b" if quem == "a" else "a", "text": numero(x, b if quem == "a" else a)}, {"who": quem, "text": numero(x, certos[0])},
		{"who": "b" if quem == "a" else "a", "text": x.cala[absi(hash(a.id + b.id)) % x.cala.size()]}]

# As luzes apagadas de agora: [[centro, raio]]; e a legenda de quem chega à praça
static func tick(mgr: NpcManager) -> void:
	abre(mgr.day_number())
	var x := noite(mgr.day_number(), mgr.hour())
	var luzes = mgr.world.day_night.lights
	luzes.apagadas = [[mgr.villages[x.vila].center, float(x.apaga.raio)]] if x.has("apaga") else []
	if luzes.apagadas.is_empty() or mgr.player.global_position.distance_to(luzes.apagadas[0][0]) > luzes.apagadas[0][1]:
		return
	var id := "%s.%d" % [x.id, dia(mgr.day_number() - int(mgr.hour() < MANHA))]
	if not PlayerLog.has_tag("data:" + id):
		PlayerLog.add("data", {"id": id, "data": x.id})
		Caption.say(x.legenda)
