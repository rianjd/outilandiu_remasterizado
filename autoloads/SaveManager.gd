extends Node
# Autoload "SaveManager": 3 slots de save locais em user://saves/slot_N.json
#
# No navegador, user:// é persistido no IndexedDB, então o save sobrevive
# a fechar a aba. A sincronização com o servidor Laravel entra aqui depois
# (mesmo formato de dicionário, enviado por HTTP).

const SLOT_COUNT := 3
const DEFAULT_SAVE_DIR := "user://saves"

# Testes automatizados rodam com `-- --saves-dir=<pasta>` para nunca tocar
# nos saves de verdade do jogador.
var SAVE_DIR := DEFAULT_SAVE_DIR
const SAVE_VERSION := 1

signal saved(slot: int)

func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--saves-dir="):
			SAVE_DIR = arg.trim_prefix("--saves-dir=")
	DirAccess.make_dir_recursive_absolute(SAVE_DIR)

func slot_path(slot: int) -> String:
	return "%s/slot_%d.json" % [SAVE_DIR, slot]

func has_save(slot: int) -> bool:
	return FileAccess.file_exists(slot_path(slot))

func has_any_save() -> bool:
	for i in SLOT_COUNT:
		if has_save(i):
			return true
	return false

# Retorna o slot salvo mais recentemente, ou -1
func most_recent_slot() -> int:
	var best := -1
	var best_time := -1.0
	for i in SLOT_COUNT:
		var data := read_slot(i)
		if data.is_empty():
			continue
		var t: float = data.get("saved_at", 0.0)
		if t > best_time:
			best_time = t
			best = i
	return best

func read_slot(slot: int) -> Dictionary:
	if not has_save(slot):
		return {}
	var text := FileAccess.get_file_as_string(slot_path(slot))
	var parsed = JSON.parse_string(text)
	if parsed is Dictionary:
		return parsed
	push_warning("Save do slot %d está corrompido" % slot)
	return {}

func write_slot(slot: int, data: Dictionary) -> bool:
	data["version"] = SAVE_VERSION
	data["saved_at"] = Time.get_unix_time_from_system()

	# Escreve num arquivo temporário e só então substitui: um crash no meio
	# da escrita não destrói o save anterior.
	var tmp := slot_path(slot) + ".tmp"
	var f := FileAccess.open(tmp, FileAccess.WRITE)
	if f == null:
		push_error("Não foi possível salvar: %s" % error_string(FileAccess.get_open_error()))
		return false
	f.store_string(JSON.stringify(data, "\t"))
	f.close()

	var dir := DirAccess.open(SAVE_DIR)
	if dir.file_exists(slot_path(slot).get_file()):
		dir.remove(slot_path(slot).get_file())
	var err := dir.rename(tmp.get_file(), slot_path(slot).get_file())
	if err != OK:
		push_error("Falha ao finalizar o save: %s" % error_string(err))
		return false
	return true

func delete_slot(slot: int) -> void:
	if has_save(slot):
		DirAccess.remove_absolute(slot_path(slot))

# ─── Atalhos usados pelo jogo ─────────────────────────────────────────────────

# Salva o estado atual no slot em uso. Retorna false sem slot (ex.: cena
# rodada direto do editor com F6).
func save_game(player: Node = null) -> bool:
	if GameData.current_slot < 0:
		return false
	if player:
		GameData.capture_from(player)
	var ok := write_slot(GameData.current_slot, GameData.to_dict())
	if ok:
		saved.emit(GameData.current_slot)
	return ok

func load_game(slot: int) -> bool:
	var data := read_slot(slot)
	if data.is_empty():
		return false
	GameData.apply_dict(data)
	GameData.current_slot = slot
	return true

# ─── Formatação para a tela de slots ──────────────────────────────────────────

static func format_playtime(seconds: float) -> String:
	var total := int(seconds)
	var h := total / 3600
	var m := (total % 3600) / 60
	if h > 0:
		return "%dh %02dmin" % [h, m]
	return "%d min" % maxi(m, 1) if total >= 60 else "< 1 min"

static func format_date(unix: float) -> String:
	if unix <= 0:
		return ""
	var d := Time.get_datetime_dict_from_unix_time(int(unix) + _tz_offset_seconds())
	return "%02d/%02d/%d %02d:%02d" % [d.day, d.month, d.year, d.hour, d.minute]

static func _tz_offset_seconds() -> int:
	return int(Time.get_time_zone_from_system().get("bias", 0)) * 60
