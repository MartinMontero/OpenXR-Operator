extends GdUnitTestSuite

const Bridge = preload("res://addons/openxr_operator/editor_bridge.gd")


func test_script_path_normalization() -> void:
	assert_str(Bridge.normalized_script_path("scripts/status.gd")).is_equal(
		"res://scripts/status.gd"
	)
	assert_str(Bridge.normalized_script_path("res://scripts/status.gd")).is_equal(
		"res://scripts/status.gd"
	)


func test_script_path_rejects_escape_absolute_and_non_script() -> void:
	for path in ["../outside.gd", "/outside.gd", "C:/outside.gd", "scripts/scene.tscn", ""]:
		assert_str(Bridge.normalized_script_path(path)).is_empty()


func test_assignment_without_debugger_is_named_error() -> void:
	var bridge = Bridge.new()
	var reply: Dictionary = await (
		bridge
		. handle_assign_script(
			{
				"path": "/root/Main/StatusLabel",
				"script_path": "scripts/status.gd",
				"request_id": "test-no-debugger",
			}
		)
	)
	assert_bool(reply.get("ok", true)).is_false()
	assert_str(str(reply.get("error", ""))).contains("EngineDebugger is inactive")
	bridge.free()


func test_stale_assignment_ack_does_not_complete_request() -> void:
	var bridge = Bridge.new()
	bridge._pending_id = "current"
	bridge._pending_op = "assign_script"
	var before: int = bridge._ack_seq
	assert_bool(bridge._on_editor_message("ack", ["old", "assign_script", true, "stale"])).is_true()
	assert_int(bridge._ack_seq).is_equal(before)
	bridge.free()
