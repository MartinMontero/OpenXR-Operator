extends GdUnitTestSuite

const UIInspector = preload("res://addons/magic_lantern/ui_inspector.gd")

var _inspector: Node


func before() -> void:
	_inspector = UIInspector.new()
	get_tree().root.add_child(_inspector)


func after() -> void:
	_inspector.free()


func test_root_control_state_and_rect() -> void:
	var button: Button = auto_free(Button.new())
	button.text = "Comfort"
	button.toggle_mode = true
	button.button_pressed = true
	button.position = Vector2(10, 20)
	button.size = Vector2(100, 40)
	get_tree().root.add_child(button)
	var reply: Dictionary = _inspector.handle_ui_elements({})
	assert_bool(reply["ok"]).is_true()
	var element := _element(reply, str(button.get_path()))
	assert_str(element["control_class"]).is_equal("Button")
	assert_str(element["label_text"]).is_equal("Comfort")
	assert_bool(element["state"]["button_pressed"]).is_true()
	assert_bool(element.has("world_position")).is_false()


func test_subviewport_control_projects_to_quad_center() -> void:
	var viewport: SubViewport = auto_free(SubViewport.new())
	viewport.size = Vector2i(200, 100)
	get_tree().root.add_child(viewport)
	var button := Button.new()
	button.text = "Spatial"
	button.position = Vector2(50, 25)
	button.size = Vector2(100, 50)
	viewport.add_child(button)
	var panel: MeshInstance3D = auto_free(MeshInstance3D.new())
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 1)
	panel.mesh = quad
	var material := StandardMaterial3D.new()
	material.albedo_texture = viewport.get_texture()
	panel.material_override = material
	get_tree().root.add_child(panel)
	panel.global_position = Vector3(1, 2, 3)
	var reply: Dictionary = _inspector.handle_ui_elements({})
	var element := _element(reply, str(button.get_path()))
	assert_str(element["panel_path"]).is_equal(str(panel.get_path()))
	assert_array(element["uv"]).is_equal([0.5, 0.5])
	assert_array(element["world_position"]).is_equal([1.0, 2.0, 3.0])
	assert_array(element["world_normal"]).is_equal([0.0, 0.0, 1.0])


func _element(reply: Dictionary, path: String) -> Dictionary:
	for element in reply["elements"]:
		if element["node_path"] == path:
			return element
	assert_dict({}).contains_keys(["missing element"])
	return {}
