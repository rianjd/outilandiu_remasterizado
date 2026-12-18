extends Resource
class_name WorldEvent

@export var id: String = ""
@export var time: float = 0.0
@export var type: String = ""
@export var actors: Array[String] = []
@export var place: String = ""
@export var data: Dictionary = {}

func to_dict() -> Dictionary:
	return {
		"id": id,
		"time": time,
		"type": type,
		"actors": actors.duplicate(),
		"place": place,
		"data": data.duplicate(true),
	}

static func from_dict(d: Dictionary) -> WorldEvent:
	var e := WorldEvent.new()
	e.id = str(d.get("id", ""))
	e.time = float(d.get("time", 0.0))
	e.type = str(d.get("type", ""))
	var a = d.get("actors", [])
	e.actors = []
	for x in (a if a is Array else []):
		e.actors.append(str(x))
	e.place = str(d.get("place", ""))
	e.data = d.get("data", {})
	return e
