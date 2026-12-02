## Game-process endpoint for editor work. EditorInterface is never used here.
extends Node

const Protocol = preload("res://addons/magic_lantern/protocol.gd")

## Test-only bound; never configurable over the wire.
var ack_timeout_ms := 5000
var _last_ack: Array = []
var _ack_seq := 0
var _pending_id := ""
var _pending_op := ""


func _ready() -> void:
	_game_log("bridge _ready: debugger active=%s" % EngineDebugger.is_active())
	if EngineDebugger.is_active():
		EngineDebugger.register_message_capture(Protocol.DEBUGGER_CAPTURE, _on_editor_message)


func register_on(server: Node) -> void:
	server.register_command("editor_rescan", handle_editor_rescan)
	server.register_command("assign_script", handle_assign_script)


func _game_log(line: String) -> void:
	var path := "user://magic_lantern_game_debug.log"
	var f := FileAccess.open(path, FileAccess.READ_WRITE)
	if f == null:
		f = FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		return
	f.seek_end()
	f.store_line("%d %s" % [Time.get_ticks_msec(), line])
	f.close()


func _on_editor_message(message: String, data: Array) -> bool:
	if message != "ack" and message != Protocol.DEBUGGER_CAPTURE + ":ack":
		return false
	_game_log("bridge ack: " + str(data))
	# Legacy rescan probe: ["rescan", scanned, timestamp]. Production replies:
	# [request_id, operation, ok, detail]. Ignore stale/mismatched operation IDs.
	if data.size() >= 4:
		if String(data[0]) != _pending_id or String(data[1]) != _pending_op:
			return true
	elif _pending_op != "rescan" or data.is_empty() or String(data[0]) != "rescan":
		return true
	_last_ack = data
	_ack_seq += 1
	return true


func channel_available() -> bool:
	return EngineDebugger.is_active()


static func normalized_script_path(value: String) -> String:
	var path := value.replace("\\", "/")
	if path.begins_with("res://"):
		path = path.trim_prefix("res://")
	if path.is_empty() or path != value and value.begins_with("/"):
		return ""
	if path.begins_with("/") or ":" in path or ".." in path.split("/"):
		return ""
	if not path.to_lower().ends_with(".gd"):
		return ""
	return "res://" + path


func handle_editor_rescan(_msg: Dictionary) -> Dictionary:
	var request_id := "rescan-%d-%d" % [Time.get_ticks_usec(), _ack_seq + 1]
	var reply: Dictionary = await _request_editor("rescan", request_id, [request_id])
	if not reply.get("ok", false):
		return reply
	return {"ok": true, "delivered": Protocol.DEBUGGER_CAPTURE + ":rescan", "ack": _last_ack}


func handle_assign_script(msg: Dictionary) -> Dictionary:
	var script_path := normalized_script_path(String(msg.get("script_path", "")))
	var node_path := String(msg.get("path", ""))
	if script_path.is_empty():
		return {"ok": false, "error": "assign_script requires a project-relative .gd script_path"}
	if not node_path.begins_with("/root/"):
		return {"ok": false, "error": "assign_script requires an absolute /root/... node path"}
	var request_id := String(msg.get("request_id", ""))
	if request_id.is_empty() or request_id.length() > 128:
		return {"ok": false, "error": "assign_script requires a bounded request_id"}
	var reply: Dictionary = await _request_editor(
		"assign_script", request_id, [request_id, node_path, script_path]
	)
	if not reply.get("ok", false):
		return reply
	if _last_ack.size() < 4 or not bool(_last_ack[2]):
		return {"ok": false, "error": "editor rejected assignment: " + str(_last_ack)}
	return {"ok": true, "operation_id": request_id, "detail": String(_last_ack[3])}


func _request_editor(op: String, request_id: String, data: Array) -> Dictionary:
	if not channel_available():
		var unavailable := (
			op + " unavailable: EngineDebugger is inactive; no editor operation was performed"
		)
		if op == "rescan":
			unavailable = (
				"editor_rescan unavailable: EngineDebugger is inactive "
				+ "(not an editor/debug run; release exports have no editor "
				+ "channel). Failing loudly, never silently (F-011)."
			)
		push_warning("magic_lantern editor_bridge: " + unavailable)
		return {"ok": false, "error": unavailable}
	_pending_id = request_id
	_pending_op = op
	var seq_before := _ack_seq
	EngineDebugger.send_message(Protocol.DEBUGGER_CAPTURE + ":" + op, data)
	var start := Time.get_ticks_msec()
	while _ack_seq == seq_before and Time.get_ticks_msec() - start < ack_timeout_ms:
		await get_tree().process_frame
	_pending_id = ""
	_pending_op = ""
	if _ack_seq == seq_before:
		var err := (
			op
			+ (
				": no matching editor ack within %d ms; outcome unknown; do not retry automatically"
				% ack_timeout_ms
			)
		)
		push_warning("magic_lantern editor_bridge: " + err)
		return {"ok": false, "error": err, "outcome": "unknown"}
	return {"ok": true}
