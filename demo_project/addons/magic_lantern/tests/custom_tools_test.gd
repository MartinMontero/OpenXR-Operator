extends GdUnitTestSuite

const MainScene = preload("res://scenes/main.tscn")

var _server: Node
var _main: Node


func before() -> void:
	_server = get_tree().root.get_node("MagicLanternServer")


func after_test() -> void:
	if is_instance_valid(_main):
		_main.free()


func _with_demo() -> void:
	_main = MainScene.instantiate()
	get_tree().root.add_child(_main)


func test_demo_tools_are_discovered_with_owner_and_mutability() -> void:
	_with_demo()
	var reply: Dictionary = _server._list_custom_tools()
	assert_bool(reply["ok"]).is_true()
	assert_array(reply["tools"]).has_size(4)
	assert_str(reply["tools"][0]["node_path"]).is_equal("/root/Main/DemoTools")
	assert_bool(reply["tools"][0]["mutating"]).is_false()
	assert_bool(reply["tools"][1]["mutating"]).is_true()


func test_read_only_demo_tool_returns_json_safe_summary() -> void:
	_with_demo()
	var reply: Dictionary = _server._call_custom_tool(
		{"tool_name": "get_stage_summary", "arguments": {}}
	)
	assert_bool(reply["ok"]).is_true()
	assert_str(reply["result"]["status"]).is_equal("STATUS: IDLE")
	assert_bool(reply["mutating"]).is_false()
	var encoded := JSON.stringify(reply["result"])
	assert_str(encoded).contains("controller_positions")


func test_custom_tool_rejects_unknown_arguments_before_mutation() -> void:
	_with_demo()
	var label := _main.get_node("StatusLabel") as Label
	label.text = "DO NOT RESET"
	var reply: Dictionary = _server._call_custom_tool(
		{"tool_name": "reset_demo_stage", "arguments": {"unexpected": true}}
	)
	assert_bool(reply["ok"]).is_false()
	assert_str(reply["error"]).contains("unknown field")
	assert_str(label.text).is_equal("DO NOT RESET")


func test_mutating_demo_tool_executes_only_after_validation() -> void:
	_with_demo()
	var label := _main.get_node("StatusLabel") as Label
	label.text = "STATUS: RED"
	var reply: Dictionary = _server._call_custom_tool(
		{"tool_name": "reset_demo_stage", "arguments": {}}
	)
	assert_bool(reply["ok"]).is_true()
	assert_bool(reply["mutating"]).is_true()
	assert_str(label.text).is_equal("STATUS: IDLE")


func test_ar_status_is_read_only_and_truthful_without_xr() -> void:
	_with_demo()
	var reply: Dictionary = _server._call_custom_tool(
		{"tool_name": "get_ar_status", "arguments": {}}
	)
	assert_bool(reply["ok"]).is_true()
	assert_bool(reply["mutating"]).is_false()
	assert_bool(reply["result"]["ok"]).is_true()
	assert_bool(reply["result"]["ar_supported"]).is_false()
	assert_bool(reply["result"]["ar_blend_active"]).is_false()
	assert_str(reply["result"]["current_blend_mode"]).is_equal("NONE")


func test_ar_mode_schema_rejects_unknown_modes_before_mutation() -> void:
	_with_demo()
	var reply: Dictionary = _server._call_custom_tool(
		{"tool_name": "set_ar_blend_mode", "arguments": {"mode": "automatic"}}
	)
	assert_bool(reply["ok"]).is_false()
	assert_str(reply["error"]).contains("not an allowed value")


func test_ar_mode_switch_reports_an_unavailable_runtime_without_pretending() -> void:
	_with_demo()
	var reply: Dictionary = _server._call_custom_tool(
		{"tool_name": "set_ar_blend_mode", "arguments": {"mode": "ar"}}
	)
	assert_bool(reply["ok"]).is_true()
	assert_bool(reply["mutating"]).is_true()
	assert_bool(reply["result"]["ok"]).is_false()
	assert_bool(reply["result"]["ar_blend_active"]).is_false()
	assert_str(reply["result"]["last_error"]).contains("not initialized")


func test_scene_serialization_includes_3d_bounds_and_control_state() -> void:
	var mesh: MeshInstance3D = auto_free(MeshInstance3D.new())
	mesh.mesh = BoxMesh.new()
	get_tree().root.add_child(mesh)
	mesh.position = Vector3(1, 2, 3)
	var serialized: Dictionary = _server._serialize_node(mesh, 0)
	assert_array(serialized["position"]).is_equal([1.0, 2.0, 3.0])
	assert_bool(serialized.has("aabb")).is_true()
	assert_array(serialized["quaternion"]).has_size(4)
