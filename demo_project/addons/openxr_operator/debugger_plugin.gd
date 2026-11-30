@tool
extends EditorDebuggerPlugin

## Executes approved project mutations against the edited scene. Every reply
## carries the caller's operation id so a late acknowledgement cannot complete
## a different request.
const CAPTURE := "openxr_operator"


func _has_capture(capture: String) -> bool:
	return capture == CAPTURE


func _capture(message: String, data: Array, session_id: int) -> bool:
	match message:
		CAPTURE + ":rescan":
			var request_id := String(data[0]) if not data.is_empty() else ""
			EditorInterface.get_resource_filesystem().scan()
			_ack(session_id, request_id, "rescan", true, "resource scan requested")
			return true
		CAPTURE + ":assign_script":
			if data.size() != 3:
				return true
			var request_id := String(data[0])
			_assign_and_ack.call_deferred(session_id, request_id, String(data[1]), String(data[2]))
			return true
		_:
			return false


func _ack(session_id: int, request_id: String, op: String, ok: bool, detail: String) -> void:
	var session := get_session(session_id)
	if session != null and session.is_active():
		session.send_message(CAPTURE + ":ack", [request_id, op, ok, detail])


func _assign_and_ack(
	session_id: int, request_id: String, node_path: String, script_path: String
) -> void:
	var fs := EditorInterface.get_resource_filesystem()
	fs.scan()
	var start := Time.get_ticks_msec()
	while fs.is_scanning() and Time.get_ticks_msec() - start < 30000:
		await EditorInterface.get_base_control().get_tree().process_frame
	if fs.is_scanning():
		_ack(
			session_id,
			request_id,
			"assign_script",
			false,
			"editor filesystem scan exceeded 30000 ms"
		)
		return
	var result := _assign(node_path, script_path)
	_ack(session_id, request_id, "assign_script", result[0], result[1])


# Each early return is a distinct named validation failure; keep them flat.
# gdlint: disable=max-returns
func _assign(node_path: String, script_path: String) -> Array:
	if not script_path.begins_with("res://") or not script_path.to_lower().ends_with(".gd"):
		return [false, "script must be a project-contained res:// .gd file"]
	if ".." in script_path.replace("\\", "/").split("/"):
		return [false, "script path traversal is forbidden"]
	var root := EditorInterface.get_edited_scene_root()
	if root == null:
		return [false, "no edited scene"]
	var node: Node = null
	var root_path := "/root/" + String(root.name)
	if node_path == root_path:
		node = root
	elif node_path.begins_with(root_path + "/"):
		node = root.get_node_or_null(NodePath(node_path.trim_prefix(root_path + "/")))
	if node == null:
		return [
			false, "node not found in edited scene: %s (edited root: %s)" % [node_path, root_path]
		]
	EditorInterface.get_resource_filesystem().update_file(script_path)
	var res := (
		ResourceLoader.load(script_path, "Script", ResourceLoader.CACHE_MODE_REPLACE) as Script
	)
	if res == null:
		return [
			false,
			(
				"script load failed: %s (file=%s resource=%s)"
				% [
					script_path,
					FileAccess.file_exists(script_path),
					ResourceLoader.exists(script_path)
				]
			)
		]
	var compile_error := res.reload()
	if compile_error != OK:
		return [false, "script compilation failed (err %d): %s" % [compile_error, script_path]]
	var base := res.get_instance_base_type()
	if base != &"" and not ClassDB.is_parent_class(node.get_class(), base):
		return [false, "script base %s is incompatible with %s" % [base, node.get_class()]]
	node.set_script(res)
	if node.get_script() != res:
		return [false, "script assignment did not land on " + node_path]
	var err := EditorInterface.save_scene()
	if err != OK:
		return [
			false,
			"assignment landed but scene save failed (err %d); outcome requires inspection" % err
		]
	return [true, "assigned %s to %s and saved the edited scene" % [script_path, node_path]]
